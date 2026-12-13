"""T1021 offline synthetic growth/18 proofs, using archived public slot2 rows.
No live browser, HTTP, credentials, process, SQL, or cache actions.
"""
import _paths
import ast
from copy import copy, deepcopy
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
from argparse import Namespace
from test_pet_target_live_driver import d, rows as untimed_rows
from pet_positive_skill import profile
from pet_view import PetView


def rows(*packets, epoch=10):
    # Explicit synthetic clock; production helpers reject missing RX clocks.
    return [dict(r,received_ms=0) for r in untimed_rows(*packets,epoch=epoch)]


def fixture(*, active=False, dead=False):
    r=json.loads(gzip.decompress((d.ROOT/'docs/evidence/t1015-slot2-observe01/report.json.gz').read_bytes()))
    s=deepcopy(next(z['state'] for z in r['steps'] if z['state'].get('world') and z['state'].get('ready')))
    s['world']['player']['level']=20
    s['world']['player']['experience']='65136'
    s['entry_generation']=71
    packets=[b'\x66']
    for key,p in s['world']['pets'].items():
        raw=bytearray(d.origin_bytes(p))
        if p['resource'] == 208: struct.pack_into('<H',raw,35,19)
        if key == '1:5':
            raw[30]=1 if dead else 0
            struct.pack_into('<H',raw,82,0 if dead else 50)
            struct.pack_into('<H',raw,84,50)
        packets.append(b'\x67'+raw)
    life=d.PetLifecycle(s['epoch'])
    for seq,packet in enumerate(packets[1:],1): life.apply(packet,s['epoch'],seq)
    s['world']['pets']=d._rows(life.snapshot()['records']); s['world']['pet_roster_revision']=life.snapshot()['revision']
    s['world']['skill_effects']=dict(epoch=s['epoch'],kind=3,entity=s['world']['player']['entity_id'],complete=True,effects=[],known_absent=[])
    s['world']['player']['effects']=[]
    prefix=rows(*packets,epoch=s['epoch'])
    if active:
        s,new=transfer(s,life,summon=True)
        prefix+=new
        c={k:s['world']['pets']['0:0'][k] for k in ('slot','generation','resource','level')}
        s['pet_positive_capabilities']=dict(casters=[dict(caster=c,profile=profile(c),cooldown_until=0)])
    return s,prefix


def transfer(before,life,*,summon=True,reject=False,recall_bc=False):
    pet=before['world']['pets']['1:5' if summon else '0:0']
    if reject: packets=[b'\x90\x05']
    elif summon: packets=[b'\x8f\x05\x00',struct.pack('<BB14HB',0xbc,0,*pet['stats'],pet['synergy'])]
    else:
        raw=bytearray(d.origin_bytes(pet));raw[:2]=b'\x01\x05';struct.pack_into('<14H',raw,62,*pet['stats'])
        packets=[b'\x53\x00',struct.pack('<BBB3I',0x8e,0,5,*pet['equipment_durations']),b'\x67'+raw]
    if recall_bc:
        packets.insert(0,struct.pack('<BB14HB',0xbc,0,*pet['stats'],pet['synergy']))
    tracker=d.PetSummon('rid',5,0,life) if summon else d.PetRecall('rid',0,life)
    after=deepcopy(before);life=copy(life)
    for packet in packets:
        prior=copy(life);seq=life.snapshot()['last_sequence']+1;life.apply(packet,before['epoch'],seq)
        outcome=tracker.observe(packet,prior,life,before['epoch'],seq)
    for packet in packets:
        key='zone:receive:'+str(packet[0]);after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
    after['world']['pets']=d._rows(life.snapshot()['records']);after['world']['pet_roster_revision']=life.snapshot()['revision']
    after['world']['pet_operation']=dict(tracker.public(),status=outcome)
    opcode='zone:send:'+str(0x8d if summon else 0x8c)
    after['packet_counts'][opcode]=after['packet_counts'].get(opcode,0)+1
    after['latest']=[m for m in after['latest'] if m['slot'] != 1]
    if summon and not reject:
        owner=after['latest'][0]
        after['latest'].append(dict(slot=1,generation=after['world']['pets']['0:0']['generation'],cell=owner['cell'],target=owner['cell'],position_valid=True))
    after['bridge_ms']=before['bridge_ms']+2
    return after,[dict(r,received_ms=before['bridge_ms']+1) for r in rows(*packets,epoch=before['epoch'])]


def channels(s,code=1):
    owner=s['world']['player']['entity_id'];mp=s['world']['pets']['0:0']['stats'][11]
    return [struct.pack('<BBBH',0xbd,0,11,mp-16),struct.pack('<BHBHH',0x99,(3<<10)|owner,code,18,0),
            struct.pack('<BBHBBBB',0x45,3,owner,0,1,18,5)]


def session():
    x=Mock();x.report=dict(requests=[],errors=[])
    return x


class PositiveLiveTests(unittest.TestCase):
    def test_default_all_original_function_class_asts_unchanged(self):
        old=subprocess.check_output(['git','show','67b58db3708014ad80c558956482ef18725f3da2:tests/browser/test_pet_target_live.py'],cwd=d.ROOT,text=True)
        current=Path(d.__file__).read_text()
        definitions=lambda text:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        a,b=definitions(old),definitions(current)
        # T1081 actual763 authorizes only this earlier helper's clock boundary fix.
        a.pop('preparation_lifecycle')
        self.assertTrue(a);self.assertEqual(a,{k:b[k] for k in a})

    def test_grown_baseline_freezes_owner_and_both208_without_old_constants(self):
        s,_=fixture();d.positive_scope(s);x=session()
        d.positive_compare(x,s,deepcopy(s),'same',exact_selected=True)
        for field in ('level','experience'):
            bad=deepcopy(s);bad['world']['player'][field]=19 if field == 'level' else '65135'
            with self.assertRaises(AssertionError):d.positive_compare(x,s,bad,field)
        bad=deepcopy(s);bad['world']['pets']['1:1']['experience']='999999'
        with self.assertRaises(AssertionError):d.positive_compare(x,s,bad,'208')
        bad=deepcopy(s);bad['world']['player']['level']=19
        with self.assertRaises(AssertionError):d.positive_scope(bad)

    def test_baseline_unused278_raw_and_mp_cannot_silently_regress(self):
        s,_=fixture();bad=deepcopy(s);bad['world']['pets']['1:5']['stats'][11]-=1
        with self.assertRaises(AssertionError):d.positive_compare(session(),s,bad,'mp',exact_selected=True)
        bad=deepcopy(s);bad['world']['player']['stats'][10]-=1;bad['world']['player']['hp']-=1
        with self.assertRaises(AssertionError):d.positive_compare(session(),s,bad,'owner',exact_selected=True)

    def test_alive_never_repeats_revive_even_when_flag_true(self):
        s,_=fixture();x=session()
        self.assertIs(d.positive_revive(x,s,None,allowed=True),s)
        x.write.assert_not_called();x.page.locator.assert_not_called()
        dead,_=fixture(dead=True)
        with self.assertRaises(AssertionError):d.positive_revive(x,dead,None,allowed=False)
        x.write.assert_not_called()

    def test_intent_fixed_self_top_entry_and_current_effects(self):
        s,_=fixture(active=True);body=d.positive_intent(s)
        self.assertEqual(body['target'],dict(kind=3,id=s['world']['player']['entity_id'],entry_generation=71))
        self.assertEqual(body['expected'],dict(skill=18,level=3,mp_cost=16))
        for mutate in (lambda q:q.update(entry_generation=True),lambda q:q['world']['pets']['0:0']['stats'].__setitem__(11,15),
                       lambda q:q['world']['skill_effects']['effects'].append(dict(skill=18,effect=5)),
                       lambda q:q['latest'][1].update(target=[0,0])):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):d.positive_intent(bad)

    def test_six_orders_and_end_before_mp_do_not_reopen_effect(self):
        s,_=fixture(active=True);body=d.positive_intent(s)
        for order in itertools.permutations(channels(s)):
            proof=d.positive_proof(s,body,'rid',rows(*order,epoch=s['epoch']))
            self.assertEqual(proof['replayed']['status'],'confirmed')
            op=dict(proof['replayed'],epoch=s['epoch'],started_ms=1,write_started_ms=2,cooldown_until=5002)
            self.assertEqual(d.positive_verify(op,body,'rid',proof),'confirmed')
        mp,alarm,start=channels(s);end=bytearray(start);end[4]=1;end[6]=7
        proof=d.positive_proof(s,body,'rid',rows(start,alarm,bytes(end),mp,epoch=s['epoch']))
        self.assertEqual(proof['replayed']['status'],'confirmed')
        self.assertTrue(proof['replayed']['effect_observed'])
        self.assertEqual(s['world']['skill_effects']['effects'],[])

    def test_fail_resist_reject_unknown_and_missing_evidence_are_not_success(self):
        s,_=fixture(active=True);body=d.positive_intent(s)
        for code,outcome in ((0,'failed'),(2,'rejected'),(14,'resisted'),(3,'unconfirmed')):
            mp,alarm,start=channels(s,code)
            packets=[mp,alarm] if code == 14 else [alarm]
            proof=d.positive_proof(s,body,'rid',rows(*packets,epoch=s['epoch']))
            self.assertEqual(proof['replayed']['status'],outcome)
        mp,alarm,start=channels(s)
        self.assertEqual(d.positive_proof(s,body,'rid',rows(mp,alarm,epoch=s['epoch']))['replayed']['status'],'unconfirmed')
        owner_mp=struct.pack('<BBBH',0xbd,3,11,34)
        self.assertEqual(d.positive_proof(s,body,'rid',rows(owner_mp,alarm,start,epoch=s['epoch']))['replayed']['status'],'unconfirmed')

    def test_one_shot_failed_transport_and_unknown_do_not_retry(self):
        x=session();x.write.side_effect=RuntimeError('synthetic transport')
        with self.assertRaises(RuntimeError):d.positive_once(x,d.POSITIVE_PATH,{},'#pet-positive-confirm')
        with self.assertRaises(AssertionError):d.positive_once(x,d.POSITIVE_PATH,{},'#pet-positive-confirm')
        self.assertEqual(x.write.call_count,1)

    def test_raw_lifecycle_summon_reject_and_recall(self):
        s,prefix=fixture();life=d.preparation_lifecycle(s,prefix)
        for reject in (False,True):
            after,packets=transfer(s,life,reject=reject)
            body=dict(epoch=s['epoch'],pocket_slot=5,active_slot=0,expected_source=s['world']['pets']['1:5'],expected_target=None)
            proof=d.positive_lifecycle(s,after,body,'rid',copy(life),packets,summon=True)
            self.assertEqual(proof['receipt']['status'],'rejected' if reject else 'confirmed')
            with self.assertRaises((AssertionError,ValueError)):
                d.positive_lifecycle(s,after,body,'rid',copy(life),packets+packets,summon=True)
            if not reject:
                current=d.preparation_lifecycle(after,prefix+packets)
                final,recall=transfer(after,current,summon=False)
                proof=d.positive_lifecycle(after,final,dict(epoch=after['epoch'],active_slot=0,expected_source=after['world']['pets']['0:0']),
                                         'rid',current,recall,summon=False)
                self.assertEqual(proof['receipt']['pocket_slot'],5)

    def test_90_run_stops_zero_cast_and_closes_normally(self):
        s,prefix=fixture();life=d.preparation_lifecycle(s,prefix);after,packets=transfer(s,life,reject=True)
        x=session();x.wait.side_effect=[s,after]
        x.snapshot.side_effect=lambda label,state=None:state if state is not None else s
        with tempfile.NamedTemporaryFile() as raw:
            path=Path(raw.name);path.write_text('')
            def once(x,path_arg,body,selector):
                x.report['requests'].append(dict(path=path_arg,body=dict(body,request_id='rid')))
            with patch.object(d,'read_rows',side_effect=[prefix,packets]),patch.object(d,'positive_once',side_effect=once):
                d.positive_run(x,path,s)
        self.assertEqual(x.report['actual_outcome'],'not_attempted_summon_level_rejected')
        self.assertEqual([q['path'] for q in x.report['requests']],['/api/pets/summon'])
        x.close.assert_called_once()

    def test_root_reference_sha_and_unique_step_binding(self):
        s,_=fixture();commit='a'*40
        report=dict(source_commit=commit,ended_offline=True,normal_close_verified=True,steps=[dict(step='recovery',state=s)])
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve();rp=root/'report.json';pp=root/'proof.json';rp.write_text(json.dumps(report))
            sha=hashlib.sha256(rp.read_bytes()).hexdigest()
            proof=dict(status='verified_slot2_pet18_baseline',report_sha256=sha,source_commit=commit,baseline_step='recovery',
                       baseline_state_sha256=d.positive_digest(s),full_other_assets_verified=True)
            pp.write_text(json.dumps(proof))
            args=Namespace(baseline_report='report.json',baseline_proof='proof.json',baseline_sha256=sha,baseline_proof_sha256=hashlib.sha256(pp.read_bytes()).hexdigest())
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.positive_reference(args)[0],s)
                args.baseline_sha256='0'*64
                with self.assertRaises(AssertionError):d.positive_reference(args)


    def test_revival_one_scroll_requires_actual_new67_and_no_revival_on_old_origin(self):
        before,_=fixture(dead=True);pet=before['world']['pets']['1:5'];item=before['world']['inventory']['pocket']['2']
        after=deepcopy(before);after['world']['pets']['1:5']=d.revived_projection(pet)
        after['world']['inventory']['pocket']['2']['count']-=1
        after['pet_revive_scroll_operation']=dict(kind='pet_revive_scroll',request_id='rid',epoch=before['epoch'],item_slot=2,pocket_slot=5,
             source_generation=pet['generation'],item_count_before=item['count'],gold_before=before['world']['player']['gold'],status='confirmed')
        for opcode,direction in ((0xc3,'send'),(0xa4,'receive'),(0x85,'receive')):
            key='zone:'+direction+':'+str(opcode);after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
        packet85=b'\x85\x02\x01'+struct.pack('<HHBBIBB',8115,item['count']-1,0,0,0,0,0)
        packets=rows(b'\xa4\x05',packet85,epoch=before['epoch'])
        fresh=deepcopy(after);fresh['epoch']+=1;fresh['bridge_ms']+=1000
        fresh['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        raw=bytearray(d.origin_bytes(pet));raw[30]=0;struct.pack_into('<14H',raw,62,*after['world']['pets']['1:5']['stats'])
        fresh['world']['pets']['1:5']=d._rows({'1:5':dict(generation=100,projection=PetView.from_packet(b'\x67'+raw).public())})['1:5']
        def run(proofrows):
            x=session();x.wait.return_value=after
            x.snapshot.side_effect=lambda label,state=None:before if state is None else state
            def write(path,body,*args,**kwargs):x.report['requests'].append(dict(path=path,body=dict(body,request_id='rid')))
            x.write.side_effect=write
            with patch.object(d,'positive_resync',return_value=fresh),patch.object(d,'read_rows',side_effect=[packets,proofrows]):
                result=d.positive_revive(x,before,Mock(),allowed=True)
            return result,x
        result,x=run(rows(b'\x67'+raw,epoch=fresh['epoch']))
        self.assertEqual(result,fresh);self.assertEqual(len(x.report['requests']),1)
        self.assertEqual(x.report['requests'][0]['path'],d.REVIVE_PATH)
        with self.assertRaises(AssertionError):run([])
        with self.assertRaises(AssertionError):d.positive_scope(after)

    def test_full_synthetic_normal_cast_refresh_recall_and_reentry(self):
        before,prefix=fixture();life=d.preparation_lifecycle(before,prefix)
        active,summon=transfer(before,life)
        c={k:active['world']['pets']['0:0'][k] for k in ('slot','generation','resource','level')}
        active['pet_positive_capabilities']=dict(casters=[dict(caster=c,profile=profile(c),cooldown_until=0)])
        body=d.positive_intent(active);cast_rows=rows(*channels(active),epoch=active['epoch'])
        stamp=active['bridge_ms']
        for i,row in enumerate(cast_rows):row['received_ms']=stamp+3+i
        proof=d.positive_proof(active,body,'rid',cast_rows)
        cast=deepcopy(active);life=d.preparation_lifecycle(active,prefix+summon)
        packet=bytes.fromhex(cast_rows[0]['data']);life.apply(packet,cast['epoch'],life.snapshot()['last_sequence']+1)
        cast['world']['pets']=d._rows(life.snapshot()['records']);cast['world']['pet_roster_revision']=life.snapshot()['revision']
        cast['bridge_ms']=stamp+6
        cast['packet_counts']['zone:send:152']=1
        cast['pet_positive_operation']=dict(proof['replayed'],epoch=cast['epoch'],started_ms=stamp+1,write_started_ms=stamp+2,cooldown_until=stamp+5002)
        cast['world']['player']['effects']=[dict(kind=18,slot=5)]
        cast['world']['skill_effects']['effects']=[dict(skill=18,effect=5)]
        recalled,recall=transfer(cast,life,summon=False)
        recovered=deepcopy(recalled);recovered['epoch']+=1
        recovered['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        x=session();x.wait.side_effect=[before,active,cast,cast,recalled,recovered];x.state.return_value=active
        snapshots=dict(before_summon=before,before_cast=active,before_recall=cast)
        x.snapshot.side_effect=lambda label,state=None:state if state is not None else snapshots[label]
        def write(path,body,*args,**kwargs):x.report['requests'].append(dict(path=path,body=dict(body,request_id='rid')))
        x.write.side_effect=write
        with tempfile.NamedTemporaryFile() as raw:
            with patch.object(d,'read_rows',side_effect=[prefix,summon,cast_rows,prefix+summon+cast_rows,recall]):
                d.positive_run(x,Path(raw.name),before)
        self.assertEqual(x.report['actual_outcome'],'confirmed')
        self.assertTrue(x.report['hard_refresh_zero_POST']);self.assertTrue(x.report['cancel_zero_POST'])
        self.assertEqual([q['path'] for q in x.report['requests']],['/api/pets/summon',d.POSITIVE_PATH,'/api/pets/recall','/api/resync'])
        x.close.assert_called_once();x.page.reload.assert_called_once()



    def test_t1019_actual_close_projection_requires_explicit_root_signature(self):
        fixture=json.loads((d.ROOT/'tests/fixtures/t1021-t1019-close-schema.json').read_text())
        report=fixture['report'];proof=dict(normal_close_verified=True)  # synthetic signature input, not a real baseline proof
        self.assertEqual(report['normal_close_verified'],False)
        self.assertTrue(d.positive_normal_close(report,proof))
        missing=deepcopy(report);missing.pop('normal_close_verified')
        self.assertTrue(d.positive_normal_close(missing,proof))
        for mutate in (
            lambda q:q.update(tool='T649'),lambda q:q.update(mode='other'),lambda q:q.update(synthetic_events=True),
            lambda q:q.update(ended_offline=False),lambda q:q['terminal_state'].update(world={}),
            lambda q:q['terminal_state'].update(pending={}),lambda q:q['terminal_state'].update(connected=True),
            lambda q:q['terminal_state'].update(epoch=669),lambda q:q['terminal_state'].update(retry=1),
            lambda q:q['terminal_state']['transport'].update(zone_connections=1),
            lambda q:q['terminal_state']['transport']['last_close'].update(complete=False),
            lambda q:q['terminal_state']['transport']['last_close'].update(epoch=666),
            lambda q:q['terminal_state']['transport']['last_close'].update(roles=['login','manager']),
            lambda q:q['close_identity'].update(attempt=666),lambda q:q['requests'][-1].update(attempt=666),
            lambda q:q['requests'].append(dict(path='/api/resync',body={})),
            lambda q:q['requests'].append(deepcopy(q['requests'][-1])),lambda q:q['responses'][-1].update(status=500),
            lambda q:q['authentication_boundaries'][-1].update(accepted=False),
            lambda q:q['authentication_boundaries'][-1].update(epoch=666),
            lambda q:q['authentication_boundaries'][-1].update(retry=1),
            lambda q:q['authentication_boundaries'][-1]['snapshots'][-1].update(epoch=666),
            lambda q:q['authentication_boundaries'][-1]['actual_closes'].update({'667':{}}),
            lambda q:q['steps'][-1]['state'].update(epoch=666)):
            bad=deepcopy(report);mutate(bad)
            with self.subTest(report=bad),self.assertRaises(AssertionError):d.positive_normal_close(bad,proof)
        with self.assertRaises(AssertionError):d.positive_normal_close(report,{})
        with self.assertRaises(AssertionError):d.positive_normal_close(report,dict(normal_close_verified=False))

    def test_recall_accepts_bc_then_53_8e_67_but_not_changed_or_missing_proof(self):
        before,prefix=fixture(active=True);life=d.preparation_lifecycle(before,prefix)
        after,packets=transfer(before,life,summon=False,recall_bc=True)
        self.assertEqual([int(r['data'][:2],16) for r in packets],[0xbc,0x53,0x8e,0x67])
        body=dict(epoch=before['epoch'],active_slot=0,expected_source=before['world']['pets']['0:0'])
        proof=d.positive_lifecycle(before,after,body,'rid',copy(life),packets,summon=False)
        self.assertEqual(proof['receipt']['status'],'confirmed')
        changed=deepcopy(packets);raw=bytearray.fromhex(changed[0]['data']);raw[2]^=1;changed[0]['data']=raw.hex()
        for broken in (packets[:-1],packets[:1]+packets[2:],list(reversed(packets)),changed):
            with self.assertRaises((AssertionError,ValueError)):
                d.positive_lifecycle(before,after,body,'rid',copy(life),broken,summon=False)



    def test_natural_mp_before_actual_write_uses_rx_fold_not_old_snapshot(self):
        before,_=fixture(active=True);body=d.positive_intent(before);stamp=before['bridge_ms']
        written=deepcopy(before);written['world']['pets']['0:0']['stats'][11]=52
        post=rows(*channels(written),epoch=before['epoch'])
        for i,row in enumerate(post):row['received_ms']=stamp+3+i
        replay=d.positive_proof(written,body,'rid',post)['replayed']
        receipt=dict(replay,epoch=before['epoch'],started_ms=stamp+1,write_started_ms=stamp+2,cooldown_until=stamp+5002)
        growth=rows(struct.pack('<BBBH',0xbd,0,11,52),epoch=before['epoch'])[0];growth['received_ms']=stamp+1
        prior=rows(struct.pack('<BBBH',0xbd,0,11,49),epoch=before['epoch'])[0];prior['received_ms']=stamp-1
        proof=d.positive_proof(before,body,'rid',[prior,growth]+post,receipt)
        self.assertTrue(proof['write_baseline_verified']);self.assertEqual(proof['replayed']['expected']['mp'],52)
        self.assertEqual(proof['write_baseline']['prewrite_stats'],[growth])
        self.assertEqual(d.positive_verify(receipt,body,'rid',proof),'confirmed')
        self.assertEqual(before['world']['pets']['0:0']['stats'][11],50)
        for broken in ([prior]+post,rows(*channels(written),epoch=before['epoch'])):
            uncertain=d.positive_proof(before,body,'rid',broken,receipt)
            self.assertFalse(uncertain['write_baseline_verified'])
            self.assertEqual(d.positive_verify(receipt,body,'rid',uncertain),'unconfirmed')
            self.assertEqual(receipt['status'],'confirmed')


if __name__ == '__main__':unittest.main()
