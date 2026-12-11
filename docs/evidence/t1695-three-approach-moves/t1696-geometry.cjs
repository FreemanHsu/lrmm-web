'use strict';
const fs=require('fs'),path=require('path'),N=require('./navigation.js'),O=__dirname;
const s=JSON.parse(fs.readFileSync(path.join(O,'input.json'))),frozen=JSON.stringify(s);
const candidate=fs.readFileSync(path.join(O,'candidate023.txt'),'utf8'),owner=fs.readFileSync(path.join(O,'owner-candidate.txt'),'utf8');
const petHint=owner.replace('w.nav.findNative(start,{x:p[0],y:p[1]},0)','w.nav.findNative(start,{x:p[0],y:p[1]},1)');
if(petHint===owner)throw Error('Expected exact original channel expression');
const nav=new N.Navigation(256,256,Buffer.from(s.world.map_collision.flags_b64,'base64'));
const from=s.latest[0].target,meta=Buffer.from(s.world.map_collision.metadata_b64,'base64'),attr=p=>meta.readUInt16LE(2*(p.x*256+p.y));
const output=[];
for(const [scenario,reported]of [['same_entry_completed_local_T_reported_C',s.latest[0].cell],['conditional_future66_saved_T',s.latest[0].target]]){
 const sim={player:{serverSlot:0,generation:0,cell:{x:from[0],y:from[1]},history:[],action:null,route:[],segment:null},pets:[]};
 const live={ready:s.ready,epoch:s.epoch,pending:new Set(),motion:new Map([[0,{...s.latest[0],cell:[...reported]}]])};
 const worldPreview={nav,sim,live,liveWorld:s.world,memberContext:()=>({ready:true})};
 const window={worldPreview,memberSelectionUI:{snapshot:()=>({mode:'single',actors:[{slot:1,generation:1}]})}};
 const ownerChannel0=eval('('+owner+')')();
 const ownerHintChannel1=eval('('+petHint+')')();
 const boundedHint=eval('('+fs.readFileSync(path.join(O,'owner-pet-channel1-hint.txt'),'utf8')+')')();
 if(JSON.stringify(boundedHint)!==JSON.stringify(ownerHintChannel1))throw Error('Hint id bound unexpectedly changed actual candidate');
 sim.pets=[{serverSlot:1,generation:1,cell:{x:from[0],y:from[1]},history:[],action:null,route:[],segment:null}];
 live.motion.set(1,{slot:1,generation:1,cell:[...reported],target:[...reported],position_source:scenario.startsWith('same')?'owner_projection':'owner_stationary_report',position_valid:!scenario.startsWith('same')});
 const actualPredicate=eval('('+candidate+')')(null);
 const diagnostics=Object.values(s.world.entities).filter(e=>e.kind===4&&e.resource===197&&e.hp>0&&e.status!==1).map(e=>({key:e.key,entry_generation:e.entry_generation,hp:e.hp,cell:e.cell,target:e.target,distance:Math.max(Math.abs(from[0]-e.cell[0]),Math.abs(from[1]-e.cell[1])),paths:[e.cell,...(e.target?[e.target]:[])].flatMap(to=>[from,reported].map(start=>{const p=nav.findNative({x:start[0],y:start[1]},{x:to[0],y:to[1]},1);return{from:start,to,status:p.status,points:p.path.length,foreign_metadata:p.path.filter(v=>attr(v)>=100).map(v=>({cell:[v.x,v.y],attribute:attr(v)})),qualifies:p.status==='ok'&&p.path.length>0&&p.path.length<=25&&p.path.every(v=>attr(v)<100)};}))}));
 output.push({scenario,actual_epoch_input:s.epoch,actual_new66:false,actual_summon:false,local_assumption:from,reported_assumption:reported,ui_sync_verified:false,hypothetical_consistent_generation:1,ownerChannel0,ownerHintChannel1,petCandidate:actualPredicate,diagnostics});
}
if(JSON.stringify(s)!==frozen)throw Error('Input mutation');
fs.writeFileSync(path.join(O,'result.json'),JSON.stringify(output,null,2)+'\n');
console.log(JSON.stringify(output.map(r=>({scenario:r.scenario,ownerChannel0:r.ownerChannel0.candidates.map(x=>x.entity.key),ownerHintChannel1:r.ownerHintChannel1.candidates.map(x=>x.entity.key),petCandidate:r.petCandidate.candidates.map(x=>({key:x.entity.key,points:x.paths.map(p=>p.path.length)})),diagnostics:r.diagnostics})),null,2));
