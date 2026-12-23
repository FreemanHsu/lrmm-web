"""Build and verify the deterministic S8.4 crafting catalog offline."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
STAGE = ROOT/'var/v010'
OUT = STAGE/'equipment/equipment.json'
AUDIT = HERE.parent/'data'
PART = {1:'weapon',2:'helmet',3:'armor',4:'boots',5:'gloves',6:'necklace',7:'bracelet',9:'ring'}
TEMPLATE = {1:0,4:1,2:2,3:3}
TYPES = {14:2,15:3,20:4,21:5,23:6,24:7,25:9}
# Flat stats in store.Stats order: Str, Dex, Aim, Luck, HP, MP.
# Family, quality, secondary attribute, three-piece bonus.
FAMILIES = {
    'garnet': ('石榴石',3,1,[0,5,0,2]),
    'margarita2': ('马吉利塔2',3,3,[0,0,3,5]),
    'fan': ('扇子岛',3,1,[2,6,0,0]),
    'royal': ('高贵',3,0,[5,0,2,0]),
    'west': ('西洋',4,2,[0,3,6,0]),
    'carving': ('神雕',4,0,[6,0,0,4]),
    'pegasus': ('伯加索斯',4,3,[0,3,0,7]),
    'pest': ('邪恶佩斯',3,1,[2,7,0,0]),
    'rainbow': ('彩虹',4,2,[0,0,4,7]),
    'tree': ('树精',3,1,[0,8,3,0]),
    'kremlin': ('克林姆林宫',4,0,[7,4,0,0]),
    'clover': ('三叶草',4,3,[0,0,4,9]),
    'diamond': ('钻石',4,1,[0,9,0,4]),
    'eagle': ('鹰',4,2,[3,0,10,0]),
    'metal': ('金属',4,0,[9,4,0,0]),
    'noble': ('贵族',4,3,[0,6,0,8]),
    'square': ('四角魔法',4,2,[0,0,9,6]),
    'dragon': ('卡龙王',5,0,[10,0,5,0]),
    'phoenix': ('凤凰',4,1,[4,11,0,0]),
    'versailles': ('凡尔赛',5,3,[0,6,0,11]),
    'ares': ('阿瑞斯',5,0,[12,0,5,0]),
    'dionysus': ('迪奥尼索斯',5,2,[0,0,10,9]),
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    result = {}
    for k,v in pairs:
        check(k not in result,('duplicate',k))
        result[k] = v
    return result


def read(path):
    return json.loads(path.read_bytes(),object_pairs_hook=unique)


def inputs():
    plans = read(AUDIT/'batches.json')
    campaign = STAGE/'campaign.json'
    world = read(campaign if campaign.exists() else ROOT/'server/content/extension.json')
    ids = {k for b in plans for k,*_ in b['gear']}
    with (HERE.parent/'data/item.csv').open(newline='',encoding='utf8') as f:
        items = unique((int(r['idx']),r) for r in csv.DictReader(f) if int(r['idx']) in ids)
    return plans,world,items


def sources(world):
    levels = unique((p['id'],p['level']) for p in world['pets'])
    sites = defaultdict(dict)
    for s in world['spawns']:
        if s.get('boss') or s.get('bound'):
            continue
        for k,pct in s['drops']:
            if 1 <= pct <= 100:
                area = s['map']
                sites[k][area] = min(sites[k].get(area,201),levels[s['kind']])
    return sites


def profile(name, level):
    for key,(prefix,q,attr,_) in FAMILIES.items():
        if name.startswith(prefix):
            return key,q,attr
    if name.startswith(('弓箭手','水之')):
        return '',3,2
    if name.startswith(('奇卡','马吉利塔','变异大眼','熊猫')):
        return '',2,3
    if name.startswith(('铁质','黄金')):
        return '',3,0
    if name.startswith(('阿努比斯','埃及')):
        return '',4,2
    if name.startswith('黑暗双头狼'):
        return '',5,1
    q = 1 + sum(level>=n for n in (21,61,101,171))
    return '',q,None


def stats(level, slot, template, quality, secondary):
    # Keep the old three main slots near the nine shop tiers; accessories
    # spend a smaller budget. Each weapon also reflects its class.
    primary,base,divisor = {
        1:(0,4,5),2:(1,0,17),3:(1,5,7),4:(1,0,18),
        5:(2,3,10),6:(3,0,18),7:(2,0,18),9:(0,0,20),
    }[slot]
    result = [0]*6
    result[primary] = base + level//divisor + quality
    if slot==5:
        result[3] += 2 + level//20
    if slot==1:
        result[template] += 1 + level//50
    if secondary is not None:
        result[secondary] += quality
    return result


def make(plans,world,items):
    sites = sources(world)
    sets = [dict(id=k,name=name,pieces=3,stats=bonus+[0,0])
            for k,(name,_,_,bonus) in FAMILIES.items()]
    gear = []
    for i,b in enumerate(plans):
        for k,level,typ,slot in b['gear']:
            name = items[k]['name']
            family,q,attr = profile(name,level)
            t = TEMPLATE.get(typ,-1)
            # Bridge the first few levels using the preceding area. Never
            # demand material from an enemy above the item's wear level.
            pool = [m for m in b['materials'] if sites[m] and min(sites[m].values())<=level]
            if len(pool)<2 and i:
                pool.extend(plans[i-1]['materials'][-2:])
            first = int(slot in (1,5,7,9))
            if not i and slot in (1,2,3,5):
                first = 2
            needs = [[pool[first],1+i+q]]
            if q>=2 or slot==1:
                needs.append([pool[(first+1)%len(pool)],max(1,q-1)])
            fee = (20+level*(4+2*q)+level*level//14)
            gear.append(dict(id=k,name=name,level=level,part=PART[slot],template=t,
                             quality=q,set=family,stats=stats(level,slot,t,q,attr),
                             fee=fee,needs=needs,sell=fee//10,
                             appearance=5911+t if slot==1 else 5905 if slot==3 else 0))
    return dict(format=1,gear=gear,sets=sets)


def verify(pack,plans,world,items):
    check(pack['format']==1,'format')
    gear = unique((r['id'],r) for r in pack['gear'])
    sets = unique((s['id'],s) for s in pack['sets'])
    required = unique((k,(lv,t,p)) for b in plans for k,lv,t,p in b['gear'])
    check(len(gear)==310 and gear.keys()==items.keys()==required.keys(),'gear IDs')
    old = read(ROOT/'server/content/v07.json')['catalog']['market']['items']
    materials = unique((r['id'],r['limit']) for r in world['items'] if not r.get('part'))
    check(len(old)==80 and len(materials)==11 and
          not gear.keys() & (set(map(int,old)) | materials.keys()),'reserved IDs')
    unique((r['name'],k) for k,r in gear.items())
    sites = sources(world)
    signatures = set()
    uses = Counter()
    for k,r in gear.items():
        raw = items[k]
        level,typ,slot = required[k]
        check(tuple(int(raw[c]) for c in ('require_level','equip_type','equip_part0'))==
              (level,typ,slot) and raw['type']=='1' and raw['maxCnt']=='0' and
              r['name']==raw['name'] and r['level']==level,(k,'source'))
        check(TYPES.get(typ,1)==slot and r['part']==PART[slot] and
              r['template']==TEMPLATE.get(typ,-1) and (typ in TEMPLATE)==(slot==1),(k,'class'))
        check(r['appearance']==(5911+r['template'] if slot==1 else 5905 if slot==3 else 0),(k,'appearance'))
        check(1<=r['quality']<=5 and (r['set']=='' or r['set'] in sets),(k,'quality/set'))
        check(len(r['stats'])==6 and all(type(x)==int and 0<=x<=60 for x in r['stats'])
              and sum(r['stats'])>0 and r['stats'][4:]==[0,0],(k,'stats'))
        sig = (slot,r['template'],level,tuple(r['stats']))
        check(sig not in signatures,(k,'identical equipment'))
        signatures.add(sig)
        check(0<r['sell']<=r['fee']//10 and r['fee']<=10000,(k,'recycle'))
        needs = unique(r['needs'])
        check(1<=len(needs)<=2,(k,'ingredients'))
        for m,qty in needs.items():
            check(m in materials and 1<=qty<=materials[m] and len(sites[m])>=2 and
                  min(sites[m].values())<=level,(k,'ordinary ingredient',m))
            uses[m] += 1
    check(uses.keys()==materials.keys(),'unused material')
    check({r['quality'] for r in gear.values()}==set(range(1,6)),'missing quality')
    for key,s in sets.items():
        check(key and s['pieces']==3 and len(s['stats'])==6 and s['stats'][4:]==[0,0]
              and min(s['stats'])>=0 and 0<sum(s['stats'])<=20,(key,'bonus'))
        for t in range(4):
            slots = {r['part'] for r in gear.values() if r['set']==key and r['template'] in (-1,t)}
            check(len(slots)>=s['pieces'],(key,t,'set unreachable'))
    bands = []
    for b in plans:
        low,high = b['levels']
        rows = [gear[k] for k,*_ in b['gear']]
        check(all(low<=r['level']<=high for r in rows),'level band')
        budgets = []
        for t in range(4):
            choices = [r for r in rows if r['template'] in (-1,t)]
            check({r['part'] for r in choices}==set(PART.values()),(low,t,'gear gap'))
            basic = [min((r for r in choices if r['part']==part),key=lambda r:r['fee']) for part in PART.values()]
            budgets.append(dict(template=t,level=max(r['level'] for r in basic),
                                ids=[r['id'] for r in basic],fee=sum(r['fee'] for r in basic),
                                units=sum(n for r in basic for _,n in r['needs'])))
        bands.append(dict(levels=b['levels'],count=len(rows),basic=budgets))
    return dict(gear=len(gear),sets=len(sets),qualities=dict(Counter(r['quality'] for r in gear.values())),
                parts=dict(Counter(r['part'] for r in gear.values())),bands=bands,
                sources={k:dict(v) for k,v in sites.items() if k in materials},recipes_per_material=dict(uses))


def icons(pack):
    """Check the original item frames without requiring a browser-side item sheet."""
    import sys
    sys.path.insert(0, str(ROOT/'tools'))
    from build_gameplay_assets import rows
    from decode import ROOT as data, an
    from ina import parse_ina

    items = {int(row[0]): row for row in rows('item')}
    ina = parse_ina(data/'sprite/it000.ina')
    actions = {a['id']: a for a in ina['actions']}
    frames = an('it000.an')
    for gear in pack['gear']:
        item = items[gear['id']]
        check(item[1] == gear['name'], (gear['id'], 'name'))
        action, step = divmod(int(item[4]), 10000)
        # The item preview uses direction 1 of layer zero.
        layer = actions[action]['steps'][step]['layers'][0]
        index = layer['frame'] + ina['strides'][0]
        check(0 <= index < len(frames) and frames[index], (gear['id'], 'icon'))
        image = frames[index][2].copy()
        image.thumbnail((36, 36))
        check(image.getbbox(), (gear['id'], 'empty icon'))
    print('verified', len(pack['gear']), 'icons')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write', action='store_true')
    p.add_argument('--icons', action='store_true')
    args = p.parse_args()
    inputs_ = inputs()
    pack = make(*inputs_)
    report = verify(pack,*inputs_)
    if args.icons:
        icons(pack)
    body = '{\n  "format": 1,\n'
    sections = []
    for key in ('gear','sets'):
        rows = ',\n    '.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in pack[key])
        sections.append(f'  "{key}": [\n    '+rows+'\n  ]')
    body += ',\n'.join(sections)+'\n}\n'
    check(json.loads(body)==pack,'round trip')
    report['sha256'] = hashlib.sha256(body.encode()).hexdigest()
    summary = json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
    for path,text in ((OUT,body),(HERE/'summary.json',summary)):
        if args.write:
            check(path.resolve()==path,'unsafe output')
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(text)
        else:
            check(path.read_text()==text,path)
    print(report['sha256'],report['gear'],report['sets'],report['qualities'],report['parts'])


if __name__=='__main__':
    main()
