/* Fixed self-heal presentation only. No gameplay state, requests, or alpha art. */
(function(root){
'use strict';
const PROFILE='selfheal6-ef140-rgb565-v1',MAX_REQUESTS=256;
function validPack(pack){
 if(!pack||pack.profile!==PROFILE||pack.schema_version!==1||pack.tick_ms!==25||pack.ticks_per_step!==2||pack.completion_step!==41||pack.cleanup_next_tick!==true)return false;
 if(!Array.isArray(pack.steps)||pack.steps.length!==42||pack.steps.some((v,i)=>v!==Math.floor(i/2)))return false;
 if(!Array.isArray(pack.offset)||pack.offset.length!==2||pack.offset.some(v=>v!==0))return false;
 const actor=pack.actor,sound=pack.sound;
 if(!actor||actor.type!==0||actor.action!==3||actor.direction!==0||!Array.isArray(actor.step_ms)||actor.step_ms.length!==20||actor.step_ms.some((v,i)=>v!==(i%2?25:50)))return false;
 if(!sound||sound.id!==95||sound.url!=='0095.wav'||sound.sample_rate!==22050||sound.sample_frames!==49376||sound.channels!==2||sound.sample_width!==2)return false;
 return Array.isArray(pack.frames)&&pack.frames.length===21&&pack.frames.every(frame=>{
  if(!frame||![frame.x,frame.y,frame.width,frame.height].every(Number.isInteger)||frame.width<1||frame.height<1||!Array.isArray(frame.pixels))return false;
  return frame.pixels.every(pixel=>{
   if(!Array.isArray(pixel)||pixel.length!==4||!pixel.every(Number.isInteger))return false;
   const [x,y,keep,color]=pixel;
   if(x<0||x>=frame.width||y<0||y>=frame.height||keep<0||keep>30||color<0||color>0x7fff)return false;
   const background=Math.floor(31*keep/30);
   return ((color>>10)&31)+background<=31&&((color>>5)&31)+background<=31&&(color&31)+background<=31;
  });
 });
}
function blend(source,keep,destination){
 const r=((source>>10)&31)+Math.floor(((destination>>11)&31)*keep/30);
 const g=((source>>5)&31)+Math.floor(((destination>>6)&31)*keep/30);
 const b=(source&31)+Math.floor((destination&31)*keep/30);
 return (r<<11)|(g<<6)|b;
}
class SelfHealPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='selfheal/'}={}){
  this.pack=validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;
  this.baseUrl=baseUrl;this.context=null;this.seen=new Set();this.current=null;
  this.sounds=new Set();this.soundStates=new Map();this.soundEnabled=false;this.volume=1;this.destroyed=false;
 }
 reset(context){
  this.current=null;this._stopSounds();
  if(this.context!==context)this.seen.clear();
  this.context=this.destroyed?null:context;
 }
 observe(operation,context){
  if(this.destroyed||!this.pack||context==null||context!==this.context||!operation||operation.kind!=='self_heal'||operation.skill!==6||operation.level!==5||operation.status!=='confirmed'||operation.prior_session)return false;
  return this._startVisual(operation.request_id,context);
 }
 _startVisual(id,context){
  if(this.destroyed||!this.pack||context==null||context!==this.context)return false;
  if(typeof id!=='string'||!id.trim()||this.seen.has(id)||this.seen.size>=MAX_REQUESTS)return false;
  const started=this.now();if(!Number.isFinite(started))return false;
  this._expirePendingSounds(started);
  this.seen.add(id);this.current={started,tick:0,type:context.world?.player?.type,poseCancelled:false};this._playSound(this.current);return true;
 }
 _tick(){
  this._expirePendingSounds();
  const instance=this.current;if(!instance)return null;
  const time=this.now();
  if(Number.isFinite(time))instance.tick=Math.max(instance.tick,Math.floor(Math.max(0,time-instance.started)/25));
  if(instance.tick>=83){this.current=null;return null}
  return instance.tick;
 }
 pose(...binding){
  const tick=this._tick();
  if(tick===null||this.current.poseCancelled||binding.length&&this.current.type!==binding[0])return null;
  return this.poseAt(tick,...binding);
 }
 // Pure timeline access for an observed cast. Never create an owner receipt.
 poseAt(tick,type,atlas){
  if(!this.pack||this.destroyed)return null;
  if(arguments.length>1)return root.LowFireballPresentation?.helpers?.castPose?.(type,0,tick,atlas)??null;
  if(!Number.isInteger(tick)||tick<0||tick>=30)return null;
  let elapsed=tick*25;
  for(let step=0;step<this.pack.actor.step_ms.length;step++){
   const duration=this.pack.actor.step_ms[step];
   if(elapsed<duration)return {action:3,direction:0,step};
   elapsed-=duration;
  }
  return null;
 }
 cancelPose(){if(this.current)this.current.poseCancelled=true}
 draw(ctx,position,camera){
  const tick=this._tick();if(tick===null)return;
  this.drawAt(tick,ctx,position,camera);
 }
 drawAt(tick,ctx,position,camera){
  if(!this.pack||!Number.isInteger(tick)||tick<0||tick>=83)return;
  if(!position||!camera||![position.x,position.y,camera.x,camera.y].every(Number.isFinite))return;
  const step=tick>=82?0:Math.floor(tick/2),frame=this.pack.frames[this.pack.steps[step]];
  const x=Math.round(position.x-camera.x+frame.x),y=Math.round(position.y-camera.y+frame.y);
  const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+frame.width),bottom=Math.min(ctx.canvas.height,y+frame.height);
  if(right<=left||bottom<=top)return;
  const region=ctx.getImageData(left,top,right-left,bottom-top),data=region.data;
  for(const [px,py,keep,color] of frame.pixels){
   const sx=x+px,sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
   const index=((sy-top)*region.width+sx-left)*4;
   const destination=((data[index]>>3)<<11)|((data[index+1]>>2)<<5)|(data[index+2]>>3);
   // keep30/color0 is a write: it clears destination green bit 0.
   const result=blend(color,keep,destination),r=(result>>11)&31,g=(result>>5)&63,b=result&31;
   data[index]=(r<<3)|(r>>2);data[index+1]=(g<<2)|(g>>4);data[index+2]=(b<<3)|(b>>2);
  }
  ctx.putImageData(region,left,top);
 }
 setSoundEnabled(enabled){this.soundEnabled=enabled===true;if(!this.soundEnabled)this._stopSounds()}
 setVolume(volume){
  if(typeof volume!=='number'||!Number.isFinite(volume))return false;
  this.volume=Math.max(0,Math.min(1,volume));
  for(const sound of this.sounds){try{sound.volume=this.volume}catch(_){}}
  return true;
 }
 _releaseSound(sound,stop){
  this.sounds.delete(sound);this.soundStates.delete(sound);
  try{sound.onended=null;sound.onerror=null;sound.onplaying=null}catch(_){}
  if(stop){try{sound.pause()}catch(_){}try{sound.currentTime=0}catch(_){}}
 }
 _stopSounds(){for(const sound of [...this.sounds])this._releaseSound(sound,true)}
 _soundExpired(state,time){
  return this.destroyed||state.context!==this.context||state.instance.tick>=83||(Number.isFinite(time)&&time-state.instance.started>=2075);
 }
 _expirePendingSounds(time=this.now()){
  for(const [sound,state] of this.soundStates){
   if(!state.playing&&this._soundExpired(state,time))this._releaseSound(sound,true);
  }
 }
 _markPlaying(sound,state){
  if(this.soundStates.get(sound)!==state){
   // reset/expiry may precede the browser's asynchronous play completion.
   if(!this.sounds.has(sound))this._releaseSound(sound,true);
   return;
  }
  if(state.playing)return;
  if(this._soundExpired(state,this.now())){this._releaseSound(sound,true);return}
  state.playing=true;
 }
 _playSound(instance){
  if(!this.soundEnabled)return;
  let sound;
  try{
   sound=this.audioFactory(this.baseUrl+this.pack.sound.url);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,context:this.context,playing:false};
   this.sounds.add(sound);this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);
   sound.onerror=()=>this._releaseSound(sound,true);
   sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();
   if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear()}
}
root.SelfHealPresentation=SelfHealPresentation;
})(window);
