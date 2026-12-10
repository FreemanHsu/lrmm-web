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
    def test_actual_mixed_drop_batch_keeps_bead_and_skips_pet_core(self):
        report=d.read(ROOT/'docs/evidence/t586-quest-collection-live-01/report.json')
        current=next(x['state'] for x in report['steps'] if x['step']=='before_owned_cleanup')
        with tempfile.TemporaryDirectory() as out:
            r=run(out);result=r.available_drops(current)
            self.assertEqual(result,[dict(id=6,kind=0,item=356,count=1,cell=[141,116],generation=3)])
            with self.assertRaises(AssertionError):d.drop_expected(current,7)
            self.assertEqual(d.resume_reference()['inventory']['pocket']['12']['count'],1)

    def test_missing_beads_use_current_resources_and_never_spawn_box_filter(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();s['world']['map']='003';s['world']['entities']={};s['latest'][0]['target']=[165,39]
            s['world']['inventory']['pocket']['13']=dict(slot=13,item=356,count=1)
            self.assertEqual(d.missing_beads(s),{354,355})
            e=enemy(s);e['resource']=149;e['cell']=[160,43] # Outside both static spawn boxes.
            self.assertEqual([x['entity']['resource'] for x in r.candidates(s)],[149])
            r.report['fights']=[dict(target=d.target(s,e['key'],[]))];self.assertEqual(r.candidates(s),[])
            e['entry_generation']+=1;self.assertEqual(len(r.candidates(s)),1)
            e['resource']=252;self.assertEqual(r.candidates(s),[])
            drop(s);s['world']['drops']['8']['item']=356;self.assertEqual(r.available_drops(s),[])
            s['world']['drops']['8']['item']=355;self.assertEqual(r.available_drops(s)[0]['item'],355)

    def test_latest_collision_can_plan_toward_layer5_without_gate(self):
        r=d.read(ROOT/'docs/evidence/t587-quest-collection-live-01/report.json')
        s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
        s['latest'][0]['cell']=s['latest'][0]['target']=[165,39]
        result=d.navigation(s,[183,38]);self.assertGreaterEqual(result['target'][0],165)
        self.assertLess(result['target'][1],99)

    def test_growth_preparation_order_budget_and_current_expected(self):
        s=state();s['world']['player']['hp']=8;s['world']['player']['stats'][10]=8
        body=d.expected_post(d.GROWTH,s,169,dict(request_id=str(uuid.uuid4())),attribute='power')
        self.assertEqual(body['expected']['stats'][10],8)
        self.assertEqual(body['attribute'],'power')
        b=started()
        for attribute in d.GROWTH_PLAN:
            value={**body,'request_id':str(uuid.uuid4()),'attribute':attribute};b.claim(d.GROWTH,value,value)
        with self.assertRaises(AssertionError):b.claim(d.GROWTH,{**body,'request_id':str(uuid.uuid4())},body)
        b=started();value={**body,'attribute':'accuracy'}
        with self.assertRaises(AssertionError):b.claim(d.GROWTH,value,value)
        b=started();claim(b,d.HEAL)
        with self.assertRaises(AssertionError):b.claim(d.GROWTH,body,body)
        s['growth_operation']={'status':'unconfirmed'}
        with self.assertRaises(AssertionError):d.expected_post(d.GROWTH,s,169,body,attribute='power')

    def test_growth_receipt_requires_actual_full_stats_free_point_and_unique_packets(self):
        before=state();body=d.expected_post(d.GROWTH,before,169,dict(request_id=str(uuid.uuid4())),attribute='power')
        after=deepcopy(before);after['last_event_id']=103;p=after['world']['player']
        p['free_points']-=1;p['stats'][1]+=2 # Display increments are server values, not assumed +1.
        observed=dict(stats=deepcopy(p['stats']),free_points=p['free_points'],budget=p['budget'])
        op=dict(kind='allocate_stat',**body,status='confirmed',observed=observed);after['growth_operation']=op
        for key in ('zone:send:187','zone:receive:188'):after['packet_counts'][key]=before['packet_counts'].get(key,0)+1
        events=[dict(type='player_stats',epoch=169,id=101,actor_kind=3,**observed,hp=p['hp'],max_hp=p['max_hp']),
            dict(type='growth_operation',epoch=169,id=102,operation=op)]
        self.assertEqual(d.growth_receipt(before,after,body,events),op)
        natural=deepcopy(after);natural['last_event_id']=104
        natural['world']['player']['hp']+=1;natural['world']['player']['stats'][10]+=1
        later=events+[dict(type='vitals',epoch=169,id=104,actor_kind=3,index=10,value=natural['world']['player']['hp'])]
        self.assertEqual(d.growth_receipt(before,natural,body,later),op)
        d.assets({k:deepcopy(before['world'][k]) for k in d.FIELDS},natural,later)
        d.assets({k:deepcopy(before['world'][k]) for k in d.FIELDS},after,events)
        for missing in ('player_stats','growth_operation'):
            with self.assertRaises(AssertionError):d.growth_receipt(before,after,body,[e for e in events if e['type']!=missing])
        for field,value in [('epoch',168),('request_id',str(uuid.uuid4())),('status','unconfirmed')]:
            bad=deepcopy(after);bad['growth_operation'][field]=value
            with self.assertRaises(AssertionError):d.growth_receipt(before,bad,body,events)
        bad=deepcopy(after);bad['packet_counts']['zone:send:187']+=1
        with self.assertRaises(AssertionError):d.growth_receipt(before,bad,body,events)

    def test_one_preparation_potion_budget_and_exact_current_source(self):
        s=state();s['world']['player']['hp']=16
        body=d.expected_post(d.HEAL,s,169,dict(request_id=str(uuid.uuid4())))
        self.assertEqual(body['source_slot'],12);self.assertEqual(body['expected']['count'],3)
        for field,value in [('hp',0),('hp',22)]:
            bad=deepcopy(s);bad['world']['player'][field]=value
            with self.assertRaises(AssertionError):d.expected_post(d.HEAL,bad,169,body)
        bad=deepcopy(s);bad['world']['inventory']['pocket']['12']['option']=2
        with self.assertRaises(AssertionError):d.expected_post(d.HEAL,bad,169,body)
        b=started();b.claim(d.HEAL,body,body)
        again={**body,'request_id':str(uuid.uuid4())}
        with self.assertRaises(AssertionError):b.claim(d.HEAL,again,again)
        b=started();claim(b,d.ATTACK,token=(169,'4:8',1))
        with self.assertRaises(AssertionError):b.claim(d.HEAL,body,body)

    def test_preparation_requires_actual_decrement_hp_and_matching_receipt(self):
        for missing in (None,'inventory_delta','vitals','inventory_operation'):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);before=state();before['world']['player']['hp']=16;before['world']['player']['stats'][10]=16
                after=deepcopy(before);after['last_event_id']=104;after['world']['player']['hp']=22;after['world']['player']['stats'][10]=22
                after['world']['inventory']['pocket']['12']['count']=2
                body=d.expected_post(d.HEAL,before,169,dict(request_id=str(uuid.uuid4())))
                op=dict(kind='use_hp',request_id=body['request_id'],source_slot=12,item=body['expected'],status='confirmed')
                after['world']['inventory_operation']=op;after['packet_counts']['zone:send:132']=before['packet_counts'].get('zone:send:132',0)+1
                events=[dict(type='inventory_delta',epoch=169,id=101,slot=12,item=after['world']['inventory']['pocket']['12']),
                    dict(type='vitals',epoch=169,id=102,actor_kind=3,index=10,value=22),
                    dict(type='inventory_operation',epoch=169,id=103,operation=op)]
                r.report['events']=[e for e in events if e['type']!=missing];r.report['requests']=[dict(path=d.HEAL,body=body)]
                r.state=Mock(return_value=before);r.inspect=Mock(side_effect=lambda s:s);r.panel=Mock();r.page=Mock()
                r.click=Mock();r.wait=Mock(return_value=after);r.collect=Mock();r.snapshot=Mock();r.shot=Mock()
                if missing:
                    with self.assertRaises(AssertionError):r.prepare_hp()
                    self.assertTrue(r.economic_pending);self.assertNotIn('preparation_hp',r.report)
                else:
                    r.prepare_hp();self.assertEqual(r.pocket['12']['count'],2);self.assertFalse(r.economic_pending)
                    reference={k:deepcopy(before['world'][k]) for k in d.FIELDS}
                    d.assets(reference,after,events,pocket=r.pocket)
                    self.assertEqual(r.report['preparation_hp']['receipt'],op)
                r.click.assert_called_once()

    def test_atomic_drain_never_erases_events_arriving_after_read(self):
        # Execute the exact production driver drain in JS. A later callback must
        # append to the new array, even while Python processes the previous batch.
        program="""const vm=require('vm'),assert=require('node:assert/strict');
const script=JSON.parse(require('fs').readFileSync(0,'utf8'));
const window={t578Events:[{id:1,type:'vitals',value:21}],t578Overflow:false};
const ctx=vm.createContext({window});const first=vm.runInContext('('+script+')()',ctx);
window.t578Events.push({id:2,type:'vitals',value:16});
assert.equal(first.rows.length,1);assert.equal(first.rows[0].id,1);
const second=vm.runInContext('('+script+')()',ctx);
assert.equal(second.rows.length,1);assert.equal(second.rows[0].id,2);
assert.equal(window.t578Events.length,0);
"""
        d.subprocess.run(['node','-e',program],input=json.dumps(d.DRAIN_EVENTS),text=True,check=True)

    def test_actual_battle_rewards_reconstruct_all_assets_and_require_own_death(self):
        r=d.read(ROOT/'docs/evidence/t581-quest-collection-live-01/report.json');last=next(x['state'] for x in r['steps'] if x['step']=='before_owned_cleanup')
        reference=d.historical()
        d.assets(reference,last,r['events'],pocket=reference['inventory']['pocket'])
        for omitted in ('attack_requested','combat','entity_state'):
            events=[e for e in r['events'] if e['type']!=omitted]
            with self.assertRaises(AssertionError):d.assets(reference,last,events,pocket=reference['inventory']['pocket'])
        bad=deepcopy(last);bad['world']['player']['gold']+=1
        with self.assertRaises(AssertionError):d.assets(reference,bad,r['events'],pocket=reference['inventory']['pocket'])
        fresh=d.resume_reference()
        self.assertEqual((fresh['player']['level'],fresh['player']['gold'],fresh['skill_points']),(10,236080,5))
        self.assertTrue(all(k not in fresh['player'] for k in ('experience','base_experience','next_experience','status')))

    def test_current_visible252_outside_spawn_box_is_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);s=state();s['world']['map']='003';s['world']['entities']={}
            s['latest'][0]['target']=[140,180]
            e=enemy(s);e['cell']=[142,178]
            self.assertEqual([x['entity']['key'] for x in r.candidates(s)],[e['key']])
            e['resource']=148;self.assertEqual(r.candidates(s),[])
            e['resource']=252;e['cell']=[127,197];self.assertEqual(r.candidates(s),[])

    def test_actual_failed_navigation_resume_and_dynamic_monster_not_static_wall(self):
        reference=d.resume_reference()
        self.assertEqual(reference['map'],'003')
        self.assertEqual(reference['player']['gold'],236080)
        report=d.read(ROOT/'docs/evidence/t578-quest-collection-live-01/report.json')
        current=deepcopy(next(x['state'] for x in report['steps'] if x['step']=='before_owned_cleanup'))
        self.assertEqual(current['world']['entities']['4:66']['cell'],[141,183])
        result=d.navigation(current,[143,154],pacing=True)
        self.assertEqual(result['reported_path'],[[142,182],[141,181],[140,180]])
        # Monsters are dynamic observed entities, not extra blocked map tiles.
        current['world']['entities']['4:66']['cell']=[142,182]
        self.assertEqual(d.navigation(current,[143,154],pacing=True)['reported_path'],result['reported_path'])
        # Gate/static corridor bounds still apply.
        current['latest'][0]['target']=[18,180]
        with self.assertRaises(d.subprocess.CalledProcessError):d.navigation(current,[143,154],pacing=True)

    def test_resume_preflight_requires_exact_new_offline_and_lease(self):
        with tempfile.TemporaryDirectory() as tmp:
            commit=d.head();lease=Path(tmp)/'lease.json'
            lease.write_text(json.dumps(dict(owner='root',status='active',purpose='T578 resume',character='1707120702',slot=2,
                source_commit=commit,loaded_gateway_commit=commit,gateway_pid=123,before_offline_epoch=188,
                offline_state_sha256=d.RESUME_PINS[d.RESUME_OFFLINE],account_ref='configured test account (not emitted)',expected_end='normal logout')))
            a=argparse.Namespace(source_commit=commit,loaded_gateway_commit=commit,source_digest=d.digest(d.hashes()),
                gateway_pid=123,before_epoch=188,exclusive_root_lease=True,resume_after_t589=True,offline_state=str(ROOT/d.RESUME_OFFLINE),
                offline_state_sha256=d.RESUME_PINS[d.RESUME_OFFLINE],root_lease=str(lease),root_lease_sha256=d.sha(lease))
            with patch('socket.socket',side_effect=AssertionError('offline only')):
                _,ref=d.preflight(a);self.assertEqual(ref['map'],'003')
                a.before_epoch=168
                with self.assertRaises(AssertionError):d.preflight(a)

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
        e['hp']=29;d.expected_post(d.ATTACK,s,169,{},enemy=t)
        e['hp']=0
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
                r.prepare_hp=Mock()
                with patch.object(d,'expected_post',return_value={}):r.normal()
                r.prepare_hp.assert_called_once()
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

    def test_guard_reads_live_state_and_preserves_original_attack_binding(self):
        mutations=[lambda s:s['world']['player'].update(hp=11),
            lambda s:s['world']['entities']['4:8'].update(entry_generation=8),
            lambda s:s['world']['entities']['4:8'].update(resource=149),
            lambda s:s['world']['entities']['4:8'].update(hp=0),lambda s:s.update(epoch=170)]
        for mutate in mutations+[None,'read_failure']:
            with tempfile.TemporaryDirectory() as out:
                r=run(out);r.budget=started();r.before=state();e=enemy(r.before)
                r.enemy=d.target(r.before,e['key'],[]);original=deepcopy(r.enemy)
                r.attack_deadline=d.time.monotonic()+20;r.armed=d.ATTACK
                current=deepcopy(r.before)
                if callable(mutate):mutate(current)
                r.state=Mock(side_effect=RuntimeError('read failed')) if mutate=='read_failure' else Mock(return_value=current)
                r.frozen=Mock();r.save=Mock();r.safe_save=Mock()
                route=Mock();route.request.method='POST';route.request.url=d.ORIGIN+d.ATTACK
                route.request.post_data_json=dict(epoch=169,target='4:8',expected_target=dict(resource=e['resource'],entry_generation=original['entry_generation']),actor=3)
                r.guard(route);r.state.assert_called_once();self.assertEqual(r.enemy,original)
                if mutate is None:
                    route.continue_.assert_called_once();route.abort.assert_not_called()
                    observed=r.report['requests'][0]['dispatch_observation']
                    self.assertEqual(observed['player']['hp'],current['world']['player']['hp'])
                    self.assertEqual(observed['target']['entry_generation'],original['entry_generation'])
                    self.assertNotIn('flags_b64',observed['collision'])
                    self.assertFalse(r.report['requests'][0]['dispatch_check_atomic'])
                else:route.continue_.assert_not_called();route.abort.assert_called_once();self.assertEqual(r.report['requests'],[])
        for path in (d.MOVE,d.PICKUP):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);r.before=state();r.budget=started();r.armed=path;r.plan=dict(target=[170,89]);r.drop=drop(r.before)
                if path==d.PICKUP:claim(r.budget,d.RESYNC)
                current=deepcopy(r.before)
                if path==d.MOVE:current['world']['player']['hp']=11
                else:current['world']['drops']['8']['generation']+=1
                r.state=Mock(return_value=current);r.frozen=Mock();r.save=Mock();r.safe_save=Mock()
                route=Mock();route.request.method='POST';route.request.url=d.ORIGIN+path
                route.request.post_data_json=d.expected_post(path,r.before,169,dict(request_id=str(uuid.uuid4())),r.plan,drop=r.drop)
                r.guard(route);route.continue_.assert_not_called();route.abort.assert_called_once()

    def test_attack_http_latency_consumes_original_twenty_second_budget(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();e=enemy(s);r.enemy=d.target(s,e['key'],[])
            r.page=Mock();r.page.locator.return_value.is_checked.return_value=False
            r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda v:v)
            r.panel=Mock();r.snapshot=Mock();r.stop=Mock();r.shot=Mock();r.end=1000
            clock=[100.0]
            r.click=Mock(side_effect=lambda *args:clock.__setitem__(0,clock[0]+15))
            r.page.wait_for_timeout.side_effect=lambda delay:clock.__setitem__(0,clock[0]+delay/1000)
            with patch.object(d.time,'monotonic',side_effect=lambda:clock[0]),patch.object(d.subprocess,'check_output',return_value=json.dumps(dict(status='ok',path=[dict(x=169,y=89)]))):
                with self.assertRaises(d.Partial):r.fight(r.enemy)
            self.assertLess(clock[0],120.2);self.assertEqual(r.report['fights'][0]['deadline_monotonic'],120)
            r.click.assert_called_once();r.stop.assert_called_once()

    def test_automatic_pickup_reentry_cleanup_has_exact_inheritance_no_business_retry(self):
        for path,damage in [(p,d) for p in (d.PICKUP,d.GROWTH) for d in (None,'last_close','character','map','retry','zones')]:
            with tempfile.TemporaryDirectory() as out:
                r=run(out);r.owned=True;r.epoch=r.attempt=171;r.retry=1;r.budget=started();claim(r.budget,d.RESYNC)
                uid=str(uuid.uuid4());r.budget.counts[path]=1;r.budget.poisoned=True
                old=state();old.update(epoch=171,retry=1);old['world']['map']='003'
                r.report['steps']=[dict(step='before_pickup_0' if path==d.PICKUP else 'before_growth_0',state=old)]
                r.report['requests']=[dict(path=path,attempt=171,body=dict(epoch=171,request_id=uid),dispatch_may_have_executed=True)]
                current=deepcopy(old);current.update(epoch=172,retry=2)
                current['transport']['last_close']=dict(epoch=171,complete=True,roles=['login','manager','zone'])
                if damage=='last_close':current['transport']['last_close']['epoch']=170
                if damage=='character':current['world']['player']['name']='other'
                if damage=='map':current['world']['map']='057'
                if damage=='retry':current['retry']=3
                if damage=='zones':current['transport']['zone_connections']=2
                r.state=Mock(return_value=current);r.page=Mock();r.page.evaluate.return_value={'rows':[],'overflow':False};r.save=Mock();r.safe_save=Mock();r.snapshot=Mock()
                final=deepcopy(d.read(ROOT/d.OFFLINE));final.update(epoch=173,retry=2)
                final['transport']['last_close']=dict(epoch=172,complete=True,roles=['login','manager','zone'])
                r.wait=Mock(return_value=final)
                if damage is None:
                    r.cleanup();self.assertFalse(r.owned);self.assertEqual(r.report['close_identity']['attempt'],172)
                    self.assertEqual([c.args[0] for c in r.page.evaluate.call_args_list],[d.DRAIN_EVENTS,'() => worldPreview.live.disconnect()'])
                    self.assertEqual(r.budget.counts[path],1);self.assertFalse(r.report['automatic_pickup_cleanup']['business_retries_allowed'])
                else:
                    with self.assertRaises(AssertionError):r.cleanup()
                    r.page.evaluate.assert_not_called();self.assertTrue(r.owned)

    def test_growth_cleanup_waits_only_for_owned_automatic_ready(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.budget=started();r.budget.poisoned=True;r.page=Mock()
            r.report['requests']=[dict(path=d.GROWTH,attempt=r.attempt,dispatch_may_have_executed=True)]
            waiting=state();waiting.update(phase='reconnecting',retry=1,ready=False)
            current=deepcopy(waiting);current.update(epoch=170,phase='online',ready=True)
            r.state=Mock(return_value=current)
            self.assertEqual(r.settle_automatic_cleanup(waiting),current)
            r.page.wait_for_timeout.assert_called_once()
            bad=deepcopy(waiting);bad['world']['player']['name']='foreign'
            with self.assertRaises(AssertionError):r.settle_automatic_cleanup(bad)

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
