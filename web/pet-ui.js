(() => {
'use strict';
const copy = value => JSON.parse(JSON.stringify(value));
const equal = (a,b) => JSON.stringify(a)===JSON.stringify(b);
const POCKET_MIME='application/x-lrmm-pet-pocket-preview';
const pocketSlot=n=>Number.isInteger(n)&&n>=0&&n<20;
const terminal = new Set(['confirmed','rejected','conflict','unconfirmed']);
const actions = {pet_summon:'召唤',pet_recall:'收回',pet_pocket_move:'口袋移动／交换'};
const labels = {pending:'等待服务器完整确认{action}；发送后无法撤销。',confirmed:'服务器已确认{action}。',rejected:'服务器拒绝了本次{action}。',conflict:'{action}状态发生冲突，请同步后核对。',unconfirmed:'{action}结果未确认，请同步当前宠物状态；不会自动重发。'};
class PetUI {
 constructor(view){
  this.v=view;this.world=null;this.selection=null;this.sending=false;this.flight=null;this.setMessage('等待服务器同步');
  this.receiptEpoch=null;this.superseded=new Set();this.choiceGeneration=0;this.pocketDrag=null;this.pocketPreview=null;this.pocketDragOptions=null;
  this.el=id=>document.getElementById(id);
  this.el('pet-summon-source').onchange=()=>this.select();
  this.el('pet-summon-target').onchange=()=>this.select();
  this.el('pet-summon-confirm').onclick=()=>this.submit();
  this.el('pet-recall-source').onchange=()=>this.select('pet_recall');
  this.el('pet-recall-confirm').onclick=()=>this.submit('pet_recall');
  this.el('pet-move-source').onchange=()=>this.select('pet_pocket_move');
  this.el('pet-move-target').onchange=()=>this.select('pet_pocket_move');
  this.el('pet-move-confirm').onclick=()=>this.submit('pet_pocket_move');
  for(const kind of ['summon','recall','move'])this.el(`pet-${kind}-cancel`).onclick=()=>{this.closePocketDrag(false);this.choiceGeneration++;this.selection=null;this.setMessage(this.busy?'已关闭选择，已发送的宠物操作仍等待服务器结果。':'已取消选择，未发送请求。',this.busy?this.world?.pet_operation?.request_id:null);this.paint()};
  this.paint();
 }
 // Normal pocket dragging stages the existing selection; only submit() sends.
 configurePocketDrag(options){
  this.destroyPocketDrag();
  const element=this.el('pet-pocket-grid'),panel=this.el('pets-panel');
  this.pocketDragOptions={...options,element,panel};
  this.pocketHandlers={dragstart:e=>this.startPocketDrag(e),dragover:e=>this.overPocketDrag(e),drop:e=>this.dropPocketDrag(e)};
  for(const [type,fn]of Object.entries(this.pocketHandlers))element.addEventListener(type,fn);
  this.summonHandlers={dragover:e=>this.overSummonDrag(e),drop:e=>this.dropSummonDrag(e)};
  for(const [type,fn]of Object.entries(this.summonHandlers))options.summonElement?.addEventListener(type,fn);
  this.pocketEnd=()=>{this.pocketDrag=null;this.paint()};
  this.pocketEscape=e=>{if(e.key==='Escape'&&(this.pocketDrag||this.pocketPreview)){this.closePocketDrag();e.preventDefault()}};
  document.addEventListener('dragend',this.pocketEnd);document.addEventListener('keydown',this.pocketEscape);
  this.paintPocketDrag();
 }
 pocketDragAllowed(){
  const o=this.pocketDragOptions,gameplay=window.gameplay;
  return !!o&&!o.panel.hidden&&this.v.live.ready&&!!this.world&&gameplay?.world===this.world&&!this.gate()&&typeof o.gate==='function'&&!o.gate();
 }
 pocketDragContext(){return {world:this.world,map:this.world.map,epoch:this.v.live.epoch,stream:this.v.live.generation,generation:this.choiceGeneration,gameplayGeneration:window.gameplay.generation}}
 pocketDragCurrent(c){return this.pocketDragAllowed()&&this.current(c)&&c.map===this.world.map&&c.generation===this.choiceGeneration&&c.gameplayGeneration===window.gameplay.generation}
 pocketDragValid(d){
  return this.pocketDragCurrent(d.context)&&equal(this.world.pets?.[`1:${d.source.slot}`],d.source)&&
   (d.kind==='pet_summon'?
    this.moveSupported(d.source)&&this.sourceSupported(d.source)&&Number.isInteger(d.active)&&d.active>=0&&d.active<3&&!this.world.pets?.[`0:${d.active}`]:
    d.targetSlot===undefined?equal(this.world.pets,d.pets):equal(this.world.pets?.[`1:${d.targetSlot}`]??null,d.target));
 }
 pocketCell(e){
  const element=this.pocketDragOptions?.element,node=e.target?.closest?.('[data-slot]');
  return node&&element?.contains(node)&&/^(?:[0-9]|1[0-9])$/.test(node.dataset.slot)?Number(node.dataset.slot):null;
 }
 isPocketDrag(e){return !!this.pocketDrag&&Array.from(e.dataTransfer?.types||[]).includes(POCKET_MIME)}
 startPocketDrag(e){
  const slot=this.pocketCell(e);if(slot===null)return false;
  this.closePocketDrag(false);
  const active=document.activeElement,source=this.world?.pets?.[`1:${slot}`];
  const editing=active?.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(active?.tagName||'');
  if(!this.pocketDragAllowed()||editing||this.selection||!this.moveSupported(source)||source.slot!==slot||!e.dataTransfer){e.preventDefault();return false}
  // Do not replace the native source node while dragstart is dispatching.
  const d={context:this.pocketDragContext(),source:copy(source),pets:copy(this.world.pets),token:crypto.randomUUID()};
  this.pocketDrag=d;
  try{e.dataTransfer.setData(POCKET_MIME,d.token);e.dataTransfer.effectAllowed='move'}catch{this.pocketDrag=null;e.preventDefault();return false}
  return true;
 }
 overPocketDrag(e){
  const d=this.pocketDrag,slot=this.pocketCell(e);
  if(!d||!this.isPocketDrag(e)||!pocketSlot(slot)||!this.pocketDragValid(d)||!this.movePair(d.source,d.pets[`1:${slot}`]??null,slot))return false;
  e.preventDefault();e.dataTransfer.dropEffect='move';return true;
 }
 dropPocketDrag(e){
  const d=this.pocketDrag;this.pocketDrag=null;
  if(!d)return false;
  const slot=this.pocketCell(e);let token;
  try{token=e.dataTransfer?.getData(POCKET_MIME)}catch{return false}
  if(token!==d.token||!pocketSlot(slot)||!this.pocketDragValid(d)||!this.movePair(d.source,d.pets[`1:${slot}`]??null,slot))return false;
  e.preventDefault();
  const p={context:d.context,source:d.source,targetSlot:slot,target:copy(d.pets[`1:${slot}`]??null)};
  p.guard=()=>this.pocketPreview===p&&this.pocketDragValid(p);
  this.pocketPreview=p;
  this.selection={kind:'pet_pocket_move',world:this.world,epoch:d.context.epoch,stream:d.context.stream,source:copy(p.source),target:copy(p.target),targetSlot:slot,dragGuard:p.guard};
  this.el('pet-move-source').value=String(p.source.slot);this.el('pet-move-target').value=String(slot);
  this.setMessage('请核对整只移动或双方交换预览，再确认。');this.paint();
  if(this.pocketPreview!==p)return false;
  this.pocketDragOptions.onPreview?.();return true;
 }
 summonCell(e){
  const element=this.pocketDragOptions?.summonElement,node=e.target?.closest?.('[data-summon-slot]');
  return node&&element?.contains(node)&&/^[0-2]$/.test(node.dataset.summonSlot)?Number(node.dataset.summonSlot):null;
 }
 overSummonDrag(e){
  const d=this.pocketDrag,active=this.summonCell(e);
  if(!d||!this.isPocketDrag(e)||active===null||!this.pocketDragValid(d)||!this.sourceSupported(d.source)||this.world.pets?.[`0:${active}`])return false;
  e.preventDefault();e.dataTransfer.dropEffect='move';return true;
 }
 dropSummonDrag(e){
  const d=this.pocketDrag;this.pocketDrag=null;
  if(!d)return false;
  const active=this.summonCell(e);let token;
  try{token=e.dataTransfer?.getData(POCKET_MIME)}catch{return false}
  if(token!==d.token||active===null||!this.pocketDragValid(d)||!this.sourceSupported(d.source)||this.world.pets?.[`0:${active}`])return false;
  e.preventDefault();
  const p={kind:'pet_summon',context:d.context,source:d.source,active};
  p.guard=()=>this.pocketPreview===p&&this.pocketDragValid(p);
  this.pocketPreview=p;
  this.selection={kind:'pet_summon',world:this.world,epoch:d.context.epoch,stream:d.context.stream,pocket:p.source.slot,active,source:copy(p.source),dragGuard:p.guard};
  this.el('pet-summon-source').value=String(p.source.slot);this.el('pet-summon-target').value=String(active);
  this.setMessage('已选择宠物和空出战槽，请确认召唤。');this.paint();
  if(this.pocketPreview!==p)return false;
  this.pocketDragOptions.onSummonPreview?.();return true;
 }
 closePocketDrag(repaint=true){
  this.pocketDrag=null;const p=this.pocketPreview;this.pocketPreview=null;
  // Closing a preview never clears an already submitted flight or receipt.
  if(p&&this.selection?.dragGuard===p.guard&&!this.selection.request_id)this.selection=null;
  if(repaint)this.paint();
 }
 validatePocketDrag(){
  if(this.pocketDrag&&!this.pocketDragValid(this.pocketDrag))this.pocketDrag=null;
  const p=this.pocketPreview;
  if(p&&(!this.pocketDragValid(p)||this.selection?.dragGuard!==p.guard))this.closePocketDrag(false);
 }
 paintPocketDrag(){
  this.validatePocketDrag();
  const o=this.pocketDragOptions;if(!o)return;
  const ready=this.pocketDragAllowed();
  for(const node of o.element.querySelectorAll('[data-slot]')){
   const slot=Number(node.dataset.slot),pet=this.world?.pets?.[`1:${slot}`];
   node.draggable=ready&&this.moveSupported(pet)&&pet.slot===slot;
  }
  for(const node of o.summonElement?.querySelectorAll('[data-summon-slot]')||[]){
   const value=node.dataset.summonSlot,active=Number(value),valid=/^[0-2]$/.test(value),pet=this.world?.pets?.[`0:${active}`];
   node.textContent=valid?`出战槽 ${active+1} · ${pet?(pet.name||'宠物 #'+pet.resource):'空'}`:'无效出战槽';
   node.setAttribute('aria-disabled',String(!ready||!valid||!!pet));
   node.classList.toggle('selected',valid&&this.selection?.kind==='pet_summon'&&this.selection.active===active&&this.validSelection());
  }
 }
 destroyPocketDrag(){
  this.closePocketDrag(false);
  const o=this.pocketDragOptions;
  if(o){
   for(const [type,fn]of Object.entries(this.pocketHandlers))o.element.removeEventListener(type,fn);
   for(const [type,fn]of Object.entries(this.summonHandlers))o.summonElement?.removeEventListener(type,fn);
   document.removeEventListener('dragend',this.pocketEnd);document.removeEventListener('keydown',this.pocketEscape);
   for(const node of o.element.querySelectorAll('[data-slot]'))node.draggable=false;
  }
  this.pocketDragOptions=null;
 }
 get busy(){return this.sending||['pending','conflict','unconfirmed'].includes(this.world?.pet_operation?.status)}
 setMessage(message,requestId=null){this.message=message;this.messageRequestId=requestId}
 current(c){return this.world===c.world&&this.v.live.epoch===c.epoch&&this.v.live.generation===c.stream}
 sourceSupported(p){return p?.storage===1&&Number.isInteger(p.slot)&&p.slot>=0&&p.slot<20&&Number.isSafeInteger(p.generation)&&p.generation>0&&p.variant===0&&Number.isInteger(p.equipment_slots)&&p.equipment_slots>=0&&p.equipment_slots<=3&&Number.isInteger(p.hp)&&p.hp>=0&&p.hp<=65535&&p.status!==1}
 recallSupported(p){return p?.storage===0&&Number.isInteger(p.slot)&&p.slot>=0&&p.slot<3&&Number.isSafeInteger(p.generation)&&p.generation>0&&[0,1].includes(p.variant)&&Number.isInteger(p.equipment_slots)&&p.equipment_slots>=0&&p.equipment_slots<=3}
 moveSupported(p){
  return p?.storage===1&&Number.isInteger(p.slot)&&p.slot>=0&&p.slot<20&&Number.isSafeInteger(p.generation)&&p.generation>0&&[0,1].includes(p.variant)&&Number.isInteger(p.equipment_slots)&&p.equipment_slots>=0&&p.equipment_slots<=3&&p.provenance==='packet'&&p.projection_revision===0&&p.stats_current===true&&p.origin?.storage===1&&p.origin.slot===p.slot&&typeof p.origin.record_hex==='string'&&/^[0-9a-f]{240}$/i.test(p.origin.record_hex)&&p.record_hex===p.origin.record_hex;
 }
 moveDistinct(a,b){
  // Same non-time bytes cannot distinguish a swap from a failed refresh.
  const key=p=>{const hex=p.origin.record_hex.toLowerCase();return hex.slice(4,184)+hex.slice(200,208)+hex.slice(216,220)+hex.slice(228,232)};
  return key(a)!==key(b);
 }
 movePair(source,target,slot){return this.moveSupported(source)&&source.slot!==slot&&(!target||(this.moveSupported(target)&&target.slot===slot&&this.moveDistinct(source,target)))}
 firstPocket(){for(let slot=0;slot<20;slot++)if(!this.world?.pets?.[`1:${slot}`])return slot;return null}
 gate(){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图同步';
  if(!Number.isInteger(p?.hp)||!Number.isInteger(p?.max_hp)||p.hp<=0||p.hp>p.max_hp||p.status===1)return '角色未处于可操作的存活状态';
  if(this.busy)return this.sending||this.world?.pet_operation?.status==='pending'?'正在等待宠物操作结果':'请同步当前连接并核对宠物状态';
  if((window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||window.petHealUI?.busy||window.fireballUI?.busy||(window.monsterStunUI?.busy||window.petStatItemUI?.busy))||window.skillLearningUI?.busy||window.questActionUI?.busy))return '请先结束当前角色或技能操作';
  if((window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy))return '请等待装备结果同步';
  if(['pending','conflict','unconfirmed'].includes(w.inventory_operation?.status)||w.skill_operation?.status==='pending'||w.shop_operation?.status==='pending'||Object.keys(w.pickup_pending||{}).length||this.v.live.pending?.size||w.combat?.target||window.npcUI?.flow?.pending||window.npcUI?.flow?.uncertain||window.shopUI?.locked()||window.inventoryTransferUI?.locked()||window.npcUI?.busy||window.gameplay?.busy)return '请先结束当前操作并等待状态同步';
  return '';
 }
 validSelection(){
  const s=this.selection;
  if(!s||!this.current(s)||(s.dragGuard&&!s.dragGuard()))return false;
  if(s.kind==='pet_pocket_move')return this.movePair(s.source,s.target,s.targetSlot)&&equal(this.world.pets?.[`1:${s.source.slot}`],s.source)&&equal(this.world.pets?.[`1:${s.targetSlot}`]??null,s.target);
  if(s.kind==='pet_recall')return this.recallSupported(s.source)&&s.source.slot===s.active&&equal(this.world.pets?.[`0:${s.active}`],s.source)&&this.firstPocket()!==null;
  return this.sourceSupported(s.source)&&equal(this.world.pets?.[`1:${s.pocket}`],s.source)&&!this.world.pets?.[`0:${s.active}`];
 }
 select(kind='pet_summon'){
  if(this.gate())return;
  this.closePocketDrag(false);this.choiceGeneration++;
  if(kind==='pet_pocket_move'){
   this.selection=null;const source=this.el('pet-move-source').value,target=this.el('pet-move-target').value;
   if(/^(?:[0-9]|1[0-9])$/.test(source)&&/^(?:[0-9]|1[0-9])$/.test(target)){
    const row=this.world.pets?.[`1:${source}`],targetSlot=Number(target),other=this.world.pets?.[`1:${target}`]??null;
    if(row?.slot===Number(source)&&this.movePair(row,other,targetSlot))this.selection={kind,world:this.world,epoch:this.v.live.epoch,stream:this.v.live.generation,source:copy(row),target:copy(other),targetSlot};
   }
   this.setMessage(this.selection?'请核对整只移动或双方交换预览，再确认。':'请选择不同的口袋槽；双方须有完整原始记录，不能只凭时效区分。');this.paint();return;
  }
  if(kind==='pet_recall'){
   this.selection=null;const value=this.el('pet-recall-source').value,active=Number(value),row=this.world.pets?.[`0:${active}`],pocket=this.firstPocket();
   if(/^[0-2]$/.test(value)&&this.recallSupported(row)&&row.slot===active&&pocket!==null)this.selection={kind,world:this.world,epoch:this.v.live.epoch,stream:this.v.live.generation,pocket,active,source:copy(row)};
   this.setMessage(this.selection?'已选择出战宠物，请确认收回。':pocket===null?'口袋已满，无法收回；请先腾出空位。':'请选择可收回的出战宠物。');this.paint();return;
  }
  const source=this.el('pet-summon-source').value,target=this.el('pet-summon-target').value;
  this.selection=null;
  if(/^(?:[0-9]|1[0-9])$/.test(source)&&/^[0-2]$/.test(target)){
   const pocket=Number(source),active=Number(target),row=this.world.pets?.[`1:${pocket}`];
   if(this.sourceSupported(row)&&!this.world.pets?.[`0:${active}`])this.selection={kind,world:this.world,epoch:this.v.live.epoch,stream:this.v.live.generation,pocket,active,source:copy(row)};
  }
  this.setMessage(this.selection?'已选择宠物和空出战槽，请确认召唤。':'请选择可召唤的口袋宠物和空出战槽。');this.paint();
 }
 sync(state){
  this.closePocketDrag(false);this.choiceGeneration++;
  const sameEpoch=this.receiptEpoch===this.v.live.epoch;
  if(!sameEpoch){this.superseded.clear();this.receiptEpoch=this.v.live.epoch;}
  const flight=this.flight,keep=flight&&flight.epoch===this.v.live.epoch,old=sameEpoch?this.world?.pet_operation:null;
  this.world=state?.world||null;this.selection=null;this.sending=!!keep;
  if(this.world&&(keep||(sameEpoch&&this.world.pet_operation))){
   const incoming=this.world.pet_operation;
   this.world.pet_operation=old?copy(old):null;
   if(incoming)this.apply(incoming);
  }
  if(!keep)this.flight=null;
  this.setMessage('请选择宠物进行召唤、收回或口袋移动／交换。');this.paint();
 }
 clear(){this.closePocketDrag(false);this.choiceGeneration++;this.world=null;this.selection=null;this.sending=false;this.flight=null;this.receiptEpoch=null;this.superseded.clear();this.setMessage('等待服务器同步');this.paint()}
 event(e){
  if(e.epoch===undefined||e.epoch===this.v.live.epoch){
   if(e.type==='phase'&&e.phase!=='online')this.closePocketDrag(false);
   if(e.type==='owner_pets'||e.type==='pet_snapshot')this.pocketDrag=null;
  }
  if(e.type==='phase'&&e.phase!=='online'){this.selection=null;this.paint();return}
  if(e.type==='pet_operation'){
   if(e.epoch!==this.v.live.epoch||e.operation?.epoch!==e.epoch||!this.world)return;
   this.apply(e.operation);this.paint();return;
  }
  if(e.type==='owner_pets'&&!this.validSelection())this.selection=null;
  this.paint();
 }
 apply(op){
  if(!this.world||!op||typeof op!=='object'||Array.isArray(op)||typeof op.kind!=='string'||!Object.hasOwn(actions,op.kind)||!Number.isSafeInteger(op.epoch)||op.epoch<0||op.epoch!==this.v.live.epoch||typeof op.status!=='string'||!Object.hasOwn(labels,op.status)||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!Number.isSafeInteger(op.source_generation)||op.source_generation<=0)return false;
  const move=op.kind==='pet_pocket_move',slot=(n,max)=>Number.isInteger(n)&&n>=0&&n<max;
  if(move){
   if(!slot(op.source_slot,20)||!slot(op.target_slot,20)||op.source_slot===op.target_slot||!(op.target_generation===null||(Number.isSafeInteger(op.target_generation)&&op.target_generation>0))||op.status==='rejected'||Object.hasOwn(op,'pocket_slot')||Object.hasOwn(op,'active_slot'))return false;
  }else if(!slot(op.pocket_slot,20)||!slot(op.active_slot,3)||['source_slot','target_slot','target_generation'].some(key=>Object.hasOwn(op,key)))return false;
  // Recall's first server receipt fixes its preview destination. Move metadata
  // is fixed at selection, including the target's generation (or empty null).
  const old=this.world.pet_operation,flight=this.flight,provisional=flight?.request_id===op.request_id&&!flight.receiptReceived;
  // HTTP may finish A before its SSE arrives. Once B supersedes A, late A
  // events/snapshots must not replace B, even after B's HTTP pending returns.
  if(this.superseded.has(op.request_id))return false;
  if(flight?.request_id===op.request_id){
   if(flight.kind!==op.kind||flight.source.generation!==op.source_generation)return false;
   if(move?(flight.source.slot!==op.source_slot||flight.targetSlot!==op.target_slot||(flight.target?.generation??null)!==op.target_generation):(flight.active!==op.active_slot||(op.kind==='pet_summon'&&flight.pocket!==op.pocket_slot)))return false;
  }
  if(old?.request_id===op.request_id){
   if(old.kind!==op.kind||old.source_generation!==op.source_generation)return false;
   if(move?['source_slot','target_slot','target_generation'].some(key=>old[key]!==op[key]):(old.active_slot!==op.active_slot||(old.pocket_slot!==op.pocket_slot&&(op.kind==='pet_summon'||!provisional))))return false;
   if(terminal.has(old.status)){this.finishFlight(old);return true;}
  }
  if(this.flight?.request_id===op.request_id)this.flight.receiptReceived=true;
  if(old?.request_id&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.world.pet_operation=copy(op);this.finishFlight(op);return true;
 }
 finishFlight(op){
  // HTTP pending may already have released flight. Retain feedback ownership
  // until its own known result, without clearing a newer choice or sync hint.
  if(['confirmed','rejected'].includes(op.status)&&this.messageRequestId===op.request_id)this.setMessage('');
  if(this.flight?.request_id===op.request_id&&terminal.has(op.status)){
   this.flight=null;this.sending=false;this.selection=null;
  }
 }
 async submit(kind='pet_summon'){
  if(this.gate()||!this.validSelection()||this.selection.kind!==kind){this.setMessage('宠物或目标槽已变化，请重新选择。',this.busy?this.world?.pet_operation?.request_id:null);this.paint();return}
  const s=this.selection,id=crypto.randomUUID(),move=kind==='pet_pocket_move',body={epoch:s.epoch,request_id:id,expected_source:copy(s.source)};
  if(move)Object.assign(body,{source_slot:s.source.slot,target_slot:s.targetSlot,expected_target:copy(s.target)});
  else body.active_slot=s.active;
  if(kind==='pet_summon')Object.assign(body,{pocket_slot:s.pocket,expected_target:null});
  const previousOperation=this.world.pet_operation||null;
  if(previousOperation?.request_id)this.superseded.add(previousOperation.request_id);
  const pending={kind,request_id:id,source_generation:s.source.generation,epoch:s.epoch,status:'pending',...(move?{source_slot:s.source.slot,target_slot:s.targetSlot,target_generation:s.target?.generation??null}:{pocket_slot:s.pocket,active_slot:s.active})};
  let refreshStarted=false;
  s.request_id=id;s.receiptReceived=false;
  this.flight=s;this.sending=true;this.world.pet_operation=pending;this.setMessage(this.message,id);this.paint();
  try{
   const result=await this.v.live.post(move?'/api/pets/move':kind==='pet_recall'?'/api/pets/recall':'/api/pets/summon',body);
   if(!this.current(s))return;
   if(this.world.pet_operation?.request_id===id&&(result?.kind!==kind||result?.request_id!==id||!this.apply(result)))throw Error('Invalid pet operation receipt');
   // A terminal HTTP receipt can clear flight before finally; update controls
   // now as well as on SSE, without waiting for a duplicate server event.
   this.paint();
  }catch(error){
   if(!this.current(s)||this.world.pet_operation?.request_id!==id||terminal.has(this.world.pet_operation.status))return;
   if(error.serverRejected){this.world.pet_operation=previousOperation;this.setMessage('网关未提交'+actions[kind]+'：'+error.message)}
   else{this.apply({...this.world.pet_operation,status:'unconfirmed'});this.setMessage('请求未取得完整确认，正在同步当前状态。')}
   this.paint();
   try{refreshStarted=true;await this.v.live.refresh()}catch{
    if(this.current(s)&&this.world.pet_operation?.request_id===id&&this.world.pet_operation.status==='unconfirmed'){
     this.setMessage('同步未完成，请使用“同步当前连接”核对；不要重复提交。');this.paint();
    }
   }
  }finally{
   if(this.flight===s){
    this.flight=null;this.sending=false;this.selection=null;
    if(!refreshStarted&&!this.current(s)&&this.world&&this.v.live.epoch===s.epoch){
     if(this.world.pet_operation?.request_id===id&&this.world.pet_operation.status==='pending')this.apply({...this.world.pet_operation,status:'unconfirmed'});
     try{await this.v.live.refresh()}catch{if(this.v.live.epoch===s.epoch&&this.v.live.generation===s.stream)this.setMessage('同步未完成，请核对宠物状态后再操作。')}
    }
    this.paint();
   }
  }
 }
 paint(){
  this.validatePocketDrag();
  const source=this.el('pet-summon-source'),target=this.el('pet-summon-target'),keepSource=source.value,keepTarget=target.value;
  const option=(value,text)=>({value,textContent:text,disabled:false});
  // Re-evaluate availability every time. Change the DOM only for changed rows.
  const update=(node,rows)=>{
   const signature=JSON.stringify(rows);
   if(node.petRows===signature)return;
   node.replaceChildren(...rows.map(row=>Object.assign(document.createElement('option'),row)));
   node.petRows=signature;
  };
  const sourceRows=[option('','请选择宠物')];
  for(let slot=0;slot<20;slot++){const p=this.world?.pets?.[`1:${slot}`];if(!p)continue;const o=option(String(slot),`槽 ${slot} · ${p.name||'宠物 #'+p.resource} · Lv.${p.level??'?'} · HP ${p.hp}/${p.max_hp}`);o.disabled=!this.sourceSupported(p);sourceRows.push(o)}
  update(source,sourceRows);
  const targetRows=[option('','请选择空出战槽')];
  for(let slot=0;slot<3;slot++){const p=this.world?.pets?.[`0:${slot}`],o=option(String(slot),`出战槽 ${slot+1}${p?' · 已占用':' · 空'}`);o.disabled=!!p;targetRows.push(o)}
  update(target,targetRows);
  source.value=keepSource;target.value=keepTarget;
  const reason=this.gate();source.disabled=target.disabled=!!reason;
  const recall=this.el('pet-recall-source'),keepRecall=recall.value;
  const recallRows=[option('','请选择出战宠物')];
  for(let slot=0;slot<3;slot++){const p=this.world?.pets?.[`0:${slot}`];if(!p)continue;const o=option(String(slot),`出战槽 ${slot+1} · ${p.name||'宠物 #'+p.resource} · Lv.${p.level??'?'} · HP ${p.hp}/${p.max_hp} · 经验 ${p.experience??'?'} / ${p.next_experience??'?'}`);o.disabled=!this.recallSupported(p);recallRows.push(o)}
  update(recall,recallRows);
  recall.value=keepRecall;const pocket=this.firstPocket();recall.disabled=!!reason||pocket===null;
  const moveSource=this.el('pet-move-source'),moveTarget=this.el('pet-move-target'),keepMoveSource=moveSource.value,keepMoveTarget=moveTarget.value;
  const petName=p=>p.name||'宠物 #'+p.resource;
  const moveSourceRows=[option('','请选择源宠物')];
  for(let slot=0;slot<20;slot++){const p=this.world?.pets?.[`1:${slot}`];if(!p)continue;const supported=this.moveSupported(p),o=option(String(slot),`槽 ${slot} · ${petName(p)} · HP ${p.hp}/${p.max_hp}${supported?'':' · 待完整记录'}`);o.disabled=!supported;moveSourceRows.push(o)}
  update(moveSource,moveSourceRows);
  moveSource.value=keepMoveSource;
  const selectedSource=this.world?.pets?.[`1:${moveSource.value}`];
  const moveTargetRows=[option('','请选择目标口袋槽')];
  for(let slot=0;slot<20;slot++){const p=this.world?.pets?.[`1:${slot}`],o=option(String(slot),`槽 ${slot} · ${p?petName(p)+'（交换）':'空（整只移动）'}`);o.disabled=!this.movePair(selectedSource,p,slot);moveTargetRows.push(o)}
  update(moveTarget,moveTargetRows);
  moveTarget.value=keepMoveTarget;moveSource.disabled=!!reason;moveTarget.disabled=!!reason||!this.moveSupported(selectedSource);
  const choice=this.selection?.kind==='pet_pocket_move'&&this.validSelection()?this.selection:null;
  this.el('pet-move-preview').textContent=choice?(choice.target?`交换双方：槽 ${choice.source.slot}「${petName(choice.source)}」→ 槽 ${choice.targetSlot}；槽 ${choice.targetSlot}「${petName(choice.target)}」→ 槽 ${choice.source.slot}。`:`整只移动：槽 ${choice.source.slot}「${petName(choice.source)}」→ 空口袋槽 ${choice.targetSlot}。`):'选择源与目标后显示整只移动或交换双方的预览；未确认不会发送。';
  this.el('pet-move-confirm').textContent=choice?.target?'确认交换双方':'确认整只移动';
  for(const action of ['summon','recall','move']){
   const kind=action==='move'?'pet_pocket_move':`pet_${action}`;
   this.el(`pet-${action}-confirm`).disabled=!!reason||!this.validSelection()||this.selection?.kind!==kind;
   this.el(`pet-${action}-cancel`).disabled=this.selection?.kind!==kind;
  }
  const op=this.world?.pet_operation,operationLabel=Object.hasOwn(actions,op?.kind||'')?(labels[op.status]||'').replace('{action}',actions[op.kind]):'';
  const status=[operationLabel,reason,(!reason||/^(网关未提交|同步未完成)/.test(this.message))?this.message:''].filter(Boolean).join(' ');
  this.el('pet-summon-status').textContent=status;
  this.el('pet-recall-status').textContent=status;
  this.el('pet-move-status').textContent=status;
  this.el('pet-recall-preview').textContent=this.world?.pets_snapshot_complete!==true?'等待口袋同步。':pocket===null?'口袋已满（20/20），无法收回。':`当前首空口袋槽 ${pocket}（预览）；实际位置由服务器决定，收到完整确认前不代表收回成功。`;
  window.gameplay?.paint();window.shopUI?.paint();window.npcUI?.paint();window.inventoryTransferUI?.paint();this.paintPocketDrag();
 }
}
PetUI.POCKET_MIME=POCKET_MIME;
window.PetUI=PetUI;
})();
