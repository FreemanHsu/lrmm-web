"""T1001 synthetic/offline only; console, credentials and gateway are mocked."""
import _paths
import copy
import hashlib
import importlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import check_owner_cleanse_configuration as checker
from owner_cleanse_profiles import (CURRENT_CONFIGURATION_VERIFIED,
                                    ORIGINAL_EVIDENCE, profile, validated_profile)
from owner_cleanse_codec import owner_cleanse_request, owner_cleanse_alarm
from pet_heal_intent import pet_heal_request
from skill_cast import self_heal_request, skill_alarm

ROOT = Path(__file__).resolve().parents[2]


def alarm(caster=3, target=3, entity=22, result=1, skill=25, tail=0):
    return struct.pack('<BHBHH', 0x99, caster << 13 | target << 10 | entity,
                       result, skill, tail)


class Integer(int):
    pass


class OwnerCleanseProfileTests(unittest.TestCase):
    def test_three_candidates_match_original_bytes_without_authorization(self):
        raw = (ROOT / ORIGINAL_EVIDENCE).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), checker.SOURCE_SHA)
        source = json.loads(raw)
        self.assertIs(CURRENT_CONFIGURATION_VERIFIED, False)
        self.assertIs(source['current_configuration_verified'], False)
        self.assertIs(source['live_verified'], False)
        self.assertEqual(source['property']['property']['effectIndex'], 10)
        self.assertEqual(len(source['data']), 3)
        for record, (level, mp, sp, cooldown) in zip(
                source['data'], ((1, 40, 18, 3000), (2, 50, 39, 4000),
                                 (3, 60, 63, 5000))):
            row = bytes.fromhex(record['hex'])
            self.assertEqual(hashlib.sha256(row).hexdigest(), record['sha256'])
            self.assertEqual(record['offset'], 2000 + (level - 1) * 16)
            self.assertEqual(struct.unpack('<6BHII', row),
                             (255, 25, level, mp, 8, 0, sp, 0, cooldown))
            expected = dict(skill=25, level=level, target='self_or_owned_pet',
                            mp_cost=mp, max_distance=8, duration_ms=0,
                            cooldown_ms=cooldown)
            self.assertEqual(profile(level), expected)
            self.assertEqual(validated_profile(expected), expected)

    def test_explicit_level_exact_fields_types_and_isolated_copies(self):
        with self.assertRaises(TypeError):
            profile()
        for value in (None, True, False, -1, 0, 4, 17, 25, 1.0, '1', [], {}, Integer(1)):
            self.assertIsNone(profile(value))
        class Dictionary(dict):
            pass
        expected = profile(1)
        invalid = [None, {}, Dictionary(expected), expected | {'verified': True},
                   expected | {'target': 'monster'}, expected | {'skill': 17}]
        for key, value in expected.items():
            invalid.append({k: v for k, v in expected.items() if k != key})
            if type(value) is int:
                invalid.extend(expected | {key: changed} for changed in
                               (True, float(value), str(value), value + 1, Integer(value)))
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validated_profile(value)
        candidate = profile(2)
        validated = validated_profile(candidate)
        candidate['skill'] = 17
        validated['mp_cost'] = 0
        self.assertEqual(profile(2)['skill'], 25)
        self.assertEqual(profile(2)['mp_cost'], 50)


class OwnerCleanseCodecTests(unittest.TestCase):
    def test_all_entities_and_four_kinds_exact_identity_wire(self):
        # Explicitly fabricated identity, not an account read or a sent packet.
        uid, character_slot = 0x12345678, 2
        identity = bytes.fromhex('7856341202')
        for kind in range(4):
            for entity in range(1024):
                raw = owner_cleanse_request(kind, entity, uid, character_slot)
                self.assertEqual(raw, bytes((0x98, 3, 25, kind))
                                 + entity.to_bytes(2, 'little') + identity)
                previous = (self_heal_request(entity, identity) if kind == 3
                            else pet_heal_request(entity, kind, identity))
                self.assertEqual(raw, previous[:2] + bytes((25,)) + previous[3:])

    def test_private_identity_boundaries_and_no_default_or_coercion(self):
        for uid in (0, 1, 255, 256, 0x12345678, 0xffffffff):
            for slot in range(3):
                self.assertEqual(owner_cleanse_request(3, 1023, uid, slot)[6:],
                                 uid.to_bytes(4, 'little') + bytes((slot,)))
        for index, upper in enumerate((3, 1023, 0xffffffff, 2)):
            for value in (-1, upper + 1, True, False, 0.0, '0', None,
                          [], {}, b'\0', Integer(0)):
                args = [3, 22, 0x12345678, 2]
                args[index] = value
                with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                    owner_cleanse_request(*args)
        for args in ((), (3,), (3, 22), (3, 22, 0x12345678)):
            with self.assertRaises(TypeError):
                owner_cleanse_request(*args)
        with self.assertRaises(TypeError):
            owner_cleanse_request(3, 22, 0x12345678, 2, skill=17)

    def test_every_result_and_tail_stays_opaque_for_self_and_pets(self):
        for kind in range(4):
            for result in range(256):
                for tail in (0, 1, 0x1234, 65535):
                    raw = alarm(target=kind, result=result, tail=tail)
                    self.assertEqual(owner_cleanse_alarm(raw),
                                     dict(caster_kind=3, target_kind=kind,
                                          target_id=22, raw_result=result, skill=25))
                    self.assertEqual(owner_cleanse_alarm(raw), skill_alarm(raw))
        for entity in (0, 1, 1023):
            self.assertEqual(owner_cleanse_alarm(alarm(entity=entity))['target_id'], entity)

    def test_other_families_malformed_packets_and_mutable_isolation(self):
        raw = alarm(tail=65535)
        invalid = [raw[:n] for n in range(8)] + [raw + b'\0', raw * 2]
        invalid += [bytes((op,)) + raw[1:] for op in range(256) if op != 0x99]
        invalid += [alarm(caster=k) for k in range(8) if k != 3]
        invalid += [alarm(target=k) for k in range(4, 8)]
        invalid += [alarm(skill=k) for k in range(32) if k != 25]
        invalid += [alarm(skill=k) for k in (32, 255, 65535)]
        invalid += [None, True, 8, 8.0, raw.hex(), list(raw), memoryview(raw), {}]
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                owner_cleanse_alarm(value)
        mutable = bytearray(raw)
        parsed = owner_cleanse_alarm(mutable)
        self.assertEqual(mutable, raw)
        mutable[:] = b'\xff' * 8
        self.assertEqual(parsed, skill_alarm(raw))


class OwnerCleanseConfigurationTests(unittest.TestCase):
    def test_contract_pins_and_equivalent_fixed_numeric_name_projection(self):
        original = checker.contract()
        self.assertFalse(original['executed'])
        self.assertTrue(original['sql'].endswith('ORDER BY d.level LIMIT 4;'))
        self.assertTrue(original['name_sql'].endswith('WHERE skillIndex=25 LIMIT 2;'))
        self.assertTrue(checker.matches(original['expected']))
        self.assertTrue(checker.name_matches([[25, 1, 1, 1, 1]]))
        # Expected literal bytes come from the independently pinned T999 row.
        for field, literal in zip(('name', 'targetClass', 'pkTargetClass'),
                                  original['name_expected'][0][1:4]):
            self.assertIn("COALESCE(CAST(HEX(" + field + ") AS BINARY)=CAST('"
                          + literal + "' AS BINARY),-1)", checker.NAME_SQL)
        self.assertTrue(checker.NAME_SQL.endswith('WHERE skillIndex=25 LIMIT 2;'))
        for constant in ('SOURCE_SHA', 'QUERY_SHA'):
            with patch.object(checker, constant, '0' * 64):
                with self.assertRaisesRegex(ValueError, 'skill25 contract changed'):
                    checker.contract()

    def test_every_configuration_cell_and_name_result_rejects_drift(self):
        for expected, validator in ((checker.contract()['expected'], checker.matches),
                                     ([[25, 1, 1, 1, 1]], checker.name_matches)):
            for row in range(len(expected)):
                for col in range(len(expected[row])):
                    for value in (expected[row][col] + 1, None, -1, True,
                                  float(expected[row][col]), str(expected[row][col]),
                                  Integer(expected[row][col])):
                        changed = copy.deepcopy(expected)
                        changed[row][col] = value
                        with self.subTest(row=row, col=col, value=value):
                            self.assertFalse(validator(changed))
            invalid = [None, {}, tuple(expected), expected + [expected[-1]], []]
            if len(expected) > 1:
                invalid += [expected[::-1], [expected[0]] * len(expected)]
            for i in range(len(expected)):
                invalid.append(expected[:i] + expected[i + 1:])
                for row in (tuple(expected[i]), expected[i][:-1], expected[i] + [0]):
                    changed = copy.deepcopy(expected)
                    changed[i] = row
                    invalid.append(changed)
            for rows in invalid:
                self.assertFalse(validator(rows))

    def test_import_and_help_have_no_operational_side_effects(self):
        with (patch.object(checker, 'load_credentials') as credentials,
              patch.object(checker, 'offline') as offline,
              patch.object(checker, 'run_fixed_query') as run,
              patch.object(checker.subprocess, 'check_output') as process,
              patch('sys.argv', ['checker', '--help']),
              patch('sys.stdout', new_callable=io.StringIO)):
            with self.assertRaises(SystemExit) as stopped:
                checker.main()
            self.assertEqual(stopped.exception.code, 0)
            for mocked in (credentials, offline, run, process):
                mocked.assert_not_called()
        with (patch('check_inventory_save.load_credentials') as credentials,
              patch('check_enchant_result_save.offline') as offline,
              patch('owned_console_query.run_fixed_query') as run,
              patch.object(checker.subprocess, 'check_output') as process):
            importlib.reload(checker)
            for mocked in (credentials, offline, run, process):
                mocked.assert_not_called()
        importlib.reload(checker)

    def run_main_mocked(self, output, replies, *, guard_error=None):
        with (patch('sys.argv', ['checker', '--setup-doc', 'unused', '--output',
                                str(output), '--expected-epoch', '42']),
              patch.object(checker, 'load_credentials', return_value='mock-private') as credentials,
              patch.object(checker, 'offline', side_effect=guard_error) as offline,
              patch.object(checker.subprocess, 'check_output', return_value='mock-sha\n'),
              patch.object(checker, 'run_fixed_query', side_effect=replies) as run,
              patch('builtins.print')):
            code = checker.main()
        return code, json.loads(output.read_text()), credentials, offline, run

    def output_directory(self):
        directory = ROOT / 'var/t1001'
        directory.mkdir(parents=True, exist_ok=True)
        return tempfile.TemporaryDirectory(dir=directory)

    def replies(self):
        return [dict(tabular_rows=checker.contract()['expected'], console_logged_out=True),
                dict(tabular_rows=[[25, 1, 1, 1, 1]], console_logged_out=True)]

    def test_root_execution_only_two_fixed_queries_with_guards_mocked(self):
        with self.output_directory() as temporary:
            code, report, credentials, offline, run = self.run_main_mocked(
                Path(temporary) / 'report.json', self.replies())
        self.assertEqual(code, 0)
        self.assertTrue(report['complete'])
        self.assertTrue(report['console_logged_out'])
        self.assertTrue(report['source_hashes_stable'])
        self.assertFalse(report['actual_game_server'])
        self.assertEqual(offline.call_count, 3)
        credentials.assert_called_once_with(Path('unused'))
        queries = (checker.contract()['sql'], checker.NAME_SQL)
        self.assertEqual(run.call_count, 2)
        for called, query in zip(run.call_args_list, queries):
            self.assertEqual(called.args, ('mock-private', query))
            self.assertEqual(called.kwargs, dict(allowed_queries=queries))

    def test_no_success_on_bad_rows_logout_exception_or_offline_guard(self):
        for failure_index in range(2):
            for failure in ('rows', 'logout', 'exception'):
                replies = self.replies()
                if failure == 'rows':
                    replies[failure_index]['tabular_rows'] = []
                elif failure == 'logout':
                    replies[failure_index]['console_logged_out'] = False
                else:
                    replies[failure_index] = RuntimeError('do not expose private diagnostic')
                with self.output_directory() as temporary:
                    code, report, _, _, run = self.run_main_mocked(
                        Path(temporary) / 'report.json', replies)
                self.assertEqual(code, 1)
                self.assertFalse(report['complete'])
                self.assertEqual(run.call_count, failure_index + 1)
                self.assertNotIn('private diagnostic', json.dumps(report))
                if failure != 'rows':
                    self.assertFalse(report['console_logged_out'])
        with self.output_directory() as temporary:
            code, report, _, _, run = self.run_main_mocked(
                Path(temporary) / 'report.json', self.replies(),
                guard_error=[None, ValueError('offline changed')])
        self.assertEqual(code, 1)
        self.assertFalse(report['complete'])
        self.assertEqual(run.call_count, 1)

    def test_source_drift_after_queries_prevents_complete(self):
        read_bytes = Path.read_bytes
        checker_reads = 0

        def drift(path):
            nonlocal checker_reads
            raw = read_bytes(path)
            if path == Path(checker.__file__):
                checker_reads += 1
                if checker_reads > 1:
                    return raw + b'\n# synthetic hash drift only\n'
            return raw

        with self.output_directory() as temporary:
            with patch.object(Path, 'read_bytes', drift):
                code, report, _, _, run = self.run_main_mocked(
                    Path(temporary) / 'report.json', self.replies())
        self.assertEqual(code, 1)
        self.assertFalse(report['complete'])
        self.assertFalse(report['source_hashes_stable'])
        self.assertTrue(report['console_logged_out'])
        self.assertEqual(run.call_count, 2)

    def test_bad_cli_paths_missing_arguments_and_initial_guard_precede_credentials(self):
        with self.output_directory() as temporary:
            existing = Path(temporary) / 'exists.json'
            existing.write_text('preserve')
            output = Path(temporary) / 'new.json'
            normal = ['checker', '--setup-doc', 'unused', '--output', str(output),
                      '--expected-epoch', '42']
            cases = [[], ['--output', str(output)],
                     ['--setup-doc', 'unused', '--output', str(existing), '--expected-epoch', '42'],
                     ['--setup-doc', 'unused', '--output', '/tmp/t1001-outside.json', '--expected-epoch', '42'],
                     ['--setup-doc', 'unused', '--output', str(output), '--expected-epoch', '-1']]
            for args in cases:
                with (patch('sys.argv', ['checker'] + args),
                      patch('sys.stderr', new_callable=io.StringIO),
                      patch.object(checker, 'load_credentials') as credentials,
                      patch.object(checker, 'offline') as offline,
                      patch.object(checker, 'run_fixed_query') as run):
                    with self.assertRaises(SystemExit):
                        checker.main()
                    for mocked in (credentials, offline, run):
                        mocked.assert_not_called()
            self.assertEqual(existing.read_text(), 'preserve')
            with (patch('sys.argv', normal),
                  patch.object(checker, 'load_credentials') as credentials,
                  patch.object(checker, 'run_fixed_query') as run,
                  patch.object(checker, 'offline', side_effect=ValueError('offline changed'))):
                with self.assertRaises(ValueError):
                    checker.main()
                credentials.assert_not_called()
                run.assert_not_called()
                self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
