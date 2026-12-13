'use strict';
// Synthetic SSE projections only. No service, browser or gameplay writes.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const context={window:{},performance:{now:()=>100},GAME_CATALOG:{monsters:{89:{name:'测试怪'}}}};
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),context);
const monster=(id,generation)=>({id,kind:4,key:'4:'+id,resource:89,hp:100,status:0,entry_generation:generation});
const world={player:{entity_id:17,hp:80},pets:{},entities:{},combat:{target:null}};
const notes=[];
const game=Object.assign(Object.create(context.window.GameplayUI.prototype),{
 world,v:{live:{epoch:9,ready:true}},hits:[],log:[],attacks:new Map(),generation:0,stopSerial:0,
 fighting:new Set(),observedActors:new Set(),paint(){},note(message){notes.push(message)}
});
game.syncAttack(world);
let serial=0;
function event(type,data={}){
 if(type==='entity')world.entities[data.entity.key]=data.entity;
 if(type==='entity_removed')delete world.entities[data.key];
 game.event({id:++serial,epoch:9,type,...data});
}
const enter=entity=>event('entity',{entity});
const request=(id,generation,actor=3)=>event('attack_requested',{actor,target:'4:'+id,target_entry_generation:generation});
const hit=(source,target,data={})=>event('combat',{source,target,damage:10,...data});
(async()=>{
 enter(monster(1,1));enter(monster(2,2));
 game.chooseMonster('4:1');request(1,1);
 hit('3:17','4:1',{target_entry_generation:1});
 assert.ok(game.observedActors.has(3));assert.ok(game.attacks.has('3:17'));assert.equal(game.hits.length,1);
 event('attack_stopped');const stopped=serial;
 hit('3:17','4:1',{target_entry_generation:1});
 assert.equal(world.combat.target,null);assert.equal(game.ownerHitDue,null);assert.equal(game.fighting.size,0);
 assert.equal(game.attacks.size,0);assert.equal(game.hits.length,1);assert.match(game.log.at(-1),/角色.*测试怪.*10/);
 game.chooseMonster('4:2');request(2,2);
 hit('3:17','4:1',{target_entry_generation:1});
 assert.equal(game.observedActors.size,0);assert.equal(game.selected,'4:2');assert.equal(world.combat.target,'4:2');
 event('attack_stopped',{id:stopped});assert.equal(world.combat.target,'4:2');
 hit('3:17','4:2',{target_entry_generation:2});
 assert.equal(game.observedActors.size,1);
 const dead={...world.entities['4:2'],hp:0,status:1};
 enter(dead);enter(dead);
 assert.equal(notes.filter(n=>n.includes('已死亡')).length,1);assert.equal(world.combat.target,null);
 const hitCount=game.hits.length;
 for(const source of ['3:17','3:22']){
  hit(source,'4:2',{target_entry_generation:2,received_after_death:true,damage:60});
  assert.match(game.log.at(-1),/测试怪：-60（死亡后收到）/);
  assert.equal(game.hits.length,hitCount);assert.ok(!game.attacks.has('3:22'));
  assert.equal(world.combat.target,null);assert.equal(world.entities['4:2'].hp,0);
 }
 assert.equal(notes.filter(n=>n.includes('已死亡')).length,1);
 event('entity_removed',{key:'4:2'});enter(monster(2,3));
 assert.ok(!game.hits.some(h=>h.target==='4:2'));
 assert.ok(!game.attacks.has('3:17'));
 request(2,2);assert.equal(world.combat.target,null);
 hit('3:17','4:2',{target_entry_generation:2,received_after_death:true});
 assert.match(game.log.at(-1),/未确认实例/);
 assert.doesNotMatch(game.log.at(-1),/死亡后收到|测试怪/);
 hit('4:2','3:17',{source_unresolved:true});
 assert.equal(game.incoming,undefined);assert.equal(game.lastCounterattack,undefined);
 assert.ok(!game.attacks.has('4:2'));assert.equal(game.recentAttacker(),null);
 game.chooseMonster('4:2');
 world.entities['4:2']=monster(2,4); // Replaced even before an event reaches the UI.
 await assert.rejects(game.attack(),/目标身份已变化/);
 enter(world.entities['4:2']);assert.equal(game.selected,null);
 enter({kind:3,id:22,key:'3:22',entry_generation:5,name:'小青'});
 enter({kind:0,id:22,key:'0:22',entry_generation:6,owner_entry_generation:5,name:'团团'});
 hit('3:22','4:1',{target_entry_generation:1});assert.match(game.log.at(-1),/^小青 →/);
 hit('0:22','4:1',{target_entry_generation:1});assert.match(game.log.at(-1),/^小青的宠物 1（团团） →/);
 assert.equal(game.fighting.size,0);assert.equal(game.observedActors.size,0);
 enter({kind:3,id:22,key:'3:22',entry_generation:7,name:'新角色'});
 hit('0:22','4:1',{target_entry_generation:1});assert.match(game.log.at(-1),/^其他玩家的宠物/);
 assert.doesNotMatch(game.log.at(-1),/新角色/);
 request(2,4);enter({...world.entities['4:2'],status:1,hp:0});
 hit('3:17','4:2',{target_entry_generation:4,received_after_death:true,damage:64});
 assert.match(game.log.at(-1),/角色 → 测试怪：-64（死亡后收到）/);
 hit('3:22','4:2',{target_unresolved:true});
 assert.match(game.log.at(-1),/未确认实例/);assert.doesNotMatch(game.log.at(-1),/死亡后收到/);
 assert.ok(!game.hits.some(h=>h.target==='4:2'));assert.equal(world.combat.target,null);
 console.log('Phase 7 combat replay passed. Stops, switching, death, reused IDs, pet ownership.');
})().catch(e=>{console.error(e);process.exitCode=1});
