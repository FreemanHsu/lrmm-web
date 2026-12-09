'use strict';
// Offline only. Reads frozen evidence/source; stdout is the only output.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=process.argv[2]||'/Users/jun/Repos/lrmm-web';
const read=p=>fs.readFileSync(path.join(root,p));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const sources=['web/navigation.js','web/world-player.js','web/map-collision.js','web/live-connection.js','tests/browser/test_fireball_live.py','tests/browser/test_owner_weaken_live.py','tests/browser/live_owned_session.py','tests/browser/test_pet_target_live.py'];
const N=require(path.join(root,'web/navigation.js')),C=require(path.join(root,'web/map-collision.js'));
const playerSource=read('web/world-player.js').toString(),planSource=playerSource.slice(playerSource.indexOf('function planMove('),playerSource.indexOf('function trackPartyMove('));
assert(planSource.startsWith('function planMove('));
const fireball=read('tests/browser/test_fireball_live.py').toString();
const interiorSource=fireball.match(/INTERIOR_PARTY=r'''([\s\S]*?)'''/)[1];
const INTERIOR=vm.runInNewContext('('+interiorSource+')',{atob,Uint8Array,DataView});
const reports=['docs/evidence/t983-haste-motion01/report.json','docs/evidence/t983-haste-motion02/report.json.gz'];
const out={node:process.version,assumptions:['Browser state is reconstructed from saved /api/state, not captured live state','Stationary cells/targets and initial repeated history follow world-player.js setup','Empty local pending set is a reconstruction assumption','Collision resource header comes from recorded projection; independent resource identity is not re-attested','16 offsets cover geometry only, excluding SHORT_MOTION_GOAL monster/OwnerMotionEnvelope gates'],scope:'offline snapshot reconstruction; not a capture of original browser planning instant',sources:Object.fromEntries(sources.map(p=>[p,sha(read(p))])),reports:[]};
for(const file of reports){
 const raw=read(file),r=JSON.parse(file.endsWith('.gz')?zlib.gunzipSync(raw):raw);
 assert.deepEqual(r.requests.map(q=>q.path),['/api/login','/api/characters/select','/api/logout']);
 const row={recordedSourceMatches:Object.fromEntries(sources.map(p=>[p,r.source_sha256[p]===undefined?'not_recorded':r.source_sha256[p]===sha(read(p))])),file,sha256:sha(raw),source_commit:r.source_commit,failure:r.failure,snapshots:[]};
 for(const {step,state:s} of r.steps.filter(t=>['fresh_entry','failed_current'].includes(t.step))){
  const p=s.world.map_collision;
  // Header is derived from the saved projection solely to exercise the decoder's shape.
  // No independent map resource authentication is claimed and no shared cache is read.
  const data={map:p.map,width:256,height:256,region_metadata:{schema:1,profile:C.PROFILE,map:p.map,static_label:0,scope:'region_geometry_and_static_label_only',source_sha256:{['map/'+p.map+'.xmp']:p.map_sha256}}};
  const store=new C.Store({[p.map]:data});store.snapshot(s);
  assert.equal(store.current.epoch,undefined);assert.equal(store.current.projection.epoch,s.epoch);
  const nav=new N.Navigation(256,256,store.current.flags);nav.replaceCollision(store.current.flags);
  const updates=[...s.latest].sort((a,b)=>a.slot-b.slot),point=a=>({x:a[0],y:a[1]});
  assert(updates.every(u=>JSON.stringify(u.cell)===JSON.stringify(u.target)),'This reconstruction only covers stationary saved updates');
  const sim=new N.Simulation(nav,point(updates[0].cell),point(updates[1].cell),{petCount:updates.length-1});
  for(const [i,u] of updates.entries()){
   const a=[sim.player,...sim.pets][i];a.serverSlot=u.slot;a.generation=u.generation;a.motionRevision=u.motion_revision??0;a.cell=point(u.cell);a.history=[{...a.cell},{...a.cell},{...a.cell}];a.pos=N.gridToWorld(a.cell.x,a.cell.y);a.target={...a.cell};a.budget=a.storedBudget=u.budget;a.deadline=u.deadline;sim.plan(a,point(u.target));
  }
  const live={ready:s.ready,epoch:s.epoch,slots:updates.map(u=>u.slot),ownerRevision:s.world.pet_roster_revision,ownerPets:s.world.pets,motion:new Map(updates.map(u=>[u.slot,u])),pending:new Set(),collision:store};
  const planMove=vm.runInNewContext('('+planSource+')',{N,sim,nav,live});
  const w={sim,nav,live,liveWorld:s.world,planMove};
  const meta=new DataView(store.current.metadata.buffer),attr=a=>meta.getUint16(2*(a.x*256+a.y),true);
  const inspect=([dx,dy])=>{
   const g={x:sim.player.cell.x+dx,y:sim.player.cell.y+dy},plan=planMove(g,{route:'astar',maxSteps:8,maxNativeSteps:9});
   const interior=plan.status==='ok'?INTERIOR(w,plan):false;
   const traces=(plan.actors||[]).map(a=>{const local=[sim.player,...sim.pets].find(m=>m.serverSlot===a.slot),m=live.motion.get(a.slot),to=point(a.target);const lp=nav.findNative(local.cell,to,a.slot?1:0),rp=nav.findNative(point(m.cell),to,a.slot?1:0);return {slot:a.slot,generation:a.generation,target:a.target,localStatus:lp.status,reportedStatus:rp.status,localPath:lp.path.map(c=>[c.x,c.y,attr(c)]),reportedPath:rp.path.map(c=>[c.x,c.y,attr(c)])}});
   return {goal:[g.x,g.y],status:plan.status,path:plan.path,target:plan.target,shortened:plan.shortened,interior,accepted01:plan.status==='ok'&&plan.path.length===2&&plan.target.x===g.x&&plan.target.y===g.y&&interior,traces};
  };
  const four=[[1,0],[0,1],[-1,0],[0,-1]].map(inspect);
  assert.equal(four.filter(c=>c.accepted01).length,4,'Expected four snapshot-reconstructed adjacent candidates');
  const sixteen=[1,2].flatMap(size=>[[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]].map(([x,y])=>inspect([size*x,size*y])));
  row.snapshots.push({step,epoch:s.epoch,collisionRevision:p.revision,collisionFlagsSha256:sha(store.current.flags),collisionMetadataSha256:sha(store.current.metadata),storeKeys:Object.keys(store.current),wrongEpochGate:store.current.epoch===s.epoch,correctEpochGate:store.current.projection.epoch===s.epoch,ownerCell:updates[0].cell,ownerMeta:attr(sim.player.cell),ownerRosterRevision:live.ownerRevision,slots:live.slots,four,shortMotionGeometryOnly:sixteen.map(c=>({goal:c.goal,status:c.status,pathLength:c.path.length,interior:c.interior,acceptedGeometry:c.status==='ok'&&!c.shortened&&c.path.length>=2&&c.path.length<=3&&c.interior}))});
 }
 out.reports.push(row);
}
console.log(JSON.stringify(out,null,2));
