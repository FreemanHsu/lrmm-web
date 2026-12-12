"""Original 017 and 014 actors selected from static map data, plus the two covered on 023."""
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
            self.assertEqual((int(v[1]), int(v[7]), int(v[14]), v[15]),
                             (zone, birth_layer, resource, name))

    def test_actor_sources_and_existing_023_coverage(self):
        self.assertEqual(builder.HUNTING_MAP_ACTORS, (53, 93, 203))
        self.assertEqual(set(self.packs), {'53', '93', '203'})
        rows = {int(r[0]): r for r in builder.rows('monster')}
        for offset, index, zone, layer, resource, name, sprite in ROWS:
            self.assertEqual(builder.DEFAULT_ACTORS.count(resource), 1)
            self.assertEqual(rows[resource][1:3], [name, str(sprite)])
            if zone == 23:
                self.assertIn(resource, builder.MAP023_ACTORS)
                continue
            key = str(resource)
            self.assertEqual(self.packs[key]['source'], f'mh{sprite:03d}')
            self.assertEqual(self.report['hunting_map_selection_sources'][key],
                             f's_mob.MYD offset {offset}, row {index}, map {zone:03d} layer {layer}')

    def test_original_banks_and_unplayed_events(self):
        # The default pack regression independently decodes every atlas pixel.
        for key, layer_id, event, count in [('53', 4, 195, 544), ('93', 4, 146, 664), ('203', 1, 192, 416)]:
            pack = self.packs[key]
            scope = self.report['hunting_map_base_scope'][key]
            self.assertEqual(scope['sct_attached_effect'], 0)
            self.assertFalse(scope['attached_effect_exported'])
            self.assertFalse(scope['events_played'])
            self.assertEqual({e for s in scope['ina_events'] for e in s['events'] if e >= 0}, {event})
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
