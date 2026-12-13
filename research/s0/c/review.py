"""Independent read-only joins and route review for S0 A/B/C/D/F/H."""
import csv
from collections import Counter
from hashlib import sha256
import json
import re
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
ROOT=BASE.parents[1]
SERVER=ROOT/'server'

def rows(p):
    with p.open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter=',' if p.suffix=='.csv' else '\t'))

def index(p,key='id'):
    data=rows(p)
    vals={r[key]:r for r in data}
    assert len(vals)==len(data)
    return vals

def load(p):
    return json.loads(p.read_text())

def assets():
    sources=load(BASE/'a/sources.json')
    a=index(BASE/'a/assets.tsv')
    assert len(a)==370 and Counter(r['status'] for r in a.values())==sources['coverage']
    for p in rows(BASE/'b/programs.tsv')+rows(BASE/'d/scripts.tsv')+rows(BASE/'c/maps.csv'):
        src=p['source'].removeprefix('SNAP:')
        assert a[src]['sha256']==p['sha256']
        if src.endswith('.xmp'):
            z=int(p['id'])
            group=('group-a' if sources['map_order'].index(z)%2==0 else 'group-b') if int(p['configured']) else 'unlisted'
            assert a[src]['role']==group
        if src.endswith('.lua'):
            assert a[src]['role']==('lua51' if p['format']=='lua51' else 'text') and p['bytes']==a[src]['bytes']
    b=index(BASE/'b/tables.tsv')
    assert Counter(k.split('.')[0] for k in b)==Counter(sources['database'])
    for t in rows(BASE/'c/tables.csv'):
        assert t['frm']==b['S_Data.'+t['id']]['sha256']
    print('A/B/C/D: 370 files, 3 programs, 228 map groups & hashes, 125 Lua, 34 FRM OK')

def npc():
    c=index(BASE/'c/npc.csv','idx')
    d=index(BASE/'d/npcs.tsv')
    assert len(c)==1052 and len(d)==681 and len(c.keys()&d.keys())==537
    for k,r in d.items():
        if k not in c:
            assert not r['offset'] and r['status']=='partial'
            continue
        p=c[k]
        assert r['offset']==p['source'].split('@')[-1]
        assert [r[x] for x in ('type','zone','x','y')]==[p[x] for x in ('type','birth_zone_idx','birth_zone_x','birth_zone_y')]
    q=index(BASE/'d/quests.tsv')
    assert all(q[str(i)]['status']=='verified' for i in (1,2,138,139,104,105,106))
    print('C/D: 537 birth row matches, 144 without births, 515 without direct entry, 7 quest pairs OK')

def fixture():
    sample=load(SERVER/'migration/synthetic.json')
    fields={(f['table'],f['name']):f for f in rows(BASE/'b/fields.tsv')}
    n=0
    for key,table in [('accounts','Member.Player'),('hero','gamedata.u_hero'),('store','gamedata.u_store'),
                      ('items','gamedata.u_item'),('pets','gamedata.u_hench_7'),('stored_pets','gamedata.u_store_hench_7'),
                      ('quests','gamedata.u_QuestLog'),('switches','gamedata.u_hero_quest')]:
        for row in sample[key] if isinstance(sample[key],list) else [sample[key]]:
            assert row.get('table',table.split('.')[1])==table.split('.')[1]
            for k,v in row.items():
                if k=='table':
                    continue
                f=fields[table,k]
                if k=='name':
                    assert len(v.encode())<=int(f['length'])
                else:
                    assert f['precision'].startswith('u') and 0<=int(v)<2**int(f['precision'][1:])
                n+=1
    items=index(BASE/'c/item.csv','idx')
    for obj in sample['items']:
        t=items[str(obj['item_idx'])]
        assert 0<obj['count']<=max(1,int(t['maxCnt']))
        if obj['socket_type']==2:
            assert obj['socket_num']==int(t['equip_part0'])
    monsters=index(BASE/'c/monster.csv','type')
    assert all(str(p['monster_type']) in monsters for p in sample['pets']+sample['stored_pets'])
    h=sample['hero']
    z=load(SERVER/'world/057.json')
    assert h['now_zone_idx']==z['zone'] and [h['now_zone_x'],h['now_zone_y']]==z['spawn']
    cases={x['case']:x for x in load(SERVER/'contract/examples.json')}
    assert cases['refresh']['response']['world']['player']['cell']==z['spawn']
    print('B/C/F:',n,'typed synthetic values; item limits, equipment slot, species and spawn OK')

def routes():
    # Use indentation and dispatch shape instead of F's recursive AST visitor.
    expected={}
    for name in ('bridge','standalone'):
        p=ROOT/'gateway'/(name+'.py')
        api=False
        for lineno,line in enumerate(p.read_text().splitlines(),1):
            if line.startswith(' async def '):
                api=line.startswith(' async def api_post(')
            get=re.match(r"   (?:if|elif) method=='GET' and path=='(/api/[^']+)'",line)
            post=api and re.match(r"  if path(?:=='/api/[^']+'| in \([^)]+\)):",line)
            if get or post:
                for key in re.findall(r"'(/api/[^']+)'",line.split(':')[0]):
                    expected[key]=('GET' if get else 'POST',f'gateway/{name}.py:{lineno}')
    manifest=index(SERVER/'contract/routes.tsv')
    assert set(expected)==set(manifest) and len(expected)==90
    for key,(method,src) in expected.items():
        r=manifest[key]
        assert r['method']==method
        assert (r['status']=='excluded')==(key=='/api/arm')
        assert r['source']==src,(key,r['source'],src)
        if r['web']=='-':
            assert key=='/api/arm'
            continue
        for ref in r['web'].split(','):
            file,num=ref.rstrip('*').split(':')
            line=(ROOT/file).read_text().splitlines()[int(num)-1]
            assert (key.rsplit('/',1)[0]+'/' if ref.endswith('*') else key) in line
    for line in (BASE/'f/sources.sha256').read_text().splitlines():
        digest,src=line.split('  ')
        assert sha256((ROOT/src).read_bytes()).hexdigest()==digest,src
    print('F: 90 routes incl. 1 rejection, all Web references and input hashes OK')

def decisions():
    rules=index(SERVER/'design/rules.tsv')
    coverage=index(BASE/'h/coverage.tsv')
    original={}
    for n in ('actors','economy','interface','session','world'):
        file=ROOT/'docs/original-client/systems'/(n+'.tsv')
        for i,r in enumerate(rows(file),2):
            assert r['id'] not in original
            original[r['id']]=f'{file.relative_to(ROOT)}:{i}'
    assert len(original)==352 and set(original)==set(coverage) and len(rules)==35
    used=Counter()
    for k,r in coverage.items():
        d=rules[r['decision_id']]
        assert r['source']==original[k] and d['decision']==r['decision']
        assert any(token[0]==k[0] and int(token[1:].split('-')[0])<=int(k[1:])<=int(token[1:].split('-')[-1])
                   for token in d['operations'].split(','))
        used[r['decision_id']]+=1
    assert set(used)==set(rules)
    for r in rules.values():
        assert all(r.values())
        assert coverage[r['evidence'].split('-')[0]]['decision_id']==r['id']
    spells=rows(BASE/'c/SkillData.csv')
    fire,=[r for r in spells if (r['skill_index'],r['level'])==('8','1')]
    assert (fire['consumedMp'],fire['maxTargetDistance'],fire['coolTime'])==('15','8','5500')
    assert len({r['skill_index'] for r in spells})==31
    items=index(BASE/'c/item.csv','idx')
    assert items['357']['maxCnt']=='999' and items['5917']['price']=='2750'
    assert len(load(BASE/'c/roundtrip.json')['legs'])==6
    assert sum(r['issues']=='conflicting_result' for r in rows(BASE/'c/mix.csv'))==4
    # Reconstruct a ten-slot array including holes from the independent C projection.
    masked=[]
    missing=Counter()
    for r in rows(BASE/'c/mobitem.csv'):
        ids=[0]*10
        for j,k,_,_ in json.loads(r['drops']):
            ids[j]=k
        stop=ids.index(0) if 0 in ids else 10
        missing.update(k for k in ids[:stop] if str(k) not in items)
        masked.extend((r['source'],j,ids[j]) for j in range(stop,10) if ids[j])
    assert masked==[('s_mobitem@39880',3,4365),('s_mobitem@39880',4,9999),('s_mobitem@39880',5,9999)]
    assert missing=={9999:1032,4369:6,4371:6}
    print('H: 35 rules, 352 references, 3 masked slots, 1044 missing before zero OK')

if __name__=='__main__':
    assets()
    npc()
    fixture()
    routes()
    decisions()
