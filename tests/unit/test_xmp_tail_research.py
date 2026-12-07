"""Offline T317 source tails, native predicates, strict rejection boundaries."""
import contextlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import research_xmp_tail as tail


def sample(regions=(), flag=0, suffix=b''):
    return bytes([len(regions)]) + b''.join(struct.pack('<5h', *r) for r in regions) + bytes([flag]) + suffix


def xmp(raw_tail=b'\0\0'):
    return struct.pack('<B4I2H', 0, 0, 0, 2, 2, 8, 0) + b'\0' * 20 + struct.pack('<II', 0, 0) + raw_tail


class TailResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(tail.FIXTURE.read_bytes())
        cls.maps = {r['file'][:3]: r for r in cls.fixture['maps']}

    def test_pinned_evidence(self):
        checked = tail.evidence()
        self.assertEqual((checked['windows'], checked['constants'], checked['maps']), (16, 3, 7))
        constants = {w['label']: bytes.fromhex(w['hex']) for w in self.fixture['constants']}
        self.assertEqual(struct.unpack('<I', constants['type22_jump_entry'])[0], 0x45b26c)
        self.assertEqual(constants['background_name_format'], b'bg%03d\0')
        self.assertEqual(constants['background_directory'], b'.\\Data\\map\\\0')

    def test_fixture_tamper_rejected(self):
        with patch.object(Path, 'read_bytes', return_value=tail.FIXTURE.read_bytes() + b' '):
            with self.assertRaisesRegex(ValueError, 'Unreviewed evidence'):
                tail.evidence()

    def test_176_complete_original_tail(self):
        row = self.maps['176']
        result = tail.parse_tail(bytes.fromhex(row['tail_hex']), offset=333845)
        self.assertEqual(result, row['inspection']['tail'])
        self.assertEqual((result['bytes'], result['region_count']), (412, 41))
        self.assertEqual(result['background_byte'], dict(offset=334256, value=0, native_load_type22=False))
        self.assertEqual(result['duplicate_labels'], [1, 2, 3, 4, 5, 6, 7, 8, 251, 254])
        self.assertEqual(result['regions'][0]['label'], 254)
        self.assertEqual(result['regions'][-1]['label'], 1)

    def test_every_176_prefix_truncation_rejected(self):
        data = bytes.fromhex(self.maps['176']['tail_hex'])
        for n in range(len(data)):
            with self.subTest(n=n), self.assertRaises(ValueError):
                tail.parse_tail(data[:n])

    def test_039_background_one_does_not_mean_record_count(self):
        row = self.maps['039']
        result = tail.parse_tail(bytes.fromhex(row['tail_hex']))
        self.assertEqual(result['region_count'], 5)
        self.assertTrue(result['background_byte']['native_load_type22'])
        self.assertEqual(result['opaque_suffix']['bytes'], 0)

    def test_070_nonboolean_byte_is_not_synthesized_records(self):
        data = bytes.fromhex(self.maps['070']['tail_hex'])
        result = tail.inspect_tail(data)
        self.assertEqual(result['status'], 'nonboolean_background_byte')
        self.assertEqual(result['background_byte']['value'], 2)
        self.assertFalse(result['background_byte']['native_load_type22'])
        self.assertEqual(result['opaque_suffix']['bytes'], 0)
        with self.assertRaisesRegex(ValueError, 'nonboolean'):
            tail.parse_tail(data)

    def test_extra_records_opaque_even_when_native_background_enabled(self):
        for name, length, enabled in [('057', 108, False), ('069', 12, True)]:
            with self.subTest(map=name):
                data = bytes.fromhex(self.maps[name]['tail_hex'])
                result = tail.inspect_tail(data)
                self.assertEqual(result['status'], 'opaque_suffix')
                self.assertEqual(result['opaque_suffix']['bytes'], length)
                self.assertEqual(result['background_byte']['native_load_type22'], enabled)
                self.assertEqual(result['opaque_suffix']['hex'], data[-length:].hex())
                with self.assertRaisesRegex(ValueError, 'opaque_suffix'):
                    tail.parse_tail(data)

    def test_t085_arrival_records_retained(self):
        for name, label, expected in [('111', 152, (199, 207, 114, 129)), ('112', 101, (25, 29, 174, 182)), ('057', 253, (155, 158, 99, 104))]:
            rows = tail.inspect_tail(bytes.fromhex(self.maps[name]['tail_hex']))['regions']
            self.assertIn((label, *expected), [(r['label'], r['xmin'], r['xmax'], r['ymin'], r['ymax']) for r in rows])

    def test_duplicate_and_zero_labels_preserved_in_order(self):
        rows = [(0, 0, 0, 0, 0), (8, 1, 9, 1, 9), (8, 10, 20, 10, 20)]
        result = tail.parse_tail(sample(rows))
        self.assertEqual([r['label'] for r in result['regions']], [0, 8, 8])
        self.assertTrue(tail.native_contains(result['regions'], 8, 20, 20))
        self.assertFalse(tail.native_contains(result['regions'], 8, 21, 20))
        self.assertTrue(tail.native_contains(result['regions'], 0, 0, 0))

    def test_inclusive_vs_strict_interior_native_predicates(self):
        regions = tail.parse_tail(sample([(44, 10, 20, 30, 40), (77, 9, 21, 29, 41)]))['regions']
        for x, y in [(10, 30), (20, 40), (10, 35), (15, 40)]:
            self.assertTrue(tail.native_contains(regions, 44, x, y))
            self.assertEqual(tail.native_first_interior(regions, x, y), 77)
        self.assertEqual(tail.native_first_interior(regions, 11, 31), 44)
        self.assertEqual(tail.native_first_interior(regions, 0, 0), -1)
        with self.assertRaises(ValueError):
            tail.native_contains(regions, 256, 1, 1)
        with self.assertRaises(ValueError):
            tail.native_first_interior(regions, -1, 1)

    def test_invalid_region_fields_rejected(self):
        for row in [(-1, 1, 2, 1, 2), (256, 1, 2, 1, 2), (1, -1, 2, 1, 2),
                    (1, 3, 2, 1, 2), (1, 1, 256, 1, 2), (1, 1, 2, 3, 2),
                    (1, 1, 2, 1, 256)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                tail.parse_tail(sample([row]))
        with self.assertRaises(ValueError):
            tail.parse_tail(sample(), 0, 256)

    def test_unknown_suffix_never_silently_ignored(self):
        for flag in [0, 1, 2, 255]:
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                tail.parse_tail(sample(flag=flag, suffix=b'\0'))

    def test_prefix_envelope_count_bounds(self):
        data = xmp()
        self.assertEqual(tail.inspect_map(data)['tail_offset'], 49)
        for n in range(len(data)):
            with self.subTest(n=n), self.assertRaises(ValueError):
                tail.inspect_map(data[:n])
        for offset in [41, 45]:
            broken = bytearray(data)
            struct.pack_into('<I', broken, offset, 0xffffffff)
            with self.assertRaises(ValueError):
                tail.inspect_map(broken)
        for offset, value in [(0, 4), (9, 0), (13, 1)]:
            broken = bytearray(data)
            broken[offset] = value
            with self.assertRaises(ValueError):
                tail.inspect_map(broken)

    def test_audit_classifies_without_promoting_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, flag, extra in [('001', 0, b''), ('002', 1, b''), ('003', 2, b''), ('004', 1, b'x' * 12)]:
                (root / (name + '.xmp')).write_bytes(xmp(sample(flag=flag, suffix=extra)))
            report = tail.audit_maps(root)
            self.assertEqual(report['summary']['status'], dict(exact_region_background_layout=2, nonboolean_background_byte=1, opaque_suffix=1))
            self.assertEqual(report['summary']['native_type22_load_maps'], 2)
            self.assertEqual(report, tail.audit_maps(root))
            (root / '005.xmp').symlink_to(root / '001.xmp')
            with self.assertRaisesRegex(ValueError, 'regular'):
                tail.audit_maps(root)

    def test_empty_and_symlink_directory_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'real').mkdir()
            (root / 'linked').symlink_to(root / 'real')
            for folder in [root / 'real', root / 'linked']:
                with self.subTest(folder=folder), self.assertRaises(ValueError):
                    tail.audit_maps(folder)

    def test_import_has_no_environment_or_graphics_dependencies(self):
        code = "import sys; sys.path.insert(0, 'tools'); import research_xmp_tail; assert not any(x in sys.modules for x in ['decode', 'PIL', 'gateway.settings', 'build_world'])"
        result = subprocess.run([sys.executable, '-B', '-c', code], cwd=Path(__file__).resolve().parents[2], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
