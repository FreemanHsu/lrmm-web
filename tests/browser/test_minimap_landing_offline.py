"""Synthetic late NPC placements in the normal minimap. No gateway or actions."""
from argparse import ArgumentParser

from offline_page import run_page
from test_minimap_services_offline import load_town
from test_world_shell_offline import VIEWPORTS


def verify(page,out,report):
    report.update(synthetic=True,player_time_seconds=0)
    position = page.locator('#minimap-position')
    canvas = page.locator('#minimap-canvas')
    toggle = page.locator('#minimap-toggle')
    page.set_default_timeout(5000)

    def place(revision, *, entry=1, block=True):
        page.evaluate("""async ([revision,entry,block])=>{
            const v=worldPreview,l=v.live,current=l.collision.current;
            const p={...current.projection,revision,entry_generation:entry};
            const raw=atob(MAP_WORLDS['057'].flags_b64).split('');
            if(block)for(let x=158;x<=160;x++)for(let y=103;y<=105;y++)
                raw[256*x+y]=String.fromCharCode(raw[256*x+y].charCodeAt(0)|7);
            p.flags_b64=btoa(raw.join(''));
            await l.event({type:'map_collision',epoch:l.epoch,id:l.lastId+1,collision:p});
            v.render();
        }""",[revision,entry,block])

    point = '坐标：(158, 104)'
    warning = page.locator('#minimap-status')
    for n,(width,height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width,height=height))

        def fresh(s):
            s['epoch'] += (n+1)*10

        load_town(page,'057',[158,104],fresh)
        assert position.inner_text()==point
        place(9,entry=2)
        assert position.inner_text()==point and warning.is_hidden()
        place(9)
        assert position.inner_text()==point and warning.inner_text()=='此格受阻'
        assert warning.evaluate("""el=>{
            const a=el.getBoundingClientRect(),c=document.querySelector('#minimap-canvas').getBoundingClientRect();
            const y=(a.top-c.top)/c.height;
            return a.left>=0 && a.bottom<=c.bottom && y>0.5 && a.right<c.left+(y-0.5)*c.width;
        }""")
        assert '此格受阻' in canvas.get_attribute('aria-label')
        assert position.evaluate("""node=>{
            const a=node.getBoundingClientRect();
            const b=document.querySelector('#minimap-toggle').getBoundingClientRect();
            return !scrollY && a.top>=0 && a.left>=0 && a.right<b.left &&
                   a.bottom<=innerHeight && node.scrollWidth<=node.clientWidth;
        }""")
        place(8,block=False)
        assert '此格受阻' in warning.inner_text()
        toggle.click()
        page.evaluate('worldPreview.render()')
        assert '此格受阻' not in warning.text_content()
        toggle.click()
        page.evaluate('worldPreview.render()')
        assert position.inner_text()==point and warning.inner_text()=='此格受阻'
        page.screenshot(path=out/f'blocked-{width}.png',clip=dict(x=0,y=0,width=320,height=180))
        place(10,block=False)
        assert position.inner_text()==point and warning.is_hidden()
        place(11)

        def relog(s):
            fresh(s)
            s['epoch']+=2

        load_town(page,'057',[91,112],relog)
        assert position.inner_text()=='坐标：(91, 112)' and warning.is_hidden()
        assert '此格受阻' not in canvas.get_attribute('aria-label')
        assert not page.evaluate('__offlineForbidden')
        report['checks'].append(dict(width=width,height=height,blocked=True,reopened=True,relogin=True))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'minimap-landing-',
        [__file__,'tests/browser/test_minimap_services_offline.py','tests/browser/test_skills_browser.py',
         'tests/browser/test_world_shell_offline.py','tests/fixtures/transition-entry-fixture.json',
         'tests/fixtures/gameplay-fixture.json','tests/fixtures/entry-packets.json'],verify))
