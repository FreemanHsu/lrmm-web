"""T1065: exact NPC29 ordinary art, original pixels/timing, no service grant."""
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
SEQUENCE = [0]*4 + [1]*4 + [2]*4 + [3]*4
BOUNDS = [(-13, -84, 34, 93)]*3 + [(-13, -84, 35, 93)]
OPAQUE = [2267, 2279, 2267, 2255]
SOURCES = {
    'data/script/N0029.sct': (406, 'ffb53debce90dd7b0d854c13939fb9210d59e19236f20ae2757517a827b25c33'),
    'data/sprite/np010.ina': (1680, 'e60da265329cb39ac663bedf084841c6d21b630ff17c124b4ec1710312d3f962'),
    'data/sprite/np010.an': (23590, 'b5fe9573734862740870dbb4208dc843281e05538fd071c592377bef713ace2e'),
}


class Npc29AssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = Path(os.environ.get('LRMM_CLIENT_ROOT',
            '/Users/jun/Documents/lrmm/client-test/猎人mm客户端')).resolve()
        cls.out = ROOT/'var/t1065-assets/test29'
        cls.actors = npc.build_npc_assets(cls.client, cls.out, [29])
        cls.actor = cls.actors['npc:29']

    def test_exact_identity_fingerprints_and_original_references(self):
        raw = (self.client/'data/script/N0029.sct').read_bytes()
        lines = crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines()
        self.assertEqual(lines[0], '29\t防具商人\t10\t5\t0\t2\t6')
        self.assertEqual(len(lines), 8)
        self.assertTrue(all(len(line.split('\t')) == 7 for line in lines))
        self.assertEqual(lines[-1], '买@卖'+'\t'*6)
        meta = npc.parse_npc(raw, 29)
        self.assertEqual((meta['sprite'], meta['menu_type'], meta['body_count'],
                          meta['loop_delay_flag'], meta['raw_field4']), (10, 2, 6, 5, 0))
        self.assertEqual((self.actor['key'], self.actor['resource'], self.actor['name'],
                          self.actor['source'], self.actor['atlas'], self.actor['directions']),
                         ('npc:29', 29, '防具商人', 'np010', 'npc/29.png', 1))
        self.assertEqual(self.actor['source_sha256'], {k: v[1] for k, v in SOURCES.items()})
        self.assertEqual(npc.VERIFIED[29]['files'], self.actor['source_sha256'])
        for source, (size, sha) in SOURCES.items():
            blob = (self.client/source).read_bytes()
            self.assertEqual((len(blob), npc.digest(blob)), (size, sha))
        ina = parse_ina_bytes((self.client/'data/sprite/np010.ina').read_bytes())
        self.assertEqual(ina['enabled'], [1]+[0]*7)
        self.assertEqual(ina['strides'], [4]+[0]*7)
        self.assertEqual(ina['banks'], [0]*8)
        self.assertEqual([a['id'] for a in ina['actions']], [0])
        self.assertEqual(ina['actions'][0]['direction_offsets'], [0])
        refs = self.actor['source_references']['0:0']
        self.assertEqual([r['ina_step_offset'] for r in refs], list(range(496, 1680, 74)))
        self.assertEqual([r['parts'] for r in refs], [[dict(layer=0, order=0, frame=i,
                          mirror=False, an='np010')] for i in SEQUENCE])
        for step in ina['actions'][0]['steps']:
            layer = step['layers'][0]
            self.assertEqual((step['events'], layer['flags'], layer['rotation'], layer['raw_aux']),
                             ([-1]*5, 32, 0, [0, 0, 0]))

    def test_every_original_pixel_transparency_and_varying_anchor(self):
        frames = an_frames((self.client/'data/sprite/np010.an').read_bytes())
        self.assertEqual([(f['x'], f['y'], f['w'], f['h']) for f in frames], BOUNDS)
        self.assertEqual(len(self.actor['textures']), 4)
        with Image.open(self.out/self.actor['atlas']) as atlas:
            self.assertEqual((atlas.mode, atlas.size), ('RGBA', (143, 93)))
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
        self.assertEqual((clip['ina_steps'], clip['duration'], clip['loop_delay_ms']), (16, 3800, 3000))
        self.assertEqual([s['texture'] for s in clip['steps']], SEQUENCE+[0])
        self.assertEqual([s['ms'] for s in clip['steps']], [50]*16+[3000])
        self.assertEqual(clip['steps'][-1], dict(texture=0, ms=3000, hold='loop_pause'))
        self.assertFalse(self.actor['timing']['phase_verified'])
        def texture_at(now):
            remaining = now % clip['duration']
            for step in clip['steps']:
                if remaining < step['ms']:
                    return step['texture']
                remaining -= step['ms']
        index = counter = deadline = 0
        for now in range(25, 11401, 25):
            if now > deadline:
                counter += 1
                if counter >= 2:
                    counter = 0
                    index += 1
                    if index == 16:
                        index = 0
                        deadline = now+3000
            self.assertEqual(texture_at(now), SEQUENCE[index], now)
        self.assertEqual([texture_at(t) for t in (49, 50, 199, 200, 799, 800, 3799, 3800, 3999, 4000)],
                         [0, 0, 0, 1, 3, 0, 0, 0, 0, 1])

    def test_missing_or_changed_source_publishes_nothing(self):
        read = Path.read_bytes
        for source in SOURCES:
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
                        npc.build_npc_assets(self.client, output, [300, 29])
                self.assertFalse(output.exists())

    def test_bad_reference_publishes_nothing(self):
        parse = npc.parse_ina_bytes
        def beyond(blob):
            ina = parse(blob)
            ina['actions'][0]['steps'][0]['layers'][0]['frame'] = 4
            return ina
        output = self.out/'rejected-frame'
        with patch.object(npc, 'parse_ina_bytes', beyond), self.assertRaisesRegex(ValueError, 'beyond AN'):
            npc.build_npc_assets(self.client, output, [29])
        self.assertFalse(output.exists())

    def test_exact_text_layout_rejects_malformed_or_unreviewed_scts(self):
        original = crypt((self.client/'data/script/N0029.sct').read_bytes(), 123, TABLE[500]).decode('gb18030')
        lines = original.splitlines()
        mutations = ['\r\n'.join(lines[:-1])+'\r\n', original+lines[-1]+'\r\n',
                     original.replace('买@卖', '买@卖\tBAD'),
                     original.replace('\t2\t6\r\n', '\t2\t7\r\n'),
                     original.replace(lines[1], '\t'*6),
                     original.replace('29\t', '30\t', 1)]
        for text in mutations:
            resource = 30 if text.startswith('30\t') else 29
            with self.subTest(text=text), self.assertRaises(ValueError):
                npc.parse_npc(crypt(text.encode('gb18030'), 123, TABLE[500]), resource)

    def test_catalog_and_manifest_keep_only_requested_resource(self):
        self.assertEqual(set(self.actors), {'npc:29'})
        self.assertEqual(json.loads((self.out/'npc-assets.json').read_text()), self.actors)
        payload = (self.out/'npc-assets.json').read_text().rstrip('\n')
        self.assertEqual((self.out/'npc-assets.js').read_text(), 'window.NPC_ASSETS='+payload+';\n')
        validation = json.loads((self.out/'npc-assets-validation.json').read_text())
        self.assertEqual(validation['resources'], [29])
        self.assertEqual(validation['source_sha256'], {'MixMaster.exe': npc.EXE_SHA256,
                                                        **npc.VERIFIED[29]['files']})
        self.assertIn('no browser/game/Windows acceptance', validation['scope'])
        self.assertIn('no service authorization implied', ' '.join(self.actor['limitations']))


if __name__ == '__main__':
    unittest.main()
