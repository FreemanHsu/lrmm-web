/* Read-only type4 service window. No price calculation or revive submission. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const integer=(x,max)=>Number.isInteger(x)&&x>=0&&x<=max;
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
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
  this.v=view;this.$=id=>document.getElementById('pet-revive-'+id);this.serial=0;this.version=0;this.flight=null;this.hidden=new Set();this.clear();
  this.$('list').onchange=e=>{const n=this.world?.entities?.[e.target.value];this.selected=this.supported(n)?{key:n.key,resource:n.resource}:null;this.paint()};
  this.$('open').onclick=()=>this.open();this.$('close').onclick=()=>this.close();
 }
 clear(){this.serial++;this.version++;this.world=null;this.selected=null;this.capabilities={};this.flow={service:null,pending:null,uncertain:false};this.intent=null;this.closeFlight=null;this.localUnknown=false;this.message='等待入图后查询复活服务。';this.paint()}
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  const sameEpoch=this.boundEpoch===state.epoch;
  this.serial++;this.version++;this.boundEpoch=state.epoch;this.world=state.world;this.capabilities=state.pet_revive_capabilities||{};
  if(!sameEpoch){this.flight=null;this.hidden.clear()}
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
 get busy(){return !!(this.flight||this.intent||this.flow?.pending||this.flow?.uncertain||this.localUnknown||this.closeFlight)}
 externalBusy(){const w=this.world;return !!(root.starterRewardUI?.busy||root.petUI?.busy||w?.skill_operation?.status==='pending'||w?.shop_operation?.status==='pending'||['pending','conflict','unconfirmed'].includes(w?.inventory_operation?.status)||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length||root.shopUI?.flow?.pending||root.shopUI?.flow?.uncertain||root.shopUI?.openFlight||root.shopUI?.buyFlight||root.shopUI?.buyUncertain||root.npcUI?.flow?.pending||root.npcUI?.flow?.uncertain||root.npcUI?.busy||root.inventoryTransferUI?.locked?.())}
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
  const c=this.context(),id=active.request_id,token={id};this.closeFlight=token;this.hidden.add(id);this.message='服务窗口已隐藏；未决查询仍等待回复。';this.paint();
  try{await this.v.live.post('/api/pets/revive/close',{epoch:c.epoch,request_id:id})}
  catch(error){if(this.unchanged(c)){if(error.serverRejected){this.hidden.delete(id);this.message=error.message}else await this.unknown(c)}}
  finally{if(this.closeFlight===token){this.closeFlight=null;this.paint()}}
 }
 event(e){
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.world||e.epoch!==this.v.live.epoch)return;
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
  this.$('status').textContent=this.message;
  root.petUI?.paint?.();
 }
}
root.PetReviveUI=PetReviveUI;
})(window);
