"""Rebuild static CSV projections and check the checked-in reports without writes by default."""
import argparse
import ast
import csv
from collections import Counter, defaultdict
import io
import json
from pathlib import Path
import re
from snapshot import DB, ZS, IMAGE, RawExt, digest
from maps import inspect
from rows import read

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
STATUSES=['verified','partial','unknown','excluded']
PROJECTION={
 'item':'idx name type price maxCnt require_level equip_type equip_part0 equip_part1 equip_part2 block_part0 block_part1 rank duration duration_type restrict_type',
 'ItemEffectiveData':'item_idx effective_type effective_sub_type effective_value',
 'ItemBox':'idx add_idx rate count',
 'monster':'type name race start_base_level core_rate loot_type skill attack_range mix_restrict',
 'mob':'idx monster_type mobitem_idx move_type agressive sight_range',
 'mobitem':'idx base_money bonus_money',
 'npc':'idx type birth_zone_idx birth_zone_x birth_zone_y move_zone_layernum sell_type sell_ratio barter_item_idx',
 'hero':'type birth_zone_idx birth_zone_layernum make_bonus_item0 make_bonus_item1 make_bonus_item2',
 'Production':'idx doc_idx result_idx result_count money default_pro add_pro opt_slot_cnt '+' '.join(
     f'stuff_{k}{i}' for i in range(1,6) for k in ('idx','count')),
 'event_drop':'idx',
 'LootRankInfo':'loot_type item_type item_rank rank_rate',
 'SkillProperty':'skillIndex name targetClass pkTargetClass targetRangeClass positiveEffect effectIndex effectingStat maxLevel learningGold learningSP',
 'ItemTypeInfo':'item_type gamble_money loot_rate'
}
KEYS={'item':'idx','monster':'type','mobitem':'idx','npc':'idx','zone':'idx','SkillProperty':'skillIndex',
      'LootTypeInfo':'loot_type','ItemTypeInfo':'item_type','ItemRankInfo':'rank','LvMonInfo':'Lv'}
LINKS={
 'hero':{'zone':['birth_zone_idx'],'item':[f'make_bonus_item{i}' for i in range(3)]},
 'zone':{'item':['item_idx','dropitemidx'],'zone':['RootZone']},
 'mob':{'monster':['monster_type'],'mobitem':['mobitem_idx']},
 'monster':{'LootTypeInfo':['loot_type'],'LvMonInfo':['start_base_level'],'SkillProperty':['skill']},
 'npc':{'zone':['birth_zone_idx'],'item':['barter_item_idx']},
 'npc_sale':{'npc':['npc_idx'],'item':['sale_idx']},
 'mix':{'monster':['mainnum','subnum','result']},
 'ItemEffectiveData':{'item':['item_idx']},
 'item':{'SkillProperty':['roll_spell_idx']},
 'ItemBox':{'item':['idx','add_idx']},
 'Itempoweradd':{'item':'helmet armor glove boots arm1 arm2 ring1 ring2 neck'.split()},
 'Production':{'item':['doc_idx','result_idx']+[f'stuff_idx{i}' for i in range(1,6)]},
 'SkillData':{'SkillProperty':['skill_index']},
 'CastleWarInfo':{'zone':['zone_idx'],'npc':['npc_idx'],'monster':['symbol_hench_idx'],'item':['symbol_item_idx']},
 'LootRankInfo':{'LootTypeInfo':['loot_type'],'ItemTypeInfo':['item_type'],'ItemRankInfo':['item_rank']},
 'event_drop':{'zone':['idx']},
}
def asnum(v):
    return int(v) if isinstance(v,str) and re.fullmatch(r'-?\d+',v) else v

def static(fs):
    tables={}
    sources=[]
    for n in fs.names(DB):
        if not n.endswith('.frm'):
            continue
        if n in ('ZoneServerMessage.frm','temp.frm'):
            sources.append(dict(id=n[:-4],source='SNAP:'+DB+n,status='excluded',
                frm=digest(fs.load(DB+n)),reason='ops_notice' if n.startswith('Zone') else 'quarantine'))
            continue
        assert n.startswith('s_')
        records,meta=read(fs,n[:-4])
        sources.append(meta)
        tables[n[2:-4]]=[{k:asnum(v) for k,v in row.items()} for row in records]
    return tables,sources

def compact(v):
    return json.dumps(v,ensure_ascii=False,separators=(',',':')) if isinstance(v,(dict,list)) else v

def csv_text(rows):
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
    writer.writeheader()
    writer.writerows({k:compact(v) for k,v in r.items()} for r in rows)
    return out.getvalue()

def audit(tables,layers,maps):
    lookup={n:{r[key]:r for r in tables[n]} for n,key in KEYS.items()}
    for n in lookup:
        assert len(lookup[n])==len(tables[n])
    dims={int(x['id']):(x['width'],x['height']) for x in maps}
    mix=defaultdict(list)
    for r in tables['mix']:
        mix[r['mainnum'],r['subnum']].append(r['result'])
    duplicate_keys={t:Counter(r['idx'] for r in tables[t]) for t in ('mob','Itempoweradd')}
    sales=Counter((r['npc_idx'],r['sale_type'],r['sale_idx']) for r in tables['npc_sale'])
    skills=Counter((r['skill_index'],r['level']) for r in tables['SkillData'])
    expected={(i,j) for i,r in lookup['SkillProperty'].items() for j in range(1,r['maxLevel']+1)}
    assert set(skills)==expected and max(skills.values())==1
    reviewed={}
    for n in ast.parse((ROOT/'gateway/pet_synthesis_recipes.py').read_text()).body:
        if isinstance(n,ast.Assign) and n.targets[0].id in ('_PAIRS','_ROUTE_PAIRS'):
            reviewed.update(ast.literal_eval(n.value))
    assert len(reviewed)==21 and all(mix.get(pair)==[result] for pair,result in reviewed.items())
    links=defaultdict(Counter)
    output={}
    for t,rows in tables.items():
        if not rows or t=='gate':
            continue
        out=output[t]=[]
        for row in rows:
            off=row['offset']
            issues=[]
            def check(field,target,value):
                key=(t,field,target)
                if value==0:
                    links[key]['zero']+=1
                elif value in lookup[target]:
                    links[key]['resolved']+=1
                else:
                    links[key]['unresolved']+=1
                    issues.append(f'{field}={value}?{target}')
            def layer(z,k,label):
                key=(t,label,'xmp')
                if not k:
                    links[key]['zero']+=1
                elif k in layers.get(z,{}):
                    links[key]['resolved']+=1
                else:
                    links[key]['unresolved']+=1
                    issues.append(f'{label}={z}/{k}?xmp')
            fields=PROJECTION[t].split() if t in PROJECTION else [k for k in row if k!='offset']
            rec=dict(id=f'{t}:{off}',source=f's_{t}@{off}',status='verified')
            rec.update({k:row[k] for k in fields})
            for target,columns in LINKS.get(t,{}).items():
                for field in columns:
                    check(field,target,row[field])
            if any(str(v).startswith('hex:') for v in row.values()):
                issues.append('undecodable_text')
            if t in duplicate_keys and duplicate_keys[t][row['idx']]>1:
                issues.append('duplicate_idx')
            if t=='mob':
                rec['spawns']=[]
                for i in range(6):
                    z,k,rate,wait,interval,life,attack,block,value=[row[key+str(i)] for key in (
                        'zone_idx','birth_zone_layernum','appear_rate','wait_time','interval_time',
                        'life_time','unable_attack_layer','blocking_layer','blocking_value')]
                    check('zone_idx','zone',z)
                    if z or k or rate:
                        rec['spawns'].append([i,z,k,rate,wait,interval,life,attack,block,value])
                        layer(z,k,'birth_zone_layernum')
                        layer(z,attack,'unable_attack_layer')
                        layer(z,block,'blocking_layer')
                if not rec['spawns']:
                    issues.append('no_spawn')
            if t in ('mobitem','event_drop'):
                rec['drops']=[]
                for i in range(10):
                    if t=='mobitem':
                        item,rate,count=[row[key+str(i)] for key in ('item_idx','item_drop_percent','item_drop_count')]
                    else:
                        key=f'item_0{i+1}'
                        item,rate,count=row[key],row[key+'_per'],None
                    check('drop','item',item)
                    if item or rate or count:
                        rec['drops'].append([i,item,rate,count])
                        if not item or not rate or count==0:
                            issues.append(f'incomplete_slot_{i}')
                if t=='event_drop':
                    rec['name_agrees']=int(row['book_name']==lookup['zone'].get(row['idx'],{}).get('name'))
                    if not rec['name_agrees']:
                        issues.append('zone_name_mismatch')
            if t=='hero':
                layer(row['birth_zone_idx'],row['birth_zone_layernum'],'birth_zone_layernum')
            if t=='zone':
                for key in ('revive_zone_layernum','nonPkZoneLayernum','dual_zone_layernum','CollisionLayer'):
                    layer(row['idx'],row[key],key)
            if t=='CastleWarInfo':
                for key in ('attacker_arrival_layer','defenser_arrival_layer'):
                    layer(row['zone_idx'],row[key],key)
            if t=='item' and not isinstance(row['ech_speed_skill'],int):
                issues.append('non_numeric_ech_speed_skill')
            if t=='event':
                issues.append('invalid_calendar_day')
            if t=='mix':
                pair=row['mainnum'],row['subnum']
                rec['reviewed_pair']=int(pair in reviewed)
                if pair in reviewed:
                    assert row['maingrade']==row['subgrade']==0
                assert row['mode']==2 and all(lookup['monster'][v]['mix_restrict']==0 for v in (*pair,row['result']))
                if len(mix[pair])>1:
                    issues.append('conflicting_result' if len(set(mix[pair]))>1 else 'duplicate_pair')
            if t=='npc':
                z=row['birth_zone_idx']
                if not z:
                    issues.append('no_zone')
                elif z in dims:
                    w,h=dims[z]
                    if not (0<=row['birth_zone_x']<w and 0<=row['birth_zone_y']<h):
                        issues.append('out_of_bounds')
                layer(z,row['move_zone_layernum'],'move_zone_layernum')
            if t=='npc_sale':
                key=row['npc_idx'],row['sale_type'],row['sale_idx']
                rec['offer_occurrences']=sales[key]
                npc=lookup['npc'].get(row['npc_idx'],{})
                if npc and npc.get('sell_type')==0:
                    issues.append('npc_sell_type_zero')
            rec.update(status='partial' if issues else 'verified',issues='|'.join(sorted(set(issues))))
            out.append(rec)
    output['references']=[dict(id=f'{a}.{b}->{c}',source='s_'+a,status='partial' if v['unresolved'] else 'verified',
                               total=sum(v.values()),zero=v['zero'],resolved=v['resolved'],unresolved=v['unresolved'])
                          for (a,b,c),v in sorted(links.items())]
    return output

def generate(fs):
    tables,sources=static(fs)
    maps,edges,layers,sample,trace=inspect(fs,tables,ROOT)
    exports=audit(tables,layers,maps)
    exports.update(maps=maps,gates=edges,tables=sources)
    coverage=[]
    for name,rows in sorted(exports.items()):
        statuses=Counter(r['status'] for r in rows)
        assert set(statuses)<=set(STATUSES) and len(set(r['id'] for r in rows))==len(rows)
        coverage.append(dict(category=name,total=len(rows),**{key:statuses[key] for key in STATUSES}))
    files={HERE/(n+'.csv'):csv_text(r) for n,r in exports.items()}
    files[HERE/'coverage.csv']=csv_text(coverage)
    files[HERE/'roundtrip.json']=compact(trace)+'\n'
    inputs={p:digest((ROOT/p).read_bytes()) for p in (
        'web/daily-route.js','gateway/pet_synthesis_recipes.py','tools/map-registered-regions.json','tools/map-frontier.json')}
    files[HERE/'provenance.json']=json.dumps({'REPO':inputs,'SNAP':{ZS+'myzone.cfg':digest(fs.load(ZS+'myzone.cfg'))}},indent=2)+'\n'
    files[ROOT/'server/world/057.json']=compact(sample)+'\n'
    return files

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    fs=RawExt(IMAGE)
    try:
        for path,data in generate(fs).items():
            if args.write:
                path.write_text(data,encoding='utf8')
            else:
                assert path.read_bytes()==data.encode(),path
    finally:
        fs.f.close()
    print('S0-C projections written' if args.write else 'S0-C snapshot replay OK')
