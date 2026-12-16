"""Normal-page original7lv1 visual acceptance; offline synthetic events only."""
from pathlib import Path
import argparse,gzip,json,sys
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tests/browser'))
from offline_page import run_page
from experience_controls import front,close
from test_owner_speed_offline import SETUP
HISTORY='docs/evidence/t1433-first-cast-partial01/report.json.gz'
def verify(page,out,report):
 report.update(synthetic_receipt=True,historical_preimage=True,original_assets=True,limits=['No new game cast or SQL; original874 result retained separately.','Audio requests only, no audible Windows comparison.','Finite visuals do not set authoritative effect lifetime or combat benefit.'])
 actual=json.loads(gzip.decompress((R/HISTORY).read_bytes()));state=actual['root_cast_receipt']['before']
 setup=SETUP.replace('OFFLINE OWNER28','OFFLINE OWNER7').replace('skill:28','skill:7').replace('r.skill!==28','r.skill!==7').replace('allocated_sp:63','allocated_sp:5').replace('effect:13','effect:5').replace('w.player.stats[11]=100','w.player.stats[11]=15').replace('速攻术','遮蔽术').replace('LEVEL','1').replace('COST','10').replace('COOLDOWN','3000').replace('DURATION','3300')
 page.evaluate(setup,state);page.wait_for_load_state('networkidle')
 def check(js,label):
  assert page.evaluate(js),label;report['checks'].append(label)
 page.evaluate('''()=>{window.__sounds=[];ownerShieldPresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};window.__effects=rows=>({epoch:worldPreview.live.epoch,kind:3,entity:worldPreview.liveWorld.player.entity_id,complete:true,effects:rows,known_absent:[]});window.__order=[];const body=liveAvatar.draw.bind(liveAvatar);liveAvatar.draw=(...args)=>{__order.push('body');return body(...args)};const effect=ownerShieldPresentation.drawAfterBody.bind(ownerShieldPresentation);ownerShieldPresentation.drawAfterBody=(...args)=>{__order.push('shield');return effect(...args)}}''')
 check('!!ownerShieldPresentation.pack && !ownerShieldPresentation.soundEnabled','original7 pack loaded; default muted')
 front(page,'system-panel');page.locator('#sound-enabled').check();close(page,'system-panel')
 front(page,'skills-panel')
 page.locator('#self-evasion-choice').select_option('7:1');page.locator('#self-evasion-select').click();page.locator('#self-evasion-cancel').click()
 check('__calls.length===0 && !ownerShieldPresentation.current && __sounds.length===0','normal preview/cancel has no cast or animation')
 page.locator('#self-evasion-select').click();page.locator('#self-evasion-cast').click()
 page.evaluate("()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:5});__fireEvent({type:'skill_operation',operation:{...__receipt(),mp_observed:true,success_observed:true,raw_result:1}})}")
 check('!ownerShieldPresentation.current && __sounds.length===0','MP and success without45 do not play')
 page.evaluate("()=>{__fireEvent({type:'skill_effects',state:__effects([{skill:7,effect:5}])});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}")
 check('!!ownerShieldPresentation.current && ownerShieldPresentation.casterPose()?.action===3 && ownerShieldPresentation.casterPose().direction===0','normal complete three-proof7 starts original action')
 check('__sounds.length===1 && __sounds[0].url==="owner-shield/0096.wav" && __sounds[0].plays===1','exact one original96 sound request')
 close(page,'skills-panel');page.evaluate('__order=[];worldPreview.render();worldPreview.render()')
 check('__order.indexOf("body")<__order.indexOf("shield") && ownerShieldPresentation.current.tick===0','original layer after owner body; renders do not advance')
 page.evaluate('worldPreview.advance(600)');page.locator('#world').screenshot(path=str(out/'shield7-original-600ms-offline.png'))
 check('ownerShieldPresentation.current.tick===24','600ms uses24 real simulation ticks')
 page.evaluate("()=>{__fireEvent({type:'skill_effects',state:__effects([])});__fireEvent({type:'skill_operation',operation:__confirmed})}")
 check('!!ownerShieldPresentation.current && __sounds.length===1 && worldPreview.liveWorld.skill_effects.effects.length===0','duplicate/end do not replay or terminate finite original visual')
 page.evaluate('worldPreview.advance(850)')
 check('ownerShieldPresentation.current?.tick===58 && !ownerShieldPresentation.casterPose()','1450ms original completion boundary; action already finished')
 page.evaluate('worldPreview.advance(25)')
 check('!ownerShieldPresentation.current && __calls.length===1','1475ms finite cleanup sends nothing')
 page.evaluate("async()=>{__fireState.world.skill_operation=__confirmed;__fireState.world.skill_effects=__effects([{skill:7,effect:5}]);await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}")
 check('!ownerShieldPresentation.current && __sounds.length===1','snapshot terminal never replays')
 page.evaluate("()=>{__fireEvent({type:'skill_operation',operation:{...__confirmed,request_id:'shield-death-check'}});__fireEvent({type:'vitals',actor_kind:3,index:10,value:0})}")
 check('!ownerShieldPresentation.current && ownerShieldPresentation.soundStates.size===0 && __sounds.every(a=>a.stopped)','authoritative death immediately clears animation and sound')
 page.evaluate("window.dispatchEvent(new Event('pagehide'))")
 check('ownerShieldPresentation.context===null && ownerShieldPresentation.soundStates.size===0','pagehide releases context and audio')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();raise SystemExit(run_page(a.output,'t1452-shield-browser-',('tests/browser/test_owner_shield_presentation_offline.py',HISTORY,'tests/browser/experience_controls.py','tests/browser/test_owner_speed_offline.py','tests/browser/test_fireball_offline.py'),verify))
