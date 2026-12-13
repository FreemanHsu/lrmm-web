"""Seven historical dye packs, independent raw pixels, and full isolated rebuilds."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import build_supported_avatars as supported
from test_avatar_tint import independent_an_frames
import test_avatar_tint as tint_reference

PROJECT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', PROJECT / 'client-data'))
COLORS = (8569, 23017, 22176)
EXPECTED = {f'0:9315:9001:{c}' for c in (*COLORS, 65535)} | {f'0:0:0:{c}' for c in COLORS}
FULL = EXPECTED | {
    f'{hero}:{item}:0:{color}'
    for hero, colors in enumerate(supported.HEAD_OPTIONS)
    for color in colors for item in (0, 5911 + hero, (192, 202, 222, 212)[hero], 6108 + hero)
}


def hashes(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob('*')) if p.is_file()}


class DyeAvatarCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names = ('hb000.an', 'hb018.an', 'hw024.an', 'he000.an', 'hh000.an')
        required = ['data/script/item.sct', 'data/sprite/hg000.ina',
                    *(f'data/sprite/{name}' for name in names)]
        missing = [p for p in required if not (CLIENT / p).is_file()]
        if missing:
            raise unittest.SkipTest('Original resources unavailable; set LRMM_CLIENT_ROOT: ' + ', '.join(missing))
        cls.source_before = {p: hashlib.sha256((CLIENT / p).read_bytes()).hexdigest() for p in required}
        temp = tempfile.TemporaryDirectory(prefix='dye-rebuild-', dir=os.environ.get('LRMM_ASSET_TEST_TMP'))
        cls.addClassCleanup(temp.cleanup)
        cls.output = Path(temp.name)
        cls.catalog = supported.build(CLIENT, cls.output / 'first')
        cls.second = supported.build(CLIENT, cls.output / 'second')
        cls.raw = {name: independent_an_frames(CLIENT / 'data/sprite' / name, tinted=False) for name in names}
        cls.hair = {}
        for color in COLORS:
            # Independent raw B5 lookup. Production uses decoded B8 inversion;
            # reuse T197's independent AN reader and original packed565 contract.
            channels = (color // 1024 % 32, color // 32 % 32, color % 32)
            words = tuple(sum((channel * intensity // 31) * place
                              for channel, place in zip(channels, (2048, 64, 1)))
                          for intensity in range(32))
            with patch.object(tint_reference, 'WORDS_8569', words):
                cls.hair[color] = independent_an_frames(CLIENT / 'data/sprite/hh000.an')

    def test_exact_index_and_all_rebuild_bytes(self):
        self.assertEqual(set(self.catalog), FULL)
        self.assertEqual(len(FULL), 52)
        self.assertEqual(self.catalog, self.second)
        first = hashes(self.output / 'first')
        self.assertEqual(first, hashes(self.output / 'second'))
        self.assertEqual(len(first), 3 * len(FULL) + 1)
        script = (self.output / 'first/avatar-assets.js').read_text()
        self.assertEqual(json.loads(script.removeprefix('window.LRMM_AVATARS=').removesuffix(';\n')), self.catalog)
        for key, actor in self.catalog.items():
            self.assertTrue((self.output / 'first' / actor['atlas']).is_file())
            self.assertEqual(actor['render_profile'], 'hair-layer4-v2')
            self.assertEqual(key, f"{actor['character_type']}:{actor['equipment']['weapon']['item']}:{actor['equipment']['armor']['item']}:{actor['color']}")
        self.assertNotIn('0:0:0:65535', self.catalog)
        self.assertNotIn('0:0:9001:23017', self.catalog)

    def test_seven_original_dye_packs_use_only_original_layers_and_expected_hair_pixels(self):
        for key in sorted(EXPECTED):
            runtime = self.catalog[key]
            with self.subTest(key=key):
                folder = self.output / 'first/appearance' / runtime['key']
                actor = json.loads((folder / 'avatar.json').read_text())
                color = actor['color']
                weapon = actor['equipment']['weapon']['item']
                baseline_key = f'0:{weapon}:{actor["equipment"]["armor"]["item"]}:8569'
                baseline = json.loads((self.output / 'first/appearance' / self.catalog[baseline_key]['key'] / 'avatar.json').read_text())
                for field in ('source_sha256', 'bounds', 'layer_mapping', 'anchor'):
                    self.assertEqual(actor[field], baseline[field])
                self.assertEqual(len(actor['clips']), 72)
                width, height = actor['tile_width'], actor['tile_height']
                ax, ay = actor['anchor']
                checked = set()
                with Image.open(folder / 'atlas.png') as atlas:
                    for clip, base_clip in zip(actor['clips'], baseline['clips']):
                        self.assertEqual((clip['action'], clip['direction'], clip['duration_ms']),
                                         (base_clip['action'], base_clip['direction'], base_clip['duration_ms']))
                        self.assertEqual(len(clip['steps']), len(base_clip['steps']))
                        for step, base_step in zip(clip['steps'], base_clip['steps']):
                            self.assertEqual({k: v for k, v in step.items() if k != 'tile'},
                                             {k: v for k, v in base_step.items() if k != 'tile'})
                            signature = tuple((r['layer'], r['frame'], r['mirror']) for r in step['refs'])
                            if signature in checked:
                                continue
                            checked.add(signature)
                            expected = Image.new('RGBA', (width, height))
                            for ref in step['refs']:
                                frames = self.hair[color] if ref['layer'] == 4 and color != 65535 else self.raw[ref['file']]
                                frame = frames[ref['frame']]
                                image, x, y = frame['image'], frame['x'], frame['y']
                                if ref['mirror']:
                                    x = -x - image.width
                                    image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                                expected.alpha_composite(image, (ax + x, ay + y))
                            tile = step['tile']
                            x, y = tile % 10 * width, tile // 10 * height
                            self.assertEqual(atlas.crop((x, y, x + width, y + height)).tobytes(), expected.tobytes())
                self.assertGreater(len(checked), 300)
                if color == 65535:
                    self.assertEqual(hashlib.sha256((folder / 'atlas.png').read_bytes()).hexdigest(),
                                     '14838db062b07d5d976ca5959b66173e7081a4fb83cb53c40dbf5f66801b9cc2')

    def test_three_existing_packs_remain_byte_identical(self):
        historical = json.loads((PROJECT / 'docs/evidence/t197-avatar-hair-offline.json').read_text())
        actual = hashes(self.output / 'first')
        previous = {name: digest for name, digest in historical['output_sha256'].items()
                    if name.startswith('appearance/')}
        self.assertEqual(len(previous), 9)
        self.assertEqual({name: actual[name] for name in previous}, previous)

    def test_source_files_unchanged(self):
        self.assertEqual(self.source_before,
                         {p: hashlib.sha256((CLIENT / p).read_bytes()).hexdigest() for p in self.source_before})


if __name__ == '__main__':
    unittest.main()
