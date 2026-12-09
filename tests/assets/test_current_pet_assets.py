"""T910 owned pet base sprites: real SCT/INA references and independent AN pixels."""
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


class CurrentPetAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', str(PROJECT/'var/t910/tests')))
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=parent)
        cls.out = Path(cls.temp.name)/'current-pets'
        with contextlib.redirect_stdout(io.StringIO()):
            cls.report = builder.build(builder.CURRENT_PET_ACTORS, cls.out)
        cls.packs = json.loads((cls.out/'gameplay-assets.js').read_text().removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_observed_selection_sct_mapping_and_source_hashes(self):
        path = PROJECT/'docs/evidence/t899-pet20-root/actual02/report.json'
        self.assertEqual(builder.sha256(path), 'f15e655f9fbd82c08f83dcba9341857a2e781459d6549242e8b8eaf7d98481b3')
        pets = json.loads(path.read_text())['initial_assets']['pets'].values()
        self.assertEqual(sorted((p['resource'],p['level'],p['variant']) for p in pets),
                         [(208,16,0),(208,16,0),(269,16,0),(278,35,1),(327,38,1),(341,38,1)])
        self.assertEqual(builder.CURRENT_PET_ACTORS, (341,327,278))
        self.assertTrue(set(builder.CURRENT_PET_ACTORS).issubset(builder.DEFAULT_ACTORS))
        self.assertEqual(len(builder.DEFAULT_ACTORS), len(set(builder.DEFAULT_ACTORS)))
        self.assertEqual(set(self.packs), {'341','327','278'})
        rows = {r[0]: r for r in builder.rows('monster')}
        for resource, name, sprite, effect in ((341,'变异大眼',180,0),(327,'斯芬克思',160,0),(278,'顽皮球',243,0)):
            key = str(resource)
            self.assertEqual(rows[key][:3], [key,name,str(sprite)])
            self.assertEqual(int(rows[key][8]), effect)  # Extra effects are outside base sprite coverage.
            self.assertEqual(self.packs[key]['source'], f'mh{sprite:03d}')
            self.assertEqual(self.report['current_pet_selection_sources'][key], builder.CURRENT_PET_SOURCE)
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
            self.assertEqual(ina['strides'][0], {'341':29,'327':28,'278':26}[resource])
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
        self.assertEqual(references, 1552)
        self.assertEqual(textures, 596)
        self.assertGreater(mirrored, 0)

    def test_original_events_and_base_only_scope(self):
        expected = {
            '341': [(2,5,215)],
            '327': [(2,2,209),(3,6,189)],
            '278': [(2,6,169),(3,6,169)],
        }
        counts = {'341':[12,12,12,12,4,1], '327':[10,12,10,10,14,1],
                  '278':[18,18,17,17,12,2]}
        for resource, pack in self.packs.items():
            ina = parse_ina(builder.ROOT/f'sprite/{pack["source"]}.ina')
            self.assertEqual([len(a['steps']) for a in ina['actions']], counts[resource])
            actual = [{'action':a['id'],'step':i,'events':s['events']}
                      for a in ina['actions'] for i,s in enumerate(a['steps']) if s['events'] != [-1]*5]
            pinned = [{'action':a,'step':i,'events':[event,-1,-1,-1,-1]} for a,i,event in expected[resource]]
            self.assertEqual(actual, pinned)
            scope = self.report['current_pet_base_scope'][resource]
            self.assertEqual(scope['ina_events'], pinned)
            self.assertEqual(scope['sct_attached_effect'], 0)
            self.assertFalse(scope['attached_effect_exported'])
            self.assertFalse(scope['events_played'])
            for action in ina['actions']:
                offsets = [1,0,1,0,1,0,1,0] if action['id'] in (4,5) else [0]*8
                self.assertEqual(action['direction_offsets'], offsets)
                for step in action['steps']:
                    layer = step['layers'][0]
                    self.assertEqual(layer['flags'],32)
                    self.assertEqual(layer['order'],[0]*8)
                    self.assertEqual(layer['raw_aux'],[0,0,0])
                    self.assertEqual(layer['rotation'],0)

    def test_source_mutation_or_invalid_reference_never_publishes(self):
        target = Path(self.temp.name)/'never'
        read = Path.read_bytes
        for resource, (sprite, _, _) in builder.CURRENT_PET_VERIFIED.items():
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
