'use strict';
// Synthetic normal-window clicks and transport races; no server/account/assets.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),{createHash}=require('node:crypto');
class Element{
 constructor(){this.children=[];this.textContent='';this.hidden=false;this.disabled=false;this.attributes={}}
 replaceChildren(...v){this.children=v}append(...v){this.children.push(...v)}
 insertBefore(v,target){const i=this.children.indexOf(target);this.children.splice(i<0?this.children.length:i,0,v)}
 setAttribute(k,v){this.attributes[k]=v}
}
const copy=structuredClone;
function pet(storage,slot,resource=208){
 const raw=Buffer.alloc(120);raw[0]=storage;raw[1]=slot;raw.writeUInt16LE(resource,2);raw.write('pet',4);raw[29]=1;raw[30]=1;raw.writeUInt16LE(1,35);raw[91]=7;raw[92]=13;raw[96]=17;
 const record_hex=raw.toString('hex'),raw_hash=createHash('sha256').update(raw).digest('hex');
 return {storage,slot,resource,name:'pet',name_hex:'706574',level:1,sex:1,variant:1,record91:7,stats:Array(14).fill(0),equipment_slots:0,equipment_items:[0,0,0],equipment_durations:[0,0,0],record_hex,raw_hash,synergy:0,generation:7,projection_revision:0,origin:{storage,slot,record_hex,raw_hash}};
}
function fixture(){
 const nodes=new Map(),calls=[];let serial=0,refreshes=0,gate='';const window={};
 const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)},createElement(){return new Element()}};
 vm.runInNewContext(fs.readFileSync('web/storage-ui.js','utf8'),{window,document,structuredClone,Option:class extends Element{constructor(label,value){super();this.textContent=label;this.value=value}},crypto:{randomUUID:()=>`pet-${++serial}`}});
 const live={ready:true,epoch:4,generation:2,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}))},async refresh(){refreshes++}};
 const world={map:'057',player:{entity_id:22,gold:9000,level:6,hp:22},inventory:{pocket:{},equipment:{}},pets_snapshot_complete:true,skills_snapshot_complete:true,quests_snapshot_complete:true,skill_points:1,pets:{'1:5':pet(1,5)},skills:{},quests:{},entities:{'5:7':{key:'5:7',kind:5,id:7,resource:84,cell:[72,82]}}};
 const flow={session_id:'warehouse',generation:1,npc_key:'5:7',resource:84,closed:false,pending:null,state:{epoch:4,complete:true,revision:2,catalog:{unowned:0,item_capacity:60,pet_capacity:60,stored_gold:100,items:{},pets:{}},item_details:{},pet_details:{}}};
 const state={world,storage_capabilities:{84:{map:'057',open:true,gold:true,max_gold:4200000000,pet_transfer:true,pet_ids:[208,278,327,341]}},storage_session:flow};
 const ui=new window.StorageUI({live,storageGate:()=>gate});ui.sync(state);
 const all=node=>[node,...node.children.flatMap(all)];
 const button=(action,slot=5)=>all(ui.petPanel).find(n=>n.attributes['data-action']===`pet-${action}`&&n.attributes['data-slot']===String(slot));
 const click=(action,slot=5)=>{const b=button(action,slot);assert.ok(b,action);assert.equal(b.disabled,false,action);return b.onclick()};
 const confirm=()=>nodes.get('storage-confirm').onclick();
 const event=op=>ui.event({type:op.kind==='storage_item'?'storage_operation':`${op.kind}_operation`,epoch:live.epoch,operation:op});
 const receipt=(status='pending',extra={})=>{const b=calls.at(-1).body;return {kind:'storage_pet',epoch:b.epoch,session_id:b.session_id,generation:b.generation,revision:b.revision,npc_key:'5:7',npc_resource:84,request_id:b.request_id,direction:b.direction,source_slot:b.source_slot,target_slot:0,expected_source_record_hex:b.expected_source.record_hex,status,source_observed:status==='confirmed',destination_observed:status==='confirmed',raw_result:null,...extra}};
 function stored(resource=208){const row=pet(2,0,resource);flow.state.catalog.pets[0]={slot:0,resource,name:'pet',name_hex:row.name_hex,level:row.level,sex:row.sex,variant:row.variant,raw52:7,raw53:19,raw54:234};return row}
 return {ui,live,world,flow,state,calls,nodes,button,click,confirm,event,receipt,stored,all,set gate(v){gate=v},get refreshes(){return refreshes},get serial(){return serial}};
}
(async()=>{
 let f=fixture();assert.equal(f.ui.petPanel.hidden,true);f.ui.tabs.pets.onclick();assert.equal(f.ui.petPanel.hidden,false);assert.equal(f.nodes.get('storage-items').hidden,true);assert.equal(f.calls.length,0);
 f.click('deposit');assert.equal(f.ui.quantityLabel.hidden,true);assert.equal(f.ui.goldLabel.hidden,true);assert.match(f.nodes.get('storage-confirm-text').textContent,/存入一只 pet/);assert.ok(f.ui.choice,'variant 1 / level 1 does not require revival');f.ui.quantityInput.oninput();assert.equal(f.ui.choice.kind,'pet');
 assert.match(f.nodes.get('storage-confirm-text').textContent,/口袋槽 5 · Lv.1 · 核心 · HP 0\/0 · MP 0\/0/);
 assert.equal(f.ui.petVitals({stats:[0]}),'数值待同步');
 assert.equal(f.ui.petVitals({stats:[...Array(10).fill(0),48,27,69,40],variant:0}),'HP 48/69 · MP 27/40');
 const original=JSON.stringify(f.world);f.nodes.get('storage-cancel').onclick();assert.equal(f.calls.length,0);assert.equal(f.serial,0);assert.equal(JSON.stringify(f.world),original);
 for(const direction of ['deposit','withdraw']){
  f=fixture();const slot=direction==='deposit'?5:0;if(direction==='withdraw')f.flow.state.pet_details[0]=f.stored();f.ui.tabs.pets.onclick();f.click(direction,slot);
  assert.ok(f.nodes.get('storage-confirm-text').textContent.includes(direction==='deposit'?'口袋槽 5':'仓库槽 0'));
  let p=f.confirm();await f.confirm();assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/storage/pet');const b=f.calls[0].body;
  assert.deepEqual(Object.keys(b).sort(),['direction','epoch','expected_source','generation','request_id','revision','session_id','source_slot']);assert.equal(b.direction,direction);assert.equal(b.source_slot,slot);
  assert.deepEqual(Object.keys(b.expected_source).sort(),direction==='deposit'?['generation','projection_revision','record_hex']:['raw_hash','record_hex']);assert.equal(b.expected_source.record_hex,(direction==='deposit'?f.world.pets['1:5']:f.flow.state.pet_details[0]).record_hex);assert.equal(b.expected_source.record_hex.slice(184,200),'0d00000011000000','opaque original bytes preserved');
  const before=JSON.stringify(f.world);f.event(f.receipt('confirmed'));f.calls[0].reject(Error('late HTTP'));await p;assert.equal(f.refreshes,0);assert.equal(f.ui.operationFlight,null);assert.equal(JSON.stringify(f.world),before);assert.match(f.nodes.get('storage-operation-status').textContent,/请重新打开仓库/);assert.equal(f.button(direction,slot).disabled,true,'original complete directory cannot immediately reuse transfer');
  assert.equal(f.calls.length,1,'receipt never triggers read or economic POST');const read=f.nodes.get('storage-open').onclick();assert.equal(f.calls[1].path,'/api/storage/open');f.flow.state.revision+=2;f.flow.state.pet_details={};f.ui.event({type:'storage_session',epoch:4,state:f.flow});f.calls[1].resolve({status:'received'});await read;
  if(direction==='withdraw')assert.equal(f.button(direction,slot).disabled,true,'fresh directory needs new detail');else assert.equal(f.button(direction,slot).disabled,false);
 }
 // Real summary retained in detail POST, including fields not duplicated by full record.
 f=fixture();const detail=f.stored();f.ui.tabs.pets.onclick();assert.equal(f.button('withdraw',0).disabled,true);let p=f.click('detail',0);assert.equal(f.calls[0].path,'/api/storage/pet_detail');assert.deepEqual(Object.keys(f.calls[0].body).sort(),['epoch','expected','generation','request_id','revision','session_id','slot']);assert.deepEqual(f.calls[0].body.expected,f.flow.state.catalog.pets[0]);
 f.flow.state.pet_details[0]=detail;f.ui.event({type:'storage_session',epoch:4,state:f.flow});f.calls[0].reject(Error('late read HTTP'));await p;assert.equal(f.refreshes,0);assert.equal(f.button('withdraw',0).disabled,false);assert.match(f.all(f.ui.petPanel).map(n=>n.textContent).join(' '),/详情已同步/);
 p=f.click('detail',0);assert.equal(f.calls[1].body.expected.raw53,19);f.calls[1].resolve({status:'received'});await p;
 // Full pocket: two same-species cores, only the exact chosen source can be previewed.
 f=fixture();f.ui.capabilities[84].pet_ids=[197,208,278,327,341];
 for(let i=0;i<20;i++)f.world.pets['1:'+i]=pet(1,i,i===2||i===6?197:488);
 f.ui.tabs.pets.onclick();
 assert.equal(f.button('deposit',19).disabled,true);
 assert.equal(f.button('deposit',2).disabled,false);
 f.click('deposit',6);assert.match(f.nodes.get('storage-confirm-text').textContent,/口袋槽 6/);
 f.nodes.get('storage-cancel').onclick();assert.equal(f.calls.length,0);
 f=fixture();f.ui.capabilities[84].pet_ids=[197,208,278,327,341];
 f.flow.state.pet_details[0]=f.stored(197);f.ui.tabs.pets.onclick();
 f.click('withdraw',0);assert.match(f.nodes.get('storage-confirm-text').textContent,/仓库槽 0/);
 f.nodes.get('storage-cancel').onclick();assert.equal(f.calls.length,0);
 // Unknown resources remain visible and detail-readable; they never become economic candidates.
 f=fixture();f.world.pets['1:5']=pet(1,5,999);f.stored(999);f.ui.tabs.pets.onclick();assert.equal(f.button('deposit').disabled,true);assert.equal(f.button('withdraw',0).disabled,true);assert.match(f.all(f.ui.petPanel).map(n=>n.textContent).join(' '),/该宠物暂不支持存取/);p=f.click('detail',0);assert.equal(f.calls[0].path,'/api/storage/pet_detail');f.calls[0].resolve({status:'received'});await p;
 const invalid=[f=>delete f.ui.capabilities[84].pet_transfer,f=>f.ui.capabilities[84].pet_ids=[],f=>f.world.pets_snapshot_complete=false,f=>f.world.skills_snapshot_complete=false,f=>f.world.quests_snapshot_complete=false,f=>delete f.world.skill_points,f=>delete f.world.inventory.equipment,f=>f.flow.state.complete=false,f=>f.flow.state.epoch=3,f=>f.flow.closed=true,f=>f.world.pets['1:5'].equipment_items[0]=1,f=>f.world.pets['1:5'].equipment_durations[1]=1,f=>f.world.pets['1:5'].equipment_slots=1,f=>delete f.world.pets['1:5'].record_hex,f=>f.world.pets['1:5'].origin.slot=3,f=>f.world.pets['1:5'].record_hex='00'.repeat(120),f=>f.world.pets['1:5'].generation=true];
 for(const mutate of invalid){f=fixture();mutate(f);f.ui.tabs.pets.onclick();assert.equal(f.button('deposit').disabled,true);f.button('deposit').onclick();assert.equal(f.ui.choice,null);assert.equal(f.calls.length,0)}
 // Every relevant context drift revokes an unsent preview with zero UUIDs and POSTs.
 for(const mutate of [f=>f.live.epoch++,f=>f.live.generation++,f=>f.flow.generation++,f=>f.flow.session_id='new',f=>f.flow.state.revision++,f=>f.flow.state.catalog.pets[0]={slot:0},f=>f.world.pets['1:5'].projection_revision++,f=>f.world.pets['1:5'].generation++,f=>f.world.pets['1:5'].record_hex='00'.repeat(120),f=>f.world.inventory.pocket[0]={item:1},f=>f.world.inventory.equipment[0]={item:1},f=>f.world.player.gold++,f=>f.world.skills.a=1,f=>f.world.skill_points++,f=>f.world.quests.a=1,f=>f.world.quests_snapshot_complete=false,f=>f.world.entities['5:7'].cell[0]++,f=>f.world.map='111']){
  f=fixture();f.ui.tabs.pets.onclick();f.click('deposit');mutate(f);await f.confirm();assert.equal(f.calls.length,0);assert.equal(f.serial,0);assert.equal(f.ui.choice,null);
 }
 for(const change of [f=>f.flow.state.catalog.pets[0].raw53++,f=>f.flow.state.pet_details[0].raw_hash='0'.repeat(64),f=>f.flow.state.pet_details={}]){f=fixture();f.flow.state.pet_details[0]=f.stored();f.ui.tabs.pets.onclick();f.click('withdraw',0);change(f);await f.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.choice,null)}
 f=fixture();f.ui.tabs.pets.onclick();f.click('deposit');f.gate='其它资产操作未完成';await f.confirm();assert.equal(f.calls.length,0);
 // Source/destination both required; metadata and old events cannot settle a current request.
 f=fixture();f.ui.tabs.pets.onclick();f.click('deposit');p=f.confirm();
 for(const delta of [{epoch:3},{session_id:'old'},{generation:0},{revision:0},{npc_key:'5:8'},{npc_resource:1},{request_id:'old'},{kind:'storage_gold'},{direction:'withdraw'},{source_slot:0},{expected_source_record_hex:'00'.repeat(120)},{prior_session:true},{source_observed:false},{destination_observed:false}]){f.event(f.receipt('confirmed',delta));assert.ok(f.ui.operationFlight);assert.equal(f.ui.operation,null)}
 f.event(f.receipt('pending',{destination_observed:true}));f.calls[0].reject(Object.assign(Error('late rejection'),{serverRejected:true}));await p;assert.ok(f.ui.busy);assert.equal(f.refreshes,1);f.event(f.receipt('unconfirmed',{destination_observed:true}));f.ui.sync({...f.state,storage_pet_operation:f.ui.operation});assert.ok(f.ui.busy);f.ui.sync(f.state);assert.ok(f.ui.busy,'missing receipt cannot clear unknown');f.event(f.receipt('confirmed'));assert.equal(f.ui.operation.status,'unconfirmed');assert.equal(f.calls.length,1);
 const unknown=copy(f.ui.operation);f.live.epoch++;f.live.generation++;f.flow.state.epoch=5;f.ui.sync({...f.state,storage_pet_operation:{...unknown,prior_session:true}});assert.equal(f.ui.busy,false);assert.match(f.nodes.get('storage-operation-status').textContent,/上次操作记录：操作结果未明/);assert.equal(f.calls.length,1);
 for(const [code,text] of [[2,/尚未开通/],[3,/容量已满/],[4,/口袋宠物已满/],[5,/不能存入/],[6,/当前状态或仓库内部条件/]]){f=fixture();f.ui.tabs.pets.onclick();f.click('deposit');p=f.confirm();f.event(f.receipt('rejected',{raw_result:code}));f.calls[0].resolve({});await p;assert.match(f.nodes.get('storage-operation-status').textContent,text);assert.doesNotMatch(f.nodes.get('storage-operation-status').textContent,/死亡/);assert.equal(f.ui.busy,false)}
 // T515: terminal A belongs to this tab; canonical B of ANY economic type still blocks.
 for(const kind of ['storage_pet','storage_gold','storage_item','storage_purchase']){
  f=fixture();f.ui.tabs.pets.onclick();f.click('deposit');p=f.confirm();const a=f.receipt('confirmed'),b={...a,kind,request_id:'tab-B',status:'pending',source_observed:false,destination_observed:false};
  const key=kind==='storage_item'?'storage':kind;f.ui.sync({...f.state,storage_pet_operations:[a],storage_pet_operation:a,[`${key}_operation`]:b});assert.equal(f.ui.operationFlight,null);assert.equal(f.ui.operation.request_id,'tab-B');assert.ok(f.ui.busy);assert.equal(f.ui.goldButtons.deposit.disabled,true);assert.equal(f.button('deposit').disabled,true);assert.equal(f.nodes.get('storage-buy').disabled,true);assert.equal(f.nodes.get('storage-open').disabled,true);
  f.calls[0].reject(Object.assign(Error('late A HTTP'),{serverRejected:true}));await p;assert.equal(f.refreshes,0);f.event(a);assert.equal(f.ui.operation.request_id,'tab-B');assert.equal(f.ui.operation.status,'pending');assert.equal(f.calls.length,1);
 }
 // Missed A terminal + reopened warehouse + pending B: exact full-history
 // recovery is allowed, while old SSE, missing/partial/mismatched history is not.
 for(const aKind of ['storage_pet','storage_gold'])for(const bKind of ['storage_pet','storage_gold']){
  f=fixture();f.ui.tabs.pets.onclick();
  if(aKind==='storage_pet')f.click('deposit');else{f.ui.goldButtons.deposit.onclick();f.ui.editGold('1')}
  p=f.confirm();const request=f.calls[0].body;
  const a=aKind==='storage_pet'?f.receipt('confirmed'):{kind:aKind,epoch:4,request_id:request.request_id,session_id:request.session_id,generation:request.generation,revision:request.revision,npc_key:'5:7',npc_resource:84,direction:request.direction,amount:request.amount,gold_before:request.expected_gold,stored_gold_before:request.expected_stored_gold,status:'confirmed',gold_observed:true,stored_gold_observed:true,transfer_possible:true};
  f.flow.session_id='new-window';f.flow.generation=2;f.flow.state.revision=0;
  const b={...a,kind:bKind,request_id:'new-window-B',session_id:'new-window',generation:2,revision:0,direction:'deposit',amount:1,gold_before:8999,stored_gold_before:101,source_slot:5,target_slot:0,expected_source_record_hex:f.world.pets['1:5'].record_hex,status:'pending',source_observed:false,destination_observed:false,gold_observed:false,stored_gold_observed:false,transfer_possible:true};
  const hydrate=rows=>f.ui.sync({...f.state,[`${aKind}_operations`]:rows,[`${bKind}_operation`]:b});
  f.event(a);assert.ok(f.ui.operationFlight,'old-window SSE cannot settle A');hydrate([]);assert.equal(f.ui.operationFlight.id,a.request_id,'missing A does not settle');
  const deltas=[{session_id:'wrong'},{generation:0},{revision:91},{npc_key:'5:8'},{npc_resource:1},{direction:'withdraw'},{prior_session:true},{status:'unconfirmed'},aKind==='storage_pet'?{source_observed:false}:{gold_observed:false},aKind==='storage_pet'?{destination_observed:false}:{stored_gold_observed:false},aKind==='storage_pet'?{expected_source_record_hex:'00'.repeat(120)}:{gold_before:1},aKind==='storage_pet'?{source_slot:0}:{amount:2}];
  for(const delta of deltas){hydrate([{...a,...delta}]);assert.equal(f.ui.operationFlight.id,a.request_id,'mismatched/partial A cannot settle');assert.ok(f.ui.busy)}
  hydrate([a]);assert.equal(f.ui.operationFlight,null);assert.equal(f.ui.operation.request_id,b.request_id);assert.ok(f.ui.busy);assert.equal(f.ui.goldButtons.deposit.disabled,true);assert.equal(f.button('deposit').disabled,true);
  f.event(a);assert.equal(f.ui.operation.request_id,b.request_id,'late A SSE cannot replace B');f.calls[0].reject(Object.assign(Error('late A HTTP'),{serverRejected:true}));await p;assert.equal(f.refreshes,0);assert.ok(f.ui.busy);
  f.event({...b,status:'confirmed',source_observed:true,destination_observed:true,gold_observed:true,stored_gold_observed:true});assert.equal(f.ui.operation.request_id,b.request_id);assert.equal(f.ui.operation.status,'confirmed');assert.equal(f.ui.busy,false,'current B terminal releases shared protection');assert.equal(f.calls.length,1,'history recovery never resends');
 }
 // Explicit zero-evidence rejection is also a terminal history record, with
 // known refusal codes only. A partial/unknown refusal cannot unlock old A.
 for(const kind of ['storage_pet','storage_gold']){
  f=fixture();f.ui.tabs.pets.onclick();if(kind==='storage_pet')f.click('deposit');else{f.ui.goldButtons.deposit.onclick();f.ui.editGold('10000')}
  p=f.confirm();const request=f.calls[0].body;
  const a=kind==='storage_pet'?f.receipt('rejected',{raw_result:6}):{kind,epoch:4,request_id:request.request_id,session_id:request.session_id,generation:request.generation,revision:request.revision,npc_key:'5:7',npc_resource:84,direction:request.direction,amount:request.amount,gold_before:request.expected_gold,stored_gold_before:request.expected_stored_gold,status:'rejected',raw_result:9,gold_observed:false,stored_gold_observed:false,transfer_possible:false};
  f.flow.session_id='after-rejection';f.flow.generation=2;f.flow.state.revision=0;
  const b={...a,request_id:'B-after-rejection',session_id:f.flow.session_id,generation:2,revision:0,status:'pending',raw_result:null};
  const hydrate=row=>f.ui.sync({...f.state,[`${kind}_operations`]:[row],[`${kind}_operation`]:b});
  f.event(a);assert.equal(f.ui.operationFlight.id,a.request_id,'old rejected SSE is still isolated');
  for(const delta of [{raw_result:7},{raw_result:String(a.raw_result)},{raw_result:null},{status:'unconfirmed'},{status:'conflict'},{revision:99},{session_id:'wrong'},kind==='storage_pet'?{source_observed:true}:{gold_observed:true},kind==='storage_pet'?{destination_observed:true}:{stored_gold_observed:true},kind==='storage_pet'?{source_observed:undefined}:{gold_observed:undefined},kind==='storage_pet'?{expected_source_record_hex:'00'.repeat(120)}:{stored_gold_before:999}]){
   hydrate({...a,...delta});assert.equal(f.ui.operationFlight.id,a.request_id,'only exact known zero-evidence rejection settles');assert.ok(f.ui.busy);
  }
  hydrate(a);assert.equal(f.ui.operationFlight,null);assert.equal(f.ui.operation.request_id,b.request_id);assert.ok(f.ui.busy);f.calls[0].reject(Object.assign(Error('late rejected A HTTP'),{serverRejected:true}));await p;f.event(a);assert.equal(f.ui.operation.request_id,b.request_id);assert.equal(f.refreshes,0);
  f.event({...b,status:'rejected',raw_result:a.raw_result});assert.equal(f.ui.operation.status,'rejected');assert.equal(f.ui.busy,false,'new-window B rejection completes normally');assert.equal(f.calls.length,1);
 }
 // Other tabs' pending gold already blocks the pet entry on initial hydration.
 f=fixture();f.ui.sync({...f.state,storage_gold_operation:{kind:'storage_gold',epoch:4,session_id:'warehouse',generation:1,request_id:'other',status:'pending'}});f.ui.tabs.pets.onclick();assert.ok(f.ui.busy);assert.equal(f.button('deposit').disabled,true);assert.equal(f.calls.length,0);
 // New epoch/session/connection generation isolate late HTTP as well as SSE.
 for(const mutate of [f=>f.live.generation++,f=>{f.flow.session_id='reopened';f.flow.generation++}]){f=fixture();f.ui.tabs.pets.onclick();f.click('deposit');p=f.confirm();const old=f.receipt('confirmed');mutate(f);if(f.flow.generation>1)f.event(old);f.calls[0].reject(Object.assign(Error('old HTTP'),{serverRejected:true}));await p;assert.ok(f.ui.operationFlight);assert.equal(f.refreshes,0)}
 f=fixture();f.ui.tabs.pets.onclick();f.click('deposit');p=f.confirm();const old=f.receipt('confirmed');f.live.epoch=5;f.live.generation++;f.flow.state.epoch=5;f.ui.sync(f.state);f.click('deposit');const next=f.confirm();f.event(old);f.calls[0].reject(Object.assign(Error('old HTTP'),{serverRejected:true}));await p;assert.equal(f.ui.operationFlight.id,f.calls[1].body.request_id);f.event(f.receipt('confirmed'));f.calls[1].resolve({});await next;
 // Actual T531 hard reload: current directory generation3, confirmed withdrawal
 // generation2. Replay is offline and does not change the original failed run.
 const actualReport=JSON.parse(fs.readFileSync('docs/evidence/t531-pet-live-01/report.json','utf8'));
 assert.equal(actualReport.status,'failed');assert.equal(actualReport.failed_stage,'refresh');
 const actualState=actualReport.steps.filter(row=>row.step==='open').at(-1).state;
 f=fixture();f.live.epoch=actualState.epoch;f.ui.sync(actualState);
 assert.equal(f.ui.operation.request_id,actualState.storage_pet_operation.request_id);
 assert.equal(f.ui.operation.status,'confirmed');assert.equal(f.ui.busy,false);
 assert.match(f.nodes.get('storage-operation-status').textContent,/当前仓库目录已同步/);
 assert.equal(f.calls.length,0);assert.equal(f.serial,0);
 for(const change of [{source_observed:false},{destination_observed:false},{generation:actualState.storage_session.generation+1},{npc_key:'5:63'},{status:'unconfirmed'},{status:'conflict'}]){
  f=fixture();f.live.epoch=actualState.epoch;f.ui.sync({...actualState,storage_pet_operation:{...actualState.storage_pet_operation,...change}});
  assert.equal(f.ui.operation,null,'invalid old-window history must not settle a new tab');
 }
 f=fixture();f.live.epoch=actualState.epoch;f.ui.flow=actualState.storage_session;
 f.event(actualState.storage_pet_operation);assert.equal(f.ui.operation,null,'late SSE cannot use snapshot-only restoration');
 const pending={...actualState.storage_pet_operation,request_id:'actual-replay-B',session_id:actualState.storage_session.session_id,generation:actualState.storage_session.generation,status:'pending',source_observed:false,destination_observed:false};
 f.ui.sync({...actualState,storage_pet_operation:pending});assert.equal(f.ui.operation.request_id,pending.request_id);assert.ok(f.ui.busy);assert.equal(f.calls.length,0);
 // Snapshot-only hard reload produces no request, UUID, or locally invented raw record.
 f=fixture();f.ui.sync(f.state);assert.equal(f.calls.length,0);assert.equal(f.serial,0);assert.equal(f.world.pets['1:5'].record_hex,pet(1,5).record_hex);
 console.log('PASS storage pet UI: normal tabs/buttons, both exact payloads, zero-POST cancel, raw/detail refresh, variant1, unsupported assets, context invalidation, dual evidence, all-economic two-tab pending, old HTTP/SSE and unknown recovery');
})().catch(e=>{console.error(e);process.exitCode=1});
