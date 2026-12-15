"""Normal player panels, deterministic gateway clock. No API or game service."""
import argparse
import json
from experience_controls import front, close, SOURCE
from offline_page import ROOT, run_page
from test_fireball_offline import SETUP, HISTORY
from test_world_shell_offline import VIEWPORTS

SEED = SETUP.replace('await __seedFire();', """
  s.self_effect_capabilities={profiles:[
    {skill:1,level:2,target:'self',mp_cost:12,effect:1,cooldown_ms:4500,duration_ms:3000},
    {skill:3,level:1,target:'self',mp_cost:10,effect:3,cooldown_ms:4000,duration_ms:3500}]};
  w.skills=w.skills.filter(r=>![1,3].includes(r.skill));
  w.skills.push({skill:1,level:2,allocated_sp:8},{skill:3,level:1,allocated_sp:4});
  w.skill_effects={epoch:s.epoch,kind:3,entity:w.player.entity_id,complete:true,effects:[],known_absent:[]};
  window.__now=1000;
  live.bridgeNow=()=>__now;
  s.skill_cooldown_until=0;
  await __seedFire();""").replace('· 火球术 ·','· 共享冷却 ·')


def verify(page,out,report):
    state = next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
    report.update(synthetic=True,live=False)
    choice=page.locator('#self-evasion-choice')
    select=page.locator('#self-evasion-select')
    cast=page.locator('#self-evasion-cast')
    status=page.locator('#self-evasion-status')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        page.evaluate(SEED,state)
        page.wait_for_load_state('networkidle')
        front(page,'system-panel')
        page.locator('#quickbar-source').select_option('skill:3:0')
        page.locator('#quickbar-target').select_option('0')
        page.locator('#quickbar-bind').click()
        close(page,'system-panel')
        front(page,'skills-panel')
        choice.select_option('3:1')
        select.click()
        assert cast.is_enabled()
        assert page.evaluate("""()=>{
            const s={epoch:__fireState.epoch,kind:'self_heal',status:'confirmed'};
            for(const operation of [null,s,{...s,request_id:' '},{...s,request_id:'old',epoch:s.epoch-1}])
                __fireEvent({type:'skill_operation',skill_cooldown_until:99999,operation});
            return !worldPreview.liveWorld.skill_operation&&ownerSkillCooldown.remaining()===0&&!!selfEvasionUI.preview;
        }""")
        page.evaluate("""()=>__fireEvent({type:'skill_operation',skill_cooldown_until:5500,
            operation:{epoch:__fireState.epoch,kind:'self_heal',request_id:'cooldown-probe',status:'confirmed'}})""")
        assert select.is_disabled() and cast.is_disabled()
        assert '共享冷却剩余 5 秒' in status.inner_text()
        assert page.evaluate("""()=>{
            __fireEvent({type:'skill_operation',skill_cooldown_until:99999,operation:null});
            return worldPreview.liveWorld.skill_operation.request_id==='cooldown-probe'&&ownerSkillCooldown.remaining()===4500;
        }""")
        assert page.evaluate('!selfEvasionUI.preview')
        close(page,'skills-panel')
        page.evaluate("""async()=>{
            __now=4750;__fireState.skill_cooldown_until=5500;
            __fireState.last_event_id=worldPreview.live.lastId+1;await __seedFire();
        }""")
        page.locator('#world').focus()
        page.keyboard.press('F1')
        assert page.evaluate('!selfEvasionUI.preview&&!__calls.length')
        front(page,'skills-panel')
        assert choice.input_value()=='3:1' and select.is_disabled()
        assert '共享冷却剩余 1 秒' in status.inner_text()
        select.scroll_into_view_if_needed()
        assert select.evaluate("""el=>{const b=el.getBoundingClientRect();
            return !scrollY&&document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)===el}""")
        page.screenshot(path=out/f'{width}-blocked.png')
        page.evaluate('window.__now=5500')
        page.wait_for_function('!document.querySelector("#self-evasion-select").disabled',timeout=1800)
        assert cast.is_disabled() and '冷却剩余' not in status.inner_text()
        close(page,'skills-panel')
        page.locator('#world').focus()
        page.keyboard.press('F1')
        assert cast.is_visible() and cast.is_enabled()
        assert page.evaluate('selfEvasionUI.preview?.profile.skill===3&&!__calls.length')
        page.screenshot(path=out/f'{width}-fresh.png')
        page.locator('#self-evasion-cancel').click()
        close(page,'skills-panel')
        assert page.evaluate('!selfEvasionUI.preview&&!__calls.length&&!scrollY')
        report['checks'].append(dict(width=width,height=height,blocked=True,restored=True,posts=0))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'owner-cooldown-',(SOURCE,HISTORY,__file__,
        'tests/browser/test_fireball_offline.py','tests/browser/test_world_shell_offline.py'),verify))
