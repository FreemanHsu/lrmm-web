"""Produce the five S8.3 campaign chapters without changing a running release."""
import argparse
import base64
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0,str(ROOT))
from server.acceptance.s8c.coverage import check, unique, BLOCKED
from server.world.publish import neighbors

CONTENT = ROOT/'server/content'
BATCHES = ROOT/'server/acceptance/v010/inventory/batches.json'
TARGET = ROOT/'var/v010/campaign.json'
S0 = ROOT/'research/s0/c'
MATERIALS = {
    5405:'皮革能包住锋利的灯耳。取自牧场和农场的普通怪物，也能交给工匠。',
    5407:'制造滑钩的铁矿石，在河谷与内地农场都能采到。',
    5401:'压住树铃的垂锤原料。远古森林和勇气试炼场都有出产。',
    5402:'能把人影映得分明的蓝宝石。试炼者也用它打磨护腕。',
    5403:'穿透风雪的红宝石。雪原向导与希南的拓印师都在收集。',
    5406:'能将光分成几束的紫水晶，在希南遗址及四系地城寻找。',
    5400:'照亮地下航线的月亮碎片，在鲁那特五层和三城废墟均能找到。',
    5415:'收集月光与印泥的试管。废墟、岛屿、地下石洞都有存货。',
    5416:'长颈瓶能留住风声，天空之城各层及狂风地牢均有出产。',
    5414:'在云影中变轻的黑色蛋，天城钟表师用它校正摆锤。',
}
# Keep targets on the station side of the wall in 204.
RELOCATE = {('204',652):[225,48], ('204',301):[225,53], ('204',383):[226,58]}
RESERVED = {(int(k.split('+')[0]),int(k.split('+')[1])) for k in BLOCKED} | {(193,197)}


def load(path):
    return json.loads(path.read_bytes(),object_pairs_hook=unique)


def csv_rows(path, delim=','):
    with path.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f,delimiter=delim))


def seed():
    # The S9-A canary remains authoritative even after the full extension is installed.
    obj = load(CONTENT/'extension.json')
    pack = dict(format=obj['format'],base=obj['base'],recipes=[])
    for section,key,n in [('items','id',376),('pets','id',5),('spawns','kind',5),('quests','id',401)]:
        pack[section] = [r for r in obj[section] if r[key]==n]
        check(len(pack[section])==1,section+' missing S9-A canary')
    return pack


def xp(level,category,threshold):
    if level==200:
        return 0
    unit = max(1,(threshold[level]-threshold.get(level-1,0))//(2*(18+level//5)))
    return unit*{'main':4,'side':3,'bounty':1,'challenge':8}[category]


def make_quests(pack, plans):
    thresholds = {int(r['Lv']):int(r['LvUpExp']) for r in csv_rows(S0/'LvUserInfo.csv')}
    pets = {p['id']:p for p in pack['pets']}
    names = {i['id']:i['name'] for i in pack['items']}
    locations = {z['map']:(b['hub'],z['station']) for b in plans for z in b['zones']}
    for row in csv_rows(HERE/'quests.tsv','\t'):
        target,reward = row['target'],row['reward']
        zone,category,level = row['map'],row['category'],int(row['level'])
        hub,cell = locations[zone]
        q = dict(id=int(row['id']),title=row['title'],npc=row['npc'],map=zone,cell=cell,level=level,
                 category=category,repeat=category=='bounty',dialog=row['dialog'],xp=xp(level,category,thresholds))
        if int(row['previous']):
            q['previous'] = int(row['previous'])
        if reward.startswith('P'):
            q['core'] = int(reward[1:])
        elif reward.startswith('T'):
            q['title_reward'] = reward[1:]
        else:
            check(reward=='-',reward)
        local = [s for s in pack['spawns'] if s['map']==zone]
        def position(s):
            x,y = s['cell']
            return f"{pets[s['kind']]['name']} ({x},{y})"
        if target.startswith('M'):
            needs = [list(map(int,t.split('*'))) for t in target[1:].split(',')]
            q['needs'] = needs
            hints = []
            for kind,count in needs:
                sources = [s for s in local if not s.get('boss') and any(k==kind for k,_ in s['drops'])]
                supplier = min(sources,key=lambda s:pets[s['kind']]['level'])
                hints.append(f"{names[kind]}×{count} 找{position(supplier)}")
            hint = '，'.join(hints)+'。带回背包交付。'
        else:
            kind = int(target[1:].split('*')[0])
            site, = [s for s in local if s['kind']==kind]
            if target.startswith('B'):
                q['boss'] = kind
                hint = f"接取后参与击败首领{position(site)}，取得分配资格后回站。"
            else:
                check(target.startswith('K'),target)
                q.update(kill=kind,kills=int(target.split('*')[1]))
                hint = f"接取后在本图击败{position(site)} ×{q['kills']}，取得分配资格后回站。"
        trip = f'057→{hub}' if hub!='057' else hub
        q['route'] = f"{trip}→{zone}，站点 ({cell[0]},{cell[1]})。{hint}"
        pack['quests'].append(q)


def make(plans):
    pack = seed()
    items = unique((int(r['idx']),r) for r in csv_rows(S0/'item.csv'))
    mobs = unique((int(r['type']),r) for r in csv_rows(S0/'monster.csv'))
    for idx,b in enumerate(plans):
        mats = [k for k in b['materials'] if k!=376]
        for k in mats:
            item = items[k]
            check(item['status']=='verified' and item['type']=='54' and int(item['maxCnt'])>=1,k)
            pack['items'].append(dict(id=k,name=item['name'],limit=min(99,int(item['maxCnt'])),
                                      sell=1+idx,description=MATERIALS[k]))
        for z in b['zones']:
            zone = z['map']
            for i,(k,x,y) in enumerate(z['spawns']):
                row = mobs[k]
                check(row['status']=='verified',k)
                pack['pets'].append(dict(id=k,name=row['name'].strip(),race=int(row['race']),
                                         level=int(row['start_base_level']),core=True))
                boss = k in b['bosses']
                # Use explicit, visible material IDs. The Go combat table adds common loot.
                drops = [[mats[i%2],100 if boss else 40]]
                if k in (245,256):
                    drops.append([376,35])
                pack['spawns'].append(dict(map=zone,layer=254,cell=RELOCATE.get((zone,k),[x,y]),
                                           kind=k,boss=boss,drops=drops))
        for a,d,k,ga,gb in b['recipes']:
            fee = 10*int(mobs[k]['start_base_level'])+50*(ga+gb)
            pack['recipes'].append([a,d,k,ga,gb,fee])
    make_quests(pack,plans)
    return pack


def reachable(zone):
    raw = base64.b64decode(zone['ground'],validate=True)
    x,y = zone['stop']['cell']
    origin = x*256+y
    check(raw[origin//8] & (1<<(origin%8)),'blocked station')
    queue = [origin]
    distance = {origin:0}
    for i in queue:
        for j in neighbors(i):
            if j not in distance and raw[j//8] & (1<<(j%8)):
                distance[j] = distance[i]+1
                queue.append(j)
    return {divmod(i,256):cost for i,cost in distance.items()}


def check_recipes(pack, c, pets, plans):
    raw = unique(((int(r['mainnum']),int(r['subnum'])),
                  [int(r[k]) for k in ('result','maingrade','subgrade')])
                 for r in csv_rows(S0/'mix.csv') if r['status']=='verified')
    known = {int(k):v[1] for k,v in c['companions']['pets'].items()}
    known.update({k:p['level'] for k,p in pets.items()})
    old = c['companions']['recipes']
    directed = unique(((a,b),(result,ga,gb,fee)) for a,b,result,ga,gb,fee in old+pack['recipes'])
    check(len(directed)==120 and not RESERVED & directed.keys(),'conflicting recipe')
    flat = [r for b in plans for r in b['recipes']]
    check([v[:5] for v in pack['recipes']]==flat,'changed recipe direction')
    supply = {int(k) for k in c['companions']['cores']}
    supply.update(s['kind'] for s in pack['spawns'] if pets[s['kind']]['core'])
    prev = -1
    while len(supply)!=prev:
        prev = len(supply)
        for (a,b),(result,*_) in directed.items():
            if {a,b}<=supply:
                supply.add(result)
    check(supply==known.keys(),'unobtainable pet')
    for (a,b),(r,ga,gb,fee) in directed.items():
        check(raw.get((a,b))==[r,ga,gb] and 0<fee<=1000000 and min(ga,gb)>=0,(a,b))
        check(max(known[a]+2*ga,known[b]+2*gb,known[r])<=200,(a,b,'grade'))
        if a==b:
            check(a in c['companions']['cores'] or str(a) in c['companions']['cores'] or
                  pets.get(a,{}).get('core'),'two repeatable instances needed')
    return len(supply)


def verify(pack,plans,atlas):
    base = load(CONTENT/'v07.json')
    c,world = base['catalog'],atlas['zones']
    check(pack['format']==2 and pack['base']==base['id'],'revision')
    expected = seed()
    for key in ('items','pets','spawns','quests'):
        check(pack[key][0]==expected[key][0],key+' changed S9-A')
    zones = {z['map'] for b in plans for z in b['zones']}
    pets = unique((p['id'],p) for p in pack['pets'])
    items = unique((p['id'],p) for p in pack['items'])
    check(items.keys()=={k for b in plans for k in b['materials']} and
          not items.keys() & set(map(int,c['market']['items'])),'material keys')
    check(len(pets)==168 and all(0<=p['race']<=7 and 1<=p['level']<=200 for p in pets.values()),'species')
    old_wild = {e['Kind'] for e in c['encounters']} | set(map(int,c['companions']['pets']))
    check(not old_wild & pets.keys(),'existing species')
    expected_ids = {k for b in plans for z in b['zones']+b['existing_zones'] for k,*_ in z['spawns']}
    check(pets.keys()==expected_ids,'species keys')
    supply = check_recipes(pack,c,pets,plans)
    spawns = unique((s['kind'],s) for s in pack['spawns'])
    check(spawns.keys()==pets.keys(),'missing species source')
    check({k for k,s in spawns.items() if s.get('boss')}=={k for b in plans for k in b['bosses']},'boss list')
    distances = {z:reachable(world[z]) for z in zones}
    paths = {}
    material_sites = defaultdict(set)
    cells = set()
    for s in spawns.values():
        z,cell,k = s['map'],tuple(s['cell']),s['kind']
        check((z,cell) not in cells,'duplicate spawn cell')
        cells.add((z,cell))
        if z!='003':
            check(s['layer']==254 and z in zones and cell in distances[z],(z,cell))
            check(max(abs(a-b) for a,b in zip(cell,world[z]['stop']['cell']))>=9,'unsafe station')
            paths[k] = distances[z][cell]
            check(paths[k]<=45,(z,k,'detour'))
        check(s['drops'] and len({d[0] for d in s['drops']})==len(s['drops']),k)
        for item,pct in s['drops']:
            check(item in items and items[item]['name'] and 1<=pct<=100,('invalid drop',item))
            if not s.get('boss'):
                material_sites[item].add(z)
    check(all(len(material_sites[k])>=2 for k in items),'single source material')
    check({s['map'] for s in spawns.values() if not s.get('boss')}==zones|{'003'},'empty map')
    quests = unique((q['id'],q) for q in pack['quests'])
    check(list(quests)==[k for b in plans for k in b['quests']],'quest order')
    check(len({q['title'] for q in quests.values()})==len(quests),'duplicate title')
    done = {0:0}
    used = set()
    for n,q in quests.items():
        zone,level = q['map'],q['level']
        prev = q.get('previous',0)
        check(prev in done and done[prev]<=level and 1<=level<=200,(n,'prerequisite'))
        check(0<=q['xp']<=10**15 and all(q[k] for k in ('npc','title','dialog','route')),n)
        check(sum(bool(q.get(t)) for t in ('boss','kill','needs'))==1,(n,'goal'))
        check(not q.get('core') or q['core'] in pets,n)
        if n!=401:
            check(zone in zones and tuple(q['cell']) in distances[zone],(n,'NPC'))
            check(q['category'] in {'main','side','challenge','bounty'} and
                  (q['category']=='bounty')==q['repeat'] and (q['category']=='challenge')==bool(q.get('boss')),n)
            check(not q['repeat'] or (q.get('kill') and not any(q.get(key) for key in
                  ('core','item','title_reward','previous'))),n)
        if q.get('kill') or q.get('boss'):
            k = q.get('kill') or q['boss']
            check(k in spawns and spawns[k]['map']==zone and bool(spawns[k].get('boss'))==bool(q.get('boss')),
                  (n,'wrong target'))
            check(1<=q.get('kills',1)<=10 and pets[k]['level']<=level+2,(n,'target cap'))
        for item,qty in q.get('needs',[]):
            check(item in items and 1<=qty<=items[item]['limit'],(n,'carry'))
            check(n==401 or zone in material_sites[item],(n,'no local ordinary source'))
            used.add(item)
        done[n] = level
    check(used==items.keys(),'unused materials')
    check({q['map'] for q in quests.values()}==zones|{'057'},'unserved map')
    return dict(pets=supply,recipes=120,materials={k:sorted(v) for k,v in material_sites.items()},
                quests=dict(Counter(q.get('category','legacy') for q in quests.values())),
                longest_spawn_walk=max(paths.values()),spawns=len(spawns),bosses=sum(bool(s.get('boss')) for s in spawns.values()))


def inputs():
    manifest = load(HERE.parent/'manifest.json')
    staged = TARGET.parent/'expanded-atlas.json'
    atlas = staged if staged.exists() else ROOT/'server/internal/maps/atlas.json'
    check(hashlib.sha256(atlas.read_bytes()).hexdigest()==manifest['atlas'],'need approved expanded atlas')
    return load(BATCHES),load(atlas)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    args = p.parse_args()
    plans,atlas = inputs()
    pack = make(plans)
    report = verify(pack,plans,atlas)
    body = '{\n  "format": 2,\n  "base": "'+pack['base']+'",\n'
    sections = []
    for key in ('items','pets','spawns','recipes','quests'):
        rows = ',\n    '.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in pack[key])
        sections.append(f'  "{key}": [\n    '+rows+'\n  ]')
    body += ',\n'.join(sections)+'\n}\n'
    check(json.loads(body)==pack,'JSON round trip')
    report['sha256'] = hashlib.sha256(body.encode()).hexdigest()
    summary = HERE/'summary.json'
    if args.write:
        check(TARGET.resolve()==TARGET,'unsafe output')
        TARGET.parent.mkdir(parents=True,exist_ok=True)
        TARGET.write_text(body)
        summary.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    else:
        check(TARGET.read_text()==body,'campaign changed')
        check(load(summary)==json.loads(json.dumps(report)),'summary changed')
    print(report['sha256'],report['quests'],report['spawns'],'spawns')


if __name__=='__main__':
    main()
