"""T825 fixed319 configuration checks; synthetic/offline only."""
import _paths
import copy
import hashlib
import importlib
import io
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import check_random_enchant_configuration as d


class OptionUpgradeConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.source, self.query, self.fields, self.expected = d.configuration(material319=True)

    def test_fixed_select_scope_and_exact_sixty_columns(self):
        q = self.query
        self.assertTrue(q.startswith('SELECT '))
        self.assertTrue(q.endswith(' WHERE i.idx=319 LIMIT 2;'))
        self.assertEqual(q.count(';'), 1)
        self.assertLessEqual(len(q.encode()), 12000)
        self.assertNotRegex(q, r'[\r\n\0]')
        self.assertFalse(re.search(r'\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|INTO|UNION|CALL|SET)\b', q, re.I))
        self.assertEqual(set(re.findall(r'FROM (S_Data\.\w+)', q)), {
            'S_Data.s_item', 'S_Data.s_ItemRankInfo', 'S_Data.s_OptLvInfo', 'S_Data.s_npc_sale'})
        self.assertNotIn('SELECT *', q)
        self.assertNotIn('201', q)
        self.assertNotIn('5910', q)
        self.assertEqual(q.count('WHERE l.opt_lv=2'), 2)
        self.assertEqual(q.count('WHERE s.npc_idx=77 AND s.sale_idx=319'), 3)
        for field in ('ect_up_rate', 'ect_up_down_rate', 'ect_up_broken_rate', 'enchant_rate'):
            self.assertIn('.'+field+' FROM ', q)
        projection = q[7:q.rindex(' FROM S_Data.s_item i')]
        depth, columns = 0, 1
        for char in projection:
            if char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
            elif char == ',' and depth == 0:
                columns += 1
        self.assertEqual((depth, columns), (0, 60))
        self.assertEqual(len(self.fields), 60)
        self.assertEqual(len(set(self.fields)), 60)
        self.assertEqual(self.fields[:49], list(d.FIELDS))
        self.assertEqual(len(self.expected[0]), 60)
        self.assertEqual(self.expected[0][49:], [1, 0, 1, 130, 34, 40, 1, 25, 1, 2, 50])
        nonzero = {f: v for f, v in zip(self.fields[:49], self.expected[0][:49]) if v}
        self.assertEqual(nonzero, dict(idx=319, type=4, maxCnt=999, equip_type=2))

    def test_matching_expected_and_wrong_mode(self):
        self.assertTrue(d.classify_rows(copy.deepcopy(self.expected), self.expected))
        self.assertFalse(d.classify_rows(self.expected))
        self.assertFalse(d.classify_rows(d.EXPECTED, self.expected))

    def test_missing_duplicate_malformed_rows(self):
        row = self.expected[0]
        for rows in ([], self.expected * 2, None, tuple(self.expected), [tuple(row)],
                     [row[:-1]], [row+[0]], [None], {}):
            with self.subTest(rows=rows):
                self.assertFalse(d.classify_rows(rows, self.expected))

    def test_all_values_strict_and_counts_cannot_hide_missing_or_duplicates(self):
        for i in range(60):
            for bad in (self.expected[0][i]+1, -1, None, True, False, float(self.expected[0][i]), str(self.expected[0][i])):
                rows = copy.deepcopy(self.expected)
                rows[0][i] = bad
                with self.subTest(column=self.fields[i], bad=bad):
                    self.assertFalse(d.classify_rows(rows, self.expected))
        for field in ('item_count', 'rank3_count', 'opt_lv2_count', 'sale_count'):
            for value in (0, 2):
                rows = copy.deepcopy(self.expected)
                rows[0][self.fields.index(field)] = value
                self.assertFalse(d.classify_rows(rows, self.expected))

    def test_default311_query_result_and_fields_unchanged(self):
        self.assertEqual(hashlib.sha256(d.QUERY.encode()).hexdigest(),
                         'ea02a2c5ec0f3f3cc6f50c6e4c0a2bfdfd8182c824475138180dbfcc7ea36f27')
        self.assertEqual(d.configuration(), (d.SOURCE, d.QUERY, d.RESULT_FIELDS, d.EXPECTED))
        self.assertEqual(len(d.RESULT_FIELDS), 67)
        self.assertEqual(d.RESULT_FIELDS[49:], ['item_count','effect311_count','effect_type','effect_subtype','effect_value','rank0_count','rank3_count','rank3_broken','npc77_count','npc_type','npc_map','npc_x','npc_y','npc_sell_type','npc_sell_ratio','sale_count','sale_type','sale_ratio'])
        self.assertEqual(d.EXPECTED[0][49:], [1,1,3,1,0,0,1,60,1,2,57,155,50,2,50,1,2,50])
        self.assertTrue(d.classify_rows(copy.deepcopy(d.EXPECTED)))
        for value in (True, 311.0, '311'):
            rows = copy.deepcopy(d.EXPECTED); rows[0][0] = value
            self.assertFalse(d.classify_rows(rows))

    def test_default_import_does_not_require_optional_source(self):
        original_read = Path.read_text
        def read(path, *args, **kwargs):
            if path == self.source:
                raise FileNotFoundError('optional319 evidence unavailable')
            return original_read(path, *args, **kwargs)
        with patch.object(Path, 'read_text', read), \
             patch.object(d, 'run_fixed_query', side_effect=AssertionError('No console')), \
             patch.object(d, 'load_credentials', side_effect=AssertionError('No credentials')):
            importlib.reload(d)
            self.assertEqual(d.configuration()[1], d.QUERY)
            with self.assertRaises(FileNotFoundError):
                d.configuration(material319=True)

    def test_cli_uses_only_selected_query_and_strict_logout_and_hashes(self):
        # All transport, credentials, git and output writes are mocked.
        for logout, changed, complete in ((True, False, True), (1, False, False),
                                          (False, False, False), (True, True, False)):
            output = Mock()
            output.resolve.return_value = output
            output.parent = d.ROOT/'var'
            output.exists.return_value = False
            args = SimpleNamespace(material319=True, output=output, setup_doc=Path('synthetic-unused'))
            read_count = 0
            def read_bytes(path):
                nonlocal read_count
                read_count += 1
                return b'changed' if changed and read_count > 6 else b'stable'
            with patch.object(d.argparse.ArgumentParser, 'parse_args', return_value=args), \
                 patch.object(d, 'load_credentials', return_value={'synthetic': 'only'}) as credentials, \
                 patch.object(d, 'run_fixed_query', return_value={'tabular_rows': self.expected, 'console_logged_out': logout}) as run, \
                 patch.object(d.subprocess, 'check_output', return_value='synthetic-commit\n'), \
                 patch.object(Path, 'read_bytes', read_bytes), \
                 patch('sys.stdout', io.StringIO()):
                self.assertEqual(d.main(), 0 if complete else 1)
            credentials.assert_called_once_with(args.setup_doc)
            run.assert_called_once_with({'synthetic': 'only'}, self.query, allowed_queries=(self.query,))
            report = d.json.loads(output.write_text.call_args.args[0])
            self.assertEqual(report['complete'], complete)
            self.assertEqual(report['fields'], self.fields)
            self.assertEqual(report['expected_original'], self.expected)
            self.assertIn(self.source.relative_to(d.ROOT).as_posix(), report['source_sha256'])
            self.assertNotIn(d.SOURCE.relative_to(d.ROOT).as_posix(), report['source_sha256'])


if __name__ == '__main__':
    unittest.main()
