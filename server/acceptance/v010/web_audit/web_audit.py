"""Offline v010 page projection and read-only PG comparison. No DB client or file output."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

ROLES = [('突击','焰息',75,60,100),('疗养','舔伤',85,100,60),('追猎','焰息',65,85,100),
         ('铁壁','甲壳',100,65,75),('支援','舔伤',75,100,70),('爆发','焰息',60,100,90),
         ('护卫','甲壳',100,80,60),('强攻','焰息',80,55,100)]
VOLUMES = [('初学者的笔记',0,'2+85'),('修灯人的手稿',401,'177+125'),('林地调查录',501,'238+101'),
           ('雪原采集册',601,'260+45'),('守灯人的拓本',701,'293+279'),('天空手记',801,'363+418')]
DEFAULT = dict(core_percent=100,mix_percent=100,fusion_percent=100,revive_gp=30)
HERO = 'slot type head level experience gold map cell stats entry_layer content_version'.split()
STATE = 'version points auto grants'.split()
ECON = 'gear bank vault bound_gold bound_bank'.split()
FIELDS = HERO + STATE + ECON + 'bag pets pity mix_skill skills quests flags pet_dex recipe_dex mix_miss mix_bound'.split()
HEX = re.compile('[0-9a-f]{64}')


class Mismatch(ValueError):
    """Only static field labels, never saved values or user input."""


def need(ok, label):
    if not ok:
        raise Mismatch(label)


def canonical(x):
    # PG jsonb::text sorts keys by UTF-8 byte length, then bytewise.
    if isinstance(x,dict):
        return {k:canonical(x[k]) for k in sorted(x,key=lambda k:(len(k.encode()),k.encode()))}
    if isinstance(x,(list,tuple)):
        return [canonical(v) for v in x]
    need(x is None or type(x) in (int,bool,str),'json_type')
    return x


def digest(x):
    return sha256(json.dumps(canonical(x),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def eq(x,y,label):
    need(digest(x)==digest(y),label)


def curve(path):
    raw = Path(path).read_text()
    block = re.search(r'var thresholds = \[\.\.\.\]int\{([\d,\s]+)\}',raw)
    need(block,'thresholds')
    v = list(map(int,re.findall(r'\d+',block[1])))
    need(len(v)==200 and v[0]==0 and all(a<b for a,b in zip(v,v[1:])),'thresholds')
    return v+[0]


def scale(n,percent):
    return (n*percent+99)//100


def adjust(n,iv,w):
    # Go truncates negative integer division toward zero.
    return (1 if iv>=0 else -1)*(n*abs(iv)*w//10000)


def check_item(item,market):
    if not item['id']:
        eq(item,dict(id='',kind=0,slot=0,qty=0),'empty_gear')
        return
    d=market['items'][str(item['kind'])]
    u,m=item.get('upgrade',0),item.get('misses',0)
    need(type(u) is int and 0<=u<=10 and (not u or d['part'] and item['qty']==1),'upgrade')
    need(type(m) is int and (m==0 or 7<=u<=9 and 1<=m<=4),'misses')
    need(type(item['qty']) is int and 1<=item['qty']<=d['limit'],'qty')


def check_outfit(hero,game,market):
    econ=game['economy']
    actual=dict(hero['stats'])
    pieces=Counter()
    def add(s):
        for k,v in zip(('str','dex','aim','luck'),s):
            actual[k]+=v
    for part,item in econ['gear'].items():
        check_item(item,market)
        d=market['items'][str(item['kind'])]
        need(item['slot']==-1 and part==d['part'] and hero['level']>=d['level'],'equipment')
        if part=='weapon':
            eq(str(hero['type']),d['template'],'weapon_template')
        s=list(d['stats'])
        s[max(range(4),key=s.__getitem__)]+=item.get('upgrade',0)
        add(s)
        if d.get('set'):
            pieces[d['set']]+=1
    sets=[]
    for key,n in sorted(pieces.items()):
        d=market['sets'][key]
        if n>=d['pieces']:
            add(d['stats'])
            sets.append(d)
    eq(econ['sets'],sets,'sets')
    eq(econ['effective'],actual,'effective')
    for k in ('weapon','armor'):
        eq(game[k],econ['gear'].get(k,{}).get('kind',0),k)
    bag=[]
    for src in game['bag']:
        item=dict(src)
        eq(item.pop('name'),market['items'][str(item['kind'])]['name'],'item_name')
        check_item(item,market)
        bag.append(item)
    for item in econ['vault']:
        check_item(item,market)
    return bag


def profile(kind,book,rates):
    name,lv,race=book['pets'][str(kind)]
    role,affinity,*_=ROLES[race]
    rate,pity=book['cores'].get(str(kind),(0,0))
    return dict(kind=kind,name=name,level=lv,race=race,role=role,affinity=affinity,
                core_rate=min(1000,scale(rate,rates['core_percent'])),core_pity=pity)


def check_pet(raw,owner,book,market,rates,thresholds):
    p=dict(raw)
    desc=profile(p['kind'],book,rates)
    for k in ('role','affinity','core_rate','core_pity'):
        eq(p.pop(k),desc[k],k)
    iv,lv=p.get('iv',0),p['level']
    need(type(iv) is int and -8<=iv<=8 and 1<=lv<=200,'iv')
    effective=min(200,owner+2,lv)
    _,_,hp,mp,power=ROLES[desc['race']]
    eq(p.pop('effective_level'),effective,'effective_level')
    eq(p.pop('power_bonus'),adjust(3+effective//2,iv,power),'power_bonus')
    xp=0 if lv==200 else max(10*lv,(thresholds[lv]-thresholds[lv-1]+7)//8)
    eq(p.pop('next_xp'),xp,'pet_next_xp')
    for attr,base,step,w in (('hp',44,6,hp),('mp',18,2,mp)):
        cap=p['max_'+attr]
        need(cap>0 and 0<=p[attr]<=cap,'pet_'+attr)
        n=base+step*effective
        shown=min(cap,n+adjust(n,iv,w))
        eq(p.pop('effective_max_'+attr),shown,'effective_max_'+attr)
        eq(p.pop('effective_'+attr),(p[attr]*shown+cap-1)//cap,'effective_'+attr)
    check_item(p['gear'],market)
    return p


def check_book(pets,book,rates,grants):
    dex=pets['dex']
    eq(dex['total'],len(book['pets']),'pet_total')
    eq(dex['recipes_total'],len(book['recipes']),'recipe_total')
    discovered={str(p['kind']):True for p in dex['pets']}
    eq(dex['pets'],[profile(k,book,rates) for k in sorted(map(int,discovered))],'pet_dex')
    known={str(v['main'])+'+'+str(v['sub']):True for v in dex['recipes']}
    names={'2','85',*discovered,*pets['pity']}
    formulas={}
    for a,b,c,u,v,cost in sorted(book['recipes']):
        direction=f'{a}+{b}'
        if direction in known:
            names.update(map(str,(a,b,c)))
            formulas[direction]=dict(main=a,sub=b,kind=c,main_level=book['pets'][str(a)][1]+2*u,
                sub_level=book['pets'][str(b)][1]+2*v,cost=scale(cost,rates['mix_percent']))
    eq(dex['recipes'],list(formulas.values()),'recipe_dex')
    eq(pets['names'],{k:book['pets'][k][0] for k in names},'names')
    eq(pets['books'],[dict(title=t,quest=q,ready=not q or bool(grants.get(f'quest:{q}')),read=k in known)
                      for t,q,k in VOLUMES],'books')
    return discovered,known,formulas


def check_previews(pets,roster,hero,econ,book,rates,formulas):
    pocket=[p for p in roster if p['place']=='pocket']
    pairs=[(a,b,f"{a['kind']}+{b['kind']}") for a in pocket for b in pocket if a['id']!=b['id']
           and f"{a['kind']}+{b['kind']}" in formulas]
    eq(len(pets['previews']),len(pairs),'preview_count')
    misses,binding={},{}
    for (a,b,key),row in zip(pairs,pets['previews']):
        f=formulas[key]
        n,prior=row['misses'],row['prior_bound']
        need(type(n) is int and 0<=n<=2 and type(prior) is bool and (not prior or n),'mix_pity')
        eq(misses.setdefault(key,n),n,'mix_miss')
        eq(binding.setdefault(key,prior),prior,'mix_bound')
        cost=f['cost']
        wallet=int(hero['gold'])
        level=max(book['pets'][str(f['kind'])][1],(a['level']+b['level'])//2)
        funded=wallet>=cost and econ['bound_gold']>wallet-cost
        chance=100 if n==2 else min(100,scale(80+min(pets['mix_skill'],10),rates['fusion_percent']))
        allowed=bool(pets['near'] and a['hp'] and b['hp'] and not a['gear']['id'] and not b['gear']['id']
                     and a['level']>=f['main_level'] and b['level']>=f['sub_level'] and wallet>=cost)
        expected=dict(main=a['id'],sub=b['id'],kind=f['kind'],level=level,effective_level=min(200,hero['level']+2,level),
            cost=cost,chance=chance,allowed=allowed,bonus=min(12,1+(a['bonus']+b['bonus'])//2),
            bound=bool(prior or a.get('bound') or b.get('bound') or funded),guaranteed=n==2,
            main_required_level=f['main_level'],sub_required_level=f['sub_level'])
        for k,v in expected.items():
            eq(row[k],v,'preview_'+k)
    return misses,binding


def capture(snapshot,catalog,thresholds,*,rates=None):
    """Consume the in-memory world.reset result. Return an ephemeral SQL proof."""
    try:
        rates={**DEFAULT,**(rates or {})}
        c=catalog['catalog']
        market,book=c['market'],c['companions']
        w=snapshot['world']
        hero,game=w['player'],w['game']
        econ,pets=game['economy'],game['pets']
        need(re.fullmatch('[1-9][0-9]{0,18}',hero['id']),'actor')
        lv=hero['level']
        need(1<=lv<=200 and len(thresholds)==201,'level')
        eq(game['max_hp'],100+12*(lv-1),'max_hp')
        eq(game['max_mp'],50+5*(lv-1),'max_mp')
        eq(game['next_xp'],thresholds[lv],'next_xp')
        eq(game['skills']['points'],max(0,lv*2-sum(game['skills']['levels'].values())),'skill_points')
        eq(pets['revive_cost'],rates['revive_gp'],'revive_cost')
        eq(pets['granted'],game['grants'].get('pet',False),'pet_grant')
        raw={k:hero[k] for k in HERO}
        raw.update({k:game[k] for k in STATE})
        raw.update({k:econ[k] for k in ECON})
        raw['bag']=check_outfit(hero,game,market)
        raw.update(skills=game['skills']['levels'],quests=game['quests']['states'],flags=game['quests']['flags'],
                   pity=pets['pity'],mix_skill=pets['mix_skill'])
        raw['pets']=[check_pet(p,lv,book,market,rates,thresholds) for p in pets['list']]
        raw['pet_dex'],raw['recipe_dex'],formulas=check_book(pets,book,rates,game['grants'])
        raw['mix_miss'],raw['mix_bound']=check_previews(pets,raw['pets'],hero,econ,book,rates,formulas)
        eq(set(raw)==set(FIELDS),True,'fields')
        return dict(actor=digest(hero['id']),fields={k:digest(v) for k,v in raw.items()},
            directions=[row[:2] for row in book['recipes']],rules=digest([book,market['items'],market['sets'],thresholds,rates]))
    except Mismatch:
        raise
    except (KeyError,ValueError,AttributeError,TypeError,IndexError,OverflowError):
        raise Mismatch('page_schema') from None


def query_sql(proof):
    """Single SELECT for an identity-guarded, repeatable-read read-only transaction."""
    need(type(proof) is dict and type(proof.get('fields')) is dict and set(proof['fields'])==set(FIELDS),'proof')
    for h in (proof.get('actor'),proof.get('rules'),*proof['fields'].values()):
        need(type(h) is str and HEX.fullmatch(h),'proof_digest')
    dirs=proof['directions']
    need(type(dirs) is list and 1<=len(dirs)<=4096 and all(type(r) in (list,tuple) and len(r)==2
        and all(type(k) is int and 0<k<100000 for k in r) for r in dirs),'directions')
    directions=','.join(f'({a},{b})' for a,b in dirs)
    fields=','.join(f"('{k}','{proof['fields'][k]}')" for k in FIELDS)
    return (Path(__file__).with_name('web_audit.sql').read_text()
            .replace('@ACTOR@',proof['actor']).replace('@DIRECTIONS@',directions).replace('@FIELDS@',fields)).strip()


def verify(proof,rows):
    """Keep only a combined digest. No per-character identifiers in evidence."""
    need(type(rows) is list and len(rows)==1 and type(rows[0]) is dict,'scope')
    r=rows[0]
    need(set(r)=={'errors','saved','collection'},'query_schema')
    need(type(r['errors']) is list and all(type(x) is str and x in FIELDS for x in r['errors']),'query_fields')
    need(r['collection'] is True,'collection_ledger')
    need(not r['errors'],'persisted.'+','.join(sorted(r['errors'])))
    need(type(r['saved']) is str and HEX.fullmatch(r['saved']),'saved')
    return {'format':'v010-web-1','fields':len(FIELDS),
            'digest':digest([proof['actor'],proof['fields'],proof['rules'],r['saved']])}


def compare(before,after):
    for x in (before,after):
        need(type(x) is dict and set(x)=={'format','fields','digest'} and x['format']=='v010-web-1'
            and x['fields']==len(FIELDS) and type(x['digest']) is str and HEX.fullmatch(x['digest']),'evidence')
    eq(before,after,'restored')
    return True
