"""Real Chrome, synthetic observer event, original local self-heal timeline, no socket."""
from argparse import ArgumentParser

from offline_page import ROOT, run_page
from test_social_scenes_offline import FIXTURE, SOURCES, settle
from test_world_shell_offline import VIEWPORTS, seed


def verify(page, out, report):
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text(), True)
    page.wait_for_function("""()=>[...remotePresence.heroes.values()].some(h=>h.avatar.current)""")
    page.evaluate("""()=>{
      const timeline=selfHealPresentation, original=timeline.drawAt;
      if(!timeline.pack)throw Error('Missing approved self-heal assets');
      const v=worldPreview,l=v.live,w=v.liveWorld;
      const source=Object.values(w.entities).find(e=>e.kind===3&&e.name==='East');
      const samples=window.healSamples=[];
      const avatar=remotePresence.heroes.get(source.key).avatar;
      const draw=avatar.draw, steps=window.healSteps=[];
      avatar.draw=function(ctx,actor,camera,action,pose){
        if(pose&&pose.action===3&&action===3&&pose.direction===0)steps.push(pose.step);
        return draw.apply(this,arguments);
      };
      timeline.drawAt=function(tick,ctx,position,camera){
        const remote=position===v.remoteActors.get(source.key)?.player.pos;
        if(!remote)return original.apply(this,arguments);
        const write=ctx.putImageData;
        let count=0;
        ctx.putImageData=function(...args){count++;return write.apply(this,args)};
        try{original.apply(this,arguments)}
        finally{ctx.putImageData=write}
        samples.push({tick,count});
      };
      window.replayHeal=async()=>{
        samples.length=steps.length=0;
        const e={type:'skill_broadcast',id:l.lastId+1,epoch:l.epoch,entry_generation:l.entryGeneration,
          skill:6,level:5,raw_result:1};
        for(const key of ['source','target']){
          e[key]=source.key;e[key+'_id']=source.id;e[key+'_kind']=3;
          e[key+'_entry_generation']=source.entry_generation;
        }
        await l.event(e);await l.event({...e});
        v.render();
      };
    }""")
    report.update(synthetic=True, player_time_seconds=0)
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        settle(page)
        page.evaluate('replayHeal()')
        page.wait_for_function('healSamples.some(s=>s.tick>=18)', timeout=3500)
        page.screenshot(path=out/f'{width}x{height}-selfheal.png')
        page.wait_for_function('!remotePresence.casts.size', timeout=3500)
        data = page.evaluate("""()=>({
          samples:healSamples.slice(),steps:healSteps.slice(),ownerCast:!!selfHealPresentation.current,
          sounds:selfHealPresentation.sounds.size,seen:selfHealPresentation.seen.size,
          posts:socialFixture.posts.length
        })""")
        samples = data.pop('samples')
        steps = data.pop('steps')
        assert len(set(steps)) >= 6 and steps == sorted(steps) and max(steps)<20, steps
        assert not any(data.values()), data
        ticks = [s['tick'] for s in samples]
        assert len(set(ticks)) >= 10 and ticks == sorted(ticks), ticks
        assert 0 <= min(ticks) < 18 and 70 <= max(ticks) < 83, ticks
        assert all(s['count']==1 for s in samples), samples[:6]
        report['checks'].append(dict(viewport=[width,height], frames=len(ticks), ticks=len(set(ticks)),
                                     first=ticks[0], last=ticks[-1], pose_steps=len(set(steps)), **data))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 'remote-heal-', (*SOURCES, __file__), verify))
