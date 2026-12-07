"""T538 offline adapter tests: all new SQL/registry frames are synthetic.

Pinned historical reports are read-only evidence. No credentials, live registry,
network, processes, browser, SQL or cache access occurs.
"""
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
import check_storage_pet_recovery_save as d
import check_storage_save as shared
from test_storage_pet_save_model import fixture, U64
from test_storage_pet_save_driver import diagnostic

CREDS={k:'synthetic_'+k for k in ('system_user','system_password','db_user','db_password')}
REGISTRY=dict(epoch_high_water=142,epoch_state='ready',sha256='b'*64)


def actual():
    return tuple(json.loads((d.ROOT/p).read_bytes()) for p in (d.REPORT,d.ROOT_PROOF,d.OFFLINE,d.CUT))


def synthetic_data():
    # Deliberately constructed next SQL frames; these are never actual observations.
    data=fixture()[0];historical=d.read_baseline()[4]
    for step in ('identity_before','identity_after'):
        data[step][0][5]=int(historical['character']['serial'])
    data['pocket']=[[int(p['serial']),p['storage'],p['slot'],p['resource']] for p in historical['pocket'][:-1]]
    p=historical['pocket'][-1];data['stored']=[[int(p['serial']),0,p['resource']]]
    data['counts_before']=data['counts_after']=[[5321,5],[5322,1]]
    return data


class OfflineOnly(unittest.TestCase):
    def setUp(self):
        guard=patch.object(socket,'socket',side_effect=AssertionError('Offline tests forbid network'))
        guard.start();self.addCleanup(guard.stop)


class BaselineTests(OfflineOnly):
    def test_actual_pins_projection_and_original_receipt(self):
        summary,terminal,public,stored,historical=d.read_baseline()
        report,_,_,_=actual();state=next(s['state'] for s in report['steps'] if s['step']=='before_normal_close')
        self.assertEqual(public,{k:state['world'][k] for k in d.PUBLIC_FIELDS})
        self.assertEqual(stored,state['storage_session']['state'])
        self.assertEqual((terminal['epoch'],terminal['retry']),(142,1))
        self.assertEqual(historical['counts'],dict(pocket=6,stored=0))
        self.assertEqual(summary['old_receipt']['status'],'unconfirmed')
        self.assertTrue(summary['old_receipt']['prior_session']);self.assertFalse(summary['old_receipt']['source_observed'])
        for path,digest in d.PINS.items():self.assertEqual(d.sha((d.ROOT/path).read_bytes()),digest)

    def test_recovery_source_close_retry_owner_and_old_ack_gates(self):
        def state(r):return next(s['state'] for s in r['steps'] if s['step']=='before_normal_close')
        mutations=[lambda r,p,t,c:r.update(commit_end='a'*40),lambda r,p,t,c:r.update(synthetic_events=True),
            lambda r,p,t,c:p.update(source_commit='a'*40),lambda r,p,t,c:p.update(source_observed=True),
            lambda r,p,t,c:p['files_sha256'].update(**{'events.ndjson':'a'*64}),
            lambda r,p,t,c:state(r).update(epoch=140),lambda r,p,t,c:state(r).update(retry=True),
            lambda r,p,t,c:state(r)['storage_pet_operation'].update(status='confirmed'),
            lambda r,p,t,c:state(r)['storage_session']['state'].update(epoch=140),
            lambda r,p,t,c:state(r)['world']['inventory']['pocket']['2'].update(count=9),
            lambda r,p,t,c:r.update(deposit_retry=1),lambda r,p,t,c:c.update(write_barrier=19),
            lambda r,p,t,c:t.update(epoch=139),lambda r,p,t,c:t.update(retry=0),
            lambda r,p,t,c:t['transport']['last_close'].update(epoch=138)]
        for i,mutate in enumerate(mutations):
            values=actual();mutate(*values)
            with self.subTest(i=i),self.assertRaises(ValueError):d.baseline(*values)

    def test_full_offline_bytes_and_registry142_ready(self):
        terminal=actual()[2]
        args=SimpleNamespace(offline_state=d.ROOT/d.OFFLINE,offline_state_sha256=d.OFFLINE_SHA)
        self.assertEqual(d.read_offline(args,terminal),d.OFFLINE_SHA)
        bad=copy.deepcopy(terminal);bad['last_event_id']+=1
        with self.assertRaises(ValueError):d.read_offline(args,bad)
        for key,v in [('epoch',139),('retry',True),('retry',0),('world',{}),('connected',True)]:
            bad=copy.deepcopy(terminal);bad[key]=v
            with self.subTest(key=key),self.assertRaises(ValueError):d.validate_offline(bad)
        value=dict(schema='lrmm-starter-reward-registry-v1',revision=1,epoch_high_water=142,
            epoch_state='ready',legacy_digest=None,characters={})
        with patch.object(d,'read_json',return_value=(value,'b'*64)) as read:
            self.assertEqual(d.persistent_epoch(),REGISTRY)
            read.assert_called_once_with(d.ROOT/d.REGISTRY,d.REGISTRY_MAX_BYTES)
        for key,v in [('epoch_high_water',139),('epoch_high_water',True),('epoch_state','reserved')]:
            with patch.object(d,'read_json',return_value=(dict(value,**{key:v}),'b'*64)),self.assertRaises(ValueError):
                d.persistent_epoch()

    def test_prior_sample_recomputed_from_numeric_rows_not_trusted_summary(self):
        original=json.loads((d.ROOT/d.PREVIOUS_REPORT).read_bytes())
        proof=json.loads((d.ROOT/d.PREVIOUS_PROOF).read_bytes())
        _,_,public,stored=d.previous.read_baseline()
        mutations=[lambda r:r.update(console_logged_out=False),lambda r:r.update(console_completed_steps=8),
            lambda r:r.update(source_commit='a'*40),lambda r:r['comparison']['pocket'][0].update(serial='1'),
            lambda r:r['step_observations']['pocket']['rows'][0].__setitem__(0,'1'),
            lambda r:r['step_observations']['pocket'].update(result_frame='missing_done'),
            lambda r:r['step_observations']['identity_before']['rows'][0].__setitem__(8,0)]
        for i,mutate in enumerate(mutations):
            report=copy.deepcopy(original);mutate(report)
            with self.subTest(i=i),self.assertRaises(ValueError):d.prior_sample(report,proof,public,stored)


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
        result=dict(serial_continuity_match=False,selected_fields_match=False,inspection_complete=False,console_logged_out=True,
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
        _,terminal,public,stored,historical=d.read_baseline()
        with patch.object(d,'source_fingerprints',return_value={} if source_drift else {'synthetic':'x'}), \
             patch.object(d,'verify_source_commit'), \
             patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=(('d' if head_drift else 'a')*40+'\n').encode())), \
             patch.object(d,'read_offline',side_effect=offline or (lambda *a:d.OFFLINE_SHA)), \
             patch.object(d,'persistent_epoch',side_effect=registry or (lambda:dict(REGISTRY))), \
             patch.object(d.prior,'load_credentials',return_value=credentials) as load, \
             patch.object(d,'console_stream',side_effect=Stream) as stream:
            error=None
            try:d.inspect_save(result,args,{'synthetic':'x'},terminal,public,stored,historical,checkpoint)
            except Exception as exc:error=exc
        return result,sent,saved,error,load.call_count,stream.call_count,credentials

    def test_nine_frames_serial_continuity_only_after_normal_logout(self):
        r,sent,saved,error,loads,sessions,creds=self.invoke()
        self.assertIsNone(error);self.assertEqual((loads,sessions,creds),(1,1,{}))
        self.assertEqual(sent,[f'CONTINUE {i}\n' for i in range(9) for _ in range(2)])
        self.assertTrue(r['inspection_complete']);self.assertTrue(r['selected_fields_match']);self.assertTrue(r['serial_continuity_match'])
        self.assertTrue(all(r['serial_continuity']['checks'].values()))
        self.assertFalse(r['serial_continuity']['old_receipt_confirmed'])
        self.assertEqual(len(r['metadata']),15);self.assertEqual(len(r['local_guard_samples']),20)
        self.assertIsInstance(r['step_observations']['stored']['rows'][0][0],str)
        self.assertTrue(any('serial_continuity' in s and not s['console_logged_out'] for s in saved))
        self.assertNotIn('"id_idx":',json.dumps(r))

    def test_serial_replacement_swap_loss_role_and_target_mismatch(self):
        for change in ('replace','swap','missing','role','target_resource','target_slot','duplicate'):
            data=synthetic_data()
            if change=='replace':data['stored'][0][0]+=100
            elif change=='swap':data['pocket'][0][0],data['pocket'][1][0]=data['pocket'][1][0],data['pocket'][0][0]
            elif change=='missing':data['pocket'].pop();data['counts_before']=data['counts_after']=[[5321,4],[5322,1]]
            elif change=='role':
                for step in ('identity_before','identity_after'):data[step][0][5]+=1
            elif change=='target_resource':data['stored'][0][2]=999
            elif change=='target_slot':data['stored'][0][1]=1
            else:data['stored'][0][0]=data['pocket'][0][0]
            r,sent,_,error,_,_,_=self.invoke(data)
            with self.subTest(change=change):
                self.assertFalse(r['serial_continuity_match'])
                if change=='duplicate':self.assertIsInstance(error,ValueError);self.assertEqual(sent[-1],'STOP\n')
                else:self.assertIsNone(error);self.assertTrue(r['inspection_complete'])
                if change in ('replace','swap','role'):self.assertTrue(r['selected_fields_match'])

    def test_metadata_and_identity_gate_before_counts(self):
        for step,column,bad in [('tables',1,0),('role_schema',2,0),('pet_schema',2,0),('identity_before',8,0)]:
            data=synthetic_data();data[step][0][column]=bad
            r,sent,saved,error,_,_,creds=self.invoke(data)
            self.assertIsInstance(error,ValueError);self.assertEqual(sent[-1],'STOP\n');self.assertEqual(creds,{})
            self.assertTrue(r['console_logged_out']);self.assertNotIn('counts_before',r['step_observations'])
            self.assertTrue(any(step in s.get('step_observations',{}) for s in saved))

    def test_partial_and_unknown_logout_keep_evidence_unaccepted(self):
        r,sent,_,error,_,_,_=self.invoke(incomplete_step='stored')
        self.assertIsInstance(error,ValueError);self.assertEqual(sent[-1],'STOP\n')
        self.assertIn('stored',r['step_observations']);self.assertNotIn('counts_after',r['step_observations'])
        r,_,_,error,_,sessions,creds=self.invoke(unknown_logout=True)
        self.assertIsInstance(error,ValueError);self.assertEqual((sessions,creds),(1,{}))
        self.assertTrue(r['root_action_required']);self.assertFalse(r['console_logged_out'])
        self.assertTrue(r['serial_continuity']['match']);self.assertFalse(r['serial_continuity_match'])
        self.assertFalse(r['inspection_complete']);self.assertTrue(r['comparison_provisional_until_normal_logout'])

    def test_guards_and_persist_before_dispatch_validation(self):
        def fail(*args):raise ValueError('Synthetic drift')
        for kwargs in [dict(source_drift=True),dict(head_drift=True),dict(offline=fail),dict(registry=fail)]:
            _,sent,_,error,loads,sessions,_=self.invoke(**kwargs)
            self.assertIsInstance(error,ValueError);self.assertEqual((sent,loads,sessions),([],0,0))
        for condition,expected in [(lambda r:r.get('queries_dispatched')==1,['STOP\n']),
            (lambda r:'tables' in r.get('step_observations',{}),['CONTINUE 0\n','STOP\n'])]:
            _,sent,_,error,_,_,_=self.invoke(checkpoint_failure=condition)
            self.assertIsInstance(error,ValueError);self.assertEqual(sent,expected)
        for at in (3,20):
            calls=0
            def registry():
                nonlocal calls
                calls+=1
                return dict(REGISTRY,sha256='d'*64) if calls==at else dict(REGISTRY)
            r,_,_,error,_,_,_=self.invoke(registry=registry)
            self.assertIsInstance(error,ValueError);self.assertFalse(r['inspection_complete'])

    def test_reuses_exact_nine_plan_remote_observation_without_globals_mutation(self):
        original=(shared.REMOTE,shared.QUERY_PLAN,d.previous.REMOTE,d.previous.OFFLINE_EPOCH)
        self.assertIs(d.observation,d.previous.observation);self.assertIs(d.REMOTE,d.previous.REMOTE)
        with patch.object(shared,'ConsoleStream') as stream:
            d.console_stream(CREDS);stream.assert_called_once_with(CREDS,remote=d.REMOTE)
        callbacks=[object() for _ in range(4)]
        with patch.object(shared,'run_console') as run:
            d.run_console(CREDS,*callbacks)
            run.assert_called_once_with(CREDS,*callbacks,query_plan=d.model.QUERY_PLAN,stream_factory=d.console_stream)
        self.assertEqual(original,(shared.REMOTE,shared.QUERY_PLAN,d.previous.REMOTE,d.previous.OFFLINE_EPOCH))
        tree=ast.parse(d.REMOTE)
        plan=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PLAN' for t in n.targets))
        self.assertEqual(ast.literal_eval(plan.value),d.model.QUERY_PLAN)


class EntryTests(OfflineOnly):
    def args(self,path):
        return ['--read-only','--execute-fixed-query','--exclusive-root-lease','--gateway-stopped',
            '--baseline-unchanged-attested','--source-commit','a'*40,
            '--source-digest',d.prior.source_digest(d.source_fingerprints()),
            '--offline-state',str(d.ROOT/d.OFFLINE),'--offline-state-sha256',d.OFFLINE_SHA,
            '--setup-doc',str(path/'missing-credentials'),'--output',str(path/'t538-test.json')]

    def test_preflight_digest_help_invalid_flags_have_no_external_access(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)
            with patch.object(d,'validate_output',return_value=root/'t538-test.json'), \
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
                self.assertFalse((root/'t538-test.json').exists())

    def test_source_inventory_covers_imports_and_git_current_bytes(self):
        sources=d.source_fingerprints()
        self.assertTrue(set(d.OWN)|set(d.PINS)|set(d.previous.SOURCE_NAMES)<=set(sources))
        with self.assertRaises(ValueError):d.verify_source_commit('0'*40,sources)
        with patch.object(d,'SOURCE_NAMES',('x',)),patch.object(d.subprocess,'run',side_effect=[
            SimpleNamespace(returncode=0,stdout=v) for v in (b'a'*40+b'\n',b'x\0',b'changed')]):
            with self.assertRaises(ValueError):d.verify_source_commit('a'*40,{'x':d.sha(b'original')})

    def test_serial_mismatch_and_partial_failure_persist_nonzero(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)
            def inspect(result,*unused):
                result.update(status='selected_fields_observed',inspection_complete=True,console_logged_out=True,
                    selected_fields_match=True,serial_continuity_match=False,serial_continuity=dict(match=False))
            def failure(result,*unused):
                result['step_observations']={'stored':dict(result_frame='missing_done',rows=[['123',0]])}
                result['query_step']='stored';result['console_logged_out']=True
                raise ValueError('Synthetic partial failure')
            for label,action in [('mismatch',inspect),('failure',failure)]:
                output=root/('t538-'+label+'.json')
                with patch.object(d,'validate_output',return_value=output),patch.object(d,'verify_source_commit'), \
                     patch.object(d,'inspect_save',side_effect=action),patch('sys.stdout',new_callable=io.StringIO):
                    self.assertEqual(d.main(args),1)
                report=json.loads(output.read_bytes())
                self.assertEqual(report['maximum_queries'],9);self.assertFalse(report['serial_continuity_match'])
                self.assertEqual(report['offline_evidence']['epoch'],142)
                self.assertIn('observed_end_utc',report)
                if label=='failure':self.assertIn('stored',report['step_observations'])


if __name__=='__main__':unittest.main()
