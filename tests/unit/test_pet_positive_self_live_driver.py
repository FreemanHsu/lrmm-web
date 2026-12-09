"""T1081 offline evidence and existing driver composition; no live I/O."""
import _paths
from copy import deepcopy
from argparse import Namespace
import contextlib
import hashlib
import io
import itertools
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import Mock,patch,call
import test_pet_positive_live_driver as old
from pet_positive_skill import profile,self_profile

d=old.d


def fixture(active=False):
    s,prefix=old.fixture(active=active)
    s['world']['map']='057';s['world']['player'].update(cell=[88,113],experience='65639')
    for m in s['latest']:m.update(cell=[88,113],target=[88,113])
    if active:caps(s)
    return s,prefix


def caps(s):
    c={k:s['world']['pets']['0:0'][k] for k in ('slot','generation','resource','level')}
    s['pet_positive_capabilities']=dict(casters=[dict(caster=c,profile=profile(c),cooldown_until=0)],
        self_casters=[dict(caster=c,profile=self_profile(c),cooldown_until=0)])


def channels(s,code=1):
    mp,alarm,effect=old.channels(s,code)
    owner=s['world']['player']['entity_id']
    return mp,struct.pack('<BHBHH',0x99,owner,code,18,0),effect


def proof(s,packets,receipt=None):
    return d.positive_proof(s,d.positive_intent(s,self_pet=True),'rid',packets,receipt,self_pet=True)


class SelfLiveTests(unittest.TestCase):
    def test_explicit_mode_refuses_revive_and_preserves_default_owner(self):
        args=['--positive18','--gateway-pid','1','--output','var/x','--baseline-report','r',
              '--baseline-sha256','a'*64,'--baseline-proof','p','--baseline-proof-sha256','b'*64]
        self.assertFalse(d.positive_arguments(args).self_pet)
        self.assertTrue(d.positive_arguments(args+['--self-pet']).self_pet)
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
            d.positive_arguments(args+['--self-pet','--revive-first'])
        x=old.session()
        with self.assertRaisesRegex(AssertionError,'forbids revival'):
            d.positive_run(x,Mock(),{},revive=True,self_pet=True)
        x.page.goto.assert_not_called();x.select_owned_character.assert_not_called()
        owner,_=old.fixture(active=True);caps(owner)
        self.assertEqual(d.positive_intent(owner)['target']['kind'],3)
        owner['pet_positive_capabilities']['casters']=[]
        with self.assertRaises(AssertionError):d.positive_intent(owner)

    def test_self_fixed_map_alive_slot2_generation_and_capability(self):
        s,_=fixture(True);body=d.positive_intent(s,self_pet=True)
        self.assertEqual(body['target'],dict(kind=0,id=s['world']['player']['entity_id'],
                                            entry_generation=s['entry_generation'],generation=body['caster']['generation']))
        s['latest'][1].update(cell=[1,1],target=[1,1]) # caster to self is zero, not owner distance.
        s['world']['skill_effects']={};s['world']['player']['effects']=[dict(kind=7,slot=5)]
        self.assertEqual(d.positive_intent(s,self_pet=True),body)
        for change in (lambda q:q['world'].update(map='023'),lambda q:q['world']['player'].update(name='arlen1707'),
                       lambda q:q['world']['player'].update(level=19),lambda q:q.update(entry_generation=True),
                       lambda q:q['latest'][1].update(target=[3,3]),
                       lambda q:q['pet_positive_capabilities'].pop('self_casters'),
                       lambda q:q['pet_positive_capabilities']['self_casters'][0]['caster'].update(generation=999)):
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):d.positive_intent(bad,self_pet=True)
        dead,_=old.fixture(dead=True);dead['world']['map']='057'
        with self.assertRaises(AssertionError):d.positive_scope(dead,self_pet=True)

    def test_two_orders_missing_failed_resisted_and_owner45_never_prove_self(self):
        s,_=fixture(True);mp,alarm,start=channels(s)
        for order in itertools.permutations((mp,alarm)):
            p=proof(s,old.rows(*order,epoch=s['epoch']))
            self.assertEqual(p['replayed']['status'],'result_observed');self.assertFalse(p['replayed']['effect_observed'])
            op=dict(p['replayed'],epoch=s['epoch'],started_ms=1,write_started_ms=2,cooldown_until=5002)
            self.assertEqual(d.positive_verify(op,d.positive_intent(s,self_pet=True),'rid',p,self_pet=True),'result_observed')
            bad=deepcopy(op);bad['status']='confirmed'
            with self.assertRaises(AssertionError):d.positive_verify(bad,d.positive_intent(s,self_pet=True),'rid',p,self_pet=True)
        for packets in ((mp,), (alarm,), (start,alarm), (mp,old.channels(s)[1],start)):
            self.assertEqual(proof(s,old.rows(*packets,epoch=s['epoch']))['replayed']['status'],'unconfirmed')
        for code,status in ((0,'failed'),(2,'rejected'),(4,'rejected'),(6,'rejected'),(9,'rejected'),(14,'resisted'),(3,'unconfirmed')):
            mp,alarm,start=channels(s,code)
            p=proof(s,old.rows(*([mp,alarm] if code==14 else [start,alarm]),epoch=s['epoch']))
            self.assertEqual(p['replayed']['status'],status);self.assertFalse(p['replayed']['effect_observed'])

    def test_actual_write_mp_reconstruction_and_receipt_identity(self):
        s,_=fixture(True);stamp=s['bridge_ms'];written=deepcopy(s);written['world']['pets']['0:0']['stats'][11]=52
        packets=old.rows(*channels(written)[:2],epoch=s['epoch'])
        for i,row in enumerate(packets):row['received_ms']=stamp+3+i
        op=dict(proof(written,packets)['replayed'],epoch=s['epoch'],started_ms=stamp+1,
                write_started_ms=stamp+2,cooldown_until=stamp+5002)
        growth=old.rows(struct.pack('<BBBH',0xbd,0,11,52),epoch=s['epoch'])[0];growth['received_ms']=stamp+1
        p=proof(s,[growth]+packets,op)
        self.assertTrue(p['write_baseline_verified']);self.assertEqual(p['replayed']['expected']['mp'],52)
        missing=proof(s,packets,op);self.assertFalse(missing['write_baseline_verified'])
        body=d.positive_intent(s,self_pet=True)
        self.assertEqual(d.positive_verify(op,body,'rid',missing,self_pet=True),'unconfirmed')
        bad=deepcopy(op);bad['target']['generation']+=1
        with self.assertRaises(AssertionError):d.positive_verify(bad,body,'rid',p,self_pet=True)
        for change in ({'kind':1},{'generation':True}):
            bad=deepcopy(body);bad['target'].update(change)
            with self.assertRaises((AssertionError,ValueError)):
                d.positive_proof(s,bad,'rid',packets,self_pet=True)

    def test_full_normal_ui_cancel_cast_recall_recovery_no_revive_or_move(self):
        before,prefix=fixture();life=d.preparation_lifecycle(before,prefix)
        active,summon=old.transfer(before,life);caps(active)
        body=d.positive_intent(active,self_pet=True);cast_rows=old.rows(*channels(active)[:2],epoch=active['epoch'])
        stamp=active['bridge_ms']
        for i,row in enumerate(cast_rows):row['received_ms']=stamp+3+i
        replay=proof(active,cast_rows)['replayed'];cast=deepcopy(active)
        life=d.preparation_lifecycle(active,prefix+summon)
        life.apply(bytes.fromhex(cast_rows[0]['data']),cast['epoch'],life.snapshot()['last_sequence']+1)
        cast['world']['pets']=d._rows(life.snapshot()['records']);cast['world']['pet_roster_revision']=life.snapshot()['revision']
        cast['bridge_ms']=stamp+6
        cast['packet_counts']['zone:send:152']=1
        cast['pet_positive_operation']=dict(replay,epoch=cast['epoch'],started_ms=stamp+1,write_started_ms=stamp+2,cooldown_until=stamp+5002)
        recalled,recall=old.transfer(cast,life,summon=False)
        recovered=deepcopy(recalled);recovered['epoch']+=1;recovered['bridge_ms']+=100
        recovered['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        x=old.session();x.wait.side_effect=[before,active,cast,cast,recalled,recovered];x.state.return_value=active
        snap=dict(before_summon=before,before_cast=active,before_recall=cast)
        x.snapshot.side_effect=lambda label,state=None:state if state is not None else snap[label]
        def write(path,body,*args,**kwargs):x.report['requests'].append(dict(path=path,body=dict(body,request_id='rid')))
        x.write.side_effect=write
        with tempfile.NamedTemporaryFile() as raw,patch.object(d,'positive_revive',side_effect=AssertionError('revive forbidden')):
            with patch.object(d,'read_rows',side_effect=[prefix,summon,cast_rows,prefix+summon+cast_rows,recall]):
                d.positive_run(x,Path(raw.name),before,self_pet=True)
        self.assertEqual(x.report['actual_outcome'],'result_observed')
        self.assertTrue(x.report['cancel_zero_POST']);self.assertTrue(x.report['hard_refresh_zero_POST'])
        self.assertEqual([q['path'] for q in x.report['requests']],['/api/pets/summon',d.POSITIVE_PATH,'/api/pets/recall','/api/resync'])
        self.assertEqual(x.report['requests'][1]['body']['target'],body['target'])
        self.assertIn(call('#pet-positive-target'),x.page.locator.call_args_list)
        self.assertIn(call('self_pet'),x.page.locator.return_value.select_option.call_args_list)
        self.assertIn('recovered_from_recall',x.report['positive_asset_observations'])
        self.assertEqual(x.report['positive_asset_observations']['hard_refreshed']['vitals']['selected']['after'][1],34)
        x.close.assert_called_once();x.select_owned_character.assert_called_once_with(2,d.CHARACTER)

    def test_budget_rejects_unknown_revive_move_repeat_and_third_resync_before_dispatch(self):
        x=old.session();x.report['self_pet']=True
        for path in (d.REVIVE_PATH,'/api/move','/api/attack','/api/skill/pet-target'):
            with self.assertRaises(AssertionError):d.positive_budget(x,path)
        for path,limit in (('/api/pets/summon',1),(d.POSITIVE_PATH,1),('/api/pets/recall',1),('/api/resync',2)):
            x.report['requests']=[dict(path=path)]*limit
            with self.assertRaises(AssertionError):d.positive_budget(x,path)
        x.report['requests']=[]
        with self.assertRaises(AssertionError):d.positive_once(x,d.REVIVE_PATH,{},'#forbidden')
        x.write.assert_not_called()
        route=Mock();route.request.method='POST';route.request.url=d.ORIGIN+'/api/move'
        x.armed=('x',{},False)
        d.PositiveOwnedSession.guard(x,route)
        route.abort.assert_called_once();self.assertIsNone(x.armed)
        self.assertEqual(x.report['errors'][-1]['type'],'SelfPetBudgetRejected')
        x.deadline=0;x.report['requests']=[];route=Mock();route.request.method='POST';route.request.url=d.ORIGIN+d.POSITIVE_PATH
        d.PositiveOwnedSession.guard(x,route);route.abort.assert_called_once()
        self.assertEqual(x.report['errors'][-1]['type'],'PositiveBudgetExhausted')

    def test_selecting_cleanup_is_once_mutually_exclusive_and_survives_timeout(self):
        cancel='/api/characters/cancel'; logout='/api/logout'
        def session(self_pet=True):
            x=object.__new__(d.PositiveOwnedSession)
            x.report=dict(self_pet=self_pet,requests=[dict(path='/api/login',body={})],errors=[])
            x.deadline=0;x.save=Mock();x.extra_sources=();x.source={}
            return x
        def route(path,body):
            r=Mock();r.request.method='POST';r.request.url=d.ORIGIN+path;r.request.post_data_json=body
            return r
        for first,body in ((cancel,dict(epoch=17)),(logout,{})):
            with self.subTest(first=first),patch('live_owned_session.source_hashes',return_value={}):
                x=session();x.armed=(first,body,False);r=route(first,body)
                x.guard(r)  # Root arms the exact owned selecting/online close.
                r.continue_.assert_called_once();r.abort.assert_not_called()
                self.assertEqual(x.report['requests'][-1],dict(path=first,body=body))
                for path in (cancel,logout,d.POSITIVE_PATH,'/api/pets/summon','/api/resync'):
                    x.armed=(path,{},False);r=route(path,{})
                    x.guard(r);r.abort.assert_called_once();r.continue_.assert_not_called()
                self.assertEqual(len(x.report['requests']),2)
                with patch.object(d.OwnedSession,'wait',return_value='offline') as wait:
                    self.assertEqual(x.wait(bool,timeout=60),'offline')
                    wait.assert_called_once_with(bool,timeout=40)
        with patch('live_owned_session.source_hashes',return_value={}):
            x=session();x.armed=(cancel,dict(epoch=17),False);r=route(cancel,dict(epoch=18))
            x.guard(r);r.abort.assert_called_once();r.continue_.assert_not_called()
            self.assertEqual(len(x.report['requests']),1)  # No relaxation of exact intent/body.
        x=session(False);x.armed=(cancel,dict(epoch=17),False);r=route(cancel,dict(epoch=17))
        x.guard(r);r.abort.assert_called_once()  # Default owner timeout policy stays unchanged.

    def test_baseline_map_age_hash_decoded_raw_and_vitals_fail_with_evidence(self):
        s,_=fixture();x=old.session()
        for change in (lambda q:q['world'].update(map='023'),lambda q:q.update(bridge_ms=s['bridge_ms']+3600001),
                       lambda q:q['world']['player'].update(experience='67300'),
                       lambda q:q['world']['player'].update(cell=[89,113]),
                       lambda q:q['world']['pets']['1:5']['stats'].__setitem__(11,49)):
            bad=deepcopy(s);change(bad)
            with self.assertRaises(AssertionError):d.positive_compare(x,s,bad,'bad',exact_selected=True,self_pet=True)
        bad=deepcopy(s);p=bad['world']['pets']['1:5'];raw=bytearray(d.origin_bytes(p));raw[96]^=1
        p['origin']['record_hex']=raw.hex();p['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
        with self.assertRaisesRegex(AssertionError,'Same-entry'):
            d.positive_compare(x,s,bad,'same_entry',exact_origin=True,self_pet=True)
        self.assertEqual(x.report['positive_asset_observations']['same_entry']['pet_wire_changes'][0]['offsets'],[96])
        bad['epoch']+=1
        with self.assertRaises(AssertionError):d.positive_compare(x,s,bad,'raw96',exact_selected=True,self_pet=True)
        self.assertIn('raw96',x.report['positive_asset_observations'])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();report=dict(source_commit='a'*40,ended_offline=True,normal_close_verified=True,steps=[dict(step='fresh',state=s)])
            rp=root/'r.json';rp.write_text(json.dumps(report));rsha=hashlib.sha256(rp.read_bytes()).hexdigest()
            proofobj=dict(status='verified_slot2_pet18_baseline',report_sha256=rsha,source_commit='a'*40,baseline_step='fresh',
                          baseline_state_sha256=d.positive_digest(s),full_other_assets_verified=True)
            pp=root/'p.json';pp.write_text(json.dumps(proofobj));psha=hashlib.sha256(pp.read_bytes()).hexdigest()
            args=Namespace(baseline_report='r.json',baseline_proof='p.json',baseline_sha256=rsha,baseline_proof_sha256=psha,self_pet=True)
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.positive_reference(args)[0],s)
                args.baseline_sha256='b'*64
                with self.assertRaises(AssertionError):d.positive_reference(args)


    def test_cross_entry_other_pet_packet_fields_opt_in_keeps_original_evidence(self):
        s,_=fixture(True)
        for offset in (96,99):
            with self.subTest(offset=offset):
                current=deepcopy(s);current['epoch']+=1;current['bridge_ms']+=1
                pet=current['world']['pets']['1:1'];raw=bytearray(d.origin_bytes(pet));raw[offset]^=1
                pet['origin']['record_hex']=raw.hex();pet['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
                original=deepcopy((s,current));x=old.session()
                d.positive_compare(x,s,current,'packet_local',before_key='0:0',after_key='0:0',
                                   self_pet=True,allow_cross_entry_packet_fields=True)
                self.assertEqual((s,current),original)
                record=x.report['positive_asset_observations']['packet_local']
                self.assertEqual(record['protected_differences'],[])
                self.assertEqual(record['pet_wire_changes'][0]['offsets'],[offset])
                self.assertEqual(record['pet_wire_changes'][0]['after'],raw.hex())
                self.assertEqual(record['pet_wire_changes'][0]['after_sha256'],hashlib.sha256(raw).hexdigest())

    def test_packet_field_opt_in_does_not_relax_default_same_entry_address_or_decoded(self):
        s,_=fixture(True)
        for name,offset,same,flag,mp in (('default',96,False,False,False),('same',96,True,True,False),
                ('address',1,False,True,False),('protected92',92,False,True,False),
                ('other100',100,False,True,False),('decoded_mp',96,False,True,True)):
            with self.subTest(name=name):
                current=deepcopy(s);current['epoch']+=not same;current['bridge_ms']+=1
                pet=current['world']['pets']['1:1'];raw=bytearray(d.origin_bytes(pet));raw[offset]^=1
                pet['origin']['record_hex']=raw.hex();pet['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
                if mp:pet['stats'][11]-=1
                original=deepcopy((s,current));x=old.session()
                with self.assertRaises((AssertionError,ValueError)):
                    d.positive_compare(x,s,current,name,before_key='0:0',after_key='0:0',
                                       self_pet=True,allow_cross_entry_packet_fields=flag)
                self.assertEqual((s,current),original)
                self.assertEqual(x.report['positive_asset_observations'][name]['pet_wire_changes'][0]['offsets'],[offset])


if __name__=='__main__':unittest.main()
