/* Fixed area-stun 11/lv1 successful and resisted rows. No gameplay mutation or requests.
 * Synthetic lifecycle tests are separate from original asset verification. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const PROFILE='area-stun11lv1-ef150-ef161-ef411-rgb565-v1',MAX_REQUESTS=256;
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/spl210.sct":"de90f04b262f56d183a4d5418f02df40ad8d5d630b72334d8ac5b78d7e26ba5b","data/script/spl211.sct":"24b5facd30aff6b0daeb4dc4a4a23c5a743dd1595b7d139eed408f87391fc90d","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/sprite/ef150.ina":"772d033678e1b7995668372d50dc1d2e4b1d011e71bc388c520787ead3e18ce4","data/sprite/ef150.an":"9cf3dbb6f0cb3fccbaf8a25c0196a7641081a269b53033e06fc9fb60eebe04c1","data/sprite/ef161.ina":"7ed4b53b8e227b2e9b1e7858bce8714e032910643c95927c43a542d584e3aafa","data/sprite/ef161.an":"01fc6002b7600c012d73862dc6d149122962d6214a89862e2975efcbb6b57904","data/sprite/ef411.ina":"c3182663ef48009fea4432b67b6e6d7342fd2de96604dc38a8bc58e97c45607b","data/sprite/ef411.an":"b7dd4fd2077c485b98dff5163e564b6b0d605c38a374a50e2d0c6273d80ef810","data/effect/0092.wav":"1e708742211768dc9b736a8c2df5d33554655443cb529187fca6879436dc813c","data/effect/0093.wav":"c765c3a0166316afbd7fc0e725c257306462dd6688ed489251ead64b79fa77bd"};
const SOUNDS=[{"id":92,"file":"0092.wav","sha256":"1e708742211768dc9b736a8c2df5d33554655443cb529187fca6879436dc813c","sample_frames":15126},{"id":93,"file":"0093.wav","sha256":"c765c3a0166316afbd7fc0e725c257306462dd6688ed489251ead64b79fa77bd","sample_frames":19784}];
const SPECS=[{"resource":"ef150","script":"spl210","slot":0,"trigger":1,"action":0,"calls":1,"sound":92,"steps":[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17],"frames":[[-46,-211,92,87],[-47,-171,93,87],[-46,-133,92,88],[-46,-97,92,88],[-69,-66,139,110],[-82,-71,172,123],[-109,-83,219,110],[-50,-70,92,95],[-46,-61,92,87],[-50,-58,100,86],[-48,-63,95,90],[-44,-66,88,91],[-46,-65,91,91],[-46,-63,91,89],[-46,-63,91,89],[-46,-63,91,89],[-45,-62,90,87],[-44,-61,88,86]],"pass":1},{"resource":"ef161","script":"spl210","slot":1,"trigger":2,"action":1,"calls":1,"sound":93,"steps":[0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,0,0],"frames":[[-34,-133,68,39],[-33,-133,66,39],[-31,-133,63,39],[-31,-134,61,41],[-31,-135,61,43],[-31,-135,61,43],[-31,-135,61,44],[-31,-135,61,43],[-31,-134,61,41],[-32,-133,63,39],[-34,-133,67,39]],"pass":1},{"resource":"ef411","script":"spl211","slot":0,"trigger":1,"action":0,"calls":2,"sound":0,"steps":[0,0,0,1,1,1,2,2,2,3,3,3,3,3,3,4,4,4,4,4,4,5,5,5,5,5,5,6,6,6,6,6,6,7,7,7,7,7,7,7,7],"frames":[[-65,-87,127,108],[-87,-99,182,149],[-176,-152,345,270],[-218,-178,460,325],[-315,-207,575,415],[-361,-238,711,517],[-315,-207,575,415],[-361,-238,711,517]],"pass":4}];
const uint=(value,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(value)&&value>=0&&value<=max;
const cell=value=>!!value&&uint(value.x,255)&&uint(value.y,255);
const sameArray=(a,b)=>Array.isArray(a)&&a.length===b.length&&a.every((v,i)=>v===b[i]);
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||
  !sameArray(pack.pixel_fields,['x','y','keep','rgb555'])||!Array.isArray(pack.effects)||pack.effects.length!==3)return false;
 if(!pack.source_sha256||!Object.keys(SOURCE_PINS).every(k=>pack.source_sha256[k]===SOURCE_PINS[k]))return false;
 if(!Array.isArray(pack.sounds)||pack.sounds.length!==2||!pack.sounds.every((s,i)=>{
  const spec=SOUNDS[i];return s&&Object.keys(spec).every(k=>s[k]===spec[k])&&s.sample_rate===22050&&s.channels===2&&s.sample_width===2&&s.trigger==='effect_creation';
 }))return false;
 return pack.effects.every((effect,i)=>{
  const spec=SPECS[i];
  if(!effect||effect.resource!==spec.resource||effect.script!==spec.script||effect.pass!==spec.pass||effect.attach!==2||effect.direction!==0||effect.action!==spec.action||effect.slot!==spec.slot||effect.trigger!==spec.trigger||effect.active!==1||effect.creation_sound!==spec.sound||effect.successor_trigger!==(i===0?2:null)||
   !sameArray(effect.offset,[0,0])||effect.ticks_per_step!==2||effect.timer_calls_per_tick!==spec.calls||effect.completion_step!==spec.steps.length-1||effect.completion_frame!==0||effect.cleanup_rule!=='target_completed_check'||
   !Array.isArray(effect.steps)||effect.steps.length!==spec.steps.length||!Array.isArray(effect.frames)||effect.frames.length!==spec.frames.length)return false;
  if(!effect.steps.every((step,j)=>{const flags=i===1&&j<11?0:32;return !!step&&step.frame===spec.steps[j]&&step.flags===flags&&step.visible===((flags&0xf0)>0x10)&&sameArray(step.events,[-1,-1,-1,-1,-1])}))return false;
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
function targetIdentity(target,maxId=8191){
 return !!target&&typeof target.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(target.key)&&Number(target.key.slice(2))<=maxId&&
  uint(target.resource,65535)&&target.resource>0&&uint(target.entry_generation)&&target.entry_generation>0;
}
function identity(binding){return targetIdentity(binding)&&!!binding.actor&&typeof binding.actor==='object'}
const sameIdentity=(a,b)=>!!a&&!!b&&['key','resource','entry_generation'].every(k=>a[k]===b[k]);
const sameTarget=(a,b)=>identity(b)&&sameIdentity(a,b)&&a.actor===b.actor;
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function direction(owner,target){return [[6,5,4],[7,0,3],[0,1,2]][Math.sign(target.y-owner.y)+1][Math.sign(target.x-owner.x)+1]}
function validRows(rows){
 return Array.isArray(rows)&&rows.length<=65535&&rows.every(row=>row&&uint(row.kind,4)&&uint(row.id,8191)&&[1,14].includes(row.raw_result)&&
  (row.target===null||row.kind===4&&targetIdentity(row.target)&&row.target.key==='4:'+row.id))&&
  new Set(rows.map(row=>row.kind+':'+row.id)).size===rows.length;
}
// Duplicate bindings are ambiguous, even if their actor references coincide.
function bindingMap(bindings){
 const map=new Map();
 if(Array.isArray(bindings))for(const binding of bindings){
  if(!identity(binding))continue;
  if(map.has(binding.key))map.set(binding.key,null);else map.set(binding.key,binding);
 }
 return map;
}
class AreaStunPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='area-stun/',petArt=root.petTargetPresentation}={}){
  this.pack=validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.resist=petArt?.resistanceLayer?.()||null;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.instances=[];this.caster=null;
  this.sounds=new Set();this.soundStates=new Map();this.soundEnabled=false;this.volume=1;this.destroyed=false;
 }
 reset(context){
  this.instances=[];this.caster=null;this._stopSounds();
  this.context=!this.destroyed&&validContext(context)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation}:null;
  if(this.contextIdentity&&!sameContext(this.seenContext,this.contextIdentity)){this.seen.clear();this.seenContext={...this.contextIdentity}}
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)){this.reset(null);return false}
  return true;
 }
 observe(operation,context,bindings){
  if(!this._live()||!this.pack||context!==this.context||!operation||operation.kind!=='area_stun'||operation.skill!==11||operation.level!==1||
   operation.status!=='confirmed'||operation.prior_session||operation.epoch!==context.epoch||operation.mp_observed!==true||operation.area_observed!==true||
   operation.raw_result!==1||operation.snapshot===true||['http','snapshot','history'].includes(operation.source)||!targetIdentity(operation.target,1023)||
   !validRows(operation.results)||!Array.isArray(bindings))return false;
  const id=operation.request_id;
  if(typeof id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(id)||this.seen.has(id)||this.seen.size>=MAX_REQUESTS)return false;
  const started=this.now();if(!Number.isFinite(started))return false;
  this._expirePendingSounds(started);this.seen.add(id);
  const current=bindingMap(bindings);let created=false;
  // Freeze every supported row before creating effects; retain server row order.
  for(const row of operation.results){
   const binding=current.get(row.target?.key);
   const resisted=row.raw_result===14;
   if((resisted&&!this.resist)||!row.target||!identity(binding)||!sameIdentity(row.target,binding)||
    !cell(binding.ownerCell)||!cell(binding.targetCell)||!uint(binding.targetDirection,7)||typeof binding.dead!=='boolean')continue;
   const instance={requestId:id,started,tick:0,target:{key:binding.key,resource:binding.resource,entry_generation:binding.entry_generation,actor:binding.actor},
    effects:[],successorCreated:false,lastTargetCheck:-1};
   // spl212 shares slot zero with spl210, but never starts the second slot.
   const first=this.pack.effects[0];
   this.instances.push(instance);
   this._createEffect(instance,resisted?{...first,script:'spl212',successor_trigger:null}:first);
   if(sameIdentity(operation.target,binding))this._createEffect(instance,this.pack.effects[2]);
   if(resisted)this._createEffect(instance,this.resist);
   this.caster={started,tick:0,type:context.world.player?.type,direction:direction(binding.ownerCell,binding.targetCell),cancelled:false};created=true;
  }
  // Consumed empty/unbound receipts cannot replay later when an actor appears.
  return created;
 }
 _tick(){
  if(!this._live())return false;
  this._expirePendingSounds();const time=this.now();
  for(const instance of this.instances){
   if(Number.isFinite(time))instance.tick=Math.max(instance.tick,Math.floor(Math.max(0,time-instance.started)/25));
   for(const effect of instance.effects){
    if(effect.removed||effect.completed)continue;
    const step=Math.floor((instance.tick-effect.createdTick)*effect.pack.timer_calls_per_tick/effect.pack.ticks_per_step);
    if(step>=effect.pack.completion_step){effect.step=0;effect.completed=true;effect.completedTick=instance.tick}else effect.step=step;
   }
  }
  if(this.caster&&Number.isFinite(time))this.caster.tick=Math.max(this.caster.tick,Math.floor(Math.max(0,time-this.caster.started)/25));
  return true;
 }
 retainTargets(bindings){
  if(!this._live())return false;
  const current=bindingMap(bindings),retained=target=>sameTarget(target,current.get(target.key));
  this.instances=this.instances.filter(instance=>retained(instance.target));
  for(const [sound,state] of this.soundStates)if(!retained(state.instance.target))this._releaseSound(sound,true);
  if(!this.instances.length)this.caster=null;
  return this.instances.length>0;
 }
 targetCompletedCheck(bindings){
  if(!this.retainTargets(bindings)||!this._tick())return;
  for(const instance of this.instances){
   const tick=instance.tick;if(instance.lastTargetCheck===tick)continue;
   instance.lastTargetCheck=tick;
   // Only an actual owner update creates the successor. Do not backdate audio
   // or fabricate missed owner phases after a paused page resumes.
   const first=instance.effects[0];
   if(first.completed&&first.pack.successor_trigger===2&&!instance.successorCreated){
    instance.successorCreated=true;this._createEffect(instance,this.pack.effects[1]);
   }
   for(const effect of instance.effects)if(effect.completed&&tick>effect.completedTick)effect.removed=true;
  }
  this.instances=this.instances.filter(instance=>!instance.effects.every(effect=>effect.removed));
 }
 casterPose(type,atlas){
  if(!this._tick()||!this.caster||this.caster.cancelled)return null;
  const {direction,tick}=this.caster;
  const pose=Low?.helpers?.castPose;
  if(!pose)return null;
  if(!arguments.length)return pose(this.caster.type??0,direction,tick);
  return this.caster.type===type?pose(type,direction,tick,atlas):null;
 }
 pose(){return this.casterPose()}
 cancelPose(){if(this.caster)this.caster.cancelled=true}
 draw(pass,ctx,binding,camera){
  if(!this._tick()||![1,4].includes(pass))return false;
  let drawn=false;
  for(const instance of this.instances){
   if(!sameTarget(instance.target,binding))continue;
   for(const effect of instance.effects){
    if(effect.removed||effect.pack.pass!==pass)continue;
    const step=effect.pack.steps[effect.step];
    const paint=effect.pack===this.resist?this.resist.draw:drawFrame;
    if((step.flags&0xf0)>0x10)drawn=paint(ctx,effect.pack.frames[step.frame],binding.actor.pos,camera)||drawn;
   }
  }
  return drawn;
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
  const duration=state.effect.pack.completion_step*25*state.effect.pack.ticks_per_step/state.effect.pack.timer_calls_per_tick;
  return this.destroyed||state.context!==this.context||!sameContext(state.identity,this.context)||
   state.effect.completed||(Number.isFinite(time)&&time-state.started>=duration);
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
 _createEffect(instance,pack){
  const effect={pack,createdTick:instance.tick,step:0,completed:false,completedTick:null,removed:false};
  instance.effects.push(effect);this._playSound(instance,effect);
 }
 _playSound(instance,effect){
  if(!this.soundEnabled||effect.pack.creation_sound===0)return;
  let sound;
  try{
   const spec=this.pack.sounds.find(s=>s.id===effect.pack.creation_sound);
   sound=this.audioFactory(this.baseUrl+spec.file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,effect,started:this.now(),context:this.context,identity:{...this.contextIdentity},playing:false};
   this.sounds.add(sound);this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();
   if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
root.AreaStunPresentation=AreaStunPresentation;
if(typeof module==='object'&&module.exports)module.exports=AreaStunPresentation;
})(typeof window==='object'?window:globalThis);
