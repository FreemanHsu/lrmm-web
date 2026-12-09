"""T941 synthetic driver checks; no browser, gateway, original assets or network."""
import _paths
from copy import deepcopy
from pathlib import Path
import importlib.util
import struct
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
spec=importlib.util.spec_from_file_location('owner_weaken_live_driver',Path(__file__).resolve().parents[1]/'browser/test_owner_weaken_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
import test_return_scroll_live_driver as returns
sys.path.pop(0)
from protocol import movement


def rows(*packets, epoch=10):
    return [dict(epoch=epoch,received_ms=i,data=b.hex()) for i,b in enumerate(packets)]


def state():
    s=returns.state(); s['world']['player']['name']=d.CHARACTER
    s['world']['player']['stats'][11:14]=[100,100,100]
    s['world']['map']='057'
    s['world']['skills']=[dict(skill=9,level=1,allocated_sp=5)]
    s['owner_weaken_capability']=d.profile(1)
    s['world']['entities']={'4:22':dict(key='4:22',kind=4,id=22,resource=269,entry_generation=3,
                                     cell=[22,30],target=[22,30],hp=100,status=0)}
    return s


def cast_fixture():
    s=state(); body=d.cast_intent(s)
    op=dict(kind='owner_weaken',epoch=10,request_id='rid',skill=9,level=1,target=body['target'],
            expected=dict(mp=100,cost=40),status='confirmed',mp_observed=True,success_observed=True,raw_result=1)
    s['world']['skill_operation']=op
    alarm=struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|22,1,9,65535)
    mp=b'\xbd\x03\x0b'+struct.pack('<H',60)
    return s,body,alarm,mp


class OwnerWeakenLiveTests(unittest.TestCase):
    def test_current_kind4_target_and_exact_level_one_intent(self):
        s=state(); body=d.cast_intent(s)
        self.assertEqual(body,dict(epoch=10,expected=dict(skill=9,level=1,mp=100),
            target=dict(key='4:22',resource=269,entry_generation=3)))
        for change in (dict(kind=3),dict(status=1),dict(hp=0),dict(entry_generation=0),dict(target=[23,30]),dict(cell=[80,30],target=[80,30])):
            bad=deepcopy(s);bad['world']['entities']['4:22'].update(change)
            with self.assertRaises(AssertionError):d.cast_intent(bad)
        for changes in ([dict(skill=9,level=0,allocated_sp=0)],[],[dict(skill=9,level=2,allocated_sp=15)]):
            bad=deepcopy(s);bad['world']['skills']=changes
            with self.assertRaises(AssertionError):d.cast_intent(bad)

    def test_cast_requires_actual_same_epoch_mp_and_matching99_not_tail(self):
        s,body,alarm,mp=cast_fixture()
        for order in ((alarm,mp),(mp,alarm)):
            proof=d.cast_receipt(s,body,'rid',rows(*order))
            self.assertTrue(proof['exact_initial_debit']); self.assertNotIn('damage',proof['alarms99'][0])
        for packets in (rows(alarm),rows(mp),rows(alarm,mp,epoch=9),rows(alarm,mp,mp.replace(b'\x3c\x00',b'\x14\x00')),
                        [dict(v,direction='send') for v in rows(alarm,mp)],
                        rows(alarm,b'\xbd\x03\x0b'+struct.pack('<H',61))):
            with self.assertRaises(AssertionError):d.cast_receipt(s,body,'rid',packets)
        s['world']['skill_operation']['status']='unconfirmed'
        with self.assertRaises(AssertionError):d.cast_receipt(s,body,'rid',rows(alarm,mp))

    def test_adjacent_mp_is_distinct_from_exact_initial_debit_review(self):
        s,body,alarm,mp=cast_fixture()
        proof=d.cast_receipt(s,body,'rid',rows(b'\xbd\x03\x0b\x68\x00',alarm,b'\xbd\x03\x0b\x40\x00'))
        self.assertFalse(proof['exact_initial_debit'])

    def test_only_two_explicit_review_rules_preserve_observations(self):
        s,body,alarm,mp=cast_fixture(); proof=d.cast_receipt(s,body,'rid',rows(alarm,mp))
        report=dict(safe=True,protected_differences=[],requires_root_review=['cross_entry_pet_equipment_seconds',
                    'owner:owner_cast_mp_requires_root_review'],pet_equipment_timers=[dict(slot=0)],
                    vitals=[dict(actor='owner',index=11,before=100,after=60)])
        untouched=deepcopy(report)
        self.assertEqual(d.reviewed_assets(report,proof),report['requires_root_review']); self.assertEqual(report,untouched)
        for reason in ('0:0:cross_entry_vitals_requires_root_review','owner:unexpected_decrease_requires_root_review','unknown'):
            bad=deepcopy(report);bad['requires_root_review'].append(reason)
            with self.assertRaises(AssertionError):d.reviewed_assets(bad,proof)
        with self.assertRaises(AssertionError):d.reviewed_assets(report,None)
        bad=deepcopy(report);bad['safe']=False
        with self.assertRaises(AssertionError):d.reviewed_assets(bad,proof)

    def test_one_lifetime_attempt_even_on_http_unknown_and_strict_dependencies(self):
        x=Mock();x.report={'requests':[]};initial=state();initial['world']['map']='114';f=d.Flow(x,initial)
        with self.assertRaises(AssertionError):f.once('learned','#x',{})
        x.click.side_effect=RuntimeError('ambiguous HTTP')
        with self.assertRaises(RuntimeError):f.once('returned','#x',{})
        with self.assertRaises(AssertionError):f.once('returned','#x',{})
        with self.assertRaises(AssertionError):f.once('learned','#x',{})
        self.assertEqual(x.click.call_count,1);self.assertFalse(any(f.stages.values()))

    def test_fresh_town_skips_return_but_never_bypasses_unknown_return(self):
        x=Mock();x.report={'requests':[]};s=state();s['world']['map']='057';f=d.Flow(x,s)
        x.click.side_effect=RuntimeError('ambiguous HTTP')
        with self.assertRaises(RuntimeError):f.once('learned','#x',{})
        self.assertEqual(f.attempted,{'learned'})
        with self.assertRaises(AssertionError):f.once('learned','#x',{})
        other=d.Flow(x,s);other.attempted.add('returned')
        with self.assertRaises(AssertionError):other.once('learned','#x',{})

    def test_prepared_flow_cannot_repeat_economic_operations(self):
        x=Mock();x.report={'requests':[]};f=d.Flow(x,state(),prepared=True)
        for stage in ('returned','learned','allocated'):
            with self.assertRaises(AssertionError):f.once(stage,'#x',{})
        self.assertEqual(x.click.call_count,0)
        x.click.side_effect=RuntimeError('unknown cast HTTP')
        with self.assertRaises(RuntimeError):f.once('cast','#x',{})
        with self.assertRaises(AssertionError):f.once('cast','#x',{})
        self.assertEqual(x.click.call_count,1)

    def test_party_move_is_one72_and_budget_rejects_extra_business(self):
        payload=movement([[10,20],[11,20],[10,21],[11,21]])
        self.assertEqual(payload,b'\x72\x0a\x14\x0b\x14\x0a\x15\x0b\x15')
        x=Mock();x.report={'requests':[]};s=state();f=d.Flow(x,s)
        x.report['requests'].append(dict(path='/api/move',body=dict(actors=[{}, {}, {}, {}])))
        s['packet_counts']['zone:send:114']=1; f.budget(s)
        s['packet_counts']['zone:send:114']=4
        with self.assertRaises(AssertionError):f.budget(s)
        s['packet_counts']['zone:send:114']=1;s['epoch']=11;s['packet_counts']['zone:send:105']+=1
        f.budget(s,handoff=True)
        s['packet_counts']['zone:send:152']=1
        with self.assertRaises(AssertionError):f.budget(s,handoff=True)

    def test_arlen_return_binds_actual_entry_never_old_slot2_identity(self):
        with patch.object(returns.d,'CHARACTER',d.CHARACTER):
            before=returns.state();after=returns.result(before)
            proof=d.return_proofs(returns.rows_for(before,after),10,11,returns.item())
        d.return_receipt(before,after,returns.item(),'rid',proof)
        bad=deepcopy(after);bad['return_scroll_operation']['character']='1707120702'
        with self.assertRaises(AssertionError):d.return_receipt(before,bad,returns.item(),'rid',proof)
        bad=deepcopy(proof);bad['inventory68']=[]
        with self.assertRaises(AssertionError):d.return_receipt(before,after,returns.item(),'rid',bad)

    def test_exact_5sp_allocation_needs46_and47_and_matching_receipt(self):
        s=state();s['world']['skills']=[dict(skill=9,level=0,allocated_sp=0)];s['world']['skill_points']=90
        s['skill_allocation_capabilities']={'skills':{'9':dict(skill=9,max_level=5,thresholds=[5,15,25,40,55])}}
        body=d.allocation_intent(s)
        result=dict(status=0,success=[dict(skill=9,level=1,allocated_sp=5)],failure=[])
        s['skill_allocation_operation']=dict(body,request_id='rid',status='confirmed',kind='allocate_skill_sp',
            observed=dict(skill_points=85,result=result))
        raw=rows(b'\x46\x55\x00',b'\x47\x00\x01\x09\x01\x05\x00'+bytes(5))
        d.allocation_receipt(s,body,'rid',raw)
        for packets in (raw[:1],raw[1:]):
            with self.assertRaises(AssertionError):d.allocation_receipt(s,body,'rid',packets)
        bad=deepcopy(s);bad['skill_allocation_operation']['observed']['skill_points']=84
        with self.assertRaises(AssertionError):d.allocation_receipt(bad,body,'rid',raw)

    def test_learning_requires_complete_raw46_be49_a7_and_current_binding(self):
        candidate=dict(epoch=10,revision=3,skill=9,expected=dict(gold=100000,skill_points=90,skills=[]))
        op=dict(epoch=10,request_id='rid',status='confirmed',skill=9,expected=candidate['expected'],
                observed=dict(gold=30000,skill_points=90,skill=dict(skill=9,level=0,allocated_sp=0)))
        s=dict(skill_learning={'operation':op},npc_session=dict(pending=None,uncertain=False,
            dialog=dict(request_id='rid',npc=2,resource=256,revision=4)))
        raw=rows(b'\x46\x5a\x00',b'\xbe'+struct.pack('<I',30000),b'\x49\x09\x00'+bytes(6),b'\xa7\x02\x00\x00')
        with patch.object(d,'npc',return_value={'id':2}):
            d.learning_receipt(s,candidate,'rid',raw)
            for index in range(4):
                with self.assertRaises(AssertionError):d.learning_receipt(s,candidate,'rid',raw[:index]+raw[index+1:])
            s['npc_session']['dialog']['revision']=3
            with self.assertRaises(AssertionError):d.learning_receipt(s,candidate,'rid',raw)

    def test_walk_stops_before_next_segment_on_asset_review(self):
        x=Mock();x.snapshot.return_value=state();flow=Mock();flow.check.side_effect=AssertionError('asset review')
        with patch.object(d,'walk',side_effect=lambda proxy,*a,**k:proxy.write('/api/move',{},lambda:None)):
            with self.assertRaisesRegex(AssertionError,'asset review'):d.checked_walk(x,flow,[10,20])
        x.write.assert_not_called()


if __name__=='__main__':unittest.main()
