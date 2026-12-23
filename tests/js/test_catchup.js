'use strict';
const assert=require('node:assert/strict'),N=require('../../web/src/world/navigation.js');
// Values derived from 0x4262c0's two integer divisions and x87 truncation.
assert.equal(N.catchupBudget(5,320,0),5);
assert.equal(N.catchupBudget(5,320,24),5);
assert.equal(N.catchupBudget(5,320,680),8); // 320 / (64 - 27)
assert.equal(N.catchupBudget(5,320,1200),20); // 320 / (64 - 48)
assert.equal(N.catchupBudget(5,320,1600),32);
assert.equal(N.catchupBudget(5,0,1),32);
const nav=new N.Navigation(40,40,new Uint8Array(1600));
assert.equal(nav.nativeDistance({x:10,y:10},{x:15,y:15}),320);
assert.equal(nav.nativeDistance({x:10,y:10},{x:5,y:15}),160);
const s=new N.Simulation(nav,{x:10,y:10},{x:9,y:9});s.serverClock=()=>11000;
for(let i=0;i<4;i++)s.queueUpdate(i,{x:15-i,y:15-i},{deadline:10000});s.flushUpdates();
const before={...s.player.pos};s.tick();assert.equal(s.player.budget,8);assert.equal(s.clockShift,680);
assert.equal(s.catchupEvents.length,1);assert.equal(s.pet.budget,5);
assert.equal(s.player.pos.x-before.x,8);assert.deepEqual(s.player.cell,{x:10,y:10});
// UINT32 wrap and repeated target update don't cause a teleport or erase progress.
const wrap=new N.Simulation(nav,{x:10,y:10},{x:9,y:9});wrap.serverClock=()=>500;
wrap.queueUpdate(0,{x:15,y:15},{deadline:0xffffff00});wrap.flushUpdates();wrap.tick();assert.equal(wrap.player.deadline,64);assert.equal(wrap.clockShift,436);
console.log('Native catch-up: integer ratio, cap, shared clock adjustment, no teleport, UINT32 wrap passed');
