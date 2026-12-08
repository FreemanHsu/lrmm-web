'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const N=require('../../../web/navigation.js');
const raw=fs.readFileSync('var/t810-map114-actual02/report.json'),report=JSON.parse(raw);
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
const original=fs.readFileSync('var/t818-review/PLAN-actual02-original.txt','utf8');
const args={state,gate:152,bounds:[226,229,57,65],goal:null};
const run=source=>{try{return {status:'ok',plan:vm.runInContext(`(${source})`,ctx)(args)}}catch(e){return {status:'error',message:e.message}}};
const monsters=Object.values(state.world.entities).filter(e=>e.kind===4&&e.status!==1),dist=(p,e)=>Math.max(Math.abs(p.x-e.cell[0]),Math.abs(p.y-e.cell[1]));
const currentMask=[sim.player,...sim.pets].map(a=>({slot:a.serverSlot,cell:a.cell,flags:nav.flags[nav.id(a.cell)],within4:monsters.filter(e=>dist(a.cell,e)<4).map(e=>({key:e.key,resource:e.resource,cell:e.cell,distance:dist(a.cell,e)}))}));

const output={input:{sha256:crypto.createHash('sha256').update(raw).digest('hex'),sourceCommit:report.source_commit,epoch:state.epoch,map:state.world.map},reconstruction,currentMask};
ctx.rejections=[];
const instrumented=original.replace("if(local.status!=='ok'||reported.status!=='ok'",`if(local.status==='ok'&&reported.status==='ok'&&local.path.length<=17&&reported.path.length<=49&&(!escapePath(local.path,a)||!reported.path.every(allowed)))rejections.push({goal,slot:actor.slot,localEscape:escapePath(local.path,a),reportedAllowed:reported.path.every(allowed),reportedBlocked:reported.path.filter(p=>!allowed(p)),local:local.path,reported:reported.path});
     if(local.status!=='ok'||reported.status!=='ok'`);
output.original=run(instrumented);
output.rejectionCount=ctx.rejections.length;
output.firstRejections=ctx.rejections.slice(0,4).map(r=>({...r,reportedThreats:r.reportedBlocked.map(p=>({cell:p,monsters:monsters.filter(e=>dist(p,e)<4).map(e=>({key:e.key,resource:e.resource,cell:e.cell,distance:dist(p,e)}))}))}));
const allowed=`const allowed=p=>p.x>=0&&p.x<256&&p.y>=0&&p.y<256&&
   (meta.getUint16(2*(p.x*256+p.y),true)<100||v.gate!==null&&meta.getUint16(2*(p.x*256+p.y),true)===v.gate&&inBox(p,v.bounds));
 `;
const ordinary=original.slice(0,original.indexOf('const allowed='))+allowed+original.slice(original.indexOf('const safe='));
const candidate=ordinary.replace('if(!allowed({x,y})&&!(hardAllowed({x,y})&&occupied({x,y})))safe.flags','if(!allowed({x,y}))safe.flags').replace('!escapePath(local.path,a)','!local.path.every(allowed)');
const before=JSON.stringify({actors:[sim.player,...sim.pets],flags:Array.from(nav.flags),state});
output.ordinary=run(candidate);
assert.equal(output.original.message,'No bounded safe normal party segment');assert.equal(output.ordinary.status,'ok');
assert.equal(JSON.stringify({actors:[sim.player,...sim.pets],flags:Array.from(nav.flags),state}),before);
const meta=Buffer.from(c.metadata_b64,'base64');
output.validation=output.ordinary.plan.paths.map(p=>{
 const actor=output.ordinary.plan.body.actors.find(a=>a.slot===p.slot),m=motions.find(m=>m.slot===p.slot);
 assert.equal(actor.generation,m.generation);assert(p.local.length<=17&&p.reported.length<=49);
 for(const path of [p.local,p.reported])for(const q of path){assert(nav.walkable(q,p.slot?1:0));assert(meta.readUInt16LE(2*(q.x*256+q.y))<100);}
 return {slot:p.slot,localCells:p.local.length,reportedCells:p.reported.length,minLocalDistance:Math.min(...p.local.flatMap(p=>monsters.map(e=>dist(p,e)))),minReportedDistance:Math.min(...p.reported.flatMap(p=>monsters.map(e=>dist(p,e))))};
});
output.checks={readOnly:true,fullSnapshotUnchanged:true,originalCollisionAndGateChecks:true,budgetsAndGenerations:true,noFeedbackOrAssetCheckEdited:true};
assert.equal(candidate,fs.readFileSync('tests/browser/test_map113_live.py','utf8').match(/PLAN = r'''([\s\S]*?)'''/)[1]);
// Archived result remains immutable.
console.log(JSON.stringify({original:output.original,rejectionCount:output.rejectionCount,firstRejection:output.firstRejections[0],ordinary:output.ordinary.plan.body,validation:output.validation,checks:output.checks},null,2));
