"""T610 SYNTHETIC future T609 fixture and SQL/console, never actual acceptance.
Borrow only historical public/schema shape; no network, credentials or registry.
"""
import contextlib
import copy
import io
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_quest2_acceptance_save as m


def fixtures():
    source=json.loads((ROOT/'docs/evidence/t591-quest-collection-live-01/report.json').read_text())
    state=next(s['state'] for s in source['steps'] if s['step']=='before_normal_close')
    state['world']['quests']={'1':2};state['world']['map']='017';state['world']['player']['gold']=282476
    before=copy.deepcopy(state)
    for slot in (13,14,15):del state['world']['inventory']['pocket'][str(slot)]
    state['world']['quests']={'1':2,'2':1}
    consumed=[dict(item=item,quantity=1,slot=slot,before=before['world']['inventory']['pocket'][str(slot)],after=None)
              for slot,item in m.model.BEADS.items()]
    receipt=dict(kind='quest_action',action='accept',quest=2,status='confirmed',request_id='synthetic-accept',
                 observed=dict(consumed=consumed))
    terminal=source['terminal_state']
    report=dict(tool='T609',status='passed',actual_game_server=True,synthetic_events=False,root_action_required=False,
        errors=[],source_commit='a'*40,steps=[dict(step='before_normal_close',state=state)],terminal_state=terminal,
        accept_receipt=receipt,accept=dict(before=before,after=copy.deepcopy(state),body=dict(request_id='synthetic-accept'),receipt=receipt),
        **{k:True for k in m.model.SUCCESS_FLAGS})
    args=SimpleNamespace(source_commit='b'*40,live_source_commit=report['source_commit'],offline_epoch=terminal['epoch'],
        live_report=Path('/fixture/report'),live_report_sha256='c'*64,
        offline_state=Path('/fixture/offline'),offline_state_sha256='d'*64,
        root_verification=Path('/fixture/proof'),root_verification_sha256='e'*64,
        root_lease=Path('/fixture/lease'),root_lease_sha256='f'*64,setup_doc=Path('/never-read-credentials'))
    proof=dict(report_sha256=args.live_report_sha256,terminal_sha256=args.offline_state_sha256,
        source_commit=args.live_source_commit,save_inspection_authorized=True,
        complete_final_public_snapshot_verified=True,no_unresolved_economic_result=True,quest2_acceptance_confirmed=True)
    lease=dict(owner='root',status='active',character=m.model.NAME,slot=2,serial=m.model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,offline_epoch=args.offline_epoch,
        offline_retry=terminal['retry'],offline_state_sha256=args.offline_state_sha256,
        live_report_sha256=args.live_report_sha256,root_verification_sha256=args.root_verification_sha256,
        gateway_stopped=True,account_ref='configured test account (not emitted)',purpose='T610 selected save',expected_end='normal logout')
    inputs={args.live_report:report,args.offline_state:copy.deepcopy(terminal),args.root_verification:proof,args.root_lease:lease}
    quest=json.loads((ROOT/'docs/evidence/t596-quest-save-01.json').read_text())
    asset=json.loads((ROOT/'docs/evidence/t590-bead-save-01.json').read_text())
    data=dict(identity_before=[[1,2,int(m.model.SERIAL),0,1]],identity_after=[[1,2,int(m.model.SERIAL),0,1]],
        quest_schema=quest['step_observations']['quest_schema']['rows'],schema=asset['step_observations']['schema']['rows'],
        quest_log=[[1,2,1796684025,1796690807,1],[2,1,1796740000,None,0]],
        hidden_switches=[[8,1,0],[1001,1,None]],hero=[[1,2,int(m.model.SERIAL),0,282476]],bag=[])
    expected=m.model.snapshot(report,args.offline_epoch,args.live_source_commit);expected['input_report_status']='passed'
    for r in expected['inventory']:
        data['bag'].append([1,2,0,r['item'],0,r['slot'],r['count'],r['option'],r['option_level'],r['duration'],r['synergy'],r['synergy_level']])
    return args,expected,data,inputs


class Stream:
    def __init__(self,data,broken=False):
        self.sent=[];self.replies=[];self.closed=False;self.broken=broken
        for i,(step,_) in enumerate(m.QUERY_PLAN):
            self.replies.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,frame='complete',rows=data[step])])
        self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,completed=8,stopped=False,diagnostic=None))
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
            stack.enter_context(patch.object(m,'read_inputs',side_effect=[expected]*9+[{}] if drift=='input' else None,return_value=expected))
            stack.enter_context(patch.object(m,'source_fingerprints',side_effect=[{}]*9+[{'changed':True}] if drift=='source' else None,return_value={}))
            try:m.inspect_save(result,args,{},expected)
            except ValueError:return result,stream,False
        return result,stream,True

    def test_synthetic_success_single_console_and_selected_limits(self):
        _,_,data,_=fixtures();result,stream,ok=self.inspect(data)
        self.assertTrue(ok);self.assertEqual(result['queries_dispatched'],8)
        self.assertEqual(result['console_sessions_started'],1);self.assertTrue(stream.closed)
        self.assertFalse(result['observation_provisional']);c=result['comparison']
        self.assertIsNone(c['public_logs']['2']['end_time']);self.assertEqual(c['public_logs']['2']['start_time'],1796740000)
        self.assertIsNone(c['hidden_switches']['1001']['success_time']);self.assertFalse(c['hidden_switches']['9']['present'])
        self.assertFalse(c['hidden_delta_verified']);self.assertFalse(c['atomic_multi_table_save_verified'])
        self.assertFalse(c['pets_sql_verified']);self.assertEqual(len(c['inventory']),13);self.assertEqual(c['gold'],282476)

    def test_task2_start_end_null_zero_and_counts(self):
        _,_,data,_=fixtures();schema=m.model.selected.validate_schema(data['quest_schema'])
        for index,values in ((0,(1,3)),(1,(0,2,None,True)),(2,(None,0,-1,True,2**32)),(3,(1,-1,True,2**32)),(4,(1,None,True))):
            for value in values:
                rows=copy.deepcopy(data['quest_log']);rows[1][index]=value
                with self.subTest(index=index,value=value),self.assertRaises(ValueError):m.model.validate_log(rows,schema)
        for value in (0,None):
            rows=copy.deepcopy(data['quest_log']);rows[1][3]=value
            self.assertIs(m.model.validate_log(rows,schema)['2']['end_time'],value)
        for rows in ([],data['quest_log']*2,list(reversed(data['quest_log']))):
            with self.assertRaises(ValueError):m.model.validate_log(rows,schema)
        rows=copy.deepcopy(data['quest_log']);rows[0][3]=1796690808
        with self.assertRaises(ValueError):m.model.validate_log(rows,schema)
        for idx in range(5):
            rows=copy.deepcopy(data['quest_log']);rows[0][idx]=None
            with self.assertRaises(ValueError):m.model.validate_log(rows,schema)

    def test_hidden_observations_not_delta_or_assumed_zero(self):
        _,_,data,_=fixtures();schema=m.model.selected.validate_schema(data['quest_schema'])
        rows=[[8,1,0],[9,3,None],[10,7,1796740000],[1001,1,0]]
        observed=m.model.validate_switches(rows,schema)
        self.assertEqual(observed['9']['success_count'],3);self.assertEqual(observed['10']['success_count'],7)
        for bad in (rows[:-1],rows*2,[[8,1,0],[1001,2,0]],[[8,0,0],[1001,1,0]],[[8,1,0],[1001,None,0]],[[8,1,0],[1002,1,0]]):
            with self.assertRaises(ValueError):m.model.validate_switches(bad,schema)

    def test_all13_saved_fields_and_gold_identity(self):
        _,expected,data,_=fixtures();meta=m.model.public.schema(data['schema'])
        for slot in range(13):
            for col in range(12):
                if col==2:continue  # SQL serial is observed, not a public permanent-ID claim.
                rows=copy.deepcopy(data['bag']);rows[slot][col]+=1
                with self.subTest(slot=slot,col=col),self.assertRaises(ValueError):m.model.public.validate_step('bag',rows,meta,expected)
        for rows in (data['bag'][:-1],data['bag']+[data['bag'][0]],data['bag']+[[1,2,0,356,0,13,1,0,0,0,0,0]]):
            with self.assertRaises(ValueError):m.model.public.validate_step('bag',rows,meta,expected)
        for col in range(5):
            rows=copy.deepcopy(data['hero']);rows[0][col]+=1
            with self.assertRaises(ValueError):m.model.public.validate_step('hero',rows,meta,expected)

    def test_future_report_flags_identity_and_unresolved_refused(self):
        args,_,_,inputs=fixtures();report=inputs[args.live_report]
        mutations=[(k,False) for k in m.model.SUCCESS_FLAGS]+[('status','partial'),('status','failed'),('tool','T605'),
            ('actual_game_server',False),('synthetic_events',True),('root_action_required',True),('errors',['error']),('source_commit','c'*40)]
        for key,value in mutations:
            r=copy.deepcopy(report);r[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):m.model.snapshot(r,args.offline_epoch,args.live_source_commit)
        for mutate in (lambda s:s['world'].__setitem__('quests',{'1':2}),lambda s:s['world']['player'].__setitem__('gold',282477),
            lambda s:s['world'].__setitem__('quests_snapshot_complete',False),lambda s:s.__setitem__('pending',{'kind':'quest'}),
            lambda s:s.__setitem__('quest_action',{'pending':None,'operation':{'status':'unknown'}}),
            lambda s:s['world']['inventory']['pocket'].__setitem__('13',report['accept']['before']['world']['inventory']['pocket']['13'])):
            r=copy.deepcopy(report);mutate(r['steps'][0]['state'])
            with self.assertRaises(ValueError):m.model.snapshot(r,args.offline_epoch,args.live_source_commit)

    def test_three_consumption_receipts_any_order_exact_images(self):
        args,_,_,inputs=fixtures();report=inputs[args.live_report]
        for order in itertools.permutations(report['accept_receipt']['observed']['consumed']):
            r=copy.deepcopy(report);r['accept_receipt']['observed']['consumed']=list(order)
            m.model.snapshot(r,args.offline_epoch,args.live_source_commit)
        for mutate in (lambda r:r['accept_receipt']['observed']['consumed'].pop(),
            lambda r:r['accept_receipt']['observed']['consumed'][0].__setitem__('quantity',2),
            lambda r:r['accept']['before']['world']['inventory']['pocket']['13'].__setitem__('count',2),
            lambda r:r['accept']['after']['world']['inventory']['pocket']['0'].__setitem__('duration',1)):
            r=copy.deepcopy(report);mutate(r)
            with self.assertRaises(ValueError):m.model.snapshot(r,args.offline_epoch,args.live_source_commit)

    def test_report_proof_lease_and_terminal_bindings(self):
        args,expected,_,inputs=fixtures()
        with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'fixture')):self.assertEqual(m.read_inputs(args),expected)
        mutations=[(args.root_verification,k,False) for k in ('save_inspection_authorized',
            'complete_final_public_snapshot_verified','no_unresolved_economic_result','quest2_acceptance_confirmed')]
        mutations += [(args.root_verification,k,'0'*64) for k in ('report_sha256','terminal_sha256','source_commit')]
        mutations += [(args.root_lease,k,None) for k in inputs[args.root_lease]]
        mutations += [(args.offline_state,'retry',9),(args.offline_state,'bridge_ms',float('inf'))]
        for path,key,value in mutations:
            changed=copy.deepcopy(inputs);changed[path][key]=value
            with self.subTest(path=path,key=key),patch.object(m.safe,'read_json',side_effect=lambda p,*a:(changed[p],'fixture')):
                with self.assertRaises(ValueError):m.read_inputs(args)

    def test_each_failed_query_stops_next_dispatch_unknown_exit_provisional(self):
        for index,(step,_) in enumerate(m.QUERY_PLAN):
            _,_,data,_=fixtures()
            if step in ('quest_schema','schema'):data[step].pop()
            elif step=='hidden_switches':data[step][-1][1]=0
            elif step=='quest_log':data[step][1][1]=2
            else:data[step][0][0]=2
            result,stream,ok=self.inspect(data)
            with self.subTest(step=step):
                self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],index+1)
                self.assertNotIn('CONTINUE '+str(index+1)+'\n',stream.sent)
                self.assertTrue(result['observation_provisional']);self.assertFalse(result['inspection_complete'])
        _,_,data,_=fixtures();result,_,ok=self.inspect(data,broken=True)
        self.assertFalse(ok);self.assertFalse(result['console_logged_out']);self.assertTrue(result['root_action_required'])
        self.assertEqual(result['queries_dispatched'],8);self.assertFalse(result['inspection_complete'])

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

    def test_fixed_queries_schema_frame_and_import_closure(self):
        self.assertEqual(len(m.QUERY_PLAN),8)
        for step,sql in m.QUERY_PLAN:
            self.assertTrue(sql.startswith('SELECT '));self.assertEqual(sql.count(';'),1)
            self.assertNotRegex(sql,re.compile(r'\b(UPDATE|DELETE|INSERT|SET|CALL|OUTFILE|u_hench|u_store)\b',re.I))
            if step not in ('schema','quest_schema'):self.assertIn('id_idx=1 AND hero_order=2',sql)
        _,_,data,_=fixtures()
        for rows in ([],data['identity_before']*2,[[2,2,int(m.model.SERIAL),0,1]],[[1,2,True,0,1]]):
            with self.assertRaises(ValueError):m.model.identity(rows)
        for step,validator in (('quest_schema',m.model.selected.validate_schema),('schema',m.model.public.schema)):
            for mutate in (lambda r:r.pop(),lambda r:r.append(r[0]),lambda r:r[0].__setitem__(2,0)):
                rows=copy.deepcopy(data[step]);mutate(rows)
                with self.assertRaises(ValueError):validator(rows)
        class ControlledFailure(Exception):pass
        ns=dict(re=re,ControlledFailure=ControlledFailure)
        exec('def parse(output):\n'+m.FRAME_BODY+'\n    return result_frame,rows',ns)
        self.assertEqual(ns['parse']('LRMM_ROWS_BEGIN\n7\tNULL\t0\nLRMM_QUERY_DONE:0')[1],[[7,None,0]])
        for value in ('password','1.5','True','123456789012345678901'):
            with self.assertRaises(ControlledFailure):ns['parse']('LRMM_ROWS_BEGIN\n'+value+'\nLRMM_QUERY_DONE:0')
        compile(m.REMOTE.replace('PAYLOAD','{}',1),'<offline remote>','exec')
        code="import sys,json;sys.path.insert(0,'tools');import check_quest2_acceptance_save;print(json.dumps([getattr(m,'__file__',None) for m in tuple(sys.modules.values())]))"
        closure=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,text=True,check=True)
        for path in json.loads(closure.stdout):
            if path and Path(path).is_relative_to(ROOT):self.assertIn(str(Path(path).relative_to(ROOT)),m.SOURCE_NAMES)
        self.assertEqual(m.observation('identity_before','complete',data['identity_before'])['rows'][0][2],m.model.SERIAL)

    def test_help_digest_preflight_no_credentials_registry_console_or_output(self):
        args,_,_,inputs=fixtures();sources=m.source_fingerprints()
        argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped']
        for key,value in vars(args).items():argv.extend(['--'+key.replace('_','-'),str(value)])
        argv.extend(['--source-digest',m.prior.source_digest(sources),'--output',str(ROOT/'var/t610-unittest/report.json')])
        with patch.object(m,'verify_source_commit'),patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'fixture')), \
            patch.object(m.prior,'no_symlink',side_effect=lambda p:p), \
            patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')), \
            patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')), \
            patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('console')), \
            patch.object(m.shared,'ReportWriter',side_effect=AssertionError('output')),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.main(argv),0);self.assertEqual(m.main(['--print-source-digest']),0)
            with self.assertRaises(SystemExit) as help_exit:m.main(['--help'])
            self.assertEqual(help_exit.exception.code,0)
        self.assertIn('preflight_passed',out.getvalue());self.assertFalse((ROOT/'var/t610-unittest').exists())


if __name__=='__main__':unittest.main()
