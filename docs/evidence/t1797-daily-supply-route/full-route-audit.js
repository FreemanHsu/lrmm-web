// Pure offline feasibility only. No transport, server snapshot, or simulated server ACK.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const repo=path.resolve(__dirname,'../../..'),D=require(path.join(repo,'web/daily-route.js')),
 N=require(path.join(repo,'web/navigation.js')),C=require(path.join(repo,'web/map-collision.js'));
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function frame(map,start){
 const resource=path.join(repo,'web',map==='057'?'world.json':`maps/${map}/world.json`),data=JSON.parse(fs.readFileSync(resource,'utf8'));
 const flags=Uint8Array.from(Buffer.from(data.flags_b64,'base64')),metadata=Uint8Array.from(Buffer.from(data.metadata_b64,'base64'));
 const projection={schema:1,status:'active',map,epoch:10,entry_generation:3,revision:0,profile:C.PROFILE,map_sha256:C.resource(data),
  width:256,height:256,initial_list_observed:false,complete:false,scope:C.SCOPE};
 const collision={projection,flags,metadata},nav=new N.Navigation(256,256,flags);nav.replaceCollision(flags);
 const sim=new N.Simulation(nav,start,start,{petCount:0});sim.player.serverSlot=0;sim.player.generation=0;
 const live={ready:true,epoch:10,generation:2,collision:{status:'active',current:collision},pending:new Map(),movingPost:false,slots:[0],
  motion:new Map([[0,{generation:0,motion_revision:1,cell:[start.x,start.y],target:[start.x,start.y]}]]),ownerPets:{},ownerRevision:1};
 const world={map,player:{entity_id:22,type:0,name:'offline-full-route-fixture',hp:100,status:0},owner_motion_eligibility:{epoch:10,entry_generation:3}};
 return {live,world,data,nav,sim,collision,resource,resource_sha256:hash(resource)};
}
function simulate(map,destination,start,planner=D){
 const f=frame(map,start),edge=planner.edge(map,destination),a=f.sim.player,m=f.live.motion.get(0),segments=[],seen=new Map();
 let result='segment-limit',reason=null;
 for(let i=0;i<=64;i++){
  const began=performance.now(),p=planner.plan(f,edge),ms=performance.now()-began;
  const row={index:i,local:{...a.cell},reported_C:[...m.cell],reported_T:[...m.target],motion_revision:m.motion_revision,
   status:p.status,reason:p.reason,goal:p.goal,plan_ms:Number(ms.toFixed(3))};
  segments.push(row);
  if(p.status==='at-exit'){result='at-exit';break}
  if(p.status!=='ok'){result=p.status;reason=p.reason;break}
  if(i===64)break;
  const actual=N.planPartyMove(f.nav,a,[],p.goal,{route:'native',maxSteps:8,maxNativeSteps:9});
  row.valid=planner.valid(f,p,actual);row.path=actual.path;
  row.local_native=f.nav.findNative(a.cell,p.goal).status;
  row.reported_native=f.nav.findNative({x:m.cell[0],y:m.cell[1]},p.goal).status;
  if(!row.valid){result='preflight-invalid';break}
  const key=p.goal.x+','+p.goal.y,count=(seen.get(key)||0)+1;seen.set(key,count);
  if(count>2){result='short-loop';reason=key;break}
  // Advance only the SYNTHETIC local actor through its planned path. The reported
  // C remains this segment's start, and T is its target; never relabel C as T.
  const prior={...a.cell};
  for(const cell of actual.path.slice(0,-1)){a.history.unshift({...cell});a.history.length=3}
  a.cell={...p.goal};a.target={...p.goal};a.pos=N.gridToWorld(a.cell.x,a.cell.y);
  a.route=[];a.segment=null;a.action=0;a.motionRevision=m.motion_revision+1;
  m.cell=[prior.x,prior.y];m.target=[p.goal.x,p.goal.y];m.motion_revision++;
 }
 return {map,to:edge.to,destination,start,resource:path.relative(repo,f.resource),resource_sha256:f.resource_sha256,result,reason,
  moves:segments.filter(s=>s.valid).length,max_plan_ms:Math.max(...segments.map(s=>s.plan_ms)),
  final_local:{...a.cell},final_reported_C:[...m.cell],final_reported_T:[...m.target],segments};
}
const cases=[['023','057',{x:214,y:120}],['006','057',{x:226,y:186}],['003','057',{x:73,y:35}],
 ['057','023',{x:175,y:85}],['003','023',{x:24,y:182}],['006','023',{x:56,y:217}]];
module.exports={frame,simulate,cases};
if(require.main===module){
 const output={scope:'offline owner-only synthetic frames; generated map bytes; no real ACK/transition; reported C is previous segment start, T is local new endpoint',
  module_sha256:hash(path.join(repo,'web/daily-route.js')),script_sha256:hash(__filename),cases:cases.map(args=>simulate(...args))};
 console.log(JSON.stringify(output,null,2));
}
