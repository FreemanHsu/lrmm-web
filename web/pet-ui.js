(() => {
'use strict';
const copy = value => JSON.parse(JSON.stringify(value));
const equal = (a,b) => JSON.stringify(a)===JSON.stringify(b);
const POCKET_MIME='application/x-lrmm-pet-pocket-preview';
const pocketSlot=n=>Number.isInteger(n)&&n>=0&&n<20;
const u16=n=>Number.isInteger(n)&&n>=0&&n<=65535;
const stat=n=>u16(n)?n:'?';
const inactive=p=>p.variant===1||p.status===1;
const plainLeft=e=>e.button===0&&!e.shiftKey&&!e.ctrlKey&&!e.metaKey&&!e.altKey;
const editing=()=>document.activeElement?.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName||'');
const petName=p=>p.name||window.gameplay?.name?.(p.resource)||'宠物 #'+p.resource;
// Display only. [main, sub, result] mirrors gateway/pet_synthesis_recipes.py
// (checked by test_pet_recipe_hints.py). It never participates in a query.
const recipePairs=[
 [29,208,33],[77,327,196],[101,341,181],[208,21,269],[208,195,269],
 [208,213,69],[208,249,69],[208,272,269],[258,208,272],
 [2,85,53],[194,213,29],[194,216,29],[258,249,259],[257,216,259],
 [197,193,137],[236,227,240],[213,215,263],[121,216,227],[197,57,137],
 [121,245,227],[25,121,29],
 [194,220,33],[65,214,69],[65,101,69],[101,29,181],[101,259,185],
 [101,247,185],[101,214,221],[101,33,223],[29,220,263],[29,272,263],
 [194,258,263],[65,29,269],[257,220,272],[258,195,272]
];
const recipePet=(p,slot)=>p?.storage===1&&p.slot===slot&&pocketSlot(slot)&&
 Number.isSafeInteger(p.generation)&&p.generation>0&&u16(p.resource)&&p.resource>0;
function recipeHints(game,selected){
 const rows=[],label=p=>`${p.slot} ${game.name(p.resource)}${inactive(p)?'（待复活）':''}`;
 const sexKnown=p=>p.sex===0||p.sex===1;
 for(const [main,sub,result] of recipePairs){
  if(main!==selected.resource&&sub!==selected.resource)continue;
  for(let slot=0;slot<20;slot++){
   const other=game.world.pets[`1:${slot}`];
   if(slot===selected.slot||!recipePet(other,slot))continue;
   const [a,b]=main===selected.resource?[selected,other]:[other,selected];
   if(a.resource!==main||b.resource!==sub)continue;
   const sex=!sexKnown(a)||!sexKnown(b)?'性别未知':a.sex===b.sex?'同性':'异性';
   rows.push({slot,sex,text:`主槽 ${label(a)} ＋ 副槽 ${label(b)} → ${game.name(result)} · ${sex}`});
  }
 }
 rows.sort((a,b)=>(b.sex==='异性')-(a.sex==='异性')||a.slot-b.slot);
 return rows.map(row=>row.text);
}
// Generation numbers restart on entry. Compare the displayed object with
// the live roster and its independent motion binding before showing values.
function petStatus(p,game=window.gameplay){
 const ui=window.petUI,live=game?.v?.live??ui?.v?.live,w=game?.world??ui?.world;
 const key=p.storage+':'+p.slot,slot=p.slot+1;
 if(ui?.rosterCurrent&&(!ui.rosterCurrent()||ui.world!==w||w.pets?.[key]!==p))return null;
 if(p.storage===1&&inactive(p))return {text:'核心待复活'};
 const active=p.storage===0,m=active&&live?.motion?.get(slot);
 let positionPending=false;
 if(active&&(live?.mode==='standalone'||Number.isSafeInteger(live?.ownerRevision))){
  const row=live.ownerPets?.[key];
  if(!live.ready||w?.pets_snapshot_complete!==true||!Number.isSafeInteger(live.ownerRevision)||w.pet_roster_revision!==live.ownerRevision||
     w.pets?.[key]!==p||!Number.isInteger(p.slot)||p.slot<0||p.slot>2||
     !Number.isSafeInteger(p.generation)||p.generation<1||!u16(p.resource)||!p.resource||
     !row||!['storage','slot','generation','resource','projection_revision','stats_current','hp','max_hp'].every(k=>row[k]===p[k])||
     ![10,11,12,13].every(i=>row.stats?.[i]===p.stats?.[i])||
     m&&(m.slot!==slot||m.generation!==p.generation))return null;
  positionPending=!m||m.position_valid!==true||m.position_requires_resync===true||
   m.position_source==='owner_projection'||m.position_source==='pet_attack'||
   ![m.cell,m.target].every(cell=>Array.isArray(cell)&&cell.length===2&&cell.every(n=>u16(n)&&n<=255))||
   m.cell.some((n,i)=>n!==m.target[i]);
 }
 const s=p.stats;
 if(p.stats_current!==true||!Array.isArray(s)||s.length!==14||!s.every(u16)||
    s[10]!==p.hp||s[12]!==p.max_hp||p.hp>p.max_hp||s[11]>s[13])return null;
 return {hp:s[10],mp:s[11],maxHP:s[12],maxMP:s[13],positionPending,
  text:`HP ${s[10]}/${s[12]} · MP ${s[11]}/${s[13]}`+(positionPending?' · 位置待确认':'')+
   (p.storage===1&&p.variant===0&&p.hp===0?' · 无需复活，召唤后请先核对生命':'')};
}
function vitals(p){return petStatus(p)?.text??'HP / MP 待同步'}
// B6 carries cumulative XP. B8 supplies thresholds independently, so a
// transient out-of-range reading cannot establish a percentage or a level.
function growth(p){
 const valid=s=>typeof s==='string'&&/^(0|[1-9]\d{0,19})$/.test(s)&&(s.length<20||s<='18446744073709551615');
 const values=[p.base_experience,p.experience,p.next_experience];
 if(!values.every(valid))return {label:'经验进度待同步'};
 const [base,xp,next]=values.map(BigInt);
 if(next<=base||xp<base||xp>=next)return {label:`累计经验 ${xp} · 进度待同步`};
 const percent=Number((xp-base)*100n/(next-base));
 return {percent,label:`本级 ${percent}% · 升级还需 ${next-xp} 经验`};
}
const terminal = new Set(['confirmed','rejected','conflict','unconfirmed']);
const actions = {pet_summon:'召唤',pet_recall:'收回',pet_pocket_move:'口袋移动／交换'};
const labels = {pending:'等待服务器完整确认{action}；发送后无法撤销。',confirmed:'服务器已确认{action}。',rejected:'服务器拒绝了本次{action}。',conflict:'{action}状态发生冲突，请同步后核对。',unconfirmed:'{action}结果未确认，请同步当前宠物状态；不会自动重发。'};
class PetUI {
 constructor(view){
  this.v=view;this.world=null;this.selection=null;this.sending=false;this.flight=null;this.setMessage('等待服务器同步');
  this.receiptEpoch=null;this.superseded=new Set();this.choiceGeneration=0;this.pocketDrag=null;this.pocketPreview=null;this.pocketDragOptions=null;
  this.growthRows=[];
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
 // A pocket-to-pocket drop still previews a move/swap. Direct deployment
 // gestures share submit(), including its recheck, flight and receipt lock.
 configurePocketDrag(options){
  this.destroyPocketDrag();
  const element=this.el('pet-pocket-grid'),panel=this.el('pets-panel');
  this.pocketDragOptions={...options,element,panel};
  this.pocketHandlers={
   click:e=>{
    this.paint();
    if(e?.detail!==2){
     this.recallClick=null;
     const slot=e&&this.pocketCell(e);
     this.firstClick=e?.detail===1&&plainLeft(e)&&!editing()&&slot!==null&&
      window.gameplay.selectedPet===`1:${slot}`?this.careContext:null;
    }else if(!plainLeft(e))this.firstClick=null;
   },
   dblclick:e=>this.summonFirstFree(e),
   dragstart:e=>this.startPocketDrag(e),dragover:e=>this.overPocketDrag(e),drop:e=>this.dropPocketDrag(e)
  };
  this.coreGuide=document.createElement('p');this.coreGuide.id='pet-core-guide';
  this.el('pet-pocket-status').after?.(this.coreGuide);
  this.rosterResult=document.createElement('p');this.rosterResult.id='pet-roster-result';
  this.rosterResult.setAttribute('role','status');
  this.el('pet-summon-drag-help').after?.(this.rosterResult);
  this.care=document.createElement('div');this.care.id='pet-care';
  this.el('pet-detail').after?.(this.care);
  this.recipes=document.createElement('div');this.recipes.id='pet-recipe-hints';
  this.care.after?.(this.recipes);
  for(const [type,fn]of Object.entries(this.pocketHandlers))element.addEventListener(type,fn);
  this.summonHandlers={
   dragover:e=>this.overSummonDrag(e),dragleave:()=>this.markSummonSlot(null),drop:e=>this.dropSummonDrag(e),
   click:e=>this.rememberRecall(e),dblclick:e=>this.recallActive(e)
  };
  for(const [type,fn]of Object.entries(this.summonHandlers))options.summonElement?.addEventListener(type,fn);
  this.pocketEnd=()=>{this.pocketDrag=null;this.markSummonSlot(null);this.paint()};
  this.cancelGesture=()=>{this.firstClick=null;this.recallClick=null;this.pocketDrag=null;this.markSummonSlot(null)};
  this.pocketEscape=e=>{if(e.key==='Escape'){
   if(this.pocketDrag||this.pocketPreview){this.closePocketDrag();e.preventDefault()}
   else this.cancelGesture();
  }};
  window.addEventListener?.('blur',this.cancelGesture);
  this.pocketVisibility=()=>{this.cancelGesture();this.paintRecipeHints()};
  document.addEventListener('visibilitychange',this.pocketVisibility);
  document.addEventListener('focusin',this.cancelGesture);
  document.addEventListener('dragend',this.pocketEnd);document.addEventListener('keydown',this.pocketEscape);
  this.paintPocketDrag();
 }
 pocketDragAllowed(){
  const o=this.pocketDragOptions,gameplay=window.gameplay;
  return !!o&&!o.panel.hidden&&!document.hidden&&this.v.live.ready&&!!this.world&&gameplay?.world===this.world&&!this.gate()&&typeof o.gate==='function'&&!o.gate();
 }
 pocketDragContext(){return {world:this.world,map:this.world.map,owner:this.world.player?.entity_id,epoch:this.v.live.epoch,stream:this.v.live.generation,generation:this.choiceGeneration,gameplayGeneration:window.gameplay.generation}}
 pocketContextCurrent(c){return this.current(c)&&c.map===this.world.map&&c.owner===this.world.player?.entity_id&&c.generation===this.choiceGeneration&&c.gameplayGeneration===window.gameplay.generation}
 pocketDragCurrent(c){return this.pocketDragAllowed()&&this.pocketContextCurrent(c)}
 pocketDragValid(d){
  if(d.kind==='pet_recall')return this.pocketDragCurrent(d.context)&&
   this.firstPocket()===d.pocket&&equal(this.world.pets?.[`0:${d.active}`],d.source);
  return this.pocketDragCurrent(d.context)&&equal(this.world.pets?.[`1:${d.source.slot}`],d.source)&&
   (d.kind==='pet_summon'?
    (d.detailKey?window.gameplay.selectedPet===d.detailKey:this.moveSupported(d.source))&&
    this.sourceSupported(d.source)&&Number.isInteger(d.active)&&d.active>=0&&d.active<3&&!this.world.pets?.[`0:${d.active}`]:
    d.targetSlot===undefined?equal(this.world.pets,d.pets):equal(this.world.pets?.[`1:${d.targetSlot}`]??null,d.target));
 }
 pocketCell(e){
  const element=this.pocketDragOptions?.element,node=e.target?.closest?.('[data-slot]');
  return node&&element?.contains(node)&&/^(?:[0-9]|1[0-9])$/.test(node.dataset.slot)?Number(node.dataset.slot):null;
 }
 isPocketDrag(e){return !!this.pocketDrag&&Array.from(e.dataTransfer?.types||[]).includes(POCKET_MIME)}
 summonFirstFree(e){
  const context=this.firstClick;this.firstClick=null;
  if(!plainLeft(e)||editing()||!context||
     context!==this.careContext||this.pocketDrag||!this.pocketDragAllowed())return;
  const slot=this.pocketCell(e);
  if(slot===null||window.gameplay.selectedPet!==`1:${slot}`)return;
  context.summonFirst?.();
 }
 startPocketDrag(e){
  const slot=this.pocketCell(e);if(slot===null)return false;
  this.closePocketDrag(false);
  const source=this.world?.pets?.[`1:${slot}`];
  if(!this.pocketDragAllowed()||editing()||this.selection||!this.moveSupported(source)||source.slot!==slot||!e.dataTransfer){e.preventDefault();return false}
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
 rememberRecall(e){
  if(e.detail===2&&plainLeft(e))return;
  this.recallClick=null;this.firstClick=null;
  if(e.detail!==1||!plainLeft(e)||editing()||this.selection||this.pocketDrag||!this.pocketDragAllowed())return;
  const active=this.summonCell(e),pocket=this.firstPocket(),source=this.world.pets?.[`0:${active}`];
  if(active===null||!this.recallSupported(source)||source.slot!==active)return;
  window.gameplay.selectedPet=`0:${active}`;window.gameplay.petDetail();this.paintPocketDrag();
  if(pocket===null)return;
  this.recallClick={kind:'pet_recall',context:this.pocketDragContext(),active,pocket,source:copy(source)};
 }
 recallActive(e){
  const p=this.recallClick;this.recallClick=null;
  if(!p||!plainLeft(e)||this.summonCell(e)!==p.active||window.gameplay.selectedPet!==`0:${p.active}`)return;
  this.deploy(p);
 }
 markSummonSlot(node){
  if(this.dropTarget===node)return;
  this.dropTarget?.classList.toggle('pet-drop',false);
  this.dropTarget=node;
  node?.classList.toggle('pet-drop',true);
 }
 overSummonDrag(e){
  const d=this.pocketDrag,active=this.summonCell(e);
  if(!d||!this.isPocketDrag(e)||active===null||!this.pocketDragValid(d)||!this.sourceSupported(d.source)||this.world.pets?.[`0:${active}`]){
   this.markSummonSlot(null);return false;
  }
  this.markSummonSlot(e.target.closest('[data-summon-slot]'));
  e.preventDefault();e.dataTransfer.dropEffect='move';return true;
 }
 dropSummonDrag(e){
  const d=this.pocketDrag;this.pocketDrag=null;this.markSummonSlot(null);
  if(!d)return false;
  const active=this.summonCell(e);let token;
  try{token=e.dataTransfer?.getData(POCKET_MIME)}catch{return false}
  if(token!==d.token||active===null||!this.pocketDragValid(d)||!this.sourceSupported(d.source)||this.world.pets?.[`0:${active}`])return false;
  e.preventDefault();
  return this.deploy({kind:'pet_summon',context:d.context,source:d.source,active});
 }
 deploy(p){
  if(editing()||this.selection||this.pocketDrag||!this.pocketDragValid(p))return false;
  const {context,kind,source,active}=p,recall=kind==='pet_recall';
  // A terminal HTTP response can precede the roster update. A confirmed
  // source generation has already left the slot and cannot be sent again.
  const last=this.world.pet_operation;
  if(last?.kind===kind&&last.source_generation===source.generation&&
     last.status==='confirmed'&&last.epoch===context.epoch)return false;
  const pocket=recall?p.pocket:source.slot;
  this.selection={kind,world:this.world,epoch:context.epoch,stream:context.stream,
   active,pocket,source:copy(source),dragGuard:()=>this.pocketDragValid(p)};
  if(recall)this.el('pet-recall-source').value=String(active);
  else{
   this.el('pet-summon-source').value=String(pocket);
   this.el('pet-summon-target').value=String(active);
  }
  this.setMessage('');
  void this.submit(kind);
  return true;
 }
 // The detail button follows normal summon eligibility (including a revived
 // pet). Dragging additionally requires a full packet suitable for a move.
 stageSummon(context,source,active,detailKey=null){
  const p={kind:'pet_summon',context,source,active,detailKey};
  if(!this.pocketDragValid(p)||this.selection)return false;
  p.guard=()=>this.pocketPreview===p&&this.pocketDragValid(p);
  this.pocketPreview=p;
  this.selection={kind:'pet_summon',world:this.world,epoch:context.epoch,stream:context.stream,pocket:source.slot,active,source:copy(source),dragGuard:p.guard};
  this.el('pet-summon-source').value=String(p.source.slot);this.el('pet-summon-target').value=String(active);
  this.setMessage(`口袋 ${source.slot}「${petName(source)}」 → 出战槽 ${active+1}，请确认召唤。`);this.paint();
  if(this.pocketPreview!==p)return false;
  this.pocketDragOptions.onSummonPreview?.();return true;
 }
 closePocketDrag(repaint=true){
  this.cancelGesture?.();
  const p=this.pocketPreview;this.pocketPreview=null;
  // Closing a preview never clears an already submitted flight or receipt.
  if(p&&this.selection?.dragGuard===p.guard&&!this.selection.request_id){
   this.selection=null;this.setMessage('预览已关闭，请重新选择宠物和目标槽。');
  }
  if(repaint)this.paint();
 }
 validatePocketDrag(){
  if(this.recallClick&&!this.pocketDragValid(this.recallClick))this.recallClick=null;
  if(this.pocketDrag&&!this.pocketDragValid(this.pocketDrag))this.cancelGesture();
  const p=this.pocketPreview;
  if(p&&(!this.pocketDragValid(p)||this.selection?.dragGuard!==p.guard))this.closePocketDrag(false);
 }
 // Observe only roster revisions already accepted by GameplayUI. Keep the
 // level-up sample for one comparison, never as a fallback for current stats.
 observeGrowth(event){
  const w=this.world;
  if(event&&(!this.v.live.ready||event.epoch!==this.v.live.epoch||
     !Number.isSafeInteger(event.revision)||event.revision!==w?.pet_roster_revision||event.revision<=this.growthRevision))return;
  this.growthRevision=w?.pet_roster_revision??0;
  this.growthRows=[0,1,2].map(slot=>{
   const p=w?.pets?.[`0:${slot}`],old=event&&this.growthRows[slot];
   if(!p||p.slot!==slot||p.storage!==0||!Number.isSafeInteger(p.generation)||p.generation<=0||
      !Number.isSafeInteger(p.projection_revision)||!u16(p.level)||p.stats_current!==true||inactive(p))return null;
   const row={generation:p.generation,revision:p.projection_revision,level:p.level,loss:[]};
   if(old?.generation!==row.generation)return row;
   if(row.revision===old.revision)return old;
   if(row.revision!==old.revision+1)return row;
   const hp=p.hp,mp=p.stats?.[11];
   if(event.opcode===0xb8&&p.provenance==='level'&&p.level>old.level&&u16(hp)&&u16(mp)){
    row.levelSample={hp,mp};
   }else if(p.level===old.level){
    // A level can arrive as B8, XP-only B6, then BC. Only bridge
    // one unchanged XP projection on this exact generation.
    const previous=old.levelSample;
    if(event.opcode===0xb6&&p.provenance==='experience'&&previous&&!previous.sawXP&&
       hp===previous.hp&&mp===previous.mp)row.levelSample={...previous,sawXP:true};
    const sample=event.opcode===0xbc&&p.provenance==='stats'&&old.levelSample;
    if(u16(hp)&&u16(p.max_hp)&&hp<p.max_hp&&(sample?hp<sample.hp:old.loss.includes('HP')))row.loss.push('HP');
    if(u16(mp)&&u16(p.stats[13])&&mp<p.stats[13]&&(sample?mp<sample.mp:old.loss.includes('MP')))row.loss.push('MP');
   }
   return row;
  });
 }
 growthWarning(slot){
  const row=this.growthRows[slot],p=this.world?.pets?.[`0:${slot}`];
  if(!this.rosterCurrent()||!row?.loss.length||
     row.generation!==p?.generation||row.revision!==p.projection_revision)return '';
  return `升级后 ${row.loss.join('、')} 回落，先停战核对。`;
 }
 rosterCurrent(){
  const live=this.v.live;
  return live.ready&&this.world?.pets_snapshot_complete===true&&this.receiptEpoch===live.epoch&&
   this.growthStream===live.generation&&this.rosterEntry===live.entryGeneration;
 }
 paintRecipeHints(){
  const game=window.gameplay,node=this.recipes;
  const visible=!document.hidden&&!this.pocketDragOptions.panel.hidden&&this.rosterCurrent()&&game?.world===this.world;
  const key=visible&&game.selectedPet,p=key&&this.world.pets?.[key];
  if(!recipePet(p,p?.slot)||key!==`1:${p.slot}`){
   if(!node.hidden){node.hidden=true;node.replaceChildren();node.signature=null}
   return;
  }
  // A partner can change without invalidating the selected pet or its summon
  // buttons. Update this sibling independently of the gesture context.
  const rows=recipeHints(game,p),signature=JSON.stringify([key,p.generation,rows]);
  if(node.signature===signature)return;
  node.signature=signature;node.hidden=false;
  const line=(tag,text)=>Object.assign(document.createElement(tag),{textContent:text});
  if(!rows.length){
   node.replaceChildren(line('small','当前口袋没有匹配的已知配方。'));return;
  }
  node.replaceChildren(line('small','口袋配方仅供参考，普通合成需异性，请向合成师查询。'),line('div',rows[0]));
  if(rows.length>1){
   const more=document.createElement('details');
   more.append(line('summary',`另有 ${rows.length-1} 组口袋配方`),...rows.slice(1).map(text=>line('div',text)));
   node.append(more);
  }
 }
 paintCare(ready){
  const game=window.gameplay,w=this.world;
  const complete=this.rosterCurrent()&&game?.world===w;
  const full=complete&&this.firstPocket()===null;
  const op=w?.inventory_operation;
  const core=op?.kind==='pickup_core'&&!op.prior_session&&(op.epoch===undefined||op.epoch===this.v.live.epoch)&&
   op.drop?.kind===1&&u16(op.drop.resource)?op:null;
  const name=core&&complete?(game.name(core.drop.resource)+'核心'):'';
  // The receipt identifies a species, not the destination slot. Show all
  // current matches, never mark one of multiple pets as the new arrival.
  this.coreSpecies=complete&&core?.status==='confirmed'&&!core.recovery_required?core.drop.resource:null;
  let guide='';
  if(!complete)guide='等待宠物口袋同步。';
  else if(core){
   const messages={
    pending:`${name}拾取中，等待新宠物记录和本人的拾取确认。`,
    confirmed:`已确认拾取${name}。口袋中标有「同种」的宠物可点击查看等级和属性。`,
    rejected:`服务器拒绝了本次拾取，未取得${name}。`
   };
   const uncertain=`${name}归属待核对，请同步当前连接，勿重复拾取。`;
   guide=game.pickupReceiptMessage(core,core.recovery_required?uncertain:messages[core.status]||uncertain);
  }
  if(full)guide=(core?guide+' ':'')+'口袋已满，拾取核心或收回宠物前请先腾出空槽。';
  if(this.coreGuide.textContent!==guide)this.coreGuide.textContent=guide;
  const operation=w?.pet_operation;
  const receipt=operation&&!operation.prior_session&&operation.epoch===this.v.live.epoch&&
   [0,1,2].includes(operation.active_slot)&&Object.hasOwn(labels,operation.status)&&
   ['pet_summon','pet_recall'].includes(operation.kind)&&labels[operation.status];
  const result=!complete?'':/^(网关未提交|同步未完成)/.test(this.message)?this.message:
   receipt?`出战槽 ${operation.active_slot+1} · ${receipt.replace('{action}',actions[operation.kind])}`:'';
  if(this.rosterResult.textContent!==result)this.rosterResult.textContent=result;
  const key=complete&&game.selectedPet,p=key&&w.pets?.[key];
  if(!p||p.storage!==1||key!==`1:${p.slot}`){this.care.hidden=true;this.careContext=null;return}
  const targets=[0,1,2].filter(slot=>!w.pets?.[`0:${slot}`]);
  const reason=inactive(p)?'需先复活，可在下方查看复活卷轴。':
   !this.sourceSupported(p)?'当前宠物暂不能召唤。':
   !targets.length&&full?'口袋和出战槽都已满。可先在仓库寄存一只允许存放的口袋宠物。':
   !targets.length?'出战槽已满，请先收回一只宠物。':
   !ready?this.gate()||'请先结束当前操作。':this.selection?'请先确认或取消当前选择。':'';
  const signature=JSON.stringify([p,targets,reason]);
  if(this.careContext&&this.pocketContextCurrent(this.careContext)&&signature===this.careContext.signature)return;
  const context=this.careContext={...this.pocketDragContext(),signature};
  this.care.hidden=false;
  const info=document.createElement('span');
  info.textContent=`口袋 ${p.slot} · ${petName(p)} · ${vitals(p)} · ${growth(p).label}`;
  this.care.replaceChildren(info);
  if(reason){
   const note=document.createElement('span');note.textContent=reason;this.care.append(note);return;
  }
  const source=copy(p);
  // Use the first click's pet and empty slot. Never retarget on a roster change.
  context.summonFirst=()=>{
   if([0,1,2].find(slot=>!w.pets?.[`0:${slot}`])!==targets[0])return;
   this.deploy({kind:'pet_summon',context,source,active:targets[0],detailKey:key});
  };
  for(const slot of targets){
   const button=document.createElement('button');
   button.type='button';button.textContent=`预览召唤到出战槽 ${slot+1}`;
   button.onclick=()=>{if(this.careContext===context)this.stageSummon(context,source,slot,key)};
   this.care.append(button);
  }
 }
 paintPocketDrag(){
  this.validatePocketDrag();
  const o=this.pocketDragOptions;if(!o)return;
  const current=this.rosterCurrent(),ready=current&&this.pocketDragAllowed();
  this.paintCare(ready);
  this.paintRecipeHints();
  for(const node of o.element.querySelectorAll('[data-slot]')){
   const slot=Number(node.dataset.slot),pet=this.world?.pets?.[`1:${slot}`];
   node.draggable=ready&&this.moveSupported(pet)&&pet.slot===slot;
   if(pet){
    const label=`Lv.${stat(pet.level)}${inactive(pet)?' · 待复活':''}${pet.resource===this.coreSpecies?' · 同种':''}`;
    if(node.dataset.petCare!==label)node.dataset.petCare=label;
    node.classList.toggle('selected',window.gameplay?.selectedPet===`1:${slot}`);
   }
  }
  for(const node of o.summonElement?.querySelectorAll('[data-summon-slot]')||[]){
   const value=node.dataset.summonSlot,active=Number(value),valid=/^[0-2]$/.test(value),pet=current&&this.world.pets?.[`0:${active}`];
   const progress=pet&&growth(pet),warning=this.growthWarning(active);
   const info=!current?'待同步':pet?[`${petName(pet)} · Lv.${stat(pet.level)}`,vitals(pet),progress.label,inactive(pet)?'待复活':warning].filter(Boolean).join('\n'):'空';
   const text=valid?`出战槽 ${active+1} · ${info}`:'无效出战槽';
   const renderer=window.gameplay?.coreIcons;
   const icon=pet&&renderer?.ready?`${pet.resource}/${pet.variant}/${pet.record91??0}`:null;
   const changed=node.petArt!==icon;
   if(changed){
    node.petArt=icon;node.petIcon=null;
    if(icon){
     const selection=renderer.select(pet.resource,pet.variant,'pocket',pet.record91??0);
     const canvas=document.createElement('canvas');
     if(renderer.render(selection,canvas).ok){
      canvas.className='active-core';canvas.setAttribute('aria-hidden','true');node.petIcon=canvas;
     }
    }
   }
   if(node.textContent!==text||changed){
    node.textContent=text;
    if(node.petIcon)node.append(node.petIcon);
   }
   const width=`${progress?.percent??0}%`;
   if(node.style?.getPropertyValue?.('--pet-xp')!==width)node.style?.setProperty?.('--pet-xp',width);
   node.classList.toggle('pet-warning',!!warning||!!pet&&inactive(pet));
   const recall=ready&&valid&&this.recallSupported(pet)&&this.firstPocket()!==null&&!this.selection;
   node.setAttribute('aria-disabled',String(!ready||!valid||!!pet&&!recall));
   node.classList.toggle('can-recall',recall);
   node.classList.toggle('selected',valid&&(this.selection?.active===active&&this.validSelection()||
    !!pet&&window.gameplay?.selectedPet===`0:${active}`));
  }
 }
 destroyPocketDrag(){
  this.closePocketDrag(false);
  const o=this.pocketDragOptions;
  if(o){
   this.coreGuide.remove?.();this.rosterResult.remove?.();this.care.remove?.();this.recipes.remove?.();this.careContext=null;
   for(const [type,fn]of Object.entries(this.pocketHandlers))o.element.removeEventListener(type,fn);
   for(const [type,fn]of Object.entries(this.summonHandlers))o.summonElement?.removeEventListener(type,fn);
   document.removeEventListener('dragend',this.pocketEnd);document.removeEventListener('keydown',this.pocketEscape);
   window.removeEventListener?.('blur',this.cancelGesture);
   document.removeEventListener('visibilitychange',this.pocketVisibility);
   document.removeEventListener('focusin',this.cancelGesture);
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
  if(!this.rosterCurrent()||w.skills_snapshot_complete!==true)return '等待完整入图同步';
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
  this.growthStream=this.v.live.generation;this.rosterEntry=this.v.live.entryGeneration;
  this.observeGrowth();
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
  if((e.type==='phase'||e.type==='ready'||(e.type==='pet_position_uncertain'||e.type==='update')&&
      window.gameplay?.selectedPet==='0:'+(e.slot-1))&&window.gameplay?.selectedPet)window.gameplay.petDetail?.();
  if(e.epoch===undefined||e.epoch===this.v.live.epoch){
   if(e.type==='phase'&&e.phase!=='online')this.closePocketDrag(false);
   if(e.type==='owner_pets'||e.type==='pet_snapshot')this.cancelGesture?.();
  }
  if(e.type==='phase'&&e.phase!=='online'){this.growthRows=[];this.selection=null;this.paint();return}
  if(e.type==='pet_operation'){
   if(e.epoch!==this.v.live.epoch||e.operation?.epoch!==e.epoch||!this.world)return;
   this.apply(e.operation);this.paint();return;
  }
  if(e.type==='owner_pets'){
   this.observeGrowth(e);
   if(!this.validSelection())this.selection=null;
  }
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
  for(let slot=0;slot<20;slot++){const p=this.world?.pets?.[`1:${slot}`];if(!p)continue;const o=option(String(slot),`槽 ${slot} · ${p.name||'宠物 #'+p.resource} · Lv.${p.level??'?'} · ${vitals(p)}`);o.disabled=!this.sourceSupported(p);sourceRows.push(o)}
  update(source,sourceRows);
  const targetRows=[option('','请选择空出战槽')];
  for(let slot=0;slot<3;slot++){const p=this.world?.pets?.[`0:${slot}`],o=option(String(slot),`出战槽 ${slot+1}${p?' · 已占用':' · 空'}`);o.disabled=!!p;targetRows.push(o)}
  update(target,targetRows);
  source.value=keepSource;target.value=keepTarget;
  const reason=this.gate();source.disabled=target.disabled=!!reason;
  const recall=this.el('pet-recall-source'),keepRecall=recall.value;
  const recallRows=[option('','请选择出战宠物')];
  for(let slot=0;slot<3;slot++){const p=this.world?.pets?.[`0:${slot}`];if(!p)continue;const o=option(String(slot),`出战槽 ${slot+1} · ${p.name||'宠物 #'+p.resource} · Lv.${p.level??'?'} · ${vitals(p)} · 经验 ${p.experience??'?'} / ${p.next_experience??'?'}`);o.disabled=!this.recallSupported(p);recallRows.push(o)}
  update(recall,recallRows);
  recall.value=keepRecall;const pocket=this.firstPocket();recall.disabled=!!reason||pocket===null;
  const moveSource=this.el('pet-move-source'),moveTarget=this.el('pet-move-target'),keepMoveSource=moveSource.value,keepMoveTarget=moveTarget.value;
  const moveSourceRows=[option('','请选择源宠物')];
  for(let slot=0;slot<20;slot++){const p=this.world?.pets?.[`1:${slot}`];if(!p)continue;const supported=this.moveSupported(p),o=option(String(slot),`槽 ${slot} · ${petName(p)} · ${vitals(p)}${supported?'':' · 待完整记录'}`);o.disabled=!supported;moveSourceRows.push(o)}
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
PetUI.levelProgress=growth;
PetUI.petStatus=petStatus;
PetUI.vitals=vitals;
window.PetUI=PetUI;
})();
