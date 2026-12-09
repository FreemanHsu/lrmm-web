"""T938 offline shared lifecycle via production packet dispatch and Connection.

The injected provider represents an already verified host configuration only;
this test does not enable the production provider, API or live account.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

from client import GameClient
from monster_stun_session import MonsterStunSession
from owner_weaken_profiles import profile
from protocol import crypt
from skill_cast import owner_weaken_request
import test_monster_stun_session as fixture


class OwnerWeakenSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.MonsterStunSessionTests.asyncSetUp(self)
        self.level = 1
        self.b._owner_weaken_profile = lambda: profile(self.level)
        client = self.b.client
        client.send_owner_weaken_guarded = lambda *args: GameClient.send_owner_weaken_guarded(client, *args)
        await self.select_level(1)
        self.frames.clear()

    asyncTearDown = fixture.MonsterStunSessionTests.asyncTearDown
    receive = fixture.MonsterStunSessionTests.receive
    entity = fixture.MonsterStunSessionTests.entity
    stop_monster = fixture.MonsterStunSessionTests.stop_monster
    result = fixture.MonsterStunSessionTests.result
    queued = fixture.MonsterStunSessionTests.queued
    alarm = fixture.MonsterStunSessionTests.alarm
    expire = fixture.MonsterStunSessionTests.expire
    observation = fixture.MonsterStunSessionTests.observation
    assert_unknown = fixture.MonsterStunSessionTests.assert_unknown

    async def select_level(self, level):
        self.level = level
        rows = [(1, 1, 4), (4, 6, 105), (6, 5, 70), (8, 5, 65), (9, level, 55)]
        await self.receive(bytes((0x4a, len(rows))) + b''.join(struct.pack('<BBH4x', *r) for r in rows))
        self.obj.update(request_id='weaken', expected=dict(skill=9, level=level, mp=100,
            target_motion_revision=self.entity()['motion_revision']))

    async def submit(self, **changes):
        return await self.b.cast_owner_weaken(self.obj | changes)

    def alarm_packet(self, **kwargs):
        return fixture.MonsterStunSessionTests.alarm_packet(self, **(dict(skill=9) | kwargs))

    async def mp(self, value=60):
        await fixture.MonsterStunSessionTests.mp(self, value)

    async def end(self, **kwargs):
        await fixture.MonsterStunSessionTests.end(self, **(dict(skill=9, effect=6) | kwargs))

    def stun_obj(self, request_id='stun-other'):
        return self.obj | dict(request_id=request_id, expected=dict(skill=4, level=6, mp=100))

    async def test_trusted_provider_and_complete_unique_learned_level_required(self):
        self.assertIsNone(MonsterStunSession._owner_weaken_profile(self.b))
        for level in range(1, 6):
            await self.select_level(level)
            self.assertEqual(self.b.owner_weaken_capability_view(), profile(level))
        for rows in ([], [dict(skill=9, level=0)], [dict(skill=9, level=True)],
                     [dict(skill=9, level=1)], [dict(skill=9, level=5)] * 2):
            with patch.dict(self.b.world, skills=rows):
                self.assertIsNone(self.b.owner_weaken_capability_view())
                with self.assertRaises(ValueError): await self.submit()
        with patch.dict(self.b.world, skills_snapshot_complete=False):
            self.assertIsNone(self.b.owner_weaken_capability_view())
            with self.assertRaises(ValueError): await self.submit()
        for value in (None, {}, profile(5) | dict(duration_ms=1), profile(5) | dict(mp_cost=1)):
            with patch.object(self.b, '_owner_weaken_profile', return_value=value):
                self.assertIsNone(self.b.owner_weaken_capability_view())
                with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames, [])

    async def test_fixed_route_rejects_private_profile_and_other_skill(self):
        for changes in (dict(profile=profile(1)), dict(duration_ms=1), dict(raw='98'),
                        dict(expected=self.obj['expected'] | dict(skill=4)),
                        dict(expected=self.obj['expected'] | dict(level=0)),
                        dict(target=self.obj['target'] | dict(uid=1))):
            with self.assertRaises(ValueError): await self.submit(**changes)
        with self.assertRaises(ValueError): await self.b.cast_monster_stun(self.obj)
        self.assertEqual(self.frames, [])

    async def test_same_pending_dedup_and_cross_four_nine_id_lock(self):
        self.assertEqual(*(await asyncio.gather(self.submit(), self.submit())))
        for rid in ('weaken', 'stun-other'):
            with self.assertRaises(ValueError): await self.b.cast_monster_stun(self.stun_obj(rid))
        await self.alarm(result=3)
        with self.assertRaises(ValueError): await self.b.cast_monster_stun(self.stun_obj('weaken'))
        await self.b.cast_monster_stun(self.stun_obj())
        for rid in ('stun-other', 'new-weaken'):
            with self.assertRaises(ValueError): await self.submit(request_id=rid)
        await self.alarm(skill=4, result=3)
        with self.assertRaises(ValueError): await self.submit(request_id='stun-other')
        self.assertEqual(len(self.frames), 2)

    async def test_shared_cooldown_four_to_nine(self):
        await self.b.cast_monster_stun(self.stun_obj())
        await self.mp(10); await self.alarm(skill=4)
        await self.mp(100)
        with self.assertRaisesRegex(ValueError, '冷却'): await self.submit()
        self.b.skill_cooldown_until = 0
        await self.submit()
        await self.alarm(); await self.mp()
        self.assertEqual(self.observation()['active_skills'], [4, 9])
        await self.end(effect=4)
        self.assertEqual(self.observation()['active_skills'], [4])
        self.assertEqual(self.observation()['ended_skills'], [9])
        await self.end(skill=4, effect=6)
        self.assertEqual(self.observation()['ended_skills'], [4, 9])

    async def test_shared_cooldown_nine_to_four(self):
        await self.submit(); await self.mp(); await self.alarm()
        await self.mp(100)
        with self.assertRaisesRegex(ValueError, '冷却'):
            await self.b.cast_monster_stun(self.stun_obj())
        self.b.skill_cooldown_until = 0
        await self.b.cast_monster_stun(self.stun_obj())
        self.assertEqual(len(self.frames), 2)

    async def test_end_before_mp_and_duplicate_success_do_not_restart(self):
        await self.submit(); await self.alarm(); await self.end()
        saved = self.observation()
        self.assertEqual(saved['active_skills'], [])
        self.assertEqual(saved['ended_skills'], [9])
        await self.alarm(); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.observation(), saved)
        self.assertEqual(len(self.timers), 1)

    async def test_queued_learned_level_change_prevents_write(self):
        lock, task = await self.queued()
        await self.select_level(2)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_queued_alarm_does_not_ack_and_write_floor_renewed(self):
        lock, task = await self.queued()
        await self.alarm(); floor = self.b.skill_rx_seq
        self.assert_unknown(); lock.release()
        self.assertEqual((await task)['status'], 'pending')
        self.assertEqual(self.b._monster_stun_operation['sequence'], floor)
        await self.mp(); self.assertEqual(self.result()['status'], 'pending')
        await self.alarm(); self.assertEqual(self.result()['status'], 'confirmed')

    async def test_history_shared_after_entry_and_hidden_from_other_character(self):
        await self.submit(); await self.alarm(result=3)
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.reset_skill_entry()
        self.obj['epoch'] = self.b.epoch
        with self.assertRaises(ValueError): await self.submit()
        with self.assertRaises(ValueError): await self.b.cast_monster_stun(self.stun_obj('weaken'))
        self.b.world['player']['name'] = self.b.client.character['name'] = 'other'
        self.b.reset_skill_entry()
        self.assertIsNone(self.result())
        with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(len(self.frames), 1)

    async def test_upper_area_history_cannot_replay_through_new_route(self):
        for attr in ('_area_stun_history', '_area_heal_history', '_area_damage_history'):
            with patch.object(self.b, attr, {'request_id': 'weaken'}):
                with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames, [])

    async def test_preview_cancel_without_submission_never_sends(self):
        for _ in range(2):
            capability = self.b.owner_weaken_capability_view()
            capability['mp_cost'] = 1
        self.assertEqual(self.b.owner_weaken_capability_view(), profile(1))
        self.assertIsNone(self.b.skill_intent)
        self.assertEqual(self.frames, [])

    async def test_other_skill_alarm_cannot_supply_success_or_cooldown(self):
        await self.submit(); await self.mp()
        for kwargs in (dict(skill=4), dict(skill=8), dict(target=28), dict(caster=2)):
            await self.alarm(**kwargs)
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['success_observed'])
        self.assertEqual(self.b.skill_cooldown_until, 0)
        self.assert_unknown()
        await self.alarm(); self.assertEqual(self.result()['status'], 'confirmed')

    async def test_missing_mp_expires_and_reentry_never_backfills(self):
        await self.submit(); await self.alarm()
        self.assertEqual(self.result()['status'], 'pending')
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted); self.assert_unknown()
        await self.mp()
        self.assertFalse(self.result()['mp_observed'])
        self.assertEqual(len(self.frames), 1)

    # Same production lifecycle; reuse established cases without a second copy.
    test_pending_remove_and_reentry_never_ack_new_generation = fixture.MonsterStunSessionTests.test_pending_remove_and_reentry_never_ack_new_generation
    test_replacement_discards_state_and_closes_pending = fixture.MonsterStunSessionTests.test_replacement_discards_state_and_closes_pending
    test_death_before99_does_not_resurrect_observation = fixture.MonsterStunSessionTests.test_death_before99_does_not_resurrect_observation
    test_authoritative_target_and_asset_queued_changes_never_write = fixture.MonsterStunSessionTests.test_authoritative_target_and_asset_queued_changes_never_write
    test_new_entry_clears_observations_without_backfilling_ack = fixture.MonsterStunSessionTests.test_new_entry_clears_observations_without_backfilling_ack
    test_context_replacements_do_not_mutate_or_abort_replacement = fixture.MonsterStunSessionTests.test_context_replacements_do_not_mutate_or_abort_replacement
    test_cancel_during_locked_send_closes_once_without_write = fixture.MonsterStunSessionTests.test_cancel_during_locked_send_closes_once_without_write
    test_early_rejections_preserve_tail_and_unlock = fixture.MonsterStunSessionTests.test_early_rejections_preserve_tail_and_unlock
    test_history_hidden_for_new_character = fixture.MonsterStunSessionTests.test_history_hidden_for_new_character
    test_rejection_after_mp_conflicts_and_clears_observations = fixture.MonsterStunSessionTests.test_rejection_after_mp_conflicts_and_clears_observations
    test_old_client_cannot_receive_ack_or_end = fixture.MonsterStunSessionTests.test_old_client_cannot_receive_ack_or_end
    test_failure_capture_always_redacts_stun_tail = fixture.MonsterStunSessionTests.test_failure_capture_always_redacts_stun_tail


async def success(self, level, alarm_first):
    await self.select_level(level)
    before = deepcopy(self.b.world['player'])
    await self.submit()
    frame = self.frames[0]
    self.assertEqual(crypt(frame[3:], frame[2], self.b.client.zone.mix)[4:], owner_weaken_request(27))
    self.assertEqual(self.b.world['player'], before)
    if alarm_first:
        await self.alarm()
        self.assertEqual(self.observation()['active_skills'], [9])
    await self.mp(101); await self.mp(101 - profile(level)['mp_cost'])
    if not alarm_first: await self.alarm()
    result = self.result()
    self.assertEqual(result['kind'], 'owner_weaken')
    self.assertEqual((result['status'], result['skill'], result['level']), ('confirmed', 9, level))
    self.assertEqual(self.b.skill_cooldown_until, result['started_ms'] + profile(level)['cooldown_ms'])
    self.assertEqual(self.entity()['hp'], 100)
    self.assertFalse(any(k in result for k in ('duration_ms', 'damage', 'value', 'attack')))
    self.assertFalse(self.observation()['complete'])
    self.assertEqual(await self.submit(), result)
    self.assertEqual(len(self.frames), 1)


async def uncertain(self, raw):
    await self.submit(); await self.alarm(result=raw)
    self.assertEqual(self.result()['status'], 'unconfirmed')
    self.assertTrue(self.aborted); self.assert_unknown()
    expected = self.result()['started_ms'] + 6000 if raw in (0, 14) else 0
    self.assertEqual(self.b.skill_cooldown_until, expected)
    with self.assertRaises(ValueError): await self.b.cast_monster_stun(self.stun_obj())
    saved = self.result()
    await self.mp(); await self.alarm()
    self.assertEqual(self.result(), saved)
    self.assertEqual(await self.submit(), saved)
    self.assertEqual(len(self.frames), 1)


for _level in range(1, 6):
    for _first in (False, True):
        async def _good(self, level=_level, first=_first): await success(self, level, first)
        setattr(OwnerWeakenSessionTests, f'test_level_{_level}_alarm_first_{_first}', _good)
for _raw in (0, 14, 9, 255):
    async def _bad(self, raw=_raw): await uncertain(self, raw)
    setattr(OwnerWeakenSessionTests, f'test_unconfirmed_result_{_raw}', _bad)

if __name__ == '__main__':
    unittest.main()
