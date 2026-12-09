"""NPC256 actual production session with synthetic packets, no real service."""
import _paths
import struct
from copy import deepcopy
from unittest.mock import patch
import unittest
from test_skill_learning_session import _SkillLearningSessionFixture, dialog, gold, points, learned
from skill_learning_profiles import profile, paths

class AdvancedLearningSessionTests(_SkillLearningSessionFixture):
    skill=9
    choice=22
    prerequisite=1
    prerequisite_level=7
    prerequisite_sp=60
    async def menu(self, choice, options):
        self.menu_index += 1
        obj=dict(epoch=self.b.epoch,request_id=f'menu{self.menu_index}',npc_key='5:32',expected_resource=256)
        if choice != 1:obj.update(choice=choice,revision=self.b.dialog_session.revision)
        await self.b.npc_action('/api/npc/open' if choice==1 else '/api/npc/select',obj)
        await self.receive(dialog(*options))

    async def chain(self):
        self.b._skill_learning_profile=profile
        self.b._skill_learning_paths=paths
        self.b.world['entities']['5:32']['resource']=256
        await self.receive(b'\x4a\x01'+struct.pack('<BBH4x',self.prerequisite,self.prerequisite_level,self.prerequisite_sp))
        await self.receive(gold(200000))
        for choice,options in ((1,[3]),(3,[22,23]),(self.choice,[202,203,3])):
            await self.menu(choice,options)

    async def test_advanced_confirm_uses202_and_all_four_receipts(self):
        before=deepcopy(self.b.world)
        self.assertEqual((await self.submit())['status'],'pending')
        self.assertEqual(self.sent,[bytes.fromhex('a62000ca00')])
        self.assertEqual(self.b.world,before)
        await self.receive(dialog(text='仅文字不是确认'))
        await self.receive(learned(self.skill));await self.receive(gold(130000))
        self.assertEqual(self.result()['status'],'pending')
        await self.receive(points())
        self.assertEqual(self.result()['status'],'confirmed')
        self.assertEqual(self.b.world['skills'][-1],dict(skill=self.skill,level=0,allocated_sp=0))
        self.assertEqual(await self.submit(),self.result());self.assertEqual(len(self.sent),1)

    async def test_cancel203_and_return3_invalidate_contiguous_path(self):
        await self.menu(203,[3]);self.assertIsNone(self.b.skill_learning_view()['candidate'])
        with self.assertRaises(ValueError):await self.submit()
        self.assertNotIn(bytes.fromhex('a62000ca00'),self.sent)

    async def test_direct_paid_choice_and_wrong_service_never_write(self):
        with self.assertRaises(ValueError):
            await self.b.npc_action('/api/npc/select',dict(epoch=self.b.epoch,request_id='bypass',npc_key='5:32',expected_resource=256,choice=202,revision=self.b.dialog_session.revision))
        with self.assertRaises(ValueError):await self.submit(expected_resource=267)
        self.assertEqual(self.sent,[])

    async def test_prerequisite_lost_while_waiting_write_lock_cancels_send(self):
        lock,task=await self.queued()
        try:self.b.world['skills'][0]['level']=self.prerequisite_level-1
        finally:lock.release()
        try:await task
        except ValueError:pass
        self.assertEqual(self.sent,[])
        self.assertNotEqual(self.result()['status'],'confirmed')

    async def test_same_entity_resource_changed_while_locked_never_sends(self):
        lock,task=await self.queued()
        try:self.b.world['entities']['5:32']['resource']=267
        finally:lock.release()
        try:await task
        except ValueError:pass
        self.assertEqual(self.sent,[])
        self.assertNotEqual(self.result()['status'],'confirmed')

    async def test_partial_receipts_expire_unconfirmed_without_retry(self):
        await self.submit();await self.receive(gold(130000));await self.receive(dialog(text='成功'))
        self.assertEqual(self.result()['status'],'pending');await self.expire()
        self.assertEqual(self.result()['status'],'unconfirmed');self.assertEqual(len(self.sent),1)

    async def test_no_matching_full_prerequisite_or_incomplete_snapshot(self):
        self.b.world['skills'][0]['level']=self.prerequisite_level-1
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        with self.assertRaises(ValueError):await self.submit()
        self.b.world['skills'][0]['level']=self.prerequisite_level;self.b.world['skills_snapshot_complete']=False
        self.assertIsNone(self.b.skill_learning_view()['candidate']);self.assertEqual(self.sent,[])

class BindLearningSessionTests(AdvancedLearningSessionTests):
    skill=10
    choice=23
    prerequisite=3
    prerequisite_level=5
    prerequisite_sp=45

    async def test_original_ice_full_level_also_qualifies_and_other_target_does_not(self):
        self.b.world['skills']=[dict(skill=27,level=3,allocated_sp=63)]
        view=self.b.skill_learning_view()
        self.assertEqual(view['candidate']['skill'],10)
        self.obj=self.envelope()
        await self.submit();await self.receive(learned(9));await self.receive(gold(130000));await self.receive(points());await self.receive(dialog(text='完成'))
        self.assertNotEqual(self.result()['status'],'confirmed')
        self.assertEqual(len(self.sent),1)

if __name__=='__main__':unittest.main()
