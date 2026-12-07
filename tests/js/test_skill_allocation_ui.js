'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.value='';this.textContent='';this.disabled=false;this.children=[]}replaceChildren(...nodes){this.children=nodes}set innerHTML(_){throw Error('Unsafe HTML')}}
const state=()=>({epoch:3,last_event_id:5,ready:true,metrics:[{server_tick:0,received_ms:0,rtt_ms:0}],latest:[],world:{map:'057',player:{entity_id:22,level:1,status:1,stats:Array(14).fill(0)},skills_snapshot_complete:true,skills:[{skill:1,level:1,allocated_sp:3},{skill:6,level:5,allocated_sp:70}],skill_points:90},skill_allocation_capabilities:{skills:{'1':{skill:1,max_level:4,thresholds:[3,8,16,24]},'6':{skill:6,max_level:5,thresholds:[4,13,27,46,70]}}},skill_allocation_operation:null,skill_allocation_operations:[]});
const receipt=(body,status='pending',preview={level:1,allocated_sp:4,spent:1,remaining:89})=>({kind:'allocate_skill_sp',...copy(body),status,observed:status==='confirmed'?{skill_points:preview.remaining,result:{status:0,success:[{skill:body.skill,level:preview.level,allocated_sp:preview.allocated_sp}],failure:[]}}:status==='rejected'?{skill_points:null,result:{status:1,success:[],failure:[]}}:null});
function setup(s=state()){
 const nodes=new Map(['panel','select','points','preview','confirm','cancel','status'].map(id=>['skill-allocation-'+id,new Element])),calls=[];let id=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)},createElement:()=>new Element},crypto:{randomUUID:()=>'sp-'+(++id)},performance,clearTimeout});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/skill-allocation-ui.js','utf8'),context);
 const root=vm.runInContext('window',context);let ui;
 const live=new root.LiveConnection(s=>ui.sync(s),()=>{},()=>{},e=>ui.event(e));live.epoch=3;live.generation=1;live.lastId=5;live.ready=true;
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));
 live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,skillAllocationGate:()=>shared};ui=new root.SkillAllocationUI(view);ui.sync(s);
 return {ui,live,view,root,calls,node:id=>nodes.get('skill-allocation-'+id),choose:(skill=1,points=1)=>ui.choose(skill,points),event:(op,patch={})=>ui.event({type:'skill_allocation_operation',id:++eventId,epoch:live.epoch,operation:op,...patch}),get refreshes(){return refreshes},set shared(value){shared=value}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('exports and learned-only options, no HP/MP/hero-level gates',()=>{
 assert.equal(typeof require('../../web/skill-allocation-ui.js'),'function');
 const x=setup();assert.equal(x.node('select').children.length,3);assert.equal(x.node('select').children[2].disabled,true);assert.match(x.node('select').children[2].textContent,/满级/);
 x.choose();assert.equal(x.node('confirm').disabled,false);assert.equal(x.ui.busy,true);
 delete x.ui.world.player.stats;delete x.ui.world.player.level;x.ui.paint();assert.equal(x.node('confirm').disabled,false);
});
test('normal/no-level/exact-threshold/cross-level/max-clipping previews never write authority',async()=>{
 for(const [points,target] of [[1,[1,4,1,89]],[5,[2,8,5,85]],[14,[3,17,14,76]],[30,[4,24,21,69]]]){
  const x=setup(),before=copy(x.ui.world);x.choose(1,points);
  assert.deepEqual(copy(x.ui.choice.preview),{level:target[0],allocated_sp:target[1],spent:target[2],remaining:target[3]});
  assert.deepEqual(copy(x.ui.world),before);assert.match(x.node('preview').textContent,/当前等级 1，累计投入 3 SP，可用 90 SP/);
  assert.match(x.node('preview').textContent,points===1?/等级不变/:/等级 1 →/);
  if(points===30)assert.match(x.node('preview').textContent,/实际消费 21 SP（封顶少耗 9 SP）/);
  const preview=copy(x.ui.choice.preview),p=x.ui.confirm(),r=x.calls[0];
  assert.deepEqual(r.body,{epoch:3,request_id:'sp-1',skill:1,points,expected:{level:1,allocated_sp:3,skill_points:90}});
  assert.equal(r.path,'/api/skills/allocate');assert.deepEqual(copy(x.ui.world),before);
  x.event(receipt(r.body,'confirmed',preview));r.resolve({status:'unconfirmed'});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
  assert.match(x.node('status').textContent,points===1?/分配成功，等级未变/:/升级成功/);
 }
});
test('original scan permits level0, equal/zero thresholds and noncanonical old totals',()=>{
 const cases=[
  {level:0,allocated:0,thresholds:[3,8,16,24],points:1,out:[0,1,1,89]},
  {level:1,allocated:1,thresholds:[3,8,16,24],points:1,out:[1,2,1,89]},
  {level:1,allocated:18,thresholds:[3,8,16,24],points:1,out:[3,19,1,89]},
  {level:0,allocated:0,thresholds:[0,0,3,24],points:3,out:[3,3,3,87]}
 ];
 for(const c of cases){const s=state();s.world.skills[0].level=c.level;s.world.skills[0].allocated_sp=c.allocated;s.skill_allocation_capabilities.skills[1].thresholds=c.thresholds;const x=setup(s);x.choose(1,c.points);assert.deepEqual(copy(x.ui.choice.preview),{level:c.out[0],allocated_sp:c.out[1],spent:c.out[2],remaining:c.out[3]})}
});
test('cancel and closing clear draft with zero POST; pending close cannot cancel or duplicate',async()=>{
 const x=setup();x.choose();x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);assert.equal(x.node('select').value,'');assert.equal(x.node('points').value,'');
 x.choose();const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();x.choose(1,10);await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
});
test('DOM uses strict integer input and rejects coercion, fractional/overflow/zero/negative/unlearned values',async()=>{
 for(const bad of ['', '01','1.0','1e1',' 1','1 ','+1','-1','Infinity','NaN','65536']){
  const x=setup();x.node('select').value='1';x.node('points').value=bad;x.node('points').oninput();await x.ui.confirm();assert.equal(x.calls.length,0);
 }
 for(const bad of [0,-1,1.5,65536,true,'1',null,NaN,Infinity]){const x=setup();x.choose(1,bad);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const bad of [0,32,2,true,'1',null]){const x=setup();x.choose(bad,1);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.node('select').value='1';x.node('points').value='5';x.node('select').onchange();assert.equal(x.ui.choice.points,5);assert.equal(x.node('points').max,'90');
});
test('zero SP/max/missing configuration and malformed authoritative values fail closed',async()=>{
 const edits=[s=>s.world.skill_points=0,s=>delete s.world.skill_points,s=>s.world.skill_points='90',s=>s.world.skill_points=true,s=>s.world.skill_points=65536,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=null,s=>s.world.skills.push(copy(s.world.skills[0])),s=>s.world.skills[0].level='1',s=>s.world.skills[0].level=10,s=>s.world.skills[0].allocated_sp=-1,s=>s.world.skills[0].allocated_sp=65535,s=>s.world.skills[0].extra=1,s=>s.world.skills[0].level=4,s=>s.world.player.entity_id=true,s=>delete s.skill_allocation_capabilities,s=>s.skill_allocation_capabilities.skills[1].skill=2,s=>s.skill_allocation_capabilities.skills[1].thresholds=[3,8,16],s=>s.skill_allocation_capabilities.skills[1].thresholds=[3,8,7,24],s=>s.skill_allocation_capabilities.skills[1].thresholds=[3,8,16,'24'],s=>s.skill_allocation_capabilities.skills[1].thresholds=[0,0,0,0],s=>s.skill_allocation_capabilities.skills[1].max_level=true];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.choose(6,1);assert.match(x.node('status').textContent,/满级/);
 const s=state();s.world.skills=[];assert.match(setup(s).node('status').textContent,/没有已学技能/);
});
test('shared gate required, independent busy never recurses, and missing/unknown gate result locks',async()=>{
 const x=setup();delete x.view.skillAllocationGate;x.choose();assert.equal(x.ui.choice,null);
 x.view.skillAllocationGate=()=>'';x.choose();assert.equal(x.ui.busy,true);assert.equal(x.ui.gate(),'');
 x.view.skillAllocationGate=()=>{throw Error('busy must not call shared gate')};assert.equal(x.ui.busy,true);
 for(const gate of [undefined,null,false,'正在移动']){x.view.skillAllocationGate=()=>gate;await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('complete skills/profile/balance/context changes invalidate draft without mutating snapshots',async()=>{
 for(const edit of [x=>x.ui.world.skill_points--,x=>x.ui.world.skills[0].level++,x=>x.ui.world.skills[1].allocated_sp++,x=>x.ui.capabilities.skills[1].thresholds[1]++,x=>x.ui.world.map='058',x=>x.ui.world.player.entity_id++,x=>x.live.generation++,x=>x.live.epoch++]){
  const x=setup();x.choose();const before=copy(x.ui.choice.expected);edit(x);assert.deepEqual(copy(x.ui.choice.expected),before);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);assert.match(x.node('status').textContent,/已变化/);
 }
});
test('HTTP cannot confirm; unknown refresh once, refresh failure remains blocked without retry',async()=>{
 for(const outcome of ['success','lost','refresh-failed']){const x=setup();let failures=0;if(outcome==='refresh-failed')x.live.refresh=()=>{failures++;return Promise.reject(Error('read failed'))};x.choose();const p=x.ui.confirm(),r=x.calls[0];if(outcome==='success')r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));await p;
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});x.choose();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(outcome==='refresh-failed'?failures:x.refreshes,1)}
});
test('SSE terminals win delayed success/rejection/error and latch against later events',async()=>{
 for(const status of ['confirmed','rejected','unconfirmed','conflict'])for(const outcome of ['success','rejection','lost']){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body,'pending'));x.event(receipt(r.body,status==='confirmed'?'conflict':'confirmed'));
  if(outcome==='success')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejection'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,['unconfirmed','conflict'].includes(status));assert.equal(x.refreshes,['unconfirmed','conflict'].includes(status)?1:0);
 }
});
test('pre-submission rejection unlocks, while authoritative pending survives HTTP rejection',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('stale expected'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);
 for(const reject of [true,false]){const y=setup();y.choose();const p=y.ui.confirm(),r=y.calls[0];y.event(receipt(r.body));if(reject)r.reject(Object.assign(Error('late'),{serverRejected:true}));else r.resolve({status:'confirmed'});await p;assert.equal(y.ui.operation.status,'pending');assert.equal(y.ui.busy,true);assert.equal(y.refreshes,0)}
});
test('same context snapshot matches own history before unrelated latest; receipts are detached',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],s=state();s.last_event_id=10;s.skill_allocation_operations=[receipt(r.body,'confirmed')];s.skill_allocation_operation=receipt({...r.body,request_id:'other-tab'},'pending');x.ui.sync(s);
 assert.equal(x.ui.operation.request_id,r.body.request_id);assert.equal(x.ui.operation.status,'confirmed');r.reject(Error('old promise'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,false);
 s.skill_allocation_operations[0].observed.result.success[0].allocated_sp=999;assert.equal(x.ui.operation.observed.result.success[0].allocated_sp,4);
});
test('stream replacement/clear preserves unsatisfied request, ignores late promise and unrelated receipt',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.clear();const s=state();s.skill_allocation_operation=receipt({...r.body,request_id:'other-tab'},'confirmed');x.ui.sync(s);
 assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.request.request_id,r.body.request_id);
 s.last_event_id=20;s.skill_allocation_operations=[receipt(r.body,'confirmed')];x.ui.sync(s);assert.equal(x.ui.busy,false);
});
test('prior-session display is read-only and cannot complete new request',async()=>{
 const old=receipt({epoch:2,request_id:'old',skill:1,points:1,expected:{level:1,allocated_sp:3,skill_points:90}},'unconfirmed');old.prior_session=true;const s=state();s.skill_allocation_operation=old;const x=setup(s);
 assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/上次操作记录/);old.expected.level=8;assert.equal(x.ui.previousOperation.expected.level,1);
 x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'confirmed'),prior_session:true});assert.equal(x.ui.operation,null);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
});
test('old epoch/stream/id, unready delivery and mutated actor/map cannot apply receipt',async()=>{
 for(const edit of [x=>x.ui.world.map='058',x=>x.ui.world.player.entity_id++,x=>x.live.epoch++,x=>x.live.generation++]){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];edit(x);x.event(receipt(r.body,'confirmed'));r.reject(Error('late'));await p;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0)}
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const epoch of [2,4])x.event(op,{epoch});x.event(op,{id:5});x.event(op,{id:'9'});x.ui.event({type:'skill_allocation_operation',epoch:3,id:10,operation:op},0);
 x.live.ready=false;x.event(op);x.live.ready=true;assert.equal(x.ui.operation,null);
 x.event(receipt(r.body),{id:20});x.event(op,{id:20});assert.equal(x.ui.operation.status,'pending');x.event(op,{id:21});r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');
});
test('malformed/mismatched receipts cannot hijack pending request; known item rejection valid',async()=>{
 const edits=[o=>o.skill=2,o=>o.points=2,o=>o.request_id='other',o=>o.kind='other',o=>o.status=['confirmed'],o=>o.epoch=4,o=>o.extra=1,o=>o.expected.level++,o=>o.expected.skill_points=true,o=>o.observed.skill_points=90,o=>o.observed.result.status=true,o=>o.observed.result.success[0].skill=2,o=>o.observed.result.success[0].level='1',o=>o.observed.result.success[0].level=3,o=>o.observed.result.success[0].extra=1,o=>o.observed.result.success.push(copy(o.observed.result.success[0])),o=>o.observed.result.failure=[{skill:1,reason:2}]];
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const o=receipt(r.body,'confirmed');edit(o);x.event(o);assert.equal(x.ui.operation,null)}
 const rejected=receipt(r.body,'rejected');rejected.observed.result={status:0,success:[],failure:[{skill:1,reason:2}]};x.event(rejected);r.resolve({});await p;assert.equal(x.ui.operation.status,'rejected');assert.equal(x.ui.busy,false);
});
test('duplicate/malformed history cannot complete request; stale snapshot cannot roll back',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],s=state();s.skill_allocation_operations=[receipt(r.body,'confirmed'),receipt(r.body,'confirmed')];x.ui.sync(s);assert.equal(x.ui.operation,null);
 s.last_event_id=20;s.skill_allocation_operations=[receipt(r.body,'confirmed')];x.ui.sync(s);assert.equal(x.ui.operation.status,'confirmed');
 const old=state();old.last_event_id=19;old.world.skill_points=1;x.ui.sync(old);assert.equal(x.ui.world.skill_points,90);r.resolve({});await p;
});
test('late read failure and old phase cannot overwrite a newer snapshot',async()=>{
 const x=setup();let failRead;x.live.refresh=()=>new Promise((_,reject)=>failRead=reject);x.choose();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await new Promise(resolve=>setImmediate(resolve));
 const s=state();s.last_event_id=20;s.skill_allocation_operation=receipt(r.body);x.ui.sync(s);x.ui.event({type:'phase',phase:'offline',epoch:3,id:19});assert.ok(x.ui.world);failRead(Error('old read'));await p;assert.equal(x.ui.unknown,false);assert.doesNotMatch(x.node('status').textContent,/同步未完成/);
});
test('real LiveConnection refresh closes old stream and never POSTs again',async()=>{
 const x=setup();let opened=0;x.live.openEvents=()=>opened++;x.live.refresh=x.root.LiveConnection.prototype.refresh;x.choose();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('connection lost'));await p;
 assert.equal(opened,1);assert.equal(x.live.generation,2);assert.equal(x.ui.world,null);assert.equal(x.ui.busy,true);
 const s=state();s.skill_allocation_operation=receipt(r.body,'unconfirmed');await x.live.sync(s,2);x.choose();await x.ui.confirm();assert.equal(opened,1);assert.equal(x.calls.length,1);assert.equal(x.ui.operation.status,'unconfirmed');
});

test('new map or actor snapshot isolates earlier request IDs and late HTTP',async()=>{
 for(const kind of ['map','actor']){
  const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],s=state();
  if(kind==='map')s.world.map='058';else s.world.player.entity_id=23;
  s.last_event_id=20;s.skill_allocation_operation=receipt(r.body,'confirmed');x.ui.sync(s);
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);
  x.event(receipt(r.body,'confirmed'),{id:21});assert.equal(x.ui.operation,null);
  r.reject(Error('old context'));await p;assert.equal(x.refreshes,0);
 }
});

(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(tests.length+' SkillAllocationUI groups passed; synthetic DOM/authority, no live allocation.')})().catch(error=>{console.error(error);process.exitCode=1});
