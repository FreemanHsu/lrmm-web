'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs');
const N=require('../../web/navigation.js'),data=JSON.parse(fs.readFileSync(__dirname+'/../../web/world.json'));
const nav=new N.Navigation(data.width,data.height,Buffer.from(data.flags_b64,'base64'));
for(let x=0;x<256;x++)for(let y=0;y<256;y++){const p=N.gridToWorld(x,y);assert.deepEqual(N.worldToGrid(p.x,p.y),{x,y})}
const tiny=new N.Navigation(3,3,new Uint8Array([0,1,0,1,0,0,0,0,0]));
assert.equal(tiny.find({x:0,y:0},{x:1,y:1}).status,'unreachable');
assert.equal(tiny.find({x:0,y:0},{x:1,y:0}).status,'blocked');
assert.equal(tiny.find({x:0,y:0},{x:-1,y:0}).status,'blocked');
assert.deepEqual(nav.find({x:101,y:85},{x:101,y:85}).path,[{x:101,y:85}]);
let checkedEdges=0,successful=0,seed=1729;
function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
for(let i=0;i<30;i++){
 const start={x:101,y:85},goal={x:80+Math.floor(random()*45),y:65+Math.floor(random()*45)},r=nav.find(start,goal);
 if(r.status!=='ok')continue;successful++;assert.deepEqual(r.path.at(-1),goal);
 for(let j=1;j<r.path.length;j++){assert(nav.edge(r.path[j-1],r.path[j]));checkedEdges++}
}
assert(successful>=5);
const sim=new N.Simulation(nav,{x:101,y:85},{x:99,y:85},{budget:4,planner:'astar'});
let goal=null;
for(let x=90;x<115&&!goal;x++)for(let y=75;y<100;y++){const r=nav.find(sim.player.cell,{x,y});if(r.status==='ok'&&r.path.length>14){goal={x,y};break}}
assert(goal);assert.equal(sim.command(goal).status,'ok');
let samples=0,maxPlayerStep=0,maxPetStep=0;
function tick(){const before={...sim.player.pos},petBefore={...sim.pet.pos},playerLimit=sim.player.budget+sim.player.carry,petLimit=sim.pet.budget+sim.pet.carry;sim.tick();const a=N.distance(before,sim.player.pos),b=N.distance(petBefore,sim.pet.pos);maxPlayerStep=Math.max(a,maxPlayerStep);maxPetStep=Math.max(b,maxPetStep);assert(a<=Math.SQRT2*playerLimit+0.000001);assert(b<=Math.SQRT2*petLimit+0.000001);for(const actor of [sim.player,...sim.pets]){assert(nav.walkable(N.worldToGrid(actor.pos.x,actor.pos.y)));let last=actor.cell;for(const node of actor.route){assert(nav.edge(last,node));last=node}}samples++}
for(let i=0;i<17;i++)tick();
const before={...sim.player.pos};assert.equal(sim.command({x:102,y:85}).status,'ok');assert.deepEqual(sim.player.pos,before);
const previous=JSON.stringify(sim.player.route);assert.equal(sim.command({x:-1,y:0}).status,'blocked');assert.equal(JSON.stringify(sim.player.route),previous);
sim.command(goal);
for(let i=0;i<4000&&(sim.player.route.length||sim.pet.route.length||N.distance(sim.player.cell,sim.pet.cell)>2);i++)tick();
assert.deepEqual(sim.player.cell,goal);assert.equal(sim.player.route.length,0);assert.equal(sim.pet.route.length,0);assert(N.distance(sim.player.cell,sim.pet.cell)<=2);assert.equal(sim.player.action,0);assert.equal(sim.pet.action,0);
const settled=JSON.stringify(sim.pet.pos),replans=sim.replans;for(let i=0;i<200;i++)tick();assert.equal(JSON.stringify(sim.pet.pos),settled);assert.equal(sim.replans,replans);
const report={projection_roundtrips:65536,synthetic_corner_cut_rejected:true,unreachable_rejected:true,map_paths:successful,checked_edges:checkedEdges,movement_samples:samples,max_player_step_px:maxPlayerStep,max_pet_step_px:maxPetStep,mid_edge_retarget_no_snap:true,blocked_command_retains_route:true,pet_settles_without_jitter:true,goal};
fs.writeFileSync(__dirname+'/../../web/navigation-validation.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
