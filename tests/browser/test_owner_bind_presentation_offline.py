"""Normal page owner10 original three cosmetic variants; no game connection."""
import argparse,json
from offline_page import ROOT,run_page
from test_owner_weaken_presentation_offline import SETUP as WEAKEN,HISTORY
SETUP=WEAKEN.replace('1956','1958').replace('OWNER9','OWNER10').replace('owner_weaken','owner_bind').replace('ownerWeaken','ownerBind').replace('skill:9,level:1','skill:10,level:1').replace('虚弱术','束缚术')
def verify(page,out,r):
 r.update(synthetic_receipts=True,original_assets=True,variants=[],limits=['No game API or additional actual10 cast; actual06 separate.','Injected visual random values for deterministic variant coverage, not game random outcomes.','Original CRT seed sequence, target hurt action/species audio and Windows mixer not reproduced.','Audio factory verifies two requests, not audible mixing.'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 for variant in range(3):
  page.evaluate(SETUP,state);page.wait_for_load_state('networkidle')
  page.evaluate('''v=>{ownerBindPresentation.random15=()=>v;window.__sounds=[];ownerBindPresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a}}''',variant)
  page.locator('#sound-enabled').check()
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  page.locator('#owner-bind-select').click();page.locator('#owner-bind-confirm').click()
  page.evaluate("()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:140});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}")
  extra='ef06'+str(variant+1);r['variants'].append(extra)
  check(f'ownerBindPresentation.current?.selectedExtra==="{extra}" && ownerBindPresentation.current.effects.length===2 && ownerBindPresentation.casterPose()?.action===3 && !ownerWeakenPresentation.current','normal10 receipt chooses '+extra+' without9 playback')
  check('__sounds.length===2 && __sounds.every(s=>s.url==="owner-bind/0098.wav" && s.plays===1)','two original98 creation requests '+extra)
  page.locator('#skills-toggle').click();page.evaluate('worldPreview.advance(975)')
  check('ownerBindPresentation.current.tick===39 && ownerBindPresentation.current.effects[1].step===19 && !ownerBindPresentation.current.effects[1].spec.steps[19].visible && !ownerBindPresentation.casterPose()','extra hidden until1000ms; owner pose ended '+extra)
  page.evaluate('worldPreview.advance(25)');check('ownerBindPresentation.current.effects[1].step===20 && ownerBindPresentation.current.effects[1].spec.steps[20].visible','extra visible at1000ms '+extra)
  page.evaluate('worldPreview.advance(300)');page.locator('#world').screenshot(path=str(out/(extra+'-1300ms.png')))
  page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,hp:0,status:1,skill_observations:{epoch:worldPreview.live.epoch,target:{key:e.key,resource:e.resource,entry_generation:e.entry_generation},complete:false,active_skills:[],ended_skills:[10],sequence:10}}});__fireEvent({type:'skill_operation',operation:__confirmed});worldPreview.render()}''')
  check('ownerBindPresentation.current.tick===52 && __sounds.length===2 && worldPreview.liveWorld.entities["4:23"].hp===0','death/45/duplicate/render preserve phases and no additional sound '+extra)
  page.evaluate('worldPreview.advance(1050)');check('ownerBindPresentation.current.effects.every(e=>e.completed && e.step===0)','both layers complete2350ms '+extra)
  page.evaluate('worldPreview.advance(25)');check('ownerBindPresentation.current===null && __calls.length===1 && worldPreview.liveWorld.entities["4:23"].skill_observations.ended_skills[0]===10','cleanup preserves authority/no resend '+extra)
  page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,entry_generation:e.entry_generation+1}})}''');check('__sounds.every(s=>s.stopped) && ownerBindPresentation.soundStates.size===0','replacement clears sound without render '+extra)
  page.evaluate('''async()=>{__fireState.world.skill_operation=__confirmed;await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}''');check('!ownerBindPresentation.current && __sounds.length===2','snapshot terminal cannot replay '+extra)
 page.evaluate("window.dispatchEvent(new Event('pagehide'))");check('ownerBindPresentation.context===null && ownerBindPresentation.soundStates.size===0','pagehide clears bind context')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();raise SystemExit(run_page(a.output,'t958-bind-presentation-browser-',(__file__,HISTORY,'tests/browser/test_owner_weaken_presentation_offline.py','tests/browser/test_monster_stun_offline.py','tests/browser/test_fireball_offline.py'),verify))
