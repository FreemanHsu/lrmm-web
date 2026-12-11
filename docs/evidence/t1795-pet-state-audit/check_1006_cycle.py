"""Frozen1006 raw/asset audit only. No network/driver/client imports or writes."""
import copy,hashlib,json,struct,sys
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(R/'gateway'))
from entry import map_entry,entity_entry,entity_motion
from pet_lifecycle import PetLifecycle
from pet_recall import PetRecall
from pet_summon import PetSummon
from owner_pet_session import _rows
from player_growth import player_growth_notice,level_alarm
from gameplay import inventory_entry,inventory_delta,ground_entry,attack_event
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
from ordinary_pickup import OrdinaryPickup
from monster_skill_observations import MonsterSkillObservations
from area_stun_observations import AreaStunObservations

pins=json.loads((H/'1006-cycle-inputs.json').read_text())
source={p:(R/p).read_bytes()for p in pins}
for p,b in source.items():assert hashlib.sha256(b).hexdigest()==pins[p],p
names=('entry02','approach02','loot02a','combat02b','combat02c','level02','recall02','offline02')
states={n:json.loads(source[f'var/daily-loop/{n}/state.json'])for n in names}
archives={n:[json.loads(x)for x in source[f'var/daily-loop/{n}/packets.ndjson'].splitlines()if x.strip()]for n in names}
rows=archives['offline02'];assert len(rows)==3289
assert all(r['epoch']==1006 for r in rows)
assert all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
def logical(rs):
    result=[];i=0;duals=[]
    while i<len(rs):
        r=rs[i]
        if r['data'].startswith('46'):
            assert r.get('redactions')==[] and 'redactions'in r
            assert rs[i+1]=={k:v for k,v in r.items()if k!='redactions'}
            duals.append([i+1,i+2]);result.append((i+1,r));i+=2
        else:result.append((i+1,r));i+=1
    return result,duals
summary=[];cutoffs={}
for name,s in states.items():
    ar=archives[name];assert rows[:len(ar)]==ar
    manifest=json.loads(source[f'var/daily-loop/{name}/manifest.json'])
    for file,sha in manifest['files'].items():assert hashlib.sha256(source[f'var/daily-loop/{name}/{file}']).hexdigest()==sha
    prefix=[r for r in ar if r['received_ms']<=s['bridge_ms']];lr,duals=logical(prefix)
    counts=Counter(int(r['data'][:2],16)for _,r in lr)
    rx={int(k[13:]):v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')}
    assert {k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1},name
    summary.append(dict(snapshot=name,raw_rows=len(ar),prefix_rows=len(prefix),logical_rows=len(lr),dual46=duals,
        sends={k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}))
    if name!='offline02':cutoffs[len(prefix)]=name

life=PetLifecycle(1006);seq=0;role=None;inventory=None;skills=None;sp=None;quests=None;tech=None
entities={};generation=0;removed={};drops={};dropgeneration=0;combat=[]
trace=[];hits=[];deaths=[];removals=[];rewards=[];level=[];vitals=[];pickups=[];snapshot_checks=[]
summon=None;recall=None;pickup=None;pickup_context=None;pickup_index=0
pick_specs=[(183,5917,13,1),(184,357,19,1),(188,357,19,2)]
initial=states['entry02']['world'];initial_owner=copy.deepcopy(initial['player'])
initial_pets=copy.deepcopy(initial['pets'])
lr,duals=logical(rows)
for line,row in lr:
    b=bytes.fromhex(row['data']);op=b[0];t=row['received_ms']
    assert op in {0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x6a,0x6b,0x6c,0x6d,0x6e,0x78,
                  0x70,0x71,0x77,0x75,0x76,0x7b,0x7c,0x85,0x87,0x8f,0x8e,0x53,0xbc,0xbd,0xb6,0xb8,0xba,0xbe,0x5f},hex(op)
    event=dict(line=line,received_ms=t,data=row['data'])
    if op==0x66:
        assert role is None
        decoded=map_entry(b,t);role=decoded['player'];role.update(hp=role['stats'][10],max_hp=role['stats'][12])
    elif op in (0x67,0x8f,0x8e,0x53) or op in (0xbc,0xbd,0xb6,0xb8)and b[1]<3:
        previous=copy.copy(life)
        if op==0x8f:
            assert summon is None
            summon=PetSummon(states['approach02']['world']['pet_operation']['request_id'],1,0,life)
        if line==3254:
            recall=PetRecall(states['recall02']['world']['pet_operation']['request_id'],0,life)
        old=_rows(life.snapshot()['records'])
        seq+=1;life.apply(b,1006,seq)
        if summon is not None and line in (268,269):
            result=summon.observe(b,previous,life,1006,seq);trace.append(dict(event,kind='summon',result=result))
        if recall is not None:
            result=recall.observe(b,previous,life,1006,seq);trace.append(dict(event,kind='recall',result=result))
        if op in (0xbc,0xbd,0xb8):
            current=_rows(life.snapshot()['records']).get('0:0')
            if current and '0:0'in old:
                vitals.append(dict(event,before=old['0:0']['stats'][10:14],after=current['stats'][10:14]))
        if op==0xb6:rewards.append(dict(event,kind='pet_xp',value=int.from_bytes(b[2:10],'little')))
    elif op==0x68:inventory=inventory_entry(b)
    elif op==0x4a:skills=skill_list(b)
    elif op==0x43:quests=parse_quest_snapshot(b)
    elif op==0x44:tech=parse_synthesis_techniques(b)
    elif op==0x46:
        oldsp=sp;sp=skill_points(b)
        if oldsp is not None:level.append(dict(event,kind='skill_points',before=oldsp,after=sp))
    elif op in (0xb6,0xb8):
        prior=copy.deepcopy(role);role.update(player_growth_notice(b))
        if op==0xb6:rewards.append(dict(event,kind='owner_xp',value=int(role['experience'])))
        else:level.append(dict(event,kind='owner_B8',before=prior,after=copy.deepcopy(role)))
    elif op==0xba:level.append(dict(event,kind='BA',decoded=level_alarm(b)))
    elif op==0xbe:
        assert len(b)==5;prior=role['gold'];role['gold']=int.from_bytes(b[1:5],'little')
        rewards.append(dict(event,kind='gold',before=prior,value=role['gold'],delta=role['gold']-prior))
    elif op in (0x6a,0x6b,0x6c):
        e=entity_entry(b);generation+=1;e.update(received_ms=t,entry_generation=generation)
        if e['kind']==4:
            e['motion_revision']=0
            target={k:e[k]for k in ('key','resource','entry_generation')}
            e['skill_observations']=MonsterSkillObservations(1006,target).public()
            e['area_skill_observations']=AreaStunObservations(1006,target).public()
        entities[e['key']]=e
    elif op==0x78:
        motion=entity_motion(b);e=entities.get(motion['key'])
        if e:
            if e['kind']==4:e['motion_revision']+=1
            e.update(motion,received_ms=t)
    elif op==0x6d:
        assert len(b)==3;identity=int.from_bytes(b[1:3],'little');key=f'{identity>>13}:{(identity>>3)&1023}'
        removed[key]=dict(event,entity=copy.deepcopy(entities.pop(key,None)));removals.append(dict(event,key=key))
    elif op==0x6e:
        assert len(b)==11;identity=int.from_bytes(b[1:3],'little');key=f'{identity>>13}:{identity&8191}'
        assert identity>>13==4,'Unexpected owner state'
        e=entities.get(key);deaths.append(dict(event,key=key,status=b[3],entity_before=copy.deepcopy(e)))
        if e:
            e['motion_revision']+=1;e.update(status=b[3],cell=list(b[4:6]),target=list(b[4:6]),received_ms=t)
            if b[3]==1:e['hp']=0
    elif op in (0x7b,0x7c):
        hit=attack_event(b,role['entity_id']);hit['received_ms']=t
        target=entities.get(hit['target']);prior_removed=removed.get(hit['target'])
        hits.append(dict(event,decoded=hit,target_present=target is not None,target_before=copy.deepcopy(target),last_removed=copy.deepcopy(prior_removed)))
        if target and target.get('hp')is not None:target['hp']=max(0,target['hp']-hit['damage'])
        combat.append(hit)
    elif op==0x70:
        drop=ground_entry(b);dropgeneration+=1;drop.update(generation=dropgeneration,received_ms=t)
        drops[str(drop['id'])]=drop
    elif op==0x77:
        for key,drop in list(drops.items()):
            if abs((drop['cell'][0]>>3)-b[1])>2 or abs((drop['cell'][1]>>3)-b[2])>2:drops.pop(key)
    elif op==0x85:
        dropid,item,slotwant,countwant=pick_specs[pickup_index];drop=copy.deepcopy(drops[str(dropid)])
        assert drop['kind']==0 and drop['item']==item and drop['count']==1
        bound={k:drop[k]for k in ('id','kind','item','count','cell','generation')}
        pickup=OrdinaryPickup('raw-audit-'+str(dropid),bound,inventory['pocket'],role['entity_id'],sequence=line-1)
        before_inventory=copy.deepcopy(inventory);slot,itemrow=inventory_delta(b)
        assert slot==slotwant and itemrow['item']==item and itemrow['count']==countwant
        inventory['pocket'][str(slot)]=itemrow
        assert pickup.observe_inventory(inventory['pocket'],slot,sequence=line)is None
        pickup_context=dict(event,drop=drop,before=before_inventory['pocket'].get(str(slot)),after=copy.deepcopy(itemrow),drop_id=dropid,slot=slot)
    elif op==0x87:
        assert len(b)==5;who,dropid=struct.unpack_from('<HH',b,1)
        assert pickup is not None and dropid==pickup_context['drop_id']
        assert pickup.observe_pickup(who>>13,who&8191,dropid,sequence=line)=='confirmed'
        pickup_context.update(pickup87=event,receipt=pickup.public());pickups.append(pickup_context)
        drops.pop(str(dropid),None);pickup_index+=1
    elif op==0x71:
        dropid=int.from_bytes(b[1:3],'little');drops.pop(str(dropid),None)
        if pickups and pickups[-1]['drop_id']==dropid:pickups[-1]['removal71']=event
    elif op==0x5f:assert b==bytes.fromhex('5f0101')
    elif op in (0x75,0x76):pass  # Motion bytes retained; no path/arrival/dispatch proof claimed.
    else:raise AssertionError(hex(op))
    # Logical46 can represent two raw rows, so snapshot end remains raw count.
    end=line+1 if op==0x46 else line
    if end in cutoffs:
        name=cutoffs[end];w=states[name]['world']
        assert role==w['player'],(name,'role')
        assert inventory==w['inventory'],(name,'inventory')
        assert skills==w['skills'] and sp==w['skill_points'] and quests==w['quests'] and tech==w['synthesis_techniques']
        assert _rows(life.snapshot()['records'])==w['pets'],(name,'pets')
        assert life.snapshot()['revision']==w['pet_roster_revision']
        assert combat==w['combat']['events'],(name,'combat')
        assert entities==w['entities'] and generation==w['entity_generation'],(name,'entities')
        assert drops==w['drops'] and dropgeneration==w['drop_generation'],(name,'drops')
        assert w['initial_sections']['0x44']==initial['initial_sections']['0x44']
        assert w['skill_effects']==initial['skill_effects']
        for key,p in initial_pets.items():
            if key!='1:1':assert p==w['pets'][key]
        snapshot_checks.append(dict(snapshot=name,line=end,owner_xp=role['experience'],gold=role['gold'],level=role['level'],sp=sp))

assert len(snapshot_checks)==7 and len(pickups)==3 and len(hits)==7
assert [states[n]['packet_counts'].get('zone:send:122',0)for n in names]==[0,0,1,2,3,5,5,5]
assert {k:v for k,v in states['offline02']['packet_counts'].items()if k.startswith('zone:send:')and k!='zone:send:None'}=={
    'zone:send:100':1,'zone:send:105':1,'zone:send:141':1,'zone:send:116':1,
    'zone:send:122':5,'zone:send:114':7,'zone:send:129':3,'zone:send:115':1,'zone:send:140':1}
assert dict(summon.public(),status='confirmed')==states['approach02']['world']['pet_operation']
assert dict(recall.public(),status='confirmed')==states['recall02']['world']['pet_operation']
owner_rewards=[r for r in rewards if r['kind']=='owner_xp'];pet_rewards=[r for r in rewards if r['kind']=='pet_xp'];golds=[r for r in rewards if r['kind']=='gold']
assert len(owner_rewards)==len(pet_rewards)==len(golds)==5
assert [r['value']for r in owner_rewards]==[97139+1300*i for i in range(1,6)]
assert [r['value']for r in pet_rewards]==[104969+1300*i for i in range(1,6)]
targets=['4:163','4:175','4:179','4:173','4:160'];settlements=[]
assert not any(d['key']=='4:179'for d in deaths)
for i,(target,ownerxp,petxp,gold)in enumerate(zip(targets,owner_rewards,pet_rewards,golds),1):
    near=[h for h in hits if h['decoded']['source']=='0:22'and h['decoded']['target']==target and abs(h['received_ms']-ownerxp['received_ms'])<=2000]
    dead=[d for d in deaths if d['key']==target and d['status']==1 and abs(d['received_ms']-ownerxp['received_ms'])<=2000]
    assert near
    anchor=dead[0]['entity_before']if dead else near[-1]['last_removed']['entity']
    assert anchor and anchor['resource']==197
    assert bool(dead)==(i!=3)
    settlements.append(dict(index=i,target=target,resource=197,observed_generation=anchor['entry_generation'],
        owner_xp=ownerxp,pet_xp=petxp,gold=gold,near_owned_hits=near,death=dead,
        classification='death_and_owned_hit_and_rewards_observed'if dead else 'rewards_and_hit_observed_after_visibility_removal_without6E',
        unique_request_TX_or_SSE_binding_verified=False))
assert [r['delta']for r in golds]==[463690,417321,370952,510059,417321]
assert role['experience']=='103639'and role['gold']==20941575 and role['level']==22 and sp==5
assert role['free_points']==84 and role['stats'][10:14]==[79,15,79,15]
pet=_rows(life.snapshot()['records'])['1:1'];assert pet['experience']=='111469'and pet['stats'][10:14]==[211,62,211,62]
assert [r['after'][0]for r in vitals if r['data'].startswith('bd')]==[205,207,209,211]
assert not any(r['data'].startswith('b800')for r in rows)
assert len([x for x in level if x['kind']=='BA'])==1 and [x for x in level if x['kind']=='BA'][0]['decoded']=={'actor_kind':3,'entity_id':22}
final=states['offline02'];assert final['epoch']==1007 and final['phase']=='offline'and final['world']is None and not final['latest']and final['pending']is None
assert final['transport']['last_close']==dict(epoch=1006,complete=True,roles=['login','manager','zone'])and final['transport']['zone_connections']==0
tail=[dict(line=i+1,**r)for i,r in enumerate(rows)if r['received_ms']>states['recall02']['bridge_ms']]
assert all(int(r['data'][:2],16)in (0x6a,0x6b,0x6c,0x6d,0x78)and int.from_bytes(bytes.fromhex(r['data'])[1:3],'little')>>13==4 for r in tail)
assert all((R/p).read_bytes()==b for p,b in source.items())
result=dict(status='1006_five_reward_groups_assets_and_close_verified_with_third_death_gap',baseline_declared='ae23e38a',inputs=pins,
    raw_rows=3289,dual46=duals,snapshot_RX_checks=summary,complete_snapshot_replays=snapshot_checks,
    settlements=settlements,pickups=pickups,vital_trace=vitals,owner_level_chain=level,lifecycle_trace=trace,
    final_owner=role,final_pet=pet,tail=tail,tail_owned_assets_changed=False,normal_close=final['transport']['last_close'],
    all_protected_assets_traced=True,full_RX_coverage=True,
    hp_difference_limit='Fourth battle authoritative BD is211->205 (-6), nearby7C reports5 damage. The1HP discrepancy is retained; no hidden damage inferred.',
    no_raw_TX_or_attack_request_SSE=True,five_complete_request_bound_settlements_verified=False,
    next_login_save_verified=False,global_vital_rollback_resolved=False,
    limitations=['Five7A sends supported by counters; click/TX bodies and per-request generation binding absent.',
      'Third target4:179 removed before rewards; no6E death. Visibility removal is not death.',
      'No complete path/arrival/write-before/HTTP registration proof; received75/76 retained without extending claim.',
      'Capture manifests game_posts=0 describe capture calls, not the normal-page business actions.',
      'No new login/SQL/Windows/complete long-term cycle acceptance.'])
print(json.dumps(result,ensure_ascii=False,indent=2))
