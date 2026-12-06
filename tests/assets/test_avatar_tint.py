"""Offline RGB565 hair-tint checks; expected pixels never use the tint helper."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from build_avatar import UnsupportedAppearance, _tint_hair, build_avatar, read_an
from decode import CLIENT
from ina import parse_ina

PROJECT = Path(__file__).resolve().parents[2]
CLIENT_ROOT = Path(os.environ.get('LRMM_CLIENT_ROOT', CLIENT))
OUTPUT = PROJECT / 'var/t197-avatar-tint'
# Fixed RGB565 words for tint 0x2179=(8,11,25), source B5=0..31.
# In particular intensity 0/1 is opaque black and 31 is 0x42d9.
WORDS_8569 = (
    0x0000, 0x0000, 0x0001, 0x0042, 0x0843, 0x0844, 0x0884, 0x0885,
    0x1086, 0x10c7, 0x10c8, 0x10c8, 0x1909, 0x190a, 0x190b, 0x194c,
    0x214c, 0x218d, 0x218e, 0x218f, 0x29d0, 0x29d0, 0x29d1, 0x2a12,
    0x3213, 0x3214, 0x3254, 0x3255, 0x3a56, 0x3a97, 0x3a98, 0x42d9,
)


def pixels(image):
    return list(struct.iter_unpack('4B', image.tobytes()))


def rgba565(word):
    red, remainder = divmod(word, 2048)
    green, blue = divmod(remainder, 32)
    return (red * 255 // 31, green * 255 // 63, blue * 255 // 31, 255)


def independent_an_frames(path, tinted=True):
    """Test-only raw AN/RLE reader; select fixed expected words by raw B5.

    This does not use read_an, decode_pixels, the production B8 inverse, or
    _tint_hair, so whole-atlas verification can detect errors in those paths.
    """
    data = path.read_bytes()
    count, = struct.unpack_from('<I', data)
    cursor, frames = 4, []
    for _ in range(count):
        if data[cursor:cursor + 2] == b'\x30\x75':
            cursor += 2
            frames.append(None)
            continue
        x, y, width, height, size = struct.unpack_from('<hhHHI', data, cursor)
        cursor += 12
        words = struct.unpack('<' + 'H' * (size // 2), data[cursor:cursor + size])
        cursor += size
        pixels = [(0, 0, 0, 0)] * (width * height)
        pos, row, col = 1, 0, 0
        while pos < len(words):
            opcode = words[pos]
            pos += 1
            if opcode == 0:
                col += words[pos]
                pos += 1
            elif opcode == 65535:
                assert col == words[pos] == width
                pos += 1
                col, row = 0, row + 1
            else:
                for word in words[pos:pos + opcode]:
                    pixels[row * width + col] = (rgba565(WORDS_8569[word % 32]) if tinted else
                        (((word >> 10) & 31) * 255 // 31, ((word >> 5) & 31) * 255 // 31,
                         (word & 31) * 255 // 31, 255))
                    col += 1
                pos += opcode
        assert row == height
        image = Image.new('RGBA', (width, height))
        image.putdata(pixels)
        frames.append({'image': image, 'x': x, 'y': y})
    assert cursor == len(data)
    return frames


class TintUnitTests(unittest.TestCase):
    def test_all_32_intensities_and_channel_quantization(self):
        # R and G differ from B; component-wise multiplication would fail.
        image = Image.new('RGBA', (32, 1))
        image.putdata([(255, 41, value * 255 // 31, 255) for value in range(32)])
        actual = pixels(_tint_hair(image, 8569))
        self.assertEqual(actual, [rgba565(word) for word in WORDS_8569])
        self.assertEqual(actual[31], (65, 89, 205, 255))
        self.assertEqual(actual[3], (0, 8, 16, 255))
        # Primary/full tints have simple independent progressions in packed565.
        for color, increment in ((31, 1), (992, 64), (31744, 2048), (32767, 2113)):
            with self.subTest(color=color):
                self.assertEqual(pixels(_tint_hair(image, color)),
                                 [rgba565(i * increment) for i in range(32)])
        self.assertEqual(_tint_hair(image, 32767).getpixel((31, 0)), (255, 250, 255, 255))
        self.assertEqual(_tint_hair(image, 65534).getpixel((31, 0)), rgba565(0xffde))
        self.assertEqual(_tint_hair(image, 8569 | 0x8000).tobytes(),
                         _tint_hair(image, 8569).tobytes())

    def test_sentinel_and_transparency_preserve_original_bytes(self):
        image = Image.new('RGBA', (4, 1))
        image.putdata([(0, 0, 0, 255), (255, 255, 0, 255),
                       (73, 92, 255, 0), (16, 24, 255, 255)])
        source = image.tobytes()
        self.assertEqual(_tint_hair(image, 65535).tobytes(), source)
        self.assertEqual(pixels(_tint_hair(image, 8569)),
                         [(0, 0, 0, 255), (0, 0, 0, 255),
                          (73, 92, 255, 0), (65, 89, 205, 255)])
        self.assertEqual(pixels(_tint_hair(image, 0)),
                         [(0, 0, 0, 255), (0, 0, 0, 255),
                          (73, 92, 255, 0), (0, 0, 0, 255)])
        self.assertEqual(image.tobytes(), source)

    def test_recorded_black_and_rle_skip_remain_distinct(self):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUTPUT) as temp:
            path = Path(temp) / 'black.an'
            # Two recorded words (black and white), then a skipped pixel.
            payload = struct.pack('<8H', 0, 2, 0, 0x7fff, 0, 1, 65535, 3)
            path.write_bytes(struct.pack('<IhhHHI', 1, 0, 0, 3, 1, len(payload)) + payload)
            image = read_an(path)[0]['image']
            actual = _tint_hair(image, 8569)
            self.assertEqual(pixels(actual),
                             [(0, 0, 0, 255), (65, 89, 205, 255), (0, 0, 0, 0)])
            self.assertEqual(actual.tobytes(), independent_an_frames(path)[0]['image'].tobytes())

    def test_invalid_color_fails_before_source_access_or_output(self):
        for value in (-1, 65536, True, False, '8569', 8569.0, None, b'8569'):
            with self.subTest(value=value), patch('build_avatar._catalog') as catalog:
                with self.assertRaisesRegex(UnsupportedAppearance, 'color=.*0..65535'):
                    build_avatar('/missing', OUTPUT / 'invalid', 0, 9315, 9001, value)
                catalog.assert_not_called()
        self.assertFalse((OUTPUT / 'invalid').exists())

    def test_valid_color_boundaries_pass_validation(self):
        for value in (0, 1, 32767, 32768, 65534, 65535):
            with self.subTest(value=value), patch('build_avatar._catalog', side_effect=RuntimeError('source reached')):
                with self.assertRaisesRegex(RuntimeError, 'source reached'):
                    build_avatar('/missing', OUTPUT / 'boundary', 0, 9315, 9001, value)

    def test_cli_rejects_invalid_color_before_source_access(self):
        for value in ('-1', '65536', 'true', '8569.0'):
            command = [sys.executable, str(PROJECT / 'tools/build_avatar.py'),
                       '--client-root', '/missing', '--output-dir', str(OUTPUT / 'invalid-cli'),
                       '--character-type', '0', '--weapon-item', '9315', '--armor-item', '9001',
                       '--color', value]
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertIn('color', result.stderr)
            self.assertNotIn('No such file', result.stderr)
        self.assertFalse((OUTPUT / 'invalid-cli').exists())


class TintSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        required = ['data/script/item.sct', 'data/sprite/hg000.ina', 'data/sprite/hw024.an',
                    'data/sprite/hb018.an', 'data/sprite/he000.an', 'data/sprite/hh000.an']
        missing = [p for p in required if not (CLIENT_ROOT / p).is_file()]
        if missing:
            raise unittest.SkipTest('Original resources unavailable; set LRMM_CLIENT_ROOT: ' + ', '.join(missing))
        cls.original = build_avatar(CLIENT_ROOT, OUTPUT / 'default', 0, 9315, 9001)
        cls.explicit = build_avatar(CLIENT_ROOT, OUTPUT / 'explicit65535', 0, 9315, 9001, 65535)
        cls.tinted = build_avatar(CLIENT_ROOT, OUTPUT / 'color8569', 0, 9315, 9001, 8569)
        cls.assets = {name: independent_an_frames(CLIENT_ROOT / 'data/sprite' / name, tinted=False)
                      for name in ('hw024.an', 'hb018.an', 'he000.an', 'hh000.an')}
        cls.expected_hair = independent_an_frames(CLIENT_ROOT / 'data/sprite/hh000.an')
        assert hashlib.sha256((CLIENT_ROOT / 'data/sprite/hh000.an').read_bytes()).hexdigest() == '2614e00acc4ef4153492d62cba0643b80faf4c416154d8aa0dab399ab7e63417'

    def test_default_compatibility_and_color_key_metadata(self):
        self.assertEqual(self.original, self.explicit)
        self.assertEqual(self.original['key'], 'type0-hb018-hw024-a9001-w9315')
        for name in ('atlas.png', 'contact-sheet.png', 'avatar.json'):
            self.assertEqual((OUTPUT / 'default' / name).read_bytes(),
                             (OUTPUT / 'explicit65535' / name).read_bytes())
        # Frozen pre-T012 artifacts from baseline 688a40c with these real sources.
        for name, expected in (
            ('atlas.png', '14838db062b07d5d976ca5959b66173e7081a4fb83cb53c40dbf5f66801b9cc2'),
            ('contact-sheet.png', 'e2f9769fbf32400057391127d24016639068a9b999f6ba3a37aba3014fa28560'),
        ):
            self.assertEqual(hashlib.sha256((OUTPUT / 'default' / name).read_bytes()).hexdigest(), expected)
        self.assertEqual(self.tinted['key'], self.original['key'] + '-c8569-hair-layer4-v2')
        self.assertEqual(self.tinted['atlas'], 'appearance/' + self.tinted['key'] + '/atlas.png')
        self.assertEqual(self.tinted['color'], 8569)
        self.assertEqual(self.tinted['color_rendering']['layer'], 4)
        self.assertEqual(self.tinted['color_rendering']['output_format'], 'RGB565 hair; legacy RGB555 untinted layers')
        self.assertNotIn('color_field_8569', self.tinted['unsupported'])
        self.assertTrue({'appearance_effect_17', 'mounts', 'transformations', 'other_character_types'}
                        <= set(self.tinted['unsupported']))
        self.assertIn('RGB555 display mode is unverified', ' '.join(self.tinted['limitations']))
        self.assertEqual(json.loads((OUTPUT / 'color8569/avatar.json').read_text()), self.tinted)

    def test_all_72_clips_only_hair_tinted_with_mirrors_order_and_bounds_preserved(self):
        result = self.tinted
        self.assertEqual(len(result['clips']), 72)
        self.assertEqual(result['bounds'], self.original['bounds'])
        self.assertEqual(result['source_sha256'], self.original['source_sha256'])
        width, height = result['tile_width'], result['tile_height']
        ax, ay = result['anchor']
        self.assertEqual((width, height, ax, ay), (164, 160, 82, 120))
        seen, steps, references, mirrors = set(), 0, 0, set()
        with Image.open(OUTPUT / 'color8569/atlas.png') as atlas:
            for tinted, original in zip(result['clips'], self.original['clips']):
                self.assertEqual((tinted['action'], tinted['direction'], tinted['duration_ms']),
                                 (original['action'], original['direction'], original['duration_ms']))
                self.assertEqual(len(tinted['steps']), len(original['steps']))
                for step, source_step in zip(tinted['steps'], original['steps']):
                    steps += 1
                    self.assertEqual({k: v for k, v in step.items() if k != 'tile'},
                                     {k: v for k, v in source_step.items() if k != 'tile'})
                    references += len(step['refs'])
                    signature = tuple((r['layer'], r['frame'], r['mirror']) for r in step['refs'])
                    if signature in seen:
                        continue
                    seen.add(signature)
                    pad = 128
                    wide = Image.new('RGBA', (width + pad * 2, height + pad * 2))
                    for ref in step['refs']:
                        frame = (self.expected_hair if ref['layer'] == 4 else self.assets[ref['file']])[ref['frame']]
                        image, x, y = frame['image'], frame['x'], frame['y']
                        mirrors.add(ref['mirror'])
                        if ref['mirror']:
                            x = -x - image.width
                            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                        wide.alpha_composite(image, (pad + ax + x, pad + ay + y))
                    bounds = wide.getchannel('A').getbbox()
                    self.assertGreaterEqual(bounds[0], pad)
                    self.assertGreaterEqual(bounds[1], pad)
                    self.assertLessEqual(bounds[2], pad + width)
                    self.assertLessEqual(bounds[3], pad + height)
                    tile = step['tile']
                    x, y = tile % 10 * width, tile // 10 * height
                    self.assertEqual(atlas.crop((x, y, x + width, y + height)).tobytes(),
                                     wide.crop((pad, pad, pad + width, pad + height)).tobytes())
        self.assertEqual((steps, references), (1224, 4896))
        self.assertEqual(mirrors, {False, True})
        self.assertEqual(len(seen), 335)
        self.assertNotEqual((OUTPUT / 'color8569/atlas.png').read_bytes(),
                            (OUTPUT / 'default/atlas.png').read_bytes())
        with Image.open(OUTPUT / 'color8569/contact-sheet.png') as sheet:
            self.assertEqual(sheet.size, (1312, 1638))


class EmptyAndMixedSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names = ('hb000.an', 'hb018.an', 'hw024.an', 'he000.an', 'hh000.an')
        missing = [name for name in (*names, 'hg000.ina')
                   if not (CLIENT_ROOT / 'data/sprite' / name).is_file()]
        if missing:
            raise unittest.SkipTest('Original resources unavailable: ' + ', '.join(missing))
        cls.ina = parse_ina(CLIENT_ROOT / 'data/sprite/hg000.ina')
        cls.raw = {name: independent_an_frames(CLIENT_ROOT / 'data/sprite' / name, tinted=False)
                   for name in names}
        cls.hair = independent_an_frames(CLIENT_ROOT / 'data/sprite/hh000.an')
        cls.results = {}
        for weapon, armor in ((0, 0), (0, 9001), (9315, 0)):
            for color in (65535, 8569):
                output = OUTPUT / f'empty-mixed-{weapon}-{armor}-{color}'
                if weapon == armor == 0:
                    # Original zero branches must not look up a fictitious item[0].
                    with patch('build_avatar._catalog', side_effect=AssertionError('empty queried item.sct')):
                        result = build_avatar(CLIENT_ROOT, output, 0, weapon, armor, color)
                else:
                    result = build_avatar(CLIENT_ROOT, output, 0, weapon, armor, color)
                cls.results[weapon, armor, color] = (result, output)

    def test_all_empty_and_mixed_clips_against_original_timeline_and_raw_pixels(self):
        for (weapon, armor, color), (result, output) in self.results.items():
            with self.subTest(weapon=weapon, armor=armor, color=color):
                self.assertEqual(len(result['clips']), 72)
                self.assertEqual(result['render_profile'], 'hair-layer4-v2')
                body = 'hb018.an' if armor else 'hb000.an'
                self.assertEqual(result['layer_mapping']['1']['file'], body)
                self.assertEqual(result['layer_mapping']['1']['timeline_layer'], 2)
                self.assertEqual(set(result['layer_mapping']), {'0', '1', '2', '4', '5'} if weapon else {'1', '2', '4'})
                for kind, item in (('weapon', weapon), ('armor', armor)):
                    if item == 0:
                        self.assertEqual(result['equipment'][kind],
                                         {'item': 0, 'item_type': None, 'image_number': None, 'empty': True})
                if not weapon:
                    self.assertFalse(any('/hw' in name for name in result['source_sha256']))
                if not weapon and not armor:
                    self.assertNotIn('data/script/item.sct', result['source_sha256'])
                width, height = result['tile_width'], result['tile_height']
                ax, ay = result['anchor']
                count, mirrors, checked = 0, set(), set()
                with Image.open(output / 'atlas.png') as atlas:
                    for clip in result['clips']:
                        action, direction = self.ina['actions'][clip['action']], clip['direction']
                        self.assertEqual(len(clip['steps']), len(action['steps']))
                        for tick, step in enumerate(clip['steps']):
                            original = action['steps'][tick]
                            files = {1: body, 2: 'he000.an', 4: 'hh000.an'}
                            if weapon:
                                files[5 if direction == 0 else 0] = 'hw024.an'
                            layers = sorted(files, key=lambda layer: original['layers'][layer]['order'][direction])
                            self.assertEqual([r['layer'] for r in step['refs']], layers)
                            expected_parts = []
                            for layer, ref in zip(layers, step['refs']):
                                # Fixed original 5-bank geometry independently of resolve().
                                timeline = 4 if layer == 4 else 2
                                rec = original['layers'][timeline]
                                d = (direction + action['direction_offsets'][direction] + rec['rotation']) % 8
                                index = rec['frame'] + 46 * (0, 1, 2, 3, 4, 3, 2, 1)[d]
                                mirror = d > 4
                                self.assertEqual((ref['file'], ref['timeline_layer'], ref['frame'], ref['mirror']),
                                                 (files[layer], timeline, index, mirror))
                                frame = (self.hair if layer == 4 and color != 65535 else self.raw[files[layer]])[index]
                                x, y, image = frame['x'], frame['y'], frame['image']
                                self.assertEqual(ref['source_xy'], [x, y])
                                if mirror:
                                    x = -x - image.width
                                    image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                                self.assertEqual(ref['draw_xy'], [x, y])
                                expected_parts.append((x, y, image))
                                mirrors.add(mirror)
                                count += 1
                            signature = tuple((r['layer'], r['frame'], r['mirror']) for r in step['refs'])
                            if signature in checked:
                                continue
                            checked.add(signature)
                            pad = 128
                            wide = Image.new('RGBA', (width + pad * 2, height + pad * 2))
                            for x, y, image in expected_parts:
                                wide.alpha_composite(image, (pad + ax + x, pad + ay + y))
                            left, top, right, bottom = wide.getchannel('A').getbbox()
                            self.assertGreaterEqual(left, pad)
                            self.assertGreaterEqual(top, pad)
                            self.assertLessEqual(right, pad + width)
                            self.assertLessEqual(bottom, pad + height)
                            tile = step['tile']
                            x, y = tile % 10 * width, tile // 10 * height
                            self.assertEqual(atlas.crop((x, y, x + width, y + height)).tobytes(),
                                             wide.crop((pad, pad, pad + width, pad + height)).tobytes())
                self.assertEqual(count, 4896 if weapon else 3672)
                self.assertEqual(mirrors, {False, True})
                self.assertGreater(len(checked), 300)

    def test_explicit_tint_keeps_geometry_for_every_equipment_branch(self):
        for weapon, armor in ((0, 0), (0, 9001), (9315, 0)):
            original, original_dir = self.results[weapon, armor, 65535]
            tinted, tinted_dir = self.results[weapon, armor, 8569]
            self.assertEqual(original['bounds'], tinted['bounds'])
            self.assertNotEqual((original_dir / 'atlas.png').read_bytes(),
                                (tinted_dir / 'atlas.png').read_bytes())


if __name__ == '__main__':
    unittest.main()
