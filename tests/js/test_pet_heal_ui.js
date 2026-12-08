'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...children){this.children=children}set innerHTML(_){throw Error('Unsafe HTML')}}
const stats=(hp,mp,maxHP,maxMP)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,maxHP,maxMP];
const pet=slot=>({storage:0,slot,generation:slot+7,resource:208+slot,name:'宠物 <'+slot+'>',level:16,hp:40+slot,max_hp:120,stats_current:true,status:0,stats:stats(40+slot,10,120,30)});
const state=()=>({epoch:3,last_event_id:5,pet_heal_capability:{skill:6,level:5,target:'own_active_pet',mp_cost:70,max_distance:8,cooldown_ms:4000},world:{map:'057',player:{entity_id:22,hp:50,max_hp:60,status:0,stats:stats(50,140,60,200)},skills_snapshot_complete:true,skills:[{skill:6,level:5}],pets_snapshot_complete:true,pets:{'0:0':pet(0),'0:1':pet(1),'0:2':pet(2),'1:0':{...pet(0),storage:1}},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'pet_heal',epoch:body.epoch,request_id:body.request_id,skill:6,level:5,target:copy(body.target),expected:{mp:body.expected.mp,hp:body.expected.hp,max_hp:body.expected.max_hp,cost:70},status,mp_observed:status==='confirmed',hp_observed:status==='confirmed',success_observed:status==='confirmed',started_ms:123.5,...(status==='confirmed'?{raw_result:1}:status==='rejected'?{raw_result:4}:{})});
function setup(s=state()){
 const nodes=new Map(['choice','select','confirm','cancel','preview','status'].map(k=>['pet-heal-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{createElement:()=>new Element,getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'pet-heal-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-heal-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,cell:[100+slot,100],target:[100+slot,100],position_valid:true}]))};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,petHealGate:()=>shared},ui=new context.window.PetHealUI(view);ui.sync(s);
 return {ui,live,view,calls,node:id=>nodes.get('pet-heal-'+id),choose:slot=>{nodes.get('pet-heal-choice').value=String(slot);nodes.get('pet-heal-choice').onchange()},event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('all three active slots preview target/name/HP/cost; cancel and switching selection send nothing',async()=>{
 assert.equal(typeof require('../../web/pet-heal-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 assert.equal(x.node('choice').children.length,3);
 for(let slot=0;slot<3;slot++){x.choose(slot);assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.target.slot,slot);assert.match(x.node('preview').textContent,new RegExp('出战槽 '+(slot+1)));assert.match(x.node('preview').textContent,/70 MP.*满 HP/);x.ui.cancel();await x.ui.confirm()}
 x.ui.select();x.choose(1);assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
});
test('strict body once per confirmed selection and no local owner or pet stat mutation',async()=>{
 for(let slot=0;slot<3;slot++){
  const x=setup(),before=copy(x.ui.world);x.choose(slot);x.node('select').onclick();const p=x.node('confirm').onclick(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.select(),false);
  assert.equal(r.path,'/api/skill/heal-pet');assert.deepEqual(r.body,{epoch:3,request_id:'pet-heal-1',expected:{skill:6,level:5,mp:140,hp:40+slot,max_hp:120},target:{slot,generation:slot+7,resource:slot+208}});assert.equal(x.calls.length,1);
  x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
  x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/主人 MP、目标宠物 HP 与施放成功回复/);assert.deepEqual(copy(x.ui.world),before);
 }
});
test('capability exactness, complete learned skill source and owner MP/HP fail closed',async()=>{
 const edits=[s=>delete s.pet_heal_capability,s=>s.pet_heal_capability.extra=1,s=>s.pet_heal_capability.skill=1,s=>s.pet_heal_capability.level=4,s=>s.pet_heal_capability.target='self',s=>s.pet_heal_capability.mp_cost=69,s=>s.pet_heal_capability.max_distance=9,s=>s.pet_heal_capability.cooldown_ms=5000,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills[0].level=4,s=>s.world.skills.push({skill:6,level:5}),s=>s.world.player.stats[11]=69,s=>s.world.player.stats[11]=201,s=>s.world.player.stats[0]=-1,s=>s.world.player.stats.pop(),s=>s.world.player.hp=49,s=>s.world.player.status=1,s=>s.world.player.stats[10]=0,s=>s.world.player.entity_id=1024,s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.live.ready=false;assert.equal(x.ui.select(),false);
});
test('pocket, stale stats, malformed generation and dead/incomplete pet records are unavailable',async()=>{
 const edits=[p=>p.storage=1,p=>p.slot=1,p=>p.generation=0,p=>p.generation='7',p=>p.resource=0,p=>p.stats_current=false,p=>p.hp=0,p=>p.max_hp=119,p=>p.stats.pop(),p=>p.stats[2]=null,p=>p.status=1,p=>p.hp=121];
 for(const edit of edits){const s=state();s.world.pets={'0:0':pet(0),'1:0':{...pet(0),storage:1}};edit(s.world.pets['0:0']);const x=setup(s);assert.equal(x.ui.available().length,0);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const s=state();s.world.pets_snapshot_complete=false;assert.equal(setup(s).ui.select(),false);
});
test('authoritative static positions, matching generation and Chebyshev <=8 are required',()=>{
 const edits=[x=>x.live.motion.delete(0),x=>x.live.motion.delete(1),x=>x.live.motion.get(0).generation=1,x=>x.live.motion.get(1).generation=8,x=>x.live.motion.get(1).position_valid=false,x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(1).target=[102,100],x=>x.live.motion.get(0).cell=[-1,100],x=>x.live.pending.add(1),x=>Object.assign(x.live.motion.get(1),{cell:[109,109],target:[109,109]})];
 for(const edit of edits){const x=setup();edit(x);assert.equal(x.ui.select(),false)}
 const x=setup();Object.assign(x.live.motion.get(1),{cell:[108,108],target:[108,108]});assert.equal(x.ui.select(),true);
});
test('shared gate is fail closed and busy does not recurse through shared gate',async()=>{
 const x=setup();delete x.view.petHealGate;assert.equal(x.ui.select(),false);x.view.petHealGate=()=>'';x.ui.select();x.view.petHealGate=()=>{throw Error('recursive busy')};assert.equal(x.ui.busy,true);
 for(const value of [undefined,null,false,'移动中','等待资产结果']){x.view.petHealGate=()=>value;await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
});
test('preview invalidation binds exact preimage and identity but ignores mutable raw hashes',async()=>{
 const edits=[x=>x.ui.world.player.stats[11]--,x=>{const p=x.ui.world.pets['0:0'];p.hp++;p.stats[10]++},x=>{const p=x.ui.world.pets['0:0'];p.max_hp++;p.stats[12]++},x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].resource++,x=>delete x.ui.world.pets['0:0'],x=>x.ui.world.skills[0].level++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.capability=null];
 for(const edit of edits){const x=setup();x.ui.select();edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
 const x=setup();x.ui.select();x.ui.world.pets['0:0'].raw_hash='changed';x.ui.world.pets['0:0'].record_hex='changed';assert.equal(x.ui.previewValid(),true);x.ui.cancel();assert.equal(x.calls.length,0);
});
test('wrong target, generation, resource, owner preimage and malformed three-proof receipts cannot acknowledge',async()=>{
 const edits=[o=>o.kind='self_heal',o=>o.request_id='other',o=>o.epoch++,o=>o.skill=1,o=>o.level=4,o=>o.target.slot=1,o=>o.target.generation++,o=>o.target.resource++,o=>o.target.owner=22,o=>o.target='self',o=>o.expected.mp=10,o=>o.expected.hp=50,o=>o.expected.max_hp=60,o=>o.expected.cost=69,o=>o.expected.extra=1,o=>o.hp_observed=false,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.raw_result=2,o=>delete o.raw_result,o=>o.extra=1,o=>o.prior_session=true,o=>o.started_ms=Infinity];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('full HP same-value evidence is valid; HP/MP state changes alone never acknowledge',async()=>{
 const s=state();s.world.pets['0:0'].hp=120;s.world.pets['0:0'].stats[10]=120;const x=setup(s);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 x.ui.world.player.stats[11]=70;x.ui.event({type:'stats',id:6,epoch:3});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'confirmed'),{id:7});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.ui.operation.expected.hp,120);
});
test('HTTP success is never ACK; unknown response or loss reads once without resend',async()=>{
 for(const success of [true,false]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));
  await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
});
test('partial receipt refreshes once and cannot be filled by later stats/snapshot numbers',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];const partial={...receipt(r.body),hp_observed:true};x.event(partial);assert.equal(x.refreshes,1);x.event({...partial,mp_observed:true});assert.equal(x.refreshes,1);
 const s=state();s.last_event_id=20;s.world.player.stats[11]=70;s.world.pets['0:0'].hp=120;s.world.pets['0:0'].stats[10]=120;x.ui.sync(s);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);
 r.resolve({});await p;assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
});
test('only proven raw2/4/6 rejections release; unsafe rejected and unknown raw keep waiting',async()=>{
 for(const code of [2,4,6]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.match(x.node('status').textContent,/服务器拒绝/)}
 for(const code of [0,3,5,7,8,12,14,255]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});assert.equal(x.ui.operation,null);x.event({...receipt(r.body,'unconfirmed'),raw_result:code});r.resolve({});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1)}
});
test('safe gateway refusal only releases before receipt and its delayed ACK is retired',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('<private>'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/网关未提交/);assert.doesNotMatch(x.node('status').textContent,/private/);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.busy,true);assert.equal(y.ui.operation.status,'pending');
});
test('terminal receipts latch against late pending and all HTTP outcomes',async()=>{
 for(const status of ['confirmed','rejected','unconfirmed','conflict'])for(const outcome of ['ok','rejected','lost']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));
  if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejected'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,!['confirmed','rejected'].includes(status));assert.equal(x.refreshes,['confirmed','rejected'].includes(status)?0:1);
 }
});
test('same epoch stream refresh preserves unresolved ownership but ignores old HTTP and SSE',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);
 const s=state();s.last_event_id=11;x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:12},1);assert.equal(x.ui.operation,null);r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);
 s.last_event_id=13;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
});
test('snapshot requires matching receipt; old snapshots cannot regress terminal',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],s=state();s.last_event_id=20;s.world.skill_operation=receipt({...r.body,request_id:'other'},'confirmed');x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 s.last_event_id=21;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);s.world.skill_operation.expected.hp=999;assert.equal(x.ui.operation.expected.hp,40);
 const stale=state();stale.last_event_id=20;stale.world.skill_operation=receipt(r.body);x.ui.sync(stale);assert.equal(x.ui.operation.status,'confirmed');r.resolve({});await p;assert.equal(x.refreshes,0);
});
test('new epoch/map/owner retires old receipt; prior session is history only',async()=>{
 for(const key of ['epoch','map','actor']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],s=state();if(key==='epoch'){x.live.epoch=4;s.epoch=4}else if(key==='map')s.world.map='058';else s.world.player.entity_id=23;
  s.last_event_id=20;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:21});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.reject(Error('old'));await p;assert.equal(x.refreshes,0);
 }
 const x=setup(),s=state();x.live.epoch=4;s.epoch=4;s.world.skill_operation={...receipt({epoch:3,request_id:'prior',target:{slot:0,generation:7,resource:208},expected:{mp:140,hp:40,max_hp:120}},'unconfirmed'),prior_session:true};x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/上次.*不确认当前/);assert.equal(x.refreshes,0);
});
test('target replacement cannot acknowledge old flight or unlock a new target',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.ui.world.pets['0:0'].generation=20;x.live.motion.get(1).generation=20;x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'unconfirmed'));r.resolve({});await p;assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.refreshes,1);assert.equal(x.ui.select(),false);
});
test('offline disables choice and preserves unresolved lock; clear cannot become a retry',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.ready=false;x.ui.event({type:'phase',phase:'offline',epoch:3,id:9});assert.equal(x.ui.busy,true);assert.equal(x.node('choice').disabled,true);assert.equal(x.ui.preview,null);
 r.resolve({});await p;assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
});
test('old terminal cannot overwrite a newer flight; refresh failure remains locked',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),first=x.calls[0];x.event(receipt(first.body,'confirmed'));first.resolve({});await p;
 x.ui.select();const q=x.ui.confirm(),second=x.calls[1];x.event(receipt(first.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.flight.request_id,second.body.request_id);
 x.live.refresh=()=>Promise.reject(Error('private'));second.reject(Error('lost'));await q;assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/同步未完成/);assert.doesNotMatch(x.node('status').textContent,/private/);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} pet-heal UI tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
