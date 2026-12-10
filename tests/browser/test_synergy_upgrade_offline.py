"""Normal page with synthetic1018 assets and production model receipts; no live IO."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from offline_page import ROOT, run_page
import test_equipment_enchant_offline as old
sys.path.insert(0, str(ROOT/'gateway'))
from synergy_upgrade import SynergyUpgrade, synergy_capability, synergy_result


def stages(request, code):
    m, t = request['expected_material'], request['expected_target']
    pocket = {str(m['slot']): deepcopy(m), str(t['slot']): deepcopy(t)}
    op = SynergyUpgrade(request['request_id'], m['slot'], m, t['slot'], t, pocket)
    result = [op.public()]
    op.observe_result(pocket, synergy_result(bytes((0xc4, code, 2, t['slot']))));result.append(op.public())
    pocket[str(m['slot'])] = deepcopy(op.public()['expected_after']['material'])
    op.observe(pocket, m['slot']);result.append(op.public())
    pocket[str(t['slot'])] = deepcopy(op.public()['expected_after']['target'])
    op.observe(pocket, t['slot']);result.append(op.public())
    assert result[-1]['status'] == 'confirmed'
    return result


def verify(page, out, report):
    state = next(x['state'] for x in json.loads((ROOT/old.HISTORY).read_text())['steps'] if x['step']=='pre_logout')
    state['synergy_upgrade_capability'] = synergy_capability()
    state['enchant_capability'] = old.enchant_capability()
    state['enchant_capabilities'] = old.enchant_capabilities()
    # T774 predates the current public entry field. Explicit synthetic entry,
    # matching the existing offline collision seed; not historical evidence.
    state['entry_generation'] = 1
    source = dict(slot=25, item=1018, count=2, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)
    target = dict(slot=26, item=9004, count=1, option=8, option_level=10, duration=0, synergy=194, synergy_level=24)
    state['world']['inventory']['pocket'].update({'25':source, '26':target})
    # Explicit synthetic stationary owner for the current shared write gate.
    owner=next(u for u in state['latest'] if u['slot']==0)
    owner.update(target=deepcopy(owner['cell']),position_valid=True,position_requires_resync=False)
    report.update(synthetic_assets=True, actual_game_server=False, limits=['Historical T774 is only a seed; all1018/9004 assets and responses are synthetic.', 'Normal DOM/LiveConnection/shared gates with production SynergyUpgrade public receipts, no real random result, reconnect or persistence.'])
    def check(js,label):
        assert page.evaluate(js),label
        report['checks'].append(label)
    def preview():
        page.locator('#synergy-material').select_option('25')
        page.locator('#synergy-target').select_option('26')
        page.locator('#synergy-select').click()
    def event(operation):
        page.evaluate("o=>__synergyEvent({type:'inventory_operation',operation:o})",operation)
    page.evaluate(old.SETUP,state)
    page.evaluate("""()=>{
      window.__synergyEvent=e=>worldPreview.live.event({epoch:worldPreview.live.epoch,id:Math.max(worldPreview.live.lastId,synergyUpgradeUI.eventId||0)+1,...e},worldPreview.live.generation);
      document.querySelector('#synergy-upgrade-panel').insertAdjacentHTML('afterbegin','<p style="background:#8b1616;color:white">OFFLINE / SYNTHETIC · 1018 → 9004 · 无实服消费</p>');
    }""")
    if page.locator('#bag-panel').is_hidden():page.locator('[data-panel-target="bag-panel"]').click()
    report['initial_gate']=page.evaluate('synergyUpgradeUI.gate()')
    check("!!synergyUpgradeUI && !!synergyUpgradeUI.getCapability() && document.getElementById('synergy-select').disabled",'normal component and exact capability attached')
    preview()
    check("synergyUpgradeUI.busy && !document.getElementById('synergy-confirm').disabled && document.getElementById('synergy-preview').textContent.includes('降')",'normal preview shows possible downgrade')
    check("(()=>{try{worldPreview.live.beforePost('/api/inventory/enchant');return false}catch(e){return e.serverRejected===true}})()",'synergy preview owns shared gate against old enchant')
    page.locator('#synergy-cancel').click()
    check("__calls.length===0&&!synergyUpgradeUI.busy",'normal cancellation sends nothing')
    fixtures=[]
    for code,epoch in ((0,1798),(2,1799)):
        page.evaluate('e=>__seedEnchant(e)',epoch)
        preview();page.locator('#synergy-confirm').click()
        index=len(fixtures)
        request=page.evaluate('i=>__calls[i].body',index)
        assert page.evaluate('i=>__calls[i].path',index)=='/api/inventory/synergy-upgrade'
        assert set(request)=={'epoch','request_id','material_slot','target_slot','expected_material','expected_target'}
        assert request['expected_material']==source and request['expected_target']==target
        chain=stages(request,code);fixtures.append(chain)
        for op in chain[:2]:event(op)
        check('synergyUpgradeUI.busy&&synergyUpgradeUI.operation.status==="pending"','C4 alone cannot complete or release lock')
        page.evaluate("x=>__synergyEvent({type:'inventory_delta',slot:25,item:x})",chain[2]['expected_after']['material']);event(chain[2])
        check('synergyUpgradeUI.busy','source consumption alone remains pending')
        page.evaluate("x=>__synergyEvent({type:'inventory_delta',slot:26,item:x})",chain[3]['expected_after']['target']);event(chain[3])
        check('synergyUpgradeUI.operation.status==="confirmed"&&!synergyUpgradeUI.busy','ordered full model receipt settles normal UI')
        word='降低' if code==2 else '提升'
        component_word='降级' if code==2 else '升级'
        check(f"document.getElementById('inventory-status').textContent.includes('{word}')&&document.getElementById('synergy-status').textContent.includes('{component_word}')",'page and component show actual '+word)
        page.evaluate("a=>{const s=__enchantSnapshot(a);s.last_event_id=Math.max(worldPreview.live.lastId,synergyUpgradeUI.eventId);return __enchantSync(s)}",chain[-1])
        check('synergyUpgradeUI.operation.status==="confirmed"&&!synergyUpgradeUI.busy','same-session snapshot retains terminal receipt')
        page.evaluate('a=>__calls[a.i].resolve(a.o)',{'i':index,'o':chain[0]})
        page.wait_for_timeout(30)
        check(f'__calls.length==={index+1}&&synergyUpgradeUI.operation.status==="confirmed"&&!synergyUpgradeUI.busy','late pending HTTP cannot replace completed receipt')
    page.locator('#synergy-upgrade-panel').scroll_into_view_if_needed()
    page.screenshot(path=str(out/'synergy-desktop.png'))
    page.set_viewport_size({'width':430,'height':900})
    page.locator('#synergy-upgrade-panel').scroll_into_view_if_needed()
    page.screenshot(path=str(out/'synergy-mobile.png'))
    (out/'model-fixtures.json').write_text(json.dumps(fixtures,ensure_ascii=False,indent=2)+'\n')
    check('document.documentElement.scrollWidth<=innerWidth+1','mobile page fits viewport')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    return run_page(str(a.output),'t1217-synergy-browser',[str(Path(__file__).relative_to(ROOT)),old.HISTORY,
        'tests/browser/test_equipment_enchant_offline.py','gateway/synergy_upgrade.py','gateway/equipment_profiles.py'],verify)
if __name__=='__main__':raise SystemExit(main())
