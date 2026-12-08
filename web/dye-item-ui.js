/* Fixed ordinary hair dyes. Server receipts alone acknowledge consumption. */
(function(root){
'use strict';
const ROWS={806:[8569,'靛蓝色'],807:[23017,'棕色'],808:[22176,'橄榄绿']};
const SOURCE=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const copy=x=>x==null?null:JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const sameSource=(a,b)=>exact(a,SOURCE)&&exact(b,SOURCE)&&SOURCE.every(k=>a[k]===b[k]);
const source=s=>exact(s,SOURCE)&&SOURCE.every(k=>int(s[k]))&&int(s.slot,79)&&Object.hasOwn(ROWS,s.item)&&s.count===1&&SOURCE.slice(3).every(k=>s[k]===0);
const profile=p=>exact(p,['profile_id','item','name','target','quantity','color'])&&Object.hasOwn(ROWS,p.item)&&int(p.item)&&p.profile_id==='ordinary-dye-'+p.item+'-v1'&&typeof p.name==='string'&&p.name.length>0&&p.target===3&&p.quantity===1&&p.color===ROWS[p.item][0];
const labels={pending:'染色已提交，等待服务器确认发色与物品消耗；发送后不能撤销。',confirmed:'服务器已确认染色并消耗 1 件。',unconfirmed:'染色结果未确认，请同步当前连接核对；不会自动重发。',conflict:'染色结果存在差异，请同步当前连接核对；不会自动重发。'};
function receipt(op){
 const keys=['kind','request_id','source_slot','item','profile_id','status','state_before','expected_after','observed'];
 if(object(op)&&Object.hasOwn(op,'epoch'))keys.push('epoch');
 if(!exact(op,keys)||op.kind!=='use_dye'||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!source(op.item)||op.source_slot!==op.item.slot||op.profile_id!=='ordinary-dye-'+op.item.item+'-v1'||!Object.hasOwn(labels,op.status)||Object.hasOwn(op,'epoch')&&!int(op.epoch,Number.MAX_SAFE_INTEGER))return false;
 const o=op.observed,color=ROWS[op.item.item][0];
 return exact(op.state_before,['color'])&&int(op.state_before.color)&&exact(op.expected_after,['color'])&&op.expected_after.color===color&&exact(o,['source','color'])&&typeof o.source==='boolean'&&(o.color===null||int(o.color))&&(op.status!=='pending'||o.color===null||o.color===color)&&(op.status!=='confirmed'||o.source&&o.color===color);
}
class DyeItemUI {
 constructor(view){
  this.v=view;this.$=id=>(view.$||(key=>document.getElementById(key)))('dye-item-'+id);
  this.serial=0;this.eventId=0;this.world=null;this.operation=null;this.flight=null;this.previous=null;this.retired=new Set();this.refreshed=new Set();this.preview=null;this.note='等待角色与背包完整同步。';
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();this.paint();
 }
 get busy(){return !!(this.preview||this.flight||this.operation&&this.operation.status!=='confirmed')}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return !!c&&c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.map===this.world.map&&this.actor===this.world.player?.entity_id}
 getProfile(item){const list=this.capabilities?.profiles;if(!Array.isArray(list))return null;const rows=list.filter(p=>p?.item===item);return rows.length===1&&profile(rows[0])?copy(rows[0]):null}
 owner(){
  const p=this.world?.player,s=p?.stats;
  return !!p&&int(p.color)&&(!Object.hasOwn(p,'status')||p.status===0)&&Array.isArray(s)&&s.length===14&&s.every(n=>int(n))&&p.hp===s[10]&&p.max_hp===s[12]&&p.hp>0&&p.hp<=p.max_hp&&s[11]<=s[13];
 }
 gate(){
  const w=this.world;
  if(!this.v.live.ready||this.snapshotReady===false||!this.bound()||!int(this.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(w.player?.entity_id,1023)||!object(w.inventory?.pocket)||!object(w.inventory?.equipment)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待当前连接及完整背包、宠物和技能同步。';
  if(this.flight||this.operation&&this.operation.status!=='confirmed')return '请先同步此次染色结果；结果未明时不会重发。';
  if(!this.owner())return '等待角色正常状态及发色同步。';
  if(typeof this.v.dyeItemGate!=='function')return '等待共享操作状态同步。';
  const reason=this.v.dyeItemGate();return reason===''?'':typeof reason==='string'?reason:'请等待当前操作完成。';
 }
 selectSource(value,expected){
  this.paint();if(this.gate())return false;
  const slot=typeof value==='number'&&int(value,79)?value:typeof value==='string'&&/^(0|[1-9][0-9]*)$/.test(value)&&int(Number(value),79)?Number(value):null;
  const item=slot===null?null:this.world?.inventory?.pocket?.[slot],pr=item&&this.getProfile(item.item);this.preview=null;
  if(source(item)&&item.slot===slot&&pr&&(expected===undefined||sameSource(item,expected)))this.preview={...this.context(),source_slot:slot,expected:copy(item),expected_color:this.world.player.color,profile:pr};
  this.note='';this.paint();return !!this.preview;
 }
 previewValid(){
  const p=this.preview;
  return !!p&&this.current(p)&&this.owner()&&sameSource(p.expected,this.world?.inventory?.pocket?.[p.source_slot])&&p.expected_color===this.world.player.color&&JSON.stringify(p.profile)===JSON.stringify(this.getProfile(p.expected.item));
 }
 cancel(){this.preview=null;this.note=this.flight||this.operation&&this.operation.status!=='confirmed'?'已收起选择；已发送请求不能撤销，仍等待服务器结果。':'已取消选择，未发送染色请求。';this.paint()}
 clear(){this.serial++;this.world=null;this.capabilities=null;this.snapshotReady=false;this.preview=null;this.note='连接变化，等待服务器同步；不会自动重发。';this.paint()}
 sameIntent(a,b){return a.request_id===b.request_id&&a.source_slot===b.source_slot&&sameSource(a.expected||a.item,b.item)&&(a.expected_color??a.state_before?.color)===b.state_before.color}
 applyOperation(op){
  if(!receipt(op)||Object.hasOwn(op,'epoch')&&op.epoch!==this.epoch||this.retired.has(op.request_id)||op.request_id===this.previous?.operation.request_id)return false;
  if(this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||!this.sameIntent(old,op)||old.observed.source&&!op.observed.source||old.observed.color!==null&&op.observed.color===null))return false;
  if(old&&old.request_id!==op.request_id){if(old.status!=='confirmed')return false;this.retired.add(old.request_id)}
  this.operation=copy(op);this.preview=null;this.note='';
  this.flight=op.status==='confirmed'?null:{...this.context(),request_id:op.request_id,source_slot:op.source_slot,expected:copy(op.item),expected_color:op.state_before.color};
  return true;
 }
 sync(state,stream=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||stream!==this.v.live.generation)return;
  if(this.stream===stream&&this.epoch===state.epoch&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const w=state.world,hasOwner=typeof w?.map==='string'&&!!w.map&&int(w.player?.entity_id,1023),sameOwner=this.epoch===state.epoch&&(!hasOwner||this.map===w.map&&this.actor===w.player.entity_id);
  if(!sameOwner){for(const op of [this.operation,this.flight])if(op)this.retired.add(op.request_id);this.operation=null;this.flight=null;this.previous=null;this.refreshed.clear()}
  this.serial++;this.epoch=state.epoch;this.stream=stream;this.world=w||null;this.capabilities=copy(state.dye_item_capabilities);this.snapshotReady=state.ready!==false;if(hasOwner||!sameOwner){this.map=w?.map;this.actor=w?.player?.entity_id}this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:0;this.preview=null;this.note='';
  const previous=w?.inventory_previous;
  if(exact(previous,['original_epoch','prior_session','operation'])&&previous.prior_session===true&&int(previous.original_epoch,Number.MAX_SAFE_INTEGER)&&previous.original_epoch<state.epoch&&receipt(previous.operation)&&['unconfirmed','conflict'].includes(previous.operation.status)&&(!Object.hasOwn(previous.operation,'epoch')||previous.operation.epoch===previous.original_epoch)){this.previous=copy(previous);this.retired.add(previous.operation.request_id)}
  if(hasOwner&&w?.inventory_operation)this.applyOperation(w.inventory_operation);
  // Same-session refresh cannot release an unresolved request, even without a receipt.
  if(this.flight)this.flight={...this.flight,...this.context()};
  this.paint();if(this.operation&&['unconfirmed','conflict'].includes(this.operation.status))void this.refreshOnce(this.flight);
 }
 async refreshOnce(token){
  const waiting=()=>token&&token.epoch===this.v.live.epoch&&token.stream===this.v.live.generation&&this.bound()&&this.flight?.request_id===token.request_id;
  const key=token&&token.epoch+':'+token.request_id;if(!waiting()||this.refreshed.has(key))return;this.refreshed.add(key);
  try{await this.v.live.refresh()}catch{if(waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复染色。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.previewValid())return false;
  const token={...this.preview,request_id:crypto.randomUUID()};
  if(!/^[A-Za-z0-9_-]{1,80}$/.test(token.request_id)||this.retired.has(token.request_id)||this.operation?.request_id===token.request_id){this.note='请求标识已使用，请重新选择；未发送请求。';this.preview=null;this.paint();return false}
  const body={epoch:token.epoch,request_id:token.request_id,source_slot:token.source_slot,expected:copy(token.expected),expected_color:token.expected_color};
  if(this.operation)this.retired.add(this.operation.request_id);this.operation=null;this.flight=token;this.preview=null;this.note='染色请求发送中；发色和数量以服务器为准。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/inventory/use-dye',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status!=='pending'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.request_id);this.flight=null;this.note='网关未提交此次染色，请核对状态后重新选择。'}
    else{this.note='染色结果未明，正在同步当前连接；不会自动重发。';refresh=true}
   }
  }
  this.paint();if(refresh)await this.refreshOnce(token);return true;
 }
 event(e,stream=this.v.live.generation){
  if(!object(e)||stream!==this.v.live.generation||e.stream!==undefined&&e.stream!==stream||e.epoch!==this.v.live.epoch)return;
  if(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId)return;
  if(e.type==='phase'){if(object(e.state)){this.sync(e.state,stream);return}this.eventId=e.id;if(e.phase!=='online')this.clear();return}
  if(!this.bound()||!this.v.live.ready)return;this.eventId=e.id;
  if(e.type==='inventory_operation'){
   const changed=this.applyOperation(e.operation);this.paint();if(changed&&['unconfirmed','conflict'].includes(this.operation.status))void this.refreshOnce(this.flight);return;
  }
  // Root projects authoritative inventory/character_color before forwarding events.
  // Neither the live color nor a later full snapshot supplies a missing receipt.
  this.paint();
 }
 paint(){
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='源物品、发色、角色或连接已变化，请重新选择。'}
  const gate=this.gate(),p=this.preview,pr=p?.profile;
  this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`使用 ${pr.name}：头发染为固定${ROWS[pr.item][1]}，消耗 1 件。${p.expected_color===pr.color?'当前已是相同发色，仍会消耗 1 件。':''}确认后以服务器结果为准。`:'从背包选择染色药，预览固定发色后确认使用 1 件；取消不发送请求。';
  const history=this.previous?'上次染色记录未完整确认；当前状态仅供核对，不补记旧请求成功。':'';
  this.$('status').textContent=[this.bound()&&this.operation?labels[this.operation.status]:this.bound()?history:'',this.note,gate].filter(Boolean).join(' ');
 }
}
root.DyeItemUI=DyeItemUI;
if(typeof module==='object'&&module.exports)module.exports=DyeItemUI;
})(typeof window==='object'?window:globalThis);
