"""Normal-page stun selection/observation/recovery with synthetic events only."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP as FIRE_SETUP,HISTORY
SETUP=FIRE_SETUP.replace('1725','1742').replace('OFFLINE FIREBALL','OFFLINE STUN').replace('w.player.stats[11]=130','w.player.stats[11]=180').replace("s.fireball_capability={skill:8,level:5,target:'monster',mp_cost:65,max_distance:8,cooldown_ms:3500}","s.monster_stun_capability={skill:4,level:6,target:'monster',mp_cost:90,max_distance:8,cooldown_ms:6500,duration_ms:5500}").replace("kind:'fireball'","kind:'monster_stun'").replace('skill:8,level:5','skill:4,level:6').replace('cost:65','cost:90').replace("death_observed:status==='confirmed'","death_observed:false").replace('raw_result:1,damage:123','raw_result:1').replace('fireballUI.eventId','monsterStunUI.eventId').replace('火球术','昏迷术')

def verify(page,out,r):
    r.update(historical_state_replay=True,synthetic_monster_and_receipts=True,limits=['No actual cast, MP debit, 45 expiry or persistence proof.','No original stun visual implementation or Windows comparison.'])
    state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
    assert any(x['skill']==4 and x['level']==6 for x in state['world']['skills'])
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    def panel():
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    page.evaluate(SETUP,state);page.wait_for_load_state('networkidle');panel()
    check('document.getElementById("monster-stun-state").textContent.includes("未知")','new monster effect state explicitly unknown')
    page.locator('#monster-stun-select').click()
    check('monsterStunUI.preview?.target.key==="4:23" && __calls.length===0','normal selection sends no POST')
    check('!!worldPreview.fireballGate() && !!worldPreview.petHealGate() && !!worldPreview.selfEvasionGate()','stun preview blocks all competing skill choices')
    page.locator('#skills-toggle').click();check('!monsterStunUI.busy && __calls.length===0','close cancels unsent choice')
    panel();page.locator('#quickbar-source').select_option('skill:4:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click();page.locator('#quickbar-bind').blur();page.keyboard.press('F1')
    check('monsterStunUI.preview?.target.key==="4:23" && __calls.length===0','normal F1 chooses stun without submitting')
    page.locator('#monster-stun-cancel').click();check('!monsterStunUI.busy && __calls.length===0','cancel sends no POST')
    page.locator('#monster-stun-select').click();page.locator('#monster-stun-confirm').click()
    check('__calls.length===1 && __calls[0].path==="/api/skill/monster-stun" && __calls[0].body.expected.mp===180 && __calls[0].body.expected.skill===4 && __calls[0].body.target.entry_generation===900001','normal confirmation sends one exact intent')
    page.evaluate('''()=>{window.__pending=__receipt();__fireEvent({type:'skill_operation',operation:__pending});const e=worldPreview.liveWorld.entities['4:23'];window.__seen={epoch:worldPreview.live.epoch,target:{key:e.key,resource:e.resource,entry_generation:e.entry_generation},complete:false,active_skills:[4],ended_skills:[],sequence:10};__fireEvent({type:'entity',entity:{...e,skill_observations:__seen}})}''')
    check('document.getElementById("monster-stun-state").textContent.includes("活动") && monsterStunUI.operation.status==="pending" && worldPreview.liveWorld.player.stats[11]===180','projected monster activity precedes debit receipt without fabricating MP')
    page.evaluate('''()=>{__fireEvent({type:'vitals',actor_kind:3,index:11,value:90});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}''')
    check('monsterStunUI.operation.status==="confirmed" && !monsterStunUI.busy && document.getElementById("monster-stun-select").disabled','dual receipt confirmed; observed-active target cannot reselect')
    page.evaluate('''async()=>{__calls[0].resolve(__pending);await Promise.resolve();await Promise.resolve();__fireEvent({type:'skill_operation',operation:__confirmed})}''')
    check('monsterStunUI.operation.status==="confirmed" && __calls.length===1 && worldPreview.liveWorld.player.stats[11]===90 && worldPreview.liveWorld.entities["4:23"].hp===100','late HTTP and duplicate receipt never resend or damage')
    page.locator('#skills-panel').screenshot(path=str(out/'stun-active-offline.png'))
    page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,skill_observations:{...__seen,active_skills:[],ended_skills:[4],sequence:11}}})}''')
    check('document.getElementById("monster-stun-state").textContent.includes("结束") && !document.getElementById("monster-stun-select").disabled','only projected server end releases activity gate')
    page.evaluate('''async()=>{__fireState.epoch++;__fireState.world.map_collision.epoch=__fireState.epoch;__fireState.world.skill_effects.epoch=__fireState.epoch;__fireState.world.skill_operation={...__confirmed,prior_session:true};await __seedFire()}''')
    check('__calls.length===1 && !monsterStunUI.busy && document.getElementById("monster-stun-state").textContent.includes("未知")','new entry remains unknown and does not replay')
    page.set_viewport_size({'width':430,'height':932});panel();page.locator('#skills-panel').screenshot(path=str(out/'stun-mobile-offline.png'))
    check('document.getElementById("monster-stun-status").textContent.length>0','mobile normal panel shows current status')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t742-stun-browser-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py','tests/browser/test_fireball_live.py','tests/browser/live_owned_session.py','tests/browser/test_pet_heal_live.py'),verify))
