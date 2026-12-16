'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const stats=(hp=50,mp=140)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,60,200];
const monster=()=>({kind:4,id:17,key:'4:17',resource:208,entry_generation:7,name:'怪物 <img onerror=x>',hp:40,max_hp:120,status:0,cell:[101,100],target:[101,100]});
const state=()=>({epoch:3,last_event_id:5,fireball_capability:{skill:8,level:5,target:'monster',mp_cost:65,max_distance:8,cooldown_ms:3500},world:{map:'057',player:{entity_id:22,hp:50,max_hp:60,status:0,stats:stats()},skills_snapshot_complete:true,skills:[{skill:8,level:5}],entities:{'4:17':monster()},combat:{target:null},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'fireball',epoch:body.epoch,request_id:body.request_id,skill:8,level:5,target:copy(body.target),expected:{mp:body.expected.mp,cost:65},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:false,started_ms:123.5,...(status==='confirmed'?{raw_result:1,damage:30}:status==='rejected'?{raw_result:4}:{})});
function setup(s=state(),timer=()=>1){
 const nodes=new Map(['target','select','confirm','cancel','preview','status'].map(k=>['fireball-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='',chosen=s.world?.entities?.['4:17'];
 const context=vm.createContext({setTimeout:timer,window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'fireball-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/fireball-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([[0,{slot:0,generation:0,cell:[100,100],target:[100,100],position_valid:true}]])};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,fireballGate:()=>shared,getTarget:()=>chosen},ui=new context.window.FireballUI(view);ui.sync(s);
 return {ui,live,view,calls,node:id=>nodes.get('fireball-'+id),choose:p=>{chosen=p;ui.paint()},event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
require('./owner_cast_bounds')(test,setup,state);
test('distinguishes an unsettled owner from a moving target without sending',()=>{
 const x=setup(),owner=x.live.motion.get(0);
 owner.target=[101,100];assert.match(x.ui.gate(),/主人静止位置/);
 owner.target=owner.cell;x.ui.world.entities['4:17'].target=[104,101];
 assert.match(x.ui.gate(),/目标移动信息/);assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0);
});
test('moving targets require both endpoints and bind the motion revision through confirmation',async()=>{
 const x=setup(),m=x.ui.selected();m.motion_revision=4;m.cell=[108,100];m.target=[109,100];
 assert.equal(x.ui.select(),false);
 m.target=[102,106];assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.movingTarget,true);
 m.target=[107,100];await x.ui.confirm();assert.equal(x.calls.length,0);
 assert.equal(x.ui.select(),true);
 m.motion_revision++;await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null);
 assert.equal(x.ui.select(),true);const p=x.ui.confirm(),r=x.calls[0];
 assert.equal(r.body.expected.target_motion_revision,5);r.resolve({});await p;
});
test('only a bound owner segment against a still monster may use the host range proof',async()=>{
 const x=setup(),o=x.live.motion.get(0),m=x.ui.selected();
 o.target=[102,100];o.motion_revision=5;m.motion_revision=2;
 x.ui.world.owner_motion_eligibility={generation:3};
 assert.equal(x.ui.select(),false);
 x.view.ownerMotionEnvelope=()=>({bound:2});
 assert.equal(x.ui.select(),true);
 x.ui.world.owner_motion_eligibility.generation++;await x.ui.confirm();assert.equal(x.calls.length,0);
 m.target=[102,100];assert.equal(x.ui.select(),false);
 m.target=m.cell;assert.equal(x.ui.select(),true);
 const p=x.ui.confirm(),r=x.calls[0];
 assert.equal(r.body.expected.move_generation,4);assert.equal(r.body.expected.target_motion_revision,2);
 r.resolve({});await p;
});
test('level 1 restored cooldown uses bridge time, stale events never unlock; zero MP rejects',async()=>{
 const s=state();s.world.skills.find(r=>r.skill===8).level=1;
 Object.assign(s.fireball_capability,{level:1,mp_cost:15,cooldown_ms:5500});
 s.world.player.stats[11]=15;s.skill_cooldown_until=6500;
 const x=setup(s);let clock=1000;x.live.bridgeNow=()=>clock;x.ui.paint();
 assert.equal(x.ui.cooldown(),6);assert.equal(x.ui.select(),false);
 x.ui.event({type:'skill_operation',epoch:2,id:100,skill_cooldown_until:0});clock=6499;
 assert.equal(x.ui.select(),false);clock=6500;assert.equal(x.ui.select(),true);
 x.ui.cancel();x.ui.world.player.stats[11]=0;assert.equal(x.ui.select(),false);
 assert.match(x.ui.gate(),/15 MP/);assert.equal(x.calls.length,0);
});
test('normal selection displays name, current HP and cost safely; cancel sends zero POST',async()=>{
 assert.equal(typeof require('../../web/fireball-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 x.node('select').onclick();assert.match(x.node('target').textContent,/怪物 <img onerror=x>.*40\/120/);assert.match(x.node('preview').textContent,/65 MP/);
 x.node('cancel').onclick();await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
 x.choose(null);assert.equal(x.ui.select(),false);assert.equal(x.node('confirm').disabled,true);
});
test('one exact POST per confirmation, no automatic movement or local HP/MP changes',async()=>{
 const x=setup(),before=copy(x.ui.world);x.node('select').onclick();const p=x.node('confirm').onclick(),r=x.calls[0];
 await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.select(),false);assert.equal(x.calls.length,1);
 assert.equal(r.path,'/api/skill/fireball');assert.deepEqual(r.body,{epoch:3,request_id:'fireball-1',expected:{skill:8,level:5,mp:140},target:{key:'4:17',resource:208,entry_generation:7}});
 x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器伤害 30/);assert.deepEqual(copy(x.ui.world),before);
});
test('missing or mismatched fixed capability, skills and owner stats fail closed',async()=>{
 const edits=[s=>delete s.fireball_capability,s=>s.fireball_capability.extra=1,s=>s.fireball_capability.skill=6,s=>s.fireball_capability.level=4,s=>s.fireball_capability.target='self',s=>s.fireball_capability.mp_cost=64,s=>s.fireball_capability.max_distance=9,s=>s.fireball_capability.cooldown_ms=4000,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills[0].level=4,s=>s.world.skills.push({skill:8,level:5}),s=>s.world.player.stats[11]=64,s=>s.world.player.stats[11]=201,s=>s.world.player.stats[0]=-1,s=>s.world.player.stats.pop(),s=>s.world.player.hp=49,s=>s.world.player.status=1,s=>s.world.player.stats[10]=0,s=>s.world.player.entity_id=8192,s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.live.ready=false;assert.equal(x.ui.select(),false);
});
test('only current kind4 with canonical id and generation is selectable',async()=>{
 const edits=[p=>p.kind=3,p=>p.id=18,p=>p.key='4:017',p=>p.key='4:1024',p=>p.entry_generation=0,p=>p.entry_generation='7',p=>p.resource=0,p=>p.hp=0,p=>p.hp=121,p=>p.max_hp=65536,p=>p.status=1];
 for(const edit of edits){const s=state();edit(s.world.entities['4:17']);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.choose(copy(x.ui.world.entities['4:17']));assert.equal(x.ui.select(),true);x.ui.cancel();
 x.choose({...monster(),entry_generation:6});assert.equal(x.ui.select(),false);x.choose({...monster(),resource:209});assert.equal(x.ui.select(),false);
 delete x.ui.world.entities['4:17'];assert.equal(x.ui.select(),false);
 for(const id of [0,1023]){const s=state(),m=monster();m.id=id;m.key='4:'+id;s.world.entities={[m.key]:m};const y=setup(s);y.choose(m);assert.equal(y.ui.select(),true)}
});
test('owner authoritative static position, monster static cell and Chebyshev <=8 are required',async()=>{
 const edits=[x=>x.live.motion.delete(0),x=>x.live.motion.get(0).slot=1,x=>x.live.motion.get(0).generation=1,x=>x.live.motion.get(0).position_valid=false,x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(0).target=[102,100],x=>x.live.motion.get(0).cell=[-1,100],x=>x.live.pending.add(1),x=>x.ui.world.entities['4:17'].target=[102,100],x=>x.ui.world.entities['4:17'].cell=[256,100],x=>{delete x.ui.world.entities['4:17'].target;x.ui.world.entities['4:17'].deadline=123},x=>Object.assign(x.ui.world.entities['4:17'],{cell:[109,109],target:[109,109]}),x=>x.ui.world.combat.target='4:17'];
 for(const edit of edits){const x=setup();edit(x);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();Object.assign(x.ui.world.entities['4:17'],{cell:[108,108],target:[108,108]});assert.equal(x.ui.select(),true);
});
test('static6A/B monster lacks target/deadline; partial moving record fails closed',async()=>{
 const s=state();delete s.world.entities['4:17'].target;const x=setup(s);assert.equal(x.ui.select(),true);x.ui.cancel();
 x.ui.world.entities['4:17'].deadline=123;assert.equal(x.ui.select(),false);
 delete x.ui.world.entities['4:17'].deadline;x.ui.world.entities['4:17'].target=undefined;assert.equal(x.ui.select(),false);
 delete x.ui.world.entities['4:17'].target;delete x.live.motion.get(0).target;assert.equal(x.ui.select(),false,'owner still needs explicit current stationary motion');
 assert.equal(x.calls.length,0);
});
test('shared gate is fail closed and busy getter never calls the gate',async()=>{
 const x=setup();delete x.view.fireballGate;assert.equal(x.ui.select(),false);x.view.fireballGate=()=>'';x.ui.select();x.view.fireballGate=()=>{throw Error('recursive busy')};assert.equal(x.ui.busy,true);
 for(const value of [undefined,null,false,'移动中','等待资产结果']){x.view.fireballGate=()=>value;await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
});
test('preview freezes MP and target identity but allows current nonlethal HP updates',async()=>{
 const edits=[x=>x.ui.world.player.stats[11]--,x=>x.ui.world.entities['4:17'].entry_generation++,x=>x.ui.world.entities['4:17'].resource++,x=>delete x.ui.world.entities['4:17'],x=>x.ui.world.entities['4:17'].hp=0,x=>x.ui.world.entities['4:17'].status=1,x=>x.ui.world.skills[0].level++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.capability=null];
 for(const edit of edits){const x=setup();x.ui.select();edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
 const x=setup();x.ui.select();x.ui.world.entities['4:17'].hp=20;x.ui.paint();assert.equal(x.ui.previewValid(),true);assert.match(x.node('preview').textContent,/20\/120/);x.ui.cancel();
});
test('selection switch invalidates preview even when the old monster remains',async()=>{
 const x=setup();x.ui.select();const other={...monster(),id:18,key:'4:18'};x.ui.world.entities[other.key]=other;x.choose(other);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);
});
test('malformed or unrelated receipts cannot acknowledge current intent',async()=>{
 const edits=[o=>o.kind='pet_heal',o=>o.request_id='other',o=>o.epoch++,o=>o.skill=6,o=>o.level=4,o=>o.target.key='4:18',o=>o.target.entry_generation++,o=>o.target.resource++,o=>o.target.owner=22,o=>o.target='self',o=>o.expected.mp=139,o=>o.expected.cost=64,o=>o.expected.hp=20,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.death_observed=1,o=>o.raw_result=2,o=>delete o.raw_result,o=>delete o.damage,o=>o.damage=-1,o=>o.damage=65536,o=>o.extra=1,o=>o.prior_session=true,o=>o.started_ms=Infinity];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('target death before success is accepted without requiring live target or HP proof',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],m=x.ui.world.entities['4:17'];
 m.hp=0;m.status=1;x.ui.world.player.stats[11]=75;x.ui.event({type:'entity_state',key:m.key,status:1,epoch:3,id:6});x.choose(null);
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.event({...receipt(r.body,'confirmed'),death_observed:true,damage:400},{id:7});const after=copy(x.ui.world);
 x.event({...receipt(r.body,'confirmed'),death_observed:true,damage:400},{id:8});r.resolve({status:'unconfirmed'});await p;
 assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/已观察所选怪物死亡/);assert.deepEqual(copy(x.ui.world),after);assert.equal(x.calls.length,1);
});
test('removed or reincarnated target keeps old receipt as history without changing new HP',async()=>{
 for(const replace of [false,true]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];delete x.ui.world.entities['4:17'];
  if(replace){x.ui.world.entities['4:17']={...monster(),entry_generation:8,hp:120};x.choose(x.ui.world.entities['4:17'])}else x.choose(null);
  const before=copy(x.ui.world);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
  assert.equal(x.ui.operation.target.entry_generation,7);assert.match(x.node('status').textContent,/历史收据.*不归属于当前/);assert.deepEqual(copy(x.ui.world),before);
  assert.equal(x.calls.length,1);assert.equal(x.ui.preview,null);
 }
});
test('HTTP success or transport loss reads once but never serves as ACK or retries',async()=>{
 for(const success of [true,false]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));
  await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
});
test('open stream keeps the support selection for adjacent MP and result events, reads once on a gap',async()=>{
 for(const mode of ['confirmed','gap','replaced','unknown']){
  const timers=[],x=setup(state(),fn=>timers.push(fn));x.live.source={readyState:1};
  x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
  x.event({...receipt(r.body),mp_observed:true});
  assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);assert.equal(timers.length,1);
  if(mode==='confirmed')x.event(receipt(r.body,'confirmed'));
  if(mode==='replaced')x.live.generation++;
  if(mode==='unknown')x.event({...receipt(r.body,'unconfirmed'),raw_result:0});
  timers.shift()();r.resolve({});await p;
  assert.equal(x.refreshes,['gap','unknown'].includes(mode)?1:0);
  assert.equal(x.ui.busy,mode!=='confirmed');assert.equal(x.calls.length,1);
 }
});
test('snapshot HP/MP values cannot complete a partial receipt; matching authoritative receipt can',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body),mp_observed:true});assert.equal(x.refreshes,1);
 const s=state();s.last_event_id=20;s.world.player.stats[11]=75;s.world.entities['4:17'].hp=10;x.ui.sync(s);
 assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 s.last_event_id=21;s.world.skill_operation=receipt({...r.body,request_id:'other'},'confirmed');x.ui.sync(s);assert.equal(x.ui.operation.status,'pending');
 s.last_event_id=22;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
 s.world.skill_operation.damage=999;assert.equal(x.ui.operation.damage,30);r.resolve({});await p;assert.equal(x.calls.length,1);
});
test('a clean miss releases only the cast, keeps cooldown, and never refreshes or retries',async()=>{
 const x=setup();x.live.bridgeNow=()=>1100;x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 const op={...receipt(r.body,'rejected'),raw_result:0};
 for(const bad of [{mp_observed:true},{success_observed:true},{death_observed:true},{damage:2}]){
  x.event({...op,...bad});assert.equal(x.ui.operation,null);
 }
 x.event(op,{skill_cooldown_until:4600});r.resolve({});await p;
 assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.equal(x.ui.cooldown(),4);
 assert.match(x.node('status').textContent,/未生效.*冷却/);assert.equal(x.ui.select(),false);
 await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('only explicit early refusal codes or clean misses release; resisted results remain unresolved',async()=>{
 for(const code of [2,3,4,5,6,7,8]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.match(x.node('status').textContent,/服务器拒绝/);if(code===5)assert.match(x.node('status').textContent,/目标条件/)}
 for(const code of [9,14,255]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});assert.equal(x.ui.operation,null);
  const op={...receipt(r.body,'unconfirmed'),raw_result:code};x.event({...op,damage:123});assert.equal(x.ui.operation,null);x.event(op);r.resolve({});await p;
  assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);if(code===14)assert.match(x.node('status').textContent,/抵挡.*MP/);await x.ui.confirm();assert.equal(x.calls.length,1);
 }
});
test('successful damage before MP stays pending; observed values survive conflict without local projection',async()=>{
 for(const status of ['pending','conflict','unconfirmed']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
  const partial={...receipt(r.body,status),raw_result:1,success_observed:true,damage:65535};x.event(partial);r.resolve({});await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.operation.damage,65535);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.deepEqual(copy(x.ui.world),before);
  if(status==='pending'){x.event({...receipt(r.body,'confirmed'),damage:65535});assert.equal(x.ui.busy,false)}
 }
 const s=state();s.world.player.stats[11]=65;const x=setup(s);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'confirmed'),damage:0});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器伤害 0/);
});
for(const [code,status,wording] of [[2,'conflict',/结果存在差异/],[14,'unconfirmed',/结果未完整确认.*抵挡/]])test(`success followed by raw${code} retains proven damage as ${status}`,async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
 const success={...receipt(r.body),raw_result:1,success_observed:true,damage:30};x.event(success);
 assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.operation.damage,30);
 x.event({...success,raw_result:code,status});r.resolve({status:'confirmed'});await p;
 assert.equal(x.ui.operation.status,status);assert.equal(x.ui.operation.raw_result,code);assert.equal(x.ui.operation.success_observed,true);assert.equal(x.ui.operation.damage,30);
 assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.match(x.node('status').textContent,wording);assert.doesNotMatch(x.node('status').textContent,/服务器已确认|服务器伤害/);
 assert.deepEqual(copy(x.ui.world),before);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('SSE terminal wins over late pending, later terminal, and all HTTP outcomes',async()=>{
 for(const status of ['confirmed','rejected','unconfirmed','conflict'])for(const outcome of ['ok','rejected','lost']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));
  if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejected'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,!['confirmed','rejected'].includes(status));assert.equal(x.refreshes,['confirmed','rejected'].includes(status)?0:1);assert.equal(x.calls.length,1);
 }
});
test('gateway refusal only releases before SSE; retired receipt cannot return',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('<private>'),{serverRejected:true}));await p;
 assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/网关未提交/);assert.doesNotMatch(x.node('status').textContent,/private/);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.busy,true);assert.equal(y.ui.operation.status,'pending');
});
test('stream refresh retains unresolved lock and ignores old HTTP/SSE/snapshots',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);
 const s=state();s.last_event_id=11;x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:12},1);assert.equal(x.ui.operation,null);r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);
 s.last_event_id=13;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
 const stale=state();stale.last_event_id=12;stale.world.skill_operation=receipt(r.body);x.ui.sync(stale);assert.equal(x.ui.operation.status,'confirmed');
});
test('new epoch/map/owner retires old operation; prior_session is history only',async()=>{
 for(const key of ['epoch','map','actor']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],s=state();if(key==='epoch'){x.live.epoch=4;s.epoch=4}else if(key==='map')s.world.map='058';else s.world.player.entity_id=23;
  s.last_event_id=20;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:21});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.reject(Error('old'));await p;assert.equal(x.refreshes,0);
 }
 const x=setup(),s=state();x.live.epoch=4;s.epoch=4;s.world.skill_operation={...receipt({epoch:3,request_id:'prior',target:{key:'4:17',resource:208,entry_generation:7},expected:{mp:140}},'unconfirmed'),prior_session:true};x.ui.sync(s);
 assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/上次.*不确认当前/);assert.equal(x.refreshes,0);
});
test('stale event identifiers and explicit wrong epochs/streams cannot acknowledge',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const patch of [{id:5},{id:-1},{id:'6'},{epoch:2},{stream:0},{epoch:undefined}]){x.event(op,patch);assert.equal(x.ui.operation,null)}
 x.event(op);r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('offline clear retains unresolved lock; unknown recovery failure stays safe',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.ready=false;x.ui.event({type:'phase',phase:'offline',epoch:3,id:9});assert.equal(x.ui.busy,true);assert.equal(x.node('select').disabled,true);assert.equal(x.ui.preview,null);
 r.resolve({});await p;assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.live.refresh=()=>Promise.reject(Error('private'));a.reject(Error('lost'));await q;
 assert.equal(y.ui.busy,true);assert.match(y.node('status').textContent,/同步未完成/);assert.doesNotMatch(y.node('status').textContent,/private/);
});
test('old completed request cannot overwrite a later intentional cast',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),first=x.calls[0];x.event(receipt(first.body,'confirmed'));first.resolve({});await p;
 x.ui.select();const q=x.ui.confirm(),second=x.calls[1];x.event(receipt(first.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.flight.request_id,second.body.request_id);
 x.event(receipt(second.body,'rejected'));second.resolve({});await q;assert.equal(x.calls.length,2);assert.equal(x.ui.busy,false);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} fireball UI tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
