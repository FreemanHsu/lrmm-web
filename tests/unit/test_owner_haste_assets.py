"""T980 bounded original-resource reconstruction; no shared cache or live work."""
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
import build_owner_haste_assets as b
from fireball_effect import decode_marked_an

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')


class OwnerHasteAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack, cls.files = b.build_pack(CLIENT)
        cls.ref = b.evidence()

    def test_evidence_and_nine_original_pins(self):
        self.assertEqual(hashlib.sha256(b.EVIDENCE.read_bytes()).hexdigest(), b.EVIDENCE_SHA256)
        self.assertEqual(len(self.pack['source_sha256']), 9)
        for name, digest in self.pack['source_sha256'].items():
            self.assertEqual(hashlib.sha256((CLIENT / name).read_bytes()).hexdigest(), digest)
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            b.build_pack(CLIENT, profile='level1')
        with patch.object(b, 'EVIDENCE_SHA256', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'evidence SHA256'):
                b.build_pack(CLIENT)
        ref = b.evidence()
        ref['source_sha256']['data/script/spl300.sct'] = '0' * 64
        with patch.object(b, 'evidence', return_value=ref):
            with self.assertRaisesRegex(ValueError, 'spl300.sct SHA256'):
                b.build_pack(CLIENT)

    def test_alias_complete_ina_and_original_slots_not_old_mp(self):
        e = self.pack['effect']; original = self.ref['effect']
        self.assertEqual((e['resource'], e['an_resource']), ('ef257', 'ef557'))
        self.assertEqual(original['ina']['enabled'], [1] + [0] * 7)
        self.assertTrue(any(s['layers'][2]['flags'] == 32 for s in original['ina']['actions'][0]['steps']))
        self.assertEqual(e['steps'], [dict(frame=i, flags=32, visible=True) for i in range(34)])
        self.assertEqual(self.ref['scripts']['spl301']['slots'], [[1,1,2,0,1,0,2,0,1,0,238,257]] + [[0]*12]*5)
        self.assertNotIn('mp', self.pack)
        self.assertEqual((self.pack['creation_count'], e['completion_step']), (2,33))

    def test_all_original_sparse_pixels_reconstruct_exactly(self):
        raw = (CLIENT/'data/sprite/ef557.an').read_bytes()
        with patch.object(b, 'decode_marked_an', wraps=decode_marked_an) as decoder:
            frames = b.decode_haste_an(raw, self.ref['effect']['frames'])
        self.assertEqual(decoder.call_count, 34)
        self.assertTrue(all(call.kwargs == dict(max_frames=1, max_pixels=400376) for call in decoder.call_args_list))
        self.assertEqual(frames[-1]['next_offset'], len(raw))
        self.assertEqual(len(self.pack['effect']['frames']), 34)
        self.assertEqual(sum(len(f['pixels']) for f in self.pack['effect']['frames']), 400376)
        for actual, original, ref in zip(self.pack['effect']['frames'], frames, self.ref['effect']['frames']):
            self.assertEqual(actual, {k:original[k] for k in ('x','y','width','height','pixels')})
            self.assertEqual(original['decoded_xy_keep_rgb555_sha256'], ref['decoded_xy_keep_rgb555_sha256'])
        self.assertEqual(self.pack['caster'], dict(type=0,action=3,direction=0,step_ms=[50,25]*10))
        self.assertEqual(self.pack['sound']['sample_frames']/self.pack['sound']['sample_rate'], 76255 / 44100)
        self.assertEqual(self.files['0238.wav'], (CLIENT/'data/effect/0238.wav').read_bytes())

    def test_source_count_eof_and_per_frame_digest_guards(self):
        raw = (CLIENT/'data/sprite/ef557.an').read_bytes()
        refs = self.ref['effect']['frames']
        for bad in (raw[:-1], raw+b'\0', struct.pack('<I', 26)+raw[4:]):
            with self.assertRaisesRegex(ValueError, 'SHA256'):
                b.decode_haste_an(bad, refs)
        with self.assertRaisesRegex(ValueError, 'frame count'):
            b.decode_haste_an(raw, refs[:-1])
        for field in ('payload_sha256', 'decoded_xy_keep_rgb555_sha256', 'next_offset'):
            changed = json.loads(json.dumps(refs))
            changed[33][field] = 0
            with self.assertRaisesRegex(ValueError, 'digest/metadata'):
                b.decode_haste_an(raw, changed)
        # The shared decoder still refuses cap34; only the bounded wrapper accepts it.
        with self.assertRaisesRegex(ValueError, 'frame cap'):
            decode_marked_an(raw, max_frames=34, max_pixels=400376)

    def test_fresh_local_output_manifest_and_source_overlap_guards(self):
        root = b.ROOT / 'var/t980/pack'
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='unit-', dir=root) as parent:
            output = Path(parent)/'assets'
            b.build_owner_haste_assets(CLIENT, output)
            self.assertEqual(set(p.name for p in output.iterdir()), set(b.FILES))
            manifest = json.loads((output/'manifest.json').read_text())
            for name, digest in manifest['output_sha256'].items():
                self.assertEqual(hashlib.sha256((output/name).read_bytes()).hexdigest(), digest)
            self.assertIn('root.OWNER_HASTE_ASSETS=pack', (output/'owner-haste-assets.js').read_text())
            with self.assertRaisesRegex(ValueError, 'must be new'):
                b.build_owner_haste_assets(CLIENT, output)
            link = Path(parent)/'link'; link.symlink_to(output, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, 'symlink'):
                b.build_owner_haste_assets(CLIENT, link)
        with self.assertRaisesRegex(ValueError, 'var/t980'):
            b.build_owner_haste_assets(CLIENT, b.ROOT/'web/owner-haste')


if __name__ == '__main__':
    unittest.main()
