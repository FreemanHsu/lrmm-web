"""T347 synthetic/offline only: no SQL, credentials, HTTP or real processes."""
import _paths
from contextlib import ExitStack
import copy
import io
import json
from pathlib import Path
import re
import socket
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_lowlevel_spawn_configuration as driver
import test_starter_reward_save_driver as shared


def rows(group=5):
    zones = [[3470, m, int(m != 111)] + [0] * 19 for m in driver.MAPS]
    mob = [3471, 91, 7, 1] + [0] * 18
    mob[4+3*group:7+3*group] = [130, 2, 10]
    return zones + [mob, [3472, 1] + [0] * 20]


class ConfigurationTests(unittest.TestCase):
    def test_real_offline_source_digest_has_existing_dependencies(self):
        sources = driver.source_fingerprints()
        self.assertIn('tools/starter_reward_save_model.py', sources)
        with patch('sys.stdout', io.StringIO()) as out:
            self.assertEqual(driver.main(['--print-source-digest']), 0)
        self.assertRegex(out.getvalue().strip(), r'^[0-9a-f]{64}$')

    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(socket, 'socket', side_effect=AssertionError('network')))
        self.stack.enter_context(patch.object(subprocess, 'Popen', side_effect=AssertionError('process')))
        self.stack.enter_context(patch.object(driver.prior, 'load_credentials', side_effect=AssertionError('secret')))
        self.stack.enter_context(patch.object(driver.offline, 'offline_state', side_effect=AssertionError('HTTP')))

    def test_all_six_groups_and_empty_complete_result(self):
        for group in range(6):
            value = driver.parse_rows(rows(group))
            self.assertEqual(value['candidates'][0]['configured_groups'], [
                dict(group=group, map=130, layer=2, appear_rate=10)])
        empty = rows()[:4] + [[3472, 0] + [0] * 20]
        self.assertEqual(driver.parse_rows(empty)['candidate_count'], 0)
        both = rows()
        both[4][4:7] = [57, 0, 0]
        self.assertEqual(len(driver.parse_rows(both)['candidates'][0]['configured_groups']), 2)

    def test_reject_omitted_duplicate_null_out_of_scope_and_saturated_rows(self):
        mutations = [lambda r: r.pop(0), lambda r: r.pop(4), lambda r: r.append(r[4]),
            lambda r: r[4].__setitem__(3, 4), lambda r: r[4].__setitem__(3, -1),
            lambda r: r[4].__setitem__(2, True), lambda r: r[0].__setitem__(2, 2),
            lambda r: r[4].__setitem__(19, 999), lambda r: r[-1].__setitem__(1, 0),
            lambda r: r[4].__setitem__(0, 9999)]
        for mutation in mutations:
            value = rows(); mutation(value)
            with self.subTest(value=value), self.assertRaises(ValueError):
                driver.parse_rows(value)
        too_many = rows()[:4] + [dict_row(i) for i in range(65)] + [[3472, 65] + [0] * 20]
        with self.assertRaises(ValueError): driver.parse_rows(too_many)

    def test_single_fixed_readonly_statement_and_cli_refuses_sql(self):
        sql = driver.QUERY
        self.assertEqual(sql.count(';'), 1)
        self.assertFalse(re.search(r'\b(INSERT|UPDATE|DELETE|REPLACE|DROP|ALTER|CREATE|INTO|OUTFILE|LOAD|CALL|SET)\b', sql, re.I))
        self.assertEqual(set(re.findall(r'S_Data\.(\w+)', sql)), {'s_zone', 's_mob', 's_monster'})
        self.assertNotIn('core_rate', sql)
        for i in range(6):
            self.assertIn(f'm.zone_idx{i} IN (57,111,112,130)', sql)
            self.assertIn(f'COALESCE(m.birth_zone_layernum{i},-1)', sql)
            self.assertIn(f'COALESCE(m.appear_rate{i},-1)', sql)
        for argv in ([], ['--query', 'DELETE FROM anything'], ['--execute-fixed-query'],
                     ['--print-source-digest', '--expected-retry', '0']):
            with patch('sys.stdout', io.StringIO()) as out:
                self.assertEqual(driver.main(argv), 1)
            self.assertNotIn('DELETE', out.getvalue())

    def test_adapter_uses_stdin_fixed_query_and_redacts_failures(self):
        reply = dict(read_only=True, console_logged_out=True, npc_columns=[], tabular_rows=rows())
        with patch.object(driver.subprocess, 'run', return_value=SimpleNamespace(
                returncode=0, stdout=json.dumps(reply))) as call:
            self.assertEqual(driver.run_console(dict(shared.CREDENTIALS))['candidate_count'], 1)
        args, kwargs = call.call_args
        self.assertNotIn('SECRET_SENTINEL', repr(args))
        self.assertIn(repr(driver.QUERY), kwargs['input'])
        self.assertEqual(kwargs['timeout'], 50)
        with patch.object(driver.subprocess, 'run', side_effect=subprocess.TimeoutExpired('SECRET_SENTINEL', 50)):
            with self.assertRaises(driver.transport.ConsoleFailure) as caught:
                driver.run_console(dict(shared.CREDENTIALS))
        self.assertNotIn('SECRET_SENTINEL', str(caught.exception))
        with patch.object(driver.subprocess, 'run') as call:
            with self.assertRaises(ValueError): driver.run_console(dict(shared.CREDENTIALS, query='DELETE'))
            call.assert_not_called()

    def test_exact_new_query_uses_owned_shell_and_error_cleanup(self):
        # Exercise the exact shared script with the new longer SQL, using only
        # existing in-memory shell/time fixtures. Never execute mysql or SSH.
        harness = shared.RemoteOwnershipTests()
        for options, exit_count, queries in (({}, 1, 1), ({'existing': True}, 0, 0),
                ({'sql_error': True}, 1, 1), ({'timeout': True}, 0, 1),
                ({'setup_failure': 3}, 0, 0)):
            fake = shared.FakeSocket(**options)
            reply = harness.execute(fake, query=driver.QUERY)
            self.assertTrue(fake.closed)
            self.assertEqual(fake.sent.count('exit'), exit_count)
            self.assertEqual(len(fake.queries), queries)
            if queries: self.assertEqual(fake.queries, [driver.QUERY])
            self.assertNotIn('SECRET_SENTINEL', json.dumps(reply))
            if not options: self.assertTrue(reply['console_logged_out'])

    def test_current_offline_guards_and_credentials_cleared_on_errors(self):
        expected = driver.offline.expected_offline(34, 33, 0)
        args = SimpleNamespace(expected_offline_epoch=34, expected_close_epoch=33,
                               expected_retry=0, setup_doc=Path('/never-read'))
        for failure in (None, driver.transport.transport_failure('ssh_timeout')):
            credentials = dict(shared.CREDENTIALS)
            result = {}
            with patch.object(driver, 'source_fingerprints', return_value={'test': 'hash'}), \
                 patch.object(driver.offline, 'offline_state', return_value=copy.deepcopy(expected)) as state, \
                 patch.object(driver.prior, 'load_credentials', return_value=credentials), \
                 patch.object(driver, 'run_console', side_effect=failure,
                              return_value=driver.parse_rows(rows())) as console:
                if failure:
                    with self.assertRaises(driver.transport.ConsoleFailure): driver.run(result, args, {'test': 'hash'})
                    self.assertIsNone(result['console_logged_out'])
                    self.assertNotIn('status', result)
                else:
                    driver.run(result, args, {'test': 'hash'})
                    self.assertEqual(result['status'], 'configuration_observed')
                self.assertEqual(credentials, {})
                self.assertEqual(state.call_count, 3)
                self.assertEqual(console.call_count, 1)
                self.assertEqual(result['offline_after'], expected)
        for key, changed in (('epoch', 35), ('retry', 1), ('world', {}),
                             ('transport', {'last_close': {'epoch': 32, 'complete': True}})):
            value = dict(expected, **{key: changed})
            with patch.object(driver, 'source_fingerprints', return_value={}), \
                 patch.object(driver.offline, 'offline_state', return_value=value), \
                 patch.object(driver, 'run_console') as console:
                with self.assertRaises(ValueError): driver.run({}, args, {})
                console.assert_not_called()


def dict_row(index):
    row = rows()[4]
    row[1] = index
    return row


if __name__ == '__main__':
    unittest.main()
