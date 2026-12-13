"""T425: real SCT/INA references and independent AN pixel acceptance."""
import _paths
import contextlib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import build_gameplay_assets as builder
from ina import parse_ina, resolve
from research_core_icons import an_frames, pixels

PROJECT = Path(__file__).resolve().parents[2]


def read_pack(path):
    return json.loads(path.read_text().removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))


class BeginnerActorAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', str(PROJECT/'var/t659-assets/tests')))
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(prefix='t425-assets-', dir=parent)
        cls.out = Path(cls.temp.name)/'default'
        with contextlib.redirect_stdout(io.StringIO()):
            cls.report = builder.build(output_dir=cls.out)
        cls.packs = read_pack(cls.out/'gameplay-assets.js')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_selection_is_observed_kind4_union_plus_legacy(self):
        observed = set()
        for name in ('t415-beginner-growth-01', 't419-allocate-01', 't419-reentry-02'):
            report = json.loads((PROJECT/'docs/evidence'/name/'report.json').read_text())
            for key, entities in report.items():
                if key.endswith('visible_entities'):
                    observed.update(e['resource'] for e in entities if e['kind'] == 4)
        self.assertEqual(observed, set(builder.BEGINNER_ACTORS))
        self.assertEqual(set(self.packs), {str(r) for r in observed | set(builder.LEGACY_ACTORS) | set(builder.QUEST_ROUTE_ACTORS) | set(builder.QUEST2_ROUTE_ACTORS) | set(builder.MAP023_ACTORS) | set(builder.SYNTHESIS_PARTNER_ACTORS) | set(builder.SYNTHESIS_RESULT_ACTORS) | set(builder.FOREST_ACTORS) | set(builder.MAP114_ACTORS) | set(builder.PET_TARGET_ACTORS) | set(builder.CURRENT_PET_ACTORS) | set(builder.MAP014_ACTORS) | set(builder.HUNTING_MAP_ACTORS) | set(builder.FRONTIER_ACTORS)})
        self.assertNotIn('383', self.packs)
        for rid, sprite in zip(builder.BEGINNER_ACTORS, range(1, 9)):
            self.assertEqual(self.packs[str(rid)]['source'], f'mh{sprite:03d}')

    def test_return_route_additions_keep_all_133_earlier_actors(self):
        additions = (25, 49, 85, 97, 113, 125, 153, 177, 193, 194, 216, 233, 243, 246, 248, 255,
                     257, 494, 860, 862, 863, 1301, 1311, 1909, 1911)
        self.assertEqual(builder.RETURN_ACTORS, additions)
        prior = {k: v for k, v in self.packs.items() if int(k) not in additions + (245,)}
        self.assertEqual(len(prior), 133)
        raw = 'window.GAMEPLAY_ASSETS=' + json.dumps(prior, separators=(',', ':')) + ';\n'
        self.assertEqual(sha256(raw.encode()).hexdigest(), '8a05bbfd38be3585bff85d9c0005796b0db16a26e2a119fbbb8cfeb74f989d7d')
        for r, bank in ((85, 28), (193, 55), (194, 56), (216, 75), (257, 117)):
            self.assertEqual(self.packs[str(r)]['source'], f'mh{bank:03d}')

    def test_synthesis_species_and_only_one_new_actor_after_return_routes(self):
        evidence = PROJECT/'docs/evidence'
        original = json.loads((evidence/'t655-synthesis-partners-01.json').read_text())
        data = (evidence/'t1802-world/recipe-proof.json').read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '08fa1e9a612259f79d1685a531e7201bda511d18f4bf1876144766c6b6c0c969')
        rows = json.loads(data)['rows']
        known = {row['resource'] for row in original['related_monsters']}
        added = {row[0] for row in rows[25:-2]}
        self.assertEqual(added, {r[i] for r in rows[13:25] for i in (1, 3, 5)})
        # Include the reverse result, no-recipe example and quest variant in recipes.md.
        scope = known | added | {235, 254, 497}
        self.assertEqual((len(known), len(added), len(scope)), (18, 23, 40))
        self.assertEqual(builder.RECIPE_ACTORS, (245,))
        self.assertEqual(self.packs['245']['atlas'], 'gameplay/245.png')
        prior = {k: v for k, v in self.packs.items() if k != '245'}
        raw = 'window.GAMEPLAY_ASSETS=' + json.dumps(prior, separators=(',', ':')) + ';\n'
        self.assertEqual(sha256(raw.encode()).hexdigest(), '409cbbf3dcb20f9af79b86001913782c1d0f3e875f4dede6bb2366048798aca2')
        catalog = json.loads((self.out/'game-catalog.json').read_text())['monsters']
        scripts = {int(row[0]): row for row in builder.rows('monster') if row[0].isdigit()}
        self.assertEqual(scripts[245][:6], ['245', '灵灵', '112', '112', '6', '7'])
        for resource in scope:
            key = str(resource)
            self.assertEqual(catalog[key]['name'], scripts[resource][1])
            self.assertEqual(self.packs[key]['source'], f'mh{int(scripts[resource][2]):03d}')
            self.assertEqual(len(self.packs[key]['clips']), 48)
        read = Path.read_bytes
        for ext in ('ina', 'an'):
            def changed(path):
                return read(path) + (b'!' if path.name == f'mh112.{ext}' else b'')
            target = self.out.parent/f'changed-245-{ext}'
            with patch.object(Path, 'read_bytes', changed), self.assertRaises(ValueError):
                builder.build([245], target)
            self.assertFalse(target.exists())

    def test_synthesis_partners_match_recipe_selection_and_reused_original_exports(self):
        evidence = json.loads((PROJECT/'docs/evidence/t659-synthesis-partner-art.json').read_text())
        source = PROJECT/evidence['selection_source']
        self.assertEqual(builder.sha256(source), evidence['selection_source_sha256'])
        recipes = json.loads(source.read_text())['recipes']
        existing = {208,278,327,341}
        partners = {r[k] for r in recipes for k in ('main','sub')} - existing
        self.assertEqual(builder.SYNTHESIS_PARTNER_ACTORS, (21,29,77,101,195,213,249,258,272))
        self.assertEqual(set(builder.SYNTHESIS_PARTNER_ACTORS), partners)
        self.assertEqual(len(builder.DEFAULT_ACTORS), 159)
        for key, name in evidence['actors'].items():
            self.assertEqual(self.packs[key]['source'], name)
            self.assertEqual(self.report['actor_coverage'][key], evidence['actor_coverage'][key])
            self.assertEqual(self.report['synthesis_partner_selection_sources'][key], builder.SYNTHESIS_PARTNER_SOURCE)
            self.assertEqual(builder.sha256(self.out/f'gameplay/{key}.png'), evidence['output_sha256'][f'gameplay/{key}.png'])
        for name, digest in evidence['source_sha256'].items():
            self.assertEqual(self.report['source_sha256'][name], digest)
        for name, digest in evidence['sprite_source_sha256'].items():
            self.assertEqual(self.report['sprite_source_sha256'][name], digest)
        # One representative exercises the common pre-publication source guard.
        read = Path.read_bytes
        def changed(path):
            return read(path) + (b'bad' if path == builder.ROOT/'sprite/mh012.ina' else b'')
        target = Path(self.temp.name)/'changed-partner'
        with patch.object(Path, 'read_bytes', changed), self.assertRaises(ValueError):
            builder.build([21], target)
        self.assertFalse(target.exists())

    def test_actual_generated_pet_selection_and_pinned_original_source(self):
        fixture = json.loads((PROJECT/'tests/fixtures/synthesis-269-success.json').read_text())
        raw = bytes.fromhex(fixture['result_packets'][2])
        self.assertEqual(raw[0], 0x67)
        self.assertEqual(int.from_bytes(raw[3:5], 'little'), 269)
        self.assertEqual(builder.SYNTHESIS_RESULT_ACTORS, (269,))
        self.assertEqual(self.packs['269']['source'], 'mh137')
        self.assertEqual(self.report['synthesis_result_selection_sources'], {'269': builder.SYNTHESIS_RESULT_SOURCE})
        self.assertEqual(next(r for r in builder.rows('monster') if r[0]=='269')[:3], ['269','马尔伊诺','137'])
        self.assertEqual(len(self.packs['269']['clips']), 48)
        read = Path.read_bytes
        def changed(path):
            return read(path) + (b'changed' if path == builder.ROOT/'sprite/mh137.ina' else b'')
        target = Path(self.temp.name)/'changed-result'
        with patch.object(Path, 'read_bytes', changed), self.assertRaises(ValueError):
            builder.build([269], target)
        self.assertFalse(target.exists())

    def test_every_original_pixel_anchor_mirror_and_clip_reference(self):
        opaque = clear = mirrored = references = 0
        for resource, pack in self.packs.items():
            ina = parse_ina(builder.ROOT/'sprite'/f'{pack["source"]}.ina')
            frames = an_frames((builder.ROOT/'sprite'/f'{pack["source"]}.an').read_bytes())
            layers = [i for i, enabled in enumerate(ina['enabled']) if enabled]
            if resource == '287':
                self.assertEqual(layers, [0, 1])
                self.assertIn('mh264.an', self.report['actor_coverage'][resource]['excluded_layer'])
                layer = 0
            else:
                layer, = layers
            self.assertEqual(set(pack['clips']), {f'{a}:{d}' for a in range(6) for d in range(8)})
            with Image.open(self.out/pack['atlas']) as image:
                atlas = image.convert('RGBA')
            expected_pixels = {}
            for texture in pack['textures']:
                index = texture['source_frame']
                frame = frames[index]
                if index not in expected_pixels:
                    if frame is None:
                        expected = Image.new('RGBA', (1, 1))
                    else:
                        expected = Image.new('RGBA', (frame['w'], frame['h']))
                        for x, y, word in pixels(frame):
                            expected.putpixel((x, y), tuple((word >> s & 31)*255//31 for s in (10, 5, 0))+(255,))
                    expected_pixels[index] = expected
                expected = expected_pixels[index]
                dx, dy = (frame['x'], frame['y']) if frame else (0, 0)
                if texture['flip'] and frame:
                    dx = -dx-frame['w']
                    expected = expected.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    mirrored += 1
                self.assertEqual((texture['dx'], texture['dy']), (dx, dy))
                x, y, w, h = (texture[k] for k in ('sx', 'sy', 'w', 'h'))
                self.assertGreaterEqual(min(x, y), 0)
                self.assertLessEqual(x+w, atlas.width)
                self.assertLessEqual(y+h, atlas.height)
                self.assertEqual((w, h), expected.size)
                crop = atlas.crop((x, y, x+w, y+h))
                self.assertEqual(crop.tobytes(), expected.tobytes(), (resource, index, texture['flip']))
                alpha = crop.getchannel('A').tobytes()
                opaque += alpha.count(255)
                clear += alpha.count(0)
            for action in ina['actions']:
                if action['id'] > 5:
                    continue
                for direction in range(ina['directions']):
                    clip = pack['clips'][f'{action["id"]}:{direction}']
                    self.assertEqual(len(clip['steps']), len(action['steps']))
                    self.assertEqual(clip['duration'], sum(s['ms'] for s in clip['steps']))
                    for source_step, exported_step in zip(action['steps'], clip['steps']):
                        index, flip = resolve(ina, action, source_step, layer, direction)
                        texture = pack['textures'][exported_step['texture']]
                        self.assertEqual((texture['source_frame'], texture['flip']), (index, flip))
                        self.assertGreater(exported_step['ms'], 0)  # no native timing fidelity claim
                        references += 1
            self.assertEqual(self.report['actor_coverage'][resource]['missing_actions'], [])
            self.assertEqual(self.report['actor_coverage'][resource]['missing_frame_references'], [])
        self.assertGreater(opaque, 10000)
        self.assertGreater(clear, 10000)
        self.assertGreater(mirrored, 0)
        self.assertGreater(references, 10000)

    def test_hashes_bind_sources_and_outputs(self):
        for name, digest in self.report['sprite_source_sha256'].items():
            self.assertEqual(builder.sha256(builder.ROOT/name), digest)
        for name, digest in self.report['output_sha256'].items():
            self.assertEqual(builder.sha256(self.out/name), digest)

    def test_invalid_ids_publish_nothing_and_cli_override_is_exact(self):
        for ids in ([], [0], [-1], [True], ['2'], [1.5], [999999999]):
            target = Path(self.temp.name)/'invalid'
            with self.assertRaises(ValueError):
                builder.build(ids, target)
            self.assertFalse(target.exists())
        for value in ('0', '-1', '1.5', '+2', '２', 'missing'):
            result = subprocess.run([sys.executable, str(PROJECT/'tools/build_gameplay_assets.py'),
                                     '--output-dir', str(Path(self.temp.name)/'bad-cli'), '--actors', value],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, value)
        self.assertFalse((Path(self.temp.name)/'bad-cli').exists())
        target = Path(self.temp.name)/'explicit'
        result = subprocess.run([sys.executable, str(PROJECT/'tools/build_gameplay_assets.py'),
                                 '--output-dir', str(target), '--actors', '2', '2'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        explicit = read_pack(target/'gameplay-assets.js')
        self.assertEqual(explicit, {'2': self.packs['2']})
        self.assertEqual((target/'gameplay/2.png').read_bytes(), (self.out/'gameplay/2.png').read_bytes())
        self.assertEqual((target/'game-catalog.js').read_bytes(), (self.out/'game-catalog.js').read_bytes())


if __name__ == '__main__':
    unittest.main()
