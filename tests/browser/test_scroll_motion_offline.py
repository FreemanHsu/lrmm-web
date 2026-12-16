"""Unsent return scroll while a position proof expires. Only synthetic browser state."""
from argparse import ArgumentParser
import json

from experience_controls import front, close, SOURCE
from offline_page import ROOT, run_page
from test_return_scroll_offline import HISTORY, SETUP, return_scroll_profile
from test_world_shell_offline import VIEWPORTS


def verify(page, out, report):
    data = json.loads((ROOT/HISTORY).read_text())
    state = next(r['state'] for r in data['steps'] if r['step'] == 'final_assets')
    state['return_scroll_capabilities'] = {'profiles': [return_scroll_profile()]}
    page.evaluate(SETUP, state)
    report.update(synthetic=True, actual_game_server=False, player_time_seconds=0)
    select = page.locator('#inventory-use-return-scroll')
    confirm = page.locator('#return-scroll-confirm')
    status = page.locator('#return-scroll-status')
    modes = ('lost','same-cell','tainted','missing','pending','posting')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        for mode in modes:
            page.evaluate("""async()=>{
              const l=worldPreview.live;
              l.movingPost=null;l.pending.clear();
              __returnSeed.epoch++;
              await __returnSync(__returnSeed);
            }""")
            front(page, 'bag-panel')
            page.locator('#bag-grid [data-slot="1"]').click()
            assert select.is_enabled(), (width,mode,'fresh source')
            select.click()
            assert confirm.is_enabled() and '消耗 1 张' in page.locator('#return-scroll-preview').inner_text()
            confirm.focus()
            page.keyboard.down('Space')
            try:
                page.evaluate("""async mode=>{
                  const l=worldPreview.live,m=l.motion.get(0);
                  if(mode==='lost')l.movementUncertain={epoch:l.epoch};
                  if(mode==='posting'){
                    l.movementUncertain={epoch:l.epoch};l.movingPost={};
                  }
                  if(mode==='tainted')m.position_requires_resync=true;
                  if(mode==='missing')delete m.position_valid;
                  if(mode==='pending')l.pending.add(1);
                  if(mode==='same-cell')l.motion.set(0,{...m,motion_revision:(m.motion_revision||0)+1});
                  if(mode!=='lost'&&mode!=='posting')returnScrollUI.paint();
                  await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                }""",mode)
                assert confirm.is_disabled(), (width,mode,'button still active before release')
                assert page.evaluate('!returnScrollUI.preview'), (width,mode,'preview survived before release')
            finally:
                page.keyboard.up('Space')
            assert page.evaluate('__calls.length===0'), (width,mode,'stale submission')
            assert confirm.is_disabled() and page.evaluate('!returnScrollUI.preview'), (width,mode,'old preview')
            assert select.is_disabled() == (mode!='same-cell'), (width,mode,'source availability')
            dye = page.locator('#dye-item-status').inner_text()
            assert '请先结束回城卷轴' not in dye, (width,mode,'stale sibling lock')
            if mode in ('lost','posting'):
                assert '未发送回城请求' in status.inner_text() and '请重新选择' not in status.inner_text()
                assert ('重新登录' in dye) == (mode=='lost'), (width,mode,'sibling recovery')
                assert ('重新登录' in status.inner_text()) == (mode=='lost'), (width,mode,'recovery')
                assert '重新入图' not in status.inner_text()
                status.scroll_into_view_if_needed()
                assert status.evaluate("""n=>{
                   const b=n.getBoundingClientRect();
                   return !scrollY&&n.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
                }""")
                page.screenshot(path=out/f'{width}-{mode}.png')
            assert page.evaluate('gameplay.world.inventory.pocket[1].count===99&&!scrollY')
            if mode in ('same-cell','pending','posting'):
                page.evaluate("""async()=>{
                  const l=worldPreview.live;
                  l.movementUncertain=null;l.movingPost=null;l.pending.clear();
                  if (!l.ready)throw Error('unexpected connection change');
                  await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                }""")
                if mode=='pending':
                    # In the real connection, a new slot event paints the action group.
                    page.evaluate('returnScrollUI.paint()')
                assert confirm.is_disabled() and select.is_enabled(), (width,mode,'fresh preview required')
                select.click()
                assert confirm.is_enabled()
                page.locator('#return-scroll-cancel').click()
                assert page.evaluate('!returnScrollUI.busy&&__calls.length===0')
            close(page,'bag-panel')
            report['checks'].append([width,mode])
    report['synthetic_posts'] = page.evaluate('__calls.length')
    assert report['synthetic_posts'] == 0


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output',required=True)
    sources = [__file__, SOURCE, HISTORY, 'tests/browser/test_world_shell_offline.py',
               'tests/browser/test_return_scroll_offline.py','gateway/return_scroll_profiles.py']
    raise SystemExit(run_page(parser.parse_args().output,'scroll-motion-',sources,verify))
