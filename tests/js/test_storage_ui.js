'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element{constructor(){this.children=[];this.textContent='';this.hidden=false;this.disabled=false;this.attributes={}}replaceChildren(...v){this.children=v}append(...v){this.children.push(...v)}insertBefore(v,target){const i=this.children.indexOf(target);this.children.splice(i<0?this.children.length:i,0,v)}setAttribute(k,v){this.attributes[k]=v}}
function fixture(){
 const nodes=new Map(),calls=[];let serial=0,refreshes=0;const window={};
 const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)},createElement(){return new Element()}};
 const context=vm.createContext({window,document,structuredClone,Option:class extends Element{constructor(label,value){super();this.textContent=label;this.value=value}},crypto:{randomUUID:()=>`storage-${++serial}`}});
 vm.runInContext(fs.readFileSync('web/storage-ui.js','utf8'),context);
 const live={ready:true,epoch:4,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}))},async refresh(){refreshes++}};
 const world={map:'057',entities:{'5:7':{key:'5:7',kind:5,id:7,resource:84,cell:[72,82]}}};
 const ui=new window.StorageUI({live,storageGate:()=>''});ui.sync({world,storage_capabilities:{84:{map:'057',open:true}},storage_session:{closed:true}});ui.select(world.entities['5:7']);
 const flow=(extra={})=>({session_id:'storage-1',generation:1,closed:false,pending:null,state:{complete:true,revision:1,catalog:{unowned:0,item_capacity:20,pet_capacity:20,items:{}},item_details:{}},...extra});
 const event=(state,extra={})=>ui.event({type:'storage_session',epoch:4,state,...extra});
 return {ui,live,world,calls,nodes,flow,event,get refreshes(){return refreshes}};
}
const item=(slot,item=8115,count=10,extra={})=>({slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0,...extra});
function stacked(direction='deposit'){
 const f=fixture();f.world.inventory={pocket:direction==='deposit'?{3:item(3)}:{}};
 Object.assign(f.ui.capabilities[84],{item_ids:[5904,8115],stack_limits:{8115:999}});
 const flow=f.flow({npc_key:'5:7',resource:84});
 if(direction==='withdraw'){flow.state.catalog.items={3:{slot:3,item:8115,count:10}};flow.state.item_details={3:item(3)}}
 f.event(flow);return f;
}
function stored(f,records,capacity=20){
 f.ui.flow.state.item_details=records;f.ui.flow.state.catalog.items=Object.fromEntries(Object.entries(records).map(([k,r])=>[k,{slot:r.slot,item:r.item,count:r.count}]));f.ui.flow.state.catalog.item_capacity=capacity;
}
function quantity(f,value){f.ui.quantityInput.value=value;f.ui.quantityInput.oninput()}
{
 const f=stacked(),panel=f.nodes.get('storage-deposit');
 assert.match(panel.children[0].textContent,/存入.*背包槽/);
 f.world.inventory.pocket={};f.ui.paint();
 assert.match(panel.children[0].textContent,/物品仓库为空.*5904.*8115/);
 f.ui.flow.state.catalog.items={0:{slot:0,item:8115,count:3}};f.ui.paint();
 assert.match(panel.children[0].textContent,/先查看/);
 f.ui.flow.pending=true;f.ui.paint();
 assert.equal(panel.children.length,0);
 assert.equal(f.calls.length,0);
}
(async()=>{
 let f=fixture(),p=f.ui.read('open');assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/storage/open');assert.equal(f.calls[0].body.expected_resource,84);
 f.calls[0].resolve({status:'pending'});await p;assert.ok(f.ui.busy);await f.ui.read('open');assert.equal(f.calls.length,1,'HTTP pending cannot unlock another request');
 f.event(f.flow());assert.equal(f.ui.busy,false);assert.equal(f.nodes.get('storage-content').hidden,false);
 p=f.ui.close();assert.equal(f.calls[1].path,'/api/storage/close');f.event(f.flow({closed:true}));f.calls[1].resolve({closed:true});await p;assert.equal(f.nodes.get('storage-content').hidden,true);
 f=fixture();p=f.ui.read('open');f.event(f.flow());f.calls[0].reject(Error('late'));await p;assert.equal(f.refreshes,0);assert.equal(f.ui.busy,false,'SSE wins late HTTP failure');
 f=fixture();p=f.ui.read('open');f.calls[0].reject(Error('network'));await p;assert.equal(f.refreshes,1);assert.ok(f.ui.busy);await f.ui.read('open');assert.equal(f.calls.length,1);
 f=fixture();p=f.ui.read('open');f.calls[0].reject(Object.assign(Error('请靠近仓库'),{serverRejected:true}));await p;assert.equal(f.ui.busy,false);assert.equal(f.refreshes,0);assert.match(f.nodes.get('storage-status').textContent,/靠近/);
 f=fixture();const state=f.flow();state.state.catalog.items['3']={slot:3,item:8115,count:2};f.event(state);p=f.ui.detail(3);assert.equal(f.calls[0].body.revision,1);assert.equal(f.calls[0].body.expected.count,2);f.event(f.flow({closed:true}));f.calls[0].resolve({status:'received'});await p;
 f.ui.event({type:'storage_session',epoch:3,state});assert.equal(f.ui.flow.closed,true,'old epoch cannot revive window');
 f.ui.event({type:'phase',epoch:5,phase:'reconnecting'});assert.equal(f.nodes.get('storage-content').hidden,true);assert.equal(f.ui.world,null);
 f=fixture();f.world.player={gold:9000};f.world.inventory={pocket:{3:{slot:3,item:5904,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}}};f.ui.capabilities[84].item_ids=[5904];const econ=f.flow({npc_key:'5:7',resource:84});f.event(econ);
 f.ui.preview('deposit',3);assert.ok(f.ui.choice);f.nodes.get('storage-cancel').onclick();assert.equal(f.calls.length,0);assert.equal(f.ui.choice,null);
 f.ui.preview('deposit',3);p=f.ui.confirm();assert.equal(f.calls[0].path,'/api/storage/item');assert.equal(f.calls[0].body.quantity,1);await f.ui.confirm();assert.equal(f.calls.length,1);
 const id=f.calls[0].body.request_id;f.ui.event({type:'storage_operation',epoch:4,operation:{kind:'storage_item',request_id:id,epoch:4,status:'confirmed'}});f.calls[0].reject(Error('late economic error'));await p;assert.equal(f.ui.operation.status,'confirmed');assert.equal(f.refreshes,0);assert.equal(f.ui.operationFlight,null);
 f.ui.event({type:'storage_operation',epoch:4,operation:{kind:'storage_item',request_id:id,epoch:4,status:'pending'}});assert.equal(f.ui.operation.status,'confirmed');
 f=fixture();f.world.player={gold:9000};const purchase=f.flow({npc_key:'5:7',resource:84,quote:{request_id:'quote',current_state:0,price:1000}});Object.assign(purchase.state.catalog,{unowned:1,item_capacity:0,pet_capacity:0});f.event(purchase);f.ui.preview('purchase');assert.ok(f.ui.choice);f.world.player.gold=8999;await f.ui.confirm();assert.equal(f.calls.length,0,'changed balance invalidates preview');
 f=fixture();const expanded=f.flow({npc_key:'5:7',resource:84});Object.assign(expanded.state,{epoch:4});Object.assign(expanded.state.catalog,{item_capacity:50,pet_capacity:50});
 const paid={kind:'storage_purchase',request_id:'paid',status:'confirmed',epoch:4,npc_key:'5:7',npc_resource:84,catalog_before:{item_capacity:40,pet_capacity:40}};
 f.ui.selected=null;f.ui.sync({world:f.world,storage_capabilities:f.ui.capabilities,storage_session:expanded,storage_purchase_operation:paid});
 assert.equal(f.ui.selected,'5:7');assert.equal(f.nodes.get('storage-status').textContent,'仓库目录已同步。');assert.match(f.nodes.get('storage-operation-status').textContent,/当前容量已同步/);assert.equal(f.calls.length,0,'restore display sends nothing');
 expanded.state.complete=false;f.ui.paint();assert.match(f.nodes.get('storage-operation-status').textContent,/请重新打开/);
 expanded.state.complete=true;f.ui.operation={...paid,prior_session:true};f.ui.paint();assert.doesNotMatch(f.nodes.get('storage-operation-status').textContent,/当前容量已同步/);
 f.ui.operation=paid;expanded.state.epoch=3;f.ui.paint();assert.doesNotMatch(f.nodes.get('storage-operation-status').textContent,/当前容量已同步/);
 // A trusted capability enables local quantity editing; no asset predictions or POSTs.
 f=stacked();const before=JSON.stringify(f.world);f.ui.preview('deposit',3);
 assert.equal(f.ui.quantityInput.value,'1');assert.equal(f.ui.quantityInput.max,'10');assert.equal(f.ui.quantityLabel.hidden,false);
 assert.ok(Object.isFrozen(f.ui.choice.body.expected_source));assert.ok(Object.isFrozen(f.ui.choice.context.state.catalog));
 quantity(f,'7');assert.equal(f.ui.choice.body.quantity,7);assert.match(f.nodes.get('storage-confirm-text').textContent,/7 件/);
 for(const value of ['', '0', '-1', '11', '1.5', '1e0', 'NaN', 'Infinity', 'true']){
  quantity(f,value);assert.equal(f.nodes.get('storage-confirm').disabled,true,value);assert.match(f.ui.quantityError.textContent,/1 至 10/);await f.ui.confirm();assert.equal(f.calls.length,0);
 }
 quantity(f,'10');assert.equal(f.nodes.get('storage-confirm').disabled,false);assert.equal(JSON.stringify(f.world),before);
 f.nodes.get('storage-cancel').onclick();assert.equal(f.ui.choice,null);assert.equal(f.calls.length,0);assert.equal(f.ui.quantityLabel.hidden,true);
 for(const direction of ['deposit','withdraw']){
  f=stacked(direction);f.ui.preview(direction,3);quantity(f,'6');p=f.ui.confirm();await f.ui.confirm();assert.equal(f.calls.length,1);
  assert.equal(f.calls[0].body.quantity,6);assert.equal(f.calls[0].body.expected_source.count,10);assert.equal(f.calls[0].body.direction,direction);
  assert.deepEqual(Object.keys(f.calls[0].body).sort(),['direction','epoch','expected_source','generation','quantity','request_id','revision','session_id','source_slot']);
  const requestId=f.calls[0].body.request_id;
  f.ui.event({type:'storage_operation',epoch:4,operation:{kind:'storage_item',epoch:4,request_id:requestId,status:'confirmed'}});
  f.calls[0].reject(Error('late'));await p;assert.equal(f.refreshes,0);assert.equal(f.ui.operation.status,'confirmed');
 }
 // Only an explicitly offered ordinary glove can use the non-stack path.
 for(const direction of ['deposit','withdraw']){
  f=stacked(direction);const glove=item(3,5917,1),cap=f.ui.capabilities[84];
  if(direction==='deposit')f.world.inventory.pocket={3:glove};else stored(f,{3:glove});
  assert.equal(f.ui.candidate(direction,3),null);
  cap.item_ids.push(5917);assert.equal(f.ui.candidate(direction,3).expected_source.item,5917);
  assert.equal(f.ui.candidate(direction,3,2),null);
  cap.stack_limits[5917]=999;assert.equal(f.ui.candidate(direction,3),null);delete cap.stack_limits[5917];
  for(const field of ['option','option_level','duration','synergy','synergy_level']){
   glove[field]=1;assert.equal(f.ui.candidate(direction,3),null);glove[field]=0;
  }
  if(direction==='deposit')stored(f,{0:item(0,5917,1)});else f.world.inventory.pocket={0:item(0,5917,1)};
  assert.equal(f.ui.candidate(direction,3),null);assert.equal(f.calls.length,0);
 }
 f=stacked();f.world.inventory.pocket={3:item(3,357,1)};
 f.ui.capabilities[84].item_ids.push(357);f.ui.capabilities[84].stack_limits[357]=999;
 assert.equal(f.ui.candidate('deposit',3),null);assert.equal(f.calls.length,0);
 f.ui.paint();assert.doesNotMatch(f.nodes.get('storage-deposit').children[0].textContent,/357/);
 // Full storage may merge, but quantity cannot be split across multiple heaps.
 f=stacked();stored(f,{0:item(0,8115,998),1:item(1,8115,994)},2);
 assert.ok(f.ui.candidate('deposit',3,5),'skip insufficient first stack, use later fitting stack');
 assert.equal(f.ui.candidate('deposit',3,6),null,'do not split quantity over two stacks');
 f.ui.preview('deposit',3);quantity(f,'6');assert.match(f.ui.quantityError.textContent,/目的地无法容纳/);assert.equal(f.nodes.get('storage-confirm').disabled,true);
 quantity(f,'5');assert.equal(f.nodes.get('storage-confirm').disabled,false);
 stored(f,{0:item(0,8115,999)},2);assert.ok(f.ui.candidate('deposit',3,10),'fallback to empty slot');
 stored(f,{0:item(0,5904,1)},1);assert.equal(f.ui.candidate('deposit',3,1),null,'full without merge target');
 stored(f,{2:item(2,8115,900),0:item(0,5904,1)},1);assert.equal(f.ui.candidate('deposit',3,1),null,'capacity-external heap is not a merge target');
 // Every same-ID target must be ordinary and bounded, including out-of-capacity records.
 for(const field of ['option','option_level','duration','synergy','synergy_level']){
  f=stacked();stored(f,{30:item(30,8115,1,{[field]:1})});assert.equal(f.ui.candidate('deposit',3),null,field);
 }
 f=stacked();stored(f,{0:item(0,8115,1000)});assert.equal(f.ui.candidate('deposit',3),null);
 f=stacked();f.world.inventory.pocket[3].count=1000;assert.equal(f.ui.candidate('deposit',3),null);
 f=stacked();delete f.ui.capabilities[84].stack_limits;assert.equal(f.ui.candidate('deposit',3),null,'absence never enables a stack');
 for(const limit of [null,0,-1,1.5,'999',true,65536]){f=stacked();f.ui.capabilities[84].stack_limits[8115]=limit;assert.equal(f.ui.candidate('deposit',3),null)}
 f=stacked();f.ui.capabilities[84].item_ids=[5904];assert.equal(f.ui.candidate('deposit',3),null,'limit alone is insufficient');
 f=stacked('withdraw');f.ui.flow.state.catalog.items={};assert.equal(f.ui.candidate('withdraw',3),null,'details absent from the current directory are not a source');
 f=stacked('withdraw');f.ui.flow.state.item_details={};assert.equal(f.ui.candidate('withdraw',3),null,'summary alone is not a complete source');
 f=stacked('withdraw');f.world.inventory.pocket=Object.fromEntries(Array.from({length:80},(_,i)=>[i,item(i,i===0?8115:5904,1)]));
 assert.equal(f.ui.candidate('withdraw',3,5),null,'full 80-slot pocket refuses even if a heap fits');delete f.world.inventory.pocket[79];assert.ok(f.ui.candidate('withdraw',3,5));
 // Frozen before-images cover unrelated assets as well as the source and directory.
 for(const mutate of [f=>{f.world.inventory.pocket[3].count--},f=>{f.world.inventory.pocket[4]=item(4,5904,1)},f=>{f.ui.flow.state.revision++},f=>{f.ui.flow.generation++},f=>{f.live.epoch++},f=>{f.ui.capabilities[84].stack_limits[8115]=500}]){
  f=stacked();f.ui.preview('deposit',3);mutate(f);await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.choice,null);
 }
 f=stacked();f.ui.preview('deposit',3);quantity(f,'4');f.event(structuredClone(f.ui.flow));assert.equal(f.ui.choice.body.quantity,4,'same directory SSE is harmless');
 const newer=structuredClone(f.ui.flow);newer.state.revision++;f.event(newer);assert.equal(f.ui.choice,null);assert.match(f.nodes.get('storage-status').textContent,/重新选择/);
 f=stacked();f.ui.preview('deposit',3);f.ui.sync({world:f.world,storage_capabilities:f.ui.capabilities,storage_session:f.ui.flow});assert.equal(f.ui.choice,null,'refresh invalidates preview');
 f=stacked();f.ui.preview('deposit',3);p=f.ui.confirm();f.calls[0].reject(Error('unknown'));await p;assert.equal(f.refreshes,1);await f.ui.confirm();f.ui.preview('deposit',3);assert.equal(f.calls.length,1,'unknown never retries');assert.ok(f.ui.busy);
 f=stacked();f.ui.preview('deposit',3);p=f.ui.confirm();f.live.epoch=5;f.ui.sync({world:f.world,storage_capabilities:f.ui.capabilities,storage_session:f.ui.flow});f.ui.preview('deposit',3);const next=f.ui.confirm();
 f.calls[0].reject(Object.assign(Error('old'),{serverRejected:true}));await p;assert.equal(f.ui.operationFlight.id,f.calls[1].body.request_id);assert.equal(f.refreshes,0);
 f.ui.event({type:'storage_operation',epoch:4,operation:{kind:'storage_item',epoch:4,request_id:f.calls[0].body.request_id,status:'confirmed'}});assert.ok(f.ui.operationFlight);
 f.ui.event({type:'storage_operation',epoch:5,operation:{kind:'storage_item',epoch:5,request_id:f.calls[1].body.request_id,status:'confirmed'}});f.calls[1].resolve({});await next;
 // Existing 500k purchase semantics remain separate from item quantity controls.
 f=fixture();f.world.player={gold:500000};const upgrade=f.flow({npc_key:'5:7',resource:84,quote:{request_id:'upgrade',current_state:3,price:500000}});Object.assign(upgrade.state.catalog,{item_capacity:40,pet_capacity:40});f.event(upgrade);f.ui.preview('purchase');assert.ok(f.ui.choice);assert.equal(f.ui.quantityLabel.hidden,true);
 p=f.ui.confirm();assert.equal(f.calls[0].path,'/api/storage/purchase');assert.equal(f.calls[0].body.expected_quote.price,500000);assert.equal('quantity' in f.calls[0].body,false);f.calls[0].resolve({});await p;
 console.log('PASS storage UI: quantity editing/cancel/single POST, trusted stack bounds/merge/full pocket, frozen previews, refresh/epoch/SSE/HTTP races, unknown/no retry and purchase regressions');
})().catch(e=>{console.error(e);process.exitCode=1});
