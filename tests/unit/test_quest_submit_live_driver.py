"""T592 offline driver guards. Fixtures are synthetic unless named historical.
Never starts Chrome, HTTP, a gateway, SQL, credentials or a live session.
"""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t592',ROOT/'tests/browser/test_quest_submit_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
from quest_action import QuestActionIntent


def state(city=False):
    r=d.read(ROOT/d.REPORT);s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    s.update(epoch=192,retry=0)
    if city:
        old=d.read(ROOT/'docs/evidence/t560-map003-live-02/report.json')
        w=next(x['state']['world'] for x in old['steps'] if x['step']=='before_normal_close')
        s['world']['map']='057';s['world']['map_collision']=deepcopy(w['map_collision']);s['world']['entities']=deepcopy(w['entities'])
        s['world']['player']['cell']=[169,89];s['latest'][0].update(cell=[169,89],target=[169,89])
    s['world']['map_collision']['epoch']=192
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,
        'zone:receive:103':6,'zone:receive:104':1,'zone:receive:67':1}
    s['quest_action']={'candidate':None,'operation':None}
    s['npc_session']=dict(pending=None,uncertain=False,dialog=None)
    return s


def menu_state():
    s=state(True);n=d.npc(s)
    s['npc_session']['dialog']=dict(npc=n['id'],resource=210,revision=9,
        request_id=str(uuid.uuid4()),text='synthetic current menu',text_encoding_valid=True,
        options=[dict(id=12,text='好的',text_encoding_valid=True)])
    s['quest_action']['candidate']=dict(epoch=192,npc_key=n['key'],expected_resource=210,revision=9,
        action='submit',expected=dict(quests={'1':1},gold=s['world']['player']['gold'],inventory=deepcopy(s['world']['inventory'])))
    return s


def terminal(refusal=False):
    s=menu_state();c=s['quest_action']['candidate'];n=d.npc(s);body=dict(c,request_id=str(uuid.uuid4()))
    i=QuestActionIntent(body['request_id'],'submit',c['expected'],npc=n['id'],sequence=1)
    text='你有没有物品 声音的起源' if refusal else d._SUBMIT_TEXT
    packet=b'\xa7'+n['id'].to_bytes(2,'little')+b'\x01\x00\x00'+text.encode('gb18030')+b'\0'
    if not refusal:i.observe(b'\x42\x01\x00\x02',sequence=2)
    i.observe(packet,sequence=3)
    s['quest_action']['operation']=dict(i.public(),epoch=192,npc_key=n['key'],revision=9,write_started=True)
    s['world']['quests']={'1':1 if refusal else 2}
    return s,body


def claim(b,path,**body):b.claim(path,body,body)


def progress(b):
    claim(b,d.LOGIN);claim(b,d.SELECT);claim(b,d.MOVE);claim(b,d.OPEN)
    claim(b,d.ACTION,action='submit');claim(b,d.CLOSE);claim(b,d.OPEN);claim(b,d.CLOSE)


def run(out):
    a=argparse.Namespace(before_epoch=191,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256=d.PINS[d.OFFLINE])
    return d.Run(a,{},d.historical(),Path(out))


def final_state(public,attempt,retry=0):
    s=d.read(ROOT/d.OFFLINE);s.update(epoch=public+1,retry=retry)
    s['transport']['last_close']=dict(epoch=attempt,complete=True,roles=['login','manager','zone'])
    return s


class DriverTests(unittest.TestCase):
    def test_pinned_three_beads_and_latest_actual_position(self):
        w=d.historical();self.assertEqual(w['player']['cell'],[186,53]);self.assertEqual(w['inventory']['pocket']['15']['item'],355)
        s=d.read(ROOT/d.OFFLINE);d.offline(s,191,attempt=190,zones=1,retry=1)
        with self.assertRaises(AssertionError):d.offline(s,191)
        s['retry']=0;s['transport']['last_close']=None;d.offline(s,191)
        with patch.object(d,'sha',return_value='0'*64):
            with self.assertRaises(AssertionError):d.historical()

    def test_full_assets_survive_gate_and_only_quest2_changes(self):
        reference=d.historical()
        for city in (False,True):
            s=state(city);d.assets(reference,s,[{'1':1}]);s['world']['quests']={'1':2};d.assets(reference,s,[{'1':2}])
            changes=[lambda w:w['player'].update(hp=43),lambda w:w['player'].update(gold=285476),
                lambda w:w['player']['stats'].__setitem__(11,14),lambda w:w['inventory']['pocket']['0'].update(duration=10799),
                lambda w:w['inventory']['pocket']['15'].update(count=0),lambda w:w['inventory']['pocket']['14'].update(option=1),
                lambda w:w['pets']['1:0'].update(record_hex='00'*120),lambda w:w['pets']['1:5']['origin'].update(raw_hash='0'*64),
                lambda w:w.update(quests={'1':2,'2':1}),lambda w:w.update(skills_snapshot_complete=False),
                lambda w:w.update(map='111'),lambda w:w['skills'][0].update(allocated_sp=5),lambda w:w.update(skill_points=6)]
            for change in changes:
                bad=deepcopy(s);change(bad['world'])
                with self.assertRaises(AssertionError):d.assets(reference,bad,[{'1':2}])

    def test_live_npc_identity_menu_revision_and_reported_range(self):
        s=menu_state();n=d.npc(s,near=True);d.menu(s,12)
        old=n['key'];n=deepcopy(n);del s['world']['entities'][old];n.update(id=31,key='5:31');s['world']['entities'][n['key']]=n
        s['npc_session']['dialog']['npc']=31;self.assertEqual(d.menu(s,12)['npc'],31)
        for change in (lambda s:s['latest'][0].update(position_requires_resync=True),
            lambda s:s['npc_session']['dialog'].update(revision=0),lambda s:s['npc_session']['dialog'].update(options=[]),
            lambda s:s['latest'][0].update(target=[140,87]),lambda s:d.npc(s).update(cell=[164,89])):
            s=menu_state();change(s)
            with self.assertRaises(AssertionError):d.menu(s,12)

    def test_confirmed_requires_matching_uuid_42_and_exact_a7(self):
        s,body=terminal();op=d.receipt(s,body)
        for change in (lambda v:v['quest_action']['operation'].update(write_started=False),
            lambda v:v['quest_action']['operation'].update(prior_session=True),
            lambda v:v['quest_action']['operation']['observed'].update(dialog=None),
            lambda v:v['quest_action']['operation']['observed'].update(quest=None),
            lambda v:v['quest_action']['operation']['observed']['dialog'].update(text='similar'),
            lambda v:v['quest_action']['operation'].update(request_id='another'),
            lambda v:v['world'].update(quests={'1':1})):
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):d.receipt(bad,body)
        after=deepcopy(s);after['epoch']=193;after['quest_action']['operation']['prior_session']=True;d.prior_receipt(op,after)
        after['quest_action']['operation']['status']='unconfirmed'
        with self.assertRaises(AssertionError):d.prior_receipt(op,after)

    def test_refusal_is_recorded_as_rejected_without_fake42(self):
        s,body=terminal(True);self.assertEqual(d.receipt(s,body)['status'],'rejected')
        s['quest_action']['operation']['observed']['quest']={'quest':1,'state':2}
        with self.assertRaises(AssertionError):d.receipt(s,body)

    def test_recovery_snapshot_cannot_repair_unknown_receipt(self):
        s,body=terminal();old=deepcopy(s['quest_action']['operation']);old['status']='unconfirmed';old['observed']['quest']=None
        s['quest_action']['operation']=dict(deepcopy(old),prior_session=True);d.prior_receipt(old,s)
        s['quest_action']['operation']['status']='confirmed'
        with self.assertRaises(AssertionError):d.prior_receipt(old,s)

    def test_single_ordered_budget_and_poisoned_cleanup_only(self):
        b=d.Budget();progress(b);claim(b,d.RESYNC);claim(b,d.LOGOUT)
        self.assertEqual(b.counts[d.ACTION],1)
        for path,body in ((d.LOGIN,{}),(d.SELECT,{}),(d.ACTION,{'action':'submit'}),(d.MOVE,{}),(d.RESYNC,{})):
            b=d.Budget();progress(b);claim(b,d.RESYNC)
            with self.assertRaises(AssertionError):claim(b,path,**body)
            claim(b,d.LOGOUT)
            with self.assertRaises(AssertionError):claim(b,d.LOGOUT)
        b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT)
        for _ in range(80):claim(b,d.MOVE)
        with self.assertRaises(AssertionError):claim(b,d.MOVE)
        claim(b,d.LOGOUT)
        for choice in (1,6,12,2):
            b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT);claim(b,d.OPEN)
            with self.assertRaises(AssertionError):claim(b,d.CHOICE,choice=choice)
        b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT);claim(b,d.OPEN)
        with self.assertRaises(AssertionError):claim(b,d.ACTION,action='accept')

    def test_uuid_reuse_is_poisoned_and_no_other_action_after_submit(self):
        b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT);rid=str(uuid.uuid4());claim(b,d.OPEN,request_id=rid)
        with self.assertRaises(AssertionError):claim(b,d.ACTION,action='submit',request_id=rid)
        claim(b,d.LOGOUT)
        b=d.Budget();progress(b)
        with self.assertRaises(AssertionError):claim(b,d.ACTION,action='submit',request_id=str(uuid.uuid4()))

    def test_post_exact_candidate_and_only_task_endpoint(self):
        s=menu_state();body={'request_id':str(uuid.uuid4())};expected=d.expected_post(d.ACTION,s,192,body,choice=12)
        self.assertEqual(expected,dict(s['quest_action']['candidate'],**body))
        for mutation in (lambda s:s['quest_action']['candidate']['expected'].update(gold=1),
            lambda s:s['quest_action']['candidate'].update(revision=10),
            lambda s:s['world']['inventory']['pocket']['15'].update(count=2)):
            bad=deepcopy(s);mutation(bad)
            with self.assertRaises(AssertionError):d.expected_post(d.ACTION,bad,192,body,choice=12)
        for path,epoch,choice,rid in ((d.CHOICE,192,12,body['request_id']),(d.ACTION,191,12,body['request_id']),
            (d.ACTION,192,6,body['request_id']),(d.ACTION,192,12,'bad')):
            with self.assertRaises(AssertionError):d.expected_post(path,s,epoch,{'request_id':rid},choice=choice)
        s['world']['quests']={'1':2}
        with self.assertRaises(AssertionError):d.expected_post(d.ACTION,s,192,body,choice=12)

    def test_wire_audit_detects_other_intents_extra_entries_or_updates(self):
        s=state();d.audit(s,moves=0,menus=0,updates=0,gates=0)
        for key in ('zone:send:155','zone:send:166','zone:send:114','zone:receive:66','zone:receive:176','zone:receive:177','zone:receive:67'):
            bad=deepcopy(s);bad['packet_counts'][key]=bad['packet_counts'].get(key,0)+1
            with self.assertRaises(AssertionError):d.audit(bad,moves=0,menus=0,updates=0,gates=0)

    def test_actual003_navigation_uses_both_native_paths_and_not_monster_walls(self):
        s=state();p=d.navigation(s,[20,183],gate=103)
        self.assertEqual(p['path'][0],[186,53]);self.assertLessEqual(len(p['path']),17)
        self.assertEqual(p['position_source'],'simulation_reference_only')
        s['world']['entities']['4:99']=dict(kind=4,id=99,key='4:99',cell=p['target'],status=0)
        self.assertEqual(d.navigation(s,[20,183],gate=103),p)
        after=deepcopy(s);after['latest'][0].update(target=p['target'],request_id=7,received_ms=s['latest'][0]['received_ms']+1)
        after['packet_counts']['zone:receive:117']=1;result=dict(request_id=7,epoch=192);d.movement(s,after,p['target'],result)
        for changes in ({'request_id':6},{'generation':99},{'position_valid':False}):
            bad=deepcopy(after);bad['latest'][0].update(changes)
            with self.assertRaises(AssertionError):d.movement(s,bad,p['target'],result)

    def test_navigation_rejects_other_gates_and_fake103_outside_original_box(self):
        s=state();meta=bytearray(131072);s['latest'][0].update(cell=[30,183],target=[30,183]);s['bridge_ms']=s['latest'][0]['received_ms']
        s['world']['map_collision']['flags_b64']=d.base64.b64encode(bytes(65536)).decode()
        for attr,cell in ((103,[30,183]),(101,[20,183])):
            meta=bytearray(131072);i=2*(cell[0]*256+cell[1]);meta[i:i+2]=attr.to_bytes(2,'little')
            s['world']['map_collision']['metadata_b64']=d.base64.b64encode(meta).decode()
            with self.assertRaises(subprocess.CalledProcessError):d.navigation(s,[20,183],gate=103)

    def test_reverse_b0_new_entry_and_43_all_required(self):
        old=state();new=state(True);new['epoch']=193;new['world']['player']['cell']=[175,85]
        new['world']['map_collision'].update(epoch=193,entry_generation=old['world']['map_collision']['entry_generation']+1)
        new['transitions']=[dict(epoch=193,from_map='003',to_map='057')]
        for key in ('zone:receive:176','zone:receive:102','zone:receive:104','zone:receive:67'):
            new['packet_counts'][key]=old['packet_counts'].get(key,0)+1
        d.transition(old,new)
        for change in (lambda s:s['world']['player'].update(cell=[180,84]),lambda s:s.update(epoch=194),
            lambda s:s['packet_counts'].update({'zone:receive:177':1}),lambda s:s['packet_counts'].update({'zone:receive:67':1}),
            lambda s:s['world']['map_collision'].update(entry_generation=old['world']['map_collision']['entry_generation'])):
            bad=deepcopy(new);change(bad)
            with self.assertRaises(AssertionError):d.transition(old,bad)

    def test_guard_blocks_unarmed_intents_and_checks_dispatch_current_state(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.frozen=Mock();r.before=menu_state();r.state=Mock(return_value=deepcopy(r.before));r.armed=d.ACTION;r.choice=12
            r.budget.counts={d.LOGIN:1,d.SELECT:1,d.OPEN:1};body=d.expected_post(d.ACTION,r.before,192,{'request_id':str(uuid.uuid4())},choice=12)
            r.state.return_value['world']['inventory']['pocket']['15']['count']=0
            route=Mock();route.request=Mock(url=d.ORIGIN+d.ACTION,method='POST',post_data_json=body)
            r.guard(route);route.abort.assert_called_once();self.assertTrue(r.budget.poisoned)
            r.armed=d.LOGOUT;route=Mock();route.request=Mock(url=d.ORIGIN+d.LOGOUT,method='POST',post_data_json={})
            r.guard(route);route.continue_.assert_called_once();self.assertEqual(r.budget.counts[d.LOGOUT],1)
        for url,method in ((d.ORIGIN+'/api/attack','POST'),('http://example.test/','GET'),(d.ORIGIN+'/api/state?x=1','GET')):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);route=Mock();route.request=Mock(url=url,method=method,post_data_json={})
                r.guard(route);route.abort.assert_called_once()

    def test_atomic_sse_drain_does_not_clear_a_later_event(self):
        script='global.window={t592Events:[{id:1}],t592Overflow:false};const drain='+d.DRAIN_EVENTS+''';
const first=drain();window.t592Events.push({id:2});const second=drain();
if(JSON.stringify([first.rows,second.rows])!=='[[{"id":1}],[{"id":2}]]')throw Error('lost event');'''
        subprocess.run(['node','-e',script],check=True,capture_output=True,text=True)
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.page=Mock();r.page.evaluate.return_value=dict(rows=[dict(epoch=192,id=1),dict(epoch=192,id=1)],overflow=False)
            r.collect();self.assertEqual(len(r.report['events']),1);r.page.evaluate.assert_called_once_with(d.DRAIN_EVENTS)
            r.page.evaluate.return_value=dict(rows=[],overflow=True)
            with self.assertRaises(AssertionError):r.collect()

    def test_cleanup_old_attempt_after_b0_and_no_double_logout(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=193;r.budget.counts={d.LOGIN:1,d.LOGOUT:1}
            r.report['close_identity']=dict(attempt=192,public=193,zones=1,retry=0)
            r.state=Mock(return_value=final_state(193,192));r.page=Mock();r.cleanup()
            r.page.evaluate.assert_not_called();self.assertFalse(r.owned)
            r.owned=True;s=state(True);s.update(epoch=193);s['world']['player']['name']='another';r.state=Mock(return_value=s)
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()

    def test_automatic_timeout_recovery_cleanup_requires_precise_owned_submit(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=193;r.budget.counts={d.LOGIN:1,d.SELECT:1,d.OPEN:1,d.ACTION:1};r.budget.poisoned=True
            before=state(True);before['epoch']=193;r.report['steps']=[dict(step='before_submit',state=before)]
            r.report['requests']=[dict(path=d.ACTION,attempt=192,body=dict(epoch=193,request_id='once'),dispatch_may_have_executed=True)]
            new=state(True);new.update(epoch=194,retry=1);new['transport']['last_close']=dict(epoch=192,complete=True,roles=['login','manager','zone'])
            result=r.automatic_submit_cleanup_context(new);self.assertEqual(result,dict(attempt=194,public=194,zones=1,retry=1))
            self.assertFalse(r.report['automatic_submit_cleanup']['business_retries_allowed'])
            for change in (lambda s:s['transport']['last_close'].update(epoch=193),lambda s:s['world']['player'].update(type=1),lambda s:s['world'].update(map='003')):
                bad=deepcopy(new);change(bad)
                with self.assertRaises(AssertionError):r.automatic_submit_cleanup_context(bad)
            r.state=Mock(return_value=new);r.page=Mock();r.page.evaluate.return_value=dict(rows=[],overflow=False)
            r.wait=Mock(return_value=final_state(194,194,1));r.cleanup();self.assertFalse(r.owned)
            self.assertEqual(r.report['close_identity']['attempt'],194)

    def test_explicit_recovery_cleanup_and_foreign_retry_refusal(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=193;r.recover_pending=True;r.budget.counts={d.LOGIN:1}
            before=state(True);before['epoch']=193;r.report['steps']=[dict(step='before_resync',state=before)]
            s=state(True);s.update(epoch=194,retry=1);s['transport']['last_close']=dict(epoch=192,complete=True,roles=['login','manager','zone'])
            r.state=Mock(return_value=s);r.page=Mock();r.page.evaluate.return_value=dict(rows=[],overflow=False);r.wait=Mock(return_value=final_state(194,194,1))
            r.cleanup();self.assertEqual(r.report['close_identity']['attempt'],194)
            r.owned=True;s['retry']=2;r.page.reset_mock()
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()

    def test_unknown_wait_never_retries_business(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s,body=terminal();s['quest_action']['operation']['status']='unconfirmed';r.state=Mock(return_value=s);r.page=Mock()
            r.allowed_quests=[{'1':2}]
            with self.assertRaisesRegex(AssertionError,'Unknown quest outcome'):r.wait(lambda s:False)
            r.page.evaluate.assert_not_called();self.assertEqual(r.report['requests'],[])

    def test_preview_cancel_uses_normal_ui_and_zero_post(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=menu_state();r.inspect=Mock(side_effect=lambda s:s);r.state=Mock(return_value=s)
            r.page=Mock();r.panel=Mock();r.shot=Mock();r.preview(12,cancel=True)
            self.assertTrue(r.report['cancel_zero_POST']);self.assertEqual(r.report['requests'],[])
            r.page.locator.assert_any_call('#npc-options button[data-choice="12"]');r.page.locator.assert_any_call('#quest-action-cancel')

    def test_completed_menu_cannot_offer_a_hidden_repeat(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s,body=terminal();s['npc_session']['dialog'].update(text=d.COMPLETED_TEXT,options=[]);s['quest_action']['candidate']=None
            r.page=Mock();r.page.locator.return_value.count.return_value=0;r.read_menu=Mock(return_value=s)
            r.shot=Mock();r.click=Mock();r.inspect=Mock();r.wait=Mock(return_value=s);r.completed_menu()
            self.assertTrue(r.report['completed_menu_no_repeat']);r.click.assert_called_once_with('#npc-close',d.CLOSE,s)
            s['npc_session']['dialog']['options']=[dict(id=12)]
            with self.assertRaises(AssertionError):r.completed_menu()

    def test_successful_act_keeps_full_submission_and_unique_receipt(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);before=menu_state();after,body=terminal()
            # One exact menu/current candidate shared by the submitted and received fixtures.
            body['revision']=before['npc_session']['dialog']['revision']
            op=after['quest_action']['operation'];op['expected']=deepcopy(before['quest_action']['candidate']['expected'])
            body['expected']=deepcopy(op['expected']);r.report['requests']=[dict(path=d.ACTION,body=body)]
            r.report['events']=[dict(type='quest_action',epoch=192,id=before['last_event_id']+1,state=deepcopy(after['quest_action'])),
                dict(type='quests_state',epoch=192,id=before['last_event_id']+2,quests={'1':2},complete=True)]
            r.inspect=Mock(side_effect=lambda x:x);r.state=Mock(return_value=before);r.click=Mock()
            r.page=Mock();r.collect=Mock();r.wait=Mock(return_value=after);r.shot=Mock();r.panel=Mock()
            r.act(12);self.assertEqual(r.report['submission'],dict(before=before,after=after,body=body,receipt=op))
            self.assertEqual(r.click.call_count,2);r.click.assert_any_call('#quest-action-confirm',d.ACTION,before)
            self.assertFalse(r.report['protected_assets_verified'])  # Entire normal run still required.

    def test_original_refusal_stops_after_one_action_without_close_or_resync(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);before=menu_state();after,body=terminal(True);op=after['quest_action']['operation']
            r.report['requests']=[dict(path=d.ACTION,body=body)]
            r.report['events']=[dict(type='quest_action',epoch=192,id=before['last_event_id']+1,state=deepcopy(after['quest_action']))]
            r.inspect=Mock(side_effect=lambda x:x);r.state=Mock(return_value=before);r.click=Mock();r.page=Mock()
            r.collect=Mock();r.wait=Mock(return_value=after);r.shot=Mock();r.panel=Mock()
            with self.assertRaisesRegex(AssertionError,'Original refusal observed'):r.act(12)
            self.assertEqual(r.report['submission']['receipt']['status'],'rejected')
            r.click.assert_called_once_with('#quest-action-confirm',d.ACTION,before)
            self.assertFalse(r.report['protected_assets_verified'])

    def test_same_session_refresh_keeps_receipt_and_zero_business_posts(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s,body=terminal();r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda x:x)
            r.collect=Mock();r.page=Mock();r.observe=Mock();r.view=Mock();r.panel=Mock();r.shot=Mock()
            r.refresh();self.assertTrue(r.report['same_session_refresh_zero_POST']);self.assertEqual(r.report['requests'],[])
            altered=deepcopy(s);altered['quest_action']['operation']['request_id']='replacement'
            r.state=Mock(side_effect=[s,altered])
            with self.assertRaises(AssertionError):r.refresh()

    def test_recovery_closes_old_attempt_and_preserves_prior_receipt_without_replay(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s,body=terminal();s['epoch']=193;s['world']['map_collision']['epoch']=193
            r.epoch=193;r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda x:x)
            new=deepcopy(s);new.update(epoch=194,retry=1);new['world']['map_collision'].update(epoch=194,
                entry_generation=s['world']['map_collision']['entry_generation']+1)
            new['quest_action']['operation']['prior_session']=True
            new['transport']['last_close']=dict(epoch=192,complete=True,roles=['login','manager','zone'])
            r.collect=Mock();r.page=Mock();r.wait=Mock(return_value=new);r.entry=Mock();r.panel=Mock();r.shot=Mock()
            def resync(*args):r.armed=None;return dict(resyncing=True,epoch=193)
            r.page.evaluate.side_effect=resync;r.recover()
            self.assertEqual((r.attempt,r.epoch,r.retry),(194,194,1));self.assertEqual(r.report['recovery']['old_attempt'],192)
            r.page.evaluate.assert_called_once();self.assertEqual(r.report['requests'],[])

    def test_preflight_offline_pins191_source_pid_lease_and_all_fields(self):
        with tempfile.TemporaryDirectory() as out:
            current=d.head();source=d.hashes();lease=Path(out)/'lease.json'
            lease.write_text(json.dumps(dict(owner='root',status='active',character='1707120702',slot=2,
                source_commit=current,loaded_gateway_commit=current,gateway_pid=123,before_offline_epoch=191,
                offline_state_sha256=d.PINS[d.OFFLINE],account_ref='configured test account (not emitted)',purpose='T592 fixture only',expected_end='fixture')))
            a=argparse.Namespace(source_commit=current,loaded_gateway_commit=current,source_digest=d.digest(source),
                before_epoch=191,gateway_pid=123,exclusive_root_lease=True,offline_state=str(ROOT/d.OFFLINE),
                offline_state_sha256=d.PINS[d.OFFLINE],root_lease=str(lease),root_lease_sha256=d.sha(lease))
            with patch.object(d.Run,'execute',side_effect=AssertionError('Never execute')):d.preflight(a)
            for key,value in (('before_epoch',188),('gateway_pid',True),('exclusive_root_lease',False),('loaded_gateway_commit','0'*40),('source_digest','0'*64)):
                bad=deepcopy(a);setattr(bad,key,value)
                with self.assertRaises(AssertionError):d.preflight(bad)


if __name__=='__main__':unittest.main()
