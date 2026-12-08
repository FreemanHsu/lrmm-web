"""T780 bounded wide opt-in and strict original wrappers, without source assets."""
import _paths
import struct
import unittest

from area_stun_effect import decode_area_stun_an, blend_rgb565, PROFILE
from fireball_effect import decode_marked_an, decode_fireball_an
from stun_effect import decode_stun_an
from ina import FormatError


def wide(width=711, height=517):
    row = struct.pack('<HHHBHHHH', 0, 0, 1, 30, 0x400, 0, max(0, width - 1), 0xffff) + struct.pack('<H', width)
    body = struct.pack('<H', height * 2) + row * height
    return struct.pack('<IHhhHHI', 1, 0x7531, -361, -238, width, height, len(body)) + body


def decode(raw, **kwargs):
    return decode_marked_an(raw, max_frames=8, max_pixels=550_000, **kwargs)


class AreaStunBoundsTests(unittest.TestCase):
    def test_explicit_dimension_only_old_wrappers_keep_512(self):
        raw = wide()
        frame = decode(raw, max_dimension=712)['frames'][0]
        self.assertEqual((frame['width'], frame['height'], len(frame['pixels'])), (711, 517, 517))
        for parser in (decode, decode_fireball_an, decode_stun_an):
            with self.assertRaisesRegex(FormatError, 'dimensions'):
                parser(raw)
        self.assertEqual(decode(wide(511, 1))['frames'][0]['width'], 511)
        for cap in (True, 0, 1025, 512.0, None):
            with self.assertRaisesRegex(FormatError, 'dimension cap'):
                decode(raw, max_dimension=cap)
        for dimensions in ((712, 1), (1, 712), (0, 1)):
            with self.assertRaises(FormatError):
                decode(wide(*dimensions), max_dimension=712)

    def test_fixed_resource_and_hash_gate_cannot_opt_in_arbitrary_wide_data(self):
        for resource in ('ef150', 'ef161', 'ef411', 'other', None):
            with self.assertRaisesRegex(FormatError, 'resource or SHA256'):
                decode_area_stun_an(wide(), resource=resource)
        with self.assertRaisesRegex(FormatError, 'profile'):
            decode_area_stun_an(wide(), resource='ef411', profile='other')
        with self.assertRaises(TypeError):
            decode_area_stun_an(bytearray(wide()), resource='ef411')
        self.assertEqual(blend_rgb565(0x400, 30, 0xffff, profile=PROFILE), 0x7df)
        with self.assertRaises(FormatError):
            blend_rgb565(0, 0, 0, profile='other')

    def test_wide_payload_records_rows_and_pixel_limits(self):
        raw = wide(711, 2)
        for end in range(len(raw)):
            with self.assertRaises(FormatError):
                decode(raw[:end], max_dimension=712)
        for offset, fmt, value in ((14, '<I', len(raw)), (18, '<H', 3), (20, '<H', 1),
                                  (22, '<H', 712), (24, '<H', 712), (26, '<B', 31),
                                  (27, '<H', 0x8000), (35, '<H', 710)):
            bad = bytearray(raw)
            struct.pack_into(fmt, bad, offset, value)
            with self.assertRaises(FormatError):
                decode(bytes(bad), max_dimension=712)
        with self.assertRaises(FormatError):
            decode(raw + b'\0', max_dimension=712)
        with self.assertRaisesRegex(FormatError, 'recorded pixels'):
            decode_marked_an(raw, max_frames=1, max_pixels=1, max_dimension=712)


if __name__ == '__main__':
    unittest.main()
