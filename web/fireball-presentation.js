/* Fixed fireball 8/lv5 presentation. T735/T738 RGB565 source contract only.
 * No gameplay mutation, request, independently flying projectile, or synthetic art.
 */
(function(root){
'use strict';
const PROFILE='fireball8-ef021-ef020-rgb565-v1',MAX_REQUESTS=256;
const WAV_SHA='930f155b6ef021cc50425eabfebc42478397c0c68c3716c63246b17b4b976a93';
const SPECS=[
 {resource:'ef021',script:'spl174',pass:1,calls:1,steps:[0,0,1,1,2,2,3,3,4,4,5,5,5,6,6,6,7,7],
  frames:[[66,-300,80,111],[40,-266,111,137],[15,-279,168,207],[-9,-156,112,140],[-58,-169,176,197],[-68,-86,132,120],[-70,-81,138,122],[-21,-68,62,36]]},
 {resource:'ef020',script:'spl175',pass:4,calls:2,steps:[0,0,1,1,2,2,0,0,0,0,1,1,1,2,2,2],
  frames:[[-67,-38,144,80],[-71,-40,150,84],[-75,-42,156,88]]}
];
const uint=(value,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(value)&&value>=0&&value<=max;
const cell=value=>!!value&&uint(value.x,255)&&uint(value.y,255);
const sameArray=(a,b)=>Array.isArray(a)&&a.length===b.length&&a.every((v,i)=>v===b[i]);
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||
  !sameArray(pack.pixel_fields,['x','y','keep','rgb555'])||!Array.isArray(pack.effects)||pack.effects.length!==2)return false;
 const s=pack.sound;
 if(!s||s.id!==94||s.file!=='0094.wav'||s.sha256!==WAV_SHA||s.sample_rate!==22050||s.sample_frames!==40435||s.channels!==2||s.sample_width!==2||s.trigger!=='effect_creation')return false;
 return pack.effects.every((effect,i)=>{
  const spec=SPECS[i];
  if(!effect||effect.resource!==spec.resource||effect.script!==spec.script||effect.pass!==spec.pass||effect.attach!==2||effect.direction!==0||effect.action!==0||
   !sameArray(effect.offset,[0,0])||effect.ticks_per_step!==2||effect.timer_calls_per_tick!==spec.calls||effect.completion_step!==spec.steps.length-1||effect.completion_frame!==0||effect.cleanup_rule!=='target_completed_check'||
   !Array.isArray(effect.steps)||effect.steps.length!==spec.steps.length||!Array.isArray(effect.frames)||effect.frames.length!==spec.frames.length)return false;
  if(!effect.steps.every((step,j)=>{const flags=i===1&&j<8?0:32;return !!step&&step.frame===spec.steps[j]&&step.flags===flags&&step.visible===((flags&0xf0)>0x10)&&sameArray(step.events,[-1,-1,-1,-1,-1])}))return false;
  return effect.frames.every((frame,j)=>{
   if(!frame||!sameArray([frame.x,frame.y,frame.width,frame.height],spec.frames[j])||!Array.isArray(frame.pixels)||frame.pixels.length>frame.width*frame.height)return false;
   let previous=-1;
   return frame.pixels.every(pixel=>{
    if(!Array.isArray(pixel)||pixel.length!==4||!pixel.every(Number.isInteger))return false;
    const [x,y,keep,color]=pixel,position=y*frame.width+x;
    if(x<0||x>=frame.width||y<0||y>=frame.height||keep<0||keep>30||color<0||color>0x7fff||position<=previous)return false;
    previous=position;return true;
   });
  });
 });
}
function blend(source,keep,destination){
 const r=((source>>10)&31)+Math.floor(((destination>>11)&31)*keep/30);
 const g=((source>>5)&31)+Math.floor(((destination>>6)&31)*keep/30);
 const b=(source&31)+Math.floor((destination&31)*keep/30);
 // Native OR composition then word store; do not mask/saturate each channel.
 return ((((r<<5)|g)<<6)|b)&0xffff;
}
function drawFrame(ctx,frame,position,camera){
 if(!ctx||!ctx.canvas||!position||!camera||![position.x,position.y,camera.x,camera.y].every(Number.isFinite))return false;
 const x=Math.round(position.x-camera.x+frame.x),y=Math.round(position.y-camera.y+frame.y);
 const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+frame.width),bottom=Math.min(ctx.canvas.height,y+frame.height);
 if(right<=left||bottom<=top)return false;
 const region=ctx.getImageData(left,top,right-left,bottom-top),data=region.data;
 for(const [px,py,keep,color] of frame.pixels){
  const sx=x+px,sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
  const index=((sy-top)*region.width+sx-left)*4;
  const destination=((data[index]>>3)<<11)|((data[index+1]>>2)<<5)|(data[index+2]>>3);
  const result=blend(color,keep,destination),r=(result>>11)&31,g=(result>>5)&63,b=result&31;
  data[index]=(r<<3)|(r>>2);data[index+1]=(g<<2)|(g>>4);data[index+2]=(b<<3)|(b>>2);
 }
 ctx.putImageData(region,left,top);return true;
}
function identity(binding){
 return !!binding&&typeof binding.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(binding.key)&&Number(binding.key.slice(2))<=1023&&
  uint(binding.resource,65535)&&binding.resource>0&&uint(binding.entry_generation)&&binding.entry_generation>0&&
  !!binding.actor&&typeof binding.actor==='object';
}
function sameTarget(target,binding){
 return !!target&&identity(binding)&&target.actor===binding.actor&&['key','resource','entry_generation'].every(k=>target[k]===binding[k]);
}
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function direction(owner,target){return [[6,5,4],[7,0,3],[0,1,2]][Math.sign(target.y-owner.y)+1][Math.sign(target.x-owner.x)+1]}
class FireballPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='fireball/'}={}){
  this.pack=validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.current=null;
  this.sounds=new Set();this.soundStates=new Map();this.soundEnabled=false;this.volume=1;this.destroyed=false;
 }
 reset(context){
  this.current=null;this._stopSounds();
  this.context=!this.destroyed&&validContext(context)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation}:null;
  if(this.contextIdentity&&!sameContext(this.seenContext,this.contextIdentity)){this.seen.clear();this.seenContext={...this.contextIdentity}}
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)){this.reset(null);return false}
  return true;
 }
 observe(operation,context,binding){
  if(!this._live()||!this.pack||context!==this.context||!operation||operation.kind!=='fireball'||operation.skill!==8||operation.level!==5||
   operation.status!=='confirmed'||operation.prior_session||operation.epoch!==context.epoch||operation.mp_observed!==true||operation.success_observed!==true||
   operation.raw_result!==1||!uint(operation.damage,65535)||!identity(binding)||!operation.target||
   !['key','resource','entry_generation'].every(k=>operation.target[k]===binding[k])||!cell(binding.ownerCell)||!cell(binding.targetCell)||!uint(binding.targetDirection,7)||typeof binding.dead!=='boolean')return false;
  const id=operation.request_id;
  if(typeof id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(id)||this.seen.has(id)||this.seen.size>=MAX_REQUESTS)return false;
  const started=this.now();if(!Number.isFinite(started))return false;
  this._expirePendingSounds(started);this.seen.add(id);
  this.current={started,tick:0,poseCancelled:false,targetPoseCancelled:binding.dead,
   target:{key:binding.key,resource:binding.resource,entry_generation:binding.entry_generation,actor:binding.actor},
   casterDirection:direction(binding.ownerCell,binding.targetCell),targetDirection:binding.targetDirection,
   targetSteps:binding.resource===419&&binding.targetSteps===13?13:0,
   effects:this.pack.effects.map(pack=>({pack,step:0,completed:false,completedTick:null,removed:false})),lastTargetCheck:-1};
  this._playSound(this.current);return true;
 }
 _tick(){
  if(!this._live())return null;
  this._expirePendingSounds();
  const instance=this.current;if(!instance)return null;
  const time=this.now();if(Number.isFinite(time))instance.tick=Math.max(instance.tick,Math.floor(Math.max(0,time-instance.started)/25));
  for(const effect of instance.effects){
   if(effect.removed||effect.completed)continue;
   const step=Math.floor(instance.tick*effect.pack.timer_calls_per_tick/effect.pack.ticks_per_step);
   if(step>=effect.pack.completion_step){effect.step=0;effect.completed=true;effect.completedTick=instance.tick}
   else effect.step=step;
  }
  return instance.tick;
 }
 retainTarget(binding){
  if(!this._live())return false;
  if(this.current&&!sameTarget(this.current.target,binding))this.current=null;
  for(const [sound,state] of this.soundStates)if(!sameTarget(state.instance.target,binding))this._releaseSound(sound,true);
  if(this.current&&binding.dead===true)this.cancelTargetPose();
  return !!this.current;
 }
 targetCompletedCheck(binding){
  if(!this.retainTarget(binding))return;
  const tick=this._tick(),instance=this.current;
  if(tick===null||instance.lastTargetCheck===tick)return;
  instance.lastTargetCheck=tick;
  // Explicit webpage owner phase: completion survives the observing tick, then
  // the next actual target check removes it. Windows phase remains unmeasured.
  for(const effect of instance.effects)if(effect.completed&&tick>effect.completedTick)effect.removed=true;
  if(instance.effects.every(effect=>effect.removed))this.current=null;
 }
 casterPose(){
  const tick=this._tick(),instance=this.current;
  if(tick===null||tick>=30||instance.poseCancelled)return null;
  let elapsed=tick*25;
  for(let step=0;step<20;step++){const duration=step%2?25:50;if(elapsed<duration)return {action:3,direction:instance.casterDirection,step};elapsed-=duration}
  return null;
 }
 pose(){return this.casterPose()}
 targetPose(binding){
  const tick=this._tick(),instance=this.current;
  if(tick===null||!sameTarget(instance.target,binding))return null;
  if(binding.dead===true)this.cancelTargetPose();
  if(instance.targetPoseCancelled||Math.floor(tick/2)>=instance.targetSteps)return null;
  return {action:2,direction:instance.targetDirection,step:Math.floor(tick/2)};
 }
 cancelPose(){if(this.current)this.current.poseCancelled=true}
 cancelTargetPose(){if(this.current)this.current.targetPoseCancelled=true}
 draw(pass,ctx,binding,camera){
  const tick=this._tick(),instance=this.current;
  if(tick===null||!sameTarget(instance.target,binding))return false;
  const effect=instance.effects.find(effect=>effect.pack.pass===pass);
  if(!effect||effect.removed)return false;
  const step=effect.pack.steps[effect.step];
  if((step.flags&0xf0)<=0x10)return false;
  return drawFrame(ctx,effect.pack.frames[step.frame],binding.actor.pos,camera);
 }
 setSoundEnabled(enabled){this.soundEnabled=enabled===true;if(!this.soundEnabled)this._stopSounds()}
 setVolume(volume){
  if(typeof volume!=='number'||!Number.isFinite(volume))return false;
  this.volume=Math.max(0,Math.min(1,volume));for(const sound of this.sounds){try{sound.volume=this.volume}catch(_){}}
  return true;
 }
 _releaseSound(sound,stop){
  this.sounds.delete(sound);this.soundStates.delete(sound);
  try{sound.onended=null;sound.onerror=null;sound.onplaying=null}catch(_){}
  if(stop){try{sound.pause()}catch(_){}try{sound.currentTime=0}catch(_){}}
 }
 _stopSounds(){for(const sound of [...this.sounds])this._releaseSound(sound,true)}
 _soundExpired(state,time){
  // Browser late-onset guard, independent of unmeasured native cleanup phase.
  // At primary effect completion (850ms), a not-yet-playing sound is discarded.
  return this.destroyed||state.context!==this.context||!sameContext(state.identity,this.context)||
   state.instance.tick>=34||(Number.isFinite(time)&&time-state.instance.started>=850);
 }
 _expirePendingSounds(time=this.now()){
  for(const [sound,state] of this.soundStates)if(!state.playing&&this._soundExpired(state,time))this._releaseSound(sound,true);
 }
 _markPlaying(sound,state){
  if(this.soundStates.get(sound)!==state){if(!this.sounds.has(sound))this._releaseSound(sound,true);return}
  if(state.playing)return;
  if(this._soundExpired(state,this.now())){this._releaseSound(sound,true);return}
  state.playing=true;
 }
 _playSound(instance){
  if(!this.soundEnabled)return;
  let sound;
  try{
   sound=this.audioFactory(this.baseUrl+this.pack.sound.file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.sounds.add(sound);this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();
   if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
root.FireballPresentation=FireballPresentation;
if(typeof module==='object'&&module.exports)module.exports=FireballPresentation;
})(typeof window==='object'?window:globalThis);
