/* Server-quoted single-pet revival. No local price calculation or asset mutation. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const integer=(x,max)=>Number.isInteger(x)&&x>=0&&x<=max;
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const equal=(a,b)=>{
 if(a===b)return true;
 if(!object(a)||!object(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>equal(x,b[i]));
 const keys=Object.keys(a);return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
};
const serviceKeys=['service','npc','mode','tax_ratio_raw','resource','request_id','revision'];
const operationKeys=['kind','request_id','pocket_slot','source_generation','epoch','npc','resource','tax_ratio_raw','service_request_id','service_revision','fee','gold_before'];
const operationLabels={pending:'复活已提交，等待服务器完整确认；发送后不能撤销。',confirmed:'服务器已完整确认本次复活。',conflict:'复活状态冲突，请同步当前连接并核对；不会自动重发。',unconfirmed:'复活结果未确认，请同步当前连接并核对；不会自动重发。'};
function validFlow(flow){
 if(!object(flow)||typeof flow.uncertain!=='boolean')return false;
 for(const [kind,row] of [['pending',flow.pending],['service',flow.service]]){
  if(row===null)continue;
  if(!object(row)||!integer(row.npc,63)||!integer(row.resource,65535)||row.resource===0||row.mode!==0||!requestId(row.request_id))return false;
  if(kind==='pending'?(row.status!=='pending'||typeof row.closed!=='boolean'):
   (row.service!=='pet_revive'||!integer(row.tax_ratio_raw,255)||!Number.isSafeInteger(row.revision)||row.revision<1))return false;
 }
 return !(flow.pending&&flow.service);
}
class PetReviveUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('pet-revive-'+id);this.serial=0;this.version=0;this.flight=null;this.hidden=new Set();this.paymentFlight=null;this.paymentRequest=null;this.paymentUnknown=false;this.operation=null;this.previousOperation=null;this.choice=null;this.paymentNote='';this.superseded=new Set();this.clear();
  this.$('list').onchange=e=>{const n=this.world?.entities?.[e.target.value];this.selected=this.supported(n)?{key:n.key,resource:n.resource}:null;this.paint()};
  this.$('open').onclick=()=>this.open();this.$('close').onclick=()=>this.close();
  this.$('source').onchange=()=>this.choose();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 clear(){this.serial++;this.version++;this.world=null;this.selected=null;this.choice=null;this.capabilities={};this.flow={service:null,pending:null,uncertain:false};this.intent=null;this.closeFlight=null;this.localUnknown=false;this.message='等待入图后查询复活服务。';this.paint()}
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  const sameEpoch=this.boundEpoch===state.epoch;
  this.serial++;this.version++;this.boundEpoch=state.epoch;this.world=state.world;this.capabilities=state.pet_revive_capabilities||{};
  if(!sameEpoch){this.flight=null;this.hidden.clear();this.paymentFlight=null;this.paymentRequest=null;this.paymentUnknown=false;this.operation=null;this.previousOperation=null;this.superseded.clear()}
  this.choice=null;this.paymentNote='';
  // A different tab may have advanced the latest receipt while this page
  // missed its own terminal SSE. Recover that exact request first. An
  // unrelated latest receipt cannot release an unresolved local request.
  const waiting=this.paymentRequest||(this.operation?.status==='pending'?this.operation:null);
  const receipts=state.pet_revive_operations;
  if(waiting&&Array.isArray(receipts)&&receipts.length<=256&&
     receipts.every(r=>this.validOperation(r)&&r.prior_session!==true)&&
     new Set(receipts.map(r=>r.request_id)).size===receipts.length){
   const match=receipts.find(r=>r.request_id===waiting.request_id);
   if(match)this.applyOperation(match);
  }
  const op=state.pet_revive_operation;
  // Prior-session receipts are snapshot-only history, never an ACK or lock.
  if(op?.prior_session===true){
   if(op.epoch<this.v.live.epoch&&op.status!=='pending'&&this.validOperation(op,op.epoch))this.previousOperation=copy(op);
  }else if(op)this.applyOperation(op);
  this.selected=null;this.intent=null;this.closeFlight=null;this.localUnknown=false;
  this.apply(state.pet_revive_service||{service:null,pending:null,uncertain:false});this.paint();
 }
 apply(flow){
  if(!validFlow(flow)){this.flow={service:null,pending:null,uncertain:true};this.localUnknown=true;this.message='服务状态无法确认，请同步当前连接。';return}
  this.flow=copy(flow);
  if(flow.pending?.closed)this.hidden.add(flow.pending.request_id);
  this.message=flow.uncertain?'服务查询结果未明，请等待状态同步；不会自动重发。':flow.pending?.closed?'窗口已关闭，仍在等待先前查询结束。':flow.pending?'正在等待服务回复。':flow.service&&this.hidden.has(flow.service.request_id)?'窗口已关闭；先前查询已结束。':flow.service?'已收到服务费率。':'选择附近的恢复宠物服务。';
 }
 supported(n){const cap=this.capabilities[n?.resource];return !!cap?.open&&cap.map===this.world?.map&&n?.kind===5&&integer(n.id,63)&&n.key===`5:${n.id}`}
 matches(row){const n=this.world?.entities?.[`5:${row?.npc}`];return !!row&&this.supported(n)&&n.resource===row.resource}
 get busy(){return !!(this.flight||this.intent||this.flow?.pending||this.flow?.uncertain||this.localUnknown||this.closeFlight||this.paymentBusy()||root.petReviveAllUI?.busy||root.petReviveScrollUI?.busy)}
 externalBusy(){const w=this.world;return !!(root.petSynthesisUI?.busy||(root.growthUI?.busy||root.skillAllocationUI?.busy||(root.selfEvasionUI?.busy||root.petHealUI?.busy||root.fireballUI?.busy||root.monsterStunUI?.busy)||root.skillLearningUI?.busy||root.questActionUI?.busy)||(root.equipmentUI?.busy||root.petEquipmentUI?.busy)||root.shopSaleUI?.busy||root.storageUI?.busy||root.starterRewardUI?.busy||root.petUI?.busy||w?.skill_operation?.status==='pending'||['pending','conflict','unconfirmed'].includes(w?.shop_operation?.status)||['pending','conflict','unconfirmed'].includes(w?.inventory_operation?.status)||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length||root.shopUI?.flow?.pending||root.shopUI?.flow?.uncertain||root.shopUI?.openFlight||root.shopUI?.closeFlight||root.shopUI?.intent||root.shopUI?.uncertain||root.shopUI?.purchaseLocked?.()||root.shopUI?.buyFlight||root.shopUI?.buyUncertain||root.npcUI?.flow?.pending||root.npcUI?.flow?.uncertain||root.npcUI?.busy||root.inventoryTransferUI?.localBusy?.()||root.petStatItemUI?.busy||root.gameplay?.busy||['pending','conflict','unconfirmed'].includes(w?.pet_operation?.status))}
 active(){return this.intent||this.flow.pending||this.flow.service}
 context(){return {serial:this.serial,version:this.version,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world}
 unchanged(c){return this.current(c)&&c.version===this.version}
 async unknown(c){
  if(!this.unchanged(c))return;
  this.localUnknown=true;this.message='查询结果未明，正在同步当前状态；不会自动重发。';this.paint();
  try{await this.v.live.refresh()}catch{if(this.unchanged(c))this.message='同步未完成，请使用“同步当前连接”核对。'}
 }
 async open(){
  this.paint();if(!this.v.live.ready||!this.world||this.busy||this.externalBusy())return;
  const n=this.world.entities[this.selected?.key];if(!this.supported(n)||n.resource!==this.selected.resource)return;
  const c=this.context(),id=crypto.randomUUID(),token={request_id:id,npc:n.id,resource:n.resource,epoch:c.epoch};
  this.flight=token;this.intent=token;this.message='正在查询复活服务。';this.paint();
  let refreshed=false;
  try{
   const result=await this.v.live.post('/api/pets/revive/open',{epoch:c.epoch,request_id:id,npc_key:n.key,expected_resource:n.resource});
   if(this.unchanged(c)&&result?.status==='unconfirmed'){refreshed=true;await this.unknown(c)}
  }catch(error){
   if(!this.unchanged(c))return;
   if(error.serverRejected){this.intent=null;this.message=error.message}
   else{refreshed=true;await this.unknown(c)}
  }finally{
   if(this.flight===token){
    this.flight=null;
    // A same-epoch refresh must not unlock a second request while old HTTP flies.
    if(!refreshed&&!this.current(c)&&this.v.live.epoch===c.epoch){
     try{await this.v.live.refresh()}catch{if(this.v.live.epoch===c.epoch){this.localUnknown=true;this.message='先前查询结果未明，请同步当前连接。'}}
    }
    this.paint();
   }
  }
 }
 async close(){
  const active=this.active();if(!this.v.live.ready||!active||this.closeFlight||this.hidden.has(active.request_id)||this.flow.pending?.closed)return;
  this.choice=null;
  const c=this.context(),id=active.request_id,token={id};this.closeFlight=token;this.hidden.add(id);this.message='服务窗口已隐藏；未决查询仍等待回复。';this.paint();
  try{await this.v.live.post('/api/pets/revive/close',{epoch:c.epoch,request_id:id})}
  catch(error){if(this.unchanged(c)){if(error.serverRejected){this.hidden.delete(id);this.message=error.message}else await this.unknown(c)}}
  finally{if(this.closeFlight===token){this.closeFlight=null;this.paint()}}
 }
 paymentBusy(){return !!(this.paymentFlight||this.paymentRequest||this.paymentUnknown||['pending','conflict','unconfirmed'].includes(this.operation?.status))}
 serviceReady(){const s=this.flow.service;return !!(s&&Object.keys(s).length===serviceKeys.length&&serviceKeys.every(k=>Object.hasOwn(s,k))&&!this.flow.pending&&!this.flow.uncertain&&!this.hidden.has(s.request_id)&&this.matches(s))}
 paymentGate(){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图与宠物同步。';
  if(!integer(p?.hp,65535)||!integer(p?.max_hp,65535)||p.hp===0||p.hp>p.max_hp||p.status===1)return '角色当前无法操作，请等待存活状态同步。';
  if(!this.serviceReady())return '复活服务已关闭或变化，请重新查询。';
  if(this.busy||this.externalBusy())return '请等待当前操作完成或同步未确认结果。';
  if(!integer(p.gold,4294967295))return '金币尚未完整同步。';
  return '';
 }
 quoteFor(slot){
  const p=this.world?.pets?.[`1:${slot}`],quotes=this.flow.quotes;
  if(!p||p.storage!==1||p.slot!==slot||p.variant!==1||p.stats_current!==true||!Number.isSafeInteger(p.generation)||p.generation<1||!integer(p.level,65535)||!integer(p.equipment_slots,3)||!Array.isArray(quotes))return null;
  const rows=quotes.filter(q=>q?.pocket_slot===slot);if(rows.length!==1)return null;
  const q=rows[0];
  return q.source_generation===p.generation&&q.level===p.level&&integer(q.fee,4294967295)&&typeof q.price_profile==='string'&&q.price_profile.length>0&&typeof q.affordable==='boolean'?q:null;
 }
 choiceValid(){
  const c=this.choice;if(!c||!this.current(c)||!this.serviceReady())return false;
  return equal(c.source,this.world.pets?.[`1:${c.source.slot}`])&&equal(c.service,this.flow.service)&&equal(c.quote,this.quoteFor(c.source.slot))&&c.gold===this.world.player?.gold;
 }
 choose(){
  const value=this.$('source').value;this.choice=null;
  if(!this.paymentGate()&&/^(?:[0-9]|1[0-9])$/.test(value)){
   const slot=Number(value),q=this.quoteFor(slot),gold=this.world.player.gold;
   if(q?.affordable&&gold>=q.fee)this.choice={...this.context(),source:copy(this.world.pets[`1:${slot}`]),service:copy(this.flow.service),quote:copy(q),gold};
  }
  this.paymentNote=this.choice?'请核对宠物、费用与金币，再确认复活。':'当前宠物没有可支付的可信报价，请等待同步。';this.paint();
 }
 cancel(){if(!this.choice||this.paymentBusy())return;this.choice=null;this.paymentNote='已取消预览，未发送复活请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){return object(op)&&op.kind==='pet_revive'&&requestId(op.request_id)&&integer(op.epoch,Number.MAX_SAFE_INTEGER)&&op.epoch===epoch&&integer(op.pocket_slot,19)&&Number.isSafeInteger(op.source_generation)&&op.source_generation>0&&integer(op.npc,63)&&integer(op.resource,65535)&&op.resource>0&&integer(op.tax_ratio_raw,255)&&requestId(op.service_request_id)&&Number.isSafeInteger(op.service_revision)&&op.service_revision>0&&integer(op.fee,4294967295)&&integer(op.gold_before,4294967295)&&op.fee<=op.gold_before&&typeof op.status==='string'&&Object.hasOwn(operationLabels,op.status)}
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true||this.superseded.has(op.request_id))return false;
  const old=this.operation,bound=this.paymentRequest;
  if(bound&&(bound.request_id!==op.request_id||operationKeys.some(k=>bound[k]!==op[k])))return false;
  if(old?.request_id===op.request_id){
   if(operationKeys.some(k=>old[k]!==op[k]))return false;
   if(old.status!=='pending')return true;
  }else if(old&&['pending','conflict','unconfirmed'].includes(old.status))return false;
  if(old&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.operation=copy(op);this.choice=null;this.paymentNote='';
  this.paymentUnknown=false;
  if(op.status!=='pending'){this.paymentRequest=null;if(this.paymentFlight?.request_id===op.request_id)this.paymentFlight=null;}
  return true;
 }
 async confirm(){
  if(this.paymentGate()||!this.choiceValid()){this.paint();return}
  const c=this.choice,id=crypto.randomUUID(),s=c.service;
  const body={epoch:c.epoch,request_id:id,pocket_slot:c.source.slot,expected_source:copy(c.source),expected_service:copy(s),expected_fee:c.quote.fee,expected_gold:c.gold};
  const token={...c,request_id:id};
  this.paymentRequest={kind:'pet_revive',request_id:id,pocket_slot:c.source.slot,source_generation:c.source.generation,epoch:c.epoch,npc:s.npc,resource:s.resource,tax_ratio_raw:s.tax_ratio_raw,service_request_id:s.request_id,service_revision:s.revision,fee:c.quote.fee,gold_before:c.gold};
  if(this.operation)this.superseded.add(this.operation.request_id);
  this.operation=null;this.paymentFlight=token;this.choice=null;this.paymentUnknown=false;this.paymentNote='复活请求发送中，等待服务器确认；发送后不能撤销。';this.paint();
  let refresh=false;
  try{
   await this.v.live.post('/api/pets/revive/one',body);
   if(this.current(token)&&this.paymentRequest?.request_id===id&&!this.operation)refresh=true;
  }catch(error){
   // Only snapshot/SSE receipts can describe a game result. A late HTTP error
   // cannot overwrite a receipt, nor can an old stream affect its replacement.
   if(this.current(token)&&this.paymentRequest?.request_id===id&&!this.operation){
    if(error.serverRejected){this.superseded.add(id);this.paymentRequest=null;this.paymentNote='网关未提交复活：'+error.message}
    else{this.paymentUnknown=true;this.paymentNote='复活请求结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{
   if(this.paymentFlight===token){
    this.paymentFlight=null;
    if(this.v.live.epoch===token.epoch&&this.paymentRequest?.request_id===id&&!this.current(token))refresh=true;
    this.paint();
   }
  }
  if(refresh&&this.v.live.epoch===token.epoch&&this.paymentRequest?.request_id===id){
   try{await this.v.live.refresh()}catch{if(this.v.live.epoch===token.epoch&&this.paymentRequest?.request_id===id){this.paymentUnknown=true;this.paymentNote='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
  }
 }
 operationText(){
  if(this.operation)return operationLabels[this.operation.status];
  const old=this.previousOperation;
  return old&&!this.paymentRequest?`上次操作记录（口袋槽 ${old.pocket_slot}）：${operationLabels[old.status].replace('本次','上次')} 此记录不确认当前操作。`:'';
 }
 paintPayment(){
  if(this.choice&&!this.choiceValid()){this.choice=null;this.paymentNote='宠物、报价、服务或金币已变化，请重新选择。'}
  const option=(value,text,disabled=false)=>{const o=document.createElement('option');o.value=value;o.textContent=text;o.disabled=disabled;return o};
  const rows=[],costs=[],showCosts=this.v.live.ready&&this.serviceReady(),gold=this.world?.player?.gold;let available=false;
  for(let slot=0;slot<20;slot++){
   const p=this.world?.pets?.[`1:${slot}`];if(!p)continue;
   const q=this.quoteFor(slot),afford=!!q?.affordable&&integer(this.world?.player?.gold,4294967295)&&this.world.player.gold>=q.fee;
   const alive=p.variant===0&&p.status!==1;
   const living=p.hp===0?'生命为 0，当前不是待复活核心，请核对召唤条件':'当前存活，无需复活';
   if(afford)available=true;
   rows.push(option(String(slot),`口袋槽 ${slot} · ${p.name||'宠物 #'+p.resource} · 等级 ${p.level??'?'} · ${q?`费用 ${q.fee} GP${afford?'':' · 余额不足'}`:alive?living:'暂无可信报价'}`,!afford));
   // Keep authoritative costs visible even when no option can be selected.
   // Rebuild from the current source/quote; never retain a closed service's list.
   if(showCosts){
    const row=document.createElement('li');
    row.textContent=`口袋槽 ${slot} · ${p.name||'宠物 #'+p.resource} · 等级 ${p.level??'?'} · ${q?`费用 ${q.fee} GP${!integer(gold,4294967295)?' · 余额待同步':afford?'':' · 余额不足'}`:alive?living:'暂未取得费用'}`;
    costs.push(row);
   }
  }
  this.$('balance').textContent=showCosts?(integer(gold,4294967295)?`当前金币：${gold} GP。以下为当前服务报价，确认前请核对费用。`:'当前金币尚未完整同步。'):'';
  this.$('costs').replaceChildren(...costs);
  const gate=this.paymentGate(),c=this.choice;
  this.$('source').replaceChildren(option('','请选择口袋宠物…'),...rows);this.$('source').value=c?String(c.source.slot):'';this.$('source').disabled=!!gate||!available;
  this.$('preview').textContent=c?`口袋槽 ${c.source.slot}「${c.source.name||'宠物 #'+c.source.resource}」 · 等级 ${c.source.level} · 复活费用 ${c.quote.fee} GP · 当前金币 ${c.gold} GP。`:'选择有可信报价的宠物后显示支付预览。';
  this.$('confirm').disabled=!!gate||!c;this.$('cancel').disabled=!c||this.paymentBusy();
  this.$('payment-status').textContent=[this.operationText(),this.paymentNote,gate||(!available?'当前无可支付报价；未报价或余额不足的宠物不能确认。':'')].filter(Boolean).join(' ');
 }
 event(e){
  if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.world||e.epoch!==this.v.live.epoch)return;
  if(e.type==='pet_revive_operation')this.applyOperation(e.operation);
  if(e.type==='pet_revive_service'){
   this.version++;this.intent=null;this.localUnknown=false;this.apply(e.state);
  }
  this.paint();
 }
 paint(){
  const ready=!!this.world&&this.v.live.ready;
  const npcs=Object.values(this.world?.entities||{}).filter(n=>this.supported(n)).sort((a,b)=>a.id-b.id);
  const option=(value,text)=>{const o=document.createElement('option');o.value=value;o.textContent=text;return o};
  this.$('list').replaceChildren(option('','请选择复活服务…'),...npcs.map(n=>option(n.key,`${this.capabilities[n.resource].name} · (${n.cell})`)));
  const selected=this.world?.entities?.[this.selected?.key];
  if(this.selected&&(!this.supported(selected)||selected.resource!==this.selected.resource))this.selected=null;
  this.$('list').value=this.selected?.key||'';this.$('list').disabled=!ready||this.busy||this.externalBusy();
  this.$('open').disabled=!ready||this.busy||this.externalBusy()||!this.selected;
  const active=this.active(),hidden=!!active&&(this.hidden.has(active.request_id)||this.flow.pending?.closed),service=this.flow.service;
  const show=ready&&service&&active?.request_id===service.request_id&&!hidden&&this.matches(service);
  this.$('window').hidden=!show;
  this.$('tax').textContent=show?`服务费率：${service.tax_ratio_raw}%（100% 为基础费用）`:'';
  this.$('close').disabled=!ready||!active||hidden||!!this.closeFlight;
  this.paintPayment();
  this.$('status').textContent=[this.message,!show?(this.operationText()|| (this.paymentRequest?'复活请求等待服务器确认；隐藏窗口不会撤销操作。':this.paymentNote)):''].filter(Boolean).join(' ');
  root.petUI?.paint?.();
 }
}
root.PetReviveUI=PetReviveUI;
})(window);
