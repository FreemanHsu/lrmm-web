"""Normal page original owner9lv1 rendering, isolated synthetic events only."""
import argparse,json
from offline_page import ROOT,run_page
from test_monster_stun_offline import SETUP as STUN,HISTORY
SETUP=STUN.replace('c[0]+1','c[0]+4').replace('1742','1956').replace('OFFLINE STUN','OFFLINE OWNER9').replace('monster_stun_capability','owner_weaken_capability').replace("kind:'monster_stun'","kind:'owner_weaken'").replace('skill:4,level:6','skill:9,level:1').replace('mp_cost:90','mp_cost:40').replace('cooldown_ms:6500','cooldown_ms:6000').replace('cost:90','cost:40').replace('monsterStunUI.eventId','ownerWeakenUI.eventId').replace('昏迷术','虚弱术').replace('w.skill_operation=null','w.skills.push({skill:9,level:1,allocated_sp:5});w.skill_operation=null')
def verify(page,out,r):
 r.update(synthetic_receipt=True,original_assets=True,limits=['No game API or new actual cast; historical actual07 remains separate.','No target action2/species sound148, other levels, resist14 or Windows timing parity.','Audio factory checks requests, not audible output.'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 page.evaluate(SETUP,state);page.wait_for_load_state('networkidle')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 page.evaluate('''()=>{window.__sounds=[];ownerWeakenPresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};window.__order=[];const effect=ownerWeakenPresentation.drawTarget.bind(ownerWeakenPresentation);ownerWeakenPresentation.drawTarget=(...a)=>{__order.push('effect');return effect(...a)};const body=gameplay.drawEntity.bind(gameplay);gameplay.drawEntity=(e,p)=>{__order.push('body:'+e.key);return body(e,p)}}''')
 page.locator('#sound-enabled').check();page.locator('#skills-toggle').click();page.locator('#owner-weaken-select').click();page.locator('#owner-weaken-confirm').click()
 page.evaluate("()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:140});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}")
 check('!!ownerWeakenPresentation.pack && ownerWeakenPresentation.current?.effects.length===2 && ownerWeakenPresentation.casterPose()?.action===3','normal confirmed9 starts simultaneous original layers and type0 pose')
 check('__sounds.length===1 && __sounds[0].url==="owner-weaken/0097.wav" && __sounds[0].plays===1','one original creation sound97 request')
 page.locator('#skills-toggle').click();page.evaluate('__order=[];worldPreview.render()')
 check('__order.indexOf("body:4:23")<__order.indexOf("effect") && ownerWeakenPresentation.current.tick===0','normal target body precedes effect; render advances zero phases')
 page.evaluate('worldPreview.advance(500)');page.locator('#world').screenshot(path=str(out/'owner9-both-500ms.png'))
 check('ownerWeakenPresentation.current.tick===20 && ownerWeakenPresentation.current.effects[1].step===10 && ownerWeakenPresentation.current.effects[1].spec.steps[10].visible','normal25ms loop makes second layer visible at500ms')
 page.evaluate('worldPreview.advance(250)');check('ownerWeakenPresentation.casterPose()===null','original type0 pose ends at750ms')
 page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,hp:0,status:1,skill_observations:{epoch:worldPreview.live.epoch,target:{key:e.key,resource:e.resource,entry_generation:e.entry_generation},complete:false,active_skills:[],ended_skills:[9],sequence:10}}});__fireEvent({type:'skill_operation',operation:__confirmed});worldPreview.render()}''')
 check('!!ownerWeakenPresentation.current && __sounds.length===1 && worldPreview.liveWorld.entities["4:23"].hp===0','target death and45 projection preserve particles, duplicate receipt cannot restart')
 page.evaluate('worldPreview.advance(250)');page.locator('#world').screenshot(path=str(out/'owner9-both-1000ms.png'))
 page.evaluate('worldPreview.advance(850)');check('ownerWeakenPresentation.current.effects[1].completed && !ownerWeakenPresentation.current.effects[0].completed','second layer completes1850ms independently')
 page.evaluate('worldPreview.advance(200)');check('ownerWeakenPresentation.current.effects[0].completed && ownerWeakenPresentation.current.effects[1].removed','first layer completes2050ms')
 page.evaluate('worldPreview.advance(25)');check('ownerWeakenPresentation.current===null && __calls.length===1 && worldPreview.liveWorld.entities["4:23"].skill_observations.ended_skills[0]===9','cleanup never changes authoritative skill state or sends again')
 page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,entry_generation:e.entry_generation+1}})}''');check('__sounds.every(s=>s.stopped) && ownerWeakenPresentation.soundStates.size===0','target replacement immediately stops natural audio tail without render')
 page.evaluate('''async()=>{__fireState.world.skill_operation=__confirmed;await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}''');check('!ownerWeakenPresentation.current && __sounds.length===1','snapshot terminal and duplicate do not replay')
 page.evaluate("window.dispatchEvent(new Event('pagehide'))");check('ownerWeakenPresentation.context===null && ownerWeakenPresentation.soundStates.size===0','pagehide clears context and audio')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();raise SystemExit(run_page(a.output,'t956-owner9-browser-',(__file__,HISTORY,'tests/browser/test_monster_stun_offline.py','tests/browser/test_fireball_offline.py'),verify))
