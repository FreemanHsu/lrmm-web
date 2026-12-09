"""T1006 pure offline checks; all credential, console and offline calls mocked."""
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_pet_stat_selected_save as m


def rows():
    return [[1, 0, resource, 0, slot, 12345 + slot, 750, 1, 1, 1, 1, 3]
            for slot, resource in enumerate(m.ACTIVE_RESOURCES)]


class ActiveRows(unittest.TestCase):
    def test_three_unique_slots_unordered_and_boundaries(self):
        table = rows()[::-1]
        table[0][5:7] = [0, 65535]
        got = m.inspect_active_vitals(table)
        self.assertEqual([x['slot'] for x in got], [0, 1, 2])
        self.assertEqual(got[2]['hp'], 0)
        self.assertEqual(got[2]['mp'], 65535)

    def test_missing_duplicate_extra_wrong_resource_and_counts(self):
        invalid = [[], rows()[:2], rows() + [rows()[0]], [rows()[0]] * 3]
        for col, value in ((0, 2), (1, 1), (2, 1318), (3, 1), (4, 3),
                           (7, 0), (8, 2), (9, 0), (10, 2), (11, 4)):
            table = rows(); table[1][col] = value; invalid.append(table)
        for table in invalid:
            with self.subTest(table=table), self.assertRaises(ValueError):
                m.inspect_active_vitals(table)

    def test_null_bool_float_string_width_range_rejected(self):
        for col in range(len(m.ACTIVE_COLUMNS)):
            for value in (None, True, 1.0, 'private-ticket', -1):
                table = rows(); table[0][col] = value
                with self.subTest(column=col, value=value), self.assertRaises(ValueError):
                    m.inspect_active_vitals(table)
        for col in (5, 6):
            table = rows(); table[0][col] = 65536
            with self.assertRaises(ValueError): m.inspect_active_vitals(table)
        for table in (tuple(rows()), [tuple(x) for x in rows()], [x[:-1] for x in rows()]):
            with self.assertRaises(ValueError): m.inspect_active_vitals(table)

    def test_fixed_query_scope_and_null_sentinels(self):
        query = m.ACTIVE_QUERY
        self.assertTrue(query.startswith('SELECT '))
        self.assertEqual(query.count(';'), 1)
        self.assertTrue(query.endswith('ORDER BY h.hench_order LIMIT 4;'))
        self.assertIn("BINARY c.name=BINARY 'arlen1707'", query)
        self.assertIn('h.position=0 AND h.hench_order IN (0,1,2)', query)
        self.assertNotIn('h.monster_type=', query)
        for field in m.ACTIVE_COLUMNS[:7]: self.assertIn('COALESCE(h.' + field + ',-1)', query)
        self.assertEqual(query.count('COUNT(*)'), 5)
        self.assertIn('x.hero_order=0 AND x.position=0)', query)
        self.assertNotIn('u_item', query)

    def test_pinned_original67_and_historical_only_reference(self):
        result = m.active_archive_reference(m.active_source_hashes())
        self.assertEqual(result['historical_offline_epoch'], 646)
        self.assertIs(result['current_offline_attestation'], False)
        self.assertEqual([x['epoch'] for x in result['snapshots']], [641, 644, 645, 645])
        for snapshot in result['snapshots']:
            self.assertEqual([p['resource'] for p in snapshot['selected']], [543, 2035, 2034])
            self.assertEqual([p['original67_mp'] for p in snapshot['selected']], [295, 712, 712])
        hashes = m.active_source_hashes(); hashes[next(iter(m.ACTIVE_PINNED))] = '0' * 64
        with self.assertRaises(ValueError): m.active_archive_reference(hashes)

    def test_legacy_ast_and_historical_rows_unchanged(self):
        # SHA256 of ast.dump nodes from base 1f170741, not copies of new implementation.
        expected = dict(OWNER='028fa65715210a6ad086cf3747c9084b593e23dd09178731b6cd9a2875c86355',
            QUERY='adb86c1e40014888e39f1c5e97a39695365fdcd47692157fff7e95dce0403c52',
            inspect='8870a9e88da4776a0bbab872d0f5ccf9e6156dee40f065b7d2c97d9147ca4888',
            main='c0e5563e456e3fd590120d77b13d44b884d0978c4db201339531b7424cc393dd')
        found = {}
        for node in ast.parse(Path(m.__file__).read_text()).body:
            name = node.name if isinstance(node, ast.FunctionDef) else (
                node.targets[0].id if isinstance(node, ast.Assign) else None)
            if name in expected:
                found[name] = hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()
        self.assertEqual(found, expected)
        old = json.loads((ROOT / 'docs/evidence/t747-selected-save-01.json').read_text())
        self.assertEqual(m.QUERY, old['query'])
        self.assertEqual(m.inspect(old['rows']), old['selected'])
        with patch.object(sys, 'argv', ['probe']), patch.object(m, 'main', return_value=7) as legacy, \
                patch.object(m, 'active_main') as active:
            self.assertEqual(m.cli(), 7); legacy.assert_called_once(); active.assert_not_called()


class ActiveExecution(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / 'var').mkdir()
        for name in m.ACTIVE_SOURCE_FILES:
            target = self.root / name; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
        self.stack = contextlib.ExitStack(); self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(m, 'ROOT', self.root))
        self.calls = []
        self.offline = self.stack.enter_context(patch.object(m, 'offline', side_effect=lambda epoch: self.calls.append(('offline', epoch))))
        self.credentials = self.stack.enter_context(patch.object(m, 'load_credentials', side_effect=lambda p: self.calls.append(('credentials',)) or {'private': 'private-ticket'}))
        self.query = self.stack.enter_context(patch.object(m, 'run_fixed_query', side_effect=self.result))
        self.stack.enter_context(patch.object(m.subprocess, 'check_output', return_value='a' * 40 + '\n'))
        self.output = self.root / 'var' / 'fresh.json'
        self.args = ['--active-pet-vitals', '--execute', '--expected-epoch', '700',
                     '--setup-doc', '/never/read/setup.docx', '--output', str(self.output)]
        self.stdout = io.StringIO()
        self.stack.enter_context(contextlib.redirect_stdout(self.stdout))
        self.stack.enter_context(contextlib.redirect_stderr(io.StringIO()))

    def result(self, credentials, query, *, allowed_queries):
        self.calls.append(('query',))
        self.assertEqual(query, m.ACTIVE_QUERY)
        self.assertEqual(allowed_queries, (m.ACTIVE_QUERY,))
        return dict(tabular_rows=rows(), read_only=True, console_logged_out=True,
                    diagnostic='private-ticket', arbitrary_identity='private-ticket')

    def run_case(self):
        code = m.active_main(self.args)
        return code, json.loads(self.output.read_text())

    def test_complete_single_select_current_epoch_and_redaction(self):
        code, report = self.run_case()
        self.assertEqual(code, 0); self.assertTrue(report['complete'])
        self.assertEqual(self.calls, [('offline', 700), ('credentials',), ('query',), ('offline', 700)])
        self.assertEqual(report['rows'], rows())
        self.assertNotIn('private-ticket', self.output.read_text() + self.stdout.getvalue())
        self.query.assert_called_once()

    def test_pre_offline_failure_blocks_credentials_and_query(self):
        self.offline.side_effect = ValueError('private-ticket')
        code, report = self.run_case()
        self.assertEqual(code, 1); self.assertFalse(report['complete'])
        self.credentials.assert_not_called(); self.query.assert_not_called()
        self.assertNotIn('private-ticket', self.output.read_text())

    def test_post_offline_failure_never_complete(self):
        self.offline.side_effect = [None, ValueError('epoch changed')]
        code, report = self.run_case()
        self.assertEqual(code, 1); self.assertFalse(report['offline_after'])
        self.query.assert_called_once()
        self.assertEqual(self.offline.call_count, 2)

    def test_console_exception_still_rechecks_offline_and_redacts(self):
        self.query.side_effect = RuntimeError('private-ticket')
        code, report = self.run_case()
        self.assertEqual(code, 1); self.assertEqual(report['error_type'], 'RuntimeError')
        self.assertEqual(self.offline.call_count, 2); self.query.assert_called_once()
        self.assertNotIn('private-ticket', self.output.read_text() + self.stdout.getvalue())

    def test_credentials_exception_never_queries(self):
        self.credentials.side_effect = ValueError('private-ticket')
        code, report = self.run_case()
        self.assertEqual(code, 1); self.query.assert_not_called()
        self.assertNotIn('private-ticket', self.output.read_text())

    def test_invalid_console_rows_never_leak(self):
        self.query.side_effect = None
        self.query.return_value = dict(tabular_rows=[['private-ticket']], console_logged_out=True)
        code, report = self.run_case()
        self.assertEqual(code, 1); self.assertNotIn('rows', report)
        self.assertEqual(self.offline.call_count, 2)
        self.assertNotIn('private-ticket', self.output.read_text())

    def test_console_logout_must_be_exact_true(self):
        for value in (False, None, 1, 'true'):
            self.query.side_effect = None
            self.query.return_value = dict(tabular_rows=rows(), console_logged_out=value)
            code, report = self.run_case()
            self.assertEqual(code, 1); self.assertFalse(report['complete'])
            self.output.unlink()

    def test_source_drift_after_query_fails(self):
        def query(*args, **kwargs):
            (self.root / 'tools/owned_console_query.py').write_text('changed')
            return dict(tabular_rows=rows(), console_logged_out=True)
        self.query.side_effect = query
        code, report = self.run_case()
        self.assertEqual(code, 1); self.assertFalse(report['source_hashes_stable'])

    def test_source_disappearance_after_query_fails(self):
        def query(*args, **kwargs):
            (self.root / 'tools/owned_console_query.py').unlink()
            return dict(tabular_rows=rows(), console_logged_out=True)
        self.query.side_effect = query
        code, report = self.run_case()
        self.assertEqual(code, 1); self.assertFalse(report['source_hashes_stable'])

    def test_pinned_archive_drift_before_credentials(self):
        (self.root / next(iter(m.ACTIVE_PINNED))).write_bytes(b'changed')
        code, report = self.run_case()
        self.assertEqual(code, 1); self.credentials.assert_not_called(); self.query.assert_not_called()

    def test_existing_output_preserved(self):
        self.output.write_text('preserve')
        with self.assertRaises(SystemExit): m.active_main(self.args)
        self.assertEqual(self.output.read_text(), 'preserve')
        self.credentials.assert_not_called(); self.offline.assert_not_called()

    def test_nested_and_symlink_outputs_rejected(self):
        nested = self.root / 'var' / 'nested'; nested.mkdir()
        link = self.root / 'var' / 'link'; link.symlink_to(self.output)
        for output in (nested / 'fresh.json', link, self.root / 'outside.json'):
            with self.assertRaises(SystemExit): m.active_main(self.args[:-1] + [str(output)])
        self.credentials.assert_not_called(); self.offline.assert_not_called()

    def test_explicit_flags_required_no_external_action(self):
        for omitted in ('--active-pet-vitals', '--execute', '--expected-epoch', '--setup-doc', '--output'):
            args = self.args.copy(); idx = args.index(omitted)
            del args[idx:idx + (2 if omitted in ('--expected-epoch', '--setup-doc', '--output') else 1)]
            with self.subTest(omitted=omitted), self.assertRaises(SystemExit): m.active_main(args)
        self.credentials.assert_not_called(); self.offline.assert_not_called(); self.query.assert_not_called()

    def test_import_and_both_help_paths_have_no_external_actions(self):
        with patch('subprocess.run', side_effect=AssertionError('external command')), \
                patch('subprocess.check_output', side_effect=AssertionError('external command')), \
                patch('urllib.request.OpenerDirector.open', side_effect=AssertionError('network')):
            spec = importlib.util.spec_from_file_location('t1006_import', ROOT / 'tools/check_pet_stat_selected_save.py')
            spec.loader.exec_module(importlib.util.module_from_spec(spec))
            for args in (['--help'], ['--active-pet-vitals', '--help']):
                with patch.object(sys, 'argv', ['probe'] + args), self.assertRaises(SystemExit) as stopped:
                    runpy.run_path(str(ROOT / 'tools/check_pet_stat_selected_save.py'), run_name='__main__')
                self.assertEqual(stopped.exception.code, 0)
        self.credentials.assert_not_called(); self.offline.assert_not_called(); self.query.assert_not_called()

    def test_offline_wrapper_reuses_existing_guard(self):
        import check_enchant_result_save as guard
        # setUp patches the wrapper; call the original function via a fresh import.
        spec = importlib.util.spec_from_file_location('t1006_guard', ROOT / 'tools/check_pet_stat_selected_save.py')
        fresh = importlib.util.module_from_spec(spec); spec.loader.exec_module(fresh)
        with patch.object(guard, 'offline') as check:
            fresh.offline(701); check.assert_called_once_with(701)


if __name__ == '__main__': unittest.main()
