/* Synthetic UI contract checks only: no gateway, browser or live-server evidence. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const copy=x=>x==null?x:JSON.parse(JSON.stringify(x));
class Element {
 constructor(){this.children=[];this.dataset={};this.style={};this.classList={toggle(){}};this.textContent=''}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this[k]=v}
 set innerHTML(_){throw Error('plain text only')}
}
function fixture(cell=[10,10]){
 const nodes=new Map(),$=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)},calls=[];
 let onWait=()=>{},refreshes=0;
 const context={window:{},document:{getElementById:$,createElement:()=>new Element()},Image:class{},Option:class extends Element{constructor(text,value){super();this.textContent=text;this.value=value}},crypto,GAMEPLAY_ASSETS:{},GAME_CATALOG:{monsters:{},items:{354:{name:'<珠>'}}},performance:{now:()=>0},setTimeout(fn){onWait();fn()}};
 vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),context);
 const live={ready:true,epoch:7,generation:1,pending:new Set(),motion:new Map([[0,{cell:[10,10],target:[10,10],position_valid:true}]]),refresh:async()=>{refreshes++},post:async(path,body)=>{calls.push({path,body:copy(body)});return {kind:'pickup_item',request_id:body.request_id,drop:copy(body.expected),epoch:body.epoch,status:'pending'}}};
 const view={live,sim:{player:{cell:{x:10,y:10},route:[]}},nav:{walkable:()=>true,find:()=>({status:'ok',path:[{x:10,y:10},{x:11,y:10}]}),findNative:()=>({status:'ok',path:[{},{}]})},command(){}};
 const world={map:'003',player:{hp:22,max_hp:22,entity_id:22},pets:{},pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}},entities:{},drops:{4:{id:4,kind:0,item:354,count:1,cell,generation:3}},pickup_pending:{},inventory_operation:null,combat:{target:null}};
 const ui=new context.window.GameplayUI(view,{});ui.sync(world);ui.selectDrop('4');
 return {ui,world,view,live,calls,$,context,set wait(fn){onWait=fn},get refreshes(){return refreshes},receipt(status){return {...copy(world.inventory_operation),epoch:7,status}},event(operation){ui.event({type:'inventory_operation',epoch:7,operation})}};
}
function deferred(x){let resolve,reject;x.live.post=(path,body)=>new Promise((a,b)=>{x.calls.push({path,body:copy(body)});resolve=a;reject=b});return {resolve:v=>resolve(v),reject:e=>reject(e)}}
const item={slot:0,item:354,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
(async()=>{
 // A page resync has unknown inventory, not a confirmed empty bag. Gates stay closed.
 const rebuilding=fixture();rebuilding.live.ready=false;rebuilding.ui.event({type:'phase',phase:'reconnecting'});
 assert.match(rebuilding.$('actor-health').textContent,/状态待同步/);
 assert.match(rebuilding.$('bag-count').textContent,/数量待确认/);
 assert.equal(rebuilding.$('bag-grid').children.length,0);
 assert.equal(rebuilding.$('pet-pocket-grid').children.length,0);
 assert.equal(rebuilding.$('drop-pickup').disabled,true);
 assert.equal(rebuilding.ui.selectedDrop,null);assert.equal(rebuilding.calls.length,0);
 rebuilding.live.ready=true;rebuilding.ui.sync(rebuilding.world);
 assert.match(rebuilding.$('bag-count').textContent,/背包 0\/80/);
 assert.equal(rebuilding.$('bag-grid').children.length,80);
 assert.equal(rebuilding.$('pet-pocket-grid').children.length,20);
 assert.match(rebuilding.$('battle-status').textContent,/重新选择成员与目标/);
 let x=fixture(),before=copy(x.world);await x.ui.pickup();
 assert.equal(x.calls.length,1);assert.equal(x.calls[0].path,'/api/pickup');assert.deepEqual(Object.keys(x.calls[0].body).sort(),['epoch','expected','request_id']);assert.match(x.calls[0].body.request_id,/^[a-f0-9-]{36}$/);assert.deepEqual(x.calls[0].body.expected,before.drops[4]);assert.deepEqual(copy(x.world.inventory),before.inventory);assert.deepEqual(copy(x.world.drops),before.drops);assert.match(x.$('drop-list').children[1].textContent,/<珠> ×1/);
 // UI projects each authoritative packet, but never combines packet hints into an ACK.
 for(const order of ['85-first','87-first']){
  x=fixture();await x.ui.pickup();const delta={type:'inventory_delta',epoch:7,slot:0,item:copy(item)},broadcast={type:'pickup',epoch:7,drop_id:4,actor_kind:3,actor_id:22};
  for(const e of order==='85-first'?[delta,broadcast]:[broadcast,delta]){x.ui.event(e);assert.equal(x.world.inventory_operation.status,'pending');assert.doesNotMatch(x.$('battle-status').textContent,/已确认取得|服务器已确认拾取/)}
  assert.deepEqual(copy(x.world.inventory.pocket[0]),item);assert.equal(x.world.drops[4],undefined);x.event(x.receipt('confirmed'));assert.match(x.$('battle-status').textContent,/已确认取得物品/);
  const note=x.$('battle-status').textContent;x.ui.event(broadcast);assert.equal(x.$('battle-status').textContent,note);
 }
 for(const status of ['rejected','conflict','unconfirmed']){x=fixture();await x.ui.pickup();x.event(x.receipt(status));assert.equal(x.world.inventory_operation.status,status);assert.doesNotMatch(x.$('battle-status').textContent,/已确认取得/);assert.deepEqual(copy(x.world.inventory.pocket),{});assert.equal(x.$('drop-pickup').disabled,status!=='rejected')}
 // A competitor's pickup cannot become a personal receipt.
 x=fixture();await x.ui.pickup();x.event(x.receipt('rejected'));
 x.ui.event({type:'pickup',actor:'3:23',drop_id:4,epoch:7});
 assert.match(x.$('battle-status').textContent,/其他玩家.*已被拒绝/);
 assert.equal(x.world.inventory_operation.status,'rejected');
 assert.deepEqual(copy(x.world.inventory.pocket),{});
 assert.equal(x.calls.length,1);
 // Leaving during approach invalidates the pending selection.
 for(const leave of ['map','entry','owner','offline','drop_removed']){
  x=fixture([20,10]);
  x.wait=()=>{
   if(leave==='map')x.world.map='057';
   if(leave==='entry')x.live.entryGeneration=2;
   if(leave==='owner')x.world.player.entity_id=24;
   if(leave==='offline')x.live.ready=false;
   if(leave==='drop_removed')x.ui.event({type:'drop_removed',epoch:7,drop_id:4});
  };
  await assert.rejects(x.ui.pickup());assert.equal(x.calls.length,0);
  assert.equal(x.world.inventory_operation,null);assert.deepEqual(copy(x.world.inventory.pocket),{});
 }
 // A later generation of the same drop ID requires a new selection.
 for(const when of ['before-click','approach','before-send']){
  x=fixture(when==='approach'?[20,10]:[10,10]);const replace=()=>{x.world.drops[4]={...x.world.drops[4],generation:4}};
  if(when==='before-click')replace();if(when==='approach')x.wait=replace;if(when==='before-send'){const ready=x.ui.corePositionReady.bind(x.ui);let n=0;x.ui.corePositionReady=d=>{if(++n===2)replace();return ready(d)}}
  await assert.rejects(x.ui.pickup(),/地面物品已变化/);assert.equal(x.calls.length,0);
 }
 for(const reason of ['dead','combat','shared-lock']){x=fixture();if(reason==='dead')x.world.player.hp=0;if(reason==='combat')x.world.combat.target='4:2';if(reason==='shared-lock')x.world.inventory_operation={kind:'transfer',status:'unconfirmed'};x.ui.paint();assert.equal(x.$('drop-pickup').disabled,true);await assert.rejects(x.ui.pickup());assert.equal(x.calls.length,0)}
 x=fixture();x.live.motion.get(0).cell=[2,10];await assert.rejects(x.ui.pickup(),/位置尚未确认/);assert.equal(x.calls.length,0,'predicted arrival is insufficient');
 x=fixture();x.live.motion.get(0).position_requires_resync=true;x.ui.paint();
 assert.equal(x.$('drop-pickup').textContent,'先核对位置（未拾取）');
 await x.ui.pickup();assert.deepEqual(x.calls.map(c=>c.path),['/api/resync']);assert.equal(x.world.inventory_operation,null);
 x.ui.paint();assert.equal(x.$('drop-pickup').textContent,'靠近并拾取');
 for(const change of ['cancel','epoch','stream','world']){x=fixture([20,10]);let once=false;x.wait=()=>{if(once)return;once=true;if(change==='cancel')x.$('drop-cancel').onclick();if(change==='epoch')x.live.epoch++;if(change==='stream')x.live.generation++;if(change==='world')x.ui.sync({...x.world})};await assert.rejects(x.ui.pickup());assert.equal(x.calls.length,0)}
 for(const change of ['epoch','stream']){x=fixture();x.live[change==='epoch'?'epoch':'generation']++;await assert.rejects(x.ui.pickup(),/会话已变化/);assert.equal(x.calls.length,0,'selection belongs to the original session')}
 // Once sent, cancelling selection does not cancel or resubmit the economic operation.
 x=fixture();let flight=deferred(x),pending=x.ui.pickup();x.$('drop-cancel').onclick();assert.match(x.$('battle-status').textContent,/不能撤销/);flight.resolve(x.receipt('confirmed'));await pending;assert.equal(x.world.inventory_operation.status,'confirmed');assert.equal(x.calls.length,1);
 for(const terminal of ['confirmed','rejected','conflict','unconfirmed'])for(const late of ['pending','error','server-rejection']){
  x=fixture();flight=deferred(x);pending=x.ui.pickup();x.event(x.receipt(terminal));const note=x.$('battle-status').textContent;
  if(late==='pending')flight.resolve(x.receipt('pending'));else flight.reject(Object.assign(Error('late'),{serverRejected:late==='server-rejection'}));await pending;assert.equal(x.world.inventory_operation.status,terminal);assert.equal(x.$('battle-status').textContent,note);assert.equal(x.refreshes,0);
 }
 for(const change of ['epoch','stream','world'])for(const late of ['pending','error']){
  x=fixture();flight=deferred(x);pending=x.ui.pickup();const old=x.receipt('pending');if(change==='epoch')x.live.epoch++;if(change==='stream')x.live.generation++;if(change==='world')x.ui.sync({...x.world,inventory_operation:null});const note=x.$('battle-status').textContent;
  if(late==='pending')flight.resolve(old);else flight.reject(Error('old'));await pending;assert.equal(x.$('battle-status').textContent,note);assert.equal(x.refreshes,0);if(change==='world')assert.equal(x.ui.world.inventory_operation,null);
 }
 x=fixture();flight=deferred(x);pending=x.ui.pickup();flight.reject(Error('unknown'));await pending;assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);assert.equal(x.world.inventory_operation.status,'unconfirmed');await assert.rejects(x.ui.pickup());assert.equal(x.calls.length,1);
 x=fixture();flight=deferred(x);pending=x.ui.pickup();flight.reject(Object.assign(Error('此物品尚不支持可靠确认'),{serverRejected:true}));await pending;assert.equal(x.world.inventory_operation,null);assert.equal(x.refreshes,0);assert.match(x.$('battle-status').textContent,/尚不支持/);
 x=fixture();flight=deferred(x);pending=x.ui.pickup();flight.resolve({...x.receipt('confirmed'),request_id:'wrong'});await pending;assert.equal(x.world.inventory_operation.status,'unconfirmed');assert.equal(x.refreshes,1);
 x=fixture();const previous={original_epoch:6,prior_session:true,operation:{kind:'pickup_item',request_id:'old',status:'unconfirmed',drop:copy(x.world.drops[4])}};x.world.inventory_previous=previous;x.world.inventory.pocket[0]=copy(item);x.ui.sync(x.world);assert.equal(x.world.inventory_operation,null);assert.match(x.$('battle-status').textContent,/上次普通拾取记录：确认不完整.*仅供核对.*不会补记旧请求成功/);assert.equal(x.calls.length,0);assert.deepEqual(x.world.inventory_previous,previous);x.ui.event({type:'inventory_operation',epoch:6,operation:{...previous.operation,status:'confirmed'}});assert.equal(x.world.inventory_operation,null);
 x.ui.event({type:'inventory_operation',epoch:7,operation:{...previous.operation,prior_session:true,status:'confirmed'}});assert.equal(x.world.inventory_operation,null,'prior-session receipt cannot become the active result');
 x=fixture();await x.ui.pickup();x.world.inventory_operation.status='unconfirmed';x.ui.sync(x.world);assert.match(x.$('battle-status').textContent,/确认不完整/);assert.equal(x.calls.length,1,'snapshot projects its receipt without another POST');
 x=fixture();await x.ui.pickup();const contradictory={...x.receipt('confirmed'),recovery_required:true,reason:'rejection_after_evidence'};x.ui.event({type:'inventory_operation',epoch:7,operation:contradictory});assert.equal(x.world.inventory_operation.status,'confirmed');assert.match(x.$('battle-status').textContent,/后续矛盾.*核对.*不会自动重发/);assert.match(x.$('inventory-status').textContent,/后续矛盾/);assert.equal(x.calls.length,1);
 x.world.inventory_operation=null;x.world.inventory_previous={original_epoch:6,prior_session:true,operation:contradictory};x.ui.sync(x.world);assert.match(x.$('battle-status').textContent,/已确认.*后续消息与原结果矛盾.*核对恢复后的背包/);assert.match(x.$('inventory-status').textContent,/不会补记旧请求成功/);assert.equal(x.calls.length,1);
 // A same-epoch server receipt is not proof this page initiated its request.
 const restored=(f,status='confirmed',kind='pickup_item')=>({kind,request_id:'11111111-1111-4111-8111-111111111111',epoch:7,status,drop:copy(f.world.drops[4])});
 for(const kind of ['pickup_item','pickup_core'])for(const status of ['confirmed','pending','rejected','conflict','unconfirmed']){
  x=fixture();const receipt=restored(x,status,kind);x.world.inventory_operation=receipt;x.ui.sync(x.world);
  assert.match(x.$('battle-status').textContent,/^恢复的.*拾取记录/);assert.match(x.$('inventory-status').textContent,/本页未发起新的拾取/);assert.doesNotMatch(x.$('battle-status').textContent,/服务器已确认取得/);
  assert.deepEqual(copy(x.world.inventory_operation),receipt);assert.equal(x.ui.selected,null);assert.equal(x.ui.selectedDrop,null);assert.equal(x.$('combat-log').textContent,'普通攻击结果将在这里显示');assert.equal(x.calls.length,0);
  x.ui.event({type:'inventory_operation',epoch:7,operation:copy(receipt)});assert.match(x.$('battle-status').textContent,/^恢复的/);assert.equal(x.calls.length,0);
 }
 x=fixture();x.world.inventory_operation=restored(x,'pending');x.ui.sync(x.world);assert.equal(x.$('drop-pickup').disabled,true);
 x.event({...x.world.inventory_operation,status:'confirmed'});assert.match(x.$('battle-status').textContent,/恢复的普通拾取记录：已确认/);assert.equal(x.calls.length,0);
 // A fresh deliberate request gets its own wording; an old ID cannot borrow it.
 const oldReceipt=copy(x.world.inventory_operation);x.ui.selectDrop('4');await x.ui.pickup();const localReceipt=x.receipt('confirmed');assert.equal(x.calls.length,1);
 x.event(oldReceipt);assert.match(x.$('battle-status').textContent,/^恢复的/);x.event(localReceipt);assert.match(x.$('battle-status').textContent,/^服务器已确认取得物品/);
 x.ui.sync(x.world);assert.match(x.$('battle-status').textContent,/^恢复的/);x.event(localReceipt);assert.match(x.$('battle-status').textContent,/^恢复的/);assert.equal(x.calls.length,1);
 // Even reusing the same request text cannot retain ownership across a new epoch.
 x.live.epoch++;x.ui.sync({...x.world,inventory_operation:null});x.ui.event({type:'inventory_operation',epoch:8,operation:{...localReceipt,epoch:8}});assert.match(x.$('battle-status').textContent,/^恢复的/);assert.equal(x.calls.length,1);
 // Restored unknown/conflict stays locked; display changes never rewrite receipt fields.
 for(const status of ['pending','conflict','unconfirmed']){
  x=fixture();const receipt={...restored(x,status),recovery_required:true};x.world.inventory_operation=receipt;x.ui.sync(x.world);x.ui.selectDrop('4');
  assert.match(x.$('battle-status').textContent,/恢复的.*后续矛盾.*核对.*不会自动重发/);await assert.rejects(x.ui.pickup());assert.equal(x.calls.length,0);assert.deepEqual(copy(x.world.inventory_operation),receipt);
 }
 // Full bags are a conservative normal-page refusal, not a server stack rule.
 const fillBag=f=>{f.world.inventory.pocket=Object.fromEntries(Array.from({length:80},(_,slot)=>[slot,{...item,slot}]))};
 // A post-combat position check is not actionable for a blocked item.
 x=fixture();fillBag(x);x.live.motion.get(0).position_requires_resync=true;x.ui.paint();
 assert.equal(x.$('drop-pickup').textContent,'背包已满');
 assert.equal(x.$('drop-pickup').disabled,true);
 await assert.rejects(x.ui.pickup(),/背包已满/);assert.equal(x.calls.length,0);
 x.world.pets_snapshot_complete=true;x.world.pets={};
 x.world.drops[5]={...x.world.drops[4],id:5,kind:1,resource:2,variant:1};
 x.ui.selectDrop('5');
 assert.equal(x.$('drop-capacity-note').textContent,'');
 assert.equal(x.$('drop-pickup').disabled,false);
 assert.equal(x.$('drop-pickup').textContent,'先核对位置（未拾取）');
 x.ui.selectDrop('4');delete x.world.inventory.pocket[79];x.ui.paint();
 assert.equal(x.$('drop-pickup').textContent,'先核对位置（未拾取）');
 assert.equal(x.calls.length,0);
 for(const phase of ['selection','approach','prewrite']){
  x=fixture(phase==='approach'?[20,10]:[10,10]);let moves=0;x.view.command=()=>{moves++};
  if(phase==='selection'){fillBag(x);x.ui.paint();assert.equal(x.$('drop-pickup').disabled,true);assert.match(x.$('drop-capacity-note').textContent,/背包已满.*整理/)}
  if(phase==='approach')x.wait=()=>fillBag(x);
  if(phase==='prewrite'){const ready=x.ui.corePositionReady.bind(x.ui);let n=0;x.ui.corePositionReady=d=>{if(++n===2)fillBag(x);return ready(d)}}
  await assert.rejects(x.ui.pickup(),/背包已满/);assert.equal(x.calls.length,0);assert.equal(x.world.inventory_operation,null);
  assert.equal(x.world.drops[4].generation,3);assert.equal(x.world.drops[4].count,1);
  assert.equal(Object.keys(x.world.inventory.pocket).length,80);assert.deepEqual(x.world.pickup_pending,{});
  if(phase==='selection')assert.equal(moves,0,'do not approach a drop when bag is already full');
 }
 x=fixture();fillBag(x);delete x.world.inventory.pocket[79];x.ui.paint();assert.equal(x.$('drop-pickup').disabled,false);assert.equal(x.$('drop-capacity-note').textContent,'');await x.ui.pickup();assert.equal(x.calls.length,1);
 // Later full inventory cannot change or replay an already submitted request.
 x=fixture();flight=deferred(x);pending=x.ui.pickup();fillBag(x);flight.resolve(x.receipt('confirmed'));await pending;assert.equal(x.calls.length,1);assert.equal(x.world.inventory_operation.status,'confirmed');
 console.log('Ordinary pickup UI: UUID/expected, generation-bound approach, position proof, shared lock, receipts, old context, cancellation, unknown refresh and 16 restored-receipt groups passed (synthetic only)');
})().catch(error=>{console.error(error);process.exitCode=1});
