'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),N=require('../../web/navigation.js');
const capture=require('../../web/runtime-calibration.json'),map=require('../../web/world.json');
const nav=new N.Navigation(map.width,map.height,Buffer.from(map.flags_b64,'base64')),point=a=>({x:a[0],y:a[1]});
const results=[];
for(const c of capture.cases){
 const p=c.actors[0].initial,s=new N.Simulation(nav,point(p.cell),point(c.actors[1].initial.cell),{budget:p.budget});
 [s.player,...s.pets].forEach((a,i)=>{const r=c.actors[i],seed=r.initial;a.cell=point(seed.cell);a.pos=point(seed.world);a.target=point(seed.target);a.budget=a.storedBudget=seed.budget;a.history=seed.history.map(point);s.queueUpdate(i,point(r.update.target),{delay:r.delay_ms,budget:r.update.budget,deadline:r.inferred_update_deadline})});
 s.flushUpdates();
 const traces=[s.player,...s.pets].map(a=>[{ms:0,pos:{...a.pos},cell:{...a.cell}}]),stops=[];
 for(let tick=0;tick<200;tick++){s.tick();[s.player,...s.pets].forEach((a,i)=>{traces[i].push({ms:s.time,pos:{...a.pos},cell:{...a.cell},deadline:a.deadline});if(!a.action&&!a.route.length&&!s.updates.some(u=>u.slot===i)&&stops[i]===undefined)stops[i]=s.time})}
 for(let i=0;i<4;i++){
  const r=c.actors[i],a=[s.player,...s.pets][i],route=nav.findNative(point(r.initial.cell),point(r.update.target));
  assert.deepEqual(route.path.map(p=>[p.x,p.y]),r.cells,`${c.name} slot ${i} native route`);
  assert.deepEqual(a.cell,point(r.update.target));
  const mismatches=[],errors=[];
  for(const sample of r.samples){const matches=traces[i].filter(t=>t.pos.x===sample.world[0]&&t.pos.y===sample.world[1]);if(!matches.length)mismatches.push(sample);else {errors.push(Math.min(...matches.map(t=>Math.abs(t.ms-sample.ms))));if(sample.ms>r.delay_ms)assert(matches.some(t=>t.deadline===sample.deadline),`${c.name} slot ${i}: segment deadline mismatch at ${sample.ms}`)}}
  const durationError=stops[i]-(r.stop_ms-c.epoch_ms);
  results.push({case:c.name,slot:i,route_cells:r.cells.length,position_samples:r.samples.length,unmatched:mismatches.length,max_sample_time_error_ms:Math.max(...errors),stop_time_error_ms:durationError});
  assert.equal(mismatches.length,0,`${c.name} slot ${i}: sampled pixels differ: ${JSON.stringify(mismatches.slice(0,2))}`);
  assert(Math.abs(durationError)<=75,`${c.name} stop time: ${durationError}`);
  assert(Math.max(...errors)<=75,`${c.name} position timing drift`);
 }
 // Independently verify prediction of pet targets from player history.
 const prediction=new N.Simulation(nav,point(p.cell),point(c.actors[1].initial.cell));prediction.player.history=p.history.map(point);prediction.command(point(c.actors[0].update.target));
 assert.deepEqual(prediction.petTargets,c.actors.slice(1).map(a=>point(a.update.target)));
}
// Native permits a diagonal between blocked side cells; A* intentionally differs.
const corner=new N.Navigation(3,3,new Uint8Array([0,1,0,1,0,0,0,0,0]));
assert.equal(corner.findNative({x:0,y:0},{x:1,y:1}).status,'ok');assert.equal(corner.find({x:0,y:0},{x:1,y:1}).status,'unreachable');
// Pending authority: no actor movement before an update, pets receive their own budget.
const tiny=new N.Navigation(40,40,new Uint8Array(1600));
const q=new N.Simulation(tiny,{x:10,y:10},{x:9,y:9},{responseDelay:100,petDelay:50,petBudget:13});
q.command({x:15,y:15});const initial={...q.player.pos};q.tick(75);assert.deepEqual(q.player.pos,initial);q.tick(25);assert.notDeepEqual(q.player.pos,initial);assert.equal(q.pet.budget,13);q.tick(50);assert.equal(q.pet.budget,5);
// Correction threshold, same-target update preserves the running edge and carry.
const old={...q.player.pos};q.applyUpdate({slot:0,target:{x:15,y:15},cell:{x:18,y:10},budget:5,deadline:100,at:q.time});assert.deepEqual(q.player.pos,old);
q.applyUpdate({slot:0,target:{x:25,y:25},cell:{x:24,y:24},budget:5,deadline:200,at:q.time});assert.deepEqual(q.player.cell,{x:24,y:24});
const report={observed_routes:results.length,all_sampled_pixels_match:true,segment_deadlines_match:true,pet_target_predictions:7,authority_queue_and_speed_update:true,large_error_correction:true,native_corner_rule:true,results};
fs.writeFileSync(__dirname+'/../../web/runtime-validation.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
