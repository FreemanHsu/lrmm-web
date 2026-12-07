/* Server-authoritative single learned-skill SP allocation. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(o,keys)=>object(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b),skillId=x=>int(x,31)&&x>0;
const expected=x=>exact(x,['level','allocated_sp','skill_points'])&&int(x.level,9)&&int(x.allocated_sp)&&int(x.skill_points);
const row=x=>exact(x,['skill','level','allocated_sp'])&&skillId(x.skill)&&int(x.level,9)&&int(x.allocated_sp);
const profile=x=>exact(x,['skill','max_level','thresholds'])&&skillId(x.skill)&&int(x.max_level,9)&&x.max_level>0&&Array.isArray(x.thresholds)&&x.thresholds.length===x.max_level&&x.thresholds.every((v,i,a)=>int(v)&&(!i||a[i-1]<=v));
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const labels={pending:'已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认分配。',rejected:'服务器已拒绝分配，请核对当前数值。',unconfirmed:'结果未确认，请同步当前连接；不会自动重发。',conflict:'结果存在冲突，请同步当前连接；不会自动重发。'};
const unsettled=op=>op&&['pending','unconfirmed','conflict'].includes(op.status);
const decimal=x=>typeof x==='string'&&/^(0|[1-9][0-9]*)$/.test(x)&&int(Number(x))?Number(x):null;
function predict(skill,points,before,config){
 if(!skillId(skill)||!int(points)||points===0||!expected(before)||!profile(config)||config.skill!==skill||before.level>=config.max_level||points>before.skill_points||before.allocated_sp+points>65535)return null;
 let level=before.level;
 for(let n=level+1;n<=config.max_level;n++){if(before.allocated_sp+points<config.thresholds[n-1])break;level=n}
 const spent=level===config.max_level?config.thresholds.at(-1)-before.allocated_sp:points;
 return spent>0&&spent<=points?{level,allocated_sp:before.allocated_sp+spent,spent,remaining:before.skill_points-spent}:null;
}
function resultValid(r){
 if(!exact(r,['status','success','failure'])||!int(r.status,1)||!Array.isArray(r.success)||!Array.isArray(r.failure)||r.success.length>32||r.failure.length>32||!r.success.every(row)||!r.failure.every(x=>exact(x,['skill','reason'])&&skillId(x.skill)&&int(x.reason,255)))return false;
 const all=[...r.success,...r.failure];return new Set(all.map(x=>x.skill)).size===all.length&&(r.status!==1||all.length===0);
}
class SkillAllocationUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('skill-allocation-'+id);this.serial=0;this.eventId=0;
  this.request=null;this.flight=null;this.operation=null;this.previousOperation=null;this.unknown=false;this.superseded=new Set();this.refreshed=new Set();this.retired=new Set();
  this.clear();this.$('select').onchange=()=>this.readDraft();this.$('points').oninput=()=>this.readDraft();
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 clear(){this.serial++;this.world=null;this.capabilities=null;this.choice=null;this.selected=null;this.flight=null;this.note='等待完整技能同步。';this.paint()}
 // Do not call shared gates here: root combines the independent UI busy states.
 get busy(){return !!(this.choice||this.flight||this.request||this.unknown||unsettled(this.operation))}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 complete(){const w=this.world;return w?.skills_snapshot_complete===true&&int(w.skill_points)&&Array.isArray(w.skills)&&w.skills.length<=31&&w.skills.every(row)&&new Set(w.skills.map(x=>x.skill)).size===w.skills.length}
 currentExpected(skill){const r=Array.isArray(this.world?.skills)?this.world.skills.find(x=>x?.skill===skill):null;return r?{level:r.level,allocated_sp:r.allocated_sp,skill_points:this.world.skill_points}:null}
 config(skill){const c=this.capabilities;return exact(c,['skills'])&&object(c.skills)&&Object.hasOwn(c.skills,String(skill))&&profile(c.skills[skill])&&c.skills[skill].skill===skill?c.skills[skill]:null}
 gate(){
  const w=this.world;
  if(!this.v.live.ready||!w||!int(this.v.live.epoch,Number.MAX_SAFE_INTEGER)||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||this.boundMap!==w.map||this.boundActor!==w.player?.entity_id||typeof w.map!=='string'||!w.map||!int(w.player?.entity_id)||!this.complete())return '等待完整技能与可用 SP 同步。';
  if(this.flight||this.request||this.unknown||unsettled(this.operation))return '请等待当前分配结果；未确认请求不会重发。';
  if(typeof this.v.skillAllocationGate!=='function')return '等待操作状态同步。';
  const shared=this.v.skillAllocationGate();if(shared!=='')return typeof shared==='string'?shared:'请等待当前操作完成。';
  if(!w.skills.length)return '当前没有已学技能。';
  if(w.skill_points===0)return '当前没有可分配的 SP。';
  return '';
 }
 skillGate(skill){
  const r=this.currentExpected(skill),c=this.config(skill);
  if(!skillId(skill)||!r)return '请选择当前已学技能。';
  if(!c)return '此技能缺少可信的完整升级配置，暂不能分配。';
  if(r.level>=c.max_level)return '此技能已满级，不能继续分配 SP。';
  return '';
 }
 readDraft(){this.choose(decimal(this.$('select').value),decimal(this.$('points').value))}
 choose(skill,points){
  this.choice=null;this.selected=skillId(skill)?skill:null;this.note=this.gate()||this.skillGate(skill);
  if(!this.note){const before=this.currentExpected(skill),config=this.config(skill),preview=predict(skill,points,before,config);
   if(preview){this.choice={...this.context(),skill,points,expected:copy(before),profile:copy(config),skills:copy(this.world.skills),preview};this.note='确认后使用的 SP 不能退还。'}
   else this.note='请输入正整数 SP，且不超过当前可用点数与累计上限；本入口仅支持实际正消费。';
  }
  this.paint();
 }
 choiceValid(){const c=this.choice;return !!c&&this.current(c)&&this.complete()&&equal(c.skills,this.world.skills)&&equal(c.expected,this.currentExpected(c.skill))&&equal(c.profile,this.config(c.skill))}
 cancel(){this.choice=null;this.selected=null;this.$('points').value='';this.note=this.busy?'已收起预览；已发送的操作仍等待服务器结果，不能撤销。':'已取消预览，未发送 SP 分配请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){
  const keys=['kind','request_id','skill','points','expected','status','observed','epoch'];if(object(op)&&Object.hasOwn(op,'prior_session'))keys.push('prior_session');
  if(!exact(op,keys)||op.kind!=='allocate_skill_sp'||!requestId(op.request_id)||!skillId(op.skill)||!int(op.points)||op.points===0||!expected(op.expected)||op.points>op.expected.skill_points||op.expected.allocated_sp+op.points>65535||!int(op.epoch,Number.MAX_SAFE_INTEGER)||op.epoch!==epoch||typeof op.status!=='string'||!Object.hasOwn(labels,op.status)||Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean')return false;
  const o=op.observed;
  if(o!==null&&(!exact(o,['skill_points','result'])||o.skill_points!==null&&!int(o.skill_points)||o.result!==null&&!resultValid(o.result)))return false;
  if(op.status==='confirmed'){
   const r=o?.result,s=r?.success?.[0];
   if(!int(o?.skill_points)||!r||r.status!==0||r.success.length!==1||r.failure.length!==0||s.skill!==op.skill||s.level<op.expected.level)return false;
   const spent=s.allocated_sp-op.expected.allocated_sp;
   if(spent<=0||spent>op.points||o.skill_points!==op.expected.skill_points-spent)return false;
   const config=this.config(op.skill),projection=config?predict(op.skill,op.points,op.expected,config):null;
   if(config&&(!projection||s.level!==projection.level||s.allocated_sp!==projection.allocated_sp||o.skill_points!==projection.remaining))return false;
  }
  if(op.status==='rejected'){
   const r=o?.result;if(!r||o.skill_points!==null&&o.skill_points!==op.expected.skill_points)return false;
   if(r.status!==1&&(r.success.length!==0||r.failure.length!==1||r.failure[0].skill!==op.skill||![1,2,3].includes(r.failure[0].reason)))return false;
  }
  return true;
 }
 sameIntent(a,b){return ['kind','request_id','skill','points','epoch'].every(k=>a[k]===b[k])&&['level','allocated_sp','skill_points'].every(k=>a.expected[k]===b.expected[k])}
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.superseded.has(op.request_id)||this.request&&!this.sameIntent(this.request,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id){if(!this.sameIntent(old,op)||old.status!=='pending')return false}
  else if(unsettled(old))return false;
  if(old&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.operation=copy(op);this.choice=null;this.selected=null;this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||generation!==this.v.live.generation||!int(state.epoch,Number.MAX_SAFE_INTEGER))return;
  if(this.boundStream===generation&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const same=this.boundEpoch===state.epoch&&this.boundActor===state.world?.player?.entity_id&&this.boundMap===state.world?.map;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.boundMap=this.world?.map;this.boundActor=this.world?.player?.entity_id;
  this.capabilities=object(state.skill_allocation_capabilities)?copy(state.skill_allocation_capabilities):null;this.choice=null;this.selected=null;this.flight=null;this.note='';
  this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:(this.v.live.lastId||0);
  if(!same){for(const old of [this.request,this.operation])if(old)this.retired.add(old.epoch+':'+old.request_id);this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded.clear();this.refreshed.clear()}
  const waiting=this.request||(unsettled(this.operation)?this.operation:null),history=state.skill_allocation_operations;
  if(waiting&&Array.isArray(history)&&history.length<=256&&history.every(op=>this.validOperation(op)&&op.prior_session!==true)&&new Set(history.map(op=>op.request_id)).size===history.length){const own=history.find(op=>op.request_id===waiting.request_id);if(own)this.applyOperation(own)}
  const op=state.skill_allocation_operation;
  if(op?.prior_session===true){if(op.epoch<this.v.live.epoch&&op.status!=='pending'&&this.validOperation(op,op.epoch))this.previousOperation=copy(op)}
  else if(op&&(!waiting||op.request_id===waiting.request_id))this.applyOperation(op);
  this.paint();if(unsettled(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const waiting=()=>token.epoch===this.v.live.epoch&&(this.request?.request_id===token.request_id||this.operation?.request_id===token.request_id&&unsettled(this.operation));
  const key=token.epoch+':'+token.request_id;if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  let context=this.context();try{const read=this.v.live.refresh();context=this.context();await read}catch{if(this.current(context)&&waiting()){this.unknown=true;this.note='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.choiceValid())return;
  const c=this.choice,id=crypto.randomUUID(),body={epoch:c.epoch,request_id:id,skill:c.skill,points:c.points,expected:copy(c.expected)},token={...c,request_id:id};
  this.request={kind:'allocate_skill_sp',...copy(body)};if(this.operation)this.superseded.add(this.operation.request_id);
  this.operation=null;this.flight=token;this.choice=null;this.selected=null;this.unknown=false;this.note='SP 分配请求发送中，等待服务器确认；发送后不能撤销。';this.paint();let refresh=false;
  try{const result=await this.v.live.post('/api/skills/allocate',body);if(this.current(token)&&this.request?.request_id===id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true}
  catch(error){if(this.current(token)&&this.request?.request_id===id&&(!this.operation||this.operation.status==='pending')){
   if(error?.serverRejected&&!this.operation){this.superseded.add(id);this.request=null;this.note='网关未提交 SP 分配操作：'+error.message}
   else if(!error?.serverRejected){this.unknown=true;this.note='SP 分配结果未明，正在同步；不会自动重发。';refresh=true}
  }}finally{if(this.flight===token){this.flight=null;this.paint()}}
  if(refresh)await this.refreshOnce(token);
 }
 event(e,generation=this.v.live.generation){
  if(!object(e)||generation!==this.v.live.generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId))return;
  if(e.type==='phase'&&e.phase!=='online'){if(e.id!==undefined)this.eventId=e.id;this.clear();return}
  if(!this.world||this.boundEpoch!==this.v.live.epoch||this.boundStream!==generation||this.boundMap!==this.world.map||this.boundActor!==this.world.player?.entity_id)return;
  if(e.type==='skill_allocation_operation'){
   if(!this.v.live.ready||e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;const changed=this.applyOperation(e.operation);this.paint();
   if(changed&&unsettled(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;this.paint();
 }
 operationText(){
  const describe=op=>{let text=labels[op.status];if(op.status==='confirmed'){const s=op.observed.result.success[0],spent=op.expected.skill_points-op.observed.skill_points;text='服务器已确认：'+(s.level===op.expected.level?'分配成功，等级未变':'升级成功，等级 '+op.expected.level+' → '+s.level)+'；实际消费 '+spent+' SP，累计投入 '+s.allocated_sp+'，剩余 '+op.observed.skill_points+' SP。'}return '技能 '+op.skill+'：'+text};
  if(this.operation)return describe(this.operation);if(this.request)return 'SP 分配等待服务器结果；收起技能面板不会撤销操作。';
  return this.previousOperation?'上次操作记录：'+describe(this.previousOperation)+' 此记录不确认当前操作。':'';
 }
 paint(){
  if(this.choice&&!this.choiceValid()){this.choice=null;this.selected=null;this.note='技能、配置或连接已变化，请重新选择。'}
  const rows=this.complete()?this.world.skills:[],signature=JSON.stringify([rows,this.capabilities]);
  if(signature!==this.optionSignature){this.optionSignature=signature;const empty=document.createElement('option');empty.value='';empty.textContent='选择已学技能';
   const nodes=rows.map(r=>{const n=document.createElement('option'),name=root.SkillCatalog?.entries?.[r.skill]?.name||'技能 '+r.skill;n.value=String(r.skill);const reason=this.skillGate(r.skill);n.textContent=name+' · 等级 '+r.level+' · 已投入 '+r.allocated_sp+' SP'+(reason?'（'+reason+'）':'');n.disabled=!!reason;return n});this.$('select').replaceChildren(empty,...nodes);
  }
  this.$('select').value=this.selected===null?'':String(this.selected);
  const gate=this.gate(),skillGate=this.selected===null?'':this.skillGate(this.selected),c=this.choice;
  this.$('select').disabled=!!gate;this.$('points').disabled=!!gate||this.selected===null||!!skillGate;
  this.$('points').min='1';this.$('points').max=String(this.complete()?Math.min(this.world.skill_points,65535-(this.currentExpected(this.selected)?.allocated_sp||0)):0);this.$('points').step='1';
  this.$('preview').textContent=c?'技能 '+c.skill+'：当前等级 '+c.expected.level+'，累计投入 '+c.expected.allocated_sp+' SP，可用 '+c.expected.skill_points+' SP。请求投入 '+c.points+' SP；预计实际消费 '+c.preview.spent+' SP'+(c.preview.spent<c.points?'（封顶少耗 '+(c.points-c.preview.spent)+' SP）':'')+'，'+(c.preview.level===c.expected.level?'等级不变（'+c.preview.level+'）':'等级 '+c.expected.level+' → '+c.preview.level)+'，累计投入 '+c.preview.allocated_sp+' SP，剩余 '+c.preview.remaining+' SP。预览不修改实际数值，结果以服务器为准。':'选择一项已学技能并输入 SP，预览后确认。';
  this.$('confirm').disabled=!!gate||!c;this.$('cancel').disabled=!c&&this.selected===null;
  this.$('status').textContent=[this.operationText(),this.note,gate,skillGate].filter(Boolean).join(' ');
 }
}
root.SkillAllocationUI=SkillAllocationUI;
if(typeof module==='object'&&module.exports)module.exports=SkillAllocationUI;
})(typeof window==='object'?window:globalThis);
