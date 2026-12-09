"""T1090 synthetic normal-flow composition; no browser/network/process calls."""
import _paths
from copy import copy,deepcopy
from pathlib import Path
from argparse import Namespace
import contextlib,hashlib,io,itertools,json,struct,tempfile,unittest
from unittest.mock import Mock,patch,call
import test_pet_positive_live_driver as old
from pet_positive_skill import profile,self_profile,other_profile

d=old.d

def fixture():
    s,_=old.fixture();s['world']['map']='057'
    s['world']['player']['cell']=[88,113]
    for a in s['latest']:a.update(cell=[88,113],target=[88,113])
    life=d.PetLifecycle(s['epoch']);packets=[b'\x66']
    for k,p in s['world']['pets'].items():
        raw=bytearray(d.origin_bytes(p))
        if k=='1:1':struct.pack_into('<H',raw,35,20)
        packets.append(b'\x67'+raw);life.apply(packets[-1],s['epoch'],len(packets)-1)
    s['world']['pets']=d._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
    return s,old.rows(*packets,epoch=s['epoch'])

def caps(s):
    caster={k:s['world']['pets']['0:0'][k] for k in ('slot','generation','resource','level')}
    target=s['world']['pets']['0:1'];t=dict(kind=1,id=s['world']['player']['entity_id'],entry_generation=s['entry_generation'],
        **{k:target[k] for k in ('generation','resource','level')})
    s['pet_positive_capabilities']=dict(casters=[dict(caster=caster,profile=profile(caster),cooldown_until=0)],
        self_casters=[dict(caster=caster,profile=self_profile(caster),cooldown_until=0)],
        other_pet_casters=[dict(caster=caster,profile=other_profile(caster),cooldown_until=0,targets=[t])])

def transfer(before,prefix,pocket,slot,*,summon=True,reject=False,synergy=False):
    life=d.preparation_lifecycle(before,prefix);p=before['world']['pets'][f'1:{pocket}' if summon else f'0:{slot}']
    if reject:packets=[bytes((0x90,pocket))]
    elif summon:
        packets=[bytes((0x8f,pocket,slot)),struct.pack('<BB14HB',0xbc,slot,*p['stats'],p['synergy'])]
        if synergy:
            caster=before['world']['pets']['0:0'];stats=deepcopy(caster['stats']);stats[4]+=1
            packets.append(struct.pack('<BB14HB',0xbc,0,*stats,1))
    else:
        raw=bytearray(d.origin_bytes(p));raw[:2]=bytes((1,pocket));struct.pack_into('<14H',raw,62,*p['stats']);raw[100]=p['synergy']
        packets=[bytes((0x53,slot)),struct.pack('<BBB3I',0x8e,slot,pocket,*p['equipment_durations']),b'\x67'+raw]
    tracker=d.PetSummon('rid',pocket,slot,life) if summon else d.PetRecall('rid',slot,life)
    changed=copy(life);after=deepcopy(before)
    for packet in packets:
        prior=copy(changed);seq=changed.snapshot()['last_sequence']+1;changed.apply(packet,before['epoch'],seq)
        status=tracker.observe(packet,prior,changed,before['epoch'],seq)
        k='zone:receive:'+str(packet[0]);after['packet_counts'][k]=after['packet_counts'].get(k,0)+1
    after['world']['pets']=d._rows(changed.snapshot()['records']);after['world']['pet_roster_revision']=changed.snapshot()['revision']
    after['world']['pet_operation']=dict(tracker.public(),status=status)
    k='zone:send:'+str(0x8d if summon else 0x8c);after['packet_counts'][k]=after['packet_counts'].get(k,0)+1
    if not reject:
        after['latest']=[a for a in after['latest'] if a['slot']!=slot+1]
        if summon:
            p=after['world']['pets'][f'0:{slot}'];after['latest'].append(dict(after['latest'][0],slot=slot+1,generation=p['generation']))
    after['bridge_ms']+=2
    rows=[dict(r,received_ms=before['bridge_ms']+1) for r in old.rows(*packets,epoch=before['epoch'])]
    body=dict(epoch=before['epoch'],active_slot=slot,expected_source=before['world']['pets'][f'1:{pocket}' if summon else f'0:{slot}'])
    if summon:body.update(pocket_slot=pocket,expected_target=None)
    proof=d.positive_lifecycle(before,after,body,'rid',life,rows,summon=summon,pocket_slot=pocket,active_slot=slot)
    return after,rows,proof

def prepared(synergy=False):
    initial,prefix=fixture();first,a,_=transfer(initial,prefix,5,0)
    both,b,proof=transfer(first,prefix+a,1,1,synergy=synergy);caps(both)
    return initial,prefix,first,a,both,b,proof

def channels(s,result=1,mp_slot=0):
    return [struct.pack('<BBBH',0xbd,mp_slot,11,s['world']['pets'][f'0:{mp_slot}']['stats'][11]-16),
            struct.pack('<BHBHH',0x99,(1<<10)|s['world']['player']['entity_id'],result,18,0)]

class OtherLiveTests(unittest.TestCase):
    def test_cli_three_modes_and_forbidden_mix(self):
        args=['--positive18','--gateway-pid','1','--output','var/x','--baseline-report','r','--baseline-sha256','a'*64,
              '--baseline-proof','p','--baseline-proof-sha256','b'*64]
        self.assertFalse(d.positive_arguments(args).other_pet)
        self.assertTrue(d.positive_arguments(args+['--other-pet']).other_pet)
        for flags in (['--other-pet','--self-pet'],['--other-pet','--revive-first']):
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):d.positive_arguments(args+flags)
        for kwargs in (dict(other_pet=True,self_pet=True),dict(other_pet=True,revive=True)):
            x=old.session()
            with self.assertRaises(AssertionError):d.positive_run(x,Mock(),{},**kwargs)
            x.page.goto.assert_not_called()
        owner,_=old.fixture(active=True)
        owner['pet_positive_capabilities']['self_casters']=[];owner['pet_positive_capabilities']['other_pet_casters']=[]
        self.assertEqual(d.positive_intent(owner)['target']['kind'],3)

    def test_fixed_two_pets_capability_generation_and_caster_target_distance(self):
        *_,s,rows,proof=prepared();body=d.positive_intent(s,other_pet=True)
        self.assertEqual(set(body['target']),{'kind','id','entry_generation','generation','resource','level'})
        self.assertEqual((body['target']['kind'],body['target']['resource'],body['target']['level']),(1,208,20))
        s['latest'][0].update(cell=[200,200],target=[200,200])
        self.assertEqual(d.positive_intent(s,other_pet=True),body) # owner distance is irrelevant
        for mutate in (lambda q:q['latest'][2].update(cell=[97,113],target=[97,113]),
                       lambda q:q['latest'][2].update(generation=999),
                       lambda q:q['world']['pets']['0:1'].update(hp=0),
                       lambda q:q['pet_positive_capabilities'].pop('other_pet_casters'),
                       lambda q:q['pet_positive_capabilities']['other_pet_casters'][0].update(targets=[]),
                       lambda q:q['pet_positive_capabilities']['other_pet_casters'][0]['targets'][0].update(generation=True),
                       lambda q:q['pet_positive_capabilities']['other_pet_casters'][0]['targets'][0].update(kind=True)):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):d.positive_intent(bad,other_pet=True)
        fresh,_=fixture();fresh['world']['pets']['1:1']['resource']=269
        with self.assertRaises(AssertionError):d.positive_scope(fresh,other_pet=True)

    def test_two_evidence_orders_wrong_pet_mp_wrong_alarm_and_target_retirement(self):
        *_,s,_,_=prepared();body=d.positive_intent(s,other_pet=True);mp,ack=channels(s)
        def prove(packets):return d.positive_proof(s,body,'rid',old.rows(*packets,epoch=s['epoch']),other_pet=True)['replayed']
        for pair in itertools.permutations([mp,ack]):self.assertEqual(prove(pair)['status'],'result_observed')
        for packets in ([ack],[mp],channels(s,mp_slot=1),[struct.pack('<BBBH',0xbd,3,11,0),ack],
                        [mp,struct.pack('<BHBHH',0x99,s['world']['player']['entity_id'],1,18,0)],
                        [bytes((0x53,1)),mp,ack]):
            self.assertEqual(prove(packets)['status'],'unconfirmed')
        for code,wanted in ((0,'failed'),(2,'rejected'),(14,'resisted')):
            pair=channels(s,code);p=prove(pair if code==14 else pair[1:])
            self.assertEqual(p['status'],wanted);self.assertFalse(p['effect_observed'])
        bad=deepcopy(body);bad['target']['generation']+=1
        with self.assertRaises(AssertionError):d.positive_proof(s,bad,'rid',[],other_pet=True)

    def test_actual_write_mp_reconstruction_for_other_and_exact_receipt(self):
        *_,s,_,_=prepared();body=d.positive_intent(s,other_pet=True);stamp=s['bridge_ms']
        natural=struct.pack('<BBBH',0xbd,0,11,52);debit=struct.pack('<BBBH',0xbd,0,11,36);ack=channels(s)[1]
        rows=[dict(r,received_ms=stamp+i) for i,r in zip((1,3,4),old.rows(natural,debit,ack,epoch=s['epoch']))]
        initial=dict(epoch=s['epoch'],write_started_ms=stamp+2,expected=dict(mp=52))
        proof=d.positive_proof(s,body,'rid',rows,initial,other_pet=True)
        op=dict(proof['replayed'],epoch=s['epoch'],started_ms=stamp,write_started_ms=stamp+2,cooldown_until=stamp+5002)
        self.assertEqual(d.positive_verify(op,body,'rid',proof,other_pet=True),'result_observed')
        missing=d.positive_proof(s,body,'rid',rows[1:],op,other_pet=True)
        self.assertEqual(d.positive_verify(op,body,'rid',missing,other_pet=True),'unconfirmed')
        for key,value in (('kind','pet_positive_self'),('effect_observed',True)):
            bad=dict(op,**{key:value})
            with self.assertRaises(AssertionError):d.positive_verify(bad,body,'rid',proof,other_pet=True)

    def test_conversion_recalculation_is_raw_proved_and_nonparticipants_strict(self):
        initial,prefix,first,a,both,b,proof=prepared(synergy=True);x=old.session()
        d.positive_other_compare(x,first,both,'summoned',lifecycle=proof)
        self.assertTrue(x.report['positive_asset_observations']['summoned']['full_differences'])
        for mutate in (lambda s:s['world']['pets']['1:0']['stats'].__setitem__(11,1),
                       lambda s:s['world']['player'].update(gold=1),
                       lambda s:s['world']['pets']['0:1'].update(name='replaced'),
                       lambda s:s['world']['pets']['0:1']['stats'].__setitem__(4,999)):
            bad=deepcopy(both);mutate(bad)
            with self.assertRaises(AssertionError):d.positive_other_compare(x,first,bad,'bad',lifecycle=proof)
        body=dict(epoch=first['epoch'],pocket_slot=1,active_slot=1,expected_source=first['world']['pets']['1:1'],expected_target=None)
        with self.assertRaises(AssertionError):
            d.positive_lifecycle(first,both,body,'rid',d.preparation_lifecycle(first,prefix+a),b[:-1],summon=True,pocket_slot=1,active_slot=1)

    def test_cross_entry_only96_99_and_no_vital_rollback(self):
        before,_=fixture();after=deepcopy(before);after['epoch']+=1;x=old.session()
        def raw_change(s,offset):
            p=s['world']['pets']['1:1'];raw=bytearray(d.origin_bytes(p));raw[offset]^=1
            p['origin']['record_hex']=raw.hex();p['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
        raw_change(after,96);d.positive_other_compare(x,before,after,'permitted')
        self.assertEqual(x.report['positive_asset_observations']['permitted']['pet_wire_changes'][0]['offsets'],[96])
        for offset in (0,1,92,95,100,119):
            bad=deepcopy(before);bad['epoch']+=1;raw_change(bad,offset)
            with self.assertRaises((AssertionError,ValueError)):d.positive_other_compare(x,before,bad,'bad')
        same=deepcopy(after);same['epoch']=before['epoch']
        with self.assertRaises(AssertionError):d.positive_other_compare(x,before,same,'same')
        bad=deepcopy(before);bad['epoch']+=1;bad['world']['pets']['1:5']['stats'][11]-=1
        with self.assertRaises(AssertionError):d.positive_other_compare(x,before,bad,'debt')

    def test_budget_per_slot_no_repeat_unknown_or_second_close(self):
        x=old.session();x.report['other_pet']=True
        for path in (d.REVIVE_PATH,'/api/move','/api/attack'):
            with self.assertRaises(AssertionError):d.positive_budget(x,path)
        for path in ('/api/pets/summon','/api/pets/recall'):
            x.report['requests']=[dict(path=path,body={'active_slot':0}),dict(path=path,body={'active_slot':1})]
            with self.assertRaises(AssertionError):d.positive_budget(x,path)
        x.report['requests']=[dict(path='/api/resync')]
        with self.assertRaises(AssertionError):d.positive_budget(x,'/api/resync')
        x.report['requests']=[]
        for slot in (0,1):d.positive_once(x,'/api/pets/summon',dict(active_slot=slot),'#summon')
        with self.assertRaises(AssertionError):d.positive_once(x,'/api/pets/summon',dict(active_slot=0),'#summon')
        for close in ('/api/logout','/api/characters/cancel'):
            x.report['requests']=[dict(path=close)]
            for path in ('/api/logout','/api/characters/cancel',d.POSITIVE_PATH):
                with self.assertRaises(AssertionError):d.positive_budget(x,path)

        owned=object.__new__(d.PositiveOwnedSession)
        owned.report=dict(other_pet=True,requests=[],errors=[]);owned.deadline=0
        owned.save=Mock();owned.extra_sources=();owned.source={}
        owned.armed=('/api/characters/cancel',dict(epoch=17),False)
        route=Mock();route.request.method='POST';route.request.url=d.ORIGIN+'/api/characters/cancel'
        route.request.post_data_json=dict(epoch=17)
        with patch('live_owned_session.source_hashes',return_value={}):owned.guard(route)
        route.continue_.assert_called_once();route.abort.assert_not_called()
        later=Mock();later.request.method='POST';later.request.url=d.ORIGIN+'/api/logout'
        owned.guard(later);later.abort.assert_called_once();later.continue_.assert_not_called()

    def run_flow(self,code=1,reject=None):
        initial,prefix=fixture();first,a,pa=transfer(initial,prefix,5,0,reject=reject==0)
        waits=[initial,first];raws=[prefix,a];snap={'before_summon':initial}
        if reject!=0:
            both,b,pb=transfer(first,prefix+a,1,1,reject=reject==1);waits.append(both);raws += [prefix+a,b]
            snap['before_summon_target']=first
            if reject!=1:
                caps(both);body=d.positive_intent(both,other_pet=True);stamp=both['bridge_ms']
                packets=channels(both,code);packets=packets if code in (1,14) else packets[1:]
                castrows=[dict(r,received_ms=stamp+3+i) for i,r in enumerate(old.rows(*packets,epoch=both['epoch']))]
                pure=d.positive_proof(both,body,'rid',castrows,other_pet=True)['replayed']
                life=d.preparation_lifecycle(both,prefix+a+b);cast=deepcopy(both)
                if code in (1,14):life.apply(packets[0],both['epoch'],life.snapshot()['last_sequence']+1)
                cast['world']['pets']=d._rows(life.snapshot()['records']);cast['world']['pet_roster_revision']=life.snapshot()['revision']
                cast['bridge_ms']=stamp+6;cast['packet_counts']['zone:send:152']=1
                cast['pet_positive_operation']=dict(pure,epoch=cast['epoch'],started_ms=stamp+1,write_started_ms=stamp+2,cooldown_until=stamp+5002)
                whole=prefix+a+b+castrows;waits += [cast,cast];raws += [castrows,whole];snap['before_cast']=both
                if code!=3:
                    target,c,pc=transfer(cast,whole,1,1,summon=False)
                    final,e,pe=transfer(target,whole+c,5,0,summon=False)
                    recovered=deepcopy(final);recovered['epoch']+=1;recovered['bridge_ms']+=100
                    recovered['packet_counts']={'zone:send:100':1,'zone:send:105':1}
                    waits += [target,final,recovered];raws += [whole,c,whole+c,e]
                    snap.update(before_recall_target=cast,before_recall=target)
        x=old.session();x.wait.side_effect=waits;x.state.return_value=both if reject!=0 else first
        x.snapshot.side_effect=lambda label,state=None:state if state is not None else snap[label]
        def write(path,body,*args,**kwargs):x.report['requests'].append(dict(path=path,body=dict(body,request_id='rid')))
        x.write.side_effect=write
        with tempfile.NamedTemporaryFile() as raw,patch.object(d,'read_rows',side_effect=raws),patch.object(d,'positive_revive',side_effect=AssertionError('no revival')):
            d.positive_run(x,Path(raw.name),initial,other_pet=True)
        return x

    def test_complete_ui_two_summons_one_cast_two_first_empty_recalls_recovery(self):
        for code,wanted in ((1,'result_observed'),(0,'failed'),(14,'resisted')):
            with self.subTest(code=code):
                x=self.run_flow(code);self.assertEqual(x.report['actual_outcome'],wanted)
                req=x.report['requests'];self.assertEqual([q['path'] for q in req],['/api/pets/summon']*2+[d.POSITIVE_PATH]+['/api/pets/recall']*2+['/api/resync'])
                self.assertEqual([q['body']['active_slot'] for q in req if q['path']=='/api/pets/recall'],[1,0])
                self.assertEqual([p['receipt']['pocket_slot'] for p in x.report['recall_proofs']],[1,5])
                self.assertTrue(x.report['cancel_zero_POST']);self.assertTrue(x.report['hard_refresh_zero_POST'])
                self.assertIn(call('#pet-positive-other-target'),x.page.locator.call_args_list)
                x.close.assert_called_once()

    def test_rejection_partial_layout_and_unknown_do_not_add_business(self):
        for reject in (0,1):
            x=self.run_flow(reject=reject)
            self.assertEqual([q['path'] for q in x.report['requests']],['/api/pets/summon']*(reject+1))
            self.assertEqual(x.report['actual_outcome'],'not_attempted_summon_level_rejected');x.close.assert_called_once()
        x=self.run_flow(3);self.assertEqual(x.report['actual_outcome'],'unconfirmed')
        self.assertEqual([q['path'] for q in x.report['requests']],['/api/pets/summon']*2+[d.POSITIVE_PATH]);x.close.assert_called_once()


class OtherLiveReviewTests(unittest.TestCase):
    def window(self, values, *, receipt_mp=True, snapshot_index=None):
        initial,prefix,first,a,before,b,_=prepared();body=d.positive_intent(before,other_pet=True)
        stamp=before['bridge_ms']; packets=[]
        for value in values: packets.append(struct.pack('<BBBH',0xbd,0,11,value))
        rows=[dict(r,received_ms=stamp+3+i) for i,r in enumerate(old.rows(*packets,epoch=before['epoch']))]
        receipt=dict(epoch=before['epoch'],caster=body['caster'],write_started_ms=stamp+2,
                     expected=dict(mp=50),mp_observed=receipt_mp,status='result_observed' if receipt_mp else 'failed')
        life=d.preparation_lifecycle(before,prefix+a+b)
        count=len(packets) if snapshot_index is None else snapshot_index
        for packet in packets[:count]: life.apply(packet,before['epoch'],life.snapshot()['last_sequence']+1)
        after=deepcopy(before);after['bridge_ms']=stamp+2+count
        after['world']['pets']=d._rows(life.snapshot()['records']);after['world']['pet_roster_revision']=life.snapshot()['revision']
        return before,after,rows,receipt

    def test_post_terminal_extra_debit_survives_regen_and_stops_asset_comparison(self):
        # The success receipt is frozen at50->34; later drops are separate loss.
        for values in ([34,0],[34,50,34],[34,0,34]):
            before,after,rows,receipt=self.window(values)
            x=old.session()
            with self.assertRaisesRegex(AssertionError,'Unexplained caster MP'):
                d.positive_other_compare(x,before,after,'late',cast=True,cast_rows=rows,cast_receipt=receipt)
            audit=x.report['positive_asset_observations']['late']['caster_mp_window']
            self.assertTrue(any(z['reason']=='unexplained_caster_mp_debit' for z in audit['anomalies']))
            self.assertEqual(receipt['status'],'result_observed')

    def test_natural_mp_growth_and_unique_cost_remain_allowed_with_snapshot_bound(self):
        before,after,rows,receipt=self.window([55,39,42])
        receipt['write_started_ms']=before['bridge_ms']+3;receipt['expected']['mp']=55
        x=old.session();d.positive_other_compare(x,before,after,'natural',cast=True,cast_rows=rows,cast_receipt=receipt)
        self.assertEqual(x.report['positive_asset_observations']['natural']['caster_mp_window']['anomalies'],[])
        # RX read after snapshot is retained but does not belong to that snapshot.
        before,after,rows,receipt=self.window([34,0],snapshot_index=1)
        self.assertEqual(d.positive_other_mp_window(before,after,rows,receipt)['anomalies'],[])

    def test_missing_packet_prewrite_drop_and_unobserved_terminal_cost_are_anomalies(self):
        before,after,rows,receipt=self.window([34])
        self.assertTrue(d.positive_other_mp_window(before,after,[],receipt)['anomalies'])
        receipt['write_started_ms']=rows[0]['received_ms'];receipt['expected']['mp']=34
        self.assertTrue(d.positive_other_mp_window(before,after,rows,receipt)['anomalies'])
        before,after,rows,receipt=self.window([34],receipt_mp=False)
        audit=d.positive_other_mp_window(before,after,rows,receipt)
        self.assertTrue(any(z['reason']=='debit_not_observed_by_frozen_receipt' for z in audit['anomalies']))
        with self.assertRaisesRegex(AssertionError,'Complete cast MP window'):
            d.positive_other_compare(old.session(),before,after,'missing',cast=True)

    def test_exact_owner_tracked_6e_death_invalidates_pending_but_not_terminal(self):
        *_,s,_,_=prepared();body=d.positive_intent(s,other_pet=True);mp,ack=channels(s)
        owner=body['target']['id']
        def state(slot,entity=owner,status=1):
            return bytes((0x6e,))+struct.pack('<H',slot<<13|entity)+bytes((status,88,113,0,0,0,0,0))
        def replay(packets):return d.positive_proof(s,body,'rid',old.rows(*packets,epoch=s['epoch']),other_pet=True)['replayed']
        for slot in (0,1):
            self.assertEqual(replay([state(slot),mp,ack])['status'],'unconfirmed')
            self.assertEqual(replay([mp,ack,state(slot)])['status'],'result_observed')
        for packet in (state(2),state(4),state(1,entity=owner+1),state(1,status=0)):
            self.assertEqual(replay([packet,mp,ack])['status'],'result_observed')
        with self.assertRaisesRegex(AssertionError,'Malformed original6E'):
            replay([b'\x6e',mp,ack])

if __name__=='__main__':unittest.main()
