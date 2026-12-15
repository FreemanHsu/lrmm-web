"""Normal pet20 panel, synthetic authority only; no actual skill or server."""
import argparse,json,sys
from offline_page import ROOT,run_page
from experience_controls import front,close,SOURCE
sys.path.insert(0,str(ROOT/'gateway'))
from pet_target_skill import profile
HISTORY='docs/evidence/t857-delayed-pet-actual01/report.json'
SETUP=r'''async s=>{
 const live=worldPreview.live;window.__petSeed=structuredClone(s);s=__petSeed;const w=s.world;
 s.epoch=1901;s.last_event_id=0;w.player.name='OFFLINE PET20';
 w.inventory_operation=null;w.inventory_previous=null;w.skill_operation=null;w.combat.target=null;
 w.drops={};s.return_scroll_operation=null;s.pet_target_operation=null;
 const cell=s.latest.find(x=>x.slot===1).cell;
 w.entities={'4:23':{key:'4:23',kind:4,id:23,resource:1,entry_generation:900001,cell:[cell[0]+1,cell[1]],hp:100,max_hp:100,status:0,direction:0,budget:0,received_ms:performance.now()}};
 const d=MAP_WORLDS[w.map];
 w.map_collision={schema:1,status:'active',map:w.map,epoch:s.epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:MapCollision.resource(d),width:d.width,height:d.height,flags_b64:d.flags_b64,metadata_b64:d.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
 window.__petSync=async input=>{const q=structuredClone(input);q.last_event_id=live.lastId||0;q.world.map_collision.epoch=q.epoch;q.world.skill_effects.epoch=q.epoch;q.world.clock.received_ms=performance.now();for(const u of q.latest)u.received_ms=performance.now();await live.sync(q,live.generation);worldPreview.setPaused(true);gameplay.selected='4:23';gameplay.paint()};
 live.close();await __petSync(s);window.__calls=[];
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 window.__petEvent=e=>live.event({epoch:live.epoch,id:live.lastId+1,...e},live.generation);
 window.__receipt=()=>{const b=__calls.at(-1).body;return {kind:'pet_target',request_id:b.request_id,epoch:b.epoch,skill:20,level:2,caster:structuredClone(b.caster),target:structuredClone(b.target),expected:{mp:26,cost:10},status:'pending',mp_observed:false,result_observed:false,raw_result:null,started_ms:live.bridgeNow(),cooldown_until:live.bridgeNow()+5000}};
 const banner=document.createElement('p');banner.textContent='OFFLINE / SYNTHETIC · 宠物虚弱术 · 无实服施放';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('pet-target-panel').prepend(banner);
}'''

def verify(page,out,r,*,high_owner=False):
    state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='before_recall')
    p=state['world']['pets']['0:0'];caster=dict(slot=0,generation=p['generation'],resource=p['resource'],level=p['level'])
    state['pet_target_capabilities']={'casters':[dict(caster=caster,profile=profile(caster),cooldown_until=0)]}
    r.update(historical_seed=HISTORY,synthetic_pet_target_results=True,limits=['Normal local UI with synthetic monster and receipts only; no live cast/random/debuff/MP/save proof.','Original pet20 animation/audio and Windows comparison remain pending.'])
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    def panel():
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    def select():
        page.locator('#pet-target-caster').select_option('0');page.locator('#pet-target-select').click()
    # Keep both shortcut pages and the later receipts on the same owner.
    if high_owner:
        state['world']['player']['entity_id']=1024
    r.update(high_owner=high_owner)
    page.evaluate(SETUP,state)
    check('petTargetUI.actor===__petSeed.world.player.entity_id && petTargetUI.bound()','correct owner before binding the shortcut')
    front(page,'system-panel')
    page.locator('#quickbar-source').select_option('pet-skill:20:0')
    page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click()
    close(page,'system-panel');page.locator('#world').focus();page.keyboard.press('F1')
    check('petTargetUI.busy && __calls.length===0 && !document.getElementById("skills-panel").hidden','normal F1 bound pet opens current preview without POST')
    check('petTargetUI.preview.actor===__petSeed.world.player.entity_id && petTargetUI.preview.target.id===23','owner and target are kept separate')
    page.locator('#pet-target-cancel').click()
    front(page,'system-panel')
    page.locator('#quickbar-target').select_option('10');page.locator('#quickbar-bind').click()
    close(page,'system-panel');page.locator('#world').focus();page.keyboard.press('F1')
    check('quickbarIntegration.ui.page===1 && petTargetUI.preview?.caster.slot===0 && __calls.length===0','second-page F1 keeps the selected active slot and only previews')
    check('petTargetUI.preview.actor===__petSeed.world.player.entity_id && petTargetUI.preview.target.id===23','second page retains original identities')
    page.locator('#pet-target-cancel').click()
    panel();select()
    check('petTargetUI.busy && __calls.length===0','normal active pet preview sends no request')
    check('!document.getElementById("pet-target-confirm").disabled && worldPreview.petTargetGate()===""','own pet preview can confirm')
    check('!!worldPreview.storageGate() && !!worldPreview.returnScrollGate() && !!worldPreview.fireballGate()','pet preview blocks sibling skills and economics')
    page.locator('#pet-target-cancel').click();check('!petTargetUI.busy && __calls.length===0','cancel sends zero requests')
    select();page.locator('#skills-toggle').click();check('!petTargetUI.busy && __calls.length===0','folding skills cancels only unsent pet preview')
    panel();select();page.locator('#pet-target-panel').screenshot(path=str(out/'preview.png'))
    page.locator('#pet-target-confirm').click()
    check('__calls.length===1 && __calls[0].path==="/api/skill/pet-target" && __calls[0].body.caster.slot===0 && __calls[0].body.expected.skill===20 && __calls[0].body.target.generation===900001','one exact own-pet and monster intent')
    check('worldPreview.liveWorld.pets["0:0"].stats[11]===26 && worldPreview.liveWorld.entities["4:23"].hp===100','click invents neither pet MP debit nor target damage')
    page.evaluate('''async()=>{window.__pending=__receipt();await __petEvent({type:'pet_target_operation',operation:__pending});window.__confirmed={...structuredClone(__pending),status:'confirmed',mp_observed:true,result_observed:true,raw_result:1};await __petEvent({type:'pet_target_operation',operation:__confirmed})}''')
    check('!petTargetUI.busy && document.getElementById("pet-target-status").textContent.length>0','matching authoritative receipt releases completed flight')
    check('worldPreview.liveWorld.pets["0:0"].stats[11]===26 && worldPreview.liveWorld.entities["4:23"].hp===100','receipt alone never writes actual MP or damage')
    page.evaluate('''async()=>{const s=structuredClone(__petSeed);s.world.pets['0:0'].stats[11]=16;s.pet_target_operation=__confirmed;s.pet_target_capabilities.casters[0].cooldown_until=__confirmed.cooldown_until;await __petSync(s);__calls[0].resolve(__pending);await Promise.resolve();await Promise.resolve()}''')
    check('__calls.length===1 && worldPreview.liveWorld.pets["0:0"].stats[11]===16 && document.getElementById("pet-target-select").disabled','authoritative pet MP and its cooldown apply without replay')
    check('document.getElementById("pet-target-caster").textContent.includes("MP 16/33")','visible caster MP follows current authoritative snapshot')
    check('worldPreview.liveWorld.player.stats[11]===__petSeed.world.player.stats[11] && worldPreview.selfEvasionGate()===""','pet cooldown does not become owner skill cooldown')
    page.locator('#pet-target-panel').screenshot(path=str(out/'confirmed.png'))
    page.evaluate('''async()=>{const s=structuredClone(__petSeed);s.epoch++;s.world.pets['0:0'].stats[11]=16;s.pet_target_operation={...__confirmed,prior_session:true};await __petSync(s)}''')
    check('__calls.length===1 && !petTargetUI.busy','new entry shows prior history without replay or old ACK')
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('document.getElementById("pet-target-select").disabled','pagehide disables stale pet selection')

if __name__=='__main__':
    from functools import partial
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True)
    p.add_argument('--high-owner',action='store_true')
    a=p.parse_args()
    raise SystemExit(run_page(a.output,'t899-pet20-browser-',(__file__,SOURCE,HISTORY,'gateway/pet_target_skill.py'),
                              partial(verify,high_owner=a.high_owner)))
