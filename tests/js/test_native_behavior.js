'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),N=require('../../web/navigation.js');
const nav=new N.Navigation(40,40,new Uint8Array(1600));
// Tick 1 ends with error 32 (equality does not advance Y); tick 2 starts at dx=28, dy=15.
// Fixed traces hand-transcribed from the strict > comparisons in 0x4507a0.
const step=new N.Simulation(nav,{x:10,y:10},{x:9,y:10},{petCount:1,budget:4});
step.command({x:10,y:11});const origin={...step.player.pos},trace=[];
for(let i=0;i<3;i++){step.tick();trace.push([step.player.pos.x-origin.x,step.player.pos.y-origin.y])}
assert.deepEqual(trace,[[4,1],[8,4],[12,6]]);
// One horizontal grid-diagonal is 64 major-axis pixels; budget 12 takes six ticks.
const fast=new N.Simulation(nav,{x:10,y:10},{x:9,y:9},{budget:12});fast.command({x:12,y:12});
for(let i=0;i<5;i++)fast.tick();assert.deepEqual(fast.player.cell,{x:10,y:10});
fast.tick();assert.deepEqual(fast.player.cell,{x:11,y:11});assert.equal(fast.player.carry,8);
const x=fast.player.pos.x;fast.tick();assert.equal(fast.player.pos.x-x,20);
// Stable stop formation for all eight directions, at both budgets.
let formations=0;
for(const budget of [4,12])for(const [dx,dy] of [[-1,1],[0,1],[1,1],[1,0],[1,-1],[0,-1],[-1,-1],[-1,0]]){
 const s=new N.Simulation(nav,{x:20,y:20},{x:19,y:20},{budget}),goal={x:20+dx*7,y:20+dy*7};
 s.command(goal);for(let i=0;i<400;i++)s.tick();assert.deepEqual(s.player.cell,goal);
 s.pets.forEach((p,i)=>{assert.deepEqual(p.cell,{x:goal.x-dx*(i+1),y:goal.y-dy*(i+1)});assert.equal(p.route.length,0);assert.equal(p.action,0)});
 const settled=JSON.stringify(s.pets.map(a=>a.pos));for(let i=0;i<40;i++)s.tick();assert.equal(JSON.stringify(s.pets.map(a=>a.pos)),settled);
 // Short reverse route supplements targets using the actual departure history.
 const previous=s.player.history.map(c=>({...c}));const one={x:goal.x-dx,y:goal.y-dy};s.command(one);
 assert.deepEqual(s.petTargets,[goal,previous[0],previous[1]]);
 for(let i=0;i<100;i++)s.tick();assert.deepEqual(s.player.cell,one);formations++;
}
// Timing is invariant to frame batching; partial ticks never move.
const a=new N.Simulation(nav,{x:10,y:10},{x:9,y:9}),b=new N.Simulation(nav,{x:10,y:10},{x:9,y:9});
a.command({x:20,y:18});b.command({x:20,y:18});a.tick(999);for(let i=0;i<999;i++)b.tick(1);assert.deepEqual(a.player,b.player);
const pos={...a.player.pos};a.tick(0);assert.deepEqual(a.player.pos,pos);
const d=JSON.parse(fs.readFileSync(__dirname+'/../../web/world.json')),tree=d.objects[506],t=d.textures[tree.texture];
assert(tree.fade_enabled);assert.equal(N.objectOpacity(tree,t,N.gridToWorld(57,107)),128/255);assert.equal(N.objectOpacity(tree,t,N.gridToWorld(54,110)),1);
for(const p of [{x:tree.x+t.dx,y:800},{x:tree.x+t.dx+t.w,y:800},{x:5280,y:tree.y},{x:5280,y:tree.y+t.dy}])assert.equal(N.objectOpacity(tree,t,p),1);
assert.equal(N.objectOpacity({...tree,fade_enabled:false},t,N.gridToWorld(57,107)),1);
const other=JSON.parse(fs.readFileSync(__dirname+'/../../web/maps/111/world.json'));assert(other.objects.every(o=>!o.fade_enabled));
const report={integer_trace:trace,carry_boundary:true,formation_cases:formations,short_reverse_history:true,fixed_tick_batching:true,tree_506_fades_behind_only:true,strict_fade_boundaries:true,map_111_no_fade_flags:true};
fs.writeFileSync(__dirname+'/../../web/native-behavior-validation.json',JSON.stringify(report,null,2));console.log(report);
