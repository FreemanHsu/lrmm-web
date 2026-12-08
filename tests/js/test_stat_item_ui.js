'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};Object.defineProperty(global,'crypto',{value:{randomUUID:()=> 'stat-intent-1'},configurable:true});
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'));
(async()=>{
 const u=Object.create(window.GameplayUI.prototype),notes=[],posts=[];
 const item={slot:3,item:3705,count:2,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 const profile={item:3705,quantity:1,target:3,stat:'mp',stat_index:11,amount:65535};
 Object.assign(u,{v:{live:{epoch:1,ready:true}},generation:1,world:{player:{hp:10,max_hp:10,stats:[0,0,0,0,0,0,0,0,0,0,10,0,10,100]},consumable_capabilities:{profiles:[profile]},inventory_operation:null},
  inventorySelection:{source_slot:3,expected:item},paint(){},inventoryNote(s){notes.push(s)}});
 assert.deepEqual(u.consumableSelection(),{profile,before:0,maximum:100});
 const before=structuredClone(u.world);
 u.post=async(path,obj)=>{posts.push({path,obj});return {status:'pending',request_id:obj.request_id}};
 await u.useStat();assert.equal(posts[0].path,'/api/inventory/use-stat');assert.equal(posts[0].obj.source_slot,3);
 assert.deepEqual(u.world,before,'no fake stat or decrement');assert.match(notes.at(-1),/MP/);
 u.world.player.stats[11]=100;assert.ok(u.consumableSelection(),'full MP still allowed and consumed by original');
 for(const [key,value] of [['hp',0],['hp',true],['status',1]]){const old=u.world.player[key];u.world.player[key]=value;assert.equal(u.consumableSelection(),null);u.world.player[key]=old}
 for(const [key,value] of [['duration',1],['count',1000],['slot',true],['item',107]]){const old=item[key];item[key]=value;assert.equal(u.consumableSelection(),null);item[key]=old}
 u.world.consumable_capabilities={profiles:[]};await assert.rejects(()=>u.useStat());assert.equal(posts.length,1);
 u.world.consumable_capabilities={profiles:[profile]};
 let resolve;u.post=()=>new Promise(r=>resolve=r);const pending=u.useStat();
 u.world.inventory_operation={status:'confirmed',request_id:'stat-intent-1'};notes.length=0;
 resolve({status:'pending',request_id:'stat-intent-1'});await pending;assert.equal(notes.length,0,'late HTTP cannot erase SSE confirmation');
 const old=u.useStat();u.v.live.epoch++;u.world={};resolve({status:'pending',request_id:'stat-intent-1'});await old;assert.equal(notes.length,0,'old world cannot publish');
 console.log('Stat item UI: gateway capabilities, MP zero/full, exact source, no fake result, late HTTP and replacement epoch checked');
})().catch(e=>{console.error(e);process.exitCode=1});
