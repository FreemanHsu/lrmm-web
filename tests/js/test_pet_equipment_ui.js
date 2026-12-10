'use strict';
// Actual UI, synthetic DOM/transport. Source pet is original785 public projection;
// equip receipts are synthetic and do not claim a real 4F or restored equipment.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const raw='01000d01c2edb6fbd2c1c5b500000000000000000000000000000000000000010033001000115c000000000000115c000000000000217800000000000003000017001b001e0017000400040004000c000b0006001a0074002100020000023800000000000001000000000000000000000000000000000000';
const hash='602212afb7df11bfebd9b1c1e3ff662d2a62c28bca9ed8c4a27262e5a535f10b';
function pet(){return {storage:1,slot:0,resource:269,name:'马尔伊诺',level:16,budget:3,stats:[0,23,27,30,23,4,4,4,12,11,6,26,116,33],sex:0,variant:0,record91:0,experience:'23569',base_experience:'23569',next_experience:'30753',hp:6,max_hp:116,synergy:0,equipment_slots:1,equipment_items:[0,0,0],equipment_durations:[0,0,0],generation:1,origin:{record_hex:raw,raw_hash:hash,storage:1,slot:0},projection_revision:0,provenance:'packet',stats_current:true,record_hex:raw,raw_hash:hash}}
function state(){return {epoch:7,entry_generation:8,world:{map:'057',pets_snapshot_complete:true,skills_snapshot_complete:true,player:{name:'test',type:0,entity_id:123,hp:10,max_hp:10,gold:100,status:0},inventory:{pocket:{13:{slot:13,item:3709,count:1,option:0,option_level:0,duration:36000,synergy:0,synergy_level:0}},equipment:{}},pets:{'1:0':pet()}},pet_equipment_capabilities:{items:{3709:{item:3709,profile_id:'test-profile',required_level:0,source_count:1,duration_type:1}}},pet_equipment_operation:null,pet_equipment_operations:[]}}
class Element{constructor(){this.value='';this.children=[];this.textContent='';this.disabled=false}replaceChildren(...nodes){this.children=nodes}set innerHTML(_){throw Error('unsafe HTML')}}
function setup(s=state()){
 const nodes=new Map(),calls=[];let uuid=0;
 const x={s,entry:s.entry_generation,busy:false,uuidHook:null,gateHook:null,nameHook:null};
 const node=k=>{if(!nodes.has(k))nodes.set(k,new Element);return nodes.get(k)};
 const live=x.live={ready:true,epoch:s.epoch,generation:1,pending:new Set,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}))},refresh(){throw Error('No automatic recovery business')}};
 const w={};vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/pet-equipment-ui.js','utf8'),{window:w,document:{getElementById:id=>node(id.replace('pet-equipment-','')),createElement:()=>new Element},crypto:{randomUUID(){x.uuidHook?.();return 'request-'+(++uuid)}}});
 const ui=x.ui=new w.PetEquipmentUI({live,getEntry:()=>x.entry,externalBusy:()=>{x.gateHook?.();return x.busy},itemName:id=>{x.nameHook?.();return '<img> '+id}});ui.sync(s);
 return Object.assign(x,{calls,node,event(op,epoch=live.epoch){ui.event({type:'pet_equipment_operation',epoch,operation:op})},choose(){node('source').value='13';node('source').onchange();node('target').value='0';node('target').onchange()},start(){x.choose();return ui.confirm()},sync(next){x.s=next;x.entry=next.entry_generation;ui.sync(next)}});
}
function receipt(body,stage=0,status=stage===3?'confirmed':'pending'){
 const op={kind:'pet_equipment',...copy(body),source_generation:body.expected_pet.generation,profile_id:'test-profile',status,inventory_observed:stage>=1,equipment_observed:stage>=2,stats_observed:stage>=3,partial_observed:stage>0&&status!=='confirmed',observations:{inventory:null,equipment:null,stats:null,rejection:null}};
 if(stage>=1)op.observations.inventory={sequence:10,source_after:null};
 if(stage>=2)op.observations.equipment={sequence:11,item:3709,duration:body.expected_item.duration};
 if(stage>=3)op.observations.stats={sequence:12,stats:copy(body.expected_pet.stats),synergy:0};
 return op;
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('original source fixture integrity',()=>{assert.equal(Buffer.from(raw,'hex').length,120);assert.equal(require('node:crypto').createHash('sha256').update(Buffer.from(raw,'hex')).digest('hex'),hash)});
test('normal source/target preview and cancellation are zero POST, safe text only',async()=>{
 const x=setup(),before=copy(x.s);x.choose();assert.ok(x.ui.choice);assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/36000.*马尔伊诺.*装备槽 0/);assert.match(x.node('preview').textContent,/<img>/);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.deepEqual(x.s,before);
});
test('exact eight request fields, frozen full source and one POST; cancel cannot undo sent',async()=>{
 const x=setup(),before=copy(x.s),p=x.start();await x.ui.confirm();assert.equal(x.calls.length,1);const call=x.calls[0];assert.equal(call.path,'/api/pets/equipment/equip');assert.deepEqual(Object.keys(call.body).sort(),['epoch','entry_generation','request_id','pocket_slot','equipment_slot','bag_slot','expected_pet','expected_item'].sort());assert.deepEqual(call.body.expected_pet,before.world.pets['1:0']);assert.deepEqual(call.body.expected_item,before.world.inventory.pocket[13]);x.ui.cancel();assert.equal(x.ui.busy,true);call.resolve({});await p;assert.equal(x.ui.busy,true);assert.deepEqual(x.s,before);assert.match(x.node('status').textContent,/不会重发/);
});
test('trusted capability and complete online/source fields required',async()=>{
 const changes=[s=>delete s.pet_equipment_capabilities,s=>s.pet_equipment_capabilities.items={},s=>s.pet_equipment_capabilities.items[3709].profile_id=' ',s=>s.pet_equipment_capabilities.items[3709].required_level=true,s=>s.pet_equipment_capabilities.items[3709].extra=1,s=>delete s.entry_generation,s=>s.entry_generation=0,s=>s.entry_generation=true,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>s.world.player.hp=0,s=>delete s.world.player.name,s=>s.world.player.type=true,s=>s.world.player.entity_id=-1,s=>s.world.inventory.pocket[13].count=2,s=>s.world.inventory.pocket[13].duration=0,s=>s.world.inventory.pocket[13].duration=4294967296,s=>s.world.inventory.pocket[13].option=1,s=>delete s.world.inventory.pocket[13].synergy,s=>s.world.inventory.pocket[13].extra=1];
 for(const change of changes){const s=state();change(s);const x=setup(s);await x.start();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
});
test('dead/incomplete/closed/full/under-level target disabled with readable reason',async()=>{
 const changes=[s=>s.world.pets['1:0'].variant=1,s=>s.world.pets['1:0'].stats_current=false,s=>s.world.pets['1:0'].hp=0,s=>s.world.pets['1:0'].generation=true,s=>delete s.world.pets['1:0'].projection_revision,s=>s.world.pets['1:0'].origin.raw_hash='b'.repeat(64),s=>s.world.pets['1:0'].equipment_slots=0,s=>s.world.pets['1:0'].equipment_slots=4,s=>s.world.pets['1:0'].equipment_items[0]=3709,s=>s.world.pets['1:0'].equipment_durations[0]=1,s=>s.pet_equipment_capabilities.items[3709].required_level=17];
 for(const change of changes){const s=state();change(s);const x=setup(s);await x.start();assert.equal(x.calls.length,0);assert.equal(x.node('target').children[1].disabled,true);assert.ok(x.node('target').children[1].textContent.length>10)}
});
test('first open empty slot only and derived current equipment need not match old67',async()=>{
 const s=state(),pet=s.world.pets['1:0'];pet.equipment_slots=3;pet.equipment_items=[3709,0,0];pet.equipment_durations=[1000,0,0];pet.projection_revision=3;pet.provenance='stats';const x=setup(s),p=x.start();assert.equal(x.calls[0].body.equipment_slot,1);assert.equal(x.calls[0].body.expected_pet.origin.record_hex,raw);x.calls[0].resolve(receipt(x.calls[0].body,3));await p;assert.equal(x.ui.operation.status,'confirmed');
});
test('additional active pet does not prohibit pocket equip',async()=>{
 const s=state();s.world.pets['0:0']={storage:0,slot:0,generation:2,stats_current:true};const x=setup(s),p=x.start();assert.equal(x.calls.length,1);x.calls[0].resolve(receipt(x.calls[0].body,3));await p;
});
test('preview source/target/identity/profile/world/entry/stream changes block before POST',async()=>{
 const changes=[x=>x.s.world.inventory.pocket[13].duration--,x=>x.s.world.pets['1:0'].generation++,x=>x.s.world.pets['1:0'].projection_revision++,x=>x.s.world.pets['1:0'].new_field={value:1},x=>x.s.world.player.entity_id++,x=>x.s.world.player.name='other',x=>x.s.world.player.type++,x=>x.ui.profiles[3709].profile_id='other',x=>x.ui.world=copy(x.ui.world),x=>x.live.generation++,x=>x.live.epoch++,x=>x.entry++,x=>x.live.ready=false];
 for(const change of changes){const x=setup();x.choose();change(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('UUID and post-render revalidation prevent synchronous source/gate races',async()=>{
 for(const hook of [x=>x.s.world.pets['1:0'].generation++,x=>x.s.world.inventory.pocket[13].duration--,x=>x.busy=true,x=>x.entry++]){const x=setup();x.uuidHook=()=>hook(x);await x.start();assert.equal(x.calls.length,0)}
 const x=setup();x.nameHook=()=>{if(x.ui.flight)x.s.world.inventory.pocket[13].count=2};await x.start();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);
 const y=setup();y.gateHook=()=>{if(y.ui.flight)y.busy=true};await y.start();assert.equal(y.calls.length,0);assert.equal(y.ui.busy,false);
});
test('injected other-owner gate and pending block, local getter never recurses',async()=>{
 const x=setup();x.busy=true;await x.start();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);
 const y=setup();y.live.pending.add('other');await y.start();assert.equal(y.calls.length,0);
 const z=setup();z.gateHook=()=>void z.ui.busy;const p=z.start();assert.equal(z.calls.length,1);z.calls[0].resolve(receipt(z.calls[0].body,3));await p;
});
test('synchronous reentrant confirm can send only once',async()=>{
 const x=setup();x.uuidHook=()=>void x.ui.confirm();const p=x.start();assert.equal(x.calls.length,1);x.calls[0].resolve(receipt(x.calls[0].body,3));await p;
});
test('three ordered observations are monotonic and SSE terminal beats late HTTP',async()=>{
 const x=setup(),p=x.start(),body=x.calls[0].body;
 for(let n=0;n<=3;n++){x.event(receipt(body,n));assert.equal(x.ui.operation.inventory_observed,n>=1);assert.equal(x.ui.operation.equipment_observed,n>=2);assert.equal(x.ui.operation.stats_observed,n===3)}
 assert.equal(x.ui.busy,false);x.event(receipt(body,0));x.calls[0].resolve(receipt(body,1));await p;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/背包物品 已确认.*宠物装备 已确认.*宠物属性 已同步/);
});
test('terminal SSE permits a new explicit intent while previous HTTP remains late',async()=>{
 const x=setup(),p=x.start(),a=x.calls[0];x.event(receipt(a.body,3));const q=x.start();assert.equal(x.calls.length,2);x.event(receipt(a.body,0));assert.equal(x.ui.request.request_id,x.calls[1].body.request_id);a.reject(Error('late'));await p;assert.equal(x.ui.request.request_id,x.calls[1].body.request_id);x.calls[1].resolve(receipt(x.calls[1].body,3));await q;
});
test('known rejected keeps code and releases; unknown/partial refuses retry',async()=>{
 for(const [code,stage,status] of [[1,0,'rejected'],[2,0,'rejected'],[255,0,'rejected'],[99,0,'unconfirmed'],[1,1,'conflict']]){const x=setup(),p=x.start(),op=receipt(x.calls[0].body,stage,status);op.observations.rejection={sequence:20,kind:1,code};x.event(op);assert.equal(x.ui.operation.status,status);assert.match(x.node('status').textContent,new RegExp('code='+code));x.calls[0].resolve({});await p;assert.equal(x.ui.busy,status!=='rejected');if(status!=='rejected'){await x.start();assert.equal(x.calls.length,1)}}
});
test('partial receipt cannot regress or swap its evidence',async()=>{
 const x=setup(),p=x.start(),body=x.calls[0].body,part=receipt(body,2);x.event(part);x.event(receipt(body,1));const changed=receipt(body,3);changed.observations.inventory.sequence=9;x.event(changed);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.operation.observations.inventory.sequence,10);x.calls[0].resolve({});await p;assert.equal(x.ui.busy,true);
});
test('malformed/frozen/foreign receipts never settle local request',async()=>{
 const changes=[o=>o.request_id='other',o=>o.epoch++,o=>o.entry_generation++,o=>o.source_generation++,o=>o.profile_id='other',o=>o.bag_slot++,o=>o.expected_pet.extra=1,o=>o.expected_item.duration--,o=>o.observations.equipment.item=1,o=>o.observations.equipment.duration--,o=>o.observations.inventory.source_after={},o=>o.observations.stats.sequence=10,o=>o.observations.inventory.sequence=true,o=>o.observations.stats.stats.pop(),o=>o.partial_observed=true,o=>o.stats_observed=false,o=>o.extra=1,o=>o.prior_session=true];
 for(const change of changes){const x=setup(),p=x.start(),op=receipt(x.calls[0].body,3);change(op);assert.doesNotThrow(()=>x.event(op));assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);x.calls[0].resolve({});await p}
});
test('all three partial cuts retain real evidence and unknown never retries',async()=>{
 for(let stage=0;stage<3;stage++){const x=setup(),p=x.start();x.event(receipt(x.calls[0].body,stage,'unconfirmed'));x.calls[0].reject(Error('lost'));await p;x.ui.cancel();await x.start();assert.equal(x.calls.length,1);assert.equal(x.ui.operation.inventory_observed,stage>=1);assert.equal(x.ui.busy,true)}
});
test('transport unknown and malformed HTTP remain locked, serverRejected before receipt releases',async()=>{
 const x=setup(),p=x.start();x.calls[0].reject(Error('lost'));await p;await x.start();assert.equal(x.calls.length,1);assert.equal(x.ui.unknown,true);
 const y=setup(),q=y.start();y.calls[0].reject(Object.assign(Error('not sent'),{serverRejected:true}));await q;assert.equal(y.ui.busy,false);assert.match(y.node('status').textContent,/未提交/);
 const z=setup(),r=z.start();z.event(receipt(z.calls[0].body,1));z.calls[0].reject(Object.assign(Error('late'),{serverRejected:true}));await r;assert.equal(z.ui.busy,true);assert.equal(z.ui.operation.inventory_observed,true);
});
test('full history prioritizes own terminal over unrelated latest and preserves terminal on replacement',async()=>{
 const x=setup(),p=x.start(),own=receipt(x.calls[0].body,3),foreign={...copy(own),request_id:'foreign'},s=copy(x.s);s.pet_equipment_operations=[own,foreign];s.pet_equipment_operation=foreign;x.sync(s);assert.equal(x.ui.operation.request_id,own.request_id);assert.equal(x.ui.busy,false);s.pet_equipment_operations=[receipt(x.calls[0].body)];s.pet_equipment_operation=receipt(x.calls[0].body);x.sync(s);assert.equal(x.ui.operation.status,'confirmed');x.calls[0].reject(Error('old'));await p;
});
test('initial snapshot terminal in complete history cannot be downgraded by stale latest',()=>{
 const x=setup(),body={epoch:7,entry_generation:8,request_id:'other',pocket_slot:0,equipment_slot:0,bag_slot:13,expected_pet:pet(),expected_item:copy(x.s.world.inventory.pocket[13])};const s=copy(x.s);s.pet_equipment_operations=[receipt(body,3)];s.pet_equipment_operation=receipt(body);x.sync(s);assert.equal(x.ui.operation,null);assert.match(x.node('receipts').children[0].textContent,/已确认/);
});
test('corrupt duplicate history/unrelated latest cannot release outstanding own request',async()=>{
 const x=setup(),p=x.start(),own=receipt(x.calls[0].body,3),s=copy(x.s);s.pet_equipment_operations=[own,own];s.pet_equipment_operation={...own,request_id:'foreign'};x.sync(s);assert.equal(x.ui.busy,true);x.calls[0].resolve(own);await p;assert.equal(x.ui.busy,true);
});
test('same epoch new stream retains unresolved lock and late HTTP changes no note',async()=>{
 const x=setup(),p=x.start();x.live.generation++;x.sync(copy(x.s));const before=x.node('status').textContent;x.calls[0].reject(Object.assign(Error('old'),{serverRejected:true}));await p;assert.equal(x.ui.busy,true);assert.equal(x.node('status').textContent,before);
});
test('new epoch or new entry only uses prior snapshot as history, never ACK',async()=>{
 for(const changeEpoch of [true,false]){const x=setup(),p=x.start(),old=receipt(x.calls[0].body,1,'unconfirmed'),s=state();s.entry_generation=9;if(changeEpoch){s.epoch=8;x.live.epoch=8}x.live.generation++;s.pet_equipment_operation={...old,prior_session:true};x.sync(s);x.choose();const note=x.node('status').textContent;assert.equal(x.ui.busy,false);assert.ok(x.ui.choice);assert.match(x.node('receipts').children[0].textContent,/上次历史/);x.event(receipt(x.calls[0].body,3),7);x.calls[0].reject(Error('late'));await p;assert.equal(x.node('status').textContent,note);assert.ok(x.ui.choice)}
});
test('clear/phase hides preview but retains sent unknown lock; late promises cannot paint it',async()=>{
 const x=setup(),p=x.start();x.ui.event({type:'phase',epoch:7,phase:'offline'});assert.equal(x.ui.world,null);const before=x.node('status').textContent;x.calls[0].reject(Error('lost'));await p;assert.equal(x.ui.busy,true);assert.equal(x.node('status').textContent,before);
});

// Generated by real PetLifecycle 53/8E/BC and _rows; synthetic conversion packets.
const convertedRows=[{"storage":1,"slot":3,"resource":269,"name":"马尔伊诺","level":16,"budget":3,"stats":[0,23,27,30,23,4,4,4,12,11,6,26,116,33],"sex":0,"variant":0,"record91":0,"experience":"23569","base_experience":"23569","next_experience":"30753","hp":6,"max_hp":116,"synergy":0,"equipment_slots":1,"equipment_items":[0,0,0],"equipment_durations":[0,0,0],"generation":3,"origin":{"record_hex":"01000d01c2edb6fbd2c1c5b500000000000000000000000000000000000000010033001000115c000000000000115c000000000000217800000000000003000017001b001e0017000400040004000c000b0006001a0074002100020000023800000000000001000000000000000000000000000000000000","raw_hash":"602212afb7df11bfebd9b1c1e3ff662d2a62c28bca9ed8c4a27262e5a535f10b","storage":1,"slot":0},"projection_revision":3,"provenance":"pocket_stats","stats_current":true},{"storage":1,"slot":3,"resource":269,"name":"马尔伊诺","level":16,"budget":3,"stats":[0,23,27,30,23,4,4,4,12,11,6,26,116,33],"sex":0,"variant":0,"record91":0,"experience":"23569","base_experience":"23569","next_experience":"30753","hp":6,"max_hp":116,"synergy":0,"equipment_slots":1,"equipment_items":[0,0,0],"equipment_durations":[0,0,0],"generation":2,"origin":{"record_hex":"00020d01c2edb6fbd2c1c5b500000000000000000000000000000000000000010033001000115c000000000000115c000000000000217800000000000003000017001b001e0017000400040004000c000b0006001a0074002100020000023800000000000001000000000000000000000000000000000000","raw_hash":"e4aad63b2e31277cc7fe3319de261df2ab7cc93fc661dc7eb74d29c780d90a28","storage":0,"slot":2},"projection_revision":2,"provenance":"pocket_stats","stats_current":true}];
test('real lifecycle recalled pocket with distinct origin has no compatibility aliases',async()=>{
 for(const row of convertedRows){const s=state();s.world.pets={'1:3':copy(row)};const x=setup(s);x.node('source').value='13';x.node('source').onchange();x.node('target').value='3';x.node('target').onchange();const p=x.ui.confirm();assert.equal(x.calls.length,1);assert.deepEqual(x.calls[0].body.expected_pet,row);assert.equal(Object.hasOwn(x.calls[0].body.expected_pet,'record_hex'),false);x.calls[0].resolve(receipt(x.calls[0].body,3));await p;assert.equal(x.ui.operation.status,'confirmed')}
});
test('origin domain and present compatibility aliases remain strict',async()=>{
 for(const change of [p=>p.origin.storage=2,p=>p.origin.storage=true,p=>{p.origin.storage=0;p.origin.slot=3},p=>p.origin.slot=20,p=>p.record_hex='00'.repeat(120),p=>p.raw_hash='b'.repeat(64)]){const s=state(),row=copy(convertedRows[0]);change(row);s.world.pets={'1:3':row};const x=setup(s);x.node('source').value='13';x.node('source').onchange();x.node('target').value='3';x.node('target').onchange();await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const field of ['record_hex','raw_hash']){const s=state();delete s.world.pets['1:0'][field];const x=setup(s);await x.start();assert.equal(x.calls.length,0)}
});

(async()=>{let failures=0;for(const [name,fn] of tests){try{await fn();console.log('ok - '+name)}catch(e){failures++;console.error('FAIL - '+name);console.error(e.stack)}}console.log(`${tests.length-failures}/${tests.length} passed`);process.exitCode=failures?1:0})();
