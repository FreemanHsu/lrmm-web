/* Original1707 RX92 notice and RX5F sound selection. No gameplay writes. */
(function(root){
'use strict';
const integer=(n,min,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(n)&&n>=min&&n<=max;
const soundPins={51:'e8c6cfa908deae75941a0a553ba47e954ec4a18f6f2d1402ac5fa2c31b888d08',159:'9300734c18f8120cb72f14bf7eb22eb0108dedd43c4418b94e0c94ecb58bf365'};
class BattleFeedback {
 constructor(pack,{audioFactory=url=>new Audio(url),onNotice=()=>{},now=()=>performance.now(),soundEnabled=false,volume=.5}={}){
  Object.assign(this,{pack,audioFactory,onNotice,now,soundEnabled,volume,context:null,identity:null,lastId:0,destroyed:false,sounds:new Map()});
 }
 reset(context){
  this.stop();
  const identity=context?{world:context.world,epoch:context.epoch,entry:context.entry_generation,stream:context.generation,map:context.world?.map}:null;
  if(!identity||!this.identity||identity.epoch!==this.identity.epoch||identity.entry!==this.identity.entry||identity.stream!==this.identity.stream)this.lastId=0;
  this.context=context;this.identity=identity;
 }
 current(){const c=this.context,i=this.identity;return !this.destroyed&&!!c&&!!i&&c.world===i.world&&c.epoch===i.epoch&&c.entry_generation===i.entry&&c.generation===i.stream&&c.world?.map===i.map}
 event(e){
  if(!this.current()||e?.type!=='battle_feedback'||e.epoch!==this.identity.epoch||e.entry_generation!==this.identity.entry||!integer(e.id,1)||e.id<=this.lastId)return false;
  this.lastId=e.id; // Muted/unsupported notifications are consumed, never queued.
  const f=e.feedback;
  if(f?.kind==='pet_level_limit'){
   if(!integer(f.active_slot,0,2)||!integer(f.generation,1)||!integer(f.resource,0)||typeof f.name!=='string')return false;
   const pet=this.context.world.pets?.[`0:${f.active_slot}`];
   if(!pet||pet.storage!==0||pet.slot!==f.active_slot||pet.generation!==f.generation||pet.resource!==f.resource||pet.name!==f.name)return false;
   // Adapted wording; the original localized message resource is not decoded.
   this.onNotice(`宠物「${f.name}」已达到当前等级上限。`);return true;
  }
  if(f?.kind!=='drop_sound'||!integer(f.item_result,0,255)||!integer(f.core_result,0,255))return false;
  if(f.item_result===1)this.play(159);
  if(f.core_result===1)this.play(51);
  return true;
 }
 setSoundEnabled(enabled){this.soundEnabled=enabled===true;if(!this.soundEnabled)this.stop()}
 setVolume(value){if(!Number.isFinite(value))return;this.volume=Math.max(0,Math.min(1,value));for(const sound of this.sounds.keys())try{sound.volume=this.volume}catch(_){}}
 release(sound,stop){
  const state=this.sounds.get(sound);if(state)clearTimeout(state.timer);this.sounds.delete(sound);
  try{sound.onplaying=null;sound.onended=null;sound.onerror=null;if(stop){sound.pause();sound.currentTime=0}}catch(_){}
 }
 stop(){for(const sound of [...this.sounds.keys()])this.release(sound,true)}
 play(id){
  const asset=this.pack?.sounds?.[id];
  if(!this.soundEnabled||!this.current()||asset?.id!==id||asset.sha256!==soundPins[id]||asset.file!==String(id).padStart(4,'0')+'.wav')return;
  // Browser resource bound, not an inferred native mixer limit.
  if(this.sounds.size>=16)this.release(this.sounds.keys().next().value,true);
  let sound;
  try{
   sound=this.audioFactory('drop-notice/'+asset.file);
   const state={context:this.context,identity:this.identity,started:this.now(),playing:false,timer:null};
   this.sounds.set(sound,state);sound.volume=this.volume;sound.loop=false;
   const playing=()=>{
    if(this.sounds.get(sound)!==state||!this.current()||!this.soundEnabled||this.context!==state.context||this.identity!==state.identity||(!state.playing&&this.now()-state.started>2000)){this.release(sound,true);return}
    state.playing=true;clearTimeout(state.timer);
   };
   // Cancel delayed autoplay; natural playback keeps the complete original WAV.
   state.timer=setTimeout(()=>{if(!state.playing)this.release(sound,true)},2000);
   sound.onplaying=playing;sound.onended=()=>this.release(sound,false);sound.onerror=()=>this.release(sound,true);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(playing,()=>this.release(sound,true));
  }catch(_){if(sound)this.release(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null)}
}
root.BattleFeedback=BattleFeedback;
if(typeof module==='object'&&module.exports)module.exports=BattleFeedback;
})(typeof window==='object'?window:globalThis);
