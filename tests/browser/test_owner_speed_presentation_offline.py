"""Normal owner28lv3 original dual self particles; synthetic events, no game API."""
import argparse,json
from offline_page import ROOT,run_page
from test_owner_speed_offline import SETUP,HISTORY

def verify(page,out,report):
 report.update(synthetic_receipt=True,original_assets=True,limits=['No additional real28 cast; actual595 evidence remains separate.','Two audio requests checked, not audible Windows mixing.','No attack interval, natural server45end or other levels/type acceptance.'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 setup=SETUP.replace('LEVEL','3').replace('COST','70').replace('COOLDOWN','25000').replace('DURATION','480000')
 page.evaluate(setup,state);page.wait_for_load_state('networkidle')
 def check(js,label):assert page.evaluate(js),label;report['checks'].append(label)
 page.evaluate('''()=>{window.__sounds=[];ownerSpeedPresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};window.__order=[];const body=liveAvatar.draw.bind(liveAvatar);liveAvatar.draw=(...a)=>{__order.push('body');return body(...a)};const effect=ownerSpeedPresentation.drawAfterBody.bind(ownerSpeedPresentation);ownerSpeedPresentation.drawAfterBody=(...a)=>{__order.push('speed');return effect(...a)};window.__speedEffects=rows=>({epoch:worldPreview.live.epoch,kind:3,entity:worldPreview.liveWorld.player.entity_id,complete:true,effects:rows,known_absent:[]})}''')
 check('!!ownerSpeedPresentation.pack && !ownerSpeedPresentation.soundEnabled','original28 pack loads and sound defaults off')
 page.locator('#sound-enabled').check()
 if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
 page.locator('#self-evasion-choice').select_option('28:3');page.locator('#self-evasion-select').click();page.locator('#self-evasion-cast').click()
 page.evaluate("()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:30});__fireEvent({type:'skill_operation',operation:{...__receipt(),mp_observed:true,success_observed:true,raw_result:1}})}")
 check('!ownerSpeedPresentation.current && __sounds.length===0','missing45 gives zero original particles/sounds')
 page.evaluate("()=>{__fireEvent({type:'skill_effects',state:__speedEffects([{skill:28,effect:13}])});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}")
 check('ownerSpeedPresentation.current?.effects.length===2 && ownerSpeedPresentation.current.tick===0 && ownerSpeedPresentation.casterPose()?.action===3 && ownerSpeedPresentation.casterPose().direction===0','normal three-proof28 starts two original layers and type0 direction0 overlay')
 check('__sounds.length===2 && __sounds.every(a=>a.url==="owner-speed/0237.wav" && a.plays===1)','two distinct original237 creation sound requests')
 if page.locator('#skills-panel').is_visible():page.locator('#skills-toggle').click()
 page.evaluate('__order=[];worldPreview.render();worldPreview.render()')
 check('__order.indexOf("body")<__order.indexOf("speed") && ownerSpeedPresentation.current.tick===0','owner body precedes both effects; render advances no logic')
 page.evaluate('worldPreview.advance(600)');page.locator('#world').screenshot(path=str(out/'owner28-double-600ms.png'))
 check('ownerSpeedPresentation.current.tick===24 && ownerSpeedPresentation.current.effects.every(e=>e.step===12 && !e.completed)','original25ms phases reach frame12 at600ms')
 page.evaluate("()=>{__fireEvent({type:'skill_effects',state:__speedEffects([])});__fireEvent({type:'skill_operation',operation:__confirmed});worldPreview.render()}")
 check('!!ownerSpeedPresentation.current && __sounds.length===2 && worldPreview.liveWorld.skill_effects.effects.length===0','45end and duplicate do not erase finite particles or replay')
 page.evaluate('worldPreview.advance(150)')
 check('ownerSpeedPresentation.current.tick===30 && ownerSpeedPresentation.current.effects.every(e=>e.completed && e.step===0 && !e.removed) && !ownerSpeedPresentation.casterPose()','750ms resets both toframe0; pose ends independently')
 page.evaluate('worldPreview.advance(25)')
 check('!ownerSpeedPresentation.current && __calls.length===1 && worldPreview.liveWorld.skill_effects.effects.length===0','775ms removes finite particles without writing server state')
 page.evaluate("__fireEvent({type:'skill_operation',operation:{...__confirmed,request_id:'late-owner28-after-end'}})")
 check('!ownerSpeedPresentation.current && __sounds.length===2','ended current slot blocks late new terminal visual')
 page.evaluate('''async()=>{__fireState.world.skill_operation=__confirmed;__fireState.world.skill_effects=__speedEffects([{skill:28,effect:13}]);await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}''')
 check('!ownerSpeedPresentation.current && __sounds.length===2 && __sounds.every(a=>a.stopped)','new snapshot consumes terminal; reset stops old sound tail')
 page.evaluate("window.dispatchEvent(new Event('pagehide'))")
 check('ownerSpeedPresentation.context===null && ownerSpeedPresentation.soundStates.size===0','pagehide clears current binding and pending audio')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();raise SystemExit(run_page(a.output,'t967-speed-presentation-browser-',(__file__,HISTORY,'tests/browser/test_owner_speed_offline.py','tests/browser/test_fireball_offline.py'),verify))
