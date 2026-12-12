const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
class Node {
 constructor(tag='div'){this.tagName=tag;this.children=[];this.dataset={};this.style={};this.classList={toggle(){}};this.textContent='';this.disabled=false}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(name,value){this[name]=value}
 set innerHTML(_){throw Error('HTML must never be interpreted')}
}
const nodes=new Map(),document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)},createElement(tag){return new Node(tag)}};
let onWait=()=>{};
const context={window:{},document,crypto,Image:class {},Option:class extends Node{constructor(text,value){super('option');this.textContent=text;this.value=value}},GAMEPLAY_ASSETS:{},GAME_CATALOG:{monsters:{419:{name:'<img src=x>核心种类'}},items:{3704:{name:'药水'}}},setTimeout(fn){onWait();fn()},performance:{now:()=>0}};
vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),context);
const $=id=>document.getElementById(id),clone=x=>JSON.parse(JSON.stringify(x));
function setup(cell=[10,10]){
 const sent=[],v={live:{ready:true,epoch:7,pending:new Set(),motion:new Map([[0,{cell:[10,10],target:[10,10],position_valid:true}]]),refreshCalls:0,async refresh(){this.refreshCalls++},post:async(path,body)=>{sent.push({path,body:clone(body)});return {kind:'pickup_core',request_id:body.request_id,drop:body.expected,status:'pending'}}},sim:{player:{cell:{x:10,y:10},route:[]}},nav:{walkable:()=>true,find:()=>({status:'ok',path:[{x:10,y:10},{x:11,y:10}]}),findNative:()=>({status:'ok',path:[{},{}]})},command(){}};
 const u=new context.window.GameplayUI(v,{}),w={player:{hp:10,max_hp:10,entity_id:22},pets:{'0:0':{storage:0,slot:0,resource:1,name:'出战',hp:3,max_hp:3}},pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}},entities:{},drops:{4:{id:4,kind:1,resource:419,variant:0,cell,generation:3,received_ms:1}},pickup_pending:{},inventory_operation:null,combat:{}};
 u.sync(w);u.selectDrop('4');return {u,w,v,sent};
}
function pet(){return {storage:1,slot:0,resource:419,name:'<script>alert(1)</script>',variant:0,record_hex:'full-record',raw_hash:'hash'}}
function operation(w,status){return {...w.inventory_operation,status}}
(async()=>{
 let {u,w,v,sent}=setup();const initial=clone(w.drops[4]);
 assert.equal($('drop-pickup').disabled,false);
 assert.equal($('pet-pocket-grid').children.length,20);
 assert.equal($('pet-pocket-count').textContent,'宠物口袋 0/20');
 const label=$('drop-list').children[1].textContent;assert.ok(label.includes('<img src=x>核心种类'));assert.ok(!label.includes('×'));assert.ok(!label.includes('undefined'));
 await u.pickup();assert.equal(sent.length,1);assert.equal(sent[0].path,'/api/core/pickup');assert.equal(sent[0].body.epoch,7);assert.match(sent[0].body.request_id,/^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i);
 assert.deepEqual(sent[0].body.expected,{id:4,kind:1,resource:419,variant:0,cell:[10,10],generation:3});assert.equal('drop_id' in sent[0].body,false);assert.deepEqual(w.drops[4],initial);assert.equal(Object.keys(w.pets).length,1);
 u.event({type:'pickup',drop_id:4,actor_kind:3,actor_id:22});assert.equal(Object.keys(w.pets).length,1);assert.match($('battle-status').textContent,/须等待/);assert.equal(w.inventory_operation.status,'pending');
 u.event({type:'pet',pet:pet()});assert.equal(Object.keys(w.pets).length,2);assert.equal($('pet-pocket-count').textContent,'宠物口袋 1/20');assert.ok($('pet-pocket-grid').children[0].children[1].textContent.includes('<script>alert(1)</script>'));assert.equal(w.inventory_operation.status,'pending');
 u.event({type:'inventory_operation',operation:operation(w,'confirmed')});assert.match($('battle-status').textContent,/已确认取得核心/);
 u.event({type:'pet',pet:pet()});assert.equal(Object.keys(w.pets).length,2,'duplicate full pet record replaces rather than stacks');
 ({u,w,v,sent}=setup());await u.pickup();u.event({type:'pet',pet:pet()});assert.equal($('pet-pocket-count').textContent,'宠物口袋 1/20');assert.equal(w.inventory_operation.status,'pending','67 alone cannot prove pickup success');u.event({type:'pickup',drop_id:4});assert.equal(w.inventory_operation.status,'pending','UI does not synthesize success from 67 plus 87');u.event({type:'inventory_operation',operation:operation(w,'confirmed')});assert.match($('battle-status').textContent,/已确认取得核心/);
 for(const mode of ['snapshot','full','dead','pending','npc']){
  ({u,w,v,sent}=setup());if(mode==='snapshot')u.event({type:'pet_snapshot',complete:false});if(mode==='full')for(let i=0;i<20;i++)w.pets[`1:${i}`]={...pet(),slot:i};if(mode==='dead')w.player.hp=0;if(mode==='pending')w.inventory_operation={status:'pending'};if(mode==='npc')context.window.npcUI={flow:{pending:{closed:true}}};u.paint();assert.equal($('drop-pickup').disabled,true,mode);await assert.rejects(u.pickup());assert.equal(sent.length,0);delete context.window.npcUI;
 }
 for(const source of ['target','member']){
  ({u,w,v,sent}=setup());
  if(source==='target')w.combat.target='4:1';else u.fighting.add(0);
  u.paint();assert.equal($('drop-pickup').disabled,true);
  await assert.rejects(u.pickup(),/停止战斗/);assert.equal(sent.length,0);
 }
 for(const patch of [{kind:'pickup_item'},{epoch:6},{request_id:'different'},{prior_session:true},{drop:{...initial,generation:5}}]){
  ({u,w,v}=setup());
  v.live.post=async()=>({...operation(w,'confirmed'),...patch});
  await u.pickup();assert.equal(w.inventory_operation.status,'unconfirmed');assert.equal(v.live.refreshCalls,1);
 }
 for(const change of ['generation','resource','variant','cell','epoch','cancel']){
  ({u,w,v,sent}=setup([20,10]));let waited=0;onWait=()=>{if(waited++)return;if(change==='generation')w.drops[4]={...w.drops[4],generation:4};if(change==='resource')w.drops[4].resource=420;if(change==='variant')w.drops[4].variant=1;if(change==='cell')w.drops[4].cell=[21,10];if(change==='epoch')v.live.epoch++;if(change==='cancel')$('drop-cancel').onclick()};await assert.rejects(u.pickup(),undefined,change);assert.equal(sent.length,0,change);
 }
 onWait=()=>{};({u,w,v,sent}=setup([20,10]));let steps=0;v.command=()=>{steps++;return {status:'ok'}};await assert.rejects(u.pickup(),/连续阻止/);assert.equal(steps,3);assert.equal(sent.length,0);
 ({u,w,v,sent}=setup());u.selectDrop('4');w.drops[4].generation++;await assert.rejects(u.pickup(),/地面核心已变化/);assert.equal(sent.length,0,'selection snapshot prevents ID reuse before click');
 ({u,w,v,sent}=setup());v.live.motion.set(0,{cell:[5,10],target:[10,10],position_valid:true});let refreshMoves=0;v.command=()=>{refreshMoves++;v.live.motion.set(0,{cell:[10,10],target:[11,10],position_valid:true})};await u.pickup();assert.equal(refreshMoves,1);assert.equal(sent.length,1,'predicted arrival waits for an in-range authoritative origin');
 ({u,w,v,sent}=setup());v.live.motion.set(0,{cell:[5,10],target:[10,10],position_valid:true});v.command=()=>{};await assert.rejects(u.pickup(),/位置尚未确认/);assert.equal(sent.length,0,'stale far origin cannot send 81 even when simulation arrived');
 ({u,w,v,sent}=setup());delete v.live.motion.get(0).position_valid;await assert.rejects(u.pickup(),/位置尚未确认/);assert.equal(sent.length,0,'missing motion proof must not authorize a pickup');
 ({u,w,v,sent}=setup());v.live.motion.get(0).position_requires_resync=true;await u.pickup();assert.deepEqual(sent.map(x=>x.path),['/api/resync']);assert.equal(w.inventory_operation,null,'combat position sync never sends an economic intent');
 for(const late of ['pending','error','rejected']){
  ({u,w,v,sent}=setup());let resolve,reject;v.live.post=()=>new Promise((a,b)=>{resolve=a;reject=b});const pending=u.pickup();const op=operation(w,'confirmed');u.event({type:'inventory_operation',operation:op});const text=$('battle-status').textContent;if(late==='pending')resolve({...op,status:'pending'});else reject(Object.assign(Error('late error'),{serverRejected:late==='rejected'}));await pending;assert.equal(w.inventory_operation.status,'confirmed');assert.equal($('battle-status').textContent,text);assert.equal(v.live.refreshCalls,0);
 }
 for(const late of ['pending','error','rejected']){
  ({u,w,v,sent}=setup());let resolve,reject;v.live.post=()=>new Promise((a,b)=>{resolve=a;reject=b});const pending=u.run(()=>u.pickup()),op=operation(w,'pending');const replacement={...w,pets:{},drops:{},inventory_operation:null};v.live.epoch++;u.sync(replacement);u.busy=true;const text=$('battle-status').textContent;if(late==='pending')resolve(op);else reject(Object.assign(Error('old failure'),{serverRejected:late==='rejected'}));await pending;assert.equal(u.world,replacement);assert.equal(replacement.inventory_operation,null);assert.equal($('battle-status').textContent,text);assert.equal(u.busy,true);assert.equal(v.live.refreshCalls,0);
  u.event({epoch:7,type:'pet',pet:pet()});u.event({epoch:7,type:'phase',phase:'offline'});assert.equal(u.world,replacement);assert.equal(Object.keys(replacement.pets).length,0);
 }
 ({u,w,v,sent}=setup());await u.pickup();$('drop-cancel').onclick();assert.equal(sent.length,1);assert.equal(w.inventory_operation.status,'pending');assert.match($('battle-status').textContent,/不能撤销/);assert.equal($('inventory-use-hp').disabled,true);
 ({u,w,v,sent}=setup());let finish;v.live.post=()=>new Promise(resolve=>finish=resolve);const closing=u.pickup();const confirmed=operation(w,'confirmed');$('drop-cancel').onclick();finish(confirmed);await closing;assert.equal(w.inventory_operation.status,'confirmed','leaving selection must not discard an already sent operation outcome');
 ({u,w,v,sent}=setup());let attempts=0;v.live.post=async()=>{attempts++;throw Error('connection ended')};await u.pickup();assert.equal(w.inventory_operation.status,'unconfirmed');assert.match($('battle-status').textContent,/确认不完整/);assert.equal($('drop-pickup').disabled,true);assert.equal(v.live.refreshCalls,1);assert.equal(attempts,1,'uncertain request refreshes state without reposting');
 for(const prior of [null,{kind:'use_hp',request_id:'previous',status:'confirmed'}]){
  ({u,w,v,sent}=setup());w.inventory_operation=prior;let attempts=0;v.live.post=async()=>{attempts++;throw Object.assign(Error('地面核心已经变化，请重新选择'),{serverRejected:true})};await u.run(()=>u.pickup());assert.equal(w.inventory_operation,prior,'explicit gateway rejection removes only local pending');assert.equal(v.live.refreshCalls,0);assert.equal(attempts,1);assert.match($('battle-status').textContent,/地面核心已经变化/);assert.equal($('drop-pickup').disabled,false);u.selectDrop('4');await u.run(()=>u.pickup());assert.equal(attempts,2,'user may explicitly select and submit again after rejection');assert.equal(w.inventory_operation,prior);
 }
 for(const completion of ['confirmed','new-world','failed']){
  ({u,w,v,sent}=setup());v.live.post=async()=>{throw Error('network unknown')};let refreshReject,started;const refreshStarted=new Promise(resolve=>started=resolve);v.live.refresh=()=>{v.live.refreshCalls++;started();return new Promise((_,reject)=>refreshReject=reject)};const refreshing=u.pickup();await refreshStarted;let text;
  if(completion==='confirmed'){u.event({type:'inventory_operation',operation:operation(w,'confirmed')});text=$('battle-status').textContent}
  if(completion==='new-world'){v.live.epoch++;u.sync({...w,inventory_operation:null});text=$('battle-status').textContent}
  refreshReject(Error('snapshot failed'));await refreshing;assert.equal(v.live.refreshCalls,1);if(completion==='failed')assert.match($('battle-status').textContent,/刷新未完成/);else assert.equal($('battle-status').textContent,text,'late refresh error must not overwrite authoritative terminal or new world');
 }
 for(const state of ['rejected','conflict','unconfirmed']){({u,w,v,sent}=setup());await u.pickup();u.event({type:'inventory_operation',operation:operation(w,state)});assert.ok(!$('battle-status').textContent.includes('已确认取得核心'));assert.equal(Object.keys(w.pets).length,1)}
 ({u,w,v,sent}=setup());w.drops[4]={id:4,kind:0,item:3704,count:2,cell:[10,10],generation:1};u.selectDrop('4');await u.pickup();assert.equal(sent[0].path,'/api/pickup');assert.deepEqual(sent[0].body,{request_id:sent[0].body.request_id,expected:{id:4,kind:0,item:3704,count:2,cell:[10,10],generation:1},epoch:7});assert.match($('drop-list').children[1].textContent,/×2/);
 const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8');assert.ok(html.includes('id="pet-pocket-grid"'));assert.ok(html.includes('其他切点仍待验收'));
 console.log('Core UI: snapshot/capacity, generation-safe approach, UUID/expected, authoritative pets, event order, stale HTTP/epoch, cancellation and plain-text rendering passed');
})().catch(error=>{console.error(error);process.exitCode=1});
