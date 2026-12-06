"""T187 pure mocks: no live HTTP/config/SSH/SQL, credentials or original assets."""
import ast
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import shlex
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_creation_profile_values as check
from check_inventory_save import REMOTE
sys.path.pop(0)
REAL_OFFLINE_STATE = check.offline_state
REAL_SOURCE_FINGERPRINTS = check.source_fingerprints


def offline(**updates):
    return dict(dict(mode='standalone', phase='offline', connected=False, ready=False,
                     epoch=4, retry=0, transport={'last_close': {'complete': True}}), **updates)


def response(rows):
    return dict(read_only=True, console_logged_out=True, tabular_rows=rows)


def group_rows(marker, fields):
    return [[marker, i, 1] + [0] * len(fields) for i in range(4)]


class CreationProfileValuesTests(unittest.TestCase):
    def setUp(self):
        self.sources = {'safe.py': 'fixed'}
        self.result = dict(status='running', profiles=[], console_logged_out=False)
        self.credentials = dict(system_user='secret-user', system_password='secret-password',
                                db_user='secret-db', db_password='secret-db-password')
        self.responses = [response([[187, 4]]), response(group_rows(1871, check.GROUP_A)),
                          response(group_rows(1872, check.GROUP_B))]
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.fingerprints = self.stack.enter_context(patch.object(check, 'source_fingerprints', return_value=self.sources))
        self.state = self.stack.enter_context(patch.object(check, 'offline_state', return_value=offline()))
        self.load = self.stack.enter_context(patch.object(check, 'load_credentials', return_value=self.credentials))
        self.console = self.stack.enter_context(patch.object(check, 'run_console', side_effect=self.responses))

    def inspect(self):
        check.inspect_values(self.result, self.sources, Path('never-read-setup'))

    def test_fixed_queries_exact_numeric_fields_and_shell_length(self):
        self.assertEqual(check.COUNT_QUERY,
            "SELECT 187,COUNT(*) FROM S_Data.s_hero WHERE BINARY type IN ('0','1','2','3');")
        for marker, fields, query in ((1871, check.GROUP_A, check.GROUP_A_QUERY),
                                       (1872, check.GROUP_B, check.GROUP_B_QUERY)):
            # Independent full reconstruction checks every emitted field, delimiter,
            # format restriction, CAST, scope and fixed bound, never executes SQL.
            concat = ",':',".join(fields) + ",'='"
            casts = ','.join(f'CAST({f} AS UNSIGNED)' for f in fields)
            expected = (f"SELECT {marker},CAST(type AS UNSIGNED),COALESCE(CONCAT({concat}) REGEXP BINARY "
                        f"'^[0-9]{{1,10}}(:[0-9]{{1,10}}){{{len(fields)-1}}}=$',0),{casts} "
                        "FROM S_Data.s_hero WHERE BINARY type IN ('0','1','2','3') "
                        "ORDER BY BINARY type LIMIT 5;")
            self.assertEqual(query, expected)
        for query in check.QUERIES:
            self.assertLess(len(shlex.quote(query)), 1000)
            self.assertEqual(query.count(';'), 1)
            for forbidden in ('SELECT *', 'JOIN', 'u_hero', 'account', 'name', 'INSERT', 'UPDATE', 'DELETE'):
                self.assertNotIn(forbidden, query)

    def test_format_predicate_ascii_null_and_fixed_field_count_model(self):
        # Extract only the reviewed SQL regexp. Python bytes regex models ASCII
        # acceptance, not a claim that a particular live MySQL was exercised.
        for fields, query in ((check.GROUP_A, check.GROUP_A_QUERY), (check.GROUP_B, check.GROUP_B_QUERY)):
            pattern = re.search(r"REGEXP BINARY '([^']+)'", query)[1].encode()
            def flag(values):
                if any(value is None for value in values):
                    return 0  # SQL CONCAT(NULL, ...) -> NULL; COALESCE(...,0).
                return int(re.search(pattern, (':'.join(values) + '=').encode()) is not None)
            good = ['0'] * len(fields)
            self.assertEqual(flag(good), 1)
            for value in ('0', '0001', '4294967295', '9999999999'):
                self.assertEqual(flag([value] + good[1:]), 1)
            for index in range(len(fields)):
                for invalid in (None, '', ' 1', '1 ', '+1', '-1', '1.0', '1e2', '1\n',
                                '\n1', '１', '١', '0:0', '0=', '0\x00', '00000000000'):
                    values = good.copy(); values[index] = invalid
                    self.assertEqual(flag(values), 0, (index, invalid))
            self.assertEqual(flag(good[:-1]), 0)
            self.assertEqual(flag(good + ['0']), 0)

    def test_count_requires_exact_four_strict_integers(self):
        self.assertEqual(check.validate_count([[187, 4]]), 4)
        for rows in (None, {}, [], [[187, 4], [187, 4]], [[187, 4, 0]], [[187, 3]],
                     [[187, 5]], [[187, True]], [[187, '4']], [[True, 4]], [[188, 4]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError): check.validate_count(rows)

    def test_bad_count_prevents_both_value_queries(self):
        for count in (0, 3, 5, 100):
            self.console.reset_mock(); self.console.side_effect = [response([[187, count]])]
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count, 1)
            self.assertEqual(self.result['profiles'], [])
            self.assertEqual(self.credentials, {})

    def test_bounds_accept_zero_and_width_maximum_without_wrapping(self):
        self.assertEqual(check.FIELD_BITS, {
            'birth_zone_idx': 16, 'birth_zone_layernum': 8, 'speed_move': 8,
            'base_str': 16, 'base_dex': 16, 'base_aim': 16, 'base_luck': 16,
            'make_freepoint': 16, 'make_bonus_item0': 32, 'make_bonus_item1': 32,
            'make_bonus_item2': 32})
        for marker, fields in ((1871, check.GROUP_A), (1872, check.GROUP_B)):
            rows = group_rows(marker, fields)
            rows[0][3:] = [2 ** check.FIELD_BITS[f] - 1 for f in fields]
            profiles = check.validate_group(rows[::-1], marker, fields)
            self.assertEqual(profiles[0], dict(zip(fields, rows[0][3:])))
            for index, field in enumerate(fields):
                for invalid in (-1, 2 ** check.FIELD_BITS[field], 2 ** 64, True, '0', None):
                    bad = group_rows(marker, fields); bad[0][index + 3] = invalid
                    with self.subTest(field=field, invalid=invalid), self.assertRaises(ValueError):
                        check.validate_group(bad, marker, fields)

    def test_groups_reject_duplicates_missing_types_invalid_flags_and_lengths(self):
        for marker, fields in ((1871, check.GROUP_A), (1872, check.GROUP_B)):
            rows = group_rows(marker, fields)
            variants = [None, {}, [], rows[:3], rows + [rows[0]], rows[:3] + [rows[0]]]
            for index, value in ((0, marker + 1), (0, True), (1, 4), (1, -1), (1, True),
                                 (2, 0), (2, None), (2, True), (2, '1'), (2, 2)):
                bad = copy.deepcopy(rows); bad[0][index] = value; variants.append(bad)
            for bad_row in (rows[0][:-1], rows[0] + [0], tuple(rows[0])):
                variants.append([bad_row] + rows[1:])
            for bad in variants:
                with self.subTest(marker=marker, bad=bad), self.assertRaises(ValueError):
                    check.validate_group(bad, marker, fields)

    def test_invalid_provisional_cast_zero_never_becomes_real_value(self):
        for index in (1, 2):
            self.console.reset_mock()
            responses = copy.deepcopy(self.responses)
            responses[index]['tabular_rows'][0][2] = 0
            self.console.side_effect = responses
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count, index + 1)
            self.assertEqual(self.result['profiles'], [])

    def test_helper_parser_only_null_row_omission_fails_closed(self):
        parser = next(node.value for node in ast.walk(ast.parse(REMOTE))
                      if isinstance(node, ast.Assign) and any(
                          isinstance(target, ast.Name) and target.id == 'tabular_rows' for target in node.targets))
        code = compile(ast.Expression(parser), '<isolated numeric parser>', 'eval')
        rows = group_rows(1871, check.GROUP_A)
        output = '\n'.join('\t'.join(map(str, row)) for row in rows)
        parsed = eval(code, {'re': re, 'output': output})
        self.assertEqual(parsed, rows)
        self.assertEqual(set(check.validate_group(parsed, 1871, check.GROUP_A)), {0, 1, 2, 3})
        output = output.replace('1871\t0\t1\t0', '1871\t0\t0\tNULL', 1)
        parsed = eval(code, {'re': re, 'output': output})
        self.assertEqual(len(parsed), 3)
        with self.assertRaises(ValueError): check.validate_group(parsed, 1871, check.GROUP_A)

    def test_archived_schema_fixed_sha_all_thirty_ordinals_names_and_varchar(self):
        check.validate_schema_report()
        self.assertEqual(check.sha(check.SCHEMA_REPORT.read_bytes()), check.SCHEMA_REPORT_SHA256)
        report = json.loads(check.SCHEMA_REPORT.read_bytes())
        cases = []
        for key, value in [('status', 'not_found'), ('base_table_found', False), ('table', 'u_hero'),
                           ('schema_hypothesis', 'gamedata'), ('column_count', 29)]:
            bad = copy.deepcopy(report); bad[key] = value; cases.append(bad)
        for index in range(30):
            for key, value in [('ordinal', 0), ('column', 'wrong'), ('type', 'int')]:
                bad = copy.deepcopy(report); bad['schema'][index][key] = value; cases.append(bad)
        bad = copy.deepcopy(report); bad['schema'][0]['ordinal'] = True; cases.append(bad)
        for bad in cases:
            data = json.dumps(bad).encode()
            # First check real fixed hash rejection; then independently exercise
            # semantic checks with the mocked hash gate bypassed.
            with patch.object(Path, 'read_bytes', return_value=data):
                with self.assertRaises(ValueError): check.validate_schema_report()
                with patch.object(check, 'sha', return_value=check.SCHEMA_REPORT_SHA256):
                    with self.assertRaises(ValueError): check.validate_schema_report()

    def test_schema_preflight_refusal_prevents_all_external_io(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(check, 'validate_schema_report', side_effect=ValueError('secret')):
            code, output, path = self.run_main(Path(directory).resolve())
            self.assertEqual(code, 1); self.assertFalse(path.exists()); self.assertNotIn('secret', output)
        self.state.assert_not_called(); self.load.assert_not_called(); self.console.assert_not_called()

    def test_source_fingerprint_includes_fixed_report_tool_helper_gateway_web(self):
        sources = REAL_SOURCE_FINGERPRINTS()
        for name in ('tools/check_creation_profile_values.py', 'tools/check_inventory_save.py',
                     'docs/evidence/t185-creation-profile-schema-02.json', 'web/index.html'):
            self.assertIn(name, sources)
            self.assertRegex(sources[name], r'^[a-f0-9]{64}$')
        self.assertTrue(any(name.startswith('gateway/') for name in sources))
        self.assertTrue(any(name.startswith('web/') and name.endswith('.js') for name in sources))
        self.assertEqual(sources['docs/evidence/t185-creation-profile-schema-02.json'], check.SCHEMA_REPORT_SHA256)

    def test_success_three_queries_four_state_samples_and_no_partial_profiles(self):
        self.inspect()
        self.assertEqual(self.result['status'], 'values_observed')
        self.assertEqual(self.result['inspection_stage'], 'complete')
        self.assertEqual(len(self.result['profiles']), 4)
        self.assertTrue(self.result['console_logged_out'])
        self.assertEqual(self.state.call_count, 4)
        payloads = [c.args[0] for c in self.console.call_args_list]
        self.assertEqual([p['query'] for p in payloads], list(check.QUERIES))
        self.assertTrue(all(p['logout_existing'] is True and 'operation' not in p for p in payloads))
        self.assertEqual(self.credentials, {})
        self.assertNotIn('secret-', json.dumps(self.result))

    def test_failed_final_state_never_publishes_provisional_groups(self):
        self.state.side_effect = [offline(), offline(), offline(), offline(epoch=5)]
        with self.assertRaises(ValueError): self.inspect()
        self.assertEqual(self.result['profiles'], [])
        self.assertEqual(self.console.call_count, 3)
        self.assertEqual(self.credentials, {})

    def test_credential_load_failure_is_redacted_without_console_io(self):
        self.load.side_effect = RuntimeError('secret-password setup-content')
        with tempfile.TemporaryDirectory() as directory:
            code, output, path = self.run_main(Path(directory).resolve())
            self.assertEqual(code, 1)
            report = json.loads(path.read_text())
            self.assertEqual(report['profiles'], [])
            self.assertEqual(report['inspection_stage'], 'credentials_memory')
            self.assertNotIn('secret', output + path.read_text())
        self.console.assert_not_called()

    def test_each_execution_opt_in_is_required_before_external_io(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            parts = [['--exclusive-root-lease'], ['--read-only'], ['--setup-doc', 'never-read'],
                     ['--source-digest', check.source_digest(self.sources)],
                     ['--source-commit', '9fcd79a'], ['--output', str(root / 'var/new.json')]]
            for excluded in range(len(parts)):
                args = [arg for i, part in enumerate(parts) if i != excluded for arg in part]
                with patch.object(check, 'ROOT', root), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(check.main(args), 1)
        self.state.assert_not_called(); self.load.assert_not_called(); self.console.assert_not_called()

    def test_entire_last_close_is_retained_and_must_not_drift(self):
        before = offline(transport={'last_close': {'complete': True, 'epoch': 3, 'roles': ['manager']}})
        self.assertEqual(check.require_offline(before), before)
        for close in ({'complete': True, 'epoch': 4, 'roles': ['manager']},
                      {'complete': True, 'epoch': 3, 'roles': ['zone']},
                      {'complete': True}):
            self.console.reset_mock(); self.console.side_effect = copy.deepcopy(self.responses)
            self.state.side_effect = [before, offline(transport={'last_close': close})]
            self.result = dict(status='running', profiles=[], console_logged_out=False)
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count, 1)
        for close in ({'complete': True, 'raw_secret': 'secret'}, {'complete': True, 'epoch': True},
                      {'complete': True, 'roles': ['secret']}, {'complete': True, 'roles': 'zone'}):
            with self.assertRaises(ValueError): check.require_offline(offline(transport={'last_close': close}))

    def test_strict_offline_and_close_confirmation(self):
        self.assertEqual(check.require_offline(offline()), offline())
        for key, value in [('epoch', True), ('epoch', -1), ('epoch', 2 ** 32), ('retry', True),
                           ('retry', '0'), ('retry', -1), ('connected', 0), ('ready', 0),
                           ('mode', 'replay'), ('phase', 'online'), ('transport', {}),
                           ('transport', {'last_close': {'complete': 1}}), ('transport', None)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                check.require_offline(offline(**{key: value}))

    def test_bad_initial_state_prevents_credentials(self):
        self.state.return_value = offline(phase='online')
        with self.assertRaises(ValueError): self.inspect()
        self.load.assert_not_called(); self.console.assert_not_called()

    def test_epoch_retry_close_or_phase_changes_stop_without_retry(self):
        for index in (1, 2, 3):
            for bad in (offline(epoch=5), offline(retry=1), offline(phase='online'),
                        offline(transport={'last_close': {'complete': False}}), RuntimeError('secret-raw')):
                self.console.reset_mock()
                self.console.side_effect = copy.deepcopy(self.responses)
                self.state.side_effect = [offline()] * index + [bad]
                self.result = dict(status='running', console_logged_out=False)
                with self.assertRaises((ValueError, RuntimeError)): self.inspect()
                self.assertEqual(self.console.call_count, index)
                self.assertEqual(self.credentials, {})
                self.assertNotEqual(self.result['status'], 'values_observed')

    def test_console_exception_or_unconfirmed_logout_stops_later_io(self):
        for index in (0, 1, 2):
            for bad in (RuntimeError('secret-raw'), response(None),
                        dict(self.responses[index], console_logged_out=False),
                        dict(self.responses[index], read_only=False)):
                self.console.reset_mock()
                self.console.side_effect = copy.deepcopy(self.responses[:index]) + [bad]
                self.result = dict(status='running', console_logged_out=False)
                with self.assertRaises((ValueError, RuntimeError)): self.inspect()
                self.assertEqual(self.console.call_count, index + 1)
                self.assertEqual(self.credentials, {})
                self.assertNotEqual(self.result['status'], 'values_observed')
                if isinstance(bad, Exception) or not bad.get('console_logged_out') or not bad.get('read_only'):
                    self.assertFalse(self.result['console_logged_out'])

    def test_source_drift_at_each_external_stage_prevents_next_io(self):
        for drift_at in range(8):
            events = []
            self.result = dict(status='running', console_logged_out=False)
            self.fingerprints.return_value = self.sources
            self.credentials.update(system_password='secret-password')
            def external(value):
                events.append(1)
                if len(events) == drift_at + 1:
                    self.fingerprints.return_value = {'safe.py': 'changed'}
                return value
            responses = iter(copy.deepcopy(self.responses))
            self.state.side_effect = lambda: external(offline())
            self.load.side_effect = lambda _: external(self.credentials)
            self.console.side_effect = lambda _: external(next(responses))
            with self.subTest(drift_at=drift_at), self.assertRaises(ValueError): self.inspect()
            self.assertEqual(len(events), drift_at + 1)
            if drift_at >= 1: self.assertEqual(self.credentials, {})

    def test_source_drift_before_io(self):
        self.fingerprints.return_value = {'safe.py': 'changed'}
        with self.assertRaises(ValueError): self.inspect()
        self.state.assert_not_called(); self.load.assert_not_called(); self.console.assert_not_called()

    def test_cli_cannot_select_other_targets_or_dynamic_query(self):
        for option in ('--schema', '--table', '--query', '--host', '--uid', '--exclusive'):
            with self.assertRaises(ValueError): check.argument_parser().parse_args([option, 'secret-value'])
        for args in ([], ['--read-only'], ['--exclusive-root-lease'], ['--print-source-digest', '--read-only'],
                     ['--unknown', 'secret-value']):
            out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(check.main(args), 1)
            self.assertNotIn('secret', out.getvalue())
        self.state.assert_not_called(); self.load.assert_not_called(); self.console.assert_not_called()

    def test_digest_mode_is_offline(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(check.main(['--print-source-digest']), 0)
        self.assertEqual(out.getvalue().strip(), check.source_digest(self.sources))
        self.state.assert_not_called(); self.load.assert_not_called(); self.console.assert_not_called()

    def run_main(self, root, extra=()):
        path = root / 'var/report.json'
        argv = ['--exclusive-root-lease', '--read-only', '--setup-doc', 'never-read-setup',
                '--source-digest', check.source_digest(self.sources), '--source-commit', 'e545201',
                '--output', str(path), *extra]
        out = io.StringIO()
        with patch.object(check, 'ROOT', root), contextlib.redirect_stdout(out):
            code = check.main(argv)
        return code, out.getvalue(), path

    def test_main_saves_only_sanitized_values_query_hash_source_commit(self):
        for item in self.responses: item['raw_output'] = 'secret-password'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            code, output, path = self.run_main(root)
            self.assertEqual(code, 0)
            report = json.loads(path.read_text())
            self.assertEqual(report['status'], 'values_observed')
            self.assertEqual(report['source_commit_attested'], 'e545201')
            self.assertEqual(report['source_sha256_start'], report['source_sha256_end'])
            self.assertEqual([item['sha256'] for item in report['numeric_queries']],
                             [check.sha(q.encode()) for q in check.QUERIES])
            self.assertFalse(report['creation_authorized']); self.assertFalse(report['lock_acquired'])
            self.assertNotIn('secret', output + path.read_text())
            self.console.reset_mock()
            self.assertEqual(self.run_main(root)[0], 1)
            self.console.assert_not_called()

    def test_source_digest_or_commit_refusal_precedes_all_io(self):
        for extra in (['--source-digest', 'bad'], ['--source-commit', 'secret-value']):
            with tempfile.TemporaryDirectory() as directory:
                code, output, path = self.run_main(Path(directory).resolve(), extra)
                self.assertEqual(code, 1); self.assertFalse(path.exists())
                self.assertNotIn('secret', output)
        self.state.assert_not_called(); self.load.assert_not_called(); self.console.assert_not_called()

    def test_failure_report_keeps_only_fixed_error_class_and_stage(self):
        for index in (0, 1, 2):
            self.console.reset_mock()
            self.console.side_effect = copy.deepcopy(self.responses[:index]) + [RuntimeError(
                'secret-password; stage=query; sql_codes=secret-db; raw-secret')]
            with tempfile.TemporaryDirectory() as directory:
                code, output, path = self.run_main(Path(directory).resolve())
                self.assertEqual(code, 1)
                report = json.loads(path.read_text())
                self.assertEqual(report['error'], 'inspection_failed')
                self.assertEqual(report['error_type'], 'RuntimeError')
                self.assertEqual(report['console_failure_stage'], 'query')
                self.assertFalse(report['console_logged_out'])
                self.assertNotIn('secret', output + path.read_text())
                self.assertEqual(self.console.call_count, index + 1)

    def test_output_must_be_fresh_var_json_without_symlinks(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(check, 'ROOT', Path(directory).resolve()):
            root = Path(directory).resolve(); (root / 'var').mkdir()
            good = root / 'var/new.json'
            self.assertEqual(check.validate_output(good), good)
            good.write_text('keep')
            (root / 'var/link.json').symlink_to(root / 'var/missing.json')
            for path in (good, root / 'outside.json', root / 'var/new.txt', root / 'var/link.json'):
                with self.assertRaises(ValueError): check.validate_output(path)
            self.assertEqual(good.read_text(), 'keep')

    def test_total_deadline_fixed_and_restored_without_real_timer(self):
        with patch.object(check.signal, 'getitimer', return_value=(0.0, 0.0)), \
                patch.object(check.signal, 'getsignal', return_value='previous'), \
                patch.object(check.signal, 'signal') as handler, \
                patch.object(check.signal, 'setitimer') as timer:
            with check.total_deadline():
                with self.assertRaises(TimeoutError): handler.call_args.args[1](None, None)
            self.assertEqual(timer.call_args_list[0].args, (check.signal.ITIMER_REAL, 180))
            self.assertEqual(timer.call_args_list[-1].args, (check.signal.ITIMER_REAL, 0))
            self.assertEqual(handler.call_args_list[-1].args, (check.signal.SIGALRM, 'previous'))
        with patch.object(check.signal, 'getitimer', return_value=(2.0, 0.0)), \
                patch.object(check.signal, 'signal') as handler:
            with self.assertRaises(ValueError):
                with check.total_deadline(): pass
            handler.assert_not_called()

    def test_http_fixed_get_no_proxy_no_redirect_bounded_response(self):
        res = Mock(status=200); res.geturl.return_value = check.STATE_URL
        res.read.return_value = json.dumps(offline()).encode()
        manager = Mock(); manager.__enter__ = Mock(return_value=res); manager.__exit__ = Mock(return_value=False)
        opener = Mock(); opener.open.return_value = manager
        with patch.object(check.urllib.request, 'build_opener', return_value=opener) as build:
            self.assertEqual(REAL_OFFLINE_STATE(), offline())
            request = opener.open.call_args.args[0]
            self.assertEqual(request.full_url, 'http://127.0.0.1:18800/api/state')
            self.assertEqual(request.get_method(), 'GET')
            self.assertEqual(build.call_args.args[0].proxies, {})
            self.assertEqual(opener.open.call_args.kwargs, {'timeout': 5})
            self.assertEqual(res.read.call_args.args, (4 * 1024 * 1024 + 1,))
            res.geturl.return_value = 'http://127.0.0.1:18800/api/config'
            with self.assertRaises(ValueError): REAL_OFFLINE_STATE()
            res.geturl.return_value = check.STATE_URL; res.status = 500
            with self.assertRaises(ValueError): REAL_OFFLINE_STATE()
        with self.assertRaises(ValueError):
            check.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://other.invalid')


if __name__ == '__main__':
    unittest.main()
