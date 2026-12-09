/* Owner28/lv3 original double self particles and type0 owner action3. T967.
 * Presentation only: trusted live receipts, explicit 25ms phases, no state writes. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const {uint,sameArray,exactKeys,drawFrame}=Low.helpers;
const PROFILE='owner28lv3-spl292-ef256-ef556-double-v1',MAX_REQUESTS=256;
const EVIDENCE='96658d2d4a6b27994429aaf7d7652465d1c470fe0892e50753d18bdb8b810c34';
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/spl290.sct":"b47a015004b3efaccef329bc2e678573f8a4580a204da831462936bd9c0c9a23","data/script/spl291.sct":"c28fc15a4762cc23c7e66915c0132fda511bfc996067fdacc0825b3d9e523ca9","data/script/spl292.sct":"4b3c4296a25693181fab8217c5dcaf11a6661f7d264e68ae17ae988ed296713b","data/sprite/ef256.ina":"1a8a21b28785fe1e0a3a71f411690e31c77146bcc55dad433eef3bf8c9bcc62b","data/sprite/ef556.an":"4ab55fda209d3f19170edf50212f2733cbdbb179ac20ea70716bf52172d0b55a","data/sprite/hg000.ina":"74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a","data/effect/0237.wav":"250bc01c71895ac1c73af2fbd58d176ee3d9565d0f3df6c7f21aad1c0c7c4203"};
const FRAME_DATA=[[-21,-18,46,45],[-39,-36,83,81],[-45,-38,95,86],[-51,-40,106,89],[-53,-41,111,91],[-55,-150,114,199],[-55,-149,114,197],[-57,-148,117,197],[-57,-148,117,196],[-57,-151,117,198],[-58,-159,120,206],[-58,-175,119,221],[-57,-176,118,217],[-57,-177,118,211],[-57,-180,117,198],[-13,-11,31,31]];
function validPack(p){
 if(!p||p.schema_version!==1||p.profile!==PROFILE||p.tick_ms!==25||p.creation_count!==2||p.evidence_sha256!==EVIDENCE||
  !exactKeys(p.source_sha256,Object.keys(SOURCE_PINS))||!Object.keys(SOURCE_PINS).every(k=>p.source_sha256[k]===SOURCE_PINS[k]))return false;
 const c=p.caster,e=p.effect,s=p.sound;
 if(!exactKeys(c,['type','action','direction','step_ms'])||c.type!==0||c.action!==3||c.direction!==0||!sameArray(c.step_ms,Array.from({length:20},(_,i)=>i%2?25:50)))return false;
 const fixed={resource:'ef256',an_resource:'ef556',script:'spl292',format:'marked_rgb565',active:1,trigger:1,attach:2,pass:1,action:0,direction:0,posture:1,motion:0,ticks_per_step:2,completion_step:15,creation_sound:237};
 if(!exactKeys(e,[...Object.keys(fixed),'offset','steps','frames'])||!Object.entries(fixed).every(([k,v])=>e[k]===v)||!sameArray(e.offset,[0,0])||
  !Array.isArray(e.steps)||e.steps.length!==16||!e.steps.every((s,i)=>exactKeys(s,['frame','flags','visible'])&&s.frame===i&&s.flags===32&&s.visible===true)||!Array.isArray(e.frames)||e.frames.length!==16)return false;
 if(!e.frames.every((f,i)=>{
  if(!exactKeys(f,['x','y','width','height','pixels'])||!sameArray([f.x,f.y,f.width,f.height],FRAME_DATA[i])||!Array.isArray(f.pixels)||f.pixels.length>f.width*f.height)return false;
  let previous=-1;
  return f.pixels.every(p=>{
   if(!Array.isArray(p)||p.length!==4||!p.every(Number.isInteger))return false;
   const [x,y,keep,color]=p,index=y*f.width+x;
   if(!uint(x,f.width-1)||!uint(y,f.height-1)||!uint(keep,30)||!uint(color,0x7fff)||index<=previous)return false;
   previous=index;return true;
  });
 })||e.frames.reduce((n,f)=>n+f.pixels.length,0)!==204254)return false;
 return exactKeys(s,['id','file','sha256','sample_rate','channels','sample_width','sample_frames'])&&s.id===237&&s.file==='0237.wav'&&s.sha256===SOURCE_PINS['data/effect/0237.wav']&&s.sample_rate===22050&&s.channels===2&&s.sample_width===2&&s.sample_frames===17640;
}
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function identity(b){return !!b&&!!b.actor&&typeof b.actor==='object'&&!!b.actor.pos&&[b.actor.pos.x,b.actor.pos.y].every(Number.isFinite)&&uint(b.entity,1023)&&uint(b.entry_generation)&&uint(b.type,255)&&uint(b.action,255)&&typeof b.dead==='boolean'&&uint(b.logicTick)}
const sameActor=(a,b)=>!!a&&identity(b)&&['actor','entity','entry_generation','type'].every(k=>a[k]===b[k]);
function currentEffect(b,c){
 const s=b.effects;
 return s===c.world.skill_effects&&exactKeys(s,['epoch','kind','entity','complete','effects','known_absent'])&&s.epoch===c.epoch&&s.kind===3&&s.entity===b.entity&&s.complete===true&&
  Array.isArray(s.effects)&&s.effects.length<=256&&s.effects.every(r=>exactKeys(r,['skill','effect'])&&uint(r.skill,255)&&uint(r.effect,255))&&
  Array.isArray(s.known_absent)&&s.known_absent.length<=256&&s.known_absent.every(x=>uint(x,255))&&
  new Set([...s.effects.map(r=>r.effect),...s.known_absent]).size===s.effects.length+s.known_absent.length&&s.effects.some(r=>r.skill===28&&r.effect===13);
}
function receipt(op,c){
 return !!op&&op.kind==='self_effect'&&op.skill===28&&op.level===3&&op.target==='self'&&op.status==='confirmed'&&op.raw_result===1&&op.epoch===c.epoch&&
  ['mp_observed','success_observed','effect_observed'].every(k=>op[k]===true)&&
  (op.prior_session===undefined||op.prior_session===false)&&!op.snapshot&&!op.history&&!['http','snapshot','history','prior_session','66'].includes(op.source)&&
  exactKeys(op.expected,['mp','cost','effect'])&&uint(op.expected.mp,65535)&&op.expected.mp>=70&&op.expected.cost===70&&op.expected.effect===13&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id);
}
class OwnerSpeedPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='owner-speed/',soundEnabled=false,volume=1}={}){
  this.pack=validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.current=null;this.soundStates=new Map();
  this.soundEnabled=soundEnabled===true;this.volume=1;this.setVolume(volume);this.destroyed=false;
  this.limitations=Object.freeze(['owner_type0_only','windows_audio_and_same_tick_phase_unverified',...(!this.pack?['invalid_asset_pack']:[])]);
 }
 reset(context){
  this.current=null;this._stopSounds();this.context=!this.destroyed&&validContext(context)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation,map:context.world.map,entity:context.world.player?.entity_id}:null;
  if(this.contextIdentity&&(!sameContext(this.seenContext,this.contextIdentity)||this.seenContext.map!==this.contextIdentity.map||this.seenContext.entity!==this.contextIdentity.entity)){
   this.seen.clear();this.seenContext={...this.contextIdentity};
  }
  const op=this.context?.world?.skill_operation;
  if(op?.kind==='self_effect'&&op.skill===28&&op.status!=='pending'&&typeof op.request_id==='string'&&this.seen.size<MAX_REQUESTS)this.seen.add(op.request_id);
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)||this.context.world.map!==this.contextIdentity.map||this.context.world.player?.entity_id!==this.contextIdentity.entity){this.reset(null);return false}return true;
 }
 _bound(b){return identity(b)&&b.entity===this.context.world.player?.entity_id&&b.entry_generation===this.context.epoch&&b.type===this.context.world.player?.type}
 observe(op,context,binding){
  if(!this._live()||!this.pack||context!==this.context||!receipt(op,context)||this.seen.has(op.request_id)||this.seen.size>=MAX_REQUESTS)return false;
  // Consume trusted terminals even if binding or current effect disappeared; no backfill.
  this.seen.add(op.request_id);
  if(!this._bound(binding)||binding.type!==0||!currentEffect(binding,context))return false;
  const time=this.now();if(!Number.isFinite(time))return false;
  this._expirePendingSounds(time);
  const actor={actor:binding.actor,entity:binding.entity,entry_generation:binding.entry_generation,type:binding.type};
  this.current={tick:0,actor,startPos:{...binding.actor.pos},poseCancelled:binding.dead||binding.action!==0,
   effects:Array.from({length:2},()=>({spec:this.pack.effect,step:0,timer:0,completed:false,removed:false}))};
  for(const effect of this.current.effects)this._playSound(this.current,time,effect);return true;
 }
 retainActor(binding){
  if(!this._live())return false;
  const valid=this._bound(binding);
  if(this.current&&(!valid||!sameActor(this.current.actor,binding)))this.current=null;
  for(const [sound,state] of this.soundStates)if(!valid||!sameActor(state.instance.actor,binding))this._releaseSound(sound,true);
  if(this.current&&(binding.dead||binding.action!==0||binding.actor.pos.x!==this.current.startPos.x||binding.actor.pos.y!==this.current.startPos.y))this.cancelPose();
  this._expirePendingSounds();return !!this.current;
 }
 step25ms(binding){
  if(!this.retainActor(binding))return false;
  const i=this.current;i.tick++;
  for(const e of i.effects){
   if(e.removed)continue;if(e.completed){e.removed=true;continue}
   if(++e.timer>=2){e.timer=0;if(++e.step>=15){e.step=0;e.completed=true}}
  }
  if(i.effects.every(e=>e.removed))this.current=null;
  return true;
 }
 casterPose(binding){
  if(binding!==undefined)this.retainActor(binding);
  if(!this._live()||!this.current||this.current.poseCancelled)return null;
  let elapsed=this.current.tick*25;
  for(let step=0;step<20;step++){const duration=this.pack.caster.step_ms[step];if(elapsed<duration)return {action:3,direction:0,step};elapsed-=duration}
  return null;
 }
 cancelPose(){if(this.current)this.current.poseCancelled=true}
 drawAfterBody(ctx,binding,camera){
  if(!this._live()||!this.current||!this._bound(binding)||!sameActor(this.current.actor,binding))return false;
  let drawn=false;
  // Each complete read/modify/write pass reads the preceding instance's destination.
  for(const e of this.current.effects)if(!e.removed)drawn=drawFrame(ctx,e.spec.frames[e.step],binding.actor.pos,camera)||drawn;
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
  return this.destroyed||state.context!==this.context||!sameContext(state.identity,this.context)||state.identity.map!==this.context?.world.map||
   state.identity.entity!==this.context?.world.player?.entity_id||(Number.isFinite(time)&&time-state.started>=800);
 }
 _expirePendingSounds(time=this.now()){
  for(const [sound,state] of this.soundStates)if(!state.playing&&this._soundExpired(state,time))this._releaseSound(sound,true);
 }
 _markPlaying(sound,state){
  if(this.soundStates.get(sound)!==state){this._releaseSound(sound,true);return}
  if(state.playing)return;
  if(this._soundExpired(state,this.now())){this._releaseSound(sound,true);return}state.playing=true;
 }
 _playSound(instance,time,effect){
  if(!this.soundEnabled)return;let sound;
  try{
   sound=this.audioFactory(this.baseUrl+this.pack.sound.file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,effect,started:time,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
OwnerSpeedPresentation.validPack=validPack;
root.OwnerSpeedPresentation=OwnerSpeedPresentation;
if(typeof module==='object'&&module.exports)module.exports=OwnerSpeedPresentation;
})(typeof window==='object'?window:globalThis);
