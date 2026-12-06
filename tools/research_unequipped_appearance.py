#!/usr/bin/env python3
"""T194 fixed-source static evidence; no config, network, cache or rendering.

Run with python -B. Only the named EXE/ASM and four sprite files are read.
Default stdout is a bounded JSON report; --excerpts adds fixed code windows.
This proves conditional resource structure, not any live character equipment.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from ina import parse_ina_bytes

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
SOURCES = {
    'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'data/sprite/hg000.ina': '74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a',
    'data/sprite/hb000.an': 'b3295a93eeb0978b8f2a9603e1041be04f982b43b9d3576c0935cb96e4e66337',
    'data/sprite/he000.an': 'eb5fd77ac1fcb47d1a565fd7790cd2c62b06ee9d73d071c0c1286adbd7066bd3',
    'data/sprite/hh000.an': '2614e00acc4ef4153492d62cba0643b80faf4c416154d8aa0dab399ab7e63417',
}
WINDOWS = [
    (0x418a50, 0x418b7d, '2b015cf17c2ea3adf8c1baf5a048f2b143cffb7a52e2fd8abd0e3ef7ff9bf3c1'),
    (0x418b80, 0x418d1b, 'b60edc0501b0dc3d57c2f55d554532e35530c62f3629f8098064953a6f46ea81'),
    (0x4244b0, 0x42457e, 'ffd111dd860e607e6989f2c5a66251efa7194a969171db2f2761c1c60ccc04d1'),
    (0x458e40, 0x458eda, '74f49efa0dc255fe6d4eff1b59fb2bb814771c2046d25eab22dbf65facb0bbe0'),
    (0x458ee0, 0x458f34, 'e2445166969ddac899b8b6c0b50cf9074ddb56bbd88ed05abdb31b1b97582e3c'),
    (0x45b900, 0x45b972, 'e6648013000e8522e89ae06f15a3fe288bda248af038d63206e788bb731ca14d'),
    (0x4932a5, 0x493326, '0188fd8771b42cddd0f2b269278956e1cec90bd4e381f59a988b2059f63a5706'),
    (0x45ba85, 0x45bab0, '464baa71ada44539e8ada18fc9876feca76d6f5885c8fb6d19fbfd8af906c54c'),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pe_reader(data):
    pe = struct.unpack_from('<I', data, 60)[0]
    require(data[pe:pe + 4] == b'PE\0\0', 'Not PE')
    require(struct.unpack_from('<I', data, pe + 52)[0] == 0x400000, 'Changed image base')
    count, optional = struct.unpack_from('<H', data, pe + 6)[0], struct.unpack_from('<H', data, pe + 20)[0]
    sections = [struct.unpack_from('<IIII', data, pe + 24 + optional + i * 40 + 8) for i in range(count)]

    def read(va, size):
        for _, rva, length, raw in sections:
            delta = va - 0x400000 - rva
            if 0 <= delta and delta + size <= length:
                return raw + delta, data[raw + delta:raw + delta + size]
        raise ValueError('Unmapped fixed VA')
    return read


def an_frames(data):
    """Independent strict ordinary AN/RLE validation; returns metadata only."""
    count = struct.unpack_from('<I', data)[0]
    require(count == 230, 'Changed type0 frame count')
    pos, frames = 4, []
    for _ in range(count):
        start = pos
        if data[pos:pos + 2] == b'\x30\x75':
            frames.append(None)
            pos += 2
            continue
        x, y, w, h, size = struct.unpack_from('<hhHHI', data, pos)
        pos += 12
        require(0 < w * h <= 16777216 and size >= 2 and pos + size <= len(data), 'Invalid AN frame')
        payload = data[pos:pos + size]
        pos += size
        cursor, px, py, opaque = 2, 0, 0, 0

        def word():
            nonlocal cursor
            require(cursor + 2 <= size, 'Truncated RLE')
            value = struct.unpack_from('<H', payload, cursor)[0]
            cursor += 2
            return value

        while cursor < size:
            require(py < h, 'RLE beyond height')
            op = word()
            if op == 0:
                px += word()
                require(px <= w, 'Skip beyond width')
            elif op == 65535:
                require(word() == px == w, 'RLE row width mismatch')
                px, py = 0, py + 1
            else:
                require(px + op <= w, 'Run beyond width')
                for _ in range(op):
                    word()
                px += op
                opaque += op
        require(py == h and px == 0, 'Incomplete RLE')
        frames.append(dict(offset=start, x=x, y=y, w=w, h=h, opaque=opaque))
    require(pos == len(data), 'Unexpected AN tail')
    return frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--excerpts', action='store_true')
    args = parser.parse_args()
    blobs = {name: (CLIENT / name).read_bytes() for name in SOURCES}
    for name, expected in SOURCES.items():
        require(sha(blobs[name]) == expected, 'Changed fixed source: ' + name)
    assembly = ASM.read_bytes()
    require(sha(assembly) == 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e', 'Changed fixed ASM')
    lines = assembly.decode().splitlines()
    read = pe_reader(blobs['MixMaster.exe'])
    windows = []
    for start, end, expected in WINDOWS:
        offset, raw = read(start, end - start)
        require(sha(raw) == expected, 'Changed code window')
        rec = dict(start=hex(start), end_exclusive=hex(end), file_offset=hex(offset), sha256=expected)
        if args.excerpts:
            rec.update(raw_hex=raw.hex(), asm=[s for s in lines if start <= int(s[:8], 16) < end])
        windows.append(rec)
    # Independent instruction bytes identify pointer-table base/scale and tint target.
    for va, expected in [(0x458e5e, '8b449e40'), (0x45b924, '8b44ae40'),
                         (0x418d07, '8b4e50'), (0x4932cd, '8b4e50')]:
        require(read(va, len(expected) // 2)[1].hex() == expected, 'Changed pointer indexing instruction')
    require(read(0x51bf00, 9)[1] == b'hb%d%02d\0', 'Changed body resource format')
    ina = parse_ina_bytes(blobs['data/sprite/hg000.ina'])
    require(ina['directions'] == 8 and [a['id'] for a in ina['actions']] == list(range(9)), 'Changed actions/directions')
    require(ina['enabled'] == [0, 0, 1, 0, 1, 0, 0, 0], 'Changed original layers')
    require(ina['names'][2] == 'he000' and ina['names'][4] == 'hh000', 'Changed original layer names')
    layers = []
    for target, timeline, name in [(1, 2, 'hb000'), (2, 2, 'he000'), (4, 4, 'hh000')]:
        frames = an_frames(blobs['data/sprite/' + name + '.an'])
        refs, mirrors, orders, actions = [], 0, set(), []
        for action in ina['actions']:
            before = len(refs)
            for direction in range(8):
                for step in action['steps']:
                    rec = step['layers'][timeline]
                    require(rec['frame'] >= 0 and rec['flags'] & 0xf0 > 0x10, 'Invisible mapped timeline')
                    require(rec['raw_aux'] == [0, 0, 0], 'Unexpected auxiliary placement')
                    d = (direction + action['direction_offsets'][direction] + rec['rotation']) % 8
                    banks = ina['banks'][timeline]
                    mirror = bool(banks and d >= banks)
                    bank = banks - 1 - d % (banks - 1) if mirror else d
                    index = rec['frame'] + (ina['strides'][timeline] * bank if banks else 0)
                    require(0 <= index < len(frames) and frames[index] is not None and frames[index]['opaque'] > 0, 'Missing/empty AN reference')
                    refs.append(index)
                    mirrors += mirror
                    orders.add(step['layers'][target]['order'][direction])
            actions.append(dict(action=action['id'], steps_per_direction=len(action['steps']), references=len(refs)-before))
        layers.append(dict(layer=target, timeline_layer=timeline, source=name + '.an', tint=8569 if target == 4 else None,
                           frame_count=len(frames), references=len(refs), minimum=min(refs), maximum=max(refs),
                           unique_frames=len(set(refs)), mirror_references=mirrors, order_values=sorted(orders),
                           stride=ina['strides'][timeline], banks=ina['banks'][timeline], actions=actions))
    print(json.dumps(dict(status='passed', scope='static conditional ordinary type0, weapon=0, armor=0; no live claim',
                         tint_pointer=dict(base=64, scale=4, offset=80, layer=(80-64)//4),
                         source_sha256=SOURCES, asm_sha256=sha(assembly), windows=windows,
                         clips=72, layer_references=sum(r['references'] for r in layers), layers=layers), indent=2))


if __name__ == '__main__':
    main()
