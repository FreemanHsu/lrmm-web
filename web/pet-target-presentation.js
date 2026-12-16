/* Pet skill20/lv2 original target layers and own-pet action3. T907.
 * Presentation only: trusted live receipts, explicit 25ms phases, no state writes. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const {uint,sameArray,exactKeys,foot,direction,projected,drawFrame}=Low.helpers;
const PROFILE='pet20lv2-ef090-ef091-v1',MAX_REQUESTS=256;
const EVIDENCE='9756fcf5133471ae1931da9bd3bb22da44902daf1bafb2a08081c6eee065f48f';
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/monster.sct":"accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/spl061.sct":"e0426c859e1aa4bac1241ebc26df059b273b083be29a30777c41432c05f72723","data/script/spl185.sct":"eb53bfd7c5e82f44058930c7b201def6915b34615cfc9909cea503276f972ef5","data/script/etcspl007.sct":"7a2d4f90b297984a337091d73b7a32e9af4f3e106ef67974766b053507ec1314","data/sprite/ef090.an":"63a2b7fa1f88fc7a78d3a9682d34b9a389da486a634c5d5f69220b3a7ac3e419","data/sprite/ef090.ina":"b143b0d3bb4d3e42dc004bf06ecd97ad7f0cd6feb74a30ffc55cf4c229793045","data/sprite/ef091.an":"9f1e82871cc84e5ba200a5a19e23b3f05fcd5c09af1125b8f001a513e28cd4ab","data/sprite/ef091.ina":"ca7b4c0472570a8c69d462b8b2f7f3e2e99e92e63578724c177ca351617247a9","data/sprite/ef308.an":"dd3ea66a23b54145f9a312b10f96e5c61d499c732b5add4b37b6517aef8d9814","data/sprite/ef308.ina":"32f69516065f99a289a7bcd7a94a794443549931da44f423e482465bf5ba50ed","data/sprite/mh137.an":"9ea0718af2424d6e1f4275625ddffeada6494e0f2bddef2a46b908435e04da1a","data/sprite/mh137.ina":"a20c196f992cefcef274fb7fdfcc1e8f7218087a363c8de43e13528957e52b98","data/sprite/mh067.an":"9d533ded9eaf5b58ae872dfc13e83b9de45f0277039736dd646f2ce50202bf8c","data/sprite/mh067.ina":"ffe7c0dc486c01d70be4e418a09541897f5b5063b795250f045af4d74704ec11","data/effect/0097.wav":"b0c83fe7e3b7a503e42f72a0f3943adffc0cfc8ecc972fa82efb960acfda81f2","data/effect/0148.wav":"af64ab588037d48442650dcd173d5cb48cccb6f4996869ffc93ebcd9af31ba07","data/effect/0190.wav":"a1d8399d20138154a29840abe58134db0ab6d81f430291e5b37072b5345d0fb0"};
const EFFECT_DATA={"ef090":{"frames":[[-15,-5,28,10],[-18,-6,33,12],[-22,-7,39,13],[-25,-9,44,16],[-26,-9,48,17],[-27,-11,52,20],[-32,-12,62,24],[-34,-13,68,26],[-38,-14,76,30],[-48,-16,92,35],[-56,-16,105,37],[-32,-10,64,24],[-35,-11,72,26],[-36,-12,77,30],[-40,-13,86,33],[-45,-14,97,34],[-29,-11,59,23],[-34,-12,68,27],[-38,-13,77,28],[-43,-16,86,33],[-48,-18,95,36]],"steps":[[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[13,32],[13,32],[14,32],[14,32],[15,32],[15,32],[16,32],[16,32],[17,32],[17,32],[18,32],[18,32],[19,32],[19,32],[20,32],[20,32]]},"ef091":{"frames":[[-15,-23,27,24],[-38,-64,73,44],[-45,-111,87,69],[-44,-147,73,69],[-56,-156,52,41],[-61,-165,82,84],[-49,-157,94,73],[-7,-128,68,55],[-22,-114,93,61],[-17,-127,78,73],[-45,-120,100,56],[-50,-101,100,67],[-44,-75,81,76],[-22,-36,43,42]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[13,32],[13,32]]},"ef308":{"frames":[[-30,-100,0,0],[-29,-26,54,16],[-29,-37,54,16],[-29,-47,54,16],[-29,-57,54,16],[-29,-67,54,16],[-29,-77,54,16],[-29,-87,54,16],[-29,-97,54,16]],"steps":[[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[1,32],[2,32],[3,32],[4,32],[5,32],[6,32],[7,32],[8,32],[8,32],[8,32],[8,32],[8,32],[8,32]]}};
const ACTOR_DATA={"269":{"resource":269,"sprite":"mh137","layer":0,"action":3,"ticks_per_step":2,"step_count":8,"sound_events":[{"step":5,"id":190}],"direction_frames":[[[12,false],[12,false],[13,false],[13,false],[14,false],[14,false],[15,false],[15,false]],[[33,false],[33,false],[34,false],[34,false],[35,false],[35,false],[36,false],[36,false]],[[54,false],[54,false],[55,false],[55,false],[56,false],[56,false],[57,false],[57,false]],[[75,false],[75,false],[76,false],[76,false],[77,false],[77,false],[78,false],[78,false]],[[96,false],[96,false],[97,false],[97,false],[98,false],[98,false],[99,false],[99,false]],[[75,true],[75,true],[76,true],[76,true],[77,true],[77,true],[78,true],[78,true]],[[54,true],[54,true],[55,true],[55,true],[56,true],[56,true],[57,true],[57,true]],[[33,true],[33,true],[34,true],[34,true],[35,true],[35,true],[36,true],[36,true]]]},"208":{"resource":208,"sprite":"mh067","layer":1,"action":3,"ticks_per_step":2,"step_count":12,"sound_events":[{"step":2,"id":148},{"step":6,"id":148},{"step":10,"id":148}],"direction_frames":[[[16,false],[16,false],[17,false],[17,false],[18,false],[18,false],[19,false],[19,false],[20,false],[20,false],[21,false],[21,false]],[[43,false],[43,false],[44,false],[44,false],[45,false],[45,false],[46,false],[46,false],[47,false],[47,false],[48,false],[48,false]],[[70,false],[70,false],[71,false],[71,false],[72,false],[72,false],[73,false],[73,false],[74,false],[74,false],[75,false],[75,false]],[[97,false],[97,false],[98,false],[98,false],[99,false],[99,false],[100,false],[100,false],[101,false],[101,false],[102,false],[102,false]],[[124,false],[124,false],[125,false],[125,false],[126,false],[126,false],[127,false],[127,false],[128,false],[128,false],[129,false],[129,false]],[[97,true],[97,true],[98,true],[98,true],[99,true],[99,true],[100,true],[100,true],[101,true],[101,true],[102,true],[102,true]],[[70,true],[70,true],[71,true],[71,true],[72,true],[72,true],[73,true],[73,true],[74,true],[74,true],[75,true],[75,true]],[[43,true],[43,true],[44,true],[44,true],[45,true],[45,true],[46,true],[46,true],[47,true],[47,true],[48,true],[48,true]]]}};
const EFFECT_FIELDS=['resource','script','format','active','trigger','attach','pass','action','direction','offset','posture','motion','ticks_per_step','completion_step','creation_sound','steps','frames'];
const EFFECT_SPECS={ef090:['spl061','marked_rgb565',41,97],ef091:['spl185','marked_rgb565',37,0],ef308:['etcspl007','ordinary_rgb555',29,0]};
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||pack.evidence_sha256!==EVIDENCE||
  !exactKeys(pack.source_sha256,Object.keys(SOURCE_PINS))||!Object.keys(SOURCE_PINS).every(k=>pack.source_sha256[k]===SOURCE_PINS[k])||
  !exactKeys(pack.effects,Object.keys(EFFECT_SPECS))||!exactKeys(pack.actors,['269','208'])||!exactKeys(pack.sounds,['97','148','190']))return false;
 for(const [key,[script,format,completion,sound]] of Object.entries(EFFECT_SPECS)){
  const e=pack.effects[key],data=EFFECT_DATA[key];
  if(!exactKeys(e,EFFECT_FIELDS)||e.resource!==key||e.script!==script||e.format!==format||e.active!==1||e.trigger!==1||e.attach!==2||e.pass!==1||
   e.action!==0||e.direction!==0||e.posture!==1||e.motion!==0||e.ticks_per_step!==2||e.completion_step!==completion||e.creation_sound!==sound||
   !sameArray(e.offset,[0,0])||!Array.isArray(e.steps)||e.steps.length!==data.steps.length||!Array.isArray(e.frames)||e.frames.length!==data.frames.length)return false;
  if(!e.steps.every((s,i)=>exactKeys(s,['frame','flags','visible'])&&s.frame===data.steps[i][0]&&s.flags===data.steps[i][1]&&s.visible===!!(s.flags&32)))return false;
  if(!e.frames.every((f,i)=>{
   if(!exactKeys(f,['x','y','width','height','pixels'])||!sameArray([f.x,f.y,f.width,f.height],data.frames[i])||!Array.isArray(f.pixels)||f.pixels.length>f.width*f.height)return false;
   let previous=-1;
   return f.pixels.every(p=>{
    const marked=format==='marked_rgb565';
    if(!Array.isArray(p)||p.length!==(marked?4:3)||!p.every(Number.isInteger))return false;
    const [x,y]=p,index=y*f.width+x,color=p[marked?3:2];
    if(!uint(x,f.width-1)||!uint(y,f.height-1)||!uint(color,marked?0x7fff:0xffff)||marked&&!uint(p[2],30)||index<=previous)return false;
    previous=index;return true;
   });
  }))return false;
 }
 for(const [key,spec] of Object.entries(ACTOR_DATA)){
  const a=pack.actors[key];
  if(!exactKeys(a,Object.keys(spec))||!['resource','sprite','layer','action','ticks_per_step','step_count'].every(k=>a[k]===spec[k])||
   !Array.isArray(a.sound_events)||a.sound_events.length!==spec.sound_events.length||!a.sound_events.every((e,i)=>exactKeys(e,['step','id'])&&e.step===spec.sound_events[i].step&&e.id===spec.sound_events[i].id)||
   !Array.isArray(a.direction_frames)||a.direction_frames.length!==8||!a.direction_frames.every((d,i)=>Array.isArray(d)&&d.length===spec.step_count&&d.every((p,j)=>sameArray(p,spec.direction_frames[i][j]))))return false;
 }
 return Object.entries({97:[2,52754],148:[1,9637],190:[2,8829]}).every(([id,[channels,frames]])=>{
  const s=pack.sounds[id],file=String(id).padStart(4,'0')+'.wav';
  return exactKeys(s,['id','file','sha256','sample_rate','channels','sample_width','sample_frames'])&&s.id===Number(id)&&s.file===file&&s.sha256===SOURCE_PINS['data/effect/'+file]&&s.sample_rate===22050&&s.channels===channels&&s.sample_width===2&&s.sample_frames===frames;
 });
}
// Ordinary AN is opaque RGB555 at sparse pixels, unlike marked RGB565 blending.
function drawOrdinary(ctx,frame,position,camera){
 if(!ctx?.canvas||!foot(position)||!camera||![camera.x,camera.y].every(Number.isFinite))return false;
 const x=Math.round(position.x-camera.x+frame.x),y=Math.round(position.y-camera.y+frame.y);
 const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+frame.width),bottom=Math.min(ctx.canvas.height,y+frame.height);
 if(right<=left||bottom<=top)return false;
 const region=ctx.getImageData(left,top,right-left,bottom-top),data=region.data;
 for(const [px,py,color] of frame.pixels){
  const sx=x+px,sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
  const i=((sy-top)*region.width+sx-left)*4;
  data[i]=Math.floor(((color>>10)&31)*255/31);data[i+1]=Math.floor(((color>>5)&31)*255/31);data[i+2]=Math.floor((color&31)*255/31);data[i+3]=255;
 }
 ctx.putImageData(region,left,top);return true;
}
// Only skill20 rank 2 uses this pair of layers. Rank 3/4 needs other art.
const validCaster=c=>exactKeys(c,['slot','generation','resource','level'])&&uint(c.slot,2)&&uint(c.generation)&&c.generation>0&&
 ((c.resource===269&&c.level===16)||(c.resource===208&&uint(c.level,29)&&c.level>=16));
const validTarget=t=>exactKeys(t,['key','resource','entry_generation'])&&typeof t.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(t.key)&&Number(t.key.slice(2))<=1023&&uint(t.resource,65535)&&t.resource>0&&uint(t.entry_generation)&&t.entry_generation>0;
const sameCaster=(a,b)=>!!a&&!!b&&['slot','generation','resource','level'].every(k=>a[k]===b[k]);
const sameTarget=(a,b)=>!!a&&!!b&&['key','resource','entry_generation'].every(k=>a[k]===b[k]);
function identity(b){
 return !!b&&validCaster(b.caster)&&validTarget(b.target)&&!!b.casterActor&&!!b.targetActor&&b.casterActor!==b.targetActor&&
  foot(b.casterActor.pos)&&foot(b.targetActor.pos)&&uint(b.mapWidth,256)&&b.mapWidth>0&&uint(b.mapHeight,256)&&b.mapHeight>0&&uint(b.logicTick)&&
  uint(b.casterAction,5)&&uint(b.targetAction,5)&&typeof b.casterDead==='boolean'&&typeof b.targetDead==='boolean';
}
const bindingKey=b=>b.caster.slot+'/'+b.target.key;
const sameActors=(a,b)=>identity(b)&&sameCaster(a.caster,b.caster)&&sameTarget(a.target,b.target)&&['casterActor','targetActor','mapWidth','mapHeight'].every(k=>a[k]===b[k]);
function bindingMap(bindings){
 const map=new Map();if(Array.isArray(bindings))for(const b of bindings){
  if(!b?.caster||!b.target)continue;const key=bindingKey(b);
  map.set(key,map.has(key)?null:identity(b)?b:null);
 }return map;
}
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function receipt(op,context){
 return !!op&&op.kind==='pet_target'&&op.skill===20&&op.level===2&&op.epoch===context.epoch&&
  ((op.status==='confirmed'&&op.raw_result===1)||(op.status==='resisted'&&op.raw_result===14))&&op.mp_observed===true&&op.result_observed===true&&
  !op.prior_session&&!op.snapshot&&!op.history&&!['http','snapshot','history','prior_session'].includes(op.source)&&
  validCaster(op.caster)&&exactKeys(op.target,['kind','id','generation','resource'])&&op.target.kind===4&&uint(op.target.id,1023)&&uint(op.target.generation)&&op.target.generation>0&&uint(op.target.resource,65535)&&op.target.resource>0&&
  exactKeys(op.expected,['mp','cost'])&&uint(op.expected.mp,65535)&&op.expected.mp>=10&&op.expected.cost===10&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id);
}
class PetTargetPresentation {
 // etcspl007 is also used by owner area skills. Share the validated pixels
 // and their RGB555 renderer, never a pet receipt, actor or playback clock.
 resistanceLayer(){
  if(this.destroyed||!this.pack)return null;
  return {...this.pack.effects.ef308,timer_calls_per_tick:1,draw:drawOrdinary};
 }
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='pet-target/',soundEnabled=false,volume=1}={}){
  this.pack=validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.instances=[];this.soundStates=new Map();
  this.soundEnabled=soundEnabled===true;this.volume=1;this.setVolume(volume);this.destroyed=false;
  Object.defineProperty(this,'limitations',{value:Object.freeze(['target_action2_and_species_audio_unimplemented','windows_audio_and_same_tick_phase_unverified',...(!this.pack?['invalid_asset_pack']:[])]),enumerable:true});
 }
 reset(context){
  this.instances=[];this._stopSounds();this.context=!this.destroyed&&validContext(context)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation,map:context.world.map}:null;
  if(this.contextIdentity&&(!sameContext(this.seenContext,this.contextIdentity)||this.seenContext.map!==this.contextIdentity.map)){
   this.seen.clear();this.seenContext={...this.contextIdentity};
  }
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)||this.context.world.map!==this.contextIdentity.map){this.reset(null);return false}return true;
 }
 observe(operation,context,binding){
  if(!this._live()||!this.pack||context!==this.context||!receipt(operation,context))return false;
  const id=operation.request_id;
  if(this.seen.has(id)||this.seen.size>=MAX_REQUESTS)return false;
  // Consume missing/currently incompatible bindings too: never backfill visuals.
  this.seen.add(id);
  const target={key:'4:'+operation.target.id,resource:operation.target.resource,entry_generation:operation.target.generation};
  if(!identity(binding)||!sameCaster(operation.caster,binding.caster)||!sameTarget(target,binding.target))return false;
  const time=this.now();if(!Number.isFinite(time))return false;
  this._expirePendingSounds(time);
  for(const old of this.instances)if(old.actors.casterActor===binding.casterActor)this._cancelPose(old);
  const actors={caster:{...binding.caster},target:{...binding.target},casterActor:binding.casterActor,targetActor:binding.targetActor,mapWidth:binding.mapWidth,mapHeight:binding.mapHeight};
  const instance={requestId:id,actors,tick:0,lastLogicTick:binding.logicTick,direction:direction(projected(binding.casterActor.pos,binding),projected(binding.targetActor.pos,binding)),
   poseCancelled:binding.casterDead||binding.casterAction!==0,effects:['ef090','ef091',...(operation.raw_result===14?['ef308']:[])].map(key=>({spec:this.pack.effects[key],step:0,timer:0,completed:false,removed:false}))};
  this.instances.push(instance);this._playSound(instance,97,'creation',time);return true;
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
   pose={action:3,direction:i.direction,step:Math.floor(i.tick/2),pet_skill20:true};
  return pose;
 }
 drawTargetAfterBody(ctx,binding,camera){
  if(!this._live()||!identity(binding))return false;let drawn=false;
  // Called in the target's normal Y queue, immediately after its body.
  for(const i of [...this.instances])if(bindingKey(i.actors)===bindingKey(binding)&&this._retainOne(i,binding))for(const e of i.effects){
   const step=e.spec.steps[e.step];if(e.removed||!step.visible)continue;
   drawn=(e.spec.format==='marked_rgb565'?drawFrame:drawOrdinary)(ctx,e.spec.frames[step.frame],binding.targetActor.pos,camera)||drawn;
  }
  return drawn;
 }
 setSoundEnabled(enabled){this.soundEnabled=enabled===true;if(!this.soundEnabled)this._stopSounds()}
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
  return this.destroyed||state.context!==this.context||!sameContext(state.identity,this.context)||state.identity.map!==this.context?.world.map||
   (state.kind==='creation'?i.tick>=82:i.poseCancelled||i.tick>=actor.step_count*2)||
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
   const state={instance,id,kind,started:time,pendingLife:kind==='creation'?2050:spec.sample_frames/22050*1000,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
PetTargetPresentation.validPack=validPack;
root.PetTargetPresentation=PetTargetPresentation;
if(typeof module==='object'&&module.exports)module.exports=PetTargetPresentation;
})(typeof window==='object'?window:globalThis);
