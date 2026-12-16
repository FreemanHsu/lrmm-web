/* Server-owned shop catalog and capability-gated ordinary single-row purchase. */
(function(root){
'use strict';
class ShopUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById(id);this.generation=0;this.stateVersion=0;
  this.reset();
  this.$('shop-list').onchange=e=>{const n=this.world?.entities[e.target.value];this.selected=n?{key:n.key,resource:n.resource}:null;this.paint()};
  this.$('shop-buy-quantity').oninput=e=>this.changeQuantity(e.target.value);
  this.$('shop-buy-cancel').onclick=()=>this.cancelBuy();
  this.$('shop-open').onclick=()=>this.open();this.$('shop-close').onclick=()=>this.close();this.paint();
 }
 reset(){
  this.world=null;this.flow={};this.capabilities={};this.wearProfiles={};this.filteredCatalog=null;this.selected=null;this.intent=null;this.openFlight=null;this.closeFlight=null;
  this.choice=null;this.purchase=null;this.buyFlight=null;this.buyRequest=null;this.buyUncertain=false;this.purchaseNote='';this.buyVersion=0;
  this.snapshot=null;this.localPurchaseRequest=null;this.cart=new Map();
  this.hidden=new Set();this.invalid=new Set();this.receipts=new Map();this.uncertain=false;
 }
 status(text){this.$('shop-status').textContent=text}
 clear(){const previous=this.purchase,uncertain=this.buyFlight||this.buyUncertain;this.generation++;this.stateVersion++;this.reset();if(previous)this.purchase={...previous,status:previous.status==='pending'?'unconfirmed':previous.status,prior_session:true};if(uncertain&&!previous)this.purchaseNote='购买结果未明，等待权威状态恢复；不会自动重发购买。';this.status('连接变化，商店目录已失效。');this.paint()}
 sync(state){
  this.generation++;this.stateVersion++;this.reset();this.world=state.world;this.wearProfiles=state.equipment_capabilities?.items||{};
  this.snapshot={epoch:this.v.live.epoch,stream:this.v.live.generation,entry:this.v.live.entryGeneration,owner:this.world?.player?.entity_id};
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
 locked(){return !!((window.petUI?.busy||(window.petReviveUI?.busy||window.petSynthesisUI?.busy||(window.storageUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||window.petHealUI?.busy||window.fireballUI?.busy||(window.monsterStunUI?.busy||window.petStatItemUI?.busy))||window.skillLearningUI?.busy||window.questActionUI?.busy))))||this.purchaseLocked()||this.openFlight||this.intent||this.flow.pending||this.flow.uncertain||this.uncertain||this.closeFlight||this.world?.skill_operation?.status==='pending')}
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
   if(this.purchase&&!this.purchase.prior_session&&this.purchase.status!=='confirmed'&&this.purchase.request_id!==operation.request_id)return;
   if(this.purchase?.request_id===operation.request_id&&this.purchase.status!=='pending')return;
   const terminal=operation.status!=='pending',owned=this.buyRequest===operation.request_id;
   if(owned){
    const local=this.localPurchaseRequest;
    if(!this.matchesPurchase(local,operation))return;
    if(operation.status==='confirmed'&&local.line&&this.cart.get(local.slot)===local.line)this.cart.delete(local.slot);
   }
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
 integer(value,max=4294967295){return Number.isInteger(value)&&value>=0&&value<=max}
 itemName(item){return root.GAME_CATALOG?.items?.[item]?.name||`未知物品 ${item}`}
 validOperation(op){
  if(!op||typeof op.request_id!=='string'||!['pending','confirmed','conflict','unconfirmed'].includes(op.status))return false;
  if(op.kind==='shop_buy_one')return op.item===806&&op.quantity===1&&op.total_price===100;
  if(op.item===170)return op.kind==='shop_purchase'&&op.profile_id==='ordinary-170-v1'&&
   op.npc_resource===90&&/^5:([0-9]|[1-5][0-9]|6[0-3])$/.test(op.npc_key)&&
   this.integer(op.catalog_slot,99)&&this.integer(op.catalog_revision)&&op.catalog_revision>0&&
   op.quantity===1&&op.unit_price===0&&op.total_price===0;
  return op.kind==='shop_purchase'&&this.integer(op.item)&&op.item>0&&this.integer(op.quantity,65535)&&op.quantity>0&&this.integer(op.unit_price)&&(op.unit_price>0||[311,319].includes(op.item))&&this.integer(op.total_price)&&op.total_price===op.quantity*op.unit_price&&typeof op.profile_id==='string'&&!!op.profile_id;
 }
 matchesPurchase(local,op){
  // The receipt's slot is the inventory destination. Only catalog_slot identifies the offer.
  return !!local&&this.snapshotCurrent()&&!op.prior_session&&local.epoch===op.epoch&&local.world===this.world&&
   op.item===local.item&&op.quantity===local.quantity&&op.total_price===local.unit*local.quantity&&
   (local.profile.legacy||op.kind==='shop_purchase'&&op.unit_price===local.unit&&op.profile_id===local.profile.profile_id)&&
   (op.catalog_slot===undefined||op.catalog_slot===local.slot)&&
   (op.catalog_revision===undefined||op.catalog_revision===local.revision)&&
   (op.npc_key===undefined||op.npc_key===local.npcKey)&&
   (op.npc_resource===undefined||op.npc_resource===local.serviceResource);
 }
 purchaseLocked(){return !!(this.buyFlight||this.buyUncertain||(this.purchase&&!this.purchase.prior_session&&['pending','conflict','unconfirmed'].includes(this.purchase.status)))}
 purchaseProfile(d,item){
  // Public listing permits are catalog-only, even beside a purchasable quest item.
  if(item?.kind===2&&[80,386].includes(item.resource))return null;
  const service=this.capabilities[d?.resource];
  // Presence of the generic provider is authoritative, including an empty/invalid provider.
  if(service&&Object.hasOwn(service,'purchase_profiles')){
   const profiles=service.purchase_profiles,p=profiles&&Object.hasOwn(profiles,item?.resource)?profiles[item.resource]:null;
   if(!p||p.item!==item?.resource||!this.integer(p.item)||p.item===0||typeof p.profile_id!=='string'||!p.profile_id||p.generation!=='ordinary-zero-v1'||!this.integer(p.max_count,65535)||p.max_count===0)return null;
   if(p.item===170&&(d.resource!==90||this.world?.map!=='057'||p.profile_id!=='ordinary-170-v1'||p.max_count!==1))return null;
   if(p.item===8019&&(d.resource!==57||this.world?.map!=='057'||p.profile_id!=='ordinary-8019-v1'||p.max_count!==1))return null;
   if(p.wear_level!==undefined&&!this.integer(p.wear_level,65535))return null;
   return {profile_id:p.profile_id,item:p.item,max_count:p.max_count,generation:p.generation,wear_level:p.wear_level,legacy:false};
  }
  // Compatibility for old snapshots only; new providers never fall back to this legacy contract.
  const cap=service?.buy_one;
  if(cap&&d?.resource===66&&this.world?.map==='111'&&cap.item===806&&cap.quantity===1&&cap.base_price===100&&cap.tax_ratio===100&&cap.total===100&&item?.resource===806&&item.base_price===100)return {item:806,max_count:1,legacy:true};
  return null;
 }
 buyReason(d,item){
  if(!this.matches(d)||d.mode!==0||!this.integer(item?.slot,99)||!this.integer(d.revision)||typeof d.request_id!=='string')return '目录尚未就绪';
  if(item.kind!==2)return '此类商品尚未开放购买';
  if([80,386].includes(item.resource))return '仅可查看报价，购买和摆摊未开放';
  const profile=this.purchaseProfile(d,item);if(!profile)return '此商品尚未开放购买';
  if(d.tax_ratio!==100)return '此税率尚未开放购买';
  if(profile.item===170)return item.base_price===0?'':'传送戒指报价与已核验目录不符';
  if(profile.item===8019){
   const w=this.world;
   if(item.base_price!==500000)return '解除诅咒药水报价不符';
   if(!w.quests_snapshot_complete||w.quests?.[169]!==1||Object.hasOwn(w.quests,170))return '仅限凯利的测试第一阶段';
   if(!w.inventory?.pocket||Object.values(w.inventory.pocket).some(r=>r.item===8019))return '先核对背包，已有药水无需再买';
  }
  if(!this.integer(item.base_price)||(item.base_price===0&&![311,319].includes(profile.item)))return '此价格尚未开放购买';
  return '';
 }
 buyCapability(d,item){return !this.buyReason(d,item)}
 snapshotCurrent(){
  const s=this.snapshot,live=this.v.live;
  return !!s&&s.epoch===live.epoch&&s.stream===live.generation&&s.entry===live.entryGeneration&&s.owner===this.world?.player?.entity_id;
 }
 catalogVisible(d){
  return !!this.v.live.ready&&!!d&&this.snapshotCurrent()&&this.active()?.request_id===d.request_id&&
   !this.hidden.has(d.request_id)&&!this.invalid.has(d.request_id)&&!this.flow.pending?.closed&&this.matches(d);
 }
 rowKey(item){return JSON.stringify([item?.slot,item?.kind,item?.resource,item?.base_price])}
 bindChoice(d,item){const profile=this.purchaseProfile(d,item);return {...this.context(),world:this.world,npc:this.world.entities[`5:${d.npc}`],catalog:d,map:this.world.map,serviceResource:d.resource,npcKey:`5:${d.npc}`,request_id:d.request_id,revision:d.revision,slot:item.slot,row:this.rowKey(item),profile,profileKey:JSON.stringify(profile),tax:d.tax_ratio,item:item.resource,unit:item.base_price,quantity:1,quantityText:'1'}}
 choiceValid(choice,ignoreFilter=false){
  const d=this.flow.catalog;
  if(!choice||!d||!this.unchanged(choice)||choice.catalog!==d||!this.catalogVisible(d))return false;
  const rows=d.items.filter(row=>row.slot===choice.slot),item=rows[0];
  return rows.length===1&&(ignoreFilter||this.filteredCatalog!==d||this.suitable(choice.profile))&&
   choice.world===this.world&&choice.map===this.world.map&&choice.serviceResource===d.resource&&
   choice.npcKey===`5:${d.npc}`&&choice.request_id===d.request_id&&choice.revision===d.revision&&
   choice.npc===this.world.entities[choice.npcKey]&&choice.row===this.rowKey(item)&&choice.tax===d.tax_ratio&&
   choice.profileKey===JSON.stringify(this.purchaseProfile(d,item))&&this.buyCapability(d,item);
 }
 affordableMax(choice){const gold=this.world?.player?.gold;return choice&&this.integer(gold)?(choice.unit===0?([170,311,319].includes(choice.profile.item)?choice.profile.max_count:0):Math.min(choice.profile.max_count,Math.floor(gold/choice.unit),Math.floor(4294967295/choice.unit))):0}
 pocketReason(){
  const pocket=this.world?.inventory?.pocket;
  if(!pocket||typeof pocket!=='object'||Array.isArray(pocket)||Object.entries(pocket).some(([key,r])=>!r||!this.integer(r.slot,79)||String(r.slot)!==key))return '背包尚未完整同步。';
  return Object.keys(pocket).length>=80?'购买前请保留至少一个空背包槽。':'';
 }
 quantityReason(choice){
  if(!choice||!this.integer(choice.quantity,65535)||choice.quantity<1||choice.quantity>choice.profile.max_count)return '请输入允许范围内的整数数量。';
  const pocketReason=this.pocketReason();if(pocketReason)return pocketReason;
  if(choice.quantity*choice.unit>4294967295)return '购买总价超出允许范围。';
  if(choice.quantity>this.affordableMax(choice))return '余额不足或尚未同步。';
  return '';
 }
 chooseBuy(choice){
  this.paint();if(this.locked()||!this.choiceValid(choice)||this.quantityReason(choice))return;
  this.choice={...(this.cart.get(choice.slot)||choice)};this.purchaseNote='';this.paint();
 }
 changeQuantity(value){
  if(!this.choiceValid(this.choice)||this.locked())return;
  this.choice.quantityText=String(value);this.choice.quantity=/^[0-9]+$/.test(this.choice.quantityText)?Number(this.choice.quantityText):NaN;this.paintPurchase();
 }
 cancelBuy(){if(!this.choice||this.purchaseLocked())return;this.choice=null;this.purchaseNote='已取消选择，未发送购买请求。';this.paint()}
 // A list is a set of local drafts for one quote. Editing a preview never edits
 // the saved line, and selecting any line still requires the normal confirmation.
 mountCart(){
  const make=tag=>document.createElement(tag),add=make('button'),box=make('details'),summary=make('summary');
  const rows=make('div'),note=make('small'),clear=make('button');
  add.type=clear.type='button';add.id='shop-cart-add';box.id='shop-cart';rows.id='shop-cart-rows';
  clear.textContent='清空清单';clear.id='shop-cart-clear';box.open=true;
  if(rows.style)Object.assign(rows.style,{maxHeight:'15vh',overflow:'auto',overscrollBehavior:'contain'});
  box.replaceChildren(summary,rows,note,clear);
  this.$('shop-buy-cancel').after?.(add);this.$('shop-meta').before?.(box);
  this.cartView={box,summary,rows,note,add,clear};
 }
 paintCart(choice,quantity){
  if(!this.cartView){
   if(!choice)return;
   this.mountCart();
  }
  const {box,summary,rows,note,add,clear}=this.cartView,locked=this.locked();
  for(const [slot,line] of this.cart)if(!this.choiceValid(line,true))this.cart.delete(slot);
  add.textContent=this.cart.has(choice?.slot)?'更新清单':'加入清单';
  add.disabled=this.$('shop-buy-confirm').disabled;
  add.onclick=()=>{
   this.paint();
   if(this.choice!==choice||!this.choiceValid(choice)||this.locked()||choice.quantity!==quantity||this.quantityReason(choice))return;
   this.cart.set(choice.slot,{...choice});this.choice=null;box.open=true;this.paint();
  };
  const lines=[...this.cart.values()];
  box.hidden=!lines.length;
  if(box.hidden){
   if(this.cartView.lines){rows.replaceChildren();this.cartView.lines=null;clear.onclick=null;summary.textContent=note.textContent=''}
   return;
  }
  const total=lines.reduce((sum,line)=>sum+line.quantity*line.unit,0),gold=this.world.player?.gold;
  summary.textContent=`购物清单 · ${lines.length} 行 · 合计 ${total} GP · 余额 ${this.integer(gold)?gold+' GP':'待同步'}`;
  const pocket=this.pocketReason(),space=pocket?0:80-Object.keys(this.world.inventory.pocket).length;
  note.textContent='逐行预览并确认。'+(this.integer(gold)&&total>gold?'整单余额不足。':'')+
   (pocket||(lines.length>space?`仅余 ${space} 个空格，少于清单行数。`:''));
  // World updates can arrive between pointer down and click or during keyboard navigation.
  const previous=this.cartView.lines,available=lines.map(line=>this.filteredCatalog!==line.catalog||this.suitable(line.profile));
  if(previous?.length===lines.length&&clear.disabled===locked&&
     lines.every((line,i)=>previous[i]===line&&this.cartView.available[i]===available[i]))return;
  this.cartView.lines=lines;this.cartView.available=available;
  clear.disabled=locked;
  clear.onclick=()=>{
   if(this.locked()||lines.length!==this.cart.size||lines.some(line=>this.cart.get(line.slot)!==line))return;
   this.cart.clear();this.choice=null;this.paint();
  };
  rows.replaceChildren(...lines.map((line,i)=>{
   const row=document.createElement('div'),preview=document.createElement('button'),remove=document.createElement('button');
   row.className='controls';preview.type=remove.type='button';remove.disabled=locked;preview.disabled=locked||!available[i];
   preview.textContent=`${available[i]?'预览':'显示全部后预览'} · 货位 ${line.slot+1} · ${this.itemName(line.item)} × ${line.quantity} · ${line.quantity*line.unit} GP`;
   remove.textContent='移除';remove.title=`移除货位 ${line.slot+1}`;
   preview.onclick=()=>{
    this.paint();
    if(this.locked()||this.cart.get(line.slot)!==line||!this.choiceValid(line))return;
    this.choice={...line};this.purchaseNote='';this.paint();
    this.$('shop-confirmation').scrollIntoView?.({block:'nearest'});
   };
   remove.onclick=()=>{
    if(this.locked()||this.cart.get(line.slot)!==line)return;
    if(this.choice?.slot===line.slot)this.choice=null;
    this.cart.delete(line.slot);this.paint();
   };
   row.replaceChildren(preview,remove);return row;
  }));
 }
 async confirmBuy(preview=this.choice,quantity=preview?.quantity){
  this.paint();const choice=this.choice;
  if(choice!==preview||!this.choiceValid(choice)||quantity!==choice.quantity||this.locked()||this.quantityReason(choice))return;
  const c=this.context(),version=this.buyVersion,request_id=crypto.randomUUID(),token={request_id},d=this.flow.catalog;
  if(this.cart.has(choice.slot))this.cart.set(choice.slot,{...choice});
  const line=this.cart.get(choice.slot);
  this.localPurchaseRequest={...choice,request_id,line};
  this.buyFlight=token;this.buyRequest=request_id;this.buyUncertain=true;this.purchaseNote='已发送购买请求，等待服务器背包与金币双证确认；发送后不能撤销。';this.paint();
  // Catalog close/replacement invalidates selection, not the result of an already sent purchase.
  const current=()=>this.current(c)&&this.world===choice.world&&this.buyRequest===request_id&&this.buyFlight===token&&this.buyVersion===version;
  const unknown=async()=>{
   if(!current())return;
   this.choice=null;this.buyUncertain=true;this.purchaseNote='购买结果未明，正在读取权威状态；不会自动重发购买。';this.paint();
   try{await this.v.live.refresh()}catch(error){if(current())this.purchaseNote='购买结果未明，权威状态刷新未完成；不会自动重发购买。'}
  };
  try{
   const expected={kind:2,resource:choice.item,base_price:choice.unit,tax_ratio:choice.tax,quantity:choice.quantity,total:choice.quantity*choice.unit};
   if(!choice.profile.legacy)expected.profile_id=choice.profile.profile_id;
   const result=await this.v.live.post(choice.profile.legacy?'/api/shop/buy-one':'/api/shop/buy',{epoch:c.epoch,request_id,npc_key:choice.npc.key,expected_resource:d.resource,revision:choice.revision,slot:choice.slot,expected});
   if(!current())return;
   if(result?.status==='unconfirmed')await unknown();
   else {this.choice=null;this.buyUncertain=true;this.purchaseNote='购买请求已提交，等待服务器背包与金币双证确认。'}
  }catch(error){
   if(!current())return;
   if(error.serverRejected){this.buyUncertain=false;this.purchaseNote=error.message;this.choice=this.choiceValid(choice)?{...choice}:null}
   else await unknown();
  }finally{if(this.current(c)&&this.buyFlight===token){this.buyFlight=null;this.paint()}}
 }
 paintPurchase(){
  if(this.choice&&!this.choiceValid(this.choice))this.choice=null;
  const $=this.$,choice=this.choice,op=this.purchase;
  const messages={pending:'购买待确认：等待服务器背包与金币双证。',confirmed:'服务器已确认购买，背包与金币已同步。',conflict:'购买结果冲突；等待权威状态恢复，不会自动重发。',unconfirmed:'购买未完整确认；等待权威状态恢复，不会自动重发。'};
  const slot=this.integer(op?.catalog_slot,99)?`货位 ${op.catalog_slot+1} · `:'';
  const detail=op?`${slot}${this.itemName(op.item)} · 数量${op.quantity} · 单价${op.kind==='shop_buy_one'?op.total_price:op.unit_price} GP · 总价${op.total_price} GP。`:'';
  const local=this.localPurchaseRequest,own=op&&!op.prior_session&&local&&local.request_id===op.request_id&&local.epoch===op.epoch&&local.epoch===this.v.live.epoch&&local.world===this.world;
  $('shop-purchase-status').textContent=this.purchaseNote||(op?(own?'':op.prior_session?'上次购买记录：':'恢复的购买记录：')+messages[op.status]+detail+(own?'':'此记录不代表本页新的购买成功；不会自动重发。'):'');
  $('shop-confirmation').hidden=!choice||this.purchaseLocked();
  const reason=choice?this.quantityReason(choice):'',total=choice&&this.integer(choice.quantity,65535)&&choice.quantity>0?choice.quantity*choice.unit:null;
  const wear=choice&&this.wearHint(choice.profile);
  $('shop-confirmation-detail').textContent=choice?`货位 ${choice.slot+1} · ${this.itemName(choice.item)} · 数量${Number.isInteger(choice.quantity)?choice.quantity:'待填写'} · 单价${choice.unit} GP · 费用${total===null?'待填写':total} GP · 买入不使用。${wear||''}`:'';
  const quantity=$('shop-buy-quantity');quantity.value=choice?.quantityText||'';quantity.min='1';quantity.max=String(choice?this.affordableMax(choice):0);quantity.disabled=!choice||this.locked()||choice.profile.max_count===1;
  $('shop-quantity-status').textContent=choice?`按余额与商品上限最多可选${this.affordableMax(choice)}件；商品单次数量上限${choice.profile.max_count}。${reason}`:'';
  $('shop-buy-confirm').disabled=!choice||this.locked()||!!reason;
  $('shop-buy-cancel').disabled=!choice||this.purchaseLocked();
  const count=choice?.quantity;
  // Opening a preview moves controls under the pointer. Do not spend on the second click.
  $('shop-buy-confirm').onclick=event=>{if(!(event?.detail>1))return this.confirmBuy(choice,count)};
  this.paintCart(choice,count);
 }
 supplyHint(item){
  const profiles=this.world?.consumable_capabilities?.profiles;
  if(!Array.isArray(profiles))return '';
  const matches=profiles.filter(p=>p?.item===item);
  if(matches.length!==1)return '';
  const p=matches[0];
  if(p.target!==3||p.quantity!==1||!['hp','mp'].includes(p.stat)||p.stat_index!==(p.stat==='hp'?10:11)||!this.integer(p.amount,65535)||!p.amount)return '';
  const pocket=this.world?.inventory?.pocket;
  const held=pocket&&Object.values(pocket).filter(r=>r?.item===item);
  const count=held?.every(r=>this.integer(r.count,999)&&r.count>0)?' · 背包 '+held.reduce((n,r)=>n+r.count,0):'';
  return ' · 每份最多恢复 '+p.amount+' '+p.stat.toUpperCase()+count;
 }
 wearRule(profile){
  if(profile?.wear_level===undefined)return null;
  const rule=this.wearProfiles[profile.item];
  return rule?.item===profile.item&&rule.ordinary===true&&rule.required_level===profile.wear_level&&typeof rule.can_equip_type==='boolean'?rule:null;
 }
 suitable(profile){
  const level=this.world?.player?.level;
  return !!this.wearRule(profile)?.can_equip_type&&this.integer(level)&&level>=profile.wear_level;
 }
 wearHint(profile,short=false){
  if(profile.wear_level===undefined)return '';
  const rule=this.wearRule(profile),level=profile.wear_level;
  const needed=level?(short?'Lv':'穿戴需要 Lv')+level:'无等级要求';
  if(!rule)return needed+(short?' · 暂不支持穿戴':'，网页暂不支持穿戴此装备。');
  if(!rule.can_equip_type)return needed+(short?' · 职业不符':'，当前角色类型无法穿戴。');
  if(this.integer(this.world?.player?.level)&&this.world.player.level<level)return needed+(short?' · 等级不足':'，当前等级不足。');
  return needed+(short?'':'，购入后可在背包查看穿戴条件。');
 }
 catalogRows(d){
  const meta=this.$('shop-meta'),tax=d?'税率（服务器原值）：'+d.tax_ratio:'';
  meta.textContent=tax;
  if(!d||d!==this.filteredCatalog)this.filteredCatalog=null;
  if(!d)return [];
  const suitable=d.items.filter(item=>item.kind===2&&this.suitable(this.purchaseProfile(d,item)));
  if(!suitable.length||suitable.length===d.items.length){this.filteredCatalog=null;return d.items}
  const label=document.createElement('span'),button=document.createElement('button');
  label.textContent=tax+' ';button.type='button';button.disabled=this.locked();
  button.textContent=this.filteredCatalog?'显示全部商品':'只看职业和等级符合的装备（'+suitable.length+'）';
  button.onclick=()=>{
   if(this.locked()||this.flow.catalog!==d||!this.catalogVisible(d))return;
   this.choice=null;this.filteredCatalog=this.filteredCatalog?null:d;
   this.$('shop-items').scrollTop=0;this.paint();
  };
  meta.replaceChildren(label,button);
  return this.filteredCatalog?suitable:d.items;
 }
 paint(){
  const $=this.$,ready=!!this.world&&this.v.live.ready;
  const npcs=Object.values(this.world?.entities||{}).filter(n=>this.supported(n)).sort((a,b)=>a.id-b.id);
  const signature=JSON.stringify(npcs.map(n=>[n.key,n.resource,n.cell,this.capabilities[n.resource]?.name]));
  if(signature!==this.listSignature){
   this.listSignature=signature;const option=(text,value)=>{const o=document.createElement('option');o.textContent=text;o.value=value;return o};
   $('shop-list').replaceChildren(option('请选择商店…',''),...npcs.map(n=>option(`${this.capabilities[n.resource]?.name||'未核验商人 '+n.resource} · (${n.cell})`,n.key)));
  }
  const selected=this.world?.entities[this.selected?.key];
  if(this.selected&&(!selected||selected.kind!==5||selected.resource!==this.selected.resource)){this.selected=null;this.status('NPC已离开或身份变化，请重新选择。')}
  const active=this.active();
  if(active&&this.selected&&(active.npc!==selected?.id||active.resource!==selected?.resource)){
   this.choice=null;this.hidden.add(active.request_id);
  }
  if(active&&!this.matches(active)&&!this.invalid.has(active.request_id)){
   this.invalid.add(active.request_id);this.stateVersion++;this.status('NPC已离开或身份变化，目录已失效；等待服务器状态。');
  }
  $('shop-list').value=this.selected?.key||'';$('shop-list').disabled=!ready||this.locked();
  $('shop-open').disabled=!ready||this.locked()||!this.selected||!this.supported(selected);
  const buyEnabled=Object.values(this.capabilities).some(cap=>Object.hasOwn(cap,'purchase_profiles')?Object.keys(cap.purchase_profiles||{}).length:cap.buy_one);
  $('shop-coverage').textContent=buyEnabled?'可先加入清单，逐行确认购买。关闭或重开目录会清空清单。':'靠近已核验的商人后查看商品；当前只开放目录，尚不能购买。';
  const d=this.flow.catalog,hidden=active&&(this.hidden.has(active.request_id)||this.invalid.has(active.request_id)||this.flow.pending?.closed);
  const show=ready&&this.catalogVisible(d);
  $('shop-catalog').hidden=!show;
  $('shop-close').disabled=!ready||!active||!!hidden||!!this.closeFlight;
  const items=this.catalogRows(show?d:null);
  // Some catalogs repeat only part of a page. Each server slot is
  // independently addressable, even when the two prices are identical.
  const counts=new Map(),key=item=>item.kind+':'+item.resource;
  if(show)for(const item of d.items)counts.set(key(item),(counts.get(key(item))||0)+1);
  const rows=show?items.map(item=>{
   const row=document.createElement('div');
   const name=item.kind===2?(root.GAME_CATALOG?.items?.[item.resource]?.name||`未知物品 ${item.resource}`):`未知类型 ${item.kind} · 资源 ${item.resource}`;
   row.textContent=`${name} · 基础价格：${item.base_price}`;
   if(counts.get(key(item))>1)row.textContent+=' · 货位 '+(item.slot+1);
   if(this.buyCapability(d,item)){
    const button=document.createElement('button'),label=document.createElement('span');
    const choice=this.bindChoice(d,item);
    if(choice.profile.wear_level!==undefined)row.textContent+=' · '+this.wearHint(choice.profile,true);
    else row.textContent+=this.supplyHint(item.resource);
    label.textContent=row.textContent;button.type='button';button.textContent='选择购买';button.disabled=this.locked()||!!this.quantityReason(choice);
    button.onclick=()=>this.chooseBuy(choice);row.replaceChildren(label,button);
    if(this.quantityReason(choice)){const reason=document.createElement('span');reason.textContent=this.quantityReason(choice);row.replaceChildren(label,button,reason)}
   }else row.textContent+=` · ${this.buyReason(d,item)}`;
   return row;
  }):[];
  if(show&&!rows.length){const row=document.createElement('div');row.textContent='服务器返回空目录。';rows.push(row)}
  $('shop-items').replaceChildren(...rows);this.paintPurchase();
 }
}
root.ShopUI=ShopUI;
})(window);
