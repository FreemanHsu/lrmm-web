/* Capability-gated ordinary stack transfer and plain single-item swap. Only server events change the pocket projection. */
(function(root){
'use strict';
const FIELDS=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const ZERO=['option','option_level','duration','synergy','synergy_level'];
const LEGACY_ITEMS=[311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391];
const TRANSFER_ITEMS=[...LEGACY_ITEMS,357].sort((a,b)=>a-b);
function capability(snapshot,key,version,items){
 if(!Object.hasOwn(snapshot,key))return false;
 const value=snapshot[key];
 return !!value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===3
  &&['profile_id','items','max_count'].every(k=>Object.hasOwn(value,k))
  &&value.profile_id==='ordinary-stack-transfer-v'+version&&value.max_count===999
  &&Array.isArray(value.items)&&value.items.length===items.length&&Object.keys(value.items).length===items.length
  &&items.every((id,i)=>Object.hasOwn(value.items,i)&&value.items[i]===id);
}
const LOCKED=['pending','conflict','unconfirmed'];
const STATES=['pending','confirmed','rejected','conflict','unconfirmed'];
const copy=value=>value==null?null:JSON.parse(JSON.stringify(value));
const slot=value=>Number.isInteger(value)&&value>=0&&value<80;
const record=(item,index)=>!!item&&typeof item==='object'&&!Array.isArray(item)&&slot(index)&&item.slot===index&&Object.keys(item).length===FIELDS.length&&FIELDS.every(k=>Object.hasOwn(item,k)&&Number.isInteger(item[k]))&&ZERO.every(k=>item[k]===0);
// Known receipts remain readable even when the current server lacks this capability.
const ordinary=(item,index)=>record(item,index)&&TRANSFER_ITEMS.includes(item.item)&&item.count>=1&&item.count<=999;
const single=(item,index)=>record(item,index)&&item.item>0&&item.item<=65535&&item.count===1;
const swapPair=(a,ai,b,bi)=>single(a,ai)&&single(b,bi)&&a.item!==b.item;
const itemName=item=>window.GAME_CATALOG?.items?.[item.item]?.name||`物品${item.item}`;
const modeName=mode=>mode==='swap'?'交换':mode==='split'?'拆分':'合并';
const same=(a,b)=>a===null||b===null?a===b:FIELDS.every(k=>a?.[k]===b?.[k])&&Object.keys(a||{}).length===Object.keys(b||{}).length;
class InventoryTransferUI {
 constructor(view){
  this.v=view;this.$=view.$|| (id=>document.getElementById(id));this.generation=0;this.world=null;this.familyEnabled=false;this.leafEnabled=false;this.pocket={};this.operation=null;this.previous=null;this.flight=null;this.uncertain=false;this.note='';this.lastId=0;this.shared={};this.retired=new Set();this.authoritative=false;this.resetChoice();
  this.$('inventory-transfer-source').onchange=e=>this.selectSource(e.target.value);
  this.$('inventory-transfer-target').onchange=e=>this.selectTarget(e.target.value);
  this.$('inventory-transfer-count').oninput=e=>this.setQuantity(e.target.value);
  this.$('inventory-transfer-confirm').onclick=()=>this.confirm();
  this.$('inventory-transfer-cancel').onclick=()=>this.cancel();this.paint();
 }
 resetChoice(){this.previewGuard=null;this.source=null;this.target=null;this.sourceItem=null;this.targetItem=null;this.quantity='';this.choice=null}
 context(){return {generation:this.generation,epoch:this.epoch,stream:this.stream,world:this.world}}
 current(c){return c.generation===this.generation&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world}
 sync(snapshot){
  const state=snapshot&&Object.hasOwn(snapshot,'world')?snapshot:{world:snapshot},epoch=state.epoch??this.v.live.epoch;
  if(epoch!==this.v.live.epoch)return;
  const previous=this.operation,previousFlight=this.flight,previousAuthority=this.authoritative,sameEpoch=this.epoch===epoch;
  if(!sameEpoch){this.retired.clear();this.authoritative=false}
  this.generation++;this.epoch=epoch;this.stream=this.v.live.generation;this.world=state.world||null;
  this.leafEnabled=capability(state,'inventory_transfer_capability_v2',2,TRANSFER_ITEMS);
  this.familyEnabled=this.leafEnabled||capability(state,'inventory_transfer_capability',1,LEGACY_ITEMS);
  this.snapshotReady=state.ready!==false;
  // Snapshot-only history never becomes the current intent or owns its locks.
  this.previous=this.validPrevious(this.world?.inventory_previous)?copy(this.world.inventory_previous):null;
  this.lastId=state.last_event_id??this.lastId;this.pocket=copy(this.world?.inventory?.pocket)||{};this.resetChoice();this.flight=null;this.note='';
  this.shared={inventory:this.world?.inventory_operation,skill:this.world?.skill_operation,shop:this.world?.shop_operation,pickup:copy(this.world?.pickup_pending)||{},pets:this.world?.pets_snapshot_complete,skills:this.world?.skills_snapshot_complete};
  const incoming=this.validOperation(this.world?.inventory_operation)?copy(this.world.inventory_operation):null;
  if(sameEpoch&&incoming&&previous&&incoming.request_id!==previous.request_id)this.retired.add(previous.request_id);
  this.operation=incoming||(sameEpoch?previous:null);
  if(incoming)this.authoritative=true;
  if(sameEpoch&&previous&&incoming?.request_id===previous.request_id&&previous.status!=='pending'&&previousAuthority)this.operation=previous;
  if(this.operation&&!sameEpoch&&this.operation.epoch!==undefined&&this.operation.epoch!==epoch)this.operation={...this.operation,prior_session:true};
  this.uncertain=!!(sameEpoch&&this.uncertain&&!incoming);
  // A same-epoch read refresh is not a cancellation of an in-flight HTTP request.
  // Rebind only the same pending request; a different/terminal authority supersedes it.
  if(sameEpoch&&previousFlight&&this.operation?.request_id===previousFlight.request_id&&this.operation.status==='pending'){
   this.flight=previousFlight;this.flight.context=this.context();
  }
  this.paint();if(this.flight?.outcome)void this.settleFlight(this.flight);
 }
 clear(){
  this.generation++;this.world=null;this.familyEnabled=false;this.leafEnabled=false;this.pocket={};this.previous=null;this.resetChoice();this.note='连接变化，等待权威背包同步；不会自动重发。';this.paint();
 }
 ready(){return !!this.world&&this.snapshotReady&&this.v.live.ready&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.shared.pets===true&&this.shared.skills===true}
 operationLocked(op){return !!op&&!op.prior_session&&LOCKED.includes(op.status)}
 localBusy(){
  const w=this.world;
  return !!(this.flight||this.uncertain||this.operationLocked(this.operation)||[this.shared.inventory,this.shared.skill,this.shared.shop,w?.inventory_operation,w?.skill_operation,w?.shop_operation].some(op=>this.operationLocked(op)&&!(this.operation?.request_id===op.request_id&&this.operation.status!=='pending'))||Object.keys(this.shared.pickup||{}).length||Object.keys(w?.pickup_pending||{}).length);
 }
 locked(){return !!(window.petUI?.busy||window.petReviveUI?.busy||window.petSynthesisUI?.busy||(window.storageUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||window.petHealUI?.busy||window.fireballUI?.busy||(window.monsterStunUI?.busy||window.petStatItemUI?.busy))||window.skillLearningUI?.busy||window.questActionUI?.busy))||this.localBusy())}
 readSlot(value){return typeof value==='number'?slot(value)?value:null:typeof value==='string'&&/^(0|[1-7]?[0-9])$/.test(value)?Number(value):null}
 quantitySource(item,index){return ordinary(item,index)&&(item.item===357?this.leafEnabled:this.familyEnabled||item.item===3704)}
 quantityTarget(source,sourceSlot,target,targetSlot){return slot(targetSlot)&&sourceSlot!==targetSlot&&this.quantitySource(source,sourceSlot)&&(target===null?source.count>1:this.quantitySource(target,targetSlot)&&source.item===target.item&&target.count<999)}
 sourceAllowed(item,index){return this.quantitySource(item,index)||single(item,index)}
 targetAllowed(index){const item=this.pocket[index]??null;return slot(index)&&index!==this.source&&(swapPair(this.sourceItem,this.source,item,index)||this.quantityTarget(this.sourceItem,this.source,item,index))}
 selectionValid(){return this.sourceAllowed(this.sourceItem,this.source)&&same(this.sourceItem,this.pocket[this.source]??null)&&this.targetAllowed(this.target)&&same(this.targetItem,this.pocket[this.target]??null)}
 selectSource(value){
  this.paint();if(!this.ready()||this.locked())return;
  this.resetChoice();const index=this.readSlot(value),item=this.pocket[index];
  if(this.sourceAllowed(item,index)){this.source=index;this.sourceItem=copy(item)}
  this.note='';this.paint();
 }
 selectTarget(value){
  this.paint();if(!this.ready()||this.locked()||this.source===null)return;
  this.previewGuard=null;
  this.target=null;this.targetItem=null;this.quantity='';this.choice=null;
  const index=this.readSlot(value);if(this.targetAllowed(index)){this.target=index;this.targetItem=copy(this.pocket[index]??null)}
  this.note='';if(swapPair(this.sourceItem,this.source,this.targetItem,this.target))this.setQuantity('1');else this.paint();
 }
 setQuantity(value){
  this.paint();if(!this.ready()||this.locked())return;
  this.quantity=typeof value==='string'?value:'';this.choice=null;this.note='';
  if(this.selectionValid()&&/^[1-9][0-9]{0,2}$/.test(this.quantity)){
   const count=Number(this.quantity),s=this.sourceItem,t=this.targetItem;
   const swapping=swapPair(s,this.source,t,this.target);
   if(swapping?count===1:this.quantityTarget(s,this.source,t,this.target)&&count<=s.count&&(t?t.count+count<=999:count<s.count))this.choice={...this.context(),source_slot:this.source,target_slot:this.target,count,expected_source:copy(s),expected_target:copy(t),mode:swapping?'swap':t?'merge':'split'};
  }
  this.paint();
 }
 previewTransfer(source,target,expectedSource,expectedTarget,guard){
  this.paint();if(typeof guard!=='function'||!guard()||!this.ready()||this.locked()||!this.sourceAllowed(expectedSource,source)||!same(expectedSource,this.pocket[source]??null)||!same(expectedTarget,this.pocket[target]??null))return false;
  this.selectSource(source);this.selectTarget(target);
  if(this.source!==source||this.target!==target)return false;
  this.previewGuard=guard;this.paint();return this.previewGuard===guard;
 }
 choiceValid(c){return !!c&&(!this.previewGuard||this.previewGuard())&&this.current(c)&&this.selectionValid()&&c.source_slot===this.source&&c.target_slot===this.target&&c.count===Number(this.quantity)&&same(c.expected_source,this.sourceItem)&&same(c.expected_target,this.targetItem)}
 cancel(){this.resetChoice();this.note=this.locked()?'已关闭选择；已发送的请求不能撤销，仍等待权威结果。':'已取消选择，未发送转移请求。';this.paint()}
 validOperation(op){
  return !!op&&op.kind==='transfer'&&typeof op.request_id==='string'&&op.request_id.length>0&&STATES.includes(op.status)&&slot(op.source_slot)&&slot(op.target_slot)&&op.source_slot!==op.target_slot&&Number.isInteger(op.count)&&op.count>=1&&(op.mode==='swap'?op.count===1&&swapPair(op.item,op.source_slot,op.target_item,op.target_slot):ordinary(op.item,op.source_slot)&&(op.mode==='split'?op.target_item===null&&op.count<op.item.count:op.mode==='merge'&&ordinary(op.target_item,op.target_slot)&&op.item.item===op.target_item.item&&op.count<=op.item.count&&op.target_item.count+op.count<=999));
 }
 validPrevious(previous){
  return !!previous&&typeof previous==='object'&&!Array.isArray(previous)&&Object.keys(previous).length===3&&['original_epoch','prior_session','operation'].every(k=>Object.hasOwn(previous,k))&&previous.prior_session===true&&Number.isSafeInteger(this.epoch)&&Number.isSafeInteger(previous.original_epoch)&&previous.original_epoch>=0&&previous.original_epoch<this.epoch&&this.validOperation(previous.operation)&&/^[A-Za-z0-9_-]{1,80}$/.test(previous.operation.request_id)&&['unconfirmed','conflict'].includes(previous.operation.status)&&(previous.operation.epoch===undefined||previous.operation.epoch===previous.original_epoch);
 }
 event(e){
  if(e.type==='phase'){
   if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
   if(e.phase!=='online')this.clear();return;
  }
  if(e.type==='ready'){this.paint();return}
  if(!this.world||e.epoch!==this.epoch||e.epoch!==this.v.live.epoch||this.stream!==this.v.live.generation)return;
  if(e.id!==undefined){if(!Number.isInteger(e.id)||e.id<=this.lastId)return;this.lastId=e.id}
  if(e.type==='inventory')this.pocket=copy(e.inventory?.pocket)||{};
  if(e.type==='inventory_delta'&&slot(e.slot)){if(e.item===null)delete this.pocket[e.slot];else this.pocket[e.slot]=copy(e.item)}
  if(e.type==='pet_snapshot')this.shared.pets=e.complete===true;
  if(e.type==='skills_state')this.shared.skills=e.complete===true;
  if(e.type==='skill_operation')this.shared.skill=copy(e.operation);
  if(e.type==='shop_operation')this.shared.shop=copy(e.operation);
  if(e.type==='pickup_requested')this.shared.pickup[e.drop_id]=true;
  if(['pickup','pickup_unconfirmed','drop_removed'].includes(e.type))delete this.shared.pickup[e.drop_id];
  if(e.type==='inventory_operation'){
   const op=e.operation;
   if(op?.epoch!==undefined&&op.epoch!==this.epoch)return;
   if(op?.request_id===this.previous?.operation.request_id&&op?.request_id!==this.operation?.request_id)return;
   if(op?.kind==='transfer'&&!this.validOperation(op))return;
   if(this.retired.has(op?.request_id))return;
   if(this.operationLocked(this.operation)&&this.operation.request_id!==op?.request_id)return;
   if(this.operation?.request_id===op?.request_id&&this.operation.status!=='pending'&&this.authoritative)return;
   this.shared.inventory=copy(op);
   if(this.validOperation(op)){
    if(this.operation&&this.operation.request_id!==op.request_id)this.retired.add(this.operation.request_id);
    this.operation=copy(op);this.authoritative=true;this.uncertain=false;this.note='';
    if(op.status!=='pending')this.flight=null;
    this.resetChoice();
   }
  }
  this.paint();
 }
 ownedFlight(token){return this.flight===token&&token.epoch===this.epoch&&token.epoch===this.v.live.epoch&&this.operation?.request_id===token.request_id&&this.operation.status==='pending'}
 async settleFlight(token){
  // While disconnected, retain the result for a same-epoch authoritative snapshot.
  if(!this.ownedFlight(token)||!this.world||!this.current(token.context)||!token.outcome||token.handled)return;
  token.handled=true;const {result,error}=token.outcome;
  try{
   if(error?.serverRejected){
    this.operation={...this.operation,status:'rejected'};this.authoritative=false;this.uncertain=false;this.note=String(error.message||'网关拒绝转移请求。');
    if(this.shared.inventory?.request_id===token.request_id)this.shared.inventory=null;
   }else if(error||result?.status!=='pending'){
    this.uncertain=true;this.note='转移结果未明，正在读取权威状态；不会自动重发。';this.paint();
    try{await this.v.live.refresh()}catch(refreshError){if(this.ownedFlight(token)&&this.current(token.context))this.note='转移结果未明，权威状态刷新未完成；不会自动重发。'}
   }
  }finally{
   if(this.flight===token){this.flight=null;this.paint()}
  }
 }
 async confirm(){
  this.paint();const choice=this.choice;if(!this.ready()||this.locked()||!this.choiceValid(choice))return;
  const c=this.context(),request_id=crypto.randomUUID(),token={request_id,epoch:c.epoch,context:c};
  if(this.operation)this.retired.add(this.operation.request_id);
  this.authoritative=false;this.flight=token;this.uncertain=false;this.operation={kind:'transfer',request_id,epoch:c.epoch,source_slot:choice.source_slot,target_slot:choice.target_slot,count:choice.count,item:copy(choice.expected_source),target_item:copy(choice.expected_target),mode:choice.mode,status:'pending'};
  this.resetChoice();this.note='';this.paint();
  // Local close/selection invalidation never changes this request's ownership.
  try{
   const result=await this.v.live.post('/api/inventory/transfer',{epoch:c.epoch,request_id,source_slot:choice.source_slot,target_slot:choice.target_slot,count:choice.count,expected_source:copy(choice.expected_source),expected_target:copy(choice.expected_target)});
   if(this.ownedFlight(token))token.outcome={result};
  }catch(error){if(this.ownedFlight(token))token.outcome={error}}
  await this.settleFlight(token);
 }
 paint(){
  if(this.previewGuard&&!this.previewGuard()){this.resetChoice();this.note='拖放预览已失效，请重新选择。'}
  if(this.source!==null&&(!same(this.sourceItem,this.pocket[this.source]??null)||(this.target!==null&&!this.selectionValid()))){this.resetChoice();if(!this.operationLocked(this.operation))this.note='源槽或目标槽已变化，请重新选择并输入数量。'}
  if(this.choice&&!this.choiceValid(this.choice))this.choice=null;
  const ready=this.ready(),locked=this.locked(),$=this.$;
  const options=(id,rows,value)=>{const node=$(id),signature=JSON.stringify(rows);if(node.transferRows!==signature){node.transferRows=signature;node.replaceChildren(...rows.map(([value,label])=>{const el=document.createElement('option');el.value=String(value);el.textContent=label;return el}))}node.value=value===null?'':String(value)};
  options('inventory-transfer-source',[['','请选择源槽…'],...Object.entries(this.pocket).filter(([index,item])=>this.sourceAllowed(item,Number(index))).sort((a,b)=>Number(a[0])-Number(b[0])).map(([index,item])=>[index,`槽 ${index} · ${itemName(item)} × ${item.count}`])],this.source);
  options('inventory-transfer-target',[['','请选择目标槽…'],...Array.from({length:80},(_,i)=>i).filter(i=>this.source!==null&&this.targetAllowed(i)).map(i=>[i,this.pocket[i]?`槽 ${i} · ${itemName(this.pocket[i])} × ${this.pocket[i].count}`:`槽 ${i} · 空槽`])],this.target);
  $('inventory-transfer-source').disabled=!ready||locked;
  $('inventory-transfer-target').disabled=!ready||locked||this.source===null;
  $('inventory-transfer-count').value=this.quantity;$('inventory-transfer-count').disabled=!ready||locked||this.target===null||swapPair(this.sourceItem,this.source,this.targetItem,this.target);
  $('inventory-transfer-confirm').disabled=!ready||locked||!this.choice;
  $('inventory-transfer-confirm').textContent=this.choice?.mode==='swap'?'确认交换':'确认数量转移';
  $('inventory-transfer-cancel').disabled=this.source===null&&this.target===null&&!this.quantity;
  const c=this.choice,s=this.sourceItem,t=this.targetItem;
  $('inventory-transfer-preview').textContent=c?.mode==='swap'?`交换槽 ${c.source_slot} 的${itemName(s)}与槽 ${c.target_slot} 的${itemName(t)}，各1件；不使用、不丢弃物品。确认后发送。`:c?`${modeName(c.mode)} ${c.count} 个：源槽 ${c.source_slot} ${s.count} → ${s.count-c.count}；目标槽 ${c.target_slot} ${t?.count||0} → ${(t?.count||0)+c.count}。两槽总数 ${s.count+(t?.count||0)} 不变；确认后发送。`:this.target!==null?`源槽 ${this.source} × ${s.count}；目标槽 ${this.target} × ${t?.count||0}。请输入整数数量 1–${t?Math.min(s.count,999-t.count):s.count-1}。`:`选择${this.familyEnabled?'已支持的普通堆叠物品':'普通3704'}拆分合并，或两个不同种类的单件永久物品交换位置。`;
  if(s&&this.quantitySource(s,this.source)){
   if(t&&!c&&/^[1-9][0-9]*$/.test(this.quantity)&&Number(this.quantity)+t.count>999){
    $('inventory-transfer-preview').textContent='每堆最多 999 个。目标槽还可合入 '+(999-t.count)+' 个，请修改数量。';
   }else if(this.target===null&&Object.values(this.pocket).some(r=>r?.slot!==this.source&&r?.item===s.item&&r.count===999)){
    $('inventory-transfer-preview').textContent='同款物品已满 999 个的槽位无法继续合并。可选择其他目标槽。';
   }
  }
  const messages={pending:'转移待确认：等待服务器同步两个槽位；发送后不能撤销。',confirmed:this.operation?.mode==='swap'?'服务器已确认物品交换，两个槽位已同步。':'服务器已确认数量转移，两个槽位已同步。',rejected:'转移未完成；请核对权威背包后重新选择。',conflict:'转移结果冲突，等待权威状态恢复；不会自动重发。',unconfirmed:'转移未完整确认，等待权威状态恢复；不会自动重发。'};
  const op=this.operation,operationText=op?`${op.prior_session?'上次记录：':''}${modeName(op.mode)} ${op.count} 个（源槽 ${op.source_slot} → 目标槽 ${op.target_slot}）。${messages[op.status]}`:'';
  const history=ready&&!op?this.previous?.operation:null;
  const historyText=history?`上次记录：${modeName(history.mode)} ${history.count} 个（源槽 ${history.source_slot} → 目标槽 ${history.target_slot}）。${history.status==='conflict'?'此前操作结果冲突，未完整确认':'此前操作未完整确认'}；当前背包已重新同步，请核对后重新选择。此记录不会自动重发，也不表示操作成功。`:'';
  $('inventory-transfer-status').textContent=[this.note|| (this.uncertain?'转移结果未明，等待权威状态恢复；不会自动重发。':''),operationText,historyText,!ready?'等待连接及完整快照。':locked&&!op?'其他操作尚未结束，请等待同步。':''].filter(Boolean).join(' ');
 }
}
root.InventoryTransferUI=InventoryTransferUI;
})(window);
