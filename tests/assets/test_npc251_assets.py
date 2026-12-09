"""T599 np030 original mapping, timeline, pixels and fail-closed publication."""
import _paths
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import build_npc_assets as npc
from decode import ROOT, OUT
from ina import parse_ina_bytes
from research_core_icons import an_frames, pixels

REPO = Path(__file__).resolve().parents[2]


class Npc251AssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(os.environ.get('LRMM_MAP017_EXPORT_ROOT', str(OUT)))
        cls.actors = json.loads((cls.out/'npc-assets.json').read_text())
        cls.actor = cls.actors['npc:251']
        cls.evidence = json.loads((REPO/'docs/evidence/t599-map017-source.json').read_text())

    def test_source_mapping_and_every_original_step(self):
        for path, sha in npc.VERIFIED[251]['files'].items():
            self.assertEqual(npc.digest((ROOT.parent/path).read_bytes()), sha)
        meta = npc.parse_npc((ROOT/'script/N0251.sct').read_bytes(),251)
        self.assertEqual(meta, self.evidence['npc']['metadata'])
        self.assertEqual(meta['raw_fields'],['251','神树','30','5','1','51','0'])
        actor = self.actor
        self.assertEqual((actor['source'],actor['directions'],len(actor['textures'])),('np030',1,6))
        self.assertEqual(set(actor['clips']),{'0:0'})
        refs = actor['source_references']['0:0']
        self.assertEqual(actor['source_references'],self.evidence['npc']['references'])
        self.assertEqual([r['parts'] for r in refs],[[dict(layer=0,order=0,frame=i//3,mirror=False,an='np030')] for i in range(18)])
        clip = actor['clips']['0:0']
        self.assertEqual((clip['ina_steps'],clip['duration']),(18,3900))
        self.assertEqual([s['ms'] for s in clip['steps']],[50]*18+[3000])
        self.assertEqual([s['texture'] for s in clip['steps']], [i//3 for i in range(18)]+[0])
        self.assertEqual(clip['steps'][-1],dict(texture=0,ms=3000,hold='loop_pause'))

    def test_all_original_pixels_transparency_and_single_anchor_offset(self):
        frames = an_frames((ROOT/'sprite/np030.an').read_bytes())
        self.assertEqual(len(frames),6)
        with Image.open(self.out/self.actor['atlas']) as atlas:
            for tex in self.actor['textures']:
                frame = frames[tex['parts'][0]['frame']]
                expected = Image.new('RGBA',(frame['w'],frame['h']))
                for x,y,word in pixels(frame):
                    expected.putpixel((x,y),tuple((word>>s&31)*255//31 for s in (10,5,0))+(255,))
                self.assertEqual((tex['dx'],tex['dy'],tex['w'],tex['h']), (frame['x'],frame['y']-7,frame['w'],frame['h']))
                self.assertEqual(tex['anchor'],[-frame['x'],7-frame['y']])
                x,y = tex['sx'],tex['sy']
                self.assertEqual(atlas.crop((x,y,x+tex['w'],y+tex['h'])).tobytes(),expected.tobytes())

    def test_all_eight_old_npcs_and_images_unchanged(self):
        self.assertEqual(set(self.actors),set(self.evidence['old_npcs'])|{'npc:201','npc:207','npc:18','npc:19','npc:39','npc:223','npc:251'} | {'npc:9','npc:10','npc:32','npc:33','npc:57','npc:70','npc:80','npc:91','npc:377','npc:742','npc:978','npc:981','npc:1152','npc:1577','npc:89','npc:271'} | {'npc:77','npc:269','npc:686','npc:256','npc:260','npc:38','npc:963'})
        for key, expected in self.evidence['old_npcs'].items():
            actor = self.actors[key]
            raw = json.dumps(actor,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
            self.assertEqual(npc.digest(raw),expected['actor_sha256'],key)
            self.assertEqual(npc.digest((self.out/actor['atlas']).read_bytes()),expected['png_sha256'],key)

    def test_bad_missing_sources_and_invalid_reference_publish_nothing(self):
        read = Path.read_bytes
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/'output'
            for source in npc.VERIFIED[251]['files']:
                for missing in (False,True):
                    def changed(path):
                        if path == ROOT.parent/source:
                            if missing: raise FileNotFoundError(path)
                            return read(path)+b'bad'
                        return read(path)
                    with self.subTest(source=source,missing=missing), patch.object(Path,'read_bytes',changed):
                        with self.assertRaises((ValueError,FileNotFoundError)):
                            npc.build_npc_assets(ROOT.parent,target,[251])
                    self.assertFalse(target.exists())
            def bad(data):
                ina=parse_ina_bytes(data)
                ina['actions'][0]['steps'][0]['layers'][0]['frame']=9999
                return ina
            with patch.object(npc,'parse_ina_bytes',bad), self.assertRaisesRegex(ValueError,'beyond AN'):
                npc.build_npc_assets(ROOT.parent,target,[251])
            self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
