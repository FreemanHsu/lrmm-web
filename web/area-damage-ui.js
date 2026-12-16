/* Fixed learned skill 13/lv1–2 -> the current monster as area center. Receipts never mutate HP or MP. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
// T875 original rules + T876 fixed two-level configuration.
const profile=level=>level===1?{cost:70,cooldown:6000}:level===2?{cost:100,cooldown:4500}:null;
const capability=x=>exact(x,['skill','level','target','mp_cost','max_distance','target_range','cooldown_ms','duration_ms'])&&x.skill===13&&!!profile(x.level)&&x.target==='monster'&&x.mp_cost===profile(x.level).cost&&x.max_distance===8&&x.target_range===4&&x.cooldown_ms===profile(x.level).cooldown&&x.duration_ms===0;
const monsterIdentity=(x,maxId)=>exact(x,['key','resource','entry_generation'])&&typeof x.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(x.key)&&Number(x.key.slice(2))<=maxId&&int(x.resource)&&x.resource>0&&int(x.entry_generation,Number.MAX_SAFE_INTEGER)&&x.entry_generation>0;
// Request centers keep the 10-bit limit; 95 result identities carry 13 bits.
const target=x=>monsterIdentity(x,1023),resultTarget=x=>monsterIdentity(x,8191);
const identity=x=>({key:x.key,resource:x.resource,entry_generation:x.entry_generation});
const sameTarget=(a,b)=>!!a&&!!b&&['key','resource','entry_generation'].every(k=>a[k]===b[k]);
const cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>int(n,255));
const stationary=x=>cell(x?.cell)&&cell(x?.target)&&x.cell.every((n,i)=>n===x.target[i]);
// Static 6A/6B entries carry cell only; moving 6C/78 carry target/deadline.
const stationaryMonster=x=>stationary(x)||cell(x?.cell)&&!Object.hasOwn(x,'target')&&!Object.hasOwn(x,'deadline');
const unresolved=op=>op&&!['confirmed','rejected','failed'].includes(op.status);
const labels={failed:'服务器已判定此次爆裂火焰随机失败：没有造成技能伤害，未扣 MP，共享冷却仍已开始。',pending:'爆裂火焰已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认爆裂火焰：主人 MP 扣费与区域施放回复均已观察。',rejected:'服务器拒绝了此次爆裂火焰，请核对状态后重新选择。',unconfirmed:'爆裂火焰结果未完整确认，请同步当前连接；不会自动重发。',conflict:'爆裂火焰结果存在差异，请同步当前连接；不会自动重发。'};
const refusals={2:'主人 MP 不足。',3:'目标距离不满足要求。',4:'共享冷却尚未结束。',5:'关系或目标条件不满足。',6:'当前禁止施放。',7:'目标不可用。',8:'地图或射线条件不满足。',9:'技能不可用，需恢复技能状态。'};
function result(row,op){
 if(!exact(row,['kind','id','raw_result','value','target','death_observed','damage_applied'])||!int(row.kind,4)||!int(row.id,8191)||!int(row.raw_result,255)||
  !(row.target===null||row.kind===4&&resultTarget(row.target)&&row.target.key==='4:'+row.id)||
  typeof row.death_observed!=='boolean'||typeof row.damage_applied!=='boolean')return false;
 // Later alarms can change the total result; keep the first observed 95 values.
 const supported=op.area_observed&&row.kind===4;
 const diagnostic=op.status==='unconfirmed'&&op.raw_result===1&&!op.area_observed&&row.kind===4;
 if(diagnostic&&row.raw_result===1){if(row.value!==null&&!int(row.value))return false}
 else if(diagnostic&&row.raw_result===14){if(row.value!==null&&row.value!==0)return false}
 else if(supported&&row.raw_result===1){if(!int(row.value))return false}
 else if(supported&&row.raw_result===14){if(row.value!==0)return false}
 else if(row.value!==null)return false;
 return (!row.death_observed||!!row.target)&&(!row.damage_applied||!!row.target&&supported&&row.raw_result===1&&op.area_observed);
}
function receipt(op){
 const keys=['kind','request_id','skill','level','target','expected','status','mp_observed','area_observed','results','epoch'];
 if(object(op))for(const k of ['raw_result','prior_session','started_ms','failure_reason'])if(Object.hasOwn(op,k))keys.push(k);
 return exact(op,keys)&&op.kind==='area_damage'&&op.skill===13&&!!profile(op.level)&&target(op.target)&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)&&int(op.epoch,Number.MAX_SAFE_INTEGER)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&
  exact(op.expected,['mp','cost'])&&int(op.expected.mp)&&op.expected.mp>=profile(op.level).cost&&op.expected.cost===profile(op.level).cost&&
  ['mp_observed','area_observed'].every(k=>typeof op[k]==='boolean')&&
  Array.isArray(op.results)&&op.results.length<=65535&&op.results.every(r=>result(r,op))&&
  (!Object.hasOwn(op,'prior_session')||typeof op.prior_session==='boolean')&&(!Object.hasOwn(op,'started_ms')||Number.isFinite(op.started_ms)&&op.started_ms>=0)&&
  (!Object.hasOwn(op,'raw_result')||int(op.raw_result,255))&&
  (op.status!=='pending'||op.results.length===0||op.area_observed)&&
  (op.status!=='confirmed'||op.mp_observed&&op.area_observed&&op.raw_result===1&&op.results.every(r=>[1,14].includes(r.raw_result))&&new Set(op.results.map(r=>r.kind+':'+r.id)).size===op.results.length)&&
  (!Object.hasOwn(op,'failure_reason')||op.status==='failed'&&op.failure_reason==='random_failure')&&
  (op.status!=='failed'||op.raw_result===0&&op.failure_reason==='random_failure'&&!op.area_observed&&!op.mp_observed&&op.results.length===0)&&
  (op.status!=='rejected'||[2,3,4,5,6,7,8].includes(op.raw_result)&&!op.area_observed&&!op.mp_observed&&op.results.length===0);
}
function stats(p){const s=p?.stats;return Array.isArray(s)&&s.length===14&&s.every(n=>int(n))&&s[10]>0&&s[10]<=s[12]&&s[11]<=s[13]&&p.hp===s[10]&&p.max_hp===s[12]&&p.status!==1}
class AreaDamageUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('area-damage-'+id);this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();this.clear();
  this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.capability=null;this.preview=null;this.note='等待爆裂火焰状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 selected(){
  const chosen=typeof this.v.getTarget==='function'?this.v.getTarget():null,current=this.world?.entities?.[chosen?.key];
  return current&&sameTarget(chosen,current)&&target(identity(current))&&current.kind===4&&current.id===Number(current.key.slice(2))?current:null;
 }

 name(p){const catalog=typeof GAME_CATALOG==='object'?GAME_CATALOG:root.GAME_CATALOG;return typeof p.name==='string'?p.name:catalog?.monsters?.[p.resource]?.name||'怪物 '+p.resource}
 learned(){return capability(this.capability)&&this.world?.skills_snapshot_complete===true&&Array.isArray(this.world.skills)&&this.world.skills.filter(r=>r?.skill===13).length===1&&this.world.skills.some(r=>r?.skill===13&&r.level===this.capability.level)}
 // Read-only source for host titles/quickbar; deliberately independent of shared gate.
 getProfile(){return this.v.live.ready&&this.bound()&&this.learned()?copy(this.capability):null}
 gate(){
  const w=this.world,p=w?.player,m=this.selected();
  if(!this.v.live.ready||!this.bound()||!int(this.v.live.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(p?.entity_id,8191))return '等待当前连接同步。';
  if(this.flight)return '请等待此次爆裂火焰结果；结果未明时不会重发。';
  const cooldown=root.ownerSkillCooldown?.reason(w);if(cooldown)return cooldown;
  if(!capability(this.capability))return '当前爆裂火焰配置能力未确认，暂不能施放。';
  if(!this.learned())return '需完整同步本人已学爆裂火焰等级及对应配置。';
  if(!stats(p))return '等待存活角色的完整 HP、MP 同步。';
  if(p.stats[11]<this.capability.mp_cost)return `爆裂火焰需要主人 ${this.capability.mp_cost} MP，当前 MP 不足。`;
  if(!m||!int(m.hp)||m.hp===0||!int(m.max_hp)||m.hp>m.max_hp||m.status===1)return '请在地图或怪物列表选择当前存活的怪物。';
  const owner=this.v.live.motion?.get(0);
  if(owner?.slot!==0||owner.generation!==0||owner.position_valid!==true||owner.position_requires_resync===true||!stationary(owner)||!stationaryMonster(m)||this.v.live.pending?.size)return '等待主人与目标怪物的权威静止位置。';
  if(Math.max(...owner.cell.map((n,i)=>Math.abs(n-m.cell[i])))>8)return '目标怪物距离超过 8 格；请正常移动后重新选择。';
  if(w.combat?.target)return '请先停止普通攻击，再选择爆裂火焰。';
  if(typeof this.v.areaDamageGate!=='function')return '等待操作状态同步。';
  const shared=this.v.areaDamageGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 select(){
  if(this.gate())return false;const p=this.selected();
  this.preview={...this.context(),position:this.positionStamp(p),target:identity(p),mp:this.world.player.stats[11],level:this.capability.level,cost:this.capability.mp_cost,name:this.name(p)};this.note='';this.paint();return true;
 }
 positionStamp(p){
  const owner=this.v.live.motion?.get(0),center=p;
  return JSON.stringify([owner,center].map(m=>[m?.cell,m?.target,m?.motion_revision,m?.position_valid,m?.position_requires_resync]));
 }
 previewValid(){const s=this.preview,p=this.selected();return !!s&&this.current(s)&&capability(this.capability)&&s.level===this.capability.level&&s.cost===this.capability.mp_cost&&sameTarget(s.target,p)&&s.position===this.positionStamp(p)&&!this.v.live.pending?.size&&!root.ownerSkillCooldown?.reason(this.world)&&s.mp===this.world.player?.stats?.[11]&&this.learned()&&p.hp>0&&p.status!==1}
 cancel(){this.preview=null;this.note=this.flight?'已收起预览；已发送的爆裂火焰不能撤销。':'已取消预览，未发送技能请求。';this.paint()}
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
 needsRefresh(op){return unresolved(op)&&op.status!=='pending'}
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const hasContext=typeof state.world?.map==='string'&&!!state.world.map&&int(state.world.player?.entity_id,8191);
  const same=this.boundEpoch===state.epoch&&(!hasContext||this.boundMap===state.world.map&&this.boundActor===state.world.player.entity_id);
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.preview=null;this.note='';
  if(hasContext){this.boundMap=this.world.map;this.boundActor=this.world.player.entity_id}
  this.capability=capability(state.area_damage_capability)?copy(state.area_damage_capability):null;
  this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:(this.v.live.lastId||0);
  if(!same){for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.operation=null;this.previousOperation=null;this.refreshed.clear()}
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
  const token={...this.preview,request_id:crypto.randomUUID()},body={epoch:token.epoch,request_id:token.request_id,expected:{skill:13,level:token.level,mp:token.mp},target:copy(token.target)};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note='爆裂火焰请求发送中，等待服务器确认；不会预扣 HP 或 MP。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/skill/area-damage',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id){
    if(this.v.live.waitForAreaReceipt&&receipt(result)&&!result.prior_session&&this.sameIntent(token,result)&&
       ['pending','confirmed'].includes(result.status)){
     this.v.live.waitForAreaReceipt(()=>{if(this.current(token))void this.refreshOnce(token)});
    }else if(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending')refresh=true;
   }
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note='网关未提交此次爆裂火焰，请核对状态后重新选择。'}
    else if(!error?.serverRejected){this.note='爆裂火焰结果未明，正在同步；不会自动重发。';refresh=true}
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
   if(Object.hasOwn(e,'area_damage_capability'))this.capability=capability(e.area_damage_capability)?copy(e.area_damage_capability):null;
  }
  if(e.type==='skill_operation'){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;const changed=this.applyOperation(e.operation);this.paint();if(changed&&this.needsRefresh(this.operation))void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;this.paint();
 }
 describe(op){
  let text=`${op.level} 级爆裂火焰记录（本级需 ${op.expected.cost} MP）：`+labels[op.status];
  if(op.status==='confirmed')text+=' 已处理此次施放；各对象的服务器伤害与抵挡分别列出。';
  else if(op.status==='failed')return text;
  else if(op.raw_result===0)text+=' 收到服务器结果码0；本记录仍需同步核对，不能据此覆盖已观察的伤害或扣费。';
  else if(op.raw_result===14)text+=' 服务器报告抵挡结果；MP 与共享冷却需按权威状态核对。';
  else if(refusals[op.raw_result])text+=' '+refusals[op.raw_result];
  return text;
 }
 describeResults(op,history=false){
  if(!op)return '等待服务器区域结果；预览不预测命中名单。';
  if(op.status==='failed')return '随机失败，无区域伤害对象；未扣 MP，共享冷却仍已开始。';
  if(!op.results.length)return op.area_observed?'服务器返回 0 个对象；此次施放仍可能扣费。':'尚无区域对象结果；不能据此认定拒绝或未扣费。';
  return op.results.map((r,i)=>{
   const current=!history&&r.target&&sameTarget(r.target,this.world?.entities?.[r.target.key]);
   const identityText=current?this.name(this.world.entities[r.target.key]):r.target?this.name({resource:r.target.resource}):'未识别对象';
   const meaning=r.raw_result===1?(r.value===null?'服务器结果1（伤害值未支持）':`服务器伤害 ${r.value}（非净 HP 减少量）`):r.raw_result===14?(r.kind===4&&r.value===null?'服务器结果14（抵挡数值异常，未确认）':'抵挡'):'未知服务器结果 '+r.raw_result;
   const death=r.death_observed?'；已观察该代死亡，不归因此次技能':'';
   const applied=r.damage_applied?'；生命显示已按该次伤害同步':'';
   return `${i+1}. ${identityText}（${r.kind}:${r.id}）：${meaning}；${current?'归属当前怪物':'未归属当前实体，不能凭编号认领新代'}${death}${applied}。`;
  }).join('\n')+'\n名单与逐行数值以服务器回复为准；未出现的对象不代表被拒绝。';
 }
 paint(){
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='目标、位置、技能、MP 或连接已变化，请重新选择。'}
  const gate=this.gate(),p=this.preview,m=this.bound()?this.selected():null,op=this.bound()?this.operation:null;
  this.$('target').textContent=m?`${this.name(m)} · HP ${m.hp}/${m.max_hp}${m.status===1||m.hp===0?' · 已死亡':''}`:'请在地图或怪物列表选择目标。';
  this.$('state').textContent=!m?'未选择当前怪物。':m.status===1||m.hp===0?'所选怪物已死亡；死亡本身不确认此次施放。':'当前怪物生命以服务器状态为准；预览不预测伤害或命中名单。';
  this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`已选择 ${p.name}，当前 HP ${m.hp}/${m.max_hp}。${p.level} 级爆裂火焰消耗主人 ${p.cost} MP（当前 ${p.mp}）；施放结果与扣费以服务器为准。`:'选择目标后预览，再确认施放；取消不会发送请求。';
  const oldTarget=op&&!sameTarget(op.target,this.world?.entities?.[op.target.key]);
  const history=this.bound()&&this.previousOperation?'上次爆裂火焰记录：'+this.describe(this.previousOperation)+' 此记录不确认当前施放。':'';
  const current=this.getProfile();
  this.$('title').textContent=current?`${current.level} 级爆裂火焰 · ${current.mp_cost} MP`:'爆裂火焰';
  this.$('results').textContent=this.describeResults(op||(this.bound()?this.previousOperation:null),!op);
  this.$('status').textContent=[op?this.describe(op):history,oldTarget?'此为此前所选怪物的历史收据，不归属于当前同编号怪物。':'',this.note,gate,current?`当前已学 ${current.level} 级，消耗 ${current.mp_cost} MP，中心距离 ${current.max_distance} 格，原目标周围范围参数 ${current.target_range}（服务器决定对象名单），共享冷却 ${current.cooldown_ms/1000} 秒；射线与目标条件由服务器最终判定。`:''].filter(Boolean).join(' ');
 }
}
root.AreaDamageUI=AreaDamageUI;
if(typeof module==='object'&&module.exports)module.exports=AreaDamageUI;
})(typeof window==='object'?window:globalThis);
