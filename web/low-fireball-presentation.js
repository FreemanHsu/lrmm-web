/* Original fireball 8/levels1–4 presentation, T766/T767/T768.
 * Explicit actual logic phases only; no gameplay, network, damage or synthetic art.
 */
(function(root){
'use strict';
const PROFILE='fireball8-levels1to4-original-v1',MAX_REQUESTS=256;
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/spl170.sct":"02698565d503b1a97481cb7ed7311faa6e3e234d7088d11685cd0b09c62bb2ec","data/script/spl171.sct":"e1652563213bba7e4f46e7027de631fca16ff7f8d1d02d165c52afdd7652d01a","data/script/spl172.sct":"440c325d72865e56341fd8268ea585761a95f1d86bc14415c249a207d2f0f953","data/script/spl173.sct":"8ff396112d5c73f9eb5556599b89a0846d1b951ae0090ff79cdaf82a360f37de","data/sprite/ef002.an":"8b00d20dc5190abecf94a85a76f6845eb9e0c5169cb841b3d6dea93de568175d","data/sprite/ef002.ina":"16f38bdbd1014e5c39d46edbe9c75386342fe1cd4d5e0fd3d505830d28b7e8cb","data/sprite/ef011.an":"31871ae4097b2c44c04f15b5884fae90512b6043cfdf056b0dfff8d85d0e43a0","data/sprite/ef011.ina":"2da0839afbc81035556853f07bfc8f17a0930ded85981efcc4a2d67a105d8ba9","data/sprite/ef010.an":"a88158d55aa486d0fa0ab0cfb377f185410abf36f6d03449e9cde4a3936577b8","data/sprite/ef010.ina":"6696fc472189787b31a0c6a8f038ce9a1b97881cedf34bdb4aa6a4152429529e","data/effect/0085.wav":"772a74c087ba4f41ba327b8f06974f3a110b63713ac90f678ab8e6747380e492","data/effect/0086.wav":"9b7ee970e3ad19856cd0b984e83a48f342056df4b36519aafeff6cfc7773fa87","data/effect/0087.wav":"481c583737a6f95ec7f0dd4fa77d521e58d113a4a83e29562dffbff8b669ae02"};
const RESOURCE_SPECS={"ef002":{"frames":[[-61,-90,123,111],[-56,-91,116,109],[-49,-89,103,105],[-44,-83,90,93],[-35,-75,72,77],[-21,-20,43,43],[-22,-22,44,44],[-23,-20,44,43],[-21,-21,44,44],[-21,-21,44,43],[-22,-21,44,44],[-38,-67,74,85],[-48,-76,90,106],[-57,-85,107,128],[-67,-94,126,148],[-64,-94,127,135],[-66,-100,132,145],[-56,-74,103,101],[-57,-76,105,104]],"actions":{"0":[0,0,1,1,2,2,3,3,4,4],"1":[5,5,6,6,7,7,8,8,9,9,10,10],"2":[11,11,12,12,13,13,14,14,15,15,16,16,17,17,18,18]}},"ef011":{"frames":[[-50,-50,100,95],[-50,-50,100,99],[-47,-48,97,90],[-50,-50,99,95],[-49,-46,92,87],[-49,-45,99,86]],"actions":{"0":[0,1,2,3,4,5]}},"ef010":{"frames":[[-51,-82,104,102],[-62,-93,126,125],[-72,-105,147,148],[-68,-95,128,150],[-66,-95,132,140],[-71,-100,140,148],[-57,-75,105,103],[-58,-77,107,106]],"actions":{"0":[0,1,2,3,4,5,6,7]}}};
const SLOT_FIELDS=['slot','trigger','resource','action','attach','pass','ticks_per_step','motion','posture','offset','sound'];
const FAMILY_SPECS={
 '1-2':{levels:[1,2],scripts:[170,171],rows:[[0,1,'ef002',0,1,1,2,0,1,[0,0],85],[1,2,'ef002',1,2,0,3,1,0,[0,-20],86],[2,3,'ef002',2,2,1,2,0,2,[0,0],87]]},
 '3-4':{levels:[3,4],scripts:[172,173],rows:[[0,1,'ef011',0,2,0,3,1,0,[0,-20],86],[1,2,'ef010',0,2,1,2,0,2,[0,0],87]]}
};
const SOUND_SPECS={85:[2,4396],86:[1,15797],87:[2,7191]};
const uint=(v,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(v)&&v>=0&&v<=max;
const sameArray=(a,b)=>Array.isArray(a)&&a.length===b.length&&a.every((v,i)=>v===b[i]);
const exactKeys=(o,keys)=>!!o&&typeof o==='object'&&!Array.isArray(o)&&sameArray(Object.keys(o).sort(),[...keys].sort());
const cell=v=>!!v&&uint(v.x,255)&&uint(v.y,255);
const foot=v=>!!v&&Number.isSafeInteger(v.x)&&Number.isSafeInteger(v.y)&&Math.abs(v.x)<=0x7fffff&&Math.abs(v.y)<=0x7fffff;
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||!sameArray(pack.pixel_fields,['x','y','keep','rgb555'])||
  !exactKeys(pack.source_sha256,Object.keys(SOURCE_PINS))||!Object.keys(SOURCE_PINS).every(k=>pack.source_sha256[k]===SOURCE_PINS[k])||
  !exactKeys(pack.resources,Object.keys(RESOURCE_SPECS))||!exactKeys(pack.families,Object.keys(FAMILY_SPECS))||!exactKeys(pack.sounds,['85','86','87']))return false;
 for(const [key,spec] of Object.entries(RESOURCE_SPECS)){
  const resource=pack.resources[key];
  if(!resource||!exactKeys(resource.actions,Object.keys(spec.actions))||!Array.isArray(resource.frames)||resource.frames.length!==spec.frames.length)return false;
  for(const [action,frames] of Object.entries(spec.actions)){
   const steps=resource.actions[action]?.steps;
   if(!Array.isArray(steps)||steps.length!==frames.length||!steps.every((s,i)=>s&&s.frame===frames[i]&&s.flags===32&&s.visible===true&&sameArray(s.events,[-1,-1,-1,-1,-1])))return false;
  }
  if(!resource.frames.every((frame,i)=>{
   if(!frame||!sameArray([frame.x,frame.y,frame.width,frame.height],spec.frames[i])||!Array.isArray(frame.pixels)||frame.pixels.length>frame.width*frame.height)return false;
   let previous=-1;
   return frame.pixels.every(p=>{
    if(!Array.isArray(p)||p.length!==4||!p.every(Number.isInteger))return false;
    const [x,y,keep,color]=p,index=y*frame.width+x;
    if(!uint(x,frame.width-1)||!uint(y,frame.height-1)||!uint(keep,30)||!uint(color,0x7fff)||index<=previous)return false;
    previous=index;return true;
   });
  }))return false;
 }
 for(const [key,spec] of Object.entries(FAMILY_SPECS)){
  const family=pack.families[key];
  if(!family||family.speed!==15||!sameArray(family.levels,spec.levels)||!sameArray(family.scripts,spec.scripts)||!Array.isArray(family.slots)||family.slots.length!==spec.rows.length)return false;
  if(!family.slots.every((slot,i)=>exactKeys(slot,SLOT_FIELDS)&&SLOT_FIELDS.every((k,j)=>k==='offset'?sameArray(slot[k],spec.rows[i][j]):slot[k]===spec.rows[i][j])))return false;
 }
 return Object.entries(SOUND_SPECS).every(([id,[channels,frames]])=>{
  const s=pack.sounds[id],file=String(id).padStart(4,'0')+'.wav';
  return s&&s.id===Number(id)&&s.file===file&&s.sha256===SOURCE_PINS['data/effect/'+file]&&s.sample_rate===22050&&s.sample_frames===frames&&s.channels===channels&&s.sample_width===2&&s.trigger==='effect_creation';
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
function identity(b){
 return !!b&&typeof b.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(b.key)&&Number(b.key.slice(2))<=1023&&
  uint(b.resource,65535)&&b.resource>0&&uint(b.entry_generation)&&b.entry_generation>0&&!!b.actor&&typeof b.actor==='object'&&
  !!b.caster&&typeof b.caster==='object'&&b.caster!==b.actor&&uint(b.mapWidth,256)&&b.mapWidth>0&&uint(b.mapHeight,256)&&b.mapHeight>0&&uint(b.logicTick);
}
const actorFields=['key','resource','entry_generation','actor','caster','casterType','mapWidth','mapHeight'];
function sameActors(a,b){return !!a&&identity(b)&&actorFields.every(k=>a[k]===b[k])}
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function direction(owner,target){return [[6,5,4],[7,0,3],[0,1,2]][Math.sign(target.y-owner.y)+1][Math.sign(target.x-owner.x)+1]}
function projected(p,b){return {
 x:Math.max(0,Math.min(b.mapWidth-1,Math.trunc((p.x+2*(16-p.y))/64))),
 y:Math.max(0,Math.min(b.mapHeight-1,Math.trunc((Math.trunc(p.x/2)+p.y-16)/32)))
}}
const offsetFoot=(actor,offset)=>({x:actor.pos.x+offset[0],y:actor.pos.y+offset[1]});
function move(effect,destination,speed){
 const p=effect.pos,dx=Math.abs(destination.x-p.x),dy=Math.abs(destination.y-p.y),sx=p.x>destination.x?-1:1,sy=p.y>destination.y?-1:1;
 const count=speed+effect.residual;
 for(let iteration=1;iteration<=count;iteration++){
  if(dx>dy){
   if(p.x!==destination.x)p.x+=sx;effect.error+=dy;
   if(effect.error>dx){if(p.y!==destination.y)p.y+=sy;effect.error-=dx}
  }else{
   if(p.y!==destination.y)p.y+=sy;effect.error+=dx;
   if(effect.error>0){if(p.x!==destination.x)p.x+=sx;effect.error-=dy}
  }
  if(p.x===destination.x&&p.y===destination.y){effect.error=0;effect.residual=(speed-iteration)&255;return}
 }
 effect.residual=0;
}
const spectatorMode=Symbol('spectator');
const casterTicks=type=>uint(type,3)?(type<2?30:32):0;
// Action 3 shares the same 40 Hz timing across spells. Logic can sample
// without an atlas. Renderers must supply the currently selected atlas.
function castPose(type,direction,tick,pack){
 const duration=casterTicks(type);
 if(!uint(direction,7)||!uint(tick)||tick>=duration)return null;
 if(arguments.length>3){
  if(pack?.character_type!==type||!Array.isArray(pack.clips))return null;
  const clip=pack.clips.find(c=>c?.action===3&&c.direction===direction);
  if(clip?.duration_ms!==duration*25||!Array.isArray(clip.steps)||clip.steps.length!==(duration===32?21:20))return null;
  for(let i=0;i<clip.steps.length;i++){
   const frame=clip.steps[i];
   if(frame?.ms!==(i%2?25:50)||!uint(frame.tile))return null;
  }
 }
 return {action:3,direction,step:2*Math.floor(tick/3)+(tick%3===2?1:0)};
}
class LowFireballPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='fireball-low/'}={},mode){
  this.observer=mode===spectatorMode;
  this.pack=this.observer||validPack(pack)?pack:null;
  this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.current=null;
  this.sounds=new Set();this.soundStates=new Map();this.soundEnabled=false;this.volume=1;this.destroyed=false;
  this.limitations=new Set(['target_action4_only_verified_419_idle']);if(!this.pack)this.limitations.add('invalid_asset_pack');
 }
 reset(context){
  this.current=null;this._stopSounds();this.context=!this.destroyed&&validContext(context)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation}:null;
  if(this.contextIdentity&&!sameContext(this.seenContext,this.contextIdentity)){this.seen.clear();this.seenContext={...this.contextIdentity}}
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)){this.reset(null);return false}return true;
 }
 _feet(binding){
  if(foot(binding?.caster?.pos)&&foot(binding?.actor?.pos))return true;
  this.limitations.add('integer_actor_feet_required');return false;
 }
 observe(operation,context,binding){
  if(this.observer||!this._live()||!this.pack||context!==this.context||!operation||operation.kind!=='fireball'||operation.skill!==8||!Number.isInteger(operation.level)||operation.level<1||operation.level>4||
   operation.status!=='confirmed'||operation.prior_session||operation.epoch!==context.epoch||operation.mp_observed!==true||operation.success_observed!==true||
   operation.raw_result!==1||!uint(operation.damage,65535)||!identity(binding)||!operation.target||
   !['key','resource','entry_generation'].every(k=>operation.target[k]===binding[k])||!cell(binding.ownerCell)||!cell(binding.targetCell)||!uint(binding.targetDirection,7)||typeof binding.dead!=='boolean'||!this._feet(binding))return false;
  const id=operation.request_id;
  if(typeof id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(id)||this.seen.has(id)||this.seen.size>=MAX_REQUESTS)return false;
  const time=this.now();if(!Number.isFinite(time))return false;
  this._expirePendingSounds(time);this.seen.add(id);
  return this._begin(operation.level,binding,time);
 }
 // The observer has no owner operation, MP, damage, audio or target reaction.
 // Share validated art, keeping each caster's timeline separate.
 spectator(level,context,binding){
  if(this.destroyed||!this.pack||![1,3].includes(level)||!validContext(context)||
     !identity(binding)||!cell(binding.ownerCell)||!cell(binding.targetCell)||
     !foot(binding.caster.pos)||!foot(binding.actor.pos))return null;
  const visual=new LowFireballPresentation(this.pack,{now:this.now},spectatorMode);
  visual.reset(context);
  visual._begin(level,binding,this.now());
  return visual;
 }
 _begin(level,binding,time){
  const actors=Object.fromEntries(actorFields.map(k=>[k,binding[k]]));
  // hg000/100 action 3 has 20 steps. hg200/300 retain one last 50 ms step.
  // Only the actor timeline depends on type. The projectile may finish first.
  const poseTicks=casterTicks(actors.casterType);
  const instance={actors,poseTicks,family:this.pack.families[level<=2?'1-2':'3-4'],tick:0,lastLogicTick:binding.logicTick,poseCancelled:false,targetPoseCancelled:binding.dead,targetPoseState:null,
   casterDirection:direction(binding.ownerCell,binding.targetCell),effects:[]};
  this.current=instance;this._create(instance,1,binding,time);return true;
 }
 _create(instance,trigger,binding,time){
  if(instance.effects.some(e=>e.spec.trigger===trigger))return;
  const spec=instance.family.slots.find(s=>s.trigger===trigger);if(!spec)return;
  const resource=this.pack.resources[spec.resource],effect={spec,resource,steps:resource.actions[String(spec.action)].steps,
   step:0,timer:0,reverse:false,completed:false,completedTick:null,removed:false,error:0,residual:0,started:time,
   pos:offsetFoot(spec.motion?binding.caster:spec.attach===1?binding.caster:binding.actor,spec.offset)};
  instance.effects.push(effect);
  if(!this.observer&&spec.posture===2&&!binding.dead&&binding.resource===419&&binding.targetAction4Steps===12&&binding.targetAction===0){
   instance.targetPoseCancelled=false;instance.targetPoseState={ticks:0};
  }
  this._playSound(instance,effect);
 }
 _complete(instance,effect,binding,time){
  if(effect.completed)return;effect.completed=true;effect.completedTick=instance.tick;
  this._create(instance,effect.spec.trigger+1,binding,time);
 }
 retainActors(binding){
  if(!this._live())return false;
  const valid=identity(binding)&&this._feet(binding);
  if(this.current&&(!valid||!sameActors(this.current.actors,binding)))this.current=null;
  for(const [sound,state] of this.soundStates)if(!valid||!sameActors(state.instance.actors,binding))this._releaseSound(sound,true);
  if(this.current&&(binding.dead===true||binding.targetAction!==0||binding.targetAction4Steps!==12))this.cancelTargetPose();return !!this.current;
 }
 step25ms(binding){
  if(!this.retainActors(binding))return false;
  const instance=this.current;
  this._expirePendingSounds();
  if(binding.logicTick<=instance.lastLogicTick)return false;
  instance.lastLogicTick=binding.logicTick;instance.tick++;
  if(instance.targetPoseState&&++instance.targetPoseState.ticks>=24)instance.targetPoseState=null;
  const time=this.now();
  // Snapshot the owner list: newly created successors first update next phase.
  for(const effect of [...instance.effects]){
   if(effect.removed)continue;
   if(effect.completed){effect.removed=true;continue}
   const spec=effect.spec;
   if(spec.motion){
    const destination=offsetFoot(binding.actor,spec.offset),p=projected(effect.pos,binding),d=projected(destination,binding);
    if(p.x===d.x&&p.y===d.y)this._complete(instance,effect,binding,time);
    // Native arrival still executes this phase's movement and motion timer.
    move(effect,destination,instance.family.speed);
   }else effect.pos=offsetFoot(spec.attach===1?binding.caster:binding.actor,spec.offset);
   effect.timer++;
   if(effect.timer>=spec.ticks_per_step){
    effect.timer=0;
    if(spec.motion&&spec.action!==0){
     if(effect.reverse){effect.step--;if(effect.step<=0)effect.reverse=false}
     else{effect.step++;if(effect.step>=effect.steps.length-1){effect.step--;effect.reverse=true}}
    }else{
     effect.step++;
     if(effect.step>=effect.steps.length-1){effect.step=0;if(!spec.motion)this._complete(instance,effect,binding,time)}
    }
   }
  }
  this._expirePendingSounds(time);
  if(!instance.targetPoseState&&instance.effects.every(e=>e.removed)&&(instance.poseCancelled||instance.tick>=instance.poseTicks))this.current=null;
  return true;
 }
 casterPose(...atlas){
  if(!this._live()||!this.current||this.current.poseCancelled)return null;
  const {tick,casterDirection,actors}=this.current;
  return castPose(actors.casterType,casterDirection,tick,...atlas);
 }
 targetPose(binding){
  if(!this.retainActors(binding)||!this.current.targetPoseState||!uint(binding.targetDirection,7))return null;
  return {action:4,direction:binding.targetDirection,step:Math.floor(this.current.targetPoseState.ticks/2)};
 }
 cancelPose(){if(this.current)this.current.poseCancelled=true}
 cancelTargetPose(){if(this.current){this.current.targetPoseCancelled=true;this.current.targetPoseState=null}}
 _draw(attach,ctx,binding,camera){
  if(!this.retainActors(binding))return false;
  let drawn=false;
  for(const effect of this.current.effects){
   if(effect.removed||effect.spec.attach!==attach)continue;
   const step=effect.steps[effect.step];if(!step.visible)continue;
   const pos=effect.spec.motion?effect.pos:offsetFoot(attach===1?binding.caster:binding.actor,effect.spec.offset);
   drawn=drawFrame(ctx,effect.resource.frames[step.frame],pos,camera)||drawn;
  }return drawn;
 }
 drawCasterAfterBody(ctx,binding,camera){return this._draw(1,ctx,binding,camera)}
 drawTargetAfterBody(ctx,binding,camera){return this._draw(2,ctx,binding,camera)}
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
  return this.destroyed||state.context!==this.context||!sameContext(state.identity,this.context)||effect.completed||effect.removed||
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
  if(this.observer||!this.soundEnabled)return;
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
// Pure presentation primitives shared by skill13; the skill8 entry gate is unchanged.
LowFireballPresentation.helpers=Object.freeze({castPose,validPack,blend,drawFrame,uint,sameArray,exactKeys,cell,foot,direction,projected,offsetFoot,move});
root.LowFireballPresentation=LowFireballPresentation;
if(typeof module==='object'&&module.exports)module.exports=LowFireballPresentation;
})(typeof window==='object'?window:globalThis);
