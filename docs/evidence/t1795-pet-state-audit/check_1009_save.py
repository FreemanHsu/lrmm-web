"""Frozen recall02 -> entry03 saved-field audit, no runtime connection."""
import copy,hashlib,json,struct,sys
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(R/'gateway'))
from entry import map_entry,entity_motion
from protocol import decode_update
from pet_lifecycle import PetLifecycle
from pet_view import PetView
from owner_pet_session import _rows
from gameplay import inventory_entry
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
pins=json.loads((H/'1009-save-inputs.json').read_text())
inputs={p:(R/p).read_bytes()for p in pins}
for p,b in inputs.items():assert hashlib.sha256(b).hexdigest()==pins[p],p
def data(p):return json.loads(inputs[p])
def packets(p):return [json.loads(x)for x in inputs[p].splitlines()if x.strip()]
base='var/daily-loop/'
old=data(base+'recall02/state.json');new=data(base+'entry03/state.json')
oldrows=packets(base+'recall02/packets.ndjson');rows=packets(base+'entry03/packets.ndjson')
priorpins=data('docs/evidence/t1795-pet-state-audit/1006-cycle-inputs.json')
for name in ('state.json','packets.ndjson'):
    p=base+'recall02/'+name;assert pins[p]==priorpins[p]
def logical(rs):
    out=[];pairs=[];i=0
    while i<len(rs):
        r=rs[i]
        if r['data'].startswith('46'):
            assert r.get('redactions')==[] and 'redactions'in r
            assert rs[i+1]=={k:v for k,v in r.items()if k!='redactions'}
            pairs.append([i+1,i+2]);out.append((i+1,r));i+=2
        else:out.append((i+1,r));i+=1
    return out,pairs
rxchecks=[]
for folder,s,rs,epoch in (('recall02',old,oldrows,1006),('entry03',new,rows,1009)):
    manifest=data(base+folder+'/manifest.json')
    for name,sha in manifest['files'].items():assert hashlib.sha256(inputs[base+folder+'/'+name]).hexdigest()==sha
    assert s['epoch']==epoch and s['phase']=='online'and s['ready']and s['connected']
    assert all(r['epoch']==epoch for r in rs)and all(a['received_ms']<=b['received_ms']for a,b in zip(rs,rs[1:]))
    prefix=[r for r in rs if r['received_ms']<=s['bridge_ms']];lr,pairs=logical(prefix)
    counts=Counter(int(r['data'][:2],16)for _,r in lr)
    rx={int(k[13:]):v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')}
    assert {k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1}
    rxchecks.append(dict(folder=folder,epoch=epoch,raw_rows=len(rs),prefix_rows=len(prefix),logical_rows=len(lr),dual46=pairs,
        snapshot_bridge_ms=s['bridge_ms'],capture_tail=[dict(line=i+1,**r)for i,r in enumerate(rs)if r['received_ms']>s['bridge_ms']]))
assert len(rows)==112 and rxchecks[1]['capture_tail']==[]
assert len(rxchecks[0]['capture_tail'])==1
tail=rxchecks[0]['capture_tail'][0];motion=entity_motion(bytes.fromhex(tail['data']))
assert tail['data'].startswith('78')and motion['key'].startswith('4:')and motion['key']in old['world']['entities']

owner_moves=[dict(line=i+1,raw=r,decoded=decode_update(bytes.fromhex(r['data'])))for i,r in enumerate(oldrows)
    if r['received_ms']<=old['bridge_ms']and r['data'].startswith('75')]
assert len(owner_moves)==8
last=owner_moves[-1];wire=last['decoded'];oldlatest=old['latest'][0]
assert wire['slot']==oldlatest['slot']==0
assert all(wire[k]==oldlatest[k]for k in ('cell','target','deadline'))
assert last['raw']['received_ms']==oldlatest['received_ms']
assert wire['target']==[214,120]and old['world']['player']['cell']==[196,135]

lr,_=logical(rows);bodies=[bytes.fromhex(r['data'])for _,r in lr]
assert all(b[0]in {0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x6a,0x6b,0x6c,0x6d,0x78}for b in bodies)
def one(op):
    found=[(line,r,b)for (line,r),b in zip(lr,bodies)if b[0]==op];assert len(found)==1;return found[0]
l66,r66,b66=one(0x66);l68,r68,b68=one(0x68);decoded=map_entry(b66,r66['received_ms'])
w,ow=new['world'],old['world'];assert decoded['map']==w['map']==ow['map']=='023'
assert decoded['clock']==w['clock']
role=copy.deepcopy(decoded['player']);role.update(hp=role['stats'][10],max_hp=role['stats'][12]);assert role==w['player']
expected=copy.deepcopy(ow['player']);expected['entity_id']=role['entity_id'];expected['cell']=wire['target']
assert expected==role and role['cell']==[214,120]
assert inventory_entry(b68)==w['inventory']==ow['inventory']
for op,parse,key in ((0x43,parse_quest_snapshot,'quests'),(0x44,parse_synthesis_techniques,'synthesis_techniques'),(0x4a,skill_list,'skills'),(0x46,skill_points,'skill_points')):
    _,_,b=one(op);assert parse(b)==w[key]==ow[key]
section_changes={k:dict(before=ow['initial_sections'].get(k),after=w['initial_sections'].get(k))
    for k in set(ow['initial_sections'])|set(w['initial_sections'])if ow['initial_sections'].get(k)!=w['initial_sections'].get(k)}
assert set(section_changes)=={'0x68'} and not role['effects']
old68=[bytes.fromhex(r['data'])for r in oldrows if r['data'].startswith('68')];assert len(old68)==1
assert ow['initial_sections']['0x68']==dict(bytes=len(old68[0])-1,payload_hex=old68[0][1:].hex())
assert w['initial_sections']['0x68']==dict(bytes=len(b68)-1,payload_hex=b68[1:].hex())
assert len(inventory_entry(old68[0])['pocket'])==18 and len(w['inventory']['pocket'])==20
assert all(w[k]is True for k in ('pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete','synthesis_techniques_complete'))
petrows=[(line,r,b)for (line,r),b in zip(lr,bodies)if b[0]==0x67];assert len(petrows)==6
life=PetLifecycle(1009);petproof=[]
for seq,(line,r,b)in enumerate(petrows,1):
    assert r66['received_ms']<=r['received_ms']<=r68['received_ms']
    life.apply(b,1009,seq);v=PetView.from_packet(b).public()['view'];key=f"{v['storage']}:{v['slot']}"
    previous,current=ow['pets'][key],w['pets'][key]
    raw0=bytes.fromhex(previous['origin']['record_hex']);raw1=b[1:]
    assert raw0==raw1==bytes.fromhex(current['origin']['record_hex'])
    assert hashlib.sha256(raw1).hexdigest()==current['origin']['raw_hash']
    assert v=={k:previous[k]for k in v}=={k:current[k]for k in v}
    assert v['stats']==list(struct.unpack_from('<14H',b,63))
    old_origins=[dict(line=i+1,raw=r)for i,r in enumerate(oldrows)if r['received_ms']<=old['bridge_ms']and r['data']=='67'+raw0.hex()]
    assert len(old_origins)==1
    petproof.append(dict(key=key,prior_original67=old_origins[0],new67_line=line,record_hex=raw1.hex(),
        raw_changed_offsets=[],resource=v['resource'],level=v['level'],experience=v['experience'],stats=v['stats']))
assert set(w['pets'])==set(ow['pets'])=={f'1:{i}'for i in range(6)}
assert _rows(life.snapshot()['records'])==w['pets']and life.snapshot()['revision']==w['pet_roster_revision']
assert w['pet_operation']is None and w['combat']=={'target':None,'events':[]}and new['pending']is None
assert {k:v for k,v in new['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1}
assert w['pets']['1:1']['stats'][10:14]==[211,62,211,62]and w['pets']['1:1']['experience']=='111469'
assert w['inventory']['pocket']['13']['item']==5917 and w['inventory']['pocket']['13']['count']==1
assert w['inventory']['pocket']['19']['item']==357 and w['inventory']['pocket']['19']['count']==2
assert role['level']==22 and role['experience']=='103639'and role['gold']==20941575 and role['free_points']==84 and w['skill_points']==5
assert all((R/p).read_bytes()==b for p,b in inputs.items())
result=dict(status='1006_growth_pickups_recall_to_1009_selected_save_verified',inputs=pins,
    scope='Only frozen recall02 and entry03; no later1009 state or runtime access.',prior_epoch=1006,new_epoch=1009,
    RX_checks=rxchecks,raw66_line=l66,raw68_line=l68,complete_new66_player=role,
    position_bridge=dict(old_cached_player_cell=ow['player']['cell'],last_original75=last,
        old_latest0=oldlatest,new_original66_cell=role['cell'],new_entry_position_verified=True,
        prior_server_arrival_inferred=False),
    six_pets120B_exact=True,pets=petproof,complete_inventory_timers_equipment_equal=True,
    skills_SP_quests_44_equal=True,initial_new67_and_current_projection_equal=True,
    initial_sections_changes=section_changes,
    section68_change_reason='Old initial68 is pre-pickup18-slot wire evidence; old current inventory already has20 slots after real85 updates. New68 directly serializes the same20-slot current inventory. Other initial sections exact.',
    no_regeneration_used_as_save_evidence=True,zero_business_at_entry_snapshot=True,
    saved_acquisitions=[dict(slot=13,item=5917,count=1),dict(slot=19,item=357,count=2)],
    selected_save_verified=True,SQL_or_queue_ACK_verified=False,complete_cycle_verified=False,
    third_battle_death_gap_resolved=False,global_vital_rollback_resolved=False)
print(json.dumps(result,ensure_ascii=False,indent=2))
