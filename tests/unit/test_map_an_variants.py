"""T284 synthetic contract and finite source-prefix/loader evidence checks."""
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from an_container import ANContainerError, parse_an_container
import research_map_an_variants as research
from effect import decode_effect_an


def frame(payload=b'\0\0', *, width=0, height=0, marked=True):
    return (b'\x31\x75' if marked else b'') + struct.pack('<hhHHI', -2, -3, width, height, len(payload)) + payload


def an(*frames):
    return struct.pack('<I', len(frames)) + b''.join(frames)


def one_pixel_payload(keep=29, color=0):
    return struct.pack('<HHHHBH', 2, 0, 0, 1, keep, color) + struct.pack('<HHHH', 0, 0, 0xffff, 1)


class ContainerTests(unittest.TestCase):
    def test_ordinary_marked_empty_and_sticky_flag(self):
        data = an(frame(marked=False), frame(), frame(marked=False), b'\x30\x75')
        result = parse_an_container(data)
        self.assertEqual([f['kind'] for f in result['frames']], ['ordinary', 'marked', 'ordinary', 'empty_marker'])
        self.assertEqual([f['native_marked_flag'] for f in result['frames']], [False, True, True, True])
        self.assertTrue(result['mixed_kinds'])
        self.assertEqual(result['consumed_bytes'], len(data))

    def test_marked_empty_is_not_zero_extent(self):
        f = parse_an_container(an(b'\x31\x75\x30\x75'))['frames'][0]
        self.assertEqual(f['kind'], 'empty_marker')
        self.assertTrue(f['marked'])
        self.assertEqual(f['header_bytes'], 4)
        self.assertNotIn('dimensions', f)

    def test_signed_anchors_and_unsigned_dimensions(self):
        f = parse_an_container(an(frame(width=65535)))['frames'][0]
        self.assertEqual(f['anchor'], [-2, -3])
        self.assertEqual(f['dimensions'], [65535, 0])
        self.assertEqual(f['payload_offset'], 18)

    def test_every_truncated_prefix_rejected(self):
        for data in (an(frame()), an(frame(marked=False)), an(b'\x30\x75'), an(b'\x31\x75\x30\x75')):
            for end in range(len(data)):
                with self.subTest(end=end, size=len(data)), self.assertRaises(ANContainerError):
                    parse_an_container(data[:end])

    def test_count_payload_tail_and_type(self):
        for data in (struct.pack('<I', 0xffffffff), an(frame())+b'\0', an(frame())[:-1]):
            with self.assertRaises(ANContainerError):
                parse_an_container(data)
        self.assertEqual(parse_an_container(b'\0'*4)['frame_count'], 0)
        with self.assertRaises(TypeError):
            parse_an_container(bytearray(4))


class RecordsTests(unittest.TestCase):
    def inspect(self, payload, width=1, height=1):
        data = an(frame(payload, width=width, height=height))
        return research.marked_records(data, parse_an_container(data)['frames'][0])

    def test_black_record_is_a_write_and_matches_existing_effect(self):
        data = an(frame(one_pixel_payload(), width=1, height=1))
        result = research.marked_records(data, parse_an_container(data)['frames'][0])
        expected = decode_effect_an(data)['frames'][0]
        self.assertEqual(result['pixels'], 1)
        self.assertEqual(result['records'], 2)
        self.assertEqual(result['decoded_xy_keep_rgb555_sha256'], expected['decoded_xy_keep_rgb555_sha256'])
        self.assertEqual(result['retention_histogram'], {29: 1})

    def test_exact_zero_extent_tuple(self):
        result = self.inspect(b'\0\0', 0, 0)
        self.assertEqual(result['classification'], 'zero_extent_zero_records')
        for payload, width, height in ((b'\0\0\0', 0, 0), (b'\0\0', 1, 0), (b'\0\0', 0, 1), (b'\0\0', 1, 1)):
            with self.assertRaises(ANContainerError):
                self.inspect(payload, width, height)

    def test_record_truncations_tail_counts_and_rows(self):
        payload = one_pixel_payload()
        for bad in [payload[:i] for i in range(len(payload))] + [payload+b'\0', b'\x03\0'+payload[2:], payload[:-2]+b'\x02\0']:
            with self.subTest(bad=bad.hex()), self.assertRaises(ANContainerError):
                self.inspect(bad)

    def test_outside_verified_subset_rejected(self):
        payload = one_pixel_payload()
        mutations = [(2, b'\x01\0'), (4, b'\x02\0'), (6, b'\0\0')]
        for offset, replacement in mutations:
            with self.assertRaises(ANContainerError):
                self.inspect(payload[:offset]+replacement+payload[offset+2:])
        for keep, color in ((30, 0), (0, 0x8000), (29, 0x7fff)):
            with self.assertRaises(ANContainerError):
                self.inspect(one_pixel_payload(keep, color))


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads((ROOT/'tests/fixtures/t284-map-an-variants/evidence.json').read_text())

    def test_finite_headers_and_legacy_failure(self):
        self.assertEqual([f['name'] for f in self.evidence['files']], list(research.PINS))
        for f in self.evidence['files']:
            prefix = bytes.fromhex(f['prefix_hex'])
            self.assertLessEqual(len(prefix), 64)
            self.assertEqual(f['sha256'], research.PINS[f['name']])
            self.assertEqual(struct.unpack_from('<IH', prefix), (1, 0x7531))
            x, y, width, height, size = struct.unpack_from('<hhHHI', prefix, 6)
            parsed = f['container']['frames'][0]
            self.assertEqual([x, y], parsed['anchor'])
            self.assertEqual([width, height], parsed['dimensions'])
            self.assertEqual(18+size, f['bytes'])
            self.assertTrue(f['legacy_first_frame']['exceeds_file'])

    def test_complete_twenty_byte_zero_sample(self):
        f = self.evidence['files'][-1]
        data = bytes.fromhex(f['prefix_hex'])
        self.assertEqual(research.sha(data), research.PINS['ob902.an'])
        actual = research.inspect_bytes('ob902.an', data)
        self.assertEqual(actual, f)

    def test_machine_code_windows_hashes_and_key_branches(self):
        self.assertEqual(self.evidence['exe_sha256'], research.EXE_SHA)
        windows = self.evidence['exe_windows']
        self.assertEqual([(int(w['va'], 16), int(w['end_va_exclusive'], 16)) for w in windows], research.WINDOWS)
        self.assertEqual(sum(w['size'] for w in windows), 487)
        for w in windows:
            data = bytes.fromhex(w['hex'])
            self.assertEqual(len(data), w['size'])
            self.assertEqual(research.sha(data), w['sha256'])
        self.assertIn('66813e3175', windows[1]['hex'])  # cmp first word, 7531
        self.assertIn('66813e3075', windows[1]['hex'])  # cmp replacement x, 7530
        self.assertIn('85ed0f8e', windows[-1]['hex'])  # test record count; jle

    def test_changed_identity_is_unresolved_not_corrupt(self):
        result = research.inspect_bytes('ob902.an', an(frame()))
        self.assertEqual(result['classification'], 'unrecognized_source_identity')
        with self.assertRaises(ValueError):
            research.exe_windows(b'not an exe')

    def test_symlinks_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'source').write_bytes(b'123')
            (root/'link').symlink_to(root/'source')
            with self.assertRaises(ValueError):
                research.read_source(root/'link')

    def test_import_does_not_read_configuration_or_write(self):
        modules_before = set(sys.modules)
        for filename in ('an_container.py', 'research_map_an_variants.py'):
            spec = importlib.util.spec_from_file_location('_t284_import', ROOT/'tools'/filename)
            module = importlib.util.module_from_spec(spec)
            with patch.object(Path, 'read_text', side_effect=AssertionError('read_text')), \
                 patch.object(Path, 'read_bytes', side_effect=AssertionError('read_bytes')), \
                 patch.object(Path, 'mkdir', side_effect=AssertionError('mkdir')), \
                 patch.object(Path, 'open', side_effect=AssertionError('open')):
                spec.loader.exec_module(module)
        self.assertNotIn('decode', set(sys.modules) - modules_before)
        self.assertNotIn('PIL', set(sys.modules) - modules_before)


if __name__ == '__main__':
    unittest.main()
