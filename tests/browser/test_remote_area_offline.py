"""Chrome with synthetic nearby area broadcasts, no game socket or local action."""
from argparse import ArgumentParser

from offline_page import ROOT, run_page
from test_social_scenes_offline import FIXTURE, SOURCES, settle
from test_world_shell_offline import VIEWPORTS, seed


def verify(page, out, report, role):
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text(), dict(type=role))
    page.wait_for_function("()=>[...remotePresence.heroes.values()].some(h=>h.avatar.current)")
    page.evaluate("""()=>{
      const v=worldPreview,l=v.live,w=v.liveWorld;
      v.setPaused(false);
      const source=Object.values(w.entities).find(e=>e.kind===3&&e.name==='East');
      const monster=w.entities['4:23'];
      const avatar=remotePresence.heroes.get(source.key).avatar,draw=avatar.draw;
      const steps=window.areaSteps=[];
      const state=()=>JSON.stringify([w.player.hp,w.player.stats,w.skill_operation,monster.hp,w.combat]);
      const initial=state();
      avatar.draw=function(ctx,actor,camera,action,pose){
        if(action===3&&pose)steps.push([pose.step,pose.direction]);
        return draw.apply(this,arguments);
      };
      window.playArea=async skill=>{
        steps.length=0;
        gameplay.log=[];
        const target=skill===12?source:monster;
        const event={type:'skill_area_broadcast',epoch:l.epoch,entry_generation:l.entryGeneration,
          skill,level:skill===11?1:2,raw_result:1};
        for(const [key,row] of Object.entries({source,target})){
          event[key]=row.key;event[key+'_id']=row.id;event[key+'_kind']=row.kind;
          event[key+'_entry_generation']=row.entry_generation;
        }
        for(const patch of [{entry_generation:l.entryGeneration-1},{epoch:l.epoch-1},
           {target_entry_generation:target.entry_generation+1},{level:9}]){
          await l.event({...event,id:l.lastId+1,...patch});
          if(remotePresence.casts.size||gameplay.log.length)throw Error('Stale observation');
        }
        event.id=l.lastId+1;
        await l.event(event);await l.event({...event});
        v.render();
        if(remotePresence.casts.size!==1||!remotePresence.casts.get(source.key)?.area)throw Error('Missing cast');
      };
      window.areaCheck=()=>({steps:steps.slice(),same:state()===initial,
        posts:socialFixture.posts.length,logs:gameplay.log.filter(s=>s.includes('旁观，施法中心')).length});
    }""")
    report.update(synthetic=True, player_time_seconds=0, role=role)
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        settle(page)
        for skill in (11, 12, 13):
            page.evaluate('skill=>playArea(skill)', skill)
            page.wait_for_function('areaSteps.some(([step])=>step>=6)', timeout=3500)
            page.screenshot(path=out/f'{width}x{height}-{skill}.png')
            page.wait_for_function('!remotePresence.casts.size', timeout=3500)
            data = page.evaluate('areaCheck()')
            samples = data.pop('steps')
            steps = [s for s, _ in samples]
            assert steps == sorted(steps) and len(set(steps)) >= 6, steps
            assert min(steps) >= 0 and max(steps) < (20 if role < 2 else 21), steps
            assert {d for _, d in samples} == {0 if skill == 12 else 6}, samples
            assert data == dict(posts=0, logs=1, same=True), data
            report['checks'].append(dict(viewport=[width, height], skill=skill, pose_steps=len(set(steps)), **data))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--role', type=int, choices=range(4), default=0)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 'remote-area-', (*SOURCES, __file__),
                              lambda *a: verify(*a, args.role)))
