"""T627 offline contracts; all browser, health, receipt stubs are synthetic."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import Mock,patch

ROOT=Path(__file__).resolve().parents[2]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
d=load('t627','tests/browser/test_pet_collection_cycle_live.py')
f=load('t627_existing_tests','tests/unit/test_pet_leaf_collection_live_driver.py')
from pet_lifecycle import PetLifecycle
PATHS=[ROOT/'docs/evidence'/x for x in ('t625-leaf-pickup-actual01/report.json','t625-offline-final-state-01.json','t625-root-verification-01.json')]
UUID='12345678-1234-4123-8123-123456789abc'


def actual():
    r,t,p=(d.read(x) for x in PATHS)
    return r,t,p,dict(report_sha=d.sha(PATHS[0]),terminal_sha=d.sha(PATHS[1]),source_commit=r['source_commit'])


def state():
    r=d.read(PATHS[0]);s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    s.update(epoch=234,retry=0,last_event_id=100)
    s['world']['map_collision']['epoch']=234;s['world']['map_collision']['entry_generation']+=1
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,'zone:receive:104':1,'zone:receive:67':1}
    return s


def reference(s):return {k:deepcopy(s['world'][k]) for k in d.FIELDS}


def run(out):
    a=argparse.Namespace(before_epoch=233,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
        root_lease_sha256='b'*64,offline_state_sha256='c'*64,continuation_report_sha256=d.ACTUAL_REPORT_SHA,
        continuation_terminal_sha256='d'*64,continuation_proof_sha256='e'*64,continuation_source_commit='f'*40,
        continuation_baseline=dict(original_report_status='partial'),saved_cells=[[184,133]])
    return d.Run(a,{},reference(state()),Path(out))


def inputs(out):
    r,t,p,_=actual();a=argparse.Namespace(before_epoch=233,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,exclusive_root_lease=True,source_digest=d.digest({}),continuation_source_commit=r['source_commit'])
    for name,path in zip(d.INPUTS,PATHS):setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
    def save(name,value):
        path=Path(out)/(name+'.json');path.write_text(json.dumps(value));setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
    fresh=deepcopy(t);fresh['retry']=0;fresh['transport']['last_close']=None;save('offline_state',fresh)
    save('root_lease',dict(owner='root',status='active',character='1707120702',slot=2,source_commit=a.source_commit,
        loaded_gateway_commit=a.source_commit,gateway_pid=123,before_offline_epoch=233,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',purpose='T627 SYNTHETIC OFFLINE ONLY',expected_end='test'))
    return a,fresh,t


def summoned(hp=59):
    before=state();life=PetLifecycle(234)
    for sequence,row in enumerate(before['world']['pets'].values(),1):life.apply(b'\x67'+bytes.fromhex(row['record_hex']),234,sequence)
    before['world']['pets']=d.p._rows(life.snapshot()['records']);before['world']['pet_roster_revision']=life.snapshot()['revision']
    stats=before['world']['pets']['1:0']['stats'][:];stats[10]=hp;events=[]
    for index,body in enumerate((b'\x8f\0\0',struct.pack('<BB14HB',0xbc,0,*stats,0)),101):
        life.apply(body,234,index)
        events.append(dict(type='owner_pets',id=index,epoch=234,bridge_ms=1000+index,received_ms=1000+index,
            opcode=body[0],sequence=index,revision=life.snapshot()['revision'],pets=d.p._rows(life.snapshot()['records'])))
    after=deepcopy(before);after.update(last_event_id=103)
    after['world']['pets']=d.p._rows(life.snapshot()['records']);after['world']['pet_roster_revision']=life.snapshot()['revision']
    after['latest'].append(dict(after['latest'][0],slot=1,active_slot=0,generation=after['world']['pets']['0:0']['generation'],motion_revision=0,position_source='owner_stationary_report'))
    body=d.expected_post(d.SUMMON,before,234,dict(request_id=UUID))
    receipt=dict(kind='pet_summon',request_id=UUID,status='confirmed',epoch=234,pocket_slot=0,active_slot=0,source_generation=before['world']['pets']['1:0']['generation'])
    after['world']['pet_operation']=receipt
    after['packet_counts'].update({'zone:send:141':1,'zone:receive:143':1,'zone:receive:188':1})
    events.append(dict(type='pet_operation',id=103,epoch=234,operation=receipt))
    return before,after,body,events,life


def started():
    b=d.Budget()
    for path in (d.LOGIN,d.SELECT):b.claim(path,{},{})
    return b


class CycleTests(unittest.TestCase):
    def test_actual_t625_baseline_and_old_partial_unchanged(self):
        r,t,p,kw=actual();old=d.digest(r);ref,cells=d.continuation_reference(r,t,p,**kw)
        self.assertEqual(cells,[[184,133]]);self.assertEqual(ref['pets']['1:0']['level'],17)
        self.assertEqual(ref['pets']['1:0']['hp'],59);self.assertEqual(ref['player']['gold'],1302594)
        self.assertEqual(d.digest(r),old);self.assertEqual(r['status'],'partial')

    def test_root_binding_and_historical_terminal_reject_mutation(self):
        for field,value in (('full_other_assets_verified',False),('raw_packets',0),('report_sha256','0'*64),
                ('baseline_state_sha256','0'*64),('source_digest','0'*64),('possible_owner_cells',[[1,1]])):
            with self.subTest(field=field):
                r,t,p,kw=actual();p[field]=value
                with self.assertRaises(AssertionError):d.continuation_reference(r,t,p,**kw)
        r,t,p,kw=actual();t['retry']=0
        with self.assertRaises(AssertionError):d.continuation_reference(r,t,p,**kw)

    def test_preflight_fresh233_is_separate_from_historical_retry1(self):
        with tempfile.TemporaryDirectory() as out,patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value='a'*40):
            a,fresh,old=inputs(out);_,ref=d.preflight(a)
            self.assertEqual(a.continuation_baseline['historical_terminal_retry'],1)
            r=d.Run(a,{},ref,Path(out));r.fresh_gateway(fresh)
            with self.assertRaises(AssertionError):r.fresh_gateway(old)
            a.offline_state=a.continuation_terminal;a.offline_state_sha256=a.continuation_terminal_sha256
            with self.assertRaises(AssertionError):d.preflight(a)

    def test_preflight_sha_epoch_lease_source_are_frozen(self):
        for field,value in (('continuation_report_sha256','0'*64),('before_epoch',230),('source_commit','b'*40),('root_lease_sha256','0'*64)):
            with self.subTest(field=field),tempfile.TemporaryDirectory() as out,patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value='a'*40):
                a,_,_=inputs(out);setattr(a,field,value)
                with self.assertRaises(AssertionError):d.preflight(a)

    def test_login_guard_rejects_historical_and_accepts_fresh(self):
        with tempfile.TemporaryDirectory() as out,patch.object(d,'hashes',return_value={}),patch.object(d.q,'head',return_value='a'*40):
            a,fresh,old=inputs(out);_,ref=d.preflight(a)
            for s,accepted in ((fresh,True),(old,False)):
                r=d.Run(a,{},ref,Path(out));r.state=Mock(return_value=s);r.frozen=Mock();r.armed=d.LOGIN;r.before=s
                route=Mock();route.request.method='POST';route.request.url=d.q.ORIGIN+d.LOGIN;route.request.post_data_json=dict(select_character=True)
                r.guard(route);self.assertEqual(route.continue_.call_count,int(accepted));self.assertEqual(route.abort.call_count,int(not accepted))

    def test_production_summon_ledger_preserves_all_other_assets(self):
        before,after,body,events,_=summoned();ref=reference(before);ref.update(_event_floor=100,_roster_revision=before['world']['pet_roster_revision'])
        old=d.digest(before);d.p.assets(ref,after,events);d.prepared_pets(after['world']['pets']);self.assertEqual(d.digest(before),old)
        for problem in ('other_pet','gold','source','missing','revision'):
            bad=deepcopy(after);rows=deepcopy(events)
            if problem=='other_pet':bad['world']['pets']['1:1']['hp']+=1;rows[1]['pets']['1:1']['hp']+=1
            elif problem=='gold':bad['world']['player']['gold']+=1
            elif problem=='source':rows[0]['pets']['0:0']['experience']='33970'
            elif problem=='missing':rows.pop(0)
            else:rows[1]['revision']+=1
            with self.subTest(problem=problem),self.assertRaises((AssertionError,KeyError)):d.p.assets(ref,bad,rows)

    def test_summon_normal_ui_receipt_real_order_and_unconfirmed_fail_closed(self):
        for problem in (None,'receipt','missing_bc','reversed','other_asset'):
            with self.subTest(problem=problem),tempfile.TemporaryDirectory() as out:
                r=run(out);before,after,body,events,_=summoned();r.reference=reference(before)
                r.reference.update(_event_floor=100,_roster_revision=before['world']['pet_roster_revision'])
                r.report['events']=events;r.state=Mock(return_value=before);r.page=Mock();r.panel=Mock();r.shot=Mock();r.collect=Mock()
                def inspect(s):d.p.assets(r.reference,s,r.report['events']);return s
                r.inspect=Mock(side_effect=inspect)
                def click(*_):r.report['requests'].append(dict(path=d.SUMMON,body=body,attempt=234))
                r.click=Mock(side_effect=click);r.wait=Mock(return_value=after)
                if problem=='receipt':after['world']['pet_operation']['status']='unconfirmed'
                elif problem=='missing_bc':events.pop(1)
                elif problem=='reversed':events[1]['id']=100
                elif problem=='other_asset':after['world']['inventory']['pocket']['2']['count']-=1
                if problem:
                    with self.assertRaises(AssertionError):r.summon()
                    self.assertFalse(r.report['pet_summoned']);self.assertTrue(r.economic_pending)
                else:
                    r.summon();self.assertTrue(r.report['pet_summoned']);self.assertFalse(r.economic_pending)
                    r.click.assert_called_once_with('#pet-summon-confirm',d.SUMMON,before)

    def test_real_bd_health_wait_and_no_local_healing(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);before,low,body,events,life=summoned();ref=reference(before)
            ref.update(_event_floor=100,_roster_revision=before['world']['pet_roster_revision']);r.reference=ref
            life.apply(struct.pack('<BBBH',0xbd,0,10,67),234,104)
            high=deepcopy(low);high['world']['pets']=d.p._rows(life.snapshot()['records']);high['world']['pet_roster_revision']=life.snapshot()['revision'];high['last_event_id']=104
            events.append(dict(type='owner_pets',id=104,epoch=234,opcode=0xbd,sequence=104,received_ms=1104,revision=life.snapshot()['revision'],pets=deepcopy(high['world']['pets'])))
            r.page=Mock();r.state=Mock(side_effect=[low,low,high]);r.inspect=Mock(side_effect=lambda s:(d.p.assets(ref,s,events),s)[1])
            self.assertEqual(r.wait_health(),high);self.assertTrue(r.report['health_wait']['healthy']);self.assertEqual(low['world']['pets']['0:0']['hp'],59)
            with self.assertRaises(AssertionError):d.p.assets(ref,high,events[:-1])
            self.assertEqual(r.report['requests'],[])

    def test_wait_timeout_and_owner_health_do_not_attack(self):
        for unhealthy_owner in (False,True):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);_,s,_,_,_=summoned();r.page=Mock();r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s)
                if unhealthy_owner:s['world']['player']['hp']=1
                with patch.object(d.time,'monotonic',side_effect=[0,61]),self.assertRaises(d.q.Partial):r.wait_health()
                self.assertFalse(r.report['health_wait']['healthy']);self.assertEqual(r.report['requests'],[])

    def test_half_health_blocks_attack_dispatch_even_after_wait(self):
        _,s,_,_,_=summoned(66)
        with self.assertRaisesRegex(AssertionError,'exceed half'):d.expected_post(d.ATTACK,s,234,{})
        s['world']['pets']['0:0']['hp']=67;self.assertTrue(d.pet_healthy(s))

    def test_budget_single_summon_attack_recall_recovery_pickup(self):
        b=started();body=dict(request_id=UUID);b.claim(d.SUMMON,body,body)
        b.claim(d.ATTACK,{}, {},token=(234,'4:1',2));b.claim(d.STOP,{},{});b.claim(d.RECALL,dict(request_id='recall1'),dict(request_id='recall1'))
        b.claim(d.RESYNC,{},{});b.claim(d.PICKUP,{}, {},token=(235,6,1));b.claim(d.LOGOUT,{},{})
        self.assertEqual(b.counts[d.ATTACK],1)
        for path in (d.SUMMON,d.ATTACK,d.RECALL):
            b=started();b.claim(d.SUMMON,body,body)
            kwargs=dict(token=(234,'4:1',2)) if path==d.ATTACK else {}
            action=body if path==d.SUMMON else dict(request_id='recall1') if path==d.RECALL else {}
            if path!=d.SUMMON:b.claim(path,action,action,**kwargs)
            with self.assertRaises(AssertionError):b.claim(path,action,action,**kwargs)
            b.claim(d.LOGOUT,{},{});self.assertTrue(b.poisoned)

    def test_unknown_and_forbidden_writes_allow_close_only(self):
        for path in ('/api/inventory/use-hp','/api/pets/revive-scroll','/api/npc/select',d.RESYNC,d.ATTACK):
            b=started()
            with self.assertRaises(AssertionError):b.claim(path,{}, {})
            with self.assertRaises(AssertionError):b.claim(d.SUMMON,dict(request_id=UUID),dict(request_id=UUID))
            b.claim(d.LOGOUT,{},{})

    def test_actual02_dead_target_precedes_half_health_reuses_existing_regression(self):
        # Existing test directly replays the immutable actual02 evidence, not a new live result.
        self.assertIs(d.Run.fight,d.p.Run.fight)
        f.DriverTests('test_actual_dead_target_settles_before_pet_health_threshold').test_actual_dead_target_settles_before_pet_health_threshold()

    def normal_stub(self,out,mode):
        r=run(out);s=state();r.page=Mock();r.state=Mock(return_value=s);r.inspect=Mock(side_effect=lambda s:s)
        r.fresh_gateway=Mock();r.observe=Mock();r.click=Mock();r.entry=Mock();r.wait=Mock(return_value=s)
        r.wait_auth=Mock(return_value=(s,{}));r.approach_enemy=Mock(return_value={});r.wait_health=Mock();order=[]
        def summon():order.append('summon');r.report['pet_summoned']=True
        def fight(_):order.append('fight');r.report['fights'].append(dict(kill_verified=True))
        def recall():order.append('recall');r.report['pet_recalled']=True
        def recover(**_):order.append('recover');r.report['recovery']=dict(before_pickups=0)
        def pickup(_):order.append('pickup');r.report['pickups'].append(dict(receipt=dict(status='confirmed')))
        def close():order.append('close');r.snapshot('before_normal_close',s);r.report.update(ended_offline=True,normal_close_verified=True,protected_assets_verified=True,source_hashes_stable=True)
        r.summon=Mock(side_effect=summon);r.fight=Mock(side_effect=fight);r.recall=Mock(side_effect=recall)
        r.recover=Mock(side_effect=recover);r.pickup=Mock(side_effect=pickup);r.close_normal=Mock(side_effect=close)
        r.available_drops=Mock(return_value=[dict(id=6)] if mode!='no_drop' else [])
        if mode=='unhealthy':r.wait_health.side_effect=d.q.Partial('no_actual_healthy_pet_within_60s')
        if mode=='unknown':r.recall.side_effect=AssertionError('Unknown recall')
        return r,order

    def test_complete_same_run_cycle_and_partial_are_isolated(self):
        for mode in ('success','unhealthy','no_drop'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as out:
                r,order=self.normal_stub(out,mode)
                with patch.object(d,'expected_post'),patch.object(d.p,'attributed_drops',return_value=[]),patch.object(d.time,'monotonic',side_effect=range(100)):
                    r.normal()
                self.assertEqual(r.report['status'],'passed' if mode=='success' else 'partial')
                self.assertEqual(r.report['collection_confirmed'],mode=='success');self.assertEqual(order[-1],'close')
                if mode=='success':self.assertEqual(order,['summon','fight','recall','recover','pickup','close'])
                else:r.recover.assert_not_called();r.pickup.assert_not_called()
                if mode=='unhealthy':r.fight.assert_not_called();self.assertEqual(order,['summon','recall','close'])
                self.assertEqual(sum(x['step']=='before_normal_close' for x in r.report['steps']),1)
                self.assertFalse(r.report['post_pickup_save_verified'])

    def test_unknown_recall_propagates_for_cleanup_without_recovery_or_pickup(self):
        with tempfile.TemporaryDirectory() as out:
            r,order=self.normal_stub(out,'unknown')
            with patch.object(d,'expected_post'),patch.object(d.p,'attributed_drops',return_value=[]),patch.object(d.time,'monotonic',side_effect=range(100)),self.assertRaisesRegex(AssertionError,'Unknown recall'):
                r.normal()
            r.recover.assert_not_called();r.pickup.assert_not_called();r.close_normal.assert_not_called()


if __name__=='__main__':unittest.main()
