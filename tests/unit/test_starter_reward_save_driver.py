"""T250 synthetic reports/SQL and mocked transports, never real connections."""
import _paths
from contextlib import ExitStack, nullcontext
import copy
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import itertools
import json
from pathlib import Path
import socket
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_starter_reward_save as driver
from starter_reward_journal import StarterRewardJournal
from starter_reward_snapshot import canonical_baseline
import test_starter_reward_snapshot as vectors
import test_starter_reward_journal as journal_vectors
import test_starter_reward_save_model as sql_vectors

SOURCES = {'gateway/synthetic.py': 'a' * 64, 'web/index.html': 'b' * 64}
COMMIT = 'c' * 40
NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)
CREDENTIALS = {k: 'SECRET_SENTINEL' for k in ('system_user', 'system_password', 'db_user', 'db_password')}


class DriverTests(unittest.TestCase):
    def evidence(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name).resolve() / 'synthetic-journal.json'
        live = driver.t248()
        journal = StarterRewardJournal(path)
        journal.prepare(journal_vectors.request('once'), canonical_baseline(vectors.snapshot()), vectors.manifest())
        journal.mark_may_have_sent('once', 50)
        journal.seal_source('once', 'entry_changed')
        journal.record_postcondition('once', vectors.destination(), 'destination_entry')
        destination_receipt = journal.get('once')
        journal.record_postcondition('once', vectors.destination(epoch=13, generation=1), 'reentry')
        reentry_receipt = journal.get('once')
        def public(epoch):
            return live.public_snapshot(dict(epoch=epoch, ready=True, phase='online', retry=0,
                world=vectors.destination(epoch=epoch)['world']))
        operation = live.journal_evidence(json.loads(path.read_bytes()), 'once', reentry_receipt,
            public(13), intent=reentry_receipt['intent'], destination_receipt=destination_receipt,
            destination_public=public(11))
        states = [driver.expected_offline(12, 11), driver.expected_offline(14, 13)]
        report = dict(tool='T248', status='passed', first_grant=True, actual_game_server=True,
            synthetic_events=False, ended_offline=True, source_hashes_stable=True, assets_stable=True,
            errors=[], exclusive_root_lease_attested=True, loaded_source_attested_by_root=True,
            fixed_target=driver.prior.FIXED_TARGET, commit_start=COMMIT, commit_end=COMMIT,
            source_sha256_start=SOURCES, source_sha256_end=SOURCES, source_digest=live.digest(SOURCES),
            assets={'/index.html': SOURCES['web/index.html']}, started_utc=(NOW-timedelta(minutes=2)).isoformat(),
            finished_utc=(NOW-timedelta(minutes=1)).isoformat(), journal_sha256='d'*64,
            requests=[dict(method='POST', path=p, stage='synthetic') for p in driver.POST_PATHS],
            reward_intent=reentry_receipt['intent'], journal_evidence=operation,
            destination_receipt=destination_receipt, destination_public=public(11),
            reentry_receipt=reentry_receipt, reentry_public=public(13),
            closes=[s['transport']['last_close'] for s in states],
            steps=[dict(s, step='normal_closed_cycle_'+str(i)) for i,s in enumerate(states)])
        live.hashes = lambda: copy.deepcopy(SOURCES)
        return report, live

    def validate(self, report, live):
        with patch.object(driver, 't248', return_value=live):
            return driver.validate_evidence(report, SOURCES, COMMIT, driver.expected_offline(14,13), NOW)

    def test_pinned_report_replays_full_both_stage_evidence_no_live_journal(self):
        report, live = self.evidence()
        with patch.object(Path, 'open', side_effect=AssertionError('no live journal read')):
            snapshot = self.validate(report, live)
        self.assertEqual(set(snapshot), set(driver.SNAPSHOT_KEYS))
        self.assertEqual(snapshot['epoch'], 13)
        self.assertTrue(driver.model.normalize_snapshot(snapshot)['complete'])

    def test_report_refuses_stale_failed_synthetic_source_close_and_evidence_drift(self):
        report, live = self.evidence()
        mutations = [
            lambda r:r.update(status='failed'), lambda r:r.update(synthetic_events=True),
            lambda r:r.update(ended_offline=False), lambda r:r.update(first_grant=False),
            lambda r:r.update(finished_utc=(NOW-timedelta(hours=1)).isoformat()),
            lambda r:r.update(finished_utc=(NOW+timedelta(seconds=1)).isoformat()),
            lambda r:r.update(commit_end='e'*40), lambda r:r.update(source_sha256_end={}),
            lambda r:r['closes'][1].update(epoch=12), lambda r:r['closes'][0].update(complete=False),
            lambda r:r['steps'][-1].update(retry=1), lambda r:r['steps'][-1].update(step='failure_closed'),
            lambda r:r['requests'].append(dict(method='POST',path='/api/login')),
            lambda r:r['reward_intent'].update(revision=99),
            lambda r:r['reentry_public']['player'].update(gold=1),
            lambda r:r['destination_receipt']['source'].update(observation_count=123),
            lambda r:r['journal_evidence']['postcondition']['reentry']['snapshot']['barriers']['pets'].update(complete=False),
        ]
        for i, mutate in enumerate(mutations):
            changed = copy.deepcopy(report); mutate(changed)
            with self.subTest(i=i), self.assertRaises(Exception):self.validate(changed, live)

    def test_report_bytes_hash_duplicate_keys_size_and_symlink_bound(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve(); (root/'var').mkdir()
        path = root/'var/report.json'; path.write_text('{"status":"synthetic"}')
        with patch.object(driver,'ROOT',root):
            self.assertEqual(driver.read_report(path,driver.sha(path.read_bytes())), {'status':'synthetic'})
            with self.assertRaises(ValueError):driver.read_report(path,'0'*64)
            path.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError):driver.read_report(path,driver.sha(path.read_bytes()))
            path.write_text(' ' * (driver.MAX_REPORT_BYTES + 1))
            with self.assertRaises(ValueError):driver.read_report(path,driver.sha(path.read_bytes()))
            link=root/'var/link.json';link.symlink_to(path)
            with self.assertRaises(ValueError):driver.read_report(link,'0'*64)

    def inspect(self, mutate_reply=None, mutate_state=None, mutate_sources=None):
        snapshot, data = sql_vectors.fixture()
        next(v for v in snapshot['world']['inventory']['pocket'].values() if v['item']==8326)['duration']=10800
        index=next(i for i,r in enumerate(data['rows']['u_item']) if r[1+driver.model.ITEM_COLUMNS.index('item_idx')]==8326)
        sql_vectors.set_field(data,'u_item','duration',10800,index)
        expected = driver.expected_offline(14,13)
        credentials = dict(CREDENTIALS)
        replies = [dict(npc_columns=data['table_rows'],tabular_rows=[])]
        replies += [dict(npc_columns=data['metadata'][t],tabular_rows=[]) for t in driver.model.TABLES]
        replies += [dict(npc_columns=[],tabular_rows=data['counts_before'])]
        replies += [dict(npc_columns=[],tabular_rows=data['rows'][t]) for t in driver.model.TABLES]
        replies += [dict(npc_columns=[],tabular_rows=data['counts_after'])]
        replies = [dict(r,read_only=True,console_logged_out=True) for r in replies]
        if mutate_reply:mutate_reply(replies)
        result = dict(console_logged_out=False, selected_fields_match=False, inspection_complete=False)
        with ExitStack() as stack:
            stack.enter_context(patch.object(driver,'source_fingerprints',side_effect=mutate_sources or (lambda:SOURCES)))
            stack.enter_context(patch.object(driver,'offline_state',side_effect=mutate_state or (lambda:copy.deepcopy(expected))))
            credential_mock=stack.enter_context(patch.object(driver,'load_credentials',return_value=credentials))
            query_mock=stack.enter_context(patch.object(driver,'run_console',side_effect=replies))
            guard=stack.enter_context(patch.object(driver,'read_report'))
            try:
                driver.inspect_save(result,SOURCES,Path('/synthetic-private-doc'),expected,snapshot,guard)
            except Exception as exc:
                return result,query_mock,credential_mock,credentials,exc
        return result,query_mock,credential_mock,credentials,None

    def test_thirteen_fixed_queries_guarded_both_sides_preserve_numeric_model_observations(self):
        result, queries, loader, credentials, error=self.inspect()
        self.assertIsNone(error)
        self.assertEqual([c.args[0]['query'] for c in queries.call_args_list],list(driver.QUERIES))
        self.assertEqual(len(result['offline_samples']),28)
        self.assertEqual(result['queries_dispatched'],13)
        self.assertTrue(result['selected_fields_match'])
        self.assertEqual(result['comparison']['stored']['u_hero'][0]['serial'],str(driver.model.SERIAL))
        self.assertEqual(result['comparison']['stored']['u_item'][0]['serial'],str(2**63+1))
        self.assertEqual(result['comparison']['persistence'],'partial_field_observation')
        self.assertIn('other_item_and_pet_duration_units_and_elapsed_time',result['comparison']['unknown'])
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))
        self.assertEqual(credentials,{})
        loader.assert_called_once()

    def test_metadata_count_parse_and_logout_failures_stop_without_retry(self):
        cases = [
            (lambda r:r[0].update(npc_columns=[]),1),
            (lambda r:r[1]['npc_columns'][0].update(name='wrong'),6),
            (lambda r:r[6]['tabular_rows'][0].__setitem__(1,2),7),
            (lambda r:r[7].update(tabular_rows=[]),8),
            (lambda r:r[8]['tabular_rows'][0].__setitem__(2,None),9),
            (lambda r:r[0].update(console_logged_out=False),1),
            (lambda r:r[0].update(read_only=False),1),
            (lambda r:r[0].update(npc_columns=[{}]*1867),1),
            (lambda r:r[12]['tabular_rows'][1].__setitem__(1,0),13),
        ]
        for mutation,count in cases:
            with self.subTest(count=count):
                result,queries,_,credentials,error=self.inspect(mutation)
                self.assertIsNotNone(error);self.assertEqual(queries.call_count,count)
                self.assertFalse(result['selected_fields_match']);self.assertNotIn('comparison',result)
                self.assertEqual(credentials,{})

    def test_offline_or_source_drift_before_or_after_query_fails_closed(self):
        for changed in ('epoch','retry','connected','close','source'):
            calls=[0]
            def state():
                calls[0]+=1; value=driver.expected_offline(14,13)
                if calls[0]>=3:
                    if changed=='epoch':value['epoch']=16
                    if changed=='retry':value['retry']=1
                    if changed=='connected':value['connected']=True
                    if changed=='close':value['transport']['last_close']['roles']=['login']
                return value
            def source():
                return {} if changed=='source' and calls[0]>=3 else SOURCES
            with self.subTest(changed=changed):
                result,queries,_,credentials,error=self.inspect(mutate_state=state,mutate_sources=source)
                self.assertIsNotNone(error);self.assertEqual(queries.call_count,1)
                self.assertNotIn('comparison',result);self.assertEqual(credentials,{})

    def test_initial_offline_failure_never_loads_credentials(self):
        _,queries,loader,_,error=self.inspect(mutate_state=lambda:{})
        self.assertIsNotNone(error);queries.assert_not_called();loader.assert_not_called()

    def test_query_timeout_post_guard_still_runs_credentials_clear_no_retry(self):
        def timeout(replies):replies[0]=TimeoutError('SECRET_SENTINEL')
        result,queries,_,credentials,error=self.inspect(timeout)
        self.assertIsInstance(error,TimeoutError)
        self.assertEqual(queries.call_count,1)
        self.assertEqual(len(result['offline_samples']),3)
        self.assertEqual(credentials,{})
        self.assertFalse(result['console_logged_out'])
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))

    def test_mismatch_preserves_actual_fields_and_unknown_without_success(self):
        def changed(replies):
            index=driver.model.HERO_COLUMNS.index('now_zone_x')+2
            replies[7]['tabular_rows'][0][index]+=1
        result,queries,_,credentials,error=self.inspect(changed)
        self.assertIsNone(error);self.assertEqual(queries.call_count,13)
        self.assertEqual(result['status'],'selected_fields_observed')
        self.assertFalse(result['selected_fields_match'])
        self.assertEqual(result['comparison']['state'],'mismatch')
        self.assertEqual(result['comparison']['stored']['u_hero'][0]['now_zone_x'],91)
        self.assertTrue(result['comparison']['unknown']);self.assertEqual(credentials,{})

    def test_main_sanitizes_timeout_retains_failure_and_refuses_overwrite(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        root=Path(folder.name).resolve();out=root/'var/result.json'
        args=['--exclusive-root-lease','--loaded-source-attested','--read-only',
              '--source-digest',driver.prior.source_digest(SOURCES),'--source-commit',COMMIT,
              '--reward-report-sha256','d'*64,'--setup-doc',str(root/'private.doc'),
              '--reward-report',str(root/'var/input.json'),'--output',str(out),
              '--expected-offline-epoch','14','--expected-close-epoch','13']
        report=dict(journal_sha256='d'*64,journal_evidence={'postcondition':{'reentry':{'snapshot':{'digest':'e'*64}}}})
        output=io.StringIO()
        with patch.object(driver.prior,'ROOT',root),patch.object(driver,'source_fingerprints',return_value=SOURCES), \
             patch.object(driver,'read_report',return_value=report), \
             patch.object(driver,'validate_evidence',return_value={}), \
             patch.object(driver,'total_deadline',return_value=nullcontext()) as deadline, \
             patch.object(driver,'inspect_save',side_effect=subprocess.TimeoutExpired('SECRET_SENTINEL',50)), \
             patch.object(driver,'load_credentials',side_effect=AssertionError('forbidden')), \
             patch.object(driver,'offline_state',side_effect=AssertionError('forbidden')), \
             patch.object(subprocess,'run',side_effect=AssertionError('forbidden')),patch('sys.stdout',output):
            self.assertEqual(driver.main(args),1)
            saved=json.loads(out.read_bytes())
            self.assertEqual(saved['status'],'failed');self.assertTrue(saved['root_action_required'])
            self.assertFalse(saved['selected_fields_match']);self.assertNotIn('comparison',saved)
            self.assertNotIn('SECRET_SENTINEL',out.read_text()+output.getvalue())
            deadline.assert_called_once()
            original=out.read_bytes()
            self.assertEqual(driver.main(args),1)
            self.assertEqual(out.read_bytes(),original)

    def test_help_digest_and_missing_optins_have_no_external_effects(self):
        with patch.object(driver,'source_fingerprints',return_value=SOURCES), \
             patch.object(driver,'load_credentials',side_effect=AssertionError('credentials forbidden')), \
             patch.object(driver,'offline_state',side_effect=AssertionError('network forbidden')), \
             patch.object(driver,'read_report',side_effect=AssertionError('report forbidden')), \
             patch.object(subprocess,'run',side_effect=AssertionError('process forbidden')), \
             patch('sys.stdout',io.StringIO()):
            self.assertEqual(driver.main([]),1)
            self.assertEqual(driver.main(['--read-only']),1)
            self.assertEqual(driver.main(['--print-source-digest','--read-only']),1)
            self.assertEqual(driver.main(['--print-source-digest']),0)
            with self.assertRaises(SystemExit) as stopped:driver.main(['--help'])
            self.assertEqual(stopped.exception.code,0)

    def test_import_is_inert_without_credentials_process_network_or_report_reads(self):
        spec=importlib.util.spec_from_file_location('t250_inert_import',driver.__file__)
        module=importlib.util.module_from_spec(spec)
        with patch.object(subprocess,'run',side_effect=AssertionError('process forbidden')), \
             patch.object(subprocess,'check_output',side_effect=AssertionError('process forbidden')), \
             patch.object(socket,'socket',side_effect=AssertionError('network forbidden')), \
             patch.object(Path,'read_bytes',side_effect=AssertionError('report read forbidden')), \
             patch.object(driver.prior,'load_credentials',side_effect=AssertionError('credentials forbidden')):
            spec.loader.exec_module(module)
        self.assertEqual(len(module.QUERY_PLAN),13)

    def test_console_adapter_fixed_query_credentials_stdin_only_and_redacted_errors(self):
        payload=dict(CREDENTIALS,query=driver.QUERIES[0])
        completed=SimpleNamespace(returncode=0,stdout='{}')
        with patch.object(subprocess,'run',return_value=completed) as run:
            self.assertEqual(driver.run_console(payload),{})
            argv=run.call_args.args[0]
            self.assertNotIn('SECRET_SENTINEL',json.dumps(argv))
            self.assertIn('SECRET_SENTINEL',run.call_args.kwargs['input'])
            self.assertEqual(run.call_args.kwargs['timeout'],50)
            for sql in ('SELECT 1;',driver.QUERIES[0]+' SELECT 2;', 'DELETE FROM gamedata.u_hero;'):
                with self.assertRaises(ValueError):driver.run_console(dict(payload,query=sql))
            self.assertEqual(run.call_count,1)
        with patch.object(subprocess,'run',return_value=SimpleNamespace(returncode=1,stdout='SECRET_SENTINEL')):
            with self.assertRaises(ValueError) as caught:driver.run_console(payload)
            self.assertNotIn('SECRET_SENTINEL',str(caught.exception))


class FakeSocket:
    def __init__(self, existing=False, overflow=False, sql_error=False, timeout=False):
        self.sent=[];self.pending=[];self.closed=False
        self.existing=existing;self.overflow=overflow;self.sql_error=sql_error
        self.timeout=timeout
    def settimeout(self,value):pass
    def connect(self,path):self.path=path
    def sendall(self,data):
        text=data.decode().rstrip('\n');self.sent.append(text)
        if len(self.sent)==1:self.pending.append(b'[root@test ~]# ' if self.existing else b'login: ')
        elif len(self.sent)==2:self.pending.append(b'Password: ')
        elif len(self.sent)==3:self.pending.append(b'[root@test ~]# ')
        elif len(self.sent)==5:
            if self.timeout:pass
            elif self.overflow:self.pending.extend([b'x'*16384]*129)
            else:self.pending.append(b'2470\t1\t7716319698333339649\nLRMM_QUERY_DONE:'+ (b'1' if self.sql_error else b'0')+b'\n[root@test ~]# ')
        elif text=='exit':self.pending.append(b'login: ')
    def recv(self,size):
        if self.pending:return self.pending.pop(0)
        if self.timeout:raise socket.timeout()
        raise RuntimeError('synthetic no pending data')
    def close(self):self.closed=True


class RemoteOwnershipTests(unittest.TestCase):
    def execute(self, fake):
        output=io.StringIO()
        with patch.object(socket,'socket',return_value=fake),patch('time.sleep'),patch('sys.stdout',output):
            exec(driver.REMOTE.replace('PAYLOAD',repr(dict(CREDENTIALS,query=driver.QUERIES[0])),1),{})
        return json.loads(output.getvalue())

    def test_existing_shell_zero_query_zero_exit(self):
        fake=FakeSocket(existing=True)
        with self.assertRaisesRegex(RuntimeError,'existing_console_refused'):self.execute(fake)
        self.assertEqual(fake.sent,['']);self.assertTrue(fake.closed)

    def test_owned_normal_console_logged_out_and_exact_integer_preserved(self):
        fake=FakeSocket();result=self.execute(fake)
        self.assertTrue(result['console_logged_out']);self.assertTrue(result['read_only'])
        self.assertEqual(result['tabular_rows'][0][-1],7716319698333339649)
        self.assertEqual(fake.sent[-1],'exit');self.assertTrue(fake.closed)
        self.assertEqual(sum('mysql -u' in s for s in fake.sent),1)

    def test_overflow_closes_transport_without_blind_logout_or_retry(self):
        fake=FakeSocket(overflow=True)
        with self.assertRaisesRegex(RuntimeError,'console_limit'):self.execute(fake)
        self.assertNotIn('exit',fake.sent);self.assertTrue(fake.closed)
        self.assertEqual(sum('mysql -u' in s for s in fake.sent),1)

    def test_known_sql_error_normal_logout_then_failure(self):
        fake=FakeSocket(sql_error=True)
        with self.assertRaisesRegex(RuntimeError,'query_failed'):self.execute(fake)
        self.assertEqual(fake.sent[-1],'exit');self.assertTrue(fake.closed)

    def test_query_timeout_closes_without_blind_exit_or_retry(self):
        fake=FakeSocket(timeout=True)
        with patch('time.monotonic',side_effect=itertools.count()), \
             self.assertRaisesRegex(RuntimeError,'console_timeout'):
            self.execute(fake)
        self.assertNotIn('exit',fake.sent);self.assertTrue(fake.closed)
        self.assertEqual(sum('mysql -u' in s for s in fake.sent),1)


if __name__=='__main__':unittest.main()
