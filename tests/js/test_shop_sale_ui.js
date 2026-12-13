'use strict';
// Production class/LiveConnection with synthetic DOM and transport; no live sale.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.children=[];this.textContent='';this.value='';this.disabled=false;this.hidden=false;this.dataset={};this.style={};this.classList={toggle(){}}}replaceChildren(...nodes){this.children=nodes}append(...nodes){this.children.push(...nodes)}setAttribute(){}set innerHTML(_){throw Error('Unsafe HTML')}}
const item=(slot=3,id=5904)=>({slot,item:id,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const quote=(id=5904,revenue=275)=>({item:id,quantity:1,base_price:550,sell_ratio:50,revenue});
const offer=(id='service-a')=>({request_id:id,npc:3,resource:90,revision:1,mode:1,sell_type:2,sell_ratio:50,quotes:[quote()]});
const flow=o=>({pending:null,offer:o,uncertain:false});
const state=(o=offer())=>({epoch:3,world:{map:'057',entities:{'5:3':{key:'5:3',kind:5,id:3,resource:90,cell:[100,100]}},player:{entity_id:1,hp:16,max_hp:16,gold:0},pets_snapshot_complete:true,skills_snapshot_complete:true,pets:{},inventory:{pocket:{3:item()},equipment:{}},drops:{},pickup_pending:{},combat:{target:null}},shop_sale_session:flow(o),shop_sale_operation:null,shop_sale_operations:[]});
const receipt=(b,status='pending')=>({kind:'shop_sell_one',request_id:b.request_id,epoch:b.epoch,item_slot:b.item_slot,item:b.expected_item.item,quantity:1,item_count_before:1,offer:{npc:3,mode:1,sell_type:2,sell_ratio:b.expected_quote.sell_ratio},base_price:b.expected_quote.base_price,revenue:b.expected_quote.revenue,gold_before:b.expected_gold,expected_gold_after:b.expected_gold+b.expected_quote.revenue,npc_key:b.npc_key,npc_resource:b.expected_resource,service_request_id:b.service_request_id,service_revision:b.revision,inventory_observed:status==='confirmed',gold_received:status==='confirmed',status});
function setup(s=state(),siblings=false){
 const nodes=new Map(),calls=[];let refreshes=0,id=0;
 const $=k=>{if(!nodes.has(k))nodes.set(k,new Element);return nodes.get(k)};
 const w={GAME_CATALOG:{items:{5904:{name:'奇卡头盔 <img onerror=bad>'}},monsters:{}}};
 const context=vm.createContext({window:w,document:{getElementById:$,createElement:()=>new Element},crypto:{randomUUID:()=>`sale-${++id}`},Image:class{},Option:function(text,value){const n=new Element;n.textContent=text;n.value=value;return n},GAMEPLAY_ASSETS:{},GAME_CATALOG:w.GAME_CATALOG,performance:{now:()=>0}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);
 let ui;
 const live=new w.LiveConnection(()=>{},()=>{},()=>{},e=>ui?.event(e));Object.assign(live,{ready:true,epoch:3,generation:1});
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));
 live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,$};
 if(siblings){
  for(const file of ['gameplay-ui.js','npc-ui.js','shop-ui.js','inventory-transfer-ui.js','pet-ui.js','pet-revive-ui.js','pet-revive-scroll-ui.js'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),context);
  w.gameplay=new w.GameplayUI(view,{});w.npcUI=new w.NpcUI(view);w.shopUI=new w.ShopUI(view);w.inventoryTransferUI=new w.InventoryTransferUI(view);w.petUI=new w.PetUI(view);w.petReviveUI=new w.PetReviveUI(view);w.petReviveScrollUI=new w.PetReviveScrollUI(view);
  w.gameplay.sync(s.world);w.npcUI.sync(s);w.shopUI.sync(s);w.inventoryTransferUI.sync(s);w.petUI.sync(s);w.petReviveUI.sync(s);w.petReviveScrollUI.sync(s);
 }
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/shop-sale-ui.js','utf8'),context);
 ui=w.shopSaleUI=new w.ShopSaleUI(view);ui.sync(s);
 const node=k=>$('shop-sale-'+k),choose=(slot=3)=>{node('source').value=String(slot);node('source').onchange()},event=op=>ui.event({type:'shop_sale_operation',epoch:live.epoch,operation:op});
 const session=(f,result)=>ui.event({type:'shop_sale_session',epoch:live.epoch,state:f,result});
 return {ui,w,live,node,calls,choose,event,session,context,get refreshes(){return refreshes}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('town sale depends on actual merchant offer, current map and explicit seller permission',async()=>{
 for(const [map,resource] of [['060',59],['067',14]]){
  const s=state({...offer(),resource});s.world.map=map;s.world.entities['5:3'].resource=resource;
  s.shop_capabilities={[resource]:{open:true,sell:true,map}};
  const x=setup(s);x.choose();const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected_resource,resource);
  x.event(receipt(r.body,'confirmed'));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,false);
  for(const bad of [{sell:false},{map:'057'}]){
   const stale=copy(s);Object.assign(stale.shop_capabilities[resource],bad);
   const y=setup(stale);y.choose();await y.ui.confirm();assert.equal(y.calls.length,0);
  }
 }
});
test('normal source, exact quote preview, cancel zero POST and one confirmed request without local asset writes',async()=>{
 const x=setup();x.choose();assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/数量 1，收入 275 GP/);assert.match(x.node('preview').textContent,/<img onerror=bad>/);
 x.node('cancel').onclick();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);assert.match(x.node('status').textContent,/未发送出售请求/);
 x.choose();const before=copy(x.ui.world),p=x.node('confirm').onclick(),r=x.calls[0];assert.equal(r.path,'/api/shop/sell/one');
 assert.deepEqual(Object.keys(r.body).sort(),['epoch','expected_gold','expected_item','expected_quote','expected_resource','item_slot','npc_key','request_id','revision','service_request_id']);
 assert.deepEqual(r.body.expected_item,before.inventory.pocket[3]);assert.deepEqual(r.body.expected_quote,quote());assert.equal(r.body.service_request_id,'service-a');assert.equal(r.body.expected_resource,90);
 x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/不能撤销/);
 x.event(receipt(r.body,'confirmed'));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);assert.doesNotMatch(x.node('status').textContent,/请核对物品|已关闭选择/);assert.match(x.node('status').textContent,/服务器已确认出售/);
});
test('prices are displayed and echoed only from offers; all supported item ids/slots work',async()=>{
 const supported=[5904,5905,5906,5907,5908,5909,5910,5917,5926,5927,5928,5929,5930,5931,5932,5933,5934,5935,5936];
 for(const id of supported){
  const s=state();s.world.inventory.pocket={79:item(79,id)};s.shop_sale_session.offer.quotes=supported.map(i=>quote(i,123));const x=setup(s);x.choose(79);assert.match(x.node('preview').textContent,/收入 123 GP/);
  const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected_quote.revenue,123);assert.equal(r.body.item_slot,79);r.reject(Object.assign(Error('pre-submit'),{serverRejected:true}));await p;
 }
});
test('unsupported records and absent/malformed/duplicate quotes cannot create submit buttons',async()=>{
 const edits=[s=>s.shop_sale_session.offer.quotes=[],s=>s.shop_sale_session.offer.quotes.push(quote()),s=>s.shop_sale_session.offer.sell_type=1,s=>s.shop_sale_session.offer.quotes[0].quantity=2,s=>s.shop_sale_session.offer.quotes[0].revenue=0,s=>s.shop_sale_session.offer.quotes[0].sell_ratio=51,s=>s.shop_sale_session.offer.quotes[0].extra=1,s=>s.world.player.gold='0',s=>s.world.player.gold=4200000001,s=>s.world.player.hp=0,s=>s.world.player.status=1,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>s.world.map='111',s=>s.world.entities['5:3'].resource=66];
 for(const [key,val]of [['slot',4],['item',8115],['count',2],['count',true],['option',1],['option_level',1],['duration',1],['synergy',1],['synergy_level',1],['option',false],['extra',0]])edits.push(s=>s.world.inventory.pocket[3][key]=val);
 edits.push(s=>delete s.world.inventory.pocket[3].duration);
 for(const edit of edits){const s=state();edit(s);const x=setup(s);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const s=state();s.world.inventory.pocket[2]=item(2,8115);const x=setup(s);assert.equal(x.node('source').children.find(n=>n.value==='2').disabled,true);assert.match(x.node('source').children.find(n=>n.value==='2').textContent,/暂不支持/);
});
test('full source, service, owner, map, stream and NPC object changes invalidate a chosen preview',async()=>{
 const edits=[x=>x.ui.world.inventory.pocket[3].duration++,x=>x.ui.world.player.gold++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='111',x=>x.live.generation++,x=>x.ui.flow.offer.revision++,x=>x.ui.flow.offer.quotes[0].revenue++,x=>x.ui.world.entities['5:3']=copy(x.ui.world.entities['5:3']),x=>delete x.ui.world.entities['5:3'],x=>x.ui.flow.offer.request_id='other',x=>x.ui.select(null)];
 for(const edit of edits){const x=setup();x.choose();edit(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null)}
});
test('open uses selected current NPC and waits for actual offer; HTTP never manufactures quotes',async()=>{
 const x=setup(state(null));x.ui.select(x.ui.world.entities['5:3']);assert.equal(x.node('open').disabled,false);const p=x.node('open').onclick(),r=x.calls[0];assert.equal(r.path,'/api/shop/sell/open');assert.deepEqual(Object.keys(r.body).sort(),['epoch','expected_resource','npc_key','request_id']);assert.equal(x.ui.busy,true);assert.equal(x.node('source').disabled,true);
 await x.ui.open();assert.equal(x.calls.length,1);r.resolve({status:'received',offer:offer(r.body.request_id)});await p;assert.equal(x.ui.flow.offer,null);assert.equal(x.ui.busy,true);
 x.session(flow(offer(r.body.request_id)),{request_id:r.body.request_id,status:'received'});assert.equal(x.ui.busy,false);x.choose();assert.equal(x.node('confirm').disabled,false);
});
test('late open rejection cannot override actual service receipt; explicit rejection releases only unsent open',async()=>{
 for(const seen of [false,true]){const x=setup(state(null));x.ui.select(x.ui.world.entities['5:3']);const p=x.ui.open(),r=x.calls[0];if(seen)x.session(flow(offer(r.body.request_id)),{request_id:r.body.request_id,status:'received'});r.reject(Object.assign(Error('rejected'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);assert.equal(!!x.ui.flow.offer,seen);assert.equal(x.refreshes,0)}
});
test('open network unknown refreshes once and remains locked until authoritative snapshot',async()=>{
 const x=setup(state(null));x.ui.select(x.ui.world.entities['5:3']);const p=x.ui.open(),r=x.calls[0];r.reject(Error('network'));await p;assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);await x.ui.open();assert.equal(x.calls.length,1);
 const s=state(offer(r.body.request_id));x.live.generation++;x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
});
test('close pending is hidden once and cannot unlock or re-open delayed service',async()=>{
 const x=setup(state(null));x.ui.select(x.ui.world.entities['5:3']);const p=x.ui.open(),a=x.calls[0],id=a.body.request_id;
 x.session({pending:{request_id:id,npc:3,resource:90,status:'pending',closed:false},offer:null,uncertain:false});const c=x.node('close').onclick(),b=x.calls[1];assert.equal(b.path,'/api/shop/sell/close');await x.ui.close();assert.equal(x.calls.length,2);assert.equal(x.ui.busy,true);
 x.session({pending:{request_id:id,npc:3,resource:90,status:'pending',closed:true},offer:null,uncertain:false},{request_id:id,status:'closed'});b.resolve({status:'closed'});a.resolve({status:'pending'});await Promise.all([p,c]);assert.equal(x.ui.busy,true);await x.ui.open();assert.equal(x.calls.length,2);
 x.session(flow(offer(id)),{request_id:id,status:'received'});assert.equal(x.ui.serviceReady(),false);assert.equal(x.node('source').disabled,true);await x.ui.close();assert.equal(x.calls.length,2);
});
test('close does not cancel unknown sale; delayed service cannot expose hidden controls',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),a=x.calls[0];a.reject(Error('network'));await p;const c=x.ui.close(),b=x.calls[1];b.resolve({});await c;x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,2);assert.equal(x.ui.busy,true);assert.equal(x.node('source').disabled,true);
 x.session(flow(offer()),{request_id:'service-a',status:'received'});assert.equal(x.ui.serviceReady(),false);x.event(receipt(a.body,'confirmed'));assert.equal(x.ui.busy,false);
});
test('only authoritative sale receipts settle; inventory and gold deltas and HTTP confirmed do not',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];r.resolve(receipt(r.body,'confirmed'));await p;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);
 delete x.ui.world.inventory.pocket[3];x.ui.world.player.gold=275;
 await x.live.event({type:'inventory_delta',id:1,epoch:3,slot:3,item:null});await x.live.event({type:'gold',id:2,epoch:3,gold:275});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
});
test('terminal authority latches over delayed HTTP and contradictory same-id events',async()=>{
 for(const status of ['confirmed','conflict','unconfirmed'])for(const late of ['reject','success']){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));if(late==='reject')r.reject(Object.assign(Error('late'),{serverRejected:true}));else r.resolve({status:'pending'});await p;x.event(receipt(r.body,status==='confirmed'?'unconfirmed':'confirmed'));assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.refreshes,0);
 }
});
test('network unknown retains lock, refreshes once, and does not retry if refresh fails',async()=>{
 for(const fail of [false,true]){const x=setup();let reads=0;if(fail)x.live.refresh=async()=>{reads++;throw Error('unavailable')};x.choose();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await p;assert.equal(fail?reads:x.refreshes,1);assert.equal(x.ui.busy,true);if(fail)assert.match(x.node('status').textContent,/同步未完成/);x.choose();await x.ui.confirm();x.live.generation++;x.ui.sync(state());assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1)}
});
test('pending SSE followed by transport unknown triggers one read, never a retry',async()=>{
 for(const fail of [false,true]){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));if(fail)r.reject(Error('lost after pending'));else r.resolve({status:'unconfirmed'});await p;assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.status,'pending');assert.equal(x.calls.length,1);
  const y=setup(state(null));y.ui.select(y.ui.world.entities['5:3']);const q=y.ui.open(),a=y.calls[0],id=a.body.request_id;y.session({pending:{request_id:id,npc:3,resource:90,status:'pending',closed:false},offer:null,uncertain:false});if(fail)a.reject(Error('lost after pending'));else a.resolve({status:'unconfirmed'});await q;assert.equal(y.refreshes,1);assert.equal(y.ui.busy,true);assert.equal(y.calls.length,1);
 }
});
test('late failed read for settled A cannot overwrite pending B feedback',async()=>{
 const x=setup();let failRead;x.live.refresh=()=>new Promise((resolve,reject)=>{failRead=reject});x.choose();const p=x.ui.confirm(),a=x.calls[0];a.reject(Error('lost'));await new Promise(setImmediate);assert.equal(typeof failRead,'function');x.event(receipt(a.body,'confirmed'));x.choose();const q=x.ui.confirm(),b=x.calls[1],note=x.node('status').textContent;failRead(Error('late read'));await p;assert.equal(x.node('status').textContent,note);assert.equal(x.ui.request.request_id,b.body.request_id);x.event(receipt(b.body,'confirmed'));b.resolve({});await q;
});
test('400 before submission releases only without any authority receipt',async()=>{
 for(const seen of [false,true]){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];if(seen)x.event(receipt(r.body));r.reject(Object.assign(Error('guard'),{serverRejected:true}));await p;assert.equal(x.ui.busy,seen);assert.equal(x.refreshes,0);if(!seen){assert.match(x.node('status').textContent,/网关未提交出售/);assert.equal(x.ui.choice,null)}}
});
test('same-epoch refresh/phase clear retains original request and ignores old HTTP rejection',async()=>{
 for(const clear of [false,true]){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];if(clear)await x.live.event({type:'phase',id:1,epoch:3,phase:'offline'});x.live.generation++;x.live.ready=true;x.ui.sync(state());assert.equal(x.ui.busy,true);r.reject(Object.assign(Error('old stream'),{serverRejected:true}));await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);const s=state();s.shop_sale_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1)}
});
test('snapshot recovers exact missed A before latest B; late A cannot replace B',async()=>{
 for(const status of ['pending','confirmed']){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));const own=receipt(r.body,'confirmed'),other={...own,request_id:'other-tab',status};const s=state();s.shop_sale_operations=[own,other];s.shop_sale_operation=other;x.live.generation++;x.ui.sync(s);assert.equal(x.ui.operation.request_id,'other-tab');assert.equal(x.ui.busy,status==='pending');x.event(own);assert.equal(x.ui.operation.request_id,'other-tab');r.reject(Error('late'));await p;assert.equal(x.refreshes,0)}
});
test('bad/missing history cannot release A for unrelated latest B',async()=>{
 const edits=[r=>[],r=>[{...r[0],status:'pending'},r[1]],r=>[{...r[0],item_slot:4},r[1]],r=>[{...r[0],service_revision:2},r[1]],r=>[{...r[0],epoch:2},r[1]],r=>[r[0],r[0],r[1]],r=>[{...r[0],prior_session:true},r[1]],r=>[{...r[0],status:'rejected'},r[1]],r=>Array(257).fill(r[0])];
 for(const edit of edits){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));const own=receipt(r.body,'confirmed'),other={...own,request_id:'other-tab'};const s=state();s.shop_sale_operations=edit([own,other]);s.shop_sale_operation=other;x.ui.sync(s);assert.equal(x.ui.operation.request_id,r.body.request_id);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);r.resolve({});await p}
});
test('receipt metadata, impossible confirmed flags and prior-session SSE cannot spoof operation',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];
 const deltas=[{request_id:'other'},{item_slot:4},{item:5905},{quantity:2},{epoch:4},{kind:'shop_buy'},{item_count_before:2},{gold_before:1},{base_price:551},{revenue:276},{npc_key:'5:4'},{npc_resource:66},{service_request_id:'old'},{service_revision:2},{inventory_observed:false},{gold_received:false},{status:'rejected'},{status:['confirmed']},{prior_session:true}];
 for(const delta of deltas){x.event({...receipt(r.body,'confirmed'),...delta});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('old epoch/stream events and late requests cannot affect replacement entry',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.live.epoch=4;x.live.generation++;const s=state();s.epoch=4;x.ui.sync(s);x.ui.event({type:'shop_sale_operation',epoch:3,operation:receipt(r.body,'confirmed')});r.reject(Error('old'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
 const y=setup();y.choose();const q=y.ui.confirm(),a=y.calls[0];y.live.generation++;y.event(receipt(a.body,'confirmed'));assert.equal(y.ui.operation,null);a.resolve({});await q;assert.equal(y.ui.busy,true);
});
test('prior-session record is snapshot-only history, never a current acknowledgment or lock',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];const old={...receipt(r.body,'unconfirmed'),epoch:2,request_id:'previous',prior_session:true};const s=state();s.shop_sale_operation=old;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.equal(x.ui.request.request_id,r.body.request_id);assert.equal(x.ui.previousOperation.request_id,'previous');x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
 const y=setup(s);assert.equal(y.ui.busy,false);assert.equal(y.ui.operation,null);assert.match(y.node('status').textContent,/上次出售记录/);
});
test('superseded request and service cannot overwrite newer UI or trigger refresh',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),a=x.calls[0];x.event(receipt(a.body,'confirmed'));x.choose();const q=x.ui.confirm(),b=x.calls[1];x.event(receipt(b.body));x.event(receipt(a.body,'unconfirmed'));assert.equal(x.ui.operation.request_id,b.body.request_id);x.event(receipt(b.body,'confirmed'));a.reject(Error('late'));b.resolve({});await Promise.all([p,q]);assert.equal(x.refreshes,0);
 const y=setup();y.session(flow(offer('service-b')),{request_id:'service-a',status:'closed'});assert.equal(y.ui.flow.offer.request_id,'service-b');y.session(flow(offer()),{request_id:'service-a',status:'received'});assert.equal(y.ui.flow.offer.request_id,'service-b');
});
test('production sibling locks block requests; busy getter is independent and safe for shared gate',async()=>{
 const locks=[x=>x.w.gameplay.busy=true,x=>x.w.petUI.sending=true,x=>x.w.petReviveUI.localUnknown=true,x=>x.w.starterRewardUI={busy:true},x=>x.ui.world.inventory_operation={status:'unconfirmed',request_id:'inventory-lock'},x=>x.ui.world.shop_operation={status:'conflict',request_id:'shop-lock'},x=>x.ui.world.skill_operation={status:'pending'},x=>x.ui.world.pet_operation={status:'unconfirmed',request_id:'inventory-lock'},x=>x.live.pending.add(0),x=>x.ui.world.combat.target='2:1',x=>x.ui.world.pickup_pending[0]=true,x=>x.w.npcUI.flow.uncertain=true,x=>x.w.shopUI.flow.pending={},x=>x.w.inventoryTransferUI.uncertain=true,x=>x.w.petReviveScrollUI.unknown=true];
 for(const lock of locks){const x=setup(state(),true);lock(x);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup(state(),true),proto=Object.getPrototypeOf(x.w.petReviveUI),getBusy=Object.getOwnPropertyDescriptor(proto,'busy').get;Object.defineProperty(x.w.petReviveUI,'busy',{get(){return getBusy.call(this)||x.ui.busy}});x.choose();assert.equal(x.node('confirm').disabled,false);const p=x.ui.confirm(),r=x.calls[0];assert.equal(x.ui.busy,true);assert.equal(x.w.petReviveUI.busy,true);assert.equal(x.w.shopUI.locked(),true);x.ui.paint();x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('real dispatcher source changes invalidate preview; old stream callback and duplicate event id ignored',async()=>{
 const x=setup();x.choose();x.ui.world.inventory.pocket[3].option=1;await x.live.event({type:'inventory_delta',id:1,epoch:3,slot:3},0);assert.notEqual(x.ui.choice,null);await x.live.event({type:'inventory_delta',id:1,epoch:3,slot:3});assert.equal(x.ui.choice,null);x.ui.world.inventory.pocket[3].option=0;x.choose();x.ui.world.player.gold=1;await x.live.event({type:'gold',id:1,epoch:3});assert.notEqual(x.ui.choice,null);await x.live.event({type:'gold',id:2,epoch:3});assert.equal(x.ui.choice,null);assert.equal(x.calls.length,0);
});
const savedReceipt=(status='confirmed',id='saved-sale',epoch=3)=>receipt({request_id:id,epoch,item_slot:3,expected_item:item(),expected_quote:quote(),expected_gold:0,npc_key:'5:3',expected_resource:90,service_request_id:'service-a',revision:1},status);
test('restored confirmed sale and repeated same-epoch SSE stay historical without posts',async()=>{
 const s=state();s.shop_sale_operation=savedReceipt();const x=setup(s),before=JSON.stringify(x.ui.world);assert.match(x.node('status').textContent,/恢复的出售记录.*不代表本页新的出售成功/);assert.equal(x.ui.busy,false);
 x.event(s.shop_sale_operation);assert.match(x.node('status').textContent,/恢复的出售记录/);assert.equal(x.calls.length,0);assert.equal(JSON.stringify(x.ui.world),before);
});
test('restored pending sale keeps its lock and subsequent terminal SSE stays historical',async()=>{
 for(const status of ['confirmed','conflict','unconfirmed']){const s=state();s.shop_sale_operation=savedReceipt('pending');const x=setup(s);assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/恢复的出售记录/);await x.ui.confirm();assert.equal(x.calls.length,0);
  x.event(savedReceipt(status));assert.match(x.node('status').textContent,/恢复的出售记录/);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.calls.length,0)}
});
test('local sale receipt is fresh until sync; a later explicit sale gets fresh provenance',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.doesNotMatch(x.node('status').textContent,/恢复的/);assert.match(x.node('status').textContent,/服务器已确认出售/);
 const s=state();s.shop_sale_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.match(x.node('status').textContent,/恢复的出售记录/);
 x.choose();const next=x.ui.confirm(),n=x.calls[1];assert.notEqual(n.body.request_id,r.body.request_id);x.event(receipt(n.body,'confirmed'));n.resolve({});await next;assert.doesNotMatch(x.node('status').textContent,/恢复的/);assert.equal(x.calls.length,2);
});
test('sale unknown sync preserves receipt owner and lock while recovered pending and success are history',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('unknown'));await p;assert.equal(x.ui.busy,true);const bound=x.ui.request;x.ui.sync(state());assert.equal(x.ui.request,bound);assert.equal(x.ui.unknown,true);assert.match(x.node('status').textContent,/恢复的出售请求/);
 await x.ui.confirm();assert.equal(x.calls.length,1);x.event(receipt({...r.body,request_id:'unrelated'},'confirmed'));assert.equal(x.ui.request,bound);assert.equal(x.ui.busy,true);
 x.event(receipt(r.body));assert.match(x.node('status').textContent,/恢复的出售记录/);assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'));assert.match(x.node('status').textContent,/恢复的出售记录/);assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
});
test('new epoch never inherits local sale provenance or accepts late HTTP as a new success',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.live.epoch=4;x.live.generation++;const s=state();s.epoch=4;s.shop_sale_operation=savedReceipt('confirmed',r.body.request_id,4);x.ui.sync(s);const note=x.node('status').textContent;assert.match(note,/恢复的出售记录/);
 r.reject(Error('old HTTP'));await p;x.event(s.shop_sale_operation);assert.equal(x.node('status').textContent,note);assert.equal(x.calls.length,1);assert.equal(x.ui.busy,false);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} sale UI groups passed; synthetic UI/transport only, no live sale.`)})().catch(e=>{console.error(e);process.exitCode=1});
