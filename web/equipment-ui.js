/* Ordinary equipment intents. Profiles and result receipts belong to the gateway. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const integer=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(o,keys)=>object(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const equal=(a,b)=>{
 if(a===b)return true;
 if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]));
 if(!object(a)||!object(b))return false;
 const keys=Object.keys(a);return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
};
const itemKeys=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const profileKeys=['item','required_level','allowed_slots','ordinary','can_equip_type'];
const operationKeys=['kind','request_id','epoch','actor','pocket_slot','equipment_slot','item'];
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const labels={pending:'已提交，等待服务器装备资产与角色状态同步；发送后不能撤销。',confirmed:'服务器已确认装备资产与角色状态同步。',unconfirmed:'装备结果未确认，请同步当前连接核对；不会自动重发。',conflict:'装备结果冲突，请同步当前连接核对；不会自动重发。'};
function validItem(i,max){return exact(i,itemKeys)&&integer(i.slot,max)&&integer(i.item,65535)&&i.item>0&&i.count===1&&i.duration===0&&['option','option_level','synergy','synergy_level'].every(k=>integer(i[k],255))}
function validProfile(p,key){return exact(p,profileKeys)&&integer(p.item,65535)&&p.item>0&&String(p.item)===key&&integer(p.required_level,255)&&p.ordinary===true&&typeof p.can_equip_type==='boolean'&&Array.isArray(p.allowed_slots)&&p.allowed_slots.length>0&&p.allowed_slots.length<=10&&p.allowed_slots.every(s=>integer(s,10)&&s>0)&&new Set(p.allowed_slots).size===p.allowed_slots.length}
class EquipmentUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('equipment-'+id);this.serial=0;
  this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded=new Set();this.refreshed=new Set();this.clear();
  this.$('source').onchange=()=>this.choose('equip');this.$('worn').onchange=()=>this.choose('unequip');
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 clear(){this.serial++;this.world=null;this.profiles={};this.choice=null;this.note='等待完整入图同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 // Deliberately local: sibling shared locks may call this getter themselves.
 get busy(){return !!(this.flight||this.request||this.unknown||['pending','unconfirmed','conflict'].includes(this.operation?.status))}
 externalBusy(){const w=this.world;return !!((root.growthUI?.busy||root.skillAllocationUI?.busy||(root.selfEvasionUI?.busy||root.petHealUI?.busy||root.fireballUI?.busy||root.monsterStunUI?.busy)||root.skillLearningUI?.busy||root.questActionUI?.busy)||root.shopSaleUI?.busy||root.petReviveScrollUI?.busy||root.petReviveUI?.busy||root.petSynthesisUI?.busy||root.storageUI?.busy||root.starterRewardUI?.busy||root.petUI?.busy||root.gameplay?.busy||root.inventoryTransferUI?.locked?.()||root.shopUI?.locked?.()||root.npcUI?.busy||root.npcUI?.flow?.pending||root.npcUI?.flow?.uncertain||['inventory_operation','shop_operation','pet_operation'].some(k=>['pending','unconfirmed','conflict'].includes(w?.[k]?.status))||w?.skill_operation?.status==='pending'||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length)}
 gate(){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||this.boundMap!==w.map||this.boundActor!==p?.entity_id||!integer(p?.entity_id,65535)||!object(w.inventory?.pocket)||!object(w.inventory?.equipment)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图同步。';
  if(!integer(p.hp,65535)||!integer(p.max_hp,65535)||p.hp===0||p.hp>p.max_hp||p.status===1)return '角色当前无法操作，请等待存活状态同步。';
  if(this.busy||this.externalBusy())return '请等待当前操作完成或同步未确认结果。';
  return '';
 }
 profile(i){const p=this.profiles?.[i?.item];return validProfile(p,String(i?.item))?p:null}
 inspect(kind,item){
  const max=kind==='equip'?79:10,p=this.profile(item),inv=this.world?.inventory;
  if(!validItem(item,max)||kind==='unequip'&&item.slot===0||!p)return {reason:'此物品暂无可信的普通装备能力，不能提交。'};
  if(kind==='unequip'){
   if(!p.allowed_slots.includes(item.slot))return {reason:'当前装备槽不在服务器提供的普通候选槽中。'};
   if(!Array.from({length:80},(_,s)=>s).some(s=>!inv?.pocket?.[s]))return {reason:'背包已满，请先腾出一个空格再脱下。'};
   return {reason:'',equipment_slot:item.slot};
  }
  if(!p.can_equip_type)return {reason:'当前角色类型不能穿戴此装备。'};
  const level=this.world?.player?.level;
  if(!integer(level,65535))return {reason:'角色等级尚未完整同步。'};
  if(level<p.required_level)return {reason:`需要 ${p.required_level} 级，当前 ${level} 级。`};
  const slot=p.allowed_slots.find(s=>!inv?.equipment?.[s]);
  if(slot===undefined)return {reason:'候选装备槽已占用，请先单独脱下；不会自动交换。'};
  return {reason:'',equipment_slot:slot};
 }
 choiceValid(){const c=this.choice;return !!c&&this.current(c)&&equal(c.inventory,this.world?.inventory)&&equal(c.player,this.world?.player)&&equal(c.profiles,this.profiles)}
 choose(kind){
  const value=this.$(kind==='equip'?'source':'worn').value;this.choice=null;
  if(!this.gate()&&/^(?:[0-9]|[1-7][0-9])$/.test(value)){
   const slot=Number(value),item=this.world.inventory[kind==='equip'?'pocket':'equipment'][slot];
   if(object(item)&&item.slot===slot&&(kind==='equip'||slot>=1&&slot<=10))this.choice={...this.context(),kind,item:copy(item),inventory:copy(this.world.inventory),player:copy(this.world.player),profiles:copy(this.profiles)};
  }
  this.note='';this.paint();
 }
 cancel(){this.choice=null;this.note=this.busy?'已关闭选择；已发送的装备操作仍等待服务器结果，不能撤销。':'已取消预览，未发送装备请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){
  return object(op)&&['equip','unequip'].includes(op.kind)&&requestId(op.request_id)&&integer(op.epoch)&&op.epoch===epoch&&integer(op.actor,65535)&&integer(op.pocket_slot,79)&&integer(op.equipment_slot,10)&&op.equipment_slot>0&&validItem(op.item,op.kind==='equip'?79:10)&&op.item.slot===(op.kind==='equip'?op.pocket_slot:op.equipment_slot)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&['pending','assets_confirmed','unconfirmed','conflict'].includes(op.assets_status)&&['inventory_observed','equipment_observed','assets_confirmed','stats_observed'].every(k=>typeof op[k]==='boolean')&&(!op.assets_confirmed||op.inventory_observed&&op.equipment_observed)&&(op.status!=='confirmed'||op.assets_status==='assets_confirmed'&&op.assets_confirmed&&op.stats_observed);
 }
 applyOperation(op){
  if(!this.validOperation(op)||op.actor!==this.boundActor||op.prior_session===true||this.superseded.has(op.request_id))return false;
  const old=this.operation,bound=this.request;
  // Unequip has no client-specified destination: bind its server pocket_slot only once received.
  if(bound&&operationKeys.some(k=>!(bound.kind==='unequip'&&k==='pocket_slot')&&!equal(bound[k],op[k])))return false;
  if(old?.request_id===op.request_id){if(operationKeys.some(k=>!equal(old[k],op[k])))return false;if(old.status!=='pending')return false}
  else if(old&&['pending','unconfirmed','conflict'].includes(old.status))return false;
  if(old&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.operation=copy(op);this.choice=null;this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  const same=this.boundEpoch===state.epoch;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=this.v.live.generation;this.world=state.world;this.boundMap=this.world?.map;this.boundActor=this.world?.player?.entity_id;this.choice=null;this.note='';
  const cap=state.equipment_capabilities;
  this.profiles=exact(cap,['items'])&&object(cap.items)&&Object.entries(cap.items).every(([k,p])=>validProfile(p,k))?copy(cap.items):{};
  if(!same){this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded.clear();this.refreshed.clear()}
  const waiting=this.request||(this.operation?.status==='pending'?this.operation:null),history=state.equipment_operations;
  if(waiting&&Array.isArray(history)&&history.length<=256&&history.every(r=>this.validOperation(r)&&r.prior_session!==true)&&new Set(history.map(r=>r.request_id)).size===history.length){const own=history.find(r=>r.request_id===waiting.request_id);if(own)this.applyOperation(own)}
  const op=state.equipment_operation;
  if(op?.prior_session===true){if(op.epoch<this.v.live.epoch&&op.status!=='pending'&&this.validOperation(op,op.epoch))this.previousOperation=copy(op)}else if(op)this.applyOperation(op);
  this.paint();
 }
 async refreshOnce(token){
  const waiting=()=>token.epoch===this.v.live.epoch&&(this.request?.request_id===token.request_id||this.operation?.request_id===token.request_id&&['pending','unconfirmed','conflict'].includes(this.operation.status));
  const key=`${token.epoch}:${token.request_id}`;if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  try{await this.v.live.refresh()}catch{if(waiting()){this.unknown=true;this.note='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.choiceValid())return;
  const c=this.choice,check=this.inspect(c.kind,c.item);if(check.reason)return;
  const id=crypto.randomUUID(),body={epoch:c.epoch,request_id:id,equipment_slot:check.equipment_slot,expected_item:copy(c.item)};
  if(c.kind==='equip')body.pocket_slot=c.item.slot;
  const token={...c,request_id:id};
  this.request={kind:c.kind,request_id:id,epoch:c.epoch,actor:c.actor,equipment_slot:check.equipment_slot,item:copy(c.item)};
  if(c.kind==='equip')this.request.pocket_slot=c.item.slot;
  if(this.operation)this.superseded.add(this.operation.request_id);
  this.operation=null;this.flight=token;this.choice=null;this.unknown=false;this.note='装备请求发送中，等待服务器确认；发送后不能撤销。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/equipment/'+c.kind,body);
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||this.operation.status==='pending')){
    if(error.serverRejected&&!this.operation){this.superseded.add(id);this.request=null;this.note='网关未提交装备操作：'+error.message}
    else if(!error.serverRejected){this.unknown=true;this.note='装备结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{
   if(this.flight===token){this.flight=null;if(token.epoch===this.v.live.epoch&&this.request?.request_id===id&&!this.current(token))refresh=true;this.paint()}
  }
  if(refresh)await this.refreshOnce(token);
 }
 event(e){
  if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.world||this.boundStream!==this.v.live.generation)return;
  let changed=false;if(e.type==='equipment_operation'&&e.epoch===this.v.live.epoch)changed=this.applyOperation(e.operation);
  this.paint();
  if(changed&&['unconfirmed','conflict'].includes(this.operation.status))void this.refreshOnce(this.operation);
 }
 name(item){return root.GAME_CATALOG?.items?.[item]?.name||`物品 ${item}`}
 operationText(){
  const describe=op=>`${op.kind==='equip'?'穿上':'脱下'}「${this.name(op.item.item)}」· 装备槽 ${op.equipment_slot}：${labels[op.status]}`;
  if(this.operation)return describe(this.operation)+(this.operation.status==='pending'&&this.operation.assets_confirmed?' 装备资产已到齐，仍等待角色状态。':'');
  if(this.request)return '装备操作等待服务器结果；收起面板不会撤销操作。';
  return this.previousOperation?'上次操作记录：'+describe(this.previousOperation)+' 此记录不确认当前操作。':'';
 }
 paint(){
  if(this.choice&&!this.choiceValid()){this.choice=null;this.note='装备、背包、角色或能力已变化，请重新选择。'}
  const option=(value,textContent,disabled=false)=>({value,textContent,disabled});
  const update=(node,...rows)=>{
   const signature=JSON.stringify(rows);
   if(node.gearRows===signature)return;
   node.replaceChildren(...rows.map(row=>Object.assign(document.createElement('option'),row)));
   node.gearRows=signature;
  };
  const rows=(kind,max)=>{const result=[];for(let s=kind==='equip'?0:1;s<=max;s++){const i=this.world?.inventory?.[kind==='equip'?'pocket':'equipment']?.[s];if(object(i)){const restriction=this.inspect(kind,i).reason;result.push(option(String(s),`${kind==='equip'?'背包':'装备'}槽 ${s} · ${this.name(i.item)} × ${i.count}`+(restriction?' · '+restriction:'')))}}return result};
  const sources=rows('equip',79),worn=rows('unequip',10),gate=this.gate(),c=this.choice,check=c?this.inspect(c.kind,c.item):null;
  update(this.$('source'),option('','请选择背包装备…'),...sources);this.$('source').value=c?.kind==='equip'?String(c.item.slot):'';this.$('source').disabled=!!gate||!sources.length;
  update(this.$('worn'),option('','请选择已穿装备…'),...worn);this.$('worn').value=c?.kind==='unequip'?String(c.item.slot):'';this.$('worn').disabled=!!gate||!worn.length;
  this.$('preview').textContent=c?`${c.kind==='equip'?'穿上':'脱下'}「${this.name(c.item.item)}」：${check.reason||(c.kind==='equip'?`背包槽 ${c.item.slot} → 装备槽 ${check.equipment_slot}。不会自动交换。`:`装备槽 ${c.item.slot} → 由服务器选择首个空背包格。`)} 附加 ${c.item.option}/${c.item.option_level}，协同 ${c.item.synergy}/${c.item.synergy_level}；属性以服务器同步为准。`:'选择一件背包装备或已穿装备，查看限制并确认单次操作。';
  this.$('confirm').disabled=!!gate||!c||!!check?.reason;this.$('cancel').disabled=!c;
  this.$('status').textContent=[this.operationText(),this.note,gate].filter(Boolean).join(' ');
 }
}
root.EquipmentUI=EquipmentUI;
})(window);
