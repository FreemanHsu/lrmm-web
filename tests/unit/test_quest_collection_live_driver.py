"""T578 pure tests. Synthetic states only; no browser, server, registry or capture access."""
import argparse
from copy import deepcopy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import uuid

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t578',ROOT/'tests/browser/test_quest_collection_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)


def state():
    r=d.read(ROOT/d.REPORT);s=deepcopy(next(v['state'] for v in r['steps'] if v['step']=='before_normal_close'))
    s.update(epoch=169,retry=0,last_event_id=100)
    s['world']['map_collision']['epoch']=169
    s['world']['inventory_operation']=None;s['world']['inventory_previous']=None
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    return s


def enemy(s):
    e=dict(key='4:8',kind=4,id=8,resource=252,entry_generation=7,level=10,hp=30,max_hp=30,
        cell=[146,150],target=[146,150],received_ms=s['bridge_ms'],status=0)
    s['world']['entities'][e['key']]=e;return e


def drop(s):
    value=dict(id=8,kind=0,item=354,count=2,cell=[169,89],generation=4)
    s['world']['drops']['8']=deepcopy(value);return value


def pickup_states():
    before=state();value=drop(before);after=deepcopy(before);after['last_event_id']=110
    row=dict(slot=17,item=354,count=2,option=7,option_level=3,duration=111,synergy=2,synergy_level=4)
    after['world']['inventory']['pocket']['17']=row
    body=dict(epoch=169,request_id=str(uuid.uuid4()),expected=value)
    op=dict(kind='pickup_item',request_id=body['request_id'],drop=value,status='confirmed',slot=17,
        item_observed=row,own_pickup_observed=True,recovery_required=False,reason=None)
    after['world']['inventory_operation']=op
    for k in ('zone:send:129','zone:receive:133','zone:receive:135'):after['packet_counts'][k]=before['packet_counts'].get(k,0)+1
    events=[dict(type='inventory_delta',id=101,epoch=169,slot=17,item=row),
        dict(type='pickup',id=102,epoch=169,actor='3:'+str(before['world']['player']['entity_id']),drop_id=8),
        dict(type='inventory_operation',id=103,epoch=169,operation=deepcopy(op))]
    return before,after,body,events


def claim(b,path,token=None,**body):b.claim(path,body,body,token=token)

def started():
    b=d.Budget();claim(b,d.LOGIN);claim(b,d.SELECT);return b


def run(out):
    a=argparse.Namespace(before_epoch=168,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256=d.PINS[d.OFFLINE])
    return d.Run(a,{},d.historical(),Path(out))


class DriverTests(unittest.TestCase):
    def test_pinned_latest_history_and_fresh_gateway_distinct(self):
        s=d.read(ROOT/d.OFFLINE);d.offline(s,168,attempt=167,zones=1,retry=1)
        with self.assertRaises(AssertionError):d.offline(s,168)
        s['retry']=0;s['transport']['last_close']=None;d.offline(s,168)
        self.assertEqual(d.historical()['player']['cell'],[169,89])

    def test_finite_budgets_three_targets_drops_one_recovery_unique_ids(self):
        b=started()
        for n in range(3):claim(b,d.ATTACK,token=(169,'4:'+str(n),n));claim(b,d.STOP)
        claim(b,d.RESYNC)
        for n in range(3):claim(b,d.PICKUP,token=(170,n,n),request_id=str(uuid.uuid4()))
        for _ in range(77):claim(b,d.MOVE)
        with self.assertRaises(AssertionError):claim(b,d.STOP)
        self.assertTrue(b.poisoned);claim(b,d.LOGOUT)
        for path,token in ((d.ATTACK,(169,'4:0',1)),(d.RESYNC,None),(d.PICKUP,(170,1,2))):
            b=started()
            if path==d.PICKUP:claim(b,d.RESYNC)
            claim(b,path,token=token,**({'request_id':str(uuid.uuid4())} if path==d.PICKUP else {}))
            with self.assertRaises(AssertionError):claim(b,path,token=token,**({'request_id':str(uuid.uuid4())} if path==d.PICKUP else {}))
        b=started();claim(b,d.RESYNC);uid=str(uuid.uuid4());claim(b,d.PICKUP,token=(170,1,1),request_id=uid)
        with self.assertRaises(AssertionError):claim(b,d.PICKUP,token=(170,2,2),request_id=uid)
        with self.assertRaises(AssertionError):claim(b,d.MOVE)
        claim(b,d.LOGOUT)

    def test_current_entity_entry_generation_survives_motion_not_rebirth(self):
        s=state();e=enemy(s);old=d.target(s,e['key'],[])
        e.update(hp=25,cell=[145,150],received_ms=s['bridge_ms']+10)
        d.target(s,e['key'],[],old)
        for key,value in (('entry_generation',8),('resource',149),('level',11),('max_hp',31),('entry_generation',True)):
            bad=deepcopy(s);bad['world']['entities'][e['key']][key]=value
            with self.assertRaises(AssertionError):d.target(bad,e['key'],[],old)
        bad=deepcopy(s);bad['world']['entities'].pop(e['key'])
        with self.assertRaises(AssertionError):d.target(bad,e['key'],[],old)

    def test_all_player_and_original_assets_protected_with_explicit_growth(self):
        s=state();ref=d.historical();d.assets(ref,s)
        changes=[lambda w:w['player'].update(gold=4101),lambda w:w['player'].update(free_points=25),
            lambda w:w['player'].update(hp=21),lambda w:w['player']['stats'].__setitem__(11,14),
            lambda w:w['inventory']['pocket']['0'].update(duration=10799),lambda w:w['inventory']['pocket']['12'].update(count=2),
            lambda w:w['pets']['1:0'].update(record_hex='00'*120),lambda w:w['pets']['1:5']['origin'].update(raw_hash='0'*64),
            lambda w:w['skills'][0].update(allocated_sp=5),lambda w:w.update(quests={'1':2}),lambda w:w.update(skill_points=2)]
        for change in changes:
            bad=deepcopy(s);change(bad['world'])
            with self.assertRaises(AssertionError):d.assets(ref,bad)
        s['world']['player']['hp']=20;s['world']['player']['stats'][10]=20
        s['world']['player']['experience']='12345678901234567890';s['world']['skill_points']=2
        events=[dict(type='vitals',id=99,epoch=169,actor_kind=3,index=10,value=20),
            dict(type='player_growth',id=99,epoch=169,actor_kind=3,experience='12345678901234567890'),
            dict(type='skills_state',id=99,epoch=169,skills=deepcopy(ref['skills']),skill_points=2,complete=True)]
        d.assets(ref,s,events)
        for wrong in (168,170):
            bad=deepcopy(events)
            for e in bad:e['epoch']=wrong
            with self.assertRaises(AssertionError):d.assets(ref,s,bad)
        self.assertTrue(d.healthy(s));s['world']['player']['hp']=11;self.assertFalse(d.healthy(s))

    def test_real_dual_receipt_conservation_unknown_new_attributes(self):
        before,after,body,events=pickup_states();op=d.receipt(before,after,body,events)
        self.assertEqual(op['slot'],17);self.assertEqual(op['item_observed']['duration'],111)
        for mutate in (lambda s:s['world']['inventory_operation'].update(recovery_required=True),
            lambda s:s['world']['inventory_operation'].update(status='unconfirmed'),
            lambda s:s['world']['inventory']['pocket']['0'].update(count=2),
            lambda s:s['world']['inventory']['pocket']['17'].update(count=3),
            lambda s:s['packet_counts'].update({'zone:send:129':2})):
            bad=deepcopy(after);mutate(bad)
            with self.assertRaises(AssertionError):d.receipt(before,bad,body,events)
        for n in range(3):
            with self.assertRaises(AssertionError):d.receipt(before,after,body,events[:n]+events[n+1:])
        bad=deepcopy(events);bad[1]['actor']='3:999'
        with self.assertRaises(AssertionError):d.receipt(before,after,body,bad)
        bad=deepcopy(events)
        for e in bad:e['epoch']=168
        with self.assertRaises(AssertionError):d.receipt(before,after,body,bad)

    def test_old_stack_all_attributes_and_no_new68_ack(self):
        before,after,body,events=pickup_states();old=deepcopy(after['world']['inventory']['pocket']['17']);old['count']=4
        before['world']['inventory']['pocket']['17']=old;after['world']['inventory']['pocket']['17']['count']=6
        after['world']['inventory_operation']['item_observed']['count']=6
        for e in events:
            if e['type']=='inventory_operation':e['operation']=deepcopy(after['world']['inventory_operation'])
        d.receipt(before,after,body,events)
        bad=deepcopy(after);bad['world']['inventory']['pocket']['17']['duration']=222
        with self.assertRaises(AssertionError):d.receipt(before,bad,body,events)
        old=dict(kind='pickup_item',request_id=body['request_id'],status='unconfirmed',recovery_required=True)
        after['world']['inventory_previous']=dict(original_epoch=169,prior_session=True,operation=deepcopy(old))
        d.prior_receipt(old,after,169);after['world']['inventory_previous']['operation']['status']='confirmed'
        with self.assertRaises(AssertionError):d.prior_receipt(old,after,169)

    def test_exact_request_only_current_drop_health_and_target(self):
        s=state();v=drop(s);body=dict(epoch=169,request_id=str(uuid.uuid4()),expected=v)
        # Latest historical motion is fresh66 at169,89 and therefore truly near.
        self.assertEqual(d.expected_post(d.PICKUP,s,169,body,drop=v),body)
        bad=deepcopy(v);bad['generation']=3
        with self.assertRaises(AssertionError):d.expected_post(d.PICKUP,s,169,body,drop=bad)
        s['latest'][0]['position_requires_resync']=True
        with self.assertRaises(AssertionError):d.expected_post(d.PICKUP,s,169,body,drop=v)
        e=enemy(s);t=d.target(s,e['key'],[]);self.assertEqual(d.expected_post(d.ATTACK,s,169,{},enemy=t)['actor'],3)
        e['hp']=29
        with self.assertRaises(AssertionError):d.expected_post(d.ATTACK,s,169,{},enemy=t)
        s['world']['player']['hp']=11
        with self.assertRaises(AssertionError):d.expected_post(d.ATTACK,s,169,{},enemy=t)
        self.assertEqual(d.expected_post(d.STOP,s,169,{}),{'epoch':169})

    def test_navigation_dual_paths_and_no_other_gate(self):
        s=state();plan=d.navigation(s,[180,84],gate=101)
        self.assertTrue(plan['path']);self.assertTrue(plan['request_path_from_reported'])
        s['latest'][0]['position_requires_resync']=True
        with self.assertRaises(AssertionError):d.navigation(s,[180,84],gate=101)

    def test_owned_cleanup_attempt_differs_from_b0_public_and_no_retry(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.owned=True;r.epoch=170;r.attempt=169;r.budget=started();r.page=Mock();r.safe_save=Mock();r.snapshot=Mock()
            s=state();s['epoch']=170;r.state=Mock(return_value=s)
            final=deepcopy(d.read(ROOT/d.OFFLINE));final['epoch']=171;final['retry']=0
            final['transport']['last_close']=dict(epoch=169,complete=True,roles=['login','manager','zone'])
            r.wait=Mock(return_value=final);r.cleanup()
            self.assertEqual(r.report['close_identity'],dict(attempt=169,public=170,zones=1,retry=0));self.assertFalse(r.owned)
            r.owned=True;r.state=Mock(return_value=final);r.budget.counts[d.LOGOUT]=1;r.page.reset_mock();r.cleanup()
            r.page.evaluate.assert_not_called()

    def test_exact_recovery_experience_visibility_not_blanket_role_ignore(self):
        before=state();before['world']['player'].update(experience='999',base_experience='500',next_experience='1500')
        after=deepcopy(before);after['epoch']=170
        for k in ('experience','base_experience','next_experience'):after['world']['player'].pop(k)
        old,missing=d.recovered_assets(before,after,before['world']['inventory']['pocket'])
        self.assertEqual(missing,dict(experience='999',base_experience='500',next_experience='1500'))
        self.assertNotIn('experience',old['player'])
        for key,value in (('hp',21),('level',7),('free_points',25),('gold',4101)):
            bad=deepcopy(after);bad['world']['player'][key]=value
            with self.assertRaises(AssertionError):d.recovered_assets(before,bad,before['world']['inventory']['pocket'])
        after['world']['player']['experience']='998'
        with self.assertRaises(AssertionError):d.recovered_assets(before,after,before['world']['inventory']['pocket'])

    def test_no_target_flow_is_partial_and_health_stop_does_not_resync(self):
        for health in (22,11):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);s=state();s['world']['player']['hp']=health
                fresh=deepcopy(d.read(ROOT/d.OFFLINE));fresh['retry']=0;fresh['transport']['last_close']=None
                r.page=Mock();r.state=Mock(side_effect=[fresh]+[deepcopy(s) for _ in range(300)])
                r.wait=Mock(return_value=s);r.click=Mock();r.observe=Mock();r.entry=Mock();r.snapshot=Mock()
                r.inspect=Mock(side_effect=lambda value:value);r.walk=Mock(return_value=True);r.candidates=Mock(return_value=[])
                r.available_drops=Mock(return_value=[]);r.recover=Mock(return_value=s);r.close_normal=Mock()
                with patch.object(d,'expected_post',return_value={}):r.normal()
                self.assertEqual(r.report['status'],'partial');self.assertFalse(r.report['collection_confirmed'])
                r.close_normal.assert_called_once()
                if health==22:r.recover.assert_called_once()
                else:r.recover.assert_not_called();self.assertEqual(r.report['stop_reason'],'half_health_or_death')

    def test_guard_blocks_forbidden_raw_side_effects_and_unknown_cleanup_only(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.save=Mock();r.safe_save=Mock();r.frozen=Mock()
            route=Mock();route.request.method='POST';route.request.url=d.ORIGIN+'/api/quests/action';route.request.post_data_json={}
            r.armed='/api/quests/action';r.guard(route)
            route.abort.assert_called_once();route.continue_.assert_not_called();self.assertTrue(r.budget.poisoned)
            self.assertEqual(r.report['requests'],[])
            r.budget=started();r.budget.poisoned=True;r.before=state();r.armed=d.PICKUP
            r.drop=drop(r.before);route=Mock();route.request.method='POST';route.request.url=d.ORIGIN+d.PICKUP
            route.request.post_data_json=dict(epoch=169,request_id=str(uuid.uuid4()),expected=r.drop)
            r.guard(route);route.abort.assert_called_once();route.continue_.assert_not_called()
            self.assertEqual(r.report['requests'],[])

    def test_offline_preflight_no_sensitive_io_and_source_digest(self):
        with tempfile.TemporaryDirectory() as out:
            lease=Path(out)/'lease.json';commit='a'*40
            lease.write_text(json.dumps(dict(owner='root',status='active',purpose='T578 test',character='1707120702',slot=2,
                source_commit=commit,loaded_gateway_commit=commit,gateway_pid=123,before_offline_epoch=168,
                offline_state_sha256=d.PINS[d.OFFLINE],account_ref='configured test account (not emitted)',expected_end='normal logout')))
            a=argparse.Namespace(source_commit=commit,loaded_gateway_commit=commit,source_digest=d.digest(d.hashes()),
                gateway_pid=123,before_epoch=168,exclusive_root_lease=True,offline_state=str(ROOT/d.OFFLINE),
                offline_state_sha256=d.PINS[d.OFFLINE],root_lease=str(lease),root_lease_sha256=d.sha(lease))
            with patch.object(d,'head',return_value=commit),patch.object(d.Run,'execute',side_effect=AssertionError('must not execute')):
                d.preflight(a)
                args=['--preflight-only','--exclusive-root-lease']
                for k,v in vars(a).items():
                    if k!='exclusive_root_lease':args.extend(['--'+k.replace('_','-'),str(v)])
                with patch('sys.stdout',new=io.StringIO()):self.assertEqual(d.main(args),0)
            text=(ROOT/'tests/browser/test_quest_collection_live.py').read_text()
            for forbidden in ('import test_quest_action_live','import test_map003_live','read_bytes().decode','capture_packets=', 'socket.create_connection','urllib.request','subprocess.Popen'):
                self.assertNotIn(forbidden,text)


if __name__=='__main__':unittest.main()
