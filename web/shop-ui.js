/* Server-owned shop catalog and narrowly capability-gated single-item purchase. */
(function(root){
'use strict';
class ShopUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById(id);this.generation=0;this.stateVersion=0;
  this.reset();
  this.$('shop-list').onchange=e=>{const n=this.world?.entities[e.target.value];this.selected=n?{key:n.key,resource:n.resource}:null;this.paint()};
  this.$('shop-buy-confirm').onclick=()=>this.confirmBuy();this.$('shop-buy-cancel').onclick=()=>this.cancelBuy();
  this.$('shop-open').onclick=()=>this.open();this.$('shop-close').onclick=()=>this.close();this.paint();
 }
 reset(){
  this.world=null;this.flow={};this.capabilities={};this.selected=null;this.intent=null;this.openFlight=null;this.closeFlight=null;
  this.choice=null;this.purchase=null;this.buyFlight=null;this.buyRequest=null;this.buyUncertain=false;this.purchaseNote='';this.buyVersion=0;
  this.hidden=new Set();this.invalid=new Set();this.receipts=new Map();this.uncertain=false;
 }
 status(text){this.$('shop-status').textContent=text}
 clear(){const previous=this.purchase,uncertain=this.buyFlight||this.buyUncertain;this.generation++;this.stateVersion++;this.reset();if(previous)this.purchase={...previous,status:previous.status==='pending'?'unconfirmed':previous.status,prior_session:true};if(uncertain&&!previous)this.purchaseNote='购买结果未明，等待权威状态恢复；不会自动重发购买。';this.status('连接变化，商店目录已失效。');this.paint()}
 sync(state){
  this.generation++;this.stateVersion++;this.reset();this.world=state.world;
  this.flow=state.shop_session||{};this.capabilities=state.shop_capabilities||{};this.purchase=this.validOperation(state.world?.shop_operation)?{...state.world.shop_operation}:null;
  this.status(this.flow.uncertain?'目录结果未明，请等待权威状态恢复；不会自动重发。':this.flow.pending?.closed?'目录已关闭，等待旧回复结束。':this.flow.pending?'正在等待服务器目录。':this.flow.catalog?'已同步商品目录。':'靠近商店后选择并打开商品目录。');this.paint();
 }
 supported(n){return !!this.capabilities[n?.resource]?.open&&this.world?.map===this.capabilities[n?.resource]?.map&&n?.kind===5&&Number.isInteger(n.id)&&n.id>=0&&n.id<=63&&n.key===`5:${n.id}`}
 matches(active){const n=this.world?.entities[`5:${active?.npc}`];return !!active&&this.supported(n)&&n.resource===active.resource}
 // A newly requested catalog owns close even before its pending SSE arrives.
 active(){return this.intent||this.flow.pending||this.flow.catalog}
 context(){return {generation:this.generation,epoch:this.v.live.epoch,version:this.stateVersion}}
 current(c){return c.generation===this.generation&&c.epoch===this.v.live.epoch}
 unchanged(c){return this.current(c)&&c.version===this.stateVersion}
 locked(){return !!((window.petUI?.busy||(window.petReviveUI?.busy||(window.storageUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||window.equipmentUI?.busy||(window.growthUI?.busy||window.skillAllocationUI?.busy||window.selfEvasionUI?.busy||window.skillLearningUI?.busy))))||this.purchaseLocked()||this.openFlight||this.intent||this.flow.pending||this.flow.uncertain||this.uncertain||this.closeFlight||this.world?.skill_operation?.status==='pending')}
 remember(map,id,value){if(map.size>=256&&!map.has(id))map.delete(map.keys().next().value);map.set(id,value)}
 async unknown(c){
  if(!this.unchanged(c))return;
  this.uncertain=true;this.status('目录请求结果未明，正在读取权威状态；不会自动重发。');this.paint();
  try{await this.v.live.refresh()}catch(error){if(this.unchanged(c))this.status('权威状态刷新未完成，请等待连接恢复；不会自动重发目录。')}
 }
 async open(){
  this.paint();if(!this.v.live.ready||!this.world||this.locked())return;
  const n=this.world.entities[this.selected?.key];
  if(!this.supported(n)||n.resource!==this.selected?.resource){this.status('请选择当前地图可见且已核验的商店。');return}
  this.choice=null;
  const c=this.context(),request_id=crypto.randomUUID(),intent={request_id,npc:n.id,resource:n.resource};
  const resync=!!this.v.live.motion?.get(0)?.position_requires_resync;
  this.openFlight=intent;if(!resync)this.intent=intent;
  this.status(resync?'正在同步战斗后的位置；恢复后请重新选择商店。':'正在请求商品目录。');this.paint();
  try{
   const result=await this.v.live.post(resync?'/api/resync':'/api/shop/open',resync?{epoch:c.epoch}:{epoch:c.epoch,request_id,npc_key:n.key,expected_resource:n.resource});
   if(!this.unchanged(c))return;
   if(resync){this.selected=null;this.status('正在同步战斗后的位置；恢复后请重新选择商店。')}
   else if(result?.status==='unconfirmed')await this.unknown(c);
   // HTTP carries an operation status, never the catalog or a business ACK.
  }catch(error){
   if(!this.unchanged(c)||this.receipts.has(request_id))return;
   if(error.serverRejected){if(this.intent===intent)this.intent=null;this.status(error.message)}
   else await this.unknown(c);
  }finally{if(this.current(c)&&this.openFlight===intent){this.openFlight=null;this.paint()}}
 }
 async close(){
  this.paint();const active=this.active();
  if(!this.v.live.ready||!active||this.closeFlight||this.hidden.has(active.request_id)||this.flow.pending?.closed)return;
  const c=this.context(),request_id=active.request_id,token={request_id};
  this.choice=null;this.closeFlight=token;this.hidden.add(request_id);this.status('目录已隐藏；未决请求仍等待服务器结束。');this.paint();
  try{
   await this.v.live.post('/api/shop/close',{epoch:c.epoch,request_id});
   if(this.unchanged(c))this.status('目录已关闭；等待服务器状态同步。');
  }catch(error){
   if(!this.unchanged(c)||this.receipts.get(request_id)==='closed')return;
   if(error.serverRejected){this.hidden.delete(request_id);this.status(error.message)}
   else await this.unknown(c);
  }finally{if(this.current(c)&&this.closeFlight===token){this.closeFlight=null;this.paint()}}
 }
 event(e){
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.world)return;
  if(e.type==='shop_operation'&&this.validOperation(e.operation)){
   const operation=e.operation;
   if(operation.epoch!==this.v.live.epoch&&!operation.prior_session)return;
   // An older operation cannot unlock a newer local request or upgrade a terminal record.
   if((this.buyFlight||this.buyUncertain)&&this.buyRequest!==operation.request_id)return;
   if(this.purchase?.status==='pending'&&!this.purchase.prior_session&&this.purchase.request_id!==operation.request_id)return;
   if(this.purchase?.request_id===operation.request_id&&this.purchase.status!=='pending')return;
   const terminal=operation.status!=='pending',owned=this.buyRequest===operation.request_id;
   this.purchase={...operation};if(terminal){this.buyVersion++;this.buyFlight=null}this.buyUncertain=false;if(!terminal||owned)this.choice=null;this.purchaseNote='';
  }
  if(e.type==='shop_session'){
   this.choice=null;
   this.stateVersion++;this.flow=e.state||{};const result=e.result,status=result?.status;
   if(['received','closed'].includes(status))this.remember(this.receipts,result.request_id,status);
   if(this.flow.pending?.closed)this.hidden.add(this.flow.pending.request_id);
   // An authoritative state supersedes local HTTP work, including another tab's intent.
   this.intent=null;this.openFlight=null;
   this.status(this.flow.uncertain||status==='unconfirmed'?'目录结果未明，请等待权威状态恢复；不会自动重发。':this.flow.pending?.closed?'目录已关闭，等待旧回复结束。':this.flow.pending?'正在等待服务器目录。':this.flow.catalog&&!this.hidden.has(this.flow.catalog.request_id)?'已收到商品目录；可操作商品以按钮为准。':'目录已关闭；未发送游戏取消包。');
  }
  // Entity events only validate the existing projection; they never create receipts.
  this.paint();
 }
 validOperation(op){return !!op&&op.kind==='shop_buy_one'&&op.item===806&&op.quantity===1&&op.total_price===100&&typeof op.request_id==='string'&&['pending','confirmed','conflict','unconfirmed'].includes(op.status)}
 purchaseLocked(){return !!(this.buyFlight||this.buyUncertain||(this.purchase&&!this.purchase.prior_session&&['pending','conflict','unconfirmed'].includes(this.purchase.status)))}
 buyCapability(d,item){
  const cap=this.capabilities[d?.resource]?.buy_one;
  return !!cap&&d?.resource===66&&this.world?.map==='111'&&this.matches(d)&&cap.item===806&&cap.quantity===1&&cap.base_price===100&&cap.tax_ratio===100&&cap.total===100&&d.tax_ratio===cap.tax_ratio&&item?.kind===2&&item.resource===cap.item&&item.base_price===cap.base_price&&Number.isInteger(item.slot)&&item.slot>=0&&Number.isInteger(d.revision)&&typeof d.request_id==='string';
 }
 catalogVisible(d){const active=this.active();return !!this.v.live.ready&&!!d&&active?.request_id===d.request_id&&!this.hidden.has(d.request_id)&&!this.invalid.has(d.request_id)&&!this.flow.pending?.closed&&this.matches(d)}
 rowKey(item){return JSON.stringify([item?.slot,item?.kind,item?.resource,item?.base_price])}
 bindChoice(d,item){return {...this.context(),world:this.world,npc:this.world.entities[`5:${d.npc}`],catalog:d,request_id:d.request_id,revision:d.revision,slot:item.slot,row:this.rowKey(item),total:this.capabilities[d.resource].buy_one.total}}
 choiceValid(choice){
  const d=this.flow.catalog,item=d?.items.find(row=>row.slot===choice?.slot);
  return !!choice&&this.current(choice)&&choice.world===this.world&&choice.catalog===d&&choice.request_id===d?.request_id&&choice.revision===d?.revision&&choice.npc===this.world?.entities[`5:${d?.npc}`]&&choice.row===this.rowKey(item)&&this.catalogVisible(d)&&this.buyCapability(d,item);
 }
 canAfford(){const gold=this.world?.player?.gold;return Number.isInteger(gold)&&gold>=100&&gold<=4294967295}
 chooseBuy(choice){
  this.paint();if(this.locked()||!this.choiceValid(choice)||!this.canAfford())return;
  this.choice=choice;this.purchaseNote='';this.paint();
 }
 cancelBuy(){if(!this.choice||this.purchaseLocked())return;this.choice=null;this.purchaseNote='已取消选择，未发送购买请求。';this.paint()}
 async confirmBuy(){
  this.paint();const choice=this.choice;
  if(!this.choiceValid(choice)||this.locked()||!this.canAfford())return;
  const c=this.context(),version=this.buyVersion,request_id=crypto.randomUUID(),token={request_id},d=this.flow.catalog;
  this.buyFlight=token;this.buyRequest=request_id;this.buyUncertain=true;this.purchaseNote='已发送购买请求，等待服务器背包与金币双证确认；发送后不能撤销。';this.paint();
  // Catalog close/replacement invalidates selection, not the result of an already sent purchase.
  const current=()=>this.current(c)&&this.world===choice.world&&this.buyRequest===request_id&&this.buyFlight===token&&this.buyVersion===version;
  const unknown=async()=>{
   if(!current())return;
   this.choice=null;this.buyUncertain=true;this.purchaseNote='购买结果未明，正在读取权威状态；不会自动重发购买。';this.paint();
   try{await this.v.live.refresh()}catch(error){if(current())this.purchaseNote='购买结果未明，权威状态刷新未完成；不会自动重发购买。'}
  };
  try{
   const result=await this.v.live.post('/api/shop/buy-one',{epoch:c.epoch,request_id,npc_key:choice.npc.key,expected_resource:d.resource,revision:choice.revision,slot:choice.slot,expected:{kind:2,resource:806,base_price:100,tax_ratio:100,quantity:1,total:choice.total}});
   if(!current())return;
   if(result?.status==='unconfirmed')await unknown();
   else {this.choice=null;this.buyUncertain=true;this.purchaseNote='购买请求已提交，等待服务器背包与金币双证确认。'}
  }catch(error){
   if(!current())return;
   if(error.serverRejected){this.buyUncertain=false;this.purchaseNote=error.message;if(this.choiceValid(choice))this.choice=choice;else this.choice=null}
   else await unknown();
  }finally{if(this.current(c)&&this.buyFlight===token){this.buyFlight=null;this.paint()}}
 }
 paintPurchase(){
  if(this.choice&&!this.choiceValid(this.choice))this.choice=null;
  const $=this.$,choice=this.choice,op=this.purchase;
  const messages={pending:'购买待确认：等待服务器背包与金币双证。',confirmed:'服务器已确认购买1件，背包与金币已同步。',conflict:'购买结果冲突；等待权威状态恢复，不会自动重发。',unconfirmed:'购买未完整确认；等待权威状态恢复，不会自动重发。'};
  $('shop-purchase-status').textContent=this.purchaseNote||(op?(op.prior_session?'上次购买记录：':'')+messages[op.status]:'');
  $('shop-confirmation').hidden=!choice||this.purchaseLocked();
  const name=root.GAME_CATALOG?.items?.[806]?.name||'未知物品 806';
  $('shop-confirmation-detail').textContent=choice?`${name} · 数量1 · 费用${choice.total} GP · 买入不使用。`:'';
  $('shop-buy-confirm').disabled=!choice||this.locked()||!this.canAfford();
  $('shop-buy-cancel').disabled=!choice||this.purchaseLocked();
 }
 paint(){
  const $=this.$,ready=!!this.world&&this.v.live.ready;
  const npcs=Object.values(this.world?.entities||{}).filter(n=>n.kind===5).sort((a,b)=>a.id-b.id);
  const signature=JSON.stringify(npcs.map(n=>[n.key,n.resource,n.cell,this.capabilities[n.resource]?.name]));
  if(signature!==this.listSignature){
   this.listSignature=signature;const option=(text,value)=>{const o=document.createElement('option');o.textContent=text;o.value=value;return o};
   $('shop-list').replaceChildren(option('请选择商店…',''),...npcs.map(n=>option(`${this.capabilities[n.resource]?.name||'未核验商人 '+n.resource} · (${n.cell})`,n.key)));
  }
  const selected=this.world?.entities[this.selected?.key];
  if(this.selected&&(!selected||selected.kind!==5||selected.resource!==this.selected.resource)){this.selected=null;this.status('NPC已离开或身份变化，请重新选择。')}
  const active=this.active();
  if(active&&!this.matches(active)&&!this.invalid.has(active.request_id)){
   this.invalid.add(active.request_id);this.stateVersion++;this.status('NPC已离开或身份变化，目录已失效；等待服务器状态。');
  }
  $('shop-list').value=this.selected?.key||'';$('shop-list').disabled=!ready||this.locked();
  $('shop-open').disabled=!ready||this.locked()||!this.selected||!this.supported(selected);
  const buyEnabled=this.capabilities[66]?.buy_one;
  $('shop-coverage').textContent=buyEnabled?'仅已核验目录中的806可选择购买1件；买入不使用。':'靠近已核验的商人后查看商品；当前只开放目录，尚不能购买。';
  const d=this.flow.catalog,hidden=active&&(this.hidden.has(active.request_id)||this.invalid.has(active.request_id)||this.flow.pending?.closed);
  const show=ready&&d&&d.request_id===active?.request_id&&!hidden&&this.matches(d);
  $('shop-catalog').hidden=!show;
  $('shop-close').disabled=!ready||!active||!!hidden||!!this.closeFlight;
  $('shop-meta').textContent=show?`税率（服务器原值）：${d.tax_ratio}`:'';
  const rows=show?d.items.map(item=>{
   const row=document.createElement('div');
   const name=item.kind===2?(root.GAME_CATALOG?.items?.[item.resource]?.name||`未知物品 ${item.resource}`):`未知类型 ${item.kind} · 资源 ${item.resource}`;
   row.textContent=`${name} · 基础价格：${item.base_price}`;
   if(this.buyCapability(d,item)){
    const button=document.createElement('button'),label=document.createElement('span');
    label.textContent=row.textContent;button.type='button';button.textContent='选择1件';button.disabled=this.locked()||!this.canAfford();
    const choice=this.bindChoice(d,item);button.onclick=()=>this.chooseBuy(choice);row.replaceChildren(label,button);
    if(!this.canAfford()){const reason=document.createElement('span');reason.textContent='余额不足或尚未同步';row.replaceChildren(label,button,reason)}
   }
   return row;
  }):[];
  if(show&&!rows.length){const row=document.createElement('div');row.textContent='服务器返回空目录。';rows.push(row)}
  $('shop-items').replaceChildren(...rows);this.paintPurchase();
 }
}
root.ShopUI=ShopUI;
})(window);
