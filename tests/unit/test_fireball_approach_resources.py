"""Pure current-entity resource filter; no browser/game or future target claim."""
import _paths
import sys,unittest
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
import test_fireball_live as driver

class ApproachResourcesTests(unittest.TestCase):
    def fixture(self):
        rows=[dict(key='4:'+str(i),kind=4,resource=r,status=0,hp=10,cell=[10+i,10])for i,r in enumerate((1,197,2,197),1)]
        s=dict(world=dict(entities={e['key']:e for e in rows}))
        x=SimpleNamespace(page=Mock(),report={},save=Mock(),write=Mock())
        x.page.evaluate.return_value=dict(cell=[12,10],key='4:2',length=3)
        return x,s,Mock(return_value=s)
    def test_default_none_keeps_original_entities_and_output(self):
        x,s,walker=self.fixture();before=deepcopy(s)
        result=driver.approach_visible_monster(x,s,walker=walker)
        self.assertIs(result,s);self.assertEqual(x.page.evaluate.call_args.args[1],list(s['world']['entities'].values()))
        self.assertEqual(x.report,{'approach_hint':{'cell':[12,10],'key':'4:2','length':3}})
        walker.assert_called_once_with(x,[12,10],limit=4);x.write.assert_not_called();self.assertEqual(s,before)
    def test_only_actual_current197_rows_reach_unchanged_planner(self):
        x,s,walker=self.fixture();before=deepcopy(s)
        self.assertIs(driver.approach_visible_monster(x,s,walker=walker,resources=(197,)),s)
        selected=x.page.evaluate.call_args.args[1]
        self.assertEqual([e['key']for e in selected],['4:2','4:4'])
        self.assertIs(selected[0],s['world']['entities']['4:2']);self.assertEqual(s,before)
        walker.assert_called_once_with(x,[12,10],limit=4)
    def test_invalid_scope_rejected_before_any_page_or_walker(self):
        for resources in ((),[],[197],197,'197',(True,),(197,False),(0,),(-1,),(65536,),(197.0,),(197,197),({'x':1},)):
            with self.subTest(resources=resources):
                x,s,walker=self.fixture()
                with self.assertRaisesRegex(AssertionError,'Explicit resources'):driver.approach_visible_monster(x,s,walker=walker,resources=resources)
                x.page.evaluate.assert_not_called();walker.assert_not_called();x.save.assert_not_called();x.write.assert_not_called();self.assertEqual(x.report,{})
    def test_no_matching_living_current_monster_does_not_send(self):
        x,s,walker=self.fixture();s['world']['entities']['4:2']['status']=1;s['world']['entities']['4:4']['hp']=0
        with self.assertRaisesRegex(AssertionError,'No current visible'):driver.approach_visible_monster(x,s,walker=walker,resources=(197,))
        x.page.evaluate.assert_not_called();walker.assert_not_called();x.write.assert_not_called();self.assertEqual(x.report,{})
    def test_stalled_native_planner_does_not_walk_or_publish_hint(self):
        x,s,walker=self.fixture();x.page.evaluate.return_value=None
        with self.assertRaisesRegex(AssertionError,'No bounded approach'):driver.approach_visible_monster(x,s,walker=walker,resources=(197,))
        walker.assert_not_called();x.save.assert_not_called();x.write.assert_not_called();self.assertEqual(x.report,{})
    def test_resource_bounds_and_bool_entity_not_aliased_to_one(self):
        x,s,walker=self.fixture();s['world']['entities']['4:1']['resource']=True;s['world']['entities']['4:2']['resource']=65535
        driver.approach_visible_monster(x,s,walker=walker,resources=(1,65535))
        self.assertEqual([e['key']for e in x.page.evaluate.call_args.args[1]],['4:2'])
    def test_default_walker_is_preserved(self):
        x,s,unused=self.fixture()
        with patch.object(driver,'walk',return_value=s)as walker:
            self.assertIs(driver.approach_visible_monster(x,s,resources=(197,)),s)
            walker.assert_called_once_with(x,[12,10],limit=4)
    def test_goal_budget33_keeps_segment_native_limits_and_four_moves(self):
        x,s,walker=self.fixture()
        driver.approach_visible_monster(x,s,resources=(197,),walker=walker,max_path_points=33)
        script=x.page.evaluate.call_args.args[0]
        self.assertIn('r.path.length<=33',script)
        self.assertIn('maxSteps:8,maxNativeSteps:9',script)
        self.assertIn('local.path.length>17||reported.path.length>49',script)
        walker.assert_called_once_with(x,[12,10],limit=4)
        y,t,other=self.fixture();driver.approach_visible_monster(y,t,walker=other)
        self.assertEqual(script.replace('r.path.length<=33','r.path.length<=17'),y.page.evaluate.call_args.args[0])
    def test_other_goal_budgets_reject_before_planning(self):
        for limit in (True,False,None,0,16,18,32,34,17.0,'33'):
            with self.subTest(limit=limit):
                x,s,walker=self.fixture()
                with self.assertRaisesRegex(AssertionError,'goal budget'):
                    driver.approach_visible_monster(x,s,walker=walker,max_path_points=limit)
                x.page.evaluate.assert_not_called();walker.assert_not_called();x.write.assert_not_called()

if __name__=='__main__':unittest.main()
