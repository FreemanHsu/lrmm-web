"""T1045 synthetic finite counterexamples; no browser/server execution."""
from copy import deepcopy
import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tests/browser'), str(ROOT/'gateway')]
import tree_handoff_flow as d
from pet_view import PetView


def asset_state():
    raw = bytearray(120); raw[0] = 1; raw[2:4] = (208).to_bytes(2, 'little')
    raw[35:37] = (20).to_bytes(2, 'little')
    struct.pack_into('<14H', raw, 62, *([0]*10+[20, 10, 30, 20]))
    parsed = PetView.from_packet(b'\x67'+raw).public()
    pet = dict(parsed['view'], generation=1, origin=parsed['origin'], projection_revision=parsed['revision'],
               provenance=parsed['provenance'], stats_current=parsed['stats_current'],
               record_hex=bytes(raw).hex(), raw_hash=hashlib.sha256(raw).hexdigest())
    p = dict(name='1707120702', type=0, level=20, gold=10, hp=20,
             max_hp=30, stats=[0]*10+[20,10,30,20], cell=[10,10], entity_id=1, budget=10)
    return dict(epoch=4, bridge_ms=1000, world=dict(map='017', player=p, pets={'1:0':pet},
        inventory={'pocket':{}, 'equipment':{}}, skills=[], skill_points=0, quests={'2':2},
        initial_sections={'0x44':{}}, synthesis_techniques=[]))


def gate_pair(pets=2):
    before = dict(epoch=4, retry=0, entry_generation=7, packet_counts={}, transitions=[],
        transport=dict(zone_connections=1, handoffs=[], zone_port=20167, last_close=None),
        world=dict(map='023', pets={str(i):{} for i in range(pets)},
                   map_collision={'entry_generation':7}, player={'cell':[20,20]}))
    after = deepcopy(before); after.update(epoch=5, entry_generation=8)
    after['world'].update(map='059', map_collision={'entry_generation':8})
    after['packet_counts'] = {k:1 for k in ('zone:receive:176','zone:receive:102',
        'zone:receive:104','zone:receive:67','zone:send:105')}
    after['packet_counts']['zone:receive:103'] = pets
    after['transitions'] = [dict(epoch=5, previous_epoch=4, from_map='023', to_map='059')]
    return before, after


def reply_pair():
    before = dict(epoch=4, entry_generation=8, bridge_ms=1000, packet_counts={'zone:send:105':1})
    body = dict(epoch=4, request_id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', npc_key='5:3',
                expected_resource=251, revision=2, baseline_digest='a'*64)
    pure = d.TreeHandoffIntent(body['request_id'], npc=3, sequence=10)
    pure.mark_write_started(sequence=11)
    packet = b'\xa7\x03\x00\x01\x00\x00'+d.HANDOFF_TEXT.encode('gb18030')+b'\x00'
    pure.observe(packet, sequence=12)
    op = dict(pure.public(), original_epoch=4, entry_generation=8, npc_key='5:3', candidate_revision=2,
        baseline_digest='a'*64, prior_session=False, storage_fault=False, delivery='may_have_sent',
        journal_revision=3, operation_revision=3, reason=None)
    after = dict(before, bridge_ms=1200, packet_counts={'zone:send:105':1,'zone:send:166':1},
                 quest_handoff=dict(operations=[op], prevents_repeat=True, blocks_actions=False, storage_fault=False))
    return before, after, body, [dict(epoch=4, received_ms=1100, data=packet.hex())]


class HandoffFlowTests(unittest.TestCase):
    def test_exact_assets_and_bounded_passive_gain_keep_inputs(self):
        a = asset_state(); b = deepcopy(a); b['bridge_ms'] += 1000
        b['world']['player']['hp'] = b['world']['player']['stats'][10] = 21
        untouched = deepcopy((a,b)); result = d.asset_observation(a,a,b)
        self.assertEqual(result['vitals'][0]['current'], 21)
        self.assertEqual((a,b), untouched)

    def test_gp_skills_quest_experience_and_unknown_fields_stop(self):
        for key, value in [('gold',11),('experience','1'),('unknown',1)]:
            with self.subTest(key=key):
                a = asset_state(); b = deepcopy(a); b['world']['player'][key] = value
                with self.assertRaises(AssertionError): d.asset_observation(a,a,b)
        for field,value in [('quests',{'2':1}),('skills',[{'skill':9}])]:
            a=asset_state(); b=deepcopy(a); b['world'][field]=value
            with self.assertRaises(AssertionError): d.asset_observation(a,a,b)

    def test_vital_decrease_since_previous_stops_even_above_initial(self):
        a=asset_state(); p=deepcopy(a); s=deepcopy(a)
        p['world']['player']['hp']=p['world']['player']['stats'][10]=25
        s['world']['player']['hp']=s['world']['player']['stats'][10]=24
        with self.assertRaisesRegex(AssertionError,'decreased'): d.asset_observation(a,p,s)

    def test_known_timer_monotonic_and_bounded_not_globally_ignored(self):
        a=asset_state(); a['world']['inventory']['pocket']['1']=dict(item=940,duration=100)
        b=deepcopy(a); b['bridge_ms']+=2000; b['world']['inventory']['pocket']['1']['duration']=98
        self.assertEqual(len(d.asset_observation(a,a,b)['timers']),1)
        for item,duration in ((999,98),(940,0),(940,101),(940,80),(940,True)):
            with self.subTest(item=item,duration=duration):
                c=deepcopy(b); c['world']['inventory']['pocket']['1'].update(item=item,duration=duration)
                with self.assertRaises(AssertionError): d.asset_observation(a,a,c)

    def test_cached_timer_previous_snapshot_is_not_a_new_clock_sample(self):
        a=asset_state();a['world']['inventory']['pocket']['1']=dict(item=940,duration=100)
        previous=deepcopy(a);previous['bridge_ms']+=5636
        current=deepcopy(a);current['bridge_ms']+=7351
        current['world']['inventory']['pocket']['1']['duration']=93
        self.assertEqual(d.asset_observation(a,previous,current)['timers'][0]['current'],93)
        current['world']['inventory']['pocket']['1']['duration']=87
        with self.assertRaises(AssertionError):d.asset_observation(a,previous,current)
        current['world']['inventory']['pocket']['1']['duration']=101
        with self.assertRaises(AssertionError):d.asset_observation(a,previous,current)

    def test_time_nan_reverse_and_over_budget_stop(self):
        for stamp in (float('nan'),0,1801001):
            a=asset_state(); b=deepcopy(a); b['bridge_ms']=stamp
            with self.assertRaises(AssertionError): d.asset_observation(a,a,b)

    def test_pet_hash_and_decoded_fields_still_require_complete_original(self):
        for field, value in (('raw_hash','b'*64), ('name','forged')):
            a=asset_state(); b=deepcopy(a); b['epoch']+=1
            b['world']['pets']['1:0'][field]=value
            with self.assertRaises(AssertionError): d.asset_observation(a,a,b)

    def test_cross_entry_packet_local_four_bytes_report_originals(self):
        a=asset_state(); b=deepcopy(a); b['epoch']+=1
        pet=b['world']['pets']['1:0']; raw=bytearray.fromhex(pet['record_hex'])
        raw[96:100]=bytes.fromhex('781ef9bf')
        pet['record_hex']=pet['origin']['record_hex']=raw.hex()
        pet['raw_hash']=pet['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
        untouched=deepcopy((a,b)); result=d.asset_observation(a,a,b)
        changes={r['comparison']:r for r in result['pet_wire_changes']}
        self.assertEqual(set(changes), {'previous_to_current','initial_to_current'})
        row=changes['previous_to_current']
        self.assertEqual(row['offsets'],[96,97,98,99])
        self.assertEqual((row['before'],row['after']),('00000000','781ef9bf'))
        self.assertEqual(row['before_record_hex'],a['world']['pets']['1:0']['record_hex'])
        self.assertEqual(row['after_record_hex'],pet['record_hex'])
        self.assertEqual(row['after_raw_hash'],hashlib.sha256(raw).hexdigest())
        self.assertFalse(row['persistence_verified']); self.assertEqual((a,b),untouched)
        # An already classified earlier crossing cannot waive a new same-entry change.
        c=deepcopy(b); c['world']['pets']['1:0']=deepcopy(a['world']['pets']['1:0'])
        with self.assertRaisesRegex(AssertionError,'raw change'):d.asset_observation(a,b,c)

    def test_cross_entry_other_bytes_and_same_entry_packet_local_bytes_rejected(self):
        for offset in (0,1,2,31,92,93,94,95,102,119):
            with self.subTest(offset=offset):
                a=asset_state(); b=deepcopy(a); b['epoch']+=1
                raw=bytearray.fromhex(b['world']['pets']['1:0']['record_hex']);raw[offset]^=1
                # Reparse genuine changed originals, not forged SHA or projections.
                parsed=PetView.from_packet(b'\x67'+raw).public()
                b['world']['pets']['1:0']=dict(parsed['view'],generation=1,origin=parsed['origin'],
                    projection_revision=parsed['revision'],provenance=parsed['provenance'],
                    stats_current=parsed['stats_current'],record_hex=raw.hex(),
                    raw_hash=hashlib.sha256(raw).hexdigest())
                with self.assertRaises((AssertionError,ValueError)):d.asset_observation(a,a,b)
        for offset in (96,97,98,99):
            a=asset_state(); b=deepcopy(a);pet=b['world']['pets']['1:0']
            raw=bytearray.fromhex(pet['record_hex']);raw[offset]=1
            pet['record_hex']=pet['origin']['record_hex']=raw.hex()
            pet['raw_hash']=pet['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
            with self.assertRaisesRegex(AssertionError,'raw change'):d.asset_observation(a,a,b)

    def test_dynamic_roster_gate_without_invented_arrival_box(self):
        for count in (0,2,6):
            a,b=gate_pair(count); self.assertEqual(d.gate_transition(a,b,None)['pet_count'],count)
        self.assertIsNone(d.GATES['023'][3]); self.assertIsNone(d.GATES['059'][3])
        self.assertIs(d.HandoffFlow.walk, d.Flow.walk)

    def test_gate_wrong_counts_epoch_port_or_generation_stop(self):
        for change in ('pets','epoch','port','entry','transition'):
            with self.subTest(change=change):
                a,b=gate_pair()
                if change=='pets': b['packet_counts']['zone:receive:103']=6
                if change=='epoch': b['epoch']+=1
                if change=='port': b['transport']['zone_port']=20168
                if change=='entry': b['entry_generation']=a['entry_generation']
                if change=='transition': b['transitions'][0]['previous_epoch']=3
                with self.assertRaises(AssertionError):d.gate_transition(a,b,None)

    def test_exact_original_reply_and_frozen_intent(self):
        a,b,c,r=reply_pair(); self.assertEqual(d.receipt_proof(a,b,c,r)['status'],'reply_observed')

    def test_old_wrong_npc_duplicate_truncated_or_other_a7_stop(self):
        for case in ('old','npc','duplicate','truncated','time','watermark','hidden','extra_send'):
            with self.subTest(case=case):
                a,b,c,r=reply_pair()
                if case=='old':r[0]['epoch']=3
                if case=='npc':r[0]['data']='a70400'+r[0]['data'][6:]
                if case=='duplicate':r.append(deepcopy(r[0]))
                if case=='truncated':r[0]['data']=r[0]['data'][:-2]
                if case=='time':r[0]['received_ms']=999
                if case=='watermark':b['quest_handoff']['operations'][0]['write_sequence']=12
                if case=='hidden':b['quest_handoff']['operations'][0]['hidden_write_verified']=True
                if case=='extra_send':b['packet_counts']['zone:send:166']=2
                with self.assertRaises((AssertionError,ValueError)):d.receipt_proof(a,b,c,r)

    def test_history_allows_journal_epoch_advance_not_changed_receipt_or_permalock(self):
        _,s,_,_=reply_pair(); op=deepcopy(s['quest_handoff']['operations'][0])
        row=s['quest_handoff']['operations'][0];row.update(prior_session=True,journal_revision=4)
        d.historical_receipt(op,s)
        s['quest_handoff']['blocks_actions']=True
        with self.assertRaises(AssertionError):d.historical_receipt(op,s)
        s['quest_handoff']['blocks_actions']=False;row['status']='unconfirmed'
        with self.assertRaises(AssertionError):d.historical_receipt(op,s)

    def test_missing_or_false_root_boundary_stops_without_actions(self):
        x=Mock(spec=d.OwnedSession);flow=d.HandoffFlow(x,'unused')
        with self.assertRaisesRegex(AssertionError,'Root boundary'):flow.boundary('fresh',None,{})
        x.handoff_boundary=Mock(return_value=False)
        with self.assertRaises(AssertionError):flow.boundary('fresh',None,{})
        x.write.assert_not_called();x.click.assert_not_called()

    def test_second_run_rejected_before_any_read_or_write(self):
        x=Mock(spec=d.OwnedSession);flow=d.HandoffFlow(x,'unused');flow.ran=True
        with self.assertRaisesRegex(AssertionError,'rerun'):flow.run()
        x.state.assert_not_called();x.write.assert_not_called()

    def test_pre_resync_for_stationary_owner_is_forbidden(self):
        x=Mock(spec=d.OwnedSession);flow=d.HandoffFlow(x,'unused')
        s={'latest':[dict(cell=[1,1],target=[1,1])]};x.snapshot.return_value=s
        flow.check=lambda state:state
        with self.assertRaisesRegex(AssertionError,'C!=T'):flow.recover('pre_resync')
        x.write.assert_not_called()

    def test_attempt_persisted_before_confirmation_failure_no_retry_or_cleanup(self):
        x=Mock(spec=d.OwnedSession);x.report={'requests':[]};x.out=Path('/unused')
        s=dict(world={'map':'017','player':{}}, latest=[dict(cell=[1,1],target=[1,1])],entry_generation=2)
        x.snapshot.return_value=s;x.handoff_boundary=Mock(return_value=True)
        x.page=Mock();x.page.evaluate.return_value=True;x.state.return_value=s
        with tempfile.TemporaryDirectory() as out:
            raw=Path(out)/'raw';raw.write_text('');flow=d.HandoffFlow(x,raw)
            flow.check=lambda state:state;flow.approach_tree=lambda:s;flow.module_ready=lambda:None
            flow.candidate=lambda state:{'epoch':1};flow.preview=lambda c:None
            # Cancel comparison is deliberately isolated; the test exercises
            # one-way attempt persistence and failure ownership, not rendering.
            def fail(*args,**kwargs):
                self.assertTrue(x.report['handoff_attempt']['attempted']);raise RuntimeError('confirmation uncertain')
            x.click.side_effect=fail
            with patch.object(d,'writes',return_value={}):
                with self.assertRaisesRegex(RuntimeError,'uncertain'):flow.run()
            x.click.assert_called_once();x.close.assert_not_called();x.write.assert_not_called()
            self.assertEqual(x.report['handoff_failure']['message'],'confirmation uncertain')


if __name__ == '__main__': unittest.main()
