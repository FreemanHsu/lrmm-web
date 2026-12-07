'use strict';
// T293 independent review: production UI/dispatcher/LiveConnection, synthetic
// DOM and in-memory transport only. No browser, gateway or persistent assets.
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {setup, clone, receipt: summonReceipt} = require('./test_pet_ui_review.js');
const rows = require('./pet_pocket_move_rows.json');
const tests = [];
const test = (name, run) => tests.push({name, run});
const moveReceipt = (b, status='pending') => ({kind:'pet_pocket_move', epoch:b.epoch,
 request_id:b.request_id, source_slot:b.source_slot, target_slot:b.target_slot,
 source_generation:b.expected_source.generation,
 target_generation:b.expected_target?.generation??null, status});
const recallReceipt = (b, status='pending') => ({kind:'pet_recall', epoch:b.epoch,
 request_id:b.request_id, active_slot:b.active_slot, pocket_slot:0,
 source_generation:b.expected_source.generation, status});
function record(row, changes={}) {
 const p = clone(row), raw = Buffer.from(p.record_hex, 'hex');
 Object.assign(p, changes);
 raw[1] = p.slot; raw[30] = p.variant; raw[101] = p.equipment_slots;
 p.origin.slot = p.slot;
 p.record_hex = p.origin.record_hex = raw.toString('hex');
 p.raw_hash = p.origin.raw_hash = createHash('sha256').update(raw).digest('hex');
 return p;
}
async function fixture() {
 const x = await setup(), state = clone(x.state);
 state.world.pets = clone(rows);
 state.world.pets['0:1'] = {...clone(rows['1:19']), storage:0, slot:1, generation:9};
 state.latest.push({slot:2, generation:9, motion_revision:0, cell:[1,1], target:[1,1]});
 await x.snapshot(state);
 x.choose = (source=0, target=1) => {
  x.$('pet-move-source').value = String(source);
  x.$('pet-move-target').value = String(target);
  x.w.petUI.select('pet_pocket_move');
 };
 x.owner = pets => x.emit('owner_pets', {revision:x.live.ownerRevision+1,
  pets, actors_added:[], actors_removed:[], pending_cancelled_slots:[]});
 return x;
}
function nextOperation(x, kind) {
 if (kind==='pet_pocket_move') x.choose(19,18);
 else if (kind==='pet_summon') {
  x.$('pet-summon-source').value='19'; x.$('pet-summon-target').value='2';
  x.w.petUI.select(kind);
 } else {
  x.$('pet-recall-source').value='1'; x.w.petUI.select(kind);
 }
 return x.w.petUI.submit(kind);
}
const receiptFor = (kind, body, status='pending') => kind==='pet_pocket_move'
 ? moveReceipt(body,status) : kind==='pet_summon'
 ? summonReceipt(body,status) : recallReceipt(body,status);

test('every pocket source and empty target supports packet variant/count matrix without sending', async () => {
 const x = await fixture();
 let choices = 0;
 for (const variant of [0,1]) for (const equipment_slots of [0,1,2,3]) {
  for (let source=0; source<20; source++) {
   const p = record(rows['1:0'], {slot:source, variant, equipment_slots});
   x.w.petUI.world.pets = {[`1:${source}`]:p};
   x.w.petUI.paint();
   assert.deepEqual(x.$('pet-move-target').children.slice(1).map(o=>o.value),
    Array.from({length:20},(_,i)=>String(i)));
   for (let target=0; target<20; target++) {
    x.choose(source,target);
    assert.equal(x.$('pet-move-confirm').disabled, source===target);
    if (source!==target) {
     assert.deepEqual(clone(x.w.petUI.selection.source),p);
     choices++;
    }
   }
   x.$('pet-move-cancel').onclick();
   assert.equal(x.w.petUI.selection,null);
  }
 }
 assert.equal(choices,3040); assert.equal(x.requests.length,0);
});

test('all 118 non-address bytes distinguish swaps except own and equipment durations', async () => {
 const x = await fixture();
 // Protocol time fields: own duration/timestamp and all three equipment durations.
 const timeBytes = new Set([92,93,94,95,96,97,98,99,104,105,106,107,
  110,111,112,113,116,117,118,119]);
 for (let byte=2; byte<120; byte++) {
  const other=record(rows['1:0'],{slot:19,generation:99});
  const raw=Buffer.from(other.record_hex,'hex'); raw[byte]^=1;
  other.record_hex=other.origin.record_hex=raw.toString('hex');
  // These are deliberate single-byte comparison probes, not new parsed packets.
  x.w.petUI.world.pets['1:19']=other;
  x.choose(0,19);
  assert.equal(x.$('pet-move-confirm').disabled,timeBytes.has(byte),`byte ${byte}`);
 }
 assert.equal(x.requests.length,0);
});

test('nested full-row changes between selection and submit cannot use a stale preimage', async () => {
 for (const side of [0,19]) for (const mutate of [
  p=>p.stats[0]++, p=>p.equipment_items[2]++, p=>p.origin.raw_hash+='changed',
  p=>p.extra_public_field={changed:true}
 ]) {
  const x=await fixture(); x.choose(0,19);
  const frozen=clone(x.w.petUI.selection);
  mutate(x.w.petUI.world.pets[`1:${side}`]);
  // No owner event or paint occurs before the user's final confirm.
  await x.w.petUI.submit('pet_pocket_move');
  assert.equal(x.requests.length,0);
  assert.deepEqual(clone(x.w.petUI.selection.source),frozen.source);
  assert.deepEqual(clone(x.w.petUI.selection.target),frozen.target);
 }
});

test('move/recall share the flight and survive an older HTTP resolve or reject', async () => {
 for (const firstKind of ['pet_pocket_move','pet_recall']) for (const late of ['resolve','reject']) {
  const x=await fixture();
  const first=nextOperation(x,firstKind),a=x.requests[0];
  assert.equal(x.$('pet-move-source').disabled,true);
  assert.equal(x.$('pet-recall-source').disabled,true);
  await x.emit('pet_operation',{operation:receiptFor(firstKind,a.body,'confirmed')});
  assert.equal(x.w.petUI.busy,false);
  const nextKind=firstKind==='pet_pocket_move'?'pet_recall':'pet_pocket_move';
  const second=nextOperation(x,nextKind),b=x.requests[1];
  assert.ok(b);
  const pending=clone(x.w.petUI.world.pet_operation);
  if (late==='resolve') a.resolve(receiptFor(firstKind,a.body));
  else a.reject(Error('late HTTP'));
  await first;
  const actual=clone(x.w.petUI.world.pet_operation),sending=x.w.petUI.sending;
  b.resolve(receiptFor(nextKind,b.body)); await second;
  assert.deepEqual(actual,pending); assert.equal(sending,true);
  assert.equal(x.sources.length,0); assert.equal(x.w.petUI.busy,true);
 }
});

for (const kind of ['pet_pocket_move','pet_summon','pet_recall']) {
 for (const order of ['before','after']) {
  test(`old move SSE ${order} newer ${kind} HTTP cannot erase its pending lock`, async () => {
   const x=await fixture(); x.choose(0,1);
   const first=x.w.petUI.submit('pet_pocket_move'),a=x.requests[0];
   // Deliver the first operation's pending and both owner projections in order.
   // Its terminal HTTP then overtakes only its final SSE, a separate transport.
   await x.emit('pet_operation',{operation:moveReceipt(a.body)});
   const pets=clone(x.w.petUI.world.pets); delete pets['1:0']; await x.owner(pets);
   pets['1:1']=record(rows['1:0'],{slot:1,generation:10}); await x.owner(pets);
   a.resolve(moveReceipt(a.body,'confirmed')); await first;
   const second=nextOperation(x,kind),b=x.requests[1]; assert.ok(b);
   const expected=clone(x.w.petUI.world.pet_operation);
   if (order==='before') await x.emit('pet_operation',{operation:moveReceipt(a.body,'confirmed')});
   b.resolve(receiptFor(kind,b.body)); await second;
   if (order==='after') await x.emit('pet_operation',{operation:moveReceipt(a.body,'confirmed')});
   const observed={request_id:x.w.petUI.world.pet_operation.request_id,
    status:x.w.petUI.world.pet_operation.status,busy:x.w.petUI.busy,
    transferLocked:x.w.inventoryTransferUI.locked(),posts:x.requests.length};
   // All promises are settled before asserting, including a failing regression.
   assert.deepEqual(observed,{request_id:expected.request_id,status:'pending',
    busy:true,transferLocked:true,posts:2},'older same-stream receipt must not replace the newer local intent');
   assert.deepEqual(clone(x.w.petUI.world.pet_operation),expected);
  });
 }
}

test('same-epoch stale snapshot cannot replace a newer pending receipt after HTTP settles', async () => {
 const x=await fixture(); x.choose(0,1);
 const first=x.w.petUI.submit('pet_pocket_move'),a=x.requests[0];
 a.resolve(moveReceipt(a.body,'confirmed')); await first;
 const second=nextOperation(x,'pet_pocket_move'),b=x.requests[1];
 b.resolve(moveReceipt(b.body)); await second;
 const pending=clone(x.w.petUI.world.pet_operation),state=clone(x.state);
 state.world.pet_operation=moveReceipt(a.body,'confirmed');
 await x.snapshot(state);
 assert.deepEqual(clone(x.w.petUI.world.pet_operation),pending);
 assert.equal(x.w.petUI.busy,true);
 assert.equal(x.w.inventoryTransferUI.locked(),true);
});

test('a legitimate unseen external request is accepted and supersedes the prior result', async () => {
 const x=await fixture(); x.choose();
 const first=x.w.petUI.submit('pet_pocket_move'),a=x.requests[0];
 a.resolve(moveReceipt(a.body,'confirmed')); await first;
 const external={...moveReceipt(a.body),request_id:'external-new',source_slot:19,
  target_slot:18,source_generation:rows['1:19'].generation};
 await x.emit('pet_operation',{operation:external});
 assert.deepEqual(clone(x.w.petUI.world.pet_operation),external);
 assert.equal(x.w.petUI.busy,true);
 await x.emit('pet_operation',{operation:moveReceipt(a.body,'confirmed')});
 assert.deepEqual(clone(x.w.petUI.world.pet_operation),external);
 await x.emit('pet_operation',{operation:{...external,status:'confirmed'}});
 assert.equal(x.w.petUI.busy,false);
});

test('new epoch and explicit clear reset old IDs without accepting old-epoch events', async () => {
 for (const reset of ['epoch','clear']) {
  const x=await fixture(); x.choose();
  const first=x.w.petUI.submit('pet_pocket_move'),a=x.requests[0];
  a.resolve(moveReceipt(a.body,'confirmed')); await first;
  const second=nextOperation(x,'pet_pocket_move'),b=x.requests[1];
  b.resolve(moveReceipt(b.body,'confirmed')); await second;
  const state=clone(x.state); state.world.pet_operation=null;
  if (reset==='epoch') state.epoch=6;
  else x.w.petUI.clear();
  await x.snapshot(state);
  if (reset==='epoch') {
   await x.emit('pet_operation',{epoch:5,operation:moveReceipt(a.body,'confirmed')});
   assert.equal(x.w.petUI.world.pet_operation,null);
  }
  const current={...moveReceipt(a.body),epoch:x.live.epoch};
  await x.emit('pet_operation',{operation:current});
  assert.deepEqual(clone(x.w.petUI.world.pet_operation),current);
  assert.equal(x.w.petUI.busy,true);
 }
});

test('same-epoch null snapshot resets an old receipt when no HTTP remains unresolved', async () => {
 for (const status of ['pending','confirmed','conflict','unconfirmed']) {
  const x=await fixture(); x.choose();
  const flight=x.w.petUI.submit('pet_pocket_move'),a=x.requests[0];
  a.resolve(moveReceipt(a.body,status)); await flight;
  assert.equal(x.w.petUI.sending,false);
  const state=clone(x.state); state.world.pet_operation=null;
  await x.snapshot(state);
  assert.equal(x.w.petUI.world.pet_operation,null,`empty snapshot must reset old ${status}`);
  assert.equal(x.w.petUI.busy,false);
  assert.equal(x.w.inventoryTransferUI.locked(),false);
  x.choose(); assert.equal(x.$('pet-move-confirm').disabled,false);
  assert.equal(x.requests.length,1);
 }
});

test('same-epoch null snapshot retains the gate while its HTTP is unresolved', async () => {
 const x=await fixture(); x.choose();
 const flight=x.w.petUI.submit('pet_pocket_move'),a=x.requests[0];
 const pending=clone(x.w.petUI.world.pet_operation);
 const state=clone(x.state); state.world.pet_operation=null;
 await x.snapshot(state);
 const observed={operation:clone(x.w.petUI.world.pet_operation),
  sending:x.w.petUI.sending,busy:x.w.petUI.busy,
  transferLocked:x.w.inventoryTransferUI.locked()};
 // Settle the old transport before assertions; its obsolete world uses the
 // existing read-refresh recovery, never a second operation POST.
 a.resolve(moveReceipt(a.body)); await flight;
 assert.deepEqual(observed,{operation:pending,sending:true,busy:true,transferLocked:true});
 assert.equal(x.requests.length,1);
});

test('HTTP-only confirmed or legal rejected receipt immediately repaints all pet controls', async () => {
 for (const kind of ['pet_pocket_move','pet_summon','pet_recall']) {
  for (const status of kind==='pet_pocket_move'?['confirmed']:['confirmed','rejected']) {
   const x=await fixture(),flight=nextOperation(x,kind),a=x.requests[0];
   assert.equal(x.$('pet-move-source').disabled,true);
   a.resolve(receiptFor(kind,a.body,status)); await flight;
   assert.equal(x.w.petUI.busy,false);
   assert.equal(x.w.petUI.gate(),'');
   // No SSE, extra paint or second selection may be needed to unblock the DOM.
   for (const action of ['move','summon','recall']) {
    assert.equal(x.$(`pet-${action}-source`).disabled,false,`${kind}/${status}/${action}`);
    assert.equal(x.$(`pet-${action}-confirm`).disabled,true,'finished choice must be cleared');
    assert.match(x.$(`pet-${action}-status`).textContent,status==='confirmed'?/服务器已确认/:/服务器拒绝/);
   }
   assert.equal(x.sources.length,0); assert.equal(x.requests.length,1);
  }
 }
});

test('move HTTP rejected remains invalid and cannot repaint an unlocked operation', async () => {
 const x=await fixture(),flight=nextOperation(x,'pet_pocket_move'),a=x.requests[0];
 a.resolve(moveReceipt(a.body,'rejected')); await flight;
 assert.equal(x.w.petUI.world.pet_operation.status,'unconfirmed');
 assert.equal(x.w.petUI.busy,true);
 for (const action of ['move','summon','recall']) {
  assert.equal(x.$(`pet-${action}-source`).disabled,true);
  assert.doesNotMatch(x.$(`pet-${action}-status`).textContent,/服务器拒绝/);
 }
 assert.equal(x.requests.length,1); assert.equal(x.sources.length,1);
});

(async()=>{
 let failures=0;
 for(const {name,run} of tests) {
  try { await run(); console.log('PASS '+name); }
  catch(error) { failures++; console.error('FAIL '+name+': '+error.message); }
 }
 console.log(`T293: ${tests.length-failures}/${tests.length} passed`);
 if(failures) process.exitCode=1;
})().catch(error=>{console.error(error);process.exitCode=1});
