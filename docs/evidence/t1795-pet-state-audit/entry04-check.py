"""Frozen1013 prelogout /1014 offline /1016 saved-entry audit, stdout only."""
import copy,hashlib,json,struct,sys
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(R/'gateway'))
from entry import map_entry
from protocol import decode_update
from gameplay import inventory_entry,inventory_delta
from pet_lifecycle import PetLifecycle
from pet_view import PetView
from owner_pet_session import _rows
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
sha=lambda b:hashlib.sha256(b).hexdigest()
pins=json.loads((H/'entry04-inputs.json').read_text());inputs={p:(R/p).read_bytes()for p in pins}
for p,b in inputs.items():assert sha(b)==pins[p],p
def data(p):return json.loads(inputs[p])
base='var/daily-loop/'
old=data(base+'prelogout03/state.json');new=data(base+'entry04/state.json');offline=data(base+'offline03/state.json')
reference=data('docs/evidence/t1795-pet-state-audit/recovery03-frozen/recovery03-state.json')
reference_pins=data('docs/evidence/t1795-pet-state-audit/recovery03-inputs.json')
rp='docs/evidence/t1795-pet-state-audit/recovery03-frozen/recovery03-state.json';assert pins[rp]==reference_pins[rp]
states={'prelogout03':old,'entry04':new};proofs={};allrows={};updates=[]
for name,s in states.items():
    epoch=1013 if name=='prelogout03'else 1016
    assert s['epoch']==epoch and s['phase']=='online'and s['ready']and s['connected']
    rows=[json.loads(x)for x in inputs[base+name+'/packets.ndjson'].splitlines()if x.strip()];allrows[name]=rows
    manifest=data(base+name+'/manifest.json')
    for filename,h in manifest['files'].items():assert sha(inputs[base+name+'/'+filename])==h
    assert all(r['epoch']==epoch for r in rows)and all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
    prefix=[r for r in rows if r['received_ms']<=s['bridge_ms']];logical=[];duals=[];i=0
    while i<len(prefix):
        r=prefix[i]
        if r['data'].startswith('46'):
            assert 'redactions'in r and r['redactions']==[] and prefix[i+1]=={k:v for k,v in r.items()if k!='redactions'}
            logical.append((i+1,r));duals.append([i+1,i+2]);i+=2
        else:logical.append((i+1,r));i+=1
    counts=Counter(int(r['data'][:2],16)for _,r in logical)
    rx={int(k[13:]):v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')}
    assert {k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1}
    bodies=[bytes.fromhex(r['data'])for _,r in logical]
    assert all(b[0]in {0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x6a,0x6b,0x6c,0x6d,0x78,0x75,0x77,0x9c,0x85,0xbe}for b in bodies)
    def one(op):
        found=[(line,r,b)for (line,r),b in zip(logical,bodies)if b[0]==op];assert len(found)==1;return found[0]
    l66,r66,b66=one(0x66);l68,r68,b68=one(0x68);decoded=map_entry(b66,r66['received_ms'])
    w=s['world'];role=copy.deepcopy(decoded['player']);role.update(hp=role['stats'][10],max_hp=role['stats'][12])
    initial_role=copy.deepcopy(role);inventory=inventory_entry(b68);initial_inventory=copy.deepcopy(inventory)
    for (line,r),b in zip(logical,bodies):
        if b[0]==0x85:
            before_inventory=copy.deepcopy(inventory);slot,item=inventory_delta(b);assert item is not None
            inventory['pocket'][str(slot)]=item
            updates.append(dict(snapshot=name,line=line,raw=r,kind='85',slot=slot,before=before_inventory['pocket'].get(str(slot)),after=item))
        elif b[0]==0xbe:
            assert len(b)==5;prior=role['gold'];role['gold']=int.from_bytes(b[1:5],'little')
            updates.append(dict(snapshot=name,line=line,raw=r,kind='BE',before=prior,after=role['gold'],delta=role['gold']-prior))
    assert decoded['map']==w['map']=='057'and decoded['clock']==w['clock']
    assert role==w['player']and inventory==w['inventory']
    for op,parse,key in ((0x43,parse_quest_snapshot,'quests'),(0x44,parse_synthesis_techniques,'synthesis_techniques'),(0x4a,skill_list,'skills'),(0x46,skill_points,'skill_points')):
        _,_,b=one(op);assert parse(b)==w[key]
    life=PetLifecycle(epoch);pets=[]
    for (line,r),b in zip(logical,bodies):
        if b[0]!=0x67:continue
        assert r66['received_ms']<=r['received_ms']<=r68['received_ms']
        life.apply(b,epoch,len(pets)+1);v=PetView.from_packet(b).public()['view'];key=f"{v['storage']}:{v['slot']}";q=w['pets'][key]
        assert v=={k:q[k]for k in v}and v['stats']==list(struct.unpack_from('<14H',b,63))
        assert q['origin']['record_hex']==b[1:].hex()and q['origin']['raw_hash']==sha(b[1:])
        pets.append(dict(key=key,line=line,record_hex=b[1:].hex(),stats=v['stats'],level=v['level'],experience=v['experience']))
    assert len(pets)==6 and set(w['pets'])=={f'1:{i}'for i in range(6)}
    assert _rows(life.snapshot()['records'])==w['pets']and life.snapshot()['revision']==w['pet_roster_revision']
    assert w['skill_points']==5
    proofs[name]=dict(epoch=epoch,raw_rows=len(rows),prefix_rows=len(prefix),logical_rows=len(logical),dual46=duals,
        raw66_line=l66,raw68_line=l68,initial_role=initial_role,current_role=role,
        initial_inventory=initial_inventory,pets=pets,capture_tail=[r for r in rows if r['received_ms']>s['bridge_ms']])

assert [u['kind']for u in updates]==['85','BE','85','BE']
assert [(u['slot'],u['after']['item'],u['after']['count'])for u in updates if u['kind']=='85']==[(19,3704,2),(21,3705,2)]
assert [u['delta']for u in updates if u['kind']=='BE']==[-10000,-10000]
rw,ow,nw=reference['world'],old['world'],new['world']
assert proofs['prelogout03']['initial_inventory']==rw['inventory']
expected_inventory=copy.deepcopy(rw['inventory'])
for u in updates:
    if u['kind']=='85':
        assert u['before']is None;expected_inventory['pocket'][str(u['slot'])]=u['after']
assert expected_inventory==ow['inventory']==nw['inventory']
assert len(rw['inventory']['pocket'])==20 and len(nw['inventory']['pocket'])==22
for key in ('skills','skill_points','quests','synthesis_techniques'):assert rw[key]==ow[key]==nw[key]
expected_role=copy.deepcopy(rw['player']);expected_role['gold']-=20000;assert expected_role==ow['player']
oldmoves=[dict(line=i+1,raw=r,decoded=decode_update(bytes.fromhex(r['data'])))for i,r in enumerate(allrows['prelogout03'])
    if r['received_ms']<=old['bridge_ms']and r['data'].startswith('75')]
assert len(oldmoves)==9;last=oldmoves[-1];wire=last['decoded'];latest=old['latest'][0]
assert wire['target']==[104,106]and all(wire[k]==latest[k]for k in ('cell','target','deadline'))and last['raw']['received_ms']==latest['received_ms']
expected_role['cell']=wire['target'];expected_role['entity_id']=nw['player']['entity_id'];assert expected_role==nw['player']
pet_changes=[]
for key,p in ow['pets'].items():
    q=nw['pets'][key];r=rw['pets'][key];assert p['origin']['record_hex']==q['origin']['record_hex']==r['origin']['record_hex']
    fields=PetView.from_packet(b'\x67'+bytes.fromhex(q['origin']['record_hex'])).public()['view']
    assert fields=={k:p[k]for k in fields}=={k:q[k]for k in fields}=={k:r[k]for k in fields}
    pet_changes.append(dict(key=key,changed120B_offsets=[],stats=q['stats'],level=q['level'],experience=q['experience']))
changes={k:dict(before=ow['initial_sections'].get(k),after=nw['initial_sections'].get(k))for k in set(ow['initial_sections'])|set(nw['initial_sections'])if ow['initial_sections'].get(k)!=nw['initial_sections'].get(k)}
assert set(changes)=={'0x68'}
assert ow['shop_operation']['status']=='confirmed'and ow['shop_operation']['item']==3705 and ow['shop_operation']['expected_gold_after']==20921575
assert all(nw[k]is None for k in ('shop_operation','inventory_operation','pet_operation'))and new['pending']is None
assert not nw['player']['effects']and nw['combat']=={'target':None,'events':[]}
def sends(s):return {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')and k!='zone:send:None'}
assert old['packet_counts'].get('zone:send:157')==2 and old['packet_counts'].get('zone:receive:133')==2 and old['packet_counts'].get('zone:receive:190')==2
assert sends(new)=={'zone:send:100':1,'zone:send:105':1}
assert offline['epoch']==1014 and offline['phase']=='offline'and offline['world']is None and not offline['latest']and offline['pending']is None
assert offline['transport']==dict(last_close=dict(epoch=1013,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert offline['packet_counts']==old['packet_counts']
assert nw['player']['level']==22 and nw['player']['experience']=='103639'and nw['player']['gold']==20921575 and nw['player']['free_points']==84
assert nw['player']['stats'][10:14]==[79,15,79,15]
assert nw['pets']['1:1']['stats'][10:14]==[211,62,211,62]
assert nw['inventory']['pocket']['20']['item']==357 and nw['inventory']['pocket']['20']['count']==2
assert nw['inventory']['pocket']['13']['item']==5917 and nw['inventory']['pocket']['13']['count']==1
assert all((R/p).read_bytes()==b for p,b in inputs.items())
print(json.dumps(dict(status='1013_purchases_and_complete_selected_assets_saved_in1016',baseline_declared='7203b954',inputs=pins,
    snapshot_proofs=proofs,purchase_updates=updates,complete_inventory_all_fields_exact=True,
    six_pets120B_exact=True,pet_changes=pet_changes,skills_SP_quests_44_exact=True,
    position_bridge=dict(old_cached_player_cell=ow['player']['cell'],last_original75=last,new_original66_cell=nw['player']['cell'],map='057',old_arrival_inferred=False),
    initial_sections_changes=changes,initial68_boundary='Old cached initial68 has20 slots. Two received85s form22 current slots; new68 directly has those22, not a reconstruction from a new delta.',
    old_shop_operation=ow['shop_operation'],new_operations={k:nw[k]for k in ('shop_operation','inventory_operation','pet_operation')},
    old_sends=sends(old),new_sends=sends(new),normal_close=offline['transport']['last_close'],
    offline_counts_equal_prelogout=True,new_no_business_by_snapshot_counter=True,raw_TX_body_captured=False,
    selected_save_verified=True,SQL_queue_ACK_verified=False,complete_cycle_verified=False,global_vital_rollback_resolved=False,
    limits=['Only frozen prelogout03/entry04/offline03 and prior frozen recovery03 inspected; no later1016 move/sale audited.',
      'New operation fields are empty current-entry state, not a repeat or new confirmation of old purchases.',
      'Normal close and exact new records prove selected reentry persistence, not SQL/queue/long-term durability.',
      'No rawTX or per-HTTP request trace; counters and RX do not establish every send delivery detail.']),ensure_ascii=False,indent=2))
