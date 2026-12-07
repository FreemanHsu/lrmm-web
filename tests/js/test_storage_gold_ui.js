'use strict';
// Synthetic UI/transport tests only: no real packets, server, account or saved assets.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element{
 constructor(){this.children=[];this.textContent='';this.hidden=false;this.disabled=false;this.attributes={}}
 replaceChildren(...v){this.children=v}append(...v){this.children.push(...v)}
 insertBefore(v,target){const i=this.children.indexOf(target);this.children.splice(i<0?this.children.length:i,0,v)}
 setAttribute(k,v){this.attributes[k]=v}
}
const copy=structuredClone,C=4200000000;
function fixture(gold=9000,stored=100){
 const nodes=new Map(),calls=[];let serial=0,refreshes=0,gate='';const window={};
 const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)},createElement(){return new Element()}};
 const context=vm.createContext({window,document,structuredClone,Option:class extends Element{constructor(label,value){super();this.textContent=label;this.value=value}},crypto:{randomUUID:()=>`gold-${++serial}`}});
 vm.runInContext(fs.readFileSync('web/storage-ui.js','utf8'),context);
 const live={ready:true,epoch:4,generation:2,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}))},async refresh(){refreshes++}};
 const world={map:'057',player:{entity_id:22,gold,level:6,hp:22},inventory:{pocket:{},equipment:{}},pets_snapshot_complete:true,skills_snapshot_complete:true,pets:{'0:0':{storage:0,slot:0,generation:1,resource:208,hp:10,stats:[1,2]}},skills:{},quests:{},entities:{'5:7':{key:'5:7',kind:5,id:7,resource:84,cell:[72,82]}}};
 const flow={session_id:'warehouse',generation:1,npc_key:'5:7',resource:84,closed:false,pending:null,state:{epoch:4,complete:true,revision:2,catalog:{unowned:0,item_capacity:60,pet_capacity:60,stored_gold:stored,items:{},pets:{}},item_details:{}}};
 const state={world,storage_capabilities:{84:{map:'057',open:true,gold:true,max_gold:C}},storage_session:flow};
 const ui=new window.StorageUI({live,storageGate:()=>gate});ui.sync(state);
 const event=op=>ui.event({type:'storage_gold_operation',epoch:live.epoch,operation:op});
 const receipt=(status='pending',extra={})=>{const b=calls.at(-1).body;return {kind:'storage_gold',epoch:b.epoch,session_id:b.session_id,generation:b.generation,request_id:b.request_id,direction:b.direction,amount:b.amount,gold_before:b.expected_gold,stored_gold_before:b.expected_stored_gold,status,transfer_possible:true,gold_observed:status==='confirmed',stored_gold_observed:status==='confirmed',...extra}};
 const amount=value=>{ui.goldInput.value=value;ui.goldInput.oninput()};
 return {ui,live,world,flow,state,calls,nodes,event,receipt,amount,set gate(v){gate=v},get refreshes(){return refreshes},get serial(){return serial}};
}
(async()=>{
 let f=fixture();assert.equal(f.ui.goldPanel.id,'storage-gold');assert.match(f.ui.goldBalance.textContent,/9000 GP.*100 GP/);
 assert.equal(f.ui.goldButtons.deposit.disabled,false);f.ui.goldButtons.deposit.onclick();assert.equal(f.ui.goldInput.value,'');assert.equal(f.nodes.get('storage-confirm').disabled,true);assert.equal(f.ui.quantityLabel.hidden,true);
 const before=JSON.stringify(f.world);f.ui.goldMax.onclick();assert.equal(f.ui.goldInput.value,'9000');assert.equal(f.calls.length,0);assert.equal(f.serial,0);
 f.nodes.get('storage-cancel').onclick();assert.equal(f.ui.choice,null);assert.equal(f.calls.length,0);assert.equal(JSON.stringify(f.world),before);
 for(const direction of ['deposit','withdraw']){
  f=fixture(C,C);f.ui.goldButtons[direction].onclick();assert.equal(f.ui.goldInput.value,'');f.ui.goldMax.onclick();assert.equal(f.ui.goldInput.value,String(C));assert.equal(f.nodes.get('storage-confirm').disabled,false);assert.equal(f.ui.goldError.textContent,`${direction==='deposit'?'仓库':'携带'}金币将超过 4200000000 GP 上限。`);
  for(const text of ['', '0','-1','1.5','1e3',' 1','1 ','true','Infinity','4200000001','4294967295','00000000001']){
   f.amount(text);assert.equal(f.nodes.get('storage-confirm').disabled,true,text);await f.ui.confirm();assert.equal(f.calls.length,0);
  }
  f.amount('1');let p=f.ui.confirm();await f.ui.confirm();assert.equal(f.calls.length,1);assert.equal(f.serial,1);assert.equal(f.calls[0].path,'/api/storage/gold');
  assert.deepEqual(Object.keys(f.calls[0].body).sort(),['amount','direction','epoch','expected_gold','expected_stored_gold','generation','request_id','revision','session_id']);assert.equal(f.calls[0].body.direction,direction);assert.equal(f.calls[0].body.amount,1);
  assert.ok(f.ui.busy);assert.equal(f.ui.goldButtons.withdraw.disabled,true);await f.ui.read('open');f.ui.preview('purchase');f.ui.previewGold(direction);assert.equal(f.calls.length,1);
  assert.equal(f.world.player.gold,C);assert.equal(f.flow.state.catalog.stored_gold,C,'no local debit');
  f.event(f.receipt('rejected',{raw_result:direction==='deposit'?3:4,transfer_possible:false}));f.calls[0].resolve({status:'rejected'});await p;assert.equal(f.ui.busy,false);assert.match(f.nodes.get('storage-operation-status').textContent,/超过上限/);assert.equal(f.ui.operation.raw_result,direction==='deposit'?3:4);
 }
 // Zero MAX remains invalid; source shortfall is advisory, preserving original confirmation.
 f=fixture(0,0);f.ui.previewGold('deposit');f.ui.maxGold();assert.equal(f.ui.goldInput.value,'0');assert.equal(f.nodes.get('storage-confirm').disabled,true);f.amount('1');assert.equal(f.nodes.get('storage-confirm').disabled,false);assert.equal(f.ui.goldError.textContent,'携带金币不足。');
 for(const [raw,text] of [[2,/仓库尚未开通/],[3,/仓库已经满了，不能再存放更多的物品/],[4,/物品栏已满，不能再携带更多物品/],[9,/游戏币不足，请携带足够的游戏币（仓库金币不足）/]]){
  f=fixture();f.ui.previewGold('withdraw');f.amount('101');const p=f.ui.confirm();f.event(f.receipt('rejected',{raw_result:raw,transfer_possible:false}));f.calls[0].resolve({});await p;assert.match(f.nodes.get('storage-operation-status').textContent,text);assert.equal(f.ui.operation.raw_result,raw);
 }
 // All authoritative context changes revoke an unsent choice without creating UUIDs.
 const mutations=[f=>f.world.player.gold++,f=>f.flow.state.catalog.stored_gold++,f=>f.flow.state.revision++,f=>f.flow.generation++,f=>f.flow.session_id='new',f=>f.live.epoch++,f=>f.live.generation++,f=>f.world.map='111',f=>f.world.inventory.pocket[0]={item:1},f=>f.world.inventory.equipment[0]={item:1},f=>f.world.pets['0:0'].generation++,f=>f.world.skills.a=1,f=>f.world.quests.a=1,f=>f.flow.closed=true,f=>f.world.pets_snapshot_complete=false,f=>f.ui.capabilities[84].max_gold=1];
 for(const mutate of mutations){f=fixture();f.ui.previewGold('deposit');f.amount('1');mutate(f);await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.serial,0);assert.equal(f.ui.choice,null)}
 f=fixture();f.ui.previewGold('deposit');f.amount('1');f.world.player.hp++;f.world.player.stats=[2,3];f.world.pets['0:0'].hp++;f.world.pets['0:0'].stats=[7,8];f.ui.paint();assert.ok(f.ui.choice,'natural active HP/MP/stats do not change ownership');
 f.gate='等待其它资产操作';f.ui.paint();await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.nodes.get('storage-confirm').disabled,true);
 for(const mutate of [f=>delete f.ui.capabilities[84].gold,f=>f.ui.capabilities[84].max_gold=4294967295,f=>f.world.player.gold=C+1,f=>f.flow.state.catalog.stored_gold=-1,f=>f.flow.state.catalog.unowned=1,f=>f.flow.state.complete=false,f=>f.world.skills_snapshot_complete=false,f=>delete f.world.inventory.equipment]){
  f=fixture();mutate(f);f.ui.previewGold('deposit');assert.equal(f.ui.choice,null);
 }
 // A complete dual-observation receipt wins over late HTTP; unrelated/old receipts cannot settle it.
 f=fixture();f.ui.previewGold('deposit');f.amount('2');let p=f.ui.confirm();
 for(const delta of [{epoch:3},{session_id:'old'},{generation:0},{request_id:'old'},{kind:'storage_item'},{direction:'withdraw'},{amount:3},{gold_before:1},{stored_gold_before:1},{prior_session:true},{gold_observed:false},{stored_gold_observed:false},{transfer_possible:false}]){f.event(f.receipt('confirmed',delta));assert.ok(f.ui.operationFlight);assert.equal(f.ui.operation,null)}
 f.event(f.receipt());assert.equal(f.ui.operation.status,'pending');f.event(f.receipt('confirmed'));f.calls[0].reject(Error('late transport failure'));await p;assert.equal(f.refreshes,0);assert.equal(f.ui.operation.status,'confirmed');assert.equal(f.world.player.gold,9000,'receipts never manufacture balances');
 f.event(f.receipt());assert.equal(f.ui.operation.status,'confirmed');
 f.world.player.gold=8998;f.flow.state.catalog.stored_gold=102;f.ui.paint();assert.match(f.ui.goldBalance.textContent,/8998 GP.*102 GP/);
 // A second owned tab may start a new canonical operation after this tab's terminal record.
 const previous=copy(f.ui.operation),external={...previous,request_id:'another-tab',status:'pending',gold_before:8998,stored_gold_before:102,gold_observed:false,stored_gold_observed:false};
 f.event({...external,session_id:'old'});assert.equal(f.ui.operation.request_id,previous.request_id,'old session cannot replace history');
 f.event(external);assert.equal(f.ui.operation.request_id,'another-tab');assert.ok(f.ui.busy);assert.equal(f.ui.goldButtons.deposit.disabled,true);f.ui.previewGold('withdraw');await f.ui.read('open');assert.equal(f.calls.length,1,'observed external pending blocks local assets');
 f.event(previous);assert.equal(f.ui.operation.status,'pending','late prior terminal cannot unlock new pending');
 f.event({...external,status:'confirmed',gold_observed:true,stored_gold_observed:true});assert.equal(f.ui.busy,false);assert.equal(f.nodes.get('storage-operation-status').textContent,'金币存取已确认。');
 f.ui.sync({...f.state,storage_gold_operation:{...previous,prior_session:true}});f.event({...external,request_id:'after-history'});assert.equal(f.ui.operation.request_id,'after-history');assert.ok(f.ui.busy,'new current pending replaces prior-session history');
 f.event({...external,request_id:'conflicting-pending'});f.event({...external,request_id:'conflicting-pending'});await Promise.resolve();assert.equal(f.ui.operation.request_id,'after-history','two current pending identities are never silently replaced');assert.ok(f.ui.busy);assert.equal(f.refreshes,1,'ambiguous pending refreshes once without POST');assert.equal(f.calls.length,1);
 // A refresh may settle this tab's flight A while canonical B is already pending elsewhere.
 f=fixture();f.ui.previewGold('deposit');f.amount('1');p=f.ui.confirm();
 const historyA=f.receipt('confirmed'),pendingB={...historyA,request_id:'snapshot-tab-B',status:'pending',gold_before:8999,stored_gold_before:101,gold_observed:false,stored_gold_observed:false};
 const snapshot={...f.state,storage_gold_operation:pendingB,storage_gold_operations:[historyA,pendingB]},savedHistory=JSON.stringify(historyA);
 f.ui.sync(snapshot);assert.equal(f.ui.operationFlight,null);assert.equal(f.ui.operation.request_id,pendingB.request_id);assert.equal(f.ui.operation.status,'pending');assert.ok(f.ui.busy);assert.equal(f.ui.goldButtons.deposit.disabled,true);assert.equal(f.ui.goldButtons.withdraw.disabled,true);assert.equal(JSON.stringify(historyA),savedHistory,'settled A history remains terminal');
 f.ui.previewGold('deposit');await f.ui.read('open');assert.equal(f.calls.length,1);f.calls[0].reject(Object.assign(Error('late A HTTP'),{serverRejected:true}));await p;assert.equal(f.refreshes,0);assert.equal(f.ui.operation.request_id,pendingB.request_id);assert.ok(f.ui.busy);
 f.event(historyA);assert.equal(f.ui.operation.status,'pending','late A terminal cannot replace canonical B');f.event({...pendingB,status:'confirmed',gold_observed:true,stored_gold_observed:true});assert.equal(f.ui.operation.request_id,pendingB.request_id);assert.equal(f.ui.busy,false);assert.equal(f.ui.goldButtons.deposit.disabled,false);assert.equal(f.nodes.get('storage-operation-status').textContent,'金币存取已确认。');assert.equal(f.calls.length,1);
 // Unknown stays blocked after a same-epoch refresh and never upgrades from recovered balances.
 f=fixture();f.ui.previewGold('deposit');f.amount('1');p=f.ui.confirm();f.calls[0].reject(Error('lost'));await p;assert.equal(f.refreshes,1);assert.ok(f.ui.busy);f.event(f.receipt('unconfirmed'));const unknown=copy(f.ui.operation);
 f.ui.sync({...f.state,storage_gold_operation:unknown,storage_gold_operations:[unknown]});assert.equal(f.calls.length,1);assert.ok(f.ui.busy);f.event({...unknown,status:'confirmed',gold_observed:true,stored_gold_observed:true});assert.equal(f.ui.operation.status,'unconfirmed');
 f.live.epoch=5;f.live.generation++;f.ui.sync({...f.state,storage_gold_operation:{...unknown,prior_session:true},storage_gold_operations:[{...unknown,prior_session:true}]});assert.equal(f.ui.busy,false);assert.match(f.nodes.get('storage-operation-status').textContent,/上次操作记录：操作结果未明/);assert.doesNotMatch(f.nodes.get('storage-operation-status').textContent,/已确认/);assert.equal(f.calls.length,1);
 // Generation/epoch changes isolate both HTTP failures and late warehouse SSE.
 f=fixture();f.ui.previewGold('deposit');f.amount('1');p=f.ui.confirm();f.live.generation++;f.calls[0].reject(Object.assign(Error('old HTTP'),{serverRejected:true}));await p;assert.ok(f.ui.operationFlight);assert.equal(f.refreshes,0);
 f=fixture();f.ui.previewGold('deposit');f.amount('1');p=f.ui.confirm();const old=f.receipt('confirmed');f.live.epoch=5;f.ui.sync(f.state);f.ui.previewGold('withdraw');f.amount('2');const next=f.ui.confirm();f.event(old);f.calls[0].reject(Object.assign(Error('old'),{serverRejected:true}));await p;assert.equal(f.ui.operationFlight.id,f.calls[1].body.request_id);f.event(f.receipt('confirmed'));f.calls[1].resolve({});await next;
 const flow=copy(f.flow);flow.generation=2;flow.session_id='new';flow.state.revision=4;f.ui.event({type:'storage_session',epoch:5,state:flow});f.ui.event({type:'storage_session',epoch:5,state:f.flow});assert.equal(f.ui.flow.session_id,'new');const stale=copy(flow);stale.state.revision=3;f.ui.event({type:'storage_session',epoch:5,state:stale});assert.equal(f.ui.flow.state.revision,4);
 f=fixture();f.ui.previewGold('deposit');f.amount('1');p=f.ui.confirm();const late=f.receipt('confirmed');f.ui.event({type:'storage_session',epoch:4,state:{...copy(f.flow),session_id:'reopened',generation:2}});f.event(late);assert.equal(f.ui.operation,null);assert.ok(f.ui.operationFlight);f.calls[0].resolve({});await p;
 f=fixture();f.ui.previewGold('deposit');f.amount('1');p=f.ui.confirm();f.ui.event({type:'storage_session',epoch:4,state:{...copy(f.flow),closed:true}});f.event(f.receipt('confirmed'));assert.equal(f.ui.operation,null);assert.ok(f.ui.operationFlight);f.calls[0].resolve({});await p;
 // Hard-refresh read-side hydration never emits POST or UUID, including prior-session records.
 f=fixture();f.ui.sync({...f.state,storage_gold_operation:{kind:'storage_gold',epoch:3,prior_session:true,status:'unconfirmed',request_id:'history'}});assert.equal(f.calls.length,0);assert.equal(f.serial,0);assert.match(f.nodes.get('storage-operation-status').textContent,/上次操作记录/);
 // Real LiveConnection dispatch code: current event delivered, old epoch and not-ready dropped.
 const window={};vm.runInNewContext(fs.readFileSync('web/live-connection.js','utf8'),{window,performance,Map,Set,structuredClone});const events=[];
 const live=new window.LiveConnection(()=>{},()=>{},()=>{},e=>events.push(e));live.ready=true;live.epoch=4;
 await live.event({id:1,type:'storage_gold_operation',epoch:3,operation:{}});assert.equal(events.length,0);
 await live.event({id:2,type:'storage_gold_operation',epoch:4,operation:{}});assert.equal(events.length,1);
 live.ready=false;await live.event({id:3,type:'storage_gold_operation',epoch:4,operation:{}});assert.equal(events.length,1);
 console.log('PASS storage gold UI: original empty/MAX/valid rejection, one UUID/POST, context invalidation, isolated dual receipts, unknown/prior refresh and live dispatch');
})().catch(e=>{console.error(e);process.exitCode=1});
