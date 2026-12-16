/* Fixed skill 6/lv5 -> current own active pet. No prediction or game retries. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const capability=x=>exact(x,['skill','level','target','mp_cost','max_distance','cooldown_ms'])&&x.skill===6&&x.level===5&&x.target==='own_active_pet'&&x.mp_cost===70&&x.max_distance===8&&x.cooldown_ms===4000;
const target=x=>exact(x,['slot','generation','resource'])&&int(x.slot,2)&&int(x.generation,Number.MAX_SAFE_INTEGER)&&x.generation>0&&int(x.resource)&&x.resource>0;
const sameTarget=(a,b)=>!!a&&!!b&&['slot','generation','resource'].every(k=>a[k]===b[k]);
const unresolved=op=>op&&!['confirmed','rejected'].includes(op.status);
const labels={pending:'宠物治愈已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认宠物治愈：主人 MP、目标宠物 HP 与施放成功回复均已观察。',rejected:'服务器拒绝了此次宠物治愈，请核对状态后重新选择。',unconfirmed:'宠物治愈结果未确认，请同步当前连接；不会自动重发。',conflict:'宠物治愈结果存在差异，请同步当前连接；不会自动重发。'};
function receipt(op){
 const keys=['kind','request_id','skill','level','target','expected','status','mp_observed','hp_observed','success_observed','epoch'];
 if(object(op))for(const k of ['raw_result','prior_session','started_ms'])if(Object.hasOwn(op,k))keys.push(k);
 return exact(op,keys)&&op.kind==='pet_heal'&&op.skill===6&&op.level===5&&target(op.target)&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)&&int(op.epoch,Number.MAX_SAFE_INTEGER)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&
  exact(op.expected,['mp','hp','max_hp','cost'])&&int(op.expected.mp)&&op.expected.mp>=70&&op.expected.cost===70&&int(op.expected.hp)&&op.expected.hp>0&&int(op.expected.max_hp)&&op.expected.hp<=op.expected.max_hp&&
  ['mp_observed','hp_observed','success_observed'].every(k=>typeof op[k]==='boolean')&&
  (!Object.hasOwn(op,'prior_session')||typeof op.prior_session==='boolean')&&(!Object.hasOwn(op,'started_ms')||Number.isFinite(op.started_ms)&&op.started_ms>=0)&&
  (!Object.hasOwn(op,'raw_result')||int(op.raw_result,255))&&
  (op.status!=='confirmed'||op.mp_observed&&op.hp_observed&&op.success_observed&&op.raw_result===1)&&
  (op.status!=='rejected'||[2,4,6].includes(op.raw_result)&&!op.success_observed);
}
function stats(row){
 const s=row?.stats;
 return Array.isArray(s)&&s.length===14&&s.every(n=>int(n))&&s[10]>0&&s[10]<=s[12]&&s[11]<=s[13]&&row.hp===s[10]&&row.max_hp===s[12]&&row.status!==1;
}
class PetHealUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('pet-heal-'+id);this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previousOperation=null;this.retired=new Set();this.refreshed=new Set();
  this.clear();this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
  this.$('choice').onchange=()=>{this.selectedKey=this.$('choice').value;this.preview=null;this.note='';this.paint()};
 }
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.capability=null;this.preview=null;this.selectedKey='';this.note='等待宠物治愈状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 available(){
  if(this.world?.pets_snapshot_complete!==true||!object(this.world.pets))return [];
  const rows=[];for(let slot=0;slot<3;slot++){const p=this.world.pets['0:'+slot];if(p?.storage===0&&p.slot===slot&&target({slot,generation:p.generation,resource:p.resource})&&p.stats_current===true&&stats(p))rows.push(p)}return rows;
 }
 selected(){return this.available().find(p=>String(p.slot)===this.selectedKey)||null}
 stationary(slot,generation){
  const m=this.v.live.motion?.get(slot),cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>int(n,255));
  return m?.slot===slot&&m.generation===generation&&m.position_valid===true&&m.position_requires_resync!==true&&cell(m.cell)&&cell(m.target)&&m.cell.every((n,i)=>n===m.target[i])?m.cell:null;
 }
 gate(){
  const w=this.world,p=w?.player,pet=this.selected();
  if(!this.v.live.ready||!this.bound()||!int(this.v.live.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(p?.entity_id,1023))return '等待当前连接同步。';
  if(this.flight)return '请等待此次宠物治愈结果；结果未明时不会重发。';
  if(!capability(this.capability))return '当前暂不能对宠物施放治愈。';
  if(w.skills_snapshot_complete!==true||!Array.isArray(w.skills)||w.skills.filter(r=>r?.skill===6).length!==1||!w.skills.some(r=>r?.skill===6&&r.level===5))return '需完整同步已学的 5 级治愈。';
  if(!stats(p))return '等待存活角色的完整 HP、MP 同步。';
  const cooldown=root.ownerSkillCooldown?.reason(w);if(cooldown)return cooldown;
  if(p.stats[11]<70)return '治愈需要主人 70 MP，当前 MP 不足。';
  if(!pet)return '请选择完整同步且存活的出战宠物。';
  const owner=this.stationary(0,0),dest=this.stationary(pet.slot+1,pet.generation);
  if(!owner||!dest||this.v.live.pending?.size)return '等待主人与目标宠物的权威静止位置。';
  if(Math.max(...owner.map((n,i)=>Math.abs(n-dest[i])))>8)return '目标宠物距离超过 8 格；请正常移动后重新选择。';
  if(typeof this.v.petHealGate!=='function')return '等待操作状态同步。';
  const shared=this.v.petHealGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 select(){
  if(this.gate())return false;const p=this.selected();
  this.preview={...this.context(),target:{slot:p.slot,generation:p.generation,resource:p.resource},mp:this.world.player.stats[11],hp:p.hp,max_hp:p.max_hp,name:typeof p.name==='string'?p.name:'宠物 '+p.resource,level:p.level};this.note='';this.paint();return true;
 }
 previewValid(){
  const p=this.selected(),s=this.preview;
  return !!s&&!root.ownerSkillCooldown?.reason(this.world)&&this.current(s)&&capability(this.capability)&&!!p&&sameTarget(s.target,p)&&s.mp===this.world.player?.stats?.[11]&&s.hp===p.hp&&s.max_hp===p.max_hp&&this.world.skills_snapshot_complete===true&&Array.isArray(this.world.skills)&&this.world.skills.filter(r=>r?.skill===6).length===1&&this.world.skills.some(r=>r?.skill===6&&r.level===5);
 }
 cancel(){this.preview=null;this.note=this.flight?'已收起预览；已发送的宠物治愈不能撤销。':'已取消选择，未发送技能请求。';this.paint()}
 sameIntent(a,b){return a.epoch===b.epoch&&a.request_id===b.request_id&&sameTarget(a.target,b.target)&&['mp','hp','max_hp'].every(k=>a[k]===b.expected[k])}
 applyOperation(op){
  if(!receipt(op)||op.epoch!==this.v.live.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.sameIntent(this.flight,op))return false;
  const pet=this.world?.pets?.['0:'+op.target.slot];
  if((!this.flight||op.status==='confirmed')&&(!sameTarget(op.target,pet)||pet.storage!==0))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||!this.sameIntent({...old.expected,epoch:old.epoch,request_id:old.request_id,target:old.target},op)))return false;
  if(old&&old.request_id!==op.request_id){if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  this.operation=copy(op);this.preview=null;this.note='';
  this.flight=unresolved(op)?{...this.context(),request_id:op.request_id,target:copy(op.target),mp:op.expected.mp,hp:op.expected.hp,max_hp:op.expected.max_hp}:null;return true;
 }
 needsRefresh(op){return unresolved(op)&&(op.status!=='pending'||op.mp_observed||op.hp_observed||op.success_observed)}
 sync(state,generation=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const hasContext=typeof state.world?.map==='string'&&!!state.world.map&&int(state.world.player?.entity_id,1023);
  const same=this.boundEpoch===state.epoch&&(!hasContext||this.boundMap===state.world.map&&this.boundActor===state.world.player.entity_id);
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=generation;this.world=state.world;this.preview=null;this.note='';
  if(hasContext){this.boundMap=this.world.map;this.boundActor=this.world.player.entity_id}
  this.capability=capability(state.pet_heal_capability)?copy(state.pet_heal_capability):null;
  this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:(this.v.live.lastId||0);
  if(!same){for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.operation=null;this.previousOperation=null;this.refreshed.clear();this.selectedKey=''}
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
  const token={...this.preview,request_id:crypto.randomUUID()},body={epoch:token.epoch,request_id:token.request_id,expected:{skill:6,level:5,mp:token.mp,hp:token.hp,max_hp:token.max_hp},target:copy(token.target)};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.flight=token;this.preview=null;this.note='宠物治愈请求发送中，等待服务器确认；不会预扣 MP。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/skill/heal-pet',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.epoch+':'+token.request_id);this.flight=null;this.note='网关未提交此次宠物治愈，请核对状态后重新选择。'}
    else if(!error?.serverRejected){this.note='宠物治愈结果未明，正在同步；不会自动重发。';refresh=true}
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
  if(e.type==='skill_operation'){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;const changed=this.applyOperation(e.operation);this.paint();if(changed&&this.needsRefresh(this.operation))void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;this.paint();
 }
 paint(){
  const rows=this.available(),choice=this.$('choice');
  if(!rows.some(p=>String(p.slot)===this.selectedKey))this.selectedKey=rows.length?String(rows[0].slot):'';
  const signature=JSON.stringify(rows.map(p=>[p.slot,p.generation,p.resource,p.name,p.level,p.hp,p.max_hp]));
  if(signature!==this.choiceSignature){
   this.choiceSignature=signature;const options=rows.map(p=>{const o=document.createElement('option');o.value=String(p.slot);o.textContent=`出战槽 ${p.slot+1} · ${typeof p.name==='string'?p.name:'宠物 '+p.resource} · ${int(p.level,255)?p.level:'—'} 级 · HP ${p.hp}/${p.max_hp}`;return o});
   if(!options.length){const o=document.createElement('option');o.value='';o.textContent='暂无完整同步且存活的出战宠物';options.push(o)}choice.replaceChildren(...options);
  }
  choice.value=this.selectedKey;choice.disabled=!this.bound()||!this.v.live.ready||!!this.flight||!rows.length;
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='目标、技能、HP、MP 或连接已变化，请重新选择。'}
  const gate=this.gate(),p=this.preview,op=this.bound()?this.operation:null;
  this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`已选择出战槽 ${p.target.slot+1}：${p.name} · ${int(p.level,255)?p.level:'—'} 级 · HP ${p.hp}/${p.max_hp}。5 级治愈消耗主人 70 MP（${p.mp} → ${p.mp-70}）；目标满 HP 仍消耗 MP，实际结果以服务器为准。`:'选择出战宠物后核对预览；取消不会发送请求。';
  const history=this.bound()&&this.previousOperation?'上次宠物治愈记录：'+labels[this.previousOperation.status]+' 此记录不确认当前施放。':'';
  this.$('status').textContent=[op?labels[op.status]:history,this.note,gate,'共享冷却 4 秒；射线与目标条件由服务器最终判定。'].filter(Boolean).join(' ');
 }
}
root.PetHealUI=PetHealUI;
if(typeof module==='object'&&module.exports)module.exports=PetHealUI;
})(typeof window==='object'?window:globalThis);
