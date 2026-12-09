"""T967 bounded original-resource reconstruction; no shared cache or live work."""
import _paths
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(_paths.ROOT / 'tools'))
import build_owner_speed_assets as b
from fireball_effect import decode_marked_an

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')


class OwnerSpeedAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack, cls.files = b.build_pack(CLIENT)
        cls.ref = b.evidence()

    def test_evidence_and_ten_original_pins(self):
        self.assertEqual(hashlib.sha256(b.EVIDENCE.read_bytes()).hexdigest(), b.EVIDENCE_SHA256)
        self.assertEqual(len(self.pack['source_sha256']), 10)
        for name, digest in self.pack['source_sha256'].items():
            self.assertEqual(hashlib.sha256((CLIENT / name).read_bytes()).hexdigest(), digest)
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            b.build_pack(CLIENT, profile='level1')
        with patch.object(b, 'EVIDENCE_SHA256', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'evidence SHA256'):
                b.build_pack(CLIENT)
        ref = b.evidence()
        ref['source_sha256']['data/script/spl290.sct'] = '0' * 64
        with patch.object(b, 'evidence', return_value=ref):
            with self.assertRaisesRegex(ValueError, 'spl290.sct SHA256'):
                b.build_pack(CLIENT)

    def test_alias_complete_ina_and_original_slots_not_old_mp(self):
        e = self.pack['effect']; original = self.ref['effect']
        self.assertEqual((e['resource'], e['an_resource']), ('ef256', 'ef556'))
        self.assertEqual(original['ina']['enabled'], [1] + [0] * 7)
        self.assertTrue(any(s['layers'][2]['flags'] == 32 for s in original['ina']['actions'][0]['steps']))
        self.assertEqual(e['steps'], [dict(frame=i, flags=32, visible=True) for i in range(16)])
        self.assertEqual(self.ref['scripts']['spl292']['slots'], [[1,1,2,0,1,0,2,0,1,0,237,256]] + [[0]*12]*5)
        self.assertNotIn('mp', self.pack)
        self.assertEqual((self.pack['creation_count'], e['completion_step']), (2,15))

    def test_all_original_sparse_pixels_reconstruct_exactly(self):
        decoded = decode_marked_an((CLIENT/'data/sprite/ef556.an').read_bytes(), max_frames=16, max_pixels=204254)
        self.assertEqual(len(self.pack['effect']['frames']), 16)
        self.assertEqual(sum(len(f['pixels']) for f in self.pack['effect']['frames']), 204254)
        for actual, original, ref in zip(self.pack['effect']['frames'], decoded['frames'], self.ref['effect']['frames']):
            self.assertEqual(actual, {k:original[k] for k in ('x','y','width','height','pixels')})
            self.assertEqual(original['decoded_xy_keep_rgb555_sha256'], ref['decoded_xy_keep_rgb555_sha256'])
        self.assertEqual(self.pack['caster'], dict(type=0,action=3,direction=0,step_ms=[50,25]*10))
        self.assertEqual(self.pack['sound']['sample_frames']/self.pack['sound']['sample_rate'], .8)
        self.assertEqual(self.files['0237.wav'], (CLIENT/'data/effect/0237.wav').read_bytes())

    def test_fresh_local_output_manifest_and_source_overlap_guards(self):
        root = b.ROOT / 'var/t967'
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='unit-', dir=root) as parent:
            output = Path(parent)/'assets'
            b.build_owner_speed_assets(CLIENT, output)
            self.assertEqual(set(p.name for p in output.iterdir()), set(b.FILES))
            manifest = json.loads((output/'manifest.json').read_text())
            for name, digest in manifest['output_sha256'].items():
                self.assertEqual(hashlib.sha256((output/name).read_bytes()).hexdigest(), digest)
            self.assertIn('root.OWNER_SPEED_ASSETS=pack', (output/'owner-speed-assets.js').read_text())
            with self.assertRaisesRegex(ValueError, 'must be new'):
                b.build_owner_speed_assets(CLIENT, output)
            link = Path(parent)/'link'; link.symlink_to(output, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, 'symlink'):
                b.build_owner_speed_assets(CLIENT, link)
        with self.assertRaisesRegex(ValueError, 'var/t967'):
            b.build_owner_speed_assets(CLIENT, b.ROOT/'web/owner-speed')


if __name__ == '__main__':
    unittest.main()
