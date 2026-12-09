"""T674 original NPC18/19 art; no service or live acceptance implied."""
import _paths
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import build_npc_assets as npc
from decode import ROOT as DATA_ROOT
from ina import parse_ina_bytes
from research_core_icons import an_frames, pixels

CLIENT = Path(os.environ.get('CLIENT_ROOT', str(DATA_ROOT.parent)))
# Frozen before editing builder at 8981e91; includes complete actor metadata.
BASELINE = {
  "npc:16": {
    "actor_sha256": "959790f33c9e4bfaf94d504ee0a90de0cdd48f27826b98622d38cb9318f8fe56",
    "png_sha256": "b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c"
  },
  "npc:17": {
    "actor_sha256": "d0bb3fd8fbd1324bbfa8c7d4506c4cfa54e53a193fdb1cbaf86ce37e833c13a8",
    "png_sha256": "b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c"
  },
  "npc:28": {
    "actor_sha256": "04abd9dbe45410e043a97c788165c055668a2bfd0e009ca19aa005c3533eed9f",
    "png_sha256": "b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c"
  },
  "npc:39": {
    "actor_sha256": "f3f385b0813ebc9f15d2eba471770e7edb014d1d74f568b74b633d06326ca89b",
    "png_sha256": "bd459de3f6e35a8eced2620b85369c89c13dafada50d006560dc73b3c49f841d"
  },
  "npc:84": {
    "actor_sha256": "13e0f645b54289a91c9fe5a22afff24e09ac8f7228719da202b375dde0bbc722",
    "png_sha256": "de251d34ebac04628b08996dd89f7114f69d4dd0a67ab6e3c456dfaff549a9d0"
  },
  "npc:90": {
    "actor_sha256": "5451d2927eef94fd57ba1062bf35960acd2ab592cc54461dc71fe287ed0f6147",
    "png_sha256": "da030f58f49aaae4f9763c507a0942de26a1f3e43760be7319fa0544da9ad10f"
  },
  "npc:210": {
    "actor_sha256": "e5c6da59fc3ff3dcf38fa8fa3a4f5efece1ae049706b27d7ab848a5655ea52c0",
    "png_sha256": "bd459de3f6e35a8eced2620b85369c89c13dafada50d006560dc73b3c49f841d"
  },
  "npc:223": {
    "actor_sha256": "aff6ef82e23f19ebffed28ce8bf61c4fefd49bc09c8e7c6dcd3b66b70f1d3798",
    "png_sha256": "bd459de3f6e35a8eced2620b85369c89c13dafada50d006560dc73b3c49f841d"
  },
  "npc:251": {
    "actor_sha256": "ef175f926e1ebe596ca6cd4a9b812a8aed3146ce4dc7e23dd6a24501a8fd6f55",
    "png_sha256": "4c8434cbae3602b93e0c04c77c2311db155e1294f836388694d2a37bd8ef602d"
  },
  "npc:267": {
    "actor_sha256": "21838ca0b7d10f73e31acf4c2dc672479d344cca77e985d47979e0dafbb4b434",
    "png_sha256": "4165eac1d7727d638959a3832ff3c7670cc22a2d257576a72b9201467a227e6e"
  },
  "npc:383": {
    "actor_sha256": "aaff97474b7ee2ddbd146716c727554d1adbe2bbf60150a35becc7da9a5507cc",
    "png_sha256": "ce754eb0d9924dd135d4071b95ff48c1de242f1fc1985916fdd3d8fdfe154ab1"
  }
}


class SynthesisNpcAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='lrmm-synthesis-npc-',
            dir=os.environ.get('LRMM_ASSET_TEST_TMP'))
        cls.out = Path(cls.temp.name)
        cls.actors = npc.build_npc_assets(CLIENT, cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_original_headers_namespaces_and_provenance(self):
        for resource, sprite, count in ((18, 3, 8), (19, 11, 7)):
            meta = npc.parse_npc((CLIENT/f'data/script/N{resource:04d}.sct').read_bytes(), resource)
            self.assertEqual(meta['raw_fields'], [str(resource), '合成助手', str(sprite), '5', '0', '4', str(count)])
            actor = self.actors[f'npc:{resource}']
            self.assertEqual((actor['key'], actor['resource'], actor['name'], actor['atlas'], actor['source']),
                (f'npc:{resource}', resource, '合成助手', f'npc/{resource}.png', f'np{sprite:03d}'))
            self.assertNotIn(str(resource), self.actors)
            self.assertEqual(actor['source_sha256'], npc.VERIFIED[resource]['files'])
            for source, sha in actor['source_sha256'].items():
                self.assertEqual(npc.digest((CLIENT/source).read_bytes()), sha, source)

    def test_18_reuses_verified_np003_without_identity_alias(self):
        actor, original = self.actors['npc:18'], self.actors['npc:16']
        for field in ('source', 'profile', 'directions', 'clips', 'textures', 'source_references',
                      'placement_offset', 'timing', 'limitations'):
            self.assertEqual(actor[field], original[field], field)
        self.assertEqual((self.out/actor['atlas']).read_bytes(), (self.out/original['atlas']).read_bytes())

    def test_19_original_references_and_supported_visual_semantics(self):
        ina = parse_ina_bytes((CLIENT/'data/sprite/np011.ina').read_bytes())
        self.assertEqual(ina['enabled'], [1]+[0]*7)
        self.assertEqual((ina['directions'], ina['strides'], ina['banks']), (1, [6]+[0]*7, [0]*8))
        self.assertEqual([a['id'] for a in ina['actions']], [0])
        action = ina['actions'][0]
        self.assertEqual(action['direction_offsets'], [0])
        self.assertEqual(len(action['steps']), 24)
        actor = self.actors['npc:19']
        self.assertEqual((actor['directions'], set(actor['clips']), len(actor['textures'])), (1, {'0:0'}, 6))
        refs = actor['source_references']['0:0']
        self.assertEqual(len(refs), 24)
        for index, (step, ref) in enumerate(zip(action['steps'], refs)):
            self.assertEqual(step['events'], [-1]*5)
            layer = step['layers'][0]
            self.assertEqual((layer['frame'], layer['flags'], layer['rotation'], layer['raw_aux'], layer['order']),
                (index//4, 32, 0, [0,0,0], [0]))
            self.assertEqual(ref, dict(ina_step_offset=step['offset'], parts=[
                dict(layer=0, order=0, frame=index//4, mirror=False, an='np011')]))

    def test_19_every_source_pixel_transparency_and_anchor(self):
        frames = an_frames((CLIENT/'data/sprite/np011.an').read_bytes())
        self.assertEqual([(f['x'],f['y'],f['w'],f['h']) for f in frames],
            [(-18,-84,31,95),(-17,-86,33,97),(-17,-87,36,98),(-17,-87,37,98),(-17,-87,36,98),(-17,-86,33,97)])
        actor = self.actors['npc:19']
        self.assertEqual(actor['placement_offset'], [0,-7])
        with Image.open(self.out/actor['atlas']) as atlas:
            for index, tex in enumerate(actor['textures']):
                frame = frames[index]
                source_pixels = list(pixels(frame))  # Independent source-word decoder.
                self.assertEqual(len(source_pixels), [2040,2076,2110,2124,2112,2081][index])
                expected = Image.new('RGBA', (frame['w'], frame['h']))
                for x,y,word in source_pixels:
                    expected.putpixel((x,y), tuple((word >> s & 31)*255//31 for s in (10,5,0))+(255,))
                crop = atlas.crop((tex['sx'],tex['sy'],tex['sx']+tex['w'],tex['sy']+tex['h']))
                self.assertEqual(crop.tobytes(), expected.tobytes())
                self.assertEqual([tex['dx'],tex['dy']], [frame['x'],frame['y']-7])
                self.assertEqual(tex['anchor'], [-frame['x'],7-frame['y']])
                self.assertEqual(tex['source_bounds'], [frame['x'],frame['y'],frame['x']+frame['w'],frame['y']+frame['h']])
                self.assertGreater(sum(a == 0 for a in crop.getchannel('A').tobytes()), 500)

    def test_19_existing_tick_model_with_24_step_input(self):
        actor = self.actors['npc:19']
        clip = actor['clips']['0:0']
        self.assertEqual((clip['ina_steps'],clip['duration'],clip['loop_delay_ms']), (24,4200,3000))
        self.assertEqual([s['ms'] for s in clip['steps']], [50]*24+[3000])
        self.assertEqual([s['texture'] for s in clip['steps']], [i//4 for i in range(24)]+[0])
        self.assertEqual(clip['steps'][-1], dict(texture=0,ms=3000,hold='loop_pause'))
        self.assertFalse(actor['timing']['phase_verified'])
        def texture_at(now):
            remaining = now % clip['duration']
            for step in clip['steps']:
                if remaining < step['ms']:
                    return step['texture']
                remaining -= step['ms']
        index = counter = deadline = 0
        for now in range(25,12601,25):
            if now > deadline:
                counter += 1
                if counter >= 2:
                    counter = 0
                    index += 1
                    if index == 24:
                        index = 0
                        deadline = now+3000
            self.assertEqual(texture_at(now), index//4, now)
        self.assertEqual([texture_at(t) for t in (199,200,1199,1200,4199,4200,4399,4400)], [0,1,5,0,0,0,0,1])

    def test_all_eleven_old_actor_objects_and_png_bytes_unchanged(self):
        for key, expected in BASELINE.items():
            actor = self.actors[key]
            raw = json.dumps(actor, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
            self.assertEqual(npc.digest(raw), expected['actor_sha256'], key)
            self.assertEqual(npc.digest((self.out/actor['atlas']).read_bytes()), expected['png_sha256'], key)

    def test_default_catalog_and_serialized_provenance(self):
        self.assertEqual(set(self.actors), set(BASELINE) | {'npc:201', 'npc:207', 'npc:18', 'npc:19'} | {'npc:9','npc:10','npc:32','npc:33','npc:57','npc:70','npc:80','npc:91','npc:377','npc:742','npc:978','npc:981','npc:1152','npc:1577','npc:89','npc:271'} | {'npc:77','npc:269','npc:686','npc:256','npc:260','npc:38','npc:963'})
        self.assertEqual(json.loads((self.out/'npc-assets.json').read_text()), self.actors)
        self.assertEqual((self.out/'npc-assets.js').read_text(),
            'window.NPC_ASSETS='+json.dumps(self.actors, ensure_ascii=False, separators=(',', ':'))+';\n')
        validation = json.loads((self.out/'npc-assets-validation.json').read_text())
        self.assertEqual(set(validation['resources']), {a['resource'] for a in self.actors.values()})
        for resource in (18,19):
            for source, sha in npc.VERIFIED[resource]['files'].items():
                self.assertEqual(validation['source_sha256'][source], sha)
        self.assertIn('no browser/game/Windows acceptance', validation['scope'])

    def test_missing_or_changed_new_sources_publish_nothing(self):
        read = Path.read_bytes
        for source in sorted(set(npc.VERIFIED[18]['files']) | set(npc.VERIFIED[19]['files'])):
            for missing in (False, True):
                def changed(path):
                    if path == CLIENT/source:
                        if missing:
                            raise FileNotFoundError(path)
                        return read(path)+b'changed'
                    return read(path)
                target = self.out/'never-published'
                with self.subTest(source=source, missing=missing), patch.object(Path, 'read_bytes', changed):
                    with self.assertRaises(FileNotFoundError if missing else ValueError):
                        npc.build_npc_assets(CLIENT, target, [18,19])
                self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
