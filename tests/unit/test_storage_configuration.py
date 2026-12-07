"""T461 synthetic-only fixed SQL, console and root opt-in boundary checks."""
import _paths
import copy
import importlib
import io
import json
import socket
from pathlib import Path
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import check_storage_configuration as d


CREDS = {key: 'synthetic_private_' + key for key in
         ('system_user', 'system_password', 'db_user', 'db_password')}
ROWS = [[0, 3, 57, 0, 255], [65535, 3, 130, 255, 0]]


def reply(rows=None):
    return dict(read_only=True, console_logged_out=True, npc_columns=[],
                tabular_rows=copy.deepcopy(ROWS if rows is None else rows))


def process(value):
    return SimpleNamespace(returncode=0, stdout=json.dumps(value), stderr='private stderr')


class StorageConfigurationTests(unittest.TestCase):
    def test_actual_fixed_sql(self):
        self.assertEqual(d.QUERY, 'SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y '
            'FROM S_Data.s_npc WHERE type=3 AND birth_zone_idx IN (57,111,112,130) '
            'ORDER BY birth_zone_idx,idx LIMIT 65;')
        self.assertEqual(d.REMOTE, d.transport.REMOTE.replace(d.OLD_ROWS, d.NEW_ROWS, 1))
        compile(d.REMOTE.replace('PAYLOAD', repr(dict(CREDS, query=d.QUERY)), 1), '<remote>', 'exec')

    def test_unsigned_bounds_zero_and_all_maps(self):
        rows = [ROWS[0], [1, 3, 111, 0, 0], [2, 3, 112, 255, 255], ROWS[1]]
        value = d.parse_rows(rows)
        self.assertEqual(value['rows'], rows)
        rows[0][0] = 12
        self.assertEqual(value['rows'][0][0], 0)
        self.assertEqual(d.parse_rows([])['row_count'], 0)
        self.assertTrue(d.parse_rows([])['empty_observation'])

    def test_every_column_strict_type_length_and_range(self):
        for index in range(5):
            for bad in (None, True, 1.0, '3', -1, 65536):
                rows = copy.deepcopy(ROWS); rows[0][index] = bad
                with self.subTest(index=index, bad=bad), self.assertRaises(ValueError):
                    d.parse_rows(rows)
        for bad in ([1, 3, 57, 256, 1], [1, 3, 57, 1, 256], [1, 2, 57, 1, 1],
                    [1, 3, 58, 1, 1], [1, 3, 57, 1], [1, 3, 57, 1, 1, 1],
                    (1, 3, 57, 1, 1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError): d.parse_rows([bad])
        for bad in (None, {}, tuple(ROWS)):
            with self.assertRaises(ValueError): d.parse_rows(bad)

    def test_duplicate_unsorted_and_bounded_overflow(self):
        for bad in ([ROWS[0], ROWS[0]], [ROWS[0], [0, 3, 130, 1, 1]], ROWS[::-1],
                    [[2, 3, 57, 1, 1], [1, 3, 57, 1, 1]]):
            with self.assertRaises(ValueError): d.parse_rows(bad)
        rows = [[i, 3, 57, 0, 0] for i in range(65)]
        self.assertEqual(d.parse_rows(rows[:64])['row_count'], 64)
        with self.assertRaisesRegex(ValueError, 'row bound'): d.parse_rows(rows)

    def test_remote_parser_keeps_null_negative_malformed_and_overflow(self):
        # Execute the actual replacement body, not a separate test-side parser.
        body = '\n'.join(line[4:] for line in d.NEW_ROWS.splitlines())
        for output, expected in (('', []), ('1\t3\t57\t0\t255\r\n', [[1,3,57,0,255]]),
            ('1\t3\t57\tNULL\t1\r\n', [[1,3,57,None,1]]),
            ('1\t3\t57\t-1\t1', [[1,3,57,-1,1]]), ('NULL', [[None]]),
            ('1\t3\t57\t1\tprivate', [[1,3,57,1,None]]), ('1', [[1]]),
            ('1\t3\t57\t1\t' + '9'*100, [[1,3,57,1,None]])):
            scope = dict(output=output, re=d.re)
            exec(body, scope)
            self.assertEqual(scope['rows'], expected)
            if expected and expected != [[1,3,57,0,255]]:
                with self.assertRaises(ValueError): d.parse_rows(scope['rows'])

    def test_actual_remote_full_console_null_and_empty_results(self):
        # Synthetic socket only; execute the actual remote program including its
        # login, credential readiness, single query and logout boundaries.
        class Console:
            prompt = b'[root@test ~]# '
            def __init__(self, data):
                self.data = data; self.sent = []; self.pending = b''; self.closed = False
            def settimeout(self, timeout): pass
            def connect(self, path): pass
            def sendall(self, data):
                text = data.decode().rstrip('\n'); self.sent.append(text)
                if len(self.sent) == 1: self.pending = b'login: '
                elif len(self.sent) == 2: self.pending = b'Password: '
                elif len(self.sent) == 3: self.pending = self.prompt
                elif text.startswith(('LRMM_Q=', 'LRMM_U=')):
                    marker = d.re.search(r'LRMM_SETUP:[0-9]+', text)[0]
                    self.pending = marker.encode() + b'\r\n' + self.prompt
                elif text.startswith('LRMM_TTY='):
                    self.pending = b'LRMM_TTY_SAVED\r\n' + self.prompt
                elif text.startswith('stty -echo'):
                    self.pending = b'LRMM_CREDENTIAL_READY\r\n'
                elif text == CREDS['db_password']:
                    self.pending = b'LRMM_CREDENTIAL_SET\r\n' + self.prompt
                elif text.startswith('mysql -u'):
                    self.pending = self.data + b'LRMM_QUERY_DONE:0\r\n' + self.prompt
                elif text == 'exit': self.pending = b'login: '
                else: raise AssertionError('Unexpected console input')
            def recv(self, count):
                value = self.pending; self.pending = b''
                if not value: raise AssertionError('Unexpected console read')
                return value
            def close(self): self.closed = True
        for data in (b'', b'1\t3\t57\tNULL\t1\r\n', b'1\t3\t57\t0\t255\r\n'):
            fake = Console(data)
            with patch.object(socket, 'socket', return_value=fake), patch('sys.stdout', io.StringIO()) as out:
                exec(d.REMOTE.replace('PAYLOAD', repr(dict(CREDS, query=d.QUERY)), 1), {})
            value = json.loads(out.getvalue())
            self.assertTrue(value['console_logged_out'])
            self.assertEqual(fake.sent[-1], 'exit')
            self.assertTrue(fake.closed)
            self.assertEqual(sum(v.startswith('mysql -u') for v in fake.sent), 1)
            self.assertTrue(all(len((v+'\n').encode()) <= 192 for v in fake.sent))
            if b'NULL' in data:
                self.assertIsNone(value['tabular_rows'][0][3])
                with self.assertRaises(ValueError): d.parse_rows(value['tabular_rows'])
            else:
                self.assertEqual(d.parse_rows(value['tabular_rows'])['row_count'], int(bool(data)))

    def test_console_one_attempt_private_stdin_and_zero_rows(self):
        def ssh(argv, **kw):
            self.assertEqual(argv, ['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'])
            self.assertTrue(all(v not in ' '.join(argv) for v in CREDS.values()))
            self.assertIn(repr(d.QUERY), kw['input'])
            self.assertEqual(kw['timeout'], 50)
            self.assertTrue(kw['capture_output'])
            return process(reply([]))
        with patch.object(d.subprocess, 'run', side_effect=ssh) as call:
            self.assertEqual(d.run_console(dict(CREDS))['rows'], [])
            self.assertEqual(call.call_count, 1)

    def test_success_requires_logout_exact_keys_and_valid_rows(self):
        for modify in (lambda r: r.update(console_logged_out=False), lambda r: r.update(extra='private'),
                       lambda r: r.update(read_only=1), lambda r: r.update(npc_columns=[1]),
                       lambda r: r.update(tabular_rows=[[1,3,57,None,1]])):
            value = reply(); modify(value)
            with patch.object(d.subprocess, 'run', return_value=process(value)), \
                 self.assertRaises(d.transport.ConsoleFailure) as error:
                d.run_console(dict(CREDS))
            self.assertEqual(error.exception.diagnostic['code'], 'invalid_reply')

    def test_transport_failures_diagnostics_never_leak_or_retry(self):
        secret = 'private_failed_transport_secret'
        cases = [(subprocess.TimeoutExpired('ssh', 50, output=secret), 'ssh_timeout'),
                 (RuntimeError(secret), 'transport_error'),
                 (SimpleNamespace(returncode=1, stdout=secret, stderr=secret), 'ssh_failed'),
                 (SimpleNamespace(returncode=0, stdout=secret), 'invalid_reply'),
                 (SimpleNamespace(returncode=0, stdout='x'*32769), 'invalid_reply'),
                 (SimpleNamespace(returncode=0, stdout='{"read_only":true,"read_only":true}'), 'invalid_reply')]
        for value, code in cases:
            with self.subTest(code=code), patch.object(d.subprocess, 'run',
                **({'side_effect': value} if isinstance(value, Exception) else {'return_value': value})) as call:
                with self.assertRaises(d.transport.ConsoleFailure) as caught: d.run_console(dict(CREDS))
                self.assertEqual(call.call_count, 1)
                self.assertEqual(caught.exception.diagnostic['code'], code)
                self.assertNotIn(secret, str(caught.exception) + json.dumps(caught.exception.diagnostic))
        diagnostic = d.transport.transport_failure('ssh_failed').diagnostic
        diagnostic.update(stage='query_result', code='query_failed', console_logged_in=True,
                          console_logged_out=True, last_prompt='login')
        value = dict(read_only=True, console_logged_out=True, diagnostic=diagnostic)
        with patch.object(d.subprocess, 'run', return_value=process(value)), \
             self.assertRaises(d.transport.ConsoleFailure) as caught:
            d.run_console(dict(CREDS))
        self.assertEqual(caught.exception.diagnostic, diagnostic)
        value['diagnostic']['raw'] = secret
        with patch.object(d.subprocess, 'run', return_value=process(value)), \
             self.assertRaises(d.transport.ConsoleFailure) as caught:
            d.run_console(dict(CREDS))
        self.assertNotIn(secret, json.dumps(caught.exception.diagnostic))

    def test_import_help_digest_offline_and_refused_modes(self):
        with patch.object(d.subprocess, 'run', side_effect=AssertionError('process')), \
             patch.object(d.prior, 'offline_state', side_effect=AssertionError('gateway')), \
             patch.object(d.prior, 'load_credentials', side_effect=AssertionError('credentials')), \
             patch('sys.stdout', io.StringIO()) as out:
            importlib.reload(d)
            with self.assertRaises(SystemExit) as caught: d.main(['--help'])
            self.assertEqual(caught.exception.code, 0)
            out.seek(0); out.truncate(0)
            self.assertEqual(d.main(['--print-source-digest']), 0)
            self.assertRegex(out.getvalue().strip(), '^[0-9a-f]{64}$')
            for args in ([], ['--allow-read-only'], ['--print-source-digest','--allow-read-only'],
                         ['--print-source-digest','--print-source-digest'], ['--query','SELECT 1'],
                         ['--allow-read-only','--exclusive-root-lease','--source-commit','private']):
                out.seek(0); out.truncate(0)
                self.assertEqual(d.main(args), 1)
                self.assertEqual(json.loads(out.getvalue()), dict(status='refused', error='preflight_failed'))

    def test_source_commit_exact_tracked_bytes_head_and_no_secret_errors(self):
        sources = {name: d.prior.sha(name.encode()) for name in d.SOURCE_NAMES}
        def git(argv, **kw):
            args = argv[3:]
            if args[0] == 'rev-parse': raw = b'a'*40 + b'\n'
            elif args[0] == 'ls-files': raw = '\0'.join(d.SOURCE_NAMES).encode() + b'\0'
            else: raw = args[1].split(':', 1)[1].encode()
            return SimpleNamespace(returncode=0, stdout=raw)
        with patch.object(d.subprocess, 'run', side_effect=git):
            d.verify_source_commit('a'*40, sources)
            with self.assertRaises(ValueError): d.verify_source_commit('b'*40, sources)
            bad = dict(sources); bad[d.SOURCE_NAMES[0]] = 'c'*64
            with self.assertRaises(ValueError): d.verify_source_commit('a'*40, bad)
            with self.assertRaises(ValueError): d.verify_source_commit('a'*40, {})
        with patch.object(d.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout=b'a'*40)):
            with self.assertRaises(ValueError): d.verify_source_commit('a'*40, sources)

    def test_run_source_guards_credentials_cleanup_and_unknown_logout(self):
        args = SimpleNamespace(source_commit='a'*40, setup_doc=Path('/synthetic'))
        for failure in (False, True):
            credentials = dict(CREDS)
            with patch.object(d, 'source_fingerprints', return_value={'source':'hash'}), \
                 patch.object(d, 'verify_source_commit'), \
                 patch.object(d.prior, 'load_credentials', return_value=credentials), \
                 patch.object(d, 'run_console', **({'side_effect':d.transport.transport_failure('ssh_timeout')}
                     if failure else {'return_value':d.parse_rows([])})) as call:
                result = {}
                if failure:
                    with self.assertRaises(d.transport.ConsoleFailure): d.run(result,args,{'source':'hash'})
                    self.assertIsNone(result['console_logged_out'])
                else:
                    d.run(result,args,{'source':'hash'})
                    self.assertEqual(result['status'], 'configuration_observed')
                self.assertEqual(credentials, {})
                self.assertEqual(call.call_count, 1)
        with patch.object(d,'source_fingerprints',return_value={'source':'changed'}), \
             patch.object(d.prior,'load_credentials') as load:
            with self.assertRaises(ValueError): d.run({},args,{'source':'hash'})
            load.assert_not_called()

    def test_main_report_new_output_and_limits_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'report.json'
            args = ['--exclusive-root-lease','--allow-read-only','--source-commit','a'*40,
                    '--source-digest','b'*64,'--setup-doc','/synthetic','--output',str(output)]
            def run(result, args, sources):
                result.update(status='configuration_observed', configuration=d.parse_rows([]),
                              console_logged_in=True, console_logged_out=True)
            with patch.object(d.prior,'validate_output',side_effect=lambda p:p if not p.exists()
                             else d.require(False,'exists')), patch.object(d.prior,'no_symlink'), \
                 patch.object(d,'source_fingerprints',return_value={'source':'hash'}), \
                 patch.object(d.prior,'source_digest',return_value='b'*64), \
                 patch.object(d,'verify_source_commit'), patch.object(d,'run',side_effect=run) as call, \
                 patch('sys.stdout',io.StringIO()):
                self.assertEqual(d.main(args),0)
                value = json.loads(output.read_text())
                self.assertEqual(value['queries'],[d.QUERY])
                self.assertFalse(value['lock_acquired'])
                self.assertFalse(value['kind5_index_verified'])
                self.assertEqual(value['configuration']['rows'],[])
                self.assertEqual(d.main(args),1)
                self.assertEqual(call.call_count,1)


if __name__ == '__main__':
    unittest.main()
