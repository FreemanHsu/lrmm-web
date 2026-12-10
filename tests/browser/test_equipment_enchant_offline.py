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
from enchant_profiles import enchant_capability, enchant_capabilities
from equipment_enchant import EquipmentEnchant, enchant_result


def attack_receipts():
    """Real pure model, explicitly synthetic876 source and target."""
    def record(slot, item, count=1):
        return dict(slot=slot, item=item, count=count, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
    material, target = record(20, 876, 2), record(21, 201)
    intent = EquipmentEnchant('offline-876', 20, material, 21, target)
    pocket = {'20': material, '21': target}
    stages = [intent.public()]
    pocket['20'] = intent.public()['expected_after']['material']
    intent.observe(pocket, 20); stages.append(intent.public())
    intent.observe_result(pocket, enchant_result(bytes((0xc4, 1, 0, 21))))
    stages.append(intent.public())
    pocket['21'] = intent.public()['expected_after']['target']
    intent.observe(pocket, 21); stages.append(intent.public())
    assert stages[-1]['status'] == 'confirmed'
    return stages


def evasion_receipts():
    """Production model; synthetic single877 clears its source slot."""
    material = dict(slot=22, item=877, count=1, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
    target = dict(material, slot=23, item=201)
    intent = EquipmentEnchant('offline-877', 22, material, 23, target)
    pocket = {'22': material, '23': target}
    stages = [intent.public()]
    del pocket['22']
    intent.observe(pocket, 22); stages.append(intent.public())
    intent.observe_result(pocket, enchant_result(bytes((0xc4, 1, 0, 23))))
    stages.append(intent.public())
    pocket['23'] = intent.public()['expected_after']['target']
    intent.observe(pocket, 23); stages.append(intent.public())
    assert stages[-1]['status'] == 'confirmed'
    return stages

def strength_receipts():
    """Production model; synthetic single878 clears its source slot."""
    material = dict(slot=25, item=878, count=1, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
    target = dict(material, slot=26, item=201)
    intent = EquipmentEnchant('offline-878', 25, material, 26, target)
    pocket = {'25': material, '26': target}
    stages = [intent.public()]
    del pocket['25']
    intent.observe(pocket, 25); stages.append(intent.public())
    intent.observe_result(pocket, enchant_result(bytes((0xc4, 1, 0, 26))))
    stages.append(intent.public())
    pocket['26'] = intent.public()['expected_after']['target']
    intent.observe(pocket, 26); stages.append(intent.public())
    assert stages[-1]['status'] == 'confirmed'
    return stages

def agility_receipts():
    """Production model; synthetic single879 clears its source slot."""
    material = dict(slot=28, item=879, count=1, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
    target = dict(material, slot=29, item=201)
    intent = EquipmentEnchant('offline-879', 28, material, 29, target)
    pocket = {'28': material, '29': target}
    stages = [intent.public()]
    del pocket['28']
    intent.observe(pocket, 28); stages.append(intent.public())
    intent.observe_result(pocket, enchant_result(bytes((0xc4, 1, 0, 29))))
    stages.append(intent.public())
    pocket['29'] = intent.public()['expected_after']['target']
    intent.observe(pocket, 29); stages.append(intent.public())
    assert stages[-1]['status'] == 'confirmed'
    return stages

def accuracy_receipts():
    """Production model; synthetic single880 clears its source slot."""
    material = dict(slot=31, item=880, count=1, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
    target = dict(material, slot=32, item=201)
    intent = EquipmentEnchant('offline-880', 31, material, 32, target)
    pocket = {'31': material, '32': target}
    stages = [intent.public()]
    del pocket['31']
    intent.observe(pocket, 31); stages.append(intent.public())
    intent.observe_result(pocket, enchant_result(bytes((0xc4, 1, 0, 32))))
    stages.append(intent.public())
    pocket['32'] = intent.public()['expected_after']['target']
    intent.observe(pocket, 32); stages.append(intent.public())
    assert stages[-1]['status'] == 'confirmed'
    return stages

def wisdom_receipts():
    """Production model; synthetic single881 clears its source slot."""
    material = dict(slot=34, item=881, count=1, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
    target = dict(material, slot=35, item=201)
    intent = EquipmentEnchant('offline-881', 34, material, 35, target)
    pocket = {'34': material, '35': target}
    stages = [intent.public()]
    del pocket['34']
    intent.observe(pocket, 34); stages.append(intent.public())
    intent.observe_result(pocket, enchant_result(bytes((0xc4, 1, 0, 35))))
    stages.append(intent.public())
    pocket['35'] = intent.public()['expected_after']['target']
    intent.observe(pocket, 35); stages.append(intent.public())
    assert stages[-1]['status'] == 'confirmed'
    return stages

HISTORY = 'docs/evidence/t774-area-stun-actual01/report.json'
SETUP = r'''async s=>{
 const live=worldPreview.live;
 window.__enchantSeed=structuredClone(s);
 const w=__enchantSeed.world;
 // Explicit synthetic same-map collision snapshot from current public resources.
 // Never relabel old collision bytes or disable the production schema validator.
 const data=MAP_WORLDS[w.map];
 if(s.map!==w.map||!data?.region_metadata)throw Error('Missing matching map seed');
 w.map_collision={schema:1,status:'active',map:w.map,epoch:s.epoch,entry_generation:1,
  revision:0,profile:MapCollision.PROFILE,map_sha256:MapCollision.resource(data),
  width:data.width,height:data.height,flags_b64:data.flags_b64,metadata_b64:data.metadata_b64,
  initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
 w.player.name='OFFLINE SYNTHETIC ENCHANT';
 w.skill_operation=null;w.inventory_operation=null;w.inventory_previous=null;
 w.entities={};w.drops={};w.combat.target=null;
 // Every source below is synthetic, never T774 observed assets.
 for(const [slot,item,count] of [[14,319,2],[15,201,1],[16,311,2],[17,875,2],[18,201,1],[19,5910,1],[20,876,2],[21,201,1],[22,877,1],[23,201,1],[24,201,1],[25,878,1],[26,201,1],[27,201,1],[28,879,1],[29,201,1],[30,201,1],[31,880,1],[32,201,1],[33,201,1],[34,881,1],[35,201,1],[36,201,1]])
  w.inventory.pocket[slot]={slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 w.inventory.pocket[15].option=1;w.inventory.pocket[15].option_level=1;
 w.inventory.pocket[24].option=2;w.inventory.pocket[24].option_level=1;
 w.inventory.pocket[27].option=4;w.inventory.pocket[27].option_level=1;
 w.inventory.pocket[30].option=8;w.inventory.pocket[30].option_level=1;
 w.inventory.pocket[33].option=16;w.inventory.pocket[33].option_level=1;
 w.inventory.pocket[36].option=32;w.inventory.pocket[36].option_level=1;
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
  const random=m.item!==875,upgrade=m.item===319;
  return {kind:'enchant_item',request_id:b.request_id,profile_id:upgrade?'ordinary-option-upgrade-319-v1':m.item===311?'ordinary-hit-stone-311-v1':'refined-hit-stone-875-v1',
   material_slot:b.material_slot,material:structuredClone(m),target_slot:b.target_slot,target:structuredClone(t),status,
   expected_after:{material:m.count===1?null:{...m,count:m.count-1},target:random&&result?.result===2?structuredClone(t):random&&result?.result===3?null:upgrade&&result?.result===4?{...t,option:0,option_level:0}:{...t,option:1,option_level:upgrade?2:1}},
   observed:{material,target,result}};
 };
 window.__enchantSnapshot=(operation=null,epoch=live.epoch)=>{
  const s=structuredClone(__enchantSeed);s.epoch=epoch;
  s.world=structuredClone(gameplay.world);s.world.inventory_operation=operation;
  s.last_event_id=Math.max(live.lastId,equipmentEnchantUI.eventId||0);
  return s;
 };
 const banner=document.createElement('p');banner.textContent='OFFLINE / SYNTHETIC · 875 / 311 / 319 / 876 / 877 / 878 / 879 / 880 / 881 / 201 / 5910 · 无实服消费';
 banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('equipment-enchant-panel').prepend(banner);
}'''


def verify(page, out, report):
    state = next(x['state'] for x in json.loads((ROOT / HISTORY).read_text())['steps']
                 if x['step'] == 'pre_logout')
    state['enchant_capability'] = enchant_capability()
    state['enchant_capabilities'] = enchant_capabilities()
    report.update(history_step='pre_logout', synthetic_enchant_assets_and_receipts=True,
                  limits=[
                      'T774 is a historical seed only; 875, 311, 319, 876, 877, 878, 879, 880, 881, 201, 5910 and all current deltas/receipts are synthetic.',
                      'Collision is an explicit synthetic same-map snapshot built from current public resource bytes and validated by production MapCollision.',
                      'Production normal DOM, LiveConnection.sync/event and shared dispatcher are exercised; no wire parser.',
                      'Refresh calls are counted in memory; snapshot/generation replacement is injected, not a network reconnect.',
                      '875 fixed success, 311 result2/result3 and 319 result1/result2/result3/result4 authority are synthetic; no random sampling or live outcome verification.',
                      'No real consumption, refusal, persistence, Windows comparison or live server evidence.'])

    def check(js, label):
        assert page.evaluate(js), label
        report['checks'].append(label)

    def open_bag():
        if page.locator('#bag-panel').is_hidden():
            page.locator('[data-panel-target="bag-panel"]').click()

    def preview(target, material=17):
        page.locator('#enchant-material').select_option(str(material))
        page.locator('#enchant-target').select_option(str(target))
        page.locator('#enchant-select').click()

    def operation(index, status='pending', material=False, target=False, result=None):
        page.evaluate('''a=>__enchantEvent({type:'inventory_operation',
          operation:__enchantReceipt(...a)})''', [index, status, material, target, result])

    def delta(slot, item):
        page.evaluate('e=>__enchantEvent({type:"inventory_delta",...e})', {'slot': slot, 'item': item})

    def assert_request(index, target, material=17):
        check(f'''(()=>{{const b=__calls[{index}]?.body,s=__enchantSeed.world.inventory.pocket;
          return __calls.length==={index + 1} && __calls[{index}].path==='/api/inventory/enchant' &&
          Object.keys(b).sort().join(',')==='epoch,expected_material,expected_target,material_slot,request_id,target_slot' &&
          b.epoch===worldPreview.live.epoch && /^[A-Za-z0-9_-]{{1,80}}$/.test(b.request_id) &&
          b.material_slot==={material} && b.target_slot==={target} &&
          JSON.stringify(b.expected_material)===JSON.stringify(s[{material}]) &&
          JSON.stringify(b.expected_target)===JSON.stringify(s[{target}]) &&
          JSON.stringify(gameplay.world.inventory.pocket[{material}])===JSON.stringify(s[{material}]) &&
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
    # T812: normal 311 controls and authoritative random-failure projections.
    page.evaluate('__seedEnchant(1812)')
    preview(18, 16)
    check('equipmentEnchantUI.preview.profile.random && equipmentEnchantUI.preview.expected_material.item===311 && document.getElementById("enchant-preview").textContent.includes("永久销毁") && document.getElementById("enchant-preview").textContent.includes("无论结果均消耗材料") && __calls.length===3',
          '311 / 201 normal preview explicitly warns of random failure, permanent destruction and material cost')
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.busy && __calls.length===3', '311 cancellation sends no request')
    preview(19, 16)
    check('document.getElementById("enchant-preview").textContent.includes("失败时装备保持原样") && !document.getElementById("enchant-preview").textContent.includes("永久销毁")',
          '311 / 5910 preview promises only the supported retained-equipment failure branch')
    page.locator('#enchant-cancel').click()
    for index, target, result in ((3, 19, 2), (4, 18, 3)):
        page.evaluate('__seedEnchant(1812+' + str(index) + ')')
        preview(target, 16)
        page.locator('#enchant-confirm').click(click_count=2, delay=30)
        assert_request(index, target, 16)
        outcome = {'result': result, 'target_slot': None}
        operation(index)
        check('document.getElementById("inventory-status").textContent.includes("附加属性") && !document.getElementById("inventory-status").textContent.includes("移动")',
              f'311 result{result}: shared normal bag describes pending enchant')
        delta(16, page.evaluate(f'__enchantReceipt({index}).expected_after.material'))
        operation(index, material=True, result=outcome)
        check(f'equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="pending" && !equipmentEnchantUI.operation.observed.target && gameplay.world.inventory.pocket[{target}].option===0',
              f'311 result{result}: material and result alone cannot confirm or destroy target')
        after = page.evaluate('a=>__enchantReceipt(...a).expected_after', [index, 'pending', True, False, outcome])
        delta(target, after['target'])
        check('equipmentEnchantUI.operation.status==="pending" && equipmentEnchantUI.busy',
              f'311 result{result}: target authority projects assets without inventing terminal receipt')
        operation(index, 'confirmed', True, True, outcome)
        asset_check = f'gameplay.world.inventory.pocket[{target}].option===0' if result == 2 else f'!gameplay.world.inventory.pocket[{target}]'
        word = '保持' if result == 2 else '销毁'
        check(f'equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy && gameplay.world.inventory.pocket[16].count===1 && {asset_check} && __calls.length==={index + 1}',
              f'311 result{result}: explicit three-evidence authority confirms one material cost and correct target state')
        check(f'["inventory-status","enchant-status"].every(id=>{{const t=document.getElementById(id).textContent;return t.includes("失败")&&t.includes("{word}")&&!t.includes("整堆移动")}})',
              f'311 result{result}: shared bag and enchant status report the actual failure branch')
        page.locator('#equipment-enchant-panel').screenshot(path=str(out / f'311-result{result}-synthetic.png'))
        page.evaluate('async i=>{__calls[i].resolve(__enchantReceipt(i));await Promise.resolve();await Promise.resolve()}', index)
        check('equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy',
              f'311 result{result}: late HTTP pending cannot replace terminal authority')

    page.evaluate('__seedEnchant(1820)')
    preview(18, 16)
    page.locator('#enchant-confirm').click()
    assert_request(5, 18, 16)
    operation(5, 'conflict', True, False, {'result': 3, 'target_slot': None})
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="conflict" && document.getElementById("enchant-status").textContent.includes("差异") && __calls.length===6 && gameplay.world.inventory.pocket[18].item===201',
          '311 conflict keeps shared ownership without inferring target destruction or resending')
    page.evaluate("""async()=>{
      window.__randomOldStream=worldPreview.live.generation;
      const s=__enchantSnapshot(null,1821);
      s.world.inventory_previous={original_epoch:1820,prior_session:true,operation:__enchantReceipt(5,'conflict',true,false,{result:3,target_slot:null})};
      await __enchantSync(s);
    }""")
    check('!equipmentEnchantUI.busy && equipmentEnchantUI.operation===null && equipmentEnchantUI.previous.operation.status==="conflict" && document.getElementById("enchant-status").textContent.includes("不补记旧请求成功")',
          '311 conflict becomes read-only prior-session history after replacement')
    page.evaluate("""async()=>{
      const operation=__enchantReceipt(5,'confirmed',true,true,{result:3,target_slot:null});
      __calls[5].resolve(operation);await Promise.resolve();await Promise.resolve();
      __enchantEvent({type:'inventory_operation',epoch:1820,operation});
      __enchantEvent({type:'inventory_operation',operation},__randomOldStream);
    }""")
    check('equipmentEnchantUI.operation===null && equipmentEnchantUI.previous.operation.status==="conflict" && gameplay.world.inventory_operation===null && gameplay.world.inventory.pocket[18].item===201 && __calls.length===6',
          '311 late HTTP, old epoch and retired stream cannot leak a destructive result into new session')

    # T826: extend the same controls, request capture and dispatcher for 319 / 201.
    page.evaluate('__seedEnchant(1826)')
    page.locator('#enchant-material').select_option('14')
    check('Array.from(document.getElementById("enchant-target").options).some(o=>o.value==="15") && !Array.from(document.getElementById("enchant-target").options).some(o=>["18","19"].includes(o.value))',
          '319 normal target options admit 201 at 1/1 and exclude ordinary 201 and 5910')
    preview(15, 14)
    check('equipmentEnchantUI.preview.profile.profile_id==="ordinary-option-upgrade-319-v1" && Object.keys(equipmentEnchantUI.preview.profile).length===7 && document.getElementById("enchant-preview").textContent.includes("1 / 等级 1 升级至 1 / 等级 2") && document.getElementById("enchant-preview").textContent.includes("当前材料 2 件 → 1 件")',
          '319 normal preview binds the precise seven-field upgrade profile and one-material cost')
    check('["保留装备","清除附加属性","永久销毁装备","无论结果均消耗材料"].every(t=>document.getElementById("enchant-preview").textContent.includes(t)) && !document.getElementById("enchant-preview").textContent.includes("%") && gameplay.world.inventory.pocket[15].option_level===1 && __calls.length===6',
          '319 preview states all failure risks without guessed probabilities or optimistic assets')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out / '319-preview-synthetic.png'))
    page.locator('#enchant-material').select_option('16')
    check('!equipmentEnchantUI.preview && !equipmentEnchantUI.targetChoice && document.getElementById("enchant-confirm").disabled && !Array.from(document.getElementById("enchant-target").options).some(o=>o.value==="15") && __calls.length===6',
          'switching 319 to 311 clears incompatible target and preview without sending')
    preview(15, 14)
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.busy && !equipmentEnchantUI.preview && __calls.length===6',
          '319 explicit cancellation sends zero POST')

    # A real phase handler calls clear(); the next full sync must require new choices.
    preview(15, 14)
    page.evaluate('__enchantEvent({type:"phase",phase:"reconnecting"})')
    check('equipmentEnchantUI.world===null && !equipmentEnchantUI.preview && !equipmentEnchantUI.materialChoice && !equipmentEnchantUI.targetChoice && document.getElementById("enchant-confirm").disabled && __calls.length===6',
          'normal reconnecting phase clears the unsent upgrade and disables confirmation')
    page.evaluate('__seedEnchant(1826)')
    check('!equipmentEnchantUI.preview && !equipmentEnchantUI.materialChoice && !equipmentEnchantUI.targetChoice && document.getElementById("enchant-confirm").disabled && __calls.length===6',
          'same-epoch full synchronization does not resurrect selection after clear')
    preview(15, 14)
    check('equipmentEnchantUI.preview.expected_target.option_level===1 && !document.getElementById("enchant-confirm").disabled && __calls.length===6',
          'player can explicitly reselect 319 and 201 after clear and authoritative synchronization')
    page.locator('#enchant-cancel').click()

    for index, result in enumerate((1, 2, 3, 4), 6):
        page.evaluate('__seedEnchant(' + str(1830 + result) + ')')
        preview(15, 14)
        page.locator('#enchant-confirm').click(click_count=2, delay=30)
        assert_request(index, 15, 14)
        outcome = {'result': result, 'target_slot': 15 if result == 1 else None}
        operation(index)
        after = page.evaluate('a=>__enchantReceipt(...a).expected_after', [index, 'pending', True, False, outcome])
        delta(14, after['material'])
        operation(index, material=True, result=outcome)
        check(f'equipmentEnchantUI.operation.status==="pending" && equipmentEnchantUI.busy && !equipmentEnchantUI.operation.observed.target && gameplay.world.inventory.pocket[15].option===1 && gameplay.world.inventory.pocket[15].option_level===1 && __calls.length==={index + 1}',
              f'319 result{result}: material plus C4 cannot confirm, clear, upgrade or destroy target')
        delta(15, after['target'])
        check('equipmentEnchantUI.operation.status==="pending" && equipmentEnchantUI.busy && !equipmentEnchantUI.operation.observed.target',
              f'319 result{result}: actual target projection alone cannot invent a terminal receipt')
        operation(index, 'confirmed', True, True, outcome)
        check(f'''(()=>{{const a=__enchantReceipt({index},'confirmed',true,true,{json.dumps(outcome)}).expected_after;
          return equipmentEnchantUI.operation.status==='confirmed' && !equipmentEnchantUI.busy &&
          JSON.stringify(gameplay.world.inventory.pocket[14])===JSON.stringify(a.material) &&
          JSON.stringify(gameplay.world.inventory.pocket[15]??null)===JSON.stringify(a.target) && __calls.length==={index + 1};}})()''',
              f'319 result{result}: explicit three-evidence receipt confirms exact target and material after-images')
        words = {1: ['升级', '附加属性'], 2: ['失败', '保持'], 3: ['失败', '销毁'], 4: ['失败', '清除', '保留']}[result]
        check(f'''['inventory-status','enchant-status'].every(id=>{{const t=document.getElementById(id).textContent;
          return {json.dumps(words, ensure_ascii=False)}.every(w=>t.includes(w))&&!t.includes('整堆移动');}})''',
              f'319 result{result}: shared bag and enchant status report the distinct actual outcome')
        if result == 1:
            check('document.getElementById("enchant-status").textContent.includes("等级 2")',
                  '319 success explicitly shows the achieved option level 2')
        page.locator('#equipment-enchant-panel').screenshot(path=str(out / f'319-result{result}-synthetic.png'))
        page.evaluate('async i=>{__calls[i].resolve(__enchantReceipt(i));await Promise.resolve();await Promise.resolve()}', index)
        check(f'equipmentEnchantUI.operation.status==="confirmed" && equipmentEnchantUI.operation.observed.result.result==={result} && !equipmentEnchantUI.busy && __calls.length==={index + 1}',
              f'319 result{result}: late pending HTTP cannot replace terminal authority or resend')
        page.locator('#enchant-material').select_option('14')
        selectable = 'some' if result == 2 else 'every'
        comparison = '===' if result == 2 else '!=='
        check(f'Array.from(document.getElementById("enchant-target").options).{selectable}(o=>o.value{comparison}"15") && !equipmentEnchantUI.preview && __calls.length==={index + 1}',
              f'319 result{result}: only preserved 1/1 target remains eligible for an explicit new upgrade')
        if result == 4:
            preview(15, 17)
            check('equipmentEnchantUI.preview.expected_target.option===0 && equipmentEnchantUI.preview.expected_target.option_level===0 && equipmentEnchantUI.preview.profile.material_item===875 && __calls.length===10',
                  'cleared 0/0 equipment requires ordinary enchant selection and cannot auto-upgrade again')
        page.locator('#enchant-cancel').click()

    # Preserve unresolved 319 history across replacement; no late clear result leaks.
    page.evaluate('__seedEnchant(1840)')
    preview(15, 14)
    page.locator('#enchant-confirm').click()
    assert_request(10, 15, 14)
    delta(14, page.evaluate('__enchantReceipt(10).expected_after.material'))
    operation(10, 'unconfirmed', True, False)
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="unconfirmed" && gameplay.world.inventory.pocket[15].option_level===1 && __calls.length===11',
          '319 missing result and target stays unresolved without changing equipment or retrying')
    page.evaluate("""async()=>{
      window.__upgradeOldStream=worldPreview.live.generation;
      const s=__enchantSnapshot(null,1841);
      s.world.inventory_previous={original_epoch:1840,prior_session:true,operation:__enchantReceipt(10,'unconfirmed',true,false,null)};
      await __enchantSync(s);
    }""")
    check('!equipmentEnchantUI.busy && equipmentEnchantUI.operation===null && equipmentEnchantUI.previous.operation.status==="unconfirmed" && document.getElementById("enchant-status").textContent.includes("不补记旧请求成功")',
          '319 unresolved history is read-only after epoch replacement')
    page.evaluate("""async()=>{
      const operation=__enchantReceipt(10,'confirmed',true,true,{result:4,target_slot:null});
      __calls[10].resolve(operation);await Promise.resolve();await Promise.resolve();
      __enchantEvent({type:'inventory_operation',epoch:1840,operation});
      __enchantEvent({type:'inventory_operation',operation},__upgradeOldStream);
    }""")
    check('equipmentEnchantUI.operation===null && equipmentEnchantUI.previous.operation.status==="unconfirmed" && gameplay.world.inventory_operation===null && gameplay.world.inventory.pocket[15].option_level===1 && __calls.length===11',
          '319 late HTTP, old epoch and retired stream cannot clear new-session equipment or confirm history')
    # Reuse the normal page and shared transport; new876 receipts come from the
    # production pure model, not the older handwritten three-profile helper.
    page.evaluate('models=>{window.__attackModels=models;window.__attackReceipt=(index,stage)=>({...structuredClone(models[stage]),request_id:__calls[index].body.request_id})}', attack_receipts())
    page.evaluate('()=>__seedEnchant(1860)'); open_bag(); preview(21, 20)
    check('equipmentEnchantUI.preview.profile.material_item===876 && document.getElementById("enchant-preview").textContent.includes("属性 2 / 等级 1") && !document.getElementById("enchant-preview").textContent.includes("随机") && __calls.length===11',
          '876 normal preview uses exact fixed option2 level1 and sends nothing')
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.preview && __calls.length===11', '876 normal cancellation sends zero POST')
    preview(21, 20); page.locator('#enchant-confirm').click(); assert_request(11, 21, 20)
    def attack_stage(stage):
        page.evaluate('stage=>__enchantEvent({type:"inventory_operation",operation:__attackReceipt(11,stage)})', stage)
    attack_stage(0)
    delta(20, page.evaluate('__attackReceipt(11,0).expected_after.material')); attack_stage(1)
    attack_stage(2)
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="pending" && gameplay.world.inventory.pocket[20].count===1 && gameplay.world.inventory.pocket[21].option===0',
          '876 material and C4 evidence do not optimistically alter target or complete')
    delta(21, page.evaluate('__attackReceipt(11,0).expected_after.target')); attack_stage(3)
    check('equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy && gameplay.world.inventory.pocket[21].option===2 && gameplay.world.inventory.pocket[21].option_level===1 && __calls.length===12',
          '876 actual model three-stage synthetic authority reaches normal option2 receipt')
    page.evaluate('async()=>{__calls[11].resolve(__attackReceipt(11,0));await Promise.resolve();await Promise.resolve()}')
    check('equipmentEnchantUI.operation.status==="confirmed" && __calls.length===12', '876 late pending HTTP does not downgrade confirmed SSE or resend')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out / '876-confirmed-synthetic.png'))
    page.evaluate('()=>__seedEnchant(1861)'); preview(21, 20)
    delta(20, page.evaluate('({...__enchantSeed.world.inventory.pocket[20],count:1})'))
    check('!equipmentEnchantUI.preview && document.getElementById("enchant-confirm").disabled && __calls.length===12',
          '876 changed complete material invalidates normal preview without sending')
    page.evaluate('()=>__seedEnchant(1862)'); preview(21, 20)
    page.set_viewport_size({'width':430,'height':932})
    for control in ('enchant-material','enchant-target'):
        box=page.locator('#'+control).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=430, box
    report['checks'].append('876 normal material and target selectors fit430px')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out / '876-preview-narrow-synthetic.png'))
    page.set_viewport_size({'width':1440,'height':1100})
    page.evaluate('models=>{window.__evasionReceipt=(index,stage)=>({...structuredClone(models[stage]),request_id:__calls[index].body.request_id})}', evasion_receipts())
    page.evaluate('()=>__seedEnchant(1870)'); open_bag(); preview(23, 22)
    check('equipmentEnchantUI.preview.profile.material_item===877 && document.getElementById("enchant-preview").textContent.includes("属性 4 / 等级 1") && !document.getElementById("enchant-preview").textContent.includes("随机") && !Array.from(document.getElementById("enchant-target").options).some(o=>o.value==="24") && __calls.length===12',
          '877 normal fixed4/1 preview excludes existing enchanted201 and sends nothing')
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.preview && __calls.length===12', '877 normal cancellation sends zero POST')
    preview(23, 22); page.locator('#enchant-confirm').click(); assert_request(12, 23, 22)
    def evasion_stage(stage):
        page.evaluate('stage=>__enchantEvent({type:"inventory_operation",operation:__evasionReceipt(12,stage)})', stage)
    evasion_stage(0); delta(22, None); evasion_stage(1); evasion_stage(2)
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="pending" && !gameplay.world.inventory.pocket[22] && gameplay.world.inventory.pocket[23].option===0 && gameplay.world.inventory.pocket[24].option===2',
          '877 single-source clearing and C4 leave target pending and old enchanted201 untouched')
    delta(23, page.evaluate('__evasionReceipt(12,0).expected_after.target')); evasion_stage(3)
    check('equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy && gameplay.world.inventory.pocket[23].option===4 && gameplay.world.inventory.pocket[23].option_level===1 && gameplay.world.inventory.pocket[24].option===2 && __calls.length===13',
          '877 production-model three-proof synthetic receipt confirms4/1 without changing existing201')
    page.evaluate('async()=>{__calls[12].resolve(__evasionReceipt(12,0));await Promise.resolve();await Promise.resolve()}')
    check('equipmentEnchantUI.operation.status==="confirmed" && __calls.length===13', '877 late pending cannot downgrade terminal result or resend')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out / '877-confirmed-synthetic.png'))
    page.evaluate('()=>__seedEnchant(1871)'); preview(23, 22)
    delta(23, page.evaluate('({...__enchantSeed.world.inventory.pocket[23],option:2,option_level:1})'))
    check('!equipmentEnchantUI.preview && document.getElementById("enchant-confirm").disabled && __calls.length===13',
          '877 changed complete target invalidates preview with zero POST')
    page.evaluate('()=>__seedEnchant(1872)'); preview(23, 22)
    page.set_viewport_size({'width':430,'height':932})
    for control in ('enchant-material','enchant-target'):
        box=page.locator('#'+control).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=430, box
    report['checks'].append('877 normal material and target selectors fit430px')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out / '877-preview-narrow-synthetic.png'))
    page.set_viewport_size({'width':1440,'height':1100})
    page.evaluate('models=>{window.__strengthReceipt=(index,stage)=>({...structuredClone(models[stage]),request_id:__calls[index].body.request_id})}', strength_receipts())
    page.evaluate('()=>__seedEnchant(1880)'); open_bag(); preview(26, 25)
    check('equipmentEnchantUI.preview.profile.material_item===878 && document.getElementById("enchant-preview").textContent.includes("属性 8 / 等级 1") && !document.getElementById("enchant-preview").textContent.includes("随机") && !Array.from(document.getElementById("enchant-target").options).some(o=>["24","27"].includes(o.value)) && __calls.length===13',
          '878 normal fixed8/1 preview excludes both existing enchanted201 records and sends nothing')
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.preview && __calls.length===13', '878 normal cancellation sends zero POST')
    preview(26,25); page.locator('#enchant-confirm').click(); assert_request(13,26,25)
    def strength_stage(stage):
        page.evaluate('stage=>__enchantEvent({type:"inventory_operation",operation:__strengthReceipt(13,stage)})', stage)
    strength_stage(0); delta(25,None); strength_stage(1); strength_stage(2)
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="pending" && !gameplay.world.inventory.pocket[25] && gameplay.world.inventory.pocket[26].option===0 && gameplay.world.inventory.pocket[24].option===2 && gameplay.world.inventory.pocket[27].option===4',
          '878 material clearing and C4 leave target pending and both old enchanted201 records untouched')
    delta(26,page.evaluate('__strengthReceipt(13,0).expected_after.target')); strength_stage(3)
    check('equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy && gameplay.world.inventory.pocket[26].option===8 && gameplay.world.inventory.pocket[26].option_level===1 && gameplay.world.inventory.pocket[24].option===2 && gameplay.world.inventory.pocket[27].option===4 && __calls.length===14',
          '878 production-model three-proof synthetic receipt confirms8/1 and preserves both old201')
    page.evaluate('async()=>{__calls[13].resolve(__strengthReceipt(13,0));await Promise.resolve();await Promise.resolve()}')
    check('equipmentEnchantUI.operation.status==="confirmed" && __calls.length===14', '878 late pending cannot downgrade terminal result or resend')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out/'878-confirmed-synthetic.png'))
    page.evaluate('()=>__seedEnchant(1881)'); preview(26,25)
    delta(26,page.evaluate('({...__enchantSeed.world.inventory.pocket[26],option:4,option_level:1})'))
    check('!equipmentEnchantUI.preview && document.getElementById("enchant-confirm").disabled && __calls.length===14',
          '878 changed complete target invalidates preview with zero POST')
    page.evaluate('()=>__seedEnchant(1882)'); preview(26,25)
    page.set_viewport_size({'width':430,'height':932})
    for control in ('enchant-material','enchant-target'):
        box=page.locator('#'+control).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=430,box
    report['checks'].append('878 normal material and target selectors fit430px')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out/'878-preview-narrow-synthetic.png'))
    page.set_viewport_size({'width':1440,'height':1100})
    page.evaluate('models=>{window.__agilityReceipt=(index,stage)=>({...structuredClone(models[stage]),request_id:__calls[index].body.request_id})}', agility_receipts())
    page.evaluate('()=>__seedEnchant(1890)'); open_bag(); preview(29, 28)
    check('equipmentEnchantUI.preview.profile.material_item===879 && document.getElementById("enchant-preview").textContent.includes("属性 16 / 等级 1") && !document.getElementById("enchant-preview").textContent.includes("随机") && !Array.from(document.getElementById("enchant-target").options).some(o=>["24","27","30"].includes(o.value)) && __calls.length===14',
          '879 normal fixed16/1 preview excludes three existing enchanted201 records and sends nothing')
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.preview && __calls.length===14', '879 normal cancellation sends zero POST')
    preview(29,28); page.locator('#enchant-confirm').click(); assert_request(14,29,28)
    def agility_stage(stage):
        page.evaluate('stage=>__enchantEvent({type:"inventory_operation",operation:__agilityReceipt(14,stage)})', stage)
    agility_stage(0); delta(28,None); agility_stage(1); agility_stage(2)
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="pending" && !gameplay.world.inventory.pocket[28] && gameplay.world.inventory.pocket[29].option===0 && gameplay.world.inventory.pocket[24].option===2 && gameplay.world.inventory.pocket[27].option===4 && gameplay.world.inventory.pocket[30].option===8',
          '879 material clearing and C4 leave target pending and three old enchanted201 records untouched')
    delta(29,page.evaluate('__agilityReceipt(14,0).expected_after.target')); agility_stage(3)
    check('equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy && gameplay.world.inventory.pocket[29].option===16 && gameplay.world.inventory.pocket[29].option_level===1 && gameplay.world.inventory.pocket[24].option===2 && gameplay.world.inventory.pocket[27].option===4 && gameplay.world.inventory.pocket[30].option===8 && __calls.length===15',
          '879 production-model three-proof synthetic receipt confirms16/1 and preserves three old201')
    page.evaluate('async()=>{__calls[14].resolve(__agilityReceipt(14,0));await Promise.resolve();await Promise.resolve()}')
    check('equipmentEnchantUI.operation.status==="confirmed" && __calls.length===15', '879 late pending cannot downgrade terminal result or resend')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out/'879-confirmed-synthetic.png'))
    page.evaluate('()=>__seedEnchant(1891)'); preview(29,28)
    delta(29,page.evaluate('({...__enchantSeed.world.inventory.pocket[29],option:4,option_level:1})'))
    check('!equipmentEnchantUI.preview && document.getElementById("enchant-confirm").disabled && __calls.length===15',
          '879 changed complete target invalidates preview with zero POST')
    page.evaluate('()=>__seedEnchant(1892)'); preview(29,28)
    page.set_viewport_size({'width':430,'height':932})
    for control in ('enchant-material','enchant-target'):
        box=page.locator('#'+control).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=430,box
    report['checks'].append('879 normal material and target selectors fit430px')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out/'879-preview-narrow-synthetic.png'))
    page.set_viewport_size({'width':1440,'height':1100})
    page.evaluate('models=>{window.__accuracyReceipt=(index,stage)=>({...structuredClone(models[stage]),request_id:__calls[index].body.request_id})}', accuracy_receipts())
    page.evaluate('()=>__seedEnchant(1900)'); open_bag(); preview(32, 31)
    check('equipmentEnchantUI.preview.profile.material_item===880 && document.getElementById("enchant-preview").textContent.includes("属性 32 / 等级 1") && !document.getElementById("enchant-preview").textContent.includes("随机") && !Array.from(document.getElementById("enchant-target").options).some(o=>["24","27","30","33"].includes(o.value)) && __calls.length===15',
          '880 normal fixed32/1 preview excludes four existing enchanted201 records and sends nothing')
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.preview && __calls.length===15', '880 normal cancellation sends zero POST')
    preview(32,31); page.locator('#enchant-confirm').click(); assert_request(15,32,31)
    def accuracy_stage(stage):
        page.evaluate('stage=>__enchantEvent({type:"inventory_operation",operation:__accuracyReceipt(15,stage)})', stage)
    accuracy_stage(0); delta(31,None); accuracy_stage(1); accuracy_stage(2)
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="pending" && !gameplay.world.inventory.pocket[31] && gameplay.world.inventory.pocket[32].option===0 && gameplay.world.inventory.pocket[24].option===2 && gameplay.world.inventory.pocket[27].option===4 && gameplay.world.inventory.pocket[30].option===8 && gameplay.world.inventory.pocket[33].option===16',
          '880 material clearing and C4 leave target pending and four old enchanted201 records untouched')
    delta(32,page.evaluate('__accuracyReceipt(15,0).expected_after.target')); accuracy_stage(3)
    check('equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy && gameplay.world.inventory.pocket[32].option===32 && gameplay.world.inventory.pocket[32].option_level===1 && gameplay.world.inventory.pocket[24].option===2 && gameplay.world.inventory.pocket[27].option===4 && gameplay.world.inventory.pocket[30].option===8 && gameplay.world.inventory.pocket[33].option===16 && __calls.length===16',
          '880 production-model three-proof synthetic receipt confirms32/1 and preserves four old201')
    page.evaluate('async()=>{__calls[15].resolve(__accuracyReceipt(15,0));await Promise.resolve();await Promise.resolve()}')
    check('equipmentEnchantUI.operation.status==="confirmed" && __calls.length===16', '880 late pending cannot downgrade terminal result or resend')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out/'880-confirmed-synthetic.png'))
    page.evaluate('()=>__seedEnchant(1901)'); preview(32,31)
    delta(32,page.evaluate('({...__enchantSeed.world.inventory.pocket[32],option:4,option_level:1})'))
    check('!equipmentEnchantUI.preview && document.getElementById("enchant-confirm").disabled && __calls.length===16',
          '880 changed complete target invalidates preview with zero POST')
    page.evaluate('()=>__seedEnchant(1902)'); preview(32,31)
    page.set_viewport_size({'width':430,'height':932})
    for control in ('enchant-material','enchant-target'):
        box=page.locator('#'+control).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=430,box
    report['checks'].append('880 normal material and target selectors fit430px')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out/'880-preview-narrow-synthetic.png'))
    page.set_viewport_size({'width':1440,'height':1100})
    page.evaluate('models=>{window.__wisdomReceipt=(index,stage)=>({...structuredClone(models[stage]),request_id:__calls[index].body.request_id})}', wisdom_receipts())
    page.evaluate('()=>__seedEnchant(1910)'); open_bag(); preview(35, 34)
    check('equipmentEnchantUI.preview.profile.material_item===881 && document.getElementById("enchant-preview").textContent.includes("属性 64 / 等级 1") && !document.getElementById("enchant-preview").textContent.includes("随机") && !Array.from(document.getElementById("enchant-target").options).some(o=>["24","27","30","33","36"].includes(o.value)) && __calls.length===16',
          '881 normal fixed64/1 preview excludes five existing enchanted201 records and sends nothing')
    page.locator('#enchant-cancel').click()
    check('!equipmentEnchantUI.preview && __calls.length===16', '881 normal cancellation sends zero POST')
    preview(35,34); page.locator('#enchant-confirm').click(); assert_request(16,35,34)
    def wisdom_stage(stage):
        page.evaluate('stage=>__enchantEvent({type:"inventory_operation",operation:__wisdomReceipt(16,stage)})', stage)
    wisdom_stage(0); delta(34,None); wisdom_stage(1); wisdom_stage(2)
    check('equipmentEnchantUI.busy && equipmentEnchantUI.operation.status==="pending" && !gameplay.world.inventory.pocket[34] && gameplay.world.inventory.pocket[35].option===0 && gameplay.world.inventory.pocket[24].option===2 && gameplay.world.inventory.pocket[27].option===4 && gameplay.world.inventory.pocket[30].option===8 && gameplay.world.inventory.pocket[33].option===16 && gameplay.world.inventory.pocket[36].option===32',
          '881 material clearing and C4 leave target pending and five old enchanted201 records untouched')
    delta(35,page.evaluate('__wisdomReceipt(16,0).expected_after.target')); wisdom_stage(3)
    check('equipmentEnchantUI.operation.status==="confirmed" && !equipmentEnchantUI.busy && gameplay.world.inventory.pocket[35].option===64 && gameplay.world.inventory.pocket[35].option_level===1 && gameplay.world.inventory.pocket[24].option===2 && gameplay.world.inventory.pocket[27].option===4 && gameplay.world.inventory.pocket[30].option===8 && gameplay.world.inventory.pocket[33].option===16 && gameplay.world.inventory.pocket[36].option===32 && __calls.length===17',
          '881 production-model three-proof synthetic receipt confirms64/1 and preserves five old201')
    page.evaluate('async()=>{__calls[16].resolve(__wisdomReceipt(16,0));await Promise.resolve();await Promise.resolve()}')
    check('equipmentEnchantUI.operation.status==="confirmed" && __calls.length===17', '881 late pending cannot downgrade terminal result or resend')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out/'881-confirmed-synthetic.png'))
    page.evaluate('()=>__seedEnchant(1911)'); preview(35,34)
    delta(35,page.evaluate('({...__enchantSeed.world.inventory.pocket[35],option:4,option_level:1})'))
    check('!equipmentEnchantUI.preview && document.getElementById("enchant-confirm").disabled && __calls.length===17',
          '881 changed complete target invalidates preview with zero POST')
    page.evaluate('()=>__seedEnchant(1912)'); preview(35,34)
    page.set_viewport_size({'width':430,'height':932})
    for control in ('enchant-material','enchant-target'):
        box=page.locator('#'+control).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=430,box
    report['checks'].append('881 normal material and target selectors fit430px')
    page.locator('#equipment-enchant-panel').screenshot(path=str(out/'881-preview-narrow-synthetic.png'))
    report['synthetic_posts'] = page.evaluate('__calls.map(({path,body})=>({path,body}))')
    report['synthetic_refreshes'] = page.evaluate('__reads')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    return run_page(args.output, 't797-enchant-browser',
                    [str(Path(__file__).relative_to(ROOT)), HISTORY, 'gateway/enchant_profiles.py', 'gateway/equipment_enchant.py'], verify)


if __name__ == '__main__':
    raise SystemExit(main())
