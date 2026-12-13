"""Zero equipment identity and stale-pack exclusion; no live/cache access."""
import _paths
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from build_avatar import RENDER_PROFILE, UnsupportedAppearance, _equipment, build_avatar
import build_supported_avatars as supported

OUTPUT = Path(__file__).resolve().parents[2] / 'var/t197-avatar-unit'


class EmptyEquipmentTests(unittest.TestCase):
    def test_tiger_appearance_fields_fail_closed(self):
        for item, kind, fields in ((6102, 'armor', (1, 0)), (6111, 'weapon', (0, 1)),
                                   (6111, 'weapon', (1, 3)), (6108, 'weapon', (0, 2))):
            value = dict(item=item, item_type=fields[0], image_number=fields[1])
            with self.subTest(item=item, fields=fields), self.assertRaises(UnsupportedAppearance):
                _equipment({item: value}, item, kind)
        for hero in range(3):
            with self.assertRaisesRegex(UnsupportedAppearance, 'Unverified hero'):
                build_avatar('/missing', OUTPUT/'invalid', hero, 6111, 6102)

    def test_zero_bypasses_catalog_even_if_a_row_zero_exists(self):
        for kind in ('weapon', 'armor'):
            self.assertEqual(_equipment({0: {'item': 0, 'item_type': 5, 'image_number': 19}}, 0, kind),
                             {'item': 0, 'item_type': None, 'image_number': None, 'empty': True})

    def test_unknown_nonzero_and_nonordinary_never_become_empty(self):
        for kind in ('weapon', 'armor'):
            for catalog, item in (({}, 42), ({42: {'item_type': 1, 'image_number': 0}}, 42),
                                  ({42: {'item_type': 5, 'image_number': 1}}, 42)):
                with self.subTest(kind=kind, catalog=catalog), self.assertRaises(UnsupportedAppearance):
                    _equipment(catalog, item, kind)

    def test_only_explicit_integer_zero_is_empty_before_any_file_access(self):
        for value in (None, False, True, '0', 0.0, -1, b'0'):
            for weapon, armor in ((value, 0), (0, value)):
                with self.subTest(weapon=weapon, armor=armor), patch('build_avatar._catalog') as catalog:
                    with self.assertRaisesRegex(UnsupportedAppearance, 'explicit nonnegative integer'):
                        build_avatar('/missing', OUTPUT / 'invalid', 0, weapon, armor)
                    catalog.assert_not_called()
        self.assertFalse((OUTPUT / 'invalid').exists())


def actor(color=8569):
    key = 'type0-hb000-unarmed-a0-w0'
    if color != 65535:
        key += f'-c{color}-{RENDER_PROFILE}'
    return {'key': key, 'render_profile': RENDER_PROFILE, 'character_type': 0,
            'equipment': {kind: {'item': 0, 'item_type': None, 'image_number': None, 'empty': True}
                          for kind in ('weapon', 'armor')},
            'color': color, 'color_rendering': {'layer': 4, 'mode': 'original_pixels' if color == 65535 else 'hair_tint'},
            'atlas': f'appearance/{key}/atlas.png', 'atlas_columns': 10, 'tile_width': 160,
            'tile_height': 160, 'anchor': [80, 120], 'limitations': ['conditional'],
            'supported': True, 'clips': []}


class CatalogProfileTests(unittest.TestCase):
    def setUp(self):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=OUTPUT)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def save(self, folder, value):
        path = self.root / folder
        path.mkdir(parents=True)
        (path / 'avatar.json').write_text(json.dumps(value))

    def test_old_body_tint_and_unversioned_sentinel_do_not_shadow_fresh_packs(self):
        fresh = actor()
        self.save('a-fresh', fresh)
        self.save('a-default', actor(65535))
        old = copy.deepcopy(fresh)
        old.pop('render_profile')
        old['key'] = 'type0-hb000-unarmed-a0-w0-c8569'
        old['color_rendering'] = {'layer': 1, 'mode': 'body_tint'}
        self.save('z-old', old)
        default_old = actor(65535)
        default_old.pop('render_profile')
        self.save('z-default-old', default_old)
        catalog = supported.collect_catalog(self.root)
        self.assertEqual(set(catalog), {'0:0:0:8569', '0:0:0:65535'})
        self.assertEqual(catalog['0:0:0:8569']['key'], fresh['key'])
        self.assertEqual(catalog['0:0:0:65535']['render_profile'], RENDER_PROFILE)
        self.assertEqual(catalog['0:0:0:8569']['equipment']['weapon']['image_number'], None)

    def test_inconsistent_profile_layer_mode_color_or_key_is_excluded(self):
        variants = [{'render_profile': 'future'}, {'color': None}, {'color': False}, {'color': 65536},
                    {'color_rendering': {'layer': 1, 'mode': 'hair_tint'}},
                    {'color_rendering': {'layer': 4, 'mode': 'body_tint'}},
                    {'key': 'old-c8569'}]
        for index, change in enumerate(variants):
            self.save(str(index), actor() | change)
        self.assertEqual(supported.collect_catalog(self.root), {})

    def test_builder_includes_fixed_conditional_empty_pack_with_reviewable_basis(self):
        fixtures = self.root / 'tests/fixtures'
        fixtures.mkdir(parents=True)
        (fixtures / 'entry-packets.json').write_text('["66"]')
        (fixtures / 'gameplay-fixture.json').write_text('["68"]')
        calls = []
        def build(client, output, kind, weapon, armor, color):
            calls.append((kind, weapon, armor, color))
            value = actor(color)
            value['character_type'] = kind
            value['equipment'] = {'weapon': {'item': weapon}, 'armor': {'item': armor}}
            value['key'] = f'type{kind}-a{armor}-w{weapon}' + (f'-c{color}-{RENDER_PROFILE}' if color != 65535 else '')
            return value
        with patch.object(supported, 'PROJECT', self.root), patch.object(supported, 'OUT', self.root / 'out'), \
             patch.object(supported, 'map_entry', return_value={'player': {'type': 0, 'color': 8569}}), \
             patch.object(supported, 'inventory_entry', return_value={'equipment': {'1': {'item': 9315}, '3': {'item': 9001}}}), \
             patch.object(supported, 'build_avatar', side_effect=build):
            catalog = supported.build(client_root=self.root / 'not-read-client')
        expected = {(0, 9315, 9001, color) for color in (65535, 8569, 23017, 22176)} | {
            (kind, weapon, 0, color) for kind, colors in enumerate(supported.HEAD_OPTIONS)
            for color in colors for weapon in (0, 5911 + kind, (192, 202, 222, 212)[kind], 6108 + kind)}
        self.assertEqual(set(calls), expected)
        self.assertEqual(len(calls), len(expected))
        self.assertEqual(set(catalog), {':'.join(map(str, key)) for key in expected})
        self.assertIn('not live state', catalog['0:0:0:8569']['build_basis'])
        self.assertEqual(len(catalog), 52)
        self.assertTrue((self.root / 'out/avatar-assets.js').is_file())


if __name__ == '__main__':
    unittest.main()
