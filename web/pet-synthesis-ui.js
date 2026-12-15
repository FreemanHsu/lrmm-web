/* Server-authoritative synthesis queries and explicit execution. Never mutates assets. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const equal=(a,b)=>{if(a===b)return true;if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]));if(!object(a)||!object(b))return false;const keys=Object.keys(a);return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]))};
const empty=()=>({service:null,pending:null,result:null,candidate:null,uncertain:false,revision:0});
const chooseService='请选择附近的合成服务。';
const assistantMaps=new Map([[16,'057'],[17,'057'],[28,'057'],[19,'060'],[21,'067']]);
function failureDetail(op){
 const e=op.evidence,effects=e?.source_effects;
 if(e?.status!=='confirmed'||e.gold_observed!==true||e.result?.outcome!=='random_failure'||
    e.new_pet!==null||!Array.isArray(effects)||effects.length!==2||
    ![op.main_slot,op.sub_slot].every((slot,i)=>effects[i]?.slot===slot&&effects[i].kind==='removed')){
  return '宠物可能降级、死亡或消失，请查看当前宠物。';
 }
 return `本次主宠（口袋 ${op.main_slot}）与副宠（口袋 ${op.sub_slot}）均已消失，未获得新宠。`;
}
const operationKeys=['kind','request_id','epoch','main_slot','sub_slot','fee','gold_before'];
const lockedStatus=s=>['pending','conflict','unconfirmed'].includes(s);
const serviceKeys=['service','npc','resource','mode','tax_ratio_raw','request_id','revision'];
function validService(s){return object(s)&&Object.keys(s).length===serviceKeys.length&&serviceKeys.every(k=>Object.hasOwn(s,k))&&s.service==='pet_synthesis'&&uint(s.npc,63)&&uint(s.resource,65535)&&s.resource>0&&s.mode===1&&uint(s.tax_ratio_raw,255)&&id(s.request_id)&&uint(s.revision)&&s.revision>0}
function validResult(r){return object(r)&&id(r.request_id)&&uint(r.main_slot,19)&&uint(r.sub_slot,19)&&r.main_slot!==r.sub_slot&&['main_generation','sub_generation','service_revision'].every(k=>uint(r[k])&&r[k]>0)&&['effective_rate','skill_level','base_rate','min_loss','loss_span'].every(k=>uint(r[k],255))}
function validFlow(f){return object(f)&&typeof f.uncertain==='boolean'&&uint(f.revision)&&(f.service===null||validService(f.service))&&(f.result===null||validResult(f.result))&&(f.pending===null||object(f.pending)&&['open','query'].includes(f.pending.kind)&&f.pending.status==='pending'&&typeof f.pending.closed==='boolean'&&id(f.pending.request_id)&&uint(f.pending.npc,63)&&uint(f.pending.resource,65535)&&f.pending.mode===1)}
class PetSynthesisUI {
 constructor(view){
  this.v=view;this.$=name=>document.getElementById('pet-synthesis-'+name);this.serial=0;this.version=0;this.flight=null;this.closeFlight=null;this.hidden=new Set();this.invalidResults=new Set();this.executionRequest=null;this.executionFlight=null;this.operation=null;this.previousOperation=null;this.finished=new Map();this.clear();
  this.$('list').onchange=e=>{
   const n=this.world?.entities?.[e.target.value];
   this.selected=this.supported(n)&&this.boundEpoch===this.v.live.epoch&&this.v.live.ready?
    {...this.context(),key:n.key,resource:n.resource,instance:n.entry_generation??n,map:this.world.map}:null;
   this.paint();
  };
  this.$('open').onclick=()=>this.open();this.$('close').onclick=()=>this.close();
  this.$('main').onchange=()=>this.choose('main');this.$('sub').onchange=()=>this.choose('sub');
  this.$('reverse').onclick=()=>this.reverse();
  this.$('query').onclick=()=>this.query();this.$('cancel').onclick=()=>this.cancel();
  this.$('execute').onclick=()=>this.previewExecution();this.$('confirm').onclick=()=>this.confirm();this.$('cancel-execution').onclick=()=>this.cancelExecution();
 }
 clear(){this.executionChoice=null;this.executionFlight=null;this.executionNote='';this.serial++;this.version++;this.flight=null;this.closeFlight=null;this.world=null;this.capabilities={};this.selected=null;this.choices={};this.queryBinding=null;this.resultBinding=null;this.flow=empty();this.intent=null;this.localUnknown=false;this.message='等待入图后查询合成服务。';this.paint()}
 context(){return {serial:this.serial,version:this.version,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world}
 unchanged(c){return this.current(c)&&c.version===this.version}
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  if(this.boundEpoch!==state.epoch){this.flight=null;this.closeFlight=null;this.hidden.clear();this.invalidResults.clear();this.executionRequest=null;this.executionFlight=null;this.operation=null;this.previousOperation=null;this.finished.clear()}
  this.executionChoice=null;this.executionNote='';this.boundEpoch=state.epoch;this.serial++;this.version++;this.world=state.world;this.capabilities=state.pet_synthesis_capabilities||{};this.selected=null;this.choices={};this.queryBinding=null;this.resultBinding=null;this.intent=null;this.localUnknown=false;this.flow=empty();
  this.syncOperations(state);this.apply(state.pet_synthesis_service||empty());this.paint();
 }
 supported(n){
  const cap=this.capabilities[n?.resource];
  return cap?.open===true&&cap.query===true&&(cap.read_only===true||cap.execute===true&&cap.read_only===false)&&
   n?.kind===5&&uint(n.resource,65535)&&n.resource>0&&uint(n.id,63)&&n.key===`5:${n.id}`&&
   this.world?.entities?.[n.key]===n&&typeof cap.map==='string'&&/^\d{3}$/.test(cap.map)&&cap.map===this.world.map&&
   (n.entry_generation===undefined||uint(n.entry_generation)&&n.entry_generation>0);
 }
 selectedNPC(){
  const s=this.selected,n=this.world?.entities?.[s?.key];
  return s&&this.current(s)&&this.v.live.ready&&this.supported(n)&&n.resource===s.resource&&
   (n.entry_generation??n)===s.instance&&this.world.map===s.map?n:null;
 }
 matches(s){const n=this.world?.entities?.[`5:${s?.npc}`];return !!s&&this.supported(n)&&n.resource===s.resource}
 get busy(){return !!(this.flight||this.closeFlight||this.intent||this.flow.pending||this.flow.uncertain||this.localUnknown||this.executionBusy())}
 externalBusy(){
  const w=this.world,shop=root.shopUI,npc=root.npcUI;
  return !!(['growthUI','skillAllocationUI','selfEvasionUI','petHealUI','fireballUI','monsterStunUI','skillLearningUI','questActionUI','equipmentUI','shopSaleUI','storageUI','starterRewardUI','petUI','petReviveUI','petReviveScrollUI','gameplay'].some(k=>root[k]?.busy)||root.inventoryTransferUI?.localBusy?.()||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length||['inventory_operation','shop_operation','pet_operation','skill_operation'].some(k=>!w?.[k]?.prior_session&&['pending','conflict','unconfirmed'].includes(w?.[k]?.status))||shop?.openFlight||shop?.closeFlight||shop?.intent||shop?.uncertain||shop?.flow?.pending||shop?.flow?.uncertain||shop?.purchaseLocked?.()||shop?.choice||npc?.busy||npc?.flow?.pending||npc?.flow?.uncertain);
 }
 serviceReady(){const s=this.flow.service;return !!(this.v.live.ready&&s&&!this.flow.uncertain&&!this.hidden.has(s.request_id)&&this.matches(s))}
 source(slot){const p=this.world?.pets?.[`1:${slot}`];return p&&p.storage===1&&p.slot===slot&&uint(slot,19)&&p.variant===0&&p.stats_current===true&&p.provenance==='packet'&&p.projection_revision===0&&uint(p.equipment_slots,3)&&['equipment_items','equipment_durations'].every(k=>Array.isArray(p[k])&&p[k].length===3&&p[k].every(x=>x===0))&&uint(p.generation)&&p.generation>0&&Array.isArray(p.stats)&&p.stats.length===14&&p.stats.every(x=>uint(x,65535))&&typeof p.origin?.record_hex==='string'&&/^[0-9a-f]{240}$/i.test(p.origin.record_hex)?p:null}
 gate(){if(!this.v.live.ready||!this.world||this.world.pets_snapshot_complete!==true)return '等待完整入图与宠物同步。';if(!this.serviceReady())return '服务已关闭或变化，请重新打开。';if(!object(this.world.inventory?.equipment)||Object.keys(this.world.inventory.equipment).length)return '当前只开放角色与两宠均无装备的查询。';if(this.busy||this.externalBusy())return '请等待当前操作结束或同步未确认结果。';return ''}
 invalidateSelection(){this.executionChoice=null;this.choices={};if(this.flow.result)this.invalidResults.add(this.flow.result.request_id);this.resultBinding=null}
 selectionValid(c){return !!c&&this.current(c)&&this.serviceReady()&&equal(c.service,this.flow.service)&&equal(c.source,this.source(c.source.slot))}
 choose(which){
  if(this.gate())return;
  const value=this.$(which).value,p=/^(?:[0-9]|1[0-9])$/.test(value)?this.source(Number(value)):null;
  if(this.flow.result)this.invalidResults.add(this.flow.result.request_id);this.resultBinding=null;
  this.executionChoice=null;delete this.choices[which];
  const other=which==='main'?'sub':'main';
  if(p&&p.slot!==this.choices[other]?.source.slot)this.choices[which]={...this.context(),source:copy(p),service:copy(this.flow.service)};
  this.message='请选择不同的主宠与副宠，再查询服务器结果。';this.paint();
 }
 reverse(){
  if(this.gate())return;
  const {main,sub}=this.choices;
  if(!this.selectionValid(main)||!this.selectionValid(sub)||main.source.slot===sub.source.slot){this.paint();return}
  this.invalidateSelection();this.queryBinding=null;this.executionNote='';
  this.choices={main:sub,sub:main};
  this.message='已对调主副宠，旧报价已失效。请重新查询。';this.paint();
 }
 cancel(){if(this.busy)return;this.invalidateSelection();this.message='已取消选择，未发送查询请求。';this.paint()}
 apply(flow){
  if(this.flow.recovery)return; // Only an authoritative snapshot may replace a recovery lock.
  if(!validFlow(flow)){this.flow={...empty(),uncertain:true};this.localUnknown=true;this.invalidateSelection();this.message='服务状态无法确认，请同步当前连接。';return}
  if(flow.revision<this.flow.revision)return;
  if(Object.hasOwn(flow,'recovery')){
   this.invalidateSelection();
   this.flow={...empty(),revision:flow.revision,recovery:copy(flow.recovery||{status:'unavailable'})};
   this.message='上次合成结果待核，已暂停资产操作。请查看宠物、金币和技巧，不要重复提交。';
   return;
  }
  const old=this.flow.service;
  if(!equal(old,flow.service))this.invalidateSelection();
  this.flow=copy(flow);
  if(flow.pending?.closed){this.hidden.add(flow.pending.request_id);if(flow.service)this.hidden.add(flow.service.request_id)}
  this.intent=null;this.localUnknown=false;
  if(flow.result&&!this.invalidResults.has(flow.result.request_id)&&this.resultMatches(flow.result)){
   const r=flow.result;if(this.resultBinding?.request_id!==r.request_id)this.resultBinding={request_id:r.request_id,main:copy(this.source(r.main_slot)),sub:copy(this.source(r.sub_slot)),service:copy(flow.service)};
  }else this.resultBinding=null;
  this.message=flow.uncertain?'查询结果未明，请等待同步；不会自动重发。':flow.pending?'正在等待服务器查询回复；关闭窗口不会撤回请求。':flow.service?'已收到合成服务状态。':chooseService;
 }
 resultMatches(r){return this.serviceReady()&&r.service_revision===this.flow.service.revision&&this.source(r.main_slot)?.generation===r.main_generation&&this.source(r.sub_slot)?.generation===r.sub_generation}
 resultText(){
  const r=this.flow.result,b=this.resultBinding;
  if(!r||!b||this.invalidResults.has(r.request_id)||!this.resultMatches(r)||!equal(b.service,this.flow.service)||!equal(b.main,this.source(r.main_slot))||!equal(b.sub,this.source(r.sub_slot)))return '';
  let text=r.effective_rate===0?'当前组合无法合成（0%）。请检查宠物与配方条件。':r.effective_rate===255?'未满足配方门槛。':r.effective_rate<=100?`服务器显示成功率：${r.effective_rate}%。`:'暂无法解释此查询结果，请重新同步。';
  text+=` 合成技巧等级：${r.skill_level}。`;
  const techniques=this.world?.synthesis_techniques;if(this.world?.synthesis_techniques_complete===true&&Array.isArray(techniques)&&techniques.length===10&&r.skill_level>=1&&r.skill_level<=10&&uint(techniques[r.skill_level-1],65535))text+=` 该阶技巧经验：${techniques[r.skill_level-1]}。`;
 if(r.base_rate<=100)text+=` 基础成功率：${r.base_rate}%。`;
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
  const n=this.selectedNPC();if(!n){this.paint();return}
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
  if(e.type==='pet_synthesis_operation'){this.applyOperation(e.operation)}
  if(e.type==='pet_synthesis_service'){
   if(validFlow(e.state)&&e.state.revision<this.flow.revision)return;
   this.version++;this.apply(e.state);
  }
  this.paint();
 }
 executionBusy(){return !!this.world&&!!(this.flow.recovery||this.executionFlight||this.executionRequest||lockedStatus(this.operation?.status))}
 candidate(){
  const c=this.flow.candidate,r=this.flow.result,cap=this.capabilities[this.flow.service?.resource];
  if(cap?.execute!==true||cap.read_only!==false||!this.resultText()||!object(c)||!r||r.effective_rate<1||r.effective_rate>100)return null;
  if(c.query_request_id!==r.request_id||['main_slot','sub_slot','main_generation','sub_generation'].some(k=>c[k]!==r[k])||!uint(c.fee,4294967295)||!uint(c.gold,4294967295)||typeof c.affordable!=='boolean'||typeof c.price_profile!=='string'||!c.price_profile||typeof c.profile_id!=='string'||!c.profile_id)return null;
  return c;
 }
 executionGate(){
  const gate=this.gate();if(gate)return gate;
  const w=this.world,c=this.candidate();
  if(w.skills_snapshot_complete!==true||!uint(w.player?.hp,65535)||w.player.hp===0||w.player.status===1)return '等待完整、存活的角色状态。';
  if(!c)return '当前查询没有可执行的合成组合。';
  if(!uint(w.player.gold,4294967295)||c.gold!==w.player.gold)return '金币已变化，请重新查询。';
  if(!c.affordable||c.gold<c.fee)return '当前金币不足，不能确认合成。';
  return '';
 }
 executionChoiceValid(){
  const c=this.executionChoice,r=this.flow.result;
  return !!c&&this.current(c)&&this.serviceReady()&&equal(c.service,this.flow.service)&&equal(c.query,r)&&equal(c.candidate,this.candidate())&&equal(c.main,this.source(r?.main_slot))&&equal(c.sub,this.source(r?.sub_slot))&&c.candidate.gold===this.world?.player?.gold;
 }
 previewExecution(){
  this.paint();if(this.executionGate())return;
  const r=this.flow.result;
  this.executionChoice={...this.context(),service:copy(this.flow.service),query:copy(r),candidate:copy(this.candidate()),main:copy(this.source(r.main_slot)),sub:copy(this.source(r.sub_slot))};
  this.executionNote='请核对费用与两只宠物，确认后立即提交，不能撤销。';this.paint();
 }
 cancelExecution(){if(this.executionBusy()||!this.executionChoice)return;this.executionChoice=null;this.executionNote='已取消合成预览，未发送合成请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){
  return object(op)&&op.kind==='pet_synthesis'&&id(op.request_id)&&uint(op.epoch)&&op.epoch===epoch&&uint(op.main_slot,19)&&uint(op.sub_slot,19)&&op.main_slot!==op.sub_slot&&uint(op.fee,4294967295)&&uint(op.gold_before,4294967295)&&op.fee<=op.gold_before&&['pending','confirmed','rejected','conflict','unconfirmed'].includes(op.status)&&(op.status!=='confirmed'||['success','failure'].includes(op.outcome));
 }
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true)return false;
  const prior=this.finished.get(op.request_id),old=this.operation,bound=this.executionRequest;
  if(prior)return equal(prior,op);
  if(bound&&(bound.request_id!==op.request_id||operationKeys.some(k=>bound[k]!==op[k])))return false;
  if(old?.request_id===op.request_id&&operationKeys.some(k=>old[k]!==op[k]))return false;
  if(old?.request_id!==op.request_id&&lockedStatus(old?.status))return false;
  this.operation=copy(op);this.executionChoice=null;this.executionNote='';
  if(op.status!=='pending'){this.finished.set(op.request_id,copy(op));this.executionRequest=null;if(this.executionFlight?.request_id===op.request_id)this.executionFlight=null}
  return true;
 }
 syncOperations(state){
  const rows=state.pet_synthesis_operations;
  const valid=Array.isArray(rows)&&rows.length<=256&&rows.every(r=>this.validOperation(r)&&r.prior_session!==true)&&new Set(rows.map(r=>r.request_id)).size===rows.length;
  if(valid){
   const waiting=this.executionRequest||this.operation;
   const match=rows.find(r=>r.request_id===waiting?.request_id);if(match)this.applyOperation(match);
  }
  const latest=state.pet_synthesis_operation;
  const pending=(valid?rows.find(r=>r.status==='pending'):null)||(this.validOperation(latest)&&latest.prior_session!==true&&latest.status==='pending'?latest:null);
  // A current pending receipt outranks any old terminal, including this tab's
  // terminal. Only snapshots may recover prior-session read-only history.
  if(pending){
   if(!this.executionRequest&&this.operation?.status!=='pending')this.operation=null;
   this.applyOperation(pending);
  }else if(latest?.prior_session!==true)this.applyOperation(latest);
  if(latest?.prior_session===true&&latest.epoch<this.v.live.epoch&&latest.status!=='pending'&&this.validOperation(latest,latest.epoch))this.previousOperation=copy(latest);
 }
 async confirm(){
  this.paint();if(this.executionGate()||!this.executionChoiceValid())return;
  const c=this.executionChoice,q=c.candidate,request_id=crypto.randomUUID();
  const body={epoch:c.epoch,request_id,expected_service:copy(c.service),expected_query:copy(c.query),main_slot:q.main_slot,sub_slot:q.sub_slot,expected_main:copy(c.main),expected_sub:copy(c.sub),expected_fee:q.fee,expected_gold:q.gold,expected_profile:q.profile_id};
  const token={...c,request_id};
  this.executionRequest={kind:'pet_synthesis',request_id,epoch:c.epoch,main_slot:q.main_slot,sub_slot:q.sub_slot,fee:q.fee,gold_before:q.gold};
  this.invalidResults.add(c.query.request_id);this.resultBinding=null;this.choices={};this.operation=null;this.executionFlight=token;this.executionChoice=null;this.executionNote='合成请求发送中；发送后不能撤销，请等待服务器确认。';this.paint();
  let refresh=false;
  try{await this.v.live.post('/api/pets/synthesis/execute',body);if(this.current(token)&&this.executionRequest?.request_id===request_id&&!this.operation)refresh=true}
  catch(error){
   if(this.current(token)&&this.executionRequest?.request_id===request_id&&!this.operation){
    if(error.serverRejected){this.executionRequest=null;this.executionNote='网关未提交合成：'+error.message}
    else{this.executionNote='合成结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{
   if(this.executionFlight===token){this.executionFlight=null;if(this.world&&this.v.live.epoch===token.epoch&&this.executionRequest?.request_id===request_id&&!this.current(token))refresh=true;this.paint()}
  }
  if(refresh&&this.world&&this.v.live.epoch===token.epoch&&this.executionRequest?.request_id===request_id){
   try{await this.v.live.refresh()}catch{if(this.world&&this.v.live.epoch===token.epoch&&this.executionRequest?.request_id===request_id){this.executionNote='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
  }
 }
 operationText(){
  if(!this.world)return '';
  const saved=this.flow.recovery;
  if(saved){
   if(saved.status!=='unknown'||!uint(saved.main_slot,19)||!uint(saved.sub_slot,19)||saved.main_slot===saved.sub_slot||
      !uint(saved.gold_before,4294967295)||!uint(saved.fee,saved.gold_before))return '合成记录暂时无法核对，请保留记录。';
   const now=this.world.player?.gold;
   return `主宠槽 ${saved.main_slot}，副宠槽 ${saved.sub_slot}。提交前 ${saved.gold_before} GP，报价 ${saved.fee} GP，当前 ${uint(now,4294967295)?now+' GP':'未同步'}。余额变化不能单独确认结果。`;
  }
  const op=this.operation||(!this.executionRequest?this.previousOperation:null);if(!op)return this.executionRequest?'合成已提交，等待服务器完整确认；发送后不能撤销。':'';
  let text=op.status==='pending'?'合成已提交，等待服务器完整确认；发送后不能撤销。':op.status==='confirmed'?(op.outcome==='success'?`服务器已完整确认合成成功，扣除 ${op.fee} GP；请查看当前宠物。`:`服务器已完整确认本次随机合成失败，仍扣除 ${op.fee} GP；${failureDetail(op)}`):op.status==='rejected'?'服务器拒绝本次合成；这不是随机合成失败。':op.status==='conflict'?'合成证据存在冲突，请同步并核对当前金币与宠物；不会自动重发。':'合成结果未确认，请同步并核对当前金币与宠物；不会自动重发。';
  return op.prior_session===true?`上次操作记录（主宠槽 ${op.main_slot} / 副宠槽 ${op.sub_slot}）：${text} 此记录不确认当前资产，不会补发。`:text;
 }
 paintExecution(){
  if(this.executionChoice&&!this.executionChoiceValid()){this.executionChoice=null;this.executionNote='宠物、查询、服务、费用或金币已变化，请重新预览。'}
  const candidate=this.candidate(),c=this.executionChoice,gate=this.executionGate();
  this.$('cost').textContent=candidate?`按等级和当前税计算的合成费用：${candidate.fee} GP · 当前金币：${this.world?.player?.gold??'待同步'} GP。${candidate.affordable?'':'金币不足。'}`:'当前没有可执行的合成费用；查询不消耗宠物或金币。';
  this.$('execute').disabled=!!gate;this.$('confirm').disabled=!!gate||!c;this.$('cancel-execution').disabled=!c||this.executionBusy();
  this.$('execution-preview').textContent=c?`主宠槽 ${c.main.slot}「${c.main.name||'宠物 #'+c.main.resource}」与副宠槽 ${c.sub.slot}「${c.sub.name||'宠物 #'+c.sub.resource}」。费用 ${c.candidate.fee} GP，当前金币 ${c.candidate.gold} GP。本次不使用辅助物品。成功后两只原宠被新宠替换；随机失败仍扣费，两宠可能降级、死亡或消失。若降到基础等级以下，两只素材都可能失去。结果由服务器决定，确认发送后不能撤销。`:'';
  this.$('execution-status').textContent=[this.operationText(),this.executionNote,candidate&&gate?gate:''].filter(Boolean).join(' ');
 }
 paint(){
  const option=(value,text,disabled=false)=>{const node=document.createElement('option');node.value=value;node.textContent=text;node.disabled=disabled;return node};
  const npcs=Object.values(this.world?.entities||{}).filter(n=>this.supported(n)).sort((a,b)=>a.id-b.id);
  const selected=this.selectedNPC();
  if(!selected)this.selected=null;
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
  const gate=this.flow.recovery?this.message:this.gate();
  for(const which of ['main','sub']){
   const other=which==='main'?'sub':'main',rows=[];
   for(let slot=0;slot<20;slot++){const p=this.source(slot);if(p)rows.push(option(String(slot),`槽 ${slot} · ${p.name||'宠物 #'+p.resource} · 等级 ${p.level??'?'}`,slot===this.choices[other]?.source.slot))}
   this.$(which).replaceChildren(option('',which==='main'?'请选择主宠…':'请选择副宠…'),...rows);this.$(which).value=this.choices[which]?String(this.choices[which].source.slot):'';this.$(which).disabled=!!gate;
  }
  const a=this.choices.main?.source,b=this.choices.sub?.source;
  this.$('preview').textContent=a&&b?`主宠槽 ${a.slot}（${a.level??'?'} 级）→ 副宠槽 ${b.slot}（${b.level??'?'} 级）。${uint(a.sex,255)&&a.sex===b.sex?'两宠性别相同；无同性合成效果时不满足普通性别条件，仍可查询服务器。':''}`:'请选择两只不同、存活且无装备的口袋宠物；如未显示，请先同步宠物后重新选择。主副方向会影响查询。';
  this.$('reverse').disabled=!!gate||!a||!b;
  this.$('query').disabled=!!gate||!a||!b;this.$('cancel').disabled=this.busy||(!a&&!b);
  this.$('result').textContent=this.resultText();this.paintExecution();
  const idle=this.message===chooseService&&!active&&!this.busy&&this.v.live.ready&&this.world?.pets_snapshot_complete===true;
  const guide=idle&&selected&&!this.$('open').disabled&&assistantMaps.get(selected.resource)===this.world.map;
  this.$('status').textContent=guide?
   '打开合成服务后可查询配方。复活请用「宠物复活服务」，查看合成技能请按 J。网页暂不支持改名和卖宠。':
   idle||this.flow.recovery?this.message:[this.message,gate].filter(Boolean).join(' ');
 }
}
root.PetSynthesisUI=PetSynthesisUI;
})(window);
