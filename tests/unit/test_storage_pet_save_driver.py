"""T534 finite offline tests; synthetic SQL/registry never imply actual save."""
import _paths
import ast
import copy
import io
import json
from pathlib import Path
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_storage_pet_save as d
import check_storage_save as shared
from test_storage_pet_save_model import fixture, U64

CREDS={k:'synthetic_'+k for k in ('system_user','system_password','db_user','db_password')}
REGISTRY=dict(epoch_high_water=139,epoch_state='ready',sha256='b'*64)


def actual():
    return tuple(json.loads((d.ROOT/p).read_bytes()) for p in (d.REPORT,d.ROOT_PROOF,d.OFFLINE))


def synthetic_data():
    data=fixture()[0]
    # Match the actual last-open resources; SQL serials are synthetic only.
    public=d.read_baseline()[2]
    data['pocket']=[[U64-i-1,p['storage'],p['slot'],p['resource']]
        for i,p in enumerate(public['pets'].values())]
    return data


def diagnostic(logged_out=False):
    return dict(stage='logout',code='console_timeout',console_logged_in=True,
        console_logged_out=logged_out,console_echo_disabled=True,console_echo_restored=True,
        received_bytes=1000,last_prompt='login' if logged_out else 'other',query_done=True,
        query_command_sent=True,query_exit_code=0,sql_error_code=None)


class OfflineOnly(unittest.TestCase):
    def setUp(self):
        guard=patch.object(socket,'socket',side_effect=AssertionError('Offline tests forbid network'))
        guard.start();self.addCleanup(guard.stop)


class BaselineTests(OfflineOnly):
    def test_actual_pins_last_open_projection_and_failed_report_preserved(self):
        summary,terminal,public,stored=d.read_baseline()
        report,proof,_=actual();opened=[s for s in report['steps'] if s['step']=='open'][-1]
        self.assertEqual(public,opened['public'])
        self.assertEqual(stored,opened['state']['storage_session']['state'])
        self.assertEqual((terminal['epoch'],terminal['retry']),(139,0))
        self.assertEqual(summary['original_report_status'],'failed')
        self.assertFalse(summary['prior_serial_continuity_verified'])
        self.assertEqual(len(public['pets']),6);self.assertEqual(stored['catalog']['pets'],{})
        self.assertEqual(public['pets']['1:5']['record_hex'],proof['packet_time_observed_change']['actual_record_hex'])
        for name,digest in d.PINS.items():self.assertEqual(d.sha((d.ROOT/name).read_bytes()),digest)

    def test_bad_provenance_owner_completeness_and_fake_success_rejected(self):
        mutations=[lambda r,p,t:r.update(status='passed'),lambda r,p,t:r.update(failed_stage='deposit'),
            lambda r,p,t:r.update(commit_end='a'*40),lambda r,p,t:r.update(synthetic_events=True),
            lambda r,p,t:p.update(withdraw_dual_verified=False),lambda r,p,t:p.update(source_commit='b'*40),
            lambda r,p,t:r['receipts']['deposit'].update(source_observed=False),
            lambda r,p,t:r['steps'][-1]['state'].update(epoch=137),
            lambda r,p,t:r['steps'][-1]['state'].update(retry=True),
            lambda r,p,t:r['steps'][-1]['state']['world'].update(pets_snapshot_complete=False),
            lambda r,p,t:r['steps'][-1]['state']['storage_session']['state'].update(epoch=137),
            lambda r,p,t:r['steps'][-1]['state']['storage_session'].update(closed=True),
            lambda r,p,t:r['steps'][-1]['public']['inventory']['pocket']['2'].update(count=9)]
        for i,mutate in enumerate(mutations):
            values=actual();mutate(*values)
            with self.subTest(i=i),self.assertRaises(ValueError):d.baseline(*values)

    def test_fixed_terminal_full_bytes_and_strict_retry_zero(self):
        terminal=actual()[2]
        args=SimpleNamespace(offline_state=d.ROOT/d.OFFLINE,offline_state_sha256=d.OFFLINE_SHA)
        self.assertEqual(d.read_offline(args,terminal),d.OFFLINE_SHA)
        for key,value in [('epoch',134),('retry',1),('retry',False),('world',{}),('ready',True)]:
            bad=copy.deepcopy(terminal);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):d.validate_offline(bad)
        bad=copy.deepcopy(terminal);bad['transport']['last_close']['epoch']=133
        with self.assertRaises(ValueError):d.validate_offline(bad)
        bad=copy.deepcopy(terminal);bad['last_event_id']+=1
        with self.assertRaises(ValueError):d.read_offline(args,bad)
        args.offline_state_sha256='a'*64
        with self.assertRaises(ValueError):d.read_offline(args,terminal)

    def test_registry_pure_validator_fixed_epoch_and_ready(self):
        value=dict(schema='lrmm-starter-reward-registry-v1',revision=1,epoch_high_water=139,
            epoch_state='ready',legacy_digest=None,characters={})
        with patch.object(d,'read_json',return_value=(value,'c'*64)) as reader:
            self.assertEqual(d.persistent_epoch(),dict(REGISTRY,sha256='c'*64))
            reader.assert_called_once_with(d.ROOT/d.REGISTRY,d.REGISTRY_MAX_BYTES)
        for key,bad in [('epoch_high_water',134),('epoch_high_water',True),('epoch_state','reserved')]:
            altered=dict(value,**{key:bad})
            with patch.object(d,'read_json',return_value=(altered,'c'*64)),self.assertRaises(ValueError):d.persistent_epoch()


class DriverTests(OfflineOnly):
    def invoke(self,values=None,unknown_logout=False,incomplete_step=None,source_drift=False,
               head_drift=False,registry=None,offline=None,checkpoint_failure=None):
        values=synthetic_data() if values is None else values
        messages=[]
        for i,(step,_) in enumerate(d.QUERY_PLAN):
            messages.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,
                frame='missing_done' if step==incomplete_step else 'complete',rows=values[step])])
        messages.append(dict(kind='final',read_only=True,console_logged_out=not unknown_logout,
            completed=9,stopped=False,diagnostic=diagnostic() if unknown_logout else None))
        sent=[];saved=[];credentials=dict(CREDS)
        result=dict(selected_fields_match=False,inspection_complete=False,console_logged_out=True,
            comparison_provisional_until_normal_logout=True,root_action_required=False)
        class Stream:
            stopped=False
            def __init__(self,credentials):pass
            def send(self,line):
                if line.startswith('CONTINUE') and len(sent)%2==0:
                    assert saved[-1]['queries_dispatched']==int(line.split()[1])+1
                sent.append(line)
                if line=='STOP\n':self.stopped=True
            def receive(self):
                if self.stopped:return dict(kind='final',read_only=True,console_logged_out=True,
                    completed=len(result.get('step_observations',{})),stopped=True,diagnostic=diagnostic(True))
                return messages.pop(0)
            def finish(self):pass
            def close(self):pass
        failed=False
        def checkpoint():
            nonlocal failed
            saved.append(copy.deepcopy(result))
            if checkpoint_failure and not failed and checkpoint_failure(result):
                failed=True;raise ValueError('Synthetic checkpoint failure')
        args=SimpleNamespace(source_commit='a'*40,setup_doc=Path('/synthetic'),offline_state_sha256=d.OFFLINE_SHA)
        _,terminal,public,stored=d.read_baseline()
        with patch.object(d,'source_fingerprints',return_value={} if source_drift else {'synthetic':'x'}), \
             patch.object(d,'verify_source_commit'), \
             patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=(('d' if head_drift else 'a')*40+'\n').encode())), \
             patch.object(d,'read_offline',side_effect=offline or (lambda *a:d.OFFLINE_SHA)), \
             patch.object(d,'persistent_epoch',side_effect=registry or (lambda:dict(REGISTRY))), \
             patch.object(d.prior,'load_credentials',return_value=credentials) as load, \
             patch.object(d,'console_stream',side_effect=Stream) as stream:
            error=None
            try:d.inspect_save(result,args,{'synthetic':'x'},terminal,public,stored,checkpoint)
            except Exception as exc:error=exc
        return result,sent,saved,error,load.call_count,stream.call_count,credentials

    def test_nine_steps_normal_logout_full_numeric_frames_and_checkpoints(self):
        r,sent,saved,error,loads,sessions,creds=self.invoke()
        self.assertIsNone(error);self.assertEqual((loads,sessions,creds),(1,1,{}))
        self.assertEqual(sent,[f'CONTINUE {i}\n' for i in range(9) for _ in range(2)])
        self.assertTrue(r['inspection_complete']);self.assertTrue(r['selected_fields_match'])
        self.assertFalse(r['comparison_provisional_until_normal_logout'])
        self.assertEqual(len(r['local_guard_samples']),20)
        self.assertEqual(list(r['step_observations']),[n for n,_ in d.QUERY_PLAN])
        self.assertEqual(r['step_observations']['identity_before']['rows'][0][5],str(U64))
        self.assertEqual(r['step_observations']['pocket']['rows'][0][0],str(U64-1))
        self.assertTrue(any('comparison' in s and not s['console_logged_out'] for s in saved))
        self.assertEqual(len(r['metadata']),15);self.assertTrue(r['source_hashes_stable'])
        self.assertNotIn('"id_idx":',json.dumps(r))

    def test_metadata_identity_and_shard_rejected_before_pet_reads(self):
        for step,column,bad in [('tables',1,0),('role_schema',2,0),('pet_schema',2,0),
                               ('identity_before',1,2),('identity_before',8,0),('identity_before',8,True)]:
            values=synthetic_data();values[step][0][column]=bad
            r,sent,saved,error,_,sessions,creds=self.invoke(values)
            self.assertIsInstance(error,ValueError);self.assertEqual((sessions,creds),(1,{}))
            self.assertEqual(sent[-1],'STOP\n');self.assertTrue(r['console_logged_out'])
            self.assertNotIn('counts_before',r['step_observations'])
            self.assertTrue(any(step in s.get('step_observations',{}) for s in saved))

    def test_null_partial_missing_and_count_frames_stop_with_evidence(self):
        for step in ('role_schema','pet_schema','identity_before','counts_before','pocket','counts_after'):
            values=synthetic_data();values[step][0][-1]=None
            r,sent,_,error,_,_,_=self.invoke(values)
            self.assertIsInstance(error,ValueError);self.assertEqual(sent[-1],'STOP\n')
            self.assertIsNone(r['step_observations'][step]['rows'][0][-1])
        values=synthetic_data();values['pocket'][0].pop()
        r,sent,_,error,_,_,_=self.invoke(values)
        self.assertIsInstance(error,ValueError);self.assertEqual(len(r['step_observations']['pocket']['rows'][0]),3)
        r,sent,_,error,_,_,_=self.invoke(incomplete_step='pocket')
        self.assertIsInstance(error,ValueError);self.assertEqual(sent[-1],'STOP\n')
        self.assertNotIn('stored',r['step_observations']);self.assertEqual(r['step_observations']['pocket']['result_frame'],'missing_done')

    def test_mismatch_preserved_and_unknown_logout_never_accepted(self):
        values=synthetic_data();values['pocket'][0][3]=999
        r,_,_,error,_,_,_=self.invoke(values)
        self.assertIsNone(error);self.assertTrue(r['inspection_complete']);self.assertFalse(r['selected_fields_match'])
        self.assertEqual(r['comparison']['state'],'mismatch')
        r,sent,_,error,_,sessions,creds=self.invoke(unknown_logout=True)
        self.assertIsInstance(error,ValueError);self.assertEqual((sessions,len(sent),creds),(1,18,{}))
        self.assertTrue(r['root_action_required']);self.assertFalse(r['console_logged_out'])
        self.assertFalse(r['inspection_complete']);self.assertTrue(r['comparison_provisional_until_normal_logout'])
        self.assertIn('comparison',r)

    def test_prequery_guard_failure_prevents_credentials_and_console(self):
        def fail(*args):raise ValueError('Synthetic guard failure')
        for kwargs in [dict(source_drift=True),dict(head_drift=True),dict(offline=fail),dict(registry=fail)]:
            _,sent,_,error,loads,sessions,_=self.invoke(**kwargs)
            self.assertIsInstance(error,ValueError);self.assertEqual((sent,loads,sessions),([],0,0))

    def test_registry_drift_after_result_and_after_logout_never_pass(self):
        for at in (3,20):
            calls=0
            def registry():
                nonlocal calls
                calls+=1
                return dict(REGISTRY,sha256='d'*64) if calls==at else dict(REGISTRY)
            r,sent,_,error,_,_,_=self.invoke(registry=registry)
            self.assertIsInstance(error,ValueError);self.assertFalse(r['inspection_complete'])
            self.assertIn('tables',r['step_observations'])
            self.assertEqual(sent[-1],'STOP\n' if at==3 else 'CONTINUE 8\n')

    def test_checkpoint_before_dispatch_and_validation(self):
        for condition,expected in [(lambda r:r.get('queries_dispatched')==1,['STOP\n']),
            (lambda r:'tables' in r.get('step_observations',{}),['CONTINUE 0\n','STOP\n'])]:
            _,sent,_,error,_,_,_=self.invoke(checkpoint_failure=condition)
            self.assertIsInstance(error,ValueError);self.assertEqual(sent,expected)

    def test_exact_nine_plan_adapter_no_shared_mutation(self):
        original=(shared.REMOTE,shared.QUERY_PLAN,shared.QUERIES)
        with patch.object(shared,'ConsoleStream') as stream:
            d.console_stream(CREDS);stream.assert_called_once_with(CREDS,remote=d.REMOTE)
        callbacks=[object() for _ in range(4)]
        with patch.object(shared,'run_console') as run:
            d.run_console(CREDS,*callbacks)
            run.assert_called_once_with(CREDS,*callbacks,query_plan=d.model.QUERY_PLAN,stream_factory=d.console_stream)
        self.assertEqual(original,(shared.REMOTE,shared.QUERY_PLAN,shared.QUERIES))
        tree=ast.parse(d.REMOTE)
        plan=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PLAN' for t in n.targets))
        self.assertEqual(ast.literal_eval(plan.value),d.model.QUERY_PLAN)
        self.assertEqual(len(d.QUERY_PLAN),9)
        self.assertTrue(all(q.startswith('SELECT ') and q.count(';')==1 for q in d.QUERIES))


class EntryTests(OfflineOnly):
    def args(self,path):
        return ['--read-only','--execute-fixed-query','--exclusive-root-lease','--gateway-stopped',
            '--baseline-unchanged-attested','--source-commit','a'*40,
            '--source-digest',d.prior.source_digest(d.source_fingerprints()),
            '--offline-state',str(d.ROOT/d.OFFLINE),'--offline-state-sha256',d.OFFLINE_SHA,
            '--setup-doc',str(path/'missing-credentials'),'--output',str(path/'t534-test.json')]

    def test_preflight_digest_help_invalid_flags_have_no_external_access(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)
            with patch.object(d,'validate_output',return_value=root/'t534-test.json'), \
                 patch.object(d,'verify_source_commit'),patch.object(d,'persistent_epoch') as registry, \
                 patch.object(d,'console_stream') as stream,patch.object(d.prior,'load_credentials') as creds, \
                 patch.object(shared,'offline_state') as http,patch('sys.stdout',new_callable=io.StringIO):
                self.assertEqual(d.main(args+['--preflight-only']),0)
                self.assertEqual(d.main(['--print-source-digest']),0)
                with self.assertRaises(SystemExit) as exc:d.main(['--help'])
                self.assertEqual(exc.exception.code,0)
                for invalid in [[],['--query','SELECT 1;'],['--account','1'],['--read-only','--read-only']]:
                    self.assertEqual(d.main(invalid),1)
                for flag in args[:5]:self.assertEqual(d.main([v for v in args if v!=flag]),1)
                for external in (registry,stream,creds,http):external.assert_not_called()
                self.assertFalse((root/'t534-test.json').exists())

    def test_source_inventory_and_actual_git_reject_bad_commit(self):
        sources=d.source_fingerprints()
        self.assertTrue(set(d.OWN)|set(d.PINS)<=set(sources))
        with self.assertRaises(ValueError):d.verify_source_commit('0'*40,sources)
        with patch.object(d,'SOURCE_NAMES',('x',)),patch.object(d.subprocess,'run',side_effect=[
            SimpleNamespace(returncode=0,stdout=v) for v in (b'a'*40+b'\n',b'x\0',b'changed')]):
            with self.assertRaises(ValueError):d.verify_source_commit('a'*40,{'x':d.sha(b'original')})

    def test_main_mismatch_or_failure_keeps_partial_report_and_nonzero(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)
            def mismatch(result,*args):
                result.update(status='selected_fields_observed',inspection_complete=True,
                    console_logged_out=True,selected_fields_match=False,comparison=dict(state='mismatch'))
            for failure in (False,True):
                out=root/('t534-failure.json' if failure else 't534-mismatch.json')
                with patch.object(d,'validate_output',return_value=out),patch.object(d,'verify_source_commit'), \
                     patch.object(d,'inspect_save',side_effect=ValueError('synthetic') if failure else mismatch), \
                     patch('sys.stdout',new_callable=io.StringIO):
                    self.assertEqual(d.main(args),1)
                report=json.loads(out.read_bytes())
                self.assertEqual(report['maximum_queries'],9);self.assertFalse(report['selected_fields_match'])
                self.assertIn('observed_end_utc',report)
                if failure:self.assertEqual(report['status'],'failed')


if __name__=='__main__':unittest.main()
