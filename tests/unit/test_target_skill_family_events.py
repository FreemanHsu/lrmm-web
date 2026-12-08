"""Authoritative dispatcher events refresh target capabilities without a snapshot."""
import _paths
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

import fireball_profiles as ball
import monster_stun_profiles as stun
import test_skill_session as entry_fixture
import test_target_skill_family as family_fixture
from test_skill_allocation_session import success, balance


def skills(rows):
    return bytes((0x4a,len(rows)))+b''.join(struct.pack('<BBH4x',*r) for r in rows)


def event(host):
    return next(e for e in reversed(host.events) if e['type']=='skills_state')


class TargetCapabilityEntryTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=entry_fixture.SkillSessionTests.asyncSetUp
    remaining=entry_fixture.SkillSessionTests.remaining

    async def complete_sections(self,points_first):
        await self.remaining()
        first,second=(balance(90),skills([(4,3,75),(8,2,13)])) if points_first else (skills([(4,3,75),(8,2,13)]),balance(90))
        await self.b.on_packet(first,102)
        partial=deepcopy(event(self.b))
        self.assertFalse(partial['complete'])
        self.assertIsNone(partial['fireball_capability']);self.assertIsNone(partial['monster_stun_capability'])
        self.assertFalse(self.b.ready)
        await self.b.on_packet(second,103)
        complete=event(self.b)
        self.assertEqual(complete['fireball_capability'],ball.profile(2))
        self.assertEqual(complete['monster_stun_capability'],stun.profile(3))
        self.assertEqual(complete['skills'],self.b.world['skills'])
        self.assertEqual(complete['epoch'],7);self.assertTrue(complete['complete'])
        self.assertTrue(self.b.ready)
        self.assertIsNone(partial['fireball_capability'])
        # Entry publication order remains skills_state before online phase.
        self.assertLess(self.b.events.index(complete),max(i for i,e in enumerate(self.b.events) if e['type']=='phase' and e['phase']=='online'))

    async def test_4a_then_46_opens_only_after_complete_sections(self):
        await self.complete_sections(False)

    async def test_46_then_4a_opens_both_actual_distinct_levels(self):
        await self.complete_sections(True)

    async def test_resync_revokes_both_before_phase_and_ignores_old_sections(self):
        await self.complete_sections(False)
        before=len(self.b.events)
        self.b.resync_skill_state(preserve_rows=True)
        invalid=event(self.b)
        self.assertFalse(invalid['complete'])
        self.assertIsNone(invalid['fireball_capability']);self.assertIsNone(invalid['monster_stun_capability'])
        emitted=self.b.events[before:]
        self.assertLess(next(i for i,e in enumerate(emitted) if e['type']=='skills_state'),next(i for i,e in enumerate(emitted) if e['type']=='phase'))
        await self.b.on_packet(skills([(4,6,105),(8,5,65)]),104)
        await self.b.on_packet(balance(90),105)
        self.assertEqual(event(self.b),invalid)
        self.assertEqual(invalid['epoch'],7)
        await self.b.on_packet(self.entry,106)
        await self.b.on_packet(skills([(4,1,30),(8,1,5)]),107)
        self.assertEqual(event(self.b)['epoch'],8)
        self.assertIsNone(event(self.b)['fireball_capability'])
        self.assertIsNone(event(self.b)['monster_stun_capability'])


class TargetCapabilityChangeTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=family_fixture.TargetFamilySessionTests.asyncSetUp
    asyncTearDown=family_fixture.TargetFamilySessionTests.asyncTearDown
    receive=family_fixture.TargetFamilySessionTests.receive
    entity=family_fixture.TargetFamilySessionTests.entity
    stop_monster=family_fixture.TargetFamilySessionTests.stop_monster

    async def allocate(self,skill,level,allocated,points,new_level,new_sp,points_first):
        self.b.events.clear()
        old=(deepcopy(self.b.fireball_capability_view()),deepcopy(self.b.monster_stun_capability_view()))
        result=await self.b.allocate_skill_points(dict(epoch=self.b.epoch,request_id='upgrade',skill=skill,points=points,
            expected=dict(level=level,allocated_sp=allocated,skill_points=90)))
        self.assertEqual(result['status'],'pending')
        self.assertEqual((self.b.fireball_capability_view(),self.b.monster_stun_capability_view()),old)
        self.assertFalse(any(e['type']=='skills_state' for e in self.b.events))
        packets=[success(skill,new_level,new_sp),balance(90-points)]
        if points_first:packets.reverse()
        old_emit=self.b.emit
        observed=[]
        def emit(kind,**data):
            if kind=='skills_state':
                self.assertEqual(data['skills'],self.b.world['skills'])
                self.assertEqual(data['fireball_capability'],self.b.fireball_capability_view())
                self.assertEqual(data['monster_stun_capability'],self.b.monster_stun_capability_view())
                observed.append(deepcopy(data))
            return old_emit(kind,**data)
        with patch.object(self.b,'emit',side_effect=emit):
            for body in packets:await self.receive(body)
        self.assertEqual(len(observed),2)
        self.assertEqual(self.b.skill_allocation_operation_view()['status'],'confirmed')
        e=event(self.b)
        self.assertTrue(e['complete']);self.assertEqual(e['epoch'],self.b.epoch)
        self.assertEqual(e['fireball_capability'],ball.profile(new_level if skill==8 else 1))
        self.assertEqual(e['monster_stun_capability'],stun.profile(new_level if skill==4 else 1))
        if points_first:
            self.assertEqual(observed[0]['fireball_capability'],old[0])
            self.assertEqual(observed[0]['monster_stun_capability'],old[1])
        self.assertFalse(self.aborted)

    async def upgrade(self,skill,points_first):
        await self.receive(skills([(4,1,30),(8,1,5)]));await self.receive(balance(90))
        allocated,points,new_sp=(30,25,55) if skill==4 else (5,8,13)
        await self.allocate(skill,1,allocated,points,2,new_sp,points_first)

    async def learn_zero(self,skill):
        other=8 if skill==4 else 4
        await self.receive(skills([(other,1,5 if other==8 else 30)]))
        await self.receive(balance(90))
        before=deepcopy(self.b.world['skills'])
        await self.receive(b'\x49'+struct.pack('<BBH4x',skill,0,0))
        e=event(self.b)
        self.assertEqual(e['skills'],before+[dict(skill=skill,level=0,allocated_sp=0)])
        self.assertIsNone(e['monster_stun_capability' if skill==4 else 'fireball_capability'])
        self.assertEqual(e['fireball_capability' if skill==4 else 'monster_stun_capability'],(ball if other==8 else stun).profile(1))
        self.assertTrue(e['complete']);self.assertEqual(e['epoch'],self.b.epoch)
        await self.allocate(skill,0,0,30 if skill==4 else 5,1,30 if skill==4 else 5,False)


def add_tests():
    for skill in (4,8):
        for points_first in (False,True):
            async def upgrade(self,s=skill,p=points_first):await self.upgrade(s,p)
            setattr(TargetCapabilityChangeTests,f'test_skill_{skill}_upgrade_points_first_{points_first}',upgrade)
        async def learning(self,s=skill):await self.learn_zero(s)
        setattr(TargetCapabilityChangeTests,f'test_skill_{skill}_learn_zero_then_allocate_first_level',learning)
add_tests()

if __name__=='__main__':unittest.main()
