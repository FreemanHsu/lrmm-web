'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakePets,mixSummary,trainingSummary,combatOdds,comparison}=require('../../web/src/gameplay/pets.js');
const {lineage}=require('../../web/src/gameplay/collection.js');

function sample(){
 const ui=Object.create(RemakePets.prototype),calls=[];
 const pets=[{id:'a',place:'pocket',slot:4,kind:268,level:70,hp:19,iv:-2,bonus:1},
  {id:'b',place:'pocket',slot:15,kind:264,level:71,hp:17,iv:5,bound:true,bonus:0}];
 ui.version=6;ui.list={value:'a'};ui.main={value:''};ui.sub={value:''};ui.review={};
 ui.data={names:{268:'苏夫来克',264:'黑暗守护犬',281:'伊夫来克',195:'隐藏条目'},list:pets,near:true,
  dex:{pets:[{kind:268,core_pity:35}],recipes:[{main:268,sub:264,kind:281}]},
  techniques:[{},{},{},{xp:0}],previews:[{main:'a',sub:'b',kind:281,level:80,allowed:true,cost:800,chance:15,rate_bp:1500,tier:4,retry_cost:200,bound:true,misses:0,bonus:1,mix_count:1,
   heritage:{average:70,main_percent:75,sub_percent:75,training:7,support:3,limit:105},train_main:81,train_sub:81,train_both:81}]};
 const net={connected:true,state:{ready:true,world:{game:{version:6},player:{id:'5'}},epoch:1,entry_generation:2},
  game:(...args)=>calls.push(args)};
 ui.game={net,npcs:{authorized:()=>true},world:{canvas:{dataset:{}}}};
 const controls={'pet-confirm':{focus(){}},'pet-review':{}};
 ui.ui={el:k=>controls[k]};ui.paint=()=>{};
 ui.asParent(ui.main);ui.list.value='b';ui.asParent(ui.sub);
 return {ui,net,calls};
}

test('training stops at the actual parent cap even when the owner projection is lower',()=>{
 for(const [a,b,kind,start,birth,capped] of [[330,424,297,158,196,1],[363,418,429,154,193,0]]){
  for(let i=0;i<4;i++){
   const {ui}=sample(),r=ui.data.previews[0];
   ui.data.list.forEach((p,j)=>Object.assign(p,{kind:[a,b][j],level:j===capped?200:start+i,effective_level:8}));
   r.kind=kind;r.level=birth+Math.floor(i/2);r.heritage.limit=birth+2;
   const n=2-i%2,solo=capped?'主':'副';
   r.train_main=r.level+(capped&&n===1?1:0);r.train_sub=r.level+(!capped&&n===1?1:0);
   r.train_both=r.level+(n===1?1:0);
   r.training={rank:7,mp:22,owner_required:r.level-2,next_level:{main:capped?n:0,sub:capped?0:n,both:n},
    next_rank:{main:0,sub:0,both:0}};
   const lines=mixSummary(ui.data,r).split('\n');
   assert.equal(lines.find(x=>x.startsWith('出生下一级')),'出生下一级 ≥ Lv.'+(r.level+1)+'　'+solo+'+'+n+'级');
   assert.equal(lines.find(x=>x.startsWith('升一级后再合')),'升一级后再合　'+solo+' Lv.'+r.train_both);
  }
 }
});

test('a joint projection never adds more than the remaining levels on either parent',()=>{
 const r={level:180,training:{rank:7,mp:20,owner_required:178,next_level:{main:0,sub:3,both:2},
  next_rank:{main:0,sub:0,both:0}}};
 assert.match(trainingSummary(r,1,20).join('\n'),/副\+3级 \/ 同练（主\+1级、副\+2级）/);
});

test('review shows exact slots and price, reversed and consumed pairs never submit',()=>{
 const {ui,calls}=sample();
 ui.reverse();ui.mix(false);ui.mix(true);assert.deepEqual(calls,[]);
 ui.reverse();ui.mix(false);
 assert.match(ui.review.textContent,/主 · 口袋5 · 苏夫来克.*-2%\n副 · 口袋16 · 黑暗守护犬.*5%\n→ 伊夫来克.*绑定\n主系合成 1 次.*\n技艺 4.*800 GP.*15%\n.*200 GP/);
 ui.mix(true);ui.mix(true);
 assert.deepEqual(calls,[['pet_mix',{target:'a',other:'b',amount:1500,price:'800',confirm:true}]]);
});

function withBook(){
 const f=sample(),{ui,net}=f;
 ui.game.w=net.state.world;
 ui.game.w.game.bag=[{kind:3316,id:'first',slot:1,qty:1},{kind:3316,id:'second',slot:8,qty:1,bound:true}];
 ui.book={value:'second'};
 const recipe=ui.data.previews[0];
 Object.assign(recipe,{book_rate_bp:1950,bound:false});
 return {...f,recipe,bag:ui.game.w.game.bag};
}
test('mix book review binds one instance, the actual chance and inherited protection against trading',()=>{
 const {ui,recipe,calls}=withBook();
 assert.match(mixSummary(ui.data,ui.quote(recipe)),/成功率 19\.5%[\s\S]*产物绑定/);
 ui.mix(false);
 assert.match(ui.review.textContent,/产物绑定[\s\S]*19\.5%[\s\S]*格 9[\s\S]*失败重试仍继承绑定/);
 ui.mix(true);ui.mix(true);
 assert.deepEqual(calls,[['pet_mix',{target:'a',other:'b',price:'800',amount:1950,confirm:true,key:'second'}]]);
 assert.equal(recipe.bound,false);
 assert.equal(recipe.rate_bp,1500);
});
test('misses, capped rates and changed book selections cannot spend a book or fall back to a regular mix',()=>{
 for(const edit of [f=>f.ui.book.value='first',f=>f.ui.book.value='',f=>f.bag.pop(),
     f=>f.bag[1].kind=8115,f=>f.bag[1].slot=17,f=>f.bag[1].bound=false,
     f=>f.recipe.misses=1,f=>f.recipe.guaranteed=true,f=>f.recipe.book_rate_bp=0,
     f=>f.recipe.rate_bp=10000,f=>f.recipe.book_rate_bp=10001]){
  const f=withBook();
  f.ui.mix(false);edit(f);f.ui.mix(true);
  assert.deepEqual(f.calls,[]);
 }
 const {ui,recipe,calls}=withBook();
 Object.assign(recipe,{rate_bp:8100,book_rate_bp:10000});
 ui.mix(false);ui.mix(true);
 assert.equal(calls[0][1].amount,10000);
});
test('an owned book never changes the ordinary path without a selection',()=>{
 const {ui,calls}=withBook();
 ui.book.value='';
 ui.mix(false);ui.mix(true);
 assert.deepEqual(calls,[['pet_mix',{target:'a',other:'b',price:'800',amount:1500,confirm:true}]]);
});

test('a dialog cannot confirm across a reconnect, entry, character or ledger revision',()=>{
 for(const invalidate of [n=>n.generation=5,n=>n.contact={revision:4},n=>n.connected=false,n=>n.busy=true,n=>n.state.epoch++,
    n=>n.state.entry_generation++,n=>n.state.world.player.id='6',n=>n.state.world.game.version++]){
  const {ui,net,calls}=sample();
  ui.mix(false);invalidate(net);ui.mix(true);
  assert.equal(ui.review.textContent,'');assert.deepEqual(calls,[]);
 }
});

test('lineage is limited to the discovered recipe directions and private current roster',()=>{
 const {ui}=sample();
 assert.match(lineage(ui.data,268),/主 苏夫来克 \+ 副 黑暗守护犬 → 伊夫来克\n当前持有 1 只\n口袋5 .*成长 -2%/);
 assert.doesNotMatch(lineage(ui.data,195),/隐藏条目/);
 ui.data.dex.recipes=[];
 assert.doesNotMatch(lineage(ui.data,268),/黑暗守护犬|伊夫来克/);
});

test('the classic XP readback stays contiguous when showing binding alongside equipment',()=>{
 const {ui}=sample(),nodes={};
 ui.cards=[];ui.slot={validity:{},value:''};
 ui.game.w={map:'057',player:{gold:'800'},game:{bag:[]}};
 Object.assign(ui.selected(),{xp:82,next_xp:98});
 ui.ui={el:k=>nodes[k]??={setAttribute(){}},set:(n,t)=>n.textContent=t};
 RemakePets.prototype.paint.call(ui);
 assert.match(nodes['pet-vitals'].textContent,/实际 Lv.71 · 经验 82\/98\n有效 Lv.71/);
 assert.match(nodes['pet-vitals'].textContent,/未穿腰带 · 绑定/);
 assert.match(nodes['pet-preview'].textContent,/均级 70 \+ 培养 7 = 77 · 基础补足 3/);
 assert.match(nodes['pet-preview'].textContent,/升级还需经验.*副 16/);
});

test('T care resolves a chosen stack and pet, resetting choices when the patient changes',()=>{
 const {ui}=sample(),uses=[];
 const [p,q]=ui.data.list;
 p.place='team';p.protected=true;
 const items={4368:{name:'HP药',medicine:{stat:'hp',amount:60}},8115:{name:'复活卷'}};
 const bag=[4368,4368,8344,434,8115].map((kind,slot)=>({id:'item'+slot,kind,qty:1,slot}));
 ui.game.w={game:{bag,economy:{items}}};
 ui.game.economy={useItem:(...args)=>uses.push(args)};
 ui.supply={value:'',replaceChildren(...options){this.options=options}};
 ui.ui.make=()=>({dataset:{}});
 ui.supplyRow={};
 const select=pet=>{ui.list.value=pet.id;ui.syncSupplies(ui.game.w.game,pet)};
 select(p);
 assert.deepEqual(ui.supply.options.map(o=>o.value),['','item0','item1']);
 ui.supply.value='item1';ui.administer();
 assert.deepEqual(uses,[['item1',p.id]]);
 ui.list.value=q.id;ui.administer();assert.equal(uses.length,1);
 select(q);assert.ok(ui.supplyRow.hidden);
 q.petrified=true;select(q);
 assert.deepEqual(ui.supply.options.map(o=>o.value),['','item4']);
 assert.equal(ui.supply.value,'');
 ui.supply.value='item4';ui.administer();
 assert.deepEqual(uses[1],['item4',q.id]);
 q.place='vault';ui.administer();assert.equal(uses.length,2);
 q.place='pocket';bag.pop();ui.administer();assert.equal(uses.length,2);
});

test('a paid revival sends the displayed fee and needs the caretaker branch',()=>{
 const {ui,calls}=sample();
 const p=ui.selected();
 ui.data.revive_cost=30;
 ui.act('revive');
 p.hp=0;ui.game.npcs.authorized=()=>false;
 ui.act('revive');
 ui.game.npcs.authorized=(key,branch)=>key==='pet'&&branch==='pet';
 ui.data.near=false;ui.act('revive');
 ui.data.near=true;ui.act('revive');
 assert.deepEqual(calls,[['pet_revive',{target:'b',price:'30'}]]);
});

test('active service and exact projected training remain required through confirmation',()=>{
 const {ui,calls}=sample();
 ui.mix(false);ui.data.previews[0].train_both++;ui.mix(true);
 ui.mix(false);ui.game.npcs.authorized=()=>false;ui.mix(true);
 assert.deepEqual(calls,[]);
});

test('protecting either parent invalidates an open review and manual parent selection',()=>{
 for(const i of [0,1]){
  const {ui,calls}=sample();
  ui.mix(false);ui.data.list[i].protected=true;ui.mix(true);
  assert.deepEqual(calls,[]);
  ui.main.value=ui.sub.value='';
  ui.list.value=ui.data.list[i].id;
  ui.asParent(ui.main);ui.asParent(ui.sub);
  assert.deepEqual([ui.main.value,ui.sub.value],['','']);
 }
});

test('estimates use live enemy levels, clamp both rolls and keep raw attributes distinct',()=>{
 const p={attributes:{aim:7,dex:4}},m={level:1,hp:15};
 for(const target of [null,{...m,hp:0},{...m,state:'dead'}])assert.deepEqual(combatOdds(p,target),{});
 assert.deepEqual(combatOdds(p,m),{hit:96,dodge:10});
 assert.deepEqual(combatOdds(p,{...m,level:3}),{hit:94,dodge:8});
 assert.deepEqual(combatOdds(p,{...m,level:100}),{hit:55,dodge:2});
 assert.deepEqual(combatOdds({attributes:{aim:120,dex:120}},m),{hit:98,dodge:45});
});

test('comparison keeps owner projection separate from actual vitals and binding from protection',()=>{
 const {ui}=sample(),[a,b]=ui.data.list;
 for(const p of [a,b])Object.assign(p,{max_hp:80,mp:23,max_mp:30,state:'存活',
  attributes:{power:19,dex:4,aim:7,luck:3,base:8,spread:2,armor:5,reach:2,cooldown_ms:1250}});
 Object.assign(a,{effective_level:8,effective_hp:9,effective_max_hp:34,effective_mp:9,effective_max_mp:12,protected:true});
 const rows=comparison(ui.data,a,b,{level:1,hp:15});
 const values=key=>rows.find(row=>row[0]===key).slice(1);
 assert.deepEqual(values('限制'),['保护 · 未绑定','未保护 · 绑定']);
 assert.deepEqual(values('实际/有效'),['70 / 8','71 / 71']);
 assert.deepEqual(values('解限主人'),['Lv.68','已解限']);
 assert.deepEqual(values('实际 HP'),['19/80','17/80']);
 assert.deepEqual(values('出战 HP'),['9/34','17/80']);
 assert.deepEqual(values('出战 MP'),['9/12','23/30']);
 assert.deepEqual(values('命中/回避'),['96% / 10%','96% / 10%']);
 assert.deepEqual(comparison(ui.data,a,{...a}),[]);
});

test('the first reachable birth level and rank are quoted separately and expire on change',()=>{
 const {ui,calls}=sample(),r=ui.data.previews[0];
 const t=r.training={rank:2,owner_required:27,mp:10,next_mp:16,
  next_level:{main:2,sub:0,both:1},next_rank:{main:2,sub:0,both:1}};
 r.level=29;r.effective_level=8;
 const lines=trainingSummary(r).join('\n');
 assert.match(lines,/天赋 2 阶 · 10 MP · 主人 Lv.27/);
 assert.match(lines,/出生下一级 ≥ Lv.30.*主\+2级 \/ 双亲各\+1级/);
 assert.match(lines,/升阶 Lv.30 · 16 MP/);
 assert.doesNotMatch(lines,/副\+0/);
 ui.mix(false);
 assert.match(ui.review.textContent,/实际 Lv.29 · 有效 Lv.8/);
 assert.match(ui.review.textContent,/主人 Lv.27/);
 t.next_level.both++;ui.mix(true);assert.deepEqual(calls,[]);
 t.next_rank=t.next_level={main:0,sub:0,both:0};t.next_mp=0;
 assert.match(trainingSummary(r).join('\n'),/合成后再练至 Lv.30/);
 t.rank=7;r.level=r.heritage.limit;
 assert.match(trainingSummary(r).join('\n'),/已满阶/);
 assert.doesNotMatch(trainingSummary(r).join('\n'),/升阶|下一级|\+0级/);
});
