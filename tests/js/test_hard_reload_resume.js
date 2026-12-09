// Offline transport-only hard-reload regressions. No real network or browser.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const script=fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8');
const key='lrmm.resume.1707.v1';
const storage=(initial={})=>{
 const values=new Map(Object.entries(initial)),writes=[];
 return {values,writes,getItem:k=>values.get(k)??null,setItem(k,v){writes.push([k,v]);values.set(k,v)},removeItem(k){writes.push([k,null]);values.delete(k)}};
};
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
const state=(phase='online')=>({mode:'standalone',ready:phase==='online',phase,epoch:7,last_event_id:10,metrics:[],world:{clock:{source:'map_entry',server_tick:500,received_ms:100}},latest:phase==='online'?[{slot:0,target:[10,10]}]:[]});
function page(store=storage(),config={mode:'standalone',token:'memory-only-token'}){
 const requests=[],sources=[],statuses=[],events=[],hydrated=[];
 const root={sessionStorage:store};
 Object.defineProperty(root,'localStorage',{get(){throw Error('localStorage must not be used')}});
 const context=vm.createContext({window:root,performance:{now:()=>100},clearTimeout,setTimeout,
  fetch:async(path,options)=>{requests.push({path,options});return {ok:true,json:async()=>path==='/api/config'?config:state()}},
  EventSource:class {constructor(url){this.url=url;sources.push(this)}close(){this.closed=true}}
 });
 vm.runInContext(script,context);
 const connection=new root.LiveConnection(s=>hydrated.push(s),()=>{},s=>statuses.push(s),e=>events.push(e));
 return {connection,requests,sources,statuses,events,hydrated,root,context,store};
}
async function open(p){await p.sources.at(-1).onopen()}
function onlyReads(p){assert(p.requests.every(r=>!r.options.method),'resume must issue zero POSTs');assert(p.requests.every(r=>['/api/config','/api/state'].includes(r.path)));assert(p.sources.every(s=>s.url==='/api/events'))}
(async()=>{
 let passed=0;
 async function test(name,run){await run();passed++;console.log('PASS '+name)}
 await test('no exact marker means zero API requests and zero SSE',async()=>{
  for(const value of [null,'0','true','',JSON.stringify({token:'old'})]){
   const p=page(storage(value===null?{}:{[key]:value}));
   assert.equal(await p.connection.resumeIfRequested(),false);assert.equal(await p.connection.resumeIfRequested(),false);
   assert.equal(p.requests.length,0);assert.equal(p.sources.length,0);
  }
 });
 await test('same-tab marker restores state with GET and one stream; repeated calls are idempotent',async()=>{
  const p=page(storage({[key]:'1'})),a=p.connection.resumeIfRequested(),b=p.connection.resumeIfRequested();
  assert.equal(a,b);assert.equal(await a,true);await open(p);assert.equal(p.connection.ready,true);
  assert.equal(await p.connection.resumeIfRequested(),true);assert.equal(p.sources.length,1);
  assert.deepEqual(p.requests.map(r=>r.path),['/api/config','/api/state']);onlyReads(p);
 });
 await test('connect marks only after standalone config and immediately before login',async()=>{
  const p=page(),config=deferred();p.connection.get=()=>config.promise;
  p.connection.post=async(path,body)=>{assert.equal(p.store.values.get(key),'1');assert.equal(path,'/api/login');assert.equal(body.select_character,true)};
  const connecting=p.connection.connect({selectCharacter:true});assert.equal(p.store.values.has(key),false);
  config.resolve({mode:'standalone',token:'secret'});await connecting;
  assert.deepEqual([...p.store.values],[[key,'1']]);assert.deepEqual(p.store.writes,[[key,'1']]);
 });
 await test('hard reload after unknown login result reads state and never logs in again',async()=>{
  const p=page();p.connection.post=async()=>{throw Error('unknown login result')};
  await assert.rejects(p.connection.connect(),/unknown login/);assert.equal(p.store.values.get(key),'1');
  const reloaded=page(p.store);assert.equal(await reloaded.connection.resumeIfRequested(),true);await open(reloaded);onlyReads(reloaded);
  assert.equal(reloaded.connection.ready,true);assert.equal(reloaded.hydrated.length,1);
 });
 await test('rejected login also remains read-only recoverable until authoritative offline',async()=>{
  const p=page();p.connection.post=async()=>{const e=Error('rejected');e.serverRejected=true;throw e};
  await assert.rejects(p.connection.connect());assert.equal(p.store.values.get(key),'1');
  const reloaded=page(p.store);await reloaded.connection.resumeIfRequested();
  reloaded.connection.get=async()=>state('offline');await open(reloaded);
  assert.equal(p.store.values.has(key),false);onlyReads(reloaded);
 });
 await test('explicit standalone attach creates marker, close and refresh retain it',async()=>{
  const p=page();await p.connection.attach();assert.equal(p.store.values.get(key),'1');
  p.connection.close();assert.equal(p.store.values.get(key),'1');p.connection.refresh();await open(p);
  assert.equal(p.store.values.get(key),'1');assert.equal(p.sources.length,2);assert.equal(p.sources[0].closed,true);onlyReads(p);
 });
 await test('legacy connect and attach never create marker',async()=>{
  for(const method of ['connect','attach']){const p=page(storage(),{mode:'legacy'});await p.connection[method]();assert.equal(p.store.values.has(key),false);onlyReads(p)}
 });
 await test('a separate tab store does not inherit intent and contains no identity or assets',async()=>{
  const p=page();await p.connection.connect();assert.deepEqual([...p.store.values],[[key,'1']]);
  const other=page();assert.equal(await other.connection.resumeIfRequested(),false);assert.equal(other.requests.length,0);
 });
 await test('successful current logout and character cancel clear marker',async()=>{
  for(const selection of [null,{epoch:7}]){
   const p=page();await p.connection.attach();await p.connection.disconnect(selection);
   assert.equal(p.store.values.has(key),false);
   assert.equal(p.requests.at(-1).path,selection?'/api/characters/cancel':'/api/logout');
  }
 });
 await test('unknown or rejected logout retains marker; a new page only reads current state',async()=>{
  for(const rejected of [false,true]){
   const p=page();await p.connection.attach();p.connection.post=async()=>{const e=Error('logout unresolved');if(rejected)e.serverRejected=true;throw e};
   await assert.rejects(p.connection.disconnect());assert.equal(p.store.values.get(key),'1');
   const next=page(p.store);await next.connection.resumeIfRequested();await open(next);assert.equal(next.connection.ready,true);onlyReads(next);
  }
 });
 await test('late logout success or failure cannot clear a newer connection marker',async()=>{
  for(const failed of [false,true]){
   const p=page();await p.connection.attach();const pending=deferred();p.connection.post=()=>pending.promise;
   const logout=p.connection.disconnect(),observed=logout.catch(e=>e);await p.connection.attach();
   if(failed)pending.reject(Error('old logout'));else pending.resolve({});
   assert.equal(failed?(await observed).message:await observed,failed?'old logout':false);
   assert.equal(p.store.values.get(key),'1');assert.equal(p.statuses.at(-1),'正在同步当前连接，不会重新登录');
  }
 });
 await test('late config cannot create marker or open obsolete stream',async()=>{
  for(const method of ['connect','attach']){
   const p=page(),pending=deferred();p.connection.get=()=>pending.promise;
   const operation=p.connection[method]();p.connection.close();pending.resolve({mode:'standalone',token:'old'});await operation;
   assert.equal(p.store.values.has(key),false);assert.equal(p.requests.length,0);assert.equal(p.sources.length,0);
  }
 });
 await test('stale generation, invalid stream and old epoch offline snapshots preserve current marker',async()=>{
  const p=page();await p.connection.attach();await open(p);const generation=p.connection.generation;
  await p.connection.sync(state('offline'),generation-1);await p.connection.sync(state('offline'),generation,()=>false);
  await p.connection.event({type:'snapshot',id:11,epoch:6,state:state('offline')});
  assert.equal(p.store.values.get(key),'1');assert.equal(p.connection.ready,true);
  await p.connection.event({type:'snapshot',id:12,epoch:7,state:state('offline')});assert.equal(p.store.values.has(key),false);
 });
 await test('a late state GET from an old stream cannot clear new marker',async()=>{
  const p=page();await p.connection.attach();const old=p.sources[0],pending=deferred();p.connection.get=()=>pending.promise;
  const opening=old.onopen();await Promise.resolve();
  p.connection.get=async()=>({mode:'standalone'});await p.connection.attach();pending.resolve(state('offline'));await opening;
  assert.equal(p.store.values.get(key),'1');assert.equal(old.closed,true);
 });
 await test('late state responses cannot change the clock after stream replacement or reconnect',async()=>{
  for(const replace of [true,false]){
   const p=page();await p.connection.attach();await open(p);
   const source=p.sources[0],stale=deferred(),current=deferred(),reading=deferred();
   let reads=0;
   p.context.fetch=async()=>({ok:true,json:()=>{
    if(++reads===1){reading.resolve();return stale.promise}
    return current.promise;
   }});
   const oldOpen=source.onopen();await reading.promise;
   if(replace)p.connection.refresh();else source.onerror();
   const newOpen=p.sources.at(-1).onopen();
   if(replace){current.resolve({...state(),bridge_ms:1000,last_event_id:22});await newOpen}
   const clock=p.connection.bridgeNow();
   stale.resolve({...state(),bridge_ms:500,last_event_id:11});await oldOpen;
   assert.equal(p.connection.bridgeNow(),clock,'an invalid stream cannot recalibrate the current clock');
   if(!replace){current.resolve({...state(),bridge_ms:1000,last_event_id:22});await newOpen}
   assert.equal(p.connection.bridgeNow(),1000);
   assert.equal(p.connection.lastId,22);
   assert.equal(p.connection.ready,true);
  }
 });
 await test('transitional snapshots and connection error keep intent until explicit offline snapshot',async()=>{
  const p=page();await p.connection.attach();
  for(const phase of ['login','characters','selecting','entering','transitioning','reconnecting','failed'])await p.connection.sync(state(phase),p.connection.generation);
  p.sources[0].onerror();assert.equal(p.store.values.get(key),'1');
  await p.connection.sync(state('offline'),p.connection.generation);assert.equal(p.store.values.has(key),false);
  const next=page(p.store);assert.equal(await next.connection.resumeIfRequested(),false);assert.equal(next.requests.length,0);
 });
 await test('config failure retains intent without retry; manual attach can recover',async()=>{
  const p=page(storage({[key]:'1'}));let gets=0;
  p.connection.get=async()=>{gets++;throw Error('config unavailable')};
  await assert.rejects(p.connection.resumeIfRequested(),/config unavailable/);await assert.rejects(p.connection.resumeIfRequested());
  assert.equal(gets,1);assert.equal(p.sources.length,0);assert.equal(p.store.values.get(key),'1');
  p.connection.get=async()=>({mode:'standalone'});await p.connection.attach();assert.equal(p.sources.length,1);
  const fresh=page();fresh.connection.get=async()=>{throw Error('config unavailable')};await assert.rejects(fresh.connection.connect());assert.equal(fresh.store.values.has(key),false);
 });
 await test('missing or throwing sessionStorage safely skips startup; manual login and sync still work',async()=>{
  for(const kind of ['missing','getter','methods']){
   const p=page();
   if(kind==='missing')delete p.root.sessionStorage;
   if(kind==='getter')Object.defineProperty(p.root,'sessionStorage',{get(){throw Error('blocked storage')}});
   if(kind==='methods')p.root.sessionStorage={getItem(){throw Error('blocked read')},setItem(){throw Error('blocked write')},removeItem(){throw Error('blocked remove')}};
   assert.equal(await p.connection.resumeIfRequested(),false);assert.equal(p.requests.length,0);
   await p.connection.connect();assert.equal(p.requests.filter(r=>r.options.method==='POST').length,1);
   await p.connection.attach();await p.connection.disconnect();
  }
 });
 await test('startup does not supersede manual action; stale startup resolution is false',async()=>{
  const p=page();await p.connection.attach();const generation=p.connection.generation;
  assert.equal(await p.connection.resumeIfRequested(),false);assert.equal(p.connection.generation,generation);assert.equal(p.sources.length,1);
  const next=page(storage({[key]:'1'})),pending=deferred();next.connection.get=()=>pending.promise;
  const resuming=next.connection.resumeIfRequested();next.connection.close();pending.resolve({mode:'standalone'});
  assert.equal(await resuming,false);assert.equal(next.sources.length,0);assert.equal(next.store.values.get(key),'1');
  const late=page(storage({[key]:'1'})),failing=deferred();late.connection.get=()=>failing.promise;
  const obsolete=late.connection.resumeIfRequested();late.connection.close();failing.reject(Error('old config failure'));
  assert.equal(await obsolete,false);assert.equal(late.sources.length,0);assert.equal(late.store.values.get(key),'1');
 });
 console.log(`Hard reload resume: ${passed} offline regressions passed`);
})().catch(e=>{console.error(e);process.exitCode=1});
