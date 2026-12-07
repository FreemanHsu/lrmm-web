"""T488 offline-only narrowed plan, gates, pins and T475 compatibility."""
import _paths
import ast
import copy
import io
import json
from pathlib import Path
import re
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_storage_expansion_save as d
import storage_expansion_save_model as m
import check_storage_save as old

U64 = 2**64 - 1
CREDS = {k: 'synthetic_' + k for k in ('system_user', 'system_password', 'db_user', 'db_password')}


def data():
    metadata = []
    for table, columns in m.COLUMNS.items():
        for i, column in enumerate(columns, 1):
            dtype = 'bigint' if column == 'serial' else 'varchar' if column == 'name' else 'int'
            metadata.append([m.TABLE_TAGS[table]*100+i, i, m.TYPES.index(dtype)+1,
                             int(dtype != 'varchar'), 1])
    identity = [[4880, 1, 1, 0, 1, U64, 0, 0]]
    counts = [[4881, 1], [4882, 0]]
    return dict(tables=[[i, 1] for i in m.TABLE_TAGS.values()], schema=metadata,
        identity_before=copy.deepcopy(identity), identity_after=copy.deepcopy(identity),
        counts_before=copy.deepcopy(counts), counts_after=copy.deepcopy(counts),
        store=[[4200000000, 4]], hero=[[U64, 0, 0, 4171724835]])


def offline():
    expected = d.transport.expected_offline(116, 115)
    return dict(expected, world=None, transport=dict(expected['transport'],
                zone_connections=0, handoffs=[], manager_login_result=None, zone_port=None))


def diagnostic(logged_out=False):
    return dict(stage='logout', code='console_timeout', console_logged_in=True,
        console_logged_out=logged_out, console_echo_disabled=True, console_echo_restored=True,
        received_bytes=1000, last_prompt='login' if logged_out else 'other', query_done=True,
        query_command_sent=True, query_exit_code=0, sql_error_code=None)


class ModelTests(unittest.TestCase):
    def test_narrow_fixed_shared_owner_plan(self):
        self.assertEqual(len(m.QUERY_PLAN), 8)
        self.assertEqual(sum(map(len, m.COLUMNS.values())), 10)
        self.assertEqual(m.COLUMNS['u_store_item'], ('id_idx',))
        for sql in m.QUERIES:
            self.assertTrue(sql.startswith('SELECT ') and sql.endswith(';'))
            self.assertEqual(sql.count(';'), 1)
            self.assertNotRegex(sql, r'\b(INSERT|UPDATE|DELETE|REPLACE|INTO|SLEEP|BENCHMARK|u_item|u_store_hench)\b')
        self.assertIn("BINARY name=BINARY 'arlen1707' AND hero_order=0 AND hero_type=0", m.IDENTITY_QUERY)
        self.assertIn('id_idx=(SELECT id_idx FROM gamedata.u_hero', m.STORE_QUERY)
        self.assertNotIn('MIN(id_idx)', m.IDENTITY_QUERY)
        self.assertTrue(m.TABLE_QUERY.endswith('LIMIT 4;'))
        self.assertTrue(m.METADATA_QUERY.endswith('LIMIT 11;'))
        self.assertTrue(m.STORE_QUERY.endswith('LIMIT 2;'))
        self.assertTrue(m.HERO_QUERY.endswith('LIMIT 2;'))

    def test_metadata_exact_numeric_schema_and_u64_serial(self):
        good = data()['schema']
        self.assertEqual(m.validate_metadata(good), m.validate_metadata(good[::-1]))
        for bad in (good[:-1], good+[good[0]], [good[0]]+good[:-1]):
            with self.assertRaises(ValueError): m.validate_metadata(bad)
        for row in range(len(good)):
            for column, value in ((0, 999), (1, 0), (2, 0), (3, 2), (4, None)):
                bad = copy.deepcopy(good); bad[row][column] = value
                with self.assertRaises(ValueError): m.validate_metadata(bad)
        for kind, unsigned in ((4, 1), (5, 0)):
            bad = copy.deepcopy(good)
            next(row for row in bad if row[0] == 304)[2:4] = [kind, unsigned]
            with self.assertRaises(ValueError): m.validate_metadata(bad)
        for bad in (data()['tables'][:-1], data()['tables']+[[4, 1]], [[1, 1], [2, 0], [3, 1]]):
            with self.assertRaises(ValueError): m.validate_tables(bad)

    def test_match_preserves_u64_without_account_or_unselected_assets(self):
        result = m.compare(data())
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(result['character']['serial'], str(U64))
        self.assertEqual(result['store'], dict(stored_gold=4200000000, store_state=4))
        self.assertFalse(result['pet_storage_sql_verified'])
        self.assertFalse(result['item_details_sql_verified'])
        self.assertNotIn('id_idx', json.dumps(result))
        self.assertNotIn('selected_inventory', result)

    def test_every_numeric_field_rejects_null_bool_string_and_overflow(self):
        for field in ('store', 'hero', 'identity_before', 'identity_after', 'counts_before', 'counts_after'):
            for row_index, row in enumerate(data()[field]):
                for index in range(len(row)):
                    for value in (None, True, '1', 2**64):
                        bad = data(); bad[field][row_index][index] = value
                        with self.subTest(field=field, row=row_index, index=index, value=value), self.assertRaises(ValueError):
                            m.compare(bad)

    def test_uniqueness_overflow_count_and_identity_change_fail(self):
        for field in ('store', 'hero', 'identity_before', 'counts_before'):
            bad = data(); bad[field] *= 2
            with self.assertRaises(ValueError): m.compare(bad)
        for field, row, index, value in (('identity_before', 0, 1, 2), ('identity_after', 0, 5, U64-1),
                                       ('counts_after', 1, 1, 1), ('counts_before', 1, 1, 61),
                                       ('hero', 0, 1, 2), ('hero', 0, 0, U64-1)):
            bad = data(); bad[field][row][index] = value
            with self.assertRaises(ValueError): m.compare(bad)

    def test_economic_and_nonempty_differences_are_mismatch(self):
        for field, index, value in (('store', 0, 4199999999), ('store', 1, 3), ('hero', 3, 4172224835)):
            bad = data(); bad[field][0][index] = value
            self.assertEqual(m.compare(bad)['state'], 'mismatch')
        bad = data(); bad['counts_before'][1][1] = bad['counts_after'][1][1] = 1
        result = m.compare(bad)
        self.assertEqual(result['state'], 'mismatch')
        self.assertFalse(result['empty_item_warehouse_observed'])
        self.assertNotIn('items', result)

    def test_exact_t48302_and_root_proof_pins(self):
        baseline = d.read_baseline()
        self.assertEqual(baseline['gold'], m.GOLD)
        self.assertEqual(baseline['expansion_request_id'], m.REQUEST_ID)
        report = json.loads((d.ROOT/d.REPORT).read_text())
        proof = json.loads((d.ROOT/d.ROOT_PROOF).read_text())
        self.assertEqual(d.sha((d.ROOT/d.REPORT).read_bytes()), d.REPORT_SHA)
        self.assertEqual(d.sha((d.ROOT/d.ROOT_PROOF).read_bytes()), d.ROOT_PROOF_SHA)
        for key, value in (('status', 'failed'), ('actual_game_server', False), ('ended_offline', False)):
            bad = copy.deepcopy(report); bad[key] = value
            with self.assertRaises(ValueError): m.baseline(bad, proof)
        for key, value in (('status', 'unverified'), ('price', 1), ('request_id', 'other')):
            bad = copy.deepcopy(proof); bad[key] = value
            with self.assertRaises(ValueError): m.baseline(report, bad)
        with patch.object(d, 'ROOT_PROOF_SHA', '0'*64):
            with self.assertRaises(ValueError): d.read_baseline()


class DriverTests(unittest.TestCase):
    def invoke(self, *, values=None, final_error=False, state=None, drift=False):
        result = dict(console_logged_out=True, queries_dispatched=0, inspection_complete=False)
        args = SimpleNamespace(source_commit='a'*40, setup_doc='unused')
        source = {'synthetic': 'b'*64}; values = copy.deepcopy(data() if values is None else values)
        messages = []
        for index, (step, _) in enumerate(m.QUERY_PLAN):
            messages.extend([dict(kind='ready', index=index),
                dict(kind='rows', index=index, frame='complete', rows=values[step])])
        messages.append(dict(kind='final', read_only=True, console_logged_out=not final_error,
            completed=8, stopped=False, diagnostic=diagnostic() if final_error else None))
        sent, checkpoints = [], []
        class Stream:
            stopped = False
            def __init__(self, credentials): self.credentials = credentials
            def send(self, value):
                sent.append(value)
                if value == 'STOP\n': self.stopped = True
            def receive(self):
                if self.stopped:
                    return dict(kind='final', read_only=True, console_logged_out=True,
                        completed=len(result.get('step_observations', {})), stopped=True, diagnostic=diagnostic(True))
                return messages.pop(0)
            def finish(self): pass
            def close(self): pass
        with patch.object(d, 'source_fingerprints', return_value={} if drift else source), \
             patch.object(d, 'verify_source_commit'), \
             patch.object(d.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout=('a'*40+'\n').encode())), \
             patch.object(d.prior, 'load_credentials', return_value=dict(CREDS)) as creds, \
             patch.object(d, 'offline_state', side_effect=state or (lambda: offline())), \
             patch.object(d, 'console_stream', side_effect=Stream) as stream:
            error = None
            try: d.inspect_save(result, args, source, d.transport.expected_offline(116, 115),
                                lambda: checkpoints.append(copy.deepcopy(result)))
            except Exception as exc: error = exc
        return result, sent, creds.call_count, stream.call_count, checkpoints, error

    def test_single_session_eight_steps_persist_before_validation_and_logout(self):
        result, sent, creds, sessions, saved, error = self.invoke()
        self.assertIsNone(error)
        self.assertEqual((creds, sessions), (1, 1))
        self.assertEqual(sent, [f'CONTINUE {i}\n' for i in range(8) for _ in range(2)])
        self.assertEqual(len(result['offline_samples']), 18)
        self.assertEqual(list(result['step_observations']), [step for step, _ in m.QUERY_PLAN])
        self.assertTrue(result['selected_fields_match'])
        self.assertFalse(result['comparison_provisional_until_normal_logout'])
        self.assertTrue(any('comparison' in r and not r['console_logged_out'] for r in saved))

    def test_logout_unknown_retains_provisional_rows_without_retry(self):
        result, sent, _, sessions, saved, error = self.invoke(final_error=True)
        self.assertIsInstance(error, ValueError)
        self.assertEqual((sessions, len(sent), len(result['step_observations'])), (1, 16, 8))
        self.assertTrue(result['comparison_provisional_until_normal_logout'])
        self.assertFalse(result['inspection_complete'])
        self.assertTrue(result['root_action_required'])
        self.assertTrue(any('identity_after' in r.get('step_observations', {}) for r in saved))

    def test_schema_identity_and_count_gates_stop_before_assets(self):
        for step, row, column in (('schema', 0, 2), ('identity_before', 0, 1), ('counts_before', 1, 1)):
            bad = data(); bad[step][row][column] = 999
            result, sent, _, sessions, saved, error = self.invoke(values=bad)
            self.assertIsInstance(error, ValueError)
            self.assertEqual(sessions, 1)
            self.assertEqual(list(result['step_observations'])[-1], step)
            self.assertNotIn('store', result['step_observations'])
            self.assertEqual(sent[-1], 'STOP\n')
            self.assertTrue(any(step in r.get('step_observations', {}) for r in saved))

    def test_source_or_offline_failure_before_credentials_and_console(self):
        for options in (dict(drift=True), dict(state=lambda: dict(offline(), world={}))):
            _, sent, creds, sessions, _, error = self.invoke(**options)
            self.assertIsInstance(error, ValueError)
            self.assertEqual((sent, creds, sessions), ([], 0, 0))

    def test_postquery_offline_change_stops_and_keeps_observation(self):
        samples = iter([offline(), offline(), dict(offline(), epoch=117)])
        result, sent, _, _, _, error = self.invoke(state=lambda: next(samples))
        self.assertIsInstance(error, ValueError)
        self.assertEqual(sent, ['CONTINUE 0\n', 'STOP\n'])
        self.assertIn('tables', result['step_observations'])

    def test_observation_keeps_null_and_strings_serial_but_no_raw_text(self):
        result = d.observation('hero', 'complete', [[U64, 0, 0, None]])
        self.assertEqual(result['rows'], [[str(U64), 0, 0, None]])
        for bad in ([[U64, 0, 0, 'private']], [[U64, 0, 0, 1]]*3):
            self.assertIsNone(d.observation('hero', 'complete', bad)['rows'])

    def test_offline_help_digest_and_refusal_do_not_load_credentials(self):
        with patch.object(d, 'offline_state') as state, patch.object(d, 'console_stream') as stream, \
             patch.object(d.prior, 'load_credentials') as creds, patch('sys.stdout', new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as e: d.main(['--help'])
            self.assertEqual(e.exception.code, 0)
            self.assertEqual(d.main(['--print-source-digest']), 0)
            for args in ([], ['--read-only'], ['--read-only', '--read-only'], ['--query', 'SELECT 1;']):
                self.assertEqual(d.main(args), 1)
            state.assert_not_called(); stream.assert_not_called(); creds.assert_not_called()

    def test_preflight_no_network_credentials_or_output_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            args = ['--read-only', '--exclusive-root-lease', '--baseline-unchanged-attested', '--preflight-only',
                    '--source-commit', 'a'*40, '--source-digest', d.prior.source_digest(d.source_fingerprints()),
                    '--expected-offline-epoch', '116', '--expected-close-epoch', '115',
                    '--setup-doc', str(root/'no-credentials'), '--output', str(root/'report.json')]
            with patch.object(d.prior, 'validate_output', return_value=root/'report.json'), \
                 patch.object(d, 'verify_source_commit') as source_check, \
                 patch.object(d, 'offline_state') as state, patch.object(d, 'console_stream') as stream, \
                 patch.object(d.prior, 'load_credentials') as creds, patch('sys.stdout', new_callable=io.StringIO):
                self.assertEqual(d.main(args), 0)
                source_check.assert_called_once()
                state.assert_not_called(); stream.assert_not_called(); creds.assert_not_called()
                self.assertFalse((root/'report.json').exists())

    def test_git_source_freeze_requires_head_and_every_committed_byte(self):
        source = {'x': d.sha(b'actual')}
        with patch.object(d, 'SOURCE_NAMES', ('x',)):
            for outputs in ((b'b'*40+b'\n',), (b'a'*40+b'\n', b'x\0', b'other')):
                with patch.object(d.subprocess, 'run', side_effect=[
                    SimpleNamespace(returncode=0, stdout=value) for value in outputs]):
                    with self.assertRaises(ValueError): d.verify_source_commit('a'*40, source)

    def test_transport_parameters_do_not_mutate_t475_globals(self):
        original = (old.REMOTE, old.QUERY_PLAN, old.QUERIES)
        with patch.object(old, 'ConsoleStream') as stream:
            d.console_stream(dict(CREDS))
            stream.assert_called_once_with(CREDS, remote=d.REMOTE)
        self.assertEqual((old.REMOTE, old.QUERY_PLAN, old.QUERIES), original)
        self.assertEqual(len(old.QUERY_PLAN), 11)
        final = dict(kind='final', read_only=True, console_logged_out=True, completed=11,
                     stopped=False, diagnostic=None)
        self.assertTrue(old.checked_final(final, {})['console_logged_out'])
        with self.assertRaises(ValueError): old.checked_final(final, {}, query_plan=m.QUERY_PLAN)
        tree = ast.parse(d.REMOTE)
        plan = next(n for n in tree.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'PLAN' for t in n.targets))
        self.assertEqual(ast.literal_eval(plan.value), m.QUERY_PLAN)
        self.assertTrue(d.REMOTE.startswith(old.REMOTE_PREFIX))
        self.assertNotIn("p['query']", d.REMOTE)


class RemotePlanTests(unittest.TestCase):
    def test_actual_generated_eight_step_runner_one_fresh_login_logout(self):
        values = data()
        class Console:
            prompt = b'[root@test ~]# '
            pending = b''
            queries = 0
            closed = False
            def __init__(self): self.sent = []
            def settimeout(self, value): pass
            def connect(self, value): pass
            def sendall(self, raw):
                text = raw.decode().rstrip('\n'); self.sent.append(text)
                if len(self.sent) == 1: self.pending = b'login: '
                elif len(self.sent) == 2: self.pending = b'Password: '
                elif len(self.sent) == 3: self.pending = self.prompt
                elif text.startswith(('LRMM_Q=', 'LRMM_U=')):
                    self.pending = re.search(r'LRMM_SETUP:[0-9]+', text)[0].encode()+b'\r\n'+self.prompt
                elif text.startswith('LRMM_TTY='): self.pending = b'LRMM_TTY_SAVED\r\n'+self.prompt
                elif text.startswith('stty -echo'): self.pending = b'LRMM_CREDENTIAL_READY\r\n'
                elif text == CREDS['db_password']: self.pending = b'LRMM_CREDENTIAL_SET\r\n'+self.prompt
                elif text.startswith("printf '\\nLRMM_ROWS_BEGIN"):
                    step = m.QUERY_PLAN[self.queries][0]; self.queries += 1
                    body = '\n'.join('\t'.join(str(v) for v in row) for row in values[step])
                    self.pending = ('LRMM_ROWS_BEGIN\n'+body+'\nLRMM_QUERY_DONE:0\n').encode()+self.prompt
                elif text.startswith('unset MYSQL_PWD'): self.pending = b'LRMM_CLEARED\r\n'+self.prompt
                elif text == 'exit': self.pending = b'login: '
                else: raise AssertionError('Unexpected synthetic console input')
            def recv(self, size):
                if self.pending:
                    value = self.pending; self.pending = b''; return value
                raise socket.timeout()
            def close(self): self.closed = True
        console, output = Console(), io.StringIO()
        commands = ''.join(f'CONTINUE {i}\n'*2 for i in range(8))
        with patch.object(socket, 'socket', return_value=console), patch('sys.stdin', io.StringIO(commands)), \
             patch('sys.stdout', output):
            exec(compile(d.REMOTE.replace('PAYLOAD', repr(CREDS), 1), '<synthetic T488 console>', 'exec'), {})
        messages = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(console.queries, 8)
        self.assertEqual([v['kind'] for v in messages], ['ready', 'rows']*8+['final'])
        self.assertTrue(messages[-1]['console_logged_out'])
        self.assertEqual(messages[-1]['completed'], 8)
        self.assertEqual(messages[-2]['rows'], values['identity_after'])
        self.assertEqual(console.sent.count('exit'), 1)
        self.assertTrue(console.closed)
        for credential in CREDS.values():
            if credential != CREDS['db_user']: self.assertEqual(console.sent.count(credential), 1)
        for line in console.sent[3:]:
            if line != CREDS['db_password']: self.assertLessEqual(len((line+'\n').encode()), 192)


if __name__ == '__main__': unittest.main()
