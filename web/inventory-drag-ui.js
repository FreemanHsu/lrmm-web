/* Backpack drag is an unsent preview. Existing controls alone submit intents. */
(function(root){
'use strict';
const MIME='application/x-lrmm-inventory-preview';
const FIELDS=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
const ZERO=['option','option_level','duration','synergy','synergy_level'];
const slot=n=>Number.isInteger(n)&&n>=0&&n<80;
const copy=x=>x==null?null:JSON.parse(JSON.stringify(x));
const record=(x,n)=>!!x&&!Array.isArray(x)&&slot(n)&&x.slot===n&&Object.keys(x).length===FIELDS.length&&FIELDS.every(k=>Number.isInteger(x[k]))&&x.item>0&&x.item<=65535&&x.count>0&&x.count<=65535&&ZERO.every(k=>x[k]>=0);
const same=(a,b)=>a===null||b===null?a===b:!!a&&!!b&&Object.keys(a).length===FIELDS.length&&Object.keys(b).length===FIELDS.length&&FIELDS.every(k=>a[k]===b[k]);
const ordinary=(x,n)=>record(x,n)&&x.item===3704&&x.count<=999&&ZERO.every(k=>x[k]===0);
const single=(x,n)=>record(x,n)&&x.count===1&&ZERO.every(k=>x[k]===0);
class InventoryDragUI {
 constructor(view){
  this.v=view;this.element=view.element;this.panel=view.panel;this.world=null;this.generation=0;this.drag=null;this.preview=null;this.lastId=0;this.destroyed=false;
  this.handlers={dragstart:e=>this.start(e),dragover:e=>this.over(e),drop:e=>this.drop(e)};
  for(const [type,handler]of Object.entries(this.handlers))this.element.addEventListener(type,handler);
  this.end=()=>{this.drag=null;this.v.gameplay.paint();this.v.transfer.paint();this.paint()};
  this.escape=e=>{if(e.key==='Escape'&&(this.drag||this.preview)){this.cancel();e.preventDefault()}};
  document.addEventListener('dragend',this.end);document.addEventListener('keydown',this.escape);
 }
 sync(snapshot){
  if(snapshot?.epoch!==this.v.live.epoch)return;
  this.clear();this.world=snapshot.world||null;this.epoch=snapshot.epoch;this.stream=this.v.live.generation;this.snapshotReady=snapshot.ready===true;this.lastId=snapshot.last_event_id||0;this.paint();
 }
 context(){return {generation:this.generation,world:this.world,epoch:this.epoch,stream:this.stream,gameplayGeneration:this.v.gameplay.generation,transferGeneration:this.v.transfer.generation}}
 allowed(){
  const {live,gameplay,transfer,gate}=this.v,w=this.world;
  return !this.destroyed&&!this.panel.hidden&&!!w&&this.snapshotReady&&live.ready&&this.epoch===live.epoch&&this.stream===live.generation&&gameplay.world===w&&transfer.world===w&&w.pets_snapshot_complete===true&&w.skills_snapshot_complete===true&&transfer.ready()&&!gameplay.busy&&!transfer.locked()&&typeof gate==='function'&&!gate();
 }
 current(c){return this.allowed()&&c.generation===this.generation&&c.world===this.world&&c.epoch===this.epoch&&c.stream===this.stream&&c.gameplayGeneration===this.v.gameplay.generation&&c.transferGeneration===this.v.transfer.generation}
 matches(index,expected){return same(expected,this.world?.inventory?.pocket?.[index]??null)&&same(expected,this.v.transfer.pocket[index]??null)}
 valid(p){return this.current(p.context)&&this.matches(p.source,p.sourceItem)&&(p.target===undefined||this.matches(p.target,p.targetItem))}
 cell(e){const node=e.target?.closest?.('[data-slot]');return node&&this.element.contains(node)&&/^(0|[1-7]?[0-9])$/.test(node.dataset.slot)?Number(node.dataset.slot):null}
 isDrag(e){return !!this.drag&&Array.from(e.dataTransfer?.types||[]).includes(MIME)}
 start(e){
  const source=this.cell(e);if(source===null)return false;
  // Do not replace the source DOM during native dragstart.
  this.cancel(false);
  const item=this.world?.inventory?.pocket?.[source];
  if(!this.allowed()||!record(item,source)||!this.matches(source,item)||!e.dataTransfer){e.preventDefault();return false}
  // The payload is only a one-use local token; never parse external slot/item data.
  this.drag={context:this.context(),source,sourceItem:copy(item),pocket:copy(this.world.inventory.pocket),token:crypto.randomUUID()};
  try{e.dataTransfer.setData(MIME,this.drag.token);e.dataTransfer.effectAllowed='copyMove'}catch{this.drag=null;e.preventDefault();return false}
  return true;
 }
 mode(d,target,split){
  if(!slot(target)||target===d.source)return null;
  const t=d.pocket[target]??null;
  if(!t)return split?(ordinary(d.sourceItem,d.source)&&d.sourceItem.count>1?'split':null):'move';
  if(ordinary(d.sourceItem,d.source)&&ordinary(t,target)&&t.count<999)return 'merge';
  return single(d.sourceItem,d.source)&&single(t,target)&&d.sourceItem.item!==t.item?'swap':null;
 }
 over(e){
  const d=this.drag,target=this.cell(e);
  if(!d||!this.isDrag(e)||!this.valid(d)||!this.mode(d,target,e.shiftKey)||!this.matches(target,d.pocket[target]??null))return false;
  e.preventDefault();e.dataTransfer.dropEffect='move';return true;
 }
 drop(e){
  const d=this.drag;this.drag=null; // A failed or repeated drop cannot reuse it.
  if(!d)return false;
  const target=this.cell(e),mode=this.mode(d,target,e.shiftKey);
  let token;try{token=e.dataTransfer?.getData(MIME)}catch{return false}
  if(token!==d.token||!mode||!this.valid(d)||!this.matches(target,d.pocket[target]??null))return false;
  e.preventDefault();
  const p={context:d.context,source:d.source,sourceItem:d.sourceItem,target,targetItem:copy(d.pocket[target]??null),mode,staging:true};
  p.guard=()=>this.preview===p&&this.valid(p);this.preview=p;
  const accepted=mode==='move'?this.v.gameplay.previewInventoryMove(p.source,p.target,p.sourceItem,p.guard):this.v.transfer.previewTransfer(p.source,p.target,p.sourceItem,p.targetItem,p.guard);
  p.staging=false;
  if(!accepted){this.cancel();return false}
  this.v.onPreview?.(mode);this.paint();return this.preview===p;
 }
 owns(p){return p.mode==='move'?this.v.gameplay.inventoryMoveGuard===p.guard:this.v.transfer.previewGuard===p.guard}
 cancel(repaint=true){
  this.drag=null;const p=this.preview;this.preview=null;
  // Only remove our own unsent choice. Receipts/flight ownership are untouched.
  if(p&&this.owns(p)){
   if(p.mode==='move'){this.v.gameplay.cancelInventoryPreview();if(repaint)this.v.gameplay.paint()}
   else if(repaint)this.v.transfer.cancel();else this.v.transfer.resetChoice();
  }
 }
 close(){this.generation++;this.cancel();this.paint()}
 clear(){this.generation++;this.cancel();this.world=null;this.snapshotReady=false;this.paint()}
 event(e){
  if(e.type==='phase'){if(e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;if(e.phase!=='online')this.clear();return}
  if(e.type==='ready'){this.paint();return}
  if(!this.world||e.epoch!==this.epoch||e.epoch!==this.v.live.epoch||this.stream!==this.v.live.generation)return;
  if(e.id!==undefined){if(!Number.isInteger(e.id)||e.id<=this.lastId)return;this.lastId=e.id}
  // Any inventory update during the gesture invalidates its destination snapshot,
  // including change-then-restore before a target is chosen.
  if(['inventory','inventory_delta'].includes(e.type))this.drag=null;
  this.paint();
 }
 paint(){
  if(this.destroyed)return;
  if(this.drag&&!this.valid(this.drag))this.drag=null;
  const p=this.preview;
  if(p&&(!this.valid(p)||(!p.staging&&!this.owns(p))))this.cancel();
  const ready=this.allowed();
  for(const node of this.element.querySelectorAll('[data-slot]')){
   const index=Number(node.dataset.slot),item=this.world?.inventory?.pocket?.[index];
   node.draggable=ready&&record(item,index)&&this.matches(index,item);
  }
 }
 destroy(){
  this.clear();this.destroyed=true;
  for(const [type,handler]of Object.entries(this.handlers))this.element.removeEventListener(type,handler);
  document.removeEventListener('dragend',this.end);document.removeEventListener('keydown',this.escape);
 }
}
InventoryDragUI.MIME=MIME;root.InventoryDragUI=InventoryDragUI;
})(window);
