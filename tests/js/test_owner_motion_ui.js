'use strict';
// Synthetic state/transport: UI revocation only; normal navigation is covered by T973.
const assert=require('node:assert/strict');
const {setup,state,copy}=require('./test_monster_stun_integration');
function moving(){
 const x=setup(),ui=x.w.monsterStunUI,o=x.live.motion.get(0);
 o.target=[102,100];o.motion_revision=1;
 const proof={epoch:3,entry_generation:1,generation:2,kind:'move',confirmed:true,target:[102,100],motion_revision:1};
 x.s.world.owner_motion_eligibility=copy(proof);
 x.s.world.map_collision={epoch:3,entry_generation:1,revision:1,map_sha256:'a'.repeat(64)};
 const envelope={mode:'reported_motion_envelope',cell:[100,100],target:[102,100],destination:[101,100],bound:2,checked_cells:25,native_score:4};
 ui.v.ownerMotionEnvelope=()=>envelope;
 return {...x,ui,o,proof,envelope};
}
(async()=>{
 let groups=0;
 for(const mutate of [x=>x.o.motion_revision++,x=>x.o.target=[103,100],x=>x.o.cell=[101,100],x=>x.s.world.owner_motion_eligibility.generation++,x=>x.s.world.owner_motion_eligibility=null,x=>x.s.world.map_collision.revision++,x=>x.ui.selected().cell=[102,100],x=>x.ui.v.ownerMotionEnvelope=()=>null]){
  const x=moving();assert.equal(x.ui.select(),true);mutate(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);groups++;
 }
 {
  const x=moving(),before=copy(x.o);assert.equal(x.ui.select(),true);x.ui.cancel();assert.equal(x.calls.length,0);assert.deepEqual(x.o,before);
  assert.equal(x.ui.select(),true);const flight=x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.calls[0].path,'/api/skill/monster-stun');assert.deepEqual(x.calls[0].body.target,{key:'4:17',resource:208,entry_generation:7});assert.equal(Object.hasOwn(x.calls[0].body,'owner_motion_eligibility'),false);x.calls[0].resolve({});await flight;assert.deepEqual(x.o,before);groups++;
 }
 {
  const x=moving();assert.equal(x.ui.select(),true);await x.emit('owner_motion_eligibility',{state:{...x.proof,generation:3,confirmed:false,motion_revision:null}});assert.equal(x.ui.preview,null);assert.equal(x.s.world.owner_motion_eligibility.generation,3);
  await x.emit('owner_motion_eligibility',{epoch:2,state:x.proof});assert.equal(x.s.world.owner_motion_eligibility.generation,3);
  await x.emit('owner_motion_eligibility',{state:{...x.proof,extra:true}});assert.equal(x.s.world.owner_motion_eligibility,null);groups++;
 }
 {
  const x=moving();x.ui.v.ownerMotionEnvelope=()=>null;assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0);x.o.target=x.o.cell.slice();assert.equal(x.ui.select(),true);x.ui.cancel();groups++;
 }
 console.log(`${groups} owner motion UI groups passed (synthetic; no real navigation/cast)`);
})().catch(e=>{console.error(e);process.exitCode=1});
