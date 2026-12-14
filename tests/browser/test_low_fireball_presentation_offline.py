"""Normal page + original low fireball assets; synthetic skill results only."""
import argparse
import json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP,HISTORY
from experience_controls import front, close, SOURCE


def verify(page,out,r):
 r.update(synthetic_receipts=True,original_assets=True,limits=['No real low-level cast, MP consumption, damage, recovery or persistence proof.','Only419 idle action4; no original Windows phase or audible playback claim.'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 page.evaluate(SETUP,state)
 page.evaluate('''()=>{
  window.__sounds=[];window.__draws=[];window.__hitDraws=[];
  const draw=liveAvatar.draw;
  liveAvatar.draw=function(ctx,actor,camera,action,pose){
   if(action===3&&pose)window.__ownerCast={type:this.current.character_type,...pose};
   return draw.apply(this,arguments);
  };
  const p=lowFireballPresentation;p.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};
  const caster=p.drawCasterAfterBody.bind(p),target=p.drawTargetAfterBody.bind(p);
  p.drawCasterAfterBody=(...a)=>{__draws.push('caster-effect');return caster(...a)};
  p.drawTargetAfterBody=(...a)=>{__draws.push('target-effect');return target(...a)};
  const sprite=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,actor,status,key,kind,pose)=>{
   if(pose?.action!==4)return sprite(resource,actor,status,key,kind,pose);
   const pack=gameplay.actorAssets[String(resource)],f=pack.textures[pack.clips['4:'+pose.direction].steps[pose.step].texture],draw=gameplay.ctx.drawImage;
   let actual=false;gameplay.ctx.drawImage=function(...args){if(args[0]===gameplay.images[String(resource)]&&args[1]===f.sx&&args[2]===f.sy&&args[3]===f.w&&args[4]===f.h)actual=true;return draw.apply(this,args)};
   try{const result=sprite(resource,actor,status,key,kind,pose);__hitDraws.push({resource,pose:{...pose},actual,result});return result}finally{gameplay.ctx.drawImage=draw}
  };
  const body=gameplay.drawEntity.bind(gameplay);gameplay.drawEntity=(e,pose)=>{__draws.push('body:'+e.key);return body(e,pose)};
 }''')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 front(page,'system-panel')
 page.locator('#sound-enabled').check()
 close(page,'system-panel')
 for level,cost,cooldown in ((1,15,5500),(2,25,5000),(3,35,4500),(4,50,4000)):
  page.evaluate('''async p=>{
   const s=__fireState,w=s.world;s.epoch++;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
   const type=[0,1,3,2][p.level-1];
   window.__ownerCast=null;
   if(type){
    Object.assign(w.player,{type,color:[8569,10719,5624,605][type]});
    w.inventory.equipment={};
   }
   s.fireball_capability={skill:8,level:p.level,target:'monster',mp_cost:p.cost,max_distance:8,cooldown_ms:p.cooldown};
   const row=w.skills.find(x=>x.skill===8);if(row)row.level=p.level;else w.skills.push({skill:8,level:p.level,allocated_sp:0});
   w.skill_operation=null;w.player.stats[11]=130;
   const c=s.latest.find(u=>u.slot===0).cell;w.entities['4:23']={...w.entities['4:23'],resource:419,cell:[c[0]+6,c[1]],hp:10000,max_hp:10000,status:0};
   window.__level=p;window.__soundStart=__sounds.length;window.__hitStart=__hitDraws.length;await __seedFire();
   __receipt=(status='pending')=>{const b=__calls.at(-1).body;return {kind:'fireball',epoch:b.epoch,request_id:b.request_id,skill:8,level:p.level,target:structuredClone(b.target),expected:{mp:130,cost:p.cost},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:false,started_ms:123,...(status==='confirmed'?{raw_result:1,damage:123}:{})}};
  }''',dict(level=level,cost=cost,cooldown=cooldown))
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  count=page.evaluate('__calls.length')
  page.locator('#fireball-select').click();page.locator('#fireball-confirm').click()
  page.evaluate('''()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:130-__level.cost});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed})}''')
  check(f'__calls.length==={count+1} && fireballUI.operation.status==="confirmed" && !!lowFireballPresentation.pack && !!lowFireballPresentation.current && !fireballPresentation.current',f'level{level} normal receipt selects low family and preserves high5')
  page.locator('#skills-toggle').click()
  check('__sounds.length===__soundStart+1 && __sounds.at(-1).url.endsWith(__level.level<=2?"0085.wav":"0086.wav")',f'level{level} starts only first slot sound')
  page.wait_for_timeout(90)
  check('__ownerCast?.type===[0,1,3,2][__level.level-1] && __ownerCast.step===0 && __ownerCast.direction===3',
        f'level{level} paused owner draws the verified template and faces the monster')
  check('__sounds.length===__soundStart+1',f'level{level} paused render never creates successor')
  if level<=2:page.locator('#world').screenshot(path=str(out/f'level{level}-charge.png'))
  page.evaluate('worldPreview.setPaused(false)')
  page.wait_for_function('__sounds.slice(__soundStart).some(a=>a.url.endsWith("0086.wav"))')
  page.evaluate('worldPreview.setPaused(true)')
  page.locator('#world').screenshot(path=str(out/f'level{level}-flight.png'))
  check('__hitDraws.length===__hitStart',f'level{level} flight cannot start target hit action')
  page.evaluate('worldPreview.setPaused(false)')
  page.wait_for_function('__sounds.slice(__soundStart).some(a=>a.url.endsWith("0087.wav"))')
  page.evaluate('worldPreview.setPaused(true)')
  check('__sounds.slice(__soundStart).map(a=>a.url.split("/").at(-1)).join(",")===(__level.level<=2?"0085.wav,0086.wav,0087.wav":"0086.wav,0087.wav")',f'level{level} original trigger chain and one sound per created slot')
  page.locator('#world').screenshot(path=str(out/f'level{level}-impact.png'))
  check('__hitDraws.length>__hitStart && __hitDraws.slice(__hitStart).every(d=>d.actual&&d.result&&d.resource===419&&d.pose.action===4&&d.pose.step<12)',f'level{level} normal sprite draws verified original419 action4 atlas')
  check('__draws.lastIndexOf("body:4:23")<__draws.lastIndexOf("target-effect")',f'level{level} attached effect draws after target body')
  page.evaluate('''async()=>{__fireEvent({type:'skill_operation',operation:__confirmed});__calls.at(-1).resolve(__receipt());await Promise.resolve();await Promise.resolve()}''')
  check(f'__calls.length==={count+1} && worldPreview.liveWorld.entities["4:23"].hp===10000 && worldPreview.liveWorld.player.stats[11]===130-__level.cost',f'level{level} visuals and duplicate result cannot synthesize damage or debit')
  page.evaluate('worldPreview.setPaused(false)');page.wait_for_function('lowFireballPresentation.current===null');page.evaluate('worldPreview.setPaused(true)')
  before=page.evaluate('__sounds.length')
  page.evaluate('''async()=>{__fireState.world.skill_operation=__confirmed;await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}''')
  check(f'!lowFireballPresentation.current && __sounds.length==={before}',f'level{level} snapshot history does not replay')
 page.evaluate("window.dispatchEvent(new Event('pagehide'))")
 check('lowFireballPresentation.context===null && __sounds.every(a=>a.stopped)','pagehide releases all low-family audio and effect context')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t769-low-fireball-browser-',(__file__,SOURCE,HISTORY,'tests/browser/test_fireball_offline.py','docs/evidence/t766-fireball-level-source.json'),verify))
