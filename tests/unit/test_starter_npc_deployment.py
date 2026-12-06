"""T211 offline mocks: no actual HTTP, console, credentials, processes or Lua."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_starter_npc_deployment as check
import research_starter_npc_binding as binding
sys.path.pop(0)


def deployment_rows():
    return [dict(pid=pid, root_hex=root.encode().hex(), name_hex=row['file'].encode().hex(),
                 sha256=row['sha256'], candidate_295_literals=0)
            for pid, root in zip((4894, 4895), sorted(check.EXPECTED_ROOTS))
            for row in binding.reference_files()]


def responses(image=False):
    payloads = [dict(npc_scripts=deployment_rows()), dict(tabular_rows=[check.EXPECTED_NPC.copy()])]
    if image:
        payloads.append(dict(fingerprints=[dict(path=path, sha256=check.ZONE_SHA) for path in
            ('/proc/4894/exe', '/proc/4895/exe', '/root/mm2/server/zs1/ZoneServer')]))
    return [dict(read_only=True, console_logged_out=True, **payload) for payload in payloads]


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.sources = {'safe.py': '0' * 64}
        self.fingerprints = self.stack.enter_context(patch.object(check, 'source_fingerprints', return_value=self.sources))
        self.state = self.stack.enter_context(patch.object(check, 'offline_state', side_effect=check.expected_offline))
        self.credentials = dict(system_user='SECRET', system_password='SECRET', db_user='SECRET', db_password='SECRET')
        self.load = self.stack.enter_context(patch.object(check, 'load_credentials', return_value=self.credentials))
        self.console = self.stack.enter_context(patch.object(check, 'run_console', side_effect=responses()))
        self.result = dict(status='running', console_logged_out=False,
                           deployment_matches_reference=False, npc_configuration_matches=False)

    def inspect(self, image=False):
        check.inspect(self.result, self.sources, Path('unused'), image)

    def assert_no_claims(self):
        for key in ('servers', 'npc', 'images', 'source_sha256_end'):
            self.assertNotIn(key, self.result)
        self.assertFalse(self.result['deployment_matches_reference'])
        self.assertFalse(self.result['npc_configuration_matches'])

    def test_success_exact_two_reads_and_memory_cleanup(self):
        self.inspect()
        self.assertEqual(self.result['status'], 'disk_configuration_observed')
        self.assertEqual(self.result['console_reads'], 2)
        self.assertEqual(self.console.call_count, 2)
        self.assertEqual(self.state.call_count, 6)
        calls = [call.args[0] for call in self.console.call_args_list]
        self.assertEqual(calls[0]['operation'], 'npc_deployment')
        self.assertEqual(calls[1]['query'], check.QUERY)
        self.assertTrue(all(c['logout_existing'] is True for c in calls))
        self.assertEqual(self.credentials, {})
        self.assertNotIn('SECRET', json.dumps(self.result))
        self.assertNotIn('/root/mm2', json.dumps(self.result))

    def test_optional_third_read_binds_same_zone_pids(self):
        self.console.side_effect = responses(True)
        self.inspect(True)
        self.assertEqual(self.console.call_count, 3)
        self.assertEqual(self.state.call_count, 8)
        self.assertEqual(self.console.call_args.args[0]['operation'], 'server_fingerprint')
        self.assertEqual([r['pid'] for r in self.result['images']['processes']], [4894, 4895])

    def test_incorrect_initial_offline_refuses_before_credentials(self):
        for mutation in ({'epoch': 7}, {'retry': 1}, {'ready': True}, {'connected': True},
                         {'transport': {'last_close': {'epoch': 5, 'complete': True, 'roles': ['zone']}}}):
            self.state.side_effect = None
            self.state.return_value = dict(check.expected_offline(), **mutation)
            with self.assertRaises(ValueError):
                self.inspect()
        self.load.assert_not_called()
        self.console.assert_not_called()

    def test_each_before_and_after_guard_aborts_without_next_read(self):
        # Six ordered samples: initial, before/after deployment, before/after SQL, final.
        for bad_index in range(1, 6):
            with self.subTest(bad_index=bad_index):
                states = [check.expected_offline() for _ in range(6)]
                states[bad_index]['epoch'] = 8
                self.state.side_effect = states
                self.console.reset_mock(side_effect=True)
                self.console.side_effect = responses()
                self.result = dict(deployment_matches_reference=False, npc_configuration_matches=False)
                with self.assertRaises(ValueError):
                    self.inspect()
                self.assertEqual(self.console.call_count, (bad_index + 0) // 2)
                self.assert_no_claims()

    def test_logout_missing_stops_no_retry_and_clears_credentials(self):
        values = responses()
        values[0]['console_logged_out'] = False
        self.console.side_effect = values
        with self.assertRaises(ValueError):
            self.inspect()
        self.assertEqual(self.console.call_count, 1)
        self.assertEqual(self.credentials, {})
        self.assert_no_claims()

    def test_console_failure_does_not_retry(self):
        self.console.side_effect = RuntimeError('SECRET from transport')
        with self.assertRaises(RuntimeError):
            self.inspect()
        self.assertEqual(self.console.call_count, 1)
        self.assertEqual(self.credentials, {})
        self.assert_no_claims()

    def test_source_drift_after_read_aborts_before_sql(self):
        def first_read(payload):
            self.fingerprints.return_value = {'safe.py': 'changed'}
            return responses()[0]
        self.console.side_effect = first_read
        with self.assertRaises(ValueError):
            self.inspect()
        self.assertEqual(self.console.call_count, 1)
        self.assert_no_claims()

    def test_fixed_select_and_strict_config_shape(self):
        self.assertEqual(check.QUERY, 'SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE idx=383;')
        for rows in ([], [[383, 51, 130, 134, 152]], [check.EXPECTED_NPC] * 2,
                     [[True, 51, 130, 134, 151]], [[383, 51, 130, 134, 151, 0]]):
            with self.assertRaises(ValueError):
                check.validate_npc(rows)

    def test_missing_changed_duplicate_unreviewed_script_rejected(self):
        original = deployment_rows()
        bad = [original[:-1], original + original[:1]]
        changed = copy.deepcopy(original)
        changed[0]['sha256'] = '0' * 64
        bad.append(changed)
        duplicate = copy.deepcopy(original)
        duplicate[0] = duplicate[1]
        bad.append(duplicate)
        changed_root = copy.deepcopy(original)
        changed_root[0]['root_hex'] = b'/root/mm2/server/unknown/script'.hex()
        bad.append(changed_root)
        for rows in bad:
            with self.assertRaises(ValueError):
                check.validate_deployment(rows)

    def test_image_mismatch_cannot_publish_prior_reads(self):
        values = responses(True)
        values[2]['fingerprints'][0]['path'] = '/proc/1234/exe'
        self.console.side_effect = values
        with self.assertRaises(ValueError):
            self.inspect(True)
        self.assert_no_claims()

    def test_cli_requires_all_optins_and_never_echoes_bad_arguments(self):
        for argv in ([], ['--query', 'SECRET'], ['--print-source-digest', '--gateway-pid', '31196'],
                     ['--source-commit', 'SECRET']):
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                self.assertEqual(check.main(argv), 1)
            self.assertNotIn('SECRET', stream.getvalue())
        self.load.assert_not_called()
        self.console.assert_not_called()

    def test_cli_sanitizes_failure_and_differentiates_loaded_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'report.json'
            args = ['--exclusive-root-lease', '--read-only', '--gateway-pid', '31196',
                    '--loaded-source-commit', '665360d', '--source-commit', '6168fa8',
                    '--source-digest', check.source_digest(self.sources), '--setup-doc', 'unused',
                    '--output', str(out)]
            self.console.side_effect = RuntimeError('SECRET raw console output')
            with patch.object(check, 'validate_output', return_value=out), contextlib.redirect_stdout(io.StringIO()) as stream:
                self.assertEqual(check.main(args), 1)
            report = json.loads(out.read_text())
            self.assertNotIn('SECRET', out.read_text() + stream.getvalue())
            self.assertEqual(report['gateway_loaded_commit_attested'], '665360d')
            self.assertEqual(report['tool_disk_commit_attested'], '6168fa8')
            self.assertFalse(report['vm_binding_verified'])
            self.assertFalse(report['choice2_enabled'])
            self.assertEqual(report['error'], 'inspection_failed')

    def test_output_must_be_new_var_json(self):
        for path in (ROOT / 'docs/evidence/wrong.json', ROOT / 'var/wrong.txt', Path(__file__)):
            with self.assertRaises(ValueError):
                check.validate_output(path)
        self.assertEqual(check.validate_output(ROOT / 'var/t211-not-written-test.json'),
                         ROOT / 'var/t211-not-written-test.json')


class StaticTests(unittest.TestCase):
    def test_pinned_manifest_has_125_unique_entries(self):
        rows = binding.reference_files()
        self.assertEqual(len(rows), 125)
        self.assertEqual(binding.digest(rows), binding.REFERENCE)

    def test_manifest_change_rejected(self):
        with patch.object(binding, 'MANIFEST_FILE_SHA', '0' * 64), self.assertRaises(ValueError):
            binding.reference_files()

    def test_source_lexer_distinguishes_strings_comments_and_candidates(self):
        source = b'''-- function NPC_QUEST_383() end\nlocal s="NPC_QUEST_383 = rawset"\n--[=[ setfenv ]=]\nfunction NPC_QUEST_383() end\n_G["NPC_QUEST_383"]=value'''
        result = binding.inspect_source(source)
        self.assertEqual(len(result['explicit_bindings']), 1)
        self.assertEqual(result['dynamic_names'], ['_G'])
        self.assertEqual(result['table_write_analysis'], 'not_parsed')
        for value in (b'"unterminated', b'--[=[unterminated', b'\x81'):
            with self.assertRaises((ValueError, UnicodeDecodeError)):
                binding.inspect_source(value)

    def test_recursive_bytecode_bindings_and_dynamic_sites(self):
        proto = dict(offset=12, code=[7, 5 | (1 << 14), 9],
                     constants=[binding.TARGET, 'rawset'], children=[])
        proto['children'].append(dict(offset=40, code=[7], constants=[binding.TARGET], children=[]))
        class Reader:
            def __init__(self, data): self.pos = len(data)
            def prototype(self): return proto
        with patch.object(binding, 'Lua51Reader', Reader):
            result = binding.inspect_bytecode(b'fixture')
        self.assertEqual(len(result['explicit_bindings']), 2)
        self.assertEqual(result['dynamic_names'], ['rawset'])
        self.assertEqual(result['settable_count'], 1)

    def test_static_failure_suppresses_error_text(self):
        with patch.object(binding, 'audit', side_effect=RuntimeError('SECRET')), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(binding.main(), 1)
        self.assertNotIn('SECRET', out.getvalue())


if __name__ == '__main__':
    unittest.main()
