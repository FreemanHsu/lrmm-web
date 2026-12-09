"""T1046 synthetic fixtures only. No actual inputs, credentials, SQL or network."""
import contextlib
import copy
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_tree_handoff_save as m
import check_quest2_completion_save as older
import quest_handoff


def fixture(mode='before', count=None):
    now = datetime.now(timezone.utc)
    stamp = lambda seconds: (now + timedelta(seconds=seconds)).isoformat()
    args = SimpleNamespace(mode=mode, source_commit='b'*40, live_source_commit='a'*40, offline_epoch=102,
        live_report=Path('/synthetic/report'), live_report_sha256='c'*64,
        offline_state=Path('/synthetic/offline'), offline_state_sha256='d'*64,
        root_verification=Path('/synthetic/proof'), root_verification_sha256='e'*64,
        root_lease=Path('/synthetic/lease'), root_lease_sha256='f'*64,
        setup_doc=Path('/synthetic/never-read-credentials'), before_report=None, before_report_sha256=None)
    terminal = dict(mode='standalone', phase='offline', ready=False, connected=False, epoch=102,
        retry=0, world=None, pending=None, character_selection=None, bridge_ms=123,
        transport=dict(last_close=dict(epoch=101, complete=True, roles=['login','manager','zone']),
            manager_login_result=None, zone_port=None, zone_connections=0, handoffs=[]))
    data = dict(identity_before=[[1,2,int(m.model.SERIAL),0,1]], identity_after=[[1,2,int(m.model.SERIAL),0,1]],
        quest_schema=[], quest_log=[[1,2,100,200,1],[2,2,300,None,1]],
        hidden_switches=[[9,1,None],[61,0,0],[1001,1,0]])
    if count is not None: data['hidden_switches'].insert(1,[10,count,None])
    for table, columns in m.model.selected.COLUMNS.items():
        for index, column in enumerate(columns,1):
            is_time = column.endswith('_time')
            data['quest_schema'].append([m.model.selected.TAGS[table]*100+index,index,
                6 if is_time else 4, 0 if is_time else 1, 1 if is_time or column=='success_count' else 0])
    report = dict(tool='T1046-root-input', mode=mode, actual_game_server=True, synthetic_events=False,
        character=m.model.CHARACTER, source_commit=args.live_source_commit, terminal_state=copy.deepcopy(terminal))
    proof = dict(report_sha256=args.live_report_sha256, terminal_sha256=args.offline_state_sha256,
        source_commit=args.live_source_commit, mode=mode, offline_checked_utc=stamp(-1),
        handoff_not_yet_attempted=True, **{k:True for k in m.model.PROOF_FLAGS})
    lease = dict(owner='root', status='active', character=m.model.NAME, slot=2, serial=m.model.SERIAL,
        source_commit=args.source_commit, live_source_commit=args.live_source_commit, mode=mode,
        offline_epoch=args.offline_epoch, offline_retry=0, offline_state_sha256=args.offline_state_sha256,
        live_report_sha256=args.live_report_sha256, root_verification_sha256=args.root_verification_sha256,
        gateway_stopped=True, account_ref='configured test account (not emitted)', purpose='T1046 synthetic',
        expected_end='normal logout', issued_utc=stamp(-5), offline_checked_utc=stamp(-1), expires_utc=stamp(600))
    inputs = {args.live_report:report,args.offline_state:terminal,args.root_verification:proof,args.root_lease:lease}
    if mode == 'after':
        args.before_report=Path('/synthetic/before');args.before_report_sha256='1'*64
        before = dict(tool='T1046', mode='before', status='selected_fields_observed', inspection_complete=True,
            observation_provisional=False, console_logged_out=True, source_hashes_stable=True,root_action_required=False,
            queries_dispatched=5,console_completed_steps=5,console_sessions_started=1,retries=0,offline_epoch=100,
            queries=[q for _,q in m.QUERY_PLAN], observed_start_utc=stamp(-100),observed_end_utc=stamp(-90),
            step_observations={k:m.observation(k,'complete',v) for k,v in data.items()},
            comparison=m.model.comparison(data,{},dict(mode='before')))
        inputs[args.before_report]=before
        request_id='00000000-0000-4000-8000-000000000001'
        intent=m.model.TreeHandoffIntent(request_id,npc=3,sequence=20)
        intent.mark_write_started(sequence=25)
        raw=b'\xa7\x03\x00\x01\x00\x00'+quest_handoff.HANDOFF_TEXT.encode('gb18030')+b'\0'
        intent.observe(raw,sequence=26)
        report['handoff']=dict(body=dict(epoch=101,request_id=request_id,npc_key='5:3',expected_resource=251,
            revision=4,baseline_digest='2'*64),receipt=intent.public(),raw_a7_hex=raw.hex(),
            character=m.model.CHARACTER,map='017',http_attempts=1,a6_send_count_delta=1,
            write_observed_utc=stamp(-60),result_observed_utc=stamp(-59))
        for target in (report,proof):
            target.update(execution_report_sha256='3'*64,time_source_sha256='4'*64)
        for target in (report,proof,lease): target['before_report_sha256']=args.before_report_sha256
        proof.update(handoff_request_id=request_id,**{k:True for k in ('before_report_actual_verified',
            'unique_handoff_verified','original_result_verified','interval_exclusive_verified','time_mapping_verified')})
        rows=data['hidden_switches']
        if count is None:rows.insert(1,[10,1,None])
        else:rows[1][1]=(count+1)&65535
    with patch.object(m.safe,'read_json',side_effect=lambda path,*unused:(inputs[path],'synthetic')):
        expected=m.read_inputs(args)
    return args,expected,data,inputs


class Stream:
    def __init__(self,data,broken=False):
        self.sent=[];self.closed=False;self.broken=broken;self.replies=[]
        for index,(step,_) in enumerate(m.QUERY_PLAN):
            self.replies.extend([dict(kind='ready',index=index),dict(kind='rows',index=index,frame='complete',rows=data[step])])
        self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,completed=5,stopped=False,diagnostic=None))
    def send(self,value):
        self.sent.append(value)
        if value=='STOP\n':self.replies=[]
    def receive(self):
        if self.broken and len(self.replies)==1:raise ValueError('synthetic unknown exit')
        if not self.replies:raise ValueError('synthetic stopped')
        return self.replies.pop(0)
    def close(self):self.closed=True
    def finish(self):pass


class Tests(unittest.TestCase):
    def inspect(self,data=None,mode='before',broken=False,missing=None,drift=None):
        args,expected,default,_=fixture(mode);data=default if data is None else data
        result=dict(inspection_complete=False,observation_provisional=True)
        stream=Stream(data,broken);checkpoints=[]
        if missing is not None:stream.replies[missing*2+1]['frame']='missing'
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'verify_source_commit',None),(m.safe,'persistent_epoch',{'epoch_high_water':102}),
                (m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream)):
                stack.enter_context(patch.object(target,name,return_value=value))
            stack.enter_context(patch.object(m,'read_inputs',return_value=expected,
                side_effect=[expected]*6+[{}] if drift=='input' else None))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={},
                side_effect=[{}]*6+[{'changed':True}] if drift=='source' else None))
            try:m.inspect_save(result,args,{},expected,lambda:checkpoints.append((copy.deepcopy(result),list(stream.sent))))
            except ValueError:return result,stream,checkpoints,False
        return result,stream,checkpoints,True

    def test_five_once_checkpoint_before_dispatch(self):
        result,stream,points,ok=self.inspect(mode='after')
        self.assertTrue(ok);self.assertEqual(result['queries_dispatched'],5)
        self.assertEqual(result['console_sessions_started'],1)
        self.assertEqual(stream.sent,['CONTINUE '+str(i)+'\n' for i in range(5) for _ in range(2)])
        for i in range(5):
            self.assertTrue(any(r.get('queries_dispatched')==i+1 and 'CONTINUE '+str(i)+'\n' not in sent for r,sent in points))
        self.assertTrue(stream.closed);self.assertFalse(result['observation_provisional'])
        self.assertTrue(result['comparison']['switch10_single_addw_compatible'])
        for flag in ('hidden_delta_verified','hidden_write_verified','persistence_verified','vm_preconditions_verified',
                     'atomic_multi_table_save_verified','save_barrier_verified','crash_durability_verified'):
            self.assertIs(result['comparison'][flag],False)

    def test_counts_absence_zero_repeat_wrap_and_null(self):
        for count in (None,0,7,65535):
            _,expected,data,_=fixture('after',count)
            result=m.model.comparison(data,{},expected)
            self.assertTrue(result['switch10_single_addw_compatible'])
            self.assertEqual(result['switch10_modular_delta'],None if count is None else 1)
            self.assertEqual(result['switch10_expected_if_single_addw'],1 if count is None else (count+1)&65535)
            self.assertIsNone(result['hidden_switches']['10']['success_time'])
            data['hidden_switches'][1][1]=17
            self.assertFalse(m.model.comparison(data,{},expected)['switch10_single_addw_compatible'])
        _,expected,data,_=fixture('before',7)
        data['hidden_switches'][1][1]=None
        self.assertIsNone(m.model.comparison(data,{},expected)['hidden_switches']['10']['success_count'])
        # Static script conditions are NOT imposed on a database preimage.
        data['hidden_switches']=[[9,0,None],[10,22,0],[61,9,None]]
        self.assertTrue(m.model.comparison(data,{},expected)['public_tasks_match'])

    def test_strict_identity_duplicates_rows_and_schema(self):
        _,_,original,_=fixture()
        variants=[]
        for step in ('identity_before','identity_after'):
            for column in range(5):
                d=copy.deepcopy(original);d[step][0][column]+=1;variants.append(d)
            for value in ([],original[step]*2):
                d=copy.deepcopy(original);d[step]=value;variants.append(d)
        for step in ('quest_schema','quest_log','hidden_switches'):
            d=copy.deepcopy(original);d[step]+=d[step][:1];variants.append(d)
        for value in (True,-1,65536):
            d=copy.deepcopy(original);d['hidden_switches'][0][1]=value;variants.append(d)
        for d in variants:
            with self.assertRaises(ValueError):m.model.selected_image(d)

    def test_each_failure_stops_next_query(self):
        for index,(step,_) in enumerate(m.QUERY_PLAN):
            _,_,data,_=fixture()
            if step=='quest_schema':data[step].pop()
            elif step=='hidden_switches':data[step][0][0]=8
            else:data[step][0][0]=999
            for change,missing in ((data,None),(None,index)):
                result,stream,_,ok=self.inspect(change,missing=missing)
                self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],index+1)
                self.assertNotIn('CONTINUE '+str(index+1)+'\n',stream.sent)
                self.assertFalse(result['inspection_complete'])

    def test_unknown_exit_and_final_drift_no_retry(self):
        for options in (dict(broken=True),dict(drift='source'),dict(drift='input')):
            result,stream,_,ok=self.inspect(**options)
            self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],5)
            self.assertEqual(result['console_sessions_started'],1)
            self.assertTrue(result['observation_provisional'])
        result,_,_,_=self.inspect(broken=True)
        self.assertFalse(result['console_logged_out']);self.assertTrue(result['root_action_required'])

    def test_root_bindings_and_fresh_lease(self):
        args,_,_,inputs=fixture('after')
        changes=[(args.root_lease,k,None) for k in inputs[args.root_lease]]
        changes += [(args.root_verification,k,False) for k in m.model.PROOF_FLAGS]
        changes += [(args.root_verification,k,False) for k in ('unique_handoff_verified','time_mapping_verified','interval_exclusive_verified')]
        changes += [(args.live_report,'execution_report_sha256','0'*64),(args.root_verification,'time_source_sha256','0'*64),
                    (args.live_report,'before_report_sha256','0'*64),(args.offline_state,'retry',2),
                    (args.root_lease,'expires_utc','2000-01-01T00:00:00Z')]
        for path,key,value in changes:
            altered=copy.deepcopy(inputs);altered[path][key]=value
            with patch.object(m.safe,'read_json',side_effect=lambda p,*unused:(altered[p],'synthetic')):
                with self.assertRaises((ValueError,KeyError,TypeError)):m.read_inputs(args)

    def test_before_report_must_match_frames_and_complete_console(self):
        args,_,_,inputs=fixture('after');before=inputs[args.before_report]
        for key,value in (('mode','after'),('inspection_complete',False),('console_logged_out',False),
            ('queries_dispatched',4),('retries',1),('observation_provisional',True)):
            report=copy.deepcopy(before);report[key]=value
            with self.assertRaises(ValueError):m.model.before_image(report)
        report=copy.deepcopy(before);report['comparison']['hidden_switches']['10']['present']=True
        with self.assertRaises(ValueError):m.model.before_image(report)

    def test_unique_original_a7_receipt_and_time_order(self):
        args,_,_,inputs=fixture('after');action=inputs[args.live_report]['handoff']
        for mutate in (lambda a:a.__setitem__('http_attempts',2),lambda a:a.__setitem__('a6_send_count_delta',0),
            lambda a:a.__setitem__('raw_a7_hex',None),lambda a:a['receipt'].__setitem__('hidden_write_verified',True),
            lambda a:a['receipt'].__setitem__('prior_session',True),lambda a:a['receipt'].__setitem__('write_sequence',26),
            lambda a:a['body'].__setitem__('request_id','bad'),lambda a:a['body'].__setitem__('expected_resource',True),
            lambda a:a.__setitem__('raw_a7_hex','a70400'+a['raw_a7_hex'][6:]),
            lambda a:a.__setitem__('result_observed_utc','2000-01-01T00:00:00Z')):
            changed=copy.deepcopy(action);mutate(changed)
            with self.assertRaises(ValueError):m.model.handoff_result(changed)
        unknown=copy.deepcopy(action);unknown['raw_a7_hex']=None
        unknown['receipt'].update(status='unconfirmed',observed=None)
        self.assertEqual(m.model.handoff_result(unknown)['status'],'unconfirmed')
        unexpected=copy.deepcopy(action);unexpected['raw_a7_hex']='a703000100007800'
        intent=m.model.TreeHandoffIntent(action['body']['request_id'],npc=3,sequence=20)
        intent.mark_write_started(sequence=25);intent.observe(bytes.fromhex(unexpected['raw_a7_hex']),sequence=26)
        unexpected['receipt']=intent.public()
        self.assertEqual(m.model.handoff_result(unexpected)['status'],'unexpected_reply')

    def test_namespace_fixed_plan_and_strict_null_parser(self):
        for name in ('inspect_save','verify_source_commit'):
            self.assertIs(getattr(m,name).__code__,getattr(m.accepted_driver,name).__code__)
            self.assertIs(getattr(m,name).__globals__,vars(m))
        snapshots=[dict(vars(module)) for module in (m.accepted_driver,older)]
        self.inspect()
        for module,snapshot in zip((m.accepted_driver,older),snapshots):
            self.assertEqual(set(vars(module)),set(snapshot))
            for key,value in snapshot.items():self.assertIs(vars(module)[key],value)
        self.assertEqual(len(m.QUERY_PLAN),5)
        self.assertNotIn('FROM gamedata.u_item',m.REMOTE)
        for _,query in m.QUERY_PLAN:self.assertTrue(query.startswith('SELECT '))
        class ControlledFailure(Exception):pass
        namespace=dict(re=m.re,ControlledFailure=ControlledFailure)
        exec('def parse(output):\n'+m.FRAME_BODY+'\n    return result_frame,rows',namespace)
        self.assertEqual(namespace['parse']('LRMM_ROWS_BEGIN\n9\tNULL\t0\nLRMM_QUERY_DONE:0')[1],[[9,None,0]])
        with self.assertRaises(ControlledFailure):namespace['parse']('LRMM_ROWS_BEGIN\ninvalid\nLRMM_QUERY_DONE:0')
        compile(m.REMOTE.replace('PAYLOAD','{}',1),'<synthetic remote>','exec')

    def test_offline_modes_no_credential_registry_network_or_output(self):
        for mode in ('before','after'):
            args,_,_,inputs=fixture(mode);sources=m.source_fingerprints()
            argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped']
            for key,value in vars(args).items():
                if value is not None:argv.extend(['--'+key.replace('_','-'),str(value)])
            argv.extend(['--source-digest',m.prior.source_digest(sources),'--output',str(ROOT/'var/t1046/synthetic.json')])
            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.object(m,'verify_source_commit'))
                stack.enter_context(patch.object(m.safe,'read_json',side_effect=lambda p,*unused:(inputs[p],'synthetic')))
                stack.enter_context(patch.object(m.prior,'no_symlink',side_effect=lambda p:p))
                for target,name in ((m.prior,'load_credentials'),(m.safe,'persistent_epoch'),
                    (m.shared,'ConsoleStream'),(m.shared,'ReportWriter')):
                    stack.enter_context(patch.object(target,name,side_effect=AssertionError(name)))
                output=stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                self.assertEqual(m.main(argv),0)
                self.assertEqual(m.main(['--print-source-digest']),0)
                with self.assertRaises(SystemExit) as end:m.main(['--help'])
                self.assertEqual(end.exception.code,0)
                self.assertEqual(m.main(argv+['--execute-fixed-queries']),1)
                self.assertIn('preflight_passed',output.getvalue())
        self.assertFalse((ROOT/'var/t1046/synthetic.json').exists())

    def test_import_source_inventory(self):
        code="import sys,json;sys.path.insert(0,'tools');import check_tree_handoff_save;print(json.dumps([getattr(m,'__file__',None) for m in tuple(sys.modules.values())]))"
        done=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,text=True,check=True)
        for path in json.loads(done.stdout):
            if path and Path(path).is_relative_to(ROOT):self.assertIn(str(Path(path).relative_to(ROOT)),m.SOURCE_NAMES)


if __name__=='__main__':unittest.main()
