"""Independent AN row walk, INA direction table and deterministic cache comparison."""
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest

import _paths
import build_ranch_effects as ranch
from ina import parse_ina

SOURCE = os.environ.get('LRMM_CLIENT_ROOT')


def reference(data):
    """Read sparse rows directly, including empty marked records with a zero row count."""
    count, = struct.unpack_from('<I', data)
    cursor = 4
    for _ in range(count):
        tag,x,y,w,h,size,records = struct.unpack_from('<HhhhhIH', data, cursor)
        assert tag == 30001
        end = cursor + 14 + size
        cursor += 16
        result = bytearray()
        col = row = 0
        for _ in range(records):
            skip, run = struct.unpack_from('<IH', data, cursor)
            cursor += 6
            col += skip >> 16
            if run == 65535:
                assert struct.unpack_from('<H', data, cursor)[0] == col == w
                cursor += 2
                col = 0
                row += 1
            else:
                for _ in range(run):
                    result.extend(struct.pack('<HH', col, row))
                    result.extend(data[cursor:cursor+3])
                    col += 1
                    cursor += 3
        assert row == h and cursor == end
        yield (x,y,w,h), bytes(result)
    assert cursor == len(data)


class EmptyRecords(unittest.TestCase):
    def test_only_exact_zero_frame_is_accepted(self):
        raw = struct.pack('<IHhhhhIH', 1,30001,-165,-165,0,0,2,0)
        self.assertEqual(list(ranch.marked_frames(raw)), [struct.pack('<hhHHI',-165,-165,0,0,0)])
        for change in (raw[:-1], raw+b'x', raw[:-2]+b'\x01\x00',
                       raw[:10]+b'\x01'+raw[11:], raw[:4]+b'\x30'+raw[5:]):
            with self.assertRaises(ValueError):
                list(ranch.marked_frames(change))


@unittest.skipUnless(SOURCE, 'Set LRMM_CLIENT_ROOT for pinned original assets')
class RanchSources(unittest.TestCase):
    def test_cache_and_every_source_pixel_and_direction(self):
        reg = ranch.registry(travel=True)
        files = json.loads((_paths.ROOT/'assets-manifest.json').read_bytes())['files']
        sprite = Path(SOURCE) / 'data/sprite'
        counts = [0,0,0,0,0]
        for name, raw in ranch.export(SOURCE).items():
            rid = int(name[:-3])
            path = 'ranch-effects/' + name
            self.assertEqual(raw, (_paths.ROOT/'web'/path).read_bytes())
            self.assertEqual(files[path], dict(bytes=len(raw), sha256=sha256(raw).hexdigest()))
            binary = base64.b64decode(raw.split(b'"')[1], validate=True)
            magic, owner, steps, n = struct.unpack_from('<4sHBB', binary)
            self.assertEqual((magic, owner), (b'RE01', rid))
            source = 'mh%03d' % reg['monsters'][str(rid)]
            ina = parse_ina(sprite/(source+'.ina'))
            action = ina['actions'][2]
            self.assertEqual(len(action['steps']), steps)
            self.assertEqual(action['direction_offsets'], [0]*8)
            cursor = 8
            for d in range(8):
                for s in action['steps']:
                    for layer in (0,1):
                        ref = s['layers'][layer]
                        self.assertEqual((ref['rotation'],ref['order'][d],ref['flags']), (0,layer,32))
                        value, = struct.unpack_from('<H', binary, cursor)
                        expected = ref['frame'] + min(d,8-d) * ina['strides'][layer]
                        self.assertEqual(value, expected + (32768 if d>4 else 0))
                        cursor += 2
                    counts[0] += 1
            frames = list(reference((sprite/(ranch.EFFECTS[rid]+'.an')).read_bytes()))
            self.assertEqual(len(frames), n)
            for dims, pixels in frames:
                row = struct.unpack_from('<hhHHI', binary, cursor)
                self.assertEqual(row[:4], dims)
                self.assertEqual(row[4]*7, len(pixels))
                cursor += 12
                self.assertEqual(binary[cursor:cursor+len(pixels)], pixels)
                cursor += len(pixels)
                counts[1] += 1
                counts[2] += dims[2:] == (0,0)
                counts[4] += not pixels and dims[2:] != (0,0)
                counts[3] += row[4]
            self.assertEqual(cursor, len(binary))
        self.assertEqual(counts,[720,230,16,652143,99])
