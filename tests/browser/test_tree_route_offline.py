"""Offline East Coast tree route and dialogue eligibility on the ordinary page."""
from argparse import ArgumentParser
from offline_page import run_page
from experience_controls import front, SOURCE
from test_minimap_services_offline import load_town
from test_world_shell_offline import VIEWPORTS


def verify(page, out, report):
    def seed(state):
        state['epoch'] += 100
        state['world'].update(pets={}, pet_roster_revision=0, quests={}, quests_snapshot_complete=True,
            owner_motion_eligibility=dict(epoch=state['epoch'], entry_generation=1, kind='entry',
                generation=1, confirmed=False, target=None, motion_revision=None))
        state['latest'] = [state['latest'][0]]
        state['latest'][0].update(generation=0, position_valid=True)
        state['world']['entities'] = {'5:6':dict(kind=5,key='5:6',id=6,resource=251,
            entry_generation=9,cell=[125,87])}
        state['npc_capabilities'] = {'251':dict(open=True,choices=[2,33])}

    load_town(page,'017',[121,91],seed)
    front(page,'npc-panel')
    page.evaluate("""()=>{
      window.treePosts=[];
      worldPreview.live.post=async path=>treePosts.push(path);
    }""")
    page.set_default_timeout(2500)
    route = page.locator('#daily-destination')
    hint = page.locator('#daily-route-next')
    status = page.locator('#daily-route-status')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        route.select_option(label='米格瑞塔东海岸 · 神树附近')
        page.locator('#npc-list').select_option(label='神树 · (125,87)')
        for quests,complete,reason in (({},True,'传说的序章'),({'1':2},False,'同步'),
                                       ({'1':2,'2':2},True,'可能写入'),
                                       ({'1':2,'3':1},True,'已有后续任务'),
                                       ({'1':2,'2':1},True,'')):
            page.evaluate("""([quests,complete])=>{
              Object.assign(npcUI.world,{quests,quests_snapshot_complete:complete});
              npcUI.paint();dailyRoutePaint();
            }""",[quests,complete])
            assert page.locator('#npc-open').is_disabled()==bool(reason)
            assert reason in hint.inner_text(), hint.inner_text()
            assert '步行到神树附近' in hint.inner_text()
            assert ('查看可用对话' in hint.inner_text())==bool(not reason)
            assert page.locator('#daily-route-start').inner_text()=='步行到神树'
            page.locator('#daily-route-preview').click()
            assert '已到神树附近' in status.inner_text(), status.inner_text()
            if reason:
                assert '并对话' not in status.inner_text()
                assert '靠近' not in page.locator('#npc-status').inner_text()
                assert reason in page.locator('#npc-coverage').inner_text()
            if not quests:
                hint.scroll_into_view_if_needed()
                assert hint.evaluate("""el=>{
                  const b=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
                  return scrollY===0 && b.top>=p.top && b.bottom<=p.bottom+1 &&
                    el.scrollWidth<=el.clientWidth+1 && el.scrollHeight<=el.clientHeight+1
                }""")
                page.screenshot(path=out/f'{width}-tree.png')
            report['checks'].append(dict(width=width,reason=reason))
        route.select_option(label='米格瑞塔东海岸 · 飞天猪活动区')
        assert '神树' not in hint.inner_text()
        assert page.locator('#daily-route-start').inner_text()=='步行到活动区'
        assert page.evaluate('treePosts')==[]


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'tree-route-',
        (__file__,SOURCE,'tests/browser/test_minimap_services_offline.py',
         'tests/browser/test_world_shell_offline.py','tests/browser/test_skills_browser.py'),verify))
