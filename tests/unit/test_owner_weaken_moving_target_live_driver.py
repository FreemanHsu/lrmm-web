"""T1039 synthetic-only checks: no network, browser or live game operations."""
import _paths
from copy import deepcopy
import hashlib
from pathlib import Path
import struct
import unittest
from unittest.mock import Mock, patch
import test_owner_weaken_live_driver as old
import test_owner_motion_live_driver as motion
import test_owner_weaken_assets as assets

d=old.d


def state():
    s=motion.state(moved=False)
    s['world']['entities']['4:22'].update(target=[23,30],motion_revision=7)
    return s


def transport():
    s=state();x=Mock();x.report=dict(requests=[],errors=[],steps=[])
    flow=d.Flow(x,s,prepared=True,moving_target=True)
    flow.check=Mock(side_effect=lambda s,*a,**kw:s)
    x.state.return_value=s;x.snapshot.side_effect=lambda label,state=None: x.state() if state is None else state
    x.page.evaluate.return_value=True
    flow.target_deadline=10**12
    return x,flow,s


def audit_fixture():
    before=assets.initial();before['world']['skills'].append(dict(skill=9,level=1,allocated_sp=5))
    before['owner_weaken_capability']=d.profile(1)
    before['world']['entities']=deepcopy(state()['world']['entities'])
    before['latest'][0].update(cell=[20,30],target=[20,30])
    body=d.cast_intent(before,moving_target=True)
    after=deepcopy(before);after['bridge_ms']+=1000
    after['world']['skill_operation']=dict(kind='owner_weaken',epoch=before['epoch'],request_id='once',
        skill=9,level=1,target=body['target'],expected=dict(mp=body['expected']['mp'],cost=40),
        status='confirmed',mp_observed=True,success_observed=True,raw_result=1)
    after['world']['player']['stats'][11]-=22
    target=after['world']['entities']['4:22'];target.update(hp=0,status=1)
    # Arbitrary actual actor subset and increments, never fixed +300/actors1,2,3.
    for actor,amount in ((0,17),(3,29)):
        obj=after['world']['player'] if actor==3 else after['world']['pets']['0:'+str(actor)]
        obj['experience']=str(int(obj['experience'])+amount)
    alarm=struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|22,1,9,0)
    packets=[b'\xbd\x03\x0b'+struct.pack('<H',body['expected']['mp']-40),alarm,
             b'\x6e'+struct.pack('<H',4<<13|22)+b'\x01'+bytes(7)]
    for actor in (0,3):
        obj=after['world']['player'] if actor==3 else after['world']['pets']['0:'+str(actor)]
        packets.append(bytes((0xb6,actor))+int(obj['experience']).to_bytes(8,'little'))
    packets.append(b'\xbd\x03\x0b'+struct.pack('<H',after['world']['player']['stats'][11]))
    rows=[dict(epoch=before['epoch'],received_ms=before['bridge_ms']+10+i,data=b.hex()) for i,b in enumerate(packets)]
    for b in packets:
        key='zone:receive:'+str(b[0]);after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
    proof=d.cast_receipt(after,body,'once',rows)
    return before,after,body,proof,rows


class MovingTargetTests(unittest.TestCase):
    def test_flags_reject_before_output(self):
        base=['--execute','--output','var/t1039-never-created','--gateway-pid','1','--moving-target-prepared']
        for extra in ([],['--prepared-cast','--skill','10'],['--prepared-cast','--moving-prepared'],
                      ['--prepared-cast','--stationary-only'],['--prepared-cast','--stop-after','allocation']):
            with patch.object(Path,'mkdir') as mkdir,patch.object(d,'run') as run:
                with self.assertRaisesRegex(AssertionError,'Moving target prepared requires'):d.main(base+extra)
                mkdir.assert_not_called();run.assert_not_called()
        d.validate_mode(prepared=True,moving_target=True,skill=9)

    def test_strict_current_cells_revision_and_conservative_endpoints(self):
        self.assertEqual(d.cast_intent(state(),moving_target=True)['expected']['target_motion_revision'],7)
        edits=[dict(cell=v) for v in (None,[],[True,30],[22.0,30],[256,30],[22,30,1],[29,30])]
        edits += [dict(target=v) for v in (None,[22,30],[29,30],[False,30],[23.0,30])]
        edits += [dict(motion_revision=v) for v in (None,True,-1,2**53,1.5)]
        edits += [dict(id=True),dict(id=None),dict(resource=True),dict(resource=0),dict(resource=65536),dict(entry_generation=True),dict(entry_generation=2**53)]
        for edit in edits:
            s=state();s['world']['entities']['4:22'].update(edit)
            with self.subTest(edit=edit),self.assertRaises(AssertionError):d.cast_intent(s,moving_target=True)
        s=state();s['latest'][0]['target']=[21,30]
        with self.assertRaises(AssertionError):d.cast_intent(s,moving_target=True)
        s=state();s['latest'][0].update(cell=[True,30],target=[True,30])
        with self.assertRaises(AssertionError):d.cast_intent(s,moving_target=True)

    def test_one_shared_thirty_second_window_without_move_or_recovery(self):
        x,flow,s=transport();flow.target_deadline=None
        with patch.object(d.time,'monotonic',return_value=100):
            self.assertIs(d.prepare_moving_target_observation(x,flow),s)
            self.assertEqual(flow.target_deadline,130)
        with patch.object(d.time,'monotonic',return_value=129):
            self.assertIs(d.prepare_moving_target_observation(x,flow),s)
            self.assertEqual(flow.target_deadline,130)
        with patch.object(d.time,'monotonic',return_value=130):
            with self.assertRaisesRegex(AssertionError,'30-second'):d.prepare_moving_target_observation(x,flow)
        x.click.assert_not_called();x.write.assert_not_called()
        x,flow,s=transport();s['world']['entities']={}
        def wait(predicate,timeout):
            self.assertFalse(predicate(s));self.assertLessEqual(timeout,30)
            raise AssertionError('bounded no candidate')
        flow.target_deadline=None;x.wait.side_effect=wait
        with self.assertRaisesRegex(AssertionError,'bounded no candidate'):d.prepare_moving_target_observation(x,flow)
        x.write.assert_not_called();x.click.assert_not_called()

    def test_cancel_fresh_selection_and_aba_confirm_zero_post(self):
        x,flow,s=transport();body=d.cast_intent(s,moving_target=True)
        d.cancel_preview(x,Mock(),'#owner-weaken-cancel','cancel')
        self.assertEqual(x.report['zero_post_cancels'],['cancel'])
        # Cancel permits a fresh final preview, never a refreshed frozen intent.
        s['world']['entities']['4:22']['motion_revision']+=1
        body=d.cast_intent(s,moving_target=True);frozen=d.moving_target_stamp(s,body)
        d.confirm_moving_target(x,flow,body,frozen)
        for edit in (dict(motion_revision=10),dict(cell=[21,30]),dict(hp=99),dict(resource=270)):
            bad=deepcopy(s);bad['world']['entities']['4:22'].update(edit);x.state.return_value=bad
            with self.assertRaises(AssertionError):d.confirm_moving_target(x,flow,body,frozen)
        x.state.return_value=s;x.page.evaluate.return_value=False
        with self.assertRaises(AssertionError):d.confirm_moving_target(x,flow,body,frozen)
        x.click.assert_not_called();x.write.assert_not_called()

    def test_zero_move_and_once_even_http_rejection_or_unknown(self):
        for path,code in (('/api/move',114),('/api/resync',100),('/api/npc/open',166),('/api/pets/summon',141)):
            x,flow,s=transport();x.report['requests'].append(dict(path=path))
            s['packet_counts']['zone:send:'+str(code)]=1
            with self.assertRaises(AssertionError):flow.budget(s)
        for status in ('rejected','unconfirmed'):
            x,flow,s=transport();x.click.side_effect=AssertionError(status)
            with self.assertRaisesRegex(AssertionError,status):flow.once('cast','#confirm',{})
            with self.assertRaisesRegex(AssertionError,'already attempted'):flow.once('cast','#confirm',{})
            self.assertEqual(x.click.call_count,1)
        x,flow,s=transport();s['packet_counts']['zone:send:114']=1
        with self.assertRaises(AssertionError):flow.budget(s)

    def test_shared_cast_path_uses_only_two_previews_and_one_confirmation(self):
        x,flow,s=transport()
        order=[];raw=Mock();offset=Mock(st_size=123)
        raw.stat.side_effect=lambda:order.append('capture_offset') or offset
        def snapshot(label,state=None):
            if label=='moving_target_before_confirm':order.append('counter_snapshot')
            value=x.state() if state is None else state
            x.report['steps'].append(dict(step=label,state=deepcopy(value)))
            return value
        x.snapshot.side_effect=snapshot
        def click(selector,path,body,**kwargs):
            x.report['requests'].append(dict(path=path,body=dict(body,request_id='one')))
        x.click.side_effect=click
        result=deepcopy(s);result['world']['skill_operation']=dict(request_id='one',status='rejected')
        result['packet_counts']['zone:send:152']=1;x.wait.return_value=result
        with patch.object(d,'prepare_cast_target') as static,patch.object(d,'prepare_moving_target') as moving, \
             patch.object(d,'recover_and_relogin') as recover,patch.object(d,'read_rows',return_value=[]), \
             patch.object(assets.d,'check',return_value={'safe':True}):
            d.cast_and_recover(x,flow,s,raw)
        static.assert_not_called();moving.assert_not_called();recover.assert_not_called()
        self.assertEqual(x.click.call_count,1)
        self.assertEqual(x.report['attempted'],['cast'])
        selectors=[c.args[0] for c in x.page.locator.call_args_list]
        self.assertEqual(selectors.count('#owner-weaken-select'),2)
        self.assertEqual(selectors.count('#owner-weaken-cancel'),1)
        self.assertEqual(order,['capture_offset','counter_snapshot'])
        x.write.assert_not_called()

    def test_terminal_preserved_before_asset_failure_or_rejected_stop(self):
        for status in ('rejected','unconfirmed','conflict','confirmed'):
            x,flow,s=transport();s['world']['skill_operation']=dict(request_id='once',status=status)
            x.report['steps']=[dict(step='moving_target_before_confirm',state=s)]
            with patch.object(assets.d,'check',return_value={'safe':False}), patch.object(d,'cast_receipt',side_effect=AssertionError('missing proof')):
                if status=='confirmed':
                    with self.assertRaisesRegex(AssertionError,'missing proof'):d.finish_moving_target(x,flow,s,{},'once',[])
                else:d.finish_moving_target(x,flow,s,{},'once',[])
            self.assertEqual(x.report['moving_target_outcome']['cast_terminal']['status'],status)
            self.assertEqual(x.report['moving_target_outcome']['recovery_save'],'recovery_pending')
            x.write.assert_not_called();x.click.assert_not_called()


class MovingTargetB6Tests(unittest.TestCase):
    def review(self,before,after,body,proof,rows):
        return assets.d.review_moving_target_b6(before,before,after,body,proof,rows)

    def test_current_b6_and_mp_recovery_are_pure_full_asset_review(self):
        args=audit_fixture();frozen=deepcopy(args)
        review=self.review(*args)
        self.assertTrue(review['asset_report']['safe'],review['asset_report']['protected_differences'])
        self.assertEqual(review['asset_report']['requires_root_review'],[])
        self.assertEqual({bytes.fromhex(r['data'])[1] for r in review['growth_B6']},{0,3})
        self.assertTrue(review['root_review_required']);self.assertTrue(review['recovery_pending'])
        self.assertEqual(args,frozen)

    def test_snapshot_cutoff_no_late_b6_or_mp_borrowing(self):
        before,after,body,proof,rows=audit_fixture()
        # Later unrelated packets cannot contaminate this already closed snapshot.
        later=deepcopy(rows[3]);later['received_ms']=after['bridge_ms']+1;later['data']='b609'+bytes(8).hex()
        self.assertTrue(self.review(before,after,body,proof,rows+[later])['asset_report']['safe'])
        for index in (0,3,5):
            bad=deepcopy(rows);bad[index]['received_ms']=after['bridge_ms']+1
            with self.assertRaises(AssertionError):self.review(before,after,body,proof,bad)

    def test_missing_multiple_deaths_unknown_actor_and_upgrade_stop(self):
        for kind in ('missing_b6','missing_death','other_death','unknown_actor','upgrade','combat','other_stat'):
            before,after,body,proof,rows=audit_fixture()
            if kind=='missing_b6':rows.pop(3)
            elif kind=='missing_death':rows.pop(2)
            elif kind=='other_death':rows[2]['data']=(b'\x6e'+struct.pack('<H',4<<13|23)+b'\x01'+bytes(7)).hex()
            elif kind=='unknown_actor':rows[3]['data']='b609'+bytes(8).hex()
            else:rows[3]['data']={'upgrade':'b8','combat':'7b','other_stat':'bd000a0000'}[kind]
            with self.subTest(kind=kind),self.assertRaises(AssertionError):self.review(before,after,body,proof,rows)

    def test_missing_capture_and_duplicate_death_fail_closed(self):
        before,after,body,proof,rows=audit_fixture()
        after['packet_counts']['zone:receive:124']=before['packet_counts'].get('zone:receive:124',0)+1
        with self.assertRaisesRegex(AssertionError,'receive counters'):self.review(before,after,body,proof,rows)
        before,after,body,proof,rows=audit_fixture()
        duplicate=deepcopy(rows[2]);duplicate['received_ms']=rows[-1]['received_ms']+1
        rows.append(duplicate);after['packet_counts']['zone:receive:110']+=1
        with self.assertRaises(AssertionError):self.review(before,after,body,proof,rows)

    def test_full_raw_experience_bytes_and_other_assets_never_exempt(self):
        for index in range(35,61):
            before,after,body,proof,rows=audit_fixture();pet=after['world']['pets']['0:0']
            raw=bytearray(assets.d.origin_bytes(pet));raw[index]^=1
            pet['record_hex']=pet['origin']['record_hex']=raw.hex()
            pet['raw_hash']=pet['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
            with self.subTest(index=index),self.assertRaises(AssertionError):self.review(before,after,body,proof,rows)
        for mutate in (lambda s:s['world']['player'].__setitem__('gold',1),
                       lambda s:s['world'].__setitem__('skill_points',1),
                       lambda s:s['world']['inventory']['pocket']['1'].__setitem__('count',1)):
            before,after,body,proof,rows=audit_fixture();mutate(after)
            self.assertFalse(self.review(before,after,body,proof,rows)['asset_report']['safe'])
        before,after,body,proof,rows=audit_fixture();after['epoch']+=1
        with self.assertRaisesRegex(AssertionError,'Cross-entry raw67'):self.review(before,after,body,proof,rows)


if __name__=='__main__':unittest.main()
