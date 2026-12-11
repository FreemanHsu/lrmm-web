"""Read frozen files only; independent byte decoding, no gateway imports/I/O."""
import collections
import gzip
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[3]
inputs = {}
def read(path):
    data = (ROOT / path).read_bytes()
    inputs[path] = hashlib.sha256(data).hexdigest()
    return gzip.decompress(data) if path.endswith('.gz') else data
def state(name):
    return json.loads(read(f'var/daily-loop/{name}/state.json'))
def packets(path):
    return [json.loads(line) for line in read(path).splitlines() if line]
def u(data, offset, size=2):
    assert len(data) >= offset + size
    return int.from_bytes(data[offset:offset+size], 'little')
def body(row):
    return bytes.fromhex(row['data'])
def choose(rows, opcode):
    return [r for r in rows if body(r)[0] == opcode]
def only(rows, opcode):
    found = choose(rows, opcode)
    assert len(found) == 1, (opcode, len(found))
    return body(found[0])
def item(data, slot):
    assert len(data) == 12
    return dict(slot=slot, item=u(data,0), count=u(data,2), option=data[4], option_level=data[5], duration=u(data,6,4), synergy=data[10], synergy_level=data[11])
def inventory(data):
    assert data[0] == 0x68
    out, offset = {}, 1
    for container, limit in [('pocket',80),('equipment',15)]:
        count=data[offset]; offset+=1; assert count<=limit
        out[container]={}
        for _ in range(count):
            slot=data[offset]; offset+=1; assert slot<limit and str(slot) not in out[container]
            out[container][str(slot)]=item(data[offset:offset+12],slot); offset+=12
    assert offset == len(data)
    return out
def player(data):
    assert data[0] == 0x66 and len(data)>=119
    record=data[7:113]
    stats=list(struct.unpack_from('<14H',record,51))
    out=dict(entity_id=u(data,5),name=record[:13].split(b'\0')[0].decode('gb18030'),type=record[13],cell=list(record[16:18]),level=u(record,18),gold=u(record,20,4),color=u(record,24),experience=str(u(record,26,8)),base_experience=str(u(record,34,8)),next_experience=str(u(record,42,8)),budget=record[50],stats=stats,free_points=u(record,97),nickname=u(record,104),appearance=u(data,113),hp=stats[10],max_hp=stats[12])
    end=data.index(0,117); assert end<134
    out['guild']=dict(id=u(data,115),name=data[117:end].decode('gb18030'),rank=data[end+1])
    effects=data[end+2:]; assert len(effects)==1+2*effects[0]
    out['effects']=[dict(kind=effects[i],slot=effects[i+1]) for i in range(1,len(effects),2)]
    return f'{u(record,14):03d}',out

before=state('postcombat06b'); pre=state('prelogout06'); entry=state('entry07'); offline=state('offline07')
prior_check=json.loads(read('var/daily-loop/entry07-save-check.json'))
session=packets('docs/evidence/t1794-daily-loop/session06-1028-through-1034-packets.ndjson.gz')
rows=[r for r in session if r['epoch']==1034]
saved=packets('var/daily-loop/entry07/packets.ndjson'); assert {r['epoch'] for r in saved}=={1036}
for name,s in [('postcombat06b',before),('prelogout06',pre),('entry07',entry),('offline07',offline)]:
    manifest=json.loads(read(f'var/daily-loop/{name}/manifest.json'))
    for file,sha in manifest['files'].items():
        read(f'var/daily-loop/{name}/{file}')
        assert inputs[f'var/daily-loop/{name}/{file}']==sha

start_map,start_player=player(only(rows,0x66)); inv=inventory(only(rows,0x68))
assert start_map=='057' and start_player['gold']==before['world']['player']['gold']==22870448
assert inv==before['world']['inventory']
for slot in ('13','22'):
    assert inv['pocket'][slot]==dict(slot=int(slot),item=5917,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
gold=start_player['gold']; events=[]
for r in rows:
    data=body(r)
    if data[0]==0x85:
        slot,mode=data[1:3]
        if mode==0:
            assert len(data)==3; removed=inv['pocket'].pop(str(slot)); assert removed['item']==5917
            change=dict(kind='source_removed',slot=slot,item=removed['item'])
        else:
            assert mode==1 and len(data)==15
            inv['pocket'][str(slot)]=item(data[3:],slot)
            change=dict(kind='source_added',record=inv['pocket'][str(slot)])
        events.append(dict(received_ms=r['received_ms'],raw=r['data'],**change))
    elif data[0]==0xbe:
        assert len(data)==5
        value=u(data,1,4);events.append(dict(received_ms=r['received_ms'],raw=r['data'],kind='gold',before=gold,after=value,delta=value-gold));gold=value
assert [e['kind'] for e in events]==['source_removed','gold','source_removed','gold','source_added','gold']
assert [e['delta'] for e in events if e['kind']=='gold']==[1375,1375,-5000]
assert [e['slot'] for e in events if e['kind']=='source_removed']==[13,22]
assert events[-2]['record']==dict(slot=13,item=3705,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert gold==22868198==pre['world']['player']['gold'] and inv==pre['world']['inventory']
sales=pre['shop_sale_operations'];assert len(sales)==2
assert [(o['epoch'],o['item_slot'],o['item'],o['quantity'],o['revenue'],o['status'],o['inventory_observed'],o['gold_received']) for o in sales]==[(1034,slot,5917,1,1375,'confirmed',True,True) for slot in (13,22)]
buy=pre['world']['shop_operation'];assert (buy['epoch'],buy['item'],buy['quantity'],buy['total_price'],buy['status'],buy['inventory_observed'],buy['gold_received'])==(1034,3705,1,5000,'confirmed',True,True)
send_delta={k:pre['packet_counts'].get(k,0)-before['packet_counts'].get(k,0) for k in ('zone:send:158','zone:send:157','zone:send:132')}
assert send_delta=={'zone:send:158':2,'zone:send:157':1,'zone:send:132':0}

saved_map,saved_player=player(only(saved,0x66)); assert saved_map==entry['world']['map']==pre['world']['map']=='057'
assert saved_player==entry['world']['player']
same_fields=[k for k in saved_player if k!='cell']
assert all(saved_player[k]==pre['world']['player'][k] for k in same_fields)
last75=body(choose(rows,0x75)[-1]); assert len(last75)==9
target=list(last75[3:5]); motion=pre['world']['owner_motion_eligibility']
assert motion['epoch']==1034 and motion['confirmed'] is True and motion['target']==target==saved_player['cell']==[104,106]
assert pre['world']['player']['cell']==[176,85] # Initial 1034 entry, not last position.
assert inventory(only(saved,0x68))==entry['world']['inventory']==pre['world']['inventory']

raw_pets={}
for r in choose(saved,0x67):
    data=body(r);assert len(data)==121
    raw=data[1:];key=f'{raw[0]}:{raw[1]}';assert key not in raw_pets
    for s in (pre,entry):
        pet=s['world']['pets'][key]
        assert raw.hex()==pet['record_hex'] and hashlib.sha256(raw).hexdigest()==pet['raw_hash']
        assert u(raw,2)==pet['resource'] and u(raw,35)==pet['level'] and list(struct.unpack_from('<14H',raw,62))==pet['stats']
    raw_pets[key]=dict(resource=u(raw,2),level=u(raw,35),experience=str(u(raw,37,8)),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
assert len(raw_pets)==6 and set(raw_pets)==set(pre['world']['pets'])==set(entry['world']['pets'])
raw_before={f'{body(r)[1]}:{body(r)[2]}':body(r)[1:].hex() for r in choose(rows,0x67)}
assert raw_before=={k:p['record_hex'] for k,p in pre['world']['pets'].items()}

skills=only(saved,0x4a);assert len(skills)==2+8*skills[1]
skill_rows=[dict(zip(('skill','level','allocated_sp'),struct.unpack_from('<BBH',skills,i))) for i in range(2,len(skills),8)]
sp_rows=choose(saved,0x46);assert all(body(r)==bytes.fromhex('460500') for r in sp_rows)
unique_sp={(r['epoch'],r['received_ms'],r['data']) for r in sp_rows};assert len(unique_sp)==1
quests=only(saved,0x43);assert len(quests)==3+3*u(quests,1)
quest_rows={str(u(quests,i)):quests[i+2] for i in range(3,len(quests),3)}
synth=only(saved,0x44);assert len(synth)==22 and synth[1]==10
fields=dict(skills=skill_rows,skill_points=5,quests=quest_rows,synthesis_techniques=list(struct.unpack_from('<10H',synth,2)))
for key,value in fields.items():assert value==entry['world'][key]==pre['world'][key]
assert prior_check['saved_cell']==target and prior_check['six_pet120B_equal'] is True
assert prior_check['inputs']=={'prelogout06':inputs['var/daily-loop/prelogout06/state.json'],'entry07':inputs['var/daily-loop/entry07/state.json']}
assert entry['packet_counts']['zone:send:100']==1 and entry['packet_counts']['zone:send:105']==1
assert {k for k in entry['packet_counts'] if k.startswith('zone:send:')}=={'zone:send:100','zone:send:105'}
assert offline['epoch']==1037 and offline['phase']=='offline' and offline['world'] is None and not offline['ready'] and not offline['connected']
assert offline['transport']['zone_connections']==0 and offline['transport']['last_close']==dict(epoch=1036,complete=True,roles=['login','manager','zone'])
print(json.dumps(dict(status='passed_finite_raw_economy_and_reentry',scope='Frozen read-only data; no SQL/network/browser/game operations',economy=events,send_counter_delta=send_delta,inventory=dict(pocket=len(inv['pocket']),equipment=len(inv['equipment']),all_fields_equal=True),player=saved_player,player_preserved_fields=same_fields,position=dict(last75=last75.hex(),target=target,ignored_initial_cell=pre['world']['player']['cell']),pets=raw_pets,snapshots=fields,raw_sp_capture_rows=len(sp_rows),unique_sp_rows=len(unique_sp),offline_epoch=1037,input_sha256=inputs,limitations=['Receive-side capture has no raw TX9e/9d; send counts and current-epoch receipts corroborate the exact raw85/BE effects.','Identical time/data46 occurs twice in entry capture, one with redactions metadata; one unique observation, not two SP updates.','Six complete pet120B match for this reentry only; no SQL/long-term/general save conclusion.']),ensure_ascii=False,indent=2))
