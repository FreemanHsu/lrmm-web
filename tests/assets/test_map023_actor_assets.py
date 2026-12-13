"""T614 actual map023 resources: original mapping, all references and pixels."""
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
from ina import parse_ina, resolve
from research_core_icons import an_frames, pixels

PROJECT = Path(__file__).resolve().parents[2]


def packs(path):
    return json.loads(path.read_text().removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))


class Map023ActorAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # T614 complete-file hashes bind its historical 23-actor build.
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', str(PROJECT/'var/t614-assets/tests')))
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=parent)
        cls.out = Path(cls.temp.name)
        cls.historical = builder.LEGACY_ACTORS+builder.BEGINNER_ACTORS+builder.QUEST_ROUTE_ACTORS+builder.QUEST2_ROUTE_ACTORS+builder.MAP023_ACTORS
        with contextlib.redirect_stdout(io.StringIO()):
            builder.build(cls.historical, cls.out)
        cls.evidence = json.loads((PROJECT/'docs/evidence/t614-map023-actors.json').read_text())
        cls.actors = packs(cls.out/'gameplay-assets.js')
        cls.report = json.loads((cls.out/'gameplay-assets-validation.json').read_text())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_actual_entry_selection_and_original_mapping(self):
        path = PROJECT/'docs/evidence/t612-quest2-leaf-route-live-02/report.json'
        self.assertEqual(builder.sha256(path), self.evidence['observed']['report_sha256'])
        report = json.loads(path.read_text())
        state = next(s['state'] for s in report['steps'] if s['step'] == 'before_normal_close')
        self.assertTrue(state['ready'])
        self.assertEqual((state['epoch'], state['world']['map']), (211, '023'))
        entities = [{k: e[k] for k in ('key','kind','resource','cell','entry_generation')}
                    for e in state['world']['entities'].values()]
        self.assertEqual(entities, self.evidence['observed']['entities'])
        self.assertEqual({e['resource'] for e in entities if e['kind'] == 4}, {198,215,247})
        path613 = Path(os.environ.get('LRMM_MAP023_OBSERVED_REPORT', str(PROJECT/self.evidence['observed_t613']['report_path'])))
        self.assertEqual(builder.sha256(path613), self.evidence['observed_t613']['report_sha256'])
        r613 = json.loads(path613.read_text())
        s613 = next(s['state'] for s in r613['steps'] if s['step'] == 'entry_213')
        self.assertEqual((s613['epoch'],s613['world']['map']), (213,'023'))
        entities613 = [{k:e[k] for k in ('key','kind','resource','cell','entry_generation')} for e in s613['world']['entities'].values()]
        self.assertEqual(entities613, self.evidence['observed_t613']['entities'])
        self.assertEqual({e['resource'] for e in entities613 if e['kind'] == 4}, set(builder.MAP023_ACTORS) | {197})
        self.assertEqual(builder.MAP023_ACTORS, (198,215,247,256))
        self.assertEqual(builder.DEFAULT_ACTORS, self.historical+builder.SYNTHESIS_PARTNER_ACTORS+builder.SYNTHESIS_RESULT_ACTORS+builder.MAP114_ACTORS+builder.FOREST_ACTORS+builder.PET_TARGET_ACTORS+builder.CURRENT_PET_ACTORS+builder.MAP014_ACTORS+builder.HUNTING_MAP_ACTORS+builder.FRONTIER_ACTORS)
        self.assertEqual(set(self.actors), {str(r) for r in self.historical})
        self.assertEqual(len(self.actors), 23)
        rows = {r[0]: r for r in builder.rows('monster')}
        for resource, name, sprite in ((198,'小可爱',60),(215,'小鬼',74),(247,'绿幽灵',95),(256,'小滚珠',100)):
            key = str(resource)
            self.assertEqual(rows[key], self.evidence['actors'][key]['row'])
            self.assertEqual(rows[key][:3], [key,name,str(sprite)])
            self.assertEqual(self.actors[key]['source'], f'mh{sprite:03d}')
            self.assertEqual(self.report['map023_selection_sources'][key], builder.MAP023_SOURCE)
        self.assertEqual(builder.sha256(builder.ROOT/'script/monster.sct'), self.evidence['monster_sct_sha256'])

    def test_all_original_frames_mirroring_anchors_and_clip_references(self):
        references = textures = mirrored = 0
        for resource in builder.MAP023_ACTORS:
            key = str(resource)
            actor = self.actors[key]
            recorded = self.evidence['actors'][key]
            ina = parse_ina(builder.ROOT/f'sprite/{actor["source"]}.ina')
            frames = an_frames((builder.ROOT/f'sprite/{actor["source"]}.an').read_bytes())
            self.assertEqual({k: ina[k] for k in recorded['ina']}, recorded['ina'])
            layer, = [i for i,v in enumerate(ina['enabled']) if v]
            self.assertEqual(layer, 1)
            self.assertEqual(set(actor['clips']), {f'{a}:{d}' for a in range(6) for d in range(8)})
            self.assertEqual(self.report['actor_coverage'][key], recorded['coverage'])
            self.assertEqual(recorded['coverage']['empty_source_frames'], [])
            for name, digest in recorded['source_sha256'].items():
                self.assertEqual(builder.sha256(builder.ROOT/name), digest)
            for action in ina['actions']:
                if not 0 <= action['id'] <= 5:
                    continue
                for direction in range(ina['directions']):
                    ck = f'{action["id"]}:{direction}'
                    clip = actor['clips'][ck]
                    self.assertEqual(len(clip['steps']), len(action['steps']))
                    self.assertEqual(clip['duration'], len(action['steps'])*50)
                    refs = []
                    for step, exported in zip(action['steps'], clip['steps']):
                        index, flip = resolve(ina, action, step, layer, direction)
                        self.assertTrue(0 <= index < len(frames))
                        self.assertIsNotNone(frames[index])
                        texture = actor['textures'][exported['texture']]
                        self.assertEqual((texture['source_frame'], texture['flip']), (index, flip))
                        self.assertEqual(exported['ms'], 50)  # Existing timing, not native fidelity.
                        refs.append([index, flip])
                        references += 1
                    self.assertEqual(refs, recorded['references'][ck])
            with Image.open(self.out/actor['atlas']) as image:
                atlas = image.convert('RGBA')
            decoded = {}
            for texture in actor['textures']:
                index = texture['source_frame']
                frame = frames[index]
                if index not in decoded:
                    expected = Image.new('RGBA', (frame['w'], frame['h']))
                    for x, y, word in pixels(frame):  # Independent original AN scanline decoder.
                        expected.putpixel((x, y), tuple((word >> s & 31)*255//31 for s in (10,5,0))+(255,))
                    decoded[index] = expected
                expected = decoded[index]
                dx, dy = frame['x'], frame['y']
                if texture['flip']:
                    dx = -dx-frame['w']
                    expected = expected.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    mirrored += 1
                self.assertEqual((texture['dx'], texture['dy']), (dx,dy))
                x,y,w,h = (texture[k] for k in ('sx','sy','w','h'))
                self.assertGreaterEqual(min(x,y), 0)
                self.assertLessEqual(x+w, atlas.width)
                self.assertLessEqual(y+h, atlas.height)
                self.assertEqual((w,h), expected.size)
                self.assertEqual(atlas.crop((x,y,x+w,y+h)).tobytes(), expected.tobytes(), (resource,index,texture['flip']))
                textures += 1
        self.assertEqual((references,textures), (2016, 808))
        self.assertGreater(mirrored, 0)

    def test_old_nineteen_actors_shared_outputs_and_output_hashes(self):
        self.assertEqual(len(self.evidence['old_actors']), 19)
        for key, recorded in self.evidence['old_actors'].items():
            import hashlib
            actor = self.actors[key]
            digest = hashlib.sha256(json.dumps(actor, sort_keys=True, separators=(',',':')).encode()).hexdigest()
            self.assertEqual(digest, recorded['actor_sha256'])
            self.assertEqual(builder.sha256(self.out/actor['atlas']), recorded['png_sha256'])
        for name, digest in self.evidence['unchanged_shared_outputs'].items():
            self.assertEqual(builder.sha256(self.out/name), digest)
        for name, digest in self.evidence['output_sha256'].items():
            self.assertEqual(builder.sha256(self.out/name), digest)

    def test_changed_missing_sources_and_mapping_publish_nothing(self):
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', str(PROJECT/'var/t614-assets/tests')))
        parent.mkdir(parents=True, exist_ok=True)
        read = Path.read_bytes
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            target = Path(tmp)/'never'
            for resource in builder.MAP023_ACTORS:
                key = str(resource)
                files = ['script/monster.sct'] + list(self.evidence['actors'][key]['source_sha256'])
                for name in files:
                    for missing in (True,False):
                        def changed(path):
                            if path == builder.ROOT/name:
                                if missing:
                                    raise FileNotFoundError(path)
                                return read(path)+b'bad'
                            return read(path)
                        with self.subTest(resource=resource, name=name, missing=missing):
                            with patch.object(Path,'read_bytes',changed), self.assertRaises((ValueError,FileNotFoundError)):
                                builder.build([resource],target)
                            self.assertFalse(target.exists())
                with self.assertRaisesRegex(ValueError,'SCT mapping'):
                    builder.load_actor(resource, {'sprite':1})
                def invalid(path):
                    ina = parse_ina(path)
                    layer = next(i for i,v in enumerate(ina['enabled']) if v)
                    ina['actions'][0]['steps'][0]['layers'][layer]['frame'] = 999999
                    return ina
                with patch.object(builder,'parse_ina',invalid), self.assertRaisesRegex(ValueError,'invalid AN frame'):
                    builder.build([resource],target)
                self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
