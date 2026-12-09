/* Owner9/lv1 original target layers and type0 owner action3. T956.
 * Presentation only: trusted live receipts, explicit 25ms phases, no state writes. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const {uint,sameArray,exactKeys,cell,direction,drawFrame}=Low.helpers;
const PROFILE='owner9lv1-ef090-ef091-v1',MAX_REQUESTS=256;
const EVIDENCE='9453fd5581db2e2af3b74ae6442168a0e1721d6e96b9223bb089bed47a1f7cad';
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/spl180.sct":"187be6c3260cccc44a1c6eba54ea32449156771746158f861f59a54e8c326da4","data/script/spl185.sct":"eb53bfd7c5e82f44058930c7b201def6915b34615cfc9909cea503276f972ef5","data/sprite/ef090.an":"63a2b7fa1f88fc7a78d3a9682d34b9a389da486a634c5d5f69220b3a7ac3e419","data/sprite/ef090.ina":"b143b0d3bb4d3e42dc004bf06ecd97ad7f0cd6feb74a30ffc55cf4c229793045","data/sprite/ef091.an":"9f1e82871cc84e5ba200a5a19e23b3f05fcd5c09af1125b8f001a513e28cd4ab","data/sprite/ef091.ina":"ca7b4c0472570a8c69d462b8b2f7f3e2e99e92e63578724c177ca351617247a9","data/effect/0097.wav":"b0c83fe7e3b7a503e42f72a0f3943adffc0cfc8ecc972fa82efb960acfda81f2"};
const EFFECT_DATA={"ef090":{"frames":[[-15,-5,28,10],[-18,-6,33,12],[-22,-7,39,13],[-25,-9,44,16],[-26,-9,48,17],[-27,-11,52,20],[-32,-12,62,24],[-34,-13,68,26],[-38,-14,76,30],[-48,-16,92,35],[-56,-16,105,37],[-32,-10,64,24],[-35,-11,72,26],[-36,-12,77,30],[-40,-13,86,33],[-45,-14,97,34],[-29,-11,59,23],[-34,-12,68,27],[-38,-13,77,28],[-43,-16,86,33],[-48,-18,95,36]],"steps":[[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[13,32],[13,32],[14,32],[14,32],[15,32],[15,32],[16,32],[16,32],[17,32],[17,32],[18,32],[18,32],[19,32],[19,32],[20,32],[20,32]]},"ef091":{"frames":[[-15,-23,27,24],[-38,-64,73,44],[-45,-111,87,69],[-44,-147,73,69],[-56,-156,52,41],[-61,-165,82,84],[-49,-157,94,73],[-7,-128,68,55],[-22,-114,93,61],[-17,-127,78,73],[-45,-120,100,56],[-50,-101,100,67],[-44,-75,81,76],[-22,-36,43,42]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[13,32],[13,32]]}};

const EFFECT_FIELDS=['resource','script','format','active','trigger','attach','pass','action','direction','offset','posture','motion','ticks_per_step','completion_step','creation_sound','steps','frames'];
const EFFECT_SPECS={ef090:['spl180','marked_rgb565',41,97],ef091:['spl185','marked_rgb565',37,0]};
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||pack.evidence_sha256!==EVIDENCE||
  !exactKeys(pack.source_sha256,Object.keys(SOURCE_PINS))||!Object.keys(SOURCE_PINS).every(k=>pack.source_sha256[k]===SOURCE_PINS[k])||
  !exactKeys(pack.effects,Object.keys(EFFECT_SPECS))||!exactKeys(pack.caster,['type','action','step_ms'])||pack.caster.type!==0||pack.caster.action!==3||!sameArray(pack.caster.step_ms,Array.from({length:20},(_,i)=>i%2?25:50))||!exactKeys(pack.sounds,['97']))return false;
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
 return Object.entries({97:[2,52754]}).every(([id,[channels,frames]])=>{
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
 return !!op&&op.kind==='owner_weaken'&&op.skill===9&&op.level===1&&op.status==='confirmed'&&op.raw_result===1&&
  op.epoch===c.epoch&&op.mp_observed===true&&op.success_observed===true&&
  !op.prior_session&&!op.snapshot&&!op.history&&!['http','snapshot','history','prior_session'].includes(op.source)&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id);
}
class OwnerWeakenPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='owner-weaken/',soundEnabled=false,volume=1}={}){
  this.pack=validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.current=null;this.soundStates=new Map();
  this.soundEnabled=soundEnabled===true;this.volume=1;this.setVolume(volume);this.destroyed=false;
  Object.defineProperty(this,'limitations',{value:Object.freeze(['target_action2_and_species_audio_unimplemented','owner_type0_only','windows_audio_and_same_tick_phase_unverified',...(!this.pack?['invalid_asset_pack']:[])]),enumerable:true});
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
  this._expirePendingSounds(time);
  this.current={tick:0,poseCancelled:false,target:{key:binding.key,resource:binding.resource,entry_generation:binding.entry_generation,actor:binding.actor},
   direction:direction(binding.ownerCell,binding.targetCell),effects:['ef090','ef091'].map(key=>({spec:this.pack.effects[key],step:0,timer:0,completed:false,removed:false}))};
  this._playSound(this.current,time);return true;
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
   state.instance.effects[0].completed||(Number.isFinite(time)&&time-state.started>=2050);
 }
 _expirePendingSounds(time=this.now()){
  for(const [sound,state] of this.soundStates)if(!state.playing&&this._soundExpired(state,time))this._releaseSound(sound,true);
 }
 _markPlaying(sound,state){
  if(this.soundStates.get(sound)!==state){this._releaseSound(sound,true);return}
  if(state.playing)return;
  if(this._soundExpired(state,this.now())){this._releaseSound(sound,true);return}state.playing=true;
 }
 _playSound(instance,time){
  if(!this.soundEnabled)return;let sound;
  try{
   sound=this.audioFactory(this.baseUrl+this.pack.sounds['97'].file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,started:time,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
OwnerWeakenPresentation.validPack=validPack;
root.OwnerWeakenPresentation=OwnerWeakenPresentation;
if(typeof module==='object'&&module.exports)module.exports=OwnerWeakenPresentation;
})(typeof window==='object'?window:globalThis);
