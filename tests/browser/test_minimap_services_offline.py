"""Dense 057 town markers on the normal page. Synthetic snapshot, static files only."""
from argparse import ArgumentParser
from offline_page import run_page
from test_skills_browser import snapshot
from test_world_shell_offline import VIEWPORTS


def verify(page, out, report):
    report.update(synthetic=True, player_time_seconds=0)
    state = snapshot()
    state['map'] = state['world']['map'] = '057'
    state['world']['entities'] = {}
    state['world']['player']['cell'] = [73, 78]
    state['latest'][0].update(cell=[73, 78], target=[73, 78])
    page.evaluate("""async s=>{
      const v=worldPreview;
      const map=MAP_WORLDS[s.map];
      s.entry_generation=1;
      s.world.map_collision={schema:1,status:'active',map:s.map,epoch:s.epoch,
        entry_generation:1,revision:0,profile:MapCollision.PROFILE,scope:MapCollision.SCOPE,
        width:256,height:256,map_sha256:map.region_metadata.source_sha256['map/057.xmp'],
        flags_b64:map.flags_b64,metadata_b64:map.metadata_b64,
        initial_list_observed:false,complete:false};
      await v.live.sync(s,v.live.generation);
      v.setPaused(true);
      v.render();
    }""", state)
    page.wait_for_function("()=>{worldPreview.render();return !!minimapUI.terrain?.native}")
    canvas = page.locator('#minimap-canvas')
    legend = page.locator('#minimap-legend')
    tip = page.locator('#minimap-tip')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        box = canvas.bounding_box()
        canvas.hover(position=dict(x=170*box['width']/280, y=69*box['height']/140))
        assert tip.inner_text() == '原版提示 · 道具制造者', tip.inner_text()
        for value, label in [('guild-057', '16 兵斌'), ('kelly-057', '17 凯利克')]:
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
        report['checks'].append(dict(width=width, height=height, highlights=2))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'minimap-services-',
        [__file__, 'tests/browser/test_skills_browser.py', 'tests/browser/test_world_shell_offline.py',
         'tests/fixtures/transition-entry-fixture.json', 'tests/fixtures/gameplay-fixture.json',
         'tests/fixtures/entry-packets.json'], verify))
