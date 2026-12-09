"""T1055: exact NPC300 source, ordinary animation, pixels and fail-closed export."""
import _paths
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from PIL import Image
import build_npc_assets as npc
from ina import parse_ina_bytes
from protocol import TABLE, crypt
from research_core_icons import an_frames, pixels

ROOT = Path(__file__).resolve().parents[2]
SEQUENCE = [0, 1] + [2]*5 + [3]*4 + [4]*4 + [5]*3
BOUNDS = [(-42, -67, 88, 85), (-42, -67, 88, 85), (-44, -62, 90, 80),
          (-45, -59, 91, 77), (-44, -62, 90, 80), (-42, -67, 88, 85)]
OPAQUE = [3572, 3571, 3537, 3511, 3528, 3572]


class Npc300AssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = Path(os.environ.get('LRMM_CLIENT_ROOT',
            '/Users/jun/Documents/lrmm/client-test/猎人mm客户端')).resolve()
        cls.out = ROOT/'var/t1055-assets/test300'
        cls.actors = npc.build_npc_assets(cls.client, cls.out, [300])
        cls.actor = cls.actors['npc:300']

    def test_exact_identity_fingerprints_and_original_references(self):
        raw = (self.client/'data/script/N0300.sct').read_bytes()
        self.assertEqual(len(raw), 24)
        self.assertEqual(crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines(),
                         ['300\t卡勒尼\t73\t5\t0\t51\t0'])
        meta = npc.parse_npc(raw, 300)
        self.assertEqual((meta['sprite'], meta['menu_type'], meta['body_count']), (73, 51, 0))
        self.assertEqual((self.actor['key'], self.actor['resource'], self.actor['name'],
                          self.actor['source'], self.actor['atlas'], self.actor['directions']),
                         ('npc:300', 300, '卡勒尼', 'np073', 'npc/300.png', 1))
        self.assertEqual(self.actor['source_sha256'], npc.VERIFIED[300]['files'])
        for source, expected in npc.VERIFIED[300]['files'].items():
            self.assertEqual(npc.digest((self.client/source).read_bytes()), expected)
        ina = parse_ina_bytes((self.client/'data/sprite/np073.ina').read_bytes())
        self.assertEqual(ina['enabled'], [1]+[0]*7)
        self.assertEqual([a['id'] for a in ina['actions']], [0])
        self.assertEqual(ina['actions'][0]['direction_offsets'], [0])
        refs = self.actor['source_references']['0:0']
        self.assertEqual([r['ina_step_offset'] for r in refs], list(range(496, 1828, 74)))
        self.assertEqual([r['parts'] for r in refs], [[dict(layer=0, order=0, frame=i,
                          mirror=False, an='np073')] for i in SEQUENCE])
        for step in ina['actions'][0]['steps']:
            layer = step['layers'][0]
            self.assertEqual((step['events'], layer['flags'], layer['rotation'], layer['raw_aux']),
                             ([-1]*5, 32, 0, [0, 0, 0]))

    def test_every_original_pixel_transparency_and_varying_anchor(self):
        frames = an_frames((self.client/'data/sprite/np073.an').read_bytes())
        self.assertEqual([(f['x'], f['y'], f['w'], f['h']) for f in frames], BOUNDS)
        self.assertEqual(len(self.actor['textures']), 6)
        with Image.open(self.out/self.actor['atlas']) as atlas:
            self.assertEqual(atlas.size, (545, 85))
            for index, tex in enumerate(self.actor['textures']):
                frame = frames[index]
                self.assertEqual(tex['parts'][0]['frame'], index)
                expected = Image.new('RGBA', (frame['w'], frame['h']))
                for x, y, word in pixels(frame):
                    expected.putpixel((x, y), tuple((word >> s & 31)*255//31 for s in (10, 5, 0))+(255,))
                actual = atlas.crop((tex['sx'], tex['sy'], tex['sx']+tex['w'], tex['sy']+tex['h']))
                self.assertEqual(actual.tobytes(), expected.tobytes())
                alpha = actual.getchannel('A').tobytes()
                self.assertEqual(alpha.count(255), OPAQUE[index])
                self.assertEqual(alpha.count(0), frame['w']*frame['h']-OPAQUE[index])
                self.assertEqual([tex['dx'], tex['dy']], [frame['x'], frame['y']-7])
                self.assertEqual(tex['anchor'], [-frame['x'], 7-frame['y']])
                self.assertEqual(tex['source_bounds'], [frame['x'], frame['y'],
                    frame['x']+frame['w'], frame['y']+frame['h']])
        self.assertEqual(self.actor['placement_offset'], [0, -7])

    def test_complete_animation_and_native_counter_loop_pause(self):
        self.assertEqual(set(self.actor['clips']), {'0:0'})
        clip = self.actor['clips']['0:0']
        self.assertEqual((clip['ina_steps'], clip['duration'], clip['loop_delay_ms']), (18, 3900, 3000))
        self.assertEqual([s['texture'] for s in clip['steps']], SEQUENCE+[0])
        self.assertEqual([s['ms'] for s in clip['steps']], [50]*18+[3000])
        self.assertEqual(clip['steps'][-1], dict(texture=0, ms=3000, hold='loop_pause'))
        self.assertFalse(self.actor['timing']['phase_verified'])
        def texture_at(now):
            remaining = now % clip['duration']
            for step in clip['steps']:
                if remaining < step['ms']:
                    return step['texture']
                remaining -= step['ms']
        index = counter = deadline = 0
        for now in range(25, 11701, 25):
            if now > deadline:
                counter += 1
                if counter >= 2:
                    counter = 0
                    index += 1
                    if index == 18:
                        index = 0
                        deadline = now+3000
            self.assertEqual(texture_at(now), SEQUENCE[index], now)
        self.assertEqual([texture_at(t) for t in (49, 50, 99, 100, 899, 900, 3899, 3900, 3950)],
                         [0, 1, 1, 2, 5, 0, 0, 0, 1])

    def test_missing_or_changed_source_publishes_nothing(self):
        read = Path.read_bytes
        for source in npc.VERIFIED[300]['files']:
            for missing in (False, True):
                output = self.out/f'rejected-{Path(source).name}-{missing}'
                def changed(path):
                    if path == self.client/source:
                        if missing:
                            raise FileNotFoundError(path)
                        return read(path)+b'!'
                    return read(path)
                with self.subTest(source=source, missing=missing), patch.object(Path, 'read_bytes', changed):
                    with self.assertRaises(FileNotFoundError if missing else ValueError):
                        npc.build_npc_assets(self.client, output, [38, 300])
                self.assertFalse(output.exists())

    def test_bad_reference_publishes_nothing(self):
        parse = npc.parse_ina_bytes
        def beyond(blob):
            ina = parse(blob)
            ina['actions'][0]['steps'][0]['layers'][0]['frame'] = 6
            return ina
        output = self.out/'rejected-frame'
        with patch.object(npc, 'parse_ina_bytes', beyond), self.assertRaisesRegex(ValueError, 'beyond AN'):
            npc.build_npc_assets(self.client, output, [300])
        self.assertFalse(output.exists())

    def test_catalog_and_manifest_keep_only_requested_resource(self):
        self.assertEqual(json.loads((self.out/'npc-assets.json').read_text()), self.actors)
        payload = (self.out/'npc-assets.json').read_text().rstrip('\n')
        self.assertEqual((self.out/'npc-assets.js').read_text(), 'window.NPC_ASSETS='+payload+';\n')
        validation = json.loads((self.out/'npc-assets-validation.json').read_text())
        self.assertEqual(validation['resources'], [300])
        self.assertEqual(validation['source_sha256'], {'MixMaster.exe': npc.EXE_SHA256,
                                                        **npc.VERIFIED[300]['files']})
        self.assertIn('no browser/game/Windows acceptance', validation['scope'])


if __name__ == '__main__':
    unittest.main()
