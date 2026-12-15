"""Real Chrome, synthetic exit snapshots. No gateway, movement or account."""
from argparse import ArgumentParser

from experience_controls import front, close, SOURCE
from offline_page import run_page
from test_chase_frames_offline import SAMPLE, ENTER
from test_pet_entry_frames_offline import state
from test_world_shell_offline import VIEWPORTS


def scene(n,zone,cell,epoch,g):
    s=state(n,zone,cell,g,epoch)
    w=s['world']
    w.update(entry_generation=g,owner_motion_eligibility=dict(epoch=epoch,entry_generation=g,
             kind='entry',generation=1,confirmed=False,target=None,motion_revision=None))
    for m in s['latest']:
        m.update(motion_revision=0,position_valid=True,position_requires_resync=False,generation=m['slot'])
        if m['slot']:
            w['pets']['0:'+str(m['slot']-1)]['generation']=m['slot']
    return s


HANDOFF="""async ({s,action})=>{
 const v=worldPreview,l=v.live,get=id=>document.getElementById(id);
 const read=()=>({
   disabled:get('daily-destination').disabled,status:get('daily-route-status').textContent,
   hud:get('walk-details').textContent,stop:get('walk-stop').hidden,ready:l.ready,
   actors:[...document.querySelectorAll('.native-face')].filter(a=>!a.disabled).length,
   waiting:l.pending.size,entry:l.entryGeneration,map:v.data.map
 });
 const old=read();
 if(!old.disabled||old.stop||!old.status.includes('等待服务器切图'))throw Error('not waiting');
 await l.event({id:l.lastId+1,type:'phase',phase:'transitioning',epoch:s.epoch});
 const leaving=read();
 if(action==='cancel')get('walk-stop').click();
 const now=performance.now();
 for(const m of s.latest)m.received_ms=now;
 s.world.clock.received_ms=now;
 await l.sync(s,l.generation);
 // Read the end of this microtask queue, before another timer/task can run.
 for(let i=0;i<10;i++)await Promise.resolve();
 const end=read();
 await new Promise(resolve=>requestAnimationFrame(resolve));
 const first=read();
 await new Promise(resolve=>setTimeout(resolve,150));
 const later=read();
 return {leaving,end,first,later};
}"""


def verify(page,out,report):
    report.update(synthetic=True,actual_accounts=0,player_time_seconds=0)
    page.set_default_timeout(5000)
    counter=0
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        for src,cell,dest,at in [('057',[179,86],'003',[26,180]),('003',[21,180],'057',[173,88])]:
            for action in ('normal','cancel','skip'):
                counter+=1
                epoch=counter*10
                before=scene(1,src,cell,epoch,epoch)
                after=scene(2,dest,at,epoch+1,epoch+(2 if action=='skip' else 1))
                assert page.evaluate(ENTER,before)['ready']
                front(page,'npc-panel')
                page.locator('#daily-destination').select_option(dest)
                page.locator('#daily-route-preview').click()
                status=page.locator('#daily-route-status')
                assert '等待服务器切图' in status.inner_text(),status.inner_text()
                page.locator('#daily-route-start').click()
                result=page.evaluate(HANDOFF,dict(s=after,action=action))
                report['checks'].append(dict(width=width,height=height,src=src,action=action,**result))
                assert result['leaving']['actors']==0 and not result['leaving']['ready']
                for stage in ('end','first','later'):
                    view=result[stage]
                    assert view['ready'] and not view['disabled'] and view['map']==dest and view['actors']==4
                    assert view['stop'] and not view['waiting'] and view['entry']==after['entry_generation']
                    expected={'normal':'已进入','cancel':'已停止后续导航','skip':'地图或连接已变化'}[action]
                    assert expected in view['hud'],(action,stage,view)
                    if action=='cancel' and stage!='end':
                        # A stopped walk retains its HUD receipt. Once the new
                        # map renders, the route panel gives the new map prompt.
                        assert view['status']=='已切换地图。请按当前位置重新选择路线。'
                    else:
                        assert expected in view['status'],(action,stage,view)
                assert not page.evaluate('__offlineForbidden')
                front(page,'npc-panel')
                page.locator('#daily-destination').hover()
                assert page.locator('#daily-destination').evaluate("""n=>{
                 const b=n.getBoundingClientRect();
                 return !scrollY&&b.top>=0&&b.bottom<=innerHeight&&
                   document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)===n;
                }""")
                page.screenshot(path=out/f'{width}-{src}-{action}.png')
                close(page,'npc-panel')


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    sources=(__file__,SOURCE,SAMPLE,'tests/browser/test_pet_entry_frames_offline.py',
             'tests/browser/test_chase_frames_offline.py','tests/browser/test_world_shell_offline.py',
             'web/maps/003/world.json')
    raise SystemExit(run_page(parser.parse_args().output,'gate-ready-',sources,verify))
