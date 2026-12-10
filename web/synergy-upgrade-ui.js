/* Ordinary 1018 and blessed 1027 synergy-level upgrades. Only authoritative ordered receipts settle assets. */
(function(root){
'use strict';
const PROFILE={profile_id:'ordinary-synergy-upgrade-1018-v1',material_item:1018,target_items:[9004],quantity:1,min_level:1,max_level:24,random:true};
const BLESSED={profile_id:'blessed-synergy-upgrade-1027-v1',material_item:1027,target_items:[9003],quantity:1,min_level:1,max_level:24,random:false};
const PROFILES=[PROFILE,BLESSED];
const SOURCE=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const copy=x=>x==null?null:JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const sameSource=(a,b)=>exact(a,SOURCE)&&exact(b,SOURCE)&&SOURCE.every(k=>a[k]===b[k]);
const profile=p=>PROFILES.some(known=>exact(p,Object.keys(known))&&Object.keys(known).every(k=>k==='target_items'?Array.isArray(p[k])&&p[k].length===1&&p[k][0]===known[k][0]:p[k]===known[k]));
const source=(s,material=false,p=PROFILE)=>profile(p)&&exact(s,SOURCE)&&SOURCE.every(k=>int(s[k]))&&int(s.slot,79)&&s.duration===0&&['option','option_level','synergy','synergy_level'].every(k=>int(s[k],255))&&(material?s.item===p.material_item&&s.count>=1&&s.count<=999&&['option','option_level','synergy','synergy_level'].every(k=>s[k]===0):p.target_items.includes(s.item)&&s.count===1&&s.synergy_level>=p.min_level&&s.synergy_level<=p.max_level);
const settled=op=>!!op&&['confirmed','rejected'].includes(op.status);
const labels={pending:'升级请求已提交，等待服务器确认结果、材料与装备；发送后不能撤销。',confirmed:'升级结果已确认。',rejected:'服务器拒绝此次升级。',unconfirmed:'升级结果未确认，请同步当前连接核对；不会自动重发。',conflict:'升级结果存在差异，请同步当前连接核对；不会自动重发。'};
function receipt(op){
 const keys=['kind','request_id','profile_id','material_slot','material','target_slot','target','status','expected_after','observed'];
 if(object(op)&&Object.hasOwn(op,'epoch'))keys.push('epoch');
 const p=PROFILES.find(p=>p.profile_id===op?.profile_id);
 if(!p||!exact(op,keys)||op.kind!=='synergy_upgrade_item'||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!source(op.material,true,p)||!source(op.target,false,p)||op.material_slot!==op.material.slot||op.target_slot!==op.target.slot||op.material_slot===op.target_slot||!Object.hasOwn(labels,op.status)||Object.hasOwn(op,'epoch')&&!int(op.epoch,Number.MAX_SAFE_INTEGER))return false;
 const after=op.expected_after,o=op.observed,m=op.material.count===1?null:{...op.material,count:op.material.count-1};
 if(!exact(after,['material','target'])||!(m===null?after.material===null:sameSource(m,after.material))||!exact(o,['material','target','result'])||typeof o.material!=='boolean'||typeof o.target!=='boolean')return false;
 const r=o.result;
 if(r!==null&&(!exact(r,['result','target_slot'])||![0,2,5,6].includes(r.result)||!int(r.target_slot,79)))return false;
 const validResult=r!==null&&r.target_slot===op.target_slot&&!(r.result===2&&(!p.random||op.target.synergy_level===1));
 const consumes=validResult&&[0,2].includes(r.result);
 const t=validResult?{...op.target,synergy_level:op.target.synergy_level+(r.result===0?1:r.result===2?-1:0)}:null;
 if(o.target&&!o.material||o.material&&!consumes)return false;
 if(op.status==='conflict')return t===null?after.target===null:sameSource(t,after.target);
 if(r!==null&&!validResult||!(t===null?after.target===null:sameSource(t,after.target)))return false;
 if(op.status==='confirmed')return consumes&&o.material&&o.target;
 if(op.status==='rejected')return validResult&&[5,6].includes(r.result)&&!o.material&&!o.target;
 return r===null||consumes;
}
class SynergyUpgradeUI {
 constructor(view){
  this.v=view;this.$=id=>(view.$||(key=>document.getElementById(key)))('synergy-'+id);
  this.serial=0;this.eventId=0;this.world=null;this.operation=null;this.flight=null;this.previous=null;this.retired=new Set();this.revoked=new Set();this.refreshed=new Set();this.preview=null;this.note='等待角色与背包完整同步。';
  this.$('material').onchange=()=>this.selectMaterial(this.$('material').value);this.$('target').onchange=()=>this.selectTarget(this.$('target').value);this.$('select').onclick=()=>this.select();
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();this.paint();
 }
 get busy(){return !!(this.materialChoice||this.targetChoice||this.preview||this.flight||this.operation&&!settled(this.operation))}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,entry:this.entry,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id,name:this.world?.player?.name,type:this.world?.player?.type}}
 current(c){return !!c&&c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.entry===this.entry&&c.name===this.world?.player?.name&&c.type===this.world?.player?.type&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.map===this.world.map&&this.actor===this.world.player?.entity_id&&this.nameBound===this.world.player?.name&&this.typeBound===this.world.player?.type}
 getCapabilities(){
  if(!this.hasCapabilities)return profile(this.capability)&&this.capability.material_item===1018?[copy(this.capability)]:[];
  const c=this.capabilities;
  if(!exact(c,['profiles'])||!Array.isArray(c.profiles)||!c.profiles.length||c.profiles.length>PROFILES.length||!c.profiles.every(profile)||new Set(c.profiles.map(p=>p.material_item)).size!==c.profiles.length)return [];
  return copy(c.profiles);
 }
 getCapability(materialItem=1018){return this.getCapabilities().find(p=>p.material_item===materialItem)||null}
 activeProfile(p){return profile(p)&&!!this.getCapability(p.material_item)}
 targetProfile(){const p=this.materialChoice?.profile,c=this.getCapabilities();return p&&this.activeProfile(p)?copy(p):c.length===1?c[0]:null}
 owner(){const p=this.world?.player;return !!p&&typeof p.name==='string'&&!!p.name&&int(p.type,255)&&int(p.hp)&&int(p.max_hp)&&p.hp>0&&p.hp<=p.max_hp&&(!Object.hasOwn(p,'status')||p.status===0)}
 gate(ignoreOwn=false){
  const w=this.world;
  if(!this.v.live.ready||this.snapshotReady===false||!this.bound()||!int(this.epoch,Number.MAX_SAFE_INTEGER)||!int(this.entry,Number.MAX_SAFE_INTEGER)||this.entry<1||typeof w.map!=='string'||!w.map||!int(w.player?.entity_id,1023)||!object(w.inventory?.pocket)||!object(w.inventory?.equipment)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待当前连接及完整背包、宠物和技能同步。';
  if(!ignoreOwn&&(this.flight||this.operation&&!settled(this.operation)))return '请先同步此次共鸣阶升级结果；结果未明时不会重发。';
  if(!this.owner())return '等待角色正常状态同步。';
  if(!this.getCapabilities().length)return '当前连接尚未提供支持的共鸣阶升级能力。';
  if(typeof this.v.synergyGate!=='function')return '等待共享操作状态同步。';
  const reason=this.v.synergyGate();return reason===''?'':typeof reason==='string'?reason:'请等待当前操作完成。';
 }
 choose(kind,value,expected){
  this.paint();if(this.gate())return false;
  const slot=typeof value==='number'&&int(value,79)?value:typeof value==='string'&&/^(0|[1-9][0-9]*)$/.test(value)&&int(Number(value),79)?Number(value):null;
  const record=slot===null?null:this.world?.inventory?.pocket?.[slot];this.preview=null;this[kind+'Choice']=null;
  const p=kind==='material'?this.getCapability(record?.item):this.targetProfile();
  if(source(record,kind==='material',p)&&record.slot===slot&&(expected===undefined||sameSource(record,expected)))this[kind+'Choice']={...this.context(),kind,record:copy(record),profile:copy(p)};
  if(kind==='material'&&this.targetChoice&&(!this.materialChoice||this.targetChoice.profile.profile_id!==p.profile_id||!source(this.targetChoice.record,false,p)))this.targetChoice=null;
  this.note='';this.paint();return !!this[kind+'Choice'];
 }
 selectMaterial(slot,record){return this.choose('material',slot,record)}
 selectTarget(slot,record){return this.choose('target',slot,record)}
 choiceValid(c){return !!c&&this.current(c)&&this.owner()&&sameSource(c.record,this.world?.inventory?.pocket?.[c.record.slot])&&source(c.record,c.kind==='material',c.profile)&&this.activeProfile(c.profile)}
 select(){
  this.paint();if(this.gate()||!this.choiceValid(this.materialChoice)||!this.choiceValid(this.targetChoice))return false;
  const m=this.materialChoice.record,t=this.targetChoice.record,p=this.materialChoice.profile;if(m.slot===t.slot||p.profile_id!==this.targetChoice.profile.profile_id||!source(t,false,p))return false;
  this.preview={...this.context(),material_slot:m.slot,expected_material:copy(m),target_slot:t.slot,expected_target:copy(t),profile:copy(p)};this.note='';this.paint();return true;
 }
 previewValid(p=this.preview){return !!p&&this.current(p)&&this.owner()&&source(p.expected_material,true,p.profile)&&source(p.expected_target,false,p.profile)&&p.material_slot!==p.target_slot&&sameSource(p.expected_material,this.world?.inventory?.pocket?.[p.material_slot])&&sameSource(p.expected_target,this.world?.inventory?.pocket?.[p.target_slot])&&this.activeProfile(p.profile)}
 cancel(){this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note=this.flight||this.operation&&!settled(this.operation)?'已收起选择；已发送请求不能撤销，仍等待服务器结果。':'已取消选择，未发送共鸣阶升级请求。';this.paint()}
 close(){this.cancel()}
 clear(){this.serial++;this.world=null;this.capability=null;this.capabilities=null;this.hasCapabilities=false;this.snapshotReady=false;this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='连接变化，等待服务器同步；不会自动重发。';this.paint()}
 sameIntent(a,b){return (a.profile?.profile_id||a.profile_id)===b.profile_id&&a.request_id===b.request_id&&a.material_slot===b.material_slot&&a.target_slot===b.target_slot&&sameSource(a.expected_material||a.material,b.material)&&sameSource(a.expected_target||a.target,b.target)}
 validOperation(op){return receipt(op)}
 applyOperation(op){
  if(!receipt(op)||Object.hasOwn(op,'epoch')&&op.epoch!==this.epoch||this.retired.has(op.request_id)||op.request_id===this.previous?.operation.request_id)return false;
  if(!this.getCapability(op.material.item))this.revoked.add(op.request_id);
  if(this.revoked.has(op.request_id)&&settled(op))return false;
  if(this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||!this.sameIntent(old,op)||old.observed.material&&!op.observed.material||old.observed.target&&!op.observed.target||old.observed.result!==null&&(op.observed.result===null||old.observed.result.result!==op.observed.result.result||old.observed.result.target_slot!==op.observed.result.target_slot)))return false;
  if(old&&old.request_id!==op.request_id){if(!settled(old))return false;this.retired.add(old.request_id)}
  this.operation=copy(op);this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='';
  this.flight=settled(op)?null:{...this.context(),request_id:op.request_id,material_slot:op.material_slot,expected_material:copy(op.material),target_slot:op.target_slot,expected_target:copy(op.target),profile:copy(PROFILES.find(p=>p.profile_id===op.profile_id))};
  return true;
 }
 sync(state,stream=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||stream!==this.v.live.generation)return;
  if(this.stream===stream&&this.epoch===state.epoch&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const w=state.world,hasOwner=typeof w?.map==='string'&&!!w.map&&int(w.player?.entity_id,1023)&&typeof w.player.name==='string'&&!!w.player.name&&int(w.player.type,255),sameOwner=this.epoch===state.epoch&&this.entry===state.entry_generation&&(!hasOwner||this.map===w.map&&this.actor===w.player.entity_id&&this.nameBound===w.player.name&&this.typeBound===w.player.type);
  if(!sameOwner){for(const op of [this.operation,this.flight])if(op)this.retired.add(op.request_id);this.operation=null;this.flight=null;this.previous=null;this.refreshed.clear()}
  this.serial++;this.epoch=state.epoch;this.entry=state.entry_generation;this.stream=stream;this.world=w||null;this.capability=copy(state.synergy_upgrade_capability);this.hasCapabilities=Object.hasOwn(state,'synergy_upgrade_capabilities');this.capabilities=copy(state.synergy_upgrade_capabilities);this.snapshotReady=state.ready!==false&&(state.phase===undefined||state.phase==='online');if(hasOwner||!sameOwner){this.map=w?.map;this.actor=w?.player?.entity_id;this.nameBound=w?.player?.name;this.typeBound=w?.player?.type}this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:0;this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='';
  for(const op of [this.flight,this.operation])if(op&&!this.getCapability(op.profile?.material_item||op.material?.item))this.revoked.add(op.request_id);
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
  try{await this.v.live.refresh()}catch{if(waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复共鸣阶升级。';this.paint()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.previewValid())return false;
  const token={...this.preview,request_id:crypto.randomUUID()};
  if(typeof token.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(token.request_id)||this.retired.has(token.request_id)||this.operation?.request_id===token.request_id){this.note='请求标识已使用，请重新选择；未发送请求。';this.preview=null;this.paint();return false}
  if(this.gate()||!this.previewValid(token)){this.paint();return false;}
  const body={epoch:token.epoch,request_id:token.request_id,material_slot:token.material_slot,expected_material:copy(token.expected_material),target_slot:token.target_slot,expected_target:copy(token.expected_target)};
  if(this.operation)this.retired.add(this.operation.request_id);this.operation=null;this.flight=token;this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='共鸣阶升级请求发送中；目标属性和材料数量以服务器为准。';this.paint();let refresh=false;
  // Final synchronous gate excludes only this request's own local flight.
  if(this.gate(true)||!this.previewValid(token)||this.flight!==token){
   if(this.flight===token){this.retired.add(token.request_id);this.flight=null;this.note='状态已变化，未发送升级请求，请重新选择。';this.paint()}return false;
  }
  try{
   const result=await this.v.live.post('/api/inventory/synergy-upgrade',body);
   if(this.current(token)&&this.activeProfile(token.profile)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status!=='pending'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.activeProfile(token.profile)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(token.request_id);this.flight=null;this.note='网关未提交此次共鸣阶升级，请核对状态后重新选择。'}
    else{this.note='共鸣阶升级结果未明，正在同步当前连接；不会自动重发。';refresh=true}
   }
  }
  this.paint();if(refresh)await this.refreshOnce(token);return true;
 }
 event(e,stream=this.v.live.generation){
  if(!object(e)||stream!==this.v.live.generation||e.stream!==undefined&&e.stream!==stream||e.epoch!==this.v.live.epoch)return;
  if(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId)return;
  if(e.type==='phase'){if(object(e.state)){this.sync(e.state,stream);return}this.eventId=e.id;if(e.phase!=='online')this.clear();return}
  if(!this.bound()||!this.v.live.ready||e.entry_generation!==undefined&&e.entry_generation!==this.entry)return;this.eventId=e.id;
  if(e.type==='inventory_operation'){
   const changed=this.applyOperation(e.operation);this.paint();if(changed&&['unconfirmed','conflict'].includes(this.operation.status))void this.refreshOnce(this.flight);return;
  }
  // Root projects authoritative inventory first. Full snapshots cannot supply missing ACKs.
  this.paint();
 }
 operationLabel(op){
  if(op.status==='confirmed')return `服务器已确认消耗 1 件材料，共鸣阶${op.observed.result.result===0?'升级':'降级'}：${op.target.synergy_level} → ${op.expected_after.target.synergy_level}。`;
  if(op.status==='rejected')return `服务器拒绝此次升级（提示 ${op.observed.result.result}），材料与装备未改变。`;
  return labels[op.status];
 }
 recordLabel(r){return `袋槽 ${r.slot}，物品 ${r.item}，数量 ${r.count}，附加属性 ${r.option}/${r.option_level}，时效 ${r.duration}，共鸣 ${r.synergy}/${r.synergy_level}`}
 name(item){return root.GAME_CATALOG?.items?.[item]?.name||`物品 ${item}`}
 paint(){
  if(this.materialChoice&&!this.choiceValid(this.materialChoice)||this.targetChoice&&!this.choiceValid(this.targetChoice)||this.preview&&!this.previewValid()){
   this.materialChoice=null;this.targetChoice=null;this.preview=null;this.note='材料、目标、角色或连接已变化，请重新选择。';
  }
  const gate=this.gate(),p=this.preview;
  const option=(value,text)=>{const n=document.createElement('option');n.value=value;n.textContent=text;return n};
  for(const kind of ['material','target']){
   const rows=[];for(let slot=0;slot<80;slot++){const r=this.world?.inventory?.pocket?.[slot];if(source(r,kind==='material',kind==='material'?this.getCapability(r?.item):this.targetProfile())&&r.slot===slot)rows.push(option(String(slot),`背包槽 ${slot} · ${this.name(r.item)} × ${r.count}`))}
   this.$(kind).replaceChildren(option('',kind==='material'?'请选择共鸣阶升级材料…':'请选择背包装备…'),...rows);this.$(kind).value=this[kind+'Choice']?String(this[kind+'Choice'].record.slot):'';this.$(kind).disabled=!!gate||!rows.length;
  }
  this.$('select').disabled=!!gate||!this.materialChoice||!this.targetChoice;
  this.$('confirm').disabled=!!gate||!p;this.$('cancel').disabled=!(p||this.materialChoice||this.targetChoice);
  this.$('preview').textContent=p?`装备共鸣阶升级：消耗 ${this.name(p.expected_material.item)} 1 件（${p.expected_material.count} → ${p.expected_material.count-1} 件），目标为袋内 ${this.name(p.expected_target.item)}。当前共鸣阶 ${p.expected_target.synergy_level}；${!p.profile.random?'原规则固定升一级，消费与结果仍需服务器完整确认':p.expected_target.synergy_level===1?'原规则本阶不会降阶，实际升阶与消费仍需服务器完整确认':'可能升一级或降一级，任一已确认结果都会消耗材料'}，不会自动再次尝试。材料完整记录：${this.recordLabel(p.expected_material)}。目标完整记录：${this.recordLabel(p.expected_target)}。穿着的装备不会自动脱下或操作。`:'选择背包内普通升级材料与装备，先预览再确认；取消不发送请求。穿着的装备不会自动操作。';
  const history=this.previous?'上次共鸣阶升级记录未完整确认；当前状态仅供核对，不补记旧请求成功。':'';
  this.$('status').textContent=[this.bound()&&this.operation?this.operationLabel(this.operation):this.bound()?history:'',this.note,gate].filter(Boolean).join(' ');
 }

}
root.SynergyUpgradeUI=SynergyUpgradeUI;
if(typeof module==='object'&&module.exports)module.exports=SynergyUpgradeUI;
})(typeof window==='object'?window:globalThis);
