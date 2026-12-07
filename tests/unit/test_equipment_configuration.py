"""T387 synthetic/offline only: no SQL, credentials, HTTP or real processes."""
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

import check_equipment_configuration as driver
import test_starter_reward_save_driver as shared


def rows():
    # Independent synthetic fixture, never live database observations.
    items = [[3870, key, 1, 0, level, 0, 0, 23, 6, 0, 0, 6, 0, 0, 0, 2, 0, 0, 0]
             for key, level in ((5910, 5), (6162, 102), (9004, 140))]
    return items + [[3871, 0, 201318434] + [0] * 16, [3872, 3, 1] + [0] * 16]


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

    def test_complete_result_preserves_actual_differences_and_sorts(self):
        baseline = driver.parse_rows(rows())
        self.assertTrue(baseline['matches_static_expectation'])
        self.assertEqual(baseline['differences'], [])
        actual = rows()
        actual[0][4] = 6
        actual[3][2] = 2**32 - 1
        value = driver.parse_rows(list(reversed(actual)))
        self.assertEqual(value['schema_version'], 1)
        self.assertEqual(value['profile'], driver.PROFILE)
        self.assertEqual(value['hero'], {'type': 0, 'equip_able': 2**32 - 1})
        self.assertEqual(value['items'][0], dict(zip(driver.ITEM_FIELDS, actual[0][1:])))
        self.assertEqual([i['idx'] for i in value['items']], list(driver.ITEMS))
        self.assertFalse(value['matches_static_expectation'])
        self.assertEqual(value['differences'], [
            dict(record='hero0', field='equip_able', expected=201318434, actual=2**32-1),
            dict(record='item5910', field='require_level', expected=5, actual=6)])
        self.assertNotIn('eligible', value)

    def test_reject_null_omission_duplicate_padding_identity_and_count(self):
        mutations = [lambda r: r.pop(0), lambda r: r.pop(3), lambda r: r.append(r[1]),
            lambda r: r.__setitem__(2, r[1]), lambda r: r.__setitem__(4, r[3]),
            lambda r: r[3].__setitem__(1, 1), lambda r: r[0].__setitem__(1, 5911),
            lambda r: r[3].__setitem__(3, 1), lambda r: r[-1].__setitem__(3, 1),
            lambda r: r[-1].__setitem__(1, 4), lambda r: r[-1].__setitem__(2, 2),
            lambda r: r[1].__setitem__(0, 9999), lambda r: r[1].pop()]
        for mutation in mutations:
            value = rows(); mutation(value)
            with self.subTest(value=value), self.assertRaises(ValueError):
                driver.parse_rows(value)
        for invalid in (None, -1, True, 1.0, '1', 2**32):
            for ri in range(5):
                value = rows(); value[ri][2] = invalid
                with self.subTest(invalid=invalid, ri=ri), self.assertRaises(ValueError):
                    driver.parse_rows(value)
        for invalid in (None, (), {}, [], [tuple(row) for row in rows()]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                driver.parse_rows(invalid)

    def test_all_observed_fields_require_strict_u32_without_truncation(self):
        for ri, indexes in ((0, range(2, driver.WIDTH)), (3, (2,))):
            for index in indexes:
                for endpoint in (0, 2**32 - 1):
                    value = rows(); value[ri][index] = endpoint
                    driver.parse_rows(value)
                for invalid in (-1, 2**32, None, True, '0', 0.0):
                    value = rows(); value[ri][index] = invalid
                    with self.subTest(ri=ri, index=index, invalid=invalid), self.assertRaises(ValueError):
                        driver.parse_rows(value)

    def test_single_fixed_readonly_statement_and_cli_refuses_sql(self):
        sql = driver.QUERY
        self.assertEqual(sql.count(';'), 1)
        self.assertFalse(re.search(r'\b(INSERT|UPDATE|DELETE|REPLACE|DROP|ALTER|CREATE|INTO|OUTFILE|LOAD|CALL|SET)\b', sql, re.I))
        self.assertEqual(set(re.findall(r'S_Data\.(\w+)', sql)), {'s_hero', 's_item'})
        for field in (*driver.HERO_FIELDS, *driver.ITEM_FIELDS):
            self.assertIn('COALESCE(' + field + ',-1)', sql)
        self.assertEqual(sql.count('idx IN (5910,6162,9004)'), 2)
        self.assertEqual(sql.count('WHERE type=0'), 2)
        self.assertEqual(sql.count('LIMIT 2'), 2)
        self.assertEqual(sql.count('LIMIT 4'), 2)
        for argv in ([], ['--query', 'DELETE FROM anything'], ['--item', '5911'],
                     ['--hero-type', '1'], ['--execute-fixed-query'],
                     ['--print-source-digest', '--expected-retry', '0'],
                     ['--print-source-digest', '--gateway-pid=0'],
                     ['--print-source-digest', '--print-source-digest']):
            with patch('sys.stdout', io.StringIO()) as out:
                self.assertEqual(driver.main(argv), 1)
            self.assertNotIn('DELETE', out.getvalue())

    def test_adapter_uses_stdin_fixed_query_and_redacts_failures(self):
        reply = dict(read_only=True, console_logged_out=True, npc_columns=[], tabular_rows=rows())
        with patch.object(driver.subprocess, 'run', return_value=SimpleNamespace(
                returncode=0, stdout=json.dumps(reply))) as call:
            self.assertEqual(driver.run_console(dict(shared.CREDENTIALS)), driver.parse_rows(rows()))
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

    def test_malformed_replies_are_bounded_and_redacted(self):
        good = dict(read_only=True, console_logged_out=True, npc_columns=[], tabular_rows=rows())
        bad_rows = rows(); bad_rows[0][4] = None
        replies = [json.dumps(dict(good, tabular_rows=bad_rows)),
                   json.dumps(dict(good, console_logged_out=False)),
                   json.dumps(dict(good, unexpected='SECRET_SENTINEL')),
                   '{"read_only":true,"read_only":true}',
                   'SECRET_SENTINEL' * 3000, 'SECRET_SENTINEL']
        for reply in replies:
            with patch.object(driver.subprocess, 'run', return_value=SimpleNamespace(
                    returncode=0, stdout=reply)), self.assertRaises(driver.transport.ConsoleFailure) as caught:
                driver.run_console(dict(shared.CREDENTIALS))
            self.assertNotIn('SECRET_SENTINEL', str(caught.exception))

    def test_current_offline_guards_and_credentials_cleared_on_errors(self):
        expected = driver.offline.expected_offline(48, 47, 0)
        args = SimpleNamespace(expected_offline_epoch=48, expected_close_epoch=47,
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
        for key, changed in (('epoch', 45), ('retry', 1), ('world', {}),
                             ('transport', {'last_close': {'epoch': 42, 'complete': True}})):
            value = dict(expected, **{key: changed})
            with patch.object(driver, 'source_fingerprints', return_value={}), \
                 patch.object(driver.offline, 'offline_state', return_value=value), \
                 patch.object(driver, 'run_console') as console:
                with self.assertRaises(ValueError): driver.run({}, args, {})
                console.assert_not_called()

    def test_source_drift_stops_before_credentials_or_console(self):
        args = SimpleNamespace(expected_offline_epoch=48, expected_close_epoch=47,
                               expected_retry=0, setup_doc=Path('/never-read'))
        with patch.object(driver, 'source_fingerprints', return_value={'new': 'hash'}), \
             patch.object(driver.prior, 'load_credentials') as credentials, \
             patch.object(driver, 'run_console') as console:
            with self.assertRaises(ValueError):
                driver.run({}, args, {'old': 'hash'})
            credentials.assert_not_called()
            console.assert_not_called()

    def test_source_or_offline_drift_at_each_later_guard_fails_closed(self):
        expected = driver.offline.expected_offline(48, 47, 0)
        args = SimpleNamespace(expected_offline_epoch=48, expected_close_epoch=47,
                               expected_retry=0, setup_doc=Path('/never-read'))
        for guard in ('source', 'offline'):
            for stage in (1, 2):
                sources = [{'stable': 'hash'} for _ in range(3)]
                states = [copy.deepcopy(expected) for _ in range(3)]
                if guard == 'source': sources[stage] = {'changed': 'hash'}
                else: states[stage]['epoch'] = 49
                credentials = dict(shared.CREDENTIALS)
                result = {}
                with patch.object(driver, 'source_fingerprints', side_effect=sources), \
                     patch.object(driver.offline, 'offline_state', side_effect=states), \
                     patch.object(driver.prior, 'load_credentials', return_value=credentials), \
                     patch.object(driver, 'run_console', return_value=driver.parse_rows(rows())) as console:
                    with self.subTest(guard=guard, stage=stage), self.assertRaises(ValueError):
                        driver.run(result, args, {'stable': 'hash'})
                    self.assertEqual(console.call_count, 0 if stage == 1 else 1)
                    self.assertEqual(credentials, {})
                    self.assertNotIn('status', result)


if __name__ == '__main__':
    unittest.main()
