"""T928: archived actual524 initial state/raw; every new control/result is synthetic.

No imports execute browser, network, game, SQL, or shared-cache operations.
"""
import _paths
from copy import copy, deepcopy
from contextlib import redirect_stderr
import hashlib
import io
import json
import struct
import unittest
from unittest.mock import Mock, patch
from test_pet_active_family_live_driver import d, session, preview_state
from test_pet_family_live_driver import rows, receipt, alarm, mp


def initial():
    root = d.ROOT/'docs/evidence/t919-pet15-actual01'
    report = json.loads((root/'report.json').read_text())
    s = deepcopy(next(v['state'] for v in report['steps'] if v['step']=='relogged'))
    packets = [json.loads(v) for v in (root/'packets.ndjson').read_text().splitlines()]
    # Synthetic continuation starts after this archived frozen snapshot only.
    return s, [v for v in packets if v['epoch']==s['epoch'] and v['received_ms']<=s['bridge_ms']]


def synthetic_step(before, prefix, *, summon=False):
    life = d.preparation_lifecycle(before,prefix)
    source = before['world']['pets']['1:0' if summon else '0:0']
    if summon:
        count = source['equipment_slots']
        conversion = struct.pack('<BBB'+'I'*count,0x8f,0,0,*source['equipment_durations'][:count])
        packets = [conversion,struct.pack('<BB14HB',0xbc,0,*source['stats'],source['synergy'])]
    else:
        raw = bytearray(d.origin_bytes(source));raw[:2]=bytes((1,5))
        struct.pack_into('<14H',raw,62,*source['stats']);raw[100]=source['synergy']
        packets = [b'\x53\x00',struct.pack('<BBB3I',0x8e,0,5,*source['equipment_durations']),b'\x67'+raw]
    data = [dict(r,received_ms=before['bridge_ms']+1) for r in rows(*packets,epoch=before['epoch'])]
    after = deepcopy(before); result_life=copy(life)
    for row in data:
        result_life.apply(bytes.fromhex(row['data']),before['epoch'],result_life.snapshot()['last_sequence']+1)
        key='zone:receive:'+str(int(row['data'][:2],16));after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
    after['world']['pets']=d._rows(result_life.snapshot()['records'])
    after['world']['pet_roster_revision']=result_life.snapshot()['revision']
    tracker=d.PetSummon('rid',0,0,life)if summon else d.PetRecall('rid',0,life)
    after['world']['pet_operation']=dict(tracker.public(),status='confirmed')
    key='zone:send:'+str(0x8d if summon else 0x8c);after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
    after['bridge_ms']+=1000
    after['latest']=[v for v in after['latest']if v['slot']!=1]
    if summon:
        after['latest'].append(dict(slot=1,generation=after['world']['pets']['0:0']['generation'],cell=[63,193],target=[63,193],position_valid=True))
        p=d.fixed_profile(d.PET19);caster={k:after['world']['pets']['0:0'][k]for k in ('slot','generation','resource','level')}
        after['pet_target_capabilities']={'casters':[dict(caster=caster,profile=d.expected_profile(p,caster),cooldown_until=0)]}
        after['world']['entities']={'4:37':dict(kind=4,id=37,key='4:37',resource=385,entry_generation=10,status=0,hp=100,cell=[64,193])}
    return after,data,life


class Pet19PreparationTests(unittest.TestCase):
    def pair(self):
        s,prefix=initial();recalled,recall,life=synthetic_step(s,prefix)
        active,summon,life2=synthetic_step(recalled,prefix+recall,summon=True)
        return s,prefix,recalled,recall,life,active,summon,life2

    def test_actual524_prefix_replays_exactly_and_cannot_be_a_current_cast(self):
        s,prefix=initial();life=d.preparation_lifecycle(s,prefix)
        self.assertEqual(life.snapshot()['revision'],s['world']['pet_roster_revision'])
        self.assertEqual(d.preparation_intent(s)['expected_source']['resource'],1318)
        with self.assertRaises(AssertionError):d.intent(s,d.PET19)
        for edit in (lambda q:q['world']['pets']['1:0'].update(generation=999),
                     lambda q:q['world']['pets']['1:0']['stats'].__setitem__(11,105),
                     lambda q:q['world'].__setitem__('pet_roster_revision',99)):
            bad=deepcopy(s);edit(bad)
            with self.assertRaises(AssertionError):d.preparation_lifecycle(bad,prefix)

    def test_two_reducer_proofs_preserve_original_records_and_exact_placement(self):
        s,prefix,recalled,recall,life,active,summon,life2=self.pair();x=session(s,d.PET19)
        for before,after,packets,lifecycle,is_summon in ((s,recalled,recall,life,False),(recalled,active,summon,life2,True)):
            body=d.preparation_intent(before,summon=is_summon)
            proof=d.preparation_proof(before,after,body,'rid',lifecycle,packets,summon=is_summon)
            d.preparation_assets(x,before,after,proof,summon=is_summon)
            self.assertEqual(proof['source'],body['expected_source'])
            self.assertEqual(len(after['world']['pets']),8)
        self.assertEqual(d.origin_bytes(active['world']['pets']['0:0']),d.origin_bytes(s['world']['pets']['1:0']))
        self.assertEqual(d.intent(active,d.PET19)['expected'],dict(skill=19,level=7,mp_cost=50))
        self.assertEqual(active['world']['pets']['1:5']['resource'],1318)

    def test_missing_reordered_wrong_slot_identity_generation_and_epoch_stop(self):
        s,prefix,recalled,recall,life,active,summon,life2=self.pair()
        for before,after,packets,lifecycle,is_summon in ((s,recalled,recall,life,False),(recalled,active,summon,life2,True)):
            body=d.preparation_intent(before,summon=is_summon)
            variants=[packets[:-1],packets[1:],list(reversed(packets)),packets+packets]
            for data in variants:
                with self.subTest(summon=is_summon,packets=len(data)),self.assertRaises((AssertionError,ValueError)):
                    d.preparation_proof(before,after,body,'rid',copy(lifecycle),data,summon=is_summon)
            for edit in (lambda q:q.update(epoch=q['epoch']+1),
                         lambda q:q['world']['pet_operation'].update(status='unconfirmed'),
                         lambda q:q['world']['pet_operation'].update(source_generation=99),
                         lambda q:q['world']['pet_operation'].update(pocket_slot=4),
                         lambda q:q['world']['pets']['1:1'].update(generation=999),
                         lambda q:q['world']['pets']['0:0'if is_summon else '1:5'].update(name='another pet')):
                bad=deepcopy(after);edit(bad)
                with self.assertRaises((AssertionError,ValueError)):
                    d.preparation_proof(before,bad,body,'rid',copy(lifecycle),packets,summon=is_summon)
        bad=deepcopy(recall);raw=bytearray.fromhex(bad[-1]['data']);raw[5]=65;bad[-1]['data']=raw.hex()
        with self.assertRaises((AssertionError,ValueError)):d.preparation_proof(s,recalled,d.preparation_intent(s),'rid',copy(life),bad)

    def test_assets_preserve_economy_other_pets_and_original_pocket543(self):
        s,prefix,recalled,recall,life,active,summon,life2=self.pair()
        proof=d.preparation_proof(s,recalled,d.preparation_intent(s),'rid',life,recall)
        for edit in (lambda q:q['world']['player'].update(gold=1),
                     lambda q:q['world']['pets']['1:0']['stats'].__setitem__(11,1),
                     lambda q:q['world']['pets']['1:0'].update(generation=99),
                     lambda q:q['world']['inventory']['equipment'].pop('1'),
                     lambda q:q['world']['pets']['0:1'].update(name='replacement')):
            bad=deepcopy(recalled);edit(bad)
            with self.assertRaises(AssertionError):d.preparation_assets(session(s,d.PET19),s,bad,proof)

    def test_timeout_claims_once_and_summon_cannot_precede_recall_proof(self):
        s,_=initial();x=session(s,d.PET19);body=d.preparation_intent(s)
        with self.assertRaises(AssertionError):d.preparation_once(x,body,summon=True)
        x.write.side_effect=TimeoutError('synthetic dispatch uncertainty')
        with self.assertRaises(TimeoutError):d.preparation_once(x,body)
        with self.assertRaises(AssertionError):d.preparation_once(x,body)
        with self.assertRaises(AssertionError):d.preparation_once(x,body,summon=True)
        self.assertEqual(x.write.call_count,1);self.assertTrue(x.report['preparation_recall_attempted'])

    def test_normal_preparation_ui_order_and_unresolved_never_advances(self):
        for stop in (None,'recall','summon'):
            s,prefix,recalled,recall,life,active,summon,life2=self.pair()
            x=session(s,d.PET19);x.report.update(steps=[dict(step='fresh_entry',state=s)],preparation_capture_offset=0)
            x.snapshot.side_effect=lambda label,current=None:deepcopy(current if current is not None else recalled if label.endswith('summon') else s)
            if stop=='recall':recalled['world']['pet_operation']['status']='unconfirmed'
            if stop=='summon':active['world']['pet_operation']['status']='unconfirmed'
            x.wait.side_effect=[recalled,active]
            x.write.side_effect=lambda path,body,action,**kw:x.report['requests'].append(dict(path=path,body=dict(body,request_id='rid')))
            with patch.object(d,'read_rows',side_effect=[prefix,recall,prefix+recall,summon]):
                if stop:
                    with self.assertRaises(AssertionError):d.prepare_pet19(x,s,Mock())
                else:
                    result=d.prepare_pet19(x,s,Mock());self.assertEqual(result,active)
                    self.assertTrue(x.report['pet19_preparation_complete'])
                    self.assertFalse(x.report['retained_preparation']['automatic_restore'])
                    self.assertEqual(x.report['active_initial_state'],active)
            self.assertEqual([r['path'] for r in x.report['requests']],['/api/pets/recall']+([]if stop=='recall'else['/api/pets/summon']))
            x.close.assert_not_called();self.assertFalse(any(r['path']==d.CAST_PATH for r in x.report['requests']))

    def test_pet19_actual_result_family_no45_and_prepared_origin_survives_reentry(self):
        s,prefix,recalled,recall,life,active,summon,life2=self.pair();body=d.intent(active,d.PET19)
        for result in (0,1,14):
            packets=[alarm(19,result,caster=0)]
            if result in(1,14):packets.insert(0,mp(54,0))
            proof=d.proofs(rows(*packets,epoch=s['epoch']),s['epoch'],body,104,22)
            self.assertEqual(d.verify_receipt(receipt(body,result),body,'rid',proof),receipt(body,result)['status'])
            self.assertEqual(proof['pet15_ends45'],[])
        for profile in ('own-pet20-level2-v1','own-pet15-level7-v1'):
            wrong=deepcopy(active);wrong['pet_target_capabilities']['casters'][0]['profile']['profile_id']=profile
            with self.assertRaises(AssertionError):d.intent(wrong,d.PET19)
        fresh=deepcopy(active);fresh['epoch']+=1
        pet=fresh['world']['pets']['0:0'];raw=bytearray(d.origin_bytes(pet));raw[:2]=bytes((0,0))
        pet['origin']=dict(storage=0,slot=0,record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
        d.check_active_assets(session(active,d.PET19),fresh,'reentry')

    def test_known3709_fresh67_seconds_are_bounded_and_preserve_raw_differences(self):
        _,_,_,_,_,active,_,_=self.pair()
        fresh=deepcopy(active);fresh['epoch']+=1;fresh['bridge_ms']+=20000
        pet=fresh['world']['pets']['0:0'];raw=bytearray(d.origin_bytes(pet));raw[:2]=bytes((0,0))
        for slot in range(3):
            pet['equipment_durations'][slot]-=20
            struct.pack_into('<I',raw,104+6*slot,pet['equipment_durations'][slot])
        pet['origin']=dict(storage=0,slot=0,record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
        x=session(active,d.PET19);original=deepcopy(fresh)
        d.check_active_assets(x,fresh,'timer_reentry')
        self.assertEqual(fresh,original)
        record=x.report['active_asset_observations']['timer_reentry']
        self.assertEqual(len(record['pet_equipment_timers']),3)
        self.assertTrue(record['differences']);self.assertEqual(record['protected_differences'],[])
        self.assertTrue(x.report['partial_reasons'])
        d.check_active_assets(x,fresh,'same_current_entry')
        for epoch in (fresh['epoch'],fresh['epoch']+1):
            rollback=deepcopy(fresh);rollback['epoch']=epoch
            old=active['world']['pets']['0:0']['equipment_durations']
            back=rollback['world']['pets']['0:0'];back['equipment_durations']=deepcopy(old)
            restored=bytearray(d.origin_bytes(back))
            for slot,value in enumerate(old):struct.pack_into('<I',restored,104+6*slot,value)
            back['origin']=dict(storage=0,slot=0,record_hex=restored.hex(),raw_hash=hashlib.sha256(restored).hexdigest())
            with self.subTest(rollback_epoch=epoch),self.assertRaises(AssertionError):
                d.check_active_assets(x,rollback,'rollback_to_initial')
        for edit in (
            lambda q:q.update(epoch=active['epoch']),
            lambda q:q['world']['pets']['0:0']['equipment_items'].__setitem__(0,3708),
            lambda q:q['world']['pets']['0:0']['equipment_durations'].__setitem__(0,0),
            lambda q:q['world']['pets']['0:0']['equipment_durations'].__setitem__(0,40000),
            lambda q:q.update(bridge_ms=active['bridge_ms']+1000),
            lambda q:q['world']['pets']['0:0']['equipment_durations'].__setitem__(0,pet['equipment_durations'][0]-1),
            lambda q:q['world']['pets']['1:1']['equipment_durations'].__setitem__(0,1),
        ):
            bad=deepcopy(fresh);edit(bad)
            with self.subTest(edit=edit),self.assertRaises(AssertionError):
                d.check_active_assets(session(active,d.PET19),bad,'invalid_timer')

    def test_reviewed_real_preparation_continues_without_any_management(self):
        previous,files=d.load_prepared_reference('docs/evidence/t928-pet19-actual01/report.json')
        self.assertEqual(len(files),4)
        fresh=deepcopy(previous);fresh['epoch']+=2;fresh['bridge_ms']+=10000
        x=session(fresh,d.PET19)
        x.report.update(prepared_reference=previous,steps=[dict(step='fresh_entry',state=fresh)])
        self.assertEqual(d.prepare_pet19(x,fresh,Mock()),fresh)
        self.assertTrue(x.report['pet19_preparation_complete'])
        x.write.assert_not_called();x.panel.assert_not_called()
        self.assertEqual(x.report['retained_preparation']['pocket_slot5'],1318)
        for edit in (lambda q:q['world']['pets']['1:5'].update(resource=543),
                     lambda q:q['world']['inventory']['pocket'].clear()):
            bad=deepcopy(fresh);edit(bad);x=session(fresh,d.PET19)
            x.report.update(prepared_reference=previous,steps=[dict(step='fresh_entry',state=bad)])
            with self.assertRaises(AssertionError):d.prepare_pet19(x,bad,Mock())
            x.write.assert_not_called()
        with self.assertRaises(AssertionError):d.load_prepared_reference('var/t928-pet19-actual01/report.json')
        with self.assertRaises(SystemExit),redirect_stderr(io.StringIO()):
            d.arguments(['--execute','--gateway-pid','1','--profile','own-pet15-level7-v1',
                         '--output','var/t919-pet15-actual99','--prepared-from','docs/evidence/t928-pet19-actual01/report.json'])

    def test_prepared_run_one_cast_recovery_relogin_retains_layout_for_all_random_outcomes(self):
        for result in (0,1,14):
            _,_,_,_,_,s,_,_=self.pair();body=d.intent(s,d.PET19)
            x=session(s,d.PET19);x.source={};x.extra_sources=()
            x.report.update(errors=[],terminal_state={'phase':'offline'},pet19_preparation_complete=True,
                requests=[dict(path='/api/pets/recall'),dict(path='/api/pets/summon')])
            after=deepcopy(s);after['packet_counts']['zone:send:152']=1
            after['pet_target_operation']=receipt(body,result)
            if result in (1,14):after['world']['pets']['0:0']['stats'][11]-=50
            recovered=deepcopy(after);recovered['epoch']+=1
            recovered['packet_counts']={'zone:send:100':1,'zone:send:105':1}
            relogged=deepcopy(recovered);relogged['epoch']+=1
            x.wait.side_effect=[after,recovered,relogged];x.state.return_value=s
            x.snapshot.side_effect=lambda label,current=None:s if current is None else current
            def write(path,payload,action,**kw):
                if path==d.CAST_PATH:x.report['requests'].append(dict(path=path,body=dict(payload,request_id='rid')))
            x.write.side_effect=write
            packets=[alarm(19,result,caster=0)]
            if result in(1,14):packets.insert(0,mp(54,0))
            with patch.object(d,'prepare_active_target'),patch.object(d,'prepare_active_preview',return_value=(s,body)),patch.object(d,'active_ui_stage',return_value=preview_state(s,body)),patch.object(d,'source_hashes',return_value={}),patch.object(d,'read_rows',return_value=rows(*packets,epoch=s['epoch'])):
                d.run_active(x,Mock(),d.PET19)
            self.assertEqual([v.args[0]for v in x.write.call_args_list],[d.CAST_PATH,'/api/resync'])
            x.click.assert_not_called();self.assertEqual(x.close.call_count,2)
            x.select_owned_character.assert_called_once_with(0,'arlen1707',label='relogin')
            self.assertEqual(x.report['actual_outcome'],receipt(body,result)['status'])
            self.assertEqual(relogged['world']['pets']['0:0']['resource'],543)
            self.assertEqual(relogged['world']['pets']['1:5']['resource'],1318)
        # A failed cast proof can still recover once despite the earlier,
        # completely proved recall. It never repeats either management action.
        x=session(s,d.PET19);x.report.update(pet19_preparation_complete=True,
            requests=[dict(path='/api/pets/recall'),dict(path='/api/pets/summon'),dict(path=d.CAST_PATH,body=body)])
        x.state.return_value=s;x.wait.return_value=recovered
        d.recover_cast_error(x);d.recover_cast_error(x)
        self.assertEqual(x.write.call_count,1);x.click.assert_not_called()

    def test_pet19_cli_is_fixed_no_revive_reconcile_or_t919_output(self):
        argv=['--execute','--gateway-pid','123','--profile',d.PET19,'--output','var/t928-pet19-actual01']
        args=d.arguments(argv);self.assertEqual(d.output_path(args).name,'t928-pet19-actual01')
        for tail in (['--revive-first'],['--reconcile-from','anything'],['--profile',d.PET19]):
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):d.arguments(argv+tail)
        args.output='var/t919-pet19-actual01'
        with self.assertRaises(AssertionError):d.output_path(args)


if __name__=='__main__':unittest.main()
