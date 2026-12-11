"""Synthetic timing/control-flow tests, not a server healing or asset proof."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import unittest
import fireball_growth_once as flow
from test_fireball_growth_actual_replay import replay


class PassiveRecoveryTests(unittest.TestCase):
    def probe(self, samples, *, rejection=False, unexpected_request=False):
        now=[0];index=[0];result={};checks=[];waits=[]
        x=SimpleNamespace(report={'requests':[]},save=lambda:None)
        def state():
            time,hp,mp=samples[index[0]];index[0]+=1;now[0]=time
            return {'world':{'pets':{'0:0':{'hp':hp,'max_hp':196,'stats':[0]*10+[hp,mp,196,60]}}}}
        def checked(stage,before,after):
            checks.append(after)
            if rejection:raise AssertionError('Full prefix rejected')
            if unexpected_request:x.report['requests'].append({'path':'unexpected'})
        x.state=state;x.page=SimpleNamespace(wait_for_timeout=waits.append)
        ok=flow._recover_before_attack(x,SimpleNamespace(clock=lambda:now[0]),{},checked,lambda *a:None,result)
        return ok,result,checks,waits

    def test_full_server_sample_required_with_inclusive_deadline(self):
        ok,result,checks,waits=self.probe([(0,121,60),(1000,196,59),(150000,196,60)])
        self.assertTrue(ok);self.assertEqual(len(checks),3)
        self.assertEqual(result['passive_recovery_status'],'full_from_server')
        self.assertEqual(waits,[1000,1000])
        for sample in ((150000,195,60),(150001,196,60)):
            with self.subTest(sample=sample):
                ok,result,checks,waits=self.probe([sample])
                self.assertFalse(ok);self.assertFalse(waits)
                self.assertEqual(result['passive_recovery_status'],'deadline_without_attack')

    def test_full_appearance_cannot_override_asset_failure_or_new_request(self):
        with self.assertRaisesRegex(AssertionError,'Full prefix rejected'):
            self.probe([(0,196,60)],rejection=True)
        with self.assertRaisesRegex(AssertionError,'zero HTTP'):
            self.probe([(0,196,60)],unexpected_request=True)
        with self.assertRaisesRegex(AssertionError,'clock regressed'):
            self.probe([(-1,196,60)])

    def test_timeout_runs_normal_recall_without_target_scan_or_attack(self):
        # Existing actual entry is only a shape fixture. Replies/proofs here are
        # explicit synthetic control-flow stubs, never a new actual result.
        c=replay('t1718-second-map023-growth',False,map_id='023',wounded023_growth=True,cycle_index=0)
        s=deepcopy(c.initial);pet=s['world']['pets']['1:1'];pet['hp']=pet['stats'][10]=177
        now=[0];panels=[];stages=[]
        class Page:
            def locator(self,selector):
                return SimpleNamespace(select_option=lambda value:None,text_content=lambda:'当前首空口袋槽 1')
            def wait_for_timeout(self,ms):now[0]+=ms
            def evaluate(self,*args):raise AssertionError('Timeout must not scan a target')
        class Owned:
            page=Page()
            def __init__(self):self.report={'requests':[]}
            def state(self):return deepcopy(s)
            def save(self):pass
            def panel(self,name):panels.append(name)
            def click(self,selector,path,expected,**kwargs):
                self.report['requests'].append(dict(path=path,body={**deepcopy(expected),'request_id':'synthetic-'+str(len(self.report['requests']))},http_status=200))
                body=self.report['requests'][-1]['body'];summon=path==flow.SUMMON
                self.assert_path(path)
                source=s['world']['pets'].pop('1:1'if summon else'0:0')
                s['world']['pets']['0:0'if summon else'1:1']=source
                s['world']['pet_operation']=dict(kind='pet_summon'if summon else'pet_recall',request_id=body['request_id'],epoch=s['epoch'],pocket_slot=1,active_slot=0,source_generation=body['expected_source']['generation'],status='confirmed')
                return {'status':'pending'}
            def assert_path(self,path):
                if path not in (flow.SUMMON,flow.RECALL):raise AssertionError('Unexpected business')
        x=Owned()
        def check(stage,*args):
            stages.append(stage);return dict(full_assets_verified=True,motion={'full_motion_verified':True})
        hooks=SimpleNamespace(check=check,rows=lambda s:[],events=lambda s:[],settle=lambda *a:None,clock=lambda:now[0],wait_idle=lambda:None)
        with patch.object(flow,'ROOT_REVIEWED',True),patch.object(flow,'one_command',lambda *a:None),patch.object(flow.OwnedSession,'snapshot',lambda *a:a[-1]):
            result=flow.run_growth_once(x,hooks=hooks,enabled=True,map_id='023',wounded023_growth=True)
        self.assertEqual([q['path']for q in x.report['requests']],[flow.SUMMON,flow.RECALL])
        self.assertEqual(panels,['pets','pets']);self.assertEqual(now[0],150000)
        self.assertEqual(result['attack_count'],0);self.assertEqual(result['status'],'business_segment_observed')
        self.assertEqual(result['passive_recovery_status'],'deadline_without_attack')
        self.assertNotIn('before_attack',stages);self.assertIn('recall',stages)


if __name__=='__main__':unittest.main()
