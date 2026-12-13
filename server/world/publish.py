"""Build offline audit and immutable atlas from registered Web grids and S0 projections."""
import argparse
import base64
import csv
import hashlib
import json
import struct
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
S0 = ROOT / 'research' / 's0'
OPEN = {'057', '003', '006', '023'}


def read(path):
    return json.loads(path.read_bytes())


def rows(path, delimiter=','):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def check(ok, context):
    if not ok:
        raise ValueError(context)


def neighbors(i):
    if i >= 256:
        yield i-256
    if i < 65280:
        yield i+256
    if i % 256:
        yield i-1
    if i % 256 != 255:
        yield i+1


def bounds(cells):
    xs, ys = zip(*(divmod(i, 256) for i in cells))
    return [min(xs), max(xs), min(ys), max(ys)]


def center(cells):
    x, X, y, Y = bounds(cells)
    return min(cells, key=lambda i: ((2*(i//256)-x-X)**2 + (2*(i%256)-y-Y)**2, i))


class Grid:
    def __init__(self, key, pin, row):
        path = ROOT / 'web'
        if key != '057':
            path = path / 'maps' / key
        w = read(path / 'world.json')
        js = (path / 'world-data.js').read_text()
        bundled = json.JSONDecoder().raw_decode(js.split(f'MAP_WORLDS["{key}"] = ', 1)[1])[0]
        check(w == bundled, f'{key}: Web JS / JSON disagree')
        region = w['region_metadata']
        self.pin = pin['sha256']
        check(w['map'] == region['map'] == key and w['width'] == w['height'] == 256 and
              region['source_sha256'][f'map/{key}.xmp'] == self.pin, f'{key}: resource mismatch')
        self.layers = defaultdict(list)
        for r in region['ordered_regions']:
            self.layers[str(r['label'])].append([r[k] for k in ('xmin', 'xmax', 'ymin', 'ymax')])
        check(self.layers == json.loads(row['layers']), f'{key}: layer mismatch')
        flags = base64.b64decode(w['flags_b64'], validate=True)
        attrs = base64.b64decode(w['metadata_b64'], validate=True)
        check(len(flags) == 65536 and len(attrs) == 131072, f'{key}: invalid grid')
        # The current player and pet masks agree for every S2 cell.
        self.pet_compatible = all((f & 3) in (0, 3) for f in flags)
        self.digest = hashlib.sha256(flags + attrs).hexdigest()
        self.label = w['label']
        self.exits = defaultdict(list)
        self.attrs = defaultdict(list)
        self.cc = [-1]*65536
        for i, (a,) in enumerate(struct.iter_unpack('<H', attrs)):
            if a >= 100:
                self.attrs[a].append(i)
                if not flags[i] & 1:
                    self.exits[a].append(i)
            elif not flags[i] & 1:
                self.cc[i] = -2
        for start, c in enumerate(self.cc):
            if c != -2:
                continue
            self.cc[start] = start
            todo = [start]
            for i in todo:
                for j in neighbors(i):
                    if self.cc[j] == -2:
                        self.cc[j] = start
                        todo.append(j)

    def landing(self, layer):
        return {x*256+y for a, b, c, d in self.layers[str(layer)]
                for x in range(a,b+1) for y in range(c,d+1) if self.cc[x*256+y] >= 0}

    def ground(self, component):
        bits = bytearray(8192)
        for i, c in enumerate(self.cc):
            if c == component:
                bits[i//8] |= 1 << (i%8)
        return base64.b64encode(bits).decode()


def routes(arcs, allowed, home):
    """Both directions, preserving separate connected components of a map."""
    def visit(edges):
        graph = defaultdict(set)
        for a, b in edges:
            if a[0] in allowed and b[0] in allowed:
                graph[a].add(b)
        seen = {home}
        queue = [home]
        for node in queue:
            for nxt in graph[node] - seen:
                queue.append(nxt)
                seen.add(nxt)
        return seen
    return visit(arcs) & visit((b, a) for a, b in arcs)


def build(selected=OPEN):
    pins = {}
    for name in ('map-registered-regions', 'map-frontier'):
        group = read(ROOT / 'tools' / f'{name}.json')['maps']
        check(pins.keys().isdisjoint(group), 'duplicate map registration')
        pins.update(group)
    records = {r['id']: r for r in rows(S0 / 'c/maps.csv')}
    clients = {r['id']: r for r in rows(S0 / 'h/client-maps.tsv', '\t')}
    grids = {k: Grid(k, pins[k], records[k]) for k in sorted(pins)}
    same = set()
    for k, g in grids.items():
        check(g.pin == clients[k]['client_sha256'], f'{k}: unregistered Web version')
        if g.pin == records[k]['sha256']:
            same.add(k)
    witness = {(str(r['origin']).zfill(3), r['attr']): r['pin']
               for r in read(S0 / 'c/roundtrip.json')['legs']}
    gates = {}
    inbound = defaultdict(list)
    outbound = defaultdict(list)
    arcs = set()
    for row in rows(S0 / 'c/gates.csv'):
        a, b = row['origin'].zfill(3), row['destination'].zfill(3)
        if a not in grids and b not in grids:
            continue
        src, dst = grids[a], grids[b]
        attr, layer = int(row['attr']), int(row['layer'])
        cells, landing = src.exits[attr], dst.landing(layer)
        lips = {i: {src.cc[j] for j in neighbors(i) if src.cc[j] >= 0} for i in cells}
        origin = set().union(*lips.values())
        target = {dst.cc[i] for i in landing}
        check(row['status'] == 'verified' and origin and len(target) == 1 and
              len(src.attrs[attr]) == int(row['exit_cells']) and
              bounds(src.attrs[attr]) == json.loads(row['exit_bounds']) and
              len(landing) == int(row['open_cells']) and
              sum(bool(c) for c in lips.values()) == int(row['lip_cells']) and
              sorted(origin) == json.loads(row['exit_components']) and
              sorted(target) == json.loads(row['arrival_components']),
              f'{a}/{attr}: gate mismatch')
        check((a, attr) not in gates, f'{a}/{attr}: ambiguous gate')
        gates[a, attr] = b, layer, landing, lips
        inbound[b].append(f'{layer}<{a}({len(landing)})')
        outbound[a].append(f'{attr}>{b}({len(cells)})')
        arcs.update(((a, c), (b, d)) for c in origin for d in target)
    for k, grid in grids.items():
        check(sorted(attr for a, attr in gates if a == k) == json.loads(records[k]['exits'])
              and sorted(attr for attr in grid.attrs if (k, attr) not in gates)
              == json.loads(records[k]['extra_attrs']), f'{k}: unexpected exits')
    for (a, attr), (b, layer, _, _) in gates.items():
        check(gates[b, layer][:2] == (a, attr), f'{a}/{attr}: no reverse')

    birth = read(HERE / '057.json')
    home = '057', grids['057'].cc[91*256+110]
    check(home[1] >= 0 and grids['057'].pin == birth['sha256'] and
          grids['057'].landing(254) == {x*256+y for x, y in birth['cells']} and
          all(grids['057'].cc[x*256+y] == home[1] for x, y in birth['cells']),
          'S1 birth area changed')
    full = {a for a, _ in routes(arcs, grids, home)}
    clean = {a for a, _ in routes(arcs, same, home)}
    active = routes(arcs, selected, home)
    check(selected <= clean and {a for a, _ in active} == selected and len(active) == len(selected),
          'publication requires a single reachable component per map and pinned versions')
    check(all(grids[k].pet_compatible for k in selected),
          'separate pet collision grid required')
    components = dict(active)
    zones = {k: dict(ground=g.ground(components[k]), layers=g.layers, portals=[])
             for k, g in grids.items() if k in selected}
    for (a, attr), (b, layer, landing, lips) in sorted(gates.items()):
        if a not in selected or b not in selected:
            continue
        edges = {i for i, c in lips.items() if components[a] in c}
        check(edges and all(grids[b].cc[i] == components[b] for i in landing),
              f'{a}/{attr}: unsafe route')
        pos = dict(map=b, cell=divmod(center(landing), 256), layer=layer)
        exit_cell = witness.get((a, attr), divmod(center(edges), 256))
        check(exit_cell[0]*256+exit_cell[1] in edges, f'{a}/{attr}: bad exit')
        zones[a]['portals'].append(dict(to=b, attr=attr, exit=exit_cell, arrival=pos,
                                        cells=[divmod(i, 256) for i in lips]))

    ledger = ['map\tlabel\tweb_xmp_sha256\tserver_xmp_sha256\tgrid_sha256\tinbound\toutbound\tunbound_attr\tround_trip\tclean_round_trip\tstatus']
    for k, g in grids.items():
        status = ('published' if k in selected else 'version_conflict' if k not in same else
                  'independent_entry' if k not in full else
                  'through_conflict' if k not in clean else 'pending')
        extra = sorted(attr for attr in g.attrs if (k, attr) not in gates)
        ledger.append('\t'.join([k, g.label, g.pin, records[k]['sha256'], g.digest,
                                 ','.join(inbound[k]) or '-', ','.join(outbound[k]) or '-',
                                 ','.join(map(str, extra)) or '-', str(int(k in full)),
                                 str(int(k in clean)), status]))
    summary = (f'{len(grids)} Web maps, {len(gates)} gates, {len(same)} versions match, '
               f'{len(full)} round trips, {len(clean)} after isolation, '
               f'{len(zones)} published with {sum(len(z["portals"]) for z in zones.values())} gates')
    return {HERE.parent / 'internal/maps/atlas.json':
            json.dumps(dict(version=2, zones=zones), separators=(',', ':'))+'\n',
            HERE / 'maps.tsv': '\n'.join(ledger)+'\n'}, summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    outputs, result = build()
    for path, data in outputs.items():
        if args.write:
            path.write_text(data)
        check(path.read_text() == data, f'{path}: stale publication')
    print(result)
