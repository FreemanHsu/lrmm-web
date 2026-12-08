"""Normal map renderer: original stun assets, synthetic receipt and controlled clock."""
import argparse,json
from offline_page import ROOT,run_page
from test_monster_stun_offline import SETUP,HISTORY

def verify(page,out,r):
 r.update(historical_state_replay=True,synthetic_receipt=True,original_generated_assets=True,limits=['No real game operation; T742 real results are separate historical evidence.','Controlled browser phases, not Windows timing parity.','Audio factory verifies requests, not audible playback.','Only level6 success assets; target373 hurt pose and resist visuals remain absent.'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 page.evaluate(SETUP.replace('resource:1,entry_generation','resource:373,entry_generation').replace('昏迷术 · 无实服请求','原昏迷表现 · 无实服请求'),state);page.wait_for_load_state('networkidle')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 page.evaluate('''()=>{window.__visualMs=0;monsterStunPresentation.now=()=>__visualMs;window.__sounds=[];monsterStunPresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};window.__order=[];const draw=monsterStunPresentation.draw.bind(monsterStunPresentation);monsterStunPresentation.draw=(pass,...args)=>{__order.push('pass'+pass);return draw(pass,...args)};const body=gameplay.drawEntity.bind(gameplay);gameplay.drawEntity=(e,p)=>{__order.push('body:'+e.key);return body(e,p)}}''')
 page.locator('#sound-enabled').check();page.locator('#skills-toggle').click();page.locator('#monster-stun-select').click();page.locator('#monster-stun-confirm').click()
 page.evaluate('''()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:90});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}''')
 check('!!monsterStunPresentation.pack && monsterStunPresentation.current?.target.resource===373 && monsterStunPresentation.casterPose()?.action===3','normal confirmed live event starts original effect and supported caster pose')
 check('__sounds.length===1 && __sounds[0].url==="stun/0092.wav" && __sounds[0].plays===1','only first creation sound starts at receipt')
 page.locator('#skills-toggle').click()
 tick='''async ms=>{__visualMs=ms;__order=[];await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))}'''
 page.evaluate(tick,200)
 check('__order.indexOf("body:4:23")<__order.indexOf("pass1") && !__order.includes("pass4")','attached original pass1 follows target body in normal map rendering')
 page.locator('#world').screenshot(path=str(out/'stun-ef170-200ms.png'))
 page.evaluate('''()=>{window.__actor=worldPreview.remoteActors.get('4:23').player;const e=worldPreview.liveWorld.entities['4:23'];window.__observation={epoch:worldPreview.live.epoch,target:{key:e.key,resource:e.resource,entry_generation:e.entry_generation},complete:false,active_skills:[],ended_skills:[4],sequence:10};__fireEvent({type:'entity',entity:{...e,direction:5,skill_observations:__observation}});__fireEvent({type:'skill_operation',operation:__confirmed})}''')
 page.evaluate(tick,1250)
 check('worldPreview.remoteActors.get("4:23").player===__actor && monsterStunPresentation.current.effects.length===1 && monsterStunPresentation.current.effects[0].completed && __sounds.length===1','same incarnation retains effect; projected server end and repeated render cannot create successor')
 # Advance through the normal simulation loop, never call component completion directly.
 def logical(ms):
  page.evaluate('ms=>{__visualMs=ms;worldPreview.setPaused(false)}',ms)
  page.wait_for_timeout(70)
  page.evaluate('worldPreview.setPaused(true)')
 logical(1250)
 check('monsterStunPresentation.current.effects.length===2 && monsterStunPresentation.current.effects[1].createdTick===50 && __sounds.length===2 && __sounds[1].url==="stun/0093.wav"','actual owner logic phase creates second effect and its one sound at completion')
 logical(1275)
 check('monsterStunPresentation.current.effects[0].removed && monsterStunPresentation.current.effects[1].step===0','next logical stage cleans first effect while second starts hidden')
 page.evaluate(tick,1975)
 check('monsterStunPresentation.current.effects[1].step===14 && !monsterStunPresentation.current.effects[1].pack.steps[14].visible','original second-effect hidden opening persists through step14')
 page.evaluate(tick,2000)
 check('monsterStunPresentation.current.effects[1].step===15 && monsterStunPresentation.current.effects[1].pack.steps[15].visible','second effect first visible at its original step15')
 page.locator('#world').screenshot(path=str(out/'stun-ef171-2000ms.png'))
 page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,skill_observations:{...__observation,active_skills:[4],ended_skills:[],sequence:11}}})}''')
 logical(5150);logical(5175)
 check('monsterStunPresentation.current===null && worldPreview.liveWorld.entities["4:23"].skill_observations.active_skills[0]===4 && __calls.length===1','finite animation completion never removes authoritative server activity or resends')
 page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,entry_generation:e.entry_generation+1}})}''');page.evaluate(tick,5200)
 check('__sounds.every(x=>x.stopped)','replacement releases old target audio')
 page.evaluate('''async()=>{__fireState.world.skill_operation=__confirmed;await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}''')
 check('!monsterStunPresentation.current && __sounds.length===2','snapshot terminal and duplicate result do not replay either effect')
 page.evaluate("window.dispatchEvent(new Event('pagehide'))")
 check('monsterStunPresentation.context===null && monsterStunPresentation.sounds.size===0','pagehide releases effect context and sounds')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t755-stun-presentation-browser-',(__file__,HISTORY,'tests/browser/test_monster_stun_offline.py','tests/browser/test_fireball_offline.py'),verify))
