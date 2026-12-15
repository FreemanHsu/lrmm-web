"""Offline production dispatcher + real GameClient/Connection locking.

The preintegration adapter adds only the missing packet-end continuity hook.
Fixtures are synthetic/historical non-auth packets; no network or config.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

import standalone
import test_standalone
import test_pet_summon_session as fixture
import test_pet_heal_session as pet_fixture
import test_self_evasion_session as evasion_fixture
import test_selfheal_session as heal_fixture
import test_self_effect_session as effect_fixture
from test_owner_pet_session import delta
from client import GameClient
from fireball_session import FireballSession, PROFILE

WIRED = issubclass(standalone.StandaloneBridge, FireballSession)
Base = (standalone.StandaloneBridge if WIRED else
        type('FireballTestBase', (FireballSession, pet_fixture.PetHealBridge), {}))


class FireballBridge(Base):
    _pet_heal_profile = pet_fixture.PetHealBridge._pet_heal_profile
    _evasion_profile = pet_fixture.PetHealBridge._evasion_profile
    _self_effect_profile = pet_fixture.PetHealBridge._self_effect_profile

    def _fireball_profile(self):
        return deepcopy(PROFILE)

    async def on_packet(self, body, timestamp):
        await super().on_packet(body, timestamp)
        if not WIRED and self.world:
            self.check_fireball_continuity()


class FireballSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', FireballBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        rows = b''.join(struct.pack('<BBH4x', *r) for r in ((1, 1, 4), (6, 5, 70), (8, 5, 65)))
        await self.receive(b'\x4a\x03' + rows)
        player = self.b.world['player']
        player['stats'][10:14] = [100, 100, 100, 200]
        player.update(hp=100, max_hp=100, status=0)
        self.cell = self.b.latest[0]['cell'][:]
        self.spawn_packet = struct.pack('<BHHBBB H5xHHB', 0x6a, (4 << 13) | (27 << 3),
                                        (89 << 5) | 5, 0, *self.cell, 5, 100, 100, 0)
        await self.receive(self.spawn_packet)
        await self.stop_monster()
        self.obj = dict(epoch=self.b.epoch, request_id='fireball',
            expected=dict(skill=8, level=5, mp=100), target={k: self.entity()[k]
                for k in ('key', 'resource', 'entry_generation')})
        client = self.b.client
        client._self_heal_zone = client.zone
        client._self_heal_identity = object()  # Kind4 encoder must ignore it.
        client._send_self_skill_guarded = lambda *args: GameClient._send_self_skill_guarded(client, *args)
        client.send_fireball_guarded = lambda *args: GameClient.send_fireball_guarded(client, *args)
        self.frames.clear()
        self.aborted = False

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self, body):
        await self.b.on_packet(body, 200 + self.b.skill_rx_seq)

    def entity(self):
        return self.b.world['entities']['4:27']

    async def stop_monster(self):
        await self.receive(struct.pack('<BHB4BI', 0x78, (4 << 13) | 27, 5,
                                       *self.cell, *self.cell, 0))

    async def submit(self, **changes):
        return await self.b.cast_fireball(self.obj | changes)

    def result(self):
        return deepcopy(self.b.world['skill_operation'])

    def alarm_packet(self, result=1, damage=23, target=27, caster=3, skill=8):
        return struct.pack('<BHBHH', 0x99, (caster << 13) | (4 << 10) | target,
                           result, skill, damage)

    async def alarm(self, **kwargs):
        await self.receive(self.alarm_packet(**kwargs))

    async def mp(self, value=35):
        await self.receive(delta(active=3, index=11, value=value))

    async def expire(self, timer=None):
        with patch('fireball_session.REPLY_TIMEOUT', 0):
            await (self.timers.pop() if timer is None else timer)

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

    def owner_id(self, entity):
        from dataclasses import replace
        self.b.world['player']['entity_id'] = entity
        self.b._skill_effect_state = replace(self.b._skill_effect_state, entity=entity)
        self.b.world['skill_effects']['entity'] = entity

    async def test_high_source_still_binds_low_target(self):
        self.owner_id(8191)
        await self.submit()
        await self.mp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['target']['key'], '4:27')
        self.assertEqual(len(self.frames), 1)

    async def test_high_bit_change_during_queue_sends_nothing(self):
        self.owner_id(1024)
        lock, task = await self.queued()
        self.owner_id(0)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertFalse(self.frames)

    async def test_bool_owner_after_write_cannot_claim_result(self):
        self.owner_id(1)
        await self.submit()
        self.b.world['player']['entity_id'] = True
        await self.alarm()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.entity()['hp'], 100)
        self.assertEqual(len(self.frames), 1)

    async def test_out_of_domain_source_never_writes(self):
        for value in (-1, True, '1024', 0.5, 8192):
            # The effect owner is a u16. Its valid encoding alone cannot
            # authorize a role outside the world actor domain.
            self.owner_id(8192 if value == 8192 else 1)
            self.b.world['player']['entity_id'] = value
            with self.assertRaises(ValueError):
                await self.submit()
            self.assertFalse(self.frames)

    async def test_mp_then_alarm_only_two_proofs(self):
        before = deepcopy(self.b.world)
        await self.submit()
        self.assertEqual(self.entity()['hp'], 100)
        self.assertEqual(self.b.world['player'], before['player'])
        await self.mp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.entity()['hp'], 77)
        self.assertEqual(self.entity()['status'], 0)
        self.assertFalse(self.result()['death_observed'])
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(self.b.motion_attack_tainted)
        self.b.check_skill_idle()

    async def test_real_float_receive_clock_does_not_block_unchanged_target(self):
        # Production bridge.now() is a fractional monotonic millisecond value;
        # the old integer-only fixtures missed a guaranteed pre-write refusal.
        self.entity()['received_ms'] = 2167906507.630166
        result = await self.submit()
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        await self.mp();await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_alarm_first_projects_before_confirmation_and_duplicate_does_not_subtract(self):
        await self.submit()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'pending')
        self.assertEqual(self.entity()['hp'], 77)
        await self.alarm()
        self.assertEqual(self.entity()['hp'], 77)
        self.assertEqual(await self.submit(), self.result())
        await self.mp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.entity()['hp'], 77)
        events = [e for e in self.b.events if e['type'] == 'skill_damage']
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['damage'], 23)
        self.assertFalse(any(e['type'] == 'combat' for e in self.b.events))

    async def test_natural_recovery_retaliation_and_growth_allowed(self):
        await self.submit()
        await self.mp(101)
        await self.receive(delta(active=3, index=10, value=90))
        await self.receive(delta(active=3, index=0, value=250))
        await self.receive(struct.pack('<BI', 0xbe, self.b.world['player']['gold'] + 5))
        await self.mp(36)
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['player']['hp'], 90)
        self.assertFalse(self.aborted)

    async def test_nonadjacent_mp_does_not_invent_debit(self):
        await self.submit()
        await self.mp(101)
        await self.mp(35)
        await self.alarm()
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['mp_observed'])
        await self.expire()
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_death_before_mp_and_alarm_preserves_zero_and_records_death(self):
        await self.submit()
        await self.receive(struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 1, *self.cell))
        self.assertEqual(self.result()['status'], 'pending')
        self.assertTrue(self.result()['death_observed'])
        await self.receive(delta(active=3, index=0, value=250))
        import test_gameplay
        await self.receive(test_gameplay.packet(0x70))
        self.assertTrue(self.b.world['drops'])
        await self.mp()
        await self.alarm(damage=500)
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual((self.entity()['hp'], self.entity()['status']), (0, 1))
        self.assertFalse(self.aborted)

    async def test_damage_clamps_hp_but_does_not_invent_death_status(self):
        await self.submit()
        await self.alarm(damage=500)
        self.assertEqual((self.entity()['hp'], self.entity()['status']), (0, 0))
        await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_replacement_does_not_receive_old_damage(self):
        await self.submit()
        await self.mp()
        await self.receive(self.spawn_packet)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        await self.alarm()
        self.assertEqual(self.entity()['hp'], 100)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_remove_closes_without_retargeting(self):
        await self.submit()
        await self.receive(struct.pack('<BH', 0x6d, (4 << 13) | (27 << 3)))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        await self.alarm()
        self.assertNotIn('4:27', self.b.world['entities'])
        self.assertTrue(self.aborted)

    async def test_wrong_alarm_and_stale_sequences_do_not_project(self):
        await self.submit()
        for kwargs in ({'target': 28}, {'caster': 2}, {'skill': 6}):
            await self.alarm(**kwargs)
        self.b.observe_skill_alarm(self.alarm_packet())  # Same RX watermark.
        self.assertEqual(self.entity()['hp'], 100)
        self.assertFalse(self.result()['success_observed'])
        await self.alarm()
        await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_conflicting_success_preserves_first_damage_and_recovers(self):
        await self.submit()
        await self.alarm()
        await self.alarm(damage=24)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.result()['damage'], 23)
        self.assertEqual(self.entity()['hp'], 77)
        self.assertTrue(self.aborted)

    async def test_early_rejections_no_tail_no_cooldown(self):
        for result in range(2, 9):
            await self.submit(request_id=f'reject-{result}')
            with patch('fireball_session.fireball_damage_alarm', side_effect=AssertionError('failure tail')):
                await self.alarm(result=result, damage=65535)
            self.assertEqual(self.result()['status'], 'rejected')
            self.assertNotIn('damage', self.result())
            self.assertEqual(self.entity()['hp'], 100)
            self.b.check_skill_idle()
        self.assertEqual(self.b.skill_cooldown_until, 0)
        self.assertFalse(self.aborted)

    async def test_mp_then_rejection_conflicts(self):
        await self.submit()
        await self.mp()
        await self.alarm(result=3)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_unknown_recovers_zero_retry_with_cooldown(self):
        await self.submit()
        await self.alarm(result=14, damage=65535)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertNotIn('damage', self.result())
        self.assertEqual(self.b.skill_cooldown_until, self.result()['started_ms'] + 3500)
        self.assertEqual(await self.submit(), self.result())
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_capture_hint_is_pure_current_and_exact(self):
        self.assertIsNone(self.b.fireball_capture_level(self.alarm_packet()))
        await self.submit()
        self.assertIsNone(self.b.fireball_capture_level(self.alarm_packet()))
        self.b.skill_rx_seq += 1
        before = self.result(), deepcopy(self.entity()), len(self.b.events), self.b._fireball_operation['sequence']
        self.assertEqual(self.b.fireball_capture_level(self.alarm_packet()), 5)
        self.assertEqual(self.b.fireball_capture_level(self.alarm_packet()), 5)
        for body in (b'bad', self.alarm_packet(result=0), self.alarm_packet(target=28), self.alarm_packet(skill=6)):
            self.assertIsNone(self.b.fireball_capture_level(body))
        self.assertEqual(before, (self.result(), self.entity(), len(self.b.events), self.b._fireball_operation['sequence']))
        self.entity()['entry_generation'] += 1
        self.assertIsNone(self.b.fireball_capture_level(self.alarm_packet()))
        self.assertEqual(self.result()['status'], 'pending')

    async def test_queued_write_rechecks_world_zero_frames(self):
        lock, task = await self.queued()
        self.b.world['player']['stats'][11] = 99
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertFalse(self.frames)
        self.assertTrue(self.aborted)

    async def test_queued_reply_not_proof_and_fresh_write_floor(self):
        lock, task = await self.queued()
        await self.alarm()
        floor = self.b.skill_rx_seq
        self.assertEqual(self.entity()['hp'], 100)
        lock.release()
        self.assertEqual((await task)['status'], 'pending')
        self.assertEqual(self.b._fireball_operation['sequence'], floor)
        await self.mp()
        self.assertEqual(self.result()['status'], 'pending')
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_cancel_during_locked_send_closes_once_without_write(self):
        lock, task = await self.queued()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        lock.release()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertFalse(self.frames)

    async def test_send_timeout_zero_write(self):
        with patch('fireball_session.SEND_TIMEOUT', 0):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertFalse(self.frames)
        self.assertTrue(self.aborted)

    async def test_partial_then_new_epoch_timer_never_aborts_new_zone(self):
        await self.submit()
        await self.alarm()
        timer = self.timers.pop()
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.reset_skill_entry()
        before = deepcopy(self.b.world), len(self.b.events)
        await self.expire(timer)
        self.assertEqual(before, (self.b.world, len(self.b.events)))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.result()['prior_session'])
        self.assertFalse(self.aborted)
        with self.assertRaises(ValueError): await self.submit(epoch=self.b.epoch)
        self.assertEqual(len(self.frames), 1)

    async def test_owner_revoked_only_old_context_recovers(self):
        await self.submit()
        self.b.owner_pet_context = None
        self.b.check_fireball_continuity()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_new_generation_does_not_abort_new_entry(self):
        await self.submit()
        self.b.entry_generation += 1
        self.b.check_fireball_continuity()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.aborted)

    async def test_dedup_exact_payload_and_cross_skill_ids(self):
        self.assertEqual(*(await asyncio.gather(self.submit(), self.submit())))
        with self.assertRaises(ValueError): await self.submit(expected=self.obj['expected'] | {'mp': 99})
        with self.assertRaises(ValueError): await self.submit(target=self.obj['target'] | {'resource': 90})
        for method, expected in ((self.b.cast_self_heal, dict(skill=6, level=5)),
                (self.b.cast_self_evasion, dict(skill=1, level=1, mp=100)),
                (self.b.cast_self_effect, dict(skill=1, level=1, mp=100)),
                (self.b.cast_pet_heal, {})):
            with self.assertRaises(ValueError):
                await method(dict(epoch=self.b.epoch, request_id='fireball', expected=expected))
        self.assertEqual(len(self.frames), 1)

    async def test_foreign_history_and_shared_request_limit(self):
        self.b._pet_heal_history = dict(request_id='foreign')
        with self.assertRaises(ValueError): await self.submit(request_id='foreign')
        self.b.skill_requests.update({f'old-{i}': dict(kind='self_heal') for i in range(256)})
        with self.assertRaises(ValueError): await self.submit()
        self.assertFalse(self.frames)

    async def test_schema_profile_position_and_business_fail_closed(self):
        for changes in ({'epoch': True}, {'epoch': 2**53}, {'identity': 1}, {'request_id': '汉'},
                {'expected': self.obj['expected'] | {'mp': True}},
                {'expected': self.obj['expected'] | {'cost': 65}},
                {'target': self.obj['target'] | {'key': '4:01'}},
                {'target': self.obj['target'] | {'key': '4:1024'}},
                {'target': self.obj['target'] | {'entry_generation': True}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError): await self.submit(**changes)
        for profile in (None, PROFILE | {'max_distance': 9}, PROFILE | {'skill': True}):
            with patch.object(self.b, '_fireball_profile', return_value=profile), self.assertRaises(ValueError):
                await self.submit()
        for key, value in (('motion_proof', False), ('motion_attack_tainted', True), ('pending', object()),
                           ('inventory_intent', object()), ('growth_pending', object())):
            with patch.object(self.b, key, value), self.assertRaises(ValueError): await self.submit()
        for change in ({'target': [0, 0]}, {'hp': 0}, {'status': 1},
                       {'cell': [True, 0]}, {'entry_generation': 999}):
            with patch.dict(self.entity(), change), self.assertRaises(ValueError): await self.submit()
        with patch.dict(self.b.latest[0], {'position_valid': False}), self.assertRaises(ValueError): await self.submit()
        self.assertFalse(self.frames)
        self.assertIsNone(FireballSession._fireball_profile(self.b))

    async def test_static_spawn_without_motion_is_valid_but_incomplete_motion_is_not(self):
        await self.receive(self.spawn_packet)
        self.obj['target']['entry_generation'] = self.entity()['entry_generation']
        self.assertNotIn('target', self.entity())
        with patch.dict(self.entity(), {'deadline': 0}), self.assertRaises(ValueError):
            await self.submit()
        self.assertEqual((await self.submit())['status'], 'pending')

    async def test_moving_target_binds_current_revision_and_both_endpoints(self):
        x, y = self.cell
        self.entity().update(cell=[x-8,y], target=[x-7,y])
        with self.assertRaises(ValueError):
            await self.submit()
        self.obj['expected']['target_motion_revision'] = self.entity()['motion_revision']
        for endpoint in ([x-9,y], [x+3,y+9]):
            with patch.dict(self.entity(), target=endpoint), self.assertRaises(ValueError):
                await self.submit()
        with patch.dict(self.entity(), motion_revision=99), self.assertRaises(ValueError):
            await self.submit()
        self.assertFalse(self.frames)
        self.entity()['target'] = [x-2,y+4]
        lock, task = await self.queued()
        self.entity()['motion_revision'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertFalse(self.frames)

    async def test_in_range_segment_can_hit_without_changing_reported_coordinates(self):
        x, y = self.cell
        self.entity().update(cell=[x-8,y], target=[x-2,y+6])
        self.obj['expected']['target_motion_revision'] = self.entity()['motion_revision']
        await self.submit()
        await self.mp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.entity()['cell'], [x-8,y])
        self.assertEqual(self.entity()['target'], [x-2,y+6])
        self.assertEqual(len(self.frames), 1)

    async def prepare_owner_segment(self):
        from test_map_collision_session import resource
        self.b.reset_map_collision(resource(self.b.world['map']))
        target = [self.cell[0]+2, self.cell[1]]
        actors = self.b.owner_move_plan().public()['actors']
        actors[0]['target'] = target
        await self.b.api_post('/api/move', dict(epoch=self.b.epoch, actors=actors))
        await self.receive(bytes((0x75, *self.cell, *target)) + struct.pack('<I', 12345))
        self.frames.clear()
        proof = self.b.owner_motion_state()
        self.assertTrue(proof['confirmed'])
        self.obj['expected'].update(target_motion_revision=self.entity()['motion_revision'],
                                    move_generation=proof['generation'])

    async def test_postwrite_owner_range_is_not_arrival_or_a_license_to_retarget(self):
        await self.prepare_owner_segment()
        before = deepcopy(self.b.latest[0])
        with patch.dict(self.obj['expected'], move_generation=77), self.assertRaises(ValueError):
            await self.submit()
        with patch.dict(self.entity(), target=[self.cell[0]+1,self.cell[1]]), self.assertRaises(ValueError):
            await self.submit()
        self.assertFalse(self.frames)
        await self.submit()
        await self.mp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.latest[0], before)
        self.assertNotEqual(before['cell'], before['target'])
        self.assertEqual(len(self.frames), 1)

    async def test_collision_replacement_before_write_invalidates_owner_range(self):
        await self.prepare_owner_segment()
        lock, task = await self.queued()
        self.b.world['map_collision'] = deepcopy(self.b.world['map_collision'])
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertFalse(self.frames)

    async def test_distance_inclusive_eight_and_shared_cooldown(self):
        origin = self.cell
        far = [origin[0] - 9, origin[1] - 9]
        with patch.dict(self.entity(), {'cell': far, 'target': far}), self.assertRaises(ValueError):
            await self.submit()
        edge = [origin[0] - 8, origin[1] - 8]
        with patch.dict(self.entity(), {'cell': edge, 'target': edge}):
            await self.submit()
        await self.mp()
        await self.alarm()
        with self.assertRaises(ValueError):
            await self.b.cast_self_heal(dict(epoch=self.b.epoch, request_id='cd', expected=dict(skill=6, level=5)))
        self.assertEqual(len(self.frames), 1)

    async def test_miss_keeps_connection_and_cooldown_and_ignores_failure_tail(self):
        await self.submit()
        with patch('fireball_session.fireball_damage_alarm', side_effect=AssertionError('failure tail')):
            await self.alarm(result=0, damage=65535)
        self.assertEqual(self.result()['status'], 'rejected')
        self.assertNotIn('damage', self.result())
        self.assertEqual(self.b.skill_cooldown_until, self.result()['started_ms'] + 3500)
        self.assertFalse(self.aborted)
        self.assertEqual(self.entity()['hp'], 100)
        self.assertEqual(self.b.world['player']['stats'][11], 100)
        self.assertEqual(await self.submit(), self.result())
        self.b.check_skill_idle()
        with self.assertRaises(ValueError):
            await self.submit(request_id='during-cooldown')
        self.assertEqual(len(self.frames), 1)

    async def test_miss_after_debit_is_a_conflict_and_recovers(self):
        await self.submit()
        await self.mp()
        await self.alarm(result=0)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_unknown_nine_recovers_without_cd(self):
        await self.submit()
        await self.alarm(result=9)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.b.skill_cooldown_until, 0)
        self.assertTrue(self.aborted)

    async def test_queued_target_replacement_writes_zero_frames(self):
        lock, task = await self.queued()
        await self.receive(self.spawn_packet)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_late_drain_error_never_aborts_replacement_context(self):
        async def replace():
            self.b.client.zone = object()
            self.b.world = deepcopy(self.b.world)
            self.b.epoch += 1
            self.b.reset_skill_entry()
            self.replacement = deepcopy(self.b.world), len(self.b.events)
            raise OSError('synthetic old drain failure')
        self.drain_hook = replace
        self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertEqual((self.b.world, len(self.b.events)), self.replacement)
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_confirmation_during_drain_then_error_stays_confirmed(self):
        async def confirm():
            await self.alarm()
            await self.mp()
            raise OSError('synthetic late error')
        self.drain_hook = confirm
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(self.entity()['hp'], 77)
        self.assertEqual(len(self.frames), 1)

    async def test_history_hidden_for_new_character(self):
        await self.submit()
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.world['player']['name'] = 'other'
        self.b.client.character['name'] = 'other'
        self.b.reset_skill_entry()
        self.assertIsNone(self.result())
        self.assertFalse(self.aborted)

    async def test_invalid_hp_cannot_latch_confirmed_before_projection(self):
        await self.submit()
        await self.mp()
        self.entity()['hp'] = True
        await self.alarm()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)



class OriginalPetHealRegression(pet_fixture.PetHealSessionTests):
    async def asyncSetUp(self):
        with patch.object(pet_fixture, 'PetHealBridge', FireballBridge):
            await super().asyncSetUp()


class OriginalHealRegression(heal_fixture.SelfHealSessionTests):
    async def asyncSetUp(self):
        patched = patch.object(standalone, 'StandaloneBridge', FireballBridge)
        patched.start()
        self.addCleanup(patched.stop)
        await super().asyncSetUp()


class OriginalEvasionRegression(evasion_fixture.SelfEvasionSessionTests):
    async def asyncSetUp(self):
        with patch.object(evasion_fixture, 'EvasionBridge', FireballBridge):
            await super().asyncSetUp()


class OriginalSelfEffectRegression(effect_fixture.SelfEffectSessionTests):
    async def asyncSetUp(self):
        with patch.object(evasion_fixture, 'EvasionBridge', FireballBridge):
            await super().asyncSetUp()


if __name__ == '__main__':
    unittest.main()
