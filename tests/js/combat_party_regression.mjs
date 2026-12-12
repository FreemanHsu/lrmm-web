// Offline button-level counterexamples. Real selection, gameplay and HTTP adapter,
// synthetic DOM, in-memory session storage and a local fetch replacement only.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';

function fixture(values = new Map()) {
  const nodes = new Map(), calls = [];
  class Element {
    dataset = {};
    style = {};
    classList = {toggle() {}};
    setAttribute() {}
    append() {}
    appendChild() {}
    replaceChildren() {}
  }
  const document = {
    addEventListener() {},
    createElement: () => new Element(),
    getElementById(id) {
      if (!nodes.has(id)) nodes.set(id, new Element());
      return nodes.get(id);
    }
  };
  const $ = document.getElementById;
  const window = {sessionStorage: {
    getItem: key => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
    removeItem: key => values.delete(key)
  }};
  const respond = {next: () => ({ok:true, json:async () => ({sent:true})})};
  const context = vm.createContext({
    window, document, structuredClone, performance, Option:Element, Image:Element,
    GAMEPLAY_ASSETS:{}, GAME_CATALOG:{monsters:{}, items:{}},
    fetch:async (path, options) => {
      calls.push({path, ...JSON.parse(options.body)});
      return respond.next();
    }
  });
  for (const file of ['live-connection.js', 'member-selection-ui.js', 'gameplay-ui.js']) {
    vm.runInContext(readFileSync(new URL('../../web/' + file, import.meta.url), 'utf8'), context, {filename:file});
  }
  const live = Object.assign(new window.LiveConnection(), {ready:true, epoch:7, generation:1});
  const monster = id => ({id, key:'4:' + id, kind:4, resource:197, entry_generation:id, hp:52, max_hp:52, status:0});
  const world = {
    player:{entity_id:22, hp:79, max_hp:79, status:0},
    pets:{'0:0':{storage:0, slot:0, generation:9, variant:0, resource:208, hp:226, status:0, stats_current:true}},
    entities:{'4:1':monster(1), '4:2':monster(2)}, combat:{target:null, events:[]},
    inventory:{pocket:{}, equipment:{}}, drops:{}, pickup_pending:{}
  };
  const members = window.memberSelectionUI = new window.MemberSelectionUI({
    container:Object.assign($('member-selection'), {ownerDocument:document}),
    context:() => ({ready:true, epoch:live.epoch, entry_generation:3,
      actors:[{slot:0, generation:0, label:'owner'}, {slot:1, generation:9, label:'pet'}]})
  });
  const game = window.gameplay = new window.GameplayUI({live}, {});
  game.sync(world);
  const select = value => $('monster-list').onchange({target:{value}});
  const click = id => { if (!$(id).disabled) return $(id).onclick(); };
  const attack = slot => {
    members.choose(slot);
    game.paint();
    return click('battle-attack');
  };
  const event = e => {
    // world-player.liveEvent updates the shared projection first.
    if (e.type === 'entity') world.entities[e.entity.key] = e.entity;
    if (e.type === 'entity_removed') delete world.entities[e.key];
    game.event({epoch:live.epoch, ...e});
  };
  select('4:1');
  return {game, live, world, calls, respond, select, attack, event, click, stop:() => click('battle-stop')};
}

async function openWithPet(f) {
  await f.attack(1);
  assert.deepEqual(f.calls.map(c => [c.actor,c.generation]), [[0,9]]);
  f.event({type:'attack_requested', actor:0, target:'4:1'});
}

test('single owner selection joins the same live monster without replaying the pet', async () => {
  const f = fixture();
  await openWithPet(f);
  f.event({type:'entity', entity:{...f.world.entities['4:1'], hp:20}});
  await f.attack(0);
  assert.deepEqual(f.calls.map(c => [c.actor,c.target,c.expected_target.entry_generation]), [[0,'4:1',1],[3,'4:1',1]]);
  f.event({type:'attack_requested', actor:3, target:'4:1'});
  assert.deepEqual([...f.game.fighting].sort(), [0,3]);
  assert.equal(f.game.log.length, 0, 'sent does not establish a hit');
});

test('a replacement in the same monster key needs fresh selection before owner joins', async () => {
  const f = fixture();
  await openWithPet(f);
  f.event({type:'entity', entity:{...f.world.entities['4:1'], entry_generation:3}});
  await f.attack(0);
  assert.equal(f.calls.length, 1);
});

test('losing a second target must not silently clear the first pet reservation', async () => {
  const f = fixture();
  await openWithPet(f);
  f.select('4:2');
  await f.attack(0);
  // Either refuse a split party, or keep the first reservation independently.
  if (f.calls.some(c => c.target === '4:2')) f.event({type:'attack_requested', actor:3, target:'4:2'});
  f.event({type:'entity_removed', key:'4:2'});
  assert.ok(f.game.ordinaryPickupBlocked(), 'pet has not stopped fighting monster 1');
});

for (const [name, reply] of [
  ['transport error', () => {throw Error('synthetic transport error')}],
  ['HTTP 409 after possible write', () => ({ok:false, json:async () => ({error:'synthetic rejection'})})],
  ['missing sent acknowledgement', () => ({ok:true, json:async () => ({})})]
]) test('unconfirmed stop blocks repeat, attack and same-epoch reload — ' + name, async () => {
  const values = new Map(), f = fixture(values);
  await openWithPet(f);
  f.respond.next = reply;
  await f.stop();
  assert.deepEqual(f.calls.map(c => c.path), ['/api/attack','/api/stop']);
  await f.stop();
  await f.attack(0);
  assert.equal(f.calls.length, 2);
  const fresh = fixture(values);
  await fresh.attack(0);
  assert.equal(fresh.calls.length, 0);
  fresh.live.epoch++;
  fresh.game.sync(fresh.world);
  fresh.select('4:1');
  await fresh.attack(0);
  assert.equal(fresh.calls.length, 1);
});

test('HUD keeps selection separate from orders, observed hits and authoritative low vitals', async () => {
  const f = fixture();
  const context = vm.createContext({window:{}});
  vm.runInContext(readFileSync(new URL('../../web/battle-hud.js', import.meta.url), 'utf8'), context);
  const read = () => context.window.BattleHUD.project(f.game,{epoch:7,actors:[{slot:0,generation:0}]});
  await openWithPet(f);
  assert.equal(read()[0].chosen,true);
  assert.equal(read()[1].chosen,false);
  assert.equal(read()[1].state,'已下令');
  assert.equal(read()[1].mp,'?');
  f.event({type:'combat',source:'0:22',target:'4:1',damage:42});
  assert.equal(read()[1].state,'已出手');
  Object.assign(f.world.pets['0:0'],{stats:[...Array(10).fill(0),226,64,226,64]});
  f.event({type:'vitals',actor_kind:0,index:10,value:79});
  f.event({type:'vitals',actor_kind:0,index:11,value:15});
  assert.deepEqual([read()[1].hp,read()[1].mp],[79,15]);
  f.event({type:'attack_stopped'});
  assert.equal(read()[1].state,'待命');
  const pet=f.world.pets['0:0'];
  pet.stats_current=false;
  f.event({type:'vitals',actor_kind:0,index:10,value:80});
  assert.equal(read()[1].state,'属性同步中');
  assert.deepEqual([read()[1].hp,read()[1].maxHP,read()[1].mp,read()[1].maxMP],['?','?','?','?']);
  assert.equal(read()[0].hp,79);
  pet.status=1;
  assert.equal(read()[1].state,'死亡');
  pet.status=0;pet.stats_current=true;
  assert.deepEqual([read()[1].hp,read()[1].mp],[80,15]);
  f.live.ready=false;
  assert.equal(read().length,0);
});

test('returning for an authoritative position requires idle, living, settled party', () => {
  const f=fixture(),ctx=vm.createContext({window:{}});
  vm.runInContext(readFileSync(new URL('../../web/battle-hud.js',import.meta.url),'utf8'),ctx);
  const gate=()=>ctx.window.BattleHUD.positionGate(f.game);
  f.live.motion.set(0,{cell:[1,2],target:[2,2]});
  Object.assign(f.game.v,{sim:{player:{route:[]}},quickbarConsumableGate:()=>'',fireballGate:()=>''});
  assert.equal(gate(),'');
  for(const key of ['attackFlight','attackUncertain','busy']){
    f.game[key]=true;assert.ok(gate());f.game[key]=false;
  }
  f.world.combat.target='4:1';assert.ok(gate());f.world.combat.target=null;
  f.live.pending.add(0);assert.ok(gate());f.live.pending.clear();
  f.game.v.sim.player.route.push({});assert.ok(gate());f.game.v.sim.player.route=[];
  f.game.v.fireballGate=()=>'pending';assert.ok(gate());
  assert.equal(f.calls.length,0);
});

test('adding owner via all does not replay pet; stopping does not erase evidence of retaliation',async()=>{
  const f=fixture();
  await openWithPet(f);
  await f.attack('all');
  assert.deepEqual(f.calls.map(c=>c.actor),[0,3]);
  f.event({type:'combat',source:'4:1',target:'3:22',damage:12});
  f.event({type:'attack_stopped'});
  assert.equal(f.game.lastCounterattack,'4:1');
  f.event({type:'entity_removed',key:'4:1'});
  assert.equal(f.game.lastCounterattack,null);
});

test('nearest button selects a current live identity without attacking, moving or stealing an active fight',()=>{
 const {game, world, click, calls}=fixture();
 game.v.sim={player:{cell:{x:17,y:30}}};
 const a=world.entities['4:1'],b=world.entities['4:2'];
 a.cell=[11,31];b.cell=[5,29];b.target=[16,30];game.paint();
 click('battle-nearest');assert.equal(game.selected,'4:2');assert.equal(game.selectedIdentity.entry,2);
 b.hp=0;game.paint();click('battle-nearest');assert.equal(game.selected,'4:1');
 b.hp=10;b.entry_generation=12;world.combat.target=a.key;game.paint();
 click('battle-nearest');assert.equal(game.selected,'4:1');
 world.combat.target=null;game.paint();click('battle-nearest');assert.equal(game.selectedIdentity.entry,12);
 assert.equal(calls.length,0);
});
