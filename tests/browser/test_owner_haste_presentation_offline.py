"""Normal owner29lv2 original dual self particles; synthetic events, no game API."""
import argparse,json
from offline_page import ROOT,run_page
from test_owner_haste_offline import SETUP,HISTORY

def verify(page,out,report):
 report.update(synthetic_receipt=True,original_assets=True,limits=['No additional real29 cast; No real29 evidence yet.','Two audio requests checked, not audible Windows mixing.','No movement speed formula, natural server45end or other levels/type acceptance.'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 setup=SETUP.replace('LEVEL','2').replace('COST','70').replace('COOLDOWN','25000').replace('DURATION','480000')
 page.evaluate(setup,state);page.wait_for_load_state('networkidle')
 def check(js,label):assert page.evaluate(js),label;report['checks'].append(label)
 page.evaluate('''()=>{window.__sounds=[];ownerHastePresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};window.__order=[];const body=liveAvatar.draw.bind(liveAvatar);liveAvatar.draw=(...a)=>{__order.push('body');return body(...a)};const effect=ownerHastePresentation.drawAfterBody.bind(ownerHastePresentation);ownerHastePresentation.drawAfterBody=(...a)=>{__order.push('haste');return effect(...a)};window.__hasteEffects=rows=>({epoch:worldPreview.live.epoch,kind:3,entity:worldPreview.liveWorld.player.entity_id,complete:true,effects:rows,known_absent:[]})}''')
 check('!!ownerHastePresentation.pack && !ownerHastePresentation.soundEnabled','original29 pack loads and sound defaults off')
 page.locator('#sound-enabled').check()
 if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
 page.locator('#self-evasion-choice').select_option('29:2');page.locator('#self-evasion-select').click();page.locator('#self-evasion-cast').click()
 page.evaluate("()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:30});__fireEvent({type:'skill_operation',operation:{...__receipt(),mp_observed:true,success_observed:true,raw_result:1}})}")
 check('!ownerHastePresentation.current && __sounds.length===0','missing45 gives zero original particles/sounds')
 page.evaluate("()=>{__fireEvent({type:'skill_effects',state:__hasteEffects([{skill:29,effect:14}])});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}")
 check('ownerHastePresentation.current?.effects.length===2 && ownerHastePresentation.current.tick===0 && ownerHastePresentation.casterPose()?.action===3 && ownerHastePresentation.casterPose().direction===0','normal three-proof29 starts two original layers and type0 direction0 overlay')
 check('__sounds.length===2 && __sounds.every(a=>a.url==="owner-haste/0238.wav" && a.plays===1)','two distinct original238 creation sound requests')
 if page.locator('#skills-panel').is_visible():page.locator('#skills-toggle').click()
 page.evaluate('__order=[];worldPreview.render();worldPreview.render()')
 check('__order.indexOf("body")<__order.indexOf("haste") && ownerHastePresentation.current.tick===0','owner body precedes both effects; render advances no logic')
 page.evaluate('worldPreview.advance(600)');page.locator('#world').screenshot(path=str(out/'owner29-double-600ms.png'))
 check('ownerHastePresentation.current.tick===24 && ownerHastePresentation.current.effects.every(e=>e.step===12 && !e.completed)','original25ms phases reach frame12 at600ms')
 page.evaluate("()=>{__fireEvent({type:'skill_effects',state:__hasteEffects([])});__fireEvent({type:'skill_operation',operation:__confirmed});worldPreview.render()}")
 check('!!ownerHastePresentation.current && __sounds.length===2 && worldPreview.liveWorld.skill_effects.effects.length===0','45end and duplicate do not erase finite particles or replay')
 page.evaluate('worldPreview.advance(150)')
 check('ownerHastePresentation.current.tick===30 && ownerHastePresentation.current.effects.every(e=>!e.completed && e.step===15) && !ownerHastePresentation.casterPose()','750ms pose ends while both haste particles continue')
 page.evaluate('worldPreview.advance(900)')
 check('ownerHastePresentation.current.tick===66 && ownerHastePresentation.current.effects.every(e=>e.completed && e.step===0 && !e.removed)','1650ms resets both particles toframe0 and completes')
 page.evaluate('worldPreview.advance(25)')
 check('!ownerHastePresentation.current && __calls.length===1 && worldPreview.liveWorld.skill_effects.effects.length===0','1675ms removes finite particles without writing server state')
 page.evaluate("__fireEvent({type:'skill_operation',operation:{...__confirmed,request_id:'late-owner29-after-end'}})")
 check('!ownerHastePresentation.current && __sounds.length===2','ended current slot blocks late new terminal visual')
 page.evaluate('''async()=>{__fireState.world.skill_operation=__confirmed;__fireState.world.skill_effects=__hasteEffects([{skill:29,effect:14}]);await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}''')
 check('!ownerHastePresentation.current && __sounds.length===2 && __sounds.every(a=>a.stopped)','new snapshot consumes terminal; reset stops old sound tail')
 page.evaluate("window.dispatchEvent(new Event('pagehide'))")
 check('ownerHastePresentation.context===null && ownerHastePresentation.soundStates.size===0','pagehide clears current binding and pending audio')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();raise SystemExit(run_page(a.output,'t978-haste-presentation-browser-',(__file__,HISTORY,'tests/browser/test_owner_haste_offline.py','tests/browser/test_fireball_offline.py'),verify))
