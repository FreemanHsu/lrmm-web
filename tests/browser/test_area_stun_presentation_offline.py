"""Normal renderer with original area assets and explicitly synthetic multi-target95."""
import argparse,json
from offline_page import ROOT,run_page
from experience_controls import front,close,SOURCE
from test_fireball_offline import SETUP
HISTORY='docs/evidence/t774-area-stun-actual01/report.json'

SIZES={1280:720,1366:768,1440:900,1920:1080}

def verify(page,out,r,width=1440):
 page.set_viewport_size(dict(width=width,height=SIZES[width]))
 r['viewport']=[width,SIZES[width]]
 r.update(historical_state_replay=True,synthetic_multi_target_receipt=True,original_generated_assets=True,limits=['T774 real one-target result is separate evidence, not a real multi-target cast.','Controlled browser phases, not original Windows timing parity.','Audio factory records creation, not an audible comparison.','Mixed results are synthetic. Original target hurt poses remain incomplete.'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 page.evaluate(SETUP.replace('resource:1,entry_generation','resource:373,entry_generation').replace('火球术 · 无实服请求','原群体昏迷表现 · 无实服请求'),state)
 page.evaluate('''async()=>{
  const s=__fireState,w=s.world,e=w.entities['4:23'];
  s.area_stun_capability={skill:11,level:1,target:'monster',mp_cost:110,max_distance:4,target_range:4,cooldown_ms:6000,duration_ms:4500};
  w.skills=w.skills.filter(row=>row.skill!==11);w.skills.push({skill:11,level:1,allocated_sp:20});
  for(const [id,dx] of [[24,1],[8191,2]]){
   const cell=[e.cell[0]+dx,e.cell[1]+1];
   w.entities['4:'+id]={...e,key:'4:'+id,id,entry_generation:900000+id,cell,target:cell.slice()};
  }
  await __seedFire();window.__visualMs=0;areaStunPresentation.now=()=>__visualMs;window.__sounds=[];
  areaStunPresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};
  window.__draws=[];const draw=areaStunPresentation.draw.bind(areaStunPresentation);
  areaStunPresentation.draw=(pass,ctx,binding,camera)=>{const ok=draw(pass,ctx,binding,camera);if(ok)__draws.push('pass'+pass+':'+binding.key);return ok};
  const body=gameplay.drawEntity.bind(gameplay);gameplay.drawEntity=(e,p)=>{__draws.push('body:'+e.key);return body(e,p)};
  __receipt=(status='pending')=>{const b=__calls.at(-1).body,identity=e=>({key:e.key,resource:e.resource,entry_generation:e.entry_generation}),rows=worldPreview.liveWorld.entities;
   return {kind:'area_stun',epoch:b.epoch,request_id:b.request_id,skill:11,level:1,target:structuredClone(b.target),expected:{mp:130,cost:110},status,mp_observed:status==='confirmed',area_observed:status==='confirmed',started_ms:123,results:status==='confirmed'?[{kind:4,id:23,raw_result:1,target:identity(rows['4:23'])},{kind:4,id:24,raw_result:1,target:identity(rows['4:24'])},{kind:4,id:8191,raw_result:14,target:identity(rows['4:8191'])},{kind:4,id:26,raw_result:1,target:null}]:[],...(status==='confirmed'?{raw_result:1}:{})}};
 }''');page.wait_for_load_state('networkidle')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 tick='''async ms=>{__visualMs=ms;__draws=[];worldPreview.render();await new Promise(resolve=>requestAnimationFrame(resolve))}'''
 def logical(ms):
  page.evaluate('ms=>{__visualMs=ms;worldPreview.setPaused(false)}',ms);page.wait_for_timeout(70);page.evaluate('worldPreview.setPaused(true)')
 front(page,'system-panel');page.locator('#sound-enabled').check();close(page,'system-panel')
 page.locator('#skills-toggle').click();page.locator('#area-stun-select').click();page.locator('#area-stun-confirm').click()
 page.evaluate('''()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:20});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}''')
 check('!!areaStunPresentation.pack && areaStunPresentation.instances.length===3 && areaStunPresentation.casterPose()?.action===3','normal confirmed multi-target event creates two success chains and one resisted target')
 check('__sounds.length===3 && __sounds.every(s=>s.url==="area-stun/0092.wav"&&s.plays===1)','each supported target creates its own first sound once')
 check('document.querySelector("#area-stun-results").textContent.includes("抵挡；归属当前怪物")&&__calls.length===1&&__calls[0].body.target.key==="4:23"','wide resisted row is displayed without a second cast or a change of center')
 page.locator('#skills-toggle').click();page.evaluate(tick,500)
 check('__draws.includes("pass4:4:23")&&!__draws.includes("pass4:4:24")&&__draws.indexOf("pass4:4:23")<__draws.indexOf("body:4:23")','only the returned center gets original ground pass before entity bodies')
 check('[23,24,8191].every(id=>__draws.indexOf("body:4:"+id)>=0&&__draws.indexOf("body:4:"+id)<__draws.indexOf("pass1:4:"+id))','each target plays its own first layer after the body')
 page.locator('#world').screenshot(path=str(out/'area-stun-center-and-targets.png'))
 page.evaluate('''()=>{window.__actor=worldPreview.remoteActors.get('4:23').player;const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,area_skill_observations:{epoch:worldPreview.live.epoch,target:{key:e.key,resource:e.resource,entry_generation:e.entry_generation},complete:false,reported_success:false,end_observed:true,sequence:10}}});__fireEvent({type:'skill_operation',operation:__confirmed})}''')
 page.evaluate(tick,850)
 check('worldPreview.remoteActors.get("4:23").player===__actor&&__sounds.length===3&&areaStunPresentation.instances.every(i=>i.effects.find(e=>e.pack.resource==="ef150").completed)&&!areaStunPresentation.instances.some(i=>i.effects.some(e=>e.pack.resource==="ef161"))','server end and repeated renders preserve actors without creating successors or replaying')
 logical(850)
 page.evaluate(tick,850)
 check('areaStunPresentation.instances[2].effects.map(e=>e.pack.script).join(",")==="spl212,etcspl007"&&__draws.includes("pass1:4:8191")','resisted row has only the short impact and the resistance overlay')
 check('__sounds.length===5&&__sounds.slice(3).every(s=>s.url==="area-stun/0093.wav")&&areaStunPresentation.instances.slice(0,2).every(i=>i.effects.find(e=>e.pack.resource==="ef161")?.createdTick===34)','actual target update creates each successor and sound at850ms')
 logical(875);logical(1000)
 check('areaStunPresentation.instances[0].effects.find(e=>e.pack.resource==="ef411").completed','ground effect completes at1000ms via its two timer calls')
 logical(1025)
 check('areaStunPresentation.instances[0].effects.find(e=>e.pack.resource==="ef411").removed','next actual owner phase removes the completed ground effect')
 page.evaluate(tick,1375)
 check('areaStunPresentation.instances.slice(0,2).every(i=>i.effects.find(e=>e.pack.resource==="ef161")?.step===10)&&__draws.includes("pass1:4:8191")&&!__draws.some(x=>["pass1:4:23","pass1:4:24"].includes(x))','only resistance is visible during the hidden part of both success chains')
 page.locator('#world').screenshot(path=str(out/'area-stun-resisted.png'))
 page.evaluate(tick,1400)
 check('areaStunPresentation.instances.slice(0,2).every(i=>i.effects.find(e=>e.pack.resource==="ef161")?.step===11)&&[23,24,8191].every(id=>__draws.includes("pass1:4:"+id))&&!__draws.some(x=>x.startsWith("pass4:"))','both successors become visible at1400ms and completed ground effect is released')
 logical(1450);logical(1475)
 check('areaStunPresentation.instances.map(i=>i.target.key).join(",")==="4:23,4:24"&&__sounds.length===5','resistance ends without creating an extra stun or sound')
 page.locator('#world').screenshot(path=str(out/'area-stun-two-successors.png'))
 page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,entry_generation:e.entry_generation+1}})}''');page.evaluate(tick,1500)
 check('areaStunPresentation.instances.length===1&&areaStunPresentation.instances[0].target.key==="4:24"&&__sounds.filter(s=>s.stopped).length===2','one target replacement releases only its own effects and audio')
 logical(4750);logical(4775)
 check('areaStunPresentation.instances.length===0&&__calls.length===1&&worldPreview.liveWorld.player.stats[11]===20&&Object.values(worldPreview.liveWorld.entities).every(e=>e.hp===100)','finite animation never debits, damages or resends')
 page.evaluate('''async()=>{__fireState.world.skill_operation=__confirmed;await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}''')
 check('areaStunPresentation.instances.length===0&&__sounds.length===5','snapshot and terminal duplicate never replay the multi-target effects')
 page.evaluate("window.__released=areaStunPresentation;window.dispatchEvent(new Event('pagehide'))")
 check('areaStunPresentation===null && __released.destroyed && __released.context===null&&__released.sounds.size===0','pagehide releases group context and all sounds')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--width',type=int,choices=SIZES,default=1440);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t782-area-stun-presentation-browser-',(__file__,SOURCE,HISTORY,'tests/browser/test_fireball_offline.py'),lambda page,out,r:verify(page,out,r,a.width)))
