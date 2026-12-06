/* Read-only ordinary-shop catalog. Only server snapshots/events supply rows. */
(function(root){
'use strict';
class ShopUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById(id);this.generation=0;this.stateVersion=0;
  this.reset();
  this.$('shop-list').onchange=e=>{const n=this.world?.entities[e.target.value];this.selected=n?{key:n.key,resource:n.resource}:null;this.paint()};
  this.$('shop-open').onclick=()=>this.open();this.$('shop-close').onclick=()=>this.close();this.paint();
 }
 reset(){
  this.world=null;this.flow={};this.capabilities={};this.selected=null;this.intent=null;this.openFlight=null;this.closeFlight=null;
  this.hidden=new Set();this.invalid=new Set();this.receipts=new Map();this.uncertain=false;
 }
 status(text){this.$('shop-status').textContent=text}
 clear(){this.generation++;this.stateVersion++;this.reset();this.status('连接变化，商店目录已失效。');this.paint()}
 sync(state){
  this.generation++;this.stateVersion++;this.reset();this.world=state.world;
  this.flow=state.shop_session||{};this.capabilities=state.shop_capabilities||{};
  this.status(this.flow.uncertain?'目录结果未明，请等待权威状态恢复；不会自动重发。':this.flow.pending?.closed?'目录已关闭，等待旧回复结束。':this.flow.pending?'正在等待服务器目录。':this.flow.catalog?'已同步只读目录。':'靠近商店后选择并打开只读目录。');this.paint();
 }
 supported(n){return !!this.capabilities[n?.resource]?.open&&this.world?.map===this.capabilities[n?.resource]?.map&&n?.kind===5&&Number.isInteger(n.id)&&n.id>=0&&n.id<=63&&n.key===`5:${n.id}`}
 matches(active){const n=this.world?.entities[`5:${active?.npc}`];return !!active&&this.supported(n)&&n.resource===active.resource}
 // A newly requested catalog owns close even before its pending SSE arrives.
 active(){return this.intent||this.flow.pending||this.flow.catalog}
 context(){return {generation:this.generation,epoch:this.v.live.epoch,version:this.stateVersion}}
 current(c){return c.generation===this.generation&&c.epoch===this.v.live.epoch}
 unchanged(c){return this.current(c)&&c.version===this.stateVersion}
 locked(){return !!(this.openFlight||this.intent||this.flow.pending||this.flow.uncertain||this.uncertain||this.closeFlight||this.world?.skill_operation?.status==='pending')}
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
  const c=this.context(),request_id=crypto.randomUUID(),intent={request_id,npc:n.id,resource:n.resource};
  const resync=!!this.v.live.motion?.get(0)?.position_requires_resync;
  this.openFlight=intent;if(!resync)this.intent=intent;
  this.status(resync?'正在同步战斗后的位置；恢复后请重新选择商店。':'正在请求只读目录。');this.paint();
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
  this.closeFlight=token;this.hidden.add(request_id);this.status('目录已隐藏；未决请求仍等待服务器结束。');this.paint();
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
  if(e.type==='shop_session'){
   this.stateVersion++;this.flow=e.state||{};const result=e.result,status=result?.status;
   if(['received','closed'].includes(status))this.remember(this.receipts,result.request_id,status);
   if(this.flow.pending?.closed)this.hidden.add(this.flow.pending.request_id);
   // An authoritative state supersedes local HTTP work, including another tab's intent.
   this.intent=null;this.openFlight=null;
   this.status(this.flow.uncertain||status==='unconfirmed'?'目录结果未明，请等待权威状态恢复；不会自动重发。':this.flow.pending?.closed?'目录已关闭，等待旧回复结束。':this.flow.pending?'正在等待服务器目录。':this.flow.catalog&&!this.hidden.has(this.flow.catalog.request_id)?'已收到只读目录；仅供查看。':'目录已关闭；未发送游戏取消包。');
  }
  // Entity events only validate the existing projection; they never create receipts.
  this.paint();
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
  $('shop-coverage').textContent='靠近已核验的商人后查看商品；当前只开放目录，尚不能购买。';
  const d=this.flow.catalog,hidden=active&&(this.hidden.has(active.request_id)||this.invalid.has(active.request_id)||this.flow.pending?.closed);
  const show=ready&&d&&d.request_id===active?.request_id&&!hidden&&this.matches(d);
  $('shop-catalog').hidden=!show;
  $('shop-close').disabled=!ready||!active||!!hidden||!!this.closeFlight;
  $('shop-meta').textContent=show?`税率（服务器原值）：${d.tax_ratio}`:'';
  const rows=show?d.items.map(item=>{
   const row=document.createElement('div');
   const name=item.kind===2?(root.GAME_CATALOG?.items?.[item.resource]?.name||`未知物品 ${item.resource}`):`未知类型 ${item.kind} · 资源 ${item.resource}`;
   row.textContent=`${name} · 基础价格：${item.base_price}`;return row;
  }):[];
  if(show&&!rows.length){const row=document.createElement('div');row.textContent='服务器返回空目录。';rows.push(row)}
  $('shop-items').replaceChildren(...rows);
 }
}
root.ShopUI=ShopUI;
})(window);
