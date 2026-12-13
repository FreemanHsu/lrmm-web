const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const clone=x=>JSON.parse(JSON.stringify(x));
const item=(slot,count=10,extra={})=>({slot,item:3704,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0,...extra});
class Element {
 constructor(tag='div'){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.style={};this.handlers={};this.hidden=false;this.value='';this.textContent='';this.classList={toggle(){}}}
 set innerHTML(_){throw Error('HTML parsing forbidden')}
 append(...nodes){this.children.push(...nodes);for(const n of nodes)n.parent=this}
 replaceChildren(...nodes){for(const n of this.children)n.parent=null;this.children=[];this.append(...nodes)}
 addEventListener(type,fn){(this.handlers[type]??=new Set()).add(fn)}
 removeEventListener(type,fn){this.handlers[type]?.delete(fn)}
 dispatch(type,event){for(const fn of this.handlers[type]||[])fn(event)}
 setAttribute(name,value){this[name]=value}
 contains(node){return node===this||this.children.some(c=>c.contains(node))}
 closest(){return Object.hasOwn(this.dataset,'slot')?this:this.parent?.closest()||null}
 querySelectorAll(){return this.children.filter(n=>Object.hasOwn(n.dataset,'slot'))}
}
class Transfer {
 constructor(){this.values=new Map();this.effectAllowed='none';this.dropEffect='none'}
 get types(){return [...this.values.keys()]}
 setData(type,value){this.values.set(type,value)}
 getData(type){return this.values.get(type)||''}
}
function fixture(pocket={1:item(1),3:item(3,990),4:item(4,1,{item:5904}),5:item(5,1,{item:5905})},capability){
 const nodes=new Map(),document=new Element(),win={},calls=[];let serial=0,blocked='',id=0;
 document.getElementById=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)};
 document.createElement=tag=>new Element(tag);
 const ctx=vm.createContext({window:win,document,GAME_CATALOG:{items:{},monsters:{}},GAMEPLAY_ASSETS:{},Image:class{},Option:class extends Element{constructor(text,value){super('option');this.textContent=text;this.value=value}},crypto:{randomUUID:()=>`uuid-${++serial}`},structuredClone:clone});
 for(const path of ['gameplay-ui','inventory-transfer-ui','inventory-drag-ui'])vm.runInContext(fs.readFileSync(__dirname+`/../../web/${path}.js`,'utf8'),ctx);
 const live={epoch:7,generation:2,ready:true,post(path,body){let resolve,reject;const pending=new Promise((a,b)=>{resolve=a;reject=b});calls.push({path,body:clone(body),resolve,reject});return pending},refresh:async()=>{}};
 const view={live},w={inventory:{pocket:clone(pocket),equipment:{}},player:{hp:100,max_hp:100,gold:50},entities:{},drops:{},pets:{},pickup_pending:{},pets_snapshot_complete:true,skills_snapshot_complete:true,combat:{}};
 const gameplay=win.gameplay=new win.GameplayUI(view,{}),transfer=win.inventoryTransferUI=new win.InventoryTransferUI(view);
 const node=id=>document.getElementById(id),bag=node('bag-grid'),panel=node('bag-panel'),previews=[];
 const drag=new win.InventoryDragUI({live,gameplay,transfer,element:bag,panel,gate:()=>blocked,onPreview:mode=>previews.push(mode)});
 // Match the root's sibling paint order, including final drag paint.
 const paints=[gameplay.paint.bind(gameplay),transfer.paint.bind(transfer)];let painting=false;
 for(const ui of [gameplay,transfer])ui.paint=()=>{if(painting)return;painting=true;try{for(const paint of paints)paint();drag.paint()}finally{painting=false}};
 const sync=(world=w,cap=capability,v2)=>{gameplay.sync(world);transfer.sync({epoch:live.epoch,ready:live.ready,world,inventory_transfer_capability:cap,inventory_transfer_capability_v2:v2});drag.sync({epoch:live.epoch,ready:live.ready,world})};sync();
 const event=e=>{const event={epoch:live.epoch,id:++id,...e};gameplay.event(event);transfer.event(event);drag.event(event)};
 const gesture=(slot,dataTransfer=new Transfer(),extra={})=>({target:bag.children[slot],dataTransfer,shiftKey:false,prevented:false,preventDefault(){this.prevented=true},...extra});
 const start=(slot=1)=>{const e=gesture(slot);bag.dispatch('dragstart',e);return e};
 const drop=(e,target=2,extra={})=>{const d=gesture(target,e.dataTransfer,extra);const accepted=drag.drop(d);return {accepted,event:d}};
 return {win,document,node,bag,panel,live,w,gameplay,transfer,drag,calls,previews,sync,event,gesture,start,drop,setBlocked(value){blocked=value},get blocked(){return blocked}};
}
let groups=0;async function check(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await check('native grid drag enters whole-stack preview; only explicit existing button posts',async()=>{
  const f=fixture(),before=clone(f.w),e=f.start();assert.equal(e.prevented,false);assert.equal(f.drag.isDrag(e),true);assert.equal(e.dataTransfer.effectAllowed,'copyMove');
  const over=f.gesture(2,e.dataTransfer);assert.equal(f.drag.over(over),true);assert.equal(over.prevented,true);
  assert.equal(f.drop(e).accepted,true);assert.deepEqual(f.previews,['move']);assert.equal(f.calls.length,0);assert.deepEqual(clone(f.w),before);
  assert.equal(f.node('inventory-move').disabled,false);const sent=f.node('inventory-move').onclick();
  assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/inventory/move');assert.deepEqual(f.calls[0].body.expected,item(1));assert.equal(f.calls[0].body.target_slot,2);
  assert.deepEqual(clone(f.w),before);f.calls[0].resolve({status:'pending'});await sent;
 });
 await check('shift empty opens blank split quantity; compatible stack opens merge; swap presets one',async()=>{
  for(const [source,target,shift,mode]of [[1,2,true,'split'],[1,3,false,'merge'],[4,5,false,'swap']]){
   const f=fixture(),e=f.start(source);assert.equal(f.drop(e,target,{shiftKey:shift}).accepted,true);assert.deepEqual(f.previews,[mode]);assert.equal(f.calls.length,0);
   assert.equal(f.transfer.source,source);assert.equal(f.transfer.target,target);assert.equal(f.transfer.quantity,mode==='swap'?'1':'');
   if(mode!=='swap'){assert.equal(f.node('inventory-transfer-confirm').disabled,true);f.transfer.setQuantity('1')}
   assert.equal(f.transfer.choice.mode,mode);const sent=f.node('inventory-transfer-confirm').onclick();assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/inventory/transfer');
   assert.deepEqual(f.calls[0].body.expected_source,f.w.inventory.pocket[source]);assert.deepEqual(f.calls[0].body.expected_target,f.w.inventory.pocket[target]||null);
   f.calls[0].resolve({status:'pending'});await sent;
  }
 });
 await check('leaf drag only previews under v2 and does not fall back to a full-stack swap',async()=>{
  const leaf=(slot,count)=>item(slot,count,{item:357}),f=fixture({1:leaf(1,3),3:leaf(3,998),4:leaf(4,999)});
  const v2={profile_id:'ordinary-stack-transfer-v2',items:[311,319,357,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391],max_count:999};
  assert.equal(f.drop(f.start(),2,{shiftKey:true}).accepted,false);
  f.sync(f.w,null,v2);
  assert.equal(f.drop(f.start(),2,{shiftKey:true}).accepted,true);f.transfer.setQuantity('2');assert.equal(f.transfer.choice.mode,'split');
  f.drag.cancel();assert.equal(f.drop(f.start(),4).accepted,false);
  assert.equal(f.drop(f.start(),3).accepted,true);f.transfer.setQuantity('2');assert.equal(f.transfer.choice,null);
  f.transfer.setQuantity('1');assert.equal(f.transfer.choice.mode,'merge');
  f.sync(f.w,null);await f.transfer.confirm();assert.equal(f.calls.length,0);
  assert.equal(f.drop(f.start(),2).accepted,true);assert.equal(f.previews.at(-1),'move');assert.equal(f.calls.length,0);
 });
 await check('reviewed stack family drag shares current quantity capability and never posts on drop',async()=>{
  const ids=[311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391],cap={profile_id:'ordinary-stack-transfer-v1',items:ids,max_count:999};
  for(const id of ids){
   const f=fixture({1:item(1,3,{item:id}),3:item(3,2,{item:id})},cap);
   assert.equal(f.drop(f.start(),2,{shiftKey:true}).accepted,true);assert.equal(f.transfer.choice,null);f.transfer.setQuantity('1');assert.equal(f.transfer.choice.mode,'split');assert.equal(f.calls.length,0);f.drag.cancel();
   assert.equal(f.drop(f.start(),3).accepted,true);f.transfer.setQuantity('2');assert.equal(f.transfer.choice.mode,'merge');assert.equal(f.calls.length,0);
  }
  for(const capBad of [undefined,{...cap,items:[319]}, {...cap,max_count:1000}]){
   const f=fixture({1:item(1,3,{item:319}),3:item(3,2,{item:319})},capBad);assert.equal(f.drop(f.start(),2,{shiftKey:true}).accepted,false);assert.equal(f.drop(f.start(),3).accepted,false);assert.equal(f.calls.length,0);
  }
  const cross=fixture({1:item(1,3,{item:319}),3:item(3,2,{item:311})},cap);assert.equal(cross.drop(cross.start(),3).accepted,false);assert.equal(cross.calls.length,0);
  const retired=fixture({1:item(1,3,{item:319})},cap),gesture=retired.start();retired.sync(retired.w,null);assert.equal(retired.drop(gesture,2,{shiftKey:true}).accepted,false);assert.equal(retired.calls.length,0);
 });
 await check('same slot occupied incompatibility full stack and unsupported split reject zero POST',async()=>{
  for(const [s,t,shift,pocket]of [[1,1,false],[1,4,false],[4,2,true],[1,3,false,{1:item(1),3:item(3,999)}],[4,5,false,{4:item(4,1,{item:5904}),5:item(5,1,{item:5904})}],[4,5,false,{4:item(4,1,{item:5904,duration:1}),5:item(5,1,{item:5905})}]]){
   const f=fixture(pocket),e=f.start(s);assert.equal(f.drop(e,t,{shiftKey:shift}).accepted,false);assert.equal(f.drag.preview,null);assert.equal(f.calls.length,0);
  }
 });
 await check('external token payload altered token and repeated drop cannot create another preview',async()=>{
  const f=fixture(),external=new Transfer();external.setData(f.win.InventoryDragUI.MIME,'{"source":1,"target":2}');assert.equal(f.drag.drop(f.gesture(2,external)),false);
  const e=f.start();const saved=e.dataTransfer.getData(f.win.InventoryDragUI.MIME);e.dataTransfer.setData(f.win.InventoryDragUI.MIME,'other');assert.equal(f.drop(e).accepted,false);
  e.dataTransfer.setData(f.win.InventoryDragUI.MIME,saved);assert.equal(f.drop(e).accepted,false);
  const next=f.start();assert.equal(f.drop(next).accepted,true);assert.equal(f.drop(next).accepted,false);assert.deepEqual(f.previews,['move']);assert.equal(f.calls.length,0);
 });
 await check('complete source and target snapshots are copied and checked field by field',async()=>{
  for(const field of ['item','count','option','option_level','duration','synergy','synergy_level']){
   const f=fixture(),e=f.start();const old=f.drag.drag.sourceItem[field];f.w.inventory.pocket[1][field]++;
   assert.equal(f.drag.drag.sourceItem[field],old);assert.equal(f.drop(e).accepted,false);assert.equal(f.calls.length,0);
   const t=fixture(),et=t.start();t.transfer.pocket[3][field]++;assert.equal(t.drop(et,3).accepted,false);
  }
 });
 await check('empty source invalid slots incomplete records and incomplete snapshots cannot start',async()=>{
  for(const change of [f=>{f.w.pets_snapshot_complete=false},f=>{f.w.skills_snapshot_complete=false},f=>{f.live.ready=false},f=>{delete f.w.inventory.pocket[1].duration},f=>{f.w.inventory.pocket[1].count=true},f=>{f.w.inventory.pocket[1].extra=0},f=>{f.w.inventory.pocket[1].slot=2}]){
   const f=fixture();change(f);assert.equal(f.start().prevented,true);assert.equal(f.drag.drag,null);assert.equal(f.calls.length,0);
  }
  const f=fixture();assert.equal(f.start(2).prevented,true);const e=f.gesture(1);e.target=new Element();e.target.dataset.slot='1';assert.equal(f.drag.start(e),false);
 });
 await check('source target updates after drop clear unsent move and transfer previews permanently',async()=>{
  for(const [target,shift]of [[2,false],[2,true],[3,false],[5,false]])for(const changed of ['source','target']){
   const f=fixture(),source=target===5?4:1,e=f.start(source);f.drop(e,target,{shiftKey:shift});
   if(target!==5&&shift||target===3)f.transfer.setQuantity('1');
   const index=changed==='source'?source:target,original=f.w.inventory.pocket[index]||null;
   f.event({type:'inventory_delta',slot:index,item:original?{...original,count:original.count+1}:item(index,1)});
   assert.equal(f.drag.preview,null);f.event({type:'inventory_delta',slot:index,item:original});
   assert.equal(f.gameplay.inventorySelection,null);assert.equal(f.transfer.choice,null);await f.transfer.confirm();assert.equal(f.calls.length,0);
  }
 });
 await check('inventory event during drag consumes source and destination snapshot even after restore',async()=>{
  const f=fixture(),e=f.start();f.event({type:'inventory_delta',slot:79,item:item(79,1)});f.event({type:'inventory_delta',slot:79,item:null});
  assert.equal(f.drop(e).accepted,false);assert.equal(f.calls.length,0);
 });
 await check('epoch stream gameplay generation transfer generation and world replacement invalidate',async()=>{
  const changes=[f=>f.live.epoch++,f=>f.live.generation++,f=>f.gameplay.generation++,f=>f.transfer.generation++,f=>{f.gameplay.world=clone(f.w)}];
  for(const change of changes){
   let f=fixture(),e=f.start();change(f);assert.equal(f.drop(e).accepted,false);assert.equal(f.calls.length,0);
   f=fixture();e=f.start();f.drop(e);change(f);await f.node('inventory-move').onclick();assert.equal(f.calls.length,0);assert.equal(f.gameplay.inventorySelection,null);
   f=fixture();e=f.start();f.drop(e,3);f.transfer.setQuantity('1');change(f);await f.transfer.confirm();assert.equal(f.calls.length,0);assert.equal(f.transfer.choice,null);
  }
 });
 await check('same epoch resync new entry and offline phase discard previews without restoring them',async()=>{
  for(const type of ['sync','epoch','phase']){
   const f=fixture(),e=f.start();f.drop(e,3);f.transfer.setQuantity('1');
   if(type==='phase')f.event({type:'phase',phase:'recovering'});else{if(type==='epoch')f.live.epoch++;f.sync(clone(f.w))}
   assert.equal(f.drag.preview,null);assert.equal(f.transfer.choice,null);assert.equal(f.calls.length,0);
  }
 });
 await check('shared local lock invalidates before and after drop, unlocking does not revive',async()=>{
  for(const lock of [f=>f.setBlocked('移动尚未结束'),f=>{f.win.storageUI={busy:true}},f=>{f.win.petHealUI={busy:true}},f=>{f.w.inventory_operation={request_id:'other-intent',status:'unconfirmed'}},f=>{f.gameplay.busy=true}]){
   const f=fixture(),e=f.start();lock(f);assert.equal(f.drop(e).accepted,false);assert.equal(f.calls.length,0);
   const t=fixture(),et=t.start();t.drop(et,3);t.transfer.setQuantity('1');lock(t);t.gameplay.paint();assert.equal(t.drag.preview,null);assert.equal(t.transfer.choice,null);await t.transfer.confirm();assert.equal(t.calls.length,0);
  }
  const f=fixture();f.drop(f.start());f.setBlocked('锁');f.drag.paint();f.setBlocked('');f.drag.paint();assert.equal(f.gameplay.inventorySelection,null);
 });
 await check('confirm rechecks current shared lock without relying on a repaint',async()=>{
  for(const target of [2,3]){const f=fixture();f.drop(f.start(),target);if(target===3)f.transfer.setQuantity('1');f.setBlocked('新锁');if(target===2)await f.node('inventory-move').onclick();else await f.transfer.confirm();assert.equal(f.calls.length,0)}
  const f=fixture();f.drop(f.start(),3);f.transfer.setQuantity('1');f.setBlocked('新锁');f.transfer.selectTarget(2);f.setBlocked('');await f.transfer.confirm();assert.equal(f.calls.length,0);assert.equal(f.transfer.source,null);
 });
 await check('cancel buttons Escape hidden panel and close never post or retain owned previews',async()=>{
  for(const target of [2,3])for(const method of ['cancel','button','escape','hidden','close','destroy']){
   const f=fixture();f.drop(f.start(),target);if(target===3)f.transfer.setQuantity('1');
   if(method==='cancel')f.drag.cancel();else if(method==='button')f.node(target===2?'inventory-cancel':'inventory-transfer-cancel').onclick();
   else if(method==='escape')f.document.dispatch('keydown',{key:'Escape',preventDefault(){}});
   else if(method==='hidden'){f.panel.hidden=true;f.gameplay.paint();f.panel.hidden=false}else f.drag[method]();
   f.drag.paint();assert.equal(f.drag.preview,null);assert.equal(f.gameplay.inventorySelection,null);assert.equal(f.transfer.choice,null);assert.equal(f.calls.length,0);
  }
 });
 await check('drag out and dragend do not create selection; completed drop survives native dragend',async()=>{
  const f=fixture(),e=f.start();f.document.dispatch('dragend',e);assert.equal(f.drop(e).accepted,false);assert.equal(f.calls.length,0);
  const next=f.start();assert.equal(f.drop(next).accepted,true);f.document.dispatch('dragend',next);assert.ok(f.drag.preview);assert.equal(f.calls.length,0);
 });
 await check('close failed drop and cancel preserve sent transfer receipt and single flight',async()=>{
  const f=fixture();f.drop(f.start(4),5);const sent=f.transfer.confirm(),op=clone(f.transfer.operation),flight=f.transfer.flight;
  f.drag.close();f.drag.cancel();assert.equal(f.start().prevented,true);assert.equal(f.drag.drop(f.gesture(2,new Transfer())),false);
  assert.deepEqual(clone(f.transfer.operation),op);assert.equal(f.transfer.flight,flight);assert.equal(f.calls.length,1);assert.equal(f.transfer.locked(),true);
  f.calls[0].resolve({status:'pending'});await sent;assert.equal(f.transfer.operation.status,'pending');
 });
 await check('old drag cancellation cannot erase a later ordinary selection',async()=>{
  const f=fixture();f.drop(f.start());f.gameplay.selectInventory(4);f.drag.cancel();assert.equal(f.gameplay.inventorySelection.source_slot,4);
  const t=fixture();t.drop(t.start(),3);t.transfer.selectSource(4);t.transfer.selectTarget(5);t.drag.cancel();assert.equal(t.transfer.choice.mode,'swap');assert.equal(t.calls.length,0);
 });
 await check('old epoch and duplicate events do not cancel a current gesture',async()=>{
  const f=fixture(),e=f.start();f.drag.event({type:'inventory_delta',epoch:6,id:9,slot:1,item:null});assert.ok(f.drag.drag);
  f.drag.event({type:'noop',epoch:7,id:5});f.drag.event({type:'inventory_delta',epoch:7,id:5,slot:1,item:null});assert.ok(f.drag.drag);assert.equal(f.drop(e).accepted,true);
 });
 await check('read-only paint keeps click controls and all valid inventory rows draggable',async()=>{
  const f=fixture();assert.equal(f.bag.children[1].draggable,true);assert.equal(f.bag.children[4].draggable,true);assert.equal(f.bag.children[2].draggable,false);
  f.node('bag-grid').onclick({target:f.bag.children[1]});f.node('bag-grid').onclick({target:f.bag.children[2]});assert.equal(f.gameplay.inventoryDestination,2);assert.equal(f.calls.length,0);
 });
 console.log(`Inventory drag UI: ${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
