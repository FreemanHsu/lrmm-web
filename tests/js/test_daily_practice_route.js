// Offline practice landmark tests; no service, network or monster selection.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const D=require('../../web/daily-route.js'),N=require('../../web/navigation.js'),C=require('../../web/map-collision.js');
const data=JSON.parse(fs.readFileSync(path.join(__dirname,'../../web/maps/023/world.json')));
function frame(start={x:193,y:149},open=false){
 const flags=open?new Uint8Array(65536):Uint8Array.from(Buffer.from(data.flags_b64,'base64'));
 const metadata=Uint8Array.from(Buffer.from(data.metadata_b64,'base64'));
 const projection={schema:1,status:'active',map:'023',epoch:10,entry_generation:3,revision:0,profile:C.PROFILE,
  map_sha256:C.resource(data),width:256,height:256,initial_list_observed:false,complete:false,scope:C.SCOPE};
 const collision={projection,flags,metadata},nav=new N.Navigation(256,256,flags);nav.replaceCollision(flags);
 const sim=new N.Simulation(nav,start,start,{petCount:0});
 Object.assign(sim.player,{serverSlot:0,generation:0,motionRevision:1});
 const motion={slot:0,generation:0,motion_revision:1,position_valid:true,cell:[start.x,start.y],target:[start.x,start.y]};
 const live={ready:true,epoch:10,generation:2,collision:{status:'active',current:collision},pending:new Map(),movingPost:false,
  slots:[0],motion:new Map([[0,motion]]),ownerPets:{},ownerRevision:1};
 const world={map:'023',player:{entity_id:22,type:0,name:'offline-fixture',hp:100,status:0},
  owner_motion_eligibility:{epoch:10,entry_generation:3,generation:1,kind:'move',confirmed:true,target:motion.target,motion_revision:1}};
 return {live,world,data,nav,sim,collision};
}
const e=D.edge('023','practice'),actual=(f,p)=>N.planPartyMove(f.nav,f.sim.player,f.sim.pets,p.goal,{route:'native',maxSteps:8,maxNativeSteps:9});
assert.deepEqual(e,{from:'023',to:'023',destination:'practice',kind:'practice',anchor:{x:203,y:149},radius:2,bounds:[201,205,147,151]});
for(const [map,to] of [['057','003'],['003','006'],['006','023']]){
 const next=D.edge(map,'practice'),old=D.edge(map,'023');
 assert.equal(next.to,to);assert.equal(next.destination,'practice');assert.deepEqual({...next,destination:'023'},old);
}
assert.equal(D.edge('999','practice'),null);assert.equal(D.edge('023','practice-south'),null);
{
 const f=frame({x:201,y:147},true),m=f.live.motion.get(0);m.cell=[194,145];
 f.nav.find=()=>{throw Error('arrival must not run A*')};
 assert.equal(D.plan(f,e).status,'at-practice');assert(D.arrived(f,e));
 assert.equal(D.plan(f,e).requiresFreshService,undefined);assert.deepEqual(m.cell,[194,145]);
 m.target=[202,147];assert.equal(D.arrived(f,e),false);assert.equal(D.plan(f,e).reason,'practice-motion-unconfirmed');
 m.target=[201,147];m.cell=[140,147];assert.equal(D.arrived(f,e),false,'reported native budget remains bounded');
 m.cell=[194,145];m.position_valid=false;assert.equal(D.plan(f,e).status,'unavailable');assert(!D.arrived(f,e));
}
{
 const f=frame({x:201,y:147},true),m=f.live.motion.get(0),dv=new DataView(f.collision.metadata.buffer);m.cell=[194,147];
 dv.setUint16(2*(198*256+147),101,true);assert(!D.arrived(f,e),'reported path cannot cross an exit');
 dv.setUint16(2*(198*256+147),0,true);dv.setUint16(2*(201*256+147),104,true);
 assert(!D.arrived(f,e),'current goal exit cannot be treated as a practice point');
}
for(const [name,change] of [
 ['epoch',f=>f.live.epoch++],['map',f=>f.world.map='006'],['collision revision',f=>f.collision.projection.revision++],
 ['motion C',f=>f.live.motion.get(0).cell[0]++],['motion T',f=>f.live.motion.get(0).target[0]++],
 ['motion revision',f=>f.live.motion.get(0).motion_revision++],['roster revision',f=>f.live.ownerRevision++],
 ['flags',f=>{f.nav.flags[0]^=1;f.collision.flags[0]^=1}],['metadata',f=>f.collision.metadata[0]^=1],
 ['pending',f=>f.live.pending.set('move',{})]
]){
 const f=frame(undefined,true),p=D.plan(f,e);assert.equal(p.status,'ok');const a=actual(f,p);assert(D.valid(f,p,a));
 change(f);assert(!D.valid(f,p,a),name);
}
{
 const f=frame(undefined,true),dv=new DataView(f.collision.metadata.buffer);
 for(let y=0;y<256;y++)dv.setUint16(2*(198*256+y),104,true);
 assert.equal(D.plan(f,e).status,'no-route','even 023 normal exit layer104 must be masked for practice');
}
{
 const f=frame(undefined,true);f.nav.findNative=()=>({status:'stalled',path:[]});
 assert.equal(D.plan(f,e).status,'no-route','practice never bypasses native failure');
 assert.equal(D.plan(frame(),{...e,radius:16}).status,'unavailable','fixed landmark cannot be widened');
}
const defaultPractice=e;
function simulate(f,label,e=defaultPractice){
 const rows=[],seen=new Set(),m=f.live.motion.get(0),originalFlags=f.nav.flags.slice();
 for(let i=0;i<=64;i++){
  const start={...f.sim.player.cell},raw=JSON.stringify(m),began=performance.now(),p=D.plan(f,e),ms=performance.now()-began;
  assert.equal(JSON.stringify(m),raw,'planning does not manufacture reported C=T');
  rows.push({i,start,C:[...m.cell],T:[...m.target],status:p.status,goal:p.goal,ms:Number(ms.toFixed(3))});
  if(p.status==='at-practice'){
   assert(D.arrived(f,e));assert.deepEqual(f.nav.flags,originalFlags);
   return {label,segments:i,last:rows.at(-1),max_ms:Math.max(...rows.map(r=>r.ms)),rows};
  }
  assert.equal(p.status,'ok',`${label} segment ${i}: ${p.reason}`);assert(i<64,'bounded probe');
  assert(p.remaining<p.previousRemaining-1e-6);const a=actual(f,p);assert(D.valid(f,p,a));
  const dv=new DataView(f.collision.metadata.buffer);assert(a.path.every(q=>dv.getUint16(2*(q.x*256+q.y),true)<100));
  const key=p.goal.x+','+p.goal.y;assert(!seen.has(key),'no short cycle');seen.add(key);
  f.sim.plan(f.sim.player,p.goal);
  for(let t=0;t<10000&&(f.sim.player.route.length||f.sim.player.action||f.sim.player.segment);t++)f.sim.move(f.sim.player);
  assert(N.same(f.sim.player.cell,p.goal));
  m.cell=[start.x,start.y];m.target=[p.goal.x,p.goal.y];m.motion_revision=(m.motion_revision??0)+1;
  f.sim.player.motionRevision=m.motion_revision;
  Object.assign(f.world.owner_motion_eligibility,{kind:'move',confirmed:true,target:[...m.target],motion_revision:m.motion_revision,
   generation:f.world.owner_motion_eligibility.generation+1});
 }
 throw Error('simulation limit');
}
const simulations=[simulate(frame({x:33,y:170}),'generated map, synthetic owner entry')];
const southwest=D.edge('023','chinchilla');
assert.equal(D.edge('057','chinchilla').to,'003');
assert.equal(D.edge('006','chinchilla').to,'023');
assert.equal(D.edge('023','chinchilla').kind,'practice');
assert(!D.arrived(frame({x:203,y:149}),southwest));
simulations.push(simulate(frame({x:33,y:176}),'southwest from entry',southwest));
simulations.push(simulate(frame({x:201,y:147}),'southwest from southern field',southwest));
if(process.env.DAILY_PRACTICE_FIXTURE){
 const raw=fs.readFileSync(process.env.DAILY_PRACTICE_FIXTURE),state=JSON.parse(raw);
 assert.equal(state.map,'023');assert.equal(state.latest.length,1);const u=structuredClone(state.latest[0]);assert.equal(u.slot,0);
 const collision=C.decode(state.world.map_collision,data,state.epoch),nav=new N.Navigation(256,256,collision.flags);nav.replaceCollision(collision.flags);
 const start={x:u.cell[0],y:u.cell[1]},sim=new N.Simulation(nav,start,start,{petCount:0});
 Object.assign(sim.player,{serverSlot:0,generation:u.generation,motionRevision:u.motion_revision??0,budget:u.budget,storedBudget:u.budget,deadline:u.deadline});
 sim.plan(sim.player,{x:u.target[0],y:u.target[1]});
 for(let t=0;t<Math.min(300000,Math.max(0,state.bridge_ms-u.received_ms));t+=25)sim.move(sim.player);
 const f={data,nav,sim,collision,world:structuredClone(state.world),live:{ready:state.ready,epoch:state.epoch,generation:2,
  collision:{status:'active',current:collision},pending:new Set(),movingPost:false,slots:[0],motion:new Map([[0,u]]),
  ownerPets:structuredClone(state.world.pets),ownerRevision:state.world.pet_roster_revision}};
 const result=simulate(f,'frozen entry owner-only');result.state_sha256=require('node:crypto').createHash('sha256').update(raw).digest('hex');simulations.push(result);
}
console.log(JSON.stringify({suite:'daily-practice-route',result:'passed',scope:'offline only; no current monster or party availability claim',simulations},null,2));
