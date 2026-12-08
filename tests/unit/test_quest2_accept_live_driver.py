"""T605 offline driver guards. Synthetic fixtures except explicitly pinned baseline.
No Chrome, network, gateway, account, registry, config, SQL or old driver execution.
"""
import argparse
from copy import deepcopy
import importlib.util
import itertools
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t605',ROOT/'tests/browser/test_quest2_accept_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
from quest_consumption import ConsumptionQuestIntent


def state(map_id='017',accepted=False):
    report=d.read(ROOT/d.REPORT)
    s=deepcopy(next(x['state'] for x in report['steps'] if x['step']=='before_normal_close'))
    s.update(epoch=196,retry=0)
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,
        'zone:receive:103':6,'zone:receive:104':1,'zone:receive:67':1}
    s['quest_action']=dict(candidate=None,operation=None)
    s['npc_session']=dict(pending=None,uncertain=False,dialog=None)
    if map_id=='003':
        original=next(x['state'] for x in report['steps'] if x['step']=='entry_192')
        s['world']['map_collision']=deepcopy(original['world']['map_collision'])
        s['world']['player']['cell']=[186,53];s['latest']=deepcopy(original['latest'])
        s['bridge_ms']=s['latest'][0]['received_ms']
    elif map_id=='017':
        s['world']['map_collision']['flags_b64']=d.base64.b64encode(bytes(65536)).decode()
        s['world']['map_collision']['metadata_b64']=d.base64.b64encode(bytes(131072)).decode()
        s['world']['player']['cell']=[117,87];s['latest'][0].update(cell=[117,87],target=[117,87])
        s['world']['entities']={'5:8':dict(kind=5,id=8,key='5:8',resource=251,cell=[125,87])}
    s['world']['map']=map_id;s['world']['map_collision'].update(epoch=196,map=map_id)
    if accepted:
        s['world']['inventory']=d.inventory_after(d.historical(),set(d.BEADS));s['world']['quests']=deepcopy(d.QUEST_AFTER)
    return s


def menu_state(choice=101):
    s=state(accepted=choice==32);n=d.npc(s)
    s['npc_session']['dialog']=dict(npc=n['id'],resource=251,revision=9,request_id=str(uuid.uuid4()),
        text='synthetic original-menu shape',text_encoding_valid=True,options=[dict(id=choice,text='好的',text_encoding_valid=True)])
    if choice in (101,32):
        s['quest_action']['candidate']=dict(epoch=196,npc_key=n['key'],expected_resource=251,revision=9,
            action='accept' if choice==101 else 'submit',expected=dict(quests=deepcopy(s['world']['quests']),
            gold=s['world']['player']['gold'],inventory=deepcopy(s['world']['inventory'])))
    return s


def terminal(choice=101,order=(13,14,15)):
    before=menu_state(choice);s=deepcopy(before);c=s['quest_action']['candidate'];n=d.npc(s)
    body=dict(deepcopy(c),request_id=str(uuid.uuid4()))
    i=ConsumptionQuestIntent(body['request_id'],body['action'],c['expected'],npc=n['id'],sequence=1)
    text=d._ACCEPT_TEXT if choice==101 else d._REFUSAL_TEXT
    seq=1
    if choice==101:
        for slot in order:
            del s['world']['inventory']['pocket'][str(slot)];seq+=1
            i.observe(bytes([0x85,slot,0]),sequence=seq,inventory=s['world']['inventory'])
        seq+=1;i.observe(b'\x42\x02\x00\x01',sequence=seq,inventory=s['world']['inventory'])
    packet=b'\xa7'+n['id'].to_bytes(2,'little')+b'\x01\x00\x00'+text.encode('gb18030')+b'\0'
    i.observe(packet,sequence=seq+1,inventory=s['world']['inventory'])
    s['quest_action']['operation']=dict(i.public(),epoch=196,npc_key=n['key'],revision=9,write_started=True)
    s['world']['quests']=deepcopy(d.QUEST_AFTER)
    return before,s,body


def events(before,after):
    rows=[dict(type='quest_action',state=deepcopy(after['quest_action']))]
    if after['quest_action']['operation']['action']=='accept':
        rows += [dict(type='inventory_delta',slot=slot,item=None,before=deepcopy(before['world']['inventory']['pocket'][str(slot)])) for slot in (15,13,14)]
        rows += [dict(type='quests_state',quests=deepcopy(d.QUEST_AFTER),complete=True)]
    return [dict(e,id=before['last_event_id']+i+1,epoch=after['epoch']) for i,e in enumerate(rows)]


def claim(b,path,**body):b.claim(path,body,body)

def progress(b):
    for path,body in ((d.LOGIN,{}),(d.SELECT,{}),(d.MOVE,{}),(d.OPEN,{}),(d.CHOICE,dict(choice=2)),
        (d.ACTION,dict(action='accept')),(d.CLOSE,{}),(d.OPEN,{}),(d.ACTION,dict(action='submit')),(d.CLOSE,{})):
        claim(b,path,**body)

def run(out):
    a=argparse.Namespace(before_epoch=195,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
        root_lease_sha256='b'*64,offline_state_sha256=d.PINS[d.OFFLINE])
    return d.Run(a,{},d.historical(),Path(out))

def offline(public,attempt,retry=0):
    s=d.read(ROOT/d.OFFLINE);s.update(epoch=public+1,retry=retry)
    s['transport']['last_close']=dict(epoch=attempt,complete=True,roles=['login','manager','zone'])
    return s


class DriverTests(unittest.TestCase):
    def test_pinned_task1_completed_full_baseline_and_offline195(self):
        w=d.historical();self.assertEqual(w['player']['cell'],[173,85]);self.assertEqual(w['quests'],{'1':2})
        self.assertEqual(len(w['inventory']['pocket']),16);self.assertEqual(len(w['pets']),6)
        d.offline(d.read(ROOT/d.OFFLINE),195,attempt=194,zones=1,retry=1)
        with patch.object(d,'sha',return_value='0'*64):
            with self.assertRaises(AssertionError):d.historical()

    def test_assets_allow_only_three_exact_clear_slots_then_require_all_absent(self):
        reference=d.historical()
        for size in range(4):
            for subset in itertools.combinations(d.BEADS,size):
                s=state();s['world']['inventory']=d.inventory_after(reference,subset)
                d.assets(reference,s,[d.QUEST_BEFORE],True)
                if subset:
                    with self.assertRaises(AssertionError):d.assets(reference,s,[d.QUEST_BEFORE])
                if size<3:
                    with self.assertRaises(AssertionError):d.assets(reference,s,[d.QUEST_BEFORE],'complete')
        s=state(accepted=True);d.assets(reference,s,[d.QUEST_AFTER],'complete')
        for change in (lambda w:w['player'].update(gold=285476),lambda w:w['player'].update(hp=43),
            lambda w:w['inventory']['pocket']['0'].update(duration=10799),lambda w:w['inventory']['pocket']['12'].update(option=1),
            lambda w:w['pets']['1:0'].update(resource=341),lambda w:w.update(skill_points=6)):
            bad=deepcopy(s);change(bad['world'])
            with self.assertRaises(AssertionError):d.assets(reference,bad,[d.QUEST_AFTER],'complete')

    def test_current_npc_identity_and_original_position(self):
        s=state();d.npc(s,near=True)
        for change in (lambda s:s['world'].update(map='003'),lambda s:s['world']['entities']['5:8'].update(cell=[124,87]),
            lambda s:s['world']['entities']['5:8'].update(key='5:9'),lambda s:s['latest'][0].update(position_valid=False)):
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):d.npc(bad,near=True)

    def test_acceptance_receipt_all_orders_and_each_missing_proof_rejected(self):
        for order in itertools.permutations((13,14,15)):
            _,s,body=terminal(order=order);self.assertEqual(d.receipt(s,body)['status'],'confirmed')
        _,s,body=terminal()
        mutations=[lambda s:s['quest_action']['operation']['observed'].update(quest=None),
            lambda s:s['quest_action']['operation']['observed'].update(dialog=None),
            lambda s:s['quest_action']['operation'].update(request_id='foreign'),
            lambda s:s['world'].update(quests={'1':2,'2':2})]
        for index in range(3):mutations.append(lambda s,i=index:s['quest_action']['operation']['observed']['consumed'].pop(i))
        for change in mutations:
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):d.receipt(bad,body)

    def test_missing_leaf_requires_original_rejection_zero_consumption(self):
        _,s,body=terminal(32);self.assertEqual(d.receipt(s,body)['status'],'rejected')
        for change in (lambda s:s['quest_action']['operation']['observed'].update(quest={'quest':2,'state':2}),
            lambda s:s['quest_action']['operation']['observed']['consumed'].append({}),
            lambda s:s['quest_action']['operation'].update(status='confirmed'),
            lambda s:s['world']['inventory']['pocket']['0'].update(item=357)):
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):d.receipt(bad,body)

    def test_actual_event_drain_requires_each85_and42_and_no_others_for_refusal(self):
        before,after,_=terminal();rows=events(before,after);op=after['quest_action']['operation']
        d.action_events(before,after,op,rows)
        for index in range(len(rows)):
            with self.assertRaises(AssertionError):d.action_events(before,after,op,rows[:index]+rows[index+1:])
        bad=deepcopy(rows);bad[1]['before']['count']=2
        with self.assertRaises(AssertionError):d.action_events(before,after,op,bad)
        before,after,_=terminal(32);rows=events(before,after);op=after['quest_action']['operation']
        d.action_events(before,after,op,rows)
        for kind in ('inventory_delta','quests_state'):
            with self.assertRaises(AssertionError):d.action_events(before,after,op,rows+[dict(type=kind,epoch=196,id=999999)])

    def test_entry_events_require_new66_full68_and43(self):
        s=state();p=s['world']['player'];rows=[dict(type='entry',map='017',cell=p['cell'],entity_id=p['entity_id']),
            dict(type='protocol',role='zone',direction='receive',opcode=102),
            dict(type='inventory',inventory=deepcopy(s['world']['inventory'])),dict(type='quests_state',quests=d.QUEST_BEFORE,complete=True)]
        rows=[dict(row,epoch=196) for row in rows];d.entry_events(s,rows)
        for index in range(4):
            with self.assertRaises(AssertionError):d.entry_events(s,rows[:index]+rows[index+1:])
        with self.assertRaises(AssertionError):d.entry_events(s,[dict(row,epoch=195) for row in rows])

    def test_exact_ordered_post_budget_and_no_third_open(self):
        b=d.Budget();progress(b);claim(b,d.RESYNC);claim(b,d.LOGOUT);self.assertEqual(b.counts[d.ACTION],2)
        for path,body in ((d.OPEN,{}),(d.ACTION,dict(action='submit')),(d.MOVE,{}),(d.CHOICE,dict(choice=33))):
            b=d.Budget();progress(b)
            with self.assertRaises(AssertionError):claim(b,path,**body)
            claim(b,d.LOGOUT)
            with self.assertRaises(AssertionError):claim(b,d.LOGOUT)
        b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT)
        for _ in range(160):claim(b,d.MOVE)
        with self.assertRaises(AssertionError):claim(b,d.MOVE)

    def test_wrong_action_order_and_uuid_replay_poison(self):
        b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT);rid=str(uuid.uuid4());claim(b,d.OPEN,request_id=rid)
        claim(b,d.CHOICE,choice=2)
        with self.assertRaises(AssertionError):claim(b,d.ACTION,action='accept',request_id=rid)
        claim(b,d.LOGOUT)
        b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT);claim(b,d.OPEN);claim(b,d.CHOICE,choice=2)
        with self.assertRaises(AssertionError):claim(b,d.ACTION,action='submit')

    def test_exact_candidate_and_original_choice2_only(self):
        for choice in (101,32):
            s=menu_state(choice);body=dict(request_id=str(uuid.uuid4()))
            self.assertEqual(d.expected_post(d.ACTION,s,196,body,choice=choice),dict(s['quest_action']['candidate'],**body))
            s['quest_action']['candidate']['expected']['gold']+=1
            with self.assertRaises(AssertionError):d.expected_post(d.ACTION,s,196,body,choice=choice)
        s=menu_state(2);body=dict(request_id=str(uuid.uuid4()))
        expected=d.expected_post(d.CHOICE,s,196,body,choice=2);self.assertEqual(expected['choice'],2)
        for choice in (101,32,33):
            with self.assertRaises(AssertionError):d.expected_post(d.CHOICE,s,196,body,choice=choice)
        s['world']['quests']={'1':2,'2':2}
        with self.assertRaises(AssertionError):d.expected_post(d.OPEN,s,196,body)

    def test_all_transport_writes_and85_counts_are_audited(self):
        s=state();s['packet_counts']['zone:send:None']=2;d.audit(s,moves=0,menus=0,updates=0,gates=0)
        for key in ('zone:send:None','zone:send:155','zone:receive:133','zone:receive:177','manager:send:9','login:send:99'):
            bad=deepcopy(s);bad['packet_counts'][key]=31 if key=='zone:send:None' else 1
            with self.assertRaises(AssertionError):d.audit(bad,moves=0,menus=0,updates=0,gates=0)

    def test_original003_and057_navigation_double_native_without_monster_walls(self):
        for map_id,goal in (('057',[180,84]),('003',[233,32])):
            s=state(map_id);p=d.navigation(s,goal,gate=101)
            self.assertLessEqual(len(p['path']),17);self.assertLessEqual(len(p['request_path_from_reported']),49)
            s['world']['entities']['4:99']=dict(kind=4,id=99,cell=p['target'])
            self.assertEqual(d.navigation(s,goal,gate=101),p)
        s=state();s['latest'][0].update(cell=[220,180],target=[220,180]);s['bridge_ms']=s['latest'][0]['received_ms']
        self.assertTrue(d.navigation(s,[125,87])['path'])  # Outside all historical birth/corridor boxes.

    def test_navigation_rejects_unrelated_or_forged_gate(self):
        s=state('003');s['latest'][0].update(cell=[220,40],target=[220,40]);s['bridge_ms']=s['latest'][0]['received_ms']
        s['world']['map_collision']['flags_b64']=d.base64.b64encode(bytes(65536)).decode()
        for attribute in (101,102,103,105):
            meta=bytearray(131072);i=2*(220*256+40);meta[i:i+2]=attribute.to_bytes(2,'little')
            s['world']['map_collision']['metadata_b64']=d.base64.b64encode(meta).decode()
            with self.assertRaises(subprocess.CalledProcessError):d.navigation(s,[233,32],gate=101)
        with self.assertRaises(AssertionError):d.navigation(state(),[125,87],gate=101)

    def test_actual75_cannot_be_replaced_by_simulated_position(self):
        s=state();p=d.navigation(s,[125,87]);after=deepcopy(s)
        after['latest'][0].update(target=p['target'],request_id=7,received_ms=s['latest'][0]['received_ms']+1)
        after['packet_counts']['zone:receive:117']=1;result=dict(request_id=7,epoch=196)
        d.movement(s,after,p['target'],result)
        for changes in ({'request_id':8},{'generation':99},{'position_valid':False}):
            bad=deepcopy(after);bad['latest'][0].update(changes)
            with self.assertRaises(AssertionError):d.movement(s,bad,p['target'],result)

    def test_b0_entries_have_no_guessed_spawn_and_b1_refuses(self):
        for source,target in (('057','003'),('003','017')):
            old=state(source);new=state(target);new['epoch']=197;new['world']['player']['cell']=[220,180]
            new['world']['map_collision'].update(epoch=197,entry_generation=old['world']['map_collision']['entry_generation']+1)
            new['transitions']=[dict(epoch=197,from_map=source,to_map=target)]
            for key in ('zone:receive:176','zone:receive:102','zone:receive:104','zone:receive:67'):
                new['packet_counts'][key]=old['packet_counts'].get(key,0)+1
            self.assertEqual(d.transition(old,new)['entry_cell'],[220,180])
            new['packet_counts']['zone:receive:177']=1
            with self.assertRaises(AssertionError):d.transition(old,new)

    def test_guard_blocks_current_asset_drift_and_unarmed_post(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.frozen=Mock();r.before=menu_state();r.state=Mock(return_value=deepcopy(r.before));r.armed=d.ACTION;r.choice=101
            r.budget.counts={d.LOGIN:1,d.SELECT:1,d.OPEN:1,d.CHOICE:1}
            body=d.expected_post(d.ACTION,r.before,196,dict(request_id=str(uuid.uuid4())),choice=101)
            r.state.return_value['world']['inventory']['pocket']['12']['count']=2
            route=Mock();route.request=Mock(url=d.ORIGIN+d.ACTION,method='POST',post_data_json=body)
            r.guard(route);route.abort.assert_called_once();self.assertTrue(r.budget.poisoned)
        for url,method in ((d.ORIGIN+'/api/attack','POST'),('http://example.test/','GET'),(d.ORIGIN+'/api/state?x=1','GET')):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);route=Mock();route.request=Mock(url=url,method=method,post_data_json={})
                r.guard(route);route.abort.assert_called_once()

    def test_atomic_sse_drain_overflow_and_dedup(self):
        script='global.window={t605Events:[{id:1}],t605Overflow:false};const drain='+d.DRAIN_EVENTS+";const a=drain();window.t605Events.push({id:2});const b=drain();if(a.rows[0].id!==1||b.rows[0].id!==2)throw Error('lost');"
        subprocess.run(['node','-e',script],check=True,capture_output=True,text=True)
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.page=Mock();r.page.evaluate.return_value=dict(rows=[dict(epoch=196,id=1)]*2,overflow=False)
            r.collect();self.assertEqual(len(r.report['events']),1)
            r.page.evaluate.return_value=dict(rows=[],overflow=True)
            with self.assertRaises(AssertionError):r.collect()

    def test_both_previews_cancel_zero_posts(self):
        for choice in (101,32):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);s=menu_state(choice);r.inspect=Mock(side_effect=lambda s:s);r.state=Mock(return_value=s)
                r.page=Mock();r.panel=Mock();r.shot=Mock();r.preview(choice,cancel=True)
                self.assertEqual(r.report['cancelled_choices'],[choice]);self.assertEqual(r.report['requests'],[])

    def test_both_actions_preserve_full_preimages_and_actual_events(self):
        for choice in (101,32):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);before,after,body=terminal(choice);r.report['requests']=[dict(path=d.ACTION,body=body)]
                r.report['events']=events(before,after);r.inspect=Mock(side_effect=lambda s:s);r.state=Mock(return_value=before)
                r.click=Mock();r.page=Mock();r.collect=Mock();r.wait=Mock(return_value=after);r.shot=Mock();r.panel=Mock()
                r.act(choice);action=body['action'];self.assertEqual(r.report[action],dict(before=before,after=after,body=body,receipt=after['quest_action']['operation']))
                self.assertEqual(r.click.call_count,2);self.assertEqual(r.consumption,'complete')
                self.assertFalse(r.report['protected_assets_verified'])

    def test_same_session_refresh_keeps_state_and_never_posts(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);_,s,_=terminal(32);r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s)
            r.collect=Mock();r.page=Mock();r.observe=Mock();r.view=Mock();r.panel=Mock();r.shot=Mock();r.refresh()
            self.assertTrue(r.report['same_session_refresh_zero_POST']);self.assertEqual(r.report['requests'],[])
            changed=deepcopy(s);changed['quest_action']['operation']['request_id']='other';r.state=Mock(side_effect=[s,changed])
            with self.assertRaises(AssertionError):r.refresh()

    def test_prior_session_never_repairs_a_receipt(self):
        _,s,_=terminal(32);op=deepcopy(s['quest_action']['operation']);s['quest_action']['operation']['prior_session']=True
        d.prior_receipt(op,s);s['quest_action']['operation']['status']='confirmed'
        with self.assertRaises(AssertionError):d.prior_receipt(op,s)
        op['status']='unconfirmed';op['observed']['dialog']=None;s['quest_action']['operation']=dict(deepcopy(op),prior_session=True)
        d.prior_receipt(op,s)

    def test_recovery_closes_attempt196_not_public198_and_no_open(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);_,s,_=terminal(32);s['epoch']=198;s['world']['map_collision']['epoch']=198;r.epoch=198
            r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s);new=deepcopy(s);new.update(epoch=199,retry=1)
            new['world']['map_collision'].update(epoch=199,entry_generation=s['world']['map_collision']['entry_generation']+1)
            new['quest_action']['operation']['prior_session']=True;new['transport']['last_close']=dict(epoch=196,complete=True,roles=['login','manager','zone'])
            r.collect=Mock();r.page=Mock();r.wait=Mock(return_value=new);r.entry=Mock();r.panel=Mock();r.shot=Mock()
            def response(*args):r.armed=None;return dict(resyncing=True,epoch=198)
            r.page.evaluate.side_effect=response;r.recover()
            self.assertEqual((r.attempt,r.epoch,r.retry),(199,199,1));self.assertEqual(r.report['recovery']['old_attempt'],196)
            r.page.evaluate.assert_called_once();self.assertEqual(r.report['requests'],[])

    def test_cleanup_after_two_b0_and_no_double_logout(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=198;r.budget.counts={d.LOGIN:1,d.LOGOUT:1}
            r.report['close_identity']=dict(attempt=196,public=198,zones=1,retry=0)
            r.state=Mock(return_value=offline(198,196));r.page=Mock();r.cleanup();r.page.evaluate.assert_not_called();self.assertFalse(r.owned)

    def test_owned_automatic_recovery_cleanup_preserves_root_action_required(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=198;r.budget.poisoned=True;r.budget.counts={d.LOGIN:1,d.ACTION:1}
            r.report['unresolved_result']=True;before=state();before['epoch']=198
            r.report['steps']=[dict(step='before_accept',state=before)]
            r.report['requests']=[dict(path=d.ACTION,attempt=196,body=dict(epoch=198,request_id='once'),dispatch_may_have_executed=True)]
            new=state(accepted=True);new.update(epoch=199,retry=1);new['transport']['last_close']=dict(epoch=196,complete=True,roles=['login','manager','zone'])
            self.assertEqual(r.automatic_submit_cleanup_context(new)['attempt'],199)
            for change in (lambda s:s['transport']['last_close'].update(epoch=198),lambda s:s['world']['player'].update(type=1),lambda s:s['world'].update(map='003')):
                bad=deepcopy(new);change(bad)
                with self.assertRaises(AssertionError):r.automatic_submit_cleanup_context(bad)
            r.state=Mock(return_value=new);r.page=Mock();r.page.evaluate.return_value=dict(rows=[],overflow=False)
            r.wait=Mock(return_value=offline(199,199,1));r.cleanup();self.assertFalse(r.owned);self.assertTrue(r.report['root_action_required'])

    def test_cleanup_foreign_retry_or_b1_withheld(self):
        for mutate in (lambda s:s.update(retry=2),lambda s:s['world']['player'].update(name='foreign'),
            lambda s:s['packet_counts'].update({'zone:receive:177':1})):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);r.owned=True;s=state();mutate(s);r.state=Mock(return_value=s);r.page=Mock()
                with self.assertRaises(AssertionError):r.cleanup()
                r.page.evaluate.assert_not_called()

    def test_unknown_wait_does_not_retry(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);_,s,_=terminal();s['quest_action']['operation']['status']='unconfirmed'
            r.state=Mock(return_value=s);r.allowed_quests=[d.QUEST_AFTER];r.consumption=True;r.page=Mock()
            with self.assertRaisesRegex(AssertionError,'Unknown quest outcome'):r.wait(lambda s:False)
            r.page.evaluate.assert_not_called()

    def test_preflight_exact_source_pid_lease_offline195(self):
        with tempfile.TemporaryDirectory() as out:
            current=d.head();source=d.hashes();lease=Path(out)/'lease.json'
            lease.write_text(json.dumps(dict(owner='root',status='active',character='1707120702',slot=2,
                source_commit=current,loaded_gateway_commit=current,gateway_pid=123,before_offline_epoch=195,
                offline_state_sha256=d.PINS[d.OFFLINE],account_ref='configured test account (not emitted)',purpose='T605 synthetic lease',expected_end='fixture')))
            a=argparse.Namespace(source_commit=current,loaded_gateway_commit=current,source_digest=d.digest(source),before_epoch=195,
                gateway_pid=123,exclusive_root_lease=True,offline_state=str(ROOT/d.OFFLINE),offline_state_sha256=d.PINS[d.OFFLINE],
                root_lease=str(lease),root_lease_sha256=d.sha(lease))
            d.preflight(a)
            for key,value in (('before_epoch',191),('gateway_pid',True),('exclusive_root_lease',False),('source_digest','0'*64)):
                bad=deepcopy(a);setattr(bad,key,value)
                with self.assertRaises(AssertionError):d.preflight(bad)


if __name__=='__main__':unittest.main()
