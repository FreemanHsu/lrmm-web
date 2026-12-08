'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),crypto=require('node:crypto');
const N=require('../../web/navigation.js');
const reports=[];
for(const file of ['world.json','maps/111/world.json','maps/112/world.json','maps/130/world.json','maps/003/world.json','maps/017/world.json','maps/059/world.json','maps/023/world.json']){
 const d=JSON.parse(fs.readFileSync(__dirname+'/../../web/'+file)),flags=Buffer.from(d.flags_b64,'base64'),nav=new N.Navigation(d.width,d.height,flags);
 const start={x:d.spawn[0],y:d.spawn[1]},pet={x:d.pet_spawn[0],y:d.pet_spawn[1]};assert(nav.walkable(start));assert(nav.walkable(pet));
 // Independent breadth-first reachability, including the diagonal corner constraint.
 const seen=new Uint8Array(flags.length),queue=[start];seen[start.x*d.height+start.y]=1;
 const free=(x,y)=>x>=0&&y>=0&&x<d.width&&y<d.height&&!(flags[x*d.height+y]&1);
 for(let i=0;i<queue.length;i++){const a=queue[i];for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){
  const x=a.x+dx,y=a.y+dy;if(!(dx||dy)||!free(x,y)||(dx&&dy&&(!free(a.x+dx,a.y)||!free(a.x,a.y+dy))))continue;
  const id=x*d.height+y;if(!seen[id]){seen[id]=1;queue.push({x,y})}
 }}
 let edges=0,paths=0,seed=111057;const times=[];
 for(let i=0;i<48;i++){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;const goal=queue[seed%queue.length],r=nav.find(start,goal);assert.equal(r.status,'ok');assert.deepEqual(r.path.at(-1),goal);
  for(let j=1;j<r.path.length;j++){assert(nav.edge(r.path[j-1],r.path[j]));edges++}paths++;
  if(i<4){const sim=new N.Simulation(nav,start,pet,{budget:4,planner:'astar'});sim.command(goal);let samples=0;
   for(;samples<30000;samples++){sim.tick();for(const a of [sim.player,...sim.pets]){assert(free(...Object.values(N.worldToGrid(a.pos.x,a.pos.y))));}
    if(!sim.player.route.length&&sim.pets.every(p=>!p.route.length)&&N.distance(sim.player.cell,sim.pet.cell)<=2)break;
   }
   assert(samples<30000);assert.deepEqual(sim.player.cell,goal);const stopped=JSON.stringify(sim.pet.pos);for(let j=0;j<200;j++)sim.tick();assert.equal(JSON.stringify(sim.pet.pos),stopped);times.push(samples*25);
  }
 }
 let isolated=0;
 for(let i=0;i<flags.length;i++)if(!(flags[i]&1)&&!seen[i]){assert.equal(nav.find(start,nav.cell(i)).status,'unreachable');isolated++;break}
 const flagOne=flags.indexOf(1);if(flagOne>=0)assert.equal(nav.find(start,nav.cell(flagOne)).status,'blocked');
 reports.push({map:d.map,reachable_component:queue.length,paths,checked_edges:edges,follow_routes:times.length,follow_simulated_ms:times,disconnected_case:!!isolated,single_channel_block_checked:flagOne>=0});
}
const report={navigation_sha256:crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/../../web/navigation.js')).digest('hex'),map_specific_navigation_rules:0,maps:reports};
fs.writeFileSync(__dirname+'/../../web/multimap-navigation-validation.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
