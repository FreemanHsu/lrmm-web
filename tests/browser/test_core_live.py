"""Opt-in exclusive natural core acquisition; never changes rates or assets directly.

Uses the owned test character, ordinary movement/combat, no potion/equipment or
existing pet management. Stops on death/low health, a successful new core, or a
bounded attempt budget. Missing random sample is partial, never a pass.
"""
import argparse,copy,hashlib,json,os,subprocess,time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--max-kills',type=int,default=150);p.add_argument('--max-seconds',type=int,default=900);p.add_argument('--output',type=Path,default=ROOT/'var/core-live');args=p.parse_args();OUT=args.output;OUT.mkdir(parents=True,exist_ok=True)
if not 1<=args.max_kills<=1000 or not 30<=args.max_seconds<=3600:raise ValueError('Invalid bounded attempt budget')
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1200});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 report={'status':'running','actual_server':True,'real_browser':True,'steps':[],'kills':[],'attempt_budget':vars(args)|{'output':str(OUT)},
  'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
  'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['gateway/standalone.py','gateway/core_pickup.py','gateway/entry.py','gateway/gameplay.py','web/gameplay-ui.js','web/live-connection.js','web/navigation.js',str(Path(__file__).relative_to(ROOT))]}}
 def save():(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 def state():return page.evaluate('worldPreview.live.get("/api/state")')
 def record(label):
  s=state();w=s.get('world');report['steps'].append({'step':label,'phase':s['phase'],'epoch':s['epoch'],'map':s['map'],'latest':s['latest'],'inventory':copy.deepcopy(w['inventory']) if w else None,'pets':copy.deepcopy(w['pets']) if w else None,'pets_snapshot_complete':w.get('pets_snapshot_complete') if w else None,'inventory_operation':copy.deepcopy(w['inventory_operation']) if w else None,'packet_counts':s['packet_counts']});save();return s
 def login():page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=40000)
 def walk(goal):
  return page.evaluate('''async goal=>{const w=worldPreview,epoch=w.live.epoch;let previous=null,repeated=0;
   for(let step=0;step<400;step++){
    if(!w.live.ready||w.live.epoch!==epoch)throw Error('Walk session changed');
    if(w.live.pending.size||[w.sim.player,...w.sim.pets].some(a=>a.route.length||a.action)){await new Promise(r=>setTimeout(r,100));continue}
    const path=w.nav.find(w.sim.player.cell,goal);if(path.status!=='ok')throw Error('No route to patrol point');if(path.path.length<=1)return;
    const pos=JSON.stringify(w.sim.player.cell);repeated=pos===previous?repeated+1:0;previous=pos;if(repeated>=3)throw Error('No authoritative walking progress');
    let next=path.path[1];for(let i=Math.min(6,path.path.length-1);i>0;i--){if(w.nav.findNative(w.sim.player.cell,path.path[i]).status==='ok'){next=path.path[i];break}}
    w.command(next);await new Promise(r=>setTimeout(r,250));
   }throw Error('Patrol walk bounded timeout')
  }''',goal)
 def healthy(w):
  actors=[w['player']]+[v for v in w['pets'].values() if v['storage']==0]
  return all(a.get('hp',0)>0 and a.get('hp',0)>=a.get('max_hp',65535)*.5 for a in actors)
 try:
  page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.gameplay');assert state()['phase']=='offline'
  login();before=record('before');original=before['world']['pets'];assert healthy(before['world'])
  page.evaluate('''()=>{window.coreEvents=[];const old=worldPreview.live.onEvent;worldPreview.live.onEvent=e=>{if(['drop','pet','pickup','inventory_operation','pet_snapshot'].includes(e.type))coreEvents.push(e);old(e)}}''')
  if before['map']=='111':
   page.locator('#live-coast').click();page.wait_for_function('worldPreview.live.ready&&worldPreview.data.map==="112"',timeout=180000)
  assert state()['map']=='112';record('entered_112');page.check('#pets-attack')
  started=time.monotonic();patrol=0;empty_rounds=0;failed=set();found=None
  while len(report['kills'])<args.max_kills and time.monotonic()-started<args.max_seconds:
   s=state();w=s['world']
   if not s['ready'] or s['map']!='112' or not healthy(w):raise ValueError('Session/map changed or health safety threshold reached')
   player=page.evaluate('worldPreview.sim.player.cell')
   targets=[e for e in w['entities'].values() if e['kind']==4 and e['resource'] in (419,420) and e.get('hp',0)>0 and e.get('status')!=1 and (e['key'],e['received_ms']) not in failed]
   targets.sort(key=lambda e:max(abs(e['cell'][0]-player['x']),abs(e['cell'][1]-player['y'])))
   if not targets:
    empty_rounds+=1
    if empty_rounds%3==0:
     goals=[{'x':36,'y':178},{'x':45,'y':166},{'x':54,'y':165},{'x':32,'y':174}];goal=goals[patrol%len(goals)];patrol+=1
     try:walk(goal)
     except Exception as e:report.setdefault('patrol_refusals',[]).append(type(e).__name__+': '+str(e));save()
    page.wait_for_timeout(1500);continue
   empty_rounds=0;e=targets[0];old_drops={k:d['generation'] for k,d in w['drops'].items()}
   page.select_option('#monster-list',e['key']);page.locator('#battle-attack').click()
   try:page.wait_for_function('key=>{const e=worldPreview.liveWorld.entities[key];return !e||e.status===1||e.hp===0}',arg=e['key'],timeout=30000)
   except Exception:
    failed.add((e['key'],e['received_ms']));page.evaluate('worldPreview.live.post("/api/stop",{epoch:worldPreview.live.epoch})');report.setdefault('stalled_targets',[]).append({'key':e['key'],'resource':e['resource'],'cell':e['cell']});save();continue
   death=state()['world']['entities'].get(e['key'])
   if not death or (death.get('status')!=1 and death.get('hp')!=0):continue
   report['kills'].append({'key':e['key'],'resource':e['resource'],'cell':death['cell'],'elapsed_seconds':round(time.monotonic()-started,2)})
   page.evaluate('worldPreview.live.post("/api/stop",{epoch:worldPreview.live.epoch})');page.wait_for_timeout(250)
   w=state()['world'];cores=[d for k,d in w['drops'].items() if d['kind']==1 and d.get('resource')==e['resource'] and d['generation']!=old_drops.get(k) and max(abs(d['cell'][i]-death['cell'][i]) for i in (0,1))<=3]
   if cores:found=cores[0];report['natural_core']=found;record('natural_core_seen');break
   if len(report['kills'])%10==0:print(json.dumps({'kills':len(report['kills']),'core':False,'elapsed_seconds':round(time.monotonic()-started)},ensure_ascii=False),flush=True)
   save()
  if found:
   count=state()['packet_counts'].get('zone:send:129',0)
   page.select_option('#drop-list',str(found['id']));page.locator('#drop-cancel').click();assert state()['packet_counts'].get('zone:send:129',0)==count
   page.select_option('#drop-list',str(found['id']));page.locator('#drop-pickup').click()
   page.wait_for_function('()=>{const o=worldPreview.liveWorld?.inventory_operation;return o?.kind==="pickup_core"&&o.status!=="pending"}',timeout=30000)
   acquired=record('core_result');op=acquired['world']['inventory_operation'];assert op['status']=='confirmed',op
   assert acquired['packet_counts'].get('zone:send:129',0)==count+1
   added=set(acquired['world']['pets'])-set(original);assert len(added)==1;new_key=next(iter(added));new_pet=acquired['world']['pets'][new_key]
   assert new_pet['storage']==1 and new_pet['resource']==found['resource'] and len(new_pet['record_hex'])==240
   report['new_pet_key']=new_key;report['operation']=op;report['wire_81_count_delta']=1
   page.locator('#pet-pocket-grid').screenshot(path=str(OUT/'pocket.png'))
   epoch=acquired['epoch'];page.evaluate('worldPreview.live.fault(800)');page.wait_for_function('epoch=>worldPreview.live.ready&&worldPreview.live.epoch>epoch',arg=epoch,timeout=40000)
   recovered=record('recovered');assert recovered['world']['pets_snapshot_complete'];assert recovered['world']['pets'][new_key]['resource']==found['resource'];assert recovered['packet_counts'].get('zone:send:129',0)==0
   page.locator('#live-disconnect').click();page.wait_for_function('!worldPreview.live.ready');record('normal_logout_before_relogin');login();final=record('relogin')
   assert set(final['world']['pets'])==set(acquired['world']['pets'])
   for key,pet in original.items():assert all(final['world']['pets'][key][f]==pet[f] for f in ('storage','slot','resource','name','variant'))
   assert final['world']['pets'][new_key]['resource']==found['resource']
   assert not errors,errors;report.update(status='passed',existing_pet_identity_unchanged=True)
  else:report.update(status='partial_no_random_sample',new_random_core_observed=False)
 except Exception as e:report.update(status='failed',error=type(e).__name__+': '+str(e));raise
 finally:
  try:
   report['observed_events']=page.evaluate('window.coreEvents||[]');report['js_errors']=errors
   page.evaluate('worldPreview.live.post("/api/logout",{})');report['ended_offline']=record('normal_logout')['phase']=='offline'
  finally:save();browser.close();print(json.dumps({'status':report['status'],'kills':len(report['kills']),'ended_offline':report.get('ended_offline')}),flush=True)
