"""Four widths, two reviewed gates per hop. Offline UI only, no movement."""
from argparse import ArgumentParser
from experience_controls import front

from test_cavern_routes_offline import enter, fixture, ROOT, run_page, close, SOURCE, VIEWPORTS


def markers(page):
    # Observe the preview diamond on the real canvas, without a test-only player API.
    return page.evaluate("""()=>{
      const ctx=document.querySelector('#world').getContext('2d'), stroke=ctx.stroke;
      let count=0;
      ctx.stroke=function(...args){
        if(this.strokeStyle==='#aaf5d3')count++;
        return stroke.apply(this,args);
      };
      try{worldPreview.render();return count}
      finally{delete ctx.stroke}
    }""")


def verify(page,out,report):
    page.set_default_timeout(5000)
    selector = page.locator('#daily-gate')
    destination = page.locator('#daily-destination')
    hint = page.locator('#daily-route-next')
    legend = page.locator('#minimap-legend')
    status = page.locator('#daily-route-status')
    report.update(synthetic=True,player_time_seconds=0)
    cases = [('014','023',[67,228]),('023','014',[93,37]),('035','036',[138,41]),
             ('036','035',[223,224]),('036','038',[29,59]),('038','036',[225,70]),
             ('082','083',[193,56]),('083','082',[148,78])]
    for generation,(zone,to,start) in enumerate(cases,1):
        projection = fixture(zone,crossings=True)['projections']['npc']
        enter(page,zone,start,generation,projection)
        page.wait_for_function("""zone=>{
          worldPreview.render();
          return !!minimapUI.terrain?.native&&minimapUI.terrain.data.map===zone;
        }""",arg=zone)
        for width,height in VIEWPORTS:
            page.set_viewport_size(dict(width=width,height=height))
            destination.select_option(zone)
            assert selector.is_hidden()
            assert markers(page)==0
            destination.select_option(to)
            assert selector.input_value()=='main'
            numbers = []
            landings = []
            for value in ('main','other'):
                selector.hover()
                selector.select_option(value)
                assert selector.input_value()==value
                assert markers(page)==0
                label = selector.locator('option:checked').inner_text()
                number = label.split('小图 ')[1].split('（')[0]
                numbers.append(number)
                assert selector.evaluate("""el=>{
                  const r=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
                  return r.left>=p.left&&r.right<=p.right+1&&r.bottom<=innerHeight&&
                    !scrollY&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el;
                }""")
                text = hint.inner_text()
                assert ('尚未实走' in text)==(value=='other')
                assert '预计落点横坐标' in text and '纵坐标' in text
                landings.append(text.split('预计落点')[1].split('。')[0])
                if to=='035':
                    assert '毒骨龙' in text
                page.locator('#daily-route-preview').click()
                assert '已标出' in status.inner_text(),(zone,to,value,status.inner_text())
                assert markers(page)==1
                page.locator('#daily-route-start').click(trial=True)
                page.locator('#npc-panel').screenshot(path=out/f'{width}-{zone}-{to}-{value}-route.png')
                close(page,'npc-panel')
                page.locator('#minimap-canvas').hover()
                page.evaluate('worldPreview.render()')
                assert legend.is_visible()
                marked = [s for s in legend.locator('span').all_inner_texts() if '本段目标' in s]
                assert len(marked)==1 and marked[0].startswith(number+' '),(zone,to,marked,label)
                assert ('备选' in marked[0])==(value=='other')
                assert legend.evaluate('el=>el.scrollWidth<=el.clientWidth+1&&!scrollY')
                assert not page.evaluate('__offlineForbidden')
                page.screenshot(path=out/f'{width}-{zone}-{to}-{value}.png')
                front(page,'npc-panel')
            assert numbers[0]!=numbers[1]
            assert landings[0]!=landings[1]
            destination.select_option(zone)
            assert markers(page)==0
            report['checks'].append(dict(zone=zone,to=to,width=width,height=height,markers=numbers))
        close(page,'npc-panel')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'paired-gates-',(__file__,SOURCE,
        'tests/browser/test_cavern_routes_offline.py','tests/browser/test_skills_browser.py',
        'tests/browser/test_world_shell_offline.py','tools/client_terrain_audit.py',
        'gateway/map_collision.py','gateway/map_regions.py'),verify))
