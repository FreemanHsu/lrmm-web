"""Normal original-pixel pet20 display; explicitly synthetic 0/1/14 receipts."""
import argparse,json,sys
from offline_page import ROOT,run_page
from test_pet_target_offline import SETUP
sys.path.insert(0,str(ROOT/'gateway'))
from pet_target_skill import profile
HISTORY='docs/evidence/t899-pet20-root/actual02/report.json'

INSTRUMENT=r'''()=>{
 window.__visualSeed=structuredClone(__petSeed);window.__visualCase=0;
 window.__visualReset=async()=>{const s=structuredClone(__visualSeed);s.epoch+=++__visualCase;await __petSync(s);__calls=[];window.__visualWorldStats=JSON.stringify([s.world.player.stats,s.world.pets['0:0'].stats,s.world.entities['4:23'].hp]);};
 window.__visualReceipt=()=>{const b=__calls.at(-1).body;return {kind:'pet_target',request_id:b.request_id,epoch:b.epoch,skill:20,level:2,caster:structuredClone(b.caster),target:structuredClone(b.target),expected:{mp:50,cost:10},status:'pending',mp_observed:false,result_observed:false,raw_result:null,started_ms:worldPreview.live.bridgeNow(),cooldown_until:worldPreview.live.bridgeNow()+5000}};
 window.__visualResult=async code=>{const pending=__visualReceipt();await __petEvent({type:'pet_target_operation',operation:pending});window.__visualTerminal={...pending,status:code===0?'failed':code===14?'resisted':'confirmed',mp_observed:code!==0,result_observed:true,raw_result:code};await __petEvent({type:'pet_target_operation',operation:__visualTerminal});worldPreview.render()};
 window.__binding=()=>{const i=petTargetPresentation.instances[0];return i?{...i.actors,logicTick:Math.floor(worldPreview.sim.time/25),casterAction:0,targetAction:0,casterDead:false,targetDead:false}:null};
 window.__layers=()=>petTargetPresentation.instances.flatMap(i=>i.effects.filter(e=>!e.removed).map(e=>({resource:e.spec.resource,step:e.step,visible:e.spec.steps[e.step].visible&&e.spec.frames[e.spec.steps[e.step].frame].pixels.length>0,completed:e.completed})));
 window.__authoritySame=()=>JSON.stringify([worldPreview.liveWorld.player.stats,worldPreview.liveWorld.pets['0:0'].stats,worldPreview.liveWorld.entities['4:23'].hp])===__visualWorldStats;
 window.__drawCalls=[];window.__renderOrder=[];const c=document.getElementById('world').getContext('2d'),draw=c.drawImage;
 c.drawImage=function(...args){const src=args[0]?.src||'';if(src.endsWith('/gameplay/208.png')){__drawCalls.push(args.slice(1));__renderOrder.push('pet208')}if(src.endsWith('/gameplay/1.png'))__renderOrder.push('target1');return draw.apply(this,args)};
 const fx=petTargetPresentation.drawTargetAfterBody.bind(petTargetPresentation);
 petTargetPresentation.drawTargetAfterBody=(...args)=>{const out=fx(...args);__renderOrder.push(out?'pet20_effect':'pet20_empty');return out};
 window.__poseTextureMatches=()=>{__drawCalls=[];worldPreview.render();const pose=petTargetPresentation.casterPose(__binding());if(!pose)return false;const pack=gameplay.actorAssets['208'],step=pack.clips['3:'+pose.direction].steps[pose.step],t=pack.textures[step.texture];return __drawCalls.some(v=>JSON.stringify(v.slice(0,4))===JSON.stringify([t.sx,t.sy,t.w,t.h]))};
}'''

def verify(page,out,r):
    state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='before_cast')
    p=state['world']['pets']['0:0'];caster={k:p[k]for k in ('slot','generation','resource','level')}
    state['pet_target_capabilities']={'casters':[dict(caster=caster,profile=profile(caster),cooldown_until=0)]}
    r.update(historical_seed=HISTORY,synthetic_results=[0,1,14],limits=['Normal Chrome with original assets and synthetic receipts; no new real success/resistance or consumption.','Audio is off here; original audio bytes and module synthetic timing checked separately.','Target action2/species sound and original Windows same-tick playback remain partial.'])
    def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
    def cast(code):
        page.evaluate('__visualReset()')
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
        page.locator('#pet-target-caster').select_option('0');page.locator('#pet-target-select').click();page.locator('#pet-target-confirm').click()
        page.evaluate('__visualResult',code)
    page.evaluate(SETUP,state);page.evaluate(INSTRUMENT)
    page.wait_for_function('gameplay.images["208"]?.complete && gameplay.images["208"].naturalWidth>0')
    check('PetTargetPresentation.validPack(PET_TARGET_ASSETS) && gameplay.actorAssets["208"].source==="mh067"','normal page loads strict original pack and actual208 atlas')
    cast(0)
    check('petTargetPresentation.instances.length===0 && __authoritySame()','actual-like result0 gives no pose, effect or invented stat change')
    cast(1)
    check('JSON.stringify(__layers().map(e=>e.resource))===JSON.stringify(["ef090","ef091"]) && __layers()[0].visible && !__layers()[1].visible','success creates two original layers together with091 initially hidden')
    check('__poseTextureMatches() && petTargetPresentation.casterPose(__binding()).action===3','normal208 body draws original action3 clip, not owner pose')
    check('!selfHealPresentation.pose() && !selfEvasionPresentation.pose() && __authoritySame()','pet visual leaves owner pose and all authoritative values unchanged')
    page.evaluate('__renderOrder=[];worldPreview.render()')
    check('__renderOrder.indexOf("pet20_effect")===__renderOrder.indexOf("target1")+1','pet layers render immediately after target body in normal Y queue')
    page.evaluate('worldPreview.advance(475)')
    check('petTargetPresentation.instances[0].tick===19 && !__layers()[1].visible && __poseTextureMatches()','19 effective phases keep091 hidden and208 original pose active')
    page.evaluate('worldPreview.advance(25)')
    check('petTargetPresentation.instances[0].tick===20 && __layers()[1].visible','091 becomes visible exactly at phase20')
    page.locator('#world').screenshot(path=str(out/'success-500ms.png'))
    page.evaluate('worldPreview.advance(100)')
    check('petTargetPresentation.instances[0].tick===24 && petTargetPresentation.casterPose(__binding())===null','208 twelve50ms steps return pose after600ms')
    page.evaluate('worldPreview.advance(1450)')
    check('petTargetPresentation.instances[0].tick===82 && __layers().length===1 && __layers()[0].completed && __layers()[0].step===0','090 terminal wraps at82 phases before next owner cleanup')
    page.evaluate('worldPreview.advance(25)')
    check('petTargetPresentation.instances.length===0 && __authoritySame()','next phase clears finite layers without state writes')
    cast(14)
    check('JSON.stringify(__layers().map(e=>e.resource))===JSON.stringify(["ef090","ef091","ef308"])','resistance retains both original layers then adds308')
    page.evaluate('worldPreview.advance(800)')
    check('petTargetPresentation.instances[0].tick===32 && !__layers()[2].visible','original17-step empty308 is still invisible at800ms')
    page.evaluate('worldPreview.advance(50)')
    check('petTargetPresentation.instances[0].tick===34 && __layers()[2].visible','original ordinary308 first nonempty frame appears at850ms')
    page.locator('#world').screenshot(path=str(out/'resisted-850ms.png'))
    page.evaluate('__petEvent({type:"pet_target_operation",operation:__visualTerminal})')
    check('petTargetPresentation.instances.length===1 && petTargetPresentation.instances[0].tick===34','duplicate live receipt does not recreate or reset effect')
    page.evaluate('''async()=>{const s=structuredClone(__visualSeed);s.epoch=worldPreview.live.epoch;s.pet_target_operation=__visualTerminal;await __petSync(s)}''')
    check('petTargetPresentation.instances.length===0','full snapshot does not replay past confirmed resistance')
    cast(1);page.evaluate('__petEvent({type:"entity_removed",key:"4:23"})')
    check('petTargetPresentation.instances.length===0','target removal immediately releases current visual binding')
    cast(1);page.evaluate('worldPreview.setPaused(false)')
    page.wait_for_function('petTargetPresentation.instances[0]?.tick>=2')
    page.evaluate('worldPreview.setPaused(true)')
    check('petTargetPresentation.instances[0].tick>=2 && __authoritySame()','normal RAF advances original25ms lifecycle without authoritative changes')
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('petTargetPresentation.instances.length===0 && petTargetPresentation.soundStates.size===0','pagehide releases visuals and audio ownership')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t907-pet20-visual-',(__file__,'tests/browser/test_pet_target_offline.py',HISTORY),verify))
