"""T555 source-backed warehouse/shop art; all output stays in this checkout."""
import _paths
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from build_npc_assets import build_npc_assets, digest, parse_npc, source_references, VERIFIED
from ina import parse_ina_bytes
from research_core_icons import an_frames, pixels
from research_inventory import virtual_read

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
EVIDENCE = ROOT/'docs/evidence/t555-service-npc-source.json'


class ServiceNpcAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = ROOT/'var/t555-assets/tests'
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=parent)
        cls.out = Path(cls.temp.name)
        cls.actors = build_npc_assets(CLIENT, cls.out)
        cls.evidence = json.loads(EVIDENCE.read_text())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_exact_sources_sct_layout_and_loader_evidence(self):
        for name, expected in self.evidence['source_sha256'].items():
            self.assertEqual(digest((CLIENT/name).read_bytes()), expected, name)
        exe = (CLIENT/'MixMaster.exe').read_bytes()
        for code in self.evidence['sct_code_evidence'].values():
            start, end = int(code['start'],16), int(code['end_exclusive'],16)
            blob = virtual_read(exe,start,end-start)
            self.assertEqual(blob.hex(),code['hex'])
            self.assertEqual(digest(blob),code['sha256'])
        for n, expected in ((84,(4,3,4)),(90,(44,2,2))):
            meta = parse_npc((CLIENT/f'data/script/N{n:04d}.sct').read_bytes(),n)
            self.assertEqual((meta['sprite'],meta['menu_type'],meta['body_count']),expected)
            self.assertEqual(meta,self.evidence['mappings'][f'npc:{n}']['metadata'])

    def test_all_references_original_single_direction_and_no_mirror(self):
        for n, sprite, sequence in ((84,4,[i//4 for i in range(16)]),
                                    (90,44,[0]*2+[i for i in range(1,8) for _ in range(3)])):
            actor = self.actors[f'npc:{n}']
            observed = self.evidence['mappings'][f'npc:{n}']
            ina = parse_ina_bytes((CLIENT/f'data/sprite/np{sprite:03d}.ina').read_bytes())
            self.assertEqual({k:ina[k] for k in observed['ina']},observed['ina'])
            self.assertEqual((actor['directions'],set(actor['clips'])),(1,{'0:0'}))
            self.assertEqual(actor['source_references'],source_references(ina))
            self.assertEqual(actor['source_references'],observed['references'])
            refs = actor['source_references']['0:0']
            self.assertEqual([r['parts'] for r in refs],[[dict(layer=0,order=0,frame=i,
                mirror=False,an=f'np{sprite:03d}')] for i in sequence])
            self.assertEqual(actor['source_sha256'],VERIFIED[n]['files'])
            self.assertEqual(actor['atlas'],f'npc/{n}.png')
            self.assertFalse(actor['timing']['phase_verified'])

    def test_all_original_pixels_anchors_transparency_and_varying_bounds(self):
        for n,sprite in ((84,4),(90,44)):
            actor = self.actors[f'npc:{n}']
            frames = an_frames((CLIENT/f'data/sprite/np{sprite:03d}.an').read_bytes())
            self.assertEqual(len(actor['textures']),len(frames))
            with Image.open(self.out/actor['atlas']) as image:
                atlas = image.convert('RGBA')
            for tex in actor['textures']:
                index = tex['parts'][0]['frame']
                frame = frames[index]
                recorded = self.evidence['mappings'][f'npc:{n}']['an_frames'][index]
                source = list(pixels(frame))  # Independent scanline reference decoder.
                self.assertEqual(digest(json.dumps(source,separators=(',',':')).encode()),
                                 recorded['source_pixels_sha256'])
                expected = Image.new('RGBA',(frame['w'],frame['h']))
                for x,y,word in source:
                    expected.putpixel((x,y),tuple((word>>s&31)*255//31 for s in (10,5,0))+(255,))
                crop = atlas.crop((tex['sx'],tex['sy'],tex['sx']+tex['w'],tex['sy']+tex['h']))
                self.assertEqual(crop.tobytes(),expected.tobytes(),(n,index))
                self.assertEqual(digest(crop.tobytes()),recorded['rgba_sha256'])
                self.assertEqual([tex['dx'],tex['dy']], [frame['x'],frame['y']-7])
                self.assertEqual(tex['anchor'],[-frame['x'],7-frame['y']])
                self.assertEqual(tex['source_bounds'],[frame['x'],frame['y'],
                                  frame['x']+frame['w'],frame['y']+frame['h']])
                self.assertEqual(sum(a==255 for a in crop.getchannel('A').tobytes()),recorded['opaque_pixels'])
                self.assertGreater(recorded['clear_pixels'],0)

    def test_original_counter_and_deadline_for_two_cycles(self):
        for n,steps,duration in ((84,16,3800),(90,23,4150)):
            actor = self.actors[f'npc:{n}']; clip = actor['clips']['0:0']
            self.assertEqual((clip['ina_steps'],clip['duration'],clip['loop_delay_ms']),
                             (steps,duration,3000))
            self.assertEqual([s['ms'] for s in clip['steps']],[50]*steps+[3000])
            self.assertEqual(clip['steps'][-1],dict(texture=0,ms=3000,hold='loop_pause'))
            def frame_at(now):
                t = now % duration
                for s in clip['steps']:
                    if t < s['ms']:
                        return actor['textures'][s['texture']]['parts'][0]['frame']
                    t -= s['ms']
            index = counter = deadline = 0
            for now in range(25,duration*2+51,25):
                if now > deadline:
                    counter += 1
                    if counter == 2:
                        counter = 0; index += 1
                        if index == steps:
                            index = 0; deadline = now+3000
                self.assertEqual(frame_at(now),actor['source_references']['0:0'][index]['parts'][0]['frame'],(n,now))

    def test_default_catalog_and_all_five_baseline_actors_unchanged(self):
        self.assertEqual(set(self.actors),{'npc:16','npc:17','npc:201','npc:207','npc:18','npc:19','npc:28','npc:39','npc:84','npc:90','npc:210','npc:223','npc:251','npc:267','npc:383'} | {'npc:9','npc:10','npc:32','npc:33','npc:57','npc:70','npc:80','npc:91','npc:377','npc:742','npc:978','npc:981','npc:1152','npc:1577','npc:89','npc:271'} | {'npc:77','npc:269','npc:686','npc:256','npc:260','npc:38','npc:963'})
        self.assertEqual(json.loads((self.out/'npc-assets.json').read_text()),self.actors)
        self.assertEqual((self.out/'npc-assets.js').read_text(),
            'window.NPC_ASSETS='+json.dumps(self.actors,ensure_ascii=False,separators=(',',':'))+';\n')
        for key,expected in self.evidence['old_actors'].items():
            actor = self.actors[key]
            self.assertEqual(digest(json.dumps(actor,ensure_ascii=False,sort_keys=True,
                separators=(',',':')).encode()),expected['actor_sha256'],key)
            self.assertEqual(digest((self.out/actor['atlas']).read_bytes()),expected['png_sha256'],key)

    def test_new_corrupt_missing_source_or_out_of_range_frame_publishes_nothing(self):
        read = Path.read_bytes
        for n in (84,90):
            for source in VERIFIED[n]['files']:
                for missing in (False,True):
                    def changed(path):
                        if path == CLIENT/source:
                            if missing:
                                raise FileNotFoundError(path)
                            return read(path)+b'bad'
                        return read(path)
                    with self.subTest(source=source,missing=missing):
                        output = self.out/'never-published'
                        with patch.object(Path,'read_bytes',changed):
                            with self.assertRaises(FileNotFoundError if missing else ValueError):
                                build_npc_assets(CLIENT,output,[84,90])
                        self.assertFalse(output.exists())
        def bad_ina(data):
            ina = parse_ina_bytes(data)
            ina['actions'][0]['steps'][0]['layers'][0]['frame'] = 9999
            return ina
        with patch('build_npc_assets.parse_ina_bytes',bad_ina):
            with self.assertRaisesRegex(ValueError,'beyond AN'):
                build_npc_assets(CLIENT,self.out/'bad-frame',[90])
        self.assertFalse((self.out/'bad-frame').exists())


if __name__ == '__main__':
    unittest.main()
