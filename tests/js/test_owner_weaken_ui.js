'use strict';
// Offline synthetic DOM/transport only. Root owns fresh learning, current config and live evidence.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const original=require('../fixtures/owner_weaken_contract.json');
const profile=level=>{const r=original.rows.find(x=>x.data.level===level).data;return {skill:9,level,target:'monster',mp_cost:r.consumedMp,max_distance:r.maxTargetDistance,cooldown_ms:r.coolTime,duration_ms:r.continuityTime}};
const identity={key:'4:17',resource:208,entry_generation:7};
const state=()=>({epoch:3,last_event_id:5,owner_weaken_capability:profile(1),monster_stun_capability:{skill:4,level:1,target:'monster',mp_cost:40,max_distance:8,cooldown_ms:6000,duration_ms:4000},world:{map:'057',player:{entity_id:22,hp:50,max_hp:60,status:0,stats:[1,2,3,4,5,6,7,8,9,10,50,140,60,200]},skills_snapshot_complete:true,skills:[{skill:4,level:1},{skill:9,level:1}],entities:{'4:17':{...identity,kind:4,id:17,name:'怪物 <img onerror=x>',hp:40,max_hp:120,status:0,motion_revision:0,cell:[101,100]}},combat:{target:null},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:body.expected.skill===9?'owner_weaken':'monster_stun',epoch:body.epoch,request_id:body.request_id,skill:body.expected.skill,level:body.expected.level,target:copy(body.target),expected:{mp:body.expected.mp,cost:40},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:false,...(status==='confirmed'?{raw_result:1}:status==='rejected'?{raw_result:4}:{})});
const observation=(active=[],ended=[])=>({epoch:3,target:copy(identity),complete:false,active_skills:active,ended_skills:ended,sequence:6});
function setup(s=state()){
 const nodes=new Map(),calls=[];let serial=0,eventId=5,refreshes=0,chosen=s.world.entities['4:17'];
 for(const prefix of ['monster-stun','owner-weaken'])for(const id of ['target','state','select','confirm','cancel','preview','status'])nodes.set(prefix+'-'+id,{textContent:'',disabled:false,set innerHTML(_){throw Error('unsafe HTML')}});
 const context=vm.createContext({window:{},module:{exports:{}},document:{getElementById:id=>{assert.ok(nodes.has(id),id);return nodes.get(id)}},crypto:{randomUUID:()=>'cast-'+(++serial)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/monster-stun-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([[0,{slot:0,generation:0,cell:[100,100],target:[100,100],position_valid:true}]]),post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject})),refresh:()=>{refreshes++;return Promise.resolve()}};
 let stun,weaken;
 const view={live,getTarget:()=>chosen,monsterStunGate:()=>weaken?.busy?'另一技能操作中':'',ownerWeakenGate:()=>stun?.busy?'另一技能操作中':''};
 stun=new context.window.MonsterStunUI(view);weaken=new context.window.OwnerWeakenUI(view);const uis=[stun,weaken];
 const sync=(next,g=live.generation)=>{chosen=next.world?.entities?.['4:17'];for(const ui of uis)ui.sync(next,g)};
 const emit=(patch,g=live.generation)=>{const e={epoch:live.epoch,id:++eventId,...patch};for(const ui of uis)ui.event(e,g)};
 sync(s);
 return {context,view,live,stun,weaken,calls,sync,emit,node:(id,skill=9)=>nodes.get((skill===9?'owner-weaken':'monster-stun')+'-'+id),get refreshes(){return refreshes},choose:m=>{chosen=m;for(const ui of uis)ui.paint()}};
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('exports preserve CommonJS skill4 and distinct fixed constructors; previews are independent',()=>{
 const x=setup();assert.equal(x.context.module.exports,x.context.window.MonsterStunUI);assert.notEqual(x.context.window.OwnerWeakenUI,x.context.window.MonsterStunUI);
 assert.equal(x.weaken.select(),true);assert.equal(x.stun.preview,null);assert.equal(x.stun.select(),false);assert.equal(x.weaken.busy,true);
 assert.match(x.node('preview').textContent,/1 级虚弱术.*40 MP/);assert.match(x.node('target').textContent,/<img onerror=x>/);assert.doesNotMatch(x.node('preview').textContent,/昏迷术/);
 x.weaken.cancel();assert.equal(x.stun.select(),true);assert.equal(x.weaken.select(),false);x.stun.cancel();assert.equal(x.calls.length,0);
 x.view.ownerWeakenGate=()=>{throw Error('recursive gate')};assert.equal(x.weaken.busy,false);assert.equal(x.weaken.getProfile().skill,9);
});
test('fresh full unique learned9 is mandatory; absent, 0-level and incomplete skills block',async()=>{
 for(const edit of [s=>s.world.skills.pop(),s=>s.world.skills[1].level=0,s=>s.world.skills.push({skill:9,level:1}),s=>s.world.skills_snapshot_complete=false,s=>delete s.owner_weaken_capability,s=>s.owner_weaken_capability=s.monster_stun_capability]){
  const s=state();edit(s);const x=setup(s);assert.equal(x.weaken.getProfile(),null);assert.equal(x.weaken.select(),false);await x.weaken.confirm();assert.equal(x.calls.length,0);assert.equal(x.stun.getProfile()?.skill,s.world.skills_snapshot_complete?4:undefined);
 }
});
test('owner/monster identity, HP, authoritative position, distance and shared gate are required',async()=>{
 const edits=[x=>x.live.ready=false,x=>x.weaken.world.player.status=1,x=>x.weaken.world.player.stats[11]=39,x=>x.weaken.world.player.hp=49,x=>x.live.motion.delete(0),x=>x.live.motion.get(0).position_valid=false,x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(0).target=[101,100],x=>x.live.pending.add(1),x=>x.weaken.selected().target=[256,100],x=>x.weaken.selected().deadline=123,x=>x.weaken.selected().cell=[109,109],x=>x.weaken.selected().kind=3,x=>x.weaken.selected().id=18,x=>x.weaken.selected().entry_generation=0,x=>x.weaken.selected().hp=0,x=>x.weaken.selected().status=1,x=>x.weaken.world.combat.target='4:17',x=>delete x.view.ownerWeakenGate,x=>x.view.ownerWeakenGate=()=>undefined,x=>x.view.ownerWeakenGate=()=> '共享冷却中'];
 for(const edit of edits){const x=setup();edit(x);assert.equal(x.weaken.select(),false);await x.weaken.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.weaken.selected().cell=[108,108];assert.equal(x.weaken.select(),true);x.weaken.cancel();assert.equal(x.calls.length,0);
});
test('all valid mixed4/9 observations remain incomplete and each panel reads only its skill',()=>{
 for(const [active,ended] of [[[],[]],[[4],[]],[[9],[]],[[4,9],[]],[[9,4],[]],[[],[4]],[[],[9]],[[],[4,9]],[[4],[9]],[[9],[4]]]){
  const s=state();s.world.entities['4:17'].skill_observations=observation(active,ended);const x=setup(s),before=copy(s);
  for(const [skill,ui,word] of [[4,x.stun,'昏迷'],[9,x.weaken,'虚弱']]){
   const expected=active.includes(skill)?`已观察${word}活动`:ended.includes(skill)?`已观察${word}结束`:'效果状态未知';
   assert.ok(x.node('state',skill).textContent.includes(expected));assert.equal(ui.select(),!active.includes(skill));ui.cancel();
  }
  for(let i=0;i<10;i++){x.stun.paint();x.weaken.paint()}
  assert.deepEqual(s,before);assert.equal(x.calls.length,0);
 }
});
test('malformed, duplicate, intersecting, unsupported and stale mixed observations stay unknown',()=>{
 const mutations=[o=>o.active_skills=[4,4],o=>o.active_skills=[9,9],o=>o.ended_skills=[9,9],o=>o.active_skills=[4,9,4],o=>o.ended_skills=[4,9,9],o=>o.active_skills=[4,'9'],o=>o.active_skills=[4,11],o=>o.ended_skills=[9],o=>o.complete=true,o=>o.sequence=-1,o=>o.epoch=2,o=>o.target.entry_generation++,o=>o.target.resource++,o=>o.extra=true];
 for(const mutate of mutations){const s=state(),o=observation([4,9]);mutate(o);s.world.entities['4:17'].skill_observations=o;const x=setup(s);
  for(const skill of [4,9])assert.match(x.node('state',skill).textContent,/状态未知/);assert.equal(x.weaken.select(),true);x.weaken.cancel();assert.equal(x.calls.length,0);
 }
});
test('cross-skill receipts cannot acknowledge, unlock or replace another instance history',async()=>{
 for(const skill of [4,9]){
  const x=setup(),ui=skill===9?x.weaken:x.stun,other=skill===9?x.stun:x.weaken;ui.select();const pending=ui.confirm(),r=x.calls[0],good=receipt(r.body,'confirmed');
  let id=10;for(const bad of [{...good,kind:skill===9?'monster_stun':'owner_weaken'},{...good,skill:skill===9?4:9},{...good,kind:skill===9?'monster_stun':'owner_weaken',skill:skill===9?4:9}]){
   ui.event({type:'skill_operation',epoch:3,id:id++,operation:bad});assert.equal(ui.operation,null);assert.equal(ui.busy,true);
  }
  // A later unique event with exact same-intent receipt completes only its own component.
  x.emit({type:'skill_operation',id:20,operation:good});r.resolve({});await pending;assert.equal(ui.busy,false);assert.equal(other.operation,null);
  assert.equal(other.select(),true);const next=other.confirm(),r2=x.calls[1];x.emit({type:'skill_operation',id:21,operation:receipt(r2.body,'rejected')});r2.resolve({});await next;
  assert.equal(ui.operation.skill,skill);assert.equal(ui.operation.status,'confirmed');assert.equal(other.operation.skill,skill===9?4:9);assert.equal(other.operation.status,'rejected');
 }
});
test('confirmation requires full exact receipt; no HP/MP/effect projection or 99 tail interpretation',async()=>{
 const x=setup();x.weaken.select();const pending=x.weaken.confirm(),r=x.calls[0],good=receipt(r.body,'confirmed'),before=copy(x.weaken.world);
 for(const edit of [o=>o.damage=180,o=>o.value=123,o=>o.expected.hp=40,o=>o.attack=0,o=>o.active=true,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.raw_result=14,o=>o.target.entry_generation++,o=>o.request_id='other',o=>o.prior_session=true]){
  const bad=copy(good);edit(bad);x.emit({type:'skill_operation',operation:bad});assert.equal(x.weaken.operation,null);assert.equal(x.weaken.busy,true);
 }
 x.emit({type:'skill_operation',operation:good});r.resolve({});await pending;assert.equal(x.weaken.busy,false);assert.equal(x.stun.operation,null);assert.deepEqual(copy(x.weaken.world),before);
 assert.match(x.node('state').textContent,/状态未知/);assert.doesNotMatch(x.node('status').textContent,/伤害|减伤|攻击力|180|倒计时/);assert.equal(x.calls.length,1);
});
test('each mixed observation ends independently; ending4 cannot clear9 or acknowledge pending9',async()=>{
 const x=setup(),m=x.weaken.selected();x.weaken.select();const pending=x.weaken.confirm(),r=x.calls[0];
 m.skill_observations=observation([4,9]);x.emit({type:'entity'});assert.match(x.node('state').textContent,/虚弱活动/);assert.equal(x.weaken.operation,null);
 m.skill_observations=observation([9],[4]);x.emit({type:'entity'});assert.match(x.node('state',4).textContent,/昏迷结束/);assert.match(x.node('state').textContent,/虚弱活动/);assert.equal(x.weaken.busy,true);
 m.skill_observations=observation([],[4,9]);x.emit({type:'entity'});assert.match(x.node('state').textContent,/虚弱结束/);assert.equal(x.weaken.busy,true);
 x.emit({type:'skill_operation',operation:receipt(r.body,'confirmed')});r.resolve({});await pending;assert.equal(x.weaken.busy,false);assert.equal(x.weaken.select(),true);x.weaken.cancel();
});
test('unknown0/9/14 results stay locked, read once, and survive snapshot without new ACK',async()=>{
 for(const raw_result of [0,9,14,255]){
  const x=setup();x.weaken.select();const pending=x.weaken.confirm(),r=x.calls[0];x.emit({type:'skill_operation',operation:{...receipt(r.body,'unconfirmed'),raw_result}});
  r.resolve(receipt(r.body,'confirmed'));await pending;assert.equal(x.weaken.busy,true);assert.equal(x.stun.select(),false);assert.equal(x.refreshes,1);
  const s=state();s.last_event_id=30;s.world.player.stats[11]=100;s.world.entities['4:17'].hp=1;x.sync(s);assert.equal(x.weaken.busy,true);assert.equal(x.weaken.operation.status,'unconfirmed');assert.equal(x.refreshes,1);await x.weaken.confirm();assert.equal(x.calls.length,1);
 }
});
test('HTTP failure sync never retries and stale stream/epoch events cannot unlock pending9',async()=>{
 const x=setup();x.weaken.select();const pending=x.weaken.confirm(),r=x.calls[0];r.reject(Error('lost'));await pending;assert.equal(x.refreshes,1);assert.equal(x.weaken.busy,true);
 x.live.generation++;x.weaken.clear();x.stun.clear();const s=state();s.last_event_id=20;x.sync(s);
 x.emit({type:'skill_operation',id:21,operation:receipt(r.body,'confirmed')},1);x.emit({type:'skill_operation',id:21,epoch:2,operation:receipt(r.body,'confirmed')});assert.equal(x.weaken.operation,null);assert.equal(x.weaken.busy,true);
 s.last_event_id=22;s.world.skill_operation=receipt(r.body,'confirmed');x.sync(s);assert.equal(x.weaken.busy,false);assert.equal(x.stun.operation,null);assert.equal(x.calls.length,1);
});
test('preview change cancels zero POST; target replacement or death cannot apply old effects',async()=>{
 for(const edit of [x=>x.weaken.world.player.stats[11]++,x=>x.weaken.selected().entry_generation++,x=>x.weaken.selected().resource++,x=>x.live.epoch++,x=>x.live.generation++]){const x=setup();x.weaken.select();edit(x);await x.weaken.confirm();assert.equal(x.weaken.preview,null);assert.equal(x.calls.length,0)}
 for(const dead of [false,true]){
  const x=setup();x.weaken.select();const pending=x.weaken.confirm(),r=x.calls[0],m=x.weaken.selected();
  if(dead){m.hp=0;m.status=1;m.skill_observations=observation([9])}else{const next={...m,entry_generation:8};x.weaken.world.entities[m.key]=next;x.choose(next)}
  x.emit({type:'skill_operation',operation:{...receipt(r.body,'confirmed'),death_observed:dead}});const before=copy(x.weaken.world);r.resolve({});await pending;
  assert.equal(x.weaken.operation.target.entry_generation,7);assert.deepEqual(copy(x.weaken.world),before);assert.match(x.node('status').textContent,dead?/已观察所选怪物死亡/:/历史收据.*不归属于当前/);assert.doesNotMatch(x.node('state').textContent,/虚弱活动/);
 }
});
test('prior_session history is skill-specific and old-context HTTP does not trigger recovery',async()=>{
 const x=setup();x.weaken.select();const pending=x.weaken.confirm(),r=x.calls[0];x.live.epoch=4;const s=state();s.epoch=4;s.last_event_id=20;s.world.skill_operation={...receipt(r.body,'unconfirmed'),prior_session:true};x.sync(s);
 assert.equal(x.weaken.operation,null);assert.equal(x.weaken.busy,false);assert.match(x.node('status').textContent,/上次虚弱术.*不确认当前/);assert.equal(x.stun.previousOperation,null);assert.doesNotMatch(x.node('status',4).textContent,/虚弱/);
 x.emit({type:'skill_operation',epoch:3,id:21,operation:receipt(r.body,'confirmed')});r.reject(Error('old'));await pending;assert.equal(x.refreshes,0);assert.equal(x.weaken.operation,null);assert.equal(x.calls.length,1);
});
test('skill9 accepts moving monster from its reported C only; selection/cancel stay local and controls do not supply a target group',async()=>{
 const x=setup(),m=x.weaken.selected();m.cell=[108,108];m.target=[200,200];m.deadline=123;m.motion_revision=7;
 x.context.window.memberSelectionUI={snapshot(){throw Error('ordinary member groups are not skill targets')}};
 assert.equal(x.stun.select(),false);assert.equal(x.weaken.select(),true);assert.match(x.node('preview').textContent,/按当前报告位置.*服务器最终判定/);
 assert.equal(x.weaken.preview.targetMotionRevision,7);x.weaken.cancel();assert.equal(x.calls.length,0);
 m.cell=[109,100];m.target=[100,100];assert.equal(x.weaken.select(),false); // Near T cannot authorize distant C.
 m.cell=[108,108];assert.equal(x.weaken.select(),true);const pending=x.weaken.confirm(),r=x.calls[0];
 assert.deepEqual(r.body,{epoch:3,request_id:'cast-1',expected:{skill:9,level:1,mp:140,target_motion_revision:7},target:identity});
 assert.deepEqual(Object.keys(r.body.target).sort(),['entry_generation','key','resource']);
 x.emit({type:'skill_operation',operation:receipt(r.body,'confirmed')});r.resolve({});await pending;assert.equal(x.calls.length,1);
});
test('skill9 requires exact safe revision for both stationary and moving monsters',async()=>{
 for(const moving of [false,true]){
  for(const revision of [undefined,null,true,false,'0',-1,.5,NaN,Infinity,Number.MAX_SAFE_INTEGER+1]){
   const x=setup(),m=x.weaken.selected();if(moving)m.target=[102,100];m.motion_revision=revision;
   assert.equal(x.weaken.select(),false);await x.weaken.confirm();assert.equal(x.calls.length,0);
  }
  for(const revision of [0,Number.MAX_SAFE_INTEGER]){
   const x=setup(),m=x.weaken.selected();if(moving)m.target=[102,100];m.motion_revision=revision;
   assert.equal(x.weaken.select(),true);assert.equal(x.weaken.preview.targetMotionRevision,revision);x.weaken.cancel();
  }
 }
 const x=setup();delete x.weaken.selected().motion_revision;assert.equal(x.weaken.select(),false);
 assert.equal(x.stun.select(),true,'skill4 keeps its previous revision-free request contract');x.stun.cancel();
});
test('malformed moving position and deadline without T fail closed; reported T never grants owner motion',async()=>{
 for(const edit of [m=>m.cell=[true,100],m=>m.cell=[-1,100],m=>m.cell=[256,100],m=>m.cell=[101],m=>m.target=null,m=>m.target=[101,'100'],m=>m.target=[101,256],m=>m.target=[101],m=>{delete m.target;m.deadline=123}]){
  const x=setup(),m=x.weaken.selected();m.target=[102,100];edit(m);assert.equal(x.weaken.select(),false);await x.weaken.confirm();assert.equal(x.calls.length,0);
 }
 const x=setup();x.weaken.selected().target=[102,100];x.live.motion.get(0).target=[101,100];
 let envelopes=0;x.view.ownerMotionEnvelope=()=>{envelopes++;return {mode:'reported_motion_envelope'}};
 assert.equal(x.weaken.select(),false);assert.equal(envelopes,0,'moving targets must not enter the owner envelope branch');
 x.live.motion.get(0).target=[100,100];assert.equal(x.weaken.select(),true);x.weaken.cancel();
});
test('same-value78, ABA and same-value6E revisions revoke unsent preview even when position stamp otherwise matches',async()=>{
 for(const event of ['same-value78','ABA','same-value6E']){
  const x=setup(),m=x.weaken.selected();m.target=[102,100];m.deadline=123;m.motion_revision=7;
  assert.equal(x.weaken.select(),true);const before=copy({cell:m.cell,target:m.target,deadline:m.deadline});
  if(event==='ABA'){m.cell=[102,100];m.motion_revision++;m.cell=before.cell.slice()}
  m.motion_revision++;x.emit({type:'entity',entity:copy(m)});
  assert.deepEqual({cell:m.cell,target:m.target,deadline:m.deadline},before);assert.equal(x.weaken.preview,null,event);
  await x.weaken.confirm();assert.equal(x.calls.length,0,event);
  assert.equal(x.weaken.select(),true);assert.equal(x.weaken.preview.targetMotionRevision,m.motion_revision);x.weaken.cancel();
 }
 const x=setup();x.weaken.select();x.weaken.selected().motion_revision++;await x.weaken.confirm();assert.equal(x.weaken.preview,null);assert.equal(x.calls.length,0,'confirmation cannot refresh an obsolete preview revision');
});
test('same revision ancillary observation changes preserve preview; actual position/revision changes cancel it',()=>{
 const x=setup(),m=x.weaken.selected();m.target=[102,100];m.deadline=123;assert.equal(x.weaken.select(),true);
 m.received_ms=999.5;m.skill_observations=observation([],[4]);x.emit({type:'entity'});assert.ok(x.weaken.preview);
 m.cell=[102,100];x.emit({type:'entity'});assert.equal(x.weaken.preview,null);assert.equal(x.calls.length,0);
});
test('written moving-target flight survives later motion and exact terminal SSE wins over late HTTP',async()=>{
 for(const changed of [m=>{m.cell=[102,100];m.target=[110,100];m.motion_revision++},m=>m.motion_revision++,m=>{m.hp=0;m.status=1;m.motion_revision++}]){
  const x=setup(),m=x.weaken.selected();m.target=[102,100];m.deadline=123;m.motion_revision=7;x.weaken.select();
  const pending=x.weaken.confirm(),r=x.calls[0];changed(m);x.emit({type:'entity'});
  assert.equal(x.weaken.flight.request_id,r.body.request_id);assert.equal(x.weaken.busy,true);assert.equal(x.calls.length,1);
  const op={...receipt(r.body,'confirmed'),death_observed:m.hp===0};x.emit({type:'skill_operation',operation:op});
  assert.equal(x.weaken.flight,null);assert.equal(x.weaken.operation.status,'confirmed');
  r.resolve({status:'unconfirmed'});await pending;assert.equal(x.weaken.operation.status,'confirmed');assert.equal(x.refreshes,0);
  assert.equal(r.body.expected.target_motion_revision,7,'posted revision stays frozen after later motion');
 }
});
test('moving-target pending survives new stream; old events and HTTP cannot complete or refresh it',async()=>{
 const x=setup(),m=x.weaken.selected();m.target=[102,100];m.motion_revision=7;x.weaken.select();const pending=x.weaken.confirm(),r=x.calls[0];
 x.emit({type:'skill_operation',operation:receipt(r.body)});x.live.generation++;x.weaken.clear();x.stun.clear();
 const s=state();s.last_event_id=20;s.world.entities['4:17'].target=[105,100];s.world.entities['4:17'].motion_revision=12;s.world.skill_operation=receipt(r.body);x.sync(s);
 x.emit({type:'skill_operation',id:21,operation:receipt(r.body,'confirmed')},1);r.reject(Error('old-stream HTTP'));await pending;
 assert.equal(x.weaken.operation.status,'pending');assert.equal(x.weaken.busy,true);assert.equal(x.refreshes,0);
 s.last_event_id=22;s.world.skill_operation=receipt(r.body,'confirmed');x.sync(s);assert.equal(x.weaken.operation.status,'confirmed');assert.equal(x.weaken.busy,false);assert.equal(x.calls.length,1);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} owner weaken UI tests passed (offline only)`)})().catch(e=>{console.error(e);process.exitCode=1});
