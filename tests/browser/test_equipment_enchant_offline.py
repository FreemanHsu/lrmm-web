"""T797 normal-page equipment enchant wiring; synthetic assets and authority.

Import is inert. Only root runs Chrome after shared sources/assets are stable.
No gateway, account, configuration, protocol parser or live server evidence.
"""
import argparse
import json
import sys
from pathlib import Path
from offline_page import ROOT, run_page

sys.path.insert(0, str(ROOT / 'gateway'))
from enchant_profiles import enchant_capability

HISTORY = 'docs/evidence/t774-area-stun-actual01/report.json'
SETUP = r'''async s=>{
 const live=worldPreview.live;
 window.__enchantSeed=structuredClone(s);
 const w=__enchantSeed.world;
 w.player.name='OFFLINE SYNTHETIC ENCHANT';
 w.skill_operation=null;w.inventory_operation=null;w.inventory_previous=null;
 w.entities={};w.drops={};w.combat.target=null;
 // All three sources are synthetic, never T774 observed assets.
 for(const [slot,item,count] of [[17,875,2],[18,201,1],[19,5910,1]])
  w.inventory.pocket[slot]={slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 window.__enchantSync=async(state)=>{
  const s=structuredClone(state);
  s.world.map_collision.epoch=s.epoch;s.world.skill_effects.epoch=s.epoch;
  s.world.clock.received_ms=performance.now();
  for(const u of s.latest)u.received_ms=performance.now();
  live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 };
 window.__seedEnchant=async(epoch)=>{
  const s=structuredClone(__enchantSeed);s.epoch=epoch;await __enchantSync(s);
 };
 await __seedEnchant(1797);window.__calls=[];window.__reads=0;
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__reads++;return Promise.resolve()};
 window.__enchantEvent=(e,generation=live.generation)=>live.event({epoch:live.epoch,id:Math.max(live.lastId,equipmentEnchantUI.eventId||0)+1,...e},generation);
 // Receipt fixtures describe injected gateway authority, not a second UI/state machine.
 window.__enchantReceipt=(index,status='pending',material=false,target=false,result=null)=>{
  const b=__calls[index].body,m=b.expected_material,t=b.expected_target;
  return {kind:'enchant_item',request_id:b.request_id,profile_id:'refined-hit-stone-875-v1',
   material_slot:b.material_slot,material:structuredClone(m),target_slot:b.target_slot,target:structuredClone(t),status,
   expected_after:{material:m.count===1?null:{...m,count:m.count-1},target:{...t,option:1,option_level:1}},
   observed:{material,target,result}};
 };
 window.__enchantSnapshot=(operation=null,epoch=live.epoch)=>{
  const s=structuredClone(__enchantSeed);s.epoch=epoch;
  s.world=structuredClone(gameplay.world);s.world.inventory_operation=operation;
  s.last_event_id=Math.max(live.lastId,equipmentEnchantUI.eventId||0);
  return s;
 };
 const banner=document.createElement('p');banner.textContent='OFFLINE / SYNTHETIC · 875 / 201 / 5910 · 无实服消费';
 banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('equipment-enchant-panel').prepend(banner);
}'''


def verify(page, out, report):
    state = next(x['state'] for x in json.loads((ROOT / HISTORY).read_text())['steps']
                 if x['step'] == 'pre_logout')
    state['enchant_capability'] = enchant_capability()
    report.update(history_step='pre_logout', synthetic_enchant_assets_and_receipts=True,
                  limits=[
                      'T774 is a historical seed only; 875, 201, 5910 and all current deltas/receipts are synthetic.',
                      'Production normal DOM, LiveConnection.sync/event and shared dispatcher are exercised; no wire parser.',
                      'Refresh calls are counted in memory; snapshot/generation replacement is injected, not a network reconnect.',
                      'Original restrict bit6 is fixed success; random enchant mechanics are unsupported.',
                      'No real consumption, refusal, persistence, Windows comparison or live server evidence.'])

    def check(js, label):
        assert page.evaluate(js), label
        report['checks'].append(label)

    def open_bag():
        if page.locator('#bag-panel').is_hidden():
            page.locator('[data-panel-target="bag-panel"]').click()

    def preview(target):
        page.locator('#enchant-material').select_option('17')
        page.locator('#enchant-target').select_option(str(target))
        page.locator('#enchant-select').click()

    def operation(index, status='pending', material=False, target=False, result=None):
        page.evaluate('''a=>__enchantEvent({type:'inventory_operation',
          operation:__enchantReceipt(...a)})''', [index, status, material, target, result])

    def delta(slot, item):
        page.evaluate('e=>__enchantEvent({type:"inventory_delta",...e})', {'slot': slot, 'item': item})

    def assert_request(index, target):
        check(f'''(()=>{{const b=__calls[{index}]?.body,s=__enchantSeed.world.inventory.pocket;
          return __calls.length==={index + 1} && __calls[{index}].path==='/api/inventory/enchant' &&
          Object.keys(b).sort().join(',')==='epoch,expected_material,expected_target,material_slot,request_id,target_slot' &&
          b.epoch===worldPreview.live.epoch && /^[A-Za-z0-9_-]{{1,80}}$/.test(b.request_id) &&
          b.material_slot===17 && b.target_slot==={target} &&
          JSON.stringify(b.expected_material)===JSON.stringify(s[17]) &&
          JSON.stringify(b.expected_target)===JSON.stringify(s[{target}]) &&
          JSON.stringify(gameplay.world.inventory.pocket[17])===JSON.stringify(s[17]) &&
          JSON.stringify(gameplay.world.inventory.pocket[{target}])===JSON.stringify(s[{target}]);}})()''',
              f'intent {index + 1}: one exact API request with full sources and no optimistic mutation')

    page.evaluate(SETUP, state)
    open_bag()
    for control in ('enchant-material', 'enchant-target', 'enchant-select', 'enchant-confirm', 'enchant-cancel'):
        assert page.locator(f'#equipment-enchant-panel #{control}').is_visible(), control
    report['checks'].append('normal bag contains visible material/target selects and preview/confirm/cancel buttons')
    check('worldPreview.live instanceof LiveConnection && equipmentEnchantUI instanceof EquipmentEnchantUI && equipmentEnchantUI.world===gameplay.world',
          'normal production instances share the hydrated authoritative world')
    preview(18)
    check('equipmentEnchantUI.preview.expected_target.item===201 && __calls.length===0 && document.getElementById("enchant-preview").textContent.includes("原规则固定成功") && document.getElementById("enchant-preview").textContent.includes("不表示当前角色能够穿戴")',
          '201 normal select preview costs one material and does not promise type0 wearability')
    check('document.getElementById("enchant-preview").textContent.includes("当前材料 2 件 → 1 件") && document.getElementById("enchant-preview").textContent.includes("附加属性 1 / 等级 1") && gameplay.world.inventory.pocket[17].count===2 && gameplay.world.inventory.pocket[18].option===0',
          'preview states the exact one-item cost and attribute level without changing either source')
    check('!!worldPreview.petHealGate() && !!worldPreview.storageGate() && !!worldPreview.dyeItemGate() && !inventoryDragUI.allowed() && worldPreview.enchantGate()==="" && !document.getElementById("enchant-confirm").disabled',
          'preview locks sibling skill/storage/dye/drag while allowing its own confirmation')
    check('["/api/inventory/use-dye","/api/inventory/move","/api/shop/buy-one","/api/equipment/equip"].every(path=>{try{worldPreview.live.beforePost(path);return false}catch(e){return e.serverRejected===true}})',
          'shared POST guard rejects sibling economic endpoints')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out / 'preview-synthetic.png'))
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.busy && __calls.length===0', 'explicit cancel is zero POST')
    preview(19)
    check('equipmentEnchantUI.preview.expected_target.item===5910 && __calls.length===0', '5910 is selectable through the same normal controls')
    page.locator('[data-panel-close="bag-panel"]').click()
    check('!equipmentEnchantUI.busy && !equipmentEnchantUI.preview && __calls.length===0', 'closing unsent bag selection cancels with zero POST')
    open_bag()
    preview(18)
    page.locator('#enchant-confirm').click()
    assert_request(0, 18)
    page.evaluate('async()=>{__calls[0].resolve(__enchantReceipt(0,"confirmed",true,true,{result:1,target_slot:18}));await Promise.resolve();await Promise.resolve()}')
    check('equipmentEnchantUI.operation===null && equipmentEnchantUI.busy && __reads===1 && __calls.length===1 && gameplay.world.inventory.pocket[17].count===2 && gameplay.world.inventory.pocket[18].option===0',
          'HTTP confirmed body cannot acknowledge or mutate assets; one read refresh, no resend')
    operation(0)
    check('document.getElementById("inventory-status").textContent.includes("附加属性") && !document.getElementById("inventory-status").textContent.includes("移动")',
          'shared bag pending status describes enchant rather than stack movement')
    page.locator('[data-panel-close="bag-panel"]').click()
    check('equipmentEnchantUI.busy && equipmentEnchantUI.flight && equipmentEnchantUI.operation.status==="pending" && __calls.length===1',
          'closing submitted bag retains pending ownership and cannot cancel the request')
    open_bag()
    after = page.evaluate('__enchantReceipt(0).expected_after')
    delta(17, after['material'])
    operation(0, material=True)
    check('gameplay.world.inventory.pocket[17].count===1 && equipmentEnchantUI.operation.status==="pending" && equipmentEnchantUI.busy', 'material 85 projects a one-item decrement but cannot confirm alone')
    operation(0, material=True, result={'result': 1, 'target_slot': 18})
    check('equipmentEnchantUI.operation.status==="pending" && !equipmentEnchantUI.operation.observed.target && gameplay.world.inventory.pocket[18].option===0', 'material plus C4 success still awaits target observation')
    delta(18, after['target'])
    check('gameplay.world.inventory.pocket[18].option===1 && gameplay.world.inventory.pocket[18].option_level===1 && equipmentEnchantUI.operation.status==="pending"', 'target 85 projects attributes before receipt without synthesizing confirmation')
    operation(0, 'confirmed', True, True, {'result': 1, 'target_slot': 18})
    check('equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy && __calls.length===1 && __reads===1', 'current explicit three-evidence SSE receipt confirms and releases lock')
    check('["inventory-status","enchant-status"].every(id=>{const t=document.getElementById(id).textContent;return t.includes("附加属性") && t.includes("1 件") && !t.includes("整堆移动")})', 'both success statuses describe one material and enchant attributes')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out / 'confirmed-synthetic.png'))

    # A second current request demonstrates snapshot recovery and delayed HTTP.
    page.evaluate('__seedEnchant(1798)')
    preview(19)
    page.locator('#enchant-confirm').click()
    assert_request(1, 19)
    after = page.evaluate('__enchantReceipt(1).expected_after')
    delta(17, after['material'])
    delta(19, after['target'])
    operation(1, material=True, target=True)
    page.evaluate('async()=>{window.__oldEnchantGeneration=worldPreview.live.generation;await __enchantSync(__enchantSnapshot())}')
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="pending" && equipmentEnchantUI.operation.observed.result===null && gameplay.world.inventory.pocket[19].option===1 && __calls.length===2',
          'same-session full snapshot with both asset changes cannot supply missing C4 or release ownership')
    page.evaluate('__enchantEvent({type:"inventory_operation",operation:__enchantReceipt(1,"confirmed",true,true,{result:1,target_slot:19})},__oldEnchantGeneration)')
    check('equipmentEnchantUI.operation.status==="pending"', 'old stream callback cannot finish refreshed current request')
    page.evaluate('__enchantSync(__enchantSnapshot(__enchantReceipt(1,"confirmed",true,true,{result:1,target_slot:19})))')
    check('equipmentEnchantUI.operation.status==="confirmed" && equipmentEnchantUI.operation.observed.material && equipmentEnchantUI.operation.observed.target && equipmentEnchantUI.operation.observed.result.target_slot===19 && !equipmentEnchantUI.busy && __calls.length===2',
          'current snapshot restores a valid three-evidence receipt without POST')
    page.evaluate('async()=>{__calls[1].resolve(__enchantReceipt(1));await Promise.resolve();await Promise.resolve()}')
    check('equipmentEnchantUI.operation.status==="confirmed" && __reads===1 && __calls.length===2', 'late pending HTTP cannot replace snapshot terminal state or refresh/resend')

    # A third request remains unconfirmed and is history only after a new epoch.
    page.evaluate('__seedEnchant(1799)')
    preview(18)
    page.locator('#enchant-confirm').click()
    assert_request(2, 18)
    delta(17, page.evaluate('__enchantReceipt(2).expected_after.material'))
    operation(2, 'unconfirmed', True, False, None)
    check('equipmentEnchantUI.operation.status==="unconfirmed" && equipmentEnchantUI.busy && __reads===2 && __calls.length===3', 'unconfirmed operation keeps lock and triggers one bounded refresh')
    page.evaluate('''async()=>{
      window.__oldEnchantGeneration=worldPreview.live.generation;
      const s=__enchantSnapshot(null,1800);
      s.world.inventory_previous={original_epoch:1799,prior_session:true,operation:__enchantReceipt(2,'unconfirmed',true,false,null)};
      await __enchantSync(s);
    }''')
    check('equipmentEnchantUI.operation===null && !equipmentEnchantUI.busy && equipmentEnchantUI.previous.operation.status==="unconfirmed" && document.getElementById("enchant-status").textContent.includes("不补记旧请求成功")',
          'new epoch displays unresolved prior history read-only without completing old request')
    page.evaluate('async()=>{__calls[2].resolve(__enchantReceipt(2,"confirmed",true,true,{result:1,target_slot:18}));await Promise.resolve();await Promise.resolve()}')
    page.evaluate('__enchantEvent({type:"inventory_operation",epoch:1799,operation:__enchantReceipt(2,"confirmed",true,true,{result:1,target_slot:18})})')
    page.evaluate('__enchantEvent({type:"inventory_operation",operation:__enchantReceipt(2,"confirmed",true,true,{result:1,target_slot:18})},__oldEnchantGeneration)')
    check('equipmentEnchantUI.operation===null && equipmentEnchantUI.previous.operation.status==="unconfirmed" && gameplay.world.inventory_operation===null && __calls.length===3 && __reads===2',
          'late HTTP, old epoch and old callback cannot upgrade prior history or change new session')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out / 'prior-history-synthetic.png'))
    preview(18)
    page.evaluate('__enchantEvent({type:"inventory_delta",slot:18,item:{...gameplay.world.inventory.pocket[18],option:1}})')
    check('!equipmentEnchantUI.preview && document.getElementById("enchant-confirm").disabled && __calls.length===3', 'changed target invalidates unsent preview without another request')
    report['synthetic_posts'] = page.evaluate('__calls.map(({path,body})=>({path,body}))')
    report['synthetic_refreshes'] = page.evaluate('__reads')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    return run_page(args.output, 't797-enchant-browser',
                    [str(Path(__file__).relative_to(ROOT)), HISTORY, 'gateway/enchant_profiles.py'], verify)


if __name__ == '__main__':
    raise SystemExit(main())
