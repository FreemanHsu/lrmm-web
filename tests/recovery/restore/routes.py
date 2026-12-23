"""S8-E cross-checks against the published atlas, spawns and visible quest controls."""
import csv
import json
import re
from pathlib import Path

from tests.e2e.campaign.maps import ZONES, walk


QUESTS = {
    1:'057 89,108', 2:'017 33,134', 104:'017 33,138', 105:'014 149,220',
    106:'002 128,227', 138:'057 93,108', 139:'057 93,108',
    201:'052 151,25', 202:'033 168,225', 203:'031 32,93', 204:'035 218,127',
    205:'072 98,164', 206:'075 27,116', 207:'091 135,130', 208:'094 59,53',
    209:'245 116,112', 301:'085 147,29', 302:'087 104,83', 303:'035 218,127',
    304:'075 27,116', 305:'114 31,200', 306:'094 59,53', 307:'245 116,112',
}
PACK = json.loads((Path(__file__).resolve().parents[3]/'server'/'content/v010.json').read_bytes())
for q in PACK['catalog']['quests']:
    if q['id']>=400:
        QUESTS[q['id']]=q['map']+' '+','.join(map(str,q['cell']))
GROUP = ('023', 35, 171, 197)
HUNTS = [('025',162,222,101), ('014',154,219,203), ('002',133,226,214),
         ('002',220,84,29), ('025',152,215,129)]
CHAPTER = ('052',141,35,259)


def check():
    published = Path(__file__).resolve().parents[3]/'server'/'internal/combat'
    arrivals = {k:set() for k in ZONES}
    exits = 0
    for zone, z in ZONES.items():
        if 'stop' in z:
            walk(zone, *z['stop']['cell'])
            arrivals[zone].add(z['stop']['layer'])
        for gate in z['portals'] or ():
            exits += 1
            dest, point = gate['to'], gate['arrival']
            assert point['map'] == dest and str(point['layer']) in ZONES[dest]['layers']
            walk(dest, *point['cell'])
            arrivals[dest].add(point['layer'])
    sites = {}
    def register(zone, layer, x, y, kind):
        walk(zone, x, y)
        assert layer in arrivals[zone] and (zone,x,y) not in sites, (zone,layer,x,y)
        sites[zone,x,y] = kind

    for zone, layer, x, y, kind in re.findall(
            r'\{"(\d{3})", (\d+), \[2\]int\{(\d+), (\d+)\}, (\d+),',
            (published/'catalog.go').read_text()):
        register(zone, int(layer), int(x), int(y), int(kind))
    assert len(sites) == 21
    bosses = set()
    with (published/'hunts.tsv').open() as f:
        for row in csv.DictReader(f, delimiter='\t'):
            zone = row['map']
            register(zone, int(row['layer']), *map(int,row['home'].split(',')), int(row['kind']))
            walk(zone, *map(int,row['anchor'].split(',')))
            if row['boss'] == 'true':
                bosses.add(zone+' '+row['anchor'])
    assert bosses == {v for k,v in QUESTS.items() if 300<k<400}
    for r in PACK["catalog"]["encounters"][102:]:
        register(r["Zone"],r["Layer"],*r["Cell"],r["Kind"])
    for point in QUESTS.values():
        zone, cell = point.split()
        walk(zone, *map(int,cell.split(',')))
    for zone,x,y,kind in [GROUP, *HUNTS, CHAPTER, ('017',37,136,53),('023',34,173,193)]:
        walk(zone,x,y)
        assert any(k == zone and max(abs(i-x),abs(j-y)) <= 2 and species == kind
                   for (k,i,j),species in sites.items()), (zone,x,y,kind)
    assert (len(ZONES),exits,len(sites),len(QUESTS)) == tuple(PACK["counts"][k] for k in ("maps","gates","encounters","quests"))
    return dict(maps=len(ZONES), exits=exits, sites=len(sites), quests=len(QUESTS))


def visible(g, common):
    keys = []
    for p, special in zip(g.contexts, ('cleave','siphon','pierce'), strict=True):
        rows = p.locator('#quest-list option').evaluate_all(
            'opts=>opts.map(o=>[o.value,o.dataset.map+" "+o.dataset.cell])')
        assert len(rows)==len(QUESTS) and {int(n):point for n,point in rows} == QUESTS
        options = p.locator('#skill-list option').evaluate_all('opts=>opts.map(o=>o.value)')
        assert len(options)==9 and set(options)==set(common)|{special}
        keys.append(special)
    g.mark('published controls', careers=keys, **check())
