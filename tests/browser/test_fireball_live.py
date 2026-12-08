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
PLAN=r'''goal=>{
 const w=worldPreview,l=w.live,p=w.sim.player;
 if(!l.ready||l.pending.size||[p,...w.sim.pets].some(a=>a.action||a.route.length))throw Error('Wait for normal motion');
 const route=w.nav.find(p.cell,goal);if(route.status!=='ok')throw Error('No normal route');if(route.path.length<=1)return null;
 let cell=null;
 for(let i=Math.min(8,route.path.length-1);i>=1;i--){const r=w.sim.find(p.cell,route.path[i]);if(r.status==='ok'&&r.path.length<=10){cell=route.path[i];break}}
 if(!cell)throw Error('No bounded normal route');
 const path=w.sim.find(p.cell,cell),prior=[...p.history].reverse().concat(path.path.slice(0,-1)).reverse();
 const targets=[cell,...w.sim.pets.map(a=>prior[Math.min(a.serverSlot-1,prior.length-1)])].map(c=>[c.x,c.y]);
 if(l.ownerRevision===null||targets.length!==l.slots.length)throw Error('Missing owner roster');
 const actors=[];
 for(const [i,slot] of l.slots.entries()){
  const pet=slot?l.ownerPets['0:'+(slot-1)]:null,m=l.motion.get(slot);
  if(slot&&(!pet||![0,1].includes(pet.variant)))throw Error('Unsupported actor');
  if(slot&&pet.variant===1)continue;
  if(!m||!Number.isSafeInteger(m.generation)||slot&&pet.generation!==m.generation)throw Error('Actor changed');
  actors.push({slot,generation:m.generation,target:targets[i]});
 }
 return {cell,body:{epoch:l.epoch,actors},start:[p.cell.x,p.cell.y],steps:path.path.length-1};
}'''

def walk(x,goal,*,transition=None,limit=32):
    p=x.page;start=x.state();epoch=start['epoch'];previous=None
    for number in range(limit):
        s=x.state()
        if transition and s['epoch']!=epoch:
            s=x.wait(lambda s:complete(s) and s['world']['map']==transition,timeout=40)
            x.snapshot('entered_'+transition,s);return s
        require(complete(s) and s['world']['player']['hp']>0,'Movement session unavailable')
        if transition and s['world']['map']==transition:return s
        require(s['epoch']==epoch and s['world']['map']==start['world']['map'],'Unexpected movement entry')
        p.wait_for_function('()=>{const w=worldPreview;return w.live.ready&&!w.live.pending.size&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length)}',timeout=20000)
        plan=p.evaluate(PLAN,{'x':goal[0],'y':goal[1]})
        if plan is None:
            if transition:
                # Browser motion completion is not the server's zone-handoff
                # receipt. Wait once, without another movement command.
                s=x.wait(lambda s:complete(s) and s['epoch']>epoch and s['world']['map']==transition,timeout=40)
                x.snapshot('entered_'+transition,s)
            return s
        require(plan['body']['epoch']==epoch and 1<=plan['steps']<=9 and plan['start']!=previous,'No bounded authoritative progress')
        previous=plan['start']
        x.write('/api/move',plan['body'],lambda:p.evaluate('cell=>worldPreview.command(cell)',plan['cell']))
        p.wait_for_function('e=>{const w=worldPreview;return w.live.epoch!==e||w.live.ready&&!w.live.pending.size&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length)}',arg=epoch,timeout=20000)
        s=x.state();x.snapshot('normal_move_'+start['world']['map']+'_'+str(number+1),s)
        if s['epoch']!=epoch:
            require(transition is not None,'Unexpected movement transition')
            s=x.wait(lambda s:complete(s) and s['world']['map']==transition,timeout=40);x.snapshot('entered_'+transition,s);return s
    raise AssertionError('Normal movement budget exhausted; no further action')

def choose(s):
    w=s['world'];owner=next(u for u in s['latest'] if u['slot']==0)
    require(owner.get('position_valid') is True and owner['cell']==owner['target'] and not owner.get('position_requires_resync'),'Fresh stationary owner required')
    require(s.get('fireball_capability')==dict(skill=8,level=5,target='monster',mp_cost=65,max_distance=8,cooldown_ms=3500),'Verified capability missing')
    require(any(r['skill']==8 and r['level']==5 for r in w['skills']) and w['player']['stats'][11]>=65,'Current learned skill and MP required')
    rows=[]
    for e in w['entities'].values():
        if e['kind']!=4 or not 0<=e['id']<=1023 or e['status']==1 or e.get('hp',0)<=0:continue
        if 'target' in e:
            if e['cell']!=e['target']:continue
        elif 'deadline' in e:continue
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

def run(x,raw):
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.fireballUI && !!window.gameplay')
    s=x.snapshot('fresh_gateway');require(s['phase']=='offline' and not s['connected'] and s['world'] is None,'Gateway occupied')
    x.click('#character-login','/api/login',{'select_character':True});s=x.wait(lambda s:s['phase']=='selecting');x.snapshot('actual_roster',s)
    rows=[r for r in s['character_selection']['characters'] if r['slot']==0 and r['name']=='arlen1707'];require(len(rows)==1 and rows[0]['type']==0,'Owned roster differs')
    p.locator('#character-selection input[value="0"]').check()
    x.write('/api/characters/select',dict(epoch=s['epoch'],selection_id=s['character_selection']['selection_id'],slot=0,name='arlen1707'),lambda:p.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click())
    s=x.wait(complete);x.snapshot('fresh_entry',s);require(s['world']['map'] in ('111','112'),'Unexpected starting map')
    if s['world']['map']=='111':
        # A previous normal logout can persist the arrival hint itself.
        # Logging in there is not a movement trigger; use another confirmed
        # walkable attr152 cell rather than waiting without taking a step.
        goal=[211,120] if s['world']['player']['cell']==[209,120] else [209,120]
        s=walk(x,goal,transition='112')
    # Initial monster entries can follow the owner's ready barrier. Select an
    # actual visible target for bounded ordinary approach, not a historical
    # hunting coordinate. Re-enter once for a fresh stationary owner report.
    s=x.wait(monster_visible,timeout=10)
    try:choose(s)
    except AssertionError:
        entities=[e for e in s['world']['entities'].values() if e.get('kind')==4 and e.get('status')!=1 and e.get('hp',0)>0]
        goal=p.evaluate('''entities=>{
          const w=worldPreview,from=w.sim.player.cell,options=[];
          for(const e of entities){const [tx,ty]=e.cell;
            if(Math.max(Math.abs(tx-from.x),Math.abs(ty-from.y))>24)continue;
            for(let x=tx-4;x<=tx+4;x++)for(let y=ty-4;y<=ty+4;y++){
              const r=w.nav.find(from,{x,y});
              if(r.status==='ok'&&r.path.length>1&&r.path.length<=17)options.push({cell:[x,y],length:r.path.length,key:e.key});
            }
          }
          options.sort((a,b)=>a.length-b.length||a.key.localeCompare(b.key));return options[0]||null;
        }''',entities)
        require(goal is not None,'No bounded approach to a current visible monster; no cast')
        x.report['approach_hint']=goal;x.save()
        s=walk(x,goal['cell'],limit=4)
        epoch=s['epoch'];x.write('/api/resync',dict(epoch=epoch),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
        s=x.wait(lambda s:complete(s) and s['epoch']>epoch,timeout=60);x.snapshot('stationary_hunting_entry',s)
        s=x.wait(cast_ready,timeout=10)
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
