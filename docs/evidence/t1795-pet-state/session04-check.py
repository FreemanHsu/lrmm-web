"""Frozen session04 only; pure local replay, stdout JSON, no transport or writes."""
import copy,gzip,hashlib,json,struct,sys
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(R/'gateway'))
from entry import map_entry,entity_entry
from gameplay import inventory_entry,inventory_delta,attack_event
from pet_lifecycle import PetLifecycle
from pet_view import PetView
from pet_summon import PetSummon
from pet_recall import PetRecall
from owner_pet_session import _rows
from player_growth import player_growth_notice
from skills import skill_list,skill_points
from skill_cast import skill_alarm
from skill_effects import skill_effects
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
sha=lambda b:hashlib.sha256(b).hexdigest()
pins=json.loads((H/'session04-inputs.json').read_text());inputs={p:(R/p).read_bytes()for p in pins}
for p,b in inputs.items():assert sha(b)==pins[p],p
names=('practice-entry04','summon04','mp-deficit04','mp-use04','approach04','owner-death04','revived04','offline04')
states={n:json.loads(inputs[f'var/daily-loop/{n}/state.json'])for n in names}
archive='docs/evidence/t1794-daily-loop/session04-1016-through-1020-packets.ndjson.gz'
raw=gzip.decompress(inputs[archive]);rows=[json.loads(x)for x in raw.splitlines()if x.strip()]
assert len(rows)==1741 and Counter(r['epoch']for r in rows)=={1016:100,1017:497,1018:317,1019:797,1020:30}
assert all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
logical=[];duals=[];npc_duals=[];i=0
while i<len(rows):
    r=rows[i]
    if i==31:
        assert r==rows[i+1] and r['data']=='9c10010232'and r['epoch']==1016
        npc_duals.append([i+1,i+2]);logical.append((i+1,r));i+=2
    elif r['data'].startswith('46'):
        assert r.get('redactions')==[] and 'redactions'in r
        assert rows[i+1]=={k:v for k,v in r.items()if k!='redactions'}
        duals.append([i+1,i+2]);logical.append((i+1,r));i+=2
    else:logical.append((i+1,r));i+=1
assert len(duals)==5
capture=[]
for n,s in states.items():
    stem=f'var/daily-loop/{n}/';manifest=json.loads(inputs[stem+'manifest.json'])
    for file,h in manifest['files'].items():assert sha(inputs[stem+file])==h
    local=[json.loads(x)for x in inputs[stem+'packets.ndjson'].splitlines()if x.strip()]
    captured_epoch=1016 if n=='offline04'else s['epoch']
    matching=[r for r in rows if r['epoch']==captured_epoch]
    assert matching[:len(local)]==local
    prefix=[(line,r)for line,r in logical if r['received_ms']<=s['bridge_ms']]
    counts=Counter(int(r['data'][:2],16)for _,r in prefix)
    rx={int(k[13:]):v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')}
    difference={f'{k:02x}':rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}
    assert difference=={'65':2 if s['epoch']==1019 else 3,'ce':4 if s['epoch']==1019 else 5,'b1':1 if s['epoch']==1019 else 2},(n,difference)
    capture.append(dict(snapshot=n,epoch=s['epoch'],local_rows=len(local),local_packet_epoch=captured_epoch,
        local_capture_tail=[r for r in local if r['received_ms']>s['bridge_ms']],archive_prefix_rows=sum(r['received_ms']<=s['bridge_ms']for r in rows),
        uncaptured_metadata_counts=difference,zone_sends={k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}))

trace=[];proofs=[];entry_proofs=[];hits=[];entity_states=[];ignored_preentry=[];life=None;role=None
inventory=None;skills=None;sp=None;quests=None;tech=None;epoch=None;entities={};combat=[];summon=None;recall=None
def assert_snapshot(n):
    w=states[n]['world']
    assert role==w['player'],(n,'player',role,w['player'])
    assert inventory==w['inventory'],(n,'inventory')
    assert skills==w['skills']and sp==w['skill_points']and quests==w['quests']and tech==w['synthesis_techniques']
    assert _rows(life.snapshot()['records'])==w['pets'],(n,'pets')
    assert life.snapshot()['revision']==w['pet_roster_revision']
    assert combat==w['combat']['events'],(n,'combat')
    proofs.append(dict(snapshot=n,epoch=epoch,complete_player_inventory_skills_SP_quests_44_and_six_pet_projection_exact=True,
        owner=dict(level=role['level'],XP=role['experience'],GP=role['gold'],stats=role['stats']),
        pets=[dict(key=k,resource=p['resource'],level=p['level'],XP=p['experience'],stats=p['stats'],
            origin120B=p['origin']['record_hex'])for k,p in w['pets'].items()]))
cutoffs={max(line+(r['data'].startswith('46'))for line,r in logical if r['received_ms']<=s['bridge_ms']):n
    for n,s in states.items()if n!='offline04'}
for line,r in logical:
    b=bytes.fromhex(r['data']);op=b[0];t=r['received_ms'];event=dict(line=line,epoch=r['epoch'],received_ms=t,data=r['data'])
    if r['epoch']!=epoch:
        epoch=r['epoch'];life=PetLifecycle(epoch);role=None;entities={};combat=[];summon=None;recall=None
    if op==0x66:
        d=map_entry(b,t);role=d['player'];role.update(hp=role['stats'][10],max_hp=role['stats'][12])
        entry_proofs.append(dict(event,map=d['map'],player=copy.deepcopy(role),pets=[]))
    elif op in (0x67,0x8f,0x8e,0x53)or op in (0xbc,0xbd,0xb6,0xb8)and b[1]<3:
        if role is None:
            ignored_preentry.append(event);continue
        before=copy.copy(life)
        if op==0x8f:summon=PetSummon(states['summon04']['world']['pet_operation']['request_id'],1,0,life)
        if line==1738:recall=PetRecall(states['revived04']['world']['pet_operation']['request_id'],0,life)
        life.apply(b,epoch,line)
        if summon is not None and line in (1051,1052):
            outcome=summon.observe(b,before,life,epoch,line);trace.append(dict(event,kind='summon',outcome=outcome))
            if outcome=='confirmed':assert dict(summon.public(),status=outcome)==states['summon04']['world']['pet_operation']
        if recall is not None:
            outcome=recall.observe(b,before,life,epoch,line);trace.append(dict(event,kind='recall',outcome=outcome))
            if outcome=='confirmed':assert dict(recall.public(),status=outcome)==states['revived04']['world']['pet_operation']
        if op==0x67:
            assert len(b)==121
            v=PetView.from_packet(b).public()['view'];assert v['stats']==list(struct.unpack_from('<14H',b,63))
            entry_proofs[-1]['pets'].append(dict(line=line,key=f"{v['storage']}:{v['slot']}",record120B=b[1:].hex(),view=v))
    elif op==0x68:
        inventory=inventory_entry(b);entry_proofs[-1].update(inventory_line=line,inventory=copy.deepcopy(inventory))
    elif op==0x4a:skills=skill_list(b)
    elif op==0x46:sp=skill_points(b)
    elif op==0x43:quests=parse_quest_snapshot(b)
    elif op==0x44:tech=parse_synthesis_techniques(b)
    elif op==0xbd and b[1]==3:
        assert len(b)==5 and b[2]<14;idx=b[2];value=int.from_bytes(b[3:5],'little');prior=role['stats'][idx];role['stats'][idx]=value
        if idx==10:role['hp']=value
        if idx==12:role['max_hp']=value
        trace.append(dict(event,kind='owner_BD',index=idx,before=prior,after=value))
    elif op==0xbc and b[1]==3:
        assert len(b)==33;stats=list(struct.unpack_from('<14H',b,2));prior=copy.deepcopy(role)
        role.update(stats=stats,free_points=int.from_bytes(b[30:32],'little'),budget=b[32],hp=stats[10],max_hp=stats[12])
        trace.append(dict(event,kind='owner_BC',before=prior,after=copy.deepcopy(role)))
    elif op in (0xb6,0xb8):
        prior=copy.deepcopy(role);role.update(player_growth_notice(b));trace.append(dict(event,kind='owner_growth',before=prior,after=copy.deepcopy(role)))
    elif op==0xbe:
        prior=role['gold'];role['gold']=int.from_bytes(b[1:5],'little');trace.append(dict(event,kind='GP',before=prior,after=role['gold']))
    elif op==0x85:
        slot,item=inventory_delta(b);prior=copy.deepcopy(inventory['pocket'].get(str(slot)))
        if item is None:inventory['pocket'].pop(str(slot),None)
        else:inventory['pocket'][str(slot)]=item
        trace.append(dict(event,kind='inventory',slot=slot,before=prior,after=item))
    elif op in (0x6a,0x6b,0x6c):
        e=entity_entry(b);entities[e['key']]=e
    elif op==0x6d:
        identity=int.from_bytes(b[1:3],'little');entities.pop(f'{identity>>13}:{(identity>>3)&1023}',None)
    elif op==0x6e:
        identity=int.from_bytes(b[1:3],'little');key=f'{identity>>13}:{identity&8191}';entity_states.append(dict(event,key=key,status=b[3],cell=list(b[4:6])))
        if identity==(3<<13|role['entity_id']):
            role['status']=b[3]
            if b[3]==1:role['hp']=0;role['stats'][10]=0;role['cell']=list(b[4:6])
    elif op in (0x7b,0x7c):
        hit=attack_event(b,role['entity_id']);hit['received_ms']=t;combat.append(hit)
        target=entities.get(hit['target']);source=entities.get(hit['source'])
        hits.append(dict(event,decoded=hit,target_before=copy.deepcopy(target),source=copy.deepcopy(source)))
        if target and target.get('hp')is not None:target['hp']=max(0,target['hp']-hit['damage'])
    elif op==0x99:trace.append(dict(event,kind='skill_alarm',decoded=skill_alarm(b),redactions=r.get('redactions')))
    elif op==0x45:trace.append(dict(event,kind='skill_effect',decoded=skill_effects(b)))
    elif op not in (0x75,0x77,0x78,0x9c,0xb0):raise AssertionError(hex(op))
    end=line+1 if op==0x46 else line
    if end in cutoffs:assert_snapshot(cutoffs[end])
assert len(proofs)==7
entry_pet_changes=[]
base_pets={p['key']:p for p in entry_proofs[0]['pets']}
for e in entry_proofs[1:]:
    for p in e['pets'][:6]:
        key='1:1'if p['key']=='0:0'else p['key'];prior=base_pets[key]
        a=bytes.fromhex(prior['record120B']);b=bytes.fromhex(p['record120B'])
        changes=[dict(offset=i,before=x,after=y)for i,(x,y)in enumerate(zip(a,b))if x!=y]
        expected_offsets=[] if e['epoch']==1017 else [0,1,61,96,97]if p['key']=='0:0'else [96,97,98,99]
        assert [x['offset']for x in changes]==expected_offsets
        for k in prior['view']:
            if p['key']=='0:0'and k in ('storage','slot','budget','time'):continue
            assert prior['view'][k]==p['view'][k],(e['epoch'],key,k)
        entry_pet_changes.append(dict(epoch=e['epoch'],line=p['line'],from_key=key,to_key=p['key'],changes=changes))
initial=states['practice-entry04']['world'];final=states['revived04']['world'];dead=states['owner-death04']['world']
expected=copy.deepcopy(initial['inventory']);expected['pocket']['21']['count']=1
assert final['inventory']==dead['inventory']==expected
assert expected['pocket']['19']['item']==3704 and expected['pocket']['19']['count']==2
assert expected['pocket']['20']['item']==357 and expected['pocket']['20']['count']==2 and '13'not in expected['pocket']
assert final['player']['experience']=='102368' and int(initial['player']['experience'])-int(final['player']['experience'])==1271
expected_role=copy.deepcopy(initial['player']);expected_role.update(experience='102368',cell=[89,108])
assert expected_role==final['player']and final['map']=='057'
pet_diffs=[]
for key,p in initial['pets'].items():
    q=final['pets'][key];a=bytes.fromhex(p['origin']['record_hex']);b=bytes.fromhex(q['origin']['record_hex'])
    changes=[i for i,(x,y)in enumerate(zip(a,b))if x!=y]
    assert not changes,(key,changes)
    va=PetView.from_packet(b'\x67'+a).public()['view'];assert va=={k:q[k]for k in va}
    pet_diffs.append(dict(key=key,record120B_exact=True,changed_offsets=changes,stats=q['stats'],XP=q['experience']))
assert final['pets']['1:1']['stats'][10:14]==[211,62,211,62]and final['pets']['1:1']['experience']=='111469'
assert len(hits)==12 and all(h['decoded']['source']=='3:22'and h['decoded']['target']=='4:77'and h['target_before']['resource']==153 for h in hits[::2])
assert all(h['decoded']['source']=='4:77'and h['decoded']['target']=='3:22'for h in hits[1::2])
assert len(entity_states)==6 and all(e['key']=='3:22'for e in entity_states)and [e['status']for e in entity_states]==[0,0,0,0,0,1]
assert all(int(r['data'][:2],16)not in (0x70,0x71,0x87,0xb8,0xba)for r in rows)
growth=[x for x in trace if x['kind']=='owner_growth'];assert len(growth)==1 and growth[0]['line']==1617
mp=[x for x in trace if x['kind']=='owner_BD'and x['index']==11]
assert [x['after']for x in mp]==[3,4,5,6,7,8,9,10,11,12,13,15,0]and mp[0]['before']==15
hp=[x for x in trace if x['kind']=='owner_BD'and x['index']==10]
assert [x['after']for x in hp]==[64,49,33,17,3,0]
assert states['mp-use04']['world']['inventory_operation']['state_before']=={'before':13,'maximum':15,'expected_after':15}
assert states['mp-use04']['world']['inventory_operation']['status']=='confirmed'
assert final['skill_operation']['prior_session']is True and final['inventory_operation']is None
off=states['offline04'];assert off['epoch']==1021 and off['phase']=='offline'and off['world']is None and not off['latest']and off['pending']is None
assert off['packet_counts']==states['revived04']['packet_counts']
assert off['transport']['last_close']=={'epoch':1016,'complete':True,'roles':['login','manager','zone','zone','zone']}
assert [x['outcome']for x in trace if x['kind']=='recall']==[None,None,None,'confirmed']
assert [x['outcome']for x in trace if x['kind']=='summon']==[None,'confirmed']
assert off['packet_counts']['zone:send:140']==off['packet_counts']['zone:send:141']==off['packet_counts']['zone:send:152']==off['packet_counts']['zone:send:132']==off['packet_counts']['zone:send:122']==off['packet_counts']['zone:send:192']==1
for p,b in inputs.items():assert (R/p).read_bytes()==b,p
print(json.dumps(dict(status='passed_frozen_session04_selected_asset_and_raw_replay',baseline_declared='22546c3b',
    compressed_sha256=pins[archive],decompressed_sha256=sha(raw),raw_rows=len(rows),logical_rows=len(logical),epoch_counts=dict(Counter(r['epoch']for r in rows)),dual46=duals,duplicate9c=npc_duals,
    capture_checks=capture,snapshot_proofs=proofs,entry_proofs=entry_proofs,entry_pet_byte_changes=entry_pet_changes,asset_and_control_trace=trace,hits=hits,entity_states=entity_states,
    ignored_pre66_pet_BC=ignored_preentry,pet_start_end=pet_diffs,owner_death_archive_tail=[dict(line=i+1,raw=r)for i,r in enumerate(rows)if r['epoch']==1019 and r['received_ms']>states['owner-death04']['bridge_ms']],
    owner_mp_cost=12,mp_item_delta=-1,owner_XP_loss=1271,HP_item_count=2,pet_XP_delta=0,GP_delta_practice_to_revived=0,
    raw_TX_captured=False,independent_next_login_save_verified=False,complete_cycle=False,
    limits=['Raw receive evidence plus cumulative gateway send counts; no original TX body or per-HTTP call trace.',
      'offline04/packets.ndjson is old epoch1016 (100 rows); final closure is from whole five-epoch archive and unchanged revived/offline counters.',
      'Revival epoch1020 is a normal map/session handoff, not an independent logout/login persistence check.',
      'No enemy death6E, positive XP/GP settlement, drop or pickup observed; owner attack failed. Enemy later visibility removal is not death.',
      '99 bytes6..7 were redacted at capture; only defined parser fields are interpreted.',
      'New1020 skill_operation retains prior_session1019 receipt; it does not prove a new cast.',
      'No historical rollback fix, SQL queue ACK or long-term durability claim.']),ensure_ascii=False,indent=2))
