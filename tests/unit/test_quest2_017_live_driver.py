"""T609 offline tests for current017 binding, bounded UI economics and recovery.
Pinned historical data plus explicitly synthetic future states; no live IO.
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
spec=importlib.util.spec_from_file_location('t609',ROOT/'tests/browser/test_quest2_017_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
from quest_consumption import ConsumptionQuestIntent


def state(*,accepted=False,near=False):
    s=d.read(ROOT/d.BEFORE);s.update(epoch=200,retry=0)
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,
        'zone:receive:103':6,'zone:receive:104':1,'zone:receive:67':1}
    s['world']['map_collision'].update(epoch=200)
    s['npc_session']=dict(pending=None,uncertain=False,dialog=None)
    s['quest_action']=dict(candidate=None,operation=None)
    s['world']['entities']={'5:8':dict(kind=5,id=8,key='5:8',resource=251,cell=[125,87])}
    if near:
        s['world']['map_collision']['flags_b64']=d.base64.b64encode(bytes(65536)).decode()
        s['world']['map_collision']['metadata_b64']=d.base64.b64encode(bytes(131072)).decode()
        s['world']['player']['cell']=[117,87];s['latest'][0].update(cell=[117,87],target=[117,87])
    if accepted:
        s['world']['inventory']=d.inventory_after(d.historical(),set(d.BEADS));s['world']['quests']=deepcopy(d.QUEST_AFTER)
    s['bridge_ms']=s['latest'][0]['received_ms']
    return s


def change_record(s,offset,value):
    row=s['world']['pets']['1:0'];raw=bytearray.fromhex(row['record_hex']);raw[offset]=value
    p=d.PetView.from_packet(b'\x67'+raw).public()
    s['world']['pets']['1:0']=dict(p['view'],generation=row['generation'],origin=p['origin'],
        projection_revision=p['revision'],provenance=p['provenance'],stats_current=p['stats_current'],
        record_hex=raw.hex(),raw_hash=p['origin']['raw_hash'])


def menu_state(choice=101):
    s=state(accepted=choice==32,near=True);n=d.npc(s)
    s['npc_session']['dialog']=dict(npc=n['id'],resource=251,revision=9,request_id=str(uuid.uuid4()),
        text='synthetic original-menu shape',text_encoding_valid=True,options=[dict(id=choice,text='好的',text_encoding_valid=True)])
    s['quest_action']['candidate']=dict(epoch=200,npc_key=n['key'],expected_resource=251,revision=9,
        action='accept' if choice==101 else 'submit',expected=dict(quests=deepcopy(s['world']['quests']),
        gold=s['world']['player']['gold'],inventory=deepcopy(s['world']['inventory'])))
    return s


def terminal(choice=101):
    before=menu_state(choice);s=deepcopy(before);c=s['quest_action']['candidate'];n=d.npc(s)
    body=dict(deepcopy(c),request_id=str(uuid.uuid4()))
    i=ConsumptionQuestIntent(body['request_id'],body['action'],c['expected'],npc=n['id'],sequence=1)
    text=d._ACCEPT_TEXT if choice==101 else d._REFUSAL_TEXT;seq=1
    if choice==101:
        for slot in (15,13,14):
            del s['world']['inventory']['pocket'][str(slot)];seq+=1
            i.observe(bytes([0x85,slot,0]),sequence=seq,inventory=s['world']['inventory'])
        seq+=1;i.observe(b'\x42\x02\x00\x01',sequence=seq,inventory=s['world']['inventory'])
    i.observe(b'\xa7'+n['id'].to_bytes(2,'little')+b'\x01\x00\x00'+text.encode('gb18030')+b'\0',
        sequence=seq+1,inventory=s['world']['inventory'])
    s['quest_action']['operation']=dict(i.public(),epoch=200,npc_key=n['key'],revision=9,write_started=True)
    s['world']['quests']=deepcopy(d.QUEST_AFTER)
    return before,s,body


def action_events(before,s):
    rows=[dict(type='quest_action',state=deepcopy(s['quest_action']))]
    if s['quest_action']['operation']['action']=='accept':
        rows += [dict(type='inventory_delta',slot=slot,item=None,before=deepcopy(before['world']['inventory']['pocket'][str(slot)])) for slot in (15,13,14)]
        rows += [dict(type='quests_state',quests=deepcopy(d.QUEST_AFTER),complete=True)]
    return [dict(e,id=before['last_event_id']+i+1,epoch=s['epoch']) for i,e in enumerate(rows)]


def entry_events(s):
    p=s['world']['player'];rows=[dict(type='entry',map='017',cell=p['cell'],entity_id=p['entity_id']),
        dict(type='protocol',role='zone',direction='receive',opcode=102),
        dict(type='inventory',inventory=deepcopy(s['world']['inventory'])),
        dict(type='quests_state',quests=deepcopy(s['world']['quests']),complete=True)]
    return [dict(row,epoch=s['epoch']) for row in rows]


def run(out):
    a=argparse.Namespace(before_epoch=199,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
        root_lease_sha256='b'*64,offline_state_sha256=d.PINS[d.OFFLINE])
    return d.Run(a,{},d.historical(),Path(out))


def offline(public,attempt,retry=0):
    s=d.read(ROOT/d.OFFLINE);s.update(epoch=public+1,retry=retry,packet_counts={})
    s['transport']['last_close']=dict(epoch=attempt,complete=True,roles=['login','manager','zone'])
    return s


class DriverTests(unittest.TestCase):
    def test_pinned017_root_baseline_and_offline201(self):
        w=d.historical();self.assertEqual(w['player']['cell'],[37,136]);self.assertEqual(w['quests'],{'1':2})
        self.assertEqual((len(w['inventory']['pocket']),len(w['pets'])),(16,6))
        d.offline(d.read(ROOT/d.OFFLINE),201,attempt=200,zones=1,retry=0)
        with patch.object(d,'sha',return_value='0'*64),self.assertRaises(AssertionError):d.historical()

    def test_reentry_only_packet96_99_and_sameentry_strict(self):
        reference=d.historical();s=state()
        for offset in range(96,100):
            change_record(s,offset,0)
        s['world']['pets']['1:0']['generation']=2
        original=deepcopy(s);differences=d.cross_entry_pets(reference['pets'],s['world']['pets'])
        self.assertEqual(differences['1:0']['offsets'],[96,97,98,99]);self.assertEqual(s,original)
        d.assets(reference,s,[d.QUEST_BEFORE],cross_entry=True)
        with self.assertRaises(AssertionError):d.assets(reference,s,[d.QUEST_BEFORE])
        rebound=deepcopy(reference);rebound['pets']=deepcopy(s['world']['pets'])
        d.assets(rebound,s,[d.QUEST_BEFORE]);change_record(s,96,1)
        with self.assertRaises(AssertionError):d.assets(rebound,s,[d.QUEST_BEFORE])
        for offset in (95,100):
            bad=state();change_record(bad,offset,bytes.fromhex(bad['world']['pets']['1:0']['record_hex'])[offset]^1)
            with self.assertRaises(AssertionError):d.assets(reference,bad,[d.QUEST_BEFORE],cross_entry=True)

    def test_reentry_reparses_every_petview_field_and_retains_durations(self):
        for field,value in (('hp',1),('stats_current',False),('raw_hash','0'*64),('projection_revision',1),('generation',True)):
            s=state();s['world']['pets']['1:0'][field]=value
            with self.assertRaises(AssertionError):d.assets(d.historical(),s,[d.QUEST_BEFORE],cross_entry=True)
        for change in (lambda s:s['world']['inventory']['pocket']['0'].update(duration=10799),
            lambda s:s['world']['player'].update(gold=282475),lambda s:s['world']['pets'].pop('1:5')):
            s=state();change(s)
            with self.assertRaises(AssertionError):d.assets(d.historical(),s,[d.QUEST_BEFORE],cross_entry=True)

    def test_entry_rebind_requires_actual66_68_43_and_initial37136(self):
        for missing in (None,0,1,2,3,'position'):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);s=state();change_record(s,96,0);r.page=Mock();r.collect=Mock();r.view=Mock();r.shot=Mock()
                if missing=='position':s['world']['player']['cell']=s['latest'][0]['cell']=s['latest'][0]['target']=[38,136]
                rows=entry_events(s)
                if type(missing) is int:rows.pop(missing)
                r.report['events']=rows
                if missing is None:
                    r.entry(s,initial=True);self.assertFalse(r.entry_pending)
                    self.assertEqual(r.reference['pets'],s['world']['pets']);self.assertEqual(len(r.reference['inventory']['pocket']),16)
                    self.assertEqual(len(r.report['pet_packet_local_differences']),1)
                    change_record(s,96,1)
                    with self.assertRaises(AssertionError):r.inspect(s)
                else:
                    with self.assertRaises(AssertionError):r.entry(s,initial=True)
                    self.assertTrue(r.entry_pending)

    def test_current017_native_path_and_actual75_required(self):
        s=state();p=d.navigation(s,[125,87]);self.assertLessEqual(len(p['path']),17)
        self.assertEqual(p['reported_path'][0],[37,136]);d.audit(s,moves=0,menus=0,updates=0)
        after=deepcopy(s);after['latest'][0].update(target=p['target'],request_id=7,received_ms=s['latest'][0]['received_ms']+1)
        after['packet_counts']['zone:receive:117']=1;result=dict(request_id=7,epoch=200)
        d.movement(s,after,p['target'],result)
        after['latest'][0]['generation']+=1
        with self.assertRaises(AssertionError):d.movement(s,after,p['target'],result)
        for mutate in (lambda s:s['packet_counts'].update({'zone:receive:176':1}),
            lambda s:s['packet_counts'].update({'zone:receive:177':1}),lambda s:s['transport'].update(zone_port=20167)):
            bad=state();mutate(bad)
            with self.assertRaises(AssertionError):d.audit(bad,moves=0,menus=0,updates=0)
        bad=state();bad['world']['map_collision']['metadata_b64']=d.base64.b64encode(b'\x65\x00'*65536).decode()
        with self.assertRaises(subprocess.CalledProcessError):d.navigation(bad,[125,87])

    def test_80moves_two_economic_uuids_and_no_third_open(self):
        b=d.Budget();claim=lambda p,**body:b.claim(p,body,body)
        claim(d.LOGIN);claim(d.SELECT)
        for _ in range(80):claim(d.MOVE)
        with self.assertRaises(AssertionError):claim(d.MOVE)
        claim(d.LOGOUT)
        for forbidden,body in ((d.OPEN,{}),(d.ACTION,dict(action='submit'))):
            b=d.Budget();claim(d.LOGIN);claim(d.SELECT);claim(d.OPEN);claim(d.CHOICE,choice=2)
            rid=str(uuid.uuid4());claim(d.ACTION,action='accept',request_id=rid);claim(d.CLOSE);claim(d.OPEN)
            claim(d.ACTION,action='submit',request_id=str(uuid.uuid4()));claim(d.CLOSE)
            with self.assertRaises(AssertionError):claim(forbidden,**body)
        b=d.Budget();claim(d.LOGIN);claim(d.SELECT);claim(d.OPEN);claim(d.CHOICE,choice=2)
        claim(d.ACTION,action='accept',request_id=rid);claim(d.CLOSE);claim(d.OPEN)
        with self.assertRaises(AssertionError):claim(d.ACTION,action='submit',request_id=rid)

    def test_complete_receipts_exact_three85_and_refusal_zero42_85(self):
        for choice in (101,32):
            before,s,body=terminal(choice);op=d.receipt(s,body);rows=action_events(before,s)
            d.action_events(before,s,op,rows);d.assets(d.historical(),s,[d.QUEST_AFTER],'complete')
            self.assertEqual(len(s['world']['inventory']['pocket']),13)
            for change in (lambda s:s['quest_action']['operation']['observed'].update(dialog=None),
                lambda s:s['quest_action']['operation']['observed'].update(quest=None if choice==101 else {'quest':2,'state':2}),
                lambda s:s['quest_action']['operation'].update(request_id='foreign')):
                bad=deepcopy(s);change(bad)
                with self.assertRaises(AssertionError):d.receipt(bad,body)
            if choice==101:
                for index in (1,2,3):
                    with self.assertRaises(AssertionError):d.action_events(before,s,op,rows[:index]+rows[index+1:])
            else:
                for kind in ('quests_state','inventory_delta'):
                    with self.assertRaises(AssertionError):d.action_events(before,s,op,rows+[dict(type=kind,epoch=200,id=999999)])

    def test_previews_refresh_and_full_report_receipts_keep_zero_extra_posts(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.page=Mock();r.panel=Mock();r.shot=Mock();r.inspect=Mock(side_effect=lambda s:s)
            for choice in (101,32):
                before,s,body=terminal(choice);r.state=Mock(return_value=before);r.preview(choice,cancel=True)
                r.report['requests']=[dict(path=d.ACTION,body=body)];r.report['events']=action_events(before,s)
                r.click=Mock();r.collect=Mock();r.wait=Mock(return_value=s);r.act(choice)
                self.assertEqual(r.report[body['action']],dict(before=before,after=s,body=body,receipt=s['quest_action']['operation']))
            self.assertEqual(r.report['cancelled_choices'],[101,32]);r.state=Mock(return_value=s)
            r.observe=Mock();r.view=Mock();posts=deepcopy(r.report['requests']);r.refresh()
            self.assertEqual(r.report['requests'],posts);self.assertTrue(r.report['same_session_refresh_zero_POST'])

    def test_owned_recovery200_to201_preserves_old_receipt_and_no_open(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);_,s,_=terminal(32);r.allowed_quests=[d.QUEST_AFTER];r.consumption='complete'
            r.entry_pending=False;r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s)
            new=deepcopy(s);new.update(epoch=201,retry=1);new['world']['map_collision'].update(epoch=201,entry_generation=s['world']['map_collision']['entry_generation']+1)
            new['quest_action']['operation']['prior_session']=True;new['transport']['last_close']=dict(epoch=200,complete=True,roles=['login','manager','zone'])
            change_record(new,96,0);d.assets(r.reference,new,[d.QUEST_AFTER],'complete',cross_entry=True)
            r.collect=Mock();r.page=Mock();r.wait=Mock(return_value=new);r.entry=Mock();r.panel=Mock();r.shot=Mock()
            def response(*args):r.armed=None;return dict(resyncing=True,epoch=200)
            r.page.evaluate.side_effect=response;r.recover()
            self.assertEqual((r.attempt,r.epoch,r.retry),(201,201,1));self.assertEqual(r.report['recovery']['old_attempt'],200)
            r.page.evaluate.assert_called_once();self.assertEqual(r.report['requests'],[])
            old=s['quest_action']['operation'];d.prior_receipt(old,new);new['quest_action']['operation']['status']='confirmed'
            with self.assertRaises(AssertionError):d.prior_receipt(old,new)

    def test_recovery_wait_keeps_old_entry_strict_and_new_entry_narrow(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();r.page=Mock();r.recover_pending=True;r.entry_pending=True
            r.state=Mock(return_value=s);self.assertEqual(r.wait(lambda s:True),s)
            change_record(s,96,0)
            with self.assertRaises(AssertionError):r.wait(lambda s:True)
            s.update(epoch=201,retry=1);self.assertEqual(r.wait(lambda s:True),s)
            change_record(s,95,0)
            with self.assertRaises(AssertionError):r.wait(lambda s:True)

    def test_owned_cleanup_unknown_economics_and_foreign_context(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.budget.poisoned=True;r.budget.counts={d.LOGIN:1,d.ACTION:1}
            r.report['unresolved_result']=True;r.report['steps']=[dict(step='before_accept',state=state())]
            r.report['requests']=[dict(path=d.ACTION,attempt=200,body=dict(epoch=200,request_id='once'),dispatch_may_have_executed=True)]
            new=state(accepted=True);new.update(epoch=201,retry=1);new['transport']['last_close']=dict(epoch=200,complete=True,roles=['login','manager','zone'])
            self.assertEqual(r.automatic_submit_cleanup_context(new)['attempt'],201)
            for change in (lambda s:s['transport']['last_close'].update(epoch=199),lambda s:s['world']['player'].update(type=1),lambda s:s['world'].update(map='003')):
                bad=deepcopy(new);change(bad)
                with self.assertRaises(AssertionError):r.automatic_submit_cleanup_context(bad)
            r.state=Mock(return_value=new);r.page=Mock();r.page.evaluate.return_value=dict(rows=[],overflow=False)
            r.wait=Mock(return_value=offline(201,201,1));r.cleanup();self.assertFalse(r.owned);self.assertTrue(r.report['root_action_required'])
        for mutate in (lambda s:s.update(retry=2),lambda s:s['world']['player'].update(name='foreign'),
            lambda s:s['packet_counts'].update({'zone:receive:177':1}),lambda s:s['world']['player'].update(type=1)):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);r.owned=True;s=state();mutate(s);r.state=Mock(return_value=s);r.page=Mock()
                with self.assertRaises(AssertionError):r.cleanup()
                r.page.evaluate.assert_not_called()
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=r.attempt=201;r.retry=1;r.budget.counts={d.LOGIN:1,d.LOGOUT:1}
            r.report['close_identity']=dict(attempt=201,public=201,zones=1,retry=1)
            r.state=Mock(return_value=offline(201,201,1));r.page=Mock();r.cleanup();r.page.evaluate.assert_not_called()

    def test_dispatch_sameentry_drift_blocks_and_unknown_outcome_never_retries(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.frozen=Mock();r.before=menu_state();r.state=Mock(return_value=deepcopy(r.before));r.armed=d.ACTION;r.choice=101
            r.budget.counts={d.LOGIN:1,d.SELECT:1,d.OPEN:1,d.CHOICE:1}
            body=d.expected_post(d.ACTION,r.before,200,dict(request_id=str(uuid.uuid4())),choice=101)
            change_record(r.state.return_value,96,0)
            route=Mock();route.request=Mock(url=d.ORIGIN+d.ACTION,method='POST',post_data_json=body)
            r.guard(route);route.abort.assert_called_once();self.assertTrue(r.budget.poisoned)
        with tempfile.TemporaryDirectory() as out:
            r=run(out);_,s,_=terminal();s['quest_action']['operation']['status']='unconfirmed'
            r.state=Mock(return_value=s);r.allowed_quests=[d.QUEST_AFTER];r.consumption=True;r.page=Mock()
            with self.assertRaisesRegex(AssertionError,'Unknown quest outcome'):r.wait(lambda s:False)
            r.page.evaluate.assert_not_called()

    def test_distant_npc_navigation_waits_for_actual_entity_before_dialog(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);far=state();far['world']['entities']={};near=state(near=True)
            r.state=Mock(side_effect=[far,near]);r.inspect=Mock(side_effect=lambda x:x);r.walk=Mock()
            r.approach_npc();r.walk.assert_called_once_with([125,87])
            r.state=Mock(return_value=far);r.budget.counts={d.MOVE:d.MAX_MOVES}
            with self.assertRaises(AssertionError):r.approach_npc()
            wrong=state(near=True);wrong['world']['entities']['5:8']['cell']=[126,87]
            r.budget.counts={};r.state=Mock(return_value=wrong)
            with self.assertRaises(AssertionError):r.approach_npc()

    def test_preflight_pinned201_source_and_lease(self):
        with tempfile.TemporaryDirectory() as out:
            current=d.head();source=d.hashes();lease=Path(out)/'lease.json'
            lease.write_text(json.dumps(dict(owner='root',status='active',character='1707120702',slot=2,
                source_commit=current,loaded_gateway_commit=current,gateway_pid=123,before_offline_epoch=201,
                offline_state_sha256=d.PINS[d.OFFLINE],account_ref='configured test account (not emitted)',purpose='T609 synthetic lease',expected_end='fixture')))
            a=argparse.Namespace(source_commit=current,loaded_gateway_commit=current,source_digest=d.digest(source),before_epoch=201,
                gateway_pid=123,exclusive_root_lease=True,offline_state=str(ROOT/d.OFFLINE),offline_state_sha256=d.PINS[d.OFFLINE],
                root_lease=str(lease),root_lease_sha256=d.sha(lease))
            d.preflight(a)
            for key,value in (('before_epoch',195),('gateway_pid',True),('exclusive_root_lease',False),('source_digest','0'*64)):
                bad=deepcopy(a);setattr(bad,key,value)
                with self.assertRaises(AssertionError):d.preflight(bad)


if __name__=='__main__':unittest.main()
