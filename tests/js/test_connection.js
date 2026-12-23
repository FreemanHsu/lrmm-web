'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {advance,checkState,RemakeConnection}=require('../../web/src/core/connection.js');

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

function catalog(t){
 const id='a'.repeat(64),next='b'.repeat(64),requests=[],locks=[];
 const view={lock:(...args)=>locks.push(args),show:()=>assert.fail('stale paint')};
 const c=new RemakeConnection(view),stream={close(){this.closed=true}};
 let reloads=0;
 c.stream=stream;c.connected=true;c.state=first;
 const previous=Object.getOwnPropertyDescriptor(global,'location');
 Object.defineProperty(global,'location',{value:{reload:()=>reloads++},configurable:true});
 const response=(content,status=200)=>({ok:status===200,status,
  headers:{get:name=>name==='X-LRMM-Content'?content:null},json:async()=>({})});
 const answer=[];
 t.mock.method(global,'fetch',async(path,options)=>{
  requests.push(path);
  assert.equal(options.cache,'no-store');
  return answer.shift();
 });
 t.after(()=>{
  c.stop();
  if(previous)Object.defineProperty(global,'location',previous);
  else delete global.location;
 });
 return {c,id,next,stream,answer,response,requests,locks,reloads:()=>reloads};
}
test('catalog change on expiry retires the old document once without replay or loss of pending ID',async t=>{
 const {c,id,next,stream,answer,response,requests,locks,reloads}=catalog(t);
 answer.push(response(id),response(id),response(next,401),response(next));
 await c.request('config');
 await c.request('state');
 c.pending='unresolved';
 await Promise.all([assert.rejects(c.request('state'),/content changed/),c.request('config')]);
 assert.equal(reloads(),1);
 assert.ok(stream.closed&&!c.connected&&!c.state);
 assert.equal(c.pending,'unresolved');
 assert.equal(locks.length,1);
 assert.equal(locks[0][0],true);
 await c.sync();
 await c.send('login');
 assert.deepEqual(requests,['/api/config','/api/state','/api/state','/api/config']);
});
test('late catalog probes, absent or malformed headers and unrelated endpoints do not reload',async t=>{
 const {c,id,next,answer,response,reloads}=catalog(t);
 answer.push(response(id),response(next),response(null),response(next.toUpperCase()),response(next));
 await c.request('config');
 const old=c.request('state');
 c.stop();
 await old;
 await c.request('config');
 await c.request('config');
 await c.request('workshop');
 assert.equal(c.contentID,id);
 assert.equal(reloads(),0);
 answer.push(response(next));
 await assert.rejects(c.request('config'),/content changed/);
 assert.equal(reloads(),1);
});

test('only same-origin POST overrides no-referrer for Safari and carries CSRF, redirects fail closed',async t=>{
 const c=new RemakeConnection({});
 c.csrf='synthetic';
 const requests=[];
 t.mock.method(global,'fetch',async(path,init)=>{
  requests.push([path,init]);
  return {ok:true,json:async()=>({})};
 });
 const body={name:'星辰'};
 await c.request('login',body);
 await c.request('config');
 await c.request('state');
 assert.deepEqual(requests.map(([path])=>path),['/api/login','/api/config','/api/state']);
 for(const [,init] of requests){
  assert.equal(init.mode,'same-origin');
  assert.equal(init.redirect,'error');
  assert.equal(init.cache,'no-store');
 }
 const post=requests[0][1];
 assert.equal(post.method,'POST');
 assert.equal(post.referrerPolicy,'strict-origin');
 assert.equal(post.headers['X-CSRF-Token'],'synthetic');
 assert.equal(post.headers['Content-Type'],'application/json');
 assert.deepEqual(JSON.parse(post.body),body);
 for(const [,get] of requests.slice(1)){
  assert.equal(get.method??'GET','GET');
  assert.equal(get.referrerPolicy,undefined);
  assert.equal(get.headers?.['X-CSRF-Token'],undefined);
  assert.equal(get.body,undefined);
 }
});
