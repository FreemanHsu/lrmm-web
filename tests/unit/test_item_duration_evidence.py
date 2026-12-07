"""T252 archive verification only; no actual reward or live state is read."""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import research_item_duration as evidence


def window(label):
    return next(w for w in evidence.WINDOWS if w['label'] == label)


def at(label, address, size):
    w = window(label)
    offset = address - w['start']
    if offset < 0 or offset + size > w['end'] - w['start']:
        raise AssertionError('Address outside archived window')
    return bytes.fromhex(w['hex'])[offset:offset + size]


class ItemDurationEvidenceTests(unittest.TestCase):
    def test_archive_only_is_self_contained_and_does_not_read_files(self):
        with patch.object(Path, 'open', side_effect=AssertionError('Unexpected read')):
            result = evidence.verify()
        self.assertEqual((result['windows'], result['window_bytes']), (32, 3247))
        self.assertEqual(result['mode'], 'archive-only')
        self.assertFalse(result['actual_connection'])
        self.assertFalse(result['production_model_updated'])
        self.assertFalse(result['actual_sql_public_difference_explained'])

    def test_each_window_tampering_and_inventory_changes_are_rejected(self):
        for i in range(len(evidence.WINDOWS)):
            changed = copy.deepcopy(evidence.WINDOWS)
            changed[i]['hex'] = ('00' if changed[i]['hex'][:2] != '00' else '01') + changed[i]['hex'][2:]
            with self.subTest(label=changed[i]['label']), self.assertRaises(ValueError):
                evidence.verify(windows=changed)
        for changed in (evidence.WINDOWS[:-1], list(reversed(evidence.WINDOWS)), []):
            with self.assertRaises(ValueError):
                evidence.verify(windows=changed)

    def test_full_source_rejects_unpinned_and_unbounded_inputs(self):
        for raw in (b'', b'\x7fELF\x01\x01', 'not bytes', bytearray(b'x'),
                    b'x' * (evidence.MAX_SOURCE_BYTES + 1)):
            with self.subTest(type=type(raw).__name__), self.assertRaises(ValueError):
                evidence.verify(raw)

    def test_configuration_row_is_pinned_to_historical_observation(self):
        raw = (Path(__file__).resolve().parents[2] /
               'docs/evidence/t228-starter-manifest-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), evidence.CONFIG_EVIDENCE_SHA256)
        rows = [r for r in json.loads(raw)['items'] if r['idx'] == 8326]
        self.assertEqual(rows, [evidence.CONFIG_8326])

    def test_key_direct_calls_resolve_to_the_documented_targets(self):
        calls = [
            ('lua_default_override', 0x8078041, 0x80a6530),
            ('new_call', 0x80a65bc, 0x8064dd0),
            ('new_call', 0x80a65f5, 0x80a3ff0),
            ('make_new', 0x8064e9f, 0x804cca8),
            ('add_pocket', 0x80a4102, 0x8064fd0),
            ('add_pocket', 0x80a414b, 0x809f940),
            ('send85', 0x809f9dd, 0x809f6a0),
            ('send68_pocket', 0x809f850, 0x809f6a0),
            ('packet_copy_and_duration', 0x809f778, 0x80652b0),
            ('save_pocket', 0x8057af5, 0x8064760),
            ('save_sql_call', 0x8082fa3, 0x8069fa0),
            ('load_query_call', 0x8060b2b, 0x8060640),
            ('load_duration_and_last', 0x80607dc, 0x8064210),
            ('load_pocket_copy', 0x8060986, 0x8064fd0),
        ]
        for label, address, target in calls:
            with self.subTest(address=hex(address)):
                raw = at(label, address, 5)
                self.assertEqual(raw[0], 0xe8)
                self.assertEqual(address + 5 + struct.unpack('<i', raw[1:])[0], target)

    def test_conversion_pocket_gates_and_unscaled_output_anchors(self):
        self.assertEqual(at('make_new', 0x8064e92, 6), bytes.fromhex('6bc03c894620'))
        self.assertEqual(at('add_pocket', 0x80a4127, 7), bytes.fromhex('80b802d03c0802'))
        branch = at('add_pocket', 0x80a412e, 6)
        self.assertEqual(branch[:2], bytes.fromhex('0f84'))
        self.assertEqual(0x80a4134 + struct.unpack('<i', branch[2:])[0], 0x80a41c1)
        self.assertEqual(at('save_fixed_type2_gate', 0x806478d, 9), bytes.fromhex('80b802d03c0802740a'))
        self.assertEqual(at('load_type_gate', 0x8060908, 7), bytes.fromhex('80b802d03c0802'))
        self.assertEqual(at('packet_copy_and_duration', 0x809f77d, 6), bytes.fromhex('8b45ec894606'))
        self.assertEqual(at('save_pocket', 0x8057b52, 6), bytes.fromhex('8b4320894114'))
        self.assertEqual(at('save_query_duration', 0x8069fb9, 7), bytes.fromhex('8b421489442430'))

    def test_sql_last_check_is_now_and_load_has_explicit_time_columns(self):
        save = bytes.fromhex(window('sql_save')['hex']).rstrip(b'\0').decode()
        load = bytes.fromhex(window('sql_load')['hex']).rstrip(b'\0').decode()
        self.assertIn('%u,NOW(),%d,%d)', save)
        self.assertIn('duration, UNIX_TIMESTAMP(last_check_time)', load)
        self.assertIn('UNIX_TIMESTAMP(NOW())', load)


if __name__ == '__main__':
    unittest.main()
