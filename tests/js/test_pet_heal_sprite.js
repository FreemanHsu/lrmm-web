/* Explicit target-pose step uses the real sprite path; no combat state mutation. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const sandbox={window:{},performance:{now:()=>1000}};vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),sandbox);
const UI=sandbox.window.GameplayUI,draws=[],actor={serverSlot:2,generation:7,pos:{x:40,y:50},action:0,direction:3,elapsed:9};
const steps=Array.from({length:21},(_,i)=>({texture:i+1,ms:50}));
const pack={clips:{'0:0':{duration:50,steps:[{texture:0,ms:50}]},'2:3':{duration:1050,steps},'5:3':{duration:50,steps:[{texture:22,ms:50}]}},textures:Array.from({length:23},(_,i)=>({sx:i,sy:0,w:1,h:1,dx:0,dy:0}))};
const ui=Object.create(UI.prototype);Object.assign(ui,{actorAssets:{2035:pack},images:{2035:{complete:true,naturalWidth:23}},attacks:new Map(),ctx:{drawImage:(...args)=>draws.push(args)},v:{camera:{x:0,y:0},sim:{pets:[actor]}},world:{player:{entity_id:22},pets:{'0:1':{resource:2035,generation:7,status:0}}}});
assert.equal(ui.pet(actor,0,{action:2,direction:3,step:20}),true);assert.equal(draws.at(-1)[1],21);
assert.equal(ui.attacks.size,0);assert.equal(actor.elapsed,9);assert.equal(actor.action,0);
ui.world.pets['0:1'].status=1;ui.pet(actor,0,{action:2,direction:3,step:20});assert.equal(draws.at(-1)[1],22);
ui.world.pets['0:1'].status=0;
for(const pose of [{action:2,direction:3,step:21},{action:2,direction:3,step:-1},{action:2,direction:9,step:0},{action:3,direction:3,step:0}]){ui.pet(actor,0,pose);assert.equal(draws.at(-1)[1],0)}
const count=draws.length;ui.pet({...actor},0,{action:2,direction:3,step:0});assert.equal(draws.length,count);
console.log('Pet heal target sprite: explicit full clip step, original direction, death priority and actor identity passed');
