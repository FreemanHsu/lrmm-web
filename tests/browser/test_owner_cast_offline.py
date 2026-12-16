"""Synthetic high-owner previews on the ordinary skill panel and F1."""
import argparse
import json
from experience_controls import front, close, SOURCE
from offline_page import ROOT, run_page
from test_fireball_offline import SETUP as FIRE, HISTORY
from test_monster_stun_offline import SETUP as STUN

SOURCES = (SOURCE, HISTORY, 'tests/browser/test_fireball_offline.py',
           'tests/browser/test_monster_stun_offline.py', __file__)


def verify(page, out, report):
    state = next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
    report.update(synthetic=True, player_time_seconds=0)
    for width, height in [(1280,720), (1366,768), (1440,900), (1920,1080)]:
        page.set_viewport_size(dict(width=width, height=height))
        for setup, skill, prefix, ui, owner in [(FIRE, 8, 'fireball', 'fireballUI', 8191),
                                                 (STUN, 4, 'monster-stun', 'monsterStunUI', 1024)]:
            world = state['world']
            world['player']['entity_id'] = world['skill_effects']['entity'] = owner
            page.evaluate(setup, state)
            page.wait_for_load_state('networkidle')
            front(page,'skills-panel')
            pick = page.locator(f'#{prefix}-select')
            confirm = page.locator(f'#{prefix}-confirm')
            assert pick.is_enabled(), (width, prefix, 'selection')
            pick.click()
            assert page.evaluate(f'{ui}.preview?.actor==={owner} && !__calls.length'), (width, prefix, 'caster')
            assert confirm.is_visible() and confirm.is_enabled(), (width, prefix, 'panel')
            page.locator(f'#{prefix}-cancel').click()
            close(page,'skills-panel')
            front(page,'system-panel')
            page.locator('#quickbar-source').select_option(f'skill:{skill}:0')
            page.locator('#quickbar-target').select_option('0')
            page.locator('#quickbar-bind').click()
            close(page,'system-panel')
            page.locator('#world').focus()
            page.keyboard.press('F1')
            assert page.evaluate(f'{ui}.preview?.target.key==="4:23" && !__calls.length'), (width, prefix, 'F1')
            button = page.locator('#field-cast-confirm') if skill==8 else confirm
            button.wait_for(state='visible', timeout=1800)
            assert button.is_enabled(), (width, prefix, 'shortcut')
            assert button.evaluate("""el=>{
                const b=el.getBoundingClientRect();
                return document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)===el;
            }"""), (width, prefix, 'covered shortcut confirmation')
            assert not page.evaluate('scrollY'), (width, prefix, 'scroll')
            page.screenshot(path=out/f'{width}-{prefix}.png')
            # An owner differing by a single high bit must not inherit confirmation.
            page.evaluate(f'()=>{{worldPreview.liveWorld.player.entity_id^=1024;{ui}.paint()}}')
            assert confirm.is_disabled() and page.evaluate(f'!{ui}.preview && !__calls.length'), (width, prefix, 'stale')
            if skill==8:
                button.wait_for(state='hidden', timeout=1800)
            close(page,'skills-panel')
            report['checks'].append(dict(width=width, height=height, skill=skill, owner=owner))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True)
    raise SystemExit(run_page(p.parse_args().output,'owner-cast-',SOURCES,verify))
