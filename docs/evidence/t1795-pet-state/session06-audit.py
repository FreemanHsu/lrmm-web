"""Frozen session06 receive/asset audit; no network or writes, stdout JSON."""
import copy,hashlib,json,struct,sys
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(R/'gateway'))
from entry import map_entry,entity_entry
from gameplay import inventory_entry,inventory_delta,ground_entry,attack_event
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
from ordinary_pickup import OrdinaryPickup
sha=lambda b:hashlib.sha256(b).hexdigest()
pins=json.loads((H/'session06-inputs.json').read_text());inputs={p:(R/p).read_bytes()for p in pins}
for p,b in inputs.items():assert sha(b)==pins[p],p
names=('entry06','summon06','kill01_06','loot01_06','postcombat06b')
states={n:json.loads(inputs[f'var/daily-loop/{n}/state.json'])for n in names}
archives={n:[json.loads(x)for x in inputs[f'var/daily-loop/{n}/packets.ndjson'].splitlines()if x.strip()]for n in names}
rows=archives['postcombat06b'];assert len(rows)==3466 and all(r['epoch']==1031 for r in rows)
assert all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
def logical(rs):
    out=[];duals=[];i=0
    while i<len(rs):
        r=rs[i]
        if r['data'].startswith('46'):
            assert r.get('redactions')==[]and 'redactions'in r
            assert rs[i+1]=={k:v for k,v in r.items()if k!='redactions'}
            duals.append([i+1,i+2]);out.append((i+1,r));i+=2
        else:out.append((i+1,r));i+=1
    return out,duals
capture=[];cutoffs={};residual=None
for n in names:
    s=states[n];ar=archives[n];stem=f'var/daily-loop/{n}/'
    for f,h in json.loads(inputs[stem+'manifest.json'])['files'].items():assert sha(inputs[stem+f])==h
    if n!='entry06':assert rows[:len(ar)]==ar
    assert s['epoch']==(1028 if n=='entry06'else 1031)and s['phase']=='online'and s['ready']and s['connected']
    prefix=[r for r in ar if r['received_ms']<=s['bridge_ms']];lr,duals=logical(prefix)
    c=Counter(int(r['data'][:2],16)for _,r in lr);rx={int(k[13:]):v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')}
    diff={f'{k:02x}':rx.get(k,0)-c.get(k,0)for k in set(rx)|set(c)if rx.get(k,0)!=c.get(k,0)}
    if n=='entry06':assert diff=={'65':1,'ce':1}
    elif residual is None:residual=diff
    else:assert diff==residual,(n,diff)
    tail=[dict(line=i+1,raw=r)for i,r in enumerate(ar)if r['received_ms']>s['bridge_ms']]
    assert all(t['raw']['data'].startswith('78')for t in tail)
    capture.append(dict(snapshot=n,epoch=s['epoch'],raw_rows=len(ar),prefix_rows=len(prefix),logical_prefix_rows=len(lr),dual46=duals,
        bridge_ms=s['bridge_ms'],capture_tail=tail,cumulative_count_minus_local_epoch_prefix=diff,
        sends={k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}))
    if n!='entry06':cutoffs[len(prefix)]=n
assert [x['raw_rows']for x in capture]==[25,415,781,1378,3466]
assert [len(x['capture_tail'])for x in capture]==[0,1,1,0,1]

def entry_proof(ar,w,epoch):
    lr,_=logical(ar);life=PetLifecycle(epoch);found={};pets=[]
    for line,r in lr:
        b=bytes.fromhex(r['data']);op=b[0]
        if op==0x66:
            d=map_entry(b,r['received_ms']);p=d['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);assert p==w['player']and d['map']==w['map']and d['clock']==w['clock'];found['66']=line
        elif op==0x67:
            assert len(b)==121;life.apply(b,epoch,line);v=PetView.from_packet(b).public()['view'];assert v['stats']==list(struct.unpack_from('<14H',b,63));pets.append(dict(line=line,record120B=b[1:].hex()))
        elif op in (0x68,0x4a,0x46,0x43,0x44):
            parse,key={0x68:(inventory_entry,'inventory'),0x4a:(skill_list,'skills'),0x46:(skill_points,'skill_points'),0x43:(parse_quest_snapshot,'quests'),0x44:(parse_synthesis_techniques,'synthesis_techniques')}[op]
            assert parse(b)==w[key];found[f'{op:02x}']=line
    assert len(pets)==6 and _rows(life.snapshot()['records'])==w['pets']and life.snapshot()['revision']==w['pet_roster_revision']
    return dict(lines=found,pets=pets)
initial=states['entry06']['world'];entrycheck=entry_proof(archives['entry06'],initial,1028)
life=PetLifecycle(1031);role=None;inventory=None;skills=None;sp=None;quests=None;tech=None;combat=[];entities={};drops={};trace=[];deaths=[];hits=[];pickups=[];checks=[];dropgen=0;recall=None;summon=None;pickup=None;pickup_record=None
for line,r in logical(rows)[0]:
    b=bytes.fromhex(r['data']);op=b[0];t=r['received_ms'];event=dict(line=line,received_ms=t,data=r['data'])
    if op==0x66:
        d=map_entry(b,t);role=d['player'];role.update(hp=role['stats'][10],max_hp=role['stats'][12]);assert d['map']=='023'
        expected=copy.deepcopy(initial['player']);expected['cell']=role['cell'];assert expected==role
    elif op in (0x67,0x8f,0x8e,0x53)or op in (0xbc,0xbd,0xb6,0xb8)and b[1]<3:
        before=copy.copy(life);prior=_rows(life.snapshot()['records'])
        if op==0x8f:summon=PetSummon(states['summon06']['world']['pet_operation']['request_id'],1,0,life)
        if line==3172:recall=PetRecall(states['postcombat06b']['world']['pet_operation']['request_id'],0,life)
        life.apply(b,1031,line)
        if op in (0xbc,0xbd,0xb6):trace.append(dict(event,kind='pet_update',before=prior.get('0:0'),after=_rows(life.snapshot()['records']).get('0:0')))
        if summon is not None and line in (296,297):
            outcome=summon.observe(b,before,life,1031,line);trace.append(dict(event,kind='summon',outcome=outcome))
            if outcome=='confirmed':assert dict(summon.public(),status=outcome)==states['summon06']['world']['pet_operation']
        if recall is not None:
            outcome=recall.observe(b,before,life,1031,line);trace.append(dict(event,kind='recall',outcome=outcome))
            if outcome=='confirmed':assert dict(recall.public(),status=outcome)==states['postcombat06b']['world']['pet_operation'];recall=None
    elif op==0x68:inventory=inventory_entry(b);assert inventory==initial['inventory']
    elif op==0x4a:skills=skill_list(b);assert skills==initial['skills']
    elif op==0x46:sp=skill_points(b);assert sp==initial['skill_points']
    elif op==0x43:quests=parse_quest_snapshot(b);assert quests==initial['quests']
    elif op==0x44:tech=parse_synthesis_techniques(b);assert tech==initial['synthesis_techniques']
    elif op==0xbd and b[1]==3:
        idx=b[2];v=int.from_bytes(b[3:5],'little');prior=role['stats'][idx];role['stats'][idx]=v
        if idx==10:role['hp']=v
        if idx==12:role['max_hp']=v
        trace.append(dict(event,kind='owner_BD',index=idx,before=prior,after=v))
    elif op==0xbc and b[1]==3:
        stats=list(struct.unpack_from('<14H',b,2));prior=copy.deepcopy(role);role.update(stats=stats,hp=stats[10],max_hp=stats[12],free_points=int.from_bytes(b[30:32],'little'),budget=b[32]);trace.append(dict(event,kind='owner_BC',before=prior,after=copy.deepcopy(role)))
    elif op in (0xb6,0xb8):
        prior=copy.deepcopy(role);role.update(player_growth_notice(b));trace.append(dict(event,kind='owner_growth',before=prior,after=copy.deepcopy(role)))
    elif op==0xbe:
        prior=role['gold'];role['gold']=int.from_bytes(b[1:5],'little');trace.append(dict(event,kind='GP',before=prior,after=role['gold'],delta=role['gold']-prior))
    elif op in (0x6a,0x6b,0x6c):
        e=entity_entry(b);entities[e['key']]=e
    elif op==0x6d:
        identity=int.from_bytes(b[1:3],'little');entities.pop(f'{identity>>13}:{(identity>>3)&1023}',None)
    elif op==0x6e:
        identity=int.from_bytes(b[1:3],'little');key=f'{identity>>13}:{identity&8191}';e=entities.get(key)
        deaths.append(dict(event,key=key,status=b[3],entity_before=copy.deepcopy(e)));assert e and e['resource']==197 and b[3]==1
        e['hp']=0;e['status']=b[3]
    elif op in (0x7b,0x7c):
        hit=attack_event(b,role['entity_id']);hit['received_ms']=t;combat.append(hit);target=entities.get(hit['target']);source=entities.get(hit['source'])
        hits.append(dict(event,decoded=hit,target_before=copy.deepcopy(target),source=copy.deepcopy(source)))
        if target and target.get('hp')is not None:target['hp']=max(0,target['hp']-hit['damage'])
    elif op==0x70:
        drop=ground_entry(b);dropgen+=1;drop.update(generation=dropgen,received_ms=t);drops[str(drop['id'])]=drop;trace.append(dict(event,kind='drop',decoded=copy.deepcopy(drop)))
    elif op==0x77:
        for k,drop in list(drops.items()):
            if abs((drop['cell'][0]>>3)-b[1])>2 or abs((drop['cell'][1]>>3)-b[2])>2:drops.pop(k)
    elif op==0x85:
        slot,item=inventory_delta(b);prior=copy.deepcopy(inventory['pocket'].get(str(slot)))
        if item is None:inventory['pocket'].pop(str(slot),None)
        else:inventory['pocket'][str(slot)]=item
        trace.append(dict(event,kind='inventory',slot=slot,before=prior,after=item))
        if item is not None:
            dropid,wantslot,wantitem,wantcount=[(203,13,5917,1),(208,20,357,3),(207,22,5917,1)][len(pickups)]
            drop=copy.deepcopy(drops[str(dropid)]);assert (slot,item['item'],item['count'])==(wantslot,wantitem,wantcount)
            before_inventory=copy.deepcopy(inventory['pocket'])
            if prior is None:before_inventory.pop(str(slot))
            else:before_inventory[str(slot)]=prior
            pickup=OrdinaryPickup('session06-audit-'+str(dropid),{k:drop[k]for k in ('id','kind','item','count','cell','generation')},before_inventory,role['entity_id'],sequence=line-1)
            assert pickup.observe_inventory(inventory['pocket'],slot,sequence=line)is None
            pickup_record=dict(inventory_event=event,drop=drop,slot=slot,before=prior,after=item)
    elif op==0x87:
        who,dropid=struct.unpack_from('<HH',b,1);assert pickup and dropid==pickup_record['drop']['id']
        assert pickup.observe_pickup(who>>13,who&8191,dropid,sequence=line)=='confirmed'
        pickup_record.update(own87=event,receipt=pickup.public());pickups.append(pickup_record);pickup=None;drops.pop(str(dropid),None)
    elif op==0x71:drops.pop(str(int.from_bytes(b[1:3],'little')),None)
    elif op==0x99:trace.append(dict(event,kind='skill_alarm',decoded=skill_alarm(b),redactions=r.get('redactions')))
    elif op==0x45:trace.append(dict(event,kind='skill_effect',decoded=skill_effects(b)))
    elif op==0x5f:assert b==bytes.fromhex('5f0101')
    elif op not in (0x75,0x76,0x78):raise AssertionError(hex(op))
    end=line+1 if op==0x46 else line
    if end in cutoffs:
        n=cutoffs[end];w=states[n]['world']
        assert role==w['player']and inventory==w['inventory'],(n,'assets')
        assert _rows(life.snapshot()['records'])==w['pets']and life.snapshot()['revision']==w['pet_roster_revision'],(n,'pets')
        assert skills==w['skills']and sp==w['skill_points']and quests==w['quests']and tech==w['synthesis_techniques']
        assert combat==w['combat']['events']and drops==w['drops']and dropgen==w['drop_generation'],(n,'combat_drops')
        checks.append(dict(snapshot=n,line=end,complete_selected_asset_projection_exact=True,XP=role['experience'],GP=role['gold']))
assert len(checks)==4 and len(deaths)==4 and len(hits)==6 and len(pickups)==3
assert [d['key']for d in deaths]==['4:168','4:164','4:175','4:174']
assert [h['decoded']['source']for h in hits]==['0:22','0:22','0:22','0:22','4:174','0:22']
settlements=[]
growth=[x for x in trace if x['kind']=='owner_growth'];petgrowth=[x for x in trace if x['kind']=='pet_update'and x['data'].startswith('b6')];gold=[x for x in trace if x['kind']=='GP']
assert len(growth)==len(petgrowth)==len(gold)==4
for d,o,p,g in zip(deaths,growth,petgrowth,gold):
    assert d['line']<o['line']<p['line']<g['line']<d['line']+10
    assert int(o['after']['experience'])-int(o['before']['experience'])==1300
    assert int(p['after']['experience'])-int(p['before']['experience'])==1300
    settlements.append(dict(target=d['key'],resource=d['entity_before']['resource'],death_line=d['line'],owner_B6_line=o['line'],pet_B6_line=p['line'],BE_line=g['line'],owner_XP_after=o['after']['experience'],pet_XP_after=p['after']['experience'],GP_delta=g['delta'],GP_after=g['after']))
assert [g['delta']for g in gold]==[556428,417321,556428,417321]
final=states['postcombat06b']['world'];expected=copy.deepcopy(initial['player']);expected.update(cell=final['player']['cell'],experience='107568',gold=22870448);assert expected==final['player']
expected_inventory=copy.deepcopy(initial['inventory']);expected_inventory['pocket'].pop('21');expected_inventory['pocket']['20']['count']=3
for slot in ('13','22'):expected_inventory['pocket'][slot]=dict(slot=int(slot),item=5917,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert expected_inventory==final['inventory']
pet_changes=[]
for key,p in initial['pets'].items():
    q=final['pets'][key];a=bytes.fromhex(p['origin']['record_hex']);b=bytes.fromhex(q['origin']['record_hex']);changes=[dict(offset=i,before=x,after=y)for i,(x,y)in enumerate(zip(a,b))if x!=y]
    va=PetView.from_packet(b'\x67'+a).public()['view'];vb=PetView.from_packet(b'\x67'+b).public()['view']
    if key=='1:1':va['experience']='116669'
    assert va==vb
    assert [c['offset']for c in changes]==([37,38]if key=='1:1'else [])
    if key=='1:1':assert int.from_bytes(a[37:45],'little')==111469 and int.from_bytes(b[37:45],'little')==116669
    assert q['stats']==p['stats']and q['origin']['raw_hash']==sha(b)
    pet_changes.append(dict(key=key,changes120B=changes,record120B=b.hex(),XP=q['experience'],stats=q['stats']))
mp=[x for x in trace if x['kind']=='owner_BD'];assert all(x['index']==11 for x in mp)
assert [x['after']for x in mp]==[3,4,5,6,7,8,9,10,11,12,15]and mp[0]['before']==15 and mp[-1]['before']==12
assert final['inventory_operation']['state_before']=={'before':12,'maximum':15,'expected_after':15}and final['inventory_operation']['status']=='confirmed'
assert [x['outcome']for x in trace if x['kind']=='recall']==[None,None,None,'confirmed']
assert [x['outcome']for x in trace if x['kind']=='summon']==[None,'confirmed']
for p,b in inputs.items():assert (R/p).read_bytes()==b,p
print(json.dumps(dict(status='passed_frozen_session06_combat_assets_recall_MP_dual_evidence',declared_baseline='4307c9b7',
    capture_checks=capture,entry1028_proof=entrycheck,selected_snapshot_checks=checks,trace=trace,deaths=deaths,hits=hits,pickups=pickups,
    settlements=settlements,pet_record_changes=pet_changes,owner_XP_delta=5200,pet_XP_delta=5200,GP_delta=1947498,MP_cast_cost=12,MP_item_before=12,MP_item_after=15,MP_item_count_delta=-1,
    final_player=final['player'],final_inventory=final['inventory'],final_skill_operation=final['skill_operation'],final_item_operation=final['inventory_operation'],
    limits=['Only five frozen filesets; no raw epochs1029/1030, so cumulative earlier-map receive residual is held constant, not called fully replayed.',
      'Three snapshot-after-capture tails are original78 remote movement and are preserved individually.',
      'RawTX bodies absent; cumulative send counts support4 attack,3 pickup,1 summon,1 recall,1 cast,1 item use only.',
      'HP item3704 count2 unchanged; full ownerHP79 or restored petHP211 does not establish HP-potion use.',
      'Only three85+own87 chains are pickups. Other70/71 visibility/removal is not inventory credit.',
      'No later logout or next-login persistence proof in these inputs; no complete loop or global rollback fix claim.']),ensure_ascii=False,indent=2))
