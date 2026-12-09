"""Production10 route/Connection and shared4/9 lifecycle, synthetic offline only."""
import _paths
import asyncio
from copy import deepcopy
import hashlib
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from client import GameClient
from monster_stun_session import MonsterStunSession
from owner_bind_verified import profile, CONFIGURATION_EVIDENCE, CONFIGURATION_SHA256
from protocol import crypt
from skill_cast import owner_bind_request
import test_monster_stun_session as fixture
import test_owner_weaken_session as weaken


class OwnerBindSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.MonsterStunSessionTests.asyncSetUp(self)
        client = self.b.client
        client.send_owner_bind_guarded = lambda *args: GameClient.send_owner_bind_guarded(client, *args)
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
        rows = [(1, 1, 4), (4, 6, 105), (6, 5, 70), (8, 5, 65), (9, 1, 5), (10, level, 5)]
        await self.receive(bytes((0x4a, len(rows))) + b''.join(struct.pack('<BBH4x', *r) for r in rows))
        self.obj.update(request_id='bind', expected=dict(skill=10, level=level, mp=100))

    async def submit(self, **changes):
        return await self.b.api_post('/api/skill/owner-bind', self.obj | changes)

    def alarm_packet(self, **kwargs):
        return fixture.MonsterStunSessionTests.alarm_packet(self, **(dict(skill=10) | kwargs))

    async def mp(self, value=60):
        await fixture.MonsterStunSessionTests.mp(self, value)

    async def end(self, **kwargs):
        await fixture.MonsterStunSessionTests.end(self, **(dict(skill=10, effect=7) | kwargs))

    async def test_configuration_and_fresh_unique_level_in_state_and_events(self):
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(hashlib.sha256((root / CONFIGURATION_EVIDENCE).read_bytes()).hexdigest(), CONFIGURATION_SHA256)
        self.assertIsNone(MonsterStunSession._owner_bind_profile(self.b))
        for level in range(1, 6):
            await self.select_level(level)
            self.assertEqual(self.b.state()['owner_bind_capability'], profile(level))
            self.assertEqual([e for e in self.b.events if e['type']=='skills_state'][-1]['owner_bind_capability'], profile(level))
        for rows in ([], [dict(skill=10, level=0)], [dict(skill=10, level=True)], [dict(skill=10, level=5)]*2):
            with patch.dict(self.b.world, skills=rows):
                self.assertIsNone(self.b.owner_bind_capability_view())
                with self.assertRaises(ValueError): await self.submit()
        with patch.dict(self.b.world, skills_snapshot_complete=False):
            self.assertIsNone(self.b.owner_bind_capability_view())
        for bad in (None, profile(5)|dict(skill=9), profile(5)|dict(mp_cost=1)):
            with patch.object(self.b, '_owner_bind_profile', return_value=bad):
                with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames, [])

    async def test_unknown_family_and_wrong_fixed_route_rejected_without_side_effects(self):
        self.b.world['skills'].append(dict(skill=11, level=1))
        for skill in (11, 31, None, True, 9.0, 10.0, '10'):
            self.assertIsNone(self.b._monster_target_capability(skill))
            with self.assertRaises(ValueError): await self.b._cast_monster_target(self.obj, skill)
        for obj in (self.obj|dict(profile=profile(1)), self.obj|dict(expected=self.obj['expected']|dict(skill=9))):
            with self.assertRaises(ValueError): await self.b.api_post('/api/skill/owner-bind', obj)
        self.assertEqual(self.frames, []); self.assertIsNone(self.b.skill_intent)
        self.assertFalse(self.aborted)

    async def test_fixed_packet_bounds(self):
        for target in (0, 1023):
            self.assertEqual(owner_bind_request(target), struct.pack('<BBBBH5x', 0x98, 3, 10, 4, target))
        for target in (-1, 1024, True, 1.0, '1'):
            with self.assertRaises(ValueError): owner_bind_request(target)

    async def test_shared_pending_request_ids_and_cooldown_all_three(self):
        self.assertEqual(*(await asyncio.gather(self.submit(), self.submit())))
        for skill, level, route in ((4, 6, 'monster-stun'), (9, 1, 'owner-weaken')):
            obj=self.obj|dict(request_id=f'other-{skill}', expected=dict(skill=skill, level=level, mp=100))
            if skill == 9: obj['expected']['target_motion_revision'] = self.entity()['motion_revision']
            with self.assertRaises(ValueError): await self.b.api_post('/api/skill/'+route,obj)
        await self.alarm(); await self.mp(); await self.mp(100)
        for skill, level, route in ((4, 6, 'monster-stun'), (9, 1, 'owner-weaken')):
            obj=self.obj|dict(expected=dict(skill=skill, level=level, mp=100))
            if skill == 9: obj['expected']['target_motion_revision'] = self.entity()['motion_revision']
            with self.assertRaises(ValueError): await self.b.api_post('/api/skill/'+route,obj)
            with self.assertRaisesRegex(ValueError,'冷却'):
                await self.b.api_post('/api/skill/'+route,obj|dict(request_id=f'other-{skill}'))
        self.assertEqual(len(self.frames),1)

    async def test_other_skill_success_does_not_ack_or_start_observation(self):
        await self.submit(); await self.mp()
        for changes in (dict(skill=4),dict(skill=9),dict(skill=11),dict(caster=2),dict(target=28)):
            await self.alarm(**changes)
        self.assertEqual(self.result()['status'],'pending');self.assert_unknown()
        self.assertEqual(self.b.skill_cooldown_until,0)
        await self.alarm();self.assertEqual(self.result()['status'],'confirmed')

    async def test_three_observations_end_by_skill_without_restart(self):
        obs=self.b._current_monster_observation(self.entity())
        obs.observe_success(6,1,skill=4);obs.observe_success(1,2,skill=9)
        await self.submit();await self.alarm()
        self.assertEqual(self.observation()['active_skills'],[4,9,10])
        await self.end(skill=11);self.assertEqual(self.observation()['active_skills'],[4,9,10])
        await self.end(effect=6)
        saved=self.observation();self.assertEqual(saved['active_skills'],[4,9]);self.assertEqual(saved['ended_skills'],[10])
        await self.alarm();await self.mp();self.assertEqual(self.observation(),saved)
        self.assertEqual(self.result()['status'],'confirmed')

    def stun_obj(self, request_id='stun-other'):
        return self.obj|dict(request_id=request_id,expected=dict(skill=4,level=6,mp=100))

    async def test_other_routes_pending_cooldown_and_history_block_bind(self):
        for skill,level,route,cost in ((4,6,'monster-stun',90),(9,1,'owner-weaken',40)):
            obj=self.obj|dict(request_id=f'prior-{skill}',expected=dict(skill=skill,level=level,mp=100))
            if skill == 9: obj['expected']['target_motion_revision'] = self.entity()['motion_revision']
            await self.b.api_post('/api/skill/'+route,obj)
            with self.assertRaises(ValueError):await self.submit()
            await self.alarm(skill=skill);await self.mp(100-cost);await self.mp(100)
            with self.assertRaisesRegex(ValueError,'冷却'):await self.submit()
            self.b.skill_cooldown_until=0
            with self.assertRaises(ValueError):await self.submit(request_id=f'prior-{skill}')
        await self.submit();self.assertEqual(len(self.frames),3)

    async def test_49_47_and_resync_capability_updates(self):
        from test_skill_allocation_session import success as response
        self.b.world['skills']=[r for r in self.b.world['skills'] if r['skill']!=10]
        await self.receive(b'\x49'+struct.pack('<BBH4x',10,0,0))
        last=lambda:[e for e in self.b.events if e['type']=='skills_state'][-1]
        self.assertIsNone(last()['owner_bind_capability'])
        await self.receive(b'\x46'+struct.pack('<H',10))
        await self.b.api_post('/api/skills/allocate',dict(epoch=self.b.epoch,
            request_id='bind-allocation',skill=10,points=5,
            expected=dict(level=0,allocated_sp=0,skill_points=10)))
        await self.receive(b'\x46'+struct.pack('<H',5))
        await self.receive(response(10,1,5))
        self.assertEqual(last()['owner_bind_capability'],profile(1))
        self.b.resync_skill_state(preserve_rows=True)
        self.assertIsNone(last()['owner_bind_capability']);self.assertFalse(last()['complete'])

    test_queued_learned_level_change_prevents_write = weaken.OwnerWeakenSessionTests.test_queued_learned_level_change_prevents_write
    test_queued_alarm_does_not_ack_and_write_floor_renewed = weaken.OwnerWeakenSessionTests.test_queued_alarm_does_not_ack_and_write_floor_renewed
    test_missing_mp_expires_and_reentry_never_backfills = weaken.OwnerWeakenSessionTests.test_missing_mp_expires_and_reentry_never_backfills
    test_pending_remove_and_reentry_never_ack_new_generation = fixture.MonsterStunSessionTests.test_pending_remove_and_reentry_never_ack_new_generation
    test_replacement_discards_state_and_closes_pending = fixture.MonsterStunSessionTests.test_replacement_discards_state_and_closes_pending
    test_death_before99_does_not_resurrect_observation = fixture.MonsterStunSessionTests.test_death_before99_does_not_resurrect_observation
    test_authoritative_target_and_asset_queued_changes_never_write = fixture.MonsterStunSessionTests.test_authoritative_target_and_asset_queued_changes_never_write
    test_context_replacements_do_not_mutate_or_abort_replacement = fixture.MonsterStunSessionTests.test_context_replacements_do_not_mutate_or_abort_replacement
    test_cancel_during_locked_send_closes_once_without_write = fixture.MonsterStunSessionTests.test_cancel_during_locked_send_closes_once_without_write
    test_early_rejections_preserve_tail_and_unlock = fixture.MonsterStunSessionTests.test_early_rejections_preserve_tail_and_unlock
    test_history_hidden_for_new_character = fixture.MonsterStunSessionTests.test_history_hidden_for_new_character
    test_rejection_after_mp_conflicts_and_clears_observations = fixture.MonsterStunSessionTests.test_rejection_after_mp_conflicts_and_clears_observations
    test_old_client_cannot_receive_ack_or_end = fixture.MonsterStunSessionTests.test_old_client_cannot_receive_ack_or_end
    async def test_bind_history_after_entry_and_character_change(self):
        await self.submit();await self.alarm(result=3)
        self.b.epoch+=1;self.b.world=deepcopy(self.b.world);self.b.reset_skill_entry();self.obj['epoch']=self.b.epoch
        with self.assertRaises(ValueError):await self.submit()
        with self.assertRaises(ValueError):await self.b.cast_monster_stun(self.stun_obj('bind'))
        self.b.world['player']['name']=self.b.client.character['name']='other'
        self.b.reset_skill_entry();self.assertIsNone(self.result())
        self.assertEqual(len(self.frames),1)

    async def test_area_history_cannot_replay_through_bind(self):
        for attr in ('_area_stun_history','_area_heal_history','_area_damage_history'):
            with patch.object(self.b,attr,dict(request_id='bind')):
                with self.assertRaises(ValueError):await self.submit()
        self.assertEqual(self.frames,[])


async def success(self, level, alarm_first):
    await self.select_level(level);before=deepcopy(self.b.world['player'])
    await self.submit()
    frame=self.frames[0]
    self.assertEqual(crypt(frame[3:],frame[2],self.b.client.zone.mix)[4:],owner_bind_request(27))
    self.assertEqual(self.b.world['player'],before)
    if alarm_first:await self.alarm()
    await self.mp(101);await self.mp(101-profile(level)['mp_cost'])
    if not alarm_first:await self.alarm()
    result=self.result()
    self.assertEqual((result['kind'],result['status'],result['skill'],result['level']),('owner_bind','confirmed',10,level))
    self.assertEqual(self.b.skill_cooldown_until,result['started_ms']+profile(level)['cooldown_ms'])
    self.assertEqual(self.entity()['hp'],100);self.assertEqual(self.observation()['active_skills'],[10])
    self.assertFalse(self.observation()['complete']);self.assertNotIn('damage',result)
    self.assertEqual(await self.submit(),result);self.assertEqual(len(self.frames),1)


for level in range(1,6):
    for first in (False,True):
        async def test(self,level=level,first=first):await success(self,level,first)
        setattr(OwnerBindSessionTests,f'test_level{level}_alarm_first_{first}',test)

for raw in (0,14,9,255):
    async def test(self,raw=raw):await weaken.uncertain(self,raw)
    setattr(OwnerBindSessionTests,f'test_unconfirmed_result_{raw}',test)

if __name__=='__main__':unittest.main()
