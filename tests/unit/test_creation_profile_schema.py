"""T185 pure mocks: no live HTTP/config/SSH/SQL, credentials or original assets."""
import ast
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_creation_profile_schema as check
from check_inventory_save import REMOTE
sys.path.pop(0)
REAL_OFFLINE_STATE = check.offline_state


def offline(**updates):
    return dict(dict(mode='standalone', phase='offline', connected=False, ready=False,
                     epoch=4, retry=0, transport={'last_close': {'complete': True}}), **updates)


def response(rows):
    return dict(read_only=True, console_logged_out=True, npc_columns=rows)


def metadata(count=28):
    return [{'ordinal': i, 'name': f'column_{i}__int'} for i in range(1, count + 1)]


class CreationProfileSchemaTests(unittest.TestCase):
    def setUp(self):
        self.sources = {'safe.py': 'fixed'}
        self.result = dict(status='running', schema=[], console_logged_out=False)
        self.credentials = dict(system_user='secret-user', system_password='secret-password',
                                db_user='secret-db', db_password='secret-db-password')
        self.responses = [response([{'ordinal': 1, 'name': 'gamedata__s_hero'}]),
                          dict(read_only=True, console_logged_out=True, tabular_rows=[[185, 28]]),
                          response(metadata())]
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.fingerprints = self.stack.enter_context(patch.object(check, 'source_fingerprints', return_value=self.sources))
        self.state = self.stack.enter_context(patch.object(check, 'offline_state', return_value=offline()))
        self.load = self.stack.enter_context(patch.object(check, 'load_credentials', return_value=self.credentials))
        self.console = self.stack.enter_context(patch.object(check, 'run_console', side_effect=self.responses))

    def inspect(self):
        check.inspect_schema(self.result, self.sources, Path('never-read-setup'))

    def test_exact_three_short_metadata_queries(self):
        self.assertEqual(check.TABLE_QUERY,
            "SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_SCHEMA,'__',TABLE_NAME) "
            "FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' "
            "AND BINARY TABLE_NAME='s_hero' LIMIT 2;")
        self.assertEqual(check.COLUMN_COUNT_QUERY,
            "SELECT 185,COUNT(*) FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' "
            "AND BINARY TABLE_NAME='s_hero';")
        self.assertEqual(check.SCHEMA_QUERY,
            "SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',COLUMN_NAME,'__',DATA_TYPE) "
            "FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' "
            "AND BINARY TABLE_NAME='s_hero' ORDER BY ORDINAL_POSITION LIMIT 65;")
        for sql in (check.TABLE_QUERY, check.COLUMN_COUNT_QUERY, check.SCHEMA_QUERY):
            self.assertLess(len(sql), 300)
            self.assertEqual(sql.count(';'), 1)
            self.assertNotIn('SELECT *', sql)
            self.assertNotIn('JOIN', sql)
            self.assertNotIn('FROM gamedata', sql)

    def test_base_table_exact_identity_and_strict_type(self):
        self.assertTrue(check.validate_table(self.responses[0]['npc_columns']))
        variants = [None, {}, [{'ordinal': 1, 'name': 'gamedata__s_hero'}] * 2]
        for key, value in [('ordinal', 0), ('ordinal', True), ('ordinal', '1'), ('ordinal', 2),
                           ('name', 'other__s_hero'), ('name', 'gamedata__S_Hero'),
                           ('name', 'gamedata__u_hero'), ('name', 's_hero'), ('extra', 1)]:
            row = {'ordinal': 1, 'name': 'gamedata__s_hero'}; row[key] = value
            variants.append([row])
        for rows in variants:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                check.validate_table(rows)
        self.assertFalse(check.validate_table([]))

    def test_schema_accepts_bounded_sorted_unique_metadata(self):
        for count in (1, 28, 64):
            rows = metadata(count)
            self.assertEqual([r['ordinal'] for r in check.validate_schema(rows[::-1], count)], list(range(1, count + 1)))
        self.assertEqual(check.validate_schema([{'ordinal': 1, 'name': 'field__name__varchar'}], 1),
                         [{'ordinal': 1, 'column': 'field__name', 'type': 'varchar'}])

    def test_metadata_count_marker_and_range_are_strict(self):
        for count in (0, 1, 28, 64):
            self.assertEqual(check.validate_column_count([[185, count]]), count)
        for rows in (None, [], {}, [[185, 1], [185, 1]], [[184, 28]], [[185, True]],
                     [[True, 28]], [[185, '28']], [[185, -1]], [[185, 65]], [[185, 1, 2]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                check.validate_column_count(rows)

    def test_helper_omitted_tail_or_truncated_rows_fail_count_check(self):
        # The helper drops an unsupported trailing name; independent count
        # prevents those remaining contiguous ordinals being accepted as complete.
        parser = next(node.value for node in ast.walk(ast.parse(REMOTE))
                      if isinstance(node, ast.Assign) and any(
                          isinstance(target, ast.Name) and target.id == 'npc_columns' for target in node.targets))
        code = compile(ast.Expression(parser), '<isolated parser>', 'eval')
        rows = eval(code, {'re': re, 'output': '1\tNPC_COL_first__int\n2\tNPC_COL_末列__int\n'})
        self.assertEqual(len(rows), 1)
        with self.assertRaises(ValueError): check.validate_schema(rows, 2)
        self.responses[2]['npc_columns'] = metadata()[:-1]
        with self.assertRaises(ValueError): self.inspect()
        self.assertEqual(self.console.call_count, 3)
        self.assertNotEqual(self.result['status'], 'schema_observed')

    def test_invalid_or_missing_count_never_reads_columns(self):
        for rows in (None, [], [[185, 65]], [[186, 28]]):
            self.console.reset_mock()
            self.console.side_effect = [copy.deepcopy(self.responses[0]),
                dict(read_only=True, console_logged_out=True, tabular_rows=rows)]
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count, 2)

    def test_count_schema_disagreement_or_zero_table_columns_fails(self):
        for rows, count in ((metadata(28), 27), (metadata(28), 29), ([], 0), (metadata(1), True)):
            with self.assertRaises(ValueError): check.validate_schema(rows, count)

    def test_schema_rejects_overflow_gaps_duplicate_ordinals_names_and_unsafe_tokens(self):
        variants = [None, {}, [], metadata(65), metadata()[1:], metadata()[:-1] + [metadata()[0]]]
        for key, value in [('ordinal', True), ('ordinal', 0), ('ordinal', -1), ('ordinal', '1'),
                           ('ordinal', 65), ('name', 'field-name__int'), ('name', 'x__int(10)'),
                           ('name', 'x__'), ('name', '__int'), ('name', '汉字__int'),
                           ('name', 'x' * 65 + '__int'), ('name', 'field__int;SELECT'), ('extra', 1)]:
            rows = metadata(); rows[0][key] = value; variants.append(rows)
        rows = metadata(); rows[1]['ordinal'] = 1; variants.append(rows)
        rows = metadata(); rows[1]['name'] = rows[0]['name']; variants.append(rows)
        for rows in variants:
            with self.subTest(rows=rows), self.assertRaises(ValueError): check.validate_schema(rows, 28)

    def test_existing_helper_parser_only_is_exercised(self):
        parser = next(node.value for node in ast.walk(ast.parse(REMOTE))
                      if isinstance(node, ast.Assign) and any(
                          isinstance(target, ast.Name) and target.id == 'npc_columns' for target in node.targets))
        code = compile(ast.Expression(parser), '<isolated parser>', 'eval')
        rows = eval(code, {'re': re, 'output': '1\tNPC_COL_gamedata__s_hero\n'})
        self.assertTrue(check.validate_table(rows))
        rows = eval(code, {'re': re, 'output': '1\tNPC_COL_column_1__int\n2\tNPC_COL_column_2__varchar\n'})
        self.assertEqual(len(check.validate_schema(rows, 2)), 2)
        rows = eval(code, {'re': re, 'output': '0\tNPC_COL_gamedata__s_hero\n'})
        with self.assertRaises(ValueError): check.validate_table(rows)

    def test_success_only_three_queries_and_four_state_samples(self):
        self.inspect()
        self.assertEqual(self.result['status'], 'schema_observed')
        self.assertEqual(self.result['inspection_stage'], 'complete')
        self.assertEqual(len(self.result['schema']), 28)
        self.assertTrue(self.result['console_logged_out'])
        self.assertEqual(self.state.call_count, 4)
        payloads = [c.args[0] for c in self.console.call_args_list]
        self.assertEqual([p['query'] for p in payloads], [check.TABLE_QUERY, check.COLUMN_COUNT_QUERY, check.SCHEMA_QUERY])
        self.assertTrue(all(p['logout_existing'] is True and 'operation' not in p for p in payloads))
        self.assertEqual(self.credentials, {})
        self.assertNotIn('secret-', json.dumps(self.result))

    def test_missing_table_reports_not_found_and_does_not_search(self):
        self.console.side_effect = [response([])]
        self.inspect()
        self.assertEqual(self.result['status'], 'not_found')
        self.assertFalse(self.result['base_table_found'])
        self.assertEqual(self.result['schema'], [])
        self.assertEqual(self.console.call_count, 1)
        self.assertEqual(self.state.call_count, 2)
        self.assertEqual(self.credentials, {})

    def test_view_or_other_schema_prevents_second_query(self):
        for rows in ([{'ordinal': 0, 'name': 'gamedata__s_hero'}],
                     [{'ordinal': 1, 'name': 'other__s_hero'}]):
            self.console.reset_mock()
            self.console.side_effect = [response(rows)]
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count, 1)
            self.assertEqual(self.credentials, {})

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
                self.assertNotEqual(self.result['status'], 'schema_observed')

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
                self.assertNotEqual(self.result['status'], 'schema_observed')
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

    def test_main_saves_only_sanitized_schema_query_hash_source_commit(self):
        for item in self.responses: item['raw_output'] = 'secret-password'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            code, output, path = self.run_main(root)
            self.assertEqual(code, 0)
            report = json.loads(path.read_text())
            self.assertEqual(report['status'], 'schema_observed')
            self.assertEqual(report['source_commit_attested'], 'e545201')
            self.assertEqual(report['source_sha256_start'], report['source_sha256_end'])
            self.assertEqual([item['sha256'] for item in report['metadata_queries']],
                             [check.sha(q.encode()) for q in (check.TABLE_QUERY, check.COLUMN_COUNT_QUERY, check.SCHEMA_QUERY)])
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
