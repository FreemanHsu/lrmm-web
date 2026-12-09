"""T950 map014 base sprites: real SCT/INA references and independent AN pixels."""
import _paths
import contextlib
import io
import gzip
import hashlib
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


class Map014ActorAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', str(PROJECT/'var/t950-assets/tests')))
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=parent)
        cls.out = Path(cls.temp.name)/'map014'
        with contextlib.redirect_stdout(io.StringIO()):
            cls.report = builder.build(builder.MAP014_ACTORS, cls.out)
        cls.packs = json.loads((cls.out/'gameplay-assets.js').read_text().removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_observed_selection_sct_mapping_and_source_hashes(self):
        source = json.loads((PROJECT/'docs/evidence/t950-map014-actors/source.json').read_text())
        path = PROJECT/source['report_path']
        self.assertEqual(builder.sha256(path), 'd4e5b0c697a7f391fde894b8da337840130a3d75fc6c1a4b75a179ed8f075b22')
        observed = []
        for i, step in enumerate(json.loads(gzip.decompress(path.read_bytes()))['steps']):
            state = step.get('state', {})
            world = state.get('world') or {}
            if world.get('map') == '014':
                observed.append({'index': i, 'step': step['step'], 'epoch': state['epoch'],
                                 'entities': [{k:e[k] for k in ('key','resource','cell','entry_generation')}
                                              for e in world['entities'].values() if e['kind']==4]})
        self.assertEqual(observed, source['observed'])
        self.assertEqual({e['resource'] for s in observed for e in s['entities']}, {199,202,219,220,225,226,228})
        self.assertEqual(builder.MAP014_ACTORS, (199,202,219,220,225,226,228))
        self.assertTrue(set(builder.MAP014_ACTORS).issubset(builder.DEFAULT_ACTORS))
        self.assertEqual(len(builder.DEFAULT_ACTORS), len(set(builder.DEFAULT_ACTORS)))
        self.assertEqual(set(self.packs), {'199','202','219','220','225','226','228'})
        rows = {r[0]: r for r in builder.rows('monster')}
        for key, actor in source['actors'].items():
            self.assertEqual(rows[key], actor['row'])
            self.assertEqual(int(rows[key][8]), 0)
            self.assertEqual(self.packs[key]['source'], f'mh{int(rows[key][2]):03d}')
            self.assertEqual(builder.MAP014_VERIFIED[int(key)],
                             (int(rows[key][2]),actor['ina_sha256'],actor['an_sha256']))
            self.assertEqual(self.report['map014_selection_sources'][key], builder.MAP014_SOURCE)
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
            layer_id = 0 if resource in ('219','226') else 1
            self.assertEqual(ina['enabled'], [int(i==layer_id) for i in range(8)])
            self.assertEqual(ina['names'][layer_id], pack['source'])
            self.assertEqual(ina['directions'], 8)
            self.assertEqual(ina['banks'][layer_id], 5)
            self.assertEqual(set(pack['clips']), {f'{a}:{d}' for a in range(6) for d in range(8)})
            for action in ina['actions']:
                self.assertIn(action['id'], range(6))
                for direction in range(8):
                    clip = pack['clips'][f'{action["id"]}:{direction}']
                    self.assertEqual(clip['duration'], len(action['steps'])*50)
                    self.assertEqual(len(clip['steps']), len(action['steps']))
                    for step, exported in zip(action['steps'], clip['steps']):
                        # Independently apply the original five-bank reflection, without resolve().
                        layer = step['layers'][layer_id]
                        d = (direction+action['direction_offsets'][direction]+layer['rotation'])%8
                        flip = d >= 5
                        bank = 4-d%4 if flip else d
                        index = layer['frame']+ina['strides'][layer_id]*bank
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
        self.assertEqual(references, 2832)
        self.assertEqual(textures, 1196)
        self.assertGreater(mirrored, 0)

    def test_original_events_and_base_only_scope(self):
        source = json.loads((PROJECT/'docs/evidence/t950-map014-actors/source.json').read_text())
        for resource, pack in self.packs.items():
            ina = parse_ina(builder.ROOT/f'sprite/{pack["source"]}.ina')
            layer_id = ina['enabled'].index(1)
            expected = source['actors'][resource]['ina']
            self.assertEqual({k:ina[k] for k in expected if k!='actions'},
                             {k:v for k,v in expected.items() if k!='actions'})
            events = []
            for action, pinned in zip(ina['actions'], expected['actions']):
                self.assertEqual(action['id'], pinned['id'])
                self.assertEqual(len(action['steps']), pinned['step_count'])
                self.assertEqual(action['direction_offsets'], pinned['direction_offsets'])
                actual = [{'step':i,'values':s['events']} for i,s in enumerate(action['steps']) if s['events']!=[-1]*5]
                self.assertEqual(actual, pinned['events'])
                records = [json.loads(s) for s in sorted({json.dumps(s['layers'][layer_id],sort_keys=True) for s in action['steps']})]
                digest = hashlib.sha256(json.dumps(records,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                self.assertEqual(digest, pinned['layer_records_sha256'])
                events.extend({'action':action['id'],'step':e['step'],'events':e['values']} for e in actual)
            scope = self.report['map014_base_scope'][resource]
            self.assertEqual(scope['ina_events'], events)
            self.assertEqual(scope['sct_attached_effect'], 0)
            self.assertFalse(scope['attached_effect_exported'])
            self.assertFalse(scope['events_played'])

    def test_source_mutation_or_invalid_reference_never_publishes(self):
        target = Path(self.temp.name)/'never'
        read = Path.read_bytes
        for resource, (sprite, _, _) in builder.MAP014_VERIFIED.items():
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
                ina['actions'][0]['steps'][0]['layers'][ina['enabled'].index(1)]['frame'] = 999999
                return ina
            with patch.object(builder,'parse_ina',invalid), self.assertRaisesRegex(ValueError,'invalid AN frame'):
                builder.build([resource],target)
            self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
