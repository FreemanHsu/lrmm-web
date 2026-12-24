'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {combatFeedback,RemakeConnection}=require('../../web/src/core/connection.js');

const player={id:'7',slot:0,type:0,name:'初夏',head:8569,map:'057',cell:[91,110]};
const first={ready:true,phase:'online',epoch:2,entry_generation:3,last_event_id:5,version:5,selection_id:1,
 features:[],characters:[player],world:{map:'057',player,monsters:[{id:'wolf-1'}],pets:[{id:'pet'}],game:{version:4}}};
const hit={id:'6:0',version:5,kind:'hit',source_kind:'pet',source:'pet',target_kind:'monster',target:'wolf-1',amount:2};
function next(...events){
 return {...first,version:6,last_event_id:6,world:{...first.world,game:{version:5,combat_events:events}}};
}
function observe(t){
 const events=[],old=global.CombatFeedback;
 global.CombatFeedback={reset(){},receive(batch){events.push(...batch)}};
 t.after(()=>{global.CombatFeedback=old});
 return events;
}

test('only distinct live results for the same map, owner and instances',t=>{
 const events=observe(t);
 combatFeedback(first,next(hit,{...hit,id:'6:1',critical:true},hit));
 assert.equal(events.length,2);
 for(const change of [{version:3},{id:'4:0'},{source:'foreign'},{target:'wolf-2'},{amount:-1},{kind:'unknown'}])
  combatFeedback(first,next({...hit,...change}));
 for(const change of [{epoch:9},{entry_generation:2},{last_event_id:1},{world:{player:{id:'other'}}}])
  combatFeedback({...first,...change},next(hit));
 combatFeedback(first,next());
 assert.equal(events.length,2);
 const revive={...hit,source_kind:'hero',target_kind:'hero',source:'7',target:'7',kind:'revive'};
 combatFeedback(first,{...next(revive,{...hit,id:'6:1'}),entry_generation:4});
 assert.deepEqual(events.slice(2),[revive]);
});

test('initial, queued, duplicate, gap and lost streams cannot replay outcomes',async t=>{
 const events=observe(t);
 const old=global.EventSource;
 global.EventSource=class{close(){}};
 const c=new RemakeConnection({lock(){},show(){}});
 t.after(()=>{c.stop();global.EventSource=old});
 c.request=async path=>path==='config'?{mode:'remake',csrf:'synthetic'}:first;
 const message=s=>({lastEventId:String(s.last_event_id),data:JSON.stringify({
  type:'world',id:s.last_event_id,version:s.version,state:s,epoch:s.epoch,entry_generation:s.entry_generation})});
 const event=message(next(hit));
 await c.sync();
 const original=c.stream;
 original.onmessage(event);
 await original.onopen();
 original.onmessage(event);
 assert.deepEqual(events,[]);
 await c.sync();
 await c.stream.onopen();
 original.onmessage(event);
 assert.deepEqual(events,[]);
 c.stream.onmessage(event);
 c.stream.onmessage(event);
 c.stream.onmessage(message({...next(hit),last_event_id:8,version:8}));
 assert.equal(c.connected,false);
 assert.deepEqual(events,[hit]);
});
