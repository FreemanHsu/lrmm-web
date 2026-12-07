"""T283: synthetic maps and pinned static evidence; no original files required."""
import _paths
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from build_world import parse_map, xsr_resource
from research_xsr_mapping import FIXTURE, audit_names, evidence, native_decimal_suffix


def map_bytes(names, refs=(0,), tail=b'untouched-tail'):
    header = struct.pack('<B4I2H', 0, 7, 9, 2, 2, 1, 0)
    cells = b''.join(struct.pack('<BHH', i, 100 + i, 200 + i) for i in range(4))
    fields = b''.join(name.ljust(16, b'\0') for name in names)
    assert all(len(name) <= 16 for name in names)
    records = []
    for ref in refs:
        raw = bytearray(34)
        struct.pack_into('<I', raw, 5, ref)
        struct.pack_into('<iiHHH', raw, 11, -100, 300, 8, 2, 6)
        raw[28], raw[30], raw[33] = 0, 2, 1
        records.append(bytes(raw))
    return header + cells + struct.pack('<I', len(names)) + fields + struct.pack('<I', len(refs)) + b''.join(records) + tail


class XsrMappingTest(unittest.TestCase):
    def test_prefix_case_and_minimum_decimal_width(self):
        for name, expected in [('mo1.xsr', 'ob001'), ('ob001.XSR', 'ob001'),
                               ('Mo042.XsR', 'ob042'), ('OB902.xSr', 'ob902'),
                               ('ob1000.xsr', 'ob1000'), ('mo0.xsr', 'ob000')]:
            with self.subTest(name=name):
                self.assertEqual(xsr_resource(name), expected)
                self.assertEqual(parse_map(map_bytes([name.encode()]))['objects'][0]['resource'], expected)

    def test_leading_zeroes_are_decimal_not_literal_or_octal(self):
        for name, expected in [('mo00042.xsr', 'ob042'), ('ob000008.XSR', 'ob008'),
                               ('ob000000000.xsr', 'ob000'), ('mo000001234.xsr', 'ob1234')]:
            self.assertEqual(xsr_resource(name), expected)
            self.assertEqual(xsr_resource(name), f'ob{native_decimal_suffix(name):03d}')

    def test_nine_digits_fit_nul_field_and_signed_decimal(self):
        name = 'ob999999999.xsr'
        self.assertEqual(len(name), 15)
        self.assertEqual(parse_map(map_bytes([name.encode()]))['objects'][0]['resource'], 'ob999999999')

    def test_reject_other_native_spellings_and_paths(self):
        names = ['xx001.xsr', 'ob001.ina', 'ob001', 'ob.xsr', 'ob-1.xsr',
                 'ob+1.xsr', ' ob1.xsr', 'ob1.xsr ', 'ob1.xsr\n',
                 '../ob001.xsr', 'a/ob001.xsr', 'a\\ob001.xsr',
                 'ob1.2.xsr', 'ob1.xsr.xsr', 'mo１.xsr', 'mo١.xsr',
                 'ob1\0.xsr', 'ob2147483647.xsr', 'mo0000000001.xsr']
        for name in names:
            with self.subTest(name=name), self.assertRaises(ValueError):
                xsr_resource(name)

    def test_native_suffix_is_not_a_literal_prefix_replacement(self):
        self.assertEqual(native_decimal_suffix('xx0008.any'), 8)
        self.assertEqual(native_decimal_suffix('a.009.xsr'), 9)
        self.assertEqual(native_decimal_suffix('a/ob001.xsr'), 1)
        for name in ('xx0008.any', 'a.009.xsr', 'a/ob001.xsr'):
            with self.assertRaises(ValueError):
                xsr_resource(name)

    def test_native_model_rejects_unsafe_input(self):
        for name in ('', 'ob.xsr', '123.xsr', 'ob001', 'ob1\0.xsr', 'ob2147483647.xsr'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                native_decimal_suffix(name)

    def test_multiple_names_use_object_table_index(self):
        parsed = parse_map(map_bytes([b'mo008.xsr', b'OB00042.XSR'], (1, 0, 1)))
        self.assertEqual([obj['resource'] for obj in parsed['objects']], ['ob042', 'ob008', 'ob042'])
        self.assertEqual([obj['id'] for obj in parsed['objects']], [0, 1, 2])

    def test_unrelated_map_fields_and_tail_are_preserved(self):
        old = parse_map(map_bytes([b'mo042.xsr']))
        new = parse_map(map_bytes([b'ob042.XSR']))
        self.assertEqual(old, new)
        self.assertEqual(new['ground'], [203])
        self.assertEqual(new['tail'], b'untouched-tail')
        obj = new['objects'][0]
        self.assertEqual([obj[k] for k in ('x', 'y', 'action', 'step', 'speed', 'direction',
                                         'visible', 'file_visible', 'category', 'fade_enabled')],
                         [-100, 300, 8, 2, 6, 0, True, False, 2, True])

    def test_out_of_table_reference_still_fails(self):
        with self.assertRaisesRegex(ValueError, 'outside table'):
            parse_map(map_bytes([b'ob001.XSR'], (1,)))

    def test_unterminated_full_field_is_not_accepted(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported resource name'):
            parse_map(map_bytes([b'ob2147483647.xsr']))

    def test_nul_ends_name_without_consuming_padding(self):
        name = b'ob042.XSR\0junk!!'
        self.assertEqual(parse_map(map_bytes([name]))['objects'][0]['resource'], 'ob042')

    def test_truncated_object_still_fails(self):
        data = map_bytes([b'ob001.XSR'], tail=b'')
        with self.assertRaisesRegex(ValueError, 'Truncated object'):
            parse_map(data[:-1])

    def test_fixture_identity_and_static_dispatch_constants(self):
        report = evidence()
        self.assertFalse(report['original_sources_checked'])
        self.assertEqual((report['code_windows'], report['constant_windows']), (11, 7))
        fixture = json.loads(FIXTURE.read_text())
        constants = {entry['label']: bytes.fromhex(entry['hex']) for entry in fixture['constants']}
        self.assertEqual(struct.unpack('<3I', constants['map_vtable'])[1], 0x431920)
        self.assertEqual(struct.unpack('<I', constants['type8_jump'])[0], 0x45aed1)
        self.assertEqual(constants['object_format'], b'ob%03d.ina\0')
        self.assertEqual(constants['object_directory'], b'.\\Data\\objects\\\0')
        self.assertEqual(constants['path_format'], b'%s%s\0')
        windows = {entry['label']: entry['disassembly'] for entry in fixture['windows']}
        self.assertIn('call 0x431210', windows['name_to_type8'])
        self.assertIn('push 8', windows['name_to_type8'])
        self.assertIn('std ', windows['last_dot_search'])
        self.assertIn('call 0x4f8f53', windows['decimal_suffix'])
        self.assertEqual(windows['skip_names_and_objects'].count('<fseek@plt>'), 2)

    def test_evidence_fixture_mutation_fails_closed(self):
        with patch.object(Path, 'read_bytes', return_value=b'{}'), self.assertRaisesRegex(ValueError, 'Unreviewed evidence'):
            evidence()

    def test_offline_corpus_reports_old_and_new_separately(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / '001.xmp').write_bytes(map_bytes([b'mo042.xsr']))
            (root / '002.XMP').write_bytes(map_bytes([b'OB00042.XSR']))
            report = audit_names(root)
            self.assertEqual([report[key] for key in ('maps', 'previously_supported', 'newly_supported')], [2, 1, 1])
            self.assertTrue(report['all_names_match_bounded_native_model'])
            self.assertEqual({name['resource'] for name in report['names']}, {'ob042'})

    def test_corpus_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'other').write_bytes(b'unread')
            (root / '001.xmp').symlink_to(root / 'other')
            with self.assertRaisesRegex(ValueError, 'regular XMP'):
                audit_names(root)


if __name__ == '__main__':
    unittest.main()
