"""Offline byte contract tests; mutated 66 samples are synthetic, not awards."""
import _paths
import json
import struct
import unittest

from entry import map_entry
from quest_state import (MAX_QUEST_BODY, parse_nickname_update,
                         parse_quest_snapshot, parse_quest_update)


def snapshot(rows):
    return b'\x43' + struct.pack('<H', len(rows)) + b''.join(
        struct.pack('<HB', quest, state) for quest, state in rows)


class QuestCodecTests(unittest.TestCase):
    def test_empty_and_unsorted_full_domains(self):
        self.assertEqual(parse_quest_snapshot(b'\x43\0\0'), {})
        self.assertEqual(parse_quest_snapshot(snapshot([(65535, 255), (0, 0), (161, 2)])),
                         {'65535': 255, '0': 0, '161': 2})

    def test_all_state_bytes_and_u16_id_boundaries(self):
        for state in range(256):
            for quest in (0, 161, 2048, 65535):
                self.assertEqual(parse_quest_update(struct.pack('<BHB', 0x42, quest, state)),
                                 {'quest': quest, 'state': state})
        for nickname in (0, 1, 0x1234, 65535):
            self.assertEqual(parse_nickname_update(struct.pack('<BH', 0x57, nickname)), nickname)

    def test_duplicate_ids_rejected_even_with_same_state(self):
        for rows in ([(161, 1), (161, 2)], [(0, 0), (0, 0)],
                     [(65535, 255), (1, 1), (65535, 255)]):
            with self.assertRaises(ValueError):
                parse_quest_snapshot(snapshot(rows))

    def test_exact_transport_budget_not_business_capacity(self):
        wire = snapshot([(i, i % 256) for i in range(1865)])
        self.assertEqual(len(wire), MAX_QUEST_BODY)
        self.assertEqual(len(parse_quest_snapshot(wire)), 1865)
        with self.assertRaises(ValueError):
            parse_quest_snapshot(snapshot([(i, 0) for i in range(1866)]))
        with self.assertRaises(ValueError):
            parse_quest_snapshot(wire + b'\0')

    def test_every_truncation_tail_and_wrong_opcode_rejected(self):
        for parser, wire in ((parse_quest_snapshot, snapshot([(161, 2), (65535, 255)])),
                             (parse_quest_update, b'\x42\xa1\0\x02'),
                             (parse_nickname_update, b'\x57\x01\0')):
            for end in range(len(wire)):
                with self.subTest(parser=parser.__name__, end=end), self.assertRaises(ValueError):
                    parser(wire[:end])
            for bad in (wire + b'\0', b'\0' + wire[1:]):
                with self.assertRaises(ValueError):
                    parser(bad)

    def test_snapshot_count_mismatch(self):
        for wire in (b'\x43\x01\0', b'\x43\0\0\0\0\0', b'\x43\xff\xff'):
            with self.assertRaises(ValueError):
                parse_quest_snapshot(wire)

    def test_bytes_and_bytearray_only_and_detached_results(self):
        for parser, wire in ((parse_quest_snapshot, snapshot([(161, 2)])),
                             (parse_quest_update, b'\x42\xa1\0\x02'),
                             (parse_nickname_update, b'\x57\x01\0')):
            for bad in (None, '430000', list(wire), memoryview(wire), 3, True):
                with self.assertRaises(ValueError):
                    parser(bad)
            source = bytearray(wire)
            parsed = parser(source)
            source[-1] ^= 255
            self.assertEqual(parsed, parser(wire))
        first = parse_quest_snapshot(snapshot([(161, 2)]))
        first['161'] = 255
        self.assertEqual(parse_quest_snapshot(snapshot([(161, 2)])), {'161': 2})


class EntryNicknameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        packets = json.loads((_paths.ROOT / 'tests/fixtures/entry-packets.json').read_text())
        cls.wire = next(bytes.fromhex(p['data']) for p in packets if p['data'].startswith('66'))

    def test_original_fixture_uses_exact_record_offset(self):
        self.assertEqual(map_entry(self.wire, 1)['player']['nickname'],
                         int.from_bytes(self.wire[111:113], 'little'))

    def test_synthetic_title_boundaries_leave_all_other_fields_unchanged(self):
        original = map_entry(self.wire, 1)
        for value in (0, 1, 0x1234, 65535):
            wire = bytearray(self.wire)
            wire[111:113] = struct.pack('<H', value)
            parsed = map_entry(wire, 1)
            self.assertEqual(parsed['player']['nickname'], value)
            parsed['player']['nickname'] = original['player']['nickname']
            self.assertEqual(parsed, original)

    def test_valid_title_does_not_hide_truncated_or_trailing_entry(self):
        wire = bytearray(self.wire)
        wire[111:113] = b'\x34\x12'
        for end in range(len(wire)):
            with self.assertRaises((ValueError, IndexError)):
                map_entry(wire[:end], 1)
        with self.assertRaises(ValueError):
            map_entry(wire + b'\0', 1)


if __name__ == '__main__':
    unittest.main()
