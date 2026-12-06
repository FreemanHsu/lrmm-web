"""T220 pure mocks: never contact HTTP, SSH, console or read credentials."""
import contextlib
import copy
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_pet_revive_deployment as check
sys.path.pop(0)


def responses(rows=None):
    return [dict(status='ok', read_only=True, console_logged_out=True,
                 fingerprints=[dict(path=path, sha256=check.ZONE_SHA) for path in check.IMAGE_PATHS]),
            dict(status='ok', read_only=True, console_logged_out=True,
                 tabular_rows=[[10, 4, 57, 11, 12]] if rows is None else rows)]


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.sources = {'safe.py': '0' * 64}
        self.hashes = self.stack.enter_context(patch.object(check, 'source_fingerprints', return_value=self.sources))
        self.state = self.stack.enter_context(patch.object(check, 'offline_state', side_effect=check.expected_offline))
        self.credentials = dict(system_user='SECRET', system_password='SECRET', db_user='SECRET', db_password='SECRET')
        self.load = self.stack.enter_context(patch.object(check, 'load_credentials', return_value=self.credentials))
        self.console = self.stack.enter_context(patch.object(check, 'run_console', side_effect=responses()))
        self.result = dict(status='running', images_match_reference=False, console_logged_out=False)

    def inspect(self):
        check.inspect(self.result, self.sources, Path('unused'))

    def assert_no_claims(self):
        self.assertFalse(self.result['images_match_reference'])
        for key in ('images', 'npcs', 'observed_row_count', 'source_sha256_end', 'console_reads'):
            self.assertNotIn(key, self.result)

    def test_success_two_fixed_reads_clear_credentials_and_sanitize(self):
        self.inspect()
        self.assertEqual(self.result['status'], 'configuration_observed')
        self.assertEqual([call.args[1] for call in self.console.call_args_list], ['images', 'configuration'])
        self.assertEqual(self.state.call_count, 6)
        self.assertEqual(self.result['observed_row_count'], 1)
        self.assertEqual(self.credentials, {})
        self.assertNotIn('SECRET', json.dumps(self.result))
        self.assertNotIn('/root/', json.dumps(self.result))

    def test_zero_rows_is_valid_observation_without_invented_resource(self):
        self.console.side_effect = responses([])
        self.inspect()
        self.assertEqual(self.result['npcs'], [])
        self.assertEqual(self.result['observed_row_count'], 0)

    def test_fixed_select_and_bounded_rows(self):
        self.assertEqual(check.QUERY, 'SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE birth_zone_idx=57 AND type=4 ORDER BY idx;')
        rows = [[idx, 4, 57, 255, 0] for idx in range(64)]
        self.assertEqual(len(check.validate_npcs(rows)), 64)
        for bad in (None, {}, rows + [[64, 4, 57, 0, 0]], [[True, 4, 57, 0, 0]],
                    [[1, 4.0, 57, 0, 0]], [[1, 4, 57, 256, 0]], [[1, 4, 57, -1, 0]],
                    [[65536, 4, 57, 0, 0]], [[-1, 4, 57, 0, 0]], [[1, 4, 58, 0, 0]],
                    [[1, 2, 57, 0, 0]], [[1, 4, 57, 0]], [[1, 4, 57, 0, 0, 0]],
                    [[1, 4, 57, 0, 0]] * 2):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check.validate_npcs(bad)

    def test_sql_order_is_not_assumed_numeric_but_ids_remain_unique(self):
        # ORDER BY an unverified column type may be lexical, e.g. 1,118,16.
        rows = [[1,4,57,10,11],[118,4,57,12,13],[16,4,57,14,15]]
        before = copy.deepcopy(rows)
        self.assertEqual([r['idx'] for r in check.validate_npcs(rows)],[1,16,118])
        self.assertEqual(rows,before)
        self.assertEqual(check.validate_npcs(list(reversed(rows))),check.validate_npcs(rows))
        with self.assertRaises(check.NPCValidationError) as caught:
            check.validate_npcs(rows+[rows[0]])
        self.assertEqual(caught.exception.diagnostic['reason'],'duplicate_idx')

    def test_fixed_field_diagnostics_never_publish_configuration(self):
        vectors = (([[65536,4,57,0,0]], 'idx_domain', 'idx', 65536),
                   ([[1,4,57,0,0],[1,4,57,0,0]], 'duplicate_idx', 'idx', 1),
                   ([[1,2,57,0,0]], 'type_mismatch', 'type', 2),
                   ([[1,4,58,0,0]], 'zone_mismatch', 'birth_zone_idx', 58),
                   ([[1,4,57,256,0]], 'coordinate_domain', 'birth_zone_x', 256),
                   ([[1,4,57,0,256]], 'coordinate_domain', 'birth_zone_y', 256))
        for rows, reason, field, value in vectors:
            with self.subTest(reason=reason,field=field):
                self.load.return_value = dict(system_user='SECRET',system_password='SECRET',
                                              db_user='SECRET',db_password='SECRET')
                self.console.side_effect = responses(rows)
                with self.assertRaises(check.NPCValidationError): self.inspect()
                diagnostic=self.result['configuration_diagnostic']
                self.assertEqual((diagnostic['reason'],diagnostic['field'],diagnostic['value']),
                                 (reason,field,value))
                self.assertEqual(self.result['inspection_stage'],'configuration_validation')
                self.assert_no_claims()
        for rows in (None, [['SECRET',4,57,0,0]], [[1,4,57,1<<80,0]]):
            with self.assertRaises(check.NPCValidationError) as caught: check.validate_npcs(rows)
            self.assertNotIn('SECRET',json.dumps(caught.exception.diagnostic))
            self.assertNotIn(str(1<<80),json.dumps(caught.exception.diagnostic))

    def test_image_set_is_exact_and_mandatory_before_sql(self):
        original = responses()[0]['fingerprints']
        bad_rows = [original[:-1], original + original[:1], [original[0]] * 3]
        for field, value in [('path', '/proc/999/exe'), ('sha256', '0' * 64), ('extra', 'SECRET')]:
            rows = copy.deepcopy(original)
            rows[0][field] = value
            bad_rows.append(rows)
        for rows in bad_rows:
            with self.subTest(rows=rows):
                self.console.reset_mock()
                self.console.side_effect = [dict(status='ok', read_only=True, console_logged_out=True, fingerprints=rows)]
                with self.assertRaises(ValueError):
                    self.inspect()
                self.assertEqual(self.console.call_count, 1)
                self.assert_no_claims()

    def test_initial_offline_strict_before_any_credentials(self):
        for mutation in ({'epoch': 6}, {'retry': 1}, {'ready': True}, {'connected': True},
                         {'epoch': True}, {'mode': 'other'}, {'phase': 'online'},
                         {'transport': {'last_close': {'epoch': 4, 'complete': True, 'roles': ['zone']}}},
                         {'transport': {'last_close': {'epoch': 4, 'complete': False, 'roles': ['login', 'manager', 'zone']}}}):
            self.state.side_effect = None
            self.state.return_value = dict(check.expected_offline(), **mutation)
            with self.assertRaises(ValueError):
                self.inspect()
        self.load.assert_not_called()
        self.console.assert_not_called()

    def test_each_later_state_guard_stops_without_partial_claims(self):
        for bad_index in range(1, 6):
            states = [check.expected_offline() for _ in range(6)]
            states[bad_index]['epoch'] = 9
            self.state.side_effect = states
            self.console.reset_mock()
            self.console.side_effect = responses()
            with self.subTest(index=bad_index), self.assertRaises(ValueError):
                self.inspect()
            self.assertEqual(self.console.call_count, bad_index // 2)
            self.assert_no_claims()

    def test_each_source_guard_and_final_guard_fails_closed(self):
        # Successful path: 6 samples * 2 hashes + initial/final guard = 14.
        for bad_index in range(14):
            self.hashes.side_effect = [self.sources] * bad_index + [{'drift': '1'}]
            self.console.reset_mock()
            self.console.side_effect = responses()
            with self.subTest(index=bad_index), self.assertRaises(ValueError):
                self.inspect()
            self.assert_no_claims()

    def test_console_errors_logout_and_metadata_are_fail_closed(self):
        for update in ({'console_logged_out': False}, {'read_only': 1}, {'status': 'failed'},
                       {'extra': 'SECRET'}, {'fingerprints': None}):
            values = responses()
            values[0].update(update)
            self.console.reset_mock()
            self.console.side_effect = values
            with self.assertRaises(ValueError):
                self.inspect()
            self.assertEqual(self.console.call_count, 1)
            self.assert_no_claims()
            self.assertNotIn('SECRET', json.dumps(self.result))

    def test_console_exception_no_retry_and_cleanup(self):
        self.console.side_effect = subprocess.TimeoutExpired('SECRET', 50)
        with self.assertRaises(subprocess.TimeoutExpired):
            self.inspect()
        self.assertEqual(self.console.call_count, 1)
        self.assertEqual(self.credentials, {})
        self.assert_no_claims()

    def test_cli_rejects_missing_mixed_duplicate_and_arbitrary_controls(self):
        for argv in ([], ['--query', 'SECRET'], ['--print-source-digest', '--read-only'],
                     ['--gateway-pid', 'SECRET'], ['--print-source-digest', '--print-source-digest'],
                     ['--operation', 'images'], ['--read-o']):
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(check.main(argv), 1)
            self.assertNotIn('SECRET', out.getvalue() + err.getvalue())
        self.load.assert_not_called()
        self.console.assert_not_called()

    def cli_args(self, out):
        return ['--exclusive-root-lease', '--read-only', '--gateway-pid', '42453',
                '--loaded-source-commit', 'c4aaff5', '--source-commit', '436243b',
                '--source-digest', check.source_digest(self.sources), '--setup-doc', 'unused', '--output', str(out)]

    def test_cli_refuses_stale_identity_or_digest_before_reads(self):
        for option, value in (('--gateway-pid', '39791'), ('--loaded-source-commit', '436243b'),
                              ('--source-digest', '1' * 64), ('--source-commit', 'SECRET')):
            args = self.cli_args(ROOT / 'var/t220-not-written-test.json')
            args[args.index(option) + 1] = value
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.main(args), 1)
        self.load.assert_not_called()
        self.console.assert_not_called()

    def test_cli_failed_report_has_no_partial_results_or_exception_text(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'report.json'
            self.console.side_effect = [responses()[0], RuntimeError('SECRET transport')]
            with patch.object(check, 'validate_output', return_value=out), contextlib.redirect_stdout(io.StringIO()) as stream:
                self.assertEqual(check.main(self.cli_args(out)), 1)
            report = json.loads(out.read_text())
            self.assertEqual(report['status'], 'failed')
            self.assertEqual(report['gateway_loaded_commit_attested'], 'c4aaff5')
            self.assertEqual(report['tool_disk_commit_attested'], '436243b')
            self.assertFalse(report['console_logged_out'])
            for key in ('npcs', 'images', 'observed_row_count'):
                self.assertNotIn(key, report)
            self.assertNotIn('SECRET', out.read_text() + stream.getvalue())

    def test_cli_success_reports_only_observations_and_no_service_permission(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'report.json'
            with patch.object(check, 'validate_output', return_value=out), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.main(self.cli_args(out)), 0)
            report = json.loads(out.read_text())
            self.assertEqual(report['status'], 'configuration_observed')
            self.assertTrue(report['console_logged_out'])
            for key in ('service_enabled', 'tax_observed', 'client_resource_mapping_verified',
                        'loaded_npc_configuration_verified', 'game_actions', 'lock_acquired'):
                self.assertIs(report[key], False)

    def test_invalid_sql_result_after_images_does_not_publish_partial_claims(self):
        self.console.side_effect = responses([[10, 4, 58, 11, 12]])
        with self.assertRaises(ValueError):
            self.inspect()
        self.assertEqual(self.console.call_count, 2)
        self.assert_no_claims()

    def test_safe_failure_stage_only(self):
        self.console.side_effect = [dict(status='failed', read_only=True, console_logged_out=True,
                                         failure_stage='SECRET')]
        with self.assertRaises(ValueError):
            self.inspect()
        self.assertNotIn('console_failure_stage', self.result)
        self.assertNotIn('SECRET', json.dumps(self.result))

    def test_output_requires_new_nonsymlink_var_json(self):
        for path in (ROOT / 'docs/wrong.json', ROOT / 'var/wrong.txt', Path(__file__)):
            with self.assertRaises(ValueError):
                check.validate_output(path)
        with tempfile.TemporaryDirectory() as directory:
            link = Path(directory) / 'linked'
            link.symlink_to(ROOT / 'var', target_is_directory=True)
            with self.assertRaises(ValueError):
                check.validate_output(link / 'new.json')

    def test_digest_mode_is_offline(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(check.main(['--print-source-digest']), 0)
        self.assertEqual(out.getvalue().strip(), check.source_digest(self.sources))
        self.state.assert_not_called()
        self.load.assert_not_called()
        self.console.assert_not_called()


class FakeSocket:
    def __init__(self, chunks):
        self.chunks = iter(chunks)
        self.sent = []
        self.closed = False

    def settimeout(self, timeout):
        pass

    def connect(self, path):
        self.path = path

    def sendall(self, value):
        self.sent.append(value.decode())

    def recv(self, size):
        value = next(self.chunks, b'')
        if isinstance(value, Exception):
            raise value
        return value

    def close(self):
        self.closed = True


class AdapterTests(unittest.TestCase):
    def run_remote(self, chunks, operation='configuration'):
        fake = FakeSocket(chunks)
        payload = dict(operation=operation, system_user='root', system_password='SECRET_SYS',
                       db_user='safe_user', db_password='SECRET_DB')
        with patch('socket.socket', return_value=fake), patch('time.sleep'), contextlib.redirect_stdout(io.StringIO()) as out:
            check.remote_main(payload)
        self.assertTrue(fake.closed)
        self.assertEqual(payload, {})
        self.assertNotIn('SECRET', out.getvalue())
        return fake, json.loads(out.getvalue())

    def reply(self, text, code=0):
        return ('echoed command\r\nT220_BEGIN\r\n' + text + '\r\nT220_DONE:' + str(code) + '\r\n[root@test ~]# ').encode()

    def test_remote_login_fixed_sql_exit_and_exact_rows(self):
        fake, result = self.run_remote([b'host login: ', b'Password:', b'[root@test ~]# ',
                                       self.reply('10\t4\t57\t11\t12\r\n'), b'host login: '])
        self.assertEqual(result['tabular_rows'], [[10, 4, 57, 11, 12]])
        self.assertTrue(result['console_logged_out'])
        command = fake.sent[3]
        self.assertIn(check.QUERY, command)
        self.assertNotIn('SECRET', command)
        self.assertEqual(fake.sent[-1], 'exit\n')

    def test_remote_empty_result_is_explicit(self):
        _, result = self.run_remote([b'[root@test ~]# ', self.reply(''), b'host login: '])
        self.assertEqual(result['tabular_rows'], [])

    def test_remote_rejects_every_malformed_line_and_still_exits(self):
        for text in ('NULL\t4\t57\t11\t12', '10\t4\t57\t11', 'WARNING SECRET',
                     '10\t4\t57\t11\t12\r\n\r\n', '-1\t4\t57\t11\t12',
                     '\r\n'.join('10\t4\t57\t11\t12' for _ in range(65))):
            with self.subTest(text=text):
                fake, result = self.run_remote([b'[root@test ~]# ', self.reply(text), b'host login: '])
                self.assertEqual(result['status'], 'failed')
                self.assertTrue(result['console_logged_out'])
                self.assertEqual(fake.sent[-1], 'exit\n')
                self.assertNotIn('tabular_rows', result)

    def test_remote_query_failure_exits_but_is_not_success(self):
        _, result = self.run_remote([b'[root@test ~]# ', self.reply('SECRET SQL error', 1), b'host login: '])
        self.assertEqual(result['status'], 'failed')
        self.assertTrue(result['console_logged_out'])

    def test_remote_unknown_prompt_never_sends_exit(self):
        for chunks in ([b'unknown', b''], [b'host login: ', b'wrong prompt', b''],
                       [b'host login: ', b'Password:', b'denied', b'']):
            fake, result = self.run_remote(chunks)
            self.assertNotIn('exit\n', fake.sent)
            self.assertFalse(result['console_logged_out'])
            self.assertEqual(result['status'], 'failed')

    def test_remote_query_failure_reads_prompt_before_cleanup(self):
        fake, result = self.run_remote([b'[root@test ~]# ', OSError('SECRET'), b'[root@test ~]# ', b'host login: '])
        self.assertEqual(fake.sent[-1], 'exit\n')
        self.assertTrue(result['console_logged_out'])
        self.assertEqual(result['status'], 'failed')

    def test_remote_unknown_running_command_never_blind_exits(self):
        fake, result = self.run_remote([b'[root@test ~]# ', b'', b''])
        self.assertNotIn('exit\n', fake.sent)
        self.assertFalse(result['console_logged_out'])

    def test_remote_failed_logout_drops_parsed_rows(self):
        _, result = self.run_remote([b'[root@test ~]# ', self.reply('10\t4\t57\t11\t12'), b''])
        self.assertEqual(result['status'], 'failed')
        self.assertNotIn('tabular_rows', result)
        self.assertFalse(result['console_logged_out'])

    def test_remote_reads_bounded_and_no_exit_after_unknown_overflow(self):
        fake, result = self.run_remote([b'[root@test ~]# ', b'X' * 65537, b''])
        self.assertFalse(result['console_logged_out'])
        self.assertNotIn('exit\n', fake.sent)

    def test_remote_fixed_image_paths_without_process_discovery(self):
        text = '\r\n'.join(check.ZONE_SHA + '  ' + path for path in check.IMAGE_PATHS)
        fake, result = self.run_remote([b'[root@test ~]# ', self.reply(text), b'host login: '], 'images')
        self.assertEqual(len(result['fingerprints']), 3)
        self.assertEqual(len(fake.sent), 3)
        self.assertNotIn('pidof', fake.sent[1])
        self.assertNotIn('mysql', fake.sent[1])
        for path in check.IMAGE_PATHS:
            self.assertIn(path, fake.sent[1])

    def test_local_adapter_ssh_stdin_only_and_no_raw_error_propagation(self):
        credentials = dict(system_user='root', system_password='SECRET', db_user='user', db_password='SECRET')
        process = types.SimpleNamespace(returncode=0, stdout=json.dumps(responses()[0]))
        with patch.object(check.subprocess, 'run', return_value=process) as run:
            self.assertEqual(check.run_console(credentials, 'images'), responses()[0])
        self.assertEqual(run.call_args.args[0], ['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'])
        self.assertNotIn('SECRET', str(run.call_args.args[0]))
        self.assertIn('SECRET', run.call_args.kwargs['input'])
        compile(run.call_args.kwargs['input'], '<mock remote>', 'exec')
        with patch.object(check.subprocess, 'run') as run:
            with self.assertRaises(ValueError):
                check.run_console(credentials, 'arbitrary')
            run.assert_not_called()

    def test_local_adapter_rejects_bad_credentials_before_ssh(self):
        base = dict(system_user='root', system_password='SECRET', db_user='user', db_password='SECRET')
        for update in ({'system_user': 'root\ncommand'}, {'db_password': ''},
                       {'db_user': 'x' * 257}, {'extra': 'SECRET'}, {'system_password': None}):
            with patch.object(check.subprocess, 'run') as run, self.assertRaises(ValueError):
                check.run_console(dict(base, **update), 'images')
            run.assert_not_called()

    def test_local_adapter_suppresses_transport_error_output(self):
        credentials = dict(system_user='root', system_password='SECRET', db_user='user', db_password='SECRET')
        process = types.SimpleNamespace(returncode=1, stdout='SECRET', stderr='SECRET')
        with patch.object(check.subprocess, 'run', return_value=process):
            with self.assertRaises(ValueError) as caught:
                check.run_console(credentials, 'images')
        self.assertNotIn('SECRET', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
