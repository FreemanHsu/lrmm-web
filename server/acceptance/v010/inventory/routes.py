"""Find ordinary shared ground reachable from layer 254, without using legacy gates."""
import argparse
import csv
from collections import deque
import json
from pathlib import Path
import struct

from probe import ROOT, digest, save
from maps import ZONES, ALTERNATES
from server.world.publish import neighbors, center


def ground_rows(data):
    for row in csv.DictReader((ROOT/'research/s0/c/maps.csv').open()):
        zone = row['id']
        if zone not in ZONES + ALTERNATES:
            continue
        path = data/f'map/{zone}.xmp'
        assert digest(path) == row['sha256']
        if row['width'] != '256' or row['height'] != '256':
            yield [zone,0,'-','-']
            continue
        cells = struct.iter_unpack('<BHH', path.read_bytes()[21:21+65536*5])
        walk = {i for i,(f,a,_) in enumerate(cells) if not f & 7 and a < 100}
        bounds = json.loads(row['layers']).get('254', [])
        entries = {x*256+y for l,r,t,b in bounds for x in range(l,r+1) for y in range(t,b+1)} & walk
        best = {}
        while entries:
            first = min(entries)
            pending = deque([first])
            seen = {first}
            while pending:
                i = pending.popleft()
                for j in neighbors(i):
                    if j in walk and j not in seen:
                        pending.append(j)
                        seen.add(j)
            start = center(seen & entries)
            entries -= seen
            if len(seen) > len(best):
                stop, best = start, seen
        if not best:
            yield [zone,0,'-','-']
            continue
        # Pick eight distinct spawn anchors, close but outside the station.
        selected = []
        def distance(i,j):
            return max(abs(i//256-j//256), abs(i%256-j%256))
        for i in sorted(best, key=lambda i:(distance(stop,i),i)):
            if distance(i, stop) < 9 or any(distance(i,j)<5 for j in selected):
                continue
            if not all(j in best for j in neighbors(i)):
                continue
            selected.append(i)
            if len(selected) == 8:
                break
        def point(i):
            return '%d,%d' % divmod(i,256)
        yield [zone,len(best),point(stop),' '.join(map(point,selected))]


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Do not use -O')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('client', type=Path)
    p.add_argument('--write', action='store_true')
    args = p.parse_args()
    save('routes.tsv', 'zone ground station spawns', ground_rows(args.client/'data'), args.write)
