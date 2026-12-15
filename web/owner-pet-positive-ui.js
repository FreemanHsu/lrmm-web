/* Fixed owner2/lv7 or owner7/lv5 -> current own active pet. No effect prediction or game retries. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),time=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0;
const PROFILE=Object.freeze({profile_id:'owner2-level7-own-pet-v1',skill:2,level:7,target:'own_active_pet',mp_cost:60,max_distance:8,cooldown_ms:4500,duration_ms:4500,effect:2});
const SHIELD_PROFILE=Object.freeze({profile_id:'owner7-level5-own-pet-v1',skill:7,level:5,target:'own_active_pet',mp_cost:50,max_distance:8,cooldown_ms:7000,duration_ms:6500,effect:5});
const PROFILES=[PROFILE,SHIELD_PROFILE],profile=(skill,level)=>PROFILES.find(p=>p.skill===skill&&p.level===level)||null;
const capability=x=>PROFILES.some(p=>exact(x,Object.keys(p))&&Object.entries(p).every(([k,v])=>x[k]===v));
const capabilities=x=>Array.isArray(x)&&x.length<=2&&x.every((p,i)=>capability(p)&&(i===0||x[i-1].skill<p.skill));
const sameProfile=(a,b)=>capability(a)&&capability(b)&&a.profile_id===b.profile_id;
const skillName=skill=>skill===7?'遮蔽术':'强击术',skillLabel=p=>`${p.level}级${skillName(p.skill)}`;
const target=x=>exact(x,['kind','id','entry_generation','generation','resource','level'])&&int(x.kind,2)&&int(x.id,1023)&&int(x.entry_generation,Number.MAX_SAFE_INTEGER)&&x.entry_generation>0&&int(x.generation,Number.MAX_SAFE_INTEGER)&&x.generation>0&&int(x.resource)&&x.resource>0&&int(x.level,255)&&x.level>0;
const sameTarget=(a,b)=>target(a)&&target(b)&&Object.keys(a).every(k=>a[k]===b[k]);
const unresolved=op=>!!op&&op.status!=='result_observed';
const statuses=['pending','result_observed','unconfirmed','conflict'];
function label(op){const name=skillName(op.skill),cost=profile(op.skill,op.level).mp_cost;return {
 pending:`${name}已提交，等待服务器回复；发送后不能撤销。`,
 result_observed:`已收到成功回复，主人消耗${cost} MP；宠物增益状态暂不可确认。`,
 unconfirmed:`${name}结果未确认，请同步当前连接；不会自动重发。`,
 conflict:`${name}结果存在差异，请同步当前连接；不会自动重发。`}[op.status]}
function receipt(op){
 const p=profile(op?.skill,op?.level);
 const keys=['kind','request_id','skill','level','target','expected','status','mp_observed','result_observed','effect_observed','epoch','started_ms'];
 if(object(op))for(const k of ['raw_result','prior_session'])if(Object.hasOwn(op,k))keys.push(k);
 if(!exact(op,keys)||op.kind!=='owner_pet_positive'||!p||!target(op.target)||
    typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!int(op.epoch,Number.MAX_SAFE_INTEGER)||!time(op.started_ms)||
    !statuses.includes(op.status)||!exact(op.expected,['mp','cost'])||!int(op.expected.mp)||op.expected.mp<p.mp_cost||op.expected.cost!==p.mp_cost||
    typeof op.mp_observed!=='boolean'||typeof op.result_observed!=='boolean'||op.effect_observed!==false||
    Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean')return false;
 if(op.result_observed?!int(op.raw_result,255):Object.hasOwn(op,'raw_result'))return false;
 if(op.status==='result_observed')return op.mp_observed&&op.result_observed&&op.raw_result===1;
 if(op.status==='pending')return !op.result_observed||op.raw_result===1&&!op.mp_observed;
 return true;
}
function stats(p){const s=p?.stats;return Array.isArray(s)&&s.length===14&&s.every(n=>int(n))&&p.hp===s[10]&&p.max_hp===s[12]&&p.hp>0&&p.hp<=p.max_hp&&s[11]<=s[13]&&p.status!==1;}
class OwnerPetPositiveUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('owner-pet-positive-'+id);this.selectedSkill='2';this.capabilities=[];this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();
  this.clear();this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
  this.$('skill').onchange=()=>{if(this.flight){this.paint();return}this.selectedSkill=this.$('skill').value;this.capability=this.capabilities.find(p=>String(p.skill)===this.selectedSkill)||null;this.preview=null;this.note='';this.paint()};
  this.$('target').onchange=()=>{if(this.flight){this.paint();return}this.selectedKey=this.$('target').value;this.preview=null;this.note='';this.paint()};
 }
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.capabilities=[];this.capability=null;this.snapshotReady=false;this.preview=null;this.selectedKey='';this.note='等待主人与出战宠物完整同步。';this.paint()}
 context(){const p=this.world?.player;return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,entry:this.entry,actor:p?.entity_id,ownerName:p?.name,ownerType:p?.type}}
 current(c){const n=this.context();return this.bound()&&['serial','epoch','stream','world','map','entry','actor','ownerName','ownerType'].every(k=>c[k]===n[k])}
 bound(){const p=this.world?.player;return !!this.world&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.map===this.world.map&&this.actor===p?.entity_id&&this.ownerName===p?.name&&this.ownerType===p?.type&&int(this.entry,Number.MAX_SAFE_INTEGER)&&this.entry>0}
 petTarget(p){return p?{kind:p.slot,id:this.world?.player?.entity_id,entry_generation:this.entry,generation:p.generation,resource:p.resource,level:p.level}:null}
 available(){
  if(this.world?.pets_snapshot_complete!==true||!object(this.world.pets))return [];
  const rows=[];for(let slot=0;slot<3;slot++){const p=this.world.pets['0:'+slot];if(p?.storage===0&&p.slot===slot&&target(this.petTarget(p))&&p.stats_current===true&&stats(p))rows.push(p)}return rows;
 }
 selected(){return this.available().find(p=>String(p.slot)===this.selectedKey)||null}
 targetCurrent(t){const p=this.world?.pets?.['0:'+t?.kind];return !!p&&p.storage===0&&p.stats_current===true&&stats(p)&&sameTarget(t,this.petTarget(p))}
 stationary(slot,generation){
  const m=this.v.live.motion?.get(slot),cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>int(n,255));
  return m?.slot===slot&&m.generation===generation&&m.position_valid===true&&m.position_requires_resync!==true&&m.opcode!==0x7b&&m.opcode!==0x7c&&cell(m.cell)&&cell(m.target)&&m.cell.every((n,i)=>n===m.target[i])?copy(m.cell):null;
 }
 positions(p=this.selected()){const owner=this.stationary(0,0),pet=p&&this.stationary(p.slot+1,p.generation);return owner&&pet?{owner,pet}:null}
 gate(){
  const w=this.world,p=w?.player,pet=this.selected();
  if(this.v.live.ready!==true||!this.snapshotReady||!this.bound()||!int(this.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(p?.entity_id,1023)||typeof p.name!=='string'||!p.name||!int(p.type,255))return '等待当前连接与角色身份同步。';
  if(this.flight)return `请等待此次${skillName(this.flight.skill)}结果；结果未明时不会重发。`;
  const cap=this.capability;
  if(!capability(cap)||String(cap.skill)!==this.selectedSkill)return '当前所选主人对宠物技能能力尚未核定。';
  if(w.skills_snapshot_complete!==true||!Array.isArray(w.skills)||w.skills.filter(r=>r?.skill===cap.skill).length!==1||!w.skills.some(r=>r?.skill===cap.skill&&r.level===cap.level))return `需完整同步已学的${skillLabel(cap)}。`;
  if(!stats(p))return '等待存活主人的完整属性同步。';
  const cooldown=root.ownerSkillCooldown?.reason(w);if(cooldown)return cooldown;
  if(p.stats[11]<cap.mp_cost)return `${skillName(cap.skill)}需要主人${cap.mp_cost} MP，当前 MP 不足。`;
  if(!pet)return '请选择完整同步且存活的自有出战宠物。';
  const pos=this.positions(pet);if(!pos||this.v.live.pending?.size||w.combat?.target)return '等待主人与目标宠物停止移动和战斗，并同步权威位置。';
  if(Math.max(...pos.owner.map((n,i)=>Math.abs(n-pos.pet[i])))>8)return '目标宠物距离超过8格，请重新选择。';
  if(typeof this.v.ownerPetPositiveGate!=='function')return '等待共享操作状态同步。';
  const shared=this.v.ownerPetPositiveGate();return shared===''?'':typeof shared==='string'?shared:'请等待其它操作完成。';
 }
 select(){
  this.paint();if(this.gate())return false;const p=this.selected();
  this.preview={...this.context(),skill:this.capability.skill,level:this.capability.level,cost:this.capability.mp_cost,profile:copy(this.capability),target:copy(this.petTarget(p)),mp:this.world.player.stats[11],pet:copy(p),positions:this.positions(p),name:typeof p.name==='string'?p.name:'宠物 '+p.resource};this.note='';this.paint();return true;
 }
 previewValid(){const s=this.preview,p=this.selected();return !!s&&!root.ownerSkillCooldown?.reason(this.world)&&this.current(s)&&capability(this.capability)&&sameProfile(s.profile,this.capability)&&s.skill===this.capability.skill&&s.level===this.capability.level&&s.cost===this.capability.mp_cost&&!!p&&sameTarget(s.target,this.petTarget(p))&&same(s.pet,p)&&s.mp===this.world.player.stats[11]&&same(s.positions,this.positions(p))&&!this.gate()}
 cancel(){this.preview=null;this.note=this.flight?`已收起预览；已发送的${skillName(this.flight.skill)}不能撤销。`:'已取消预览，未发送技能请求。';this.paint()}
 sameIntent(a,b){return a.epoch===b.epoch&&a.request_id===b.request_id&&sameTarget(a.target,b.target)&&a.mp===b.expected.mp&&a.skill===b.skill&&a.level===b.level&&a.cost===b.expected.cost&&sameProfile(a.profile,profile(b.skill,b.level))}
 applyOperation(op){
  if(!receipt(op)||!this.bound()||!this.snapshotReady||op.epoch!==this.epoch||op.target.id!==this.actor||op.target.entry_generation!==this.entry||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.sameIntent(this.flight,op))return false;
  if(!(this.flight&&['unconfirmed','conflict'].includes(op.status))&&!this.targetCurrent(op.target))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id){
   if(old.status!=='pending'||!this.sameIntent({...old,mp:old.expected.mp,cost:old.expected.cost,profile:profile(old.skill,old.level)},op)||old.mp_observed&&!op.mp_observed||old.result_observed&&(!op.result_observed||old.raw_result!==op.raw_result&&op.status!=='conflict')||op.started_ms<old.started_ms||(old.mp_observed||old.result_observed)&&op.started_ms!==old.started_ms)return false;
  }else if(old){if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  this.operation=copy(op);this.preview=null;this.note='';
  if(unresolved(op)){this.selectedSkill=String(op.skill);this.capability=this.capabilities.find(p=>p.skill===op.skill)||null}
  this.flight=unresolved(op)?{...this.context(),request_id:op.request_id,target:copy(op.target),mp:op.expected.mp,skill:op.skill,level:op.level,cost:op.expected.cost,profile:copy(profile(op.skill,op.level))}:null;return true;
 }
 needsRefresh(op){return !!op&&['unconfirmed','conflict'].includes(op.status)}
 sync(state,stream=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||stream!==this.v.live.generation)return;
  if(this.epoch===state.epoch&&this.stream===stream&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const w=state.world,p=w?.player,hasContext=object(w)&&typeof w.map==='string'&&!!w.map&&int(p?.entity_id,1023)&&typeof p.name==='string'&&p.name.length>0&&int(p.type,255)&&int(state.entry_generation,Number.MAX_SAFE_INTEGER)&&state.entry_generation>0;
  const sameEntry=this.epoch===state.epoch&&(!hasContext||this.map===w.map&&this.actor===p.entity_id&&this.ownerName===p.name&&this.ownerType===p.type&&this.entry===state.entry_generation);
  this.serial++;this.epoch=state.epoch;this.stream=stream;this.world=w;this.preview=null;this.note='';this.snapshotReady=state.phase==='online'&&state.ready===true&&hasContext;
  if(hasContext){this.map=w.map;this.actor=p.entity_id;this.ownerName=p.name;this.ownerType=p.type;this.entry=state.entry_generation}
  this.capabilities=Object.hasOwn(state,'owner_pet_positive_capabilities')?(capabilities(state.owner_pet_positive_capabilities)?copy(state.owner_pet_positive_capabilities):[]):(capability(state.owner_pet_positive_capability)&&state.owner_pet_positive_capability.skill===2?[copy(state.owner_pet_positive_capability)]:[]);
  this.capability=this.capabilities.find(p=>String(p.skill)===this.selectedSkill)||null;
  this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:(this.v.live.lastId||0);
  if(!sameEntry){for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.operation=null;this.previousOperation=null;this.refreshed.clear();this.selectedKey=''}
  const op=w?.skill_operation;
  if(op?.prior_session===true){if(receipt(op)&&op.epoch<state.epoch&&op.status!=='pending')this.previousOperation=copy(op)}
  else if(hasContext&&this.snapshotReady&&op)this.applyOperation(op);
  this.paint();if(this.needsRefresh(this.operation))void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const key=token.epoch+':'+token.request_id,waiting=()=>this.bound()&&this.v.live.ready===true&&token.epoch===this.epoch&&this.flight?.request_id===token.request_id;
  if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  const c=this.context();try{await this.v.live.refresh()}catch{if(this.current(c)&&waiting()){this.note='同步未完成，请同步当前连接核对；不要重复施放。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.previewValid())return false;
  const token={...this.preview,request_id:crypto.randomUUID()},body={epoch:token.epoch,request_id:token.request_id,expected:{skill:token.skill,level:token.level,mp:token.mp},target:copy(token.target)};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note=`${skillName(token.skill)}请求发送中，等待服务器回复；不会预扣主人MP。`;this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/skill/owner-pet-positive',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id){
    if(receipt(result))this.applyOperation(result);
    refresh=!this.operation||this.needsRefresh(this.operation);
   }
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note=`网关未提交此次${skillName(token.skill)}，请核对当前状态后重新选择。`}
    else{this.note=`${skillName(token.skill)}结果未明，正在同步；不会自动重发。`;refresh=true}
   }
  }
  this.paint();if(refresh)await this.refreshOnce(token);return true;
 }
 event(e,stream=this.v.live.generation){
  if(!object(e)||stream!==this.v.live.generation||e.stream!==undefined&&e.stream!==stream||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId))return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,stream);return}
  if(e.type==='phase'&&e.phase!=='online'){if(e.id!==undefined)this.eventId=e.id;this.clear();return}
  if(!this.bound()||this.v.live.ready!==true)return;
  if(e.type==='skill_operation'){
   if(e.epoch!==this.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;const changed=this.applyOperation(e.operation);this.paint();if(changed&&this.needsRefresh(this.operation))void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;this.paint();
 }
 paint(){
  const rows=this.available(),choice=this.$('target'),skillChoice=this.$('skill');
  if(!this.skillOptions){skillChoice.replaceChildren(...PROFILES.map(p=>{const o=document.createElement('option');o.value=String(p.skill);o.textContent=skillLabel(p);return o}));this.skillOptions=true}
  skillChoice.value=this.selectedSkill;skillChoice.disabled=!this.bound()||!this.snapshotReady||!this.v.live.ready||!!this.flight;
  if(!rows.some(p=>String(p.slot)===this.selectedKey))this.selectedKey=rows.length?String(rows[0].slot):'';
  const signature=JSON.stringify(rows.map(p=>[p.slot,p.generation,p.resource,p.level,p.name]));
  if(signature!==this.choiceSignature){
   this.choiceSignature=signature;const options=rows.map(p=>{const o=document.createElement('option');o.value=String(p.slot);o.textContent=`出战槽 ${p.slot+1} · ${typeof p.name==='string'?p.name:'宠物 '+p.resource} · ${p.level}级`;return o});
   if(!options.length){const o=document.createElement('option');o.value='';o.textContent='暂无完整同步且存活的出战宠物';options.push(o)}choice.replaceChildren(...options);
  }
  choice.value=this.selectedKey;choice.disabled=!this.bound()||!this.snapshotReady||!this.v.live.ready||!!this.flight||!rows.length;
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='目标、技能、MP、位置或连接已变化，请重新选择。'}
  const gate=this.gate(),p=this.preview,op=this.bound()?this.operation:null;
  this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`已选择出战槽 ${p.target.kind+1}：${p.name} · ${p.target.level}级。${skillLabel(p)}消耗主人${p.cost} MP（${p.mp} → ${p.mp-p.cost}）；这是预览，实际结果以服务器为准。`:'请选择当前自有出战宠物；取消预览不会发送请求。';
  const shown=this.flight?.profile||this.capability;
  this.$('status').textContent=[this.note,gate,capability(shown)?`${skillLabel(shown)} · 主人共享冷却${shown.cooldown_ms/1000}秒；射线与目标条件由服务器最终判定。`:''].filter(Boolean).join(' ');
  this.$('results').textContent=op?`本次施放记录 · ${skillLabel(op)} · 出战槽 ${op.target.kind+1}：${label(op)}`:this.bound()&&this.previousOperation?`上次施放记录 · ${skillLabel(this.previousOperation)}：${label(this.previousOperation)} 此记录不确认当前宠物的效果。`:'';
 }
}
OwnerPetPositiveUI.validCapability=capability;OwnerPetPositiveUI.validCapabilities=capabilities;OwnerPetPositiveUI.validTarget=target;OwnerPetPositiveUI.validOperation=receipt;
root.OwnerPetPositiveUI=OwnerPetPositiveUI;
if(typeof module==='object'&&module.exports)module.exports=OwnerPetPositiveUI;
})(typeof window==='object'?window:globalThis);
