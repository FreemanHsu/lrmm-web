'use strict';
const assert=require('node:assert/strict'),N=require('../../web/navigation.js');
const actor=(slot=0)=>({serverSlot:slot,generation:slot?9:0,variant:0,cell:{x:2,y:2},history:[{x:2,y:2}],route:[],segment:null});
{
 const nav=new N.Navigation(16,16,new Uint8Array(256)),a=actor(3),before=JSON.stringify(a);
 const p=N.planActorMove(nav,a,{x:4,y:2});
 assert.equal(p.status,'ok');assert.deepEqual(p.actors,[{slot:3,generation:9,target:[4,2]}]);assert.equal(p.actors.length,1);assert.equal(JSON.stringify(a),before);
 assert.equal(N.planActorMove(nav,{...a,variant:1},{x:4,y:2}).status,'invalid-party');
 const clipped=N.planActorMove(nav,a,{x:10,y:2},{maxSteps:2,maxNativeSteps:2});assert.equal(clipped.shortened,true);assert.deepEqual(clipped.target,{x:4,y:2});
 const zero=N.planActorMove(nav,a,{x:2,y:2});assert.equal(zero.path.length,1);
}
{
 const flags=new Uint8Array(256);flags[4*16+2]=1;
 const nav=new N.Navigation(16,16,flags),goal={x:4,y:2};
 for(const route of ['native','astar']){
  assert.equal(N.planActorMove(nav,actor(0),goal,{route}).status,'blocked');
  assert.equal(N.planActorMove(nav,actor(3),goal,{route}).status,'ok');
 }
 flags[4*16+2]=2;nav.replaceCollision(flags);
 for(const route of ['native','astar']){
  assert.equal(N.planActorMove(nav,actor(0),goal,{route}).status,'ok');
  assert.equal(N.planActorMove(nav,actor(3),goal,{route}).status,'blocked');
 }
}
global.window={};require('../../web/live-connection.js');
function live(){const c=new window.LiveConnection(()=>{},()=>{},()=>{});Object.assign(c,{ready:true,epoch:7,generation:4,ownerRevision:1,ownerPets:{'0:2':{generation:9,variant:0}},slots:[0,3],motion:new Map([[0,{generation:0}],[3,{generation:9}]]),targets:new Map([[0,[2,2]],[3,[2,2]]])});return c}
(async()=>{
 let c=live(),requests=[];c.post=async(path,body)=>{requests.push({path,body});return {}};
 const a={slot:3,generation:9,target:[4,2]};await c.moveActor(a);a.target[0]=99;
 assert.deepEqual(requests,[{path:'/api/move-actor',body:{epoch:7,actor:{slot:3,generation:9,target:[4,2]}}}]);assert.deepEqual([...c.pending],[3]);
 await assert.rejects(()=>c.moveActor({slot:0,generation:0,target:[3,2]}));assert.equal(requests.length,1);
 for(const bad of [{slot:2,generation:9,target:[3,2]},{slot:3,generation:8,target:[3,2]},{slot:3,generation:9,target:[true,2]},{slot:3,generation:9,target:[3,2],extra:1}]){
  c=live();let writes=0;c.post=async()=>{writes++};await assert.rejects(()=>c.moveActor(bad));assert.equal(writes,0);
 }
 c=live();c.ownerPets['0:2'].variant=1;c.post=async()=>assert.fail('variant1 sent');await assert.rejects(()=>c.moveActor({slot:3,generation:9,target:[4,2]}));
 c=live();c.post=async()=>{c.generation++;c.pending=new Set([0]);throw Error('old request')};await assert.rejects(()=>c.moveActor({slot:3,generation:9,target:[4,2]}));assert.deepEqual([...c.pending],[0]);
 c=live();c.post=async()=>({});await c.moveActor({slot:3,generation:9,target:[2,2]});assert.equal(c.pending.size,0);
 console.log('Selected-member pure navigation and transport guards passed');
})().catch(e=>{console.error(e);process.exitCode=1});
