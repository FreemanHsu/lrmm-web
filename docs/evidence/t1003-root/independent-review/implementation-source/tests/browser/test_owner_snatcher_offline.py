"""Normal-page snatcher selection with synthetic authoritative receipts only."""
import argparse
import json
import gzip
from offline_page import ROOT, run_page


HISTORY='docs/evidence/t990-observe01/report.json.gz'
SETUP=r'''async state=>{
 const live=worldPreview.live;window.__fireState=structuredClone(state);
 const s=__fireState,w=s.world;s.epoch=1725;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
 w.player.name='OFFLINE SNATCHER';w.player.stats[11]=130;w.player.hp=w.player.stats[10]=50;w.player.max_hp=w.player.stats[12]=60;w.skill_operation=null;w.combat.target=null;w.drops={};
 const c=s.latest.find(u=>u.slot===0).cell;
 w.entities={'4:23':{key:'4:23',kind:4,id:23,resource:1,entry_generation:900001,motion_revision:0,cell:[c[0]+1,c[1]],hp:100,max_hp:100,status:0,direction:0,budget:0,received_ms:performance.now()}};
 s.owner_snatcher_capability={skill:5,level:7,target:'monster',mp_cost:80,max_distance:8,duration_ms:0,cooldown_ms:4000};
 window.__seedSnatch=async()=>{w.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(structuredClone(s),live.generation);worldPreview.setPaused(true);gameplay.selected='4:23';gameplay.paint()};
 await __seedSnatch();window.__calls=[];window.__reads=0;
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__reads++;return Promise.resolve()};
 window.__receipt=(status='pending')=>{const b=__calls.at(-1).body;return {kind:'owner_snatcher',epoch:b.epoch,request_id:b.request_id,skill:5,level:7,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost:80,hp:50,max_hp:60},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:status==='confirmed',hp_observed:status==='confirmed',started_ms:123,...(status==='confirmed'?{raw_result:1,damage:123,hp_after:60}:{})}};
 window.__fireEvent=e=>live.event({...e,epoch:live.epoch,id:Math.max(live.lastId,ownerSnatcherUI.eventId||0)+1});
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 抢夺术 · 无实服请求';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('skills-panel').prepend(banner);
}'''

def verify(page,out,r):
    r.update(historical_state_replay=True,synthetic_monster_and_receipts=True,limits=['No actual skill damage, rejection, recovery or persistence proof.','Original snatcher trajectory, audio and Windows parity not implemented or tested here.'])
    state=next(x['state'] for x in json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))['steps'] if x['step']=='fresh_entry')
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    def panel():
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    page.evaluate(SETUP,state);page.wait_for_load_state('networkidle');panel()
    r['preflight']=page.evaluate("()=>({gate:ownerSnatcherUI.gate(),capability:ownerSnatcherUI.capability,profile:ownerSnatcherUI.getProfile(),skills:ownerSnatcherUI.world?.skills,ready:worldPreview.live.ready,bound:ownerSnatcherUI.bound(),motion:worldPreview.live.motion?.get(0)})")
    assert not r['preflight']['gate'],r['preflight']['gate']
    page.evaluate("()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,target:[e.cell[0]+1,e.cell[1]+1],motion_revision:1}})}")
    page.locator('#owner-snatcher-select').click()
    check('ownerSnatcherUI.preview?.targetMotionRevision===1','normal page permits current moving target candidate')
    page.evaluate("()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,motion_revision:2}})}")
    check('!ownerSnatcherUI.preview && __calls.length===0','same-value motion revision cancels unsent normal preview')
    page.locator('#owner-snatcher-select').click()
    check('ownerSnatcherUI.preview?.target.key==="4:23" && __calls.length===0','normal monster preview sends nothing')
    check('!!worldPreview.petHealGate() && !!worldPreview.selfEvasionGate()','snatcher preview blocks competing skill selection')
    check('!!worldPreview.fireballGate() && !!worldPreview.monsterStunGate() && !!worldPreview.ownerWeakenGate() && !!worldPreview.ownerBindGate()', 'preview blocks sibling target skills')
    check("()=>['/api/move','/api/move-actor','/api/attack','/api/skill/fireball','/api/skill/owner-weaken'].every(path=>{try{worldPreview.live.beforePost(path);return false}catch(e){return e.serverRejected===true}})&&__calls.length===0", 'preview blocks movement, ordinary attack and other skill POSTs')
    page.locator('#skills-toggle').click()
    check('!ownerSnatcherUI.busy && __calls.length===0','closing skills cancels unsent snatcher')
    panel();page.locator('#owner-snatcher-select').click();page.locator('#owner-snatcher-cancel').click()
    check('!ownerSnatcherUI.busy && __calls.length===0','normal cancel sends nothing')
    page.locator('#quickbar-source').select_option('skill:5:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click()
    page.locator('#quickbar-bind').blur();page.keyboard.press('F1')
    check('ownerSnatcherUI.preview?.target.key==="4:23" && __calls.length===0','normal F1 opens monster preview without submitting')
    page.locator('#owner-snatcher-cancel').click()
    page.locator('#owner-snatcher-select').click();page.locator('#owner-snatcher-confirm').click()
    r['submission']=page.evaluate("()=>({calls:__calls.map(x=>({path:x.path,body:x.body})),note:ownerSnatcherUI.note,gate:ownerSnatcherUI.gate()})")
    check('__calls.length===1 && __calls[0].path==="/api/skill/owner-snatcher" && __calls[0].body.expected.mp===130 && __calls[0].body.expected.target_motion_revision===2 && __calls[0].body.target.entry_generation===900001','one exact monster request')
    page.evaluate('''()=>{window.__pending=__receipt();__fireEvent({type:'skill_operation',operation:__pending});const e={...worldPreview.liveWorld.entities['4:23'],status:1,hp:0};__fireEvent({type:'entity',entity:e});__fireEvent({type:'vitals',actor_kind:3,index:11,value:50});__fireEvent({type:'vitals',actor_kind:3,index:10,value:60});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}''')
    check('ownerSnatcherUI.operation?.status==="confirmed" && !ownerSnatcherUI.busy && worldPreview.liveWorld.entities["4:23"].hp===0','death before matching success preserves confirmed receipt')
    page.evaluate('''async()=>{__calls[0].resolve(__pending);await Promise.resolve();await Promise.resolve()}''')
    check('ownerSnatcherUI.operation?.status==="confirmed" && __calls.length===1','late pending HTTP cannot replace confirmed SSE')
    page.evaluate('''()=>{__fireEvent({type:'skill_operation',operation:__confirmed});__fireEvent({type:'skill_operation',operation:__confirmed})}''')
    check('worldPreview.liveWorld.entities["4:23"].hp===0 && worldPreview.liveWorld.player.stats[11]===50 && __calls.length===1','duplicate receipt never deducts HP or MP or resends')
    page.locator('#skills-panel').screenshot(path=str(out/'owner-snatcher-confirmed-offline.png'))
    page.evaluate('''async()=>{__fireState.epoch++;__fireState.world.map_collision.epoch=__fireState.epoch;__fireState.world.skill_effects.epoch=__fireState.epoch;__fireState.world.skill_operation={...__confirmed,prior_session:true};await __seedSnatch()}''')
    check('__calls.length===1 && !ownerSnatcherUI.busy','new entry displays history without replay')
    page.evaluate('''()=>{worldPreview.liveWorld.entities['4:23'].cell[0]+=20;gameplay.paint()}''')
    check('document.getElementById("owner-snatcher-select").disabled','out-of-range target disabled')
    page.set_viewport_size({'width':430,'height':932});panel()
    page.locator('#skills-panel').screenshot(path=str(out/'snatcher-mobile-offline.png'))
    check('document.getElementById("owner-snatcher-status").textContent.length>0','mobile normal panel gives state feedback')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t995-snatcher-browser-',(__file__,HISTORY),verify))
