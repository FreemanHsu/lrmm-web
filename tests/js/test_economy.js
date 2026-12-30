'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakeEconomy,order,available,displayedOffer,canMerge}=require('../../web/src/gameplay/economy.js');
const {appearance}=require('../../web/src/world/view.js');

const stock={name:'HP补充药水',price:'20',qty:2,slot:0,max:999};
const glove={name:'银铃手套',id:'stable-id',price:'1375',slot:6,rare:true,qty:1,max:1};
test('a single remaining potion can merge but individual equipment and timed glasses cannot',()=>{
 assert.equal(canMerge({limit:99},1,1),true);
 for(const def of [undefined,{limit:1},{limit:1,part:'weapon'}])assert.equal(canMerge(def,1,1),false);
 for(const n of [0,-1,1.5,2,NaN])assert.equal(canMerge({limit:99},1,n),false);
});
test('same kind on different shelves retains both prices and skips empty inputs',()=>{
 const result=order([stock,{...stock,slot:1,qty:0},{...stock,slot:3,price:'25',qty:3}]);
 assert.deepEqual(result.lines,[{slot:0,qty:2,price:'20'},{slot:3,qty:3,price:'25'}]);
 assert.equal(result.price,'115');
 assert.equal(order([{...stock,price:'9007199254740993'}]).price,'18014398509481986');
 for(const qty of [NaN,-1,1.1,1000])assert.equal(order([stock,{...stock,qty}]),null);
 assert.equal(order([stock,{...glove,qty:2}]),null);
});
test('open shop draft cannot inherit a new expiry and is unavailable out of range',()=>{
 const old={npc:'57',near:true,quote:'q1',expires:2000};
 const newer={...old,quote:'q2',expires:5000};
 assert.equal(displayedOffer(old,newer,true),old);
 assert.equal(displayedOffer(old,newer,false),newer);
 assert.ok(available(old,1999));
 assert.ok(!available(old,2000));
 const far={...newer,near:false,quote:''};
 assert.ok(!available(displayedOffer(old,far,true),1000));
 assert.equal(displayedOffer(old,{...newer,npc:'84'},true).npc,'84');
});
test('rare sale binds the full batch, item identity and quote to a second click',()=>{
 const ui=Object.create(RemakeEconomy.prototype),calls=[];
 const fields={'rare-sale':{},'sale-details':{},'sell-confirm':{focus(){}}};
 ui.ui={el:id=>fields[id]};
 ui.game={net:{game:(action,body)=>calls.push({action,body})},clockOffset:0};
 ui.game.npcs={authorized:(target,branch)=>target==='shop'&&branch==='sell'};
 ui.service='shop';ui.branch='sell';
 ui.data={shop:{npc:'57',quote:'original',near:true,expires:Date.now()+10000}};
 ui.resetDraft=()=>ui.cancel();
 ui.draft=()=>order([glove,{...stock,id:'potion'}]);
 ui.submit('sell');
 assert.match(fields['sale-details'].textContent,/银铃手套.*HP补充药水.*1415/);
 ui.cancel();
 assert.equal(calls.length,0);
 ui.submit('sell');
 ui.data.shop.quote='rotated';
 ui.submit('sell',true);
 assert.equal(calls.length,0);
 ui.draft=()=>order([{...glove,id:'another'}]);
 ui.submit('sell',true);
 assert.equal(calls.length,0);
 ui.submit('sell',true);
 assert.deepEqual(calls,[{action:'sell',body:{
  npc:'57',quote:'rotated',confirm:true,price:'1375',lines:[{id:'another',slot:6,qty:1,price:'1375'}]
 }}]);
 assert.equal(ui.pending,null);
});
test('one-based bag controls, storage counter and stable instance selection',()=>{
 const ui=Object.create(RemakeEconomy.prototype),calls=[];
 const amounts={'item-slot':80,'item-amount':3,'vault-amount':2,'bank-amount':300};
 ui.ui={el:id=>({valueAsNumber:amounts[id]})};
 ui.selection='bag';ui.service=ui.branch='storage';
 ui.data={storage:{npc:'84',quote:'vault-quote',near:true,expires:Date.now()+10000}};
 ui.game={net:{game:(action,fields)=>calls.push([action,fields])},clockOffset:0};
 let engaged=false;
 ui.game.npcs={authorized:(target,branch)=>engaged&&target==='storage'&&branch==='storage'};
 ui.transfer('deposit','bag',1);ui.bank('in');
 assert.deepEqual(calls,[]);
 engaged=true;
 for(const key of ['split','merge','move','use'])ui.itemAction(key);
 ui.transfer('deposit','bag',3);ui.transfer('withdraw','vault',2);
 ui.bank('out');
 ui.data.storage.near=false;ui.transfer('deposit','bag',3);ui.bank('in');
 const service={npc:'84',quote:'vault-quote'};
 assert.deepEqual(calls,[
  ['split',{target:'bag',slot:79,amount:3}],['merge',{target:'bag',slot:79,amount:3}],
  ['move',{target:'bag',slot:79}],['use',{target:'bag'}],
  ['deposit',{...service,target:'bag',amount:3}],['withdraw',{...service,target:'vault',amount:2}],
  ['bank_out',{...service,amount:300}]
 ]);
});
test('shared avatar only sees the two public equipment slots for all four templates',()=>{
 for(const [type,head] of [8569,10719,5624,605].entries()){
  const player={type,head,weapon:5911+type,armor:5905,game:{bag:['secret']}};
  const view=appearance(player);
  assert.deepEqual(view,{player:{type,color:head},inventory:{equipment:{1:{item:5911+type},3:{item:5905}},pocket:{}},pets_snapshot_complete:true});
  assert.deepEqual(appearance({...player,weapon:0,armor:0}).inventory.equipment,{});
 }
});

test('ordinary upgraded gear requires a second click and identifies pity',()=>{
 const row=order([{...glove,rare:false,upgrade:9,misses:3}]);
 assert.equal(row.rare,true);
 assert.match(row.summary,/银铃手套 \+9 · 连败 3/);
});
