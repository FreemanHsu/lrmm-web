'use strict';
// Real quickbar adapter, shared page gates and owner sender; synthetic DOM/HTTP only.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const setupSource=fs.readFileSync(__dirname+'/test_quickbar_member_item.js','utf8');
const helpers={require,__dirname,structuredClone,TextEncoder,setImmediate};
vm.runInNewContext(setupSource.slice(0,setupSource.indexOf('let count=0;'))+'\nglobalThis.fixture=fixture;',helpers);
const page=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8'),start=page.indexOf('const allocationSharedGate='),end=page.indexOf('window.worldPreview.heroRevivalGate=',start);
const gateCode=page.slice(start,end)+'\n'+['selfEvasionGate','petStatItemGate'].map(name=>page.split('\n').find(line=>line.startsWith('window.worldPreview.'+name+'='))).join('\n');
function fixture(slot=0,id=3704){
 const f=helpers.fixture(slot,id);f.w.combat={target:'4:77'};f.w.pickup_pending={};f.view.live.pending=new Set();f.window.worldPreview={};
 vm.runInNewContext(gateCode,{window:f.window,live:f.view.live,liveWorld:f.w});
 Object.assign(f.view,{selfEvasionGate:f.window.worldPreview.selfEvasionGate,quickbarConsumableGate:f.window.worldPreview.quickbarConsumableGate});
 const posts=[],notes=[],scope={window:f.window,structuredClone,crypto:{randomUUID:()=>`combat-potion-${posts.length+1}`}};
 vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),scope);
 Object.setPrototypeOf(f.game,f.window.GameplayUI.prototype);
 for(const method of ['run','useStat','consumableSelection'])delete f.game[method];
 Object.assign(f.game,{v:{live:f.view.live},paint(){},note:s=>notes.push(s),inventoryNote:s=>notes.push(s)});
 f.view.live.post=(path,body)=>new Promise((resolve,reject)=>posts.push({path,body:structuredClone(body),resolve,reject}));
 return Object.assign(f,{posts,notes,settle(){const r=posts.at(-1);f.w.inventory_operation={kind:'use_stat',request_id:r.body.request_id,source_slot:r.body.source_slot,item:structuredClone(r.body.expected),profile_id:f.profile.profile_id,stat:f.profile.stat,stat_index:f.profile.stat_index,status:'confirmed',observed:{source:true,stat:true,value:f.profile.stat==='hp'?f.w.player.hp:f.w.player.stats[11]}};r.resolve({status:'pending',request_id:r.body.request_id})}});
}
const flush=async()=>{for(let i=0;i<10;i++)await Promise.resolve()};
let count=0;async function test(name,fn){await fn();count++;console.log('PASS '+name)}
(async()=>{
 await test('confirmed ongoing combat permits one owner potion through the real sender; skill/pet gates remain closed',async()=>{
  const f=fixture();f.w.player.hp=f.w.player.stats[10]=17;assert.equal(f.view.quickbarConsumableGate(),'');assert.match(f.view.selfEvasionGate(),/停止移动、战斗/);assert.match(f.window.worldPreview.petStatItemGate(),/停止移动、战斗/);
  const result=f.go();assert.equal(result.ok,true);assert.equal(f.posts.length,1);assert.equal(f.posts[0].path,'/api/inventory/use-stat');assert.equal(f.posts[0].body.expected.item,3704);assert.equal(f.posts[0].body.epoch,3);assert.equal(f.w.combat.target,'4:77');assert.equal(f.game.statItemBusy,true);
  f.go();assert.equal(f.posts.length,1);f.settle();await flush();assert.equal(f.game.statItemBusy,false);assert.equal(f.w.combat.target,'4:77');
 });
 await test('pet medicine and pointer activation never inherit the owner combat exception',async()=>{
  const pet=fixture(1);assert.equal(pet.go().ok,false);assert.equal(pet.posts.length,0);assert.equal(pet.sent().length,0);
  const owner=fixture();assert.equal(owner.go('pointer').ok,false);assert.equal(owner.posts.length,0);
 });
 await test('missing owner gate fails closed instead of silently using a permissive skill callback',()=>{
  const f=fixture();delete f.view.quickbarConsumableGate;f.view.selfEvasionGate=()=>'';assert.equal(f.go().ok,false);assert.equal(f.posts.length,0);
 });
 for(const [name,change]of [
  ['movement ACK pending',f=>f.view.live.pending.add(0)],['movement HTTP in flight',f=>f.view.live.movingPost={epoch:3}],['movement unknown',f=>f.view.live.movementUncertain={epoch:3}],
  ['attack HTTP in flight',f=>f.game.attackFlight={}],['attack unknown',f=>f.game.attackUncertain={epoch:3}],['self effect preview',f=>f.window.selfEvasionUI={busy:true}],
  ['skill selected',f=>f.game.skillPanel.selected=true],['economic pending',f=>f.w.inventory_operation={status:'pending'}],['economic unknown',f=>f.game.statItemFlight={epoch:3,owner:{name:f.w.player.name,type:f.w.player.type,entity_id:f.w.player.entity_id}}],
  ['shop pending',f=>f.window.shopUI={flow:{pending:{}}}],['pickup pending',f=>f.w.pickup_pending['1']={}]
 ])await test(name+' still refuses with zero requests',()=>{const f=fixture();change(f);assert.equal(f.go().ok,false);assert.equal(f.posts.length,0)});
 for(const [name,change]of [
  ['dead owner',f=>{f.w.player.hp=f.w.player.stats[10]=0;f.w.player.status=1}],['no selection',f=>f.choose({...f.selection,mode:'none',actors:[]})],['multiple selected',f=>f.selection.actors.push({slot:1,generation:5})],
  ['new entry',f=>f.selection.entry_generation++],['changed member',f=>f.selection.actors[0].generation++],['empty source',f=>f.w.inventory.pocket[2].count=0],['changed world',f=>f.view.liveWorld=structuredClone(f.w)]
 ])await test(name+' never defaults to owner or bypasses current-source checks',()=>{const f=fixture();change(f);assert.equal(f.go().ok,false);assert.equal(f.posts.length,0)});
 await test('source/HP change during direct selection is refused by the final owner pipeline',async()=>{
  for(const change of [f=>f.w.inventory.pocket[2].count--,f=>{f.w.player.hp=f.w.player.stats[10]=0;f.w.player.status=1}]){const f=fixture();f.hooks.source=()=>change(f);assert.equal(f.go().ok,false);await flush();assert.equal(f.posts.length,0)}
 });
 for(const [name,change]of [['attack flight',f=>f.game.attackFlight={}],['attack unknown',f=>f.game.attackUncertain={epoch:3}],['movement unknown',f=>f.view.live.movementUncertain={epoch:3}],['movement HTTP',f=>f.view.live.movingPost={epoch:3}],['movement ACK',f=>f.view.live.pending.add(0)]])await test(name+' appearing inside game.run paint is refused at final prewrite without self-locking',async()=>{
  const f=fixture();let injected=false;f.game.paint=()=>{if(f.game.busy&&!injected){injected=true;change(f)}};
  f.go();await flush();assert.equal(injected,true);assert.equal(f.posts.length,0);assert.equal(f.game.statItemBusy,false);assert.match(f.notes.join(' '),/未发送请求/);
 });
 await test('delayed owner medicine retains its cooldown and needs another explicit key after expiry',async()=>{
  const f=fixture(0,164);f.delay.remaining[164]=252;assert.equal(f.go().ok,false);assert.equal(f.posts.length,0);f.delay.remaining[164]=0;f.adapter.ui.paint();assert.equal(f.posts.length,0);assert.equal(f.go().ok,true);assert.equal(f.posts.length,1);f.settle();await flush();
 });
 await test('ACK completed movement is not mistaken for a pending request',async()=>{
  const f=fixture();f.view.sim={player:{action:1,route:[{x:2,y:2}]}};assert.equal(f.go().ok,true);assert.equal(f.posts.length,1);f.settle();await flush();
 });
 await test('unknown potion HTTP remains locked and no repeated key resends it',async()=>{
  const f=fixture();assert.equal(f.go().ok,true);f.posts[0].reject(Error('synthetic transport unknown'));await flush();assert.equal(f.game.statItemBusy,true);assert.equal(f.go().ok,false);assert.equal(f.posts.length,1);
  assert.match(f.adapter.ui.note,/用药结果未明/);assert.equal(f.bag.opens,0);
  f.settle();f.adapter.paint();assert.match(f.adapter.ui.note,/服务器已确认/);assert.equal(f.game.statItemBusy,false);
 });
 await test('server refusal stays visible outside the bag, no automatic retry',async()=>{
  const f=fixture();f.go();f.posts[0].reject(Object.assign(Error('refused'),{serverRejected:true}));await flush();
  assert.match(f.adapter.ui.note,/未提交/);assert.equal(f.bag.opens,0);assert.equal(f.game.statItemBusy,false);assert.equal(f.posts.length,1);
 });
 await test('receipt before HTTP wins and HTTP cannot overwrite the next quickbar note',async()=>{
  const f=fixture();f.go();f.settle();f.adapter.paint();
  assert.match(f.adapter.ui.note,/角色 OWNER HP.*服务器已确认/);f.adapter.ui.note='下一条提示';
  await flush();f.adapter.paint();assert.equal(f.adapter.ui.note,'下一条提示');assert.equal(f.bag.opens,0);
 });
 for(const [stat,seen,detail,waiting]of [
  ['hp',{source:true,stat:false,value:null},/本格药品 3→2/,/等待服务器确认HP/],
  ['mp',{source:false,stat:true,value:45},/MP 40→45/,/等待服务器确认药品数量/],
 ])await test(stat+' partial receipt is visible separately and never releases the lock',async()=>{
  const f=fixture(0,stat==='mp'?4376:164);f.go();f.settle();
  const op=f.w.inventory_operation;
  op.state_before=stat==='mp'?{before:40,maximum:80,expected_after:60}:{before:100,maximum:100,expected_after:100};
  op.status='pending';op.observed=seen;
  await flush();f.adapter.paint();assert.match(f.adapter.ui.note,detail);assert.match(f.adapter.ui.note,waiting);
  assert.doesNotMatch(f.adapter.ui.note,/服务器已确认/);assert.equal(f.game.statItemBusy,true);
  assert.equal(f.go().ok,false);assert.equal(f.posts.length,1);
  op.status='unconfirmed';f.adapter.paint();
  assert.match(f.adapter.ui.note,/结果未明/);assert.match(f.adapter.ui.note,detail);
  assert.equal(f.game.statItemBusy,true);assert.equal(f.posts.length,1);
 });
 for(const [before,value,text]of [
  [100,100,/HP 100（满值未变）/],[85,85,/HP 85（未变）/],
  [80,68,/HP 80→68/],[70,92,/HP 70→92/],[12,0,/HP 12→0/]
 ])await test('absolute BD '+before+' to '+value+' is not an inferred heal or resend trigger',async()=>{
  const f=fixture();f.w.inventory.pocket[2].count=1;f.w.player.hp=f.w.player.stats[10]=before;
  f.go();f.settle();const op=f.w.inventory_operation;op.state_before={before,maximum:100,expected_after:100};op.observed.value=value;
  delete f.w.inventory.pocket[2];f.w.inventory.pocket[3]=f.item(3);
  f.w.player.hp=f.w.player.stats[10]=14;
  await flush();f.adapter.paint();f.adapter.paint();
  assert.match(f.adapter.ui.note,/服务器已确认，本格药品 1→0/);
  assert.match(f.adapter.ui.note,text);assert.doesNotMatch(f.adapter.ui.note,/回复|恢复/);
  assert.equal(f.game.statItemBusy,false);assert.equal(f.posts.length,1);
 });
 await test('an unmatched partial receipt cannot claim even one observation',async()=>{
  const f=fixture();f.go();f.settle();const op=f.w.inventory_operation;
  op.status='pending';op.observed={source:true,stat:false,value:null};op.item.count++;
  await flush();f.adapter.paint();
  assert.doesNotMatch(f.adapter.ui.note,/本格药品|服务器已确认/);
  assert.equal(f.game.statItemBusy,true);assert.equal(f.posts.length,1);
 });
 for(const [name,change] of Object.entries({
  request:o=>o.request_id+='-old',epoch:o=>o.epoch=2,prior:o=>o.prior_session=true,
  source:o=>o.observed.source=false,stat:o=>o.observed.stat=false,quantity:o=>o.item.count++,
  profile:o=>o.profile_id='invalid',value:o=>o.observed.value=65536
 }))await test('incomplete or unrelated confirmation never reaches the quickbar: '+name,async()=>{
  const f=fixture();f.go();f.settle();change(f.w.inventory_operation);f.adapter.paint();await flush();
  assert.doesNotMatch(f.adapter.ui.note,/服务器已确认/);assert.equal(f.game.statItemBusy,true);
  assert.equal(f.go().ok,false);assert.equal(f.posts.length,1);assert.equal(f.bag.opens,0);
 });
 for(const [status,expected] of [['rejected',/未完成/],['conflict',/回执不一致/],['unconfirmed',/结果未明/]])await test(status+' remains visible and locked',async()=>{
  const f=fixture();f.go();f.settle();f.w.inventory_operation.status=status;f.adapter.paint();await flush();
  assert.match(f.adapter.ui.note,expected);assert.equal(f.game.statItemBusy,true);assert.equal(f.posts.length,1);
 });
 for(const change of [f=>f.view.live.generation++,f=>f.roster.entry_generation++,f=>f.w.player.entity_id++])await test('old receipt cannot cross stream, entry or owner',async()=>{
  const f=fixture();f.go();f.settle();change(f);f.adapter.ui.note='当前连接';f.adapter.paint();await flush();
  assert.equal(f.adapter.ui.note,'当前连接');assert.equal(f.adapter.directReceipt,null);
 });
 await test('outside combat the pet sender must validate the exact pet before showing success',async()=>{
  const pet=require('./test_pet_stat_item_ui.js'),f=helpers.fixture(1);
  const x=pet.setup({...pet.state(),world:f.w});f.window.petStatItemUI=x.ui;f.view.live=x.live;
  assert.equal(f.go().ok,true);assert.equal(x.calls.length,1);assert.equal(f.bag.opens,0);
  const post=x.calls[0],op=pet.receipt(post.body,'confirmed');
  const stale=structuredClone(op);stale.target.generation++;
  x.event(stale);f.adapter.paint();assert.doesNotMatch(f.adapter.ui.note,/服务器已确认/);
  x.event(op);f.adapter.paint();post.resolve({status:'pending'});await flush();
  assert.match(f.adapter.ui.note,/出战槽 1 HP.*服务器已确认/);assert.equal(f.bag.opens,0);
 });
 for(const slot of [1,2,3])await test('active pet '+slot+' full HP feedback is scoped to this pet generation',async()=>{
  const pet=require('./test_pet_stat_item_ui.js'),f=helpers.fixture(slot);
  const x=pet.setup({...pet.state(),world:f.w});f.window.petStatItemUI=x.ui;f.view.live=x.live;
  assert.equal(f.go().ok,true);
  const post=x.calls[0],op=pet.receipt(post.body,'confirmed');
  x.event(op);f.adapter.paint();post.resolve({status:'pending'});await flush();
  assert.match(f.adapter.ui.note,new RegExp('出战槽 '+slot+' HP.*服务器已确认，本格药品 3→2，HP 100（满值未变）'));
  f.w.pets['0:'+(slot-1)].generation++;f.adapter.paint();
  assert.equal(f.adapter.directReceipt,null);assert.equal(f.adapter.ui.note,'');assert.equal(x.calls.length,1);
 });
 console.log(`${count} owner combat potion groups passed; real production gates/sender with synthetic transport, no service traffic.`);
})().catch(error=>{console.error(error);process.exitCode=1});
