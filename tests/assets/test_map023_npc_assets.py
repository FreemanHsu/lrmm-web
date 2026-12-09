"""T638 narrow source integration, reusing audited np005 and frozen nine-NPC output."""
import _paths
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import build_npc_assets as npc
from decode import ROOT as DATA_ROOT

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('CLIENT_ROOT', str(DATA_ROOT.parent)))
# Frozen from cbb05a8684e8f0624f6cd94a304f058a0a0050b3 before changing the builder.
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


class Map023NpcAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='lrmm-map023-npc-',
            dir=os.environ.get('LRMM_ASSET_TEST_TMP'))
        cls.out = Path(cls.temp.name)
        cls.actors = npc.build_npc_assets(CLIENT, cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_original_headers_and_fixed_source_fingerprints(self):
        for resource, name, kind, count in ((39, '守城队长', 8, 1), (223, '爱卡', 51, 0)):
            meta = npc.parse_npc((CLIENT/f'data/script/N{resource:04d}.sct').read_bytes(), resource)
            self.assertEqual(meta['raw_fields'], [str(resource), name, '5', '5', '0', str(kind), str(count)])
            self.assertEqual(npc.VERIFIED[resource]['sprite'], 5)
            self.assertEqual(npc.VERIFIED[resource]['menu_type'], kind)
            for source, sha in npc.VERIFIED[resource]['files'].items():
                self.assertEqual(npc.digest((CLIENT/source).read_bytes()), sha, source)

    def test_new_identity_namespace_name_and_shared_210_art(self):
        original = self.actors['npc:210']
        for resource, name in ((39, '守城队长'), (223, '爱卡')):
            actor = self.actors[f'npc:{resource}']
            self.assertEqual((actor['key'], actor['resource'], actor['name'], actor['atlas']),
                             (f'npc:{resource}', resource, name, f'npc/{resource}.png'))
            self.assertNotIn(str(resource), self.actors)
            self.assertEqual(actor['source_sha256'], npc.VERIFIED[resource]['files'])
            for source in ('data/sprite/np005.ina', 'data/sprite/np005.an'):
                self.assertEqual(actor['source_sha256'][source], original['source_sha256'][source])
            for field in ('source', 'profile', 'directions', 'clips', 'textures', 'source_references',
                          'placement_offset', 'timing', 'limitations'):
                self.assertEqual(actor[field], original[field], (resource, field))
            self.assertEqual((self.out/actor['atlas']).read_bytes(), (self.out/original['atlas']).read_bytes())
            self.assertFalse(actor['timing']['phase_verified'])

    def test_all_nine_old_actor_objects_and_png_bytes_unchanged(self):
        for key, expected in BASELINE.items():
            actor = self.actors[key]
            raw = json.dumps(actor, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
            self.assertEqual(npc.digest(raw), expected['actor_sha256'], key)
            self.assertEqual(npc.digest((self.out/actor['atlas']).read_bytes()), expected['png_sha256'], key)

    def test_full_default_catalog_and_serialized_source_provenance(self):
        self.assertEqual(set(self.actors), set(BASELINE) | {'npc:201', 'npc:207', 'npc:18', 'npc:19', 'npc:39', 'npc:223'} | {'npc:9','npc:10','npc:32','npc:33','npc:57','npc:70','npc:80','npc:91','npc:377','npc:742','npc:978','npc:981','npc:1152','npc:1577','npc:89','npc:271'} | {'npc:77','npc:269','npc:686','npc:256','npc:260','npc:38','npc:963'})
        self.assertEqual(json.loads((self.out/'npc-assets.json').read_text()), self.actors)
        self.assertEqual((self.out/'npc-assets.js').read_text(),
                         'window.NPC_ASSETS='+json.dumps(self.actors, ensure_ascii=False, separators=(',', ':'))+';\n')
        validation = json.loads((self.out/'npc-assets-validation.json').read_text())
        self.assertEqual(set(validation['resources']), {a['resource'] for a in self.actors.values()})
        for resource in (39, 223):
            for source, sha in npc.VERIFIED[resource]['files'].items():
                self.assertEqual(validation['source_sha256'][source], sha)
        self.assertIn('no browser/game/Windows acceptance', validation['scope'])

    def test_missing_or_changed_new_sources_publish_nothing(self):
        read = Path.read_bytes
        sources = set(npc.VERIFIED[39]['files']) | set(npc.VERIFIED[223]['files'])
        for source in sorted(sources):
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
                        npc.build_npc_assets(CLIENT, target, [39, 223])
                self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
