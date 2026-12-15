/* Self timed-effect family, with legacy self-evasion compatibility.
 * Receipts, effect state and configured durations remain independent. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const capability=x=>exact(x,['skill','level','target','mp_cost','cooldown_ms'])&&x.skill===1&&x.level===1&&x.target==='self'&&x.mp_cost===7&&x.cooldown_ms===5000;
const family={1:{max:7,effect:1},2:{max:7,effect:2},3:{max:5,effect:3},7:{max:5,effect:5},28:{max:3,effect:13},29:{max:2,effect:14}};
// T959 original rows, independently verified by T961; never infer an attack-speed value.
const speedLevels={1:{mp_cost:50,cooldown_ms:15000,duration_ms:240000},2:{mp_cost:60,cooldown_ms:20000,duration_ms:360000},3:{mp_cost:70,cooldown_ms:25000,duration_ms:480000}};
// T978 finite original contract; only trusted provider profiles authorize selection.
const hasteLevels={1:{mp_cost:50,cooldown_ms:15000,duration_ms:360000},2:{mp_cost:70,cooldown_ms:25000,duration_ms:480000}};
const familyLevel=(skill,level)=>int(skill,255)&&Object.hasOwn(family,skill)&&int(level,family[skill].max)&&level>0;
const profile=x=>exact(x,['skill','level','target','mp_cost','effect','cooldown_ms','duration_ms'])&&familyLevel(x.skill,x.level)&&x.target==='self'&&x.effect===family[x.skill].effect&&int(x.mp_cost)&&x.mp_cost>0&&int(x.cooldown_ms,4294967295)&&x.cooldown_ms>0&&int(x.duration_ms,4294967295)&&x.duration_ms>0&&(x.skill!==28||Object.entries(speedLevels[x.level]).every(([key,value])=>x[key]===value))&&(x.skill!==29||Object.entries(hasteLevels[x.level]).every(([key,value])=>x[key]===value));
const capabilities=x=>exact(x,['profiles'])&&Array.isArray(x.profiles)&&x.profiles.length<=29&&x.profiles.every(profile)&&new Set(x.profiles.map(p=>p.skill+':'+p.level)).size===x.profiles.length;
const skillName=skill=>root.SkillCatalog?.entries?.[skill]?.name||(skill===1?'回避术':skill===28?'速攻术':skill===29?'急行术':'技能 '+skill);
const labels={pending:'回避术已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认回避术：MP、施放回复与效果开始均已观察。',unconfirmed:'回避术结果未确认，请同步当前连接；不会自动重发。',conflict:'回避术结果存在差异，请同步当前连接；不会自动重发。'};
const unresolved=op=>op&&op.status!=='confirmed';
function receipt(op){
 const keys=['kind','request_id','skill','level','target','status','expected','mp_observed','success_observed','effect_observed','epoch'];
 if(object(op))for(const k of ['raw_result','prior_session','started_ms'])if(Object.hasOwn(op,k))keys.push(k);
 const intent=op?.kind==='self_effect'?familyLevel(op.skill,op.level)&&int(op.expected?.cost)&&op.expected.cost>0&&op.expected.effect===family[op.skill].effect&&(op.skill!==28||op.expected.cost===speedLevels[op.level].mp_cost)&&(op.skill!==29||op.expected.cost===hasteLevels[op.level].mp_cost):op?.kind==='self_evasion'&&op.skill===1&&op.level===1&&op.expected?.cost===7&&op.expected.effect===1;
 return exact(op,keys)&&intent&&typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)&&op.target==='self'&&
  int(op.epoch,Number.MAX_SAFE_INTEGER)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&exact(op.expected,['mp','cost','effect'])&&int(op.expected.mp)&&op.expected.mp>=op.expected.cost&&
  ['mp_observed','success_observed','effect_observed'].every(k=>typeof op[k]==='boolean')&&(!Object.hasOwn(op,'prior_session')||typeof op.prior_session==='boolean')&&(!Object.hasOwn(op,'raw_result')||int(op.raw_result,255))&&
  (!Object.hasOwn(op,'started_ms')||Number.isFinite(op.started_ms)&&op.started_ms>=0)&&
  (op.status!=='confirmed'||op.mp_observed&&op.success_observed&&op.effect_observed&&op.raw_result===1);
}
function effects(state,epoch,actor){
 return exact(state,['epoch','kind','entity','complete','effects','known_absent'])&&state.epoch===epoch&&state.kind===3&&state.entity===actor&&typeof state.complete==='boolean'&&
  Array.isArray(state.effects)&&state.effects.length<=256&&state.effects.every(r=>exact(r,['skill','effect'])&&int(r.skill,255)&&int(r.effect,255))&&
  Array.isArray(state.known_absent)&&state.known_absent.every(x=>int(x,255))&&new Set([...state.effects.map(r=>r.effect),...state.known_absent]).size===state.effects.length+state.known_absent.length;
}
class SelfEvasionUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('self-evasion-'+id);this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();
  this.clear();this.$('select').onclick=()=>this.select();this.$('cast').onclick=()=>this.cast();this.$('cancel').onclick=()=>this.cancel();this.$('choice').onchange=()=>{this.selectedKey=this.$('choice').value;this.preview=null;this.note='';this.paint()};
 }
 // Flight includes an unresolved submitted request, even after HTTP completes.
 // Shared gates must not participate here: root combines independent busy flags.
 get busy(){return !!(this.preview||this.flight)}
 // A transport refresh cancels the preview, but may retain a display preference.
 // Never restore that preference into another owner/epoch/map or create a preview.
 clear(preserveSelection=false){
  this.suspendedSelection=preserveSelection?(this.suspendedSelection||(this.world&&this.selectedKey?{key:this.selectedKey,epoch:this.boundEpoch,map:this.boundMap,actor:this.boundActor}:null)):null;
  this.serial++;this.world=null;this.capability=null;this.familyMode=false;this.profiles=[];this.selectedKey='';this.effects=null;this.preview=null;this.note='等待回避术状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 available(){
  if(!this.familyMode||this.world?.skills_snapshot_complete!==true||!Array.isArray(this.world.skills))return [];
  return this.profiles.filter(p=>this.world.skills.filter(r=>r?.skill===p.skill).length===1&&this.world.skills.some(r=>r?.skill===p.skill&&r.level===p.level));
 }
 selected(){
  if(!this.familyMode)return capability(this.capability)?{...this.capability,effect:1}:null;
  return this.available().find(p=>p.skill+':'+p.level===this.selectedKey)||null;
 }
 gate(){
  const w=this.world,p=w?.player,s=p?.stats,c=this.selected();
  if(!this.v.live.ready||!this.bound()||!int(this.v.live.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(p?.entity_id,1023))return '等待当前连接同步。';
  if(this.flight)return '请等待此次技能结果；结果未明时不会重发。';
  if(!c)return this.familyMode?'当前没有已同步、可自用施放的已学持续效果技能。':'当前暂不能施放回避术。';
  if(w.skills_snapshot_complete!==true||!Array.isArray(w.skills)||w.skills.filter(r=>r?.skill===c.skill).length!==1||!w.skills.some(r=>r?.skill===c.skill&&r.level===c.level))return `需完整同步已学的 ${c.level} 级${skillName(c.skill)}。`;
  if(!Array.isArray(s)||s.length!==14||![10,11,12,13].every(i=>int(s[i]))||s[10]===0||s[10]>s[12]||s[11]>s[13]||p.hp!==s[10]||p.max_hp!==s[12]||p.status===1)return '等待存活角色的完整 HP、MP 同步。';
  if(this.familyMode){
   if(!effects(this.effects,this.v.live.epoch,this.boundActor)||this.effects.complete!==true)return '等待角色持续效果完整同步。';
   if(c.skill===28&&this.effects.effects.some(r=>r.effect===12||r.effect===13))return '当前冰封或速攻效果槽仍被占用；本次暂不支持抵消或覆盖，请等待服务器结束通知。';
   if(c.skill===29&&this.effects.effects.some(r=>r.effect===11||r.effect===14))return '当前荆棘或急行效果槽仍被占用；本次暂不支持抵消或覆盖，请等待服务器结束通知。';
   if(this.effects.effects.some(r=>r.effect===c.effect))return '当前同槽效果仍生效；本次暂不支持覆盖，请等待服务器结束通知。';
  }
  const cooldown=root.ownerSkillCooldown?.reason(w);if(cooldown)return cooldown;
  if(s[11]<c.mp_cost)return `${skillName(c.skill)}需要 ${c.mp_cost} MP，当前 MP 不足。`;
  if(typeof this.v.selfEvasionGate!=='function')return '等待操作状态同步。';
  const shared=this.v.selfEvasionGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 select(){if(this.gate())return false;this.preview={...this.context(),mp:this.world.player.stats[11],profile:copy(this.selected()),kind:this.familyMode?'self_effect':'self_evasion'};this.note='';this.paint();return true}
 previewValid(){const c=this.selected();return !!this.preview&&!root.ownerSkillCooldown?.reason(this.world)&&this.current(this.preview)&&!!c&&JSON.stringify(this.preview.profile)===JSON.stringify(c)&&this.preview.kind===(this.familyMode?'self_effect':'self_evasion')&&this.preview.mp===this.world?.player?.stats?.[11]&&this.world?.skills_snapshot_complete===true&&this.world.skills?.filter(r=>r?.skill===c.skill).length===1&&this.world.skills.some(r=>r.skill===c.skill&&r.level===c.level)}
 cancel(){if(!this.preview&&!this.flight)return;this.preview=null;this.note=this.flight?'已收起预览；已发送的技能不能撤销。':'已取消选择，未发送技能请求。';this.paint()}
 sameIntent(a,b){return a.epoch===b.epoch&&a.request_id===b.request_id&&a.mp===b.expected.mp&&a.kind===b.kind&&a.profile.skill===b.skill&&a.profile.level===b.level&&a.profile.mp_cost===b.expected.cost&&a.profile.effect===b.expected.effect}
 operationLabel(op){return op?labels[op.status].replaceAll('回避术',skillName(op.skill)):''}
 applyOperation(op){
  if(!receipt(op)||op.epoch!==this.v.live.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||old.expected.mp!==op.expected.mp))return false;
  if(old&&old.request_id!==op.request_id){if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  this.operation=copy(op);this.preview=null;this.note='';
  this.flight=unresolved(op)?{...this.context(),request_id:op.request_id,mp:op.expected.mp,kind:op.kind,profile:{skill:op.skill,level:op.level,mp_cost:op.expected.cost,effect:op.expected.effect}}:null;
  return true;
 }
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const hasContext=typeof state.world?.map==='string'&&!!state.world.map&&int(state.world.player?.entity_id,1023);
  const same=this.boundEpoch===state.epoch&&(!hasContext||this.boundMap===state.world.map&&this.boundActor===state.world.player.entity_id);
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.preview=null;this.note='';
  if(hasContext){this.boundMap=this.world.map;this.boundActor=this.world.player.entity_id}
  this.capability=capability(state.evasion_capability)?copy(state.evasion_capability):null;
  this.familyMode=Object.hasOwn(state,'self_effect_capabilities');this.profiles=capabilities(state.self_effect_capabilities)?copy(state.self_effect_capabilities.profiles):[];
  this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:(this.v.live.lastId||0);
  if(!same){this.selectedKey='';this.suspendedSelection=null;for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.operation=null;this.previousOperation=null;this.refreshed.clear()}
  if(hasContext&&this.suspendedSelection){
   const saved=this.suspendedSelection;this.suspendedSelection=null;
   if(saved.epoch===state.epoch&&saved.map===this.boundMap&&saved.actor===this.boundActor)this.selectedKey=saved.key;
  }
  this.effects=effects(this.world?.skill_effects,state.epoch,this.boundActor)?copy(this.world.skill_effects):null;
  const op=this.world?.skill_operation;
  if(op?.prior_session===true){if(receipt(op)&&op.epoch<state.epoch&&op.status!=='pending')this.previousOperation=copy(op)}
  else if(hasContext&&op)this.applyOperation(op);
  this.paint();if(unresolved(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const key=token.epoch+':'+token.request_id,waiting=()=>token.epoch===this.v.live.epoch&&this.flight?.request_id===token.request_id;
  if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  let context=this.context();try{const read=this.v.live.refresh();context=this.context();await read}catch{if(this.current(context)&&waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复施放。';this.paint()}}
 }
 async cast(){
  this.paint();if(this.gate()||!this.previewValid())return;
  const token={...this.preview,request_id:crypto.randomUUID()},body={epoch:token.epoch,request_id:token.request_id,expected:{skill:token.profile.skill,level:token.profile.level,mp:token.mp}};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note=skillName(token.profile.skill)+'请求发送中，等待服务器确认；不会预扣 MP。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post(token.kind==='self_effect'?'/api/skill/self-effect':'/api/skill/self-evasion',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note='网关未提交此次技能，请核对状态后重新选择。'}
    else if(!error?.serverRejected){this.note='技能结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }
  this.paint();if(refresh)await this.refreshOnce(token);
 }
 event(e,generation=this.v.live.generation){
  if(!object(e)||generation!==this.v.live.generation||e.stream!==undefined&&e.stream!==generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId))return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,generation);return}
  if(e.type==='phase'&&e.phase!=='online'){if(e.id!==undefined)this.eventId=e.id;this.clear(e.phase==='reconnecting');return}
  if(!this.bound()||!this.v.live.ready)return;
  if(['skill_operation','skill_effects'].includes(e.type)){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;
   if(e.type==='skill_operation'){
    const changed=this.applyOperation(e.operation);this.paint();if(changed&&unresolved(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);return;
   }
   if(object(e.state)&&(e.state.epoch!==e.epoch||e.state.kind!==3||e.state.entity!==this.boundActor))return;
   this.effects=effects(e.state,e.epoch,this.boundActor)?copy(e.state):null;
  }else if(e.id!==undefined)this.eventId=e.id;
  this.paint();
 }
 effectText(){
  const c=this.selected(),name=skillName(c?.skill||1),state=this.effects;
  if(!this.v.live.ready||!this.bound()||!effects(state,this.v.live.epoch,this.boundActor))return name+'效果状态尚未完整同步。';
  if(this.familyMode&&!c)return '';
  const row=state.effects.find(r=>r.effect===(c?.effect||1));
  if(row?.skill===(c?.skill||1))return `服务器当前状态：${name}效果生效中；剩余时间未知，等待服务器结束通知。`;
  if(this.familyMode&&row)return `服务器当前同槽效果：${skillName(row.skill)}生效中；剩余时间未知，等待服务器结束通知。`;
  if(row||state.complete||state.known_absent.includes(c?.effect||1))return `服务器当前状态：${name}效果未生效或已结束。`;
  return name+'效果状态尚未完整同步。';
 }
 paint(){
  const options=this.available(),choice=this.$('choice');
  if(!options.some(p=>p.skill+':'+p.level===this.selectedKey))this.selectedKey=options.length?options[0].skill+':'+options[0].level:'';
  const signature=JSON.stringify([this.familyMode,options]);
  if(signature!==this.choiceSignature){
   this.choiceSignature=signature;
   const rows=options.map(p=>{const o=document.createElement('option');o.value=p.skill+':'+p.level;o.textContent=`${skillName(p.skill)} · ${p.level} 级 · ${p.mp_cost} MP`;return o});
   if(!rows.length){const o=document.createElement('option');o.value='';o.textContent=this.familyMode?'暂无可用的已学技能':'回避术 · 1 级 · 7 MP';rows.push(o)}
   choice.replaceChildren(...rows);
  }
  choice.value=this.selectedKey;choice.disabled=!this.familyMode||!this.bound()||!this.v.live.ready||!!this.flight||!options.length;
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='技能、MP 或连接已变化，请重新选择。'}
  const gate=this.gate(),p=this.preview,op=this.bound()?this.operation:null,c=this.selected();
  root.SkillPanel?.paintIcon?.(choice,this.bound()&&this.v.live.ready&&this.familyMode?c?.skill:null);
  this.$('select').textContent='选择对自己施放';this.$('cast').textContent='确认施放';
  this.$('select').disabled=!!gate;this.$('cast').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  const history=this.bound()&&this.previousOperation?'上次'+skillName(this.previousOperation.skill)+'记录：'+this.operationLabel(this.previousOperation)+' 此记录不确认当前施放。':'';
  const preview=p?`已选择自己：施放 ${p.profile.level} 级${skillName(p.profile.skill)}消耗 ${p.profile.mp_cost} MP，预计 MP ${p.mp} → ${p.mp-p.profile.mp_cost}；这是预览，实际 MP 以服务器为准。`:'';
  const duration=c?.skill===28||c?.skill===29?`${c.duration_ms/60000} 分钟`:`${c?.duration_ms/1000} 秒`;
  const timing=c?`当前选择：${skillName(c.skill)} · ${c.level} 级。共享冷却 ${c.cooldown_ms/1000} 秒，由服务器判定。`+(this.familyMode?`配置持续时间 ${duration}，实际结束以服务器通知为准。`:''):'';
  this.$('status').textContent=[preview,op?`施放收据：${skillName(op.skill)} · ${op.level} 级 · ${op.expected.cost} MP。${this.operationLabel(op)}`:history,this.note,gate,timing,this.effectText()].filter(Boolean).join(' ');
 }

}
root.SelfEvasionUI=SelfEvasionUI;
if(typeof module==='object'&&module.exports)module.exports=SelfEvasionUI;
})(typeof window==='object'?window:globalThis);
