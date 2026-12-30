'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const story=require('../../web/src/gameplay/story.js');
const {roster,lines,Conversations}=require('../../web/src/gameplay/npc.js');
const pack={people:{210:{sprite:5},251:{sprite:30},263:{sprite:24},250:{sprite:24},206:{sprite:5},
 248:{sprite:3},320:{sprite:79},215:{sprite:48},295:{sprite:23}}};
function row(id,state=0,origin='story'){
 return {map:'057',cell:[163,89],npc:'德比',id,state,origin,title:'任务'+id,objective:'目标',reward:'0 GP'};
}
function site(id,person,mode='start',extra={}){
 return {id,person,cell:[163,89],stand:[160,92],key:'story:'+id+':'+person,mode,label:'问候 '+id,name:'德比',near:true,
  pages:[{text:'第一段',answer:'继续'},{text:'第二段',answer:'好的'}],...extra};
}
function world(tasks,sites){
 return {player:{id:'A',cell:[160,92]},motion:{moving:false},map:'057',game:{
  quests:{rows:tasks},story:sites,bag:[],version:1,economy:{items:{},vault:[]},pets:{list:[]}}};
}

test('shared actors keep the old keys first and new quests never create sprite-1 placeholders',()=>{
 const w=world([row(1,0,'shared'),row(3)],[site(1,210),site(3,210)]);
 const derby=roster(w,pack).filter(p=>p.cell[0]===163);
 assert.equal(derby.length,1);
 assert.deepEqual([derby[0].resource,derby[0].sprite],[210,5]);
 assert.deepEqual(lines(derby[0],w).map(r=>[r.key,r.branch]),
  [['quest:1','intro2'],['story:1:210','page1'],['story:3:210','page1']]);
 const t=world([row(2,0,'shared'),row(104,0,'shared')],[site(2,251),site(104,263)]);
 t.map='017';
 for(const [i,q] of t.game.quests.rows.entries())Object.assign(q,{map:'017',cell:[33,i?138:134],npc:i?'埃克特':'神树'});
 Object.assign(t.game.story[0],{cell:[125,87],stand:[128,84],name:'神树'});
 Object.assign(t.game.story[1],{cell:[202,164],stand:[205,161],name:'埃克特'});
 const persons=roster(t,pack);
 assert.deepEqual(persons.map(p=>[p.key,p.sprite,p.services[0].point]),[
  ['quest:2',1,[33,134]],['quest:104',1,[33,138]],['story:2:251',30,[128,84]],['story:104:263',24,[205,161]]]);
 const b=world([row(138,2,'shared'),row(139,2,'shared'),row(140)],[site(140,250)]);
 b.game.quests.rows.forEach(q=>Object.assign(q,{cell:[70,151],npc:'贝乐'}));
 b.game.story[0].cell=[70,151];
 const person=roster(b,pack).find(p=>p.resource===250);
 assert.deepEqual(lines(person,b).map(l=>l.key),['quest:138','quest:139','story:140:250']);
});

test('every page has a single answer, look and unsupported actions cannot be billed',()=>{
 const a=site(0,295,'look'),w=world([], [a]);
 assert.deepEqual(story.options(a,'page1'),{text:'第一段',answer:'继续',next:'page2'});
 assert.equal(story.options(a,'page2').next,'look');
 for(const wrong of ['page0','page3','page01','step','look','page1x',''])assert.equal(story.options(a,wrong),null);
 for(const mode of ['look','start','finish','step'])assert.equal(story.quote(w,a.key,mode),undefined);
});

test('preview distinguishes consumption, evidence, issued boxes and one-time notes',()=>{
 for(const [id,who,branch,match]of [
  [1,210,'finish',/验留 声音的起源/],[2,251,'start',/扣除 声音的起源/],
  [2,251,'finish',/扣除 恢复之叶/],[3,210,'finish',/苹果[\s\S]+梨[\s\S]+葡萄/],
  [4,266,'finish',/扣除 口琴/],[5,270,'finish',/验留 黄金鸟雕像/],
  [6,259,'finish',/金梳子[\s\S]+黄金鸟雕像[\s\S]+席拉的戒指/],[7,319,'finish',/精灵的手套/],
  [104,263,'finish',/验留 祝福项链/],[105,220,'finish',/验留 女神的腰带/],[106,217,'finish',/验留 精灵的戒指/],
  [132,207,'finish',/控制装置固定板 ×6/],[133,207,'finish',/输入装置 ×2/],
  [138,250,'start',/先接取.*Lv10/],[139,250,'finish',/莱皮恩的皮 ×10/],[140,250,'finish',/熟的香柚 ×10/],
  [142,250,'start',/领取被封印的箱子/],[142,311,'finish',/扣除 被封印的箱子/],
  [144,248,'finish',/扣除 变种大嘴怪的样品/],[145,206,'start',/领取水果箱子/],[145,205,'finish',/扣除 水果箱子/]
 ]){
  const s=site(id,who,branch),w=world([row(id,Number(branch==='finish'))],[s]);
  w.game.economy.vault=[{kind:4423,qty:1}];
  const plan=story.quote(w,s.key,branch);
  assert.match(plan.text,match);
  if(id===145&&branch==='finish')assert.match(plan.text,/仓 1 · 请取出/);
  assert.deepEqual(plan.order,{target:String(id),npc:s.key,confirm:true});
  assert.equal(plan.action,'quest_'+branch);
 }
 for(const [id,who,step] of [[2,251,'ask'],[141,268,'read']]){
  const s=site(id,who,'step',{step}),w=world([row(id,id===2?2:1)],[s]);
  assert.deepEqual(story.quote(w,s.key,'step').order,{target:String(id),npc:s.key,confirm:true,key:step});
  assert.equal(story.quote(w,s.key,'step',{returning:true}),undefined);
 }
});

test('stored wrong fruit can cap a draw, but returning fruit still affects the bag only',()=>{
 const s=site(140,320,'step',{step:'pick'}),w=world([row(140,1)],[s]),g=w.game;
 const review=returning=>story.quote(w,s.key,'step',{returning});
 for(const kind of [4419,4420]){
  g.bag=[];g.economy.vault=[{kind,qty:100}];
  assert.match(review(false).blocked,/已达 100 枚。请从仓库取出/);
  assert.match(review(false).text,/仓内未熟/);
  assert.match(review(true).blocked,/背包中没有/);
  g.economy.vault[0].qty=99;
  assert.equal(review(false).blocked,'');
  g.bag.push({kind,qty:1});
  assert.match(review(false).blocked,/先归还背包/);
  assert.equal(review(true).blocked,'');
  assert.equal(review(true).order.key,'return');
  assert.equal(g.economy.vault[0].qty,99);
 }
});

function pet(id,kind=61,slot=0){
 return {id,slot,kind,place:'pocket',petrified:true,origin:'核心',bound:true,level:9};
}
test('143 allows an explicit choice, 109 counts living and protected duplicates but excludes storage',()=>{
 const s=site(143,248,'finish'),w=world([row(143,1)],[s]);
 const a=pet('a'),b=pet('b',61,4);
 w.game.pets.list=[b,a];
 const offer=()=>story.quote(w,s.key,'finish',{pet:'b'});
 assert.ok(story.quote(w,s.key,'finish').blocked);
 assert.deepEqual(offer().order,{target:'143',npc:s.key,confirm:true,key:'b',slot:4});
 assert.match(offer().text,/口袋 5.*绑定[\s\S]+个体 b/);
 const original=offer().stamp;
 for(const delta of [{slot:8},{level:10},{bound:false},{protected:true},{place:'vault'},{place:'team'},
  {origin:'合成'},{petrified:false},{gear:{kind:1330}},{id:'other'}]){
  w.game.pets.list=[a,{...b,...delta}];
  assert.notEqual(offer().stamp,original);
  if(delta.level||delta.slot||'bound'in delta)continue;
  assert.ok(offer().blocked);
 }
 const f=site(109,215,'finish'),u=world([row(109,1)],[f]);
 const first=pet('dragon',29);
 const exchange=()=>story.quote(u,f.key,'finish',{pet:first.id});
 for(const d of [{petrified:false},{protected:true},{gear:{kind:3306}}]){
  u.game.pets.list=[first,{...pet('same',29,1),...d}];
  assert.match(exchange().blocked,/只能有一只/);
 }
 u.game.pets.list=[first,{...pet('stored',29),place:'vault'}];
 assert.equal(exchange().blocked,'');
 assert.deepEqual(exchange().order,{target:'109',npc:f.key,confirm:true,key:'dragon',slot:0});
});

function fixture(t,id,who,mode,extra={}){
 const old={document:global.document,Option:global.Option,RemakeStory:global.RemakeStory,NPC_ASSETS:global.NPC_ASSETS};
 class Node{
  constructor(text='',value=''){this.dataset={};this.children=[];this.textContent=text;this.value=value}
  replaceChildren(...v){this.children=v}
  append(...v){this.children.push(...v)}
  add(v){this.append(v)}
  setAttribute(){}
  contains(child){return this.children.includes(child)}
  click(){if(!this.disabled)return this.onclick()}
 }
 Object.assign(global,{document:{createElement:()=>new Node()},Option:Node,RemakeStory:story,NPC_ASSETS:pack});
 t.after(()=>{for(const [k,v]of Object.entries(old))if(v===undefined)delete global[k];else global[k]=v});
 const s=site(id,who,mode,extra);
 const tasks=id?[row(id,mode==='start'?0:1)]:[];
 if(who===210)tasks.unshift(row(1,0,'shared'));
 const w=world(tasks,[s]),calls=[],orders=[];
 let revision=0;
 const net={connected:true,gameOp:{},async npc(action,target,branch=''){
  calls.push([action,target,branch]);
  if(action==='close'){this.contact=null;return}
  return this.contact={target,branch,near:s.near,revision:++revision,expires:Date.now()+120000};
 },async game(...order){orders.push(order);return {version:w.game.version+1,result:'已确认'}}};
 const d=new Conversations({net,w,economy:{},clockOffset:0,world:{canvas:{}},approach:n=>calls.push(['walk',n.cell])});
 d.desk={session:true,open(){},close(){},all:new Map()};
 d.row={shell:{}};d.text=new Node();d.options=new Node();
 d.tell=msg=>{d.message=msg};
 const control=id=>d.options.children.find(n=>n.id==='story-'+id);
 const click=branch=>d.options.children.find(n=>n.dataset.target===s.key&&n.dataset.branch===branch).click();
 async function open(){await d.talk(d.provider(s.key))}
 async function review(){await open();await click('page1');await click('page2');await click(mode)}
 return {w,d,s,calls,orders,net,control,click,open,review};
}

test('the messenger reopens the exact key at Derby, walks all pages and can decline before payment',async t=>{
 const {d,s,calls,orders,control,open,click}=fixture(t,3,210,'start');
 await open();
 assert.equal(calls[0][1],'quest:1');
 await click('page1');
 assert.equal(d.text.textContent,'第一段');
 await click('page2');
 assert.equal(d.text.textContent,'第二段');
 await click('start');
 assert.deepEqual(calls.slice(1),[
  ['open',s.key,''],['choose',s.key,'page1'],['choose',s.key,'page2'],['choose',s.key,'start']]);
 const stale=control('submit');
 assert.equal(d.options.children[0],control('warning'));
 assert.equal(d.options.children[1],stale);
 control('cancel').click();
 await stale.click();
 assert.equal(calls.at(-1)[0],'close');assert.equal(orders.length,0);
});

test('a distant actor offers an approach, a retrospective can be read but never paid',async t=>{
 const a=fixture(t,0,295,'look');
 await a.review();
 assert.equal(a.d.text.textContent,'第二段');assert.ok(!a.control('submit'));
 a.control('cancel').click();assert.equal(a.orders.length,0);
 const b=fixture(t,145,206,'start',{near:false,stand:[157,92]});
 await b.review();
 assert.ok(!b.control('submit'));
 b.control('approach').click();
 assert.deepEqual(b.calls.at(-1),['walk',[157,92]]);
 assert.equal(b.orders.length,0);
});

test('explicit rejection offers a safe exit but never retries or leaves a payable control',async t=>{
 const f=fixture(t,145,206,'start');
 await f.review();
 let tries=0;
 f.net.game=async()=>{tries++;f.net.gameOp.note='背包已满。'};
 const b=f.control('submit');
 await b.click();await b.click();
 assert.equal(tries,1);
 assert.equal(f.d.text.children[0].textContent,'背包已满。');
 assert.ok(!f.control('submit'));
 f.control('cancel').click();
 assert.equal(f.d.owner,null);
});

test('second core confirmation checks the same actor, exact instance and same slot',async t=>{
 const f=fixture(t,143,248,'finish'),p=pet('own');
 f.w.game.pets.list=[p];
 const select=async()=>{
  await f.review();
  assert.ok(f.control('submit').disabled);
  const list=f.d.text.children[0].children[0];
  list.value=p.id;list.onchange();
  f.control('submit').click();
  assert.equal(f.orders.length,0);
  return f.control('confirm');
 };
 const cancel=await select();
 f.control('cancel').click();await cancel.click();
 const stale=await select();p.slot++;
 await stale.click();assert.equal(f.orders.length,0);
 const valid=await select();
 await Promise.all([valid.click(),valid.click()]);
 assert.deepEqual(f.orders,[['quest_finish',{target:'143',npc:f.s.key,confirm:true,key:'own',slot:1}]]);
 assert.equal(f.d.owner,null);
});

test('fruit picks wait for both receipt and projection; backpack plus vault stops at ten, only wrong fruit is returned',async t=>{
 const f=fixture(t,140,320,'step',{step:'pick'});
 const g=f.w.game;
 g.bag=[{kind:4421,qty:7},{kind:4419,qty:4}],g.economy.vault=[{kind:4421,qty:2},{kind:4420,qty:5}];
 await f.review();
 const b=f.control('submit');
 await b.click();await b.click();f.d.sync();
 assert.equal(f.orders.length,1);assert.ok(b.disabled);
 g.bag[0].qty=8;g.version++;f.d.sync();
 assert.ok(f.control('submit').disabled);
 assert.deepEqual(story.fruit(f.w),{ripe:{bag:8,vault:2},other:[4,0],full:true,text:'熟的香柚 #4421 ×8（仓 2） · 需要 10 · 交付前请从仓库取出\n未熟 ×4　熟透 ×0\n仓内未熟 ×0　熟透 ×5'});
 f.control('return').click();assert.equal(f.orders.length,1);
 assert.equal(f.d.options.children[1],f.control('warning'));
 assert.equal(f.control('warning').textContent.split('\n').length,2);
 assert.equal(f.d.options.children[2],f.control('confirm'));
 f.control('back').click();f.control('return').click();
 await f.control('confirm').click();
 assert.deepEqual(f.orders.map(([a,o])=>[a,o.key]),[['quest_step','pick'],['quest_step','return']]);
 g.bag.splice(1);g.version++;f.d.sync();
 assert.equal(f.control('return').disabled,true);
});
