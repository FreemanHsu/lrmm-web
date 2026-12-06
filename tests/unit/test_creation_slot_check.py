"""T167 pure fixtures/mocks only: no HTTP, config, credentials or live console."""
import contextlib
import ast
import copy
import io
import json
import re
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_creation_slot as check
from check_inventory_save import REMOTE
sys.path.pop(0)
REAL_OFFLINE_STATE = check.offline_state


def tables():
    return [{'ordinal': 1, 'name': table} for table, _, _ in check.TABLES]


def metadata():
    return [{'ordinal': ordinal, 'name': f'{table}__{column}__int'}
            for table, owner, slot in check.TABLES
            for ordinal, column in enumerate((owner, slot), 1)]


def offline(epoch=4):
    return dict(mode='standalone', phase='offline', connected=False, ready=False, epoch=epoch)


class CreationSlotTests(unittest.TestCase):
    def setUp(self):
        self.sources = {'safe.py': 'fixed'}
        self.result = {'slot_empty': False, 'console_logged_out': False}
        self.credentials = dict(system_user='secret-user', system_password='secret-password',
                                db_user='secret-db', db_password='secret-db-password')
        self.responses = [dict(read_only=True, console_logged_out=True, npc_columns=tables()),
                          dict(read_only=True, console_logged_out=True, npc_columns=metadata()),
                          dict(read_only=True, console_logged_out=True,
                               tabular_rows=[[marker, 0] for marker in range(701, 707)])]
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.fingerprints = self.stack.enter_context(patch.object(check, 'source_fingerprints', return_value=self.sources))
        self.state = self.stack.enter_context(patch.object(check, 'offline_state', return_value=offline()))
        self.load = self.stack.enter_context(patch.object(check, 'load_credentials', return_value=self.credentials))
        self.console = self.stack.enter_context(patch.object(check, 'run_console', side_effect=self.responses))

    def inspect(self):
        check.inspect_slot(self.result, self.sources, Path('not-a-real-setup-document'))

    def test_fixed_sql_owner_case_and_only_select(self):
        expected = (
            'SELECT 701,COUNT(*) FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=1;',
            'SELECT 702,COUNT(*) FROM gamedata.u_guildmember WHERE HeroIdx=1 AND HeroOrder=1;',
            'SELECT 703,COUNT(*) FROM gamedata.u_item WHERE id_idx=1 AND hero_order=1;',
            'SELECT 704,COUNT(*) FROM gamedata.u_hench_1 WHERE id_idx=1 AND hero_order=1;',
            'SELECT 705,COUNT(*) FROM gamedata.u_hero_quest WHERE id_idx=1 AND hero_order=1;',
            'SELECT 706,COUNT(*) FROM gamedata.u_HeroSkill WHERE heroIndex=1 AND heroSocketNum=1;',
        )
        self.assertEqual(check.COUNT_QUERIES, expected)
        self.assertIn("SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_NAME)", check.TABLE_QUERY)
        self.assertIn('FROM information_schema.TABLES', check.TABLE_QUERY)
        self.assertTrue(check.TABLE_QUERY.endswith('LIMIT 7;'))
        self.assertTrue(check.SCHEMA_QUERY.endswith('LIMIT 13;'))
        for query in (check.TABLE_QUERY, check.SCHEMA_QUERY):
            self.assertIn("BINARY TABLE_SCHEMA='gamedata'", query)
            self.assertNotIn('JOIN', query)
            self.assertTrue(query.startswith('SELECT '))
            self.assertEqual(query.count(';'), 1)
            self.assertLess(len(query), 800)
        for table, owner, slot in check.TABLES:
            self.assertIn(f"'{table}'", check.TABLE_QUERY)
            self.assertIn(f"BINARY TABLE_NAME='{table}' AND BINARY COLUMN_NAME IN ('{owner}','{slot}')",
                          check.SCHEMA_QUERY)

    def test_tables_require_six_exact_unique_base_table_proofs(self):
        self.assertEqual(check.validate_tables(tables()), sorted(t for t, _, _ in check.TABLES))
        variants = [None, {}, [], tables()[:-1], tables() + [tables()[0]]]
        for value in (0, True, '1', 2, -1, None):
            rows = tables(); rows[0]['ordinal'] = value; variants.append(rows)
        for value in ('u_heroskill', 'u_other', 'gamedata.u_hero', '', None, []):
            rows = tables(); rows[0]['name'] = value; variants.append(rows)
        rows = tables(); rows[1] = rows[0]; variants.append(rows)
        rows = tables(); rows[0]['extra'] = 1; variants.append(rows)
        for rows in variants:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                check.validate_tables(rows)

    def test_existing_console_parser_preserves_table_identity_and_view_failure(self):
        # Evaluate only the existing helper's pure parser expression, never REMOTE.
        parser = next(node.value for node in ast.walk(ast.parse(REMOTE))
                      if isinstance(node, ast.Assign) and any(
                          isinstance(target, ast.Name) and target.id == 'npc_columns'
                          for target in node.targets))
        code = compile(ast.Expression(parser), '<isolated metadata parser>', 'eval')
        output = '\n'.join(f"1\tNPC_COL_{table}" for table, _, _ in check.TABLES)
        parsed = eval(code, {'re': re, 'output': output})
        self.assertEqual(check.validate_tables(parsed), sorted(t for t, _, _ in check.TABLES))
        for bad in (output.replace('1\t', '0\t', 1), '\n'.join(output.splitlines()[:-1])):
            with self.assertRaises(ValueError):
                check.validate_tables(eval(code, {'re': re, 'output': bad}))

    def test_schema_accepts_only_complete_integer_owner_metadata(self):
        self.assertEqual(len(check.validate_schema(metadata())), 12)
        for dtype in check.INTEGER_TYPES:
            rows = metadata()
            rows[0]['name'] = rows[0]['name'].removesuffix('int') + dtype
            self.assertEqual(len(check.validate_schema(rows)), 12)

    def test_schema_missing_duplicate_unknown_case_and_type_fail(self):
        variants = [metadata()[:-1], metadata() + [metadata()[0]]]
        for name in ('u_hero__id_idx__varchar', 'u_heroskill__heroIndex__int',
                     'u_hero__ID_IDX__int', 'u_other__id_idx__int', 'bad',
                     'u_hero__id_idx__int__extra'):
            rows = metadata(); rows[0]['name'] = name; variants.append(rows)
        rows = metadata(); rows[1] = rows[0]; variants.append(rows)
        for rows in variants:
            with self.subTest(rows=rows[:1]), self.assertRaises(ValueError):
                check.validate_schema(rows)

    def test_schema_ordinals_are_strict_and_distinct_per_table(self):
        for ordinal in (True, 0, -1, '1', 2 ** 32):
            rows = metadata(); rows[0]['ordinal'] = ordinal
            with self.assertRaises(ValueError): check.validate_schema(rows)
        rows = metadata(); rows[1]['ordinal'] = rows[0]['ordinal']
        with self.assertRaises(ValueError): check.validate_schema(rows)

    def test_counts_cannot_coerce_missing_or_duplicate_into_empty(self):
        good = [[marker, 0] for marker in range(701, 707)]
        self.assertTrue(all(value == 0 for value in check.validate_counts(good).values()))
        variants = [[], good[:-1], good + [[707, 0]], [good[0]] * 6]
        for replacement in ([True, 0], [701, True], [701, -1], [701, '0'], [701, 2 ** 64],
                            [700, 0], [707, 0], [701, 0, 0], None):
            rows = copy.deepcopy(good); rows[0] = replacement; variants.append(rows)
        for rows in variants:
            with self.assertRaises(ValueError): check.validate_counts(rows)

    def test_strict_offline(self):
        self.assertEqual(check.require_offline(offline()), offline())
        for key, value in [('epoch', True), ('epoch', -1), ('epoch', '4'), ('ready', 0),
                           ('connected', 0), ('phase', 'online'), ('mode', 'replay')]:
            state = offline(); state[key] = value
            with self.assertRaises(ValueError): check.require_offline(state)

    def test_all_zero_is_sample_only_and_credentials_cleared(self):
        self.inspect()
        self.assertEqual(self.result['status'], 'slot_empty')
        self.assertTrue(self.result['slot_empty'])
        self.assertEqual(self.credentials, {})
        self.assertEqual(self.state.call_count, 4)
        payloads = [call.args[0] for call in self.console.call_args_list]
        self.assertEqual([p['query'] for p in payloads], [check.TABLE_QUERY, check.SCHEMA_QUERY, ' '.join(check.COUNT_QUERIES)])
        self.assertTrue(all(p['logout_existing'] is True and 'operation' not in p for p in payloads))
        self.assertNotIn('secret-', json.dumps(self.result))

    def test_any_table_residue_is_not_empty(self):
        for index in range(6):
            self.responses[2]['tabular_rows'] = [[marker, int(marker == 701 + index)] for marker in range(701, 707)]
            self.console.side_effect = copy.deepcopy(self.responses)
            self.inspect()
            self.assertEqual(self.result['status'], 'residue_present')
            self.assertFalse(self.result['slot_empty'])

    def test_schema_failure_never_queries_counts(self):
        self.responses[1]['npc_columns'].pop()
        with self.assertRaises(ValueError): self.inspect()
        self.assertEqual(self.console.call_count, 2)
        self.assertEqual(self.credentials, {})

    def test_view_missing_or_wrong_case_table_prevents_columns_and_counts(self):
        variants = [tables()[:-1], [], None]
        for key, value in [('ordinal', 0), ('name', 'u_heroskill')]:
            rows = tables(); rows[0][key] = value; variants.append(rows)
        for rows in variants:
            self.console.reset_mock()
            self.result = {'slot_empty': False, 'console_logged_out': False}
            response = dict(read_only=True, console_logged_out=True, npc_columns=rows)
            self.console.side_effect = [response]
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count, 1)
            self.assertFalse(self.result['slot_empty'])
            self.assertEqual(self.result['schema_step'], 'base_tables')

    def test_each_console_failure_stops_later_io_and_resets_logout_proof(self):
        for index, step in enumerate(('base_tables', 'owner_columns', 'owner_columns')):
            with self.subTest(index=index):
                self.console.reset_mock()
                self.result = {'slot_empty': False, 'console_logged_out': False}
                self.credentials.update(system_password='secret-password')
                self.console.side_effect = copy.deepcopy(self.responses[:index]) + [RuntimeError('secret-password')]
                with self.assertRaises(RuntimeError): self.inspect()
                self.assertEqual(self.console.call_count, index + 1)
                self.assertFalse(self.result['slot_empty'])
                self.assertFalse(self.result['console_logged_out'])
                self.assertEqual(self.result['schema_step'], step)
                self.assertEqual(self.result['inspection_stage'], 'counts_read' if index == 2 else 'schema_read')
                self.assertEqual(self.credentials, {})

    def test_each_later_offline_sample_rejects_epoch_or_online_or_exception(self):
        for index in (1, 2, 3):
            for bad in (offline(5), dict(offline(), phase='online'), RuntimeError('secret-password')):
                self.console.reset_mock()
                self.result = {'slot_empty': False, 'console_logged_out': False}
                self.console.side_effect = copy.deepcopy(self.responses)
                self.state.side_effect = [offline()] * index + [bad]
                with self.assertRaises((ValueError, RuntimeError)): self.inspect()
                self.assertEqual(self.console.call_count, index)
                self.assertFalse(self.result['slot_empty'])
                self.assertEqual(self.credentials, {})

    def test_source_drift_after_every_external_stage_stops_next_io(self):
        # Order: state, credentials, tables, state, columns, state, counts, state.
        for drift_at in range(8):
            events = []
            self.result = {'slot_empty': False, 'console_logged_out': False}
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
            self.assertFalse(self.result['slot_empty'])
            if drift_at >= 1:
                self.assertEqual(self.credentials, {})

    def test_online_first_sample_touches_no_credentials_or_console(self):
        self.state.return_value = dict(offline(), phase='online')
        with self.assertRaises(ValueError): self.inspect()
        self.load.assert_not_called(); self.console.assert_not_called()

    def test_epoch_change_before_counts_prevents_count_query(self):
        self.state.side_effect = [offline(), offline(), offline(5)]
        with self.assertRaises(ValueError): self.inspect()
        self.assertEqual(self.console.call_count, 2)

    def test_epoch_change_after_counts_never_marks_empty(self):
        self.state.side_effect = [offline(), offline(), offline(), offline(5)]
        with self.assertRaises(ValueError): self.inspect()
        self.assertFalse(self.result['slot_empty'])

    def test_source_drift_before_first_io_refuses(self):
        self.fingerprints.return_value = {'safe.py': 'changed'}
        with self.assertRaises(ValueError): self.inspect()
        self.state.assert_not_called(); self.load.assert_not_called(); self.console.assert_not_called()

    def test_source_drift_during_metadata_or_state_refuses_counts(self):
        def change_sources(*args):
            self.fingerprints.return_value = {'safe.py': 'changed'}
            return self.responses[0]
        self.console.side_effect = change_sources
        with self.assertRaises(ValueError): self.inspect()
        self.assertEqual(self.console.call_count, 1)

    def test_source_drift_during_second_state_sample_refuses_counts(self):
        calls = []
        def sample():
            calls.append(1)
            if len(calls) == 2:
                self.fingerprints.return_value = {'safe.py': 'changed'}
            return offline()
        self.state.side_effect = sample
        with self.assertRaises(ValueError): self.inspect()
        self.assertEqual(self.console.call_count, 1)

    def test_console_read_only_logout_flags_must_be_exact_true(self):
        for index in (0, 1, 2):
            for key in ('read_only', 'console_logged_out'):
                self.console.reset_mock()
                self.result = {'slot_empty': False, 'console_logged_out': False}
                responses = copy.deepcopy(self.responses); responses[index][key] = 1
                self.console.side_effect = responses
                with self.assertRaises(ValueError): self.inspect()
                self.assertEqual(self.console.call_count, index + 1)
                self.assertFalse(self.result['slot_empty'])
                self.assertFalse(self.result['console_logged_out'])

    def test_history_is_fixed_hashed_archive_not_current_fact(self):
        data = check.HISTORY.read_bytes()
        result = check.validate_history(data)
        self.assertEqual(result['historical_occupied_slots'], [0])
        self.assertFalse(result['current_evidence'])
        with self.assertRaises(ValueError): check.validate_history(data + b' ')

    def test_cli_rejects_arbitrary_targets_query_host_and_abbreviations(self):
        for option in ('--uid', '--slot', '--query', '--host', '--report', '--exclusive'):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                check.argument_parser().parse_args([option, '1'])

    def test_missing_optins_and_mixed_digest_mode_never_access_services(self):
        for args in ([], ['--read-only'], ['--exclusive-root-lease'],
                     ['--print-source-digest', '--read-only']):
            with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(check.main(args), 1)
        self.state.assert_not_called(); self.load.assert_not_called(); self.console.assert_not_called()

    def test_output_must_be_new_var_json_without_symlinks(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(check, 'ROOT', Path(directory).resolve()):
            root = Path(directory).resolve(); (root / 'var').mkdir()
            good = root / 'var/new.json'
            self.assertEqual(check.validate_output(good), good)
            good.write_text('keep')
            (root / 'var/link.json').symlink_to(root / 'var/missing.json')
            for bad in (good, root / 'outside.json', root / 'var/new.txt', root / 'var/link.json'):
                with self.assertRaises(ValueError): check.validate_output(bad)
            self.assertEqual(good.read_text(), 'keep')

    def test_mocked_main_suppresses_secret_exceptions(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(check, 'ROOT', Path(directory).resolve()), \
                patch.object(check, 'validate_history', return_value={'current_evidence': False}):
            output = Path(directory).resolve() / 'var/report.json'
            args = ['--exclusive-root-lease', '--read-only', '--setup-doc', 'unused',
                    '--source-digest', check.source_digest(self.sources), '--output', str(output)]
            self.console.side_effect = RuntimeError('secret-password raw sensitive SQL failure')
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream): self.assertEqual(check.main(args), 1)
            report = json.loads(output.read_text())
            self.assertEqual(report['error'], 'inspection_failed')
            self.assertFalse(report['creation_authorized'])
            self.assertFalse(report['lock_acquired'])
            self.assertNotIn('secret-', output.read_text() + stream.getvalue())

    def test_mocked_main_preserves_only_fixed_safe_failure_fields_at_each_read(self):
        message = ('secret-password; safe categories: TypeError,OSError; sql_codes=1054,1146; '
                   'stage=query; raw secret-db-password')
        for index in (0, 1, 2):
            with tempfile.TemporaryDirectory() as directory, \
                    patch.object(check, 'ROOT', Path(directory).resolve()), \
                    patch.object(check, 'validate_history', return_value={'current_evidence': False}):
                output = Path(directory).resolve() / 'var/report.json'
                args = ['--exclusive-root-lease', '--read-only', '--setup-doc', 'unused',
                        '--source-digest', check.source_digest(self.sources), '--output', str(output)]
                self.console.side_effect = copy.deepcopy(self.responses[:index]) + [RuntimeError(message)]
                stream = io.StringIO()
                with contextlib.redirect_stdout(stream): self.assertEqual(check.main(args), 1)
                report = json.loads(output.read_text())
                self.assertEqual(report['console_failure_stage'], 'query')
                self.assertEqual(report['sql_error_codes'], '1054,1146')
                self.assertEqual(report['console_error_categories'], 'TypeError,OSError')
                self.assertEqual(report['inspection_stage'], 'counts_read' if index == 2 else 'schema_read')
                self.assertEqual(report['schema_step'], 'base_tables' if index == 0 else 'owner_columns')
                self.assertFalse(report['slot_empty'])
                self.assertFalse(report['console_logged_out'])
                self.assertNotIn('secret-', output.read_text() + stream.getvalue())

    def test_mocked_main_success_ignores_unrequested_console_fields(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(check, 'ROOT', Path(directory).resolve()), \
                patch.object(check, 'validate_history', return_value={'current_evidence': False}):
            output = Path(directory).resolve() / 'var/report.json'
            for response in self.responses:
                response['raw_output'] = 'secret-password'
            args = ['--exclusive-root-lease', '--read-only', '--setup-doc', 'unused',
                    '--source-digest', check.source_digest(self.sources), '--output', str(output)]
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream): self.assertEqual(check.main(args), 0)
            report = json.loads(output.read_text())
            self.assertEqual(report['status'], 'slot_empty')
            self.assertFalse(report['creation_authorized'])
            self.assertFalse(report['lock_acquired'])
            self.assertNotIn('secret-', output.read_text() + stream.getvalue())
            self.console.reset_mock()
            with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(check.main(args), 1)
            self.console.assert_not_called()

    def test_http_is_fixed_get_without_proxy_and_redirect_is_refused(self):
        response = Mock(status=200)
        response.geturl.return_value = check.STATE_URL
        response.read.return_value = json.dumps(offline()).encode()
        manager = Mock()
        manager.__enter__ = Mock(return_value=response)
        manager.__exit__ = Mock(return_value=False)
        opener = Mock()
        opener.open.return_value = manager
        with patch.object(check.urllib.request, 'build_opener', return_value=opener) as build:
            self.assertEqual(REAL_OFFLINE_STATE(), offline())
            request = opener.open.call_args.args[0]
            self.assertEqual(request.full_url, 'http://127.0.0.1:18800/api/state')
            self.assertEqual(request.get_method(), 'GET')
            self.assertEqual(request.header_items(), [])
            self.assertEqual(build.call_args.args[0].proxies, {})
            self.assertIsInstance(build.call_args.args[1], check.NoRedirect)
            response.geturl.return_value = 'http://127.0.0.1:18800/api/config'
            with self.assertRaises(ValueError): REAL_OFFLINE_STATE()
        with self.assertRaises(ValueError):
            check.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.invalid/')


if __name__ == '__main__':
    unittest.main()
