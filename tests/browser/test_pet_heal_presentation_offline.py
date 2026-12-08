"""Normal world: replay real T716 receipt, original resources, synthetic time/actions.
Static-only Chrome, zero game requests; does not claim new live/Windows visuals.
"""
import argparse
import json
from offline_page import ROOT, run_page

HISTORY='docs/evidence/t716-pet-heal-actual02/report.json'
SETUP=r'''async ({state,operation})=>{
 const live=worldPreview.live;window.__seed=structuredClone(state);window.__op=structuredClone(operation);
 window.__clock=1000;petHealPresentation.now=()=>__clock;
 window.__sounds=[];const audio=petHealPresentation.audioFactory;
 petHealPresentation.audioFactory=url=>{const a=audio(url),row={url,a,playing:0,errors:0};__sounds.push(row);a.addEventListener('playing',()=>row.playing++);a.addEventListener('error',()=>row.errors++);return a};
 window.__hydrate=async patch=>{const s=structuredClone(__seed);Object.assign(s,patch);s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(s,live.generation);worldPreview.setPaused(true)};
 await __hydrate();
 window.__emit=async op=>live.event({type:'skill_operation',epoch:live.epoch,id:Math.max(live.lastId,petHealUI.eventId)+1,operation:op});
 window.__target=()=>worldPreview.sim.pets.find(a=>a.serverSlot===__op.target.slot+1);
 window.__trace=[];window.__reads=[];window.__targetReads=[];const ctx=document.getElementById('world').getContext('2d'),get=ctx.getImageData.bind(ctx);
 ctx.getImageData=(...args)=>{__reads.push(args);return get(...args)};
 const pet=gameplay.pet.bind(gameplay);gameplay.pet=(a,...rest)=>{__trace.push('body:'+a.serverSlot);return pet(a,...rest)};
 const draw=petHealPresentation.drawTarget.bind(petHealPresentation);petHealPresentation.drawTarget=(ctx,a,...rest)=>{const n=__reads.length;draw(ctx,a,...rest);if(__reads.length>n){__trace.push('effect:'+a.serverSlot);__targetReads.push(...__reads.slice(n))}};
 window.__render=()=>{__trace=[];__reads=[];__targetReads=[];worldPreview.render();return {trace:__trace,reads:__reads,targetReads:__targetReads}};
 const badge=document.createElement('p');badge.textContent='OFFLINE / T716 历史回执 · 原资源表现 · 合成时钟与移动 · 零实服请求';badge.style='background:#8b1616;color:white;padding:8px';document.querySelector('.map-area').prepend(badge);
}'''

def verify(page,out,r):
    source=json.loads((ROOT/HISTORY).read_text());state=next(x['state'] for x in source['steps'] if x['step']=='before_cast')
    r.update(historical_state_and_receipt=True,synthetic_clock_and_movement=True,limits=['No new live operation or Windows side-by-side visual/audio timing.','Only resources2035/2034 target posture supported.','Chrome decoded playback is not human listening.'])
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    page.evaluate(SETUP,dict(state=state,operation=source['cast_receipt']));page.wait_for_load_state('networkidle')
    check('!petHealPresentation.current && !!petHealPresentation.pack','snapshot cannot start presentation; original pack loaded')
    page.locator('#sound-enabled').check();page.locator('#sound-volume').fill('0.2');page.locator('#sound-volume').dispatch_event('input')
    page.evaluate('__emit({...__op,status:"pending",mp_observed:false,hp_observed:false,success_observed:false})')
    check('!petHealPresentation.current && __sounds.length===0','pending receipt is silent')
    page.evaluate('__emit(__op)')
    r['start_diagnostic']=page.evaluate('()=>({ready:worldPreview.live.ready,epoch:worldPreview.live.epoch,actor:__target(),current:petHealPresentation.current&&{tick:petHealPresentation.current.tick},clip:gameplay.actorAssets[2035].clips["2:0"]})')
    check('petHealPresentation.casterPose()?.step===0 && petHealPresentation.targetPose(__target(),2,2035)?.step===0','actual confirmed receipt starts separate caster/target poses')
    page.wait_for_function('__sounds.length===1 && __sounds[0].playing===1')
    check('__sounds[0].a.volume===0.2 && __sounds[0].a.duration>2.23 && __sounds[0].a.duration<2.25','original sound95 decodes and plays once')
    draw=page.evaluate('__render()');r['normal_draw_order']=draw['trace']
    assert draw['trace'].count('effect:2')==1 and draw['trace'].index('effect:2')==draw['trace'].index('body:2')+1
    assert not any(x in draw['trace'] for x in ('effect:1','effect:3'));r['checks'].append('effect follows only matching target body inside normal Y sort')
    page.evaluate('__clock=1300;__render()')
    check('petHealPresentation.casterPose().step===8 && petHealPresentation.targetPose(__target(),2,2035).step===6','original independent 25/50ms actor timelines')
    page.locator('#world').screenshot(path=str(out/'target-heal-original-offline.png'))
    page.evaluate('__emit(__op)');check('__sounds.length===1 && petHealPresentation.casterPose().step===8','duplicate success cannot restart sound or poses')
    before=page.evaluate('__render().targetReads');page.evaluate('__target().pos.x+=64');after=page.evaluate('__render().targetReads')
    assert len(before)==len(after)==1 and after[0][0]-before[0][0]==64;r['checks'].append('attached effect follows target rendered position')
    page.evaluate('worldPreview.sim.player.action=1;__render()')
    check('!petHealPresentation.casterPose() && !!petHealPresentation.targetPose(__target(),2,2035) && !!petHealPresentation.current','owner movement cancels only caster pose')
    page.evaluate('__target().action=1;__render()')
    check('!petHealPresentation.targetPose(__target(),2,2035) && !!petHealPresentation.current','target movement cancels only target pose')
    page.evaluate('__clock=3050;__render()');check('petHealPresentation.current?.tick===82','effect reset frame remains at2050ms')
    page.evaluate('__clock=3075;__render()');check('!petHealPresentation.current','effect removed on following25ms tick')
    page.evaluate('async()=>{await __hydrate();__clock=4000;await __emit({...__op,request_id:"synthetic-second"})}')
    page.evaluate('__clock=4750;__render()');check('!petHealPresentation.casterPose() && petHealPresentation.targetPose(__target(),2,2035)?.step===15','target full1050ms lasts beyond caster750ms')
    page.evaluate('__clock=5050;__render()');check('!petHealPresentation.targetPose(__target(),2,2035) && !!petHealPresentation.current','target action stops after21 steps without looping')
    page.evaluate('()=>{__target().generation++;gameplay.world.pets["0:1"].generation++;__render()}')
    check('!petHealPresentation.current && petHealPresentation.sounds.size===0','slot replacement clears old target visual and sounds')
    page.evaluate('async()=>{const s=structuredClone(__seed);s.world.skill_operation=__op;await __hydrate(s);await __emit(__op)}')
    check('!petHealPresentation.current','hydrated terminal and same delayed event never replay')
    page.evaluate('async()=>{await __hydrate();await __emit({...__op,kind:"self_heal",target:"self",request_id:"synthetic-self"});worldPreview.render()}')
    check('selfHealPresentation.pose()?.direction===0 && !petHealPresentation.current','existing self-heal normal renderer remains independent')
    page.evaluate('window.dispatchEvent(new PageTransitionEvent("pagehide",{persisted:true}))')
    check('!petHealPresentation.current && !selfHealPresentation.current && petHealPresentation.sounds.size===0','page lifecycle clears all old visuals and audio')
    r['audio']=page.evaluate('__sounds.map(s=>({url:s.url,playing:s.playing,errors:s.errors}))')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    return run_page(a.output,'t720-pet-heal-browser-',[__file__,HISTORY],verify)
if __name__=='__main__':raise SystemExit(main())
