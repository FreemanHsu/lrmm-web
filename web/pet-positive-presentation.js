/* Fixed pet18/lv3 -> owner type0, caster itself or another pet of that owner.
 * Read-only presentation; no authority, requests, HP/MP or effect-state writes. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const {uint,sameArray,exactKeys,foot,direction,projected,drawFrame}=Low.helpers;
const MAX_REQUESTS=256;
const METADATA={"schema_version":1,"profile":"pet18lv3-278-owner-type0-ef190-v1","tick_ms":25,"evidence_sha256":"54fcf3034bb92acab987494462b4970a72a1b23a40d80bbd9a4f5ba91d81d28b","source_sha256":{"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/effect/0096.wav":"14a9338fde3a586fc30687ccbb6e6063ef1899c56d3d253139ee8475d5bdb10a","data/effect/0169.wav":"ef2f307a57e2c2646c8de1a4a4dfbb9e5ced4aa9b18c32016d04b38b88837940","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/monster.sct":"accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/spl042.sct":"c8e28125277ec5c8b5c7e90978080e35bb5ad9a9b355c05a814543abbf8a2347","data/sprite/ef190.an":"79be7da6be912cf505fe7ac829ba311d3d1ff644b1eb1c2303ff1534947ced01","data/sprite/ef190.ina":"5faff0c5ad5aa2e97c1b5750346fb1215388bcb22b29a244a7548451582975be","data/sprite/mh243.an":"4cb3be9bbeabb9596fa97631e248075f70286254b9bea87cbf5ba219405ba075","data/sprite/mh243.ina":"213a89cb848b60a812efbe0e3946d6dbab2a49715bf5cae0fdf995cec959d84f"},"skill":18,"level":3,"pet_level":35,"target":{"kind":3,"type":0,"posture_action":0,"preserve_direction":true},"effects":{"ef190":{"resource":"ef190","script":"spl042","format":"marked_rgb565","active":1,"trigger":1,"attach":2,"pass":1,"action":0,"direction":0,"offset":[0,0],"posture":1,"motion":0,"ticks_per_step":2,"completion_step":29,"creation_sound":96,"successor_trigger":null,"steps":[{"frame":0,"flags":32,"visible":true},{"frame":1,"flags":32,"visible":true},{"frame":2,"flags":32,"visible":true},{"frame":3,"flags":32,"visible":true},{"frame":4,"flags":32,"visible":true},{"frame":5,"flags":32,"visible":true},{"frame":6,"flags":32,"visible":true},{"frame":7,"flags":32,"visible":true},{"frame":8,"flags":32,"visible":true},{"frame":9,"flags":32,"visible":true},{"frame":10,"flags":32,"visible":true},{"frame":11,"flags":32,"visible":true},{"frame":12,"flags":32,"visible":true},{"frame":13,"flags":32,"visible":true},{"frame":14,"flags":32,"visible":true},{"frame":15,"flags":32,"visible":true},{"frame":16,"flags":32,"visible":true},{"frame":17,"flags":32,"visible":true},{"frame":18,"flags":32,"visible":true},{"frame":19,"flags":32,"visible":true},{"frame":20,"flags":32,"visible":true},{"frame":21,"flags":32,"visible":true},{"frame":22,"flags":32,"visible":true},{"frame":23,"flags":32,"visible":true},{"frame":24,"flags":32,"visible":true},{"frame":25,"flags":32,"visible":true},{"frame":26,"flags":32,"visible":true},{"frame":27,"flags":32,"visible":true},{"frame":28,"flags":32,"visible":true},{"frame":29,"flags":32,"visible":true}],"frames":[{"x":-45,"y":-43,"width":88,"height":65},{"x":-54,"y":-51,"width":106,"height":73},{"x":-61,"y":-52,"width":119,"height":74},{"x":-67,"y":-68,"width":128,"height":90},{"x":-71,"y":-84,"width":127,"height":106},{"x":-74,"y":-100,"width":143,"height":122},{"x":-75,"y":-115,"width":146,"height":137},{"x":-72,"y":-128,"width":143,"height":150},{"x":-69,"y":-140,"width":140,"height":162},{"x":-67,"y":-150,"width":132,"height":172},{"x":-67,"y":-158,"width":132,"height":179},{"x":-43,"y":-166,"width":89,"height":90},{"x":-45,"y":-172,"width":92,"height":93},{"x":-46,"y":-173,"width":94,"height":95},{"x":-47,"y":-174,"width":96,"height":96},{"x":-47,"y":-174,"width":97,"height":100},{"x":-50,"y":-170,"width":101,"height":95},{"x":-51,"y":-159,"width":103,"height":104},{"x":-51,"y":-144,"width":103,"height":103},{"x":-51,"y":-144,"width":103,"height":105},{"x":-51,"y":-151,"width":103,"height":112},{"x":-51,"y":-154,"width":103,"height":123},{"x":-51,"y":-154,"width":103,"height":127},{"x":-51,"y":-158,"width":103,"height":131},{"x":-51,"y":-160,"width":103,"height":129},{"x":-51,"y":-160,"width":103,"height":95},{"x":-50,"y":-143,"width":101,"height":118},{"x":-49,"y":-142,"width":99,"height":121},{"x":-47,"y":-140,"width":95,"height":119},{"x":-42,"y":-137,"width":85,"height":79}]}},"actors":{"278":{"resource":278,"sprite":"mh243","layer":0,"action":3,"ticks_per_step":2,"step_count":17,"sound_events":[{"id":169,"step":6}],"direction_frames":[[[18,false],[18,false],[18,false],[18,false],[19,false],[19,false],[19,false],[19,false],[20,false],[20,false],[20,false],[20,false],[20,false],[21,false],[21,false],[21,false],[21,false]],[[44,false],[44,false],[44,false],[44,false],[45,false],[45,false],[45,false],[45,false],[46,false],[46,false],[46,false],[46,false],[46,false],[47,false],[47,false],[47,false],[47,false]],[[70,false],[70,false],[70,false],[70,false],[71,false],[71,false],[71,false],[71,false],[72,false],[72,false],[72,false],[72,false],[72,false],[73,false],[73,false],[73,false],[73,false]],[[96,false],[96,false],[96,false],[96,false],[97,false],[97,false],[97,false],[97,false],[98,false],[98,false],[98,false],[98,false],[98,false],[99,false],[99,false],[99,false],[99,false]],[[122,false],[122,false],[122,false],[122,false],[123,false],[123,false],[123,false],[123,false],[124,false],[124,false],[124,false],[124,false],[124,false],[125,false],[125,false],[125,false],[125,false]],[[96,true],[96,true],[96,true],[96,true],[97,true],[97,true],[97,true],[97,true],[98,true],[98,true],[98,true],[98,true],[98,true],[99,true],[99,true],[99,true],[99,true]],[[70,true],[70,true],[70,true],[70,true],[71,true],[71,true],[71,true],[71,true],[72,true],[72,true],[72,true],[72,true],[72,true],[73,true],[73,true],[73,true],[73,true]],[[44,true],[44,true],[44,true],[44,true],[45,true],[45,true],[45,true],[45,true],[46,true],[46,true],[46,true],[46,true],[46,true],[47,true],[47,true],[47,true],[47,true]]]}},"sounds":{"169":{"id":169,"file":"0169.wav","sha256":"ef2f307a57e2c2646c8de1a4a4dfbb9e5ced4aa9b18c32016d04b38b88837940","sample_rate":22050,"channels":2,"sample_width":2,"sample_frames":9861},"96":{"id":96,"file":"0096.wav","sha256":"14a9338fde3a586fc30687ccbb6e6063ef1899c56d3d253139ee8475d5bdb10a","sample_rate":22050,"channels":2,"sample_width":2,"sample_frames":27917}}};
function sameData(value,spec){
 if(Array.isArray(spec))return Array.isArray(value)&&value.length===spec.length&&Array.from(value).every((v,i)=>sameData(v,spec[i]));
 if(spec&&typeof spec==='object')return exactKeys(value,Object.keys(spec))&&Object.keys(spec).every(k=>sameData(value[k],spec[k]));
 return value===spec;
}
function validPack(pack){
 if(!pack||!exactKeys(pack,Object.keys(METADATA)))return false;
 if(!Object.keys(METADATA).filter(k=>k!=='effects').every(k=>sameData(pack[k],METADATA[k]))||!exactKeys(pack.effects,['ef190']))return false;
 const e=pack.effects.ef190,spec=METADATA.effects.ef190;
 if(!exactKeys(e,Object.keys(spec))||!Object.keys(spec).filter(k=>k!=='frames').every(k=>sameData(e[k],spec[k]))||!Array.isArray(e.frames)||e.frames.length!==30)return false;
 return Array.from(e.frames).every((f,i)=>{
  if(!exactKeys(f,['x','y','width','height','pixels'])||!['x','y','width','height'].every(k=>f[k]===spec.frames[i][k])||!Array.isArray(f.pixels)||f.pixels.length>f.width*f.height)return false;
  let previous=-1;
  return Array.from(f.pixels).every(p=>{
   if(!Array.isArray(p)||p.length!==4||!Array.from(p).every(Number.isInteger))return false;
   const [x,y,keep,color]=p,index=y*f.width+x;
   if(!uint(x,f.width-1)||!uint(y,f.height-1)||!uint(keep,30)||!uint(color,0x7fff)||index<=previous)return false;
   previous=index;return true;
  });
 });
}
const validCaster=c=>exactKeys(c,['slot','generation','resource','level'])&&uint(c.slot,2)&&uint(c.generation)&&c.generation>0&&c.resource===278&&c.level===35;
const validTarget=t=>exactKeys(t,['kind','id','entry_generation','type'])&&t.kind===3&&uint(t.id,1023)&&uint(t.entry_generation)&&t.entry_generation>0&&t.type===0;
// For a pet, entry_generation identifies the owner and generation the pet.
const selfTarget=(t,c)=>exactKeys(t,['kind','id','entry_generation','generation'])&&
 t.kind===c.slot&&t.generation===c.generation&&uint(t.id,1023)&&uint(t.entry_generation)&&t.entry_generation>0;
const otherTarget=t=>exactKeys(t,['kind','id','entry_generation','generation','resource','level'])&&
 uint(t.kind,2)&&uint(t.id,1023)&&uint(t.entry_generation)&&t.entry_generation>0&&
 uint(t.generation)&&t.generation>0&&uint(t.resource,65535)&&t.resource>0&&uint(t.level,65535)&&t.level>0;
const sameCaster=(a,b)=>!!a&&!!b&&['slot','generation','resource','level'].every(k=>a[k]===b[k]);
const sameTarget=(a,b)=>!!a&&!!b&&['kind','id','entry_generation','type','generation','resource','level'].every(k=>a[k]===b[k]);
function identity(b){
 if(!b||!validCaster(b.caster)||!b.casterActor||!b.targetActor)return false;
 const same=b.casterActor===b.targetActor;
 return (validTarget(b.target)&&!same||!b.casterDead&&!b.targetDead&&
  (same?selfTarget(b.target,b.caster):otherTarget(b.target)&&b.target.kind!==b.caster.slot))&&
  foot(b.casterActor.pos)&&foot(b.targetActor.pos)&&uint(b.mapWidth,256)&&b.mapWidth>0&&uint(b.mapHeight,256)&&b.mapHeight>0&&uint(b.logicTick)&&
  uint(b.casterAction,5)&&uint(b.targetAction,5)&&typeof b.casterDead==='boolean'&&typeof b.targetDead==='boolean'&&uint(b.targetDirection,7);
}
const bindingKey=b=>b.caster.slot+'/'+b.target.id;
const sameActors=(a,b)=>identity(b)&&sameCaster(a.caster,b.caster)&&sameTarget(a.target,b.target)&&['casterActor','targetActor','mapWidth','mapHeight'].every(k=>a[k]===b[k]);
function bindingMap(bindings){
 const map=new Map();if(Array.isArray(bindings))for(const b of bindings){
  if(!b?.caster||!b.target)continue;const key=bindingKey(b);
  map.set(key,map.has(key)?null:identity(b)?b:null);
 }return map;
}
const validContext=(c,observer=false)=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation)&&uint(c.entry_generation)&&c.entry_generation>0&&uint(c.world.player?.entity_id,1023)&&(observer?uint(c.world.player.type,3):c.world.player.type===0);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation','entry_generation'].every(k=>a[k]===b[k]);
const timestamp=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=Number.MAX_SAFE_INTEGER;
const requestId=op=>typeof op?.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id);
function receipt(op,context){
 const self=op?.kind==='pet_positive_self';
 if(!op||!validCaster(op.caster))return false;
 if(self||op.kind==='pet_positive_other'){
  if(op.status!=='result_observed'||op.effect_observed!==false)return false;
  if(self?!selfTarget(op.target,op.caster):!otherTarget(op.target)||op.target.kind===op.caster.slot)return false;
 }else if(op.kind!=='pet_positive'||op.status!=='confirmed'||op.effect_observed!==true||
    !exactKeys(op.target,['kind','id','entry_generation'])||op.target.kind!==3)return false;
 return op.skill===18&&op.level===3&&op.epoch===context.epoch&&
  op.raw_result===1&&op.mp_observed===true&&op.result_observed===true&&
  !op.prior_session&&!op.snapshot&&!op.history&&!['http','hydrate','snapshot','history','prior_session'].includes(op.source)&&
  op.target.id===context.world.player.entity_id&&op.target.entry_generation===context.entry_generation&&
  exactKeys(op.expected,['mp','cost','effect'])&&uint(op.expected.mp,65535)&&op.expected.mp>=16&&op.expected.cost===16&&op.expected.effect===5&&
  timestamp(op.started_ms)&&timestamp(op.write_started_ms)&&op.write_started_ms>=op.started_ms&&timestamp(op.cooldown_until)&&op.cooldown_until===op.write_started_ms+5000&&requestId(op);
}
const spectatorMode=Symbol('spectator');
class PetPositivePresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='pet-positive/',soundEnabled=false,volume=1}={},mode){
  this.observer=mode===spectatorMode;
  this.pack=this.observer||validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.instances=[];this.soundStates=new Map();
  this.soundEnabled=soundEnabled===true;this.volume=1;this.setVolume(volume);this.destroyed=false;
  Object.defineProperty(this,'limitations',{value:Object.freeze(['windows_audio_and_same_tick_phase_unverified','request_limit_256_per_entry',...(!this.pack?['invalid_asset_pack']:[])]),enumerable:true});
 }
 reset(context,hydratedOperation){
  this.instances=[];this._stopSounds();this.context=!this.destroyed&&validContext(context,this.observer)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation,entry_generation:context.entry_generation,map:context.world.map,ownerId:context.world.player.entity_id,ownerType:context.world.player.type}:null;
  if(this.contextIdentity&&(!this.seenContext||this.seenContext.epoch!==this.contextIdentity.epoch||this.seenContext.entry_generation!==this.contextIdentity.entry_generation||this.seenContext.ownerId!==this.contextIdentity.ownerId)){
   this.seen.clear();this.seenContext={...this.contextIdentity};
  }
  // Snapshot receipts (including pending) never become new playback later.
  if(this.context&&requestId(hydratedOperation)&&this.seen.size<MAX_REQUESTS)this.seen.add(hydratedOperation.request_id);
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)||this.context.world.map!==this.contextIdentity.map||this.context.world.player?.entity_id!==this.contextIdentity.ownerId||this.context.world.player?.type!==this.contextIdentity.ownerType){this.reset(null);return false}return true;
 }
 observe(operation,context,binding){
  if(this.observer||!this._live()||!this.pack||context!==this.context||!receipt(operation,context))return false;
  const id=operation.request_id;
  if(this.seen.has(id)||this.seen.size>=MAX_REQUESTS)return false;
  // Consume missing/currently incompatible bindings too: never backfill visuals.
  this.seen.add(id);
  const target=operation.target.kind===3?{...operation.target,type:0}:operation.target;
  if(!identity(binding)||!sameCaster(operation.caster,binding.caster)||!sameTarget(target,binding.target))return false;
  return this._begin(id,binding);
 }
 // A public cast can start one silent visual. It cannot satisfy a local receipt.
 spectator(event,context,binding){
  if(this.observer||this.destroyed||!this.pack||!validContext(context,true)||!identity(binding)||
     binding.casterDead||binding.targetDead||event?.skill!==18||event.level!==3||event.raw_result!==1||
     event.epoch!==context.epoch||event.entry_generation!==context.entry_generation)return null;
  const {caster,target}=binding;
  if(target.id===context.world.player.entity_id||event.source_kind!==caster.slot||event.target_kind!==target.kind||
     event.source_id!==target.id||event.target_id!==target.id||
     event.source_entry_generation!==caster.generation||event.target_entry_generation!==(target.generation??target.entry_generation))return null;
  const visual=new PetPositivePresentation(this.pack,{now:this.now},spectatorMode);
  visual.reset(context);
  return visual._begin(null,binding)?visual:null;
 }
 _begin(id,binding){
  const time=this.now();if(!Number.isFinite(time))return false;
  this._expirePendingSounds(time);
  for(const old of this.instances)if(old.actors.casterActor===binding.casterActor)this._cancelPose(old);
  const actors={caster:{...binding.caster},target:{...binding.target},casterActor:binding.casterActor,targetActor:binding.targetActor,mapWidth:binding.mapWidth,mapHeight:binding.mapHeight};
  const facing=binding.casterActor===binding.targetActor?binding.targetDirection:
   direction(projected(binding.casterActor.pos,binding),projected(binding.targetActor.pos,binding));
  const instance={requestId:id,actors,tick:0,lastLogicTick:binding.logicTick,direction:facing,
   targetDirection:binding.targetDirection,targetPoseCancelled:binding.target.kind!==3||binding.targetDead||binding.targetAction!==0,
   poseCancelled:binding.casterDead||binding.casterAction!==0,effects:['ef190'].map(key=>({spec:this.pack.effects[key],step:0,timer:0,completed:false,removed:false}))};
  this.instances.push(instance);this._playSound(instance,96,'creation',time);return true;
 }
 _cancelPose(instance){
  instance.poseCancelled=true;
  for(const [sound,state] of this.soundStates)if(state.instance===instance&&state.kind==='actor')this._releaseSound(sound,true);
 }
 _remove(instance){
  this.instances=this.instances.filter(i=>i!==instance);
  for(const [sound,state] of this.soundStates)if(state.instance===instance)this._releaseSound(sound,true);
 }
 _retainOne(instance,b){
  if(!sameActors(instance.actors,b)){this._remove(instance);return false}
  if(b.casterDead||b.casterAction!==0)this._cancelPose(instance);
  if(b.targetDead||b.targetAction!==0||b.targetDirection!==instance.targetDirection)instance.targetPoseCancelled=true;
  return true;
 }
 retainActors(bindings){
  if(!this._live())return false;const current=bindingMap(bindings);
  for(const i of [...this.instances])this._retainOne(i,current.get(bindingKey(i.actors)));
  // Playing sounds may naturally outlive particles, but never their binding.
  for(const [sound,state] of this.soundStates){
   const b=current.get(bindingKey(state.instance.actors));
   if(!sameActors(state.instance.actors,b)||state.kind==='actor'&&(b.casterDead||b.casterAction!==0))this._releaseSound(sound,true);
  }
  this._expirePendingSounds();return this.instances.length>0;
 }
 step25ms(bindings){
  if(!this.retainActors(bindings))return false;const current=bindingMap(bindings),time=this.now();let advanced=false;
  for(const i of [...this.instances]){
   const b=current.get(bindingKey(i.actors));if(b.logicTick<=i.lastLogicTick)continue;
   i.lastLogicTick=b.logicTick;i.tick++;advanced=true;
   const actor=this.pack.actors[i.actors.caster.resource];
   if(!i.poseCancelled&&i.tick%2===0&&i.tick<=actor.step_count*2){
    const event=actor.sound_events.find(e=>e.step===i.tick/2-1);if(event)this._playSound(i,event.id,'actor',time);
   }
   for(const e of i.effects){
    if(e.removed)continue;if(e.completed){e.removed=true;continue}
    if(++e.timer>=e.spec.ticks_per_step){e.timer=0;if(++e.step>=e.spec.completion_step){e.step=0;e.completed=true}}
   }
   if(i.effects.every(e=>e.removed))this.instances=this.instances.filter(v=>v!==i);
  }
  this._expirePendingSounds(time);return advanced;
 }
 casterPose(binding){
  if(!this._live()||!identity(binding))return null;let pose=null;
  for(const i of [...this.instances])if(bindingKey(i.actors)===bindingKey(binding)&&this._retainOne(i,binding)&&!i.poseCancelled&&i.tick<this.pack.actors[i.actors.caster.resource].step_count*2)
   pose={action:3,direction:i.direction,step:Math.floor(i.tick/2),pet_skill18:true};
  return pose;
 }
 targetPose(binding){
  if(!this._live()||!identity(binding))return null;
  let pose=null;
  for(const i of [...this.instances])if(bindingKey(i.actors)===bindingKey(binding)&&this._retainOne(i,binding)&&!i.targetPoseCancelled)
   pose={action:0,direction:i.targetDirection,pet_skill18:true};
  return pose;
 }
 drawTargetAfterBody(ctx,binding,camera){
  if(!this._live()||!identity(binding))return false;let drawn=false;
  // Called in the target's normal Y queue, immediately after its body.
  for(const i of [...this.instances])if(bindingKey(i.actors)===bindingKey(binding)&&this._retainOne(i,binding))for(const e of i.effects){
   const step=e.spec.steps[e.step];if(e.removed||!step.visible)continue;
   drawn=drawFrame(ctx,e.spec.frames[step.frame],binding.targetActor.pos,camera)||drawn;
  }
  return drawn;
 }
 setSoundEnabled(enabled){this.soundEnabled=!this.observer&&enabled===true;if(!this.soundEnabled)this._stopSounds()}
 setVolume(volume){
  if(typeof volume!=='number'||!Number.isFinite(volume))return false;
  this.volume=Math.max(0,Math.min(1,volume));for(const sound of this.soundStates.keys()){try{sound.volume=this.volume}catch(_){}}return true;
 }
 _releaseSound(sound,stop){
  this.soundStates.delete(sound);try{sound.onended=null;sound.onerror=null;sound.onplaying=null}catch(_){}
  if(stop){try{sound.pause()}catch(_){}try{sound.currentTime=0}catch(_){}}
 }
 _stopSounds(){for(const sound of [...this.soundStates.keys()])this._releaseSound(sound,true)}
 _soundExpired(state,time){
  const i=state.instance,actor=this.pack.actors[i.actors.caster.resource];
  return this.destroyed||state.context!==this.context||!sameContext(state.identity,this.context)||state.identity.map!==this.context?.world.map||state.identity.ownerId!==this.context?.world.player?.entity_id||state.identity.ownerType!==this.context?.world.player?.type||
   (state.kind==='creation'?i.tick>=58:i.poseCancelled||i.tick>=actor.step_count*2)||
   Number.isFinite(time)&&time-state.started>=state.pendingLife;
 }
 _expirePendingSounds(time=this.now()){
  for(const [sound,state] of this.soundStates)if(!state.playing&&this._soundExpired(state,time))this._releaseSound(sound,true);
 }
 _markPlaying(sound,state){
  if(this.soundStates.get(sound)!==state){if(!this.soundStates.has(sound))this._releaseSound(sound,true);return}
  if(state.playing)return;if(this._soundExpired(state,this.now())){this._releaseSound(sound,true);return}state.playing=true;
 }
 _playSound(instance,id,kind,time){
  if(!this.soundEnabled||!Number.isFinite(time))return;let sound;
  try{
   const spec=this.pack.sounds[id];sound=this.audioFactory(this.baseUrl+spec.file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,id,kind,started:time,pendingLife:kind==='creation'?1450:spec.sample_frames/22050*1000,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
PetPositivePresentation.validPack=validPack;
root.PetPositivePresentation=PetPositivePresentation;
if(typeof module==='object'&&module.exports)module.exports=PetPositivePresentation;
})(typeof window==='object'?window:globalThis);
