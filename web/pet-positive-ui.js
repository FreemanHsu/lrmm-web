/* Fixed own-pet遮蔽术 -> owner, caster itself or another owned active pet. Receipts never project current effects or retry a cast. */
(function(root){
'use strict';
const copy=x=>x==null?null:JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const time=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0;
const cell=x=>Array.isArray(x)&&x.length===2&&x.every(n=>uint(n,255));
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
// Name verified in the original skill catalog, entry18. No inferred benefit/duration.
const caster=x=>exact(x,['slot','generation','resource','level'])&&uint(x.slot,2)&&uint(x.generation)&&x.generation>0&&x.resource===278&&x.level===35;
const target=(x,c,self=false,other=false)=>exact(x,other?['kind','id','entry_generation','generation','resource','level']:self?['kind','id','entry_generation','generation']:['kind','id','entry_generation'])&&uint(x.kind,3)&&(other?x.kind<=2&&x.kind!==c?.slot:x.kind===(self?c?.slot:3))&&uint(x.id,1023)&&uint(x.entry_generation)&&x.entry_generation>0&&(!(self||other)||uint(x.generation)&&x.generation>0)&&(!self||x.generation===c?.generation)&&(!other||uint(x.resource,65535)&&uint(x.level,65535)&&x.level>0);
const sameCaster=(a,b)=>!!a&&!!b&&['slot','generation','resource','level'].every(k=>a[k]===b[k]);
const sameTarget=(a,b)=>!!a&&!!b&&['kind','id','entry_generation','generation','resource','level'].every(k=>a[k]===b[k]);
const expectedProfile=(c,self=false,other=false)=>({profile_id:other?'own-pet18-level3-other-pet-v1':self?'own-pet18-level3-self-pet-v1':'own-pet18-level3-self-v1',skill:18,level:3,resource:278,pet_level:35,pet_generation:c.generation,mp_cost:16,max_distance:8,cooldown_ms:5000,effect:5,target:other?'other_pet':self?'self_pet':'owner'});
const profile=(p,c,self=false,other=false)=>caster(c)&&exact(p,Object.keys(expectedProfile(c,self,other)))&&Object.entries(expectedProfile(c,self,other)).every(([k,v])=>p[k]===v);
function capabilities(value){
 if(!object(value)||!Object.hasOwn(value,'casters')||Object.keys(value).some(k=>!['casters','self_casters','other_pet_casters'].includes(k)))return null;
 for(const key of Object.keys(value)){
  if(!Array.isArray(value[key])||value[key].length>3)return null;
  const slots=new Set(),other=key==='other_pet_casters';
  for(const row of value[key]){
   if(!exact(row,other?['caster','profile','cooldown_until','targets']:['caster','profile','cooldown_until'])||!profile(row.profile,row.caster,key==='self_casters',other)||!time(row.cooldown_until)||slots.has(row.caster.slot))return null;
   if(other&&(!Array.isArray(row.targets)||row.targets.length>2||row.targets.some((t,i)=>!target(t,row.caster,false,true)||i>0&&t.kind<=row.targets[i-1].kind)))return null;
   slots.add(row.caster.slot);
  }
 }
 return copy(value);
}
const labels={pending:'遮蔽术已提交，等待服务器结果；已发送请求不能撤销。',confirmed:'服务器已确认遮蔽术施放，已观察到此宠 MP 消耗与本人效果开始。',failed:'服务器报告此次遮蔽术施放失败。',resisted:'服务器报告此次遮蔽术被抵挡，已观察到此宠 MP 消耗。',rejected:'服务器拒绝此次遮蔽术施放。',unconfirmed:'此次遮蔽术结果未完整确认，请同步核对；不会自动重发。'};
const selfLabels={...labels,result_observed:'服务器已返回此次遮蔽术成功结果，已观察到施法宠消耗 16 MP；宠物当前效果状态未知。'};
const unresolved=op=>!!op&&['pending','unconfirmed'].includes(op.status);
function receipt(op){
 const keys=['kind','request_id','skill','level','caster','target','expected','status','mp_observed','result_observed','effect_observed','raw_result','epoch','started_ms','write_started_ms','cooldown_until'];
 if(object(op)&&Object.hasOwn(op,'prior_session'))keys.push('prior_session');
 const self=op?.kind==='pet_positive_self',other=op?.kind==='pet_positive_other',pet=self||other;
 if(!exact(op,keys)||!['pet_positive','pet_positive_self','pet_positive_other'].includes(op.kind)||!caster(op.caster)||op.skill!==18||op.level!==3||!target(op.target,op.caster,self,other)||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!uint(op.epoch)||!time(op.started_ms)||!time(op.cooldown_until)||typeof op.status!=='string'||!Object.hasOwn(pet?selfLabels:labels,op.status)||pet&&(op.status==='confirmed'||op.effect_observed!==false))return false;
 if(!exact(op.expected,['mp','cost','effect'])||!uint(op.expected.mp,65535)||op.expected.mp<16||op.expected.cost!==16||op.expected.effect!==5||!['mp_observed','result_observed','effect_observed'].every(k=>typeof op[k]==='boolean')||Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean')return false;
 if(op.write_started_ms===null){
  if(op.cooldown_until!==0||op.mp_observed||op.result_observed||op.effect_observed||!['pending','unconfirmed'].includes(op.status))return false;
 }else if(!time(op.write_started_ms)||op.write_started_ms<op.started_ms||op.cooldown_until!==op.write_started_ms+5000)return false;
 if(op.result_observed?!uint(op.raw_result,255):op.raw_result!==null)return false;
 if(op.status==='result_observed')return pet&&op.mp_observed&&op.result_observed&&!op.effect_observed&&op.raw_result===1;
 if(op.status==='confirmed')return op.mp_observed&&op.result_observed&&op.effect_observed&&op.raw_result===1;
 if(op.status==='resisted')return op.mp_observed&&op.result_observed&&!op.effect_observed&&op.raw_result===14;
 if(op.status==='failed')return !op.mp_observed&&!op.effect_observed&&op.result_observed&&op.raw_result===0;
 if(op.status==='rejected')return !op.mp_observed&&!op.effect_observed&&op.result_observed&&[2,4,6,9].includes(op.raw_result);
 if(op.status==='pending')return !op.result_observed||op.raw_result===1&&!(op.mp_observed&&(pet||op.effect_observed))||op.raw_result===14&&!op.mp_observed&&!op.effect_observed;
 return true;
}
function effects(x,epoch,id){return exact(x,['epoch','kind','entity','complete','effects','known_absent'])&&x.epoch===epoch&&x.kind===3&&x.entity===id&&typeof x.complete==='boolean'&&Array.isArray(x.effects)&&x.effects.length<=256&&x.effects.every(r=>exact(r,['skill','effect'])&&uint(r.skill,255)&&uint(r.effect,255))&&Array.isArray(x.known_absent)&&x.known_absent.every(n=>uint(n,255))&&new Set([...x.effects.map(r=>r.effect),...x.known_absent]).size===x.effects.length+x.known_absent.length}
function progresses(a,b){
 return a.status==='pending'&&a.started_ms===b.started_ms&&a.prior_session===b.prior_session&&
  (a.write_started_ms===null||a.write_started_ms===b.write_started_ms&&a.cooldown_until===b.cooldown_until&&a.expected.mp===b.expected.mp)&&
  (!a.mp_observed||b.mp_observed)&&(!a.effect_observed||b.effect_observed)&&(!a.result_observed||b.result_observed&&a.raw_result===b.raw_result);
}
function stats(p){const s=p?.stats;return Array.isArray(s)&&s.length===14&&s.every(n=>uint(n,65535))&&p.hp===s[10]&&p.max_hp===s[12]&&p.hp>0&&p.hp<=p.max_hp&&s[11]<=s[13]&&p.status!==1}
class PetPositiveUI {
 constructor(view,doc=globalThis.document){
  this.v=view;this.doc=doc;this.$=id=>(view.$||(key=>this.doc.getElementById(key)))('pet-positive-'+id);
  this.serial=0;this.eventId=0;this.flight=null;this.operation=null;this.previous=null;this.retired=new Set();this.refreshed=new Set();this.resetChoices();
  // Older embedded fixtures/pages have no target selector. They stay owner-only.
  try{this.targetChoice=this.$('target')}catch{this.targetChoice=null}
  try{this.otherChoice=this.$('other-target');this.otherLabel=this.$('other-target-label')}catch{this.otherChoice=null;this.otherLabel=null}
  this.clear();
  if(this.otherChoice)this.otherChoice.onchange=()=>this.selectOtherTarget(this.otherChoice.value);
  if(this.targetChoice)this.targetChoice.onchange=()=>this.selectTarget(this.targetChoice.value);
  this.$('caster').onchange=()=>this.selectCaster(this.$('caster').value);
  this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 resetChoices(){
  this.selectedSlot=null;this.chosenCaster=null;this.targetMode='owner';this.otherSlot=null;this.chosenOther=null;
 }
 get busy(){return !!(this.preview||this.flight)}
 hasPreview(){return !!this.preview}
 hydrate(state,stream=this.v.live.generation){return this.sync(state,stream)}
 onEvent(event,stream=this.v.live.generation){return this.event(event,stream)}
 clear(){this.serial++;this.world=null;this.capabilities=null;this.snapshotReady=false;this.endNotice=null;this.preview=null;this.note='等待当前连接及宠技状态同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id,entry:this.entry}}
 bound(){return !!this.world&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.map===this.world.map&&this.actor===this.world.player?.entity_id&&uint(this.entry)&&this.entry>0}
 current(t){const c=this.context();return this.bound()&&['serial','epoch','stream','world','map','actor','entry'].every(k=>t[k]===c[k])}
 available(){
  if(this.world?.pets_snapshot_complete!==true||!object(this.world.pets))return [];
  return (this.capabilities?.[this.targetMode==='other_pet'?'other_pet_casters':this.targetMode==='self_pet'?'self_casters':'casters']||[]).filter(row=>{const p=this.world.pets['0:'+row.caster.slot];return profile(row.profile,row.caster,this.targetMode==='self_pet',this.targetMode==='other_pet')&&p?.storage===0&&sameCaster(row.caster,p)&&p.variant===0&&p.stats_current===true&&stats(p)});
 }
 skillLabel(){return '遮蔽术3级'}
 selected(){return this.available().find(row=>row.caster.slot===this.selectedSlot&&sameCaster(row.caster,this.chosenCaster))||null}
 owner(){const t={kind:3,id:this.world?.player?.entity_id,entry_generation:this.entry};return target(t)?t:null}
 currentOtherTarget(t){
  const p=this.world?.pets?.['0:'+t?.kind];
  return !!p&&p.storage===0&&p.slot===t.kind&&p.generation===t.generation&&p.resource===t.resource&&p.level===t.level&&t.id===this.world?.player?.entity_id&&t.entry_generation===this.entry;
 }
 otherTargets(row=this.selected()){return (row?.targets||[]).filter(t=>{const p=this.world?.pets?.['0:'+t.kind];return target(t,row.caster,false,true)&&this.currentOtherTarget(t)&&p.variant===0&&p.stats_current===true&&stats(p)})}
 selectedOther(){return this.otherTargets().find(t=>t.kind===this.otherSlot&&sameTarget(t,this.chosenOther))||null}
 castTarget(c=this.selected()?.caster,self=this.targetMode==='self_pet',other=this.targetMode==='other_pet'){if(other)return this.selectedOther();const t=this.owner();if(!t)return null;if(self){if(!caster(c))return null;t.kind=c.slot;t.generation=c.generation}return t}
 ownerEffects(){const x=this.world?.skill_effects;return effects(x,this.epoch,this.world?.player?.entity_id)?x:null}
 position(slot,generation){
  const m=this.v.live.motion?.get(slot);
  return m?.slot===slot&&m.generation===generation&&m.position_valid===true&&m.position_requires_resync!==true&&cell(m.cell)&&cell(m.target)&&equal(m.cell,m.target)&&m.opcode!==0x7b&&m.opcode!==0x7c?m.cell:null;
 }
 positions(row=this.selected()){
  if(!row)return null;
  const owner=this.position(0,0),pet=this.position(row.caster.slot+1,row.caster.generation);
  if(!owner||!pet)return null;
  if(this.targetMode==='other_pet'){const t=this.selectedOther(),pos=t?this.position(t.kind+1,t.generation):null;return pos?{owner:copy(owner),pet:copy(pet),target:copy(pos)}:null}
  return {owner:copy(owner),pet:copy(pet)};
 }
 remaining(row=this.selected()){
  const now=typeof this.v.live.bridgeNow==='function'?this.v.live.bridgeNow():null;
  // A receipt may precede its state event; retain its authoritative per-pet CD.
  const op=this.operation,until=row?Math.max(row.cooldown_until,op&&op.epoch===this.epoch&&sameCaster(op.caster,row.caster)?op.cooldown_until:0):0;
  return row&&time(now)?Math.max(0,until-now):null;
 }
 gate(){
  const w=this.world,row=this.selected();
  if(this.v.live.ready!==true||!this.snapshotReady||!this.bound()||!uint(this.epoch)||typeof w.map!=='string'||!w.map||!uint(w.player?.entity_id,1023)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待当前连接及完整角色、宠物和技能同步。';
  if(this.flight)return '请先核对此次宠技结果；结果未明时不要重复施放。';
  if(!stats(w.player))return '等待存活角色的完整属性同步。';
  if(!row)return '请选择配置已确认、完整同步且存活的出战宠物。';
  if(this.targetMode==='other_pet'&&!this.selectedOther())return '请选择当前能力允许、完整同步且存活的另一只出战宠物。';
  const p=w.pets['0:'+row.caster.slot];if(p.stats[11]<row.profile.mp_cost)return `此宠施放需要 ${row.profile.mp_cost} MP，当前 MP 不足。`;
  const remaining=this.remaining(row);if(remaining===null)return '等待宠技冷却时钟同步。';if(remaining>0)return `此宠本次施放等待剩余 ${(remaining/1000).toFixed(1)} 秒。`;
  if(!this.owner())return '等待本人状态同步。';
  if(this.targetMode==='owner'){
   const e=this.ownerEffects();if(e?.complete!==true)return '本人效果状态未知，等待完整同步。';
   if(e.effects.some(r=>r.effect===5))return '本人已有同类效果，当前暂不能施放遮蔽术。';
  }
  const pos=this.positions(row);
  if(this.v.live.pending?.size)return '请先等移动结束，再预览遮蔽术。';
  if(!pos){
   const actors=[[0,0,'本人'],[row.caster.slot+1,row.caster.generation,'施法宠']];
   if(this.targetMode==='other_pet'){
    const target=this.selectedOther();
    actors.push([target.kind+1,target.generation,'目标宠']);
   }
   const missing=actors.filter(([slot,generation])=>{
    const m=this.v.live.motion?.get(slot);
    return m?.slot!==slot||m.generation!==generation||m.position_valid!==true||m.position_requires_resync===true;
   }).map(([, ,label])=>label);
   return missing.length?missing.join('、')+'的位置尚未同步。若停稳后仍无变化，请先核对未决操作，确认安全后重新登录。':'请等本人和宠物停稳后再预览遮蔽术。';
  }
  if(this.targetMode==='owner'&&Math.max(...pos.pet.map((n,i)=>Math.abs(n-pos.owner[i])))>8)return '本人距离此宠超过 8 格，请移动后重新选择。';
  if(this.targetMode==='other_pet'&&Math.max(...pos.pet.map((n,i)=>Math.abs(n-pos.target[i])))>8)return '目标宠距离施法宠超过 8 格，请移动后重新选择。';
  if(w.combat?.target)return '请先停止普通攻击，再选择宠技。';
  if(typeof this.v.petPositiveGate!=='function')return '等待共享操作状态同步。';
  const reason=this.v.petPositiveGate();return reason===''?'':typeof reason==='string'?reason:'请等待其他操作完成。';
 }
 selectTarget(value){
  if(this.flight||!this.targetChoice||!['owner','self_pet','other_pet'].includes(value)||value==='other_pet'&&!this.otherChoice){this.paint();return false}
  this.preview=null;this.targetMode=value;this.note='';this.paint();return true;
 }
 selectOtherTarget(value){
  if(this.flight||this.targetMode!=='other_pet'||!this.otherChoice){this.paint();return false}
  const slot=uint(value,2)?value:typeof value==='string'&&/^[0-2]$/.test(value)?Number(value):-1;
  this.chosenOther=copy(this.otherTargets().find(t=>t.kind===slot));
  this.preview=null;this.otherSlot=this.chosenOther?.kind??-1;this.note='';this.paint();return !!this.selectedOther();
 }
 selectCaster(value){
  if(this.flight)return false;
  const slot=uint(value,2)?value:typeof value==='string'&&/^[0-2]$/.test(value)?Number(value):-1;
  this.chosenCaster=copy(this.available().find(row=>row.caster.slot===slot)?.caster);
  this.preview=null;this.selectedSlot=this.chosenCaster?.slot??-1;this.note='';this.paint();return !!this.selected();
 }
 select(){
  this.paint();if(this.gate())return false;
  const row=this.selected(),p=this.world.pets['0:'+row.caster.slot];
  this.preview={...this.context(),caster:copy(row.caster),target:copy(this.castTarget(row.caster)),kind:this.targetMode==='other_pet'?'pet_positive_other':this.targetMode==='self_pet'?'pet_positive_self':'pet_positive',profile:copy(row.profile),positions:this.positions(row),mp:p.stats[11],name:typeof p.name==='string'?p.name:'宠物 '+p.resource};
  this.note='';this.paint();return true;
 }
 previewValid(){
  const p=this.preview,row=this.selected();
  return !!p&&this.current(p)&&!!row&&sameCaster(p.caster,row.caster)&&sameTarget(p.target,this.castTarget(row.caster))&&equal(p.profile,row.profile)&&equal(p.positions,this.positions(row))&&p.mp===this.world.pets['0:'+row.caster.slot]?.stats?.[11]&&!this.gate();
 }
 cancel(){this.preview=null;this.note=this.flight?'已收起预览；已发送请求不能撤销。':'已取消预览，未发送宠技请求。';this.paint()}
 matches(a,b){return a.kind===b.kind&&a.epoch===b.epoch&&a.request_id===b.request_id&&sameCaster(a.caster,b.caster)&&sameTarget(a.target,b.target)}
 applyOperation(op){
  if(!receipt(op)||op.epoch!==this.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.matches(this.flight,op))return false;
  if(op.kind==='pet_positive_other'){
   if(op.target.id!==this.world?.player?.entity_id||op.target.entry_generation!==this.entry)return false;
   // A withdrawn target may still receive its final unconfirmed receipt. Never
   // attach a late success to a replacement pet in the same active slot.
   if(!(this.flight&&op.status==='unconfirmed')&&(!this.currentOtherTarget(op.target)||!sameCaster(op.caster,this.world?.pets?.['0:'+op.caster.slot])))return false;
  }else if(!sameTarget(op.target,this.castTarget(op.caster,op.kind==='pet_positive_self',false)))return false;
  if((!this.flight||op.kind==='pet_positive_self'&&op.status!=='unconfirmed')&&
     !sameCaster(op.caster,this.world?.pets?.['0:'+op.caster.slot]))return false;
  const old=this.operation;
  if(old){
   if(old.request_id===op.request_id){if(!this.matches(old,op)||!progresses(old,op))return false}
   else {if(unresolved(old))return false;this.retired.add(old.epoch+':'+old.request_id)}
  }
  this.operation=copy(op);this.previous=null;this.preview=null;this.note='';
  // Server write-time MP may follow natural recovery; never infer an ACK from
  // later world stats or require them to equal the preview's former MP.
  this.flight=unresolved(op)?{...this.context(),epoch:op.epoch,request_id:op.request_id,kind:op.kind,caster:copy(op.caster),target:copy(op.target)}:null;
  return true;
 }
 sync(state,stream=this.v.live.generation){
  if(!object(state)||!uint(state.epoch)||state.epoch!==this.v.live.epoch||stream!==this.v.live.generation)return;
  if(this.epoch===state.epoch&&this.stream===stream&&uint(state.last_event_id)&&state.last_event_id<this.eventId)return;
  const w=state.world,hasWorld=typeof w?.map==='string'&&!!w.map&&uint(w.player?.entity_id,1023)&&uint(state.entry_generation)&&state.entry_generation>0;
  const changed=this.epoch!==state.epoch||hasWorld&&(this.map!==w.map||this.actor!==w.player.entity_id||this.entry!==state.entry_generation);
  this.endNotice=null;
  if(changed){
   for(const op of [this.flight,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);
   this.operation=null;this.previous=null;this.refreshed.clear();this.resetChoices();
   if(state.ready===true&&hasWorld&&w.pets_snapshot_complete===true&&w.skills_snapshot_complete===true)this.flight=null;
  }
  this.serial++;this.epoch=state.epoch;this.stream=stream;this.world=w||null;this.snapshotReady=state.ready===true&&hasWorld;this.capabilities=capabilities(state.pet_positive_capabilities);this.preview=null;this.note='';this.eventId=uint(state.last_event_id)?state.last_event_id:0;
  if(hasWorld){this.map=w.map;this.actor=w.player.entity_id;this.entry=state.entry_generation}
  const complete=this.snapshotReady&&hasWorld&&w.pets_snapshot_complete===true&&w.skills_snapshot_complete===true,op=state.pet_positive_operation;
  if(complete&&this.flight&&(this.flight.epoch!==state.epoch||this.flight.map!==w.map||this.flight.actor!==w.player.entity_id||this.flight.entry!==state.entry_generation)){this.retired.add(this.flight.epoch+':'+this.flight.request_id);this.flight=null}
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
  if(e.type==='pet_positive_state'){this.capabilities=capabilities(e.capabilities);this.applyOperation(e.operation)}
  if(e.type==='pet_positive_operation')this.applyOperation(e.operation);
  if(e.type==='pet_effect_end'&&e.skill===18&&e.effect===5&&e.entry_generation===this.entry&&
     e.owner_id===this.actor&&e.slot===this.operation?.caster.slot&&e.pet_generation===this.operation?.caster.generation&&
     this.operation?.kind==='pet_positive_self'&&this.operation.status==='result_observed')
   this.endNotice=this.operation.request_id;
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
   await this.v.live.post('/api/skill/pet-positive',{epoch:token.epoch,request_id:token.request_id,caster:copy(token.caster),target:copy(token.target),expected:{skill:token.profile.skill,level:token.profile.level,mp_cost:token.profile.mp_cost}});
   if(this.current(token)&&this.flight?.request_id===token.request_id&&!this.operation)refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected===true&&!this.operation){this.retired.add(key);this.flight=null;this.note='服务器未提交此次遮蔽术，请核对状态后重新预览。'}
    else if(error?.serverRejected!==true){this.note='宠技结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }
  if(this.current(token))this.paint();if(refresh)await this.refreshOnce(token);return true;
 }
 describe(op){
  const text=(op.kind==='pet_positive'?labels:selfLabels)[op.status];
  const other=op.kind==='pet_positive_other';
  const old=op.prior_session||!sameCaster(op.caster,this.world?.pets?.['0:'+op.caster.slot])||
   other&&!this.currentOtherTarget(op.target);
  const target=other?'出战槽 '+(op.target.kind+1):op.kind==='pet_positive_self'?'施法宠自己':'本人';
  return (old?'原出战槽 ':'出战槽 ')+(op.caster.slot+1)+' → '+target+'。'+text+
   (op.status==='failed'?'此次未观察到扣除 MP。':'');
 }
 prompt(options,subject){
  const o=this.doc.createElement('option');o.value='';o.disabled=true;o.textContent='请重新选择'+subject;
  options.unshift(o);
 }
 observation(){
  if(this.targetMode==='other_pet')return '目标宠当前效果状态未知。';
  if(this.targetMode==='self_pet')return '施法宠当前效果状态未知。';
  const e=this.bound()?this.ownerEffects():null;
  if(!e)return '本人当前效果状态未知。';
  if(e.effects.some(r=>r.skill===18&&r.effect===5))return '服务器当前记录本人带有遮蔽术效果。';
  return e.complete||e.known_absent.includes(5)?'本人当前未记录遮蔽术效果。':'本人当前效果状态未知。';
 }
 paint(){
  const rows=this.available(),choice=this.$('caster');
  // Invalidated selection stays invalid; never silently swap the caster.
  if(this.selectedSlot===null&&rows.length&&!this.preview){
   this.chosenCaster=copy(rows[0].caster);this.selectedSlot=this.chosenCaster.slot;
  }
  const replacement=rows.find(row=>row.caster.slot===this.selectedSlot);
  if(replacement&&!sameCaster(this.chosenCaster,replacement.caster)){
   this.selectedSlot=-1;this.chosenCaster=null;
  }
  const signature=JSON.stringify([this.selectedSlot===-1,rows.map(row=>{const p=this.world.pets['0:'+row.caster.slot];return [row.caster,p.name,p.stats[11],p.stats[13]]})]);
  if(signature!==this.choiceSignature){
   this.choiceSignature=signature;const options=rows.map(row=>{const p=this.world.pets['0:'+row.caster.slot],o=this.doc.createElement('option');o.value=String(p.slot);o.textContent=`出战槽 ${p.slot+1} · ${typeof p.name==='string'?p.name:'宠物 '+p.resource} · ${p.level} 级 · MP ${p.stats[11]}/${p.stats[13]}`;return o});
   if(!options.length){const o=this.doc.createElement('option');o.value='';o.textContent='暂无已确认可施放的出战宠物';options.push(o)}
   else if(this.selectedSlot===-1)this.prompt(options,'施法宠');
   choice.replaceChildren(...options);
  }
  if(this.targetChoice){
   this.targetChoice.value=this.targetMode;this.targetChoice.disabled=!this.bound()||this.v.live.ready!==true||!!this.flight;
   for(const o of Array.from(this.targetChoice.options||this.targetChoice.children||[])){if(o.value==='self_pet')o.disabled=!this.capabilities?.self_casters?.length;if(o.value==='other_pet')o.disabled=!this.otherChoice||!this.capabilities?.other_pet_casters?.length}
  }
  if(this.otherChoice){
   const targets=this.targetMode==='other_pet'?this.otherTargets():[];
   if(this.otherSlot===null&&targets.length&&!this.preview){
    this.chosenOther=copy(targets[0]);this.otherSlot=this.chosenOther.kind;
   }
   const next=targets.find(t=>t.kind===this.otherSlot);
   if(next&&!sameTarget(next,this.chosenOther)){this.otherSlot=-1;this.chosenOther=null}
   const signature=JSON.stringify([this.otherSlot===-1,targets.map(t=>[t,this.world.pets['0:'+t.kind].name])]);
   if(signature!==this.otherSignature){
    this.otherSignature=signature;const options=targets.map(t=>{const p=this.world.pets['0:'+t.kind],o=this.doc.createElement('option');o.value=String(t.kind);o.textContent=`出战槽 ${t.kind+1} · ${typeof p.name==='string'?p.name:'宠物 '+t.resource} · ${t.level} 级`;return o});
    if(!options.length){const o=this.doc.createElement('option');o.value='';o.textContent='暂无可选择的另一只出战宠物';options.push(o)}
    else if(this.otherSlot===-1)this.prompt(options,'目标宠');
    this.otherChoice.replaceChildren(...options);
   }
   if(this.otherLabel)this.otherLabel.hidden=this.targetMode!=='other_pet';
   this.otherChoice.hidden=this.targetMode!=='other_pet';this.otherChoice.value=this.otherSlot==null||this.otherSlot<0?'':String(this.otherSlot);this.otherChoice.disabled=this.targetMode!=='other_pet'||!this.bound()||this.v.live.ready!==true||!!this.flight||!targets.length;
  }
  choice.value=this.selectedSlot==null||this.selectedSlot<0?'':String(this.selectedSlot);choice.disabled=!this.bound()||this.v.live.ready!==true||!!this.flight||!rows.length;
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='施法宠、目标、位置、MP 或连接已变化，请重新预览。'}
  const p=this.preview,gate=this.gate(),op=this.bound()?this.operation:null;
  if(!op||op.request_id!==this.endNotice||!sameCaster(op.caster,this.world?.pets?.['0:'+op.caster.slot]))this.endNotice=null;
  const ended=this.endNotice?`收到出战槽 ${op.caster.slot+1} 的遮蔽术结束通知。通知未标明开始时间。`:'';
  this.$('select').textContent=`预览${this.skillLabel()}`;this.$('confirm').textContent=`确认施放${this.skillLabel()}`;
  this.$('select').disabled=!!gate;this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!p;
  this.$('preview').textContent=p?`出战槽 ${p.caster.slot+1}：${p.name} → ${p.kind==='pet_positive_other'?`出战槽 ${p.target.kind+1} · ${typeof this.world.pets['0:'+p.target.kind]?.name==='string'?this.world.pets['0:'+p.target.kind].name:'宠物 '+p.target.resource} · ${p.target.level} 级`:p.target.kind===3?'本人':'施法宠自己'}。遮蔽术 3 级，消耗此宠 16 MP（当前 ${p.mp}），${p.kind==='pet_positive_other'?'两宠距离不超过 8 格':p.target.kind===3?'距离不超过 8 格':'目标为施法宠自身'}，此宠技能共享冷却 5 秒；实际效果以服务器结果为准。`:`选择施法宠，对${this.targetMode==='other_pet'?'另一只自己的出战宠':this.targetMode==='self_pet'?'施法宠自己':'本人'}预览遮蔽术后确认；取消不发送请求。`;
  const history=this.bound()&&this.previous?'此前遮蔽术记录：'+this.describe(this.previous)+' 新登录不会补记旧请求成功。':'';
  this.$('status').textContent=[op?this.describe(op):history,ended,this.note,gate,this.observation(),this.selected()?`此宠施放等待 ${this.selected().profile.cooldown_ms/1000} 秒；距离、射线与施放结果由服务器最终判定。`:'距离、射线与施放结果由服务器最终判定。'].filter(Boolean).join(' ');
 }
}
root.PetPositiveUI=PetPositiveUI;
if(typeof module==='object'&&module.exports)module.exports=PetPositiveUI;
})(typeof window==='object'?window:globalThis);
