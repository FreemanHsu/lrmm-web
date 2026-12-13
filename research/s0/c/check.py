"""Independent, image-free consistency checks for the S0-C checked-in projections."""
import csv
import json
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
def rows(n):
    with (HERE/(n+'.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def main():
    data={}
    for line in rows('coverage'):
        name=line['category']
        assert name not in data
        items=data[name]=rows(name)
        counts=Counter(r['status'] for r in items)
        assert len(items)==int(line['total'])==len(set(r['id'] for r in items))
        assert all(int(line[k])==counts[k] for k in ('verified','partial','unknown','excluded'))
        assert all(r['source'] for r in items)
    assert set(data)=={p.stem for p in HERE.glob('*.csv') if p.stem!='coverage'}
    records=Counter()
    for t in data['tables']:
        if t['status']=='excluded':
            assert t['id'] in ('temp','ZoneServerMessage')
            continue
        name=t['id'][2:]
        items=data.get('gates' if name=='gate' else name,[])
        assert len(items)==int(t['active'])==int(t['decoded'])==int(t['blocks']) and int(t['deleted'])==0
        offsets=[int(r['source'].split('@')[-1]) for r in items]
        assert offsets==sorted(set(offsets)) and (not offsets or offsets[0]==0 and offsets[-1]<int(t['size']))
        records.update(r['status'] for r in items)
    assert records=={'verified':19778,'partial':710}
    for link in data['references']:
        assert int(link['total'])==sum(int(link[k]) for k in ('zero','resolved','unresolved'))
    zones={int(r['idx']) for r in data['zone']}
    assert len(zones)==201 and zones=={int(r['id']) for r in data['maps'] if int(r['configured'])}
    gates=data['gates']
    assert all(int(r['origin']) in zones and int(r['destination']) in zones for r in gates)
    seen={57}
    for _ in zones:
        seen.update(int(r['destination']) for r in gates if int(r['origin']) in seen)
    assert len(seen)==32 and seen=={int(r['id']) for r in data['maps'] if int(r['round_trip'])}
    trace=json.loads((HERE/'roundtrip.json').read_text())
    assert set(trace['web_gates'])<={r['id'] for r in gates if r['status']=='verified'}
    assert len(set(trace['web_gates']))==80
    seq=[57,3,6,23,6,3,57]
    last=None
    for i,leg in enumerate(trace['legs']+[{'path':trace['home_path']}]):
        p=leg['path']
        assert all(abs(a-x)+abs(b-y)==1 for (a,b),(x,y) in zip(p,p[1:]))
        if last:
            x,X,y,Y=json.loads(last['arrival_bounds'])
            assert x<=p[0][0]<=X and y<=p[0][1]<=Y
        else:
            assert p[0]==[91,110]
        if i==6:
            assert p[-1]==[91,110]
            break
        assert [leg['origin'],leg['destination']]==seq[i:i+2]
        last,=[r for r in gates if all(int(r[k])==leg[k] for k in ('origin','destination','attr','layer'))]
        assert last['status']=='verified' and p[-1]==leg['pin'] and len(p)==leg['walk_steps']+1
        assert int(last['open_cells'])==leg['open_arrivals']
    assert i==6
    species={r['type'] for r in data['monster']}
    assert all(r[k] in species for r in data['mix'] for k in ('mainnum','subnum','result'))
    assert len({(r['mainnum'],r['subnum']) for r in data['mix']})==717
    assert len({r['idx'] for r in data['item'] if r['name']})==4608
    assert len([r for r in data['item'] if int(r['equip_type'])])==2867
    inventory={int(r['idx']) for r in data['item']}
    missing=Counter(i for r in data['mobitem'] for _,i,_,_ in json.loads(r['drops']) if i and i not in inventory)
    assert missing=={9999:1034,4369:6,4371:6}
    assert {(r['skillIndex'],lv) for r in data['SkillProperty'] for lv in range(1,int(r['maxLevel'])+1)}=={
           (r['skill_index'],int(r['level'])) for r in data['SkillData']}
    print('S0-C offline OK: 20488 records, 228 XMP, 140 gates, 6 legs, 62 relation checks')

if __name__=='__main__':
    main()
