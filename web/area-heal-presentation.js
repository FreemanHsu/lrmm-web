/* Fixed area-heal 12/lv1–2 confirmed own rows only. No gameplay mutation or requests.
 * Synthetic lifecycle tests are separate from original asset verification. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const PROFILE='area-heal12-ef120-ef130-ef412-rgb565-v1',MAX_REQUESTS=256;
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/spl220.sct":"31149fe27c386a9cf45b1a340e0dc0cbdc76485d0ee4552174f12cd8a2d3cc53","data/script/spl221.sct":"5eb59ec5dc416e04980068c0715f2a3965e64336457af42b9895516eac2ba849","data/script/spl222.sct":"1e52d9a409b3823019e189ed01daff9acfb551dd188f922add070540e4182643","data/effect/0095.wav":"bfda132b4936c6ff754f2eb055ea39f82cc09c12bb7c50bb7c5eabc6713d69c8","data/sprite/ef120.an":"45c85fef967b2a10407293a901b74d48f2ba297aa63dc335fc27fe05c1f9fadc","data/sprite/ef120.ina":"25d1863c7393646160310f6a9d46d13e870a3b091c188ae9f10ae38ad70782e2","data/sprite/ef130.an":"654f18f01f61d95ead541e98b6c62d194871b88aff1417286c3a0b12ffff8f18","data/sprite/ef130.ina":"7700b4b58510f51ab519fddec35a4bbde5291b3e2e07f54cd9931c6cbbf5d23e","data/sprite/ef412.an":"b7083a467b1cac9d6c189bf048c93505f1d74efb4f39efe42fcd1a17df73a015","data/sprite/ef412.ina":"1c8f8be578932758fa9c1c9f5516acaa8c62c89082da505e5d61fa9da10b4090"};
const SOUNDS=[{"id":95,"file":"0095.wav","sha256":"bfda132b4936c6ff754f2eb055ea39f82cc09c12bb7c50bb7c5eabc6713d69c8","sample_frames":49376}];
const SPECS=[{"resource":"ef120","script":"spl220","slot":0,"trigger":1,"action":0,"calls":1,"sound":95,"steps":[0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13,14,14],"frames":[[-26,-136,52,59],[-26,-136,52,59],[-28,-137,56,60],[-31,-139,62,64],[-34,-142,68,69],[-37,-145,74,75],[-40,-148,80,80],[-30,-138,60,62],[-33,-141,66,67],[-36,-144,72,73],[-39,-148,78,80],[-42,-151,84,86],[-45,-154,90,92],[-48,-157,96,97],[-50,-159,100,102]],"pass":1},{"resource":"ef130","script":"spl221","slot":0,"trigger":1,"action":0,"calls":1,"sound":95,"steps":[0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13,14,14,15,15,16,16,17,17,18,18],"frames":[[-33,-156,66,75],[-34,-157,68,76],[-36,-160,72,79],[-38,-163,76,82],[-41,-166,82,86],[-44,-169,88,90],[-46,-171,92,93],[-47,-173,94,97],[-48,-174,96,98],[-46,-171,92,94],[-51,-174,100,99],[-55,-176,106,102],[-55,-177,107,105],[-52,-178,104,106],[-49,-174,98,99],[-52,-177,104,105],[-54,-180,108,110],[-56,-181,112,112],[-56,-182,112,114]],"pass":1},{"resource":"ef412","script":"spl222","slot":0,"trigger":1,"action":0,"calls":2,"sound":0,"steps":[0,0,0,0,0,0,1,1,1,1,1,2,2,2,2,2,3,3,3,3,3,4,4,4,4,4,5,5,5,5,5],"frames":[[-228,-143,457,341],[-229,-147,459,340],[-232,-158,465,340],[-236,-172,473,341],[-239,-183,480,349],[-241,-188,483,359]],"pass":4}];
const uint=(value,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(value)&&value>=0&&value<=max;
const cell=value=>!!value&&uint(value.x,255)&&uint(value.y,255);
const sameArray=(a,b)=>Array.isArray(a)&&a.length===b.length&&a.every((v,i)=>v===b[i]);
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||
  !sameArray(pack.pixel_fields,['x','y','keep','rgb555'])||!Array.isArray(pack.effects)||pack.effects.length!==3)return false;
 if(!pack.source_sha256||!Object.keys(SOURCE_PINS).every(k=>pack.source_sha256[k]===SOURCE_PINS[k]))return false;
 if(!Array.isArray(pack.sounds)||pack.sounds.length!==1||!pack.sounds.every((s,i)=>{
  const spec=SOUNDS[i];return s&&Object.keys(spec).every(k=>s[k]===spec[k])&&s.sample_rate===22050&&s.channels===2&&s.sample_width===2&&s.trigger==='effect_creation';
 }))return false;
 return pack.effects.every((effect,i)=>{
  const spec=SPECS[i];
  if(!effect||effect.resource!==spec.resource||effect.script!==spec.script||effect.pass!==spec.pass||effect.attach!==2||effect.direction!==0||effect.action!==spec.action||effect.slot!==spec.slot||effect.trigger!==spec.trigger||effect.active!==1||effect.creation_sound!==spec.sound||effect.successor_trigger!==null||
   !sameArray(effect.offset,[0,0])||effect.ticks_per_step!==2||effect.timer_calls_per_tick!==spec.calls||effect.completion_step!==spec.steps.length-1||effect.completion_frame!==0||effect.cleanup_rule!=='target_completed_check'||
   !Array.isArray(effect.steps)||effect.steps.length!==spec.steps.length||!Array.isArray(effect.frames)||effect.frames.length!==spec.frames.length)return false;
  if(!effect.steps.every((step,j)=>{const flags=32;return !!step&&step.frame===spec.steps[j]&&step.flags===flags&&step.visible===((flags&0xf0)>0x10)&&sameArray(step.events,[-1,-1,-1,-1,-1])}))return false;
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
const object=value=>!!value&&typeof value==='object'&&!Array.isArray(value);
const exact=(value,keys)=>object(value)&&Object.keys(value).length===keys.length&&keys.every(k=>Object.hasOwn(value,k));
function ownIdentity(target){
 return object(target)&&uint(target.kind,3)&&uint(target.id,1023)&&uint(target.generation)&&uint(target.resource,65535)&&
  (target.kind===3?target.generation===0&&target.resource===0:target.generation>0&&target.resource>0);
}
const targetIdentity=target=>exact(target,['kind','id','generation','resource'])&&ownIdentity(target);
const identity=binding=>ownIdentity(binding)&&object(binding.actor);
const key=target=>target.kind+':'+target.id;
const sameIdentity=(a,b)=>!!a&&!!b&&['kind','id','generation','resource'].every(k=>a[k]===b[k]);
const sameTarget=(a,b)=>identity(b)&&sameIdentity(a,b)&&a.actor===b.actor;
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function direction(owner,target){return [[6,5,4],[7,0,3],[0,1,2]][Math.sign(target.y-owner.y)+1][Math.sign(target.x-owner.x)+1]}
function validRows(rows,owner){
 return Array.isArray(rows)&&rows.length<=65535&&rows.every(row=>exact(row,['kind','id','raw_result','value','target','hp_observed'])&&
  uint(row.kind,4)&&uint(row.id,8191)&&[1,14].includes(row.raw_result)&&uint(row.value,65535)&&
  (row.target===null?row.hp_observed===null:row.id===owner&&targetIdentity(row.target)&&
   row.target.kind===row.kind&&row.target.id===row.id&&typeof row.hp_observed==='boolean'))&&
  new Set(rows.map(key)).size===rows.length;
}
// Duplicate bindings are ambiguous, even if their actor references coincide.
function bindingMap(bindings){
 const map=new Map();
 if(Array.isArray(bindings))for(const binding of bindings){
  if(!identity(binding))continue;
  if(map.has(key(binding)))map.set(key(binding),null);else map.set(key(binding),binding);
 }
 return map;
}
class AreaHealPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='area-heal/'}={}){
  this.pack=validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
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
  if(!this._live()||!this.pack||context!==this.context||!operation||operation.kind!=='area_heal'||operation.skill!==12||![1,2].includes(operation.level)||
   operation.status!=='confirmed'||operation.prior_session||operation.epoch!==context.epoch||operation.mp_observed!==true||operation.area_observed!==true||
   operation.raw_result!==1||operation.snapshot===true||['http','snapshot','history'].includes(operation.source)||!targetIdentity(operation.target)||
   !validRows(operation.results,operation.target.id)||!Array.isArray(bindings))return false;
  const id=operation.request_id;
  if(typeof id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(id)||this.seen.has(id)||this.seen.size>=MAX_REQUESTS)return false;
  const started=this.now();if(!Number.isFinite(started))return false;
  this._expirePendingSounds(started);this.seen.add(id);
  const current=bindingMap(bindings);let created=false;
  // Freeze every supported row before creating effects; retain server row order.
  for(const row of operation.results){
   const binding=row.target&&current.get(key(row.target));
   if(row.raw_result!==1||row.hp_observed!==true||!row.target||!identity(binding)||!sameIdentity(row.target,binding)||
    !cell(binding.ownerCell)||!cell(binding.targetCell)||!uint(binding.targetDirection,7)||typeof binding.dead!=='boolean')continue;
   const instance={requestId:id,started,tick:0,target:{kind:binding.kind,id:binding.id,generation:binding.generation,resource:binding.resource,actor:binding.actor},
    effects:[],lastTargetCheck:-1};
   this.instances.push(instance);this._createEffect(instance,operation.level-1);
   if(sameIdentity(operation.target,binding))this._createEffect(instance,2);
   // Freeze the caster type independently of the last successful row.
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
  const current=bindingMap(bindings),retained=target=>sameTarget(target,current.get(key(target)));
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
   // Completion exposes frame zero until the following target cleanup tick.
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
    if((step.flags&0xf0)>0x10)drawn=drawFrame(ctx,effect.pack.frames[step.frame],binding.actor.pos,camera)||drawn;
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
 _createEffect(instance,index){
  const effect={pack:this.pack.effects[index],createdTick:instance.tick,step:0,completed:false,completedTick:null,removed:false};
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
root.AreaHealPresentation=AreaHealPresentation;
if(typeof module==='object'&&module.exports)module.exports=AreaHealPresentation;
})(typeof window==='object'?window:globalThis);
