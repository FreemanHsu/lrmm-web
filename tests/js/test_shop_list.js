// Offline, synthetic shop quotes. No connection, credentials or real purchases.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/shop-ui.js','utf8');
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.style={};this.textContent=''}
 set innerHTML(value){throw Error('names must remain text')}
 replaceChildren(...children){this.children=children}
 before(node){this.previous=node}
 after(node){this.next=node}
}
function fixture(){
 const nodes=new Map(),calls=[];let refreshes=0,serial=0;
 const document={
  createElement:tag=>new Element(tag),
  getElementById(id){if(!nodes.has(id))nodes.set(id,new Element('div'));return nodes.get(id)}
 };
 const window={GAME_CATALOG:{items:{299:{name:'药草'},810:{name:'同名商品'},311:{name:'<img>免费商品'}}}};
 vm.runInNewContext(source,{document,window,crypto:{randomUUID:()=>'synthetic-'+(++serial)}});
 const live={ready:true,epoch:7,entryGeneration:3,generation:8,refresh(){refreshes++},
  post(path,body){return new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}))}};
 const npc=id=>({key:'5:'+id,id,kind:5,resource:99,cell:[3,2]});
 const world={map:'067',entities:{'5:7':npc(7),'5:8':npc(8)},player:{entity_id:90,gold:500},inventory:{pocket:{}}};
 const profile=item=>({item,generation:'ordinary-zero-v1',profile_id:'synthetic-'+item,max_count:25});
 const caps={99:{open:true,map:'067',purchase_profiles:{810:profile(810),311:profile(311)}}};
 const row=(slot,resource=810,base_price=50)=>({kind:2,resource,slot,base_price});
 const catalog={request_id:'quote',revision:23,npc:7,resource:99,tax_ratio:100,mode:0,items:[row(3),row(19),row(6,311,0)]};
 const state={world,shop_session:{catalog},shop_capabilities:caps};
 const ui=new window.ShopUI({live});ui.sync(state);
 const node=id=>document.getElementById('shop-'+id);
 const select=i=>node('items').children[i].children[1].onclick();
 const quantity=n=>node('buy-quantity').oninput({target:{value:String(n)}});
 const save=()=>node('buy-cancel').next.onclick();
 const add=(i,n)=>{select(i);quantity(n);save()};
 const box=()=>node('meta').previous;
 const line=i=>box().children[1].children[i].children;
 const confirm=()=>node('buy-confirm').onclick();
 const operation=(status,patch={})=>{
  const {request_id,slot,expected}=calls.filter(c=>c.path==='/api/shop/buy').at(-1).body;
  ui.event({type:'shop_operation',operation:{request_id,status,epoch:7,kind:'shop_purchase',item:expected.resource,
   quantity:expected.quantity,unit_price:expected.base_price,total_price:expected.total,profile_id:expected.profile_id,
   npc_key:'5:7',npc_resource:catalog.resource,catalog_revision:23,catalog_slot:slot,slot:79,...patch}});
 };
 return {ui,live,world,catalog,caps,state,node,select,quantity,save,add,box,line,confirm,calls,operation,get refreshes(){return refreshes}};
}
// The two herb rows on 059 are slots 0 and 29. Only their identities
// are from the static table. Prices and the intervening rows are synthetic.
function herbQuote(secondPrice){
 const f=fixture();
 f.world.map='059';f.world.entities['5:7'].resource=58;
 f.caps[58]={map:'059',open:true,purchase_profiles:{
  299:{item:299,profile_id:'ordinary-299-v1',max_count:999,generation:'ordinary-zero-v1'}
 }};
 f.catalog.resource=58;
 f.catalog.items=Array.from({length:30},(_,slot)=>({
  slot,kind:2,resource:slot===0||slot===29?299:10000+slot,base_price:slot===29?secondPrice:2
 }));
 f.ui.sync(f.state);
 return f;
}
(async()=>{
 for(const secondPrice of [2,7]){
  const f=herbQuote(secondPrice),initial=JSON.stringify(f.world);
  const rows=[[0,2,2],[29,3,secondPrice]];
  for(const [slot,quantity,unit] of rows){
   const label=f.node('items').children[slot].children[0].textContent;
   assert.ok(label.includes('药草 · 基础价格：'+unit+' · 货位 '+(slot+1)));
   f.add(slot,quantity);
  }
  assert.ok(f.box().children[0].textContent.includes('2 行 · 合计 '+(4+3*secondPrice)+' GP'));
  for(const [i,[slot,quantity,unit]] of rows.entries()){
   f.line(i)[0].onclick();f.quantity(quantity+1);
   assert.ok(f.node('confirmation-detail').textContent.includes(
    '货位 '+(slot+1)+' · 药草 · 数量'+(quantity+1)+' · 单价'+unit+' GP · 费用'+(quantity+1)*unit+' GP'));
   const stale=f.node('buy-confirm').onclick;
   f.node('buy-cancel').onclick();assert.equal(f.ui.choice,null);
   f.line(1-i)[0].onclick();const ignored=stale();assert.equal(f.calls.length,0);await ignored;
   assert.equal(f.ui.choice.slot,rows[1-i][0]);assert.equal(f.ui.cart.get(slot).quantity,quantity);
  }
  assert.equal(f.calls.length,0);assert.equal(JSON.stringify(f.world),initial);
  for(const [slot,quantity,unit] of rows.slice().reverse()){
   f.select(slot);
   assert.equal(f.node('buy-quantity').value,String(quantity));
   const request=f.confirm(),call=f.calls.at(-1);
   assert.equal(call.path,'/api/shop/buy');assert.equal(call.body.slot,slot);
   assert.equal(call.body.expected_resource,58);
   assert.deepEqual(JSON.parse(JSON.stringify(call.body.expected)),{
    kind:2,resource:299,base_price:unit,tax_ratio:100,quantity,total:quantity*unit,profile_id:'ordinary-299-v1'
   });
   f.operation('confirmed',{catalog_slot:29-slot});assert.ok(f.ui.purchaseLocked());
   assert.ok(f.ui.cart.has(slot));
   f.operation('confirmed');call.resolve({status:'pending'});await request;
   assert.equal(f.ui.cart.has(slot),false);
   assert.ok(f.node('purchase-status').textContent.includes('货位 '+(slot+1)+' · 药草'));
   if(slot===29)assert.equal(f.ui.cart.get(0).unit,2);
  }
  assert.equal(f.calls.length,2);assert.equal(f.ui.cart.size,0);
  assert.equal(JSON.stringify(f.world),initial,'local intent and receipts never fabricate assets');
 }
 {
  const f=herbQuote(7);f.add(0,2);f.add(29,3);f.line(1)[0].onclick();
  const stale=f.node('buy-confirm').onclick;
  f.catalog.items[29].base_price=9;const ignored=stale();
  assert.equal(f.calls.length,0);await ignored;assert.equal(f.ui.choice,null);
  assert.equal(f.ui.cart.size,1);assert.equal(f.ui.cart.get(0).unit,2);
  f.select(29);assert.match(f.node('confirmation-detail').textContent,/货位 30 · 药草 · 数量1 · 单价9 GP/);
 }
 {
  const f=fixture(),before=JSON.stringify(f.state);
  f.add(0,2);f.add(1,3);f.add(2,1);
  assert.match(f.box().children[0].textContent,/3 行 · 合计 250 GP · 余额 500 GP/);
  assert.match(f.line(0)[0].textContent,/货位 4 · 同名商品 × 2 · 100 GP/);
  assert.match(f.line(1)[0].textContent,/货位 20 · 同名商品 × 3 · 150 GP/);
  assert.match(f.line(2)[0].textContent,/<img>免费商品 × 1 · 0 GP/);
  const [stalePreview,staleRemove]=f.line(1),staleClear=f.box().children[3].onclick;
  stalePreview.onclick();assert.match(f.node('confirmation-detail').textContent,/货位 20 · 同名商品 · 数量3/);
  f.quantity(5);f.node('buy-cancel').onclick();assert.equal(f.ui.cart.get(19).quantity,3);
  f.select(1);assert.equal(f.node('buy-quantity').value,'3');f.quantity(4);f.save();
  assert.match(f.box().children[0].textContent,/3 行 · 合计 300 GP/);
  stalePreview.onclick();staleRemove.onclick();staleClear();assert.equal(f.ui.choice,null);assert.equal(f.ui.cart.size,3);
  f.line(0)[0].onclick();f.line(0)[1].onclick();await f.confirm();assert.equal(f.ui.choice,null);
  f.line(0)[0].onclick();f.box().children[3].onclick();await f.confirm();
  assert.equal(f.box().hidden,true);assert.equal(f.calls.length,0);assert.equal(JSON.stringify(f.state),before);
 }
 {
  const f=fixture();f.add(0,5);f.add(1,6);assert.match(f.box().children[2].textContent,/整单余额不足/);
  f.world.inventory.pocket=Object.fromEntries(Array.from({length:79},(_,slot)=>[slot,{slot}]));
  const preview=f.line(0)[0];f.ui.paint();assert.match(f.box().children[2].textContent,/仅余 1 个空格/);
  assert.equal(f.line(0)[0],preview);preview.onclick();
  for(const value of ['',-1,0,11,'1.1',26,'1e1']){
   f.quantity(value);assert(f.node('buy-cancel').next.disabled);f.save();await f.confirm();assert.equal(f.ui.cart.get(3).quantity,5);
  }
  f.quantity(2);f.world.inventory.pocket[79]={slot:79};await f.confirm();f.save();assert.equal(f.calls.length,0);
  delete f.world.inventory.pocket[79];f.world.player.gold=99;await f.confirm();assert.equal(f.calls.length,0);
 }
 for(const mutate of [
  f=>f.live.epoch++,f=>f.live.generation++,f=>f.live.entryGeneration++,f=>f.world.player.entity_id++,
  f=>f.world.map='057',f=>f.world.entities['5:7']={...f.world.entities['5:7']},
  f=>f.node('list').onchange({target:{value:'5:8'}}),f=>f.catalog.items[0].base_price++,
  f=>f.catalog.items.push({...f.catalog.items[0]}),f=>f.catalog.revision++,f=>f.catalog.tax_ratio=101,
  f=>f.caps[99].purchase_profiles[810].profile_id='changed',f=>f.ui.sync(f.state),
  f=>f.ui.event({type:'shop_session',state:{catalog:f.catalog}}),f=>f.ui.event({type:'phase',phase:'reconnecting'})
 ]){
  const f=fixture();f.add(0,2);const preview=f.line(0)[0];preview.onclick();
  const confirm=f.node('buy-confirm').onclick,save=f.node('buy-cancel').next.onclick;
  mutate(f);await confirm();preview.onclick();save();await f.confirm();
  assert(f.box().hidden);assert.equal(f.ui.choice,null);assert.equal(f.calls.length,0);
 }
 {
  const f=fixture();f.add(0,2);f.add(1,3);f.line(0)[0].onclick();
  const stale=f.node('buy-confirm').onclick;f.quantity(4);await stale();f.line(1)[0].onclick();await stale();assert.equal(f.calls.length,0);
  await f.node('buy-confirm').onclick({detail:2});assert.equal(f.calls.length,0);
  const buy=f.confirm();await f.confirm();assert.equal(f.calls.length,1);
  const {body,path}=f.calls[0];assert.equal(path,'/api/shop/buy');assert.equal(body.slot,19);
  assert.deepEqual(JSON.parse(JSON.stringify(body.expected)),{kind:2,resource:810,base_price:50,tax_ratio:100,quantity:3,total:150,profile_id:'synthetic-810'});
  for(const patch of [{catalog_slot:3},{catalog_revision:1},{npc_key:'5:8'},{npc_resource:12},{epoch:8},{prior_session:true},
    {quantity:2,total_price:100},{unit_price:100,total_price:300},{item:311},{profile_id:'other'},{request_id:'other'}]){
   f.operation('confirmed',patch);assert(f.ui.purchaseLocked());assert.equal(f.ui.cart.size,2);
  }
  f.operation('pending');f.line(0)[0].onclick();f.line(1)[1].onclick();f.box().children[3].onclick();
  assert.equal(f.ui.cart.size,2);assert.equal(f.ui.choice,null);assert(f.line(0)[0].disabled);
  f.operation('confirmed');f.calls[0].reject(Error('late'));await buy;
  assert.match(f.node('purchase-status').textContent,/货位 20/);assert.equal(f.ui.cart.size,1);assert(f.ui.cart.has(3));
  assert.equal(f.calls.length,1);assert.equal(f.refreshes,0);assert(!f.ui.purchaseLocked());
  f.line(0)[0].onclick();const next=f.confirm();
  assert.equal(f.calls[1].body.slot,3);assert.notEqual(f.calls[1].body.request_id,body.request_id);
  f.calls[1].resolve({status:'pending'});await next;assert(f.ui.purchaseLocked());f.operation('confirmed');assert(f.box().hidden);
 }
 for(const outcome of ['conflict','unconfirmed','unknown','rejection','close']){
  const f=fixture();f.add(0,2);f.line(0)[0].onclick();const send=f.node('buy-confirm').onclick,buy=send();
  if(outcome==='close'){
   f.operation('pending');const close=f.ui.close();assert(f.box().hidden);assert(f.ui.purchaseLocked());
   f.calls[1].resolve({});await close;f.operation('confirmed');f.calls[0].resolve({});await buy;
   assert.match(f.node('purchase-status').textContent,/服务器已确认购买/);assert.equal(f.calls[1].path,'/api/shop/close');
  }else if(outcome==='rejection'){
   f.calls[0].reject(Object.assign(Error('拒绝'),{serverRejected:true}));await buy;await send();
   assert(!f.ui.purchaseLocked());assert.equal(f.ui.choice.quantity,2);assert.equal(f.ui.cart.size,1);
  }else{
   if(outcome==='unknown')f.calls[0].reject(Error('offline'));
   else {f.operation(outcome);f.calls[0].resolve({status:'pending'})}
   await buy;f.operation('confirmed',{request_id:'stale'});assert(f.ui.purchaseLocked());
   assert.equal(f.refreshes,Number(outcome==='unknown'));f.line(0)[0].onclick();await f.confirm();assert.equal(f.ui.cart.size,1);
  }
  assert.equal(f.calls.filter(c=>c.path==='/api/shop/buy').length,1);
 }
 console.log('Shop list: local drafts, duplicate slots, quote and preview invalidation, isolated receipts and recovery passed');
})().catch(error=>{console.error(error);process.exitCode=1});
