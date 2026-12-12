/* Original 1707 notifications and local WAV cues. No gameplay writes. */
(function(root){
'use strict';
const integer=(n,min,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(n)&&n>=min&&n<=max;
const soundPins={51:'e8c6cfa908deae75941a0a553ba47e954ec4a18f6f2d1402ac5fa2c31b888d08',159:'9300734c18f8120cb72f14bf7eb22eb0108dedd43c4418b94e0c94ecb58bf365'};
const fieldPins={
 16:'3df4589445a67a672ab9f30a6f0cd38790d0465b0ed19fb7d38d737ed617dcde',
 31:'63ea9e1813c1e3aa3fd9a48ecafbad2fbef991590719f6769e56768e0128062c',
 53:'38d89bb298013ab4f52f336fb7e961a3794b999af5c2f3f8ea2330e4602e66c6'
};
// Called before NPC projection. A folded panel or pending branch is not
// the 48c7d4 pathway. Only a displayed conversation can actually close.
function visibleDialog(world){
 const npc=root.npcUI,dialog=npc?.flow?.dialog,doc=root.document;
 return npc?.world===world&&dialog&&!npc.flow.pending&&!npc.flow.uncertain&&
  world.entities?.['5:'+dialog.npc]?.resource===dialog.resource&&
  doc?.getElementById('npc-panel')?.hidden===false&&doc.getElementById('npc-dialog')?.hidden===false;
}
class BattleFeedback {
 constructor(pack,{fieldPack=root.FIELD_AUDIO_ASSETS,audioFactory=url=>new Audio(url),onNotice=()=>{},now=()=>performance.now(),soundEnabled=false,volume=.5}={}){
  Object.assign(this,{pack,fieldPack,audioFactory,onNotice,now,soundEnabled,volume,context:null,identity:null,lastId:0,destroyed:false,sounds:new Map()});
 }
 reset(context){
  this.stop();
  const identity=context?{world:context.world,epoch:context.epoch,entry:context.entry_generation,stream:context.generation,map:context.world?.map,owner:context.world?.player?.entity_id}:null;
  if(!identity||!this.identity||identity.epoch!==this.identity.epoch||identity.entry!==this.identity.entry||identity.stream!==this.identity.stream)this.lastId=0;
  if(integer(context?.last_event_id,0))this.lastId=Math.max(this.lastId,context.last_event_id);
  this.dead=context?.world?.player?.status===1;
  this.deadPets=[0,1,2].map(slot=>{
   const pet=context?.world?.pets?.['0:'+slot];
   return pet?.status===1||pet?.variant===1?pet.generation:null;
  });
  this.context=context;this.identity=identity;
 }
 current(){const c=this.context,i=this.identity;return !this.destroyed&&!!c&&!!i&&c.world===i.world&&c.epoch===i.epoch&&c.entry_generation===i.entry&&c.generation===i.stream&&c.world?.map===i.map&&c.world?.player?.entity_id===i.owner}
 event(e){
  if(!this.current()||!['battle_feedback','pickup','entity_state','npc_session'].includes(e?.type)||
     e.epoch!==this.identity.epoch||!integer(e.id,1)||e.id<=this.lastId||
     (e.stream!==undefined&&e.stream!==this.identity.stream)||
     ((e.type==='battle_feedback'||e.entry_generation!==undefined)&&e.entry_generation!==this.identity.entry))return false;
  this.lastId=e.id; // Muted/unsupported notifications are consumed, never queued.
  if(e.type!=='battle_feedback'){
   const {world,owner}=this.identity;
   if(!integer(owner,0,8191))return false;
   if(e.type==='npc_session'){
    if(e.result!==null||e.state?.dialog!==null||e.state.pending!==null||e.state.uncertain!==false||!visibleDialog(world))return false;
    this.play(16);return true;
   }
   // 40e45b: RX87 self pickup. It is not proof of a bag or pet change.
   if(e.type==='pickup'){
    if(e.actor!=='3:'+owner||!integer(e.drop_id,0,65535))return false;
    this.play(31);return true;
   }
   if(!integer(e.status,0,255))return false;
   // 40dd35: owner pet 6E also produces an owner_pets projection before
   // entity_state. A missing or replaced active pet is not a death cue.
   if(e.key!=='3:'+owner){
    const slot=[0,1,2].find(n=>e.key===n+':'+owner),pet=world.pets?.['0:'+slot];
    if(slot===undefined||pet?.storage!==0||pet.slot!==slot||!integer(pet.generation,1)||
       pet.provenance!=='state'||pet.status!==e.status||pet.variant!==e.status)return false;
    const previous=this.deadPets[slot];
    this.deadPets[slot]=e.status===1?pet.generation:null;
    if(e.status===1&&previous!==pet.generation)this.play(53);
    return true;
   }
   // 40ddd5: owner 6E status 1. Never infer death from HP or damage.
   const wasDead=this.dead;this.dead=e.status===1;
   if(this.dead&&!wasDead)this.play(53);
   return true;
  }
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
  const field=Object.hasOwn(fieldPins,id),pack=field?this.fieldPack:this.pack;
  if(field?pack?.profile!=='original1707-field-audio-v1':!Object.hasOwn(soundPins,id))return;
  const asset=pack?.sounds?.[id];
  if(!this.soundEnabled||!this.current()||asset?.id!==id||asset.sha256!==(field?fieldPins:soundPins)[id]||asset.file!==String(id).padStart(4,'0')+'.wav')return;
  // Browser resource bound, not an inferred native mixer limit.
  if(this.sounds.size>=16)this.release(this.sounds.keys().next().value,true);
  let sound;
  try{
   sound=this.audioFactory((field?'field-audio/':'drop-notice/')+asset.file);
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
