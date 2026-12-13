'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {advance,checkState,RemakeConnection}=require('../../web/remake-connection.js');

const first={epoch:3,version:1,last_event_id:1,selection_id:1,entry_generation:0,
 phase:'selecting',ready:false,characters:[],features:['characters','enter057'],receipts:[]};
const second={...first,selection_id:2,version:2,last_event_id:2};
function event(state,overrides={}){
 const e={id:state.last_event_id,type:'character_selection',epoch:state.epoch,
  version:state.version,entry_generation:state.entry_generation,state,...overrides};
 return {lastEventId:String(e.id),data:JSON.stringify(e)};
}

test('discard duplicates, out-of-order stale events and past leases',()=>{
 assert.equal(advance(first,event(first)),first);
 assert.equal(advance(second,event(first)),second);
 assert.equal(advance(first,event(second,{epoch:2})),first);
 assert.deepEqual(advance(first,event(second)),second);
});
test('reject gaps, future epoch, uncontrolled map changes and inconsistent envelopes',()=>{
 for(const bad of [
  event(second,{id:4}),event(second,{version:5}),event(second,{epoch:4}),
  event({...second,entry_generation:1}),event({...second,version:1},{version:2}),
  {...event(second),lastEventId:'1'},{data:'x'}
 ])assert.throws(()=>advance(first,bad));
});
test('online requires a ready snapshot with the actual roster member at 057',()=>{
 const p={id:'8',slot:0,head:8569,type:0,name:'星辰',map:'057',cell:[91,110]};
 const online={...second,entry_generation:1,phase:'online',ready:true,characters:[p],world:{map:'057',player:p}};
 assert.deepEqual(advance(first,event(online,{type:'snapshot'})),online);
 for(const bad of [{ready:false},{characters:[]},{world:{map:'057',player:{...p,cell:[0,0]}}}])
  assert.throws(()=>checkState({...online,...bad}));
});

function fixture(t){
 const streams=[],views=[],requests=[];
 class Stream{
  constructor(){streams.push(this)}
  close(){this.closed=true}
 }
 const initial=global.EventSource;
 global.EventSource=Stream;
 const c=new RemakeConnection({show:(s,note)=>views.push({s,note}),lock:()=>{}});
 c.request=async path=>{
  requests.push(path);
  if(path==='config')return {mode:'remake',csrf:'synthetic'};
  if(path==='state')return first;
  throw Error('transport failure');
 };
 t.after(()=>{c.stop();global.EventSource=initial});
 return {c,streams,views,requests};
}
test('subscribe before reading state, replay only above watermark, ignore old callbacks',async t=>{
 const {c,streams,views,requests}=fixture(t);
 await c.sync();
 assert.deepEqual(requests,['config']);
 const old=streams[0];
 old.onmessage(event(first));
 old.onmessage(event(second));
 await old.onopen();
 assert.deepEqual(views[0].s,second);
 await c.sync();
 assert.ok(old.closed);
 await old.onerror();
 old.onmessage(event(second,{id:10}));
 await streams[1].onopen();
 assert.deepEqual(requests,['config','state','config','state']);
 assert.equal(c.connected,true);
});
test('overflow and invalid live sequences lock the UI pending re-subscription',async t=>{
 const {c,streams}=fixture(t);
 await c.sync();
 for(let i=0;i<=512;i++)streams[0].onmessage(event(first));
 assert.equal(streams[0].closed,true);
 await c.sync();
 await streams[1].onopen();
 streams[1].onmessage(event(second,{id:3}));
 assert.equal(c.connected,false);
 assert.ok(streams[1].closed);
});
test('401 during a disconnect clears all private state without automatic login',async t=>{
 const {c,streams,views}=fixture(t);
 await c.sync();
 await streams[0].onopen();
 c.request=async path=>{assert.equal(path,'state');throw {status:401}};
 await streams[0].onerror();
 assert.equal(c.state,null);
 assert.equal(views.at(-1).s,null);
 assert.match(views.at(-1).note,/过期/);
});
test('lost creation response triggers a receipt lookup and never another creation',async t=>{
 const {c,streams,requests,views}=fixture(t);
 await c.sync();
 await streams[0].onopen();
 await c.send('characters/create',{name:'星辰',slot:0,template:'0'});
 assert.ok(c.pending);
 const id=c.pending;
 const saved={...second,receipts:[{request_id:id}]};
 c.request=async path=>{assert.equal(path,'state');return saved};
 await streams[1].onopen();
 assert.equal(c.pending,null);
 assert.equal(views.at(-1).s,saved);
 assert.match(views.at(-1).note,/核对操作回执/);
 assert.deepEqual(requests,['config','state','characters/create','config']);
});
test('lost logout cannot show a save confirmation',async t=>{
 const {c,streams,views}=fixture(t);
 await c.sync();
 await streams[0].onopen();
 await c.send('logout');
 c.request=async()=>{throw {status:401}};
 await streams[1].onerror();
 assert.equal(c.state,null);
 assert.doesNotMatch(views.at(-1).note,/已保存/);
});
