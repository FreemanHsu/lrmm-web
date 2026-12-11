"""Synthetic unsent target races, not new server attacks or path evidence."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import unittest
import fireball_growth_once as flow


class CandidateWaitTests(unittest.TestCase):
    def probe(self,sequence,*,late=False,mutation=None):
        now=[0];calls=[];checks=[];selected=[];result={}
        entity=lambda key:dict(key=key,resource=197,entry_generation=8)
        state=dict(epoch=1001,world={'pets':{'0:0':{'resource':208,'generation':7}}})
        x=SimpleNamespace(report={'requests':[]},state=lambda:deepcopy(state),save=lambda:None)
        def evaluate(script,key):
            calls.append(key)
            chosen=sequence.pop(0)if sequence else None
            if key is not None and late:now[0]=5000
            if key is not None and mutation=='HTTP':x.report['requests'].append({'path':'unexpected'})
            if key is not None and mutation=='armed':x.armed=('uncertain',)
            return dict(actors=[dict(action=0,route=[],segment=None)],
                candidates=[]if chosen is None else[dict(entity=entity(chosen))])
        x.page=SimpleNamespace(evaluate=evaluate,locator=lambda selector:SimpleNamespace(select_option=selected.append),
            wait_for_timeout=lambda ms:now.__setitem__(0,now[0]+ms))
        def check(stage,*args):
            checks.append(stage)
            if mutation=='asset':raise AssertionError('Full assets rejected')
        def binding(s,key,**kw):
            e=entity(key)
            if mutation=='generation':e['entry_generation']=9
            return dict(entity=e)
        with patch.object(flow,'context',lambda *a,**k:None),patch.object(flow,'current_target',binding):
            prepared=flow.prepare_growth_attack(x,SimpleNamespace(clock=lambda:now[0]),state,state,
                check,lambda *a:None,result,'synthetic native predicate',map_id='023')
        self.assertTrue(all(stage=='recall_eligibility'for stage in checks))
        self.assertFalse(x.report['requests'])
        return prepared,result,selected,now[0],calls

    def test_moving_target_rechecked_then_new_current_target_prepared(self):
        prepared,result,selected,elapsed,calls=self.probe(['4:166',None,'4:167','4:167'])
        self.assertEqual(prepared[1]['target'],'4:167')
        self.assertEqual(selected,['4:166','4:167'])
        self.assertEqual(calls,[None,'4:166',None,'4:167'])
        self.assertEqual(elapsed,100)
        self.assertEqual(len(result['candidate_rechecks']),2)

    def test_lost_path_exhausts_original_window_without_reservation(self):
        prepared,result,selected,elapsed,calls=self.probe(['4:166',None])
        self.assertIsNone(prepared);self.assertEqual(elapsed,5000)
        self.assertEqual(selected,['4:166']);self.assertLessEqual(len(calls),52)

    def test_reachable_but_late_final_geometry_cannot_prepare_attack(self):
        prepared,result,selected,elapsed,calls=self.probe(['4:166','4:166'],late=True)
        self.assertIsNone(prepared);self.assertTrue(result['candidate_wait_expired'])

    def test_no_candidates_is_bounded_without_selection(self):
        prepared,result,selected,elapsed,calls=self.probe([])
        self.assertIsNone(prepared);self.assertFalse(selected);self.assertEqual(elapsed,5000)

    def test_identity_assets_or_unexpected_write_stop_without_reselection(self):
        for mutation in ('generation','asset','HTTP','armed'):
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError):
                self.probe(['4:166','4:166'],mutation=mutation)

    def test_final_predicate_cannot_substitute_another_entity(self):
        with self.assertRaisesRegex(AssertionError,'Selected native-path identity changed'):
            self.probe(['4:166','4:167'])


if __name__=='__main__':unittest.main()
