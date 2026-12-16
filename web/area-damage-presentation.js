/* Original skill13 target chains + immediate ef296 ground layer. No gameplay writes.
 * Center state2 remains partial: its entire chain suppresses new target action4. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const H=Low.helpers;
const {uint,sameArray,exactKeys,cell,foot,direction,projected,offsetFoot,move,drawFrame}=H;
const PROFILE='area-damage13-low-fireball-ef296-original-v1',MAX_REQUESTS=256;
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/spl170.sct":"02698565d503b1a97481cb7ed7311faa6e3e234d7088d11685cd0b09c62bb2ec","data/script/spl171.sct":"e1652563213bba7e4f46e7027de631fca16ff7f8d1d02d165c52afdd7652d01a","data/script/spl172.sct":"440c325d72865e56341fd8268ea585761a95f1d86bc14415c249a207d2f0f953","data/script/spl173.sct":"8ff396112d5c73f9eb5556599b89a0846d1b951ae0090ff79cdaf82a360f37de","data/sprite/ef002.an":"8b00d20dc5190abecf94a85a76f6845eb9e0c5169cb841b3d6dea93de568175d","data/sprite/ef002.ina":"16f38bdbd1014e5c39d46edbe9c75386342fe1cd4d5e0fd3d505830d28b7e8cb","data/sprite/ef011.an":"31871ae4097b2c44c04f15b5884fae90512b6043cfdf056b0dfff8d85d0e43a0","data/sprite/ef011.ina":"2da0839afbc81035556853f07bfc8f17a0930ded85981efcc4a2d67a105d8ba9","data/sprite/ef010.an":"a88158d55aa486d0fa0ab0cfb377f185410abf36f6d03449e9cde4a3936577b8","data/sprite/ef010.ina":"6696fc472189787b31a0c6a8f038ce9a1b97881cedf34bdb4aa6a4152429529e","data/effect/0085.wav":"772a74c087ba4f41ba327b8f06974f3a110b63713ac90f678ab8e6747380e492","data/effect/0086.wav":"9b7ee970e3ad19856cd0b984e83a48f342056df4b36519aafeff6cfc7773fa87","data/effect/0087.wav":"481c583737a6f95ec7f0dd4fa77d521e58d113a4a83e29562dffbff8b669ae02","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/spl230.sct":"ecbde9f7005feb3835e9bd16d5a648743feb7fcf7f1e93414cc67c49b94e4758","data/script/spl231.sct":"264e3696058d043d3ebee54d472a1ea3a83630bae157bfc80df9d0281763e682","data/script/spl232.sct":"f72b6de11bb60bc37dd957fd4842b20e48e5ad763331b603040ee63b3ca83746","data/sprite/ef296.an":"eae9b27ceaba791a3e74632d1343df947a1d241f098ed633ca9ec773d6500dde","data/sprite/ef296.ina":"0447ae00f0efc5fe3aa49c0b421338a3f572cd29eadca1b3fcdcbd98365e8725","data/effect/0219.wav":"fea46702c3981fa82ac113796f584bf57ae03f942dce526683a1546143880f15"};
const CENTER_FRAMES=[[-89,-95,172,130],[-85,-92,160,131],[-76,-86,159,122],[-87,-93,171,128],[-138,-103,274,195],[-133,-119,256,239],[-150,-114,267,212],[-137,-102,273,198],[-214,-134,402,309],[-189,-145,388,340],[-196,-133,364,316],[-212,-138,395,318],[-194,-140,393,330]];
const CENTER_STEPS=[4,4,4,6,5,4,4,4,4,4,4,4,5].flatMap((count,frame)=>Array(count).fill(frame));
const CENTER_SPEC={resource:'ef296',script:'spl232',slot:0,trigger:1,active:1,attach:2,pass:4,direction:0,action:0,
 ticks_per_step:2,timer_calls_per_tick:2,completion_step:55,completion_frame:0,successor_trigger:null,creation_sound:219,
 cleanup_rule:'target_completed_check',motion:0,posture:1,loaded_by_sound_sct:false,playable_sound:null};
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||
  pack.evidence_sha256!=='62f8f04740ab3d79c33f11cca93a672ba7f33702728de0d4e0ef662560e66839'||
  !sameArray(pack.pixel_fields,['x','y','keep','rgb555'])||!exactKeys(pack.source_sha256,Object.keys(SOURCE_PINS))||
  !Object.keys(SOURCE_PINS).every(k=>pack.source_sha256[k]===SOURCE_PINS[k])||!Array.isArray(pack.sounds)||pack.sounds.length||
  !exactKeys(pack.target_families,['1','2'])||!Array.isArray(pack.effects)||pack.effects.length!==1)return false;
 for(const level of [1,2]){const f=pack.target_families[level];if(!exactKeys(f,['script','low_family'])||f.script!==229+level||f.low_family!==(level===1?'1-2':'3-4'))return false}
 const e=pack.effects[0];
 if(!e||!Object.keys(CENTER_SPEC).every(k=>e[k]===CENTER_SPEC[k])||!sameArray(e.offset,[0,0])||
  !Array.isArray(e.steps)||e.steps.length!==56||!Array.isArray(e.frames)||e.frames.length!==13)return false;
 if(!e.steps.every((s,i)=>s&&s.frame===CENTER_STEPS[i]&&s.flags===32&&s.visible===true&&sameArray(s.events,[i===18?219:-1,-1,-1,-1,-1])))return false;
 return e.frames.every((f,i)=>{
  if(!f||!sameArray([f.x,f.y,f.width,f.height],CENTER_FRAMES[i])||!Array.isArray(f.pixels)||f.pixels.length>f.width*f.height)return false;
  let previous=-1;return f.pixels.every(p=>{
   if(!Array.isArray(p)||p.length!==4||!p.every(Number.isInteger))return false;
   const [x,y,keep,color]=p,index=y*f.width+x;
   if(!uint(x,f.width-1)||!uint(y,f.height-1)||!uint(keep,30)||!uint(color,0x7fff)||index<=previous)return false;
   previous=index;return true;
  });
 });
}
const monsterIdentity=(t,max=8191)=>exactKeys(t,['key','resource','entry_generation'])&&typeof t.key==='string'&&
 /^4:(0|[1-9][0-9]{0,3})$/.test(t.key)&&Number(t.key.slice(2))<=max&&uint(t.resource,65535)&&t.resource>0&&uint(t.entry_generation)&&t.entry_generation>0;
const actorFields=['key','resource','entry_generation','actor','caster','mapWidth','mapHeight'];
const sameTarget=(a,b)=>!!a&&!!b&&['key','resource','entry_generation'].every(k=>a[k]===b[k]);
function identity(b){
 return !!b&&monsterIdentity({key:b.key,resource:b.resource,entry_generation:b.entry_generation})&&
  !!b.actor&&typeof b.actor==='object'&&!!b.caster&&typeof b.caster==='object'&&b.actor!==b.caster&&
  uint(b.mapWidth,256)&&b.mapWidth>0&&uint(b.mapHeight,256)&&b.mapHeight>0&&uint(b.logicTick)&&
  foot(b.actor.pos)&&foot(b.caster.pos);
}
const sameActors=(a,b)=>identity(b)&&actorFields.every(k=>a[k]===b[k]);
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function bindingMap(bindings){
 const map=new Map();if(Array.isArray(bindings))for(const b of bindings){
  if(typeof b?.key!=='string')continue;
  if(map.has(b.key))map.set(b.key,null);else map.set(b.key,identity(b)?b:null);
 }return map;
}
function validRows(rows){
 return Array.isArray(rows)&&rows.length<=65535&&rows.every(r=>exactKeys(r,['kind','id','raw_result','value','target','death_observed','damage_applied'])&&
  uint(r.kind,4)&&uint(r.id,8191)&&[1,14].includes(r.raw_result)&&typeof r.death_observed==='boolean'&&typeof r.damage_applied==='boolean'&&
  (r.target===null||r.kind===4&&monsterIdentity(r.target)&&r.target.key==='4:'+r.id)&&
  (!r.death_observed||r.target!==null)&&(!r.damage_applied||r.target!==null&&r.raw_result===1)&&
  (r.kind===4?(r.raw_result===1?uint(r.value,65535):r.value===0):r.value===null))&&
  new Set(rows.map(r=>r.kind+':'+r.id)).size===rows.length;
}
class AreaDamagePresentation {
 constructor(lowPack,areaPack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='fireball-low/',soundEnabled=false,volume=1,petArt=root.petTargetPresentation}={}){
  this.pack=H.validPack(lowPack)?lowPack:null;this.areaPack=validPack(areaPack)?areaPack:null;
  this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;this.context=null;this.contextIdentity=null;this.seenContext=null;
  this.seen=new Set();this.instances=[];this.caster=null;this.sounds=new Set();this.soundStates=new Map();
  this.soundEnabled=soundEnabled===true;this.volume=1;this.setVolume(volume);this.destroyed=false;
  this.resist=petArt?.resistanceLayer?.()||null;
  this.limitations=new Set(['center_state2_partial_action4_suppressed','target_action4_only_verified_419_idle']);
  if(!this.resist)this.limitations.add('resist14_visual_unverified');
  if(!this.pack||!this.areaPack)this.limitations.add('invalid_asset_pack');
 }
 reset(context){
  this.instances=[];this.caster=null;this._stopSounds();this.context=!this.destroyed&&validContext(context)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation,map:context.world.map}:null;
  if(this.contextIdentity&&(!sameContext(this.seenContext,this.contextIdentity)||this.seenContext.map!==this.contextIdentity.map)){
   this.seen.clear();this.seenContext={...this.contextIdentity};
  }
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)||this.context.world.map!==this.contextIdentity.map){this.reset(null);return false}return true;
 }
 observe(operation,context,bindings){
  if(!this._live()||!this.pack||!this.areaPack||context!==this.context||!operation||operation.kind!=='area_damage'||operation.skill!==13||
   ![1,2].includes(operation.level)||operation.status!=='confirmed'||operation.prior_session||operation.epoch!==context.epoch||
   operation.mp_observed!==true||operation.area_observed!==true||operation.raw_result!==1||operation.snapshot===true||
   ['http','snapshot','history'].includes(operation.source)||!monsterIdentity(operation.target,1023)||!validRows(operation.results)||!Array.isArray(bindings))return false;
  const id=operation.request_id,time=this.now();
  if(typeof id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(id)||this.seen.has(id)||this.seen.size>=MAX_REQUESTS||!Number.isFinite(time))return false;
  this._expirePendingSounds(time);this.seen.add(id);
  this.instances=[];this.caster=null;this._stopSounds();
  const current=bindingMap(bindings);let created=false;
  for(const row of operation.results){
   const b=row.target&&current.get(row.target.key);
   if(row.kind!==4||(row.raw_result===14&&!this.resist)||!b||!sameTarget(row.target,b)||!cell(b.ownerCell)||!cell(b.targetCell)||!uint(b.targetDirection,7)||typeof b.dead!=='boolean')continue;
   const instance={requestId:id,actors:Object.fromEntries(actorFields.map(k=>[k,b[k]])),
    family:this.pack.families[this.areaPack.target_families[operation.level].low_family],center:sameTarget(operation.target,b),
    tick:0,lastLogicTick:b.logicTick,effects:[],targetPoseState:null};
   // 41ae7e plays the selected fire chain on both results. 41aefa adds
   // etcspl007 independently, without asserting a hit or a hurt pose.
   if(row.raw_result===14)instance.resistance={spec:this.resist,step:0,timer:0,completed:false,removed:false};
   this.instances.push(instance);this._create(instance,1,b,time);
   if(instance.center){const spec=this.areaPack.effects[0];instance.ground={spec,step:0,timer:0,completed:false,removed:false}}
   this.caster={instance,type:context.world.player?.type,direction:direction(b.ownerCell,b.targetCell),cancelled:false};created=true;
  }return created;
 }
 _create(instance,trigger,binding,time){
  if(instance.effects.some(e=>e.spec.trigger===trigger))return;
  const spec=instance.family.slots.find(s=>s.trigger===trigger);if(!spec)return;
  const resource=this.pack.resources[spec.resource],effect={spec,resource,steps:resource.actions[String(spec.action)].steps,
   step:0,timer:0,reverse:false,completed:false,completedTick:null,removed:false,error:0,residual:0,started:time,
   pos:offsetFoot(spec.motion?binding.caster:spec.attach===1?binding.caster:binding.actor,spec.offset)};
  instance.effects.push(effect);
  if(!instance.resistance&&!instance.center&&spec.posture===2&&!binding.dead&&binding.resource===419&&binding.targetAction4Steps===12&&binding.targetAction===0)instance.targetPoseState={ticks:0};
  this._playSound(instance,effect);
 }
 _complete(instance,effect,binding,time){
  if(effect.completed)return;effect.completed=true;effect.completedTick=instance.tick;this._create(instance,effect.spec.trigger+1,binding,time);
 }
 _remove(instance){
  this.instances=this.instances.filter(i=>i!==instance);if(this.caster?.instance===instance)this.caster=null;
  for(const [sound,state] of this.soundStates)if(state.instance===instance)this._releaseSound(sound,true);
 }
 _retainOne(instance,b){
  if(!sameActors(instance.actors,b)){this._remove(instance);return false}
  if(b.dead===true||b.targetAction!==0||b.targetAction4Steps!==12)instance.targetPoseState=null;
  return true;
 }
 retainActors(bindings){
  if(!this._live())return false;const current=bindingMap(bindings);
  for(const i of [...this.instances])this._retainOne(i,current.get(i.actors.key));
  // Playing audio may naturally outlive the visible chain, but not actor identity.
  for(const [sound,state] of this.soundStates)if(!sameActors(state.instance.actors,current.get(state.instance.actors.key)))this._releaseSound(sound,true);
  return this.instances.length>0;
 }
 step25ms(bindings){
  if(!this.retainActors(bindings))return false;const current=bindingMap(bindings),time=this.now();let advanced=false;
  this._expirePendingSounds(time);
  for(const instance of [...this.instances]){
   const binding=current.get(instance.actors.key);if(binding.logicTick<=instance.lastLogicTick)continue;
   instance.lastLogicTick=binding.logicTick;instance.tick++;advanced=true;
   if(instance.targetPoseState&&++instance.targetPoseState.ticks>=24)instance.targetPoseState=null;
   const {ground,resistance}=instance;
   for(const layer of [ground,resistance]){
    if(!layer||layer.removed)continue;
    if(layer.completed)layer.removed=true;
    else for(let call=0;call<layer.spec.timer_calls_per_tick&&!layer.completed;call++){
     if(++layer.timer>=layer.spec.ticks_per_step){layer.timer=0;if(++layer.step>=layer.spec.completion_step){layer.step=0;layer.completed=true}}
    }
   }
   // Successors enter only the next actual phase, never a draw or wallclock catch-up.
   for(const effect of [...instance.effects]){
    if(effect.removed)continue;if(effect.completed){effect.removed=true;continue}
    const spec=effect.spec;
    if(spec.motion){
     const destination=offsetFoot(binding.actor,spec.offset),p=projected(effect.pos,binding),d=projected(destination,binding);
     if(p.x===d.x&&p.y===d.y)this._complete(instance,effect,binding,time);
     move(effect,destination,instance.family.speed);
    }else effect.pos=offsetFoot(spec.attach===1?binding.caster:binding.actor,spec.offset);
    if(++effect.timer>=spec.ticks_per_step){
     effect.timer=0;
     if(spec.motion&&spec.action!==0){
      if(effect.reverse){effect.step--;if(effect.step<=0)effect.reverse=false}
      else{effect.step++;if(effect.step>=effect.steps.length-1){effect.step--;effect.reverse=true}}
     }else if(++effect.step>=effect.steps.length-1){effect.step=0;if(!spec.motion)this._complete(instance,effect,binding,time)}
    }
   }
   if(!instance.targetPoseState&&instance.effects.every(e=>e.removed)&&(!ground||ground.removed)&&(!resistance||resistance.removed)&&
    (this.caster?.instance!==instance||this.caster.cancelled||instance.tick>=(this.caster.type>=2?32:30))){
    this.instances=this.instances.filter(i=>i!==instance);if(this.caster?.instance===instance)this.caster=null;
   }
  }
  this._expirePendingSounds(time);return advanced;
 }
 casterPose(type,atlas){
  if(!this._live()||!this.caster||this.caster.cancelled)return null;
  const {direction,instance:{tick}}=this.caster;
  const pose=Low?.helpers?.castPose;
  if(!pose)return null;
  if(!arguments.length)return pose(this.caster.type??0,direction,tick);
  return this.caster.type===type?pose(type,direction,tick,atlas):null;
 }
 targetPose(binding){
  if(!this._live()||!binding)return null;let pose=null;
  for(const i of [...this.instances])if(i.actors.key===binding.key&&this._retainOne(i,binding)&&i.targetPoseState&&uint(binding.targetDirection,7))
   pose={action:4,direction:binding.targetDirection,step:Math.floor(i.targetPoseState.ticks/2)};
  return pose;
 }
 cancelPose(){if(this.caster)this.caster.cancelled=true}
 _drawEffects(instance,attach,ctx,binding,camera){
  let drawn=false;for(const effect of instance.effects){
   if(effect.removed||effect.spec.attach!==attach)continue;const step=effect.steps[effect.step];if(!step.visible)continue;
   const pos=effect.spec.motion?effect.pos:offsetFoot(attach===1?binding.caster:binding.actor,effect.spec.offset);
   drawn=drawFrame(ctx,effect.resource.frames[step.frame],pos,camera)||drawn;
  }return drawn;
 }
 _ordered(bindings){const current=bindingMap(bindings);return [...this.instances].sort((a,b)=>current.get(a.actors.key).actor.pos.y-current.get(b.actors.key).actor.pos.y)}
 drawBackground(ctx,bindings,camera){
  if(!this.retainActors(bindings))return false;const current=bindingMap(bindings);let drawn=false;
  for(const i of this._ordered(bindings)){const g=i.ground;if(!g||g.removed)continue;const step=g.spec.steps[g.step];
   if(step.visible)drawn=drawFrame(ctx,g.spec.frames[step.frame],current.get(i.actors.key).actor.pos,camera)||drawn;
  }return drawn;
 }
 drawCasterAfterBody(ctx,bindings,camera){
  if(!this.retainActors(bindings))return false;const current=bindingMap(bindings);let drawn=false;
  for(const i of this._ordered(bindings))drawn=this._drawEffects(i,1,ctx,current.get(i.actors.key),camera)||drawn;return drawn;
 }
 drawTargetAfterBody(ctx,binding,camera){
  if(!this._live()||!binding)return false;let drawn=false;
  // Host calls once after each target body in its normal Y-sorted actor traversal.
  for(const i of [...this.instances])if(i.actors.key===binding.key&&this._retainOne(i,binding)){
   drawn=this._drawEffects(i,2,ctx,binding,camera)||drawn;
   const r=i.resistance;
   if(r&&!r.removed){
    const step=r.spec.steps[r.step];
    if(step.visible)drawn=r.spec.draw(ctx,r.spec.frames[step.frame],binding.actor.pos,camera)||drawn;
   }
  }
  return drawn;
 }
 setSoundEnabled(enabled){this.soundEnabled=enabled===true;if(!this.soundEnabled)this._stopSounds()}
 setVolume(volume){
  if(typeof volume!=='number'||!Number.isFinite(volume))return false;
  this.volume=Math.max(0,Math.min(1,volume));for(const sound of this.sounds){try{sound.volume=this.volume}catch(_){}}return true;
 }
 _releaseSound(sound,stop){
  this.sounds.delete(sound);this.soundStates.delete(sound);
  try{sound.onended=null;sound.onerror=null;sound.onplaying=null}catch(_){}
  if(stop){try{sound.pause()}catch(_){}try{sound.currentTime=0}catch(_){}}
 }
 _stopSounds(){for(const sound of [...this.sounds])this._releaseSound(sound,true)}
 _soundExpired(state,time){
  const effect=state.effect;
  // Browser late-onset guard, not a claim about Windows audio truncation.
  // Finite slots expire at completion; flight uses its source WAV duration.
  const life=effect.spec.motion?this.pack.sounds[String(effect.spec.sound)].sample_frames/22050*1000:(effect.steps.length-1)*effect.spec.ticks_per_step*25;
  return this.destroyed||state.context!==this.context||!sameContext(state.identity,this.context)||state.identity.map!==this.context?.world.map||effect.completed||effect.removed||
   (Number.isFinite(time)&&time-effect.started>=life);
 }
 _expirePendingSounds(time=this.now()){
  for(const [sound,state] of this.soundStates)if(!state.playing&&this._soundExpired(state,time))this._releaseSound(sound,true);
 }
 _markPlaying(sound,state){
  if(this.soundStates.get(sound)!==state){if(!this.sounds.has(sound))this._releaseSound(sound,true);return}
  if(state.playing)return;if(this._soundExpired(state,this.now())){this._releaseSound(sound,true);return}state.playing=true;
 }
 _playSound(instance,effect){
  if(!this.soundEnabled)return;
  let sound;
  try{
   sound=this.audioFactory(this.baseUrl+this.pack.sounds[String(effect.spec.sound)].file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,effect,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.sounds.add(sound);this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
root.AreaDamagePresentation=AreaDamagePresentation;
if(typeof module==='object'&&module.exports)module.exports=AreaDamagePresentation;
})(typeof window==='object'?window:globalThis);
