'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs');
const {appearance}=require('../../web/src/world/view.js');
const {current,command,bookRows,parts,detail,Workshop}=require('../../web/src/gameplay/collection.js');
const now=()=>Date.now()+35000;
function trial(){
 const p={kind:230,fee:72,next:8,chance:40,code:''};
 const q={version:22,npc:'57',near:true,quote:'q',expires:now(),enhance:{hat:p},craft:{'230':{...p,next:0,fee:51}}};
 const sent=[];
 const game={clockOffset:0,net:{connected:true,game:(...args)=>sent.push(args)},w:{game:{economy:{shop:{near:true,npc:'57'}},version:22}}};
 const w=Object.assign(Object.create(Workshop.prototype),{game,q,choice:{value:'hat'},panel:{open:true},mode:{value:'enhance'},show(){}});
 return {game,w,q,p,sent};
}
test('workshop confirms the reviewed price, action and exact step only once',()=>{
 const {w,q,sent}=trial();
 w.pay();assert.equal(sent.length,0);
 w.review();w.pay();w.pay();
 assert.deepEqual(sent,[['enhance',{target:'hat',price:'72',amount:8,confirm:true,npc:'57',quote:'q'}]]);
 assert.equal(command(q,'craft','230').amount,0);
 assert.equal(command(q,'sell','230'),undefined);
});
test('invalidated review cannot spend after a movement, reconnect, new quote, or bag change',()=>{
 for(const invalidate of [
  ({game})=>game.w.game.version++,({game})=>game.w.game.economy.shop.near=false,
  ({game})=>game.net.connected=false,({q})=>q.expires=Date.now()-1,
  ({game})=>game.net.gameOp={id:'busy'},({q})=>q.quote='other',({p})=>p.fee++,
  ({p})=>p.next++,({p})=>p.code='FULL',({w})=>w.panel.open=false,
  ({w})=>w.choice.value='elsewhere',({game})=>game.w.game.economy.shop.npc='50']){
  const x=trial();assert.ok(current(x.q,x.game));x.w.review();invalidate(x);x.w.pay();
  assert.equal(x.sent.length,0);
 }
});
test('collection searches only discovered rows and preserves order of parents',()=>{
 const d={names:{2:'甲',85:'乙',53:'丙'},dex:{pets:[{kind:2,role:'防卫',level:1,affinity:'火',core_pity:15,core_rate:80}],
  recipes:[{main:2,sub:85,kind:53,main_level:3,sub_level:2,cost:100}]}};
 assert.equal(bookRows(d,'pets','丙').length,0);
 assert.match(bookRows(d,'pets','防卫')[0][1],/第 15 次保底/);
 assert.equal(bookRows(d,'recipes','85+2').length,0);
 assert.match(bookRows(d,'recipes','丙')[0][1],/主 甲 Lv.3.*副 乙 Lv.2.*100 GP/);
});
test('every crafted weapon and armor uses its verified profession image, preserving the true kind',()=>{
 const data=JSON.parse(fs.readFileSync(__dirname+'/../../server/content/equipment.json'));
 assert.equal(data.gear.length,310);
 for(const x of data.gear){
  assert.ok(parts[x.part]);
  if(!x.appearance)continue;
  const actor={type:Math.max(0,x.template),head:8569,[x.part]:x.id};
  const mapped=appearance(actor).inventory.equipment;
  assert.equal(mapped[x.part==='armor'?3:1].item,x.appearance);
  assert.equal(actor[x.part],x.id);
 }
 assert.equal(detail({upgrade:8,misses:3}),' +8 · 连败 3');
});
const {sources,sourceDetail,recipeDetail,Collection}=require('../../web/src/gameplay/collection.js');
test('the field directory separates known pets, map sources and ordered recipe discoveries',()=>{
 const pets=[{kind:194,name:'憨豆龙',race:0,level:8,core_rate:25,core_pity:40,sites:[{map:'006',cell:[7,9],count:2}]},
  {kind:29,name:'飞天龙',race:0,level:9,sites:null}];
 const data={names:{194:'憨豆龙',213:'皮皮',29:'飞天龙',208:'变异邦迪',33:'年兽'},
  dex:{pets:[{kind:29}],recipes:[{main:194,sub:213,kind:29,main_level:8,sub_level:10,cost:200}]},
  list:[{kind:194,place:'pocket',slot:0,hp:10,level:7}]};
 for(const term of ['006','194','憨豆']){
  const rows=sources(pets,data.dex,term);
  assert.equal(rows.length,1);assert.match(rows[0][1],/未收录.*\n地图 006/);
 }
 assert.match(sources(pets,data.dex,'飞天')[0][1],/已收录.*\n无野外核心/);
 assert.match(sourceDetail(pets[0],2),/25‰.*40.*2 次\n巡逻.*\n006  \(7, 9\) ×2/);
 assert.doesNotMatch(recipeDetail(data,'194+213'),/年兽/);
 data.dex.recipes.push({main:29,sub:208,kind:33});
 assert.match(recipeDetail(data,'194+213'),/口袋1 Lv.7 待培养\n副 皮皮 Lv.10 · 未持有\n→ 飞天龙 · 200 GP\n下一步 · 主 飞天龙 .*年兽/);
 assert.doesNotMatch(recipeDetail(data,'213+194'),/飞天龙/);
});
test('a late directory reply cannot replace a newer one',async()=>{
 const dex=Object.create(Collection.prototype),replies=[];
 dex.game={net:{request(path){assert.equal(path,'pet-guide');return new Promise(done=>replies.push(done))}}};
 dex.draw=()=>{};
 const old=dex.load(),newer=dex.load();
 replies[1]({pets:[2]});await newer;
 replies[0]({pets:[1]});await old;
 assert.deepEqual(dex.guide,[2]);
});

test('unknown peer labels share one public directory without collecting the species',async()=>{
 const {RemakePets}=require('../../web/src/gameplay/pets.js');
 const dex=Object.create(Collection.prototype),replies=[];
 const data={names:{2:'黑球球'},dex:{pets:[2],recipes:[]}};
 const pets=Object.assign(Object.create(RemakePets.prototype),{data,dex});
 Object.assign(dex,{game:{net:{request(key){
  assert.equal(key,'pet-guide');return new Promise(done=>replies.push(done));
 }}},data,panel:{open:false},draw(){assert.fail('closed guide changed')}});
 const peer={mine:false,owner:'同伴',kind:53,hp:12};
 const own={...peer,mine:true,slot:1};
 const dead={...peer,hp:0};
 dex.observe([own,dead,{...peer,kind:2}]);
 assert.equal(replies.length,0);
 const pending=dex.observe([peer]);
 dex.observe([peer]);dex.observe([{...peer,kind:101}]);
 assert.equal(replies.length,1);
 assert.equal(pets.tag(peer),'同伴的宠物 · 宠物 #53');
 replies[0]({pets:[{kind:53,name:'奶嘴鹰'},{kind:101,name:'拳击兔'}]});await pending;
 assert.equal(pets.tag(peer),'同伴的宠物 · 奶嘴鹰');
 assert.equal(pets.tag({...peer,kind:101}),'同伴的宠物 · 拳击兔');
 assert.equal(pets.tag({...peer,kind:2}),'同伴的宠物 · 黑球球');
 assert.equal(pets.tag(own),'宠2 · 宠物 #53');
 assert.equal(pets.tag(dead),'同伴的宠物 · 待复活');
 dex.observe([peer]);assert.equal(replies.length,1);
 assert.deepEqual(data,{names:{2:'黑球球'},dex:{pets:[2],recipes:[]}});
});
test('a failed background lookup stays quiet and the directory can retry manually',async()=>{
 const dex=Object.create(Collection.prototype),replies=[];
 Object.assign(dex,{game:{net:{request(){return new Promise((resolve,reject)=>replies.push({resolve,reject}))}}},
  data:{names:{}},panel:{open:true},kind:{value:'recipes'},list:{replaceChildren(){assert.fail('recipe view changed')}}});
 const peer={kind:101,hp:8};
 const pending=dex.observe([peer]);
 replies[0].reject(new Error('offline'));await pending;
 dex.observe([peer]);assert.equal(replies.length,1);
 let draws=0;
 dex.kind.value='sources';dex.draw=()=>draws++;
 const manual=dex.load();
 replies[1].resolve({pets:[{kind:101,name:'拳击兔'}]});await manual;
 assert.equal(draws,1);
 assert.equal(dex.publicNames.get(101),'拳击兔');
});
test('switching characters invalidates an unresolved peer lookup and its cache',async()=>{
 const dex=Object.create(Collection.prototype),replies=[];
 const field={replaceChildren(){}};
 Object.assign(dex,{game:{net:{request(){return new Promise(done=>replies.push(done))}}},
  journal:{reset(){}},lineage:{},panel:{open:false},filter:{},list:field,volumes:field,hint:{},title:{},read:{},progress:{},data:{names:{}}});
 const peer={kind:53,hp:12};
 const old=dex.observe([peer]);
 dex.clear();dex.data={names:{}};
 const next=dex.observe([peer]);
 replies[0]({pets:[{kind:53,name:'旧'}]});await old;
 assert.equal(dex.publicNames,null);
 replies[1]({pets:[{kind:53,name:'奶嘴鹰'}]});await next;
 assert.equal(dex.publicNames.get(53),'奶嘴鹰');
 dex.clear();assert.equal(dex.publicNames,null);
});
test('the field guide distinguishes a companion interval from XP earned by hunting its species',()=>{
 const row={kind:208,name:'变异邦迪',race:1,level:16,pet_reach:2,pet_interval_ms:1200,practice_xp:182,
  core_rate:40,core_pity:25,sites:[{map:'006',cell:[58,41],count:10}]};
 assert.match(sourceDetail(row,0),/作为宠物 · 普攻 2 格 · 基础间隔 1.2 秒[\s\S]*至少得 182 经验/);
 assert.doesNotMatch(sourceDetail({...row,core_pity:0,sites:[]},0),/至少得/);
});

test('the 145 + 145 direction needs two different unprotected eagles at level 50',()=>{
 const {directions,eligiblePair}=require('../../web/src/gameplay/collection.js');
 const recipe={kind:271,race:3,main:145,sub:145,main_level:50,sub_level:50};
 const a={kind:145,id:'a',level:50,place:'pocket',slot:0,hp:10};
 const b={...a,id:'b',slot:1};
 const data={dex:{recipes:[recipe]},list:[a]};
 assert.deepEqual(directions(data,9),[]);
 for(const unavailable of [{level:49},{protected:true},{petrified:true},{gear:{kind:1330}},{place:'team'}]){
  data.list=[{...b,...unavailable},a];
  assert.deepEqual(directions(data,9),[]);
 }
 data.list=[b,a];
 assert.deepEqual(eligiblePair(data,recipe),['a','b']);
 assert.deepEqual(directions(data,9),[recipe]);
});

test('status filters never infer a recipe or suggest the same individual twice',()=>{
 const {directions,eligiblePair,tierNote}=require('../../web/src/gameplay/collection.js');
 const match={kind:137,race:3,main:197,sub:193,main_level:11,sub_level:11};
 const p={kind:197,id:'a',level:11,place:'pocket',slot:2,hp:10};
 const q={...p,id:'b',kind:193,slot:4};
 const data={dex:{recipes:[match]},list:[p,q]};
 assert.deepEqual(directions(data,3),[match]);
 assert.deepEqual(directions(data,2),[]);
 assert.deepEqual(eligiblePair(data,match),['a','b']);
 assert.equal(eligiblePair(data,{...match,sub:197}),undefined);
 const spare={...p,id:'spare',slot:8,bound:true};
 data.names={197:'大头鹰',193:'绿叶宝宝',137:'博士鹰'};
 data.list=[{...p,protected:true},q,spare];
 assert.deepEqual(eligiblePair(data,match),['spare','b']);
 assert.match(recipeDetail(data,'197+193'),/口袋3 Lv.11 已保护、口袋9/);
 data.list=[p,{...q,protected:true}];
 assert.deepEqual(directions(data,9),[]);
 for(const patch of [{petrified:true},{level:10},{gear:{kind:1330}},{hp:0},{place:'team'}]){
  data.list=[p,{...q,...patch}];assert.deepEqual(directions(data,9),[]);
 }
 assert.match(tierNote([{master:30,xp:28},{master:55,xp:0,cap:80}],2),/21～40.*80%[\s\S]*前档还差 2 点/);
 data.dex.recipes=[];
 assert.deepEqual(directions(data,8),[]);
});
