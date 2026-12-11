"""Offline session08 audit; no transport, production imports or file mutations."""
from pathlib import Path
import copy
import json
import hashlib
import gzip
import struct

# Reuse previously reviewed independent byte readers, not its audit execution.
helper = Path(__file__).resolve().parents[1] / 't1796-session06-economy-save/audit.py'
exec(compile(helper.read_text().split("before=state('postcombat06b')")[0],str(helper),'exec'))
inputs[str(helper.relative_to(ROOT))]=hashlib.sha256(helper.read_bytes()).hexdigest()
mapping=json.loads(read('docs/evidence/t1794-daily-loop/recovery-map-session08.json'))
archive_checks={}
for original,record in mapping.items():
    raw=read(record['archive'])
    assert inputs[record['archive']]==record['archive_sha256']
    assert hashlib.sha256(raw).hexdigest()==record['original_sha256']
    archive_checks[original]=record['original_sha256']
entry=state('entry08'); potions=state('potions08'); pre=state('prelogout08'); offline=state('offline08')
for name in ('entry08','potions08','prelogout08','offline08'):
    path=f'var/daily-loop/{name}/state.json'
    assert inputs[path]==mapping[path]['original_sha256']
rows=packets('docs/evidence/t1794-daily-loop/session08-1038-through-1044-packets.ndjson.gz')
assert len(rows)==6122 and min(r['epoch'] for r in rows)==1038 and max(r['epoch'] for r in rows)==1044
economy_rows=[r for r in rows if r['epoch']==1044]
map_id,initial=player(only(economy_rows,0x66)); inv=inventory(only(economy_rows,0x68))
assert map_id=='057' and initial['gold']==potions['world']['player']['gold']==26670456
assert inv==potions['world']['inventory']
gold=initial['gold'];events=[]
for r in economy_rows:
    b=body(r)
    if b[0]==0x85:
        slot,mode=b[1:3];old=inv['pocket'].get(str(slot))
        if mode==0:
            assert len(b)==3 and slot in (21,22)
            assert old==dict(slot=slot,item=5917,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
            del inv['pocket'][str(slot)]
        else:
            assert mode==1 and len(b)==15 and slot in (19,13)
            inv['pocket'][str(slot)]=item(b[3:],slot)
        events.append(dict(received_ms=r['received_ms'],raw=r['data'],kind='inventory',slot=slot,before=copy.deepcopy(old),after=copy.deepcopy(inv['pocket'].get(str(slot)))))
    elif b[0]==0xbe:
        assert len(b)==5
        value=u(b,1,4);events.append(dict(received_ms=r['received_ms'],raw=r['data'],kind='gold',before=gold,after=value,delta=value-gold));gold=value
assert [e['kind'] for e in events]==['inventory','gold']*4
assert [e['slot'] for e in events if e['kind']=='inventory']==[21,22,19,13]
assert [e['delta'] for e in events if e['kind']=='gold']==[1375,1375,-5000,-5000]
assert gold==pre['world']['player']['gold']==26663206 and inv==pre['world']['inventory']
assert inv['pocket']['19']==dict(slot=19,item=3704,count=2,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert inv['pocket']['13']==dict(slot=13,item=3705,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert inv['pocket']['20']['item']==357 and inv['pocket']['20']['count']==4
sales=pre['shop_sale_operations'];assert len(sales)==2
assert [(s['epoch'],s['item_slot'],s['item'],s['quantity'],s['revenue'],s['status'],s['inventory_observed'],s['gold_received']) for s in sales]==[(1044,slot,5917,1,1375,'confirmed',True,True) for slot in (21,22)]
buy=pre['world']['shop_operation'];assert (buy['epoch'],buy['item'],buy['quantity'],buy['total_price'],buy['status'],buy['inventory_observed'],buy['gold_received'])==(1044,3705,1,5000,'confirmed',True,True)
deltas={k:pre['packet_counts'].get(k,0)-potions['packet_counts'].get(k,0) for k in ('zone:send:158','zone:send:157','zone:send:132')}
assert deltas=={'zone:send:158':2,'zone:send:157':2,'zone:send:132':0}
def differences(a,b,path=()):
    if isinstance(a,dict) and isinstance(b,dict):
        out=[]
        for k in sorted(set(a)|set(b)):
            if k not in a or k not in b:out.append(dict(path=list(path+(k,)),before=a.get(k),after=b.get(k)))
            else:out+=differences(a[k],b[k],path+(k,))
        return out
    return [] if a==b else [dict(path=list(path),before=a,after=b)]
inv_diff=differences(entry['world']['inventory'],inv)
assert inv_diff==[dict(path=['pocket','20','count'],before=3,after=4)]
player_diff=differences(entry['world']['player'],pre['world']['player'])
assert {tuple(d['path']) for d in player_diff}=={('cell',),('gold',),('experience',)}
assert pre['world']['player']['experience']=='119268' and entry['world']['player']['experience']=='107568'
assert all(pre['world'][k]==entry['world'][k] for k in ('skills','skill_points','quests','synthesis_techniques'))
last=body(choose(economy_rows,0x75)[-1]);assert len(last)==9 and list(last[3:5])==[104,106]
proof=pre['world']['owner_motion_eligibility'];assert proof['epoch']==1044 and proof['confirmed'] is True and proof['target']==[104,106]
assert pre['world']['player']['cell']==initial['cell'] # Old entry coordinate is not final target.
# Compare final complete six67 independently with current pocket records.
raw_pets={};pet_diffs={}
for r in choose(economy_rows,0x67):
    b=body(r);assert len(b)==121
    p=b[1:];key=f'{p[0]}:{p[1]}';assert key not in raw_pets
    assert p.hex()==pre['world']['pets'][key]['record_hex']
    assert hashlib.sha256(p).hexdigest()==pre['world']['pets'][key]['raw_hash']
    old=bytes.fromhex(entry['world']['pets'][key]['record_hex']);assert len(old)==120
    changed=[dict(offset=i,before=a,after=z) for i,(a,z) in enumerate(zip(old,p)) if a!=z]
    if key!='1:1':assert not changed
    raw_pets[key]=dict(resource=u(p,2),level=u(p,35),experience=str(u(p,37,8)),stats=list(struct.unpack_from('<14H',p,62)),sha256=hashlib.sha256(p).hexdigest())
    pet_diffs[key]=changed
assert len(raw_pets)==6 and set(raw_pets)==set(entry['world']['pets'])==set(pre['world']['pets'])
assert raw_pets['1:1']['resource']==208 and raw_pets['1:1']['level']==23 and raw_pets['1:1']['experience']=='128369'
assert raw_pets['1:1']['stats']==potions['world']['pets']['0:0']['stats']
assert len(choose(economy_rows,0x67))==6
assert offline['epoch']==1045 and offline['phase']=='offline' and offline['world'] is None and not offline['ready'] and not offline['connected']
assert offline['transport']['zone_connections']==0 and offline['transport']['last_close']==dict(epoch=1038,complete=True,roles=['login','manager','zone','zone','zone'])
print(json.dumps(dict(status='passed_session08_economy_and_normal_exit',save_reentry_status='pending_entry09_not_supplied',economy=events,send_counter_delta=deltas,final_gold=gold,final_inventory=inv,entry_to_final_inventory_changes=inv_diff,entry_to_final_player_changes=player_diff,unchanged=['skills','skill_points','quests','synthesis_techniques'],pets=raw_pets,pet120B_changes=pet_diffs,position=dict(last75=last.hex(),target=[104,106],initial_entry_cell=pre['world']['player']['cell']),close=offline['transport']['last_close'],raw_rows=len(rows),archive_checks=archive_checks,input_sha256=inputs,limits=['RX packets plus current receipts/counters, no raw TX9E/9D.','HP purchase no longer current receipt; actual source85+BE and exact inventory replay establish effects.','Active pet origin120B is historical, not current experience. Compare final complete pocket67 instead.','No entry09/save claim, no SQL/network/browser/game actions.']),ensure_ascii=False,indent=2))
