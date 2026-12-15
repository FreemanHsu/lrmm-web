"""Synthetic offline production dispatcher + actual Connection write lock.

No account, network, current cache or live server is used. Existing fixtures
supply full role/asset state; packets retain production float receive clocks.
"""
import _paths
import asyncio
from copy import deepcopy
import json
import struct
import unittest
from unittest.mock import patch

from client import GameClient
from monster_stun_session import MonsterStunSession, PROFILE
from monster_stun_profiles import profile
from skill_cast import monster_stun_request
import standalone
import test_fireball_session as fixture


class MonsterStunSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.FireballSessionTests.asyncSetUp(self)
        rows = b''.join(struct.pack('<BBH4x', *r) for r in
                        ((1, 1, 4), (4, 6, 105), (6, 5, 70), (8, 5, 65)))
        await self.receive(b'\x4a\x04' + rows)
        client = self.b.client
        client.send_monster_stun_guarded = lambda *args: GameClient.send_monster_stun_guarded(client, *args)
        self.obj.update(request_id='stun', expected=dict(skill=4, level=6, mp=100))
        self.frames.clear()

    asyncTearDown = fixture.FireballSessionTests.asyncTearDown
    entity = fixture.FireballSessionTests.entity
    stop_monster = fixture.FireballSessionTests.stop_monster
    result = fixture.FireballSessionTests.result
    queued = fixture.FireballSessionTests.queued
    alarm = fixture.FireballSessionTests.alarm

    async def receive(self, body):
        await self.b.on_packet(body, 2167906507.630166 + self.b.skill_rx_seq)

    def alarm_packet(self, result=1, damage=65535, target=27, caster=3, skill=4):
        return fixture.FireballSessionTests.alarm_packet(self, result, damage, target, caster, skill)

    async def mp(self, value=10):
        await fixture.FireballSessionTests.mp(self, value)

    async def submit(self, **changes):
        return await self.b.api_post('/api/skill/monster-stun', self.obj | changes)

    async def expire(self, timer=None):
        with patch('monster_stun_session.REPLY_TIMEOUT', 0):
            await (self.timers.pop() if timer is None else timer)

    def observation(self):
        return deepcopy(self.entity()['skill_observations'])

    async def end(self, skill=4, effect=4, action=1, target=27, kind=4):
        await self.receive(struct.pack('<BBHBBBB', 0x45, kind, target, action, 1, skill, effect))

    def assert_unknown(self):
        state = self.observation()
        self.assertIs(state['complete'], False)
        self.assertEqual(state['active_skills'], [])
        self.assertEqual(state['ended_skills'], [])

    owner_id = fixture.FireballSessionTests.owner_id
    test_bool_owner_after_write_cannot_claim_result = fixture.FireballSessionTests.test_bool_owner_after_write_cannot_claim_result
    test_high_source_still_binds_low_target = fixture.FireballSessionTests.test_high_source_still_binds_low_target
    test_high_bit_change_during_queue_sends_nothing = fixture.FireballSessionTests.test_high_bit_change_during_queue_sends_nothing
    test_out_of_domain_source_never_writes = fixture.FireballSessionTests.test_out_of_domain_source_never_writes

    async def test_production_api_profile_unique_wire_and_two_proofs(self):
        self.assertIsInstance(self.b, MonsterStunSession)
        self.assertEqual(standalone.StandaloneBridge._monster_stun_profile(self.b), profile())
        self.assertEqual(self.b.state()['monster_stun_capability'], PROFILE)
        self.assert_unknown()
        before = deepcopy(self.b.world)
        receipt = await self.submit()
        self.assertEqual(receipt['status'], 'pending')
        # Connection framing is real, not a mocked sender.
        from protocol import crypt
        self.assertEqual(len(self.frames), 1)
        frame = self.frames[0]
        self.assertEqual(crypt(frame[3:], frame[2], self.b.client.zone.mix)[4:], monster_stun_request(27))
        self.assertEqual(self.b.world['player'], before['player'])
        await self.mp(); await self.alarm()
        result = self.result()
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(result['expected'], dict(mp=100, cost=90))
        self.assertNotIn('damage', result); self.assertNotIn('value', result)
        self.assertEqual(self.entity()['hp'], 100)
        self.assertEqual(await self.submit(), result)
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.skill_cooldown_until, result['started_ms'] + 6500)
        self.assertEqual(self.observation()['active_skills'], [4])
        self.assertFalse(any(e['type'] in ('skill_damage', 'combat') for e in self.b.events))

    async def test_alarm_first_projects_full_entity_before_mp_without_timer(self):
        await self.submit(); await self.alarm()
        self.assertEqual(self.result()['status'], 'pending')
        first = self.observation()
        self.assertEqual(first['active_skills'], [4]); self.assertFalse(first['complete'])
        event = [e for e in self.b.events if e['type'] == 'entity'][-1]
        self.assertEqual(event['entity'], self.entity()); self.assertEqual(event['epoch'], self.b.epoch)
        self.assertEqual(event['entity']['entry_generation'], self.obj['target']['entry_generation'])
        self.assertEqual(len(self.timers), 1, 'only receipt expiry, no effect timer')
        await self.alarm(); self.assertEqual(self.observation(), first)
        await self.mp(); self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.state()['world']['entities']['4:27']['skill_observations'], first)

    async def test_end_before_mp_latches_end_duplicate99_cannot_restart(self):
        await self.submit(); await self.alarm(); await self.end(effect=99)
        state = self.observation()
        self.assertEqual(state['ended_skills'], [4]); self.assertEqual(state['active_skills'], [])
        await self.alarm(); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed'); self.assertEqual(self.observation(), state)
        await self.end(); self.assertEqual(self.observation()['ended_skills'], [4])

    async def test_end_before_success_does_not_ack_then_current99_starts(self):
        await self.submit(); await self.end()
        self.assertFalse(self.result()['success_observed'])
        self.assertEqual(self.observation()['ended_skills'], [4])
        await self.alarm(); self.assertEqual(self.observation()['active_skills'], [4])
        self.assertEqual(self.result()['status'], 'pending')
        await self.mp(); self.assertEqual(self.result()['status'], 'confirmed')

    async def test_end_routing_unknown_action_and_other_skill(self):
        await self.submit(); await self.alarm(); await self.mp()
        for changes in (dict(skill=11), dict(target=28), dict(kind=2)):
            await self.end(**changes)
            self.assertEqual(self.observation()['active_skills'], [4])
        await self.end(action=0); self.assert_unknown()
        await self.end(action=255); self.assert_unknown()
        await self.end(); self.assertEqual(self.observation()['ended_skills'], [4])
        self.assertTrue(any(e['type'] == 'skill_effects_other' for e in self.b.events))

    async def test_uncontrolled99_and_remote9a_never_start(self):
        await self.alarm(); self.assert_unknown()
        # Existing strict capture remains diagnostic; no remote state route.
        self.b.capture_packets = True
        body = struct.pack('<BHHBHHB', 0x9a, (3 << 13) | 4, (4 << 13) | 27, 1, 4, 65535, 6)
        await self.receive(body); self.assert_unknown()
        event = [e for e in self.b.events if e['type'] == 'skill_broadcast'][-1]
        self.assertEqual(event['skill'], 4); self.assertEqual(event['level'], 6)
        self.assertNotIn('value', event); self.assertNotIn('damage', event)
        self.assertNotIn('data', event)
        await self.submit()
        for changes in (dict(target=28), dict(caster=2), dict(skill=8)):
            await self.alarm(**changes)
        self.assert_unknown(); self.assertFalse(self.result()['success_observed'])

    async def test_pending_remove_and_reentry_never_ack_new_generation(self):
        await self.submit(); await self.alarm()
        await self.receive(struct.pack('<BH', 0x6d, (4 << 13) | (27 << 3)))
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)
        self.assertNotIn('4:27', self.b._monster_observations)
        await self.receive(self.spawn_packet)
        self.assert_unknown(); await self.mp(); await self.alarm()
        self.assert_unknown(); self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_replacement_discards_state_and_closes_pending(self):
        await self.submit(); await self.alarm()
        generation = self.entity()['entry_generation']
        await self.receive(self.spawn_packet)
        self.assertGreater(self.entity()['entry_generation'], generation)
        self.assert_unknown(); self.assertEqual(self.result()['status'], 'unconfirmed')
        await self.mp(); await self.alarm(); self.assert_unknown()

    async def test_same_generation_death_preserves_receipt_without_active_display(self):
        await self.submit(); await self.alarm()
        await self.receive(struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 1, *self.cell))
        self.assert_unknown(); self.assertTrue(self.result()['death_observed'])
        await self.alarm(); await self.mp(); await self.end()
        self.assertEqual(self.result()['status'], 'confirmed'); self.assert_unknown()
        self.assertEqual(self.entity()['hp'], 0)

    async def test_death_before99_does_not_resurrect_observation(self):
        await self.submit()
        await self.receive(struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 1, *self.cell))
        await self.mp(); await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed'); self.assert_unknown()

    async def test_shared_lock_and_cross_api_id_in_both_directions(self):
        await self.submit()
        with self.assertRaises(ValueError):
            await self.b.cast_fireball(self.obj | dict(request_id='other', expected=dict(skill=8, level=5, mp=100)))
        for method, expected in ((self.b.cast_fireball, dict(skill=8, level=5, mp=100)),
                (self.b.cast_self_heal, dict(skill=6, level=5)),
                (self.b.cast_self_evasion, dict(skill=1, level=1, mp=100)),
                (self.b.cast_self_effect, dict(skill=1, level=1, mp=100)),
                (self.b.cast_pet_heal, dict(skill=6, level=5, mp=100, hp=1, max_hp=2))):
            with self.assertRaises(ValueError): await method(self.obj | dict(expected=expected))
        await self.alarm(result=3)
        with self.assertRaises(ValueError):
            await self.b.cast_fireball(self.obj | dict(expected=dict(skill=8, level=5, mp=100)))
        ball = self.obj | dict(request_id='ball', expected=dict(skill=8, level=5, mp=100))
        await self.b.cast_fireball(ball)
        with self.assertRaises(ValueError): await self.submit(request_id='ball')
        with self.assertRaises(ValueError): await self.submit(request_id='new')
        await self.alarm(skill=8, damage=23); await self.mp(35)
        self.assertEqual(self.result()['kind'], 'fireball'); self.assertEqual(self.entity()['hp'], 77)
        self.assertEqual(self.result()['status'], 'confirmed'); self.assertEqual(len(self.frames), 2)

    async def test_confirmed_active_gates_new_cast_until_server_end(self):
        await self.submit(); await self.mp(); await self.alarm()
        await self.mp(100); self.b.skill_cooldown_until = 0
        with self.assertRaises(ValueError): await self.submit(request_id='second')
        await self.end()
        self.assertEqual((await self.submit(request_id='second'))['status'], 'pending')
        self.assertEqual(len(self.frames), 2)

    async def test_float_and_observation_metadata_do_not_break_queued_guard(self):
        lock, task = await self.queued()
        self.entity()['received_ms'] += 0.75
        await self.end(skill=11)
        lock.release()
        self.assertEqual((await task)['status'], 'pending'); self.assertEqual(len(self.frames), 1)
        await self.mp(); await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_profile_schema_and_private_fields_fail_closed(self):
        for changes in (dict(uid=1), dict(raw='98'), dict(epoch=True),
                dict(expected=self.obj['expected'] | dict(skill=11)),
                dict(expected=self.obj['expected'] | dict(level=5)),
                dict(expected=self.obj['expected'] | dict(mp=True)),
                dict(target=self.obj['target'] | dict(uid=1)),
                dict(target=self.obj['target'] | dict(entry_generation=True))):
            with self.subTest(changes=changes), self.assertRaises(ValueError): await self.submit(**changes)
        for config in (None, PROFILE | dict(duration_ms=5501), PROFILE | dict(mp_cost=89)):
            with patch.object(self.b, '_monster_stun_profile', return_value=config), self.assertRaises(ValueError):
                await self.submit()
        self.assertIsNone(MonsterStunSession._monster_stun_profile(self.b))
        self.assertEqual(self.frames, [])

    async def test_authoritative_target_and_asset_queued_changes_never_write(self):
        lock, task = await self.queued()
        self.entity()['hp'] = 99
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed'); self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_new_entry_clears_observations_without_backfilling_ack(self):
        await self.submit(); await self.alarm()
        timer = self.timers.pop()
        self.b.epoch += 1; self.b.world = deepcopy(self.b.world)
        self.b.reset_skill_entry()
        self.assert_unknown()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.result()['prior_session'])
        before = deepcopy(self.b.world), len(self.b.events)
        await self.expire(timer)
        self.assertEqual(before, (self.b.world, len(self.b.events))); self.assertFalse(self.aborted)
        await self.mp(); await self.alarm(); self.assert_unknown()
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_phase_reset_rejects_buffered_end_and_alarm(self):
        await self.submit(); await self.alarm(); await self.mp()
        self.b.set_phase('reconnecting')
        self.assert_unknown()
        await self.end(); await self.alarm(); self.assert_unknown()

    async def test_phase_reset_ignores_npc_and_replaced_monster_observations(self):
        await self.submit(); await self.alarm(); await self.mp()
        npc = dict(kind=5, id=3, resource=90)
        self.b.world['entities']['5:3'] = npc
        before_npc = deepcopy(npc)
        self.b.set_phase('reconnecting')
        self.assert_unknown()
        self.assertEqual(npc, before_npc)
        self.assertEqual(self.b._monster_observations, {})

    async def test_invalidation_never_projects_old_observation_on_new_generation(self):
        await self.submit(); await self.alarm(); await self.mp()
        self.entity()['entry_generation'] += 1
        self.entity().pop('skill_observations')
        before = deepcopy(self.entity())
        self.b.invalidate_monster_observations()
        self.assertEqual(self.entity(), before)
        self.assertEqual(self.b._monster_observations, {})

    async def test_context_replacements_do_not_mutate_or_abort_replacement(self):
        await self.submit()
        self.b.client.zone = object()
        self.b.world = deepcopy(self.b.world)
        before = deepcopy(self.b.world)
        await self.alarm(); await self.end()
        self.assertEqual(before, self.b.world); self.assertFalse(self.aborted)
        self.assertEqual(self.b.last_skill_operation['status'], 'unconfirmed')

    async def test_failure_capture_always_redacts_stun_tail(self):
        self.b.capture_packets = True
        await self.submit(); await self.alarm()
        record = json.loads((standalone.RUNTIME / 'transition-packets.ndjson').read_text().splitlines()[-1])
        self.assertEqual(record['data'][-4:], '0000'); self.assertEqual(len(record['redactions']), 1)
        self.assertNotIn('damage', self.result()); self.assertEqual(self.entity()['hp'], 100)

    async def test_rejection_after_mp_conflicts_and_clears_observations(self):
        await self.submit(); await self.mp(); await self.alarm(result=3)
        self.assertEqual(self.result()['status'], 'conflict'); self.assertTrue(self.aborted)
        self.assert_unknown(); self.assertEqual(len(self.frames), 1)

    async def test_zero_and_blocked_are_unconfirmed_with_cooldown(self):
        await self.submit(); await self.alarm(result=14)
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)
        self.assertEqual(self.b.skill_cooldown_until, self.result()['started_ms'] + 6500)
        self.assertNotIn('damage', self.result()); self.assert_unknown()
        self.assertEqual(await self.submit(), self.result()); self.assertEqual(len(self.frames), 1)

    async def test_natural_mp_recovery_uses_adjacent_ninety(self):
        await self.submit(); await self.mp(101); await self.mp(11); await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_nonadjacent_debit_times_out_without_effect_ack(self):
        await self.submit(); await self.mp(101); await self.mp(10); await self.alarm()
        self.assertEqual(self.result()['status'], 'pending'); self.assertFalse(self.result()['mp_observed'])
        await self.expire(); self.assertTrue(self.aborted); self.assert_unknown()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertEqual(len(self.frames), 1)

    async def test_send_timeout_zero_write(self):
        with patch('monster_stun_session.SEND_TIMEOUT', 0):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertEqual(self.frames, []); self.assertTrue(self.aborted)

    async def test_moving_and_newborn_entry_reset_observation_generation(self):
        await self.submit(); await self.alarm(); await self.mp()
        old = self.entity()['entry_generation']
        moving = struct.pack('<BHHB4BIH5xHHB', 0x6c, (4 << 13) | 27,
                             (89 << 5) | 5, 0, *self.cell, *self.cell, 0, 5, 100, 100, 0)
        await self.receive(moving)
        self.assert_unknown(); self.assertGreater(self.entity()['entry_generation'], old)
        await self.end(); self.assertEqual(self.observation()['ended_skills'], [4])
        old = self.entity()['entry_generation']
        await self.receive(b'\x6b' + self.spawn_packet[1:])
        self.assert_unknown(); self.assertGreater(self.entity()['entry_generation'], old)
        self.assertEqual(self.result()['status'], 'confirmed', 'old receipt is read-only')

    async def test_business_locks_and_authoritative_geometry_remain_strict(self):
        for key, value in (('motion_proof', False), ('motion_attack_tainted', True),
                           ('pending', object()), ('inventory_intent', object()), ('growth_pending', object())):
            with patch.object(self.b, key, value), self.assertRaises(ValueError): await self.submit()
        for change in ({'cell': [True, 0]}, {'hp': 0}, {'status': 1}, {'resource': 90},
                       {'target': [0, 0]}, {'entry_generation': 999}, {'hp': 1.5}):
            with patch.dict(self.entity(), change), self.assertRaises(ValueError): await self.submit()
        with patch.dict(self.b.latest[0], {'position_valid': False}), self.assertRaises(ValueError):
            await self.submit()
        far = [self.cell[0] - 9, self.cell[1] - 9]
        with patch.dict(self.entity(), {'cell': far, 'target': far}), self.assertRaises(ValueError):
            await self.submit()
        edge = [self.cell[0] - 8, self.cell[1] - 8]
        with patch.dict(self.entity(), {'cell': edge, 'target': edge}):
            self.assertEqual((await self.submit())['status'], 'pending')
        self.assertEqual(len(self.frames), 1)

    async def test_queued_alarm_not_ack_and_write_floor_renewed(self):
        lock, task = await self.queued()
        await self.alarm(); floor = self.b.skill_rx_seq
        self.assert_unknown(); lock.release()
        self.assertEqual((await task)['status'], 'pending')
        self.assertEqual(self.b._monster_stun_operation['sequence'], floor)
        await self.mp(); self.assertEqual(self.result()['status'], 'pending')
        await self.alarm(); self.assertEqual(self.result()['status'], 'confirmed')

    async def test_concurrent_dedup_and_changed_payload_never_resends(self):
        self.assertEqual(*(await asyncio.gather(self.submit(), self.submit())))
        for changes in (dict(expected=self.obj['expected'] | dict(mp=99)),
                        dict(target=self.obj['target'] | dict(resource=90))):
            with self.assertRaises(ValueError): await self.submit(**changes)
        self.assertEqual(len(self.frames), 1)

    async def test_early_rejections_preserve_tail_and_unlock(self):
        for result in range(2, 9):
            await self.submit(request_id=f'reject-{result}'); await self.alarm(result=result)
            self.assertEqual(self.result()['status'], 'rejected'); self.assertNotIn('damage', self.result())
            self.b.check_skill_idle(); self.assert_unknown()
        self.assertEqual(self.b.skill_cooldown_until, 0); self.assertFalse(self.aborted)

    async def test_zero_result_is_uncertain_not_rejection(self):
        await self.submit(); await self.alarm(result=0)
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)
        self.assertEqual(self.b.skill_cooldown_until, self.result()['started_ms'] + 6500)
        self.assert_unknown()

    async def test_nine_result_recovers_without_fabricated_cooldown(self):
        await self.submit(); await self.alarm(result=9)
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)
        self.assertEqual(self.b.skill_cooldown_until, 0); self.assert_unknown()

    async def test_old_client_cannot_receive_ack_or_end(self):
        await self.submit(); await self.alarm()
        from types import SimpleNamespace
        self.b.client = SimpleNamespace(zone=self.b.client.zone, character=self.b.client.character)
        before = deepcopy(self.b.world)
        await self.mp(); await self.alarm(); await self.end()
        self.assertEqual(self.result(), before['skill_operation'])
        self.assertEqual(self.observation(), before['entities']['4:27']['skill_observations'])
        self.assertFalse(self.aborted)

    async def _queued_fireball(self):
        obj = self.obj | dict(request_id='ball', expected=dict(skill=8, level=5, mp=100))
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.b.api_post('/api/skill/fireball', obj))
        for _ in range(30):
            if self.b.skill_intent is not None: break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b._fireball_active())
        return lock, task

    async def test_original_fireball_queued45_observation_change_still_writes(self):
        lock, task = await self._queued_fireball()
        await self.end(); self.entity()['received_ms'] += 0.5
        lock.release()
        self.assertEqual((await task)['status'], 'pending'); self.assertEqual(len(self.frames), 1)
        await self.mp(35); await self.alarm(skill=8, damage=23)
        self.assertEqual(self.result()['status'], 'confirmed'); self.assertEqual(self.entity()['hp'], 77)
        self.assertEqual(self.observation()['ended_skills'], [4])

    async def test_original_fireball_queued_authoritative_change_still_refused(self):
        lock, task = await self._queued_fireball()
        await self.end(); self.entity()['hp'] = 99
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed'); self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_partial_observation_does_not_freeze_server_movement(self):
        await self.submit(); await self.alarm()
        target = [self.cell[0] - 1, self.cell[1]]
        await self.receive(struct.pack('<BHB4BI', 0x78, (4 << 13) | 27, 5,
                                       *self.cell, *target, 1234))
        self.assertEqual(self.entity()['target'], target)
        self.assertEqual(self.observation()['active_skills'], [4])
        await self.mp(); self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_wider_visible6c_id_is_preserved_without_enabling_fixed_target(self):
        moving = struct.pack('<BHHB4BIH5xHHB', 0x6c, (4 << 13) | 2048,
                             (89 << 5) | 5, 0, *self.cell, *self.cell, 0, 5, 100, 100, 0)
        await self.receive(moving)
        entity = self.b.world['entities']['4:2048']
        self.assertEqual(entity['hp'], 100); self.assertNotIn('skill_observations', entity)
        with self.assertRaises(ValueError):
            await self.submit(target={k: entity[k] for k in ('key', 'resource', 'entry_generation')})
        self.assertEqual(self.frames, [])

    # Reuse mature lifecycle cases against the new production API and sender.
    test_cancel_during_locked_send_closes_once_without_write = fixture.FireballSessionTests.test_cancel_during_locked_send_closes_once_without_write
    test_queued_write_rechecks_world_zero_frames = fixture.FireballSessionTests.test_queued_write_rechecks_world_zero_frames
    test_static_spawn_without_motion_is_valid_but_incomplete_motion_is_not = fixture.FireballSessionTests.test_static_spawn_without_motion_is_valid_but_incomplete_motion_is_not
    test_queued_target_replacement_writes_zero_frames = fixture.FireballSessionTests.test_queued_target_replacement_writes_zero_frames
    test_late_drain_error_never_aborts_replacement_context = fixture.FireballSessionTests.test_late_drain_error_never_aborts_replacement_context
    test_history_hidden_for_new_character = fixture.FireballSessionTests.test_history_hidden_for_new_character


if __name__ == '__main__':
    unittest.main()
