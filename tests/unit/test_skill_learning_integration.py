"""Production trusted paths/profile/policy and public route with fake transport."""
import _paths
import unittest
from copy import deepcopy
from unittest.mock import patch
import skill_learning_profiles as provider
from dialogs import DialogSession
import test_skill_learning_session as fixture
from standalone import StandaloneBridge
from npc_policy import POLICY


class _ProductionLearningFixture(fixture._SkillLearningSessionFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.policy.stop()
        self.b._skill_learning_profile=StandaloneBridge._skill_learning_profile.__get__(self.b)
        self.b._skill_learning_paths=StandaloneBridge._skill_learning_paths.__get__(self.b)


class LearningIntegrationTests(_ProductionLearningFixture):
    async def test_production_menu_candidate_public_route_and_receipts(self):
        for skill in (2,3,4,7,8):
            await self.receive(fixture.gold(50000))
            for index,choice in enumerate(self.b._skill_learning_paths()[skill]):
                path=self.b._skill_learning_paths()[skill]
                await self.menu(choice,[path[index+1] if index+1<len(path) else 201,202])
            c=self.b.skill_learning_view()['candidate']
            self.assertEqual(c['skill'],skill)
            obj={k:v for k,v in c.items() if k!='cost'};obj['request_id']='actual-api-'+str(skill)
            result=await self.b.api_post('/api/skills/learn',obj)
            self.assertEqual(result['status'],'pending')
            for body in (fixture.points(c['expected']['skill_points']),
                         fixture.gold(c['expected']['gold']-c['cost']['gold']),fixture.learned(skill),fixture.dialog()):
                await self.receive(body)
            self.assertEqual(self.b.skill_learning_view()['operation']['status'],'confirmed')
            self.assertEqual(self.b.world['skills'][-1]['skill'],skill)
        self.assertNotIn(201,POLICY[267]['choices'])
        for choice in (53,72,73,74,82,83,84,85,88,89,121,202):self.assertEqual(POLICY[267]['choices'][choice],'read_only')


class _TargetLearningChecks:
    async def asyncSetUp(self):
        await super().asyncSetUp()
        await self.receive(fixture.gold(50000))
        await self.receive(b'\x4a\x02'+fixture.learned(1,2,8)[1:]+fixture.learned(2,1,3)[1:])
        await self.choose_target()

    async def choose_target(self):
        path=self.b._skill_learning_paths()[self.SKILL]
        for index,choice in enumerate(path):
            await self.menu(choice,[path[index+1]] if index<4 else [201,202])
        self.obj=self.envelope()|{'request_id':f'target-{self.SKILL}-{self.menu_index}'}
        self.frames.clear();self.sent.clear()

    def proofs(self):
        return (fixture.points(self.obj['expected']['skill_points']),
                fixture.gold(self.obj['expected']['gold']-self.GOLD),
                fixture.learned(self.SKILL),fixture.dialog())

    async def test_current_fee_zero_sp_and_exact_target_require_all_proofs(self):
        c=self.b.skill_learning_view()['candidate']
        self.assertEqual(c['cost'],dict(gold=self.GOLD,skill_points=0))
        before=deepcopy(self.b.world)
        result=await self.b.api_post('/api/skills/learn',self.obj)
        self.assertEqual(result['status'],'pending')
        self.assertEqual(self.b.world,before)
        self.assertEqual(self.sent,[bytes.fromhex('a62000c900')])
        points,gold,row,reply=self.proofs()
        # Even unchanged SP must actually arrive as46, and all economics need A7.
        await self.complete((gold,row,reply))
        self.assertEqual(self.result()['status'],'pending')
        await self.receive(points)
        self.assertEqual(self.result()['status'],'confirmed')
        self.assertEqual(self.result()['observed']['skill'],
                         dict(skill=self.SKILL,level=0,allocated_sp=0))
        self.assertEqual(self.b.world['skills'][:-1],before['skills'])
        self.assertEqual(await self.submit(),self.result())
        self.assertEqual(len(self.frames),1)

    async def test_shared_prefix_wrong_category_and_original_return_page_clear_chain(self):
        path=self.b._skill_learning_paths()[self.SKILL]
        await self.menu(1,[53]);await self.menu(53,[73,74])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        wrong=73 if self.SKILL==4 else 74
        await self.menu(wrong,[path[3]])
        await self.menu(path[3],[121]);await self.menu(121,[201])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        with self.assertRaises(ValueError):await self.submit(revision=self.b.dialog_session.revision)
        await self.choose_target()
        # The actual script returns85 to73,89 to74; never reconstruct a path.
        await self.menu(202,[wrong]);await self.menu(wrong,[path[3]])
        await self.menu(path[3],[121]);await self.menu(121,[201])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        self.assertNotIn(bytes.fromhex('a62000c900'),self.sent)

    async def test_ordinary_201_wrong_client_skill_and_old_epoch_never_write(self):
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/select',dict(epoch=self.b.epoch,
                request_id='ordinary-paid',npc_key='5:32',expected_resource=267,
                revision=self.obj['revision'],choice=201))
        for skill in (1,2,8 if self.SKILL==4 else 4):
            with self.assertRaises(ValueError):await self.submit(skill=skill)
        with self.assertRaises(ValueError):await self.submit(epoch=self.b.epoch-1)
        self.assertEqual(self.frames,[])

    async def test_old_known_skill49_forces_resync_without_completing_target(self):
        await self.submit()
        await self.receive(fixture.learned(1,2,8))
        # Standalone rejects an already-owned49 before the learning reducer,
        # clears the skill snapshot and seals the request during phase change.
        self.assertEqual(self.result()['status'],'unconfirmed')
        self.assertTrue(self.b.skill_change_resync)
        self.assertEqual(self.b.phase,'reconnecting')
        self.assertFalse(self.b.world['skills_snapshot_complete'])
        self.assertIsNone(self.b.skill_learning_pending)
        self.assertIsNone(self.result()['observed'])
        previous=deepcopy(self.result())
        await self.receive(fixture.learned(self.SKILL))
        self.assertEqual(self.result(),previous)
        self.assertEqual(self.b.world['skills'],[])
        self.assertEqual(await self.submit(),previous)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames),1)

    async def test_other_new_target49_conflicts_and_never_completes_target(self):
        await self.submit()
        await self.receive(fixture.learned(8 if self.SKILL==4 else 4))
        self.assertEqual(self.result()['status'],'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames),1)

    async def test_configuration_removed_or_drifted_before_write_is_closed(self):
        for entry in (None,(0,self.GOLD+1,0),(1,self.GOLD,0),(0,self.GOLD,1)):
            rows=dict(provider._CONFIGURATIONS)
            if entry is None:del rows[self.SKILL]
            else:rows[self.SKILL]=entry
            with patch.object(provider,'_CONFIGURATIONS',rows):
                self.assertIsNone(self.b.skill_learning_view()['candidate'])
                with self.assertRaises(ValueError):await self.submit()
        self.assertEqual(self.frames,[])

    async def test_configuration_revoked_while_write_queued_writes_nothing(self):
        lock,task=await self.queued()
        rows=dict(provider._CONFIGURATIONS);del rows[self.SKILL]
        with patch.object(provider,'_CONFIGURATIONS',rows):
            lock.release()
            self.assertEqual((await task)['status'],'unconfirmed')
        self.assertEqual(self.frames,[])

    async def test_partial_result_recovery_keeps_receipt_unconfirmed_without_resend(self):
        await self.submit();await self.receive(self.proofs()[1]);await self.expire()
        previous=deepcopy(self.result())
        self.assertEqual(previous['status'],'unconfirmed')
        self.assertEqual(previous['skill'],self.SKILL)
        self.b.epoch+=1;self.b.world=deepcopy(self.b.world)
        self.b.dialog_session=DialogSession()
        self.b.reset_shop_purchase_entry();self.b.reset_owner_pet_entry()
        await self.receive(b'\x4a\x03'+fixture.learned(1,2,8)[1:]+fixture.learned(2,1,3)[1:]
                           +fixture.learned(self.SKILL)[1:])
        self.assertEqual(self.result(),previous|{'prior_session':True})
        with self.assertRaises(ValueError):await self.submit(epoch=self.b.epoch)
        self.assertEqual(len(self.frames),1)


class StunLearningIntegrationTests(_TargetLearningChecks,_ProductionLearningFixture):
    SKILL=4
    GOLD=30000


class FireballLearningIntegrationTests(_TargetLearningChecks,_ProductionLearningFixture):
    SKILL=8
    GOLD=6000


if __name__=='__main__':unittest.main()
