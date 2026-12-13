"""T169 original-asset verification, deliberately separate from default units."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import struct
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

import build_character_creation_preview as preview
from research_core_icons import an_frames, pixels


@unittest.skipIf(Image is None, 'Original pixel tests require Pillow')
class CreationPreviewAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get('LRMM_CLIENT_ROOT')
        if not value:
            raise unittest.SkipTest('Set LRMM_CLIENT_ROOT to the original client; no config discovery')
        cls.client = Path(value)
        missing = [name for name in preview.SOURCE_SHA256 if not (cls.client / name).is_file()]
        if missing:
            raise unittest.SkipTest('Original resources missing: ' + ', '.join(missing))
        cls.output = preview.OUTPUT / 'asset-tests'
        cls.manifest = preview.build_character_creation_preview(cls.client, cls.output)

    def test_manifest_and_all_source_output_fingerprints(self):
        m = self.manifest
        self.assertEqual(m, json.loads((self.output / preview.MANIFEST).read_text()))
        self.assertEqual(len(m['source_sha256']), 17)
        self.assertEqual(len(m['code_windows']), 21)
        for name, expected in m['source_sha256'].items():
            self.assertEqual(hashlib.sha256((self.client / name).read_bytes()).hexdigest(), expected)
        for name, expected in m['output_sha256'].items():
            self.assertEqual(hashlib.sha256((self.output / name).read_bytes()).hexdigest(), expected)
        exe = (self.client / 'MixMaster.exe').read_bytes()
        self.assertEqual([c['avatar_head'] for c in m['candidates']],
                         list(struct.unpack('<12H', preview.heads.pe_read(exe, 0x52d240, 24))))
        self.assertEqual(m['unresolved_layers'], [])
        report = json.loads((self.output / 'build-report.json').read_text())
        self.assertEqual((report['status'], report['missing'], report['mismatched'], report['skipped']),
                         ('passed', [], [], []))

    def test_cache_import_includes_every_browser_preview(self):
        files = json.loads((preview.ROOT / 'assets-manifest.json').read_text())['files']
        names = {candidate['images']['RGB565'] for candidate in self.manifest['candidates']}
        self.assertEqual(len(names), 12)
        for name in names:
            raw = (self.output / name).read_bytes()
            self.assertEqual(files['character-creation/' + name],
                             dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))

    def test_raw_ina_order_timeline_flags_and_an_origins(self):
        for t, ref in enumerate(self.manifest['references']):
            ina = (self.client / ref['ina']).read_bytes()
            self.assertEqual(list(ina[4:12]), [0, 0, 1, 0, 1, 0, 0, 0])
            self.assertEqual(ref['draw_order'], [1, 2, 4])
            for layer in ref['layers']:
                target, timeline = layer['layer'], layer['timeline_layer']
                self.assertEqual(timeline, 2 if target == 1 else target)
                self.assertEqual(ina[524 + 10 + target * 15], layer['order'])
                self.assertEqual(struct.unpack_from('<hbbbbB', ina, 524 + 10 + timeline * 15 + 8),
                                 (0, 0, 0, 0, 0, 32))
                if target != 1:
                    self.assertEqual(ina[12 + target * 50:62 + target * 50].split(b'\0')[0],
                                     Path(layer['an']).stem.encode())
                an = (self.client / layer['an']).read_bytes()
                x, y, w, h = struct.unpack_from('<hhHH', an, 4)
                self.assertEqual(layer['source_xy'], [x, y])
                self.assertEqual((layer['w'], layer['h'], layer['frame'], layer['mirror']), (w, h, 0, False))
                self.assertEqual(layer['anchor'], [-x, -y])

    def test_every_composited_pixel_both_formats_against_independent_sparse_decoder(self):
        raw = json.loads((self.output / self.manifest['raw_pixels']).read_text())['frames']
        for candidate in self.manifest['candidates']:
            t = candidate['character_type']
            ref = self.manifest['references'][t]
            left, top, right, bottom = ref['bounds']
            for fmt, name in candidate['images'].items():
                expected = [(0, 0, 0, 0)] * ((right - left) * (bottom - top))
                for layer in ref['layers']:
                    frame = an_frames((self.client / layer['an']).read_bytes())[0]
                    sparse = {(x, y): word for x, y, word in pixels(frame)}
                    source = next(r for r in raw if r['character_type'] == t and r['layer'] == layer['layer'])
                    self.assertEqual(source['words'], [sparse.get((x, y)) for y in range(frame['h'])
                                                       for x in range(frame['w'])])
                    for (x, y), word in sparse.items():
                        if layer['layer'] == 4:
                            tint = candidate['avatar_head']
                            r, g, b = [(word % 32) * (tint // (2 ** shift) % 32) // 31 for shift in (10, 5, 0)]
                        else:
                            r, g, b = [word // (2 ** shift) % 32 for shift in (10, 5, 0)]
                        color = (r * 255 // 31, g * 255 // 31 if fmt == 'RGB555' else g * 2 * 255 // 63,
                                 b * 255 // 31, 255)
                        index = (frame['y'] + y - top) * (right - left) + frame['x'] + x - left
                        expected[index] = color
                with Image.open(self.output / name) as image:
                    self.assertEqual(list(struct.iter_unpack('4B', image.tobytes())), expected)
                    self.assertEqual(image.size, (right - left, bottom - top))
                x, y, w, h = candidate['crop']
                with Image.open(self.output / self.manifest['atlases'][fmt]) as atlas:
                    self.assertEqual(list(struct.iter_unpack('4B', atlas.crop((x, y, x + w, y + h)).tobytes())), expected)

    def test_rebuild_is_deterministic(self):
        again = preview.build_character_creation_preview(self.client, preview.OUTPUT / 'asset-tests-repeat')
        self.assertEqual(again, self.manifest)


if __name__ == '__main__':
    unittest.main()
