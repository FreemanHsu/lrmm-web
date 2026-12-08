"""T425: real SCT/INA references and independent AN pixel acceptance."""
import _paths
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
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
        cls.temp = tempfile.TemporaryDirectory(prefix='t425-assets-')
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
        self.assertEqual(set(self.packs), {str(r) for r in observed | set(builder.LEGACY_ACTORS) | set(builder.QUEST_ROUTE_ACTORS) | set(builder.QUEST2_ROUTE_ACTORS) | set(builder.MAP023_ACTORS)})
        self.assertNotIn('383', self.packs)
        for rid, sprite in zip(builder.BEGINNER_ACTORS, range(1, 9)):
            self.assertEqual(self.packs[str(rid)]['source'], f'mh{sprite:03d}')

    def test_every_original_pixel_anchor_mirror_and_clip_reference(self):
        opaque = clear = mirrored = references = 0
        for resource, pack in self.packs.items():
            ina = parse_ina(builder.ROOT/'sprite'/f'{pack["source"]}.ina')
            frames = an_frames((builder.ROOT/'sprite'/f'{pack["source"]}.an').read_bytes())
            layer, = [i for i, enabled in enumerate(ina['enabled']) if enabled]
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
