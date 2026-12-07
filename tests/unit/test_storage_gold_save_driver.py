"""T520 finite offline tests. Synthetic SQL/registry are never actual save evidence."""
import _paths
import ast
import copy
import io
import json
from pathlib import Path
import tempfile
import socket
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_storage_gold_save as d
import check_storage_save as shared
from test_storage_gold_save_model import planned_data as synthetic_data
from test_storage_stack_save_model import U64, sync_counts

CREDS = {k: 'synthetic_'+k for k in ('system_user', 'system_password', 'db_user', 'db_password')}
REGISTRY = dict(epoch_high_water=134, epoch_state='ready', sha256='b'*64)


def actual():
    return (json.loads((d.ROOT/d.REPORT).read_bytes()), json.loads((d.ROOT/d.ROOT_PROOF).read_bytes()))


def diagnostic(logged_out=False):
    return dict(stage='logout', code='console_timeout', console_logged_in=True,
        console_logged_out=logged_out, console_echo_disabled=True, console_echo_restored=True,
        received_bytes=1000, last_prompt='login' if logged_out else 'other', query_done=True,
        query_command_sent=True, query_exit_code=0, sql_error_code=None)


class OfflineOnly(unittest.TestCase):
    def setUp(self):
        guard=patch.object(socket,'socket',side_effect=AssertionError('Offline tests forbid network'))
        guard.start();self.addCleanup(guard.stop)


class BaselineTests(OfflineOnly):
    def test_real_pins_and_precise_single_withdraw_state(self):
        summary, terminal = d.read_baseline()
        self.assertEqual(summary['selected_bag'], d.ordinary(2,10))
        self.assertEqual(summary['shared_items'], [])
        self.assertEqual((summary['gold'],summary['stored_gold']), (9100,4199999900))
        self.assertEqual(summary['old_receipt'], 'unconfirmed/prior_session')
        self.assertEqual(terminal['retry'],1)
        self.assertEqual(d.sha((d.ROOT/d.REPORT).read_bytes()), d.REPORT_SHA)
        self.assertEqual(d.sha((d.ROOT/d.ROOT_PROOF).read_bytes()), d.ROOT_PROOF_SHA)
        self.assertEqual(summary['source_commit'], d.BASELINE_COMMIT)

    def test_status_and_completion_flags_cannot_fake_passed(self):
        for key, bad in [('status','observed'), ('status','failed'), ('actual_game_server',False),
                         ('synthetic_events',True), ('normal_close_verified',1), ('attempted',False),
                         ('source_hashes_stable',False), ('root_action_required',True),
                         ('commit_end','a'*40), ('boundary_failure',{})]:
            report, proof = actual(); report[key] = bad
            with self.subTest(key=key,bad=bad), self.assertRaises(ValueError): d.baseline(report,proof)

    def test_semantic_false_positives_rejected_beyond_pins(self):
        mutations = [
            lambda r,p: r['f7_writes'].update(withdraw=2),
            lambda r,p: r['f7_completed_sends'].update(withdraw=0),
            lambda r,p: r['zone_sends'].update({'105':3}),
            lambda r,p: r.update(send_epochs=[132,133]),
            lambda r,p: r['intent'].update(amount=1),
            lambda r,p: r['intent'].update(expected_gold=9100),
            lambda r,p: r['cut']['operation'].update(stored_gold_observed=True),
            lambda r,p: r['cut'].update(receive_sequence=18),
            lambda r,p: r['cut'].update(body_hex='be28230000'),
            lambda r,p: r['selections'].append(r['selections'][-1]),
            lambda r,p: r['steps'][3]['operation'].update(status='confirmed'),
            lambda r,p: r['steps'][4]['public']['inventory']['pocket']['2'].update(count=7),
            lambda r,p: r['steps'][5]['storage']['state']['catalog'].update(stored_gold=4200000000),
            lambda r,p: r['steps'][5]['storage']['state']['catalog'].update(item_capacity=50),
            lambda r,p: r['close'].update(complete=False),
            lambda r,p: r['terminal_state']['transport']['last_close'].update(roles=['zone']),
            lambda r,p: p.update(source_current_verified=False),
            lambda r,p: p.update(wrapper_exit_code=1),
            lambda r,p: p.update(five_ports_free=False),
            lambda r,p: p.update(gateway_started=True),
            lambda r,p: p['balances'].update(total=4200009001),
            lambda r,p: p['files_sha256'].update({'report.json':'0'*64}),
        ]
        for index, mutate in enumerate(mutations):
            report, proof = actual(); mutate(report,proof)
            with self.subTest(index=index), self.assertRaises(ValueError): d.baseline(report,proof)

    def test_complete_offline_file_pin_and_no_bool_coercion(self):
        terminal = actual()[0]['terminal_state']
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder).resolve()/'offline.json'
            raw = json.dumps(terminal).encode();path.write_bytes(raw)
            args = SimpleNamespace(offline_state=path, offline_state_sha256=d.sha(raw))
            self.assertEqual(d.read_offline(args,terminal), d.sha(raw))
            for key, value in [('retry',0), ('retry',True), ('epoch',135), ('world',{}), ('pending',{}), ('ready',True)]:
                bad=copy.deepcopy(terminal);bad[key]=value
                with self.subTest(key=key,value=value), self.assertRaises(ValueError): d.validate_offline(bad)
            path.write_bytes(raw+b' ')
            with self.assertRaises(ValueError): d.read_offline(args,terminal)
            args.offline_state_sha256=d.sha(raw+b' ')
            other=copy.deepcopy(terminal); other['last_event_id']+=1
            with self.assertRaises(ValueError): d.read_offline(args,other)

    def test_registry_reader_is_bounded_read_only_and_uses_existing_validator(self):
        value=dict(schema='lrmm-starter-reward-registry-v1', revision=1,
                   epoch_high_water=134, epoch_state='ready', legacy_digest=None, characters={})
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();path=root/d.REGISTRY;path.parent.mkdir(parents=True)
            with patch.object(d,'ROOT',root):
                for changed, accepted in [({},True), ({'epoch_high_water':135},False),
                        ({'epoch_state':'advancing'},False), ({'epoch_high_water':True},False),
                        ({'schema':'other'},False), ({'characters':{'unknown':{}}},False)]:
                    raw=json.dumps(dict(value,**changed)).encode();path.write_bytes(raw)
                    if accepted: self.assertEqual(d.persistent_epoch(),dict(REGISTRY,sha256=d.sha(raw)))
                    else:
                        with self.assertRaises(ValueError): d.persistent_epoch()
                    self.assertEqual(path.read_bytes(),raw)
                path.write_bytes(b' '*(d.REGISTRY_MAX_BYTES+1))
                with self.assertRaises(ValueError): d.persistent_epoch()


class DriverTests(OfflineOnly):
    def invoke(self, *, values=None, unknown_logout=False, source_drift=False, head_drift=False,
               registry=None, offline=None, incomplete_step=None, checkpoint_failure=None):
        values = synthetic_data() if values is None else values
        messages=[]
        for index,(step,_) in enumerate(d.QUERY_PLAN):
            messages.extend([dict(kind='ready',index=index),dict(kind='rows',index=index,frame='missing_done' if step == incomplete_step else 'complete',rows=values[step])])
        messages.append(dict(kind='final',read_only=True,console_logged_out=not unknown_logout,
            completed=11,stopped=False,diagnostic=diagnostic() if unknown_logout else None))
        sent=[];saved=[];credentials=dict(CREDS)
        result=dict(selected_fields_match=False,inspection_complete=False,console_logged_out=True,
                    comparison_provisional_until_normal_logout=True,root_action_required=False)
        class Stream:
            stopped=False
            def __init__(self, credentials): pass
            def send(self,line):
                # Host checkpoint must precede permission for each dispatch.
                if line.startswith('CONTINUE') and len(sent)%2==0:
                    index=int(line.split()[1])
                    assert saved[-1]['queries_dispatched']==index+1
                sent.append(line)
                if line=='STOP\n':self.stopped=True
            def receive(self):
                if self.stopped:
                    return dict(kind='final',read_only=True,console_logged_out=True,
                        completed=len(result.get('step_observations',{})),stopped=True,diagnostic=diagnostic(True))
                return messages.pop(0)
            def finish(self): pass
            def close(self): pass
        failed_checkpoint=False
        def checkpoint():
            nonlocal failed_checkpoint
            saved.append(copy.deepcopy(result))
            if checkpoint_failure and not failed_checkpoint and checkpoint_failure(result):
                failed_checkpoint=True
                raise ValueError('Synthetic checkpoint failure')
        args=SimpleNamespace(source_commit='a'*40,setup_doc=Path('/synthetic'),offline_state_sha256='c'*64)
        with patch.object(d,'source_fingerprints',return_value={} if source_drift else {'synthetic':'x'}), \
             patch.object(d,'verify_source_commit'), \
             patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=(('d' if head_drift else 'a')*40+'\n').encode())), \
             patch.object(d,'read_offline',side_effect=offline or (lambda *a:'c'*64)), \
             patch.object(d,'persistent_epoch',side_effect=registry or (lambda:dict(REGISTRY))), \
             patch.object(d.prior,'load_credentials',return_value=credentials) as load, \
             patch.object(d,'console_stream',side_effect=Stream) as stream:
            error=None
            try:d.inspect_save(result,args,{'synthetic':'x'},{},checkpoint)
            except Exception as exc:error=exc
        return result,sent,saved,error,load.call_count,stream.call_count,credentials

    def test_one_session_eleven_steps_checkpoint_before_dispatch_and_validation(self):
        result,sent,saved,error,loads,sessions,creds=self.invoke()
        self.assertIsNone(error);self.assertEqual((loads,sessions),(1,1));self.assertEqual(creds,{})
        self.assertEqual(sent,[f'CONTINUE {i}\n' for i in range(11) for _ in range(2)])
        self.assertEqual(len(result['local_guard_samples']),24)
        self.assertEqual(list(result['step_observations']),[n for n,_ in d.QUERY_PLAN])
        self.assertTrue(result['selected_fields_match']);self.assertTrue(result['inspection_complete'])
        self.assertFalse(result['comparison_provisional_until_normal_logout'])
        self.assertTrue(any('comparison' in r and not r['console_logged_out'] for r in saved))
        self.assertEqual(result['step_observations']['bag']['rows'][0][0],str(U64-1))
        self.assertEqual(result['step_observations']['items']['rows'],[])
        self.assertEqual(result['comparison']['store']['last_store_time'],dict(is_null=False,unix_seconds=1234567890))
        self.assertNotIn('"id_idx":',json.dumps(result))

    def test_unknown_logout_retains_provisional_comparison_and_root_action(self):
        result,sent,saved,error,_,sessions,creds=self.invoke(unknown_logout=True)
        self.assertIsInstance(error,ValueError);self.assertEqual((sessions,len(sent)),(1,22))
        self.assertTrue(result['root_action_required']);self.assertFalse(result['console_logged_out'])
        self.assertFalse(result['inspection_complete']);self.assertFalse(result['selected_fields_match'])
        self.assertTrue(result['comparison_provisional_until_normal_logout']);self.assertEqual(creds,{})
        self.assertIn('identity_after',result['step_observations'])

    def test_ordinary_zero_or_max_serial_valid_and_wrong_balances_retained(self):
        for serial in (0,U64):
            rows=synthetic_data();rows['bag'][0][0]=serial
            result,_,_,error,_,_,_=self.invoke(values=rows)
            self.assertIsNone(error);self.assertTrue(result['selected_fields_match'])
            self.assertEqual(result['comparison']['selected_inventory'][0]['serial'],str(serial))
        rows=synthetic_data();rows['hero'][0][3]=9000;rows['store'][0][0]=4200000000
        result,_,_,error,_,_,_=self.invoke(values=rows)
        self.assertIsNone(error);self.assertTrue(result['inspection_complete'])
        self.assertFalse(result['selected_fields_match'])
        self.assertEqual(result['comparison']['character']['gold'],9000)
        self.assertEqual(result['comparison']['store']['stored_gold'],4200000000)
        self.assertTrue(result['comparison']['checks']['total_gold'])

    def test_extra_shared_items_kept_and_duplicate_serial_is_not_review_gate(self):
        rows=synthetic_data();rows['bag'][0][0]=0
        rows['items']=[[0,8115,0,2,0,0,0,1,-1,0,0]];sync_counts(rows)
        result,_,_,error,_,_,_=self.invoke(values=rows)
        self.assertIsNone(error);self.assertTrue(result['inspection_complete'])
        self.assertFalse(result['selected_fields_match'])
        self.assertEqual(result['comparison']['state'],'mismatch')
        self.assertEqual(result['comparison']['diagnostics']['cross_domain_duplicate_serials'],['0'])
        self.assertFalse(result['comparison']['diagnostics']['serial_overlap_requires_explanation'])
        self.assertEqual(result['step_observations']['items']['rows'],[['0',8115,0,2,0,0,0,1,-1,0,0]])

    def test_validation_failure_preserves_actual_values_before_stop(self):
        for step,column in [('tables',1),('storage_schema',2),('identity_before',1),('counts_before',1)]:
            values=synthetic_data();values[step][0][column]=999
            result,sent,saved,error,_,sessions,creds=self.invoke(values=values)
            self.assertIsInstance(error,ValueError);self.assertEqual(sessions,1);self.assertEqual(creds,{})
            self.assertEqual(sent[-1],'STOP\n');self.assertNotIn('store',result['step_observations'])
            self.assertEqual(result['step_observations'][step]['rows'][0][column],999)
            self.assertTrue(any(step in r.get('step_observations',{}) for r in saved))

    def test_source_head_offline_or_registry_failure_prevents_credentials(self):
        def fail(*args):raise ValueError('synthetic drift')
        for kwargs in [dict(source_drift=True),dict(head_drift=True),dict(offline=fail),dict(registry=fail)]:
            _,sent,_,error,loads,sessions,_=self.invoke(**kwargs)
            self.assertIsInstance(error,ValueError);self.assertEqual((sent,loads,sessions),([],0,0))

    def test_postquery_registry_or_offline_drift_preserves_observation_and_stops(self):
        for mode in ('registry','offline'):
            calls=0
            def guard(*args):
                nonlocal calls
                calls+=1
                if calls==3:
                    if mode=='registry':return dict(REGISTRY,sha256='d'*64)
                    raise ValueError('offline drift')
                return dict(REGISTRY) if mode=='registry' else 'c'*64
            result,sent,_,error,_,sessions,creds=self.invoke(**{mode:guard})
            self.assertIsInstance(error,ValueError);self.assertEqual((sessions,creds),(1,{}))
            self.assertEqual(sent,['CONTINUE 0\n','STOP\n']);self.assertIn('tables',result['step_observations'])

    def test_incomplete_frame_stops_and_preserves_numeric_rows(self):
        result,sent,_,error,_,sessions,_=self.invoke(incomplete_step='bag')
        self.assertIsInstance(error,ValueError);self.assertEqual(sessions,1)
        self.assertEqual(sent[-1],'STOP\n')
        self.assertFalse(result['selected_fields_match'])
        self.assertNotIn('identity_after',result['step_observations'])
        self.assertEqual(result['step_observations']['bag']['rows'][0][0],str(U64-1))

    def test_checkpoint_failure_before_dispatch_never_sends_query(self):
        result,sent,_,error,_,sessions,_=self.invoke(checkpoint_failure=lambda r:r.get('queries_dispatched')==1)
        self.assertIsInstance(error,ValueError);self.assertEqual(sessions,1)
        self.assertEqual(sent,['STOP\n']);self.assertNotIn('step_observations',result)

    def test_checkpoint_failure_after_observation_never_sends_next_query(self):
        result,sent,_,error,_,sessions,_=self.invoke(checkpoint_failure=lambda r:'tables' in r.get('step_observations',{}))
        self.assertIsInstance(error,ValueError);self.assertEqual(sessions,1)
        self.assertEqual(sent,['CONTINUE 0\n','STOP\n'])
        self.assertIn('tables',result['step_observations'])

    def test_final_logout_registry_drift_cannot_pass(self):
        calls=0
        def registry():
            nonlocal calls
            calls+=1
            return dict(REGISTRY,sha256='d'*64) if calls==24 else dict(REGISTRY)
        result,sent,_,error,_,sessions,_=self.invoke(registry=registry)
        self.assertIsInstance(error,ValueError);self.assertEqual((sessions,len(sent)),(1,22))
        self.assertTrue(result['console_logged_out']);self.assertFalse(result['inspection_complete'])
        self.assertFalse(result['selected_fields_match']);self.assertTrue(result['comparison_provisional_until_normal_logout'])

    def test_source_inventory_and_git_freeze_actual_dependencies(self):
        sources=d.source_fingerprints()
        self.assertTrue(set(d.OWN)<=set(sources))
        for name in ('starter_reward_registry','starter_reward_journal','durable_json_store','settings','standalone','starter_reward_session'):
            self.assertIn('gateway/'+name+'.py',sources)
        self.assertNotIn('config.local.json',sources)
        head=d.subprocess.run(['git','-C',str(d.ROOT),'rev-parse','HEAD'],capture_output=True,check=True).stdout.decode().strip()
        with self.assertRaises(ValueError):d.verify_source_commit('0'*40,sources)
        with patch.object(d,'SOURCE_NAMES',('x',)):
            for outputs in [(b'b'*40+b'\n',),(head.encode()+b'\n',b'x\0',b'changed')]:
                with patch.object(d.subprocess,'run',side_effect=[SimpleNamespace(returncode=0,stdout=v) for v in outputs]):
                    with self.assertRaises(ValueError):d.verify_source_commit(head,{'x':d.sha(b'original')})

    def test_transport_is_explicit_fixed_plan_without_shared_mutation(self):
        original=(shared.REMOTE,shared.QUERY_PLAN,shared.QUERIES)
        with patch.object(shared,'ConsoleStream') as stream:
            d.console_stream(CREDS);stream.assert_called_once_with(CREDS,remote=d.REMOTE)
        callbacks=[object() for _ in range(4)]
        with patch.object(shared,'run_console') as run:
            d.run_console(CREDS,*callbacks)
            run.assert_called_once_with(CREDS,*callbacks,query_plan=d.QUERY_PLAN,stream_factory=d.console_stream)
        self.assertEqual(original,(shared.REMOTE,shared.QUERY_PLAN,shared.QUERIES))
        tree=ast.parse(d.REMOTE)
        plan=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PLAN' for t in n.targets))
        self.assertEqual(ast.literal_eval(plan.value),d.model.QUERY_PLAN)
        self.assertEqual(len(d.QUERY_PLAN),11)
        self.assertTrue(all(q.startswith('SELECT ') and q.count(';')==1 for q in d.QUERIES))


class InertEntryTests(OfflineOnly):
    def args(self, root):
        terminal=actual()[0]['terminal_state'];raw=json.dumps(terminal).encode()
        path=root/'offline.json';path.write_bytes(raw)
        return ['--read-only','--execute-fixed-query','--exclusive-root-lease','--gateway-stopped',
            '--baseline-unchanged-attested','--source-commit','a'*40,
            '--source-digest',d.prior.source_digest(d.source_fingerprints()),
            '--offline-state',str(path),'--offline-state-sha256',d.sha(raw),
            '--setup-doc',str(root/'missing-setup'),'--output',str(root/'result.json')]

    def test_help_digest_and_unauthorized_or_arbitrary_flags_inert(self):
        with patch.object(d,'persistent_epoch') as registry,patch.object(d,'console_stream') as console, \
             patch.object(d.prior,'load_credentials') as credentials,patch.object(shared,'offline_state') as http, \
             patch('sys.stdout',new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as e:d.main(['--help'])
            self.assertEqual(e.exception.code,0);self.assertEqual(d.main(['--print-source-digest']),0)
            for args in [[],['--read-only'],['--read-only','--read-only'],['--print-source-digest','--read-only'],
                         ['--query','SELECT 1;'],['--account','1'],['--quantity','2']]:
                self.assertEqual(d.main(args),1)
            registry.assert_not_called();console.assert_not_called();credentials.assert_not_called();http.assert_not_called()

    def test_complete_preflight_does_not_read_registry_credentials_network_or_write_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)+['--preflight-only']
            with patch.object(d.prior,'validate_output',return_value=root/'result.json'), \
                 patch.object(d,'verify_source_commit') as verify,patch.object(d,'persistent_epoch') as registry, \
                 patch.object(d,'console_stream') as console,patch.object(d.prior,'load_credentials') as credentials, \
                 patch.object(shared,'offline_state') as http,patch('sys.stdout',new_callable=io.StringIO):
                self.assertEqual(d.main(args),0);verify.assert_called_once()
                registry.assert_not_called();console.assert_not_called();credentials.assert_not_called();http.assert_not_called()
                self.assertFalse((root/'result.json').exists())

    def test_every_execution_opt_in_required(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)
            with patch.object(d.prior,'load_credentials') as credentials,patch.object(d,'persistent_epoch') as registry, \
                 patch('sys.stdout',new_callable=io.StringIO):
                for flag in args[:5]:
                    with self.subTest(flag=flag):self.assertEqual(d.main([v for v in args if v!=flag]),1)
                credentials.assert_not_called();registry.assert_not_called()

    def test_main_returns_nonzero_for_mismatch_even_with_normal_logout(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();args=self.args(root)
            def inspect(result,*args):
                result.update(status='selected_fields_observed',inspection_complete=True,console_logged_out=True,
                              selected_fields_match=False,comparison=dict(state='mismatch'))
            with patch.object(d.prior,'validate_output',return_value=root/'result.json'), \
                 patch.object(d,'verify_source_commit'),patch.object(d,'inspect_save',side_effect=inspect), \
                 patch('sys.stdout',new_callable=io.StringIO):
                self.assertEqual(d.main(args),1)
                result=json.loads((root/'result.json').read_bytes())
                self.assertFalse(result['selected_fields_match']);self.assertFalse(result['root_action_required'])


if __name__=='__main__':unittest.main()
