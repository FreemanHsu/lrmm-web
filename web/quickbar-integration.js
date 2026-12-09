/* Shortcut choices reuse existing, server-authoritative controls. No transport. */
(function(root){
'use strict';
const itemFields=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const ordinary=(item,id)=>item&&item.item===id&&Object.keys(item).length===itemFields.length&&itemFields.every(k=>Number.isInteger(item[k]))&&item.slot>=0&&item.slot<80&&item.count>0&&item.count<=999&&itemFields.slice(3).every(k=>item[k]===0);
const firstItem=(world,id)=>Object.entries(world?.inventory?.pocket||{}).filter(([,item])=>item?.item===id).sort((a,b)=>Number(a[0])-Number(b[0]))[0]||null;
class QuickbarIntegration {
 constructor(view,element){
  this.v=view;
  this.ui=new root.QuickbarUI({element,getContext:()=>this.context(),getSources:()=>this.sources(),onActivate:b=>this.activate(b)});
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
 gate(){
  if(!this.context().ready)return '请等待当前角色完整同步。';
  // Clear invalid previews in both families before checking their shared lock.
  // Host paint hooks may revisit quickbar controls; never recursively paint here.
  if(this.checkingGate)return '等待操作状态同步。';
  this.checkingGate=true;
  try{root.petTargetUI?.paint();root.petPositiveUI?.paint()}finally{this.checkingGate=false}
  if(root.petPositiveUI?.busy||root.petTargetUI?.busy||((root.monsterStunUI?.busy||root.ownerWeakenUI?.busy||root.ownerBindUI?.busy)||root.areaStunUI?.busy||root.areaHealUI?.busy||root.areaDamageUI?.busy)||root.ownerCleanseUI?.busy||root.ownerSnatcherUI?.busy||root.fireballUI?.busy||root.petHealUI?.busy||root.selfEvasionUI?.busy||root.gameplay?.skillPanel?.selected)return '请先确认或取消当前技能选择。';
  return this.v.selfEvasionGate?.()??'等待操作状态同步。';
 }
 activate(binding){
  if(!binding||Array.isArray(binding)||Object.keys(binding).length!==3||!['kind','id','caster'].every(k=>Object.hasOwn(binding,k))||!Number.isInteger(binding.id)||binding.id<1||binding.id>65535||!(binding.kind==='pet-skill'?[15,18,19,20,21].includes(binding.id)&&Number.isInteger(binding.caster)&&binding.caster>=0&&binding.caster<=2:['skill','item'].includes(binding.kind)&&binding.caster===0))return {ok:false,message:'快捷项格式无效，请重新绑定。'};
  const reason=this.gate();if(reason)return {ok:false,message:reason};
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
   if(selected&&(!current()||ui.selectedSlot!==binding.caster)){ui.cancel();return {ok:false,message:'当前出战宠或连接已变化，请重新选择。'}}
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
    panel.open(true);const ui=root.fireballUI,blocked=ui?.gate()??'等待火球术状态同步。';
    if(blocked)return {ok:false,message:blocked};
    return {ok:ui.select()===true,message:'已选择当前怪物施放火球术；请在技能面板确认或取消。'};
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
 destroy(){this.petDrag=null;document.removeEventListener('dragstart',this.drag);document.removeEventListener('dragend',this.dragEnd);this.ui.destroy()}
}
root.QuickbarIntegration=QuickbarIntegration;
})(window);
