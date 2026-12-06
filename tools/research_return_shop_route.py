#!/usr/bin/env python3
"""T085 bounded offline map/gate evidence. No SQL, network, game, or writes."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from research_hp_item import RawExt

GATE_SHA = {
    's_gate.frm': '46c8b52321614576ab6d4ff109e5018ce15c77040dbe87f5ddeafe21568980dc',
    's_gate.MYD': 'd8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a',
}


def static_member(fs, name):
    if name not in GATE_SHA:
        raise ValueError('Only two static gate members are permitted')
    parent = 2
    for part in ('var', 'lib', 'mysql', 'S_Data', name):
        data, at = fs.content(parent), 0
        while at < len(data):
            child, length, count, _ = struct.unpack_from('<IHBB', data, at)
            if length < 8 or at + length > len(data):
                raise ValueError('Invalid directory record')
            if child and data[at + 8:at + 8 + count] == part.encode():
                parent = child
                break
            at += length
        else:
            raise FileNotFoundError(part)
    data = fs.content(parent)
    if hashlib.sha256(data).hexdigest() != GATE_SHA[name]:
        raise ValueError('Unreviewed gate member hash')
    return data


def map_info(path):
    data = path.read_bytes()
    width, height = struct.unpack_from('<II', data, 9)
    if width != 256 or height != 256:
        raise ValueError('Unreviewed map dimensions')
    groups = {}
    for x in range(width):
        for y in range(height):
            flag, attr, _ = struct.unpack_from('<BHH', data, 21 + 5 * (x * height + y))
            if attr:
                groups.setdefault(attr, []).append((x, y, flag))
    tail = 21 + width * height * 5
    count, = struct.unpack_from('<I', data, tail)
    tail += 4 + count * 16
    count, = struct.unpack_from('<I', data, tail)
    tail += 4 + count * 34
    count = data[tail]
    layers = [{'offset': tail + 1 + i * 10,
               'id_xmin_xmax_ymin_ymax': struct.unpack_from('<5h', data, tail + 1 + i * 10)}
              for i in range(count)]
    return {'file': str(path), 'sha256': hashlib.sha256(data).hexdigest(), 'arrival_layers': layers,
            'attributes': {str(a): {'count': len(c), 'walkable': sum(not (p[2] & 1) for p in c),
                'bbox': [min(p[0] for p in c), max(p[0] for p in c), min(p[1] for p in c), max(p[1] for p in c)]}
                for a, c in sorted(groups.items())}}


def lua_info(script_root):
    from research_npc_dialog import Lua51Reader, LUA_OPS, QUEST281_SHA
    result = []
    for name, expected in [('quest41_传送猪和GP场传送.lua', QUEST281_SHA),
                           ('quest46_移动能手和原PC传送--OK.lua',
                            'cd6563c96eb83efd9da579aa66b595ca002dfe94db1fd71c1aad542e0b4c9918')]:
        data = (script_root / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError('Unreviewed Lua source')
        reader = Lua51Reader(data)
        top = reader.prototype()
        assert reader.pos == len(data)
        selected = [top, top['children'][0], top['children'][11]] if name.startswith('quest41_') else [top, *top['children']]
        functions = []
        for f in selected:
            code = []
            for pc, word in enumerate(f['code'], 1):
                op = word & 63
                instruction = {'pc': pc, 'line': f['lines'][pc - 1], 'op': LUA_OPS[op],
                               'A': (word >> 6) & 255, 'B': word >> 23, 'C': (word >> 14) & 511}
                if op in (1, 5, 7):
                    instruction['constant'] = f['constants'][word >> 14]
                if op in (22, 31, 32):
                    instruction['target'] = pc + 1 + (word >> 14) - 131071
                code.append(instruction)
            functions.append({'offset': f['offset'], 'lines': [f['first'], f['last']],
                              'constants': f['constants'], 'upvalues': f['upvalues'], 'instructions': code})
        result.append({'file': str(script_root / name), 'sha256': expected, 'functions': functions})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-image', type=Path, required=True)
    parser.add_argument('--map-root', type=Path, required=True)
    parser.add_argument('--script-root', type=Path, help='Optional: print pinned quest41/46 bytecode without executing it')
    args = parser.parse_args()
    fs = RawExt(args.root_image)
    try:
        tables = {name: static_member(fs, name) for name in GATE_SHA}
    finally:
        fs.f.close()
    data = tables['s_gate.MYD']
    assert len(data) == 1260 and all(data[at] == 255 for at in range(0, len(data), 9))
    rows = [(at, *struct.unpack_from('<4H', data, at + 1)) for at in range(0, len(data), 9)]
    # Pinned fixed-row format, cross-checked against FRM four-column schema.
    queue, seen, route = deque([(112, [])]), {112}, None
    while queue:
        zone, edges = queue.popleft()
        if zone == 57:
            route = edges
            break
        for row in rows:
            if row[1] == zone and row[3] not in seen:
                seen.add(row[3])
                queue.append((row[3], edges + [row]))
    print(json.dumps({'scope': 'offline original snapshot only', 'gate_sha256': GATE_SHA,
        'row_fields': ['MYD_offset', 'from_zone_idx', 'from_zone_attr', 'dest_zone_idx', 'dest_zone_layer'],
        'reachable_from_112': sorted(seen), 'route_to_57': route,
        'component_edges': [r for r in rows if r[1] in seen],
        'maps': [map_info(args.map_root / f'{z:03}.xmp') for z in sorted(seen | {57})],
        'lua': lua_info(args.script_root) if args.script_root else None},
        ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
