"""S8-C offline crosswalk. Only --write changes reports. No services required."""
import argparse
import csv
from collections import Counter, defaultdict, deque
import hashlib
import io
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CONTENT = HERE.parents[1] / 'content'
TOTALS = {'maps': 201, 'monsters': 1418, 'items': 4608, 'mix': 720}
TITLES = {'maps': '地图', 'monsters': '怪宠', 'items': '物品', 'mix': '有向配方行'}
STATES = ['开放', '受限', '待修', '延期']
BLOCKED = {'310+558': ['365','365'], '287+299': ['335','826'], '833+303': ['831','853']}
# S4 grants are server commands and have no shop price. Verify every required
# key against the catalog rather than assuming all defined items can drop.
GRANTS = {'5905','5911','5912','5913','5914','8344','8345','431'}


def check(ok, context):
    if not ok:
        raise ValueError(context)


def unique(pairs):
    result = {}
    for k,v in pairs:
        check(k not in result, f'duplicate key {k}')
        result[k] = v
    return result


def canonical(data):
    raw = json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    # Go encoding/json HTML-escapes strings. Dict order is the signed order
    # in cmd/catalog, including struct fields which are not alphabetized.
    for ch in '<>&\u2028\u2029':
        raw = raw.replace(ch,'\\u%04x' % ord(ch))
    return hashlib.sha256(raw.encode()).hexdigest()


def read(path):
    with path.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))


def encode(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def load_inventory(inv):
    sources = {kind: read(inv/(kind+'.tsv')) for kind in TOTALS}
    for k,rows in sources.items():
        check(len(rows)==TOTALS[k]==len({r['source'] for r in rows}),k+' source count')
        if k!='mix':
            check(len({r['key'] for r in rows})==len(rows),k+' duplicate')
    by_pair = defaultdict(list)
    for r in sources['mix']:
        by_pair[r['key']].append(r['name'])
        check((r['batch']=='quarantine')==(r['key'] in BLOCKED),r['source'])
    check({k:sorted(v) for k,v in by_pair.items() if len(v)>1}==BLOCKED and len(by_pair)==717,
          'directed key quarantine')
    check(sum(r['proof']=='WALKS' for r in sources['maps'])==37,'v0.3 walks')
    return sources


def read_evidence(path):
    entries = {}
    if path is None:
        return entries
    for row in read(path):
        kind,key,source = (row[f].strip() for f in ('kind','key','source'))
        ref = source.partition('#')[0]
        check(kind in TOTALS and key and ref and not Path(ref).is_absolute(),row)
        doc = (path.parent/ref).resolve()
        check(doc.is_file() and doc.stat().st_size and doc!=path.resolve(),source)
        check((kind,key) not in entries, f'duplicate evidence {kind} {key}')
        entries[kind,key] = source
    return entries


def routes(catalog):
    zones = unique((z['map'],z) for z in catalog['maps'])
    edges = {z:set() for z in zones}
    backward = {z:set() for z in zones}
    check('057' in zones and set(catalog['gates'])==set(catalog['travel'])==zones.keys(),'map keys')
    for z in zones:
        base = '' if z=='057' else f'maps/{z}/'
        for name in ['world-data.js','ground-atlas.png','objects-atlas.png']:
            check(re.fullmatch('[0-9a-f]{64}',catalog['resources'].get(base+name,'')),base+name)
        for gate in catalog['gates'][z] or []:
            dest = gate['to']
            check(dest in zones and dest==gate['arrival']['map'],f'gate {z} {dest}')
            edges[z].add(dest)
        for stop in catalog['travel'][z] or []:
            check(stop['map'] in zones,stop)
            edges[z].add(stop['map'])
        for d in edges[z]:
            backward[d].add(z)

    def bfs(graph):
        paths = {'057':['057']}
        queue = deque(paths)
        while queue:
            z = queue.popleft()
            for d in sorted(graph[z]):
                if d not in paths:
                    paths[d] = paths[z]+[d]
                    queue.append(d)
        return paths
    paths,back = bfs(edges),bfs(backward)
    check(paths.keys()==back.keys()==zones.keys(),'missing path to or from 057')
    return zones,paths


def analyze(catalog, sources):
    zones,paths = routes(catalog)
    market,companions = catalog['market'],catalog['companions']
    pets,cores = companions['pets'],companions['cores']
    items = market['items']
    check(items.keys()==market['effects'].keys() and GRANTS<=items.keys(),'item definitions')
    origins,uses,local,creatures,bosses = (defaultdict(set) for _ in range(5))
    for k in GRANTS:
        origins[k].add('礼包')
    for slot in market['shelves']:
        check(int(slot['price'])>0,slot)
        origins[str(slot['kind'])].add('商店')
    for name,z,*_ in market['npcs'].values():
        check(z in zones,z)
        local[z].add(name)
    for e in catalog['encounters']:
        z,k = e['Zone'],str(e['Kind'])
        check(z in zones and e['HP']>0 and e['XP']>0 and 1<=e['Level']<=200,e)
        creatures[k].add(z)
        local[z].add('野怪')
        if e.get('Boss'):
            bosses[z].add(k)
        for kind,pct in e['Drops'] or []:
            check(1<=pct<=100,e)
            origins[str(kind)].add(f'{z}/{k}')
    pet_sources = defaultdict(set)
    for k,(rate,pity) in cores.items():
        check(k in pets and k in creatures and 0<rate<=1000 and pity>=0,k)
        pet_sources[k].add('野外核心')
    for q in catalog['quests']:
        check(q['map'] in zones,q['id'])
        local[q['map']].add('任务'+str(q['id']))
        if q['item']:
            origins[str(q['item'])].add('任务'+str(q['id']))
        if q['core']:
            pet_sources[str(q['core'])].add('任务'+str(q['id']))
        for stage in q['materials']:
            for kind,count in stage:
                check(count>0 and str(kind) in origins,(q['id'],kind))
                uses[str(kind)].add('任务'+str(q['id']))
    check(origins.keys()==items.keys(),('item origins',sorted(origins.keys()^items.keys())))
    for key,d in items.items():
        if d['part']:
            uses[key].add('穿戴')
        if d['usable']:
            uses[key].add('使用')
        if int(d['sell'])>0:
            uses[key].add('可出售')
        if key in {'434','1330'}:
            uses[key].add('宠物')
        if key=='4417':
            uses[key].add('任务凭证')
    directed = unique((f'{a}+{b}',(str(r),ga,gb,cost)) for a,b,r,ga,gb,cost in companions['recipes'])
    check(not directed.keys()&BLOCKED.keys(),'quarantined recipe')
    upstream = {r['key']:r for r in sources['mix']}
    for key,(result,ga,gb,cost) in directed.items():
        r = upstream[key]
        check((result,ga,gb)==(r['name'],int(r['main_grade']),int(r['sub_grade'])) and cost>0,key)
        for k,grade in zip(key.split('+'),(ga,gb)):
            check(k in pets and 0<=grade and pets[k][1]+grade*companions['grade_levels']<=200,key)
    while True:
        before = len(pet_sources)
        for key,(result,*_) in directed.items():
            if set(key.split('+'))<=pet_sources.keys():
                pet_sources[result].add(key)
        if before==len(pet_sources):
            break
    check(pet_sources.keys()==pets.keys(),'pet reachability')
    known = {k:{r['key'] for r in rows} for k,rows in sources.items()}
    check(zones.keys()<=known['maps'] and items.keys()<=known['items'],'unknown map or item')
    check(creatures.keys()|pets.keys()<=known['monsters'],'unknown monster')
    counts = dict(maps=len(zones),gates=sum(len(v or []) for v in catalog['gates'].values()),
                  encounters=len(catalog['encounters']),monsters=len(creatures),items=len(items),
                  skills=len(catalog['skills']),quests=len(catalog['quests']),pets=len(pets),recipes=len(directed))
    details = {}
    for z in zones:
        details['maps',z] = (bool(local[z]),'→'.join(paths[z]),'、'.join(sorted(local[z])),
                             ','.join(sorted(bosses[z])) or '-')
    for k in creatures.keys()|pets.keys():
        details['monsters',k] = (True,','.join(sorted(creatures[k])) or '仅宠物',
                                    ','.join(sorted(pet_sources[k])) or '仅野怪','-')
    for k in items:
        details['items',k] = (bool(uses[k]),','.join(sorted(origins[k])),','.join(sorted(uses[k])) or '待任务接入','-')
    for k,(result,ga,gb,cost) in directed.items():
        details['mix',k] = (True,f'主副阶 {ga}/{gb}',f'{result} · {cost} GP','-')
    return details,counts,bosses


def disabled(kind,r):
    if kind=='maps':
        if r['batch']=='repair':
            return '待修','出口或落点待修' if r['reason']=='gate-review' else '客户端与服务端图档未裁决'
        if r['batch']=='restricted':
            return '受限','旧限制标记 '+r['restriction']+' 尚未转换'
        return '延期','本版未发布地图'
    if kind=='mix':
        if r['key'] in BLOCKED:
            return '受限','重复有向键，整组隔离' if r['key']=='310+558' else '产物冲突，整组隔离'
        if r['key']=='193+197':
            return '受限','反向只能预览'
        if r['resource']!='atlases':
            return '延期','素材或产物图集待补'
        return '延期','本版未定价开放'
    if r['status']!='verified' or r['reason']=='review-name':
        return '待修',r['reason']
    if kind=='monsters' and r['resource']=='missing':
        return '延期','缺少可用图集'
    return '延期','本版未发布'


def report(build,inventory,evidence=None):
    c = build['catalog']
    check(canonical(c)==build['id'],'catalog digest mismatch')
    sources = load_inventory(inventory)
    details,counts,bosses = analyze(c,sources)
    for k,v in counts.items():
        check(build['counts'][k]==v,'published count '+k)
    observed = read_evidence(evidence)
    check(observed.keys()<=details.keys(),('unpublished evidence',observed.keys()-details.keys()))
    outputs = {}
    summary = []
    for kind,rows in sources.items():
        table = []
        for r in rows:
            key = kind,r['key']
            reachable = key in details
            playable,origin,usage,boss = details.get(key,(False,'-','-','-'))
            tested = key in observed
            check(not tested or playable,('not playable',key))
            if reachable:
                state,reason = ('开放','-') if playable else ('受限','已接入来源，玩法未闭合')
            else:
                state,reason = disabled(kind,r)
            historical = kind=='maps' and r['proof']=='WALKS'
            table.append(dict(source=r['source'],key=r['key'],name=r['name'],state=state,
                              reachable=int(reachable),playable=int(playable),walks_v03=int(historical),
                              tested=int(tested),evidence=observed.get(key,'-'),origin=origin,
                              usage=usage,boss=boss,reason=reason))
        outputs[kind+'.tsv'] = encode(table)
        states = Counter(r['state'] for r in table)
        values = [len(table),*(states[s] for s in STATES),
                  *(sum(r[k] for r in table) for k in ('reachable','playable','walks_v03','tested'))]
        summary.append('|'+TITLES[kind]+'|'+'|'.join(map(str,values))+'|')
    b = {k:v for k,v in bosses.items() if v}
    boss_text = '、'.join(z+' / '+','.join(sorted(v)) for z,v in sorted(b.items()))
    trips = sum(len(v or []) for v in c['travel'].values())
    outputs['COVERAGE.md'] = f'''# S8-C 内容对账

发布指纹 `{build["id"]}`。以 [发布清单](../../content/v07.json) 对齐 [S0 逐项底表](../../content/inventory/README.md)，保留原始行号。离线图验证、等级模拟、历史实走与本轮浏览器实测分别计数。

|类别|定义|开放|受限|待修|延期|可达|可玩|v0.3 实走|本轮实测|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(summary)}

- [地图](maps.tsv) 从 057 沿 {counts['gates']} 条普通有向出口和 {trips} 条有向旅行线正反向核对。origin 是一条最少换图路线，不含等级、路费、具体地块或门槛校验。可玩要求另有野怪、任务或服务。旧限制标记、图档差异、门问题分别记录；已发布的修订版本优先。
- [怪宠](monsters.tsv) 共 {counts['encounters']} 个刷新点、{counts['monsters']} 种野怪、{counts['pets']} 种可获宠物。合并计数按物种号去重。野怪来源列地图，宠物用途列核心、任务或有向合成来源。{sum(map(len,b.values()))} 处首领按地图 / 种类列出为 {boss_text}。
- [物品](items.tsv) 核对礼包、商店、任务奖励和怪物掉落的取得路径，以及穿戴、使用、交付或回收等用途。装备职业与等级仍由运行服检查。原始定义不保证专属外观。
- [合成](mix.tsv) 的 name 列为产物编号。保留 720 行、717 个有向键，310+558、287+299、833+303 的六行持续隔离。714 个单解键中只计有价格、符合原始方向和阶数、材料可得且等级可达到的 {counts['recipes']} 个开放方向。只可预览不计入可合成。
- walks_v03 只引 [S6 逐图实走](../s6/WALKS.md)，不能代表新增任务、首领或跨层实测。tested 只计本轮明确登记且有来源文件的 ID；同一 ID 重测只算一次。未登记项保持 0，即使通过离线模拟或已列入目录。图表中的受限、待修与延期均未计入可玩。

## 复算

在仓库根运行 `python3 -B server/acceptance/s8c/coverage.py` 核对 5 份产物，追加 `--write` 更新。默认读取同目录可选 evidence.tsv，三列为 kind、key、source，分别填 maps / monsters / items / mix、三位地图号或物种号或物品号或主+副、相对证据表的验收记录路径。source 可附 #锚点。脚本只检查来源文件存在，具体事件与 ID 对应关系需要复核记录正文。
'''.encode()
    return outputs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalog',type=Path,default=CONTENT/'v07.json')
    p.add_argument('--inventory',type=Path,default=CONTENT/'inventory')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence.tsv' if (HERE/'evidence.tsv').is_file() else None)
    p.add_argument('--output',type=Path,default=HERE)
    p.add_argument('--write',action='store_true')
    args = p.parse_args()
    build = json.loads(args.catalog.read_bytes(),object_pairs_hook=unique)
    outputs = report(build,args.inventory,args.evidence)
    if args.write:
        args.output.mkdir(parents=True,exist_ok=True)
    for name,data in outputs.items():
        path = args.output/name
        if args.write:
            path.write_bytes(data)
        else:
            check(path.read_bytes()==data,'different report '+name)
    print(build['id'], len(outputs),'files')


if __name__=='__main__':
    main()
