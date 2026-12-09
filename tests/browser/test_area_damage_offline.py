"""Normal skill13 player flow with explicitly synthetic receipts; no game API."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP,HISTORY


def verify(page,out,r):
 r.update(synthetic_receipts=True,limits=['No actual skill13 cast, random sample, MP cost or persistence proof.','No original13 effects/audio or Windows parity claim.'])
 state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
 page.evaluate(SETUP,state)
 page.evaluate('''async()=>{
  const s=__fireState,w=s.world;s.area_damage_capability={skill:13,level:2,target:'monster',mp_cost:100,max_distance:8,target_range:4,cooldown_ms:4500,duration_ms:0};
  w.skills=w.skills.filter(r=>r.skill!==13);w.skills.push({skill:13,level:2,allocated_sp:45});
  w.entities['4:24']={...w.entities['4:23'],id:24,key:'4:24',entry_generation:900002};
  await __seedFire();__receipt=(status='pending')=>{const b=__calls.at(-1).body;return {kind:'area_damage',epoch:b.epoch,request_id:b.request_id,skill:13,level:b.expected.level,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost:b.expected.level===1?70:100},status,mp_observed:status==='confirmed',area_observed:status==='confirmed',results:[],started_ms:123,...(status==='confirmed'?{raw_result:1}:status==='failed'?{raw_result:0,failure_reason:'random_failure'}:{})}};
  document.querySelector('#skills-panel>div').textContent='OFFLINE / SYNTHETIC · 爆裂火焰 · 无实服请求';
 }''')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 def panel():
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
 panel();page.locator('#area-damage-select').click()
 check('areaDamageUI.preview?.target.key==="4:23"&&__calls.length===0','normal skill13 preview sends no request')
 check('!!worldPreview.fireballGate()&&!!worldPreview.areaStunGate()&&!!worldPreview.areaHealGate()&&!!worldPreview.storageGate()','area damage preview owns sibling skills and economic gate')
 page.locator('#skills-toggle').click();check('!areaDamageUI.busy&&__calls.length===0','folding cancels only unsent damage preview')
 panel();page.locator('#quickbar-source').select_option('skill:13:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click();page.locator('#quickbar-bind').blur();page.keyboard.press('F1')
 check('!!areaDamageUI.preview&&__calls.length===0','F1 selects current13 without sending')
 page.locator('#area-damage-cancel').click();check('!areaDamageUI.busy&&__calls.length===0','explicit damage cancel sends nothing')
 page.locator('#area-damage-select').click();page.locator('#area-damage-confirm').click()
 check('__calls.length===1&&__calls[0].path==="/api/skill/area-damage"&&__calls[0].body.expected.skill===13&&__calls[0].body.expected.mp===130','one exact13 intent uses guarded endpoint')
 page.evaluate('''()=>{__fireEvent({type:'skill_operation',operation:__receipt()});window.__failure=__receipt('failed');__fireEvent({type:'skill_operation',operation:__failure})}''')
 check('areaDamageUI.operation?.status==="failed"&&!areaDamageUI.busy&&__reads===0&&worldPreview.liveWorld.player.stats[11]===130&&worldPreview.liveWorld.entities["4:23"].hp===100','known random failure releases flight without refresh or invented costs')
 text=page.locator('#area-damage-status').inner_text();assert '失败' in text and '冷却' in text;r['checks'].append('normal failed feedback distinguishes no MP spend and retained cooldown')
 page.locator('#skills-panel').screenshot(path=str(out/'area-damage-failed.png'))
 page.evaluate('''async()=>{__calls[0].resolve(__receipt());await Promise.resolve();await Promise.resolve();__fireEvent({type:'skill_operation',operation:__failure})}''')
 check('areaDamageUI.operation.status==="failed"&&__reads===0&&__calls.length===1','late HTTP and duplicate failed receipt cannot recover or resend')
 # Independent synthetic next cast: explicit user action, not an automated retry.
 page.locator('#area-damage-select').click();page.locator('#area-damage-confirm').click()
 page.evaluate('''()=>{
  __fireEvent({type:'skill_operation',operation:__receipt()});
  const w=worldPreview.liveWorld,e=w.entities['4:23'],identity=m=>({key:m.key,resource:m.resource,entry_generation:m.entry_generation});
  __fireEvent({type:'entity',entity:{...e,status:1,hp:0}});__fireEvent({type:'vitals',actor_kind:3,index:11,value:30});
  window.__damageConfirmed={...__receipt('confirmed'),results:[{kind:4,id:23,raw_result:1,value:123,target:identity(e),death_observed:true,damage_applied:true},{kind:4,id:24,raw_result:14,value:0,target:identity(w.entities['4:24']),death_observed:false,damage_applied:false},{kind:4,id:25,raw_result:1,value:8,target:null,death_observed:false,damage_applied:false}]};
  __fireEvent({type:'skill_operation',operation:__damageConfirmed});
 }''')
 check('areaDamageUI.operation?.status==="confirmed"&&!areaDamageUI.busy&&__calls.length===2','death-before95 confirmed result releases normal UI')
 text=page.locator('#area-damage-results').inner_text();assert all(x in text for x in ('123','抵挡','未归属'));r['checks'].append('normal ordered actual rows distinguish damage, resistance and unbound target')
 page.locator('#skills-panel').screenshot(path=str(out/'area-damage-results.png'))
 page.evaluate('''async()=>{__calls[1].resolve(__receipt());await Promise.resolve();await Promise.resolve();__fireEvent({type:'skill_operation',operation:__damageConfirmed})}''')
 check('areaDamageUI.operation.status==="confirmed"&&__calls.length===2&&worldPreview.liveWorld.player.stats[11]===30&&worldPreview.liveWorld.entities["4:23"].hp===0&&worldPreview.liveWorld.entities["4:24"].hp===100','duplicate receipt never mutates authoritative HP or MP')
 page.evaluate('''async()=>{__fireState.epoch++;__fireState.world.map_collision.epoch=__fireState.epoch;__fireState.world.skill_effects.epoch=__fireState.epoch;__fireState.world.skill_operation={...__damageConfirmed,prior_session:true};await __seedFire()}''')
 check('__calls.length===2&&!areaDamageUI.busy','new entry displays history without replay')
 page.evaluate('''async()=>{__fireState.epoch++;__fireState.world.map_collision.epoch=__fireState.epoch;__fireState.world.skill_effects.epoch=__fireState.epoch;__fireState.world.skill_operation=null;__fireState.area_damage_capability={...__fireState.area_damage_capability,level:1,mp_cost:70,cooldown_ms:6000};__fireState.world.skills.find(r=>r.skill===13).level=1;await __seedFire()}''')
 panel();page.locator('#area-damage-select').click()
 check('areaDamageUI.preview?.level===1&&areaDamageUI.preview?.cost===70&&document.getElementById("area-damage-title").textContent.includes("1级")','fresh learned level1 selects its exact configuration and title')
 page.set_viewport_size({'width':430,'height':932});page.locator('#skills-panel').screenshot(path=str(out/'area-damage-mobile.png'))
 page.evaluate("window.dispatchEvent(new Event('pagehide'))")
 check('areaDamageUI.world===null&&!areaDamageUI.preview','pagehide releases unsent skill13 state')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t880-area-damage-browser-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py'),verify))
