'use strict';
// Synthetic NPC menus and deferred HTTP responses. No transport or browser.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/fare-ui.js','utf8');
const copy=x=>JSON.parse(JSON.stringify(x));
const ring=()=>({slot:7,item:170,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
function state(gold=738){
 const options=['贝赫鲁','黑尔斯波','米格瑞塔','马吉利塔','罗林克斯平原','鲁狄斯'].map((name,i)=>({id:2+i,text:'传送至 '+name,text_encoding_valid:true}));
 const text='fixture：@    您好,欢迎您来到<<猎人mm单机版>>@@    我是传送师，可以让您传送到想去的地方，但您必须携带传送戒指，而且每次传送需要收取500GP的费用。';
 const dialog={npc:32,resource:281,request_id:'menu-1',revision:9,text,text_encoding_valid:true,options,
  items:[{id:0,text,text_encoding_valid:true},...copy(options)]};
 return {ready:true,epoch:4,entry_generation:2,last_event_id:80,npc_session:{dialog,pending:null,uncertain:false},
  fare_candidate:{epoch:4,entry_generation:2,npc_key:'5:32',resource:281,revision:9,choice:5,gold,ring_slot:7,ring:ring(),price:500,destination:'057',layer:253},
  fare_operation:null,world:{map:'111',pets_snapshot_complete:true,skills_snapshot_complete:true,player:{entity_id:11,type:0,name:'fixture',gold,hp:10},inventory:{pocket:{7:ring()},equipment:{}},
   combat:{target:null},entities:{'5:32':{key:'5:32',kind:5,id:32,resource:281,entry_generation:51,cell:[133,89]}}}};
}
function op(status='pending',patch={}){
 const ok=status==='confirmed';
 return {request_id:'ticket-1',epoch:4,status,before_gold:738,after_gold:ok?238:null,landed:ok,charged:ok,ring_unchanged:ok,...patch};
}
function setup(s=state()){
 let seq=80,i=0,repaints=0;
 const calls=[],nodes={},window={crypto:{randomUUID:()=>'ticket-'+(++i)}};
 vm.runInNewContext(source,{window});
 for(const name of ['panel','details','confirm','cancel','status'])nodes['fare-'+name]={textContent:'',set innerHTML(_){throw Error('unsafe DOM')}};
 const live={epoch:4,entryGeneration:2,generation:8,ready:true,pending:new Set(),
  motion:new Map([[0,{motion_revision:3,cell:[130,90],target:[130,90],position_valid:true}]]),
  post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}))};
 const view={live,liveWorld:s.world,$:id=>nodes[id],fareGate:()=>'',render(){repaints++}};
 const ui=new window.FareUI(view),node=k=>nodes['fare-'+k];
 const emit=(type,props={})=>ui.event({epoch:live.epoch,id:++seq,type,...props});
 const receive=(o,patch={})=>emit('fare_state',{fare_candidate:null,fare_operation:o,...patch});
 ui.sync(s);
 return {ui,live,calls,view,window,s,node,emit,receive,preview:()=>ui.preview(s.npc_session.dialog),confirm:()=>node('confirm').onclick(),
  get renders(){return repaints},get status(){return node('status').textContent}};
}
function landed(x,operation){
 const s=state(238);
 s.epoch=5;s.entry_generation=3;s.last_event_id=120;s.world.map='057';s.world.entities={};
 s.npc_session.dialog=null;s.fare_candidate=null;s.fare_operation=operation;
 Object.assign(x.live,{epoch:5,entryGeneration:3});x.view.liveWorld=s.world;x.ui.sync(s);return s;
}
const tests=[];
const test=(name,run)=>tests.push([name,run]);
function city(resource){
 const s=state(1250),d=s.npc_session.dialog,forward=resource===229;
 const names=['贝赫鲁','黑尔斯波','米格瑞塔',forward?'鲁狄斯':'马吉利塔','PK场',forward?'伊斯拉布湿地':'罗林克斯平原'];
 s.world.map=forward?'057':'067';
 Object.assign(s.world.entities['5:32'],{resource,cell:forward?[162,96]:[93,169]});
 Object.assign(s.fare_candidate,{resource,destination:forward?'067':'057',speaker_generation:51,menu_id:d.request_id});
 d.resource=resource;
 names.forEach((name,i)=>d.options[i].text=d.items[i+1].text='传送至 '+name);
 return s;
}
function cityOffers(){
 const s=city(229);
 s.fare_alternatives=['060','063','059'].map((destination,i)=>({...copy(s.fare_candidate),destination,choice:i+2}));
 return s;
}
test('the selected city alone can release a pending charge, even on the same menu',async()=>{
 for(const [i,name] of ['贝赫鲁','黑尔斯波','米格瑞塔'].entries()){
  const s=cityOffers(),x=setup(s),d=s.npc_session.dialog;
  assert(!x.ui.preview(d,6));assert(!x.ui.preview(d,7));
  assert(x.ui.preview(d,5));assert(x.ui.cancel());
  assert(x.ui.preview(d,i+2));assert(!x.ui.preview(d,5));
  assert.equal(x.node('confirm').textContent,'支付 500 GP 并前往'+name);
  const p=x.confirm();await x.confirm();
  assert.equal(x.calls.length,1);
  assert.deepEqual(x.calls[0].body.expected,s.fare_alternatives[i]);
  const old=op('confirmed',{resource:229,before_gold:1250,after_gold:750});
  x.receive(old);assert(x.ui.busy);
  x.calls[0].resolve({...old,choice:(i+1)%3+2});await p;assert(x.ui.busy);
  x.receive({...old,choice:i+2});assert(!x.ui.busy);
  assert(x.status.includes('确认抵达'+name));
  x.receive(old);assert(x.status.includes('确认抵达'+name));
 }
});
test('show current travel constraints separately from an old receipt, never infer a new quote',()=>{
 for(const reason of ['funds','ring','extra','expired','unknown']){
  const s=cityOffers();delete s.fare_alternatives;s.fare_candidate=null;
  s.fare_operation=op('confirmed',{epoch:2,resource:233});
  const pocket=s.world.inventory.pocket;
  if(reason==='funds')s.world.player.gold=499;
  if(reason==='ring')delete pocket[7];
  if(reason==='extra')pocket[8]={...ring(),slot:8};
  if(reason==='expired')pocket[7].duration=1;
  const x=setup(s);
  assert(!x.preview());assert.match(x.status,/当时余额 238 GP/);
  assert.match(x.status,reason==='funds'?/当前余额 499 GP.*不足/:reason==='unknown'?/未取得本次报价/:/普通传送戒指/);
  assert.equal(x.calls.length,0);
 }
});
test('city fare warns when the selected trip leaves less than a return fare',()=>{
 for(const gold of [500,999,1000]){
  const s=cityOffers();s.world.player.gold=gold;
  for(const q of [...s.fare_alternatives,s.fare_candidate])q.gold=gold;
  const x=setup(s);assert(x.ui.preview(s.npc_session.dialog,3));
  assert.equal(x.node('details').textContent.includes('余款不足'),gold<1000);
  assert(!x.node('confirm').disabled);assert(x.ui.cancel());assert.equal(x.calls.length,0);
 }
});
test('foreign, malformed or withdrawn alternative quotes revoke the draft',async()=>{
 for(const change of [a=>a.pop(),a=>a.reverse(),a=>a[0].choice=6,a=>a[1].destination='070',
   a=>a[1].menu_id='old',a=>a[2].gold--,a=>a[2].ring.count++,a=>a[1].speaker_generation++,
   a=>a[0]=copy(a[1]),a=>a[1].resource=233,a=>delete a[1]]){
  const s=cityOffers(),x=setup(s),d=s.npc_session.dialog;
  assert(x.ui.preview(d,2));change(s.fare_alternatives);
  x.receive(null,s);assert(!x.ui.canPreview(d,2));assert(!x.ui.draft);
  assert(!await x.confirm());assert.equal(x.calls.length,0);
 }
 const s=cityOffers(),x=setup(s),d=s.npc_session.dialog;
 assert(x.ui.preview(d,4));x.receive(null,{fare_candidate:s.fare_candidate});
 assert(!x.ui.draft);assert(x.ui.canPreview(d,5));assert(!x.ui.canPreview(d,4));
});
test('town fares bind one direction to the visible speaker, page and receipt',async()=>{
 for(const resource of [229,233]){
  const s=city(resource),x=setup(s),name=resource===229?'鲁狄斯':'马吉利塔';
  assert(x.preview());assert.equal(x.node('confirm').textContent,'支付 500 GP 并前往'+name);
  assert(x.node('details').textContent.includes('→ '+name));
  x.ui.cancel();assert.equal(x.calls.length,0);assert(x.preview());
  const promise=x.confirm();await x.confirm();assert.equal(x.calls.length,1);
  assert.deepEqual(x.calls[0].body.expected,s.fare_candidate);
  const result=op('confirmed',{resource,before_gold:1250,after_gold:750});
  x.receive({...result,resource:resource===229?233:229});assert(x.ui.busy);
  x.calls[0].resolve({...result,resource:undefined});await promise;assert(x.ui.busy);
  const landing=state(750);landing.world.map=s.fare_candidate.destination;landing.world.entities={};
  Object.assign(landing,{epoch:5,entry_generation:3,npc_session:{dialog:null},fare_candidate:null,fare_operation:result});
  Object.assign(x.live,{epoch:5,entryGeneration:3});x.view.liveWorld=landing.world;x.ui.sync(landing);
  assert(!x.ui.busy);assert(x.status.includes('确认抵达'+name));assert.equal(x.calls.length,1);
 }
});
test('same menu number does not authorize PK, a different town, a stale page or a new generation',()=>{
 for(const resource of [229,233])for(const mutate of [
  s=>s.fare_candidate.speaker_generation++,s=>delete s.fare_candidate.menu_id,s=>s.fare_candidate.menu_id='old',
  s=>s.fare_candidate.choice=6,s=>s.world.player.name='next',s=>s.world.map='111',
  s=>s.world.entities['5:32'].cell.reverse(),s=>s.fare_candidate.destination='070',
  s=>s.npc_session.dialog.options[4].text=s.npc_session.dialog.items[5].text='传送至 马吉利塔',
  s=>s.npc_session.dialog.resource=281,s=>s.fare_candidate=city(resource===229?233:229).fare_candidate
 ]){
  const s=city(resource);mutate(s);const x=setup(s);
  assert(!x.preview(),String(mutate));assert.equal(x.calls.length,0);
 }
});
test('the active player page loads the fee controls before world-player, not just in a commented template',()=>{
 const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8').replace(/<!--[\s\S]*?-->/g,'');
 const scripts=Array.from(html.matchAll(/<script\b[^>]*\bsrc=["']([^"']+)["']/g),m=>m[1]);
 assert.equal(scripts.filter(s=>s==='fare-ui.js').length,1);
 assert(scripts.indexOf('fare-ui.js')<scripts.indexOf('world-player.js'));
 const panel=html.slice(html.indexOf('id="npc-panel"'),html.indexOf('id="live-travel"'));
 for(const name of ['panel','details','confirm','cancel','status'])assert(panel.includes('id="fare-'+name+'"'));
 assert.match(panel,/id="npc-close"[^>]*>[^<]*<\/button><\/div>\s*<section id="fare-panel"/);
});
test('local preview, price, ring, cancellation and exact balance boundary',async()=>{
 const s=state(500),before=copy(s),x=setup(s);
 assert(x.ui.canPreview(copy(s.npc_session.dialog)));assert(x.preview());assert(x.ui.busy);
 assert(!x.node('panel').hidden&&!x.node('confirm').disabled&&x.renders>0);
 assert.match(x.node('details').textContent,/布迈.*马吉利塔.*500 GP.*500 → 0 GP.*槽 7.*170.*不消耗/);
 assert(!x.preview());x.node('cancel').onclick();assert(!x.ui.busy);assert(x.node('confirm').disabled);
 await x.confirm();assert.equal(x.calls.length,0);assert.deepEqual(x.s,before);assert(x.preview());
});
test('only the single encoded menu choice and the exact gateway candidate authorize a preview',()=>{
 const edits=[s=>delete s.fare_candidate,s=>s.fare_candidate.extra=1,s=>s.world.map='057',s=>s.world.player.gold++,
  s=>s.world.entities['5:32'].cell[0]++,s=>s.world.entities['5:32'].resource=229,s=>s.world.entities['5:32'].entry_generation=0,
  s=>s.npc_session.pending={},s=>s.npc_session.uncertain=true,s=>s.npc_session.dialog.text_encoding_valid=false,
  s=>s.npc_session.dialog.options.push(copy(s.npc_session.dialog.options[3])),s=>s.npc_session.dialog.options[3].text='传送至 贝赫鲁',
  s=>s.npc_session.dialog.options[3].id=8,s=>s.npc_session.dialog.options[3].text_encoding_valid=false,
  s=>delete s.world.inventory.pocket[7],s=>s.world.inventory.pocket[7].count=2,
  s=>s.world.inventory.pocket[8]={...ring(),slot:8},s=>s.ready=false,s=>s.world.pets_snapshot_complete=false,
  s=>s.world.skills_snapshot_complete=false,s=>s.npc_session.dialog.items[4].id=9,s=>s.world.player.hp=0,
  ...Object.entries({epoch:3,entry_generation:1,npc_key:'5:032',resource:229,revision:8,choice:2,gold:'738',ring_slot:8,price:0,destination:'059',layer:254}).map(([k,v])=>s=>s.fare_candidate[k]=v),
  ...Object.keys(ring()).concat('extra').map(k=>s=>{s.fare_candidate.ring[k]=s.world.inventory.pocket[7][k]=(ring()[k]??0)+1})];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert(!x.preview(),String(edit));assert.equal(x.calls.length,0)}
 assert(!setup(state(499)).preview());
 const x=setup();for(const gate of [null,true,false,undefined,'请先停战']){x.view.fareGate=()=>gate;assert(!x.preview())}
});
test('candidate, dialog, stream, player, actor and position must survive confirmation',async()=>{
 for(const change of [x=>x.s.world.player.gold--,x=>x.s.world.inventory.pocket[7].count++,x=>x.s.world.player.name='other',
   x=>x.s.world.entities['5:32']=copy(x.s.world.entities['5:32']),x=>x.s.world.entities['5:32'].entry_generation++,
   x=>x.live.entryGeneration++,x=>x.live.generation++,x=>x.live.epoch++,x=>x.live.ready=false,
   x=>x.live.motion.get(0).motion_revision++,x=>x.view.liveWorld=copy(x.s.world),x=>x.s.npc_session.dialog.revision++,
   x=>x.s.npc_session.dialog.request_id='new',x=>x.emit('npc_session',{state:{dialog:null}}),
   x=>x.receive(null),x=>x.emit('phase',{phase:'transitioning'}),x=>x.ui.clear(),x=>x.view.fareGate=()=>null,
   x=>x.live.pending.add(1),x=>x.s.world.combat.target='4:2']){
  const x=setup();assert(x.preview());change(x);await x.confirm();assert.equal(x.calls.length,0,String(change));assert(x.node('confirm').disabled);
 }
 const x=setup();assert(x.preview());x.s.world.player.gold++;x.emit('gold');x.s.world.player.gold--;
 await x.confirm();assert.equal(x.calls.length,0,'observed change and restoration cannot resurrect a draft');
});
test('hydrate before ready, menu arrives by SSE, stale events do not replace a current offer',()=>{
 const x=setup(),s=copy(x.s);
 x.live.ready=false;x.ui.sync(x.s);assert(!x.preview());x.live.ready=true;assert(x.preview());x.ui.cancel();
 x.ui.sync({...x.s,fare_candidate:null,npc_session:{dialog:null}});assert(!x.preview());
 x.emit('npc_session',{state:s.npc_session});assert(!x.preview());
 x.receive(null,{fare_candidate:s.fare_candidate});assert(x.preview());
 x.receive(null,{id:81});x.receive(null,{epoch:3});x.receive(null,{stream:7});x.ui.sync({...x.s,last_event_id:81});
 assert(x.ui.draft);x.receive(null);assert(!x.ui.draft);
});
test('a repeated candidate cannot retarget a replacement NPC, nor can a stale entry replace a current draft',async()=>{
 const x=setup();assert(x.preview());x.ui.sync({...x.s,entry_generation:1});assert(x.ui.draft);
 x.s.world.entities['5:32']=copy(x.s.world.entities['5:32']);x.receive(null,{fare_candidate:x.s.fare_candidate});
 await x.confirm();assert(!x.ui.draft);assert.equal(x.calls.length,0);
 const y=setup();assert(y.preview());y.window.crypto=null;await y.confirm();assert.equal(y.calls.length,0);
});
test('production LiveConnection and NPC buttons dispatch only branch 5 to a local preview',async()=>{
 const x=setup(),w=x.window,nodes=new Map();
 class Element{
  constructor(){this.dataset={};this.style={};this.children=[];this.textContent=''}
  replaceChildren(...rows){this.children=rows}
  set innerHTML(_){throw Error('unsafe HTML')}
 }
 const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)},createElement:()=>new Element()};
 for(const file of ['live-connection','npc-ui'])vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),
  {window:w,document,Option:Element});
 const npc=w.npcUI=new w.NpcUI(x.view);w.fareUI=x.ui;x.view.render=()=>npc.paint();x.view.fareGate=()=>npc.busy?'busy':'';
 const initial={...x.s,fare_candidate:null,npc_session:{dialog:null},npc_capabilities:{281:{open:true,choices:[]}}};
 npc.sync(initial);x.ui.sync(initial);
 const transport=new w.LiveConnection(null,null,null,e=>{npc.event(e);x.ui.event(e)});
 Object.assign(transport,{ready:true,epoch:4,generation:8,entryGeneration:2});
 const send=e=>transport.event({epoch:4,...e});
 await send({type:'npc_session',id:81,state:x.s.npc_session});
 const list=nodes.get('npc-options');assert(list.children.every(b=>b.disabled));
 await send({type:'fare_state',id:82,fare_candidate:x.s.fare_candidate,fare_operation:null});
 assert.deepEqual(Array.from(list.children).filter(b=>!b.disabled).map(b=>b.dataset.choice),[5]);
 const button=list.children[3];button.onclick({detail:2});assert(!x.ui.busy);
 button.onclick({detail:1});assert(x.ui.draft&&button.disabled);assert.equal(x.calls.length,0);
 x.ui.cancel();assert(!button.disabled);button.onclick({detail:1});const done=x.confirm();
 assert.equal(x.calls.length,1);assert.equal(x.calls[0].path,'/api/npc/fare');
 await send({type:'npc_session',id:83,state:{dialog:null}});button.onclick({detail:1});assert.equal(x.calls.length,1);
 await send({type:'fare_state',id:84,fare_candidate:null,fare_operation:op('transitioning')});
 x.calls[0].resolve(op());await done;assert.equal(x.ui.operation.status,'transitioning');assert(x.ui.busy);
});
test('one click reserves exactly one isolated candidate; no optimistic mutation or late HTTP downgrade',async()=>{
 const x=setup(),before=copy(x.s);assert(x.preview());const done=x.confirm();await x.confirm();x.ui.cancel();
 assert(x.ui.busy);assert.equal(x.calls.length,1);assert.deepEqual(x.s,before);
 const r=x.calls[0];assert.equal(r.path,'/api/npc/fare');assert.deepEqual(r.body,{request_id:'ticket-1',epoch:4,expected:before.fare_candidate});
 x.receive(op());x.receive(op('transitioning'));x.emit('phase',{phase:'transitioning'});assert(x.ui.busy);
 landed(x,op('confirmed'));assert(!x.ui.busy);assert.match(x.status,/确认抵达.*500 GP.*238 GP.*未消耗/);
 r.reject(Error('late'));await done;assert(!x.ui.busy);assert.equal(x.calls.length,1);
 x.receive(op(),{id:121});assert(!x.ui.busy);
});
test('ambiguous post, missing receipt or partial entry stays frozen over refresh and logout',async()=>{
 for(const response of [null,op('pending'),op('unconfirmed'),op('conflict'),op('confirmed',{request_id:'wrong'}),op('confirmed',{epoch:3}),
  op('confirmed',{after_gold:237}),op('confirmed',{before_gold:739,after_gold:239}),op('confirmed',{charged:false}),
  op('confirmed',{ring_unchanged:false}),op('confirmed',{landed:false}),op('confirmed',{landed:1}),op('confirmed',{extra:1})]){
  const x=setup();x.preview();const done=x.confirm();
  if(response)x.calls[0].resolve(response);else x.calls[0].reject(Error('timeout'));
  await done;assert(x.ui.busy);x.ui.clear();x.ui.sync(x.s);x.ui.cancel();await x.confirm();
  assert(!x.preview());landed(x,null);assert(x.ui.busy);assert.match(x.status,/冻结.*不会自动重试/);assert.equal(x.calls.length,1);
 }
});
test('stale and foreign receipts cannot clear a pending request; exact reply can cross epochs',async()=>{
 const x=setup();x.preview();const done=x.confirm();x.calls[0].resolve(op());await done;
 x.receive(op('confirmed',{request_id:'other'}));x.receive(op('confirmed',{epoch:3}));assert(x.ui.busy);
 landed(x,op('transitioning'));x.receive(op('confirmed'),{epoch:4,id:121});assert(x.ui.busy);
 x.receive(op('confirmed'),{id:122});assert(!x.ui.busy);assert.equal(x.calls.length,1);
 const restored=setup({...state(),fare_candidate:null,fare_operation:op('unconfirmed')});
 assert(restored.ui.busy);restored.ui.clear();assert(restored.ui.busy);
});
test('old HTTP alone cannot release a new stream, and a completed receipt is removed on logout',async()=>{
 const x=setup();x.preview();const done=x.confirm();x.ui.clear();x.live.generation++;x.ui.sync(x.s);
 x.calls[0].resolve(op('confirmed'));await done;assert(x.ui.busy);
 landed(x,op('confirmed'));assert(!x.ui.busy);x.ui.clear();assert(x.node('panel').hidden);assert.equal(x.status,'');
});
test('only the current ready snapshot restores confirmed history after a disconnect',async()=>{
 const s=cityOffers(),x=setup(s);
 s.fare_operation=op('confirmed',{request_id:'earlier',resource:229,choice:3,epoch:2});
 s.fare_candidate=null;delete s.fare_alternatives;s.world.player.gold=499;
 x.ui.sync(s);
 assert.match(x.status,/当前余额 499 GP.*黑尔斯波.*当时余额 238 GP/);
 x.emit('phase',{phase:'reconnecting'});
 assert.equal(x.status,'');
 x.receive(s.fare_operation);
 assert.equal(x.status,'','late event cannot restore a previous balance');
 x.ui.sync({...s,ready:false});assert(!x.status.includes('当时余额'));
 x.ui.sync({...s,last_event_id:84,stream:7});assert(!x.status.includes('当时余额'));
 x.ui.sync({...s,last_event_id:85,stream:8});
 assert.match(x.status,/当前余额 499 GP.*黑尔斯波.*当时余额 238 GP/);
 x.ui.clear();x.live.generation++;
 x.ui.sync({...s,fare_operation:null});assert(!x.status.includes('当时余额'));
 x.ui.sync(s);assert.match(x.status,/黑尔斯波.*当时余额 238 GP/);
 assert(!x.preview());assert(!await x.confirm());assert.equal(x.calls.length,0);
});
test('recovered history cannot release a newer charge or roll a terminal receipt backwards',async()=>{
 const s=cityOffers(),old=op('confirmed',{request_id:'earlier',epoch:2,resource:233});
 s.fare_operation=old;
 const x=setup(s);x.ui.clear();x.ui.sync(s);
 assert(x.ui.preview(s.npc_session.dialog,2));const p=x.confirm();
 x.ui.clear();x.ui.sync(s);
 x.calls[0].reject(Error('disconnected'));await p;
 assert(x.ui.busy);assert.match(x.status,/冻结/);
 const current=op('confirmed',{resource:229,choice:2,before_gold:1250,after_gold:750});
 x.ui.sync({...s,fare_candidate:null,fare_operation:current});
 assert(!x.ui.busy);assert.match(x.status,/贝赫鲁.*750 GP/);
 x.ui.sync(s);assert.equal(x.ui.operation.request_id,current.request_id);
 assert.equal(x.calls.length,1);
});
test('historical confirmed payment from an earlier gateway instance grants no new action on its own',()=>{
 const s=state();s.fare_operation=op('confirmed',{epoch:21});s.fare_candidate=null;const x=setup(s);
 assert(!x.ui.busy);assert(!x.preview());assert.match(x.status,/上次收费旅行记录.*当时余额/);
});
test('explicit refusal or cancellation ends a request without reusing its old menu',async()=>{
 for(const status of ['rejected','cancelled']){
  const x=setup();x.preview();const done=x.confirm();x.calls[0].resolve(op(status));await done;
  assert(!x.ui.busy);assert.match(x.status,/拒绝或取消/);x.ui.sync(x.s);assert(!x.preview());assert.equal(x.calls.length,1);
 }
 const x=setup();x.preview();const done=x.confirm();x.calls[0].resolve(op('rejected',{charged:true}));await done;assert(x.ui.busy);
});
(async()=>{
 for(const [name,run] of tests){await run();console.log('ok',name)}
 console.log('Fare UI:',tests.length,'offline groups passed');
})().catch(error=>{console.error(error);process.exitCode=1});
