'use strict';
// A numeric NPC resource must never resolve the same-number monster atlas.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const clip={steps:[{texture:0,ms:50}],duration:50};
const pack={clips:{'0:0':clip},textures:[{sx:0,sy:0,w:20,h:30,dx:-10,dy:-30}]};
const context={window:{},performance:{now:()=>1000},GAMEPLAY_ASSETS:{'383':pack}};
vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),context);
const calls=[],labels=[],monster={complete:true,naturalWidth:100,identity:'monster'},npc={complete:true,naturalWidth:100,identity:'npc'};
const ctx={drawImage:(...args)=>calls.push(args),beginPath(){},arc(){},fill(){},strokeText:t=>labels.push(t),fillText(){},fillRect(){}};
const ui=Object.create(context.window.GameplayUI.prototype);
Object.assign(ui,{v:{camera:{x:0,y:0},remoteActors:new Map()},ctx,images:{383:monster},attacks:new Map(),pos:()=>({x:100,y:100})});
const actor={pos:{x:100,y:100},direction:0};
for(const kind of [0,1,2,4])assert.equal(ui.sprite(383,actor,0,`${kind}:7`,kind),true);
assert.equal(calls.length,4);
ui.drawEntity({key:'5:7',kind:5,id:7,resource:383,status:0,direction:0});
assert.equal(calls.length,4,'NPC with colliding monster id stays explicit placeholder');
assert.match(labels.at(-1),/临时标记/);
for(const kind of [3,6,null,undefined,'4',true])assert.equal(ui.sprite(383,actor,0,'x',kind===undefined?null:kind),false);
context.GAMEPLAY_ASSETS['npc:383']=pack;ui.images['npc:383']=npc;
ui.drawEntity({key:'5:7',kind:5,id:7,resource:383,status:0,direction:0});
assert.equal(calls.at(-1)[0],npc);assert.doesNotMatch(labels.at(-1),/临时标记/);
assert.equal(ui.sprite(383,actor,0,'4:7'),true);assert.equal(calls.at(-1)[0],monster);
for(const resource of [null,undefined,0,-1,1.5,'383',true])assert.equal(ui.actorResourceKey(resource,5),null);
console.log('entity resource namespaces: NPC/monster collision, unknown player kind, explicit pack and legacy pets passed');
// Marked NPCs have no Image/atlas and must retain tall visible bounds even when
// their foot lies below the old generic culling threshold.
const marked={name:'原版光柱',clips:{'0:0':{duration:1500,steps:Array.from({length:30},(_,i)=>({texture:i,ms:50}))}}};
const markedCalls=[];
context.window.NpcMarkedRenderer={draw:(...args)=>{markedCalls.push(args);return true}};
ui.markedNpcAssets={'npc:1348':marked};ui.pos=()=>({x:100,y:1100});
ui.v.remoteActors.set('5:8',{player:{pos:ui.pos(),elapsed:1499,direction:0}});
ui.drawEntity({key:'5:8',kind:5,id:8,resource:1348,status:0,direction:0});
assert.equal(markedCalls.length,1);assert.equal(markedCalls[0][2],29);
assert.equal(labels.at(-1),'原版光柱');assert.equal(ui.images['npc:1348'],undefined);
ui.v.remoteActors.get('5:8').player.elapsed=1500;
ui.drawEntity({key:'5:8',kind:5,id:8,resource:1348,status:0,direction:0});
assert.equal(markedCalls.at(-1)[2],0);
assert.equal(ui.sprite(1348,actor,0,'4:8',4),false,'marked resource cannot turn a monster into NPC');
console.log('marked NPC normal dispatch: tall bounds, frame29/wrap, name and namespace passed');
ctx.canvas={width:1920,height:1080};
for(const [x,y,visible] of [[1850,1030,true],[2100,1260,true],[2101,900,false],[900,1261,false]]){
 const before=calls.length;
 ui.pos=()=>({x,y});
 ui.drawEntity({key:'5:7',kind:5,id:7,resource:383,status:0,direction:0});
 assert.equal(calls.length-before,Number(visible));
}
ctx.canvas.width=1280;
ui.pos=()=>({x:1850,y:100});
const before=calls.length;
ui.drawEntity({key:'5:7',kind:5,id:7,resource:383,status:0,direction:0});
assert.equal(calls.length,before,'resize should cull against the current viewport');
console.log('entity culling: current canvas dimensions, wide viewport and 180 px margin passed');
