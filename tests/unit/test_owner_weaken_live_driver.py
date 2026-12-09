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


    def test_each_approach_segment_rechecks_assets_before_the_next_write(self):
        s=state();x=Mock();x.snapshot.return_value=s
        flow=Mock();flow.check.side_effect=[s,AssertionError('second segment asset review')]
        def two_segments(proxy,*args,**kwargs):
            proxy.write('/api/move',{},lambda:None)
            proxy.write('/api/move',{},lambda:None)
        with patch.object(d,'walk',side_effect=two_segments):
            with self.assertRaisesRegex(AssertionError,'second segment asset review'):
                d.checked_walk(x,flow,[25,30],limit=4)
        self.assertEqual(x.write.call_count,1)
        flow.budget.assert_called_once_with(s)

    def target_transport(self, s):
        x=Mock();x.report={'requests':[], 'errors':[]};x.snapshot.return_value=s
        flow=Mock();flow.epoch=s['epoch'];flow.check.side_effect=lambda state,*a,**k:state
        x.wait.side_effect=lambda predicate,**k: s if predicate(s) else self.fail('Not selectable')
        return x,flow

    def test_near_current_target_needs_no_movement_or_recovery(self):
        s=state();s['world']['map']='003';x,flow=self.target_transport(s)
        with patch.object(d,'checked_walk') as walk, patch.object(d,'recover_target_position') as recover:
            self.assertIs(d.prepare_cast_target(x,flow),s)
        walk.assert_not_called();recover.assert_not_called();x.write.assert_not_called()

    def test_stationary_window_waits_without_approach_or_recovery(self):
        empty=state();empty['world']['map']='003';empty['world']['entities']={}
        near=state();near['world']['map']='003'
        x,flow=self.target_transport(empty)
        def late(predicate,timeout):
            self.assertEqual(timeout,30);self.assertFalse(predicate(empty));self.assertTrue(predicate(near));return near
        x.wait.side_effect=late
        with patch.object(d,'checked_walk') as walk, patch.object(d,'recover_target_position') as recover, patch.object(d,'approach_visible_monster') as approach:
            self.assertIs(d.prepare_cast_target(x,flow,stationary_only=True),near)
            x.wait.side_effect=AssertionError('Timed out; result unknown; no resend')
            with self.assertRaisesRegex(AssertionError,'Timed out'):
                d.prepare_cast_target(x,flow,stationary_only=True)
        walk.assert_not_called();recover.assert_not_called();approach.assert_not_called();x.write.assert_not_called()

    def test_current003_uses_bounded_visible_approach_and_reselects_recovery_generation(self):
        far=state();far['world']['map']='003'
        far['world']['entities']['4:22'].update(cell=[29,30],target=[29,30])
        moved=deepcopy(far);moved['latest'][0]['target']=[25,30]
        fresh=deepcopy(moved);fresh['epoch']=11;fresh['latest'][0]['cell']=[25,30]
        fresh['world']['entities']['4:22']['entry_generation']=99
        x,flow=self.target_transport(far);x.page.evaluate.return_value={'cell':[25,30],'key':'4:22','length':6}
        x.wait.side_effect=lambda predicate,**k:fresh if predicate(fresh) else self.fail('Not selectable')
        with patch.object(d,'checked_walk',return_value=moved) as walk, patch.object(d,'recover_target_position',return_value=fresh) as recover:
            selected=d.prepare_cast_target(x,flow)
        walk.assert_called_once_with(x,flow,[25,30],limit=4)
        recover.assert_called_once_with(x,flow)
        self.assertEqual(d.cast_intent(selected)['target']['entry_generation'],99)
        self.assertEqual(d.cast_intent(selected)['epoch'],11)
        x.write.assert_not_called()

    def test_only_fresh057_may_take_verified_east_exit(self):
        town=state();town['world']['entities']={};near=state();near['world']['map']='003'
        x,flow=self.target_transport(town)
        with patch.object(d,'checked_walk',return_value=near) as walk:
            self.assertIs(d.prepare_cast_target(x,flow),near)
        walk.assert_called_once_with(x,flow,[180,84],transition='003',limit=32,
                                    allow_collision_replan=True,collision_replan_limit=16)

    def test_no_legal_approach_or_bad_skill_stops_without_resync_or_economy(self):
        for bad_skill in (False,True):
            s=state();s['world']['map']='003'
            s['world']['entities']['4:22'].update(cell=[29,30],target=[29,30])
            if bad_skill:
                s['world']['skills']=[];s['latest'][0]['target']=[21,30]
            x,flow=self.target_transport(s);x.page.evaluate.return_value=None
            with patch.object(d,'checked_walk') as walk, patch.object(d,'recover_target_position') as recover:
                with self.assertRaisesRegex(AssertionError,'learned9lv1' if bad_skill else 'No bounded approach'):
                    d.prepare_cast_target(x,flow)
            walk.assert_not_called();recover.assert_not_called();x.write.assert_not_called()

    def test_stale_near_owner_gets_one_recovery_without_arbitrary_walk(self):
        stale=state();stale['world']['map']='003';stale['latest'][0]['target']=[21,30]
        fresh=deepcopy(stale);fresh['latest'][0]['cell']=[21,30];fresh['epoch']=11
        x,flow=self.target_transport(stale)
        with patch.object(d,'recover_target_position',return_value=fresh) as recover, patch.object(d,'checked_walk') as walk:
            self.assertIs(d.prepare_cast_target(x,flow),fresh)
        recover.assert_called_once_with(x,flow);walk.assert_not_called()

    def test_late_current_entry_monster_is_waited_for_without_historical_walk(self):
        empty=state();empty['world']['map']='003';empty['world']['entities']={}
        near=state();near['world']['map']='003';near['world']['entities']['4:22']['entry_generation']=77
        x,flow=self.target_transport(empty)
        def late(predicate,timeout):
            self.assertEqual(timeout,3);self.assertFalse(predicate(empty));self.assertTrue(predicate(near));return near
        x.wait.side_effect=late
        with patch.object(d,'checked_walk') as walk:
            self.assertIs(d.prepare_cast_target(x,flow),near)
        walk.assert_not_called();x.write.assert_not_called()
        x.wait.side_effect=AssertionError('Timed out; result unknown; no resend')
        with self.assertRaisesRegex(AssertionError,'Timed out'):d.prepare_cast_target(x,flow)
        x.write.assert_not_called()

    def test_preexisting_cast_count_blocks_even_near_target(self):
        s=state();s['packet_counts']['zone:send:152']=1;x,flow=self.target_transport(s)
        with self.assertRaisesRegex(AssertionError,'Unexpected cast before target'):d.prepare_cast_target(x,flow)
        x.write.assert_not_called()

    def test_target_recovery_retains_pet_vital_review_and_never_reanchors(self):
        import test_owner_weaken_assets as assets
        for index in (10,11):
            before=assets.initial();before['world']['skills'].append(dict(skill=9,level=1,allocated_sp=5))
            after=deepcopy(before);after['epoch']+=1;after['bridge_ms']+=1000
            after['world']['map_collision']['epoch']=after['epoch']
            after['packet_counts']={'zone:send:100':1,'zone:send:105':1}
            pet=after['world']['pets']['0:1'];pet['stats'][index]-=1
            if index==10:pet['hp']-=1
            x=Mock();x.report={'requests':[],'errors':[]};x.snapshot.return_value=before
            x.write.side_effect=lambda path,body,action:x.report['requests'].append(dict(path=path,body=body))
            x.wait.side_effect=lambda predicate,**k:after if predicate(after) else self.fail('Not ready')
            flow=d.Flow(x,before,prepared=True)
            with self.assertRaisesRegex(AssertionError,'cross_entry_vitals_requires_root_review'):
                d.recover_target_position(x,flow)
            self.assertEqual(flow.epoch,before['epoch'])
            record=x.report['asset_checks'][-1]
            self.assertEqual(record['step'],'target_recovery_assets')
            self.assertIn('0:1:cross_entry_vitals_requires_root_review',record['report']['requires_root_review'])
            self.assertEqual(record['auto_review'],[])
            self.assertEqual([row['path'] for row in x.report['requests']],['/api/resync'])

    def test_target_recovery_checks_new_entry_send_budget_and_map_before_anchor(self):
        for drift in ('none','map','write'):
            before=state();before['world']['map']='003';after=deepcopy(before);after['epoch']+=1
            if drift=='map':after['world']['map']='057'
            if drift=='write':after['packet_counts']['zone:send:152']=1
            x,flow=self.target_transport(before)
            x.write.side_effect=lambda path,body,action:x.report['requests'].append(dict(path=path,body=body))
            x.wait.side_effect=lambda predicate,**k:after if predicate(after) else self.fail('Not ready')
            if drift=='none':
                self.assertIs(d.recover_target_position(x,flow),after)
                flow.check.assert_called_with(after,'target_recovery_assets',cross_entry=True)
                flow.anchor.assert_called_once_with(after)
            else:
                with self.assertRaisesRegex(AssertionError,'changed map or replayed'):d.recover_target_position(x,flow)
                flow.anchor.assert_not_called()


if __name__=='__main__':unittest.main()
