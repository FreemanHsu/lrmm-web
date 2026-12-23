"""Ordinary UI itinerary. Importing this module only checks published data.

Each (action, map, x, y) is one player command and the expected final cell.
Navigate via the walking menu, travel via the station menu, move on the map.
The browser driver must wait for the visible rendered destination after each
step. These static checks alone provide no evidence of a browser visit.
"""
import base64
import json
from pathlib import Path

ZONES = json.loads((Path(__file__).resolve().parents[3] / 'server/internal/maps/atlas.json').read_bytes())['zones']


def walk(zone, x, y):
    ground = base64.b64decode(ZONES[zone]['ground'])
    assert 0 <= x < 256 and 0 <= y < 256 and ground[x*32+y//8] & (1 << (y % 8)), (zone, x, y)
    return 'move', zone, x, y


def station(zone):
    return walk(zone, *ZONES[zone]['stop']['cell'])


def sail(origin, dest):
    assert dest in ZONES[origin]['travel'] and origin in ZONES[dest]['travel']
    return 'travel', dest, *ZONES[dest]['stop']['cell']


def legs(route):
    ids = route.split()
    for src, dst in zip(ids, ids[1:]):
        # Motion.Navigate resolves parallel gates in published order.
        gate = next(p for p in ZONES[src]['portals'] if p['to'] == dst)
        assert gate['arrival']['map'] == dst
        x, y = gate['arrival']['cell']
        walk(dst, x, y)
        yield 'navigate', dst, x, y


ROUTES = {
    'main': [
        *legs('057 160 161 017 059 023 014 025 063 015 021 033 031'),
        walk('031', 58, 122), walk('031', 38, 150),
        *legs('031 067 031 033 131 033 035 036 038'),
        walk('038', 111, 68),
        *legs('038 060 081 082 083 084 085 086 087 086 085 084 083 082 081 060 066 050 052 002 006 003 057'),
        station('057'),
    ],
    'islands': [
        station('057'), sail('057', '111'),
        *legs('111 112 111 113 114 113 111'),
        station('111'), sail('111', '057'),
    ],
    'starter': [
        station('057'), sail('057', '130'), walk('130', 134, 151),
        station('130'), sail('130', '057'),
    ],
}


def check():
    seen = {'057'}
    for steps in ROUTES.values():
        current = '057'
        for action, dest, x, y in steps:
            if action == 'navigate':
                assert ('navigate', dest, x, y) == next(legs(current + ' ' + dest))
            elif action == 'travel':
                assert (action, dest, x, y) == sail(current, dest)
            else:
                assert action == 'move' and dest == current
            walk(dest, x, y)
            current = dest
            seen.add(dest)
        assert current == '057'
    assert len(seen) == 37 and seen <= ZONES.keys(), seen ^ ZONES.keys()


check()
