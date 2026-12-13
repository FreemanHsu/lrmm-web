/* One pocket equip preview and authoritative 85 -> 4E -> BC receipts. */
(function(root){
'use strict';
const obj=x=>!!x&&typeof x==='object'&&!Array.isArray(x),copy=x=>JSON.parse(JSON.stringify(x));
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const pos=x=>uint(x)&&x>0,id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const exact=(x,ks)=>obj(x)&&Object.keys(x).length===ks.length&&ks.every(k=>Object.hasOwn(x,k));
const equal=(a,b)=>a===b||(Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i])))||(obj(a)&&obj(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k])));
const array=(x,n,max)=>Array.isArray(x)&&x.length===n&&x.every(v=>uint(v,max));
const itemKeys=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const profileKeys=['item','profile_id','required_level','source_count','duration_type'];
const fixedKeys=['kind','request_id','epoch','entry_generation','pocket_slot','equipment_slot','bag_slot','source_generation','profile_id','expected_pet','expected_item'];
const opKeys=[...fixedKeys,'status','inventory_observed','equipment_observed','stats_observed','partial_observed','observations'];
const observationKeys=['inventory','equipment','stats','rejection'];
const locked=['pending','unconfirmed','conflict'];
const labels={pending:'等待背包、装备与宠物属性确认；已发送请求不能撤销。',confirmed:'服务器已确认源物品、穿装结果和宠物统计。',rejected:'服务器拒绝本次穿装，未观察到消费。',unconfirmed:'结果未确认，请同步当前连接核对；不会重发。',conflict:'实际结果冲突，请同步当前连接核对；不会重发。'};
const gogglesProfile='t1802-f7e6f5d68461127d2c080924bbf0e4a6429b26937f1c945bf181d28d00c27781';
const supported=item=>item===3709||item===3306;
const profileMatches=(item,key)=>item===3306?key===gogglesProfile:item===3709&&typeof key==='string'&&!!key.trim()&&key!==gogglesProfile;
function validItem(i){return exact(i,itemKeys)&&uint(i.slot,79)&&supported(i.item)&&i.count===1&&uint(i.duration,i.item===3306?54000:4294967295)&&i.duration>0&&['option','option_level','synergy','synergy_level'].every(k=>i[k]===0)}
function validProfile(p){return exact(p,profileKeys)&&profileMatches(p.item,p.profile_id)&&uint(p.required_level,65535)&&(p.item!==3306||p.required_level===0)&&p.source_count===1&&p.duration_type===1}
function compatible(p,item){
 // No evidence for combining goggles. Badges keep the original first-empty rule.
 return item===3306?p.equipment_items.every(i=>i===0)&&p.equipment_durations.every(d=>d===0):
  item===3709&&p.equipment_items.every(i=>i===0||i===3709);
}
function validOrigin(p){
 const o=p?.origin;
 if(!obj(o)||!uint(o.storage,1)||!uint(o.slot,o.storage===0?2:19)||typeof o.record_hex!=='string'||!/^[0-9a-f]{240}$/.test(o.record_hex)||typeof o.raw_hash!=='string'||!/^[0-9a-f]{64}$/.test(o.raw_hash))return false;
 // _rows adds raw aliases only when the current address equals the origin.
 // A converted pocket keeps the actual earlier 67, including its old address.
 const same=p.storage===o.storage&&p.slot===o.slot;
 return ['record_hex','raw_hash'].every(k=>(same||Object.hasOwn(p,k))?p[k]===o[k]:true);
}
function validPet(p){
 if(!obj(p)||!uint(p.budget,255)||!uint(p.sex,255)||!uint(p.record91,255)||typeof p.provenance!=='string'||!p.provenance)return false;
 if(!['experience','base_experience','next_experience'].every(k=>typeof p[k]==='string'&&/^(?:0|[1-9][0-9]{0,19})$/.test(p[k])&&BigInt(p[k])<=18446744073709551615n))return false;
 return obj(p)&&p.storage===1&&uint(p.slot,19)&&pos(p.generation)&&uint(p.projection_revision)&&p.stats_current===true&&p.variant===0&&uint(p.resource,65535)&&p.resource>0&&typeof p.name==='string'&&uint(p.level,65535)&&uint(p.equipment_slots,3)&&array(p.equipment_items,3,65535)&&array(p.equipment_durations,3,4294967295)&&array(p.stats,14,65535)&&p.hp===p.stats[10]&&p.max_hp===p.stats[12]&&p.hp>0&&p.hp<=p.max_hp&&p.stats[11]<=p.stats[13]&&uint(p.synergy,255)&&validOrigin(p);
}
function firstEmpty(p){return p.equipment_items.findIndex((item,s)=>s<p.equipment_slots&&item===0&&p.equipment_durations[s]===0)}
function fixedEqual(a,b){return fixedKeys.every(k=>equal(a[k],b[k]))}
function advance(old,next){return !old||(fixedEqual(old,next)&&(old.status==='pending'?observationKeys.every(k=>old.observations[k]===null||equal(old.observations[k],next.observations[k])):equal(old,next)))}
class PetEquipmentUI{
 constructor(view){
  this.v=view;this.$=key=>document.getElementById('pet-equipment-'+key);this.serial=0;this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.history=null;this.focus=null;this.receipts=new Map();this.confirming=false;this.clear();
  this.updateHistory=root.EquipmentUI?.mountHistory?.(this.$('receipts'));
  this.$('source').onchange=()=>this.choose('source');this.$('target').onchange=()=>this.choose('target');
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 // Local only. The host supplies a separate, non-recursive other-owner gate.
 get busy(){return !!(this.flight||this.request||this.unknown||locked.includes(this.operation?.status))}
 clear(){this.serial++;this.world=null;this.profiles={};this.choice=null;this.source='';this.target='';this.note='等待完整入图与宠物同步。';this.paint()}
 entryNow(){return typeof this.v.getEntry==='function'?this.v.getEntry():null}
 identity(){const p=this.world?.player;return p?{name:p.name,type:p.type,entity_id:p.entity_id}:null}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,entry:this.entry,world:this.world,map:this.world?.map,identity:copy(this.identity())}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.entry===this.entry&&c.entry===this.entryNow()&&c.world===this.world&&c.map===this.world?.map&&equal(c.identity,this.identity())}
 gate(ignoreOwn=false){
  const other=typeof this.v.externalBusy!=='function'||this.v.externalBusy()!==false;
  const w=this.world,p=w?.player;
  if(this.v.live.ready!==true||!w||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||!pos(this.entry)||this.entryNow()!==this.entry||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true||!obj(w.inventory?.pocket)||!obj(w.inventory?.equipment)||!obj(w.pets)||typeof p?.name!=='string'||!p.name||!uint(p.type,255)||!uint(p.entity_id,65535))return '等待完整入图、角色与来源同步。';
  if(!uint(p.hp,65535)||!uint(p.max_hp,65535)||!p.hp||p.hp>p.max_hp||p.status===1)return '角色当前无法操作。';
  if((!ignoreOwn&&this.busy)||other||this.v.live.pending?.size)return '请等待当前操作完成或同步未确认结果。';
  return '';
 }
 profile(item){const p=this.profiles?.[item];return validProfile(p)&&p.item===item?p:null}
 sourceReason(i){
  if(!this.profile(i?.item))return '当前未开放穿装';
  if(i.count!==1)return '需单件普通宠物装备';
  if(!uint(i.duration,i.item===3306?54000:4294967295)||!i.duration)return '缺少有效时长';
  return validItem(i)?'':'物品附加字段不受支持';
 }
 targetReason(p,item){
  if(p?.hp===0)return '宠物已死亡，请先复活';
  if(!validPet(p))return '等待完整的口袋宠物状态';
  const profile=this.profile(item);if(!profile)return '请先选择可穿的宠物装备';
  if(p.level<profile.required_level)return `需要宠物等级 ${profile.required_level}`;
  if(!p.equipment_slots)return '尚未开放装备槽';
  if(firstEmpty(p)<0)return p.equipment_items.slice(0,p.equipment_slots).every(Boolean)?'装备槽已满，请先单独脱下':'空槽时长尚未清零';
  if(!compatible(p,item))return item===3306?'精确护镜仅可单独穿戴，请先脱下已有装备并核对时长':'当前已装物品不能与本件搭配';
  return '';
 }
 candidate(source=this.source,target=this.target){
  if(!/^(?:[0-9]|[1-7][0-9])$/.test(source)||! /^(?:[0-9]|1[0-9])$/.test(target))return null;
  const i=this.world?.inventory?.pocket?.[source],p=this.world?.pets?.[`1:${target}`];
  if(this.sourceReason(i)||this.targetReason(p,i.item)||i.slot!==Number(source)||p.slot!==Number(target))return null;
  return {item:i,pet:p,profile:this.profile(i.item),equipment_slot:firstEmpty(p),player:this.world.player,inventory:this.world.inventory};
 }
 choiceValid(c=this.choice){return !!c&&this.current(c)&&equal(c.data,this.candidate(c.source,c.target))}
 previewSource(item){
  if(this.gate()||this.sourceReason(item)||!equal(this.world.inventory.pocket[item.slot],item))return false;
  // A new hand-off from the bag must not silently retain an earlier pet.
  this.target='';this.$('source').value=String(item.slot);this.choose('source');
  return this.source===String(item.slot);
 }
 selected(kind){
  return kind==='source'?this.world?.inventory?.pocket?.[this.source]:this.world?.pets?.['1:'+this.target];
 }
 selectionValid(){
  return ['source','target'].every(kind=>!this[kind]||equal(this[kind+'Before'],this.selected(kind)));
 }
 choose(kind){
  if(!this.selectionValid()){
   this.source='';this.target='';this.choice=null;this.note='所选装备或宠物已变化，请重新选择。';this.paint();return;
  }
  this[kind]=this.$(kind).value;this.choice=null;this.note='';
  if(kind==='source')this.target='';
  this[kind+'Before']=copy(this.selected(kind)??null);
  if(!this.gate()){
   const data=this.candidate();if(data)this.choice={...this.context(),source:this.source,target:this.target,data:copy(data)};
  }
  this.paint();
 }
 cancel(){this.choice=null;this.source='';this.target='';this.note=this.busy?'已隐藏预览；已发送请求不能取消，仍等待服务器结果。':'已取消预览，未发送请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){
  if(!obj(op)||!exact(op,Object.hasOwn(op,'prior_session')?[...opKeys,'prior_session']:opKeys)||(Object.hasOwn(op,'prior_session')&&op.prior_session!==true)||op.kind!=='pet_equipment'||!id(op.request_id)||!uint(op.epoch)||op.epoch!==epoch||!pos(op.entry_generation)||!uint(op.pocket_slot,19)||!uint(op.equipment_slot,2)||!uint(op.bag_slot,79)||!pos(op.source_generation)||typeof op.profile_id!=='string'||!op.profile_id.trim()||!validItem(op.expected_item)||!validPet(op.expected_pet)||op.expected_item.slot!==op.bag_slot||op.expected_pet.slot!==op.pocket_slot||op.expected_pet.generation!==op.source_generation||firstEmpty(op.expected_pet)!==op.equipment_slot||!Object.hasOwn(labels,op.status)||!['inventory_observed','equipment_observed','stats_observed','partial_observed'].every(k=>typeof op[k]==='boolean')||!exact(op.observations,observationKeys))return false;
  if(!profileMatches(op.expected_item.item,op.profile_id)||!compatible(op.expected_pet,op.expected_item.item))return false;
  const o=op.observations,i=o.inventory,e=o.equipment,s=o.stats,r=o.rejection;
  if(i!==null&&(!exact(i,['sequence','source_after'])||!uint(i.sequence)||i.source_after!==null))return false;
  if(e!==null&&(!exact(e,['sequence','item','duration'])||!uint(e.sequence)||e.item!==op.expected_item.item||e.duration!==op.expected_item.duration))return false;
  if(s!==null&&(!exact(s,['sequence','stats','synergy'])||!uint(s.sequence)||!array(s.stats,14,65535)||!uint(s.synergy,255)))return false;
  if(r!==null&&(!exact(r,['sequence','kind','code'])||!uint(r.sequence)||!uint(r.kind,255)||!uint(r.code,255)))return false;
  if(op.inventory_observed!==(i!==null)||op.equipment_observed!==(e!==null)||op.stats_observed!==(s!==null)||e&&(!i||i.sequence>=e.sequence)||s&&(!e||e.sequence>=s.sequence))return false;
  const seen=i!==null||e!==null||s!==null;
  if(r&&[i,e,s].some(stage=>stage&&stage.sequence>=r.sequence))return false;
  if(op.partial_observed!==(seen&&op.status!=='confirmed'))return false;
  if(op.status==='pending'&&(r!==null||s!==null))return false;
  if(op.status==='confirmed'&&(!i||!e||!s||r!==null))return false;
  if(op.status==='rejected'&&(seen||!r||r.kind!==1||![1,2,255].includes(r.code)))return false;
  return true;
 }
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true||op.entry_generation!==this.entry||(this.focus&&op.request_id!==this.focus)||this.request&&!fixedEqual(this.request,op)||!advance(this.operation,op)||!advance(this.receipts.get(op.request_id),op))return false;
  this.focus=op.request_id;this.operation=copy(op);this.receipts.set(op.request_id,copy(op));this.choice=null;this.source='';this.target='';this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state){
  if(!obj(state)||state.epoch!==this.v.live.epoch||!uint(state.epoch))return;
  const newEntry=this.boundEpoch!==state.epoch||pos(state.entry_generation)&&pos(this.entry)&&state.entry_generation!==this.entry;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=this.v.live.generation;this.entry=state.entry_generation;this.world=state.world;this.choice=null;this.source='';this.target='';this.note='';
  const cap=state.pet_equipment_capabilities;
  this.profiles=exact(cap,['items'])&&obj(cap.items)&&Object.entries(cap.items).every(([key,p])=>validProfile(p)&&key===String(p.item))?copy(cap.items):{};
  if(newEntry){this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.history=null;this.focus=null;this.receipts.clear()}
  this.drawnCount=null;
  const rows=state.pet_equipment_operations;
  let own=false;
  if(Array.isArray(rows)&&rows.length<=256&&rows.every(r=>this.validOperation(r)&&r.prior_session!==true&&r.entry_generation===this.entry)&&new Set(rows.map(r=>r.request_id)).size===rows.length){
   for(const row of rows){const old=this.receipts.get(row.request_id);if(advance(old,row))this.receipts.set(row.request_id,copy(row))}
   const match=this.focus&&rows.find(r=>r.request_id===this.focus);if(match)own=this.applyOperation(match);
  }
  const op=state.pet_equipment_operation;
  if(op?.prior_session===true){if(this.validOperation(op,op.epoch)&&op.status!=='pending'&&(op.epoch<state.epoch||op.epoch===state.epoch&&op.entry_generation<this.entry))this.history=copy(op)}
  else if(op&&!own)this.applyOperation(op);
  this.paint();
 }
 event(event){
  if(!obj(event)||event.epoch!==undefined&&event.epoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation)return;
  if(event.type==='phase'&&event.phase!=='online'){this.clear();return}
  if(!this.world||this.boundEpoch!==this.v.live.epoch||this.entry!==this.entryNow())return;
  if(event.type==='pet_equipment_operation'&&event.epoch===this.v.live.epoch)this.applyOperation(event.operation);
  this.paint();
 }
 async confirm(){
  if(this.confirming)return;this.confirming=true;
  let token=null;
  try{
   this.paint();if(this.gate()||!this.choiceValid())return;
   const c=this.choice,rid=crypto.randomUUID();
   if(!id(rid)||this.gate()||!this.choiceValid(c))return;
   const d=c.data,body={epoch:c.epoch,entry_generation:c.entry,request_id:rid,pocket_slot:d.pet.slot,equipment_slot:d.equipment_slot,bag_slot:d.item.slot,expected_pet:copy(d.pet),expected_item:copy(d.item)};
   token={...c,request_id:rid};
   const previous=this.operation,previousFocus=this.focus;
   this.request={kind:'pet_equipment',...copy(body),source_generation:d.pet.generation,profile_id:d.profile.profile_id};
   this.flight=token;this.operation=null;this.focus=rid;this.unknown=false;this.choice=null;this.source='';this.target='';this.note='正在提交一次穿装，等待服务器结果。';this.paint();
   // Rendering/host getters can synchronously change eligibility. No await here.
   if(this.gate(true)||this.flight!==token||this.request?.request_id!==rid||this.operation||this.unknown||!this.current(token)||!this.choiceValid(c)){
    if(this.flight===token){this.flight=null;this.request=null;this.operation=previous;this.focus=previousFocus;this.note='来源或共同状态已变化，未发送请求。';this.paint()}
    return;
   }
   try{
    this.confirming=false;
    const result=await this.v.live.post('/api/pets/equipment/equip',body);
    if(!this.current(token)||this.request?.request_id!==rid)return;
    if(!this.applyOperation(result)&&!this.operation){this.unknown=true;this.note='请求已返回，完整结果仍待同步；不会重发。'}
   }catch(error){
    if(!this.current(token)||this.request?.request_id!==rid)return;
    if(error?.serverRejected&&!this.operation){this.request=null;this.focus=previousFocus;this.operation=previous;this.note='网关未提交穿装：'+String(error.message||'请求被拒绝')}
    else{this.unknown=true;this.note='穿装结果未明，请同步当前连接核对；不会重发。'}
   }
  }finally{
   this.confirming=false;
   if(token&&this.flight===token)this.flight=null;
   if(token&&this.current(token))this.paint();
  }
 }
 itemName(item){return typeof this.v.itemName==='function'?String(this.v.itemName(item)):`物品 ${item}`}
 describe(op){
  const o=op.observations,progress=`背包物品 ${o.inventory?'已确认':'待确认'} → 宠物装备 ${o.equipment?'已确认':'待确认'} → 宠物属性 ${o.stats?'已同步':'待同步'}`;
  const changes=op.status==='confirmed'?root.EquipmentUI?.compareStats?.(op.expected_pet,o.stats,true):'';
  return `${op.expected_pet.name}（口袋 ${op.pocket_slot}） · 装备槽 ${op.equipment_slot} · ${this.itemName(op.expected_item.item)} · ${labels[op.status]} ${progress} ${changes||''}`+(o.rejection?` 服务器提示 kind=${o.rejection.kind} code=${o.rejection.code}。`:'');
 }
 paint(){
  if(!this.selectionValid()||this.choice&&!this.choiceValid()){this.choice=null;this.source='';this.target='';this.note='完整来源、角色或连接已变化，请重新选择。'}
  const option=(value,textContent,disabled=false)=>({value,textContent,disabled});
  const update=(node,...rows)=>{
   const signature=JSON.stringify(rows);
   if(node.gearRows===signature)return;
   node.replaceChildren(...rows.map(row=>Object.assign(document.createElement('option'),row)));
   node.gearRows=signature;
  };
  const sources=[],targets=[];
  for(let slot=0;slot<80;slot++){
   const i=this.world?.inventory?.pocket?.[slot];if(!obj(i)||!supported(i.item))continue;
   const reason=i.slot===slot?this.sourceReason(i):'源槽位不一致';
   sources.push(option(String(slot),`背包 ${slot} · ${this.itemName(i.item)} × ${i.count} · 实际时长 ${i.duration}${reason?' · '+reason:''}`,!!reason));
  }
  const source=this.selected('source'),profile=this.profile(source?.item);
  for(let slot=0;slot<20;slot++){
   const p=this.world?.pets?.[`1:${slot}`];if(!obj(p))continue;
   const reason=p.slot===slot?this.targetReason(p,source?.item):'宠物槽位不一致';
   const slots=uint(p.equipment_slots,3)?`开放 ${p.equipment_slots} 槽`:'槽位待同步';
   targets.push(option(String(slot),`口袋 ${slot} · ${String(p.name||'未命名宠物')} · Lv.${uint(p.level,65535)?p.level:'?'} · ${slots} · ${reason||'首空装备槽 '+firstEmpty(p)}`,!!reason));
  }
  const gate=this.gate();
  for(const rows of [sources,targets])rows.sort((a,b)=>Number(a.disabled)-Number(b.disabled));
  update(this.$('source'),option('',sources.length?'请选择一件背包宠物装备…':'背包中没有支持的宠物装备'),...sources);this.$('source').value=this.source;this.$('source').disabled=!!gate||!sources.length;
  update(this.$('target'),option('',profile?'请选择当前口袋宠物…':'请先选择背包装备…'),...targets);this.$('target').value=this.target;this.$('target').disabled=!!gate||!targets.length||!!this.sourceReason(source);
  const c=this.choice;
  const selected=this.selected('target');
  const conditions=profile?`${this.itemName(profile.item)} · ${profile.required_level?'宠物需 '+profile.required_level+' 级 · ':''}存活的口袋宠物 · 首个开放空槽${profile.item===3306?' · 仅可单独穿戴，在线计时':''}`:Object.keys(this.profiles).length?'':'当前未开放宠物穿装。';
  const target=validPet(selected)?`${selected.name} · Lv.${selected.level} · HP ${selected.hp}/${selected.max_hp} · MP ${selected.stats[11]}/${selected.stats[13]} · 已开放 ${selected.equipment_slots} 槽`:'';
  let prompt='请选择单件装备和口袋宠物。';
  if(this.source&&this.sourceReason(this.selected('source')))prompt=this.sourceReason(this.selected('source'));
  else if(!sources.some(r=>!r.disabled))prompt='背包中没有可穿的单件装备。';
  else if(this.source&&!targets.some(r=>!r.disabled))prompt='没有符合条件的口袋宠物。请查看宠物列表中的原因，满槽时需先单独脱下。';
  else if(this.source)prompt='请选择要穿上装备的口袋宠物。';
  else if(this.target)prompt='请选择一件背包装备。';
  const preview=c?`背包 ${c.data.item.slot} · ${this.itemName(c.data.item.item)} × 1 · 实际时长 ${c.data.item.duration} → ${c.data.pet.name}（口袋 ${c.data.pet.slot}）首空装备槽 ${c.data.equipment_slot}。不自动替换或脱下。`:prompt;
  const text=[conditions,target,preview].filter(Boolean).join('\n');
  if(this.$('preview').textContent!==text)this.$('preview').textContent=text;
  this.$('confirm').disabled=!!gate||!c;this.$('cancel').disabled=!c&&!this.source&&!this.target;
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
root.PetEquipmentUI=PetEquipmentUI;
})(window);
