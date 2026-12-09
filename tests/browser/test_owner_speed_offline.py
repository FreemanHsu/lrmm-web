"""Normal I/F1 owner28 flow with synthetic state only; all API blocked."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP as FIRE,HISTORY
SETUP=FIRE.replace('1725','1961').replace('OFFLINE FIREBALL','OFFLINE OWNER28').replace('w.player.stats[11]=130','w.player.stats[11]=100;w.skills=w.skills.filter(r=>r.skill!==28);w.skills.push({skill:28,level:LEVEL,allocated_sp:63})').replace("s.fireball_capability={skill:8,level:5,target:'monster',mp_cost:65,max_distance:8,cooldown_ms:3500}","s.self_effect_capabilities={profiles:[{skill:28,level:LEVEL,target:'self',mp_cost:COST,effect:13,cooldown_ms:COOLDOWN,duration_ms:DURATION}]}").replace("kind:'fireball'","kind:'self_effect'").replace('skill:8,level:5','skill:28,level:LEVEL').replace('target:structuredClone(b.target)',"target:'self'").replace('cost:65','cost:COST,effect:13').replace("death_observed:status==='confirmed'","effect_observed:status==='confirmed'").replace('raw_result:1,damage:123','raw_result:1').replace('fireballUI.eventId','selfEvasionUI.eventId').replace('火球术','速攻术')
def verify(page,out,r):
 r.update(synthetic_state=True,limits=['No game/API access, new28 cast, speed value or persistence claim.','UI state/receipt and nominal duration are separate; no original visual or natural expiry proof.'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 for level,cost,cd,duration in [(1,50,15000,240000),(2,60,20000,360000),(3,70,25000,480000)]:
  setup=SETUP.replace('LEVEL',str(level)).replace('COST',str(cost)).replace('COOLDOWN',str(cd)).replace('DURATION',str(duration))
  page.evaluate(setup,state);page.wait_for_load_state('networkidle')
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  page.locator('#self-evasion-choice').select_option('28:'+str(level))
  page.locator('#quickbar-source').select_option('skill:28:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click();page.locator('#quickbar-bind').blur();page.keyboard.press('F1')
  check(f'selfEvasionUI.preview?.profile.skill===28 && selfEvasionUI.preview.profile.level==={level} && __calls.length===0','F1 selects current28 level'+str(level)+' without sending')
  page.locator('#self-evasion-cancel').click();check('!selfEvasionUI.preview && __calls.length===0','cancel is zeroPOST level'+str(level))
  page.evaluate('''()=>{window.__effects=slots=>({epoch:worldPreview.live.epoch,kind:3,entity:worldPreview.liveWorld.player.entity_id,complete:true,effects:slots,known_absent:[]});__fireEvent({type:'skill_effects',state:__effects([{skill:99,effect:12}])})}''')
  check('document.getElementById("self-evasion-select").disabled && selfEvasionUI.gate().includes("冰封")','opposition slot12 occupied by any skill blocks level'+str(level))
  page.evaluate("__fireEvent({type:'skill_effects',state:__effects([])})")
  page.locator('#self-evasion-select').click();page.locator('#self-evasion-cast').click()
  check(f'__calls.length===1 && __calls[0].path==="/api/skill/self-effect" && __calls[0].body.expected.skill===28 && __calls[0].body.expected.level==={level} && __calls[0].body.expected.mp===100 && !Object.hasOwn(__calls[0].body,"target")','normal exact self request uses private server identity level'+str(level))
  page.evaluate(f'''()=>{{__fireEvent({{type:'skill_operation',operation:__receipt()}});__fireEvent({{type:'vitals',actor_kind:3,index:11,value:{100-cost}}});__fireEvent({{type:'skill_operation',operation:{{...__receipt(),mp_observed:true,success_observed:true,raw_result:1}}}})}}''')
  check('selfEvasionUI.operation.status==="pending" && selfEvasionUI.busy && !worldPreview.liveWorld.skill_effects.effects.some(e=>e.effect===13)','MP/reply without45 stays pending level'+str(level))
  page.evaluate("()=>{__fireEvent({type:'skill_effects',state:__effects([{skill:28,effect:13}])});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}")
  check('selfEvasionUI.operation.status==="confirmed" && !selfEvasionUI.busy && selfEvasionUI.effects.effects[0].effect===13 && document.getElementById("self-evasion-select").disabled','triple evidence confirms and active slot blocks duplicate level'+str(level))
  page.locator('#self-evasion-panel').screenshot(path=str(out/f'owner28-level{level}-active.png'))
  page.evaluate("async()=>{__fireEvent({type:'skill_effects',state:__effects([])});__calls[0].resolve(__receipt());await Promise.resolve();await Promise.resolve()}")
  check('selfEvasionUI.operation.status==="confirmed" && selfEvasionUI.effects.effects.length===0 && __calls.length===1','server end and lateHTTP do not reopen or resend level'+str(level))
  page.evaluate(f"async()=>{{__fireState.world.skill_operation={{...__confirmed,prior_session:true}};__fireState.world.player.stats[11]={100-cost};__fireState.world.skill_effects=__effects([]);await __seedFire()}}")
  check('__calls.length===1 && !selfEvasionUI.busy && selfEvasionUI.effects.effects.length===0','new snapshot displays history only level'+str(level))
 page.set_viewport_size(dict(width=430,height=932))
 if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
 page.locator('#self-evasion-panel').screenshot(path=str(out/'owner28-mobile.png'))
 check('document.getElementById("self-evasion-status").textContent.includes("8 分钟") && document.getElementById("self-evasion-status").textContent.includes("25 秒")','normal mobile shows nominal8min/shared25s without inferred speed')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();raise SystemExit(run_page(a.output,'t961-speed-browser-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py'),verify))
