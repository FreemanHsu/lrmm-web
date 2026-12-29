'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {RemakeEconomy,targets,stockName,displayedOffer,itemInfo,ticketText}=require('../../web/src/gameplay/economy.js');

function fixture(){
 const calls=[],notes=[],nodes={};
 const ui=Object.create(RemakeEconomy.prototype);
 const dose=(stat,amount)=>({name:'药水',usable:true,limit:999,sell:'3',medicine:{stat,amount,delay_ms:250}});
 const items={4368:dose('hp',60),4376:dose('mp',20),8344:{name:'药水',usable:true},434:{name:'复活卷'},
  8115:{name:'复活卷',no_trade:true},8593:{name:'回城卷',usable:true},431:{name:'回城卷',usable:true},
  806:{name:'染发剂',dye_color:8569,usable:true},807:{name:'染发剂',dye_color:23017,usable:true},
  8178:{name:'通行证',no_trade:true}};
 const p={id:'first',kind:2,place:'team',slot:0,hp:18,mp:9,max_hp:20,max_mp:10,effective_mp:5,effective_max_mp:5};
 const core={...p,id:'core',slot:10,place:'pocket',petrified:true};
 const list=[p,{...p,id:'second',slot:1},{...p,id:'dead',slot:2,hp:0},core,{...core,id:'stored',place:'vault'},
  {...core,id:'alive',slot:9,petrified:false}];
 const bag=[4368,4376,8344,434,8115,8593,431,806,807,8178,4368].map((kind,slot)=>({
  id:'item'+slot,kind,slot,qty:[4368,4376,8115].includes(kind)?3:1,bound:kind===8115}));
 bag[9].expires_at=1010;
 const e={items,medicine_ready:{},vault:[{...bag[9],id:'stored-ticket'}]};
 const w={map:'057',player:{id:'human',type:0,head:8569,name:'猎人',stats:{hp:10,mp:20},cell:[91,109]},
  game:{version:2,max_hp:10,max_mp:30,pets:{list,names:{2:'黑球球'}},economy:e,bag}};
 const desk={session:'active',end(){}};
 const net={connected:true,contact:{revision:7},generation:1,state:{ready:true,epoch:3,entry_generation:2,world:w},
  game:(...args)=>calls.push(args),gameNote:msg=>notes.push(msg)};
 ui.game={w,net,npcs:{desk,authorized:()=>true},adventure:{assist:{manual(){}}},world:{}};
 ui.service='storage';ui.version=2;ui.now=()=>1000;
 ui.ui={el:id=>nodes[id]??={},set:(n,text)=>n.textContent=text};
 ui.review={showModal(){this.open=true},close(){this.open=false}};
 ui.reviewConfirm={};ui.reviewCancel={focus(){}};ui.dyes={};
 ui.images=[0,1].map(()=>({removeAttribute(){delete this.src}}));
 return {ui,w,bag,p,core,e,net,nodes,calls,notes};
}
test('medicine details show a single target and dose, keeping cooldown, cost and ownership visible',()=>{
 assert.equal(itemInfo({kind:170},{description:'放在背包中向莫纳斯办理传送，每次 500 GP，保留戒指',limit:1,sell:'0'},0),
  '放在背包，向莫纳斯支付 500 GP 传送。保留戒指。背包或仓库已有时，额外的戒指需手动拾取 · 不可出售');
 const potion={description:'恢复 240 HP · 主人或出战宠物，满值确认后仍消耗',limit:999,sell:'12',
  medicine:{stat:'hp',amount:240,delay_ms:441}};
 assert.equal(itemInfo({kind:4370,bound:true},potion,0),
  '主人或出战宠 · HP +240 · 同号共用间隔 441 毫秒 · 满值确认后仍消耗 · 堆叠上限 999 · 回收 12 GP · 绑定');
 const instant={...potion,description:'恢复 65535 MP · 主人或出战宠物，满值确认后仍消耗',sell:'0',no_trade:true,
  medicine:{stat:'mp',amount:65535,delay_ms:0}};
 assert.equal(itemInfo({kind:3705},instant,0),
  '主人或出战宠 · MP +65535 · 无冷却 · 满值确认后仍消耗 · 堆叠上限 999 · 不可出售 · 禁止交易');
 assert.equal(itemInfo({kind:8344},{description:'恢复 60 HP',sell:'5',limit:999},0),'恢复 60 HP · 堆叠上限 999 · 回收 5 GP');
});
test('bag use spends the selected stack on one particular living companion, respecting projected caps',()=>{
 const {ui,w,bag,calls,nodes}=fixture();
 assert.deepEqual(targets(w,bag[0]).map(r=>r.id),['hero','first','second']);
 assert.deepEqual(targets(w,bag[4]).map(r=>r.id),['core']);
 for(const to of ['stored','core','dead','unknown'])ui.useItem('item0',to);
 assert.deepEqual(calls,[]);
 ui.useItem('item10','second');
 ui.useItem('item1','first');
 assert.match(nodes['item-review-detail'].textContent,/出战1 黑球球 · MP 5\/5 已满/);
 assert.deepEqual(calls,[['pet_hp',{target:'second',other:'item10'}]]);
 ui.confirmItem();ui.confirmItem();
 assert.deepEqual(calls[1],['pet_mp',{target:'first',other:'item1',confirm:true}]);
 assert.equal(calls.length,2);
});
test('shared cooldown is by kind, including other stacks and pets; the boundary is inclusive',()=>{
 const {ui,calls,notes,e}=fixture();
 e.medicine_ready[4368]=1001;
 ui.useItem('item10','first');ui.useItem('item0','hero');
 assert.deepEqual(calls,[]);
 assert.match(notes[0],/还需 1 毫秒/);
 ui.useItem('item1','hero');
 ui.now=()=>1001;
 ui.useItem('item0','hero');ui.closeReview();ui.confirmItem();
 assert.deepEqual(calls,[['use',{target:'item1'}]]);
 ui.useItem('item10','hero');ui.confirmItem();
 assert.deepEqual(calls[1],['use',{target:'item10',confirm:true}]);
});
test('the bound scroll reviews an exact petrified pocket instance including a full-health core',()=>{
 const {ui,core,calls,nodes}=fixture();
 core.hp=core.max_hp;
 for(const target of ['first','dead','alive','stored','hero',''])ui.useItem('item4',target);
 assert.equal(ui.pendingItem,undefined);
 ui.useItem('item4','core');
 assert.match(nodes['item-review-detail'].textContent,/口袋11 黑球球[\s\S]*使用后宠物也将绑定/);
 core.place='vault';ui.confirmItem();
 assert.deepEqual(calls,[]);
 core.place='pocket';
 ui.useItem('item4','core');ui.confirmItem();
 assert.deepEqual(calls,[['pet_scroll',{target:'core',other:'item4'}]]);
});
test('the shortcut picker follows live vitals, cancels stale slots and asks before wasting a full dose',()=>{
 const {ui,calls,p,w}=fixture();
 ui.ui.make=(_tag,_id,textContent)=>({textContent,dataset:{},style:{},append(...rows){this.lastChild=rows.at(-1)},setAttribute(){}});
 ui.targetGrid={replaceChildren(...nodes){this.children=nodes}};
 ui.targetPicker={showModal(){this.open=true},close(){this.open=false}};ui.targetCancel={focus(){}};
 ui.chooseMedicine('item0');
 const old=ui.targetGrid.children[1];
 assert.equal(old.dataset.id,'first');
 assert.equal(ui.targetGrid.children.length,3);
 p.hp=19;w.game.version++;ui.version++;ui.syncPicker();
 assert.match(old.lastChild.textContent,/19\/20/);
 p.id='other';ui.syncPicker();
 assert.equal(ui.targetPicker.open,false);
 ui.chooseMedicine('item0');old.onclick();
 assert.deepEqual(calls,[]);
 ui.targetGrid.children[0].onclick();assert.equal(ui.review.open,true);
 ui.confirmItem();
 assert.deepEqual(calls,[['use',{target:'item0',confirm:true}]]);
});
test('old supplies and home scroll keep the old single-click action and are distinct from special versions',()=>{
 const {ui,bag,e,calls,nodes}=fixture();
 for(const [a,b] of [[0,2],[3,4],[5,6]])
  assert.notEqual(stockName(bag[a],e.items[bag[a].kind]),stockName(bag[b],e.items[bag[b].kind]));
 ui.useItem('item2','hero');ui.useItem('item6','hero');
 ui.useItem('item5','hero');
 assert.match(nodes['item-review-detail'].textContent,/057（91,110）/);
 assert.deepEqual(calls,[['use',{target:'item2'}],['use',{target:'item6'}]]);
 ui.confirmItem();
 assert.deepEqual(calls[2],['use',{target:'item5',confirm:true}]);
});
test('changing the owner, session, roster, stack, status or receipt invalidates a pending use',()=>{
 for(const mutate of [f=>f.net.generation++,f=>f.net.state.epoch++,f=>f.net.state.entry_generation++,
    f=>f.w.player.id='next',f=>f.w.game.version++,f=>f.net.state.ready=false,f=>f.net.busy=true,
    f=>f.net.gameOp={id:'x'},f=>f.p.id='another',f=>f.p.slot=2,f=>f.p.effective_mp=3,
    f=>f.bag[1].qty--,f=>f.bag[1].kind=4368,f=>f.bag[1].slot++,f=>f.bag[1].id='replacement']){
  const f=fixture();
  f.ui.useItem('item1','first');mutate(f);f.ui.confirmItem();
  assert.deepEqual(f.calls,[]);
 }
});
test('dye preview needs both decoded portraits, displays the current hue and never submits a color number',()=>{
 const {ui,calls,nodes,w}=fixture();
 ui.useItem('item7','hero');
 assert.match(nodes['item-review-detail'].textContent,/发色相同，仍会消耗一瓶/);
 ui.confirmItem();assert.deepEqual(calls,[]);
 const late=ui.images[0].onload;
 ui.closeReview();
 assert.equal(nodes['item-review-detail'].textContent,'');
 assert.ok(ui.images.every(x=>!x.src));
 ui.useItem('item8','hero');
 assert.match(ui.images[0].src,/type0-head8569-rgb565/);
 assert.match(ui.images[1].src,/type0-head23017-rgb565/);
 const decode=image=>{image.complete=true;image.naturalWidth=41;image.onload()};
 decode(ui.images[0]);late();ui.confirmItem();
 assert.deepEqual(calls,[]);
 decode(ui.images[1]);ui.confirmItem();
 assert.equal(nodes['item-review-detail'].textContent,'');
 assert.deepEqual(calls,[['use',{target:'item8',confirm:true}]]);
 assert.equal(w.player.head,8569);
});
test('the open quantity dialog crosses the deadline without clearing or retargeting a ticket',()=>{
 const {ui,e,calls,nodes}=fixture(),item=e.vault[0];
 ui.vaultExpire={hidden:true};
 ui.amountAction={pass:{item,title:'取出废墟通行证',withdraw:true}};
 ui.updatePass();
 assert.match(nodes['npc-quantity-name'].textContent,/剩余 00:00:01/);
 assert.equal(ui.vaultExpire.hidden,true);
 ui.now=()=>item.expires_at;
 ui.updatePass();
 assert.match(nodes['npc-quantity-name'].textContent,/已过期/);
 assert.equal(ui.vaultExpire.hidden,false);
 assert.equal(ui.amountAction.ticket,item.id);
 ui.amountAction.pass.withdraw=false;
 ui.updatePass();
 assert.equal(ui.vaultExpire.hidden,true);
 assert.equal(ui.amountAction.ticket,null);
 assert.deepEqual(calls,[]);
});
test('a ticket runs down in storage, only an expired reviewed instance can be cleared',()=>{
 const {ui,bag,net,calls,nodes}=fixture();
 assert.match(ticketText(bag[9],1000),/剩余 00:00:01/);
 ui.useItem('item9','');ui.confirmItem();
 ui.now=()=>1010;
 ui.useItem('stored-ticket','',true);
 assert.match(nodes['item-review-detail'].textContent,/仓库[\s\S]*已过期/);
 net.contact.revision++;ui.confirmItem();assert.deepEqual(calls,[]);
 ui.useItem('stored-ticket','',true);ui.confirmItem();
 ui.service=null;ui.useItem('item9','');ui.confirmItem();
 assert.deepEqual(calls,[['expire_item',{target:'stored-ticket',confirm:true}],['expire_item',{target:'item9',confirm:true}]]);
});
test('a new map or shelf invalidates a draft even with the same counter number',()=>{
 const old={near:true,npc:'57',map:'057',cell:[100,104],lines:[{slot:62,kind:4366,price:'7'}]};
 for(const patch of [{map:'059'},{cell:[99,104]},{lines:[{slot:62,kind:4366,price:'8'}]}]){
  const next={...old,...patch};
  assert.equal(displayedOffer(old,next,true),next);
 }
 const necklace={name:'奇卡项链',description:'项链',stats:[0,0,6,0,0,0],level:5,part:'necklace',sell:'16'};
 assert.match(itemInfo({kind:5910},necklace,0),/准确 \+6.*Lv\.5.*回收 16 GP/);
 assert.match(itemInfo({kind:8178,expires_at:3000},{sell:'0',no_trade:true},0),/剩余.*不可出售.*禁止交易/);
});
