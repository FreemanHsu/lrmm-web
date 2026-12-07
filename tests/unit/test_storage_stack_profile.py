"""T494 fixed configuration plan; entirely synthetic/offline checks."""
import _paths
import ast
import copy
import importlib
import io
import json
from pathlib import Path
import re
import shlex
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_storage_stack_profile as d

CREDS = {k: 'synthetic_' + k for k in ('system_user', 'system_password', 'db_user', 'db_password')}


def data():
    return dict(tables=[[4941, 1]], schema=[
        [i, ordinal, d.TYPES.index('varchar')+1, 0, 1] for i, ordinal in enumerate(d.ORDINALS, 1)],
        item=[[8115, 4, 999, 0, 0, 262, 0, 0]])


def diagnostic(logged_out=False):
    return dict(stage='logout', code='console_timeout', console_logged_in=True,
        console_logged_out=logged_out, console_echo_disabled=True, console_echo_restored=True,
        received_bytes=1000, last_prompt='login' if logged_out else 'other', query_done=True,
        query_command_sent=True, query_exit_code=0, sql_error_code=None)


class ModelTests(unittest.TestCase):
    def test_fixed_three_selects_exact_scope(self):
        self.assertEqual(len(d.QUERY_PLAN), 3)
        self.assertEqual([name for name, _ in d.QUERY_PLAN], ['tables', 'schema', 'item'])
        for sql in d.QUERIES:
            self.assertTrue(sql.startswith('SELECT ') and sql.endswith(';'))
            self.assertEqual(sql.count(';'), 1)
            self.assertEqual(sql.count('SELECT '), 1)
            self.assertNotRegex(sql, r'\b(INSERT|UPDATE|DELETE|REPLACE|INTO|SLEEP|BENCHMARK|UNION|JOIN|CAST|COALESCE)\b')
            self.assertNotRegex(sql, r'gamedata|u_hero|u_item|u_store|\*')
        self.assertEqual(d.ITEM_QUERY, 'SELECT idx,type,maxCnt,duration,duration_type,restrict_type,'
            'make_synergy_type,make_synergy_level FROM S_Data.s_item WHERE idx=8115 LIMIT 2;')
        self.assertTrue(d.TABLE_QUERY.endswith('LIMIT 2;'))
        self.assertTrue(d.METADATA_QUERY.endswith('LIMIT 9;'))
        self.assertIn("BINARY TABLE_SCHEMA='S_Data'", d.TABLE_QUERY)
        self.assertIn("BINARY TABLE_NAME='s_item'", d.TABLE_QUERY)

    def test_original_static_8115_row_and_loader_columns(self):
        text = (d.ROOT/'docs/tasks/T372-npc-sale-semantics.md').read_text()
        archive = json.loads(text.split('<!-- T372-ARCHIVE -->', 1)[1].split('```json\n', 1)[1].split('```', 1)[0])
        original = next(row for row in archive['static_rows'] if row.get('item') == 8115)
        raw = bytes.fromhex(original['hex'])
        self.assertEqual(d.sha(raw), '5c8f9b42081dc28ccfc0df6b7666d146ce07b1248c056295e2ff880c2d51b556')
        values, offset = [], 0
        while offset < len(raw):
            size = raw[offset]; offset += 1
            values.append(raw[offset:offset+size]); offset += size
        self.assertEqual(len(values), 50)
        fields = archive['fields']
        self.assertEqual(tuple(fields.index(field)+1 for field in d.FIELDS), d.ORDINALS)
        self.assertEqual({field: int(values[fields.index(field)]) for field in d.FIELDS}, d.STATIC_ROW)

    def test_known_metadata_types_and_nullable_declaration(self):
        good = data()['schema']
        self.assertEqual(d.validate_metadata(good), d.validate_metadata(good[::-1]))
        for kind in range(1, len(d.TYPES)+1):
            for nullable in (0, 1):
                candidate = copy.deepcopy(good)
                for row in candidate: row[2:5] = [kind, int(kind <= 5), nullable]
                self.assertEqual(len(d.validate_metadata(candidate)), 8)

    def test_metadata_rejects_null_unknown_types_duplicates_and_column_drift(self):
        good = data()['schema']
        for bad in ([], good[:-1], good+[good[0]], [good[0]]+good[:-1]):
            with self.assertRaises(ValueError): d.validate_metadata(bad)
        for i in range(8):
            for column, value in ((0, 0), (0, 9), (1, d.ORDINALS[i]+1), (2, 0), (2, 12), (3, 2), (4, 2)):
                bad = copy.deepcopy(good); bad[i][column] = value
                with self.assertRaises(ValueError): d.validate_metadata(bad)
            for column in range(5):
                for value in (None, True, '1', 1.0):
                    bad = copy.deepcopy(good); bad[i][column] = value
                    with self.assertRaises(ValueError): d.validate_metadata(bad)
        for bad in ([], [[4941, 0]], [[4941, 1], [4941, 1]], [[None, 1]], [[4941, True]], [[4942, 1]]):
            with self.assertRaises(ValueError): d.validate_tables(bad)

    def test_ordinary_qualification_retains_actual_row_and_no_live_claims(self):
        result = d.parse_item(data()['item'])
        self.assertTrue(result['configuration_eligible'])
        self.assertEqual(result['item']['type'], 4)
        self.assertEqual(result['item']['restrict_type'], 262)
        self.assertTrue(all(result['qualification_checks'].values()))
        for key in ('production_enabled', 'runtime_loaded_verified', 'live_transfer_verified', 'persistence_verified'):
            self.assertFalse(result[key])
        # Other restrict bits are not storage bit3; a valid changed row stays visible.
        value = data()['item']; value[0][5] = 0
        result = d.parse_item(value)
        self.assertTrue(result['configuration_eligible'])
        self.assertFalse(result['matches_original_static_row'])
        self.assertEqual(result['observed_row'][5], 0)
        for index, number in ((1, 2), (1, 60), (2, 998), (3, 1), (4, 2), (5, 270), (6, 1), (7, 1)):
            value = data()['item']; value[0][index] = number
            result = d.parse_item(value)
            self.assertFalse(result['configuration_eligible'])
            self.assertEqual(result['observed_row'], value[0])
        result['item']['idx'] = 1
        self.assertEqual(d.STATIC_ROW['idx'], 8115)

    def test_every_field_strict_width_type_and_uniqueness(self):
        for i, bits in enumerate(d.BITS):
            for value in (None, True, '0', 0.0, -1, 2**bits):
                bad = data()['item']; bad[0][i] = value
                with self.subTest(i=i, value=value), self.assertRaises(ValueError): d.parse_item(bad)
        for bad in ([], data()['item']*2, [[8116, 4, 999, 0, 0, 262, 0, 0]],
                    [data()['item'][0][:-1]], [data()['item'][0]+[0]], tuple(data()['item'])):
            with self.assertRaises(ValueError): d.parse_item(bad)


class DriverTests(unittest.TestCase):
    def invoke(self, *, values=None, final_error=False, drift_at=None, head='a'*40, frame='complete'):
        result = dict(console_logged_out=True, queries_dispatched=0, inspection_complete=False,
                      observations_provisional_until_normal_logout=True, configuration_eligible=False)
        args = SimpleNamespace(source_commit='a'*40, setup_doc='unused')
        source = {'synthetic': 'b'*64}; values = copy.deepcopy(data() if values is None else values)
        messages = []
        for index, (step, _) in enumerate(d.QUERY_PLAN):
            messages.extend([dict(kind='ready', index=index),
                dict(kind='rows', index=index, frame=frame, rows=values[step])])
        messages.append(dict(kind='final', read_only=True, console_logged_out=not final_error,
            completed=3, stopped=False, diagnostic=diagnostic() if final_error else None))
        sent, checkpoints, credentials = [], [], dict(CREDS)
        class Stream:
            stopped = False
            def __init__(self, value): self.credentials = value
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
        calls = 0
        def sources():
            nonlocal calls
            calls += 1
            return {} if drift_at == calls else source
        with patch.object(d, 'source_fingerprints', side_effect=sources), \
             patch.object(d, 'verify_source_commit'), \
             patch.object(d.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout=(head+'\n').encode())), \
             patch.object(d.prior, 'load_credentials', return_value=credentials) as creds, \
             patch.object(d.shared, 'offline_state') as gateway, \
             patch.object(d, 'console_stream', side_effect=Stream) as stream:
            error = None
            try: d.inspect_profile(result, args, source, lambda: checkpoints.append(copy.deepcopy(result)))
            except Exception as exc: error = exc
            gateway.assert_not_called()
        self.assertEqual(credentials, {} if creds.called else CREDS)
        return result, sent, creds.call_count, stream.call_count, checkpoints, error

    def test_single_session_three_steps_checkpoint_before_checks_and_logout(self):
        result, sent, creds, sessions, saved, error = self.invoke()
        self.assertIsNone(error)
        self.assertEqual((creds, sessions), (1, 1))
        self.assertEqual(sent, [f'CONTINUE {i}\n' for i in range(3) for _ in range(2)])
        self.assertEqual(list(result['step_observations']), ['tables', 'schema', 'item'])
        self.assertTrue(result['configuration_eligible'])
        self.assertTrue(result['inspection_complete'])
        self.assertFalse(result['observations_provisional_until_normal_logout'])
        for i, (step, _) in enumerate(d.QUERY_PLAN):
            self.assertTrue(any(r.get('queries_dispatched') == i+1 and step not in r.get('step_observations', {}) for r in saved))
        self.assertTrue(any('configuration' in r and not r['console_logged_out'] and
                            r['observations_provisional_until_normal_logout'] for r in saved))

    def test_unknown_logout_keeps_provisional_rows_without_retry(self):
        result, sent, _, sessions, saved, error = self.invoke(final_error=True)
        self.assertIsInstance(error, ValueError)
        self.assertEqual((sessions, len(sent), len(result['step_observations'])), (1, 6, 3))
        self.assertTrue(result['observations_provisional_until_normal_logout'])
        self.assertFalse(result['configuration_eligible'])
        self.assertFalse(result['inspection_complete'])
        self.assertTrue(result['root_action_required'])
        self.assertTrue(any('item' in r.get('step_observations', {}) for r in saved))

    def test_schema_failure_stops_before_item_and_saves_null(self):
        for step, row, col, value in (('tables', 0, 1, 0), ('schema', 0, 2, 0), ('schema', 0, 2, None)):
            bad = data(); bad[step][row][col] = value
            result, sent, _, sessions, saved, error = self.invoke(values=bad)
            self.assertIsInstance(error, ValueError)
            self.assertEqual(sessions, 1)
            self.assertNotIn('item', result['step_observations'])
            self.assertEqual(sent[-1], 'STOP\n')
            self.assertTrue(any(step in r.get('step_observations', {}) for r in saved))
            self.assertEqual(result['step_observations'][step]['rows'], bad[step])

    def test_source_and_head_drift_and_frame_failure_are_bounded(self):
        for kwargs in (dict(drift_at=1), dict(head='b'*40)):
            _, sent, creds, sessions, _, error = self.invoke(**kwargs)
            self.assertIsInstance(error, ValueError)
            self.assertEqual((sent, creds, sessions), ([], 0, 0))
        for kwargs in (dict(drift_at=3), dict(frame='missing_begin')):
            result, sent, _, _, _, error = self.invoke(**kwargs)
            self.assertIsInstance(error, ValueError)
            self.assertEqual(sent, ['CONTINUE 0\n', 'STOP\n'])
            self.assertIn('tables', result['step_observations'])
        result, _, _, _, _, error = self.invoke(drift_at=8)
        self.assertIsInstance(error, ValueError)
        self.assertTrue(result['console_logged_out'])
        self.assertTrue(result['observations_provisional_until_normal_logout'])

    def test_observations_never_preserve_raw_console_or_unbounded_values(self):
        good = data()['item']; good[0][2] = None
        self.assertEqual(d.observation('item', 'complete', good)['rows'], good)
        for bad in ([[8115, 4, 'private', 0, 0, 262, 0, 0]], data()['item']*3,
                    [[8115, 4, 2**64, 0, 0, 262, 0, 0]]):
            self.assertIsNone(d.observation('item', 'complete', bad)['rows'])

    def test_import_help_digest_and_refusal_have_no_network_or_credentials(self):
        with patch.object(d.shared, 'offline_state') as gateway, patch.object(d, 'console_stream') as stream, \
             patch.object(d.prior, 'load_credentials') as creds, patch('socket.socket') as network, \
             patch('sys.stdout', new_callable=io.StringIO):
            with patch.object(Path, 'read_bytes') as read:
                importlib.reload(d)
                read.assert_not_called()
            with self.assertRaises(SystemExit) as e: d.main(['--help'])
            self.assertEqual(e.exception.code, 0)
            self.assertEqual(d.main(['--print-source-digest']), 0)
            for args in ([], ['--read-only'], ['--read-only', '--read-only'], ['--query', 'SELECT 1;'],
                         ['--item-id', '8115'], ['--print-source-digest', '--preflight-only']):
                self.assertEqual(d.main(args), 1)
            gateway.assert_not_called(); stream.assert_not_called(); creds.assert_not_called(); network.assert_not_called()

    def test_preflight_no_network_credential_read_or_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            args = ['--read-only', '--exclusive-root-lease', '--execute-fixed-query', '--preflight-only',
                    '--source-commit', 'a'*40, '--source-digest', d.prior.source_digest(d.source_fingerprints()),
                    '--setup-doc', str(root/'nonexistent-credentials'), '--output', str(root/'report.json')]
            with patch.object(d.prior, 'validate_output', return_value=root/'report.json'), \
                 patch.object(d, 'verify_source_commit') as source_check, \
                 patch.object(d.shared, 'offline_state') as gateway, patch.object(d, 'console_stream') as stream, \
                 patch.object(d.prior, 'load_credentials') as creds, patch('sys.stdout', new_callable=io.StringIO):
                self.assertEqual(d.main(args), 0)
                source_check.assert_called_once()
                gateway.assert_not_called(); stream.assert_not_called(); creds.assert_not_called()
                self.assertFalse((root/'report.json').exists())

    def test_git_freeze_checks_head_tracking_inventory_and_committed_bytes(self):
        source = {'x': d.sha(b'actual')}
        with patch.object(d, 'SOURCE_NAMES', ('x',)):
            for outputs in ((b'b'*40+b'\n',), (b'a'*40+b'\n', b'other\0'),
                            (b'a'*40+b'\n', b'x\0', b'other')):
                with patch.object(d.subprocess, 'run', side_effect=[
                    SimpleNamespace(returncode=0, stdout=value) for value in outputs]):
                    with self.assertRaises(ValueError): d.verify_source_commit('a'*40, source)
            with patch.object(d.subprocess, 'run', side_effect=[
                SimpleNamespace(returncode=0, stdout=value) for value in (b'a'*40+b'\n', b'x\0', b'actual')]):
                d.verify_source_commit('a'*40, source)

    def test_explicit_transport_parameters_leave_original_plan_untouched(self):
        original = (d.shared.REMOTE, d.shared.QUERY_PLAN, d.shared.QUERIES)
        with patch.object(d.shared, 'ConsoleStream') as stream:
            d.console_stream(dict(CREDS))
            stream.assert_called_once_with(CREDS, remote=d.REMOTE)
        self.assertEqual((d.shared.REMOTE, d.shared.QUERY_PLAN, d.shared.QUERIES), original)
        self.assertEqual(len(d.shared.QUERY_PLAN), 11)
        tree = ast.parse(d.REMOTE)
        plan = next(n for n in tree.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'PLAN' for t in n.targets))
        self.assertEqual(ast.literal_eval(plan.value), d.QUERY_PLAN)
        self.assertTrue(d.REMOTE.startswith(d.shared.REMOTE_PREFIX))
        self.assertNotIn("p['query']", d.REMOTE)


class RemotePlanTests(unittest.TestCase):
    def test_actual_generated_runner_three_exact_queries_one_fresh_login_logout(self):
        values = data()
        class Console:
            prompt = b'[root@test ~]# '
            pending = b''
            query = ''
            closed = False
            def __init__(self): self.sent = []; self.queries = []
            def settimeout(self, value): pass
            def connect(self, value): self.endpoint = value
            def sendall(self, raw):
                text = raw.decode().rstrip('\n'); self.sent.append(text)
                if len(self.sent) == 1: self.pending = b'login: '
                elif len(self.sent) == 2: self.pending = b'Password: '
                elif len(self.sent) == 3: self.pending = self.prompt
                elif text.startswith(('LRMM_Q=', 'LRMM_U=')):
                    assignment = shlex.split(text)[0]
                    if assignment.startswith('LRMM_Q='):
                        fragment = assignment.split('=', 1)[1]
                        self.query = self.query+fragment[len('$LRMM_Q'):] if fragment.startswith('$LRMM_Q') else fragment
                    self.pending = re.search(r'LRMM_SETUP:[0-9]+', text)[0].encode()+b'\r\n'+self.prompt
                elif text.startswith('LRMM_TTY='): self.pending = b'LRMM_TTY_SAVED\r\n'+self.prompt
                elif text.startswith('stty -echo'): self.pending = b'LRMM_CREDENTIAL_READY\r\n'
                elif text == CREDS['db_password']: self.pending = b'LRMM_CREDENTIAL_SET\r\n'+self.prompt
                elif text.startswith("printf '\\nLRMM_ROWS_BEGIN"):
                    step = d.QUERY_PLAN[len(self.queries)][0]; self.queries.append(self.query)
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
        commands = ''.join(f'CONTINUE {i}\n'*2 for i in range(3))
        with patch.object(socket, 'socket', return_value=console), patch('sys.stdin', io.StringIO(commands)), \
             patch('sys.stdout', output):
            exec(compile(d.REMOTE.replace('PAYLOAD', repr(CREDS), 1), '<synthetic T494 console>', 'exec'), {})
        messages = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual(console.queries, list(d.QUERIES))
        self.assertEqual([v['kind'] for v in messages], ['ready', 'rows']*3+['final'])
        self.assertTrue(messages[-1]['console_logged_out'])
        self.assertEqual(messages[-1]['completed'], 3)
        self.assertEqual(messages[-2]['rows'], values['item'])
        self.assertEqual(console.sent.count('exit'), 1)
        self.assertTrue(console.closed)
        for credential in CREDS.values():
            self.assertNotIn(credential, output.getvalue())
            if credential != CREDS['db_user']: self.assertEqual(console.sent.count(credential), 1)
        for line in console.sent[3:]:
            if line != CREDS['db_password']: self.assertLessEqual(len((line+'\n').encode()), 192)


if __name__ == '__main__': unittest.main()
