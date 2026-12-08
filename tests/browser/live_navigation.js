// Bounded route planning only; server motion remains authoritative.

const fs=require('fs'),{Navigation,Simulation}=require('../../web/navigation.js');
const v=JSON.parse(fs.readFileSync(0,'utf8')),nav=new Navigation(v.width,v.height,Buffer.from(v.flags,'base64'));
const p=c=>({x:c[0],y:c[1]}),arr=c=>[c.x,c.y],same=(a,b)=>a.x===b.x&&a.y===b.y;
const allowed=c=>c.x>=Math.max(0,Math.min(v.motion.cell[0],v.goal[0])-16)&&c.x<=Math.min(v.width-1,Math.max(v.motion.cell[0],v.goal[0])+16)&&c.y>=Math.max(0,Math.min(v.motion.cell[1],v.goal[1])-16)&&c.y<=Math.min(v.height-1,Math.max(v.motion.cell[1],v.goal[1])+16),dist=(a,b)=>Math.max(Math.abs(a.x-b.x),Math.abs(a.y-b.y));
const m=v.motion,start=p(m.cell),old=p(m.target),goal=p(v.goal);
const prior=nav.findNative(start,old);
if(prior.status!=='ok'||!prior.path.every(allowed))throw Error('Unbounded reported route');
const sim=new Simulation(nav,start,start,{budget:m.budget,petCount:0});
sim.serverClock=()=>((m.deadline||0)+sim.time)>>>0;
sim.applyUpdate({slot:0,cell:start,target:old,budget:m.budget,deadline:m.deadline||0,at:0});
sim.tick(Math.min(12000,v.elapsed_ms));
const reference=sim.player.segment||sim.player.cell,at=sim.time;
while(sim.player.route.length&&sim.time-at<12000)sim.tick(25);
if(sim.player.route.length)throw Error('Unbounded pacing estimate');
const info={planning_cell:arr(reference),elapsed_ms:v.elapsed_ms,remaining_ms:sim.time-at,
 reported_cell:m.cell,reported_target:m.target,reported_path:prior.path.map(arr),position_source:'simulation_reference_only'};
if(v.pacing){process.stdout.write(JSON.stringify(info));process.exit(0)}
let paths=[];
for(let d=3;d<=15;d++)for(let x=goal.x-d;x<=goal.x+d;x++)for(let y=goal.y-d;y<=goal.y+d;y++){
 if(Math.max(Math.abs(x-goal.x),Math.abs(y-goal.y))!==d)continue;
 const target={x,y};if(!allowed(target)||!nav.walkable(target))continue;
 const path=nav.find(reference,target);if(path.status==='ok'&&path.path.every(allowed))paths.push(path.path);
}
paths.sort((a,b)=>a.length-b.length);let result=null;
for(const path of paths){for(let i=Math.min(12,path.length-1);i>0;i--){
 const target=path[i];
 // A target on the last reported route may already be the server's current cell.
 if(prior.path.some(c=>same(c,target))||dist(old,goal)>6&&dist(target,goal)>=dist(old,goal))continue;
 const native=nav.findNative(reference,target),reported=nav.findNative(start,target);
 if(native.status==='ok'&&native.path.length<=17&&native.path.every(allowed)
   &&reported.status==='ok'&&reported.path.length<=49&&reported.path.every(allowed)){
  result={...info,target:arr(target),path:native.path.map(arr),request_path_from_reported:reported.path.map(arr)};break;
 }
}if(result)break;}
if(!result)throw Error('No bounded forward or lateral route');process.stdout.write(JSON.stringify(result));
