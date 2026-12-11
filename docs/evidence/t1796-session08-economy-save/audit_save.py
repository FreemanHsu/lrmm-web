"""Independent frozen1046 reentry check; no service access or production imports."""
from pathlib import Path
helper=Path(__file__).resolve().parents[1]/'t1796-session06-economy-save/audit.py'
exec(compile(helper.read_text().split("before=state('postcombat06b')")[0],str(helper),'exec'))
inputs[str(helper.relative_to(ROOT))]=hashlib.sha256(helper.read_bytes()).hexdigest()
phase1=json.loads(read('docs/evidence/t1796-session08-economy-save/result01.json'))
assert inputs['docs/evidence/t1796-session08-economy-save/result01.json']=='2e8cb7280c156764f6a025d612cc75a33a833a34c1bf2c1d01ec44740ec0e80f'
pre=state('prelogout08'); current=state('entry09')
assert inputs['var/daily-loop/prelogout08/state.json']==phase1['input_sha256']['var/daily-loop/prelogout08/state.json']
rows=packets('var/daily-loop/entry09/packets.ndjson')
manifest=json.loads(read('var/daily-loop/entry09/manifest.json'))
assert manifest['epoch']==1046 and manifest['game_posts']==0
for name,sha in manifest['files'].items():assert inputs['var/daily-loop/entry09/'+name]==sha
assert current['epoch']==1046 and current['ready'] and current['connected'] and current['phase']=='online'
assert len(rows)==30 and {r['epoch'] for r in rows}=={1046}
world=current['world'];old=pre['world']
map_id,p=player(only(rows,0x66));assert map_id==world['map']==old['map']=='057'
assert p==world['player']
stored=[key for key in p if key not in ('cell','entity_id')]
assert set(p)==set(old['player']) and all(p[k]==old['player'][k] for k in stored)
archive='docs/evidence/t1794-daily-loop/session08-1038-through-1044-packets.ndjson.gz'
past=packets(archive);assert inputs[archive]==phase1['input_sha256'][archive]
last75=choose([r for r in past if r['epoch']==1044],0x75)[-1];raw=body(last75)
assert len(raw)==9 and list(raw[3:5])==[104,106]
proof=old['owner_motion_eligibility'];assert proof['epoch']==1044 and proof['confirmed'] is True and proof['target']==[104,106]
assert p['cell']==proof['target'] and old['player']['cell']==[177,85]
assert inventory(only(rows,0x68))==world['inventory']==old['inventory']
assert len(world['inventory']['pocket'])==21 and world['inventory']['equipment']=={}
assert world['inventory']['pocket']['19']['count']==2 and world['inventory']['pocket']['19']['item']==3704
assert world['inventory']['pocket']['13']['count']==1 and world['inventory']['pocket']['13']['item']==3705
assert world['inventory']['pocket']['20']['count']==4 and world['inventory']['pocket']['20']['item']==357
pet_proofs={}
for row in choose(rows,0x67):
    b=body(row);assert len(b)==121
    raw_pet=b[1:];key=f'{raw_pet[0]}:{raw_pet[1]}';assert key not in pet_proofs
    sha=hashlib.sha256(raw_pet).hexdigest()
    for state_world in (world,old):
        pet=state_world['pets'][key]
        assert raw_pet.hex()==pet['record_hex'] and sha==pet['raw_hash']
        assert u(raw_pet,2)==pet['resource'] and u(raw_pet,35)==pet['level']
        assert list(struct.unpack_from('<14H',raw_pet,62))==pet['stats']
    pet_proofs[key]=dict(resource=u(raw_pet,2),level=u(raw_pet,35),experience=str(u(raw_pet,37,8)),bytes=120,sha256=sha)
assert len(pet_proofs)==6 and set(pet_proofs)==set(world['pets'])==set(old['pets'])
assert pet_proofs['1:1']['experience']=='128369'
skill=only(rows,0x4a);assert len(skill)==2+8*skill[1]
skills=[dict(zip(('skill','level','allocated_sp'),struct.unpack_from('<BBH',skill,i))) for i in range(2,len(skill),8)]
sp_rows=choose(rows,0x46);assert len(sp_rows)==2 and all(body(row)==bytes.fromhex('460500') for row in sp_rows)
assert len({(row['epoch'],row['received_ms'],row['data']) for row in sp_rows})==1
q=only(rows,0x43);assert len(q)==3+3*u(q,1)
quests={str(u(q,i)):q[i+2] for i in range(3,len(q),3)}
synth=only(rows,0x44);assert len(synth)==22 and synth[:2]==b'\x44\x0a'
decoded=dict(skills=skills,skill_points=5,quests=quests,synthesis_techniques=list(struct.unpack_from('<10H',synth,2)))
for key,value in decoded.items():assert value==world[key]==old[key]
zone_sends={k:v for k,v in current['packet_counts'].items() if k.startswith('zone:send:')}
assert zone_sends=={'zone:send:100':1,'zone:send:105':1}
assert not any(body(row)[0] in (0x75,0x76,0x85,0xbe) for row in rows)
assert p['gold']==26663206 and p['experience']=='119268'
print(json.dumps(dict(status='passed_finite_entry09_save',epoch=1046,map=map_id,player_from_raw66=p,preserved_player_fields=stored,runtime_entity=dict(before=old['player']['entity_id'],after=p['entity_id'],excluded_from_persistence_claim=True),position=dict(last_confirmed75=last75,new_raw66_cell=p['cell'],not_final_old_initial_cell=old['player']['cell']),inventory=dict(full_equality=True,pocket_count=21,equipment_count=0,source19=world['inventory']['pocket']['19'],source13=world['inventory']['pocket']['13'],source20=world['inventory']['pocket']['20']),pets=pet_proofs,other_raw_snapshots=decoded,unique_sp_observations=1,sp_capture_rows=2,zone_sends=zone_sends,game_posts=manifest['game_posts'],input_sha256=inputs,limitations=['Normal reentry only; no SQL or long-term/general durability claim.','Runtime entity ID happens to match; not treated as persisted identity.','Two46 rows same epoch/time/bytes are duplicate capture, not two SP changes.','Prior result01 remains unchanged and pending at its historical first-stage point.']),ensure_ascii=False,indent=2))
