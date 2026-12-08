"""Normal-page own-pet healing; synthetic state/receipts, static-only Chrome."""
import argparse
import json
from pathlib import Path
from offline_page import ROOT, run_page

HISTORY='docs/evidence/t704-learning-playable-actual02/report.json'
SETUP=r'''async state=>{
 const live=worldPreview.live;window.__petState=structuredClone(state);
 const s=__petState,w=s.world;s.epoch=1714;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
 w.player.name='OFFLINE PET HEAL';w.player.stats[11]=140;w.player.stats[13]=200;
 w.skills.push({skill:6,level:5,allocated_sp:0});w.skill_operation=null;w.entities={};w.drops={};
 const pet=structuredClone(w.pets['1:0']);Object.assign(pet,{storage:0,slot:0,generation:7});w.pets={'0:0':pet};
 s.latest.push({...s.latest[0],slot:1,generation:7,motion_revision:0,cell:[104,106],target:[104,106]});
 s.pet_heal_capability={skill:6,level:5,target:'own_active_pet',mp_cost:70,max_distance:8,cooldown_ms:4000};
 window.__seedPet=async()=>{w.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(structuredClone(s),live.generation);worldPreview.setPaused(true)};
 await __seedPet();
 window.__calls=[];window.__reads=0;
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__reads++;return Promise.resolve()};
 window.__receipt=(status='pending')=>{const b=__calls.at(-1).body;return {kind:'pet_heal',epoch:b.epoch,request_id:b.request_id,skill:6,level:5,target:structuredClone(b.target),expected:{mp:b.expected.mp,hp:b.expected.hp,max_hp:b.expected.max_hp,cost:70},status,mp_observed:status==='confirmed',hp_observed:status==='confirmed',success_observed:status==='confirmed',started_ms:123,...(status==='confirmed'?{raw_result:1}:{})}};
 window.__emitPet=async op=>live.event({type:'skill_operation',epoch:live.epoch,id:Math.max(live.lastId,petHealUI.eventId)+1,operation:op});
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 宠物治愈 · 无实服请求';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('skills-panel').prepend(banner);
}'''

def verify(page,out,r):
    r.update(historical_state_replay=True,synthetic_pet_and_skill=True,limits=['Synthetic transport/receipts; no live healing or persistence proof.','No original target animation or Windows comparison.'])
    state=json.loads((ROOT/HISTORY).read_text())['steps'][-1]['state']
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    def open_panel():
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    page.evaluate(SETUP,state);page.wait_for_load_state('networkidle');open_panel()
    page.locator('#pet-heal-select').click()
    check('petHealUI.preview?.target.slot===0 && __calls.length===0','normal target preview sends nothing')
    check('!!worldPreview.selfEvasionGate() && !selfEvasionUI.select(2)','pet preview blocks competing skill preview')
    page.locator('#skills-toggle').click()
    check('!petHealUI.busy && __calls.length===0','closing skills cancels unsent target preview')
    open_panel();page.locator('#pet-heal-select').click();page.locator('#pet-heal-cancel').click()
    check('!petHealUI.busy && __calls.length===0','normal cancel sends nothing')
    page.locator('#pet-heal-select').click();page.locator('#pet-heal-confirm').click()
    check("__calls.length===1 && __calls[0].path==='/api/skill/heal-pet' && __calls[0].body.expected.mp===140 && __calls[0].body.target.generation===7 && Object.keys(__calls[0].body).sort().join(',')==='epoch,expected,request_id,target'",'normal confirm sends one exact public intent')
    check('gameplay.world.player.stats[11]===140 && petHealUI.busy','no predicted MP and pending remains locked')
    page.locator('#skills-toggle').click()
    check('petHealUI.busy && !petHealUI.preview','closing panel retains sent intent lock')
    check("(()=>{try{worldPreview.live.beforePost('/api/move');return false}catch(e){return e.serverRejected===true}})()",'pending target blocks competing movement before fetch')
    page.evaluate('__emitPet(__receipt())');page.evaluate('__calls[0].resolve({status:"pending"})');open_panel()
    check('petHealUI.busy && __reads===0','HTTP pending cannot confirm')
    page.evaluate('__emitPet(__receipt("confirmed"))')
    check("petHealUI.operation?.status==='confirmed' && !petHealUI.busy && __calls.length===1",'normal dispatcher accepts all three server proofs')
    page.locator('#skills-panel').screenshot(path=str(out/'pet-heal-confirmed-offline.png'))
    page.evaluate('__emitPet(__receipt())')
    check("petHealUI.operation.status==='confirmed'",'late pending cannot regress terminal receipt')
    page.evaluate('async()=>{__petState.world.skill_operation={...__receipt("unconfirmed"),prior_session:true};__petState.epoch++;__petState.world.map_collision.epoch++;__petState.world.skill_effects.epoch++;await __seedPet()}')
    check("!petHealUI.busy && !petHealUI.operation && petHealUI.previousOperation?.status==='unconfirmed' && __calls.length===1",'new entry displays history without replay or current ACK')
    open_panel();page.set_viewport_size({'width':390,'height':900});page.locator('#skills-panel').screenshot(path=str(out/'pet-heal-mobile-offline.png'))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    return run_page(a.output,'t714-pet-heal-browser-',[str(Path(__file__).relative_to(ROOT)),HISTORY],verify)
if __name__=='__main__':raise SystemExit(main())
