'use strict';
// Pure production planners on synthetic collision grids; no transport/arrival simulation.
const assert=require('node:assert/strict');
const N=require('../../web/src/world/navigation.js');
function fixture(){
 const nav=new N.Navigation(24,24,new Uint8Array(24*24));
 const sim=new N.Simulation(nav,{x:3,y:3},{x:3,y:3});
 const actors=[sim.player,...sim.pets];
 actors.forEach((a,i)=>{a.serverSlot=i;a.generation=i;a.variant=0;a.cell={x:3+i,y:3}});
 return {nav,sim,actors};
}
const goal={x:10,y:10};
function failed(plan,status){
 assert.notEqual(plan.status,'ok');if(status)assert.equal(plan.status,status);
 assert.deepEqual(plan.actors,[]);assert.deepEqual(plan.targets,[]);assert.deepEqual(plan.path,[]);assert.deepEqual(plan.paths,[]);
}
// All 11 legal subsets, including pet-only, sparse slots and all four.
for(const slots of [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3],[0,1,2],[0,1,3],[0,2,3],[1,2,3],[0,1,2,3]]){
 const {nav,sim,actors}=fixture(),chosen=slots.map(s=>actors[s]),before=JSON.stringify(sim);
 const plan=N.planSubsetMove(nav,chosen,goal);
 assert.equal(plan.status,'ok');assert.equal(plan.subset,true);
 const expected=slots.map((s,i)=>i?[goal.x+s-2,goal.y+((s-1)&1)]:[goal.x,goal.y]);
 assert.deepEqual(plan.targets,expected);
 assert.deepEqual(plan.actors,slots.map((s,i)=>({slot:s,generation:s,target:expected[i]})));
 assert.deepEqual(plan.path,plan.paths[0]);assert.deepEqual(plan.target,goal);
 plan.paths.forEach((path,i)=>{assert.deepEqual(path[0],chosen[i].cell);assert.deepEqual(path.at(-1),{x:expected[i][0],y:expected[i][1]})});
 assert.equal(plan.shortened,false);assert.equal(plan.remaining,0);assert.equal(plan.routeStatus,'ok');
 assert.equal(JSON.stringify(sim),before,'no actor motion or input mutation');
 plan.actors[0].target[0]=200;plan.path[0].x=200;plan.requested.x=200;
 assert.equal(JSON.stringify(sim),before,'returned coordinates do not alias actor state');assert.deepEqual(goal,{x:10,y:10});
}
{
 const {nav,actors}=fixture();
 for(const selected of [null,{},[],[actors[0]],actors.concat(actors[0]),[actors[1],actors[0]],[actors[0],actors[0]],[actors[0],null]])failed(N.planSubsetMove(nav,selected,goal),'invalid-party');
 for(const patch of [{serverSlot:true},{serverSlot:4},{serverSlot:1.5},{generation:true},{generation:-1},{generation:0},{generation:Number.MAX_SAFE_INTEGER+1},{variant:1},{variant:2},{variant:false},{cell:{x:1.5,y:3}},{cell:{x:true,y:3}},{cell:null},{segment:{x:4,y:4},route:[]}])failed(N.planSubsetMove(nav,[actors[0],{...actors[1],...patch}],goal),'invalid-party');
 for(const target of [null,{},[1,2],{x:true,y:2},{x:-1,y:2},{x:256,y:2},{x:1.5,y:2},{x:24,y:2}])failed(N.planSubsetMove(nav,actors.slice(0,2),target),'blocked');
 for(const options of [null,[],{route:'unknown'},{maxSteps:NaN},{maxSteps:-1},{maxSteps:2.5},{maxSteps:true},{maxNativeSteps:-1}])failed(N.planSubsetMove(nav,actors,goal,options),'invalid-options');
}
{
 const {nav,actors}=fixture(),chosen=[actors[0],actors[3]];
 // Owner channel 0 ignores bit 1; pet channel 1 ignores bit 0.
 nav.flags[10*24+10]=2;nav.flags[11*24+10]=1;
 const plan=N.planSubsetMove(nav,chosen,goal);assert.equal(plan.status,'ok');
 assert.deepEqual(plan.targets,[[10,10],[11,10]]);
 nav.flags[11*24+10]=2;failed(N.planSubsetMove(nav,chosen,goal),'blocked');
 nav.flags.fill(0);nav.flags[10*24+10]=1;failed(N.planSubsetMove(nav,chosen,goal),'blocked');
 // A selected pet with blocked actual start fails even if owner could move.
 nav.flags.fill(0);nav.flags[6*24+3]=2;failed(N.planSubsetMove(nav,chosen,goal),'blocked');
}
{
 const {nav,actors}=fixture();
 // No clamping when the formation extends beyond map or u8 boundaries.
 failed(N.planSubsetMove(nav,[actors[0],actors[3]],{x:23,y:10}),'blocked');
 failed(N.planSubsetMove(nav,[actors[0],actors[1]],{x:0,y:10}),'blocked');
 const large=new N.Navigation(257,257,new Uint8Array(257*257));
 failed(N.planSubsetMove(large,[actors[0],actors[3]],{x:255,y:10}),'blocked');
 // Native and A* candidates keep separate per-member limits, never scaled by count.
 for(const route of ['native','astar']){
  for(const options of [{route,maxSteps:2},{route,maxNativeSteps:2}]){
   assert.equal(N.planActorMove(nav,actors[0],goal,options).shortened,true);
   failed(N.planSubsetMove(nav,actors,goal,options),'formation-blocked');
  }
  const plan=N.planSubsetMove(nav,actors,goal,{route,maxSteps:8,maxNativeSteps:8});
  assert.equal(plan.status,'ok');assert(plan.paths.every(path=>path.length-1<=8));
 }
 // Primary can fit while a distant secondary exceeds the exact same budget.
 actors[0].cell={x:9,y:10};actors[3].cell={x:1,y:1};
 failed(N.planSubsetMove(nav,[actors[0],actors[3]],goal,{maxSteps:2,maxNativeSteps:2}),'formation-blocked');
 // Finish an in-flight edge using the established motion reference.
 actors[3].cell={x:9,y:10};actors[0].segment={x:10,y:10};actors[0].route=[actors[0].segment];
 const moving=N.planSubsetMove(nav,[actors[0],actors[3]],goal,{maxSteps:2,maxNativeSteps:2});
 assert.equal(moving.status,'ok');assert.deepEqual(moving.path,[goal]);
}
{
 const {nav,actors}=fixture();
 // A native route can make progress then stall; partial success is still rejected.
 for(let y=0;y<24;y++)nav.flags[7*24+y]=3;
 const one=N.planActorMove(nav,actors[0],goal);
 assert.equal(one.status,'ok');assert.equal(one.shortened,true);assert.equal(one.routeStatus,'stalled');
 failed(N.planSubsetMove(nav,[actors[0],actors[1]],goal),'formation-blocked');
}
{
 const {nav,sim,actors}=fixture();
 const all=N.planPartyMove(nav,sim.player,sim.pets,goal),single=N.planActorMove(nav,actors[2],goal);
 N.planSubsetMove(nav,actors,goal);
 assert.deepEqual(N.planPartyMove(nav,sim.player,sim.pets,goal),all);
 assert.deepEqual(N.planActorMove(nav,actors[2],goal),single);
 assert.equal(single.single,true);assert.equal(all.subset,undefined);
}
console.log('Subset navigation: 11 subsets, strict identities, formation/channel/bounds, per-member limits, stalled routes, purity and old all/single regression passed');
