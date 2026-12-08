"""T616 offline differential/control-flow tests; fixtures are memory-only."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import socket
import struct
import tempfile
import unittest
from unittest.mock import Mock,patch
import uuid
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t616',ROOT/'tests/browser/test_pet_combat_preparation_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
REPORT=ROOT/'docs/evidence/t613-natural-leaf-actual03/report.json'
TERMINAL=ROOT/'docs/evidence/t613-offline-final-state-03.json'
PROOF=ROOT/'docs/evidence/t613-root-verification-03.json'

def prior():return [json.loads(p.read_text()) for p in (REPORT,TERMINAL,PROOF)]
def initial():
    r,t,p=prior();ref,_=d.prior_reference(r,t,p,d.sha(REPORT),d.sha(TERMINAL))
    s=deepcopy(next(v['state'] for v in r['steps'] if v['step']=='before_normal_close'))
    s.update(epoch=223,retry=0,last_event_id=100);s['world'].update(ref);s['world']['player'].pop('status',None)
    s['world']['player']['cell']=[180,145];s['world']['combat']['target']=None
    s['latest']=[dict(slot=0,generation=0,cell=[180,145],target=[180,145],position_valid=True,budget=4)]
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,'zone:receive:104':1,'zone:receive:67':1,'zone:receive:103':6}
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    s['world']['map_collision'].update(epoch=223,entry_generation=10)
    s['world']['inventory_operation']=s['world']['pet_operation']=s['pet_revive_scroll_operation']=None
    s['pet_revive_scroll_operations']=[]
    return s,ref

def action(before,path):
    body=d.expected_post(path,before,before['epoch'],{'request_id':str(uuid.uuid4())});after=deepcopy(before)
    w=after['world'];op=dict(request_id=body['request_id'],status='confirmed');events=[]
    def event(kind,**kw):events.append(dict(type=kind,epoch=before['epoch'],id=before['last_event_id']+len(events)+1,**kw))
    def count(key,n=1):after['packet_counts'][key]=after['packet_counts'].get(key,0)+n
    if path==d.HEAL:
        del w['inventory']['pocket']['12'];w['player']['stats'][10]=w['player']['hp']=44
        op.update(kind='use_hp',source_slot=12,item=body['expected']);w['inventory_operation']=op
        event('inventory_delta',slot=12,item=None);event('vitals',actor_kind=3,index=10,value=44)
        count('zone:send:132');count('zone:receive:133');count('zone:receive:189');event('inventory_operation',operation=deepcopy(op))
    elif path==d.SCROLL:
        old=w['pets']['1:0'];w['pets']['1:0']=d.projected(d.packet(old).revived(),old['generation']);w['inventory']['pocket']['2']['count']=9
        op.update(kind='pet_revive_scroll',epoch=before['epoch'],item_slot=2,pocket_slot=0,source_generation=old['generation'],item_count_before=10,gold_before=w['player']['gold'])
        after['pet_revive_scroll_operation']=op;after['pet_revive_scroll_operations']=[deepcopy(op)]
        event('inventory_delta',slot=2,item=deepcopy(w['inventory']['pocket']['2']));event('pet_revive_scroll_operation',operation=deepcopy(op))
        count('zone:send:195');count('zone:receive:164');count('zone:receive:133')
    else:
        old=w['pets'].pop('1:0');view=d.revived_view(old).converted(0,0,()).updated_stats(old['stats'],0)
        w['pets']['0:0']=d.projected(view,7);after['latest'].append(dict(slot=1,generation=7,cell=[180,145],target=[180,145],position_valid=True))
        op.update(kind='pet_summon',epoch=before['epoch'],pocket_slot=0,active_slot=0,source_generation=old['generation']);w['pet_operation']=op
        event('owner_pets',pets=deepcopy(w['pets']));event('pet_operation',operation=deepcopy(op))
        count('zone:send:141');count('zone:receive:143');count('zone:receive:188')
    after['last_event_id']=events[-1]['id'];return after,body,events

def prepared():
    s,_=initial();events=[]
    for path in d.ACTIONS:s,body,rows=action(s,path);events+=rows
    return s,events

def recovered(before):
    s=deepcopy(before);s.update(epoch=224,retry=1,last_event_id=250)
    s['world']['player']['entity_id']+=1;s['world']['map_collision']['entry_generation']+=1
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,'zone:receive:104':1,'zone:receive:67':1,'zone:receive:103':6}
    s['transport']['last_close']=dict(epoch=223,complete=True,roles=['login','manager','zone'])
    old=s['world']['pets']['0:0'];raw=bytearray.fromhex(old['origin']['record_hex']);raw[0:2]=b'\0\0';raw[30]=0
    raw[62:90]=struct.pack('<14H',*old['stats']);raw[100]=old['synergy'];raw[96:100]=b'abcd'
    seed=d.projected(d.PetView.from_packet(b'\x67'+raw),1);s['world']['pets']['0:0']=seed
    s['latest'][1]['generation']=1;s['world']['inventory_operation']=s['world']['pet_operation']=None
    s['pet_revive_scroll_operation']=dict(s['pet_revive_scroll_operation'],prior_session=True);s['pet_revive_scroll_operations']=[]
    events=[dict(type='owner_pets',epoch=224,id=240,pets=deepcopy(s['world']['pets']))]
    return s,events

def run(out):
    s,ref=initial();a=argparse.Namespace(before_epoch=222,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,schema_additions={})
    for n in d.INPUTS:setattr(a,n,str(Path(out)/(n+'.json')));setattr(a,n+'_sha256','b'*64)
    return d.Run(a,{},ref,Path(out))

class DriverTests(unittest.TestCase):
    def setUp(self):
        self.patches=[patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')),
            patch.object(d.subprocess,'run',side_effect=AssertionError('Process forbidden')),
            patch.object(d.subprocess,'check_output',side_effect=AssertionError('Process forbidden'))]
        for p in self.patches:p.start();self.addCleanup(p.stop)

    def test_actual_fixed_input_chain(self):
        r,t,p=prior();ref,extra=d.prior_reference(r,t,p,d.sha(REPORT),d.sha(TERMINAL))
        self.assertEqual(ref['player']['hp'],10);self.assertEqual(len(ref['pets']),6)
        for change in ('proof','source','terminal','sha'):
            rr,tt,pp=deepcopy(r),deepcopy(t),deepcopy(p);rh=d.PRIOR_SHA
            if change=='proof':pp['no_unresolved_economic_result']=False
            if change=='source':rr['source_commit']='f'*40
            if change=='terminal':tt['epoch']=223
            if change=='sha':rh='a'*64
            with self.subTest(change=change),self.assertRaises(AssertionError):d.prior_reference(rr,tt,pp,rh,d.TERMINAL_SHA)

    def test_new66_hp_position_and_all_other_assets(self):
        s,ref=initial();s['world']['player']['hp']=s['world']['player']['stats'][10]=35;d.initial_assets(ref,s)
        for section,key in (('player','gold'),('player','free_points'),('quests','2')):
            bad=deepcopy(s);bad['world'][section][key]+=1
            with self.subTest(key=key),self.assertRaises(AssertionError):d.initial_assets(ref,bad)
        bad=deepcopy(s);bad['latest'][0]['position_valid']=False
        with self.assertRaises(AssertionError):d.initial_assets(ref,bad)

    def test_all_action_confirmations(self):
        s,_=initial()
        for path in d.ACTIONS:
            after,body,events=action(s,path);proof=d.confirmation(s,after,body,path,events)
            self.assertEqual(proof['receipt']['status'],'confirmed');s=after
        self.assertIn('0:0',s['world']['pets']);self.assertNotIn('1:0',s['world']['pets'])

    def test_each_missing_packet_receipt_sse_and_other_asset_rejected(self):
        s,_=initial()
        for path in d.ACTIONS:
            after,body,events=action(s,path)
            for defect in ('packet','receipt','sse','otherpet','gold','item'):
                bad=deepcopy(after);rows=deepcopy(events)
                if defect=='packet':bad['packet_counts'][{d.HEAL:'zone:receive:133',d.SCROLL:'zone:receive:164',d.SUMMON:'zone:receive:188'}[path]]=0
                if defect=='receipt':d.operation(bad,path)['status']='unconfirmed'
                if defect=='sse':rows=[]
                if defect=='otherpet':bad['world']['pets']['1:1']['resource']+=1
                if defect=='gold':bad['world']['player']['gold']+=1
                if defect=='item':bad['world']['inventory']['pocket']['0']['duration']-=1
                with self.subTest(path=path,defect=defect),self.assertRaises(AssertionError):d.confirmation(s,bad,body,path,rows)
            s=after

    def test_stale_events_cannot_confirm(self):
        s,_=initial();after,body,events=action(s,d.HEAL)
        for e in events:e['epoch']-=1
        with self.assertRaises(AssertionError):d.confirmation(s,after,body,d.HEAL,events)

    def test_slot_and_full_hp_request_restrictions(self):
        s,_=initial();body=d.expected_post(d.HEAL,s,223,{'request_id':str(uuid.uuid4())})
        self.assertEqual(body['source_slot'],12)
        s['world']['player']['hp']=s['world']['player']['stats'][10]=44
        with self.assertRaises(AssertionError):d.expected_post(d.HEAL,s,223,body)
        for item in (3705,):
            s,_=initial();s['world']['inventory']['pocket']['12']['item']=item
            with self.assertRaises(AssertionError):d.expected_post(d.HEAL,s,223,body)

    def test_budget_consumed_before_unknown_no_replay(self):
        budget=d.Budget()
        for path in (d.LOGIN,d.SELECT):budget.claim(path,{}, {})
        body={'request_id':str(uuid.uuid4())};budget.claim(d.SCROLL,body,body)
        with self.assertRaises(AssertionError):budget.claim(d.SCROLL,body,body)
        with self.assertRaises(AssertionError):budget.claim(d.SUMMON,{'request_id':str(uuid.uuid4())},{})
        budget.claim(d.LOGOUT,{},{});self.assertEqual(budget.counts[d.SCROLL],1)
        with self.assertRaises(AssertionError):budget.claim(d.LOGOUT,{}, {})

    def test_strict_json_body_and_forbidden_endpoints(self):
        for path in ('/api/attack','/api/move','/api/pets/recall','/api/pets/revive/one'):
            with self.subTest(path=path),self.assertRaises(AssertionError):d.Budget().claim(path,{}, {})
        budget=d.Budget();budget.claim(d.LOGIN,{},{});budget.claim(d.SELECT,{}, {})
        with self.assertRaises(AssertionError):budget.claim(d.SCROLL,{'slot':False},{'slot':0})

    def test_active_recovery_exact_semantic120b_and_bc(self):
        before,_=prepared();after,events=recovered(before);d.owner(after,224,1);d.recovery_assets(before,after,events)
        seed=after['world']['pets']['0:0'];stats=deepcopy(seed['stats']);stats[1]+=2
        after['world']['pets']['0:0']=d.projected(d.packet(seed).updated_stats(stats,3),seed['generation'])
        events.append(dict(type='owner_pets',epoch=224,id=249,pets=deepcopy(after['world']['pets'])))
        d.recovery_assets(before,after,events)
        bad=deepcopy(after);bad['world']['pets']['0:0']['equipment_items'][0]=2
        with self.assertRaises(AssertionError):d.recovery_assets(before,bad,events)
        with self.assertRaises(AssertionError):d.recovery_assets(before,after,[])

    def test_active_recovery_every_immutable_raw_byte_rejects(self):
        before,_=prepared();after,events=recovered(before)
        for offset in (2,29,31,35,37,45,53,61,62,90,91,92,100,101,102,104,108,110,114,116):
            bad=deepcopy(after);raw=bytearray.fromhex(bad['world']['pets']['0:0']['record_hex']);raw[offset]^=1
            row=d.projected(d.PetView.from_packet(b'\x67'+raw),1);bad['world']['pets']['0:0']=row
            rows=[dict(type='owner_pets',epoch=224,id=240,pets=deepcopy(bad['world']['pets']))]
            with self.subTest(offset=offset),self.assertRaises(AssertionError):d.recovery_assets(before,bad,rows)

    def test_complete_current_packet_alias_checks(self):
        s,_=initial();row=s['world']['pets']['1:0']
        for field in ('resource','hp','generation'):
            bad=deepcopy(row);bad[field]=0
            with self.subTest(field=field),self.assertRaises(AssertionError):d.packet(bad)
        bad=deepcopy(row);bad['origin']['raw_hash']='f'*64
        with self.assertRaises(AssertionError):d.packet(bad)

    def test_guard_blocks_unarmed_then_single_current_body(self):
        with tempfile.TemporaryDirectory() as out:
            run_=run(out);s,_=initial();run_.state=lambda:deepcopy(s);run_.frozen=lambda:None;run_.collect=lambda:None
            route=Mock();route.request=Mock(method='POST',url=d.ORIGIN+d.SCROLL,post_data_json=d.expected_post(d.SCROLL,s,223,{'request_id':str(uuid.uuid4())}))
            run_.guard(route);route.abort.assert_called_once();route.continue_.assert_not_called()
        with tempfile.TemporaryDirectory() as out:
            rr=run(out);rr.state=lambda:deepcopy(s);rr.frozen=lambda:None;rr.collect=lambda:None;rr.before=s;rr.armed=d.SCROLL;rr.canceled={d.SCROLL}
            rr.budget.counts={d.LOGIN:1,d.SELECT:1};route.reset_mock();rr.guard(route)
            route.continue_.assert_called_once();self.assertEqual(rr.budget.counts[d.SCROLL],1);self.assertIsNone(rr.armed)
            rr.armed=d.SCROLL;rr.guard(route);route.abort.assert_called_once()

    def test_cleanup_preserves_latest_unknown_and_does_not_retry_business(self):
        with tempfile.TemporaryDirectory() as out:
            rr=run(out);s,_=initial();after,body,events=action(s,d.SCROLL)
            after['pet_revive_scroll_operation']['status']='unconfirmed';after['ready']=False
            rr.owned=True;rr.budget.counts={d.LOGIN:1,d.SELECT:1,d.SCROLL:1};rr.budget.poisoned=True;rr.state=lambda:deepcopy(after);rr.sync_events=lambda _:None
            final=deepcopy(prior()[1]);final.update(epoch=224,retry=0);final['transport']['last_close']['epoch']=223
            rr.wait=lambda predicate,**kw:final
            def click(selector,path,s):self.assertEqual(path,d.LOGOUT);rr.budget.claim(path,{}, {})
            rr.click=click;rr.cleanup();self.assertTrue(rr.report['ended_offline'])
            self.assertEqual(rr.report['steps'][0]['state']['pet_revive_scroll_operation']['status'],'unconfirmed')
            self.assertEqual(rr.budget.counts[d.SCROLL],1);self.assertFalse(rr.report['preparation_confirmed'])

    def test_cleanup_replacement_owner_never_closed(self):
        for field,value in (('epoch',225),('retry',2),('map','057'),('name','another')):
            with tempfile.TemporaryDirectory() as out:
                rr=run(out);s,_=initial();rr.owned=True
                if field in ('epoch','retry'):s[field]=value
                elif field=='map':s['world']['map']=value
                else:s['world']['player']['name']=value
                rr.state=lambda:s;rr.click=Mock()
                with self.subTest(field=field),self.assertRaises(AssertionError):rr.cleanup()
                rr.click.assert_not_called()

    def test_logout_response_lost_never_resent(self):
        with tempfile.TemporaryDirectory() as out:
            rr=run(out);rr.owned=True;rr.budget.counts={d.LOGIN:1,d.SELECT:1,d.LOGOUT:1}
            rr.report['close_identity']=dict(attempt=223,public=223,zones=1,retry=0)
            final=deepcopy(prior()[1]);final['epoch']=224;final['transport']['last_close']['epoch']=223
            rr.state=lambda:final;rr.click=Mock();rr.cleanup();rr.click.assert_not_called();self.assertTrue(rr.report['ended_offline'])

    def test_normal_dom_sequence_cancel_consumption_recovery_close(self):
        for full in (False,True):
            with self.subTest(full=full),tempfile.TemporaryDirectory() as out:
                rr=run(out);entry,ref=initial()
                if full:entry['world']['player']['hp']=entry['world']['player']['stats'][10]=44
                off=deepcopy(prior()[1]);off['transport']['last_close']=None
                Path(rr.args.offline_state).write_text(json.dumps(off))
                current=[off];log=[];rr.state=lambda:deepcopy(current[0]);rr.frozen=lambda:None
                rr.collect=lambda:None;rr.sync_events=lambda state:None;rr.shot=lambda name:None
                rr.report['loaded_static_sha256']={k:'a' for k in ('index.html','gameplay-ui.js','pet-revive-scroll-ui.js','pet-ui.js','live-connection.js')}
                class Locator:
                    def __init__(self,selector):self.selector=selector
                    def is_hidden(self):return False
                    def is_enabled(self):return True
                    def click(self):log.append(('click',self.selector))
                    def check(self):log.append(('check',self.selector))
                    def select_option(self,value):log.append(('select',self.selector,value))
                def dispatch(path,body):
                    route=Mock();route.request=Mock(method='POST',url=d.ORIGIN+path,post_data_json=body)
                    rr.guard(route);route.continue_.assert_called_once();route.abort.assert_not_called()
                    if path==d.LOGIN:
                        current[0]=dict(deepcopy(off),phase='selecting',epoch=223,connected=True,
                            character_selection=dict(epoch=223,selection_id=1,characters=[dict(slot=2,name='1707120702',type=0)]))
                    elif path==d.SELECT:current[0]=deepcopy(entry)
                    elif path in d.ACTIONS:
                        after,_,rows=action(current[0],path)
                        # Keep normal UI-generated request id in both state and SSE.
                        oldid=d.operation(after,path)['request_id']
                        d.operation(after,path)['request_id']=body['request_id']
                        if path==d.SCROLL:after['pet_revive_scroll_operations'][0]['request_id']=body['request_id']
                        for e in rows:
                            if e.get('operation',{}).get('request_id')==oldid:e['operation']['request_id']=body['request_id']
                        rr.report['events']+=rows;current[0]=after
                    elif path==d.RESYNC:
                        current[0],rows=recovered(current[0]);rr.report['events']+=rows
                    else:
                        current[0]=deepcopy(off);current[0].update(epoch=225,retry=1)
                        current[0]['transport']['last_close']=dict(epoch=224,complete=True,roles=['login','manager','zone'])
                def click(selector,path,s=None):
                    log.append(('submit',selector,path));rr.before=deepcopy(s or current[0]);rr.armed=path
                    body=d.expected_post(path,current[0],rr.epoch,{'request_id':str(uuid.uuid4())})
                    dispatch(path,body)
                rr.click=click
                def evaluate(code,arg=None):
                    if "new EventSource('/api/events')" in code:return None
                    self.assertIn('/api/resync',code);dispatch(d.RESYNC,dict(epoch=arg));return dict(resyncing=True,epoch=arg)
                rr.page=Mock();rr.page.locator=Locator;rr.page.evaluate=evaluate
                rr.wait_auth=lambda **kw:(deepcopy(current[0]),dict(accepted=True,extra_used=False))
                rr.normal()
                self.assertEqual(rr.report['status'],'passed');self.assertTrue(rr.report['preparation_confirmed'])
                self.assertEqual([x['path'] for x in rr.report['requests']],
                    [d.LOGIN,d.SELECT]+([] if full else [d.HEAL])+[d.SCROLL,d.SUMMON,d.RESYNC,d.LOGOUT])
                self.assertEqual(len(rr.report['cancellations']),2 if full else 3)
                self.assertEqual(len([x for x in rr.report['steps'] if x['step']=='before_normal_close']),1)
                self.assertEqual(rr.report['offline_state']['epoch'],225)
                if full:self.assertEqual(rr.report['heal_skipped'],'fresh_authoritative_full_hp')

    def test_help_is_inert(self):
        with patch.object(d,'preflight',side_effect=AssertionError('No preflight on help')):
            with patch('sys.stdout'),self.assertRaises(SystemExit) as ex:d.main(['--help'])
            self.assertEqual(ex.exception.code,0)
        with self.assertRaises(AssertionError):d.main([])

    def test_source_hashes_include_new_files_and_auth_dependency(self):
        hashes=d.hashes()
        self.assertIn('tests/browser/test_pet_combat_preparation_live.py',hashes)
        self.assertIn('tests/browser/test_natural_leaf_live.py',hashes)
        self.assertIn('tests/unit/test_pet_combat_preparation_live_driver.py',hashes)

if __name__=='__main__':unittest.main()
