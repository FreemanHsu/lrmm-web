"""Strict production routing; real complete source checks live in assets tests."""
import _paths
import copy
import hashlib
import struct
import unittest
from unittest.mock import patch
from map_object_assets import decode_map_an, map_texture, MARKED_KIND

ZERO = bytes.fromhex('01000000317500ff80ff00000000020000000000')

class MapObjectAssetsTest(unittest.TestCase):
    def test_original_zero_extent_is_not_placeholder(self):
        t, = decode_map_an(ZERO)
        self.assertEqual((t['render_kind'], t['dx'], t['dy'], t['w'], t['h']),
                         (MARKED_KIND, -256, -128, 0, 0))
        self.assertEqual(t['sparse_frame']['pixels'], [])
        self.assertEqual(t['sparse_frame']['records'], 0)
        self.assertEqual(t['sparse_frame']['decoded_xy_keep_rgb555_sha256'], hashlib.sha256(b'').hexdigest())
        self.assertNotIn('image', t)

    def test_unknown_marked_and_all_truncated_zero_sources_reject(self):
        for n in range(len(ZERO)):
            with self.subTest(n=n), self.assertRaises(ValueError): decode_map_an(ZERO[:n])
        with self.assertRaisesRegex(ValueError, 'identity'): decode_map_an(ZERO[:6]+b'\x01'+ZERO[7:])
        with self.assertRaises(ValueError): decode_map_an(ZERO+b'\0')

    def test_sticky_marked_never_enters_ordinary_decoder(self):
        ordinary = struct.pack('<hhHHI', 0, 0, 1, 1, 0)
        for frames in (ZERO[4:]+ordinary, ordinary+ZERO[4:], ZERO[4:]+b'\x30\x75'):
            with self.assertRaisesRegex(ValueError, 'mixed or multi-frame'):
                decode_map_an(struct.pack('<I', 2)+frames)

    def test_ordinary_keeps_exact_decoder_and_empty_marker(self):
        payload = b'abc'
        data = struct.pack('<IhhHHI', 2, -2, -3, 5, 6, len(payload))+payload+b'\x30\x75'
        with patch.dict('sys.modules', {'decode': type('Decoder', (), {'decode': staticmethod(lambda b,w,h: (b,w,h))})}):
            self.assertEqual(decode_map_an(data), [(-2, -3, (payload, 5, 6)), None])

    def test_marked_selection_rejects_fade_mirror_animation(self):
        frame, = decode_map_an(ZERO)
        layer = dict(frame=0, rotation=0, raw_aux=[0,0,0], flags=32, order=[0])
        ina = dict(names=['ob902'], directions=1, banks=[0], strides=[1],
                   actions=[dict(id=0, steps=[dict(layers=[layer])])])
        obj = dict(fade_enabled=False, action=0, step=0)
        t = map_texture(frame, 'ob902', 0, False, obj, ina)
        self.assertEqual((t['source'], t['frame'], t['mirror']), ('ob902.an', 0, False))
        for flip, o, a in [(True,obj,ina), (False,dict(obj,fade_enabled=True),ina),
                           (False,dict(obj,step=1),ina), (False,obj,dict(ina,directions=2))]:
            with self.assertRaises(ValueError): map_texture(frame, 'ob902', 0, flip, o, a)
        altered=copy.deepcopy(ina);altered['actions'][0]['steps'][0]['layers'][0]['flags']=0
        with self.assertRaises(ValueError): map_texture(frame, 'ob902', 0, False, obj, altered)

if __name__ == '__main__': unittest.main()
