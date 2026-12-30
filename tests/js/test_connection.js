'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {advance,checkState,RemakeConnection}=require('../../web/src/core/connection.js');

const first={epoch:3,version:1,last_event_id:1,selection_id:1,entry_generation:0,
 phase:'selecting',ready:false,characters:[],features:['characters','enter057'],receipts:[]};
const second={...first,selection_id:2,version:2,last_event_id:2};

test('trade lock with full bags explains capacity without changing character slot rejections',async t=>{
 const c=new RemakeConnection({});
 t.mock.method(global,'fetch',async()=>({ok:false,status:409,json:async()=>({code:'FULL'})}));
 await assert.rejects(c.request('trade',{action:'lock'}),{code:'FULL',status:409,message:/背包已满.*调整双方报价/});
 await assert.rejects(c.request('characters',{action:'create'}),{code:'FULL',status:409,message:/角色槽已满/});
});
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

function serviceTab(t){
 const {c}=fixture(t),requests=[],records=new Map(),prior=global.sessionStorage;
 global.sessionStorage={getItem:k=>records.get(k),setItem:(k,v)=>records.set(k,v),removeItem:k=>records.delete(k)};
 t.after(()=>{global.sessionStorage=prior});
 c.connected=true;
 const state=(near=false,moving=false)=>({...second,ready:true,entry_generation:1,phase:'online',features:['game'],
  world:{clock:{server_tick:100},player:{id:'actor'},motion:{moving},map:'057',game:{
   version:7,economy:{shop:{near},storage:{near}},pets:{list:[{id:'core',place:'vault'},{id:'partner',place:'team'}]}}}});
 c.publish(state());
 let revision=0;
 c.request=async(path,body)=>{
  requests.push({path,body});
  if(path==='npc')return body.action==='close'?{closed:true}:
   {target:body.target,branch:body.branch,expires:120100,near:c.state.world.game.economy.shop.near,revision:++revision};
  if(path==='game')return {request_id:body.request_id,version:8,result:'确认'};
  assert.fail(path);
 };
 return {c,state,requests,records};
}

test('a story hand-in requires the exact site, final page and confirmation, without changing legacy orders',async t=>{
 const {c,state,requests,records}=serviceTab(t);
 const s=state(true);
 const site={id:2,key:'story:2:251',mode:'finish',near:true};
 s.world.game.story=[site];
 c.publish(s);
 const order={target:'2',npc:site.key,confirm:true,contact_revision:501};
 await c.npc('open',site.key);
 await c.npc('choose',site.key,'page1');
 await c.game('quest_finish',order);
 const contact=await c.npc('choose',site.key,'finish');
 for(const patch of [{target:'1'},{npc:'story:2:210'},{confirm:false},{npc:undefined}])
  await c.game('quest_finish',{...order,...patch});
 await c.game('quest_start',order);
 assert.equal(requests.length,3);
 const r=await c.game('quest_finish',order);
 assert.equal(r.version,8);
 assert.equal(requests.at(-1).body.contact_revision,contact.revision);
 assert.equal(records.size,0);
 await c.npc('open','quest:2');
 await c.npc('choose','quest:2','quest');
 await c.game('quest_finish',order);
 assert.equal(requests.length,6);
 await c.game('quest_finish',{target:'2'});
 assert.equal(requests.length,7);
 const last=requests.at(-1).body;
 for(const field of ['npc','confirm','key','slot'])assert.ok(!(field in last));
});

test('story steps do not inherit each other and only the fruit tree can take back unripe fruit',async t=>{
 const {c,state,requests}=serviceTab(t);
 const s=state(true);
 const tree={id:140,key:'story:140:320',mode:'step',step:'pick',near:true};
 const stone={id:141,key:'story:141:268',mode:'step',step:'read',near:true};
 s.world.game.story=[tree,stone];c.publish(s);
 for(const site of [tree,stone]){
  await c.npc('open',site.key);
  const contact=await c.npc('choose',site.key,'step');
  const fields={target:String(site.id),npc:site.key,confirm:true};
  const length=requests.length;
  for(const key of ['ask',undefined,site===tree?'read':'pick'])
   await c.game('quest_step',{...fields,key});
  assert.equal(requests.length,length);
  await c.game('quest_step',{...fields,key:site.step});
  assert.equal(requests.at(-1).body.contact_revision,contact.revision);
  await c.game('quest_step',{...fields,key:'return'});
  assert.equal(requests.length,length+(site===tree?2:1));
 }
 c.publish({...s,world:{...s.world,game:{...s.world.game,story:[]}}});
 assert.equal(c.contact,null);
});

test('NPC menu, approach and arrival never submit an order; only the selected branch authorizes the next cart',async t=>{
 const {c,requests,records,state}=serviceTab(t);
 const cart={npc:'57',quote:'quoted',price:'20',contact_revision:155};
 await c.game('buy',cart);
 assert.equal(records.size,0);
 const menu=await c.npc('open','shop');
 assert.equal(menu.near,false);
 await c.game('buy',cart);
 const order=await c.npc('choose','shop','buy');
 assert.deepEqual(requests[1].body,{action:'choose',target:'shop',branch:'buy',epoch:3,entry_generation:1,contact_revision:menu.revision});
 await c.game('buy',cart);
 c.publish(state(true,true));
 await c.game('buy',cart);
 c.publish(state(true));
 await c.game('sell',cart);
 assert.equal(requests.length,2);
 await c.game('buy',cart);
 assert.equal(requests.length,3);
 assert.equal(requests[2].body.contact_revision,order.revision);
 assert.equal(requests[2].body.quote,cart.quote);
 assert.equal(records.size,0);
 c.publish(state(false));
 c.publish(state(true));
 assert.equal(c.contact,null);
 await c.game('buy',cart);
 assert.equal(requests.length,3);
});

test('vault withdrawals need the clerk; ordinary pet changes never carry an NPC revision',async t=>{
 const {c,state,requests}=serviceTab(t);
 c.publish(state(true));
 await c.game('pet_team',{target:'core'});
 await c.game('pet_pocket',{target:'core'});
 await c.game('pet_vault',{target:'partner'});
 assert.equal(requests.length,0);
 await c.npc('open','storage');
 const clerk=await c.npc('choose','storage','storage');
 await c.game('pet_pocket',{target:'partner',contact_revision:99});
 assert.equal(requests.at(-1).body.contact_revision,undefined);
 await c.game('pet_team',{target:'core'});
 assert.equal(requests.at(-1).body.contact_revision,clerk.revision);
 await c.npc('close','storage');
 assert.equal(c.contact,null);
 assert.equal(requests.at(-1).body.contact_revision,clerk.revision);
});

test('cleaning a vault ticket requires a clerk revision while a bag ticket is independent',async t=>{
 const {c,state,requests}=serviceTab(t),s=state(true);
 s.world.game.economy.vault=[{id:'stored',kind:8178}];
 s.world.game.bag=[{id:'carried',kind:8178}];
 c.publish(s);
 await c.game('expire_item',{target:'stored',confirm:true,contact_revision:42});
 assert.equal(requests.length,0);
 await c.npc('open','storage');
 const clerk=await c.npc('choose','storage','storage');
 await c.game('expire_item',{target:'stored',confirm:true});
 assert.equal(requests.at(-1).body.contact_revision,clerk.revision);
 await c.game('expire_item',{target:'carried',confirm:true,contact_revision:42});
 assert.equal(requests.at(-1).body.target,'carried');
 assert.equal(requests.at(-1).body.contact_revision,undefined);
});

test('the inventory checks expiry, per-kind timers and medicine effects before presenting choices',()=>{
 const {validEconomy}=require('../../web/src/core/connection.js');
 const c={npc:'57',cell:[1,1],near:true,quote:'q',expires:1020,lines:[]};
 const ticket={id:'ticket',kind:8178,slot:4,qty:1,expires_at:1100};
 const medicine={stat:'mp',amount:5,delay_ms:105};
 const items={8178:{sell:'0',no_trade:true,limit:1},4374:{sell:'2',medicine,limit:999}};
 const e={bank:'0',effective:{},vault:[ticket],gear:{},items,shop:c,storage:c,now_ms:2100,medicine_ready:{4374:2122}};
 const read=patch=>validEconomy({economy:{...e,...patch}});
 assert.ok(read({}));
 for(const patch of [{now_ms:-1},{medicine_ready:[]},{medicine_ready:{4374:'2122'}},{medicine_ready:{8178:2111}},
     {items:{...items,4374:{medicine:{...medicine,stat:'aim'}}}},
     {items:{...items,4374:{medicine:{...medicine,delay_ms:-1}}}},
     {items:{...items,807:{dye_color:65536}}},{items:{...items,8115:{no_trade:1}}}])
  assert.equal(read(patch),false);
 for(const patch of [{expires_at:0},{expires_at:NaN},{expires_at:undefined},{kind:4374}])
  assert.equal(read({vault:[{...ticket,...patch}]}),false);
});

test('stale NPC replies, closes, session resets, expiry and map changes cannot restore a branch',async t=>{
 const {c,state}=serviceTab(t);
 c.publish(state(true));
 const original=c.request;
 let release;
 c.request=()=>new Promise(resolve=>{release=resolve});
 const firstOpen=c.npc('open','shop');
 c.request=original;
 const menu=await c.npc('open','storage');
 release({...menu,target:'shop',revision:77});
 await assert.rejects(firstOpen,{code:'STALE_NPC'});
 const n=await c.npc('choose','storage','storage');
 await assert.rejects(c.npc('close','storage','',menu.revision),{code:'STALE_NPC'});
 assert.equal(c.contact,n);
 const stale=state(true);
 stale.world.clock.server_tick=n.expires;
 c.publish(stale);
 assert.equal(c.contact,null);
 c.publish(state());
 await c.npc('open','shop');
 c.publish({...state(),entry_generation:2});
 assert.equal(c.contact,null);
 const late=c.npc('open','shop');
 c.stop();
 await assert.rejects(late,{code:'STALE_NPC'});
 assert.equal(c.contact,null);
});

test('an arrival frame ahead of the menu reply unlocks selection without replaying a purchase',async t=>{
 const {c,state,requests}=serviceTab(t);
 await c.npc('open','shop');
 const selected=c.npc('choose','shop','buy');
 c.publish(state(true));
 assert.equal((await selected).near,true);
 assert.equal(requests.length,2);
 await c.game('buy',{npc:'57',quote:'q',price:'20'});
 assert.equal(requests.at(-1).body.contact_revision,2);
});

test('unknown result keeps the original revision and queries only; a later menu cannot overwrite the receipt',async t=>{
 const {c,state,records}=serviceTab(t);
 c.publish(state(true));
 await c.npc('open','shop');
 const n=await c.npc('choose','shop','buy');
 const server=c.request,calls=[];
 c.request=async(path,body)=>{
  if(path==='npc')return server(path,body);
  calls.push([path,body]);
  if(path==='game')throw Error('lost response');
  throw {status:404};
 };
 await c.game('buy',{npc:'57',quote:'q',price:'20'});
 const [order]=[...records.values()].map(JSON.parse);
 assert.equal(order.contact_revision,n.revision);
 assert.equal(calls[1][0],'operations/'+order.request_id);
 await c.npc('close','shop');
 await c.npc('open','storage');
 const fresh=await c.npc('choose','storage','storage');
 await c.game('bank_in',{npc:'84',amount:1});
 assert.equal(calls.length,2);
 await c.retryGame();
 assert.deepEqual(calls[2],calls[0]);
 assert.equal(c.contact.revision,fresh.revision);
 assert.equal(records.size,1);
});

test('private pet protection and optional training milestones are typed before rendering',()=>{
 const {validPets}=require('../../web/src/core/connection.js');
 const pet={id:'main',kind:2,slot:0,place:'pocket',level:1,xp:0,hp:50,max_hp:50,mp:20,max_mp:20,bonus:0};
 const pair={main:'main',sub:'sub',allowed:false,cost:100,chance:40};
 const steps={main:2,sub:1,both:1},training={owner_required:3,rank:1,mp:5,next_mp:10,next_level:steps,next_rank:steps};
 const check=(p,t)=>validPets({game:{pets:{list:[{...pet,protected:p},{...pet,id:'sub',slot:1}],
  previews:[{...pair,training:t}],mix_skill:0,revive_cost:30}}});
 assert.ok(check(undefined,undefined));
 assert.ok(check(true,training));
 for(const invalid of [0,'true',null,{}])assert.ok(!check(invalid,training));
 for(const invalid of [null,{},{...training,next_rank:null},{...training,mp:-1},{...training,rank:8},
  {...training,next_level:{...steps,both:200}}])assert.ok(!check(false,invalid));
});

test('a passage is scoped to its actor, selected destination and latest approach',async t=>{
 const {c,state,requests}=serviceTab(t);
 const publish=near=>{
  const s=state(true);s.world.game.passage={target:'passage:229',near};c.publish(s);
 };
 const fields={target:'060',npc:'passage:229',price:'500',key:'ring',confirm:true,contact_revision:800};
 publish(true);
 await c.npc('open',fields.npc);
 const n=await c.npc('choose',fields.npc,'to:060');
 await c.game('travel',fields);
 await c.game('passage',{...fields,target:'014'});
 await c.game('passage',{...fields,npc:'passage:230'});
 assert.equal(requests.length,2);
 await c.game('passage',fields);
 assert.equal(requests.length,3);
 assert.equal(requests.at(-1).body.contact_revision,n.revision);
 publish(false);
 assert.equal(c.contact,null);
 await c.game('passage',fields);
 assert.equal(requests.length,3);
});
