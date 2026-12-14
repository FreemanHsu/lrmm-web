"""T973 finite normal Chrome UI acceptance; synthetic authority, no game API."""
import argparse,hashlib,http.server,json,subprocess,threading,time
from pathlib import Path
from urllib.parse import urlsplit
from offline_page import GUARD,ROOT
from test_hair_avatar_offline import CHROME,request_kind
from test_fireball_offline import HISTORY,SETUP as FIRE
SETUP=FIRE.replace('1725','1973').replace('OFFLINE FIREBALL','T973 OFFLINE MOTION').replace('await __seedFire();window.__calls=[];',"""
 s.epoch+=window.__fixtureEpoch=(window.__fixtureEpoch||0)+1;
 w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
 s.latest=s.latest.filter(u=>u.slot===0);s.latest[0].motion_revision=1;w.entities['4:23'].motion_revision=0;
 w.pets={};w.player.stats[11]=180;w.owner_motion_eligibility=null;
 w.skills=w.skills.filter(r=>![4,9,10].includes(r.skill));
 for(const skill of [4,9,10])w.skills.push({skill,level:1,allocated_sp:5});
 for(const [skill,key,duration] of [[4,'monster_stun',4000],[9,'owner_weaken',5500],[10,'owner_bind',5500]])
  s[key+'_capability']={skill,level:1,target:'monster',mp_cost:40,max_distance:8,cooldown_ms:6000,duration_ms:duration};
 await __seedFire();window.__calls=[];""")
HELPERS="""()=>{
 const v=worldPreview,live=v.live;
 window.__skillCalls=()=>__calls.filter(c=>c.path.startsWith('/api/skill/'));
 window.__moveNear=async()=>{
  const c=live.motion.get(0).cell;let goal;
  for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
   const g={x:c[0]+dx,y:c[1]+dy};
   if(v.nav.walkable(g)&&v.planMove(g,{route:'astar',maxSteps:1,maxNativeSteps:1}).status==='ok'){goal=g;break}
  }
  if(!goal)throw Error('No one-step fixture route');
  const plan=v.command(goal,{route:'astar',maxSteps:1,maxNativeSteps:1});
  if(plan.status!=='ok'||__calls.at(-1)?.path!=='/api/move')throw Error('Normal command failed');
  __calls.at(-1).resolve({status:'sent'});await Promise.resolve();await Promise.resolve();
  const o=live.motion.get(0),t=plan.actors.find(a=>a.slot===0).target;
  await __fireEvent({...o,type:'update',cell:[...c],target:t,motion_revision:o.motion_revision+1,budget:5,deadline:live.serverNow()+5000,received_ms:performance.now(),position_valid:true});
  const proof={epoch:live.epoch,entry_generation:v.liveWorld.map_collision.entry_generation,generation:2,kind:'move',confirmed:true,target:t,motion_revision:live.motion.get(0).motion_revision};
  await __fireEvent({type:'owner_motion_eligibility',state:proof});
  await __fireEvent({type:'entity',entity:{...v.liveWorld.entities['4:23'],cell:[...t]}});
  for(let i=0;i<100&&v.moveProgress()!=='reached';i++)v.advance(25);
  v.render();return {plan,progress:v.moveProgress(),owner:live.motion.get(0),proof};
 };
 window.__refreshSnapshot=async()=>{
  const s=structuredClone(__fireState);s.latest=[structuredClone(live.motion.get(0))];
  s.world=structuredClone(v.liveWorld);s.world.map_collision=structuredClone(__fireState.world.map_collision);
  s.last_event_id=live.lastId+10;s.world.clock.received_ms=performance.now();s.latest[0].received_ms=performance.now();
  live.refresh=LiveConnection.prototype.refresh.bind(live);live.openEvents=()=>{__reads++};
  live.refresh();await live.sync(s,live.generation);v.setPaused(true);gameplay.selected='4:23';gameplay.paint();
 };
}"""
def verify(page,out,r):
 state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
 def check(js,label):
  if not page.evaluate(js):
   r['failure_state']=page.evaluate("""()=>({progress:worldPreview.moveProgress(),owner:worldPreview.live.motion.get(0),proof:worldPreview.liveWorld?.owner_motion_eligibility,gates:[monsterStunUI.gate(),ownerWeakenUI.gate(),ownerBindUI.gate()],calls:__calls.map(c=>({path:c.path,body:c.body}))})""")
   raise AssertionError(label)
  r['checks'].append(label)
 def seed():
  page.evaluate(SETUP,state);page.wait_for_load_state('networkidle');page.evaluate(HELPERS)
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
 for skill,prefix,ui in [(4,'monster-stun','monsterStunUI'),(9,'owner-weaken','ownerWeakenUI'),(10,'owner-bind','ownerBindUI')]:
  seed();r.setdefault('moves',[]).append(page.evaluate('__moveNear()'))
  check("worldPreview.moveProgress()==='reached' && worldPreview.live.motion.get(0).cell.some((n,i)=>n!==worldPreview.live.motion.get(0).target[i])",f'{skill}: normal command + simulated75 reaches locally while wire C != T')
  check(f'{ui}.gate()===""',f'{skill}: production envelope accepts current proof and remaining range')
  page.locator('#'+prefix+'-select').click()
  check(f'!!{ui}.preview && __skillCalls().length===0',f'{skill}: select previews with zero skill POST')
  page.locator('#'+prefix+'-cancel').click()
  check(f'!{ui}.preview && __skillCalls().length===0',f'{skill}: cancel zero skill POST')
  page.locator('#'+prefix+'-select').click()
  page.evaluate("__fireEvent({type:'owner_motion_eligibility',state:{...worldPreview.liveWorld.owner_motion_eligibility,generation:3}})")
  check(f'!{ui}.preview && __skillCalls().length===0',f'{skill}: command generation change invalidates preview')
  page.locator('#'+prefix+'-select').click()
  page.evaluate("__fireEvent({type:'owner_motion_eligibility',state:{...worldPreview.liveWorld.owner_motion_eligibility,motion_revision:999}})")
  check(f'!{ui}.preview && !!{ui}.gate() && __skillCalls().length===0',f'{skill}: proof revision change invalidates preview and blocks reselect')
  page.evaluate("__fireEvent({type:'owner_motion_eligibility',state:{...worldPreview.liveWorld.owner_motion_eligibility,motion_revision:worldPreview.live.motion.get(0).motion_revision}})")
  page.locator('#'+prefix+'-select').click();page.locator('#'+prefix+'-confirm').click()
  check(f'__skillCalls().length===1 && __skillCalls()[0].path==="/api/skill/{prefix}" && __skillCalls()[0].body.expected.skill==={skill}',f'{skill}: normal confirm captures exactly one skill POST')
  page.locator('#'+prefix+'-select').locator('xpath=ancestor::section[1]').screenshot(path=str(out/f'skill{skill}-single-intent.png'))
  seed();page.evaluate('__moveNear()');page.evaluate('__refreshSnapshot()')
  check(f'worldPreview.live.ready && worldPreview.moveProgress()==="invalidated" && !!{ui}.gate() && __skillCalls().length===0',f'{skill}: refresh snapshot cannot restore historical local reached')
  page.locator('#'+prefix+'-select').locator('xpath=ancestor::section[1]').screenshot(path=str(out/f'skill{skill}-refresh-denied.png'))
  seed();page.evaluate('__moveNear()')
  page.evaluate("""()=>{const v=worldPreview,o=v.live.motion.get(0),t=o.target,c=[t[0]-9,t[1]];__fireEvent({...o,type:'update',cell:c,target:t,motion_revision:o.motion_revision+1,received_ms:performance.now()});__fireEvent({type:'owner_motion_eligibility',state:{...v.liveWorld.owner_motion_eligibility,motion_revision:o.motion_revision+1}});for(let i=0;i<300&&v.moveProgress()!=='reached';i++)v.advance(25)}""")
  check(f'worldPreview.moveProgress()==="reached" && Math.max(...worldPreview.live.motion.get(0).cell.map((n,i)=>Math.abs(n-worldPreview.liveWorld.entities["4:23"].cell[i])))===9 && !!{ui}.gate() && __skillCalls().length===0',f'{skill}: C nine cells away and T at monster denied even after local reached')
  page.locator('#'+prefix+'-select').locator('xpath=ancestor::section[1]').screenshot(path=str(out/f'skill{skill}-far-c-denied.png'))

 # T1038: the actual shared normal page, with synthetic authority only.
 seed()
 page.evaluate("""()=>{const m=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...m,target:[m.cell[0]+1,m.cell[1]],deadline:worldPreview.live.serverNow()+5000,motion_revision:1}})}""")
 check('ownerWeakenUI.gate()==="" && !!monsterStunUI.gate() && !!ownerBindUI.gate()', 'moving monster: only9 accepts a stationary owner;4/10 remain denied')
 page.locator('#owner-weaken-select').click()
 check('ownerWeakenUI.preview?.targetMotionRevision===1 && __skillCalls().length===0', 'moving monster preview freezes original revision with zero POST')
 check('document.querySelector("#owner-weaken-preview").textContent.includes("服务器最终判定")', 'moving monster preview describes the server decision')
 page.locator('#owner-weaken-cancel').click()
 check('!ownerWeakenUI.preview && __skillCalls().length===0', 'moving monster cancel sends nothing')
 page.locator('#owner-weaken-select').click()
 page.evaluate("__fireEvent({type:'entity',entity:{...worldPreview.liveWorld.entities['4:23'],motion_revision:2}})")
 check('!ownerWeakenUI.preview && __skillCalls().length===0', 'same-coordinate target revision invalidates an unsubmitted preview')
 page.locator('#owner-weaken-select').click()
 page.evaluate("""()=>{const m=structuredClone(worldPreview.liveWorld.entities['4:23']);__fireEvent({type:'entity',entity:{...m,target:[m.target[0]+1,m.target[1]],motion_revision:3}});__fireEvent({type:'entity',entity:{...m,motion_revision:4}})}""")
 check('!ownerWeakenUI.preview && __skillCalls().length===0', 'ABA target position cannot restore an old preview')
 page.locator('#owner-weaken-select').click();page.locator('#owner-weaken-confirm').click()
 check('__skillCalls().length===1 && __skillCalls()[0].body.expected.target_motion_revision===4 && Object.keys(__skillCalls()[0].body.expected).length===4', 'normal moving9 confirm sends one exact frozen-revision intent')
 page.evaluate("__fireEvent({type:'entity',entity:{...worldPreview.liveWorld.entities['4:23'],motion_revision:5}})")
 check('!!ownerWeakenUI.flight && ownerWeakenUI.flight.targetMotionRevision===4 && __skillCalls().length===1', 'post-write target movement preserves the submitted receipt identity')
 page.evaluate("""()=>{const b=__skillCalls()[0].body;window.__movingReceipt=status=>({kind:'owner_weaken',epoch:b.epoch,request_id:b.request_id,skill:9,level:1,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost:40},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:false,started_ms:123,...(status==='confirmed'?{raw_result:1}:{})});__fireEvent({type:'vitals',actor_kind:3,index:11,value:b.expected.mp-40});__fireEvent({type:'skill_operation',operation:__movingReceipt('confirmed')})}""")
 check('ownerWeakenUI.operation?.status==="confirmed" && !ownerWeakenUI.busy && __skillCalls().length===1', 'current moving9 receipt completes after later target movement')
 page.evaluate("async()=>{__skillCalls()[0].resolve(__movingReceipt('pending'));await Promise.resolve();await Promise.resolve()}")
 check('ownerWeakenUI.operation?.status==="confirmed" && __skillCalls().length===1', 'late pending HTTP cannot downgrade confirmed moving9 or resend')
 page.locator('#owner-weaken-select').locator('xpath=ancestor::section[1]').screenshot(path=str(out/'skill9-moving-target-confirmed.png'))
 page.evaluate('__refreshSnapshot()')
 check('__skillCalls().length===1 && !ownerWeakenUI.flight', 'refresh after moving9 receipt causes no replay')
 seed();page.evaluate('__moveNear()')
 page.evaluate("""()=>{const m=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...m,target:[m.cell[0]+1,m.cell[1]],deadline:worldPreview.live.serverNow()+5000,motion_revision:1}})}""")
 check('!!ownerWeakenUI.gate() && __skillCalls().length===0', 'simultaneous owner and monster movement remains denied')

def run(output):
 out=(ROOT/output).resolve()
 if out.parent!=ROOT/'var' or not out.name.startswith('t973') or out.exists():raise ValueError('Fresh var/t973* output required')
 out.mkdir(parents=True)
 r=dict(status='running',actual_browser=False,actual_game_server=False,synthetic_authority=True,checks=[],blocked=[],errors=[],cleanup={},limits=['No real move, cast, MP debit, acceptance or persistence proof.','Only post transport and authority inputs simulated; normal command, simulation, private envelope, select/confirm and refresh remain intact.'])
 server=thread=pw=browser=page=None;start=time.monotonic()
 sources=[Path(__file__),ROOT/HISTORY,ROOT/'tests/browser/test_fireball_offline.py',ROOT/'web/world-player.js',ROOT/'web/monster-stun-ui.js',ROOT/'web/live-connection.js',ROOT/'web/owner-motion-envelope.js']
 def hashes():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
 try:
  paths={}
  # A missing local asset must fail this run, even if another checkout has it.
  base=(ROOT/'web').resolve()
  for p in base.rglob('*'):
   if p.is_file() and p.resolve().is_relative_to(base) and p.suffix.lower() in {'.js','.json','.html','.css','.png','.webp','.gif','.wav','.ico'}:
    paths['/'+str(p.relative_to(base))]=p
  if len(paths)>2048 or sum(p.stat().st_size for p in paths.values())>768*1024*1024:raise ValueError('Static budget exceeded')
  r['source_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();r['source_sha256']=hashes();r['static_requests']=[]
  class Handler(http.server.SimpleHTTPRequestHandler):
   def log_message(self,*args):pass
   def translate_path(self,path):return str(paths[path]) if path in paths else '/dev/null'
   def do_GET(self):
    if self.path not in paths:self.send_error(403);return
    super().do_GET()
   def do_POST(self):self.send_error(403)
   do_PUT=do_DELETE=do_PATCH=do_HEAD=do_OPTIONS=do_POST
  class Server(http.server.ThreadingHTTPServer):
   request_queue_size=128
  server=Server(('127.0.0.1',0),Handler)
  if server.server_port==18800:raise RuntimeError('Forbidden port')
  thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{server.server_port}';r['origin']=origin
  from playwright.sync_api import sync_playwright
  pw=sync_playwright().start();browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-background-networking','--disable-component-update','--no-first-run']);r.update(actual_browser=True,browser=browser.version)
  context=browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
  def route(req):
   if len(r['static_requests'])<700 and time.monotonic()-start<120 and request_kind(req.request.method,req.request.url,origin,set(paths))=='static':
    path=urlsplit(req.request.url).path;r['static_requests'].append(dict(path=path,source=str(paths[path]),sha256=hashlib.sha256(paths[path].read_bytes()).hexdigest()));req.continue_()
   else:r['blocked'].append(dict(method=req.request.method,url=req.request.url));req.abort()
  context.route('**/*',route);context.route_web_socket('**/*',lambda ws:(r['blocked'].append({'kind':'WebSocket'}),ws.close()));context.add_init_script(GUARD)
  page=context.new_page();page.set_default_timeout(10000);page.on('pageerror',lambda e:r['errors'].append(str(e)));page.on('console',lambda m:r['errors'].append(m.text) if m.type=='error' else None)
  page.goto(origin+'/index.html',wait_until='networkidle');page.wait_for_function('!!window.worldPreview && !!window.gameplay')
  verify(page,out,r);r['forbidden']=page.evaluate('__offlineForbidden')
  if r['blocked'] or r['errors'] or r['forbidden']:raise AssertionError('Browser or isolation failure')
  r['status']='passed'
 except BaseException as e:
  r['errors'].append(type(e).__name__+': '+str(e));r['status']='failed'
  if page:
   try:page.screenshot(path=str(out/'failure.png'),full_page=True)
   except Exception:pass
 finally:
  for name,obj,close in [('browser',browser,lambda:browser.close()),('playwright',pw,lambda:pw.stop()),('server',server,lambda:(server.shutdown(),server.server_close(),thread.join(5)))]:
   try:
    if obj:close()
    r['cleanup'][name]='closed' if obj else 'not_started'
   except Exception as e:r['cleanup'][name]=str(e);r['status']='failed'
  r['source_hashes_stable']=r.get('source_sha256')==hashes()
  if not r['source_hashes_stable']:r['status']='failed'
  r['elapsed_seconds']=round(time.monotonic()-start,3);r['screenshots']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.glob('*.png')}
  (out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:r[k] for k in ['status','errors','cleanup','elapsed_seconds']},ensure_ascii=False));return 0 if r['status']=='passed' else 1
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args();raise SystemExit(run(a.output))

