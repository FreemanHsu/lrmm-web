"""Synthetic 057 ranch choices. No login, travel requests or server actions."""
from argparse import ArgumentParser

from experience_controls import front, SOURCE
from offline_page import run_page
from test_minimap_services_offline import load_town
from test_world_shell_offline import VIEWPORTS


def seed(state):
    world = state['world']
    world['player']['level'] = 50
    world['entities']['5:6'] = dict(id=6, kind=5, key='5:6', cell=[159,104], resource=355,
        entry_generation=29, budget=1, direction=0, level=1, status=0, received_ms=0)
    state['npc_capabilities'] = {'355': dict(open=True, choices=[2,3])}


def verify(page, out, report):
    page.set_default_timeout(3500)
    load_town(page, '057', [155,106], seed)
    front(page, 'npc-panel')
    page.evaluate("""()=>{
      window.sent=[];
      worldPreview.live.post=async path=>{sent.push(path);throw Error('unexpected submission')};
      let revision=0;
      window.received=(level,option)=>{
        const speaker=npcUI.world.entities['5:6'];
        speaker.entry_generation++;
        npcUI.world.player.level=level;
        const dialog={npc:6,resource:355,revision:++revision,request_id:'sample'+revision,
          text:'请选择牧场',text_encoding_valid:true,
          options:['1–50 级牧场','51–100 级牧场','101–150 级牧场'].map((text,i)=>({
            text,id:i+2,text_encoding_valid:true})),
          region_menu:{map:'057',level,generation:speaker.entry_generation,choices:[option]}};
        npcUI.event({type:'npc_session',state:{dialog},result:{request_id:dialog.request_id,status:'received'}});
      };
      document.getElementById('npc-routes').open=false;
    }""")
    options = page.locator('#npc-options button')
    hint = page.locator('#npc-route-hint')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate('received(50,2)')
        assert [b.is_enabled() for b in options.all()] == [True, False, False]
        assert '1–50' in hint.inner_text()
        options.first.hover()
        options.first.focus()
        page.keyboard.down('Space')
        page.evaluate('()=>{npcUI.world.player.level=51;npcUI.paint()}')
        page.keyboard.up('Space')
        assert options.count() == 3 and all(b.is_disabled() for b in options.all())
        assert '重新对话' in hint.inner_text()
        page.screenshot(path=out/f'{width}-stale.png')
        page.evaluate('received(51,3)')
        assert '51–100' in hint.inner_text()
        assert [b.is_enabled() for b in options.all()] == [False, True, False]
        options.nth(1).click(trial=True)
        assert hint.evaluate("""node=>{
          const r=node.getBoundingClientRect(),p=node.closest('.play-panel').getBoundingClientRect();
          return !scrollY && r.top>=p.top && r.bottom<=Math.min(p.bottom+1,innerHeight) &&
            node.scrollWidth<=node.clientWidth+1 && node.scrollHeight<=node.clientHeight+1;
        }""")
        page.screenshot(path=out/f'{width}-renewed.png')
        page.evaluate("()=>{npcUI.world.entities['5:6'].entry_generation++;npcUI.paint()}")
        assert all(b.is_disabled() for b in options.all()) and '重新对话' in hint.inner_text()
        assert page.evaluate('sent') == []
        report['checks'].append(f'{width}x{height} level change, key release, new page and speaker replacement')
    report.update(synthetic=True, live=False)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 'region-menu-', (__file__, SOURCE,
        'tests/browser/test_minimap_services_offline.py', 'tests/browser/test_world_shell_offline.py',
        'tests/browser/test_skills_browser.py', 'gateway/region_travel.py'), verify))
