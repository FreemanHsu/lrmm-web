"""Synthetic traveler on actual collision projections. No game server or movement."""
from argparse import ArgumentParser
import sys

from experience_controls import front, close, SOURCE
from offline_page import ROOT, run_page
from test_skills_browser import snapshot
from test_world_shell_offline import VIEWPORTS

sys.path.insert(0,str(ROOT/'tools'))
from client_terrain_audit import fixture


def enter(page, zone, start, generation, projection):
    state = snapshot()
    state.update(epoch=52+generation,entry_generation=generation,map=zone)
    collision = dict(projection,epoch=state['epoch'],entry_generation=generation)
    world = state['world']
    world.update(map=zone,entities={},pets={},pet_roster_revision=0,map_collision=collision,
                 owner_motion_eligibility=dict(epoch=state['epoch'],entry_generation=generation,
                     kind='entry',generation=1,confirmed=False,target=None,motion_revision=None))
    world['player'].update(name='离线导航',cell=start)
    for motion in state['latest']:
        motion.update(generation=0,cell=start,target=start)
    page.evaluate("""async s=>{
      const v=worldPreview,live=v.live;
      live.post=live.get=()=>{__offlineForbidden.push('API');throw Error('No transport')};
      await live.sync(s,live.generation);
      v.render();
      if(!live.ready||v.data.map!==s.map||live.collision.status!=='active')throw Error('entry');
    }""",state)
    front(page,'npc-panel')


def verify(page,out,report):
    page.set_default_timeout(5000)
    hint,status = page.locator('#daily-route-next'), page.locator('#daily-route-status')
    route = page.locator('#daily-destination')
    generation = 0
    projections = {zone:fixture(zone)['projections'] for zone in ('084','085','086','087')}
    for zone,cell,to,blocked,warning in [
            ('084',[150,102],'cavern-keeper',False,'暗恶灵'),
            ('085',[148,234],'084',True,'暗恶灵'),
            ('086',[205,174],'085',True,'变异肥肥'),
            ('087',[104,83],'cavern-keeper',False,'巨灵恶魔'),
            ('085',[148,234],'cavern-keeper',False,'变异肥肥'),
            ('086',[205,174],'087',False,'巨灵恶魔')]:
        generation += 1
        enter(page,zone,cell,generation,projections[zone]['npc' if blocked else 'base'])
        for width,height in VIEWPORTS:
            page.set_viewport_size(dict(width=width,height=height))
            route.select_option(to)
            hint.scroll_into_view_if_needed()
            text = hint.inner_text()
            assert warning in text,(zone,to,text)
            if zone=='086' and to=='085':
                assert '返回5层' in text and '暗恶灵' in text
            assert hint.evaluate("""el=>{
              const r=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
              return r.left>=p.left&&r.right<=p.right+1&&r.bottom<=p.bottom+1&&r.top>=p.top&&
                r.bottom<=innerHeight&&!scrollY&&el.scrollWidth<=el.clientWidth+1&&
                document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el;
            }"""),(width,zone)
            page.locator('#daily-route-preview').click()
            preview = status.inner_text()
            if blocked:
                assert '当前格' in preview and '未发送' in preview,(zone,preview)
                page.locator('#daily-route-start').click()
                assert status.inner_text()==preview,(zone,status.inner_text())
            else:
                assert '已标出' in preview,(zone,preview)
                page.locator('#daily-route-start').click(trial=True)
            assert not page.evaluate('__offlineForbidden')
            if width==1280:
                page.screenshot(path=out/f'{width}-{generation}-{zone}.png')
            report['checks'].append(dict(width=width,height=height,zone=zone,blocked=blocked,
                                         hint=text,preview=preview))
        close(page,'npc-panel')
    report.update(synthetic=True,live=False)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'cavern-routes-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','tests/browser/test_skills_browser.py',
        'tools/client_terrain_audit.py','gateway/map_collision.py','gateway/map_regions.py'),verify))
