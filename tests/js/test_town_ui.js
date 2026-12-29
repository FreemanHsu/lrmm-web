'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakeConnection,validEconomy}=require('../../web/src/core/connection.js');
const talk=(revision,target='merchant:90',branch='buy',near=true)=>({revision,target,branch,near,expires:120100});
function tab(t){
 const old=global.sessionStorage,posts=[];
 global.sessionStorage={getItem:()=>null,setItem(){},removeItem(){}};
 t.after(()=>{global.sessionStorage=old});
 const net=new RemakeConnection({show(){},lock(){}});
 net.connected=true;
 const publish=(contact,contact_seq=contact.revision)=>{
  net.publish({epoch:1,version:8,entry_generation:1,phase:'online',ready:true,features:['game'],
   world:{map:'057',clock:{server_tick:100},motion:{moving:false},player:{id:'actor',stats:{hp:10}},
    game:{contact,contact_seq,version:7,economy:{vault:[{id:'pass'}],shop:{near:true},storage:{near:true}},
     pets:{near:true,list:[{id:'rabbit',place:'vault'}]}}}});
 };
 net.request=async(path,body)=>{
  assert.equal(path,'game');posts.push(body);
  return {request_id:body.request_id,version:8,result:'已办'};
 };
 publish(null,0);
 return {net,publish,posts};
}
test('a successful NPC selection waits for the matching stream projection and never submits on approach',async t=>{
 const {net,publish}=tab(t);
 const reply=talk(4,'merchant:90','',false);
 net.request=async()=>reply;
 const pending=net.npc('open','merchant:90');
 await Promise.resolve();
 publish(talk(3,'merchant:90','',true));
 assert.equal(net.contact,null);
 publish({...reply,near:true});
 assert.ok((await pending).near);
 publish(null,5);
 publish(talk(6,'merchant:90','',true));
 assert.equal(net.contact,null);
});
test('a skipped revision, newer branch or lost connection cannot revive an in-flight HTTP choice',async t=>{
 for(const mode of ['retire','change','stop']){
  const {net,publish}=tab(t);
  const reply=talk(3,'merchant:90','');
  net.request=async()=>reply;
  const pending=net.npc('open',reply.target);
  await Promise.resolve();
  if(mode==='stop')net.stop();
  else if(mode==='change')publish(talk(4,'merchant:90','buy'));
  else publish(null,4);
  await assert.rejects(pending,{code:'STALE_NPC'});
  assert.equal(net.contact,null);
 }
});
test('late clerk replies and reused names cannot replace the current menu',async t=>{
 const {net,publish}=tab(t);
 const reply=talk(1,'clerk:85','');
 let release;
 net.request=()=>new Promise(resolve=>{release=resolve});
 const before=net.npc('open',reply.target);
 publish(reply);
 const newer=talk(2,'clerk:86','');
 net.request=async()=>newer;
 publish(newer);
 await net.npc('open',newer.target);
 release(reply);
 await assert.rejects(before,{code:'STALE_NPC'});
 assert.deepEqual(net.contact,newer);
});
test('only the exact counter, journey and branch can use a fresh revision',async t=>{
 const {net,publish,posts}=tab(t);
 let rev=0;
 for(const [key,branch,yes,no] of [
  ['merchant:90','buy',[['buy','merchant:90']],[['buy','merchant:57'],['buy','57'],['sell','merchant:90']]],
  ['merchant:33','sell',[['sell','merchant:33']],[['buy','merchant:33'],['sell','57']]],
  ['maker:48','workshop',[['craft','maker:48']],[['craft','maker:49'],['enhance','maker:48']]],
  ['merchant:80','workshop',[['craft','merchant:80'],['enhance','merchant:80']],[['craft','57']]],
  ['clerk:86','storage',[['pet_vault'],['pet_team',null,'rabbit'],['expire_item',null,'pass'],['deposit','clerk:86'],['bank_out','clerk:86']],
   [['bank_out','84'],['withdraw','clerk:85']]],
  ['mixer:42','pet',[['pet_revive']],[['pet_read'],['pet_mix']]],
  ['mixer:41','pet',[['pet_read'],['pet_mix'],['pet_revive']],[['pet_vault']]],
  ['guide:1149','to:113',[['journey','guide:1149','113']],[['journey','guide:1150','113'],['passage','guide:1149','113'],['journey','guide:1149','035']]],
  ['home:24','home',[['set_home','home:24','057']],[['set_home','home:25','057']]]
 ]){
  net.contact=talk(++rev,key,branch);
  publish(net.contact);
  for(const [action,npc,target]of [...yes,...no])await net.game(action,{npc,target,contact_revision:555});
  assert.deepEqual(posts.map(r=>[r.action,r.contact_revision]),yes.map(([action])=>[action,rev]),key);
  posts.length=0;
 }
});
test('the sparse local shelf requires a matching projected contact and unique priced slots',()=>{
 const base={npc:'57',near:true,cell:[1,1],expires:12,quote:'old',lines:[]};
 const lines=[{slot:32,price:'100',kind:806},{slot:35,price:'100',kind:806}];
 const counter={...base,revision:7,npc:'merchant:90',lines};
 const e={shop:base,storage:base,gear:{},vault:[],effective:{},bank:'0',items:{806:{limit:1,sell:'0'}}};
 const check=(patch={},contact=talk(7))=>validEconomy({contact,economy:{...e,counter:{...counter,...patch}}});
 assert.ok(check());
 for(const patch of [{npc:'merchant:57'},{revision:8},{near:false},{lines:[lines[0],lines[0]]},
  {lines:[{...lines[0],kind:777}]},{lines:[{...lines[0],price:'0'}]},{lines:[{...lines[0],price:100}]}])assert.equal(check(patch),false);
 assert.equal(check({},null),false);
});

const {Conversations,roster,lines,greeting}=require('../../web/src/gameplay/npc.js');
const worldNPC=require('../../web/src/world/npcs.js');
function street(){
 const pack={maps:{'057':[]},people:{},town:{}};
 const add=(target,foot,branches,extras={})=>{
  const id=Number(target.split(':')[1]);
  const person=pack.people[id]={sprite:2,name:'商人'+id,pause:3000};
  pack.maps['057'].push([id,...foot]);
  pack.town[target]={id,map:'057',foot,point:foot,stand:[foot[0]+1,foot[1]],name:person.name,branches,...extras};
 };
 add('merchant:90',[100,104],['buy','sell'],{lines:[{slot:5,price:35,kind:4368}]});
 add('merchant:57',[97,104],['buy','sell'],{lines:[{slot:62,kind:5415,price:25}]});
 add('merchant:62',[111,104],['buy'],{lines:[{slot:0,kind:806,price:100}]});
 add('merchant:1188',[111,105],['buy','sell'],{lines:[{slot:0,kind:806,price:100}]});
 add('clerk:85',[103,103],['storage']);
 add('mixer:42',[103,104],['pet']);
 add('maker:48',[103,105],['workshop']);
 add('home:24',[103,106],['home']);
 add('guide:1149',[103,107],['to:113'],{choices:[{map:'113',label:'废墟'},{map:'114',label:'另一站'}]});
 const w={map:'057',player:{cell:[95,104]},game:{economy:{shop:{name:'旧柜',map:'057',cell:[100,104]}}}};
 return {pack,w};
}
test('a shared person retains both menus, while a similarly numbered counter stays independent',()=>{
 const {pack,w}=street();
 const list=roster(w,pack),shop=list.find(p=>p.key==='shop');
 assert.equal(list.filter(p=>p.resource===90).length,1);
 assert.deepEqual(shop.services.map(s=>s.key),['shop','merchant:90']);
 assert.deepEqual(lines(shop,w).map(s=>s.branch),['buy','sell','workshop','buy','sell']);
 const actors=worldNPC.people(pack,w.map,list);
 for(const [id]of pack.maps[w.map])assert.equal(actors.filter(p=>p.resource===id).length,1);
 const menu=key=>lines(list.find(p=>p.key===key),w);
 assert.deepEqual(menu('merchant:57').map(s=>s.key),['merchant:57','merchant:57']);
 assert.deepEqual(menu('merchant:62').map(s=>s.branch),['buy']);
 assert.deepEqual(menu('merchant:1188').map(s=>s.label),['购买','出卖']);
 assert.deepEqual(menu('guide:1149').map(s=>s.branch),['to:113']);
 assert.deepEqual(menu('home:24').map(s=>s.branch),['home']);
 assert.deepEqual(menu('maker:48').map(s=>s.branch),['workshop']);
 assert.deepEqual(menu('mixer:42').map(s=>s.label),['恢复宠物']);
 assert.deepEqual(menu('clerk:85').map(s=>s.branch),['storage']);
 assert.equal(roster({...w,map:'059'},pack).length,0);
});
test('the first Derby line follows the actual step while a scenery greeting never creates a service',t=>{
 const prior=global.NPC_ASSETS;
 t.after(()=>{global.NPC_ASSETS=prior});
 global.NPC_ASSETS={speech:{210:['首问'],90:['次句','画面原句'],500:['提示']}};
 const task={id:1,state:0,dialog:'已接'},w={game:{quests:{rows:[task]}}};
 const person={key:'quest:1',resource:210};
 assert.equal(greeting(person,w),'首问');
 task.state=1;
 assert.equal(greeting(person,w),'已接');
 assert.equal(greeting({key:'shop',resource:90},w),'画面原句');
 const scenery={key:'scenery:500',resource:500};
 assert.equal(greeting(scenery,w),'提示');
 assert.deepEqual(lines(scenery,w),[]);
});
test('a far selection uses the verified stand without closing the branch or ordering',()=>{
 const {pack,w}=street(),requests=[],contact=talk(14,'merchant:90','buy',false);
 const net={connected:true,contact},npc=new Conversations({w,net,approach:x=>requests.push(x.cell)});
 npc.person=roster(w,pack).find(p=>p.key==='shop');
 npc.owner='shop';npc.revision=14;npc.map=w.map;
 npc.approach('shop');npc.approach('merchant:90');
 assert.deepEqual(requests,[[101,104]]);
 assert.equal(net.contact,contact);
 assert.equal(npc.authorized('merchant:90','buy'),false);
});
test('a recovery-only mixer never enables reading or synthesis, even after another mixer',()=>{
 const net={connected:true},npc=new Conversations({net,w:{motion:{}},clockOffset:0});
 npc.owner='pets';npc.revision=5;
 for(const key of ['mixer:40','mixer:42','clerk:86']){
  net.contact={...talk(5,key,key==='clerk:86'?'storage':'pet'),expires:Date.now()+10000};
  assert.equal(npc.authorized('pet','pet'),key==='mixer:40');
  assert.equal(npc.authorized('pet','pet','pet_revive'),key!=='clerk:86');
  assert.equal(npc.authorized('storage','storage'),key==='clerk:86');
 }
});
test('a superseded response rejection cannot close a newer dialogue on the same sprite',async()=>{
 let reject;
 const net={npc:()=>new Promise((_,fail)=>{reject=fail})};
 const npc=new Conversations({net,economy:{}});
 const pending=npc.request('open','merchant:90');
 npc.end();npc.revision=23;
 reject(Error('old request'));
 assert.equal(await pending,false);
 assert.equal(npc.revision,23);
});
const file='web/assets/npc-assets.js';
test('the released town adds 85 precise targets without duplicating the original population',
 {skip:!require('node:fs').existsSync(file)&&'requires published NPC assets'},()=>{
 const window={};
 require('node:vm').runInNewContext(require('node:fs').readFileSync(file,'utf8'),{window});
 const pack=window.NPC_ASSETS,{catalog}=require('../../server/content/v010.json');
 const {zones}=require('../../server/internal/maps/atlas.json');
 const counts={targets:0,actors:0,original:0};
 assert.equal(Object.keys(pack.town).length,85);
 for(const [map,zone]of Object.entries(zones)){
  const economy={};
  for(const [id,[name,city,cell]]of Object.entries(catalog.market.npcs))if(city===map)
   economy[id==='84'?'storage':'shop']={name,map,cell};
  const p=catalog.passages[map],passage=p&&{...p,target:'passage:'+p.id};
  const w={map,travel:zone.stop,game:{quests:{rows:catalog.quests},economy,passage}};
  const list=roster(w,pack),actors=worldNPC.people(pack,map,list);
  const menus=list.flatMap(person=>[...new Set(lines(person,w).map(s=>s.key))]);
  assert.equal(new Set(menus).size,menus.length,map);
  assert.deepEqual(actors.filter(p=>p.resource).map(p=>p.resource).sort(),
   Array.from(pack.maps[map]||[],row=>row[0]).sort(),map);
  for(const [key,n]of Object.entries(pack.town))if(n.map===map){
   const person=list.find(p=>p.resource===n.id);
   assert.ok(person,key);
   const keys=lines(person,w).filter(l=>l.key===key).map(l=>l.branch);
   assert.deepEqual(keys.sort(),Array.from(n.branches).sort(),key);
  }
  counts.targets+=menus.length;
  counts.actors+=actors.length;
  counts.original+=actors.filter(p=>p.resource).length;
 }
 assert.deepEqual(counts,{targets:228,actors:497,original:435});
});

test('the observed merchant offset preserves native animation cycles and the reduced-motion first frame',t=>{
 const old=global.WorldNavigation;
 global.WorldNavigation={gridToWorld:()=>({x:10,y:10})};
 t.after(()=>{global.WorldNavigation=old});
 const frames=[0,1].map(sx=>({sx,sy:0,dx:0,dy:0,w:1,h:1}));
 const pack={maps:{'057':[9,32,33,80].map(n=>[n,n,1])},people:{},clips:{1:{steps:[0,1],sheet:'a'}},sheets:{a:{frames}}};
 for(const id of [9,32,33,80])pack.people[id]={pause:3700,sprite:1};
 const layer=new worldNPC.Layer(pack,'057',new Map([['a',{}]]));
 const view={camera:{x:0,y:0},state:{world:{}},game:{hits:[]},ctx:{canvas:{width:32,height:32}}};
 function sample(ms,reduced=false){
  const out=[],frame={queue:[]};
  view.reducedMotion={matches:reduced};
  view.ctx.drawImage=(_,sx)=>out.push(sx);
  layer.queue(view,frame,ms);
  for(const actor of frame.queue)actor.draw();
  return out;
 }
 assert.deepEqual(sample(0),[0,0,0,0]);
 assert.deepEqual(sample(50),[1,0,1,1]);
 assert.deepEqual(sample(1400),[0,1,0,0]);
 assert.deepEqual(sample(3850),[1,0,1,1]);
 assert.deepEqual(sample(5200,true),[0,0,0,0]);
});
