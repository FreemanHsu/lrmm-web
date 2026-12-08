"""T655 bounded partners: synthetic SQL/console fixtures, no live execution."""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
import check_synthesis_configuration as m
from test_synthesis_configuration import fixture, observed_metadata_shape, Stream


def partner_fixture():
    args, inputs, _, _, _ = fixture('schema-only')
    args.mode = 'partners'; args.schema_report = ROOT/m.SCHEMA_ARCHIVE
    args.schema_report_sha256 = m.SCHEMA_SHA
    inputs[args.root_lease].update(mode='partners', schema_report_sha256=m.SCHEMA_SHA, purpose='T655 synthetic')
    data = observed_metadata_shape(7)
    data['mode_counts'] = [[0, 2], [1, 2], [2, 3]]
    data['partner_recipes'] = [[0, 1, 0, 9, 0, 901], [0, 9, 0, 5, 0, 901],
        [1, 1, 0, 777, 0, 901], [1, 9, 0, 278, 0, 901],
        [2, 208, 1, 777, 2, 901], [2, 208, 1, 777, 2, 901], [2, 777, 3, 327, 4, 901]]
    data['related_monsters'] = copy.deepcopy(m.CURRENT_ROWS) + [[777, 9, 1, 7], [901, 8, 10, 0]]
    profile = m.profile_from_rows(data['tables'], data['columns'])
    expected = dict(mode='partners', profile=profile, offline_retry=1)
    return args, inputs, expected, data, m.partner_plan(profile)


class Tests(unittest.TestCase):
    def inspect(self, mutate=None, broken=False, drift=False):
        args, _, expected, data, plan = partner_fixture()
        if mutate: mutate(data)
        stream = Stream(data, plan, broken)
        result = dict(inspection_complete=False, observation_provisional=True)
        with contextlib.ExitStack() as stack:
            for target, name, value in ((m, 'verify_source_commit', None), (m, 'read_inputs', expected),
                (m.safe, 'persistent_epoch', {'epoch_high_water': 270}), (m.prior, 'load_credentials', {}),
                (m.shared, 'ConsoleStream', stream)):
                stack.enter_context(patch.object(target, name, return_value=value))
            stack.enter_context(patch.object(m, 'source_fingerprints', return_value={},
                side_effect=[{}]*7+[{'drift': True}] if drift else None))
            try: m.inspect_configuration(result, args, {}, expected, plan)
            except (ValueError, KeyError): return result, stream, False
        return result, stream, True

    def test_six_bounded_selects_and_unchanged_archived_plans(self):
        _, _, expected, _, plan = partner_fixture()
        self.assertEqual([s for s, _ in plan],
            ['tables','columns','mode_counts','partner_recipes','related_monsters','tables_after'])
        for _, query in plan:
            self.assertTrue(query.startswith('SELECT ')); self.assertEqual(query.count(';'), 1)
            self.assertNotIn('SELECT *', query)
            self.assertNotRegex(query.lower(), r'\b(update|insert|delete|replace|prepare|execute|account|u_hero|u_hench)\b')
            self.assertIn(' LIMIT ', query)
        queries = dict(plan)
        self.assertNotIn('WHERE', queries['mode_counts'])
        self.assertTrue(queries['mode_counts'].endswith('LIMIT 4;'))
        self.assertTrue(queries['partner_recipes'].endswith('LIMIT 1001;'))
        self.assertTrue(queries['related_monsters'].endswith('LIMIT 1001;'))
        schema = json.loads((ROOT/m.SCHEMA_ARCHIVE).read_text())
        candidates = json.loads((ROOT/'docs/evidence/t650-synthesis-candidates-01.json').read_text())
        self.assertEqual(schema['queries'], [q for _, q in m.SCHEMA_PLAN])
        self.assertEqual(candidates['queries'], [q for _, q in m.candidate_plan(schema['configuration'])])

    def test_sql_semantics_include_external_partners_both_directions_and_results(self):
        _, _, expected, data, plan = partner_fixture()
        db = sqlite3.connect(':memory:'); self.addCleanup(db.close)
        db.create_function('regexp', 2, lambda p,v: None if v is None else int(re.search(p,str(v)) is not None))
        db.create_function('octet_length', 1, lambda v: None if v is None else len(str(v).encode()))
        adapt = lambda q: re.sub(r'\bBINARY\s+', '', q).replace('`S_Data`.', '')
        db.execute('CREATE TABLE s_monster(type TEXT,race TEXT,start_base_level TEXT,mix_restrict TEXT)')
        db.execute('CREATE TABLE s_mix(mode TEXT,mainnum TEXT,maingrade TEXT,subnum TEXT,subgrade TEXT,result TEXT)')
        db.executemany('INSERT INTO s_monster VALUES (?,?,?,?)',
            [[str(v) for v in r] for r in data['related_monsters']+[[888, 8, 1, 0]]])
        db.executemany('INSERT INTO s_mix VALUES (?,?,?,?,?,?)',
            [[str(v) for v in r] for r in data['partner_recipes']+[[2, 888, 0, 999, 0, 888]]])
        queries = dict(plan)
        for step in ('partner_recipes', 'related_monsters'):
            self.assertEqual([list(r) for r in db.execute(adapt(queries[step]))], data[step])
        self.assertEqual([list(r) for r in db.execute(adapt(queries['mode_counts']))], [[0,2],[1,2],[2,4]])
        db.execute("INSERT INTO s_mix VALUES ('2junk','208','0','777','0','901')")
        db.execute("INSERT INTO s_mix VALUES ('2','208junk','0','888','0','901')")
        self.assertEqual([list(r) for r in db.execute(adapt(queries['partner_recipes']))], data['partner_recipes'])
        counts = [list(r) for r in db.execute(adapt(queries['mode_counts']))]
        self.assertIsNone(counts[0][0])
        with self.assertRaises(ValueError): m.parse_mode_counts(counts)
        db.execute("INSERT INTO s_mix VALUES ('2','208','bad','777','0','901')")
        rows = [list(r) for r in db.execute(adapt(queries['partner_recipes']))]
        self.assertTrue(any(r[2] is None for r in rows))
        with self.assertRaises(ValueError): m.parse_partner_recipes(rows, expected['profile'], [{'type':2,'count':100}])

    def test_one_console_six_dispatches_duplicates_and_raw_forbid_preserved(self):
        result, stream, ok = self.inspect()
        self.assertTrue(ok); self.assertTrue(result['inspection_complete'])
        self.assertEqual(result['console_sessions_started'], 1)
        self.assertEqual(result['queries_dispatched'], 6)
        self.assertEqual(stream.sent, ['CONTINUE '+str(i)+'\n' for i in range(6) for _ in range(2)])
        self.assertEqual(result['recipes'][4], result['recipes'][5])
        self.assertEqual(result['related_monsters'][4]['forbid'], 7)
        self.assertTrue(stream.closed)

    def test_empty_table_and_no_matching_recipes_are_honest_successes(self):
        for counts in ([], [[2, 12]]):
            def mutate(data):
                data.update(mode_counts=counts, partner_recipes=[], related_monsters=copy.deepcopy(m.CURRENT_ROWS))
            result, _, ok = self.inspect(mutate)
            self.assertTrue(ok); self.assertEqual(result['recipes'], [])
            self.assertEqual(result['mode_counts'], m.parse_mode_counts(counts))

    def test_unknown_null_fourth_mode_saved_before_refusal(self):
        for rows in ([[3,1]], [[None,1]], [[0,1],[1,1],[2,1],[3,1]], [[0,0]], [[1,1],[1,2]]):
            result, stream, ok = self.inspect(lambda d: d.update(mode_counts=rows))
            self.assertFalse(ok); self.assertEqual(result['queries_dispatched'], 3)
            self.assertEqual(result['step_observations']['mode_counts']['rows'], rows)
            self.assertNotIn('recipes', result); self.assertIn('STOP\n', stream.sent)

    def test_metadata_mismatch_stops_before_any_data(self):
        result, _, ok = self.inspect(lambda d: d['columns'][0].__setitem__(4,0))
        self.assertFalse(ok); self.assertEqual(result['queries_dispatched'],2)

    def test_recipe_direction_count_bounds_null_and_sentinel(self):
        _, _, expected, data, _ = partner_fixture()
        profile = expected['profile']; counts = m.parse_mode_counts([[0,1000],[1,1000],[2,1000]])
        self.assertEqual(len(m.parse_partner_recipes([data['partner_recipes'][0]]*1000,profile,counts)),1000)
        for rows in ([data['partner_recipes'][0]]*1001, [[2,888,0,999,0,901]], [[1,208,0,777,0,901]],
                     [[0,1,0,9,None,901]], [[2,208,0,777,0,0]], [[3,208,0,777,0,901]]):
            with self.assertRaises(ValueError): m.parse_partner_recipes(rows,profile,counts)
        with self.assertRaises(ValueError): m.parse_partner_recipes(data['partner_recipes'],profile,[])
        result, _, ok = self.inspect(lambda d: d.update(partner_recipes=[d['partner_recipes'][0]]*1001))
        self.assertFalse(ok); self.assertEqual(result['queries_dispatched'],4)
        self.assertEqual(result['step_observations']['partner_recipes']['row_count'],1001)

    def test_related_integrity_missing_duplicate_drift_irrelevant_null_overflow(self):
        mutations = [lambda d:d['related_monsters'].pop(), lambda d:d['related_monsters'].pop(4),
            lambda d:d['related_monsters'][0].__setitem__(1,2),
            lambda d:d['related_monsters'][4].__setitem__(2,None),
            lambda d:d['related_monsters'].append([902,8,1,0]),
            lambda d:d['related_monsters'].insert(0,d['related_monsters'][0]),
            lambda d:d.update(related_monsters=[d['related_monsters'][0]]*1001)]
        for mutate in mutations:
            result, _, ok = self.inspect(mutate)
            self.assertFalse(ok); self.assertEqual(result['queries_dispatched'],5)
            self.assertNotIn('related_monsters',result)

    def test_unknown_exit_and_final_source_drift_remain_provisional(self):
        for kwargs in (dict(broken=True),dict(drift=True)):
            result, stream, ok = self.inspect(**kwargs)
            self.assertFalse(ok); self.assertTrue(result['observation_provisional'])
            self.assertFalse(result['inspection_complete']); self.assertTrue(stream.closed)

    def test_frozen_real_archive_reverified_against_git_and_current_head_independent(self):
        args, _, _, _, _ = partner_fixture()
        report = json.loads(args.schema_report.read_text())
        args.offline_state_sha256 = report['offline_file_sha256']
        self.assertNotEqual(args.source_commit, report['source_commit'])
        self.assertEqual(m.frozen_partner_profile(args), report['configuration'])
        args.schema_report_sha256 = '0'*64
        with self.assertRaises(ValueError): m.frozen_partner_profile(args)

    def test_lease_and_preflight_are_bound_without_credentials_registry_or_network(self):
        args, inputs, expected, _, _ = partner_fixture()
        with patch.object(m,'frozen_partner_profile',return_value=expected['profile']), \
             patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')):
            self.assertEqual(m.read_inputs(args),expected)
            inputs[args.root_lease]['purpose']='T650 only'
            with self.assertRaises(ValueError):m.read_inputs(args)
        argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped',
              '--output',str(ROOT/'var/t655-synthetic/report.json')]
        for key,value in vars(args).items():
            if value is not None:argv.extend(['--'+key.replace('_','-'),str(value)])
        with contextlib.ExitStack() as stack:
            for target,name in ((m.prior,'load_credentials'),(m.safe,'persistent_epoch'),
                                (m.shared,'ConsoleStream'),(m.shared,'ReportWriter')):
                stack.enter_context(patch.object(target,name,side_effect=AssertionError(name)))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={}))
            stack.enter_context(patch.object(m,'verify_source_commit',return_value=None))
            stack.enter_context(patch.object(m,'read_inputs',return_value=expected))
            stack.enter_context(patch.object(m.prior,'no_symlink',side_effect=lambda p:p))
            stack.enter_context(patch.object(m.prior,'validate_output',return_value=ROOT/'var/t655-synthetic/report.json'))
            output=stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            self.assertEqual(m.main(argv),0)
            self.assertEqual(json.loads(output.getvalue())['maximum_queries'],6)

    def test_external_report_tamper_and_frozen_git_mismatch_are_refused(self):
        args, _, _, _, _ = partner_fixture()
        report = json.loads(args.schema_report.read_text())
        args.offline_state_sha256 = report['offline_file_sha256']
        with tempfile.TemporaryDirectory() as directory:
            args.schema_report = Path(directory)/'schema.json'
            report['configuration']['schema'] = 'Forged'
            args.schema_report.write_text(json.dumps(report))
            with self.assertRaises(ValueError): m.frozen_partner_profile(args)
        args.schema_report = ROOT/m.SCHEMA_ARCHIVE
        with patch.object(m.subprocess, 'run') as git:
            git.return_value.stdout = b'changed frozen source'
            with self.assertRaises(ValueError): m.frozen_partner_profile(args)


if __name__ == '__main__': unittest.main()
