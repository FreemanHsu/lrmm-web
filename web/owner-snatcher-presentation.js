/* Owner5/lv7 original single target layer and type0 owner action3. T997.
 * Presentation only: trusted live receipts, explicit 25ms phases, no state writes. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const {uint,sameArray,exactKeys,cell,direction,drawFrame}=Low.helpers;
const PROFILE='owner5lv7-spl146-ef230-v1',MAX_REQUESTS=256;
const EVIDENCE='db799a65d9f059417507e72106c9cd5a6e6832817c021f31b6770e2bc140853d';
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/spl146.sct":"debdb56af9ef48175b691fe3bfcb16b18a9fa7c8594f79e76f12b3109290c1d8","data/sprite/ef230.an":"bb68bec12feee99eccf39b926d86d91e3ffc4b0b60d7428d9eb19221490dea45","data/sprite/ef230.ina":"1078a6e5178bc9f5d7f6df702efd2661c53e5e397c7e351bd8963f515459a767","data/effect/0094.wav":"930f155b6ef021cc50425eabfebc42478397c0c68c3716c63246b17b4b976a93","data/sprite/hg000.ina":"74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a"};
const EFFECT_DATA={"ef230":{"frames":[[-30,-157,104,83],[-25,-150,116,88],[-8,-147,97,109],[-6,-146,105,101],[-1,-146,96,88],[-1,-147,104,89],[-33,-140,120,137],[-51,-134,144,157],[-68,-138,154,163],[-41,-135,134,122],[-6,-142,94,108],[-7,-139,102,106],[-6,-142,94,110],[-8,-136,102,104],[-6,-141,93,109],[-7,-138,102,105],[-5,-143,94,110],[-8,-138,103,104],[-6,-141,93,107]],"steps":[[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[13,32],[13,32],[14,32],[14,32],[15,32],[15,32],[16,32],[16,32],[17,32],[17,32],[18,32],[18,32]]}};

const EFFECT_FIELDS=['resource','script','format','active','trigger','attach','pass','action','direction','offset','posture','motion','ticks_per_step','completion_step','creation_sound','steps','frames'];
const EFFECT_SPECS={ef230:['spl146','marked_rgb565',37,94]};
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||pack.evidence_sha256!==EVIDENCE||
  !exactKeys(pack.source_sha256,Object.keys(SOURCE_PINS))||!Object.keys(SOURCE_PINS).every(k=>pack.source_sha256[k]===SOURCE_PINS[k])||
  pack.base!=='ef230'||
  !exactKeys(pack.effects,Object.keys(EFFECT_SPECS))||!exactKeys(pack.caster,['type','action','step_ms'])||pack.caster.type!==0||pack.caster.action!==3||!sameArray(pack.caster.step_ms,Array.from({length:20},(_,i)=>i%2?25:50))||!exactKeys(pack.sounds,['94']))return false;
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
 return Object.entries({94:[2,40435]}).every(([id,[channels,frames]])=>{
  const s=pack.sounds[id],file=String(id).padStart(4,'0')+'.wav';
  return exactKeys(s,['id','file','sha256','sample_rate','channels','sample_width','sample_frames'])&&s.id===Number(id)&&s.file===file&&s.sha256===SOURCE_PINS['data/effect/'+file]&&s.sample_rate===22050&&s.channels===channels&&s.sample_width===2&&s.sample_frames===frames;
 });
}
function identity(b){
 return !!b&&typeof b.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(b.key)&&Number(b.key.slice(2))<=1023&&
  uint(b.resource,65535)&&b.resource>0&&uint(b.entry_generation)&&b.entry_generation>0&&
  !!b.actor&&typeof b.actor==='object'&&!!b.actor.pos&&[b.actor.pos.x,b.actor.pos.y].every(Number.isFinite)&&cell(b.ownerCell)&&cell(b.targetCell)&&uint(b.logicTick)&&uint(b.targetDirection,7)&&typeof b.dead==='boolean';
}
const sameTarget=(t,b)=>!!t&&identity(b)&&t.actor===b.actor&&['key','resource','entry_generation'].every(k=>t[k]===b[k]);
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function receipt(op,c){
 return !!op&&op.kind==='owner_snatcher'&&op.skill===5&&op.level===7&&op.status==='confirmed'&&op.raw_result===1&&
  op.epoch===c.epoch&&op.mp_observed===true&&op.success_observed===true&&op.hp_observed===true&&
  !op.prior_session&&!op.snapshot&&!op.history&&!['http','snapshot','history','prior_session'].includes(op.source)&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id);
}
class OwnerSnatcherPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='owner-snatcher/',soundEnabled=false,volume=1}={}){
  this.pack=validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.current=null;this.soundStates=new Map();
  this.soundEnabled=soundEnabled===true;this.volume=1;this.setVolume(volume);this.destroyed=false;
  Object.defineProperty(this,'limitations',{value:Object.freeze(['target_action2_and_species_audio_unimplemented','owner_type0_only','windows_audio_and_same_tick_phase_unverified','logic_tick_jumps_do_not_catch_up',...(!this.pack?['invalid_asset_pack']:[])]),enumerable:true});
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
  if(!this._live()||context!==this.context||!receipt(op,context))return false;
  if(this.seen.has(op.request_id)||this.seen.size>=MAX_REQUESTS)return false;
  // A live receipt without a current target cannot be backfilled on a later snapshot.
  this.seen.add(op.request_id);
  if(!this.pack||context.world.player?.type!==0||!identity(binding)||!op.target||!['key','resource','entry_generation'].every(k=>op.target[k]===binding[k]))return false;
  const time=this.now();if(!Number.isFinite(time))return false;
  this._expirePendingSounds(time);
  this.current={tick:0,lastLogicTick:binding.logicTick,caster:context.world.player,poseCancelled:false,target:{key:binding.key,resource:binding.resource,entry_generation:binding.entry_generation,actor:binding.actor},
   direction:direction(binding.ownerCell,binding.targetCell),effects:[this.pack.base].map(key=>({spec:this.pack.effects[key],step:0,timer:0,completed:false,removed:false}))};
  // One original slot creation; no owner-return particle or HP-based intensity.
  for(const effect of this.current.effects)this._playSound(this.current,time,effect);return true;
 }
 retainTarget(binding){
  if(!this._live())return false;
  if(this.current&&!sameTarget(this.current.target,binding))this.current=null;
  for(const [sound,state] of this.soundStates)if(!sameTarget(state.instance.target,binding))this._releaseSound(sound,true);
  this._expirePendingSounds();return !!this.current;
 }
 advance(binding){
  if(!this.retainTarget(binding))return false;
  const i=this.current;
  if(binding.logicTick<=i.lastLogicTick)return false;
  i.lastLogicTick=binding.logicTick;i.tick++;
  for(const e of i.effects){
   if(e.removed)continue;if(e.completed){e.removed=true;continue}
   if(++e.timer>=e.spec.ticks_per_step){e.timer=0;if(++e.step>=e.spec.completion_step){e.step=0;e.completed=true}}
  }
  this._expirePendingSounds();
  if(i.effects.every(e=>e.removed))this.current=null;
  return true;
 }
 step25ms(binding){return this.advance(binding)}
 targetPose(){return null}
 casterPose(){
  if(!this._live()||!this.current||this.current.poseCancelled||this.context.world.player?.type!==0||this.current.caster!==this.context.world.player)return null;
  let elapsed=this.current.tick*25;
  for(let step=0;step<20;step++){const duration=this.pack.caster.step_ms[step];if(elapsed<duration)return {action:3,direction:this.current.direction,step};elapsed-=duration}
  return null;
 }
 pose(){return this.casterPose()}
 cancelPose(){if(this.current)this.current.poseCancelled=true}
 drawTarget(ctx,binding,camera){
  if(!this.retainTarget(binding))return false;
  let drawn=false;
  // Pass1 in this target's Y queue immediately after its body; no time advances.
  for(const e of this.current.effects){const step=e.spec.steps[e.step];if(!e.removed&&step.visible)drawn=drawFrame(ctx,e.spec.frames[step.frame],binding.actor.pos,camera)||drawn}
  return drawn;
 }
 drawTargetAfterBody(ctx,binding,camera){return this.drawTarget(ctx,binding,camera)}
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
   state.effect.completed||(Number.isFinite(time)&&time-state.started>=1850);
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
   sound=this.audioFactory(this.baseUrl+this.pack.sounds['94'].file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,effect,started:time,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
OwnerSnatcherPresentation.validPack=validPack;
root.OwnerSnatcherPresentation=OwnerSnatcherPresentation;
if(typeof module==='object'&&module.exports)module.exports=OwnerSnatcherPresentation;
})(typeof window==='object'?window:globalThis);
