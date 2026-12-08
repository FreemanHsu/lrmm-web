"""T738 arithmetic, sparse semantics and bounded decoder failures, no assets."""
import _paths
import struct
import unittest

from effect import blend_rgb565 as es017_blend, decode_effect_an
from selfheal_effect import blend_rgb565 as selfheal_blend, decode_selfheal_an
from fireball_effect import blend_rgb565, decode_fireball_an, MAX_AN_BYTES
from ina import FormatError


def sample(keep=30, color=0x0400, high=0, skip=1, run=1, row_width=3, records=2):
    payload = (struct.pack('<HHHHBH', records, high, skip, run, keep, color)
               + struct.pack('<HHHH', 0, 1, 0xffff, row_width))
    return struct.pack('<IHhhHHI', 1, 0x7531, -1, -2, 3, 1, len(payload)) + payload


def native_reference(color, keep, destination):
    # T735 original imul/shift division by 30, then shl/or, then WORD store.
    components = []
    for source_shift, destination_shift in ((10, 11), (5, 6), (0, 0)):
        n = ((destination >> destination_shift) & 31) * 8 * keep
        quotient = ((((n * -2004318071) >> 32) + n) >> 4) >> 3
        components.append(((color >> source_shift) & 31) + quotient)
    r, g, b = components
    return ((r * 32 | g) * 64 | b) % 65536


class FireballEffectTests(unittest.TestCase):
    def test_original_overflow_vectors_and_every_destination(self):
        self.assertEqual(blend_rgb565(0x0400, 30, 0xffff), 0x07df)
        self.assertEqual(blend_rgb565(0x0400, 30, 0), 0x0800)
        for destination in range(65536):
            self.assertEqual(blend_rgb565(0x0400, 30, destination),
                             (((destination & 0xf800) + 0x0800) | (destination & 0x07df)) & 0xffff)
            self.assertEqual(blend_rgb565(0, 30, destination), destination & 0xffdf)

    def test_each_channel_all_source_destination_keep_boundaries(self):
        for source_shift, destination_shift in ((10, 11), (5, 6), (0, 0)):
            for src in range(32):
                for dst in range(32):
                    for keep in range(31):
                        color, destination = src << source_shift, dst << destination_shift
                        self.assertEqual(blend_rgb565(color, keep, destination),
                                         native_reference(color, keep, destination))
        # Cross-channel OR carry overlap (not addition or channel saturation).
        for color in (0x001f, 0x03e0, 0x7c00, 0x7fff, 0x0421):
            for keep in (0, 1, 15, 29, 30):
                for destination in (0, 0x20, 0x7df, 0xf800, 0xffff):
                    self.assertEqual(blend_rgb565(color, keep, destination),
                                     native_reference(color, keep, destination))

    def test_sparse_write_and_older_decoders_stay_strict(self):
        frame = decode_fireball_an(sample())['frames'][0]
        self.assertEqual(frame['pixels'], [[1, 0, 30, 1024]])
        row = [0xffff] * 3
        for x, y, keep, color in frame['pixels']:
            row[x] = blend_rgb565(color, keep, row[x])
        self.assertEqual(row, [0xffff, 0x07df, 0xffff])
        for blend in (es017_blend, selfheal_blend):
            with self.assertRaises(FormatError):
                blend(0x0400, 30, 0)
        for decode in (decode_effect_an, decode_selfheal_an):
            with self.assertRaises(FormatError):
                decode(sample())

    def test_invalid_values_and_unknown_profiles_rejected(self):
        for args in [(True, 0, 0), (0, True, 0), (0, 0, False), (0., 0, 0),
                     (0, '1', 0), (0, 0, None), (-1, 0, 0), (32768, 0, 0),
                     (0, -1, 0), (0, 31, 0), (0, 0, -1), (0, 0, 65536)]:
            with self.subTest(args=args), self.assertRaises(FormatError):
                blend_rgb565(*args)
        for profile in ('', 'es017-rgb565-v1', None):
            with self.assertRaises(FormatError):
                blend_rgb565(0, 0, 0, profile=profile)
            with self.assertRaises(FormatError):
                decode_fireball_an(sample(), profile=profile)

    def test_every_truncation_and_tail_rejected(self):
        raw = sample()
        for end in range(len(raw)):
            with self.subTest(end=end), self.assertRaises(FormatError):
                decode_fireball_an(raw[:end])
        with self.assertRaises(FormatError):
            decode_fireball_an(raw + b'\0')
        for value in (None, '', bytearray(raw), memoryview(raw)):
            with self.assertRaises(TypeError):
                decode_fireball_an(value)

    def test_invalid_headers_records_pixels_and_limits_rejected(self):
        raw = sample()
        mutations = [(0, '<I', 0), (0, '<I', 9), (4, '<H', 0x7530),
                     (6, '<h', 0x7530), (10, '<H', 0), (10, '<H', 512),
                     (12, '<H', 0), (12, '<H', 512), (14, '<I', 1),
                     (14, '<I', 9999), (18, '<H', 0), (18, '<H', 3), (31, '<H', 0)]
        bad = []
        for offset, fmt, value in mutations:
            changed = bytearray(raw)
            struct.pack_into(fmt, changed, offset, value)
            bad.append(bytes(changed))
        bad.extend([sample(high=1), sample(skip=4), sample(run=0), sample(run=3),
                    sample(row_width=2), sample(keep=31), sample(color=32768),
                    b'\0' * (MAX_AN_BYTES + 1)])
        for i, data in enumerate(bad):
            with self.subTest(case=i), self.assertRaises(FormatError):
                decode_fireball_an(data)


if __name__ == '__main__':
    unittest.main()
