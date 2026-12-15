/* Ordinary 8593: receipts acknowledge a normal handoff, never local movement. */
(function(root){
'use strict';
const SOURCE=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const PROFILE={profile_id:'ordinary-return-scroll-8593-v1',item:8593,name:'回城卷轴（活动）',target:3,quantity:1,maximum_count:999,destination:'server_saved_return_zone',client_delay_ms:0,failure_may_consume:true};
const copy=x=>x==null?null:JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>uint(n,255));
const map=x=>typeof x==='string'&&x.length>0&&x.length<=64;
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const record=(a,b)=>exact(a,SOURCE)&&exact(b,SOURCE)&&SOURCE.every(k=>a[k]===b[k]);
const source=x=>exact(x,SOURCE)&&SOURCE.every(k=>uint(x[k],65535))&&uint(x.slot,79)&&x.item===8593&&x.count>=1&&x.count<=999&&SOURCE.slice(3).every(k=>x[k]===0);
const profile=x=>exact(x,Object.keys(PROFILE))&&Object.keys(PROFILE).every(k=>x[k]===PROFILE[k]);
const slotNumber=value=>uint(value,79)?value:typeof value==='string'&&/^(0|[1-9][0-9]*)$/.test(value)&&uint(Number(value),79)?Number(value):null;
const labels={pending:'回城请求已提交，等待服务器结果；已发送请求不能撤销。',transitioning:'服务器正在交接地图，等待完整入图与背包结果。',confirmed:'正常传送后的新入图与消耗后态已确认。',unconfirmed:'此次回城结果未确认，请同步当前连接核对；不会自动重发。',conflict:'此次回城结果存在差异，请同步当前连接核对；不会自动重发。'};
const terminal=op=>op&&['confirmed','unconfirmed','conflict'].includes(op.status);
function receipt(op){
 const keys=['kind','request_id','epoch','source_slot','item','profile_id','status','character','from','expected_after','observed','to','consumption_evidence'];
 if(object(op)&&Object.hasOwn(op,'prior_session'))keys.push('prior_session');
 if(!exact(op,keys)||op.kind!=='use_return_scroll'||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!uint(op.epoch)||!source(op.item)||op.source_slot!==op.item.slot||op.profile_id!==PROFILE.profile_id||!Object.hasOwn(labels,op.status)||typeof op.character!=='string'||!op.character||Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean')return false;
 if(!exact(op.from,['map','cell'])||!map(op.from.map)||!cell(op.from.cell)||!exact(op.expected_after,['source']))return false;
 const after=op.item.count===1?null:{...op.item,count:op.item.count-1};
 if(after===null?op.expected_after.source!==null:!record(after,op.expected_after.source))return false;
 const o=op.observed,t=op.to;
 if(!exact(o,['source85','transition','entry_inventory'])||Object.values(o).some(v=>typeof v!=='boolean'))return false;
 if(t!==null&&(!exact(t,['epoch','map','cell'])||!uint(t.epoch)||t.epoch<=op.epoch||!map(t.map)||!cell(t.cell)))return false;
 if(o.entry_inventory&&(!o.transition||t===null)||t!==null&&!o.transition)return false;
 const evidence=o.source85?(o.entry_inventory?'source85_and_entry_inventory':'source85'):(o.entry_inventory?'normal_entry_inventory':null);
 return op.consumption_evidence===evidence&&(op.status!=='confirmed'||o.transition&&o.entry_inventory&&t!==null)&&(op.status!=='pending'||!o.transition)&&(op.status!=='transitioning'||o.transition);
}
class ReturnScrollUI {
 constructor(view){
  this.v=view;this.$=id=>(view.$||(key=>document.getElementById(key)))('return-scroll-'+id);
  this.serial=0;this.eventId=0;this.world=null;this.worldSource=null;this.preview=null;this.flight=null;this.operation=null;this.previous=null;this.retired=new Set();this.note='等待角色与背包完整同步。';
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();this.paint();
 }
 get busy(){return !!(this.preview||this.flight||this.operation&&this.operation.status!=='confirmed')}
 motion(){return typeof this.v.live.motion?.get==='function'?this.v.live.motion.get(0):this.latest?.find(row=>row?.slot===0)}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.worldSource,character:this.world?.player?.name,map:this.world?.map,actor:this.world?.player?.entity_id,entry:this.world?.entry_generation,playerEntry:this.world?.player?.entry_generation,from:{map:this.world?.map,cell:copy(this.motion()?.cell)}}}
 bound(w=this.world){return !!w&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.character===w.player?.name&&(!('liveWorld' in this.v)||this.v.liveWorld===this.worldSource)}
 current(t){const c=this.context();return !!t&&this.bound()&&['serial','epoch','stream','world','character','map','actor','entry','playerEntry'].every(k=>t[k]===c[k])}
 // The collision arrays, visible entities and combat history are unrelated
 // to a scroll. Keep a detached copy of every field used for validation.
 scrollSnapshot(){
  const w=this.worldSource;
  if(!w)return null;
  return copy({map:w.map,entry_generation:w.entry_generation,player:w.player,
    inventory:w.inventory,pets_snapshot_complete:w.pets_snapshot_complete,
    skills_snapshot_complete:w.skills_snapshot_complete,combat:{target:w.combat?.target}});
 }
 readWorld(){this.world=this.scrollSnapshot()}
 owner(w=this.world){const p=w?.player,s=p?.stats;return !!p&&typeof p.name==='string'&&!!p.name&&uint(p.entity_id,8191)&&cell(p.cell)&&(!Object.hasOwn(p,'status')||p.status===0)&&Array.isArray(s)&&s.length===14&&s.every(n=>uint(n,65535))&&p.hp===s[10]&&p.max_hp===s[12]&&p.hp>0&&p.hp<=p.max_hp&&s[11]<=s[13]}
 getProfile(){const list=this.capabilities?.profiles;return exact(this.capabilities,['profiles'])&&Array.isArray(list)&&list.length===1&&profile(list[0])?copy(list[0]):null}
 positionGate(w){
  const l=this.v.live,m=this.motion();
  if(l.movingPost)return '正在发送移动，请稍候。';
  if(l.movementUncertain)return l.movementRecoveryMessage?.()||'移动结果待核对，请正常退出并重新登录。';
  if(l.pending?.size)return '等待队伍移动确认。';
  if(w?.combat?.target||!cell(m?.cell)||!cell(m.target)||m.position_valid!==true||
     Object.hasOwn(m,'position_requires_resync')&&m.position_requires_resync!==false||
     Object.hasOwn(m,'motion_revision')&&!uint(m.motion_revision)||!same(m.cell,m.target))
   return '请先停止移动和战斗，等待位置同步。停步后若仍未同步，请点击“重新入图核对位置”。';
  return '';
 }
 gate(w=this.world){
  if(!this.v.live.ready||!this.snapshotReady||!this.bound(w)||!map(w.map)||!object(w.inventory?.pocket)||!object(w.inventory?.equipment)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待当前连接及完整背包、宠物和技能同步。';
  if(this.flight||this.operation&&this.operation.status!=='confirmed')return '请先核对本次回城结果；结果未明时不要重复提交。';
  if(!this.owner(w))return '等待角色存活状态同步。';
  const position=this.positionGate(w);
  if(position)return position;
  if(typeof this.v.returnScrollGate!=='function')return '等待共享操作状态同步。';
  const reason=this.v.returnScrollGate();return reason===''?'':typeof reason==='string'?reason:'请等待其他操作完成。';
 }
 previewValid(){
  const p=this.preview,m=this.motion();
  return !!p&&this.current(p)&&this.owner()&&!this.positionGate(this.world)&&
   p.motion===m&&p.revision===m.motion_revision&&same(p.from,{map:this.world.map,cell:m.cell})&&
   record(p.expected,this.world.inventory?.pocket?.[p.source_slot])&&same(p.profile,this.getProfile());
 }
 canSelectSource(value,expected){
  const w=this.scrollSnapshot(),slot=slotNumber(value),item=slot===null?null:w?.inventory?.pocket?.[slot];
  return !this.gate(w)&&source(item)&&item.slot===slot&&!!this.getProfile()&&(expected===undefined||record(item,expected));
 }
 selectSource(value,expected){
  this.readWorld();this.paint();if(this.gate())return false;
  const slot=slotNumber(value);
  const item=slot===null?null:this.world.inventory.pocket[slot],pr=this.getProfile();this.preview=null;
  if(this.canSelectSource(value,expected)){
   const motion=this.motion();
   this.preview={...this.context(),source_slot:slot,expected:copy(item),profile:pr,motion,revision:motion.motion_revision};
  }
  this.note='';this.paint();return !!this.preview;
 }
 cancel(){this.preview=null;this.note=this.flight?'已收起预览；已发送请求不能撤销。':'已取消预览，未发送回城请求。';this.paint()}
 clear(){this.serial++;this.world=null;this.worldSource=null;this.latest=null;this.capabilities=null;this.snapshotReady=false;this.preview=null;this.note='连接变化，等待服务器同步；不会自动重发。';this.paint()}
 matches(a,b){return a.request_id===b.request_id&&a.epoch===b.epoch&&a.character===b.character&&a.source_slot===b.source_slot&&record(a.expected||a.item,b.item)&&same(a.from,b.from)}
 applyOperation(op){
  if(!receipt(op)||op.prior_session===true||op.character!==this.character||this.retired.has(op.epoch+':'+op.request_id)||op.epoch>this.epoch||op.to&&op.to.epoch!==this.epoch)return false;
  if(op.epoch!==this.epoch&&!op.observed.transition)return false;
  if(this.flight&&!this.matches(this.flight,op))return false;
  const old=this.operation;
  if(old){
   if(old.epoch===op.epoch&&old.request_id===op.request_id){if(!this.matches(old,op)||terminal(old)||Object.keys(old.observed).some(k=>old.observed[k]&&!op.observed[k])||old.to&&!same(old.to,op.to))return false}
   else {if(old.status!=='confirmed')return false;this.retired.add(old.epoch+':'+old.request_id)}
  }
  this.operation=copy(op);this.preview=null;this.note='';this.previous=null;
  this.flight=op.status==='confirmed'?null:{...this.context(),request_id:op.request_id,epoch:op.epoch,character:op.character,source_slot:op.source_slot,expected:copy(op.item),from:copy(op.from)};
  return true;
 }
 sync(state,stream=this.v.live.generation){
  if(!object(state)||!uint(state.epoch)||state.epoch!==this.v.live.epoch||stream!==this.v.live.generation)return;
  if(this.epoch===state.epoch&&this.stream===stream&&uint(state.last_event_id)&&state.last_event_id<this.eventId)return;
  const character=state.world?.player?.name,foreign=character&&this.character&&character!==this.character;
  if(foreign){for(const op of [this.flight,this.operation,this.previous])if(op)this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.operation=null;this.previous=null}
  this.serial++;this.epoch=state.epoch;this.stream=stream;this.worldSource=state.world||null;this.readWorld();this.latest=Array.isArray(state.latest)?copy(state.latest):null;this.character=character||this.character;this.capabilities=copy(state.return_scroll_capabilities);this.snapshotReady=state.ready===true;this.preview=null;this.note='';this.eventId=uint(state.last_event_id)?state.last_event_id:0;
  const op=state.return_scroll_operation;
  if(receipt(op)&&op.character===character&&op.prior_session===true&&op.epoch<state.epoch&&terminal(op)){
   if(!this.flight||this.matches(this.flight,op)){this.retired.add(op.epoch+':'+op.request_id);this.previous=copy(op);this.operation=null;this.flight=null}
  }else if(op)this.applyOperation(op);
  this.paint();
 }
 event(e,stream=this.v.live.generation){
  if(!object(e)||stream!==this.v.live.generation||e.stream!==undefined&&e.stream!==stream)return;
  // Local disconnect/reconnect notices have no server envelope. They may only
  // invalidate the view; they cannot provide a receipt or complete a handoff.
  if(e.type==='phase'&&!Object.hasOwn(e,'id')&&!Object.hasOwn(e,'state')){
   if(Object.hasOwn(e,'epoch')&&e.epoch!==this.v.live.epoch)return;
   if(this.stream!==stream)this.eventId=0;
   this.epoch=this.v.live.epoch;this.stream=stream;this.clear();return;
  }
  if(e.epoch!==this.v.live.epoch||!uint(e.epoch)||!uint(e.id)||this.stream===stream&&e.id<=this.eventId)return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,stream);return}
  // LiveConnection updates its epoch before forwarding a server phase, without
  // a state object. Follow that envelope while retaining the original request.
  if(e.type==='phase'){
   const changed=this.epoch!==e.epoch||this.stream!==stream;
   this.epoch=e.epoch;this.stream=stream;this.eventId=e.id;
   if(changed||e.phase!=='online')this.clear();
   else this.paint();
   return;
  }
  if(this.epoch!==e.epoch||this.stream!==stream)return;
  this.eventId=e.id;
  this.readWorld();
  if(e.type==='return_scroll_operation')this.applyOperation(e.operation);
  this.paint();
 }
 async confirm(){
  this.readWorld();this.paint();if(this.gate()||!this.previewValid())return false;
  const token={...this.preview,request_id:crypto.randomUUID()},key=token.epoch+':'+token.request_id;
  if(typeof token.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(token.request_id)||this.retired.has(key)||this.operation?.request_id===token.request_id){this.preview=null;this.note='请求标识已使用，请重新选择；未发送请求。';this.paint();return false}
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.previous=null;this.flight=token;this.preview=null;this.note='正在提交回城请求，物品与位置以服务器结果为准。';this.paint();
  try{
   await this.v.live.post('/api/inventory/use-return-scroll',{epoch:token.epoch,request_id:token.request_id,source_slot:token.source_slot,expected:copy(token.expected)});
   if(this.current(token)&&this.flight===token&&!this.operation)this.note='请求已提交，等待服务器结果；如长时间未确认，请同步当前连接核对，不要重复提交。';
  }catch(error){
   if(this.current(token)&&this.flight===token&&!this.operation){
    if(error?.serverRejected===true){this.retired.add(key);this.flight=null;this.note='网关未提交此次回城，请核对状态后重新预览。'}
    else this.note='回城结果未明，请同步当前连接核对；不会自动重发。';
   }
  }
  if(this.current(token))this.paint();return true;
 }
 revokeStalePreview(){
  if(!this.preview||this.previewValid())return;
  this.preview=null;
  this.note=this.positionGate(this.world)?'预览已取消，未发送回城请求。':'源物品、角色、位置或连接已变化，请重新选择。';
 }
 paint(){
  this.revokeStalePreview();
  const p=this.preview,gate=this.gate();this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`使用 ${p.profile.name}，消耗 1 张，返回服务器保存的村庄。失败也可能消耗卷轴；发出后不可撤销。`:'从背包选择普通回城卷轴，预览后确认使用 1 张；取消不发送请求。';
  const op=this.operation,evidence=op?(op.observed.source85?'已观测到卷轴减少 1 张。':op.observed.entry_inventory?'未见旧连接的单独消费消息，但正常新入图已确认消耗后态。':'尚未取得完整消费证据，不能据此认为没有消耗。'):'';
  const history=this.previous?'上次回城历史记录，仅供核对；重新登录的资产和位置不补记旧请求成功。':'';
  this.$('status').textContent=[op?labels[op.status]:history,evidence,this.note,gate].filter(Boolean).join(' ');
 }
}
root.ReturnScrollUI=ReturnScrollUI;
if(typeof module==='object'&&module.exports)module.exports=ReturnScrollUI;
})(typeof window==='object'?window:globalThis);
