"""T1014 finite NPC38/963 source, pixel and ordinary waiting-animation checks."""
import _paths
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import build_npc_assets as npc
from ina import parse_ina_bytes
from protocol import TABLE, crypt
from research_core_icons import an_frames, pixels

ROOT = Path(__file__).resolve().parents[2]
SEQUENCES = {r: [i for i in range(6) for _ in range(3)] for r in (38,963)}
NAMES = {38: ('守城队长', 5), 963: ('新手引导', 5)}


class Map003NpcAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        configured = os.environ.get('LRMM_CLIENT_ROOT')
        if not configured:
            from settings import local_config
            configured = local_config()['client_root']
        cls.client = Path(configured).expanduser().resolve()
        cls.temp = tempfile.TemporaryDirectory(prefix='t1014-', dir=os.environ.get('LRMM_ASSET_TEST_TMP'))
        cls.out = Path(cls.temp.name)
        cls.actors = npc.build_npc_assets(cls.client, cls.out, [38,963])

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_exact_source_identity_and_all_waiting_references(self):
        for resource, (name, sprite) in NAMES.items():
            raw = (self.client/f'data/script/N{resource:04d}.sct').read_bytes()
            rows = crypt(raw,123,TABLE[500]).decode('gb18030').splitlines()
            kind, count, body_rows = {38:(8,1,2),963:(1,6,6)}[resource]
            self.assertEqual(rows[0], f'{resource}\t{name}\t{sprite}\t5\t0\t{kind}\t{count}')
            self.assertEqual(len(rows[1:]),body_rows)
            self.assertTrue(all(row.split('\t')[0] and row.split('\t')[1:]==['']*6 for row in rows[1:]))
            meta = npc.parse_npc(raw,resource)
            self.assertEqual((meta['sprite'],meta['menu_type'],meta['body_count']), (sprite,kind,count))
            actor = self.actors[f'npc:{resource}']
            self.assertEqual((actor['name'],actor['source'],actor['directions']), (name,f'np{sprite:03d}',1))
            self.assertEqual(actor['source_sha256'], npc.VERIFIED[resource]['files'])
            for path, sha in actor['source_sha256'].items():
                self.assertEqual(npc.digest((self.client/path).read_bytes()),sha)
            ina = parse_ina_bytes((self.client/f'data/sprite/np{sprite:03d}.ina').read_bytes())
            self.assertEqual(ina['enabled'], [1]+[0]*7)
            self.assertEqual([a['id'] for a in ina['actions']], [0])
            self.assertEqual(ina['actions'][0]['direction_offsets'], [0])
            refs = actor['source_references']['0:0']
            self.assertEqual([r['parts'] for r in refs], [[dict(layer=0,order=0,frame=i,mirror=False,an=actor['source'])] for i in SEQUENCES[resource]])
            for step in ina['actions'][0]['steps']:
                layer=step['layers'][0]
                self.assertEqual((step['events'],layer['flags'],layer['rotation'],layer['raw_aux']), ([-1]*5,32,0,[0,0,0]))
            clip=actor['clips']['0:0']
            self.assertEqual(set(actor['clips']), {'0:0'})
            self.assertEqual([s['ms'] for s in clip['steps']], [50]*len(SEQUENCES[resource])+[3000])
            self.assertEqual(clip['duration'], 3900)
            self.assertEqual(clip['steps'][-1], dict(texture=0,ms=3000,hold='loop_pause'))
            self.assertFalse(actor['timing']['phase_verified'])

    def test_all_six_shared_original_frames_pixels_transparency_and_anchors(self):
        for resource in NAMES:
            actor=self.actors[f'npc:{resource}']
            frames=an_frames((self.client/f"data/sprite/{actor['source']}.an").read_bytes())
            self.assertEqual(len(actor['textures']), 6)
            self.assertEqual(len(frames),len(actor['textures']))
            with Image.open(self.out/actor['atlas']) as atlas:
                for tex in actor['textures']:
                    frame=frames[tex['parts'][0]['frame']]
                    expected=Image.new('RGBA',(frame['w'],frame['h']))
                    for x,y,word in pixels(frame):
                        expected.putpixel((x,y),tuple((word>>s&31)*255//31 for s in (10,5,0))+(255,))
                    actual=atlas.crop((tex['sx'],tex['sy'],tex['sx']+tex['w'],tex['sy']+tex['h']))
                    self.assertEqual(actual.tobytes(),expected.tobytes())
                    self.assertIn(0,actual.getchannel('A').tobytes())
                    self.assertEqual([tex['dx'],tex['dy']], [frame['x'],frame['y']-7])
                    self.assertEqual(tex['anchor'],[-frame['x'],7-frame['y']])
                    self.assertEqual(tex['source_bounds'],[frame['x'],frame['y'],frame['x']+frame['w'],frame['y']+frame['h']])
            self.assertEqual(actor['placement_offset'],[0,-7])

    def test_changed_source_rejected_before_any_partial_catalog(self):
        read=Path.read_bytes
        for resource in NAMES:
            for source in npc.VERIFIED[resource]['files']:
                output=self.out/'rejected'
                def changed(path):
                    raw=read(path)
                    return raw+b'!' if path==self.client/source else raw
                with patch.object(Path,'read_bytes',changed):
                    with self.assertRaisesRegex(ValueError,'Changed source'):
                        npc.build_npc_assets(self.client,output,[38,963])
                self.assertFalse(output.exists())


if __name__=='__main__':
    unittest.main()
