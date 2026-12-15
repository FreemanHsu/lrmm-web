/* Verified own active pet target skills. Server receipts never project stats or retry a cast. */
(function(root){
'use strict';
const copy=x=>x==null?null:JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const time=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0;
const cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>uint(n,255));
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
// Legacy reports can omit the revision. A subsequent numbered report,
// including zero at the same cell, supersedes that original observation.
const validRevision=m=>!!m&&(!Object.hasOwn(m,'motion_revision')||uint(m.motion_revision));
const distanceFrom=(origin,cell)=>Math.max(Math.abs(origin[0]-cell[0]),Math.abs(origin[1]-cell[1]));
const families={
 '269:16':{skill:20,level:2,mp_cost:10,cooldown_ms:5000,variant:0,name:'虚弱术'},
 '2035:200':{skill:15,level:7,mp_cost:50,cooldown_ms:5500,variant:0,name:'昏迷术'},
 '2034:200':{skill:21,level:7,mp_cost:50,cooldown_ms:5000,variant:0,name:'大地之力'},
 '543:200':{skill:19,level:7,mp_cost:50,cooldown_ms:5000,variant:0,name:'火球术'}
};
// Mirror the bounded gateway rows. Each capability still needs the exact current
// pet level and generation, even when a level-up leaves the skill rank unchanged.
for(const [resource,first,skill,name] of [[208,16,20,'虚弱术'],[327,38,15,'昏迷术'],[341,38,21,'大地之力']]){
 for(const [level,mp_cost] of [[2,10],[3,16],[4,23]]){
  const row={skill,level,mp_cost,cooldown_ms:5000,variant:0,name};
  for(let petLevel=Math.max(first,(level-1)*15);petLevel<level*15;petLevel++)families[resource+':'+petLevel]=row;
 }
}
const family=c=>uint(c?.resource,65535)&&uint(c?.level,65535)?families[c.resource+':'+c.level]||null:null;
const caster=x=>exact(x,['slot','generation','resource','level'])&&uint(x.slot,2)&&uint(x.generation)&&x.generation>0&&!!family(x);
// The owner is a 13-bit source. Only the monster ID occupies the 10-bit result field.
const ownerId=x=>uint(x,8191);
const target=x=>exact(x,['kind','id','generation','resource'])&&x.kind===4&&uint(x.id,1023)&&uint(x.generation)&&x.generation>0&&uint(x.resource,65535)&&x.resource>0;
const sameCaster=(a,b)=>!!a&&!!b&&['slot','generation','resource','level'].every(k=>a[k]===b[k]);
const sameTarget=(a,b)=>!!a&&!!b&&['kind','id','generation','resource'].every(k=>a[k]===b[k]);
const identity=m=>({kind:m.kind,id:m.id,generation:m.entry_generation,resource:m.resource});
const expectedProfile=c=>{const f=family(c);return {profile_id:`own-pet${f.skill}-level${f.level}-v1`,skill:f.skill,level:f.level,resource:c.resource,pet_generation:c.generation,pet_level:c.level,mp_cost:f.mp_cost,max_distance:8,cooldown_ms:f.cooldown_ms,target:'monster'}};
const profile=(p,c)=>caster(c)&&exact(p,Object.keys(expectedProfile(c)))&&Object.entries(expectedProfile(c)).every(([k,v])=>p[k]===v);
function capabilities(value){
 if(!exact(value,['casters'])||!Array.isArray(value.casters)||value.casters.length>3)return null;
 const slots=new Set();
 for(const row of value.casters){if(!exact(row,['caster','profile','cooldown_until'])||!profile(row.profile,row.caster)||!time(row.cooldown_until)||slots.has(row.caster.slot))return null;slots.add(row.caster.slot)}
 return copy(value);
}
const labels={pending:'宠技已提交，等待服务器结果；已发送请求不能撤销。',confirmed:'服务器已确认宠技成功，已观察该宠 MP 消耗。',failed:'服务器报告本次施放失败，未观察到该宠 MP 消耗。',resisted:'服务器报告本次施放被抵挡，已观察该宠 MP 消耗。',rejected:'服务器拒绝此次施放，未观察到该宠 MP 消耗。',unconfirmed:'此次宠技结果未完整确认，请同步核对；不会自动重发。'};
const unresolved=op=>!!op&&['pending','unconfirmed'].includes(op.status);
function receipt(op){
 const keys=['kind','request_id','skill','level','caster','target','expected','status','mp_observed','result_observed','raw_result','epoch','started_ms','cooldown_until'];
 if(object(op)&&Object.hasOwn(op,'prior_session'))keys.push('prior_session');
 if(!exact(op,keys)||op.kind!=='pet_target'||!caster(op.caster)||op.skill!==family(op.caster).skill||op.level!==family(op.caster).level||!target(op.target)||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!uint(op.epoch)||!time(op.started_ms)||!time(op.cooldown_until)||!Object.hasOwn(labels,op.status))return false;
 if(!exact(op.expected,['mp','cost'])||!uint(op.expected.mp,65535)||op.expected.mp<family(op.caster).mp_cost||op.expected.cost!==family(op.caster).mp_cost||typeof op.mp_observed!=='boolean'||typeof op.result_observed!=='boolean'||Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean')return false;
 if(op.result_observed?!uint(op.raw_result,255):op.raw_result!==null)return false;
 if(op.status==='confirmed')return op.mp_observed&&op.result_observed&&op.raw_result===1;
 if(op.status==='resisted')return op.mp_observed&&op.result_observed&&op.raw_result===14;
 if(op.status==='failed')return !op.mp_observed&&op.result_observed&&op.raw_result===0;
 if(op.status==='rejected')return !op.mp_observed&&op.result_observed&&[2,4,6,9].includes(op.raw_result);
 return op.status!=='pending'||!op.result_observed||[1,14].includes(op.raw_result)&&!op.mp_observed;
}
function stats(p){const s=p?.stats;return Array.isArray(s)&&s.length===14&&s.every(n=>uint(n,65535))&&p.hp===s[10]&&p.max_hp===s[12]&&p.hp>0&&p.hp<=p.max_hp&&s[11]<=s[13]&&p.status!==1}
class PetTargetUI {
 constructor(view){
  this.v=view;this.$=id=>(view.$||(key=>document.getElementById(key)))('pet-target-'+id);
  this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previous=null;this.retired=new Set();this.refreshed=new Set();this.selectedSlot=null;this.clear();
  if(typeof view.pickMonster==='function'){
   const button=this.pickButton=document.createElement('button');
   button.type='button';button.id='pet-target-nearest';button.textContent='选八格内静止怪物';
   button.title='从施法宠位置找最近的静止目标。只选中，不移动或施法。';
   let pressed;
   button.onpointerdown=()=>{pressed=this.candidate()};
   button.onpointercancel=()=>{pressed=null};
   button.onclick=e=>{
    const down=pressed;pressed=null;
    if(e.detail>1||button.disabled)return;
    this.pick(e.detail===1?(down||null):undefined);
   };
   this.$('select').before(button);
   this.paint();
  }
  this.$('caster').onchange=()=>this.selectCaster(this.$('caster').value);
  this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 get busy(){return !!(this.preview||this.flight)}
 clear(){this.serial++;this.world=null;this.capabilities=null;this.snapshotReady=false;this.preview=null;this.note='等待当前连接及宠技状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id,entry:this.world?.entry_generation,playerEntry:this.world?.player?.entry_generation}}
 bound(){return !!this.world&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.map===this.world.map&&this.actor===this.world.player?.entity_id&&this.entry===this.world.entry_generation&&this.playerEntry===this.world.player?.entry_generation}
 current(t){const c=this.context();return this.bound()&&['serial','epoch','stream','world','map','actor','entry','playerEntry'].every(k=>t[k]===c[k])}
 available(){
  if(this.world?.pets_snapshot_complete!==true||!object(this.world.pets))return [];
  return (this.capabilities?.casters||[]).filter(row=>{const p=this.world.pets['0:'+row.caster.slot];return profile(row.profile,row.caster)&&p?.storage===0&&sameCaster(row.caster,p)&&p.variant===family(row.caster).variant&&p.stats_current===true&&stats(p)});
 }
 skillLabel(row=this.selected()){return row&&profile(row.profile,row.caster)?`${family(row.caster).name}${row.profile.level}级`:'宠技'}
 selected(){return this.available().find(row=>row.caster.slot===this.selectedSlot)||null}
 monster(){
  const chosen=typeof this.v.getTarget==='function'?this.v.getTarget():null;
  if(!target(chosen))return null;
  const m=this.world?.entities?.['4:'+chosen.id];
  return m&&m.key==='4:'+chosen.id&&sameTarget(chosen,identity(m))?m:null;
 }
 position(slot,generation){
  const m=this.v.live.motion?.get(slot);
  return validRevision(m)&&m.slot===slot&&m.generation===generation&&m.position_valid===true&&m.position_requires_resync!==true&&cell(m.cell)&&cell(m.target)&&equal(m.cell,m.target)&&m.opcode!==0x7b&&m.opcode!==0x7c?m.cell:null;
 }
 stationary(m){
  return validRevision(m)&&cell(m.cell)&&(Object.hasOwn(m,'target')?cell(m.target)&&equal(m.cell,m.target):!Object.hasOwn(m,'deadline'));
 }
 positionMessage(row,m){
  if(this.v.live.pending?.size)return '移动尚未确认，请等本段走完。';
  if(!this.position(0,0))return '主人位置未确认，请停稳后核对位置。';
  if(!this.position(row.caster.slot+1,row.caster.generation))return '施法宠位置未确认，请在战斗与编组中核对位置。';
  if(m&&!this.stationary(m))return '目标尚无静止位置，请等待或另选静止怪物。';
  return '';
 }
 scanTargets(hintOnly=false){
  if(this.busy||!this.bound()||!this.snapshotReady||this.v.live.ready!==true||
     !stats(this.world.player))return {reason:'请等待当前角色同步。'};
  const row=this.selected();
  if(!row)return {reason:'请重新选择施法宠。'};
  if(this.world.combat?.target)return {reason:'请先停止普通攻击，再选择宠技。'};
  const reason=this.positionMessage(row,null)||this.v.petTargetGate?.();
  if(reason!=='')return {reason:typeof reason==='string'?reason:'请等待其他操作完成。'};
  const from=this.position(row.caster.slot+1,row.caster.generation);
  let best=null;
  for(const [key,m] of Object.entries(this.world.entities||{})){
   if(!m||m.key!==key||key!=='4:'+m.id||!target(identity(m))||!this.stationary(m)||
      m.status===1||!uint(m.hp,65535)||!m.hp||!uint(m.max_hp,65535)||m.hp>m.max_hp)continue;
   const distance=distanceFrom(from,m.cell);
   if(!best||distance<best.distance||distance===best.distance&&m.id<best.monster.id)
    best={monster:m,distance};
  }
  if(!best)return {reason:'未改选。当前没有已确认静止位置的怪物。'};
  if(best.distance>8||hintOnly){
   const m=best.monster,where=this.monsterName(m)+'（'+m.cell.join('，')+'）';
   return {reason:best.distance>8?
    `未改选。最近的静止怪物 ${where} 距施法宠 ${best.distance} 格，超过 8 格。`:
    `八格内有静止怪物 ${where}，点击选怪按钮重新选择。`};
  }
  return {candidate:{...best,caster:copy(row.caster),context:this.context(),target:identity(best.monster),
   positions:copy(this.positions(row,best.monster))}};
 }
 candidate(){return this.scanTargets().candidate||null}
 // A miss can outlive the movement that caused it. Recheck only the text,
 // never retain a candidate or change the player's selection during paint.
 refreshMiss(){
  const miss=this.miss;
  if(!miss)return;
  if(this.note!==miss.note){this.miss=null;return}
  if(!this.current(miss.context)||!sameCaster(miss.caster,this.selected()?.caster)||
     !equal(miss.target,this.v.getTarget?.()??null)||this.busy||this.v.live.ready!==true||
     document.getElementById('skills-panel')?.hidden){
   this.miss=null;this.note='';return;
  }
  this.note=miss.note=this.scanTargets(true).reason;
 }
 pick(down){
  if(this.busy)return false;
  this.miss=null;
  const {candidate:next,reason}=this.scanTargets();
  if(!next||down!==undefined&&(!down||!this.current(down.context)||!sameCaster(down.caster,next.caster)||
     !sameTarget(down.target,next.target)||!equal(down.positions,next.positions))){
   this.note=next?'目标或位置已变化，请重新选择。':reason;
   const row=this.selected();
   if(!next&&row&&this.bound()&&this.snapshotReady&&this.v.live.ready===true){
    this.miss={context:this.context(),caster:copy(row.caster),target:copy(this.v.getTarget?.()),note:reason};
   }
   this.paint();return false;
  }
  if(!this.v.pickMonster(this.world,next.monster))return false;
  this.note='';
  this.paint();return true;
 }
 monsterName(m){return this.v.monsterName?.(m.resource)||m.name||'怪物 '+m.resource}
 positions(row=this.selected(),m=this.monster()){
  if(!row||!m)return null;
  const owner=this.position(0,0),pet=this.position(row.caster.slot+1,row.caster.generation);
  if(!owner||!pet||!this.stationary(m))return null;
  const motion=this.v.live.motion;
  return {owner:copy(owner),pet:copy(pet),target:copy(m.cell),
   ownerRevision:motion.get(0).motion_revision,petRevision:motion.get(row.caster.slot+1).motion_revision,
   targetRevision:m.motion_revision};
 }
 remaining(row=this.selected()){
  const now=typeof this.v.live.bridgeNow==='function'?this.v.live.bridgeNow():null;
  // A receipt may precede its state event; retain its authoritative per-pet CD.
  const op=this.operation,until=row?Math.max(row.cooldown_until,op&&op.epoch===this.epoch&&sameCaster(op.caster,row.caster)?op.cooldown_until:0):0;
  return row&&time(now)?Math.max(0,until-now):null;
 }
 gate(){
  const w=this.world,row=this.selected(),m=this.monster();
  if(this.v.live.ready!==true||!this.snapshotReady||!this.bound()||!uint(this.epoch)||typeof w.map!=='string'||!w.map||!ownerId(w.player?.entity_id)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待当前连接及完整角色、宠物和技能同步。';
  if(this.flight)return '请先核对此次宠技结果；结果未明时不要重复施放。';
  if(!stats(w.player))return '等待存活角色的完整属性同步。';
  if(!row)return '请选择配置已确认、完整同步且存活的出战宠物。';
  const p=w.pets['0:'+row.caster.slot];if(p.stats[11]<row.profile.mp_cost)return `此宠施放需要 ${row.profile.mp_cost} MP，当前 MP 不足。`;
  const remaining=this.remaining(row);if(remaining===null)return '等待宠技冷却时钟同步。';if(remaining>0)return `此宠本次施放等待剩余 ${(Math.ceil(remaining/100)/10).toFixed(1)} 秒。`;
  if(!m||!uint(m.hp,65535)||!uint(m.max_hp,65535)||m.hp===0||m.hp>m.max_hp||m.status===1)return '请在地图或怪物列表选择当前存活的怪物。';
  const wait=this.positionMessage(row,m);if(wait)return wait;
  const pos=this.positions(row,m);
  const distance=distanceFrom(pos.pet,pos.target);
  if(distance>8)return `目标距此宠 ${distance} 格，超过 8 格，请移动后重新选择。`;
  if(w.combat?.target)return '请先停止普通攻击，再选择宠技。';
  if(typeof this.v.petTargetGate!=='function')return '等待共享操作状态同步。';
  const reason=this.v.petTargetGate();return reason===''?'':typeof reason==='string'?reason:'请等待其他操作完成。';
 }
 selectCaster(value){
  if(this.flight)return false;
  const slot=uint(value,2)?value:typeof value==='string'&&/^[0-2]$/.test(value)?Number(value):-1;
  this.preview=null;this.selectedSlot=slot;this.note='';this.paint();return !!this.selected();
 }
 select(){
  this.paint();if(this.gate())return false;
  const row=this.selected(),m=this.monster(),p=this.world.pets['0:'+row.caster.slot];
  this.preview={...this.context(),caster:copy(row.caster),target:identity(m),profile:copy(row.profile),positions:this.positions(row,m),mp:p.stats[11],name:typeof p.name==='string'?p.name:'宠物 '+p.resource,targetName:this.monsterName(m)};
  this.note='';this.paint();return true;
 }
 previewIssue(){
  const p=this.preview,row=this.selected(),m=this.monster();
  if(!p||!this.current(p))return '连接已变化，请重新预览。';
  if(!row||!sameCaster(p.caster,row.caster)||!equal(p.profile,row.profile))return '施法宠或技能已变化，请重新预览。';
  if(!m||!sameTarget(p.target,identity(m)))return '目标已变化，请重新选择并预览。';
  const old=p.positions,now=this.positions(row,m);
  if(!now){
   if(cell(m.cell)&&cell(m.target)&&!equal(m.cell,m.target))return '目标已开始移动，预览已取消。';
   return '位置待确认，请停稳后重新预览。';
  }
  if(!equal(old.owner,now.owner)||old.ownerRevision!==now.ownerRevision)return '主人位置已更新，请重新预览。';
  if(!equal(old.pet,now.pet)||old.petRevision!==now.petRevision)return '施法宠位置已更新，请重新预览。';
  if(!equal(old.target,now.target)||old.targetRevision!==now.targetRevision)return '目标位置已更新，请重新预览。';
  if(p.mp!==this.world.pets['0:'+row.caster.slot]?.stats?.[11])return '施法宠 MP 已变化，请重新预览。';
  return this.gate()?'施放条件已变化，请重新预览。':'';
 }
 previewValid(){return !!this.preview&&!this.previewIssue()}
 cancel(){if(!this.preview&&!this.flight)return;this.preview=null;this.note=this.flight?'已收起预览；已发送请求不能撤销。':'已取消预览，未发送宠技请求。';this.paint()}
 matches(a,b){return a.epoch===b.epoch&&a.request_id===b.request_id&&sameCaster(a.caster,b.caster)&&sameTarget(a.target,b.target)}
 applyOperation(op){
  if(!receipt(op)||op.epoch!==this.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.matches(this.flight,op))return false;
  const old=this.operation;
  if(old){
   if(old.request_id===op.request_id){if(!this.matches(old,op)||old.status!=='pending'||old.mp_observed&&!op.mp_observed||old.result_observed&&(!op.result_observed||old.raw_result!==op.raw_result))return false}
   else {if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  }
  this.operation=copy(op);this.previous=null;this.preview=null;this.note='';
  // Server write-time MP may follow natural recovery; never infer an ACK from
  // later world stats or require them to equal the preview's former MP.
  this.flight=unresolved(op)?{...this.context(),epoch:op.epoch,request_id:op.request_id,caster:copy(op.caster),target:copy(op.target)}:null;
  return true;
 }
 sync(state,stream=this.v.live.generation){
  if(!object(state)||!uint(state.epoch)||state.epoch!==this.v.live.epoch||stream!==this.v.live.generation)return;
  if(this.epoch===state.epoch&&this.stream===stream&&uint(state.last_event_id)&&state.last_event_id<this.eventId)return;
  const w=state.world,hasWorld=typeof w?.map==='string'&&!!w.map&&ownerId(w.player?.entity_id);
  const changed=this.epoch!==state.epoch||hasWorld&&(this.map!==w.map||this.actor!==w.player.entity_id||this.entry!==w.entry_generation||this.playerEntry!==w.player.entry_generation);
  if(changed){
   for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);
   this.operation=null;this.previous=null;this.refreshed.clear();
   if(state.ready===true&&hasWorld&&w.pets_snapshot_complete===true&&w.skills_snapshot_complete===true)this.flight=null;
  }
  this.serial++;this.epoch=state.epoch;this.stream=stream;this.world=w||null;this.snapshotReady=state.ready===true;this.capabilities=capabilities(state.pet_target_capabilities);this.preview=null;this.note='';this.eventId=uint(state.last_event_id)?state.last_event_id:0;
  if(hasWorld){this.map=w.map;this.actor=w.player.entity_id;this.entry=w.entry_generation;this.playerEntry=w.player.entry_generation}
  const complete=this.snapshotReady&&hasWorld&&w.pets_snapshot_complete===true&&w.skills_snapshot_complete===true,op=state.pet_target_operation;
  if(complete&&this.flight&&(this.flight.epoch!==state.epoch||this.flight.map!==w.map||this.flight.actor!==w.player.entity_id||this.flight.entry!==w.entry_generation||this.flight.playerEntry!==w.player.entry_generation)){this.retired.add(this.flight.epoch+':'+this.flight.request_id);this.flight=null}
  if(complete&&receipt(op)&&op.prior_session===true&&op.epoch<state.epoch&&op.status!=='pending'){
   this.previous=copy(op);this.retired.add(op.epoch+':'+op.request_id);
  }else if(hasWorld&&op)this.applyOperation(op);
  this.paint();if(this.operation?.status==='unconfirmed')void this.refreshOnce(this.operation);
 }
 event(e,stream=this.v.live.generation){
  if(!object(e)||stream!==this.v.live.generation||e.stream!==undefined&&e.stream!==stream||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  // LiveConnection's own phase/state and ready notifications have no envelope.
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,stream);return}
  if(e.type==='phase'&&!Object.hasOwn(e,'id')&&!Object.hasOwn(e,'state')){this.clear();return}
  if(e.type==='ready'&&!Object.hasOwn(e,'id')){this.paint();return}
  if(e.epoch!==this.v.live.epoch||!uint(e.epoch)||!uint(e.id)||this.epoch===e.epoch&&this.stream===stream&&e.id<=this.eventId)return;
  if(e.type==='phase'){this.eventId=e.id;if(e.phase!=='online'||!this.bound())this.clear();else this.paint();return}
  if(!this.bound()||this.v.live.ready!==true)return;
  this.eventId=e.id;
  if(e.type==='pet_target_state'){this.capabilities=capabilities(e.capabilities);this.applyOperation(e.operation)}
  if(e.type==='pet_target_operation')this.applyOperation(e.operation);
  this.paint();if(this.operation?.status==='unconfirmed')void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const key=token.epoch+':'+token.request_id;
  if(this.refreshed.has(key)||token.epoch!==this.v.live.epoch||this.flight?.request_id!==token.request_id)return;
  this.refreshed.add(key);let c=this.context();
  try{const read=this.v.live.refresh();c=this.context();await read}catch{if(this.current(c)&&this.flight?.request_id===token.request_id){this.note='同步未完成，请使用“同步当前连接”核对；不要重复施放。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.previewValid())return false;
  const token={...this.preview,request_id:crypto.randomUUID()},key=token.epoch+':'+token.request_id;
  if(typeof token.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(token.request_id)||this.retired.has(key)||this.operation?.request_id===token.request_id){this.preview=null;this.note='请求标识已使用，请重新选择；未发送请求。';this.paint();return false}
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.operation=null;this.previous=null;this.flight=token;this.preview=null;this.note='宠技请求发送中，等待服务器结果。';this.paint();let refresh=false;
  try{
   await this.v.live.post('/api/skill/pet-target',{epoch:token.epoch,request_id:token.request_id,caster:copy(token.caster),target:copy(token.target),expected:{skill:token.profile.skill,level:token.profile.level,mp_cost:token.profile.mp_cost}});
   if(this.current(token)&&this.flight?.request_id===token.request_id&&!this.operation)refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected===true&&!this.operation){this.retired.add(key);this.flight=null;this.note='网关未提交此次宠技，请核对状态后重新预览。'}
    else if(error?.serverRejected!==true){this.note='宠技结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }
  if(this.current(token))this.paint();if(refresh)await this.refreshOnce(token);return true;
 }
 describe(op){return `${family(op.caster).name}${op.level}级（宠技 ${op.skill}）：`+labels[op.status]+(op.raw_result===null?'':` 服务器结果编号 ${op.raw_result}。`)}
 observation(){
  if(!this.bound()||this.selected()?.profile.skill!==15)return '';
  const m=this.monster(),o=m?.pet_skill_observations;
  const valid=exact(o,['epoch','target','complete','active_skills','ended_skills','sequence'])&&o.epoch===this.epoch&&o.complete===false&&uint(o.sequence)&&exact(o.target,['key','resource','entry_generation'])&&o.target.key===m.key&&o.target.resource===m.resource&&o.target.entry_generation===m.entry_generation&&[o.active_skills,o.ended_skills].every(a=>Array.isArray(a)&&(a.length===0||a.length===1&&a[0]===15))&&!(o.active_skills.length&&o.ended_skills.length);
  return valid&&o.active_skills.length?'宠技15：服务器报告昏迷活动，其他状态未知。':valid&&o.ended_skills.length?'宠技15：服务器报告昏迷结束，其他状态未知。':'宠技15：昏迷状态未知。';
 }
 paint(){
  if(this.cooldownTimer!=null){root.clearTimeout(this.cooldownTimer);this.cooldownTimer=null}
  const rows=this.available(),choice=this.$('caster');
  // Invalidated selection stays invalid; never silently swap the caster.
  if(this.selectedSlot===null&&rows.length&&!this.preview)this.selectedSlot=rows[0].caster.slot;
  const remaining=this.remaining();
  if(remaining>0&&this.bound()&&root.setTimeout){
   const context=this.context();
   this.cooldownTimer=root.setTimeout(()=>{
    this.cooldownTimer=null;
    if(this.current(context)&&this.v.live.ready)this.paint();
   },Math.max(1,Math.ceil(remaining-(Math.ceil(remaining/100)-1)*100)));
  }
  const stale=rows.length>0&&!rows.some(row=>row.caster.slot===this.selectedSlot);
  const signature=String(stale)+JSON.stringify(rows.map(row=>{const p=this.world.pets['0:'+row.caster.slot];return [row.caster,p.name,p.stats[11],p.stats[13]]}));
  if(signature!==this.choiceSignature){
   this.choiceSignature=signature;const options=rows.map(row=>{const p=this.world.pets['0:'+row.caster.slot],o=document.createElement('option');o.value=String(p.slot);o.textContent=`出战槽 ${p.slot+1} · ${typeof p.name==='string'?p.name:'宠物 '+p.resource} · ${p.level} 级 · MP ${p.stats[11]}/${p.stats[13]}`;return o});
   if(!options.length||stale){
    const o=document.createElement('option');o.value='';o.disabled=true;
    o.textContent=stale?'出战名单已变，请重新选择施法宠物':'暂无已确认可施放的出战宠物';
    options.unshift(o);
   }
   choice.replaceChildren(...options);
  }
  choice.value=stale||this.selectedSlot===null?'':String(this.selectedSlot);choice.disabled=!this.bound()||this.v.live.ready!==true||!!this.flight||!rows.length;
  if(this.preview){
   const reason=this.previewIssue();
   if(reason){this.preview=null;this.note=reason}
  }
  // Separate drag source remains usable before a monster is selected. The
  // existing preview/confirm buttons keep their casting and keyboard behavior.
  const select=this.$('select');
  if(!this.dragSource&&select.parentNode){
   this.dragSource=document.createElement('button');this.dragSource.id='pet-target-drag';this.dragSource.type='button';
   select.parentNode.insertBefore(this.dragSource,select);
  }
  if(this.dragSource){
   const row=this.selected(),ready=this.bound()&&this.snapshotReady&&this.v.live.ready===true&&!!row&&!this.busy&&this.v.petTargetGate?.()==='';
   this.dragSource.textContent=row?`出战槽 ${row.caster.slot+1} · ${this.skillLabel(row)} · 拖入快捷栏`:'宠技 · 等待出战宠物';
   this.dragSource.draggable=ready;this.dragSource.disabled=!ready;
   this.dragSource.title='拖入快捷栏任意页；也可使用快捷栏来源下拉绑定。';
  }
  if(this.pickButton)this.pickButton.disabled=this.busy||!this.selected()||!this.bound()||this.v.live.ready!==true;
  const p=this.preview,gate=this.gate(),op=this.bound()?this.operation:null;
  this.$('select').textContent=`预览${this.skillLabel()}`;this.$('confirm').textContent=`确认施放${this.skillLabel()}`;
  this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`出战槽 ${p.caster.slot+1}：${p.name} → ${p.targetName}（4:${p.target.id}）。${family(p.caster).name}（宠技 ${p.profile.skill} · ${p.profile.level} 级），消耗此宠 ${p.profile.mp_cost} MP（当前 ${p.mp}），此宠施放等待 ${p.profile.cooldown_ms/1000} 秒；实际效果以服务器结果为准。`:'选择施法宠和地图上的怪物，预览后确认；取消不发送请求。';
  const history=this.bound()&&this.previous?'此前宠技历史：'+this.describe(this.previous)+' 新登录不会补记旧请求成功。':'';
  const selected=this.monster();
  this.refreshMiss();
  const targetText=selected&&this.pickButton?'当前目标 '+this.monsterName(selected)+'。':'';
  this.$('status').textContent=[op?this.describe(op):history,this.note,targetText,gate,this.observation(),this.selected()?`此宠施放等待 ${this.selected().profile.cooldown_ms/1000} 秒；距离、射线与施放结果由服务器最终判定。`:'距离、射线与施放结果由服务器最终判定。'].filter(Boolean).join(' ');
 }
}
root.PetTargetUI=PetTargetUI;
if(typeof module==='object'&&module.exports)module.exports=PetTargetUI;
})(typeof window==='object'?window:globalThis);
