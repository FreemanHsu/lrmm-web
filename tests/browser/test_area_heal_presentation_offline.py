"""Normal-page original12 pack/layers with explicit synthetic receipts; no game access."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP
HISTORY='docs/evidence/t867-area-heal-actual01/report.json'

def verify(page,out,r):
 r.update(synthetic_receipts=True,historical_state_replay=True,limits=['No new real12 cast or HP persistence proof.','Original resources and native timing basis; no Windows pixel/audio-device comparison.','Own actors only; target posture and rare death hiding remain incomplete.'])
 state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='before_cast')
 page.evaluate(SETUP,state)
 def check(js,label):
  assert page.evaluate(js),label;r['checks'].append(label)
 page.evaluate('''()=>{
  window.__collect=false;
  window.__hookPresentation=()=>{
   window.__healTime=0;areaHealPresentation.now=()=>__healTime;
   window.__visualLog=[];window.__collect=false;
   const draw=areaHealPresentation.draw.bind(areaHealPresentation);
   areaHealPresentation.draw=(pass,ctx,binding,camera)=>{const ok=draw(pass,ctx,binding,camera);if(__collect&&ok)__visualLog.push([pass,binding.kind]);return ok};
  };
  const avatarDraw=liveAvatar.draw.bind(liveAvatar);liveAvatar.draw=(...args)=>{const v=avatarDraw(...args);if(__collect)__visualLog.push(['body',3]);return v};
  const petDraw=gameplay.pet.bind(gameplay);gameplay.pet=(actor,...args)=>{const v=petDraw(actor,...args);if(__collect)__visualLog.push(['body',actor.serverSlot-1]);return v};
  window.__renderVisual=()=>{__visualLog=[];__collect=true;worldPreview.render();__collect=false};
 }''')
 check('!!areaHealPresentation.pack && areaHealPresentation.pack.effects.length===3','normal index loads validated original three-effect pack')
 for level,cost in ((1,70),(2,100)):
  page.evaluate('''async({level,cost})=>{
   const s=__fireState,w=s.world;s.epoch++;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;w.skill_operation=null;
   s.area_heal_capability={skill:12,level,target:'own_area_center',mp_cost:cost,max_distance:8,target_range:4,cooldown_ms:level===1?6000:5000,duration_ms:0};
   w.skills=w.skills.filter(x=>x.skill!==12);w.skills.push({skill:12,level,allocated_sp:45});w.player.stats[11]=130;
   const c=s.latest.find(x=>x.slot===0).cell,offsets=[[0,0],[-2,-1],[1,-2],[2,1]];
   for(const u of s.latest){u.cell=[c[0]+offsets[u.slot][0],c[1]+offsets[u.slot][1]];u.target=[...u.cell]}
   await __seedFire();__hookPresentation();window.__calls=[];window.__healTime=0;areaHealPresentation.setSoundEnabled(false);
   document.querySelector('#skills-panel div[style]').textContent='OFFLINE / SYNTHETIC · 原资源群体治疗表现 · 无测试服请求';
  }''',dict(level=level,cost=cost))
  page.wait_for_load_state('networkidle')
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  page.locator('#area-heal-target').select_option('3');page.locator('#area-heal-select').click();page.locator('#area-heal-cancel').click()
  check('__calls.length===0 && areaHealPresentation.instances.length===0','lv%d normal cancellation creates no request or effect'%level)
  page.locator('#area-heal-select').click();page.locator('#area-heal-confirm').click()
  page.evaluate('''({level,cost})=>{
   const b=__calls[0].body,w=worldPreview.liveWorld,owner=w.player.entity_id;
   const rows=[0,1,2,3].map(kind=>{const pet=w.pets['0:'+kind];return {kind,id:owner,raw_result:1,value:1968,target:{kind,id:owner,generation:kind===3?0:pet.generation,resource:kind===3?0:pet.resource},hp_observed:true}});
   window.__visualReceipt={kind:'area_heal',skill:12,level,epoch:b.epoch,request_id:b.request_id,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost},status:'confirmed',mp_observed:true,area_observed:true,raw_result:1,results:rows};
   window.__protectedVisual=JSON.stringify([w.player,w.pets,w.inventory]);
   __fireEvent({type:'skill_operation',operation:__visualReceipt});__renderVisual();
  }''',dict(level=level,cost=cost))
  check('areaHealPresentation.instances.length===4 && areaHealPresentation.instances.reduce((n,i)=>n+i.effects.length,0)===5','lv%d four actual rows and one matching center'%level)
  check("__visualLog.filter(x=>x[0]===4).length===1 && __visualLog.findIndex(x=>x[0]===4)<__visualLog.findIndex(x=>x[0]==='body') && [0,1,2,3].every(kind=>__visualLog.findIndex(x=>x[0]==='body'&&x[1]===kind)<__visualLog.findIndex(x=>x[0]===1&&x[1]===kind))",'lv%d normal scene ground-before-bodies and per-body foreground order'%level)
  check('JSON.stringify([worldPreview.liveWorld.player,worldPreview.liveWorld.pets,worldPreview.liveWorld.inventory])===__protectedVisual','presentation does not write player, pet or inventory state')
  page.evaluate('''()=>{__healTime=400;worldPreview.advance(25);__fireEvent({type:'skill_operation',operation:__visualReceipt});__renderVisual()}''')
  check('areaHealPresentation.instances.length===4 && __calls.length===1','duplicate receipt cannot add actors, effects or sends')
  if not page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  page.locator('#world').screenshot(path=str(out/('area-heal-lv%d-400ms.png'%level)))
  page.evaluate('''()=>{const old=worldPreview.sim.pets[0];worldPreview.sim.pets[0]={...old,pos:{...old.pos}};worldPreview.render()}''')
  check('areaHealPresentation.instances.length===3','same-slot actor replacement releases only that effect')
  page.evaluate('''()=>{window.__released=areaHealPresentation;window.dispatchEvent(new Event('pagehide'));worldPreview.render()}''')
  check('areaHealPresentation===null && __released.destroyed && __released.instances.length===0 && __released.context===null','pagehide releases presentation and RAF cannot recreate it')
 r['normal_cancel_and_cast_cycles']=2

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t873-area-heal-visual-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py'),verify))
