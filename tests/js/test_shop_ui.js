const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/shop-ui.js','utf8');
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.textContent='';this.disabled=false;this.hidden=false}
 set innerHTML(v){throw Error('HTML parser forbidden')}
 replaceChildren(...nodes){this.children=nodes}
}
const capabilities=()=>({90:{open:true,map:'057',name:'普通道具商人'},66:{open:true,map:'111',name:'杂货商人'}});
const empty=()=>({catalog:null,pending:null,uncertain:false});
const npc=(resource=90)=>({key:'5:7',id:7,kind:5,resource,cell:[100,104]});
const world=()=>({map:'057',entities:{'5:7':npc()},player:{gold:4172224935},skill_operation:null,inventory:{pocket:{},equipment:{}}});
const catalog=(id='catalog-1',items=[{slot:0,kind:2,resource:3704,base_price:10000}])=>({npc:7,resource:90,mode:0,tax_ratio:50,items,revision:1,request_id:id});
function fixture(){
 const nodes=new Map(),created=[],calls=[];let serial=0,refreshes=0;
 const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element('div'));return nodes.get(id)},createElement(tag){created.push(tag);return new Element(tag)}};
 const win={GAME_CATALOG:{items:{3704:{name:'HP药水'}}}},context=vm.createContext({window:win,document,crypto:{randomUUID:()=>`uuid-${++serial}`}});
 vm.runInContext(source,context);
 const live={ready:true,epoch:9,motion:new Map(),post(path,body){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});calls.push({path,body,resolve,reject});return promise},refresh(){refreshes++}};
 const ui=new win.ShopUI({live});ui.sync({world:world(),shop_capabilities:capabilities(),shop_session:empty()});
 const node=id=>nodes.get('shop-'+id),select=()=>node('list').onchange({target:{value:'5:7'}});
 const event=(state,result)=>ui.event({type:'shop_session',state,result});
 return {ui,live,calls,node,nodes,created,win,select,event,get refreshes(){return refreshes}};
}
const buyCap=()=>({item:806,quantity:1,base_price:100,tax_ratio:100,total:100});
const buyCatalog=(id='buy-catalog')=>({...catalog(id,[{slot:0,kind:2,resource:806,base_price:100},{slot:13,kind:2,resource:806,base_price:100},{slot:14,kind:2,resource:807,base_price:100}]),resource:66,tax_ratio:100});
function buyFixture(){
 const f=fixture(),w=world(),caps=capabilities();w.map='111';w.entities['5:7']=npc(66);w.inventory={pocket:{2:{slot:2,item:123,count:1}},equipment:{}};caps[66].buy_one=buyCap();
 f.win.GAME_CATALOG.items[806]={name:'原名染色药'};f.ui.sync({world:w,shop_capabilities:caps,shop_session:{...empty(),catalog:buyCatalog()}});f.select();
 f.choose=(index=0)=>f.node('items').children[index].children.find(n=>n.tag==='button').onclick();
 f.operation=(status,id=f.calls.find(c=>c.path==='/api/shop/buy-one')?.body.request_id||'snapshot-buy',extra={})=>f.ui.event({type:'shop_operation',operation:{kind:'shop_buy_one',item:806,quantity:1,total_price:100,slot:13,status,request_id:id,epoch:f.live.epoch,...extra}});
 return f;
}
// Synthetic stacking capability exercises the generic contract; it is NOT a production approval for 3704.
function ordinaryFixture(){
 const f=fixture(),w=world(),caps=capabilities();
 caps[90].purchase_profiles={'3704':{profile_id:'TEST-ONLY-stack-v1',item:3704,max_count:20,generation:'ordinary-zero-v1'}};
 w.player.gold=10000;w.inventory={pocket:{2:{slot:2,item:3704,count:3,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}}};
 const d={...catalog('ordinary-catalog',[{slot:3,kind:2,resource:3704,base_price:125},{slot:8,kind:2,resource:3704,base_price:200}]),tax_ratio:100};
 f.ui.sync({world:w,shop_capabilities:caps,shop_session:{...empty(),catalog:d}});f.select();
 f.choose=(index=0)=>f.node('items').children[index].children.find(n=>n.tag==='button').onclick();
 f.quantity=value=>f.node('buy-quantity').oninput({target:{value:String(value)}});
 f.operation=(status,id=f.calls.find(c=>c.path==='/api/shop/buy')?.body.request_id||'snapshot-ordinary',extra={})=>f.ui.event({type:'shop_operation',operation:{kind:'shop_purchase',item:3704,quantity:4,unit_price:125,total_price:500,profile_id:'TEST-ONLY-stack-v1',slot:3,status,request_id:id,epoch:f.live.epoch,...extra}});
 return f;
}
function zeroFixture(){
 const f=ordinaryFixture();
 f.ui.capabilities[90].purchase_profiles={'311':{profile_id:'TEST-ONLY-zero-311',item:311,max_count:999,generation:'ordinary-zero-v1'}};
 f.ui.world.player.gold=0;f.ui.flow.catalog.items=[{slot:3,kind:2,resource:311,base_price:0}];
 f.win.GAME_CATALOG.items[311]={name:'弓师之情'};f.ui.paint();
 const operation=f.operation;f.operation=(status,id,extra={})=>operation(status,id,{item:311,quantity:3,unit_price:0,total_price:0,profile_id:'TEST-ONLY-zero-311',...extra});
 return f;
}
const rejected=()=>Object.assign(Error('范围不足'),{serverRejected:true});
let groups=0;async function check(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await check('market rows stay read-only beside the Kelly potion, even with stale capabilities',async()=>{
  const f=fixture(),w=world();w.entities['5:7']=npc(57);
  w.quests_snapshot_complete=true;w.quests={169:1};
  const items=[80,386,8019].map((resource,i)=>({slot:19+i,kind:2,resource,base_price:[100,250,500000][i]}));
  const profiles={};
  for(const {resource:item} of items)profiles[item]={item,profile_id:'ordinary-'+item+'-v1',max_count:1,generation:'ordinary-zero-v1'};
  const d={...catalog('market',items),resource:57,tax_ratio:100};
  const caps={57:{open:true,map:'057',name:'特殊道具商人',purchase_profiles:profiles}};
  f.ui.sync({world:w,shop_capabilities:caps,shop_session:{...empty(),catalog:d}});
  for(const item of items.slice(0,2)){
   const row=f.node('items').children[item.slot-19];
   assert.match(row.textContent,/仅可查看报价/);
   assert.equal(row.children.length,0);
   assert.equal(f.ui.purchaseProfile(d,item),null);
   assert.equal(f.ui.buyCapability(d,item),false);
  }
  assert.equal(f.ui.buyReason(d,items[2]),'');
  assert.equal(f.calls.length,0);
 });
 await check('Kelly potion depends on a live quest, one merchant and an empty potion count',async()=>{
  const f=fixture(),w=world(),item={slot:21,kind:2,resource:8019,base_price:500000};
  w.entities['5:7']=npc(57);
  const profile={item:8019,profile_id:'ordinary-8019-v1',max_count:1,generation:'ordinary-zero-v1'};
  const caps={57:{open:true,map:'057',name:'特殊道具商人',purchase_profiles:{8019:profile}}};
  const d={...catalog('potion',[item]),resource:57,tax_ratio:100};
  f.ui.sync({world:w,shop_capabilities:caps,shop_session:{...empty(),catalog:d}});
  assert.match(f.ui.buyReason(d,item),/第一阶段/);
  w.quests_snapshot_complete=true;w.quests={169:1};
  assert.equal(f.ui.buyReason(d,item),'');
  assert.match(f.ui.buyReason(d,{...item,base_price:1}),/报价/);
  w.inventory.pocket[42]={item:8019,count:1};
  assert.match(f.ui.buyReason(d,item),/已有药水/);
  delete w.inventory.pocket[42];w.quests[169]=2;
  assert.match(f.ui.buyReason(d,item),/第一阶段/);
  assert.equal(f.calls.length,0);
 });
 await check('potion hints require unique live capability, count actual stacks and never consume',async()=>{
  const f=ordinaryFixture(),p={item:3704,target:3,quantity:1,stat:'hp',stat_index:10,amount:65535};
  const label=()=>f.node('items').children[0].children[0].textContent;
  f.ui.world.consumable_capabilities={profiles:[p]};
  f.ui.world.inventory.pocket[3]={...f.ui.world.inventory.pocket[2],slot:3,count:2};
  f.ui.paint();assert.match(label(),/每份最多恢复 65535 HP · 背包 5/);
  f.ui.world.consumable_capabilities.profiles.push(p);f.ui.paint();assert.doesNotMatch(label(),/恢复/);
  f.ui.world.consumable_capabilities.profiles=[{...p,target:1}];f.ui.paint();assert.doesNotMatch(label(),/恢复/);
  assert.equal(f.calls.length,0);
 });
 await check('supply filter uses equipment rules and keeps duplicate service slots and fresh quotes',async()=>{
  const f=fixture(),w=world();w.entities['5:7']=npc(33);w.player.level=12;w.player.type=3;
  const profiles={},wear={};
  for(const [item,level] of [[189,0],[209,0],[211,12],[212,22],[213,32]]){
   profiles[item]={profile_id:'ordinary-'+item+'-v1',item,max_count:1,generation:'ordinary-zero-v1',wear_level:level};
   if(item!==213)wear[item]={item,ordinary:true,can_equip_type:item!==189,required_level:level};
  }
  const caps={33:{open:true,map:'057',name:'武器装备商人',purchase_profiles:profiles}};
  const rows=[189,212,209,211,213,211].map((resource,slot)=>({slot,resource,kind:2,base_price:5000+slot}));
  const d={...catalog('starter',rows),resource:33,tax_ratio:100};
  f.ui.sync({world:w,shop_capabilities:caps,equipment_capabilities:{items:wear},shop_session:{...empty(),catalog:d}});f.select();
  const label=i=>f.node('items').children[i].children[0].textContent;
  const choose=i=>f.node('items').children[i].children[1].onclick();
  assert.match(label(0),/职业不符/);assert.match(label(1),/等级不足/);assert.match(label(2),/无等级要求/);
  assert.match(label(4),/暂不支持穿戴/);const stale=f.node('items').children[0].children[1];
  choose(1);assert(f.ui.choice);f.node('meta').children[1].onclick();assert.equal(f.ui.choice,null);
  stale.onclick();assert.equal(f.ui.choice,null);assert.equal(f.calls.length,0);
  assert.equal(f.node('items').children.length,3);assert.match(label(2),/货位 6/);
  choose(2);assert.match(f.node('confirmation-detail').textContent,/Lv12/);
  assert.doesNotMatch(f.node('confirmation-detail').textContent,/暂不支持穿戴/);
  const request=f.ui.confirmBuy(),call=f.calls[0];assert.equal(call.path,'/api/shop/buy');
  assert.equal(call.body.slot,5);assert.equal(call.body.expected_resource,33);
  assert.equal(call.body.expected.resource,211);assert.equal(call.body.expected.total,5005);
  call.resolve({status:'pending'});await request;assert.equal(f.calls.length,1);
 });
 await check('town gear wear level and merchant switch invalidate purchase choice',async()=>{
  const f=fixture(),w=world();w.map='060';w.entities['5:7']=npc(30);w.entities['5:8']={...npc(12),id:8,key:'5:8'};
  const caps={30:{open:true,map:'060',name:'防具商人',purchase_profiles:{6035:{profile_id:'ordinary-6035-v1',item:6035,max_count:1,generation:'ordinary-zero-v1',wear_level:90}}},12:{open:true,map:'060',name:'武器商人'}};
  const d={...catalog('town',[{slot:0,kind:2,resource:6035,base_price:731}]),resource:30,tax_ratio:100};
  f.ui.sync({world:w,shop_capabilities:caps,shop_session:{...empty(),catalog:d}});f.select();
  f.node('items').children[0].children.find(n=>n.tag==='button').onclick();
  assert.match(f.node('confirmation-detail').textContent,/Lv90/);
  f.node('list').onchange({target:{value:'5:8'}});assert(f.node('catalog').hidden);
  await f.ui.confirmBuy();assert.equal(f.calls.length,0);
 });
 await check('read-only catalog uses literal original fields, kinds, empty rows and u32',async()=>{
  const f=fixture();f.select();assert.equal(f.calls.length,0);assert.equal(f.node('open').disabled,false);
  const opening=f.node('open').onclick(),call=f.calls[0];
  assert.equal(call.path,'/api/shop/open');assert.deepEqual(JSON.parse(JSON.stringify(call.body)),{epoch:9,request_id:'uuid-1',npc_key:'5:7',expected_resource:90});
  call.resolve({status:'pending'});await opening;assert.equal(f.node('open').disabled,true);assert.equal(f.node('catalog').hidden,true);
  const d=catalog('uuid-1',[{slot:0,kind:2,resource:3704,base_price:10000},{slot:1,kind:2,resource:4294967295,base_price:4294967295},{slot:2,kind:255,resource:3704,base_price:0}]);
  const before=JSON.stringify(d);f.event({...empty(),catalog:d},{request_id:'uuid-1',status:'received'});
  assert.equal(f.node('catalog').hidden,false);assert.match(f.node('meta').textContent,/税率（服务器原值）：50/);
  const rows=f.node('items').children.map(n=>n.textContent);
  assert.match(rows[0],/HP药水 · 基础价格：10000/);assert.match(rows[1],/未知物品 4294967295.*4294967295/);assert.match(rows[2],/未知类型 255/);assert.doesNotMatch(rows[2],/HP药水/);assert.equal(JSON.stringify(d),before);
  assert.doesNotMatch(f.node('meta').textContent+rows.join(' '),/mode|revision|base_price|tax_ratio|kind|resource/);
  assert.match(rows[2],/未知类型 255 · 资源 3704/);
  d.items.push({...d.items[0],slot:29});f.ui.paint();
  const repeated=f.node('items').children.map(n=>n.textContent);
  assert.match(repeated[0],/货位 1 /);assert.match(repeated[3],/货位 30 /);
  assert.equal(repeated[1],rows[1]);assert.equal(repeated[2],rows[2]);
  d.items=[];f.ui.paint();assert.equal(f.node('items').children[0].textContent,'服务器返回空目录。');
  assert.ok(f.created.every(tag=>['option','div'].includes(tag)));assert.equal(f.ui.world.player.gold,4172224935);
 });
 await check('explicit rejection preserves choice; new intention uses a new UUID',async()=>{
  const f=fixture();f.select();const first=f.ui.open();f.calls[0].reject(rejected());await first;
  assert.equal(f.node('status').textContent,'范围不足');assert.equal(f.node('open').disabled,false);assert.equal(f.refreshes,0);
  const second=f.ui.open();assert.notEqual(f.calls[1].body.request_id,f.calls[0].body.request_id);f.calls[1].reject(rejected());await second;
 });
 await check('unknown network result refreshes state once and never resends',async()=>{
  const f=fixture();f.select();const p=f.ui.open();f.calls[0].reject(Error('network'));await p;
  assert.equal(f.refreshes,1);assert.equal(f.node('open').disabled,true);await f.ui.open();assert.equal(f.calls.length,1);assert.match(f.node('status').textContent,/不会自动重发/);
 });
 await check('SSE received or closed wins over late HTTP success and rejection',async()=>{
  for(const status of ['received','closed'])for(const fail of [false,true]){
   const f=fixture();f.select();const p=f.ui.open(),id=f.calls[0].body.request_id;
   f.event({...empty(),catalog:status==='received'?catalog(id):null},{request_id:id,status});const note=f.node('status').textContent;
   fail?f.calls[0].reject(Error('late')):f.calls[0].resolve({status:'unconfirmed'});await p;
   assert.equal(f.node('status').textContent,note);assert.equal(f.refreshes,0);assert.equal(f.node('catalog').hidden,status==='closed');
  }
 });
 await check('close pending hides window and retains lock; late reply cannot reopen',async()=>{
  const f=fixture();f.select();const p=f.ui.open(),id=f.calls[0].body.request_id;
  f.event({...empty(),pending:{npc:7,resource:90,request_id:id,status:'pending',closed:false}},{request_id:id,status:'pending'});
  assert.equal(f.node('close').disabled,false);const close=f.node('close').onclick();assert.equal(f.calls[1].path,'/api/shop/close');assert.equal(f.calls[1].body.request_id,id);
  assert.equal(f.node('catalog').hidden,true);assert.equal(f.node('open').disabled,true);
  f.event({...empty(),pending:{npc:7,resource:90,request_id:id,status:'pending',closed:true}});
  f.calls[1].resolve({closed:true});await close;f.calls[0].reject(Error('late open'));await p;
  assert.equal(f.node('open').disabled,true);f.event(empty(),{request_id:id,status:'closed'});
  assert.equal(f.node('catalog').hidden,true);assert.equal(f.node('open').disabled,false);assert.equal(f.refreshes,0);
  assert.deepEqual(f.calls.map(c=>c.path),['/api/shop/open','/api/shop/close']);
 });
 await check('closing replacement B before its pending SSE targets B and cannot reopen A or B',async()=>{
  for(const lateReply of ['received','closed']){
   const f=fixture();f.select();f.event({...empty(),catalog:catalog('A')},{request_id:'A',status:'received'});
   const opening=f.node('open').onclick(),id=f.calls[0].body.request_id;
   assert.notEqual(id,'A');assert.equal(f.node('catalog').hidden,true,'old A is hidden while replacement B is being requested');assert.equal(f.node('close').disabled,false);
   const closing=f.node('close').onclick();
   assert.equal(f.calls[1].path,'/api/shop/close');assert.equal(f.calls[1].body.request_id,id,'close must address the new local request before its SSE arrives');
   assert.equal(f.node('catalog').hidden,true);assert.equal(f.node('open').disabled,true);
   f.event({...empty(),pending:{npc:7,resource:90,request_id:id,status:'pending',closed:false}},{request_id:id,status:'pending'});
   assert.equal(f.node('catalog').hidden,true);assert.equal(f.node('open').disabled,true);
   f.event({...empty(),catalog:lateReply==='received'?catalog(id):null},{request_id:id,status:lateReply});
   assert.equal(f.node('catalog').hidden,true,'a response already queued before close cannot reopen the window');
   f.event(empty());f.calls[1].resolve({closed:true});await closing;f.calls[0].resolve({status:'pending'});await opening;
   assert.equal(f.node('catalog').hidden,true);assert.equal(f.node('open').disabled,false);assert.equal(f.refreshes,0);
   assert.deepEqual(f.calls.map(c=>c.path),['/api/shop/open','/api/shop/close']);
  }
 });
 await check('catalog close is hidden immediately and late HTTP cannot replace new state',async()=>{
  const f=fixture();f.event({...empty(),catalog:catalog()},{request_id:'catalog-1',status:'received'});
  const p=f.ui.close();assert.equal(f.node('catalog').hidden,true);
  f.event(empty());const message=f.node('status').textContent;f.calls[0].reject(Error('late close'));await p;
  assert.equal(f.node('status').textContent,message);assert.equal(f.refreshes,0);
 });
 await check('close rejection restores catalog; unknown close only refreshes state',async()=>{
  for(const explicit of [true,false]){
   const f=fixture();f.event({...empty(),catalog:catalog()});const p=f.ui.close();
   f.calls[0].reject(explicit?rejected():Error('network close'));await p;
   assert.equal(f.refreshes,explicit?0:1);assert.equal(f.node('catalog').hidden,!explicit);
   assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/shop/close');
  }
 });
 await check('refresh failure stays locked without repeating catalog or close',async()=>{
  const f=fixture();f.live.refresh=()=>{throw Error('refresh failed')};f.select();const p=f.ui.open();f.calls[0].reject(Error('network'));await p;
  assert.match(f.node('status').textContent,/刷新未完成/);await f.ui.open();assert.equal(f.calls.length,1);assert.equal(f.node('open').disabled,true);
 });
 await check('new authoritative state supersedes stale HTTP from another request',async()=>{
  const f=fixture();f.select();const p=f.ui.open();f.event({...empty(),catalog:catalog('another-tab')},{request_id:'another-tab',status:'received'});
  const note=f.node('status').textContent;f.calls[0].reject(rejected());await p;
  assert.equal(f.node('status').textContent,note);assert.equal(f.node('catalog').hidden,false);assert.equal(f.ui.flow.catalog.request_id,'another-tab');assert.equal(f.refreshes,0);
 });
 await check('old position-resync success or error cannot change replacement snapshot',async()=>{
  for(const fail of [true,false]){
   const f=fixture();f.live.motion.set(0,{position_requires_resync:true});f.select();const p=f.ui.open();
   f.ui.sync({world:world(),shop_capabilities:capabilities(),shop_session:{...empty(),catalog:catalog('replacement')}});const note=f.node('status').textContent;
   fail?f.calls[0].reject(Error('stale resync')):f.calls[0].resolve({});await p;
   assert.equal(f.node('status').textContent,note);assert.equal(f.node('catalog').hidden,false);assert.equal(f.refreshes,0);
  }
 });
 await check('epoch changes, non-online clear, same-epoch snapshot replacement isolate HTTP',async()=>{
  for(const fail of [false,true])for(const replace of ['epoch','snapshot','offline']){
   const f=fixture();f.select();const p=f.ui.open();
   if(replace==='epoch')f.live.epoch++;
   if(replace==='offline')f.ui.event({type:'phase',phase:'offline'});
   else f.ui.sync({world:world(),shop_capabilities:capabilities(),shop_session:{...empty(),catalog:catalog('new')}});
   const note=f.node('status').textContent;fail?f.calls[0].reject(Error('stale')):f.calls[0].resolve({status:'unconfirmed'});await p;
   assert.equal(f.refreshes,0);assert.equal(f.node('status').textContent,note);assert.equal(f.node('catalog').hidden,replace==='offline');assert.equal(f.ui.selected,null);
  }
 });
 await check('old HTTP finally cannot unlock a newer local request',async()=>{
  const f=fixture();f.select();const old=f.ui.open();f.ui.sync({world:world(),shop_capabilities:capabilities(),shop_session:empty()});f.select();const next=f.ui.open();
  f.calls[0].reject(Error('old'));await old;assert.equal(f.node('open').disabled,true);f.calls[1].reject(rejected());await next;assert.equal(f.node('open').disabled,false);
 });
 await check('NPC removal or replacement invalidates immediately without an ACK or close',async()=>{
  for(const replacement of [null,npc(91),{...npc(),kind:4}]){
   const f=fixture();f.select();f.event({...empty(),catalog:catalog()});
   if(replacement)f.ui.world.entities['5:7']=replacement;else delete f.ui.world.entities['5:7'];
   f.ui.event({type:replacement?'entity':'entity_removed',key:'5:7',entity:replacement});
   assert.equal(f.ui.selected,null);assert.equal(f.node('catalog').hidden,true);assert.equal(f.calls.length,0);assert.equal(f.ui.receipts.size,0);
   f.ui.world.entities['5:7']=npc();f.ui.event({type:'entity',entity:npc()});assert.equal(f.node('catalog').hidden,true);
  }
 });
 await check('only supported map/resource/kind can open; choice and idle close send nothing',async()=>{
  for(const mutation of [w=>w.map='112',w=>w.entities['5:7'].resource=91,w=>w.entities['5:7'].kind=4,w=>w.entities['5:7'].id=64]){
   const f=fixture();mutation(f.ui.world);f.select();await f.ui.open();await f.ui.close();assert.equal(f.calls.length,0);assert.equal(f.node('open').disabled,true);
  }
 });
 await check('combat-tainted position performs only resync then requires a fresh selection',async()=>{
  const f=fixture();f.live.motion.set(0,{position_requires_resync:true});f.select();const p=f.ui.open();assert.equal(f.calls[0].path,'/api/resync');assert.deepEqual(Object.keys(f.calls[0].body),['epoch']);
  f.calls[0].resolve({});await p;assert.equal(f.ui.selected,null);await f.ui.open();assert.equal(f.calls.length,1);
 });
 await check('hostile item names and server errors remain text, never DOM source',async()=>{
  const f=fixture(),text='<img src=x onerror=alert(1)>@<script>bad()</script>&amp;';f.win.GAME_CATALOG.items[3704].name=text;
  f.event({...empty(),catalog:catalog()});assert.ok(f.node('items').children[0].textContent.includes(text));assert.ok(f.created.every(tag=>tag==='option'||tag==='div'));
  f.select();const p=f.ui.open();f.calls[0].reject(Object.assign(Error(text),{serverRejected:true}));await p;assert.equal(f.node('status').textContent,text);
  assert.equal(f.calls.filter(c=>c.path==='/api/shop/buy-one').length,0);assert.ok(f.node('items').children.every(row=>row.children.every(n=>n.tag!=='button')));
  assert.doesNotMatch(source,/innerHTML|insertAdjacentHTML|eval\s*\(|\/api\/(?:shop\/sell|inventory)/);
 });
 await check('snapshot capabilities enable only reviewed map and merchant profiles',async()=>{
  const f=fixture(),w=world();w.map='111';w.entities['5:7']=npc(66);
  f.ui.sync({world:w,shop_capabilities:capabilities(),shop_session:empty()});f.select();assert.equal(f.node('open').disabled,false);
  const opening=f.ui.open();assert.equal(f.calls[0].body.expected_resource,66);f.calls[0].resolve({status:'pending'});await opening;
  f.ui.sync({world:w,shop_session:empty()});f.select();assert.equal(f.node('open').disabled,true,'missing capabilities never invent support');
 });
 await check('buy selection and cancel are local; duplicate sale rows retain their own slots',async()=>{
  for(const [index,slot] of [[0,0],[1,13]]){
   const f=buyFixture();f.choose(index);assert.equal(f.calls.length,0);assert.equal(f.node('confirmation').hidden,false);assert.match(f.node('confirmation-detail').textContent,/原名染色药.*数量1.*100 GP.*买入不使用/);
   f.node('buy-cancel').onclick();assert.equal(f.calls.length,0);assert.equal(f.node('confirmation').hidden,true);
   f.choose(index);const promise=f.node('buy-confirm').onclick(),call=f.calls[0];
   assert.deepEqual(JSON.parse(JSON.stringify(call.body)),{epoch:9,request_id:'uuid-1',npc_key:'5:7',expected_resource:66,revision:1,slot,expected:{kind:2,resource:806,base_price:100,tax_ratio:100,quantity:1,total:100}});assert.equal(call.path,'/api/shop/buy-one');
   assert.equal(f.node('confirmation').hidden,true);assert.equal(f.node('buy-cancel').disabled,true);await f.ui.confirmBuy();assert.equal(f.calls.length,1);
   call.resolve({status:'pending'});await promise;assert.equal(f.node('open').disabled,true);
  }
 });
 await check('only exact reviewed capability and row enable purchase; other products stay read-only',async()=>{
  for(const mutate of [f=>delete f.ui.capabilities[66].buy_one,f=>f.ui.capabilities[66].buy_one.total=101,f=>f.ui.capabilities[66].buy_one.item=807,f=>f.ui.flow.catalog.tax_ratio=50,f=>f.ui.flow.catalog.items.forEach(r=>r.base_price=200),f=>f.ui.world.map='057',f=>f.ui.flow.catalog.resource=90]){
   const f=buyFixture();mutate(f);f.ui.paint();assert.ok(f.node('items').children.every(row=>row.children.every(n=>n.tag!=='button')));await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  const f=buyFixture();assert.equal(f.node('items').children[2].children.length,0);
 });
 await check('insufficient or unknown balance disables selection and confirmation without spending locally',async()=>{
  for(const gold of [99,null,undefined,-1,4294967296]){
   const f=buyFixture();f.choose();f.ui.world.player.gold=gold;f.ui.paint();assert.equal(f.node('buy-confirm').disabled,true);assert.equal(f.node('items').children[0].children[1].disabled,true);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
 });
 await check('catalog revision, row, NPC identity, map, close and phase invalidate local buy selection',async()=>{
  for(const action of [f=>f.event({...empty(),catalog:buyCatalog('replacement')}),f=>f.ui.flow.catalog.revision++,f=>f.ui.flow.catalog.items[0].base_price++,f=>f.ui.world.entities['5:7']=npc(66),f=>f.ui.world.map='112',f=>f.ui.event({type:'phase',phase:'offline'})]){
   const f=buyFixture();f.choose();action(f);f.ui.paint();assert.equal(f.node('confirmation').hidden,true);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  const f=buyFixture();f.choose();const closing=f.ui.close();assert.equal(f.node('confirmation').hidden,true);f.calls[0].resolve({});await closing;await f.ui.confirmBuy();assert.equal(f.calls.length,1);
 });
 await check('stale row button cannot select a replacement catalog',async()=>{
  const f=buyFixture(),old=f.node('items').children[1].children[1];f.event({...empty(),catalog:buyCatalog('new')});old.onclick();assert.equal(f.ui.choice,null);assert.equal(f.calls.length,0);
 });
 await check('buy SSE terminal wins over late success, unknown and rejection without mutating assets',async()=>{
  for(const status of ['confirmed','conflict','unconfirmed'])for(const response of ['success','unknown','reject']){
   const f=buyFixture(),assets=JSON.stringify([f.ui.world.player,f.ui.world.inventory]);f.choose(1);const p=f.ui.confirmBuy();f.operation('pending');f.operation(status);const note=f.node('purchase-status').textContent;
   response==='success'?f.calls[0].resolve({status:'pending'}):response==='unknown'?f.calls[0].resolve({status:'unconfirmed'}):f.calls[0].reject(rejected());await p;
   assert.equal(f.node('purchase-status').textContent,note);assert.equal(f.refreshes,0);assert.equal(JSON.stringify([f.ui.world.player,f.ui.world.inventory]),assets);f.operation('pending');assert.equal(f.node('purchase-status').textContent,note);
  }
 });
 await check('unknown buy HTTP refreshes only, including after pending SSE; no automatic retry',async()=>{
  for(const pending of [false,true])for(const response of ['throw','unconfirmed']){
   const f=buyFixture();f.choose();const p=f.ui.confirmBuy();if(pending)f.operation('pending');response==='throw'?f.calls[0].reject(Error('network')):f.calls[0].resolve({status:'unconfirmed'});await p;
   assert.equal(f.refreshes,1);await f.ui.confirmBuy();await f.ui.open();assert.equal(f.calls.length,1);assert.match(f.node('purchase-status').textContent,/不会自动重发/);
  }
 });
 await check('explicit buy rejection keeps a valid choice and next confirmation gets a new UUID',async()=>{
  const f=buyFixture();f.choose(1);const p=f.ui.confirmBuy();f.calls[0].reject(rejected());await p;assert.equal(f.node('confirmation').hidden,false);assert.match(f.node('purchase-status').textContent,/范围不足/);assert.equal(f.refreshes,0);
  const next=f.ui.confirmBuy();assert.notEqual(f.calls[0].body.request_id,f.calls[1].body.request_id);f.calls[1].reject(rejected());await next;
 });
 await check('same-epoch replacement and old HTTP never alter the new purchase selection or state',async()=>{
  for(const fail of [true,false]){
   const f=buyFixture();f.choose();const p=f.ui.confirmBuy();f.ui.sync({world:f.ui.world,shop_capabilities:f.ui.capabilities,shop_session:{...empty(),catalog:buyCatalog('new')}});f.choose(1);const note=f.node('purchase-status').textContent;
   fail?f.calls[0].reject(rejected()):f.calls[0].resolve({status:'unconfirmed'});await p;assert.equal(f.ui.choice.slot,13);assert.equal(f.node('purchase-status').textContent,note);assert.equal(f.refreshes,0);
  }
 });
 await check('snapshot and disconnect preserve prior unresolved evidence without replay or new success',async()=>{
  const f=buyFixture();f.choose();const p=f.ui.confirmBuy();f.operation('pending');const op={...f.ui.purchase,status:'unconfirmed',prior_session:true};f.ui.event({type:'phase',phase:'offline'});assert.match(f.node('purchase-status').textContent,/上次购买记录.*未完整确认/);
  f.live.epoch++;const w=world();w.map='111';w.entities['5:7']=npc(66);w.shop_operation=op;const caps=capabilities();caps[66].buy_one=buyCap();f.ui.sync({world:w,shop_capabilities:caps,shop_session:{...empty(),catalog:buyCatalog('restored')}});
  const note=f.node('purchase-status').textContent;f.calls[0].reject(Error('old'));await p;assert.equal(f.calls.length,1);assert.equal(f.refreshes,0);assert.equal(f.node('purchase-status').textContent,note);assert.match(note,/上次购买记录.*未完整确认/);assert.doesNotMatch(note,/已确认购买/);
 });
 await check('closing a pending buy only closes its catalog and keeps result status outside',async()=>{
  const f=buyFixture();f.choose();const p=f.ui.confirmBuy();f.operation('pending');const closing=f.ui.close();assert.equal(f.calls[1].path,'/api/shop/close');assert.equal(f.node('catalog').hidden,true);assert.match(f.node('purchase-status').textContent,/待确认/);assert.equal(f.node('buy-cancel').disabled,true);assert.equal(f.node('open').disabled,true);
  f.event(empty(),{request_id:'buy-catalog',status:'closed'});f.calls[1].resolve({});await closing;f.operation('confirmed');f.calls[0].reject(Error('late'));await p;assert.match(f.node('purchase-status').textContent,/已确认购买/);assert.equal(f.calls.filter(c=>c.path==='/api/shop/buy-one').length,1);
 });
 await check('new catalog and old operation projections remain independent',async()=>{
  const f=buyFixture();f.operation('unconfirmed','old',{prior_session:true,epoch:8});f.event({...empty(),catalog:buyCatalog('fresh')});assert.equal(f.node('catalog').hidden,false);assert.match(f.node('purchase-status').textContent,/上次购买记录/);f.choose(1);assert.equal(f.ui.choice.slot,13);
 });
 await check('old operation cannot unlock a newer buy; prior unconfirmed never upgrades from a late event',async()=>{
  const f=buyFixture();f.operation('confirmed','old');f.choose(1);const p=f.ui.confirmBuy();f.operation('confirmed','old');assert.equal(f.node('open').disabled,true);assert.equal(f.node('buy-cancel').disabled,true);assert.equal(f.ui.buyFlight.request_id,f.calls[0].body.request_id);f.operation('confirmed');f.calls[0].resolve({status:'pending'});await p;
  const g=buyFixture();g.operation('unconfirmed','prior',{prior_session:true,epoch:8});g.operation('confirmed','prior');assert.match(g.node('purchase-status').textContent,/上次购买记录.*未完整确认/);g.choose(1);g.operation('confirmed','unrelated');assert.equal(g.ui.choice.slot,13);
 });
 await check('buy refresh failure stays locked and hostile names remain literal text',async()=>{
  const f=buyFixture(),name='<img src=x onerror=alert(1)>';f.win.GAME_CATALOG.items[806].name=name;f.ui.paint();f.choose();assert.match(f.node('confirmation-detail').textContent,/<img src=x onerror=alert\(1\)>/);assert.equal(f.created.includes('img'),false);
  f.live.refresh=()=>{throw Error('failed')};const p=f.ui.confirmBuy();f.calls[0].reject(Error('network'));await p;assert.match(f.node('purchase-status').textContent,/刷新未完成/);await f.ui.confirmBuy();await f.ui.open();assert.equal(f.calls.length,1);
 });
 await check('closed catalog SSE cannot swallow explicit buy rejection or restore a closed choice',async()=>{
  const f=buyFixture();f.choose(1);const buying=f.ui.confirmBuy(),closing=f.ui.close();
  f.event(empty(),{request_id:'buy-catalog',status:'closed'});f.calls[1].resolve({});await closing;f.calls[0].reject(rejected());await buying;
  assert.equal(f.ui.buyFlight,null);assert.equal(f.ui.buyUncertain,false);assert.equal(f.ui.purchaseLocked(),false);assert.equal(f.node('open').disabled,false);
  assert.match(f.node('purchase-status').textContent,/范围不足/);assert.equal(f.node('catalog').hidden,true);assert.equal(f.node('confirmation').hidden,true);assert.equal(f.ui.choice,null);assert.equal(f.refreshes,0);
  assert.deepEqual(f.calls.map(c=>c.path),['/api/shop/buy-one','/api/shop/close']);
 });
 await check('closed catalog SSE preserves buy unknown refresh and pending wait without another purchase',async()=>{
  for(const response of ['unknown','unconfirmed','pending'])for(const pendingSSE of [false,true]){
   const f=buyFixture();f.choose(1);const buying=f.ui.confirmBuy();if(pendingSSE)f.operation('pending');const closing=f.ui.close();
   f.event(empty(),{request_id:'buy-catalog',status:'closed'});f.calls[1].resolve({});await closing;
   response==='unknown'?f.calls[0].reject(Error('network')):f.calls[0].resolve({status:response});await buying;
   assert.equal(f.refreshes,response==='pending'?0:1);assert.equal(f.node('catalog').hidden,true);assert.equal(f.node('confirmation').hidden,true);assert.equal(f.ui.choice,null);assert.equal(f.ui.purchaseLocked(),true);
   assert.match(f.node('purchase-status').textContent,response==='pending'?/等待服务器背包与金币双证确认/:/不会自动重发购买/);
   await f.ui.confirmBuy();await f.ui.open();assert.deepEqual(f.calls.map(c=>c.path),['/api/shop/buy-one','/api/shop/close']);
  }
 });
 await check('pending request ID remains protected after HTTP and subsequent progress SSE',async()=>{
  for(const status of ['confirmed','conflict','unconfirmed']){
   const f=buyFixture();f.choose(1);const buying=f.ui.confirmBuy(),id=f.calls[0].body.request_id;f.operation('pending');f.calls[0].resolve({status:'pending'});await buying;
   f.operation('pending',id,{inventory_observed:true});assert.equal(f.ui.buyFlight,null);assert.equal(f.ui.buyUncertain,false);const note=f.node('purchase-status').textContent;
   f.operation(status,'older-operation');assert.equal(f.ui.purchase.request_id,id);assert.equal(f.ui.purchase.status,'pending');assert.equal(f.ui.purchase.inventory_observed,true);assert.equal(f.ui.purchaseLocked(),true);assert.equal(f.node('purchase-status').textContent,note);
   await f.ui.confirmBuy();await f.ui.open();assert.equal(f.calls.length,1);f.operation('confirmed',id);assert.equal(f.ui.purchase.status,'confirmed');assert.equal(f.ui.purchaseLocked(),false);
  }
 });
 await check('old buy HTTP cannot unlock a newer request after snapshot replacement',async()=>{
  for(const fail of [true,false]){
   const f=buyFixture();f.choose();const old=f.ui.confirmBuy();f.ui.sync({world:f.ui.world,shop_capabilities:f.ui.capabilities,shop_session:{...empty(),catalog:buyCatalog('new')}});f.choose(1);const next=f.ui.confirmBuy(),id=f.calls[1].body.request_id;
   fail?f.calls[0].reject(rejected()):f.calls[0].resolve({status:'unconfirmed'});await old;
   assert.equal(f.ui.buyFlight.request_id,id);assert.equal(f.ui.buyRequest,id);assert.equal(f.ui.purchaseLocked(),true);assert.equal(f.refreshes,0);f.operation('confirmed',id);f.calls[1].reject(rejected());await next;assert.equal(f.ui.purchase.status,'confirmed');assert.equal(f.ui.purchaseLocked(),false);
  }
 });
 await check('native one-row checkout requires an empty slot even when a stack fits',async()=>{
  const f=ordinaryFixture();f.choose();f.quantity(2);
  f.ui.world.inventory.pocket=Object.fromEntries(Array.from({length:80},(_,slot)=>[String(slot),{slot,item:3704,count:1}]));f.ui.paint();
  assert.equal(f.node('buy-confirm').disabled,true);assert.match(f.node('quantity-status').textContent,/至少一个空背包槽/);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  delete f.ui.world.inventory.pocket['79'];f.ui.paint();assert.equal(f.node('buy-confirm').disabled,false);
  f.ui.world.inventory.pocket=[];f.ui.paint();assert.equal(f.node('buy-confirm').disabled,true);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
 });
 await check('ordinary stack selection, quantity edits and cancel are local; exact row quote submits once',async()=>{
  for(const [index,slot,price] of [[0,3,125],[1,8,200]]){
   const f=ordinaryFixture(),before=JSON.stringify(f.ui.world);f.choose(index);f.quantity(4);
   assert.equal(f.node('buy-quantity').disabled,false);assert.equal(f.node('buy-quantity').max,'20');
   assert.match(f.node('confirmation-detail').textContent,new RegExp(`HP药水.*数量4.*单价${price} GP.*费用${price*4} GP`));
   assert.equal(f.calls.length,0);f.ui.cancelBuy();assert.equal(f.calls.length,0);assert.equal(f.node('confirmation').hidden,true);
   f.choose(index);f.quantity(4);const p=f.ui.confirmBuy();await f.ui.confirmBuy();f.quantity(5);
   assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/shop/buy');
   assert.deepEqual(JSON.parse(JSON.stringify(f.calls[0].body)),{epoch:9,request_id:'uuid-1',npc_key:'5:7',expected_resource:90,revision:1,slot,expected:{kind:2,resource:3704,base_price:price,tax_ratio:100,quantity:4,total:price*4,profile_id:'TEST-ONLY-stack-v1'}});
   f.calls[0].resolve({status:'pending'});await p;assert.equal(JSON.stringify(f.ui.world),before);assert.equal(f.ui.purchaseLocked(),true);
  }
 });
 await check('ordinary quantities reject blanks, fractions, signs, exponents, overflow and excess without POST',async()=>{
  for(const q of ['',0,-1,'1.5','1e1','+1',' 1',21,65536,'999999999999999999999',true,'NaN']){
   const f=ordinaryFixture();f.choose();f.quantity(q);assert.equal(f.node('buy-confirm').disabled,true,String(q));await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  for(const gold of [499,null,undefined,-1,4294967296]){
   const f=ordinaryFixture();f.choose();f.quantity(4);f.ui.world.player.gold=gold;f.ui.paint();assert.equal(f.node('buy-confirm').disabled,true);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  const f=ordinaryFixture();f.ui.flow.catalog.items[0].base_price=2147483648;f.ui.world.player.gold=4294967295;f.ui.paint();f.choose();f.quantity(2);
  assert.equal(f.node('buy-quantity').max,'1');assert.match(f.node('quantity-status').textContent,/总价超出/);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
 });
 await check('ordinary valid u16 boundary and exact affordability use integer quantities and row prices',async()=>{
  const f=ordinaryFixture();f.ui.capabilities[90].purchase_profiles[3704].max_count=65535;f.ui.flow.catalog.items[0].base_price=1;f.ui.world.player.gold=65535;f.ui.paint();f.choose();f.quantity(65535);
  assert.equal(f.node('buy-quantity').max,'65535');assert.equal(f.node('buy-confirm').disabled,false);const p=f.ui.confirmBuy();assert.equal(f.calls[0].body.expected.quantity,65535);assert.equal(f.calls[0].body.expected.total,65535);f.calls[0].reject(rejected());await p;
  const g=ordinaryFixture();g.ui.world.player.gold=499;g.ui.paint();g.choose();assert.equal(g.node('buy-quantity').max,'3');g.quantity(3);assert.equal(g.node('buy-confirm').disabled,false);g.quantity(4);assert.equal(g.node('buy-confirm').disabled,true);assert.equal(g.calls.length,0);
 });
 await check('generic profiles take precedence over legacy fallback and unknown terms explain why unavailable',async()=>{
  for(const profiles of [{},null,{'806':{profile_id:'bad',item:806,max_count:1,generation:'unknown'}}]){
   const f=buyFixture();f.ui.capabilities[66].purchase_profiles=profiles;f.ui.paint();assert.equal(f.node('items').children[0].children.length,0);assert.match(f.node('items').children[0].textContent,/尚未开放购买/);
  }
  for(const mutate of [f=>f.ui.flow.catalog.tax_ratio=99,f=>f.ui.flow.catalog.items[0].base_price=0,f=>f.ui.flow.catalog.items[0].base_price=4294967296,f=>f.ui.flow.catalog.items[0].kind=1,f=>f.ui.capabilities[90].purchase_profiles[3704].max_count=65536,f=>f.ui.capabilities[90].purchase_profiles[3704].max_count=true,f=>f.ui.capabilities[90].purchase_profiles[3704].item=806]){
   const f=ordinaryFixture();mutate(f);f.ui.paint();assert.equal(f.node('items').children[0].children.length,0);assert.match(f.node('items').children[0].textContent,/尚未开放购买/);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  const f=buyFixture();f.ui.capabilities[66].purchase_profiles={'806':{profile_id:'ordinary-806-v1',item:806,max_count:1,generation:'ordinary-zero-v1'}};f.ui.flow.catalog.items[0].base_price=101;f.ui.paint();f.choose();assert.equal(f.node('buy-quantity').disabled,true);
  const p=f.ui.confirmBuy();assert.equal(f.calls[0].path,'/api/shop/buy');assert.equal(f.calls[0].body.expected.total,101);assert.equal(f.calls[0].body.expected.profile_id,'ordinary-806-v1');f.calls[0].resolve({status:'pending'});await p;
 });
 await check('ordinary selection invalidates on profile, catalog, row, epoch, world or NPC change',async()=>{
  for(const mutate of [f=>f.ui.capabilities[90].purchase_profiles[3704].profile_id='changed',f=>f.ui.capabilities[90].purchase_profiles[3704].max_count=19,f=>f.ui.flow.catalog={...f.ui.flow.catalog},f=>f.ui.flow.catalog.request_id='changed',f=>f.ui.flow.catalog.revision++,f=>f.ui.flow.catalog.items[0].base_price++,f=>f.ui.flow.catalog.tax_ratio=99,f=>f.live.epoch++,f=>f.ui.world={...f.ui.world},f=>f.ui.world.entities['5:7']={...f.ui.world.entities['5:7']},f=>f.ui.world.map='111']){
   const f=ordinaryFixture();f.choose();f.quantity(4);mutate(f);f.ui.paint();assert.equal(f.node('confirmation').hidden,true);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  const f=ordinaryFixture(),old=f.node('items').children[0].children[1];f.ui.capabilities[90].purchase_profiles[3704].profile_id='new';old.onclick();assert.equal(f.ui.choice,null);
 });
 await check('ordinary terminal SSE defeats late HTTP and never changes assets locally',async()=>{
  for(const status of ['confirmed','conflict','unconfirmed'])for(const response of ['pending','unknown','reject']){
   const f=ordinaryFixture(),before=JSON.stringify(f.ui.world);f.choose();f.quantity(4);const p=f.ui.confirmBuy();f.operation('pending');f.operation(status);const note=f.node('purchase-status').textContent;
   response==='reject'?f.calls[0].reject(rejected()):f.calls[0].resolve({status:response==='unknown'?'unconfirmed':'pending'});await p;
   assert.equal(f.node('purchase-status').textContent,note);assert.match(note,/HP药水.*数量4.*单价125 GP.*总价500 GP/);assert.equal(f.refreshes,0);assert.equal(JSON.stringify(f.ui.world),before);f.operation('pending');assert.equal(f.node('purchase-status').textContent,note);
  }
 });
 await check('ordinary unknown or disconnected recovery only refreshes and retains historical evidence',async()=>{
  for(const pending of [true,false]){
   const f=ordinaryFixture();f.choose();f.quantity(4);const p=f.ui.confirmBuy();if(pending)f.operation('pending');f.calls[0].reject(Error('network'));await p;
   assert.equal(f.refreshes,1);await f.ui.confirmBuy();await f.ui.open();assert.equal(f.calls.length,1);assert.match(f.node('purchase-status').textContent,/不会自动重发/);
  }
  const f=ordinaryFixture();f.choose();f.quantity(4);const p=f.ui.confirmBuy();f.operation('pending');f.ui.event({type:'phase',phase:'offline'});
  const op={...f.ui.purchase};assert.equal(op.status,'unconfirmed');assert.equal(op.prior_session,true);const fresh=ordinaryFixture();fresh.ui.world.shop_operation=op;
  f.live.epoch++;f.ui.sync({world:fresh.ui.world,shop_capabilities:fresh.ui.capabilities,shop_session:fresh.ui.flow});const note=f.node('purchase-status').textContent;
  assert.match(note,/上次购买记录.*未完整确认.*HP药水.*数量4/);f.calls[0].resolve({status:'confirmed'});await p;assert.equal(f.node('purchase-status').textContent,note);assert.equal(f.calls.length,1);assert.equal(f.refreshes,0);
  f.operation('confirmed',op.request_id,{epoch:op.epoch,prior_session:true});assert.equal(f.node('purchase-status').textContent,note);
 });
 await check('ordinary same-epoch replacement and closed catalog keep purchase ownership separate',async()=>{
  for(const response of ['reject','unknown']){
   const f=ordinaryFixture();f.choose();f.quantity(4);const old=f.ui.confirmBuy();f.ui.sync({world:f.ui.world,shop_capabilities:f.ui.capabilities,shop_session:{...empty(),catalog:{...f.ui.flow.catalog,request_id:'new'}}});f.choose(1);f.quantity(3);const next=f.ui.confirmBuy(),id=f.calls[1].body.request_id;
   response==='reject'?f.calls[0].reject(rejected()):f.calls[0].resolve({status:'unconfirmed'});await old;assert.equal(f.ui.buyFlight.request_id,id);assert.equal(f.refreshes,0);f.operation('confirmed',id,{quantity:3,unit_price:200,total_price:600});f.calls[1].resolve({status:'pending'});await next;
  }
  const f=ordinaryFixture();f.choose();f.quantity(4);const p=f.ui.confirmBuy(),closing=f.ui.close();f.event(empty(),{request_id:'ordinary-catalog',status:'closed'});f.calls[1].resolve({});await closing;
  f.operation('confirmed');f.calls[0].reject(Error('late'));await p;assert.equal(f.node('catalog').hidden,true);assert.match(f.node('purchase-status').textContent,/已确认购买.*数量4/);assert.deepEqual(f.calls.map(c=>c.path),['/api/shop/buy','/api/shop/close']);
 });
 await check('ordinary explicit rejection preserves quantity and subsequent explicit confirmation uses new UUID',async()=>{
  const f=ordinaryFixture();f.choose();f.quantity(4);const p=f.ui.confirmBuy();f.calls[0].reject(rejected());await p;assert.equal(f.node('buy-quantity').value,'4');assert.equal(f.node('confirmation').hidden,false);assert.equal(f.refreshes,0);
  const next=f.ui.confirmBuy();assert.notEqual(f.calls[0].body.request_id,f.calls[1].body.request_id);assert.equal(f.calls[1].body.expected.quantity,4);f.calls[1].reject(rejected());await next;
 });
 await check('new and historical receipts display without present-day profile approval; malformed totals cannot unlock',async()=>{
  const f=ordinaryFixture();f.operation('confirmed','history',{prior_session:true,epoch:2});const op={...f.ui.purchase};f.ui.sync({world:{...f.ui.world,shop_operation:op},shop_capabilities:{},shop_session:empty()});assert.match(f.node('purchase-status').textContent,/上次购买记录.*已确认购买.*数量4.*总价500/);assert.equal(f.calls.length,0);
  const g=buyFixture();g.operation('confirmed','old',{prior_session:true,epoch:2});assert.match(g.node('purchase-status').textContent,/上次购买记录.*原名染色药.*数量1.*总价100/);
  const h=ordinaryFixture();h.choose();h.quantity(4);const p=h.ui.confirmBuy();for(const extra of [{total_price:501},{quantity:0},{quantity:65536},{unit_price:0},{profile_id:''},{item:-1}]){h.operation('confirmed',undefined,extra);assert.equal(h.ui.purchase,null);assert.equal(h.ui.purchaseLocked(),true)}h.operation('confirmed');h.calls[0].resolve({status:'pending'});await p;
 });
 await check('ordinary quantity control exists in actual shop DOM with integer bounds and accessible help',async()=>{
  const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8');assert.match(html,/<input id="shop-buy-quantity" type="number" min="1" max="1" step="1" inputmode="numeric" aria-describedby="shop-quantity-status" disabled>/);assert.match(html,/<p id="shop-quantity-status" role="status"><\/p>/);assert.match(html,/<button id="shop-buy-confirm" disabled>确认购买<\/button>/);
 });
 function ringFixture(){
  const f=ordinaryFixture();
  f.ui.capabilities[90].purchase_profiles={'170':{profile_id:'ordinary-170-v1',item:170,max_count:1,generation:'ordinary-zero-v1'}};
  f.ui.world.player.gold=0;f.ui.flow.catalog.items=[{slot:0,kind:2,resource:170,base_price:7},{slot:1,kind:2,resource:170,base_price:0}];
  f.win.GAME_CATALOG.items[170]={name:'猎人-传送戒指'};f.ui.paint();
  const operation=f.operation;
  f.receipt=(status,changes={})=>operation(status,undefined,{item:170,quantity:1,unit_price:0,total_price:0,profile_id:'ordinary-170-v1',
   npc_resource:90,npc_key:'5:7',catalog_slot:1,catalog_revision:1,slot:9,...changes});
  return f;
 }
 await check('057 travel ring has one zero quote at its own slot, one request and a bound receipt',async()=>{
  const f=ringFixture(),before=JSON.stringify(f.ui.world);
  assert.equal(f.node('items').children[0].children.length,0);
  f.choose(1);assert.equal(f.node('buy-quantity').disabled,true);assert.equal(f.node('buy-quantity').max,'1');
  assert.match(f.node('confirmation-detail').textContent,/货位 2.*传送戒指.*数量1.*单价0 GP.*费用0 GP/);
  f.ui.cancelBuy();assert.equal(f.calls.length,0);
  f.choose(1);f.quantity(2);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  f.quantity(1);const p=f.ui.confirmBuy();await f.ui.confirmBuy();assert.equal(f.calls.length,1);
  const {path,body}=f.calls[0];assert.equal(path,'/api/shop/buy');assert.equal(body.slot,1);assert.equal(body.expected_resource,90);
  assert.deepEqual({...body.expected},{kind:2,resource:170,base_price:0,tax_ratio:100,quantity:1,total:0,profile_id:'ordinary-170-v1'});
  f.receipt('pending');
  for(const bad of [{catalog_slot:0},{catalog_slot:undefined},{catalog_revision:2},{npc_resource:57},{npc_key:'5:8'},{quantity:2},{profile_id:'ordinary-311-v1'}]){
   f.receipt('confirmed',bad);assert.equal(f.ui.purchase.status,'pending');assert.equal(f.ui.purchaseLocked(),true);
  }
  f.receipt('confirmed');f.calls[0].resolve({status:'pending'});await p;
  assert.equal(f.ui.purchaseLocked(),false);assert.match(f.node('purchase-status').textContent,/已确认购买.*传送戒指.*总价0 GP/);
  assert.equal(JSON.stringify(f.ui.world),before);
 });
 await check('ring price, NPC, map or profile change invalidates local preview, unknown stays locked',async()=>{
  for(const change of [f=>f.ui.flow.catalog.items[1].base_price=1,f=>f.ui.flow.catalog.tax_ratio=99,
   f=>f.ui.capabilities[90].purchase_profiles[170].max_count=2,f=>f.ui.capabilities[90].purchase_profiles[170].profile_id='ordinary-119-v1',
   f=>{f.ui.world.map='059';f.ui.capabilities[90].map='059'},
   f=>{f.ui.capabilities[57]=f.ui.capabilities[90];f.ui.flow.catalog.resource=57;f.ui.world.entities['5:7'].resource=57}]){
   const f=ringFixture();f.choose(1);change(f);f.ui.paint();assert.equal(f.node('confirmation').hidden,true);
   assert.equal(f.ui.buyCapability(f.ui.flow.catalog,f.ui.flow.catalog.items[1]),false);
   await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  const f=ringFixture();f.choose(1);const p=f.ui.confirmBuy();f.receipt('unconfirmed');
  f.calls[0].resolve({status:'pending'});await p;f.receipt('confirmed');await f.ui.confirmBuy();
  assert.equal(f.ui.purchase.status,'unconfirmed');assert.equal(f.ui.purchaseLocked(),true);assert.equal(f.calls.length,1);
 });
 await check('approved 311 zero price allows zero balance, finite 999 quantity, cancel and one confirmation',async()=>{
  const f=zeroFixture(),before=JSON.stringify(f.ui.world);f.choose();f.quantity(999);
  assert.equal(f.node('buy-quantity').max,'999');assert.equal(f.node('buy-confirm').disabled,false);
  assert.match(f.node('confirmation-detail').textContent,/单价0 GP · 费用0 GP/);
  f.ui.cancelBuy();assert.equal(f.calls.length,0);assert.equal(f.node('confirmation').hidden,true);
  f.choose();for(const q of [0,1000,'1.5','-1']){f.quantity(q);assert.equal(f.node('buy-confirm').disabled,true)}
  f.quantity(3);const p=f.ui.confirmBuy();await f.ui.confirmBuy();assert.equal(f.calls.length,1);
  assert.equal(f.calls[0].path,'/api/shop/buy');assert.equal(f.calls[0].body.expected.base_price,0);assert.equal(f.calls[0].body.expected.total,0);assert.equal(f.calls[0].body.expected.quantity,3);
  f.operation('pending');assert.match(f.node('purchase-status').textContent,/待确认/);f.operation('confirmed');f.calls[0].resolve({status:'pending'});await p;
  assert.match(f.node('purchase-status').textContent,/已确认购买.*弓师之情.*总价0 GP/);assert.equal(JSON.stringify(f.ui.world),before);
 });
 await check('319 current zero quote uses normal preview, cancel and exactly one confirmed purchase',async()=>{
  const f=zeroFixture();f.ui.capabilities[90].purchase_profiles={'319':{profile_id:'ordinary-319-v1',item:319,max_count:999,generation:'ordinary-zero-v1'}};
  f.ui.flow.catalog.items[0].resource=319;f.win.GAME_CATALOG.items[319]={name:'泪之星'};f.ui.paint();f.choose();f.quantity(4);
  assert.equal(f.node('buy-confirm').disabled,false);f.ui.cancelBuy();assert.equal(f.calls.length,0);
  f.choose();f.quantity(4);const p=f.ui.confirmBuy();assert.equal(f.calls.length,1);assert.equal(f.calls[0].body.expected.resource,319);assert.equal(f.calls[0].body.expected.total,0);
  const extra={item:319,quantity:4,profile_id:'ordinary-319-v1'};f.operation('confirmed',undefined,extra);f.calls[0].resolve({status:'pending'});await p;
  assert.match(f.node('purchase-status').textContent,/已确认购买.*泪之星.*总价0 GP/);assert.equal(f.ui.purchaseLocked(),false);
 });
 await check('zero purchase requires approved 311 profile, synced gold and native empty slot',async()=>{
  for(const mutate of [f=>f.ui.capabilities[90].purchase_profiles={},f=>f.ui.capabilities[90].purchase_profiles[311].item=3704,f=>f.ui.capabilities[90].purchase_profiles[311].generation='unknown']){
   const f=zeroFixture();mutate(f);f.ui.paint();assert.equal(f.node('items').children[0].children.length,0);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  for(const mutate of [f=>f.ui.world.player.gold=null,f=>f.ui.world.inventory.pocket=Object.fromEntries(Array.from({length:80},(_,slot)=>[slot,{slot,item:311,count:1}]))]){
   const f=zeroFixture();mutate(f);f.ui.paint();assert.equal(f.node('items').children[0].children[1].disabled,true);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  }
  const f=ordinaryFixture();f.ui.flow.catalog.items[0].base_price=0;f.ui.paint();assert.equal(f.node('items').children[0].children.length,0);
 });
 await check('311 positive current quote is retained and price changes invalidate zero selection',async()=>{
  const f=zeroFixture();f.choose();f.ui.flow.catalog.items[0].base_price=7;f.ui.paint();assert.equal(f.node('confirmation').hidden,true);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
  f.ui.world.player.gold=21;f.ui.paint();f.choose();f.quantity(3);assert.equal(f.node('buy-quantity').max,'3');const p=f.ui.confirmBuy();assert.equal(f.calls[0].body.expected.base_price,7);assert.equal(f.calls[0].body.expected.total,21);f.calls[0].reject(rejected());await p;
 });
 await check('zero historical receipts survive recovery without replay or late upgrade',async()=>{
  const f=zeroFixture();f.choose();f.quantity(3);const p=f.ui.confirmBuy();f.operation('pending');f.ui.event({type:'phase',phase:'offline'});
  const op={...f.ui.purchase};assert.equal(op.status,'unconfirmed');assert.equal(op.prior_session,true);
  const fresh=zeroFixture();f.live.epoch++;f.ui.sync({world:{...fresh.ui.world,shop_operation:op},shop_capabilities:{},shop_session:empty()});
  const note=f.node('purchase-status').textContent;assert.match(note,/上次购买记录.*未完整确认.*总价0 GP/);
  f.calls[0].resolve({status:'confirmed'});await p;f.operation('confirmed',op.request_id,{epoch:op.epoch,prior_session:true});assert.equal(f.node('purchase-status').textContent,note);assert.equal(f.calls.length,1);
 });
 await check('zero purchase malformed receipts cannot unlock pending request',async()=>{
  const f=zeroFixture();f.choose();f.quantity(3);const p=f.ui.confirmBuy();
  for(const extra of [{item:3704},{quantity:0},{total_price:1},{unit_price:-1},{profile_id:''}]){f.operation('confirmed',undefined,extra);assert.equal(f.ui.purchase,null);assert.equal(f.ui.purchaseLocked(),true)}
  f.operation('confirmed');f.calls[0].resolve({status:'pending'});await p;assert.equal(f.ui.purchaseLocked(),false);
 });
 await check('restored confirmed purchase and repeated same-epoch SSE remain history without posts',async()=>{
  const f=ordinaryFixture();f.operation('confirmed','saved-purchase');const op={...f.ui.purchase},w={...f.ui.world,shop_operation:op};
  f.ui.sync({world:w,shop_capabilities:f.ui.capabilities,shop_session:f.ui.flow});const before=JSON.stringify(w);
  assert.match(f.node('purchase-status').textContent,/恢复的购买记录.*不代表本页新的购买成功/);assert.equal(f.ui.purchaseLocked(),false);
  f.operation('confirmed',op.request_id);assert.match(f.node('purchase-status').textContent,/恢复的购买记录/);assert.equal(f.calls.length,0);assert.equal(JSON.stringify(w),before);
 });
 await check('restored pending purchase keeps its lock and later SSE terminal stays historical',async()=>{
  for(const status of ['confirmed','conflict','unconfirmed']){
   const f=ordinaryFixture();f.operation('pending','saved-pending');f.ui.sync({world:{...f.ui.world,shop_operation:f.ui.purchase},shop_capabilities:f.ui.capabilities,shop_session:f.ui.flow});
   assert.match(f.node('purchase-status').textContent,/恢复的购买记录.*待确认/);assert.equal(f.ui.purchaseLocked(),true);await f.ui.confirmBuy();assert.equal(f.calls.length,0);
   f.operation(status,'saved-pending');assert.match(f.node('purchase-status').textContent,/恢复的购买记录/);assert.equal(f.ui.purchaseLocked(),status!=='confirmed');assert.equal(f.calls.length,0);
  }
 });
 await check('local purchase is fresh until sync; a later explicit request has its own fresh receipt',async()=>{
  const f=ordinaryFixture();f.choose();f.quantity(4);const first=f.ui.confirmBuy();f.operation('pending');f.operation('confirmed');f.calls[0].resolve({status:'pending'});await first;
  assert.match(f.node('purchase-status').textContent,/^服务器已确认购买/);assert.doesNotMatch(f.node('purchase-status').textContent,/恢复的/);
  f.ui.sync({world:{...f.ui.world,shop_operation:f.ui.purchase},shop_capabilities:f.ui.capabilities,shop_session:f.ui.flow});assert.match(f.node('purchase-status').textContent,/恢复的购买记录/);
  f.choose();f.quantity(4);const next=f.ui.confirmBuy(),id=f.calls[1].body.request_id;assert.notEqual(id,f.calls[0].body.request_id);f.operation('confirmed',id);f.calls[1].resolve({status:'pending'});await next;
  assert.match(f.node('purchase-status').textContent,/^服务器已确认购买/);assert.doesNotMatch(f.node('purchase-status').textContent,/恢复的/);assert.equal(f.calls.length,2);
 });
 await check('purchase unknown sync preserves pending lock and never relabels recovered confirmation as fresh',async()=>{
  const f=ordinaryFixture();f.choose();f.quantity(4);const p=f.ui.confirmBuy();f.operation('pending');f.calls[0].reject(Error('unknown'));await p;assert.equal(f.ui.purchaseLocked(),true);
  f.ui.sync({world:{...f.ui.world,shop_operation:f.ui.purchase},shop_capabilities:f.ui.capabilities,shop_session:f.ui.flow});assert.equal(f.ui.purchaseLocked(),true);await f.ui.confirmBuy();assert.equal(f.calls.length,1);
  f.operation('confirmed');assert.match(f.node('purchase-status').textContent,/恢复的购买记录/);assert.equal(f.ui.purchaseLocked(),false);assert.equal(f.calls.length,1);
 });
 await check('new epoch cannot reuse local purchase provenance even with the same request id',async()=>{
  const f=ordinaryFixture();f.choose();f.quantity(4);const p=f.ui.confirmBuy(),id=f.calls[0].body.request_id;f.operation('pending');const op={...f.ui.purchase,status:'confirmed',epoch:++f.live.epoch};
  f.ui.sync({world:{...f.ui.world,shop_operation:op},shop_capabilities:f.ui.capabilities,shop_session:f.ui.flow});const note=f.node('purchase-status').textContent;assert.match(note,/恢复的购买记录/);
  f.calls[0].reject(Error('old HTTP'));await p;f.operation('confirmed',id);assert.equal(f.node('purchase-status').textContent,note);assert.equal(f.calls.length,1);
 });
 console.log(`Shop UI: ${groups} offline behavioral groups passed; no game/network calls`);
})().catch(e=>{console.error(e);process.exitCode=1});
