/* First-grant preview and journal projection. Never projects rewards into world. */
(function(root){
'use strict';
const PROFILE='starter383-first-grant-v1';
const copy=x=>JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const integer=(x,min=0,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).sort().join(',')===keys.split(',').sort().join(',');
const id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
function candidate(c){return exact(c,'epoch,profile,npc_key,expected_resource,revision,baseline_digest')&&integer(c.epoch,1)&&c.profile===PROFILE&&typeof c.npc_key==='string'&&/^5:(?:[0-9]|[1-5][0-9]|6[0-3])$/.test(c.npc_key)&&c.expected_resource===383&&integer(c.revision,1)&&typeof c.baseline_digest==='string'&&/^[a-f0-9]{64}$/.test(c.baseline_digest)}
const uniqueChoice=d=>Array.isArray(d?.options)&&d.options.every(object)&&d.options.filter(o=>o.id===2).length===1;
function receipt(r,revision){
 return object(r)&&r.profile===PROFILE&&id(r.request_id)&&integer(r.original_epoch,1)&&integer(r.operation_revision,1)&&integer(r.journal_revision,r.operation_revision,revision)
  &&typeof r.blocks_actions==='boolean'&&typeof r.prevents_profile_repeat==='boolean'&&typeof r.storage_fault==='boolean'
  &&['prepared','may_have_sent','not_sent'].includes(r.delivery?.state)&&r.persistence?.state==='unverified'
  &&object(r.postcondition)&&['destination_entry','reentry'].every(stage=>{
   const p=r.postcondition[stage];return p===null||object(p)&&p.stage===stage&&['visible_targets_match','mismatch','incomplete'].includes(p.state)&&Array.isArray(p.differences)&&Array.isArray(p.checks)&&p.revive==='unknown'&&p.persistence==='unverified';
  });
}
function summary(s){return exact(s,'profile,available,reason,candidate,operations,storage_fault,revision')&&s.profile===PROFILE&&typeof s.available==='boolean'&&typeof s.storage_fault==='boolean'&&integer(s.revision)&&
 (s.reason===null||typeof s.reason==='string'&&/^[a-z][a-z0-9_]{0,79}$/.test(s.reason))&&(s.candidate===null||candidate(s.candidate))&&(!s.available||s.candidate!==null)&&
 Array.isArray(s.operations)&&s.operations.length<=256&&s.operations.every(r=>receipt(r,s.revision))&&new Set(s.operations.map(r=>r.request_id)).size===s.operations.length}
const empty=()=>({profile:PROFILE,available:false,reason:null,candidate:null,operations:[],storage_fault:false,revision:0});
const DETAILS='仅在当前所选角色符合首次领取条件时开放；重复领取尚未接入。\n原奖励包含复合物品、六只口袋宠物、称号，以及传送和复活点变化；这些是脚本目标，并非实际到账证明。\n口袋宠物需另行复活后再核对召唤条件。本次不会自动复活或召唤。\n确认后至多提交一次；结果不明只同步，不自动重发。可见后态、复活点和存档分别核验。';
class StarterRewardUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('starter-reward-'+id);this.serial=0;this.flight=null;this.refreshFlight=null;this.boundEpoch=null;this.clear();
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();this.$('refresh').onclick=()=>this.refresh();
 }
 clear(){
  const unresolved=!!(this.flight||this.unknown||this.invalid||this.state?.storage_fault||this.state?.operations.some(r=>r.blocks_actions||r.storage_fault));
  this.serial++;this.world=null;this.dialog=null;this.draft=null;this.state=empty();this.invalid=false;this.message='等待当前连接的新手奖励状态。';
  // Disconnect/attach may retain the epoch. An unresolved HTTP request remains locked.
  this.unknown=unresolved;this.paint();
 }
 sync(s){
  if(s.epoch!==this.v.live.epoch)return;
  const same=this.boundEpoch===s.epoch,hasSummary=Object.prototype.hasOwnProperty.call(s,'starter_reward');
  const unresolved=!!(this.flight||this.unknown||this.invalid||this.state.storage_fault||this.state.operations.some(r=>r.blocks_actions||r.storage_fault));
  this.serial++;this.boundEpoch=s.epoch;
  if(!same){this.flight=null;this.refreshFlight=null;this.unknown=false;this.state=empty();this.invalid=false}
  this.world=s.world;this.dialog=copy(s.npc_session?.dialog||null);this.draft=null;
  if(!hasSummary){
   // Old gateways have no reward capability. Do not block unrelated gameplay,
   // but an absent field cannot resolve an already uncertain submission.
   this.state={...(same?this.state:empty()),available:false,candidate:null};this.unknown=unresolved;
   this.message=unresolved?'当前连接未提供奖励状态，先前结果仍待核；不会重发。':'当前网关未提供首次奖励功能。';this.paint();return;
  }
  this.apply(s.starter_reward);this.paint();
 }
 apply(s){
  if(!summary(s)){this.invalid=true;this.draft=null;this.message='奖励状态无法确认，请同步当前连接。';return}
  // Equal journal revisions can carry a different menu/candidate. Do not drop them.
  if(s.revision<this.state.revision)return;
  this.invalid=false;this.state=copy(s);
  if(this.flight){if(s.operations.some(r=>r.request_id===this.flight.id))this.unknown=false}
  else this.unknown=false;
  this.validateDraft();this.message=s.storage_fault?'奖励记录存储异常，结果待核。':s.available?'可从新手 NPC 菜单预览首次奖励。':s.operations.length?'奖励记录已同步；请查看下方分项结果。':'当前没有可领取的首次奖励。';
 }
 get busy(){return !!(this.flight||this.draft||this.unknown||this.invalid||this.state.storage_fault||this.state.operations.some(r=>r.blocks_actions||r.storage_fault))}
 externalBusy(){const w=this.world;return !!((root.growthUI?.busy||root.skillAllocationUI?.busy||(root.selfEvasionUI?.busy||root.petHealUI?.busy||root.fireballUI?.busy||root.monsterStunUI?.busy)||root.skillLearningUI?.busy||root.questActionUI?.busy)||(root.equipmentUI?.busy||root.petEquipmentUI?.busy)||root.shopSaleUI?.busy||root.npcUI?.flow?.pending||root.npcUI?.flow?.uncertain||root.gameplay?.busy||root.petUI?.busy||root.petReviveUI?.busy||root.petSynthesisUI?.busy||root.shopUI?.flow?.pending||root.shopUI?.flow?.uncertain||root.shopUI?.openFlight||root.shopUI?.buyFlight||root.shopUI?.buyUncertain||root.inventoryTransferUI?.localBusy?.()||w?.skill_operation?.status==='pending'||w?.shop_operation?.status==='pending'||['pending','conflict','unconfirmed'].includes(w?.inventory_operation?.status)||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length)}
 matches(d){
  const c=this.state.candidate,n=this.world?.entities?.[c?.npc_key];
  return !!(this.v.live.ready&&this.world&&!this.invalid&&this.state.available&&!this.state.storage_fault&&candidate(c)&&c.epoch===this.v.live.epoch&&
   object(d)&&d===this.dialog&&integer(d.npc,0,63)&&c.npc_key===`5:${d.npc}`&&d.resource===383&&d.revision===c.revision&&uniqueChoice(d)&&
   n?.kind===5&&n.key===c.npc_key&&n.id===d.npc&&n.resource===383);
 }
 sameDialog(d){return !!d&&!!this.dialog&&d.npc===this.dialog.npc&&d.resource===this.dialog.resource&&d.revision===this.dialog.revision&&uniqueChoice(d)}
 canPreview(d){return !this.busy&&!this.externalBusy()&&this.sameDialog(d)&&this.matches(this.dialog)&&!this.state.operations.some(r=>r.prevents_profile_repeat)}
 preview(d){
  if(!this.canPreview(d))return false;
  this.draft={candidate:copy(this.state.candidate),stream:this.v.live.generation,serial:this.serial};this.message='请核对复合奖励影响，再确认领取。';this.paint();return true;
 }
 validateDraft(){
  if(this.draft&&(!this.matches(this.dialog)||this.draft.stream!==this.v.live.generation||this.draft.serial!==this.serial||JSON.stringify(this.draft.candidate)!==JSON.stringify(this.state.candidate)||this.state.operations.some(r=>r.blocks_actions||r.prevents_profile_repeat))){this.draft=null;this.message='菜单或奖励条件已变化，预览已取消；未提交领取。'}
 }
 cancel(){this.draft=null;this.message=this.flight||this.unknown?'已隐藏本地预览；先前提交仍等待状态核对。':'已取消本地预览；未提交领取。';this.paint()}
 async confirm(){
  this.validateDraft();if(!this.draft||this.flight||this.unknown||this.invalid||this.externalBusy())return;
  const token={id:crypto.randomUUID(),epoch:this.v.live.epoch,stream:this.v.live.generation};
  const body={...copy(this.draft.candidate),request_id:token.id};this.flight=token;this.draft=null;this.unknown=true;
  this.message='正在提交一次首次奖励意图；实际结果等待服务器状态核对。';this.paint();
  try{await this.v.live.post('/api/npc/starter-reward',body)}catch{/* HTTP is not a journal or a reward receipt. */}
  finally{
   if(this.flight===token){
    this.flight=null;
    // Current SSE receipt wins over every HTTP outcome. Without one, GET only.
    if(this.v.live.epoch===token.epoch&&!this.state.operations.some(r=>r.request_id===token.id)){
     this.unknown=true;this.message='提交结果待核，正在同步；不会自动重发。';await this.refresh();
    }
    this.paint();
   }
  }
 }
 async refresh(){
  if(this.refreshFlight)return;
  const token={epoch:this.v.live.epoch,stream:this.v.live.generation,serial:this.serial};this.refreshFlight=token;this.paint();
  try{await this.v.live.refresh()}catch{
   if(token.epoch===this.v.live.epoch&&token.stream===this.v.live.generation&&token.serial===this.serial){this.unknown=true;this.message='同步未完成，请使用“同步当前连接”核对；不会重发领取。'}
  }finally{if(this.refreshFlight===token)this.refreshFlight=null;this.paint()}
 }
 event(e){
  if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.stream!==undefined&&e.stream!==this.v.live.generation)return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state);return}
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(e.type==='starter_reward')this.apply(e.state);
  if(e.type==='npc_session'){this.dialog=copy(e.state?.dialog||null);this.validateDraft()}
  this.paint();
 }
 paint(){
  this.validateDraft();this.$('preview').hidden=!this.draft;this.$('details').textContent=DETAILS;
  this.$('confirm').disabled=!this.draft||!!this.flight||this.unknown||this.invalid||this.externalBusy();this.$('cancel').disabled=!this.draft;
  this.$('refresh').disabled=!!this.refreshFlight;this.$('status').textContent=this.flight&&!this.invalid&&!this.state.storage_fault?'首次奖励请求仍在处理中；等待状态核对，不会重复提交。':this.message;
  const rows=this.state.operations.map(r=>{
   const el=document.createElement('p'),p=r.postcondition.reentry||r.postcondition.destination_entry;
   const delivery={prepared:'意图已登记，发送边界待核',may_have_sent:'可能已发送，不代表奖励成功',not_sent:'记录为未发送'}[r.delivery.state];
   const result=p?.state==='visible_targets_match'?'可见目标匹配':p?.state==='mismatch'?'可见目标存在差异':'结果待核';
   const phase=p?.stage==='reentry'?'重登后态':p?'目的入图后态':'尚无完整后态';
   const differences=p?.differences?.map(d=>typeof d?.path==='string'?d.path:'未标识字段').join('、');
   if(r.postcondition.destination_entry?.state==='visible_targets_match'&&p?.stage==='reentry'&&
      p.state==='mismatch'&&!r.blocks_actions&&r.prevents_profile_repeat){
    el.textContent='首次到达时奖励清单已匹配。重登时有变化，背包、装备和宠物合计可核对。不会重复领取。存档和复活点需另行核实。';
    el.title=differences||'';return el;
   }
   el.textContent=`${r.original_epoch===this.v.live.epoch?'当前':'历史'}记录 ${r.request_id} · ${delivery}。${phase}：${result}${differences?'（'+differences+'）':''}。存档未核；复活点未知。口袋宠物需另行复活。`;return el;
  });this.$('history').replaceChildren(...rows);
 }
}
root.StarterRewardUI=StarterRewardUI;
})(window);
