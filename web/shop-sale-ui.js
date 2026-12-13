/* Ordinary one-item NPC sale. Quotes and receipts are server-owned. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const integer=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const equal=(a,b)=>{
 if(a===b)return true;
 if(!object(a)||!object(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]));
 const keys=Object.keys(a);return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
};
const exact=(o,keys)=>object(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const itemKeys=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const quoteKeys=['item','quantity','base_price','sell_ratio','revenue'];
const operationKeys=['kind','request_id','epoch','item_slot','item','quantity','item_count_before','offer','base_price','revenue','gold_before','npc_key','npc_resource','service_request_id','service_revision'];
const labels={pending:'出售已提交，等待服务器背包与金币完整确认；发送后不能撤销。',confirmed:'服务器已确认出售，背包与金币已同步。',conflict:'出售结果冲突，请同步当前连接核对；不会自动重发。',unconfirmed:'出售结果未确认，请同步当前连接核对；不会自动重发。'};
const emptyFlow=()=>({pending:null,offer:null,uncertain:false});
const supportedItem=id=>integer(id,5936)&&(id===5917||id>=5904&&id<=5910||id>=5926);
function validQuote(q){return exact(q,quoteKeys)&&supportedItem(q.item)&&q.quantity===1&&integer(q.base_price,4294967295)&&q.base_price>0&&integer(q.sell_ratio,255)&&integer(q.revenue,4200000000)&&q.revenue>0}
function validFlow(f,seller){
 if(!object(f)||typeof f.uncertain!=='boolean'||f.pending&&f.offer)return false;
 for(const [type,r]of [['pending',f.pending],['offer',f.offer]]){
  if(r===null)continue;
  if(!object(r)||!requestId(r.request_id)||!integer(r.npc,63)||!seller(r.resource))return false;
  if(type==='pending'){if(r.status!=='pending'||typeof r.closed!=='boolean')return false}
  else if(!integer(r.revision)||r.revision<1||r.mode!==1||!integer(r.sell_type,255)||!integer(r.sell_ratio,255)||!Array.isArray(r.quotes)||r.quotes.length>19||!r.quotes.every(q=>validQuote(q)&&q.sell_ratio===r.sell_ratio)||new Set(r.quotes.map(q=>q.item)).size!==r.quotes.length)return false;
 }
 return true;
}
class ShopSaleUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('shop-sale-'+id);this.serial=0;
  this.flow=emptyFlow();this.hidden=new Set();this.retiredServices=new Set();this.superseded=new Set();this.serviceReceipts=new Set();
  this.openFlight=null;this.closeFlight=null;this.intent=null;this.serviceUnknown=false;
  this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.clear();
  this.$('open').onclick=()=>this.open();this.$('close').onclick=()=>this.close();this.$('source').onchange=()=>this.choose();
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 clear(){this.serial++;this.localSaleRequest=null;this.world=null;this.selected=null;this.choice=null;this.flow=emptyFlow();this.note='等待完整入图同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,owner:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.owner===this.world?.player?.entity_id}
 get busy(){return !!(this.openFlight||this.closeFlight||this.intent||this.flow.pending||this.flow.uncertain||this.serviceUnknown||this.flight||this.request||this.unknown||['pending','conflict','unconfirmed'].includes(this.operation?.status))}
 externalBusy(){const w=this.world;return !!((root.growthUI?.busy||root.skillAllocationUI?.busy||(root.selfEvasionUI?.busy||root.petHealUI?.busy||root.fireballUI?.busy||root.monsterStunUI?.busy)||root.skillLearningUI?.busy||root.questActionUI?.busy)||(root.equipmentUI?.busy||root.petEquipmentUI?.busy)||root.petReviveUI?.busy||root.petSynthesisUI?.busy||root.petReviveScrollUI?.busy||root.storageUI?.busy||root.starterRewardUI?.busy||root.petUI?.busy||root.gameplay?.busy||['shop_operation','inventory_operation','pet_operation'].some(k=>['pending','conflict','unconfirmed'].includes(w?.[k]?.status))||w?.skill_operation?.status==='pending'||root.inventoryTransferUI?.locked?.()||root.shopUI?.locked?.()||root.npcUI?.busy||root.npcUI?.flow?.pending||root.npcUI?.flow?.uncertain||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length)}
 seller(resource,prior=false){
  const cap=this.capabilities?.[resource];
  // Historical snapshots only named merchant 90 on map 057.
  if(resource===90&&cap?.sell===undefined)return prior||this.world?.map==='057';
  return integer(resource,65535)&&cap?.open===true&&cap.sell===true&&(prior||cap.map===this.world?.map);
 }
 supported(n){return n?.kind===5&&this.seller(n.resource)&&integer(n.id,63)&&n.key===`5:${n.id}`}
 matches(r){const n=this.world?.entities?.[`5:${r?.npc}`];return !!r&&this.supported(n)&&n.resource===r.resource}
 select(n){this.choice=null;const active=this.active();if(active&&(!n||n.key!==`5:${active.npc}`||n.resource!==active.resource))this.hidden.add(active.request_id);this.selected=this.supported(n)?{key:n.key,resource:n.resource}:null;this.note=this.selected?'已选择商人，可打开出售服务。':'当前商人暂不支持出售。';this.paint()}
 active(){return this.intent||this.flow.pending||this.flow.offer}
 serviceReady(){const o=this.flow.offer;return !!(o&&o.sell_type===2&&!this.flow.pending&&!this.flow.uncertain&&!this.hidden.has(o.request_id)&&!this.retiredServices.has(o.request_id)&&this.matches(o))}
 gate(){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||this.boundMap!==w.map||this.boundOwner!==p?.entity_id||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图同步。';
  if(!integer(p?.hp,65535)||!integer(p?.max_hp,65535)||p.hp===0||p.hp>p.max_hp||p.status===1)return '角色当前无法操作。';
  if(!integer(p.gold,4200000000))return '金币状态尚未就绪。';
  if(this.busy||this.externalBusy())return '请等待当前操作完成或同步未确认结果。';
  return '';
 }
 itemSupported(i,slot){return exact(i,itemKeys)&&integer(slot,79)&&i.slot===slot&&supportedItem(i.item)&&i.count===1&&itemKeys.slice(3).every(k=>i[k]===0)}
 quoteFor(i){return this.serviceReady()?this.flow.offer.quotes.find(q=>q.item===i?.item):null}
 choiceValid(){const c=this.choice;return !!c&&this.current(c)&&this.serviceReady()&&equal(c.offer,this.flow.offer)&&c.npc===this.world.entities?.[c.npc.key]&&equal(c.item,this.world.inventory?.pocket?.[c.item.slot])&&this.itemSupported(c.item,c.item.slot)&&equal(c.quote,this.quoteFor(c.item))&&c.gold===this.world.player?.gold}
 choose(){
  const value=this.$('source').value;this.choice=null;
  if(!this.gate()&&this.serviceReady()&&/^(?:[0-9]|[1-7][0-9])$/.test(value)){
   const i=this.world.inventory?.pocket?.[Number(value)],q=this.quoteFor(i),o=this.flow.offer;
   if(this.itemSupported(i,Number(value))&&q)this.choice={...this.context(),npc:this.world.entities[`5:${o.npc}`],offer:copy(o),item:copy(i),quote:copy(q),gold:this.world.player.gold};
  }
  this.note=this.choice?'请核对物品、数量与收入，再确认出售。':'';this.paint();
 }
 cancel(){this.choice=null;this.note=this.request||this.operation?.status==='pending'?'已关闭选择；已发送的出售仍等待服务器结果，不能撤销。':'已取消预览，未发送出售请求。';this.paint()}
 applyFlow(flow,result=null,snapshot=false){
  if(!validFlow(flow,r=>this.seller(r))){this.flow={...emptyFlow(),uncertain:true};this.serviceUnknown=true;this.note='出售服务状态无法确认，请同步当前连接。';return}
  const next=flow.pending||flow.offer,old=this.active();
  if(next&&this.retiredServices.has(next.request_id))return;
  if(this.intent&&next&&next.request_id!==this.intent.request_id)return;
  if(!snapshot&&old&&result?.request_id&&result.request_id!==old.request_id)return;
  if(old&&next&&old.request_id!==next.request_id)this.retiredServices.add(old.request_id);
  this.flow=copy(flow);
  if(next&&next.request_id===this.intent?.request_id){this.intent=null;this.serviceReceipts.add(next.request_id)}
  if(result&&requestId(result.request_id)&&['received','closed','unconfirmed'].includes(result.status)){
   this.serviceReceipts.add(result.request_id);
   if(this.intent?.request_id===result.request_id)this.intent=null;
   if(result.status==='closed')this.hidden.add(result.request_id);
  }
  if(snapshot&&!next&&!flow.uncertain&&!this.openFlight)this.intent=null;
  if(flow.pending?.closed)this.hidden.add(flow.pending.request_id);
  this.serviceUnknown=false;
  this.note=flow.uncertain?'出售服务结果未明，请同步当前连接；不会自动重发。':flow.pending?'正在等待出售服务回复。':flow.offer?'已收到出售服务报价。':'出售服务已关闭。';
 }
 async refreshOnce(token){
  const waiting=()=>token.epoch===this.v.live.epoch&&(this.request?.request_id===token.request_id||this.active()?.request_id===token.request_id&&(this.intent||this.flow.pending||this.serviceUnknown));
  if(token.refreshed||!waiting())return;token.refreshed=true;
  try{await this.v.live.refresh()}catch{if(waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
 }
 async open(){
  this.paint();if(this.gate())return;
  const n=this.world.entities?.[this.selected?.key];if(!this.supported(n)||n.resource!==this.selected.resource||this.serviceReady())return;
  const previous=this.active();if(previous)this.retiredServices.add(previous.request_id);
  const token={...this.context(),request_id:crypto.randomUUID(),npc:n.id,resource:n.resource};
  this.openFlight=token;this.intent=token;this.choice=null;this.note='正在请求出售服务。';this.paint();let refresh=false;
  try{
   const r=await this.v.live.post('/api/shop/sell/open',{epoch:token.epoch,request_id:token.request_id,npc_key:n.key,expected_resource:n.resource});
   if(this.current(token)&&(!this.serviceReceipts.has(token.request_id)||this.flow.pending?.request_id===token.request_id)&&r?.status==='unconfirmed'){this.serviceUnknown=true;refresh=true}
  }catch(error){
   if(this.current(token)&&(!this.serviceReceipts.has(token.request_id)||this.flow.pending?.request_id===token.request_id)){
    if(error.serverRejected&&!this.serviceReceipts.has(token.request_id)){this.intent=null;this.retiredServices.add(token.request_id);this.note='网关未打开出售服务：'+error.message}
    else if(!error.serverRejected){this.serviceUnknown=true;this.note='出售服务结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{
   if(this.openFlight===token){this.openFlight=null;if(token.epoch===this.v.live.epoch&&!this.current(token)&&this.intent?.request_id===token.request_id)refresh=true;this.paint()}
  }
  if(refresh)await this.refreshOnce(token);
 }
 async close(){
  const a=this.active();if(!this.v.live.ready||!a||this.closeFlight||this.hidden.has(a.request_id)||this.flow.pending?.closed)return;
  const token={...this.context(),request_id:a.request_id};this.closeFlight=token;this.hidden.add(a.request_id);this.choice=null;this.note='出售服务已隐藏；已发送操作仍等待服务器结果，不能撤销。';this.paint();let refresh=false;
  try{await this.v.live.post('/api/shop/sell/close',{epoch:token.epoch,request_id:token.request_id})}
  catch(error){if(this.current(token)&&this.active()?.request_id===token.request_id){if(error.serverRejected)this.note='出售服务已隐藏：'+error.message;else{this.serviceUnknown=true;refresh=true}}}
  finally{if(this.closeFlight===token){this.closeFlight=null;this.paint()}}
  if(refresh)await this.refreshOnce(token);
 }
 validOperation(op,epoch=this.v.live.epoch){
  return object(op)&&op.kind==='shop_sell_one'&&requestId(op.request_id)&&integer(op.epoch)&&op.epoch===epoch&&integer(op.item_slot,79)&&supportedItem(op.item)&&op.quantity===1&&op.item_count_before===1&&exact(op.offer,['npc','mode','sell_type','sell_ratio'])&&integer(op.offer.npc,63)&&op.offer.mode===1&&op.offer.sell_type===2&&integer(op.offer.sell_ratio,255)&&op.npc_key===`5:${op.offer.npc}`&&this.seller(op.npc_resource,op.prior_session===true)&&requestId(op.service_request_id)&&integer(op.service_revision)&&op.service_revision>0&&integer(op.base_price,4294967295)&&op.base_price>0&&integer(op.revenue,4200000000)&&op.revenue>0&&integer(op.gold_before,4200000000)&&integer(op.expected_gold_after,4200000000)&&op.expected_gold_after>op.gold_before&&typeof op.inventory_observed==='boolean'&&typeof op.gold_received==='boolean'&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&(op.status!=='confirmed'||op.inventory_observed&&op.gold_received);
 }
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true||this.superseded.has(op.request_id))return false;
  const old=this.operation,bound=this.request;
  if(bound&&operationKeys.some(k=>!equal(bound[k],op[k])))return false;
  if(old?.request_id===op.request_id){if(operationKeys.some(k=>!equal(old[k],op[k]))||old.expected_gold_after!==op.expected_gold_after)return false;if(old.status!=='pending')return true}
  else if(old&&['pending','conflict','unconfirmed'].includes(old.status))return false;
  if(old&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.operation=copy(op);this.choice=null;this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  this.localSaleRequest=null;
  const same=this.boundEpoch===state.epoch;this.serial++;this.boundEpoch=state.epoch;this.boundStream=this.v.live.generation;this.world=state.world;this.boundMap=this.world?.map;this.boundOwner=this.world?.player?.entity_id;this.selected=null;this.choice=null;this.note='';
  if(!same){this.openFlight=null;this.closeFlight=null;this.intent=null;this.serviceUnknown=false;this.hidden.clear();this.retiredServices.clear();this.serviceReceipts.clear();this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded.clear()}
  this.capabilities=state.shop_capabilities||{};
  this.applyFlow(state.shop_sale_session||emptyFlow(),null,true);
  const waiting=this.request||(this.operation?.status==='pending'?this.operation:null),history=state.shop_sale_operations;
  if(waiting&&Array.isArray(history)&&history.length<=256&&history.every(r=>this.validOperation(r)&&r.prior_session!==true)&&new Set(history.map(r=>r.request_id)).size===history.length){const match=history.find(r=>r.request_id===waiting.request_id);if(match)this.applyOperation(match)}
  const op=state.shop_sale_operation;
  if(op?.prior_session===true){if(op.epoch<this.v.live.epoch&&op.status!=='pending'&&this.validOperation(op,op.epoch))this.previousOperation=copy(op)}else if(op)this.applyOperation(op);
  this.paint();
 }
 async confirm(){
  this.paint();if(this.gate()||!this.choiceValid())return;
  const c=this.choice,id=crypto.randomUUID(),o=c.offer,q=c.quote;
  const body={epoch:c.epoch,request_id:id,npc_key:c.npc.key,expected_resource:c.npc.resource,service_request_id:o.request_id,revision:o.revision,item_slot:c.item.slot,expected_item:copy(c.item),expected_gold:c.gold,expected_quote:copy(q)};
  const token={...c,request_id:id};
  this.localSaleRequest={request_id:id,epoch:c.epoch,world:this.world};
  this.request={kind:'shop_sell_one',request_id:id,epoch:c.epoch,item_slot:c.item.slot,item:c.item.item,quantity:1,item_count_before:1,offer:{npc:o.npc,mode:o.mode,sell_type:o.sell_type,sell_ratio:o.sell_ratio},base_price:q.base_price,revenue:q.revenue,gold_before:c.gold,npc_key:c.npc.key,npc_resource:c.npc.resource,service_request_id:o.request_id,service_revision:o.revision};
  if(this.operation)this.superseded.add(this.operation.request_id);
  this.operation=null;this.flight=token;this.choice=null;this.unknown=false;this.note='出售请求发送中，等待服务器确认；发送后不能撤销。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/shop/sell/one',body);
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||this.operation.status==='pending')){
    if(error.serverRejected&&!this.operation){this.superseded.add(id);this.request=null;this.note='网关未提交出售：'+error.message}
    else if(!error.serverRejected){this.unknown=true;this.note='出售结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{
   if(this.flight===token){this.flight=null;if(token.epoch===this.v.live.epoch&&this.request?.request_id===id&&!this.current(token))refresh=true;this.paint()}
  }
  if(refresh&&token.epoch===this.v.live.epoch&&this.request?.request_id===id)await this.refreshOnce(token);
 }
 event(e){
  if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.world||this.boundStream!==this.v.live.generation)return;
  if(e.type==='shop_sale_session'&&e.epoch===this.v.live.epoch)this.applyFlow(e.state,e.result);
  if(e.type==='shop_sale_operation'&&e.epoch===this.v.live.epoch)this.applyOperation(e.operation);
  this.paint();
 }
 name(item){return root.GAME_CATALOG?.items?.[item]?.name||`物品 ${item}`}
 operationText(){
  const op=this.operation,local=this.localSaleRequest,record=op||this.request,own=record&&local&&local.request_id===record.request_id&&local.epoch===record.epoch&&local.epoch===this.v.live.epoch&&local.world===this.world;
  if(op)return `${own?'':'恢复的出售记录：'}物品槽 ${op.item_slot} · ${this.name(op.item)} · 数量 ${op.quantity} · 收入 ${op.revenue} GP：${labels[op.status]}${own?'':' 此记录不代表本页新的出售成功；不会自动重发。'}`;
  if(this.request)return `${own?'':'恢复的出售请求：'}出售等待服务器背包与金币完整确认；收起不会撤销。`;
  const old=this.previousOperation;return old?`上次出售记录（物品槽 ${old.item_slot}）：${labels[old.status]} 此记录不确认当前操作。`:'';
 }
 paint(){
  if(this.choice&&!this.choiceValid()){this.choice=null;this.note='物品、金币或出售服务已变化，请重新选择。'}
  const a=this.active();if(a&&!this.matches(a)){this.hidden.add(a.request_id);this.choice=null}
  const selected=this.world?.entities?.[this.selected?.key];if(this.selected&&(!this.supported(selected)||selected.resource!==this.selected.resource))this.selected=null;
  const option=(value,text,disabled=false)=>{const n=document.createElement('option');n.value=value;n.textContent=text;n.disabled=disabled;return n},rows=[];
  if(this.serviceReady())for(let slot=0;slot<80;slot++){
   const i=this.world?.inventory?.pocket?.[slot];if(!i)continue;const q=this.itemSupported(i,slot)?this.quoteFor(i):null;
   rows.push(option(String(slot),`物品槽 ${slot} · ${this.name(i.item)} × ${i.count}`+(q?` · 收入 ${q.revenue} GP`:' · 暂不支持出售'),!q));
  }
  const gate=this.gate(),c=this.choice;
  this.$('open').disabled=!!gate||!this.selected||this.serviceReady();
  this.$('close').disabled=!this.v.live.ready||!a||!!this.closeFlight||this.hidden.has(a.request_id)||!!this.flow.pending?.closed;
  this.$('source').replaceChildren(option('','请选择出售物品…'),...rows);this.$('source').value=c?String(c.item.slot):'';this.$('source').disabled=!!gate||!this.serviceReady()||!rows.some(n=>!n.disabled);
  this.$('preview').textContent=c?`出售物品槽 ${c.item.slot}「${this.name(c.item.item)}」：数量 ${c.quote.quantity}，收入 ${c.quote.revenue} GP。确认后等待服务器结果。`:'选择一件物品后显示服务器提供的收入。';
  this.$('confirm').disabled=!!gate||!c;this.$('cancel').disabled=!c;
  this.$('status').textContent=[this.operationText(),this.note,gate||(!this.serviceReady()?'请在商店选择支持收购的商人并打开出售服务。':!rows.some(n=>!n.disabled)?'当前没有可出售的报价物品。':'')].filter(Boolean).join(' ');
 }
}
root.ShopSaleUI=ShopSaleUI;
})(window);
