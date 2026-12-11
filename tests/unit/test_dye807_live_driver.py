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
            flow=object.__new__(driver._Dye807Flow);flow.item=807
            flow.x=SimpleNamespace(state=lambda:snapshot,report={'requests':requests},shot=lambda label:None,save=lambda:None)
            flow.p=SimpleNamespace(locator=lambda selector:button);flow.idle=lambda s:s
            if emits:
                with self.assertRaises(AssertionError):flow.cancel(lambda:None,'cancel','probe')
            else:
                flow.cancel(lambda:None,'cancel','probe');self.assertTrue(flow.x.report['probe_zero_POST'])

    def test_hard_reload_replay_rejected_before_resync(self):
        requests=[];snapshot=dict(packet_counts={},world={'inventory_operation':{'status':'confirmed'}})
        flow=object.__new__(driver._Dye807Flow);flow.item=807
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
        flow=object.__new__(driver._Dye807Flow);flow.item=807;flow.check=lambda state:state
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
        flow=object.__new__(driver._Dye807Flow);flow.item=807;flow.check=lambda state:checks.append(state) or state
        flow.p=SimpleNamespace(wait_for_timeout=waits.append)
        flow.x=SimpleNamespace(state=lambda:s,approach=lambda *a,**kw:None)
        with patch('live_owned_session.navigation',return_value={'remaining_ms':500}) as pacing:
            self.assertIs(flow.approach(283,[159,101]),s)
        self.assertEqual(waits,[750]);self.assertEqual(len(checks),2)
        self.assertEqual(s,original);self.assertTrue(pacing.call_args.kwargs['pacing'])

    def test_old806_functions_byte_exact(self):
        path='tests/browser/test_dye_item_live.py';old=subprocess.check_output(['git','show','3e056a43a98c247c29b73c92cd39d7c9bb648ae9:'+path],cwd=ROOT,text=True)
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

class PreparedFlowTests(unittest.TestCase):
    def prepared_state(self):
        s=state();s['world']['map']='111';s['world']['player']['gold']=7982724
        s['world']['inventory']['pocket']['13']=dict(slot=13,item=807,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        return s

    def test_prepared_fresh_exact_owned_source_and_balance(self):
        s=self.prepared_state();original=deepcopy(s)
        self.assertIs(driver._fresh807(s,prepared=True),s);self.assertEqual(s,original)
        for change in (lambda v:v['world'].update(map='057'),lambda v:v['world']['player'].update(gold=7982824),
                       lambda v:v['world']['inventory']['pocket']['13'].update(slot=12),
                       lambda v:v['world']['inventory']['pocket']['13'].update(count=True),
                       lambda v:v['world']['inventory']['pocket']['13'].update(duration=1),
                       lambda v:v['world']['inventory']['pocket'].update({'14':dict(v['world']['inventory']['pocket']['13'],slot=14)})):
            bad=deepcopy(s);change(bad)
            with self.subTest(change=change),self.assertRaises(AssertionError):driver._fresh807(bad,prepared=True)
        with self.assertRaises(AssertionError):driver._fresh807(s)

    def test_prepared_budget_zero_route_shop_and300_total(self):
        allowed=[dict(path=p) for p in ('/api/login','/api/characters/select','/api/inventory/use-dye','/api/resync')]
        self.assertEqual(sum(driver._budget807(allowed,300,prepared=True).values()),4)
        for path in ('/api/move','/api/npc/open','/api/npc/select','/api/shop/open','/api/shop/buy','/api/shop/close'):
            with self.subTest(path=path),self.assertRaises(AssertionError):driver._budget807([dict(path=path)],0,prepared=True)
        for elapsed in (300.001,True,float('nan')):
            with self.assertRaises(AssertionError):driver._budget807([],elapsed,prepared=True)
        with self.assertRaises(AssertionError):driver._budget807(allowed+[allowed[-1]],1,prepared=True)

    def test_explicit_prepared_entry_only_dye_finish_and_one_shot(self):
        calls=[];initial=self.prepared_state()
        class Flow:
            def __init__(self,x,raw,*,prepared):
                calls.append(('init',prepared));self.initial=initial;self.guard=SimpleNamespace(purchase=None)
            def dye(self,item):calls.append(('dye',deepcopy(item)))
            def finish(self):calls.append(('finish',));return 'final'
        x=SimpleNamespace(report={},save=lambda:None,dye807_boundary=lambda *a:None)
        with patch.object(driver,'_Dye807Flow',Flow):
            self.assertEqual(driver.run807_prepared(x,None),'final')
            with self.assertRaises(AssertionError):driver.run807_prepared(x,None)
        self.assertEqual(calls,[('init',True),('dye',initial['world']['inventory']['pocket']['13']),('finish',)])
        self.assertEqual(x.report['dye807_mode'],'prepared')
        missing=SimpleNamespace(report={},save=lambda:None)
        with self.assertRaises(AssertionError):driver.run807_prepared(missing,None)
        self.assertEqual(missing.report,{})

    def test_prepared_failure_cannot_resync_or_invent_purchase(self):
        for purchase in (None,{'status':'confirmed'}):
            calls=[];initial=self.prepared_state()
            class Flow:
                def __init__(self,*a,**kw):self.initial=initial;self.guard=SimpleNamespace(purchase=purchase)
                def dye(self,item):calls.append('dye');raise AssertionError('synthetic partial')
                def finish(self):calls.append('resync')
            x=SimpleNamespace(report={},save=lambda:None,dye807_boundary=lambda *a:None)
            with patch.object(driver,'_Dye807Flow',Flow),self.assertRaises(AssertionError):driver.run807_prepared(x,None)
            self.assertEqual(calls,['dye'] if purchase is None else [])

    def test_candidate_is_raw_saved_before_rejection_or_any_host_guard(self):
        for status in ('confirmed','unconfirmed','conflict','rejected'):
            s=self.prepared_state();s['world']['inventory_operation']=dict(request_id='actual-id',status=status)
            before=deepcopy(s);before['world']['inventory_operation']=None
            body=dict(request_id='actual-id',source_slot=13);saved=[]
            def forbidden(*a,**kw):raise AssertionError('host guard must not hide candidate')
            x=SimpleNamespace(report={'requests':[dict(path='/api/inventory/use-dye',body=body)],'steps':[]},
                snapshot=forbidden,save=lambda:saved.append('saved'),wait=lambda predicate:s if predicate(s) else None)
            f=object.__new__(driver._Dye807Flow);f.item=807;f.x=x;f.epoch=s['epoch']
            if status=='confirmed':self.assertIs(f.result('inventory_operation',body,before,'dye807_use_candidate_unvalidated'),s)
            else:
                with self.assertRaises(AssertionError):f.result('inventory_operation',body,before,'dye807_use_candidate_unvalidated')
            self.assertEqual(x.report['steps'][0]['state'],s);self.assertEqual(x.report['dye807_candidates'][0],
                dict(step='dye807_use_candidate_unvalidated',validated=False,before=before,body=body,request_count=1))
            s['world']['player']['gold']=0
            self.assertEqual(x.report['steps'][0]['state']['world']['player']['gold'],7982724)
            self.assertEqual(len(saved),1)

    def test_actual_failed_counts_show_one_command_already_excludes_none(self):
        from test_equipment_enchant_live import one_command
        r=json.loads(gzip.decompress((ROOT/'docs/evidence/t1377-actual01/report.json.gz').read_bytes()))
        self.assertEqual(r['status'],'failed');self.assertEqual(r['failure']['message'],'Exactly one transaction write required')
        b=next(v['state'] for v in r['steps'] if v['step']=='dye807_before_buy')
        tail=r['terminal_state']['packet_counts']
        self.assertEqual(tail['zone:send:None']-b['packet_counts'].get('zone:send:None',0),1)
        # Only compare the real count values through a synthetic same-epoch shell.
        # The terminal offline snapshot is NOT a captured purchase after-state.
        shell=dict(epoch=b['epoch'],packet_counts=deepcopy(tail));one_command(b,shell,157)
        shell['packet_counts']['zone:send:132']=1
        with self.assertRaises(AssertionError):one_command(b,shell,157)

class PreparedRealAssetFlowTests(unittest.TestCase):
    def test_synthetic_prepared_real_models_cancel_dye_reload_recovery(self):
        import tempfile
        import test_dye807_assets as fixture
        # Frozen helper fixture reconstructs a complete synthetic prepared entry,
        # with no purchase receipt; it is not actual T1377's missing after-state.
        for reverse,tamper in ((False,False),(True,False),(False,True)):
            with self.subTest(reverse=reverse,tamper=tamper),tempfile.TemporaryDirectory() as tmp:
                initial,rows=fixture.prepared()
                self.assertEqual(initial['world']['inventory']['pocket']['13']['item'],807)
                raw=Path(tmp)/'synthetic.ndjson'
                class Page:
                    def locator(self,*a,**kw):return SimpleNamespace(click=lambda:None)
                    def wait_for_function(self,*a,**kw):pass  # UI only, not evidence acceptance.
                    def evaluate(self,*a,**kw):return True  # Avatar resource UI is synthetic.
                    def reload(self,*a,**kw):pass
                class MemoryOwned:
                    def __init__(self):
                        self.page=Page();self.s=deepcopy(initial);self.rows=deepcopy(rows)
                        self.report=dict(raw_offset=0,requests=[],steps=[],errors=[]);self.boundaries=[];self.flush()
                    def flush(self):raw.write_text(''.join(json.dumps(r)+'\n' for r in self.rows))
                    def save(self):pass
                    def state(self):return deepcopy(self.s)
                    def snapshot(self,label,state=None):return driver.OwnedSession.snapshot(self,label,self.state() if state is None else state)
                    def shot(self,*a):pass
                    def panel(self,*a):pass
                    def wait(self,predicate,**kw):
                        s=self.state()
                        if not predicate(s):raise AssertionError('Synthetic unexpected wait')
                        return s
                    def dye807_boundary(self,stage,before,after):self.boundaries.append(stage) # Root auth only is not simulated.
                    def click(self,selector,path,body,**kw):
                        if path!='/api/inventory/use-dye':raise AssertionError('Prepared attempted other business')
                        self.s,self.rows,requests,actual=fixture.dyed(self.s,self.rows,self.report['requests'],reverse=reverse)
                        if actual!={**body,'request_id':actual['request_id']}:raise AssertionError('Synthetic UI body differs')
                        self.report['requests']=requests
                        if tamper:self.rows=[r for r in self.rows if not (r['epoch']==self.s['epoch'] and r['data'].startswith('fc'))]
                        self.s['packet_counts']['zone:send:None']=self.s['packet_counts'].get('zone:send:None',0)+1
                        self.flush()
                    def write(self,path,body,action,**kw):
                        if path!='/api/resync':raise AssertionError('Prepared attempted other write')
                        previous=self.s;self.s,self.rows=fixture.new_entry(previous,self.rows)
                        fixture.send(self.s,self.report['requests'],path,body);self.flush()
                x=MemoryOwned()
                if tamper:
                    with self.assertRaises(AssertionError):driver.run807_prepared(x,raw)
                    self.assertEqual([r['path'] for r in x.report['requests']],['/api/inventory/use-dye'])
                    candidate=[r for r in x.report['steps'] if r['step']=='dye807_use_candidate_unvalidated']
                    self.assertEqual(len(candidate),1)
                    self.assertEqual(candidate[0]['state']['world']['inventory_operation']['status'],'confirmed')
                    self.assertNotIn('dye807_dye',x.report)
                    self.assertNotIn('dye807_reload_zero_POST',x.report)
                    continue
                final=driver.run807_prepared(x,raw)
                self.assertEqual([r['path'] for r in x.report['requests']],['/api/inventory/use-dye','/api/resync'])
                self.assertEqual(x.boundaries,['fresh','resync_before','recovered'])
                self.assertEqual(final['world']['player']['color'],23017)
                self.assertNotIn('13',final['world']['inventory']['pocket'])
                self.assertNotIn('dye807_purchase',x.report)
                self.assertEqual(x.report['dye807_status'],'observed_prepared_different_color_recovery_requires_root_review')
                self.assertTrue(x.report['dye807_use_cancel_zero_POST']);self.assertTrue(x.report['dye807_reload_zero_POST'])
                self.assertEqual([r['step'] for r in x.report['dye807_candidates']],['dye807_use_candidate_unvalidated'])
                self.assertEqual(x.report['dye807_dye']['receipt']['status'],'confirmed')


class Flow808Tests(unittest.TestCase):
    def fresh(self):
        s=state();s['world']['map']='111';s['world']['player'].update(color=23017,gold=7982724,level=20)
        s['dye_item_capabilities']['profiles'].append(deepcopy(driver.DYE808_PROFILE))
        s['shop_capabilities']['66']['purchase_profiles']['808']=deepcopy(driver.DYE808_PURCHASE)
        return s

    def test_closed_mode_and_fresh808_preimage(self):
        s=self.fresh();self.assertIs(driver._fresh807(s,item=808),s)
        for item,prepared in ((True,False),(808.0,False),(806,False),(809,False),(808,True),(808,1)):
            with self.subTest(item=item,prepared=prepared),self.assertRaises(AssertionError):driver._fresh807(s,item=item,prepared=prepared)
        for change in (lambda v:v['world'].update(map='057'),lambda v:v['world']['player'].update(color=8569),
                       lambda v:v['world']['player'].update(gold=7982723),lambda v:v['world']['player'].update(level=True),
                       lambda v:v['world']['inventory']['pocket'].update({'31':{'item':808}})):
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):driver._fresh807(bad,item=808)

    def test_actual808_offer_dynamic_slot_and_exact_capability(self):
        s=self.fresh();rows=s['shop_session']['catalog']['items']
        rows[0]['resource']=808;rows[2]['resource']=808
        q,row=driver._quote807(s,item=808)
        self.assertEqual((row['slot'],q['resource'],q['profile_id']),(0,808,'ordinary-808-v1'))
        self.assertEqual(driver._quote807(s)[1]['slot'],1)
        s['shop_capabilities']['66']['purchase_profiles']['808']=deepcopy(driver.DYE807_PURCHASE)
        with self.assertRaises(AssertionError):driver._quote807(s,item=808)

    def test_808_budget_12_moves300_no_transfer_one_buy_dye_recovery(self):
        paths=['/api/move']*12+['/api/shop/open','/api/shop/buy','/api/shop/close','/api/inventory/use-dye','/api/resync']
        rows=[{'path':p} for p in paths];driver._budget807(rows,300,item=808)
        for path in ('/api/move','/api/shop/buy','/api/inventory/use-dye','/api/resync','/api/npc/open','/api/npc/select'):
            with self.assertRaises(AssertionError):driver._budget807(rows+[{'path':path}],1,item=808)
        with self.assertRaises(AssertionError):driver._budget807([],300.001,item=808)
        flow=object.__new__(driver._Dye807Flow);flow.item=808;flow.prepared=False
        with self.assertRaises(AssertionError):flow.transfer()

    def test_explicit808_order_and_no_retry_across_entries(self):
        for fail in (False,True):
            calls=[]
            class Flow:
                def __init__(self,x,raw,*,item):calls.append(('item',item))
                def purchase(self):
                    calls.append('purchase')
                    if fail:raise AssertionError('Unknown purchase')
                    return {'slot':31,'item':808}
                def dye(self,item):calls.append(('dye',item['slot'],item['item']))
                def finish(self):calls.append('finish');return 'final'
            x=SimpleNamespace(report={},save=lambda:None,dye807_boundary=lambda *a:None)
            with patch.object(driver,'_Dye807Flow',Flow):
                if fail:
                    with self.assertRaises(AssertionError):driver.run808(x,None)
                else:self.assertEqual(driver.run808(x,None),'final')
                for run in (driver.run808,driver.run807,driver.run807_prepared):
                    with self.assertRaises(AssertionError):run(x,None)
            self.assertEqual(calls,[('item',808),'purchase'] if fail else [('item',808),'purchase',('dye',31,808),'finish'])
            self.assertEqual(x.report,{'dye808_started':True})

    def test_candidate808_saved_unvalidated_with_body_before_and_count(self):
        s=self.fresh();s['world']['inventory_operation']=dict(request_id='r',status='conflict')
        flow=object.__new__(driver._Dye807Flow);flow.item=808;flow.epoch=s['epoch']
        flow.x=SimpleNamespace(report={'requests':[{}],'steps':[]},save=lambda:None,wait=lambda fn:fn(s))
        before=deepcopy(s);body={'request_id':'r','source_slot':31}
        with self.assertRaises(AssertionError):flow.result('inventory_operation',body,before,'dye808_use_candidate_unvalidated')
        row=flow.x.report['dye808_candidates'][0]
        self.assertFalse(row['validated']);self.assertEqual(row['before'],before);self.assertEqual(row['body'],body);self.assertEqual(row['request_count'],1)
        self.assertEqual(flow.x.report['steps'][0]['state'],s)
        self.assertNotIn('dye807_candidates',flow.x.report)

class Real808FlowTests(unittest.TestCase):
    def test_synthetic808_real_assets_purchase_dye_and_recovery(self):
        import tempfile
        import test_dye807_assets as fixture
        # Browser/navigation/root ownership are simulated; asset, packet and
        # receipt validation use real models. No network or actual808 claim.
        for reverse,occupied13,tamper in ((False,False,None),(True,True,None),(False,True,'purchase'),(False,False,'dye')):
            with self.subTest(reverse=reverse,occupied13=occupied13,tamper=tamper),tempfile.TemporaryDirectory() as tmp:
                initial,rows=fixture.fresh808(occupied13=occupied13);raw=Path(tmp)/'synthetic.ndjson'
                from shop_session import shop_capabilities
                initial['shop_capabilities']=shop_capabilities()  # Real frozen provider public projection.
                class Locator:
                    def click(self):pass
                    def select_option(self,*a):pass
                    def nth(self,*a):return self
                    def get_by_role(self,*a,**kw):return self
                    def is_disabled(self):return True
                    def input_value(self):return '1'
                class Page:
                    def locator(self,*a,**kw):return Locator()
                    def wait_for_function(self,*a,**kw):pass
                    def evaluate(self,*a,**kw):return True
                    def reload(self,*a,**kw):pass
                class MemoryOwned:
                    def __init__(self):
                        self.page=Page();self.s=deepcopy(initial);self.rows=deepcopy(rows)
                        self.report=dict(raw_offset=0,requests=[],steps=[],errors=[]);self.boundaries=[];self.flush()
                    def flush(self):raw.write_text(''.join(json.dumps(r)+'\n' for r in self.rows))
                    def save(self):pass
                    def state(self):return deepcopy(self.s)
                    def snapshot(self,label,state=None):return driver.OwnedSession.snapshot(self,label,self.state() if state is None else state)
                    def shot(self,*a):pass
                    def panel(self,*a):pass
                    def wait(self,predicate,**kw):
                        s=self.state()
                        if not predicate(s):raise AssertionError('Synthetic unexpected wait')
                        return s
                    def dye807_boundary(self,stage,before,after):self.boundaries.append(stage)
                    def click(self,selector,path,body,**kw):
                        old_time=self.s['bridge_ms']
                        if path=='/api/shop/open':
                            self.s,self.rows,requests=fixture.catalog(self.s,self.rows,self.report['requests'],item=808)
                            actual=requests[-1]['body']
                        elif path=='/api/shop/buy':
                            self.s,self.rows,requests,actual=fixture.purchased(self.s,self.rows,self.report['requests'],item=808)
                        elif path=='/api/shop/close':
                            self.s,self.rows,requests=fixture.closed(self.s,self.rows,self.report['requests']);actual=requests[-1]['body']
                        elif path=='/api/inventory/use-dye':
                            self.s,self.rows,requests,actual=fixture.dyed(self.s,self.rows,self.report['requests'],item=808,reverse=reverse)
                        else:raise AssertionError('808 attempted forbidden business')
                        self.assert_body(actual,body)
                        self.report['requests']=requests
                        if (tamper=='purchase' and path=='/api/shop/buy') or (tamper=='dye' and path=='/api/inventory/use-dye'):
                            opcode='be' if tamper=='purchase' else 'fc'
                            self.rows=[r for r in self.rows if not(r['epoch']==self.s['epoch'] and r['received_ms']>old_time and r['data'].startswith(opcode))]
                        self.flush()
                    def assert_body(self,actual,body):
                        if actual!={**body,'request_id':actual['request_id']}:raise AssertionError('Synthetic exact UI body differs')
                    def write(self,path,body,action,**kw):
                        if path!='/api/resync':raise AssertionError('808 attempted another write')
                        self.s,self.rows=fixture.new_entry(self.s,self.rows);fixture.send(self.s,self.report['requests'],path,body);self.flush()
                x=MemoryOwned()
                with patch.object(driver._Dye807Flow,'approach',lambda f,*a:f.idle(f.x.state())),patch('live_owned_session.npc',return_value={'id':6,'key':'5:6','resource':66}):
                    if tamper:
                        with self.assertRaises(AssertionError):driver.run808(x,raw)
                        self.assertNotIn('/api/resync',[r['path'] for r in x.report['requests']])
                        suffix='purchase' if tamper=='purchase' else 'use'
                        self.assertEqual(x.report['steps'][-1]['step'],f'dye808_{suffix}_candidate_unvalidated')
                        self.assertFalse(x.report['dye808_candidates'][-1]['validated'])
                        if tamper=='purchase':self.assertNotIn('/api/inventory/use-dye',[r['path'] for r in x.report['requests']])
                        continue
                    final=driver.run808(x,raw)
                self.assertEqual([r['path'] for r in x.report['requests']],['/api/shop/open','/api/shop/buy','/api/shop/close','/api/inventory/use-dye','/api/resync'])
                self.assertEqual(x.boundaries,['fresh','resync_before','recovered'])
                self.assertEqual(final['world']['player']['color'],22176)
                source=x.report['dye808_purchase']['receipt']['slot']
                self.assertNotIn(str(source),final['world']['inventory']['pocket'])
                if occupied13:self.assertNotEqual(source,13)
                for key in ('buy_cancel_zero_POST','use_cancel_zero_POST','reload_zero_POST'):self.assertTrue(x.report['dye808_'+key])
                self.assertEqual(len(x.report['dye808_candidates']),2)
                self.assertFalse(any(k.startswith('dye807_') for k in x.report))
                self.assertEqual(x.report['dye808_dye']['receipt']['status'],'confirmed')

if __name__=='__main__':unittest.main()
