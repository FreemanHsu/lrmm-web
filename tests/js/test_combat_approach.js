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
 const v={live:{ready:true,epoch:1,generation:1,pending:new Map()},sim:{player:actor,pets:[]},
  planSelectedMove(goal,s,o){options.push(o);return N.planActorMove(nav,actor,goal,o)},
  commandSelected(goal,o){moves.push({goal,o});return {status:'ok'}}};
 const ui=new Approach(v,{document:{getElementById:id=>nodes[id]},game:()=>g,selection:()=>selected});
 return {ui,v,g,actor,selected,entity,nodes,messages,moves,options};
}
let x=setup();x.ui.approach();assert.equal(x.moves.length,1);assert.deepEqual(x.moves[0].o,{route:'native',maxSteps:6,maxNativeSteps:8});assert.equal(x.options.length,1);
assert.match(x.messages.at(-1),/不会自动攻击/);
// Every call uses the existing selected-member command and only one segment.
for(const mutate of [x=>x.g.busy=true,x=>x.g.attackUncertain={},x=>x.g.attackFlight={},x=>x.v.live.ready=false,
 x=>x.v.live.pending.set(1,{}),x=>x.actor.route.push({x:11,y:10}),x=>x.actor.segment={},
 x=>x.entity.status=1,x=>x.entity.hp=0,x=>delete x.g.world.entities['4:1'],
 x=>x.selected.epoch=0,x=>x.selected.mode='none',x=>x.nodes['battle-attack'].disabled=true]){
 x=setup();mutate(x);x.ui.approach();assert.equal(x.moves.length,0);assert.equal(x.nodes['battle-approach'].disabled,true);
}
for(const mutate of [x=>x.entity.entry_generation++,x=>x.entity.resource++,x=>x.entity.target=[23,10],
 x=>x.entity.cell=[21,10],x=>x.selected.revision++,x=>x.v.live.generation++,x=>x.g.world={entities:{'4:1':x.entity}}]){
 x=setup();const original=x.v.planSelectedMove;x.v.planSelectedMove=(...args)=>{const p=original(...args);mutate(x);return p};
 x.ui.approach();assert.equal(x.moves.length,0);assert.match(x.messages.at(-1),/已变化/);
}
x=setup();x.v.planSelectedMove=()=>({status:'blocked',path:[]});x.ui.approach();assert.equal(x.moves.length,0);assert.match(x.messages.at(-1),/未发送/);
x=setup();x.v.planSelectedMove=()=>({status:'ok',path:[{x:10,y:10}]});x.ui.approach();assert.equal(x.moves.length,0);
console.log('combat approach: bounded native segment, identity races, no retry/attack, movement and uncertain-result locks passed');
