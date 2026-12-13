const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/inventory-transfer-ui.js','utf8');
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.value='';this.textContent='';this.disabled=false}
 set innerHTML(value){throw Error('HTML parsing forbidden')}
 replaceChildren(...children){this.children=children}
}
const item=(slot,count=10,extra={})=>({slot,item:3704,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0,...extra});
const clone=x=>JSON.parse(JSON.stringify(x));
const TRANSFER_ITEMS=[311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391];
const capability=()=>({profile_id:'ordinary-stack-transfer-v1',items:[...TRANSFER_ITEMS],max_count:999});
const history=(status='unconfirmed')=>({original_epoch:6,prior_session:true,operation:{kind:'transfer',request_id:'previous-transfer',source_slot:1,target_slot:2,count:1,item:item(1),target_item:null,mode:'split',status}});
function fixture(pocket={1:item(1),3:item(3,990)},cap){
 const nodes=new Map(),calls=[];let serial=0,refreshes=0,eventId=0;
 const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element('div'));return nodes.get(id)},createElement(tag){return new Element(tag)}};
 const win={},ctx=vm.createContext({window:win,document,crypto:{randomUUID:()=>`uuid-${++serial}`}});vm.runInContext(source,ctx);
 const live={ready:true,epoch:7,generation:1,post(path,body){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});calls.push({path,body,resolve,reject});return promise},refresh(){refreshes++}};
 const w={inventory:{pocket,equipment:{}},player:{hp:100,gold:500},pets_snapshot_complete:true,skills_snapshot_complete:true,pickup_pending:{},inventory_operation:null,skill_operation:null,shop_operation:null};
 const ui=new win.InventoryTransferUI({live});ui.sync({epoch:7,ready:true,world:w,inventory_transfer_capability:cap});
 const node=id=>nodes.get('inventory-transfer-'+id),event=e=>ui.event({epoch:live.epoch,id:++eventId,...e});
 const choose=(s=1,t=2,q='1')=>{node('source').onchange({target:{value:String(s)}});node('target').onchange({target:{value:String(t)}});node('count').oninput({target:{value:q}})};
 const operation=(status,extra={})=>{event({type:'inventory_operation',operation:{...clone(ui.operation),status,...extra}})};
 return {ui,live,w,win,nodes,node,calls,event,choose,operation,get refreshes(){return refreshes}};
}
const rejected=()=>Object.assign(Error('<拒绝> 源槽已经改变'),{serverRejected:true});
let groups=0;async function check(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await check('starter draft blocks transfer without appearing as transfer local work',async()=>{
  const f=fixture();f.choose();f.win.starterRewardUI={busy:true};f.ui.paint();
  assert.equal(f.ui.locked(),true);assert.equal(f.ui.localBusy(),false);
  assert.equal(f.node('confirm').disabled,true);await f.ui.confirm();assert.equal(f.calls.length,0);
  f.ui.uncertain=true;assert.equal(f.ui.localBusy(),true);
  f.ui.uncertain=false;f.win.starterRewardUI.busy=false;assert.equal(f.ui.locked(),false);
 });
 await check('blank quantity and all selection/cancel actions send zero requests',async()=>{
  const f=fixture(),before=JSON.stringify(f.w);assert.equal(f.node('count').value,'');assert.equal(f.node('confirm').disabled,true);
  f.choose();assert.equal(f.node('confirm').disabled,false);assert.match(f.node('preview').textContent,/源槽 1 10 → 9.*目标槽 2 0 → 1.*总数 10 不变/);
  f.node('cancel').onclick();assert.equal(f.ui.choice,null);assert.equal(f.node('count').value,'');assert.equal(f.calls.length,0);assert.equal(JSON.stringify(f.w),before);
 });
 await check('split exact body and no optimistic asset edits',async()=>{
  for(const count of ['1','9']){
   const f=fixture(),before=JSON.stringify(f.w);f.choose(1,2,count);const task=f.ui.confirm();
   assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/inventory/transfer');
   assert.deepEqual(clone(f.calls[0].body),{epoch:7,request_id:'uuid-1',source_slot:1,target_slot:2,count:Number(count),expected_source:item(1),expected_target:null});
   assert.equal(JSON.stringify(f.w),before);assert.equal(f.ui.operation.status,'pending');assert.equal(f.node('confirm').disabled,true);
   f.calls[0].resolve({status:'pending'});await task;assert.equal(f.ui.operation.status,'pending');assert.equal(JSON.stringify(f.w),before);
  }
 });
 await check('merge allows source exhaustion and capacity equality; exact full records',async()=>{
  for(const [s,t,q]of [[10,990,'9'],[9,990,'9'],[1,1,'1']]){
   const f=fixture({1:item(1,s),3:item(3,t)});f.choose(1,3,q);assert.ok(f.ui.choice);
   assert.match(f.node('preview').textContent,new RegExp(`源槽 1 ${s} → ${s-Number(q)}.*目标槽 3 ${t} → ${t+Number(q)}`));
   const task=f.ui.confirm();assert.deepEqual(clone(f.calls[0].body),{epoch:7,request_id:'uuid-1',source_slot:1,target_slot:3,count:Number(q),expected_source:item(1,s),expected_target:item(3,t)});
   f.calls[0].resolve({status:'pending'});await task;
  }
 });
 await check('strict quantities reject bool numeric values whitespace decimals overflow and split-full',async()=>{
  for(const q of ['', '0','-1','1.0','1e0',' 1','1 ','+1','01','1000','10','999',true,1]){
   const f=fixture();f.choose(1,2,q);assert.equal(f.ui.choice,null,String(q));await f.ui.confirm();assert.equal(f.calls.length,0,String(q));
  }
  for(const q of ['10','11','999']){const f=fixture();f.choose(1,3,q);await f.ui.confirm();assert.equal(f.calls.length,0)}
  const f=fixture({1:item(1,999)});f.choose(1,2,'998');assert.ok(f.ui.choice);
 });
 await check('ordinary fixed source requires all exact zero attributes, bounded counts and slots',async()=>{
  for(const extra of [{item:806},{option:1},{option_level:1},{duration:1},{synergy:1},{synergy_level:1},{count:0},{count:1000},{count:true},{option:false},{slot:2},{other:0}]){
   const f=fixture({1:item(1,10,extra)});f.choose();await f.ui.confirm();assert.equal(f.calls.length,0,JSON.stringify(extra));
  }
  const f=fixture();for(const index of [-1,80,true,'01','1e0']){f.ui.selectSource(index);assert.equal(f.ui.source,null)}
 });
 await check('same slot full target incompatible target and split count-one never confirm',async()=>{
  for(const target of [item(3,999),item(3,1,{item:806}),item(3,1,{duration:1}),item(3,1,{option:2})]){
   const f=fixture({1:item(1),3:target});f.choose(1,3);await f.ui.confirm();assert.equal(f.calls.length,0);
  }
  const f=fixture();f.choose(1,1);await f.ui.confirm();assert.equal(f.calls.length,0);
  const one=fixture({1:item(1,1)});one.choose();assert.equal(one.ui.target,null);assert.equal(one.calls.length,0);
 });
 await check('changing source target or quantity replaces prior choice and resets quantity on slot change',async()=>{
  const f=fixture();f.choose();const old=f.ui.choice;f.ui.setQuantity('2');assert.notEqual(f.ui.choice,old);assert.equal(f.ui.choiceValid(old),false);
  f.ui.selectTarget(3);assert.equal(f.ui.choice,null);assert.equal(f.node('count').value,'');f.ui.setQuantity('2');assert.ok(f.ui.choice);
  f.ui.selectSource(3);assert.equal(f.ui.target,null);assert.equal(f.ui.choice,null);assert.equal(f.calls.length,0);
 });
 await check('authoritative source and target changes invalidate unsent selection',async()=>{
  for(const slot of [1,2]){const f=fixture();f.choose();f.event({type:'inventory_delta',slot,item:item(slot,3)});assert.equal(f.ui.choice,null);await f.ui.confirm();assert.equal(f.calls.length,0);assert.match(f.node('status').textContent,/已变化/)}
  const f=fixture();f.choose();f.event({type:'inventory',inventory:{pocket:{1:item(1,11)}}});assert.equal(f.ui.choice,null);
 });
 await check('partial 85 and unrelated drop events preserve sent ownership and pending status',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm(),before=JSON.stringify(f.w);
  f.event({type:'inventory_delta',slot:1,item:item(1,9)});f.event({type:'drop_removed',drop_id:1});f.ui.cancel();assert.equal(f.ui.operation.status,'pending');
  f.calls[0].resolve({status:'pending'});await task;assert.equal(f.ui.operation.status,'pending');assert.equal(f.calls.length,1);assert.equal(JSON.stringify(f.w),before);
 });
 await check('close before explicit HTTP rejection retains ownership and unlocks with safe literal reason',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm();f.operation('pending');f.w.inventory_operation=clone(f.ui.operation);f.ui.cancel();f.event({type:'inventory_delta',slot:1,item:item(1,9)});
  f.calls[0].reject(rejected());await task;assert.equal(f.ui.operation.status,'rejected');assert.equal(f.ui.locked(),false);assert.match(f.node('status').textContent,/<拒绝> 源槽已经改变/);assert.equal(f.refreshes,0);
 });
 await check('close before unknown HTTP refreshes once without re-posting or changing assets',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm(),before=JSON.stringify(f.w);f.ui.cancel();f.calls[0].reject(Error('lost'));await task;
  assert.equal(f.refreshes,1);assert.equal(f.calls.length,1);assert.equal(f.ui.locked(),true);assert.equal(JSON.stringify(f.w),before);assert.match(f.node('status').textContent,/不会自动重发/);
 });
 await check('HTTP terminal payload is not proof; reads authority and remains pending',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm();f.calls[0].resolve({...clone(f.ui.operation),status:'confirmed'});await task;
  assert.equal(f.ui.operation.status,'pending');assert.equal(f.refreshes,1);
 });
 await check('SSE terminal beats all late HTTP outcomes and later pending events',async()=>{
  for(const status of ['confirmed','rejected','conflict','unconfirmed'])for(const result of ['pending','confirmed','reject','unknown']){
   const f=fixture();f.choose();const task=f.ui.confirm();f.operation(status);f.ui.cancel();
   if(result==='reject')f.calls[0].reject(rejected());else if(result==='unknown')f.calls[0].reject(Error('lost'));else f.calls[0].resolve({status:result});
   await task;assert.equal(f.ui.operation.status,status);assert.equal(f.refreshes,0);f.operation('pending');assert.equal(f.ui.operation.status,status);
  }
 });
 await check('new request cannot be overwritten by old ID even after its own terminal',async()=>{
  const f=fixture();f.choose();const first=f.ui.confirm(),old=clone(f.ui.operation);f.operation('confirmed');f.choose();const second=f.ui.confirm();
  f.event({type:'inventory_operation',operation:{...old,status:'conflict'}});assert.equal(f.ui.operation.request_id,'uuid-2');
  f.operation('confirmed');f.event({type:'inventory_operation',operation:{...old,status:'unconfirmed'}});assert.equal(f.ui.operation.request_id,'uuid-2');
  f.calls[0].reject(Error('old'));f.calls[1].resolve({status:'pending'});await Promise.all([first,second]);assert.equal(f.refreshes,0);
 });
 await check('old epoch stream world HTTP and event IDs cannot overwrite replacement snapshot',async()=>{
  for(const change of ['epoch','stream','world']){
   const f=fixture();f.choose();const task=f.ui.confirm(),old=clone(f.ui.operation);
   if(change==='epoch')f.live.epoch++;if(change==='stream')f.live.generation++;
   f.ui.sync({epoch:f.live.epoch,world:{...clone(f.w),inventory_operation:{...old,status:'confirmed'}},last_event_id:30});
   const before=JSON.stringify(f.ui.operation);f.calls[0].reject(Error('old'));await task;assert.equal(JSON.stringify(f.ui.operation),before);assert.equal(f.refreshes,0);
   f.ui.event({type:'inventory_delta',epoch:f.live.epoch,id:29,slot:1,item:item(1,1)});assert.equal(f.ui.pocket[1].count,10);
   f.ui.event({type:'inventory_delta',epoch:f.live.epoch-1,id:31,slot:1,item:item(1,1)});assert.equal(f.ui.pocket[1].count,10);
   f.ui.event({type:'inventory_delta',epoch:f.live.epoch+1,id:32,slot:1,item:item(1,1)});assert.equal(f.ui.pocket[1].count,10);
  }
 });
 await check('same epoch refresh retains authority and new epoch never replays old request',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm();f.operation('confirmed');const op=clone(f.ui.operation);f.ui.clear();f.live.generation++;
  f.ui.sync({epoch:7,world:{...clone(f.w),inventory_operation:{...op,status:'pending'}}});assert.equal(f.ui.operation.status,'confirmed');
  f.live.epoch++;f.ui.sync({epoch:8,world:clone(f.w)});assert.equal(f.ui.operation,null);assert.equal(f.ui.choice,null);assert.equal(f.calls.length,1);
  f.calls[0].reject(Error('old'));await task;assert.equal(f.refreshes,0);
 });
 await check('shared unresolved inventory skill shop and pickup locks block all confirms',async()=>{
  for(const type of ['inventory_operation','skill_operation','shop_operation'])for(const status of ['pending','conflict','unconfirmed']){
   const f=fixture();f.choose();f.w[type]={status,request_id:'other'};await f.ui.confirm();assert.equal(f.calls.length,0,`${type} ${status}`);
  }
  const f=fixture();f.choose();f.event({type:'pickup_requested',drop_id:0});await f.ui.confirm();assert.equal(f.calls.length,0);
 });
 await check('live ready and both complete snapshot barriers fail closed',async()=>{
  for(const flag of ['pets_snapshot_complete','skills_snapshot_complete']){const f=fixture();f.w[flag]=false;f.ui.sync({epoch:7,world:f.w});f.choose();await f.ui.confirm();assert.equal(f.calls.length,0)}
  for(const type of ['pet_snapshot','skills_state']){const f=fixture();f.choose();f.event({type,complete:false});await f.ui.confirm();assert.equal(f.calls.length,0)}
  const f=fixture();f.choose();f.live.ready=false;await f.ui.confirm();assert.equal(f.calls.length,0);
 });

 await check('terminal authority unlocks even if another consumer still holds its pending projection',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm();f.w.inventory_operation=clone(f.ui.operation);f.operation('confirmed');
  assert.equal(f.ui.locked(),false);f.calls[0].reject(Error('old'));await task;assert.equal(f.refreshes,0);
 });
 await check('live refresh synchronously clears UI but preserves pending until same-epoch authority',async()=>{
  const f=fixture();f.live.refresh=()=>{f.live.generation++;f.live.ready=false;f.ui.event({type:'phase',phase:'reconnecting'})};
  f.choose();const task=f.ui.confirm();const op=clone(f.ui.operation);f.ui.cancel();f.calls[0].reject(Error('lost'));await task;
  assert.equal(f.ui.world,null);assert.equal(f.ui.operation.status,'pending');assert.equal(f.calls.length,1);
  f.ui.sync({epoch:7,ready:true,world:{...clone(f.w),inventory_operation:{...op,status:'unconfirmed'}}});f.live.ready=true;f.ui.event({type:'ready'});
  assert.equal(f.ui.operation.status,'unconfirmed');assert.equal(f.ui.locked(),true);assert.equal(f.calls.length,1);
 });
 await check('refresh failure is readable; malformed operation cannot manufacture success',async()=>{
  const f=fixture();f.live.refresh=()=>{throw Error('offline')};f.choose();const task=f.ui.confirm();f.calls[0].reject(Error('lost'));await task;
  assert.match(f.node('status').textContent,/刷新未完成/);assert.equal(f.ui.operation.status,'pending');
  f.operation('confirmed',{item:3704});assert.equal(f.ui.operation.status,'pending');
 });
 await check('same epoch authoritative snapshot supersedes pending and retires older IDs',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm(),old=clone(f.ui.operation);
  f.ui.sync({epoch:7,world:{...clone(f.w),inventory_operation:{...old,request_id:'newer',status:'confirmed'}}});
  f.event({type:'inventory_operation',operation:{...old,status:'conflict'}});assert.equal(f.ui.operation.request_id,'newer');
  f.calls[0].reject(rejected());await task;assert.equal(f.ui.operation.status,'confirmed');
 });
 await check('full bag still allows compatible merge without free-slot requirement',async()=>{
  const pocket=Object.fromEntries(Array.from({length:80},(_,i)=>[i,item(i,1,{item:806})]));pocket[1]=item(1,4);pocket[3]=item(3,5);
  const f=fixture(pocket);f.choose(1,3,'4');assert.ok(f.ui.choice);assert.equal(f.ui.choice.mode,'merge');
 });

 await check('HTTP rejection is not authority and cannot mask subsequent authoritative snapshot',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm(),op=clone(f.ui.operation);f.calls[0].reject(rejected());await task;
  f.ui.sync({epoch:7,world:{...clone(f.w),inventory_operation:{...op,status:'confirmed'}}});assert.equal(f.ui.operation.status,'confirmed');
 });

 await check('same epoch snapshot without operation preserves in-flight rejection ownership',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm();f.live.generation++;
  f.ui.sync({epoch:7,world:clone(f.w)});f.calls[0].reject(rejected());await task;
  assert.equal(f.ui.operation.status,'rejected');assert.equal(f.ui.locked(),false);
 });
 await check('same epoch snapshot without operation preserves unknown HTTP recovery',async()=>{
  const f=fixture();f.choose();const task=f.ui.confirm();f.live.generation++;
  f.ui.sync({epoch:7,world:clone(f.w)});f.calls[0].reject(Error('lost'));await task;
  assert.equal(f.refreshes,1);assert.equal(f.calls.length,1);assert.equal(f.ui.locked(),true);
 });

 await check('HTTP outcomes during refresh are buffered until same-epoch snapshot without replay',async()=>{
  for(const rejection of [true,false]){
   const f=fixture();f.choose();const task=f.ui.confirm();f.live.generation++;f.live.ready=false;f.ui.clear();
   f.calls[0].reject(rejection?rejected():Error('lost'));await task;assert.equal(f.ui.operation.status,'pending');assert.equal(f.refreshes,0);
   f.ui.sync({epoch:7,world:clone(f.w)});f.live.ready=true;f.ui.event({type:'ready'});await Promise.resolve();
   assert.equal(f.ui.operation.status,rejection?'rejected':'pending');assert.equal(f.refreshes,rejection?0:1);assert.equal(f.calls.length,1);
  }
 });
 await check('buffered old HTTP cannot overwrite new epoch or authoritative terminal snapshot',async()=>{
  for(const replacement of ['epoch','terminal']){
   const f=fixture();f.choose();const task=f.ui.confirm(),op=clone(f.ui.operation);f.live.generation++;f.ui.clear();
   f.calls[0].reject(rejected());await task;
   if(replacement==='epoch')f.live.epoch++;
   f.ui.sync({epoch:f.live.epoch,world:{...clone(f.w),inventory_operation:replacement==='terminal'?{...op,status:'confirmed'}:null}});
   assert.equal(f.ui.operation?.status,replacement==='terminal'?'confirmed':undefined);assert.equal(f.refreshes,0);
  }
 });
 await check('automatic recovery restores independent history without a request or an asset edit',async()=>{
  for(const outcome of ['pending','confirmed','reject','unknown']){
   const f=fixture();f.choose();const task=f.ui.confirm(),old=clone(f.ui.operation);
   f.operation('unconfirmed');f.live.ready=false;f.event({type:'phase',phase:'reconnecting'});
   f.live.epoch=8;f.live.generation++;f.live.ready=true;
   const previous={original_epoch:7,prior_session:true,operation:{...old,status:'unconfirmed'}},world={...clone(f.w),inventory:{pocket:{1:item(1,9),2:item(2,1)},equipment:{}},inventory_previous:previous},before=JSON.stringify(world);
   f.ui.sync({epoch:8,ready:true,world});
   assert.equal(f.ui.operation,null);assert.equal(f.ui.flight,null);assert.equal(f.ui.uncertain,false);assert.equal(f.ui.locked(),false);assert.equal(f.ui.choice,null);
   assert.deepEqual(clone(f.ui.previous),previous);assert.match(f.node('status').textContent,/此前操作未完整确认；当前背包已重新同步，请核对后重新选择/);
   assert.equal(JSON.stringify(world),before);assert.equal(f.ui.pocket[1].count,9);assert.equal(f.ui.pocket[2].count,1);
   if(outcome==='reject')f.calls[0].reject(rejected());else if(outcome==='unknown')f.calls[0].reject(Error('old'));else f.calls[0].resolve({status:outcome});
   await task;assert.equal(f.ui.operation,null);assert.equal(f.ui.previous.operation.status,'unconfirmed');assert.equal(f.refreshes,0);assert.equal(f.calls.length,1);
  }
 });
 await check('fresh page restores split and merge history solely from the snapshot',async()=>{
  for(const status of ['unconfirmed','conflict'])for(const mode of ['split','merge']){
   const f=fixture(),previous=history(status);if(mode==='merge')Object.assign(previous.operation,{mode,target_slot:3,target_item:item(3,990)});
   const world={...clone(f.w),inventory_previous:previous};f.ui.sync({epoch:7,ready:true,world});
   assert.deepEqual(clone(f.ui.previous),previous);assert.equal(f.ui.operation,null);assert.equal(f.ui.locked(),false);assert.match(f.node('status').textContent,/上次记录：/);
   assert.match(f.node('status').textContent,mode==='merge'?/合并 1 个/:/拆分 1 个/);assert.match(f.node('status').textContent,status==='conflict'?/结果冲突，未完整确认/:/此前操作未完整确认/);
   assert.equal(f.calls.length,0);assert.equal(f.refreshes,0);
   previous.operation.status='confirmed';previous.operation.item.count=123;assert.equal(f.ui.previous.operation.status,status);assert.equal(f.ui.previous.operation.item.count,10);
  }
 });
 await check('current intent and its terminal result take precedence over history',async()=>{
  const f=fixture(),previous=history();f.ui.sync({epoch:7,ready:true,world:{...clone(f.w),inventory_previous:previous}});
  f.choose();assert.equal(f.node('confirm').disabled,false);assert.match(f.node('status').textContent,/上次记录/);
  const task=f.ui.confirm();assert.equal(f.calls.length,1);assert.equal(f.ui.operation.status,'pending');assert.doesNotMatch(f.node('status').textContent,/上次记录|当前背包已重新同步/);
  f.operation('confirmed');f.calls[0].resolve({status:'pending'});await task;
  assert.match(f.node('status').textContent,/服务器已确认数量转移/);assert.doesNotMatch(f.node('status').textContent,/上次记录/);assert.deepEqual(clone(f.ui.previous),previous);
  const op=clone(f.ui.operation);f.ui.sync({epoch:7,ready:true,world:{...clone(f.w),inventory_previous:previous,inventory_operation:op}});
  assert.equal(f.ui.operation.status,'confirmed');assert.doesNotMatch(f.node('status').textContent,/上次记录/);assert.equal(f.refreshes,0);
 });
 await check('old HTTP and historical SSE cannot replace a new request after recovery',async()=>{
  for(const rejectedOld of [true,false]){
   const f=fixture();f.choose();const first=f.ui.confirm(),old=clone(f.ui.operation);
   f.ui.clear();f.live.epoch=8;f.live.generation++;
   const previous={original_epoch:7,prior_session:true,operation:{...old,status:'unconfirmed'}};
   f.ui.sync({epoch:8,ready:true,world:{...clone(f.w),inventory_previous:previous}});f.choose();const second=f.ui.confirm();
   const current=clone(f.ui.operation),flight=f.ui.flight;
   f.event({type:'inventory_operation',operation:{...old,status:'confirmed',epoch:8}});
   if(rejectedOld)f.calls[0].reject(rejected());else f.calls[0].reject(Error('old network'));
   await first;assert.deepEqual(clone(f.ui.operation),current);assert.equal(f.ui.flight,flight);assert.equal(f.ui.locked(),true);assert.equal(f.refreshes,0);assert.deepEqual(clone(f.ui.previous),previous);
   f.operation('confirmed');f.calls[1].resolve({status:'pending'});await second;
   assert.equal(f.ui.operation.request_id,'uuid-2');assert.equal(f.ui.operation.status,'confirmed');assert.equal(f.ui.previous.operation.status,'unconfirmed');assert.equal(f.calls.length,2);
  }
 });
 await check('late historical events cannot create current intent or rewrite frozen history',async()=>{
  const f=fixture(),previous=history();f.ui.sync({epoch:7,ready:true,world:{...clone(f.w),inventory_previous:previous},last_event_id:20});
  for(const epoch of [6,7,8])for(const status of ['pending','confirmed','unconfirmed','conflict']){
   f.ui.event({type:'inventory_operation',epoch,id:30+['pending','confirmed','unconfirmed','conflict'].indexOf(status),operation:{...previous.operation,status}});
   assert.equal(f.ui.operation,null);assert.deepEqual(clone(f.ui.previous),previous);assert.equal(f.ui.locked(),false);
  }
  f.ui.event({type:'inventory_previous',epoch:7,id:40,previous:history('conflict')});assert.deepEqual(clone(f.ui.previous),previous);
  f.live.generation++;f.ui.event({type:'inventory_operation',epoch:7,id:41,operation:{...previous.operation,status:'confirmed'}});assert.equal(f.ui.operation,null);
  assert.equal(f.calls.length,0);assert.equal(f.refreshes,0);
 });
 await check('malformed historical envelopes and unsupported terminal states fail closed',async()=>{
  const bad=[null,[],true,'history',{}, {...history(),extra:true}];
  for(const epoch of [true,false,'6',6.5,-1,7,8,Number.MAX_SAFE_INTEGER+1])bad.push({...history(),original_epoch:epoch});
  for(const prior_session of [false,1,'true',null])bad.push({...history(),prior_session});
  for(const operation of [null,[],true,'history',{},...['pending','confirmed','rejected','<img>'].map(status=>({...history().operation,status}))])bad.push({...history(),operation});
  for(const extra of [{epoch:7},{epoch:'6'},{request_id:'<img src=x onerror=alert(1)>'},{request_id:'x'.repeat(81)},{kind:'move'},{source_slot:true},{target_slot:1},{target_slot:80},{count:true},{count:10},{item:3704},{item:item(1,10,{duration:1})},{mode:'merge'},{target_item:item(2)}])bad.push({...history(),operation:{...history().operation,...extra}});
  for(const previous of bad){
   const f=fixture();f.ui.sync({epoch:7,ready:true,world:{...clone(f.w),inventory_previous:previous}});
   assert.equal(f.ui.previous,null,JSON.stringify(previous));assert.equal(f.ui.operation,null);assert.equal(f.ui.locked(),false);assert.doesNotMatch(f.node('status').textContent,/上次记录|当前背包已重新同步|<img/);assert.equal(f.calls.length,0);
  }
 });
 await check('history waits for complete live authority and never bypasses existing locks',async()=>{
  for(const flag of ['pets_snapshot_complete','skills_snapshot_complete']){
   const f=fixture();f.ui.sync({epoch:7,ready:true,world:{...clone(f.w),inventory_previous:history(),[flag]:false}});
   assert.doesNotMatch(f.node('status').textContent,/当前背包已重新同步/);assert.equal(f.node('source').disabled,true);assert.equal(f.calls.length,0);
  }
  const f=fixture();f.ui.sync({epoch:7,ready:false,world:{...clone(f.w),inventory_previous:history()}});assert.doesNotMatch(f.node('status').textContent,/当前背包已重新同步/);
  f.ui.sync({epoch:7,ready:true,world:{...clone(f.w),inventory_previous:history(),skill_operation:{status:'pending',request_id:'skill'}}});f.choose();await f.ui.confirm();assert.equal(f.ui.locked(),true);assert.equal(f.calls.length,0);
 });
 await check('clear removes history until a fresh snapshot and null or absent history replaces it',async()=>{
  const f=fixture(),world={...clone(f.w),inventory_previous:history()};f.ui.sync({epoch:7,ready:true,world});f.ui.clear();
  assert.equal(f.ui.previous,null);assert.doesNotMatch(f.node('status').textContent,/上次记录|当前背包已重新同步/);
  f.ui.event({type:'ready'});assert.equal(f.ui.previous,null);
  f.live.generation++;f.ui.sync({epoch:7,ready:true,world});assert.match(f.node('status').textContent,/上次记录/);
  f.ui.sync({epoch:6,ready:true,world:{...world,inventory_previous:null}});assert.ok(f.ui.previous);
  f.ui.sync({epoch:7,ready:true,world:{...world,inventory_previous:null}});assert.equal(f.ui.previous,null);
  f.ui.sync({epoch:7,ready:true,world});f.ui.sync({epoch:7,ready:true,world:clone(f.w)});assert.equal(f.ui.previous,null);assert.equal(f.calls.length,0);assert.equal(f.refreshes,0);
 });
 await check('plain single swaps auto-preview one and cancel without posting',async()=>{
  const a=item(3,1,{item:5904}),b=item(4,1,{item:5905}),f=fixture({3:a,4:b});
  f.ui.selectSource('3');f.ui.selectTarget('4');assert.equal(f.ui.choice.mode,'swap');
  assert.equal(f.node('count').value,'1');assert.equal(f.node('count').disabled,true);
  assert.match(f.node('preview').textContent,/交换槽 3.*5904.*槽 4.*5905/);
  assert.equal(f.node('confirm').textContent,'确认交换');f.ui.cancel();assert.equal(f.calls.length,0);
 });
 await check('swap posts once, changes only on authority, and late HTTP cannot undo confirmation',async()=>{
  const a=item(3,1,{item:5904}),b=item(4,1,{item:5905}),f=fixture({3:a,4:b});f.choose(3,4);
  const task=f.ui.confirm();await f.ui.confirm();assert.equal(f.calls.length,1);
  assert.deepEqual(clone(f.calls[0].body),{epoch:7,request_id:'uuid-1',source_slot:3,target_slot:4,count:1,expected_source:a,expected_target:b});
  assert.equal(f.ui.pocket[3].item,5904);f.event({type:'inventory_delta',slot:3,item:{...b,slot:3}});assert.equal(f.ui.operation.status,'pending');
  f.event({type:'inventory_delta',slot:4,item:{...a,slot:4}});f.operation('confirmed');
  f.calls[0].reject(rejected());await task;assert.equal(f.ui.operation.status,'confirmed');assert.match(f.node('status').textContent,/确认物品交换/);
 });
 await check('swap names come from the shared item catalog as literal text',async()=>{
  const f=fixture({3:item(3,1,{item:5904}),4:item(4,1,{item:5905})});
  f.win.GAME_CATALOG={items:{5904:{name:'青铜头盔'},5905:{name:'<原物品名>'}}};f.choose(3,4);
  assert.match(f.node('preview').textContent,/青铜头盔.*<原物品名>/);assert.equal(f.calls.length,0);
 });
 await check('same-item, timed or modified singles never create swap choices',async()=>{
  for(const changes of [{item:5904},{duration:1},{option:1},{count:2}]){
   const f=fixture({3:item(3,1,{item:5904}),4:item(4,1,{item:5905,...changes})});f.choose(3,4);assert.equal(f.ui.choice,null);await f.ui.confirm();assert.equal(f.calls.length,0);
  }
 });
 await check('swap incomplete history survives fresh snapshot without becoming an ACK',async()=>{
  const a=item(3,1,{item:5904}),b=item(4,1,{item:5905}),f=fixture({3:{...b,slot:3},4:{...a,slot:4}});
  const previous={original_epoch:6,prior_session:true,operation:{kind:'transfer',mode:'swap',request_id:'old-swap',source_slot:3,target_slot:4,count:1,item:a,target_item:b,status:'unconfirmed'}};
  f.ui.sync({epoch:7,ready:true,world:{...f.w,inventory_previous:previous}});assert.match(f.node('status').textContent,/上次记录：交换.*此前操作未完整确认/);
  assert.equal(f.ui.operation,null);assert.equal(f.calls.length,0);assert.equal(f.ui.locked(),false);
 });
 const cap2=()=>({profile_id:'ordinary-stack-transfer-v2',items:[311,319,357,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391],max_count:999});
 const seed=(f,v2,v1=capability())=>f.ui.sync({epoch:7,ready:true,world:f.w,inventory_transfer_capability:v1,inventory_transfer_capability_v2:v2});
 await check('357 is gated by the exact v2 field while v1 retains its thirteen IDs',async()=>{
  const leaf=item(1,9,{item:357}),old=item(3,9,{item:319}),f=fixture({1:leaf,3:old},capability());
  const bad=[undefined,null,capability(),{...cap2(),extra:1},{...cap2(),profile_id:'ordinary-stack-transfer-v1'},
   {...cap2(),max_count:1000},{...cap2(),items:cap2().items.reverse()},
   {...cap2(),items:cap2().items.map(id=>id===357?'357':id)},{...cap2(),items:[...cap2().items,5917]},
   {...cap2(),items:cap2().items.map(id=>id===357?319:id)},{...cap2(),items:Object.assign(cap2().items,{extra:1})}];
  for(const value of bad){
   seed(f,value);assert.equal(f.ui.quantitySource(old,3),true);
   f.choose();await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.quantitySource(leaf,1),false);
  }
  f.w.inventory_transfer_capability_v2=cap2();seed(f,undefined,null);assert.equal(f.ui.quantitySource(leaf,1),false);
  seed(f,cap2(),null);assert.equal(f.ui.quantitySource(leaf,1),true);assert.equal(f.ui.quantitySource(old,3),true);
  f.choose(1,2,'8');assert.equal(f.ui.choice.mode,'split');const oldChoice=f.ui.choice;
  seed(f,null);assert.equal(f.ui.choiceValid(oldChoice),false);await f.ui.confirm();assert.equal(f.calls.length,0);
 });
 await check('357 caps, cancel, stale state, two-slot evidence and isolated history',async()=>{
  const leaf=(slot,count)=>item(slot,count,{item:357});
  const f=fixture({1:leaf(1,3),3:leaf(3,998),4:leaf(4,999)});
  seed(f,cap2());f.ui.selectSource(1);assert.match(f.node('preview').textContent,/999/);
  assert.equal(f.ui.targetAllowed(4),false);assert.equal(f.ui.targetAllowed(3),true);
  for(const n of ['0','2','3','999','1.0','1e0']){
   f.choose(1,3,n);assert.equal(f.ui.choice,null);
   if(n==='2')assert.match(f.node('preview').textContent,/还可合入 1 个/);
   await f.ui.confirm();assert.equal(f.calls.length,0);
  }
  f.choose(1,2,'2');assert.equal(f.ui.choice.mode,'split');f.ui.cancel();await f.ui.confirm();assert.equal(f.calls.length,0);
  f.choose(1,3,'1');assert.equal(f.ui.choice.mode,'merge');
  const before=clone(f.w),task=f.ui.confirm();assert.deepEqual(clone(f.w),before);assert.equal(f.calls.length,1);
  f.event({type:'inventory_delta',slot:1,item:leaf(1,2)});assert.equal(f.ui.operation.status,'pending');
  seed(f,null);assert.equal(f.ui.locked(),true);f.operation('confirmed');
  f.calls[0].resolve({status:'pending'});await task;assert.equal(f.ui.operation.status,'confirmed');assert.equal(f.calls.length,1);
  const g=fixture({1:leaf(1,3)}),previous=history();previous.operation.item=leaf(1,3);
  g.ui.sync({epoch:7,world:{...g.w,inventory_previous:previous},inventory_transfer_capability:capability()});
  assert.deepEqual(clone(g.ui.previous),previous);g.choose();await g.ui.confirm();assert.equal(g.calls.length,0);
 });
 await check('exact top-level capability opens all thirteen ordinary stack IDs with shared split and merge rules',async()=>{
  for(const id of TRANSFER_ITEMS){
   const a=item(1,9,{item:id}),b=item(3,990,{item:id}),f=fixture({1:a,3:b},capability());
   assert.equal(f.ui.quantitySource(a,1),true);assert.equal(f.ui.quantityTarget(a,1,null,2),true);
   assert.equal(f.ui.quantityTarget(a,1,b,3),true);f.choose(1,2,'8');assert.equal(f.ui.choice.mode,'split');
   f.choose(1,3,'9');assert.equal(f.ui.choice.mode,'merge');const before=JSON.stringify(f.w),task=f.ui.confirm();
   assert.deepEqual(clone(f.calls[0].body),{epoch:7,request_id:'uuid-1',source_slot:1,target_slot:3,count:9,expected_source:a,expected_target:b});
   assert.equal(JSON.stringify(f.w),before);f.operation('confirmed');f.calls[0].resolve({status:'pending'});await task;
   assert.equal(f.ui.operation.status,'confirmed');assert.equal(f.calls.length,1);
  }
 });
 await check('missing malformed or nested capability retains only legacy quantity authority',async()=>{
  const bad=[undefined,null,false,[],{}, {...capability(),extra:0},{...capability(),profile_id:'other'},
   {...capability(),max_count:'999'},{...capability(),max_count:true},{...capability(),max_count:998},
   {...capability(),items:[...TRANSFER_ITEMS].reverse()},{...capability(),items:TRANSFER_ITEMS.slice(1)},
   {...capability(),items:[...TRANSFER_ITEMS,806]},{...capability(),items:TRANSFER_ITEMS.map(id=>String(id))},
   {...capability(),items:TRANSFER_ITEMS.map(id=>id===319?311:id)},
   {...capability(),items:Object.assign([...TRANSFER_ITEMS],{extra:1})}];
  for(const cap of bad){
   const f=fixture({1:item(1,10,{item:319}),3:item(3,10)},cap);
   assert.equal(f.ui.quantitySource(f.w.inventory.pocket[1],1),false);f.choose();await f.ui.confirm();assert.equal(f.calls.length,0);
   f.choose(3,2,'1');assert.equal(f.ui.choice.mode,'split');
  }
  const f=fixture({1:item(1,10,{item:319})});f.w.inventory_transfer_capability=capability();
  f.ui.sync({epoch:7,world:f.w});f.choose();assert.equal(f.ui.choice,null);
  const cap=capability(),g=fixture({1:item(1,10,{item:319})},cap);cap.items.length=0;
  assert.equal(g.ui.quantitySource(g.w.inventory.pocket[1],1),true,'snapshot authority is detached from caller mutation');
 });
 await check('quantity drag gates reject cross-ID merges full targets and every malformed record field',async()=>{
  const a=item(1,10,{item:319}),b=item(3,9,{item:319}),f=fixture({1:a,3:b},capability());
  const bad=[null,[],{...a,extra:0},...['slot','item','count','option','option_level','duration','synergy','synergy_level'].flatMap(k=>{
   const missing={...a};delete missing[k];return [missing,{...a,[k]:true},{...a,[k]:String(a[k])},{...a,[k]:0.5}];
  }), ...[0,1000,-1].map(count=>({...a,count})),...[806,201,5910,8115].map(item=>({...a,item})),
   ...['option','option_level','duration','synergy','synergy_level'].map(k=>({...a,[k]:1}))];
  for(const record of bad){
   assert.equal(f.ui.quantitySource(record,1),false,JSON.stringify(record));
   if(record!==null)assert.equal(f.ui.quantityTarget(a,1,record.slot===1?{...record,slot:3}:record,3),false,JSON.stringify(record));
  }
  for(const [source,ss,target,ts]of [[a,1,b,1],[a,true,b,3],[a,1,b,80],[a,1,undefined,3],[a,1,{...b,count:999},3],[{...a,count:1},1,null,2],[a,1,{...b,item:311},3]]){
   assert.equal(f.ui.quantityTarget(source,ss,target,ts),false);
  }
  const g=fixture({1:a,3:{...b,item:311}},capability());g.choose(1,3,'1');assert.equal(g.ui.choice,null);
  assert.equal(g.ui.previewTransfer(1,3,a,{...b,item:311},()=>true),false);await g.ui.confirm();assert.equal(g.calls.length,0);
  f.choose(1,3,'10');assert.equal(f.ui.choice.mode,'merge');
  const h=fixture({1:a,3:{...b,count:989}},capability());h.choose(1,3,'10');assert.equal(h.ui.choice.mode,'merge');h.ui.setQuantity('11');assert.equal(h.ui.choice,null);
 });
 await check('capability snapshot changes invalidate both source-only selection and guarded unsent previews',async()=>{
  for(const sourceOnly of [true,false])for(const cap of [undefined,{...capability(),max_count:1000},capability()]){
   const a=item(1,10,{item:319}),f=fixture({1:a},capability());
   if(sourceOnly)f.ui.selectSource(1);else {assert.equal(f.ui.previewTransfer(1,2,a,null,()=>true),true);f.ui.setQuantity('1');assert.ok(f.ui.choice)}
   f.ui.sync({epoch:7,ready:true,world:f.w,inventory_transfer_capability:cap});
   assert.equal(f.ui.source,null);assert.equal(f.ui.choice,null);assert.equal(f.ui.previewGuard,null);await f.ui.confirm();assert.equal(f.calls.length,0);
  }
  const f=fixture();f.choose();const old=f.ui.choice;f.ui.sync({epoch:7,world:f.w,inventory_transfer_capability:capability()});
  assert.equal(f.ui.choiceValid(old),false);assert.equal(f.ui.choice,null);
 });
 await check('known family history is readable without granting current quantity actions and cross-ID receipts fail closed',async()=>{
  for(const id of TRANSFER_ITEMS){
   const previous=history();previous.operation.item.item=id;
   const f=fixture({1:item(1,10,{item:id})});f.ui.sync({epoch:7,ready:true,world:{...f.w,inventory_previous:previous}});
   assert.deepEqual(clone(f.ui.previous),previous);assert.equal(f.ui.operation,null);f.choose();
   assert.equal(!!f.ui.choice,id===3704);assert.equal(f.calls.length,0);
   const merge={...previous.operation,mode:'merge',target_slot:3,target_item:item(3,1,{item:id})};
   assert.equal(f.ui.validOperation(merge),true);assert.equal(f.ui.validOperation({...merge,target_item:item(3,1,{item:id===311?319:311})}),false);
  }
  const f=fixture({},capability()),previous=history();previous.operation.item.item=8115;
  f.ui.sync({epoch:7,world:{...f.w,inventory_previous:previous},inventory_transfer_capability:capability()});assert.equal(f.ui.previous,null);
 });
 await check('family capability loss preserves pending ownership and authoritative terminals beat late HTTP',async()=>{
  for(const status of ['confirmed','conflict','unconfirmed'])for(const outcome of ['pending','reject','unknown']){
   const f=fixture({1:item(1,10,{item:319})},capability());f.choose();const task=f.ui.confirm(),op=clone(f.ui.operation);
   f.ui.sync({epoch:7,ready:true,world:f.w});assert.equal(f.ui.operation.request_id,op.request_id);assert.equal(f.ui.locked(),true);
   f.choose();await f.ui.confirm();assert.equal(f.calls.length,1);f.operation(status);
   if(outcome==='pending')f.calls[0].resolve({status:'pending'});else f.calls[0].reject(outcome==='reject'?rejected():Error('lost'));
   await task;assert.equal(f.ui.operation.status,status);assert.equal(f.refreshes,0);assert.equal(f.calls.length,1);
  }
  const f=fixture({1:item(1,10,{item:319})},capability());f.choose();const task=f.ui.confirm();
  f.ui.sync({epoch:7,ready:true,world:f.w});f.calls[0].reject(Error('lost'));await task;
  assert.equal(f.refreshes,1);assert.equal(f.calls.length,1);assert.equal(f.ui.locked(),true);
 });
 await check('cross-family ordinary singles retain old swap even without capability and never qualify as quantity targets',async()=>{
  for(const cap of [undefined,capability()]){
   const a=item(1,1,{item:311}),b=item(3,1,{item:319}),f=fixture({1:a,3:b},cap);
   assert.equal(f.ui.quantityTarget(a,1,b,3),false);f.choose(1,3,'1');assert.equal(f.ui.choice.mode,'swap');
   const task=f.ui.confirm();assert.equal(f.calls[0].body.count,1);f.operation('confirmed');f.calls[0].resolve({status:'pending'});await task;
   assert.equal(f.ui.operation.mode,'swap');assert.equal(f.ui.operation.status,'confirmed');
  }
 });
 console.log(`InventoryTransferUI: ${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
