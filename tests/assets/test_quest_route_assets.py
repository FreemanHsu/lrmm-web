"""T563: four original quest1 route resources, without live-spawn claims."""
import _paths
import contextlib
import io
import os
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import build_gameplay_assets as gameplay
from build_npc_assets import build_npc_assets, digest, parse_npc, VERIFIED
from ina import parse_ina, parse_ina_bytes, resolve
from research_core_icons import an_frames, pixels

PROJECT = Path(__file__).resolve().parents[2]
CLIENT = gameplay.ROOT.parent
EVIDENCE = PROJECT/'docs/evidence/t563-quest-route-art-source.json'


def read_packs(path):
    return json.loads(path.read_text().removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))


def actor_digest(actor):
    return digest(json.dumps(actor, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode())


class QuestRouteAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', str(PROJECT/'var/t563-assets/tests')))
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=parent)
        cls.out = Path(cls.temp.name)
        cls.evidence = json.loads(EVIDENCE.read_text())
        # Preserve the archived T563 eight-NPC payload and all its byte checks.
        # Current default NPC251 coverage is in test_npc251_assets/test_npc_assets.
        cls.npcs = build_npc_assets(CLIENT, cls.out, resources=(16,17,28,84,90,210,267,383))
        # Preserve the archived eighteen-actor T563 output hashes; new default197
        # has separate T604 coverage plus the current-default pixel regression.
        with contextlib.redirect_stdout(io.StringIO()):
            cls.report = gameplay.build(actors=gameplay.LEGACY_ACTORS+gameplay.BEGINNER_ACTORS+gameplay.QUEST_ROUTE_ACTORS, output_dir=cls.out)
        cls.monsters = read_packs(cls.out/'gameplay-assets.js')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_original_fingerprints_exact_mapping_and_configuration_provenance(self):
        for name, expected in self.evidence['source_sha256'].items():
            blob = (CLIENT/name).read_bytes()
            self.assertEqual((len(blob), digest(blob)), (expected['size'], expected['sha256']), name)
        self.assertEqual(digest((PROJECT/'docs/evidence/t558-quest-entry-source.json').read_bytes()),
                         self.evidence['t558_source_evidence_sha256'])
        meta = parse_npc((CLIENT/'data/script/N0210.sct').read_bytes(), 210)
        self.assertEqual(meta, self.evidence['npc']['210']['metadata'])
        self.assertEqual(meta['raw_fields'], ['210', '德比', '5', '5', '1', '51', '0'])
        self.assertEqual(gameplay.QUEST_ROUTE_ACTORS, (149, 201, 252))
        rows = {r[0]: r for r in gameplay.rows('monster')}
        for n, name, sprite in ((149, '天使蜜蜂', 44), (201, '刺球', 63), (252, '尖甲虫', 97)):
            self.assertEqual(rows[str(n)], self.evidence['monsters'][str(n)]['monster_sct_row'])
            self.assertEqual(rows[str(n)][1:3], [name, str(sprite)])
            self.assertEqual(self.monsters[str(n)]['source'], f'mh{sprite:03d}')
            self.assertEqual(self.report['quest_route_selection_sources'][str(n)], gameplay.QUEST_ROUTE_SOURCE)
            self.assertIn('not live observed', gameplay.QUEST_ROUTE_SOURCE)
        self.assertFalse(set(gameplay.QUEST_ROUTE_ACTORS) & set(gameplay.BEGINNER_ACTORS))

    def test_npc_original_six_frames_eighteen_steps_and_loop_clock(self):
        actor = self.npcs['npc:210']
        self.assertEqual((actor['source'], actor['name'], actor['directions']), ('np005', '德比', 1))
        self.assertEqual(set(actor['clips']), {'0:0'})
        refs = actor['source_references']['0:0']
        self.assertEqual(actor['source_references'], self.evidence['npc']['210']['references'])
        self.assertEqual([r['parts'] for r in refs], [[dict(layer=0, order=0, frame=i//3,
                         mirror=False, an='np005')] for i in range(18)])
        clip = actor['clips']['0:0']
        self.assertEqual((len(actor['textures']), clip['ina_steps'], clip['duration']), (6, 18, 3900))
        self.assertEqual([s['ms'] for s in clip['steps']], [50]*18+[3000])
        self.assertEqual(clip['steps'][-1], dict(texture=0, ms=3000, hold='loop_pause'))
        index = counter = deadline = 0
        for now in range(25, 7851, 25):
            if now > deadline:
                counter += 1
                if counter == 2:
                    counter = 0
                    index += 1
                    if index == 18:
                        index = 0
                        deadline = now+3000
            t = now % clip['duration']
            for step in clip['steps']:
                if t < step['ms']:
                    self.assertEqual(actor['textures'][step['texture']]['parts'][0]['frame'], index//3, now)
                    break
                t -= step['ms']

    def test_all_monster_actions_directions_source_references_and_explicit_gaps(self):
        for n in gameplay.QUEST_ROUTE_ACTORS:
            actor = self.monsters[str(n)]
            recorded = self.evidence['monsters'][str(n)]
            ina = parse_ina(gameplay.ROOT/f'sprite/{actor["source"]}.ina')
            frames = an_frames((gameplay.ROOT/f'sprite/{actor["source"]}.an').read_bytes())
            layer, = [i for i, enabled in enumerate(ina['enabled']) if enabled]
            self.assertEqual({k: ina[k] for k in recorded['ina']}, recorded['ina'])
            self.assertEqual(set(actor['clips']), {f'{a}:{d}' for a in range(6) for d in range(8)})
            self.assertEqual({str(a['id']): len(a['steps']) for a in ina['actions']}, recorded['actions'])
            self.assertEqual(sorted({v for a in ina['actions'] for s in a['steps'] for v in s['events'] if v != -1}), recorded['events'])
            for action in ina['actions']:
                for direction in range(8):
                    key = f'{action["id"]}:{direction}'
                    clip = actor['clips'][key]
                    self.assertEqual(len(clip['steps']), len(action['steps']))
                    self.assertEqual(clip['duration'], len(action['steps'])*50)
                    actual_refs = []
                    for original, exported in zip(action['steps'], clip['steps']):
                        rec = original['layers'][layer]
                        self.assertEqual((rec['flags'], rec['rotation'], rec['raw_aux']), (32, 0, [0, 0, 0]))
                        ref = list(resolve(ina, action, original, layer, direction))
                        self.assertTrue(0 <= ref[0] < len(frames))
                        texture = actor['textures'][exported['texture']]
                        self.assertEqual([texture['source_frame'], texture['flip']], ref)
                        self.assertEqual(exported['ms'], 50)
                        actual_refs.append(ref)
                    self.assertEqual(actual_refs, recorded['references'][key])
            coverage = self.report['actor_coverage'][str(n)]
            self.assertEqual(coverage, recorded['coverage'])
            self.assertEqual(coverage['missing_actions'], [])
            self.assertEqual(coverage['missing_frame_references'], [])
            self.assertEqual(len([f for f in frames if f is None]), 15)
            self.assertEqual(coverage['empty_source_frames'], [])
            self.assertTrue(all(frames[t['source_frame']] is not None for t in actor['textures']))

    def test_every_new_texture_original_pixels_transparency_mirror_and_anchor(self):
        mirrored = empty = 0
        actors = [(self.npcs['npc:210'], self.evidence['npc']['210'], True)]
        actors += [(self.monsters[str(n)], self.evidence['monsters'][str(n)], False) for n in gameplay.QUEST_ROUTE_ACTORS]
        for actor, recorded, is_npc in actors:
            frames = an_frames((gameplay.ROOT/f'sprite/{actor["source"]}.an').read_bytes())
            with Image.open(self.out/actor['atlas']) as image:
                atlas = image.convert('RGBA')
            cached = {}
            for texture in actor['textures']:
                idx = texture['parts'][0]['frame'] if is_npc else texture['source_frame']
                flip = texture['parts'][0]['mirror'] if is_npc else texture['flip']
                frame = frames[idx]
                if idx not in cached:
                    expected = Image.new('RGBA', (frame['w'], frame['h']) if frame else (1, 1))
                    if frame:
                        for x, y, word in pixels(frame):  # Independent scanline decoder.
                            expected.putpixel((x, y), tuple((word>>s&31)*255//31 for s in (10, 5, 0))+(255,))
                        self.assertEqual(digest(expected.tobytes()), recorded['an_frames'][idx]['rgba_sha256'])
                    else:
                        self.assertTrue(recorded['an_frames'][idx]['empty'])
                    cached[idx] = expected
                expected = cached[idx]
                dx, dy = (frame['x'], frame['y']) if frame else (0, 0)
                if frame and flip:
                    dx = -dx-frame['w']
                    expected = expected.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    mirrored += 1
                if is_npc:
                    dy -= 7
                    self.assertEqual(texture['anchor'], [-dx, -dy])
                empty += frame is None
                self.assertEqual((texture['dx'], texture['dy']), (dx, dy))
                self.assertEqual((texture['w'], texture['h']), expected.size)
                x, y = texture['sx'], texture['sy']
                self.assertGreaterEqual(min(x, y), 0)
                self.assertLessEqual(x+texture['w'], atlas.width)
                self.assertLessEqual(y+texture['h'], atlas.height)
                crop = atlas.crop((x, y, x+texture['w'], y+texture['h']))
                self.assertEqual(crop.tobytes(), expected.tobytes(), (actor['source'], idx, flip))
        self.assertGreater(mirrored, 0)
        self.assertEqual(empty, 0)  # All source empty records are unreferenced.

    def test_old_seven_npcs_fifteen_monsters_and_shared_catalog_unchanged(self):
        self.assertEqual(set(self.npcs), {f'npc:{n}' for n in (16,17,28,84,90,210,267,383)})
        self.assertEqual(set(self.monsters), set(self.evidence['old_actors']['gameplay']) | {'149','201','252'})
        for kind, actors, count in (('npc', self.npcs, 7), ('gameplay', self.monsters, 15)):
            self.assertEqual(len(self.evidence['old_actors'][kind]), count)
            for key, expected in self.evidence['old_actors'][kind].items():
                self.assertEqual(actor_digest(actors[key]), expected['actor_sha256'], (kind, key))
                self.assertEqual(digest((self.out/actors[key]['atlas']).read_bytes()), expected['png_sha256'], (kind, key))
        for name, expected in self.evidence['unchanged_shared_outputs'].items():
            self.assertEqual(digest((self.out/name).read_bytes()), expected)
        for name, expected in self.evidence['output_sha256'].items():
            self.assertEqual(digest((self.out/name).read_bytes()), expected, name)

    def test_changed_missing_source_and_out_of_range_references_publish_nothing(self):
        read = Path.read_bytes
        sources = list(VERIFIED[210]['files']) + ['data/script/monster.sct']
        sources += [f'data/sprite/mh{s:03d}.{ext}' for s in (44,63,97) for ext in ('ina','an')]
        for source in sources:
            npc = source in VERIFIED[210]['files']
            for missing in (False, True):
                def changed(path):
                    if path == CLIENT/source:
                        if missing:
                            raise FileNotFoundError(path)
                        return read(path)+b'bad'
                    return read(path)
                target = self.out/'never-published'
                with self.subTest(source=source, missing=missing), patch.object(Path, 'read_bytes', changed):
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        if npc:
                            build_npc_assets(CLIENT, target, [210])
                        else:
                            gameplay.build(gameplay.QUEST_ROUTE_ACTORS, target)
                self.assertFalse(target.exists())
        def bad_npc(data):
            ina = parse_ina_bytes(data)
            ina['actions'][0]['steps'][0]['layers'][0]['frame'] = 9999
            return ina
        with patch('build_npc_assets.parse_ina_bytes', bad_npc):
            with self.assertRaisesRegex(ValueError, 'beyond AN'):
                build_npc_assets(CLIENT, self.out/'bad-npc', [210])
        self.assertFalse((self.out/'bad-npc').exists())
        def bad_monster(path):
            ina = parse_ina(path)
            layer = next(i for i,v in enumerate(ina['enabled']) if v)
            ina['actions'][0]['steps'][0]['layers'][layer]['frame'] = 9999
            return ina
        with patch('build_gameplay_assets.parse_ina', bad_monster):
            with self.assertRaisesRegex(ValueError, 'invalid AN frame'):
                gameplay.build(gameplay.QUEST_ROUTE_ACTORS, self.out/'bad-monster')
        self.assertFalse((self.out/'bad-monster').exists())


if __name__ == '__main__':
    unittest.main()
