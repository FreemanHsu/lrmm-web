// Evidence-only in-memory point descriptor. Production DailyRoute is not edited.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{createRequire}=require('node:module');
const repo=path.resolve(__dirname,'../../..'),modulePath=path.join(repo,'web/daily-route.js');
const N=require(path.join(repo,'web/navigation.js')),C=require(path.join(repo,'web/map-collision.js'));
const statePath=path.join(repo,'var/daily-loop/practice-entry04/state.json'),state=JSON.parse(fs.readFileSync(statePath)),data=JSON.parse(fs.readFileSync(path.join(repo,'web/maps/023/world.json')));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function probe(name,anchor,bounds){
 const injected=`\n if(map==='023'&&destination==='practice-${name}')return Object.freeze({from:'023',to:'023',destination,kind:'supply',anchor:Object.freeze(${JSON.stringify(anchor)}),radius:2,bounds:Object.freeze(${JSON.stringify(bounds)})});\n`;
 const original=fs.readFileSync(modulePath,'utf8');if(!original.includes('function edge(map,destination){'))throw Error('Source anchor changed');
 const source=original.replace('function edge(map,destination){','function edge(map,destination){'+injected),mod={exports:{}};
 new Function('require','module','exports',source)(createRequire(modulePath),mod,mod.exports);const D=mod.exports;
 const collision=C.decode(state.world.map_collision,data,state.epoch),nav=new N.Navigation(256,256,collision.flags);nav.replaceCollision(collision.flags);
 const u=structuredClone(state.latest[0]),point=a=>({x:a[0],y:a[1]}),sim=new N.Simulation(nav,point(u.cell),point(u.cell),{petCount:0});
 Object.assign(sim.player,{serverSlot:0,generation:u.generation,motionRevision:u.motion_revision??0,budget:u.budget,storedBudget:u.budget,deadline:u.deadline});
 sim.plan(sim.player,point(u.target));for(let t=0;t<Math.min(300000,Math.max(0,state.bridge_ms-u.received_ms));t+=25)sim.move(sim.player);
 const f={data,nav,sim,collision,world:structuredClone(state.world),live:{ready:state.ready,epoch:state.epoch,generation:2,
  collision:{status:'active',current:collision},pending:new Set(),movingPost:false,slots:[0],motion:new Map([[0,u]]),ownerPets:structuredClone(state.world.pets),ownerRevision:state.world.pet_roster_revision}};
 const e=D.edge('023','practice-'+name),rows=[],seen=new Set();let result='limit';
 for(let i=0;i<=64;i++){
  const began=performance.now(),p=D.plan(f,e),row={i,local:{...sim.player.cell},C:[...u.cell],T:[...u.target],has_revision:Object.hasOwn(u,'motion_revision'),
   status:p.status,reason:p.reason,goal:p.goal,before:p.previousRemaining,remaining:p.remaining,ms:performance.now()-began};rows.push(row);
  if(p.status!=='ok'){result=p.status==='at-service'?'at-candidate':p.status;break}
  if(i===64)break;
  const actual=N.planPartyMove(nav,sim.player,[],p.goal,{route:'native',maxSteps:8,maxNativeSteps:9});row.valid=D.valid(f,p,actual);row.path=actual.path;
  if(!row.valid){result='invalid';break}
  const key=p.goal.x+','+p.goal.y;if(seen.has(key)){result='repeat';break}seen.add(key);
  const prior={...sim.player.cell};sim.plan(sim.player,p.goal);for(let t=0;t<10000&&(sim.player.route.length||sim.player.action||sim.player.segment);t++)sim.move(sim.player);
  if(!N.same(sim.player.cell,p.goal)){result='local-stall';break}
  u.cell=[prior.x,prior.y];u.target=[p.goal.x,p.goal.y];u.motion_revision=(u.motion_revision??0)+1;sim.player.motionRevision=u.motion_revision;
  Object.assign(f.world.owner_motion_eligibility,{kind:'move',confirmed:true,target:[...u.target],motion_revision:u.motion_revision,generation:f.world.owner_motion_eligibility.generation+1});
 }
 return {name,anchor,bounds,injected_source_sha256:sha(source),result,segments:rows.filter(r=>r.valid).length,max_ms:Math.max(...rows.map(r=>r.ms)),rows};
}
const output={scope:'offline candidate point probes only; injected descriptor reuses existing supply geometry checks but creates no product API; all exits masked, actual native C/T and strict progress unchanged',
 sources:{module_sha256:sha(fs.readFileSync(modulePath)),state_sha256:sha(fs.readFileSync(statePath)),script_sha256:sha(fs.readFileSync(__filename))},
 current_product_has_practice:false,cases:[probe('south',{x:203,y:149},[201,205,147,151]),probe('north',{x:208,y:92},[206,210,90,94])]};
console.log(JSON.stringify(output,null,2));
