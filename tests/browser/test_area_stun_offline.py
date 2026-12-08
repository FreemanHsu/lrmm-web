"""Normal area-stun player entry with synthetic receipts; no game connection."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP,HISTORY


def verify(page,out,r):
 r.update(synthetic_receipts=True,limits=['No real 95, MP consumption, effect expiry or recovery proof.','No original area stun animation or Windows parity claim.'])
 state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
 page.evaluate(SETUP,state)
 page.evaluate('''async()=>{
  const s=__fireState,w=s.world;s.area_stun_capability={skill:11,level:1,target:'monster',mp_cost:110,max_distance:4,target_range:4,cooldown_ms:6000,duration_ms:4500};
  w.skills=w.skills.filter(r=>r.skill!==11);w.skills.push({skill:11,level:1,allocated_sp:20});
  w.entities['4:24']={...w.entities['4:23'],id:24,key:'4:24',entry_generation:900002};
  await __seedFire();__receipt=(status='pending')=>{const b=__calls.at(-1).body;return {kind:'area_stun',epoch:b.epoch,request_id:b.request_id,skill:11,level:1,target:structuredClone(b.target),expected:{mp:130,cost:110},status,mp_observed:status==='confirmed',area_observed:status==='confirmed',results:[],started_ms:123,...(status==='confirmed'?{raw_result:1}:{})}};
 }''')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 def panel():
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
 panel();page.locator('#area-stun-select').click()
 check('areaStunUI.preview?.target.key==="4:23"&&__calls.length===0','normal area preview sends no request')
 check('!!worldPreview.fireballGate()&&!!worldPreview.monsterStunGate()&&!!worldPreview.petHealGate()&&!!worldPreview.storageGate()','area preview owns sibling skills and economic gate')
 page.locator('#skills-toggle').click();check('!areaStunUI.busy&&__calls.length===0','folding cancels only unsent area preview')
 panel();page.locator('#quickbar-source').select_option('skill:11:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click();page.locator('#quickbar-bind').blur();page.keyboard.press('F1')
 check('!!areaStunUI.preview&&__calls.length===0','F1 selects current group skill without sending')
 page.locator('#area-stun-cancel').click();check('!areaStunUI.busy&&__calls.length===0','explicit area cancel sends nothing')
 page.locator('#area-stun-select').click();page.locator('#area-stun-confirm').click()
 check('__calls.length===1&&__calls[0].path==="/api/skill/area-stun"&&__calls[0].body.expected.skill===11&&__calls[0].body.expected.mp===130','one exact area intent uses normal guarded endpoint')
 page.evaluate('''()=>{
  __fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:20});
  const w=worldPreview.liveWorld,e=w.entities['4:23'],identity=m=>({key:m.key,resource:m.resource,entry_generation:m.entry_generation});
  window.__areaConfirmed={...__receipt('confirmed'),results:[{kind:4,id:23,raw_result:1,target:identity(e)},{kind:4,id:24,raw_result:14,target:identity(w.entities['4:24'])},{kind:4,id:25,raw_result:1,target:null}]};
  window.__areaActor=worldPreview.remoteActors.get(e.key).player;
  __fireEvent({type:'entity',entity:{...e,area_skill_observations:{epoch:worldPreview.live.epoch,target:identity(e),complete:false,reported_success:true,end_observed:false,sequence:9}}});
  __fireEvent({type:'skill_operation',operation:__areaConfirmed});
 }''')
 check('areaStunUI.operation?.status==="confirmed"&&!areaStunUI.busy&&worldPreview.remoteActors.get("4:23").player===__areaActor','confirmed receipt and report-only entity event preserve actor identity')
 text=page.locator('#area-stun-results').inner_text();assert all(x in text for x in ('成功指示','抵挡','未归属'));r['checks'].append('normal ordered per-target results distinguish success, resistance and unresolved identity')
 page.locator('#skills-panel').screenshot(path=str(out/'area-stun-results.png'))
 page.evaluate('''async()=>{__calls[0].resolve(__receipt());await Promise.resolve();await Promise.resolve();__fireEvent({type:'skill_operation',operation:__areaConfirmed})}''')
 check('areaStunUI.operation.status==="confirmed"&&__calls.length===1&&worldPreview.liveWorld.player.stats[11]===20&&worldPreview.liveWorld.entities["4:23"].hp===100','late HTTP and duplicate receipt cannot debit, damage or send')
 page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,area_skill_observations:{...e.area_skill_observations,reported_success:false,end_observed:true,sequence:10}}})}''')
 check('document.getElementById("area-stun-state").textContent.includes("已观察群体昏迷结束")','explicit projected server end appears separately from receipt')
 page.evaluate('''async()=>{__fireState.epoch++;__fireState.world.map_collision.epoch=__fireState.epoch;__fireState.world.skill_effects.epoch=__fireState.epoch;__fireState.world.skill_operation={...__areaConfirmed,prior_session:true};await __seedFire()}''')
 check('__calls.length===1&&!areaStunUI.busy&&document.getElementById("area-stun-state").textContent.includes("未知")','new entry shows current unknown state and never replays old group cast')
 page.set_viewport_size({'width':430,'height':932});panel();page.locator('#skills-panel').screenshot(path=str(out/'area-stun-mobile.png'))
 page.evaluate("window.dispatchEvent(new Event('pagehide'))")
 check('areaStunUI.world===null&&!areaStunUI.preview','pagehide clears unsent area state')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t774-area-stun-browser-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py'),verify))
