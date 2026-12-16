'use strict';
// T339: production UI and sibling modules, synthetic DOM/transport/quotes only.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.children=[];this.textContent='';this.value='';this.disabled=false;this.hidden=false;this.dataset={};this.style={};this.classList={toggle(){}}}replaceChildren(...nodes){this.children=nodes}append(...nodes){this.children.push(...nodes)}setAttribute(){}set innerHTML(_){throw Error('Unsafe HTML')}}
const service=()=>({service:'pet_revive',npc:7,resource:28,mode:0,tax_ratio_raw:125,revision:1,request_id:'service-1'});
const quote=()=>({pocket_slot:1,source_generation:7,level:16,fee:1024,price_profile:'synthetic-offline',affordable:true});
const state=()=>({epoch:3,world:{map:'057',entities:{'5:7':{key:'5:7',id:7,kind:5,resource:28,cell:[119,108]}},player:{hp:16,max_hp:16,gold:5000},pets_snapshot_complete:true,skills_snapshot_complete:true,pets:{'1:1':{storage:1,slot:1,generation:7,variant:1,stats_current:true,level:16,equipment_slots:0,resource:208,name:'<img onerror=bad>',hp:136,max_hp:136,projection_revision:0,origin:{record_hex:'00'.repeat(120),raw_hash:'synthetic'}}},inventory:{pocket:{},equipment:{}},drops:{},pickup_pending:{},combat:{target:null}},pet_revive_capabilities:{28:{open:true,map:'057',name:'恢复宠物'}},pet_revive_service:{service:service(),pending:null,uncertain:false,quotes:[quote()]},pet_revive_operation:null});
const receipt=(body,status='pending')=>({kind:'pet_revive',request_id:body.request_id,epoch:body.epoch,pocket_slot:body.pocket_slot,source_generation:body.expected_source.generation,npc:body.expected_service.npc,resource:body.expected_service.resource,tax_ratio_raw:body.expected_service.tax_ratio_raw,service_request_id:body.expected_service.request_id,service_revision:body.expected_service.revision,fee:body.expected_fee,gold_before:body.expected_gold,status});
function setup(s=state(),siblings=false){
 const nodes=new Map(),calls=[];let refreshes=0,id=0;
 const $=k=>{if(!nodes.has(k))nodes.set(k,new Element);return nodes.get(k)};
 const w={},context=vm.createContext({window:w,document:{getElementById:$,createElement:()=>new Element},crypto:{randomUUID:()=>`payment-${++id}`},Image:class{},Option:function(text,value){const n=new Element;n.textContent=text;n.value=value;return n},GAMEPLAY_ASSETS:{},GAME_CATALOG:{items:{},monsters:{}}});
 const live={ready:true,epoch:3,generation:1,pending:new Set,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}))},refresh(){refreshes++;return Promise.resolve()}};
 const view={live,$};
 if(siblings){
  for(const file of ['gameplay-ui.js','npc-ui.js','shop-ui.js','inventory-transfer-ui.js','pet-ui.js'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),context);
  w.gameplay=new w.GameplayUI(view,{});w.npcUI=new w.NpcUI(view);w.shopUI=new w.ShopUI(view);w.inventoryTransferUI=new w.InventoryTransferUI(view);w.petUI=new w.PetUI(view);
 }
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-revive-ui.js','utf8'),context);
 const ui=w.petReviveUI=new w.PetReviveUI(view);
 if(siblings){w.gameplay.sync(s.world);w.npcUI.sync(s);w.shopUI.sync(s);w.inventoryTransferUI.sync(s);w.petUI.sync(s)}
 ui.sync(s);
 const node=k=>$('pet-revive-'+k),choose=()=>{node('source').value='1';node('source').onchange()};
 const event=op=>ui.event({type:'pet_revive_operation',epoch:live.epoch,operation:op});
 return {ui,w,live,node,calls,choose,event,get refreshes(){return refreshes}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('a fresh synthesis result with zero HP is not a core and has no paid revival',()=>{
 const s=state();
 Object.assign(s.world.pets['1:1'],{variant:0,hp:0,resource:263,level:18,max_hp:157});
 s.pet_revive_service.quotes=[];
 const x=setup(s);
 assert.match(x.node('costs').children[0].textContent,/生命为 0.*召唤条件/);
 assert.equal(x.node('source').disabled,true);
 assert.equal(x.node('confirm').disabled,true);
 assert.equal(x.calls.length,0);
});
test('no quote keeps read service available, never estimates or submits',async()=>{
 for(const quotes of [undefined,[],null,{}]){
  const s=state();s.pet_revive_service.quotes=quotes;const x=setup(s);
  assert.equal(x.node('window').hidden,false);assert.equal(x.node('source').disabled,true);assert.match(x.node('payment-status').textContent,/无可支付报价/);
  assert.match(x.node('costs').children[0].textContent,/暂未取得费用/);assert.doesNotMatch(x.node('costs').children[0].textContent,/费用 \d+ GP/);
  x.choose();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true);
 }
});
test('zero balance shows every quoted cost outside the disabled select without selecting or submitting',async()=>{
 const s=state(),pet=s.world.pets['1:1'];s.world.player.gold=0;s.world.pets={};s.pet_revive_service.quotes=[];
 const fees=[1024,8901,7247,1024,8901,7247],levels=[16,38,35,16,38,35];
 for(let slot=0;slot<fees.length;slot++){
  s.world.pets[`1:${slot}`]={...copy(pet),slot,generation:slot+1,level:levels[slot],name:slot===0?'<img onerror=bad>':`合成宠物 ${slot}`};
  s.pet_revive_service.quotes.push({...quote(),pocket_slot:slot,source_generation:slot+1,level:levels[slot],fee:fees[slot],affordable:false});
 }
 const x=setup(s),before=copy(x.ui.world);
 assert.match(x.node('balance').textContent,/当前金币：0 GP/);assert.equal(x.node('costs').children.length,6);
 for(let slot=0;slot<fees.length;slot++)assert.equal(x.node('costs').children[slot].textContent,`口袋槽 ${slot} · ${s.world.pets[`1:${slot}`].name} · 等级 ${levels[slot]} · 费用 ${fees[slot]} GP · 余额不足`);
 assert.equal(x.node('source').disabled,true);assert.equal(x.node('confirm').disabled,true);assert.equal(x.ui.choice,null);
 await x.ui.confirm();assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
});
test('cost display follows current source and balance, and clears when service is unavailable',async()=>{
 const x=setup();assert.match(x.node('costs').children[0].textContent,/1024 GP/);
 x.ui.world.pets['1:1'].generation++;x.ui.world.pets['1:1'].name='替换后的宠物';x.ui.paint();
 assert.match(x.node('costs').children[0].textContent,/替换后的宠物.*暂未取得费用/);assert.doesNotMatch(x.node('costs').children[0].textContent,/1024 GP/);
 const next=copy(x.ui.flow);next.quotes[0].source_generation++;next.quotes[0].fee=37;
 x.ui.event({type:'pet_revive_service',epoch:3,state:next});
 assert.match(x.node('costs').children[0].textContent,/费用 37 GP/);
 x.ui.world.player.gold=0;x.ui.paint();assert.match(x.node('balance').textContent,/当前金币：0 GP/);assert.match(x.node('costs').children[0].textContent,/余额不足/);
 delete x.ui.world.pets['1:1'];x.ui.paint();assert.equal(x.node('costs').children.length,0);assert.equal(x.calls.length,0);
 for(const invalidate of [y=>y.live.ready=false,y=>delete y.ui.world.entities['5:7'],y=>y.ui.flow.uncertain=true,y=>y.ui.clear(),y=>y.ui.event({type:'pet_revive_service',epoch:3,state:{service:null,pending:null,uncertain:false,quotes:[quote()]}})]){
  const y=setup();invalidate(y);y.ui.paint();assert.equal(y.node('costs').children.length,0);assert.equal(y.node('balance').textContent,'');assert.equal(y.calls.length,0);
 }
 const y=setup(),closing=y.ui.close();assert.equal(y.node('costs').children.length,0);assert.equal(y.node('balance').textContent,'');y.calls[0].resolve({closed:true});await closing;assert.equal(y.calls.length,1);
});
test('quoted preview copies entire source and service, cancel has zero requests',async()=>{
 const x=setup();x.choose();assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/1024 GP/);assert.match(x.node('preview').textContent,/5000 GP/);assert.match(x.node('preview').textContent,/等级 16/);assert.match(x.node('preview').textContent,/<img/);
 x.node('cancel').onclick();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);assert.match(x.node('payment-status').textContent,/未发送/);
 x.choose();const before=copy(x.ui.world),p=x.ui.confirm(),r=x.calls[0];
 assert.equal(r.path,'/api/pets/revive/one');assert.deepEqual(Object.keys(r.body).sort(),['epoch','expected_fee','expected_gold','expected_service','expected_source','pocket_slot','request_id']);assert.deepEqual(r.body.expected_source,before.pets['1:1']);assert.deepEqual(r.body.expected_service,service());
 x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.node('cancel').disabled,true);assert.deepEqual(copy(x.ui.world),before);
 x.event(receipt(r.body,'confirmed'));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
});
test('invalid numeric, mismatched or duplicate quote cannot become payable',async()=>{
 const edits=[q=>q.fee=true,q=>q.fee='1024',q=>q.fee=-1,q=>q.fee=4294967296,q=>q.fee=1.5,q=>q.source_generation=8,q=>q.level=17,q=>q.pocket_slot='1',q=>q.price_profile='',q=>q.price_profile={},q=>q.affordable='true'];
 for(const edit of edits){const s=state();edit(s.pet_revive_service.quotes[0]);const x=setup(s);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const s=state();s.pet_revive_service.quotes.push(quote());const x=setup(s);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('insufficient balance, missing complete state, variant and service mismatches block',async()=>{
 for(const edit of [s=>s.world.player.gold=0,s=>s.world.player.gold='5000',s=>s.pet_revive_service.quotes[0].affordable=false,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>s.world.pets['1:1'].stats_current=false,s=>s.world.pets['1:1'].variant=0,s=>s.world.pets['1:1'].slot=2,s=>s.world.pets['1:1'].generation=0,s=>s.world.player.hp=0,s=>s.pet_revive_service.service.extra=true,s=>s.pet_revive_service.uncertain=true,s=>delete s.world.entities['5:7']]){
  const s=state();edit(s);const x=setup(s);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0);
 }
 const s=state();s.world.player.gold=0;const x=setup(s);assert.match(x.node('source').children[1].textContent,/余额不足/);
});
test('full source, gold, service and quote changes invalidate preview before send',async()=>{
 for(const edit of [x=>x.ui.world.pets['1:1'].hp--,x=>x.ui.world.pets['1:1'].origin.raw_hash='new',x=>x.ui.world.pets['1:1'].generation++,x=>x.ui.world.player.gold++,x=>x.ui.flow.service.revision++,x=>x.ui.flow.service.tax_ratio_raw++,x=>x.ui.flow.quotes[0].fee++,x=>delete x.ui.world.entities['5:7']]){
  const x=setup();x.choose();edit(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);assert.match(x.node('payment-status').textContent,/已变化/);
 }
 const x=setup();x.choose();x.ui.world.pets['1:2']={slot:2};x.ui.paint();assert.notEqual(x.ui.choice,null);
});
test('zero numeric quote allowed; neither source nor gold changes imply confirmation',async()=>{
 const s=state();s.world.player.gold=0;s.pet_revive_service.quotes[0].fee=0;const x=setup(s);x.choose();const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected_fee,0);
 x.event(receipt(r.body));r.resolve({status:'pending'});await p;
 x.ui.world.pets['1:1'].variant=0;x.ui.event({type:'owner_pets',epoch:3});x.ui.event({type:'gold',epoch:3,gold:0});assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);
});
test('actual sibling shared locks block before send and restore after terminal',async()=>{
 const x=setup(state(),true);x.choose();assert.equal(x.node('confirm').disabled,false);const p=x.ui.confirm(),r=x.calls[0];
 assert.equal(x.w.inventoryTransferUI.locked(),true);assert.equal(x.w.shopUI.locked(),true);assert.notEqual(x.w.petUI.gate(),'');
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.equal(x.w.inventoryTransferUI.locked(),false);r.reject(Error('late'));await p;assert.equal(x.refreshes,0);
 for(const lock of [x=>x.w.gameplay.busy=true,x=>x.w.petUI.sending=true,x=>x.w.starterRewardUI={busy:true},x=>x.ui.world.inventory_operation={request_id:'inventory-other',status:'unconfirmed'},x=>x.ui.world.shop_operation={request_id:'shop-other',status:'conflict'},x=>x.ui.world.skill_operation={request_id:'skill-other',status:'pending'},x=>x.live.pending.add(0)]){
  const y=setup(state(),true);lock(y);y.choose();await y.ui.confirm();assert.equal(y.calls.length,0);
 }
});
test('only snapshot or SSE owns result, HTTP confirmed triggers read-only refresh',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];r.resolve(receipt(r.body,'confirmed'));await p;
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.equal(x.calls.length,1);
 const s=state();s.pet_revive_operation=receipt(r.body,'confirmed');x.live.generation++;x.ui.sync(s);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
});
test('all authoritative terminals latch against late HTTP and contradictory SSE',async()=>{
 for(const status of ['confirmed','conflict','unconfirmed'])for(const late of ['error','pending']){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');
  if(late==='error')r.reject(Object.assign(Error('late'),{serverRejected:true}));else r.resolve(receipt(r.body));await p;
  x.event(receipt(r.body,status==='confirmed'?'unconfirmed':'confirmed'));assert.equal(x.ui.operation.status,status);assert.equal(x.refreshes,0);
 }
});
test('network unknown locks and refreshes once without fabricating receipt or resend',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm();x.calls[0].reject(Error('lost'));await p;
 assert.equal(x.refreshes,1);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);x.choose();await x.ui.confirm();assert.equal(x.calls.length,1);
 x.live.generation++;x.ui.sync(state());assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);
});
test('explicit pre-submit rejection unlocks only before any authoritative receipt',async()=>{
 for(const seen of [false,true]){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];if(seen)x.event(receipt(r.body));r.reject(Object.assign(Error('guard'),{serverRejected:true}));await p;
  assert.equal(x.ui.busy,seen);assert.equal(x.ui.operation?.status,seen?'pending':undefined);assert.equal(x.refreshes,0);
 }
});
test('same epoch refresh preserves flight and missing receipt lock until authoritative result',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.sync(state());x.choose();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);
 r.reject(Object.assign(Error('old stream'),{serverRejected:true}));await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 const s=state();s.pet_revive_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
});
test('snapshot recovers own missed terminal before accepting another tab latest receipt',async()=>{
 for(const status of ['pending','confirmed']){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));
  const own=receipt(r.body,'confirmed'),other={...own,request_id:'another-tab',status};
  const s=state();s.pet_revive_operations=[own,other];s.pet_revive_operation=other;
  x.live.generation++;x.ui.sync(s);
  assert.equal(x.ui.operation.request_id,'another-tab');assert.equal(x.ui.operation.status,status);
  assert.equal(x.ui.busy,status==='pending');assert.equal(x.ui.paymentRequest,null);
  x.event(own);assert.equal(x.ui.operation.request_id,'another-tab');
  r.reject(Object.assign(Error('late old failure'),{serverRejected:true}));await p;
  assert.equal(x.ui.operation.request_id,'another-tab');assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);
 }
});
test('snapshot cannot release own waiting request using missing, pending, mismatched or malformed history',async()=>{
 const edits=[rows=>[],rows=>[{...rows[0],status:'pending'},rows[1]],
  rows=>[{...rows[0],fee:0},rows[1]],rows=>[{...rows[0],epoch:2},rows[1]],
  rows=>[rows[0],rows[0],rows[1]],rows=>[{...rows[0],prior_session:true},rows[1]],
  rows=>[{...rows[0],status:'rejected'},rows[1]],rows=>Array(257).fill(rows[0])];
 for(const edit of edits){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));
  const own=receipt(r.body,'confirmed'),other={...own,request_id:'another-tab'};
  const s=state();s.pet_revive_operations=edit([own,other]);s.pet_revive_operation=other;x.ui.sync(s);
  assert.equal(x.ui.operation.request_id,r.body.request_id);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);
  r.resolve({});await p;assert.equal(x.calls.length,1);
 }
});
test('old epoch HTTP and events never change replacement world or refresh it',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.live.epoch=4;x.live.generation++;const s=state();s.epoch=4;x.ui.sync(s);
 x.ui.event({type:'pet_revive_operation',epoch:3,operation:receipt(r.body,'confirmed')});r.reject(Error('old'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
});
test('metadata and unsupported statuses cannot spoof current operation',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];
 for(const delta of [{request_id:'other'},{pocket_slot:2},{source_generation:8},{epoch:4},{kind:'pet_recall'},{npc:6},{resource:29},{tax_ratio_raw:100},{service_request_id:'other'},{service_revision:2},{fee:0},{gold_before:1024},{status:'rejected'},{status:'success'},{status:['confirmed']},{fee:true}]){
  x.event({...receipt(r.body,'confirmed'),...delta});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 }
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('older completed request cannot overwrite a newer pending or terminal',async()=>{
 const x=setup();x.choose();const a=x.ui.confirm(),ra=x.calls[0];x.event(receipt(ra.body,'confirmed'));
 x.choose();const b=x.ui.confirm(),rb=x.calls[1];x.event(receipt(rb.body));x.event(receipt(ra.body,'confirmed'));assert.equal(x.ui.operation.request_id,rb.body.request_id);
 x.event(receipt(rb.body,'confirmed'));ra.reject(Error('late A'));rb.resolve({});await Promise.all([a,b]);x.event(receipt(ra.body,'unconfirmed'));assert.equal(x.ui.operation.request_id,rb.body.request_id);assert.equal(x.ui.operation.status,'confirmed');
});
test('closing service hides preview without cancelling payment or its visible receipt',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],close=x.ui.close();assert.equal(x.calls[1].path,'/api/pets/revive/close');assert.equal(x.node('window').hidden,true);assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/不会撤销/);
 x.event(receipt(r.body,'confirmed'));assert.match(x.node('status').textContent,/完整确认/);r.resolve({});x.calls[1].resolve({closed:true});await Promise.all([p,close]);assert.equal(x.calls.length,2);
});
test('prior-session terminal snapshot is read-only history and cannot acknowledge current payment',async()=>{
 const body={epoch:2,request_id:'previous',pocket_slot:1,expected_source:{generation:7},expected_service:service(),expected_fee:1024,expected_gold:5000};
 for(const status of ['confirmed','conflict','unconfirmed']){
  const s=state();s.pet_revive_operation={...receipt(body,status),prior_session:true};const x=setup(s);
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.match(x.node('payment-status').textContent,/上次操作记录/);assert.equal(x.ui.previousOperation.status,status);
  x.choose();assert.equal(x.node('confirm').disabled,false);const p=x.ui.confirm(),r=x.calls[0];
  x.live.generation++;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);assert.equal(x.ui.paymentRequest.request_id,r.body.request_id);
  x.event({...receipt(r.body,'confirmed'),prior_session:true});assert.equal(x.ui.operation,null);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
 }
 for(const delta of [{epoch:3},{epoch:4},{status:'pending'},{status:'rejected'},{fee:true},{prior_session:false}]){
  const s=state();s.pet_revive_operation={...receipt(body,'unconfirmed'),prior_session:true,...delta};const x=setup(s);assert.equal(x.ui.previousOperation,null);
 }
 const x=setup();x.choose();x.ui.event({type:'phase',epoch:2,phase:'offline'});assert.notEqual(x.ui.choice,null);
 const s=state();s.epoch=2;s.pet_revive_operation={...receipt(body,'unconfirmed'),prior_session:true};x.ui.sync(s);assert.equal(x.ui.previousOperation,null);assert.notEqual(x.ui.choice,null);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} payment UI groups passed; synthetic quotes/transport, no live payment.`)})().catch(e=>{console.error(e);process.exitCode=1});
