/* Ordinary inventory item -> current own active pet. Only server receipts acknowledge use. */
(function(root){
'use strict';
const PROFILE='ordinary-own-active-pet-stat-zero-delay-v1';
const ROWS={3704:[10,65535],3705:[11,65535],8101:[10,350],8127:[10,600],8143:[10,1000],8144:[11,1000],8205:[10,600],8344:[10,50000],8345:[11,50000],9391:[10,5000]};
// Fixed T849/T853 family: [stat index, amount, original client delay ms].
const DELAYED_PROFILE='ordinary-own-active-pet-stat-delayed-v1';
const DELAYED_ROWS={164:[10,30,252],165:[10,100,357],166:[10,150,399],167:[11,50,357],168:[11,100,441],169:[11,150,504],186:[10,300,441],187:[11,50,336],299:[10,5,105],301:[10,10,210],302:[10,20,252],303:[10,50,315],304:[10,100,378],305:[10,250,441],306:[11,5,105],307:[11,20,231],308:[11,40,315],1191:[10,600,504],1192:[11,100,420],1196:[10,200,399],4272:[10,30,231],4273:[10,30,231],4336:[10,320,483],4337:[11,80,399],4338:[10,500,504],4339:[11,110,462],4366:[10,15,210],4367:[10,30,252],4368:[10,60,315],4370:[10,240,441],4372:[10,480,525],4373:[10,600,546],4374:[11,5,105],4375:[11,10,168],4376:[11,20,231],4377:[11,40,315],4378:[11,60,357],4379:[11,80,399],4380:[11,100,441],4381:[11,120,483],5900:[10,420,504],5901:[11,90,399],5902:[10,720,546],5903:[11,150,483],8227:[10,300,441],8228:[11,50,336],8254:[10,3000,441],8255:[10,9000,441],8585:[10,1000,315],8617:[10,500,651],8618:[10,1000,756],8619:[10,2500,861],8620:[10,5000,966],8659:[10,1080,756],8660:[10,1320,861],8661:[10,1560,966]};
const rowFor=item=>Object.hasOwn(ROWS,item)?ROWS[item]:Object.hasOwn(DELAYED_ROWS,item)?DELAYED_ROWS[item]:null;
const profileFor=item=>Object.hasOwn(DELAYED_ROWS,item)?DELAYED_PROFILE:PROFILE;
const SOURCE=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const PET=['status','hp','mp','max_hp','max_mp'];
const copy=x=>x==null?null:JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const equal=(a,b,keys)=>object(a)&&object(b)&&keys.every(k=>a[k]===b[k]);
const sameSource=(a,b)=>exact(a,SOURCE)&&exact(b,SOURCE)&&equal(a,b,SOURCE);
const identity=p=>({slot:p.slot,generation:p.generation,resource:p.resource});
const validTarget=t=>exact(t,['slot','generation','resource'])&&int(t.slot,2)&&int(t.generation,Number.MAX_SAFE_INTEGER)&&t.generation>0&&int(t.resource)&&t.resource>0;
const sameTarget=(a,b)=>equal(a,b,['slot','generation','resource']);
const validPet=p=>exact(p,PET)&&PET.every(k=>int(p[k]))&&p.status===0&&p.max_hp>0&&p.hp<=p.max_hp&&p.mp<=p.max_mp;
const source=s=>exact(s,SOURCE)&&SOURCE.every(k=>int(s[k]))&&int(s.slot,79)&&!!rowFor(s.item)&&s.count>0&&s.count<=999&&SOURCE.slice(3).every(k=>s[k]===0);
function petStats(p,ownPet=true){
 const s=p?.stats;
 if(!Array.isArray(s)||s.length!==14||!s.every(n=>int(n))||p.hp!==s[10]||p.max_hp!==s[12])return null;
 // PetView variant is the original status byte; status is an optional 6E alias.
 if(ownPet&&(p.variant!==0||Object.hasOwn(p,'status')&&p.status!==p.variant))return null;
 if(!ownPet&&Object.hasOwn(p,'status')&&p.status!==0)return null;
 const result={status:ownPet?p.variant:0,hp:s[10],mp:s[11],max_hp:s[12],max_mp:s[13]};return validPet(result)?result:null;
}
function profile(p){
 const r=object(p)&&int(p.item)&&rowFor(p.item);
 return !!r&&p.profile_id===profileFor(p.item)&&(p.profile_id===DELAYED_PROFILE?p.client_delay_ms===r[2]:p.client_delay_ms===undefined||p.client_delay_ms===0)&&typeof p.name==='string'&&p.target==='own_active_pet'&&p.quantity===1&&p.stat_index===r[0]&&p.stat===(r[0]===10?'hp':'mp')&&p.maximum_stat==='max_'+p.stat&&p.amount===r[1];
}
const labels={pending:'用药已提交，等待服务器源数量与目标宠物属性双证；发送后不能撤销。',confirmed:'服务器已确认消耗 1 件：源数量与目标宠物属性均已观察。',unconfirmed:'用药结果未确认，请同步当前连接核对；不会自动重发。',conflict:'用药结果存在差异，请同步当前连接核对；不会自动重发。'};
function receipt(op){
 const keys=['kind','request_id','source_slot','item','target','pet_before','profile_id','stat','stat_index','status','state_before','observed'];
 if(object(op)&&Object.hasOwn(op,'epoch'))keys.push('epoch');
 if(!exact(op,keys)||op.kind!=='use_pet_stat'||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!source(op.item)||op.source_slot!==op.item.slot||!validTarget(op.target)||!validPet(op.pet_before)||op.profile_id!==profileFor(op.item.item)||!Object.hasOwn(labels,op.status)||Object.hasOwn(op,'epoch')&&!int(op.epoch,Number.MAX_SAFE_INTEGER))return false;
 const row=rowFor(op.item.item),stat=row[0]===10?'hp':'mp',before=op.pet_before[stat],maximum=op.pet_before['max_'+stat],o=op.observed;
 return op.stat===stat&&op.stat_index===row[0]&&exact(op.state_before,['before','maximum','expected_after'])&&op.state_before.before===before&&op.state_before.maximum===maximum&&op.state_before.expected_after===Math.min(maximum,65535,before+row[1])&&exact(o,['source','stat','value'])&&typeof o.source==='boolean'&&typeof o.stat==='boolean'&&(o.stat?int(o.value):o.value===null)&&(op.status!=='confirmed'||o.source&&o.stat);
}
class PetStatItemUI {
 constructor(view){
  this.v=view;this.$=id=>(view.$|| (key=>document.getElementById(key)))('pet-stat-item-'+id);
  this.serial=0;this.eventId=0;this.world=null;this.operation=null;this.flight=null;this.previous=null;this.retired=new Set();this.refreshed=new Set();this.sourceSlot=null;this.targetSlot=null;this.sourceItem=null;this.preview=null;this.note='等待背包与宠物完整同步。';
  this.$('source').onchange=e=>this.selectSource(e.target.value);this.$('target').onchange=e=>this.selectTarget(e.target.value);
  root.addEventListener?.('pagehide',()=>this.cancel());
  this.$('select').onclick=()=>this.select();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();this.paint();
 }
 get busy(){return !!(this.sourceItem||this.preview||this.flight||this.operation&&this.operation.status!=='confirmed')}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return !!c&&c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&this.epoch===this.v.live.epoch&&this.stream===this.v.live.generation&&this.map===this.world.map&&this.actor===this.world.player?.entity_id}
 profile(item){const list=this.world?.pet_consumable_capabilities?.profiles;if(!Array.isArray(list))return null;const rows=list.filter(p=>p?.item===item);return rows.length===1&&profile(rows[0])?rows[0]:null}
 sources(){const pocket=this.world?.inventory?.pocket;return object(pocket)?Object.entries(pocket).filter(([k,s])=>source(s)&&String(s.slot)===k&&this.profile(s.item)).map(([,s])=>s).sort((a,b)=>a.slot-b.slot):[]}
 available(){
  if(this.world?.pets_snapshot_complete!==true||!object(this.world.pets))return [];
  const rows=[];for(let slot=0;slot<3;slot++){const p=this.world.pets['0:'+slot];if(p?.storage===0&&p.slot===slot&&validTarget(identity(p))&&p.stats_current===true&&petStats(p))rows.push(p)}return rows;
 }
 selected(){return this.available().find(p=>p.slot===this.targetSlot)||null}
 owner(){const p=this.world?.player,stats=petStats(p,false);return stats&&stats.hp>0?{entity_id:p.entity_id,...stats,status_present:Object.hasOwn(p,'status'),stats:copy(p.stats)}:null}
 gate(){
  const w=this.world;
  if(!this.v.live.ready||this.snapshotReady===false||!this.bound()||!int(this.epoch,Number.MAX_SAFE_INTEGER)||typeof w.map!=='string'||!w.map||!int(w.player?.entity_id,1023)||!object(w.inventory?.pocket)||!object(w.inventory?.equipment)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待当前连接及完整背包、宠物和技能同步。';
  if(this.flight||this.operation&&this.operation.status!=='confirmed')return '请先同步此次用药结果；结果未明时不会重发。';
  if(!this.owner())return '等待主人正常状态及完整属性同步。';
  if(typeof this.v.gate!=='function')return '等待共享操作状态同步。';
  const reason=this.v.gate();return reason===''?'':typeof reason==='string'?reason:'请等待当前操作完成。';
 }
 delayRemaining(pr){
  if(pr?.profile_id!==DELAYED_PROFILE)return 0;
  if(typeof this.v.consumableDelayRemaining!=='function')return null;
  try{const remaining=this.v.consumableDelayRemaining(pr);return int(remaining,Number.MAX_SAFE_INTEGER)?remaining:null}catch{return null}
 }
 clearDelayTimer(){
  if(this.delayTimer!==undefined)clearTimeout(this.delayTimer);
  this.delayTimer=undefined;this.delayTimerToken=null;
 }
 paintDelayTimer(pr,remaining,gate){
  if(gate||pr?.profile_id!==DELAYED_PROFILE||remaining===null||remaining===0){this.clearDelayTimer();return}
  // The shared callback owns time and state. This timer only wakes the selected UI.
  if(this.delayTimer!==undefined&&this.delayTimerToken.item===pr.item&&this.current(this.delayTimerToken.context))return;
  this.clearDelayTimer();const token=this.delayTimerToken={item:pr.item,context:this.context()};
  this.delayTimer=setTimeout(()=>{
   if(this.delayTimerToken!==token)return;
   this.delayTimer=undefined;this.delayTimerToken=null;
   if(this.current(token.context)&&this.bound())this.paint();
  },Math.min(remaining,2147483647));
 }
 resetChoice(){this.clearDelayTimer();this.sourceSlot=null;this.sourceItem=null;this.targetSlot=null;this.preview=null}
 parseSlot(value,max){return typeof value==='number'&&int(value,max)?value:typeof value==='string'&&/^(0|[1-9][0-9]*)$/.test(value)&&int(Number(value),max)?Number(value):null}
 selectSource(value,expected){
  this.paint();if(this.gate())return false;const slot=this.parseSlot(value,79),item=this.sources().find(s=>s.slot===slot);this.resetChoice();
  if(item&&(expected===undefined||sameSource(item,expected))){this.sourceSlot=slot;this.sourceItem=copy(item)}
  this.note='';this.paint();return !!this.sourceItem;
 }
 selectTarget(value){
  this.paint();if(this.gate())return false;const slot=this.parseSlot(value,2);this.preview=null;this.targetSlot=this.available().some(p=>p.slot===slot)?slot:null;this.note='';this.paint();return this.targetSlot!==null;
 }
 sourceValid(){return sameSource(this.sourceItem,this.world?.inventory?.pocket?.[this.sourceSlot])&&!!this.profile(this.sourceItem.item)}
 select(){
  this.paint();if(this.gate()||!this.sourceValid()||!this.selected())return false;
  const p=this.selected(),pr=this.profile(this.sourceItem.item);
  this.preview={...this.context(),source_slot:this.sourceSlot,expected:copy(this.sourceItem),target:identity(p),expected_pet:petStats(p),owner:this.owner(),profile:copy(pr),name:typeof p.name==='string'?p.name:'宠物 '+p.resource};
  this.note='';this.paint();return true;
 }
 previewValid(){
  const c=this.preview,p=this.selected();
  return !!c&&this.current(c)&&this.sourceValid()&&sameSource(c.expected,this.sourceItem)&&!!p&&sameTarget(c.target,p)&&equal(c.expected_pet,petStats(p),PET)&&JSON.stringify(c.owner)===JSON.stringify(this.owner())&&JSON.stringify(c.profile)===JSON.stringify(this.profile(c.expected.item));
 }
 cancel(){this.resetChoice();this.note=this.flight||this.operation&&this.operation.status!=='confirmed'?'已收起选择；已发送请求不能撤销，仍等待服务器结果。':'已取消选择，未发送用药请求。';this.paint()}
 close(){this.cancel()}
 clear(){this.serial++;this.world=null;this.snapshotReady=false;this.resetChoice();this.note='连接变化，等待权威快照；不会自动重发。';this.paint()}
 sameIntent(a,b){return a.request_id===b.request_id&&a.source_slot===b.source_slot&&sameSource(a.expected||a.item,b.item)&&sameTarget(a.target,b.target)&&equal(a.expected_pet||a.pet_before,b.pet_before,PET)}
 key(id){return this.epoch+':'+id}
 applyOperation(op){
  if(!receipt(op)||Object.hasOwn(op,'epoch')&&op.epoch!==this.epoch||this.retired.has(this.key(op.request_id))||op.request_id===this.previous?.operation.request_id)return false;
  if(this.flight&&!this.sameIntent(this.flight,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id&&(old.status!=='pending'||!this.sameIntent(old,op)||old.observed.source&&!op.observed.source||old.observed.stat&&!op.observed.stat))return false;
  if(old&&old.request_id!==op.request_id){if(old.status!=='confirmed')return false;this.retired.add(this.key(old.request_id))}
  const p=this.world?.pets?.['0:'+op.target.slot];
  // A receipt cannot attach to a replaced/dead pet; unknown/conflict still preserves the lock.
  if(op.status==='confirmed'&&(!p||p.storage!==0||p.stats_current!==true||!sameTarget(op.target,p)||!petStats(p)))return false;
  this.operation=copy(op);this.resetChoice();this.note='';
  this.flight=op.status==='confirmed'?null:{...this.context(),request_id:op.request_id,source_slot:op.source_slot,expected:copy(op.item),target:copy(op.target),expected_pet:copy(op.pet_before)};
  return true;
 }
 sync(state,stream=this.v.live.generation){
  if(!object(state)||state.epoch!==this.v.live.epoch||!int(state.epoch,Number.MAX_SAFE_INTEGER)||stream!==this.v.live.generation)return;
  if(this.stream===stream&&this.epoch===state.epoch&&int(state.last_event_id,Number.MAX_SAFE_INTEGER)&&state.last_event_id<this.eventId)return;
  const w=state.world,hasOwner=typeof w?.map==='string'&&!!w.map&&int(w.player?.entity_id,1023),sameOwner=this.epoch===state.epoch&&(!hasOwner||this.map===w.map&&this.actor===w.player.entity_id);
  if(!sameOwner){for(const op of [this.operation,this.flight])if(op)this.retired.add(this.key(op.request_id));this.operation=null;this.flight=null;this.previous=null;this.refreshed.clear()}
  this.serial++;this.epoch=state.epoch;this.stream=stream;this.world=w||null;this.snapshotReady=state.ready!==false;if(hasOwner||!sameOwner){this.map=w?.map;this.actor=w?.player?.entity_id}this.eventId=int(state.last_event_id,Number.MAX_SAFE_INTEGER)?state.last_event_id:0;this.resetChoice();this.note='';
  const previous=w?.inventory_previous;
  if(exact(previous,['original_epoch','prior_session','operation'])&&previous.prior_session===true&&int(previous.original_epoch,Number.MAX_SAFE_INTEGER)&&previous.original_epoch<state.epoch&&receipt(previous.operation)&&['unconfirmed','conflict'].includes(previous.operation.status)&&(!Object.hasOwn(previous.operation,'epoch')||previous.operation.epoch===previous.original_epoch)){this.previous=copy(previous);this.retired.add(this.key(previous.operation.request_id))}
  if(hasOwner&&w?.inventory_operation)this.applyOperation(w.inventory_operation);
  // A refresh without a receipt cannot dismiss a possibly submitted intent.
  if(this.flight)this.flight={...this.flight,...this.context()};
  this.paint();if(this.operation&&this.operation.status!=='confirmed'&&this.operation.status!=='pending')void this.refreshOnce(this.flight);
 }
 async refreshOnce(token){
  const waiting=()=>token&&token.epoch===this.v.live.epoch&&token.stream===this.v.live.generation&&this.bound()&&this.flight?.request_id===token.request_id;
  const key=token&&token.epoch+':'+token.request_id;if(!waiting()||this.refreshed.has(key))return;this.refreshed.add(key);
  try{await this.v.live.refresh()}catch{if(waiting()){this.note='同步未完成，请使用“同步当前连接”核对；不要重复用药。';this.paint()}}
 }
 reconcileReceipt(){
  const op=this.operation,token=this.flight;
  if(!token||!op||op.status==='confirmed')return;
  if(op.status!=='pending'){void this.refreshOnce(token);return}
  if(!op.observed.source&&!op.observed.stat)return;
  // Source and pet stats travel in separate events. A full snapshot between
  // those events tears down the party selection and the shortcut receipt.
  // Keep the lock; the timer can only start the existing one-shot read.
  if(this.partial?.id===op.request_id&&this.current(this.partial))return;
  const hold=this.partial={...this.context(),id:op.request_id};
  setTimeout(()=>{
   if(this.partial!==hold)return;
   this.partial=null;
   if(this.current(hold)&&this.flight?.request_id===hold.id&&this.operation?.status==='pending')
    void this.refreshOnce(token);
  },350);
 }
 async confirm(beforeDispatch=null){
  this.paint();if(this.gate()||!this.previewValid()||this.delayRemaining(this.preview.profile)!==0)return false;
  const token={...this.preview,request_id:crypto.randomUUID()};
  if(!/^[A-Za-z0-9_-]{1,80}$/.test(token.request_id)||this.retired.has(this.key(token.request_id))||this.operation?.request_id===token.request_id){this.note='请求标识已使用，请重新预览；未发送请求。';this.preview=null;this.paint();return false}
  const body={epoch:token.epoch,request_id:token.request_id,source_slot:token.source_slot,expected:copy(token.expected),target:copy(token.target),expected_pet:copy(token.expected_pet)};
  if(beforeDispatch!==null){
   let accepted=false;
   try{accepted=typeof beforeDispatch==='function'&&beforeDispatch()===true}catch{}
   if(!accepted||!this.current(token)||this.gate()||!this.previewValid()||this.preview.source_slot!==token.source_slot||!sameSource(this.preview.expected,token.expected)||!sameTarget(this.preview.target,token.target)||!equal(this.preview.expected_pet,token.expected_pet,PET)||this.delayRemaining(token.profile)!==0){
    if(this.current(token)){this.note='快捷用药的成员、源或连接已变化；未发送请求。';this.paint()}
    return false;
   }
  }
  if(this.operation)this.retired.add(this.key(this.operation.request_id));this.operation=null;this.flight=token;this.resetChoice();this.note='用药请求发送中；数量和宠物属性以服务器为准。';
  // Direct F-key checks run after the last preparatory paint. Keep the flight
  // reserved synchronously, then dispatch before any further repaint callback.
  if(beforeDispatch===null)this.paint();let refresh=false;
  try{
   const pending=this.v.live.post('/api/inventory/use-pet-stat',body);
   if(beforeDispatch!==null)this.paint();
   const result=await pending;
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||result?.status!=='pending'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.flight?.request_id===token.request_id&&(!this.operation||this.operation.status==='pending')){
    if(error?.serverRejected&&!this.operation){this.retired.add(this.key(token.request_id));this.flight=null;this.note='网关未提交此次用药，请核对状态后重新选择。'}
    else{this.note='用药结果未明，正在同步当前连接；不会自动重发。';refresh=true}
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
   const changed=this.applyOperation(e.operation);this.paint();if(changed)this.reconcileReceipt();return;
  }
  // Root applies server inventory/owner projections before forwarding events.
  this.paint();
 }
 paint(){
  if(this.sourceItem&&!this.sourceValid()){this.resetChoice();this.note='背包源槽已变化，请重新选择。'}
  if(this.preview&&!this.previewValid()){this.preview=null;this.note='源、目标、主人或连接已变化，请重新预览。'}
  const rows=this.available(),sources=this.sources(),gate=this.gate(),options=(id,list,value)=>{const node=this.$(id);node.replaceChildren(...list.map(([v,label])=>{const o=document.createElement('option');o.value=String(v);o.textContent=label;return o}));node.value=value===null?'':String(value)};
  options('source',[['','请选择背包药品…'],...sources.map(s=>[s.slot,`槽 ${s.slot} · ${this.profile(s.item).name} × ${s.count}`])],this.sourceSlot);
  options('target',[['','请选择自有出战宠…'],...rows.map(p=>[p.slot,`出战槽 ${p.slot+1} · ${typeof p.name==='string'?p.name:'宠物 '+p.resource} · HP ${p.stats[10]}/${p.stats[12]} · MP ${p.stats[11]}/${p.stats[13]}`])],this.targetSlot);
  const selectedProfile=this.sourceItem&&this.profile(this.sourceItem.item),remaining=this.delayRemaining(selectedProfile);
  this.paintDelayTimer(selectedProfile,remaining,gate);
  this.$('source').disabled=!!gate;this.$('target').disabled=!!gate||!this.sourceItem;this.$('select').disabled=!!gate||!this.sourceValid()||!this.selected();this.$('confirm').disabled=!!gate||!this.preview||remaining!==0;this.$('cancel').disabled=!this.sourceItem&&!this.preview;
  const p=this.preview,pr=p?.profile,pet=p?.expected_pet;
  this.$('preview').textContent=p?`使用 1 件 ${pr.name}（源槽 ${p.source_slot}，当前 ${p.expected.count} 件）→ 出战槽 ${p.target.slot+1}：${p.name}。${pr.stat.toUpperCase()} ${pet[pr.stat]}/${pet[pr.maximum_stat]}，增加上限 ${pr.amount}，预计 ${Math.min(pet[pr.maximum_stat],65535,pet[pr.stat]+pr.amount)}；满值仍消耗 1 件。实际属性以服务器为准。`:'从正常背包选择药品和自有出战宠，预览后确认使用 1 件；取消不发送请求。';
  const delayNote=selectedProfile?.profile_id===DELAYED_PROFILE?`同种物品使用间隔 ${selectedProfile.client_delay_ms} 毫秒（主人与出战宠、跨背包槽共享）；${remaining===null?'等待用药间隔同步。':remaining>0?`当前还需等待约 ${remaining} 毫秒。`:'当前间隔已结束。'}`:'';
  const history=this.previous?'上次用药记录未完整确认；当前快照仅供核对，不补记旧请求成功。':'';
  this.$('status').textContent=[this.bound()&&this.operation?labels[this.operation.status]:this.bound()?history:'',this.note,gate,delayNote].filter(Boolean).join(' ');
 }
}
root.PetStatItemUI=PetStatItemUI;
if(typeof module==='object'&&module.exports)module.exports=PetStatItemUI;
})(typeof window==='object'?window:globalThis);
