"""Hand-authored format/rounding fixtures, independent of the decoder."""
import _paths
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

from effect import blend_rgb565, decode_effect_an, parse_effect_ina
from ina import FormatError, parse_ina, parse_ina_bytes

PROJECT = Path(__file__).resolve().parents[2]
OUTPUT = PROJECT / 'var/effect-build/tests'


def marked_frame(payload, width=3, height=1, marker=0x7531):
    return struct.pack('<HhhHHI', marker, -2, -5, width, height, len(payload)) + payload


def sample_payload():
    # width 3: skip one, black keep29 write, skip one/EOL.
    return bytes.fromhex('0200 0000 0100 0100 1d0000 0000 0100 ffff 0300')


def sample_an():
    return struct.pack('<I', 1) + marked_frame(sample_payload())


def normal_ina():
    # Valid empty action table with one direction; strict reader allows count=0.
    return (struct.pack('<I', 0x10000001) + bytes(8 + 400 + 32)
            + struct.pack('<II', 0, 1) + bytes(32))


class EffectDecodeTests(unittest.TestCase):
    def test_sparse_black_write_and_absolute_source_boundaries(self):
        data = sample_an()
        result = decode_effect_an(data)
        frame = result['frames'][0]
        self.assertEqual(result['source_sha256'], hashlib.sha256(data).hexdigest())
        self.assertEqual(result['pixel_fields'], ['x', 'y', 'keep', 'rgb555'])
        self.assertEqual((frame['x'], frame['y'], frame['width'], frame['height']), (-2, -5, 3, 1))
        self.assertEqual(frame['pixels'], [[1, 0, 29, 0]])
        self.assertEqual(frame['records'], 2)
        self.assertEqual(frame['record_stream'], [
            dict(source_offset=20, skip=1, run=1, next_offset=29),
            dict(source_offset=29, skip=1, run=65535, row_width=3, next_offset=37)])
        self.assertEqual((frame['source_offset'], frame['next_offset']), (4, 37))
        self.assertEqual(frame['payload_sha256'], hashlib.sha256(sample_payload()).hexdigest())
        self.assertEqual(frame['decoded_xy_keep_rgb555_sha256'],
                         hashlib.sha256(bytes.fromhex('0100 0000 1d 0000')).hexdigest())

    def test_multiple_frames_and_all_skip_row(self):
        payload = bytes.fromhex('0100 0000 0300 ffff 0300')
        result = decode_effect_an(struct.pack('<I', 2) + marked_frame(sample_payload()) + marked_frame(payload))
        self.assertEqual(len(result['frames']), 2)
        self.assertEqual(result['frames'][1]['pixels'], [])
        self.assertEqual(result['frames'][1]['source_offset'], 37)

    def test_every_truncated_prefix_rejected(self):
        data = sample_an()
        for end in range(len(data)):
            with self.subTest(end=end), self.assertRaises(FormatError):
                decode_effect_an(data[:end])

    def test_marker_dimensions_counts_trailing_and_frame_boundary(self):
        valid = sample_an()
        cases = [valid + b'\0', struct.pack('<I', 0), struct.pack('<I', 257),
                 valid[:6] + bytes.fromhex('3075') + valid[8:]]
        for marker in (0, 0x7530, 0x7532):
            cases.append(struct.pack('<I', 1) + marked_frame(sample_payload(), marker=marker))
        # A normal frame following a special frame must not inherit its format.
        cases.append(struct.pack('<I', 2) + valid[4:] + bytes.fromhex('000000000100010000000000'))
        for width, height in ((0, 1), (32768, 1), (3, 0), (3, 32768), (3, 2)):
            cases.append(struct.pack('<I', 1) + marked_frame(sample_payload(), width, height))
        for count in (0, 1, 3, 65535):
            cases.append(valid[:18] + struct.pack('<H', count) + valid[20:])
        # Payload too small may not borrow bytes from the following frame.
        cases.append(valid[:14] + struct.pack('<I', 10) + valid[18:] + valid[4:])
        cases.append(valid[:14] + struct.pack('<I', 0xffffffff) + valid[18:])
        for data in cases:
            with self.subTest(data=data.hex()), self.assertRaises(FormatError):
                decode_effect_an(data)

    def test_bad_record_streams_rejected(self):
        good = sample_payload()
        cases = [
            # Nonzero high skip; skip beyond width; cross-row run; zero run.
            good[:2] + bytes.fromhex('0100') + good[4:],
            good[:4] + bytes.fromhex('0400') + good[6:],
            good[:6] + bytes.fromhex('0300') + good[8:],
            good[:6] + bytes.fromhex('0000') + good[8:],
            # keep30; bit15 color; source/keep overflow; wrong EOL width.
            good[:8] + bytes.fromhex('1e0000') + good[11:],
            good[:8] + bytes.fromhex('000080') + good[11:],
            good[:8] + bytes.fromhex('1dff7f') + good[11:],
            good[:-2] + bytes.fromhex('0200'),
            # EOL too early; record after final EOL; unconsumed bytes.
            bytes.fromhex('0100 0000 0200 ffff 0300'),
            bytes.fromhex('0200 0000 0300 ffff 0300 0000 0300 ffff 0300'),
            good + b'\0',
        ]
        for payload in cases:
            with self.subTest(payload=payload.hex()), self.assertRaises(FormatError):
                decode_effect_an(struct.pack('<I', 1) + marked_frame(payload))


class BlendTests(unittest.TestCase):
    def test_known_colors_and_quantization(self):
        self.assertEqual(blend_rgb565(0x21, 28, 0xffff), 0xe75d)
        self.assertEqual(blend_rgb565(0, 29, 0xffff), 0xef5d)
        self.assertEqual(blend_rgb565(0x7fff, 0, 0x1234), 0xffdf)
        self.assertEqual(blend_rgb565(0, 29, 0x0020), 0)
        self.assertEqual(blend_rgb565(0x21, 28, 0), 0x0041)

    def test_all_destination_keep_pairs_against_executable_integer_division(self):
        # T008 x86 arithmetic: extract d*8, signed magic divide, then shr3.
        # Independent expression covers all 960 pairs, without reusing formula.
        for d in range(32):
            for k in range(30):
                v = d * 8 * k
                q = ((((v * -2004318071) >> 32) + v) >> 4) >> 3
                expected = (q << 11) | (q << 6) | q
                self.assertEqual(blend_rgb565(0, k, (d << 11) | (d << 6) | d), expected)

    def test_unsupported_values_rejected(self):
        for src, keep, dst in [(-1, 0, 0), (0x8000, 0, 0), (0, -1, 0), (0, 30, 0),
                               (0, 255, 0), (0, 0, -1), (0, 0, 65536), (0x7fff, 29, 0),
                               (True, 0, 0), (0, 1.0, 0), (0, 0, '0')]:
            with self.subTest(src=src, keep=keep, dst=dst), self.assertRaises(FormatError):
                blend_rgb565(src, keep, dst)


class InaCompatibilityTests(unittest.TestCase):
    def setUp(self):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=OUTPUT)
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'es017.ina'

    def test_regular_ina_schema_is_unchanged(self):
        data = normal_ina()
        self.path.write_bytes(data)
        expected = dict(source='es017.ina', size=484, enabled=[0]*8, names=['']*8,
                        strides=[0]*8, banks=[0]*8, directions=1, actions=[])
        self.assertEqual(parse_ina(self.path), expected)
        self.assertEqual(parse_ina_bytes(data, source='es017.ina'), expected)
        self.assertEqual(parse_ina_bytes(data)['source'], '<bytes>')
        wrapper = parse_effect_ina(self.path)
        self.assertEqual({k: wrapper[k] for k in expected}, expected)
        self.assertEqual((wrapper['consumed_bytes'], wrapper['trailer_hex'], wrapper['compatibility']),
                         (484, '', 'strict'))

    def test_filename_and_zero_suffix_do_not_enable_compatibility(self):
        data = normal_ina()
        for bad in (data + b'\0', data + b'\0\0\0', data[:-1], b'BAD!' + data[4:]):
            self.path.write_bytes(bad)
            for parser in (parse_ina, parse_effect_ina):
                with self.subTest(parser=parser.__name__, size=len(bad)), self.assertRaises(FormatError):
                    parser(self.path)
            with self.assertRaises(FormatError):
                parse_ina_bytes(bad)


if __name__ == '__main__':
    unittest.main()
