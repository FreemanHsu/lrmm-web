"""T634 pure boundary tests. Mutated snapshots are unit fixtures, never live inputs."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
import test_inventory_swap_live as d


def bundle():
    report = d.read(ROOT/'docs/evidence/t630-completed-recovery-actual01/report.json')
    proof = d.read(ROOT/'docs/evidence/t630-root-verification-01.json')
    return report,deepcopy(report['terminal_state']),proof,dict(report_sha=d.REPORT_SHA,
        terminal_sha=proof['terminal_sha256'],source_commit=d.BASE_COMMIT)


def baseline():
    report,terminal,proof,kw = bundle()
    reference,history = d.baseline_reference(report,terminal,proof,**kw)
    s = deepcopy(next(x['state'] for x in report['steps'] if x['step'] == 'before_normal_close'))
    return reference,s,history


def body(s, suffix='000000000001'):
    return d.expected_post(d.TRANSFER,s,s['epoch'],{'request_id':'00000000-0000-4000-8000-'+suffix},plan=s)


def event_fixture():
    # Deliberately synthetic unit-only typed events. No report/status=passed is created.
    ref,before,history = baseline(); request = body(before); after = deepcopy(before)
    after['world']['inventory'] = d.swap_inventory(before['world']['inventory'])
    op = dict(kind='transfer',request_id=request['request_id'],source_slot=3,target_slot=4,count=1,
        item=request['expected_source'],target_item=request['expected_target'],mode='swap',status='confirmed')
    after['world']['inventory_operation'] = op
    after['packet_counts'].update({'zone:send:131':1,'zone:receive:133':2})
    start = before['last_event_id']; epoch = before['epoch']
    events = [dict(id=start+1,epoch=epoch,type='inventory_operation',operation=dict(op,status='pending'))]
    for index,slot in enumerate((3,4),2):
        events.append(dict(id=start+index,epoch=epoch,type='inventory_delta',slot=slot,
            before=deepcopy(before['world']['inventory']['pocket'][str(slot)]),
            item=deepcopy(after['world']['inventory']['pocket'][str(slot)])))
    events.append(dict(id=start+4,epoch=epoch,type='inventory_operation',operation=deepcopy(op)))
    after['last_event_id'] = start+4
    return before,after,request,events


def runner(out):
    ref,s,history = baseline()
    a = argparse.Namespace(before_epoch=246,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256='c'*64,
        baseline_report_sha256=d.REPORT_SHA,baseline_terminal_sha256='d'*64,baseline_proof_sha256='e'*64,
        saved_cells=[[136,79]],start_map='017',historical_baseline=history)
    run = d.Run(a,{},ref,Path(out))
    run.epoch = run.attempt = s['epoch']; run.retry = s['retry']
    return run,s


class SwapLiveTests(unittest.TestCase):
    def test_actual_root_baseline_is_read_only_and_full(self):
        r,t,p,kw = bundle(); original = deepcopy(r)
        ref,history = d.baseline_reference(r,t,p,**kw)
        self.assertEqual(r,original); self.assertEqual(len(ref['inventory']['pocket']),12)
        self.assertEqual(len(ref['pets']),6); self.assertEqual(history['terminal_retry'],2)
        self.assertEqual(d.sha(ROOT/'docs/evidence/t630-completed-recovery-actual01/report.json'),d.REPORT_SHA)

    def test_root_inputs_reject_changed_proof_source_and_report(self):
        for key,value in [('status','passed'),('full_other_assets_verified',False),
                ('source_commit','b'*40),('report_sha256','0'*64),('terminal_sha256','0'*64),
                ('no_unresolved_economic_result',False),('source_files_verified',0)]:
            r,t,p,kw = bundle(); p[key] = value
            with self.subTest(key=key),self.assertRaises(AssertionError): d.baseline_reference(r,t,p,**kw)
        r,t,p,kw = bundle(); kw['report_sha'] = '0'*64
        with self.assertRaises(AssertionError): d.baseline_reference(r,t,p,**kw)
        r,t,p,kw = bundle(); r['synthetic_events'] = True
        with self.assertRaises(AssertionError): d.baseline_reference(r,t,p,**kw)

    def test_historical_terminal_never_counts_as_fresh246(self):
        _,terminal,_,_ = bundle()
        with self.assertRaises(AssertionError): d.t.offline(terminal,246)
        terminal['retry'] = 0
        with self.assertRaises(AssertionError): d.t.offline(terminal,246)
        terminal['transport']['last_close'] = None; d.t.offline(terminal,246)

    def test_preflight_rejects_missing_root_input_before_any_browser(self):
        a = argparse.Namespace(source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest=d.digest({}))
        with patch.object(d,'hashes',return_value={}),patch.object(d.t,'head',return_value='a'*40):
            # Missing bindings cannot be filled from historical states or synthesized by the driver.
            with self.assertRaises(AttributeError): d.preflight(a)
        with self.assertRaises(AssertionError): d.main([])

    def test_exact_seven_fields_and_full_current_dispatch_preimage(self):
        ref,s,_ = baseline(); request = body(s)
        self.assertEqual(set(request),{'epoch','request_id','source_slot','target_slot','count','expected_source','expected_target'})
        for change in ('gold','other_slot','target','pet','quest','motion','collision','receipt'):
            current = deepcopy(s)
            if change == 'gold': current['world']['player']['gold'] += 1
            elif change == 'other_slot': current['world']['inventory']['pocket']['1']['count'] -= 1
            elif change == 'target': current['world']['inventory'] = d.swap_inventory(current['world']['inventory'])
            elif change == 'pet': current['world']['pets']['1:0']['level'] += 1
            elif change == 'quest': current['world']['quests']['2'] = 1
            elif change == 'motion': current['latest'][0]['generation'] += 1
            elif change == 'collision': current['world']['map_collision']['entry_generation'] += 1
            else: current['world']['inventory_operation'] = {'status':'unconfirmed'}
            with self.subTest(change=change),self.assertRaises(AssertionError):
                d.expected_post(d.TRANSFER,current,s['epoch'],request,plan=s)

    def test_two_swaps_restore_original_and_invalid_single_records_reject(self):
        ref,s,_ = baseline(); inventory = ref['inventory']
        self.assertEqual(d.swap_inventory(d.swap_inventory(inventory)),inventory)
        for key,value in [('count',2),('count',True),('duration',1),('option',1),('item',5905),('slot',4)]:
            v = deepcopy(inventory); v['pocket']['3'][key] = value
            with self.subTest(key=key,value=value),self.assertRaises(AssertionError): d.swap_inventory(v)

    def test_partial_window_is_distinct_from_stable_preimage_and_recovery(self):
        ref,s,_ = baseline(); after = d.swap_inventory(ref['inventory'])
        d.assets(ref,s)
        for slots in (('3',),('4',),('3','4')):
            v = deepcopy(s)
            for slot in slots: v['world']['inventory']['pocket'][slot] = deepcopy(after['pocket'][slot])
            d.assets(ref,v,stage='pending')
            for cross in (False,True):
                with self.assertRaises(AssertionError): d.assets(ref,v,cross_entry=cross)
        v['world']['inventory'] = after; recovered = deepcopy(ref); recovered['inventory'] = after
        d.assets(recovered,v,cross_entry=True)
        v['world']['inventory']['pocket']['2']['count'] -= 1
        with self.assertRaises(AssertionError): d.assets(ref,v,stage='pending')

    def test_actual_double85_chain_and_counters_not_full68(self):
        before,after,request,events = event_fixture()
        self.assertEqual(d.swap_events(before,after,request,events)['actual85'],2)
        for change in ('missing85','duplicate85','full68','no_counter','old_epoch','unchanged','unconfirmed'):
            a = deepcopy(after); rows = deepcopy(events)
            if change == 'missing85': rows.pop(1)
            elif change == 'duplicate85': rows.append(deepcopy(rows[1]))
            elif change == 'full68': a['packet_counts']['zone:receive:104'] += 1
            elif change == 'no_counter': a['packet_counts']['zone:receive:133'] = 1
            elif change == 'old_epoch': rows[1]['epoch'] -= 1
            elif change == 'unchanged': a['world']['inventory'] = deepcopy(before['world']['inventory'])
            else: a['world']['inventory_operation']['status'] = 'unconfirmed'
            with self.subTest(change=change),self.assertRaises(AssertionError): d.swap_events(before,a,request,rows)

    def test_budget_allows_only_two_fresh_confirmed_swaps_and_one_recovery(self):
        b = d.Budget(); first = {'request_id':'unit-first'}; second = {'request_id':'unit-second'}
        for path,request in ((d.LOGIN,{}),(d.SELECT,{}),(d.TRANSFER,first)): b.claim(path,request,request)
        b.confirmed = 1; b.claim(d.RESYNC,{},{}); b.recovered = True
        b.claim(d.TRANSFER,second,second); b.confirmed = 2; b.claim(d.LOGOUT,{}, {})
        self.assertEqual(b.counts,{d.LOGIN:1,d.SELECT:1,d.TRANSFER:2,d.RESYNC:1,d.LOGOUT:1})
        with self.assertRaises(AssertionError): b.claim(d.TRANSFER,{'request_id':'third'},{'request_id':'third'})

    def test_unknown_partial_or_rejected_never_retries_or_compensates(self):
        for forbidden in (d.TRANSFER,d.RESYNC,d.SELECT,d.t.MOVE,d.t.OPEN,d.t.ACTION,'/api/inventory/use'):
            b = d.Budget()
            for path,request in ((d.LOGIN,{}),(d.SELECT,{}),(d.TRANSFER,{'request_id':'first'})): b.claim(path,request,request)
            with self.subTest(path=forbidden),self.assertRaises(AssertionError): b.claim(forbidden,{'request_id':'second'},{'request_id':'second'})
            self.assertTrue(b.poisoned); b.claim(d.LOGOUT,{}, {})
        b = d.Budget(); b.claim(d.LOGIN,{},{}); b.claim(d.SELECT,{},{}); b.claim(d.TRANSFER,{'request_id':'same'},{'request_id':'same'})
        b.confirmed = 1; b.claim(d.RESYNC,{},{}); b.recovered = True
        with self.assertRaises(AssertionError): b.claim(d.TRANSFER,{'request_id':'same'},{'request_id':'same'})

    def test_second_swap_requires_verified_new_entry_and_exact_body(self):
        for recovered,changed in ((False,False),(True,True)):
            b = d.Budget(); b.claim(d.LOGIN,{},{}); b.claim(d.SELECT,{},{}); b.claim(d.TRANSFER,{'request_id':'a'},{'request_id':'a'})
            b.confirmed = 1; b.claim(d.RESYNC,{},{}); b.recovered = recovered
            with self.assertRaises(AssertionError): b.claim(d.TRANSFER,{'request_id':'b','count':True} if changed else {'request_id':'b'}, {'request_id':'b'})

    def test_dispatch_guard_rechecks_full_current_preimage_offline(self):
        with tempfile.TemporaryDirectory() as out:
            run,s = runner(out); run.page = Mock(); run.frozen = Mock(); run.plan = deepcopy(s)
            run.before = s; run.armed = d.TRANSFER; run.consumption = 'pending'
            run.budget.claim(d.LOGIN,{},{}); run.budget.claim(d.SELECT,{}, {})
            # This target-only change fits the partial wait window but must fail at dispatch.
            changed = deepcopy(s); changed['world']['inventory'] = d.swap_inventory(s['world']['inventory'])
            run.state = Mock(return_value=changed)
            route = Mock(); route.request.url = d.t.ORIGIN+d.TRANSFER; route.request.method = 'POST'; route.request.post_data_json = body(s)
            run.guard(route); route.abort.assert_called_once(); route.continue_.assert_not_called()
            self.assertTrue(run.budget.poisoned); self.assertNotIn(d.TRANSFER,run.budget.counts)
        self.assertIs(d.Run.guard.__code__,d.t.Run.guard.__code__)
        self.assertNotIn(d.TRANSFER,d.t.POSTS)
        self.assertIs(d.Run.wait_auth,d.t.Run.wait_auth); self.assertIs(d.Run.cleanup,d.t.Run.cleanup)

    def test_refresh_rejects_post_or_changed_receipt(self):
        for mutation in ('none','post','receipt'):
            with tempfile.TemporaryDirectory() as out:
                run,s = runner(out); run.page = Mock(); run.state = Mock(return_value=s)
                for name in ('collect','observe','view','shot','panel'): setattr(run,name,Mock())
                def reload(**kwargs):
                    if mutation == 'post': run.report['requests'].append(dict(path=d.TRANSFER))
                    elif mutation == 'receipt': s['world']['inventory_operation'] = {'status':'confirmed'}
                # Return isolated snapshots so mutations cannot rewrite the saved preimage.
                run.state = Mock(side_effect=lambda: deepcopy(s)); run.page.reload.side_effect = reload
                if mutation == 'none':
                    run.refresh(); self.assertTrue(run.report['same_session_refresh_zero_POST']); run.panel.assert_called_with('bag-panel')
                else:
                    with self.assertRaises(AssertionError): run.refresh()

    def test_recovery_does_not_import_or_complete_old_receipt(self):
        for mutation in ('none','receipt','post','bag'):
            with tempfile.TemporaryDirectory() as out:
                run,s = runner(out); before,after,request,events = event_fixture()
                run.reference['inventory'] = deepcopy(after['world']['inventory']); run.session_swaps = 1
                run.budget.confirmed = 1; run.report['swaps'] = [dict(receipt=deepcopy(after['world']['inventory_operation']))]
                run.state = Mock(return_value=after); run.page = Mock()
                for name in ('collect','shot','panel'): setattr(run,name,Mock())
                new = deepcopy(after); new.update(epoch=246,retry=3); new['world']['inventory_operation'] = None
                new['world']['map_collision'].update(epoch=246,entry_generation=after['world']['map_collision']['entry_generation']+1)
                if mutation == 'receipt': new['world']['inventory_operation'] = deepcopy(after['world']['inventory_operation'])
                if mutation == 'bag': new['world']['inventory'] = deepcopy(before['world']['inventory'])
                def send(*args):
                    run.armed = None; run.report['requests'].append(dict(path=d.RESYNC))
                    if mutation == 'post': run.report['requests'].append(dict(path=d.TRANSFER))
                    return dict(resyncing=True,epoch=245)
                run.page.evaluate.side_effect = send; run.wait_auth = Mock(return_value=(new,dict(unit_only=True)))
                run.entry = Mock(side_effect=lambda state: d.assets(run.reference,state,cross_entry=True))
                if mutation == 'none':
                    run.recover(); self.assertTrue(run.budget.recovered)
                    self.assertTrue(run.report['recovery']['new68_preserves_swapped_full_inventory'])
                else:
                    with self.assertRaises(AssertionError): run.recover()

    def test_unrelated_writes_and_bad_current_assets_stop(self):
        with tempfile.TemporaryDirectory() as out:
            run,s = runner(out); run.inspect(s)
            for change in ('write','gold','pet','task','combat','incomplete'):
                v = deepcopy(s)
                if change == 'write': v['packet_counts']['zone:send:114'] = 1
                elif change == 'gold': v['world']['player']['gold'] += 1
                elif change == 'pet': v['world']['pets']['1:0']['level'] += 1
                elif change == 'task': v['world']['quests']['2'] = 1
                elif change == 'combat': v['world']['combat']['events'].append(dict(source='3:'+str(v['world']['player']['entity_id']),damage=0))
                else: v['world']['pets_snapshot_complete'] = False
                with self.subTest(change=change),self.assertRaises(AssertionError): run.inspect(v)
            self.assertEqual(run.report['tool'],'T634'); self.assertFalse(run.report['swap_roundtrip_confirmed'])
            run.budget.counts[d.TRANSFER] = 1; self.assertTrue(run.unresolved())


if __name__ == '__main__': unittest.main()
