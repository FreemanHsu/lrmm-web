"""Original static spawns on 002, 014, 017, 023 and 025, including reused sprites."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import _paths
import build_gameplay_assets as builder
from ina import parse_ina


# Offset, row, map, spawn layer, resource, name, sprite.
ROWS = (
    (15943, 25, 17, 4, 53, '奶嘴鹰', 20),
    (16819, 35, 17, 2, 93, '飞天猪', 30),
    (13116, 71, 14, 1, 203, '绿蔬', 64),
    (20488, 59, 23, 4, 247, '绿幽灵', 95),
    (20636, 60, 23, 4, 256, '小滚珠', 100),
    (604, 83, 2, 1, 214, '红眼蓝鲸', 73),
    (752, 84, 2, 1, 262, '猫巫', 135),
    (896, 88, 2, 2, 65, '阿呆', 23),
    (1040, 91, 2, 3, 29, '飞天龙', 14),
    (1184, 95, 2, 4, 272, '莫诺阿伊', 219),
    (1332, 96, 2, 4, 69, '小魔女', 24),
    (20784, 81, 25, 1, 129, '气球鹦', 39),
    (20932, 85, 25, 1, 101, '拳击兔', 32),
    (21080, 86, 25, 1, 165, '红鼻瓢虫', 48),
    (21228, 87, 25, 1, 234, '托娜西 ', 109),
    (21376, 90, 25, 1, 133, '蓝气球鹦', 40),
    (21524, 93, 25, 1, 221, '甜心宝贝', 79),
    (21672, 94, 25, 1, 235, '波理莫斯', 110),
    (21820, 97, 25, 1, 137, '博士鹰', 41),
    (21968, 98, 25, 1, 229, '哈普斯', 106),
    (22116, 99, 25, 1, 222, '甜心队长', 103),
    (22263, 100, 25, 1, 237, '花妖宝宝', 87),
)
# The spawn table uses older spellings. Verify the display names by exact resource
# ID against the separate static monster definitions and the client catalog.
SPAWN_NAMES = {272: '莫诺阿依', 234: '拖娜西', 235: '波里莫斯'}
MONSTER_OFFSETS = {
    214: 12552, 262: 17576, 65: 6287, 29: 2832, 272: 18660, 69: 6704,
    129: 8656, 101: 7928, 165: 9596, 234: 14643, 133: 8760, 221: 13288,
    235: 14748, 137: 8868, 229: 14128, 222: 13396, 237: 14960,
}
# Resource, enabled sprite layer, INA events, total action/direction step count.
ANIMATIONS = (
    ('53', 4, (195,), 544),
    ('93', 4, (146,), 664),
    ('203', 1, (192,), 416),
    ('214', 1, (158,), 368),
    ('262', 0, (153,), 544),
    ('65', 0, (216,), 624),
    ('69', 0, (151,), 304),
    ('129', 4, (158,), 400),
    ('165', 4, (212,), 496),
    ('234', 0, (210,), 544),
    ('133', 4, (158,), 400),
    ('221', 1, (206,), 336),
    ('235', 0, (194,), 592),
    ('137', 4, (174,), 472),
    ('229', 0, (), 368),
    ('222', 0, (206,), 496),
    ('237', 1, (182,), 400),
)


class HuntingMapActorAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', _paths.ROOT/'var/hunting-map-tests'))
        parent.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=parent)
        cls.addClassCleanup(temp.cleanup)
        out = Path(temp.name)/'actors'
        with contextlib.redirect_stdout(io.StringIO()):
            cls.report = builder.build(builder.HUNTING_MAP_ACTORS, out)
        cls.packs = json.loads((out/'gameplay-assets.js').read_text()
                               .removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE'), 'optional local static map image')
    def test_original_spawn_records(self):
        from research_quest_entry import RawExt, member, row
        fs = RawExt(Path(os.environ['LRMM_QUEST_IMAGE']))
        try:
            data = member(fs, 's_mob.MYD')
        finally:
            fs.f.close()
        for offset, index, zone, birth_layer, resource, name, _ in ROWS:
            v = row(data, offset, 61, index)['fields']
            self.assertEqual((int(v[1]), int(v[7]), int(v[14])), (zone, birth_layer, resource))
            # Some GB18030 names (69) also decode as valid but unrelated UTF-8.
            pos = offset
            for _ in range(15):
                pos += 1 + data[pos]
            self.assertEqual(data[pos+1:pos+1+data[pos]], SPAWN_NAMES.get(resource, name).encode('gb18030'))

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE'), 'optional local static data image')
    def test_002_025_monster_names_races_and_levels(self):
        from research_core_save import Ext3Snapshot, SOURCES
        from research_quest_entry import digest, row
        key = '/var/lib/mysql/S_Data/s_monster.MYD'
        fs = Ext3Snapshot(Path(os.environ['LRMM_QUEST_IMAGE']))
        try:
            data = fs.file(key)
        finally:
            fs.handle.close()
        self.assertEqual(digest(data), SOURCES[key]['sha256'])
        rows = {int(r[0]): r for r in builder.rows('monster')}
        self.assertEqual(set(MONSTER_OFFSETS), {r[4] for r in ROWS if r[2] in (2, 25)})
        for resource, offset in MONSTER_OFFSETS.items():
            fields = row(data, offset, 31, resource)['fields']
            pos = offset + 1 + data[offset]
            self.assertEqual(data[pos+1:pos+1+data[pos]], rows[resource][1].encode('gb18030'))
            self.assertEqual(fields[2:4], rows[resource][4:6])

    def test_actor_sources_and_existing_coverage(self):
        self.assertEqual(builder.HUNTING_MAP_ACTORS, tuple(int(r[0]) for r in ANIMATIONS))
        self.assertEqual(set(self.packs), {r[0] for r in ANIMATIONS})
        rows = {int(r[0]): r for r in builder.rows('monster')}
        for offset, index, zone, layer, resource, name, sprite in ROWS:
            self.assertEqual(builder.DEFAULT_ACTORS.count(resource), 1)
            self.assertEqual(rows[resource][1:3], [name, str(sprite)])
            if resource in (29, 101, 272):
                self.assertIn(resource, builder.SYNTHESIS_PARTNER_ACTORS)
                continue
            if zone == 23:
                self.assertIn(resource, builder.MAP023_ACTORS)
                continue
            key = str(resource)
            self.assertEqual(self.packs[key]['source'], f'mh{sprite:03d}')
            self.assertEqual(self.report['hunting_map_selection_sources'][key],
                             f's_mob.MYD offset {offset}, row {index}, map {zone:03d} layer {layer}')

    def test_original_banks_and_unplayed_events(self):
        # The default pack regression independently decodes every atlas pixel.
        for key, layer_id, events, count in ANIMATIONS:
            pack = self.packs[key]
            scope = self.report['hunting_map_base_scope'][key]
            self.assertEqual(scope['sct_attached_effect'], 0)
            self.assertFalse(scope['attached_effect_exported'])
            self.assertFalse(scope['events_played'])
            self.assertEqual({e for s in scope['ina_events'] for e in s['events'] if e >= 0}, set(events))
            ina = parse_ina(builder.ROOT/f'sprite/{pack["source"]}.ina')
            self.assertEqual(ina['enabled'], [int(i == layer_id) for i in range(8)])
            self.assertEqual((ina['directions'], ina['banks'][layer_id]), (8, 5))
            refs = 0
            for action in ina['actions']:
                for direction in range(8):
                    clip = pack['clips'][f'{action["id"]}:{direction}']
                    self.assertEqual(clip['duration'], len(action['steps'])*50)
                    self.assertEqual(len(clip['steps']), len(action['steps']))
                    for step, exported in zip(action['steps'], clip['steps']):
                        layer = step['layers'][layer_id]
                        d = (direction + action['direction_offsets'][direction] + layer['rotation']) % 8
                        bank = d if d < 5 else 8 - d
                        index = layer['frame'] + ina['strides'][layer_id] * bank
                        texture = pack['textures'][exported['texture']]
                        self.assertEqual((texture['source_frame'], texture['flip']), (index, d >= 5))
                        refs += 1
            self.assertEqual(refs, count)

    def test_changed_original_rejected(self):
        digest = builder.sha256
        for resource, (sprite, _, _) in builder.HUNTING_MAP_VERIFIED.items():
            with self.assertRaisesRegex(ValueError, 'SCT mapping'):
                builder.load_actor(resource, {'sprite': sprite+1})
            for ext in ('ina', 'an'):
                name = f'mh{sprite:03d}.{ext}'
                with patch.object(builder, 'sha256', lambda p: '' if p.name == name else digest(p)):
                    with self.assertRaisesRegex(ValueError, 'changed quest sprite'):
                        builder.load_actor(resource, {'sprite': sprite})


if __name__ == '__main__':
    unittest.main()
