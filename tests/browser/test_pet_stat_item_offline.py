"""Normal-page pet medicine wiring with explicit synthetic authority only."""
import argparse,json,sys
from pathlib import Path
from offline_page import ROOT,run_page
sys.path.insert(0,str(ROOT/'gateway'))
from pet_stat_session import capabilities
CAPABILITIES=capabilities()
from stat_item_session import capabilities as character_capabilities
CHARACTER_CAPABILITIES=character_capabilities()
HISTORY='docs/evidence/t742-stun-actual02/report.json'
SETUP=r'''async s=>{
 const live=worldPreview.live;window.__petItemState=structuredClone(s);
 const delayed=!!s.__delayed;window.__expectedHP=delayed?160:200;
 const w=__petItemState.world;__petItemState.epoch=1747;w.map_collision.epoch=1747;w.skill_effects.epoch=1747;
 w.player.name='OFFLINE PET MEDICINE';w.skill_operation=null;w.inventory_operation=null;w.inventory_previous=null;w.entities={};w.drops={};w.combat.target=null;
 w.inventory.pocket[18]={slot:18,item:delayed?4368:3704,count:3,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 if(delayed)w.consumable_delay_state={profile_id:'same-item-client-delay-v1',epoch:1747,blocked_ms:0,capacity_remaining_ms:0,remaining_ms:{}};
 const p=w.pets['0:0'];p.hp=100;p.max_hp=200;p.stats[10]=100;p.stats[12]=200;p.variant=0;delete p.status;
 window.__seedItem=async()=>{const s=structuredClone(__petItemState);s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(s,live.generation);worldPreview.setPaused(true)};
 await __seedItem();window.__calls=[];window.__reads=0;
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__reads++;return Promise.resolve()};
 window.__itemEvent=e=>live.event({...e,epoch:live.epoch,id:Math.max(live.lastId,petStatItemUI.eventId||0)+1});
 window.__itemReceipt=(status='pending',source=false,stat=false)=>{const b=__calls.at(-1).body;return {kind:'use_pet_stat',request_id:b.request_id,source_slot:b.source_slot,item:structuredClone(b.expected),target:structuredClone(b.target),pet_before:structuredClone(b.expected_pet),profile_id:delayed?'ordinary-own-active-pet-stat-delayed-v1':'ordinary-own-active-pet-stat-zero-delay-v1',stat:'hp',stat_index:10,status,state_before:{before:b.expected_pet.hp,maximum:b.expected_pet.max_hp,expected_after:__expectedHP},observed:{source,stat,value:stat?__expectedHP:null}}};
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 宠物用药 · 无实服消费';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('bag-panel').prepend(banner);
}'''

def verify(page,out,r,*,delayed=False):
    state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='pre_logout')
    state['world']['pet_consumable_capabilities']=CAPABILITIES
    state['__delayed']=delayed
    if delayed: state['world']['consumable_capabilities']=CHARACTER_CAPABILITIES
    r.update(synthetic_inventory_pets_receipts=True,limits=['No real item consumption, refusal, reconnect, save or Windows evidence.'])
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    def open_bag():
        if page.locator('#bag-panel').is_hidden():page.locator('[data-panel-target="bag-panel"]').click()
    def preview():
        page.locator('#pet-stat-item-source').select_option('18');page.locator('#pet-stat-item-target').select_option('0');page.locator('#pet-stat-item-select').click()
    page.evaluate(SETUP,state);open_bag()
    page.locator('#bag-grid [data-slot="18"]').click()
    check('!document.getElementById("inventory-use-hp").disabled && !petStatItemUI.busy','ordinary bag selection retains character use')
    page.locator('#inventory-use-pet').click()
    check('petStatItemUI.sourceSlot===18 && !document.getElementById("pet-stat-item-target").disabled','normal selected source bridges into own-pet choice')
    page.locator('#pet-stat-item-target').select_option('0');page.locator('#pet-stat-item-select').click()
    check('petStatItemUI.preview.expected_pet.hp===100 && petStatItemUI.preview.target.slot===0 && __calls.length===0','normal injured active pet preview sends nothing')
    check('!!worldPreview.petHealGate() && !!worldPreview.selfEvasionGate() && document.getElementById("inventory-use-hp").disabled && !inventoryDragUI.allowed()','pet medicine preview blocks sibling skills and inventory drag/use')
    check('(()=>{try{worldPreview.live.beforePost("/api/inventory/use-stat");return false}catch(e){return e.serverRejected===true}})()','shared POST gate forbids sibling item intent')
    page.locator('#pet-stat-item-panel').screenshot(path=str(out/'preview.png'))
    page.locator('[data-panel-close="bag-panel"]').click()
    check('!petStatItemUI.busy && __calls.length===0','bag fold cancels only unsent pet medicine')
    open_bag();preview();page.locator('#pet-stat-item-cancel').click()
    check('!petStatItemUI.busy && __calls.length===0','explicit cancel remains zero request')
    preview()
    if delayed:
        page.evaluate("__itemEvent({type:'consumable_delay_state',state:{profile_id:'same-item-client-delay-v1',epoch:1747,blocked_ms:0,capacity_remaining_ms:0,remaining_ms:{4368:967}}})")
        check('document.getElementById("pet-stat-item-confirm").disabled && gameplay.consumableDelayRemaining(petStatItemUI.preview.profile)>0 && __calls.length===0','Shared same-ID authority blocks pet confirmation without request')
        page.wait_for_function('!document.getElementById("pet-stat-item-confirm").disabled')
        check('__calls.length===0','Pet expiry repaints only without auto-submit')
    page.locator('#pet-stat-item-confirm').click()
    check('__calls.length===1 && __calls[0].path==="/api/inventory/use-pet-stat" && __calls[0].body.expected_pet.hp===100 && gameplay.world.inventory.pocket[18].count===3 && gameplay.world.pets["0:0"].hp===100','one exact new API intent without optimistic asset changes')
    page.evaluate('__itemEvent({type:"inventory_operation",operation:__itemReceipt()})')
    page.locator('[data-panel-close="bag-panel"]').click()
    check('petStatItemUI.busy && petStatItemUI.flight && __calls.length===1','folding a submitted use preserves unresolved ownership')
    open_bag()
    page.evaluate('()=>{const b=__calls[0].body;__itemEvent({type:"inventory_delta",slot:18,item:{...b.expected,count:2},before:b.expected});__itemEvent({type:"inventory_operation",operation:__itemReceipt("pending",true,false)})}')
    check('petStatItemUI.operation.status==="pending" && petStatItemUI.operation.observed.source && !petStatItemUI.operation.observed.stat','source-only observation cannot confirm')
    page.evaluate('()=>{const pets=structuredClone(gameplay.world.pets);pets["0:0"].hp=__expectedHP;pets["0:0"].stats[10]=__expectedHP;__itemEvent({type:"owner_pets",revision:(gameplay.world.pet_roster_revision||0)+1,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});__itemEvent({type:"inventory_operation",operation:__itemReceipt("confirmed",true,true)})}')
    check('petStatItemUI.operation.status==="confirmed" && !petStatItemUI.busy && gameplay.world.inventory.pocket[18].count===2 && gameplay.world.pets["0:0"].hp===__expectedHP','current authoritative receipt and projections confirm once')
    page.evaluate('__calls[0].resolve(__itemReceipt())')
    check('petStatItemUI.operation.status==="confirmed" && __calls.length===1','late HTTP pending cannot undo authority or resend')
    page.locator('#bag-panel').screenshot(path=str(out/'confirmed-synthetic.png'))
    page.evaluate('__seedItem()');preview()
    page.evaluate('()=>{gameplay.world.pets["0:0"].generation++;gameplay.paint()}')
    check('!petStatItemUI.preview && document.getElementById("pet-stat-item-confirm").disabled','same-slot replacement invalidates normal confirmation')
    page.locator('#pet-stat-item-cancel').click();page.set_viewport_size({'width':390,'height':900})
    page.locator('#pet-stat-item-panel').screenshot(path=str(out/'mobile.png'))
    check('document.getElementById("pet-stat-item-panel").getBoundingClientRect().right<=innerWidth','mobile source/target controls remain inside viewport')
    page.evaluate('window.dispatchEvent(new Event("pagehide"))')
    check('petStatItemUI.world===null && !petStatItemUI.preview','page exit clears active selection context')
    r['synthetic_posts']=page.evaluate('__calls.map(({path,body})=>({path,body}))');r['synthetic_refreshes']=page.evaluate('__reads')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--delayed',action='store_true');a=p.parse_args()
    return run_page(a.output,'t856-delayed-pet-browser-' if a.delayed else 't747-pet-item-browser-',[str(Path(__file__).relative_to(ROOT)),HISTORY,'gateway/pet_stat_consumables.py','gateway/pet_stat_session.py'],lambda page,out,r:verify(page,out,r,delayed=a.delayed))
if __name__=='__main__':raise SystemExit(main())
