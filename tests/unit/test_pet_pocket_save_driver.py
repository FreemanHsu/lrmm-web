"""T300 archived public inputs plus SYNTHETIC SQL; all external I/O mocked."""
import _paths
from contextlib import ExitStack, nullcontext
import copy
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import check_pet_pocket_save as driver
import test_starter_reward_save_driver as old_tests

NOW = datetime(2026, 12, 7, 4, 0, tzinfo=timezone.utc)
EXPECTED = driver.expected_offline(18, 17)
COMMIT = 'c' * 40
CREDS = {k: 'SECRET_SENTINEL' for k in ('system_user', 'system_password', 'db_user', 'db_password')}


def fixture():
    evidence = driver.read_evidence()
    report = json.loads(evidence[driver.REENTRY])
    old = json.loads(evidence[driver.OLD_SQL])
    save = driver.transport.model
    stored = copy.deepcopy(old['comparison']['stored'])
    stored['u_hero'][0].update(now_zone_x=107, now_zone_y=108)
    for pet in stored['u_hench_1']:
        if pet['hench_order'] == 0:
            pet['hench_order'] = 19
    rows = {t: [[save.MARKERS[t]] + ([1] if t == 'u_hero' else [])
        + [int(r[c]) for c in save.COLUMNS[t]] for r in stored[t]] for t in save.TABLES}
    schemas = [dict(ordinal=r['ordinal'], name=str(2620+i)+'__'+r['name'])
        for i,t in enumerate(save.TABLES) for r in old['metadata'][t]]
    values = [[dict(ordinal=1,name=t) for t in save.TABLES], schemas, old['counts_before'],
              *[rows[t] for t in save.TABLES], old['counts_after']]
    replies = [dict(read_only=True, console_logged_out=True, npc_columns=[], tabular_rows=[],
        **{}) for _ in values]
    for value,reply,(_,_,key) in zip(values,replies,driver.QUERY_PLAN):
        reply[key] = value
    return evidence, report, replies


class PocketDriverTests(unittest.TestCase):
    def setUp(self):
        self.evidence, self.report, self.replies = fixture()
        # Every test is fenced against accidentally opening real transport/process.
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(socket, 'socket', side_effect=AssertionError('network')))
        self.stack.enter_context(patch.object(subprocess, 'Popen', side_effect=AssertionError('process')))

    def patches(self, replies=None, source=None, offline=None, guard=None):
        stack = ExitStack()
        self.addCleanup(stack.close)
        sources = {'synthetic': 'a'*64}
        mocks = {}
        for name, kwargs in (
            ('source_fingerprints', dict(return_value=sources) if source is None else dict(side_effect=source)),
            ('offline_state', dict(return_value=copy.deepcopy(EXPECTED)) if offline is None else dict(side_effect=offline)),
            ('load_credentials', dict(return_value=dict(CREDS))),
            ('run_console', dict(side_effect=self.replies if replies is None else replies))):
            mocks[name] = stack.enter_context(patch.object(driver,name,**kwargs))
        mocks['guard'] = guard or unittest.mock.Mock()
        return sources, mocks

    def inspect(self, sources, mocks, result=None):
        result = dict(console_logged_out=True, queries_dispatched=0) if result is None else result
        driver.inspect_save(result,sources,Path('/not-read'),EXPECTED,self.report['reentry_public'],
                            self.evidence,mocks['guard'])
        return result

    def validation_patches(self, evidence=None):
        evidence = self.evidence if evidence is None else evidence
        move, report = (json.loads(evidence[p]) for p in (driver.MOVE, driver.REENTRY))
        sources = copy.deepcopy(report['source_sha256_start'])
        sources.update(report['loaded_gateway_sha256'])
        sources.update({p: sources.get(p, 'f'*64) for p in driver.OWN_SOURCES})
        sources.update(driver.PINS)
        def git(commit, paths):
            if commit == COMMIT:
                return dict(sources)
            source = move if commit == driver.MOVE_COMMIT else report
            return dict(source['tool_tracked_tree_sha256'])
        stack = ExitStack(); self.addCleanup(stack.close)
        stack.enter_context(patch.object(driver.transport,'git_fingerprints',side_effect=git))
        # Historical sources use immutable Git blobs; this one gateway lookup is mocked too.
        observe = driver.transport.t251()
        observe.loaded_gateway_sources = lambda commit: copy.deepcopy(report['loaded_gateway_sha256'])
        stack.enter_context(patch.object(driver.transport,'t251',return_value=observe))
        return sources

    def validate(self, evidence=None, now=NOW, expected=EXPECTED):
        evidence = self.evidence if evidence is None else evidence
        sources = self.validation_patches(evidence)
        return driver.validate_evidence(evidence,sources,COMMIT,expected,driver.MOVE_COMMIT,now)

    def test_archived_evidence_new_current_public_no_private_snapshot(self):
        current, report = self.validate()
        self.assertEqual(current,self.report['reentry_public'])
        self.assertEqual(current['epoch'],17)
        self.assertNotIn('barriers',current)
        self.assertNotIn('owner',current)
        self.assertFalse(report['current_starter_snapshot_available'])

    def test_historical_source_changes_do_not_require_new_login(self):
        sources = self.validation_patches()
        sources['tools/research_creation_initial_profile.py'] = 'e'*64
        current,_ = driver.validate_evidence(self.evidence,sources,COMMIT,EXPECTED,driver.MOVE_COMMIT,NOW)
        self.assertEqual(current['epoch'],17)

    def test_stale_future_old_session_and_bad_sha_refused(self):
        for now in (NOW+timedelta(hours=1), NOW-timedelta(minutes=2)):
            with self.subTest(now=now), self.assertRaises(Exception): self.validate(now=now)
        with self.assertRaises(Exception): self.validate(expected=driver.expected_offline(16,15))
        for key in driver.PINS:
            changed = dict(self.evidence); changed[key] += b'\n'
            with self.subTest(key=key), self.assertRaises(Exception): self.validate(evidence=changed)

    def test_semantic_tampering_rejected_even_with_test_pin_override(self):
        mutations = [lambda r:r.update(status='failed'), lambda r:r.update(synthetic_events=True),
            lambda r:r.update(original_reward_operation_sha256='0'*64),
            lambda r:r['steps'][1]['characters'][1].update(slot=0),
            lambda r:r['steps'][1]['characters'][1].update(type=1),
            lambda r:r['steps'][1].update(retry=1), lambda r:r['closes'][0].update(complete=False),
            lambda r:r['requests'][-1].update(path='/api/pets/move'),
            lambda r:r['requests'][4]['body'].update(slot=0),
            lambda r:r['responses'][-1].update(status=500),
            lambda r:r['reentry_context'].update(epoch=15),
            lambda r:r['reentry_context'].update(retry=1),
            lambda r:r['reentry_context']['packet_counts'].update(**{'zone:send:131':1}),
            lambda r:r['last_public']['player'].update(gold=1),
            lambda r:r['reentry_public']['inventory']['pocket']['0'].update(count=2),
            lambda r:r['source_sha256_end'].update(**{'gateway/standalone.py':'0'*64}),
            lambda r:r['tool_tracked_tree_sha256'].update(**{'gateway/standalone.py':'0'*64}),
            lambda r:r.update(loaded_gateway_commit='f'*40),
            lambda r:r['actual_loaded_static_sha256'].update(**{'/':'0'*64}),
            lambda r:r['original_receipt_before'].update(extra=True)]
        for i,mutate in enumerate(mutations):
            with self.subTest(i=i):
                report = copy.deepcopy(self.report); mutate(report)
                evidence = dict(self.evidence); evidence[driver.REENTRY] = json.dumps(report).encode()
                pins = dict(driver.PINS); pins[driver.REENTRY] = driver.sha(evidence[driver.REENTRY])
                with patch.object(driver,'PINS',pins), self.assertRaises(Exception):
                    self.validate(evidence=evidence)

    def test_nine_queries_exact_order_twenty_offline_guards_clear_credentials(self):
        sources,mocks = self.patches()
        creds = mocks['load_credentials'].return_value
        result = self.inspect(sources,mocks)
        self.assertEqual([c.args[0]['query'] for c in mocks['run_console'].call_args_list],list(driver.QUERIES))
        self.assertEqual(len(driver.QUERIES),9)
        self.assertEqual(mocks['offline_state'].call_count,20)
        self.assertEqual(mocks['source_fingerprints'].call_count,40)
        self.assertEqual(mocks['guard'].call_count,20)
        self.assertEqual(creds,{})
        self.assertTrue(result['inspection_complete']); self.assertTrue(result['selected_fields_match'])
        self.assertEqual(result['comparison']['persistence'],'partial_field_observation')
        self.assertEqual(result['comparison']['stored']['u_hero'][0]['serial'],'7716319698333339649')
        self.assertIs(type(result['comparison']['stored']['u_hench_1'][0]['duration']),int)
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))

    def test_initial_source_offline_and_evidence_gates_before_credentials(self):
        for mode in ('source','offline','evidence'):
            with self.subTest(mode=mode):
                kwargs = dict(source=[{}]) if mode=='source' else dict(offline=[dict(EXPECTED,retry=1)]) if mode=='offline' else dict(guard=unittest.mock.Mock(side_effect=ValueError('changed')))
                sources,mocks = self.patches(**kwargs)
                with self.assertRaises(Exception): self.inspect(sources,mocks)
                mocks['load_credentials'].assert_not_called(); mocks['run_console'].assert_not_called()

    def test_every_pre_post_sample_stops_on_offline_or_source_drift(self):
        for sample in range(20):
            for mode in ('offline','source'):
                with self.subTest(sample=sample,mode=mode):
                    if mode=='offline':
                        states = [copy.deepcopy(EXPECTED) for _ in range(20)]
                        states[sample]['retry'] = 1
                        args = dict(offline=states)
                    else:
                        args = dict(source=[{'synthetic':'a'*64}]*(sample*2)+[{}])
                    sources,mocks = self.patches(**args)
                    result = {}
                    with self.assertRaises(Exception): self.inspect(sources,mocks,result)
                    self.assertNotIn('comparison',result)
                    self.assertLessEqual(mocks['run_console'].call_count,9)

    def test_schema_counts_null_width_bool_and_numeric_overflow_fail_closed(self):
        mutations = [(0,lambda r:r['npc_columns'].pop()),
            (1,lambda r:r['npc_columns'].pop()), (2,lambda r:r['tabular_rows'][0].__setitem__(1,2)),
            (3,lambda r:r['tabular_rows'][0].pop()),
            (3,lambda r:r['tabular_rows'][0].__setitem__(2,True)),
            (3,lambda r:r['tabular_rows'][0].__setitem__(4,2**64)),
            (4,lambda r:r['tabular_rows'][0].__setitem__(-1,None)),
            (8,lambda r:r['tabular_rows'][1].__setitem__(1,11))]
        for index,mutate in mutations:
            replies = copy.deepcopy(self.replies); mutate(replies[index])
            sources,mocks = self.patches(replies=replies); result={}
            with self.subTest(index=index), self.assertRaises(Exception): self.inspect(sources,mocks,result)
            self.assertNotIn('comparison',result)
            self.assertLessEqual(mocks['run_console'].call_count,9)

    def test_valid_32_64_bit_tamper_is_mismatch_not_false_match(self):
        save = driver.transport.model
        for table,column,value in [('u_hero','gold',2**32-1), ('u_hench_1','serial',2**64-1),
                                  ('u_hench_1','duration',2**32-1)]:
            replies = copy.deepcopy(self.replies)
            index = 3+list(save.TABLES).index(table)
            offset = 2 if table=='u_hero' else 1
            replies[index]['tabular_rows'][0][offset+save.COLUMNS[table].index(column)] = value
            sources,mocks = self.patches(replies=replies)
            result=self.inspect(sources,mocks)
            self.assertFalse(result['selected_fields_match'])
            self.assertEqual(result['comparison']['state'],'mismatch')
            if column=='serial': self.assertIn(str(2**64-1),json.dumps(result))

    def test_partial_failure_diagnostic_survives_post_guard_failure(self):
        failure = driver.transport.transport_failure('ssh_timeout')
        for broken_guard in (False,True):
            replies = self.replies[:3]+[failure]
            guard = unittest.mock.Mock(side_effect=[None]*8+[ValueError('post')] if broken_guard else None)
            sources,mocks = self.patches(replies=replies,guard=guard); result={}
            with self.assertRaises(Exception): self.inspect(sources,mocks,result)
            self.assertEqual(mocks['run_console'].call_count,4)
            self.assertEqual(result['console_diagnostic'],failure.diagnostic)
            self.assertFalse(result['console_logged_out']); self.assertNotIn('comparison',result)

    def test_transport_is_exact_shared_fixed_protocol(self):
        self.assertIs(driver.run_console,driver.transport.run_console)
        self.assertIs(driver.QUERY_PLAN,driver.transport.QUERY_PLAN)
        # Execute the unchanged REMOTE only with old harness fake socket/time.
        original = old_tests.RemoteOwnershipTests()
        for method in ('test_existing_shell_zero_query_zero_exit',
                       'test_owned_normal_console_logged_out_and_exact_integer_preserved',
                       'test_known_sql_error_normal_logout_then_failure',
                       'test_query_timeout_closes_without_blind_exit_or_retry',
                       'test_overflow_closes_transport_without_blind_logout_or_retry'):
            with self.subTest(method=method):
                getattr(original, method)()

    def test_raw_http_world_required_and_fixed_url_bounds(self):
        good = dict(copy.deepcopy(EXPECTED), world=None)
        for state in (good, EXPECTED, dict(good,world={}), dict(good,retry=1)):
            response = unittest.mock.MagicMock()
            response.__enter__.return_value = response
            response.status = 200
            response.geturl.return_value = driver.prior.STATE_URL
            response.read.return_value = json.dumps(state).encode()
            opener = unittest.mock.Mock()
            opener.open.return_value = response
            with patch.object(driver.urllib.request,'build_opener',return_value=opener):
                if state is good:
                    self.assertEqual(driver.offline_state(),EXPECTED)
                    request = opener.open.call_args.args[0]
                    self.assertEqual(request.full_url,driver.prior.STATE_URL)
                    self.assertEqual(request.get_method(),'GET')
                    self.assertEqual(opener.open.call_args.kwargs,{'timeout':5})
                    response.read.assert_called_once_with(driver.transport.MAX_REPORT_BYTES+1)
                elif state.get('retry') == 1:
                    with self.assertRaises(Exception): driver.strict_offline(driver.offline_state(),EXPECTED)
                else:
                    with self.assertRaises(Exception): driver.offline_state()
        response.geturl.return_value = 'http://unrelated/'
        with patch.object(driver.urllib.request,'build_opener',return_value=opener), self.assertRaises(Exception):
            driver.offline_state()

    def test_main_success_failure_redaction_and_output_no_overwrite(self):
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None): return NOW
        (driver.ROOT/'var/t300').mkdir(parents=True,exist_ok=True)
        for failure in (False,True):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory(dir=driver.ROOT/'var/t300') as folder:
                sources = self.validation_patches()
                output = Path(folder)/'mock-result.json'
                replies = self.replies[:3]+[driver.transport.transport_failure('ssh_timeout')] if failure else self.replies
                argv = ['--exclusive-root-lease','--loaded-source-attested','--read-only',
                    '--source-commit',COMMIT,'--source-digest',driver.prior.source_digest(sources),
                    '--loaded-gateway-commit',driver.MOVE_COMMIT,'--setup-doc',str(Path(folder)/'not-read'),
                    '--expected-offline-epoch','18','--expected-close-epoch','17','--output',str(output)]
                with patch.object(driver,'source_fingerprints',return_value=sources), \
                     patch.object(driver,'offline_state',return_value=copy.deepcopy(EXPECTED)) as state, \
                     patch.object(driver,'load_credentials',return_value=dict(CREDS)) as credentials, \
                     patch.object(driver,'run_console',side_effect=replies) as console, \
                     patch.object(driver,'datetime',Clock), \
                     patch.object(driver,'total_deadline',return_value=nullcontext()), \
                     patch('sys.stdout',new_callable=io.StringIO) as stdout:
                    self.assertEqual(driver.main(argv),int(failure))
                    raw=output.read_text(); result=json.loads(raw)
                    self.assertNotIn('SECRET_SENTINEL',raw+stdout.getvalue())
                    self.assertEqual(result['persistence'],'partial_field_observation')
                    self.assertEqual(result['queries_dispatched'],4 if failure else 9)
                    self.assertEqual(state.call_count,9 if failure else 20)
                    self.assertEqual(credentials.return_value,{})
                    if failure:
                        self.assertTrue(result['root_action_required'])
                        self.assertNotIn('comparison',result)
                        self.assertEqual(result['console_diagnostic']['code'],'ssh_timeout')
                    else:
                        self.assertTrue(result['selected_fields_match'])
                    console.reset_mock();credentials.reset_mock()
                    self.assertEqual(driver.main(argv),1)
                    self.assertEqual(output.read_text(),raw)
                    console.assert_not_called();credentials.assert_not_called()

    def test_source_freeze_main_refusal_precedes_credentials_and_http(self):
        sources = self.validation_patches()
        with tempfile.TemporaryDirectory(dir=driver.ROOT/'var/t300') as folder:
            argv=['--exclusive-root-lease','--loaded-source-attested','--read-only',
                  '--source-commit',COMMIT,'--source-digest','0'*64,
                  '--loaded-gateway-commit',driver.MOVE_COMMIT,'--setup-doc',str(Path(folder)/'not-read'),
                  '--expected-offline-epoch','18','--expected-close-epoch','17',
                  '--output',str(Path(folder)/'never.json')]
            with patch.object(driver,'source_fingerprints',return_value=sources), \
                 patch.object(driver,'offline_state') as state, \
                 patch.object(driver,'load_credentials') as credentials, \
                 patch.object(driver,'run_console') as console, \
                 patch('sys.stdout',new_callable=io.StringIO):
                self.assertEqual(driver.main(argv),1)
                state.assert_not_called();credentials.assert_not_called();console.assert_not_called()
                self.assertFalse((Path(folder)/'never.json').exists())

    def test_import_and_real_digest_are_inert(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('t300_inert_probe',Path(driver.__file__))
        module=importlib.util.module_from_spec(spec)
        with patch.object(Path,'open',side_effect=AssertionError('import read')), \
             patch.object(driver.prior,'load_credentials',side_effect=AssertionError('secret')):
            spec.loader.exec_module(module)
        with patch.object(driver,'load_credentials',side_effect=AssertionError('secret')), \
             patch.object(driver,'offline_state',side_effect=AssertionError('HTTP')), \
             patch('sys.stdout',new_callable=io.StringIO) as stdout:
            self.assertEqual(driver.main(['--print-source-digest']),0)
            self.assertRegex(stdout.getvalue().strip(),'^[0-9a-f]{64}$')
        sources=driver.source_fingerprints()
        self.assertTrue(set(driver.OWN_SOURCES)|set(driver.PINS) <= sources.keys())
        self.assertIn('tools/check_created_character_save.py',sources)
        self.assertIn('tools/check_inventory_save.py',sources)
        self.assertIn('tools/starter_reward_save_model.py',sources)
        self.assertIn('tests/browser/test_pet_pocket_reentry_live.py',sources)

    def test_inert_help_digest_missing_flags_no_external_reads(self):
        with patch.object(driver,'load_credentials',side_effect=AssertionError('secret')), \
             patch.object(driver,'offline_state',side_effect=AssertionError('HTTP')), \
             patch.object(driver,'read_evidence',side_effect=AssertionError('evidence')), \
             patch('sys.stdout',new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as exc: driver.main(['--help'])
            self.assertEqual(exc.exception.code,0)
            with patch.object(driver,'source_fingerprints',return_value={'x':'a'*64}):
                self.assertEqual(driver.main(['--print-source-digest']),0)
            self.assertEqual(driver.main([]),1)
            self.assertEqual(driver.main(['--read-o']),1)
            self.assertEqual(driver.main(['--read-only','--read-only']),1)


if __name__ == '__main__':
    unittest.main()
