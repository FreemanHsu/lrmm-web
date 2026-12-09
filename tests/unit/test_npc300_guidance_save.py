"""T1061 synthetic original-schema/controlled-result fixtures; never actual I/O."""
import contextlib
import copy
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_npc300_guidance_save as m
import check_tree_handoff_save as old
import npc300_guidance as pure


def fixture(mode='before',branch='no_pass',quests=None,ask=False):
    now=datetime.now(timezone.utc)
    stamp=lambda n:(now+timedelta(seconds=n)).isoformat()
    args=SimpleNamespace(mode=mode,source_commit='b'*40,live_source_commit='a'*40,offline_epoch=102,
        live_report=Path('/synthetic/report'),live_report_sha256='c'*64,
        offline_state=Path('/synthetic/offline'),offline_state_sha256='d'*64,
        root_verification=Path('/synthetic/proof'),root_verification_sha256='e'*64,
        root_lease=Path('/synthetic/lease'),root_lease_sha256='f'*64,
        setup_doc=Path('/synthetic/never-read'),before_report=None,before_report_sha256=None)
    terminal=dict(mode='standalone',phase='offline',ready=False,connected=False,epoch=102,retry=0,
        world=None,pending=None,character_selection=None,bridge_ms=123,
        transport=dict(last_close=dict(epoch=101,complete=True,roles=['login','manager','zone']),
            manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]))
    quests={} if quests is None else quests
    rows=[[int(k),v,0,None,0] for k,v in sorted(quests.items()) if k in ('165','167')]
    data=dict(identity_before=[[1,2,int(m.model.SERIAL),0,1]],identity_after=[[1,2,int(m.model.SERIAL),0,1]],
        quest_schema=[[101,1,4,1,0],[102,2,1,1,0],[103,3,2,1,0],[104,4,1,1,0],
            [105,5,6,0,0],[106,6,6,0,0],[107,7,2,1,0]],quest_log=rows)
    report=dict(tool='T1061-root-input',mode=mode,actual_game_server=True,synthetic_events=False,
        character=m.model.CHARACTER,source_commit=args.live_source_commit,terminal_state=copy.deepcopy(terminal))
    proof=dict(report_sha256=args.live_report_sha256,terminal_sha256=args.offline_state_sha256,
        source_commit=args.live_source_commit,mode=mode,offline_checked_utc=stamp(-1),
        guidance_not_yet_attempted=True,**{k:True for k in m.model.PROOF_FLAGS})
    lease=dict(owner='root',status='active',character=m.model.NAME,slot=2,serial=m.model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,mode=mode,offline_epoch=102,
        offline_retry=0,offline_state_sha256=args.offline_state_sha256,live_report_sha256=args.live_report_sha256,
        root_verification_sha256=args.root_verification_sha256,gateway_stopped=True,
        account_ref='configured test account (not emitted)',purpose='T1061 synthetic',expected_end='normal logout',
        issued_utc=stamp(-5),offline_checked_utc=stamp(-1),expires_utc=stamp(600))
    inputs={args.live_report:report,args.offline_state:terminal,args.root_verification:proof,args.root_lease:lease}
    if mode=='after':
        args.before_report=Path('/synthetic/before'); args.before_report_sha256='1'*64
        inputs[args.before_report]=dict(tool='T1061',mode='before',status='selected_fields_observed',inspection_complete=True,
            observation_provisional=False,console_logged_out=True,source_hashes_stable=True,root_action_required=False,
            queries_dispatched=4,console_completed_steps=4,console_sessions_started=1,retries=0,offline_epoch=100,
            queries=[q for _,q in m.QUERY_PLAN],observed_start_utc=stamp(-100),observed_end_utc=stamp(-90),
            step_observations={k:m.observation(k,'complete',v) for k,v in data.items()},
            comparison=m.model.comparison(data,{},dict(mode='before')))
        actions=[]
        current=copy.deepcopy(quests)
        for i,(action,b) in enumerate([('check_passage',branch)]+([('ask_guidance','guidance')] if ask else [])):
            expected=dict(quests=current,gold=100,inventory=dict(pocket={},equipment={}))
            intent=pure.GuidanceIntent('synthetic-'+str(i),action,expected,npc=3,sequence=20+10*i)
            intent.mark_write_started(sequence=25+10*i)
            final=pure.expected_quests(action,expected,b)
            packets=[]; sequence=25+10*i
            for key,value in final.items():
                if current.get(key)!=value:
                    sequence+=1; body=struct.pack('<BHB',0x42,int(key),value)
                    intent.observe(body,sequence=sequence);packets.append(dict(original_index=sequence,received_ms=sequence*10,replay_sequence=sequence,body_hex=body.hex()))
            sequence+=1; body=pure._reply_bytes(3,b)
            intent.observe(body,sequence=sequence);packets.append(dict(original_index=sequence,received_ms=sequence*10,replay_sequence=sequence,body_hex=body.hex()))
            receipt=dict(intent.public(),epoch=101,npc_key='5:3',revision=4+i,write_started=True)
            actions.append(dict(body=dict(epoch=101,request_id='synthetic-'+str(i),npc_key='5:3',expected_resource=300,
                revision=4+i,action=action,expected=expected),receipt=receipt,packets=packets,epoch=101,
                character=m.model.CHARACTER,map='113',http_attempts=1,a6_send_count_delta=1,
                write_observed_utc=stamp(-60+10*i),result_observed_utc=stamp(-59+10*i)))
            current=final
        report['guidance_actions']=actions
        for target in (report,proof):target.update(execution_report_sha256='3'*64,time_source_sha256='4'*64)
        for target in (report,proof,lease):target['before_report_sha256']=args.before_report_sha256
        proof.update(guidance_request_ids=[a['body']['request_id'] for a in actions],
            **{k:True for k in ('before_report_actual_verified','unique_guidance_actions_verified','original_result_verified',
                'interval_exclusive_verified','time_mapping_verified')})
        data['quest_log']=[[int(k),v,0,None,0] for k,v in sorted(current.items()) if k in ('165','167')]
    with patch.object(m.safe,'read_json',side_effect=lambda p,*unused:(inputs[p],'synthetic')):expected=m.read_inputs(args)
    return args,expected,data,inputs


def shutdown_proof(args, terminal):
    event=dict(id=246,type='phase',bridge_ms=terminal['bridge_ms']+1,
        epoch=terminal['epoch']+1,phase='offline',retry=terminal['retry'])
    raw=b'{"historical":"synthetic only"}\n'+json.dumps(event).encode()+b'\n'
    registry=dict(schema='lrmm-starter-reward-registry-v1',revision=1,
        epoch_high_water=event['epoch'],epoch_state='ready',legacy_digest=None,characters={})
    registry_raw=json.dumps(registry).encode()
    proof=dict(kind='normal_offline_logout_plus_one',api_offline_epoch=terminal['epoch'],
        api_offline_retry=terminal['retry'],api_offline_sha256=args.offline_state_sha256,
        normal_shutdown_verified=True,journal_path=m.model.SHUTDOWN_JOURNAL,journal_sha256=m.sha(raw),
        journal_bytes=len(raw),last_event=event,registry_path=m.model.SHUTDOWN_REGISTRY,
        registry_sha256=m.sha(registry_raw),registry_epoch=event['epoch'])
    return proof,raw,registry_raw


class Stream:
    def __init__(self,data,broken=False):
        self.sent=[];self.closed=False;self.broken=broken;self.replies=[]
        for i,(step,_) in enumerate(m.QUERY_PLAN):
            self.replies.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,frame='complete',rows=data[step])])
        self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,completed=4,stopped=False,diagnostic=None))
    def send(self,value):
        self.sent.append(value)
        if value=='STOP\n':self.replies=[]
    def receive(self):
        if self.broken and len(self.replies)==1:raise ValueError('password=SYNTHETIC_SECRET')
        if not self.replies:raise ValueError('stopped')
        return self.replies.pop(0)
    def close(self):self.closed=True
    def finish(self):pass


class Tests(unittest.TestCase):
    def inspect(self,data=None,broken=False,missing=None,drift=False,mode='after',shutdown=None):
        args,expected,default,_=fixture(mode,ask=True);data=default if data is None else data
        if shutdown is not None:expected['gateway_shutdown']=shutdown
        result=dict(inspection_complete=False,observation_provisional=True)
        stream=Stream(data,broken);points=[]
        if missing is not None:stream.replies[missing*2+1]['frame']='missing'
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'verify_source_commit',None),(m.safe,'persistent_epoch',{'epoch_high_water':102}),
                (m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream)):
                stack.enter_context(patch.object(target,name,return_value=value))
            stack.enter_context(patch.object(m,'read_inputs',return_value=expected,
                side_effect=[expected]*5+[{}] if drift else None))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={}))
            try:m.inspect_save(result,args,{},expected,lambda:points.append((copy.deepcopy(result),list(stream.sent))))
            except ValueError:return result,stream,points,False
        return result,stream,points,True

    def test_four_queries_checkpoint_normal_exit(self):
        result,stream,points,ok=self.inspect();self.assertTrue(ok)
        self.assertEqual(stream.sent,['CONTINUE '+str(i)+'\n' for i in range(4) for _ in range(2)])
        for i in range(4):self.assertTrue(any(r.get('queries_dispatched')==i+1 and 'CONTINUE '+str(i)+'\n' not in sent for r,sent in points))
        self.assertTrue(stream.closed);self.assertFalse(result['observation_provisional'])
        for key in ('persistence_verified','save_barrier_verified','full_save_verified','lua_function_return_verified','timestamp_is_server_ack'):
            self.assertIs(result['comparison'][key],False)

    def test_missing_null_zero_any_u8_and_no_before_rule(self):
        for state in (0,1,2,3,200,255):
            _,expected,data,_=fixture(quests={'165':state})
            image=m.model.comparison(data,{},expected)['public_logs']
            self.assertEqual(image['165']['quest_state'],state)
            self.assertEqual(image['165']['end_count'],0);self.assertEqual(image['165']['start_time'],0)
            self.assertFalse(image['167']['present']);self.assertIsNone(image['167']['quest_index'])
        _,expected,data,_=fixture(quests={'165':1})
        data['quest_schema'][-1][-1]=1;data['quest_log'][0][-1]=None
        self.assertIsNone(m.model.comparison(data,{},expected)['public_logs']['165']['end_count'])
        fixture(quests={str(i):255 for i in range(200)})  # Observation does not impose web capacity.
        with self.assertRaises(ValueError):fixture('after',quests={str(i):1 for i in range(200)},ask=True)

    def test_all_branches_visible_compatibility_not_timestamp_prediction(self):
        for state in (None,0,1,2,255):
            quests={} if state is None else {'165':state,'167':state}
            for branch,ask in (('pass',False),('no_pass',False),('no_pass',True)):
                _,expected,data,_=fixture('after',branch,quests,ask)
                comp=m.model.comparison(data,{},expected)
                self.assertTrue(comp['database_after_matches_visible_result'])
                self.assertTrue(comp['public_tasks_match']);self.assertTrue(comp['selected_observation_valid'])
                data['quest_log']=[[165,200,123,456,99]]
                altered=m.model.comparison(data,{},expected)
                self.assertFalse(altered['database_after_matches_visible_result'])
                self.assertFalse(altered['public_tasks_match']);self.assertTrue(altered['selected_observation_valid'])
                self.assertFalse(altered['persistence_verified']);self.assertTrue(altered['differences'])

    def test_strict_rows_schema_identity(self):
        _,_,original,_=fixture(quests={'165':255})
        variants=[]
        for step in ('identity_before','identity_after'):
            for column in range(5):
                data=copy.deepcopy(original);data[step][0][column]+=1;variants.append(data)
        for step in ('quest_schema','quest_log'):
            data=copy.deepcopy(original);data[step]+=data[step][:1];variants.append(data)
        for value in (True,-1,256,None):
            data=copy.deepcopy(original);data['quest_log'][0][1]=value;variants.append(data)
        for data in variants:
            with self.assertRaises(ValueError):m.model.selected_image(data)

    def test_each_frame_failure_and_unknown_exit_no_retry_secrets(self):
        for i in range(4):
            result,stream,_,ok=self.inspect(missing=i);self.assertFalse(ok)
            self.assertEqual(result['queries_dispatched'],i+1)
            self.assertNotIn('CONTINUE '+str(i+1)+'\n',stream.sent)
        for opts in (dict(broken=True),dict(drift=True)):
            result,stream,_,ok=self.inspect(**opts);self.assertFalse(ok)
            self.assertEqual(result['console_sessions_started'],1);self.assertTrue(result['observation_provisional'])
            self.assertNotIn('SYNTHETIC_SECRET',json.dumps(result))
        self.assertIsNone(m.observation('quest_log','complete',[[165,'password=SYNTHETIC_SECRET',0,0,0]])['rows'])

    def test_fresh_lease_root_source_and_old_before_bindings(self):
        args,_,_,inputs=fixture('after',ask=True)
        changes=[(args.root_lease,k,None) for k in inputs[args.root_lease]]
        changes += [(args.root_verification,k,False) for k in m.model.PROOF_FLAGS]
        changes += [(args.root_lease,'expires_utc','2000-01-01T00:00:00Z'),
            (args.live_report,'execution_report_sha256','0'*64),(args.before_report,'console_logged_out',False),
            (args.before_report,'offline_epoch',101),(args.before_report,'queries_dispatched',5),
            (args.root_verification,'guidance_request_ids',['old'])]
        for path,key,value in changes:
            altered=copy.deepcopy(inputs);altered[path][key]=value
            with patch.object(m.safe,'read_json',side_effect=lambda p,*unused:(altered[p],'synthetic')):
                with self.assertRaises((ValueError,KeyError,TypeError)):m.read_inputs(args)

    def test_original_packets_receipt_unique_actions_and_continuity(self):
        args,_,_,inputs=fixture('after',ask=True)
        original=inputs[args.live_report]['guidance_actions']
        mutations=[lambda a:a[0].__setitem__('http_attempts',2),lambda a:a[0]['receipt'].__setitem__('prior_session',True),
            lambda a:a[0]['receipt'].__setitem__('epoch',99),lambda a:a[0].__setitem__('packets',[]),
            lambda a:a[0]['packets'][0].__setitem__('replay_sequence',25),
            lambda a:a[1]['body']['expected']['quests'].__setitem__('167',1),
            lambda a:a[1]['packets'].reverse(),lambda a:a.append(copy.deepcopy(a[0])),
            lambda a:a[0]['packets'].append(dict(original_index=29,received_ms=290,replay_sequence=27,body_hex='42a50002')),
            lambda a:a[1]['receipt'].__setitem__('persistence_verified',True)]
        for mutate in mutations:
            actions=copy.deepcopy(original);mutate(actions)
            with self.assertRaises(ValueError):m.model.guidance_results(actions)
        # A7 first is legal when required42 has yet to arrive.
        args,_,_,inputs=fixture('after',branch='pass',quests={'165':1,'167':1})
        action=inputs[args.live_report]['guidance_actions'][0]
        action['packets']=[action['packets'][2],action['packets'][1],action['packets'][0]]
        for i,p in enumerate(action['packets'],26):p.update(original_index=i,received_ms=i*10,replay_sequence=i)
        self.assertEqual(m.model.action_result(action)['branch'],'pass')

    def test_exact_complete_host_receipt_and_revision(self):
        args,_,_,inputs=fixture('after',ask=True)
        original=inputs[args.live_report]['guidance_actions'][0]
        for field in ('epoch','npc_key','revision','write_started'):
            action=copy.deepcopy(original);action['receipt'].pop(field)
            with self.subTest(missing=field),self.assertRaises(ValueError):m.model.action_result(action)
        for field,value in (('write_started',False),('write_started',1),('npc_key','5:4'),
            ('revision',5),('revision',True),('save_verified',True),('prior_session',True),('prior_session',0)):
            action=copy.deepcopy(original);action['receipt'][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):m.model.action_result(action)
        for revision in (0,-1,True,2**53):
            action=copy.deepcopy(original)
            action['body']['revision']=action['receipt']['revision']=revision
            with self.subTest(revision=revision),self.assertRaises(ValueError):m.model.action_result(action)
        for revision in (1,2**53-1):
            action=copy.deepcopy(original)
            action['body']['revision']=action['receipt']['revision']=revision
            self.assertEqual(m.model.action_result(action)['branch'],'no_pass')
        action=copy.deepcopy(original);action['receipt']['prior_session']=False
        self.assertEqual(m.model.action_result(action)['branch'],'no_pass')

    def test_public_match_is_real_at_every_checkpoint_and_on_failure(self):
        _,expected,before,_=fixture()
        self.assertIsNone(m.model.comparison(before,{},expected)['public_tasks_match'])
        result,_,points,ok=self.inspect(mode='before');self.assertTrue(ok)
        for visible in [result]+[r for r,_ in points if 'comparison' in r]:
            self.assertIsNone(visible['comparison']['public_tasks_match'])
            self.assertTrue(visible['comparison']['selected_observation_valid'])
        _,_,data,_=fixture('after',ask=True)
        data['quest_log']=[[165,2,0,None,0]]  # Legal observation, unlike the visible result1.
        for broken in (False,True):
            result,_,points,ok=self.inspect(data=data,broken=broken)
            self.assertEqual(ok,not broken)
            for visible in [result]+[r for r,_ in points if 'comparison' in r]:
                self.assertFalse(visible['comparison']['public_tasks_match'])
                self.assertTrue(visible['comparison']['selected_observation_valid'])
                self.assertFalse(visible['comparison']['persistence_verified'])
            self.assertEqual(result['inspection_complete'],not broken)

    def test_shutdown_proof_exact_plus_one_and_bound_inputs(self):
        args,_,_,inputs=fixture()
        terminal=inputs[args.offline_state]
        proof,_,_=shutdown_proof(args,terminal)
        inputs[args.root_verification]['gateway_shutdown']=proof
        with patch.object(m.safe,'read_json',side_effect=lambda p,*unused:(inputs[p],'synthetic')):
            self.assertEqual(m.read_inputs(args)['gateway_shutdown'],proof)
        changes=[(key,None) for key in proof]+[('registry_epoch',104),('api_offline_epoch',101),
            ('api_offline_retry',1),('api_offline_sha256','0'*64),('journal_path','elsewhere'),
            ('registry_path','elsewhere'),('journal_bytes',2**30+1),('normal_shutdown_verified',False)]
        for key,value in changes:
            altered=copy.deepcopy(proof);altered[key]=value
            with self.subTest(key=key,value=value),self.assertRaises((ValueError,TypeError)):
                m.model.validate_shutdown(altered,terminal,args.offline_state_sha256)
        for key,value in (('epoch',104),('retry',1),('phase','online'),('type','snapshot'),
            ('bridge_ms',122),('bridge_ms',float('inf')),('id',True),('extra',None)):
            altered=copy.deepcopy(proof);altered['last_event'][key]=value
            with self.subTest(event=key,value=value),self.assertRaises((ValueError,TypeError)):
                m.model.validate_shutdown(altered,terminal,args.offline_state_sha256)

    def test_shutdown_frozen_files_and_old_equal_guard(self):
        args,_,_,inputs=fixture();proof,raw,registry_raw=shutdown_proof(args,inputs[args.offline_state])
        with tempfile.TemporaryDirectory(dir='/private/tmp') as directory:
            root=Path(directory)
            journal=root/m.model.SHUTDOWN_JOURNAL;registry=root/m.model.SHUTDOWN_REGISTRY
            journal.parent.mkdir(parents=True);registry.parent.mkdir(parents=True)
            journal.write_bytes(raw);registry.write_bytes(registry_raw)
            with patch.object(m,'ROOT',root),patch.object(m.safe,'ROOT',root):
                self.assertEqual(m.shutdown_registry(proof)['epoch_high_water'],103)
                with self.assertRaises(ValueError):m.safe.persistent_epoch(102)  # No proof is still strict.
                self.assertEqual(m.safe.persistent_epoch(103)['epoch_high_water'],103)
                large=b' '*(2*1024*1024+31)+b'\n'+raw
                journal.write_bytes(large)
                large_proof=dict(proof,journal_sha256=m.sha(large),journal_bytes=len(large))
                with patch.object(Path,'read_bytes',side_effect=AssertionError('No whole journal read')):
                    self.assertEqual(m.shutdown_registry(large_proof)['journal_bytes'],len(large))
                for changed in (raw+b'\n',raw.replace(b'synthetic',b'SYNTHETIC')):
                    journal.write_bytes(changed)
                    with self.assertRaises(ValueError):m.shutdown_registry(proof)
                journal.write_bytes(raw)
                for key,value in (('epoch_high_water',104),('epoch_state','advancing'),('revision',2)):
                    altered=json.loads(registry_raw);altered[key]=value
                    registry.write_text(json.dumps(altered))
                    with self.assertRaises(ValueError):m.shutdown_registry(proof)
                registry.write_bytes(registry_raw)
                # Even recomputed frozen SHA cannot authorize a wrong final line.
                for changed in (raw[:-1],raw+b'{"type":"other"}\n'):
                    journal.write_bytes(changed);altered=dict(proof,journal_sha256=m.sha(changed),journal_bytes=len(changed))
                    with self.assertRaises(ValueError):m.shutdown_registry(altered)
                journal.write_bytes(raw)
                linked=journal.with_suffix('.original');journal.rename(linked);journal.symlink_to(linked)
                with self.assertRaises(ValueError):m.shutdown_registry(proof)

    def test_shutdown_sampled_every_time_isolated_and_stops_drift(self):
        args,_,_,inputs=fixture();proof,_,_=shutdown_proof(args,inputs[args.offline_state])
        registry=dict(epoch_high_water=103,epoch_state='ready',sha256=proof['registry_sha256'])
        original=m.safe.persistent_epoch;old_original=old.safe.persistent_epoch
        with patch.object(m,'shutdown_registry',return_value=registry) as sample:
            result,stream,_,ok=self.inspect(mode='before',shutdown=proof)
            self.assertTrue(ok);self.assertEqual(sample.call_count,6)
            self.assertEqual(result['registry_before']['epoch_high_water'],103)
            self.assertEqual(result['local_guard_samples'][0]['registry']['epoch_high_water'],103)
        self.assertIs(m.safe.persistent_epoch,original);self.assertIs(old.safe.persistent_epoch,old_original)
        for changed in ({**registry,'sha256':'0'*64},ValueError('journal drift')):
            with patch.object(m,'shutdown_registry',side_effect=[registry,registry,changed,registry]):
                result,stream,_,ok=self.inspect(mode='before',shutdown=proof)
                self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],1)
                self.assertEqual(result['console_sessions_started'],1)
                self.assertNotIn('CONTINUE 1\n',stream.sent)
                self.assertFalse(result['inspection_complete'])
        with patch.object(m,'shutdown_registry',side_effect=AssertionError('No optional proof')):
            self.assertTrue(self.inspect(mode='before')[-1])

    def test_runner_namespace_and_fixed_sql(self):
        for name,original in (('_inspect_selected','inspect_save'),('verify_source_commit','verify_source_commit')):
            self.assertIs(getattr(m,name).__code__,getattr(m.accepted_driver,original).__code__)
            self.assertIs(getattr(m,name).__globals__,vars(m))
        snapshot=dict(vars(old));self.inspect()
        for k,v in snapshot.items():self.assertIs(vars(old)[k],v)
        for _,query in m.QUERY_PLAN:self.assertTrue(query.startswith('SELECT '));self.assertNotIn('u_hero_quest',query)
        self.assertEqual(len(m.QUERY_PLAN),4)
        compile(m.REMOTE.replace('PAYLOAD','{}',1),'<synthetic>','exec')

    def test_offline_help_digest_preflight_zero_sensitive_access(self):
        for mode,shutdown in (('before',False),('after',False),('before',True),('after',True)):
            args,_,_,inputs=fixture(mode);sources=m.source_fingerprints()
            if shutdown:inputs[args.root_verification]['gateway_shutdown']=shutdown_proof(args,inputs[args.offline_state])[0]
            argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped']
            for k,v in vars(args).items():
                if v is not None:argv.extend(['--'+k.replace('_','-'),str(v)])
            argv.extend(['--source-digest',m.prior.source_digest(sources),'--output',str(ROOT/'var/t1061/synthetic.json')])
            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.object(m,'verify_source_commit'))
                stack.enter_context(patch.object(m.safe,'read_json',side_effect=lambda p,*unused:(inputs[p],'synthetic')))
                stack.enter_context(patch.object(m.prior,'no_symlink',side_effect=lambda p:p))
                for target,name in ((m.prior,'load_credentials'),(m.safe,'persistent_epoch'),(m.shared,'ConsoleStream'),(m.shared,'ReportWriter'),(m,'shutdown_registry')):
                    stack.enter_context(patch.object(target,name,side_effect=AssertionError(name)))
                out=stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                self.assertEqual(m.main(argv),0);self.assertEqual(m.main(['--print-source-digest']),0)
                with self.assertRaises(SystemExit) as end:m.main(['--help'])
                self.assertEqual(end.exception.code,0)
                self.assertEqual(m.main(argv+['--mode','after']),1)
                self.assertIn('preflight_passed',out.getvalue())
        self.assertFalse((ROOT/'var/t1061/synthetic.json').exists())

    def test_import_inventory(self):
        code="import sys,json;sys.path.insert(0,'tools');import check_npc300_guidance_save;print(json.dumps([getattr(m,'__file__',None) for m in tuple(sys.modules.values())]))"
        done=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,text=True,check=True)
        for p in json.loads(done.stdout):
            if p and Path(p).is_relative_to(ROOT):self.assertIn(str(Path(p).relative_to(ROOT)),m.SOURCE_NAMES)


if __name__=='__main__':unittest.main()
