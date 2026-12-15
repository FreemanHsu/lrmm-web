"""Reproduce the JS walk table from the original offline image and registered XMPs.

Only reads the two pinned s_gate members and the registered client maps. No
runtime DB, accounts, client writes, service permissions or travel requests.
"""
import argparse
import hashlib
import json
import struct
from collections import defaultdict
from pathlib import Path

from map_registered_regions import MANIFEST, MANIFEST_SHA256, frontier
from research_return_shop_route import RawExt, static_member

ROOT = Path(__file__).resolve().parents[1]
# Pinned s_gate.MYD byte offsets. Preserve the original BFS tie-breaking order.
LEGACY = (207, 72, 45, 432, 36, 54, 27, 144, 135, 459, 450, 180, 189, 99,
          81, 234, 225, 495, 522, 0, 18, 63, 882, 900, 891, 909, 918, 927)
# Preserve the existing defaults for pairs with more than one crossing.
FRONTIER = (9, 108, 117, 126, 153, 162, 171, 216, 243, 252, 261, 270, 279,
            288, 306, 315, 333, 342, 360, 378, 387, 396, 405, 414, 423, 441,
            468, 477, 486, 504, 513, 531, 540, 549, 630, 639, 648, 657, 675,
            684, 702, 711, 720, 729, 738, 747, 756, 990, 1071, 1080, 1089, 1098)
ALTERNATE = (90, 198, 297, 324, 351, 369, 666, 693)


def read_gates(image):
    fs = RawExt(image)
    try:
        static_member(fs, 's_gate.frm')
        raw = static_member(fs, 's_gate.MYD')
    finally:
        fs.f.close()
    if len(raw) != 1260 or any(value != 255 for value in raw[::9]):
        raise ValueError('Unexpected gate row format')
    rows = [struct.unpack_from('<4H', raw, pos + 1) for pos in range(0, len(raw), 9)]
    chosen = [rows[pos // 9] for pos in LEGACY + FRONTIER]
    if len({(a, b) for a, _, b, _ in chosen}) != len(chosen):
        raise ValueError('Duplicate route')
    extra = [rows[pos // 9] for pos in ALTERNATE]
    defaults = {(a, b) for a, _, b, _ in chosen}
    alternatives = {(a, b) for a, _, b, _ in extra}
    if not alternatives <= defaults or len(alternatives) != len(extra) or set(extra) & set(chosen):
        raise ValueError('Invalid alternate route')
    for group in (chosen, extra):
        for a, attr, b, layer in group:
            if sum(src == a and key == attr for src, key, _, _ in rows) != 1 or (b, layer, a, attr) not in group:
                raise ValueError(f'Ambiguous or unpaired route {a}/{attr}')
    return chosen + extra


def adjacent(i):
    if i >= 256:
        yield i - 256
    if i < 65536 - 256:
        yield i + 256
    if i % 256:
        yield i - 1
    if i % 256 != 255:
        yield i + 1


def bounds(cells):
    xs, ys = zip(*(divmod(i, 256) for i in cells))
    return [min(xs), max(xs), min(ys), max(ys)]


def inspect_map(raw, spec, layers):
    if hashlib.sha256(raw).hexdigest() != spec['sha256'] or struct.unpack_from('<II', raw, 9) != (256, 256):
        raise ValueError('Unreviewed map source')
    tail = raw[spec['tail_offset']:]
    regions = defaultdict(set)
    for pos in range(1, 1 + 10 * tail[0], 10):
        layer, left, right, top, bottom = struct.unpack_from('<5h', tail, pos)
        if layer in layers:
            if not (0 <= left <= right <= 255 and 0 <= top <= bottom <= 255):
                raise ValueError('Invalid arrival bounds')
            regions[layer].update(x * 256 + y for x in range(left, right + 1) for y in range(top, bottom + 1))
    grid = list(struct.iter_unpack('<BHxx', raw[21:21 + 5 * 65536]))
    free = {i for i, (flag, attr) in enumerate(grid) if not flag & 1 and attr < 100}
    # All open arrival cells must share one component without using any exit.
    # Four neighbours suffice for the no-corner-cutting planning grid.
    entries = free.intersection(regions[min(layers)])
    if not entries:
        raise ValueError('Missing accessible entry')
    todo = [min(entries)]
    connected = set(todo)
    for i in todo:
        for j in adjacent(i):
            if j in free and j not in connected:
                connected.add(j)
                todo.append(j)
    result = {}
    for layer in layers:
        arrivals = regions[layer] & free
        if not arrivals or not arrivals <= connected:
            raise ValueError(f'Unconnected arrival layer {layer}')
        cells = [i for i, (_, attr) in enumerate(grid) if attr == layer]
        # Several source attributes span disconnected islands. The minimap
        # pin should be on a reachable gate lip, never the rectangle centre.
        lip = [divmod(i, 256) for i in cells if not grid[i][0] & 1 and any(j in connected for j in adjacent(i))]
        if not lip:
            raise ValueError(f'No walkable entrance to gate {layer}')
        cx, cy = (sum(axis) / len(lip) for axis in zip(*lip))
        pin = min(lip, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
        result[layer] = bounds(cells), bounds(regions[layer]), pin
    return result


def generate(rows, map_root, specs):
    layers = defaultdict(set)
    for a, attr, _, _ in rows:
        layers[a].add(attr)
    maps = {z: inspect_map((map_root / f'{z:03}.xmp').read_bytes(), specs[f'{z:03}'], keys)
            for z, keys in layers.items()}
    lines = []
    seen = set()
    for a, attr, b, layer in rows:
        source, _, pin = maps[a][attr]
        arrival = maps[b][layer][1]
        data = json.dumps([attr, source, layer, arrival, pin], separators=(',', ':'))
        suffix = ':alt' if (a, b) in seen else ''
        seen.add((a, b))
        lines.append(f" '{a:03}:{b:03}{suffix}':{data}")
    return 'const rows={\n' + ',\n'.join(lines) + '\n};'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-image', type=Path, required=True)
    parser.add_argument('--map-root', type=Path, required=True)
    parser.add_argument('--check', action='store_true', help='compare with web/daily-route.js')
    args = parser.parse_args()
    raw = MANIFEST.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError('Registry identity mismatch')
    specs = json.loads(raw)['maps']
    specs.update(frontier())
    rows = read_gates(args.root_image)
    block = generate(rows, args.map_root, specs)
    if args.check:
        if block not in (ROOT / 'web/daily-route.js').read_text(encoding='utf-8'):
            raise SystemExit('Route data differs from the reviewed sources')
        print(f'{len(rows)} directed routes across {len({row[0] for row in rows})} maps verified')
    else:
        print(block)


if __name__ == '__main__':
    main()
