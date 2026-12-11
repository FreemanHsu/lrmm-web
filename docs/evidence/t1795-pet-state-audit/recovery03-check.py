"""Frozen1012 item move and1013 recovery audit. No live files or transport."""
import copy,hashlib,json,struct,sys
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2];F=H/'recovery03-frozen'
sys.path.insert(0,str(R/'gateway'))
from entry import map_entry
from protocol import decode_update
from gameplay import inventory_entry,inventory_delta
from inventory_ops import InventoryMove
from pet_view import PetView
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
sha=lambda b:hashlib.sha256(b).hexdigest()
pins=json.loads((H/'recovery03-inputs.json').read_text())
inputs={p:(R/p).read_bytes()for p in pins}
for p,b in inputs.items():assert sha(b)==pins[p],p
manifest=json.loads((F/'manifest.json').read_text())
for origin,meta in manifest.items():
    p=R/meta['frozen'];assert sha(p.read_bytes())==meta.get('sha256',meta.get('frozen_sha256'))
states={n:json.loads((F/(n+'-state.json')).read_text())for n in ('town-path-refusal03','bag-move03','recovery03')}
before,moved,recovered=[states[n]for n in ('town-path-refusal03','bag-move03','recovery03')]
transition=[json.loads(x)for x in (F/'transition-1012-1013.ndjson').read_bytes().splitlines()]
epochs={epoch:[r for r in transition if r['epoch']==epoch]for epoch in (1012,1013)}
assert len(transition)==66 and [len(epochs[e])for e in (1012,1013)]==[42,24]
assert all(a['received_ms']<=b['received_ms']for a,b in zip(transition,transition[1:]))
for n,e in (('bag-move03',1012),('recovery03',1013)):
    assert [json.loads(x)for x in (F/(n+'-packets.ndjson')).read_bytes().splitlines()]==epochs[e]

def logical(rs):
    out=[];duals=[];i=0
    while i<len(rs):
        r=rs[i]
        if r['data'].startswith('46'):
            assert r.get('redactions')==[]and 'redactions'in r
            assert rs[i+1]=={k:v for k,v in r.items()if k!='redactions'}
            out.append((i+1,r));duals.append([i+1,i+2]);i+=2
        else:out.append((i+1,r));i+=1
    return out,duals
proofs={};initial={}
for name,s in states.items():
    e=s['epoch'];assert e==(1013 if name=='recovery03' else 1012)
    assert s['phase']=='online'and s['ready']is True and s['connected']is True
    prefix=[r for r in epochs[e]if r['received_ms']<=s['bridge_ms']];lr,duals=logical(prefix)
    bodies=[bytes.fromhex(r['data'])for _,r in lr];w=s['world']
    assert all(b[0]in {0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x6a,0x6b,0x6c,0x6d,0x78,0x75,0x77,0x85}for b in bodies)
    def one(op):
        items=[(line,r,b)for (line,r),b in zip(lr,bodies)if b[0]==op];assert len(items)==1;return items[0]
    l66,r66,b66=one(0x66);l68,r68,b68=one(0x68);decoded=map_entry(b66,r66['received_ms'])
    role=copy.deepcopy(decoded['player']);role.update(hp=role['stats'][10],max_hp=role['stats'][12])
    assert role==w['player']and decoded['map']==w['map']=='057'and decoded['clock']==w['clock']
    inventory=inventory_entry(b68);initial[name]=copy.deepcopy(inventory)
    inv_updates=[]
    for (line,r),b in zip(lr,bodies):
        if b[0]==0x85:
            slot,item=inventory_delta(b)
            if item:inventory['pocket'][str(slot)]=item
            else:inventory['pocket'].pop(str(slot),None)
            inv_updates.append(dict(line=line,raw=r,slot=slot,item=item))
    assert inventory==w['inventory']
    for op,parse,key in ((0x43,parse_quest_snapshot,'quests'),(0x44,parse_synthesis_techniques,'synthesis_techniques'),(0x4a,skill_list,'skills'),(0x46,skill_points,'skill_points')):
        _,_,b=one(op);assert parse(b)==w[key]
    life=PetLifecycle(e);petproof=[]
    for (line,r),b in zip(lr,bodies):
        if b[0]!=0x67:continue
        assert r66['received_ms']<=r['received_ms']<=r68['received_ms']
        life.apply(b,e,len(petproof)+1);v=PetView.from_packet(b).public()['view'];key=f"{v['storage']}:{v['slot']}"
        q=w['pets'][key];assert v=={k:q[k]for k in v}
        assert q['origin']['record_hex']==b[1:].hex()and q['origin']['raw_hash']==sha(b[1:])
        assert v['stats']==list(struct.unpack_from('<14H',b,63))
        petproof.append(dict(key=key,line=line,record_hex=b[1:].hex(),stats=v['stats'],level=v['level'],experience=v['experience']))
    assert len(petproof)==6 and set(w['pets'])=={f'1:{i}'for i in range(6)}
    assert _rows(life.snapshot()['records'])==w['pets']and life.snapshot()['revision']==w['pet_roster_revision']
    assert w['skill_points']==5
    proofs[name]=dict(epoch=e,raw_prefix_rows=len(prefix),logical_rows=len(lr),dual46=duals,raw66_line=l66,raw68_line=l68,
        owner=role,pet_records=petproof,inventory_updates=inv_updates,
        capture_tail=[r for r in epochs[e]if r['received_ms']>s['bridge_ms']])

w0,w1,w2=[s['world']for s in (before,moved,recovered)]
protected=('map','player','pets','skills','skill_points','quests','synthesis_techniques','skill_effects','initial_sections')
for key in protected:assert w0[key]==w1[key],key
assert w0['inventory']['equipment']==w1['inventory']['equipment']
source_item=w0['inventory']['pocket']['19'];assert source_item['item']==357 and source_item['count']==2
assert '20'not in w0['inventory']['pocket']
expected=copy.deepcopy(w0['inventory']);expected['pocket']['20']=dict(expected['pocket'].pop('19'),slot=20)
assert expected==w1['inventory']==w2['inventory']
op=w1['inventory_operation'];model=InventoryMove(op['request_id'],19,20,source_item)
pocket=copy.deepcopy(w0['inventory']['pocket']);chain=[]
updates=proofs['bag-move03']['inventory_updates'];assert len(updates)==2
assert [u['raw']['data']for u in updates]==['851300','851401650102000000000000000000']
for u in updates:
    if u['item']:pocket[str(u['slot'])]=u['item']
    else:pocket.pop(str(u['slot']),None)
    result=model.observe(pocket,slot=u['slot']);chain.append(dict(u,result=result))
assert [x['result']for x in chain]==[None,'confirmed']
assert dict(model.public(),status='confirmed')==op
assert w2['inventory_operation']is None and recovered['pending']is None

last75=[dict(line=i+1,raw=r,decoded=decode_update(bytes.fromhex(r['data'])))for i,r in enumerate(epochs[1012])
    if r['received_ms']<=moved['bridge_ms']and r['data'].startswith('75')][-1]
wire=last75['decoded'];assert wire['slot']==0 and wire['target']==[154,91]
assert all(wire[k]==moved['latest'][0][k]for k in ('cell','target','deadline'))
assert last75['raw']['received_ms']==moved['latest'][0]['received_ms']
role=copy.deepcopy(w1['player']);role['cell']=wire['target'];role['entity_id']=w2['player']['entity_id']
assert role==w2['player']
for key in ('map','skills','skill_points','quests','synthesis_techniques'):assert w1[key]==w2[key]
assert not w2['player']['effects']
pet_changes=[]
for key,p in w1['pets'].items():
    q=w2['pets'][key];a=bytes.fromhex(p['origin']['record_hex']);b=bytes.fromhex(q['origin']['record_hex'])
    assert a==b
    fields=PetView.from_packet(b'\x67'+b).public()['view']
    assert fields=={k:p[k]for k in fields}=={k:q[k]for k in fields}
    pet_changes.append(dict(key=key,raw_changed_offsets=[],stats_before=p['stats'],stats_after=q['stats']))
section_changes={k:dict(before=w1['initial_sections'].get(k),after=w2['initial_sections'].get(k))
    for k in set(w1['initial_sections'])|set(w2['initial_sections'])if w1['initial_sections'].get(k)!=w2['initial_sections'].get(k)}
assert set(section_changes)=={'0x68'}
assert initial['bag-move03']==w0['inventory']and initial['recovery03']==w1['inventory']

def sends(s):return {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')and k!='zone:send:None'}
def delta(a,b,prefix):return {k:b.get(k,0)-a.get(k,0)for k in set(a)|set(b)if k.startswith(prefix)and b.get(k,0)!=a.get(k,0)}
send_delta=delta(sends(before),sends(moved),'zone:send:');assert send_delta=={'zone:send:131':1}
rx_delta=delta(before['packet_counts'],moved['packet_counts'],'zone:receive:');assert rx_delta=={'zone:receive:133':2}
assert sends(recovered)=={'zone:send:100':1,'zone:send:105':1}
assert recovered['packet_counts'].get('zone:send:131',0)==0 and recovered['packet_counts'].get('zone:receive:133',0)==0
assert len([r for r in transition if r['data'].startswith('85')])==2
assert epochs[1012]==[r for r in epochs[1012]if r['received_ms']<=moved['bridge_ms']]
lr,_=logical(epochs[1013]);counts=Counter(int(r['data'][:2],16)for _,r in lr)
rx={int(k[13:]):v for k,v in recovered['packet_counts'].items()if k.startswith('zone:receive:')}
assert {k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1}
assert recovered['transport']['last_close']==dict(epoch=1009,complete=True,roles=['login','manager','zone','zone'])
assert w2['player']['level']==22 and w2['player']['experience']=='103639'and w2['player']['gold']==20941575
assert all((R/p).read_bytes()==b for p,b in inputs.items())
print(json.dumps(dict(status='1012_bag_move_and1013_recovery_selected_assets_verified',baseline_declared='dc76bb03',inputs=pins,
    frozen_transition_meta=manifest['var/transition-packets.ndjson'],snapshot_proofs=proofs,
    move_chain=chain,move_receipt=op,same_attempt_business_send_delta=send_delta,same_attempt_RX_delta=rx_delta,
    old_sends=sends(moved),new_attempt_sends=sends(recovered),old_attempt_counters_cumulative_across_entries=True,
    new_attempt_counters_reset=True,new_attempt83_count=0,new_attempt85_count=0,
    frozen_original85_count=2,raw_TX_body_captured=False,
    old_gap_no_additional_send_proven=False,end_to_end_no_duplicate_send_proven=False,
    old_snapshot_to_recovery_raw_no_duplicate85=True,
    position_bridge=dict(old_cached_cell=w1['player']['cell'],last_original75=last75,new66_cell=w2['player']['cell'],new_map='057',old_arrival_inferred=False),
    six_pets120B_exact=True,pet_changes=pet_changes,complete_inventory_all_fields_exact=True,
    exact_non_inventory_assets=True,initial_sections_changes=section_changes,
    initial68_note='Old cached entry68 contains slot19. Two original85s move it; new1013 entry68 directly contains slot20. All other initial sections exact.',
    new_inventory_operation=None,UI_selection_and_disabled_independently_verified=False,
    old_close=recovered['transport']['last_close'],new_online_epoch=1013,
    selected_recovery_verified=True,SQL_queue_or_long_term_save_verified=False,global_vital_rollback_resolved=False,
    limitations=['RX-only archives do not prove absence of sends with no reply. No original TX bytes available.',
      '1012 counters include earlier entries in same attempt; no total1012 RX closure inferred from only1012 rows.',
      'Town->bag within same attempt gives exactly one83 count increment and two85 replies. Old final counters immediately before disconnect are absent.',
      '1013 fresh attempt counts reset; only64/69 observed by snapshot, no83/85. Do not subtract counters across attempts.',
      'Root-observed selection clearing/disabled button and1.5s fault duration lack DOM/timing capture in these inputs.',
      'last_close epoch1009 is attempt start, not last map epoch1012; static run_session attribution retained.']),ensure_ascii=False,indent=2))
