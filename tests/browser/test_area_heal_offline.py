"""Normal area-heal controls and forest422 layer, synthetic state only."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP,HISTORY


def verify(page,out,r):
 r.update(synthetic_receipts=True,limits=['No real12 cast, healing, rejection or persistence proof.','422 original static pixel basis; no Windows or actual422 session claim.'])
 state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
 page.evaluate(SETUP,state)
 page.evaluate('''async()=>{
  const s=__fireState,w=s.world;s.area_heal_capability={skill:12,level:2,target:'own_area_center',mp_cost:100,max_distance:8,target_range:4,cooldown_ms:5000,duration_ms:0};
  w.skills=w.skills.filter(r=>r.skill!==12);w.skills.push({skill:12,level:2,allocated_sp:45});
  await __seedFire();document.querySelector('#skills-panel div[style]').textContent='OFFLINE / SYNTHETIC · 群体治疗与422附加层 · 无实服请求';
  __receipt=(status='pending')=>{const b=__calls.at(-1).body,yes=status==='confirmed';return {kind:'area_heal',epoch:b.epoch,request_id:b.request_id,skill:12,level:2,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost:100},status,mp_observed:yes,area_observed:yes,results:yes?[{kind:3,id:b.target.id,raw_result:1,value:900,target:{kind:3,id:b.target.id,generation:0,resource:0},hp_observed:true},{kind:0,id:b.target.id+1,raw_result:1,value:900,target:null,hp_observed:null}]:[],started_ms:123,...(yes?{raw_result:1}:{})}};
 }''')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 def panel():
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
 panel();page.locator('#area-heal-select').click()
 check('areaHealUI.preview?.target.kind===3&&__calls.length===0','normal self area preview sends no request')
 check('!!worldPreview.areaStunGate()&&!!worldPreview.fireballGate()&&!!worldPreview.petHealGate()&&!!worldPreview.storageGate()','new preview owns shared skills and economic gate')
 page.locator('#skills-toggle').click();check('!areaHealUI.busy&&__calls.length===0','folding cancels only unsent area preview')
 panel();page.locator('#quickbar-source').select_option('skill:12:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click();page.locator('#quickbar-bind').blur();page.keyboard.press('F1')
 check('!!areaHealUI.preview&&__calls.length===0','F1 selects area heal without sending')
 page.locator('#area-heal-cancel').click();check('!areaHealUI.busy&&__calls.length===0','explicit cancel sends nothing')
 page.locator('#area-heal-select').click();page.locator('#area-heal-confirm').click()
 check('__calls.length===1&&__calls[0].path==="/api/skill/area-heal"&&__calls[0].body.expected.skill===12&&__calls[0].body.expected.mp===130','one normal exact12 intent')
 page.evaluate('''()=>{window.__pendingHeal=__receipt();__fireEvent({type:'skill_operation',operation:__pendingHeal});__fireEvent({type:'vitals',actor_kind:3,index:11,value:30});window.__confirmedHeal=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmedHeal})}''')
 check('areaHealUI.operation?.status==="confirmed"&&!areaHealUI.busy&&worldPreview.liveWorld.player.stats[11]===30','confirmed receipt unlocks only after server-projected MP')
 text=page.locator('#area-heal-results').inner_text();assert '900' in text and 'HP' in text;r['checks'].append('actual list shows nominal values and own HP versus remote report')
 page.locator('#skills-panel').screenshot(path=str(out/'area-heal-results.png'))
 page.evaluate('''async()=>{__calls[0].resolve(__pendingHeal);await Promise.resolve();await Promise.resolve();__fireEvent({type:'skill_operation',operation:__confirmedHeal})}''')
 check('areaHealUI.operation.status==="confirmed"&&__calls.length===1&&worldPreview.liveWorld.player.stats[11]===30','late HTTP and duplicate receipt neither downgrade nor spend')
 page.evaluate('''async()=>{__fireState.epoch++;__fireState.world.map_collision.epoch=__fireState.epoch;__fireState.world.skill_effects.epoch=__fireState.epoch;__fireState.world.skill_operation={...__confirmedHeal,prior_session:true};await __seedFire()}''')
 check('__calls.length===1&&!areaHealUI.busy','new entry retains history without replay')
 page.set_viewport_size({'width':430,'height':932});panel();check('document.getElementById("area-heal-results").scrollWidth<=document.getElementById("area-heal-results").clientWidth','mobile result text wraps within panel');page.locator('#skills-panel').screenshot(path=str(out/'area-heal-mobile.png'))
 page.set_viewport_size({'width':1440,'height':1100});page.locator('#skills-toggle').click()
 # Renderer uses actual original pack; only entity placement and lifetime are synthetic.
 page.evaluate('''()=>{const w=worldPreview.liveWorld,e=w.entities['4:23'];w.skill_operation=null;w.entities={'4:23':{...e,resource:422}};gameplay.retainForest();worldPreview.render()}''')
 page.wait_for_function("gameplay.images['422'].complete&&gameplay.images['422'].naturalWidth>0")
 page.evaluate('worldPreview.render()')
 check('gameplay.forestLayer.instances.size===1','normal sprite creates original422 attachment at first draw')
 page.evaluate('''()=>{window.__forestFirst=[...gameplay.forestLayer.instances.keys()][0];window.__forestGeneration=gameplay.forestGeneration;window.__forestSteps=[];for(let i=0;i<12;i++){worldPreview.advance(25);__forestSteps.push(gameplay.forestLayer.instances.get(__forestFirst))}}''')
 check('__forestSteps.every((n,i)=>n===(i+1)%6)','scene clock advances two exact six-step cycles')
 page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,key:'4:24',id:24,entry_generation:900002,cell:[e.cell[0]+2,e.cell[1]]}});worldPreview.render();window.__forestSecond=[...gameplay.forestLayer.instances.keys()].find(k=>k!==__forestFirst)}''')
 check('gameplay.forestLayer.instances.size===2&&gameplay.forestLayer.instances.get(__forestSecond)===0','second actual sprite gets independent first phase')
 page.locator('canvas').first.screenshot(path=str(out/'forest422-attached.png'))
 page.evaluate('''()=>{gameplay.selected='4:23';gameplay.generation++;worldPreview.advance(25)}''')
 check('gameplay.forestGeneration===__forestGeneration&&gameplay.forestLayer.instances.has(__forestFirst)','selection revision cannot reset attachment clock')
 page.evaluate('''()=>{__fireEvent({type:'entity_removed',key:'4:23'});worldPreview.render()}''')
 check('!gameplay.forestLayer.instances.has(__forestFirst)&&gameplay.forestLayer.instances.has(__forestSecond)','authoritative removal clears only matching instance')
 page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:24'];__fireEvent({type:'entity',entity:{...e,entry_generation:e.entry_generation+1}});worldPreview.render()}''')
 check('gameplay.forestLayer.instances.size===1&&!gameplay.forestLayer.instances.has(__forestSecond)&&[...gameplay.forestLayer.instances.values()][0]===0','same key replacement gets fresh attachment generation')
 page.evaluate("window.dispatchEvent(new Event('pagehide'))")
 check('areaHealUI.world===null&&!areaHealUI.preview&&gameplay.forestLayer.instances.size===0','pagehide clears skill selection and attached instances')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t865-area-heal-browser-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py'),verify))
