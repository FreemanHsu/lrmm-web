"""T596 synthetic completion fixture based on T591's public shape, NOT live completion.
No credentials/registry/network; SQL and console below are explicitly synthetic.
"""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import sys
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_quest_completion_save as m


def fixtures():
    source=json.loads((ROOT/'docs/evidence/t591-quest-collection-live-01/report.json').read_text())
    state=next(s['state'] for s in source['steps'] if s['step']=='before_normal_close')
    state['world']['quests']={'1':2}  # Synthetic future result, never actual evidence.
    terminal=source['terminal_state']
    report=dict(tool='SYNTHETIC_T596_COMPLETION_FIXTURE',status='passed',actual_game_server=True,
        synthetic_events=False,root_action_required=False,ended_offline=True,normal_close_verified=True,
        source_hashes_stable=True,protected_assets_verified=True,source_commit='a'*40,
        steps=[dict(step='before_normal_close',state=state)],terminal_state=terminal)
    args=SimpleNamespace(source_commit='b'*40,live_source_commit=report['source_commit'],offline_epoch=terminal['epoch'],
        live_report=Path('/fixture/report'),live_report_sha256='c'*64,
        offline_state=Path('/fixture/offline'),offline_state_sha256='d'*64,
        root_verification=Path('/fixture/proof'),root_verification_sha256='e'*64,
        root_lease=Path('/fixture/lease'),root_lease_sha256='f'*64,setup_doc=Path('/never-read-credentials'))
    proof=dict(report_sha256=args.live_report_sha256,terminal_sha256=args.offline_state_sha256,
        source_commit=args.live_source_commit,save_inspection_authorized=True,
        complete_final_public_snapshot_verified=True,no_unresolved_economic_result=True,quest1_completion_confirmed=True)
    lease=dict(owner='root',status='active',character=m.model.NAME,slot=2,serial=m.model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,offline_epoch=args.offline_epoch,
        offline_retry=terminal['retry'],offline_state_sha256=args.offline_state_sha256,
        live_report_sha256=args.live_report_sha256,root_verification_sha256=args.root_verification_sha256,
        gateway_stopped=True,account_ref='configured test account (not emitted)',purpose='T596 selected save',expected_end='normal logout')
    inputs={args.live_report:report,args.offline_state:copy.deepcopy(terminal),args.root_verification:proof,args.root_lease:lease}
    historical=json.loads((ROOT/m.model.HISTORICAL_REPORT).read_text())
    data=dict(identity_before=[[1,2,int(m.model.SERIAL),1]],identity_after=[[1,2,int(m.model.SERIAL),1]],
        quest_schema=historical['step_observations']['quest_schema']['rows'],
        quest_log=[[1,2,m.model.HISTORICAL_START,1796740000,1]],hidden_switches=[[7,1,None],[8,1,1796740000],[1000,1,0]])
    expected=m.model.snapshot(report,args.offline_epoch,args.live_source_commit)
    expected['input_report_status']='passed'
    return args,expected,data,inputs


class Stream:
    def __init__(self,data,broken=False):
        self.sent=[];self.replies=[];self.closed=False;self.broken=broken
        for i,(step,_) in enumerate(m.QUERY_PLAN):
            self.replies.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,frame='complete',rows=data[step])])
        self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,completed=5,stopped=False,diagnostic=None))
    def send(self,value):
        self.sent.append(value)
        if value=='STOP\n':self.replies=[]
    def receive(self):
        if self.broken and len(self.replies)==1:raise ValueError('unknown exit')
        if not self.replies:raise ValueError('stopped')
        return self.replies.pop(0)
    def close(self):self.closed=True
    def finish(self):pass


class Tests(unittest.TestCase):
    def inspect(self,data,broken=False,drift=False):
        args,expected,_,_=fixtures();result=dict(inspection_complete=False,observation_provisional=True)
        stream=Stream(data,broken)
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'verify_source_commit',None),
                (m.safe,'persistent_epoch',{'epoch_high_water':args.offline_epoch,'sha256':'f'*64}),
                (m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream)):
                stack.enter_context(patch.object(target,name,return_value=value))
            stack.enter_context(patch.object(m,'read_inputs',side_effect=[expected]*6+[{}] if drift=='input' else None,return_value=expected))
            stack.enter_context(patch.object(m,'source_fingerprints',side_effect=[{}]*6+[{'changed':True}] if drift=='source' else None,return_value={}))
            try:m.inspect_save(result,args,{},expected)
            except ValueError:return result,stream,False
        return result,stream,True

    def test_synthetic_success_preserves_times_and_historical_scope(self):
        _,_,data,_=fixtures();result,stream,ok=self.inspect(data)
        self.assertTrue(ok);self.assertEqual(result['queries_dispatched'],5)
        self.assertEqual(result['console_sessions_started'],1);self.assertTrue(stream.closed)
        self.assertFalse(result['observation_provisional']);c=result['comparison']
        self.assertEqual(c['public_log']['end_time'],1796740000)
        self.assertIsNone(c['hidden_switches']['7']['success_time'])
        self.assertEqual(c['hidden_switches']['8']['success_time'],1796740000)
        self.assertEqual(c['hidden_switches']['1000']['success_time'],0)
        self.assertFalse(c['hidden_delta_verified']);self.assertFalse(c['atomic_two_table_save_verified'])
        self.assertEqual(c['historical_baseline_comparison']['quest_log']['end_count'],0)

    def test_completion_values_time_null_and_zero_are_not_success(self):
        _,_,data,_=fixtures();schema=m.model.selected.validate_schema(data['quest_schema'])
        for index,values in ((0,(2,)),(1,(0,1,None)),(2,(None,0,1796684026)),
                             (3,(None,0,m.model.HISTORICAL_START,-1,2**32)),(4,(0,2,None,True))):
            for value in values:
                rows=copy.deepcopy(data['quest_log']);rows[0][index]=value
                with self.subTest(index=index,value=value),self.assertRaises(ValueError):m.model.validate_log(rows,schema)
        for rows in ([],data['quest_log']*2):
            with self.assertRaises(ValueError):m.model.validate_log(rows,schema)
        for rows in (data['hidden_switches'][:-1],data['hidden_switches']*2,[[7,0,0],[8,1,0],[1000,1,0]],
                     [[7,1,0],[8,1,0],[1000,2,0]],[[7,1,0],[8,None,0],[1000,1,0]]):
            with self.assertRaises(ValueError):m.model.validate_switches(rows,schema)

    def test_report_refuses_failed_partial_incomplete_and_unresolved(self):
        args,_,_,inputs=fixtures();report=inputs[args.live_report]
        for key,value in [('status','partial'),('status','failed'),('actual_game_server',False),('synthetic_events',True),
            ('normal_close_verified',False),('ended_offline',False),('source_hashes_stable',False),
            ('protected_assets_verified',False),('root_action_required',True),('source_commit','c'*40)]:
            r=copy.deepcopy(report);r[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):m.model.snapshot(r,args.offline_epoch,args.live_source_commit)
        for mutate in (lambda s:s['world'].__setitem__('quests',{'1':1}),
            lambda s:s['world'].__setitem__('quests_snapshot_complete',False),
            lambda s:s.__setitem__('pending',{'kind':'quest'}),
            lambda s:s.__setitem__('quest_action',{'pending':None,'operation':{'status':'unknown'}})):
            r=copy.deepcopy(report);mutate(r['steps'][0]['state'])
            with self.assertRaises(ValueError):m.model.snapshot(r,args.offline_epoch,args.live_source_commit)

    def test_report_proof_lease_and_terminal_bindings(self):
        args,expected,_,inputs=fixtures()
        with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'fixture')):
            self.assertEqual(m.read_inputs(args),expected)
        mutations=[(args.root_verification,key,False) for key in ('save_inspection_authorized',
            'complete_final_public_snapshot_verified','no_unresolved_economic_result','quest1_completion_confirmed')]
        mutations += [(args.root_verification,key,'0'*64) for key in ('report_sha256','terminal_sha256','source_commit')]
        mutations += [(args.root_lease,key,None) for key in inputs[args.root_lease]]
        mutations += [(args.offline_state,'retry',9),(args.offline_state,'bridge_ms',float('inf'))]
        for path,key,value in mutations:
            changed=copy.deepcopy(inputs);changed[path][key]=value
            with self.subTest(path=path,key=key),patch.object(m.safe,'read_json',side_effect=lambda p,*a:(changed[p],'fixture')):
                with self.assertRaises(ValueError):m.read_inputs(args)

    def test_each_failed_query_stops_following_dispatch_unknown_exit_provisional(self):
        for index,(step,_) in enumerate(m.QUERY_PLAN):
            _,_,data,_=fixtures()
            if step=='quest_schema':data[step].pop()
            elif step=='hidden_switches':data[step][0][1]=0
            else:data[step][0][0]=2
            result,stream,ok=self.inspect(data)
            with self.subTest(step=step):
                self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],index+1)
                self.assertNotIn('CONTINUE '+str(index+1)+'\n',stream.sent)
                self.assertTrue(result['observation_provisional']);self.assertFalse(result['inspection_complete'])
        _,_,data,_=fixtures();result,_,ok=self.inspect(data,broken=True)
        self.assertFalse(ok);self.assertFalse(result['console_logged_out']);self.assertTrue(result['root_action_required'])
        self.assertEqual(result['queries_dispatched'],5);self.assertFalse(result['inspection_complete'])

    def test_final_source_guard_and_initial_input_guard(self):
        args,expected,data,_=fixtures()
        for drift in ('source','input'):
            result,_,ok=self.inspect(data,drift=drift)
            self.assertFalse(ok);self.assertTrue(result['console_logged_out']);self.assertFalse(result['inspection_complete'])
        result={}
        with patch.object(m,'source_fingerprints',return_value={}),patch.object(m,'verify_source_commit'), \
            patch.object(m,'read_inputs',side_effect=ValueError('input drift')), \
            patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')):
            with self.assertRaises(ValueError):m.inspect_save(result,args,{},expected)
        self.assertNotIn('queries_dispatched',result)

    def test_query_identity_schema_strict_frame_and_import_closure(self):
        self.assertEqual(m.QUERY_PLAN,m.model.selected.QUERY_PLAN)
        for _,sql in m.QUERY_PLAN:
            self.assertTrue(sql.startswith('SELECT '));self.assertEqual(sql.count(';'),1)
            self.assertNotRegex(sql,re.compile(r'\b(UPDATE|DELETE|INSERT|SET|CALL|OUTFILE|u_item|u_hench|u_store)\b',re.I))
        _,_,data,_=fixtures()
        for rows in ([],data['identity_before']*2,[[2,2,int(m.model.SERIAL),1]],[[1,2,True,1]]):
            with self.assertRaises(ValueError):m.model.identity(rows)
        for mutate in (lambda r:r.pop(),lambda r:r.append(r[0]),lambda r:r[0].__setitem__(2,0)):
            rows=copy.deepcopy(data['quest_schema']);mutate(rows)
            with self.assertRaises(ValueError):m.model.selected.validate_schema(rows)
        class ControlledFailure(Exception):pass
        ns=dict(re=re,ControlledFailure=ControlledFailure)
        exec('def parse(output):\n'+m.FRAME_BODY+'\n    return result_frame,rows',ns)
        self.assertEqual(ns['parse']('LRMM_ROWS_BEGIN\n7\tNULL\t0\nLRMM_QUERY_DONE:0')[1],[[7,None,0]])
        for text in ('password','1.5','True','123456789012345678901'):
            with self.assertRaises(ControlledFailure):ns['parse']('LRMM_ROWS_BEGIN\n'+text+'\nLRMM_QUERY_DONE:0')
        compile(m.REMOTE.replace('PAYLOAD','{}',1),'<offline remote>','exec')
        # Fresh interpreter prevents unrelated discovery imports contaminating this closure.
        code="import sys,json;sys.path.insert(0,'tools');import check_quest_completion_save;print(json.dumps([getattr(m,'__file__',None) for m in tuple(sys.modules.values())]))"
        closure=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,text=True,check=True)
        for path in json.loads(closure.stdout):
            if path and Path(path).is_relative_to(ROOT):
                self.assertIn(str(Path(path).relative_to(ROOT)),m.SOURCE_NAMES)
        self.assertEqual(m.observation('identity_before','complete',data['identity_before'])['rows'][0][2],m.model.SERIAL)
        self.assertEqual(m.source_fingerprints()[m.model.HISTORICAL_REPORT],m.model.HISTORICAL_SHA)

    def test_preflight_never_reads_credentials_registry_console_or_output(self):
        args,_,_,inputs=fixtures();sources=m.source_fingerprints()
        argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped']
        for key,value in vars(args).items():argv.extend(['--'+key.replace('_','-'),str(value)])
        argv.extend(['--source-digest',m.prior.source_digest(sources),'--output',str(ROOT/'var/t596-unittest/report.json')])
        with patch.object(m,'verify_source_commit'),patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'fixture')), \
            patch.object(m.prior,'no_symlink',side_effect=lambda p:p), \
            patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')), \
            patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')), \
            patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('console')), \
            patch.object(m.shared,'ReportWriter',side_effect=AssertionError('output')),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.main(argv),0)
        self.assertIn('preflight_passed',out.getvalue());self.assertFalse((ROOT/'var/t596-unittest').exists())


if __name__=='__main__':unittest.main()
