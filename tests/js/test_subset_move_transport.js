'use strict';
const assert=require('node:assert/strict');global.window=global;require('../../web/live-connection.js');
const actor=(slot,target=[14,14])=>({slot,generation:slot?7:0,target});
function live(){const c=new LiveConnection(()=>{},()=>{},()=>{});Object.assign(c,{ready:true,epoch:7,generation:4,ownerRevision:1,ownerPets:{'0:2':{generation:7,variant:0}},slots:[0,3],motion:new Map([[0,{generation:0,motion_revision:0}],[3,{generation:7,motion_revision:0}]]),targets:new Map([[0,[10,10]],[3,[10,10]]])});return c}
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
(async()=>{
 let c=live(),calls=[],d=deferred();c.post=(path,body)=>{calls.push({path,body});return d.promise};
 const input=[actor(0),actor(3)],moving=c.moveMembers(input);input[1].target[0]=99;
 assert.equal(calls.length,1);assert.equal(calls[0].path,'/api/move-members');assert.deepEqual(calls[0].body.actors,[actor(0),actor(3)]);
 await c.event({id:20,type:'request',epoch:7,source:'selected_members',slots:[0,3],targets:[[14,14],[14,14]]});
 await c.event({id:21,type:'wire_update',epoch:7,slot:3,generation:7,motion_revision:1,target:[14,14]});assert.deepEqual([...c.pending],[0,3]);
 await c.event({id:22,type:'wire_update',epoch:7,slot:0,generation:0,motion_revision:1,target:[14,14],request_id:20});assert.deepEqual([...c.pending],[3]);
 assert.equal(c.motion.get(0).motion_revision,0,'wire receipt does not advance delayed animation');
 // Backend fresh gate omitted pet wait because its target changed before write.
 d.resolve({request_id:20,waiting_slots:[]});await moving;assert.equal(c.pending.size,0);
 c=live();d=deferred();c.post=()=>d.promise;const unchanged=c.moveMembers([actor(0,[10,10]),actor(3,[10,10])]);assert.equal(c.pending.size,2);c.pending.clear();
 await assert.rejects(c.moveMembers([actor(0),actor(3)]),/等待/);await assert.rejects(c.moveActor(actor(0)),/等待/);await assert.rejects(c.move([[14,14],[14,14]]),/等待/);d.resolve({request_id:30,waiting_slots:[]});await unchanged;
 // Initial same target can become a real wait at the final backend gate.
 c=live();d=deferred();c.post=()=>d.promise;const reverse=c.moveMembers([actor(0,[10,10]),actor(3,[10,10])]);
 c.targets.set(3,[11,10]);d.resolve({request_id:35,waiting_slots:[3]});await reverse;assert.deepEqual([...c.pending],[3]);
 c.confirmMemberMove({epoch:7,slot:3,generation:7,request_id:35,motion_revision:2,target:[10,10]});assert.equal(c.pending.size,0);assert.equal(c.pending.confirmedRevisions.get(3),2);
 // Matching wire before HTTP must not re-add the already confirmed member.
 c=live();d=deferred();c.post=()=>d.promise;const earlier=c.moveMembers([actor(0),actor(3)]);
 await c.event({id:36,type:'request',epoch:7,source:'selected_members',slots:[0,3],targets:[[14,14],[14,14]]});
 c.confirmMemberMove({epoch:7,slot:3,generation:7,request_id:36,motion_revision:1,target:[14,14]});
 d.resolve({request_id:36,waiting_slots:[0,3]});await earlier;assert.deepEqual([...c.pending],[0]);
 // Old HTTP failure cannot clear a replacement pending Set in the same epoch.
 c=live();d=deferred();c.post=()=>d.promise;const old=c.moveMembers([actor(0),actor(3)]);c.pending=new Set([0]);d.reject(Error('late failure'));await assert.rejects(old);assert.deepEqual([...c.pending],[0]);
 c=live();c.post=async()=>({request_id:40,waiting_slots:[0,3]});await c.moveMembers([actor(0),actor(3)]);
 for(const bad of [{epoch:6},{generation:8},{request_id:39},{target:[15,14]},{motion_revision:0}]){
  c.confirmMemberMove({epoch:7,slot:3,generation:7,request_id:40,motion_revision:1,target:[14,14],...bad});assert.ok(c.pending.has(3));
 }
 await c.event({id:41,type:'wire_update',epoch:7,slot:3,generation:7,motion_revision:1,target:[14,14],request_id:40});assert.ok(!c.pending.has(3));
 // A superseding delayed update need not carry request_id; prior wire proof suffices.
 await c.event({id:42,type:'update',epoch:7,slot:3,generation:7,motion_revision:2,target:[15,14]});assert.deepEqual([...c.pending],[0]);
 for(const rows of [[],[actor(0)],[actor(3),actor(0)],[actor(0),actor(0)],[actor(0),actor(3,[true,14])]]){
  c=live();c.post=()=>assert.fail('invalid sent');await assert.rejects(c.moveMembers(rows));
 }
 c=live();let status='';c.onStatus=x=>{status=x};await c.event({id:50,type:'members_move_unconfirmed',epoch:7});await c.event({id:51,type:'phase',epoch:7,phase:'reconnecting'});assert.match(status,/部分发送/);
 console.log('Subset transport: single POST, pending ownership, early/delayed wire, same-target barrier, strict inputs and partial notice passed');
})().catch(e=>{console.error(e);process.exitCode=1});
