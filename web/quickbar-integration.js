/* Shortcut choices reuse existing, server-authoritative controls. No transport. */
(function(root){
'use strict';
const itemFields=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const ordinary=(item,id)=>item&&item.item===id&&Object.keys(item).length===itemFields.length&&itemFields.every(k=>Number.isInteger(item[k]))&&item.slot>=0&&item.slot<80&&item.count>0&&item.count<=999&&itemFields.slice(3).every(k=>item[k]===0);
// T846/T849 fixed family: [stat index, amount, original client interval ms].
// Original target column 8 is 1 for every row; unknown items keep preview-only.
const delayedItems={164:[10,30,252],165:[10,100,357],166:[10,150,399],167:[11,50,357],168:[11,100,441],169:[11,150,504],186:[10,300,441],187:[11,50,336],299:[10,5,105],301:[10,10,210],302:[10,20,252],303:[10,50,315],304:[10,100,378],305:[10,250,441],306:[11,5,105],307:[11,20,231],308:[11,40,315],1191:[10,600,504],1192:[11,100,420],1196:[10,200,399],4272:[10,30,231],4273:[10,30,231],4336:[10,320,483],4337:[11,80,399],4338:[10,500,504],4339:[11,110,462],4366:[10,15,210],4367:[10,30,252],4368:[10,60,315],4370:[10,240,441],4372:[10,480,525],4373:[10,600,546],4374:[11,5,105],4375:[11,10,168],4376:[11,20,231],4377:[11,40,315],4378:[11,60,357],4379:[11,80,399],4380:[11,100,441],4381:[11,120,483],5900:[10,420,504],5901:[11,90,399],5902:[10,720,546],5903:[11,150,483],8227:[10,300,441],8228:[11,50,336],8254:[10,3000,441],8255:[10,9000,441],8585:[10,1000,315],8617:[10,500,651],8618:[10,1000,756],8619:[10,2500,861],8620:[10,5000,966],8659:[10,1080,756],8660:[10,1320,861],8661:[10,1560,966]};
const directItems=new Set([3704,3705,8101,8127,8143,8144,8205,8344,8345,9391,...Object.keys(delayedItems).map(Number)]);
const copy=value=>JSON.parse(JSON.stringify(value));
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const natural=n=>Number.isSafeInteger(n)&&n>=0;
const firstItem=(world,id)=>Object.entries(world?.inventory?.pocket||{}).filter(([,item])=>item?.item===id).sort((a,b)=>Number(a[0])-Number(b[0]))[0]||null;
const samePet=(a,b)=>a&&b&&a.slot===b.slot&&a.generation===b.generation&&a.resource===b.resource;
// 85 establishes the exact -1 on this stack only. BD is an absolute reading;
// simultaneous damage or regeneration makes the difference a poor heal estimate.
function medicineEvidence(r,op){
 const {item,profile,target}=r,seen=op.observed;
 if(op.source_slot!==item.slot||!ordinary(op.item,item.item)||!itemFields.every(k=>item[k]===op.item[k])||
    op.profile_id!==(profile.profile_id??'ordinary-character-stat-zero-delay-v1')||
    op.stat!==profile.stat||op.stat_index!==profile.stat_index||target&&!samePet(target,op.target)||
    typeof seen?.source!=='boolean'||typeof seen.stat!=='boolean'||
    (seen.stat?(!natural(seen.value)||seen.value>65535):seen.value!==null))return null;
 const stack=seen.source?`本格药品 ${item.count}→${item.count-1}`:'';
 let reading='';
 if(seen.stat){
  const {before,maximum}=op.state_before||{},value=seen.value;
  reading=profile.stat.toUpperCase()+' ';
  if(!natural(before)||!natural(maximum)||before>maximum||maximum>65535)reading+=value;
  else if(before!==value)reading+=before+'→'+value;
  else reading+=value+(value===maximum?'（满值未变）':'（未变）');
 }
 return {stack,reading};
}
class QuickbarIntegration {
 constructor(view,element){
  this.v=view;
  this.ui=new root.QuickbarUI({element,getContext:()=>this.context(),getSources:()=>this.sources(),onActivate:(b,source,inspect)=>this.activate(b,source,inspect)});
  // Keep transient pet identities out of the persisted slot binding and MIME.
  const dragPayload=this.ui.dragPayload.bind(this.ui),drop=this.ui.drop?.bind(this.ui);
  this.ui.dragPayload=b=>{
   this.petDrag=null;
   if(b?.kind!=='pet-skill')return dragPayload(b);
   if(this.gate())return null;
   const pet=this.petUI(b.id),row=this.petRows(pet).find(r=>r.caster.slot===b.caster&&r.profile.skill===b.id);
   if(!row)return null;
   const snapshot={ui:pet,context:pet.context(),slot:pet.selectedSlot,row:JSON.stringify([row.caster,row.profile])};
   const raw=dragPayload(b);
   if(raw)this.petDrag={...snapshot,raw};
   return raw;
  };
  this.ui.drop=(index,raw)=>{
   if(typeof raw!=='string'||new TextEncoder().encode(raw).length>512)return drop(index,raw);
   let binding;try{binding=JSON.parse(raw)?.binding}catch{}
   if(binding?.kind!=='pet-skill')return drop(index,raw);
   const drag=this.petDrag,pet=this.petUI(binding.id);this.petDrag=null;
   const blocked=this.gate(),row=this.petRows(pet).find(r=>r.caster.slot===binding.caster&&r.profile.skill===binding.id);
   if(blocked||!drag||drag.raw!==raw||pet!==drag.ui||!pet?.current(drag.context)||pet.selectedSlot!==drag.slot||!row||JSON.stringify([row.caster,row.profile])!==drag.row){
    this.ui.note='宠物或操作状态已变化，请从当前技能重新拖入。';this.ui.paint();return false;
   }
   return drop(index,raw);
  };
  this.dragEnd=()=>{this.petDrag=null};
  document.addEventListener('dragend',this.dragEnd);
  this.drag=e=>{
   const item=e.target?.closest?.('#bag-grid [data-item]'),skill=e.target?.closest?.('#skills-list [data-skill]');
   const pet=e.target?.closest?.('#pet-target-drag');
   const node=item||skill||pet;if(!node)return;
   const binding=pet?{kind:'pet-skill',id:root.petTargetUI?.selected()?.profile.skill,caster:root.petTargetUI?.selectedSlot}:{kind:item?'item':'skill',id:Number(item?node.dataset.item:node.dataset.skill),caster:0};
   const bagDrag=item&&root.inventoryDragUI?.isDrag(e);
   const payload=this.ui.dragPayload(binding);if(!payload||!e.dataTransfer){if(!bagDrag)e.preventDefault();return}
   e.dataTransfer.setData('application/x-lrmm-quickslot',payload);e.dataTransfer.effectAllowed=bagDrag?'copyMove':'copy';
  };
  document.addEventListener('dragstart',this.drag);
 }
 context(){
  const w=this.v.liveWorld,p=w?.player,valid=p&&typeof p.name==='string'&&p.name.length>0&&p.name.length<=64&&Number.isInteger(p.type);
  return {ready:!!(valid&&this.v.live.ready&&root.gameplay?.world===w),identity:valid?JSON.stringify([location.origin,p.type,p.name]):'',token:JSON.stringify([this.v.live.epoch,this.v.live.generation,valid?[location.origin,p.type,p.name]:null])};
 }
 petUI(skill){return skill===18?root.petPositiveUI:root.petTargetUI}
 petRows(ui){
  return this.context().ready&&this.v.liveWorld.skills_snapshot_complete===true&&ui?.world===this.v.liveWorld&&ui.snapshotReady===true&&ui.bound()?ui.available():[];
 }
 sources(){
  const w=this.v.liveWorld;if(!this.context().ready)return [];
  const result=[],skills=w.skills_snapshot_complete===true&&Array.isArray(w.skills)?w.skills:[];
  const targetProfiles=[[25,3,root.ownerCleanseUI],[5,7,root.ownerSnatcherUI],[8,5,root.fireballUI],[4,6,root.monsterStunUI],[9,5,root.ownerWeakenUI],[10,5,root.ownerBindUI],[11,1,root.areaStunUI],[12,2,root.areaHealUI],[13,2,root.areaDamageUI]].map(([id,max,ui])=>{const p=ui?.getProfile?.();return p?.skill===id&&Number.isInteger(p.level)&&p.level>=1&&p.level<=max?p:null});
  for(const row of skills){
   const profile=root.selfEvasionUI?.available().find(p=>p.skill===row.skill&&p.level===row.level);
   if(!profile&&!(row.skill===6&&row.level===5)&&!targetProfiles.some(p=>p&&p.skill===row.skill&&p.level===row.level))continue;
   result.push({kind:'skill',id:row.skill,caster:0,label:(root.SkillCatalog?.entries?.[row.skill]?.name||'技能 '+row.skill)+' · '+row.level+'级',available:row.level>0});
  }
  for(const ui of [root.petTargetUI,root.petPositiveUI])for(const row of this.petRows(ui)){
   const slot=row.caster.slot,p=w.pets['0:'+slot];
   result.push({kind:'pet-skill',id:row.profile.skill,caster:slot,label:`出战槽 ${slot+1} · ${typeof p.name==='string'?p.name:'宠物 '+p.resource} · ${ui.skillLabel(row)}`,available:true});
  }
  for(const p of w.consumable_capabilities?.profiles||[]){
   if(p.target!==3||p.quantity!==1||!['hp','mp'].includes(p.stat)||!Number.isInteger(p.item)||result.some(r=>r.kind==='item'&&r.id===p.item))continue;
   result.push({kind:'item',id:p.item,caster:0,label:root.GAME_CATALOG?.items?.[p.item]?.name||'物品 '+p.item,available:(()=>{const first=firstItem(w,p.item);return !!first&&String(first[1].slot)===first[0]&&ordinary(first[1],p.item)})()});
  }
  return result;
 }
 gate(ownerConsumable=false){
  if(!this.context().ready)return '请等待当前角色完整同步。';
  if(root.gameplay?.statItemBusy)return '请先同步此次用药结果；结果未明时不会重发。';
  // Clear invalid previews in both families before checking their shared lock.
  // Host paint hooks may revisit quickbar controls; never recursively paint here.
  if(this.checkingGate)return '等待操作状态同步。';
  this.checkingGate=true;
  try{root.petTargetUI?.paint();root.petPositiveUI?.paint()}finally{this.checkingGate=false}
  if(root.petPositiveUI?.busy||root.petTargetUI?.busy||((root.monsterStunUI?.busy||root.ownerWeakenUI?.busy||root.ownerBindUI?.busy)||root.areaStunUI?.busy||root.areaHealUI?.busy||root.areaDamageUI?.busy)||root.ownerCleanseUI?.busy||root.ownerSnatcherUI?.busy||root.fireballUI?.busy||root.petHealUI?.busy||root.selfEvasionUI?.busy||root.gameplay?.skillPanel?.selected)return '请先确认或取消当前技能选择。';
  return ownerConsumable?(this.v.quickbarConsumableGate?.()??'等待角色用药状态同步。'):(this.v.selfEvasionGate?.()??'等待操作状态同步。');
 }
 clear(){this.directFlight=null;this.petDrag=null;this.clearReceipt()}
 clearReceipt(){
  if(this.directReceipt&&this.ui.note===this.directReceipt.message)this.ui.note='';
  this.directReceipt=null;
 }
 directContext(){return {world:this.v.liveWorld,epoch:this.v.live.epoch,stream:this.v.live.generation,entry:this.v.memberContext?.().entry_generation,game:root.gameplay,generation:root.gameplay?.generation}}
 sameDirectContext(c){const now=this.directContext();return !!c&&Object.keys(now).every(k=>now[k]===c[k])}
 refreshDirect(){
  if(this.directFlight&&!this.sameDirectContext(this.directFlight.context))this.clear();
  const r=this.directReceipt;if(!r)return;
  const current=this.context();
  if(!current.ready||current.token!==r.token||this.v.liveWorld.player.entity_id!==r.owner||!this.sameDirectContext(r.context)||
     r.pet&&(r.pet!==root.petStatItemUI||!samePet(r.target,this.v.liveWorld.pets?.['0:'+r.target.slot])))this.clearReceipt();
 }
 // Display only. The business senders own both locks and proof validation.
 // Neither a successful HTTP response nor a changed stat confirms consumption.
 updateReceipt(){
  const r=this.directReceipt;if(!r||r.done)return;
  const {game,world,epoch}=r.context,op=r.pet?r.pet.operation:world.inventory_operation;
  const match=op?.request_id===r.id&&op.kind===(r.pet?'use_pet_stat':'use_stat')&&!op.prior_session&&(op.epoch===undefined||op.epoch===epoch);
  const locked=r.pet?!!r.pet.flight:game.statItemBusy;
  const evidence=match?medicineEvidence(r,op):null;
  const details=[evidence?.stack,evidence?.reading].filter(Boolean).join('，');
  let text;
  if(match&&op.status==='confirmed'&&locked===false&&evidence?.stack&&evidence.reading){
   text='服务器已确认，'+details+'。';r.done=true;
  }else if(match&&op.status==='pending'&&details){
   const waiting=!evidence.stack?'药品数量':!evidence.reading?r.profile.stat.toUpperCase():'最终结果';
   text=details+'，等待服务器确认'+waiting+'。';
  }else if(match&&op.status==='rejected')text='用药未完成，请核对背包和目标属性。';
  else if(match&&op.status==='conflict')text='回执不一致，请同步核对；不会自动重发。';
  else if(r.settled&&locked===false&&!match){
   text='未提交此次用药，请核对状态后重新选择。';r.done=true;
  }else if((match&&op.status!=='pending')||(r.settled&&!match)){
   const partial=match&&['unknown','unconfirmed'].includes(op.status)&&details;
   text=(partial?details+'。':'')+'用药结果未明，请核对，勿重复用药。';
  }
  else return;
  const message=r.label+' · '+text;
  if(message!==r.message)this.ui.note=r.message=message;
 }
 directState(id,portrait=null){
  const w=this.v.liveWorld,p=w?.player,member=root.memberSelectionUI,selection=member?.snapshot(),roster=this.v.memberContext?.();
  if(!this.context().ready||!natural(this.v.live.epoch)||!natural(this.v.live.generation)||!natural(p?.entity_id)||p.entity_id>1023||!roster?.ready||roster.epoch!==this.v.live.epoch||!natural(roster.entry_generation)||!selection||!natural(selection.revision)||selection.epoch!==roster.epoch||selection.entry_generation!==roster.entry_generation||!['single','subset','all'].includes(selection.mode)||!Array.isArray(selection.actors)||!portrait&&selection.actors.length!==1)return null;
  const actor=portrait||selection.actors[0];
  if(!natural(actor?.slot)||actor.slot>3||!natural(actor.generation)||!Array.isArray(roster.actors)||roster.actors.filter(a=>a.slot===actor.slot&&a.generation===actor.generation).length!==1)return null;
  // Recheck request barriers during every frozen/prewrite comparison, including
  // the paint inside game.run; its own busy flag must not reject itself.
  if(actor.slot===0&&(this.v.live.pending?.size||this.v.live.movingPost||this.v.live.movementUncertain||root.gameplay?.attackFlight||root.gameplay?.attackUncertain))return null;
  const stats=p.stats;
  if(!Array.isArray(stats)||stats.length!==14||!stats.every(n=>natural(n)&&n<=65535)||p.hp!==stats[10]||p.max_hp!==stats[12]||p.hp<=0||p.hp>p.max_hp||stats[11]>stats[13]||p.status!==undefined&&p.status!==0)return null;
  const first=firstItem(w,id);
  if(!first||String(first[1].slot)!==first[0]||!ordinary(first[1],id))return null;
  const item=first[1],game=root.gameplay,pet=actor.slot?root.petStatItemUI:null;
  const delayed=Object.hasOwn(delayedItems,id)?delayedItems[id]:null;
  let profile,target=null,targetRow=null;
  if(actor.slot){
   if(pet?.world!==w||!pet.bound?.())return null;
   profile=pet.profile(id);const row=pet.available().find(row=>row.slot===actor.slot-1&&row.generation===actor.generation);
   if(!row||row.storage!==0||!natural(row.resource)||row.resource===0||row.resource>65535||row.generation===0||row.stats_current!==true||!Array.isArray(row.stats)||row.stats.length!==14||row.variant!==0||row.status!==undefined&&row.status!==0)return null;
   targetRow=row;target={slot:row.slot,generation:row.generation,resource:row.resource,status:row.variant,hp:row.stats[10],mp:row.stats[11],max_hp:row.stats[12],max_mp:row.stats[13]};
   if(![target.hp,target.mp,target.max_hp,target.max_mp].every(n=>natural(n)&&n<=65535)||target.hp!==row.hp||target.max_hp!==row.max_hp||target.hp<=0||target.hp>target.max_hp||target.mp>target.max_mp)return null;
   if(profile?.profile_id!==(delayed?'ordinary-own-active-pet-stat-delayed-v1':'ordinary-own-active-pet-stat-zero-delay-v1')||profile.target!=='own_active_pet')return null;
  }else{
   const profiles=w.consumable_capabilities?.profiles,rows=Array.isArray(profiles)?profiles.filter(row=>row?.item===id):[];
   profile=rows.length===1?rows[0]:null;
   if(profile?.target!==3||(delayed?profile.profile_id!=='ordinary-character-stat-delayed-v1':profile.profile_id!==undefined&&profile.profile_id!=='ordinary-character-stat-zero-delay-v1'))return null;
  }
  if(!profile||profile.item!==id||profile.quantity!==1||!['hp','mp'].includes(profile.stat)||profile.stat_index!==(profile.stat==='hp'?10:11)||!natural(profile.amount)||profile.amount<1||profile.amount>65535)return null;
  if(delayed){
   if(profile.stat_index!==delayed[0]||profile.amount!==delayed[1]||profile.client_delay_ms!==delayed[2]||profile.maximum_stat!=='max_'+profile.stat)return null;
   // Read the existing shared gate at every frozen/prewrite comparison. No
   // local timer or queued retry: becoming ready requires another user F.
   try{if((pet?pet.delayRemaining?.(profile):game.consumableDelayRemaining?.(profile))!==0)return null}catch{return null}
  }else if(profile.client_delay_ms!==undefined&&profile.client_delay_ms!==0)return null;
  return {world:w,game,pet,member,source:item,owner:p,targetRow,data:copy({epoch:this.v.live.epoch,stream:this.v.live.generation,generation:game.generation,map:w.map,owner:{name:p.name,type:p.type,entity_id:p.entity_id,status:p.status,stats},selection,portrait,item,profile,target})};
 }
 directCurrent(frozen){
  const now=this.directState(frozen.data.item.item,frozen.data.portrait);
  return !!now&&now.world===frozen.world&&now.game===frozen.game&&now.pet===frozen.pet&&now.member===frozen.member&&now.source===frozen.source&&now.owner===frozen.owner&&now.targetRow===frozen.targetRow&&same(now.data,frozen.data);
 }
 openBag(){const panel=document.getElementById('bag-panel');if(panel?.hidden)document.querySelector('[data-panel-target="bag-panel"]')?.click()}
 directItem(binding,flight){
  const frozen=flight.frozen;
  if(!frozen){this.openBag();return {ok:false,message:'未直接用药：请确认唯一当前成员、药品及使用间隔后再按 F 键；也可在背包预览。'}}
  const {game,pet,data}=frozen,changed=()=>({ok:false,message:'成员、药品或连接已变化，未提交快捷用药；请重新选择。'});
  const current=()=>!this.destroyed&&this.directFlight===flight&&this.sameDirectContext(flight.context)&&this.directCurrent(frozen)&&this.directFlight===flight&&this.sameDirectContext(flight.context);
  const sourceCurrent=()=>pet?pet.sourceSlot===data.item.slot&&same(pet.sourceItem,data.item)&&pet.targetSlot===data.target.slot:game.inventorySelection?.source_slot===data.item.slot&&same(game.inventorySelection.expected,data.item)&&game.inventoryDestination===null;
  if(!current())return changed();
  let selectedChoice=null,selectedPreview=null;
  if(pet){
   if(pet.selectSource(data.item.slot,copy(data.item))!==true||!current()||pet.sourceSlot!==data.item.slot||!same(pet.sourceItem,data.item))return changed();
   if(pet.selectTarget(data.target.slot)!==true||!current()||!sourceCurrent())return changed();
   if(pet.select()!==true||!current()||!sourceCurrent()||!pet.previewValid())return changed();
  }else{
   game.selectInventory(data.item.slot);
   if(!current()||!sourceCurrent()||!same(game.consumableSelection()?.profile,data.profile))return changed();
  }
  selectedChoice=pet?pet.sourceItem:game.inventorySelection;selectedPreview=pet?.preview;
  const choiceCurrent=()=>sourceCurrent()&&(pet?pet.sourceItem===selectedChoice&&pet.preview===selectedPreview:game.inventorySelection===selectedChoice);
  if(!current()||!choiceCurrent())return changed();
  const label=pet?`出战槽 ${data.target.slot+1}`:`角色 ${data.owner.name}`;
  this.ui.note=`快捷用药目标：${label}，使用 1 件；满值仍消耗 1 件。数量与属性等待服务器双证确认。`;this.ui.paint();
  if(!current()||!choiceCurrent())return changed();
  // The business sender calls this again at its final prewrite boundary.
  const check=()=>current()&&choiceCurrent()&&(pet?pet.previewValid():same(game.consumableSelection()?.profile,data.profile));
  let result;
  try{result=pet?pet.confirm(check):game.run(()=>game.useStat(check))}catch{return changed()}
  flight.pending=true;
  const id=(pet?pet.flight:game.statItemFlight)?.request_id;
  const message=id?`已请求给${label}使用 1 件；满值仍消耗。等待服务器核对数量与${data.profile.stat.toUpperCase()}。`:'未取得快捷用药请求标识，请先核对状态。';
  this.directReceipt=id?{context:flight.context,token:this.context().token,owner:data.owner.entity_id,pet,id,
   item:data.item,profile:data.profile,target:data.target,label:label+' '+data.profile.stat.toUpperCase(),message}:null;
  const finish=()=>{
   if(this.directFlight!==flight)return;
   this.directFlight=null;this.refreshDirect();
   if(!this.directReceipt)return;
   this.directReceipt.settled=true;this.updateReceipt();this.ui.paint();
  };
  Promise.resolve(result).then(finish,finish);
  return {ok:true,message};
 }
 // A portrait names one recipient without changing the movement group. Keep
 // transient recipient generations and the held stack out of persisted bindings.
 aimItem(binding,source,reservation){
  const selection=root.memberSelectionUI?.snapshot();
  if(source!=='pointer'&&!(source==='function-key'&&selection?.actors.length>1))return null;
  const roster=this.v.memberContext?.(),context=this.directContext(),index=this.ui.selected;
  const held=this.ui.bindings[index],first=firstItem(context.world,binding.id);
  if(!roster?.ready||!selection||!first||!ordinary(first[1],binding.id)||!same(held,binding))return null;
  const stack=copy(first[1]),actors=copy(roster.actors),owner=context.world.player;
  const identity=this.context().token,entity=owner.entity_id;
  const current=()=>!this.destroyed&&(!this.directFlight||this.directFlight===reservation)&&this.context().ready&&this.context().token===identity&&
    this.sameDirectContext(context)&&owner===context.world.player&&entity===owner.entity_id&&
    this.ui.selected===index&&this.ui.bindings[index]===held&&same(held,binding)&&
    same(selection,root.memberSelectionUI?.snapshot())&&same(actors,this.v.memberContext()?.actors)&&
    firstItem(context.world,binding.id)?.[1]===first[1]&&same(stack,first[1]);
  const reason=this.gate(true);
  if(reason||!current())return {ok:false,message:reason||'快捷用药条件已变，请重新选择。'};
  const press=slot=>{
   const actor=actors.find(a=>a.slot===slot);
   if(!actor||!current())return null;
   return this.directState(binding.id,{slot,generation:actor.generation});
  };
  const release=frozen=>{
   let result;
   if(frozen&&current()){
    const flight={context,frozen,pending:false};
    this.directFlight=flight;
    try{result=this.activateChoice(binding,flight)}
    finally{if(!flight.pending&&this.directFlight===flight)this.directFlight=null}
   }
   this.ui.note=result?.message||'成员、药品或连接已变化，未使用药品。';
   this.ui.paint();
  };
  const name=this.ui.source(binding)?.label||'药品';
  root.Experience.aimMedicine({name,press,release});
  return {ok:true,message:name+' · 点击头像或场景加号使用 1 件，满值仍消耗。Esc 取消。'};
 }
 activate(binding,source='pointer',inspect=false){
  if(this.destroyed)return {ok:false,message:'快捷栏已关闭。'};
  this.refreshDirect();
  if(this.directFlight)return {ok:false,message:'快捷用药处理中，请等待当前结果。'};
  // Reserve before gate/snapshot/paint: any of those may synchronously reenter.
  const supported=binding?.kind==='item'&&directItems.has(binding.id);
  const direct=source==='function-key'&&supported;
  const aim=supported&&!inspect&&(direct||source==='pointer')&&root.Experience?.canAimMedicine?.();
  const flight=direct||aim?{context:this.directContext(),pending:false}:null;
  if(flight)this.directFlight=flight;
  try{
   if(direct)flight.frozen=this.directState(binding.id);
   if(aim&&!flight.frozen){
    const result=this.aimItem(binding,source,flight);
    if(result)return result;
   }
   const result=this.activateChoice(binding,direct?flight:null,!inspect);
   if(result?.ok)this.revealSkill(binding);
   return result;
  }finally{if(flight&&!flight.pending&&this.directFlight===flight)this.directFlight=null}
 }
 revealSkill(binding){
  // Panel previews may be below the fold after a shortcut opens the window.
  // Never move keyboard focus onto a cast button or scroll the document.
  if(binding.kind!=='skill'&&binding.kind!=='pet-skill')return;
  const panel=typeof document!=='undefined'&&document.getElementById?.('skills-panel');
  if(!panel||panel.hidden||binding.kind==='skill'&&binding.id===8&&root.battleHUD)return;
  const buttons={4:'monster-stun-confirm',5:'owner-snatcher-confirm',6:'skill-self-cast',
   8:'fireball-confirm',9:'owner-weaken-confirm',10:'owner-bind-confirm',11:'area-stun-confirm',
   12:'area-heal-confirm',13:'area-damage-confirm',25:'owner-cleanse-confirm'};
  const id=binding.kind==='pet-skill'?(binding.id===18?'pet-positive-confirm':'pet-target-confirm'):
   buttons[binding.id]||'self-evasion-cast';
  const button=document.getElementById(id);
  if(!button||!panel.contains?.(button)||!button.getClientRects?.().length)return;
  const box=panel.getBoundingClientRect(),control=button.getBoundingClientRect();
  if(control.top<box.top+48||control.bottom>box.bottom-60)
   panel.scrollTop+=control.top-box.top-panel.clientHeight/2;
 }
 activateChoice(binding,flight,allowAim=false){
  if(!binding||Array.isArray(binding)||Object.keys(binding).length!==3||!['kind','id','caster'].every(k=>Object.hasOwn(binding,k))||!Number.isInteger(binding.id)||binding.id<1||binding.id>65535||!(binding.kind==='pet-skill'?[15,18,19,20,21].includes(binding.id)&&Number.isInteger(binding.caster)&&binding.caster>=0&&binding.caster<=2:['skill','item'].includes(binding.kind)&&binding.caster===0))return {ok:false,message:'快捷项格式无效，请重新绑定。'};
  // Only a frozen, unique owner potion uses the combat-compatible item gate.
  // Pet medicine and skills keep their existing, stricter server contracts.
  const ownerConsumable=!!flight?.frozen&&!flight.frozen.pet&&flight.frozen.data.profile.target===3;
  const reason=this.gate(ownerConsumable);if(reason)return {ok:false,message:reason};
  if(!this.sources().some(s=>s.kind===binding.kind&&s.id===binding.id&&s.caster===binding.caster&&s.available))return {ok:false,message:'当前技能或物品不可用，请核对服务器状态。'};
  if(binding.kind==='pet-skill'){
   const ui=this.petUI(binding.id),token=this.context().token,w=this.v.liveWorld,context=ui.context();
   const row=JSON.stringify(this.petRows(ui).find(r=>r.caster.slot===binding.caster&&r.profile.skill===binding.id));
   root.gameplay.skillPanel.open(true);
   const current=()=>this.petUI(binding.id)===ui&&ui.current(context)&&this.context().token===token&&this.v.liveWorld===w&&JSON.stringify(this.petRows(ui).find(r=>r.caster.slot===binding.caster&&r.profile.skill===binding.id))===row;
   if(!current()||ui.selectCaster(binding.caster)!==true)return {ok:false,message:'当前出战宠已变化，请重新选择。'};
   const blocked=ui.gate();if(blocked)return {ok:false,message:blocked};
   if(!current()||ui.selectedSlot!==binding.caster)return {ok:false,message:'当前出战宠或连接已变化，请重新选择。'};
   const selected=ui.select()===true;
   if(!current()||ui.selectedSlot!==binding.caster){if(selected)ui.cancel();return {ok:false,message:'当前出战宠或连接已变化，请重新选择。'}}
   return {ok:selected,message:selected?`已选择此出战宠施放${ui.skillLabel()}；请在技能面板确认或取消。`:'未能预览此宠技能，请核对当前宠物和目标。'};
  }
  if(binding.kind==='skill'){
   const panel=root.gameplay.skillPanel;
   if(binding.id===13){
    panel.open(true);const ui=root.areaDamageUI,blocked=ui?.gate()??'等待爆裂火焰状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已选择当前怪物为爆裂火焰中心；请在技能面板确认或取消。'};
   }
   if(binding.id===12){
    panel.open(true);const ui=root.areaHealUI;
    ui?.selectTarget(3);const blocked=ui?.gate()??'等待群体治疗状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已选择自己为群体治疗中心；可在技能面板更换出战宠中心、确认或取消。'};
   }
   if(binding.id===11){
    panel.open(true);const ui=root.areaStunUI,blocked=ui?.gate()??'等待群体昏迷术状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已选择当前怪物为群体昏迷中心；请在技能面板确认或取消。'};
   }
   if(binding.id===4){
    panel.open(true);const ui=root.monsterStunUI,blocked=ui?.gate()??'等待昏迷术状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已选择当前怪物施放昏迷术；请在技能面板确认或取消。'};
   }
   if(binding.id===9){
    panel.open(true);const ui=root.ownerWeakenUI,blocked=ui?.gate()??'等待虚弱术状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已选择当前怪物施放虚弱术；请在技能面板确认或取消。'};
   }
   if(binding.id===10){
    panel.open(true);const ui=root.ownerBindUI,blocked=ui?.gate()??'等待束缚术状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已选择当前怪物施放束缚术；请在技能面板确认或取消。'};
   }
   if(binding.id===25){
    panel.open(true);const ui=root.ownerCleanseUI,blocked=ui?.gate()??'等待解毒术状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已预览解毒术；可在技能面板更换本人或自有出战宠，确认或取消。'};
   }
   if(binding.id===5){
    panel.open(true);const ui=root.ownerSnatcherUI,blocked=ui?.gate()??'等待抢夺术状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已选择当前怪物施放抢夺术；请在技能面板确认或取消。'};
   }
   if(binding.id===8){
    if(!root.battleHUD)panel.open(true);
    const ui=root.fireballUI;
    if(allowAim&&ui&&root.Experience?.aimFireball?.(ui))
     return {ok:true,message:'火球术 · 点击一只怪物预览，Esc 取消。'};
    const blocked=ui?.gate()??'等待火球术状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:root.battleHUD?'请在地图旁确认或取消火球术。':'已选择当前怪物施放火球术；请在技能面板确认或取消。'};
   }
   if(binding.id===6){
    if(!root.SkillPanel.canCast(panel.world,panel.ready,panel.busy))return {ok:false,message:'当前不能选择治愈自己，请检查等级、MP和操作状态。'};
    panel.open(true);const selected=panel.selectSelf();
    return {ok:selected===true,message:'已选择治愈自己；请在技能面板确认或取消。'};
   }
   const ui=root.selfEvasionUI,p=ui.available().find(p=>p.skill===binding.id);
   if(!p)return {ok:false,message:'当前自用技能配置未同步。'};
   ui.selectedKey=p.skill+':'+p.level;ui.paint();
   const blocked=ui.gate();if(blocked)return {ok:false,message:blocked};
   panel.open(true);
   return {ok:ui.select()===true,message:'已选择对自己施放；请在技能面板确认或取消。'};
  }
  if(flight)return this.directItem(binding,flight);
  const token=this.context().token,w=this.v.liveWorld;
  const first=firstItem(w,binding.id);
  if(!first||String(first[1].slot)!==first[0]||!ordinary(first[1],binding.id))return {ok:false,message:'背包中已没有此物品。'};
  const [slot,item]=first;root.gameplay.selectInventory(Number(slot));
  const selected=root.gameplay.inventorySelection;
  if(this.context().token!==token||selected?.source_slot!==Number(slot)||JSON.stringify(selected.expected)!==JSON.stringify(item))return {ok:false,message:'未能选择当前物品，请等待现有操作结束。'};
  const panel=document.getElementById('bag-panel');
  if(panel.hidden)document.querySelector('[data-panel-target="bag-panel"]').click();
  return {ok:true,message:'已按物品编号选择当前背包槽；点击“使用”确认给角色使用，或取消选择。'};
 }
 paint(){
  this.refreshDirect();
  this.updateReceipt();
  this.ui.paint();
  const w=this.v.liveWorld;
  if(this.context().ready&&w.skills_snapshot_complete===true&&Array.isArray(w.skills)){
   const ids=w.skills.filter(s=>s.level===0).map(s=>s.skill);
   if(!w.skills.length)this.ui.clearSkills(null);else if(ids.length)this.ui.clearSkills(ids);
  }
  // Root owns the source DOM. Binding is checked again at drag start/drop.
  const sources=this.sources();
  for(const node of document.querySelectorAll('#skills-list [data-skill],#bag-grid [data-item]')){
   const kind=node.dataset.skill?'skill':'item',id=Number(node.dataset.skill||node.dataset.item);
   const available=sources.some(s=>s.kind===kind&&s.id===id&&s.available);
   node.draggable=available;
   // Chromium handles pointer-down on SUMMARY itself, not its DETAILS parent.
   const summary=node.querySelector?.('summary');if(summary)summary.draggable=available;
  }
 }
 destroy(){this.destroyed=true;this.clear();document.removeEventListener('dragstart',this.drag);document.removeEventListener('dragend',this.dragEnd);this.ui.destroy()}
}
root.QuickbarIntegration=QuickbarIntegration;
})(window);
