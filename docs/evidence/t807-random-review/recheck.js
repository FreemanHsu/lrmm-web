'use strict';
const assert=require('node:assert/strict');
const UI=require('../../web/equipment-enchant-ui.js');
const data=require('./contradictory.json');
const fresh=()=>Object.assign(Object.create(UI.prototype),{epoch:1,v:{live:{epoch:1,generation:1}},retired:new Set(),previous:null,flight:null,operation:null});
let ui=fresh();
assert.equal(ui.applyOperation(data.initial),true);
assert.equal(ui.applyOperation(data.partial),true);
assert.equal(ui.applyOperation(data.conflict),true);
assert.equal(ui.operation.status,'conflict');
for(const mutate of [o=>o.expected_after.target.option=2,o=>o.expected_after.target.count=2,o=>o.expected_after.material.count=99,o=>o.target.item=5910,o=>o.status='confirmed']){
 const bad=structuredClone(data.conflict);mutate(bad);assert.equal(fresh().applyOperation(bad),false);
}
console.log('T807 original Python-produced conflict accepted; 5 malformed or false-confirmed variants rejected');
