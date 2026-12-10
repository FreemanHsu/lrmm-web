/* Ordinary 8115, one pocket pet. Only authoritative receipts settle results. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const integer=(x,max)=>Number.isInteger(x)&&x>=0&&x<=max;
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const equal=(a,b)=>{
 if(a===b)return true;
 if(!object(a)||!object(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>equal(x,b[i]));
 const keys=Object.keys(a);return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
};
const itemKeys=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const operationKeys=['kind','request_id','epoch','item_slot','pocket_slot','source_generation','item_count_before','gold_before'];
const labels={pending:'卷轴复活已提交，等待服务器完整确认；发送后不能撤销。',confirmed:'服务器已完整确认本次卷轴复活。',conflict:'卷轴复活状态冲突，请同步当前连接并核对；不会自动重发。',unconfirmed:'卷轴复活结果未确认，请同步当前连接并核对；不会自动重发。'};
class PetReviveScrollUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('pet-revive-scroll-'+id);this.serial=0;
  this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded=new Set();this.clear();
  this.$('item').onchange=()=>this.chooseItem();this.$('source').onchange=()=>this.choose();
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 clear(){this.serial++;this.world=null;this.itemSelection=null;this.choice=null;this.note='等待完整入图同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world}
 get busy(){return !!(this.flight||this.request||this.unknown||['pending','conflict','unconfirmed'].includes(this.operation?.status))}
 externalBusy(){const w=this.world;return !!((root.growthUI?.busy||root.skillAllocationUI?.busy||(root.selfEvasionUI?.busy||root.petHealUI?.busy||root.fireballUI?.busy||root.monsterStunUI?.busy)||root.skillLearningUI?.busy||root.questActionUI?.busy)||(root.equipmentUI?.busy||root.petEquipmentUI?.busy)||root.shopSaleUI?.busy||root.petReviveUI?.busy||root.petSynthesisUI?.busy||root.storageUI?.busy||root.starterRewardUI?.busy||root.petUI?.busy||w?.skill_operation?.status==='pending'||['pending','conflict','unconfirmed'].includes(w?.shop_operation?.status)||['pending','conflict','unconfirmed'].includes(w?.inventory_operation?.status)||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length||root.shopUI?.flow?.pending||root.shopUI?.flow?.uncertain||root.shopUI?.openFlight||root.shopUI?.closeFlight||root.shopUI?.intent||root.shopUI?.uncertain||root.shopUI?.purchaseLocked?.()||root.shopUI?.buyFlight||root.shopUI?.buyUncertain||root.npcUI?.flow?.pending||root.npcUI?.flow?.uncertain||root.npcUI?.busy||root.inventoryTransferUI?.locked?.()||root.gameplay?.busy||['pending','conflict','unconfirmed'].includes(w?.pet_operation?.status))}
 gate(){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图与宠物同步。';
  if(!integer(p?.hp,65535)||!integer(p?.max_hp,65535)||p.hp===0||p.hp>p.max_hp||p.status===1)return '角色当前无法操作，请等待存活状态同步。';
  if(this.busy||this.externalBusy())return '请等待当前操作完成或同步未确认结果。';
  if(!integer(p.gold,4294967295))return '金币尚未完整同步。';
  return '';
 }
 itemSupported(item,slot){return object(item)&&integer(slot,79)&&item.slot===slot&&Object.keys(item).length===itemKeys.length&&itemKeys.every(k=>Object.hasOwn(item,k))&&item.item===8115&&integer(item.count,999)&&item.count>0&&['option','option_level','duration','synergy','synergy_level'].every(k=>item[k]===0)}
 sourceSupported(p,slot){return object(p)&&integer(slot,19)&&p.storage===1&&p.slot===slot&&p.variant===1&&p.stats_current===true&&Number.isSafeInteger(p.generation)&&p.generation>0&&integer(p.equipment_slots,3)}
 itemValid(){const s=this.itemSelection;return !!s&&this.current(s)&&this.itemSupported(s.item,s.item.slot)&&equal(s.item,this.world?.inventory?.pocket?.[s.item.slot])&&s.gold===this.world?.player?.gold}
 choiceValid(){const c=this.choice;return !!c&&this.current(c)&&this.itemValid()&&equal(c.item,this.itemSelection.item)&&this.sourceSupported(c.source,c.source.slot)&&equal(c.source,this.world?.pets?.[`1:${c.source.slot}`])&&c.gold===this.world.player?.gold}
 chooseItem(){
  const value=this.$('item').value;this.itemSelection=null;this.choice=null;
  if(!this.gate()&&/^(?:[0-9]|[1-7][0-9])$/.test(value)){
   const slot=Number(value),item=this.world.inventory?.pocket?.[slot];
   if(this.itemSupported(item,slot))this.itemSelection={...this.context(),item:copy(item),gold:this.world.player.gold};
  }
  this.note=this.itemSelection?'请选择要复活的口袋宠物。':'';this.paint();
 }
 choose(){
  const value=this.$('source').value;this.choice=null;
  if(!this.gate()&&this.itemValid()&&/^(?:[0-9]|1[0-9])$/.test(value)){
   const slot=Number(value),source=this.world.pets?.[`1:${slot}`];
   if(this.sourceSupported(source,slot))this.choice={...this.itemSelection,source:copy(source)};
  }
  this.note=this.choice?'请核对目标和卷轴消耗，再确认复活。':'';this.paint();
 }
 cancel(){this.itemSelection=null;this.choice=null;this.note=this.busy?'已关闭选择；已发送的卷轴复活仍等待服务器结果，不能撤销。':'已取消预览，未发送卷轴复活请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){return object(op)&&op.kind==='pet_revive_scroll'&&requestId(op.request_id)&&integer(op.epoch,Number.MAX_SAFE_INTEGER)&&op.epoch===epoch&&integer(op.item_slot,79)&&integer(op.pocket_slot,19)&&Number.isSafeInteger(op.source_generation)&&op.source_generation>0&&integer(op.item_count_before,999)&&op.item_count_before>0&&integer(op.gold_before,4294967295)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)}
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true||this.superseded.has(op.request_id))return false;
  const old=this.operation,bound=this.request;
  if(bound&&(bound.request_id!==op.request_id||operationKeys.some(k=>bound[k]!==op[k])))return false;
  if(old?.request_id===op.request_id){if(operationKeys.some(k=>old[k]!==op[k]))return false;if(old.status!=='pending')return true}
  else if(old&&['pending','conflict','unconfirmed'].includes(old.status))return false;
  if(old&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.operation=copy(op);this.itemSelection=null;this.choice=null;this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  const sameEpoch=this.boundEpoch===state.epoch;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=this.v.live.generation;this.world=state.world;this.itemSelection=null;this.choice=null;this.note='';
  if(!sameEpoch){this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded.clear()}
  // Recover this page's missed terminal A before accepting latest receipt B.
  const waiting=this.request||(this.operation?.status==='pending'?this.operation:null),receipts=state.pet_revive_scroll_operations;
  if(waiting&&Array.isArray(receipts)&&receipts.length<=256&&receipts.every(r=>this.validOperation(r)&&r.prior_session!==true)&&new Set(receipts.map(r=>r.request_id)).size===receipts.length){
   const match=receipts.find(r=>r.request_id===waiting.request_id);if(match)this.applyOperation(match);
  }
  const op=state.pet_revive_scroll_operation;
  if(op?.prior_session===true){if(op.epoch<this.v.live.epoch&&op.status!=='pending'&&this.validOperation(op,op.epoch))this.previousOperation=copy(op)}
  else if(op)this.applyOperation(op);
  this.paint();
 }
 async confirm(){
  this.paint();if(this.gate()||!this.choiceValid())return;
  const c=this.choice,id=crypto.randomUUID();
  const body={epoch:c.epoch,request_id:id,item_slot:c.item.slot,pocket_slot:c.source.slot,expected_item:copy(c.item),expected_source:copy(c.source),expected_gold:c.gold};
  const token={...c,request_id:id};
  this.request={kind:'pet_revive_scroll',request_id:id,epoch:c.epoch,item_slot:c.item.slot,pocket_slot:c.source.slot,source_generation:c.source.generation,item_count_before:c.item.count,gold_before:c.gold};
  if(this.operation)this.superseded.add(this.operation.request_id);
  this.operation=null;this.flight=token;this.itemSelection=null;this.choice=null;this.unknown=false;this.note='卷轴复活请求发送中，等待服务器确认；发送后不能撤销。';this.paint();
  let refresh=false;
  try{
   await this.v.live.post('/api/pets/revive/scroll',body);
   if(this.current(token)&&this.request?.request_id===id&&!this.operation)refresh=true;
  }catch(error){
   // HTTP is transport only; it cannot overturn an authoritative receipt.
   if(this.current(token)&&this.request?.request_id===id&&!this.operation){
    if(error.serverRejected){this.superseded.add(id);this.request=null;this.note='网关未提交卷轴复活：'+error.message}
    else{this.unknown=true;this.note='卷轴复活结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{
   if(this.flight===token){this.flight=null;if(this.v.live.epoch===token.epoch&&this.request?.request_id===id&&!this.current(token))refresh=true;this.paint()}
  }
  if(refresh&&this.v.live.epoch===token.epoch&&this.request?.request_id===id){
   try{await this.v.live.refresh()}catch{if(this.v.live.epoch===token.epoch&&this.request?.request_id===id){this.unknown=true;this.note='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
  }
 }
 event(e){
  if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.world||e.epoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation)return;
  if(e.type==='pet_revive_scroll_operation')this.applyOperation(e.operation);
  this.paint();
 }
 operationText(){
  const op=this.operation;if(op)return `物品槽 ${op.item_slot} → 口袋槽 ${op.pocket_slot}：${labels[op.status]}`;
  if(this.request)return '卷轴复活等待服务器完整确认；收起面板不会撤销操作。';
  const old=this.previousOperation;return old?`上次操作记录（物品槽 ${old.item_slot} → 口袋槽 ${old.pocket_slot}）：${labels[old.status].replace('本次','上次')} 此记录不确认当前操作。`:'';
 }
 itemName(){return typeof GAME_CATALOG!=='undefined'?GAME_CATALOG.items?.[8115]?.name||'宠物复活卷轴':'宠物复活卷轴'}
 paint(){
  if(this.itemSelection&&!this.itemValid()){this.itemSelection=null;this.choice=null;this.note='物品或金币已变化，请重新选择。'}
  if(this.choice&&!this.choiceValid()){this.choice=null;this.note='宠物状态已变化，请重新选择。'}
  const option=(value,text)=>{const o=document.createElement('option');o.value=value;o.textContent=text;return o};
  const items=[],pets=[];
  for(let slot=0;slot<80;slot++){const item=this.world?.inventory?.pocket?.[slot];if(this.itemSupported(item,slot))items.push(option(String(slot),`物品槽 ${slot} · ${this.itemName()} × ${item.count}`))}
  for(let slot=0;slot<20;slot++){const p=this.world?.pets?.[`1:${slot}`];if(this.sourceSupported(p,slot))pets.push(option(String(slot),`口袋槽 ${slot} · ${p.name||'宠物 #'+p.resource} · 等级 ${p.level??'?'}`))}
  const gate=this.gate(),c=this.choice,s=this.itemSelection;
  this.$('item').replaceChildren(option('','请选择复活卷轴…'),...items);this.$('item').value=s?String(s.item.slot):'';this.$('item').disabled=!!gate||!items.length;
  this.$('source').replaceChildren(option('','请选择口袋宠物…'),...pets);this.$('source').value=c?String(c.source.slot):'';this.$('source').disabled=!!gate||!s||!pets.length;
  this.$('preview').textContent=c?`为口袋槽 ${c.source.slot}「${c.source.name||'宠物 #'+c.source.resource}」复活：消耗物品槽 ${c.item.slot} 的${this.itemName()} 1 张，数量 ${c.item.count} → ${c.item.count-1}。无需金币（当前 ${c.gold} GP）。满HP仍会消耗卷轴。`:s?`已选物品槽 ${s.item.slot} · ${this.itemName()} × ${s.item.count}。请选择口袋宠物；无需金币。`:'选择卷轴与口袋宠物后显示消耗预览；无需金币。';
  this.$('confirm').disabled=!!gate||!c;this.$('cancel').disabled=!s&&!c;
  this.$('status').textContent=[this.operationText(),this.note,gate||(!items.length?'当前没有可用的普通宠物复活卷轴。':!pets.length?'当前没有可用卷轴复活的口袋宠物。':'')].filter(Boolean).join(' ');
 }
}
root.PetReviveScrollUI=PetReviveScrollUI;
})(window);
