"""T966 normal I/F1 and real refresh lifecycle with synthetic state and no API."""
import argparse
import json
from experience_controls import front, close, SOURCE
from offline_page import ROOT, run_page
from test_owner_speed_offline import SETUP, HISTORY


def verify(page, out, report):
    report.update(synthetic_state=True, actual_game_server=False,
        limits=['Synthetic HTTP-first scheduling reproduces the actual01 UI symptom; actual01 did not log HTTP/SSE delivery order.',
                'No game API, new live cast, persistence or original visual proof.'])
    state = next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step'] == 'recovered')
    setup = SETUP.replace('LEVEL', '3').replace('COST', '70').replace('COOLDOWN', '25000').replace('DURATION', '480000')
    # Both options are essential: the previous speed-only fixture hid fallback to 1.
    setup = setup.replace('await __seedFire();window.__calls=[];', """
      s.self_effect_capabilities.profiles.unshift({skill:1,level:7,target:'self',mp_cost:55,effect:1,cooldown_ms:5000,duration_ms:4500});
      w.skills=w.skills.filter(r=>r.skill!==1);w.skills.unshift({skill:1,level:7,allocated_sp:60});
      await __seedFire();window.__calls=[];""")
    page.evaluate(setup, state)
    page.wait_for_load_state('networkidle')

    def check(js, label):
        assert page.evaluate(js), label
        report['checks'].append(label)

    page.evaluate("""()=>{
      const live=worldPreview.live;
      live.refresh=LiveConnection.prototype.refresh.bind(live);
      live.openEvents=()=>{__reads++}; // Preserve real close/phase; never create EventSource.
      window.__restoreSelection=async op=>{
        const s=structuredClone(__fireState);s.last_event_id=Math.max(live.lastId,selfEvasionUI.eventId)+10;
        s.world.skill_operation=op;s.world.player.stats[11]=30;
        s.world.skill_effects={epoch:s.epoch,kind:3,entity:s.world.player.entity_id,complete:true,effects:[{skill:28,effect:13}],known_absent:[]};
        s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();
        await live.sync(s,live.generation);worldPreview.setPaused(true);
      };
    }""")
    if page.locator('#skills-panel').is_visible():
        page.locator('#skills-toggle').click()
    page.locator('#skills-toggle').focus(); page.keyboard.press('i')
    check('!document.getElementById("skills-panel").hidden', 'normal I opens skill panel')
    close(page,'skills-panel')
    front(page,'system-panel')
    page.locator('#quickbar-source').select_option('skill:28:0')
    page.locator('#quickbar-target').select_option('0'); page.locator('#quickbar-bind').click()
    close(page,'system-panel')
    page.locator('#world').focus()
    page.keyboard.press('F1')
    check('selfEvasionUI.selectedKey==="28:3" && selfEvasionUI.preview?.profile.skill===28 && __calls.length===0', 'normal F1 chooses 28 without POST')
    page.locator('#self-evasion-cancel').click()
    page.locator('#self-evasion-cancel').blur(); page.keyboard.press('F1')
    page.locator('#self-evasion-cast').click()
    page.evaluate("async()=>{__calls[0].resolve({status:'pending'});await Promise.resolve();await Promise.resolve()}")
    check('__reads===1 && !worldPreview.live.ready && !selfEvasionUI.preview && __calls.length===1', 'HTTP first invokes real reconnect and clears preview once')
    page.evaluate("async()=>{window.__confirmed=__receipt('confirmed');await __restoreSelection(__confirmed)}")
    check('worldPreview.live.ready && selfEvasionUI.selectedKey==="28:3" && document.getElementById("self-evasion-choice").value==="28:3" && !selfEvasionUI.preview && !selfEvasionUI.busy && __calls.length===1', 'same owner snapshot keeps 28 selected without replay')
    check('document.getElementById("self-evasion-status").textContent.includes("25 秒") && document.getElementById("self-evasion-status").textContent.includes("8 分钟") && document.getElementById("self-evasion-status").textContent.includes("速攻术效果生效中")', 'confirmed 28 shows its configuration and current effect')
    page.locator('#self-evasion-panel').screenshot(path=str(out/'selection-confirmed.png'))
    page.locator('#self-evasion-choice').select_option('1:7')
    page.evaluate("async()=>{__fireEvent({type:'skill_operation',operation:__confirmed});worldPreview.live.refresh();await __restoreSelection(__confirmed)}")
    check('selfEvasionUI.selectedKey==="1:7" && !selfEvasionUI.preview && __calls.length===1 && __reads===2', 'explicit user change survives duplicate receipt and refresh')
    check('document.getElementById("self-evasion-status").textContent.includes("施放收据：速攻术 · 3 级 · 70 MP") && document.getElementById("self-evasion-status").textContent.includes("当前选择：回避术 · 7 级")', 'receipt and selected skill are explicitly named')
    page.locator('#self-evasion-panel').screenshot(path=str(out/'selection-user-change.png'))
    page.evaluate("""async()=>{
      worldPreview.live.refresh();__fireState.epoch++;__fireState.world.map_collision.epoch=__fireState.epoch;
      await __restoreSelection({...__confirmed,prior_session:true});
    }""")
    check('!selfEvasionUI.operation && selfEvasionUI.previousOperation?.skill===28 && !selfEvasionUI.preview && !selfEvasionUI.busy && __calls.length===1', 'cross epoch receipt is history only and cannot replay')
    page.set_viewport_size(dict(width=430, height=932))
    page.locator('#self-evasion-panel').screenshot(path=str(out/'selection-mobile-history.png'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True)
    args = p.parse_args()
    raise SystemExit(run_page(args.output, 't966', (__file__, HISTORY, SOURCE,
        'tests/browser/test_owner_speed_offline.py', 'tests/browser/test_fireball_offline.py'), verify))
