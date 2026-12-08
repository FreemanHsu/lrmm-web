/* Read-only server synthesis queries. Never executes synthesis or changes assets. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const equal=(a,b)=>{if(a===b)return true;if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]));if(!object(a)||!object(b))return false;const keys=Object.keys(a);return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]))};
const empty=()=>({service:null,pending:null,result:null,uncertain:false,revision:0});
const serviceKeys=['service','npc','resource','mode','tax_ratio_raw','request_id','revision'];
function validService(s){return object(s)&&Object.keys(s).length===serviceKeys.length&&serviceKeys.every(k=>Object.hasOwn(s,k))&&s.service==='pet_synthesis'&&uint(s.npc,63)&&uint(s.resource,65535)&&s.resource>0&&s.mode===1&&uint(s.tax_ratio_raw,255)&&id(s.request_id)&&uint(s.revision)&&s.revision>0}
function validResult(r){return object(r)&&id(r.request_id)&&uint(r.main_slot,19)&&uint(r.sub_slot,19)&&r.main_slot!==r.sub_slot&&['main_generation','sub_generation','service_revision'].every(k=>uint(r[k])&&r[k]>0)&&['effective_rate','skill_level','base_rate','min_loss','loss_span'].every(k=>uint(r[k],255))}
function validFlow(f){return object(f)&&typeof f.uncertain==='boolean'&&uint(f.revision)&&(f.service===null||validService(f.service))&&(f.result===null||validResult(f.result))&&(f.pending===null||object(f.pending)&&['open','query'].includes(f.pending.kind)&&f.pending.status==='pending'&&typeof f.pending.closed==='boolean'&&id(f.pending.request_id)&&uint(f.pending.npc,63)&&uint(f.pending.resource,65535)&&f.pending.mode===1)}
class PetSynthesisUI {
 constructor(view){
  this.v=view;this.$=name=>document.getElementById('pet-synthesis-'+name);this.serial=0;this.version=0;this.flight=null;this.closeFlight=null;this.hidden=new Set();this.invalidResults=new Set();this.clear();
  this.$('list').onchange=e=>{const n=this.world?.entities?.[e.target.value];this.selected=this.supported(n)?{key:n.key,resource:n.resource}:null;this.paint()};
  this.$('open').onclick=()=>this.open();this.$('close').onclick=()=>this.close();
  this.$('main').onchange=()=>this.choose('main');this.$('sub').onchange=()=>this.choose('sub');
  this.$('query').onclick=()=>this.query();this.$('cancel').onclick=()=>this.cancel();
 }
 clear(){this.serial++;this.version++;this.flight=null;this.closeFlight=null;this.world=null;this.capabilities={};this.selected=null;this.choices={};this.queryBinding=null;this.resultBinding=null;this.flow=empty();this.intent=null;this.localUnknown=false;this.message='等待入图后查询合成服务。';this.paint()}
 context(){return {serial:this.serial,version:this.version,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world}
 unchanged(c){return this.current(c)&&c.version===this.version}
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  if(this.boundEpoch!==state.epoch){this.flight=null;this.closeFlight=null;this.hidden.clear();this.invalidResults.clear()}
  this.boundEpoch=state.epoch;this.serial++;this.version++;this.world=state.world;this.capabilities=state.pet_synthesis_capabilities||{};this.selected=null;this.choices={};this.queryBinding=null;this.resultBinding=null;this.intent=null;this.localUnknown=false;this.flow=empty();
  this.apply(state.pet_synthesis_service||empty());this.paint();
 }
 supported(n){const cap=this.capabilities[n?.resource];return !!(cap?.open&&cap.query&&cap.read_only&&cap.map===this.world?.map&&n?.kind===5&&uint(n.id,63)&&n.key===`5:${n.id}`)}
 matches(s){const n=this.world?.entities?.[`5:${s?.npc}`];return !!s&&this.supported(n)&&n.resource===s.resource}
 get busy(){return !!(this.flight||this.closeFlight||this.intent||this.flow.pending||this.flow.uncertain||this.localUnknown)}
 externalBusy(){
  const w=this.world,shop=root.shopUI,npc=root.npcUI;
  return !!(['growthUI','skillAllocationUI','selfEvasionUI','skillLearningUI','questActionUI','equipmentUI','shopSaleUI','storageUI','starterRewardUI','petUI','petReviveUI','petReviveScrollUI','gameplay'].some(k=>root[k]?.busy)||root.inventoryTransferUI?.localBusy?.()||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length||['inventory_operation','shop_operation','pet_operation','skill_operation'].some(k=>!w?.[k]?.prior_session&&['pending','conflict','unconfirmed'].includes(w?.[k]?.status))||shop?.openFlight||shop?.closeFlight||shop?.intent||shop?.uncertain||shop?.flow?.pending||shop?.flow?.uncertain||shop?.purchaseLocked?.()||shop?.choice||npc?.busy||npc?.flow?.pending||npc?.flow?.uncertain);
 }
 serviceReady(){const s=this.flow.service;return !!(this.v.live.ready&&s&&!this.flow.uncertain&&!this.hidden.has(s.request_id)&&this.matches(s))}
 source(slot){const p=this.world?.pets?.[`1:${slot}`];return p&&p.storage===1&&p.slot===slot&&uint(slot,19)&&p.variant===0&&p.stats_current===true&&p.provenance==='packet'&&p.projection_revision===0&&p.equipment_slots===0&&['equipment_items','equipment_durations'].every(k=>Array.isArray(p[k])&&p[k].length===3&&p[k].every(x=>x===0))&&uint(p.generation)&&p.generation>0&&Array.isArray(p.stats)&&p.stats.length===14&&p.stats.every(x=>uint(x,65535))&&typeof p.origin?.record_hex==='string'&&/^[0-9a-f]{240}$/i.test(p.origin.record_hex)?p:null}
 gate(){if(!this.v.live.ready||!this.world||this.world.pets_snapshot_complete!==true)return '等待完整入图与宠物同步。';if(!this.serviceReady())return '服务已关闭或变化，请重新打开。';if(!object(this.world.inventory?.equipment)||Object.keys(this.world.inventory.equipment).length)return '当前只开放角色与两宠均无装备的查询。';if(this.busy||this.externalBusy())return '请等待当前操作结束或同步未确认结果。';return ''}
 invalidateSelection(){this.choices={};if(this.flow.result)this.invalidResults.add(this.flow.result.request_id);this.resultBinding=null}
 selectionValid(c){return !!c&&this.current(c)&&this.serviceReady()&&equal(c.service,this.flow.service)&&equal(c.source,this.source(c.source.slot))}
 choose(which){
  if(this.gate())return;
  const value=this.$(which).value,p=/^(?:[0-9]|1[0-9])$/.test(value)?this.source(Number(value)):null;
  if(this.flow.result)this.invalidResults.add(this.flow.result.request_id);this.resultBinding=null;
  delete this.choices[which];
  const other=which==='main'?'sub':'main';
  if(p&&p.slot!==this.choices[other]?.source.slot)this.choices[which]={...this.context(),source:copy(p),service:copy(this.flow.service)};
  this.message='请选择不同的主宠与副宠，再查询服务器结果。';this.paint();
 }
 cancel(){if(this.busy)return;this.invalidateSelection();this.message='已取消选择，未发送查询请求。';this.paint()}
 apply(flow){
  if(!validFlow(flow)){this.flow={...empty(),uncertain:true};this.localUnknown=true;this.invalidateSelection();this.message='服务状态无法确认，请同步当前连接。';return}
  if(flow.revision<this.flow.revision)return;
  const old=this.flow.service;
  if(!equal(old,flow.service))this.invalidateSelection();
  this.flow=copy(flow);
  if(flow.pending?.closed){this.hidden.add(flow.pending.request_id);if(flow.service)this.hidden.add(flow.service.request_id)}
  this.intent=null;this.localUnknown=false;
  if(flow.result&&!this.invalidResults.has(flow.result.request_id)&&this.resultMatches(flow.result)){
   const r=flow.result;if(this.resultBinding?.request_id!==r.request_id)this.resultBinding={request_id:r.request_id,main:copy(this.source(r.main_slot)),sub:copy(this.source(r.sub_slot)),service:copy(flow.service)};
  }else this.resultBinding=null;
  this.message=flow.uncertain?'查询结果未明，请等待同步；不会自动重发。':flow.pending?'正在等待服务器查询回复；关闭窗口不会撤回请求。':flow.service?'已收到合成服务状态。':'请选择附近的合成服务。';
 }
 resultMatches(r){return this.serviceReady()&&r.service_revision===this.flow.service.revision&&this.source(r.main_slot)?.generation===r.main_generation&&this.source(r.sub_slot)?.generation===r.sub_generation}
 resultText(){
  const r=this.flow.result,b=this.resultBinding;
  if(!r||!b||this.invalidResults.has(r.request_id)||!this.resultMatches(r)||!equal(b.service,this.flow.service)||!equal(b.main,this.source(r.main_slot))||!equal(b.sub,this.source(r.sub_slot)))return '';
  let text=r.effective_rate===0?'当前组合无法合成（0%）。请检查宠物与配方条件。':r.effective_rate===255?'未满足配方门槛。':r.effective_rate<=100?`服务器显示成功率：${r.effective_rate}%。`:'暂无法解释此查询结果，请重新同步。';
  text+=` 合成技巧等级：${r.skill_level}。`;if(r.base_rate<=100)text+=` 基础成功率：${r.base_rate}%。`;
  text+=r.loss_span>0?` 失败扣级范围：${r.min_loss}–${r.min_loss+r.loss_span-1} 级；不是下一次随机结果。`:' 当前未提供可显示的失败扣级范围。';
  return text;
 }
 async refreshUnknown(c){if(!this.unchanged(c))return;this.localUnknown=true;this.message='查询结果未明，正在同步当前状态；不会自动重发。';this.paint();try{await this.v.live.refresh()}catch{if(this.unchanged(c)){this.message='同步未完成，请使用“同步当前连接”核对。';this.paint()}}}
 async send(kind,body){
  const c=this.context(),token={...body,kind};let refreshed=false;this.flight=token;this.intent=token;this.message='正在等待服务器查询。';this.paint();
  try{await this.v.live.post('/api/pets/synthesis/'+kind,body);if(this.unchanged(c)){refreshed=true;await this.refreshUnknown(c)}}
  catch(error){if(this.unchanged(c)){if(error.serverRejected){this.intent=null;this.message='网关未提交查询：'+error.message}else{refreshed=true;await this.refreshUnknown(c)}}}
  finally{if(this.flight===token){this.flight=null;if(!refreshed&&!this.current(c)&&this.v.live.epoch===c.epoch){this.localUnknown=true;try{await this.v.live.refresh()}catch{}}this.paint()}}
 }
 async open(){
  if(!this.v.live.ready||!this.world||this.busy||this.externalBusy())return;
  const n=this.world.entities[this.selected?.key];if(!this.supported(n)||n.resource!==this.selected.resource)return;
  this.invalidateSelection();return this.send('open',{epoch:this.v.live.epoch,request_id:crypto.randomUUID(),npc_key:n.key,expected_resource:n.resource});
 }
 async query(){
  this.paint();const a=this.choices.main,b=this.choices.sub;
  if(this.gate()||!this.selectionValid(a)||!this.selectionValid(b)||a.source.slot===b.source.slot)return;
  const body={epoch:this.v.live.epoch,request_id:crypto.randomUUID(),expected_service:copy(this.flow.service),main_slot:a.source.slot,sub_slot:b.source.slot,expected_main:copy(a.source),expected_sub:copy(b.source)};
  if(this.flow.result)this.invalidResults.add(this.flow.result.request_id);this.resultBinding=null;this.queryBinding=copy(body);return this.send('query',body);
 }
 async close(){
  const active=this.intent||this.flow.pending||this.flow.service;
  if(!this.v.live.ready||!active||this.closeFlight||this.hidden.has(active.request_id))return;
  const c=this.context(),token={request_id:active.request_id},service=this.flow.service;
  this.closeFlight=token;this.hidden.add(token.request_id);if(service)this.hidden.add(service.request_id);this.invalidateSelection();this.message='窗口已关闭；已发送查询仍须等待回复。';this.paint();
  try{await this.v.live.post('/api/pets/synthesis/close',{epoch:c.epoch,request_id:token.request_id});if(this.unchanged(c))await this.refreshUnknown(c)}
  catch(error){if(this.unchanged(c))await this.refreshUnknown(c)}
  finally{if(this.closeFlight===token){this.closeFlight=null;this.paint()}}
 }
 event(e){
  if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  // LiveConnection hydrates snapshots while ready=false, then emits a local
  // ready event without an epoch. Recheck only this bound snapshot after it.
  if(e.type==='ready'){if(this.world&&this.boundEpoch===this.v.live.epoch&&this.v.live.ready){this.apply(this.flow);this.paint()}return}
  if(!this.world||e.epoch!==this.v.live.epoch)return;
  if(e.type==='pet_synthesis_service'){
   if(validFlow(e.state)&&e.state.revision<this.flow.revision)return;
   this.version++;this.apply(e.state);
  }
  this.paint();
 }
 paint(){
  const option=(value,text,disabled=false)=>{const node=document.createElement('option');node.value=value;node.textContent=text;node.disabled=disabled;return node};
  const npcs=Object.values(this.world?.entities||{}).filter(n=>this.supported(n)).sort((a,b)=>a.id-b.id);
  const selected=this.world?.entities?.[this.selected?.key];
  if(this.selected&&(!this.supported(selected)||selected.resource!==this.selected.resource))this.selected=null;
  this.$('list').replaceChildren(option('','请选择合成服务…'),...npcs.map(n=>option(n.key,`${this.capabilities[n.resource].name} · (${n.cell})`)));
  this.$('list').value=this.selected?.key||'';this.$('list').disabled=!this.v.live.ready||this.busy||this.externalBusy();
  this.$('open').disabled=this.$('list').disabled||!this.selected;
  const active=this.intent||this.flow.pending||this.flow.service;
  this.$('close').disabled=!this.v.live.ready||!active||!!this.closeFlight||this.hidden.has(active.request_id);
  this.$('window').hidden=!this.serviceReady();
  this.$('tax').textContent=this.serviceReady()?`服务费率：${this.flow.service.tax_ratio_raw}%。本次查询不收取费用。`:'';
  if(this.queryBinding&&(!equal(this.queryBinding.expected_main,this.source(this.queryBinding.main_slot))||!equal(this.queryBinding.expected_sub,this.source(this.queryBinding.sub_slot)))){this.invalidResults.add(this.queryBinding.request_id);this.queryBinding=null}
  if(Object.values(this.choices).some(c=>!this.selectionValid(c))){this.invalidateSelection();this.message='宠物或服务已变化，请重新选择。'}
  if(this.resultBinding&&!this.resultText()){this.invalidResults.add(this.resultBinding.request_id);this.resultBinding=null;this.message='宠物或服务已变化，旧查询结果已失效。'}
  const gate=this.gate();
  for(const which of ['main','sub']){
   const other=which==='main'?'sub':'main',rows=[];
   for(let slot=0;slot<20;slot++){const p=this.source(slot);if(p)rows.push(option(String(slot),`槽 ${slot} · ${p.name||'宠物 #'+p.resource} · 等级 ${p.level??'?'}`,slot===this.choices[other]?.source.slot))}
   this.$(which).replaceChildren(option('',which==='main'?'请选择主宠…':'请选择副宠…'),...rows);this.$(which).value=this.choices[which]?String(this.choices[which].source.slot):'';this.$(which).disabled=!!gate;
  }
  const a=this.choices.main?.source,b=this.choices.sub?.source;
  this.$('preview').textContent=a&&b?`主宠槽 ${a.slot} → 副宠槽 ${b.slot}。${uint(a.sex,255)&&a.sex===b.sex?'两宠性别相同；无同性合成效果时不满足普通性别条件，仍可查询服务器。':''}`:'请选择两只不同、存活且无装备的口袋宠物；如未显示，请先同步宠物后重新选择。主副方向会影响查询。';
  this.$('query').disabled=!!gate||!a||!b;this.$('cancel').disabled=this.busy||(!a&&!b);
  this.$('result').textContent=this.resultText();this.$('status').textContent=[this.message,gate].filter(Boolean).join(' ');
 }
}
root.PetSynthesisUI=PetSynthesisUI;
})(window);
