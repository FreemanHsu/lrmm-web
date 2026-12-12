/* Role growth: server values and receipts are authoritative; never predict stats. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const integer=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(o,keys)=>object(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const fields={power:[1,'力量'],quick:[2,'敏捷'],accuracy:[3,'准确'],luck:[4,'幸运']};
const stats=x=>Array.isArray(x)&&x.length===14&&x.every(n=>integer(n,65535));
const expected=x=>exact(x,['level','free_points','stats'])&&integer(x.level,65535)&&x.level>0&&integer(x.free_points,65535)&&stats(x.stats);
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const labels={pending:'已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认消耗 1 自由属性点，实际属性以同步数值为准。',unconfirmed:'结果未确认，请同步当前连接核对；不会自动重发。',conflict:'状态变化使结果无法确认，请同步当前连接核对；不会自动重发。'};
const unsettled=op=>op&&['pending','unconfirmed','conflict'].includes(op.status);
// T821 display totals. Keep receipt comparisons independent of later world changes.
function combatStats(s){
 const base=Math.floor((2*s[1]+Math.floor(s[3]/2))/5);
 return [`${s[7]+base}~${s[8]+base}`,String(s[5]+s[3]),String(s[6]+s[2])];
}
function changes(op){
 if(op.status!=='confirmed'||op.prior_session)return '';
 const values=s=>[...s.slice(1,5),...combatStats(s),s[12],s[13]];
 const before=values(op.expected.stats),after=values(op.observed.stats);
 const names=[...Object.values(fields).map(([,label])=>label),'攻击力','命中率','回避率','HP 上限','MP 上限'];
 return names.flatMap((name,i)=>before[i]===after[i]?[]:[`${name} ${before[i]} → ${after[i]}`]).join(' · ');
}
function experienceText(p){
 const u64=x=>typeof x==='string'&&/^(0|[1-9]\d{0,19})$/.test(x)&&BigInt(x)<=18446744073709551615n;
 if(!u64(p?.experience))return '经验待同步';
 const text='累计经验 '+p.experience;
 if(!u64(p.base_experience)||!u64(p.next_experience))return text;
 const [xp,base,next]=[p.experience,p.base_experience,p.next_experience].map(BigInt);
 if(xp<base||xp>=next)return text+' · 等待等级同步';
 return text+' · 距离升级还需 '+(next-xp);
}
class GrowthUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById(id);this.serial=0;this.eventId=0;
  this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded=new Set();this.refreshed=new Set();
  this.clear();
  for(const attribute of Object.keys(fields))this.$('growth-'+attribute).onclick=()=>this.choose(attribute);
  this.$('growth-confirm').onclick=()=>this.confirm();this.$('growth-cancel').onclick=()=>this.cancel();
 }
 clear(){this.serial++;this.world=null;this.choice=null;this.flight=null;this.note='等待完整入图同步。';this.paint()}
 // Local only: shared gates may read this without calling back into another UI.
 get busy(){return !!(this.choice||this.flight||this.request||this.unknown||unsettled(this.operation))}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 currentExpected(){const p=this.world?.player;return p?{level:p.level,free_points:p.free_points,stats:p.stats}:null}
 gate(ignoreChoice=false){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||this.boundMap!==w.map||this.boundActor!==p?.entity_id||!integer(p?.entity_id,65535)||!expected(this.currentExpected())||!object(w.inventory?.pocket)||!object(w.inventory?.equipment)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图同步。';
  if(p.stats[10]===0||p.stats[10]>p.stats[12]||p.status===1)return '角色当前无法操作，请等待存活状态同步。';
  if(this.flight||this.request||this.unknown||unsettled(this.operation)||!ignoreChoice&&this.choice)return '请等待当前操作完成或同步未确认结果。';
  if(typeof this.v.growthGate!=='function')return '等待操作状态同步。';
  const shared=this.v.growthGate();if(shared!=='')return typeof shared==='string'?shared:'请等待当前操作完成。';
  if(p.free_points===0)return '当前没有可分配的自由属性点。';
  return '';
 }
 choiceValid(){return !!this.choice&&this.current(this.choice)&&equal(this.choice.expected,this.currentExpected())}
 choose(attribute){
  if(typeof attribute!=='string'||!Object.hasOwn(fields,attribute)||this.gate())return;
  this.choice={...this.context(),attribute,expected:copy(this.currentExpected())};this.note='';this.paint();
 }
 cancel(){this.choice=null;this.note=this.busy?'已收起预览；已发送的操作仍等待服务器结果，不能撤销。':'已取消预览，未发送加点请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){
  const keys=['kind','request_id','attribute','expected','status','observed','epoch'];
  if(object(op)&&Object.hasOwn(op,'prior_session'))keys.push('prior_session');
  if(!exact(op,keys)||op.kind!=='allocate_stat'||!requestId(op.request_id)||typeof op.attribute!=='string'||!Object.hasOwn(fields,op.attribute)||!integer(op.epoch)||op.epoch!==epoch||!expected(op.expected)||op.expected.free_points===0||typeof op.status!=='string'||!Object.hasOwn(labels,op.status)||Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean')return false;
  const observed=op.observed;
  if(observed!==null&&(!exact(observed,['stats','free_points','budget'])||!stats(observed.stats)||!integer(observed.free_points,65535)||!integer(observed.budget,255)))return false;
  return op.status!=='confirmed'||observed!==null&&observed.free_points===op.expected.free_points-1;
 }
 sameIntent(a,b){return ['kind','request_id','attribute','epoch'].every(k=>a[k]===b[k])&&a.expected.level===b.expected.level&&a.expected.free_points===b.expected.free_points&&equal(a.expected.stats,b.expected.stats)}
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true||this.superseded.has(op.request_id))return false;
  if(this.request&&!this.sameIntent(this.request,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id){if(!this.sameIntent(old,op)||old.status!=='pending')return false}
  else if(unsettled(old))return false;
  if(old&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.operation=copy(op);this.choice=null;this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&integer(state.last_event_id)&&state.last_event_id<this.eventId)return;
  const same=this.boundEpoch===state.epoch&&this.boundActor===state.world?.player?.entity_id;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.boundMap=this.world?.map;this.boundActor=this.world?.player?.entity_id;this.choice=null;this.flight=null;this.note='';
  this.eventId=integer(state.last_event_id)?state.last_event_id:(this.v.live.lastId||0);
  if(!same){this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded.clear();this.refreshed.clear()}
  const waiting=this.request||(unsettled(this.operation)?this.operation:null),history=state.growth_operations;
  if(waiting&&Array.isArray(history)&&history.length<=256&&history.every(op=>this.validOperation(op)&&op.prior_session!==true)&&new Set(history.map(op=>op.request_id)).size===history.length){const own=history.find(op=>op.request_id===waiting.request_id);if(own)this.applyOperation(own)}
  const op=state.growth_operation;
  if(op?.prior_session===true){if(op.epoch<this.v.live.epoch&&op.status!=='pending'&&this.validOperation(op,op.epoch))this.previousOperation=copy(op)}
  else if(op&&(!waiting||op.request_id===waiting.request_id))this.applyOperation(op);
  this.paint();
  if(unsettled(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const waiting=()=>token.epoch===this.v.live.epoch&&(this.request?.request_id===token.request_id||this.operation?.request_id===token.request_id&&unsettled(this.operation));
  const key=`${token.epoch}:${token.request_id}`;if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  let context=this.context();
  try{const read=this.v.live.refresh();context=this.context();await read}catch{if(this.current(context)&&waiting()){this.unknown=true;this.note='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate(true)||!this.choiceValid())return;
  const c=this.choice,id=crypto.randomUUID(),body={epoch:c.epoch,request_id:id,attribute:c.attribute,expected:copy(c.expected)},token={...c,request_id:id};
  this.request={kind:'allocate_stat',...copy(body)};
  if(this.operation)this.superseded.add(this.operation.request_id);
  this.operation=null;this.flight=token;this.choice=null;this.unknown=false;this.note='加点请求发送中，等待服务器确认；发送后不能撤销。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/player/allocate',body);
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||this.operation.status==='pending')){
    if(error.serverRejected&&!this.operation){this.superseded.add(id);this.request=null;this.note='网关未提交加点操作：'+error.message}
    else if(!error.serverRejected){this.unknown=true;this.note='加点结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{if(this.flight===token){this.flight=null;this.paint()}}
  if(refresh)await this.refreshOnce(token);
 }
 event(e,generation=this.v.live.generation){
  if(!object(e)||generation!==this.v.live.generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!integer(e.id)||e.id<=this.eventId))return;
  if(e.type==='phase'&&e.phase!=='online'){if(e.id!==undefined)this.eventId=e.id;this.clear();return}
  if(!this.world||this.boundEpoch!==this.v.live.epoch||this.boundStream!==generation||this.boundMap!==this.world.map||this.boundActor!==this.world.player?.entity_id)return;
  if(e.type==='growth_operation'){
   if(!this.v.live.ready||e.epoch!==this.v.live.epoch||!integer(e.id)||e.id<=this.eventId)return;
   this.eventId=e.id;
   const changed=this.applyOperation(e.operation);this.paint();
   if(changed&&unsettled(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);
   return;
  }
  if(e.id!==undefined)this.eventId=e.id;
  this.paint();
 }
 operationText(){
  const describe=op=>`${fields[op.attribute][1]}单点分配：${labels[op.status]}`;
  if(this.operation)return [describe(this.operation),changes(this.operation)].filter(Boolean).join(' ');
  if(this.request)return '加点操作等待服务器结果；收起角色面板不会撤销操作。';
  return this.previousOperation?'上次操作记录：'+describe(this.previousOperation)+' 此记录不确认当前操作。':'';
 }
 paint(){
  if(this.choice&&!this.choiceValid()){this.choice=null;this.note='角色属性或连接已变化，请重新选择。'}
  const p=this.world?.player,valid=stats(p?.stats),known=n=>integer(n,65535)?String(n):'待同步';
  this.$('role-name').textContent=typeof p?.name==='string'?p.name:'待同步';
  this.$('role-level').textContent=known(p?.level);
  this.$('role-free-points').textContent=known(p?.free_points);
  this.$('role-vitals').textContent=valid?`HP ${p.stats[10]}/${p.stats[12]} · MP ${p.stats[11]}/${p.stats[13]}`:'HP 待同步 · MP 待同步';
  this.$('role-experience').textContent=experienceText(p);
  const totals=valid?combatStats(p.stats):[];
  ['attack','hit-rate','evasion'].forEach((name,i)=>this.$('role-'+name).textContent=totals[i]??'待同步');
  const gate=this.gate(),confirmGate=this.gate(true);
  for(const [attribute,[index,label]] of Object.entries(fields)){
   this.$('role-'+attribute).textContent=valid?String(p.stats[index]):'待同步';
   const button=this.$('growth-'+attribute);button.textContent=label+' +1';button.disabled=!!gate;
  }
  const c=this.choice;
  this.$('growth-preview').textContent=c?`为${fields[c.attribute][1]}分配 1 点基础属性，消耗 1 自由属性点。当前实际值 ${c.expected.stats[fields[c.attribute][0]]}；实际属性变化由服务器计算并同步。`:'选择一项属性，预览后确认单次分配。';
  this.$('growth-confirm').disabled=!!confirmGate||!c;this.$('growth-cancel').disabled=!c;
  this.$('growth-status').textContent=[this.operationText(),this.note,c?'':gate].filter(Boolean).join(' ');
 }
}
GrowthUI.combatStats=combatStats;
root.GrowthUI=GrowthUI;
if(typeof module==='object'&&module.exports)module.exports=GrowthUI;
})(typeof window==='object'?window:globalThis);
