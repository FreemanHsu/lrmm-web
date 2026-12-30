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
 const pack=window.NPC_ASSETS,{catalog,rows,legacy,onMap}=require('./npc_publication.js').published(pack);
 const {zones}=require('../../server/internal/maps/atlas.json');
 const counts={targets:0,actors:0,original:0},combined={targets:0,actors:0,original:0,stories:0};
 assert.equal(Object.keys(pack.town).length,85);
 for(const [map,zone]of Object.entries(zones)){
  const economy={};
  for(const [id,[name,city,cell]]of Object.entries(catalog.market.npcs))if(city===map)
   economy[id==='84'?'storage':'shop']={name,map,cell};
  const p=catalog.passages[map],passage=p&&{...p,target:'passage:'+p.id};
  const w={map,travel:zone.stop,game:{quests:{rows:legacy},economy,passage}};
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
  const story=onMap(map),live={...w,game:{...w.game,quests:{rows},story}};
  const services=roster(live,pack),visible=worldNPC.people(pack,map,services);
  const keys=services.flatMap(p=>[...new Set(lines(p,live).map(s=>s.key))]);
  assert.deepEqual(keys.sort(),[...menus,...story.map(s=>s.key)].sort(),map);
  assert.deepEqual(visible.filter(p=>p.resource).map(p=>p.resource).sort(),
   Array.from(pack.maps[map]||[],row=>row[0]).sort(),map);
  for(const s of story){
   const actor=visible.find(p=>p.resource===s.person);
   assert.deepEqual(actor.cell,s.cell,s.key);
   assert.equal(actor.sprite,pack.people[s.person].sprite,s.key);
   assert.deepEqual(actor.services.find(a=>a.key===s.key).point,s.stand,s.key);
   assert.deepEqual(lines(actor,live).filter(l=>l.key===s.key),[{key:s.key,branch:'page1',label:s.label}],s.key);
  }
  combined.targets+=keys.length;
  combined.actors+=visible.length;
  combined.original+=visible.filter(p=>p.resource).length;
  combined.stories+=story.length;
 }
 assert.deepEqual(counts,{targets:228,actors:497,original:435});
 assert.deepEqual(combined,{targets:248,actors:497,original:435,stories:20});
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

const {order,payment,originalShelf,stockCard,displayedOffer,counterView,pageOf,intent,itemInfo,
 RemakeEconomy}=require('../../web/src/gameplay/economy.js');
const {current,command,Workshop}=require('../../web/src/gameplay/collection.js');
function stock(){
 const items={806:{name:'染色',limit:1,sell:'0'},5415:{name:'试管',limit:99,sell:'4'},
  231:{name:'皮质头罩',part:'helmet',level:10,limit:1,sell:'8',stats:[0,1,0,0,0,0]}};
 const goods={170:{name:'传送戒指',reason:'零价不出售',description:'旧说明'},
  806:{name:'染色'},231:{name:'皮质头罩',compare:'同属性的 #230 价格较低。'},5415:{name:'试管'}};
 const station={lines:[{slot:0,kind:170,price:0},{slot:1,kind:231,price:1250},{slot:2,kind:806,price:100},
  {slot:3,kind:806,price:100,local:true},{slot:4,kind:5415,price:25}]};
 const live=station.lines.slice(1).map(({slot,kind,price})=>({slot,kind,price:String(price*3)}));
 return {items,station,goods,live};
}
test('catalogue evidence is inert; repeated goods and a different live multiplier preserve exact slots',()=>{
 const {items,station,goods,live}=stock();
 const rows=originalShelf(station,[...live].reverse(),items,goods);
 assert.deepEqual(rows.map(r=>r.price),[null,'3750','300','300','75']);
 assert.deepEqual(rows.map(r=>r.local),[false,false,false,true,false]);
 assert.match(stockCard(rows[0]).text,/原柜.*传送戒指 #170\n仅供查看.*零价不出售\n原说明/);
 assert.match(stockCard(rows[1],items[231]).text,/Lv.10.*3750 GP\n本服 · 敏 \+1\n同属性的 #230/);
 assert.match(stockCard(rows[3],items[806]).text,/本服商品/);
 assert.match(stockCard(rows[4],items[5415]).text,/试管整单仅限自由金币/);
 const bad=[{slot:0,kind:170,price:'50'},{slot:1,kind:806,price:'1'},{slot:2,kind:806,price:'0'}];
 assert.ok(originalShelf(station,bad,items,goods).every(r=>!r.price&&r.reason));
 delete items[231];
 assert.equal(originalShelf(station,live,items,goods)[1].price,null);
});
test('town purchases carry kind only on new buys and use the entire unbound balance for a tube cart',()=>{
 const a={slot:62,kind:5415,name:'试管',price:'25',qty:3,max:99},b={...a,slot:24,kind:806,name:'染色',price:'100',qty:1,max:1};
 const cart=order([a,b],true),w={player:{gold:'1000'},game:{economy:{bound_gold:826}}};
 assert.deepEqual(cart.lines,[{slot:62,kind:5415,price:'25',qty:3},{slot:24,kind:806,price:'100',qty:1}]);
 assert.deepEqual(order([a]).lines,[{slot:62,price:'25',qty:3}]);
 assert.deepEqual(order([{...a,id:'tube'}]).lines,[{slot:62,id:'tube',price:'25',qty:3}]);
 assert.equal(order([{...b,qty:2}],true),null);
 assert.equal(order([{...a,kind:undefined}],true),null);
 assert.equal(order(Array.from({length:81},(_,slot)=>({...a,slot})),true),null);
 assert.deepEqual(payment(cart,w),{tube:true,free:174n,bound:false,short:1n});
 assert.equal(payment(order([a,b]),w).bound,true);
 w.game.economy.bound_gold--;
 assert.equal(payment(cart,w).short,0n);
});
test('clerk and merchant views are tied to their branch, revision and counter, without mutating the normal shop',()=>{
 for(const [target,key,branch]of [['merchant:90','shop','buy'],['clerk:86','storage','storage']]){
  const c=talk(42,target,branch),n={...c,key};
  const base={npc:'57',quote:'old'},counter={npc:target,near:true,revision:42,quote:'local'};
  const e={[key]:base,counter};
  assert.equal(counterView(e,null,c),e);
  assert.equal(counterView(e,n,c)[key],counter);
  assert.equal(e[key],base);
  const next={...counter,revision:43,quote:'renewed'};
  assert.equal(displayedOffer(counter,next,true),next);
  for(const bad of [{revision:43},{target:'shop'},{branch:'sell'}])
   assert.equal(counterView(e,n,{...c,...bad}),null);
  for(const bad of [{revision:43},{npc:'57'}])
   assert.equal(counterView({...e,counter:{...counter,...bad}},n,c),null);
 }
});
test('the final partial page starts at the real clamped offset, even with duplicate slots on different pages',()=>{
 for(const [count,offset,want]of [[0,0,0],[20,0,0],[21,36,1],[44,148,1],[44,184,2],[123,776,6]]){
  const p=pageOf(count,offset);
  assert.equal(p.page,want);assert.equal(p.top,offset);
 }
});
test('a maker quote cannot move to a new revision, another person or an enhancement',async()=>{
 const net={contact:talk(7,'maker:48','workshop'),connected:true};
 const game={net,clockOffset:0,npcs:{authorized:key=>key===net.contact?.target},
  w:{game:{version:6,economy:{shop:{npc:'57',near:true},counter:{npc:'maker:48',revision:7,near:true}}}}};
 const q={npc:'maker:48',version:6,near:true,expires:Date.now()+10000,quote:'a',revision:7,
  enhance:{hat:{fee:10,next:2}},craft:{'231':{fee:87,next:0}}};
 assert.ok(current(q,game));
 assert.ok(command(q,'craft','231'));
 assert.equal(command(q,'enhance','hat'),undefined);
 for(const a of [{revision:6},{npc:'57'},{npc:'maker:49'}])assert.equal(current({...q,...a},game),false);
 let release;
 net.request=()=>new Promise(done=>{release=done});
 const ui=Object.assign(Object.create(Workshop.prototype),{game,panel:{open:true},seq:1,show(){},filter(){}});
 const waiting=ui.load();
 net.contact=talk(9,'maker:48','workshop');
 game.w.game.economy.counter.revision=9;
 release(q);
 await waiting;
 assert.equal(ui.q,null);
 assert.equal(current(q,game),false);
});
test('return-scroll confirmation follows the character home while #431 retains a fixed destination',()=>{
 const home={map:'111',cell:[131,112],layer:254};
 const i={kind:8593,id:'scroll',slot:1,qty:1},d={name:'回城卷',usable:true,limit:99,sell:'0'};
 const w={map:'057',player:{cell:[91,110]},game:{home,economy:{items:{8593:d}}}};
 assert.match(itemInfo(i,d,0,home),/复活位置 111（131,112）/);
 assert.match(itemInfo({...i,kind:431},d,0,home),/固定返回 057（91,110）/);
 assert.match(intent(w,i).text,/复活位置 111（131,112）/);
 assert.doesNotMatch(intent(w,i).text,/已在目的地/);
 w.map='111';w.player.cell=home.cell;
 assert.match(intent(w,i).text,/已在目的地/);
});

test('catalog cells are not commands; only priced slots have quantities and the tube restriction is checked again on submit',t=>{
 const {items,station,live,goods}=stock(),original=global.NPC_ASSETS;
 global.NPC_ASSETS={goods};
 t.after(()=>{global.NPC_ASSETS=original});
 const nodes={},sent=[];
 function make(tag,id='',textContent=''){
  return {tag,id,textContent,dataset:{},validity:{},value:'',children:[],isConnected:true,
   append(...rows){this.children.push(...rows)},
   setAttribute(){},replaceChildren(...rows){this.children=rows},
   querySelector(tag){return this.children.find(c=>c.tag===tag)},
   get valueAsNumber(){return Number(this.value)}};
 }
 const el=id=>nodes[id]??=make('div',id);
 const c=talk(2,'merchant:57','buy');
 const game={npcs:{desk:{},authorized:()=>true},net:{contact:c,game:(...args)=>sent.push(args)},
  w:{player:{gold:'1000'},game:{economy:{bound_gold:999}}},clockOffset:0};
 const shop={near:true,npc:c.target,revision:c.revision,quote:'quoted',expires:Date.now()+10000};
 const ui=Object.assign(Object.create(RemakeEconomy.prototype),{
  game,ui:{make,el,set:(node,text)=>node.textContent=text},detail:make('aside'),service:'shop',
  counter:{...c,station,key:'shop'},branch:'buy',shelf:{value:'0'},data:{items,shop},paint(){},resetDraft(){},
  ask(text,max,value,apply){apply(max)}});
 ui.catalog('buy',live);
 const rows=el('shop-buy').children;
 assert.equal(rows.length,5);
 assert.equal(rows[0].querySelector('input'),undefined);
 assert.equal(rows[0].querySelector('button').dataset.buyable,false);
 assert.equal(rows[3].querySelector('button').dataset.local,true);
 assert.equal(ui.buyRows.length,4);
 assert.deepEqual(ui.buyRows.map(i=>Number(i.max)),[1,1,1,99]);
 rows[3].querySelector('button').onclick();
 rows[4].querySelector('button').onclick();
 ui.buyRows.at(-1).value=3;
 assert.deepEqual(sent,[]);
 ui.submit('buy');assert.deepEqual(sent,[]);
 game.w.game.economy.bound_gold=0;
 ui.submit('buy');
 assert.deepEqual(sent,[['buy',{npc:'merchant:57',quote:'quoted',price:'525',lines:[
  {slot:3,kind:806,price:'300',qty:1},{slot:4,kind:5415,price:'75',qty:3}]}]]);
 c.revision++;
 ui.submit('buy');assert.equal(sent.length,1);
});

test('a queued scroll into view keeps the new right-click details, while further scrolling dismisses them',t=>{
 const globals=['innerWidth','innerHeight'];
 const saved=globals.map(k=>Object.getOwnPropertyDescriptor(global,k));
 t.after(()=>globals.forEach((k,i)=>{
  if(saved[i])Object.defineProperty(global,k,saved[i]);else delete global[k];
 }));
 global.innerWidth=1360;global.innerHeight=920;
 const grid={scrollTop:166},other={scrollTop:0};
 const cell={isConnected:true,closest:()=>grid,getBoundingClientRect:()=>({left:1159,top:215,bottom:247})};
 const tip={style:{},offsetWidth:320,offsetHeight:100,hidden:true};
 const calls=[];
 const ui=Object.assign(Object.create(RemakeEconomy.prototype),{
  game:{npcs:{desk:{}}},service:'shop',detail:tip,page:key=>calls.push(key)
 });
 ui.showDetail(cell,'原柜 · 第 33 格 · 靛蓝色染色药 #806');
 ui.scrolled('sell',other);
 ui.scrolled('buy',grid);
 assert.equal(tip.hidden,false);
 assert.match(tip.textContent,/#806/);
 assert.deepEqual(tip.style,{left:'1036px',top:'251px'});
 grid.scrollTop+=1;
 ui.scrolled('buy',grid);
 assert.equal(tip.hidden,true);assert.equal(tip.textContent,'');
 assert.deepEqual(calls,['sell','buy','buy']);
});

function visitFixture(t){
 const originals=global.NPC_ASSETS,calls=[],elements={};
 t.after(()=>{global.NPC_ASSETS=originals});
 const {catalog:{market}}=require('../../server/content/v010.json');
 const item=k=>market.items[k],belt=market.shelves[5];
 assert.equal(belt.kind,1330);
 const counter=(target,slot,kind,price)=>({target,lines:[{slot,kind,price}]});
 global.NPC_ASSETS={town:{
  'merchant:58':counter('merchant:58',5,808,100),'merchant:90':counter('merchant:90',5,4368,35),
  'clerk:85':{target:'clerk:85'}},goods:{}};
 function make(tag,id='',textContent=''){
  return {tag,id,textContent,style:{},dataset:{},value:'',scrollTop:0,isConnected:true,validity:{valid:true},children:[],
   get firstChild(){return this.children[0]},get valueAsNumber(){return Number(this.value)},
   setAttribute(k,v){this[k]=v},append(...items){this.children.push(...items)},
   replaceChildren(...items){
    for(const old of this.children){old.isConnected=false;for(const node of old.children)node.isConnected=false}
    this.children=items;
   },
   querySelectorAll(tag){return this.children.flatMap(n=>n.tag===tag?[n]:n.querySelectorAll(tag))},
   querySelector(tag){return this.querySelectorAll(tag)[0]},
   showModal(){this.open=true},close(){this.open=false},select(){},oninput(){}
  };
 }
 const el=id=>elements[id]??=make('div',id);
 const expires=Date.now()+100000;
 const base={near:true,cell:[74,227],map:'059',expires};
 const legacy={...base,npc:'58',quote:'ordinary',lines:[belt]};
 const items={806:item(806),807:item(807),808:item(808),4368:item(4368),1330:item(1330),4376:item(4376)};
 const e={version:2,shop:legacy,storage:{...base,npc:'84',quote:'old-vault'},items,
  vault:[{kind:4376,qty:3,id:'stored',slot:3}],bank:'5',bound_bank:0,bound_gold:0};
 const bag=[{kind:4376,qty:2,id:'carried',slot:7}];
 const w={player:{gold:'1000'},game:{version:6,economy:e,bag,pets:{list:[
  {id:'rabbit',place:'pocket',slot:2,kind:85,level:1},{id:'wolf',place:'vault',slot:1,kind:2,level:1}
 ]}}};
 const game={clockOffset:0,world:{},w,pets:{name:k=>'pet'+k},net:{connected:true,game:(...args)=>calls.push(args)}};
 const npc=game.npcs=new Conversations(game);
 npc.desk={session:true,end(){}};npc.tell=()=>{};
 const ui=game.economy=Object.assign(Object.create(RemakeEconomy.prototype),{
  game,ui:{make,el,set:(n,text)=>n.textContent=text},quantity:make('dialog'),quantityInput:make('input'),
  warning:make('span'),toggle:{},detail:make('aside'),shelf:{value:'0'},version:6,panel:{hidden:true},
  targetLine:{},expire:{},vaultExpire:{},workshop:{show(){},clear(){},panel:{}},
  data:{...e},buyRows:[],sellRows:[]
 });
 npc.end=()=>{ui.leave();npc.owner=null};
 function select(target,revision,branch='buy',near=true){
  const chosen=global.NPC_ASSETS.town[target];
  game.net.contact={...talk(revision,target,branch,near),expires};
  npc.owner=branch==='storage'?'storage':'shop';npc.revision=revision;
  const cell=target==='merchant:58'?[212,99]:target==='clerk:85'?[125,113]:e.shop.cell;
  e.counter=chosen?{...base,map:e.shop.map,cell,near,npc:target,revision,quote:near?'offer'+revision:'',
   lines:(chosen.lines||[]).filter(r=>r.price>0).map(r=>({...r,price:String(r.price)}))}:null;
  ui.visit(target,branch);
 }
 return {ui,el,e,game,calls,select};
}

test('switching the same-price slot between the legacy supplier and merchant #58 clears quantities and stale confirmations',t=>{
 const {ui,el,e,game,select,calls}=visitFixture(t);
 select('merchant:58',2);
 const cell=el('shop-buy').firstChild.firstChild;
 assert.equal(cell.dataset.kind,808);
 cell.onclick();ui.acceptAmount();
 assert.deepEqual(ui.draft('buy').lines,[{slot:5,kind:808,qty:1,price:'100'}]);
 assert.equal(el('buy-submit').disabled,false);
 cell.onclick();
 assert.equal(ui.quantity.open,true);
 select('shop',5);
 ui.acceptAmount();
 assert.equal(ui.quantity.open,false);
 assert.equal(el('window-shop').dataset.target,'shop');
 assert.equal(el('shop-buy').firstChild.firstChild.dataset.kind,1330);
 assert.equal(el('buy-submit').disabled,true);
 assert.deepEqual(ui.draft('buy').lines,[]);
 cell.onclick();assert.equal(ui.quantity.open,false);
 el('shop-buy').firstChild.firstChild.onclick();ui.acceptAmount();ui.submit('buy');
 assert.deepEqual(calls,[['buy',{npc:'58',quote:'ordinary',price:'100',lines:[{slot:5,price:'100',qty:1}]}]]);
 select('merchant:58',7);
 el('shop-buy').firstChild.firstChild.onclick();ui.acceptAmount();
 const next=e.counter={...e.counter,quote:'rotated'};
 ui.sync(game.w);
 assert.notEqual(ui.data.shop.quote,next.quote);
 select('merchant:58',9);
 assert.deepEqual(ui.draft('buy').lines,[]);
 assert.equal(ui.data.shop.quote,'offer9');
});

test('same person #90 can be previewed, approached, switched to the old menu and closed without any implicit order',t=>{
 const {ui,el,e,game,select,calls}=visitFixture(t);
 e.shop={...e.shop,map:'057',npc:'57',cell:[100,104],lines:[{slot:66,kind:4368,price:'35'}]};
 select('merchant:90',10,'buy',false);
 assert.equal(el('shop-approach').hidden,false);
 el('shop-buy').firstChild.firstChild.onclick();ui.acceptAmount();
 assert.equal(el('buy-submit').disabled,true);
 const draft=ui.draft('buy');
 assert.deepEqual(draft.lines,[{slot:5,kind:4368,price:'35',qty:1}]);
 game.net.contact={...game.net.contact,near:true};
 e.counter={...e.counter,near:true,quote:'approach'};
 ui.sync(game.w);ui.paint();
 assert.deepEqual(ui.draft('buy'),draft);
 assert.equal(el('shop-approach').hidden,true);
 assert.equal(el('buy-submit').disabled,false);
 game.w.motion={moving:true};ui.paint();
 assert.equal(el('buy-submit').disabled,true);
 game.w.motion.moving=false;
 select('shop',12);
 assert.deepEqual(ui.draft('buy').lines,[]);
 assert.equal(el('shop-buy').firstChild.firstChild.dataset.slot,66);
 select('merchant:90',14,'sell');
 assert.equal(el('buy-page').hidden,true);
 assert.equal(el('sell-page').hidden,false);
 el('shop-sell').firstChild.firstChild.onclick();ui.acceptAmount();
 const line=ui.draft('sell').lines[0];
 assert.deepEqual(line,{slot:7,id:'carried',price:e.items[4376].sell,qty:1});
 game.net.contact=null;e.counter=null;
 ui.sync(game.w);
 ui.submit('sell');
 assert.equal(ui.service,null);
 assert.equal(el('window-shop').dataset.target,undefined);
 assert.deepEqual(calls,[]);
});

test('a clerk transfers the selected bag or vault instance and retires both columns on a different offer',t=>{
 const {ui,el,e,game,select,calls}=visitFixture(t);
 select('clerk:85',11,'storage');
 assert.equal(el('window-storage').dataset.target,'clerk:85');
 assert.equal(el('vault-items')['aria-pressed'],'true');
 el('vault-left').children[3].onclick();ui.acceptAmount();
 el('vault-right').children[7].onclick();ui.acceptAmount();
 assert.deepEqual(calls,[['withdraw',{target:'stored',npc:'clerk:85',quote:'offer11',amount:1}],
  ['deposit',{target:'carried',npc:'clerk:85',quote:'offer11',amount:1}]]);
 ui.vaultPets=true;ui.paint();
 assert.equal(el('vault-bag-pets')['aria-pressed'],'true');
 el('vault-left').children[1].onclick();
 el('vault-right').children[2].onclick();
 assert.deepEqual(calls.slice(-2),[['pet_pocket',{target:'wolf',slot:0}],['pet_vault',{target:'rabbit',slot:0}]]);
 ui.vaultPets=false;ui.paint();
 el('vault-left').children[3].onclick();
 assert.equal(ui.quantity.open,true);
 select('storage',14,'storage');
 ui.acceptAmount();assert.equal(calls.length,4);
 assert.equal(el('window-storage').dataset.target,'storage');
 el('bank-amount').value=3;
 ui.bank('in');
 assert.deepEqual(calls.at(-1),['bank_in',{npc:'84',quote:'old-vault',amount:3}]);
 select('clerk:85',16,'storage');
 e.counter={...e.counter,revision:17};
 ui.sync(game.w);
 assert.equal(ui.service,null);
 assert.equal(el('window-storage').dataset.target,undefined);
 ui.transfer('withdraw','stored',1);assert.equal(calls.length,5);
});

test('a long catalogue keeps its 120 unavailable positions before the three local dyes across paging and keyboard focus',t=>{
 const {ui,el,e,select,calls}=visitFixture(t);
 const lines=Array.from({length:123},(_,slot)=>slot<120?{kind:170,slot,price:0}:
  {kind:806+slot-120,slot,price:100,local:true});
 global.NPC_ASSETS.town['merchant:32']={target:'merchant:32',lines};
 e.shop={...e.shop,map:'057',npc:'57',cell:[100,104]};
 const grid=el('shop-buy');
 let scroll=0,focus=null;
 Object.defineProperty(grid,'scrollTop',{get:()=>scroll,set:y=>scroll=Math.min(776,Math.max(0,y))});
 select('merchant:32',20);
 assert.equal(grid.children.length,123);
 assert.equal(ui.buyRows.length,3);
 assert.equal(el('shop-buy-page').textContent,'1 / 7');
 for(const [i,row]of grid.children.entries()){
  assert.equal(row.firstChild.dataset.slot,i);
  assert.equal(row.firstChild.dataset.buyable,i>=120);
  row.offsetTop=Math.floor(i/5)*37;
  row.firstChild.scrollIntoView=()=>{grid.scrollTop=row.offsetTop};
  row.firstChild.focus=()=>{focus=i};
 }
 for(let step=1;step<=6;step++){
  ui.page('buy',1);ui.scrolled('buy',grid);
  assert.equal(el('shop-buy-page').textContent,(step+1)+' / 7');
 }
 assert.equal(grid.scrollTop,776);
 assert.equal(el('shop-buy-next').disabled,true);
 const key=(slot,key)=>ui.moveFocus({target:grid.children[slot].firstChild,key,preventDefault(){},stopPropagation(){}},'buy');
 key(122,'Home');assert.equal(focus,0);
 key(0,'End');assert.equal(focus,122);
 key(122,'ArrowLeft');assert.equal(focus,121);
 key(121,'ArrowUp');assert.equal(focus,116);
 grid.children[120].firstChild.onclick();ui.acceptAmount();ui.submit('buy');
 assert.deepEqual(calls,[['buy',{npc:'merchant:32',quote:'offer20',price:'100',
  lines:[{slot:120,kind:806,price:'100',qty:1}]}]]);
});

test('an older response cannot replace a newer successful choice on the same person and branch',async t=>{
 const {net,publish}=tab(t);
 const key='merchant:90';
 let release;
 net.contact=talk(1,key,'');publish(net.contact);
 net.request=()=>new Promise(resolve=>{release=resolve});
 const earlier=net.npc('choose',key,'buy');
 publish(talk(2,key,'buy'));
 const open=talk(3,key,'');
 net.request=async()=>open;
 publish(open);await net.npc('open',key);
 const next=talk(4,key,'buy');
 net.request=async()=>next;
 const chosen=net.npc('choose',key,'buy');
 publish(next);await chosen;
 release(talk(2,key,'buy'));
 await assert.rejects(earlier,{code:'STALE_NPC'});
 assert.deepEqual(net.contact,next);
 publish({...next,near:false});assert.equal(net.contact,null);
 publish(next);assert.equal(net.contact,null);
});

test('a refused sentry question explicitly closes only its own unchosen prompt and reports the original ticket error',async t=>{
 const target='guide:1149',branch='to:096';
 for(const code of ['PASS_REQUIRED','PASS_EXPIRED']){
  const {net,publish}=tab(t),seen=[];
  net.contact=talk(5,target,'');publish(net.contact);
  const rejection=Object.assign(Error(code),{code,status:409});
  net.request=async(path,body)=>{
   assert.equal(path,'npc');assert.equal(net.contact,null);
   seen.push(body);
   if(body.action==='choose')throw rejection;
   publish(null,6);return {closed:true};
  };
  await assert.rejects(net.npc('choose',target,branch),e=>e===rejection);
  const base={epoch:1,entry_generation:1,target,contact_revision:5};
  assert.deepEqual(seen,[{...base,action:'choose',branch},{...base,action:'close',branch:''}]);
  assert.equal(net.contact,null);
 }
});

test('late ticket failures, lost replies and changes to the prompt cannot close a newer contact',async t=>{
 for(const change of ['new stream','new request','lost close','late close','different branch','different sentry','wrong error','lost choice']){
  const target=change==='different sentry'?'guide:1137':'guide:1149',branch=target==='guide:1149'?'to:096':'to:104';
  const {net,publish}=tab(t),seen=[];
  net.contact=talk(7,target,change==='different branch'?branch:'');publish(net.contact);
  const newer=talk(9,target,'');
  const closing=change==='lost close'||change==='late close';
  let reject,close;
  net.request=(path,body)=>{
   seen.push(body);
   if(body.action==='choose')return new Promise((_,fail)=>{reject=fail});
   if(body.action==='close'&&closing)return new Promise((_,fail)=>{close=fail});
   return Promise.resolve(newer);
  };
  const pending=net.npc('choose',target,branch);
  if(change==='new stream')publish(newer);
  if(change==='new request'){publish(newer);await net.npc('open',target)}
  const code=change==='wrong error'?'TOO_FAR':'PASS_REQUIRED';
  reject(Object.assign(Error(code),{code,status:change==='lost choice'?503:409}));
  await Promise.resolve();
  if(closing){
   assert.equal(net.contact,null);
   assert.equal(seen[1].contact_revision,7);
   if(change==='late close'){publish(newer);await net.npc('open',target)}
   close(Error('network'));
  }
  const replaced=change==='new request'||change==='late close';
  await assert.rejects(pending,{code:replaced?'STALE_NPC':code});
  assert.deepEqual(seen.filter(r=>r.action==='close').map(r=>r.contact_revision),closing?[7]:[]);
  assert.equal(net.contact,replaced?newer:null);
 }
});
