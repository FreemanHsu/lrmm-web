"""Synthetic boundary packets; only the explicitly identified old 44 is real."""
import _paths
import hashlib
import json
from pathlib import Path
import struct
import unittest
from pet_synthesis_technique import (parse_synthesis_techniques,
                                     validate_synthesis_technique_growth)


def result(skill, experience, resource=300):
    return b'\xa3' + struct.pack('<HBBH', resource, 0, skill, experience)


class SynthesisTechniqueTests(unittest.TestCase):
    def test_historical_entry_44_is_separate_from_66(self):
        raw = (Path(__file__).resolve().parents[1] / 'fixtures/entry-packets.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         'b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a')
        packets = json.loads(raw)
        packets44 = [bytes.fromhex(row['data']) for row in packets if row['op'] == 0x44]
        self.assertEqual(len(packets44), 1)
        self.assertEqual(parse_synthesis_techniques(packets44[0]), [0] * 10)
        packet66 = next(bytes.fromhex(row['data']) for row in packets if row['op'] == 0x66)
        with self.assertRaises(ValueError):
            parse_synthesis_techniques(packet66)

    def test_ten_slots_endianness_raw_u16_and_isolation(self):
        values = [0, 1, 255, 256, 257, 9997, 9998, 9999, 10000, 65535]
        packet = bytearray(b'\x44\x0a' + struct.pack('<10H', *values))
        decoded = parse_synthesis_techniques(packet)
        packet[2:4] = b'\xff\xff'
        self.assertEqual(decoded, values)

    def test_no_partial_or_variant_snapshot(self):
        valid = b'\x44\x0a' + bytes(20)
        for packet in [None, [], valid.hex(), *[valid[:n] for n in range(22)],
                       valid + b'\0', b'\x44\x09' + bytes(20), b'\x44\x0b' + bytes(20),
                       b'\x66\x0a' + bytes(20)]:
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                parse_synthesis_techniques(packet)

    def test_success_failure_every_index_only_actual_slot_changes(self):
        before = list(range(500, 510))
        for skill in range(1, 11):
            for resource, increment in [(300, 2), (0, 1)]:
                after = validate_synthesis_technique_growth(before,
                    result(skill, before[skill - 1] + increment, resource), expected_skill=skill)
                wanted = before.copy()
                wanted[skill - 1] += increment
                self.assertEqual(after, wanted)
                self.assertEqual(before, list(range(500, 510)))
                self.assertIsNot(after, before)

    def test_cap_edges_for_both_outcomes(self):
        for skill in (1, 10):
            for resource, increment in ((300, 2), (0, 1)):
                for old in (0, 9996, 9997, 9998, 9999):
                    before = [0] * 10
                    before[skill - 1] = old
                    actual = min(old + increment, 9999)
                    after = validate_synthesis_technique_growth(before,
                        result(skill, actual, resource), expected_skill=skill)
                    self.assertEqual(after[skill - 1], actual)
                    for wrong in {old, actual - 1, actual + 1, 65535} - {actual}:
                        with self.assertRaises(ValueError):
                            validate_synthesis_technique_growth(before,
                                result(skill, wrong, resource), expected_skill=skill)

    def test_short_tax_rejection_is_unchanged_not_full_failure(self):
        before = list(range(10))
        after = validate_synthesis_technique_growth(before, b'\xa3\0\0', expected_skill=1)
        self.assertEqual(after, before)
        self.assertIsNot(after, before)
        self.assertEqual(validate_synthesis_technique_growth(
            [0] * 10, result(1, 1, 0), expected_skill=1), [1] + [0] * 9)

    def test_unknown_or_mismatched_indices_are_never_zero_based(self):
        for skill in (0, 2, 11, 255):
            with self.assertRaises(ValueError):
                validate_synthesis_technique_growth([0] * 10, result(skill, 2), expected_skill=1)
        for skill in (None, False, True, 0, 11, -1, 1.0, '1'):
            with self.assertRaises(ValueError):
                validate_synthesis_technique_growth([0] * 10, result(1, 2), expected_skill=skill)

    def test_exact_preimage_and_abnormal_experience(self):
        for before in (None, {}, (), [0] * 9, [0] * 11, [False] * 10,
                       ['0'] * 10, [-1] * 10, [65536] * 10, [0.0] * 10):
            with self.assertRaises(ValueError):
                validate_synthesis_technique_growth(before, result(1, 2), expected_skill=1)
        before = [10000] + [0] * 9
        with self.assertRaises(ValueError):
            validate_synthesis_technique_growth(before, result(1, 9999), expected_skill=1)
        self.assertEqual(before, [10000] + [0] * 9)

    def test_malformed_result_never_mutates_input(self):
        before = [0] * 10
        for packet in (b'', b'\xa3', b'\xa3\1\0', b'\xa3\0\0\0',
                       result(1, 2) + b'\0', b'\x44\x0a' + bytes(20)):
            with self.assertRaises(ValueError):
                validate_synthesis_technique_growth(before, packet, expected_skill=1)
            self.assertEqual(before, [0] * 10)


if __name__ == '__main__':
    unittest.main()
