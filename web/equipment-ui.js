/* Ordinary equipment intents. Profiles and result receipts belong to the gateway. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x));
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const integer=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(o,keys)=>object(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const equal=(a,b)=>{
 if(a===b)return true;
 if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]));
 if(!object(a)||!object(b))return false;
 const keys=Object.keys(a);return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
};
const itemKeys=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const profileKeys=['item','required_level','allowed_slots','ordinary','can_equip_type'];
const operationKeys=['kind','request_id','epoch','actor','pocket_slot','equipment_slot','item'];
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const positionHint='请停步后选择“重新入图核对位置”。核位不会代为穿脱，同步后请重新选择装备。';
const labels={pending:'已提交，等待服务器装备资产与角色状态同步；发送后不能撤销。',confirmed:'服务器已确认装备资产与角色状态同步。',unconfirmed:'装备结果未确认，请同步当前连接核对；不会自动重发。',conflict:'装备结果冲突，请同步当前连接核对；不会自动重发。'};
function validRow(i,max){
 return exact(i,itemKeys)&&integer(i.slot,max)&&integer(i.item,65535)&&integer(i.count,65535)&&integer(i.duration,4294967295)&&['option','option_level','synergy','synergy_level'].every(k=>integer(i[k],255));
}
function validInventory(inv){
 return exact(inv,['pocket','equipment'])&&['pocket','equipment'].every(group=>object(inv[group])&&Object.entries(inv[group]).every(([key,i])=>validRow(i,group==='pocket'?79:14)&&String(i.slot)===key));
}
function validItem(i,max){return validRow(i,max)&&i.item>0&&i.count===1&&i.duration===0}
function validProfile(p,key){return exact(p,profileKeys)&&integer(p.item,65535)&&p.item>0&&String(p.item)===key&&integer(p.required_level,255)&&p.ordinary===true&&typeof p.can_equip_type==='boolean'&&Array.isArray(p.allowed_slots)&&p.allowed_slots.length>0&&p.allowed_slots.length<=10&&p.allowed_slots.every(s=>integer(s,10)&&s>0)&&new Set(p.allowed_slots).size===p.allowed_slots.length}
// Compare only the two observed records. A change in the same window may
// have other causes (e.g. recovery), so never present a predicted item bonus.
function compareStats(before,after,pet=false){
 const valid=v=>Array.isArray(v)&&v.length===14&&v.every(n=>integer(n,65535));
 if(!valid(before?.stats)||!valid(after?.stats))return '';
 const roles={1:'力量',2:'敏捷',3:'准确',4:'幸运'};
 const names={10:'HP',11:'MP',12:'HP 上限',13:'MP 上限',...(pet?{}:roles)};
 const changes=[];
 before.stats.forEach((value,i)=>{
  if(!pet&&!names[i])return;
  if(value!==after.stats[i])changes.push(`${names[i]||'属性['+i+']'} ${value} → ${after.stats[i]}`);
 });
 if(!pet&&root.GrowthUI?.combatStats){
  const old=root.GrowthUI.combatStats(before.stats),current=root.GrowthUI.combatStats(after.stats);
  ['攻击力','命中率','回避率'].forEach((label,i)=>{
   if(old[i]!==current[i])changes.push(`${label} ${old[i]} → ${current[i]}`);
  });
 }
 if(pet&&before.synergy!==after.synergy)changes.push(`协同 ${before.synergy} → ${after.synergy}`);
 return changes.length?'同步前后变化（可能含其他影响）　'+changes.join(' · '):'同步前后属性数值相同。';
}
function mountHistory(receipts){
 if(!receipts?.before)return null;
 const details=document.createElement('details');
 details.className='gear-history';details.hidden=true;
 const summary=document.createElement('summary');
 receipts.before(details);details.append(summary,receipts);
 return count=>{
  details.hidden=!count;
  summary.textContent=`查看操作记录（${count}）`;
 };
}
function jump(panel){
 if(!panel)return;
 panel.tabIndex=-1;
 panel.focus?.({preventScroll:true});
 panel.scrollIntoView?.({block:'start'});
}
function element(type,textContent,className){
 return Object.assign(document.createElement(type),{textContent,className});
}
function button(label,click){
 return Object.assign(element('button',label,'gear-shortcut'),{type:'button',onclick:click});
}
class EquipmentUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('equipment-'+id);this.serial=0;
  this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded=new Set();this.refreshed=new Set();this.mount();this.clear();
  this.$('source').onchange=()=>this.choose('equip');this.$('worn').onchange=()=>this.choose('unequip');
  this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 mount(){
  const status=document.getElementById('inventory-status');
  if(status?.after){
   const links=element('div','','gear-links');
   this.bagPreview=button('',()=>this.previewSelected());
   links.append(button('角色装备',()=>jump(this.$('panel'))),
    button('宠物穿装',()=>jump(document.getElementById('pet-equipment-panel'))),
    button('宠物脱下',()=>jump(document.getElementById('pet-unequip-panel'))),
    this.mountPosition(document.getElementById('bag-panel')),this.bagPreview);
   status.after(links);
  }
  this.slots=element('div','','gear-slots');
  this.$('preview').after?.(this.slots);
  this.mountInspection();
 }
 mountPosition(panel){
  const control=this.positionButton=button('重新入图核对位置',activate);
  control.id='equipment-position';control.title=positionHint;control.hidden=control.disabled=true;
  const ui=this,live=this.v.live;
  let source,pressed;
  const reset=()=>{pressed=null};
  const observer=typeof MutationObserver==='function'?new MutationObserver(records=>{
   if(records.some(r=>r.target===panel))reset();
   if(ui.lastRecovery!==ui.moveRecovery()||ui.lastMoving!==!!live.movingPost)ui.paint();
   else ui.paintPosition();
  }):null;
  // The HUD mounts after this panel and repaints after the equipment reducer.
  // HUD motionChanged also sets the tooltip when a walk starts or ends
  // without changing either boolean attribute.
  this.paintPosition=(capture=false)=>{
   const next=document.getElementById('battle-position');
   if(source!==next){
    reset();source=next;observer?.disconnect();
    if(panel)observer?.observe(panel,{attributes:true,attributeFilter:['hidden']});
    if(source)observer?.observe(source,{attributes:true,attributeFilter:['hidden','disabled','title']});
   }
   const game=root.gameplay,motion=live.motion?.get(0);
   const recovery=ui.moveRecovery();
   const label=recovery?'移动待核对 · 请重新登录':'重新入图核对位置';
   if(control.textContent!==label)control.textContent=label;
   if(control.title!==(recovery||positionHint))control.title=recovery||positionHint;
   const needed=live.ready&&ui.world&&game?.world===ui.world&&game.v===ui.v&&motion&&
    !ui.stationary()&&!EquipmentUI.stationary(motion)&&source&&!source.hidden&&source.isConnected;
   if(control.hidden!==!needed)control.hidden=!needed;
   const blocked=!needed||!panel||panel.hidden||source.disabled||!integer(ui.boundEntry)||!ui.boundEntry||ui.boundEntry!==live.entryGeneration||
    ui.gate()||root.BattleHUD?.positionGate?.(game)!=='';
   if(control.disabled!==!!blocked)control.disabled=!!blocked;
   if(blocked){reset();return null}
   if(capture)return {...ui.context(),source,motion,entry:live.entryGeneration,
    location:JSON.stringify([motion.cell,motion.target,motion.position_valid,motion.position_requires_resync])};
  };
  const plain=e=>!e.shiftKey&&!e.ctrlKey&&!e.altKey&&!e.metaKey;
  control.onpointerdown=e=>{pressed=e.isPrimary&&e.button===0&&plain(e)?ui.paintPosition(true):null};
  control.onkeydown=e=>{
   if(e.key==='Enter'||e.key===' ')pressed=!e.repeat&&plain(e)?ui.paintPosition(true):null;
   else reset();
  };
  control.onpointercancel=control.onblur=reset;
  root.addEventListener?.('blur',reset);
  document.addEventListener?.('visibilitychange',reset);
  function activate(e){
   const before=pressed;reset();
   if(!before||!plain(e)||e.detail>1||document.hidden||!document.hasFocus()||control.disabled||control.hidden)return;
   const now=ui.paintPosition(true);
   if(!now||!ui.current(before)||now.entry!==before.entry||now.source!==before.source||
      now.motion!==before.motion||now.location!==before.location)return;
   // Only the HUD owns the resync request and its per-epoch lock. No gear
   // intent survives this click, even if the request result is unknown.
   control.disabled=true;
   ui.choice=ui.gesture=null;
   root.gameplay.cancelInventoryPreview();
   ui.note='重新入图核对位置，不会代为穿脱。同步后请重新选择装备。';
   source.click();
   ui.paint();
  }
  return control;
 }
 showPreview(owner){
  if(owner===this&&!this.stationary()&&this.positionButton&&!this.positionButton.hidden){
   this.positionButton.scrollIntoView?.({block:'nearest'});return;
  }
  jump(owner.$('panel'));
 }
 mountInspection(){
  const panel=document.getElementById('bag-panel'),detail=document.getElementById('bag-inspect');
  if(!panel?.querySelector?.('.bag-overview')||!detail)return;
  this.detail=detail;
  this.mountGestures(panel);
  const inspect=e=>{
   const cell=e.target.closest('[data-slot][data-item]'),grid=cell?.parentElement;
   if(!grid||!['bag-grid','equipment-grid'].includes(grid.id)||!this.world||panel.hidden)return;
   const worn=grid.id==='equipment-grid',slot=Number(cell.dataset.slot);
   const item=this.world.inventory?.[worn?'equipment':'pocket']?.[slot];
   if(!item||!equal(item,cell.slotItem)||root.gameplay?.world!==this.world)return;
   if(e.type==='contextmenu')e.preventDefault();
   this.inspected={cell,worn,slot,serial:this.serial};
   this.paintInspection();
   if(e.type!=='dblclick'||e.button!==0||e.shiftKey||e.ctrlKey||e.altKey||e.metaKey||this.gate())return;
   if(!worn){
    if(this.finishGesture(cell,'equip'))return;
    if(this.selected()?.item.slot===slot)this.previewSelected();
   }else if(slot>=1&&slot<=10&&this.profile(item)){
    this.$('worn').value=String(slot);
    this.choose('unequip');
    if(this.choice?.item.slot===slot)this.showPreview(this);
   }
  };
  for(const type of ['mouseover','focusin','contextmenu','dblclick'])panel.addEventListener(type,inspect);
 }
 mountGestures(panel){
  const mime='application/x-lrmm-worn',plain=e=>!e.shiftKey&&!e.ctrlKey&&!e.altKey&&!e.metaKey;
  const reset=()=>{this.gesture=null};
  document.addEventListener('mousedown',e=>{
   const cell=e.target.closest?.('#equipment-grid [data-item],#bag-grid [data-item]');
   if(!cell||e.button||!plain(e)||panel.hidden)return reset();
   if(e.detail===2&&cell===this.gesture?.cell&&!this.gesture.drag){
    this.gesture.second=true;return;
   }
   reset();
   if(e.detail!==1||!this.world||this.gate()||!this.stationary())return;
   const kind=cell.parentElement.id==='equipment-grid'?'unequip':'equip';
   const item=this.world.inventory[kind==='equip'?'pocket':'equipment'][cell.dataset.slot];
   if(!item||!equal(item,cell.slotItem)||this.inspect(kind,item).reason)return;
   this.gesture={...this.context(),cell,kind,item:copy(item),inventory:copy(this.world.inventory),
    player:copy(this.world.player),profiles:copy(this.profiles),started:performance.now()};
  },true);
  root.addEventListener('blur',reset);
  document.addEventListener('keydown',reset);
  document.addEventListener('dragend',reset);
  new MutationObserver(reset).observe(panel,{attributes:true,attributeFilter:['hidden']});
  panel.addEventListener('dragstart',e=>{
   const c=this.gesture;
   if(!e.target.closest('#equipment-grid [data-item]'))return reset();
   if(!c||c.kind!=='unequip'||c.cell!==e.target||!plain(e)||!e.dataTransfer){
    if(!c&&plain(e)&&this.world&&!this.gate()&&!this.stationary()){
     this.note='未脱下装备。'+(this.moveRecovery()||positionHint);
     this.paint();
    }
    reset();e.preventDefault();return;
   }
   c.drag=crypto.randomUUID();
   e.dataTransfer.setData(mime,c.drag);e.dataTransfer.effectAllowed='move';
  });
  const empty=e=>plain(e)&&this.gesture?.drag&&e.dataTransfer?.types.includes(mime)&&
   e.target.closest('#bag-grid [data-slot]:not([data-item])');
  panel.addEventListener('dragover',e=>{
   if(empty(e)){e.preventDefault();e.dataTransfer.dropEffect='move'}
  });
  panel.addEventListener('drop',e=>{
   const cell=empty(e),c=this.gesture;
   if(!cell||e.dataTransfer.getData(mime)!==c.drag)return reset();
   e.preventDefault();
   if(!panel.hidden&&!this.world?.inventory?.pocket?.[cell.dataset.slot])this.finishGesture(c.cell,'unequip');
   reset();
  });
 }
 finishGesture(cell,kind){
  const c=this.gesture;this.gesture=null;
  if(!c||c.cell!==cell||c.kind!==kind||!cell.isConnected||!equal(cell.slotItem,c.item)||
    (kind==='equip'?(!c.second||this.selected()?.item.slot!==c.item.slot):!c.drag)||
    performance.now()-c.started>(c.drag?12000:900)||this.gate()||!this.canSubmit(c)||
    root.gameplay?.world!==c.world||this.inspect(kind,c.item).reason)return false;
  // Use the original preimage and the same submission lock as the detail panel.
  this.choice=c;this.note='';void this.confirm();return true;
 }
 paintInspection(){
  if(!this.inspected)return;
  const {cell,worn,slot,serial}=this.inspected;
  const item=this.world?.inventory?.[worn?'equipment':'pocket']?.[slot];
  if(!cell.isConnected||this.serial!==serial||!item||!equal(cell.slotItem,item)){
   this.inspected=null;this.detail.textContent='悬停或右击查看物品详情';return;
  }
  const profile=this.profile(item);
  const lines=[`${worn?'装备':'背包'} ${slot} · ${this.name(item.item)} × ${item.count}`];
  if(profile){
   lines.push(`需要 ${profile.required_level} 级 · 角色类型${profile.can_equip_type?'符合':'不符'} · 槽 ${profile.allowed_slots.join('、')}`);
   lines.push(this.inspect(worn?'unequip':'equip',item).reason||this.moveRecovery()||(!this.stationary()?positionHint:worn?'拖至背包空格脱下，放入首个空格':'双击穿上'));
  }else if(!worn&&root.petEquipmentUI?.world===this.world&&root.petEquipmentUI?.profile?.(item.item)){
   lines.push(root.petEquipmentUI.sourceReason(item)||'宠物装备 · 选中后点击预览，再选择口袋宠物');
  }
  if(item.option||item.option_level)lines.push(`附加 ${item.option} · 等级 ${item.option_level}`);
  if(item.synergy||item.synergy_level)lines.push(`协同 ${item.synergy} · 等级 ${item.synergy_level}`);
  if(item.duration)lines.push(`时效记录 ${item.duration}（剩余时间待核对）`);
  const text=lines.join('\n');
  if(text!==this.detail.textContent)this.detail.textContent=text;
 }
 selected(){
  const game=root.gameplay,selection=game?.inventorySelection,s=selection?.source_slot;
  if(!this.world||game?.world!==this.world||game.inventoryDestination!=null||!integer(s,79))return null;
  const item=this.world.inventory?.pocket?.[s];
  if(item?.slot!==s||!equal(selection.expected,item))return null;
  const owner=this.profile(item)?this:root.petEquipmentUI?.profile?.(item.item)?root.petEquipmentUI:null;
  if(!owner||owner.world!==this.world)return null;
  return {owner,item};
 }
 previewSelected(){
  const pick=this.selected();
  if(!pick||pick.owner.gate()||!equal(this.bagPreview.expected,pick.item))return;
  const {owner,item}=pick;
  if(owner===this){this.$('source').value=String(item.slot);this.choose('equip')}
  else if(!owner.previewSource(item))return;
  this.showPreview(owner);
 }
 clear(){this.serial++;this.changes='';this.world=null;this.profiles={};this.choice=null;this.note='等待完整入图同步。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 // Deliberately local: sibling shared locks may call this getter themselves.
 get busy(){return !!(this.flight||this.request||this.unknown||['pending','unconfirmed','conflict'].includes(this.operation?.status))}
 externalBusy(ignoreOwn=false){
  const w=this.world,shop=root.shopUI,transfer=root.inventoryTransferUI,npc=root.npcUI;
  const others=[root.growthUI,root.skillAllocationUI,root.skillLearningUI,root.questActionUI,root.selfEvasionUI,root.petHealUI,root.ownerPetPositiveUI,root.ownerCleanseUI,root.ownerSnatcherUI,root.fireballUI,root.monsterStunUI,root.ownerWeakenUI,root.ownerBindUI,root.areaStunUI,root.areaHealUI,root.areaDamageUI,root.shopSaleUI,root.petReviveScrollUI,root.petReviveUI,root.petReviveAllUI,root.petSynthesisUI,root.storageUI,root.starterRewardUI,root.petUI,root.gameplay,root.petEquipmentUI,root.petUnequipUI,root.petStatItemUI,root.dyeItemUI,root.returnScrollUI,root.petTargetUI,root.petPositiveUI,root.equipmentEnchantUI,root.synergyUpgradeUI,root.heroRevivalUI];
  // Aggregate shop/transfer locks include this UI once it reserves a request.
  if(!ignoreOwn&&(transfer?.locked?.()||shop?.locked?.()))return true;
  return others.some(ui=>ui?.busy)||!!(root.gameplay?.statItemBusy||transfer?.localBusy?.()||shop?.purchaseLocked?.()||shop?.openFlight||shop?.closeFlight||shop?.intent||shop?.uncertain||shop?.flow?.pending||shop?.flow?.uncertain||npc?.busy||npc?.flow?.pending||npc?.flow?.uncertain||
   ['inventory_operation','shop_operation','pet_operation','skill_operation'].some(k=>!w?.[k]?.prior_session&&['pending','unconfirmed','conflict'].includes(w?.[k]?.status))||this.v.live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length);
 }
 moveRecovery(){
  const {live}=this.v;
  return live.movementUncertain&&!live.movingPost?live.movementRecoveryMessage?.()||'移动结果待核对，请正常退出并重新登录。':'';
 }
 gate(ignoreOwn=false){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||this.boundMap!==w.map||this.boundActor!==p?.entity_id||!integer(p?.entity_id,65535)||!validInventory(w.inventory)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图同步。';
  if(!integer(p.hp,65535)||!integer(p.max_hp,65535)||p.hp===0||p.hp>p.max_hp||p.status===1)return '角色当前无法操作，请等待存活状态同步。';
  if(this.v.live.movingPost)return '正在发送移动，请稍候。';
  const recovery=this.moveRecovery();
  if(recovery)return recovery;
  if(!ignoreOwn&&this.busy||this.externalBusy(ignoreOwn))return '请等待当前操作完成或同步未确认结果。';
  return '';
 }
 profile(i){const p=this.profiles?.[i?.item];return validProfile(p,String(i?.item))?p:null}
 inspect(kind,item){
  const max=kind==='equip'?79:10,p=this.profile(item),inv=this.world?.inventory;
  if(!validItem(item,max)||kind==='unequip'&&item.slot===0||!p)return {reason:'此物品暂无可信的普通装备能力，不能提交。'};
  if(kind==='unequip'){
   if(!p.allowed_slots.includes(item.slot))return {reason:'当前装备槽不在服务器提供的普通候选槽中。'};
   if(!Array.from({length:80},(_,s)=>s).some(s=>!inv?.pocket?.[s]))return {reason:'背包已满，请先腾出一个空格再脱下。'};
   return {reason:'',equipment_slot:item.slot};
  }
  if(!p.can_equip_type)return {reason:'当前角色类型不能穿戴此装备。'};
  const level=this.world?.player?.level;
  if(!integer(level,65535))return {reason:'角色等级尚未完整同步。'};
  if(level<p.required_level)return {reason:`需要 ${p.required_level} 级，当前 ${level} 级。`};
  const slot=p.allowed_slots.find(s=>!inv?.equipment?.[s]);
  if(slot===undefined)return {reason:'候选装备槽已占用，请先单独脱下；不会自动交换。'};
  return {reason:'',equipment_slot:slot};
 }
 stationary(){return !this.v.equipmentStationary||this.v.equipmentStationary()===true}
 choiceValid(c=this.choice){return !!c&&this.current(c)&&equal(c.inventory,this.world?.inventory)&&equal(c.player,this.world?.player)&&equal(c.profiles,this.profiles)}
 choose(kind){
  const value=this.$(kind==='equip'?'source':'worn').value;this.choice=null;
  if(!this.gate()&&/^(?:[0-9]|[1-7][0-9])$/.test(value)){
   const slot=Number(value),item=this.world.inventory[kind==='equip'?'pocket':'equipment'][slot];
   if(object(item)&&item.slot===slot&&(kind==='equip'||slot>=1&&slot<=10))this.choice={...this.context(),kind,item:copy(item),inventory:copy(this.world.inventory),player:copy(this.world.player),profiles:copy(this.profiles)};
  }
  this.note='';this.paint();
 }
 cancel(){this.choice=null;this.note=this.busy?'已关闭选择；已发送的装备操作仍等待服务器结果，不能撤销。':'已取消预览，未发送装备请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){
  return object(op)&&['equip','unequip'].includes(op.kind)&&requestId(op.request_id)&&integer(op.epoch)&&op.epoch===epoch&&integer(op.actor,65535)&&integer(op.pocket_slot,79)&&integer(op.equipment_slot,10)&&op.equipment_slot>0&&validItem(op.item,op.kind==='equip'?79:10)&&op.item.slot===(op.kind==='equip'?op.pocket_slot:op.equipment_slot)&&typeof op.status==='string'&&Object.hasOwn(labels,op.status)&&['pending','assets_confirmed','unconfirmed','conflict'].includes(op.assets_status)&&['inventory_observed','equipment_observed','assets_confirmed','stats_observed'].every(k=>typeof op[k]==='boolean')&&(!op.assets_confirmed||op.inventory_observed&&op.equipment_observed)&&(op.status!=='confirmed'||op.assets_status==='assets_confirmed'&&op.assets_confirmed&&op.stats_observed);
 }
 applyOperation(op){
  if(!this.validOperation(op)||op.actor!==this.boundActor||op.prior_session===true||this.superseded.has(op.request_id))return false;
  const old=this.operation,bound=this.request;
  // Unequip has no client-specified destination: bind its server pocket_slot only once received.
  if(bound&&operationKeys.some(k=>!(bound.kind==='unequip'&&k==='pocket_slot')&&!equal(bound[k],op[k])))return false;
  if(old?.request_id===op.request_id){
   if(old.status!=='pending'||operationKeys.some(k=>!equal(old[k],op[k])))return false;
   if(op.status==='pending'&&['inventory_observed','equipment_observed','assets_confirmed','stats_observed'].some(k=>old[k]&&!op[k]))return false;
  }
  else if(old&&['pending','unconfirmed','conflict'].includes(old.status))return false;
  if(old&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.changes=op.status==='confirmed'&&bound?.request_id===op.request_id&&this.current(bound.context)
   ?compareStats(bound.before,bound.observed):'';
  this.operation=copy(op);this.choice=null;this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  const same=this.boundEpoch===state.epoch;
  this.boundEntry=state.entry_generation;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=this.v.live.generation;this.world=state.world;this.boundMap=this.world?.map;this.boundActor=this.world?.player?.entity_id;this.choice=null;this.note='';
  const cap=state.equipment_capabilities;
  this.profiles=exact(cap,['items'])&&object(cap.items)&&Object.entries(cap.items).every(([k,p])=>validProfile(p,k))?copy(cap.items):{};
  if(!same){this.changes='';this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.previousOperation=null;this.superseded.clear();this.refreshed.clear()}
  const waiting=this.request||(this.operation?.status==='pending'?this.operation:null),history=state.equipment_operations;
  if(waiting&&Array.isArray(history)&&history.length<=256&&history.every(r=>this.validOperation(r)&&r.prior_session!==true)&&new Set(history.map(r=>r.request_id)).size===history.length){const own=history.find(r=>r.request_id===waiting.request_id);if(own)this.applyOperation(own)}
  const op=state.equipment_operation;
  if(op?.prior_session===true){if(op.epoch<this.v.live.epoch&&op.status!=='pending'&&this.validOperation(op,op.epoch))this.previousOperation=copy(op)}else if(op)this.applyOperation(op);
  this.paint();
 }
 async refreshOnce(token){
  const waiting=()=>token.epoch===this.v.live.epoch&&(this.request?.request_id===token.request_id||this.operation?.request_id===token.request_id&&['pending','unconfirmed','conflict'].includes(this.operation.status));
  const key=`${token.epoch}:${token.request_id}`;if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  try{await this.v.live.refresh()}catch{if(waiting()){this.unknown=true;this.note='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint()}}
 }
 canSubmit(c){return this.stationary()&&this.choiceValid(c)}
 async confirm(){
  if(this.confirming)return;
  this.confirming=true;
  let c,check,id;
  try{
   this.paint();if(this.gate()||!this.canSubmit())return;
   c=this.choice;check=this.inspect(c.kind,c.item);if(check.reason)return;
   id=crypto.randomUUID();
   if(!requestId(id)||this.gate()||this.choice!==c||!this.canSubmit(c)){this.paint();return}
  }finally{this.confirming=false}
  const body={epoch:c.epoch,request_id:id,equipment_slot:check.equipment_slot,expected_item:copy(c.item)};
  if(c.kind==='equip')body.pocket_slot=c.item.slot;
  const token={...c,request_id:id};
  // HTTP can finish before the stats event. Keep the preimage until the
  // authoritative terminal, independent of the lifetime of the POST.
  this.request={context:this.context(),before:{stats:c.player.stats},kind:c.kind,request_id:id,epoch:c.epoch,actor:c.actor,equipment_slot:check.equipment_slot,item:copy(c.item)};
  if(c.kind==='equip')this.request.pocket_slot=c.item.slot;
  const previous=this.operation;
  if(previous)this.superseded.add(previous.request_id);
  this.operation=null;this.flight=token;this.choice=null;this.unknown=false;this.note='装备请求发送中，等待服务器确认；发送后不能撤销。';this.paint();let refresh=false;
  if(this.gate(true)||this.flight!==token||this.request?.request_id!==id||this.operation||this.unknown||!this.canSubmit(c)){
   if(this.flight===token){
    this.flight=null;this.request=null;this.operation=previous;
    if(previous)this.superseded.delete(previous.request_id);
    this.note='装备或操作状态已变化，未发送请求。';this.paint();
   }
   return;
  }
  try{
   const result=await this.v.live.post('/api/equipment/'+c.kind,body);
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||this.operation.status==='pending')){
    if(error.serverRejected&&!this.operation){this.superseded.add(id);this.request=null;this.note='网关未提交装备操作：'+error.message}
    else if(!error.serverRejected){this.unknown=true;this.note='装备结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{
   if(this.flight===token){this.flight=null;if(token.epoch===this.v.live.epoch&&this.request?.request_id===id&&!this.current(token))refresh=true;this.paint()}
  }
  if(refresh)await this.refreshOnce(token);
 }
 event(e){
  if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.world||this.boundStream!==this.v.live.generation)return;
  if(e.type==='player_stats'&&e.epoch===this.v.live.epoch&&e.actor_kind===3&&this.request&&this.current(this.request.context)&&Array.isArray(e.stats)&&equal(e.stats,this.world.player.stats)){
   this.request.observed={stats:[...e.stats]};
  }
  let changed=false;if(e.type==='equipment_operation'&&e.epoch===this.v.live.epoch)changed=this.applyOperation(e.operation);
  this.paint();
  if(changed&&['unconfirmed','conflict'].includes(this.operation.status))void this.refreshOnce(this.operation);
 }
 name(item){return root.GAME_CATALOG?.items?.[item]?.name||`物品 ${item}`}
 operationText(){
  const describe=op=>`${op.kind==='equip'?'穿上':'脱下'}「${this.name(op.item.item)}」· 装备槽 ${op.equipment_slot}：${labels[op.status]}`;
  if(this.operation){
   const op=this.operation;
   const progress=op.status==='confirmed'?(op.kind==='unequip'?` 已返还到背包槽 ${op.pocket_slot}。`:'')+this.changes
    :` 背包${op.inventory_observed?'已确认':'待确认'} · 装备${op.equipment_observed?'已确认':'待确认'} · 角色属性${op.stats_observed?'已同步':'待同步'}`;
   return describe(op)+progress+(op.status==='pending'&&op.assets_confirmed?' 装备资产已到齐，仍等待角色状态。':'');
  }
  if(this.request)return '装备操作等待服务器结果；收起面板不会撤销操作。';
  return this.previousOperation?'上次操作记录：'+describe(this.previousOperation)+' 此记录不确认当前操作。':'';
 }
 paintSlots(c,gate){
  const profile=c?.kind==='equip'&&this.profile(c.item);
  const slots=profile?profile.allowed_slots:[];
  const signature=JSON.stringify([this.serial,c?.item,slots,!!gate]);
  if(this.slots.gearRows===signature)return;
  this.slots.gearRows=signature;
  this.slots.replaceChildren(...slots.map(slot=>{
   const worn=c.inventory.equipment[slot],row=element('div','','gear-slot');
   row.append(element('strong',`槽 ${slot} · ${worn?this.name(worn.item):'空'}`,'gear-slot-name'));
   if(worn){
    const reason=this.inspect('unequip',worn).reason;
    if(validItem(worn,10))row.append(element('span',`附加 ${worn.option}/${worn.option_level} · 协同 ${worn.synergy}/${worn.synergy_level}`,'gear-attributes'));
    if(reason)row.append(element('small',reason,'gear-warning'));
    else{
     const preview=button('预览脱下',()=>{
      if(this.gate()||!this.choiceValid(c)||!equal(this.choice?.item,c.item))return;
      this.$('worn').value=String(slot);this.choose('unequip');
      this.$('worn').focus?.();
     });
     preview.disabled=!!gate;
     row.append(preview);
    }
   }
   return row;
  }));
 }
 paint(){
  this.lastRecovery=this.moveRecovery();
  this.lastMoving=!!this.v.live.movingPost;
  this.paintPosition?.();
  this.paintInspection();
  if(this.choice&&!this.choiceValid()){this.choice=null;this.note='装备、背包、角色或能力已变化，请重新选择。'}
  const option=(value,textContent,disabled=false)=>({value,textContent,disabled});
  const update=(node,...rows)=>{
   const signature=JSON.stringify(rows);
   if(node.gearRows===signature)return;
   node.replaceChildren(...rows.map(row=>Object.assign(document.createElement('option'),row)));
   node.gearRows=signature;
  };
  const rows=(kind,max)=>{const result=[];for(let s=kind==='equip'?0:1;s<=max;s++){const i=this.world?.inventory?.[kind==='equip'?'pocket':'equipment']?.[s];if(object(i)){const restriction=this.inspect(kind,i).reason;result.push(option(String(s),`${kind==='equip'?'背包':'装备'}槽 ${s} · ${this.name(i.item)} × ${i.count}`+(restriction?' · '+restriction:'')))}}return result};
  const sources=rows('equip',79),worn=rows('unequip',10),gate=this.gate(),c=this.choice,check=c?this.inspect(c.kind,c.item):null;
  const available=[],other=[];
  for(const row of sources)(this.profile(this.world.inventory.pocket[row.value])?available:other).push(row);
  update(this.$('source'),option('',`背包装备 ${available.length} 件 · 选择查看条件…`),...available,...other);this.$('source').value=c?.kind==='equip'?String(c.item.slot):'';this.$('source').disabled=!!gate||!sources.length;
  update(this.$('worn'),option('','请选择已穿装备…'),...worn);this.$('worn').value=c?.kind==='unequip'?String(c.item.slot):'';this.$('worn').disabled=!!gate||!worn.length;
  if(this.bagPreview){
   const pick=this.selected();
   this.bagPreview.hidden=!pick;
   this.bagPreview.disabled=!pick||!!pick.owner.gate()||pick.owner!==this&&!!pick.owner.sourceReason(pick.item);
   this.bagPreview.expected=pick?copy(pick.item):null;
   if(pick)this.bagPreview.textContent=`预览「${this.name(pick.item.item)}」`;
  }
  const p=c&&this.profile(c.item),level=this.world?.player?.level;
  const requirements=p?`穿戴条件 · ${p.required_level} 级（当前 ${integer(level,65535)?level+' 级':'待同步'}） · 角色类型${p.can_equip_type?'符合':'不符'} · 装备槽 ${p.allowed_slots.join('、')}`:'';
  const preview=c?`${c.kind==='equip'?'穿上':'脱下'}「${this.name(c.item.item)}」：${check.reason||(c.kind==='equip'?`背包槽 ${c.item.slot} → 装备槽 ${check.equipment_slot}。不会自动交换。`:`装备槽 ${c.item.slot} → 由服务器选择首个空背包格。`)} 附加 ${c.item.option}/${c.item.option_level}，协同 ${c.item.synergy}/${c.item.synergy_level}；属性以服务器同步为准。`:'选择一件背包装备或已穿装备，查看限制并确认单次操作。';
  const position=c&&!this.stationary()&&!this.lastRecovery?'当前位置尚未确认。'+positionHint:'';
  const text=[preview,requirements,position].filter(Boolean).join('\n');
  if(this.$('preview').textContent!==text)this.$('preview').textContent=text;
  this.paintSlots(c,gate);
  const label=c?(c.kind==='equip'?'确认角色穿上1件':'确认角色脱下1件'):'确认角色穿脱';
  if(this.$('confirm').textContent!==label)this.$('confirm').textContent=label;
  this.$('confirm').disabled=!!gate||!c||!!position||!!check?.reason;this.$('cancel').disabled=!c;
  const receipt=this.operationText();
  const status=[receipt,this.note,gate].filter(Boolean).join(' ');
  // A lock changing elsewhere must not replay a historical receipt.
  const feedback=[this.operation||this.request?receipt:'',this.note].filter(Boolean).join(' ');
  if(this.fieldFeedback!==feedback){
   this.fieldFeedback=feedback;
   if(feedback)root.Experience?.equipmentFeedback?.(feedback);
  }
  if(this.$('status').textContent!==status)this.$('status').textContent=status;
 }
}
// A local idle animation does not settle the last reported movement segment.
EquipmentUI.stationary=m=>!!m&&m.position_valid===true&&!m.position_requires_resync&&
 Array.isArray(m.cell)&&Array.isArray(m.target)&&m.cell.length===2&&m.target.length===2&&
 m.cell.every((v,i)=>integer(v,255)&&v===m.target[i]);
EquipmentUI.compareStats=compareStats;
EquipmentUI.mountHistory=mountHistory;
root.EquipmentUI=EquipmentUI;
})(window);
