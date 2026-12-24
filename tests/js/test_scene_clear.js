'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const vm=require('node:vm'),fs=require('node:fs');
test('scene boundary silences old effects, preserving user choice only during map changes',()=>{
 const env={document:{getElementById:()=>({})},cancelAnimationFrame(){}};
 vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/src/world/view.js','utf8'),env);
 const events=[];
 const view={feedback:{reset:()=>events.push('reset')},sounds:{enabled:{checked:true},
  silence:()=>events.push('silence'),clear:()=>events.push('close')},
  effects:{parentElement:{hidden:false}},minimap:{clear(){}},music:{clear:()=>events.push('music')},
  game:{clear(){}},closeMenu(){},actors:new Map(),peers:{replaceChildren(){}},dest:{replaceChildren(){}},
  canvas:{dataset:{},removeAttribute(){}},ctx:{clearRect(){}}};
 env.RemakeWorld.prototype.clear.call(view,true);
 assert.deepEqual(events.splice(0),['reset','silence']);
 assert.equal(view.sounds.enabled.checked,true);
 assert.equal(view.effects.parentElement.hidden,false);
 env.RemakeWorld.prototype.clear.call(view);
 assert.deepEqual(events,['reset','silence','close','music']);
 assert.equal(view.sounds.enabled.checked,false);
 assert.equal(view.effects.parentElement.hidden,true);
});
