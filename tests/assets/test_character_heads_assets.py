"""T163 original-source verification, separate from resource-free unit tests."""
import _paths
import hashlib
import json
from pathlib import Path
import struct
import unittest

from PIL import Image
import build_character_heads as heads
from research_core_icons import an_frames, pixels


class CharacterHeadsSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.client = heads.configured_client_root()
        except ValueError as exc:
            raise unittest.SkipTest('Original-source verification unavailable: ' + str(exc)) from exc
        missing = [name for name in heads.SOURCE_SHA256 if not (cls.client / name).is_file()]
        if missing:
            raise unittest.SkipTest('Original-source verification unavailable; missing: ' + ', '.join(missing))
        cls.output = heads.OUTPUT / 'asset-tests'
        cls.manifest = heads.build_character_heads(cls.client, cls.output)

    def test_original_exe_references_table_hashes_and_manifest(self):
        manifest = self.manifest
        self.assertEqual(manifest, json.loads((self.output / heads.MANIFEST).read_text()))
        exe = (self.client / 'MixMaster.exe').read_bytes()
        self.assertEqual([c['avatar_head'] for c in manifest['candidates']],
                         list(struct.unpack('<12H', heads.pe_read(exe, 0x52d240, 24))))
        self.assertEqual([(c['character_type'], c['option']) for c in manifest['candidates']],
                         [(t, o) for t in range(4) for o in range(3)])
        for name, expected in heads.SOURCE_SHA256.items():
            self.assertEqual(hashlib.sha256((self.client / name).read_bytes()).hexdigest(), expected)
        for name, expected in manifest['output_sha256'].items():
            self.assertEqual(hashlib.sha256((self.output / name).read_bytes()).hexdigest(), expected)
        self.assertEqual(len(manifest['code_windows']), 11)
        report = json.loads((self.output / 'build-report.json').read_text())
        self.assertEqual((report['status'], report['missing'], report['mismatched'], report['skipped']),
                         ('passed', [], [], []))

    def test_ina_raw_layer_name_index_and_original_an_origin(self):
        expected = [(-16, -88, 33, 32), (-17, -82, 34, 27),
                    (-15, -79, 27, 47), (-13, -66, 26, 31)]
        for t, ref in enumerate(self.manifest['references']):
            data = (self.client / ref['ina']).read_bytes()
            # Direct byte checks independent of the builder's parsed INA object.
            self.assertEqual(data[4 + 4], 1)
            self.assertEqual(data[12 + 4 * 50:62 + 4 * 50].split(b'\0')[0], f'hh{t}00'.encode())
            self.assertEqual(struct.unpack_from('<II', data, 484), (0, [15, 15, 21, 21][t]))
            offset = 524 + 10 + 4 * (8 + 7)
            self.assertEqual(struct.unpack_from('<hbbbbB', data, offset + 8), (0, 0, 0, 0, 0, 32))
            an_data = (self.client / ref['an']).read_bytes()
            self.assertEqual(struct.unpack_from('<hhHH', an_data, 4), expected[t])
            x, y, w, h = expected[t]
            self.assertEqual(ref['source_xy'], [x, y])
            self.assertEqual(ref['anchor'], [-x, -y])
            self.assertEqual((ref['w'], ref['h'], ref['frame'], ref['mirror']), (w, h, 0, False))
            self.assertEqual((ref['action'], ref['direction'], ref['step'], ref['layer']), (0, 0, 0, 4))

    def test_every_source_word_and_all_twelve_tinted_crops_both_formats(self):
        raw = json.loads((self.output / self.manifest['raw_pixels']).read_text())['frames']
        for t, ref in enumerate(self.manifest['references']):
            frame = an_frames((self.client / ref['an']).read_bytes())[0]
            sparse = {(x, y): word for x, y, word in pixels(frame)}
            words = [sparse.get((x, y)) for y in range(ref['h']) for x in range(ref['w'])]
            self.assertEqual(raw[t]['words'], words)
            self.assertEqual(ref['opaque_pixels'], len(sparse))
            for candidate in [c for c in self.manifest['candidates'] if c['character_type'] == t]:
                color = candidate['avatar_head']
                x, y, w, h = candidate['crop']
                for fmt, name in self.manifest['atlases'].items():
                    expected = []
                    for word in words:
                        if word is None:
                            expected.append((0, 0, 0, 0))
                            continue
                        intensity = word % 32
                        r = (color // 1024 % 32) * intensity // 31
                        g = (color // 32 % 32) * intensity // 31
                        b = (color % 32) * intensity // 31
                        expected.append((r * 255 // 31, g * 255 // 31 if fmt == 'RGB555'
                                         else (g * 2) * 255 // 63, b * 255 // 31, 255))
                    with Image.open(self.output / name) as atlas:
                        actual = list(struct.iter_unpack('4B', atlas.crop((x, y, x + w, y + h)).tobytes()))
                    self.assertEqual(actual, expected, (t, candidate['option'], fmt))

    def test_rebuild_is_deterministic(self):
        again = heads.build_character_heads(self.client, heads.OUTPUT / 'asset-tests-repeat')
        self.assertEqual(again, self.manifest)


if __name__ == '__main__':
    unittest.main()
