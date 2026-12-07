'use strict';
// T285: production PetUI + LiveConnection + world-player dispatcher.
// DOM, pets and HTTP/SSE transport are synthetic; no server or browser is used.
const assert = require('node:assert/strict');
const {setup, clone} = require('./test_pet_ui_review.js');
const tests = [];
const test = (name, run) => tests.push({name, run});

async function recallFlight() {
 const x = await setup(), state = clone(x.state);
 state.world.pets['0:1'] = {...clone(state.world.pets['1:0']), storage:0, slot:1, generation:9};
 state.latest.push({slot:2, generation:9, motion_revision:0, cell:[1,1], target:[1,1], budget:4, deadline:0});
 await x.snapshot(state);
 x.$('pet-recall-source').value = '1';
 x.w.petUI.select('pet_recall');
 x.flight = x.w.petUI.submit('pet_recall');
 x.request = x.requests[0];
 x.receipt = status => ({kind:'pet_recall', epoch:5, request_id:x.request.body.request_id,
  active_slot:1, pocket_slot:1, source_generation:9, status});
 return x;
}

async function authoritativeConversion(x) {
 const pets = clone(x.w.petUI.world.pets), source = pets['0:1'];
 delete pets['0:1'];
 pets['1:1'] = {...source, storage:1, slot:1, generation:10};
 await x.emit('owner_pets', {revision:2, pets, actors_added:[],
  actors_removed:[{slot:2,generation:9}], pending_cancelled_slots:[]});
}

for (const terminal of ['confirmed', 'rejected']) for (const late of ['resolve', 'reject']) {
 test(`${terminal} SSE permits next operation; old HTTP ${late} cannot replace it`, async () => {
  const x = await recallFlight();
  let next;
  try {
   if (terminal === 'confirmed') await authoritativeConversion(x);
   await x.emit('pet_operation', {operation:x.receipt(terminal)});
   assert.equal(x.w.petUI.world.pet_operation.status, terminal);
   // The authoritative terminal is sufficient. A dropped HTTP response must
   // not keep every asset/action gate locked for an unbounded time.
   assert.equal(x.w.petUI.busy, false, 'terminal receipt must release the shared pet gate before HTTP settles');
   assert.equal(x.w.inventoryTransferUI.locked(), false);
   assert.equal(x.$('pet-summon-source').disabled, false);
   x.select();
   next = x.w.petUI.submit();
   assert.equal(x.requests.length, 2, 'a new independent summon is allowed after the terminal');
   const newer = clone(x.w.petUI.world.pet_operation);
   if (late === 'resolve') x.request.resolve(x.receipt('pending'));
   else x.request.reject(Error('late HTTP failure'));
   await x.flight;
   assert.deepEqual(clone(x.w.petUI.world.pet_operation), newer, 'old HTTP cannot affect the new operation');
   assert.equal(x.w.petUI.sending, true, 'old finally cannot clear the new flight');
   assert.equal(x.sources.length, 0, 'old HTTP cannot force a read refresh over the newer operation');
  } finally {
   x.request.resolve(x.receipt('pending'));
   await x.flight;
   if (next) {
    x.requests[1].resolve(clone(x.w.petUI.world.pet_operation));
    await next;
   }
  }
 });
}

test('same-epoch authoritative confirmed snapshot releases the gate before old HTTP settles', async () => {
 const x = await recallFlight();
 try {
  const state = clone(x.state), source = state.world.pets['0:1'];
  delete state.world.pets['0:1'];
  state.world.pets['1:1'] = {...source, storage:1, slot:1, generation:10};
  state.world.pet_roster_revision = 2;
  state.world.pet_operation = x.receipt('confirmed');
  state.latest = state.latest.filter(actor => actor.slot !== 2);
  await x.snapshot(state);
  assert.equal(x.w.petUI.world.pet_operation.status, 'confirmed');
  assert.equal(x.w.petUI.busy, false, 'confirmed snapshot must not inherit an unresolved HTTP-only gate');
  assert.equal(x.$('pet-summon-source').disabled, false);
 } finally {
  x.request.resolve(x.receipt('pending'));
  await x.flight;
 }
 assert.equal(x.w.petUI.world.pet_operation.status, 'confirmed');
});

test('conflict and unconfirmed keep shared action gates locked after terminal SSE', async () => {
 for (const status of ['conflict', 'unconfirmed']) {
  const x = await recallFlight();
  try {
   await x.emit('pet_operation', {operation:x.receipt(status)});
   assert.equal(x.w.petUI.busy, true);
   x.select();
   await x.w.petUI.submit();
   assert.equal(x.requests.length, 1);
   assert.equal(x.w.inventoryTransferUI.locked(), true);
  } finally {
   x.request.resolve(x.receipt('pending'));
   await x.flight;
  }
  assert.equal(x.w.petUI.busy, true);
 }
});

test('same ID with mismatched terminal metadata cannot release an unresolved flight', async () => {
 for (const channel of ['SSE', 'snapshot']) for (const delta of [
  {kind:'pet_summon'}, {active_slot:0}, {source_generation:8}, {pocket_slot:2}
 ]) {
  const x = await recallFlight();
  try {
   // Lock the first valid destination before trying to change it.
   await x.emit('pet_operation', {operation:x.receipt('pending')});
   const bad = {...x.receipt('confirmed'), ...delta};
   if (channel === 'SSE') await x.emit('pet_operation', {operation:bad});
   else {
    const state = clone(x.state);
    state.world.pet_operation = bad;
    await x.snapshot(state);
   }
   assert.equal(x.w.petUI.busy, true, `${channel} ${JSON.stringify(delta)} cannot release flight`);
   x.select();
   await x.w.petUI.submit();
   assert.equal(x.requests.length, 1);
  } finally {
   x.request.resolve(x.receipt('pending'));
   await x.flight;
  }
 }
});

(async () => {
 let failures = 0;
 for (const {name, run} of tests) {
  try { await run(); console.log('PASS ' + name); }
  catch (error) { failures++; console.error('FAIL ' + name + ': ' + error.message); }
 }
 console.log(`T285: ${tests.length-failures}/${tests.length} passed`);
 if (failures) process.exitCode = 1;
})().catch(error => { console.error(error); process.exitCode = 1; });
