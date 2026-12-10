/* Ordinary equipment enchantment. Only authoritative receipts confirm assets. */
(function(root){
'use strict';
const PROFILE={profile_id:'refined-hit-stone-875-v1',material_item:875,target_items:[201,5910],quantity:1,option:1,option_level:1,random:false};
const RANDOM_PROFILE={...PROFILE,profile_id:'ordinary-hit-stone-311-v1',material_item:311,random:true};
const UPGRADE_PROFILE={profile_id:'ordinary-option-upgrade-319-v1',material_item:319,target_items:[201],quantity:1,option:1,option_level:2,random:true};
const ATTACK_PROFILE={...PROFILE,profile_id:'refined-attack-stone-876-v1',material_item:876,option:2};
const EVASION_PROFILE={...PROFILE,profile_id:'refined-evasion-stone-877-v1',material_item:877,option:4};
const STRENGTH_PROFILE={...PROFILE,profile_id:'refined-strength-stone-878-v1',material_item:878,option:8};
const AGILITY_PROFILE={...PROFILE,profile_id:'refined-agility-stone-879-v1',material_item:879,option:16};
const ACCURACY_PROFILE={...PROFILE,profile_id:'refined-accuracy-stone-880-v1',material_item:880,option:32};
const WISDOM_PROFILE={...PROFILE,profile_id:'refined-wisdom-stone-881-v1',material_item:881,option:64};
const PROFILES=[PROFILE,RANDOM_PROFILE,UPGRADE_PROFILE,ATTACK_PROFILE,EVASION_PROFILE,STRENGTH_PROFILE,AGILITY_PROFILE,ACCURACY_PROFILE,WISDOM_PROFILE];
const SOURCE=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const copy=x=>x==null?null:JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const sameSource=(a,b)=>exact(a,SOURCE)&&exact(b,SOURCE)&&SOURCE.every(k=>a[k]===b[k]);
const source=(s,material=false,materialItem=875)=>exact(s,SOURCE)&&SOURCE.every(k=>int(s[k]))&&int(s.slot,79)&&['duration','synergy','synergy_level'].every(k=>s[k]===0)&&(material?[875,311,319,876,877,878,879,880,881].includes(s.item)&&s.count>=1&&s.count<=999&&s.option===0&&s.option_level===0:s.count===1&&(materialItem===319?s.item===201&&s.option===1&&s.option_level===1:[875,311,876,877,878,879,880,881].includes(materialItem)&&[201,5910].includes(s.item)&&s.option===0&&s.option_level===0));
const profile=p=>PROFILES.some(expected=>exact(p,Object.keys(expected))&&Object.keys(expected).every(k=>k==='target_items'?Array.isArray(p[k])&&p[k].length===expected[k].length&&expected[k].every((item,i)=>item===p[k][i]):p[k]===expected[k]));
const settled=op=>!!op&&['confirmed','rejected'].includes(op.status);
const labels={pending:'已提交附加属性请求，等待服务器确认材料、目标与结果；发送后不能撤销。',confirmed:'服务器已确认消耗 1 件材料并添加目标附加属性。',rejected:'服务器拒绝此次附加属性操作，未确认任何材料或目标变化。',unconfirmed:'附加属性结果未确认，请同步当前连接核对；不会自动重发。',conflict:'附加属性结果存在差异，请同步当前连接核对；不会自动重发。'};
function receipt(op){
 const keys=['kind','request_id','profile_id','material_slot','material','target_slot','target','status','expected_after','observed'];
 if(object(op)&&Object.hasOwn(op,'epoch'))keys.push('epoch');
 if(!exact(op,keys)||op.kind!=='enchant_item'||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!source(op.material,true)||!source(op.target,false,op.material.item)||op.material_slot!==op.material.slot||op.target_slot!==op.target.slot||op.material_slot===op.target_slot||op.profile_id!==PROFILES.find(p=>p.material_item===op.material.item)?.profile_id||!Object.hasOwn(labels,op.status)||Object.hasOwn(op,'epoch')&&!int(op.epoch,Number.MAX_SAFE_INTEGER))return false;
 const known=PROFILES.find(p=>p.material_item===op.material.item);
 const after=op.expected_after,o=op.observed,upgrade=op.material.item===319,random=known.random,m=op.material.count===1?null:{...op.material,count:op.material.count-1},success={...op.target,option:known.option,option_level:known.option_level},cleared={...op.target,option:0,option_level:0};
 if(!exact(after,['material','target'])||!(m===null?after.material===null:sameSource(m,after.material))||!exact(o,['material','target','result'])||typeof o.material!=='boolean'||typeof o.target!=='boolean')return false;
 const r=o.result;
 if(r!==null&&(!exact(r,['result','target_slot'])||!([0,2,3,4].includes(r.result)&&r.target_slot===null||r.result===1&&int(r.target_slot,79))))return false;
 const outcomeAllowed=r===null||r.result<2||random&&(r.result===2||r.result===3&&op.target.item===201||r.result===4&&upgrade);
 const t=random&&r?.result===2?op.target:random&&r?.result===3?null:upgrade&&r?.result===4?cleared:success;
 const targetMatches=t===null?after.target===null:sameSource(t,after.target);
 const candidateMatches=sameSource(success,after.target)||random&&(sameSource(op.target,after.target)||op.target.item===201&&after.target===null)||upgrade&&sameSource(cleared,after.target);
 if(op.status==='conflict')return candidateMatches;
 if(!outcomeAllowed||!(upgrade&&r===null?candidateMatches:targetMatches))return false;
 if(op.status==='confirmed')return o.material&&o.target&&r!==null&&r.result>0&&(r.result!==1||r.target_slot===op.target_slot);
 if(op.status==='rejected')return !o.material&&!o.target&&r?.result===0;
 return op.status!=='pending'||r===null||r.result>0&&(r.result!==1||r.target_slot===op.target_slot);
}
class EquipmentEnchantUI {
 constructor(view){
  this.v=view;this.$=id=>(view.$||(key=>document.getElementById(key)))('enchant-'+id);
  this.serial=0;this.eventId=0;this.world=null;this.operation=null;this.flight=null;this.previous=null;this.retired=new Set();this.refreshed=new Set();this.preview=null;this.note='等待角色与背包完整同步。';
  this.$('material').onchange=()=>this.selectMaterial(this.$('material').value);this.$('target').onchange=()=>this.selectTarget(this.$('target').value);this.$('select').onclick=()=>this.select();
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();this.paint();
 }
 get busy(){return !!(this.materialChoice||this.targetChoice||this.preview||this.flight||this.operation&&!settled(this.operation))}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return !!c&&c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.map===this.world.map&&this.actor===this.world.player?.entity_id}
 getProfile(item=this.materialChoice?.record.item??875){
  if(item===875)return profile(this.capability)&&this.capability.material_item===875?copy(this.capability):null;
  const ps=this.capabilities?.profiles;
  if(!exact(this.capabilities,['profiles'])||!Array.isArray(ps)||![2,3,4,5,6,7,8,9].includes(ps.length)||!PROFILES.slice(0,ps.length).every((p,i)=>profile(ps[i])&&ps[i].material_item===p.material_item))return null;
  return copy(ps.find(p=>p.material_item===item)||null);
 }
 owner(){const p=this.world?.player;return !!p&&int(p.hp)&&int(p.max_hp)&&p.hp>0&&p.hp<=p.max_hp&&(!Object.hasOwn(p,'status')||p.status===0)}
 gate(){
  const w=this.world;
  if(!this.v.live.ready||this.snapshotReady===false||!this.bound()||!int(this.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(w.player?.entity_id,1023)||!object(w.inventory?.pocket)||!object(w.inventory?.equipment)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待当前连接及完整背包、宠物和技能同步。';
  if(this.flight||this.operation&&!settled(this.operation))return '请先同步此次附加属性结果；结果未明时不会重发。';
  if(!this.owner())return '等待角色正常状态同步。';
  if(!this.getProfile())return '当前连接尚未提供支持的附加属性能力。';
  if(typeof this.v.enchantGate!=='function')return '等待共享操作状态同步。';
  const reason=this.v.enchantGate();return reason===''?'':typeof reason==='string'?reason:'请等待当前操作完成。';
 }
 choose(kind,value,expected){
  this.paint();if(this.gate())return false;
  const slot=typeof value==='number'&&int(value,79)?value:typeof value==='string'&&/^(0|[1-9][0-9]*)$/.test(value)&&int(Number(value),79)?Number(value):null;
  const record=slot===null?null:this.world?.inventory?.pocket?.[slot];this.preview=null;this[kind+'Choice']=null;
  if(source(record,kind==='material',this.materialChoice?.record.item??875)&&record.slot===slot&&(expected===undefined||sameSource(record,expected))&&this.getProfile(kind==='material'?record.item:undefined))this[kind+'Choice']={...this.context(),record:copy(record),profile:this.getProfile(kind==='material'?record.item:undefined)};
  if(kind==='material'&&this.targetChoice){
   if(!source(this.targetChoice.record,false,this.materialChoice?.record.item??875))this.targetChoice=null;
   else this.targetChoice.profile=this.getProfile();
  }
  this.note='';this.paint();return !!this[kind+'Choice'];
 }
 selectMaterial(slot,record){return this.choose('material',slot,record)}
 selectTarget(slot,record){return this.choose('target',slot,record)}
 choiceValid(c){return !!c&&this.current(c)&&this.owner()&&sameSource(c.record,this.world?.inventory?.pocket?.[c.record.slot])&&profile(c.profile)&&!!this.getProfile(c.profile.material_item)}
 select(){
  this.paint();if(this.gate()||!this.choiceValid(this.materialChoice)||!this.choiceValid(this.targetChoice))return false;
  const m=this.materialChoice.record,t=this.targetChoice.record;if(m.slot===t.slot||!source(t,false,m.item))return false;
  this.preview={...this.context(),material_slot:m.slot,expected_material:copy(m),target_slot:t.slot,expected_target:copy(t),profile:this.getProfile()};this.note='';this.paint();return true;
 }
 previewValid(){const p=this.preview;return !!p&&this.current(p)&&this.owner()&&source(p.expected_target,false,p.expected_material.item)&&sameSource(p.expected_material,this.world?.inventory?.pocket?.[p.material_slot])&&sameSource(p.expected_target,this.world?.inventory?.pocket?.[p.target_slot])&&profile(p.profile)&&!!this.getProfile(p.expected_material.item)}
 cancel(){this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note=this.flight||this.operation&&!settled(this.operation)?'已收起选择；已发送请求不能撤销，仍等待服务器结果。':'已取消选择，未发送附加属性请求。';this.paint()}
 close(){this.cancel()}
 clear(){this.serial++;this.world=null;this.capability=null;this.capabilities=null;this.snapshotReady=false;this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='连接变化，等待服务器同步；不会自动重发。';this.paint()}
 sameIntent(a,b){return a.request_id===b.request_id&&a.material_slot===b.material_slot&&a.target_slot===b.target_slot&&sameSource(a.expected_material||a.material,b.material)&&sameSource(a.expected_target||a.target,b.target)}
 applyOperation(op){
  if(!receipt(op)||Object.hasOwn(op,'epoch')&&op.epoch!==this.epoch||this.retired.has(op.request_id)||op.request_id===this.previous?.operation.request_id)return false;
  if(this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||!this.sameIntent(old,op)||old.observed.material&&!op.observed.material||old.observed.target&&!op.observed.target||old.observed.result!==null&&(op.observed.result===null||op.status!=='conflict'&&(old.observed.result.result!==op.observed.result.result||old.observed.result.target_slot!==op.observed.result.target_slot))))return false;
  if(old&&old.request_id!==op.request_id){if(!settled(old))return false;this.retired.add(old.request_id)}
  this.operation=copy(op);this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='';
  this.flight=settled(op)?null:{...this.context(),request_id:op.request_id,material_slot:op.material_slot,expected_material:copy(op.material),target_slot:op.target_slot,expected_target:copy(op.target)};
  return true;
 }
 sync(state,stream=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||stream!==this.v.live.generation)return;
  if(this.stream===stream&&this.epoch===state.epoch&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const w=state.world,hasOwner=typeof w?.map==='string'&&!!w.map&&int(w.player?.entity_id,1023),sameOwner=this.epoch===state.epoch&&(!hasOwner||this.map===w.map&&this.actor===w.player.entity_id);
  if(!sameOwner){for(const op of [this.operation,this.flight])if(op)this.retired.add(op.request_id);this.operation=null;this.flight=null;this.previous=null;this.refreshed.clear()}
  this.serial++;this.epoch=state.epoch;this.stream=stream;this.world=w||null;this.capability=copy(state.enchant_capability);this.capabilities=copy(state.enchant_capabilities);this.snapshotReady=state.ready!==false&&(state.phase===undefined||state.phase==='online');if(hasOwner||!sameOwner){this.map=w?.map;this.actor=w?.player?.entity_id}this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:0;this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='';
  const previous=w?.inventory_previous;
  if(exact(previous,['original_epoch','prior_session','operation'])&&previous.prior_session===true&&int(previous.original_epoch,Number.MAX_SAFE_INTEGER)&&previous.original_epoch<state.epoch&&receipt(previous.operation)&&['unconfirmed','conflict'].includes(previous.operation.status)&&(!Object.hasOwn(previous.operation,'epoch')||previous.operation.epoch===previous.original_epoch)){this.previous=copy(previous);this.retired.add(previous.operation.request_id)}
  if(hasOwner&&w?.inventory_operation)this.applyOperation(w.inventory_operation);
  // Same-session refresh cannot release an unresolved request, even without a receipt.
  if(this.flight)this.flight={...this.flight,...this.context()};
  this.paint();if(this.operation&&['unconfirmed','conflict'].includes(this.operation.status))void this.refreshOnce(this.flight);
 }
 async refreshOnce(token){
  const waiting=()=>token&&token.epoch===this.v.live.epoch&&token.stream===this.v.live.generation&&this.bound()&&this.flight?.request_id===token.request_id;
  const key=token&&token.epoch+':'+token.request_id;if(!waiting()||this.refreshed.has(key))return;this.refreshed.add(key);
  try{await this.v.live.refresh()}catch{if(waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复附加属性。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.previewValid())return false;
  const token={...this.preview,request_id:crypto.randomUUID()};
  if(typeof token.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(token.request_id)||this.retired.has(token.request_id)||this.operation?.request_id===token.request_id){this.note='请求标识已使用，请重新选择；未发送请求。';this.preview=null;this.paint();return false}
  const body={epoch:token.epoch,request_id:token.request_id,material_slot:token.material_slot,expected_material:copy(token.expected_material),target_slot:token.target_slot,expected_target:copy(token.expected_target)};
  if(this.operation)this.retired.add(this.operation.request_id);this.operation=null;this.flight=token;this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='附加属性请求发送中；目标属性和材料数量以服务器为准。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/inventory/enchant',body);
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status!=='pending'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.request_id);this.flight=null;this.note='网关未提交此次附加属性，请核对状态后重新选择。'}
    else{this.note='附加属性结果未明，正在同步当前连接；不会自动重发。';refresh=true}
   }
  }
  this.paint();if(refresh)await this.refreshOnce(token);return true;
 }
 event(e,stream=this.v.live.generation){
  if(!object(e)||stream!==this.v.live.generation||e.stream!==undefined&&e.stream!==stream||e.epoch!==this.v.live.epoch)return;
  if(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId)return;
  if(e.type==='phase'){if(object(e.state)){this.sync(e.state,stream);return}this.eventId=e.id;if(e.phase!=='online')this.clear();return}
  if(!this.bound()||!this.v.live.ready)return;this.eventId=e.id;
  if(e.type==='inventory_operation'){
   const changed=this.applyOperation(e.operation);this.paint();if(changed&&['unconfirmed','conflict'].includes(this.operation.status))void this.refreshOnce(this.flight);return;
  }
  // Root projects authoritative inventory first. Full snapshots cannot supply missing ACKs.
  this.paint();
 }
 operationLabel(op){
  if(op.status==='confirmed'&&op.observed.result?.result===4)return '服务器已确认升级失败，消耗 1 件材料，附加属性已清除，装备保留。';
  if(op.status==='confirmed'&&op.material.item===319&&op.observed.result?.result===1)return '服务器已确认消耗 1 件材料，目标附加属性成功升级至 1 / 等级 2。';
  if(op.status==='confirmed'&&op.observed.result?.result===2)return '服务器已确认随机附加属性失败，消耗 1 件材料，装备保持原样。';
  if(op.status==='confirmed'&&op.observed.result?.result===3)return '服务器已确认随机附加属性失败，消耗 1 件材料，目标装备已销毁。';
  return labels[op.status];
 }
 name(item){return root.GAME_CATALOG?.items?.[item]?.name||`物品 ${item}`}
 paint(){
  if(this.materialChoice&&!this.choiceValid(this.materialChoice)||this.targetChoice&&!this.choiceValid(this.targetChoice)||this.preview&&!this.previewValid()){
   this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='材料、目标、角色或连接已变化，请重新选择。';
  }
  const gate=this.gate(),p=this.preview;
  const option=(value,text)=>{const n=document.createElement('option');n.value=value;n.textContent=text;return n};
  for(const kind of ['material','target']){
   const rows=[];for(let slot=0;slot<80;slot++){const r=this.world?.inventory?.pocket?.[slot];if(source(r,kind==='material',this.materialChoice?.record.item??875)&&r.slot===slot&&(kind!=='material'||this.getProfile(r.item)))rows.push(option(String(slot),`背包槽 ${slot} · ${this.name(r.item)} × ${r.count}`))}
   this.$(kind).replaceChildren(option('',kind==='material'?'请选择附加属性材料…':'请选择背包装备…'),...rows);this.$(kind).value=this[kind+'Choice']?String(this[kind+'Choice'].record.slot):'';this.$(kind).disabled=!!gate||!rows.length;
  }
  this.$('select').disabled=!!gate||!this.materialChoice||!this.targetChoice;
  this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!(p||this.materialChoice||this.targetChoice);
  this.$('preview').textContent=p?`消耗 ${this.name(p.expected_material.item)} 1 件，为 ${this.name(p.expected_target.item)} ${p.expected_material.item===319?'将附加属性 1 / 等级 1 升级至 1 / 等级 2':`添加附加属性 ${p.profile.option} / 等级 ${p.profile.option_level}`}。当前材料 ${p.expected_material.count} 件 → ${p.expected_material.count-1} 件。${p.expected_material.item===319?'原规则随机升级可能失败；失败时可能保留装备、清除附加属性或永久销毁装备，无论结果均消耗材料。':p.profile.random?(p.expected_target.item===201?'原规则随机成功或失败；失败时可能保留或永久销毁这件装备，无论结果均消耗材料。':'原规则随机成功或失败；失败时装备保持原样，材料仍消耗。'):'原规则固定成功，实际结果以服务器确认为准。'}${p.expected_target.item===201?'该装备可添加属性，不表示当前角色能够穿戴。':''}`:'从背包选择材料与目标装备，预览消耗 1 件材料和目标附加属性后确认；取消不发送请求。';
  const history=this.previous?'上次附加属性记录未完整确认；当前状态仅供核对，不补记旧请求成功。':'';
  this.$('status').textContent=[this.bound()&&this.operation?this.operationLabel(this.operation):this.bound()?history:'',this.note,gate].filter(Boolean).join(' ');
 }

}
root.EquipmentEnchantUI=EquipmentEnchantUI;
if(typeof module==='object'&&module.exports)module.exports=EquipmentEnchantUI;
})(typeof window==='object'?window:globalThis);
