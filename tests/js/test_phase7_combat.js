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
 // A private result under counter can have the very same shape as a manual strike.
 {
  const live=game.v.live;
  live.entryGeneration=22;
  const context={entry_generation:22};
  const result={counter_context:context,target_entry_generation:1};
  const report=(fields={})=>hit('3:17','4:1',{...result,...fields});
  game.chooseMonster('4:1');request(1,1);
  game.ownerHitDue=1200;
  const count=game.hits.length;
  report();
  assert.match(game.log.at(-1),/测试怪：-10（当时有反击术，普攻未确认）$/);
  assert.equal(game.observedActors.size,0);assert.equal(game.ownerHitDue,1200);
  assert.equal(game.hits.length,count+1);assert.ok(!game.attacks.has('3:17'));
  assert.ok(game.fighting.has(3));assert.equal(world.combat.target,'4:1');
  event('attack_stopped');
  report();assert.match(game.log.at(-1),/反击术/);
  assert.equal(game.hits.length,count+1);assert.ok(!game.attacks.has('3:17'));
  assert.equal(game.fighting.size,0);assert.equal(world.combat.target,null);
  for(const bad of [{counter_context:{entry_generation:21}},{epoch:8},{damage:0},{target_unresolved:true},
                    {target_entry_generation:2},{received_after_death:true},{source:'0:17'},{source:'3:22'}]){
   report(bad);assert.doesNotMatch(game.log.at(-1),/反击术/);
  }
  request(1,1);report({counter_context:{entry_generation:21}});
  assert.equal(game.observedActors.size,0);assert.ok(!game.attacks.has('3:17'));
  report({counter_context:undefined});
  assert.ok(game.observedActors.has(3));assert.ok(game.attacks.has('3:17'));
  event('attack_stopped');
 }
 // Only a bound, current incoming miss can carry the simultaneous effect observation.
 {
  const monsterKey='4:85',live=game.v.live;
  enter(monster(85,86));
  live.entryGeneration=22;
  const flags={entry_generation:22,evasion_observed:true};
  const render=(fields={})=>{
   hit(monsterKey,'3:17',{damage:0,source_entry_generation:86,incoming_miss:flags,...fields});
   return game.log.at(-1);
  };
  assert.match(render(),/普攻未命中（当时有回避术状态）/);
  assert.match(render({incoming_miss:{...flags,evasion_observed:false}}),/普攻未命中$/);
  for(const fields of [{damage:3},{source_entry_generation:88},{source_unresolved:true},{received_after_death:true},
    {source_entry_generation:undefined},{target:'3:22'},{epoch:8},{incoming_miss:null},
    {incoming_miss:{...flags,evasion_observed:1}},{incoming_miss:{...flags,entry_generation:21}}]){
   assert.doesNotMatch(render(fields),/未命中|回避术/);
  }
  assert.equal(world.player.hp,80);
 }
 // Batched events can share a clock value. The actor's last target, not
 // a matching timestamp or the floating-number queue, owns the pose.
 {
  const source='3:22';
  enter(monster(5,80));enter(monster(6,81));
  hit(source,'4:5',{target_entry_generation:80});
  hit(source,'4:6',{target_entry_generation:81});
  event('entity_removed',{key:'4:5'});
  const switched=game.action(source,1);
  event('entity_removed',{key:'4:6'});
  assert.equal(game.action(source,1),1);
  enter(monster(5,82));
  hit(source,'4:5',{target_entry_generation:82});
  for(let i=0;i<30;i++)hit('3:28','4:1',{target_entry_generation:1});
  assert.equal(game.hits.length,30);
  assert.ok(!game.hits.some(h=>h.source===source));
  enter(monster(5,83));
  assert.deepEqual([switched,game.action(source,1),game.action('3:28',1)],[2,1,2]);
  assert.equal(game.hits.length,30);
  context.performance.now=()=>549;
  assert.equal(game.action('3:28',1),2);
  context.performance.now=()=>550;
  assert.equal(game.action('3:28',1),1);
  context.performance.now=()=>100;
 }
 console.log('Phase 7 combat replay passed. Stops, switching, death, reused IDs, pet ownership.');
})().catch(e=>{console.error(e);process.exitCode=1});

// A spectator sees one observation. No damage, implicit attack or replay.
{
 const source={key:'3:28',name:'Lake',kind:3,id:28,entry_generation:72};
 world.entities[source.key]=source;world.entities['4:31']=monster(31,73);
 game.v.live.entryGeneration=6;
 context.window.SkillCatalog={entries:{8:{name:'火球术'}}};
 const cast={type:'skill_broadcast',id:++serial,epoch:9,entry_generation:6,
   source:'3:28',target:'4:31',source_kind:3,source_id:28,target_kind:4,target_id:31,
   source_entry_generation:72,target_entry_generation:73,skill:8,level:2,raw_result:1};
 game.log=[];const before=JSON.stringify(world),attacks=[...game.attacks];
 game.event(cast);game.event(cast);
 for(const changes of [{source_entry_generation:71},{target_entry_generation:99},{epoch:8},
    {entry_generation:7},{source_id:17},{source:undefined}])game.event({...cast,id:++serial,...changes});
 assert.equal(game.log.length,1);assert.match(game.log[0],/Lake.*火球术（旁观）/);
 const area={...cast,id:++serial,type:'skill_area_broadcast',skill:13};
 game.event(area);game.event(area);
 for(const changes of [{level:3},{skill:11},{skill:12},{raw_result:0},{source_kind:1},{target_entry_generation:75},
   {source_entry_generation:73},{entry_generation:5},{epoch:8}])game.event({...area,id:++serial,...changes});
 assert.equal(game.log.length,2);assert.match(game.log[1],/Lake.*旁观，施法中心/);
 assert.doesNotMatch(game.log[1],/命中|伤害|恢复|抵挡/);
 assert.equal(JSON.stringify(world),before);assert.deepEqual([...game.attacks],attacks);
}
