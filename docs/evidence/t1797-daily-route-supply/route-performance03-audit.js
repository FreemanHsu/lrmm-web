// Frozen local input only. No network, browser, process-state or source writes.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const repo=path.resolve(__dirname,'../../..'),source=path.join(repo,'var/daily-loop/route-timeout03/state.json');
const N=require(path.join(repo,'web/navigation.js')),C=require(path.join(repo,'web/map-collision.js')),D=require(path.join(repo,'web/daily-route.js'));
const raw=fs.readFileSync(source),state=JSON.parse(raw),dataPath=path.join(repo,`web/maps/${state.map}/world.json`),data=JSON.parse(fs.readFileSync(dataPath,'utf8'));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function hydrate(staticBytes=false){
 const projection=staticBytes?{...state.world.map_collision,flags_b64:data.flags_b64,metadata_b64:data.metadata_b64}:state.world.map_collision;
 const collision=C.decode(projection,data,state.epoch),nav=new N.Navigation(256,256,collision.flags);nav.replaceCollision(collision.flags);
 const latest=structuredClone(state.latest).sort((a,b)=>a.slot-b.slot),point=a=>({x:a[0],y:a[1]}),sim=new N.Simulation(nav,point(latest[0].cell),point((latest[1]||latest[0]).cell),{petCount:latest.length-1});
 for(const [i,u] of latest.entries()){
  const a=[sim.player,...sim.pets][i];Object.assign(a,{serverSlot:u.slot,generation:u.generation,motionRevision:u.motion_revision??0,
   budget:u.budget,storedBudget:u.budget,deadline:u.deadline});
  sim.plan(a,point(u.target));
  for(let t=0;t<Math.min(300000,Math.max(0,state.bridge_ms-u.received_ms));t+=25)sim.move(a);
 }
 const live={ready:state.ready,epoch:state.epoch,generation:2,entryGeneration:state.entry_generation,pending:new Set(),movingPost:false,
  collision:{status:'active',current:collision},motion:new Map(latest.map(u=>[u.slot,u])),slots:latest.map(u=>u.slot),
  ownerPets:structuredClone(state.world.pets),ownerRevision:state.world.pet_roster_revision};
 return {live,world:structuredClone(state.world),data,nav,sim,collision};
}
function run(instrument,staticBytes=false){
 const f=hydrate(staticBytes),e=D.edge(state.map,'057'),before=JSON.stringify([...f.live.motion]),stats={find:{calls:0,ms:0,visited:0,by_start:{}},findNative:{calls:0,ms:0,visited:0}},saved={};
 if(instrument)for(const method of ['find','findNative']){
  saved[method]=N.Navigation.prototype[method];N.Navigation.prototype[method]=function(start,goal,...args){
   const began=performance.now(),result=saved[method].call(this,start,goal,...args),ms=performance.now()-began,s=stats[method];
   s.calls++;s.ms+=ms;s.visited+=result.visited||0;
   if(method==='find'){
    const key=start.x+','+start.y,row=s.by_start[key]||(s.by_start[key]={calls:0,ms:0,visited:0,statuses:{}});
    row.calls++;row.ms+=ms;row.visited+=result.visited||0;row.statuses[result.status]=(row.statuses[result.status]||0)+1;
   }
   return result;
  };
 }
 let p,ms;
 try{const began=performance.now();p=D.plan(f,e);ms=performance.now()-began}
 finally{if(instrument)for(const method of Object.keys(saved))N.Navigation.prototype[method]=saved[method]}
 const out={instrumented:instrument,collision_input:staticBytes?'synthetic static-resource comparison':'frozen actual projection',plan_ms:ms,status:p.status,reason:p.reason,goal:p.goal,remaining:p.remaining,previousRemaining:p.previousRemaining,
  local_cell:f.sim.player.cell,local_action:f.sim.player.action,local_route_length:f.sim.player.route.length,
  reported_C:f.live.motion.get(0).cell,reported_T:f.live.motion.get(0).target,raw_motion_unchanged:JSON.stringify([...f.live.motion])===before};
 if(p.status==='ok'){
  const began=performance.now(),actual=N.planPartyMove(f.nav,f.sim.player,f.sim.pets,p.goal,{route:'native',maxSteps:8,maxNativeSteps:9});
  out.valid=D.valid(f,p,actual);out.actual_and_valid_ms=performance.now()-began;out.actual_local_path=actual.path;
  out.actual_reported_path=f.nav.findNative({x:out.reported_C[0],y:out.reported_C[1]},p.goal).path;
 }
 if(instrument)out.profile=stats;
 return out;
}
const results=[];
for(let i=0;i<4;i++){const r=run(i===3);results.push(r);console.error(`run ${i+1}: ${r.plan_ms.toFixed(2)} ms ${r.status}`)}
const comparison=run(true,true);console.error(`static comparison: ${comparison.plan_ms.toFixed(2)} ms ${comparison.status}`);
console.log(JSON.stringify({scope:'offline frozen state hydrate; no C=T rewrite; same shared pure module; no live proof',
 sources:{state:{path:path.relative(repo,source),sha256:sha(raw)},module:{path:'web/daily-route.js',sha256:sha(fs.readFileSync(path.join(repo,'web/daily-route.js')))},
  navigation:{path:'web/navigation.js',sha256:sha(fs.readFileSync(path.join(repo,'web/navigation.js')))},data:{path:path.relative(repo,dataPath),sha256:sha(fs.readFileSync(dataPath))}},
 frozen:{map:state.map,epoch:state.epoch,entry_generation:state.entry_generation,bridge_elapsed_ms:state.bridge_ms-state.latest[0].received_ms},results,comparison},null,2));
