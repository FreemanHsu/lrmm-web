'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const N=require('../../../web/navigation.js');
const raw=fs.readFileSync('var/t810-map114-actual01/report.json'),report=JSON.parse(raw);
const state=report.steps.find(s=>s.step==='failed_current').state,c=state.world.map_collision;
const nav=new N.Navigation(c.width,c.height,Buffer.from(c.flags_b64,'base64'));
const point=a=>({x:a[0],y:a[1]});
const motions=state.latest.slice().sort((a,b)=>a.slot-b.slot);
const sim=new N.Simulation(nav,point(motions[0].cell),point(motions[1].cell),{petCount:motions.length-1});
const reconstruction=[];
[sim.player,...sim.pets].forEach((a,i)=>{
 const m=motions[i],r=nav.findNative(point(m.cell),point(m.target),i?1:0);assert.equal(r.status,'ok');
 const history=r.path.slice(0,-1).reverse().slice(0,3);assert.equal(history.length,3);
 Object.assign(a,{serverSlot:m.slot,generation:m.generation,motionRevision:m.motion_revision,variant:i?state.world.pets[`0:${i-1}`].variant:0,cell:point(m.target),target:point(m.target),pos:N.gridToWorld(...m.target),history,budget:m.budget,storedBudget:m.budget,deadline:m.deadline,action:0,route:[],segment:null});
 reconstruction.push({slot:i,reportedCell:m.cell,currentCell:m.target,generation:a.generation,variant:a.variant,history,nativeRoute:r.path});
});
const live={ready:state.ready,pending:new Map(),epoch:state.epoch,generation:report.moves.at(-1).plan.stream,slots:motions.map(m=>m.slot),ownerRevision:1,ownerPets:state.world.pets,motion:new Map(motions.map(m=>[m.slot,m]))};
const ctx={N,nav,sim,live,WorldNavigation:N,atob:s=>Buffer.from(s,'base64').toString('binary')};vm.createContext(ctx);
const product=fs.readFileSync('web/world-player.js','utf8');vm.runInContext(product.slice(product.indexOf('function planMove('),product.indexOf('function trackPartyMove(')),ctx);
ctx.worldPreview={live,nav,sim,planMove:ctx.planMove};
const original=fs.readFileSync('docs/evidence/t818-route-replay/PLAN-original.txt','utf8');
const args={state,gate:152,bounds:[226,229,57,65],goal:null};
const run=source=>{try{return {status:'ok',plan:vm.runInContext(`(${source})`,ctx)(args)}}catch(e){return {status:'error',message:e.message}}};
const monsters=Object.values(state.world.entities).filter(e=>e.kind===4&&e.status!==1),dist=(p,e)=>Math.max(Math.abs(p.x-e.cell[0]),Math.abs(p.y-e.cell[1]));
const currentMask=[sim.player,...sim.pets].map(a=>({slot:a.serverSlot,cell:a.cell,flags:nav.flags[nav.id(a.cell)],within4:monsters.filter(e=>dist(a.cell,e)<4).map(e=>({key:e.key,resource:e.resource,cell:e.cell,distance:dist(a.cell,e)}))}));
const output={input:{sha256:crypto.createHash('sha256').update(raw).digest('hex'),sourceCommit:report.source_commit,epoch:state.epoch,map:state.world.map,collisionRevision:c.revision,ready:live.ready},reconstruction,currentMask,original:run(original)};
// Proposal exists ONLY in this offline replay. Preserve gate/static/dynamic flags.
// Unmask ONLY current occupied cells in planning copy, never original collisions.
// Every native path still checks metadata. Only local paths permit monotonic
// escape from an existing <4 prefix, with no re-entry; reported paths stay >=4.
// All endpoints must reach ordinary safe zone.
let proposed=original.replace("const safe=new WorldNavigation.Navigation",`const hardAllowed=p=>p.x>=0&&p.x<256&&p.y>=0&&p.y<256&&(meta.getUint16(2*(p.x*256+p.y),true)<100||v.gate!==null&&meta.getUint16(2*(p.x*256+p.y),true)===v.gate&&inBox(p,v.bounds));
 const occupied=p=>members.some(a=>a.cell.x===p.x&&a.cell.y===p.y);
 const distance=(p,e)=>Math.max(Math.abs(p.x-e.cell[0]),Math.abs(p.y-e.cell[1]));
 const escapePath=(path,a)=>path.every(p=>hardAllowed(p)&&(allowed(p)||occupied(p)))&&monsters.every(e=>{
  const floor=Math.min(4,distance(a.cell,e));
  if(path.some(p=>distance(p,e)<floor)||distance(path.at(-1),e)<4)return false;
  for(let i=1;i<path.length;i++)if(distance(path[i],e)<Math.min(4,distance(path[i-1],e)))return false;
  return true;
 });
 const safe=new WorldNavigation.Navigation`)
.replace('if(!allowed({x,y}))safe.flags','if(!allowed({x,y})&&!(hardAllowed({x,y})&&occupied({x,y})))safe.flags')
.replace('!local.path.every(allowed)||!reported.path.every(allowed)','!escapePath(local.path,a)||!reported.path.every(allowed)');
const before=JSON.stringify({actors:[sim.player,...sim.pets],flags:Array.from(nav.flags),state});
output.proposed=run(proposed);
run(proposed.replace("const safe=new WorldNavigation.Navigation", "globalThis.escapePath=escapePath;globalThis.originalAllowed=allowed;const safe=new WorldNavigation.Navigation"));
output.counterexamples=[
 {name:"new_unsafe_cell_same_distance",points:[[180,109],[181,109],[181,110]],expected:false},
 {name:"closer_to_threat",points:[[180,109],[181,108],[181,110]],expected:false},
 {name:"reenter_occupied_unsafe_cell",points:[[180,109],[180,110],[179,109],[179,110]],expected:false}
].map(t=>({...t,accepted:ctx.escapePath(t.points.map(point),sim.player)}));
for(const t of output.counterexamples)assert.equal(t.accepted,t.expected,t.name);
output.counterexamples.push({name:"reported_unsafe_start_still_rejected",accepted:[point([180,109]),point([181,110])].every(ctx.originalAllowed),expected:false});
assert.equal(output.counterexamples.at(-1).accepted,false);
assert.equal(output.original.message,'No safe goal route');assert.equal(output.proposed.status,'ok');
assert.equal(JSON.stringify({actors:[sim.player,...sim.pets],flags:Array.from(nav.flags),state}),before,'Planning must be pure');
const meta=Buffer.from(c.metadata_b64,'base64');
output.validation=output.proposed.plan.paths.map(p=>{
 const a=[sim.player,...sim.pets].find(a=>a.serverSlot===p.slot);
 const metrics=monsters.map(e=>({monster:e.key,start:dist(a.cell,e),local:p.local.map(q=>dist(q,e)),reported:p.reported.map(q=>dist(q,e))}));
 for(const values of metrics){assert(values.reported.every(d=>d>=4));assert(values.local.at(-1)>=4);for(let i=1;i<values.local.length;i++)assert(values.local[i]>=Math.min(4,values.local[i-1]));}
 for(const path of [p.local,p.reported])for(const q of path){assert(nav.walkable(q,p.slot?1:0));assert(meta.readUInt16LE(2*(q.x*256+q.y))<100);}
 assert(p.local.length<=17&&p.reported.length<=49);
 return {slot:p.slot,localCells:p.local.length,reportedCells:p.reported.length,nearestLocal:Math.min(...metrics.flatMap(m=>m.local)),nearestReported:Math.min(...metrics.flatMap(m=>m.reported)),threat383:metrics.find(m=>m.monster==='4:99')};
});
output.checks={readOnly:true,allNativePathsWalkable:true,allPathsNonGate:true,reportedOriginalFourCellClearance:true,localMonotonicEscapeNoReentry:true,allFinalTargetsFourCellClearance:true,unchangedBudgets:true};
assert.equal(proposed,fs.readFileSync('tests/browser/test_map113_live.py','utf8').match(/PLAN = r'''([\s\S]*?)'''/)[1]);
// Evidence stays immutable; assertions and stdout are reproducible.
console.log(JSON.stringify({original:output.original,proposed:output.proposed.plan.body,validation:output.validation,checks:output.checks,counterexamples:output.counterexamples},null,2));
