"""Finite807 flow controls only; no browser/socket/credentials or mocked asset acceptance."""
import ast
import gzip
import json
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
for d in ('tests/browser','gateway','tools'):sys.path.insert(0,str(ROOT/d))
import test_dye_item_live as driver


def state():
    return dict(epoch=20,phase='online',ready=True,world=dict(map='057',player=dict(name='1707120702',type=0,color=8569,appearance=0,hp=73,gold=1000),
        inventory=dict(pocket={},equipment={}),pets={f'1:{i}':dict(storage=1) for i in range(6)},
        pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True),
        dye_item_capabilities=dict(profiles=[deepcopy(driver.DYE807_PROFILE)]),
        shop_capabilities={'66':{'purchase_profiles':{'807':deepcopy(driver.DYE807_PURCHASE)}}},
        shop_session=dict(catalog=dict(resource=66,mode=0,tax_ratio=100,items=[
            dict(slot=0,kind=2,resource=806,base_price=100),dict(slot=1,kind=2,resource=807,base_price=123),
            dict(slot=2,kind=2,resource=807,base_price=124)])))


class FlowTests(unittest.TestCase):
    def test_fresh_exact_character_color_equipment_roster(self):
        s=state();original=deepcopy(s);self.assertIs(driver._fresh807(s),s);self.assertEqual(s,original)
        for mutate in [lambda v:v['world']['player'].update(name='arlen1707'),lambda v:v['world']['player'].update(type=False),
                       lambda v:v['world']['player'].update(color=23017),lambda v:v['world']['player'].update(appearance=17),
                       lambda v:v['world']['inventory']['equipment'].update({'1':{'item':9315}}),
                       lambda v:v['world']['pets']['1:0'].update(storage=0),lambda v:v['world']['pets'].pop('1:0'),
                       lambda v:v['dye_item_capabilities']['profiles'][0].update(color=22176),
                       lambda v:v['world']['inventory']['pocket'].update({'3':{'item':807}})]:
            v=deepcopy(s);mutate(v)
            with self.subTest(mutate=mutate),self.assertRaises(AssertionError):driver._fresh807(v)

    def test_dynamic_catalog_slot_price_duplicate_rows_not_renumbered(self):
        s=state();before=deepcopy(s);quote,row=driver._quote807(s)
        self.assertEqual((row['slot'],quote['base_price'],quote['total']),(1,123,123));self.assertEqual(s,before)
        s['shop_session']['catalog']['items'][0]['resource']=807
        self.assertEqual(driver._quote807(s)[1]['slot'],0)

    def test_quote_unknown_bool_tax_price_capability_decline(self):
        for mutate in [lambda v:v['shop_session']['catalog'].update(tax_ratio=99),
                       lambda v:v['shop_session']['catalog'].update(mode=False),
                       lambda v:v['shop_session']['catalog']['items'][1].update(slot=True),
                       lambda v:v['shop_session']['catalog']['items'][1].update(base_price=True),
                       lambda v:v['shop_session']['catalog']['items'][1].update(base_price=501),
                       lambda v:v['shop_session']['catalog']['items'][1].update(base_price=0),
                       lambda v:v['shop_capabilities']['66']['purchase_profiles']['807'].update(max_count=True),
                       lambda v:v['world']['player'].update(gold=122)]:
            s=state();mutate(s)
            with self.subTest(mutate=mutate),self.assertRaises(AssertionError):driver._quote807(s)

    def test_no_offer_does_not_guess_historical_slot(self):
        s=state();s['shop_session']['catalog']['items']=s['shop_session']['catalog']['items'][:1]
        with self.assertRaises(AssertionError):driver._quote807(s)

    def test_terminal_partial_or_wrong_id_never_allows_followup(self):
        s=state()
        for field in ('inventory_operation','shop_operation'):
            for status in ('unconfirmed','conflict','rejected'):
                s['world'][field]=dict(request_id='r',status=status)
                with self.subTest(field=field,status=status),self.assertRaises(AssertionError):driver._terminal807(s,field,'r',20)
            s['world'][field]=dict(request_id='r',status='pending');self.assertFalse(driver._terminal807(s,field,'r',20))
            s['world'][field]=dict(request_id='old',status='confirmed');self.assertFalse(driver._terminal807(s,field,'r',20))
            s['world'][field]=dict(request_id='r',status='confirmed');self.assertTrue(driver._terminal807(s,field,'r',20))
            s['world'][field]['prior_session']=True
            with self.assertRaises(AssertionError):driver._terminal807(s,field,'r',20)
            with self.assertRaises(AssertionError):driver._terminal807(s,field,'r',19)

    def test_budget_24_and600_global_no_entry_reset(self):
        moves=[{'path':'/api/move'}]*24;self.assertEqual(driver._budget807(moves,600)['/api/move'],24)
        for req,elapsed in [(moves+[moves[0]],1),(moves,600.001),(moves,float('nan')),(moves,True),([{'path':'/api/inventory/enchant'}],1)]:
            with self.subTest(elapsed=elapsed),self.assertRaises(AssertionError):driver._budget807(req,elapsed)
        for path in ('/api/shop/buy','/api/inventory/use-dye','/api/resync','/api/npc/select'):
            with self.assertRaises(AssertionError):driver._budget807([dict(path=path)]*2,1)

    def test_missing_root_hook_zero_initialization(self):
        x=SimpleNamespace(report={},save=lambda:None)
        with patch.object(driver,'_Dye807Flow') as flow,self.assertRaises(AssertionError):driver.run807(x,None)
        flow.assert_not_called();self.assertEqual(x.report,{})

    def test_one_shot_failure_does_not_purchase_dye_or_retry(self):
        calls=[]
        class Stop:
            def __init__(self,*a):calls.append('init')
            def transfer(self):calls.append('transfer');raise AssertionError('unowned entry')
            def purchase(self):calls.append('purchase')
        x=SimpleNamespace(report={},save=lambda:None,dye807_boundary=lambda *a:None)
        with patch.object(driver,'_Dye807Flow',Stop):
            with self.assertRaises(AssertionError):driver.run807(x,None)
            with self.assertRaises(AssertionError):driver.run807(x,None)
        self.assertEqual(calls,['init','transfer'])

    def test_unconfirmed_purchase_control_flow_never_calls_dye(self):
        calls=[]
        class Stop:
            def __init__(self,*a):pass
            def transfer(self):calls.append('transfer')
            def purchase(self):calls.append('purchase');raise AssertionError('unconfirmed')
            def dye(self,*a):calls.append('dye')
            def finish(self):calls.append('finish')
        x=SimpleNamespace(report={},save=lambda:None,dye807_boundary=lambda *a:None)
        with patch.object(driver,'_Dye807Flow',Stop),self.assertRaises(AssertionError):driver.run807(x,None)
        self.assertEqual(calls,['transfer','purchase'])

    def test_confirmed_stage_order_returns_without_close(self):
        calls=[]
        class Flow:
            def __init__(self,*a):pass
            def transfer(self):calls.append('transfer')
            def purchase(self):calls.append('purchase');return 'actual_source'
            def dye(self,item):self.item=item;calls.append('dye:'+item)
            def finish(self):calls.append('finish');return 'final'
        x=SimpleNamespace(report={},save=lambda:None,dye807_boundary=lambda *a:None)
        with patch.object(driver,'_Dye807Flow',Flow):self.assertEqual(driver.run807(x,None),'final')
        self.assertEqual(calls,['transfer','purchase','dye:actual_source','finish'])

    def test_cancel_actual_control_rejects_post(self):
        for emits in (False,True):
            requests=[]; snapshot=dict(packet_counts={})
            button=SimpleNamespace(click=lambda:requests.append(dict(path='/api/shop/buy')) if emits else None)
            flow=object.__new__(driver._Dye807Flow)
            flow.x=SimpleNamespace(state=lambda:snapshot,report={'requests':requests},shot=lambda label:None,save=lambda:None)
            flow.p=SimpleNamespace(locator=lambda selector:button);flow.idle=lambda s:s
            if emits:
                with self.assertRaises(AssertionError):flow.cancel(lambda:None,'cancel','probe')
            else:
                flow.cancel(lambda:None,'cancel','probe');self.assertTrue(flow.x.report['probe_zero_POST'])

    def test_hard_reload_replay_rejected_before_resync(self):
        requests=[];snapshot=dict(packet_counts={},world={'inventory_operation':{'status':'confirmed'}})
        flow=object.__new__(driver._Dye807Flow)
        boundary=unittest.mock.Mock()
        flow.x=SimpleNamespace(snapshot=lambda label:snapshot,report={'requests':requests},dye807_boundary=boundary)
        flow.p=SimpleNamespace(reload=lambda **kw:requests.append(dict(path='/api/inventory/use-dye')))
        flow.idle=lambda s:s;flow.ready=lambda:None
        with self.assertRaises(AssertionError):flow.finish()
        boundary.assert_not_called()

    def test_real_historical283_reported_path_does_not_require_arrival_ack(self):
        from live_owned_session import npc
        r=json.loads(gzip.decompress((ROOT/'docs/evidence/t1068-route02/report.json.gz').read_bytes()))
        s=next(v['state'] for v in r['steps'] if v['step']=='npc300_before_read_283_1')
        original=deepcopy(s);self.assertNotEqual(s['latest'][0]['cell'],s['latest'][0]['target'])
        flow=object.__new__(driver._Dye807Flow);flow.check=lambda state:state
        self.assertIs(flow.idle(s),s);self.assertEqual(npc(s,283,near=True)['resource'],283)
        self.assertEqual(s,original)
        for change in (lambda v:v.update(pending={'id':'pending'}),
                       lambda v:v['latest'][0].update(position_valid=False),
                       lambda v:v['latest'][0].update(position_requires_resync=True)):
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):flow.idle(bad)

    def test_approach_paces_then_rechecks_without_rewriting_wire_position(self):
        r=json.loads(gzip.decompress((ROOT/'docs/evidence/t1068-route02/report.json.gz').read_bytes()))
        s=next(v['state'] for v in r['steps'] if v['step']=='npc300_before_read_283_1');original=deepcopy(s);waits=[];checks=[]
        flow=object.__new__(driver._Dye807Flow);flow.check=lambda state:checks.append(state) or state
        flow.p=SimpleNamespace(wait_for_timeout=waits.append)
        flow.x=SimpleNamespace(state=lambda:s,approach=lambda *a,**kw:None)
        with patch('live_owned_session.navigation',return_value={'remaining_ms':500}) as pacing:
            self.assertIs(flow.approach(283,[159,101]),s)
        self.assertEqual(waits,[750]);self.assertEqual(len(checks),2)
        self.assertEqual(s,original);self.assertTrue(pacing.call_args.kwargs['pacing'])

    def test_old806_functions_byte_exact(self):
        path='tests/browser/test_dye_item_live.py';old=subprocess.check_output(['git','show','3e056a43:'+path],cwd=ROOT,text=True)
        new=(ROOT/path).read_text()
        def funcs(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
        a,b=funcs(old),funcs(new)
        for name in ('assets','choose','proofs','run','main'):self.assertEqual(a[name],b[name],name)

    def test_new_mode_has_no_browser_auth_or_close_calls_and_window_wait(self):
        source=(ROOT/'tests/browser/test_dye_item_live.py').read_text();tree=ast.parse(source)
        nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ('_Dye807Flow','run807')]
        attrs=[n.func.attr for root in nodes for n in ast.walk(root) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
        for name in ('goto','select_owned_character','close','launch','connect'):self.assertNotIn(name,attrs)
        self.assertIn('window.worldPreview?.live?.ready',source)

if __name__=='__main__':unittest.main()
