'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const effectState=()=>({epoch:3,kind:3,entity:22,complete:true,effects:[],known_absent:[]});
const state=()=>({epoch:3,last_event_id:5,ready:true,metrics:[{server_tick:0,received_ms:0,rtt_ms:0}],latest:[],evasion_capability:{skill:1,level:1,target:'self',mp_cost:7,cooldown_ms:5000},world:{map:'057',player:{entity_id:22,hp:20,max_hp:30,status:0,stats:[0,0,0,0,0,0,0,0,0,0,20,15,30,40]},skills_snapshot_complete:true,skills:[{skill:1,level:1,allocated_sp:4}],skill_operation:null,skill_effects:effectState()}});
const receipt=(body,status='pending')=>({kind:'self_evasion',request_id:body.request_id,skill:1,level:1,target:'self',epoch:body.epoch,started_ms:1234.5,status,expected:{mp:body.expected.mp,cost:7,effect:1},mp_observed:status==='confirmed',success_observed:status==='confirmed',effect_observed:status==='confirmed',...(status==='confirmed'?{raw_result:1}:{})});
function setup(s=state()){
 const nodes=new Map(['select','cast','cancel','status'].map(k=>['self-evasion-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'evasion-'+(++count)},performance,clearTimeout});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);vm.runInContext(fs.readFileSync(__dirname+'/../../web/self-evasion-ui.js','utf8'),context);
 const root=vm.runInContext('window',context);let ui;
 const live=new root.LiveConnection(s=>ui.sync(s),()=>{},()=>{},e=>ui.event(e));Object.assign(live,{epoch:3,generation:1,lastId:5,ready:true});
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,selfEvasionGate:()=>shared};ui=new root.SelfEvasionUI(view);ui.sync(s);
 return {ui,live,view,root,calls,node:id=>nodes.get('self-evasion-'+id),event:(op,patch={})=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch}),effect:(s,patch={})=>ui.event({type:'skill_effects',epoch:live.epoch,id:++eventId,state:s,delta:null,...patch}),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('normal controls select self, show detached 7 MP preview and cancel with zero POST',async()=>{
 assert.equal(typeof require('../../web/self-evasion-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 x.node('select').onclick();assert.equal(x.ui.busy,true);assert.equal(x.node('cast').disabled,false);assert.match(x.node('status').textContent,/自己.*7 MP.*15 → 8/);
 x.node('cancel').onclick();await x.node('cast').onclick();assert.equal(x.ui.busy,false);assert.equal(x.calls.length,0);assert.match(x.node('status').textContent,/未发送/);assert.deepEqual(copy(x.ui.world),before);
});
test('cast sends strict body exactly once; pending is not cancellable and MP stays authoritative',async()=>{
 const x=setup(),before=copy(x.ui.world);x.ui.select();const p=x.ui.cast(),r=x.calls[0];await x.ui.cast();x.ui.cancel();assert.equal(x.ui.select(),false);
 assert.equal(r.path,'/api/skill/self-evasion');assert.deepEqual(r.body,{epoch:3,request_id:'evasion-1',expected:{skill:1,level:1,mp:15}});assert.equal(x.calls.length,1);
 x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/MP、施放回复与效果开始均已观察/);assert.deepEqual(copy(x.ui.world),before);
});
test('shared gate fails closed; busy reads only local preview or flight without recursion',async()=>{
 const x=setup();delete x.view.selfEvasionGate;assert.equal(x.ui.select(),false);x.view.selfEvasionGate=()=>'';x.ui.select();
 x.view.selfEvasionGate=()=>{throw Error('busy must not consult shared gate')};assert.equal(x.ui.busy,true);
 for(const value of [undefined,null,false,'正在移动','正在战斗','等待资产结果']){x.view.selfEvasionGate=()=>value;await x.ui.cast();assert.equal(x.calls.length,0);assert.equal(x.node('cast').disabled,true)}
});
test('missing capabilities, wrong level, incomplete state, dead actor and MP bounds disable casting',async()=>{
 const edits=[s=>s.evasion_capability=null,s=>s.evasion_capability.extra=1,s=>s.evasion_capability.mp_cost=6,s=>s.evasion_capability.cooldown_ms=4000,s=>s.evasion_capability.level=2,s=>s.evasion_capability.target='other',s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills[0].level=0,s=>s.world.skills[0].level=2,s=>s.world.skills.push(copy(s.world.skills[0])),s=>s.world.player.entity_id=true,s=>s.world.player.entity_id=1024,s=>s.world.player.status=1,s=>s.world.player.hp=0,s=>s.world.player.max_hp=20,s=>s.world.player.stats[10]=0,s=>s.world.player.stats[11]=6,s=>s.world.player.stats[11]=41,s=>s.world.player.stats[11]='15',s=>s.world.player.stats[13]=65536,s=>s.world.player.stats.pop(),s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,0)}
 const x=setup();x.live.ready=false;assert.equal(x.ui.select(),false);
});
test('preview MP, learned level, epoch, stream, map and actor changes cannot send stale intent',async()=>{
 const edits=[x=>x.ui.world.player.stats[11]--,x=>x.ui.world.skills[0].level++,x=>x.ui.world.skills_snapshot_complete=false,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.ui.capability=null,x=>x.live.epoch++,x=>x.live.generation++];
 for(const edit of edits){const x=setup();x.ui.select();edit(x);await x.ui.cast();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.match(x.node('status').textContent,/已变化/)}
});
test('SSE terminal latches before late HTTP success, rejection or loss and later pending',async()=>{
 for(const status of ['confirmed','conflict','unconfirmed'])for(const outcome of ['ok','rejected','lost']){
  const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,status==='confirmed'?'conflict':'confirmed'));
  if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejected'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.refreshes,status==='confirmed'?0:1);assert.doesNotMatch(x.node('status').textContent,/网关未提交/);
 }
});
test('HTTP alone cannot confirm; apparent success or transport loss refreshes exactly once',async()=>{
 for(const success of [true,false]){const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));await p;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
});
test('pre-submit gateway rejection permits a fresh selection; pending authority beats late rejection',async()=>{
 const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0];r.reject(Object.assign(Error('<unsafe>'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/网关未提交/);assert.doesNotMatch(x.node('status').textContent,/unsafe/);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.select(),true);
 const y=setup();y.ui.select();const q=y.ui.cast(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.busy,true);assert.equal(y.ui.operation.status,'pending');assert.equal(y.refreshes,0);
});
test('unprofiled refusal raw codes remain unconfirmed and cannot imply safe retry or refund',async()=>{
 for(const raw_result of [0,2,4,6,255]){const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0];x.event({...receipt(r.body,'unconfirmed'),raw_result});r.resolve({});await p;
  assert.equal(x.ui.busy,true);assert.equal(x.ui.select(),false);assert.equal(x.refreshes,1);assert.match(x.node('status').textContent,/未确认/);assert.doesNotMatch(x.node('status').textContent,/已确认回避术|退还/);
 }
});
test('receipt validates intent and all three success observations, without accepting another kind',async()=>{
 const edits=[o=>o.kind='self_heal',o=>o.request_id='other',o=>o.skill=6,o=>o.level=2,o=>o.target='other',o=>o.epoch=4,o=>o.extra=1,o=>o.status=['confirmed'],o=>o.status='rejected',o=>o.expected.mp++,o=>o.expected.cost=6,o=>o.expected.effect=2,o=>o.expected.extra=1,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.effect_observed=false,o=>o.raw_result=2,o=>delete o.raw_result,o=>o.prior_session=true];
 const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('started_ms accepts server monotonic fractions and rejects malformed time without using it as a timer',async()=>{
 const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0];
 for(const value of [-1,NaN,Infinity,'1234',true,null]){x.event({...receipt(r.body,'confirmed'),started_ms:value});assert.equal(x.ui.operation,null)}
 x.event({...receipt(r.body,'confirmed'),started_ms:1234.567});r.resolve({});await p;assert.equal(x.ui.operation.started_ms,1234.567);assert.equal(x.ui.busy,false);
});
test('effects start and end come from state independently of cast receipts and never from elapsed time',async()=>{
 const x=setup(),s=effectState();s.effects=[{skill:1,effect:1}];s.complete=false;x.effect(s);s.effects=[];
 assert.match(x.node('status').textContent,/效果生效中.*剩余时间未知/);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,0);
 for(let i=0;i<100;i++)x.ui.paint();assert.match(x.node('status').textContent,/效果生效中/);
 const ended=effectState();ended.complete=false;ended.known_absent=[1];x.effect(ended);assert.match(x.node('status').textContent,/未生效或已结束/);
 x.effect({...effectState(),complete:false});assert.match(x.node('status').textContent,/效果状态尚未完整同步/);
 x.effect({...effectState(),complete:false,effects:[{skill:2,effect:1}]});assert.match(x.node('status').textContent,/未生效或已结束/);
 assert.equal(x.calls.length,0);assert.doesNotMatch(x.node('status').textContent,/治愈/);
});
test('wrong-owner effects are ignored; malformed current effect state cannot claim active or ended',async()=>{
 const x=setup(),active={...effectState(),effects:[{skill:1,effect:1}]};x.effect(active);
 for(const s of [{...effectState(),epoch:2},{...effectState(),kind:4},{...effectState(),entity:23}])x.effect(s);
 assert.match(x.node('status').textContent,/效果生效中/);
 for(const s of [{...active,complete:1},{...active,effects:[{skill:1,effect:true}]},{...active,known_absent:[1]},{...active,effects:[{skill:1,effect:1},{skill:2,effect:1}]},{...active,extra:1},null]){x.effect(s);assert.match(x.node('status').textContent,/效果状态尚未完整同步/)}
 x.effect(active);x.ui.clear();assert.doesNotMatch(x.node('status').textContent,/效果生效中/);
});
test('effect state never acknowledges a pending cast; confirmed receipt never invents active effect',async()=>{
 const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0];x.effect({...effectState(),effects:[{skill:1,effect:1}]});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.effect(effectState());x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.match(x.node('status').textContent,/已确认回避术/);assert.match(x.node('status').textContent,/未生效或已结束/);assert.doesNotMatch(x.node('status').textContent,/效果生效中/);
});
test('same-epoch snapshot resolves only matching request; stale snapshot cannot overwrite terminal',async()=>{
 const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0],s=state();s.last_event_id=20;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);s.world.skill_operation.expected.mp=99;
 assert.equal(x.ui.operation.expected.mp,15);const old=state();old.last_event_id=19;old.world.skill_operation=receipt(r.body);x.ui.sync(old);assert.equal(x.ui.operation.status,'confirmed');
 r.reject(Error('late'));await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
});
test('same-epoch reconnect and empty snapshots preserve in-flight lock but isolate old HTTP',async()=>{
 const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0];x.live.generation++;x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);
 const s=state();s.last_event_id=11;s.world.skill_operation=receipt({...r.body,request_id:'other'},'confirmed');x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.select(),false);
 r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);s.last_event_id=12;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
});
test('new epoch, map or actor retires the previous request and ignores its delayed result',async()=>{
 for(const kind of ['epoch','map','actor']){const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0],s=state();
  if(kind==='epoch'){x.live.epoch=4;s.epoch=4}else if(kind==='map')s.world.map='058';else s.world.player.entity_id=23;
  s.last_event_id=20;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:21});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.reject(Error('old context'));await p;assert.equal(x.refreshes,0);
 }
});
test('prior-session terminal is history only and cannot complete or repeat a new cast',async()=>{
 const s=state(),old=receipt({epoch:2,request_id:'history',expected:{mp:15}},'confirmed');old.prior_session=true;s.world.skill_operation=old;const x=setup(s);
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.equal(x.calls.length,0);assert.match(x.node('status').textContent,/上次回避术记录.*不确认当前施放/);
 x.ui.select();const p=x.ui.cast(),r=x.calls[0];x.event({...receipt(r.body,'confirmed'),prior_session:true});assert.equal(x.ui.operation,null);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('old IDs, stream, epoch and unready events cannot alter live receipts or effects',async()=>{
 const x=setup();x.ui.select();const p=x.ui.cast(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const patch of [{epoch:2},{epoch:4},{stream:0},{id:5},{id:'7'}])x.event(op,patch);
 x.ui.event({type:'skill_operation',epoch:3,id:10,operation:op},0);x.live.ready=false;x.event(op);x.live.ready=true;assert.equal(x.ui.operation,null);
 x.event(receipt(r.body),{id:20});x.ui.event({type:'phase',phase:'offline',epoch:3,id:19});assert.ok(x.ui.world);x.event(op,{id:20});assert.equal(x.ui.operation.status,'pending');x.event(op,{id:21});r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');
});
test('older successful request cannot replace the next request even after its HTTP completes',async()=>{
 const x=setup();x.ui.select();let p=x.ui.cast(),a=x.calls[0];x.event(receipt(a.body,'confirmed'));a.resolve({});await p;x.ui.select();p=x.ui.cast();const b=x.calls[1];x.event(receipt(b.body));b.resolve({});await p;
 x.event(receipt(a.body,'confirmed'));assert.equal(x.ui.operation.request_id,b.body.request_id);assert.equal(x.ui.busy,true);x.event(receipt(b.body,'confirmed'));assert.equal(x.ui.busy,false);
});
test('refresh failure keeps flight locked and stale read failure cannot overwrite newer receipt',async()=>{
 for(const terminal of [false,true]){const x=setup();let rejectRead;x.live.refresh=()=>new Promise((_,reject)=>rejectRead=reject);x.ui.select();const p=x.ui.cast(),r=x.calls[0];r.reject(Error('lost'));await new Promise(resolve=>setImmediate(resolve));
  if(terminal){const s=state();s.last_event_id=20;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s)}rejectRead(Error('read failed'));await p;
  assert.equal(x.ui.busy,!terminal);assert.equal(x.calls.length,1);if(terminal)assert.doesNotMatch(x.node('status').textContent,/同步未完成/);else assert.match(x.node('status').textContent,/同步未完成/);
 }
});
test('real LiveConnection refresh replaces stream once and keeps unknown operation locked',async()=>{
 const x=setup();let opened=0;x.live.openEvents=()=>opened++;x.live.refresh=x.root.LiveConnection.prototype.refresh;x.ui.select();const p=x.ui.cast(),r=x.calls[0];r.reject(Error('lost'));await p;
 assert.equal(opened,1);assert.equal(x.live.generation,2);assert.equal(x.ui.world,null);assert.equal(x.ui.busy,true);
 const s=state();s.world.skill_operation=receipt(r.body,'unconfirmed');await x.live.sync(s,2);assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,1);assert.equal(opened,1);assert.equal(x.ui.operation.status,'unconfirmed');
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(tests.length+' SelfEvasionUI groups passed; synthetic DOM/authority, no live cast.')})().catch(error=>{console.error(error);process.exitCode=1});
