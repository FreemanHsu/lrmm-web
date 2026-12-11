"""Only pinned session08 frozen files, pure receive replay, stdout JSON."""
import copy,hashlib,json,struct,sys
from pathlib import Path
from collections import Counter
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path.insert(0,str(R/'gateway'))
from entry import map_entry,entity_entry
from gameplay import inventory_entry,inventory_delta,ground_entry,attack_event
from pet_lifecycle import PetLifecycle
from pet_view import PetView
from owner_pet_session import _rows
from pet_summon import PetSummon
from pet_recall import PetRecall
from pet_stat_consumables import PetStatItemUse
from player_growth import player_growth_notice,level_alarm
from ordinary_pickup import OrdinaryPickup
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
sha=lambda b:hashlib.sha256(b).hexdigest()
pins=json.loads((H/'inputs.json').read_text());files={p:(R/p).read_bytes()for p in pins}
for p,b in files.items():assert sha(b)==pins[p],p
names=('entry08','recall08-mid','level08','potions08')
states={n:json.loads(files[f'var/daily-loop/{n}/state.json'])for n in names}
archives={n:[json.loads(x)for x in files[f'var/daily-loop/{n}/packets.ndjson'].splitlines()if x.strip()]for n in names}
rows=archives['potions08'];assert len(rows)==4158 and all(r['epoch']==1041 for r in rows)
assert all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
def logical(ar):
    out=[];duals=[];i=0
    while i<len(ar):
        r=ar[i]
        if r['data'].startswith('46'):
            assert r.get('redactions')==[]and 'redactions'in r and ar[i+1]=={k:v for k,v in r.items()if k!='redactions'}
            duals.append([i+1,i+2]);out.append((i+1,r));i+=2
        else:out.append((i+1,r));i+=1
    return out,duals
capture=[];cutoffs={};residual=None
for n in names:
    s=states[n];ar=archives[n];stem=f'var/daily-loop/{n}/'
    for f,h in json.loads(files[stem+'manifest.json'])['files'].items():assert sha(files[stem+f])==h
    if n!='entry08':assert rows[:len(ar)]==ar
    assert s['epoch']==(1038 if n=='entry08'else 1041)and s['phase']=='online'and s['ready']and s['connected']
    prefix=[r for r in ar if r['received_ms']<=s['bridge_ms']];lr,duals=logical(prefix)
    counts=Counter(int(r['data'][:2],16)for _,r in lr);rx={int(k[13:]):v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')}
    diff={f'{k:02x}':rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}
    if n=='entry08':assert diff=={'65':1,'ce':1}
    elif residual is None:residual=diff
    else:assert diff==residual
    tail=[dict(line=i+1,raw=r)for i,r in enumerate(ar)if r['received_ms']>s['bridge_ms']]
    capture.append(dict(snapshot=n,epoch=s['epoch'],raw_rows=len(ar),prefix_rows=len(prefix),logical_prefix_rows=len(lr),dual46=duals,
        bridge_ms=s['bridge_ms'],capture_tail=tail,cumulative_minus_local_epoch_RX=diff,
        sends={k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}))
    if n!='entry08':cutoffs[len(prefix)]=n
assert [len(c['capture_tail'])for c in capture]==[0,1,0,1]
assert [c['prefix_rows']for c in capture]==[30,2666,3888,4157]
initial=states['entry08']['world'];final=states['potions08']['world']
oldlife=PetLifecycle(1038);entryproof={}
for line,r in logical(archives['entry08'])[0]:
    b=bytes.fromhex(r['data']);op=b[0]
    if op==0x66:
        d=map_entry(b,r['received_ms']);p=d['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);assert p==initial['player']and d['map']==initial['map']and d['clock']==initial['clock'];entryproof['66']=line
    elif op==0x67:oldlife.apply(b,1038,line)
    elif op in (0x68,0x4a,0x46,0x43,0x44):
        parse,key={0x68:(inventory_entry,'inventory'),0x4a:(skill_list,'skills'),0x46:(skill_points,'skill_points'),0x43:(parse_quest_snapshot,'quests'),0x44:(parse_synthesis_techniques,'synthesis_techniques')}[op]
        assert parse(b)==initial[key];entryproof[f'{op:02x}']=line
assert _rows(oldlife.snapshot()['records'])==initial['pets']and oldlife.snapshot()['revision']==initial['pet_roster_revision']
life=PetLifecycle(1041);role=None;inventory=None;skills=None;sp=None;quests=None;tech=None;entities={};combat=[];drops={};dropgen=0
trace=[];deaths=[];hits=[];checks=[];pickups=[];petrecords=[];summon=None;recall=None;pickup=None;pickup_record=None;potion=None;potionproofs=[]
for line,r in logical(rows)[0]:
    b=bytes.fromhex(r['data']);op=b[0];t=r['received_ms'];event=dict(line=line,received_ms=t,data=r['data'])
    if line in (3963,4099):
        p=_rows(life.snapshot()['records'])['0:0'];slot=19 if line==3963 else 13
        # Same explicit wire-variant fallback as PetStatSession's target resolver;
        # a missing runtime status is not replaced with an invented constant.
        status=p.get('status',p.get('variant'));assert status==p['variant']==0
        pre=dict(status=status,hp=p['stats'][10],mp=p['stats'][11],max_hp=p['stats'][12],max_mp=p['stats'][13])
        request='audit-derived-F1-no-original-receipt'if line==3963 else final['inventory_operation']['request_id']
        potion=PetStatItemUse(request,slot,inventory['pocket'][str(slot)],target=dict(slot=0,generation=p['generation'],resource=p['resource']),pet=pre,barrier=line-1)
        potionproofs.append(dict(before=copy.deepcopy(potion.public()),events=[],original_request_id_available=line==4099))
    if op==0x66:
        d=map_entry(b,t);role=d['player'];role.update(hp=role['stats'][10],max_hp=role['stats'][12]);expected=copy.deepcopy(initial['player']);expected['cell']=role['cell'];assert expected==role and d['map']=='023'
    elif op in (0x67,0x8f,0x8e,0x53)or op in (0xbc,0xbd,0xb6,0xb8)and b[1]<3:
        before=copy.copy(life);prior=_rows(life.snapshot()['records'])
        if op==0x8f:
            request='audit-derived-first-summon-no-original-receipt'if line==311 else final['pet_operation']['request_id']
            summon=PetSummon(request,1,0,life)
        if line==2624:recall=PetRecall(states['recall08-mid']['world']['pet_operation']['request_id'],0,life)
        life.apply(b,1041,line);after=_rows(life.snapshot()['records'])
        if op in (0xbc,0xbd,0xb6,0xb8):
            p=prior.get('0:0');q=after.get('0:0')
            trace.append(dict(event,kind='pet_update',before=None if p is None else {k:p[k]for k in ('level','experience','stats','generation','resource')},after=None if q is None else {k:q[k]for k in ('level','experience','stats','generation','resource')}))
        if op==0x67:
            assert len(b)==121;v=PetView.from_packet(b).public()['view'];assert v['stats']==list(struct.unpack_from('<14H',b,63))
            petrecords.append(dict(event,key=f"{v['storage']}:{v['slot']}",record120B=b[1:].hex(),view=v))
        if summon is not None:
            outcome=summon.observe(b,before,life,1041,line);trace.append(dict(event,kind='summon',outcome=outcome,receipt=summon.public()))
            if outcome is not None:
                assert outcome=='confirmed'
                if line==2702:assert dict(summon.public(),status=outcome)==final['pet_operation']
                summon=None
        if recall is not None:
            outcome=recall.observe(b,before,life,1041,line);trace.append(dict(event,kind='recall',outcome=outcome,receipt=recall.public()))
            if outcome is not None:assert outcome=='confirmed'and dict(recall.public(),status=outcome)==states['recall08-mid']['world']['pet_operation'];recall=None
        if potion is not None and op==0xbd:
            p=after['0:0'];outcome=potion.observe_pet_stat(inventory['pocket'],dict(slot=0,generation=p['generation'],resource=p['resource']),b[2],int.from_bytes(b[3:5],'little'),line,opcode=op)
            potionproofs[-1]['events'].append(dict(event,outcome=outcome));assert outcome is None
    elif op==0x68:inventory=inventory_entry(b);assert inventory==initial['inventory']
    elif op==0x4a:skills=skill_list(b);assert skills==initial['skills']
    elif op==0x46:sp=skill_points(b);assert sp==initial['skill_points']
    elif op==0x43:quests=parse_quest_snapshot(b);assert quests==initial['quests']
    elif op==0x44:tech=parse_synthesis_techniques(b);assert tech==initial['synthesis_techniques']
    elif op in (0xb6,0xb8):
        prior=copy.deepcopy(role);role.update(player_growth_notice(b));trace.append(dict(event,kind='owner_growth',before=prior,after=copy.deepcopy(role)))
    elif op==0xba:trace.append(dict(event,kind='level_alarm',decoded=level_alarm(b)))
    elif op==0xbe:
        prior=role['gold'];role['gold']=int.from_bytes(b[1:5],'little');trace.append(dict(event,kind='GP',before=prior,after=role['gold'],delta=role['gold']-prior))
    elif op in (0x6a,0x6b,0x6c):
        e=entity_entry(b);e['audit_entry_line']=line;entities[e['key']]=e
    elif op==0x6d:
        identity=int.from_bytes(b[1:3],'little');entities.pop(f'{identity>>13}:{(identity>>3)&1023}',None)
    elif op==0x6e:
        identity=int.from_bytes(b[1:3],'little');key=f'{identity>>13}:{identity&8191}';e=entities.get(key)
        assert e and e['resource']==197 and b[3]==1;deaths.append(dict(event,key=key,status=b[3],entity_before=copy.deepcopy(e)));e['hp']=0;e['status']=b[3]
    elif op in (0x7b,0x7c):
        hit=attack_event(b,role['entity_id']);hit['received_ms']=t;combat.append(hit);target=entities.get(hit['target']);source=entities.get(hit['source'])
        hits.append(dict(event,decoded=hit,target_before=copy.deepcopy(target),source=copy.deepcopy(source)))
        if target and target.get('hp')is not None:target['hp']=max(0,target['hp']-hit['damage'])
    elif op==0x70:
        drop=ground_entry(b);dropgen+=1;drop.update(generation=dropgen,received_ms=t);drops[str(drop['id'])]=drop;trace.append(dict(event,kind='drop',decoded=copy.deepcopy(drop)))
    elif op==0x77:
        for key,drop in list(drops.items()):
            if abs((drop['cell'][0]>>3)-b[1])>2 or abs((drop['cell'][1]>>3)-b[2])>2:drops.pop(key)
    elif op==0x85:
        slot,item=inventory_delta(b);prior=copy.deepcopy(inventory['pocket'].get(str(slot)))
        if item is None:inventory['pocket'].pop(str(slot),None)
        else:inventory['pocket'][str(slot)]=item
        trace.append(dict(event,kind='inventory',slot=slot,before=prior,after=item))
        if potion is not None:
            outcome=potion.observe_source(inventory['pocket'],slot,line,opcode=op);assert outcome=='confirmed'
            potionproofs[-1]['events'].append(dict(event,outcome=outcome));potionproofs[-1]['result']=potion.public()
            if slot==13:assert potion.public()==final['inventory_operation']
            potion=None
        else:
            dropid,wantslot,wantitem,wantcount=[(220,20,357,4),(219,21,5917,1),(223,22,5917,1)][len(pickups)]
            drop=copy.deepcopy(drops[str(dropid)]);assert item and(slot,item['item'],item['count'])==(wantslot,wantitem,wantcount)
            before_inventory=copy.deepcopy(inventory['pocket'])
            if prior is None:before_inventory.pop(str(slot))
            else:before_inventory[str(slot)]=prior
            pickup=OrdinaryPickup('audit-pickup-'+str(dropid),{k:drop[k]for k in ('id','kind','item','count','cell','generation')},before_inventory,role['entity_id'],sequence=line-1)
            assert pickup.observe_inventory(inventory['pocket'],slot,sequence=line)is None
            pickup_record=dict(inventory_event=event,drop=drop,slot=slot,before=prior,after=item)
    elif op==0x87:
        who,dropid=struct.unpack_from('<HH',b,1);assert pickup and dropid==pickup_record['drop']['id']and pickup.observe_pickup(who>>13,who&8191,dropid,sequence=line)=='confirmed'
        pickup_record.update(own87=event,receipt=pickup.public());pickups.append(pickup_record);pickup=None;drops.pop(str(dropid),None)
    elif op==0x71:drops.pop(str(int.from_bytes(b[1:3],'little')),None)
    elif op==0x5f:assert b==bytes.fromhex('5f0101')
    elif op not in (0x75,0x76,0x78):raise AssertionError((line,hex(op)))
    end=line+1 if op==0x46 else line
    if end in cutoffs:
        n=cutoffs[end];w=states[n]['world'];assert role==w['player']and inventory==w['inventory'],(n,'assets')
        assert _rows(life.snapshot()['records'])==w['pets']and life.snapshot()['revision']==w['pet_roster_revision'],(n,'pets')
        assert skills==w['skills']and sp==w['skill_points']and quests==w['quests']and tech==w['synthesis_techniques']
        assert combat==w['combat']['events']and drops==w['drops']and dropgen==w['drop_generation'],(n,'combat_drops')
        checks.append(dict(snapshot=n,line=end,all_selected_assets_exact=True,owner=copy.deepcopy(role),pets=copy.deepcopy(w['pets'])))
assert len(checks)==3 and len(deaths)==9 and len(hits)==12 and len(pickups)==3 and len(potionproofs)==2
growth=[x for x in trace if x['kind']=='owner_growth'];petgrowth=[x for x in trace if x['kind']=='pet_update'and x['data'].startswith('b6')];gold=[x for x in trace if x['kind']=='GP']
assert len(growth)==len(petgrowth)==len(gold)==9
settlements=[]
for d,o,p,g in zip(deaths,growth,petgrowth,gold):
    assert d['line']<o['line']<p['line']<g['line']<=d['line']+9
    assert int(o['after']['experience'])-int(o['before']['experience'])==1300 and int(p['after']['experience'])-int(p['before']['experience'])==1300
    settlements.append(dict(target=d['key'],entity_entry_line=d['entity_before']['audit_entry_line'],death_line=d['line'],owner_B6_line=o['line'],pet_B6_line=p['line'],BE_line=g['line'],owner_XP_after=o['after']['experience'],pet_XP_after=p['after']['experience'],GP_delta=g['delta'],GP_after=g['after']))
assert final['player']['level']==22 and final['player']['experience']=='119268'and final['player']['gold']==26670456
expected=copy.deepcopy(initial['player']);expected.update(cell=final['player']['cell'],experience='119268',gold=26670456);assert expected==final['player']
expected_inventory=copy.deepcopy(initial['inventory']);expected_inventory['pocket'].pop('13');expected_inventory['pocket']['19']['count']=1;expected_inventory['pocket']['20']['count']=4
for slot in (21,22):expected_inventory['pocket'][str(slot)]=dict(slot=slot,item=5917,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert expected_inventory==final['inventory']
for key,p in initial['pets'].items():
    if key=='1:1':continue
    q=final['pets'][key];assert p['origin']['record_hex']==q['origin']['record_hex']and p['stats']==q['stats']and p['experience']==q['experience']
u={x['line']:x for x in trace if x['kind']=='pet_update'}
assert u[3599]['before']['level']==22 and u[3599]['after']['level']==23 and u[3599]['after']['stats'][10:14]==[226,64,226,64]
assert u[3602]['before']['stats'][10:14]==[226,64,226,64]and u[3602]['after']['stats'][10:14]==[79,15,226,64]
assert u[3602]['after']['stats'][10:12]==initial['player']['stats'][12:14]
assert [x['after']['stats'][10]for x in u.values()if x['data'].startswith('bd000a')]==list(range(82,116,3))+[226]
assert [x['after']['stats'][11]for x in u.values()if x['data'].startswith('bd000b')]==list(range(17,62,2))+[64]
assert potionproofs[0]['before']['state_before']==dict(before=115,maximum=226,expected_after=226)
assert potionproofs[1]['before']['state_before']==dict(before=61,maximum=64,expected_after=64)
assert final['pets']['0:0']['level']==23 and final['pets']['0:0']['experience']=='128369'and final['pets']['0:0']['stats'][10:14]==[226,64,226,64]
assert states['level08']['world']['pets']['0:0']['stats'][10:14]==[97,27,226,64]
assert [x['outcome']for x in trace if x['kind']=='summon']==[None,'confirmed',None,'confirmed']
assert [x['outcome']for x in trace if x['kind']=='recall']==[None,None,None,'confirmed']
transport=states['recall08-mid']['transport']
for n in ('level08','potions08'):
    assert states[n]['transport']==transport and states[n]['entry_generation']==41 and states[n]['retry']==0
    assert states[n]['transition']==states['recall08-mid']['transition']
    for k,v in states['recall08-mid']['packet_counts'].items():
        if k.startswith(('login:','manager:'))or k in ('zone:send:100','zone:send:105','zone:receive:101','zone:receive:102','zone:receive:206'):assert states[n]['packet_counts'][k]==v
assert not any(r['data'].startswith(('b0','b1'))for r in rows)and sum(r['data'].startswith('66')for r in rows)==1
for p,b in files.items():assert (R/p).read_bytes()==b,p
print(json.dumps(dict(status='passed_session08_raw_replay_server_pet_rollback_reproduced',baseline_declared='f39d3b48',capture_checks=capture,entry1038_sections=entryproof,
    selected_snapshot_checks=checks,settlements=settlements,deaths=deaths,hits=hits,pickups=pickups,pet_raw67_records=petrecords,trace=trace,potions=potionproofs,
    raw_B8=rows[3598],raw_BC=rows[3601],owner_XP_delta=11700,pet_XP_delta=11700,GP_delta=final['player']['gold']-initial['player']['gold'],
    role_level_unchanged=22,pet_level_change=[22,23],server_raw_rollback=True,client_projection_exact=True,UI_SSE_disconnect_proved=False,new_game_login_or_handoff_after_F1_observed=False,
    transport_boundary=transport,final_inventory=final['inventory'],source_line_coordinate='1-based lines in frozenpotions08/packets.ndjson; not invented original gateway sequence',
    limits=['Only four frozen filesets; no raw1039/1040, no SSE trace, no F1-time DOM or page connection log.',
      'No original TX bodies. Send counts support9 attack/2 summon/1 recall/3 pickup/2 item use; counts are not TX contents.',
      'F1 original request id/receipt was overwritten in final snapshot; pure matcher uses explicitly audit-derived id and must not be represented as original receipt.',
      'Original120B record remains last received67; level23 projection is updated byB8/B6/BC/BD, no synthetic level23 raw67 or save proof.',
      'No new logout/login persistence proof; server rollback is not closed by later natural regeneration or potions.',
      'Old1036 last_close is prior attempt history; RX/state evidence does not establish why page briefly showed disconnected/unselected.']),ensure_ascii=False,indent=2))
