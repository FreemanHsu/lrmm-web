"""Recompute S8.1 against frozen v0.9, never against a running world."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from server.acceptance.s8c import coverage as old

CONTENT = ROOT/'server/content'
INVENTORY = CONTENT/'inventory'
S0 = ROOT/'research/s0/c'
BANDS = [(1,20), (21,50), (51,100), (101,150), (151,200)]
KINDS = ('maps','monsters','items','mix','bosses','quests','skills')
MINIMUM = dict(zip(KINDS, (80,250,400,120,15,80,30)))
ZONES = ['001 183 251 252','246 096 097 098 099','115 116 117 181 150 151 152 153',
         '095 118 176 177 204 238 239 240','103 104 105 106 107 108 109 110 247']
HUBS = ['130','057','111','091','244']
SPECIES = [
[5,21,65,113,125,133,177,194,198,199,202,217,219,221,225,226,228,232,234,235,245,247,248,249,256,215,258,272],
[6,19,62,73,181,223,224,227,230,32,236,237,238,239,276,242,251,263,266,269,489,278,340,341,387,388,457,497],
[40,47,209,250,261,271,274,279,630,635,284,293,298,645,309,316,329,350,351,538,540,542,551,552,575,672,615,833],
[280,288,289,294,301,304,305,556,553,557,313,323,324,325,597,335,352,555,361,367,376,377,378,379,380,383,384,420,425,652,428,633,834,853,860,861,862,1050],
[297,300,1973,330,337,339,342,363,2032,368,369,370,371,424,1903,429,430,431,558,559,560,1907,703,859,874,1268,1318,1321,1913,1353,1364,1375,1386,1397,1914,1916,1917,1918,1919,1920,1901,1902,1904,1905,1910,1912]]
BOSSES = [[], [266], [540,274], [633,557], [300,1912,2032]]
SKILLS = ['guard pet_mend','twin_slash palm_strike frost_arrow tide',
          'rally pet_shell silence snare','barrier pet_flame purge rupture',
          'whirlwind countershot sanctuary comet']
MATERIALS = [[376,5405,5407],[5401,5402],[5403,5406],[5400,5415],[5416,5414]]
RECIPE_COUNT = [8,28,28,26,8]
GEAR_COUNT = [36,60,94,84,36]
QUEST_COUNT = [7,10,12,13,15]
check = old.check


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=old.unique)


def raw(name):
    path = S0/(name+'.csv')
    pins = read(INVENTORY/'sources.json')['sha256']
    check(hashlib.sha256(path.read_bytes()).hexdigest()==pins[str(path.relative_to(ROOT))], name)
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def source_tables():
    tables = old.load_inventory(INVENTORY)
    for k, f, field in [('maps','zone','idx'),('monsters','monster','type'),('items','item','idx')]:
        src = old.unique((r[field].zfill(3) if k=='maps' else r[field],r) for r in raw(f))
        check(src.keys()=={r['key'] for r in tables[k]}, k+' keys')
        for r in tables[k]:
            row = src[r['key']]
            check(row['name']==r['name'], (k, r['key'], 'name'))
            if k=='monsters':
                check((row['start_base_level'],row['race'])==(r['level'],r['race']),r['key'])
    maps = old.unique((r['id'],r) for r in raw('maps') if r['configured']=='1')
    check(len(maps)==len(tables['maps']), 'configured XMP count')
    for r in tables['maps']:
        check(maps[r['key']]['sha256']==r['server_sha256'],r['key'])
    pairs = old.unique((r['id'],r) for r in raw('mix'))
    check(len(pairs)==len(tables['mix']),'mix row count')
    for r in tables['mix']:
        p = pairs[r['source']]
        check((p['mainnum']+'+'+p['subnum'],p['result'],p['maingrade'],p['subgrade'])==
              (r['key'],r['name'],r['main_grade'],r['sub_grade']),r['source'])
    return tables


def baseline(tables):
    build = read(CONTENT/'v07.json')
    c = build['catalog']
    check(old.canonical(c)==build['id'],'v07 digest')
    details,counts,bosses = old.analyze(c,tables)
    check(build['counts']==counts, 'v07 counts')
    live = {k:{key for (kind,key),(ok,*_) in details.items() if kind==k and ok}
            for k in old.TOTALS}
    live['bosses'] = {n for group in bosses.values() for n in group}
    live['quests'] = {str(q['id']) for q in c['quests']}
    live['skills'] = {s['Key'] for s in c['skills']}
    check([len(live[k]) for k in KINDS]==[47,82,80,22,7,23,12],'v0.9 scope')
    observed = old.read_evidence(HERE.parents[1]/'s8c/evidence.tsv')
    web = {}
    doc = (HERE.parents[1]/'s8e/COVERAGE.md').read_text()
    for k,title in old.TITLES.items():
        before = {key for kind,key in observed if kind==k}
        latest, = re.findall('^- '+title.removesuffix('行')+'　([^\n]+)$',doc,re.M)
        keys = before | set(latest.split('、'))
        check(keys<=live[k],k+' web')
        web[k] = sorted(keys)
    check(list(map(len,web.values()))==[47,22,38,2],'web union')
    return c,live,dict(id=build['id'],open={k:len(v) for k,v in live.items()},web=web,
                       counts=counts,travel=sum(len(v or []) for v in c['travel'].values()))


def by_key(name, key):
    return old.unique((r[key],r) for r in old.read(HERE/(name+'.tsv')))


def level(mobs,k):
    return int(mobs[str(k)]['level'])


def recipe_level(mobs, rec, step):
    a,b,result,ga,gb = rec
    return max(level(mobs,a)+ga*step,level(mobs,b)+gb*step,level(mobs,result))


def recipes(rows, mobs, pets, existing, cap, step, count):
    pool = []
    for row in rows:
        key = row['key']
        if key in existing or key=='193+197' or row['status']!='verified' or key in old.BLOCKED:
            continue
        rec = tuple(map(int,(*key.split('+'),row['name'],row['main_grade'],row['sub_grade'])))
        if set(rec[:3])<=pets and recipe_level(mobs,rec,step)<=cap:
            pool.append(rec)
    selected, products = [], Counter()
    while len(selected)<count:
        check(pool,('too few recipes',cap))
        rec = min(pool,key=lambda r:(products[r[2]], -level(mobs,r[2]),r))
        pool.remove(rec)
        selected.append(rec)
        products[rec[2]] += 1
        existing.add(f'{rec[0]}+{rec[1]}')
    return sorted(selected,key=lambda r:(recipe_level(mobs,r,step),r))


def equipment(rows, used, blocked, low, high, n):
    pool = [r for r in rows if low<=int(r['require_level'])<=high and
            r['type']=='1' and r['status']=='verified' and r['duration']=='0' and
            int(r['idx']) not in blocked and r['restrict_type'] in ('0','2','14') and
            not re.search(r'[?？(\[]|专用|小时|变身|体验|活动|限时|节日|圣诞',r['name'])]
    selected, balance = [], Counter()
    while len(selected)<n:
        pool = [r for r in pool if r['name'].strip() not in used]
        check(pool,('too few gear',low,len(selected)))
        r = min(pool,key=lambda r:(balance[r['equip_type']],int(r['restrict_type']),
                                   int(r['require_level']),int(r['idx'])))
        balance[r['equip_type']] += 1
        used.add(r['name'].strip())
        selected.append([int(r[k]) for k in ('idx','require_level','equip_type','equip_part0')])
    return sorted(selected,key=lambda r:(r[1],r[0]))


def check_supply(c,mobs,plans):
    # Each newly spawned species is a proposed repeatable personal core source.
    # Reconstruct old sources per band; a recipe cannot seed its own parents.
    wild = set()
    step = c['companions']['grade_levels']
    for band in plans:
        cap = band['levels'][1]
        wild.update(k for z in band['existing_zones']+band['zones'] for k,*_ in z['spawns'])
        known = wild | {e['Kind'] for e in c['encounters'] if e['Level']<=cap and
                        str(e['Kind']) in c['companions']['cores']}
        known.update(q['core'] for q in c['quests'] if q['core'] and q['level']<=cap)
        before = -1
        while before!=len(known):
            before = len(known)
            for a,b,result,ga,gb,_ in c['companions']['recipes']:
                if {a,b}<=known and recipe_level(mobs,(a,b,result,ga,gb),step)<=cap:
                    known.add(result)
        for rec in band['recipes']:
            check(set(rec[:2])<=known and recipe_level(mobs,rec,step)<=cap,('supply',cap,rec))


def make():
    tables = source_tables()
    c,live,summary = baseline(tables)
    actors = by_key('actors','kind')
    maps = by_key('maps','zone')
    routes = by_key('routes','zone')
    cache = read(HERE/'cache.json')
    legacy_atlas = read(INVENTORY/'assets.json')['atlases']
    blocked = set(cache['no_icon']+cache['empty_icon'])
    zones = {r['key']:r for r in tables['maps']}
    mobs = {r['key']:r for r in tables['monsters']}
    items = raw('item')
    check(actors.keys()==mobs.keys(),'actor coverage')
    check(blocked <= {int(r['idx']) for r in items},'missing icons')
    summary.update(definitions={k:len(v) for k,v in tables.items()},
                   distinct={k:len({r['key'] for r in v}) for k,v in tables.items()},
                   quarantine=old.BLOCKED,resources=dict(
                       maps_same=sum(r['server_sha256']==r['client_sha256'] for r in zones.values()),
                       export_trials=dict(Counter(r['status'] for r in maps.values())),
                       sprites=len(legacy_atlas), sprite_hashes=len(set(legacy_atlas.values())),
                       sprite_trials=dict(Counter(r['status'] for r in actors.values())),
                       sprite_distinct_an=len({r['an_sha256'] for r in actors.values() if r['status']=='ok'}),
                       item_icons=len(items)-len(blocked),
                       open_missing_icons=sorted(blocked & set(map(int,live['items']))),
                       mix_atlas=sum(r['resource']=='atlases' for r in tables['mix'])))
    used = {r['name'].strip() for r in items if r['idx'] in live['items']}
    blocked.update(map(int,live['items']))
    existing = set(live['mix'])
    pets = set(map(int,c['companions']['pets']))
    seen = {k:set(v) for k,v in live.items()}
    plans = []
    for i,(low,high) in enumerate(BANDS):
        group = SPECIES[i]
        bosses = BOSSES[i]
        pets.update(group)
        check(all(low<=level(mobs,k)<=high for k in group),('levels',i))
        check(set(bosses)<=set(group),('boss kind',i))
        starter = [{'map':'003','spawns':[[5,40,187]],'drop':376}] if i==0 else []
        todo = sorted((k for k in group if k not in bosses and k!=5),key=lambda k:(level(mobs,k),k))
        group_maps = ZONES[i].split()
        stations = []
        for j,z in enumerate(group_maps):
            row,rt = zones[z],routes[z]
            check(row['resource']=='same-xmp' and maps[z]['status']=='ok' and int(rt['ground'])>0,z)
            n = len(todo)//(len(group_maps)-j)
            local,todo = todo[:n],todo[n:]
            for idx,boss in enumerate(bosses):
                if j+1==(idx+1)*len(group_maps)//len(bosses):
                    local.append(boss)
            anchors = rt['spawns'].split()
            check(0<len(local)<=len(anchors),('spawns',z))
            spawn = [[k,*map(int,a.split(','))] for k,a in zip(local,anchors)]
            stations.append(dict(map=z,label=row['name'],restriction=int(row['restriction']),
                                 station=list(map(int,rt['station'].split(','))),spawns=spawn))
        check(not todo and sorted(k for s in stations+starter for k,*_ in s['spawns'])==sorted(group),'spawns')
        gear = equipment(items,used,blocked,low,high,GEAR_COUNT[i])
        materials = MATERIALS[i]
        check(not set(materials)&blocked,materials)
        mix = recipes(tables['mix'],mobs,pets,existing,high,c['companions']['grade_levels'],RECIPE_COUNT[i])
        quests = [400+100*i+j for j in range(1,QUEST_COUNT[i]+1)]
        skills = SKILLS[i].split()
        delta = [group_maps,group,[g[0] for g in gear]+materials,
                 [f'{a}+{b}' for a,b,*_ in mix],bosses,quests,skills]
        for kind, keys in zip(KINDS,delta):
            values = set(map(str,keys))
            check(len(values)==len(keys) and not values & seen[kind],(i,kind,'duplicate'))
            seen[kind].update(values)
        plans.append(dict(levels=[low,high],hub=HUBS[i],existing_zones=starter,zones=stations,bosses=bosses,
                          gear=gear,materials=materials,recipes=mix,quests=quests,skills=skills,
                          counts=dict(zip(KINDS,map(len,delta)))))
    check_supply(c,mobs,plans)
    for key in seen['monsters']:
        check(actors[key]['status']=='ok' and mobs[key]['reason']!='review-name',key)
    for what in (lambda k:actors[k]['an_sha256'], lambda k:mobs[k]['name'].strip()):
        check(len(set(map(what,seen['monsters'])))==len(seen['monsters']),'duplicate species')
    check(len({zones[k]['client_sha256'] for k in seen['maps']})==len(seen['maps']),'duplicate XMP')
    check(all(len(seen[k])>=n for k,n in MINIMUM.items()),'shortfall')
    summary['planned_total'] = {k:len(v) for k,v in seen.items()}
    summary['min_gap_v09'] = {k:n-len(live[k]) for k,n in MINIMUM.items()}
    summary['new_atlases'] = sorted(map(int,seen['monsters']-legacy_atlas.keys()))
    summary['probe_sha256'] = {name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                             for name in ['actors.tsv','maps.tsv','routes.tsv','cache.json']}
    return summary,plans


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write',action='store_true')
    args = p.parse_args()
    summary,plans = make()
    for name,data in [('summary.json',summary),('batches.json',plans)]:
        path = HERE/name
        body = json.dumps(data,ensure_ascii=False,indent=2)+'\n'
        body = re.sub(r'\[\s*([0-9]+(?:,\s*[0-9]+)*)\s*\]',
                      lambda m:'['+re.sub(r'\s+',' ',m[1])+']',body)
        if args.write:
            path.write_text(body)
        else:
            check(path.read_text()==body,'stale report '+name)
    print('v0.9',summary['open'],'planned',summary['planned_total'])


if __name__=='__main__':
    main()
