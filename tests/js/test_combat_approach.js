'use strict';
const assert=require('node:assert/strict');
const Approach=require('../../web/combat-approach.js');
const N=require('../../web/navigation.js');
function setup(){
 const nodes={'battle-approach':{},'battle-attack':{disabled:false}};
 const actor={serverSlot:0,generation:0,cell:{x:10,y:10},route:[],segment:null};
 const selected={mode:'single',epoch:1,entry_generation:1,revision:1,actors:[{slot:0,generation:0}]};
 const entity={kind:4,resource:197,entry_generation:1,hp:60,status:0,cell:[20,10],target:[22,10]};
 const messages=[],moves=[],options=[];
 const g={world:{entities:{'4:1':entity}},selected:'4:1',note:s=>messages.push(s)};
 const nav={findNative:(from,to)=>({status:'ok',path:Array.from({length:to.x-from.x+1},(_,i)=>({x:from.x+i,y:from.y}))})};
 const metadata=new Uint8Array(131072);
 const v={nav,live:{ready:true,epoch:1,generation:1,entryGeneration:1,pending:new Map(),
  motion:new Map([[0,{generation:0,cell:[10,10]}]]),
  collision:{status:'active',current:{metadata,projection:{epoch:1,entry_generation:1}}}},sim:{player:actor,pets:[]},
  planSelectedMove(goal,s,o){options.push(o);return N.planActorMove(this.nav,actor,goal,o)},
  command(goal,o,s,guard){
   const plan=N.planActorMove(this.nav,actor,goal,o);
   if(!guard(plan))return {status:'invalidated'};
   moves.push({goal,o,s});return plan;
  }};
 const ui=new Approach(v,{document:{getElementById:id=>nodes[id]},game:()=>g,selection:()=>selected});
 return {ui,v,g,actor,selected,entity,nodes,messages,moves,options};
}
let x=setup();x.ui.approach();assert.equal(x.moves.length,1);assert.deepEqual(x.moves[0].o,{route:'native',maxSteps:6,maxNativeSteps:8});assert.equal(x.options.length,1);
assert.match(x.messages.at(-1),/不会自动攻击/);
// The existing command gets the exact selection and only one segment.
assert.deepEqual(x.moves[0].s,x.selected);
for(const mutate of [x=>x.g.busy=true,x=>x.g.attackUncertain={},x=>x.g.attackFlight={},x=>x.v.live.ready=false,
 x=>x.v.live.pending.set(1,{}),x=>x.actor.route.push({x:11,y:10}),x=>x.actor.segment={},x=>x.v.live.movingPost=true,
 x=>x.v.live.movementUncertain=true,x=>x.v.live.entryGeneration++,
 x=>x.entity.status=1,x=>x.entity.hp=0,x=>delete x.g.world.entities['4:1'],
 x=>x.selected.epoch=0,x=>x.selected.mode='none',x=>x.nodes['battle-attack'].disabled=true]){
 x=setup();mutate(x);x.ui.approach();assert.equal(x.moves.length,0);assert.equal(x.nodes['battle-approach'].disabled,true);
}
for(const mutate of [x=>x.entity.entry_generation++,x=>x.entity.resource++,x=>x.entity.target=[23,10],
 x=>x.entity.cell=[21,10],x=>x.selected.revision++,x=>x.v.live.generation++,x=>x.g.world={entities:{'4:1':x.entity}}]){
 x=setup();const original=x.v.planSelectedMove.bind(x.v);x.v.planSelectedMove=(...args)=>{const p=original(...args);mutate(x);return p};
 x.ui.approach();assert.equal(x.moves.length,0);assert.match(x.messages.at(-1),/已变化/);
}
x=setup();x.v.planSelectedMove=()=>({status:'blocked',path:[]});x.ui.approach();assert.equal(x.moves.length,0);assert.match(x.messages.at(-1),/未发送/);
x=setup();x.v.planSelectedMove=()=>({status:'ok',path:[{x:10,y:10}]});x.ui.approach();assert.equal(x.moves.length,0);
// Real map cells, synthetic monster. The native planner caps this segment at six steps.
for(const [map,start,end,landing] of [
 ['002',[134,230],[142,231],[140,231]], // truncated on the exit
 ['003',[21,178],[22,180],[22,180]],    // exit strictly inside the path
 ['160',[32,86],[38,86],[38,86]],       // ordinary ground
]){
 const f=setup(),data=require('../../web/maps/'+map+'/world.json');
 const flags=Uint8Array.from(Buffer.from(data.flags_b64,'base64'));
 const metadata=Uint8Array.from(Buffer.from(data.metadata_b64,'base64'));
 f.v.nav=new N.Navigation(256,256,flags);f.v.nav.replaceCollision(flags);
 f.v.live.collision.current.metadata=metadata;
 f.actor.cell={x:start[0],y:start[1]};f.v.live.motion.get(0).cell=start;
 f.entity.cell=f.entity.target=end;
 const plan=N.planActorMove(f.v.nav,f.actor,{x:end[0],y:end[1]},{route:'native',maxSteps:6,maxNativeSteps:8});
 assert.deepEqual(plan.actors[0].target,landing);
 const layer=([x,y])=>new DataView(metadata.buffer).getUint16(2*(x*256+y),true);
 assert(layer(start)<100&&layer(end)<100);
 assert.equal(plan.path.some(({x,y})=>layer([x,y])>=100),map!=='160');
 f.ui.approach();
 assert.equal(f.moves.length,map==='160'?1:0,map);
 if(map!=='160')assert.match(f.messages.at(-1),/出口.*未发送/);
}
for(const mutate of [x=>x.entity.entry_generation++,x=>x.selected.revision++,x=>x.v.live.movementUncertain=true,
 x=>x.v.live.collision.current.metadata[2*(13*256+10)]=103,x=>x.v.live.motion.get(0).generation++,
 x=>x.actor.cell={x:11,y:10},x=>x.v.live.collision.current.projection.entry_generation++]){
 const f=setup(),dispatch=f.v.command.bind(f.v);
 f.v.command=(...args)=>{mutate(f);return dispatch(...args)};
 f.ui.approach();assert.equal(f.moves.length,0);
}
console.log('combat approach: bounded native segment, identity races, no retry/attack, movement and uncertain-result locks passed');

// Exercise the real click, team dispatch and stop handlers with a deterministic
// clock and synthetic map. No gateway, account, browser or network.
const vm=require('node:vm'),fs=require('node:fs');
function scene(slot=0){
 class Element{
  constructor(){this.children=[];this.dataset={};this.style={};this.classList={toggle(){}}}
  append(...children){this.children.push(...children)}
  replaceChildren(...children){this.children=children}
  setAttribute(){}
  click(){if(!this.disabled)return this.onclick()}
 }
 const dom={},$=id=>dom[id]??=new Element(),events={},window={addEventListener:(k,fn)=>events[k]=fn};
 const document=window.document={getElementById:$,createElement:()=>new Element(),addEventListener:(k,fn)=>events[k]=fn};
 let now=0,waiting=()=>{},progress='reached';
 const vmContext=vm.createContext({window,document,structuredClone,crypto:require('node:crypto'),Image:Element,Option:Element,
  performance:{now:()=>now},setTimeout(fn,ms){now+=ms;waiting();fn()},GAMEPLAY_ASSETS:{},GAME_CATALOG:{items:{},monsters:{}}});
 for(const file of ['gameplay-ui','combat-approach'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),vmContext);
 const calls=[],moves=[],nav=new N.Navigation(256,256,new Uint8Array(65536)),metadata=new Uint8Array(131072);
 const monster=(id,x)=>({key:'4:'+id,id,kind:4,hp:22,max_hp:22,resource:197,status:0,cell:[x,10],entry_generation:id});
 const target=monster(2,24),world={map:'023',player:{entity_id:37,hp:30,max_hp:30,status:0},inventory:{pocket:{},equipment:{}},
  entities:{'4:1':monster(1,12),'4:2':target},combat:{target:null},drops:{},pickup_pending:{},
  pets:{'0:0':{storage:0,slot:0,variant:0,generation:8,hp:50,status:0,resource:197}}};
 const actor=serverSlot=>({serverSlot,generation:serverSlot?7+serverSlot:0,variant:0,cell:{x:10,y:10},route:[],segment:null,
  history:[{x:10,y:10},{x:10,y:10},{x:10,y:10}]});
 const sim={player:actor(0),pets:[actor(1),actor(2),actor(3)]},party=[sim.player,...sim.pets];
 for(const i of [1,2])world.pets['0:'+i]={...world.pets['0:0'],slot:i,generation:8+i};
 const members=slot==='all'?party:slot==='subset'?[party[0],party[2]]:[party[slot]],member=members[0];
 const selection={epoch:7,entry_generation:9,revision:1,mode:members.length===1?'single':slot,
  actors:members.map(a=>({slot:a.serverSlot,generation:a.generation}))};
 window.memberSelectionUI={snapshot:()=>structuredClone(selection)};
 const live={epoch:7,entryGeneration:9,generation:2,ready:true,pending:new Set(),
  motion:new Map(party.map(a=>[a.serverSlot,{generation:a.generation,cell:[10,10],target:[10,10]}])),
  collision:{status:'active',current:{metadata,projection:{epoch:7,entry_generation:9}}},
  async post(path,data){calls.push({path,...structuredClone(data)});return {sent:true}}};
 const view={sim,nav,live,moveProgress:()=>progress,
  planSelectedMove(goal,expected,options){
   assert.deepEqual(structuredClone(expected),selection);
   if(slot==='all')return N.planPartyMove(nav,sim.player,sim.pets,goal,options);
   if(slot==='subset')return N.planSubsetMove(nav,members,goal,options);
   return N.planActorMove(nav,member,goal,options);
  },
  command(goal,options,s,guard){
   const plan=this.planSelectedMove(goal,s,options);
   if(!guard(plan))return {status:'invalidated'};
   moves.push(plan);live.pending=new Set();
   for(const a of plan.actors){
    party[a.slot].cell={x:a.target[0],y:a.target[1]};
    live.motion.get(a.slot).cell=a.target;
   }
   return plan;
  }};
 const game=window.gameplay=new window.GameplayUI(view,{});
 window.combatApproachUI=new window.CombatApproachUI(view);
 game.sync(world);game.sceneHit=()=>target;
 const start=()=>{game.pickAt(5,5,game.sceneStamp(target));return game.activateScene(5,5,true)};
 return {$,live,game,world,target,start,events,moves,calls,selection,member,window,metadata,
  set progress(status){progress=status},set wait(fn){waiting=fn},
  fighting(){game.event({type:'attack_requested',epoch:7,actor:3,target:'4:1'})}};
}
(async()=>{
 // The owner stays on ordinary ground while only a pet's reported
 // origin is an exit tile on the route to the formation target.
 for(const group of ['all',1]){
  const f=scene(group);
  f.game.chooseMonster('4:2');f.game.paint();
  f.live.motion.get(1).cell=[10,9];
  f.metadata[2*(10*256+9)]=101;
  f.$('battle-approach').click();
  assert.equal(f.moves.length,0);assert.match(f.$('battle-status').textContent,/出口/);
  f.metadata[2*(10*256+9)]=0;
  f.$('battle-approach').click();
  assert.equal(f.moves.length,1);assert.equal(f.calls.length,0);
 }
 for(const group of ['all','subset']){
  const f=scene(group);
  await f.start();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(f.moves.length,2);
  assert.deepEqual(f.calls.map(c=>c.actor),group==='all'?[3,0,1,2]:[3,1]);
  assert.deepEqual(f.moves.map(m=>m.actors.map(a=>a.slot)),Array(2).fill(group==='all'?[0,1,2,3]:[0,2]));
 }
 for(const slot of [0,1]){
  const f=scene(slot);f.wait=()=>{if(f.moves.length===1)f.target.target=[28,11]};
  await f.start();
  assert.equal(f.moves.length,3);assert.ok(f.moves.every(p=>p.actors.length===1&&p.actors[0].slot===slot));
  assert.deepEqual(f.calls,[{path:'/api/attack',target:'4:2',actor:slot?0:3,...slot?{generation:8}:{},epoch:7,expected_target:{resource:197,entry_generation:2}}]);
 }
 for(const change of [
  f=>f.target.entry_generation++,f=>f.target.resource++,f=>f.target.hp=0,f=>f.selection.revision++,f=>f.live.entryGeneration++,
  f=>f.live.epoch++,f=>f.live.generation++,f=>f.live.ready=false,f=>f.events.blur(),f=>f.member.generation++,
  f=>f.game.stopAttack(),f=>f.live.pending=new Set(),f=>f.live.movementUncertain={},f=>f.progress='invalidated',f=>f.progress='stalled',
  f=>f.window.fireballUI={busy:true},f=>f.world.inventory_operation={status:'unconfirmed'}
 ]){
  const f=scene();f.wait=()=>change(f);await f.start();
  assert.equal(f.moves.length,1,String(change));assert.equal(f.calls.length,0,String(change));
 }
 const blocked=scene();blocked.metadata.fill(255);await blocked.start();
 assert.equal(blocked.moves.length,0);assert.equal(blocked.calls.length,0);
 const runaway=scene();runaway.wait=()=>{runaway.target.target=[runaway.member.cell.x+14,10]};await runaway.start();
 assert.equal(runaway.moves.length,5);assert.equal(runaway.calls.length,0);
 const pending=scene();pending.live.movingPost={};pending.live.movementUncertain={};pending.live.pending.add(0);
 pending.wait=()=>{pending.live.pending.clear();pending.live.movingPost=null;pending.live.movementUncertain=null};
 await pending.start();assert.equal(pending.calls.length,1);
 for(const outcome of ['stopped','changed','lost','member-only','removed','delayed','reused-old','double-stop']){
  const f=scene();f.fighting();f.target.cell=[12,10];
  const post=f.live.post;
  f.live.post=async(path,data)=>{
   const result=await post(path,data);
   if(path==='/api/stop'){
    if(outcome==='lost')throw Error('unknown');
    if(outcome==='removed')f.game.event({type:'entity_removed',key:'4:1'});
    else if(outcome==='delayed')f.wait=()=>f.game.event({type:'attack_stopped'});
    else{
     if(outcome==='reused-old'){
      const e=f.world.entities['4:1'];e.entry_generation++;
      f.game.event({type:'entity',entity:e});
     }
     if(outcome==='double-stop')f.game.event({type:'attack_stopped'});
     f.game.event({type:'attack_stopped',...outcome==='member-only'?{actor:3}:{}});
    }
    if(outcome==='changed')f.target.entry_generation++;
   }
   return result;
  };
  await f.start();
  assert.deepEqual(f.calls.map(o=>o.path),['stopped','delayed'].includes(outcome)?['/api/stop','/api/attack']:['/api/stop'],outcome);
  assert.equal(!!f.game.attackUncertain,outcome==='lost');
 }
 for(const kind of [0,1])for(const outcome of ['confirmed','late-clear','rejected','conflict','unconfirmed','recovery','other-request',
  'other-drop','other-player','previous','member','target','entry','stream','blur','stop','restored','timeout','transient-conflict']){
  const f=scene();f.target.cell=[12,10];
  const {world,live,game}=f;
  world.pets_snapshot_complete=true;
  live.motion.get(0).position_valid=true;
  const drop=world.drops[4]={id:4,kind,...kind?{resource:197,variant:0}:{item:354,count:1},cell:[10,10],generation:2};
  const post=live.post;
  live.post=async(path,body)=>{
   const result=await post(path,body);
   if(path.endsWith('/pickup'))return {kind:kind?'pickup_core':'pickup_item',status:'pending',
    request_id:body.request_id,drop:structuredClone(body.expected)};
   return result;
  };
  game.selectDrop('4');await f.$('drop-pickup').click();
  assert.equal(f.calls.length,1);assert.equal(world.inventory_operation.status,'pending');
  game.event({type:'pickup_requested',drop_id:drop.id});
  if(outcome==='restored')game.localPickupRequest=null;
  const receipt={...world.inventory_operation,status:'confirmed'};
  let ticks=0;
  f.wait=()=>{
   assert.equal(f.calls.length,1);assert.equal(f.moves.length,0);
   ticks++;
   if(outcome==='timeout'||ticks<2)return;
   if(ticks===2){
    if(['rejected','conflict','unconfirmed'].includes(outcome))receipt.status=outcome;
    if(outcome==='recovery')receipt.recovery_required=true;
    if(outcome==='other-request')receipt.request_id='unrelated';
    if(outcome==='other-drop')receipt.drop={...receipt.drop,generation:3};
    if(outcome==='previous')receipt.prior_session=true;
    if(outcome==='other-player')world.player.entity_id++;
    if(outcome==='entry')live.entryGeneration++;
    if(outcome==='stream')live.generation++;
    if(outcome==='member')f.selection.revision++;
    if(outcome==='target')f.target.entry_generation++;
    if(outcome==='blur')f.events.blur();
    if(outcome==='stop')game.stopAttack();
    if(outcome==='transient-conflict')game.event({type:'inventory_operation',operation:{...receipt,status:'conflict'}});
    game.event({type:'inventory_operation',operation:receipt});
   }
   if(outcome!=='late-clear'||ticks>=4)game.event({type:'pickup',drop_id:4});
  };
  await f.start();
  if(outcome==='timeout')game.event({type:'inventory_operation',operation:receipt});
  const positive=['confirmed','late-clear'].includes(outcome);
  assert.equal(f.calls.length,positive?2:1,kind+' '+outcome);
  if(positive){
   assert.equal(f.calls[1].path,'/api/attack');assert.equal(f.calls[1].expected_target.entry_generation,2);
   assert.equal(ticks,outcome==='late-clear'?4:2);
  }
 }
 console.log('Single-click pursuit: owner/pet, moving target, bounded legs, entry/intent races, guarded target switch and stop passed.');
})().catch(e=>{console.error(e);process.exitCode=1});
