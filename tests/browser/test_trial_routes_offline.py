"""Offline route previews. Select real options without starting a walk or dialog."""
from argparse import ArgumentParser

from experience_controls import SOURCE
from offline_page import run_page
from test_tree_directions_offline import setup
from test_world_shell_offline import VIEWPORTS


def verify(page,out,report):
    page.set_default_timeout(3500)
    setup(page,'060',[93,145],292,1)
    select=page.locator('#daily-destination')
    hint=page.locator('#daily-route-next')
    button=page.locator('#daily-route-start')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        for value in ('trial-067','trial-060','monas-060'):
            select.select_option(value)
            page.locator('#daily-route-preview').click()
            button.hover()
            button.click(trial=True)
            text=hint.inner_text()
            if value=='trial-067':
                assert '阵亡可能损失经验' in text and '鲁狄斯南部 → 鲁狄斯' in text,text
                assert '已标出下一段' in page.locator('#daily-route-status').inner_text()
            elif value=='monas-060':
                assert '在本城步行' in text and '其他城镇' in text and '500 GP' in text,text
                assert '已标出下一段' in page.locator('#daily-route-status').inner_text()
            else:
                assert '只可查看分类' in text and '危险' not in text,text
                assert '已到标记附近' in page.locator('#daily-route-status').inner_text()
            page.locator('#npc-panel').screenshot(path=out/f'{width}-{value}.png')
            assert hint.evaluate("""e=>{
              const p=e.closest('#npc-panel'),r=e.getBoundingClientRect(),s=p.getBoundingClientRect();
              return r.top>=s.top && r.bottom<=Math.min(s.bottom,innerHeight)+1 &&
                r.left>=s.left && r.right<=Math.min(s.right,innerWidth)+1 &&
                e.scrollWidth<=e.clientWidth+1 && e.scrollHeight<=e.clientHeight+1 &&
                [r.top+3,r.bottom-3].every(y=>e.contains(document.elementFromPoint(r.left+r.width/2,y)));
            }""")
            assert page.evaluate('scrollY===0 && !__offlineForbidden.length')
            report['checks'].append([width,height,value])
    report.update(synthetic=True,player_time_seconds=0)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'trial-routes-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','tests/browser/test_skills_browser.py',
        'tests/browser/test_tree_directions_offline.py','web/maps/060/world.json'),verify))
