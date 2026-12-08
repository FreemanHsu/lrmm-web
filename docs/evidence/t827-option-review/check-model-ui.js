'use strict';
// Replay actual Python model public output into the existing UI VM harness.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const repo=path.resolve(__dirname,'../../..'),harness=path.join(repo,'tests/js/test_equipment_enchant_ui.js');
const prefix=fs.readFileSync(harness,'utf8').split('const tests=[];')[0];
const sandbox={require,__dirname:path.dirname(harness)};
vm.runInNewContext(prefix+'\nglobalThis.makeUI=setup;globalThis.makeState=state;',sandbox);
const data=JSON.parse(fs.readFileSync(path.join(__dirname,'model-traces.json')));
let snapshots=0,histories=0;
for(const trace of data.traces){
 const s=sandbox.makeState();s.enchant_capability=data.capability;s.enchant_capabilities=data.capabilities;
 const before=trace.snapshots[0];s.world.inventory.pocket={4:before.material,5:before.target};
 const x=sandbox.makeUI(s);
 for(const op of trace.snapshots){
  assert.equal(x.ui.applyOperation(op),true,trace.name+' '+op.status);
  assert.deepEqual(JSON.parse(JSON.stringify(x.ui.operation)),op,trace.name);snapshots++;
 }
 const last=trace.snapshots.at(-1);
 if(['conflict','unconfirmed'].includes(last.status)){
  const next=sandbox.makeState();next.epoch=4;next.enchant_capability=data.capability;next.enchant_capabilities=data.capabilities;
  next.world.inventory_previous={original_epoch:3,prior_session:true,operation:last};
  x.live.epoch=4;x.live.generation=2;x.ui.sync(next,2);
  assert.deepEqual(JSON.parse(JSON.stringify(x.ui.previous.operation)),last,trace.name+' history');
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);histories++;
 }
 assert.equal(x.calls.length,0,trace.name+' must not send');
}
console.log(JSON.stringify({traces:data.traces.length,snapshots,histories,posts:0,result:'PASS'},null,2));
