"""Reviewed ordinary routes. Every ID is checked against the source tables offline."""
from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parents[4]
# S8-B account index, slot. Ordinary first two bands never select a fixture.
SAMPLES = {3:(1,0), 4:(2,0), 5:(0,1)}
# quest, map, NPC, target, home. First three legacy bounties are independent.
OLD = {
    3:(301,'085',(147,29),265,(138,39)),
    4:(303,'035',(218,127),287,(208,123)),
    5:(305,'114',(31,200),418,(41,202)),
}
# hub, zone, quest, target, number, core reward
NEW = {
    1:[('130','001',403,125,3,177)],
    2:[('057','096',504,238,3,238)],
    3:[('111','117',604,672,3,0)],
    4:[('091','095',702,352,4,0),('091','177',706,294,4,294)],
    5:[('244','103',802,330,5,0),('244','104',804,363,4,0),
       ('244','107',808,1905,5,0),('244','108',810,1912,1,0)],
}


def table(path):
    with (ROOT/path).open() as f:
        return list(csv.DictReader(f, delimiter='\t'))


def routes():
    batches = json.loads((ROOT/'server/acceptance/v010/inventory/batches.json').read_text())
    quests = {int(q['id']):q for q in table('server/world/v010/campaign/quests.tsv')}
    encounters = {r['map']:r for r in table('server/internal/combat/hunts.tsv') if r['boss']=='true'}
    result = {}
    for band, rows in NEW.items():
        batch = batches[band-1]
        visited = set()
        for hub,zone,n,k,count,core in rows:
            assert hub == batch['hub']
            sample, = [z for z in batch['zones'] if z['map']==zone]
            home, = [(x,y) for kind,x,y in sample['spawns'] if kind==k]
            q = quests[n]
            assert q['map']==zone and int(q['previous']) in {0,*visited}
            boss = k in batch['bosses']
            assert q['target'] == (f'B{k}' if boss else f'K{k}*{count}')
            assert not core or q['reward']==f'P{core}'
            assert n not in result
            result[n] = dict(zone=zone, npc=q['npc'], title=q['title'], level=int(q['level']),
                             cell=tuple(sample['station']), kind=k, count=count, home=home,
                             hub=hub, core=core, boss=boss, repeat=q['category']=='bounty')
            visited.add(n)
    for n,zone,cell,k,home in OLD.values():
        row = encounters[zone]
        assert int(row['kind'])==k and row['anchor']==','.join(map(str,cell))
        assert row['home']==','.join(map(str,home))
        result[n] = dict(zone=zone, title='讨伐·'+row['name'], cell=cell, kind=k, count=1,
                         home=home, core=0, boss=True, repeat=False)
    return result
