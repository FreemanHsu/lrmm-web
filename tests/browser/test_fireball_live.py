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

EXTRA=(__file__,'tests/browser/test_pet_heal_live.py','docs/evidence/t726-fireball-config-01.json')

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
 const w=worldPreview,l=w.live,p=w.sim.player;
 if(!l.ready||l.pending.size||[p,...w.sim.pets].some(a=>a.action||a.route.length||a.segment))throw Error('Wait for normal motion');
 if(p.cell.x===goal.x&&p.cell.y===goal.y)return null;
 const options={route:'astar',maxSteps:8,maxNativeSteps:9},plan=w.planMove(goal,options);
 if(plan.status!=='ok')throw Error('No bounded reachable party route');
 if(goal.avoidExits&& !(__INTERIOR__)(w,plan))throw Error('Interior move would cross an exit or lose actor context');
 return {cell:plan.target,request_goal:goal,options,body:{epoch:l.epoch,actors:plan.actors},start:[p.cell.x,p.cell.y],steps:plan.path.length-1,shortened:plan.shortened};
}''').replace('__INTERIOR__',INTERIOR_PARTY)

def walk(x,goal,*,transition=None,limit=32,allow_collision_replan=False,collision_replan_limit=4,stop_when=None):
    require(type(collision_replan_limit) is int and 0<=collision_replan_limit<=32,'Bounded collision replan limit required')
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
        plan=p.evaluate(PLAN,{'x':goal[0],'y':goal[1],'avoidExits':transition is None})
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

def choose(s,*,stun=False):
    w=s['world'];owner=next(u for u in s['latest'] if u['slot']==0)
    require(owner.get('position_valid') is True and owner['cell']==owner['target'] and not owner.get('position_requires_resync'),'Fresh stationary owner required')
    profile=(dict(skill=4,level=6,target='monster',mp_cost=90,max_distance=8,cooldown_ms=6500,duration_ms=5500) if stun else dict(skill=8,level=5,target='monster',mp_cost=65,max_distance=8,cooldown_ms=3500))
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

def cast_ready(s):
    if not complete(s):return False
    try:choose(s);return True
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

def proofs(rows,entry,target,before_mp):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from skill_cast import skill_alarm,fireball_damage_alarm
        alarms=[];debits=[];last=before_mp;deaths=[]
        for row in rows:
            if row['epoch']!=entry:continue
            b=bytes.fromhex(row['data'])
            if b[0]==0x99:
                a=skill_alarm(b)
                if a['caster_kind']==3 and a['target_kind']==4 and a['target_id']==int(target['key'][2:]) and a['skill']==8:
                    if a['raw_result']==1:
                        require(not row.get('redactions'),'Successful damage tail unexpectedly redacted');a=fireball_damage_alarm(b,5)
                    alarms.append(a)
            if len(b)==5 and b[:3]==b'\xbd\x03\x0b':
                value=int.from_bytes(b[3:5],'little')
                if last-value==65:debits.append(dict(before=last,after=value,packet=b.hex()))
                last=value
            if len(b)==31 and b[:2]==b'\xbc\x03':
                value=int.from_bytes(b[24:26],'little')
                if last-value==65:debits.append(dict(before=last,after=value,packet=b.hex()))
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

def approach_visible_monster(x, s, *, walker=None):
    """One bounded current-entity approach; callers retain recovery/asset policy."""
    p=x.page
    entities=[e for e in s['world']['entities'].values() if e.get('kind')==4 and e.get('status')!=1 and e.get('hp',0)>0]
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
    }'''.replace('__INTERIOR__',INTERIOR_PARTY),entities)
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

def run(x,raw):
    p=x.page;s=prepare_monster_target(x)
    target=choose(s);p.locator('#monster-list').select_option(target['key']);x.panel('skills')
    counts=writes(s);n=len(x.report['requests']);p.locator('#fireball-select').click();x.shot('preview');p.locator('#fireball-cancel').click()
    require(len(x.report['requests'])==n and writes(x.state())==counts,'Cancel sent a command');x.report['cancel_zero_POST']=True
    s=x.snapshot('before_cast');entry=s['epoch'];before=deepcopy(s);target=choose(s);p.locator('#monster-list').select_option(target['key']);p.locator('#fireball-select').click()
    identity={k:target[k] for k in ('key','resource','entry_generation')};mp=s['world']['player']['stats'][11]
    require(p.evaluate('fireballUI.preview?.mp')==mp,'Preview changed; no cast retry')
    offset=raw.stat().st_size
    x.click('#fireball-confirm','/api/skill/fireball',dict(epoch=entry,expected=dict(skill=8,level=5,mp=mp),target=identity),fresh=True)
    request=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:((s.get('world')or{}).get('skill_operation')or{}).get('request_id')==request and (s.get('world')or{})['skill_operation']['status']!='pending')
    x.snapshot('cast_result',s);op=deepcopy(s['world']['skill_operation']);x.report['cast_receipt']=op
    with raw.open('rb') as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    evidence=proofs(rows,entry,identity,mp);x.report['raw_proofs']=evidence
    require(op['kind']=='fireball' and op['epoch']==entry and op['target']==identity,'Mismatched cast receipt')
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

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--output');p.add_argument('--gateway-pid',type=int);a=p.parse_args()
    require(a.execute and a.output and a.gateway_pid and a.gateway_pid>0,'Explicit root-owned execution required')
    out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t728-fireball-actual'),'Fresh dedicated output required');out.mkdir(exist_ok=False)
    r=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['One cast attempt; no automated retry or pickup.','Asset differences retained for root review, not silently ignored.','Not all levels, random outcomes, unresolved cut, SQL or Windows evidence.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=EXTRA)
        try:run(x,raw)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200] if type(e) is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb') as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if r['status'].startswith('observed_') else 1
if __name__=='__main__':raise SystemExit(main())
