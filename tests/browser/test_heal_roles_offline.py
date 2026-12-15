"""Offline Chrome, remapped healing or synthetic evasion on the same scene."""
import argparse
import json
import sys
from offline_page import ROOT, run_page
from test_area_heal_presentation_offline import HISTORY, SETUP
from test_world_shell_offline import VIEWPORTS


def run(page,out,report,archive,evasion=False):
    if archive:
        sys.path.insert(0,str(ROOT/'tools'))
        from review_healing_targets import verify
        rows = verify()
    else:
        rows = [dict(kind=i,raw_result=1,value=81,hp_observed=True) for i in (1,3)]
    report.update(synthetic=True, remapped_rows=archive, live=False, player_time_seconds=0)
    state = next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='before_cast')
    page.evaluate(SETUP,state)
    page.evaluate("""()=>{
      const draw=liveAvatar.draw;
      liveAvatar.draw=function(ctx,actor,camera,action,pose){
        if(action!==3||!pose)return draw.apply(this,arguments);
        const pack=this.current,clip=pack.clips.find(c=>c.action===3&&c.direction===pose.direction);
        const tile=clip.steps[pose.step].tile,write=ctx.drawImage;
        let samples=0;
        ctx.drawImage=(...a)=>{
          if(a[0]===this.image&&a[1]===tile%pack.atlas_columns*pack.tile_width&&
             a[2]===Math.floor(tile/pack.atlas_columns)*pack.tile_height)samples++;
          return write.apply(ctx,a);
        };
        try{return draw.apply(this,arguments)}
        finally{ctx.drawImage=write;window.healDraw={type:pack.character_type,step:pose.step,samples}}
      };
      window.healAt=ms=>{
        window.healDraw=null;window.healClock=ms;
        worldPreview.render();
        return window.healDraw;
      };
      window.healSetup=async type=>{
        const s=__fireState,w=s.world;s.epoch++;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
        w.skill_operation=null;
        Object.assign(w.player,{type,color:[8569,10719,5624,605][type]});
        w.inventory.equipment={};
        const c=s.latest.find(r=>r.slot===0).cell;
        for(const u of s.latest){u.cell=[c[0]+u.slot,c[1]];u.target=[...u.cell]}
        await __seedFire();
        window.healClock=0;
        areaHealPresentation.now=selfHealPresentation.now=selfEvasionPresentation.now=()=>healClock;
      };
      window.healReplay=({rows,area,evasion})=>{
        const v=worldPreview,w=v.liveWorld,id=w.player.entity_id;
        const target=kind=>({id,kind,generation:kind===3?0:w.pets['0:'+kind].generation,
                                      resource:kind===3?0:w.pets['0:'+kind].resource});
        const op={epoch:v.live.epoch,status:'confirmed',request_id:area?'area':'single',
                  raw_result:1,mp_observed:true};
        if(evasion)Object.assign(op,{kind:'self_effect',skill:1,level:2,target:'self',
          expected:{mp:60,cost:12,effect:1},success_observed:true,effect_observed:true});
        else if(area)Object.assign(op,{kind:'area_heal',skill:12,level:1,target:target(3),
          expected:{mp:70,cost:70},area_observed:true,results:rows.map(r=>({...r,id,target:target(r.kind)}))});
        else Object.assign(op,{kind:'self_heal',skill:6,level:5,target:null,hp_observed:true,success_observed:true});
        const assets=()=>JSON.stringify([w.player,w.pets,w.inventory]);
        window.healBefore=assets();window.healAssets=assets;
        __fireEvent({type:'skill_operation',operation:op});
        __fireEvent({type:'skill_operation',operation:structuredClone(op)});
        const a=areaHealPresentation;
        return {area:a.instances.map(i=>[i.target.kind,i.effects.length]),
          self:selfHealPresentation.seen.size,dodge:selfEvasionPresentation.seen.size};
      };
    }""")
    for role,(width,height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width,height=height))
        for area in ((False,) if evasion else (True,False)):
            page.evaluate('healSetup',role)
            page.wait_for_function('type=>liveAvatar.current?.character_type===type',arg=role)
            result = page.evaluate('healReplay',dict(area=area,rows=rows,evasion=evasion))
            assert result==dict(area=[[1,1],[3,2]] if area else [],self=int(not area and not evasion),
                                dodge=int(evasion)), (role,result)
            ticks = 30 if role<2 else 32
            if evasion:
                assert page.evaluate('healAt(300)?.samples===1')
                page.locator('#world').screenshot(path=out/f'evasion-{role}.png')
                # Start a separate synthetic entry for the complete monotonic timeline.
                page.evaluate('healSetup',role)
                page.wait_for_function('type=>liveAvatar.current?.character_type===type',arg=role)
                assert page.evaluate('healReplay',dict(area=False,rows=[],evasion=True))==result
            actual = page.evaluate('n=>Array.from({length:n+1},(_,t)=>healAt(t*25))',ticks)
            expected = [dict(type=role,step=t//3*2+int(t%3==2),samples=1) for t in range(ticks)]
            assert actual==expected+[None], (role,area,actual[0],actual[-3:])
            assert page.evaluate('healAssets()===healBefore && __calls.length===0')
            report['checks'].append(dict(type=role,area=area,evasion=evasion,steps=expected[-1]['step']+1,ticks=ticks))
            if evasion:
                assert page.evaluate('selfEvasionPresentation.current.tick===healClock/25')
                assert page.evaluate('healAt(900)===null && selfEvasionPresentation.current.tick===36')
                assert page.evaluate('healAt(1025)===null && !selfEvasionPresentation.current')
            elif role==2:
                page.locator('#world').screenshot(path=out/('area.png' if area else 'self.png'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--archive',action='store_true')
    mode.add_argument('--evasion',action='store_true')
    args=parser.parse_args()
    sources=(__file__, HISTORY, 'tests/browser/test_area_heal_presentation_offline.py',
             'tests/browser/test_fireball_offline.py','tests/browser/test_world_shell_offline.py',
             'tools/review_healing_targets.py')
    raise SystemExit(run_page(args.output,'heal-roles-',sources,lambda *a:run(*a,args.archive,args.evasion)))
