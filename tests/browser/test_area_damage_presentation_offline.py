"""Normal-page original13 resources with explicit synthetic rows; no game API."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP
HISTORY='docs/evidence/t881-area-damage-actual03/report.json'

SIZES={1280:720,1366:768,1440:900,1920:1080}

def verify(page,out,r,width=1440,resistance=False):
 r['mixed_resistance']=resistance
 page.set_viewport_size(dict(width=width,height=SIZES[width]))
 r['viewport']=[width,SIZES[width]]
 r.update(synthetic_receipts=True,historical_state_replay=True,limits=['No new real skill13 or random/multi-target/persistence evidence.','Original center posture/state2 and Windows/audio-device parity remain incomplete.'])
 state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='before_cast')
 page.evaluate(SETUP,state)
 def check(js,label):
  assert page.evaluate(js),label;r['checks'].append(label)
 page.evaluate('''()=>{
  window.__collect=false;
  window.__hookPresentation=()=>{
   window.__damageTime=0;areaDamagePresentation.now=()=>__damageTime;
   window.__visualLog=[];window.__collect=false;
   for(const method of ['drawBackground','drawCasterAfterBody','drawTargetAfterBody']){
    const old=areaDamagePresentation[method].bind(areaDamagePresentation);
    areaDamagePresentation[method]=(...args)=>{const ok=old(...args);if(__collect&&ok)__visualLog.push([method,args[1]?.key||'']);return ok};
   }
  };
  const avatarDraw=liveAvatar.draw.bind(liveAvatar);liveAvatar.draw=(...args)=>{const v=avatarDraw(...args);if(__collect)__visualLog.push(['body','owner']);return v};
  const entityDraw=gameplay.drawEntity.bind(gameplay);gameplay.drawEntity=(entity,...args)=>{const v=entityDraw(entity,...args);if(__collect)__visualLog.push(['body',entity.key]);return v};
  window.__renderVisual=()=>{__visualLog=[];__collect=true;worldPreview.render();__collect=false};
 }''')
 for level,cost in ((1,70),(2,100)):
  page.evaluate('''async({level,cost})=>{
   const s=__fireState,w=s.world;s.epoch++;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;w.skill_operation=null;
   s.area_damage_capability={skill:13,level,target:'monster',mp_cost:cost,max_distance:8,target_range:4,cooldown_ms:level===1?6000:4500,duration_ms:0};
   w.skills=w.skills.filter(x=>x.skill!==13);w.skills.push({skill:13,level,allocated_sp:45});w.player.stats[11]=130;
   const c=s.latest.find(x=>x.slot===0).cell;
   w.entities={};for(const [id,dx,dy] of [[23,2,0],[2048,-2,1]])w.entities['4:'+id]={key:'4:'+id,id,kind:4,resource:419,entry_generation:900000+id,cell:[c[0]+dx,c[1]+dy],hp:1000,max_hp:1000,status:0,direction:0,budget:0,received_ms:performance.now()};
   await __seedFire();__hookPresentation();window.__calls=[];window.__damageTime=0;areaDamagePresentation.setSoundEnabled(false);
   document.querySelector('#skills-panel div[style]').textContent='OFFLINE / SYNTHETIC · 原资源爆裂火焰多目标表现 · 无测试服请求';
  }''',dict(level=level,cost=cost))
  page.wait_for_load_state('networkidle')
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  page.locator('#area-damage-select').click();page.locator('#area-damage-cancel').click()
  check('__calls.length===0 && areaDamagePresentation.instances.length===0','lv%d cancellation creates no request or effect'%level)
  page.locator('#area-damage-select').click();page.locator('#area-damage-confirm').click()
  page.evaluate('''({level,cost,resistance})=>{
   const b=__calls[0].body,w=worldPreview.liveWorld;
   const rows=[23,2048].map(id=>{const e=w.entities['4:'+id];return {kind:4,id,raw_result:1,value:100,target:{key:e.key,resource:e.resource,entry_generation:e.entry_generation},damage_applied:true,death_observed:false}});
   const blocked=level===1?rows[1]:rows[0];
   if(resistance)Object.assign(blocked,{raw_result:14,value:0,damage_applied:false});
   window.__visualReceipt={kind:'area_damage',skill:13,level,epoch:b.epoch,request_id:b.request_id,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost},status:'confirmed',mp_observed:true,area_observed:true,raw_result:1,results:rows};
   window.__protectedVisual=JSON.stringify([w.player,w.pets,w.inventory,w.entities]);
   __fireEvent({type:'skill_operation',operation:__visualReceipt});__renderVisual();
  }''',dict(level=level,cost=cost,resistance=resistance))
  check('areaDamagePresentation.instances.length===2','lv%d independent actual rows include 13-bit secondary identity'%level)
  check("__visualLog.filter(x=>x[0]==='drawBackground').length===1 && __visualLog.findIndex(x=>x[0]==='drawBackground')<__visualLog.findIndex(x=>x[0]==='body')",'lv%d center ground precedes actors immediately'%level)
  if level==1:
   check("__visualLog.findIndex(x=>x[0]==='body'&&x[1]==='owner')<__visualLog.findIndex(x=>x[0]==='drawCasterAfterBody')",'lv1 charge follows caster body')
  else:
   check("[23,2048].every(id=>__visualLog.findIndex(x=>x[0]==='body'&&x[1]==='4:'+id)<__visualLog.findIndex(x=>x[0]==='drawTargetAfterBody'&&x[1]==='4:'+id))",'lv2 independent projectiles follow each target body')
  check('JSON.stringify([worldPreview.liveWorld.player,worldPreview.liveWorld.pets,worldPreview.liveWorld.inventory,worldPreview.liveWorld.entities])===__protectedVisual','presentation leaves all authoritative state intact')
  page.evaluate('''()=>{for(let n=0;n<16;n++){__damageTime+=25;worldPreview.advance(25)}__fireEvent({type:'skill_operation',operation:__visualReceipt});__renderVisual()}''')
  check('areaDamagePresentation.instances.length===2 && __calls.length===1','duplicate receipt cannot create new chains or writes')
  if not page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  page.locator('#world').screenshot(path=str(out/('area-damage-lv%d-400ms.png'%level)))
  if resistance:
   page.evaluate('''()=>{for(let n=0;n<24;n++){__damageTime+=25;worldPreview.advance(25)}__renderVisual()}''')
   key='4:2048' if level==1 else '4:23'
   check(f"""areaDamagePresentation.instances.filter(i=>i.resistance).length===1&&
    areaDamagePresentation.instances.some(i=>i.actors.key==='{key}'&&i.resistance?.step===20&&i.targetPoseState===null)&&
    __visualLog.some(x=>x[0]==='drawTargetAfterBody'&&x[1]==='{key}')&&__calls.length===1""",
    'lv%d only the bound resisted target plays the overlay after 40 ticks'%level)
   check('JSON.stringify([worldPreview.liveWorld.player,worldPreview.liveWorld.pets,worldPreview.liveWorld.inventory,worldPreview.liveWorld.entities])===__protectedVisual','resistance does not mutate state')
   page.locator('#world').screenshot(path=str(out/('area-damage-lv%d-resisted.png'%level)))
  # The second level's ordinary off-center projectile finishes before tick 40.
  remaining='4:23' if resistance and level==2 else '4:23,4:2048'
  keys='areaDamagePresentation.instances.map(i=>i.actors.key).join(",")'
  check(keys+'==='+json.dumps(remaining),'check independently timed particles before death')
  page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,hp:0,status:1}});__renderVisual()}''')
  check(keys+'==='+json.dumps(remaining),'same-generation death retains confirmed particles')
  page.evaluate('''()=>{const old=worldPreview.remoteActors.get('4:2048');old.player={...old.player,pos:{...old.player.pos}};worldPreview.render()}''')
  check(keys+'==="4:23"','same-id actor replacement leaves only center')
  if level==1:
   page.evaluate('worldPreview.setPaused(false)')
   page.wait_for_function('areaDamagePresentation.instances.length===0')
   page.evaluate('worldPreview.setPaused(true)')
   check('areaDamagePresentation.instances.length===0','normal RAF phases finish target and independent center without extra writes')
  page.evaluate("window.__released=areaDamagePresentation;window.dispatchEvent(new Event('pagehide'));worldPreview.render()")
  check('areaDamagePresentation===null && __released.destroyed && __released.instances.length===0 && __released.context===null','pagehide releases effects without redraw resurrection')
 r['normal_cancel_and_cast_cycles']=2

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--width',type=int,choices=SIZES,default=1440)
 p.add_argument('--resistance',action='store_true');a=p.parse_args()
 raise SystemExit(run_page(a.output,'t887-area-damage-visual-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py'),lambda page,out,r:verify(page,out,r,a.width,a.resistance)))
