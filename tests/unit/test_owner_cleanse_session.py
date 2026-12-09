"""Offline dispatcher/real Connection lock, synthetic identity and packets only."""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch
import standalone
import test_standalone
import test_pet_summon_session as fixture
from test_owner_pet_session import packet, delta
from client import GameClient
from owner_cleanse_codec import owner_cleanse_request
from owner_cleanse_profiles import profile
from owner_cleanse_session import OwnerCleanseSession
from skill_effects import SelfSkillEffects

WIRED = issubclass(standalone.StandaloneBridge, OwnerCleanseSession)
Base = (standalone.StandaloneBridge if WIRED else
        type('CleanseTestBase', (OwnerCleanseSession, standalone.StandaloneBridge), {}))


class CleanseBridge(Base):
    def _owner_cleanse_profile(self):
        return profile(1)

    def observe_skill_effect_state(self, body):
        event = super().observe_skill_effect_state(body)
        if not WIRED:
            self.observe_owner_cleanse_effect(body)
        return event

    async def on_packet(self, body, timestamp):
        await super().on_packet(body, timestamp)
        if not WIRED and self.world:
            self.check_owner_cleanse_continuity()


class OwnerCleanseSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', CleanseBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        await self.receive(b'\x4a\x01' + struct.pack('<BBH4x', 25, 1, 4))
        player = self.b.world['player']
        player['stats'][10:14] = [100, 100, 100, 200]
        player.update(hp=100, max_hp=100, status=0)
        self.obj = dict(epoch=self.b.epoch, request_id='cleanse', expected=dict(skill=25, level=1, mp=100),
                        target=dict(kind=3, id=player['entity_id'], generation=0, resource=0))
        self.frames.clear()
        self.aborted = False
        client = self.b.client
        client._self_heal_zone = client.zone
        client._self_heal_identity = b'\x12\x34\x56\x78\x00'
        client._send_self_skill_guarded = lambda *a: GameClient._send_self_skill_guarded(client, *a)
        client.send_owner_cleanse_guarded = lambda *args: GameClient.send_owner_cleanse_guarded(client, *args)

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self, body):
        await self.b.on_packet(body, 200 + self.b.skill_rx_seq)

    async def submit(self, **changes):
        return await self.b.cast_owner_cleanse(self.obj | changes)

    def result(self):
        return deepcopy(self.b.world['skill_operation'])

    async def mp(self, value=60, kind=3):
        await self.receive(delta(active=kind, index=11, value=value))

    async def alarm(self, result=1, kind=None, entity=None, skill=25):
        target = self.obj['target']
        await self.receive(struct.pack('<BHBHH', 0x99,
            (3 << 13) | ((target['kind'] if kind is None else kind) << 10)
            | (target['id'] if entity is None else entity), result, skill, 0xffff))

    async def effect(self, rows, action=1, kind=None, entity=None):
        target = self.obj['target']
        await self.receive(struct.pack('<BBHBB', 0x45,
            target['kind'] if kind is None else kind, target['id'] if entity is None else entity,
            action, len(rows)) + bytes(v for row in rows for v in row))

    def preimage(self, rows=(), complete=True):
        state = SelfSkillEffects(self.b.epoch, self.obj['target']['id'],
                                 tuple(sorted((effect, skill) for skill, effect in rows)), (), complete)
        self.b._skill_effect_state = state
        self.b.world['skill_effects'] = state.public()
        self.b.world['player']['effects'] = [dict(kind=r['skill'], slot=r['effect'])
                                               for r in state.public()['effects']]

    async def pet(self, slot=0):
        await self.receive(packet(storage=0, slot=slot))
        pet = self.b.world['pets'][f'0:{slot}']
        self.obj['target'] = dict(kind=slot, id=self.b.world['player']['entity_id'],
                                 generation=pet['generation'], resource=pet['resource'])

    async def queued(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(30):
            if self.b.skill_intent is not None:
                break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.skill_intent)
        return lock, task

    async def test_self_poison_no_start_and_confirmed_late_end_updates_all_receipts(self):
        self.preimage([(23, 8), (24, 9), (31, 15)])
        before = deepcopy(self.b.world['player'])
        await self.submit()
        self.assertEqual(self.b.world['player'], before)
        await self.mp(); await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertIsNone(self.b.skill_intent)
        self.b.check_skill_idle()
        self.assertEqual(self.result()['expected']['effects'], [dict(skill=23, effect=8), dict(skill=31, effect=15)])
        await self.effect([(25, 10), (23, 8)])
        self.assertFalse(self.result()['expected_effects_all_ended_observed'])
        await self.effect([(31, 15)])
        result = self.result()
        self.assertTrue(result['expected_effects_all_ended_observed'])
        self.assertFalse(result['effect_end_causality_proven'])
        self.assertEqual(self.b.world['skill_effects']['effects'], [dict(skill=24, effect=9)])
        self.assertEqual(self.b.skill_requests['cleanse'], result)
        self.assertEqual(self.b._owner_cleanse_history, result)
        self.assertEqual(self.b.last_skill_operation, result)
        self.assertEqual(await self.submit(), result)
        self.assertEqual(len(self.frames), 1)

    async def test_no_poison_success_and_25_10_is_not_poison(self):
        self.preimage([(24, 9)])
        await self.submit(); await self.alarm(); await self.effect([(25, 10)], action=0)
        await self.effect([(25, 10)]); await self.mp()
        r = self.result()
        self.assertEqual(r['status'], 'confirmed')
        self.assertEqual(r['expected']['effects'], [])
        self.assertFalse(r['expected_effects_all_ended_observed'])
        self.assertEqual(r['ended_effects_observed'], [dict(skill=25, effect=10)])
        self.assertEqual(self.b.world['skill_effects']['effects'], [dict(skill=24, effect=9)])

    async def test_pet_no_start_only_partial_end_never_borrows_owner_preimage(self):
        await self.pet(2)
        self.preimage([(23, 8), (31, 15)])
        await self.submit(); await self.effect([(23, 8)])
        await self.alarm(); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertFalse(self.result()['effects_complete'])
        self.assertEqual(self.result()['expected']['effects'], [])
        await self.effect([(31, 15), (25, 10)])
        self.assertEqual(len(self.result()['ended_effects_observed']), 3)
        self.assertFalse(self.result()['effects_complete'])
        self.assertFalse(self.result()['expected_effects_all_ended_observed'])
        self.assertEqual(len(self.b.world['skill_effects']['effects']), 2)

    async def test_effect_before_both_cast_proofs_and_wrong_target_ignored(self):
        self.preimage([(23, 8)])
        await self.submit(); await self.effect([(23, 8)], kind=0)
        await self.alarm(kind=0)
        self.assertFalse(self.result()['success_observed'])
        self.assertEqual(self.result()['ended_effects_observed'], [])
        await self.effect([(23, 8)]); await self.alarm(); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertTrue(self.result()['expected_effects_all_ended_observed'])

    async def test_schema_private_identity_and_unverified_profile_zero_writes(self):
        for changes in ({'uid': 1}, {'epoch': True}, {'target': self.obj['target'] | {'uid': 1}},
                        {'target': self.obj['target'] | {'kind': 4}},
                        {'target': self.obj['target'] | {'generation': True}},
                        {'expected': self.obj['expected'] | {'level': True}},
                        {'expected': self.obj['expected'] | {'mp': 39}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                await self.submit(**changes)
        with patch.object(self.b, '_owner_cleanse_profile', return_value=None), self.assertRaises(ValueError):
            await self.submit()
        self.assertFalse(self.frames)
        self.assertIsNone(OwnerCleanseSession._owner_cleanse_profile(self.b))

    async def test_incomplete_effects_or_occupied_10_or_moving_owner_rejected(self):
        self.preimage(complete=False)
        with self.assertRaises(ValueError): await self.submit()
        self.preimage([(7, 10)])
        with self.assertRaises(ValueError): await self.submit()
        self.preimage()
        with patch.dict(self.b.latest[0], target=[1, 1]), self.assertRaises(ValueError):
            await self.submit()
        self.assertFalse(self.frames)

    async def test_duplicate_or_wrong_level_fresh_skill_rejected(self):
        rows = self.b.world['skills']
        for new in (rows + deepcopy(rows), [dict(skill=25, level=2, allocated_sp=4)]):
            with patch.dict(self.b.world, skills=new):
                self.assertIsNone(self.b.owner_cleanse_capability_view())
                with self.assertRaises(ValueError): await self.submit()
        self.assertFalse(self.frames)

    async def test_final_guard_asset_change_zero_write(self):
        lock, task = await self.queued()
        self.b.world['player']['gold'] += 1
        lock.release(); await task
        self.assertFalse(self.frames)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_final_guard_identity_change_zero_write(self):
        lock, task = await self.queued()
        self.b.client._self_heal_identity = b'\x01\x00\x00\x00\x00'
        lock.release(); await task
        self.assertFalse(self.frames)
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_final_guard_owner_death_zero_write(self):
        lock, task = await self.queued()
        await self.receive(delta(active=3, index=10, value=0))
        lock.release(); await task
        self.assertFalse(self.frames)
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_prewrite_packets_never_count(self):
        lock, task = await self.queued()
        await self.alarm(); await self.effect([(23, 8)], kind=0)
        self.assertFalse(self.result()['success_observed'])
        self.assertEqual(self.result()['ended_effects_observed'], [])
        lock.release(); await task
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(self.result()['success_observed'])

    async def test_pending_replacement_unconfirmed_confirmed_replacement_preserves_success(self):
        await self.pet(); await self.submit()
        await self.receive(packet(storage=0, slot=0))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertIsNone(self.b._owner_cleanse_observation)

    async def test_confirmed_pet_death_stops_late_observation(self):
        await self.pet(); await self.submit(); await self.mp(); await self.alarm()
        saved = self.result()
        await self.receive(delta(active=0, index=10, value=0))
        await self.effect([(23, 8)])
        self.assertEqual(self.result(), saved)
        self.assertIsNone(self.b._owner_cleanse_observation)
        self.assertFalse(self.aborted)

    async def test_new_pending_cannot_receive_old_ends(self):
        await self.submit(); await self.mp(); await self.alarm()
        saved = self.result()
        self.b.skill_intent = object()
        await self.effect([(23, 8)])
        self.b.skill_intent = None
        await self.effect([(31, 15)])
        self.assertEqual(self.result(), saved)
        self.assertIsNone(self.b._owner_cleanse_observation)

    async def test_unknown_and_timeout_recover_without_resend(self):
        await self.submit(); await self.alarm(result=14)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.result()['raw_result'], 14)
        self.assertGreater(self.b.skill_cooldown_until, 0)
        self.assertTrue(self.aborted)
        with self.assertRaises(ValueError): await self.submit(request_id='new')
        await self.alarm(); await self.mp()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_rejection_no_refund_and_conflict_when_paid(self):
        await self.submit(); await self.mp(); await self.alarm(result=2)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.b.world['player']['stats'][11], 60)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_rejected_does_not_hold_shared_pending(self):
        await self.submit(); await self.alarm(result=4)
        self.assertEqual(self.result()['status'], 'rejected')
        self.assertFalse(self.aborted)
        self.b.check_skill_idle()
        self.assertEqual(self.b.world['player']['stats'][11], 100)

    async def test_all_family_history_and_cache_ids_are_blocked(self):
        self.b.last_skill_operation = dict(request_id='other')
        for name in ('_evasion_history', '_pet_heal_history', '_fireball_history',
                     '_owner_snatcher_history', '_monster_stun_history', '_area_stun_history',
                     '_area_heal_history', '_area_damage_history'):
            with patch.object(self.b, name, dict(request_id='cleanse')):
                with self.assertRaisesRegex(ValueError, '编号'): await self.submit()
        self.b._owner_cleanse_history = dict(request_id='cleanse')
        for method in ('cast_self_heal', 'cast_self_effect', 'cast_self_evasion', 'cast_pet_heal',
                       'cast_fireball', 'cast_owner_snatcher', 'cast_monster_stun', 'cast_owner_weaken',
                       'cast_owner_bind', 'cast_area_stun', 'cast_area_heal', 'cast_area_damage'):
            with self.subTest(method=method), self.assertRaisesRegex(ValueError, '编号'):
                await getattr(self.b, method)(self.obj)
        self.assertFalse(self.frames)

    async def test_timeout_no_retry_and_late_packets_ignored(self):
        await self.submit()
        with patch('owner_cleanse_session.REPLY_TIMEOUT', 0): await self.timers.pop()
        await self.alarm(); await self.mp(); await self.effect([(23, 8)])
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_all_three_levels_use_verified_exact_cost_and_cooldown(self):
        for level in (1, 2, 3):
            with self.subTest(level=level):
                self.b.skill_cooldown_until = 0
                self.b.world['player']['stats'][11] = 100
                await self.receive(b'\x4a\x01' + struct.pack('<BBH4x', 25, level, 4))
                obj = self.obj | dict(request_id=f'level-{level}',
                                     expected=dict(skill=25, level=level, mp=100))
                with patch.object(self.b, '_owner_cleanse_profile', return_value=profile(level)):
                    await self.b.cast_owner_cleanse(obj)
                    write_started = self.b._owner_cleanse_operation['write_started_ms']
                    await self.mp(100 - profile(level)['mp_cost']); await self.alarm()
                    self.assertEqual(self.result()['status'], 'confirmed')
                    self.assertEqual(self.result()['level'], level)
                    self.assertEqual(self.b.skill_cooldown_until,
                                     write_started + profile(level)['cooldown_ms'])
        self.assertEqual(len(self.frames), 3)

    async def test_queued_receipt_timestamp_stays_fixed_but_cooldown_uses_write_clock(self):
        clock = [1000]
        with patch('bridge.now', side_effect=lambda: clock[0]):
            lock, task = await self.queued()
            self.assertEqual(self.result()['started_ms'], 1000)
            self.assertIsNone(self.b._owner_cleanse_operation['write_started_ms'])
            await self.alarm()  # Prewrite result cannot start cooldown or count.
            self.assertEqual(self.b.skill_cooldown_until, 0)
            clock[0] = 2000
            lock.release()
            await task
            self.assertEqual(self.b.skill_started_ms, 2000)
            await self.mp()
            await self.alarm()
            self.assertEqual(self.result()['status'], 'confirmed')
            self.assertEqual(self.b.skill_cooldown_until, 2000 + 3000)
        receipts = [event['operation'] for event in self.b.events
                    if event['type'] == 'skill_operation'
                    and event['operation'].get('kind') == 'owner_cleanse']
        self.assertGreaterEqual(len(receipts), 4)
        self.assertEqual({row['started_ms'] for row in receipts}, {1000})
        self.assertEqual(len(self.frames), 1)

    async def test_all_explicit_rejections_release_without_refund(self):
        for code in range(2, 9):
            await self.submit(request_id=f'reject-{code}')
            await self.alarm(result=code)
            self.assertEqual(self.result()['status'], 'rejected')
            self.assertEqual(self.result()['raw_result'], code)
            self.assertEqual(self.b.world['player']['stats'][11], 100)
            self.assertIsNone(self.b.skill_intent)
            self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 7)

    async def test_zero_records_cooldown_and_recovers(self):
        await self.submit(); await self.alarm(result=0)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertGreater(self.b.skill_cooldown_until, 0)
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['player']['stats'][11], 100)

    async def test_unknown_nine_recovers_and_never_means_free_rejection(self):
        await self.submit(); await self.alarm(result=9)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.result()['raw_result'], 9)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_pet_motion_distance_generation_and_resource_zero_write(self):
        await self.pet()
        actor = self.b.latest[1]
        with patch.dict(actor, target=[1, 1]), self.assertRaises(ValueError):
            await self.submit()
        owner = self.b.latest[0]['cell']
        far = [owner[0] + 9 if owner[0] < 247 else owner[0] - 9, owner[1]]
        with patch.dict(actor, cell=far, target=far), self.assertRaises(ValueError):
            await self.submit()
        for field in ('id', 'generation', 'resource'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                await self.submit(target=self.obj['target'] | {field: self.obj['target'][field] + 1})
        self.assertFalse(self.frames)

    async def test_final_guard_pet_death_zero_write(self):
        await self.pet()
        lock, task = await self.queued()
        await self.receive(delta(active=0, index=10, value=0))
        lock.release(); await task
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.frames)

    async def test_final_guard_pet_replacement_zero_write(self):
        await self.pet()
        lock, task = await self.queued()
        await self.receive(packet(storage=0, slot=0))
        lock.release(); await task
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.frames)

    async def test_confirmed_offline_retires_observation_without_rewriting_success(self):
        await self.submit(); await self.mp(); await self.alarm()
        saved = self.result()
        self.b.set_phase('reconnecting')
        self.assertIsNone(self.b._owner_cleanse_observation)
        await self.effect([(23, 8)])
        self.assertEqual(self.result(), saved)

    async def test_confirmed_receipt_replacement_never_republishes_old_operation(self):
        await self.submit(); await self.mp(); await self.alarm()
        replacement = dict(kind='other', request_id='new')
        self.b.world['skill_operation'] = replacement
        await self.effect([(23, 8)])
        self.assertEqual(self.result(), replacement)
        self.assertIsNone(self.b._owner_cleanse_observation)

    async def test_shared_pending_blocks_new_cleanse_id(self):
        await self.submit()
        with self.assertRaises(ValueError): await self.submit(request_id='parallel')
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(await self.submit(), self.result())
        with self.assertRaises(ValueError):
            await self.submit(expected=dict(skill=25, level=2, mp=100))

    async def test_pet_mp_is_not_owner_debit_or_cast_confirmation(self):
        await self.pet(); await self.submit(); await self.mp(60, kind=0); await self.alarm()
        self.assertFalse(self.result()['mp_observed'])
        self.assertFalse(self.result()['cast_confirmed'])
        self.assertEqual(self.b.world['player']['stats'][11], 100)
        self.assertEqual(self.result()['status'], 'pending')
        await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_reconnect_clears_cache_but_cleanse_history_still_blocks_cross_family(self):
        await self.submit(); await self.mp(); await self.alarm()
        self.b.reset_skill_entry()
        self.b.last_skill_operation = dict(request_id='newer-family')
        self.assertEqual(self.b.skill_requests, {})
        with self.assertRaisesRegex(ValueError, '编号'): await self.submit()
        with self.assertRaisesRegex(ValueError, '编号'):
            await self.b.cast_owner_snatcher(self.obj)
        self.assertIsNone(self.b._owner_cleanse_observation)
        self.assertEqual(len(self.frames), 1)

    async def test_target_and_other_pet_vitals_between_proofs_are_authoritative_only(self):
        await self.pet(1); await self.pet(0)
        before = deepcopy(self.b.world['pets'])
        await self.submit(); await self.alarm()
        await self.receive(delta(active=0, index=10, value=103))
        await self.receive(delta(active=1, index=10, value=104))
        await self.receive(delta(active=1, index=11, value=100))
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['mp_observed'])
        await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['pets']['0:0']['hp'], 103)
        self.assertEqual(self.b.world['pets']['0:1']['stats'][11], 100)
        for key in ('0:0', '0:1'):
            self.assertEqual(self.b.world['pets'][key]['generation'], before[key]['generation'])
            self.assertEqual(self.b.world['pets'][key]['equipment_items'], before[key]['equipment_items'])

    async def test_confirmed_pet_poison_hp_drop_allows_later_partial_end(self):
        await self.pet(); await self.submit(); await self.mp(); await self.alarm()
        await self.receive(delta(active=0, index=10, value=80))
        await self.effect([(23, 8)])
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['ended_effects_observed'], [dict(skill=23, effect=8)])
        self.assertFalse(self.result()['effects_complete'])
        self.assertFalse(self.result()['effect_end_causality_proven'])
        self.assertEqual(self.b.world['pets']['0:0']['hp'], 80)

    async def test_pet_full_bc_vitals_can_advance_but_never_confirm_cast(self):
        await self.pet(); await self.submit()
        pet = self.b.world['pets']['0:0']
        values = pet['stats'][:]
        values[10:12] = [75, 71]
        await self.receive(struct.pack('<BB14HB', 0xbc, 0, *values, pet['synergy']))
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['mp_observed'])
        await self.mp(); await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_pet_non_vital_stat_change_retires_pending(self):
        await self.pet(); await self.submit()
        await self.receive(delta(active=0, index=3, value=25))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertFalse(self.result()['mp_observed'])

    async def test_pet_max_stat_change_retires_pending(self):
        await self.pet(); await self.submit()
        await self.receive(delta(active=0, index=12, value=200))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_pet_vital_above_max_retires_pending(self):
        await self.pet(); await self.submit()
        await self.receive(delta(active=0, index=11, value=65535))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_pet_full_bc_synergy_drift_not_absorbed_as_vital_update(self):
        await self.pet(); await self.submit()
        pet = self.b.world['pets']['0:0']
        await self.receive(struct.pack('<BB14HB', 0xbc, 0, *pet['stats'], pet['synergy'] - 1))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_pet_final_guard_vital_change_still_revokes_frozen_preview(self):
        await self.pet()
        lock, task = await self.queued()
        await self.receive(delta(active=0, index=10, value=90))
        lock.release(); await task
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.frames)


if __name__ == '__main__':
    unittest.main()
