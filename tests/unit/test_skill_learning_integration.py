"""Production trusted paths/profile/policy and public route with fake transport."""
import _paths
import unittest
import test_skill_learning_session as fixture
from standalone import StandaloneBridge
from npc_policy import POLICY


class LearningIntegrationTests(fixture._SkillLearningSessionFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.policy.stop()
        self.b._skill_learning_profile=StandaloneBridge._skill_learning_profile.__get__(self.b)
        self.b._skill_learning_paths=StandaloneBridge._skill_learning_paths.__get__(self.b)

    async def test_production_menu_candidate_public_route_and_receipts(self):
        for skill in (2,3,7):
            await self.receive(fixture.gold(20000))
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
        for choice in (53,72,74,82,83,84,88,121,202):self.assertEqual(POLICY[267]['choices'][choice],'read_only')


if __name__=='__main__':unittest.main()
