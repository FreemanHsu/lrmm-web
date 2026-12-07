"""T569 pure driver guards; no live browser/gateway/config/registry/capture IO."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t569',ROOT/'tests/browser/test_quest_action_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
from npc import npc_dialog
from quest_action import QuestActionIntent


def state():
    r=d.read(ROOT/d.REPORT);s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    s.update(epoch=166,retry=0);s['world']['map_collision']['epoch']=166
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,
        'zone:receive:103':6,'zone:receive:104':1,'zone:receive:67':1}
    s['quest_action']={'candidate':None,'operation':None}
    return s


def menu_state(choice=6):
    s=state();n=d.npc(s);s['world']['quests']={} if choice==6 else {'1':1}
    text='synthetic menu'
    s['npc_session']=dict(pending=None,uncertain=False,dialog=dict(npc=n['id'],resource=210,revision=9,
        request_id=str(uuid.uuid4()),text=text,text_encoding_valid=True,options=[dict(id=choice,text='synthetic option',text_encoding_valid=True)]))
    s['quest_action']['candidate']=dict(epoch=166,npc_key=n['key'],expected_resource=210,revision=9,
        action='accept' if choice==6 else 'submit',expected=dict(quests=s['world']['quests'],gold=s['world']['player']['gold'],inventory=deepcopy(s['world']['inventory'])))
    return s


def terminal(action):
    s=menu_state(6 if action=='accept' else 12);c=s['quest_action']['candidate'];n=d.npc(s)
    i=QuestActionIntent(str(uuid.uuid4()),action,c['expected'],npc=n['id'],sequence=1)
    text=d._ACCEPT_TEXT if action=='accept' else '你有没有物品 声音的起源,声音的传播,声音的消失'
    body=b'\xa7'+n['id'].to_bytes(2,'little')+b'\x01\x00\x00'+text.encode('gb18030')+b'\0'
    if action=='accept':i.observe(b'\x42\x01\x00\x01',sequence=2)
    i.observe(body,sequence=3)
    op=dict(i.public(),epoch=166,npc_key=n['key'],revision=9,write_started=True)
    s['quest_action']['operation']=op;s['world']['quests']={'1':1}
    return s


def claim(b,path,**body):b.claim(path,body,body)


def progress(b,through='submit'):
    claim(b,d.LOGIN);claim(b,d.SELECT);claim(b,d.MOVE);claim(b,d.OPEN)
    for choice in (2,3,4,5):claim(b,d.CHOICE,choice=choice)
    claim(b,d.ACTION,action='accept');claim(b,d.CLOSE)
    if through=='accept':return
    claim(b,d.OPEN);claim(b,d.ACTION,action='submit');claim(b,d.CLOSE)


def run(out):
    a=argparse.Namespace(before_epoch=165,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256=d.PINS[d.OFFLINE])
    return d.Run(a,{},d.historical(),Path(out))


class DriverTests(unittest.TestCase):
    def test_latest_history_and_fresh_offline_are_distinct(self):
        s=d.read(ROOT/d.OFFLINE);d.offline(s,165,attempt=163,zones=1,retry=1)
        with self.assertRaises(AssertionError):d.offline(s,165)
        s['retry']=0;s['transport']['last_close']=None;d.offline(s,165)
        self.assertEqual(d.historical()['player']['cell'],[177,87])

    def test_full_asset_protection_and_only_authorized_quest_transition(self):
        s=state();reference=d.historical();d.assets(reference,s,[{}])
        s['world']['player']['cell']=[174,88];s['world']['player']['entity_id']=99
        s['world']['quests']={'1':1};d.assets(reference,s,[{'1':1}])
        changes=[lambda w:w['player'].update(hp=21),lambda w:w['player']['stats'].__setitem__(11,14),
            lambda w:w['player'].update(gold=4101),lambda w:w['inventory']['pocket']['0'].update(duration=10799),
            lambda w:w['inventory']['pocket']['12'].update(count=2),lambda w:w['pets']['1:0'].update(record_hex='00'*120),
            lambda w:w['pets']['1:5']['origin'].update(raw_hash='0'*64),lambda w:w.update(quests={'1':2}),
            lambda w:w.update(quests={'1':1,'2':1}),lambda w:w.update(skills_snapshot_complete=False),
            lambda w:w.update(map='003'),lambda w:w['skills'][0].update(allocated_sp=5)]
        for change in changes:
            bad=deepcopy(s);change(bad['world'])
            with self.assertRaises(AssertionError):d.assets(reference,bad,[{'1':1}])
        with self.assertRaises(AssertionError):d.assets(reference,state(),[{'1':1}])

    def test_current_unique_npc_not_historical_index_and_menu_revision(self):
        s=menu_state();n=d.npc(s,near=True);self.assertEqual(n['id'],20);d.menu(s,6)
        n=deepcopy(n);del s['world']['entities']['5:20'];n.update(id=31,key='5:31');s['world']['entities'][n['key']]=n
        s['npc_session']['dialog']['npc']=31;self.assertEqual(d.menu(s,6)['npc'],31)
        duplicate=deepcopy(n);duplicate.update(id=30,key='5:30');s['world']['entities']['5:30']=duplicate
        with self.assertRaises(AssertionError):d.npc(s)
        for change in (lambda s:s['latest'][0].update(position_requires_resync=True),
            lambda s:s['npc_session']['dialog'].update(revision=0),
            lambda s:s['npc_session']['dialog']['options'].append(s['npc_session']['dialog']['options'][0]),
            lambda s:s['latest'][0].update(target=[140,87])):
            s=menu_state();change(s)
            with self.assertRaises(AssertionError):d.menu(s,6)

    def test_exact_dual_receipt_refusal_and_prior_session_no_repair(self):
        for action in ('accept','submit'):
            s=terminal(action);op=d.receipt(s,action)
            req={k:op[k] for k in ('epoch','request_id','npc_key','revision','action','expected')};d.receipt(s,action,req)
            for change in (lambda v:v['quest_action']['operation'].update(write_started=False),
                lambda v:v['quest_action']['operation'].update(prior_session=True),
                lambda v:v['quest_action']['operation']['observed'].update(dialog=None),
                lambda v:v['quest_action']['operation']['observed']['dialog'].update(text='similar but not original'),
                lambda v:v['quest_action']['operation'].update(request_id='another')):
                bad=deepcopy(s);change(bad)
                with self.assertRaises(AssertionError):d.receipt(bad,action,req)
            bad=deepcopy(s);bad['quest_action']['operation']['observed']['quest']=None if action=='accept' else {'quest':1,'state':2}
            with self.assertRaises(AssertionError):d.receipt(bad,action)
            after=deepcopy(s);after['epoch']=167;after['quest_action']['operation']['prior_session']=True;d.prior_receipt(op,after)
            after['quest_action']['operation']['status']='confirmed' if action=='submit' else 'unconfirmed'
            with self.assertRaises(AssertionError):d.prior_receipt(op,after)

    def test_single_ordered_budget_and_poisoned_cleanup_only(self):
        b=d.Budget();progress(b);claim(b,d.RESYNC);claim(b,d.LOGOUT)
        self.assertEqual(b.actions,['accept','submit'])
        for path,body in ((d.LOGIN,{}),(d.SELECT,{}),(d.ACTION,{'action':'accept'}),(d.MOVE,{}),(d.RESYNC,{})):
            b=d.Budget();progress(b);claim(b,d.RESYNC)
            with self.assertRaises(AssertionError):claim(b,path,**body)
            claim(b,d.LOGOUT)
            with self.assertRaises(AssertionError):claim(b,d.LOGOUT)
        b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT)
        for _ in range(12):claim(b,d.MOVE)
        with self.assertRaises(AssertionError):claim(b,d.MOVE)
        claim(b,d.LOGOUT)
        for wrong in (3,5,6,12):
            b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT);claim(b,d.OPEN)
            with self.assertRaises(AssertionError):claim(b,d.CHOICE,choice=wrong)
        b=d.Budget();progress(b,'accept')
        with self.assertRaises(AssertionError):claim(b,d.ACTION,action='accept')

    def test_post_binds_exact_current_candidate_and_forbids_wrong_channel(self):
        s=menu_state();body={'request_id':str(uuid.uuid4())};expected=d.expected_post(d.ACTION,s,166,body,choice=6)
        self.assertEqual(expected,dict(s['quest_action']['candidate'],**body))
        for mutation in (lambda s:s['quest_action']['candidate']['expected'].update(gold=1),
            lambda s:s['quest_action']['candidate'].update(revision=10),
            lambda s:s['world']['inventory']['pocket']['12'].update(count=2)):
            bad=deepcopy(s);mutation(bad)
            with self.assertRaises(AssertionError):d.expected_post(d.ACTION,bad,166,body,choice=6)
        with self.assertRaises(AssertionError):d.expected_post(d.CHOICE,s,166,body,choice=6)
        with self.assertRaises(AssertionError):d.expected_post(d.ACTION,s,165,body,choice=6)
        with self.assertRaises(AssertionError):d.expected_post(d.ACTION,s,166,{'request_id':'not-ui-uuid'},choice=6)

    def test_exact_wire_audit_rejects_extra_actions_or_new_gate(self):
        s=state();d.audit(s,moves=0,menus=0,updates=0)
        for key in ('zone:send:155','zone:send:166','zone:send:114','zone:receive:66','zone:receive:176','zone:receive:177','zone:receive:67'):
            bad=deepcopy(s);bad['packet_counts'][key]=bad['packet_counts'].get(key,0)+1
            with self.assertRaises(AssertionError):d.audit(bad,moves=0,menus=0,updates=0)

    def test_real_navigation_safe_segment_and_actual75_guard(self):
        s=state();p=d.navigation(s,[169,89]);flags=d.base64.b64decode(d.collision(s)['metadata_b64'])
        for path in (p['path'],p['request_path_from_reported']):
            for x,y in path:self.assertLess(int.from_bytes(flags[2*(x*256+y):2*(x*256+y)+2],'little'),100)
        after=deepcopy(s);after['latest'][0].update(target=p['target'],request_id=7,received_ms=s['latest'][0]['received_ms']+1)
        after['packet_counts']['zone:receive:117']=1;result=dict(request_id=7,epoch=166)
        d.movement(s,after,p['target'],result)
        after['latest'][0]['request_id']=6
        with self.assertRaises(AssertionError):d.movement(s,after,p['target'],result)

    def test_guard_blocks_unarmed_business_but_allows_owned_cleanup(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.frozen=Mock();r.before=state();r.armed=d.ACTION
            route=Mock();route.request=Mock(url=d.ORIGIN+'/api/attack',method='POST',post_data_json={})
            r.guard(route);route.abort.assert_called_once();self.assertTrue(r.budget.poisoned)
            r.budget.counts[d.LOGIN]=1;r.armed=d.LOGOUT
            route=Mock();route.request=Mock(url=d.ORIGIN+d.LOGOUT,method='POST',post_data_json={})
            r.guard(route);route.continue_.assert_called_once();self.assertEqual(r.budget.counts[d.LOGOUT],1)

    def test_cleanup_does_not_repeat_consumed_logout_or_close_other_owner(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.budget.counts={d.LOGIN:1,d.LOGOUT:1}
            r.report['close_identity']=dict(attempt=166,public=166,zones=1,retry=0)
            s=d.read(ROOT/d.OFFLINE);s.update(epoch=167,retry=0);s['transport']['last_close']['epoch']=166
            r.state=Mock(return_value=s);r.page=Mock();r.cleanup();r.page.evaluate.assert_not_called();self.assertFalse(r.owned)
            r.owned=True;s=state();s['world']['player']['name']='someone-else';r.state=Mock(return_value=s)
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()

    def test_preflight_is_offline_and_pins_current165(self):
        with tempfile.TemporaryDirectory() as out:
            current=d.head();source=d.hashes();lease=Path(out)/'lease.json'
            lease.write_text(json.dumps(dict(owner='root',status='active',character='1707120702',slot=2,
                source_commit=current,loaded_gateway_commit=current,gateway_pid=123,before_offline_epoch=165,
                offline_state_sha256=d.PINS[d.OFFLINE],account_ref='configured test account (not emitted)',purpose='T569 fixture only',expected_end='fixture')))
            a=argparse.Namespace(source_commit=current,loaded_gateway_commit=current,source_digest=d.digest(source),
                before_epoch=165,gateway_pid=123,exclusive_root_lease=True,offline_state=str(ROOT/d.OFFLINE),
                offline_state_sha256=d.PINS[d.OFFLINE],root_lease=str(lease),root_lease_sha256=d.sha(lease))
            with patch.object(d.Run,'execute',side_effect=AssertionError('Never execute')):d.preflight(a)
            a.before_epoch=164
            with self.assertRaises(AssertionError):d.preflight(a)


if __name__=='__main__':unittest.main()
