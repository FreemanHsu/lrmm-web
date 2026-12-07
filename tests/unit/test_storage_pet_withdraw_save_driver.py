"""T541 bounded offline tests; only archived evidence and synthetic SQL frames.

No live registry, credential, console, game or browser access; sockets forbidden.
T538/T534 already cover the reused plan/parser/model; this tests the new adapter.
"""
import _paths
import copy
import io
import json
from pathlib import Path
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import check_storage_pet_withdraw_save as d
from test_storage_pet_save_model import fixture
from test_storage_pet_save_driver import diagnostic

REGISTRY=dict(epoch_high_water=145,epoch_state='ready',sha256='b'*64)


def actual():
    return tuple(json.loads((d.ROOT/p).read_bytes()) for p in (d.REPORT,d.ROOT_PROOF,d.OFFLINE,d.CUT))


def synthetic_data():
    data=fixture()[0];historical=d.read_baseline()[4]
    for step in ('identity_before','identity_after'):
        data[step][0][5]=int(historical['character']['serial'])
    data['pocket']=[[int(p['serial']),p['storage'],p['slot'],p['resource']] for p in historical['pocket']]
    p=historical['stored'][0];data['pocket'].append([int(p['serial']),1,5,p['resource']])
    data['stored']=[];data['counts_before']=data['counts_after']=[[5321,6],[5322,0]]
    return data


class OfflineTests(unittest.TestCase):
    def setUp(self):
        guard=patch.object(socket,'socket',side_effect=AssertionError('Offline tests forbid network'))
        guard.start();self.addCleanup(guard.stop)

    def test_actual_145_projection_prior_numeric_sample_and_unconfirmed_receipt(self):
        summary,terminal,public,stored,historical=d.read_baseline()
        report,_,_,_=actual();state=next(s['state'] for s in report['steps'] if s['step']=='before_normal_close')
        self.assertEqual(public,{k:state['world'][k] for k in d.PUBLIC_FIELDS})
        self.assertEqual(stored,state['storage_session']['state'])
        self.assertEqual((terminal['epoch'],terminal['retry'],terminal['transport']['last_close']['epoch']),(145,1,144))
        self.assertEqual(historical['counts'],dict(pocket=5,stored=1))
        self.assertEqual(summary['old_receipt']['status'],'unconfirmed')
        self.assertTrue(summary['old_receipt']['prior_session']);self.assertFalse(summary['old_receipt']['source_observed'])
        self.assertEqual(summary['old_receipt']['direction'],'withdraw')
        for path,digest in d.PINS.items():self.assertEqual(d.sha((d.ROOT/path).read_bytes()),digest)
        self.assertTrue(set(d.OWN)|set(d.PINS)|set(d.previous.SOURCE_NAMES)<=set(d.source_fingerprints()))
        self.assertFalse(any('t540' in p.lower() for p in d.SOURCE_NAMES))

    def test_latest_source_old_receipt_and_terminal_gates(self):
        def state(r):return next(s['state'] for s in r['steps'] if s['step']=='before_normal_close')
        changes=[lambda r,p,t,c:r.update(commit_end='a'*40),lambda r,p,t,c:p.update(source_observed=True),
            lambda r,p,t,c:state(r).update(epoch=141),lambda r,p,t,c:state(r).update(retry=True),
            lambda r,p,t,c:state(r)['storage_pet_operation'].update(status='confirmed'),
            lambda r,p,t,c:state(r)['storage_session']['state'].update(epoch=141),
            lambda r,p,t,c:state(r)['world']['inventory']['pocket']['2'].update(count=9),
            lambda r,p,t,c:state(r)['world']['pets']['1:0'].update(projection_revision=1),
            lambda r,p,t,c:r.update(withdraw_retry=1),lambda r,p,t,c:c.update(write_barrier=19),
            lambda r,p,t,c:t.update(epoch=142),lambda r,p,t,c:t.update(retry=0),
            lambda r,p,t,c:t['transport']['last_close'].update(epoch=141)]
        for i,change in enumerate(changes):
            values=actual();change(*values)
            with self.subTest(i=i),self.assertRaises(ValueError):d.baseline(*values)
        terminal=actual()[2];args=SimpleNamespace(offline_state=d.ROOT/d.OFFLINE,offline_state_sha256=d.OFFLINE_SHA)
        self.assertEqual(d.read_offline(args,terminal),d.OFFLINE_SHA)
        terminal['last_event_id']+=1
        with self.assertRaises(ValueError):d.read_offline(args,terminal)
        value=dict(schema='lrmm-starter-reward-registry-v1',revision=1,epoch_high_water=145,
            epoch_state='ready',legacy_digest=None,characters={})
        with patch.object(d,'read_json',return_value=(value,'b'*64)) as read:
            self.assertEqual(d.persistent_epoch(),REGISTRY)
            read.assert_called_once_with(d.ROOT/d.REGISTRY,d.REGISTRY_MAX_BYTES)
        for change in ({'epoch_high_water':142},{'epoch_high_water':True},{'epoch_state':'reserved'}):
            with patch.object(d,'read_json',return_value=(dict(value,**change),'b'*64)),self.assertRaises(ValueError):
                d.persistent_epoch()

    def test_prior_t538_recomputes_rows_and_t534_continuity(self):
        original=json.loads((d.ROOT/d.PREVIOUS_REPORT).read_bytes());proof=json.loads((d.ROOT/d.PREVIOUS_PROOF).read_bytes())
        _,_,public,stored,earlier=d.previous.read_baseline()
        changes=[lambda r:r.update(console_logged_out=False),lambda r:r.update(console_completed_steps=8),
            lambda r:r['comparison']['stored'][0].update(serial='1'),
            lambda r:r['step_observations']['stored']['rows'][0].__setitem__(0,'1'),
            lambda r:r['step_observations']['stored'].update(result_frame='missing_done'),
            lambda r:r['step_observations']['identity_before']['rows'][0].__setitem__(8,0),
            lambda r:r['serial_continuity'].update(match=False)]
        for i,change in enumerate(changes):
            report=copy.deepcopy(original);change(report)
            with self.subTest(i=i),self.assertRaises(ValueError):d.prior_sample(report,proof,public,stored,earlier)

    def invoke(self,values=None,unknown_logout=False,incomplete_step=None,registry_drift_at=None,checkpoint_failure=None):
        values=synthetic_data() if values is None else values;messages=[]
        for i,(step,_) in enumerate(d.QUERY_PLAN):
            messages.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,
                frame='missing_done' if step==incomplete_step else 'complete',rows=values[step])])
        messages.append(dict(kind='final',read_only=True,console_logged_out=not unknown_logout,
            completed=9,stopped=False,diagnostic=diagnostic() if unknown_logout else None))
        sent=[];saved=[];credentials={k:'synthetic_'+k for k in ('system_user','system_password','db_user','db_password')}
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
        failed=False;guard_calls=0
        def checkpoint():
            nonlocal failed
            saved.append(copy.deepcopy(result))
            if checkpoint_failure and not failed and checkpoint_failure(result):
                failed=True;raise ValueError('Synthetic checkpoint failure')
        def registry():
            nonlocal guard_calls
            guard_calls+=1
            return dict(REGISTRY,sha256='d'*64) if guard_calls==registry_drift_at else dict(REGISTRY)
        args=SimpleNamespace(source_commit='a'*40,setup_doc=Path('/synthetic'),offline_state_sha256=d.OFFLINE_SHA)
        _,terminal,public,stored,historical=d.read_baseline()
        with patch.object(d,'source_fingerprints',return_value={'synthetic':'x'}),patch.object(d,'verify_source_commit'), \
             patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=('a'*40+'\n').encode())), \
             patch.object(d,'read_offline',return_value=d.OFFLINE_SHA),patch.object(d,'persistent_epoch',side_effect=registry), \
             patch.object(d.prior,'load_credentials',return_value=credentials),patch.object(d,'console_stream',side_effect=Stream) as stream:
            error=None
            try:d.inspect_save(result,args,{'synthetic':'x'},terminal,public,stored,historical,checkpoint)
            except Exception as exc:error=exc
        self.assertEqual(credentials,{})
        return result,sent,saved,error,stream.call_count

    def test_nine_frames_normal_logout_and_exact_reuse(self):
        r,sent,saved,error,sessions=self.invoke()
        self.assertIsNone(error);self.assertEqual(sessions,1)
        self.assertEqual(sent,[f'CONTINUE {i}\n' for i in range(9) for _ in range(2)])
        self.assertTrue(r['inspection_complete']);self.assertTrue(r['selected_fields_match']);self.assertTrue(r['serial_continuity_match'])
        self.assertFalse(r['serial_continuity']['old_receipt_confirmed'])
        self.assertEqual(r['serial_continuity']['before_counts'],dict(pocket=5,stored=1))
        self.assertEqual(r['serial_continuity']['after_counts'],dict(pocket=6,stored=0))
        self.assertEqual(len(r['local_guard_samples']),20)
        self.assertIsInstance(r['step_observations']['pocket']['rows'][5][0],str)
        self.assertTrue(any('serial_continuity' in s and not s['console_logged_out'] for s in saved))
        self.assertNotIn('"id_idx":',json.dumps(r))
        self.assertIs(d.QUERY_PLAN,d.previous.QUERY_PLAN);self.assertIs(d.REMOTE,d.previous.REMOTE)
        self.assertIs(d.observation,d.previous.observation)
        original=(d.previous.OFFLINE_EPOCH,d.previous.REMOTE,d.shared.REMOTE)
        with patch.object(d.shared,'ConsoleStream') as stream:
            d.console_stream({});stream.assert_called_once_with({},remote=d.REMOTE)
        callbacks=[object() for _ in range(4)]
        with patch.object(d.shared,'run_console') as run:
            d.run_console({},*callbacks)
            run.assert_called_once_with({},*callbacks,query_plan=d.QUERY_PLAN,stream_factory=d.console_stream)
        self.assertEqual(original,(d.previous.OFFLINE_EPOCH,d.previous.REMOTE,d.shared.REMOTE))

    def test_returned_target_missing_replaced_duplicate_and_prior_five_rows(self):
        for change in ('replace','swap','missing','role','target_resource','target_slot','duplicate','still_stored'):
            data=synthetic_data()
            if change=='replace':data['pocket'][5][0]+=100
            elif change=='swap':data['pocket'][0][0],data['pocket'][1][0]=data['pocket'][1][0],data['pocket'][0][0]
            elif change=='missing':data['pocket'].pop();data['counts_before']=data['counts_after']=[[5321,5],[5322,0]]
            elif change=='role':
                for step in ('identity_before','identity_after'):data[step][0][5]+=1
            elif change=='target_resource':data['pocket'][5][3]=999
            elif change=='target_slot':data['pocket'][5][2]=6
            elif change=='duplicate':data['pocket'][5][0]=data['pocket'][0][0]
            else:
                pet=data['pocket'].pop();data['stored']=[[pet[0],0,pet[3]]]
                data['counts_before']=data['counts_after']=[[5321,5],[5322,1]]
            r,sent,_,error,_=self.invoke(data)
            with self.subTest(change=change):
                self.assertFalse(r['serial_continuity_match'])
                if change=='duplicate':self.assertIsInstance(error,ValueError);self.assertEqual(sent[-1],'STOP\n')
                else:self.assertIsNone(error);self.assertTrue(r['inspection_complete'])
                if change in ('replace','swap','role'):self.assertTrue(r['selected_fields_match'])

    def test_metadata_identity_stop_partial_unknown_logout_and_checkpoints(self):
        for step,column,bad in [('tables',1,0),('role_schema',2,0),('pet_schema',2,0),('identity_before',8,0)]:
            data=synthetic_data();data[step][0][column]=bad
            r,sent,saved,error,_=self.invoke(data)
            self.assertIsInstance(error,ValueError);self.assertEqual(sent[-1],'STOP\n')
            self.assertNotIn('counts_before',r['step_observations'])
            self.assertTrue(any(step in s.get('step_observations',{}) for s in saved))
        r,sent,_,error,_=self.invoke(incomplete_step='pocket')
        self.assertIsInstance(error,ValueError);self.assertEqual(sent[-1],'STOP\n');self.assertNotIn('stored',r['step_observations'])
        r,_,_,error,sessions=self.invoke(unknown_logout=True)
        self.assertIsInstance(error,ValueError);self.assertEqual(sessions,1)
        self.assertTrue(r['root_action_required']);self.assertFalse(r['console_logged_out'])
        self.assertTrue(r['serial_continuity']['match']);self.assertFalse(r['serial_continuity_match'])
        self.assertFalse(r['inspection_complete']);self.assertTrue(r['comparison_provisional_until_normal_logout'])
        for at in (3,20):
            r,_,_,error,_=self.invoke(registry_drift_at=at)
            self.assertIsInstance(error,ValueError);self.assertFalse(r['inspection_complete'])
        for condition,expected in [(lambda r:r.get('queries_dispatched')==1,['STOP\n']),
            (lambda r:'tables' in r.get('step_observations',{}),['CONTINUE 0\n','STOP\n'])]:
            _,sent,_,error,_=self.invoke(checkpoint_failure=condition)
            self.assertIsInstance(error,ValueError);self.assertEqual(sent,expected)

    def args(self,path):
        return ['--read-only','--execute-fixed-query','--exclusive-root-lease','--gateway-stopped',
            '--baseline-unchanged-attested','--source-commit','a'*40,
            '--source-digest',d.prior.source_digest(d.source_fingerprints()),
            '--offline-state',str(d.ROOT/d.OFFLINE),'--offline-state-sha256',d.OFFLINE_SHA,
            '--setup-doc',str(path/'missing-credentials'),'--output',str(path/'t541-test.json')]

    def test_preflight_digest_help_no_external_access_and_source_head(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)
            with patch.object(d,'validate_output',return_value=root/'t541-test.json'),patch.object(d,'verify_source_commit'), \
                 patch.object(d,'persistent_epoch') as registry,patch.object(d,'console_stream') as stream, \
                 patch.object(d.prior,'load_credentials') as creds,patch.object(d.shared,'offline_state') as http, \
                 patch('sys.stdout',new_callable=io.StringIO):
                self.assertEqual(d.main(args+['--preflight-only']),0)
                self.assertEqual(d.main(['--print-source-digest']),0)
                with self.assertRaises(SystemExit) as exc:d.main(['--help'])
                self.assertEqual(exc.exception.code,0)
                for invalid in [[],['--query','SELECT 1;'],['--account','1'],['--read-only','--read-only']]:
                    self.assertEqual(d.main(invalid),1)
                for flag in args[:5]:self.assertEqual(d.main([v for v in args if v!=flag]),1)
                for external in (registry,stream,creds,http):external.assert_not_called()
                self.assertFalse((root/'t541-test.json').exists())
        with self.assertRaises(ValueError):d.verify_source_commit('0'*40,d.source_fingerprints())
        with patch.object(d,'SOURCE_NAMES',('x',)),patch.object(d.subprocess,'run',side_effect=[
            SimpleNamespace(returncode=0,stdout=v) for v in (b'a'*40+b'\n',b'x\0',b'changed')]):
            with self.assertRaises(ValueError):d.verify_source_commit('a'*40,{'x':d.sha(b'original')})

    def test_mismatch_partial_and_unknown_logout_report_nonzero(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)
            def mismatch(result,*unused):
                result.update(status='selected_fields_observed',inspection_complete=True,console_logged_out=True,
                    selected_fields_match=True,serial_continuity_match=False)
            def partial(result,*unused):
                result['step_observations']={'pocket':dict(result_frame='missing_done',rows=[['123',1]])}
                result['console_logged_out']=False
                raise ValueError('Synthetic unknown logout')
            for label,action in [('mismatch',mismatch),('partial',partial)]:
                output=root/('t541-'+label+'.json')
                with patch.object(d,'validate_output',return_value=output),patch.object(d,'verify_source_commit'), \
                     patch.object(d,'inspect_save',side_effect=action),patch('sys.stdout',new_callable=io.StringIO):
                    self.assertEqual(d.main(args),1)
                report=json.loads(output.read_bytes())
                self.assertFalse(report['serial_continuity_match']);self.assertEqual(report['maximum_queries'],9)
                self.assertEqual(report['offline_evidence']['epoch'],145)
                if label=='partial':
                    self.assertTrue(report['root_action_required']);self.assertIn('pocket',report['step_observations'])


if __name__=='__main__':unittest.main()
