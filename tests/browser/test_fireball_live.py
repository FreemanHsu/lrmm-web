"""Root opt-in: normal movement, one fireball, owned recovery and logout.
Never retries a cast, auto-attacks, picks up or rewrites an ambiguous result.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import subprocess
import sys
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes
from test_pet_heal_live import complete, writes

EXTRA=(__file__,'tests/browser/test_pet_heal_live.py','docs/evidence/t726-fireball-config-01.json',
       'gateway/fireball_profiles.py','docs/evidence/t752-target-skill-family-config-01.json',
       'tests/browser/test_self_effect_family_live.py')

# Read-only preview of the normal worldPreview.command input and its exact
# existing sparse-pet move body. Never sends or changes simulation state.
INTERIOR_PARTY=r'''(w,plan)=>{
 const meta64=w.liveWorld?.map_collision?.metadata_b64;
 if(typeof meta64!=='string')return false;
 const bytes=Uint8Array.from(atob(meta64),c=>c.charCodeAt(0));if(bytes.length!==131072)return false;
 const meta=new DataView(bytes.buffer),allowed=p=>p.x>=0&&p.x<256&&p.y>=0&&p.y<256&&meta.getUint16(2*(p.x*256+p.y),true)<100;
 const members=[w.sim.player,...w.sim.pets];
 for(const actor of plan.actors){
  const a=members.find(m=>m.serverSlot===actor.slot),m=w.live.motion.get(actor.slot),to={x:actor.target[0],y:actor.target[1]};
  if(!a||!m||a.generation!==actor.generation||m.generation!==actor.generation)return false;
  const local=w.nav.findNative(a.cell,to,actor.slot?1:0),reported=w.nav.findNative({x:m.cell[0],y:m.cell[1]},to,actor.slot?1:0);
  if(local.status!=='ok'||reported.status!=='ok'||local.path.length>17||reported.path.length>49||!local.path.every(allowed)||!reported.path.every(allowed))return false;
 }return true;
}'''

PLAN=(r'''goal=>{
 const maxSteps=goal.maxSteps===undefined?8:goal.maxSteps;
 if(!Number.isInteger(maxSteps)||maxSteps<1||maxSteps>8)throw Error('Bounded maxSteps1..8 required');
 const w=worldPreview,l=w.live,p=w.sim.player;
 if(!l.ready||l.pending.size||[p,...w.sim.pets].some(a=>a.action||a.route.length||a.segment))throw Error('Wait for normal motion');
 if(p.cell.x===goal.x&&p.cell.y===goal.y)return null;
 const options={route:'astar',maxSteps,maxNativeSteps:9},plan=w.planMove(goal,options);
 if(plan.status!=='ok')throw Error('No bounded reachable party route');
 if(goal.avoidExits&& !(__INTERIOR__)(w,plan))throw Error('Interior move would cross an exit or lose actor context');
 return {cell:plan.target,request_goal:goal,options,body:{epoch:l.epoch,actors:plan.actors},start:[p.cell.x,p.cell.y],steps:plan.path.length-1,shortened:plan.shortened};
}''').replace('__INTERIOR__',INTERIOR_PARTY)

def walk(x,goal,*,transition=None,limit=32,allow_collision_replan=False,collision_replan_limit=4,stop_when=None,candidate_guard=None):
    require(type(collision_replan_limit) is int and 0<=collision_replan_limit<=32,'Bounded collision replan limit required')
    require(candidate_guard is None or callable(candidate_guard),'Read-only candidate guard required')
    p=x.page;start=x.state();epoch=start['epoch'];previous=None;replans=0
    for number in range(limit):
        s=x.state()
        if (stop_when is not None and s['epoch']==epoch and (s.get('world')or{}).get('map')==start['world']['map'] and stop_when(s)):return s
        if transition and s['epoch']!=epoch:
            s=x.wait(lambda s:complete(s) and s['world']['map']==transition,timeout=40)
            x.snapshot('entered_'+transition,s);return s
        require(complete(s) and s['world']['player']['hp']>0,'Movement session unavailable')
        if transition and s['world']['map']==transition:return s
        require(s['epoch']==epoch and s['world']['map']==start['world']['map'],'Unexpected movement entry')
        p.wait_for_function('()=>{const w=worldPreview;return w.live.ready&&!w.live.pending.size&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length)}',timeout=20000)
        if candidate_guard is None:
            plan=p.evaluate(PLAN,{'x':goal[0],'y':goal[1],'avoidExits':transition is None})
        else:
            # Only unsent plans are shortened. The selected normal command below
            # retains its exact options/body and the original write/dispatch gates.
            attempts=[]
            x.report.setdefault('move_candidate_plans',[]).append(dict(epoch=epoch,segment=number+1,attempts=attempts))
            for max_steps in range(8,0,-1):
                entry=dict(max_steps=max_steps,status='evaluating');attempts.append(entry)
                try:
                    plan=p.evaluate(PLAN,{'x':goal[0],'y':goal[1],'avoidExits':transition is None,'maxSteps':max_steps})
                except Exception:
                    entry['status']='plan_error';x.save();raise
                entry['plan']=deepcopy(plan)
                if plan is None:
                    entry['status']='at_goal';x.save();break
                try:
                    accepted=candidate_guard(deepcopy(plan))
                    require(type(accepted) is bool,'Candidate guard must return bool')
                except Exception:
                    entry['status']='guard_error';x.save();raise
                entry['status']='accepted'if accepted else'guard_rejected';x.save()
                if accepted:break
            else:
                raise AssertionError('No safe unsent move candidate; no write')
        if plan is None:
            if transition:
                # Browser motion completion is not the server's zone-handoff
                # receipt. Wait once, without another movement command.
                s=x.wait(lambda s:complete(s) and s['epoch']>epoch and s['world']['map']==transition,timeout=40)
                x.snapshot('entered_'+transition,s)
            return s
        require(plan['body']['epoch']==epoch and 1<=plan['steps']<=9 and plan['start']!=previous,'No bounded authoritative progress')
        previous=plan['start']
        x.write('/api/move',plan['body'],lambda:p.evaluate('''p=>{
          const w=worldPreview,l=w.live;
          window.__ownedPartyContext={world:w.liveWorld,sim:w.sim,nav:w.nav,flags:w.nav.flags,
            collision:w.live.collision?.current,epoch:l.epoch,stream:l.generation,owner:l.ownerRevision,
            actors:[w.sim.player,...w.sim.pets].map(a=>({actor:a,slot:a.serverSlot,generation:a.generation,resource:a.serverSlot?l.ownerPets[`0:${a.serverSlot-1}`]?.resource:null,variant:a.serverSlot?l.ownerPets[`0:${a.serverSlot-1}`]?.variant:null}))};
          __ownedPartyContext.plan=w.command(p.request_goal,p.options);
        }''',plan))
        p.wait_for_function('e=>worldPreview.live.epoch!==e||!["pending","moving"].includes(worldPreview.moveProgress())',arg=epoch,timeout=20000)
        s=x.state();x.snapshot('normal_move_'+start['world']['map']+'_'+str(number+1),s)
        if s['epoch']!=epoch:
            require(transition is not None,'Unexpected movement transition')
            s=x.wait(lambda s:complete(s) and s['world']['map']==transition,timeout=40);x.snapshot('entered_'+transition,s);return s
        progress=p.evaluate('worldPreview.moveProgress()')
        if progress=='invalidated' and allow_collision_replan:
            # This driver represents a new player click after the normal UI
            # stopped on a collision update. It never resumes an old plan.
            # Require the same actors/entry, no pending ACK, and completion
            # of every ORIGINAL endpoint before choosing another segment.
            same_context='''()=>{const w=worldPreview,l=w.live,c=window.__ownedPartyContext;
              return c&&l.ready&&l.epoch===c.epoch&&l.generation===c.stream&&
                w.liveWorld===c.world&&w.sim===c.sim&&w.nav===c.nav&&
                (w.nav.flags!==c.flags||l.collision?.current!==c.collision)&&
                c.actors.length===w.sim.pets.length+1&&c.actors.every(m=>
                  [w.sim.player,...w.sim.pets].includes(m.actor)&&m.actor.serverSlot===m.slot&&m.actor.generation===m.generation&&
                  (!m.slot||(l.ownerPets[`0:${m.slot-1}`]?.resource===m.resource&&l.ownerPets[`0:${m.slot-1}`]?.variant===m.variant)))}'''
            x.report.setdefault('collision_replan_contexts',[]).append(p.evaluate('''()=>{const w=worldPreview,l=w.live,c=window.__ownedPartyContext;return {epoch:l.epoch,oldEpoch:c?.epoch,ownerRevision:l.ownerRevision,oldOwnerRevision:c?.owner,streamSame:l.generation===c?.stream,worldSame:w.liveWorld===c?.world,simulationSame:w.sim===c?.sim,navigationSame:w.nav===c?.nav,collisionChanged:w.nav.flags!==c?.flags||l.collision?.current!==c?.collision,members:c?.actors.map(m=>({slot:m.slot,generation:m.generation,actorRetained:[w.sim.player,...w.sim.pets].includes(m.actor),currentGeneration:m.actor.generation,resource:m.resource,currentResource:m.slot?l.ownerPets[`0:${m.slot-1}`]?.resource:null,variant:m.variant,currentVariant:m.slot?l.ownerPets[`0:${m.slot-1}`]?.variant:null})),originalProgress:c?.plan?WorldNavigation.partyMoveProgress(c.plan,[w.sim.player,...w.sim.pets]):null}}'''));x.save()
            require(replans<collision_replan_limit and p.evaluate(same_context),'Non-collision invalidation or replan budget exhausted')
            p.wait_for_function('()=>{const w=worldPreview;return !w.live.pending.size&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length&&!a.segment)}',timeout=20000)
            settled=x.state()
            if settled['epoch']!=epoch:
                require(transition is not None,'Unexpected entry during collision completion')
                settled=x.wait(lambda s:complete(s) and s['epoch']>epoch and s['world']['map']==transition,timeout=40)
                x.report.setdefault('collision_completion_handoffs',[]).append(dict(from_epoch=epoch,to_epoch=settled['epoch'],map=transition))
                x.snapshot('entered_'+transition,settled);return settled
            require(p.evaluate(same_context) and p.evaluate('WorldNavigation.partyMoveProgress(__ownedPartyContext.plan,[worldPreview.sim.player,...worldPreview.sim.pets])')=='reached','Collision update stopped party short; no replan')
            replans+=1;x.report.setdefault('completed_collision_replans',[]).append(dict(epoch=epoch,original_body=plan['body']))
            x.snapshot('completed_segment_after_collision_change');continue
        require(progress=='reached','Party stopped short or movement context changed; no automatic continuation')
    raise AssertionError('Normal movement budget exhausted; no further action')

def fireball_mode(level=5):
    """Explicit bounded driver mode, never an authority to choose a learned level."""
    require(type(level) is int and level in (1,5),'Only explicit fireball level1 or legacy level5')
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from fireball_profiles import profile
        return profile(level)
    finally:sys.path.pop(0)


def fireball_current_profile(s,*,level=5):
    profile=fireball_mode(level);cap=s.get('fireball_capability');w=s['world']
    require(type(cap) is dict and set(cap)==set(profile)
            and all(type(cap[k]) is type(v) and cap[k]==v for k,v in profile.items()),
            'Verified capability missing')
    learned=[r for r in w['skills'] if r.get('skill')==8]
    require(len(learned)==1 and type(learned[0].get('skill')) is int
            and type(learned[0].get('level')) is int and learned[0]['level']==level,
            'Current learned fireball level differs; no inferred upgrade')
    mp=w['player']['stats'][11]
    require(type(mp) is int and profile['mp_cost']<=mp<=65535,'Current learned skill and MP required')
    return profile


def fireball_receipt(op,entry,request_id,target,before_mp,*,level=5):
    """Bind actual public receipt to this frozen operation, including its level."""
    profile=fireball_mode(level)
    from pet_summon_session import strict_equal
    require(op.get('kind')=='fireball' and type(op.get('epoch')) is int and op['epoch']==entry
            and op.get('request_id')==request_id and type(op.get('skill')) is int and op['skill']==8
            and type(op.get('level')) is int and op['level']==level
            and strict_equal(op.get('target'),target)
            and strict_equal(op.get('expected'),dict(mp=before_mp,cost=profile['mp_cost'])),
            'Mismatched cast receipt')


def choose(s,*,stun=False,level=5):
    w=s['world'];owner=next(u for u in s['latest'] if u['slot']==0)
    require(owner.get('position_valid') is True and owner['cell']==owner['target'] and not owner.get('position_requires_resync'),'Fresh stationary owner required')
    profile=(dict(skill=4,level=6,target='monster',mp_cost=90,max_distance=8,cooldown_ms=6500,duration_ms=5500) if stun else fireball_current_profile(s,level=level))
    require(s.get('monster_stun_capability' if stun else 'fireball_capability')==profile,'Verified capability missing')
    require(any(r['skill']==profile['skill'] and r['level']==profile['level'] for r in w['skills']) and w['player']['stats'][11]>=profile['mp_cost'],'Current learned skill and MP required')
    rows=[]
    for e in w['entities'].values():
        if e['kind']!=4 or not 0<=e['id']<=1023 or e['status']==1 or e.get('hp',0)<=0:continue
        if 'target' in e:
            if e['cell']!=e['target']:continue
        elif 'deadline' in e:continue
        if stun and 4 in (e.get('skill_observations') or {}).get('active_skills',[]):continue
        distance=max(abs(a-b) for a,b in zip(owner['cell'],e['cell']))
        if distance<=8:rows.append((distance,e['id'],e))
    require(rows,'No fresh stationary monster in range; no cast')
    return min(rows,key=lambda r:r[:2])[2]

def monster_visible(s):
    return complete(s) and any(e.get('kind')==4 and e.get('status')!=1 and e.get('hp',0)>0 for e in s['world']['entities'].values())

def cast_ready(s,*,level=5):
    if not complete(s):return False
    try:choose(s,level=level);return True
    except AssertionError:return False

def differences(before,after,path=''):
    if type(before)!=type(after):return [dict(path=path,before=before,after=after)]
    if isinstance(before,dict):
        result=[]
        for key in sorted(set(before)|set(after)):
            at=path+'/'+str(key)
            if key not in before or key not in after:result.append(dict(path=at,before=before.get(key),after=after.get(key)))
            else:result.extend(differences(before[key],after[key],at))
        return result
    if before!=after:return [dict(path=path,before=before,after=after)]
    return []

def proofs(rows,entry,target,before_mp,*,level=5):
    profile=fireball_mode(level)
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from skill_cast import skill_alarm,fireball_damage_alarm
        from test_self_effect_family_live import haste_bc
        alarms=[];debits=[];last=before_mp;deaths=[]
        for row in rows:
            if row['epoch']!=entry:continue
            b=bytes.fromhex(row['data'])
            if b[0]==0x99:
                a=skill_alarm(b)
                if a['caster_kind']==3 and a['target_kind']==4 and a['target_id']==int(target['key'][2:]) and a['skill']==8:
                    if a['raw_result']==1:
                        require(not row.get('redactions'),'Successful damage tail unexpectedly redacted');a=fireball_damage_alarm(b,level)
                    alarms.append(a)
            if len(b)==5 and b[:3]==b'\xbd\x03\x0b':
                value=int.from_bytes(b[3:5],'little')
                if last-value==profile['mp_cost']:debits.append(dict(before=last,after=value,packet=b.hex()))
                last=value
            if b[:2]==b'\xbc\x03':
                value=haste_bc(b)['stats'][11]
                if last-value==profile['mp_cost']:debits.append(dict(before=last,after=value,packet=b.hex()))
                last=value
            if len(b)==11 and b[0]==0x6e and int.from_bytes(b[1:3],'little')==(4<<13)|int(target['key'][2:]) and b[3]==1:deaths.append(b.hex())
        return dict(alarms=alarms,adjacent_mp_debits=debits,target_deaths=deaths)
    finally:sys.path.pop(0)

def ensure_monster_visibility(x, state):
    """Two bounded ordinary survey clicks, never an assumed target or attack."""
    epoch=state['epoch'];map_id=state['world']['map']
    require(map_id in ('112','113','114'),'Survey context changed: unsupported map')
    for attempt in range(3):
        if monster_visible(state):return state
        require(complete(state) and state['epoch']==epoch and state['world']['map']==map_id,'Survey context changed')
        require(attempt<2,'No current visible monster after bounded survey; no cast')
        goal=x.page.evaluate('''()=>{
          const w=worldPreview,from=w.sim.player.cell;
          for(const [dx,dy] of [[4,0],[-4,0],[0,4],[0,-4],[4,4],[-4,4],[4,-4],[-4,-4]]){
            const cell={x:from.x+dx,y:from.y+dy},r=w.nav.find(from,cell);
            if(r.status==='ok'&&r.path.length>1&&r.path.length<=9){const plan=w.planMove(cell,{route:'astar',maxSteps:8,maxNativeSteps:9});if(plan.status==='ok'&&(__INTERIOR__)(w,plan))return [cell.x,cell.y]}
          }return null;
        }'''.replace('__INTERIOR__',INTERIOR_PARTY))
        require(goal is not None,'No short navigable survey waypoint; no cast')
        state=walk(x,goal,limit=2)
        x.snapshot('visibility_survey_'+str(attempt+1),state)
        try:state=x.wait(monster_visible,timeout=3)
        except AssertionError:
            state=x.state()
    raise AssertionError('Survey exhausted')

def approach_visible_monster(x, s, *, walker=None, resources=None, max_path_points=17):
    """One bounded current-entity approach; callers retain recovery/asset policy."""
    require(type(max_path_points) is int and max_path_points in (17,33),
            'Explicit approach goal budget17 or33 points required')
    if resources is not None:
        require(type(resources) is tuple and len(resources)>0 and all(type(v) is int and 1<=v<=65535 for v in resources) and len(set(resources))==len(resources),
                'Explicit resources require a nonempty unique tuple of true integers1..65535')
    p=x.page
    entities=[e for e in s['world']['entities'].values() if e.get('kind')==4 and e.get('status')!=1 and e.get('hp',0)>0]
    if resources is not None:
        entities=[e for e in entities if type(e.get('resource')) is int and e['resource'] in resources]
        require(entities,'No current visible monster in explicit resource scope; no approach')
    # The returned goal is a navigation hint only; callers must rebind any attack.
    goal=p.evaluate('''entities=>{
      const w=worldPreview,from=w.sim.player.cell,options=[];
      for(const e of entities){const [tx,ty]=e.cell;
        if(Math.max(Math.abs(tx-from.x),Math.abs(ty-from.y))>24)continue;
        for(let x=tx-4;x<=tx+4;x++)for(let y=ty-4;y<=ty+4;y++){
          const r=w.nav.find(from,{x,y});
          if(r.status==='ok'&&r.path.length>1&&r.path.length<=17){const plan=w.planMove({x,y},{route:'astar',maxSteps:8,maxNativeSteps:9});if(plan.status==='ok'&&(__INTERIOR__)(w,plan))options.push({cell:[x,y],length:r.path.length,key:e.key})}
        }
      }
      options.sort((a,b)=>a.length-b.length||a.key.localeCompare(b.key));return options[0]||null;
    }'''.replace('__INTERIOR__',INTERIOR_PARTY).replace('r.path.length<=17',f'r.path.length<={max_path_points}'),entities)
    require(goal is not None,'No bounded approach to a current visible monster; no cast')
    x.report['approach_hint']=goal;x.save()
    return (walk if walker is None else walker)(x,goal['cell'],limit=4)

def prepare_monster_target(x,selector=choose,*,recoverable_selection=None,allowed_start_maps=('111','112'),visibility_strategy=ensure_monster_visibility):
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.fireballUI && !!window.gameplay')
    s=x.snapshot('fresh_gateway');require(s['phase']=='offline' and not s['connected'] and s['world'] is None,'Gateway occupied')
    x.click('#character-login','/api/login',{'select_character':True});s=x.wait(lambda s:s['phase']=='selecting');x.snapshot('actual_roster',s)
    rows=[r for r in s['character_selection']['characters'] if r['slot']==0 and r['name']=='arlen1707'];require(len(rows)==1 and rows[0]['type']==0,'Owned roster differs')
    p.locator('#character-selection input[value="0"]').check()
    x.write('/api/characters/select',dict(epoch=s['epoch'],selection_id=s['character_selection']['selection_id'],slot=0,name='arlen1707'),lambda:p.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click())
    s=x.wait(complete);x.snapshot('fresh_entry',s);require(s['world']['map'] in allowed_start_maps,'Unexpected starting map')
    if s['world']['map']=='111':
        # A previous normal logout can persist the arrival hint itself.
        # Logging in there is not a movement trigger; use another confirmed
        # walkable attr152 cell rather than waiting without taking a step.
        goal=[211,120] if s['world']['player']['cell']==[209,120] else [209,120]
        s=walk(x,goal,transition='112')
    # Initial monster entries can follow the owner's ready barrier. Select an
    # actual visible target for bounded ordinary approach, not a historical
    # hunting coordinate. Re-enter once for a fresh stationary owner report.
    try:s=x.wait(monster_visible,timeout=3)
    except AssertionError:s=visibility_strategy(x,x.state())
    try:selector(s)
    except AssertionError as error:
        if recoverable_selection is not None and not recoverable_selection(error):raise
        s=approach_visible_monster(x,s)
        epoch=s['epoch'];x.write('/api/resync',dict(epoch=epoch),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
        s=x.wait(lambda s:complete(s) and s['epoch']>epoch,timeout=60);x.snapshot('stationary_hunting_entry',s)
        def ready(s):
            if not complete(s):return False
            try:selector(s);return True
            except AssertionError as error:
                if recoverable_selection is not None and not recoverable_selection(error):raise
                return False
        s=x.wait(ready,timeout=10)
    return s

def run(x,raw,*,level=5):
    fireball_mode(level)
    s=prepare_monster_target(x,selector=lambda state:choose(state,level=level))
    return run_prepared(x,raw,s,level=level)


def run_prepared(x,raw,s,*,level=5):
    """Use the existing cast/recovery flow after root-owned authentication/navigation.

    Caller supplies an actual complete current state and owns role/full-asset
    boundaries. This helper does not learn, allocate, authorize or select a role.
    """
    require(complete(s),'Actual complete prepared fireball entry required')
    profile=fireball_current_profile(s,level=level);p=x.page
    target=choose(s,level=level);p.locator('#monster-list').select_option(target['key']);x.panel('skills')
    counts=writes(s);n=len(x.report['requests']);p.locator('#fireball-select').click();x.shot('preview');p.locator('#fireball-cancel').click()
    require(len(x.report['requests'])==n and writes(x.state())==counts,'Cancel sent a command');x.report['cancel_zero_POST']=True
    s=x.snapshot('before_cast');entry=s['epoch'];before=deepcopy(s);target=choose(s,level=level);p.locator('#monster-list').select_option(target['key']);p.locator('#fireball-select').click()
    identity={k:target[k] for k in ('key','resource','entry_generation')};mp=s['world']['player']['stats'][11]
    require(p.evaluate('v=>fireballUI.previewValid() && fireballUI.preview.mp===v.mp && fireballUI.preview.level===v.level && fireballUI.preview.cost===v.cost && JSON.stringify(fireballUI.preview.target)===JSON.stringify(v.target)',dict(mp=mp,level=level,cost=profile['mp_cost'],target=identity)),'Preview changed; no cast retry')
    offset=raw.stat().st_size
    x.click('#fireball-confirm','/api/skill/fireball',dict(epoch=entry,expected=dict(skill=8,level=level,mp=mp),target=identity),fresh=True)
    request=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:((s.get('world')or{}).get('skill_operation')or{}).get('request_id')==request and (s.get('world')or{})['skill_operation']['status']!='pending')
    x.snapshot('cast_result',s);op=deepcopy(s['world']['skill_operation']);x.report['cast_receipt']=op
    with raw.open('rb') as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    evidence=proofs(rows,entry,identity,mp,level=level);x.report['raw_proofs']=evidence
    fireball_receipt(op,entry,request,identity,mp,level=level)
    if op['status']=='confirmed':
        require(op['raw_result']==1 and op['mp_observed'] and op['success_observed'] and evidence['adjacent_mp_debits'] and any(a.get('damage')==op['damage'] and a['raw_result']==1 for a in evidence['alarms']),'Actual server MP/damage proof missing')
        require(s['epoch']==entry and writes(s)==(counts|{'zone:send:152':counts.get('zone:send:152',0)+1}),'Unexpected command counts')
    x.shot('server-result');x.save()
    if s['epoch']==entry and s['ready']:
        x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a business command')
    require(len([r for r in x.report['requests'] if r['path']=='/api/skill/fireball'])==1,'More than one cast')
    x.report['asset_differences']=differences(stable_assets(before['world']),stable_assets(s['world']))
    x.report['full44_equal']=before['world']['initial_sections'].get('0x44')==s['world']['initial_sections'].get('0x44')
    x.report['recovery_no_replay']=True;x.shot('recovered')
    # Preserve the entry snapshot and its differences: initial BC can be
    # followed by authoritative BD after ready. Capture the later observed
    # world too, without declaring any fixed delay an asset-settlement rule.
    final=x.snapshot('pre_logout')
    require(complete(final) and final['epoch']==s['epoch'],'Recovery entry changed before logout')
    x.report['final_asset_differences']=differences(stable_assets(before['world']),stable_assets(final['world']))
    x.close()
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors or source drift')
    x.report.update(status='observed_'+op['status']+'_requires_asset_review',source_hashes_stable=True);x.save()

# T998 deliberately extends only this opt-in driver. All skill5 helpers are
# independently named: imported fireball/stun/area-driver APIs remain intact.
SNATCHER_PROFILE = dict(skill=5, level=7, target='monster', mp_cost=80,
                        max_distance=8, duration_ms=0, cooldown_ms=4000)
SNATCHER_EXTRA = EXTRA + (
    'tests/browser/owner_weaken_assets.py', 'tests/browser/test_pet_target_live.py',
    'tests/browser/test_self_effect_family_live.py', 'tests/unit/test_snatcher_live_mode.py',
    'gateway/standalone.py', 'web/owner-snatcher-ui.js',
    'gateway/owner_snatcher_profiles.py', 'gateway/owner_snatcher_intent.py',
    'gateway/owner_snatcher_session.py', 'gateway/owner_snatcher_codec.py',
    'gateway/owner_snatcher_verified.py', 'web/monster-stun-ui.js',
    'docs/evidence/t995-snatcher-configuration/profiles.json',
    'docs/evidence/t991-owner-snatcher-contract/source.json',
    'docs/tasks/T998-snatcher-live-mode.md')


class SnatcherStop(AssertionError):
    """Reviewed finite stop, never a successful cast or permission to retry."""


def snatcher_scope(s, *, castable=False):
    require(complete(s) and s.get('connected') is True
            and s['world'].get('synthesis_techniques_complete') is True,
            'Fresh complete connected snatcher entry required')
    w = s['world']; p = w['player']
    require(w['map'] == s['map'] == '003' and p['name'] == 'arlen1707'
            and p['type'] == 0 and p['level'] == 200 and p['hp'] > 0,
            'Snatcher requires living owned arlen1707 on current003')
    require(s['pending'] is None and not w['combat']['target'] and not w['pickup_pending'],
            'Snatcher requires idle operation context')
    require(s.get('owner_snatcher_capability') == SNATCHER_PROFILE
            and all(type(s['owner_snatcher_capability'][k]) is type(v)
                    for k,v in SNATCHER_PROFILE.items()), 'Current verified skill5 profile7 required')
    for skill, level, points in ((5,7,75),(9,1,5),(10,1,5),(29,2,65)):
        require([r for r in w['skills'] if r['skill'] == skill] ==
                [dict(skill=skill,level=level,allocated_sp=points)], 'Fresh fixed learned skill/points differ')
    require(p['gold'] == 4169084835 and w['skill_points'] == 80
            and w['inventory']['pocket'].get('1') == dict(slot=1,item=8593,count=94,
                option=0,option_level=0,duration=0,synergy=0,synergy_level=0),
            'Fresh GP/SP/ordinary8593 expected balances differ')
    if castable: require(p['stats'][11] >= 80, 'Fresh80MP required; no automatic replenishment')


def snatcher_choose(s):
    snatcher_scope(s, castable=True)
    owners = [m for m in s['latest'] if m.get('slot') == 0]
    require(len(owners) == 1, 'Unique fresh owner motion required')
    owner = owners[0]
    if not (owner.get('position_valid') is True and owner['cell'] == owner['target']
            and not owner.get('position_requires_resync')):
        raise SnatcherStop('Fresh stationary owner required')
    candidates = []
    for e in s['world']['entities'].values():
        if (e.get('kind') != 4 or type(e.get('id')) is not int or not 0 <= e['id'] <= 1023
                or e.get('key') != '4:'+str(e['id']) or e.get('status') == 1 or e.get('hp',0) <= 1
                or type(e.get('resource')) is not int or e['resource'] <= 0
                or type(e.get('entry_generation')) is not int or e['entry_generation'] <= 0): continue
        if (type(e.get('motion_revision')) is not int or not 0<=e['motion_revision']<=2**53-1
                or type(e.get('cell')) is not list or len(e['cell'])!=2
                or any(type(v) is not int or not 0<=v<=255 for v in e['cell'])
                or 'target' in e and (type(e['target']) is not list or len(e['target'])!=2 or any(type(v) is not int or not 0<=v<=255 for v in e['target']))
                or 'target' not in e and 'deadline' in e): continue
        distance = max(abs(a-b) for a,b in zip(owner['cell'],e['cell']))
        # Finite sample selection only: both reported endpoints near reduces
        # stale-finished-segment misses, never guarantees current server range.
        end_distance=max(abs(a-b) for a,b in zip(owner['cell'],e.get('target',e['cell'])))
        if max(distance,end_distance) <= 8: candidates.append((max(distance,end_distance),e['id'],e))
    if not candidates: raise SnatcherStop('No fresh current monster in range; no cast')
    return min(candidates,key=lambda row:row[:2])[2]


def snatcher_rows(raw, offset):
    """Read only non-authentication combat/motion capture rows after our offset.

    No safe_rows call: that older helper intentionally redacts every99 tail.
    Capture redactions remain authoritative; success never unredacts a tail.
    """
    require(raw.exists() and raw.stat().st_size >= offset, 'Capture missing/truncated')
    with raw.open('rb') as f:
        f.seek(offset); rows = [json.loads(line) for line in f if line.strip()]
    return [r for r in rows if r.get('role','zone') == 'zone' and r.get('data')
            and bytes.fromhex(r['data'])[0] in (0x98,0x99,0xbd,0xbc,0x6e,0x75,0x76)]


def snatcher_proofs(rows, entry, target, before_mp):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from skill_cast import skill_alarm
        from owner_snatcher_codec import owner_snatcher_damage_alarm, owner_snatcher_request
        alarms = []; debits = []; updates = []; hp = []; target_states = []; sends = []
        last = before_mp; target_id = int(target['key'][2:])
        for row in rows:
            if row['epoch'] != entry or row.get('role','zone') != 'zone': continue
            b = bytes.fromhex(row['data'])
            if not b: continue
            if row.get('direction','receive') == 'send':
                if b[0] == 0x98:
                    require(b == owner_snatcher_request(target_id), 'Different raw98 cast')
                    sends.append(b.hex())
                continue
            if row.get('direction','receive') != 'receive': continue
            if b[0] == 0x99:
                a = skill_alarm(b)
                if (a['caster_kind'],a['target_kind'],a['target_id'],a['skill']) == (3,4,target_id,5):
                    if a['raw_result'] == 1:
                        require(not row.get('redactions'), 'Current successful99 tail is redacted')
                        a = owner_snatcher_damage_alarm(b,SNATCHER_PROFILE)
                    alarms.append(a)
            value = (int.from_bytes(b[3:5],'little') if len(b)==5 and b[:3]==b'\xbd\x03\x0b' else
                     int.from_bytes(b[24:26],'little') if len(b) in (31,33) and b[:2]==b'\xbc\x03' else None)
            if value is not None:
                change = dict(before=last,after=value,packet=b.hex()); updates.append(change)
                if last-value == 80: debits.append(change)
                last = value
            if len(b)==5 and b[:3]==b'\xbd\x03\x0a':
                hp.append(dict(value=int.from_bytes(b[3:5],'little'),packet=b.hex()))
            if len(b)==11 and b[0]==0x6e and int.from_bytes(b[1:3],'little')==(4<<13)|target_id:
                target_states.append(dict(status=b[3],packet=b.hex()))
        return dict(alarms99=alarms,adjacent_mp_debits=debits,owner_mp_updates=updates,
                    owner_hp_updates=hp,target_states=target_states,raw98=sends)
    finally: sys.path.pop(0)


def snatcher_receipt(s, before, body, request_id, rows):
    op = (s.get('world') or {}).get('skill_operation') or {}
    require(op.get('kind') == 'owner_snatcher' and op.get('epoch') == body['epoch']
            and op.get('request_id') == request_id and op.get('skill') == 5 and op.get('level') == 7
            and op.get('target') == body['target'] and op.get('expected') == dict(
                mp=body['expected']['mp'],cost=80,hp=before['world']['player']['hp'],
                max_hp=before['world']['player']['max_hp']), 'Mismatched snatcher receipt')
    proof = snatcher_proofs(rows,body['epoch'],body['target'],body['expected']['mp'])
    require(len(proof['raw98']) <= 1, 'More than one raw98')
    if op.get('status') == 'confirmed':
        require(s['epoch'] == body['epoch'] and not op.get('prior_session')
                and all(op.get(k) is True for k in ('mp_observed','success_observed','hp_observed'))
                and op.get('raw_result') == 1 and len(proof['alarms99']) == 1
                and proof['alarms99'][0]['raw_result'] == 1 and type(op.get('damage')) is int
                and proof['alarms99'][0].get('damage') == op['damage']
                and len(proof['adjacent_mp_debits']) == 1
                and all(v['after']>=v['before'] or v==proof['adjacent_mp_debits'][0] for v in proof['owner_mp_updates'])
                and proof['owner_hp_updates']
                and proof['owner_hp_updates'][0]['value'] == op.get('hp_after'),
                'Exact current80MP/unique99/independentBD03HP proof missing')
    proof['receipt'] = deepcopy(op)
    proof['hp_observation'] = dict(before=before['world']['player']['hp'],
        maximum=before['world']['player']['max_hp'],absolute_updates=deepcopy(proof['owner_hp_updates']),
        cap_same_value=bool(proof['owner_hp_updates']) and before['world']['player']['hp']==
            before['world']['player']['max_hp']==proof['owner_hp_updates'][0]['value'],
        causal_heal_amount_verified=False)
    proof['target_after'] = deepcopy((s.get('world') or {}).get('entities',{}).get(body['target']['key']))
    proof['target_after_same_identity'] = bool(proof['target_after']) and all(
        proof['target_after'].get(k)==v for k,v in body['target'].items())
    proof['random_failure_observed'] = len(proof['alarms99'])==1 and proof['alarms99'][0]['raw_result']==0
    proof['zero_mp_debit_observed'] = not any(v['after']<v['before'] for v in proof['owner_mp_updates'])
    proof['cooldown_retry_attempted'] = False
    proof['nominal_cooldown_ms'] = 4000
    proof['exact_cooldown_duration_verified'] = False
    proof['owner_mp_after'] = (s.get('world') or {}).get('player',{}).get('stats',[None]*14)[11]
    return proof


def snatcher_review_assets(record, proof=None):
    require(record['safe'] and not record['protected_differences'], 'Protected assets changed; stop')
    reviewed = []
    for reason in record['requires_root_review']:
        if reason == 'cross_entry_pet_equipment_seconds':
            require(record['pet_equipment_timers'], 'Strict raw pet equipment timer proof missing')
        elif reason == 'owner:owner_cast_mp_requires_root_review':
            changes = [v for v in record['vitals'] if v['actor']=='owner' and v['index']==11]
            debits = (proof or {}).get('adjacent_mp_debits',[])
            require(proof and proof['receipt']['status']=='confirmed' and len(changes)==len(debits)==1
                    and proof['owner_mp_updates']
                    and changes[0]['before']==proof['owner_mp_updates'][0]['before']
                    and changes[0]['after']==proof['owner_mp_updates'][-1]['after']
                    and all(v['after']>=v['before'] or v==debits[0] for v in proof['owner_mp_updates']),
                    'Same-cast80MP asset proof missing')
        else: raise SnatcherStop('Unapproved asset observation: '+reason)
        reviewed.append(reason)
    return reviewed


class SnatcherFlow:
    def __init__(self, x, initial):
        import time
        self.x=x; self.initial=deepcopy(initial); self.previous=deepcopy(initial)
        self.started=time.monotonic(); self.moves=0; self.recovered=False; self.proof=None
        self.anchor(initial)

    def limits(self, *, moving=False):
        import time
        require(time.monotonic()-self.started <= 1800 and self.moves <= 140,
                'Snatcher hard1800s/140-segment budget exhausted')
        require(self.moves < 4 if moving else self.moves <= 4, 'Snatcher four-segment approach exhausted')

    def anchor(self,s):
        self.epoch=s['epoch']; self.counts=writes(s); self.request_at=len(self.x.report['requests'])

    def check(self,s,label,*,cross_entry=False):
        self.limits()
        require(s['epoch'] > self.epoch if cross_entry else s['epoch'] == self.epoch, 'Unexpected snatcher entry')
        require(not self.x.report['errors'], 'Browser/guard errors')
        sys.path.insert(0,str(ROOT/'gateway'))
        try: from owner_weaken_assets import check
        finally: sys.path.pop(0)
        # prepared9 is ONLY the existing full-asset comparator baseline.
        # cast=True only tags owner MP decline for independent skill5 review.
        record=check(self.initial,self.previous,s,prepared=True,skill=9,cast=self.proof is not None,
                     observation_limit_seconds=3600)
        row=dict(step=label,report=record,asset_comparator='prepared9_only_no_skill9_action',
                 actual_cast_skill=5 if self.proof else None,auto_review=[])
        self.x.report.setdefault('asset_checks',[]).append(row); self.x.save()
        try:
            row['auto_review']=snatcher_review_assets(record,self.proof)
            snatcher_scope(s)
        except AssertionError as error: raise SnatcherStop(str(error)) from None
        self.x.save(); self.previous=deepcopy(s)
        return s

    def budget(self,s):
        self.limits(); require(s['epoch']==self.epoch, 'Unexpected entry send budget')
        expected=dict(self.counts)
        for r in self.x.report['requests'][self.request_at:]:
            require(r['path'] in ('/api/move','/api/skill/owner-snatcher'), 'Unexpected snatcher business path')
            key='zone:send:'+str(0x72 if r['path']=='/api/move' else 0x98)
            expected[key]=expected.get(key,0)+1
        require(writes(s)==expected,'Unexpected snatcher wire command counts')
        require(sum(r['path']=='/api/skill/owner-snatcher' for r in self.x.report['requests'])<=1,
                'More than one snatcher attempt')


def snatcher_walk(x,flow,goal,*,limit=4):
    require(limit==4,'Only one four-segment interior approach allowed')
    class SnatcherChecked:
        def __getattr__(self,key): return getattr(x,key)
        def write(self,path,body,action,**kwargs):
            flow.limits(moving=True)
            s=flow.check(x.snapshot('before_snatcher_move'),'before_snatcher_move');flow.budget(s)
            require(path=='/api/move' and body['epoch']==flow.epoch,'Only same-map normal party movement')
            flow.moves+=1
            return x.write(path,body,action,**kwargs)
        def snapshot(self,label,state=None):
            s=x.snapshot(label,state);flow.check(s,label+'_assets');flow.budget(s);return s
    s=walk(SnatcherChecked(),goal,limit=4)
    flow.check(s,'snatcher_approach_complete');flow.budget(s)
    return s


def snatcher_wait_visible(x,flow,s):
    """Role completion precedes entity streaming; at most20s of read-only waits."""
    for poll in range(41):
        if monster_visible(s): return s
        if poll==40: raise SnatcherStop('No current visible monster after20s read-only entry wait; no approach or cast')
        x.page.wait_for_timeout(500)
        s=x.state();flow.check(s,'snatcher_visibility_'+str(poll+1));flow.budget(s)
    raise AssertionError('Unreachable visibility budget')


def snatcher_wait_stationary_target(x,flow,s):
    """Wait for current nearby walking monsters; no chase, fake arrival or write."""
    for poll in range(41):
        try: snatcher_choose(s); return s
        except SnatcherStop: pass
        owner=next(m for m in s['latest'] if m['slot']==0)
        near=any(e.get('kind')==4 and e.get('hp',0)>1 and e.get('status')!=1
                 and max(abs(a-b) for a,b in zip(owner['cell'],e['cell']))<=8
                 for e in s['world']['entities'].values())
        if poll==40 or not near or owner['cell']!=owner['target']: return s
        x.page.wait_for_timeout(500);s=x.state()
        flow.check(s,'snatcher_stationary_wait_'+str(poll+1));flow.budget(s)
    raise AssertionError('Unreachable stationary wait budget')


def snatcher_prepare(x,flow,s):
    # One approach, selected from current visible entities, and at most one
    # normal resync. Never borrow T970 movement eligibility for skill5.
    try: snatcher_choose(s); return s
    except SnatcherStop: pass
    owner=next(m for m in s['latest'] if m['slot']==0)
    if owner.get('position_valid') and owner['cell']==owner['target'] and not owner.get('position_requires_resync'):
        if not monster_visible(s): raise SnatcherStop('No current visible monster; no approach or cast')
        try:
            s=approach_visible_monster(x,s,walker=lambda session,goal,**options:snatcher_walk(session,flow,goal,**options))
        except AssertionError as error:
            if str(error)=='No bounded approach to a current visible monster; no cast': raise SnatcherStop(str(error)) from None
            raise
        try: snatcher_choose(s); return s
        except SnatcherStop: pass
    owner=next(m for m in s['latest'] if m['slot']==0)
    if owner.get('position_valid') and owner['cell']==owner['target'] and not owner.get('position_requires_resync'):
        raise SnatcherStop('No fresh current monster after bounded approach; no cast')
    s=flow.check(x.snapshot('before_snatcher_resync'),'before_snatcher_resync');flow.budget(s)
    require(not flow.recovered,'Single pre-cast resync already consumed');flow.recovered=True
    epoch=s['epoch'];n=len(x.report['requests'])
    x.write('/api/resync',dict(epoch=epoch),lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
    s=x.wait(lambda s:complete(s) and s['epoch']>epoch,timeout=60);x.snapshot('snatcher_stationary_entry',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1} and len(x.report['requests'])==n+1,
            'Recovery replayed business')
    flow.check(s,'snatcher_recovery_assets',cross_entry=True);flow.anchor(s)
    snatcher_choose(s)  # fresh target; the old identity/coordinates are not reused
    return s


def run_snatcher(x,raw):
    p=x.page
    p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.gameplay && window.ownerSnatcherUI && window.quickbarIntegration')
    require(raw.exists(),'Non-authentication capture required')
    x.select_owned_character(0,'arlen1707')
    s=x.wait(lambda s:complete(s) and s['world'].get('synthesis_techniques_complete') is True)
    x.snapshot('fresh_snatcher_entry',s);snatcher_scope(s,castable=True)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Unexpected fresh-entry business')
    flow=SnatcherFlow(x,s)
    try:
        flow.check(s,'fresh_snatcher_assets');s=snatcher_wait_visible(x,flow,s);s=snatcher_wait_stationary_target(x,flow,s);s=snatcher_prepare(x,flow,s)
        target=snatcher_choose(s);p.locator('#monster-list').select_option(target['key'])
        require(p.locator('#skills-panel').is_hidden(),'Fresh skills panel must be closed')
        p.locator('#skills-toggle').focus();p.keyboard.press('i')
        require(p.locator('#skills-panel').is_visible(),'Normal I skills panel did not open')
        n=len(x.report['requests']);counts=writes(s)
        p.locator('#quickbar-source').select_option('skill:5:0');p.locator('#quickbar-target').select_option('0')
        p.locator('#quickbar-bind').click();p.locator('#quickbar-bind').blur();p.keyboard.press('F1')
        require(p.evaluate('ownerSnatcherUI.preview?.level===7 && ownerSnatcherUI.preview?.cost===80'),'Normal F1 skill5 preview missing')
        x.shot('snatcher_preview');p.locator('#owner-snatcher-cancel').click()
        s=flow.check(x.snapshot('snatcher_cancelled'),'snatcher_cancelled');flow.budget(s)
        require(len(x.report['requests'])==n and writes(s)==counts,'Snatcher preview/cancel sent POST')
        x.report['cancel_zero_POST']=True;x.save()
        target=snatcher_choose(s);p.locator('#monster-list').select_option(target['key'])
        p.locator('#owner-snatcher-select').click()
        s=flow.check(x.snapshot('before_snatcher_cast'),'before_snatcher_cast');flow.budget(s)
        target=snatcher_choose(s);before=deepcopy(s);entry=s['epoch']
        body=dict(epoch=entry,expected=dict(skill=5,level=7,mp=s['world']['player']['stats'][11],target_motion_revision=target['motion_revision']),
                  target={k:target[k] for k in ('key','resource','entry_generation')})
        require(p.evaluate('b=>ownerSnatcherUI.previewValid() && ownerSnatcherUI.preview.mp===b.expected.mp && ownerSnatcherUI.preview.targetMotionRevision===b.expected.target_motion_revision && JSON.stringify(ownerSnatcherUI.preview.target)===JSON.stringify(b.target)',body),'Fresh preview differs; no retry')
        offset=raw.stat().st_size
        x.report['cast_capture_offset']=offset;x.save()
        x.click('#owner-snatcher-confirm','/api/skill/owner-snatcher',body,fresh=True)
        request=x.report['requests'][-1]['body']['request_id']
        s=x.wait(lambda s:((s.get('world')or{}).get('skill_operation')or{}).get('request_id')==request
                 and ((s.get('world')or{})['skill_operation']['status']!='pending'))
        x.snapshot('snatcher_cast_result',s)
        x.report['cast_receipt']=deepcopy(s['world']['skill_operation']);x.save()
        rows=snatcher_rows(raw,offset)
        x.report['raw_proofs']=snatcher_proofs(rows,entry,body['target'],body['expected']['mp']);x.save()
        proof=snatcher_receipt(s,before,body,request,rows);x.report['raw_proofs']=proof;x.save()
        flow.proof=proof
        if s['epoch']==entry: flow.budget(s)
        else:
            require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Unknown-result recovery replayed business')
        flow.check(s,'snatcher_result_assets',cross_entry=s['epoch']!=entry)
        if proof['receipt']['status']!='confirmed':
            raise SnatcherStop('Observed '+proof['receipt']['status']+' raw result; no cast retry')
        x.shot('snatcher_server_result');n=len(x.report['requests'])
        p.reload(wait_until='domcontentloaded')
        p.wait_for_function('() => worldPreview.live.ready && window.ownerSnatcherUI?.bound()')
        s=x.snapshot('snatcher_hard_refreshed')
        require(len(x.report['requests'])==n,'Hard refresh sent POST')
        snatcher_receipt(s,before,body,request,snatcher_rows(raw,offset))
        flow.check(s,'snatcher_refresh_assets');flow.budget(s)
        require(p.evaluate('!ownerSnatcherUI.preview && !ownerSnatcherUI.flight && !ownerSnatcherUI.busy'),'Refresh restored an active intent')
        x.report['hard_refresh_zero_POST']=True;x.shot('snatcher_refreshed')
        s=flow.check(x.snapshot('snatcher_before_close'),'snatcher_before_close');flow.budget(s)
        x.report.update(status='observed_snatcher_confirmed',protected_assets_verified=True,
                        independent_relogin_verified=False,persistence_verified=False)
    except SnatcherStop as error:
        x.report.update(status='observed_snatcher_stopped_requires_review',stop_reason=str(error),
                        protected_assets_verified=False,persistence_verified=False)
    x.close()
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors or source drift')
    x.report['source_hashes_stable']=True;x.save()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--output');p.add_argument('--gateway-pid',type=int);p.add_argument('--snatcher-cast',action='store_true',help='Explicit fixed skill5/lv7 once; no learning, return or retry');a=p.parse_args()
    require(a.execute and a.output and a.gateway_pid and a.gateway_pid>0,'Explicit root-owned execution required')
    out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and (out.name.startswith('t995-snatcher-actual') and out.name[len('t995-snatcher-actual'):].isdigit() if a.snatcher_cast else out.name.startswith('t728-fireball-actual')),'Fresh dedicated output required');out.mkdir(exist_ok=False)
    r=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['One cast attempt; no automated retry or pickup.','Asset differences retained for root review, not silently ignored.','Not all levels, random outcomes, unresolved cut, SQL or Windows evidence.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=SNATCHER_EXTRA if a.snatcher_cast else EXTRA)
        try:(run_snatcher if a.snatcher_cast else run)(x,raw)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200] if type(e) is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                if a.snatcher_cast:
                    data=(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in snatcher_rows(raw,offset))).encode()
                else:
                    with raw.open('rb') as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if r['status'].startswith('observed_') else 1
if __name__=='__main__':raise SystemExit(main())
