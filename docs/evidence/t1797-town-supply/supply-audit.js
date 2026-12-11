// Frozen state, pure module and synthetic movement only. No transport or live state.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const repo=path.resolve(__dirname,'../../..'),source=path.resolve(repo,process.argv[2]||'var/daily-loop/town-path-refusal03/state.json');
const N=require(path.join(repo,'web/navigation.js')),C=require(path.join(repo,'web/map-collision.js')),D=require(path.join(repo,'web/daily-route.js'));
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'),state=JSON.parse(fs.readFileSync(source)),data=JSON.parse(fs.readFileSync(path.join(repo,'web/world.json')));
const collision=C.decode(state.world.map_collision,data,state.epoch),nav=new N.Navigation(256,256,collision.flags);nav.replaceCollision(collision.flags);
const u=structuredClone(state.latest[0]),start={x:u.cell[0],y:u.cell[1]},sim=new N.Simulation(nav,start,start,{petCount:0});
Object.assign(sim.player,{serverSlot:u.slot,generation:u.generation,motionRevision:u.motion_revision??0,budget:u.budget,storedBudget:u.budget,deadline:u.deadline});
sim.plan(sim.player,{x:u.target[0],y:u.target[1]});
for(let t=0;t<Math.min(300000,Math.max(0,state.bridge_ms-u.received_ms));t+=25)sim.move(sim.player);
const f={data,nav,sim,collision,world:structuredClone(state.world),live:{ready:state.ready,epoch:state.epoch,generation:2,
 collision:{status:'active',current:collision},pending:new Set(),movingPost:false,slots:[0],motion:new Map([[0,u]]),
 ownerPets:structuredClone(state.world.pets),ownerRevision:state.world.pet_roster_revision}};
const edge=D.edge('057','supply'),rows=[],seen=new Set(),initial={local:{...sim.player.cell},C:[...u.cell],T:[...u.target]};let result='segment-limit';
for(let index=0;index<=64;index++){
 const began=performance.now(),p=D.plan(f,edge),row={index,local:{...sim.player.cell},C:[...u.cell],T:[...u.target],revision:u.motion_revision,has_motion_revision:Object.hasOwn(u,'motion_revision'),arrived:D.arrived(f,edge),
  status:p.status,reason:p.reason,goal:p.goal,remaining:p.remaining,previousRemaining:p.previousRemaining,plan_ms:performance.now()-began};rows.push(row);
 if(p.status!=='ok'){result=p.status;break}
 if(index===64)break;
 const actual=N.planPartyMove(nav,sim.player,[],p.goal,{route:'native',maxSteps:8,maxNativeSteps:9});row.valid=D.valid(f,p,actual);row.path=actual.path;
 row.reported_path=nav.findNative({x:u.cell[0],y:u.cell[1]},p.goal).path;
 if(!row.valid){result='invalid';break}
 const key=p.goal.x+','+p.goal.y;if(seen.has(key)){result='repeated-goal';break}seen.add(key);
 const prior={...sim.player.cell};sim.plan(sim.player,p.goal);
 for(let i=0;i<10000&&(sim.player.route.length||sim.player.action||sim.player.segment);i++)sim.move(sim.player);
 if(sim.player.cell.x!==p.goal.x||sim.player.cell.y!==p.goal.y){result='local-simulation-stalled';break}
 // Synthetic next report preserves C as this segment's start, never changes it to T.
 u.cell=[prior.x,prior.y];u.target=[p.goal.x,p.goal.y];u.motion_revision=(u.motion_revision??0)+1;sim.player.motionRevision=u.motion_revision;
 Object.assign(f.world.owner_motion_eligibility,{kind:'move',confirmed:true,target:[...u.target],motion_revision:u.motion_revision,
  generation:f.world.owner_motion_eligibility.generation+1});
}
const baseFlags=Buffer.from(data.flags_b64,'base64'),npcBlocks=Object.values(state.world.entities).filter(e=>e.kind===5).map(e=>({resource:e.resource,cell:e.cell}));
const output={scope:'offline frozen collision including observed NPC obstacles; synthetic owner-only segments retain prior C/current T; no real service or ACK',
 sources:{state:{path:path.relative(repo,source),sha256:hash(source)},packets:{path:path.relative(repo,path.join(path.dirname(source),'packets.ndjson')),sha256:hash(path.join(path.dirname(source),'packets.ndjson'))},
  module:{path:'web/daily-route.js',sha256:hash(path.join(repo,'web/daily-route.js'))}},edge,initial,npcBlocks,
 collision_flag_bytes_different_from_static:collision.flags.reduce((n,b,i)=>n+(b!==baseFlags[i]),0),result,rows};
console.log(JSON.stringify(output,null,2));
