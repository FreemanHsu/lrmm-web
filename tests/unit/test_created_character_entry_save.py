"""T200 offline mocks only. No credentials/config, HTTP, console, game or cache IO."""
import ast
import contextlib
import copy
import io
import json
from pathlib import Path
import shlex
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_created_character_entry_save as check
from check_inventory_save import REMOTE
sys.path.pop(0)


def offline():
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=6, retry=0, transport={'last_close': {
                    'epoch': 5, 'complete': True, 'roles': ['login', 'manager', 'zone']}})


def hero_row():
    values = dict(check.EXPECTED, now_zone_idx=130, init_pos_layer=254,
                  revive_zone_idx=130, speed_move=4)
    return [2000, 1] + [values[field] for field in check.FIELDS]


def schema_rows():
    return [dict(ordinal=i, name=field + '__' + ('varchar' if field == 'name' else 'int'))
            for i, field in enumerate(check.FIELDS + ('name',), 1)]


def responses():
    tables = [dict(ordinal=1, name=t) for t, _, _ in check.TABLES]
    owners = [dict(ordinal=i, name=f'{t}__{c}__int')
              for t, owner, slot in check.TABLES for i, c in enumerate((owner, slot), 1)]
    payloads = [('npc_columns', tables), ('npc_columns', owners), ('npc_columns', schema_rows())]
    payloads += [('tabular_rows', [[1901, 1], [1902, 0], [1903, 0]]),
                 ('tabular_rows', [[1904, 0], [1905, 0], [1906, 0]])]
    payloads += [('tabular_rows', [hero_row()]), ('tabular_rows', [[1901, 1]])]
    return [dict(read_only=True, console_logged_out=True, **{key: rows}) for key, rows in payloads]


class CreatedCharacterSaveTests(unittest.TestCase):
    def setUp(self):
        self.actual_sources = check.source_fingerprints()
        self.sources = {'safe.py': 'fixed'}
        self.result = dict(status='running', entry_fields_match=False, empty_assets_match=False, hero=None, counts=None,
                           console_logged_out=False)
        self.credentials = dict(system_user='SECRET_USER', system_password='SECRET_PASSWORD',
                                db_user='SECRET_DB', db_password='SECRET_DB_PASSWORD')
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.fingerprints = self.stack.enter_context(patch.object(check, 'source_fingerprints', return_value=self.sources))
        self.state = self.stack.enter_context(patch.object(check, 'offline_state', side_effect=lambda: offline()))
        self.load = self.stack.enter_context(patch.object(check, 'load_credentials', return_value=self.credentials))
        self.console = self.stack.enter_context(patch.object(check, 'run_console', side_effect=responses()))

    def inspect(self):
        check.inspect_save(self.result, self.sources, Path('unused-setup'), offline())

    def assert_no_published_observations(self, result=None):
        result = self.result if result is None else result
        self.assertIsNone(result['hero'])
        self.assertIsNone(result['counts'])
        self.assertFalse(result['entry_fields_match'])
        self.assertFalse(result['empty_assets_match'])
        for key in ('base_tables', 'owner_schema', 'entry_schema', 'hero_count_after',
                    'source_sha256_end'):
            self.assertNotIn(key, result)

    def test_pinned_archived_evidence_has_exact_confirmed_listing(self):
        # This is a historical acceptance fixture, not a demand to keep future
        # production code identical to the entry commit. The executable gate
        # remains strict; model the archived runtime for the positive case.
        archived = json.loads(check.ENTRY_REPORT.read_text())['source_sha256_end']
        self.fingerprints.return_value = archived
        self.assertEqual(check.validate_evidence(), offline())
        changed = dict(archived, **{'gateway/pet_summon_session.py': 'new-runtime'})
        self.fingerprints.return_value = changed
        with self.assertRaises(ValueError):
            check.validate_evidence()

    def test_changed_evidence_refused(self):
        with patch.object(check, 'ENTRY_SHA', '0' * 64), self.assertRaises(ValueError):
            check.validate_evidence()
        self.load.assert_not_called()
        self.console.assert_not_called()

    def test_fixed_query_scopes_and_short_console_lines(self):
        self.assertEqual(check.TABLES, (
            ('u_hero', 'id_idx', 'hero_order'),
            ('u_guildmember', 'HeroIdx', 'HeroOrder'),
            ('u_item', 'id_idx', 'hero_order'),
            ('u_hench_1', 'id_idx', 'hero_order'),
            ('u_hero_quest', 'id_idx', 'hero_order'),
            ('u_HeroSkill', 'heroIndex', 'heroSocketNum')))
        self.assertEqual(check.HERO_QUERY,
            "SELECT 2000,COALESCE(BINARY name=BINARY '1707120701',0),"
            '`id_idx`,`hero_order`,`serial`,`hero_type`,`avatar_head`,`baselevel`,`str`,`dex`,'
            '`aim`,`luck`,`now_zone_idx`,`init_pos_layer`,`revive_zone_idx`,`speed_move`,`skill_point`,`now_zone_x`,`now_zone_y`,`gold`'
            ' FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=1 LIMIT 2;')
        for index, (table, owner, slot) in enumerate(check.TABLES):
            self.assertEqual(check.COUNT_QUERIES[index],
                f'SELECT {1901 + index},COUNT(*) FROM gamedata.{table} WHERE {owner}=1 AND {slot}=1;')
        self.assertEqual(len(check.QUERIES), 7)
        self.assertEqual(check.COUNT_GROUP_QUERIES, (
            'SELECT 1901,COUNT(*) FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=1'
            ' UNION ALL SELECT 1902,COUNT(*) FROM gamedata.u_guildmember WHERE HeroIdx=1 AND HeroOrder=1'
            ' UNION ALL SELECT 1903,COUNT(*) FROM gamedata.u_item WHERE id_idx=1 AND hero_order=1;',
            'SELECT 1904,COUNT(*) FROM gamedata.u_hench_1 WHERE id_idx=1 AND hero_order=1'
            ' UNION ALL SELECT 1905,COUNT(*) FROM gamedata.u_hero_quest WHERE id_idx=1 AND hero_order=1'
            ' UNION ALL SELECT 1906,COUNT(*) FROM gamedata.u_HeroSkill WHERE heroIndex=1 AND heroSocketNum=1;'))
        self.assertEqual(check.QUERIES, (check.TABLE_QUERY, check.OWNER_SCHEMA_QUERY,
            check.HERO_SCHEMA_QUERY, *check.COUNT_GROUP_QUERIES, check.HERO_QUERY, check.COUNT_QUERIES[0]))
        for sql in check.COUNT_GROUP_QUERIES:
            self.assertLess(len(sql.encode('ascii')), 600)
            self.assertLess(len(shlex.quote(sql).encode('ascii')), 600)
            self.assertEqual(sql.count(' UNION ALL '), 2)
        for sql in check.QUERIES:
            self.assertLess(len(shlex.quote(sql)), 1000)
            self.assertTrue(sql.startswith('SELECT '))
            self.assertEqual(sql.count(';'), 1)
            for forbidden in ('SELECT *', 'JOIN', 'INSERT', 'UPDATE', 'DELETE', 'INTO OUTFILE'):
                self.assertNotIn(forbidden, sql)
        self.assertIn("BINARY COLUMN_NAME IN ('id_idx','hero_order','serial'", check.HERO_SCHEMA_QUERY)
        self.assertIn('LIMIT 20;', check.HERO_SCHEMA_QUERY)

    def test_success_only_publishes_complete_verified_result(self):
        self.inspect()
        self.assertEqual(self.result['status'], 'stored_entry_observed')
        self.assertTrue(self.result['entry_fields_match'])
        self.assertEqual(self.result['counts'], {t: int(t == 'u_hero') for t, _, _ in check.TABLES})
        self.assertEqual(self.result['hero']['init_pos_layer'], 254)
        self.assertTrue(self.result['hero']['name_exact_match'])
        self.assertNotIn('name', self.result['hero'])
        self.assertEqual(self.credentials, {})
        self.assertEqual(self.state.call_count, 16)  # before/after each SQL plus outer guards
        self.assertEqual([c.args[0]['query'] for c in self.console.call_args_list], list(check.QUERIES))
        self.assertTrue(all(c.args[0]['logout_existing'] is True for c in self.console.call_args_list))
        self.assertNotIn('SECRET', json.dumps(self.result))

    def test_quest_and_guild_counts_are_observations_not_assumed_empty(self):
        data = responses()
        data[3]['tabular_rows'][1] = [1902, 2]
        data[4]['tabular_rows'][1] = [1905, 9]
        self.console.side_effect = data
        self.inspect()
        self.assertEqual(self.result['counts']['u_guildmember'], 2)
        self.assertEqual(self.result['counts']['u_hero_quest'], 9)

    def test_nonempty_item_pet_skill_counts_refuse_without_partial_results(self):
        for index, position in ((3, 2), (4, 0), (4, 2)):
            data = responses(); data[index]['tabular_rows'][position][1] = 1
            self.console.reset_mock(); self.console.side_effect = data
            with self.subTest(index=index, position=position), self.assertRaises(ValueError):
                self.inspect()
            self.assertEqual(self.console.call_count, 6)
            self.assert_no_published_observations()

    def test_all_hero_identity_and_creation_mismatches_fail(self):
        for field in check.EXPECTED:
            with self.subTest(field=field), self.assertRaises(ValueError):
                row = hero_row()
                row[2 + check.FIELDS.index(field)] += 1
                check.validate_hero([row])
        for prefix in ([2000, 0], [1901, 1], [2000, True]):
            with self.subTest(prefix=prefix), self.assertRaises(ValueError):
                check.validate_hero([prefix + hero_row()[2:]])

    def test_hero_null_drop_missing_duplicate_and_wrong_types_fail(self):
        for rows in (None, {}, [], [hero_row(), hero_row()], [hero_row()[:-1]],
                     [hero_row() + [0]], [[2000, 1] + [None] * len(check.FIELDS)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError): check.validate_hero(rows)

    def test_hero_observed_fields_range_and_serial(self):
        for field in check.FIELDS:
            for value in (-1, 2 ** check.FIELD_BITS[field], True, '1'):
                row = hero_row(); row[2 + check.FIELDS.index(field)] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    check.validate_hero([row])
        row = hero_row(); row[2 + check.FIELDS.index('init_pos_layer')] = 0
        self.assertEqual(check.validate_hero([row])['init_pos_layer'], 0)

    def test_metadata_unknown_missing_duplicate_or_wrong_type(self):
        valid = schema_rows()
        self.assertEqual(len(check.validate_hero_schema(valid)), 19)
        cases = [None, [], valid[:-1], valid + [valid[0]], valid[:-1] + [valid[0]]]
        for index, field in enumerate(check.FIELDS + ('name',)):
            bad = copy.deepcopy(valid); bad[index]['name'] = field + '__text'; cases.append(bad)
        for value in (True, 0, 4097, '1'):
            bad = copy.deepcopy(valid); bad[0]['ordinal'] = value; cases.append(bad)
        bad = copy.deepcopy(valid); bad[1]['ordinal'] = bad[0]['ordinal']; cases.append(bad)
        bad = copy.deepcopy(valid); bad[0]['name'] = 'unknown__int'; cases.append(bad)
        for rows in cases:
            with self.subTest(rows=rows), self.assertRaises(ValueError): check.validate_hero_schema(rows)

    def test_strict_count_validator(self):
        self.assertEqual(check.validate_count([[1901, 1]], 1901), 1)
        for rows in (None, [], [[1901, 1], [1901, 1]], [[1902, 1]], [[1901, -1]],
                     [[1901, True]], [[1901, '1']], [[1901, 2 ** 64]], [[1901, 1, 1]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError): check.validate_count(rows, 1901)

    def test_group_exact_unique_markers_types_and_cardinality(self):
        for first in (1901, 1904):
            valid = [[first + i, i] for i in range(3)]
            self.assertEqual(check.validate_count_group(valid[::-1], first),
                             {first: 0, first + 1: 1, first + 2: 2})
            cases = [None, {}, [], valid[:-1], valid + [valid[0]],
                     valid[:-1] + [valid[0]], valid[:-1] + [[first + 3, 0]],
                     valid[:-1] + [[1904 if first == 1901 else 1901, 0]]]
            for value in (None, True, '0', -1, 2 ** 64):
                cases.append([[first, value], *valid[1:]])
            for row in (None, {}, [], [first], [first, 0, 0], [True, 0], [str(first), 0]):
                cases.append([row, *valid[1:]])
            for rows in cases:
                with self.subTest(first=first, rows=rows), self.assertRaises(ValueError):
                    check.validate_count_group(rows, first)

    def test_each_metadata_gate_blocks_every_count_and_hero_query(self):
        for index in range(3):
            original = responses()[index]['npc_columns']
            cases = [None, [], original[:-1], original[:-1] + [original[0]]]
            wrong_type = copy.deepcopy(original)
            if index == 0:
                wrong_type[0]['ordinal'] = 0  # view, not BASE TABLE
            else:
                wrong_type[0]['name'] = wrong_type[0]['name'].rsplit('__', 1)[0] + '__text'
            cases.append(wrong_type)
            for rows in cases:
                self.console.reset_mock()
                data = responses(); data[index]['npc_columns'] = rows
                self.console.side_effect = data
                with self.subTest(index=index, rows=rows), self.assertRaises(ValueError):
                    self.inspect()
                self.assertEqual(self.console.call_count, index + 1)
                self.assert_no_published_observations()

    def test_invalid_groups_stop_before_next_query_without_partial_results(self):
        for index in (3, 4):
            original = responses()[index]['tabular_rows']
            for rows in (original[:-1], original[:-1] + [original[0]],
                         original + [[1999, 0]], [[1999, 0], *original[1:]]):
                self.console.reset_mock()
                data = responses(); data[index]['tabular_rows'] = rows
                self.console.side_effect = data
                with self.subTest(index=index, rows=rows), self.assertRaises(ValueError):
                    self.inspect()
                self.assertEqual(self.console.call_count, index + 1)
                self.assert_no_published_observations()

    def test_owner_count_blocks_row_and_detects_end_change(self):
        for index in (3, 6):
            for value in (0, 2):
                self.console.reset_mock()
                data = responses(); data[index]['tabular_rows'][0] = [1901, value]
                self.console.side_effect = data
                with self.subTest(index=index, value=value), self.assertRaises(ValueError): self.inspect()
                self.assertIsNone(self.result['hero'])
                self.assertIsNone(self.result['counts'])
                self.assertFalse(self.result['entry_fields_match'])
                self.assertEqual(self.console.call_count, index + 1)
                self.assert_no_published_observations()

    def test_all_console_failures_no_retry_no_partial_claim_and_clear_credentials(self):
        for index in range(7):
            self.credentials.update(system_user='SECRET')
            self.console.reset_mock()
            data = responses(); data[index] = RuntimeError('SECRET; stage=query; unsafe details')
            self.console.side_effect = data
            with self.subTest(index=index), self.assertRaises(RuntimeError): self.inspect()
            self.assertEqual(self.console.call_count, index + 1)
            self.assertFalse(self.result['console_logged_out'])
            self.assertEqual(self.credentials, {})
            self.assertIsNone(self.result['hero'])
            self.assert_no_published_observations()
            self.assertNotIn('SECRET', json.dumps(self.result))

    def test_readonly_and_logout_strict_before_next_query(self):
        for index in range(7):
            for key in ('read_only', 'console_logged_out'):
                data = responses(); data[index][key] = 1
                self.console.reset_mock(); self.console.side_effect = data
                with self.subTest(index=index, key=key), self.assertRaises(ValueError): self.inspect()
                self.assertEqual(self.console.call_count, index + 1)
                self.assertFalse(self.result['console_logged_out'])
                self.assertIsNone(self.result['hero'])
                self.assert_no_published_observations()

    def test_online_retry_epoch_close_changes_before_and_after_every_query(self):
        for sample_index in range(16):
            for key, value in (('epoch', 7), ('retry', 1), ('phase', 'online')):
                states = [offline() for _ in range(16)]; states[sample_index][key] = value
                self.state.side_effect = states
                self.console.reset_mock(); self.console.side_effect = responses()
                with self.subTest(index=sample_index, key=key), self.assertRaises(ValueError): self.inspect()
                self.assertEqual(self.console.call_count, sample_index // 2)
                self.assert_no_published_observations()
        for close in ({'complete': False}, {'complete': 1}, {'complete': True},
                      {'complete': True, 'epoch': 5, 'roles': ['login']},
                      {'complete': True, 'SECRET': 'unsafe'}):
            bad = offline(); bad['transport']['last_close'] = close
            self.state.side_effect = [bad]
            with self.subTest(close=close), self.assertRaises(ValueError): self.inspect()

    def test_source_drift_before_external_io(self):
        self.fingerprints.return_value = {'different': 'hash'}
        with self.assertRaises(ValueError): self.inspect()
        self.console.assert_not_called(); self.load.assert_not_called(); self.state.assert_not_called()

    def test_source_drift_after_each_query(self):
        for index in range(7):
            self.fingerprints.return_value = self.sources
            self.console.reset_mock()
            data = iter(responses())
            def console(payload):
                if self.console.call_count == index + 1:
                    self.fingerprints.return_value = {'changed': 'hash'}
                return next(data)
            self.console.side_effect = console
            with self.subTest(index=index), self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count, index + 1)
            self.assert_no_published_observations()

    def test_final_source_check_does_not_publish_partial_results(self):
        after_final_sample = 0
        def fingerprints():
            nonlocal after_final_sample
            if self.state.call_count == 16:
                after_final_sample += 1
                if after_final_sample == 2:
                    return {'changed': 'hash'}
            return self.sources
        self.fingerprints.side_effect = fingerprints
        with self.assertRaises(ValueError): self.inspect()
        self.assertEqual(self.console.call_count, 7)
        self.assertEqual(after_final_sample, 2)
        self.assert_no_published_observations()

    def test_load_failure_stops_before_console(self):
        self.load.side_effect = ValueError('SECRET')
        with self.assertRaises(ValueError): self.inspect()
        self.console.assert_not_called()

    def test_helper_numeric_transport_drops_null_but_validator_refuses(self):
        tree = ast.parse(REMOTE)
        expr = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'tabular_rows' for t in n.targets))
        code = compile(ast.Expression(expr), '<numeric parser only>', 'eval')
        import re
        good = '\t'.join(map(str, hero_row()))
        parsed = eval(code, {'re': re, 'output': good})
        self.assertEqual(check.validate_hero(parsed)['baselevel'], 1)
        bad = good.replace('\t' + str(check.SERIAL) + '\t', '\tNULL\t')
        self.assertEqual(eval(code, {'re': re, 'output': bad}), [])
        with self.assertRaises(ValueError): check.validate_hero([])
        group = '1903\t0\n1901\t1\n1902\t9\n'
        parsed = eval(code, {'re': re, 'output': group})
        self.assertEqual(check.validate_count_group(parsed, 1901), {1901: 1, 1902: 9, 1903: 0})
        for text in (group.replace('1902\t9', '1902\tNULL'),
                     group.replace('1902\t9', '1901\t1')):
            parsed = eval(code, {'re': re, 'output': text})
            with self.assertRaises(ValueError): check.validate_count_group(parsed, 1901)

    def test_output_new_json_only_no_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            with patch.object(check.prior, 'ROOT', root):
                valid = root / 'var/result.json'
                self.assertEqual(check.validate_output(valid), valid)
                valid.parent.mkdir(); valid.write_text('existing')
                for bad in (valid, root / 'other.json', root / 'var/result.txt'):
                    with self.assertRaises(ValueError): check.validate_output(bad)
                link = root / 'var/link.json'; link.symlink_to(root / 'var/missing.json')
                with self.assertRaises(ValueError): check.validate_output(link)
                (root / 'var/dir').symlink_to(root / 'var', target_is_directory=True)
                with self.assertRaises(ValueError): check.validate_output(root / 'var/dir/new.json')

    def test_main_optins_and_digest_mode_never_load_credentials(self):
        for args in ([], ['--read-only'], ['--unknown'], ['--print-source-digest', '--read-only']):
            with self.subTest(args=args), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.main(args), 1)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(check.main(['--print-source-digest']), 0)
        self.assertEqual(len(out.getvalue().strip()), 64)
        self.console.assert_not_called(); self.load.assert_not_called(); self.state.assert_not_called()

    def main_args(self, output):
        return ['--exclusive-root-lease', '--loaded-source-attested', '--read-only',
                '--setup-doc', 'unused-setup', '--source-commit', '665360d',
                '--source-digest', check.source_digest(self.sources), '--output', str(output)]

    def test_each_required_execution_argument_and_wrong_digest_refused(self):
        args = self.main_args(Path('var/unused.json'))
        for flag in ('--exclusive-root-lease', '--loaded-source-attested', '--read-only',
                     '--setup-doc', '--source-commit', '--source-digest', '--output'):
            bad = args.copy(); index = bad.index(flag)
            del bad[index:index + (1 if flag in args[:3] else 2)]
            with self.subTest(flag=flag), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.main(bad), 1)
        args[args.index('--source-digest') + 1] = '0' * 64
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(check.main(args), 1)
        self.console.assert_not_called(); self.load.assert_not_called(); self.state.assert_not_called()

    def test_main_error_report_sanitized_and_no_sql_or_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); out = root / 'var/result.json'
            self.console.side_effect = RuntimeError('SECRET; stage=query; arbitrary console')
            with patch.object(check.prior, 'ROOT', root), \
                 patch.object(check, 'validate_evidence', return_value=offline()), \
                 contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(check.main(self.main_args(out)), 1)
            report = json.loads(out.read_text())
            self.assertEqual(report['status'], 'failed')
            self.assertEqual(report['console_failure_stage'], 'query')
            self.assertFalse(report['console_logged_out'])
            self.assertIsNone(report['hero']); self.assertIsNone(report['counts'])
            serialized = out.read_text() + stdout.getvalue()
            for forbidden in ('SECRET', 'SELECT ', 'arbitrary console', 'unused-setup'):
                self.assertNotIn(forbidden, serialized)
            self.assertEqual(self.credentials, {})

    def test_main_final_console_failure_publishes_no_partial_claims(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); out = root / 'var/result.json'
            data = responses()
            data[-1] = RuntimeError('SECRET; stage=login_or_shell; arbitrary console')
            self.console.side_effect = data
            with patch.object(check.prior, 'ROOT', root), \
                 patch.object(check, 'validate_evidence', return_value=offline()), \
                 contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(check.main(self.main_args(out)), 1)
            report = json.loads(out.read_text())
            self.assertEqual(report['status'], 'failed')
            self.assertEqual(report['query_step'], 'hero_count_after')
            self.assertEqual(report['console_failure_stage'], 'login_or_shell')
            self.assertFalse(report['console_logged_out'])
            self.assertEqual(len(report['query_sha256']), 7)
            self.assertEqual(self.console.call_count, 7)
            self.assert_no_published_observations(report)
            for forbidden in ('SECRET', 'SELECT ', 'arbitrary console', 'unused-setup'):
                self.assertNotIn(forbidden, out.read_text() + stdout.getvalue())
            self.assertEqual(self.credentials, {})


    def test_entry_semantics_remain_guarded_even_if_evidence_is_re_pinned(self):
        original = json.loads(check.ENTRY_REPORT.read_bytes())
        cases = []
        for key, value in (('status', 'failed'), ('synthetic_events', True),
                           ('ended_offline', False), ('source_hashes_stable', False),
                           ('save_preflight_sha256', '0' * 64)):
            changed = copy.deepcopy(original); changed[key] = value; cases.append(changed)
        changed = copy.deepcopy(original); changed['closes'][0]['roles'] = ['login', 'manager']; cases.append(changed)
        changed = copy.deepcopy(original); changed['steps'][-1]['epoch'] = 7; cases.append(changed)
        for key, value in (('map', '111'), ('cell', [1, 2]), ('gold', 1),
                           ('pets_snapshot_complete', False), ('skills_snapshot_complete', False),
                           ('skills', [1]), ('inventory', {'pocket': {'0': {}}, 'equipment': {}})):
            changed = copy.deepcopy(original)
            for name in ('initial_public', 'before_logout_public'): changed[name][key] = value
            cases.append(changed)
        self.fingerprints.return_value = self.actual_sources
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'entry.json'
            for changed in cases:
                data = json.dumps(changed).encode(); path.write_bytes(data)
                with patch.object(check, 'ENTRY_REPORT', path), \
                     patch.object(check, 'ENTRY_SHA', check.sha(data)), self.assertRaises(ValueError):
                    check.validate_evidence()
        self.console.assert_not_called(); self.load.assert_not_called(); self.state.assert_not_called()

    def test_entry_bound_gateway_and_helpers_cannot_drift(self):
        for key in ('gateway/client.py', 'tools/check_inventory_save.py',
                    'tools/check_created_character_save.py',
                    'tests/browser/test_created_character_entry_live.py'):
            changed = self.actual_sources.copy(); changed[key] = '0' * 64
            self.fingerprints.return_value = changed
            with self.subTest(key=key), self.assertRaises(ValueError): check.validate_evidence()
        self.console.assert_not_called(); self.load.assert_not_called()

    def test_main_success_is_seven_queries_and_private_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); out = root / 'var/result.json'
            with patch.object(check.prior, 'ROOT', root), \
                 patch.object(check, 'validate_evidence', return_value=offline()), \
                 contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(check.main(self.main_args(out)), 0)
            result = json.loads(out.read_text())
            self.assertEqual(result['status'], 'stored_entry_observed')
            self.assertTrue(result['entry_fields_match']); self.assertTrue(result['empty_assets_match'])
            self.assertEqual(result['hero']['now_zone_x'], 134)
            self.assertEqual(result['hero']['now_zone_y'], 157)
            self.assertEqual(result['hero']['gold'], 0)
            self.assertEqual(self.console.call_count, 7)
            self.assertEqual(self.credentials, {})
            for text in ('SECRET', 'SELECT ', 'unused-setup'):
                self.assertNotIn(text, out.read_text() + stdout.getvalue())


if __name__ == '__main__':
    unittest.main()
