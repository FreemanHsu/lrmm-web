"""Dense town markers on the normal page. Synthetic snapshots, static files only."""
from argparse import ArgumentParser
import json
from offline_page import ROOT, run_page
from experience_controls import close, front
from test_skills_browser import snapshot
from test_world_shell_offline import VIEWPORTS


def verify(page, out, report):
    report.update(synthetic=True, player_time_seconds=0)
    check_map(page, out, report, '057', [73, 78], (170, 69, '道具制造者'),
              [('guild-057', '16 兵斌'), ('kelly-057', '17 凯利克'), ('trial-057', '18 体验道具'),
               ('monas-057', '19 莫纳斯'), ('expedition-057','20 流氓兔 探险队（只看目的地）'),
               ('kambu-057','21 坎布 探险队（只查入场券）'), ('meet-057','22 交易会合点'),
               ('debi-057','23 德比'), ('pet-original-057','24 宠物兑换C（原级资格）'),
               ('pet-level-057','25 宠物兑换B（升降资格）'), ('priest-057','26 蓝祭祀（只看等级）')])
    check_map(page, out, report, '059', [74, 229], (213, 65, '道具制造者'),
              [('trial-059', '10 体验道具'), ('expedition-059','11 流氓兔 探险队（只看入场条件）'),
               ('kambu-059','12 坎布 探险队（只查入场券）'),('monas-059','13 莫纳斯')])
    check_map(page, out, report, '060', [36, 98], (80, 66, '瞬间移动魔法师'),
              [('trial-060', '11 体验道具'),('monas-060','12 莫纳斯')])
    check_map(page, out, report, '063', [44, 191], (106, 50, '瞬间移动魔法师'),
              [('trial-063', '10 体验道具'), ('expedition-063','11 流氓兔 探险队（只看入场条件）'),
               ('kambu-063','12 坎布 探险队（只查入场券）'),('monas-063','13 莫纳斯')])
    check_map(page, out, report, '067', [127, 127], (143, 87, '瞬间移动魔法师'),
              [('rudis-armor', '3 鲁狄斯防具商人'), ('rudis-weapon', '4 鲁狄斯武器商人'), ('trial-067', '8 体验道具'),
               ('monas-067', '9 莫纳斯')])


    check_meeting(page, out, report)
    check_pet_routes(page, out, report)
    check_reopen(page, out, report)


def check_reopen(page, out, report):
    # Reopen synchronously before the next render, as in the 9bf town walk.
    # Use the synthetic scene only. No movement request or real login.
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        toggle = page.locator('#minimap-toggle')
        toggle.click()
        page.wait_for_function("document.querySelector('#minimap-panel').hidden")
        result = page.evaluate("""()=>{
            const v=worldPreview, ui=minimapUI, terrain=ui.terrain;
            v.render();
            document.querySelector('#minimap-toggle').click();
            const now={open:!ui.panel.hidden, blank:ui.canvas.hidden && ui.legend.hidden,
                text:ui.position.textContent, label:ui.canvas.getAttribute('aria-label')};
            v.render();
            return {...now, reused:terrain===ui.terrain, visible:!ui.canvas.hidden,
                restored:ui.position.textContent};
        }""")
        assert result==dict(open=True,blank=True,text='坐标：待同步',label='等待当前地图与位置',
                            reused=True,visible=True,restored='坐标：(112, 115)'),result
        assert page.locator('#minimap-position').is_visible()
        page.screenshot(path=out/f'{width}-reopened.png',clip=dict(x=0,y=0,width=320,height=240))
        report['checks'].append(dict(town='057', width=width, height=height, reopened=True))


def check_pet_routes(page, out, report):
    def seed(state):
        state['epoch'] += 200
        state['world'].update(pets={}, pet_roster_revision=0, owner_motion_eligibility=dict(
            epoch=state['epoch'], entry_generation=1, kind='entry', generation=1,
            confirmed=False, target=None, motion_revision=None))
        state['latest'] = [state['latest'][0]]
        state['latest'][0].update(generation=0, position_valid=True)

    load_town(page, '057', [112,115], seed)
    front(page, 'npc-panel')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        for value,name,mode,arrival in [('pet-original-057','宠物兑换C','原级',True),
                                        ('priest-057','蓝祭祀','等级菜单',False),
                                        ('pet-level-057','宠物兑换B','升降',False)]:
            page.locator('#daily-destination').select_option(value)
            page.locator('#daily-route-preview').click()
            walk = page.locator('#daily-route-start')
            walk.hover()
            walk.click(trial=True)
            assert walk.inner_text()=='步行到'+name, walk.inner_text()
            hint=page.locator('#daily-route-next')
            terms=('只看','不会接任务或交宠') if value=='priest-057' else ('150 级','只查资格')
            assert all(t in hint.inner_text() for t in (name,mode,*terms)), hint.inner_text()
            status=page.locator('#daily-route-status').inner_text()
            assert ('只查资格' if arrival else '已标出下一段') in status, status
            for target in (walk,hint):
                assert target.evaluate("""e=>{
                  const r=e.getBoundingClientRect(),p=e.closest('.play-panel').getBoundingClientRect();
                  return !scrollY && r.top>=p.top && r.bottom<=Math.min(p.bottom+1,innerHeight) &&
                    e.scrollWidth<=e.clientWidth+1 && e.scrollHeight<=e.clientHeight+1 &&
                    e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                }""")
            page.locator('#npc-panel').screenshot(path=out/f'{width}-{value}-preview.png')
            report['checks'].append(dict(town='057', width=width, height=height, route=value))
            assert not page.evaluate('__offlineForbidden')
    close(page, 'npc-panel')


def check_meeting(page, out, report):
    def seed(state):
        # Return from 067 in a new session. A lower epoch would be stale.
        state['epoch'] += 100
        state['world'].update(pets={}, pet_roster_revision=0, owner_motion_eligibility=dict(
            epoch=state['epoch'], entry_generation=1, kind='entry', generation=1,
            confirmed=False, target=None, motion_revision=None))
        state['latest'] = [state['latest'][0]]
        state['latest'][0].update(generation=0, position_valid=True)

    load_town(page, '057', [117, 99], seed)
    front(page, 'npc-panel')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        page.locator('#daily-destination').select_option(label='马吉利塔 · 交易会合点')
        assert '不会自动发起交易' in page.locator('#daily-route-next').inner_text()
        walk = page.locator('#daily-route-start')
        assert walk.inner_text() == '步行到会合点'
        walk.click(trial=True)
        page.locator('#daily-route-preview').click()
        status = page.locator('#daily-route-status')
        assert '重登核位' in status.inner_text(), status.inner_text()
        status.scroll_into_view_if_needed()
        assert status.evaluate("""node=>{
          const r=node.getBoundingClientRect(),p=node.closest('.play-panel').getBoundingClientRect();
          return !scrollY && r.top>=p.top && r.bottom<=Math.min(p.bottom+1,innerHeight) &&
            node.scrollWidth<=node.clientWidth+1 && document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===node;
        }"""), width
        page.screenshot(path=out/f'{width}-meeting-arrival.png')
        report['checks'].append(dict(town='057', width=width, height=height, arrival=True))
    close(page, 'npc-panel')


def load_town(page, town, cell, configure=None):
    state = snapshot()
    state['epoch'] += int(town)
    state['map'] = state['world']['map'] = town
    state['world']['entities'] = {}
    state['world']['player']['cell'] = cell
    state['latest'][0].update(cell=cell, target=cell)
    if configure:
        configure(state)
    extra = None
    if town in ('060', '067', '160'):
        data = json.loads((ROOT/'web/maps'/town/'world.json').read_text())
        extra = {k: data[k] for k in ('region_metadata', 'flags_b64', 'metadata_b64')}
    page.evaluate("""async ([s,extra])=>{
      const v=worldPreview;
      const map=extra||MAP_WORLDS[s.map];
      s.entry_generation=1;
      s.world.map_collision={schema:1,status:'active',map:s.map,epoch:s.epoch,
        entry_generation:1,revision:0,profile:MapCollision.PROFILE,scope:MapCollision.SCOPE,
        width:256,height:256,map_sha256:map.region_metadata.source_sha256['map/'+s.map+'.xmp'],
        flags_b64:map.flags_b64,metadata_b64:map.metadata_b64,
        initial_list_observed:false,complete:false};
      await v.live.sync(s,v.live.generation);
      v.setPaused(true);
      v.render();
    }""", [state, extra])
    page.wait_for_function("""town=>{
      worldPreview.render();
      return !!minimapUI.terrain?.native && minimapUI.terrain.data.map===town;
    }""", arg=town)


def check_map(page, out, report, town, cell, hint, goals):
    load_town(page, town, cell)
    canvas = page.locator('#minimap-canvas')
    legend = page.locator('#minimap-legend')
    tip = page.locator('#minimap-tip')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        box = canvas.bounding_box()
        x, y, text = hint
        canvas.hover(position=dict(x=x*box['width']/280, y=y*box['height']/140))
        assert tip.inner_text() == '原版提示 · '+text, tip.inner_text()
        for value, label in goals:
            page.locator('#daily-destination').select_option(value, force=True)
            page.evaluate('worldPreview.render()')
            assert legend.is_visible() and label+'（本段目标）' in legend.inner_text(), legend.inner_text()
            assert legend.inner_text().count('本段目标') == 1
            assert legend.evaluate("""el=>{
              const r=el.getBoundingClientRect();
              return r.bottom<=innerHeight && r.right<=innerWidth && el.scrollWidth<=el.clientWidth+1;
            }""")
            page.screenshot(path=out/f'{width}-{value}.png', clip=dict(x=0,y=0,width=320,height=500))
        page.mouse.move(width//2, height//2)
        assert legend.is_hidden() and tip.text_content() == '悬停查看原版地点提示'
        report['checks'].append(dict(town=town, width=width, height=height, highlights=len(goals)))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'minimap-services-',
        [__file__, 'tests/browser/experience_controls.py', 'web/maps/067/world.json', 'web/maps/060/world.json', 'tests/browser/test_skills_browser.py', 'tests/browser/test_world_shell_offline.py',
         'tests/fixtures/transition-entry-fixture.json', 'tests/fixtures/gameplay-fixture.json',
         'tests/fixtures/entry-packets.json'], verify))
