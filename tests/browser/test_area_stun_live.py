"""Opt-in one original11/lv1 cast, or --heal12 for one stationary self12/lv2.
Shared login/move/snapshot/logout transport; only root may execute live.
No retries for random outcomes or attempts to manufacture a multi-target sample.
"""
import argparse
from copy import deepcopy
import hashlib,json,subprocess,sys
from live_owned_session import ROOT,ORIGIN,OwnedSession,require,stable_assets,source_hashes
from test_pet_heal_live import complete,writes
from test_fireball_live import prepare_monster_target,differences,walk,monster_visible,ensure_monster_visibility,INTERIOR_PARTY
EXTRA=(__file__,'tests/browser/test_fireball_live.py','tests/browser/test_pet_heal_live.py','docs/evidence/t774-area-stun-config-01.json')
PROFILE=dict(skill=11,level=1,target='monster',mp_cost=110,max_distance=4,target_range=4,cooldown_ms=6000,duration_ms=4500)
NO_CENTER='No fresh stationary area center in range; no cast'
HEAL12_PROFILE=dict(skill=12,level=2,target='own_area_center',mp_cost=100,max_distance=8,target_range=4,cooldown_ms=5000,duration_ms=0)
HEAL12_EXTRA=(__file__,'tests/browser/test_pet_heal_live.py','tests/browser/test_fireball_live.py',
    'tests/browser/test_self_effect_family_live.py','tests/unit/test_area_heal_live_driver.py',
    'docs/evidence/t861-area-heal-config-01.json')

def heal12_ready(s):
    w=s.get('world')or{}
    return complete(s) and w.get('synthesis_techniques_complete') is True and all(
        p.get('stats_current') is True for p in w.get('pets',{}).values())

def select_heal12(s):
    """Freeze only this pre-send owner's identities, never infer the actual list."""
    require(heal12_ready(s) and s.get('area_heal_capability')==HEAL12_PROFILE,'Fresh complete12/lv2 capability required')
    w=s['world'];p=w['player'];owner=p['entity_id'];stats=p['stats']
    require(p['name']=='arlen1707' and p['type']==0 and 0<=owner<=1023,'Fresh owned slot0 character required')
    require(len(stats)==14 and all(type(v)is int and 0<=v<=65535 for v in stats)
            and 0<p['hp']==stats[10]<=p['max_hp']==stats[12] and 100<=stats[11]<=stats[13],
            'Complete living owner stats and100MP required')
    require([r['level'] for r in w['skills'] if r['skill']==12]==[2],'Fresh learned12/lv2 required')
    motions=[m for m in s['latest'] if m['slot']==0]
    require(len(motions)==1 and motions[0].get('generation')==0 and motions[0].get('position_valid') is True
            and not motions[0].get('position_requires_resync') and motions[0]['cell']==motions[0]['target'],
            'Fresh stationary owner center required')
    require(s['pending'] is None and not w['combat']['target'] and not w['pickup_pending'],'Peaceful idle required')
    require(not any(e.get('kind') in (0,1,2,3) and e.get('id')!=owner for e in w['entities'].values()),
            'Other players or their pets visible; do not area cast')
    target=dict(kind=3,id=owner,generation=0,resource=0)
    owned=[dict(target,hp=stats[10],max_hp=stats[12])]
    for pet in w['pets'].values():
        if pet['storage']!=0:continue
        ps=pet['stats'];slot=pet['slot']
        require(type(slot)is int and 0<=slot<=2 and pet['generation']>0 and pet['resource']>0
                and len(ps)==14 and all(type(v)is int and 0<=v<=65535 for v in ps)
                and 0<=pet['hp']==ps[10]<=pet['max_hp']==ps[12] and ps[12]>0 and ps[11]<=ps[13],
                'Complete current active-pet stats required')
        owned.append(dict(kind=slot,id=owner,generation=pet['generation'],resource=pet['resource'],hp=ps[10],max_hp=ps[12]))
    require(len({t['kind'] for t in owned})==len(owned)<=4,'Unique current owned identities required')
    return target,owned

def heal12_proofs(rows,epoch,target,owned,before_mp):
    """Independent raw HP streams plus adjacent owner MP; 95 values stay nominal.

    No result-time MP equality, predicted targets, HP arithmetic, or45 required.
    Lifecycles in this finite no-summon window invalidate frozen attribution.
    """
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from area_heal_codec import area_heal_result
        result=dict(area_results=[],owner_mp=[],adjacent_mp_debits=[],hp_streams=[],invalidations=[])
        by_kind={t['kind']:dict(target={k:t[k] for k in ('kind','id','generation','resource')},observations=[])
                 for t in owned}
        result['hp_streams']=list(by_kind.values());last=before_mp
        for i,row in enumerate(rows):
            if row['epoch']!=epoch:continue
            b=bytes.fromhex(row['data'])
            if not b:continue
            if b[0] in (0x53,0x67,0x8e,0x8f,0x66):
                result['invalidations'].append(dict(index=i,opcode=b[0]));continue
            if b[0]==0x95:
                # Other skill traffic is unrelated; malformed12 is a failed proof.
                if len(b)<10 or int.from_bytes(b[7:9],'little')!=12:continue
                a=area_heal_result(b)
                if (a['source_kind'],a['source_id'],a['target_kind'],a['target_id'],a['level'])==(3,target['id'],target['kind'],target['id'],2):
                    result['area_results'].append(dict(index=i,parsed=a))
            hp=mp=None;kind=None
            if b[0] in (0xbc,0xbd) and len(b)>1 and b[1]<=3:
                kind=b[1]
                if b[0]==0xbd:
                    require(len(b)==5,'Malformed BD evidence')
                    value=int.from_bytes(b[3:5],'little')
                    if b[2]==10:hp=value
                    if kind==3 and b[2]==11:mp=value
                else:
                    require(len(b)==(33 if kind==3 else 31),'BC03 requires33B; petBC requires31B')
                    hp=int.from_bytes(b[22:24],'little')
                    if kind==3:mp=int.from_bytes(b[24:26],'little')
                if hp is not None and kind in by_kind:
                    by_kind[kind]['observations'].append(dict(index=i,value=hp,raw=b.hex()))
                if mp is not None:
                    observation=dict(index=i,before=last,after=mp,raw=b.hex())
                    result['owner_mp'].append(observation)
                    if last-mp==100:result['adjacent_mp_debits'].append(observation)
                    last=mp
        return result
    finally:sys.path.pop(0)

def verify_heal12_proofs(proof,op,owned):
    require(op['status']=='confirmed' and op.get('raw_result')==1 and op.get('mp_observed') is True
            and op.get('area_observed') is True,'Confirmed12 MP/95 receipt required')
    require(not proof['invalidations'],'Owned generation changed during raw observation window')
    require(len(proof['adjacent_mp_debits'])==1 and
            sum(r['after']<r['before'] for r in proof['owner_mp'])==1,'Exactly one adjacent100MP debit required')
    require(len(proof['area_results'])==1,'Exactly one matching actual95 required')
    actual=proof['area_results'][0]['parsed']
    require(actual['raw_result']==1 and actual['results']==[
        {k:r[k] for k in ('kind','id','raw_result','value')} for r in op['results']], 'Actual95 ordered values/list differ')
    identities={(t['kind'],t['id']):{k:t[k] for k in ('kind','id','generation','resource')} for t in owned}
    require(len({(r['kind'],r['id']) for r in op['results']})==len(op['results']),'Duplicate95 identities')
    owner=op['target']['id']
    for row in op['results']:
        require(row['raw_result']==1 and row['kind']<=3,'Unsupported95 result')
        if row['id']!=owner:
            require(row['target'] is None and row['hp_observed'] is None,'Foreign owner row must remain unbound')
            continue
        target=identities.get((row['kind'],row['id']))
        require(target is not None and row['target']==target and row['hp_observed'] is True,'Actual owned row lacks frozen identity/HP')
        streams=[r for r in proof['hp_streams'] if r['target']==target]
        require(len(streams)==1 and streams[0]['observations'],'Actual owned row lacks BD/BC HP')

def heal12_assets(reference,state,previous,elapsed):
    """Check all protected assets, recording vitals across recovery without save claims."""
    from test_self_effect_family_live import EXISTING_TIMERS
    require(heal12_ready(state) and state['connected'] and 0<=elapsed<=360,'Complete finite asset observation required')
    a,b=assets(reference['world']),assets(state['world']);w=state['world'];prior=previous['world']
    record=dict(differences=deepcopy(differences(a,b)),crossed_epoch=state['epoch']!=previous['epoch'],vitals=[],timers=[])
    actors=[('owner',w['player'],prior['player'])]+[(k,p,prior['pets'][k]) for k,p in w['pets'].items() if p['storage']==0]
    for key,p,old in actors:
        require(len(p['stats'])==14 and p['hp']==p['stats'][10] and p['max_hp']==p['stats'][12], 'Incomplete current vitals')
        for index in (10,11):
            value=p['stats'][index]
            require(type(value)is int and 0<=value<=p['stats'][index+2], 'Vitals outside server maximum')
            if not record['crossed_epoch'] and not (key=='owner' and index==11):
                require(value>=old['stats'][index],'Unexpected same-entry HP/petMP decrease')
            record['vitals'].append(dict(actor=key,index=index,before=old['stats'][index],after=value))
        if key=='owner':
            b['player']['hp']=a['player']['hp'];b['player']['stats'][10]=a['player']['stats'][10]
        else:b['pets'][key]['stats'][10:12]=a['pets'][key]['stats'][10:12]
    for group,items in b['inventory'].items():
        require(items.keys()==a['inventory'][group].keys(),'Inventory slots changed')
        for slot,item in items.items():
            old=a['inventory'][group][slot];duration=item['duration']
            if duration!=old['duration']:
                require((group,old['item']) in EXISTING_TIMERS and type(duration)is int
                        and 0<duration<=prior['inventory'][group][slot]['duration']<=old['duration']
                        and old['duration']-duration<=elapsed+5,'Unexpected item duration change')
                record['timers'].append(dict(group=group,slot=slot,before=old['duration'],after=duration))
                item['duration']=old['duration']
    require(a==b,'Protected assets changed; inspect full snapshots')
    require(w['player']['cell']==reference['world']['player']['cell'],'Owner moved')
    return record

def run_heal12(x,raw):
    import time
    started=time.monotonic();p=x.page
    p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    p.wait_for_function('!!window.areaHealUI && !!window.gameplay && !!window.worldPreview?.live')
    require(raw.exists(),'Non-authentication raw capture required')
    x.select_owned_character(0,'arlen1707')
    initial=x.snapshot('fresh_entry',x.wait(heal12_ready));select_heal12(initial)
    require(writes(initial)=={'zone:send:100':1,'zone:send:105':1},'Fresh entry already has business writes')
    x.report['asset_observations']=[]
    p.wait_for_function('worldPreview.live.ready && areaHealUI.bound() && areaHealUI.gate()===""')
    x.panel('skills');p.locator('#area-heal-target').select_option('3')
    count=len(x.report['requests']);counts=writes(initial)
    p.locator('#area-heal-select').click();x.shot('preview');p.locator('#area-heal-cancel').click()
    require(len(x.report['requests'])==count and writes(x.state())==counts,'Selection/cancel sent command')
    x.report['cancel_zero_POST']=True
    p.locator('#area-heal-select').click()
    before=x.snapshot('before_cast');target,owned=select_heal12(before);entry=before['epoch'];mp=before['world']['player']['stats'][11]
    require(entry==initial['epoch'],'Entry changed before cast')
    x.report['asset_observations'].append(heal12_assets(initial,before,initial,time.monotonic()-started))
    require(p.evaluate('areaHealUI.preview && ({mp:areaHealUI.preview.mp,target:areaHealUI.preview.target})')==dict(mp=mp,target=target), 'Preview changed; no cast retry')
    x.report['frozen_owned_targets']=deepcopy(owned);x.save();offset=raw.stat().st_size
    x.click('#area-heal-confirm','/api/skill/area-heal',dict(epoch=entry,expected=dict(skill=12,level=2,mp=mp),target=target),fresh=True)
    request_id=x.report['requests'][-1]['body']['request_id']
    def terminal(s):
        op=(s.get('world')or{}).get('skill_operation')or{}
        return s['epoch']!=entry or op.get('request_id')==request_id and op.get('status') in ('confirmed','rejected','unconfirmed','conflict')
    s=x.snapshot('cast_result',x.wait(terminal,timeout=15));op=deepcopy((s.get('world')or{}).get('skill_operation'))
    x.report['cast_receipt']=op;x.shot('result')
    with raw.open('rb')as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    x.report['raw_proofs']=heal12_proofs(rows,entry,target,owned,mp);x.save()
    check_cast_counts(before,s);x.report['unique_actual98']=True
    require(op and op['epoch']==entry and op['request_id']==request_id and op['kind']=='area_heal'
            and op['skill']==12 and op['level']==2 and op['target']==target and op['expected']==dict(mp=mp,cost=100),'Current12 receipt context differs')
    # Do not bind raw slot HP to a replacement pet, even if the95 has no pet row.
    for t in owned:
        if t['kind']==3:continue
        pet=s['world']['pets'].get('0:'+str(t['kind']))
        require(pet and pet['generation']==t['generation'] and pet['resource']==t['resource'],'Frozen pet replaced during cast')
    x.report['asset_observations'].append(heal12_assets(initial,s,before,time.monotonic()-started))
    previous=deepcopy(s)
    x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.snapshot('recovered',x.wait(lambda s:heal12_ready(s) and s['epoch']>entry,timeout=60))
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a command')
    require([r['path'] for r in x.report['requests']]==['/api/login','/api/characters/select','/api/skill/area-heal','/api/resync'],'Unexpected HTTP count/order')
    current=s['world'].get('skill_operation')
    require(current is None or current.get('prior_session') is True and current.get('epoch')==entry,'Recovery inherited current receipt')
    x.report['asset_observations'].append(heal12_assets(initial,s,previous,time.monotonic()-started))
    x.report.update(recovery_no_replay=True,natural_gains_persistence_claimed=False)
    x.shot('recovered');x.close()
    verify_heal12_proofs(x.report['raw_proofs'],op,owned)
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors or source drift')
    x.report.update(status='observed_confirmed_requires_asset_review',protected_assets_verified=True,source_hashes_stable=True);x.save()

def recoverable_selection(error):
    return str(error)==NO_CENTER

def assets(world):
    result=stable_assets(world)
    result['initial_44']=deepcopy(world['initial_sections']['0x44'])
    result['synthesis_techniques']=deepcopy(world['synthesis_techniques'])
    return result

def check_cast_counts(before,after):
    require(after['epoch']==before['epoch'],'Original cast entry lost; unique actual98 unverified')
    expected=writes(before);expected['zone:send:152']=expected.get('zone:send:152',0)+1
    require(writes(after)==expected,'Actual cast writes differ from exactly one98')

def select(s):
    require(complete(s) and s.get('area_stun_capability')==PROFILE,'Fresh fixed area capability required')
    w=s['world'];owner=next(u for u in s['latest'] if u['slot']==0)
    require(owner.get('position_valid') is True and owner['cell']==owner['target'] and not owner.get('position_requires_resync'),'Fresh stationary owner required')
    require(any(r['skill']==11 and r['level']==1 for r in w['skills']) and w['player']['stats'][11]>=110,'Current learned skill and MP required')
    # This is a test-scope guard, not a replacement for the original PK mask.
    require(not any(e.get('kind') in (0,1,2,3) and e.get('id')!=w['player']['entity_id'] for e in w['entities'].values()),'Other players or their pets visible; do not area cast')
    living=[e for e in w['entities'].values() if e.get('kind')==4 and e.get('status')!=1 and e.get('hp',0)>0]
    require(not any(4 in (m.get('skill_observations')or{}).get('active_skills',[]) or (m.get('area_skill_observations')or{}).get('reported_success') for m in living),'Existing observed effect; do not reset observations to select a center')
    rows=[]
    for e in living:
        if not 0<=e['id']<=1023 or ('target' in e and e['target']!=e['cell']) or ('target' not in e and 'deadline' in e):continue
        distance=max(abs(a-b) for a,b in zip(owner['cell'],e['cell']))
        if distance>4:continue
        nearby=[m for m in living if all(c-4<=v<c+4 for c,v in zip(e['cell'],m['cell']))]
        if any(4 in (m.get('skill_observations')or{}).get('active_skills',[]) or (m.get('area_skill_observations')or{}).get('reported_success') for m in nearby):continue
        rows.append((-len(nearby),distance,e['id'],e))
    require(rows,NO_CENTER)
    return min(rows,key=lambda r:r[:3])[3]

def proofs(rows,epoch,source,target,before_mp):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from area_skill import area_stun_result
        from skill_effects import skill_effects
        result=[];debits=[];ends=[];last=before_mp
        for i,row in enumerate(rows):
            if row['epoch']!=epoch:continue
            b=bytes.fromhex(row['data'])
            if b[0]==0x95:
                a=area_stun_result(b)
                if (a['source_kind'],a['source_id'],a['target_kind'],a['target_id'])==(3,source,4,int(target['key'][2:])):result.append(dict(index=i,parsed=a))
            value=None
            if len(b)==5 and b[:3]==b'\xbd\x03\x0b':value=int.from_bytes(b[3:5],'little')
            elif len(b)==31 and b[:2]==b'\xbc\x03':value=int.from_bytes(b[24:26],'little')
            if value is not None:
                if last-value==110:debits.append(dict(index=i,before=last,after=value))
                last=value
            if b[0]==0x45:
                a=skill_effects(b)
                if a['kind']==4 and a['action']==1 and any(e['skill']==11 for e in a['effects']):ends.append(dict(index=i,parsed=a))
        return dict(area_results=result,adjacent_mp_debits=debits,server_ends=ends)
    finally:sys.path.pop(0)

def run(x,raw):
    p=x.page;s=prepare_monster_target(x,select,recoverable_selection=recoverable_selection);require(p.evaluate('!!window.areaStunUI'),'Normal area UI missing')
    target=select(s);p.locator('#monster-list').select_option(target['key']);x.panel('skills')
    count=len(x.report['requests']);cancel_counts=writes(s);p.locator('#area-stun-select').click();x.shot('preview');p.locator('#area-stun-cancel').click()
    require(len(x.report['requests'])==count and writes(x.state())==cancel_counts,'Cancel sent a command');x.report['cancel_zero_POST']=True
    s=x.snapshot('before_cast');before=deepcopy(s);entry=s['epoch'];target=select(s);identity={k:target[k] for k in ('key','resource','entry_generation')};mp=s['world']['player']['stats'][11]
    p.locator('#monster-list').select_option(target['key']);p.locator('#area-stun-select').click();require(p.evaluate('areaStunUI.preview?.mp')==mp,'Preview changed; no cast retry')
    offset=raw.stat().st_size
    x.click('#area-stun-confirm','/api/skill/area-stun',dict(epoch=entry,expected=dict(skill=11,level=1,mp=mp),target=identity),fresh=True)
    request_id=next(q['body']['request_id'] for q in reversed(x.report['requests']) if q['path']=='/api/skill/area-stun')
    def terminal(s):
        op=(s.get('world')or{}).get('skill_operation')or{}
        return op.get('kind')=='area_stun' and op.get('request_id')==request_id and op.get('status')in('confirmed','rejected','unconfirmed','conflict')
    s=x.wait(terminal,timeout=15)
    op=deepcopy(s['world']['skill_operation']);x.report['cast_receipt']=op;x.snapshot('cast_result',s);x.shot('result')
    check_cast_counts(before,s);x.report['unique_actual98']=True
    require(op['epoch']==entry and op['target']==identity and op['expected']==dict(mp=mp,cost=110),'Receipt context or expected MP mismatch')
    if op['status']=='confirmed':
        associated=[r['target'] for r in op['results'] if r['raw_result']==1 and r.get('target')]
        def ended(s):
            if s['epoch']!=entry:return False
            for target in associated:
                e=(s.get('world')or{}).get('entities',{}).get(target['key'],{});o=e.get('area_skill_observations')or{}
                if e.get('entry_generation')!=target['entry_generation'] or o.get('target')!=target or not o.get('end_observed'):return False
            return True
        # No retry/extra cast if a previous longer server effect prevents a new end.
        try:
            s=x.wait(ended,timeout=12);x.report['associated_ends_observed']=len(associated)
        except AssertionError as error:
            if str(error)!='Timed out; result unknown; no resend':raise
            s=x.state();x.report['end_observation_incomplete']=True
        x.snapshot('end_observation',s);x.shot('ends')
    with raw.open('rb') as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    x.report['raw_proofs']=proofs(rows,entry,before['world']['player']['entity_id'],identity,mp);x.save()
    if op['status']=='confirmed':
        require(op['mp_observed'] and op['area_observed'] and op['raw_result']==1,'Receipt missing MP/95 flags')
        receipts=[{k:r[k] for k in ('kind','id','raw_result')} for r in op['results']]
        require(x.report['raw_proofs']['adjacent_mp_debits'] and any(r['parsed']['raw_result']==1 and r['parsed']['results']==receipts for r in x.report['raw_proofs']['area_results']),'Actual MP/95 list proof absent')
    check_cast_counts(before,s)
    if s['epoch']==entry and s['ready']:x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a command')
    require(len([q for q in x.report['requests'] if q['path']=='/api/skill/area-stun'])==1,'More than one cast')
    require(all(not (e.get('area_skill_observations')or{}).get('reported_success') and not (e.get('area_skill_observations')or{}).get('end_observed') for e in s['world']['entities'].values()),'New entry inherited reports')
    x.report['recovery_no_replay']=True;x.shot('recovered');final=x.snapshot('pre_logout');x.report['asset_differences']=differences(assets(before['world']),assets(final['world']))
    x.report['owner_mp']={'before':mp,'cast_result':x.report['raw_proofs']['adjacent_mp_debits'],'recovered':final['world']['player']['stats'][11],'recovered_max':final['world']['player']['stats'][13]}
    x.close()
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors or source drift')
    x.report.update(status='observed_'+op['status']+'_requires_asset_review',source_hashes_stable=True);x.save()


DAMAGE13_PROFILE=dict(skill=13,level=2,target='monster',mp_cost=100,max_distance=8,target_range=4,cooldown_ms=4500,duration_ms=0)
DAMAGE13_EXTRA=EXTRA+('docs/evidence/t884-hunting-maps-01.json','docs/evidence/t876-area-damage-config-01.json','tests/unit/test_area_damage_live_driver.py')


def approach_damage_habitat(x,s):
    """Current fixed spawn config is a walking hint, never a target identity."""
    map_id=s['world']['map']
    if map_id not in ('113','114'):return ensure_monster_visibility(x,s)
    config=json.loads((ROOT/'docs/evidence/t884-hunting-maps-01.json').read_text())
    require(config['complete'] and [int(map_id),1] in config['zones'],'Current enabled hunting map configuration missing')
    layers=sorted({row[i+1] for row in config['mobs'] for i in range(2,20,3) if row[i]==int(map_id) and row[i+2]>0})
    require(layers==[1,2],'Unexpected hunting region configuration')
    goal=x.page.evaluate('''layers=>{
      const w=worldPreview,from=w.sim.player.cell,regions=w.data.region_metadata?.ordered_regions;
      if(!Array.isArray(regions))throw Error('No original region metadata');
      const bytes=Uint8Array.from(atob(w.liveWorld.map_collision.metadata_b64),c=>c.charCodeAt(0)),meta=new DataView(bytes.buffer);
      const options=[];
      for(const r of regions.filter(r=>layers.includes(r.label))){
       const px=Math.max(r.xmin,Math.min(r.xmax,from.x)),py=Math.max(r.ymin,Math.min(r.ymax,from.y));
       for(const [x,y] of [[px,py],[r.xmin,r.ymin],[r.xmin,r.ymax],[r.xmax,r.ymin],[r.xmax,r.ymax],[Math.floor((r.xmin+r.xmax)/2),Math.floor((r.ymin+r.ymax)/2)]]){
        const goal={x,y},route=w.nav.find(from,goal);
        if(route.status!=='ok'||route.path.length<2||route.path.length>129||!route.path.every(p=>meta.getUint16(2*(p.x*256+p.y),true)<100))continue;
        const plan=w.planMove(goal,{route:'astar',maxSteps:8,maxNativeSteps:9});
        if(plan.status==='ok'&&(__INTERIOR__)(w,plan))options.push({cell:[x,y],length:route.path.length,region:r});
       }
      }options.sort((a,b)=>a.length-b.length);return options[0]||null;
    }'''.replace('__INTERIOR__',INTERIOR_PARTY),layers)
    require(goal is not None,'No bounded interior route to original habitat; no cast')
    x.report['habitat_walking_hint']=dict(map=map_id,**goal);x.save()
    s=walk(x,goal['cell'],limit=18,stop_when=lambda s:complete(s) and monster_visible(s))
    x.snapshot('habitat_approach',s)
    if not monster_visible(s):s=x.wait(monster_visible,timeout=5)
    epoch=s['epoch'];x.write('/api/resync',dict(epoch=epoch),lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
    s=x.wait(lambda s:complete(s) and s['epoch']>epoch and monster_visible(s),timeout=60)
    x.snapshot('habitat_fresh_entry',s)
    return s

def select_damage13(s):
    require(complete(s) and s.get('area_damage_capability')==DAMAGE13_PROFILE,'Fresh fixed13/lv2 capability required')
    w=s['world'];owner=next(u for u in s['latest'] if u['slot']==0)
    require(owner.get('position_valid') is True and owner['cell']==owner['target'] and not owner.get('position_requires_resync'),'Fresh stationary owner required')
    learned=[r for r in w['skills'] if r['skill']==13]
    require(len(learned)==1 and learned[0]['level']==2 and w['player']['stats'][11]>=100,'Current learned13 and MP required')
    require(not any(e.get('kind') in (0,1,2,3) and e.get('id')!=w['player']['entity_id'] for e in w['entities'].values()),'Other players or their pets visible; do not area cast')
    living=[e for e in w['entities'].values() if e.get('kind')==4 and e.get('status')!=1 and e.get('hp',0)>0]
    rows=[]
    for e in living:
        if not 0<=e['id']<=1023 or ('target' in e and e['target']!=e['cell']) or ('target' not in e and 'deadline' in e):continue
        distance=max(abs(a-b) for a,b in zip(owner['cell'],e['cell']))
        if distance>8:continue
        nearby=[m for m in living if all(c-4<=v<c+4 for c,v in zip(e['cell'],m['cell']))]
        rows.append((-len(nearby),distance,e['id'],e))
    require(rows,NO_CENTER)
    return min(rows,key=lambda r:r[:3])[3]

def damage13_proofs(rows,epoch,source,target,before_mp):
    # Offline deterministic extraction. Never infers a random outcome from HP.
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from area_damage_codec import area_damage_result
        from skill_cast import skill_alarm
        result=dict(area_results=[],alarms=[],adjacent_mp_debits=[]);last=before_mp
        for i,row in enumerate(rows):
            if row['epoch']!=epoch:continue
            b=bytes.fromhex(row['data']);value=None
            if b[0]==0x95 and len(b)>=12 and int.from_bytes(b[7:9],'little')==13:
                a=area_damage_result(b)
                if (a['source_kind'],a['source_id'],a['target_kind'],a['target_id'],a['level'])==(3,source,4,int(target['key'][2:]),2):result['area_results'].append(dict(index=i,parsed=a))
            if b[0]==0x99:
                a=skill_alarm(b)
                if (a['caster_kind'],a['target_kind'],a['target_id'],a['skill'])==(3,4,int(target['key'][2:]),13):result['alarms'].append(dict(index=i,parsed=a))
            if len(b)==5 and b[:3]==b'\xbd\x03\x0b':value=int.from_bytes(b[3:5],'little')
            elif len(b)==33 and b[:2]==b'\xbc\x03':value=int.from_bytes(b[24:26],'little')
            if value is not None:
                if last-value==100:result['adjacent_mp_debits'].append(dict(index=i,before=last,after=value))
                last=value
        return result
    finally:sys.path.pop(0)

def verify_damage13_receipt(op,proof):
    if op['status']=='confirmed':
        require(op['mp_observed'] and op['area_observed'] and op['raw_result']==1,'Confirmed13 MP/95 required')
        rows=[{k:r[k] for k in ('kind','id','raw_result','value')} for r in op['results']]
        require(len(proof['area_results'])==1 and proof['area_results'][0]['parsed']['raw_result']==1 and proof['area_results'][0]['parsed']['results']==rows and proof['adjacent_mp_debits'],'Actual13 exact ordered95 and MP proof absent')
        require(not any(a['parsed']['raw_result']==0 for a in proof['alarms']),'Successful receipt contradicts random failure')
    elif op['status']=='failed':
        require(op.get('failure_reason')=='random_failure' and op['raw_result']==0 and not op['mp_observed'] and not op['area_observed'] and not op['results'],'Failed13 receipt differs')
        require(len(proof['alarms'])==1 and proof['alarms'][0]['parsed']['raw_result']==0 and not proof['area_results'] and not proof['adjacent_mp_debits'],'Known random failure lacks actual99 or has contradictory cost/95')
    else:require(False,'13 actual result not accepted; preserve evidence without retry')

def run_damage13(x,raw):
    p=x.page;s=prepare_monster_target(x,select_damage13,recoverable_selection=recoverable_selection,allowed_start_maps=('111','112','113','114'),visibility_strategy=approach_damage_habitat)
    require(p.evaluate('!!window.areaDamageUI'),'Normal13 UI missing');target=select_damage13(s)
    p.locator('#monster-list').select_option(target['key']);x.panel('skills');count=len(x.report['requests']);cancel_counts=writes(s)
    p.locator('#area-damage-select').click();x.shot('preview');p.locator('#area-damage-cancel').click()
    require(len(x.report['requests'])==count and writes(x.state())==cancel_counts,'Cancel sent a command');x.report['cancel_zero_POST']=True
    s=x.snapshot('before_cast');before=deepcopy(s);entry=s['epoch'];target=select_damage13(s);identity={k:target[k] for k in ('key','resource','entry_generation')};mp=s['world']['player']['stats'][11]
    p.locator('#monster-list').select_option(target['key']);p.locator('#area-damage-select').click()
    require(p.evaluate('areaDamageUI.preview?.mp')==mp,'Preview changed; no cast retry');offset=raw.stat().st_size
    x.click('#area-damage-confirm','/api/skill/area-damage',dict(epoch=entry,expected=dict(skill=13,level=2,mp=mp),target=identity),fresh=True)
    request_id=next(q['body']['request_id'] for q in reversed(x.report['requests']) if q['path']=='/api/skill/area-damage')
    def terminal(s):
        op=(s.get('world')or{}).get('skill_operation')or{}
        return op.get('kind')=='area_damage' and op.get('request_id')==request_id and op.get('status')in('confirmed','failed','rejected','unconfirmed','conflict')
    s=x.wait(terminal,timeout=15);op=deepcopy(s['world']['skill_operation']);x.report['cast_receipt']=op;x.snapshot('cast_result',s);x.shot('result')
    check_cast_counts(before,s);x.report['unique_actual98']=True
    require(op['epoch']==entry and op['target']==identity and op['expected']==dict(mp=mp,cost=100),'13 context or expected cost differs')
    with raw.open('rb')as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    proof=damage13_proofs(rows,entry,before['world']['player']['entity_id'],identity,mp);x.report['raw_proofs']=proof;x.save();verify_damage13_receipt(op,proof)
    x.report['actual_result_count']=len(op['results']);x.report['actual_damage_rows']=sum(r['kind']==4 and r['raw_result']==1 for r in op['results'])
    # Recovery is a deliberate separate player action, never an automatic failed-cast retry.
    x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a command')
    require(len([q for q in x.report['requests'] if q['path']=='/api/skill/area-damage'])==1,'More than one13 cast')
    history=s['world'].get('skill_operation')or{}
    require(history.get('request_id')==request_id and history.get('status')==op['status'] and history.get('prior_session')is True,'Recovery lost known13 terminal history')
    x.report['recovery_no_replay']=True;x.shot('recovered');final=x.snapshot('pre_logout')
    # Preserve FULL differences. Legitimate combat XP, drops, HP and natural ticks need root review.
    x.report['asset_differences']=deepcopy(differences(assets(before['world']),assets(final['world'])))
    x.report['owner_mp']={'before':mp,'cast_result':proof['adjacent_mp_debits'],'recovered':final['world']['player']['stats'][11]}
    x.close();require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors or source drift')
    x.report.update(status='observed_'+op['status']+'_requires_asset_review',source_hashes_stable=True);x.save()

def main():
    p=argparse.ArgumentParser(description=__doc__);m=p.add_mutually_exclusive_group();m.add_argument('--heal12',action='store_true');m.add_argument('--damage13',action='store_true');p.add_argument('--execute',action='store_true');p.add_argument('--output',required=True);p.add_argument('--gateway-pid',type=int,required=True);a=p.parse_args()
    require(a.execute and a.gateway_pid>0,'Explicit root-owned execution required');out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t881-area-damage-actual' if a.damage13 else 't867-area-heal-actual' if a.heal12 else 't774-area-stun-actual'),'Fresh dedicated output');out.mkdir(exist_ok=False)
    r=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['Exactly one cast, no random-outcome retry.','Returned success is not proof of effect refresh; missing ends are explicit.','Full asset differences require root review; no SQL/Windows/PK proof.'])
    if a.heal12:r.update(mode='heal12',limits=['One stationary self12/lv2 cast; actual95 membership only; no movement/damage/retry.',
        'Nominal95 values are not net HP gain; foreign rows never bind own pets.',
        'Recovery HP/MP differences require root review; no persistence fix, rejection, remote/PK, lv1 or Windows claim.'])
    if a.damage13:r.update(mode='damage13',limits=['Exactly one normal13/lv2 cast; no automatic retry for random outcome.','Actual ordered95/MP or explicit99(0) required; full assets and combat changes need root review.','No PK, Windows, lv1, rejected or unconfirmed-cutpoint claim.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists()else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version;x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=DAMAGE13_EXTRA if a.damage13 else HEAL12_EXTRA if a.heal12 else EXTRA)
        try:(run_damage13 if a.damage13 else run_heal12 if a.heal12 else run)(x,raw)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200] if type(e)is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:
                if (a.heal12 or a.damage13) and x.owned and r['requests'] and r['requests'][-1]['path']=='/api/logout':
                    r['cleanup_error']='SentLogoutUnverifiedNoRetry'
                else:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb')as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k)for k in('status','failure','ended_offline','cleanup_error')},ensure_ascii=False));return 0 if r['status'].startswith('observed_')else 1
if __name__=='__main__':raise SystemExit(main())
