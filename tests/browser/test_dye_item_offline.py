"""T789 normal-page dye wiring; synthetic authority, real local avatar images.

Import is inert. Only root runs Chrome after the shared asset build is stable.
No live gateway, account, configuration, FC packet parser, or server use here.
"""
import argparse
import json
import sys
from pathlib import Path
from offline_page import ROOT, run_page

sys.path.insert(0, str(ROOT / 'gateway'))
from dye_profiles import dye_profiles

HISTORY = 'docs/evidence/t774-area-stun-actual01/report.json'
SETUP = r'''async s=>{
 const live=worldPreview.live;window.__dyeState=structuredClone(s);
 const w=__dyeState.world;__dyeState.epoch=1789;
 w.map_collision.epoch=1789;w.skill_effects.epoch=1789;
 w.player.name='OFFLINE SYNTHETIC DYE';w.player.color=8569;
 w.skill_operation=null;w.inventory_operation=null;w.inventory_previous=null;
 w.entities={};w.drops={};w.combat.target=null;
 // These are synthetic ordinary sources, not newly observed T774 assets.
 for(const [slot,item] of [[17,806],[19,807]])w.inventory.pocket[slot]={slot,item,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 window.__seedDye=async()=>{
  const s=structuredClone(__dyeState);s.world.clock.received_ms=performance.now();
  for(const u of s.latest)u.received_ms=performance.now();
  live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 };
 await __seedDye();window.__calls=[];window.__reads=0;
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__reads++;return Promise.resolve()};
 window.__dyeEvent=(e,generation=live.generation)=>live.event({epoch:live.epoch,id:Math.max(live.lastId,dyeItemUI.eventId||0)+1,...e},generation);
 window.__dyeReceipt=(status='pending',source=false,color=null)=>{
  const b=__calls.at(-1).body;
  return {kind:'use_dye',request_id:b.request_id,source_slot:b.source_slot,item:structuredClone(b.expected),
   profile_id:'ordinary-dye-'+b.expected.item+'-v1',status,state_before:{color:b.expected_color},
   expected_after:{color:23017},observed:{source,color}};
 };
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 染色 · 无实服消费';
 banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('bag-panel').prepend(banner);
}'''


def verify(page, out, report):
    state = next(x['state'] for x in json.loads((ROOT / HISTORY).read_text())['steps']
                 if x['step'] == 'pre_logout')
    state['dye_item_capabilities'] = {'profiles': dye_profiles()}
    report.update(synthetic_dye_sources_fc_85_receipts=True, history_step='pre_logout',
                  avatar_renders=[], limits=[
                      'T774 historical state is a seed only; 806/807 sources and all current FC/85/receipts are synthetic.',
                      'Events enter production LiveConnection.event, not the gateway wire parser.',
                      'Real local exported atlas loading/selection is checked; no original Windows pixel comparison.',
                      'No real consumption, refusal, reconnect, persistence or live server evidence.'])

    def check(js, label):
        assert page.evaluate(js), label
        report['checks'].append(label)

    def open_bag():
        if page.locator('#bag-panel').is_hidden():
            page.locator('[data-panel-target="bag-panel"]').click()

    def preview(slot):
        page.locator(f'#bag-grid [data-slot="{slot}"]').click()
        page.locator('#inventory-use-dye').click()

    def avatar(color):
        key = f'0:9315:9001:{color}'
        # Same real-image acceptance interface as test_hair_avatar_offline.
        page.wait_for_function('''key=>liveAvatar.selectionKey===key &&
          liveAvatar.current===LRMM_AVATARS[key] && liveAvatar.current?.supported &&
          liveAvatar.current.render_profile==='hair-layer4-v2' &&
          liveAvatar.image?.complete && liveAvatar.image.naturalWidth>0''', arg=key)
        result = page.evaluate('''key=>({key,atlas:liveAvatar.current.atlas,
          color:liveAvatar.current.color,profile:liveAvatar.current.render_profile,
          width:liveAvatar.image.naturalWidth,height:liveAvatar.image.naturalHeight})''', key)
        report['avatar_renders'].append(result)
        report['checks'].append(f'actual exported avatar image selected: {key}')

    page.evaluate(SETUP, state)
    open_bag()
    avatar(8569)
    preview(17)
    check('dyeItemUI.preview.expected.item===806 && dyeItemUI.preview.expected_color===8569 && __calls.length===0',
          'normal bag 806 source opens same-color preview without POST')
    check('document.getElementById("dye-item-preview").textContent.includes("相同发色，仍会消耗 1 件") && gameplay.world.player.color===8569',
          'same-color preview explicitly warns about one-item consumption without recoloring')
    check('!!worldPreview.petHealGate() && !!worldPreview.selfEvasionGate() && !!worldPreview.storageGate() && !inventoryDragUI.allowed()',
          'dye preview blocks sibling skill, storage and inventory drag operations')
    check('worldPreview.dyeItemGate()==="" && !document.getElementById("dye-item-confirm").disabled',
          'dye preview does not deadlock its own confirmation')
    check('["/api/inventory/use-stat","/api/inventory/move","/api/shop/buy-one","/api/equipment/equip"].every(path=>{try{worldPreview.live.beforePost(path);return false}catch(e){return e.serverRejected===true}})',
          'shared POST gate rejects sibling economic operations during dye preview')
    page.locator('#bag-panel').screenshot(path=str(out / 'same-color-preview.png'))
    page.locator('#dye-item-cancel').click()
    check('!dyeItemUI.busy && __calls.length===0', 'explicit cancel sends no request')
    preview(17)
    page.locator('[data-panel-close="bag-panel"]').click()
    check('!dyeItemUI.preview && !dyeItemUI.busy && __calls.length===0',
          'closing bag cancels an unsent preview with zero POST')
    open_bag()
    preview(19)
    check('dyeItemUI.preview.expected.item===807 && gameplay.world.player.color===8569',
          '807 brown preview retains authoritative original color')
    page.locator('#dye-item-confirm').click()
    check('''(()=>{const b=__calls[0]?.body;return __calls.length===1 && __calls[0].path==='/api/inventory/use-dye' &&
      Object.keys(b).sort().join(',')==='epoch,expected,expected_color,request_id,source_slot' &&
      b.epoch===1789 && b.source_slot===19 && b.expected.item===807 && b.expected_color===8569 &&
      JSON.stringify(b.expected)===JSON.stringify(__dyeState.world.inventory.pocket[19]) &&
      gameplay.world.inventory.pocket[19].count===1 && gameplay.world.player.color===8569})()''',
          'one exact dye request leaves source and color unchanged until authority')
    page.evaluate('__dyeEvent({type:"inventory_operation",operation:__dyeReceipt()})')
    page.locator('[data-panel-close="bag-panel"]').click()
    check('dyeItemUI.busy && !!dyeItemUI.flight && dyeItemUI.operation.status==="pending" && __calls.length===1',
          'closing bag preserves already submitted unresolved operation')
    open_bag()
    page.evaluate('__dyeEvent({type:"character_color",channel:0,color:23017})')
    check('gameplay.world.player.color===23017 && dyeItemUI.world.player.color===23017 && dyeItemUI.operation.status==="pending" && gameplay.world.inventory.pocket[19].count===1',
          'FC immediately projects color but cannot confirm consumption')
    avatar(23017)
    page.evaluate('__dyeEvent({type:"inventory_operation",operation:__dyeReceipt("pending",false,23017)})')
    check('dyeItemUI.operation.observed.color===23017 && !dyeItemUI.operation.observed.source && dyeItemUI.busy',
          'color-only receipt remains pending')
    page.evaluate('__dyeEvent({type:"inventory_delta",slot:19,item:null,before:__calls[0].body.expected})')
    check('!gameplay.world.inventory.pocket[19] && dyeItemUI.operation.status==="pending"',
          '85 source clear projects inventory but does not synthesize a success receipt')
    page.evaluate('__dyeEvent({type:"inventory_operation",operation:__dyeReceipt("confirmed",true,23017)})')
    check('dyeItemUI.operation.status==="confirmed" && dyeItemUI.operation.observed.source && dyeItemUI.operation.observed.color===23017 && !dyeItemUI.busy',
          'explicit current receipt with both observations confirms dye use')
    page.evaluate('async()=>{__calls[0].resolve(__dyeReceipt());await Promise.resolve();await Promise.resolve()}')
    check('dyeItemUI.operation.status==="confirmed" && gameplay.world.player.color===23017 && !gameplay.world.inventory.pocket[19] && __calls.length===1 && __reads===0',
          'late pending HTTP cannot roll back authority, refresh or resend')
    check('document.getElementById("dye-item-panel").contains(document.getElementById("dye-item-confirm")) && !document.getElementById("pet-stat-item-panel").contains(document.getElementById("dye-item-confirm"))', 'hair dye controls are separate from pet medicine')
    page.locator('#bag-panel').screenshot(path=str(out / 'confirmed-synthetic.png'))

    page.evaluate('__seedDye()')
    avatar(8569)
    preview(19)
    page.evaluate('__dyeEvent({type:"inventory_delta",slot:19,item:{...gameplay.world.inventory.pocket[19],option:1}})')
    check('!dyeItemUI.preview && document.getElementById("dye-item-confirm").disabled && __calls.length===1',
          'changed source invalidates an unsent dye confirmation')
    page.evaluate('__seedDye()')
    preview(19)
    page.evaluate('__dyeEvent({type:"character_color",channel:0,color:23017})')
    check('!dyeItemUI.preview && document.getElementById("dye-item-confirm").disabled && __calls.length===1',
          'changed authoritative owner color invalidates an unsent confirmation')
    avatar(23017)
    for name, event, stale_generation in [
        ('old epoch', {'epoch': 1788, 'channel': 0, 'color': 8569}, False),
        ('old stream envelope', {'stream': -1, 'channel': 0, 'color': 8569}, False),
        ('old callback generation', {'channel': 0, 'color': 8569}, True),
        ('unknown channel', {'channel': 1, 'color': 8569}, False),
        ('negative color', {'channel': 0, 'color': -1}, False),
        ('overflow color', {'channel': 0, 'color': 65536}, False),
        ('string color', {'channel': 0, 'color': '8569'}, False),
    ]:
        page.evaluate('liveAvatar.__testRevision=liveAvatar.selectionRevision')
        page.evaluate('''({event,stale})=>__dyeEvent({type:'character_color',...event},
          worldPreview.live.generation-(stale?1:0))''', {'event': event, 'stale': stale_generation})
        check('gameplay.world.player.color===23017 && liveAvatar.selectionKey==="0:9315:9001:23017" && liveAvatar.selectionRevision===liveAvatar.__testRevision',
              f'{name} FC event cannot change owner color or avatar selection')
    page.evaluate('__seedDye()')
    preview(19)
    page.evaluate('window.dispatchEvent(new Event("pagehide"))')
    check('dyeItemUI.world===null && !dyeItemUI.preview && document.getElementById("dye-item-confirm").disabled && __calls.length===1',
          'pagehide clears unsent context without submitting or resending')
    report['synthetic_posts'] = page.evaluate('__calls.map(({path,body})=>({path,body}))')
    report['synthetic_refreshes'] = page.evaluate('__reads')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    return run_page(args.output, 't789-dye-browser-',
                    [str(Path(__file__).relative_to(ROOT)), HISTORY, 'gateway/dye_profiles.py'], verify)


if __name__ == '__main__':
    raise SystemExit(main())
