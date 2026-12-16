"""Click a manual approach on real map tiles with synthetic actors. No server."""
import sys

from experience_controls import front, SOURCE
from offline_page import run_page
from test_minimap_services_offline import load_town
from test_world_shell_offline import VIEWPORTS


def verify(page, out, report):
    page.set_default_timeout(3200)
    page.evaluate("""()=>{
      window.approachRequests=[];
      worldPreview.live.post=(path,body)=>{
        approachRequests.push({path,body:structuredClone(body)});
        return new Promise(()=>{});
      };
    }""")
    cases = (('002',[134,230],[142,231]), ('003',[21,178],[22,180]), ('160',[32,86],[38,86]))
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        for zone,start,end in cases:
            def seed(state):
                state['epoch'] += (len(report['checks'])+1)*1000
                state['world'].update(pets={}, pet_roster_revision=0,
                    owner_motion_eligibility=dict(epoch=state['epoch'], entry_generation=1,
                        kind='entry',generation=1,confirmed=False,target=None,motion_revision=None))
                state['latest'][0].update(generation=0,position_valid=True)
                state['world']['entities']['4:23'] = dict(key='4:23',id=23,kind=4,
                    resource=149,entry_generation=2,cell=end,level=3,hp=22,max_hp=22,status=0,
                    direction=0,budget=0,received_ms=0)

            load_town(page,zone,start,seed)
            front(page,'command-panel')
            page.locator('#battle-nearest').click()
            count = page.evaluate('approachRequests.length')
            page.locator('#battle-approach').click()
            status = page.locator('#battle-status')
            message = status.inner_text()
            paths = page.evaluate('n=>approachRequests.slice(n).map(r=>r.path)',count)
            if zone=='160':
                assert paths==['/api/move'] and '不会自动攻击' in message,(paths,message)
            else:
                assert paths==[] and '出口' in message and '未发送' in message,(paths,message)
            status.scroll_into_view_if_needed()
            assert status.evaluate('el=>scrollY===0 && el.scrollWidth<=el.clientWidth+1')
            if zone=='002':
                page.screenshot(path=out/f'{width}-border.png')
            report['checks'].append([width,height,zone,paths])
    assert page.evaluate('approachRequests.length')==len(VIEWPORTS)


if __name__=='__main__':
    raise SystemExit(run_page(sys.argv[1], 'approach-border-',
        (__file__, SOURCE, 'tests/browser/test_minimap_services_offline.py',
         'tests/browser/test_world_shell_offline.py', 'tests/browser/test_skills_browser.py'),verify))
