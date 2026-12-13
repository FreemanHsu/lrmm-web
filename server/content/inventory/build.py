"""Offline audit of the frozen S0 definitions and v0.3 release. No server imports."""
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
S0 = 'research/s0/'
BASE = 'server/acceptance/s6/'
REVISION = '40c5cf9386ed6f35f76a17eb1a0658d286fa9400'
INPUTS = {}
ITEMS = {178,179,180,354,355,356,357,431,434,1330,4417,4418,5905,5911,5912,5913,5914,5917,8344,8345}
NPC = {57,58,60,84,210,217,220,250,251,263}
QUEST = {1,2,104,105,106,138,139}
LIVE = {'003':[2,85,149,201,252], '006':[216,195], '023':[197,193],
        '017':[53], '014':[203], '002':[214], '025':[101]}
MIX = {(2,85):53, (197,193):137}
ALIASES = {'354':'374','355':'373','1311':'1318'}
BLOCK = {(310,558):[365,365], (287,299):[335,826], (833,303):[831,853]}
NEW_MAPS = {72,73,74,75,91,92,93,94,244,245}
# Negative values designate proposed bosses, not a legacy flag.
PLAN = [
    (1,20, {130:[1,3],160:[4,9],161:[57,121],3:[2,85,149,201,252],17:[53,93],
            23:[197,193,25],6:[216,195,208],14:[203,220],2:[214,29],25:[101,129,165],81:[208]},
     [(2,85),(197,193),(25,121)], [57,59,63], [242,262]),
    (21,50, {25:[229,222],15:[141,185,200],52:[33,259],50:[41,77],21:[105,169,240],
             33:[109,145],38:[260],66:[196,37],82:[212],83:[210],84:[327],85:[-265]},
     [(29,208),(33,259),(41,77),(41,141),(77,169),(185,200),(105,41),(141,41),(165,129),(169,240)],
     [63,60], [244,264]),
    (51,100, {33:[173,211],38:[45,81],31:[264,267,270,333],36:[268,328],131:[277,322,326],
              35:[281,-287],86:[207],87:[-218]},
     [(196,37),(109,145),(211,145),(260,45),(264,270),(268,264),(333,270),(270,268)],
     [60,67], [246,266,248,268,6179,6180]),
    (101,150, {112:[374,419,373,372],113:[422,421,381],114:[385,386,-418]},
     [(386,385)], [111], [6245,6246,6267,6268]),
    (151,200, {112:[863,1301],113:[1909,1911],114:[2034,-2035]}, [], [111], [6278,6279,6300,6301])
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    data = subprocess.check_output(['git', 'show', REVISION + ':' + path], cwd=ROOT)
    INPUTS[path] = sha(data)
    return data.decode('utf-8')


def table(path):
    return list(csv.DictReader(io.StringIO(load(path)), delimiter='\t' if path.endswith('.tsv') else ','))


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def tsv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def indexed(rows, key):
    result = {int(row[key]): row for row in rows}
    require(len(rows) == len(result), 'duplicate key ' + key)
    return result


def verify_assets(manifest, atlas):
    def read(path):
        data = (ROOT / 'web' / path).read_bytes()
        require(sha(data) == manifest[path]['sha256'] and len(data) == manifest[path]['bytes'], path)
        return data

    for zone in atlas.values():
        for path, digest in zone['assets'].items():
            require(sha(read(path)) == digest, path)
    js = read('gameplay-assets.js').decode()
    sprites = json.loads(js.split('=', 1)[1].strip().rstrip(';'))
    verified = {}
    for key, sprite in sprites.items():
        path = sprite['atlas']
        require(path == 'gameplay/' + ALIASES.get(key,key) + '.png' and key.isdigit(), path)
        require(read(path).startswith(b'\x89PNG\r\n\x1a\n'), path)
        require(all(sprite['clips'][f'{a}:{d}']['steps'] for a in range(6) for d in range(8)), path)
        verified[key] = manifest[path]['sha256']
    return {'js': manifest['gameplay-assets.js']['sha256'], 'atlases': verified}


def recipes(rows, monsters):
    by_pair = defaultdict(list)
    for row in rows:
        a,b,c = (int(row[k]) for k in ('mainnum','subnum','result'))
        require({a,b,c} <= monsters.keys(), row['id'])
        by_pair[a,b].append(c)
    conflicts = {k: sorted(v) for k,v in by_pair.items() if len(v) != 1}
    require(conflicts == BLOCK, 'changed mix collisions')
    unique = {k:v[0] for k,v in by_pair.items() if k not in conflicts}
    require(len(unique) == 714 and MIX.items() <= unique.items(), 'mix baseline')
    return unique


def map_proof(atlas, gates):
    walks = load(BASE + 'WALKS.md')
    visits = re.findall(r'^\|(\d{3})\|[^|]+\|(\d+),(\d+)\|(\d+)\|[\d.]+\|(\d+)\|$', walks, re.M)
    entries = {m:([int(x),int(y)],int(layer),int(count)) for m,x,y,layer,count in visits}
    require(len(visits) == len(entries) == len(atlas) == 37 and entries.keys() == atlas.keys(), 'walk coverage')
    paths = re.findall(r'^\|(\d{3})\|(\d+),(\d+)\|(\d{3})\|(\d+),(\d+)\|(\d+)\|', walks, re.M)
    ports = set()
    for m,z in atlas.items():
        require(len(z['portals']) == entries[m][2], m)
        for p in z['portals']:
            a = p['arrival']
            key = (int(m),p['attr'],int(p['to']),a['layer'])
            hits = [r for r in paths if r[0] == m and r[3] == p['to'] and int(r[6]) == a['layer']
                    and [int(r[1]),int(r[2])] in p['cells'] and [int(r[4]),int(r[5])] == a['cell']]
            require(len(hits) == 1 and key not in ports, str(key))
            ports.add(key)
    require(len(ports) == 88 and ports <= {gate_key(r) for r in gates}, 'portal mismatch')
    return entries, ports


def gate_key(r):
    return tuple(int(r[k]) for k in ('origin','attr','destination','layer'))


def stages(actors, spawn, pairs, maps, items):
    result, available = [], set()
    for lo,hi,areas,mixes,towns,gear in PLAN:
        encounters = []
        for zone,kinds in areas.items():
            for signed in kinds:
                k = abs(signed)
                lv = actors[k]['level']
                require(lo <= lv <= hi, str((zone,k,lv)))
                encounters.append(dict(map=f'{zone:03}', kind=k, level=lv, boss=signed<0,
                                       relocated=k not in spawn[zone]))
                if signed>0 and k not in (53,203,214):
                    available.add(k)
        for pair in mixes:
            require(pair in pairs and set(pair) <= available, 'unavailable ' + str(pair))
            available.add(pairs[pair]['result'])
        require(all(lo <= items[k]['level'] <= hi for k in gear), 'wrong gear tier')
        result.append(dict(min=lo,max=hi,maps=[f'{m:03}' for m in [*towns,*areas]],
                           encounters=encounters,recipes=mixes,services=[f'{m:03}' for m in towns],gear=gear))
    require({m for s in result for m in s['maps']} == maps.keys(), 'plan coverage')
    return result


def generate(refresh=False):
    INPUTS.clear()
    coverage = table(S0 + 'c/coverage.csv')
    src = {}
    for entry in coverage:
        key = entry['category']
        rows = table(S0 + 'c/' + key + '.csv')
        counts = Counter(r['status'] for r in rows)
        require(len(rows) == int(entry['total']) and all(
            counts[k] == int(entry[k]) for k in ('verified','partial','unknown','excluded')), key)
        src[key] = rows
    load(S0 + 'h/README.md')
    load('server/world/PUBLISH.md')
    released = re.findall(r'\{"(\d{3})", \d+, \[2\]int\{\d+, \d+\}, (\d+),',load('server/internal/combat/catalog.go'))
    require(len(released) == 21 and set(released)=={(z,str(k)) for z,ks in LIVE.items() for k in ks}, 'spawn list')
    item_ids = re.findall(r'^\s+(\d+):\s+"',load('server/internal/economy/source.go'),re.M)
    require(set(map(int,item_ids)) == ITEMS, 'baseline items')
    quest_ids = re.findall(r'\{id: (\d+), title:',load('server/internal/quests/quests.go'))
    require(set(map(int,quest_ids)) == QUEST, 'baseline quests')
    quests = table(S0 + 'd/quests.tsv')
    scripts = indexed(table(S0 + 'd/npcs.tsv'),'id')
    clients = indexed(table(S0 + 'h/client-maps.tsv'),'id')
    for stage in range(3,7):
        load(f'server/acceptance/s{stage}/ACCEPTANCE.md')
    for file in ['quests/README.md','economy/README.md','pets/README.md']:
        load('server/internal/' + file)
    skills = re.findall(r'^\|([a-z]+)\|([^|]+)\|\d+\|',load('server/internal/combat/SKILLS.md'),re.M)
    require(len(skills) == 8, 'skills')
    published = indexed(table('server/world/maps.tsv'),'map')
    atlas = json.loads(load('server/internal/maps/atlas.json'))['zones']
    manifest = json.loads(load('assets-manifest.json'))['files']
    if refresh:
        assets = verify_assets(manifest,atlas)
    else:
        assets = json.loads((HERE/'assets.json').read_bytes())
    require(assets['js'] == manifest['gameplay-assets.js']['sha256'], 'changed sprites')
    for key,digest in assets['atlases'].items():
        require(manifest['gameplay/'+ALIASES.get(key,key)+'.png']['sha256'] == digest, key)
    require(len(assets['atlases']) == 159, 'sprite count')
    zones, maps = indexed(src['zone'],'idx'), indexed(src['maps'],'id')
    require(zones.keys() == {i for i,r in maps.items() if r['configured']=='1'}, 'zone list')
    require(set(published) == set(map(int,atlas)), 'published list')
    entries, ports = map_proof(atlas,src['gates'])
    mobs, items = indexed(src['monster'],'type'), indexed(src['item'],'idx')
    unique = recipes(src['mix'],mobs)
    active = {i for group in LIVE.values() for i in group} | set(MIX.values())
    wanted = {pair for plan in PLAN for pair in plan[3]}
    chosen = {abs(i) for p in PLAN for group in p[2].values() for i in group} | {unique[p] for p in wanted}
    gear = ITEMS | {i for p in PLAN for i in p[5]}
    actors, pairs, selected, worlds = {}, {}, {}, {}
    sheets = defaultdict(list)

    def record(sheet, r, key, label, refs, resource, reachable=False, playable=False,
               proof='', reason='', batch='later', **extra):
        sheets[sheet].append(dict(source=r['id'], status=r['status'], key=key, name=label,
                                  refs=refs, resource=resource, reachable=int(reachable),
                                  playable=int(playable), proof=proof or '-', reason=reason or '-',
                                  batch='v0.3' if playable else batch, **extra))

    spawn, counts = defaultdict(set), Counter()
    droprefs, salerefs, npc_sales = Counter(), Counter(), Counter()
    grouprefs = Counter(int(r['mobitem_idx']) for r in src['mob'])
    mobkeys = Counter(r['idx'] for r in src['mob'])
    for r in src['mob']:
        k = int(r['monster_type'])
        rows = json.loads(r['spawns'])
        for slot,zone,layer,rate,*_ in rows:
            if zone and rate and r['status']=='verified' and mobkeys[r['idx']]==1:
                spawn[zone].add(k)
        counts[k] += 1
        record('mob',r,r['idx'],mobs[k]['name'],f"{k}/{r['mobitem_idx']}",'definition',
               reason='duplicate' if mobkeys[r['idx']]>1 else r['issues'] or 'custom-spawns',
               sites=','.join(f'{s[1]}:{s[2]}:{s[3]}' for s in rows))
    for r in src['mobitem']:
        ids = [i for _,i,*_ in json.loads(r['drops']) if i]
        droprefs.update(ids)
        record('drops',r,r['idx'],'-',grouprefs[int(r['idx'])],'definition',
               reason='slot-hole' if r['idx']=='403' else 'unresolved-item' if set(ids)-items.keys() else 'custom-loot',
               items=','.join(f'{slot}:{i}' for slot,i,*_ in json.loads(r['drops'])),missing=','.join(map(str,sorted(set(ids)-items.keys()))) or '-')
    for r in src['Production']:
        needs = [r['stuff_idx'+str(n)] for n in range(1,6)]
        record('production',r,r['idx'],r['result_idx'],'/'.join([r['doc_idx'],*needs]),'definition',
               reason=r['issues'] or 'no-crafting')
    for r in src['npc_sale']:
        npc_sales[int(r['npc_idx'])] += 1
        salerefs[int(r['sale_idx'])] += 1
        record('sales',r,r['npc_idx'],'-',r['sale_idx'],'definition',reason=r['issues'] or 'custom-shop')
    require(sum(v for k,v in droprefs.items() if k not in items) == 1046, 'drop references')
    skills_used = Counter(r['skill'] for r in mobs.values())
    mixrefs = Counter(int(r[f]) for r in src['mix'] for f in ('mainnum','subnum','result'))
    for i,r in sorted(mobs.items()):
        ready = str(i) in assets['atlases']
        valid = ready and re.search('[一-鿿]',r['name']) and r['status']=='verified'
        if valid:
            actors[i] = dict(id=i,name=r['name'].strip(),level=int(r['start_base_level']),
                             race=int(r['race']),atlas=f'gameplay/{ALIASES.get(str(i),i)}.png')
        proof = 'S6' if i in {2,85,101,149,197,193,201,252,53,203,214} else 'S5-domain' if i==137 else ''
        record('monsters',r,i,r['name'],f'{counts[i]}/{mixrefs[i]}','atlas' if ready else 'missing',
               i in active,i in active,proof,'' if i in active else 'missing-atlas' if not ready else
               'review-name' if not valid else 'pending-rules', 'proposal' if i in chosen else 'later',
               level=r['start_base_level'],race=r['race'],skill=r['skill'])
    require(chosen <= actors.keys(), str(chosen-actors.keys()))
    for r in src['mix']:
        a,b,c = (int(r[k]) for k in ('mainnum','subnum','result'))
        key = a,b
        ok = {a,b,c} <= actors.keys()
        if key in unique and ok:
            pairs[key] = dict(main=a,sub=b,result=c,main_grade=int(r['maingrade']),sub_grade=int(r['subgrade']))
        record('mix',r,f'{a}+{b}',c,3,'atlases' if ok else 'review',key in MIX or key==(193,197),key in MIX,
               'S6' if key==(2,85) else 'S5-domain' if key in MIX else '',
               r['issues'] or ('' if key in MIX else 'preview-only' if key==(193,197) else 'pending-rules' if ok else 'actor-review'),
               'quarantine' if key in BLOCK else 'proposal' if key in wanted else 'later',
               main_grade=r['maingrade'],sub_grade=r['subgrade'],reviewed=r['reviewed_pair'])
    for i,r in sorted(items.items()):
        if i in gear:
            require(r['status']=='verified' and r['name'].strip(), str(i))
            selected[i] = dict(id=i,name=r['name'],level=int(r['require_level']),
                               limit=max(1,int(r['maxCnt'])),equip=int(r['equip_type']))
        proof = 'S6' if i in {178,179,180,354,355,356,357,4417,4418} else 'S5' if i in {434,1330} else 'S4'
        record('items',r,i,r['name'],f'{droprefs[i]}/{salerefs[i]}','custom-ui' if i in ITEMS else 'text-only',
               i in ITEMS,i in ITEMS,proof if i in ITEMS else '',r['issues'] or ('' if i in ITEMS else 'pending-rules'),
               'proposal' if i in gear else 'later',level=r['require_level'],type=r['type'],maxCnt=r['maxCnt'])
    for i,r in indexed(src['npc'],'idx').items():
        s = scripts.get(i,{})
        linked = bool(s and s['offset'] and r['id']=='npc:'+s['offset'])
        zone = int(r['birth_zone_idx'])
        record('npc',r,i,s['name'] if linked else '-',f'{zone}/{npc_sales[i]}',
               'marker' if i in NPC else 'unverified',i in NPC,i in NPC,
               'S6' if i in NPC and i>=200 else 'S4' if i in {57,84} else '',
               r['issues'] or ('' if i in NPC else 'no-service' if zone in published else 'unpublished-map'),
               functions=s.get('functions','') if linked else '-')
    for i,s in scripts.items():
        record('scripts',s,i,s['name'],s['functions'],'script-index',reason='no-legacy-execution',offset=s['offset'] or '-')
    for r in quests:
        i = int(r['id'])
        record('quests',r,i,r['title'],f"{r['start']}/{r['end']}",'custom-ui' if i in QUEST else 'script-index',
               i in QUEST,i in QUEST,'S6' if i in QUEST else '',
               '' if i in QUEST else 'blocked-branch' if i in {145,146} else 'pending-rewrite')
    levels = Counter(r['skill_index'] for r in src['SkillData'])
    for r in src['SkillProperty']:
        key = r['skillIndex']
        record('skills',r,key,r['name'],f'{levels[key]}/{skills_used[key]}','definition',
               reason='partial-fireball' if key=='8' else 'custom-skills')
    for r in src['SkillData']:
        record('skill_levels',r,r['skill_index'],r['level'],r['skill_index'],'definition',
               reason='partial-fireball' if r['skill_index']=='8' and r['level']=='1' else 'custom-skills')
    for key,name in skills:
        record('remake_skills',dict(id='skills-v1:'+key,status='verified'),key,name,
               '8:1' if key=='fireball' else '-', 'custom-ui',True,True,'S6')
    frontier = dict(schema=1,maps=[],gates=[])
    incoming = Counter(int(r['destination']) for r in src['gates'])
    outgoing = Counter(int(r['origin']) for r in src['gates'])
    for i,r in sorted(maps.items()):
        m = r['id']
        old,web = r['sha256'],clients[i]['client_sha256']
        if i in published:
            require(old == published[i]['server_xmp_sha256'] and web == published[i]['web_xmp_sha256'], m)
            require(old==web or i in {31,38}, 'unreviewed XMP ' + m)
            for path,digest in atlas[m]['assets'].items():
                require(manifest[path]['sha256']==digest, path)
            cell,layer,n = entries[m]
            worlds[m] = dict(id=m,name=atlas[m]['label'],walk=atlas[m]['walk'],entry=cell,layer=layer,
                             spawns=sorted(spawn[i] & actors.keys()))
            reason,batch = '', 'v0.3'
        elif i not in zones:
            reason,batch = 'unconfigured','excluded'
        elif r['status']!='verified' or old!=web:
            reason,batch = 'gate-review' if old==web else 'xmp-review','repair'
        elif i in NEW_MAPS:
            reason,batch = 'no-web-or-transfer','frontier'
            frontier['maps'].append(dict(id=m,name=r['name'],sha256=old,
                                         layers=json.loads(r['layers']),spawns=sorted(spawn[i] & actors.keys())))
        elif int(zones[i]['restriction']):
            reason,batch = 'legacy-restriction','restricted'
        else:
            reason,batch = 'no-web','later'
        record('maps' if i in zones else 'extra_maps',r,m,r['name'],f'{incoming[i]}/{outgoing[i]}',
               'published' if i in published else 'same-xmp' if old==web else 'review',
               i in published,i in published,'WALKS' if i in published else '',reason,batch,
               restriction=zones.get(i,{}).get('restriction','-'),server_sha256=old,client_sha256=web)
    for r in src['gates']:
        i,attr,j,layer = key = gate_key(r)
        active_gate = key in ports
        candidate = {i,j} <= NEW_MAPS
        if candidate:
            require(r['status']=='verified' and int(r['open_cells'])>0 and int(r['lip_cells'])>0, str(key))
            frontier['gates'].append(dict(origin=f'{i:03}',attr=attr,destination=f'{j:03}',layer=layer,
                                          exit_bounds=json.loads(r['exit_bounds']),
                                          landing_bounds=json.loads(r['arrival_bounds']),source=r['id']))
        record('gates',r,f'{i:03}:{attr}',f'{j:03}:{layer}',r['reverse_offsets'],'published' if active_gate else 'xmp',
               active_gate,active_gate,'WALKS' if active_gate else '',
               '' if active_gate else ','.join(json.loads(r['issues'])) or 'unpublished-map',
               'frontier' if candidate else 'later')
    require((len(frontier['maps']),len(frontier['gates']))==(10,18), 'frontier')
    plan = stages(actors,spawn,pairs,worlds,selected)
    index = dict(schema=1,maps=list(worlds.values()),monsters=list(actors.values()),items=list(selected.values()),
                 recipes=list(pairs.values()),stages=plan)
    summary = {}
    for name,rows in sheets.items():
        summary[name] = dict(rows=len(rows),reachable=sum(r['reachable'] for r in rows),
                             playable=sum(r['playable'] for r in rows),proof=Counter(r['proof'] for r in rows),
                             resources=Counter(r['resource'] for r in rows),batches=Counter(r['batch'] for r in rows),
                             status=Counter(r['status'] for r in rows))
    files = {key+'.tsv':tsv(rows) for key,rows in sheets.items()}
    files.update({'index.json':encode(index),'frontier.json':encode(frontier),'summary.json':encode(summary),
                  'assets.json':encode(assets),'sources.json':encode(dict(revision=REVISION,sha256=INPUTS)),'coverage.tsv':tsv(coverage),'references.tsv':tsv(src['references'])})
    return files


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--verify-assets',action='store_true',help='require the local generated Web cache')
    args = parser.parse_args()
    outputs = generate(args.verify_assets)
    for file,content in outputs.items():
        path = HERE / file
        if args.write:
            path.write_bytes(content)
        else:
            require(path.read_bytes()==content,'different: ' + file)
    print(f'{len(outputs)} inventory files, {sum(map(len,outputs.values()))} bytes')
