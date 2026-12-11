'use strict';
const fs=require('fs'),path=require('path'),N=require('./navigation.js');
const WorldNavigation=N,O=__dirname,inputs=JSON.parse(fs.readFileSync(path.join(O,'input.json')));
const approach=fs.readFileSync(path.join(O,'approach.js.txt'),'utf8'),candidate=fs.readFileSync(path.join(O,'candidate023.js.txt'),'utf8'),product=fs.readFileSync(path.join(O,'planMove.js.txt'),'utf8');
const result=inputs.map(({label,state:s})=>{
 const nav=new N.Navigation(256,256,Buffer.from(s.world.map_collision.flags_b64,'base64'));
 const m=s.latest[0],from={x:m.cell[0],y:m.cell[1]};
 const sim={player:{serverSlot:0,generation:m.generation,cell:{...from},history:[],action:null,route:[],segment:null},pets:[]};
 const live={ready:s.ready,epoch:s.epoch,pending:new Set(),generation:1,slots:[0],ownerRevision:s.world.pet_roster_revision,ownerPets:s.world.pets,motion:new Map([[0,m]])};
 const planMove=eval('('+product+')');const worldPreview={nav,sim,live,planMove,liveWorld:s.world,memberContext:()=>({ready:true})};
 const window={worldPreview,memberSelectionUI:{snapshot:()=>({mode:'single',actors:[{slot:1,generation:1}]})}};
 const monsters=Object.values(s.world.entities).filter(e=>e.kind===4&&e.status!==1&&e.hp>0&&e.resource===197);
 const ownerGoal=eval('('+approach+')')(monsters);
 const goal33=approach.replace('r.path.length<=17','r.path.length<=33');
 if(goal33===approach)throw Error('Missing exact bounded goal predicate');
 const conditionalGoal33=eval('('+goal33+')')(monsters);
 const conditionalFirstPlan=conditionalGoal33?planMove({x:conditionalGoal33.cell[0],y:conditionalGoal33.cell[1]},{route:'astar',maxSteps:8,maxNativeSteps:9}):null;
 const conditionalFirstPaths=conditionalFirstPlan&&conditionalFirstPlan.status==='ok'?[from,{x:m.cell[0],y:m.cell[1]}].map(start=>nav.findNative(start,conditionalFirstPlan.target,0)):[];

 const trace=[],interior=eval('('+fs.readFileSync(path.join(O,'interior.js.txt'),'utf8')+')');
 let diagnostic=approach.replace('const r=w.nav.find(from,{x,y});','const r=w.nav.find(from,{x,y});const record={key:e.key,goal:[x,y],astar_status:r.status,astar_points:r.path.length};trace.push(record);')
 .replace("if(plan.status==='ok'&&","record.plan_status=plan.status;record.plan_target=plan.target;record.interior=plan.status==='ok'&&interior(w,plan);if(plan.status==='ok'&&");
 const instrumented=eval('('+diagnostic+')')(monsters);
 if(JSON.stringify(instrumented)!==JSON.stringify(ownerGoal))throw Error('Instrumentation changed original result');

 const meta=Buffer.from(s.world.map_collision.metadata_b64,'base64'),attribute=p=>meta.readUInt16LE(2*(p.x*256+p.y));
 const diagnostics=monsters.map(e=>({key:e.key,entry_generation:e.entry_generation,resource:e.resource,hp:e.hp,cell:e.cell,target:e.target,channels:[0,1].map(channel=>({channel,paths:[e.cell,...(e.target?[e.target]:[])].map(to=>{const p=nav.findNative(from,{x:to[0],y:to[1]},channel);return{from:[from.x,from.y],to,status:p.status,points:p.path.length,foreign_metadata:p.path.filter(v=>attribute(v)>=100).map(v=>({cell:[v.x,v.y],attribute:attribute(v)})),qualifies:p.status==='ok'&&p.path.length>0&&p.path.length<=25&&p.path.every(v=>attribute(v)<100)};})}))}));
 // Explicit conditional model only: a successful normal summon has supplied
 // matching current actor generation, stationary seed and normal single select.
 // None of these post-summon UI facts existed in actual933 (zero summon).
 sim.pets=[{serverSlot:1,generation:1,cell:{...from},history:[],action:null,route:[],segment:null}];
 live.motion.set(1,{slot:1,generation:1,cell:[from.x,from.y],target:[from.x,from.y],position_valid:true,position_source:'owner_stationary_report'});
 const petCandidates=eval('('+candidate+')')(null);
 return{label,actual_epoch:s.epoch,bridge_ms:s.bridge_ms,owner_local_assumption:'actual new66 stationary C=T; DOM synchronization not observed',owner_cell:from,ownerGoal,conditionalGoal33,conditionalFirstPlan,conditionalFirstPaths,approach_trace:trace,conditional_summon_not_actual:true,hypothetical_generation:1,petCandidates,diagnostics};
});
fs.writeFileSync(path.join(O,'result.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result.map(r=>({label:r.label,ownerGoal:r.ownerGoal,conditionalGoal33:r.conditionalGoal33,conditionalFirstPlan:r.conditionalFirstPlan,conditionalFirstPaths:r.conditionalFirstPaths,approach_counts:r.approach_trace.reduce((a,t)=>{const k=t.astar_status!=='ok'?'astar_'+t.astar_status:t.astar_points>17?'astar_over17':t.astar_points<=1?'same_cell':t.plan_status!=='ok'?'plan_'+t.plan_status:!t.interior?'interior_rejected':'accepted';a[k]=(a[k]||0)+1;return a},{}),petCandidates:r.petCandidates.candidates.map(x=>({key:x.entity.key,distances:x.distances,pathpoints:x.paths.map(p=>p.path.length)})),diagnostics:r.diagnostics})),null,2));
