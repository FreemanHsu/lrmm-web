'use strict';
// Production UI/dispatcher/keyboard with synthetic DOM and transport; no live evidence.
const assert=require('node:assert/strict');
const {setup:base,Element,source,html,copy}=require('./test_monster_stun_integration');
const original=require('../../docs/evidence/t949-owner-bind/source.json');
const profile=level=>{const r=original.rows.find(x=>x.data.level===level).data;return {skill:10,level,target:'monster',mp_cost:r.consumedMp,max_distance:r.maxTargetDistance,cooldown_ms:r.coolTime,duration_ms:r.continuityTime}};
const families=[[4,'monsterStunUI','monster-stun','昏迷'],[9,'ownerWeakenUI','owner-weaken','虚弱'],[10,'ownerBindUI','owner-bind','束缚']];
function setup(){const x=base();x.s.owner_bind_capability=profile(1);x.s.owner_weaken_capability={...profile(1),skill:9};x.s.world.skills.push({skill:9,level:1},{skill:10,level:1});x.sync(x.s);x.choose();return x}
const receipt=(body,status='pending')=>({kind:'owner_bind',epoch:body.epoch,request_id:body.request_id,skill:10,level:body.expected.level,target:copy(body.target),expected:{mp:body.expected.mp,cost:profile(body.expected.level).mp_cost},status,mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:false,...(status==='confirmed'?{raw_result:1}:{})});
const observation=(active=[],ended=[])=>({epoch:3,target:{key:'4:17',resource:208,entry_generation:7},complete:false,active_skills:active,ended_skills:ended,sequence:8});
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('normal I/F1 entry, exact HTML, preview cancellation and preserved close callback for 4/9/10',()=>{
 const x=setup(),ui=x.w.ownerBindUI;
 for(const id of ['title','target','state','select','confirm','cancel','preview','status'])assert.equal((html.match(new RegExp(`id="owner-bind-${id}"`,'g'))||[]).length,1);
 assert.match(x.$('owner-bind-title').textContent,/束缚术 · 1级/);
 x.$('skills-panel').hidden=true;for(const f of x.listeners.keydown)f({key:'i',target:new Element('body'),preventDefault(){}});assert.equal(x.$('skills-panel').hidden,false);
 x.$('owner-bind-select').onclick();assert.ok(ui.preview);x.$('owner-bind-cancel').onclick();assert.equal(ui.preview,null);
 const q=x.w.quickbarIntegration.ui;assert.equal(q.bind(0,{kind:'skill',id:10,caster:0}),true);
 for(const f of x.listeners.keydown)f({key:'F1',target:new Element('body'),preventDefault(){}});
 assert.ok(ui.preview);assert.equal(x.$('owner-bind-confirm').disabled,false);x.w.gameplay.skillPanel.open(false);assert.equal(ui.preview,null);
 for(const [,key] of families){assert.equal(x.w[key].select(),true);x.w.gameplay.skillPanel.open(false);assert.equal(x.w[key].preview,null,key)}
 assert.equal(x.calls.length,0);
});
test('absent capability, incomplete/duplicate/unlearned10 disable normal controls and quickbar',()=>{
 for(const edit of [s=>delete s.owner_bind_capability,s=>s.owner_bind_capability=s.owner_weaken_capability,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=s.world.skills.filter(r=>r.skill!==10),s=>s.world.skills.find(r=>r.skill===10).level=0,s=>s.world.skills.push({skill:10,level:1})]){
  const x=setup();edit(x.s);x.sync(x.s);x.choose();assert.equal(x.$('owner-bind-select').disabled,true);assert.equal(x.w.ownerBindUI.select(),false);assert.equal(x.w.quickbarIntegration.sources().some(r=>r.kind==='skill'&&r.id===10),false);assert.equal(x.calls.length,0);
 }
});
test('skill10 preserves stationary position, distance, target life and fresh identity gates',async()=>{
 for(const edit of [x=>x.live.motion.delete(0),x=>x.live.motion.get(0).position_valid=false,x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(0).target=[101,100],x=>x.live.pending.add(1),x=>x.s.world.entities['4:17'].target=[102,100],x=>x.s.world.entities['4:17'].cell=[109,109],x=>x.s.world.entities['4:17'].kind=3,x=>x.s.world.entities['4:17'].id=18,x=>x.s.world.entities['4:17'].entry_generation=0,x=>x.s.world.entities['4:17'].hp=0,x=>x.s.world.player.stats[11]=39]){
  const x=setup();edit(x);assert.equal(x.w.ownerBindUI.select(),false);await x.w.ownerBindUI.confirm();assert.equal(x.calls.length,0);
 }
 const x=setup(),m=x.s.world.entities['4:17'];delete m.target;assert.equal(x.w.ownerBindUI.select(),true);x.w.ownerBindUI.cancel();m.deadline=123;assert.equal(x.w.ownerBindUI.select(),false);assert.equal(x.calls.length,0);
});
test('closing skill panel preserves pending9 as well as its existing cancel handlers',async()=>{
 const x=setup(),ui=x.w.ownerWeakenUI;assert.equal(ui.select(),true);const p=ui.confirm(),r=x.calls[0];x.w.gameplay.skillPanel.open(false);assert.equal(ui.busy,true);assert.equal(ui.preview,null);assert.equal(x.w.ownerBindUI.select(),false);
 await x.emit('skill_operation',{operation:{...receipt({...r.body,expected:{...r.body.expected,skill:10}},'confirmed'),kind:'owner_weaken',skill:9}});r.resolve({});await p;assert.equal(ui.busy,false);assert.equal(x.calls.length,1);
});
test('all 27 independent 4/9/10 observations; painting never changes world or nominal timers',()=>{
 for(let code=0;code<27;code++){
  const x=setup(),active=[],ended=[];let n=code;
  for(const [skill] of families){const v=n%3;n=Math.floor(n/3);if(v===1)active.push(skill);if(v===2)ended.push(skill)}
  x.s.world.entities['4:17'].skill_observations=observation(active,ended);const before=copy(x.s.world);x.w.gameplay.paint();
  for(const [skill,key,prefix,word] of families){const ui=x.w[key];assert.ok(x.$(prefix+'-state').textContent.includes(active.includes(skill)?`已观察${word}活动`:ended.includes(skill)?`已观察${word}结束`:'状态未知'));assert.equal(ui.select(),!active.includes(skill));ui.cancel()}
  assert.deepEqual(x.s.world,before);assert.equal(x.calls.length,0);
 }
});
test('unknown, duplicate, intersecting and stale observation schemas stay unknown for all three skills',()=>{
 for(const edit of [o=>o.active_skills.push(11),o=>o.active_skills=[10,10],o=>o.ended_skills=[10],o=>o.active_skills=[4,9,'10'],o=>o.complete=true,o=>o.epoch=2,o=>o.target.entry_generation++,o=>o.sequence=-1,o=>o.extra=true]){
  const x=setup(),o=observation([4,9,10]);edit(o);x.s.world.entities['4:17'].skill_observations=o;x.w.gameplay.paint();for(const [,key,prefix] of families){assert.match(x.$(prefix+'-state').textContent,/未知/);assert.equal(x.w[key].select(),true);x.w[key].cancel()}
 }
});
test('preview/flight block competing POSTs and movement; close preserves flight and exact10 receipt only',async()=>{
 const x=setup(),ui=x.w.ownerBindUI;assert.equal(ui.select(),true);let pending;
 for(const phase of ['preview','flight']){
  if(phase==='flight'){pending=ui.confirm();assert.equal(x.calls.length,1);x.w.gameplay.skillPanel.open(false);assert.equal(ui.busy,true)}
  for(const gate of ['heroRevivalGate','storageGate','growthGate','skillAllocationGate','selfEvasionGate','skillLearningGate','questActionGate','petHealGate','fireballGate','monsterStunGate','ownerWeakenGate','areaStunGate','areaHealGate','areaDamageGate','petStatItemGate','dyeItemGate','returnScrollGate','petTargetGate','enchantGate'])assert.notEqual(x.view[gate](),'',gate);
  assert.equal(x.w.monsterStunUI.select(),false);assert.equal(x.w.ownerWeakenUI.select(),false);assert.notEqual(x.w.quickbarIntegration.gate(),'');
  for(const path of ['/api/skill/monster-stun','/api/skill/owner-weaken','/api/skill/self-heal','/api/skill/fireball','/api/skill/pet-target','/api/attack','/api/move','/api/inventory/use-stat','/api/npc/open','/api/pets/synthesis/execute'])await assert.rejects(x.live.post(path,{}),e=>e.serverRejected===true,path);
  for(const path of ['/api/logout','/api/resync','/api/fault','/api/chat/whisper','/api/skill/owner-bind'])assert.doesNotThrow(()=>x.live.beforePost(path));
  x.run(source.slice(source.indexOf('function command(cell,options={}){'),source.indexOf('\ncanvas.',source.indexOf('function command(cell,options={}){'))).split('\nfunction ')[0]);assert.equal(x.globals.command({x:101,y:100}).status,'pending');
 }
 const r=x.calls[0];assert.equal(r.path,'/api/skill/owner-bind');assert.deepEqual(r.body.expected,{skill:10,level:1,mp:140});
 const good=receipt(r.body,'confirmed');
 for(const patch of [{skill:9},{kind:'owner_weaken'},{skill:9,kind:'owner_weaken'},{skill:4,kind:'monster_stun'},{skill:11},{attack_speed:1},{damage:180},{mp_observed:false},{raw_result:14},{target:{...good.target,entry_generation:8}}]){await x.emit('skill_operation',{operation:{...good,...patch}});assert.equal(ui.operation,null);assert.equal(ui.busy,true)}
 const before=copy(ui.world),siblings=[copy(x.w.ownerWeakenUI.operation),copy(x.w.monsterStunUI.operation)];await x.emit('skill_operation',{operation:good});r.resolve({});await pending;assert.equal(ui.busy,false);assert.deepEqual([copy(x.w.ownerWeakenUI.operation),copy(x.w.monsterStunUI.operation)],siblings);
 // Dispatcher records operation, but no client-side damage, speed or MP changes.
 delete before.skill_operation;const after=copy(ui.world);delete after.skill_operation;assert.deepEqual(after,before);assert.match(x.$('owner-bind-state').textContent,/未知/);
});
test('all sibling locks block10; owner4/9 have no blanket endpoint exemption',()=>{
 const x=setup();
 for(const [key,field] of [['gameplay','busy'],['npcUI','busy'],['shopUI','openFlight'],['storageUI','flight'],['shopSaleUI','unknown'],['equipmentUI','unknown'],['inventoryTransferUI','uncertain'],['petUI','sending'],['petReviveUI','flight'],['petReviveScrollUI','flight'],['petSynthesisUI','flight'],['starterRewardUI','flight'],['questActionUI','flight'],['growthUI','flight'],['skillAllocationUI','flight'],['skillLearningUI','flight'],['selfEvasionUI','flight'],['petHealUI','flight'],['fireballUI','flight'],['monsterStunUI','flight'],['ownerWeakenUI','flight']]){x.w[key][field]=true;assert.equal(x.w.ownerBindUI.select(),false,key);x.w[key][field]=false}
 for(const [key,path] of [['monsterStunUI','/api/skill/monster-stun'],['ownerWeakenUI','/api/skill/owner-weaken']]){x.w[key].flight=true;assert.throws(()=>x.live.beforePost('/api/skill/owner-bind'));assert.doesNotThrow(()=>x.live.beforePost(path));x.w[key].flight=false}
 assert.equal(x.w.ownerBindUI.select(),true);assert.equal(x.calls.length,0);
});
test('partial/0/14/unknown results remain locked through close and snapshot, refresh once without retry',async()=>{
 for(const raw of [0,9,14,255]){const x=setup(),ui=x.w.ownerBindUI;ui.select();const p=ui.confirm(),r=x.calls[0];await x.emit('skill_operation',{operation:{...receipt(r.body,'unconfirmed'),raw_result:raw}});x.w.gameplay.skillPanel.open(false);r.resolve(receipt(r.body,'confirmed'));await p;assert.equal(ui.busy,true);assert.equal(x.refreshes,1);x.s.last_event_id=50;x.sync(x.s);await ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1)}
});
test('target selection/replacement, new entry, phase/pagehide and late HTTP retain generation boundaries',async()=>{
 const x=setup(),ui=x.w.ownerBindUI;ui.select();x.choose('4:18');assert.equal(ui.preview,null);x.choose();ui.select();const p=ui.confirm(),r=x.calls[0];
 x.live.epoch=4;x.live.generation=2;x.s.epoch=4;x.s.last_event_id=20;x.sync(x.s);x.choose();r.resolve({status:'confirmed'});await p;assert.equal(ui.operation,null);assert.equal(ui.busy,false);assert.equal(x.refreshes,0);
 await x.emit('skill_operation',{epoch:3,operation:receipt(r.body,'confirmed')});assert.equal(ui.operation,null);
 assert.equal(ui.select(),true);x.windowEvents.pagehide();assert.equal(ui.world,null);assert.equal(ui.preview,null);x.sync(x.s);x.choose();assert.equal(ui.select(),true);await x.emit('phase',{phase:'offline',id:30});assert.equal(ui.world,null);assert.equal(ui.preview,null);assert.equal(x.calls.length,1);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} owner bind production UI groups passed (synthetic DOM/transport only).`)})().catch(e=>{console.error(e);process.exitCode=1});
