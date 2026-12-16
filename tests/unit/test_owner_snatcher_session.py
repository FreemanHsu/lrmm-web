"""Production dispatcher and real write lock for owner5, offline only."""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch
import test_fireball_session as fb
from test_owner_pet_session import delta
from client import GameClient
from owner_snatcher_profiles import profile
from skill_packet_capture import skill_capture


class OwnerSnatcherSessionTests(unittest.IsolatedAsyncioTestCase):
    receive = fb.FireballSessionTests.receive
    entity = fb.FireballSessionTests.entity
    stop_monster = fb.FireballSessionTests.stop_monster
    result = fb.FireballSessionTests.result
    queued = fb.FireballSessionTests.queued
    owner_id = fb.FireballSessionTests.owner_id
    test_bool_owner_after_write_cannot_claim_result = fb.FireballSessionTests.test_bool_owner_after_write_cannot_claim_result
    test_high_bit_change_during_queue_sends_nothing = fb.FireballSessionTests.test_high_bit_change_during_queue_sends_nothing
    test_out_of_domain_source_never_writes = fb.FireballSessionTests.test_out_of_domain_source_never_writes
    asyncTearDown = fb.FireballSessionTests.asyncTearDown

    async def asyncSetUp(self):
        await fb.FireballSessionTests.asyncSetUp(self)
        self.b._owner_snatcher_profile = lambda: profile(7)
        rows = ((1, 1, 4), (6, 5, 70), (8, 5, 65), (5, 7, 75))
        await self.receive(b'\x4a\x04' + b''.join(struct.pack('<BBH4x', *r) for r in rows))
        self.obj.update(request_id='snatcher', expected=dict(skill=5, level=7, mp=100, target_motion_revision=self.entity()["motion_revision"]))
        c = self.b.client
        c.send_owner_snatcher_guarded = lambda *a: GameClient.send_owner_snatcher_guarded(c, *a)
        self.frames.clear()

    async def submit(self, **changes):
        return await self.b.cast_owner_snatcher(self.obj | changes)

    def alarm_packet(self, result=1, damage=23, target=27, caster=3, skill=5):
        return struct.pack('<BHBHH', 0x99, (caster << 13) | (4 << 10) | target, result, skill, damage)

    async def alarm(self, **kw):
        await self.receive(self.alarm_packet(**kw))

    async def hp(self, value=100):
        await self.receive(delta(active=3, index=10, value=value))

    async def mp(self, value=20):
        await self.receive(delta(active=3, index=11, value=value))

    async def expire(self):
        with patch('owner_snatcher_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()

    async def test_high_source_three_proofs(self):
        self.owner_id(8191)
        await self.test_full_hp_three_proofs_and_no_synthetic_healing()

    async def test_full_hp_three_proofs_and_no_synthetic_healing(self):
        before = deepcopy(self.b.world['player'])
        await self.submit()
        self.assertEqual(self.b.world['player'], before)
        await self.mp(); await self.alarm()
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['hp_observed'])
        self.assertEqual(self.entity()['hp'], 77)
        await self.hp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['hp_after'], 100)
        self.assertEqual(self.b.world['player']['hp'], 100)
        self.assertEqual(len(self.frames), 1)
        self.b.check_skill_idle()

    async def test_hp_first_distinct_nominal_damage_and_absolute_hp(self):
        self.b.world['player']['hp'] = self.b.world['player']['stats'][10] = 40
        await self.submit(); await self.hp(61); await self.mp(); await self.alarm(damage=23)
        r = self.result()
        self.assertEqual(r['status'], 'confirmed')
        self.assertEqual((r['expected']['hp'], r['hp_after'], r['damage']), (40, 61, 23))
        self.assertNotIn('healed', r)
        self.assertEqual(self.b.world['player']['hp'], 61)

    async def test_missing_hp_cannot_be_filled_by_snapshot_or_bc(self):
        await self.submit()
        self.b.skill_rx_seq += 1
        self.b.observe_skill_stats({10: 100, 11: 20})
        await self.alarm()
        self.assertTrue(self.result()['mp_observed'])
        self.assertFalse(self.result()['hp_observed'])
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_duplicate_projects_once_late_absolute_hp_overrides(self):
        await self.submit(); await self.alarm(); await self.alarm()
        self.assertEqual(self.entity()['hp'], 77)
        await self.receive(struct.pack('<BBBH H', 0xbd, 4, 10, 68, 27))
        await self.hp(); await self.mp(); await self.alarm()
        self.assertEqual(self.entity()['hp'], 68)
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len([e for e in self.b.events if e['type']=='skill_damage' and e['skill']==5]), 1)

    async def test_zero_damage_still_needs_hp_and_does_not_change_monster(self):
        await self.submit(); await self.alarm(damage=0); await self.hp(); await self.mp()
        self.assertEqual(self.entity()['hp'], 100)
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_death_before_late_evidence_never_resurrects(self):
        await self.submit()
        await self.receive(struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 1, *self.cell))
        await self.alarm(); await self.hp(); await self.mp()
        self.assertEqual(self.entity()['hp'], 0)
        self.assertTrue(self.result()['death_observed'])
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_replacement_rejects_old_damage_and_old_hp(self):
        await self.submit(); await self.receive(self.spawn_packet)
        await self.alarm(); await self.hp(); await self.mp()
        self.assertEqual(self.entity()['hp'], 100)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_prewrite_hp_not_evidence_and_final_guard_rejects_change(self):
        lock, task = await self.queued()
        await self.hp(90)
        lock.release(); await task
        self.assertFalse(self.frames)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.result()['hp_observed'])

    async def test_random_zero_no_economy_or_tail_and_no_retry(self):
        await self.submit(); before = deepcopy(self.b.world['player'])
        await self.alarm(result=0, damage=65535)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.result()['raw_result'], 0)
        self.assertNotIn('damage', self.result())
        self.assertEqual(self.b.world['player'], before)
        self.assertGreater(self.b.skill_cooldown_until, 0)
        self.assertEqual(len(self.frames), 1)
        with self.assertRaises(ValueError): await self.submit(request_id='retry')

    async def test_hp_alone_does_not_turn_real_rejection_into_conflict(self):
        await self.submit(); await self.hp(95); await self.alarm(result=3)
        self.assertEqual(self.result()['status'], 'rejected')
        self.assertNotIn('damage', self.result())
        self.assertEqual(self.entity()['hp'], 100)

    async def test_conflicting_damage_recovers_without_second_projection(self):
        await self.submit(); await self.alarm(damage=23); await self.alarm(damage=24)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.entity()['hp'], 77)
        self.assertTrue(self.aborted)

    async def test_static_owner_reported_target_current_profile_and_exact_request(self):
        for changes in ({'identity': 1}, {'epoch': True}, {'expected': self.obj['expected'] | {'skill': 8}}, {'target': self.obj['target'] | {'entry_generation': True}}):
            with self.assertRaises(ValueError): await self.submit(**changes)
        with patch.object(self.b, '_owner_snatcher_profile', return_value=None), self.assertRaises(ValueError): await self.submit()
        with patch.dict(self.b.latest[0], {'target': [1, 1]}), self.assertRaises(ValueError): await self.submit()
        with patch.dict(self.entity(), {'target': [256, 1]}), self.assertRaises(ValueError): await self.submit()
        self.assertFalse(self.frames)

    async def move_target(self, target=None):
        target=target or [self.cell[0]+1,self.cell[1]]
        await self.receive(struct.pack('<BHB4BI',0x78,(4<<13)|27,5,*self.cell,*target,0))

    async def test_current_moving_report_can_attempt_and_later_motion_keeps_receipt(self):
        await self.move_target()
        self.obj['expected']['target_motion_revision']=self.entity()['motion_revision']
        await self.submit();self.assertEqual(len(self.frames),1)
        await self.move_target([self.cell[0]+2,self.cell[1]])
        await self.hp();await self.mp();await self.alarm()
        self.assertEqual(self.result()['status'],'confirmed')
        self.assertEqual(set(self.result()['target']),{'key','resource','entry_generation'})

    async def test_received_same_value_motion_revokes_http_preview(self):
        revision=self.entity()['motion_revision']
        await self.stop_monster()
        self.assertEqual(self.entity()['motion_revision'],revision+1)
        with self.assertRaisesRegex(ValueError,'位置记录'):await self.submit()
        self.assertFalse(self.frames)

    async def test_queued_motion_aba_revokes_write_even_when_coordinates_return(self):
        before=deepcopy(self.entity());lock,task=await self.queued()
        await self.move_target();await self.stop_monster()
        self.assertEqual(self.entity()['cell'],before['cell'])
        self.assertEqual(self.entity()['target'],before['target'])
        self.assertEqual(self.entity()['motion_revision'],before['motion_revision']+2)
        lock.release();await task
        self.assertFalse(self.frames);self.assertEqual(self.result()['status'],'unconfirmed')

    async def test_revision_malformed_overflow_and_state_packets_fail_closed(self):
        for revision in (None,True,-1,9007199254740992):
            with patch.dict(self.entity(),motion_revision=revision):
                with self.assertRaises(ValueError):await self.submit()
        revision=self.entity()['motion_revision']
        await self.receive(struct.pack('<BHB2B5x',0x6e,(4<<13)|27,0,*self.cell))
        self.assertEqual(self.entity()['motion_revision'],revision+1)
        with self.assertRaises(ValueError):await self.submit()
        with patch.dict(self.entity(),motion_revision=9007199254740991):
            await self.stop_monster();self.assertEqual(self.entity()['motion_revision'],9007199254740992)
            with self.assertRaises(ValueError):await self.submit()
            await self.stop_monster();self.assertIsNone(self.entity()['motion_revision'])
        await self.receive(self.spawn_packet);self.assertEqual(self.entity()['motion_revision'],0)
        self.assertFalse(self.frames)

    async def test_dedup_shared_lock_and_cross_skill_id(self):
        first = await self.submit()
        self.assertEqual(await self.submit(), first)
        with self.assertRaises(ValueError):
            await self.b.cast_fireball(self.obj | {'expected': dict(skill=8, level=5, mp=100)})
        with self.assertRaises(ValueError): await self.submit(request_id='parallel')
        self.assertEqual(len(self.frames), 1)

    async def test_all_shared_family_histories_rejected_after_cache_reset(self):
        # New entry clears shared request cache. A later completed operation can
        # replace last_skill_operation; per-family histories must still block.
        self.b.skill_requests.clear()
        self.b.last_skill_operation = {'request_id': 'another'}
        for name in ('_fireball_history', '_monster_stun_history',
                     '_area_stun_history', '_area_heal_history', '_area_damage_history'):
            with patch.object(self.b, name, {'request_id': 'snatcher'}):
                with self.assertRaises(ValueError): await self.submit()
        self.b._owner_snatcher_history = {'request_id': 'snatcher'}
        for method in ('cast_fireball', 'cast_monster_stun', 'cast_owner_weaken',
                       'cast_owner_bind', 'cast_area_stun', 'cast_area_heal', 'cast_area_damage'):
            with self.subTest(method=method), self.assertRaisesRegex(ValueError, '编号'):
                await getattr(self.b, method)(self.obj)
        self.assertFalse(self.frames)

    async def test_current_capture_only_keeps_proven_success_tail(self):
        packet = self.alarm_packet(damage=23)
        self.assertIsNone(self.b.owner_snatcher_capture_level(packet))
        self.assertEqual(skill_capture(packet)['data'][-4:], '0000')
        await self.submit(); self.b.skill_rx_seq += 1
        level = self.b.owner_snatcher_capture_level(packet)
        self.assertEqual(level, 7)
        self.assertEqual(skill_capture(packet, snatcher_level=level)['data'][-4:], '1700')
        self.assertEqual(skill_capture(self.alarm_packet(result=0), snatcher_level=level)['data'][-4:], '0000')
        self.entity()['entry_generation'] += 1
        self.assertIsNone(self.b.owner_snatcher_capture_level(packet))

    async def test_expired_old_context_cannot_abort_replacement(self):
        await self.submit(); await self.mp()
        old = self.b.world
        self.b.world = deepcopy(old); self.b.epoch += 1
        await self.expire()
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)
