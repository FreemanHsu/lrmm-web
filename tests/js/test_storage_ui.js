'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element{constructor(){this.children=[];this.textContent='';this.hidden=false;this.disabled=false}replaceChildren(...v){this.children=v}append(...v){this.children.push(...v)}}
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
 console.log('PASS storage UI: pending lock, explicit close, SSE/HTTP ordering, unknown/no retry, refusal, detail revision and old epoch');
})().catch(e=>{console.error(e);process.exitCode=1});
