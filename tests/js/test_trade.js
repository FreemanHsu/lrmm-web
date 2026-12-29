'use strict';
const assert=require('node:assert/strict'),test=require('node:test');
const fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/src/social/trade.js','utf8');
class Node{
 constructor(ownerDocument,tag){
  Object.assign(this,{ownerDocument,tag,children:[],dataset:{},attrs:{},value:'',textContent:''});
 }
 set innerHTML(_){throw Error('unsafe HTML')}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this.attrs[k]=v}
 all(){return [this,...this.children.flatMap(n=>n.all())]}
 querySelectorAll(tag){return this.all().filter(n=>n.tag===tag)}
 contains(n){return this.all().includes(n)}
 focus(){this.ownerDocument.activeElement=this}
 click(){if(!this.disabled)return this.onclick()}
 input(value){this.value=value;this.oninput()}
 check(value){this.checked=value;this.onchange()}
}
const item=(id,slot=0,extra={})=>({id,kind:8344,qty:5,slot,...extra});
const pet=(id,slot=0,extra={})=>({id,kind:2,slot,place:'pocket',level:8,xp:750,hp:100,mp:8,max_hp:100,max_mp:12,bonus:1,gear:{id:'',kind:0},...extra});
const side=(id,extra={})=>({character_id:id,name:'玩家'+id,gp:0,items:[],pets:[],locked:false,confirmed:false,...extra});
const expires=Date.now()+60000;
const trade=(extra={})=>({id:'deal-1',phase:'open',self:'1',from:'1',revision:3,expires,sides:[side('1'),side('2')],history:[],note:'',...extra});
const idle=(extra={})=>trade({id:'',phase:'idle',sides:[],revision:0,expires:0,...extra});
test('an open trade has one cancellation beside its deadline, apart from confirmation',async()=>{
 const f=fixture(),body=f.get('body'),cancel=f.get('cancel');
 assert.equal(body.all().filter(n=>n.dataset.action==='cancel').length,1);
 assert.ok(body.children[0].contains(cancel));
 assert.ok(!body.children[0].contains(f.get('confirm')));
 const pending=cancel.click();
 assert.deepEqual(f.calls[0].body,{action:'cancel',key:'deal-1',trade_version:3});
 f.calls[0].resolve();await pending;
});
function world(id='1'){
 return {player:{id,gold:'100',cell:[20,21]},entities:{2:{cell:[23,21]},3:{cell:[24,21]}},game:{
  economy:{bound_gold:40,items:{8344:{name:'药水',description:'恢复 HP'},5917:{name:'银铃手套',rare:true}}},
  bag:[item('pot'),item('bound',1,{bound:true}),item('quest',2,{kind:354}),item('glove',3,{qty:1,kind:5917})],
  pets:{names:{2:'黑球球'},list:[pet('core',0,{petrified:true}),pet('alive',1),pet('geared',2,{gear:{id:'belt'}}),
   pet('starter',3,{bound:true}),pet('kept',4,{protected:true}),pet('team',0,{place:'team'}),pet('stored',0,{place:'vault'})]}}};
}
function fixture(initial=trade(),w=world()){
 const doc={createElement:tag=>new Node(doc,tag)},root=doc.createElement('div'),calls=[],dialogs=[];
 const ctx={RemakeCollection:require('../../web/src/gameplay/collection.js'),confirm:q=>{dialogs.push(q);return true}};
 vm.runInNewContext(source,ctx);
 const ui=ctx.RemakeTrade(root,body=>new Promise((resolve,reject)=>calls.push({body:JSON.parse(JSON.stringify(body)),resolve,reject})));
 const show=(t,scene=w)=>ui.show(t&&{trade:t,world:scene,nearby:[{id:'2',name:'玩家2'},{id:'3',name:'玩家3'}]});
 const get=id=>root.all().find(n=>n.id==='trade-'+id);
 const input=id=>root.querySelectorAll('input').find(n=>n.dataset.id===id);
 const click=id=>get(id).click();
 const text=()=>root.all().map(n=>n.textContent).join(' ');
 show(initial);click('toggle');
 return {ctx,root,show,calls,dialogs,get,input,click,text};
}

test('nearby invitation, acceptance, decline and cancellation use the current server version',async()=>{
 const f=fixture(idle());
 const invites=f.root.querySelectorAll('button').filter(n=>n.dataset.action==='invite');
 assert.equal(invites.length,2);assert.equal(invites[1].disabled,true);
 const task=invites[0].click();invites[0].click();assert.equal(f.calls.length,1);
 assert.deepEqual(f.calls[0].body,{action:'invite',target:'2'});
 f.show(trade({phase:'invited'}));f.calls[0].resolve();await task;
 assert.equal(f.get('accept'),undefined);assert.equal(f.get('cancel').textContent,'撤回邀请');
 f.show(trade({phase:'invited',from:'2'}));
 for(const action of ['accept','cancel']){
  const p=f.click(action),op=f.calls.at(-1);
  assert.deepEqual(op.body,{action,key:'deal-1',trade_version:3});op.resolve();await p;
 }
 f.show(trade({phase:'invited',from:'2',expires:Date.now()-1}));assert.ok(f.get('accept').disabled);
});

test('multi-asset draft sends only free funds and valid inventory, without changing owned values',async()=>{
 const w=world(),before=JSON.stringify(w);
 const f=fixture(trade(),w);
 assert.match(f.text(),/可交易 60 GP/);assert.match(f.text(),/核心 · 黑球球/);
 assert.match(f.text(),/★ 银铃手套/);
 for(const id of ['bound','quest','geared','starter','kept'])assert.ok(f.input(id).disabled);
 for(const id of ['stored','team'])assert.equal(f.input(id),undefined);
 for(const value of ['61','1.25','-1','1e1',' 5','9999999999999999999999']){
  f.get('gp').input(value);assert.ok(f.get('offer').disabled);
 }
 f.get('gp').input('60');f.input('pot').input('6');assert.ok(f.get('offer').disabled);
 f.input('pot').input('2');f.input('glove').input('1');f.input('core').check(true);f.input('alive').check(true);
 f.input('bound').input('1');f.input('starter').check(true);f.input('kept').check(true);
 assert.match(f.text(),/已保护/);
 assert.ok(f.get('lock').disabled);assert.ok(f.get('confirm').disabled);
 const p=f.click('offer');f.click('offer');assert.equal(f.calls.length,1);
 assert.deepEqual(f.calls[0].body,{action:'offer',key:'deal-1',trade_version:3,
  offer:{gp:60,items:[{id:'pot',qty:2},{id:'glove',qty:1}],pets:['core','alive']}});
 f.calls[0].reject(Error('资产已变化'));await p;
 assert.match(f.text(),/资产已变化/);assert.equal(f.get('gp').value,'60');assert.equal(JSON.stringify(w),before);
 w.game.economy.bound_gold=100;f.show(trade());assert.equal(f.get('gp').value,'');
 f.get('gp').input('1');assert.ok(f.get('offer').disabled);
});

test('personal materials and restricted supplies stay out of an offer even if unbound',async()=>{
 const w=world(),restricted=[358,359,360,362,3704,3705,8178,3316,8115];
 for(const kind of restricted){
  w.game.economy.items[kind]={name:'专用物品 '+kind,no_trade:true};
  w.game.bag.push(item(String(kind),w.game.bag.length,{kind,qty:1}));
 }
 w.game.bag.push(item('ring',15,{kind:170,qty:1}),item('bound-ring',16,{kind:170,qty:1,bound:true}));
 const f=fixture(trade(),w);
 for(const id of [...restricted.map(String),'bound-ring']){
  assert.ok(f.input(id).disabled);
  f.input(id).input('1');
 }
 assert.match(f.text(),/禁止交易/);
 assert.match(f.text(),/任务专属/);
 assert.ok(!f.input('ring').disabled);
 f.input('ring').input('1');
 const p=f.click('offer');
 assert.deepEqual(f.calls[0].body.offer.items,[{id:'ring',qty:1}]);
 f.calls[0].resolve();await p;
 w.game.economy.items[170]={no_trade:true};f.show(trade());
 assert.equal(f.input('ring').disabled,true);
});

test('changed quote invalidates old buttons and local edits cannot accidentally confirm submitted terms',async()=>{
 const f=fixture();
 assert.ok(f.get('lock').disabled);
 f.show(trade({revision:4,sides:[side('1'),side('2',{gp:10})]}));
 const lock=f.click('lock');assert.deepEqual(f.calls[0].body,{action:'lock',key:'deal-1',trade_version:4});
 f.calls[0].resolve();await lock;
 const locked=trade({revision:5,sides:[side('1',{locked:true}),side('2',{locked:true,gp:10})]});
 f.show(locked);assert.equal(f.get('confirm').disabled,false);
 const old=f.get('confirm');
 f.get('gp').input('4');assert.ok(old.disabled);assert.equal(f.get('offer').disabled,false);
 f.show(trade({revision:6,sides:[side('1'),side('2',{gp:7})]}));
 assert.equal(f.get('gp').value,'4');f.get('gp').input('');
 f.show(locked);assert.ok(f.get('confirm').disabled);old.click();assert.equal(f.calls.length,1);
 f.show({...locked,revision:7});
 f.ctx.confirm=()=>false;f.click('confirm');assert.equal(f.calls.length,1);
 f.ctx.confirm=()=>true;
 const p=f.click('confirm');f.click('confirm');assert.equal(f.calls.length,2);
 assert.deepEqual(f.calls[1].body,{action:'confirm',key:'deal-1',trade_version:7});
 f.show({...locked,revision:8,sides:[side('1',{confirmed:true,locked:true}),locked.sides[1]]});
 f.calls[1].resolve();await p;assert.ok(f.get('confirm').disabled);
 f.get('gp').input('5');assert.equal(f.get('offer').disabled,false);
});

test('capacity is computed after whole transfers, not partial stacks or presumed merging',()=>{
 const w=world();w.game.bag=Array.from({length:80},(_,i)=>item('i'+i,i));
 w.game.pets.list=Array.from({length:20},(_,i)=>pet('p'+i,i));
 const other=side('2',{items:[item('receive')],pets:[pet('new')]});
 const f=fixture(trade({sides:[side('1',{items:[item('i0',0,{qty:1})],pets:[pet('p0')]}),other]}),w);
 assert.ok(f.get('lock').disabled);assert.match(f.text(),/容量不足/);
 f.show(trade({revision:4,sides:[side('1',{items:[item('i0')],pets:[pet('p0')]}),other]}));
 assert.equal(f.get('lock').disabled,false);assert.match(f.text(),/剩 0 个背包格、0 个口袋格/);
 w.player.gold='4294967295';f.show(trade({revision:5,sides:[side('1'),side('2',{gp:1})]}));
 assert.ok(f.get('lock').disabled);assert.match(f.text(),/容量不足/);
});

test('timed item identity and remaining life are visible in the offer, confirmation and receipt',async()=>{
 const w=world();
 w.game.economy.items[3306]={name:'精确护镜(1阶)',description:'准确 +7'};
 const fresh=item('fresh',4,{kind:3306,qty:1});
 const used=item('used',7,{kind:3306,qty:1,worn_ms:53999900});
 w.game.bag.push(fresh,{...fresh,id:'bound-lens',slot:6,bound:true});
 const sides=[side('1',{locked:true,items:[fresh]}),side('2',{locked:true,items:[used]})];
 const f=fixture(trade({sides}),w);
 const check=text=>{
  assert.match(text,/精确护镜\(1阶\) · 剩余 15:00:00/);
  assert.match(text,/精确护镜\(1阶\) · 剩余 100 毫秒/);
  assert.doesNotMatch(text,/剩余 00:00:01/);
 };
 check(f.text());assert.ok(f.input('bound-lens').disabled);
 const sent=f.click('confirm');
 check(f.dialogs[0]);f.calls[0].resolve();await sent;
 f.show(idle({history:[{id:'deal-1',revision:5,at:1000,sides}]}));
 check(f.text());
});

test('private receipts, old requests, closed trades and character switches stay isolated',async()=>{
 const f=fixture();f.get('gp').input('2');const p=f.click('offer');
 const receipt={id:'deal-1',revision:5,at:1000,sides:[side('1',{gp:5}),side('2',{items:[item('x')]})]};
 f.show(idle({note:'交易完成',history:[receipt,{...receipt,id:'secret',sides:[side('3'),side('4')]}]}));
 f.calls[0].reject(Error('旧错误'));await p;
 assert.match(f.text(),/交易完成/);assert.match(f.text(),/交易号 deal-1/);
 assert.doesNotMatch(f.text(),/secret|旧错误/);
 f.show(trade());assert.equal(f.get('gp'),undefined);
 f.show(trade({id:'deal-2'}));f.get('gp').input('6');const delayed=f.click('offer');
 f.show(null);assert.ok(f.root.hidden);assert.equal(f.get('gp'),undefined);
 f.show(idle({self:'2'}),world('2'));f.calls[1].reject(Error('旧会话'));await delayed;
 assert.doesNotMatch(f.text(),/旧会话|交易号 deal-1/);assert.ok(f.get('panel').hidden);
 f.show(trade({self:'2'}),world('1'));assert.ok(f.root.hidden);
 f.show(trade({sides:[side('2'),side('3')]}));assert.ok(f.root.hidden);
});
