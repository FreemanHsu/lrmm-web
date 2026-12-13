'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.hidden=false;this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const state=()=>({epoch:3,last_event_id:5,world:{map:'057',player:{name:'<Hero>',entity_id:12,cell:[30,40],status:1,hp:0,max_hp:59,stats:[]}},hero_revival:{eligible:true,death_revision:2,operation:null}});
const receipt=(body,status='pending',destination='057')=>({kind:'hero_revive',request_id:body.request_id,epoch:body.epoch,character:'<Hero>',status,from:{map:'057',entity:12,cell:[30,40]},to:status==='confirmed'?{epoch:body.epoch+1,map:destination,cell:[10,20],hp:59,max_hp:59,mp:15,max_mp:15}:null});
function setup(s=state()){
 const nodes=new Map(['panel','description','preview','select','confirm','cancel','status'].map(k=>['hero-revival-'+k,new Element])),calls=[];let n=0,eventId=5,refreshes=0,shared='';
 const w={},context=vm.createContext({window:w,document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>`revive-${++n}`}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/hero-revival-ui.js','utf8'),context);
 const live={epoch:s.epoch,generation:1,lastId:5,ready:true,post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject})),refresh:()=>{refreshes++;return Promise.resolve()}};
 const view={live,liveWorld:s.world,heroRevivalGate:()=>shared},ui=new w.HeroRevivalUI(view);ui.sync(s);
 const sync=(s,stream=live.generation)=>{view.liveWorld=s.world;ui.sync(s,stream)};
 const event=(op,patch={})=>ui.event({type:'hero_revival',epoch:live.epoch,id:++eventId,state:{eligible:op?.status!=='confirmed',death_revision:ui.state?.death_revision||2,operation:op},...patch});
 return {ui,live,view,calls,sync,event,node:k=>nodes.get('hero-revival-'+k),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('normal death preview/cancel send nothing and explain original cost without a countdown',async()=>{
 const x=setup(),before=copy(x.view.liveWorld);assert.equal(typeof require('../../web/hero-revival-ui.js'),'function');assert.equal(x.node('panel').hidden,false);
 assert.match(x.node('description').textContent,/不扣金币或物品.*可能已经损失经验/);assert.doesNotMatch(x.node('status').textContent,/30|倒计时/);
 x.node('select').onclick();assert.equal(x.ui.busy,true);assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/不改变生命/);
 x.node('cancel').onclick();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/未发送/);assert.deepEqual(copy(x.view.liveWorld),before);
});
test('living, HP0 without status1, missing state and incomplete identity never send',async()=>{
 const edits=[s=>s.hero_revival=null,s=>s.hero_revival.eligible=false,s=>s.hero_revival.death_revision=0,s=>s.hero_revival.death_revision=true,s=>s.hero_revival.extra=1,s=>s.world.player.status=0,s=>delete s.world.player.status,s=>s.world.player.entity_id=8192,s=>s.world.player.cell=[1],s=>s.world.player.cell=[256,0],s=>s.world.player.name='',s=>s.world.player.hp='0',s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const s=state();s.world.player.status=0;s.world.player.hp=59;s.hero_revival.eligible=false;assert.equal(setup(s).node('panel').hidden,true);
});
test('13-bit own identity permits IDs above the old 1023 assumption',async()=>{const s=state();s.world.player.entity_id=8191;assert.equal(setup(s).ui.select(),true)});
test('strict body single POST, no optimistic world change, cancellation cannot undo sent request',async()=>{
 const x=setup(),before=copy(x.view.liveWorld);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.select(),false);
 assert.equal(r.path,'/api/player/revive');assert.deepEqual(r.body,{epoch:3,request_id:'revive-1',death_revision:2});assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/不能撤销/);assert.deepEqual(copy(x.view.liveWorld),before);
 x.event(receipt(r.body));r.resolve(receipt(r.body));await p;assert.equal(x.ui.operation.status,'pending');assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);
});
test('shared operation lock fails closed and busy does not recurse into it',async()=>{
 for(const value of [undefined,false,null,'等待资产核对']){const x=setup();x.ui.select();x.shared=value;await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();delete x.view.heroRevivalGate;assert.equal(x.ui.select(),false);x.view.heroRevivalGate=()=>'';x.ui.select();x.view.heroRevivalGate=()=>{throw Error('recursive shared gate')};assert.equal(x.ui.busy,true);
});
test('revision, world, stream and identity changes invalidate preview before POST',async()=>{
 const edits=[x=>x.ui.state.death_revision++,x=>x.ui.state.eligible=false,x=>x.live.generation++,x=>x.live.epoch++,x=>x.view.liveWorld=copy(x.view.liveWorld),x=>x.ui.world.player.name='Other',x=>x.ui.world.player.cell[0]++,x=>x.ui.world.player.status=0];
 for(const edit of edits){const x=setup();x.ui.select();edit(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null)}
});
test('HTTP confirmed is only transport; one read refresh and no inferred result',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.resolve(receipt(r.body,'confirmed'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.equal(x.ui.world.player.hp,0);
 x.ui.world.player.hp=59;x.ui.world.player.status=0;x.ui.event({type:'vitals',epoch:3,id:9});assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1);
});
test('normal B0 same-map and cross-map new entry confirms the original epoch operation',async()=>{
 for(const destination of ['057','111']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));x.event(receipt(r.body,'transitioning'));assert.match(x.node('status').textContent,/完整入图/);
  x.live.ready=false;x.ui.event({type:'phase',epoch:3,id:9,phase:'transitioning'});assert.equal(x.ui.busy,true);
  const s=state();s.epoch=4;s.last_event_id=11;s.world.map=destination;s.world.player.cell=[10,20];s.world.player.hp=59;s.world.player.status=0;s.hero_revival={eligible:false,death_revision:2,operation:receipt(r.body,'confirmed',destination)};
  x.live.epoch=4;x.live.generation++;x.live.ready=true;x.sync(s);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.operation.epoch,3);assert.equal(x.ui.operation.to.epoch,4);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器已确认复活回城/);
  assert.equal(x.node('panel').open,false);
  x.node('panel').open=true;x.ui.paint();assert.equal(x.node('panel').open,true);
  r.reject(Error('late old HTTP'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.operation.status,'confirmed');
 }
});
test('new login alive shows current HP and prior unconfirmed without upgrading or retrying',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'unconfirmed'));assert.equal(x.ui.busy,true);
 const s=state();s.epoch=5;s.last_event_id=12;s.world.player.status=0;s.world.player.hp=59;s.hero_revival={eligible:false,death_revision:0,operation:{...receipt(r.body,'unconfirmed'),prior_session:true}};
 x.live.epoch=5;x.live.generation++;x.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.previousOperation.status,'unconfirmed');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/59\/59.*当前存活.*上次.*未确认.*不证明/);
 r.resolve(receipt(r.body,'confirmed'));await p;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
});
test('new-epoch empty-world handoff snapshots retain the flight and accept final full entry',async()=>{
 for(const carriesReceipt of [false,true]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));x.live.epoch=4;x.live.generation++;x.live.ready=false;
  x.ui.event({type:'phase',epoch:4,id:9,phase:'transitioning'});
  x.sync({epoch:4,last_event_id:10,phase:'transitioning',world:null,hero_revival:{eligible:false,death_revision:2,operation:carriesReceipt?receipt(r.body,'transitioning'):null}});
  assert.equal(x.ui.busy,true);assert.equal(x.ui.flight.request_id,r.body.request_id);r.resolve(receipt(r.body,'confirmed'));await p;assert.equal(x.refreshes,0);assert.notEqual(x.ui.operation?.status,'confirmed');
  const s=state();s.epoch=4;s.last_event_id=12;s.world.player.status=0;s.world.player.hp=59;s.hero_revival={eligible:false,death_revision:2,operation:receipt(r.body,'confirmed')};x.live.ready=true;x.sync(s);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);
 }
});
test('a fresh tab hydrated during B0 retains old-epoch transitioning until complete entry',()=>{
 const op=receipt({epoch:3,request_id:'another-tab'},'transitioning');const x=setup({epoch:4,last_event_id:5,phase:'transitioning',world:null,hero_revival:{eligible:false,death_revision:2,operation:op}});assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.status,'transitioning');
 const s=state();s.epoch=4;s.last_event_id=8;s.world.player.status=0;s.world.player.hp=59;s.hero_revival={eligible:false,death_revision:2,operation:receipt({epoch:3,request_id:'another-tab'},'confirmed')};x.sync(s);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);
});
test('empty-world reconnect snapshot cannot discard a flight before its prior-session record',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.epoch=5;x.live.generation++;x.sync({epoch:5,last_event_id:9,phase:'connecting',world:null,hero_revival:{eligible:false,death_revision:0,operation:null}});assert.equal(x.ui.busy,true);
 const s=state();s.epoch=5;s.last_event_id=12;s.world.player.status=0;s.world.player.hp=59;s.hero_revival={eligible:false,death_revision:0,operation:{...receipt(r.body,'unconfirmed'),prior_session:true}};x.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.previousOperation.status,'unconfirmed');r.reject(Error('old'));await p;assert.equal(x.refreshes,0);
});
test('prior confirmed is historical; unrelated character history never displays',()=>{
 const s=state();s.epoch=8;s.hero_revival.operation={...receipt({epoch:3,request_id:'prior'},'confirmed'),prior_session:true};const x=setup(s);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/上次回城记录.*历史记录/);
 s.hero_revival.operation.character='Other';assert.equal(setup(s).ui.previousOperation,null);
});
test('a new death event retains eligibility beside a prior-session receipt, exactly as sync does',async()=>{
 for(const status of ['confirmed','unconfirmed']){
  const s=state();s.epoch=8;s.world.player.status=0;s.world.player.hp=59;s.hero_revival={eligible:false,death_revision:1,operation:{...receipt({epoch:3,request_id:'history'},status),prior_session:true}};
  const x=setup(s);
  assert.equal(x.node('panel').open===false,status==='confirmed');
  x.ui.world.player.status=1;x.ui.world.player.hp=0;
  const death={eligible:true,death_revision:2,operation:copy(s.hero_revival.operation)};
  x.event(death.operation,{state:death});assert.equal(x.ui.state.eligible,true);assert.equal(x.ui.state.death_revision,2);assert.equal(x.node('select').disabled,false);assert.equal(x.ui.operation,null);assert.equal(x.ui.flight,null);assert.equal(x.calls.length,0);assert.match(x.node('status').textContent,/上次回城记录.*历史记录/);
  if(status==='confirmed')assert.equal(x.node('panel').open,true);
  x.sync({...s,last_event_id:10,hero_revival:death});assert.equal(x.node('select').disabled,false);assert.equal(x.ui.select(),true);
  const p=x.ui.confirm(),r=x.calls[0];assert.deepEqual(r.body,{epoch:8,request_id:'revive-1',death_revision:2});assert.equal(x.ui.operation,null);assert.equal(x.ui.world.player.hp,0);
  r.reject(Error('synthetic unknown'));await p;assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);
 }
});
test('historical events preserve epoch, stream, identity, revision and receipt-shape guards',()=>{
 const s=state();s.epoch=8;s.hero_revival={eligible:false,death_revision:2,operation:{...receipt({epoch:3,request_id:'history'},'confirmed'),prior_session:true}};
 const cases=[
  {epoch:7},{stream:0},{id:5},{state:{eligible:true,death_revision:1,operation:s.hero_revival.operation}},
  ...[{character:'Other'},{epoch:8,to:{...s.hero_revival.operation.to,epoch:9}},{status:'pending',to:null},{status:'confirmed',to:null},{extra:1}].map(change=>({state:{eligible:true,death_revision:3,operation:{...s.hero_revival.operation,...change}}}))
 ];
 for(const patch of cases){const x=setup(copy(s)),before=copy(x.ui.state);x.event(s.hero_revival.operation,{state:{eligible:true,death_revision:3,operation:s.hero_revival.operation},...patch});assert.deepEqual(copy(x.ui.state),before);assert.equal(x.node('select').disabled,true);assert.equal(x.calls.length,0)}
 const x=setup(copy(s));x.view.liveWorld=copy(s.world);x.event(s.hero_revival.operation,{state:{eligible:true,death_revision:3,operation:s.hero_revival.operation}});assert.equal(x.ui.state.eligible,false);
});
test('old history cannot release or acknowledge a current unknown flight across event and sync',async()=>{
 const s=state();s.epoch=8;const x=setup(s);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('synthetic unknown'));await p;const flight=x.ui.flight;
 const historical={eligible:true,death_revision:3,operation:{...receipt({epoch:3,request_id:'history'},'confirmed'),prior_session:true}};
 x.event(historical.operation,{state:historical});assert.equal(x.ui.flight,flight);assert.equal(x.ui.state.death_revision,2);assert.equal(x.ui.operation,null);assert.equal(x.ui.previousOperation,null);
 x.live.generation++;x.sync({...s,last_event_id:20,hero_revival:historical});assert.equal(x.ui.flight,flight);assert.equal(x.node('select').disabled,true);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/结果未明时不要重复提交/);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('historical event cannot replace an active confirmed receipt',()=>{
 const s=state();s.epoch=4;s.hero_revival={eligible:false,death_revision:2,operation:receipt({epoch:3,request_id:'current'},'confirmed')};const x=setup(s),before=copy(x.ui.state),op=copy(x.ui.operation);
 x.event({...receipt({epoch:1,request_id:'history'},'confirmed'),prior_session:true},{state:{eligible:true,death_revision:3,operation:{...receipt({epoch:1,request_id:'history'},'confirmed'),prior_session:true}}});assert.deepEqual(copy(x.ui.operation),op);assert.deepEqual(copy(x.ui.state),before);assert.equal(x.calls.length,0);
});
test('server timeout stays unconfirmed through same-epoch snapshots and late replies',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'unconfirmed'));x.event(receipt(r.body));assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.ui.busy,true);
 const s=state();s.last_event_id=20;x.live.generation++;x.sync(s);await x.ui.confirm();r.reject(Object.assign(Error('late reject'),{serverRejected:true}));await p;assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);
});
test('unknown HTTP refreshes once, keeps send lock and handles read failure',async()=>{
 for(const fails of [false,true]){const x=setup();if(fails)x.live.refresh=()=>Promise.reject(Error('read failed'));x.ui.select();const p=x.ui.confirm();x.calls[0].reject(Error('lost'));await p;assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1);if(fails)assert.match(x.node('status').textContent,/同步未完成/);else assert.equal(x.refreshes,1);await x.ui.confirm();assert.equal(x.calls.length,1)}
});
test('explicit gateway rejection releases only before authoritative receipt',async()=>{
 for(const seen of [false,true]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(seen)x.event(receipt(r.body));r.reject(Object.assign(Error('guard'),{serverRejected:true}));await p;assert.equal(x.ui.busy,seen);assert.equal(x.refreshes,0);assert.equal(x.ui.operation?.status,seen?'pending':undefined)}
});
test('old epoch, stream and ID events cannot modify current preview or receipt',async()=>{
 const x=setup();x.ui.select();const before=copy(x.ui.state);
 for(const patch of [{epoch:2},{stream:0},{id:5},{id:4},{id:true}]){x.event(null,{state:{eligible:false,death_revision:8,operation:null},...patch});assert.deepEqual(copy(x.ui.state),before);assert.notEqual(x.ui.preview,null)}
 x.ui.event({type:'hero_revival',epoch:3,id:100,state:{eligible:false,death_revision:8,operation:null}},0);assert.deepEqual(copy(x.ui.state),before);
 const s=state();s.last_event_id=1;s.hero_revival.eligible=false;x.ui.sync(s);assert.notEqual(x.ui.preview,null);
 const old=state();old.hero_revival.death_revision=1;old.last_event_id=100;x.ui.sync(old);assert.notEqual(x.ui.preview,null);
});
test('same-epoch refresh or clear invalidates late HTTP without clearing unresolved request',async()=>{
 for(const clear of [false,true]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(clear)x.ui.clear();x.live.generation++;x.sync(state());r.reject(Object.assign(Error('stale transport'),{serverRejected:true}));await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);await x.ui.confirm();assert.equal(x.calls.length,1)}
});
test('wrong ID, epoch, character, source and malformed receipt cannot acknowledge a flight',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 for(const patch of [{request_id:'other'},{epoch:2},{character:'Other'},{from:{map:'057',entity:13,cell:[30,40]}},{status:'success'},{status:'confirmed',to:null},{kind:'pet_revive'},{prior_session:true},{extra:1}]){x.event({...receipt(r.body),...patch});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'transitioning'));x.event(receipt(r.body));assert.equal(x.ui.operation.status,'transitioning');r.resolve({});await p;
});
test('a subsequent death uses its new revision and retired receipt cannot replace it',async()=>{
 const first=receipt({epoch:2,request_id:'previous'},'confirmed');const s=state();s.hero_revival={eligible:false,death_revision:1,operation:first};s.world.player.status=0;s.world.player.hp=59;const x=setup(s);assert.equal(x.ui.operation.status,'confirmed');
 x.ui.world.player.status=1;x.ui.world.player.hp=0;x.ui.event({type:'hero_revival',epoch:3,id:10,state:{eligible:true,death_revision:2,operation:null}});assert.equal(x.ui.select(),true);const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.death_revision,2);x.event(first,{id:11});assert.equal(x.ui.operation,null);x.event(receipt(r.body),{id:12});assert.equal(x.ui.operation.request_id,r.body.request_id);r.resolve({});await p;
});
test('no timers or automatic writes are installed by a fresh death snapshot or clear',()=>{
 const x=setup();for(let i=0;i<10;i++){x.ui.paint();x.sync(state())}x.ui.clear();assert.equal(x.calls.length,0);assert.equal(x.refreshes,0);assert.equal(x.node('confirm').disabled,true);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} hero revival UI groups passed; synthetic state/transport only, no live revival.`)})().catch(e=>{console.error(e);process.exitCode=1});
