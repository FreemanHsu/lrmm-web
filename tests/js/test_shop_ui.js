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
const world=()=>({map:'057',entities:{'5:7':npc()},player:{gold:4172224935},skill_operation:null});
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
const rejected=()=>Object.assign(Error('范围不足'),{serverRejected:true});
let groups=0;async function check(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await check('read-only catalog uses literal original fields, kinds, empty rows and u32',async()=>{
  const f=fixture();f.select();assert.equal(f.calls.length,0);assert.equal(f.node('open').disabled,false);
  const opening=f.node('open').onclick(),call=f.calls[0];
  assert.equal(call.path,'/api/shop/open');assert.deepEqual(JSON.parse(JSON.stringify(call.body)),{epoch:9,request_id:'uuid-1',npc_key:'5:7',expected_resource:90});
  call.resolve({status:'pending'});await opening;assert.equal(f.node('open').disabled,true);assert.equal(f.node('catalog').hidden,true);
  const d=catalog('uuid-1',[{slot:0,kind:2,resource:3704,base_price:10000},{slot:1,kind:2,resource:4294967295,base_price:4294967295},{slot:2,kind:255,resource:3704,base_price:0}]);
  const before=JSON.stringify(d);f.event({...empty(),catalog:d},{request_id:'uuid-1',status:'received'});
  assert.equal(f.node('catalog').hidden,false);assert.match(f.node('meta').textContent,/税率（服务器原值）：50/);
  const rows=f.node('items').children.map(n=>n.textContent);
  assert.match(rows[0],/HP药水 · 基础价格：10000/);assert.match(rows[1],/未知物品 4294967295.*4294967295$/);assert.match(rows[2],/未知类型 255/);assert.doesNotMatch(rows[2],/HP药水/);assert.equal(JSON.stringify(d),before);
  assert.doesNotMatch(f.node('meta').textContent+rows.join(' '),/mode|revision|base_price|tax_ratio|kind|resource/);
  assert.match(rows[2],/未知类型 255 · 资源 3704/);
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
  assert.doesNotMatch(source,/innerHTML|insertAdjacentHTML|eval\s*\(|\/api\/(?:shop\/(?:buy|sell)|inventory)/);
 });
 await check('snapshot capabilities enable only reviewed map and merchant profiles',async()=>{
  const f=fixture(),w=world();w.map='111';w.entities['5:7']=npc(66);
  f.ui.sync({world:w,shop_capabilities:capabilities(),shop_session:empty()});f.select();assert.equal(f.node('open').disabled,false);
  const opening=f.ui.open();assert.equal(f.calls[0].body.expected_resource,66);f.calls[0].resolve({status:'pending'});await opening;
  f.ui.sync({world:w,shop_session:empty()});f.select();assert.equal(f.node('open').disabled,true,'missing capabilities never invent support');
 });
 console.log(`Shop UI: ${groups} offline behavioral groups passed; no game/network calls`);
})().catch(e=>{console.error(e);process.exitCode=1});
