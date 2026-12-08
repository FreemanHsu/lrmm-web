"""T630 bounded offline regressions; no live preflight, browser or network."""
import argparse
import json
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
import test_quest2_completed_recovery_live as d


def bundle():
    r=d.read(ROOT/'docs/evidence/t615-return-submit-actual02/report.json')
    p=d.read(ROOT/'docs/evidence/t615-root-verification-02.json')
    return r,deepcopy(r['terminal_state']),p,dict(report_sha=d.REPORT_SHA,
        terminal_sha=p['terminal_sha256'],source_commit=d.SUBMISSION_COMMIT)


def fresh():
    r,terminal,p,kwargs=bundle(); ref,cells,history=d.completion_reference(r,terminal,p,**kwargs)
    s=deepcopy(history['after']); s.update(epoch=243,retry=0)
    s['world']['player']['cell']=cells[0]
    s['world']['map_collision'].update(epoch=243,entry_generation=s['world']['map_collision']['entry_generation']+1)
    s['latest'][0].update(cell=cells[0],target=cells[0]); s['latest'][0].pop('request_id',None)
    s['quest_action']=dict(operation=None,candidate=None)
    s['npc_session'].update(dialog=None,pending=None,uncertain=False)
    s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
    s['packet_counts']={k:v for k,v in s['packet_counts'].items() if ':send:' not in k and ':receive:' not in k}
    s['packet_counts'].update({'login:send:10':1,'login:send:21':1,'login:send:27':1,
        'manager:send:0':1,'manager:send:2':1,'manager:send:6':1,'zone:send:100':1,
        'zone:send:105':1,'zone:receive:101':1,'zone:receive:102':1,'zone:receive:103':6,
        'zone:receive:104':1,'zone:receive:67':1})
    return ref,s,history,cells


def runner(out):
    ref,s,history,cells=fresh()
    a=argparse.Namespace(before_epoch=242,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256='c'*64,
        completion_report_sha256=d.REPORT_SHA,completion_terminal_sha256='d'*64,
        completion_proof_sha256='e'*64,saved_cells=cells,start_map='017',historical_submission=history)
    return d.Run(a,{},ref,Path(out)),s


class CompletedRecoveryTests(unittest.TestCase):
    def test_actual02_historical_proof_is_exact_and_original_failure_retained(self):
        r,t,p,kwargs=bundle(); original=deepcopy(r)
        ref,cells,h=d.completion_reference(r,t,p,**kwargs)
        self.assertEqual(r,original); self.assertEqual(r['status'],'failed')
        self.assertTrue(r['unresolved_result']); self.assertTrue(r['root_action_required'])
        self.assertEqual(h['receipt'],h['after']['quest_action']['operation'])
        self.assertEqual(h['body']['request_id'],p['submit_request_id'])
        self.assertEqual(set(h),{'report_sha256','source_commit','before','after','body','receipt'})
        self.assertEqual(len(h['after']['world']['inventory']['pocket']),12)
        self.assertEqual(cells,[[137,79],[136,79]])

    def test_root_proof_or_source_binding_cannot_be_bypassed(self):
        for key,value in [('status','passed'),('no_unresolved_economic_result',False),
                ('baseline_state_sha256','0'*64),('submit_receipt_sha256','0'*64),
                ('submit_before_step','entry_241'),('source_commit','b'*40)]:
            r,t,p,kwargs=bundle(); p[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):d.completion_reference(r,t,p,**kwargs)
        r,t,p,kwargs=bundle(); kwargs['report_sha']='a'*64
        with self.assertRaises(AssertionError):d.completion_reference(r,t,p,**kwargs)
        r['unresolved_result']=False
        with self.assertRaises(AssertionError):d.completion_reference(r,t,p,**kwargs)

    def test_historical_terminal_is_not_a_fresh_gateway(self):
        r,terminal,p,kwargs=bundle()
        with self.assertRaises(AssertionError):d.t.offline(terminal,242)
        terminal['transport']['last_close']=None;d.t.offline(terminal,242)
        terminal['retry']=1
        with self.assertRaises(AssertionError):d.t.offline(terminal,242)

    def test_budget_forbids_all_economics_npc_move_and_repeat(self):
        for path in (d.t.MOVE,d.t.OPEN,d.t.CLOSE,d.t.ACTION,'/api/pickup','/api/inventory/use'):
            b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{}, {})
            with self.subTest(path=path),self.assertRaises(AssertionError):b.claim(path,{}, {})
            self.assertTrue(b.poisoned)
            with self.assertRaises(AssertionError):b.claim(d.RESYNC,{}, {})
            b.claim(d.LOGOUT,{}, {})
            with self.assertRaises(AssertionError):d.expected_post(path,{},243,{})
        b=d.Budget()
        for path in (d.LOGIN,d.SELECT,d.RESYNC,d.LOGOUT):b.claim(path,{}, {})
        self.assertEqual(b.counts,{p:1 for p in d.POSTS})
        with self.assertRaises(AssertionError):b.claim(d.LOGOUT,{}, {})

    def test_dispatch_guard_is_reused_with_isolated_narrow_allowlist(self):
        self.assertIs(d.Run.guard.__code__,d.t.Run.guard.__code__)
        self.assertIsNot(d.Run.guard.__globals__,d.t.Run.guard.__globals__)
        self.assertEqual(d.Run.guard.__globals__['POSTS'],d.POSTS)
        self.assertIn(d.t.ACTION,d.t.POSTS)
        with tempfile.TemporaryDirectory() as out:
            run,s=runner(out);run.page=Mock(); run.armed=d.t.OPEN
            route=Mock();route.request.url=d.t.ORIGIN+d.t.OPEN;route.request.method='POST'
            route.request.post_data_json={}
            run.guard(route);route.abort.assert_called_once();route.continue_.assert_not_called()
            self.assertTrue(run.budget.poisoned)

    def test_current_receipt_must_remain_none_not_historical_ack(self):
        ref,s,h,cells=fresh();d.current_receipt_absent(s)
        for receipt in (h['receipt'],dict(h['receipt'],prior_session=True),dict(status='pending')):
            s['quest_action']['operation']=receipt
            with self.assertRaises(AssertionError):d.current_receipt_absent(s)

    def test_full_final_assets_and_new_packet_counts_required(self):
        with tempfile.TemporaryDirectory() as out:
            run,s=runner(out);run.inspect(s)
            for change in ('gold','bag','pet','quest','old85','oldA7','missing67'):
                v=deepcopy(s)
                if change=='gold':v['world']['player']['gold']+=1
                elif change=='bag':v['world']['inventory']['pocket']['2']['count']-=1
                elif change=='pet':v['world']['pets']['1:0']['level']+=1
                elif change=='quest':v['world']['quests']['2']=1
                else:v['packet_counts'][{'old85':'zone:receive:133','oldA7':'zone:receive:167','missing67':'zone:receive:103'}[change]]=1
                with self.subTest(change=change),self.assertRaises(AssertionError):run.inspect(v)

    def test_new_entry_requires_actual_current_full68_and43(self):
        ref,s,h,cells=fresh();p=s['world']['player']
        events=[dict(row,epoch=s['epoch']) for row in (
            dict(type='entry',map='017',cell=p['cell'],entity_id=p['entity_id']),
            dict(type='protocol',role='zone',direction='receive',opcode=102),
            dict(type='inventory',inventory=s['world']['inventory']),
            dict(type='quests_state',complete=True,quests=s['world']['quests']))]
        d.t.entry_events(s,events)
        for index in (0,1,2,3):
            with self.subTest(index=index),self.assertRaises(AssertionError):d.t.entry_events(s,events[:index]+events[index+1:])
        for e in events:e['epoch']=241
        with self.assertRaises(AssertionError):d.t.entry_events(s,events)

    def test_refresh_uses_normal_ui_and_rejects_any_post_or_injected_receipt(self):
        for mutation in ('none','post','receipt'):
            with tempfile.TemporaryDirectory() as out:
                run,s=runner(out);run.page=Mock();run.state=Mock(return_value=s)
                for method in ('collect','observe','view','shot','panel'):setattr(run,method,Mock())
                def reload(**kwargs):
                    if mutation=='post':run.report['requests'].append(dict(path=d.t.OPEN,body={}))
                    elif mutation=='receipt':s['quest_action']['operation']=run.report['historical_submission']['receipt']
                run.page.reload.side_effect=reload
                if mutation=='none':
                    run.refresh();self.assertTrue(run.report['same_session_refresh_zero_POST'])
                    run.panel.assert_called_with('quest-panel')
                else:
                    with self.assertRaises(AssertionError):run.refresh()

    def test_report_does_not_present_historical_submission_as_current_dispatch(self):
        with tempfile.TemporaryDirectory() as out:
            run,s=runner(out)
            self.assertEqual(run.report['tool'],'T630');self.assertFalse(run.report['completion_recovered'])
            self.assertNotIn('submit',run.report);self.assertNotIn('submit_receipt',run.report)
            self.assertEqual(run.report['requests'],[])
            self.assertIs(d.Run.refresh,d.t.Run.refresh)
            self.assertIs(d.Run.wait_auth,d.t.Run.wait_auth)

    def test_synthetic_preflight_requires_fresh_state_and_sha_bound_lease(self):
        # Boundary mechanics only: completion_reference is mocked, never actual preflight.
        with tempfile.TemporaryDirectory() as out:
            a=argparse.Namespace(source_commit='a'*40,loaded_gateway_commit='a'*40,
                source_digest=d.digest({}),completion_source_commit=d.SUBMISSION_COMMIT,
                before_epoch=242,gateway_pid=123,exclusive_root_lease=True)
            def save(name,value):
                path=Path(out)/(name+'.json');path.write_text(json.dumps(value))
                setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
            _,terminal,_,_=bundle();terminal['transport']['last_close']=None
            for name in d.INPUTS:save(name,terminal if name in ('completion_terminal','offline_state') else {'synthetic':True})
            lease=dict(owner='root',status='active',character='1707120702',slot=2,
                source_commit=a.source_commit,loaded_gateway_commit=a.source_commit,gateway_pid=123,
                before_offline_epoch=242,offline_state_sha256=a.offline_state_sha256,
                account_ref='configured test account (not emitted)',completion_source_commit=d.SUBMISSION_COMMIT,
                purpose='T630 synthetic unit only',expected_end='unit only')
            lease.update({n+'_sha256':getattr(a,n+'_sha256') for n in d.INPUTS[:3]})
            save('root_lease',lease)
            with patch.object(d,'hashes',return_value={}),patch.object(d.t,'head',return_value=a.source_commit),\
                    patch.object(d,'completion_reference',return_value=({},[[137,79]],{'synthetic':True})):
                d.preflight(a)
                lease['completion_report_sha256']='0'*64;save('root_lease',lease)
                with self.assertRaises(AssertionError):d.preflight(a)
                lease['completion_report_sha256']=a.completion_report_sha256;save('root_lease',lease)
                terminal['transport']['last_close']=dict(epoch=241,complete=True,roles=['login','manager','zone'])
                save('offline_state',terminal)
                with self.assertRaises(AssertionError):d.preflight(a)

    def test_owned_recovery_preserves_absent_receipt_and_never_replays_action(self):
        for mutation in ('none','receipt','post'):
            with tempfile.TemporaryDirectory() as out:
                run,s=runner(out);run.state=Mock(return_value=s);run.page=Mock()
                run.collect=Mock();run.shot=Mock();run.panel=Mock();run.entry=Mock()
                after=deepcopy(s);after['epoch']=244;after['retry']=1
                after['world']['map_collision'].update(epoch=244,entry_generation=s['world']['map_collision']['entry_generation']+1)
                if mutation=='receipt':after['quest_action']['operation']=run.report['historical_submission']['receipt']
                def send(*args):
                    run.armed=None;run.report['requests'].append(dict(path=d.RESYNC,body={'epoch':243}))
                    if mutation=='post':run.report['requests'].append(dict(path=d.t.ACTION,body={}))
                    return dict(resyncing=True,epoch=243)
                run.page.evaluate.side_effect=send;run.wait_auth=Mock(return_value=(after,dict(synthetic=True)))
                if mutation=='none':
                    run.recover();self.assertTrue(run.report['recovery']['current_receipt_absent'])
                    self.assertTrue(run.report['recovery']['no_old_POST_replay'])
                    self.assertEqual(run.report['recovery']['new_attempt'],244)
                    self.assertEqual(run.report['steps'][-1]['step'],'after_owned_recovery')
                else:
                    with self.assertRaises(AssertionError):run.recover()


if __name__=='__main__':unittest.main()
