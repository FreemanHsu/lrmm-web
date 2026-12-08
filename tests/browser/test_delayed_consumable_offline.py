"""Normal inventory with synthetic delayed-item events; zero actual game IO."""
import argparse
import json
import sys
from offline_page import ROOT,run_page
sys.path.insert(0,str(ROOT/'gateway'))
from stat_item_session import capabilities
CAPABILITIES=capabilities()
sys.path.pop(0)
HISTORY='docs/evidence/t836-stack-family-actual01/report.json'

def verify(page,out,r):
    state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='fresh_entry')
    state['world']['inventory']['pocket']['18']=dict(slot=18,item=4368,count=2,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    state['world']['consumable_capabilities']=CAPABILITIES
    state['world']['consumable_delay_state']=dict(profile_id='same-item-client-delay-v1',epoch=state['epoch'],blocked_ms=967,capacity_remaining_ms=0,remaining_ms={})
    state['world']['inventory_operation']=None
    r.update(synthetic_assets_and_receipts=True,historical_world_replay=True,
             limits=['No actual use/purchase or server rejection.', 'Original interface/normal hydration only; not Windows timing parity.'])
    page.evaluate('''async s=>{
      window.__seed=async()=>{const c=structuredClone(s);c.world.clock.received_ms=performance.now();for(const u of c.latest)u.received_ms=performance.now();const l=worldPreview.live;l.close();await l.sync(c,l.generation);worldPreview.setPaused(true)};
      window.__emit=e=>{const l=worldPreview.live;return l.event({id:l.lastId+1,epoch:l.epoch,...e},l.generation)};
      await __seed();window.__calls=[];
      worldPreview.live.post=async(path,body)=>{if(path!=='/api/inventory/use-stat'||body.source_slot!==18||body.expected.item!==4368||__calls.length)throw Error('Unreviewed synthetic intent');__calls.push({path,body});window.__op={kind:'use_stat',request_id:body.request_id,source_slot:18,item:body.expected,stat:'hp',stat_index:10,profile_id:'ordinary-character-stat-delayed-v1',status:'pending',observed:{source:false,stat:false,value:null}};await __emit({type:'inventory_operation',operation:__op});await __emit({type:'consumable_delay_state',state:{profile_id:'same-item-client-delay-v1',epoch:worldPreview.live.epoch,blocked_ms:0,capacity_remaining_ms:0,remaining_ms:{4368:316}}});return __op};
      const badge=document.createElement('div');badge.textContent='OFFLINE / 合成延迟药与结果 · 零实服消费';badge.style='position:fixed;right:8px;bottom:8px;z-index:99999;background:#8b1616;color:white;padding:8px';document.body.append(badge);
    }''',state)
    def check(js,label):
        assert page.evaluate(js),label
        r['checks'].append(label)
    check('!!gameplay.consumableDelay && worldPreview.live.ready','Normal LiveConnection hydration retains state received while ready=false')
    page.locator('[data-panel-target="bag-panel"]').click()
    page.locator('#bag-grid [data-slot="18"]').click()
    check('__calls.length===0 && document.getElementById("inventory-use-hp").title.includes("315")','Normal selection shows original same-ID315ms interval; zero request')
    page.locator('#inventory-cancel').click()
    check('gameplay.inventorySelection===null && gameplay.consumableDelayTimer===undefined && __calls.length===0','Cancel clears selected timer without using item')
    page.locator('#bag-grid [data-slot="18"]').click()
    page.wait_for_function('!document.getElementById("inventory-use-hp").disabled')
    page.screenshot(path=str(out/'delayed-item-preview.png'))
    page.locator('#inventory-use-hp').click()
    check('__calls.length===1 && gameplay.world.inventory.pocket[18].count===2','One normal click submits one intent without decrement')
    page.wait_for_timeout(350)
    check('document.getElementById("inventory-use-hp").disabled && gameplay.world.inventory_operation.status==="pending" && __calls.length===1','Delay expiry never unlocks pending assets or auto-resends')
    page.evaluate('''async()=>{const item={...gameplay.world.inventory.pocket[18],count:1};await __emit({type:'inventory_delta',slot:18,item});await __emit({type:'vitals',actor_kind:3,index:10,value:gameplay.world.player.hp});await __emit({type:'inventory_operation',operation:{...__op,status:'confirmed',observed:{source:true,stat:true,value:gameplay.world.player.hp}}})}''')
    page.locator('#bag-grid [data-slot="18"]').click()
    check('gameplay.world.inventory.pocket[18].count===1 && gameplay.world.inventory_operation.status==="confirmed" && !document.getElementById("inventory-use-hp").disabled','Synthetic server slot/stat/confirmed events update result; fresh selection usable')
    page.screenshot(path=str(out/'delayed-item-confirmed.png'))
    page.evaluate('''()=>__emit({type:'consumable_delay_state',epoch:worldPreview.live.epoch-1,state:{profile_id:'same-item-client-delay-v1',epoch:worldPreview.live.epoch-1,blocked_ms:967,capacity_remaining_ms:0,remaining_ms:{}}})''')
    check('gameplay.consumableDelay.state.epoch===worldPreview.live.epoch','Old epoch waiting event cannot replace current anchor')
    page.evaluate('''async()=>{await __emit({type:'phase',phase:'reconnecting'});window.__cleared=gameplay.consumableDelay===null&&gameplay.consumableDelayTimer===undefined;await __seed()}''')
    check('__cleared && gameplay.inventorySelection===null && gameplay.consumableDelay && __calls.length===1','Reconnect clears old intent/timer; fresh snapshot restores timing without replay')
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('gameplay.consumableDelay===null && gameplay.consumableDelayTimer===undefined','Pagehide releases timing state')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t849-delayed-browser-',(__file__,HISTORY,'gateway/stat_item_session.py','gateway/delayed_consumable_provider.py','gateway/delayed_consumable_profiles.py'),verify))
