"""Offline character skill parsing: historical entry plus synthetic boundaries."""
import _paths
import hashlib
import json
import struct
import unittest

from skills import skill_list, skill_points


def skill_frame(*records, tail=b'\0' * 4):
    return bytes((0x4a, len(records))) + b''.join(
        struct.pack('<BBH', *record) + tail for record in records)


class SkillListTests(unittest.TestCase):
    def test_historical_snapshot_and_available_points(self):
        raw = (_paths.ROOT / 'tests/fixtures/entry-packets.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         'b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a')
        packets = [bytes.fromhex(row['data']) for row in json.loads(raw)]
        lists = [packet for packet in packets if packet[0] == 0x4a]
        points = [packet for packet in packets if packet[0] == 0x46]
        self.assertEqual(len(lists), 1)
        self.assertEqual(len(points), 1)
        expected = [
            (1, 7, 60), (2, 7, 60), (3, 5, 45), (4, 6, 105),
            (5, 7, 75), (6, 5, 70), (7, 5, 50), (8, 5, 65),
            (11, 1, 20), (12, 2, 45), (13, 2, 45), (23, 3, 75),
            (24, 3, 75), (25, 3, 63), (26, 2, 65), (27, 3, 63),
            (28, 3, 63), (29, 2, 65),
        ]
        self.assertEqual(skill_list(lists[0]), [
            {'skill': skill, 'level': level, 'allocated_sp': sp}
            for skill, level, sp in expected])
        self.assertEqual(skill_points(points[0]), 90)

    def test_empty_snapshot(self):
        self.assertEqual(skill_list(b'\x4a\0'), [])

    def test_literal_offsets_level_zero_and_unsigned_sp(self):
        self.assertEqual(skill_list(bytes.fromhex(
            '4a0201003412000102031f09ffff04050607')), [
                {'skill': 1, 'level': 0, 'allocated_sp': 0x1234},
                {'skill': 31, 'level': 9, 'allocated_sp': 65535},
            ])
        self.assertEqual(skill_list(skill_frame((6, 0, 0))), [
            {'skill': 6, 'level': 0, 'allocated_sp': 0}])

    def test_all_structural_ids_preserve_order_without_usability_claim(self):
        # Includes IDs not verified as usable character skills. Do not truncate
        # to the native client's 20 display slots or infer names/permissions.
        records = [(skill, 1, 0) for skill in range(31, 0, -1)]
        parsed = skill_list(skill_frame(*records))
        self.assertEqual([item['skill'] for item in parsed], list(range(31, 0, -1)))
        self.assertTrue(all(set(item) == {'skill', 'level', 'allocated_sp'}
                            for item in parsed))

    def test_uninitialized_record_tails_are_ignored_and_never_exported(self):
        records = ((6, 5, 70), (30, 0, 65535))
        expected = skill_list(skill_frame(*records))
        for tail in (bytes.fromhex('06180618'), b'\xff' * 4, b'\x12\x34\x56\x78'):
            with self.subTest(tail=tail):
                self.assertEqual(skill_list(skill_frame(*records, tail=tail)), expected)

    def test_every_truncation_and_trailing_bytes_rejected(self):
        frame = skill_frame((1, 0, 1), (6, 5, 70), (31, 9, 65535))
        for length in range(len(frame)):
            with self.subTest(length=length), self.assertRaises(ValueError):
                skill_list(frame[:length])
        for tail in (b'\0', b'\0' * 8):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                skill_list(frame + tail)

    def test_count_mismatch_and_above_wire_limit_rejected(self):
        frame = skill_frame((6, 5, 70))
        for count in (0, 2, 31, 32, 33, 255):
            with self.subTest(count=count), self.assertRaises(ValueError):
                skill_list(bytes((0x4a, count)) + frame[2:])
        for count in (33, 255):
            # Exact length must not bypass the independent count upper bound.
            with self.subTest(full_count=count), self.assertRaises(ValueError):
                skill_list(skill_frame(*[(1, 1, 0)] * count))

    def test_count_32_cannot_satisfy_unique_ids_1_through_31(self):
        records = [(skill, 1, 0) for skill in range(1, 32)]
        with self.assertRaises(ValueError):
            skill_list(skill_frame(*records, (31, 1, 0)))

    def test_invalid_id_level_and_duplicate_rejected_before_any_return(self):
        good = skill_frame((1, 1, 10), (6, 5, 70))
        original = skill_list(good)
        for last in ((0, 1, 0), (32, 1, 0), (255, 1, 0),
                     (31, 10, 0), (31, 255, 0), (1, 1, 10), (6, 0, 0)):
            with self.subTest(last=last):
                snapshot = original
                with self.assertRaises(ValueError):
                    # Assignment is not reached with an invalid final record;
                    # a lazy iterator or partial return would break this guard.
                    snapshot = skill_list(skill_frame((1, 1, 10), (6, 5, 70), last))
                self.assertIs(snapshot, original)
                self.assertEqual(skill_list(good), original)

    def test_bytearray_is_not_mutated_or_retained(self):
        packet = bytearray(skill_frame((6, 5, 70)))
        before = bytes(packet)
        result = skill_list(packet)
        self.assertEqual(bytes(packet), before)
        packet[:] = b'\0' * len(packet)
        self.assertEqual(result, [{'skill': 6, 'level': 5, 'allocated_sp': 70}])
        result[0]['level'] = 0
        self.assertEqual(skill_list(before)[0]['level'], 5)


class SkillPointsTests(unittest.TestCase):
    def test_full_unsigned_little_endian_range(self):
        for value in (0, 1, 90, 255, 256, 0x1234, 65535):
            with self.subTest(value=value):
                self.assertEqual(skill_points(b'\x46' + struct.pack('<H', value)), value)
        self.assertEqual(skill_points(bytes.fromhex('463412')), 0x1234)

    def test_every_truncation_and_trailing_bytes_rejected(self):
        frame = bytes.fromhex('465a00')
        for bad in [frame[:length] for length in range(len(frame))] + [frame + b'\0']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                skill_points(bad)

    def test_bytearray_is_not_mutated_or_retained(self):
        packet = bytearray.fromhex('465a00')
        result = skill_points(packet)
        self.assertEqual(packet, bytearray.fromhex('465a00'))
        packet[1] = 0
        self.assertEqual(result, 90)


class SkillInputValidationTests(unittest.TestCase):
    def test_wrong_opcode_rejected(self):
        for parse, frame in ((skill_list, skill_frame((6, 5, 70))),
                             (skill_points, bytes.fromhex('465a00'))):
            for opcode in range(256):
                if opcode != frame[0]:
                    with self.subTest(parse=parse.__name__, opcode=opcode), self.assertRaises(ValueError):
                        parse(bytes((opcode,)) + frame[1:])

    def test_input_type_rejected_without_coercion(self):
        for parse in (skill_list, skill_points):
            for bad in (None, True, False, 3, 3.0, '', '465a00', [], {},
                        [0x46, 90, 0], (0x46, 90, 0), memoryview(b'\x46\x5a\0')):
                with self.subTest(parse=parse.__name__, bad=bad), self.assertRaises(ValueError):
                    parse(bad)


if __name__ == '__main__':
    unittest.main()
