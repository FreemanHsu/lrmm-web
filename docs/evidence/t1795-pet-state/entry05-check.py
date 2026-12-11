"""Frozen1022 selected save check. Local pure codecs, stdout only."""
import hashlib,json,struct,sys
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(R/'gateway'))
from entry import map_entry
from gameplay import inventory_entry
from pet_lifecycle import PetLifecycle
from pet_view import PetView
from owner_pet_session import _rows
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
sha=lambda b:hashlib.sha256(b).hexdigest()
pins=json.loads((H/'entry05-inputs.json').read_text());inputs={p:(R/p).read_bytes()for p in pins}
for p,b in inputs.items():assert sha(b)==pins[p],p
def read(p):return json.loads(inputs[p])
old=read('var/daily-loop/revived04/state.json');new=read('var/daily-loop/entry05/state.json')
ref=read('docs/evidence/t1795-pet-state/session04-next-login-reference.json')
assert ref['source_state_sha256']==pins['var/daily-loop/revived04/state.json']
for name in ('revived04','entry05'):
    stem=f'var/daily-loop/{name}/';manifest=read(stem+'manifest.json')
    for f,h in manifest['files'].items():assert sha(inputs[stem+f])==h
s04pins=read('docs/evidence/t1795-pet-state/session04-inputs.json')
for f in ('state.json','packets.ndjson','manifest.json'):
    p=f'var/daily-loop/revived04/{f}';assert pins[p]==s04pins[p]
rows=[json.loads(x)for x in inputs['var/daily-loop/entry05/packets.ndjson'].splitlines()if x.strip()]
assert len(rows)==25 and all(r['epoch']==1022 for r in rows)
assert all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
prefix=[r for r in rows if r['received_ms']<=new['bridge_ms']];tail=rows[len(prefix):]
assert not tail
logical=[];duals=[];i=0
while i<len(prefix):
    r=prefix[i]
    if r['data'].startswith('46'):
        assert r.get('redactions')==[] and 'redactions'in r
        assert prefix[i+1]=={k:v for k,v in r.items()if k!='redactions'}
        duals.append([i+1,i+2]);logical.append((i+1,r));i+=2
    else:logical.append((i+1,r));i+=1
assert duals==[[11,12]]and len(logical)==24
counts=Counter(int(r['data'][:2],16)for _,r in logical)
rx={int(k[13:]):v for k,v in new['packet_counts'].items()if k.startswith('zone:receive:')}
assert {k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1}
assert counts=={0x66:1,0x43:1,0x67:6,0x68:1,0x4a:1,0x46:1,0x44:1,0x6a:12}
def one(op):
    found=[(line,r,bytes.fromhex(r['data']))for line,r in logical if int(r['data'][:2],16)==op]
    assert len(found)==1;return found[0]
w=new['world'];ow=old['world'];line66,r66,b66=one(0x66);line68,r68,b68=one(0x68)
decoded=map_entry(b66,r66['received_ms']);role=decoded['player'];role.update(hp=role['stats'][10],max_hp=role['stats'][12])
assert decoded['map']==w['map']==ow['map']==ref['map']=='057'
assert decoded['clock']==w['clock']
assert role==w['player']==ow['player']==ref['player']
assert inventory_entry(b68)==w['inventory']==ow['inventory']==ref['inventory']
section_lines={}
for op,parse,key in ((0x43,parse_quest_snapshot,'quests'),(0x44,parse_synthesis_techniques,'synthesis_techniques'),(0x4a,skill_list,'skills'),(0x46,skill_points,'skill_points')):
    line,r,b=one(op);assert parse(b)==w[key]==ow[key]==ref[key];section_lines[f'{op:02x}']=line
life=PetLifecycle(1022);pets=[]
for line,r in logical:
    b=bytes.fromhex(r['data'])
    if b[0]!=0x67:continue
    assert len(b)==121 and r66['received_ms']<=r['received_ms']<=r68['received_ms']
    life.apply(b,1022,line);v=PetView.from_packet(b).public()['view'];key=f"{v['storage']}:{v['slot']}"
    p=w['pets'][key];prior=ow['pets'][key];a=bytes.fromhex(prior['origin']['record_hex'])
    assert b[1:]==a==bytes.fromhex(ref['pets'][key]['record120B'])
    assert p['origin']['record_hex']==b[1:].hex()and p['origin']['raw_hash']==sha(b[1:])==ref['pets'][key]['origin_sha256']
    assert v=={k:p[k]for k in v}=={k:prior[k]for k in v}
    assert v['stats']==list(struct.unpack_from('<14H',b,63))==ref['pets'][key]['stats']
    diff={k:dict(before=prior.get(k),after=p.get(k))for k in set(prior)|set(p)if prior.get(k)!=p.get(k)}
    expected={'generation':{'before':2,'after':1}}if key=='1:0'else {'generation':{'before':8,'after':2}}if key=='1:1'else {}
    assert diff==expected
    pets.append(dict(key=key,line=line,record_sha256=sha(b[1:]),changed120B_offsets=[],runtime_differences=diff,
        resource=v['resource'],level=v['level'],XP=v['experience'],stats=v['stats']))
assert len(pets)==6 and set(w['pets'])=={f'1:{i}'for i in range(6)}
assert _rows(life.snapshot()['records'])==w['pets']and life.snapshot()['revision']==w['pet_roster_revision']
assert new['epoch']==1022 and new['phase']=='online'and new['ready']and new['connected']and new['pending']is None
assert new['transport']['zone_connections']==1 and new['transport']['handoffs']==[]
assert new['transport']['last_close']=={'epoch':1016,'complete':True,'roles':['login','manager','zone','zone','zone']}
sends={k:v for k,v in new['packet_counts'].items()if k.startswith('zone:send:')}
assert sends=={'zone:send:100':1,'zone:send:105':1}
assert all(w[k]is None for k in ('pet_operation','inventory_operation','shop_operation'))
assert w['skill_operation']==ow['skill_operation']and w['skill_operation']['epoch']==1019 and w['skill_operation']['prior_session']is True
assert w['combat']=={'target':None,'events':[]}and not w['player']['effects']
assert w['player']['level']==22 and w['player']['experience']=='102368'and w['player']['gold']==20922950
assert w['player']['free_points']==84 and w['skill_points']==5 and w['player']['cell']==[89,108]
assert w['player']['stats'][10:14]==[79,15,79,15]
assert w['inventory']['pocket']['19']['item']==3704 and w['inventory']['pocket']['19']['count']==2
assert w['inventory']['pocket']['21']['item']==3705 and w['inventory']['pocket']['21']['count']==1
assert w['inventory']['pocket']['20']['item']==357 and w['inventory']['pocket']['20']['count']==2 and '13'not in w['inventory']['pocket']
assert w['pets']['1:1']['experience']=='111469'and w['pets']['1:1']['stats'][10:14]==[211,62,211,62]
for p,b in inputs.items():assert (R/p).read_bytes()==b,p
print(json.dumps(dict(status='passed_session04_selected_assets_saved_in_independent1022_login',
    old_epoch=1020,new_epoch=1022,raw_rows=len(rows),logical_rows=len(logical),duplicate46=duals,
    bridge_ms=new['bridge_ms'],first_received_ms=rows[0]['received_ms'],last_received_ms=rows[-1]['received_ms'],
    last_RX_to_snapshot_ms=new['bridge_ms']-rows[-1]['received_ms'],capture_tail=tail,
    input_sha256=pins,raw66_line=line66,raw68_line=line68,other_sections=section_lines,
    original66_clock=decoded['clock'],player_all_fields_exact=True,inventory_all_fields_exact=True,skills_SP_quests_44_exact=True,
    player=w['player'],inventory=w['inventory'],pets=pets,sends=sends,uncaptured_metadata_counts={'65':1,'ce':1},
    operation_state={k:w[k]for k in ('inventory_operation','shop_operation','pet_operation','skill_operation')},
    observed_at_utc=read('var/daily-loop/entry05/manifest.json')['observed_at_utc'],
    selected_next_login_persistence_verified=True,raw_TX_body_captured=False,SQL_or_queue_ACK_verified=False,
    complete_gameplay_cycle=False,global_pet_rollback_resolved=False,
    limits=['Only frozen1022 entry05 inspected; no later route/actions or live source accessed.',
      'Original66/67/68/4A/46 show saved selected assets, not SQL queue ACK or long-term durability.',
      'No96..99 byte exception was needed: all six120B records are exactly equal.',
      'Pet1:0 generation2->1 and1:1 generation8->2 are runtime roster reconstruction; no wire-byte change.',
      'Skill receipt remains prior_session epoch1019; it is not a new cast or1022 transaction ACK.',
      'Normal1022 sends only64/69 in counters; no originalTX bodies were captured.',
      'Session04 owner fight failed; this persistence check does not turn it into a completed combat loop.']),ensure_ascii=False,indent=2))
