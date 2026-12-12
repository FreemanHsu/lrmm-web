"""Normal-page fireball selection with synthetic authoritative receipts only."""
import argparse
import json
from offline_page import ROOT, run_page
from test_fireball_live import PLAN
from experience_controls import front,close,SOURCE

HISTORY='docs/evidence/t716-pet-heal-actual02/report.json'
SETUP=r'''async state=>{
 const live=worldPreview.live;window.__fireState=structuredClone(state);
 const s=__fireState,w=s.world;s.epoch=1725;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
 w.player.name='OFFLINE FIREBALL';w.player.stats[11]=130;w.skill_operation=null;w.combat.target=null;w.drops={};
 const c=s.latest.find(u=>u.slot===0).cell;
 w.entities={'4:23':{key:'4:23',kind:4,id:23,resource:1,entry_generation:900001,cell:[c[0]+1,c[1]],hp:100,max_hp:100,status:0,direction:0,budget:0,received_ms:performance.now()}};
 s.fireball_capability={skill:8,level:5,target:'monster',mp_cost:65,max_distance:8,cooldown_ms:3500};
 window.__seedFire=async()=>{w.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(structuredClone(s),live.generation);worldPreview.setPaused(true);gameplay.selected='4:23';gameplay.paint()};
 await __seedFire();window.__calls=[];window.__reads=0;
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__reads++;return Promise.resolve()};
 window.__receipt=(status='pending')=>{const b=__calls.at(-1).body;return {kind:'fireball',epoch:b.epoch,request_id:b.request_id,skill:8,level:5,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost:65},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:status==='confirmed',started_ms:123,...(status==='confirmed'?{raw_result:1,damage:123}:{})}};
 window.__fireEvent=e=>live.event({...e,epoch:live.epoch,id:Math.max(live.lastId,fireballUI.eventId||0)+1});
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 火球术 · 无实服请求';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('skills-panel').prepend(banner);
}'''

def verify(page,out,r):
    r.update(historical_state_replay=True,synthetic_monster_and_receipts=True,limits=['No actual skill damage, rejection, recovery or persistence proof.','Original fireball trajectory, audio and Windows parity not implemented or tested here.'])
    state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    def panel():
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    page.evaluate(SETUP,state);page.wait_for_load_state('networkidle');panel()
    page.locator('#fireball-select').click()
    check('fireballUI.preview?.target.key==="4:23" && __calls.length===0','normal monster preview sends nothing')
    check('!!worldPreview.petHealGate() && !!worldPreview.selfEvasionGate()','fireball preview blocks competing skill selection')
    page.locator('#skills-toggle').click()
    check('!fireballUI.busy && __calls.length===0','closing skills cancels unsent fireball')
    panel();page.locator('#fireball-select').click();page.locator('#fireball-cancel').click()
    check('!fireballUI.busy && __calls.length===0','normal cancel sends nothing')
    page.locator('#skills-toggle').click()
    front(page,'system-panel')
    page.locator('#quickbar-source').select_option('skill:8:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click()
    close(page,'system-panel');page.locator('#world').focus();page.keyboard.press('F1')
    check('fireballUI.preview?.target.key==="4:23" && __calls.length===0','normal F1 opens monster preview without submitting')
    page.locator('#field-cast-cancel').click()
    check('!fireballUI.busy && __calls.length===0','field cancel sends nothing')
    # With no current selection the first click must be exclusively a spell
    # target attempt, even if a drop, empty ground or a new actor appears.
    point=page.evaluate('''()=>{
      gameplay.chooseMonster(null);gameplay.paint();
      const p=gameplay.pos('4:23'),c=worldPreview.camera;
      return [p.x-c.x,p.y-c.y-15];
    }''')
    def aim():
        page.locator('#world').focus()
        page.keyboard.press('F1')
        assert page.locator('#field-medicine').is_visible(),page.evaluate('[quickbarIntegration.ui.note,fireballUI.gate()]')
    aim()
    page.keyboard.press('Escape')
    check('!fireballUI.busy && __calls.length===0 && !document.querySelector(".aim-fireball")','Escape disarms before targeting')
    aim()
    page.mouse.click(391,218)
    check('!fireballUI.busy && __calls.length===0 && !combatApproachUI.intent','empty ground does not move')
    aim()
    page.mouse.move(*point);page.mouse.down()
    page.evaluate("gameplay.world.entities['4:23'].entry_generation++")
    page.mouse.up()
    check('!fireballUI.busy && __calls.length===0 && !combatApproachUI.intent','replacement at release cannot cast or pursue')
    page.evaluate("gameplay.world.entities['4:23'].entry_generation--")
    aim()
    page.evaluate('''()=>{gameplay.world.drops[3]={id:3,item:354,kind:0,count:1,generation:3,cell:gameplay.world.entities['4:23'].cell}}''')
    page.mouse.click(*point)
    check('!fireballUI.busy && __calls.length===0 && !combatApproachUI.intent','overlap cannot pick up or attack')
    page.evaluate("delete gameplay.world.drops[3]")
    aim()
    page.evaluate("gameplay.world.player.stats[11]--")
    page.mouse.click(*point)
    check('!fireballUI.busy && __calls.length===0 && !combatApproachUI.intent','MP change disarms instead of sending')
    page.evaluate("gameplay.world.player.stats[11]++")
    page.evaluate('''()=>{const m=gameplay.world.entities['4:23'];m.target=[m.cell[0]+1,m.cell[1]];m.motion_revision=9}''')
    aim()
    page.mouse.click(*point)
    check('fireballUI.preview?.movingTarget && fireballUI.preview.motion.target_motion_revision===9 && !__calls.length','moving monster preview has current revision')
    page.evaluate("gameplay.world.entities['4:23'].motion_revision++;fireballUI.paint()")
    check('!fireballUI.previewValid() && !__calls.length','new motion invalidates earlier preview')
    page.evaluate('''()=>{
      const m=gameplay.world.entities['4:23'];delete m.target;delete m.motion_revision;
      gameplay.chooseMonster(null);gameplay.paint();
    }''')
    aim()
    page.mouse.click(*point)
    check('fireballUI.preview?.target.key==="4:23" && __calls.length===0','skill first then unique monster opens preview only')
    page.locator('#field-cast-confirm').wait_for()
    check('document.getElementById("skills-panel").hidden && document.getElementById("field-cast-name").textContent.includes("65 MP")','preview visible with skills closed')
    page.screenshot(path=str(out/'field-fireball.png'))
    page.locator('#field-cast-confirm').click()
    check('document.getElementById("field-cast").hidden','submitted card cannot be clicked again')
    check('__calls.length===1 && __calls[0].path==="/api/skill/fireball" && __calls[0].body.expected.mp===130 && __calls[0].body.target.entry_generation===900001','one exact monster request')
    page.evaluate('''()=>{window.__pending=__receipt();__fireEvent({type:'skill_operation',operation:__pending});const e={...worldPreview.liveWorld.entities['4:23'],status:1,hp:0};__fireEvent({type:'entity',entity:e});__fireEvent({type:'vitals',actor_kind:3,index:11,value:65});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}''')
    check('fireballUI.operation?.status==="confirmed" && !fireballUI.busy && worldPreview.liveWorld.entities["4:23"].hp===0','death before matching success preserves confirmed receipt')
    page.evaluate('''async()=>{__calls[0].resolve(__pending);await Promise.resolve();await Promise.resolve()}''')
    check('fireballUI.operation?.status==="confirmed" && __calls.length===1','late pending HTTP cannot replace confirmed SSE')
    page.evaluate('''()=>{__fireEvent({type:'skill_operation',operation:__confirmed});__fireEvent({type:'skill_operation',operation:__confirmed})}''')
    check('worldPreview.liveWorld.entities["4:23"].hp===0 && worldPreview.liveWorld.player.stats[11]===65 && __calls.length===1','duplicate receipt never deducts HP or MP or resends')
    check('document.getElementById("field-log").textContent.includes("服务器伤害")','authoritative outcome on field')
    panel()
    page.locator('#skills-panel').screenshot(path=str(out/'fireball-confirmed-offline.png'))
    page.evaluate('''async()=>{__fireState.epoch++;__fireState.world.map_collision.epoch=__fireState.epoch;__fireState.world.skill_effects.epoch=__fireState.epoch;__fireState.world.skill_operation={...__confirmed,prior_session:true};await __seedFire()}''')
    check('__calls.length===1 && !fireballUI.busy','new entry displays history without replay')
    page.evaluate('''()=>{worldPreview.liveWorld.entities['4:23'].cell[0]+=20;gameplay.paint()}''')
    check('document.getElementById("fireball-select").disabled','out-of-range target disabled')
    page.set_viewport_size({'width':430,'height':932});panel()
    page.locator('#skills-panel').screenshot(path=str(out/'fireball-mobile-offline.png'))
    check('document.getElementById("fireball-status").textContent.length>0','mobile normal panel gives state feedback')
    page.evaluate('__seedFire()')
    goal=page.evaluate("()=>{const w=worldPreview,c=w.sim.player.cell;for(const [dx,dy] of [[3,0],[-3,0],[0,3],[0,-3]]){const g={x:c.x+dx,y:c.y+dy};if(w.nav.walkable(g)&&w.nav.find(c,g).status==='ok')return g}throw Error('No fixture route')}")
    plan=page.evaluate(PLAN,goal);assert plan and 1<=plan['steps']<=9
    page.evaluate('p=>worldPreview.command(p.request_goal,p.options)',plan)
    assert page.evaluate('__calls.at(-1).path')=='/api/move'
    assert page.evaluate('__calls.at(-1).body')==plan['body'];r['checks'].append('bounded live driver plan matches normal sparse-pet command body; no API access')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t725-fireball-browser-',(__file__,SOURCE,HISTORY,'tests/browser/test_fireball_live.py','tests/browser/live_owned_session.py','tests/browser/test_pet_heal_live.py'),verify))
