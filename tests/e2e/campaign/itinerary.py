"""S6's 37-map route, distinct from the expanded S7 atlas."""
from tests.e2e.campaign.maps import ROUTES, ZONES

# Pin membership independently: changing the route cannot silently shrink coverage.
MAPS = frozenset(('002 003 006 014 015 017 021 023 025 031 033 035 036 038 050 052 057 '
                  '059 060 063 066 067 081 082 083 084 085 086 087 111 112 113 114 130 '
                  '131 160 161').split())


def validate(atlas, routes):
    assert len(MAPS) == 37 and MAPS == {dest for steps in routes.values() for _, dest, _, _ in steps}
    assert sum(map(len, routes.values())) == 61
    gates = {(zone, index) for zone in MAPS for index, gate in enumerate(atlas[zone]['portals'] or [])
             if gate['to'] in MAPS}
    assert len(gates) == 88
    assert len(gates) == sum(len(atlas[z]['portals'] or []) for z in MAPS)
    return gates


GATES = validate(ZONES, ROUTES)
