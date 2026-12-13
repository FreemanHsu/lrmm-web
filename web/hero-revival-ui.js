/* Ordinary hero revival. Only authoritative hero_revival state completes it. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const cell=x=>Array.isArray(x)&&x.length===2&&x.every(v=>uint(v,255));
const map=x=>typeof x==='string'&&x.length>0&&x.length<=64;
const labels={pending:'回城请求已提交，等待服务器；已发送的请求不能撤销。',transitioning:'服务器正在交接地图，等待完整入图确认。',confirmed:'服务器已确认复活回城。',unconfirmed:'此次回城结果未确认，请同步当前连接核对；不会自动重发。'};
const terminal=op=>op&&['confirmed','unconfirmed'].includes(op.status);
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function receipt(op){
 const keys=['kind','request_id','epoch','character','status','from','to'];
 if(object(op)&&Object.hasOwn(op,'prior_session'))keys.push('prior_session');
 return exact(op,keys)&&op.kind==='hero_revive'&&typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)&&uint(op.epoch)&&typeof op.character==='string'&&!!op.character&&
  typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&(!Object.hasOwn(op,'prior_session')||typeof op.prior_session==='boolean')&&
  exact(op.from,['map','entity','cell'])&&map(op.from.map)&&uint(op.from.entity,8191)&&cell(op.from.cell)&&
  (op.to===null||exact(op.to,['epoch','map','cell','hp','max_hp','mp','max_mp'])&&uint(op.to.epoch)&&op.to.epoch>op.epoch&&map(op.to.map)&&cell(op.to.cell)&&['hp','max_hp','mp','max_mp'].every(k=>uint(op.to[k],65535))&&op.to.hp>0&&op.to.hp===op.to.max_hp&&op.to.mp===op.to.max_mp)&&
  (op.status!=='confirmed'||op.to!==null);
}
const revival=x=>exact(x,['eligible','death_revision','operation'])&&typeof x.eligible==='boolean'&&uint(x.death_revision)&&(x.operation===null||receipt(x.operation));
class HeroRevivalUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('hero-revival-'+id);this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();this.clear();
  this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 // Root combines independent busy flags. Never call the shared gate here.
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.state=null;this.preview=null;this.note='等待当前角色状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,character:this.world?.player?.name,from:{map:this.world?.map,entity:this.world?.player?.entity_id,cell:copy(this.world?.player?.cell||null)},death_revision:this.state?.death_revision}}
 bound(){return !!this.world&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&(!('liveWorld' in this.v)||this.v.liveWorld===this.world)}
 current(token){return this.bound()&&token.serial===this.serial&&token.epoch===this.v.live.epoch&&token.stream===this.v.live.generation&&token.world===this.world&&token.character===this.world.player?.name}
 gate(){
  const p=this.world?.player;
  if(!this.v.live.ready||!this.bound())return '等待当前连接完整同步。';
  if(this.flight)return '请等待本次回城结果；结果未明时不要重复提交。';
  if(!revival(this.state)||!this.state.eligible||this.state.death_revision===0||p?.status!==1||typeof p.name!=='string'||!p.name||!map(this.world.map)||!uint(p.entity_id,8191)||!cell(p.cell)||!uint(p.hp,65535))return '当前没有服务器确认、可回城的死亡状态。';
  if(typeof this.v.heroRevivalGate!=='function')return '等待其他操作状态同步。';
  const shared=this.v.heroRevivalGate();return shared===''?'':typeof shared==='string'?shared:'请等待其他操作完成。';
 }
 previewValid(){return !!this.preview&&this.current(this.preview)&&this.preview.death_revision===this.state?.death_revision&&same(this.preview.from,{map:this.world?.map,entity:this.world?.player?.entity_id,cell:this.world?.player?.cell})&&this.state?.eligible===true&&this.world?.player?.status===1}
 select(){if(this.gate())return false;this.preview=this.context();this.note='';this.paint();return true}
 cancel(){this.preview=null;this.note=this.flight?'已发送的回城请求不能撤销，请等待服务器结果。':'已取消预览，未发送回城请求。';this.paint()}
 matches(op,token){return op.request_id===token.request_id&&op.epoch===token.epoch&&op.character===token.character&&same(op.from,token.from)}
 applyOperation(op,handoff=false){
  if(!receipt(op)||op.prior_session===true||op.character!==this.character||this.retired.has(op.epoch+':'+op.request_id))return false;
  const currentEpoch=this.v.live.epoch;
  if(op.status==='confirmed'?(op.to.epoch!==currentEpoch||op.epoch>=currentEpoch):op.epoch!==currentEpoch&&!(handoff&&op.epoch<currentEpoch&&['pending','transitioning'].includes(op.status)))return false;
  if(this.flight&&!this.matches(op,this.flight))return false;
  const old=this.operation;
  if(old){
   if(old.request_id===op.request_id&&old.epoch===op.epoch){if(!this.matches(op,old)||terminal(old)||old.status==='transitioning'&&op.status==='pending')return false}
   else{if(!terminal(old)||old.status==='unconfirmed'||this.state.death_revision<=this.operationRevision)return false;this.retired.add(old.epoch+':'+old.request_id)}
  }
  this.operation=copy(op);this.operationRevision=this.state.death_revision;this.preview=null;this.note='';
  if(op.status==='confirmed')this.flight=null;
  else if(!this.flight)this.flight={...this.context(),request_id:op.request_id,epoch:op.epoch,character:op.character,from:copy(op.from)};
  return true;
 }
 sync(state,stream=this.v.live.generation){
  if(!object(state)||!uint(state.epoch)||state.epoch!==this.v.live.epoch||stream!==this.v.live.generation)return;
  if(this.boundEpoch===state.epoch&&this.boundStream===stream&&uint(state.last_event_id)&&state.last_event_id<this.eventId)return;
  if(this.boundEpoch===state.epoch&&revival(state.hero_revival)&&state.hero_revival.death_revision<(this.state?.death_revision||0))return;
  const oldEpoch=this.boundEpoch,oldCharacter=this.world?.player?.name||this.character;
  const character=state.world?.player?.name;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=stream;this.world=state.world||null;this.preview=null;this.note='';
  this.eventId=uint(state.last_event_id)?state.last_event_id:(this.v.live.lastId||0);
  const foreign=character&&oldCharacter&&oldCharacter!==character,changed=oldEpoch!==state.epoch||foreign;
  const op=revival(state.hero_revival)?state.hero_revival.operation:null;
  // A normal B0 completion deliberately retains the original request epoch.
  const completes=op?.status==='confirmed'&&op.prior_session!==true&&op.to?.epoch===state.epoch&&op.character===character&&(!this.flight||this.matches(op,this.flight));
  const recovered=op?.prior_session===true&&terminal(op)&&op.epoch<state.epoch&&op.character===character&&(!this.flight||this.matches(op,this.flight));
  const handoff=!state.world&&state.phase==='transitioning'&&op&&op.prior_session!==true&&['pending','transitioning'].includes(op.status)&&op.epoch<=state.epoch&&(!oldCharacter||op.character===oldCharacter)&&(!this.flight||this.matches(op,this.flight));
  // Missing world/receipt during B0 or reconnect cannot erase a sent intention.
  const keepFlight=this.flight&&!foreign&&!recovered&&!completes;
  if(foreign||recovered||changed&&!completes&&!keepFlight&&!handoff){
   for(const old of [this.flight,this.operation])if(old)this.retired.add(old.epoch+':'+old.request_id);
   this.flight=null;this.operation=null;this.previousOperation=null;
  }
  this.character=character||oldCharacter||(handoff?op.character:null);this.state=revival(state.hero_revival)?copy(state.hero_revival):null;
  if(op?.prior_session===true&&terminal(op)&&op.epoch<state.epoch&&op.character===character)this.previousOperation=copy(op);
  else if(op)this.applyOperation(op,handoff);
  this.paint();
 }
 event(e,stream=this.v.live.generation){
  if(!object(e)||stream!==this.v.live.generation||e.stream!==undefined&&e.stream!==stream||e.epoch!==this.v.live.epoch||!uint(e.id)||e.id<=this.eventId)return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,stream);return}
  if(e.type==='phase'&&e.phase!=='online'){this.eventId=e.id;this.clear();return}
  if(!this.bound())return;
  if(e.type==='hero_revival'){
   if(!revival(e.state)||e.state.death_revision<(this.state?.death_revision||0))return;
   const op=e.state.operation;
   // A previous session's receipt can accompany a new, current death. It is
   // history only: never acknowledge or replace an active local intention.
   if(op?.prior_session===true){
    if(!terminal(op)||op.epoch>=this.v.live.epoch||op.character!==this.character||this.flight||this.operation)return;
    this.state=copy(e.state);this.previousOperation=copy(op);this.eventId=e.id;this.paint();return;
   }
   if(op&&(op.character!==this.character||op.prior_session===true||(op.status==='confirmed'?op.to.epoch!==this.v.live.epoch:op.epoch!==this.v.live.epoch)))return;
   if(op&&this.retired.has(op.epoch+':'+op.request_id))return;
   if(op&&this.operation&&op.request_id===this.operation.request_id&&!this.matches(op,this.operation))return;
   if(op&&terminal(this.operation)&&this.matches(op,this.operation)&&(!same(op.to,this.operation.to)||op.status!==this.operation.status))return;
   if(op&&this.operation&&op.request_id!==this.operation.request_id&&e.state.death_revision<=this.operationRevision)return;
   // A mismatched operation cannot change eligibility or invalidate this flight.
   if(e.state.operation&&this.flight&&!this.matches(e.state.operation,this.flight))return;
   this.state=copy(e.state);if(e.state.operation)this.applyOperation(e.state.operation);
  }
  this.eventId=e.id;this.paint();
 }
 async refreshOnce(token){
  const key=token.epoch+':'+token.request_id;
  if(!this.current(token)||this.flight?.request_id!==token.request_id||this.refreshed.has(key))return;
  this.refreshed.add(key);let context=this.context();
  try{const read=this.v.live.refresh();context=this.context();await read}
  catch{if(this.current(context)&&this.flight?.request_id===token.request_id){this.note='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.previewValid())return;
  const token={...this.preview,request_id:crypto.randomUUID()};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note='正在提交回城请求，等待服务器确认；生命和位置以服务器为准。';this.paint();let refresh=false;
  try{
   await this.v.live.post('/api/player/revive',{epoch:token.epoch,request_id:token.request_id,death_revision:token.death_revision});
   if(this.current(token)&&this.flight===token&&!this.operation)refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight===token&&!terminal(this.operation)){
    if(error?.serverRejected===true&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note='网关未提交此次回城，请核对状态后重新预览。'}
    else if(error?.serverRejected!==true){this.note='回城结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }
  // A late HTTP result has no authority over a replacement stream or receipt.
  if(this.current(token))this.paint();if(refresh)await this.refreshOnce(token);
 }
 paint(){
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='死亡状态、位置或连接已变化，请重新预览。'}
  const p=this.world?.player,dead=this.bound()&&p?.status===1;
  this.$('panel').hidden=!(dead||this.flight||this.operation||this.previousOperation);
  // A completed receipt would otherwise cover the next NPC's close button.
  // Fold it once, leaving the record accessible on subsequent paints.
  const panel=this.$('panel'),summary=panel.querySelector?.('summary');
  const record=this.operation||this.previousOperation;
  const done=this.bound()&&!dead&&uint(p?.hp,65535)&&p.hp>0&&!this.busy&&record?.status==='confirmed'&&
   (this.operation?record.to.epoch===this.boundEpoch:record.prior_session===true);
  if(summary)summary.textContent=done?(this.operation?'已确认复活回城 · 查看记录':'上次复活回城 · 查看记录'):'角色复活与记录';
  if(done&&this.foldedRequest!==record.request_id){
   this.foldedRequest=record.request_id;
   panel.open=false;
  }
  if(this.foldedRequest&&(dead||this.flight||(this.operation||this.previousOperation)?.status==='unconfirmed')){
   this.foldedRequest=null;
   panel.open=true;
  }
  this.$('description').textContent='普通死亡回城由服务器决定地点并恢复生命与魔力。本次回城不扣金币或物品；死亡时可能已经损失经验。';
  this.$('preview').textContent=this.preview?'确认后提交一次回城请求，等待服务器完整入图；此预览不改变生命、魔力或位置。':'';
  const gate=this.gate();this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!this.preview;this.$('cancel').disabled=!this.preview;
  const current=this.bound()&&uint(p?.hp,65535)&&uint(p?.max_hp,65535)?`当前服务器生命：${p.hp}/${p.max_hp}。${p.status===1?'角色已死亡。':p.hp>0?'角色当前存活。':''}`:'';
  const historical=this.previousOperation?'上次回城记录：'+labels[this.previousOperation.status]+' 这是历史记录，不确认本次请求；重登后的存活不证明上次回城成功。':'';
  this.$('status').textContent=[current,this.operation?labels[this.operation.status]:historical,this.note,gate].filter(Boolean).join(' ');
 }
}
root.HeroRevivalUI=HeroRevivalUI;
if(typeof module==='object'&&module.exports)module.exports=HeroRevivalUI;
})(typeof window==='object'?window:globalThis);
