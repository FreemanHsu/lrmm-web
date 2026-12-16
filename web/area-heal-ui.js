/* Fixed learned skill 12/lv1–2, own character or active pet center. Receipts never mutate HP/MP. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
// T859 original rules + T861 current configuration; use exactly the current learned level.
const capability=x=>exact(x,['skill','level','target','mp_cost','max_distance','target_range','cooldown_ms','duration_ms'])&&x.skill===12&&[1,2].includes(x.level)&&x.target==='own_area_center'&&x.mp_cost===(x.level===1?70:100)&&x.max_distance===8&&x.target_range===4&&x.cooldown_ms===(x.level===1?6000:5000)&&x.duration_ms===0;
const target=x=>exact(x,['kind','id','generation','resource'])&&int(x.kind,3)&&int(x.id,1023)&&int(x.generation,Number.MAX_SAFE_INTEGER)&&int(x.resource)&&(x.kind===3?x.generation===0&&x.resource===0:x.generation>0&&x.resource>0);
const sameTarget=(a,b)=>!!a&&!!b&&['kind','id','generation','resource'].every(k=>a[k]===b[k]);
const unresolved=op=>op&&!['confirmed','rejected'].includes(op.status);
const labels={pending:'群体治疗术已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认群体治疗术：主人 MP、区域回复及名单内自有对象 HP 均已核实。',rejected:'服务器拒绝了此次群体治疗术，请核对状态后重新选择。',unconfirmed:'群体治疗术结果未完整确认，请同步当前连接；不会自动重发。',conflict:'群体治疗术结果存在差异，请同步当前连接；不会自动重发。'};
const refusals={2:'主人 MP 不足。',3:'目标距离不满足要求。',4:'共享冷却尚未结束。',5:'关系或目标条件不满足。',6:'当前禁止施放。',7:'目标不可用。',8:'地图或射线条件不满足。',9:'技能不可用，需恢复技能状态。'};
function result(row,owner){
 if(!exact(row,['kind','id','raw_result','value','target','hp_observed'])||!int(row.kind,4)||!int(row.id,8191)||!int(row.raw_result,255)||!int(row.value))return false;
 const own=row.kind<=3&&row.id===owner;
 if(row.target===null)return row.hp_observed===null; // Unknown own identities remain unconfirmed, never foreign.
 return own&&target(row.target)&&row.target.kind===row.kind&&row.target.id===row.id&&typeof row.hp_observed==='boolean';
}
function receipt(op){
 const keys=['kind','request_id','skill','level','target','expected','status','mp_observed','area_observed','results','epoch'];
 if(object(op))for(const k of ['raw_result','prior_session','started_ms'])if(Object.hasOwn(op,k))keys.push(k);
 return exact(op,keys)&&op.kind==='area_heal'&&op.skill===12&&[1,2].includes(op.level)&&target(op.target)&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)&&int(op.epoch,Number.MAX_SAFE_INTEGER)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&
  exact(op.expected,['mp','cost'])&&int(op.expected.mp)&&op.expected.cost===(op.level===1?70:100)&&op.expected.mp>=op.expected.cost&&
  ['mp_observed','area_observed'].every(k=>typeof op[k]==='boolean')&&
  Array.isArray(op.results)&&op.results.length<=65535&&op.results.every(r=>result(r,op.target.id)&&(r.target===null||r.kind!==op.target.kind||sameTarget(r.target,op.target)))&&
  (!Object.hasOwn(op,'prior_session')||typeof op.prior_session==='boolean')&&(!Object.hasOwn(op,'started_ms')||Number.isFinite(op.started_ms)&&op.started_ms>=0)&&
  (!Object.hasOwn(op,'raw_result')||int(op.raw_result,255))&&
  (op.status!=='confirmed'||op.mp_observed&&op.area_observed&&op.raw_result===1&&op.results.every(r=>r.kind<4&&r.raw_result===1&&(r.id!==op.target.id||r.target!==null&&r.hp_observed===true))&&new Set(op.results.map(r=>r.kind+':'+r.id)).size===op.results.length)&&
  (op.status!=='rejected'||[2,4,6].includes(op.raw_result)&&!op.area_observed&&!op.mp_observed&&op.results.length===0);
}
function stats(p){const s=p?.stats;return Array.isArray(s)&&s.length===14&&s.every(n=>int(n))&&s[10]>0&&s[10]<=s[12]&&s[11]<=s[13]&&p.hp===s[10]&&p.max_hp===s[12]&&p.status!==1}
class AreaHealUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('area-heal-'+id);this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();this.clear();
  this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
  this.$('target').onchange=()=>{this.selectedKey=this.$('target').value;this.preview=null;this.note='';this.paint()};
 }
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.capability=null;this.preview=null;this.selectedKey='3';this.note='等待群体治疗术状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 identity(kind){
  const id=this.world?.player?.entity_id,p=this.world?.pets?.['0:'+kind];
  const t=kind===3?{kind,id,generation:0,resource:0}:p?.storage===0&&p.slot===kind?{kind,id,generation:p.generation,resource:p.resource}:null;
  return target(t)?t:null;
 }
 currentTarget(t){return target(t)&&sameTarget(t,this.identity(t.kind))}
 available(){
  const rows=[];if(this.identity(3)&&stats(this.world.player))rows.push({target:this.identity(3),row:this.world.player});
  if(this.world?.pets_snapshot_complete===true&&object(this.world.pets))for(let kind=0;kind<3;kind++){
   const p=this.world.pets['0:'+kind],t=this.identity(kind);if(t&&p.stats_current===true&&stats(p))rows.push({target:t,row:p});
  }
  return rows;
 }
 selected(){return this.available().find(p=>String(p.target.kind)===this.selectedKey)||null}
 name(p){return p.target.kind===3?'本人':`出战槽 ${p.target.kind+1} · ${typeof p.row.name==='string'?p.row.name:'宠物 '+p.target.resource}`}
 stationary(slot,generation){
  const m=this.v.live.motion?.get(slot),cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>int(n,255));
  return m?.slot===slot&&m.generation===generation&&m.position_valid===true&&m.position_requires_resync!==true&&cell(m.cell)&&cell(m.target)&&m.cell.every((n,i)=>n===m.target[i])?m.cell:null;
 }
 // Normal skill/quickbar entry opens a preview; changing the select alone never submits.
 selectTarget(kind=3){
  if(!int(kind,3)||this.flight)return false;
  this.selectedKey=String(kind);this.preview=null;this.note='';this.paint();return this.select();
 }
 learned(){return capability(this.capability)&&this.world?.skills_snapshot_complete===true&&Array.isArray(this.world.skills)&&this.world.skills.filter(r=>r?.skill===12).length===1&&this.world.skills.some(r=>r?.skill===12&&r.level===this.capability.level)}
 // Read-only source for host titles/quickbar; deliberately independent of shared gate.
 getProfile(){return this.v.live.ready&&this.bound()&&this.learned()?copy(this.capability):null}
 gate(){
  const w=this.world,p=w?.player,m=this.selected();
  if(!this.v.live.ready||!this.bound()||!int(this.v.live.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(p?.entity_id,1023))return '等待当前连接同步。';
  if(this.flight)return '请等待此次群体治疗术结果；结果未明时不会重发。';
  const cooldown=root.ownerSkillCooldown?.reason(w);if(cooldown)return cooldown;
  if(!capability(this.capability))return '当前群体治疗术配置能力未确认，暂不能施放。';
  if(!this.learned())return '需完整同步本人已学群体治疗术等级及对应配置。';
  if(!stats(p))return '等待存活角色的完整 HP、MP 同步。';
  if(p.stats[11]<this.capability.mp_cost)return `群体治疗术需要主人 ${this.capability.mp_cost} MP，当前 MP 不足。`;
  if(!m)return '请选择本人或完整同步且存活的自有出战宠物。';
  const owner=this.stationary(0,0),dest=m.target.kind===3?owner:this.stationary(m.target.kind+1,m.target.generation);
  if(!owner||!dest||this.v.live.pending?.size)return '等待主人与施放中心的权威静止位置。';
  if(Math.max(...owner.map((n,i)=>Math.abs(n-dest[i])))>8)return '施放中心距离超过 8 格；请正常移动后重新选择。';
  if(w.combat?.target)return '请先停止普通攻击，再选择群体治疗术。';
  if(typeof this.v.areaHealGate!=='function')return '等待操作状态同步。';
  const shared=this.v.areaHealGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 select(){
  if(this.gate())return false;const p=this.selected();
  this.preview={...this.context(),position:this.positionStamp(p),target:copy(p.target),mp:this.world.player.stats[11],level:this.capability.level,cost:this.capability.mp_cost,name:this.name(p)};this.note='';this.paint();return true;
 }
 positionStamp(p){
  const owner=this.v.live.motion?.get(0),center=p.target.kind===3?owner:this.v.live.motion?.get(p.target.kind+1);
  return JSON.stringify([owner,center].map(m=>[m?.cell,m?.target,m?.motion_revision,m?.position_valid,m?.position_requires_resync]));
 }
 previewValid(){const s=this.preview,p=this.selected();return !!s&&this.current(s)&&capability(this.capability)&&s.level===this.capability.level&&s.cost===this.capability.mp_cost&&sameTarget(s.target,p?.target)&&s.position===this.positionStamp(p)&&!this.v.live.pending?.size&&!root.ownerSkillCooldown?.reason(this.world)&&s.mp===this.world.player?.stats?.[11]&&this.learned()&&stats(this.world.player)}
 cancel(){this.preview=null;this.note=this.flight?'已收起预览；已发送的群体治疗术不能撤销。':'已取消预览，未发送技能请求。';this.paint()}
 sameIntent(a,b){return a.epoch===b.epoch&&a.request_id===b.request_id&&sameTarget(a.target,b.target)&&a.mp===b.expected.mp&&a.level===b.level&&a.cost===b.expected.cost}
 applyOperation(op){
  if(!receipt(op)||op.target.id!==this.world?.player?.entity_id||op.epoch!==this.v.live.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||!this.sameIntent({...old.expected,level:old.level,epoch:old.epoch,request_id:old.request_id,target:old.target},op)))return false;
  if(old&&old.request_id!==op.request_id){if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  // Keep authoritative receipts after removal/replacement, but never attach them to a new incarnation.
  this.operation=copy(op);this.preview=null;this.note='';
  this.flight=unresolved(op)?{...this.context(),request_id:op.request_id,target:copy(op.target),mp:op.expected.mp,level:op.level,cost:op.expected.cost}:null;return true;
 }
 needsRefresh(op){return unresolved(op)&&op.status!=='pending'}
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const hasContext=typeof state.world?.map==='string'&&!!state.world.map&&int(state.world.player?.entity_id,1023);
  const same=this.boundEpoch===state.epoch&&(!hasContext||this.boundMap===state.world.map&&this.boundActor===state.world.player.entity_id);
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.preview=null;this.note='';
  if(hasContext){this.boundMap=this.world.map;this.boundActor=this.world.player.entity_id}
  this.capability=capability(state.area_heal_capability)?copy(state.area_heal_capability):null;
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
  const token={...this.preview,request_id:crypto.randomUUID()},body={epoch:token.epoch,request_id:token.request_id,expected:{skill:12,level:token.level,mp:token.mp},target:copy(token.target)};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note='群体治疗术请求发送中，等待服务器确认；不会预扣 HP 或 MP。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/skill/area-heal',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id){
    if(this.v.live.waitForAreaReceipt&&receipt(result)&&!result.prior_session&&this.sameIntent(token,result)&&
       ['pending','confirmed'].includes(result.status)){
     this.v.live.waitForAreaReceipt(()=>{if(this.current(token))void this.refreshOnce(token)});
    }else if(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending')refresh=true;
   }
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note='网关未提交此次群体治疗术，请核对状态后重新选择。'}
    else if(!error?.serverRejected){this.note='群体治疗术结果未明，正在同步；不会自动重发。';refresh=true}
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
   if(Object.hasOwn(e,'area_heal_capability'))this.capability=capability(e.area_heal_capability)?copy(e.area_heal_capability):null;
  }
  if(e.type==='skill_operation'){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;const changed=this.applyOperation(e.operation);this.paint();if(changed&&this.needsRefresh(this.operation))void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;this.paint();
 }
 describe(op){
  let text=`${op.level} 级群体治疗术记录（本级需 ${op.expected.cost} MP）：`+labels[op.status];
  if(op.raw_result===0)text+=' 服务器报告本次未生效；共享冷却可能已发生。';
  else if(op.raw_result===14)text+=' 服务器报告抵挡码；不能确认治疗。';
  else if(refusals[op.raw_result])text+=' '+refusals[op.raw_result];
  return text;
 }
 describeResults(op,history=false){
  if(!op)return '等待服务器区域结果；预览不预测治疗名单，未出现的对象不代表被拒绝。';
  if(!op.results.length)return op.area_observed?'服务器返回 0 个对象；MP 与施放状态以收据为准。':'尚无区域对象结果；不能据此认定拒绝或未扣费。';
  return op.results.map((r,i)=>{
   const own=r.kind<=3&&r.id===op.target.id,current=!history&&r.target&&this.currentTarget(r.target);
   const row=current?(r.kind===3?this.world.player:this.world.pets['0:'+r.kind]):null;
   const name=own?(r.kind===3?'本人':`自有出战槽 ${r.kind+1}`):`远端对象 ${r.kind}:${r.id}`;
   const meaning=r.raw_result===1?'服务器成功指示':r.raw_result===14?'服务器返回抵挡码':'未知服务器结果 '+r.raw_result;
   const hp=!own?'远端仅服务器报告，不核实其 HP':!r.target?'自有身份未归属，HP 未核实':
    (r.hp_observed?'HP 已同步':'等待 HP 观察')+(current?'；当前权威 HP '+(stats(row)&&(r.kind===3||this.world.pets_snapshot_complete===true&&row.stats_current===true)?`${row.hp}/${row.max_hp}`:'待同步'):'；历史身份，不归属于当前同槽宠物');
   return `${i+1}. ${name}：${meaning}；名义治疗值 ${r.value}（非净恢复量）；${hp}。`;
  }).join('\n')+'\n名单以服务器回复为准；不从名义值计算 HP，不补齐未出现对象。';
 }
 paint(){
  const rows=this.available(),choice=this.$('target');
  const signature=JSON.stringify(rows.map(p=>[p.target,this.name(p),p.row.hp,p.row.max_hp]));
  if(signature!==this.choiceSignature){
   this.choiceSignature=signature;const options=rows.map(p=>{const o=document.createElement('option');o.value=String(p.target.kind);o.textContent=`${this.name(p)} · HP ${p.row.hp}/${p.row.max_hp}`;return o});
   if(!options.length){const o=document.createElement('option');o.value='';o.textContent='等待本人或自有出战宠物完整同步';options.push(o)}choice.replaceChildren(...options);
  }
  choice.value=this.selectedKey;choice.disabled=!this.bound()||!this.v.live.ready||!!this.flight||!rows.length;
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='中心、位置、技能、MP 或连接已变化，请重新选择。'}
  const gate=this.gate(),p=this.preview,m=this.selected(),op=this.bound()?this.operation:null;
  this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`已选择 ${p.name} 为中心，当前 HP ${m.row.hp}/${m.row.max_hp}。${p.level} 级群体治疗术消耗主人 ${p.cost} MP（当前 ${p.mp}）；满 HP 仍消耗 MP。周边范围参数 4，实际名单、HP 与扣费以服务器为准。`:'选择本人或自有出战宠物为中心后预览，再确认施放；取消不会发送请求。';
  const oldTarget=op&&!this.currentTarget(op.target);
  const history=this.bound()&&this.previousOperation?'上次群体治疗术记录：'+this.describe(this.previousOperation)+' 此记录不确认当前施放。':'';
  const current=this.getProfile();
  this.$('results').textContent=this.describeResults(op||(this.bound()?this.previousOperation:null),!op);
  this.$('status').textContent=[op?this.describe(op):history,oldTarget?'此为此前施放中心的历史收据，不归属于当前同槽宠物。':'',this.note,gate,current?`当前已学 ${current.level} 级，消耗 ${current.mp_cost} MP，中心距离 ${current.max_distance} 格，周边范围参数 ${current.target_range}，共享冷却 ${current.cooldown_ms/1000} 秒；射线、关系及名单由服务器最终判定。`:''].filter(Boolean).join(' ');
 }

}
root.AreaHealUI=AreaHealUI;
if(typeof module==='object'&&module.exports)module.exports=AreaHealUI;
})(typeof window==='object'?window:globalThis);
