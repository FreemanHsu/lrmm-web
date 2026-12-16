'use strict';
// Synthetic inputs only. Exercise production subscriptions and reducers, never a socket.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const N=require('../../web/navigation.js'),noop=()=>{};
const source=f=>fs.readFileSync(__dirname+'/../../web/'+f+'.js','utf8');
const page=source('world-player');
function portion(start,end){
 const a=page.indexOf(start),b=page.indexOf(end,a);
 assert.ok(a>=0&&b>a,'world-player boundary '+start);
 return page.slice(a,b);
}
const dispatcher=portion('function paintSessionStatus(epoch){','\nasync function hydrateLive(')+
 portion('async function hydrateLive(state,','\n}\n')+'\n}\n'+
 portion('function liveUpdate(u){','\nfunction ownerPetActors')+
 portion('function upsertRemote(e){','\nlive=new window.LiveConnection');
class Element{
 constructor(){this.children=[];this.dataset={};this.style={}}
 append(node){this.children.push(node)}
 contains(n){return this===n||this.children.some(x=>x.contains(n))}
 replaceChildren(){this.rebuilds=(this.rebuilds||0)+1;this.children=[]}
 addEventListener(){}
 setAttribute(k,v){this[k]=v}
}
class Stream{
 constructor(path){assert.equal(path,'/api/events')}
 close(){this.closed=true}
 push(e){this.onmessage({data:JSON.stringify(e)})}
}
function deferred(){
 let release;
 const promise=new Promise(done=>{release=done});
 return {release,promise};
}
const member=(id,map='023')=>({name:'Hero'+id,entity_id:id,map,level:20,hp:150,max_hp:180,leader:id===1});
function party(epoch,revision=1,away=false){
 return {epoch,entry_generation:epoch+10,revision,active:true,members:[member(1),member(2),member(3,away?'014':'023')],
  capabilities:{leave:true}};
}
const motion=n=>({slot:0,generation:0,motion_revision:n,cell:[6,6],target:[6+(n%2),6],budget:5,
 deadline:1300,received_ms:1000,server_tick:1000,delay_ms:0});
function state(id,epoch,last_event_id,away=false){
 const roster=party(epoch,1,away),player={...roster.members[id-1],gold:100};
 return {epoch,entry_generation:epoch+10,last_event_id,phase:'online',ready:true,mode:'standalone',
  metrics:[],latest:[motion(0)],map:player.map,party:roster,world:{player,map:player.map,clock:{server_tick:1000,
  received_ms:1000,source:'map_entry'},inventory:{pocket:{},equipment:{}},combat:{target:null},entities:{},
  pets:{},pet_roster_revision:1,entity_generation:0}};
}
function group(id,g){
 const actor=(kind,gen,name,resource)=>({key:kind+':'+id,id,kind,entry_generation:gen,name,resource,
  cell:[5+id%8,5+Math.floor(id/8)],direction:4,budget:5,status:0,received_ms:1000});
 return [{...actor(3,g,'Hero'+id,0),type:0,color:8,appearance:0,equipment_observed:{}},
  ...[0,1,2].map(k=>({...actor(k,g+1+k,'Pet'+id+'-'+k,99),owner_entry_generation:g}))];
}
function client(id){
 const nodes={},el=k=>nodes[k]??=new Element();
 const document={hidden:false,body:new Element(),createElement:()=>new Element(),getElementById:el,
  querySelector:()=>null,querySelectorAll:()=>[],addEventListener:noop};
 const canvas=Object.assign(new Element(),{ownerDocument:document,width:1280,height:720});
 const ctx={canvas,save:noop,restore:noop,arc:noop,beginPath:noop,fill:noop,fillText:noop,strokeText:noop,
  measureText:s=>({width:s.length*9})};
 const window={addEventListener:noop},remoteActors=new Map(),status=[],applied=[];
 const g={window,document,el,N,remoteActors,performance:{now:()=>1000},EventSource:Stream,
  GAME_CATALOG:{monsters:{}},GAMEPLAY_ASSETS:{},clearTimeout:noop,setTimeout:()=>{throw Error(status.at(-1))},structuredClone,
  nav:new N.Navigation(32,32,new Uint8Array(32*32)),worlds:{'023':{},'014':{}},data:{map:'023'},
  fireballTarget:null,petHealTarget:null,liveWorld:null,characterSelectionPhase:'offline',liveMode:true,travelGeneration:0,
  soundSettings:noop,cancelSkillPose:noop,applyMapCollision:noop,liveUI:noop,render:noop,
  selfHeal:{reset:noop},selfEvasion:{reset:noop},counter:null,petHeal:null,fireball:null,lowFireball:null,
  switchMap:async map=>{g.data.map=map}};
 const run=code=>vm.runInNewContext(code,g);
 for(const name of ['live-connection','avatar','effects','gameplay-ui','remote-presence','social-ui'])run(source(name));
 run(dispatcher);
 g.avatar=new window.AvatarRenderer({});g.effects=new window.EffectRenderer({});
 const live=g.live=new window.LiveConnection(g.hydrateLive,u=>{applied.push(u.motion_revision);g.liveUpdate(u)},
  s=>status.push(s),g.liveEvent);
 const view={live,get liveWorld(){return g.liveWorld},get sim(){return g.sim},remoteActors,data:g.data,camera:{x:0,y:-140}};
 const game=window.gameplay=Object.assign(Object.create(window.GameplayUI.prototype),{
  v:view,ctx,images:{},attacks:new Map(),hits:[],fighting:new Set(),paint:noop,note:noop,inventoryNote:noop
 });
 const scene=window.remotePresence=new window.RemotePresence(view,canvas);
 const social=window.socialUI=new window.SocialUI({document,getContext:()=>({epoch:live.epoch,
  generation:live.generation,ready:live.ready,phase:g.characterSelectionPhase,world:g.liveWorld})});
 let sequence=0;
 // A deferred read holds initialization open while SSE packets arrive.
 function start(epoch,away=false){
  const gate=deferred(),seen=deferred(),snapshot=state(id,epoch,sequence,away);
  live.get=path=>{assert.equal(path,'/api/state');seen.release();return gate.promise};
  live.refresh();
  const source=live.source,opened=source.onopen();
  return {source,waiting:seen.promise,finish:async()=>{gate.release(snapshot);await opened}};
 }
 function send(type,payload={},epoch=live.epoch){
  const e={id:++sequence,type,epoch,...payload};
  live.source.push(e);return e;
 }
 async function drain(){
  await live.queue;
  assert.ok(live.ready,status.at(-1));assert.equal(live.lastId,sequence);
 }
 function draw(){
  for(const e of Object.values(g.liveWorld.entities))assert.ok(scene.drawEntity(ctx,e));
  const labels=scene.labels.slice();
  scene.foreground(ctx);assert.equal(scene.labels.length,0);
  return labels;
 }
 function count(n){
  assert.equal(Object.keys(g.liveWorld.entities).length,4*n);
  assert.equal(remoteActors.size,4*n);
  const labels=draw();
  assert.equal(scene.heroes.size,n);
  assert.equal(labels.filter(l=>l.color==='#ffe3a1').length,n*3);
  for(const label of labels.filter(l=>l.color==='#ffe3a1')){
   const match=/^Pet(\d+)-[012] · Hero(\d+)/.exec(label.name);
   assert.ok(match&&match[1]===match[2],label.name);
  }
  return labels.filter(l=>l.color==='#8affb2').length;
 }
 return {id,el,g,live,game,scene,social,applied,start,send,drain,draw,count};
}
const enter=(c,rows,epoch)=>{for(const entity of rows)c.send('entity',{entity},epoch)};
const remove=(c,rows)=>{for(const {key,entry_generation} of rows)c.send('entity_removed',{key,entry_generation})};

async function threeViews(){
 const clients=[1,2,3].map(client),rows=[1,2,3].map(id=>group(id,4*id));
 for(const c of clients){
  const gate=c.start(1);await gate.waiting;
  for(const r of rows)if(r[0].id!==c.id)enter(c,r,1);
  assert.equal(c.g.liveWorld,null);
  await gate.finish();await c.drain();
  assert.equal(c.count(2),2);
  assert.equal(c.social.party.members.length,3);
 }
 const [a,b,traveller]=clients;
 async function cross(epoch,away){
  const c=traveller;
  c.send('phase',{phase:'transitioning'},epoch);
  await c.live.queue;
  assert.equal(c.live.ready,false);assert.equal(c.social.party,null);
  assert.equal(c.scene.heroes.size,0);assert.equal(c.g.remoteActors.size,0);
  c.send('snapshot',{state:state(c.id,epoch,c.live.lastId,away)},epoch);
  if(!away)for(const row of rows.slice(0,2))enter(c,row,epoch);
  await c.drain();
  assert.equal(c.g.liveWorld.map,away?'014':'023');
  assert.equal(c.count(away?0:2),away?0:2);
 }
 // Same map but out of sight, then on different maps. The roster outlives visibility.
 remove(a,rows[2]);await a.drain();
 assert.equal(a.count(1),1);assert.equal(a.social.party.members[2].map,'023');
 assert.equal(b.count(2),2);
 await cross(2,true);
 remove(b,rows[2]);
 for(const c of [a,b]){
  const changed=party(1,2,true);
  Object.assign(changed.members[2],{hp:89,level:21});
  c.send('party_state',{party:changed});
  c.send('party_state',{party:party(1,1)});
  c.send('party_state',{party:{...party(1,3),entry_generation:10}});
  await c.drain();assert.equal(c.count(1),1);
  assert.equal(c.social.party.revision,2);
  const row=c.el('social-party').children[2];
  assert.match(row.children[0].textContent,/Hero3  Lv.21$/);
  assert.equal(row.children[1].textContent,'地图 014  生命 89/180');
 }
 traveller.send('vitals',{actor_kind:3,index:10,value:89,entity_id:null});
 traveller.send('party_state',{party:party(1,20)},1);
 await traveller.drain();
 assert.equal(traveller.el('social-party').children[2].children[1].textContent,'地图 014  生命 89/180');
 assert.equal(traveller.social.party.members[2].hp,150);
 await cross(3,false);
 const fresh=group(3,20);
 for(const c of [a,b]){
  enter(c,fresh);
  c.send('party_state',{party:party(1,3)});
  remove(c,rows[2]);enter(c,rows[2]); // Delayed previous occupants of the same keys.
  c.send('equipment_delta',{actor:3,key:'3:3',entry_generation:12,scope:'remote',slot:1,item:{slot:1,item:13}});
  c.send('entity_state',{key:'3:3',entry_generation:12,status:1});
  await c.drain();
  assert.equal(c.count(2),2);
  const hero=c.g.liveWorld.entities['3:3'];
  assert.equal(hero.entry_generation,20);assert.equal(hero.status,0);
  assert.equal(hero.equipment_observed[1],undefined);
 }
 // One stream loses its source while a packet waits behind a slow handler.
 const old=a.live.source,barrier=deferred();
 a.live.enqueue(()=>barrier.promise,a.live.generation);
 a.send('party_state',{party:party(1,30)});
 a.send('update',motion(1));
 old.onerror();assert.equal(a.social.party,null);assert.equal(a.scene.heroes.size,0);
 barrier.release();await a.live.queue;
 assert.equal(a.applied.length,0);assert.equal(a.live.ready,false);
 const slow=a.start(2);await slow.waiting;
 enter(a,rows[1],2);
 const current=a.start(3);await current.waiting;
 enter(a,rows[1],3);enter(a,rows[2],3);
 await current.finish();await a.drain();
 await slow.finish();
 for(const stale of [old,slow.source]){
  assert.ok(stale.closed);
  stale.push({id:99999,type:'party_state',epoch:3,party:party(3,99)});
 }
 await a.drain();assert.equal(a.live.epoch,3);assert.equal(a.social.party.revision,1);
 assert.equal(a.count(2),2);
 for(const c of clients){
  c.send('phase',{phase:'transitioning'});await c.live.queue;
  c.live.close();assert.equal(c.live.source,null);assert.equal(c.live.motion.size,0);
  assert.equal(c.g.remoteActors.size,0);assert.equal(c.social.party,null);
 }
}

async function crowd(){
 const c=client(1),{live,scene,g,applied}=c;
 const groups=Array.from({length:64},(_,i)=>group(i+2,4*i+1)),actors=groups.flat();
 const loading=c.start(1);await loading.waiting;
 enter(c,actors,1);
 for(let n=1;n<=512;n++)c.send('update',motion(n),1);
 assert.equal(applied.length,0);
 await loading.finish();await c.drain();
 assert.equal(c.count(64),2);
 assert.equal(live.lastId,768);
 const first=g.remoteActors.get('3:2').player,attachment=scene.heroes.get('3:2');
 const panel=c.el('social-party'),before=panel.rebuilds;
 const blocked=deferred();
 live.enqueue(()=>blocked.promise,live.generation);
 for(let round=1;round<=8;round++){
  enter(c,actors.map(e=>({...e,target:[e.cell[0]+1+(round%2),e.cell[1]],deadline:1300+round})));
  for(let i=1;i<=64;i++)c.send('update',motion(512+64*(round-1)+i));
 }
 // A duplicate envelope and a new envelope with an older movement revision.
 live.source.push({type:'update',epoch:1,id:3328,...motion(1025)});
 c.send('update',motion(1023));
 c.send('update',motion(1025),0);
 assert.equal(applied.length,512);assert.equal(live.lastId,768);
 blocked.release();await c.drain();
 const rebuilds=panel.rebuilds-before;
 assert.equal(live.lastId,3330);
 assert.deepEqual(applied,Array.from({length:1024},(_,i)=>i+1));
 assert.equal(g.sim.player.motionRevision,1024);
 assert.equal(live.received.length,200);assert.equal(live.received[0].motion_revision,825);
 assert.equal(c.count(64),2);assert.equal(g.remoteActors.get('3:2').player,first);
 assert.equal(scene.heroes.get('3:2'),attachment);
 for(const e of actors){
  const next=g.liveWorld.entities[e.key];
  assert.equal(g.remoteActors.get(e.key).player.target.x,e.cell[0]+1);
  assert.equal(next.deadline,1308);assert.deepEqual([...next.target],[e.cell[0]+1,e.cell[1]]);
 }
 for(const [hero,pet] of groups)c.send('skill_broadcast',{entry_generation:11,source:hero.key,source_kind:3,
  source_id:hero.id,source_entry_generation:hero.entry_generation,target:pet.key,target_kind:0,
  target_id:pet.id,target_entry_generation:pet.entry_generation,skill:6,level:1});
 await c.drain();assert.equal(scene.casts.size,64);assert.equal(c.game.log.length,8);
 assert.equal(c.draw().filter(label=>label.color==='#fff1a5').length,64);
 remove(c,actors);await c.drain();assert.equal(c.count(0),0);
 assert.equal(scene.casts.size,0);assert.equal(scene.highWater,256);
 assert.equal(c.social.party.members.length,3);
 enter(c,actors);await c.drain();assert.equal(c.count(0),0);
 const fresh=actors.map(e=>({...e,entry_generation:e.entry_generation+256,
  ...(e.kind===3?{}:{owner_entry_generation:e.owner_entry_generation+256})}));
 enter(c,fresh);await c.drain();assert.equal(c.count(64),2);
 assert.notEqual(scene.heroes.get('3:2'),attachment);
 assert.notEqual(g.remoteActors.get('3:2').player,first);
 c.send('phase',{phase:'transitioning'},2);await live.queue;
 assert.equal(g.remoteActors.size,0);assert.equal(scene.heroes.size,0);assert.equal(scene.highWater,0);
 assert.equal(c.game.log.length,0);assert.equal(scene.menu.hidden,true);
 c.send('snapshot',{state:state(1,2,live.lastId)},2);await c.drain();
 assert.equal(live.received.length,0);assert.equal(c.count(0),0);
 assert.equal(live.lastId,4164);
 const source=live.source;live.close();
 assert.ok(source.closed);assert.equal(live.motion.size,0);assert.equal(live.pending.size,0);
 console.log('Party subtree replacements during 2048 entity and 512 owner updates:',rebuilds);
 assert.equal(rebuilds,0,'unrelated movement must not replace the party subtree');
 console.log('Synthetic crowd passed: 3 views, then 64 remote players + 192 pets, 4165 messages, 1024 ordered updates.');
}
threeViews().then(crowd).catch(error=>{console.error(error);process.exitCode=1});
