"""T888 map114 base sprites: real SCT/INA references and independent AN pixels."""
import _paths
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import build_gameplay_assets as builder
from ina import parse_ina
from research_core_icons import an_frames, pixels

PROJECT = Path(__file__).resolve().parents[2]


class Map114ActorAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', str(PROJECT/'var/t888/tests')))
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=parent)
        cls.out = Path(cls.temp.name)/'map114'
        with contextlib.redirect_stdout(io.StringIO()):
            cls.report = builder.build(builder.MAP114_ACTORS, cls.out)
        cls.packs = json.loads((cls.out/'gameplay-assets.js').read_text().removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_observed_selection_sct_mapping_and_source_hashes(self):
        path = PROJECT/'docs/evidence/t881-area-damage-actual03/report.json'
        self.assertEqual(builder.sha256(path), '0e6e8ab743da79a7eb2e4071e22b45317d4b77eaa85dbeb3eacafc287bd802d4')
        observed = set()
        for step in json.loads(path.read_text())['steps']:
            world = step.get('state', {}).get('world') or {}
            if world.get('map') == '114':
                observed.update(e['resource'] for e in world['entities'].values() if e['kind'] == 4)
        self.assertEqual(observed, {385,386,418,423})
        self.assertEqual(builder.MAP114_ACTORS, (385,386,418,423))
        self.assertTrue(set(builder.MAP114_ACTORS).issubset(builder.DEFAULT_ACTORS))
        self.assertEqual(len(builder.DEFAULT_ACTORS), len(set(builder.DEFAULT_ACTORS)))
        self.assertEqual(set(self.packs), {'385','386','418','423'})
        rows = {r[0]: r for r in builder.rows('monster')}
        for resource, name, sprite, effect in ((385,'超级生化赛普',523,810),(386,'死亡女仆',517,0),(418,'死神',522,0),(423,'雪地狮王',538,0)):
            key = str(resource)
            self.assertEqual(rows[key][:3], [key,name,str(sprite)])
            self.assertEqual(int(rows[key][8]), effect)  # Extra effects are outside base sprite coverage.
            self.assertEqual(self.packs[key]['source'], f'mh{sprite:03d}')
            self.assertEqual(self.report['map114_selection_sources'][key], builder.MAP114_SOURCE)
        self.assertEqual(self.report['source_sha256']['monster'], builder.QUEST_MONSTER_SCT_SHA256)
        for name, digest in self.report['sprite_source_sha256'].items():
            self.assertEqual(builder.sha256(builder.ROOT/name), digest)
        for name, digest in self.report['output_sha256'].items():
            self.assertEqual(builder.sha256(self.out/name), digest)

    def test_all_actions_directions_references_and_independent_original_pixels(self):
        references = mirrored = textures = 0
        for resource, pack in self.packs.items():
            ina = parse_ina(builder.ROOT/f'sprite/{pack["source"]}.ina')
            frames = an_frames((builder.ROOT/f'sprite/{pack["source"]}.an').read_bytes())
            self.assertEqual(ina['enabled'], [1,0,0,0,0,0,0,0])
            self.assertEqual(ina['names'][0], pack['source'])
            self.assertEqual(ina['directions'], 8)
            self.assertEqual(ina['banks'][0], 5)
            self.assertEqual(set(pack['clips']), {f'{a}:{d}' for a in range(6) for d in range(8)})
            for action in ina['actions']:
                self.assertIn(action['id'], range(6))
                for direction in range(8):
                    clip = pack['clips'][f'{action["id"]}:{direction}']
                    self.assertEqual(clip['duration'], len(action['steps'])*50)
                    self.assertEqual(len(clip['steps']), len(action['steps']))
                    for step, exported in zip(action['steps'], clip['steps']):
                        # Independently apply the original five-bank reflection, without resolve().
                        layer = step['layers'][0]
                        d = (direction+action['direction_offsets'][direction]+layer['rotation'])%8
                        flip = d >= 5
                        bank = 4-d%4 if flip else d
                        index = layer['frame']+ina['strides'][0]*bank
                        self.assertTrue(0 <= index < len(frames))
                        self.assertIsNotNone(frames[index])
                        texture = pack['textures'][exported['texture']]
                        self.assertEqual((texture['source_frame'],texture['flip']), (index,flip))
                        self.assertEqual(exported['ms'], 50)  # Existing generic timing only.
                        references += 1
            with Image.open(self.out/pack['atlas']) as image:
                atlas = image.convert('RGBA')
            decoded = {}
            for texture in pack['textures']:
                index = texture['source_frame']
                frame = frames[index]
                if index not in decoded:
                    expected = Image.new('RGBA', (frame['w'],frame['h']))
                    for x,y,word in pixels(frame):
                        expected.putpixel((x,y), tuple((word >> s & 31)*255//31 for s in (10,5,0))+(255,))
                    decoded[index] = expected
                expected = decoded[index]
                dx,dy = frame['x'],frame['y']
                if texture['flip']:
                    dx = -dx-frame['w']
                    expected = expected.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    mirrored += 1
                self.assertEqual((texture['dx'],texture['dy']), (dx,dy))
                x,y,w,h = (texture[k] for k in ('sx','sy','w','h'))
                self.assertGreaterEqual(min(x,y),0)
                self.assertLessEqual(x+w,atlas.width)
                self.assertLessEqual(y+h,atlas.height)
                self.assertEqual((w,h),expected.size)
                self.assertEqual(atlas.crop((x,y,x+w,y+h)).tobytes(),expected.tobytes(),(resource,index,texture['flip']))
                textures += 1
            coverage = self.report['actor_coverage'][resource]
            for name in ('missing_actions','missing_frame_references','empty_source_frames'):
                self.assertEqual(coverage[name], [])
        self.assertEqual(references, 2656)
        self.assertEqual(textures, 936)
        self.assertGreater(mirrored, 0)

    def test_original_events_and_base_only_scope(self):
        expected = {
            '385': [(2,0,10),(3,2,7)],
            '386': [(2,2,34),(2,4,34),(3,1,67)],
            '418': [(2,9,9),(3,1,162)],
            '423': [(2,0,10),(3,5,203)],
        }
        counts = {'385':[28,28,7,7,14,1], '386':[29,16,5,5,8,1],
                  '418':[33,21,16,8,14,1], '423':[21,18,20,17,13,1]}
        for resource, pack in self.packs.items():
            ina = parse_ina(builder.ROOT/f'sprite/{pack["source"]}.ina')
            self.assertEqual([len(a['steps']) for a in ina['actions']], counts[resource])
            actual = [{'action':a['id'],'step':i,'events':s['events']}
                      for a in ina['actions'] for i,s in enumerate(a['steps']) if s['events'] != [-1]*5]
            pinned = [{'action':a,'step':i,'events':[event,-1,-1,-1,-1]} for a,i,event in expected[resource]]
            self.assertEqual(actual, pinned)
            scope = self.report['map114_base_scope'][resource]
            self.assertEqual(scope['ina_events'], pinned)
            self.assertEqual(scope['sct_attached_effect'], 810 if resource=='385' else 0)
            self.assertFalse(scope['attached_effect_exported'])
            self.assertFalse(scope['events_played'])
            for action in ina['actions']:
                offsets = [1,0,1,0,1,0,1,0] if action['id']==5 or (action['id']==4 and resource!='386') else [0]*8
                self.assertEqual(action['direction_offsets'], offsets)
                for step in action['steps']:
                    layer = step['layers'][0]
                    self.assertEqual(layer['flags'],32)
                    self.assertEqual(layer['raw_aux'],[0,0,0])
                    self.assertEqual(layer['rotation'],0)

    def test_source_mutation_or_invalid_reference_never_publishes(self):
        target = Path(self.temp.name)/'never'
        read = Path.read_bytes
        for resource, (sprite, _, _) in builder.MAP114_VERIFIED.items():
            for name in ('script/monster.sct',f'sprite/mh{sprite:03d}.ina',f'sprite/mh{sprite:03d}.an'):
                for missing in (False,True):
                    def changed(path):
                        if path == builder.ROOT/name:
                            if missing:
                                raise FileNotFoundError(path)
                            return read(path)+b'changed'
                        return read(path)
                    with self.subTest(resource=resource,name=name,missing=missing):
                        with patch.object(Path,'read_bytes',changed), self.assertRaises((ValueError,FileNotFoundError)):
                            builder.build([resource],target)
                        self.assertFalse(target.exists())
            with self.assertRaisesRegex(ValueError,'SCT mapping'):
                builder.load_actor(resource,{'sprite':1})
            def invalid(path):
                ina = parse_ina(path)
                ina['actions'][0]['steps'][0]['layers'][0]['frame'] = 999999
                return ina
            with patch.object(builder,'parse_ina',invalid), self.assertRaisesRegex(ValueError,'invalid AN frame'):
                builder.build([resource],target)
            self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
