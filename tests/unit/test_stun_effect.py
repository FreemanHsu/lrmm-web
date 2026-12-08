"""T754 profile separation and sparse marked parsing; arithmetic oracle reused."""
import _paths
import struct
import unittest
from fireball_effect import decode_fireball_an, decode_marked_an
from stun_effect import PROFILE, blend_rgb565, decode_stun_an
from ina import FormatError
from test_fireball_effect import sample, native_reference


class StunEffectTests(unittest.TestCase):
    def test_profile_and_frame_caps_do_not_expand_fireball(self):
        one = sample()
        raw = struct.pack('<I', 26) + one[4:] * 26
        self.assertEqual(len(decode_stun_an(raw)['frames']), 26)
        self.assertEqual(decode_stun_an(raw)['profile'], PROFILE)
        with self.assertRaises(FormatError):
            decode_fireball_an(raw)
        with self.assertRaises(FormatError):
            decode_stun_an(struct.pack('<I', 27) + one[4:] * 27)
        for wrong in (None, 'fireball8-ef021-ef020-rgb565-v1', ''):
            with self.assertRaises(FormatError):
                decode_stun_an(one, profile=wrong)
            with self.assertRaises(FormatError):
                blend_rgb565(0, 0, 0, profile=wrong)
        for frames, pixels in ((True, 1), (0, 1), (27, 1), (1, 0), (1, 1_000_001)):
            with self.assertRaises(FormatError):
                decode_marked_an(one, max_frames=frames, max_pixels=pixels)

    def test_sparse_keep30_u16_and_all_destination_vectors(self):
        self.assertEqual(decode_stun_an(sample())['frames'][0]['pixels'], [[1, 0, 30, 1024]])
        for dst in range(65536):
            self.assertEqual(blend_rgb565(0x400, 30, dst), native_reference(0x400, 30, dst))
        self.assertEqual(blend_rgb565(0x400, 30, 0xffff), 0x7df)

    def test_truncation_invalid_keep_and_tail_fail_closed(self):
        raw = sample()
        for end in range(len(raw)):
            with self.assertRaises(FormatError):
                decode_stun_an(raw[:end])
        for bad in (raw + b'\0', sample(keep=31), sample(color=32768), sample(high=1), sample(row_width=2)):
            with self.assertRaises(FormatError):
                decode_stun_an(bad)
        with self.assertRaises(FormatError):
            decode_marked_an(struct.pack('<I', 2) + raw[4:] * 2, max_frames=2, max_pixels=1)


if __name__ == '__main__':
    unittest.main()
