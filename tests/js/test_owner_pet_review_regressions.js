'use strict';
// T139: production GameplayUI handler, no browser, HTTP, server, or assets.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const context={window:{},structuredClone,performance:{now:()=>0},document:{getElementById:()=>({checked:true})}};
vm.createContext(context);
vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),context);
(async()=>{
 const live={ready:true,epoch:1,generation:1};
 const world={player:{entity_id:22},pets:{'0:0':{storage:0,slot:0,generation:7,hp:100,resource:419}},
  entities:{'4:27':{kind:4,id:27,resource:101,entry_generation:1,status:0,hp:100}},combat:{target:null}};
 const ui=Object.create(context.window.GameplayUI.prototype);
 Object.assign(ui,{v:{live},world,selected:'4:27',generation:0,fighting:new Set(),note(){},paint(){}});
 const calls=[];
 ui.post=async(path,data)=>{
  calls.push({path,data});
  // upsertRemote replaces an object even on an ordinary same-monster update.
  if(calls.length===1)world.entities['4:27']={...world.entities['4:27'],hp:99,cell:[11,10]};
 };
 await ui.attack();
 assert.deepEqual(calls.map(call=>[call.path,call.data.actor,call.data.generation]),[
  ['/api/attack',3,undefined],['/api/attack',0,7],
 ]);
 calls.length=0;
 ui.post=async(path,data)=>{
  calls.push({path,data});
  if(calls.length===1){
   ui.event({type:'entity_removed',epoch:1,key:'4:27'});
   delete world.entities['4:27'];
   world.entities['4:27']={kind:4,id:27,resource:101,entry_generation:2,status:0,hp:100};
   // Even returning selection to the same key cannot revive the old intent.
   ui.selected='4:27';
  }
 };
 await assert.rejects(ui.attack(),/会话或目标已变化/);
 assert.equal(calls.length,1);
 console.log('T139 review regressions: ordinary target updates continue; removed/reused/reselected target cancels old attack');
})().catch(error=>{console.error(error);process.exitCode=1});
