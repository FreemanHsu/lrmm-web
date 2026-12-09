/* Owner10/lv1 original target layers and type0 owner action3. T958.
 * Presentation only: trusted live receipts, explicit 25ms phases, no state writes. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const {uint,sameArray,exactKeys,cell,direction,drawFrame}=Low.helpers;
const PROFILE='owner10lv1-ef060-random061-063-v1',MAX_REQUESTS=256;
const EVIDENCE='21a73b41114fb638a6d7a445453e748623746c0bdd0b6376bd5ca794300ac4bb';
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/spl190.sct":"96a49baede8beb63be9059017ac9af45e883cca6be314ce35bbca65da3d54972","data/script/spl200.sct":"403b27f6fdc98ade8f67f7dfed13ca90dd95f50fd7c504f8029894d3b9ff049d","data/script/spl201.sct":"0d2b17da2363448f7c4d1c75eef33066d8d644ff55fe2465f83526f626c4226e","data/script/spl202.sct":"101535db90d1486c1bb0cf98bce20779cd048483c29653afad32e84bbb2fac61","data/sprite/ef060.an":"e5a660e06329d6982ed09363c9f2f506ce546db9f6122bb69df6c942b1b54d4d","data/sprite/ef060.ina":"6451ef55cf2a86b1442ea10306c200b3fdb2ead83a9f9ecf35fea74f1f7d7ec2","data/sprite/ef061.an":"55b1a9b4265133a776c40d5c978b5285652a91378e43d834f891d0dd2318a40e","data/sprite/ef061.ina":"d6fc401aa5014070268eb9230ed5ee7bda28e067bef9b1dd8fbc1f06924e12bb","data/sprite/ef062.an":"2de32dfcf8c60e0dfd20960905fb1462dd1d5c402c5157486feeb5a7b0e547ca","data/sprite/ef062.ina":"31c06f37431df845b4a3f4ba075e9ff94d7074021942cd7a31f0b32ad2e27c8e","data/sprite/ef063.an":"0e62c6cea7d69487b588105b2c4631553876b1fdd67cbf4af563cc1bb6c328e2","data/sprite/ef063.ina":"8609c468c01aaf7198522d61eacce03022e8e3e59ea0329412dd2c21b6ee82b2","data/effect/0098.wav":"9dc14bd9771359003a3ecc8281b5afff7be075f202e81a43c90ff9f768b610bd","data/sprite/hg000.ina":"74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a"};
const EFFECT_DATA={"ef060":{"frames":[[-29,-128,63,32],[-36,-134,73,43],[-46,-141,92,59],[-52,-145,108,65],[-57,-148,115,70],[-61,-150,118,74],[-45,-145,101,71],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64],[-45,-145,101,64]],"steps":[[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[13,32],[13,32],[14,32],[14,32],[15,32],[15,32],[16,32],[16,32],[17,32],[17,32],[18,32],[18,32],[19,32],[19,32],[20,32],[20,32],[21,32],[21,32],[22,32],[22,32],[23,32],[23,32]]},"ef061":{"frames":[[-32,-121,18,18],[-32,-121,42,18],[-32,-121,66,18],[-56,-146,114,69],[-71,-156,141,100],[-33,-121,89,112],[-45,-121,107,118],[-55,-121,114,118],[-63,-121,126,143],[-68,-121,125,134],[-47,-121,109,111],[-54,-121,88,105],[-32,-121,66,18]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]},"ef062":{"frames":[[-32,-121,18,18],[-32,-121,42,18],[-32,-121,72,18],[-56,-146,114,71],[-71,-156,141,103],[-32,-121,88,112],[-45,-121,107,118],[-54,-121,118,127],[-58,-121,122,155],[-60,-121,131,145],[-50,-121,124,124],[-55,-121,89,119],[-32,-121,66,18]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]},"ef063":{"frames":[[-32,-121,18,18],[-32,-121,42,18],[-32,-121,66,18],[-56,-146,114,72],[-71,-156,141,102],[-33,-121,89,112],[-45,-121,107,118],[-57,-121,125,125],[-61,-121,132,154],[-59,-121,123,157],[-55,-121,120,130],[-57,-121,91,120],[-32,-121,66,18]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]}};

const EFFECT_FIELDS=['resource','script','format','active','trigger','attach','pass','action','direction','offset','posture','motion','ticks_per_step','completion_step','creation_sound','steps','frames'];
const EFFECT_SPECS={ef060:['spl190','marked_rgb565',47,98],ef061:['spl200','marked_rgb565',47,98],ef062:['spl201','marked_rgb565',47,98],ef063:['spl202','marked_rgb565',47,98]};
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||pack.evidence_sha256!==EVIDENCE||
  !exactKeys(pack.source_sha256,Object.keys(SOURCE_PINS))||!Object.keys(SOURCE_PINS).every(k=>pack.source_sha256[k]===SOURCE_PINS[k])||
  pack.base!=='ef060'||!sameArray(pack.random_extras,['ef061','ef062','ef063'])||
  !exactKeys(pack.effects,Object.keys(EFFECT_SPECS))||!exactKeys(pack.caster,['type','action','step_ms'])||pack.caster.type!==0||pack.caster.action!==3||!sameArray(pack.caster.step_ms,Array.from({length:20},(_,i)=>i%2?25:50))||!exactKeys(pack.sounds,['98']))return false;
 for(const [key,[script,format,completion,sound]] of Object.entries(EFFECT_SPECS)){
  const e=pack.effects[key],data=EFFECT_DATA[key];
  if(!exactKeys(e,EFFECT_FIELDS)||e.resource!==key||e.script!==script||e.format!==format||e.active!==1||e.trigger!==1||e.attach!==2||e.pass!==1||
   e.action!==0||e.direction!==0||e.posture!==1||e.motion!==0||e.ticks_per_step!==2||e.completion_step!==completion||e.creation_sound!==sound||
   !sameArray(e.offset,[0,0])||!Array.isArray(e.steps)||e.steps.length!==data.steps.length||!Array.isArray(e.frames)||e.frames.length!==data.frames.length)return false;
  if(!e.steps.every((s,i)=>exactKeys(s,['frame','flags','visible'])&&s.frame===data.steps[i][0]&&s.flags===data.steps[i][1]&&s.visible===((s.flags&0xf0)>0x10)))return false;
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
 return Object.entries({98:[2,37703]}).every(([id,[channels,frames]])=>{
  const s=pack.sounds[id],file=String(id).padStart(4,'0')+'.wav';
  return exactKeys(s,['id','file','sha256','sample_rate','channels','sample_width','sample_frames'])&&s.id===Number(id)&&s.file===file&&s.sha256===SOURCE_PINS['data/effect/'+file]&&s.sample_rate===22050&&s.channels===channels&&s.sample_width===2&&s.sample_frames===frames;
 });
}
function identity(b){
 return !!b&&typeof b.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(b.key)&&Number(b.key.slice(2))<=1023&&
  uint(b.resource,65535)&&b.resource>0&&uint(b.entry_generation)&&b.entry_generation>0&&
  !!b.actor&&typeof b.actor==='object'&&!!b.actor.pos&&[b.actor.pos.x,b.actor.pos.y].every(Number.isFinite)&&cell(b.ownerCell)&&cell(b.targetCell)&&uint(b.targetDirection,7)&&typeof b.dead==='boolean';
}
const sameTarget=(t,b)=>!!t&&identity(b)&&t.actor===b.actor&&['key','resource','entry_generation'].every(k=>t[k]===b[k]);
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function receipt(op,c){
 return !!op&&op.kind==='owner_bind'&&op.skill===10&&op.level===1&&op.status==='confirmed'&&op.raw_result===1&&
  op.epoch===c.epoch&&op.mp_observed===true&&op.success_observed===true&&
  !op.prior_session&&!op.snapshot&&!op.history&&!['http','snapshot','history','prior_session'].includes(op.source)&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id);
}
class OwnerBindPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='owner-bind/',soundEnabled=false,volume=1,random15=()=>Math.floor(Math.random()*32768)}={}){
  this.pack=validPack(pack)?pack:null;this.random15=random15;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.current=null;this.soundStates=new Map();
  this.soundEnabled=soundEnabled===true;this.volume=1;this.setVolume(volume);this.destroyed=false;
  Object.defineProperty(this,'limitations',{value:Object.freeze(['target_action2_and_species_audio_unimplemented','owner_type0_only','windows_audio_and_same_tick_phase_unverified','visual_crt_mod3_only_original_seed_sequence_unreproduced',...(!this.pack?['invalid_asset_pack']:[])]),enumerable:true});
 }
 reset(context){
  this.current=null;this._stopSounds();this.context=!this.destroyed&&validContext(context)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation,map:context.world.map}:null;
  if(this.contextIdentity&&(!sameContext(this.seenContext,this.contextIdentity)||this.seenContext.map!==this.contextIdentity.map)){
   this.seen.clear();this.seenContext={...this.contextIdentity};
  }
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)||this.context.world.map!==this.contextIdentity.map){this.reset(null);return false}return true;
 }
 observe(op,context,binding){
  if(!this._live()||!this.pack||context!==this.context||!receipt(op,context))return false;
  if(this.seen.has(op.request_id)||this.seen.size>=MAX_REQUESTS)return false;
  // A live receipt without a current target cannot be backfilled on a later snapshot.
  this.seen.add(op.request_id);
  if(!identity(binding)||!op.target||!['key','resource','entry_generation'].every(k=>op.target[k]===binding[k]))return false;
  const time=this.now();if(!Number.isFinite(time))return false;
  // CRT returns 0..32767 before modulo 3. This local cosmetic source never reads
  // server result tails or shares game randomness; draw/history cannot redraw it.
  let randomValue;try{randomValue=this.random15()}catch(_){return false}
  if(!uint(randomValue,32767))return false;
  const selectedExtra=this.pack.random_extras[randomValue%3];
  this._expirePendingSounds(time);
  this.current={tick:0,selectedExtra,poseCancelled:false,target:{key:binding.key,resource:binding.resource,entry_generation:binding.entry_generation,actor:binding.actor},
   direction:direction(binding.ownerCell,binding.targetCell),effects:[this.pack.base,selectedExtra].map(key=>({spec:this.pack.effects[key],step:0,timer:0,completed:false,removed:false}))};
  // Two original creation requests, including the initially hidden extra.
  for(const effect of this.current.effects)this._playSound(this.current,time,effect);return true;
 }
 retainTarget(binding){
  if(!this._live())return false;
  if(this.current&&!sameTarget(this.current.target,binding))this.current=null;
  for(const [sound,state] of this.soundStates)if(!sameTarget(state.instance.target,binding))this._releaseSound(sound,true);
  this._expirePendingSounds();return !!this.current;
 }
 step25ms(binding){
  if(!this.retainTarget(binding))return false;
  const i=this.current;i.tick++;
  for(const e of i.effects){
   if(e.removed)continue;if(e.completed){e.removed=true;continue}
   if(++e.timer>=e.spec.ticks_per_step){e.timer=0;if(++e.step>=e.spec.completion_step){e.step=0;e.completed=true}}
  }
  this._expirePendingSounds();
  if(i.effects.every(e=>e.removed))this.current=null;
  return true;
 }
 casterPose(){
  if(!this._live()||!this.current||this.current.poseCancelled||this.context.world.player?.type!==0)return null;
  let elapsed=this.current.tick*25;
  for(let step=0;step<20;step++){const duration=this.pack.caster.step_ms[step];if(elapsed<duration)return {action:3,direction:this.current.direction,step};elapsed-=duration}
  return null;
 }
 pose(){return this.casterPose()}
 cancelPose(){if(this.current)this.current.poseCancelled=true}
 drawTarget(ctx,binding,camera){
  if(!this._live()||!this.current||!sameTarget(this.current.target,binding))return false;
  let drawn=false;
  // Pass1 in this target's Y queue immediately after its body; no time advances.
  for(const e of this.current.effects){const step=e.spec.steps[e.step];if(!e.removed&&step.visible)drawn=drawFrame(ctx,e.spec.frames[step.frame],binding.actor.pos,camera)||drawn}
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
   state.effect.completed||(Number.isFinite(time)&&time-state.started>=2350);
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
   sound=this.audioFactory(this.baseUrl+this.pack.sounds['98'].file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,effect,started:time,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
OwnerBindPresentation.validPack=validPack;
root.OwnerBindPresentation=OwnerBindPresentation;
if(typeof module==='object'&&module.exports)module.exports=OwnerBindPresentation;
})(typeof window==='object'?window:globalThis);
