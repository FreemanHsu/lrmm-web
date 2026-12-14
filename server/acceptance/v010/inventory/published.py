"""Prove published sources and uses independently of historical web evidence."""
import argparse
from collections import Counter, defaultdict
import csv, json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT))
from server.acceptance.v010.inventory.audit import read, baseline, source_tables, old, KINDS, MINIMUM

def reach(graph):
    seen={'057'}
    while True:
        more={other for z in seen for other in graph[z]}-seen
        if not more:
            return seen
        seen.update(more)


def proof(path):
    data=read(path)
    c=data['catalog']
    assert old.canonical(c)==data['id']
    tables=source_tables()
    _,base,_=baseline(tables)
    entries=[]
    def add(group,key,name,source,use):
        key=str(key)
        assert name and source and use
        entries.append([group,key,str(name),'v0.9' if key in base[group] else 'v0.10',source,use])
    zones={r['map']:r['label'] for r in c['maps']}
    assert len(zones)==len(c['maps'])
    edges,back=defaultdict(set),defaultdict(set)
    sites=defaultdict(set)
    foes=defaultdict(set)
    bosses={}
    sources,uses=defaultdict(set),defaultdict(set)
    for e in c['encounters']:
        z,k=e['Zone'],e['Kind']
        assert z in zones and e['HP']>0 and e['XP']>0
        foes[z].add(k)
        sites[k].add(z)
        if e['Boss']:
            bosses[k]=z
        for item,odds in e['Drops'] or []:
            assert 0<odds<=100
            sources[item].add(f'{z}/{k}')
    market=c['market']
    sell={row[1] for row in market['npcs'].values()}
    for z in zones:
        prefix='' if z=='057' else 'maps/'+z+'/'
        assert all(prefix+n in c['resources'] for n in ('ground-atlas.png','objects-atlas.png','world-data.js')),z
        edges[z].update(t['to'] for t in c['gates'].get(z) or [])
        edges[z].update(t['map'] for t in c['travel'].get(z) or [])
        for dest in edges[z]:
            back[dest].add(z)
    assert reach(edges)==reach(back)==set(zones)
    for z,name in zones.items():
        purpose=[]
        if z in sell: purpose.append('补给')
        if foes[z]: purpose.append(f'战斗 {len(foes[z])} 种')
        if c['travel'].get(z): purpose.append('换乘')
        assert purpose,z
        add('maps',z,name,'、'.join(sorted(back[z])),'、'.join(purpose))
    book=c['companions']
    wild=set(map(int,book['cores']))
    assert wild<=sites.keys()
    actors={int(k):a for k,a in book['pets'].items()}
    obtain={k:'核心 '+','.join(sorted(sites[k])) for k in wild}
    for k in bosses:
        add('bosses',k,actors[k][0],bosses[k],'首领战')
    source=defaultdict(list)
    for r in tables['mix']:
        source[r['key']].append(tuple(map(int,[r['name'],r['main_grade'],r['sub_grade']])))
    pending=list(book['recipes'])
    while pending:
        count=len(pending)
        for row in pending.copy():
            a,b,k,x,y,fee=row
            key=f'{a}+{b}'
            assert source[key]==[(k,x,y)] and 0<fee and a in actors and b in actors and k in actors,key
            assert max(actors[a][1]+2*x,actors[b][1]+2*y)<=200
            if a in obtain and b in obtain:
                add('mix',key,actors[k][0],f'双亲 {a}、{b}',f'{k} / {fee} GP')
                obtain.setdefault(k,'合成 '+key)
                pending.remove(row)
        assert len(pending)<count,'unseeded recipe cycle'
    assert set(obtain)==set(actors) and set(sites)<=set(actors)
    for k,info in actors.items():
        add('monsters',k,info[0],obtain[k],'出战培养'+('、野外战斗' if k in sites else ''))
    for r in market['shelves']:
        assert int(r['price'])>0
        sources[r['kind']].add('商店')
    for k in (5911,5912,5913,5914,5905):
        sources[k].add('新手装备')
    for q in c['quests']:
        qid=q['id']
        zone=q['map']
        assert zone in zones and all(not k or k in foes[zone] for k in (q['kill'],q['boss']))
        if q['item']: sources[q['item']].add('任务 '+str(qid))
        if q['core']: assert q['core'] in obtain
        for step in q['materials']:
            for k,n in step:
                assert n>0
                uses[k].add('任务 '+str(qid))
        add('quests',qid,q['title'],zone+' '+q['npc'],q['category'])
    for key,g in market['gear'].items():
        assert g['id']==int(key) and g['fee']>0 and g['needs']
        sources[int(key)].add('制作')
        for k,n in g['needs']:
            assert n>0 and sources[k]
            uses[k].add('制作')
    for key,steps in market['enhancement']['steps'].items():
        assert market['items'][key]['part'] and [p['next'] for p in steps]==list(range(1,11))
        for p in steps:
            for k,n in p['needs']:
                assert n>0 and sources[k]
                uses[k].add('强化')
    for k,label in [(434,'复活宠物'),(1330,'宠物穿戴'),(4417,'工会认证凭据')]:
        uses[k].add(label)
    for key,d in market['items'].items():
        k=int(key)
        if d['part']: uses[k].add('穿戴 '+d['part'])
        if d['usable']: uses[k].add('直接使用')
        assert sources[k] and uses[k],(k,sources[k],uses[k])
        add('items',key,d['name'],'、'.join(sorted(sources[k])),'、'.join(sorted(uses[k])))
    for r in c['skills']:
        assert r['Cooldown']>0
        add('skills',r['Key'],r['Name'],'学习','主动施放')
    counts=Counter(r[0] for r in entries)
    assert len({tuple(r[:2]) for r in entries})==len(entries)
    assert all(counts[k]-(k=='items')>=MINIMUM[k] for k in KINDS)
    assert all(base[k]<={r[1] for r in entries if r[0]==k} for k in KINDS)
    return data['id'],sorted(entries)


if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--catalog',type=Path,default=ROOT/'server/content/v010.json')
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    digest,rows=proof(args.catalog)
    if args.out:
        with args.out.open('x',encoding='utf-8') as f:
            writer=csv.writer(f,delimiter='\t',lineterminator='\n')
            writer.writerow(['group','key','name','since','source','use'])
            writer.writerows(rows)
    print(digest,Counter(r[0] for r in rows),Counter(r[0] for r in rows if r[3]=='v0.10'))
