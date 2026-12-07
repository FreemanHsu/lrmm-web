"""T288 finite native-byte checks and independent synthetic inventory cases."""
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
import research_marked_map_draw as research
from effect import blend_rgb565


def map_bytes(records):
    header = struct.pack('<B4I2H', 0, 0, 0, 2, 2, 1, 0)
    names = b'ob881.xsr\0'.ljust(16, b'\0')
    return header + b'\0' * 20 + struct.pack('<I', 1) + names + struct.pack('<I', len(records)) + b''.join(records)


def obj(fade=0, category=0, action=0):
    raw = bytearray(34)
    struct.pack_into('<H', raw, 19, action)
    raw[30], raw[33] = category, fade
    return bytes(raw)


def ina(mirror=False):
    return dict(enabled=[1, 0, 0, 0, 0, 0, 0, 0], directions=3 if mirror else 1,
                banks=[2 if mirror else 0] * 8, strides=[0] * 8,
                actions=[dict(id=0, direction_offsets=[0] * (3 if mirror else 1),
                              steps=[dict(layers=[dict(frame=0, rotation=2 if mirror else 0)])])])


class NativeEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(research.FIXTURE.read_text())

    def chunk(self, start, end):
        window = next(w for w in self.fixture['windows'] if w['start'] <= start < end <= w['end'])
        return bytes.fromhex(window['hex'])[start-window['start']:end-window['start']]

    def call_target(self, va):
        raw = self.chunk(va, va + 5)
        self.assertEqual(raw[0], 0xe8)
        return va + 5 + struct.unpack('<i', raw[1:])[0]

    def test_integrity_and_fixed_small_scope(self):
        result = research.evidence()
        self.assertEqual((result['windows'], result['bytes']), (10, 2739))
        self.assertFalse(result['original_exe_checked'])

    def test_map_fade_parameter_and_both_entrypoints(self):
        self.assertEqual(self.chunk(0x41b436, 0x41b446).hex(), 'c6868000000080eb07c68680000000ff')
        self.assertEqual(self.call_target(0x41b512), 0x45bb40)
        self.assertEqual(self.call_target(0x41b542), 0x45b870)

    def test_normal_and_fade_marked_calls_are_identical(self):
        for normal, fade, target in [(0x45ba77, 0x45bd3c, 0x456460),
                                     (0x45ba7e, 0x45bd43, 0x456050)]:
            self.assertEqual(self.call_target(normal), target)
            self.assertEqual(self.call_target(fade), target)
        # After frame push, branch-on-zero bypasses all marked instructions.
        self.assertEqual(self.chunk(0x45bd27, 0x45bd30).hex(), '84db8a5c241350741a')
        # Only ordinary branch loads alpha: mov ecx,[esp+64]; pushes alpha,y,x.
        self.assertEqual(self.chunk(0x45bd4a, 0x45bd5b).hex(), '84db8b4c24648b44242c51508bce527407')
        self.assertEqual(self.call_target(0x45bd5b), 0x455680)
        self.assertEqual(self.call_target(0x45bd62), 0x4552a0)
        self.assertNotIn(bytes.fromhex('8b4c2464'), self.chunk(0x45bd1f, 0x45bd4a))

    def test_zero_record_branches_skip_write_loops(self):
        for at, target in [(0x456124, 0x456443), (0x456534, 0x45683f)]:
            raw = self.chunk(at, at+8)
            self.assertEqual(raw[:4], bytes.fromhex('85ed0f8e'))
            self.assertEqual(at+8+struct.unpack('<i', raw[4:])[0], target)
            self.assertIn(bytes.fromhex('b001'), self.chunk(target, target+12))
            self.assertEqual(self.chunk(target+9, target+12), bytes.fromhex('c20c00'))

    def test_mirror_subtracts_anchor_and_writes_before_decrement(self):
        self.assertEqual(self.chunk(0x45648a, 0x45649c).hex(), '0fbf08568b7424282bf10fbf4802034c242c')
        self.assertEqual(self.chunk(0x45666d, 0x456684).hex(), '8b442430c1e60683e8028944243083c7030bf166897002')

    def test_divide30_machine_arithmetic_equals_existing_reference(self):
        # Signed imul by -2004318071, high32 + input, sar4, sign correction,
        # then shr al,3; exhaust every native destination5/keep pair.
        for d in range(32):
            for keep in range(30):
                n = d * 8 * keep
                high = (n * -2004318071) >> 32
                divided = (high + n) >> 4
                divided += (divided & 0xffffffff) >> 31
                contribution = (divided & 255) >> 3
                self.assertEqual(contribution, d * keep // 30)
                destination = (d << 11) | (d << 6) | d
                expected = contribution * ((1 << 11) + (1 << 6) + 1)
                self.assertEqual(blend_rgb565(0, keep, destination), expected)

    def test_modified_exe_and_fixture_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory).resolve() / 'changed.bin'
            path.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'unrecognized executable'):
                research.evidence(path)
            with patch.object(research, 'FIXTURE', path):
                with self.assertRaisesRegex(ValueError, 'unreviewed evidence'):
                    research.evidence()


class InventoryTests(unittest.TestCase):
    def test_identity_groups_and_all_fade_combinations_are_preserved(self):
        rows = [('a.xmp', map_bytes([obj(), obj(fade=1), obj(fade=255, category=2)])),
                ('b.XMP', map_bytes([obj()]))]
        result = research.summarize_maps(rows, {'ob881': ina()})
        self.assertEqual((result['marked_object_count'], result['initial_group_count']), (4, 2))
        self.assertEqual([c['objects'] for c in result['combinations']], [2, 2])
        self.assertEqual([o['id'] for o in result['objects']], [0, 1, 2, 0])
        self.assertEqual(result['objects'][2]['category'], 2)

    def test_mirror_is_resolved_not_assumed_false(self):
        result = research.summarize_maps([('a.xmp', map_bytes([obj(fade=1)]))], {'ob881': ina(True)})
        self.assertTrue(result['objects'][0]['mirror'])
        self.assertTrue(result['objects'][0]['fade_enabled'])

    def test_unrelated_resources_are_not_marked(self):
        result = research.summarize_maps([('a.xmp', map_bytes([obj()]))], {})
        self.assertEqual(result['all_object_count'], 1)
        self.assertEqual(result['marked_object_count'], 0)

    def test_unsupported_layer_and_frame_rejected(self):
        source = ina()
        source['enabled'][1] = 1
        with self.assertRaisesRegex(ValueError, 'single-layer'):
            research.summarize_maps([('a.xmp', map_bytes([obj()]))], {'ob881': source})
        source = ina()
        source['actions'][0]['steps'][0]['layers'][0]['frame'] = 1
        with self.assertRaisesRegex(ValueError, 'single-frame'):
            research.summarize_maps([('a.xmp', map_bytes([obj()]))], {'ob881': source})

    def test_truncated_object_and_symlink_rejected(self):
        with self.assertRaises(ValueError):
            research.summarize_maps([('a.xmp', map_bytes([obj()])[:-1])], {'ob881': ina()})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / 'file').write_bytes(b'x')
            (root / 'link').symlink_to(root / 'file')
            with self.assertRaisesRegex(ValueError, 'symlink'):
                research.read_source(root / 'link')

    def test_import_does_not_read_sources_or_create_directories(self):
        spec = importlib.util.spec_from_file_location('t288_import_check', ROOT / 'tools/research_marked_map_draw.py')
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('read')), \
             patch.object(Path, 'mkdir', side_effect=AssertionError('mkdir')):
            spec.loader.exec_module(module)


if __name__ == '__main__':
    unittest.main()
