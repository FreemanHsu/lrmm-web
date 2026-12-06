"""Original-source acceptance, using only exact NPC383/np028 files."""
import _paths
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from build_npc_assets import build_npc_assets, parse_npc, digest, VERIFIED
from research_core_icons import an_frames, pixels

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')


class NpcAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.temp.name)
        cls.actor = build_npc_assets(CLIENT, cls.out)['npc:383']
        cls.atlas = Image.open(cls.out/'npc/383.png').convert('RGBA')
        cls.frames = an_frames((CLIENT/'data/sprite/np028.an').read_bytes())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_source_identity_all_steps_and_no_synthetic_directions(self):
        meta = parse_npc((CLIENT/'data/script/N0383.sct').read_bytes(), 383)
        self.assertEqual((meta['name'], meta['sprite'], meta['loop_delay_flag']), ('莫纳斯',28,5))
        actor = self.actor
        self.assertEqual(actor['source'], 'np028')
        self.assertEqual(actor['directions'], 1)
        self.assertEqual(set(actor['clips']), {'0:0'})
        refs = actor['source_references']['0:0']
        self.assertEqual([r['parts'][0]['frame'] for r in refs], [0]*3+[1]*3+[2]*3+[3]*3)
        self.assertTrue(all(len(r['parts']) == 1 and not r['parts'][0]['mirror'] for r in refs))

    def test_every_source_pixel_transparency_and_anchor(self):
        total_opaque = total_clear = 0
        for tex in self.actor['textures']:
            frame = self.frames[tex['parts'][0]['frame']]
            expected = Image.new('RGBA', (frame['w'], frame['h']))
            for x, y, word in pixels(frame):  # Independent reference decoder.
                expected.putpixel((x,y), tuple((word >> s & 31)*255//31 for s in (10,5,0))+(255,))
            crop = self.atlas.crop((tex['sx'],tex['sy'],tex['sx']+tex['w'],tex['sy']+tex['h']))
            self.assertEqual(crop.tobytes(), expected.tobytes())
            self.assertEqual([tex['dx'],tex['dy']], [frame['x'],frame['y']-7])
            self.assertEqual(tex['anchor'], [-frame['x'],7-frame['y']])
            total_opaque += sum(a == 255 for a in crop.getchannel('A').tobytes())
            total_clear += sum(a == 0 for a in crop.getchannel('A').tobytes())
        self.assertGreater(total_opaque, 1000)
        self.assertGreater(total_clear, 1000)

    def test_native_tick_model_loop_pause_boundaries(self):
        clip = self.actor['clips']['0:0']
        self.assertEqual(clip['duration'], 3600)
        self.assertEqual([s['ms'] for s in clip['steps']], [50]*12+[3000])
        def exported_texture(t):
            t %= clip['duration']
            for step in clip['steps']:
                if t < step['ms']:
                    return step['texture']
                t -= step['ms']
        # Independent original counter/deadline model (41e520), two full cycles.
        index = counter = deadline = 0
        refs = self.actor['source_references']['0:0']
        for now in range(25, 7801, 25):
            if now > deadline:
                counter += 1
                if counter >= 2:
                    counter = 0
                    index += 1
                    if index == 12:
                        index = 0
                        deadline = now+3000
            self.assertEqual(exported_texture(now), refs[index]['parts'][0]['frame'], now)
        self.assertEqual([exported_texture(t) for t in (149,150,599,600,3599,3600,3749,3750)],
                         [0,1,3,0,0,0,0,1])

    def test_source_mismatch_publishes_nothing(self):
        from unittest.mock import patch
        read = Path.read_bytes
        def changed(path):
            blob = read(path)
            return blob+b"bad" if path.name == "np028.ina" else blob
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/"new-output"
            with patch.object(Path, "read_bytes", changed):
                with self.assertRaisesRegex(ValueError, "Changed source"):
                    build_npc_assets(CLIENT, output)
            self.assertFalse(output.exists())

    def test_catalog_namespace_and_manifest_hashes(self):
        payload = json.loads((self.out/'npc-assets.json').read_text())
        self.assertEqual(set(payload), {'npc:383'})
        self.assertTrue((self.out/'npc-assets.js').read_text().startswith('window.NPC_ASSETS='))
        for name, expected in VERIFIED[383]['files'].items():
            self.assertEqual(digest((CLIENT/name).read_bytes()), expected)
        self.assertEqual(self.actor['placement_offset'], [0,-7])
        self.assertFalse(self.actor['timing']['phase_verified'])


if __name__ == '__main__':
    unittest.main()
