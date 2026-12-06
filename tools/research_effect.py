"""T008 bounded, read-only es017/EXE evidence. No imports from build/decode.

Run with PYTHONDONTWRITEBYTECODE=1; writes JSON only to stdout. This is an
evidence checker for the pinned specimen, not a production/general AN parser.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_an(data):
    count, = struct.unpack_from('<I', data)
    assert count == 20
    pos, frames = 4, []
    for index in range(count):
        start = pos
        assert struct.unpack_from('<H', data, pos)[0] == 0x7531
        x, y, width, height, size = struct.unpack_from('<hhHHI', data, pos + 2)
        pos += 14
        end = pos + size
        assert end <= len(data)
        records, = struct.unpack_from('<H', data, pos)
        pos += 2
        px = py = pixels = runs = rows = max_blend = 0
        retention = Counter()
        decoded = hashlib.sha256()
        samples = []
        first_records = []
        for record in range(records):
            record_start = pos
            assert pos + 6 <= end
            high_skip, skip, run = struct.unpack_from('<HHH', data, pos)
            assert high_skip == 0, 'Specimen subset: high skip word must be zero'
            pos += 6
            px += skip
            assert px <= width
            if run == 0xffff:
                assert pos + 2 <= end
                row_width, = struct.unpack_from('<H', data, pos)
                pos += 2
                assert px == row_width == width
                rows += 1
                py += 1
                px = 0
            else:
                assert py < height and px + run <= width and pos + 3 * run <= end
                runs += 1
                for _ in range(run):
                    keep, color = struct.unpack_from('<BH', data, pos)
                    pos += 3
                    assert 0 <= keep <= 29 and color < 0x8000
                    rgb = [(color >> shift) & 31 for shift in (10, 5, 0)]
                    # Bounds against every possible 5-bit destination channel.
                    max_blend = max(max_blend, *(s + 31 * keep // 30 for s in rgb))
                    assert all(s + 31 * keep // 30 <= 31 for s in rgb)
                    decoded.update(struct.pack('<HHBH', px, py, keep, color))
                    retention[keep] += 1
                    if color and len(samples) < 3:
                        samples.append(dict(x=px, y=py, retention=keep, rgb555=hex(color), rgb5=rgb))
                    pixels += 1
                    px += 1
            if record < 3:
                first_records.append(dict(offset=record_start, bytes=pos-record_start,
                                          skip=skip, run=run))
        assert pos == end and py == height and px == 0
        assert size == 2 + runs * 6 + rows * 8 + pixels * 3
        frames.append(dict(index=index, offset=start, next_offset=end, anchor=[x, y],
                           dimensions=[width, height], payload_bytes=size, records=records,
                           runs=runs, rows=rows, pixels=pixels, skipped_pixels=width*height-pixels,
                           retention_histogram=dict(sorted(retention.items())), max_blend5=max_blend,
                           decoded_xy_keep_rgb555_sha256=decoded.hexdigest(),
                           first_records=first_records, nonzero_samples=samples))
    assert pos == len(data)
    return dict(file_bytes=len(data), parsed_bytes=pos, frames=frames)


def check_ina(data):
    assert len(data) == 6419
    assert struct.unpack_from('<I', data)[0] == 0x10000001
    enabled = list(data[4:12])
    names = [data[12+i*50:62+i*50].split(b'\0')[0].decode('cp949', errors='replace') for i in range(8)]
    assert enabled == [1, 0, 0, 0, 0, 0, 0, 0]
    count, directions = struct.unpack_from('<II', data, 444)
    assert (count, directions) == (1, 1)
    aid, steps, direction_offset = struct.unpack_from('<IIi', data, 484)
    assert (aid, steps, direction_offset) == (0, 80, 0)
    pos, refs = 496, []
    for tick in range(steps):
        assert struct.unpack_from('<5h', data, pos) == (-1,) * 5
        pos += 10
        for layer in range(8):
            order, frame, rotation, a, b, c, flags = struct.unpack_from('<bhbbbbB', data, pos)
            pos += 8
            assert (order, rotation, a, b, c) == (layer, 0, 0, 0, 0)
            assert (frame, flags) == ((tick // 4, 0x20) if layer == 0 else (-1, 0))
            if layer == 0:
                refs.append(frame)
    assert pos == 484 + 12 + 80 * (10 + 8 * 8) == 6416
    assert data[pos:] == b'\0\0\0'
    return dict(file_bytes=len(data), consumed_bytes=pos, trailer_hex=data[pos:].hex(),
                enabled=enabled, names=names, strides=struct.unpack_from('<8I', data, 412),
                banks=struct.unpack_from('<8I', data, 452), action_ids=[aid], steps=steps,
                directions=directions, layer0_frame_refs=refs)


def check_exe(data):
    pe, = struct.unpack_from('<I', data, 60)
    optional, = struct.unpack_from('<H', data, pe + 20)
    count, = struct.unpack_from('<H', data, pe + 6)
    base, = struct.unpack_from('<I', data, pe + 24 + 28)
    assert base == 0x400000
    sections = [struct.unpack_from('<IIII', data, pe+24+optional+i*40+8) for i in range(count)]
    # Direct PE byte anchors validate that the old text disassembly is the same code.
    expected = {
        0x45ab6b: '66813e31757513556a016a0256e851e1090083c410c60701',
        0x45b63c: '55e836d60900',
        0x45b898: '8b4424488b8c868000000085c90f847c020000',
        0x454dcd: 'c1e0050bc3c1e0060bc14d8866fe8846fd75',
        0x4561d3: 'b889888888f7ee8a1f03d6c1fa048bc2c1e81f03c2c0e803',
        0x4562d0: '0fb674070133d28a74070383c004894424308a5407fec1e2080bd60fb67407fcc1e2080bd60fb634',
        0x456386: '03c2c1e90281e1f8',
        0x452d18: '66817c2424e0078bce0f94c2881538669f01',
        0x454ed0: '56681c0200008bf1e8634f0a008bd083c40433c085d2743557b9870000008bfaf3ab',
    }
    result = []
    for va, hexbytes in expected.items():
        needle = bytes.fromhex(hexbytes)
        for _, rva, length, raw in sections:
            delta = va - base - rva
            if 0 <= delta and delta + len(needle) <= length:
                offset = raw + delta
                assert data[offset:offset+len(needle)] == needle, hex(va)
                result.append(dict(va=hex(va), file_offset=hex(offset), bytes=hexbytes))
                break
        else:
            raise ValueError(f'VA outside raw sections: {va:x}')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', required=True, type=Path)
    parser.add_argument('--disassembly', required=True, type=Path)
    args = parser.parse_args()
    paths = {name: args.client_root / name for name in
             ('MixMaster.exe', 'data/sprite/es017.an', 'data/sprite/es017.ina')}
    paths['disassembly'] = args.disassembly
    data = {key: path.read_bytes() for key, path in paths.items()}
    # Keep division/quantization simplification honest for the entire supported range.
    for dest in range(32):
        for keep in range(30):
            v = dest * 8 * keep
            signed_magic = -2004318071  # 0x88888889 as signed i32
            q = (((v * signed_magic) >> 32) + v) >> 4
            assert q == v // 30
            assert q >> 3 == dest * keep // 30
    result = dict(scope='offline pinned es017, no runtime or visual validation',
                  source_sha256={str(paths[key]): sha(value) for key, value in data.items()},
                  exe_anchors=check_exe(data['MixMaster.exe']),
                  ina=check_ina(data['data/sprite/es017.ina']),
                  an=check_an(data['data/sprite/es017.an']))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
