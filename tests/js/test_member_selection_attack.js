'use strict';
const assert=require('node:assert/strict');
global.window={};global.document={getElementById:()=>({checked:true})};
require('../../web/gameplay-ui.js');
let selected;
window.memberSelectionUI={snapshot:()=>structuredClone(selected)};
function fixture(){
 const ui=Object.create(window.GameplayUI.prototype);
 Object.assign(ui,{world:{player:{entity_id:22,hp:100,status:0},entities:{'4:9':{kind:4,id:9,resource:2,entry_generation:3,hp:100,status:0}},pets:{'0:0':{storage:0,slot:0,generation:9,resource:543,variant:0,hp:100,status:0},'0:2':{storage:0,slot:2,generation:11,resource:545,variant:0,hp:100,status:0}}},selected:'4:9',generation:0,v:{live:{epoch:7,generation:3,ready:true}}});
 const sent=[];ui.post=async(path,body)=>{sent.push({path,body})};ui.note=()=>{};ui.paint=()=>{};
 return {ui,sent};
}
const choose=(mode,actors)=>{selected={mode,epoch:7,entry_generation:4,revision:1,actors}};
(async()=>{
 choose('single',[{slot:3,generation:11}]);let {ui,sent}=fixture();await ui.attack();assert.deepEqual(sent,[{path:'/api/attack',body:{target:'4:9',expected_target:{resource:2,entry_generation:3},actor:2,generation:11}}]);
 choose('single',[{slot:0,generation:0}]);({ui,sent}=fixture());await ui.attack();assert.deepEqual(sent,[{path:'/api/attack',body:{target:'4:9',expected_target:{resource:2,entry_generation:3},actor:3}}]);
 choose('all',[{slot:0,generation:0},{slot:1,generation:9},{slot:3,generation:11}]);({ui,sent}=fixture());await ui.attack();assert.deepEqual(sent.map(r=>r.body.actor),[3,0,2]);
 choose('none',[]);({ui,sent}=fixture());await ui.attack();assert.deepEqual(sent,[]);
 choose('single',[{slot:3,generation:10}]);({ui,sent}=fixture());await ui.attack();assert.deepEqual(sent,[]);
 choose('all',[{slot:0,generation:0},{slot:1,generation:9}]);({ui,sent}=fixture());ui.post=async(path,body)=>{sent.push({path,body});selected.revision++};await assert.rejects(()=>ui.attack(),/参战选择已变化/);assert.deepEqual(sent.map(r=>r.body.actor),[3]);
 choose('single',[{slot:3,generation:11}]);({ui,sent}=fixture());selected.epoch=6;await ui.attack();assert.deepEqual(sent,[]);
 choose('all',[{slot:0,generation:0},{slot:1,generation:9}]);({ui,sent}=fixture());await ui.attack();assert.ok(sent.every(r=>JSON.stringify(r.body.expected_target)===JSON.stringify({resource:2,entry_generation:3})));
 choose('all',[{slot:0,generation:0},{slot:1,generation:9}]);({ui,sent}=fixture());ui.post=async(path,body)=>{sent.push({path,body});ui.world.entities['4:9']={...ui.world.entities['4:9'],entry_generation:4}};await assert.rejects(()=>ui.attack(),/目标已变化/);assert.equal(sent.length,1);assert.equal(sent[0].body.expected_target.entry_generation,3);
 for(const bad of [undefined,0,true,1.5]){choose('single',[{slot:0,generation:0}]);({ui,sent}=fixture());ui.world.entities['4:9'].entry_generation=bad;await assert.rejects(()=>ui.attack(),/目标身份未完整同步/);assert.equal(sent.length,0)}
 console.log('10 selected-member ordinary attack dispatch groups passed; synthetic only');
})().catch(e=>{console.error(e);process.exitCode=1});
