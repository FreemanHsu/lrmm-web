"""Real Chrome, synthetic observer event, local heal, evasion, counter or shield timeline, no socket."""
from argparse import ArgumentParser

from offline_page import ROOT, run_page
from test_social_scenes_offline import FIXTURE, SOURCES, settle
from test_world_shell_offline import VIEWPORTS, seed


def verify(page, out, report, *, shield=False, role=0, evasion=False, counter=0):
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text(), dict(type=role))
    page.wait_for_function("""()=>[...remotePresence.heroes.values()].some(h=>h.avatar.current)""")
    page.evaluate("""([shield,evasion,counter])=>{
      const timeline=counter?counterPresentation:shield?ownerShieldPresentation:evasion?selfEvasionPresentation:selfHealPresentation;
      const original=timeline.drawAt;
      if(!timeline.pack)throw Error('Missing approved skill assets');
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
          skill:counter?3:shield?7:evasion?1:6,level:counter||(shield?1:evasion?2:5),raw_result:1};
        for(const key of ['source','target']){
          e[key]=source.key;e[key+'_id']=source.id;e[key+'_kind']=3;
          e[key+'_entry_generation']=source.entry_generation;
        }
        await l.event(e);await l.event({...e});
        v.render();
      };
    }""", [shield,evasion,counter])
    skill = f'counter-{counter}' if counter else 'shield' if shield else 'evasion' if evasion else 'selfheal'
    report.update(synthetic=True, player_time_seconds=0, skill=skill, role=role)
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        settle(page)
        page.evaluate('replayHeal()')
        page.wait_for_function('healSamples.some(s=>s.tick>=18)', timeout=3500)
        page.screenshot(path=out/f'{width}x{height}-{skill}.png')
        page.wait_for_function('!remotePresence.casts.size', timeout=3500)
        data = page.evaluate("""()=>({
          samples:healSamples.slice(),steps:healSteps.slice(),
          ownerCast:!!(selfHealPresentation.current||ownerShieldPresentation.current||selfEvasionPresentation.current||counterPresentation.current),
          sounds:selfHealPresentation.sounds.size+ownerShieldPresentation.soundStates.size+selfEvasionPresentation.soundStates.size+counterPresentation.soundStates.size,
          seen:selfHealPresentation.seen.size+ownerShieldPresentation.seen.size+selfEvasionPresentation.seen.size+counterPresentation.seen.size,
          posts:socialFixture.posts.length
        })""")
        samples = data.pop('samples')
        steps = data.pop('steps')
        assert len(set(steps)) >= 6 and steps == sorted(steps) and max(steps)<(20 if role<2 else 21), steps
        assert not any(data.values()), data
        ticks = [s['tick'] for s in samples]
        assert len(set(ticks)) >= 10 and ticks == sorted(ticks), ticks
        duration = [59 if shield else 41 if evasion else 83, 31, 31, 35, 35, 67][counter]
        if counter in (1, 2) and role >= 2:
            duration = 32
        assert 0 <= min(ticks) < 18 and duration-(9 if shield else 13) <= max(ticks) < duration, ticks
        # EF413 has a blank first frame, also shown at completion.
        def visible(tick):
            if counter in (1, 2):
                return 16 <= tick < 30
            return not evasion or 2 <= tick < 40
        assert any(s['count'] for s in samples)
        assert all(s['count']==int(visible(s['tick'])) for s in samples), samples[:6]
        report['checks'].append(dict(viewport=[width,height], frames=len(ticks), ticks=len(set(ticks)),
                                     first=ticks[0], last=ticks[-1], pose_steps=len(set(steps)), **data))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    family = parser.add_mutually_exclusive_group()
    family.add_argument('--shield', action='store_true')
    family.add_argument('--evasion', action='store_true')
    family.add_argument('--counter', type=int, choices=range(1,6), default=0)
    parser.add_argument('--role',type=int,choices=range(4),default=0)
    args = parser.parse_args()
    if args.shield and args.role:
        parser.error('Shield observations are limited to role 0')
    prefix = 'remote-counter-' if args.counter else 'remote-shield-' if args.shield else 'remote-evasion-' if args.evasion else 'remote-heal-'
    raise SystemExit(run_page(args.output, prefix, (*SOURCES, __file__),
                              lambda *a: verify(*a, shield=args.shield, role=args.role, evasion=args.evasion, counter=args.counter)))
