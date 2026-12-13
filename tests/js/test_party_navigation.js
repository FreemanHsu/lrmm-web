'use strict';
// Archived real collision/positions; production planner and command/transport, no services/cache.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const N=require('../../web/navigation.js');
const archive=JSON.parse(fs.readFileSync(__dirname+'/../../docs/evidence/t728-fireball-actual01/report.json'));
const state=archive.steps.find(s=>s.step==='normal_move_111_4').state,c=state.world.map_collision;
const goal={x:184,y:124},safe={x:181,y:126};
function fixture(){
 const nav=new N.Navigation(c.width,c.height,Buffer.from(c.flags_b64,'base64'));
 const starts=state.latest.map(a=>({x:a.target[0],y:a.target[1]}));
 const sim=new N.Simulation(nav,starts[0],starts[1]);
 [sim.player,...sim.pets].forEach((a,i)=>{a.serverSlot=i;a.generation=i;a.variant=0;a.cell={...starts[i]};a.pos=N.gridToWorld(a.cell.x,a.cell.y);a.target={...a.cell}});
 sim.player.history=[{x:175,y:128},{x:174,y:128},{x:173,y:128}];
 return {nav,sim};
}
function finish(sim){for(let i=0;i<2000;i++)sim.tick(25)}
function applyPlan(sim,plan){
 for(const a of plan.actors){const index=[sim.player,...sim.pets].findIndex(p=>p.serverSlot===a.slot);sim.queueUpdate(index,{x:a.target[0],y:a.target[1]})}
 sim.flushUpdates();finish(sim);
}
{
 const {sim}=fixture();sim.command(goal);finish(sim);
 assert.deepEqual(sim.pets.slice(1).map(a=>a.cell),[{x:175,y:126},{x:175,y:126}]);
 assert([sim.player,...sim.pets].every(a=>!a.action&&!a.route.length));
 const old={status:'ok',actors:[sim.player,...sim.pets].map(a=>({slot:a.serverSlot,generation:a.generation,target:[a.target.x,a.target.y]}))};
 assert.equal(N.partyMoveProgress(old,[sim.player,...sim.pets]),'stalled','old idle does not mean arrival');
}
{
 const {nav,sim}=fixture(),before=JSON.stringify(sim);
 const plan=N.planPartyMove(nav,sim.player,sim.pets,goal);
 assert.equal(JSON.stringify(sim),before,'planning is pure');
 assert.equal(plan.status,'ok');assert.equal(plan.shortened,true);assert.deepEqual(plan.target,safe);
 assert.deepEqual(plan.targets,[[181,126],[180,127],[179,127],[178,128]]);
 assert.equal(plan.path.length-1,5);
 const travel=N.planPartyMove(nav,sim.player,sim.pets,goal,{route:'astar',maxSteps:8,maxNativeSteps:9});
 assert.deepEqual(travel.targets,plan.targets);
 applyPlan(sim,plan);assert.equal(N.partyMoveProgress(plan,[sim.player,...sim.pets]),'reached');
 const next=N.planPartyMove(nav,sim.player,sim.pets,goal);assert.equal(next.shortened,false);
 applyPlan(sim,next);assert.equal(N.partyMoveProgress(next,[sim.player,...sim.pets]),'reached');
}
// Sparse slots use the real formation index, not compact array index. variant1
// occupies a motion slot but consumes neither a wire target nor reachability gate.
for(let mask=0;mask<8;mask++){
 const nav=new N.Navigation(30,30,new Uint8Array(900)),sim=new N.Simulation(nav,{x:10,y:10},{x:10,y:10});
 [sim.player,...sim.pets].forEach((a,i)=>{a.serverSlot=i;a.generation=i;a.variant=0});
 sim.pets=sim.pets.filter(a=>mask&(1<<(a.serverSlot-1))).reverse();
 const plan=N.planPartyMove(nav,sim.player,sim.pets,{x:18,y:10});
 assert.equal(plan.status,'ok');
 for(const a of plan.actors)assert.deepEqual(a.target,[18-a.slot,10]);
 assert.equal(plan.actors.length,sim.pets.length+1);
 if(sim.pets.length){
  const omitted=sim.pets[0];omitted.variant=1;omitted.cell={x:-1,y:-1};
  const skipped=N.planPartyMove(nav,sim.player,sim.pets,{x:18,y:10});
  assert.equal(skipped.status,'ok');assert(!skipped.actors.some(a=>a.slot===omitted.serverSlot));
  // In real input even omitted positions must remain valid u8 for transport.
  omitted.cell={x:0,y:0};omitted.variant=2;
  assert.equal(N.planPartyMove(nav,sim.player,sim.pets,{x:18,y:10}).status,'invalid-party');
 }
}
{
 const nav=new N.Navigation(12,12,new Uint8Array(144)),sim=new N.Simulation(nav,{x:5,y:5},{x:5,y:5},{petCount:1});
 sim.player.serverSlot=0;sim.player.generation=0;sim.pet.serverSlot=3;sim.pet.generation=8;sim.pet.variant=0;
 // Channel0 blocked but channel1 free: native pet planning and simulation agree.
 nav.flags[6*12+5]=1;
 assert.equal(nav.findNative({x:5,y:5},{x:6,y:5},0).status,'blocked');
 assert.equal(nav.findNative({x:5,y:5},{x:6,y:5},1).status,'ok');
 assert.equal(sim.plan(sim.pet,{x:6,y:5}).status,'ok');finish(sim);assert.deepEqual(sim.pet.cell,{x:6,y:5});
 nav.flags[6*12+5]=0;nav.flags[7*12+5]=2;
 assert.equal(nav.findNative({x:6,y:5},{x:7,y:5},0).status,'ok');
 assert.equal(sim.plan(sim.pet,{x:7,y:5}).status,'blocked','mask2-only goal blocks pet, not owner');
 nav.flags[7*12+5]=0;sim.plan(sim.pet,{x:8,y:5});
 const updated=nav.flags.slice();updated[7*12+5]=2;nav.replaceCollision(updated);sim.collisionChanged();
 assert(sim.pet.route.every(p=>nav.walkable(p,1)),'collision replan stays on pet channel');
 finish(sim);assert.deepEqual(sim.pet.cell,{x:8,y:5});
 nav.flags.fill(2);assert.equal(N.planPartyMove(nav,sim.player,sim.pets,{x:9,y:5}).status,'party-blocked');
 nav.flags.fill(0);sim.player.segment={x:6,y:5};sim.player.route=[sim.player.segment];
 assert.deepEqual(N.planPartyMove(nav,sim.player,[],{x:9,y:5}).path[0],{x:6,y:5},'finish current edge before retarget');
}
const source=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');
const transport=fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8');
function harness(){
 const {nav,sim}=fixture(),elements=new Map(),sent=[];
 const ctx={N,nav,sim,window:{},liveMode:true,liveWorld:state.world,data:{map:'111'},activePartyMove:null,travelGeneration:0,marker:null,console,
  el:id=>{if(!elements.has(id))elements.set(id,{textContent:''});return elements.get(id)}};
 vm.createContext(ctx);vm.runInContext(transport,ctx);
 const live=new ctx.window.LiveConnection(()=>{},()=>{},()=>{});
 live.ready=true;live.epoch=341;live.generation=9;live.ownerRevision=1;live.slots=[0,1,2,3];live.collision={status:'active',current:{}};
 live.ownerPets=Object.fromEntries(sim.pets.map(a=>[`0:${a.serverSlot-1}`,{generation:a.generation,variant:0}]));
 live.motion=new Map([sim.player,...sim.pets].map(a=>[a.serverSlot,{generation:a.generation,motion_revision:1,cell:[a.cell.x,a.cell.y],target:[a.cell.x,a.cell.y]}]));
 live.targets=new Map([...live.motion].map(([slot,m])=>[slot,m.target]));
 live.post=async(path,body)=>{sent.push({path,body:JSON.parse(JSON.stringify(body))});return {}};
 ctx.live=live;
 vm.runInContext(source.slice(source.indexOf('function planMove('),source.indexOf('async function playReplay(')),ctx);
 return {ctx,sent,elements,live,nav,sim};
}
const plain=x=>JSON.parse(JSON.stringify(x));
const settle=()=>new Promise(setImmediate);
(async()=>{
 // The same transport and selection gate are used for the replacement.
 for(const fault of ['none','expired','focus','revision','actor','epoch','unknown','stopped','swap','rejected']){
  const h=harness(),{ctx,live,sim,sent}=h;
  let now=100,focus=true;
  ctx.location={origin:"offline"};ctx.performance={now:()=>now};ctx.document={hidden:false,hasFocus:()=>focus};
  live.collision.current.projection={epoch:live.epoch,entry_generation:42};
  const selection={mode:'all',epoch:live.epoch,entry_generation:42,revision:1,actors:[]};
  const stamp=JSON.stringify(selection);
  ctx.window.memberSelectionUI={snapshot:()=>selection};
  ctx.groundClick(goal,stamp);
  const move=ctx.activePartyMove;
  assert.ok(move?.manual);
  ctx.groundClick({x:175,y:128},stamp);
  ctx.groundClick({x:176,y:128},stamp);
  assert.equal(move.redirect.cell.x,176);
  ctx.reportMoveProgress();await settle();
  assert.equal(sent.length,1);
  ctx.reportMoveProgress();assert.equal(sent.length,1);
  for(const row of move.plan.actors){
   live.motion.get(row.slot).target=row.target;
   live.targets.set(row.slot,row.target);
  }
  live.pending.clear();applyPlan(sim,move.plan);
  if(fault==='expired')now+=851;
  if(fault==='focus')focus=false;
  if(fault==='revision')selection.revision++;
  if(fault==='actor')sim.pets[1].generation++;
  if(fault==='epoch')live.epoch++;
  if(fault==='unknown')live.movementUncertain={epoch:live.epoch};
  if(fault==='stopped')live.motion.get(0).target=[0,0];
  if(fault==='swap')live.pending=new Set();
  if(fault==='rejected')move.error=true;
  ctx.reportMoveProgress();ctx.reportMoveProgress();await settle();
  assert.equal(sent.length,fault==='none'?2:1,fault);
  if(fault==='none')assert.deepEqual(plain(ctx.activePartyMove.manual),{x:176,y:128});
  if(fault==='actor')assert.match(h.elements.get('status').textContent,/无法继续跟踪这次点击/);
  assert.equal(move.redirect,null);
 }
 {
  const {ctx,sent,live,sim,elements}=harness(),preview=ctx.planMove(goal);
  const command=ctx.command(goal);await settle();
  assert.deepEqual(plain(command),plain(preview));
  assert.deepEqual(sent,[{path:'/api/move',body:{epoch:341,actors:plain(preview.actors)}}]);
  assert.match(elements.get('status').textContent,/仅走到整队安全下一段/);
  assert.equal(ctx.moveProgress(),'pending');
  live.pending.clear();applyPlan(sim,command);assert.equal(ctx.moveProgress(),'reached');
  // A real stop packet rewrites both current and target, but cannot rewrite our intent.
  live.motion.set(2,{generation:2,motion_revision:2,cell:[175,126],target:[175,126]});
  assert.equal(ctx.moveProgress(),'stalled');ctx.reportMoveProgress();assert.match(elements.get('status').textContent,/停步但未到/);
  assert.equal(sent.length,1,'no implicit continuation or retry');
 }
 for(const invalidate of [h=>h.ctx.travelGeneration++,h=>h.live.epoch++,h=>h.live.generation++,h=>h.live.ready=false,h=>h.ctx.liveWorld={},h=>h.nav.replaceCollision(h.nav.flags),h=>h.nav.setNpcBlocks([]),h=>h.sim.pets[0].generation++,h=>h.live.ownerPets['0:0'].variant=1,h=>h.sim.pets.pop()]){
  const h=harness();h.ctx.command(goal);invalidate(h);await settle();
  assert.equal(h.ctx.moveProgress(),'invalidated');assert.equal(h.sent.length,1);
 }
 {
  const h=harness();h.nav.flags.fill(7);const before=JSON.stringify(h.sim);
  assert.notEqual(h.ctx.command(goal).status,'ok');assert.equal(h.sent.length,0);assert.equal(JSON.stringify(h.sim),before);
 }
 {
  const h=harness();h.sim.pets=h.sim.pets.filter(a=>a.serverSlot!==2);h.live.slots=[3,0,1];h.live.ownerPets['0:0'].variant=1;
  const plan=h.ctx.planMove(goal);assert.equal(plan.status,'ok');
  h.ctx.command(goal);await settle();
  assert.deepEqual(h.sent[0].body.actors,plan.actors);
  assert.deepEqual(plan.actors.map(a=>a.slot),[3,0]);
 }
 // The internal route guard checks the plan produced at the real send boundary.
 {
  const h=harness();let inspected=0;
  const refused=h.ctx.command(goal,{},null,plan=>{inspected++;assert.equal(plan.status,'ok');return false});
  assert.equal(refused.status,'invalidated');assert.equal(inspected,1);assert.equal(h.sent.length,0);
 }
 {
  const h=harness();h.live.movementUncertain={epoch:341};h.live.movementRecoveryMessage=()=> '移动结果待核对；不会重发';
  assert.equal(h.ctx.command(goal).status,'unconfirmed');assert.equal(h.sent.length,0);assert.match(h.elements.get('status').textContent,/待核对/);
 }
 // Execute the actual travel loop. An authoritative unexpected stop must end it
 // after one command, even when all four local actors look idle at safe targets.
 {
  const h=harness();let now=0;
  Object.assign(h.ctx,{requireRewardIdle(){},performance:{now:()=>now},talkToTeleporter(){throw Error('unexpected NPC request')},setTimeout(fn){
   now+=100;applyPlan(h.sim,h.ctx.activePartyMove.plan);h.live.pending.clear();
   h.live.motion.set(2,{generation:2,motion_revision:2,cell:[175,126],target:[175,126]});fn();
  }});
  h.ctx.document={hidden:false};
  vm.runInContext(source.slice(source.indexOf('const WALK_FRAME_LIMIT_MS='),source.indexOf('let dailyWalking=')),h.ctx);h.ctx.recordWalkFrame();
  await assert.rejects(h.ctx.travelToTeleporter(true),/本段未到/);assert.equal(h.sent.length,1);
 }
 console.log('Party navigation: archived fifth segment, two-part arrival, native channels, all sparse subsets/variant1, production preview/body, cancellation/context changes and stopped travel passed');
})().catch(e=>{console.error(e);process.exitCode=1});
