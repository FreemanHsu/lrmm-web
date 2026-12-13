"""Offline checks for the bounded ordinary equipment compiler; no live service."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from build_avatar import UnsupportedAppearance, _equipment, build_avatar, read_an
from decode import CLIENT
from ina import FormatError, parse_ina, resolve
from protocol import TABLE, crypt

PROJECT = Path(__file__).resolve().parents[2]
CLIENT_ROOT = Path(os.environ.get('LRMM_CLIENT_ROOT', CLIENT))
OUTPUT = PROJECT / 'var/t197-avatar/tests'


class AvatarRejectionTests(unittest.TestCase):
    def setUp(self):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=OUTPUT)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_unknown_character_types_are_rejected_before_source_access(self):
        for value in (4, 255, -1, True, '0'):
            with self.subTest(value=value), self.assertRaisesRegex(UnsupportedAppearance, 'expected hero type 0..3'):
                build_avatar(self.root, self.root / 'out', value, 9315, 9001)
        self.assertFalse((self.root / 'out').exists())

    def test_cross_type_and_unverified_equipment_rejected_before_source_access(self):
        for kind, weapon, armor in ((0, 5925, 0), (3, 5911, 0), (1, 9315, 9001),
                                    (2, 219, 5917), (3, 5925, 9001)):
            with self.subTest(kind=kind, weapon=weapon, armor=armor), self.assertRaisesRegex(
                    UnsupportedAppearance, 'Unverified hero'):
                build_avatar(self.root, self.root / 'out', kind, weapon, armor)
        self.assertFalse((self.root / 'out').exists())

    def test_missing_items_and_transformations_do_not_fall_back(self):
        script = self.root / 'data/script'
        script.mkdir(parents=True)
        # Only columns 0/5/6 matter for the proven mapping; unknown items fail.
        rows = '9315\tx\t0\t0\t0\t1\t25\n9001\tx\t0\t0\t0\t2\t18\n'
        (script / 'item.sct').write_bytes(crypt(rows.encode(), 123, TABLE[500]))
        with self.assertRaisesRegex(UnsupportedAppearance, 'absent'):
            build_avatar(self.root, self.root / 'out', 0, 5911, 9001)
        with self.assertRaisesRegex(UnsupportedAppearance, 'unsupported item_type'):
            build_avatar(self.root, self.root / 'out', 0, 9315, 9001)
        self.assertFalse((self.root / 'out').exists())

    def test_an_corruption_and_unknown_pixel_encoding_fail_explicitly(self):
        path = self.root / 'bad.an'
        for data in (b'', struct.pack('<I', 1), struct.pack('<I', 1) + b'\x31\x75',
                     struct.pack('<I', 1) + b'\x30\x75' + b'junk',
                     struct.pack('<IhhHHI', 1, 0, 0, 1, 1, 0),
                     struct.pack('<IhhHHI', 1, 0, 0, 1, 1, 2) + b'\0\0'):
            with self.subTest(data=data), self.assertRaises(FormatError):
                path.write_bytes(data)
                read_an(path)


class StarterArmorTests(unittest.TestCase):
    def test_zero_image_exception_is_only_for_verified_armor(self):
        for kind, item, visual_type, image in [('weapon', 5905, 0, 0), ('armor', 5904, 0, 0),
                                              ('armor', 5905, 5, 0), ('armor', 5905, 0, 1)]:
            row = {'item': item, 'item_type': visual_type, 'image_number': image}
            with self.subTest(kind=kind, row=row), self.assertRaises(UnsupportedAppearance):
                _equipment({item: row}, item, kind)

    def test_equipped_5905_matches_pinned_body_bank_zero(self):
        required = ['data/script/item.sct', 'data/sprite/hg000.ina', 'data/sprite/hb000.an',
                    'data/sprite/he000.an', 'data/sprite/hh000.an']
        if not all((CLIENT_ROOT / p).is_file() for p in required):
            self.skipTest('Original type0 client resources unavailable')
        catalog = crypt((CLIENT_ROOT / required[0]).read_bytes(), 123, TABLE[500]).decode('gb18030')
        row, = [line.split('\t') for line in catalog.splitlines() if line.startswith('5905\t')]
        self.assertEqual((row[5], row[6], row[13], row[14]), ('0', '0', '15', '3'))
        for color in (8569, 22176, 23017):
            with tempfile.TemporaryDirectory() as temp:
                actor = build_avatar(CLIENT_ROOT, temp, 0, 0, 5905, color)
                self.assertEqual(actor['key'], f'type0-hb000-unarmed-a5905-w0-c{color}-hair-layer4-v2')
                self.assertEqual(actor['equipment']['armor'], {'item': 5905, 'item_type': 0, 'image_number': 0})
                self.assertEqual(actor['layer_mapping']['1']['file'], 'hb000.an')
                self.assertEqual(len(actor['clips']), 72)
                self.assertEqual(sum(len(c['steps']) for c in actor['clips']), 1224)
                files = json.loads((PROJECT / 'assets-manifest.json').read_text())['files']
                base = f'appearance/type0-hb000-unarmed-a0-w0-c{color}-hair-layer4-v2/'
                for name in ('atlas.png', 'contact-sheet.png'):
                    self.assertEqual(hashlib.sha256((Path(temp) / name).read_bytes()).hexdigest(),
                                     files[base + name]['sha256'])


class WorldGearTests(unittest.TestCase):
    def test_original_render_banks_for_every_ordinary_weapon_and_body(self):
        from equipment_profiles import ITEMS, hero_mask, profile
        from build_avatar import _catalog
        source = CLIENT_ROOT / 'data/script/item.sct'
        if not source.is_file():
            self.skipTest('Original client resources unavailable')
        catalog = _catalog(source)
        for kind, low, warrior in ((0, 189, 8346), (1, 199, 8347), (2, 219, 8349), (3, 209, 8348)):
            weapons = {i for i in ITEMS if profile(i)['equip_part0'] == 1 and
                       hero_mask(kind) & (1 << profile(i)['equip_type'])}
            series = {base + kind for base in (5911, 5922, 5933, 5944, 6108)}
            self.assertEqual(weapons, series | {low, low + 1, low + 2, low + 3, warrior, warrior + 11})
            for item in weapons:
                self.assertEqual(_equipment(catalog, item, 'weapon'),
                                 dict(item=item, item_type=0 if item in series else 1,
                                      image_number=3 if item == 6108 + kind else 2 if item == low + 3 else 1))
        armor = {i for i in ITEMS if profile(i)['equip_part0'] == 3}
        self.assertEqual(armor, {5905, 5916, 5927, 5938, 6102, 8353, 8364})
        for item in armor:
            self.assertEqual(_equipment(catalog, item, 'armor'), dict(item=item, item_type=0, image_number=0))

    def test_type3_silver_weapon_and_lotus_armor_equal_the_selected_banks(self):
        if not (CLIENT_ROOT / 'data/sprite/hg300.ina').is_file():
            self.skipTest('Original type3 client resources unavailable')
        OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
            a, b = Path(tmp) / 'a', Path(tmp) / 'b'
            base = build_avatar(CLIENT_ROOT, a, 3, 5914, 0, 605)
            worn = build_avatar(CLIENT_ROOT, b, 3, 5925, 5927, 605)
            self.assertNotEqual(base['key'], worn['key'])
            self.assertEqual(worn['layer_mapping']['1']['file'], 'hb300.an')
            self.assertEqual(worn['layer_mapping']['0']['file'], 'hw300.an')
            self.assertEqual(worn['layer_mapping']['4']['file'], 'hh300.an')
            self.assertEqual(len(worn['clips']), 72)
            self.assertEqual(sum(len(c['steps']) for c in worn['clips']), 1368)
            self.assertEqual(base['clips'], worn['clips'])
            self.assertEqual((a / 'atlas.png').read_bytes(), (b / 'atlas.png').read_bytes())

    def test_tiger_gear_keeps_the_third_weapon_bank_and_original_body(self):
        if not (CLIENT_ROOT / 'data/sprite/hg300.ina').is_file():
            self.skipTest('Original client resources unavailable')
        OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
            base, worn = Path(tmp)/'base', Path(tmp)/'worn'
            for hero, color in enumerate((8569, 10719, 5624, 605)):
                weapon = 6108 + hero
                actor = build_avatar(CLIENT_ROOT, worn, hero, weapon, 6102, color)
                self.assertEqual(actor['equipment']['weapon'], dict(item=weapon, item_type=0, image_number=3))
                self.assertEqual(actor['layer_mapping']['1']['file'], f'hb{hero}00.an')
                for layer in ('0', '5'):
                    self.assertEqual(actor['layer_mapping'][layer]['file'], f'hw{hero}02.an')
                self.assertEqual(len(actor['clips']), 72)
                self.assertEqual(sum(len(c['steps']) for c in actor['clips']), (1224, 1392, 1456, 1368)[hero])
            unarmored = build_avatar(CLIENT_ROOT, base, 3, 6111, 0, 605)
            self.assertEqual(actor['clips'], unarmored['clips'])
            self.assertEqual((base/'atlas.png').read_bytes(), (worn/'atlas.png').read_bytes())
            read = Path.read_bytes
            with patch.object(Path, 'read_bytes', lambda p: read(p) + (b'!' if p.name == 'hw302.an' else b'')):
                with self.assertRaisesRegex(UnsupportedAppearance, 'tiger weapon layer'):
                    build_avatar(CLIENT_ROOT, Path(tmp)/'changed', 3, 6111, 0, 605)
                self.assertFalse((Path(tmp)/'changed').exists())


class AvatarSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        required = ['data/script/item.sct', 'data/sprite/hg000.ina', 'data/sprite/hw024.an',
                    'data/sprite/hb018.an', 'data/sprite/he000.an', 'data/sprite/hh000.an']
        missing = [p for p in required if not (CLIENT_ROOT / p).is_file()]
        if missing:
            raise unittest.SkipTest('Original client resources unavailable; set LRMM_CLIENT_ROOT: ' + ', '.join(missing))
        OUTPUT.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=OUTPUT)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.output = Path(cls.temp.name) / 'first'
        cls.result = build_avatar(CLIENT_ROOT, cls.output, 0, 9315, 9001)
        cls.ina = parse_ina(CLIENT_ROOT / 'data/sprite/hg000.ina')
        cls.assets = {name: read_an(CLIENT_ROOT / 'data/sprite' / name)
                      for name in ['hw024.an', 'hb018.an', 'he000.an', 'hh000.an']}

    def test_sct_resource_mapping_clips_and_every_reference(self):
        result = self.result
        self.assertEqual(result['equipment']['weapon']['image_number'], 25)
        self.assertEqual(result['equipment']['armor']['image_number'], 18)
        self.assertEqual(result['layer_mapping']['0']['file'], 'hw024.an')
        self.assertEqual(result['layer_mapping']['1']['file'], 'hb018.an')
        self.assertEqual(len(result['clips']), 72)
        count = 0
        lengths = [15, 24, 18, 20, 18, 1, 19, 21, 17]
        for clip in result['clips']:
            action, direction = self.ina['actions'][clip['action']], clip['direction']
            self.assertEqual(len(clip['steps']), lengths[clip['action']])
            self.assertEqual(clip['duration_ms'], sum(s['ms'] for s in clip['steps']))
            for tick, step in enumerate(clip['steps']):
                original = action['steps'][tick]
                self.assertEqual(step['source_offset'], original['offset'])
                self.assertEqual(step['events'], original['events'])
                self.assertEqual(step['ms'], 50 if tick % 2 == 0 else 25)
                expected = {1, 2, 4, 5 if direction == 0 else 0}
                self.assertEqual({r['layer'] for r in step['refs']}, expected)
                self.assertEqual([r['layer'] for r in step['refs']],
                                 sorted(expected, key=lambda layer: original['layers'][layer]['order'][direction]))
                for ref in step['refs']:
                    timeline = 4 if ref['layer'] == 4 else 2
                    index, mirror = resolve(self.ina, action, original, timeline, direction)
                    self.assertEqual((ref['frame'], ref['mirror']), (index, mirror))
                    self.assertEqual(ref['timeline_layer'], timeline)
                    self.assertEqual(result['layer_mapping'][str(ref['layer'])]['stride'], 46)
                    self.assertEqual(result['layer_mapping'][str(ref['layer'])]['banks'], 5)
                    frame = self.assets[ref['file']][index]
                    self.assertIsNotNone(frame)
                    self.assertEqual(ref['source_xy'], [frame['x'], frame['y']])
                    self.assertEqual(ref['source_offset'], frame['source_offset'])
                    count += 1
        self.assertEqual(count, 4896)  # Exactly one weapon, plus body/hair/head, on 1224 steps.

    def test_all_candidate_layers_resolve_with_original_sources(self):
        count = 0
        for spec in self.result['layer_mapping'].values():
            for action in self.ina['actions']:
                for direction in range(8):
                    for step in action['steps']:
                        index, _ = resolve(self.ina, action, step, spec['timeline_layer'], direction)
                        self.assertGreaterEqual(index, 0)
                        self.assertLess(index, len(self.assets[spec['file']]))
                        self.assertIsNotNone(self.assets[spec['file']][index])
                        count += 1
        self.assertEqual(count, 6120)  # Includes both candidate weapon layers in every direction.

    def test_atlas_pixels_and_bounds_against_oversized_independent_composition(self):
        result = self.result
        width, height = result['tile_width'], result['tile_height']
        ax, ay = result['anchor']
        with Image.open(self.output / 'atlas.png') as atlas:
            self.assertEqual(atlas.size, (width * 10, height * ((result['unique_images'] + 9) // 10)))
            self.assertIsNotNone(atlas.getchannel('A').getbbox())
            checked = set()
            for clip in result['clips']:
                for step in clip['steps']:
                    self.assertLess(step['tile'], result['unique_images'])
                    for ref in step['refs']:
                        if ref['alpha_bounds'] is None:
                            continue
                        left, top, right, bottom = ref['alpha_bounds']
                        self.assertGreaterEqual(left + ax, 0)
                        self.assertGreaterEqual(top + ay, 0)
                        self.assertLessEqual(right + ax, width)
                        self.assertLessEqual(bottom + ay, height)
                    # Recompose every distinct source composition on a canvas with
                    # generous margins. Compare bbox and pixels, not metadata alone.
                    signature = tuple((r['layer'], r['file'], r['frame'], r['mirror']) for r in step['refs'])
                    if signature in checked:
                        continue
                    checked.add(signature)
                    pad = 512
                    wide = Image.new('RGBA', (width + 2 * pad, height + 2 * pad))
                    for ref in step['refs']:
                        frame = self.assets[ref['file']][ref['frame']]
                        x, y, image = frame['x'], frame['y'], frame['image']
                        if ref['mirror']:
                            x = -x - image.width
                            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                        wide.alpha_composite(image, (pad + ax + x, pad + ay + y))
                    bbox = wide.getchannel('A').getbbox()
                    self.assertGreaterEqual(bbox[0], pad)
                    self.assertGreaterEqual(bbox[1], pad)
                    self.assertLessEqual(bbox[2], pad + width)
                    self.assertLessEqual(bbox[3], pad + height)
                    tile = step['tile']
                    x, y = tile % 10 * width, tile // 10 * height
                    self.assertEqual(atlas.crop((x, y, x + width, y + height)).tobytes(),
                                     wide.crop((pad, pad, pad + width, pad + height)).tobytes())
        with Image.open(self.output / 'contact-sheet.png') as sheet:
            self.assertEqual(sheet.size, (width * 8, (height + 22) * 9))

    def test_rebuild_is_byte_identical_and_provenance_matches(self):
        second = Path(self.temp.name) / 'second'
        rebuilt = build_avatar(CLIENT_ROOT, second, 0, 9315, 9001)
        self.assertEqual(rebuilt, self.result)
        for name in ('atlas.png', 'avatar.json', 'contact-sheet.png'):
            self.assertEqual((second / name).read_bytes(), (self.output / name).read_bytes())
        self.assertEqual(json.loads((second / 'avatar.json').read_text()), self.result)
        for relative, digest in self.result['source_sha256'].items():
            self.assertEqual(hashlib.sha256((CLIENT_ROOT / relative).read_bytes()).hexdigest(), digest)
        self.assertIn('appearance_effect_17', self.result['unsupported'])
        self.assertNotIn('color_field_8569', self.result['unsupported'])
        self.assertEqual(self.result['color'], 65535)
        self.assertIn('mounts', self.result['unsupported'])

    def test_unavailable_equipment_resource_never_uses_default(self):
        original = read_an
        def missing_weapon(path):
            if Path(path).name == 'hw024.an':
                raise FileNotFoundError('hw024.an missing')
            return original(path)
        with patch('build_avatar.read_an', side_effect=missing_weapon):
            with self.assertRaisesRegex(FileNotFoundError, 'hw024.an'):
                build_avatar(CLIENT_ROOT, Path(self.temp.name) / 'missing', 0, 9315, 9001)
        self.assertFalse((Path(self.temp.name) / 'missing').exists())


if __name__ == '__main__':
    unittest.main()
