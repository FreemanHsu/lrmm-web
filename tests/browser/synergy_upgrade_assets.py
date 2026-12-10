"""T1225/T1250 bounded1018/1027 pure raw receipts/full assets. No transport, retry or source mutation."""
from copy import deepcopy
from math import ceil, isfinite
from tree_handoff_flow import asset_observation as protected_assets, assets, require
from test_self_effect_family_live import EXISTING_TIMERS
from test_return_scroll_live import owner_motion
from test_pet_heal_live import writes
from test_pet_target_live import snapshot_rx_prefix
from test_equipment_enchant_live import refined_current, refined_interval, refined_entry_proof, one_command, wear_raw
from pet_summon_session import strict_equal as equal
from pet_revive_scroll import _inventory
from equipment_intent import EquipmentIntent
from equipment import equipment_event
from gameplay import inventory_delta, inventory_entry
from synergy_upgrade import SynergyUpgrade, synergy_capability, synergy_capabilities, synergy_material, synergy_target, synergy_result

EXTRA = ('tests/browser/synergy_upgrade_assets.py', 'tests/unit/test_synergy_upgrade_assets.py',
 'docs/tasks/T1225-synergy-assets.md', 'docs/tasks/T1224-synergy-live-contract.md',
 'docs/tasks/T1217-synergy-upgrade-shared-contract.md',
 'docs/evidence/t1213-synergy-source/source-evidence.json',
 'docs/evidence/t1221-current1018-01/t1221-current1018-01.json',
 'docs/evidence/t1223-live-review/REVIEW.md','docs/evidence/t489-timed-profile-source.json',
 'tests/browser/tree_handoff_flow.py','tests/browser/test_map113_live.py',
 'tests/browser/live_owned_session.py','tests/browser/test_quest2_017_live.py',
 'tests/browser/test_self_effect_family_live.py','tests/browser/test_return_scroll_live.py',
 'tests/browser/test_equipment_enchant_live.py','tests/browser/test_pet_target_live.py',
 'tests/browser/npc300_guidance_flow.py','tests/browser/pet_equipment_flow.py',
 'gateway/equipment_intent.py','gateway/equipment.py','gateway/equipment_profiles.py',
 'gateway/synergy_upgrade.py','gateway/gameplay.py','gateway/pet_revive_scroll.py',
 'gateway/pet_revive_intent.py','gateway/pet_summon_session.py','gateway/storage_pet.py',
 'gateway/pet_view.py','gateway/pet_lifecycle.py','gateway/owner_pet_session.py',
 'tests/unit/test_refined_attack_assets.py','tests/unit/test_equipment_intent.py',
 'docs/evidence/t1149-unequip-actual01/actual/report.json.gz',
 'tests/browser/quickbar_member_item_flow.py','tests/browser/refined_attack_assets.py',
 'tests/browser/test_area_stun_live.py','tests/browser/test_dye_item_live.py',
 'tests/browser/test_fireball_live.py','tests/browser/test_mp_consumable_live.py',
 'tests/browser/test_pet_heal_live.py','tests/browser/test_quest2_leaf_route_live.py',
 'tests/browser/test_quest2_return_submit_live.py','tests/unit/_paths.py',
 'docs/tasks/T1244-blessed-synergy-contract.md','docs/tasks/T1249-blessed-synergy-live-contract.md',
 'docs/tasks/T1250-blessed-synergy-assets.md','tests/unit/test_blessed_synergy_assets.py',
 'docs/evidence/t1243-current-configuration01/t1243-current-configuration01.json',
 'tests/unit/test_synergy_timer_origin.py','docs/tasks/T1259-synergy-entry-timer-origin.md')
CAP = dict(item=9004, required_level=140, allowed_slots=[6], ordinary=True, can_equip_type=True)
PLAYER_FIELDS = ('stats','hp','max_hp','free_points','budget','appearance')
VISIBILITY = {0x6a,0x6b,0x6c,0x6d,0x70,0x71,0x77,0x78,0x7b,0x7c}


def synergy_mode(material_item=1018):
    require(type(material_item) is int and material_item in (1018,1027),'Known finite synergy material required')
    target,slot=(9004,6) if material_item==1018 else (9003,2)
    return dict(material_item=material_item,target_item=target,equipment_slot=slot,
                equipment_capability=deepcopy(CAP) if material_item==1018 else
                    dict(item=9003,required_level=140,allowed_slots=[2],ordinary=True,can_equip_type=True),
                capability=synergy_capability(material_item))


def _int(v, high=2**53-1):
    require(type(v) is int and 0 <= v <= high, 'True bounded integer required')
    return v


def _clock(s):
    v=s['bridge_ms']
    require(type(v) in (int,float) and isfinite(v) and v>=0, 'Finite bridge clock required')
    return v


def _state(s,*,material_item=1018):
    mode=synergy_mode(material_item)
    refined_current(s,maps=('057',)); motion=owner_motion(s)
    _clock(s);_inventory(s['world']['inventory'])
    p=s['world']['player'];effects=s['world']['skill_effects']
    capability_ok=(equal(s.get('synergy_upgrade_capability'),mode['capability']) if material_item==1018 else
                   equal(s.get('synergy_upgrade_capabilities'),synergy_capabilities()))
    require(capability_ok and equal(s['equipment_capabilities']['items'].get(str(mode['target_item'])),
            mode['equipment_capability']), 'Trusted selected synergy/equipment capabilities required')
    require(type(p['cell']) is list and len(p['cell'])==2
            and all(type(x) is int and 0<=x<=255 for x in p['cell'])
            and equal(p['cell'],motion['cell']) and equal(motion['target'],p['cell'])
            and _int(p['budget'],255)==_int(motion['budget'],255), 'Exact stationary owner/budget required')
    _int(p['entity_id'],65535)
    for field in ('hp','max_hp','free_points','appearance'):_int(p[field],65535)
    _int(p['gold'],0xffffffff)
    require(equal(p['effects'],[]) and type(effects) is dict and equal(effects.get('epoch'),s['epoch'])
            and equal(effects.get('kind'),3) and equal(effects.get('entity'),p['entity_id'])
            and effects.get('complete') is True and equal(effects.get('effects'),[]), 'Complete empty owner effects required')
    require(s['shop_session']['catalog'] is None and not s['shop_session']['pending']
            and not s['shop_session']['uncertain'] and s['storage_session']['closed'] is True
            and s['npc_session']['dialog'] is None and not s['npc_session']['pending']
            and not s['npc_session']['uncertain'], 'All services closed required')
    op=s.get('equipment_operation')
    require(not op or op.get('status') in ('confirmed','rejected'), 'No partial equipment operation')
    return s


def synergy_selection(state,*,material_item=1018):
    mode=synergy_mode(material_item);slot=mode['equipment_slot']
    _state(state,material_item=material_item);inv=state['world']['inventory'];pocket=inv['pocket']
    sources=[r for r in pocket.values() if r['item']==material_item]
    equipped=[r for r in inv['equipment'].values() if r['item']==mode['target_item']]
    require(len(sources)==len(equipped)==1 and synergy_material(sources[0],sources[0]['slot'],material_item)
            and equipped[0]['slot']==slot and synergy_target(equipped[0],slot,material_item)
            and not any(r['item']==mode['target_item'] for r in pocket.values()), 'Unique selected material and worn target required')
    empty=next((i for i in range(80) if str(i) not in pocket),None)
    require(empty is not None,'Dynamic first empty pocket required')
    return dict(material_slot=sources[0]['slot'],expected_material=deepcopy(sources[0]),
                equipment_slot=slot,expected_equipment=deepcopy(equipped[0]),empty_slot=empty)


def _interval(before,after,rows,*,material_item=1018):
    for s in (before,after):_state(s,material_item=material_item)
    require(equal(before['epoch'],after['epoch']) and equal(before['entry_generation'],after['entry_generation'])
            and _clock(before)<_clock(after),'One current nonempty receipt interval required')
    require(equal(before['world']['player']['entity_id'],after['world']['player']['entity_id']),'Owner changed')
    return refined_interval(rows,before,after)


def _bd(player,b):
    require(len(b)==5 and b[:2]==b'\xbd\x03' and b[2] in (10,11),'Only owner naturalBD03 allowed')
    i,v=b[2],int.from_bytes(b[3:],'little')
    require(player['stats'][i]<=v<=player['stats'][i+2],'Natural vital must increase within max')
    player['stats'][i]=v
    if i==10:player['hp']=v
    if i==11 and 'mp' in player:player['mp']=v


def _put(inv,b,actor):
    result=deepcopy(inv)
    if b[0]==0x85:slot,item=inventory_delta(b);group='pocket'
    elif b[0] in (0x8a,0x8b):
        e=equipment_event(b);require(e['actor']==actor,'Remote equipment cannot prove owner transaction')
        slot,item,group=e['slot'],e['item'],'equipment'
    else:return result
    if item is None:result[group].pop(str(slot),None)
    else:result[group][str(slot)]=item
    return result


def _player_equal(expected,actual):
    for k in (*PLAYER_FIELDS,'mp'):
        require((k in expected)==(k in actual) and equal(expected.get(k),actual.get(k)), 'Owner raw/postimage mismatch: '+k)


def synergy_equipment_proof(before,after,body,rows,kind,*,material_item=1018):
    mode=synergy_mode(material_item);equipment_slot=mode['equipment_slot']
    require(type(kind) is str and kind in ('unequip','equip'),'Exact equipment kind required')
    require(type(body) is dict,'Exact request object required')
    interval=_interval(before,after,rows,material_item=material_item);inv=before['world']['inventory']
    if kind=='unequip':
        selection=synergy_selection(before,material_item=material_item);slot=selection['empty_slot'];item=selection['expected_equipment']
        expected=dict(epoch=before['epoch'],equipment_slot=equipment_slot,expected_item=item,request_id=body.get('request_id'))
    else:
        targets=[r for r in inv['pocket'].values() if r['item']==mode['target_item']]
        require(len(targets)==1 and str(equipment_slot) not in inv['equipment'],'Unique actual target and empty selected equipment slot required')
        item=targets[0];slot=item['slot']
        require(item['count']==1 and item['duration']==0 and type(item['synergy_level']) is int
                and 1<=item['synergy_level']<=25,'Actual resulting selected equipment required')
        expected=dict(epoch=before['epoch'],pocket_slot=slot,equipment_slot=equipment_slot,expected_item=item,request_id=body.get('request_id'))
    require(equal(body,expected),'Exact equipment body required; unequip has no pocket_slot')
    actor=before['world']['player']['entity_id']
    model=EquipmentIntent(kind,body['request_id'],before['epoch'],actor=actor,
        pocket_slot=slot if kind=='equip' else None,equipment_slot=equipment_slot,inventory=inv,sequence=0)
    one_command(before,after,136 if kind=='equip' else 137)
    business=[]
    for row in interval:
        b=bytes.fromhex(row['data']);require(b,'Empty packet')
        if b[0] in (0x85,0xbc,0x8a,0x8b):business.append(b)
        else:require(b[0] in VISIBILITY or b[:2]==b'\xbd\x03','Unexpected packet during equipment')
    require([b[0] for b in business]==[0x85,0xbc,0x8a if kind=='equip' else 0x8b]
            and len(business[1])==33 and business[1][1]==3,'Exactly85/one33B BC03/own equipment order required')
    raw=wear_raw(interval,before['epoch'],kind,actor,item,slot,before['world']['player'],equipment_slot=equipment_slot);replay=deepcopy(inv)
    for sequence,row in enumerate(interval,1):
        b=bytes.fromhex(row['data']);post=_put(replay,b,actor)
        model.observe(b,before['epoch'],sequence,inventory_before=replay,inventory_after=post);replay=post
    receipt=model.public();receipt.update(assets_status=receipt['status'],status='confirmed')
    require(receipt['assets_confirmed'] is True and receipt['stats_observed'] is True
            and equal(after['equipment_operation'],receipt),'Complete actual EquipmentIntent receipt mismatch')
    require(equal(replay,after['world']['inventory']),'Full equipment inventory postimage mismatch')
    if 'mp' in raw['player_after_raw']:raw['player_after_raw']['mp']=raw['player_after_raw']['stats'][11]
    _player_equal(raw['player_after_raw'],after['world']['player'])
    return dict(kind=kind,receipt=receipt,raw=deepcopy(interval),wear=raw,
                local_replay_sequence_only=True,actual_sse_floor_verified=False)


def synergy_upgrade_proof(before,after,body,rows,*,material_item=1018):
    mode=synergy_mode(material_item)
    require(type(body) is dict,'Exact request object required')
    interval=_interval(before,after,rows,material_item=material_item);inv=before['world']['inventory'];pocket=deepcopy(inv['pocket'])
    materials=[r for r in pocket.values() if r['item']==material_item];targets=[r for r in pocket.values() if r['item']==mode['target_item']]
    require(len(materials)==len(targets)==1 and str(mode['equipment_slot']) not in inv['equipment'],'Unique selected source/target in pocket required')
    material,target=materials[0],targets[0]
    expected=dict(epoch=before['epoch'],request_id=body.get('request_id'),material_slot=material['slot'],
                    expected_material=material,target_slot=target['slot'],expected_target=target)
    require(equal(body,expected),'Exact current synergy request required')
    model=SynergyUpgrade(body['request_id'],material['slot'],material,target['slot'],target,pocket)
    one_command(before,after,195);role=deepcopy(before['world']['player']);actual=[]
    for row in interval:
        b=bytes.fromhex(row['data']);require(b,'Empty packet')
        if b[0]==0xc4:actual.append(b);model.observe_result(pocket,synergy_result(b))
        elif b[0]==0x85:
            actual.append(b);slot,item=inventory_delta(b)
            if item is None:pocket.pop(str(slot),None)
            else:pocket[str(slot)]=item
            model.observe(pocket,slot)
        elif b[:2]==b'\xbd\x03':_bd(role,b)
        else:require(b[0] in VISIBILITY,'Unexpected packet during synergy; no BC/BE/45/entry')
    receipt=model.public();require(receipt['status'] in ('confirmed','rejected'),'Partial/conflict synergy cannot continue')
    require(receipt['profile_id']==mode['capability']['profile_id']
            and receipt['observed']['result']['result'] in ((0,2,5,6) if material_item==1018 else (0,5,6)),
            'Actual result must belong to selected finite profile')
    order=[0xc4] if receipt['status']=='rejected' else [0xc4,0x85,0x85]
    require([b[0] for b in actual]==order and equal(after['world']['inventory_operation'],receipt),'Unique full real synergy receipt required')
    require(equal(pocket,after['world']['inventory']['pocket']) and equal(inv['equipment'],after['world']['inventory']['equipment']),'Entire synergy inventory mismatch')
    _player_equal(role,after['world']['player'])
    return dict(kind='synergy_upgrade',receipt=receipt,raw=deepcopy(interval),player_after_raw=role,
                outcome=('rejected' if receipt['status']=='rejected' else 'upgraded' if receipt['observed']['result']['result']==0 else 'downgraded'),actual_sse_floor_verified=False)


def _normalize(s,records):
    out=deepcopy(s)
    for r in reversed(records):
        before,after=r['before'],r['after']
        changes=[(g,k,before['world']['inventory'][g].get(k),after['world']['inventory'][g].get(k))
                 for g in ('pocket','equipment') for k in set(before['world']['inventory'][g])|set(after['world']['inventory'][g])
                 if not equal(before['world']['inventory'][g].get(k),after['world']['inventory'][g].get(k))]
        if _clock(s)<_clock(after):
            if _clock(s)>_clock(before):
                require(equal([s['epoch'],s['entry_generation']],[before['epoch'],before['entry_generation']])
                        and all(equal(out['world']['inventory'][g].get(k),left) for g,k,left,_ in changes),'Partial transaction snapshot cannot normalize')
            continue
        for g,k,left,right in changes:
            require(equal(out['world']['inventory'][g].get(k),right),'Completed transaction changed again')
            if left is None:out['world']['inventory'][g].pop(k,None)
            else:out['world']['inventory'][g][k]=deepcopy(left)
    return out


def _owner_segment(previous,state,records,rows):
    old,now=previous['world']['player'],state['world']['player']
    require(equal([old['name'],old['type'],old['cell']],[now['name'],now['type'],now['cell']]),'Owner identity or position changed')
    ea,eb=deepcopy(previous['world']['skill_effects']),deepcopy(state['world']['skill_effects'])
    # A new66 binds its own entity; known_absent is prior-entry history only.
    for key in (('epoch','entity','known_absent') if state['epoch']!=previous['epoch'] else ('epoch',)):
        ea.pop(key,None);eb.pop(key,None)
    require(equal(ea,eb),'Complete current skill effect projection changed')
    if state['epoch']!=previous['epoch']:
        require(len(records)==3 and _clock(previous)>=_clock(records[-1]['after'])
                and state['epoch']>previous['epoch'] and state['entry_generation']>previous['entry_generation'],'Only completed recovery entry allowed')
        prefix=snapshot_rx_prefix(state,rows)
        require(all(bytes.fromhex(r['data'])[0] in VISIBILITY | {0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0xce,0x6a,0x6b,0x6c,0x6d}
                    or bytes.fromhex(r['data'])[:2]==b'\xbd\x03' for r in prefix),
                'Unexpected economic/stat/effect packet in recovery entry')
        entry=refined_entry_proof(rows,state)
        entry_ms=next(r['received_ms'] for r in prefix if bytes.fromhex(r['data'])[0]==0x66)
        old_role=deepcopy(old)
        old_window=dict(epoch=previous['epoch'],bridge_ms=_clock(state))
        for row in snapshot_rx_prefix(old_window,rows):
            if row['received_ms']<=_clock(previous):continue
            require(row['received_ms']<entry_ms,'Retired owner packet after new entry66')
            b=bytes.fromhex(row['data'])
            if b[:2]==b'\xbd\x03':_bd(old_role,b)
            else:require(b[0] in VISIBILITY,'Unexpected old-entry recovery tail')
        role=deepcopy(entry['player66'])
        role.update(hp=role['stats'][10],max_hp=role['stats'][12])
        if 'mp' in old:role['mp']=role['stats'][11]
        # The new66 must preserve the last proved stats. A later natural BD
        # cannot conceal a load rollback, missing cost or changed max/budget.
        _player_equal(old_role,role)
        seen_entry=False
        for row in prefix:
            b=bytes.fromhex(row['data'])
            if b[0]==0x66:seen_entry=True
            elif b[:2]==b'\xbd\x03':
                require(seen_entry,'Natural vital before owned recovery66')
                _bd(role,b)
        _player_equal(role,now)
        require(state['world']['inventory_operation'] is None
                and equal(state['world'].get('inventory_previous'),previous['world'].get('inventory_previous'))
                and equal(state['equipment_operation'],dict(records[-1]['receipt'],prior_session=True)),'Real completed recovery history required')
        return
    require(equal(old['entity_id'],now['entity_id']) and equal(previous['entry_generation'],state['entry_generation']),'Same epoch owner/entry changed');role=deepcopy(old)
    for row in refined_interval(rows,previous,state):
        b=bytes.fromhex(row['data']);require(b,'Empty raw packet')
        record=next((r for r in records if _clock(r['before'])<row['received_ms']<=_clock(r['after'])),None)
        if b[:2]==b'\xbd\x03':_bd(role,b)
        elif b[0] in (0x85,0xc4,0xbc,0x8a,0x8b):
            require(record is not None,'Economic/stat packet outside confirmed receipt window')
            if b[0]==0xbc:
                require(record['kind'] in ('unequip','equip') and len(b)==33 and b[1]==3,'Only proven equipment BC')
                import struct
                require(int.from_bytes(b[30:32],'little')==role['free_points'],'Equipment cannot allocate free points')
                stats=list(struct.unpack_from('<14H',b,2));role.update(stats=stats,hp=stats[10],max_hp=stats[12],free_points=int.from_bytes(b[30:32],'little'),budget=b[32])
                if 'mp' in role:role['mp']=stats[11]
            elif b[0] in (0x8a,0x8b):role['appearance']=equipment_event(b)['appearance']
        else:require(b[0] in VISIBILITY,'Unexpected raw packet outside finite mechanism')
    _player_equal(role,now)


def _timer_sample(state, rows):
    """An original full68 sample, never a cached snapshot's invented timestamp.

    No captured68 retains the caller's former stricter snapshot bound. A present
    but ambiguous/incomplete/nonmatching entry is not evidence for more time.
    """
    prefix=snapshot_rx_prefix(state,rows)
    samples=[r for r in prefix if bytes.fromhex(r['data'])[0]==0x68]
    if not samples:return None
    require(len(samples)==1,'Unique original68 timer sample required')
    sample=samples[0]
    require(all(type(r['epoch']) is int and equal(r['epoch'],state['epoch']) for r in prefix),
            'Timer sample epoch must be the exact current integer')
    require(equal(inventory_entry(bytes.fromhex(sample['data'])),state['world']['inventory']),
            'Original68 timer sample must match complete inventory')
    refined_entry_proof(rows,state)
    entries=[r for r in prefix if bytes.fromhex(r['data'])[0]==0x66]
    require(len(entries)==1 and entries[0]['received_ms']<=sample['received_ms']<=_clock(state)
            and _clock(state)-sample['received_ms']<=600000,
            'Timer sample must follow original66 within the bounded entry observation')
    return dict(source='complete_original68',epoch=state['epoch'],entry_generation=state['entry_generation'],
                received_ms=sample['received_ms'],snapshot_ms=_clock(state),
                original66_ms=entries[0]['received_ms'],packet_hex=sample['data'])


def synergy_asset_observation(initial,previous,state,receipts,rows,*,material_item=1018):
    selection=synergy_selection(initial,material_item=material_item)
    require(type(receipts) is list and len(receipts)<=3,'At most three ordered receipts')
    for s in (initial,previous,state):_state(s,material_item=material_item)
    require(_clock(initial)<=_clock(previous)<=_clock(state)<=_clock(initial)+600000,'600-second monotonic budget')
    timers=[(g,r['item']) for g,rs in initial['world']['inventory'].items() for r in rs.values() if r['duration']>0 and (g,r['item']) in EXISTING_TIMERS]
    require(len(timers)==9 and set(timers)==EXISTING_TIMERS,'Exact nine existing timers required')
    timer_origin=_timer_sample(initial,rows)
    snapshots=[initial,previous,state];proofs=[];end=_clock(initial);ids=set()
    for i,r in enumerate(receipts):
        require(type(r) is dict and set(r)=={'kind','before','after','body','receipt'}
                and r['kind']==('unequip','synergy_upgrade','equip')[i],'Exact ordered receipt record required')
        require(end<=_clock(r['before'])<_clock(r['after'])<=_clock(state),'Ordered receipt times required')
        require(r['before']['epoch']==r['after']['epoch']==initial['epoch'],'Recovery cannot supply old ACK')
        proof=(synergy_upgrade_proof(r['before'],r['after'],r['body'],rows,material_item=material_item) if i==1 else
               synergy_equipment_proof(r['before'],r['after'],r['body'],rows,r['kind'],material_item=material_item))
        require(equal(r['receipt'],proof['receipt']) and r['receipt']['request_id'] not in ids,'Unique actual full receipt required')
        ids.add(r['receipt']['request_id']);end=_clock(r['after']);proofs.append(proof);snapshots += [r['before'],r['after']]
    snapshots.sort(key=_clock);baseline=deepcopy(initial);prior=baseline;raw_prior=initial;evidence=[];verified_timers=set()
    require(len({s['epoch']for s in snapshots if s['epoch']!=initial['epoch']})<=1,'At most one completed recovery')
    for s in snapshots:
        _state(s,material_item=material_item)
        require(equal(s['world']['player']['free_points'],initial['world']['player']['free_points']),'Free points must remain initial value')
        expected_writes=deepcopy(writes(initial))
        for r in receipts:
            if _clock(r['after'])<=_clock(s):
                key='zone:send:'+str({'unequip':137,'synergy_upgrade':195,'equip':136}[r['kind']])
                expected_writes[key]=expected_writes.get(key,0)+1
        if s['epoch']!=initial['epoch']:
            require(len(receipts)==3,'Only completed recovery may add auth writes')
            # Standalone.run resets packet_counts on each authentication entry.
            expected_writes={'zone:send:100':1,'zone:send:105':1}
        require(all(type(v) is int and v>=0 for k,v in s['packet_counts'].items() if k.startswith('zone:send:'))
                and equal(writes(s),expected_writes),'Exact three business writes; cancel/refresh zero; one recovery64/69')
        _owner_segment(raw_prior,s,receipts,rows);normalized=_normalize(s,receipts)
        # Preserve every decoded pet field, beyond the shared stable subset.
        for key,pet in s['world']['pets'].items():
            before=raw_prior['world']['pets'][key]
            if raw_prior['epoch']==s['epoch']:require(equal(before,pet),'Same-entry complete pet projection changed')
            else:
                transient={'origin','record_hex','raw_hash','generation','projection_revision','provenance'}
                require(equal({k:v for k,v in before.items()if k not in transient},
                              {k:v for k,v in pet.items()if k not in transient}),'Cross-entry decoded pet fields changed')

        # Only these fields have just been independently replayed from actual packets.
        for k in (*PLAYER_FIELDS,'mp'):
            if k in baseline['world']['player']:normalized['world']['player'][k]=deepcopy(baseline['world']['player'][k])
        def types(a,b):
            require(type(a) is type(b),'Protected type changed')
            if type(a) is dict:
                require(a.keys()==b.keys(),'Protected fields changed')
                for k in a:types(a[k],b[k])
            elif type(a) is list:
                require(len(a)==len(b),'Protected list changed')
                for x,y in zip(a,b):types(x,y)
        types(assets(baseline['world']),assets(normalized['world']));timer_changes=[];timer_end=None
        if s['epoch']!=raw_prior['epoch'] and timer_origin is not None:
            timer_end=_timer_sample(s,rows)
            require(timer_end is not None,'Complete recovery68 required for original timer origin')
            require(0<=timer_end['received_ms']-timer_origin['received_ms']<=600000,
                    'Bounded monotonic original68 timer observation required')
        for g,items in normalized['world']['inventory'].items():
            for slot,row in items.items():
                start=baseline['world']['inventory'][g][slot]['duration'];prev=prior['world']['inventory'][g][slot]['duration'];value=row['duration']
                require(type(value) is int and 0<=value<=prev<=start,'Timer increased or invalid')
                if value!=prev:
                    start_ms=timer_origin['received_ms'] if timer_end is not None else _clock(initial)
                    end_ms=timer_end['received_ms'] if timer_end is not None else _clock(s)
                    maximum=ceil((end_ms-start_ms)/1000)+1
                    require(s['epoch']!=raw_prior['epoch'] and (g,row['item']) in EXISTING_TIMERS
                            and value>0 and start-value<=maximum,'Only known bounded fresh-entry timer decrease')
                    timer_changes.append(dict(group=g,slot=slot,item=row['item'],before=prev,after=value,
                        initial=start,duration_type=2 if g=='pocket' else 1,maximum_seconds=maximum,
                        observation_start_ms=start_ms,observation_end_ms=end_ms,
                        origin=deepcopy(timer_origin) if timer_end is not None else dict(source='snapshot_fallback',epoch=initial['epoch']),
                        endpoint=deepcopy(timer_end) if timer_end is not None else dict(source='snapshot_fallback',epoch=s['epoch']),
                        online_upper_bound_is_observation_span=True))
                    verified_timers.add((g,slot))
        # The shared helper has its own snapshot-based timer bound. Only these
        # independently proved fields are restored in disposable comparison
        # copies; every original clock and every other asset field stays intact.
        compare_prior,compare_now=deepcopy(prior),deepcopy(normalized)
        for g,slot in verified_timers:
            for comparison in (compare_prior,compare_now):
                comparison['world']['inventory'][g][slot]['duration']=baseline['world']['inventory'][g][slot]['duration']
        evidence.append(dict(assets=protected_assets(baseline,compare_prior,compare_now),timers=timer_changes));prior,raw_prior=normalized,s
    return dict(selection=selection,receipts=[r['kind']for r in receipts],request_ids=[r['receipt']['request_id']for r in receipts],
                proofs=proofs,observations=evidence,elapsed_seconds=(_clock(state)-_clock(initial))/1000,
                actual_sse_floor_verified=False,selected_sql_verified=False,timer_origin=timer_origin)
