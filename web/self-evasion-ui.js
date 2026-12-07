/* Fixed level-one self evasion. Receipts and effect state are independent. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const capability=x=>exact(x,['skill','level','target','mp_cost','cooldown_ms'])&&x.skill===1&&x.level===1&&x.target==='self'&&x.mp_cost===7&&x.cooldown_ms===5000;
const labels={pending:'回避术已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认回避术：MP、施放回复与效果开始均已观察。',unconfirmed:'回避术结果未确认，请同步当前连接；不会自动重发。',conflict:'回避术结果存在差异，请同步当前连接；不会自动重发。'};
const unresolved=op=>op&&op.status!=='confirmed';
function receipt(op){
 const keys=['kind','request_id','skill','level','target','status','expected','mp_observed','success_observed','effect_observed','epoch'];
 if(object(op))for(const k of ['raw_result','prior_session','started_ms'])if(Object.hasOwn(op,k))keys.push(k);
 return exact(op,keys)&&op.kind==='self_evasion'&&typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)&&op.skill===1&&op.level===1&&op.target==='self'&&
  int(op.epoch,Number.MAX_SAFE_INTEGER)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&exact(op.expected,['mp','cost','effect'])&&int(op.expected.mp)&&op.expected.mp>=7&&op.expected.cost===7&&op.expected.effect===1&&
  ['mp_observed','success_observed','effect_observed'].every(k=>typeof op[k]==='boolean')&&(!Object.hasOwn(op,'prior_session')||typeof op.prior_session==='boolean')&&(!Object.hasOwn(op,'raw_result')||int(op.raw_result,255))&&
  (!Object.hasOwn(op,'started_ms')||Number.isFinite(op.started_ms)&&op.started_ms>=0)&&
  (op.status!=='confirmed'||op.mp_observed&&op.success_observed&&op.effect_observed&&op.raw_result===1);
}
function effects(state,epoch,actor){
 return exact(state,['epoch','kind','entity','complete','effects','known_absent'])&&state.epoch===epoch&&state.kind===3&&state.entity===actor&&typeof state.complete==='boolean'&&
  Array.isArray(state.effects)&&state.effects.length<=256&&state.effects.every(r=>exact(r,['skill','effect'])&&int(r.skill,255)&&int(r.effect,255))&&
  Array.isArray(state.known_absent)&&state.known_absent.every(x=>int(x,255))&&new Set([...state.effects.map(r=>r.effect),...state.known_absent]).size===state.effects.length+state.known_absent.length;
}
class SelfEvasionUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('self-evasion-'+id);this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();
  this.clear();this.$('select').onclick=()=>this.select();this.$('cast').onclick=()=>this.cast();this.$('cancel').onclick=()=>this.cancel();
 }
 // Flight includes an unresolved submitted request, even after HTTP completes.
 // Shared gates must not participate here: root combines independent busy flags.
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.capability=null;this.effects=null;this.preview=null;this.note='等待回避术状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 gate(){
  const w=this.world,p=w?.player,s=p?.stats;
  if(!this.v.live.ready||!this.bound()||!int(this.v.live.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(p?.entity_id,1023))return '等待当前连接同步。';
  if(this.flight)return '请等待此次回避术结果；结果未明时不会重发。';
  if(!capability(this.capability))return '当前没有可信的回避术施放配置。';
  if(w.skills_snapshot_complete!==true||!Array.isArray(w.skills)||w.skills.filter(r=>r?.skill===1).length!==1||!w.skills.some(r=>r?.skill===1&&r.level===1))return '需完整同步已学的 1 级回避术。';
  if(!Array.isArray(s)||s.length!==14||![10,11,12,13].every(i=>int(s[i]))||s[10]===0||s[10]>s[12]||s[11]>s[13]||p.hp!==s[10]||p.max_hp!==s[12]||p.status===1)return '等待存活角色的完整 HP、MP 同步。';
  if(s[11]<7)return '回避术需要 7 MP，当前 MP 不足。';
  if(typeof this.v.selfEvasionGate!=='function')return '等待操作状态同步。';
  const shared=this.v.selfEvasionGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 select(){if(this.gate())return false;this.preview={...this.context(),mp:this.world.player.stats[11]};this.note='';this.paint();return true}
 previewValid(){return !!this.preview&&this.current(this.preview)&&capability(this.capability)&&this.preview.mp===this.world?.player?.stats?.[11]&&this.world?.skills_snapshot_complete===true&&this.world.skills?.filter(r=>r?.skill===1).length===1&&this.world.skills.some(r=>r.skill===1&&r.level===1)}
 cancel(){this.preview=null;this.note=this.flight?'已收起预览；已发送的回避术不能撤销。':'已取消选择，未发送回避术请求。';this.paint()}
 sameIntent(a,b){return a.epoch===b.epoch&&a.request_id===b.request_id&&a.mp===b.expected.mp}
 applyOperation(op){
  if(!receipt(op)||op.epoch!==this.v.live.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||old.expected.mp!==op.expected.mp))return false;
  if(old&&old.request_id!==op.request_id){if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  this.operation=copy(op);this.preview=null;this.note='';
  this.flight=unresolved(op)?{...this.context(),request_id:op.request_id,mp:op.expected.mp}:null;
  return true;
 }
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const hasContext=typeof state.world?.map==='string'&&!!state.world.map&&int(state.world.player?.entity_id,1023);
  const same=this.boundEpoch===state.epoch&&(!hasContext||this.boundMap===state.world.map&&this.boundActor===state.world.player.entity_id);
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.preview=null;this.note='';
  if(hasContext){this.boundMap=this.world.map;this.boundActor=this.world.player.entity_id}
  this.capability=capability(state.evasion_capability)?copy(state.evasion_capability):null;
  this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:(this.v.live.lastId||0);
  if(!same){for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.operation=null;this.previousOperation=null;this.refreshed.clear()}
  this.effects=effects(this.world?.skill_effects,state.epoch,this.boundActor)?copy(this.world.skill_effects):null;
  const op=this.world?.skill_operation;
  if(op?.prior_session===true){if(receipt(op)&&op.epoch<state.epoch&&op.status!=='pending')this.previousOperation=copy(op)}
  else if(hasContext&&op)this.applyOperation(op);
  this.paint();if(unresolved(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const key=token.epoch+':'+token.request_id,waiting=()=>token.epoch===this.v.live.epoch&&this.flight?.request_id===token.request_id;
  if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  let context=this.context();try{const read=this.v.live.refresh();context=this.context();await read}catch{if(this.current(context)&&waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复施放。';this.paint()}}
 }
 async cast(){
  this.paint();if(this.gate()||!this.previewValid())return;
  const token={...this.preview,request_id:crypto.randomUUID()},body={epoch:token.epoch,request_id:token.request_id,expected:{skill:1,level:1,mp:token.mp}};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note='回避术请求发送中，等待服务器确认；不会预扣 MP。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/skill/self-evasion',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note='网关未提交此次回避术，请核对状态后重新选择。'}
    else if(!error?.serverRejected){this.note='回避术结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }
  this.paint();if(refresh)await this.refreshOnce(token);
 }
 event(e,generation=this.v.live.generation){
  if(!object(e)||generation!==this.v.live.generation||e.stream!==undefined&&e.stream!==generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId))return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,generation);return}
  if(e.type==='phase'&&e.phase!=='online'){if(e.id!==undefined)this.eventId=e.id;this.clear();return}
  if(!this.bound()||!this.v.live.ready)return;
  if(['skill_operation','skill_effects'].includes(e.type)){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;
   if(e.type==='skill_operation'){
    const changed=this.applyOperation(e.operation);this.paint();if(changed&&unresolved(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);return;
   }
   if(object(e.state)&&(e.state.epoch!==e.epoch||e.state.kind!==3||e.state.entity!==this.boundActor))return;
   this.effects=effects(e.state,e.epoch,this.boundActor)?copy(e.state):null;
  }else if(e.id!==undefined)this.eventId=e.id;
  this.paint();
 }
 effectText(){
  const state=this.effects;if(!this.v.live.ready||!this.bound()||!effects(state,this.v.live.epoch,this.boundActor))return '回避术效果状态尚未完整同步。';
  const row=state.effects.find(r=>r.effect===1);
  if(row?.skill===1)return '服务器当前状态：回避术效果生效中；剩余时间未知，等待服务器结束通知。';
  if(row||state.complete||state.known_absent.includes(1))return '服务器当前状态：回避术效果未生效或已结束。';
  return '回避术效果状态尚未完整同步。';
 }
 paint(){
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='技能、MP 或连接已变化，请重新选择。'}
  const gate=this.gate(),p=this.preview,op=this.bound()?this.operation:null;
  this.$('select').disabled=!!gate;this.$('cast').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  const history=this.bound()&&this.previousOperation?'上次回避术记录：'+labels[this.previousOperation.status]+' 此记录不确认当前施放。':'';
  const preview=p?`已选择自己：施放 1 级回避术消耗 7 MP，预计 MP ${p.mp} → ${p.mp-7}；这是预览，实际 MP 以服务器为准。`:'';
  this.$('status').textContent=[preview,op?labels[op.status]:history,this.note,gate,this.effectText()].filter(Boolean).join(' ');
 }
}
root.SelfEvasionUI=SelfEvasionUI;
if(typeof module==='object'&&module.exports)module.exports=SelfEvasionUI;
})(typeof window==='object'?window:globalThis);
