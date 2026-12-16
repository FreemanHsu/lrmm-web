"""Only preview established practice locations on a synthetic East Margrita map."""
import sys

from experience_controls import front, SOURCE
from offline_page import run_page
from test_minimap_services_offline import load_town
from test_world_shell_offline import VIEWPORTS


def verify(page, out, report):
    def seed(state):
        state['world'].update(pets={}, pet_roster_revision=0, entities={},
            owner_motion_eligibility=dict(epoch=state['epoch'], entry_generation=1, kind='entry',
                generation=1, confirmed=False, target=None, motion_revision=None))
        state['latest'] = [state['latest'][0]]
        state['latest'][0].update(generation=0, position_valid=True)

    load_town(page, '160', [48,90], seed)
    front(page, 'npc-panel')
    page.set_default_timeout(2500)
    route = page.locator('#daily-destination')
    start = page.locator('#daily-route-start')
    hint = page.locator('#daily-route-next')
    status = page.locator('#daily-route-status')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        for label,here in [('尖甲虫活动区',False), ('天使蜜蜂活动区',True)]:
            route.select_option(label='马吉利塔东部 · '+label)
            assert start.inner_text()=='步行到活动区'
            assert label in hint.inner_text() and '以现场为准' in hint.inner_text()
            page.locator('#daily-route-preview').click()
            if here:
                assert '已到'+label+'附近' in status.inner_text()
                assert '手动选择目标' in status.inner_text()
            else:
                assert '已标出下一段可通行路线' in status.inner_text(), status.inner_text()
            status.scroll_into_view_if_needed()
            assert status.evaluate("""el=>{
                const b=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
                return scrollY===0 && b.top>=p.top && b.bottom<=p.bottom+1 && el.scrollWidth<=el.clientWidth+1;
            }""")
            report['checks'].append([width,height,label,here])
        page.screenshot(path=out/f'{width}-east.png')


if __name__=='__main__':
    raise SystemExit(run_page(sys.argv[1], 'east-practice-',
        (__file__, SOURCE, 'tests/browser/test_minimap_services_offline.py',
         'tests/browser/test_world_shell_offline.py', 'tests/browser/test_skills_browser.py'),verify))
