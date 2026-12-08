"""T625 offline evidence/driver tests. Browser interactions below are synthetic stubs."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t625',ROOT/'tests/browser/test_leaf_pickup_continuation_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
EVIDENCE=ROOT if (ROOT/'docs/evidence/t618-root-verification-02.json').is_file() else Path('/Users/jun/Repos/lrmm-web')
PATHS=[EVIDENCE/'docs/evidence'/p for p in ('t618-pet-leaf-actual02/report.json','t618-offline-final-state-02.json','t618-root-verification-02.json')]


def actual():
    report,terminal,proof=(d.read(p) for p in PATHS)
    args=dict(report_sha=d.sha(PATHS[0]),terminal_sha=d.sha(PATHS[1]),source_commit=report['source_commit'])
    return report,terminal,proof,args


def state():
    r=d.read(PATHS[0]);s=deepcopy(next(v['state'] for v in r['steps'] if v['step']=='before_normal_close'))
    s.update(epoch=231,retry=0,last_event_id=100)
    s['world']['map_collision']['epoch']=231
    s['world']['map_collision']['entry_generation']+=1
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,'zone:receive:104':1,'zone:receive:67':1}
    s['world']['drops']['6']['generation']=17
    return s


def reference(s):return {k:deepcopy(s['world'][k]) for k in d.FIELDS}


def run(out):
    a=argparse.Namespace(before_epoch=230,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
        root_lease_sha256='b'*64,offline_state_sha256='c'*64,continuation_report_sha256=d.ACTUAL_REPORT_SHA,
        continuation_terminal_sha256='d'*64,continuation_proof_sha256='e'*64,continuation_source_commit='f'*40,
        continuation_baseline=dict(original_report_status='partial'),observed_leaf=dict(id=6,kind=0,item=357,count=1,cell=[188,134]),saved_cells=[[184,133]])
    return d.Run(a,{},reference(state()),Path(out))


def offline_inputs(out):
    report,terminal,proof,_=actual()
    a=argparse.Namespace(before_epoch=230,gateway_pid=123,exclusive_root_lease=True,source_commit='a'*40,
        loaded_gateway_commit='a'*40,source_digest=d.digest({}),continuation_source_commit=report['source_commit'])
    for name,path in zip(d.INPUTS,PATHS):setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
    def save(name,value):
        path=Path(out)/(name+'.json');path.write_text(json.dumps(value))
        setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
    fresh=deepcopy(terminal);fresh['retry']=0;fresh['transport']['last_close']=None
    save('offline_state',fresh)
    save('root_lease',dict(owner='root',status='active',character='1707120702',slot=2,source_commit=a.source_commit,
        loaded_gateway_commit=a.source_commit,gateway_pid=123,before_offline_epoch=230,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',purpose='T625 SYNTHETIC OFFLINE UNIT ONLY',expected_end='test only'))
    return a,fresh,terminal


def confirmed():
    before=state();after=deepcopy(before);after['last_event_id']=110
    drop=d.q.drop_expected(before,6)
    body=dict(epoch=231,request_id='12345678-1234-4123-8123-123456789abc',expected=drop)
    row=dict(slot=12,item=357,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    after['world']['inventory']['pocket']['12']=row
    op=dict(kind='pickup_item',request_id=body['request_id'],drop=drop,status='confirmed',slot=12,
        item_observed=row,own_pickup_observed=True,recovery_required=False,reason=None)
    after['world']['inventory_operation']=op;after['world']['drops'].pop('6')
    for k in ('zone:send:129','zone:receive:133','zone:receive:135'):after['packet_counts'][k]=1
    events=[dict(type='inventory_delta',id=101,epoch=231,slot=12,item=row),
        dict(type='pickup',id=102,epoch=231,actor='3:'+str(before['world']['player']['entity_id']),drop_id=6),
        dict(type='inventory_operation',id=103,epoch=231,operation=op)]
    return before,after,body,op,events


def started():
    b=d.Budget()
    for path in (d.LOGIN,d.SELECT):b.claim(path,{}, {})
    return b


class ContinuationTests(unittest.TestCase):
    def test_actual_partial_reference_keeps_original_failure_and_new_baseline(self):
        r,t,p,kw=actual();before=d.digest(r)
        ref,cells,leaf=d.continuation_reference(r,t,p,**kw)
        self.assertEqual(cells,[[184,133]]);self.assertEqual(leaf,dict(id=6,kind=0,item=357,count=1,cell=[188,134]))
        self.assertEqual(ref['player']['gold'],1302594);self.assertEqual(ref['pets']['1:0']['experience'],'33969')
        self.assertEqual(d.digest(r),before);self.assertFalse(r['fights'][0]['kill_verified']);self.assertEqual(r['status'],'partial')

    def test_root_proof_and_historical_terminal_fail_closed(self):
        for field,value in (('full_other_assets_verified',False),('reentry_verified',False),('natural_leaf_observation_verified',False),
                ('baseline_state_sha256','0'*64),('report_sha256','0'*64),('source_digest','0'*64),('possible_owner_cells',[[188,134]])):
            with self.subTest(field=field):
                r,t,p,kw=actual();p[field]=value
                with self.assertRaises(AssertionError):d.continuation_reference(r,t,p,**kw)
        r,t,p,kw=actual();kw['report_sha']='0'*64
        with self.assertRaises(AssertionError):d.continuation_reference(r,t,p,**kw)
        r,t,p,kw=actual();t['retry']=0
        with self.assertRaises(AssertionError):d.continuation_reference(r,t,p,**kw)

    def test_history_leaf_mismatch_or_preexisting_pickup_rejected(self):
        for mutation in ('cell','picked','active'):
            r,t,p,kw=actual()
            if mutation=='cell':p['observed_leaf']['cell']=[189,134]
            elif mutation=='picked':r['pickups']=[dict(status='confirmed')]
            else:
                s=next(x['state'] for x in r['steps'] if x['step']=='before_normal_close')
                s['world']['pets']['0:0']=s['world']['pets'].pop('1:0');p['baseline_state_sha256']=d.digest(s)
            with self.assertRaises(AssertionError):d.continuation_reference(r,t,p,**kw)

    def test_preflight_binds_separate_fresh230_not_historical_retry1(self):
        with tempfile.TemporaryDirectory() as out,patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value='a'*40):
            a,fresh,historical=offline_inputs(out)
            _,ref=d.preflight(a);self.assertEqual(ref['player']['level'],14)
            self.assertEqual(a.continuation_baseline['historical_terminal_retry'],1)
            a.offline_state=a.continuation_terminal;a.offline_state_sha256=a.continuation_terminal_sha256
            with self.assertRaises(AssertionError):d.preflight(a)

    def test_preflight_sha_epoch_and_lease_do_not_drift(self):
        for what in ('sha','epoch','lease'):
            with self.subTest(what=what),tempfile.TemporaryDirectory() as out,patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value='a'*40):
                a,_,_=offline_inputs(out)
                if what=='sha':a.continuation_proof_sha256='0'*64
                elif what=='epoch':a.before_epoch=229
                else:
                    path=Path(a.root_lease);lease=d.read(path);lease['offline_state_sha256']=a.continuation_terminal_sha256
                    path.write_text(json.dumps(lease));a.root_lease_sha256=d.sha(path)
                with self.assertRaises(AssertionError):d.preflight(a)

    def test_fresh_login_guard_uses_real_offline_validation_and_dispatch_budget(self):
        with tempfile.TemporaryDirectory() as out:
            a,fresh,historical=offline_inputs(out)
            with patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value='a'*40):_,ref=d.preflight(a)
            for s,accepted in ((fresh,True),(historical,False)):
                r=d.Run(a,{},ref,Path(out));r.state=Mock(return_value=s);r.frozen=Mock();r.armed=d.LOGIN;r.before=s
                route=Mock();route.request.method='POST';route.request.url=d.q.ORIGIN+d.LOGIN;route.request.post_data_json=dict(select_character=True)
                r.guard(route)
                self.assertEqual(route.continue_.call_count,int(accepted));self.assertEqual(route.abort.call_count,int(not accepted))
                self.assertEqual(r.budget.counts.get(d.LOGIN,0),int(accepted))

    def test_fresh_login_full_attestation_compares_nonvolatile_state(self):
        with tempfile.TemporaryDirectory() as out:
            a,fresh,_=offline_inputs(out);r=run(out);r.args=a
            changed=deepcopy(fresh);changed['bridge_ms']+=100;changed['last_event_id']+=10;r.fresh_gateway(changed)
            changed['characters'][2]['name']='other'
            with self.assertRaises(AssertionError):r.fresh_gateway(changed)

    def test_current70_is_required_and_generation_is_new(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();drop=d.q.drop_expected(s,6)
            self.assertEqual(r.report['events'],[]);self.assertEqual(r.report['fights'],[]);self.assertEqual(r.available_drops(s),[])
            r.report['events']=[dict(type='drop',id=99,epoch=229,drop=dict(drop,generation=3))]
            self.assertEqual(r.available_drops(s),[])
            r.report['events'].append(dict(type='drop',id=100,epoch=231,drop=drop))
            self.assertEqual(r.available_drops(s),[drop]);self.assertEqual(drop['generation'],17)
            self.assertFalse(r.report['current_leaf_observation']['protocol_drop_owner_proven'])

    def test_missing_mismatched_reused_and_removed_drop_stops(self):
        for what in ('missing','cell','item','count','generation','duplicate','removed','foreign_pickup'):
            with self.subTest(what=what),tempfile.TemporaryDirectory() as out:
                r=run(out);s=state();drop=d.q.drop_expected(s,6)
                r.report['events']=[dict(type='drop',id=98,epoch=231,drop=deepcopy(drop))]
                if what=='missing':s['world']['drops'].pop('6')
                elif what in ('cell','item','count','generation'):s['world']['drops']['6'][what]={'cell':[189,134],'item':5917,'count':2,'generation':18}[what]
                elif what=='duplicate':r.report['events'].append(dict(type='drop',id=99,epoch=231,drop=drop))
                else:r.report['events'].append(dict(type='drop_removed' if what=='removed' else 'pickup',id=99,epoch=231,drop_id=6,actor='3:999'))
                self.assertEqual(r.available_drops(s),[])

    def test_final_approach_wait_cannot_rebind_a_reused_generation(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();drop=d.q.drop_expected(s,6)
            r.report['events']=[dict(type='drop',id=98,epoch=231,drop=deepcopy(drop))]
            r.state=Mock(return_value=s)
            with patch.object(d.q.Run,'approach_drop',return_value=s):
                self.assertEqual(r.approach_drop(drop),s)
                s['world']['drops']['6']['generation']+=1
                r.report['events'][0]['drop']['generation']+=1
                with self.assertRaises(d.q.Partial):r.approach_drop(drop)
            self.assertNotIn(d.PICKUP,r.budget.counts)

    def test_zero_damage_owner_combat_and_unrelated_asset_changes_rejected(self):
        s=state();ref=reference(s);owner='3:'+str(s['world']['player']['entity_id'])
        for e in (dict(type='combat',source='4:123',target=owner,damage=0),dict(type='attack_requested',actor=0,target='4:123')):
            with self.assertRaises(AssertionError):d.assets(ref,s,[dict(e,epoch=231,id=99)])
        for field in ('gold','free_points'):
            bad=deepcopy(s);bad['world']['player'][field]+=1
            with self.assertRaises(AssertionError):d.assets(ref,bad)
        bad=deepcopy(s);bad['world']['pets']['1:0']['hp']+=1
        with self.assertRaises(AssertionError):d.assets(ref,bad)

    def test_budget_one_pickup_then_one_recovery_without_attack_or_pet(self):
        b=started();body=dict(request_id='12345678-1234-4123-8123-123456789abc')
        b.claim(d.MOVE,{},{});b.claim(d.PICKUP,body,body,token=(231,6,17));b.claim(d.RESYNC,{},{});b.claim(d.LOGOUT,{},{})
        self.assertEqual(b.counts[d.PICKUP],1)
        for path in (d.q.ATTACK,'/api/pets/recall','/api/pets/summon','/api/npc/interact',d.RESYNC):
            b=started()
            with self.assertRaises(AssertionError):b.claim(path,{}, {})
            b.claim(d.LOGOUT,{},{});self.assertTrue(b.poisoned)
        b=started();b.claim(d.PICKUP,body,body,token=(231,6,17))
        with self.assertRaises(AssertionError):b.claim(d.PICKUP,body,body,token=(231,6,17))

    def test_receipt_needs_current_own87_85_and_entire_single_inventory_delta(self):
        before,after,body,op,events=confirmed()
        self.assertEqual(d.q.receipt(before,after,body,events),op)
        for kind in ('inventory_delta','pickup','inventory_operation'):
            with self.assertRaises(AssertionError):d.q.receipt(before,after,body,[e for e in events if e['type']!=kind])
        foreign=deepcopy(events);foreign[1]['actor']='3:999'
        with self.assertRaises(AssertionError):d.q.receipt(before,after,body,foreign)
        bad=deepcopy(after);bad['world']['inventory']['pocket']['0']['count']+=1
        with self.assertRaises(AssertionError):d.q.receipt(before,bad,body,events)
        bad=deepcopy(after);bad['world']['inventory_operation']['prior_session']=True
        with self.assertRaises(AssertionError):d.q.receipt(before,bad,body,events)

    def test_recovery_keeps_prior_receipt_and_saved_assets_without_replay(self):
        with tempfile.TemporaryDirectory() as out:
            r,before,after=self.recovery_run(out)
            returned=r.recover()
            self.assertEqual(returned,after);self.assertTrue(r.report['recovery']['proves_post_pickup_save'])
            self.assertTrue(r.report['recovery']['prior_receipt_unchanged']);self.assertEqual(r.epoch,232)
            self.assertEqual([v['path'] for v in r.report['requests']],[d.RESYNC])

    def recovery_run(self,out):
        r=run(out);_,before,body,op,events=confirmed();r.report['pickups']=[dict(receipt=deepcopy(op))]
        r.budget.counts={d.LOGIN:1,d.SELECT:1,d.PICKUP:1};r.pocket=deepcopy(before['world']['inventory']['pocket'])
        after=deepcopy(before);after.update(epoch=232,retry=1)
        after['world']['map_collision'].update(epoch=232,entry_generation=before['world']['map_collision']['entry_generation']+1)
        after['world']['inventory_operation']=None
        after['world']['inventory_previous']=dict(original_epoch=231,prior_session=True,operation=deepcopy(op))
        after['packet_counts']={'zone:receive:102':1,'zone:receive:104':1,'zone:receive:67':1}
        r.state=Mock(return_value=before);r.inspect=Mock(side_effect=lambda s:(d.assets(r.reference,s,pocket=r.pocket),s)[1])
        r.collect=Mock();r.shot=Mock();r.entry=Mock();r.page=Mock()
        r.wait_auth=Mock(return_value=(after,dict(extra_used=False)))
        def evaluate(script,*args):
            if '/api/resync' in script:
                r.armed=None;r.report['requests'].append(dict(path=d.RESYNC));return dict(resyncing=True,epoch=231)
            return True
        r.page.evaluate.side_effect=evaluate
        return r,before,after

    def test_recovery_cannot_repair_old_receipt_or_hide_lost_leaf(self):
        for what in ('history','current','leaf','position','replay'):
            with self.subTest(what=what),tempfile.TemporaryDirectory() as out:
                r,before,after=self.recovery_run(out)
                if what=='history':after['world']['inventory_previous']['operation']['status']='unconfirmed'
                elif what=='current':after['world']['inventory_operation']=deepcopy(before['world']['inventory_operation'])
                elif what=='leaf':after['world']['inventory']['pocket'].pop('12')
                elif what=='position':after['world']['player']['cell']=[1,1]
                else:
                    original=r.page.evaluate.side_effect
                    def replay(script,*args):
                        result=original(script,*args)
                        if '/api/resync' in script:r.report['requests'].append(dict(path=d.PICKUP))
                        return result
                    r.page.evaluate.side_effect=replay
                with self.assertRaises(AssertionError):r.recover()

    def test_native_movement_needs_new_matching75_and_near_pickup_position(self):
        s=state();plan=d.q.navigation(s,[188,134]);self.assertTrue(plan['path']);self.assertTrue(plan['request_path_from_reported'])
        after=deepcopy(s);result=dict(request_id=1,epoch=231)
        after['latest'][0].update(request_id=1,target=plan['target'],received_ms=s['latest'][0]['received_ms']+1)
        after['packet_counts']['zone:receive:117']=1
        d.q.movement(s,after,plan['target'],result)
        after['latest'][0]['received_ms']=s['latest'][0]['received_ms']
        with self.assertRaises(AssertionError):d.q.movement(s,after,plan['target'],result)
        with self.assertRaises(AssertionError):d.expected_post(d.PICKUP,s,231,{},drop=d.q.drop_expected(s,6))

    def test_missing_current_leaf_normal_path_closes_partial_without_any_pickup(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();r.page=Mock();r.state=Mock(return_value=s);r.fresh_gateway=Mock();r.observe=Mock()
            r.click=Mock();r.wait_auth=Mock(return_value=(s,{}));r.wait=Mock(return_value=s);r.entry=Mock();r.inspect=Mock(return_value=s)
            r.close_normal=Mock();r.pickup=Mock();r.recover=Mock()
            with patch.object(d,'expected_post',return_value={}):r.normal()
            r.close_normal.assert_called_once();r.pickup.assert_not_called();r.recover.assert_not_called()
            self.assertEqual(r.report['status'],'partial');self.assertFalse(r.report['collection_confirmed'])


if __name__=='__main__':unittest.main()
