"""T915/T917 offline helpers: synthetic states/packets plus archived T899 RX.

No browser, network, credentials, game invocation or production module edits.
"""
import _paths
from argparse import Namespace
from contextlib import redirect_stderr
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import Mock, patch

from test_pet_target_live_driver import d, state as legacy_state, rows


P21 = 'own-pet21-level3-v1'
P15 = 'own-pet15-level3-v1'
P20 = 'own-pet20-level2-v1'


def origin(p):
    raw = bytearray(120)
    raw[:2] = bytes((p['storage'], p['slot']))
    raw[2:4] = p['resource'].to_bytes(2, 'little')
    raw[4:8] = b'pet\0'
    raw[30] = p['variant']
    raw[35:37] = p['level'].to_bytes(2, 'little')
    struct.pack_into('<14H', raw, 62, *p['stats'])
    p['record_hex'] = raw.hex()
    p['raw_hash'] = hashlib.sha256(raw).hexdigest()


def state(profile_id=P21, active=True):
    s = legacy_state(False); p = d.fixed_profile(profile_id)
    template = s['world']['pets']['1:6']
    pets = {}
    for slot in range(6):
        pet = deepcopy(template)
        pet.update(slot=slot, resource=269, name='pet', generation=100+slot)
        if slot == p['pocket_slot']:
            pet.update(resource=p['resource'], level=p['pet_level'], variant=p['variant'])
        origin(pet); pets['1:'+str(slot)] = pet
    s['world']['pets'] = pets
    if active:
        pet = pets.pop('1:'+str(p['pocket_slot']))
        pet['origin'] = {k:pet[k] for k in ('record_hex','raw_hash','storage','slot')}
        del pet['record_hex'], pet['raw_hash']
        pet.update(storage=0, slot=0); pets['0:0'] = pet
        s['latest'].append(dict(slot=1, generation=pet['generation'], cell=[21,30], target=[21,30], position_valid=True))
        caster = {k:pet[k] for k in ('slot','generation','resource','level')}
        s['pet_target_capabilities'] = {'casters':[dict(caster=caster, profile=d.expected_profile(p,caster), cooldown_until=0)]}
    return s


def alarm(skill, result=1, caster=0, target=37):
    return struct.pack('<BHBHH', 0x99, (caster<<13)|(4<<10)|target, result, skill, 65535)


def broadcast(skill, level, caster=0, owner=9):
    return struct.pack('<BHHBHHB', 0x9a, (caster<<13)|owner, (4<<13)|37, 1, skill, 65535, level)


def mp(value, slot=0):
    return struct.pack('<BBBH', 0xbd, slot, 11, value)


def end(skill=15, effect=4, action=1, target=37, kind=4):
    return struct.pack('<BBHBBBB', 0x45, kind, target, action, 1, skill, effect)


def receipt(body, result=1):
    status = {0:'failed', 1:'confirmed', 14:'resisted', 2:'rejected', 4:'rejected', 6:'rejected', 9:'rejected'}[result]
    return dict(kind='pet_target', request_id='rid', epoch=body['epoch'], caster=deepcopy(body['caster']),
                target=deepcopy(body['target']), skill=body['expected']['skill'], level=body['expected']['level'],
                expected=dict(mp=50, cost=body['expected']['mp_cost']), status=status,
                raw_result=result, result_observed=True, mp_observed=status in ('confirmed','resisted'))


class PetFamilyLiveDriverTests(unittest.TestCase):
    def test_fixed_profiles_and_old_helper_are_separate(self):
        self.assertEqual(d.fixed_profile()['pocket_slot'], 6)
        for profile_id, slot, resource, level, variant, cost in (
                (P20,1,208,16,0,10), (P15,4,327,38,0,16), (P21,3,341,38,0,16)):
            with self.subTest(profile=profile_id):
                p = d.source(state(profile_id,False), profile_id)
                self.assertEqual((p['slot'],p['resource'],p['level'],p['variant']), (slot,resource,level,variant))
                body = d.intent(state(profile_id), profile_id)
                self.assertEqual(body['expected']['mp_cost'], cost)
                self.assertEqual(body['expected']['skill'], d.fixed_profile(profile_id)['skill'])
        p = d.fixed_profile(P21); p['skill'] = 20
        self.assertEqual(d.fixed_profile(P21)['skill'], 21)
        for invalid in ('21', 'own-pet18-level3-v1', 21, True):
            with self.assertRaises(AssertionError): d.fixed_profile(invalid)

    def test_exact_slot_identity_full_origin_and_mp_are_required(self):
        for profile_id in (P15,P21):
            s = state(profile_id,False); key = '1:'+str(d.fixed_profile(profile_id)['pocket_slot'])
            for mutate in (
                    lambda q:q['world']['pets'][key].update(variant=1),
                    lambda q:q['world']['pets'][key].update(variant=True),
                    lambda q:q['world']['pets'][key].update(resource=208),
                    lambda q:q['world']['pets'][key].update(level=37),
                    lambda q:q['world']['pets'][key]['stats'].__setitem__(11,15),
                    lambda q:q['world']['pets'][key].update(raw_hash='0'*64),
                    lambda q:q['world']['pets']['1:0'].pop('record_hex'),
                    lambda q:q['world']['player'].update(level=16),
                    lambda q:q['world']['combat'].update(target='4:37')):
                bad = deepcopy(s); mutate(bad)
                with self.assertRaises((AssertionError,KeyError)): d.source(bad,profile_id)
            moved = deepcopy(s); pet = moved['world']['pets'].pop(key)
            pet.update(slot=7); moved['world']['pets']['1:7'] = pet
            with self.assertRaises(AssertionError): d.source(moved,profile_id)

    def test_capability_expected_cannot_borrow_other_profile(self):
        for profile_id in (P15,P21):
            s = state(profile_id)
            for mutate in (
                    lambda q:q['pet_target_capabilities']['casters'][0]['profile'].update(skill=20),
                    lambda q:q['pet_target_capabilities']['casters'][0]['profile'].update(mp_cost=10),
                    lambda q:q['pet_target_capabilities']['casters'][0]['profile'].update(level=2),
                    lambda q:q['pet_target_capabilities']['casters'][0]['profile'].update(profile_id=P20),
                    lambda q:q['latest'][1].update(generation=999)):
                bad = deepcopy(s); mutate(bad)
                with self.assertRaises(AssertionError): d.intent(bad,profile_id)
            body = d.intent(s,profile_id); body['expected']['mp_cost'] = 10
            with self.assertRaises(AssertionError): d.proofs([],10,body,50,9)

    def test_each_outcome_requires_its_skill_and_adjacent_cost(self):
        for profile_id in (P20,P15,P21):
            body = d.intent(state(profile_id),profile_id); skill = body['expected']['skill']; cost = body['expected']['mp_cost']
            for result in (0,1,14,2,4,6,9):
                packets = [alarm(skill,result)]
                if result in (1,14): packets = [mp(51),mp(51-cost)] + packets
                proof = d.proofs(rows(*packets),10,body,50,9)
                self.assertEqual(d.verify_receipt(receipt(body,result),body,'rid',proof), receipt(body,result)['status'])
            for packets in ([mp(50-cost),alarm(18)], [mp(50-cost,3),alarm(skill)],
                            [mp(50-cost,1),alarm(skill)], [mp(50-cost-1),alarm(skill)],
                            [mp(50-cost),alarm(skill,caster=1)], [mp(50-cost),b'\x7c',alarm(skill)]):
                with self.assertRaises(AssertionError):
                    d.verify_receipt(receipt(body),body,'rid',d.proofs(rows(*packets),10,body,50,9))

    def test_failed_wrong_debit_conflicts_and_receipt_context_cannot_pass(self):
        body = d.intent(state(),P21)
        for packets,result in (([mp(49),alarm(21,0)],0), ([mp(34),mp(18),alarm(21)],1),
                               ([mp(34),alarm(21),alarm(21,0)],1)):
            with self.assertRaises(AssertionError):
                d.verify_receipt(receipt(body,result),body,'rid',d.proofs(rows(*packets),10,body,50,9))
        proof = d.proofs(rows(mp(34),alarm(21)),10,body,50,9)
        for mutate in (lambda op:op.update(skill=20), lambda op:op.update(level=2),
                       lambda op:op['expected'].update(cost=10),lambda op:op.update(prior_session=True)):
            op = receipt(body); mutate(op)
            with self.assertRaises(AssertionError):d.verify_receipt(op,body,'rid',proof)
        bad = deepcopy(proof); bad['context']['target']['generation'] += 1
        with self.assertRaises(AssertionError):d.verify_receipt(receipt(body),body,'rid',bad)

    def test_broadcast_level_owner_and_slot_exact_and_99_has_no_level(self):
        body = d.intent(state(),P21)
        proof = d.proofs(rows(mp(34),alarm(21),broadcast(21,3),broadcast(21,2),broadcast(20,2),
                              broadcast(21,3,owner=10),broadcast(21,3,caster=1)),10,body,50,9)
        self.assertEqual(len(proof['broadcasts9A']),1)
        self.assertEqual(proof['broadcasts9A'][0]['parsed']['level'],3)
        self.assertNotIn('value',proof['broadcasts9A'][0]['parsed'])
        self.assertNotIn('level',proof['alarms99'][0]['parsed'])
        self.assertEqual(d.verify_receipt(receipt(body),body,'rid',proof),'confirmed')
        body['caster']['slot'] = 2
        proof = d.proofs(rows(mp(34,2),alarm(21,caster=2),broadcast(21,3,caster=2)),10,body,50,9)
        self.assertEqual(len(proof['broadcasts9A']),1)
        self.assertEqual(d.verify_receipt(receipt(body),body,'rid',proof),'confirmed')

    def test_pet15_end_is_optional_independent_and_skill_exact(self):
        body = d.intent(state(P15),P15)
        proof = d.proofs(rows(mp(34),alarm(15)),10,body,50,9)
        self.assertEqual(proof['pet15_ends45'],[])
        self.assertEqual(d.verify_receipt(receipt(body),body,'rid',proof),'confirmed')
        proof = d.proofs(rows(alarm(15),end(),mp(34),end(skill=4),end(skill=11),end(effect=7),
                              end(action=0),end(target=38),end(kind=3)),10,body,50,9)
        self.assertEqual(len(proof['pet15_ends45']),1)
        self.assertEqual(d.verify_receipt(receipt(body),body,'rid',proof),'confirmed')
        self.assertEqual(d.proofs(rows(end()),11,body,50,9)['pet15_ends45'],[])
        b21 = d.intent(state(),P21)
        self.assertEqual(d.proofs(rows(end()),10,b21,50,9)['pet15_ends45'],[])
        with self.assertRaises(AssertionError):
            d.verify_receipt(receipt(body),body,'rid',d.proofs(rows(end()),10,body,50,9))

    def test_post_cast_dead_target_is_recorded_without_requiring_liveness(self):
        s = state(); body = d.intent(s,P21)
        s['world']['entities']['4:37'].update(hp=0,status=1)
        observed = d.target_observation(s,body)
        self.assertTrue(observed['same_generation']); self.assertEqual(observed['entity']['hp'],0)
        observed['entity']['hp'] = 99
        self.assertEqual(s['world']['entities']['4:37']['hp'],0)
        for mutate in (lambda q:q['world']['entities'].pop('4:37'),lambda q:q.update(epoch=11),
                       lambda q:q['world']['entities']['4:37'].update(entry_generation=72)):
            bad = deepcopy(s); mutate(bad)
            self.assertIsNone(d.target_observation(bad,body)['entity'])

    def test_recall_requires_profile_record_variant_and_destination(self):
        for profile_id in (P15,P21):
            pet = deepcopy(state(profile_id)['world']['pets']['0:0']); pet.pop('origin')
            pet.update(storage=1,slot=6); origin(pet)
            recall = bytes((0x8e,0,6))+bytes(12); record = b'\x67'+bytes.fromhex(pet['record_hex'])
            proof = d.lifecycle_proof(rows(recall,record),10,summon=False,pocket_slot=6,profile_id=profile_id)
            self.assertEqual(proof['pocket67']['data'],record.hex())
            for offset,value in ((2,5),(3,208),(31,1),(36,16)):
                bad = bytearray(record);bad[offset] = value
                with self.assertRaises(AssertionError):
                    d.lifecycle_proof(rows(recall,bytes(bad)),10,summon=False,pocket_slot=6,profile_id=profile_id)

    def test_non_target_raw_bytes_and_vital_bounds_are_protected(self):
        baseline = d.assets(state(P21,False)['world'],'1:3'); s = state()
        x = Mock();x.report = {}
        d.check_assets(x,baseline,s,'0:0','active')
        bad = deepcopy(s);pet = bad['world']['pets']['1:0'];raw = bytearray.fromhex(pet['record_hex'])
        raw[32] ^= 1;pet.update(record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
        with self.assertRaises(AssertionError):d.check_assets(x,baseline,bad,'0:0','raw_changed')
        bad = deepcopy(s);bad['world']['pets']['0:0']['stats'][11] = 51
        with self.assertRaises(AssertionError):d.check_assets(x,baseline,bad,'0:0','mp_over_max')

    def test_unknown_recovers_once_without_cast_recall_or_old_ack(self):
        s = state();body = d.intent(s,P21);fresh = deepcopy(s);fresh['epoch'] = 11
        x = Mock();x.report = {};x.wait.return_value = fresh
        baseline = d.assets(s['world'],'0:0')
        self.assertIs(d.recover_unknown(x,s,baseline,body),fresh)
        self.assertEqual(x.write.call_count,1)
        self.assertEqual(x.write.call_args.args[:2],('/api/resync',{'epoch':10}))
        x.click.assert_not_called()
        x.reset_mock();d.recover_unknown(x,fresh,baseline,body);x.write.assert_not_called()
        fresh['packet_counts']['zone:send:152'] = 1
        with self.assertRaises(AssertionError):d.recover_unknown(x,fresh,baseline,body)

    def test_cast_error_recovers_but_does_not_repeat_or_guess_recall(self):
        s = state();body = d.intent(s,P21);fresh = deepcopy(s);fresh['epoch'] = 11
        x = Mock();x.state.return_value = s;x.wait.return_value = fresh
        x.report = dict(requests=[dict(path=d.CAST_PATH,body=body)],protected_initial_assets=d.assets(s['world'],'0:0'))
        d.recover_cast_error(x)
        self.assertEqual(x.write.call_count,1)
        d.recover_cast_error(x)
        self.assertEqual(x.write.call_count,1)
        x.reset_mock();x.report.pop('cast_recovery_attempted')
        x.report['requests'].append(dict(path='/api/pets/recall'))
        d.recover_cast_error(x);x.write.assert_not_called();x.state.assert_not_called()

    def test_cli_requires_one_fixed_profile_and_new_matching_output(self):
        base = ['--gateway-pid','123','--output','var/t915-pet21-actual01']
        for argv in (base,base+['--profile','21'],base+['--profile','18'],
                     base+['--profile',P21,'--profile',P15],base+['--profile',P21,'--profile',P21]):
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):d.arguments(argv)
        a = d.arguments(base+['--profile',P21])
        self.assertFalse(a.execute)
        with self.assertRaises(AssertionError):d.output_path(a)
        # Validate only the pure path helper; no main()/run()/browser execution.
        a = Namespace(execute=True,gateway_pid=123,profile=P21,output='var/t915-pet21-actual01')
        self.assertEqual(d.output_path(a),d.ROOT/'var/t915-pet21-actual01')
        for path in ('var/t903-pet20-actual01','var/t915-pet15-actual01','var/t915-pet21-actual1','../t915-pet21-actual01'):
            a.output = path
            with self.assertRaises(AssertionError):d.output_path(a)

    def test_archived20_failure_replays_without_changing_fixture(self):
        folder = d.ROOT/'docs/evidence/t899-pet20-root/actual02'
        report = json.loads((folder/'report.json').read_text())
        states = {x['step']:x['state'] for x in report['steps']}
        self.assertEqual(d.source(states['fresh_entry'])['slot'],6)
        self.assertEqual(d.source(states['relogged'],P20)['slot'],1)
        body = d.intent(states['before_cast'])
        packets = [json.loads(line) for line in (folder/'packets.ndjson').read_text().splitlines()]
        proof = d.proofs(packets,body['epoch'],body,50,states['before_cast']['world']['player']['entity_id'])
        op = report['cast_receipt']
        self.assertEqual(d.verify_receipt(op,body,op['request_id'],proof),'failed')
        baseline = d.assets(states['fresh_entry']['world'],'1:6')
        x = Mock();x.report = {}
        for label in ('recall_result','recovered','relogged'):
            d.check_assets(x,baseline,states[label],'1:1',label)

    def revival_fixture(self, profile_id=P21, count=8):
        # Archived live *before* evidence; all constructed after-states/packets
        # below are explicitly synthetic offline vectors, never live evidence.
        report = json.loads((d.ROOT/'docs/evidence/t899-pet20-root/actual02/report.json').read_text())
        before = deepcopy(next(x['state'] for x in report['steps'] if x['step'] == 'fresh_entry'))
        before['world']['inventory']['pocket']['2']['count'] = count
        body = d.revival_intent(before, profile_id); key = '1:'+str(body['pocket_slot'])
        after = deepcopy(before); after['world']['pets'][key] = d.revived_projection(body['expected_source'])
        item = d.consumed_scroll(body)
        if item is None: after['world']['inventory']['pocket'].pop('2')
        else: after['world']['inventory']['pocket']['2'] = item
        after['pet_revive_scroll_operation'] = dict(kind='pet_revive_scroll',request_id='revive-rid',epoch=body['epoch'],
            item_slot=2,pocket_slot=body['pocket_slot'],source_generation=body['expected_source']['generation'],
            item_count_before=count,gold_before=body['expected_gold'],status='confirmed')
        for name in ('zone:send:195','zone:receive:164','zone:receive:133'):
            after['packet_counts'][name] = before['packet_counts'].get(name,0)+1
        packet85 = (b'\x85\x02\x01'+struct.pack('<HHBBIBB',8115,count-1,0,0,0,0,0)) if item else b'\x85\x02\x00'
        packets = rows(bytes((0xa4,body['pocket_slot'])),packet85,epoch=before['epoch'])
        return before, after, body, packets

    def test_pending_state_needs_explicit_revival_and_exact_ordinary_source(self):
        for profile_id in (P15,P21):
            before,after,body,packets = self.revival_fixture(profile_id)
            with self.assertRaises(AssertionError): d.source(before,profile_id)
            self.assertEqual(body['expected_source']['variant'],1)
            self.assertGreater(body['expected_source']['hp'],0)  # full HP does not mean alive
            for mutate in (lambda s:s['world']['inventory']['pocket']['2'].update(option=1),
                           lambda s:s['world']['inventory']['pocket']['2'].update(count=True),
                           lambda s:s['world']['inventory']['pocket']['2'].update(count=0),
                           lambda s:s['world']['inventory']['pocket']['2'].update(item=8593),
                           lambda s:s['world']['pets']['1:'+str(body['pocket_slot'])].update(variant=0)):
                bad=deepcopy(before);mutate(bad)
                with self.assertRaises(AssertionError):d.revival_intent(bad,profile_id)
        with self.assertRaises(AssertionError):d.revival_intent(state(P20,False),P20)

    def test_a4_keeps_old_origin_and_requires_ordered_actual_dual_proof(self):
        for count in (1,8):
            before,after,body,packets = self.revival_fixture(count=count)
            key='1:'+str(body['pocket_slot']);pet=after['world']['pets'][key]
            proof=d.revival_proof(before,after,body,'revive-rid',packets)
            self.assertEqual(proof['receipt']['status'],'confirmed')
            self.assertEqual(pet['variant'],0)
            self.assertEqual(pet['stats'][10:12],pet['stats'][12:14])
            self.assertEqual(pet['origin'],body['expected_source']['origin'])
            self.assertEqual(bytes.fromhex(pet['origin']['record_hex'])[30],1)
            with self.assertRaises(AssertionError):d.source(after,P21)
            for broken in (packets[:1],packets[1:],packets[::-1],packets+packets,
                           rows(b'\xa4\x04',bytes.fromhex(packets[1]['data']),epoch=before['epoch']),
                           rows(bytes.fromhex(packets[0]['data']),bytes.fromhex(packets[1]['data']),epoch=before['epoch']+1)):
                with self.assertRaises(AssertionError):d.revival_proof(before,after,body,'revive-rid',broken)
            for mutate in (lambda s:s['world']['player'].update(gold=0),
                           lambda s:s['world']['pets'][key].update(variant=1),
                           lambda s:s['world']['pets'][key]['stats'].__setitem__(11,0),
                           lambda s:s['packet_counts'].update({'zone:send:195':2}),
                           lambda s:s['pet_revive_scroll_operation'].update(prior_session=True),
                           lambda s:s.update(epoch=s['epoch']+1)):
                bad=deepcopy(after);mutate(bad)
                with self.assertRaises(AssertionError):d.revival_proof(before,bad,body,'revive-rid',packets)

    def test_revive_budget_reserved_before_ambiguous_click_and_cli_bounded(self):
        x=Mock();x.report={'requests':[]};x.click.side_effect=TimeoutError
        body=self.revival_fixture()[2]
        with self.assertRaises(TimeoutError):d.revive_once(x,body)
        with self.assertRaises(AssertionError):d.revive_once(x,body)
        self.assertEqual(x.click.call_count,1)
        base=['--gateway-pid','123','--output','var/t915-pet21-actual02','--revive-first']
        self.assertTrue(d.arguments(base+['--profile',P21]).revive_first)
        with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):d.arguments(base+['--profile',P20])

    def test_revival_ui_cancel_one_write_and_new67_refresh_never_replays(self):
        from pet_view import PetView
        from owner_pet_session import _rows
        before,after,body,packets=self.revival_fixture();key='1:'+str(body['pocket_slot'])
        fresh=deepcopy(after);fresh['epoch']+=1
        fresh['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        raw=bytearray.fromhex(body['expected_source']['record_hex']);raw[30]=0
        struct.pack_into('<14H',raw,62,*after['world']['pets'][key]['stats'])
        fresh['world']['pets'][key]=_rows({key:dict(generation=101,
            projection=PetView.from_packet(b'\x67'+raw).public())})[key]
        def session(recovered):
            x=Mock();x.report={'requests':[]};x.state.return_value=before;x.wait.side_effect=[after,recovered]
            x.snapshot.side_effect=lambda label,s=None:before if s is None else s
            def click(selector,path,expected,**kw):
                x.report['requests'].append(dict(path=path,body=dict(expected,request_id='revive-rid')))
            x.click.side_effect=click
            return x
        x=session(fresh)
        with patch.object(d,'read_rows',return_value=packets):
            self.assertIs(d.revive_first(x,before,Mock(),P21),fresh)
        self.assertTrue(x.report['revival_cancel_zero_POST'])
        self.assertEqual(x.click.call_count,1);self.assertEqual(x.write.call_count,1)
        self.assertEqual(x.click.call_args.args[1],d.REVIVE_PATH)
        self.assertEqual(x.write.call_args.args[:2],('/api/resync',dict(epoch=before['epoch'])))
        self.assertEqual(x.page.locator.call_args_list.count(unittest.mock.call('#pet-revive-scroll-cancel')),1)
        self.assertFalse(x.report['asset_differences']['revival_recovered'])
        # Old derived A4 is not a new67, and new-entry C3 is a replay failure.
        bad=deepcopy(fresh);bad['world']['pets'][key]=deepcopy(after['world']['pets'][key]);x=session(bad)
        with patch.object(d,'read_rows',return_value=packets),self.assertRaises(AssertionError):
            d.revive_first(x,before,Mock(),P21)
        self.assertEqual(x.click.call_count,1);self.assertEqual(x.write.call_count,1)
        replay=deepcopy(fresh);replay['packet_counts']['zone:send:195']=1;x=session(replay)
        with patch.object(d,'read_rows',return_value=packets),self.assertRaises(AssertionError):
            d.revive_first(x,before,Mock(),P21)
        self.assertEqual(x.click.call_count,1);self.assertEqual(x.write.call_count,1)

    def test_summon90_closes_without_cast_recall_or_retry(self):
        before=state(P21,False);pocket=d.source(before,P21);after=deepcopy(before)
        after['packet_counts']['zone:send:141']=1
        after['world']['pet_operation']=dict(kind='pet_summon',request_id='summon-rid',epoch=before['epoch'],
            pocket_slot=3,active_slot=0,source_generation=pocket['generation'],status='rejected')
        packets=rows(b'\x90\x03')
        d.summon_rejection_proof(before,after,'summon-rid',pocket,packets)
        for bad in ([],rows(b'\x90\x04'),rows(b'\x90\x03',b'\x90\x03'),rows(b'\x90\x03',b'\x8f')):
            with self.assertRaises(AssertionError):d.summon_rejection_proof(before,after,'summon-rid',pocket,bad)
        fresh=deepcopy(before);fresh['epoch']+=1
        x=Mock();x.report={'requests':[dict(path='/api/pets/summon')],'errors':[]};x.wait.return_value=fresh
        x.extra_sources=();x.source={}
        baseline=d.assets(before['world'],'1:3')
        with patch.object(d,'source_hashes',return_value={}):
            d.finish_summon_rejection(x,before,after,baseline,'1:3',pocket,'summon-rid',packets)
            with self.assertRaises(AssertionError):d.finish_summon_rejection(x,before,after,baseline,'1:3',pocket,'summon-rid',packets)
        x.click.assert_not_called();x.close.assert_called_once();self.assertEqual(x.write.call_count,1)
        self.assertEqual(x.report['actual_outcome'],'not_attempted_summon_level_rejected')


if __name__ == '__main__': unittest.main()
