"""Two fireball families with synthetic observer events, local art and isolated Chrome."""
from argparse import ArgumentParser

from offline_page import ROOT, run_page
from test_social_scenes_offline import FIXTURE, SOURCES, settle
from test_world_shell_offline import VIEWPORTS, seed

SAMPLER = 'tests/browser/fireball_observation.js'
PIXELS = 'tests/browser/cast_pose_fixture.js'


def verify(page, out, report):
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text(), True)
    page.wait_for_function("()=>[...remotePresence.heroes.values()].some(h=>h.avatar.current)")
    page.evaluate((ROOT/SAMPLER).read_text())
    page.evaluate("""async()=>{
      const v=worldPreview,l=v.live,w=v.liveWorld;
      v.setPaused(false);
      const source=Object.values(w.entities).find(e=>e.kind===3&&e.name==='East');
      const [x,y]=l.motion.get(0).cell;
      const target={kind:4,id:999,key:'4:999',entry_generation:900022,resource:419,
        cell:[x-2,y],status:0,hp:600,budget:5,direction:0};
      if(w.entities[target.key])throw Error('Occupied fixture slot');
      await l.event({type:'entity',id:l.lastId+1,epoch:l.epoch,entity:target});
      const proto=LowFireballPresentation.prototype,draw=proto._draw;
      const avatar=remotePresence.heroes.get(source.key).avatar,body=avatar.draw;
      const writes=window.fireWrites=[],steps=window.fireSteps=[];
      avatar.draw=function(ctx,a,camera,action,pose){
        if(action===3&&pose)steps.push(pose.step);
        return body.apply(this,arguments);
      };
      proto._draw=function(attach){
        const result=draw.apply(this,arguments);
        if(result&&this.observer)writes.push(attach);
        return result;
      };
      window.replayFire=async level=>{
        writes.length=steps.length=fireballSamples.length=0;
        const event={type:'skill_broadcast',id:l.lastId+1,epoch:l.epoch,entry_generation:l.entryGeneration,
          skill:8,level,raw_result:1};
        for(const [key,row] of Object.entries({source,target})){
          event[key]=row.key;event[key+'_id']=row.id;event[key+'_kind']=row.kind;
          event[key+'_entry_generation']=row.entry_generation;
        }
        await l.event(event);await l.event({...event});
        v.render();
      };
    }""")
    report.update(synthetic=True, player_time_seconds=0)
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        for kind in range(4):
            page.evaluate("""kind=>{
              const e=Object.values(worldPreview.liveWorld.entities).find(e=>e.name==='East');
              Object.assign(e,{type:kind,resource:kind,color:[8569,10719,5624,605][kind]});
              worldPreview.render();
            }""", kind)
            page.wait_for_function("""kind=>[...remotePresence.heroes.values()].some(
                h=>h.avatar.current?.character_type===kind)""", arg=kind)
            settle(page)
            comparison = page.evaluate((ROOT/PIXELS).read_text(), kind)
            assert comparison['ticks'] == 16 * (30 if kind < 2 else 32), comparison
            report.setdefault('pixel_checks', []).append(dict(viewport=[width, height], **comparison))
            for level in (1, 3):
                page.evaluate('replayFire', level)
                page.wait_for_function('fireWrites.includes(2)', timeout=3500)
                page.screenshot(path=out/f'{width}x{height}-type-{kind}-level-{level}.png')
                page.wait_for_function('!remotePresence.casts.size', timeout=6000)
                rows, writes, steps, owner = page.evaluate("""()=>[fireballSamples,fireWrites,fireSteps,
                    !!lowFireballPresentation.current||lowFireballPresentation.sounds.size||
                    lowFireballPresentation.seen.size||socialFixture.posts.length]""")
                assert not owner and len(rows) == 1 and rows[0]['observer'], rows
                expected = ['ef002']*3 if level == 1 else ['ef011', 'ef010']
                assert [e['resource'] for e in rows[0]['effects']] == expected, rows
                assert all(e['frames'] and e['end'] is not None for e in rows[0]['effects']), rows
                assert set(writes) == ({1, 2} if level == 1 else {2}), writes
                assert steps == sorted(steps) and len(set(steps)) >= 6 and max(steps) < (20 if kind < 2 else 21), steps
                report['checks'].append(dict(viewport=[width,height], type=kind, level=level, samples=rows,
                                             caster=writes.count(1), target=writes.count(2), pose_steps=len(set(steps))))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 'remote-fireball-', (*SOURCES, SAMPLER, PIXELS, __file__), verify))
