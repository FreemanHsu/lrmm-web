"""Normal-page original13 resources with explicit synthetic rows; no game API."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP
HISTORY='docs/evidence/t881-area-damage-actual03/report.json'

def verify(page,out,r):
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
  page.evaluate('''({level,cost})=>{
   const b=__calls[0].body,w=worldPreview.liveWorld;
   const rows=[23,2048].map(id=>{const e=w.entities['4:'+id];return {kind:4,id,raw_result:1,value:100,target:{key:e.key,resource:e.resource,entry_generation:e.entry_generation},damage_applied:true,death_observed:false}});
   window.__visualReceipt={kind:'area_damage',skill:13,level,epoch:b.epoch,request_id:b.request_id,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost},status:'confirmed',mp_observed:true,area_observed:true,raw_result:1,results:rows};
   window.__protectedVisual=JSON.stringify([w.player,w.pets,w.inventory,w.entities]);
   __fireEvent({type:'skill_operation',operation:__visualReceipt});__renderVisual();
  }''',dict(level=level,cost=cost))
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
  page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,hp:0,status:1}});__renderVisual()}''')
  check('areaDamagePresentation.instances.length===2','same-generation death retains confirmed particles')
  page.evaluate('''()=>{const old=worldPreview.remoteActors.get('4:2048');old.player={...old.player,pos:{...old.player.pos}};worldPreview.render()}''')
  check('areaDamagePresentation.instances.length===1','same-id actor replacement releases only its own chain')
  if level==1:
   page.evaluate('worldPreview.setPaused(false)')
   page.wait_for_function('areaDamagePresentation.instances.length===0')
   page.evaluate('worldPreview.setPaused(true)')
   check('areaDamagePresentation.instances.length===0','normal RAF phases finish target and independent center without extra writes')
  page.evaluate("window.__released=areaDamagePresentation;window.dispatchEvent(new Event('pagehide'));worldPreview.render()")
  check('areaDamagePresentation===null && __released.destroyed && __released.instances.length===0 && __released.context===null','pagehide releases effects without redraw resurrection')
 r['normal_cancel_and_cast_cycles']=2

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t887-area-damage-visual-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py'),verify))
