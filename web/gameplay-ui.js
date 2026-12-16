/* UI projections of server packets. No local combat or inventory outcomes. */
'use strict';
class GameplayUI {
 constructor(view,ctx){
  this.v=view;this.ctx=ctx;this.selected=null;this.selectedDrop=null;this.generation=0;this.busy=false;this.hits=[];this.attacks=new Map();this.log=[];this.fighting=new Set();this.observedActors=new Set();this.world=null;this.inventorySelection=null;this.inventoryDestination=null;
  this.attackFlight=null;this.attackStorageAvailable=true;this.attackUncertain=this.readAttackPending();this.stopSerial=0;
  this.localPickupRequest=null;
  this.dropHint=null;this.ownerHitDue=null;
  this.forestSuspended=false;this.forestGeneration=0;this.forestLayer=window.ForestAttachedEffect?new window.ForestAttachedEffect(window.LRMM_FOREST_ATTACHED_EFFECT):null;
  this.installConsumableDelayLifecycle();
  this.actorAssets={...GAMEPLAY_ASSETS,...window.NPC_ASSETS};
  this.markedNpcAssets=window.NpcMarkedRenderer?.assets||{};
  this.createActorImages();
  this.icons=new Image();this.icons.src='gameplay/items.png';
  this.petIconNodes=[];this.selectedPet=null;
  this.skillPanel=window.SkillPanel?new window.SkillPanel({onSelectionChange:()=>this.paint(),onCast:()=>this.selfHeal(),onClose:()=>{window.skillAllocationUI?.cancel();window.selfEvasionUI?.cancel();window.petHealUI?.cancel();window.ownerCleanseUI?.cancel();window.ownerSnatcherUI?.cancel();window.fireballUI?.cancel();window.monsterStunUI?.cancel();window.areaStunUI?.cancel();window.areaHealUI?.cancel();window.areaDamageUI?.cancel()}}):null;
  if(window.CoreIconRenderer&&window.LRMM_CORE_ICONS){
   const renderer=this.coreIcons=new window.CoreIconRenderer(window.LRMM_CORE_ICONS,'core-icons/');
   renderer.load({isCurrent:()=>this.coreIcons===renderer}).then(()=>{this.petSignature=null;this.paint()});
  }
  document.getElementById('battle-attack').onclick=()=>this.run(()=>this.attack());
  for(const id of ['owner-attack','pets-attack'])document.getElementById(id).onchange=()=>{this.generation++;this.note('参战选择已更新；尚未发送的攻击已取消。已发送的攻击请用“停止攻击”结束。');this.paint()};
  document.getElementById('battle-stop').onclick=()=>this.stopAttack();
  document.getElementById('drop-pickup').onclick=()=>this.run(()=>this.pickup());
  const nearest=document.getElementById('battle-nearest');
  const aggressor=document.getElementById('battle-aggressor');
  if(aggressor){
   let press=null;
   aggressor.onpointerdown=()=>{press=this.recentAttacker()};
   aggressor.onpointercancel=()=>{press=null};
   aggressor.onclick=e=>{
    const m=this.recentAttacker(),down=press;press=null;
    if(!m||aggressor.disabled||e.detail>1||e.detail===1&&down!==m)return;
    this.generation++;this.chooseMonster(m.key);
    this.note('已选中刚才攻击主人的'+this.name(m.resource)+'，请核对目标。');this.paint();
   };
  }
  if(nearest)nearest.onclick=()=>{
   if(nearest.disabled)return;
   const m=this.nearestMonster();if(!m)return;
   this.generation++;this.chooseMonster(m.key);
   this.note('已选中附近的'+this.name(m.resource)+'，请核对目标。');this.paint();
  };
  document.getElementById('monster-list').onchange=e=>{this.generation++;this.chooseMonster(e.target.value||null);this.paint()};
  document.getElementById('drop-list').onchange=e=>this.selectDrop(e.target.value);
  document.getElementById('drop-cancel').onclick=()=>{
   if(!this.selectedDrop&&this.dropHint?.bound){
    this.dropHint=null;window.battleHUD?.paint();return;
   }
   this.dropHint=null;this.generation++;this.selectedDrop=null;this.selectedDropSnapshot=null;this.note(['pending','conflict','unconfirmed'].includes(this.world?.inventory_operation?.status)?'已离开选择；已发送的请求仍等待服务器确认，不能撤销。':'已取消选择与自动接近；未发送新的拾取请求。');this.paint()};
  document.getElementById('inventory-use-hp').onclick=()=>this.run(()=>this.useStat());
  document.getElementById('inventory-move').onclick=()=>this.confirmInventoryMove();
  document.getElementById('inventory-cancel').onclick=()=>{this.cancelInventoryPreview();this.inventoryNote('已取消选择；未发送移动请求。');this.paint()};
  document.getElementById('bag-grid').onclick=e=>{const cell=e.target.closest('[data-slot]');if(cell)this.selectInventory(Number(cell.dataset.slot))};
  this.paint();
 }
 name(resource){return GAME_CATALOG.monsters[resource]?.name||`外观 ${resource}`}
 itemName(d){return d.kind===1?`${this.name(d.resource)}核心`:GAME_CATALOG.items[d.item]?.name||`物品 ${d.item}`}
 dropExpected(d){return {id:d.id,kind:d.kind,...(d.kind===0?{item:d.item,count:d.count}:{resource:d.resource,variant:d.variant}),cell:[...d.cell],generation:d.generation}}
 chooseMonster(key){
  this.selected=key;
  const e=this.world?.entities[key];
  this.selectedIdentity=e?{key,resource:e.resource,entry:e.entry_generation}:null;
 }
 // Display distance only. Server position and cast checks stay independent.
 displayDistance(m){
  const from=this.v.sim?.player?.cell,to=m?.target??m?.cell;
  if(!Array.isArray(to)||to.length!==2||![from?.x,from?.y,...to].every(n=>Number.isInteger(n)&&n>=0&&n<=255))return null;
  return Math.max(Math.abs(from.x-to[0]),Math.abs(from.y-to[1]));
 }
 recentAttacker(){
  const a=this.incoming,w=this.world,m=w?.entities?.[a?.key];
  if(!a||!m||!this.v.live.ready||w.player?.status===1||!(w.player?.hp>0)||w.combat?.target||
     this.fighting.size||this.attackFlight||this.attackUncertain||this.busy||performance.now()>=a.until)return null;
  return m.kind===4&&m.key===a.key&&m.key==='4:'+m.id&&m.resource===a.resource&&
   Number.isSafeInteger(a.entry)&&a.entry>0&&m.entry_generation===a.entry&&m.status!==1&&m.hp>0?m:null;
 }
 nearestMonster(){
  if(!this.v.live.ready||!this.world||this.world.combat?.target||this.fighting.size||this.attackFlight||this.attackUncertain||this.busy)return null;
  let best=null,distance=Infinity;
  for(const m of Object.values(this.world.entities||{})){
   if(m.kind!==4||m.key!=='4:'+m.id||!(m.hp>0)||m.status===1||!Number.isSafeInteger(m.entry_generation)||m.entry_generation<1)continue;
   const d=this.displayDistance(m);
   if(d!==null&&(d<distance||d===distance&&m.id<best.id)){best=m;distance=d}
  }
  return best;
 }
 attackBlock(){
  const active=this.world?.combat?.target;
  if(active&&(this.targetReplaced||active!==this.selected))return '请先停止原目标的攻击，再换怪。';
  return '';
 }
 // A recovery hint is not a selection or an inventory operation. Keep no
 // source generation, actor id, world reference or request payload across entry.
 makeDropHint(d){
  const {epoch,generation,entryGeneration}=this.v.live,{map,player}=this.world;
  const uint=(n,max)=>Number.isInteger(n)&&n>=0&&n<=max;
  if(!Number.isSafeInteger(epoch)||epoch<1||!Number.isSafeInteger(generation)||generation<0||
     !Number.isSafeInteger(entryGeneration)||entryGeneration<1||typeof map!=='string'||!map||
     typeof player.name!=='string'||!player.name||!uint(player.type,3)||
     !uint(d.id,255)||!Array.isArray(d.cell)||d.cell.length!==2||!d.cell.every(n=>uint(n,255)))return null;
  const core=d.kind===1,resource=core?d.resource:d.item,detail=core?d.variant:d.count;
  if(!uint(resource,65535)||resource===0||!uint(detail,core?1:65535)||(!core&&!detail))return null;
  return {epoch,stream:generation,entry:entryGeneration,map,name:player.name,type:player.type,
   id:d.id,kind:d.kind,resource,detail,x:d.cell[0],y:d.cell[1],until:performance.now()+30000};
 }
 bindDropHint(world){
  const h=this.dropHint,live=this.v.live;
  if(!h)return;
  if(!world||h.bound||performance.now()>=h.until||live.generation!==h.stream||live.epoch!==h.epoch+1||
     !Number.isSafeInteger(live.entryGeneration)||live.entryGeneration<=h.entry||
     world.map!==h.map||world.player?.name!==h.name||world.player.type!==h.type){
   this.dropHint=null;return;
  }
  h.bound=world;h.entry=live.entryGeneration;h.until=performance.now()+15000;
 }
 dropHintState(){
  const h=this.dropHint,live=this.v.live,w=this.world;
  if(!h?.bound||!live.ready)return null;
  if(h.bound!==w||live.generation!==h.stream||live.epoch!==h.epoch+1||live.entryGeneration!==h.entry||
     w.map!==h.map||w.player.name!==h.name||w.player.type!==h.type){
   this.dropHint=null;return null;
  }
  const now=performance.now(),d=w.drops[h.id],core=h.kind===1;
  const label=(core?this.name(h.resource)+'核心':this.itemName({item:h.resource})+' ×'+h.detail)+' ('+h.x+','+h.y+')';
  // A missing, replaced or removed observation cannot be resurrected. Even
  // an identical replacement must be selected afresh in the ordinary list.
  if(now>=h.until||(h.observed&&d!==h.observed)||d&&(
     d.id!==h.id||d.kind!==h.kind||!Number.isSafeInteger(d.generation)||d.generation<1||
     !Array.isArray(d.cell)||d.cell.length!==2||d.cell[0]!==h.x||d.cell[1]!==h.y||
     (core?d.resource!==h.resource||d.variant!==h.detail:d.item!==h.resource||d.count!==h.detail)||
     h.observed&&d.generation!==h.currentGeneration))h.expired=true;
  if(h.expired){
   h.hideAt??=now+5000;
   if(now>=h.hideAt){this.dropHint=null;return null}
   return h.accepted?{text:'地面提示已过期，请查看当前列表。',next:h.hideAt}:null;
  }
  if(d){h.observed=d;h.currentGeneration=d.generation}
  if(!h.accepted)return null;
  if(!d)return {text:'等待地面同步 · '+label+'。尚未请求拾取。',next:h.until};
  const blocked=document.getElementById('drop-list').disabled||this.busy||live.movementUncertain||live.pending?.size||live.movingPost||
   live.motion?.get(0)?.position_requires_resync||
   w.inventory_operation?.status==='unknown'||w.inventory_operation?.recovery_required||
   (core?this.coreBlocked():this.ordinaryPickupBlocked());
  return {text:'同位置出现匹配记录 · '+label,next:h.until,candidate:blocked?null:d};
 }
 reselectDrop(candidate,pickup=false){
  const state=this.dropHintState();
  if(!candidate||state?.candidate!==candidate||this.selectedDrop!==null)return false;
  this.selectDrop(String(candidate.id));
  if(pickup){
   const button=document.getElementById('drop-pickup');
   if(button.disabled||this.world?.drops[candidate.id]!==candidate||this.pickupLock())return false;
   button.click();return true;
  }
  this.note('已重新选择当前掉落，请核对后再点“靠近并拾取”。');
  return true;
 }
 pickupLock(){
  const w=this.world;
  return this.attackFlight||this.statItemBusy||Object.keys(w?.pickup_pending||{}).length||
   ['inventory_operation','shop_operation','pet_operation','skill_operation'].some(k=>{
    const op=w?.[k];return op&&!op.prior_session&&(op.recovery_required||['pending','unknown','unconfirmed','conflict'].includes(op.status));
   });
 }
 // Only an accepted request on this live page can be the predecessor of a
 // clicked attack. A recovered operation or a matching drop id is insufficient.
 pickupProgress(local){
  const w=this.world,op=w?.inventory_operation,live=this.v.live;
  if(!local?.accepted||this.localPickupRequest!==local||local.world!==w||local.epoch!==live.epoch||
     local.stream!==live.generation||local.entry!==live.entryGeneration||local.owner!==w.player.entity_id||
     !op||op.kind!==local.kind||op.request_id!==local.request_id||op.prior_session||op.recovery_required||
     op.epoch!==undefined&&op.epoch!==local.epoch||!Array.isArray(op.drop?.cell)||
     JSON.stringify(this.dropExpected(op.drop))!==local.drop)return null;
  return op.status;
 }
 selectDrop(id){
  this.dropHint=null;this.generation++;this.selectedDrop=id||null;
  const d=this.world?.drops[this.selectedDrop],live=this.v.live;
  this.selectedDropSnapshot=d&&[0,1].includes(d.kind)?this.dropExpected(d):null;
  this.selectedDropContext={world:this.world,epoch:live.epoch,stream:live.generation,entry:live.entryGeneration,
   map:this.world?.map,owner:this.world?.player.entity_id};
  this.paint();
 }
 pickupBlocked(core){
  if(this.attackUncertain)return this.attackRecoveryMessage();
  const w=this.world,p=w?.player;
  if(!Number.isInteger(p?.hp)||p.hp<=0||p.status===1)return '角色未处于可拾取的存活状态';
  if(w.combat?.target||this.fighting.size)return '请先停止战斗，再拾取'+(core?'核心':'物品');
  if(this.pickupLock()||window.npcUI?.flow?.pending||window.npcUI?.flow?.uncertain||
     core&&['pending','conflict','unconfirmed'].includes(w.inventory_operation?.status))return '请等待当前操作结束或重新同步';
  if(core){
   if(w.pets_snapshot_complete!==true)return '宠物口袋尚未完整同步';
   if(Object.values(w.pets||{}).filter(p=>p.storage===1).length>=20)return '宠物口袋已满（20/20）';
  }else if(Object.keys(w.inventory?.pocket||{}).length>=80)return '背包已满，请先回城出售或整理出空槽，再拾取物品。';
  return '';
 }
 ordinaryPickupBlocked(){return this.pickupBlocked(false)}
 coreBlocked(){return this.pickupBlocked(true)}
 async post(path,data){if(this.attackUncertain)throw Error(this.attackRecoveryMessage());if(this.statItemBusy&&!(path==='/api/inventory/use-stat'&&data?.request_id===this.statItemFlight.request_id))throw Error('请同步当前用药结果；不会重复提交');if(!this.v.live.ready)throw Error('连接未就绪');if((window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||(window.petHealUI?.busy||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))||(window.petStatItemUI?.busy||(window.dyeItemUI?.busy||window.equipmentEnchantUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy))throw Error('请先结束当前角色或技能操作');if((window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy))throw Error('请等待装备结果同步');if(window.shopSaleUI?.busy)throw Error('请等待出售结果同步');if(window.storageUI?.busy||window.starterRewardUI?.busy)throw Error('请先取消奖励预览或等待奖励状态同步');if(path==='/api/inventory/use-stat'&&data?.request_id===this.statItemFlight?.request_id)this.statItemFlight.mayHaveSent=true;if(path==='/api/attack'||path==='/api/stop')return this.postAttack(data,path);return this.v.live.post(path,{...data,epoch:this.v.live.epoch})}
 async run(fn){if(this.busy)return;const world=this.world,epoch=this.v.live.epoch,stream=this.v.live.generation,valid=()=>this.world===world&&this.v.live.epoch===epoch&&this.v.live.generation===stream;this.busy=true;this.paint();try{await fn()}catch(e){if(valid())this.note(e.message)}finally{if(valid()){this.busy=false;this.paint()}}}
 note(s){document.getElementById('battle-status').textContent=s}
 pickupReceiptMessage(operation,message){
  const local=this.localPickupRequest;
  if(local&&local.request_id===operation.request_id&&local.epoch===this.v.live.epoch&&local.world===this.world&&(operation.epoch===undefined||operation.epoch===local.epoch))return message;
  const core=operation.kind==='pickup_core',label=core?'核心':'普通',asset=core?'宠物口袋':'背包';
  const status={pending:'等待确认',confirmed:'已确认',rejected:'已拒绝',conflict:'结果冲突',unconfirmed:'确认不完整'}[operation.status]||'结果待核对';
  return `恢复的${label}拾取记录：${status}；${operation.recovery_required?'收到后续矛盾消息，':''}请核对当前${asset}。本页未发起新的拾取，不会自动重发。`;
 }
 attackRecoveryMessage(){return '普通攻击结果待核对，同会话同步不会解除；请正常退出并重新登录。'+(this.attackStorageAvailable?'':'当前页面无法保存待核对标记，刷新前请先正常退出。')}
 readAttackPending(){
  try{
   if(!window.sessionStorage)throw Error('storage unavailable');
   const raw=window.sessionStorage.getItem('lrmm.attack-pending.1707.v1');
   if(raw!==null&&/^[1-9][0-9]*$/.test(raw)&&Number.isSafeInteger(Number(raw)))return {epoch:Number(raw)};
  }catch(_){this.attackStorageAvailable=false}
  return null;
 }
 writeAttackPending(epoch){
  try{if(!window.sessionStorage)throw Error('storage unavailable');window.sessionStorage.setItem('lrmm.attack-pending.1707.v1',String(epoch))}
  catch(_){this.attackStorageAvailable=false}
 }
 clearAttackPending(epoch){
  try{if(!window.sessionStorage)throw Error('storage unavailable');if(window.sessionStorage.getItem('lrmm.attack-pending.1707.v1')===String(epoch))window.sessionStorage.removeItem('lrmm.attack-pending.1707.v1')}
  catch(_){this.attackStorageAvailable=false}
 }
 async postAttack(data,path='/api/attack'){
  const epoch=this.v.live.epoch;
  this.writeAttackPending(epoch);
  if(this.attackFlight)this.attackFlight.mayHaveSent=true;
  this.note((path==='/api/stop'?'停止请求处理中。':'普通攻击请求处理中。')+(this.attackStorageAvailable?'':'当前页面无法保存待核对标记，刷新前请先正常退出。'));
  try{
   const result=await this.v.live.post(path,{...data,epoch});
   if(result?.sent!==true)throw Error('普通攻击回执不完整');
   if(!this.attackUncertain)this.clearAttackPending(epoch);return result;
  }catch(error){if(error.serverRejected)this.clearAttackPending(epoch);throw error}
 }
 // Keep the existing images[key] renderer interface. Reading metadata and
 // enumerating keys must not download every monster and NPC in the world.
 createActorImages(){
  const cache=this.actorImages=new Map();
  this.images=Object.create(null);
  for(const [key,pack] of Object.entries(this.actorAssets)){
   Object.defineProperty(this.images,key,{enumerable:true,get(){
    if(!cache.has(pack.atlas)){
     const image=new Image();
     image.src=pack.atlas;
     cache.set(pack.atlas,image);
    }
    return cache.get(pack.atlas);
   }});
  }
 }
 syncAttack(world){
  this.combatEntries=new Map(Object.values(world?.entities||{}).filter(m=>m.kind===4).map(m=>[m.key,m.entry_generation]));
  this.lastCombatEvent=0;
  const flight=this.attackFlight;
  // Even a settled fetch can precede a delayed gateway write. Only a different
  // authoritative epoch retires an unknown request; same-epoch reads cannot.
  if(flight?.mayHaveSent&&!flight.settled)this.attackUncertain={epoch:flight.epoch,stream:flight.stream,target:flight.target,flight};
  this.attackFlight=null;
  if(world&&this.attackUncertain&&this.attackUncertain.epoch!==this.v.live.epoch){this.clearAttackPending(this.attackUncertain.epoch);this.attackUncertain=null}
 }
 sync(world){
  this.incoming=null;
  if(!world||this.world?.map!==world.map)this.actorImages?.clear();
  this.bindDropHint(world);this.ownerHitDue=null;this.selectedDropContext=null;this.sceneSelection=null;
  this.lastCounterattack=null;this.petSignature=null;this.selectedIdentity=null;this.activeIdentity=null;this.targetReplaced=false;this.localPickupRequest=null;this.syncAttack(world);this.forestSuspended=false;this.forestGeneration++;this.forestLayer?.clear();this.resetConsumableDelay();this.selectedPet=null;this.inventorySelection=null;this.inventoryDestination=null;this.generation++;this.world=world;this.receiveConsumableDelay(world?.consumable_delay_state);this.selected=null;this.selectedDrop=null;this.selectedDropSnapshot=null;this.busy=false;this.attacks.clear();this.fighting.clear();this.observedActors?.clear();this.hits=[];this.log=[];this.paint();this.note(world?'角色已入图。附近怪物和地面物品可能稍后出现，请重新选择成员与目标。':'角色、背包和宠物状态待同步；请查看连接提示。');this.inventoryNote(world?'背包已从服务器同步。点击物品，再选择一个空槽。':'背包等待同步，数量尚未确认；不会重发操作。');const history=world?.inventory_previous,previous=history?.operation;if(history?.prior_session===true&&Number.isSafeInteger(history.original_epoch)&&history.original_epoch<this.v.live.epoch&&previous?.kind==='pickup_item'){const status={pending:'等待确认',confirmed:'已确认',rejected:'已拒绝',conflict:'结果冲突',unconfirmed:'确认不完整'}[previous.status]||'结果待核对';const message=`上次普通拾取记录：${status}，${previous.recovery_required?'后续消息与原结果矛盾，请核对恢复后的背包；':''}仅供核对；新快照不会补记旧请求成功。`;this.note(message);this.inventoryNote(message)}if(history?.prior_session===true&&Number.isSafeInteger(history.original_epoch)&&history.original_epoch<this.v.live.epoch&&previous?.kind==='use_stat'){this.inventoryNote(`上次${previous.stat==='mp'?'MP':'HP'}物品使用未完整确认；当前背包和属性已重新同步，请核对后重新选择，不会自动重发。`)}if(['pickup_item','pickup_core'].includes(world?.inventory_operation?.kind)&&!world.inventory_operation.prior_session)this.event({type:'inventory_operation',epoch:this.v.live.epoch,operation:world.inventory_operation});if(this.attackUncertain)this.note(this.attackRecoveryMessage())}
 clear(){this.sync(null);this.note('连接变化，已清除旧目标与操作；等待入图。')}
 event(e){
  if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.type==='phase'){
   if(e.phase!=='online'){
    const h=this.dropHint,{epoch,generation}=this.v.live;
    this.clear();
    if(h&&!h.bound&&generation===h.stream&&performance.now()<h.until&&(
       epoch===h.epoch&&e.phase==='reconnecting'||
       epoch===h.epoch+1&&['login','characters','entering'].includes(e.phase)))this.dropHint=h;
   }
   return;
  }
  const w=this.world;if(!w)return;
  if(e.type==='skill_broadcast'||e.type==='skill_area_broadcast'){
   const area=e.type==='skill_area_broadcast';
   if(area){
    const heal=e.skill===12&&[1,2].includes(e.level)&&[0,1,2,3].includes(e.target_kind)&&e.target_id===e.source_id;
    const attack=e.target_kind===4&&(e.skill===11&&e.level===1||e.skill===13&&[1,2].includes(e.level));
    if(e.source_kind!==3||e.raw_result!==1||!(heal||attack))return;
   }
   // Observation only. A broadcast is neither a local cast nor a damage receipt.
   if(!this.v.live.ready||e.epoch!==this.v.live.epoch||!Number.isSafeInteger(e.id)||e.id<=this.lastCombatEvent||
      !Number.isSafeInteger(e.entry_generation)||e.entry_generation!==this.v.live.entryGeneration||
      e.source_id===w.player.entity_id||!Number.isInteger(e.skill)||!Number.isInteger(e.level))return;
   for(const role of ['source','target']){
    const key=e[role],generation=e[role+'_entry_generation'],actor=w.entities[key];
    if(key!==e[role+'_kind']+':'+e[role+'_id']||!Number.isSafeInteger(generation)||generation<1||
       actor?.entry_generation!==generation||actor.kind!==e[role+'_kind']||actor.id!==e[role+'_id']||
       actor.kind<3&&!this.remotePetOwner(actor))return;
   }
   this.lastCombatEvent=e.id;
   const label=window.SkillCatalog?.entries?.[e.skill]?.name||'技能 #'+e.skill;
   window.remotePresence?.showSkill?.(e,label);
   const source=this.combatLabel(e.source,false),target=this.combatLabel(e.target,false);
   this.log.push(area?source+' · '+label+'（旁观，施法中心为'+target+'）':source+' → '+target+' · '+label+'（旁观）');
   this.log=this.log.slice(-8);this.paint();return;
  }
  if(['attack_requested','attack_stopped','combat'].includes(e.type)&&Number.isSafeInteger(e.id)){
   if(e.id<=this.lastCombatEvent)return;
   this.lastCombatEvent=e.id;
  }
  if(e.type==='consumable_delay_state'){
   if(e.epoch!==this.v.live.epoch)return;
   if(this.receiveConsumableDelay(e.state))w.consumable_delay_state=structuredClone(this.consumableDelay.state);
   this.paint();return;
  }
  if(e.type==='skill_operation'){const old=w.skill_operation;if(old?.request_id===e.operation.request_id&&old.status!=='pending'&&e.operation.status==='pending')return;w.skill_operation={...e.operation}}
  if(e.type==='skill_effects'){
   const state=e.state,u8=v=>Number.isInteger(v)&&v>=0&&v<=255;
   if(e.epoch!==this.v.live.epoch||!state||state.epoch!==e.epoch||state.kind!==3||state.entity!==w.player.entity_id||typeof state.complete!=='boolean'||!Array.isArray(state.effects)||state.effects.length>256||state.effects.some(r=>!r||!u8(r.skill)||!u8(r.effect))||!Array.isArray(state.known_absent)||!state.known_absent.every(u8)||new Set([...state.effects.map(r=>r.effect),...state.known_absent]).size!==state.effects.length+state.known_absent.length)return;
   w.skill_effects=structuredClone(state);w.player.effects=state.effects.map(r=>({kind:r.skill,slot:r.effect}));
  }
  if(e.type==='gold'){if(e.epoch!==this.v.live.epoch||!Number.isInteger(e.gold)||e.gold<0||e.gold>0xffffffff)return;w.player.gold=e.gold}
  if(e.type==='quests_state'){
   if(e.epoch!==this.v.live.epoch||typeof e.complete!=='boolean'||!e.quests||typeof e.quests!=='object'||Array.isArray(e.quests))return;
   const rows=Object.entries(e.quests);
   if(rows.some(([id,state])=>!/^(0|[1-9][0-9]{0,4})$/.test(id)||Number(id)>65535||!Number.isInteger(state)||state<0||state>255))return;
   w.quests=Object.fromEntries(rows);w.quests_snapshot_complete=e.complete;
  }
  if(e.type==='nickname'){
   if(e.epoch!==this.v.live.epoch||!Number.isInteger(e.nickname)||e.nickname<0||e.nickname>65535)return;
   w.player.nickname=e.nickname;
  }
  if(e.type==='skills_state'){w.skills=e.skills.map(row=>({...row}));w.skill_points=e.skill_points;w.skills_snapshot_complete=e.complete===true}
  // Modern active rows are replaced atomically by owner_pets. Legacy
  // unversioned packets cannot overwrite a reused slot in that roster.
  const ownerRoster=Number.isSafeInteger(this.v?.live?.ownerRevision);
  if(ownerRoster&&(e.type==='pet'||e.type==='vitals'&&e.actor_kind<3||
     e.type==='entity_state'&&[0,1,2].some(slot=>e.key===slot+':'+w.player.entity_id)))return;
  if(e.type==='pet')w.pets[`${e.pet.storage}:${e.pet.slot}`]=e.pet;
  if(e.type==='owner_pets'){
   if(!this.v.live.ready||e.epoch!==this.v.live.epoch||!Number.isSafeInteger(e.revision)||e.revision<1||e.revision<=(w.pet_roster_revision??0))return;
   for(const removed of e.actors_removed){
    const active=removed.slot-1,key=`${active}:${w.player.entity_id}`;
    this.fighting.delete(active);this.observedActors?.delete(active);this.clearCombatVisuals(key);
   }
   const selected=w.pets[this.selectedPet],next=e.pets[this.selectedPet];
   if(selected&&(!next||next.generation!==selected.generation))this.selectedPet=null;
   w.pets=structuredClone(e.pets);w.pet_roster_revision=e.revision;
   this.petDetail();
  }
  if(e.type==='pet_notice')this.note('服务器返回宠物提示；状态以同步的宠物栏为准。');
  if(e.type==='pet_snapshot')w.pets_snapshot_complete=e.complete===true;
  if(e.type==='equipment_delta'){
   let equipment=null;
   if(e.scope==='own'&&e.actor===w.player.entity_id){equipment=w.inventory.equipment;w.player.appearance=e.appearance}
   else if(e.scope==='remote'&&e.key===`3:${e.actor}`){const actor=w.entities[e.key];if(actor?.kind===3){equipment=actor.equipment_observed||(actor.equipment_observed={});actor.appearance=e.appearance}}
   if(equipment){if(e.item===null)delete equipment[e.slot];else equipment[e.slot]={...e.item}}
  }
  if(e.type==='player_stats'&&e.actor_kind===3){w.player.stats=[...e.stats];Object.assign(w.player,{free_points:e.free_points,budget:e.budget,hp:e.hp,max_hp:e.max_hp})}
  if(e.type==='player_growth'&&e.actor_kind===3){
   const previous={experience:w.player.experience,level:w.player.level};
   const u16=v=>Number.isInteger(v)&&v>=0&&v<=65535,u64=v=>typeof v==='string'&&/^(0|[1-9][0-9]{0,19})$/.test(v)&&(v.length<20||v<='18446744073709551615');
   if(e.epoch!==this.v.live.epoch)return;
   if(Object.hasOwn(e,'experience')){if(!u64(e.experience)||Object.hasOwn(e,'stats'))return;w.player.experience=e.experience}
   else{if(!u16(e.level)||!u16(e.free_points)||!u64(e.base_experience)||!u64(e.next_experience)||!Array.isArray(e.stats)||e.stats.length!==14||!e.stats.every(u16))return;Object.assign(w.player,{level:e.level,free_points:e.free_points,base_experience:e.base_experience,next_experience:e.next_experience,stats:[...e.stats],hp:e.stats[10],max_hp:e.stats[12]})}
   window.Experience?.growth(previous,w.player);
  }
  if(e.type==='inventory')w.inventory=e.inventory;
  if(e.type==='inventory_delta'){if(e.item)w.inventory.pocket[e.slot]=e.item;else delete w.inventory.pocket[e.slot];this.note(`服务器确认背包槽位 ${e.slot}：${e.item?this.itemName(e.item)+' × '+e.item.count:'已清空'}`)}
  if(e.type==='inventory_operation'){if(['pickup_item','pickup_core'].includes(e.operation.kind)&&(e.operation.prior_session||(e.operation.epoch!==undefined&&e.operation.epoch!==this.v.live.epoch)))return;if(w.inventory_operation?.request_id===e.operation.request_id&&w.inventory_operation.status!=='pending'&&e.operation.status==='pending')return;w.inventory_operation=e.operation;const messages={pending:'已发送移动请求，等待服务器确认两个槽位。',confirmed:'服务器已确认整堆移动。',rejected:'服务器返回的背包未改变，移动未完成。',conflict:'背包结果与请求不一致，正在重新同步；不会自动重发。',unconfirmed:'未收到完整确认，正在重新同步；不会自动重发。'};if(e.operation.kind==='synergy_upgrade_item'){messages.pending='共鸣升级已提交，等待服务器结果与两槽物品确认。';messages.confirmed=e.operation.observed?.result?.result===2?'服务器已确认消耗1件材料，共鸣降低一级。':'服务器已确认消耗1件材料，共鸣提升一级。';messages.rejected='服务器拒绝此次共鸣升级，未确认材料或装备变化。'}if(e.operation.kind==='enchant_item'){messages.pending='附加属性已提交，等待服务器确认材料、目标与结果。';messages.confirmed=e.operation.observed?.result?.result===4?'服务器已确认升级失败，材料消耗，附加属性已清除，装备保留。':e.operation.observed?.result?.result===1&&e.operation.material?.item===319?'服务器已确认消耗 1 件材料并升级装备附加属性。':e.operation.observed?.result?.result===2?'服务器已确认随机附加失败，材料消耗，装备保持。':e.operation.observed?.result?.result===3?'服务器已确认随机附加失败，材料消耗，装备销毁。':'服务器已确认消耗 1 件材料并添加装备附加属性。';messages.rejected='服务器拒绝此次附加属性操作。'}if(e.operation.kind==='use_dye'){messages.pending='染色已提交，等待服务器发色与物品消耗确认。';messages.confirmed='服务器已确认染色并消耗 1 件。';messages.rejected='此次染色未完成，请核对当前背包和发色。'}if(e.operation.kind==='transfer'){messages.pending='已发送数量转移，等待服务器确认两个槽位。';messages.confirmed=e.operation.mode==='swap'?'服务器已确认物品交换，两个槽位已同步。':'服务器已确认拆分或合并，两个槽位数量已同步。';messages.rejected='服务器返回的数量未改变，转移未完成。'}if(e.operation.kind==='use_hp'){messages.pending='已发送药水请求，等待服务器同步生命值与数量。';messages.confirmed='服务器已确认消耗1瓶HP药水，生命值已同步。'}if(e.operation.kind==='use_stat'){const stat=e.operation.stat==='mp'?'MP':'HP';messages.pending=`已发送使用请求，等待服务器同步${stat}与数量。`;messages.confirmed=`服务器已确认消耗1件，${stat}已同步。`}if(e.operation.kind==='use_pet_stat'){const stat=e.operation.stat==='mp'?'MP':'HP';messages.pending=`已发送给宠物用药请求，等待服务器同步目标宠物${stat}与源数量。`;messages.confirmed=`服务器已确认给宠物使用1件，${stat}已同步。`;messages.rejected='给宠物用药未完成，请核对背包与目标宠物状态。'}if(e.operation.kind==='pickup_item'){Object.assign(messages,{pending:'普通拾取已请求，等待背包增量与自己的拾取确认。',confirmed:'服务器已确认取得物品；背包增量与自己的拾取确认已同步。',rejected:'服务器拒绝普通拾取，未取得物品。',conflict:'普通拾取结果不一致，正在重新同步；不会自动重发。',unconfirmed:'普通拾取确认不完整，正在重新同步；不会自动重发。'});if(e.operation.recovery_required)messages[e.operation.status]='普通拾取收到后续矛盾消息，正在重新同步；请核对恢复后的背包，不会自动重发。';messages[e.operation.status]=this.pickupReceiptMessage(e.operation,messages[e.operation.status]||'正在同步普通拾取结果');this.note(messages[e.operation.status])}if(e.operation.kind==='pickup_core'){Object.assign(messages,{pending:'核心拾取已请求，等待新宠物口袋记录与自己的拾取确认。',confirmed:'服务器已确认取得核心；新宠物口袋记录已同步。',rejected:'服务器拒绝核心拾取，未取得核心。',conflict:'核心拾取结果不一致，正在重新同步；不会自动重发。',unconfirmed:'核心拾取确认不完整，正在重新同步；不会自动重发。'});messages[e.operation.status]=this.pickupReceiptMessage(e.operation,messages[e.operation.status]||'正在同步核心拾取结果');this.note(messages[e.operation.status])}this.inventoryNote(messages[e.operation.status]||'正在同步背包');if(e.operation.status!=='pending'){this.inventorySelection=null;this.inventoryDestination=null}}
  if(e.type==='inventory_operation')window.combatApproachUI?.observePickup?.();
  if(e.type==='system_message')this.note(e.message);
  if(e.type==='drop'){
   const d=e.drop;
   w.drops[d.id]=d;
   if(this.dropHint&&!this.dropHint.bound&&this.dropHint.id===d.id)this.dropHint=null;
  }
  if(this.dropHint&&['drop_removed','pickup'].includes(e.type)&&e.drop_id===this.dropHint.id)this.dropHint.expired=true;
  if(['drop_removed','pickup'].includes(e.type)){
   const drop=w.drops[e.drop_id],op=w.inventory_operation;
   const matching=op?.drop?.id===e.drop_id&&['pickup_core','pickup_item'].includes(op.kind)&&
    (!drop||op.drop.generation===drop.generation);
   const core=drop?.kind===1||matching&&op.kind==='pickup_core';
   delete w.drops[e.drop_id];delete w.pickup_pending[e.drop_id];
   if(String(e.drop_id)===this.selectedDrop){this.selectedDrop=null;this.selectedDropSnapshot=null}
   if(e.type==='pickup'&&!(matching&&op.status==='confirmed')){
    const other=/^3:[0-9]+$/.test(e.actor)&&e.actor!=='3:'+w.player.entity_id;
    if(other&&(!matching||op.status==='rejected')){
     this.note(`其他玩家拾取了${core?'核心':'物品'}。${matching?'你的拾取已被拒绝。':''}`);
    }else this.note(core?'已收到地面核心拾取广播；是否取得须等待完整的个人确认。':'已收到地面物品拾取广播；是否取得须等待完整的个人确认。');
   }
  }
  if(e.type==='pickup_requested')w.pickup_pending[e.drop_id]=true;
  if(e.type==='pickup_unconfirmed'){delete w.pickup_pending[e.drop_id];this.note(e.message)}
  if(e.type==='attack_requested'){
   const m=w.entities[e.target];
   if(!m||m.kind!==4||m.status===1||m.hp===0||
      e.target_entry_generation!==undefined&&m.entry_generation!==e.target_entry_generation)return;
   this.activeIdentity={key:e.target,resource:m.resource,entry:m.entry_generation};
   w.combat.target=e.target;this.fighting.add(e.actor);
   if(e.actor===3)this.ownerHitDue=performance.now()+8000;
  }
  if(e.type==='entity'){
   const m=e.entity,replaced=id=>id&&id.key===m.key&&(id.resource!==m.resource||id.entry!==m.entry_generation);
   if(m.kind===4){
    if(this.combatEntries?.get(m.key)!==m.entry_generation)this.clearCombatVisuals(m.key);
    this.combatEntries?.set(m.key,m.entry_generation);
   }
   if(replaced(this.incoming)||m.key===this.incoming?.key&&(m.status===1||m.hp===0))this.incoming=null;
   if(replaced(this.selectedIdentity)){this.generation++;this.chooseMonster(null);this.note('原目标已离开，请重新选择。')}
   if(w.combat.target===m.key&&replaced(this.activeIdentity)){
    // A later full-stop event must not revive a switch involving a reused id.
    window.combatApproachUI?.cancel?.();
    this.targetReplaced=true;this.fighting.clear();this.observedActors?.clear();this.note('原目标已变化，请停止攻击后重新选择。');
   }
  }
  if(e.type==='attack_stopped'){
   for(const actor of this.fighting)if(e.actor===undefined||e.actor===actor)this.attacks.delete(actor+':'+w.player.entity_id);
   if(Number.isInteger(e.actor)&&e.actor>=0&&e.actor<=3){this.fighting.delete(e.actor);this.observedActors?.delete(e.actor)}
   else if(e.actor===undefined){this.stopSerial++;w.combat.target=null;this.targetReplaced=false;this.activeIdentity=null;this.fighting.clear();this.observedActors?.clear()}
  }
  if(e.type==='entity_removed'&&e.key===this.lastCounterattack||e.type==='entity'&&e.entity.key===this.lastCounterattack&&e.entity.status===1)this.lastCounterattack=null;
  if(e.type==='entity_removed'){
   if(e.key.startsWith('4:')){this.clearCombatVisuals(e.key);this.combatEntries?.delete(e.key)}
   if(e.key===this.incoming?.key)this.incoming=null;
   if(e.key===this.selected){this.generation++;this.chooseMonster(null)}
   if(e.key===w.combat.target){this.targetReplaced=false;this.activeIdentity=null;w.combat.target=null;this.fighting.clear();this.observedActors?.clear();this.note('目标已离开视野，仍可能收到战斗结果。请核对队伍后重新选择。')}
  }
  if(e.type==='entity'&&e.entity.key===w.combat.target&&e.entity.status===1){this.targetReplaced=false;this.activeIdentity=null;w.combat.target=null;this.fighting.clear();this.observedActors?.clear();this.note(`${this.name(e.entity.resource)}已死亡，攻击结束。`)}
  if(e.type==='entity_state'){
   const [kind,id]=e.key.split(':').map(Number);if(id===w.player.entity_id&&kind<=3){const a=kind===3?w.player:w.pets[`0:${kind}`];if(a){a.status=e.status;if(e.status===1){a.hp=0;if(kind===3){this.generation++;w.combat.target=null;this.fighting.clear();this.observedActors?.clear();this.attacks.clear();this.note('角色已死亡，请选择回城复活。')}}}}
  }
  if(e.type==='vitals'){const a=e.actor_kind===3?w.player:e.actor_kind<3?w.pets[`0:${e.actor_kind}`]:w.entities[`4:${e.entity_id}`];if(a){if(Array.isArray(a.stats)&&Number.isInteger(e.index)&&e.index>=0&&e.index<14)a.stats[e.index]=e.value;if(e.index===10)a.hp=e.value;if(e.index===12)a.max_hp=e.value}}
  if(e.type==='combat'){
   const [actor,id]=e.source.split(':').map(Number);
   const unresolved=role=>e[role+'_unresolved']===true||
    e[role+'_entry_generation']!==undefined&&w.entities[e[role]]?.entry_generation!==e[role+'_entry_generation'];
   const sourceUnknown=unresolved('source'),targetUnknown=unresolved('target');
   const miss=e.incoming_miss,live=this.v?.live,attacker=w.entities?.[e.source];
   const knownMiss=miss&&live?.ready===true&&e.epoch===live.epoch&&Number.isSafeInteger(miss.entry_generation)&&
    miss.entry_generation>0&&miss.entry_generation===live.entryGeneration&&e.target==='3:'+w.player.entity_id&&
    !sourceUnknown&&!targetUnknown&&!e.received_after_death&&actor===4&&attacker?.kind===4&&
    attacker.key===e.source&&attacker.id===id&&attacker.status===0&&Number.isSafeInteger(e.source_entry_generation)&&
    e.source_entry_generation>0&&e.damage===0&&typeof miss.evasion_observed==='boolean';
   const ambiguous=this.counterOverlap(e);
   const outcome=ambiguous?'-'+e.damage+'（当时有反击术，普攻未确认）':
    knownMiss?(miss.evasion_observed?'普攻未命中（当时有回避术状态）':'普攻未命中'):
    e.damage?'-'+e.damage:'未造成伤害';
   const line=`${this.combatLabel(e.source,sourceUnknown)} → ${this.combatLabel(e.target,targetUnknown)}：${outcome}`;
   const afterDeath=e.received_after_death===true&&!sourceUnknown&&!targetUnknown;
   this.log.push(afterDeath?line+'（死亡后收到）':line);this.log=this.log.slice(-8);
   // A result can follow a stop, a switch, or the retirement of an instance.
   // Keep the receipt visible without animating a fresh command or selection.
   const mine=id===w.player.entity_id&&actor<=3;
   if(sourceUnknown||targetUnknown||afterDeath||e.counter_context!==undefined&&!ambiguous||
      mine&&(!this.fighting.has(actor)||this.targetReplaced||e.target!==w.combat.target)){
    this.paint();return;
   }
   if(e.target==='3:'+w.player.entity_id&&actor===4){
    const m=w.entities[e.source];
    this.incoming=m?{key:e.source,resource:m.resource,entry:m.entry_generation,until:performance.now()+8000}:null;
   }
   if(e.target==='3:'+w.player.entity_id&&actor===4&&e.damage>0)this.lastCounterattack=e.source;
   const now=performance.now();
   if(!ambiguous){
    if(id===w.player.entity_id&&this.fighting.has(actor)&&e.target===w.combat.target)this.observedActors?.add(actor);
    if(actor===3&&id===w.player.entity_id&&this.fighting.has(3)&&e.target===w.combat.target&&e.damage>0)this.ownerHitDue=now+8000;
    this.attacks.set(e.source,{time:now,target:e.target});
   }
   this.hits.push({...e,time:now});this.hits=this.hits.slice(-30);
  }
  if(!this.fighting?.has(3))this.ownerHitDue=null;
  this.paint();
 }
 paintCombatLog(node){
  const text=this.log.join('\n')||'普通攻击结果将在这里显示';
  if(node.textContent===text)return;
  const hidden=!node.clientHeight;
  const follow=hidden||node.scrollHeight-node.clientHeight-node.scrollTop<=1;
  node.textContent=text;
  if(!hidden||!this.log.length){
   this.logObserver?.disconnect();this.logObserver=null;
   if(follow)node.scrollTop=node.scrollHeight;
  }else if(!this.logObserver&&typeof ResizeObserver==='function'){
   // A closed panel has no scroll range. Follow once it has a layout again.
   const observer=this.logObserver=new ResizeObserver(()=>{
    if(this.logObserver!==observer||!node.clientHeight)return;
    node.scrollTop=node.scrollHeight;
    observer.disconnect();this.logObserver=null;
   });
   observer.observe(node);
  }
 }
 counterOverlap(e){
  const w=this.world,live=this.v?.live,entry=e.counter_context?.entry_generation,target=w?.entities?.[e.target];
  return live?.ready===true&&live.epoch===e.epoch&&Number.isSafeInteger(entry)&&entry>0&&
   entry===live.entryGeneration&&e.source==='3:'+w?.player?.entity_id&&!e.received_after_death&&
   !e.source_unresolved&&!e.target_unresolved&&Number.isInteger(e.damage)&&e.damage>0&&e.damage<=65535&&
   target?.kind===4&&target.status===0&&target.key===e.target&&target.key==='4:'+target.id&&
   Number.isSafeInteger(e.target_entry_generation)&&e.target_entry_generation>0&&
   target.entry_generation===e.target_entry_generation;
 }
 clearCombatVisuals(key){
  this.attacks?.delete(key);
  // Batches share timestamps and floating damage is capped at 30 entries.
  // Retire only poses still pointing at the actor that has left.
  if(this.attacks?.size)for(const [source,pose] of this.attacks){
   if(pose.target===key)this.attacks.delete(source);
  }
  if(!this.hits?.length)return;
  this.hits=this.hits.filter(h=>h.source!==key&&h.target!==key);
 }
 remotePetOwner(pet){
  const owner=this.world.entities['3:'+pet.id];
  return owner?.kind===3&&owner.id===pet.id&&Number.isSafeInteger(owner.entry_generation)&&
   owner.entry_generation>0&&owner.entry_generation===pet.owner_entry_generation?owner:null;
 }
 combatLabel(key,unknown){
  if(unknown)return this.world.entities[key]?'未确认实例的怪物':'视野外的怪物';
  const [kind,id]=key.split(':').map(Number),name=this.actorName(key);
  if(kind>2||id===this.world.player.entity_id)return name;
  const pet=this.world.entities[key];
  if(!pet)return name;
  const owner=this.remotePetOwner(pet);
  return `${owner?.name||'其他玩家'}的宠物 ${kind+1}（${name}）`;
 }
 actorName(key){
  const [kind,id]=key.split(':').map(Number);
  if(id===this.world?.player.entity_id&&kind<=3)return kind===3?'角色':`宠物 ${kind+1}`;
  const e=this.world?.entities[key];
  if(kind===3)return e?.name||'其他玩家';
  if(kind<3)return e?.name||(e?this.name(e.resource):'其他玩家的宠物');
  return e?this.name(e.resource):kind===4?'视野外的怪物':key;
 }
 async stopAttack(switching=false){
  if(!switching&&window.combatApproachUI?.cancel?.()&&!this.world?.combat?.target&&!this.fighting.size&&!this.attackFlight){
   this.note('已取消追击。当前移动段仍由服务器处理。');this.paint();return false;
  }
  if(this.attackFlight?.stop)return;
  if(this.attackFlight){
   this.attackFlight.cancelled=true;this.generation++;
   this.note('已取消尚未发送的攻击；已发送请求仍等待结果，未发送停止请求。');this.paint();return;
  }
  if(this.attackUncertain){this.note(this.attackRecoveryMessage());return}
  let sent=false;
  await this.run(async()=>{
   this.generation++;
   const {epoch,generation:stream}=this.v.live;
   const flight={epoch,stream,stop:true,mayHaveSent:false,settled:false};
   this.attackFlight=flight;
   try{
    await this.post('/api/stop',{});
    if(this.attackFlight===flight){sent=true;this.note('已请求全队停攻。怪物仍可能追击，请留意血量并移动脱离。')}
   }catch(error){
    if(this.attackFlight===flight&&flight.mayHaveSent&&!error.serverRejected){
     this.attackUncertain={epoch,stream,stop:true};
     throw Error('停止结果未明。'+this.attackRecoveryMessage());
    }
    throw error;
   }finally{flight.settled=true;if(this.attackFlight===flight)this.attackFlight=null}
  });
  return sent;
 }
 async attack(){
  if(this.attackUncertain)throw Error(this.attackRecoveryMessage());
  if(this.attackFlight)throw Error('请等待当前攻击请求结果');
  if(this.pickupLock())throw Error('请等待当前操作结果，再下达攻击命令。');
  if(this.attackBlock())throw Error(this.attackBlock());
  const world=this.world,target=this.selected,e=world?.entities[target];if(!e||e.kind!==4||e.status===1||e.hp===0)throw Error('请选择存活的怪物');
  const selected=this.selectedIdentity;
  if(selected?.key===target&&(selected.entry!==e.entry_generation||selected.resource!==e.resource))throw Error('目标身份已变化，请重新选择');
  const generation=++this.generation,epoch=this.v.live.epoch,stream=this.v.live.generation,resource=e.resource,entry=e.entry_generation,ownerId=world.player.entity_id;
  if(!Number.isSafeInteger(resource)||resource<1||resource>65535||!Number.isSafeInteger(entry)||entry<=0)throw Error('目标身份未完整同步，请重新选择');
  const selection=window.memberSelectionUI?.snapshot();
  if(selection&&(selection.mode==='none'||selection.epoch!==epoch)){this.note('请先选择要普通攻击的角色或出战宠物；未发送请求。');return}
  const selectedPets=selection?selection.actors.filter(a=>a.slot>0):null;
  const owner=selection?selection.actors.some(a=>a.slot===0):document.getElementById('owner-attack').checked,includePets=selection?selectedPets.length>0:document.getElementById('pets-attack').checked;
  const pets=includePets?Object.values(world.pets).filter(p=>p.storage===0&&(!selection||p.variant===0)&&p.hp>0&&p.status!==1&&(!selection||selectedPets.some(a=>a.slot===p.slot+1&&a.generation===p.generation))).sort((a,b)=>a.slot-b.slot).map(p=>({slot:p.slot,generation:p.generation,resource:p.resource})):[];
  if(!owner&&!pets.length){this.note(includePets?'没有存活的出战宠物；未发送攻击请求。':'请选择主人或出战宠物；未发送攻击请求。');return}
  const check=()=>{
   const current=world.entities[target];
   if(this.world!==world||this.generation!==generation||this.v.live.epoch!==epoch||this.v.live.generation!==stream||!this.v.live.ready||this.selected!==target||!current||current.kind!==4||current.resource!==resource||current.entry_generation!==entry||current.status===1||current.hp===0)throw Error('会话或目标已变化，后续攻击已取消');
   if(world.player.entity_id!==ownerId||world.player.hp<=0||world.player.status===1)throw Error('主人状态已变化，后续攻击已取消');
   if(selection){const now=window.memberSelectionUI?.snapshot();if(!now||now.revision!==selection.revision||now.epoch!==selection.epoch||now.entry_generation!==selection.entry_generation)throw Error('参战选择已变化，后续攻击已取消')}
   else if(document.getElementById('owner-attack').checked!==owner||document.getElementById('pets-attack').checked!==includePets)throw Error('参战选择已变化，后续攻击已取消');
   for(const p of pets){const current=world.pets[`0:${p.slot}`];if(!Number.isSafeInteger(p.generation)||p.generation<=0||!current||current.storage!==0||current.slot!==p.slot||current.generation!==p.generation||current.resource!==p.resource||!(current.hp>0)||current.status===1)throw Error('出战宠物已变化，后续攻击已取消')}
  };
  const members=[...(owner?[{actor:3}]:[]),...pets.map(p=>({actor:p.slot,generation:p.generation}))]
   .filter(m=>world.combat?.target!==target||!this.fighting.has(m.actor));
  if(!members.length){this.note('所选成员已收到攻击命令。请等待战果或停止攻击。');return}
  // Revoking the pre-attack position can supersede a delayed movement
  // update. Wait for that pet's receipt before sending any of this group.
  if(members.some(m=>m.actor<3&&this.v.live.pending?.has(m.actor+1)))throw Error('请先等待出战宠物的移动确认，再下达攻击命令。');
  const flight={world,epoch,stream,target,cancelled:false,mayHaveSent:false,settled:false};this.attackFlight=flight;this.paint();
  const current=()=>this.attackFlight===flight&&this.world===world&&this.v.live.epoch===epoch&&this.v.live.generation===stream;
  try{
   for(const member of members){
    check();flight.actor=member.actor;flight.mayHaveSent=false;
    try{await this.post('/api/attack',{target,expected_target:{resource,entry_generation:entry},...member})}
    catch(error){
     if(current()&&error.serverRejected&&error.attackTargetChanged){
      const sent=members.indexOf(member);
      this.note((sent?'已发送 '+sent+' 名成员的攻击指令。':'')+'目标已死亡、离开或换代，已取消剩余攻击。');return;
     }
     if(current()&&flight.mayHaveSent&&!error.serverRejected){
      this.attackUncertain={epoch,stream,target,actor:member.actor};
      throw Error(`${error.message}；${this.attackRecoveryMessage()}`);
     }
     throw error;
    }
    if(current()&&flight.cancelled){this.note('已取消后续攻击；已发送的攻击请用“停止攻击”结束。');return}
    // The authoritative death can arrive before the HTTP reply. Keep the
    // observed outcome, without letting any remaining actor attack a new spawn.
    const ended=world.entities[target];
    if(current()&&this.v.live.ready&&this.generation===generation&&this.selected===target&&
       ended?.kind===4&&ended.resource===resource&&ended.entry_generation===entry&&ended.status===1&&ended.hp===0){
     this.note(this.name(resource)+'已死亡，攻击结束。');return;
    }
    check();
   }
   this.note('普通攻击已请求；接近、命中、伤害及死亡由服务器决定。');
  }finally{flight.settled=true;if(this.attackFlight===flight){this.attackFlight=null;this.paint()}}
 }
 corePositionReady(drop){
  const m=this.v.live.motion?.get(0),distance=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
  return !!m&&m.position_valid===true&&!m.position_requires_resync&&distance(m.cell,drop.cell)<=1&&distance(m.target,drop.cell)<=1&&distance(m.cell,m.target)<=1;
 }
 async pickup(){
  const id=this.selectedDrop,d=this.world?.drops[id];if(!d)throw Error('请选择仍在地面的物品');if(![0,1].includes(d.kind))throw Error('此地面对象暂不支持拾取');
  const expected=this.selectedDropSnapshot,core=d.kind===1,label=core?'核心':'物品';
  if(!expected||expected.kind!==d.kind||!Number.isSafeInteger(expected.generation)||expected.generation<=0)throw Error('请重新选择'+label);
  const selection=this.selectedDropContext;if(!selection||selection.world!==this.world||selection.epoch!==this.v.live.epoch||selection.stream!==this.v.live.generation)throw Error('会话已变化，请重新选择'+label);
  const world=this.world,generation=++this.generation,epoch=this.v.live.epoch,stream=this.v.live.generation;
  const contextCurrent=()=>world===this.world&&epoch===this.v.live.epoch&&stream===this.v.live.generation&&
   selection.entry===this.v.live.entryGeneration&&selection.map===world.map&&selection.owner===world.player.entity_id;
  const valid=()=>contextCurrent()&&generation===this.generation;
  const check=()=>{
   if(!valid()||!this.v.live.ready||document.hidden)throw Error('会话或操作已变化，已取消拾取');
   const current=this.world.drops[id];
   if(!current)throw Error('物品已离开地面');
   if(JSON.stringify(this.dropExpected(current))!==JSON.stringify(expected))throw Error('地面'+label+'已变化，已取消拾取；请重新选择');
   const reason=core?this.coreBlocked():this.ordinaryPickupBlocked();if(reason)throw Error(reason);
   if(this.v.live.movementUncertain&&!this.v.live.movingPost)throw Error('请先核对移动结果。');
  };
  check();
  if(this.v.live.motion?.get(0)?.position_requires_resync){
   if(this.v.live.pending.size||this.v.live.movingPost)throw Error('请等待当前移动确认，再核对战后位置。');
   const hint=this.dropHint=this.makeDropHint(d);
   this.selectedDrop=null;this.selectedDropContext=null;this.selectedDropSnapshot=null;
   try{
    const reply=await this.post('/api/resync',{});
    // SSE may have already installed the next world before HTTP settles.
    if(hint&&this.dropHint===hint){
     if(reply?.resyncing===true&&reply.epoch===epoch)hint.accepted=true;
     else this.dropHint=null;
     window.battleHUD?.paint();
    }
    if(valid())this.note(reply?.resyncing===true&&reply.epoch===epoch?
     '正在重新同步战斗后的位置，恢复后请重新选择地面'+label+'。尚未请求拾取。':'位置同步结果未明，请先核对连接。尚未请求拾取。');
   }catch(error){if(this.dropHint===hint)this.dropHint=null;throw error}
   return;
  }
  if(typeof this.v.live.motion?.get(0)?.position_valid!=='boolean')throw Error('服务器位置尚未确认，未开始靠近。');
  this.note('正在靠近'+label+'…');
  const proofTargets=new Set();
  let previous=null,repeated=0,segment=null;
  const approach=target=>{
   check();
   const plan=this.v.command(target);
   if(plan&&plan.status!=='ok')throw Error('无法继续靠近，请核对路线。');
   if(plan&&this.v.moveProgress)segment=this.v.live.pending;
  };
  for(let step=0;step<300;step++){
   check();const s=this.v.sim;
   if(segment){
    const progress=this.v.moveProgress();
    if(segment!==this.v.live.pending||!['pending','moving','reached'].includes(progress))throw Error('移动已受阻或路线改变，已停止靠近。');
    if(progress!=='reached'){await new Promise(r=>setTimeout(r,75));continue}
    segment=null;
   }
   if(this.v.live.pending.size||this.v.live.movingPost||s.player.route.length||s.player.segment||s.updates?.length){await new Promise(r=>setTimeout(r,75));continue}
   if(Math.max(Math.abs(s.player.cell.x-d.cell[0]),Math.abs(s.player.cell.y-d.cell[1]))<=1){
    if(this.corePositionReady(d))break;
    // Natural arrival has no mandatory 75. A different nearby normal target
    // obtains a fresh movement origin; neither simulation nor tick proves arrival.
    const old=this.v.live.motion?.get(0)?.target,goal={x:d.cell[0],y:d.cell[1]};
    const candidates=[goal,...[[1,0],[-1,0],[0,1],[0,-1]].map(([x,y])=>({x:goal.x+x,y:goal.y+y}))];
    const target=candidates.find(p=>!proofTargets.has(JSON.stringify(p))&&(!old||p.x!==old[0]||p.y!==old[1])&&
     (this.v.live.motion?.get(0)?.position_valid!==false||!this.v.live.motionTargetsSeen?.has(JSON.stringify([p.x,p.y])))&&
     this.v.nav.walkable(p)&&this.v.nav.findNative(s.player.cell,p).status==='ok');
    if(!target)throw Error('服务器位置尚未确认，请重新选择路线。');
    proofTargets.add(JSON.stringify(target));
    approach(target);await new Promise(r=>setTimeout(r,75));continue;
   }
   const position=JSON.stringify(s.player.cell);repeated=position===previous?repeated+1:0;previous=position;if(repeated>=3)throw Error('服务器连续阻止前进，自动接近已停止；请重新选择路线');
   const path=this.v.nav.find(s.player.cell,{x:d.cell[0],y:d.cell[1]});if(path.status!=='ok')throw Error('无法走到物品旁');
   let target=path.path[1];for(let i=Math.min(6,path.path.length-1);i>0;i--){const r=this.v.nav.findNative(s.player.cell,path.path[i]);if(r.status==='ok'&&r.path.length<=9){target=path.path[i];break}}
   approach(target);await new Promise(r=>setTimeout(r,75));
  }
  check();if(Math.max(Math.abs(this.v.sim.player.cell.x-d.cell[0]),Math.abs(this.v.sim.player.cell.y-d.cell[1]))>1)throw Error('尚未走到物品旁，请靠近后重试');
  if(segment||this.v.live.pending.size||this.v.live.movingPost||this.v.sim.player.route.length||this.v.sim.player.segment||
     this.v.sim.updates?.length||!this.corePositionReady(d))throw Error('服务器位置尚未确认，未发送拾取请求');
  check();
  const previousOperation=world.inventory_operation||null,request_id=crypto.randomUUID(),operation={kind:core?'pickup_core':'pickup_item',request_id,drop:expected,status:'pending'};
  const currentRequest=()=>contextCurrent()&&world.inventory_operation?.request_id===request_id&&world.inventory_operation.status==='pending';
  const local=this.localPickupRequest={request_id,epoch,world,stream,entry:selection.entry,owner:selection.owner,
   kind:operation.kind,drop:JSON.stringify(expected),accepted:false};
  this.event({type:'inventory_operation',operation});
  try{
   const result=await this.post(core?'/api/core/pickup':'/api/pickup',{request_id,expected});
   if(!currentRequest())return;
   if(!result||result.kind!==operation.kind||result.request_id!==request_id||result.prior_session||(result.epoch!==undefined&&result.epoch!==epoch)||JSON.stringify(this.dropExpected(result.drop||{}))!==JSON.stringify(expected)||!['pending','confirmed','rejected','conflict','unconfirmed'].includes(result.status))throw Error(label+'拾取回执不匹配');
   local.accepted=result.status==='pending';
   this.event({type:'inventory_operation',operation:result});
  }catch(error){
   if(!currentRequest())return;
   if(error.serverRejected){world.inventory_operation=previousOperation;this.note(error.message);this.inventoryNote(error.message);this.paint();return}
   this.event({type:'inventory_operation',operation:{...operation,status:'unconfirmed'}});
   try{await this.v.live.refresh()}catch(refreshError){
    if(contextCurrent()&&world.inventory_operation?.request_id===request_id&&world.inventory_operation.status==='unconfirmed'){const message=label+'拾取结果尚不明确，权威状态刷新未完成；请等待连接恢复，不会自动重发。';this.note(message);this.inventoryNote(message)}
   }
  }
 }
 inventoryNote(message){document.getElementById('inventory-status').textContent=message}
 cancelInventoryPreview(){this.clearConsumableDelayTimer();this.inventoryMoveGuard=null;this.inventorySelection=null;this.inventoryDestination=null}
 previewInventoryMove(source,target,expected,guard){
  if(typeof guard!=='function'||!guard()||!Number.isInteger(source)||source<0||source>=80||!Number.isInteger(target)||target<0||target>=80||source===target)return false;
  const item=this.world?.inventory?.pocket?.[source];
  if(!item||!expected||Object.keys(item).length!==Object.keys(expected).length||!Object.keys(item).every(k=>item[k]===expected[k])||this.world.inventory.pocket[target])return false;
  this.inventorySelection={source_slot:source,expected:JSON.parse(JSON.stringify(expected))};this.inventoryDestination=target;this.inventoryMoveGuard=guard;
  this.inventoryNote(`整堆从槽 ${source} 移至 ${target}，点击“移动整堆”发送。`);this.paint();return this.inventoryMoveGuard===guard;
 }
 confirmInventoryMove(){
  // Consume a valid unsent preview before run() takes this UI's local lock.
  if(this.inventoryMoveGuard&&!this.inventoryMoveGuard()){this.cancelInventoryPreview();this.inventoryNote('拖放预览已失效，请重新选择。');this.paint();return}
  this.inventoryMoveGuard=null;return this.run(()=>this.moveInventory());
 }
 selectInventory(slot){
  if(!this.world||!this.v.live.ready||this.busy||((window.petUI?.busy||(window.petReviveUI?.busy||window.petSynthesisUI?.busy||(window.storageUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||(window.petHealUI?.busy||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))||(window.petStatItemUI?.busy||(window.dyeItemUI?.busy||window.equipmentEnchantUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy))))||this.world.skill_operation?.status==='pending')||this.world.inventory_operation?.status==='pending')return;
  this.inventoryMoveGuard=null;const item=this.world.inventory.pocket[slot];
  if(item){
   this.inventorySelection={source_slot:slot,expected:JSON.parse(JSON.stringify(item))};this.inventoryDestination=null;
   const profile=this.consumableSelection(true)?.profile;
   const use=profile?`点「使用1件」回复角色 ${profile.stat.toUpperCase()}，最多 +${profile.amount}。满值仍消耗，双击不会用药。`:'';
   this.inventoryNote(`${use}已选择槽 ${slot} 的 ${this.itemName(item)} × ${item.count}，可选择空槽移动。`);
  }
  else if(this.inventorySelection){this.inventoryDestination=slot;this.inventoryNote(`整堆从槽 ${this.inventorySelection.source_slot} 移至 ${slot}，点击“移动整堆”发送。`)}
  this.paint();
 }
 async selfHeal(){
  if((window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||(window.petHealUI?.busy||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))||(window.petStatItemUI?.busy||(window.dyeItemUI?.busy||window.equipmentEnchantUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy)){this.skillPanel?.note('请先结束当前角色或技能操作。');return}
  if((window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)){this.skillPanel?.note('请等待装备结果同步。');return}
  if(window.shopSaleUI?.busy){this.skillPanel?.note('请等待出售结果同步。');return}
  if(window.storageUI?.busy||window.starterRewardUI?.busy){this.skillPanel?.note('请先取消奖励预览或等待奖励状态同步。');return}
  if(!window.SkillPanel?.canCast(this.world,this.v.live.ready,this.busy)){this.skillPanel?.note('请等待完整同步、当前操作结束，并确认生命值和MP足够。');return}
  const world=this.world,epoch=this.v.live.epoch,stream=this.v.live.generation,request_id=crypto.randomUUID(),previous=world.skill_operation;
  const valid=()=>this.world===world&&this.v.live.epoch===epoch&&this.v.live.generation===stream;
  world.skill_operation={kind:'self_heal',request_id,status:'pending',epoch};this.busy=true;this.paint();
  try{
   const result=await this.post('/api/skill/self-heal',{request_id,expected:{skill:6,level:5}});
   if(valid()&&world.skill_operation?.request_id===request_id&&world.skill_operation.status==='pending')world.skill_operation=result;
  }catch(error){
   if(valid()&&world.skill_operation?.request_id===request_id&&world.skill_operation.status==='pending'){
    if(error.serverRejected){world.skill_operation=previous;this.skillPanel?.note(error.message)}
    else{world.skill_operation.status='unconfirmed';this.skillPanel?.note('请求结果未明，正在读取权威状态；不会重发。');this.v.live.refresh()}
   }
  }finally{if(valid()){this.busy=false;this.paint()}}
 }
 installConsumableDelayLifecycle(){
  if(this.consumableDelayPagehide)return;
  this.consumableDelayPagehide=()=>{this.resetConsumableDelay();this.cancelInventoryPreview()};
  window.addEventListener?.('pagehide',this.consumableDelayPagehide);
 }
 clearConsumableDelayTimer(){
  if(this.consumableDelayTimer!==undefined)clearTimeout(this.consumableDelayTimer);
  this.consumableDelayTimer=undefined;this.consumableDelayDeadline=null;this.consumableDelayTimerToken=null;
 }
 resetConsumableDelay(){this.clearConsumableDelayTimer();this.consumableDelay=null}
 receiveConsumableDelay(state){
  this.resetConsumableDelay();
  const ms=n=>Number.isInteger(n)&&n>=0&&n<=967,rows=state?.remaining_ms;
  if(!this.world||state?.profile_id!=='same-item-client-delay-v1'||!Number.isSafeInteger(state.epoch)||state.epoch!==this.v.live.epoch||!ms(state.blocked_ms)||!ms(state.capacity_remaining_ms)||!rows||typeof rows!=='object'||Array.isArray(rows))return;
  const entries=Object.entries(rows);
  if(entries.length>20||entries.some(([id,n])=>!/^[1-9][0-9]{0,4}$/.test(id)||Number(id)>65535||!ms(n)))return;
  this.consumableDelay={state:structuredClone(state),at:performance.now(),world:this.world,epoch:this.v.live.epoch,stream:this.v.live.generation};
  return true;
 }
 consumableDelayRemaining(profile){
  if(!['ordinary-character-stat-delayed-v1','ordinary-own-active-pet-stat-delayed-v1'].includes(profile.profile_id))return 0;
  const anchor=this.consumableDelay;
  if(!anchor||!this.v.live.ready||anchor.world!==this.world||anchor.epoch!==this.v.live.epoch||anchor.stream!==this.v.live.generation)return null;
  const elapsed=performance.now()-anchor.at;
  if(!Number.isFinite(elapsed)||elapsed<0)return null;
  return Math.max(0,Math.ceil(Math.max(anchor.state.blocked_ms,anchor.state.capacity_remaining_ms,anchor.state.remaining_ms[profile.item]||0)-elapsed));
 }
 paintConsumableDelay(button,selected,ready,inventoryBusy){
  const delayed=selected?.profile.profile_id==='ordinary-character-stat-delayed-v1',remaining=delayed?this.consumableDelayRemaining(selected.profile):0;
  button.disabled=!ready||inventoryBusy||!selected||remaining===null||remaining>0;
  button.textContent=delayed?(remaining===null?'等待用药状态同步':remaining>0?`等待 ${remaining} 毫秒`:'使用1件'):'使用1件';
  button.title=delayed?`同种物品使用间隔 ${selected.profile.client_delay_ms} 毫秒（跨背包槽共享）；${remaining===null?'等待服务器同步当前间隔':remaining>0?`当前还需等待约 ${remaining} 毫秒`:'当前间隔已结束'}。满值仍消耗1件；数量和属性以服务器确认为准。`:'';
  if(!ready||!delayed||remaining===null||remaining<=0){this.clearConsumableDelayTimer();return}
  const anchor=this.consumableDelay,deadline=anchor.at+Math.max(anchor.state.blocked_ms,anchor.state.capacity_remaining_ms,anchor.state.remaining_ms[selected.profile.item]||0);
  if(this.consumableDelayTimer!==undefined&&this.consumableDelayDeadline===deadline)return;
  this.clearConsumableDelayTimer();this.consumableDelayDeadline=deadline;
  // One selected-item expiry repaint; no polling, request, receipt or asset update.
  const token=this.consumableDelayTimerToken={};
  this.consumableDelayTimer=setTimeout(()=>{
   if(this.consumableDelayTimerToken!==token)return;
   this.consumableDelayTimer=undefined;this.consumableDelayDeadline=null;
   if(this.consumableDelay===anchor&&this.world===anchor.world&&this.v.live.epoch===anchor.epoch&&this.v.live.generation===anchor.stream&&this.v.live.ready)this.paint();
  },remaining);
 }
 consumableSelection(includeWaiting=false){
  const choice=this.inventorySelection,item=choice?.expected,p=this.world?.player;
  if(!item||!p||!Number.isInteger(choice.source_slot)||choice.source_slot<0||choice.source_slot>=80)return null;
  const fields=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
  if(Object.keys(item).length!==fields.length||fields.some(k=>!Number.isInteger(item[k]))||item.slot!==choice.source_slot||item.count<1||item.count>999||fields.slice(3).some(k=>item[k]!==0))return null;
  const profiles=this.world?.consumable_capabilities?.profiles;
  if(!Array.isArray(profiles))return null;
  const matches=profiles.filter(r=>r&&r.item===item.item),profile=matches.length===1?matches[0]:null;
  if(!profile||profile.target!==3||profile.quantity!==1||!['hp','mp'].includes(profile.stat)||profile.stat_index!==(profile.stat==='hp'?10:11)||!Number.isInteger(profile.amount)||profile.amount<1||profile.amount>65535)return null;
  if(profile.profile_id==='ordinary-character-stat-delayed-v1'){
   if(item.item<1||item.item>65535||profile.maximum_stat!==(profile.stat==='hp'?'max_hp':'max_mp')||!Number.isInteger(profile.client_delay_ms)||profile.client_delay_ms<105||profile.client_delay_ms>966)return null;
   const current=this.world.inventory?.pocket?.[choice.source_slot];
   if(!current||Object.keys(current).length!==fields.length||fields.some(k=>current[k]!==item[k]))return null;
   if(!includeWaiting&&this.consumableDelayRemaining(profile)!==0)return null;
  }else if(![3704,3705,8101,8127,8143,8144,8205,8344,8345,9391].includes(item.item)||(profile.profile_id!==undefined&&profile.profile_id!=='ordinary-character-stat-zero-delay-v1')||(profile.client_delay_ms!==undefined&&profile.client_delay_ms!==0))return null;
  const isHp=profile.stat==='hp',before=isHp?p.hp:p.stats?.[11],maximum=isHp?p.max_hp:p.stats?.[13];
  if(!Number.isInteger(p.hp)||!Number.isInteger(p.max_hp)||p.hp<=0||p.hp>p.max_hp||p.max_hp>65535||p.status===1||!Number.isInteger(before)||!Number.isInteger(maximum)||before<0||before>maximum||maximum>65535)return null;
  return {profile,before,maximum};
 }
 get statItemBusy(){
  const f=this.statItemFlight;if(!f||f.epoch!==this.v.live.epoch)return false;
  const o=this.world?.inventory_operation,p=this.world?.player,fields=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
  const current=p&&p.name===f.owner.name&&p.type===f.owner.type&&p.entity_id===f.owner.entity_id;
  if(current&&o?.kind==='use_stat'&&o.request_id===f.request_id&&!o.prior_session&&(o.epoch===undefined||o.epoch===f.epoch)&&o.status==='confirmed'&&o.source_slot===f.selection.source_slot&&o.item&&Object.keys(o.item).length===fields.length&&fields.every(k=>o.item[k]===f.selection.expected[k])&&o.stat===f.profile.stat&&o.stat_index===f.profile.stat_index&&o.profile_id===(f.profile.profile_id||'ordinary-character-stat-zero-delay-v1')&&o.observed?.source===true&&o.observed.stat===true&&Number.isInteger(o.observed.value)&&o.observed.value>=0&&o.observed.value<=65535){this.statItemFlight=null;return false}
  return true;
 }
 async useStat(beforeDispatch=null){
  if(this.statItemBusy)throw Error('请同步当前用药结果；不会重复提交');
  const selected=this.consumableSelection();if(!selected)throw Error('请选择当前可用的普通HP或MP物品');
  if(!this.world.inventory_operation?.prior_session&&['pending','unknown','conflict','unconfirmed'].includes(this.world.inventory_operation?.status))throw Error('请等待物品操作结果同步');
  const selection=structuredClone(this.inventorySelection),epoch=this.v.live.epoch,stream=this.v.live.generation,generation=this.generation,world=this.world;
  const valid=()=>epoch===this.v.live.epoch&&stream===this.v.live.generation&&generation===this.generation&&world===this.world;
  if(beforeDispatch!==null){
   const owner=JSON.stringify(world.player),profile=JSON.stringify(selected),choice=JSON.stringify(selection);
   if(typeof beforeDispatch!=='function'||beforeDispatch()!==true||!this.v.live.ready||!valid()||JSON.stringify(world.player)!==owner||JSON.stringify(this.consumableSelection())!==profile||JSON.stringify(this.inventorySelection)!==choice||JSON.stringify(world.inventory?.pocket?.[selection.source_slot])!==JSON.stringify(selection.expected))throw Error('快捷用药的成员、源或连接已变化；未发送请求');
   if(this.statItemBusy||!world.inventory_operation?.prior_session&&['pending','unknown','conflict','unconfirmed'].includes(world.inventory_operation?.status))throw Error('请等待物品操作结果同步');
  }
  const request_id=crypto.randomUUID(),token=beforeDispatch===null?null:{request_id,epoch,selection,profile:structuredClone(selected.profile),owner:{name:world.player.name,type:world.player.type,entity_id:world.player.entity_id}};
  if(token)this.statItemFlight=token; // Local unresolved intent, never a server receipt.
  let result;
  try{result=await this.post('/api/inventory/use-stat',{...selection,request_id})}
  catch(error){
   if(!valid())return;
   if(token){
    // An authoritative receipt wins even if HTTP subsequently fails. Unknown
    // delivery keeps the local lock until matching authority or a new epoch.
    const locked=this.statItemBusy;
    if(!locked)return;
    if((!token.mayHaveSent||error?.serverRejected&&world.inventory_operation?.request_id!==token.request_id)&&this.statItemFlight===token)this.statItemFlight=null;
    else this.inventoryNote('用药结果未明，请同步当前连接核对；不会自动重发。');
   }
   throw error;
  }
  if(!valid())return;
  if(token)this.statItemBusy; // Reconcile only a matching authoritative receipt.
  if(result.status==='pending'&&!(world.inventory_operation?.request_id===result.request_id&&world.inventory_operation.status!=='pending'))this.inventoryNote(`使用请求已发送，等待服务器${selected.profile.stat.toUpperCase()}和数量确认。`);
 }

 async useHp(){
  const selection=this.inventorySelection;if(selection?.expected.item!==3704)throw Error('请选择普通HP补充药水');
  const epoch=this.v.live.epoch,generation=this.generation;
  const result=await this.post('/api/inventory/use-hp',{...selection,request_id:crypto.randomUUID()});
  if(epoch!==this.v.live.epoch||generation!==this.generation)return;
  if(result.status==='pending'&&!(this.world?.inventory_operation?.request_id===result.request_id&&this.world.inventory_operation.status!=='pending'))this.inventoryNote('药水请求已发送，等待服务器生命值和数量确认。');
 }
 async moveInventory(){
  if(this.inventoryMoveGuard&&!this.inventoryMoveGuard()){this.cancelInventoryPreview();throw Error('拖放预览已失效，请重新选择')}
  this.inventoryMoveGuard=null;
  const selection=this.inventorySelection,target=this.inventoryDestination;
  if(!selection||target===null)throw Error('请选择物品和目标空槽');
  const epoch=this.v.live.epoch,generation=this.generation;
  const result=await this.post('/api/inventory/move',{...selection,target_slot:target,request_id:crypto.randomUUID()});
  if(epoch!==this.v.live.epoch||generation!==this.generation)return;
  // The response is a request status; it never changes the displayed pocket.
  if(result.status==='pending'&&!(this.world?.inventory_operation?.request_id===result.request_id&&this.world.inventory_operation.status!=='pending'))this.inventoryNote('请求已发送，等待服务器确认；物品尚未在页面移动。');
 }
 paint(){
  if(this.inventoryMoveGuard&&(!this.inventorySelection||!this.inventoryMoveGuard())){this.cancelInventoryPreview();this.inventoryNote('拖放预览已失效，请重新选择。')}
  const $=id=>document.getElementById(id),w=this.world,ready=!!w&&this.v.live.ready,actionBusy=this.busy||!!this.attackUncertain||(window.petUI?.busy||(window.petReviveUI?.busy||window.petSynthesisUI?.busy||(window.storageUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||(window.petHealUI?.busy||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))||(window.petStatItemUI?.busy||(window.dyeItemUI?.busy||window.equipmentEnchantUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy))))||window.inventoryTransferUI?.locked()||w?.skill_operation?.status==='pending';
  this.skillPanel?.paint(w,ready,actionBusy);
  const gold=$('gold-balance');if(gold)gold.textContent=ready&&Number.isInteger(w.player.gold)&&w.player.gold>=0&&w.player.gold<=0xffffffff?`金币 ${w.player.gold.toLocaleString('zh-CN')} GP`:'金币等待服务器同步';
  const options=(id,rows,value)=>{
   const node=$(id),signature=JSON.stringify([ready,rows]);
   if(node.dataset.rows!==signature){
    const empty=id==='monster-list'?'暂未见怪物，等待更新':'暂未见掉落，等待更新';
    const prompt=!ready?'等待入图同步':rows.length?'请选择…':empty;
    node.replaceChildren(new Option(prompt,''),...rows.map(([v,label])=>new Option(label,v)));
    node.dataset.rows=signature;
   }
   node.value=value||'';
  };
  const monsters=Object.values(w?.entities||{}).filter(e=>e.kind===4).sort((a,b)=>a.id-b.id);
  options('monster-list',monsters.map(e=>[e.key,`${this.name(e.resource)} #${e.id} · ${e.status===1?'死亡':e.hp+'/'+e.max_hp}`]),this.selected);
  options('drop-list',Object.values(w?.drops||{}).map(d=>[String(d.id),`${this.itemName(d)}${d.kind===1?'':' ×'+d.count} (${d.cell})`]),this.selectedDrop);
  const nearest=$('battle-nearest');if(nearest)nearest.disabled=!ready||actionBusy||!this.nearestMonster();
  const aggressor=$('battle-aggressor');if(aggressor)aggressor.disabled=!ready||actionBusy||!this.recentAttacker();
  const target=w?.entities[this.selected],distance=this.displayDistance(target);$('target-health').textContent=target?`${this.name(target.resource)} · Lv.${target.level??'?'} · HP ${target.hp??'?'}/${target.max_hp??'?'}${target.status===1?' · 已死亡':distance===null?'':' · 约 '+distance+' 格'}`:'点击怪物或从列表选择目标';
  $('battle-attack').disabled=!ready||actionBusy||!!this.pickupLock()||!target||target.status===1||target.hp===0||w?.player.hp===0||!!this.attackBlock();
  window.combatApproachUI?.paint();
  const drop=w?.drops[this.selectedDrop],coreReason=drop?.kind===1?this.coreBlocked():drop?.kind===0?this.ordinaryPickupBlocked():'';
  const alignBeforePickup=ready&&drop&&this.v.live.motion?.get(0)?.position_requires_resync;
  const bagFull=ready&&Object.keys(w?.inventory?.pocket||{}).length>=80;
  const pickupLabel=bagFull&&drop?.kind===0?'背包已满':alignBeforePickup?'先核对位置（未拾取）':'靠近并拾取';
  if($('drop-pickup').textContent!==pickupLabel)$('drop-pickup').textContent=pickupLabel;
  $('battle-stop').textContent=this.attackFlight?.stop?'正在停止…':this.attackFlight?'取消后续攻击':'停止攻击';$('battle-stop').disabled=!ready||!!this.attackUncertain||(actionBusy&&(!this.attackFlight||!!this.attackFlight.stop));$('drop-pickup').disabled=!ready||actionBusy||!drop||!!w?.pickup_pending[this.selectedDrop]||w?.inventory_operation?.status==='pending'||![0,1].includes(drop?.kind)||!!coreReason;
  const capacityNote=$('drop-capacity-note');
  if(capacityNote)capacityNote.textContent=bagFull&&drop?.kind!==1?'背包已满，请先整理出空槽再拾取普通物品。核心使用宠物口袋。':'';
  $('drop-pickup').title=coreReason;$('drop-cancel').disabled=!this.selectedDrop;$('drop-list').disabled=!ready||actionBusy;
  $('actor-health').textContent=w?[`角色 ${w.player.hp}/${w.player.max_hp} · ${w.player.hp===0?'死亡':this.fighting.has(3)?'接近／攻击中':'待命'}`,...Object.values(w.pets).filter(p=>p.storage===0).map(p=>{
   const info=window.PetUI?.petStatus?.(p,this);
   const state=p.status===1||p.variant===1||info?.hp===0?'死亡':this.fighting.has(p.slot)?'接近／攻击中':
    !info||info.positionPending?'':'跟随';
   return `宠物${p.slot+1} ${this.name(p.resource)} ${info?.text??'HP / MP 待同步'}`+(state?' · '+state:'');
  })].join('　｜　'):'角色与宠物状态待同步；请查看连接提示。';
  this.paintCombatLog($('combat-log'));
  const inventoryBusy=actionBusy||this.statItemBusy||(!w?.inventory_operation?.prior_session&&['pending','unknown','conflict','unconfirmed'].includes(w?.inventory_operation?.status));
  this.paintConsumableDelay($('inventory-use-hp'),this.consumableSelection(true),ready,inventoryBusy);
  $('inventory-move').disabled=!ready||inventoryBusy||!this.inventorySelection||this.inventoryDestination===null;
  $('inventory-cancel').disabled=inventoryBusy||!this.inventorySelection;
  // A selection change must not replace the native drag/double-click target.
  const inventorySignature=JSON.stringify([!!w,w?.inventory||{},ready,inventoryBusy]);
  const selectionSignature=JSON.stringify([this.inventorySelection?.source_slot,this.inventoryDestination]);
  if(this.inventorySignature!==inventorySignature){
   this.inventorySignature=inventorySignature;
   this.inventory('bag-grid',w?.inventory?.pocket||{},w?80:0);
   this.inventory('equipment-grid',w?.inventory?.equipment||{},w?15:0);
   $('bag-count').textContent=w?`背包 ${Object.keys(w.inventory?.pocket||{}).length}/80 · 槽位编号 0–79`:'背包等待同步 · 数量待确认';
  }else if(this.selectionSignature!==selectionSignature){
   for(const cell of $('bag-grid').children){
    const slot=Number(cell.dataset.slot);
    cell.classList.toggle('selected',slot===this.inventorySelection?.source_slot);
    cell.classList.toggle('destination',slot===this.inventoryDestination);
   }
  }
  this.selectionSignature=selectionSignature;
  const petSignature=JSON.stringify([!!w,Object.values(w?.pets||{}).filter(p=>p.storage===1),w?.pets_snapshot_complete]);if(this.petSignature!==petSignature){this.petSignature=petSignature;this.petPocket()}
 }
 petLabel(pet){
  const species=this.name(pet.resource);
  return pet.name&&pet.name!==species?pet.name+' · '+species:species;
 }
 petPocket(){
  const w=this.world,pets=Object.values(w?.pets||{}).filter(p=>p.storage===1),nodes=[];
  this.petIconNodes=[];
  document.getElementById('pet-pocket-count').textContent=w?`宠物口袋 ${pets.length}/20`:'宠物口袋等待同步 · 数量待确认';
  document.getElementById('pet-pocket-status').textContent=w?.pets_snapshot_complete===true?'口袋已完整同步；拖到其它口袋槽预览整只移动或交换，仍需确认。':'口袋快照尚未完整同步，暂不能拾取核心。';
  for(let slot=0;w&&slot<20;slot++){
   const key=`1:${slot}`,pet=w?.pets?.[key],node=document.createElement(pet?'button':'div');node.className='bag-slot';node.dataset.slot=slot;
   const num=document.createElement('small');num.textContent=`槽 ${slot}`;node.append(num);
   const label=document.createElement('span');
   label.textContent=pet?(pet.name||this.name(pet.resource)):'空槽';
   node.title=pet?this.petLabel(pet)+(pet.variant===1||pet.status===1?' · 待复活':''):'空槽';
   node.append(label);
   if(pet){
    node.setAttribute('aria-label',`槽 ${slot} · ${node.title} · Lv.${pet.level??'?'}`);
    node.type='button';node.onclick=()=>{if(this.world===w&&w.pets[key]?.generation===pet.generation&&w.pets[key]?.resource===pet.resource){this.selectedPet=key;this.petDetail()}};
    const selection=this.coreIcons?.select(pet.resource,pet.variant,'pocket',pet.record91??0),canvas=document.createElement('canvas');
    const result=selection&&this.coreIcons.render(selection,canvas);
    if(result?.ok){canvas.className='core-icon';canvas.setAttribute('aria-label',this.name(pet.resource)+'核心');node.append(canvas);this.petIconNodes.push({selection,canvas})}
    else{const placeholder=document.createElement('span');placeholder.textContent='核心图标待加载';node.append(placeholder)}
   }
   nodes.push(node);
  }
  document.getElementById('pet-pocket-grid').replaceChildren(...nodes);
  window.petUI?.paintPocketDrag?.();
  this.petDetail();
 }
 petDetail(){
  const node=document.getElementById('pet-detail');if(!node)return;
  const pet=this.world?.pets[this.selectedPet];node.replaceChildren();this.petIconNodes=this.petIconNodes.filter(n=>n.selection.usage!=='portrait');
  if(!pet){node.textContent='点击口袋中的核心查看。';return}
  const title=document.createElement('p');
  title.textContent=[this.petLabel(pet),'Lv.'+(pet.level??'?'),window.PetUI?.vitals?.(pet)||'属性待同步'].join(' · ');
  node.append(title);
  const growth=document.createElement('p');growth.textContent=`累计经验：${pet.experience??'待同步'} · 本级基线：${pet.base_experience??'待同步'} · 下级阈值：${pet.next_experience??'待同步'}`;node.append(growth);
  const items=pet.equipment_items,times=pet.equipment_durations;
  if(Array.isArray(items)&&items.length===3&&Array.isArray(times)&&times.length===3){
   const worn=[];
   for(let slot=0;slot<3;slot++){
    const item=items[slot],time=times[slot];
    if(item===0&&time===0)continue;
    const name=Number.isInteger(item)&&item>0&&item<=65535?this.itemName({item}):'物品待同步';
    const duration=Number.isInteger(time)&&time>0&&time<=4294967295?time:'待同步';
    worn.push(`装备槽 ${slot} · ${name} · 时长记录 ${duration}`);
   }
   if(worn.length){const gear=document.createElement('p');gear.textContent=worn.join(' / ');node.append(gear)}
  }
  const selection=this.coreIcons?.select(pet.resource,pet.variant,'portrait',pet.record91??0),canvas=document.createElement('canvas');
  const result=selection&&this.coreIcons.render(selection,canvas);
  if(result?.ok){canvas.className='core-portrait';canvas.setAttribute('aria-label',this.name(pet.resource)+'肖像');node.append(canvas);this.petIconNodes.push({selection,canvas})}
 }
 inventory(id,items,count){
  const nodes=[];for(let slot=0;slot<count;slot++){
   const d=items[slot],node=document.createElement(id==='bag-grid'?'button':'div');node.className='bag-slot';if(id==='bag-grid'){node.type='button';node.disabled=!this.v.live.ready||this.busy||((window.petUI?.busy||(window.petReviveUI?.busy||window.petSynthesisUI?.busy||(window.storageUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||(window.petHealUI?.busy||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))||(window.petStatItemUI?.busy||(window.dyeItemUI?.busy||window.equipmentEnchantUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy))))||this.world?.skill_operation?.status==='pending')||this.world?.inventory_operation?.status==='pending';node.classList.toggle('selected',slot===this.inventorySelection?.source_slot);node.classList.toggle('destination',slot===this.inventoryDestination);node.setAttribute('aria-label',`背包槽 ${slot}${d?' '+this.itemName(d)+' × '+d.count:' 空'}`)}node.dataset.slot=slot;const num=document.createElement('small');num.textContent=slot;node.append(num);
   if(d&&id==='equipment-grid'){node.tabIndex=0;node.draggable=true;node.setAttribute('aria-label',`装备槽 ${slot} ${this.itemName(d)}`)}
   if(d){node.slotItem={...d};node.dataset.item=d.item;node.dataset.count=d.count;node.title=`槽位 ${slot} · ${this.itemName(d)} × ${d.count}`;const icon=document.createElement('span'),idx=GAME_CATALOG.items[d.item]?.icon;icon.className='item-icon';if(idx===undefined||idx===null){icon.textContent='?';icon.title='此物品原资源缺少图标';icon.style.backgroundImage='none'}else icon.style.backgroundPosition=`-${idx%32*40}px -${Math.floor(idx/32)*40}px`;node.append(icon);const label=document.createElement('span');label.textContent=this.itemName(d);node.append(label);const qty=document.createElement('b');qty.textContent='×'+d.count;node.append(qty)}
   nodes.push(node);
  }document.getElementById(id).replaceChildren(...nodes);
 }
 petActor(slot){
  if(!Number.isInteger(slot)||slot<1||slot>3||!this.world?.pets?.[`0:${slot-1}`])return null;
  const actors=this.v.sim.pets.filter(a=>a?.serverSlot===slot),pet=this.world.pets['0:'+(slot-1)];
  return actors.length===1&&actors[0].generation===pet.generation?actors[0]:null;
 }
 pos(key){const w=this.world;if(!w)return null;const [kind,id]=key.split(':').map(Number);if(id===w.player.entity_id&&kind<=3)return kind===3?this.v.sim.player?.pos:this.petActor(kind+1)?.pos??null;const e=w.entities[key];return this.v.remoteActors.get(key)?.player.pos||(e&&WorldNavigation.gridToWorld(...e.cell))}
 action(key,fallback=0){
  const pose=this.attacks.get(key),time=typeof pose==='number'?pose:pose?.time;
  return time!==undefined&&performance.now()-time<450?2:fallback;
 }
 actorResourceKey(resource,kind){
  if(!Number.isInteger(resource)||resource<=0)return null;
  if(kind===5)return `npc:${resource}`;
  return [0,1,2,4].includes(kind)?String(resource):null;
 }
 markedNpc(resource,kind){
  if(kind!==5||(resource!==1348&&resource!==1420))return null;
  const actor=this.markedNpcAssets?.['npc:'+resource];
  if(!actor&&!this.markedNpcLoading&&window.NpcMarkedRenderer?.load){
   this.markedNpcLoading=window.NpcMarkedRenderer.load().then(pair=>{this.markedNpcAssets=pair})
    .catch(()=>{/* Keep the ordinary NPC marker until the page is reloaded. */});
  }
  return actor;
 }
 forestBindings(){
  const w=this.world;if(this.forestSuspended||!w||!this.v.live.ready)return [];
  const bind=(key,e,generation)=>({epoch:this.v.live.epoch,map:w.map,generation:this.forestGeneration,key,entity_generation:generation,resource:e.resource});
  const rows=new Map();
  for(const e of Object.values(w.entities||{}))if([0,1,2,4].includes(e.kind)&&this.forestLayer?.supportsResource(e.resource)&&Number.isSafeInteger(e.entry_generation)&&e.entry_generation>0)rows.set(e.key,bind(e.key,e,e.entry_generation));
  for(let slot=0;slot<3;slot++){const p=w.pets?.['0:'+slot];if(this.forestLayer?.supportsResource(p?.resource)&&Number.isSafeInteger(p.generation)&&p.generation>0){const key=slot+':'+w.player.entity_id;rows.set(key,bind(key,p,p.generation))}}
  return [...rows.values()];
 }
 suspendForest(){this.forestSuspended=true;this.forestLayer?.clear()}
 retainForest(){this.forestLayer?.retain(this.forestBindings())}
 stepForest(){this.retainForest();this.forestLayer?.step25ms()}
 sprite(resource,a,status,key,kind=4,pose=null){
  if(resource===543&&[0,1,2,4].includes(kind)&&window.Pet543Renderer){
   if(!window.Pet543Renderer.ready()){
    if(!this.pet543Loading){this.pet543Loading=true;window.Pet543Renderer.load().catch(()=>this.note('卡鲁昆原外观资源尚未加载，请检查资源缓存后刷新。'))}
    return false;
   }
   const action=status===1?5:this.action(key,a?.action||0),elapsed=Number.isFinite(a?.elapsed)?Math.max(0,a.elapsed):performance.now();
   return window.Pet543Renderer.draw(this.ctx,window.PET543_ASSETS,action,a?.direction??0,elapsed,a.pos,this.v.camera);
  }
  const ranch=kind!==5&&window.RanchEffects?.supports(resource)?window.RanchEffects:null;
  if(ranch)ranch.load(resource);
  const resourceKey=this.actorResourceKey(resource,kind),marked=this.markedNpc(resource,kind),pack=marked||(resourceKey&&(this.actorAssets||GAMEPLAY_ASSETS)[resourceKey]),im=resourceKey&&this.images[resourceKey];if(!pack||(!marked&&(!im?.complete||!im.naturalWidth)))return false;
  const hit=kind===4&&resource===419&&pose?.action===4&&a?.action===0&&this.action(key,a.action)===0;
  const remoteCast=kind<3&&([327,341].includes(resource)&&pose?.pet_family_skill===true||
   resource===278&&pose?.pet_skill18===true)&&pose.action===3&&
   a?.action===0&&this.action(key,a.action)===0&&this.v.remoteActors?.get(key)?.player===a&&
   this.world?.entities[key]?.kind===kind&&this.world.entities[key].resource===resource;
  const petCast=kind===4&&(([269,208].includes(resource)&&pose?.pet_skill20===true)||([327,341,2034,2035].includes(resource)&&pose?.pet_family_skill===true)||(resource===278&&pose?.pet_skill18===true))&&pose?.action===3&&a?.action===0&&this.action(key,a.action)===0&&this.petActor(a.serverSlot)===a&&this.world?.pets?.['0:'+(a.serverSlot-1)]?.generation===a.generation;
  const override=status!==1&&(pose?.action===2||hit||petCast||remoteCast)&&Number.isInteger(pose.direction)&&pose.direction>=0&&pose.direction<8&&Number.isInteger(pose.step)&&pose.step>=0&&pack.clips[`${pose.action}:${pose.direction}`]?.steps[pose.step]?pose:null;
  const action=status===1?5:override?override.action:this.action(key,a?.action||0);
  const clip=pack.clips[`${action}:${override?.direction??a?.direction??0}`]||pack.clips['0:0'];if(!clip?.steps.length)return false;
  let t=(Number.isFinite(a?.elapsed)?a.elapsed:performance.now())%clip.duration,frame=clip.steps.at(-1);for(const f of clip.steps){if(t<f.ms){frame=f;break}t-=f.ms}if(override)frame=clip.steps[override.step];
  if(marked)return window.NpcMarkedRenderer?.draw(this.ctx,pack,frame.texture,a.pos,this.v.camera)===true;
  const f=pack.textures[frame.texture],p=a.pos,c=this.v.camera;
  if(kind!==5&&this.forestLayer?.supportsResource(resource)){const binding=this.forestBindings().find(b=>b.key===key);if(binding)this.forestLayer?.draw(this.ctx,binding,p,c)}
  this.ctx.drawImage(im,f.sx,f.sy,f.w,f.h,Math.round(p.x+f.dx-c.x),Math.round(p.y+f.dy-c.y),f.w,f.h);
  if(ranch&&action===2)ranch.draw(this.ctx,resource,pack,clip,override?.direction??a?.direction??0,frame,p,c);
  return true;
 }
 pet(a,index,pose=null){
  if(!this.world)return null;
  // A handled live actor must not fall through to actorDraw's generic pet.
  if(!a||this.petActor(a.serverSlot)!==a)return true;
  const active=a.serverSlot-1,p=this.world.pets[`0:${active}`];return this.sprite(p.resource,a,p.status,`${active}:${this.world.player.entity_id}`,4,pose);
 }
 drawEntity(e,pose=null){
  const ctx=this.ctx,c=this.v.camera,p=this.pos(e.key);if(!p)return;const x=p.x-c.x,y=p.y-c.y;
  // Check before foot culling: a tall frame may overlap the canvas from below.
  const resourceKey=this.actorResourceKey(e.resource,e.kind),marked=this.markedNpc(e.resource,e.kind);
  const width=ctx.canvas?.width??1280,height=ctx.canvas?.height??820;
  if(!marked&&(x< -180||x>width+180||y< -180||y>height+180))return;
  const a=this.v.remoteActors.get(e.key)?.player||{pos:p,direction:e.direction};
  if(this.selected===e.key){ctx.strokeStyle='#ffe191';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(x,y,32,12,0,0,Math.PI*2);ctx.stroke()}
  if(!this.sprite(e.resource,a,e.status,e.key,e.kind,pose)){ctx.fillStyle=e.kind===5?'#71c1df':'#df9875';ctx.beginPath();ctx.arc(x,y-12,12,0,Math.PI*2);ctx.fill()}
  ctx.font='12px system-ui';ctx.textAlign='center';ctx.fillStyle='#fff';ctx.strokeStyle='#162827';ctx.lineWidth=3;
  const label=(e.kind===5?(marked?.name||(this.actorAssets||GAMEPLAY_ASSETS)[resourceKey]?.name||'NPC #'+e.id):this.name(e.resource))+(marked||resourceKey&&(this.actorAssets||GAMEPLAY_ASSETS)[resourceKey]?'':' · 临时标记');ctx.strokeText(label,x,y+20);ctx.fillText(label,x,y+20);
  if(e.kind===4){ctx.fillStyle='#172628';ctx.fillRect(x-28,y+25,56,5);ctx.fillStyle=e.status===1?'#777':'#e9957d';ctx.fillRect(x-28,y+25,56*Math.max(0,Math.min(1,e.hp/Math.max(1,e.max_hp))),5)}ctx.textAlign='start';
 }
 drawDrops(){if(!this.world)return;const ctx=this.ctx,c=this.v.camera;for(const d of Object.values(this.world.drops)){const p=WorldNavigation.gridToWorld(...d.cell),x=p.x-c.x,y=p.y-c.y;ctx.strokeStyle=String(d.id)===this.selectedDrop?'#fff0a0':'#ceba85';ctx.beginPath();ctx.ellipse(x,y,20,9,0,0,Math.PI*2);ctx.stroke();const idx=GAME_CATALOG.items[d.item]?.icon;if(d.kind===0&&idx!==undefined&&this.icons.complete)ctx.drawImage(this.icons,idx%32*40,Math.floor(idx/32)*40,40,40,x-20,y-34,40,40);else if(!(d.kind===1&&this.coreIcons?.draw(ctx,this.coreIcons.select(d.resource,d.variant,'ground'),x,y).ok)){ctx.fillStyle='#9bdfff';ctx.fillRect(x-6,y-12,12,12)}}}
 overlay(){for(const {selection,canvas} of this.petIconNodes)if(selection.tint==='random16_mod65535'&&canvas.isConnected)this.coreIcons.render(selection,canvas);const now=performance.now(),ctx=this.ctx,c=this.v.camera;this.hits=this.hits.filter(e=>now-e.time<1200);for(const e of this.hits){const p=this.pos(e.target);if(!p)continue;ctx.fillStyle=e.target.startsWith('4:')?'#ffe193':'#ff9b9b';ctx.font='bold 20px system-ui';ctx.fillText(e.damage?'-'+e.damage:'MISS',p.x-c.x,p.y-c.y-60-(now-e.time)/25)}}
 sceneHit(x,y,unique=false){
  if(!this.world||!this.v.live.ready)return null;
  let monster=null,best=Infinity;
  for(const e of Object.values(this.world.entities)){
   if(e.kind!==4)continue;
   const p=this.pos(e.key);
   if(!p||Math.abs(p.x-x)>=32||y<=p.y-80||y>=p.y+12)continue;
   if(unique&&monster)return null;
   if(Math.abs(p.y-y)<best){best=Math.abs(p.y-y);monster=e}
  }
  if(monster&&!unique)return monster;
  let hit=monster;
  for(const d of Object.values(this.world.drops)){
   const p=WorldNavigation.gridToWorld(...d.cell);
   if(Math.abs(p.x-x)>=24||Math.abs(p.y-y)>=30)continue;
   if(!unique)return d;
   if(hit)return null;
   hit=d;
  }
  return hit;
 }
 sceneStamp(hit){
  if(!hit)return null;
  const live=this.v.live;
  const identity=hit.kind===4?[hit.key,hit.resource,hit.entry_generation,window.memberSelectionUI?.snapshot()]:this.dropExpected(hit);
  return JSON.stringify([live.epoch,live.generation,live.entryGeneration,this.world.map,this.world.player.entity_id,identity]);
 }
 pickAt(x,y,press,uniquePress=true){
  window.combatApproachUI?.cancel?.();
  const previous=this.sceneSelection;this.sceneSelection=null;
  if(!this.world||!this.v.live.ready)return false;
  const hit=this.sceneHit(x,y),stamp=this.sceneStamp(hit);
  // A vanishing target under the pointer must not turn into a walk.
  if(press&&press!==stamp){this.note('目标已变化，请重新选择。');return true}
  if(!hit){this.generation++;return false}
  const paired=press===stamp&&previous?.stamp===stamp&&previous.generation===this.generation;
  if(hit.kind===4){this.generation++;this.chooseMonster(hit.key);this.paint()}
  else this.selectDrop(String(hit.id));
  if(press===stamp){
   if(uniquePress&&this.sceneStamp(this.sceneHit(x,y,true))===stamp)
    this.sceneSelection={stamp,paired,generation:this.generation};
   else this.note('目标重叠，仅选中。请从战斗与编组中核对目标。');
  }
  return true;
 }
 activateScene(x,y,single=false){
  const selected=this.sceneSelection;this.sceneSelection=null;
  if(!selected||(!single&&!selected.paired)||selected.generation!==this.generation||this.busy||
     this.attackFlight||this.attackUncertain||this.v.live.movementUncertain&&!this.v.live.movingPost||
     window.fireballUI?.preview)return;
  const hit=this.sceneHit(x,y,true);
  if(!hit||this.sceneStamp(hit)!==selected.stamp)return;
  const monster=hit.kind===4;
  if(monster?this.selected!==hit.key:this.selectedDrop!==String(hit.id))return;
  if(single&&monster&&window.combatApproachUI?.engage)return window.combatApproachUI.engage();
  if(this.v.live.pending?.size||this.v.live.movingPost||single&&this.world?.combat?.target)return;
  // Reuse the ordinary buttons, including their busy and preimage checks.
  const button=document.getElementById(monster?'battle-attack':'drop-pickup');
  if(!button.disabled)button.click();
 }
}
window.GameplayUI=GameplayUI;
