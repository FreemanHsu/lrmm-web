/* One pocket unequip preview; four independent authoritative observations. */
(function(root){
'use strict';
const obj=x=>!!x&&typeof x==='object'&&!Array.isArray(x),copy=x=>JSON.parse(JSON.stringify(x));
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const pos=x=>uint(x)&&x>0,id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const exact=(x,ks)=>obj(x)&&Object.keys(x).length===ks.length&&ks.every(k=>Object.hasOwn(x,k));
const equal=(a,b)=>a===b||(Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i])))||(obj(a)&&obj(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k])));
const array=(x,n,max)=>Array.isArray(x)&&x.length===n&&x.every(v=>uint(v,max));
const itemKeys=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const profileKeys=['item','profile_id','source_count','duration_type'];
const fixedKeys=['kind','request_id','epoch','entry_generation','pocket_slot','equipment_slot','source_generation','profile_id','expected_pet','expected_bag_slot','item','duration'];
const observationKeys=['inventory','stats_before','removal','stats_after','rejection'];
const flags=['inventory_observed','stats_before_observed','removal_observed','stats_after_observed'];
const opKeys=[...fixedKeys,'status',...flags,'partial_observed','hidden_source_fields_verified','observations'];
const locked=['pending','unconfirmed','conflict'];
const labels={pending:'等待返还、两次属性同步与装备移除；已发送请求不能撤销。',confirmed:'服务器已确认物品返还、装备脱下与最终属性同步。',rejected:'服务器拒绝本次脱下，未观察到成功结果。',unconfirmed:'结果未确认，请同步当前连接核对；不会重发。',conflict:'实际结果冲突，请同步当前连接核对；不会重发。'};
function validItem(i,maxSlot=79){return exact(i,itemKeys)&&uint(i.slot,maxSlot)&&uint(i.item,65535)&&uint(i.count,65535)&&uint(i.duration,4294967295)&&['option','option_level','synergy','synergy_level'].every(k=>uint(i[k],255))}
function validInventory(inv){return exact(inv,['pocket','equipment'])&&['pocket','equipment'].every(g=>obj(inv[g])&&Object.entries(inv[g]).every(([k,v])=>validItem(v,g==='pocket'?79:14)&&k===String(v.slot)))}
function firstBag(inv){if(!validInventory(inv))return -1;for(let i=0;i<80;i++)if(!Object.hasOwn(inv.pocket,String(i)))return i;return -1}
const gogglesProfile='t1802-f7e6f5d68461127d2c080924bbf0e4a6429b26937f1c945bf181d28d00c27781';
const profileMatches=(item,key)=>item===3306?key===gogglesProfile:item===3709&&typeof key==='string'&&!!key.trim()&&key!==gogglesProfile;
function validProfile(p){return exact(p,profileKeys)&&profileMatches(p.item,p.profile_id)&&p.source_count===1&&p.duration_type===1}
function validOrigin(p){
 const o=p?.origin;
 if(!obj(o)||!uint(o.storage,1)||!uint(o.slot,o.storage===0?2:19)||typeof o.record_hex!=='string'||!/^[0-9a-f]{240}$/.test(o.record_hex)||typeof o.raw_hash!=='string'||!/^[0-9a-f]{64}$/.test(o.raw_hash))return false;
 // _rows adds raw aliases only when the current address equals the origin.
 // A converted pocket keeps the actual earlier 67, including its old address.
 const same=p.storage===o.storage&&p.slot===o.slot;
 return ['record_hex','raw_hash'].every(k=>(same||Object.hasOwn(p,k))?p[k]===o[k]:true);
}
function validPet(p){
 return obj(p)&&uint(p.budget,255)&&uint(p.sex,255)&&uint(p.record91,255)&&typeof p.provenance==='string'&&p.provenance.length>0&&['experience','base_experience','next_experience'].every(k=>typeof p[k]==='string'&&/^(?:0|[1-9][0-9]*)$/.test(p[k])&&p[k].length<=20&&BigInt(p[k])<=18446744073709551615n)&&p.storage===1&&uint(p.slot,19)&&pos(p.generation)&&uint(p.projection_revision)&&p.stats_current===true&&p.variant===0&&uint(p.resource,65535)&&p.resource>0&&typeof p.name==='string'&&uint(p.level,65535)&&uint(p.equipment_slots,3)&&array(p.equipment_items,3,65535)&&array(p.equipment_durations,3,4294967295)&&array(p.stats,14,65535)&&p.hp===p.stats[10]&&p.max_hp===p.stats[12]&&p.hp>0&&p.hp<=p.max_hp&&p.stats[11]<=p.stats[13]&&uint(p.synergy,255)&&validOrigin(p);
}
function sourceShape(p,slot){
 if(!validPet(p)||!uint(slot,2)||slot>=p.equipment_slots||!p.equipment_durations[slot])return false;
 const selected=p.equipment_items[slot];
 if(selected===3306)return p.equipment_durations[slot]<=54000&&p.equipment_items.every((item,i)=>i===slot||(item===0&&p.equipment_durations[i]===0));
 return selected===3709&&p.equipment_items.every((item,i)=>(item===0)===(p.equipment_durations[i]===0)&&(i>=p.equipment_slots?item===0:item===0||item===3709));
}
function fixedEqual(a,b){return fixedKeys.every(k=>equal(a[k],b[k]))}
function advance(old,next){return !old||(fixedEqual(old,next)&&(old.status==='pending'?observationKeys.every(k=>old.observations[k]===null||equal(old.observations[k],next.observations[k])):equal(old,next)))}
class PetUnequipUI{
 constructor(view){
  this.v=view;this.$=key=>document.getElementById('pet-unequip-'+key);this.serial=0;this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.history=null;this.focus=null;this.receipts=new Map();this.confirming=false;
  this.slots=document.createElement('div');this.slots.className='gear-slots';
  this.$('preview').before?.(this.slots);this.clear();
  this.updateHistory=root.EquipmentUI?.mountHistory?.(this.$('receipts'));
  this.$('source').onchange=()=>this.choose();
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 // Local only. The host supplies a separate, non-recursive other-owner gate.
 get busy(){return !!(this.flight||this.request||this.unknown||locked.includes(this.operation?.status))}
 clear(){this.serial++;this.world=null;this.profiles={};this.choice=null;this.source='';this.note='等待完整入图与宠物同步。';this.paint()}
 entryNow(){return typeof this.v.getEntry==='function'?this.v.getEntry():null}
 identity(){const p=this.world?.player;return p?{name:p.name,type:p.type,entity_id:p.entity_id}:null}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,entry:this.entry,world:this.world,map:this.world?.map,identity:copy(this.identity())}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.entry===this.entry&&c.entry===this.entryNow()&&c.world===this.world&&c.map===this.world?.map&&equal(c.identity,this.identity())}
 gate(ignoreOwn=false){
  const other=typeof this.v.externalBusy!=='function'||this.v.externalBusy()!==false;
  const w=this.world,p=w?.player;
  if(this.v.live.ready!==true||!w||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||!pos(this.entry)||this.entryNow()!==this.entry||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true||!validInventory(w.inventory)||!obj(w.pets)||typeof p?.name!=='string'||!p.name||!uint(p.type,255)||!uint(p.entity_id,65535))return '等待完整入图、角色与来源同步。';
  if(!uint(p.hp,65535)||!uint(p.max_hp,65535)||!p.hp||p.hp>p.max_hp||p.status===1)return '角色当前无法操作。';
  if((!ignoreOwn&&this.busy)||other||this.v.live.pending?.size)return '请等待当前操作完成或同步未确认结果。';
  return '';
 }
 profile(item){const p=this.profiles?.[item];return validProfile(p)&&p.item===item?p:null}
 sourceReason(p,slot){
  if(p?.hp===0)return '宠物已死亡，请先复活';
  if(!validPet(p))return '等待完整的口袋宠物状态';
  if(slot>=p.equipment_slots)return '装备槽尚未开放';
  if(p.equipment_items[slot]===0&&p.equipment_durations[slot]===0)return '装备槽为空';
  if(p.equipment_items.some((item,i)=>(item===0)!==(p.equipment_durations[i]===0)))return '装备与实际时长不一致';
  if(p.equipment_items.some((item,i)=>i>=p.equipment_slots&&item!==0))return '未开放槽存在不一致的装备数据';
  const item=p.equipment_items[slot];
  if(!this.profile(item))return '该物品当前未开放脱下';
  if(item===3306&&p.equipment_durations[slot]>54000)return '精确护镜时长异常，请同步后核对';
  if(!sourceShape(p,slot))return '该装备组合暂不支持脱下';
  if(firstBag(this.world?.inventory)<0)return '请检查背包并腾出一个空槽';
  return '';
 }
 candidate(source=this.source){
  if(!/^(?:[0-9]|1[0-9]):[0-2]$/.test(source))return null;
  const [slot,equipment_slot]=source.split(':').map(Number),p=this.world?.pets?.[`1:${slot}`];
  if(this.sourceReason(p,equipment_slot)||p.slot!==slot)return null;
  return {pet:p,equipment_slot,expected_bag_slot:firstBag(this.world.inventory),profile:this.profile(p.equipment_items[equipment_slot]),inventory:this.world.inventory,player:this.world.player};
 }
 choiceValid(c=this.choice){return !!c&&this.current(c)&&equal(c.data,this.candidate(c.source))}
 choose(){
  this.source=this.$('source').value;this.choice=null;this.note='';
  if(!this.gate()){
   const data=this.candidate();if(data)this.choice={...this.context(),source:this.source,data:copy(data)};
  }
  this.paint();
 }
 cancel(){this.choice=null;this.source='';this.note=this.busy?'已隐藏预览；已发送请求不能取消，仍等待服务器结果。':'已取消预览，未发送请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){
  if(!obj(op)||!exact(op,Object.hasOwn(op,'prior_session')?[...opKeys,'prior_session']:opKeys)||(Object.hasOwn(op,'prior_session')&&op.prior_session!==true)||op.kind!=='pet_equipment_unequip'||!id(op.request_id)||!uint(op.epoch)||op.epoch!==epoch||!pos(op.entry_generation)||!uint(op.pocket_slot,19)||!uint(op.equipment_slot,2)||!uint(op.expected_bag_slot,79)||!pos(op.source_generation)||typeof op.profile_id!=='string'||!op.profile_id.trim()||!sourceShape(op.expected_pet,op.equipment_slot)||op.expected_pet.slot!==op.pocket_slot||op.expected_pet.generation!==op.source_generation||op.item!==op.expected_pet.equipment_items[op.equipment_slot]||!profileMatches(op.item,op.profile_id)||op.duration!==op.expected_pet.equipment_durations[op.equipment_slot]||!Object.hasOwn(labels,op.status)||![...flags,'partial_observed'].every(k=>typeof op[k]==='boolean')||op.hidden_source_fields_verified!==false||!exact(op.observations,observationKeys))return false;
  const o=op.observations,i=o.inventory,b=o.stats_before,m=o.removal,a=o.stats_after,r=o.rejection;
  if(i!==null&&(!exact(i,['sequence','item'])||!uint(i.sequence)||!validItem(i.item)||i.item.slot!==op.expected_bag_slot||i.item.item!==op.item||i.item.count!==1||i.item.duration!==op.duration))return false;
  if(i&&op.item===3306&&['option','option_level','synergy','synergy_level'].some(k=>i.item[k]!==0))return false;
  for(const stats of [b,a])if(stats!==null&&(!exact(stats,['sequence','stats','synergy'])||!uint(stats.sequence)||!array(stats.stats,14,65535)||!uint(stats.synergy,255)))return false;
  if(m!==null&&(!exact(m,['sequence','storage','slot','equipment_slot','reason'])||!uint(m.sequence)||m.storage!==1||m.slot!==op.pocket_slot||m.equipment_slot!==op.equipment_slot||m.reason!==0))return false;
  if(r!==null&&(!exact(r,['sequence','kind','code'])||!uint(r.sequence)||!uint(r.kind,255)||!uint(r.code,255)))return false;
  const stages=[i,b,m,a];
  if(!flags.every((flag,n)=>op[flag]===(stages[n]!==null))||stages.some((stage,n)=>stage!==null&&n>0&&(stages[n-1]===null||stage.sequence<=stages[n-1].sequence)))return false;
  if(r&&stages.some(stage=>stage!==null&&stage.sequence>=r.sequence))return false;
  const seen=stages.some(x=>x!==null);
  if(op.partial_observed!==(seen&&op.status!=='confirmed'))return false;
  if(op.status==='pending'&&(r!==null||a!==null))return false;
  if(op.status==='confirmed'&&(stages.some(x=>x===null)||r!==null))return false;
  if(op.status==='rejected'&&(seen||!r||r.kind!==2||![2,255].includes(r.code)))return false;
  return true;
 }
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true||op.entry_generation!==this.entry||(this.focus&&op.request_id!==this.focus)||this.request&&!fixedEqual(this.request,op)||!advance(this.operation,op)||!advance(this.receipts.get(op.request_id),op))return false;
  this.focus=op.request_id;this.operation=copy(op);this.receipts.set(op.request_id,copy(op));this.choice=null;this.source='';this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state){
  if(!obj(state)||state.epoch!==this.v.live.epoch||!uint(state.epoch))return;
  const newEntry=this.boundEpoch!==state.epoch||pos(state.entry_generation)&&pos(this.entry)&&state.entry_generation!==this.entry;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=this.v.live.generation;this.entry=state.entry_generation;this.world=state.world;this.choice=null;this.source='';this.note='';
  const cap=state.pet_unequip_capabilities;
  this.profiles=exact(cap,['items'])&&obj(cap.items)&&Object.entries(cap.items).every(([key,p])=>validProfile(p)&&key===String(p.item))?copy(cap.items):{};
  if(newEntry){this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.history=null;this.focus=null;this.receipts.clear()}
  this.drawnCount=null;
  const rows=state.pet_unequip_operations;
  let own=false;
  if(Array.isArray(rows)&&rows.length<=256&&rows.every(r=>this.validOperation(r)&&r.prior_session!==true&&r.entry_generation===this.entry)&&new Set(rows.map(r=>r.request_id)).size===rows.length){
   for(const row of rows){const old=this.receipts.get(row.request_id);if(advance(old,row))this.receipts.set(row.request_id,copy(row))}
   const match=this.focus&&rows.find(r=>r.request_id===this.focus);if(match)own=this.applyOperation(match);
  }
  const op=state.pet_unequip_operation;
  if(op?.prior_session===true){if(this.validOperation(op,op.epoch)&&op.status!=='pending'&&(op.epoch<state.epoch||op.epoch===state.epoch&&op.entry_generation<this.entry))this.history=copy(op)}
  else if(op&&!own)this.applyOperation(op);
  this.paint();
 }
 event(event){
  if(!obj(event)||event.epoch!==undefined&&event.epoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation)return;
  if(event.type==='phase'&&event.phase!=='online'){this.clear();return}
  if(!this.world||this.boundEpoch!==this.v.live.epoch||this.entry!==this.entryNow())return;
  if(event.type==='pet_equipment_operation'&&event.epoch===this.v.live.epoch&&event.operation?.kind==='pet_equipment_unequip')this.applyOperation(event.operation);
  this.paint();
 }
 async confirm(){
  if(this.confirming)return;this.confirming=true;
  let token=null;
  try{
   this.paint();if(this.gate()||!this.choiceValid())return;
   const c=this.choice,rid=crypto.randomUUID();
   if(!id(rid)||this.gate()||!this.choiceValid(c))return;
   const d=c.data,body={epoch:c.epoch,entry_generation:c.entry,request_id:rid,pocket_slot:d.pet.slot,equipment_slot:d.equipment_slot,expected_pet:copy(d.pet),expected_bag_slot:d.expected_bag_slot};
   token={...c,request_id:rid};
   const previous=this.operation,previousFocus=this.focus;
   this.request={kind:'pet_equipment_unequip',...copy(body),source_generation:d.pet.generation,profile_id:d.profile.profile_id,item:d.pet.equipment_items[d.equipment_slot],duration:d.pet.equipment_durations[d.equipment_slot]};
   this.flight=token;this.operation=null;this.focus=rid;this.unknown=false;this.choice=null;this.source='';this.note='正在提交一次脱下，等待服务器结果。';this.paint();
   // Rendering/host getters can synchronously change eligibility. No await here.
   if(this.gate(true)||this.flight!==token||this.request?.request_id!==rid||this.operation||this.unknown||!this.current(token)||!this.choiceValid(c)){
    if(this.flight===token){this.flight=null;this.request=null;this.operation=previous;this.focus=previousFocus;this.note='来源或共同状态已变化，未发送请求。';this.paint()}
    return;
   }
   try{
    this.confirming=false;
    const result=await this.v.live.post('/api/pets/equipment/unequip',body);
    if(!this.current(token)||this.request?.request_id!==rid)return;
    if(!this.applyOperation(result)&&!this.operation){this.unknown=true;this.note='请求已返回，完整结果仍待同步；不会重发。'}
   }catch(error){
    if(!this.current(token)||this.request?.request_id!==rid)return;
    if(error?.serverRejected&&!this.operation){this.request=null;this.focus=previousFocus;this.operation=previous;this.note='网关未提交脱下：'+String(error.message||'请求被拒绝')}
    else{this.unknown=true;this.note='脱下结果未明，请同步当前连接核对；不会重发。'}
   }
  }finally{
   this.confirming=false;
   if(token&&this.flight===token)this.flight=null;
   if(token&&this.current(token))this.paint();
  }
 }
 itemName(item){return typeof this.v.itemName==='function'?String(this.v.itemName(item)):`物品 ${item}`}
 describe(op){
  const o=op.observations,progress=`返还物品 ${o.inventory?'已确认':'待确认'} → 属性更新 ${o.stats_before?'已确认':'待确认'} → 装备移除 ${o.removal?'已确认':'待确认'} → 最终属性同步 ${o.stats_after?'已确认':'待确认'}`;
  const i=o.inventory?.item,returned=i?` 实际返还：背包 ${i.slot} · ${this.itemName(i.item)}（${i.item}）× ${i.count} · 实际时长 ${i.duration} · 附加 ${i.option}/${i.option_level} · 协同 ${i.synergy}/${i.synergy_level}。`:'';
  const changes=op.status==='confirmed'?root.EquipmentUI?.compareStats?.(op.expected_pet,o.stats_after,true):'';
  return `${op.expected_pet.name}（口袋 ${op.pocket_slot}） · 装备槽 ${op.equipment_slot} · ${this.itemName(op.item)} · ${labels[op.status]} ${progress}${returned} ${changes||''}`+(o.rejection?` 服务器提示 kind=${o.rejection.kind} code=${o.rejection.code}。`:'');
 }
 paintSlots(rows,gate){
  const signature=JSON.stringify([this.serial,rows,!!gate]);
  if(this.slots.gearRows===signature)return;
  this.slots.gearRows=signature;
  this.slots.replaceChildren(...rows.map(row=>{
   const node=document.createElement('div');node.className='gear-slot';
   const name=document.createElement('strong');name.textContent=row.label;
   const detail=document.createElement('span');detail.className='gear-attributes';detail.textContent=row.detail;
   if(row.reason){
    const reason=document.createElement('small');reason.className='gear-warning';reason.textContent=row.reason;
    node.replaceChildren(name,detail,reason);
   }else{
    const preview=document.createElement('button');
    preview.type='button';preview.className='gear-shortcut';preview.textContent='预览脱下';preview.disabled=!!gate;
    preview.onclick=()=>{
     if(this.slots.gearRows!==signature||this.gate())return;
     const candidate=this.candidate(row.value);
     if(!candidate||candidate.pet.generation!==row.generation||candidate.profile.item!==row.item||candidate.pet.equipment_durations[candidate.equipment_slot]!==row.duration)return;
     this.$('source').value=row.value;this.choose();this.$('source').focus?.();
    };
    node.replaceChildren(name,detail,preview);
   }
   return node;
  }));
 }
 paint(){
  if(this.choice&&!this.choiceValid()){this.choice=null;this.source='';this.note='完整来源、背包、角色或连接已变化，请重新选择。'}
  const option=(value,textContent,disabled=false)=>({value,textContent,disabled});
  const update=(node,...rows)=>{
   const signature=JSON.stringify(rows);
   if(node.gearRows===signature)return;
   node.replaceChildren(...rows.map(row=>Object.assign(document.createElement('option'),row)));
   node.gearRows=signature;
  };
  const sources=[],rows=[];
  for(const storage of [1,0])for(let slot=0;slot<(storage?20:3);slot++){
   const p=this.world?.pets?.[`${storage}:${slot}`];if(!obj(p))continue;
   for(let equip=0;equip<3;equip++){
    const item=p.equipment_items?.[equip],duration=p.equipment_durations?.[equip];
    if(!item&&!duration)continue;
    const reason=!storage?'出战中，仅供查看':p.slot===slot?this.sourceReason(p,equip):'宠物槽位不一致';
    const label=`${storage?'口袋 '+slot:'出战 '+(slot+1)} · ${String(p.name||'未命名宠物')} · 装备槽 ${equip}`;
    const detail=`${item?this.itemName(item):'物品待同步'} · 实际时长 ${duration??'未知'}`;
    const value=`${slot}:${equip}`;
    rows.push({label,detail,reason,value,generation:p.generation,item,duration});
    if(storage)sources.push(option(value,`${label} · ${detail}${reason?' · '+reason:''}`,!!reason));
   }
  }
  const gate=this.gate();
  this.paintSlots(rows,gate);
  sources.sort((a,b)=>Number(a.disabled)-Number(b.disabled));
  if(!sources.length)sources.push(option('','当前口袋宠物没有已穿装备。',true));
  update(this.$('source'),option('','请选择当前口袋宠物已装物品…'),...sources);this.$('source').value=this.source;this.$('source').disabled=!!gate||sources.every(row=>row.disabled);
  const c=this.choice;
  const preview=c?`${c.data.pet.name}（口袋 ${c.data.pet.slot}）装备槽 ${c.data.equipment_slot} · ${this.itemName(c.data.profile.item)} · 实际时长 ${c.data.pet.equipment_durations[c.data.equipment_slot]} → 服务器当前首空背包 ${c.data.expected_bag_slot}。返还物品的附加字段以服务器实际结果为准；确认后等待返还、属性更新、装备移除与最终属性同步。`:!rows.length?'当前没有已穿的宠物装备。':'更换装备时，请先确认脱下，等物品返还、装备移除和属性同步后，再单独选择新装备穿上。';
  if(this.$('preview').textContent!==preview)this.$('preview').textContent=preview;
  this.$('confirm').disabled=!!gate||!c;this.$('cancel').disabled=!c&&!this.source;
  const status=[this.operation?this.describe(this.operation):this.request?'已提交，等待本次请求的服务器收据；不会重发。':'',this.note,gate].filter(Boolean).join(' ');
  if(this.$('status').textContent!==status)this.$('status').textContent=status;
  if(this.drawnHistory===this.history&&this.drawnCount===this.receipts.size&&this.drawnReceipt===this.operation)return;
  this.drawnHistory=this.history;this.drawnCount=this.receipts.size;this.drawnReceipt=this.operation;
  const receiptNodes=[];
  if(this.history){const n=document.createElement('div');n.textContent='上次历史（不确认本次操作）：'+this.describe(this.history);receiptNodes.push(n)}
  for(const op of this.receipts.values()){const n=document.createElement('div');n.textContent=`请求 ${op.request_id}：`+this.describe(op);receiptNodes.push(n)}
  this.$('receipts').replaceChildren(...receiptNodes);
  this.updateHistory?.(receiptNodes.length);
 }
}
root.PetUnequipUI=PetUnequipUI;
})(window);
