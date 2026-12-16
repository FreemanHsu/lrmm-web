/* Learned skill 8/lv1..5 -> the current monster. Receipts never mutate HP or MP. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
// T749 original rows + t752-target-skill-family-config-01 current configuration.
const profiles=Object.freeze([[15,5500],[25,5000],[35,4500],[50,4000],[65,3500]].map(Object.freeze));
const profile=level=>int(level,5)&&level>0?profiles[level-1]:null;
const capability=x=>exact(x,['skill','level','target','mp_cost','max_distance','cooldown_ms'])&&x.skill===8&&!!profile(x.level)&&x.target==='monster'&&x.mp_cost===profile(x.level)[0]&&x.max_distance===8&&x.cooldown_ms===profile(x.level)[1];
const target=x=>exact(x,['key','resource','entry_generation'])&&typeof x.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(x.key)&&Number(x.key.slice(2))<=1023&&int(x.resource)&&x.resource>0&&int(x.entry_generation,Number.MAX_SAFE_INTEGER)&&x.entry_generation>0;
const identity=x=>({key:x.key,resource:x.resource,entry_generation:x.entry_generation});
const sameTarget=(a,b)=>!!a&&!!b&&['key','resource','entry_generation'].every(k=>a[k]===b[k]);
const cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>int(n,255));
const stationary=x=>cell(x?.cell)&&cell(x?.target)&&x.cell.every((n,i)=>n===x.target[i]);
// Static 6A/6B entries carry cell only; moving 6C/78 carry target/deadline.
const stationaryMonster=x=>stationary(x)||cell(x?.cell)&&!Object.hasOwn(x,'target')&&!Object.hasOwn(x,'deadline');
const distance=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i])));
const revision=n=>int(n,Number.MAX_SAFE_INTEGER);
const unresolved=op=>op&&!['confirmed','rejected'].includes(op.status);
const labels={pending:'火球术已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认火球术：主人 MP 扣费与施放成功回复均已观察。',rejected:'服务器拒绝了此次火球术，请核对状态后重新选择。',unconfirmed:'火球术结果未完整确认，请同步当前连接；不会自动重发。',conflict:'火球术结果存在差异，请同步当前连接；不会自动重发。'};
const refusals={2:'主人 MP 不足。',3:'目标距离不满足要求。',4:'共享冷却尚未结束。',5:'关系或目标条件不满足。',6:'当前禁止施放。',7:'目标不可用。',8:'地图或射线条件不满足。',9:'技能不可用，需恢复技能状态。'};
function receipt(op){
 const keys=['kind','request_id','skill','level','target','expected','status','mp_observed','success_observed','death_observed','epoch'];
 if(object(op))for(const k of ['raw_result','prior_session','started_ms','damage'])if(Object.hasOwn(op,k))keys.push(k);
 return exact(op,keys)&&op.kind==='fireball'&&op.skill===8&&!!profile(op.level)&&target(op.target)&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)&&int(op.epoch,Number.MAX_SAFE_INTEGER)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&
  exact(op.expected,['mp','cost'])&&int(op.expected.mp)&&op.expected.mp>=profile(op.level)[0]&&op.expected.cost===profile(op.level)[0]&&
  ['mp_observed','success_observed','death_observed'].every(k=>typeof op[k]==='boolean')&&
  (!Object.hasOwn(op,'prior_session')||typeof op.prior_session==='boolean')&&(!Object.hasOwn(op,'started_ms')||Number.isFinite(op.started_ms)&&op.started_ms>=0)&&
  (!Object.hasOwn(op,'raw_result')||int(op.raw_result,255))&&
  (!Object.hasOwn(op,'damage')||int(op.damage)&&op.success_observed&&(op.raw_result===1||['conflict','unconfirmed'].includes(op.status)&&int(op.raw_result,255)))&&
  (op.status!=='confirmed'||op.mp_observed&&op.success_observed&&op.raw_result===1&&int(op.damage))&&
  (op.status!=='rejected'||([2,3,4,5,6,7,8].includes(op.raw_result)||op.raw_result===0&&!op.death_observed)&&!op.success_observed&&!op.mp_observed);
}
function stats(p){const s=p?.stats;return Array.isArray(s)&&s.length===14&&s.every(n=>int(n))&&s[10]>0&&s[10]<=s[12]&&s[11]<=s[13]&&p.hp===s[10]&&p.max_hp===s[12]&&p.status!==1}
class FireballUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('fireball-'+id);this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();this.clear();
  this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.capability=null;this.preview=null;this.note='等待火球术状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 selected(){
  const chosen=typeof this.v.getTarget==='function'?this.v.getTarget():null,current=this.world?.entities?.[chosen?.key];
  return current&&sameTarget(chosen,current)&&target(identity(current))&&current.kind===4&&current.id===Number(current.key.slice(2))?current:null;
 }
 name(p){const catalog=typeof GAME_CATALOG==='object'?GAME_CATALOG:root.GAME_CATALOG;return typeof p.name==='string'?p.name:catalog?.monsters?.[p.resource]?.name||'怪物 '+p.resource}
 learned(){return capability(this.capability)&&this.world?.skills_snapshot_complete===true&&Array.isArray(this.world.skills)&&this.world.skills.filter(r=>r?.skill===8).length===1&&this.world.skills.some(r=>r?.skill===8&&r.level===this.capability.level)}
 // Read-only source for host titles/quickbar; deliberately independent of shared gate.
 getProfile(){return this.v.live.ready&&this.bound()&&this.learned()?copy(this.capability):null}
 cooldown(){
  if(!this.bound()||!Number.isFinite(this.cooldownUntil)||typeof this.v.live.bridgeNow!=='function')return 0;
  return Math.max(0,Math.ceil((this.cooldownUntil-this.v.live.bridgeNow())/1000));
 }
 positionStamp(m){
  const owner=this.v.live.motion?.get(0),collision=this.world?.map_collision;
  return JSON.stringify([owner?.cell,owner?.target,owner?.motion_revision,m?.cell,m?.target,m?.motion_revision,
   this.world?.owner_motion_eligibility,collision?.revision,collision?.entry_generation]);
 }
 casterGate(){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!this.bound()||!int(this.v.live.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(p?.entity_id,8191))return '等待当前连接同步。';
  if(this.flight)return '请等待此次火球术结果；结果未明时不会重发。';
  if(!capability(this.capability))return '当前火球术配置能力未确认，暂不能施放。';
  if(!this.learned())return '需完整同步本人已学火球术等级及对应配置。';
  if(!stats(p))return '等待存活角色的完整 HP、MP 同步。';
  const cooldown=root.ownerSkillCooldown?.reason(w);if(cooldown)return cooldown;
  if(this.cooldown())return '共享冷却剩余 '+this.cooldown()+' 秒。';
  if(p.stats[11]<this.capability.mp_cost)return `火球术需要主人 ${this.capability.mp_cost} MP，当前 MP 不足。`;
  return '';
 }
 gate(){
  const blocked=this.casterGate();
  if(blocked)return blocked;
  const w=this.world,m=this.selected();
  if(!m||!int(m.hp)||m.hp===0||!int(m.max_hp)||m.hp>m.max_hp||m.status===1)return '请在地图或怪物列表选择当前存活的怪物。';
  const owner=this.v.live.motion?.get(0);
  if(this.v.live.pending?.size)return '等待移动确认后再施法。';
  const moving=!stationary(owner),proof=w.owner_motion_eligibility;
  if(owner?.slot!==0||owner.generation!==0||owner.position_valid!==true||owner.position_requires_resync===true||
     moving&&(!stationaryMonster(m)||!revision(m.motion_revision)||!revision(proof?.generation)||
              !this.v.ownerMotionEnvelope?.(owner,m)))return '主人静止位置待确认。走完并停战后，可重新入图核对位置。';
  if(!stationaryMonster(m)&&(!revision(m.motion_revision)||!cell(m.cell)||!cell(m.target)))
   return '目标移动信息待确认，请重新选择。';
  if(distance(owner.cell,m.cell)>8||m.target&&distance(owner.cell,m.target)>8)return '目标怪物距离超过 8 格；请正常移动后重新选择。';
  if(w.combat?.target)return '请先停止普通攻击，再选择火球术。';
  if(typeof this.v.fireballGate!=='function')return '等待操作状态同步。';
  const shared=this.v.fireballGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 select(){
  if(this.gate())return false;const p=this.selected();
  const motion=revision(p.motion_revision)?{target_motion_revision:p.motion_revision}:{};
  if(!stationary(this.v.live.motion.get(0)))motion.move_generation=this.world.owner_motion_eligibility.generation;
  this.preview={...this.context(),target:identity(p),motion,position:this.positionStamp(p),movingTarget:!stationaryMonster(p),mp:this.world.player.stats[11],level:this.capability.level,cost:this.capability.mp_cost,name:this.name(p)};this.note='';this.paint();return true;
 }
 previewValid(){const s=this.preview,p=this.selected();return !!s&&this.current(s)&&capability(this.capability)&&s.level===this.capability.level&&s.cost===this.capability.mp_cost&&sameTarget(s.target,p)&&s.position===this.positionStamp(p)&&s.mp===this.world.player?.stats?.[11]&&this.learned()&&p.hp>0&&p.status!==1}
 cancel(){this.preview=null;this.note=this.flight?'已收起预览；已发送的火球术不能撤销。':'已取消预览，未发送技能请求。';this.paint()}
 sameIntent(a,b){return a.epoch===b.epoch&&a.request_id===b.request_id&&sameTarget(a.target,b.target)&&a.mp===b.expected.mp&&a.level===b.level&&a.cost===b.expected.cost}
 applyOperation(op){
  if(!receipt(op)||op.epoch!==this.v.live.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||!this.sameIntent({...old.expected,level:old.level,epoch:old.epoch,request_id:old.request_id,target:old.target},op)))return false;
  if(old&&old.request_id!==op.request_id){if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  // A dead/removed/replaced monster cannot erase a receipt for its former incarnation.
  this.operation=copy(op);this.preview=null;this.note='';
  this.flight=unresolved(op)?{...this.context(),request_id:op.request_id,target:copy(op.target),mp:op.expected.mp,level:op.level,cost:op.expected.cost}:null;return true;
 }
 needsRefresh(op){return unresolved(op)&&(op.status!=='pending'||op.mp_observed||op.success_observed)}
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const hasContext=typeof state.world?.map==='string'&&!!state.world.map&&int(state.world.player?.entity_id,8191);
  const same=this.boundEpoch===state.epoch&&(!hasContext||this.boundMap===state.world.map&&this.boundActor===state.world.player.entity_id);
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.preview=null;this.note='';
  if(hasContext){this.boundMap=this.world.map;this.boundActor=this.world.player.entity_id}
  this.capability=capability(state.fireball_capability)?copy(state.fireball_capability):null;
  this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:(this.v.live.lastId||0);
  if(!same){for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.operation=null;this.previousOperation=null;this.refreshed.clear()}
  this.cooldownUntil=state.skill_cooldown_until;
  const op=this.world?.skill_operation;
  if(op?.prior_session===true){if(receipt(op)&&op.epoch<state.epoch&&op.status!=='pending')this.previousOperation=copy(op)}
  else if(hasContext&&op)this.applyOperation(op);
  this.paint();if(this.needsRefresh(this.operation))void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const key=token.epoch+':'+token.request_id,waiting=()=>token.epoch===this.v.live.epoch&&this.flight?.request_id===token.request_id;
  if(this.refreshed.has(key)||!waiting())return;
  // MP and the outcome arrive in separate events. Reopening the stream
  // between them resets the player's selection just as a monster counters.
  const live=this.v.live;
  if(live.source?.readyState===1&&(!this.operation||this.operation.status==='pending')){
   const context=this.context();
   await new Promise(resolve=>setTimeout(resolve,350));
   if(!this.current(context)||!waiting()||this.refreshed.has(key))return;
  }
  this.refreshed.add(key);
  let c=this.context();try{const read=this.v.live.refresh();c=this.context();await read}catch{if(this.current(c)&&waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复施放。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.previewValid())return;
  const token={...this.preview,request_id:crypto.randomUUID()},body={epoch:token.epoch,request_id:token.request_id,expected:{skill:8,level:token.level,mp:token.mp,...token.motion},target:copy(token.target)};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note='火球术请求发送中，等待服务器确认；不会预扣 HP 或 MP。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/skill/fireball',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note='网关未提交此次火球术，请核对状态后重新选择。'}
    else if(!error?.serverRejected){this.note='火球术结果未明，正在同步；不会自动重发。';refresh=true}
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
   if(Object.hasOwn(e,'fireball_capability'))this.capability=capability(e.fireball_capability)?copy(e.fireball_capability):null;
  }
  if(e.type==='skill_operation'){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;
   if(Number.isFinite(e.skill_cooldown_until)&&!e.operation?.prior_session)this.cooldownUntil=e.skill_cooldown_until;
   const changed=this.applyOperation(e.operation);this.paint();if(changed&&this.needsRefresh(this.operation))void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;this.paint();
 }
 describe(op){
  if(op.status==='rejected'&&op.raw_result===0)return '火球术未生效，已进入共享冷却。可以继续普通攻击。';
  let text=`${op.level} 级火球术记录（本级需 ${op.expected.cost} MP）：`+labels[op.status];
  if(op.status==='confirmed')text+=` 服务器伤害 ${op.damage}；${op.death_observed?'已观察所选怪物死亡。':'目标当前 HP 以地图同步为准。'}`;
  else if(op.raw_result===0)text+=' 服务器报告本次未生效；共享冷却可能已发生。';
  else if(op.raw_result===14)text+=' 服务器报告抵挡结果；MP 与共享冷却需按权威状态核对。';
  else if(refusals[op.raw_result])text+=' '+refusals[op.raw_result];
  return text;
 }
 paint(){
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='目标、技能、MP 或连接已变化，请重新选择。'}
  const remaining=this.cooldown();
  if(remaining&&root.ownerSkillCooldown?.world!==this.world&&this.cooldownTimer==null){
   this.cooldownTimer=setTimeout(()=>{this.cooldownTimer=null;this.paint()},Math.min(1000,Math.max(16,this.cooldownUntil-this.v.live.bridgeNow()-(remaining-1)*1000)));
  }
  const gate=this.gate(),p=this.preview,m=this.bound()?this.selected():null,op=this.bound()?this.operation:null;
  this.$('target').textContent=m?`${this.name(m)} · ${m.key} · HP ${m.hp}/${m.max_hp}${m.status===1||m.hp===0?' · 已死亡':''}`:'请在地图或怪物列表选择目标。';
  this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`已选择 ${p.name}（${p.target.key}），当前 HP ${m.hp}/${m.max_hp}。${p.level} 级火球术消耗主人 ${p.cost} MP（当前 ${p.mp}）；实际伤害与扣费以服务器为准。`:'选择目标后预览，再确认施放；取消不会发送请求。';
  const oldTarget=op&&!sameTarget(op.target,this.world?.entities?.[op.target.key]);
  const history=this.bound()&&this.previousOperation?'上次火球术记录：'+this.describe(this.previousOperation)+' 此记录不确认当前施放。':'';
  const current=this.getProfile();
  this.$('status').textContent=[op?this.describe(op):history,oldTarget?'此为此前所选怪物的历史收据，不归属于当前同编号怪物。':'',this.note,gate,current?`当前已学 ${current.level} 级，消耗 ${current.mp_cost} MP，范围 ${current.max_distance} 格，共享冷却 ${current.cooldown_ms/1000} 秒；射线与目标条件由服务器最终判定。`:''].filter(Boolean).join(' ');
 }
}
root.FireballUI=FireballUI;
if(typeof module==='object'&&module.exports)module.exports=FireballUI;
})(typeof window==='object'?window:globalThis);
