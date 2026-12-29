'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakePets}=require('../../web/src/gameplay/pets.js');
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

test('review shows exact slots and price, reversed and consumed pairs never submit',()=>{
 const {ui,calls}=sample();
 ui.reverse();ui.mix(false);ui.mix(true);assert.deepEqual(calls,[]);
 ui.reverse();ui.mix(false);
 assert.match(ui.review.textContent,/主 · 口袋5 · 苏夫来克.*-2%\n副 · 口袋16 · 黑暗守护犬.*5%\n→ 伊夫来克.*绑定\n主系合成 1 次.*\n技艺 4.*800 GP.*15%\n.*200 GP/);
 ui.mix(true);ui.mix(true);
 assert.deepEqual(calls,[['pet_mix',{target:'a',other:'b',amount:1500,price:'800',confirm:true}]]);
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
