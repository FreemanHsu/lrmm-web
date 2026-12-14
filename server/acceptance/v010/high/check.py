"""Read-only, offline content and complete sample checks. Never starts a client."""
import argparse
import base64
from collections import Counter, deque
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from server.acceptance.v010.high.routes import ROOT, NEW, OLD, routes


def read(path):
    return json.loads(path.read_bytes())


def reachable(z, origin, dest):
    cells = base64.b64decode(z['ground'])
    def free(x,y):
        return 0<=x<256 and 0<=y<256 and cells[32*x+y//8] & (1<<(y%8))
    assert free(*origin) and free(*dest)
    seen = {origin}
    queue = deque([origin])
    while queue:
        x,y = queue.popleft()
        if (x,y)==dest:
            return True
        for step in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if step not in seen and free(*step):
                seen.add(step)
                queue.append(step)
    return False


def plan(atlas, content):
    zones = atlas['zones']
    tasks = routes()
    for n,q in tasks.items():
        z = zones[q['zone']]
        assert reachable(z,q['cell'],q['home']),n
        if n<400:
            continue
        assert tuple(z['stop']['cell'])==q['cell']
        assert q['zone'] in zones[q['hub']]['travel'] and q['hub'] in z['travel']
        if q['hub']!='057':
            assert q['hub'] in zones['057']['travel'] and '057' in zones[q['hub']]['travel']
        quest, = [r for r in content['quests'] if r['id']==n]
        assert quest['map']==q['zone'] and tuple(quest['cell'])==q['cell']
        assert quest['npc']==q['npc'] and quest['title']==q['title']
        assert quest['level']==q['level'] and quest['xp']>0 and quest.get('core',0)==q['core']
        assert quest.get('repeat',False)==q['repeat']
        assert quest['boss' if q['boss'] else 'kill']==q['kind'] and quest.get('kills',1)==q['count']
        spawn, = [r for r in content['spawns'] if r['kind']==q['kind'] and r['map']==q['zone']]
        assert tuple(spawn['cell'])==q['home'] and spawn['boss']==q['boss'] and spawn['layer']==254
    return dict(new=sum(len(v) for v in NEW.values()), bosses=sum(q['boss'] for q in tasks.values()),
                planned_kills=sum(q['count'] for q in tasks.values()))


def verify(folder):
    data = read(folder/'report.json')
    assert data['origin']=='http://[::1]:18972' and data['timed'] is False
    assert data['mode'] in ('high','early')
    high = data['mode']=='high'
    assert data['synthetic_levels']==high
    samples = data['samples']
    assert len(samples)==data['logins']>0
    assert len({s['band'] for s in samples})==len(samples)
    tasks = routes()
    for s in samples:
        b = s['band']
        assert b in OLD if high else b=='early'
        bands = [b] if high else [1,2]
        expected = ([OLD[b][0]] if high else [])+[r[2] for i in bands for r in NEW[i]]
        assert s['quests']==expected
        events = [json.loads(row) for row in (folder/f'band-{b}.jsonl').read_text().splitlines()]
        assert events[0]['action']==('fixture' if high else 'fresh')
        assert events[-1]['action']=='return' and events[-1]['zone']=='057'
        assert all(x['seconds']<=y['seconds'] for x,y in zip(events,events[1:]))
        assert s['level']==events[-1]['level']
        if high:
            assert s['fixture_level']=={3:70,4:125,5:180}[b]
            assert [e['action'] for e in events].count('equip_from_boss')==1
            if b==4:
                assert [e['kind'] for e in events if e['action']=='reward_pet']==[294]
        else:
            assert s['initial_level']==1 and s['level']>=27
            assert [e['stage'] for e in events if e['action']=='ready']==[1,2]
        rendered = [e['zone'] for e in events if e['action']=='render' and e['atlases']]
        assert rendered==[tasks[n]['zone'] for n in expected if n>=400]
        kills, accepted, completed = [], [], []
        for e in events:
            action = e['action']
            if action not in ('accept','kill','delivery'):
                continue
            n = e['quest']
            q = tasks[n]
            assert n in expected and e['zone']==q['zone']
            if action=='accept':
                assert accepted==completed and e['state']==1
                accepted.append(n)
            else:
                assert accepted[-1]==n and n not in completed
                if action=='delivery':
                    assert e['xp']>0 and e['core']==q['core']
                    assert q['repeat'] or e['state']==2
                    completed.append(n)
                else:
                    assert e['render'] and e['kind']==q['kind'] and e['boss']==q['boss']
                    assert e['xp']>0 and e['gp']>0
                    kills.append(e['zone']+'-'+e['instance'])
        assert len(set(kills))==len(kills) and kills==s['kills']
        assert accepted==completed==expected
        assert Counter(e['quest'] for e in events if e['action']=='kill')==Counter({n:tasks[n]['count'] for n in expected})
    return dict(mode=data['mode'], bands=[s['band'] for s in samples],
                kills=sum(len(s['kills']) for s in samples))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser = argparse.ArgumentParser()
    parser.add_argument('--draft', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    if args.report:
        result = verify(args.report)
    elif args.draft:
        result = plan(read(ROOT/'var/v010/expanded-atlas.json'),read(ROOT/'var/v010/campaign.json'))
    else:
        result = plan(read(ROOT/'server/internal/maps/atlas.json'),read(ROOT/'server/content/extension.json'))
    print(json.dumps(result))
