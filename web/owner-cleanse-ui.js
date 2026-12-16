/* Skill25: cast confirmation and target effect-end observations stay separate. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
// T999 original candidates; the host capability additionally requires verified deployment.
const profiles=[[40,3000],[50,4000],[60,5000]];
const profile=level=>int(level,3)&&level>0?profiles[level-1]:null;
const capability=x=>exact(x,['skill','level','target','mp_cost','max_distance','duration_ms','cooldown_ms'])&&x.skill===25&&!!profile(x.level)&&x.target==='self_or_owned_pet'&&x.mp_cost===profile(x.level)[0]&&x.max_distance===8&&x.duration_ms===0&&x.cooldown_ms===profile(x.level)[1];
const target=x=>exact(x,['kind','id','generation','resource'])&&int(x.kind,3)&&int(x.id,1023)&&int(x.generation,Number.MAX_SAFE_INTEGER)&&int(x.resource)&&(x.kind===3?x.generation===0&&x.resource===0:x.generation>0&&x.resource>0);
const sameTarget=(a,b)=>!!a&&!!b&&['kind','id','generation','resource'].every(k=>a[k]===b[k]);
const cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>int(n,255));
const pairs=x=>x.map(r=>r.skill+':'+r.effect);
const subset=(a,b)=>pairs(a).every(k=>pairs(b).includes(k));
const sameRows=(a,b)=>a.length===b.length&&subset(a,b);
function rows(x,preimage=false,max=65536){return Array.isArray(x)&&x.length<=(preimage?2:max)&&x.every(r=>exact(r,['skill','effect'])&&int(r.skill,255)&&int(r.effect,255)&&(!preimage||[8,15].includes(r.effect)))&&new Set(preimage?x.map(r=>r.effect):pairs(x)).size===x.length}
const unresolved=op=>op&&!['confirmed','rejected'].includes(op.status);
const labels={pending:'解毒术已提交，等待服务器确认；发送后不能撤销。',confirmed:'施放已确认：主人 MP 扣费与匹配成功回复（99）均已观察。',rejected:'服务器拒绝了此次解毒术，请核对状态后重新选择。',unconfirmed:'解毒术结果未确认，请同步当前连接；不会自动重发。',conflict:'解毒术结果存在差异，请同步当前连接；不会自动重发。'};
function receipt(op){
 const keys=['kind','request_id','skill','level','target','expected','status','cast_confirmed','mp_observed','success_observed','effects_complete','ended_effects_observed','expected_effects_ended_observed','expected_effects_all_ended_observed','effect_end_causality_proven','epoch'];
 if(object(op))for(const k of ['raw_result','prior_session','started_ms'])if(Object.hasOwn(op,k))keys.push(k);
 if(!exact(op,keys)||op.kind!=='owner_cleanse'||op.skill!==25||!profile(op.level)||!target(op.target)||
  typeof op.request_id!=='string'||!(/^[A-Za-z0-9_-]{1,80}$/).test(op.request_id)||!int(op.epoch,Number.MAX_SAFE_INTEGER)||typeof op.status!=='string'||!Object.hasOwn(labels,op.status)||
  !exact(op.expected,['mp','cost','effects'])||!int(op.expected.mp)||op.expected.mp<profile(op.level)[0]||op.expected.cost!==profile(op.level)[0]||!rows(op.expected.effects,true)||
  !rows(op.ended_effects_observed)||!rows(op.expected_effects_ended_observed,true)||
  !['cast_confirmed','mp_observed','success_observed','effects_complete','expected_effects_all_ended_observed'].every(k=>typeof op[k]==='boolean')||
  op.effect_end_causality_proven!==false||op.target.kind!==3&&op.effects_complete||
  Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean'||Object.hasOwn(op,'started_ms')&&(!Number.isFinite(op.started_ms)||op.started_ms<0)||
  Object.hasOwn(op,'raw_result')&&!int(op.raw_result,255))return false;
 const matched=op.expected.effects.filter(r=>pairs(op.ended_effects_observed).includes(r.skill+':'+r.effect));
 return sameRows(matched,op.expected_effects_ended_observed)&&op.expected_effects_all_ended_observed===(op.expected.effects.length>0&&matched.length===op.expected.effects.length)&&
  op.cast_confirmed===(op.status==='confirmed')&&
  (op.status!=='confirmed'||op.mp_observed&&op.success_observed&&op.raw_result===1)&&
  (op.status!=='pending'||!(op.mp_observed&&op.success_observed)&&(!op.success_observed||op.raw_result===1)&&(!Object.hasOwn(op,'raw_result')||op.raw_result===1&&op.success_observed))&&
  (op.status!=='rejected'||[2,3,4,5,6,7,8].includes(op.raw_result)&&!op.mp_observed&&!op.success_observed);
}
function effects(x,epoch,id){return exact(x,['epoch','kind','entity','complete','effects','known_absent'])&&x.epoch===epoch&&x.kind===3&&x.entity===id&&typeof x.complete==='boolean'&&rows(x.effects,false,256)&&Array.isArray(x.known_absent)&&x.known_absent.every(n=>int(n,255))&&new Set([...x.effects.map(r=>r.effect),...x.known_absent]).size===x.effects.length+x.known_absent.length}
// Receipt evidence is append-only. Confirmed is never reopened by a later 45.
function progresses(a,b){
 if(!sameTarget(a.target,b.target)||a.epoch!==b.epoch||a.level!==b.level||a.expected.mp!==b.expected.mp||a.expected.cost!==b.expected.cost||!sameRows(a.expected.effects,b.expected.effects)||a.effects_complete!==b.effects_complete||a.started_ms!==b.started_ms||Object.hasOwn(a,'started_ms')!==Object.hasOwn(b,'started_ms')||a.prior_session!==b.prior_session||!subset(a.ended_effects_observed,b.ended_effects_observed)||a.mp_observed&&!b.mp_observed||a.success_observed&&!b.success_observed)return false;
 if(a.status==='confirmed')return b.status==='confirmed'&&a.raw_result===b.raw_result;
 return a.status==='pending';
}
function stats(p){const s=p?.stats;return Array.isArray(s)&&s.length===14&&s.every(n=>int(n))&&s[10]>0&&s[10]<=s[12]&&s[11]<=s[13]&&p.hp===s[10]&&p.max_hp===s[12]&&p.status!==1}
class OwnerCleanseUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('owner-cleanse-'+id);this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();this.clear();
  this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
  this.$('target').onchange=()=>{this.selectedKey=this.$('target').value;this.preview=null;this.note='';this.paint()};
 }
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.capability=null;this.preview=null;this.selectedKey='self';this.note='等待解毒术状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 available(){
  if(!this.bound()||this.world.pets_snapshot_complete!==true||!object(this.world.pets)||!object(this.v.live.ownerPets))return [];
  const found=[];
  for(let slot=0;slot<3;slot++){
   const p=this.world.pets['0:'+slot],live=this.v.live.ownerPets['0:'+slot];
   if(p?.storage===0&&p.slot===slot&&p.variant===0&&p.stats_current===true&&stats(p)&&target({kind:slot,id:this.boundActor,generation:p.generation,resource:p.resource})&&live?.storage===0&&live.slot===slot&&live.generation===p.generation&&live.resource===p.resource&&live.variant===0&&this.stationary(slot+1,p.generation))found.push(p);
  }return found;
 }
 selected(){
  if(this.selectedKey==='self')return target({kind:3,id:this.world?.player?.entity_id,generation:0,resource:0})?{kind:3,id:this.world.player.entity_id,generation:0,resource:0}:null;
  const p=this.available().find(p=>'pet'+p.slot===this.selectedKey);return p?{kind:p.slot,id:this.world.player.entity_id,generation:p.generation,resource:p.resource}:null;
 }
 stationary(slot,generation){const m=this.v.live.motion?.get(slot);return m?.slot===slot&&m.generation===generation&&(slot===0&&!Object.hasOwn(m,'motion_revision')||int(m.motion_revision,Number.MAX_SAFE_INTEGER))&&m.position_valid===true&&m.position_requires_resync!==true&&cell(m.cell)&&cell(m.target)&&m.cell.every((n,i)=>n===m.target[i])?m:null}
 targetName(t){if(t?.kind===3)return '本人';const p=this.world?.pets?.['0:'+t?.kind];return '出战槽 '+(t.kind+1)+' · '+(typeof p?.name==='string'?p.name:'宠物 '+t.resource)}
 learned(){return capability(this.capability)&&this.world?.skills_snapshot_complete===true&&Array.isArray(this.world.skills)&&this.world.skills.filter(r=>r?.skill===25).length===1&&this.world.skills.some(r=>r?.skill===25&&r.level===this.capability.level)}
 getProfile(){return this.v.live.ready&&this.bound()&&this.learned()?copy(this.capability):null}
 ownerEffects(){const x=this.world?.skill_effects;return effects(x,this.v.live.epoch,this.world?.player?.entity_id)?x:null}
 preimage(){const e=this.selected()?.kind===3?this.ownerEffects():null;return {complete:e?.complete===true,effects:e?e.effects.filter(r=>[8,15].includes(r.effect)):[]}}
 gate(){
  const w=this.world,p=w?.player,t=this.selected();
  if(!this.v.live.ready||!this.bound()||!int(this.v.live.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(p?.entity_id,1023))return '等待当前连接同步。';
  if(this.flight)return '请等待此次解毒术结果；结果未明时不会重发。';
  if(!capability(this.capability))return '当前解毒术配置能力未确认，暂不能施放。';
  if(!this.learned())return '需完整同步本人已学解毒术等级及对应配置。';
  if(!stats(p))return '等待存活角色的完整 HP、MP 同步。';
  const cooldown=root.ownerSkillCooldown?.reason(w);if(cooldown)return cooldown;
  if(p.stats[11]<this.capability.mp_cost)return `解毒术需要主人 ${this.capability.mp_cost} MP，当前 MP 不足。`;
  if(!t)return '请选择本人或当前完整同步且存活的自有出战宠物。';
  const owner=this.stationary(0,0),dest=t.kind===3?owner:this.stationary(t.kind+1,t.generation);
  if(!owner||!dest||this.v.live.pending?.size)return '等待主人与目标的权威静止位置。';
  if(Math.max(...owner.cell.map((n,i)=>Math.abs(n-dest.cell[i])))>8)return '目标宠物距离超过 8 格；请正常移动后重新选择。';
  if(w.combat?.target)return '请先停止普通攻击，再选择解毒术。';
  const e=this.ownerEffects();if(e?.complete!==true)return '本人效果状态未知，等待完整效果表同步。';
  if(t.kind===3&&e.effects.some(r=>r.effect===10))return '本人效果槽 10 已占用，当前有限流程暂不支持此组合。';
  if(typeof this.v.ownerCleanseGate!=='function')return '等待操作状态同步。';
  const shared=this.v.ownerCleanseGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 motionStamp(t){return JSON.stringify([this.stationary(0,0),t.kind===3?null:this.stationary(t.kind+1,t.generation)].map(m=>m?{cell:m.cell,target:m.target,motion_revision:m.motion_revision}:null))}
 select(){
  if(this.gate())return false;const t=this.selected();
  this.preview={...this.context(),target:copy(t),mp:this.world.player.stats[11],level:this.capability.level,cost:this.capability.mp_cost,name:this.targetName(t),effects:copy(this.preimage()),motion:this.motionStamp(t)};this.note='';this.paint();return true;
 }
 previewValid(){const s=this.preview,t=this.selected(),e=this.preimage();return !!s&&!root.ownerSkillCooldown?.reason(this.world)&&this.current(s)&&capability(this.capability)&&s.level===this.capability.level&&s.cost===this.capability.mp_cost&&sameTarget(s.target,t)&&s.mp===this.world.player?.stats?.[11]&&this.learned()&&stats(this.world.player)&&s.motion===this.motionStamp(t)&&s.effects.complete===e.complete&&sameRows(s.effects.effects,e.effects)&&!this.gate()}
 cancel(){this.preview=null;this.note=this.flight?'已收起预览；已发送的解毒术不能撤销。':'已取消预览，未发送技能请求。';this.paint()}
 sameIntent(a,b){return a.epoch===b.epoch&&a.request_id===b.request_id&&sameTarget(a.target,b.target)&&a.mp===b.expected.mp&&a.level===b.level&&a.cost===b.expected.cost}
 currentTarget(t){const p=this.world?.pets?.['0:'+t.kind],live=this.v.live.ownerPets?.['0:'+t.kind];return t.id===this.world?.player?.entity_id&&(t.kind===3||[p,live].every(r=>r?.storage===0&&r.slot===t.kind&&r.generation===t.generation&&r.resource===t.resource))}
 applyOperation(op){
  if(!receipt(op)||op.epoch!==this.v.live.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation,same=old?.request_id===op.request_id;
  if(same&&!progresses(old,op))return false;
  if(!same&&!this.flight&&!this.currentTarget(op.target))return false;
  if(same&&old.status==='confirmed'){
   if(!this.currentTarget(op.target)||sameRows(old.ended_effects_observed,op.ended_effects_observed))return false;
   // A late end observation updates the receipt, not a newer unsent preview.
   this.operation=copy(op);return true;
  }
  if(old&&!same){if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  this.operation=copy(op);this.preview=null;this.note='';
  this.flight=unresolved(op)?{...this.context(),request_id:op.request_id,target:copy(op.target),mp:op.expected.mp,level:op.level,cost:op.expected.cost}:null;return true;
 }
 needsRefresh(op){return unresolved(op)&&(op.status!=='pending'||op.mp_observed||op.success_observed)}
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||generation!==this.v.live.generation)return;
  if(this.boundEpoch===state.epoch&&this.boundStream===generation&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const hasContext=typeof state.world?.map==='string'&&!!state.world.map&&int(state.world.player?.entity_id,1023);
  const same=this.boundEpoch===state.epoch&&(!hasContext||this.boundMap===state.world.map&&this.boundActor===state.world.player.entity_id);
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.preview=null;this.note='';
  if(hasContext){this.boundMap=this.world.map;this.boundActor=this.world.player.entity_id}
  this.capability=capability(state.owner_cleanse_capability)?copy(state.owner_cleanse_capability):null;
  this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:(this.v.live.lastId||0);
  if(!same){for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.operation=null;this.previousOperation=null;this.refreshed.clear();this.selectedKey='self'}
  const op=this.world?.skill_operation;
  if(op?.prior_session===true){if(receipt(op)&&op.epoch<state.epoch&&op.status!=='pending')this.previousOperation=copy(op)}
  else if(hasContext&&op)this.applyOperation(op);
  this.paint();if(this.needsRefresh(this.operation))void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const key=token.epoch+':'+token.request_id,waiting=()=>token.epoch===this.v.live.epoch&&this.flight?.request_id===token.request_id;
  if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  let c=this.context();try{const read=this.v.live.refresh();c=this.context();await read}catch{if(this.current(c)&&waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复施放。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.previewValid())return;
  const token={...this.preview,request_id:crypto.randomUUID()},body={epoch:token.epoch,request_id:token.request_id,expected:{skill:25,level:token.level,mp:token.mp},target:copy(token.target)};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note='解毒术请求发送中，等待服务器确认；不会预扣 HP 或 MP。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/skill/owner-cleanse',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note='网关未提交此次解毒术，请核对状态后重新选择。'}
    else if(!error?.serverRejected){this.note='解毒术结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }
  this.paint();if(refresh)await this.refreshOnce(token);
 }
 event(e,generation=this.v.live.generation){
  if(!object(e)||generation!==this.v.live.generation||e.stream!==undefined&&e.stream!==generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId))return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,generation);return}
  if(e.type==='phase'&&e.phase!=='online'){if(e.id!==undefined)this.eventId=e.id;this.clear();return}
  if(!this.bound()||!this.v.live.ready)return;
  if(e.type==='skills_state'){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   if(Object.hasOwn(e,'owner_cleanse_capability'))this.capability=capability(e.owner_cleanse_capability)?copy(e.owner_cleanse_capability):null;
  }
  if(e.type==='skill_operation'){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;const changed=this.applyOperation(e.operation);this.paint();if(changed&&this.needsRefresh(this.operation))void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;this.paint();
 }
 describe(op){
  let text=`${op.level} 级解毒术记录（${op.expected.cost} MP）：`+labels[op.status];
  const matched=op.expected_effects_ended_observed;
  text+=matched.length?' 写后已观察精确前像毒槽结束：'+matched.map(r=>r.skill+':'+r.effect).join('、')+'。':' 尚无精确前像毒槽结束证据。';
  if(op.ended_effects_observed.length)text+=' 写后原始结束观察：'+op.ended_effects_observed.map(r=>r.skill+':'+r.effect).join('、')+'。';
  if(op.expected_effects_all_ended_observed)text+=' 已观察全部已知前像毒槽结束；不等于证明本次施放导致结束。';
  if(!op.effects_complete)text+=' 目标效果表不完整，仅为部分观察，不能确认全部毒槽已清空。';
  else if(!op.expected.effects.length)text+=' 写前无已知可清毒槽，施放确认只表示消费成功。';
  text+=' 自然到期仍可能；25:10 不是清毒证据，效果 9 不在清除范围。';
  if(op.raw_result===0||op.raw_result===14)text+=` 结果 ${op.raw_result} 不作解除确认，请同步核对。`;
  return text;
 }
 paint(){
  const pets=this.available(),choice=this.$('target');
  const signature=JSON.stringify(pets.map(p=>[p.slot,p.generation,p.resource,p.name]));
  if(signature!==this.choiceSignature){this.choiceSignature=signature;const self=document.createElement('option');self.value='self';self.textContent='本人';const opts=pets.map(p=>{const o=document.createElement('option');o.value='pet'+p.slot;o.textContent=this.targetName({kind:p.slot,resource:p.resource});return o});choice.replaceChildren(self,...opts)}
  // A removed pet must never silently fall back to self for an existing choice.
  choice.value=this.selectedKey;choice.disabled=!this.bound()||!this.v.live.ready||!!this.flight;
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='目标、技能、MP、效果、位置或连接已变化，请重新选择。'}
  const gate=this.gate(),p=this.preview,op=this.bound()?this.operation:null,e=p?.effects||this.preimage();
  this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  const known=e.effects.length?'已知可清毒槽：'+e.effects.map(r=>r.skill+':'+r.effect).join('、')+'。'+(e.complete?'':'其余毒槽状态未知，效果表不完整。'):e.complete?'无已知可清毒槽，仍会消耗 MP。':'毒槽状态未知；无完整效果表，不能宣称无毒或全清。';
  this.$('preview').textContent=p?`已选择 ${p.name}。${p.level} 级解毒术消耗主人 ${p.cost} MP（当前 ${p.mp}）。${known} 仅清效果 8/15，保留 9；无毒也可消费成功。`:`选择本人或自有存活出战宠后预览，再确认施放；取消不会发送请求。${known}`;
  const history=this.bound()&&this.previousOperation?'上次解毒术记录：'+this.describe(this.previousOperation)+' 此记录不确认当前施放。':'';
  const current=this.getProfile();
  this.$('status').textContent=[op?this.describe(op):history,op&&!this.currentTarget(op.target)?'此为此前目标的历史收据，不归属于当前替换宠物。':'',this.note,gate,current?`当前已学 ${current.level} 级，消耗 ${current.mp_cost} MP，范围 ${current.max_distance} 格，共享冷却 ${current.cooldown_ms/1000} 秒；射线与目标条件由服务器最终判定。`:''].filter(Boolean).join(' ');
 }

}
root.OwnerCleanseUI=OwnerCleanseUI;
if(typeof module==='object'&&module.exports)module.exports=OwnerCleanseUI;
})(typeof window==='object'?window:globalThis);
