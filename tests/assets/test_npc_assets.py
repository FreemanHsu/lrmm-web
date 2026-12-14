"""Original-source acceptance for registered NPC scripts, sprites and animations."""
import _paths
from _npc_catalog import ORDINARY_KEYS
import json
import os
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from build_npc_assets import build_npc_assets, parse_npc, digest, VERIFIED
from research_core_icons import an_frames, pixels

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', ROOT / 'client-data')).expanduser()
EVIDENCE = ROOT/'tests/fixtures/t265-npc-art/source-evidence.json'


class NpcAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build_dir = ROOT/'var/t265-npc-assets-build'
        build_dir.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=build_dir)
        cls.out = Path(cls.temp.name)
        cls.actors = build_npc_assets(CLIENT, cls.out)
        cls.actor = cls.actors['npc:383']
        cls.evidence = json.loads(EVIDENCE.read_text())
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
        with tempfile.TemporaryDirectory(dir=self.out) as directory:
            output = Path(directory)/"new-output"
            with patch.object(Path, "read_bytes", changed):
                with self.assertRaisesRegex(ValueError, "Changed source"):
                    build_npc_assets(CLIENT, output)
            self.assertFalse(output.exists())

    def test_catalog_namespace_and_manifest_hashes(self):
        payload = json.loads((self.out/'npc-assets.json').read_text())
        self.assertEqual(set(payload), ORDINARY_KEYS)
        for resource in (58, 60, 66, 217, 220, 250, 263, 270):
            entry = payload[f'npc:{resource}']
            self.assertEqual((entry['resource'], entry['atlas']), (resource, f'npc/{resource}.png'))
            self.assertEqual(entry['source_sha256'], VERIFIED[resource]['files'])
        files = json.loads((ROOT/'assets-manifest.json').read_text())['files']
        for name in ('npc/270.png', 'npc-assets.js', 'npc-assets.json', 'npc-assets-validation.json'):
            raw = (self.out/name).read_bytes()
            self.assertEqual(files[name], dict(bytes=len(raw), sha256=digest(raw)))
        self.assertTrue((self.out/'npc-assets.js').read_text().startswith('window.NPC_ASSETS='))
        for name, expected in VERIFIED[383]['files'].items():
            self.assertEqual(digest((CLIENT/name).read_bytes()), expected)
        self.assertEqual(self.actor['placement_offset'], [0,-7])
        self.assertFalse(self.actor['timing']['phase_verified'])

    def test_revive_resources_keep_separate_identity_and_original_references(self):
        for resource, name, count in ((16,'合成助手',8),(17,'合成助手',7),(28,'恢复宠物',1)):
            with self.subTest(resource=resource):
                meta = parse_npc((CLIENT/f'data/script/N{resource:04d}.sct').read_bytes(),resource)
                actor = self.actors[f'npc:{resource}']
                evidence = self.evidence['mappings'][f'npc:{resource}']
                self.assertEqual(meta, evidence['metadata'])
                self.assertEqual((meta['sprite'],meta['menu_type'],meta['body_count']), (3,4,count))
                self.assertEqual((actor['key'],actor['resource'],actor['name']), (f'npc:{resource}',resource,name))
                self.assertEqual(actor['source'], 'np003')
                self.assertEqual(actor['atlas'], f'npc/{resource}.png')
                self.assertEqual(actor['directions'], 1)
                self.assertEqual(set(actor['clips']), {'0:0'})
                self.assertEqual(actor['source_references'], evidence['references'])
                refs = actor['source_references']['0:0']
                self.assertEqual([r['parts'][0]['frame'] for r in refs], [0]*4+[1]*4+[2]*4+[3]*4)
                self.assertTrue(all(r['parts'] == [dict(layer=0,order=0,frame=i//4,mirror=False,an='np003')]
                                    for i,r in enumerate(refs)))
                self.assertEqual(actor['source_sha256'], VERIFIED[resource]['files'])
                self.assertNotIn('data/sprite/np028.an', actor['source_sha256'])

    def test_revive_every_pixel_and_original_varying_frame_bounds(self):
        frames = an_frames((CLIENT/'data/sprite/np003.an').read_bytes())
        self.assertEqual([(f['x'],f['y'],f['w'],f['h']) for f in frames],
                         [(-15,-94,39,102),(-15,-94,37,102),(-15,-94,36,102),(-15,-94,37,102)])
        for resource in (16,17,28):
            actor = self.actors[f'npc:{resource}']
            with Image.open(self.out/actor['atlas']) as image:
                atlas = image.convert('RGBA')
            self.assertEqual(len(actor['textures']),4)
            for index, tex in enumerate(actor['textures']):
                with self.subTest(resource=resource,frame=index):
                    frame = frames[index]
                    source_pixels = list(pixels(frame))
                    observed = self.evidence['mappings'][f'npc:{resource}']['an_frames']['np003'][index]
                    self.assertEqual(digest(json.dumps(source_pixels,separators=(',', ':')).encode()),
                                     observed['source_pixels_sha256'])
                    expected = Image.new('RGBA',(frame['w'],frame['h']))
                    for x,y,word in source_pixels:
                        expected.putpixel((x,y),tuple((word >> s & 31)*255//31 for s in (10,5,0))+(255,))
                    crop = atlas.crop((tex['sx'],tex['sy'],tex['sx']+tex['w'],tex['sy']+tex['h']))
                    self.assertEqual(crop.tobytes(),expected.tobytes())
                    self.assertEqual([tex['dx'],tex['dy']],[-15,-101])
                    self.assertEqual(tex['anchor'],[15,101])
                    self.assertEqual(tex['source_bounds'],[-15,-94,-15+frame['w'],8])
                    self.assertEqual(sum(a == 255 for a in crop.getchannel('A').tobytes()),observed['opaque_pixels'])
                    self.assertGreater(observed['opaque_pixels'],1000)
                    self.assertGreater(sum(a == 0 for a in crop.getchannel('A').tobytes()),1000)

    def test_revive_original_hold_and_counter_model_for_three_cycles(self):
        for resource in (16,17,28):
            clip = self.actors[f'npc:{resource}']['clips']['0:0']
            self.assertEqual(clip['ina_steps'],16)
            self.assertEqual(clip['duration'],3800)
            self.assertEqual(clip['loop_delay_ms'],3000)
            self.assertEqual([s['ms'] for s in clip['steps']],[50]*16+[3000])
            self.assertEqual(clip['steps'][-1],dict(texture=0,ms=3000,hold='loop_pause'))
            def texture_at(now):
                remaining = now % clip['duration']
                for step in clip['steps']:
                    if remaining < step['ms']:
                        return step['texture']
                    remaining -= step['ms']
            index = counter = deadline = 0
            for now in range(25,11401,25):
                if now > deadline:
                    counter += 1
                    if counter >= 2:
                        counter = 0
                        index += 1
                        if index == 16:
                            index = 0
                            deadline = now+3000
                self.assertEqual(texture_at(now), index//4, (resource,now))
            self.assertEqual([texture_at(t) for t in (199,200,799,800,3799,3800,3999,4000)],
                             [0,1,3,0,0,0,0,1])

    def test_all_source_fingerprints_and_existing383_png_unchanged(self):
        for name, expected in self.evidence['source_sha256'].items():
            if name == 'client-disassembly.txt':
                continue  # Research tool checks this separately; asset tests need only runtime sources.
            self.assertEqual(digest((CLIENT/name).read_bytes()),expected,name)
        self.assertEqual(digest((self.out/'npc/383.png').read_bytes()),
                         'ce754eb0d9924dd135d4071b95ff48c1de242f1fc1985916fdd3d8fdfe154ab1')
        images = [(self.out/f'npc/{resource}.png').read_bytes() for resource in (16,17,28)]
        self.assertEqual(images[0],images[1])
        self.assertEqual(images[0],images[2])

    def test_new_source_corruption_or_missing_file_publishes_nothing(self):
        from unittest.mock import patch
        read = Path.read_bytes
        for target in ('N0017.sct','np003.ina','np003.an'):
            for missing in (False,True):
                def changed(path):
                    if path.name == target:
                        if missing:
                            raise FileNotFoundError(path)
                        return read(path)+b'bad'
                    return read(path)
                with self.subTest(target=target,missing=missing):
                    output = self.out/f'not-published-{target}-{missing}'
                    with patch.object(Path,'read_bytes',changed):
                        with self.assertRaises(FileNotFoundError if missing else ValueError):
                            build_npc_assets(CLIENT,output,[383,16,17,28])
                    self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
