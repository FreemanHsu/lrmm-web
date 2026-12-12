"""Compare every map130 exported texture and collision cell with original assets."""
import _paths
import base64
import hashlib
import json
import unittest
from PIL import Image
from build_world import parse_map
from decode import ROOT, OUT, an, tiles


class Map130ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = OUT / 'maps/130'
        cls.world = json.loads((folder / 'world.json').read_text())
        cls.report = json.loads((folder / 'world-validation.json').read_text())
        cls.original = parse_map((ROOT / 'map/130.xmp').read_bytes())

    def test_collision_metadata_ground_and_sources_are_exact(self):
        w, m = self.world, self.original
        self.assertEqual((w['map'], w['width'], w['height']), ('130', 256, 256))
        self.assertEqual(base64.b64decode(w['flags_b64']), bytes(c[0] for c in m['cells']))
        self.assertEqual(base64.b64decode(w['metadata_b64']),
                         b''.join(c[1].to_bytes(2, 'little') for c in m['cells']))
        self.assertEqual(w['ground'], m['ground'])
        self.assertEqual(len(w['objects']), len(m['objects']))
        for exported, original in zip(w['objects'], m['objects']):
            self.assertEqual({k: v for k, v in exported.items() if k != 'texture'}, original)
        sources = set(self.report['source_sha256'])
        self.assertEqual({name for name in sources if not name.startswith('objects/')},
                         {'map/130.xmp', 'tile/6.tile', 'script/map.sct'})
        self.assertEqual(len(sources), 67)
        for path, expected in self.report['source_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), expected)
        self.assertEqual(w['preview']['purpose'], 'offline preview only, not server spawn')

    def test_all_ground_atlas_pixels_match_original_tiles(self):
        with Image.open(OUT / self.world['ground_atlas']) as atlas:
            for i, original in enumerate(tiles('6.tile')):
                expected = Image.new('RGBA', (128, 64))
                expected.alpha_composite(original, (0, 0))
                x, y = i % 16 * 128, i // 16 * 64
                self.assertEqual(atlas.crop((x, y, x+128, y+64)).tobytes(),
                                 expected.tobytes(), f'ground tile {i}')

    def test_all_object_texture_pixels_and_anchors_match_original_frames(self):
        decoded = {}
        with Image.open(OUT / self.world['objects_atlas']) as atlas:
            for texture in self.world['textures']:
                source = texture['source']
                if source not in decoded:
                    decoded[source] = an('objects/' + source)
                frame = decoded[source][texture['frame']]
                if frame:
                    dx, dy, pixels = frame
                    if texture['mirror']:
                        dx = -dx - pixels.width
                        pixels = pixels.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                else:
                    dx = dy = 0
                    pixels = Image.new('RGBA', (1, 1))
                self.assertEqual((texture['dx'], texture['dy']), (dx, dy))
                self.assertEqual((texture['w'], texture['h']), pixels.size)
                expected = Image.new('RGBA', pixels.size)
                expected.alpha_composite(pixels, (0, 0))
                x, y = texture['sx'], texture['sy']
                self.assertLessEqual(x + pixels.width, atlas.width)
                self.assertLessEqual(y + pixels.height, atlas.height)
                self.assertEqual(atlas.crop((x, y, x+pixels.width, y+pixels.height)).tobytes(),
                                 expected.tobytes(), f'{source}/{texture["frame"]}')


if __name__ == '__main__':
    unittest.main()
