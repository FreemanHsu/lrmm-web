"""Normal pet18 original presentation; synthetic current receipts, no live APIs."""
import argparse,gzip,json
from offline_page import ROOT,run_page
from test_pet_positive_offline import SETUP,HISTORY
INSTRUMENT=r'''()=>{
 window.__case=0;
 window.__visualReset=async()=>{const s=__positiveState;s.epoch=1827+(++__case);s.world.map_collision.epoch=s.epoch;s.world.skill_effects.epoch=s.epoch;s.pet_positive_operation=null;await __seedPositive();__calls=[];};
 window.__terminal=code=>{const b=__calls.at(-1).body,t=worldPreview.live.bridgeNow();window.__visualOp={kind:'pet_positive',request_id:b.request_id,epoch:b.epoch,skill:18,level:3,caster:b.caster,target:b.target,expected:{mp:60,cost:16,effect:5},status:code===1?'confirmed':code===14?'resisted':'failed',mp_observed:code!==0,result_observed:true,effect_observed:code===1,raw_result:code,started_ms:t-.5,write_started_ms:t,cooldown_until:t+5000};__positiveEvent({type:'pet_positive_operation',operation:structuredClone(__visualOp)});worldPreview.render()};
 window.__binding=()=>{const i=petPositivePresentation.instances[0];return i?{...i.actors,logicTick:Math.floor(worldPreview.sim.time/25),casterAction:0,targetAction:0,casterDead:false,targetDead:false,targetDirection:worldPreview.sim.player.direction}:null};
 window.__drawCalls=[];window.__renderOrder=[];const ctx=document.getElementById('world').getContext('2d'),draw=ctx.drawImage;
 ctx.drawImage=function(...args){if((args[0]?.src||'').endsWith('/gameplay/278.png'))__drawCalls.push(args.slice(1));return draw.apply(this,args)};
 const av=liveAvatar.draw.bind(liveAvatar);liveAvatar.draw=(...args)=>{__renderOrder.push('owner');return av(...args)};
 const fx=petPositivePresentation.drawTargetAfterBody.bind(petPositivePresentation);petPositivePresentation.drawTargetAfterBody=(...args)=>{const yes=fx(...args);__renderOrder.push(yes?'effect':'empty');return yes};
 window.__poseTextureMatches=()=>{__drawCalls=[];worldPreview.render();const pose=petPositivePresentation.casterPose(__binding());if(!pose)return false;const p=gameplay.actorAssets['278'],f=p.clips['3:'+pose.direction].steps[pose.step],t=p.textures[f.texture];return __drawCalls.some(a=>JSON.stringify(a.slice(0,4))===JSON.stringify([t.sx,t.sy,t.w,t.h]))};
 window.__authority=()=>JSON.stringify(worldPreview.liveWorld);
 const tag=document.createElement('div');tag.textContent='OFFLINE / SYNTHETIC · 原18像素 · 无实服';const box=document.getElementById('world').getBoundingClientRect();tag.style=`position:absolute;top:${box.top+scrollY+45}px;left:${box.left+scrollX+12}px;z-index:9999;background:#8b1616;color:white;padding:8px`;document.body.append(tag);
}'''
def verify(page,out,r):
 s=next(x['state']for x in json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))['steps']if x['step']=='fresh_entry')
 r.update(synthetic_caster_and_receipts=True,original_assets=True,limits=['No real pet18 cast or random result, no new save claim.','Original pixels and normal Chrome lifecycle only; audio bytes/timing separately unit checked, Windows same-tick playback pending.'])
 def check(js,label):
  assert page.evaluate(js),label
  r['checks'].append(label)
 def cast(code=1):
  page.evaluate('__visualReset()')
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  page.locator('#pet-positive-select').click();page.locator('#pet-positive-confirm').click();page.evaluate('__terminal',code)
 page.evaluate(SETUP,s)
 page.evaluate("""async()=>{const s=__positiveState,w=s.world;for(const key of Object.keys(w.pets))if(key.startsWith('0:')&&key!=='0:0')delete w.pets[key];s.latest=s.latest.filter(m=>m.slot<2);const owner=s.latest.find(m=>m.slot===0),pet=s.latest.find(m=>m.slot===1);pet.cell=[owner.cell[0]+3,owner.cell[1]];pet.target=[...pet.cell];pet.position_valid=true;pet.position_requires_resync=false;await __seedPositive()}""")
 page.wait_for_function('gameplay.images["278"]?.complete && gameplay.images["278"].naturalWidth>0')
 page.evaluate(INSTRUMENT)
 check('PetPositivePresentation.validPack(PET_POSITIVE_ASSETS)&&gameplay.actorAssets["278"].source==="mh243"','normal page loads fixed original pack and current278 atlas')
 cast(0);check('petPositivePresentation.instances.length===0','failed result creates no success effect')
 cast(14);check('petPositivePresentation.instances.length===0','resisted result does not borrow unsupported308 or success effect')
 cast();check('petPositivePresentation.instances.length===1&&__poseTextureMatches()','normal confirmed three-proof event renders actual278 action3')
 page.evaluate('window.__beforeAuthority=__authority();__renderOrder=[];worldPreview.render()')
 check('__renderOrder.indexOf("effect")===__renderOrder.indexOf("owner")+1','ef190 draws immediately after owner in normal Y queue')
 check('petPositivePresentation.targetPose(__binding()).action===0&&!selfHealPresentation.pose()&&!selfEvasionPresentation.pose()','owner retains idle posture without borrowed caster pose')
 page.evaluate('worldPreview.advance(10);worldPreview.advance(15)');check('petPositivePresentation.instances[0].tick===1','split10+15ms advances exactly one actual simulation phase')
 page.evaluate('worldPreview.advance(475)');check('petPositivePresentation.instances[0].tick===20&&__poseTextureMatches()&&__beforeAuthority===__authority()','manual logical25ms phases advance original effect and caster, no authority mutation')
 page.locator('#world').screenshot(path=str(out/'pet18-500ms.png'))
 page.evaluate('worldPreview.advance(350)');check('petPositivePresentation.instances[0].tick===34&&petPositivePresentation.casterPose(__binding())===null','original17 caster steps end at850ms')
 page.evaluate('worldPreview.advance(600)');check('petPositivePresentation.instances[0].tick===58&&petPositivePresentation.instances[0].effects[0].step===0&&petPositivePresentation.instances[0].effects[0].completed','originalef190 terminal resets frame0 at1450ms')
 page.evaluate('__positiveEvent({type:"pet_positive_operation",operation:structuredClone(__visualOp)})');check('petPositivePresentation.instances.length===1&&petPositivePresentation.instances[0].tick===58','duplicate receipt never resets playback')
 page.evaluate('worldPreview.advance(25)');check('petPositivePresentation.instances.length===0&&__beforeAuthority===__authority()','next owner phase cleans presentation without creating or removing45')
 cast();page.evaluate('async()=>{__positiveState.pet_positive_operation=structuredClone(__visualOp);await __seedPositive();__positiveEvent({type:"pet_positive_operation",operation:structuredClone(__visualOp)})}')
 check('petPositivePresentation.instances.length===0','normal hydration consumes current receipt and repeated SSE cannot replay')
 cast();page.evaluate('worldPreview.setPaused(false)');page.wait_for_function('petPositivePresentation.instances[0]?.tick>=2');page.evaluate('worldPreview.setPaused(true)');check('petPositivePresentation.instances[0].tick>=2','normal RAF advances pet18 finite lifecycle')
 page.evaluate("window.dispatchEvent(new Event('pagehide'))");check('petPositivePresentation.instances.length===0&&petPositivePresentation.soundStates.size===0','pagehide releases effects and sound ownership')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1024-positive-visual-',(__file__,'tests/browser/test_pet_positive_offline.py',HISTORY),verify))
