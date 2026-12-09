'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.hidden=false;this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const candidate=()=>({epoch:3,npc_key:'5:7',expected_resource:267,revision:6,skill:1,expected:{gold:12000,skill_points:5,skills:[{skill:6,level:0,allocated_sp:0}]},cost:{gold:3000,skill_points:0}});
const dialog=()=>({npc:7,resource:267,revision:6,options:[{id:201,text:'是'},{id:202,text:'否'}]});
const state=()=>({epoch:3,last_event_id:5,ready:true,metrics:[{server_tick:0,received_ms:0,rtt_ms:0}],latest:[],world:{map:'057',player:{entity_id:22,gold:12000},skills_snapshot_complete:true,skills:copy(candidate().expected.skills),skill_points:5,entities:{'5:7':{key:'5:7',kind:5,id:7,resource:267}}},npc_session:{dialog:dialog()},skill_learning:{candidate:candidate(),operation:null}});
const receipt=(body,status='pending',fee={gold:3000,skill_points:0})=>{const {expected_resource,...rest}=copy(body);return {kind:'learn_skill',...rest,status,observed:status==='pending'?null:{gold:body.expected.gold-fee.gold,skill_points:body.expected.skill_points-fee.skill_points,skill:{skill:body.skill,level:0,allocated_sp:fee.skill_points}}}};
function setup(s=state()){
 const nodes=new Map(['preview','details','confirm','cancel','status'].map(k=>['skill-learning-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'learn-'+(++count)},performance,clearTimeout});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);vm.runInContext(fs.readFileSync(__dirname+'/../../web/skill-learning-ui.js','utf8'),context);
 const root=vm.runInContext('window',context);let ui;
 const live=new root.LiveConnection(s=>ui.sync(s),()=>{},()=>{},e=>ui.event(e));Object.assign(live,{epoch:3,generation:1,lastId:5,ready:true});
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,skillLearningGate:()=>shared};ui=new root.SkillLearningUI(view);ui.sync(s);
 return {ui,live,view,root,calls,node:id=>nodes.get('skill-learning-'+id),preview:()=>ui.preview(dialog()),event:(op,patch={},c=null)=>ui.event({type:'skill_learning',epoch:live.epoch,id:++eventId,state:{candidate:c,operation:op},...patch}),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
for(const [skill,name,pre,level] of [[9,'虚弱术',1,7],[9,'虚弱术',3,5],[10,'束缚术',3,5],[10,'束缚术',27,3]])test('advanced'+skill+' prerequisite'+pre+' uses256 paid202 with full prerequisite, cancel zero writes and old267 isolation',async()=>{
 const s=state(),c=s.skill_learning.candidate;c.skill=skill;c.expected_resource=256;c.cost.gold=70000;c.expected.gold=s.world.player.gold=200000;
 c.expected.skills=[{skill:pre,level,allocated_sp:0}];s.world.skills=copy(c.expected.skills);s.world.entities['5:7'].resource=256;
 s.npc_session.dialog={npc:7,resource:256,revision:6,options:[{id:202,text:'是'},{id:203,text:'否'}]};
 const x=setup(s),d=s.npc_session.dialog;assert.equal(x.ui.preview(dialog()),false);assert.equal(x.ui.preview(d),true);
 assert.match(x.node('details').textContent,new RegExp(name+'.*70000 GP'));x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
 assert.equal(x.ui.preview(d),true);const pending=x.ui.confirm();assert.equal(x.calls.length,1);const q=x.calls[0];
 assert.equal(q.body.skill,skill);assert.equal(q.body.expected_resource,256);assert.equal(Object.hasOwn(q.body,'choice'),false);
 const before=copy(x.ui.world);x.event(receipt(q.body,'confirmed',{gold:70000,skill_points:0}));q.resolve({});await pending;
 assert.equal(x.ui.operation.status,'confirmed');assert.deepEqual(copy(x.ui.world),before);
 for(const mutate of [z=>z.world.entities['5:7'].resource=267,z=>z.npc_session.dialog.options=[{id:201}],z=>{z.skill_learning.candidate.expected.skills[0].level=level-1;z.world.skills=copy(z.skill_learning.candidate.expected.skills)}]){
  const bad=copy(s);mutate(bad);assert.equal(setup(bad).ui.preview(bad.npc_session.dialog),false);
 }
});
test('normal menu opens detached cost preview; zero-SP cost and cancellation do not write authority',async()=>{
 assert.equal(typeof require('../../web/skill-learning-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 assert.equal(x.ui.canPreview(dialog()),true);assert.equal(x.preview(),true);assert.equal(x.node('confirm').disabled,false);assert.equal(x.ui.busy,true);
 assert.match(x.node('details').textContent,/回避术.*3000 GP、0 SP.*12000 → 9000 GP.*5 → 5 SP.*0 级/);
 assert.deepEqual(copy(x.ui.world),before);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('preview').hidden,true);assert.equal(x.ui.busy,false);
});
test('reviewed family can learn another skill while evasion is already owned',async()=>{
 for(const [skill,name,gold] of [[2,'强击术',5000],[3,'反击术',4000],[4,'昏迷术',30000],[7,'遮蔽术',4000],[8,'火球术',6000]]){
  const s=state(),c=s.skill_learning.candidate;c.skill=skill;c.cost.gold=gold;c.expected.gold=s.world.player.gold=50000;
  c.expected.skills.push({skill:1,level:2,allocated_sp:8});
  if(skill===4||skill===8)c.expected.skills.push({skill:2,level:1,allocated_sp:3});
  s.world.skills=copy(c.expected.skills);
  const x=setup(s);assert.equal(x.preview(),true);assert.ok(x.node('details').textContent.includes(name));
  assert.ok(x.node('details').textContent.includes(`${gold} GP、0 SP`));
  assert.match(x.node('details').textContent,/学习后为 0 级/);
  x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.preview(),true);
  const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.skill,skill);
  const wrong=receipt(r.body,'confirmed',c.cost);wrong.observed.skill.skill=1;
  x.event(wrong);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
  x.event(receipt(r.body,'confirmed',c.cost));r.resolve({});await p;
  assert.equal(x.ui.busy,false);assert.ok(x.node('status').textContent.includes('学会'+name));
  assert.equal(x.calls.length,1);
 }
});
test('family rejects the selected already-owned skill and an unsupported skill',async()=>{
 for(const skill of [2,3,4,7,8,5]){
  const s=state(),c=s.skill_learning.candidate;c.skill=skill;
  if(skill!==5){c.expected.skills.push({skill,level:0,allocated_sp:0});s.world.skills=copy(c.expected.skills)}
  const x=setup(s);assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
 }
});
test('new target learning isolates old epochs and keeps unknown results locked across target changes',async()=>{
 for(const skill of [4,8]){
  const s=state(),c=s.skill_learning.candidate;c.skill=skill;c.cost.gold=skill===4?30000:6000;
  c.expected.gold=s.world.player.gold=50000;
  c.expected.skills.push({skill:1,level:2,allocated_sp:8},{skill:2,level:1,allocated_sp:3});s.world.skills=copy(c.expected.skills);
  const x=setup(s);assert.equal(x.preview(),true);const p=x.ui.confirm(),r=x.calls[0];
  const op=receipt(r.body,'confirmed',c.cost);
  x.event({...op,epoch:2});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
  const other=copy(op);other.skill=skill===4?8:4;other.observed.skill.skill=other.skill;
  x.event(other);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
  const positiveLevel=copy(op);positiveLevel.observed.skill.level=1;
  x.event(positiveLevel);assert.equal(x.ui.operation,null);
  r.reject(Error('lost'));await p;assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);
  const changed=copy(c);changed.skill=other.skill;
  x.event(receipt(r.body,'unconfirmed',c.cost),{},changed);
  assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,1);
  x.live.epoch=4;s.epoch=4;s.last_event_id=50;c.epoch=4;
  s.skill_learning.operation={...receipt(r.body,'unconfirmed',c.cost),prior_session:true};
  x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.previousOperation.status,'unconfirmed');
  x.event(op,{epoch:3,id:51});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);
  assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
});
test('confirm exact cost-free body once; pending cannot be cancelled or duplicated',async()=>{
 const x=setup(),before=copy(x.ui.world);x.preview();const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert.equal(x.preview(),false);await x.ui.confirm();
 const {cost,...intent}=candidate();assert.deepEqual(r.body,{...intent,request_id:'learn-1'});assert.equal(r.path,'/api/skills/learn');assert.equal(x.calls.length,1);
 x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/已确认学会回避术.*12000 → 9000 GP.*5 → 5 SP/);assert.deepEqual(copy(x.ui.world),before);
});
test('actual candidate fee including nonzero SP is rendered and checked against confirmation',async()=>{
 const s=state();s.skill_learning.candidate.cost={gold:0,skill_points:2};const x=setup(s);x.preview();assert.match(x.node('details').textContent,/0 GP、2 SP.*12000 → 12000 GP.*5 → 3 SP/);
 const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);x.event(receipt(r.body,'confirmed',{gold:0,skill_points:2}));r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');
});
test('shared gate fails closed and busy is independent without recursion',async()=>{
 const x=setup();delete x.view.skillLearningGate;assert.equal(x.preview(),false);x.view.skillLearningGate=()=>'';x.preview();assert.equal(x.ui.busy,true);
 x.view.skillLearningGate=()=>{throw Error('busy must not consult root gate')};assert.equal(x.ui.busy,true);
 for(const gate of [null,undefined,false,'正在移动']){x.view.skillLearningGate=()=>gate;await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('candidate shape, numeric bounds, complete skills and actual NPC identity fail closed',async()=>{
 const edits=[s=>s.skill_learning.candidate.extra=1,s=>s.skill_learning.candidate.expected.extra=1,s=>s.skill_learning.candidate.cost.extra=1,s=>s.skill_learning.candidate.epoch=2,s=>s.skill_learning.candidate.revision=true,s=>s.skill_learning.candidate.npc_key=['5:7'],s=>s.skill_learning.candidate.npc_key='5:64',s=>s.skill_learning.candidate.expected_resource=383,s=>s.skill_learning.candidate.skill=5,s=>s.skill_learning.candidate.cost.gold=12001,s=>s.skill_learning.candidate.cost.skill_points=6,s=>s.skill_learning.candidate.cost.gold=-1,s=>s.skill_learning.candidate.cost.skill_points=true,s=>s.skill_learning.candidate.expected.gold=4294967296,s=>s.skill_learning.candidate.expected.skill_points='5',s=>s.skill_learning.candidate.expected.skills.push({skill:1,level:0,allocated_sp:0}),s=>s.skill_learning.candidate.expected.skills.push(copy(s.skill_learning.candidate.expected.skills[0])),s=>s.skill_learning.candidate.expected.skills[0].allocated_sp=65536,s=>s.world.skills_snapshot_complete=false,s=>s.world.player.entity_id=true,s=>s.world.entities={},s=>s.world.entities['5:7'].resource=268,s=>s.world.entities['5:7'].kind=3,s=>s.world.entities['5:7'].id=8,s=>s.npc_session.dialog.options=[null,{id:201}],s=>s.npc_session.dialog.options.push({id:201}),s=>s.npc_session.dialog.options=[],s=>s.npc_session.dialog.revision=7];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('all same-epoch before-image changes and context changes invalidate confirmation',async()=>{
 const edits=[x=>x.ui.world.player.gold--,x=>x.ui.world.skill_points--,x=>x.ui.world.skills[0].level++,x=>x.ui.world.skills[0].allocated_sp++,x=>x.ui.world.skills=[],x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>delete x.ui.world.entities['5:7'],x=>x.ui.dialog.revision++,x=>x.ui.candidate.cost.gold++,x=>x.live.generation++,x=>x.live.epoch++];
 for(const edit of edits){const x=setup();x.preview();const original=copy(x.ui.draft.candidate);edit(x);assert.deepEqual(copy(x.ui.draft.candidate),original);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.draft,null);assert.match(x.node('status').textContent,/已变化/)}
});
test('candidate disappearance, replacement and NPC close discard draft without POST',async()=>{
 for(const change of [x=>x.event(null),x=>{const c=candidate();c.revision++;x.event(null,{},c)},x=>x.ui.event({type:'npc_session',epoch:3,id:6,state:{dialog:null}}),x=>x.ui.clear(),x=>x.ui.sync(state())]){const x=setup();x.preview();change(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.draft,null)}
});
test('terminal SSE beats late HTTP outcomes, pending and conflicting terminals',async()=>{
 for(const status of ['confirmed','conflict','unconfirmed'])for(const outcome of ['ok','rejected','lost']){
  const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,status==='confirmed'?'conflict':'confirmed'));
  if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late error'),{serverRejected:outcome==='rejected'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.refreshes,status==='confirmed'?0:1);assert.doesNotMatch(x.node('status').textContent,/late error/);
 }
});
test('HTTP alone cannot confirm; loss or apparent success refresh once and never resend',async()=>{
 for(const success of [true,false]){const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));await p;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});x.preview();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
});
test('pre-send HTTP rejection retires request and requires new menu; SSE pending wins rejection',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('<unsafe>'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);assert.equal(x.preview(),false);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.doesNotMatch(x.node('status').textContent,/unsafe/);
 const y=setup();y.preview();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.operation.status,'pending');assert.equal(y.ui.busy,true);assert.equal(y.refreshes,0);
});
test('snapshot receipt completes own request; receipts are detached and stale snapshots ignored',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0],s=state();s.last_event_id=20;s.skill_learning={candidate:null,operation:receipt(r.body,'confirmed')};x.ui.sync(s);
 s.skill_learning.operation.observed.gold=1;assert.equal(x.ui.operation.observed.gold,9000);const old=state();old.last_event_id=19;old.world.player.gold=1;x.ui.sync(old);assert.equal(x.ui.world.player.gold,12000);
 r.reject(Error('late'));await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
});
test('same-epoch clear preserves unresolved request; unrelated receipt cannot unlock it',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.clear();const s=state();s.skill_learning.operation=receipt({...r.body,request_id:'other'},'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);
 r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);s.last_event_id=20;s.skill_learning.operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
});
test('history is read-only; never completes a new request or triggers POST',async()=>{
 const c=candidate(),{cost,...body}=c,old=receipt({...body,epoch:2,request_id:'history'},'unconfirmed');old.prior_session=true;
 const s=state();s.skill_learning.operation=old;const x=setup(s);assert.equal(x.calls.length,0);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/上次学习记录/);old.observed.gold=0;assert.equal(x.ui.previousOperation.observed.gold,9000);
 x.preview();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'confirmed'),prior_session:true});assert.equal(x.ui.operation,null);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');
});
test('incomplete same-epoch snapshot cannot erase an unresolved request',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null,skill_learning:{candidate:null,operation:null}});
 assert.equal(x.ui.busy,true);assert.equal(x.ui.request.request_id,r.body.request_id);const s=state();s.last_event_id=11;x.ui.sync(s);assert.equal(x.preview(),false);assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'confirmed'),{id:12});r.reject(Error('late'));await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
});
test('old epoch, stream, event ID and unready updates cannot apply or revoke current state',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const patch of [{epoch:2},{epoch:4},{stream:0},{id:5},{id:'7'}])x.event(op,patch);
 x.ui.event({type:'skill_learning',epoch:3,id:10,state:{candidate:null,operation:op}},0);x.live.ready=false;x.event(op);x.live.ready=true;assert.equal(x.ui.operation,null);
 x.event(receipt(r.body),{id:20});x.ui.event({type:'phase',phase:'offline',epoch:3,id:19});assert.ok(x.ui.world);x.event(op,{id:20});assert.equal(x.ui.operation.status,'pending');x.event(op,{id:21});r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');
});
test('malformed or mismatched receipt cannot falsely confirm; later valid receipt recovers',async()=>{
 const edits=[o=>o.kind='other',o=>o.request_id='other',o=>o.skill=2,o=>o.epoch=4,o=>o.npc_key='5:8',o=>o.revision++,o=>o.extra=1,o=>o.status=['confirmed'],o=>o.expected.gold++,o=>o.expected.skills[0].level++,o=>o.observed.gold=12001,o=>o.observed.gold=9999,o=>o.observed.skill_points=4,o=>o.observed.skill=null,o=>o.observed.skill.level=1,o=>o.observed.skill.skill=2,o=>o.observed.skill.allocated_sp=true,o=>o.observed.extra=1,o=>o.observed=null];
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('new epoch, map or actor isolates earlier request and delayed HTTP',async()=>{
 for(const kind of ['epoch','map','actor']){const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0],s=state();
  if(kind==='epoch'){x.live.epoch=4;s.epoch=4;s.skill_learning.candidate.epoch=4}else if(kind==='map')s.world.map='058';else s.world.player.entity_id=23;
  s.last_event_id=20;s.skill_learning.operation=receipt(r.body,'confirmed');x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:21});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.reject(Error('old context'));await p;assert.equal(x.refreshes,0);
 }
});
test('read failure remains locked; stale refresh failure cannot overwrite new snapshot',async()=>{
 const x=setup();let rejectRead;x.live.refresh=()=>new Promise((_,reject)=>rejectRead=reject);x.preview();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await new Promise(resolve=>setImmediate(resolve));rejectRead(Error('read failed'));await p;assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/同步未完成/);assert.equal(x.calls.length,1);
 const y=setup();y.live.refresh=()=>new Promise((_,reject)=>rejectRead=reject);y.preview();const q=y.ui.confirm(),a=y.calls[0];a.reject(Error('lost'));await new Promise(resolve=>setImmediate(resolve));const s=state();s.last_event_id=20;s.skill_learning.operation=receipt(a.body,'confirmed');y.ui.sync(s);rejectRead(Error('old read'));await q;assert.equal(y.ui.busy,false);assert.doesNotMatch(y.node('status').textContent,/同步未完成/);
});
test('real LiveConnection refresh replaces stream without repost and keeps recovery locked',async()=>{
 const x=setup();let opened=0;x.live.openEvents=()=>opened++;x.live.refresh=x.root.LiveConnection.prototype.refresh;x.preview();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await p;
 assert.equal(opened,1);assert.equal(x.live.generation,2);assert.equal(x.ui.world,null);assert.equal(x.ui.busy,true);
 const s=state();s.skill_learning={candidate:null,operation:receipt(r.body,'unconfirmed')};await x.live.sync(s,2);x.preview();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(opened,1);assert.equal(x.ui.operation.status,'unconfirmed');
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(tests.length+' SkillLearningUI groups passed; synthetic DOM/authority, no live learning.')})().catch(error=>{console.error(error);process.exitCode=1});
