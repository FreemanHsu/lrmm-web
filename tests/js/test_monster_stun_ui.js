'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const stats=(hp=50,mp=140)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,60,200];
const monster=()=>({kind:4,id:17,key:'4:17',resource:208,entry_generation:7,name:'怪物 <img onerror=x>',hp:40,max_hp:120,status:0,cell:[101,100],target:[101,100],received_ms:1234.5678});
const state=()=>({epoch:3,last_event_id:5,monster_stun_capability:{skill:4,level:6,target:'monster',mp_cost:90,max_distance:8,cooldown_ms:6500,duration_ms:5500},world:{map:'057',player:{entity_id:22,hp:50,max_hp:60,status:0,stats:stats()},skills_snapshot_complete:true,skills:[{skill:4,level:6}],entities:{'4:17':monster()},combat:{target:null},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'monster_stun',epoch:body.epoch,request_id:body.request_id,skill:4,level:6,target:copy(body.target),expected:{mp:body.expected.mp,cost:90},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:false,started_ms:123.5,...(status==='confirmed'?{raw_result:1}:status==='rejected'?{raw_result:4}:{})});
function setup(s=state()){
 const nodes=new Map(['target','select','confirm','cancel','preview','status','state'].map(k=>['monster-stun-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='',chosen=s.world?.entities?.['4:17'];
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'monster-stun-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/monster-stun-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([[0,{slot:0,generation:0,cell:[100,100],target:[100,100],position_valid:true}]])};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,monsterStunGate:()=>shared,getTarget:()=>chosen},ui=new context.window.MonsterStunUI(view);ui.sync(s);
 return {ui,live,view,calls,node:id=>nodes.get('monster-stun-'+id),choose:p=>{chosen=p;ui.paint()},event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
require('./owner_cast_bounds')(test,setup,state);
test('normal selection displays name, current HP and cost safely; cancel sends zero POST',async()=>{
 assert.equal(typeof require('../../web/monster-stun-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 x.node('select').onclick();assert.match(x.node('target').textContent,/怪物 <img onerror=x>.*40\/120/);assert.match(x.node('preview').textContent,/90 MP/);
 x.node('cancel').onclick();await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
 x.choose(null);assert.equal(x.ui.select(),false);assert.equal(x.node('confirm').disabled,true);
});
test('one exact POST per confirmation, no automatic movement or local HP/MP changes',async()=>{
 const x=setup(),before=copy(x.ui.world);x.node('select').onclick();const p=x.node('confirm').onclick(),r=x.calls[0];
 await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.select(),false);assert.equal(x.calls.length,1);
 assert.equal(r.path,'/api/skill/monster-stun');assert.deepEqual(r.body,{epoch:3,request_id:'monster-stun-1',expected:{skill:4,level:6,mp:140},target:{key:'4:17',resource:208,entry_generation:7}});
 x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器已确认昏迷术/);assert.deepEqual(copy(x.ui.world),before);
});
test('missing or mismatched fixed capability, skills and owner stats fail closed',async()=>{
 const edits=[s=>delete s.monster_stun_capability,s=>s.monster_stun_capability.extra=1,s=>s.monster_stun_capability.skill=6,s=>s.monster_stun_capability.level=4,s=>s.monster_stun_capability.target='self',s=>s.monster_stun_capability.mp_cost=89,s=>s.monster_stun_capability.max_distance=9,s=>s.monster_stun_capability.cooldown_ms=4000,s=>s.monster_stun_capability.duration_ms=5000,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills[0].level=4,s=>s.world.skills.push({skill:4,level:6}),s=>s.world.player.stats[11]=89,s=>s.world.player.stats[11]=201,s=>s.world.player.stats[0]=-1,s=>s.world.player.stats.pop(),s=>s.world.player.hp=49,s=>s.world.player.status=1,s=>s.world.player.stats[10]=0,s=>s.world.player.entity_id=8192,s=>s.world.map=''];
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
 const x=setup();delete x.view.monsterStunGate;assert.equal(x.ui.select(),false);x.view.monsterStunGate=()=>'';x.ui.select();x.view.monsterStunGate=()=>{throw Error('recursive busy')};assert.equal(x.ui.busy,true);
 for(const value of [undefined,null,false,'移动中','等待资产结果']){x.view.monsterStunGate=()=>value;await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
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
 const edits=[o=>o.kind='pet_heal',o=>o.request_id='other',o=>o.epoch++,o=>o.skill=6,o=>o.level=4,o=>o.target.key='4:18',o=>o.target.entry_generation++,o=>o.target.resource++,o=>o.target.owner=22,o=>o.target='self',o=>o.expected.mp=139,o=>o.expected.cost=89,o=>o.expected.hp=20,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.death_observed=1,o=>o.raw_result=2,o=>delete o.raw_result,o=>o.damage=0,o=>o.damage=30,o=>o.value=0,o=>o.extra=1,o=>o.prior_session=true,o=>o.started_ms=Infinity];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('target death before success is accepted without requiring live target or HP proof',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],m=x.ui.world.entities['4:17'];
 m.hp=0;m.status=1;x.ui.world.player.stats[11]=50;x.ui.event({type:'entity_state',key:m.key,status:1,epoch:3,id:6});x.choose(null);
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.event({...receipt(r.body,'confirmed'),death_observed:true},{id:7});const after=copy(x.ui.world);
 x.event({...receipt(r.body,'confirmed'),death_observed:true},{id:8});r.resolve({status:'unconfirmed'});await p;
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
test('snapshot HP/MP values cannot complete a partial receipt; matching authoritative receipt can',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body),mp_observed:true});assert.equal(x.refreshes,1);
 const s=state();s.last_event_id=20;s.world.player.stats[11]=50;s.world.entities['4:17'].hp=10;x.ui.sync(s);
 assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 s.last_event_id=21;s.world.skill_operation=receipt({...r.body,request_id:'other'},'confirmed');x.ui.sync(s);assert.equal(x.ui.operation.status,'pending');
 s.last_event_id=22;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
 s.world.skill_operation.target.resource=999;assert.equal(x.ui.operation.target.resource,208);r.resolve({});await p;assert.equal(x.calls.length,1);
});
test('only explicit early refusal codes release; random and resisted results remain unresolved',async()=>{
 for(const code of [2,3,4,5,6,7,8]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.match(x.node('status').textContent,/服务器拒绝/);if(code===5)assert.match(x.node('status').textContent,/目标条件/)}
 for(const code of [0,9,14,255]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});assert.equal(x.ui.operation,null);
  const op={...receipt(r.body,'unconfirmed'),raw_result:code};x.event({...op,damage:123});assert.equal(x.ui.operation,null);x.event(op);r.resolve({});await p;
  assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);if(code===0)assert.match(x.node('status').textContent,/未生效.*冷却/);if(code===14)assert.match(x.node('status').textContent,/抵挡.*MP/);await x.ui.confirm();assert.equal(x.calls.length,1);
 }
});
test('success before MP stays unresolved; natural MP growth does not confirm or clear state',async()=>{
 for(const status of ['pending','conflict','unconfirmed']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
  const partial={...receipt(r.body,status),raw_result:1,success_observed:true};x.event(partial);r.resolve({});await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.deepEqual(copy(x.ui.world),before);
  x.ui.world.player.stats[11]=150;x.ui.paint();assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.mp_observed,false);
  if(status==='pending'){x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false)}
 }
 const s=state();s.world.player.stats[11]=90;const x=setup(s);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
for(const [code,status,wording] of [[2,'conflict',/结果存在差异/],[14,'unconfirmed',/结果未完整确认.*抵挡/]])test(`success followed by raw${code} retains observations as ${status}`,async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
 const success={...receipt(r.body),raw_result:1,success_observed:true};x.event(success);
 assert.equal(x.ui.operation.status,'pending');
 x.event({...success,raw_result:code,status});r.resolve({status:'confirmed'});await p;
 assert.equal(x.ui.operation.status,status);assert.equal(x.ui.operation.raw_result,code);assert.equal(x.ui.operation.success_observed,true);
 assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.match(x.node('status').textContent,wording);assert.doesNotMatch(x.node('status').textContent,/服务器已确认|伤害/);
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
const observed=(m,active=[],ended=[],sequence=6)=>({epoch:3,target:{key:m.key,resource:m.resource,entry_generation:m.entry_generation},complete:false,active_skills:active,ended_skills:ended,sequence});
test('missing, empty, invalid, wrong epoch or old incarnation observations stay unknown',()=>{
 const edits=[()=>{},m=>m.skill_observations=observed(m),m=>m.skill_observations={...observed(m,[4]),complete:true},m=>m.skill_observations={...observed(m,[4]),epoch:2},m=>m.skill_observations={...observed(m,[4]),sequence:-1},m=>m.skill_observations={...observed(m,[4]),extra:true},m=>m.skill_observations=observed({...m,entry_generation:6},[4]),m=>m.skill_observations=observed({...m,resource:209},[4]),m=>m.skill_observations=observed({...m,key:'4:18'},[4]),m=>m.skill_observations=observed(m,[4],[4]),m=>m.skill_observations=observed(m,[4,4]),m=>m.skill_observations=observed(m,[11])];
 for(const edit of edits){const s=state();edit(s.world.entities['4:17']);const x=setup(s);assert.match(x.node('state').textContent,/状态未知/);assert.doesNotMatch(x.node('state').textContent,/无状态|已观察昏迷活动|已观察昏迷结束/);assert.equal(x.ui.select(),true,'unknown status does not claim an empty slot or prohibit normal selection')}
});
test('trusted observation starts independently of receipt and ends only after projected server end',async()=>{
 const x=setup(),m=x.ui.world.entities['4:17'];x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 m.skill_observations=observed(m,[4]);x.event({...receipt(r.body),success_observed:true,raw_result:1});
 assert.match(x.node('state').textContent,/已观察昏迷活动.*等待服务器结束.*其他效果状态未知/);assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.ui.select(),false);assert.match(x.node('status').textContent,/等待服务器结束后再选择/);
 const before=copy(x.ui.world);for(let i=0;i<10;i++)x.ui.paint();assert.deepEqual(copy(x.ui.world),before);assert.match(x.node('state').textContent,/已观察昏迷活动/);assert.match(x.node('status').textContent,/配置持续 5.5 秒.*实际结束以服务器回复/);
 m.skill_observations=observed(m,[],[4],8);x.ui.event({type:'entity',epoch:3,id:8});assert.match(x.node('state').textContent,/已观察昏迷结束.*其他效果状态未知/);assert.equal(x.ui.select(),true);x.ui.cancel();
 const ended=x.node('state').textContent;x.ui.event({type:'entity',epoch:3,id:8});x.ui.paint();assert.equal(x.node('state').textContent,ended);assert.equal(x.calls.length,1);
});
test('confirmed receipt never fabricates observation, timer, HP damage or movement stop',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
 assert.match(x.node('state').textContent,/状态未知/);assert.doesNotMatch(x.node('status').textContent,/伤害|已观察昏迷结束/);assert.deepEqual(copy(x.ui.world),before);
});
test('same-session snapshot retains observations; new generation or new epoch cannot inherit them',()=>{
 const s=state(),m=s.world.entities['4:17'];m.skill_observations=observed(m,[4]);const x=setup(s);assert.match(x.node('state').textContent,/已观察昏迷活动/);
 const refresh=copy(s);refresh.last_event_id=8;x.ui.sync(refresh);assert.match(x.node('state').textContent,/已观察昏迷活动/);assert.equal(x.calls.length,0);
 const replacement=copy(refresh);replacement.last_event_id=9;replacement.world.entities['4:17'].entry_generation++;x.ui.sync(replacement);x.choose(replacement.world.entities['4:17']);assert.match(x.node('state').textContent,/状态未知/);assert.equal(x.ui.select(),true);x.ui.cancel();
 x.live.epoch=4;const reconnect=copy(s);reconnect.epoch=4;reconnect.last_event_id=10;x.ui.sync(reconnect);x.choose(reconnect.world.entities['4:17']);assert.match(x.node('state').textContent,/状态未知/);
});
test('death and removal stop active display without erasing receipts or acknowledging unresolved cast',async()=>{
 const x=setup(),m=x.ui.world.entities['4:17'];x.ui.select();const p=x.ui.confirm(),r=x.calls[0];m.skill_observations=observed(m,[4]);m.hp=0;m.status=1;x.ui.paint();
 assert.match(x.node('state').textContent,/已死亡.*不代表当前活动效果/);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.event({...receipt(r.body,'confirmed'),death_observed:true});r.resolve({});await p;assert.match(x.node('status').textContent,/已观察所选怪物死亡/);
 delete x.ui.world.entities[m.key];x.choose(null);assert.match(x.node('state').textContent,/状态未知/);assert.match(x.node('status').textContent,/历史收据/);
});
test('natural MP growth invalidates preview without sending and allows fresh authoritative MP',async()=>{
 const x=setup();x.ui.select();x.ui.world.player.stats[11]=141;await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);
 assert.equal(x.ui.select(),true);const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected.mp,141);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.world.player.stats[11],141);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} monster stun UI tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
