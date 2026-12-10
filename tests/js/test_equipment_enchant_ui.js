'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const profile=()=>({profile_id:'refined-hit-stone-875-v1',material_item:875,target_items:[201,5910],quantity:1,option:1,option_level:1,random:false});
const item=(id=875,slot=0,count=1)=>({slot,item:id,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const state=()=>({epoch:3,last_event_id:5,ready:true,enchant_capability:profile(),world:{map:'057',player:{entity_id:22,hp:40,max_hp:120,status:0},skills_snapshot_complete:true,pets_snapshot_complete:true,inventory:{pocket:{0:item(),1:item(201,1),2:item(5910,2),3:item(875,3,999)},equipment:{}},inventory_operation:null,inventory_previous:null}});
function receipt(body,status='pending'){
 const m=copy(body.expected_material),t=copy(body.expected_target);
 return {kind:'enchant_item',request_id:body.request_id,material_slot:body.material_slot,material:m,target_slot:body.target_slot,target:t,profile_id:profile().profile_id,status,expected_after:{material:m.count===1?null:{...m,count:m.count-1},target:{...t,option:1,option_level:1}},observed:{material:status==='confirmed',target:status==='confirmed',result:status==='confirmed'?{result:1,target_slot:body.target_slot}:status==='rejected'?{result:0,target_slot:null}:null}};
}
class Element{constructor(){this.textContent='';this.disabled=false;this.value='';this.children=[]}set innerHTML(_){throw Error('Unsafe HTML')}replaceChildren(...children){this.children=children}}
function setup(s=state()){
 const nodes=new Map(['material','target','select','confirm','cancel','preview','status'].map(k=>['enchant-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{GAME_CATALOG:{items:{875:{name:'精炼的命中石 <img onerror=bad>'},877:{name:'精炼的回避石'},878:{name:'精炼的力量石'},879:{name:'精炼的敏捷石'},880:{name:'精炼的准确石'},881:{name:'精炼的智慧石'},201:{name:'普通武器'},5910:{name:'奇卡项链'}}}},document:{createElement:()=>new Element,getElementById:id=>{assert.ok(nodes.has(id),'semantic DOM '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'enchant-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/equipment-enchant-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject})),refresh:()=>{refreshes++;return Promise.resolve()}};
 const view={live,enchantGate:()=>shared},ui=new context.window.EquipmentEnchantUI(view);ui.sync(s);
 return {ui,live,view,calls,context,node:id=>nodes.get('enchant-'+id),select:(material=0,target=1)=>ui.selectMaterial(material,ui.world.inventory.pocket[material])&&ui.selectTarget(target,ui.world.inventory.pocket[target])&&ui.select(),event:(op,patch={},stream=live.generation)=>ui.event({type:'inventory_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},stream),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('normal selects, external material entry, safe names, explicit preview and zero-POST cancellation',async()=>{
 assert.equal(typeof require('../../web/equipment-enchant-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 for(const target of [1,2]){assert.equal(x.ui.selectMaterial(0),true);x.node('target').value=String(target);assert.equal(x.node('target').onchange(),true);assert.equal(x.node('confirm').disabled,true);assert.equal(x.node('select').onclick(),true);assert.equal(x.node('confirm').disabled,false);assert.match(x.node('preview').textContent,/<img onerror=bad>/);assert.match(x.node('preview').textContent,/1 件.*附加属性 1 \/ 等级 1/);assert.match(x.node('preview').textContent,/固定成功/);if(target===1)assert.match(x.node('preview').textContent,/不表示当前角色能够穿戴/);assert.equal(x.ui.busy,true);x.node('cancel').onclick();assert.equal(x.ui.busy,false);await x.node('confirm').onclick()}
 assert.match(x.node('material').children[1].textContent,/<img onerror=bad>/);assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);
 x.node('material').value='3';x.node('material').onchange();assert.equal(x.ui.materialChoice.record.count,999);x.ui.close();assert.equal(x.ui.busy,false);
});
test('one exact intent, stack decrement preview, no optimistic asset mutation, close retains ownership',async()=>{
 for(const material of [0,3])for(const target of [1,2]){
  const x=setup(),before=copy(x.ui.world);assert.equal(x.select(material,target),true);assert.match(x.node('preview').textContent,new RegExp(`${before.inventory.pocket[material].count-1} 件`));const done=x.node('confirm').onclick(),r=x.calls[0];await x.ui.confirm();x.ui.close();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);
  assert.equal(r.path,'/api/inventory/enchant');assert.deepEqual(r.body,{epoch:3,request_id:'enchant-1',material_slot:material,expected_material:before.inventory.pocket[material],target_slot:target,expected_target:before.inventory.pocket[target]});assert.deepEqual(x.ui.world,before);
  x.event(receipt(r.body));r.resolve({status:'pending'});await done;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/确认消耗 1 件/);assert.deepEqual(x.ui.world,before);
 }
});
test('strict top-level exact capability and complete ordinary source records only',async()=>{
 const edits=[s=>delete s.enchant_capability,s=>{s.world.enchant_capability=s.enchant_capability;delete s.enchant_capability},s=>s.enchant_capability.extra=0,...Object.keys(profile()).map(k=>s=>delete s.enchant_capability[k]),s=>s.enchant_capability.target_items.reverse(),s=>s.enchant_capability.target_items.push(201),s=>s.enchant_capability.random=true,s=>s.enchant_capability.quantity=2,s=>s.enchant_capability.material_item='875',s=>s.enchant_capability.profile_id='other',s=>s.enchant_capability.option=2,s=>s.enchant_capability.option_level=2];
 for(const slot of [0,1]){edits.push(s=>s.world.inventory.pocket[slot].slot=5,s=>s.world.inventory.pocket[slot].extra=0,s=>delete s.world.inventory.pocket[slot].duration,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[slot][k]=1),s=>s.world.inventory.pocket[slot].item=true,s=>s.world.inventory.pocket[slot].item='875',s=>s.world.inventory.pocket[slot].count=0,s=>s.world.inventory.pocket[slot].count=1000)}
 edits.push(s=>s.world.inventory.pocket[1].count=2,s=>s.world.inventory.pocket[1].item=202);
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();assert.equal(x.ui.selectMaterial(0,{...item(),count:2}),false);assert.equal(x.ui.selectTarget(1,item(5910,1)),false);assert.equal(x.ui.selectTarget(0),false);assert.equal(x.ui.selectMaterial(1),false);for(const v of ['00','-1','1.0','80',true,{},null]){assert.equal(x.ui.selectMaterial(v),false);assert.equal(x.ui.selectTarget(v),false)}const p=x.ui.getProfile();p.target_items.push(1);assert.deepEqual(copy(x.ui.getProfile()),profile());
});
test('shared gate and readiness fail closed; own selection does not recurse into gate',async()=>{
 const x=setup();x.shared='等待其他操作';assert.equal(x.select(),false);x.shared='';assert.equal(x.select(),true);assert.equal(x.node('confirm').disabled,false);x.shared='等待其他操作';await x.ui.confirm();assert.equal(x.calls.length,0);x.shared='';const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));r.resolve({});await done;
 for(const reason of [null,false,undefined,5]){const y=setup();y.view.enchantGate=()=>reason;assert.equal(y.select(),false)}
 const y=setup();delete y.view.enchantGate;assert.equal(y.select(),false);
 const edits=[s=>s.ready=false,s=>s.phase='offline',s=>s.world.player.hp=0,s=>s.world.player.hp=121,s=>s.world.player.status=1,s=>s.world.player.status=false,s=>s.world.player.hp=true,s=>delete s.world.player.max_hp,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>delete s.world.inventory.equipment];
 for(const edit of edits){const s=state();edit(s);assert.equal(setup(s).select(),false)}
});
test('both sources, profile, phase, owner and generation invalidate preview before POST',async()=>{
 const edits=[x=>x.ui.world.inventory.pocket[0].count++,x=>delete x.ui.world.inventory.pocket[0],x=>x.ui.world.inventory.pocket[1].option=1,x=>x.ui.world.inventory.pocket[1].item=5910,x=>x.ui.world.player.status=1,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.sync(state()),x=>x.ui.capability.quantity=2,x=>x.ui.event({type:'phase',epoch:3,id:6,phase:'offline'})];
 for(const edit of edits){const x=setup();x.select();edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
 const x=setup();x.select();x.ui.selectTarget(2);assert.equal(x.ui.preview,null);assert.equal(x.node('confirm').disabled,true);assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.target_slot,2);
});
test('all six orders of three authoritative observations require complete receipt',async()=>{
 for(const order of [['material','target','result'],['material','result','target'],['target','material','result'],['target','result','material'],['result','target','material'],['result','material','target']]){
  const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],partial=receipt(r.body);
  for(const key of order){partial.observed[key]=key==='result'?{result:1,target_slot:1}:true;x.event(copy(partial));assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true)}
  delete x.ui.world.inventory.pocket[0];x.ui.world.inventory.pocket[1].option=1;x.ui.world.inventory.pocket[1].option_level=1;x.ui.event({type:'inventory_item',epoch:3,id:9});assert.equal(x.ui.operation.status,'pending');x.event(receipt(r.body,'confirmed'),{id:10});r.resolve({});await done;assert.equal(x.ui.busy,false);
 }
});
test('malformed or mismatched receipts and missing evidence never confirm',async()=>{
 const edits=[o=>o.kind='use_dye',o=>o.request_id='other',o=>o.request_id='bad id',o=>o.epoch=4,o=>o.material_slot++,o=>o.target_slot=0,o=>o.material.count++,o=>o.target.item=5910,o=>o.material.extra=0,o=>o.target.extra=0,o=>o.profile_id='other',o=>o.expected_after.material=o.material,o=>o.expected_after.target.option=2,o=>o.observed.material=false,o=>o.observed.target=false,o=>o.observed.result=null,o=>o.observed.result.result=true,o=>o.observed.result.target_slot=2,o=>o.observed.extra=0,o=>o.extra=1,o=>o.status='unknown',o=>o.prior_session=true];
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}x.event(receipt(r.body,'confirmed'));r.resolve({});await done;assert.equal(x.ui.busy,false);
});
test('server rejection settles only without material or target evidence',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];for(const field of ['material','target']){const bad=receipt(r.body,'rejected');bad.observed[field]=true;x.event(bad);assert.equal(x.ui.operation,null)}x.event(receipt(r.body,'rejected'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器拒绝/);r.resolve({status:'confirmed'});await done;x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation.status,'rejected');assert.equal(x.refreshes,0);
});
test('HTTP success never acknowledges and late HTTP cannot override SSE terminal states',async()=>{
 for(const first of ['http','sse','reject']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(first!=='http')x.event(receipt(r.body,'confirmed'));if(first==='reject')r.reject({serverRejected:true});else r.resolve(receipt(r.body,'confirmed'));await done;
  if(first==='http'){assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.event(receipt(r.body,'confirmed'))}else assert.equal(x.refreshes,0);x.event(receipt(r.body));assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false)}
});
test('unknown transport and terminal conflicts refresh once without resend or terminal upgrade',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{const op=receipt(r.body,kind);if(kind==='conflict'){op.observed.material=true;op.observed.result={result:0,target_slot:null}}x.event(op);r.resolve({status:kind})}await done;assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);x.ui.close();await x.ui.confirm();assert.equal(x.calls.length,1);
  if(kind!=='transport'){x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation.status,kind)}await x.ui.refreshOnce(x.ui.flight);assert.equal(x.refreshes,1)}
});
test('conflict preserves wrong-target and contradictory C4 without acknowledging success',async()=>{
 for(const kind of ['wrong-target','contradictory']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body);op.observed.result={result:1,target_slot:1};x.event(op);const conflict=receipt(r.body,'conflict');conflict.observed.result=kind==='wrong-target'?{result:1,target_slot:2}:{result:0,target_slot:null};x.event(conflict);assert.equal(x.ui.operation.status,'conflict');assert.deepEqual(copy(x.ui.operation.observed.result),conflict.observed.result);assert.equal(x.ui.busy,true);r.resolve({});await done;assert.equal(x.refreshes,1)}
});
test('explicit pre-submit rejection releases retired ID, partial authoritative state keeps ownership',async()=>{
 for(const partial of [false,true]){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(partial){const op=receipt(r.body);op.observed.material=true;x.event(op)}r.reject({serverRejected:true});await done;assert.equal(x.ui.busy,partial);assert.equal(x.refreshes,partial?1:0);if(!partial){x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/网关未提交/)}}
});
test('stale event IDs, epoch, stream and old snapshots do not overwrite current receipt',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');for(const [patch,stream] of [[{id:5},1],[{id:-1},1],[{id:'6'},1],[{epoch:2},1],[{stream:0},1],[{},0],[{epoch:undefined},1]]){x.event(op,patch,stream);assert.equal(x.ui.operation,null)}x.event(op,{id:20});x.ui.sync({...state(),last_event_id:19});assert.equal(x.ui.operation.status,'confirmed');r.resolve({});await done;
});
test('same-session refresh preserves request ownership and isolates old HTTP and stream',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));x.ui.clear();x.live.generation=2;const s=state();s.last_event_id=10;s.world.inventory_operation=receipt(r.body);x.ui.sync(s,2);r.reject({serverRejected:true});await done;assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'),{id:11},1);assert.equal(x.ui.operation.status,'pending');x.event(receipt(r.body,'confirmed'),{id:12},2);assert.equal(x.ui.busy,false);
});
test('full inventory snapshot cannot substitute for a missing old C4 result',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];const partial=receipt(r.body);partial.observed.material=true;partial.observed.target=true;x.event(partial);r.reject(Error('lost'));await done;x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);const s=state();s.last_event_id=11;delete s.world.inventory.pocket[0];s.world.inventory.pocket[1].option=1;s.world.inventory.pocket[1].option_level=1;x.ui.sync(s);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.operation.observed.result,null);assert.equal(x.ui.busy,true);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('relogin history is read-only, no old ACK or late HTTP can confirm new session',async()=>{
 for(const history of [true,false]){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.ui.clear();x.live.epoch=4;x.live.generation=2;const s=state();s.epoch=4;if(history)s.world.inventory_previous={original_epoch:3,prior_session:true,operation:receipt(r.body,'unconfirmed')};x.ui.sync(s,2);assert.equal(x.ui.busy,false);if(history)assert.match(x.node('status').textContent,/不补记旧请求成功/);r.resolve(receipt(r.body,'confirmed'));await done;x.event(receipt(r.body,'confirmed'),{id:9},2);assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);assert.equal(x.select(),true)}
});
test('snapshot receipts restore results and unresolved locks without POST',()=>{
 for(const status of ['pending','confirmed','rejected','unconfirmed','conflict']){const s=state(),body={request_id:'saved',material_slot:0,expected_material:item(),target_slot:1,expected_target:item(201,1)};s.world.inventory_operation=receipt(body,status);const x=setup(s);assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,!['confirmed','rejected'].includes(status));assert.equal(x.calls.length,0)}
});
test('duplicate IDs and regressing observations cannot replay or weaken evidence',async()=>{
 for(const field of ['material','target','result']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body);op.observed[field]=field==='result'?{result:1,target_slot:1}:true;x.event(op);x.event(receipt(r.body));assert.deepEqual(copy(x.ui.operation.observed[field]),op.observed[field]);x.event(receipt(r.body,'confirmed'));r.resolve({});await done;x.context.crypto.randomUUID=()=>r.body.request_id;x.select();assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,1)}
});
test('invalid generated request IDs never submit',async()=>{
 for(const id of [undefined,null,true,42,'bad id','']){const x=setup();x.select();x.context.crypto.randomUUID=()=>id;assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,0)}
});
test('replacement owner or map retires old request and isolates its late response',async()=>{
 for(const key of ['owner','map']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],s=state();s.last_event_id=10;if(key==='owner')s.world.player.entity_id=23;else s.world.map='058';x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:11});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.resolve({});await done;assert.equal(x.refreshes,0);assert.equal(x.select(),true)}
});
test('failed refresh and phase loss do not release a submitted request',async()=>{
 const x=setup();x.live.refresh=()=>Promise.reject(Error('offline'));x.select();const done=x.ui.confirm();x.calls[0].reject(Error('lost'));await done;assert.match(x.node('status').textContent,/同步未完成/);x.ui.event({type:'phase',epoch:3,id:7,phase:'offline'});assert.equal(x.ui.busy,true);await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.node('confirm').disabled,true);
});
const randomState=()=>{const s=state();s.enchant_capabilities={profiles:[profile(),{...profile(),profile_id:'ordinary-hit-stone-311-v1',material_item:311,random:true}]};s.world.inventory.pocket[0]=item(311,0,2);return s};
function randomReceipt(body,code,status='confirmed'){
 const o=receipt(body,status);o.profile_id='ordinary-hit-stone-311-v1';o.observed.result={result:code,target_slot:code===1?body.target_slot:null};
 if(code===2)o.expected_after.target=copy(o.target);if(code===3)o.expected_after.target=null;return o;
}
test('random risk preview uses selected material and target; cancellation sends nothing',async()=>{
 const x=setup(randomState());for(const target of [1,2]){assert.ok(x.select(0,target));assert.match(x.node('preview').textContent,/随机成功或失败/);assert.doesNotMatch(x.node('preview').textContent,/固定成功/);assert.match(x.node('preview').textContent,target===1?/永久销毁/:/保持原样/);x.ui.cancel();await x.ui.confirm()}assert.equal(x.calls.length,0);
 const s=randomState();delete s.enchant_capabilities;const y=setup(s);assert.equal(y.ui.selectMaterial(0),false);
 const z=setup(randomState());assert.ok(z.select(0,1));z.ui.capabilities.profiles[1].random=false;await z.ui.confirm();assert.equal(z.calls.length,0);
});
test('random retained and destroyed outcomes settle with all receipts; late success cannot overwrite',async()=>{
 for(const code of [1,2,3]){const x=setup(randomState());assert.ok(x.select());const before=copy(x.ui.world),done=x.ui.confirm(),request=x.calls[0];const r=randomReceipt(request.body,code);x.event(r);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,code===2?/失败.*保持原样/:code===3?/失败.*已销毁/:/添加目标附加属性/);assert.deepEqual(x.ui.world,before);x.event(randomReceipt(request.body,1));assert.equal(x.ui.operation.observed.result.result,code);request.resolve({status:'confirmed'});await done;assert.equal(x.calls.length,1)}
});
test('random failures require original target85 and reject impossible necklaces or fixed outcomes',async()=>{
 const x=setup(randomState());x.select();const done=x.ui.confirm(),request=x.calls[0],partial=randomReceipt(request.body,2,'pending');partial.observed.material=true;partial.observed.target=false;x.event(partial);assert.equal(x.ui.busy,true);const missing=randomReceipt(request.body,2);missing.observed.target=false;x.event(missing);assert.equal(x.ui.operation.status,'pending');x.event(randomReceipt(request.body,2));request.resolve({});await done;
 const y=setup(randomState());y.select(0,2);const pending=y.ui.confirm(),r=y.calls[0];y.event(randomReceipt(r.body,3));assert.equal(y.ui.operation,null);y.event(randomReceipt(r.body,2));r.resolve({});await pending;
 const z=setup();z.select();const finished=z.ui.confirm(),q=z.calls[0],bad=randomReceipt(q.body,2);bad.profile_id=profile().profile_id;z.event(bad);assert.equal(z.ui.operation,null);z.event(receipt(q.body,'confirmed'));q.resolve({});await finished;
});
test('contradictory random results retain strict conflict and recovered history',async()=>{
 for(const first of [2,3])for(const next of [0,1,2,3].filter(v=>v!==first)){
  const x=setup(randomState());x.select();const done=x.ui.confirm(),r=x.calls[0],op=randomReceipt(r.body,first,'pending');op.observed.material=false;op.observed.target=false;x.event(op);
  const conflict=copy(op);conflict.status='conflict';conflict.observed.result={result:next,target_slot:next===1?1:null};x.event(conflict);assert.equal(x.ui.operation.status,'conflict');assert.equal(x.ui.busy,true);r.resolve({});await done;
  const s=randomState();s.epoch=4;s.world.inventory_previous={original_epoch:3,prior_session:true,operation:conflict};x.live.epoch=4;x.live.generation=2;x.ui.sync(s);assert.equal(x.ui.previous.operation.status,'conflict');assert.match(x.node('status').textContent,/上次附加属性/);assert.equal(x.calls.length,1);
 }
});
const upgradeProfile=()=>({profile_id:'ordinary-option-upgrade-319-v1',material_item:319,target_items:[201],quantity:1,option:1,option_level:2,random:true});
const upgradeState=()=>{const s=randomState();s.enchant_capabilities.profiles.push(upgradeProfile());s.world.inventory.pocket[4]=item(319,4,2);s.world.inventory.pocket[5]={...item(201,5),option:1,option_level:1};return s};
const upgradeBody=()=>({request_id:'upgrade-saved',material_slot:4,expected_material:item(319,4,2),target_slot:5,expected_target:{...item(201,5),option:1,option_level:1}});
function upgradeReceipt(body,code=1,status='confirmed'){
 const o=receipt(body,status);o.profile_id=upgradeProfile().profile_id;o.expected_after.target={...o.target,option:1,option_level:2};
 o.observed.result=code===null?null:{result:code,target_slot:code===1?body.target_slot:null};
 if(code===2)o.expected_after.target=copy(o.target);if(code===3)o.expected_after.target=null;if(code===4)o.expected_after.target={...o.target,option:0,option_level:0};return o;
}
test('three exact ordered capabilities coexist; old snapshots never enable upgrade',()=>{
 const x=setup(upgradeState());for(const id of [875,311,319])assert.equal(x.ui.getProfile(id).material_item,id);
 const detached=x.ui.getProfile(319);detached.target_items.push(5910);assert.deepEqual(copy(x.ui.getProfile(319)),upgradeProfile());
 for(const keep of [0,2]){const s=upgradeState();if(keep)s.enchant_capabilities.profiles.length=keep;else delete s.enchant_capabilities;const y=setup(s);assert.equal(y.ui.getProfile(875).material_item,875);assert.equal(!!y.ui.getProfile(311),keep===2);assert.equal(y.ui.getProfile(319),null);assert.equal(y.ui.selectMaterial(4),false);assert.ok(y.select(3,1));if(keep)assert.ok(y.select(0,2));assert.equal(y.node('material').children.some(n=>n.value==='4'),false)}
 const edits=[s=>s.enchant_capabilities.extra=0,s=>s.enchant_capabilities.profiles.reverse(),s=>s.enchant_capabilities.profiles.splice(1,1),s=>s.enchant_capabilities.profiles.push(upgradeProfile()),s=>s.enchant_capabilities.profiles[2].target_items.push(5910),s=>s.enchant_capabilities.profiles[2].target_items=[5910],s=>s.enchant_capabilities.profiles[2].target_items=new Array(1),s=>s.enchant_capabilities.profiles[2].extra=0,s=>s.enchant_capabilities.profiles[2].random=false,s=>s.enchant_capabilities.profiles[2].material_item='319',s=>s.enchant_capabilities.profiles[2].option_level=1,s=>s.enchant_capabilities.profiles[2].quantity=2,s=>s.enchant_capabilities.profiles[2].option=2,s=>s.enchant_capabilities.profiles[2].profile_id='other',...Object.keys(upgradeProfile()).map(k=>s=>delete s.enchant_capabilities.profiles[2][k])];
 for(const edit of edits){const s=upgradeState();edit(s);const y=setup(s);assert.equal(y.ui.getProfile(319),null);assert.equal(y.ui.selectMaterial(4),false);assert.ok(y.select(3,1))}
 const y=setup(upgradeState());delete y.ui.capabilities.profiles[1];assert.equal(y.ui.getProfile(319),null);
});
test('upgrade filters target by selected material, clears incompatible preview and keeps old pair compatible',async()=>{
 const x=setup(upgradeState());assert.ok(x.select(3,1));assert.ok(x.ui.selectMaterial(0));assert.equal(x.ui.targetChoice.record.slot,1);assert.equal(x.ui.preview,null);assert.ok(x.ui.select());assert.ok(x.ui.selectMaterial(4));assert.equal(x.ui.targetChoice,null);assert.equal(x.ui.preview,null);assert.deepEqual(x.node('target').children.map(n=>n.value),['','5']);assert.equal(x.ui.selectTarget(1),false);assert.equal(x.ui.selectTarget(2),false);assert.ok(x.ui.selectTarget(5));assert.ok(x.ui.select());
 assert.match(x.node('preview').textContent,/等级 1 升级至 1 \/ 等级 2/);assert.match(x.node('preview').textContent,/保留装备、清除附加属性或永久销毁装备/);assert.match(x.node('preview').textContent,/2 件 → 1 件/);assert.doesNotMatch(x.node('preview').textContent,/固定成功|[0-9]+%/);
 for(const material of [0,3]){assert.ok(x.ui.selectMaterial(material));assert.equal(x.ui.targetChoice,null);assert.equal(x.ui.preview,null);assert.equal(x.ui.selectTarget(5),false);assert.ok(x.select(4,5))}x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('upgrade strict full material and target records reject unsupported levels and necklaces',async()=>{
 const edits=[s=>s.world.inventory.pocket[5].item=5910,s=>s.world.inventory.pocket[5].count=2,s=>s.world.inventory.pocket[5].option=0,s=>s.world.inventory.pocket[5].option=2,s=>s.world.inventory.pocket[5].option_level=0,s=>s.world.inventory.pocket[5].option_level=2,s=>s.world.inventory.pocket[4].count=1000,s=>s.world.inventory.pocket[4].count=0,s=>s.world.inventory.pocket[4].option=1,s=>s.world.inventory.pocket[4].option_level=1];
 for(const slot of [4,5])edits.push(s=>s.world.inventory.pocket[slot].slot=6,s=>s.world.inventory.pocket[slot].count='1',s=>s.world.inventory.pocket[slot].extra=0,...['duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[slot][k]=1),...Object.keys(item()).map(k=>s=>delete s.world.inventory.pocket[slot][k]));
 for(const edit of edits){const s=upgradeState();edit(s);const x=setup(s);assert.equal(x.select(4,5),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup(upgradeState());assert.ok(x.select(4,5));x.ui.capabilities.profiles.pop();await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);
});
test('upgrade four outcomes need exact intent and three receipts, preserve terminal despite late HTTP',async()=>{
 for(const count of [1,999])for(const code of [1,2,3,4]){
  const s=upgradeState();s.world.inventory.pocket[4].count=count;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select(4,5));const done=x.ui.confirm(),r=x.calls[0];assert.equal(r.path,'/api/inventory/enchant');assert.deepEqual(r.body,{epoch:3,request_id:'enchant-1',material_slot:4,expected_material:before.inventory.pocket[4],target_slot:5,expected_target:before.inventory.pocket[5]});
  x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);const op=upgradeReceipt(r.body,code);
  for(const field of ['material','target','result']){const bad=copy(op);bad.observed[field]=field==='result'?null:false;x.event(bad);assert.equal(x.ui.operation,null)}
  x.event(op);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,code===1?/成功升级至 1 \/ 等级 2/:code===2?/保持原样/:code===3?/已销毁/:/附加属性已清除，装备保留/);assert.deepEqual(x.ui.world,before);x.event(upgradeReceipt(r.body,code===1?4:1));assert.equal(x.ui.operation.observed.result.result,code);r.reject({serverRejected:true});await done;assert.equal(x.refreshes,0);
 }
});
test('upgrade pending before C4 accepts four legal candidates without treating them as acknowledgement',()=>{
 for(const code of [1,2,3,4]){const s=upgradeState(),op=upgradeReceipt(upgradeBody(),code,'pending');op.observed={material:true,target:true,result:null};s.world.inventory_operation=op;const x=setup(s);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);x.event(upgradeReceipt(upgradeBody(),code));assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.calls.length,0)}
});
test('upgrade rejects wrong profile, mismatched postimages and malformed or unknown results',()=>{
 const edits=[o=>o.profile_id=profile().profile_id,o=>o.profile_id='ordinary-hit-stone-311-v1',o=>o.target.item=5910,o=>o.target.option_level=2,o=>o.target.option=0,o=>o.expected_after.material=o.material,o=>o.expected_after.target={...o.target,option:1,option_level:1},o=>o.expected_after.target={...o.target,option:1,option_level:0},o=>o.expected_after.target=null,o=>o.expected_after.target.extra=0,o=>o.observed.result={result:4,target_slot:5},o=>o.observed.result={result:5,target_slot:null},o=>o.observed.result={result:true,target_slot:5},o=>o.observed.result={result:1,target_slot:1},o=>o.observed.result.extra=0];
 for(const edit of edits){const s=upgradeState(),op=upgradeReceipt(upgradeBody());edit(op);s.world.inventory_operation=op;assert.equal(setup(s).ui.operation,null)}
 for(const code of [1,2,3,4])for(const other of [1,2,3,4].filter(n=>n!==code)){const s=upgradeState(),op=upgradeReceipt(upgradeBody(),code);op.expected_after.target=upgradeReceipt(upgradeBody(),other).expected_after.target;s.world.inventory_operation=op;assert.equal(setup(s).ui.operation,null)}
});
test('upgrade rejection requires zero observations; restored terminal cannot be upgraded by later evidence',()=>{
 for(const status of ['confirmed','rejected','unconfirmed','conflict']){const s=upgradeState(),op=upgradeReceipt(upgradeBody(),status==='rejected'?0:4,status);s.world.inventory_operation=op;const x=setup(s);assert.equal(x.ui.operation.status,status);x.event(upgradeReceipt(upgradeBody(),1));assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,!['confirmed','rejected'].includes(status));assert.equal(x.calls.length,0)}
 for(const field of ['material','target']){const s=upgradeState(),op=upgradeReceipt(upgradeBody(),0,'rejected');op.observed[field]=true;s.world.inventory_operation=op;assert.equal(setup(s).ui.operation,null)}
});
test('upgrade contradictions preserve all legal postimages and read-only recovery history',async()=>{
 for(const first of [1,2,3,4])for(const next of [0,1,2,3,4].filter(n=>n!==first)){
  const x=setup(upgradeState());assert.ok(x.select(4,5));const done=x.ui.confirm(),r=x.calls[0],op=upgradeReceipt(r.body,first,'pending');x.event(op);const conflict=copy(op);conflict.status='conflict';conflict.observed.result={result:next,target_slot:next===1?5:null};x.event(conflict);assert.equal(x.ui.operation.status,'conflict');assert.deepEqual(copy(x.ui.operation.expected_after),conflict.expected_after);x.event(upgradeReceipt(r.body,first));assert.equal(x.ui.operation.status,'conflict');r.resolve({});await done;assert.equal(x.refreshes,1);
  const s=upgradeState();s.epoch=4;s.world.inventory_previous={original_epoch:3,prior_session:true,operation:conflict};x.live.epoch=4;x.live.generation=2;x.ui.sync(s);assert.equal(x.ui.previous.operation.status,'conflict');assert.match(x.node('status').textContent,/不补记旧请求成功/);x.event(upgradeReceipt(r.body,first),{id:40});assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1);
 }
});
test('result4 on old profiles is diagnostic conflict only and unknown result5 is never admitted',()=>{
 for(const material of [875,311])for(const target of [201,5910]){
  const body={request_id:'old-result4',material_slot:0,expected_material:item(material),target_slot:1,expected_target:item(target,1)};
  for(const code of [4,5])for(const status of ['pending','confirmed','unconfirmed','conflict']){const s=material===311?randomState():state(),op=material===311?randomReceipt(body,code,status):receipt(body,status);op.observed.result={result:code,target_slot:null};s.world.inventory_operation=op;const x=setup(s);assert.equal(x.ui.operation?.status??null,code===4&&status==='conflict'?'conflict':null);assert.doesNotMatch(x.node('status').textContent,/属性已清除/)}
 }
});
const attackProfile=()=>({...profile(),profile_id:'refined-attack-stone-876-v1',material_item:876,option:2});
const attackState=()=>{const s=upgradeState();s.enchant_capabilities.profiles.push(attackProfile());s.world.inventory.pocket[6]=item(876,6,10);s.world.inventory.pocket[7]=item(170,7);return s};
function attackReceipt(body,status='pending'){const op=receipt(body,status);op.profile_id=attackProfile().profile_id;op.expected_after.target.option=2;return op}
test('876 exact fourth capability coexists with all legacy lists and top-level875 fallback',()=>{
 const x=setup(attackState());for(const id of [875,311,319,876])assert.equal(x.ui.getProfile(id).material_item,id);
 const detached=x.ui.getProfile(876);detached.target_items.push(170);assert.deepEqual(copy(x.ui.getProfile(876)),attackProfile());
 for(const n of [0,2,3]){const s=attackState();if(n)s.enchant_capabilities.profiles.length=n;else delete s.enchant_capabilities;const y=setup(s);assert.equal(y.ui.getProfile(876),null);assert.equal(y.ui.selectMaterial(6),false);assert.ok(y.ui.getProfile(875));assert.equal(!!y.ui.getProfile(311),n>=2);assert.equal(!!y.ui.getProfile(319),n===3)}
 const edits=[s=>s.enchant_capabilities.extra=0,s=>s.enchant_capabilities.profiles.reverse(),s=>s.enchant_capabilities.profiles.splice(2,1),s=>s.enchant_capabilities.profiles.push(attackProfile()),s=>delete s.enchant_capabilities.profiles[1],...Object.keys(attackProfile()).map(k=>s=>delete s.enchant_capabilities.profiles[3][k]),...Object.entries({profile_id:'other',material_item:'876',quantity:2,option:1,option_level:2,random:true,target_items:[201,5910,170],extra:0}).map(([k,v])=>s=>s.enchant_capabilities.profiles[3][k]=v)];
 for(const edit of edits){const s=attackState();edit(s);const y=setup(s);assert.equal(y.ui.getProfile(876),null);assert.equal(y.ui.selectMaterial(6),false);assert.ok(y.ui.getProfile(875))}
});
test('876 preview shows option2 level1 with fixed rule, excludes170 and cancels without POST',async()=>{
 const x=setup(attackState());for(const target of [1,2]){assert.ok(x.select(6,target));assert.match(x.node('preview').textContent,/添加附加属性 2 \/ 等级 1/);assert.match(x.node('preview').textContent,/固定成功/);assert.match(x.node('preview').textContent,/10 件 → 9 件/);assert.doesNotMatch(x.node('preview').textContent,/随机|攻击力\+|伤害|100%/);x.ui.cancel();await x.ui.confirm()}
 assert.equal(x.calls.length,0);assert.ok(x.ui.selectMaterial(6));assert.equal(x.ui.selectTarget(7),false);assert.equal(x.ui.selectTarget(5),false);assert.deepEqual(x.node('target').children.map(n=>n.value),['','1','2']);assert.ok(x.select(4,5));assert.ok(x.ui.selectMaterial(6));assert.equal(x.ui.targetChoice,null);
});
test('876 complete ordinary records and final capability/source/owner guards reject before POST',async()=>{
 const edits=[s=>s.world.inventory.pocket[6].count=0,s=>s.world.inventory.pocket[6].count=1000,s=>s.world.inventory.pocket[6].item=877,s=>s.world.inventory.pocket[1].item=170,s=>s.world.inventory.pocket[1].count=2];
 for(const slot of [6,1])edits.push(s=>s.world.inventory.pocket[slot].extra=0,s=>s.world.inventory.pocket[slot].count=true,s=>s.world.inventory.pocket[slot].slot=9,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[slot][k]=1),...Object.keys(item()).map(k=>s=>delete s.world.inventory.pocket[slot][k]));
 for(const edit of edits){const s=attackState();edit(s);const x=setup(s);assert.equal(x.select(6,1),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const edit of [x=>x.ui.capabilities.profiles.pop(),x=>x.ui.capabilities.profiles[3].option=1,x=>x.ui.world.inventory.pocket[6].count--,x=>x.ui.world.inventory.pocket[1].option=2,x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.world.player.entity_id++,x=>x.shared='other operation']){const x=setup(attackState());assert.ok(x.select(6,1));edit(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('876 exact intent and three receipts settle option2 only; lateHTTP cannot replaceSSE',async()=>{
 for(const count of [1,999])for(const target of [1,2]){const s=attackState();s.world.inventory.pocket[6].count=count;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select(6,target));const done=x.ui.confirm(),r=x.calls[0];assert.deepEqual(r.body,{epoch:3,request_id:'enchant-1',material_slot:6,expected_material:before.inventory.pocket[6],target_slot:target,expected_target:before.inventory.pocket[target]});assert.equal(r.path,'/api/inventory/enchant');
  const op=attackReceipt(r.body,'confirmed');for(const field of ['material','target','result']){const bad=copy(op);bad.observed[field]=field==='result'?null:false;x.event(bad);assert.equal(x.ui.operation,null)}
  for(const code of [2,3,4]){const bad=copy(op);bad.observed.result={result:code,target_slot:null};x.event(bad);assert.equal(x.ui.operation,null)}
  for(const edit of [o=>o.expected_after.target.option=1,o=>o.expected_after.target.option_level=2,o=>o.profile_id=profile().profile_id,o=>o.expected_after.target=null,o=>o.expected_after.material=o.material]){const bad=copy(op);edit(bad);x.event(bad);assert.equal(x.ui.operation,null)}
  const partial=attackReceipt(r.body);x.event(partial);partial.observed.material=true;x.event(partial);partial.observed.result={result:1,target_slot:target};x.event(partial);assert.equal(x.ui.busy,true);x.event(op);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.deepEqual(x.ui.world,before);x.event(attackReceipt(r.body));r.reject({serverRejected:true});await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.refreshes,0);assert.equal(x.calls.length,1)
 }
});
test('876 unknown and conflict stay locked across refresh; historical receipts cannot acknowledge new entry',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup(attackState());assert.ok(x.select(6,1));const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{x.event(attackReceipt(r.body,kind));r.resolve({})}await done;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  const s=attackState();s.last_event_id=20;s.world.inventory.pocket[6].count--;s.world.inventory.pocket[1].option=2;s.world.inventory.pocket[1].option_level=1;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.notEqual(x.ui.operation?.status,'confirmed');
  x.live.epoch=4;x.live.generation=2;const fresh=attackState();fresh.epoch=4;fresh.world.inventory_previous={original_epoch:3,prior_session:true,operation:attackReceipt(r.body,'unconfirmed')};x.ui.sync(fresh);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);x.event(attackReceipt(r.body,'confirmed'),{epoch:3,id:50},1);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1)
 }
});
const evasionProfile=()=>({...profile(),profile_id:'refined-evasion-stone-877-v1',material_item:877,option:4});
const evasionState=()=>{const s=attackState();s.enchant_capabilities.profiles.push(evasionProfile());s.world.inventory.pocket[8]=item(877,8,10);s.world.inventory.pocket[9]={...item(201,9),option:2,option_level:1};return s};
function evasionReceipt(body,status='pending'){const op=receipt(body,status);op.profile_id=evasionProfile().profile_id;op.expected_after.target.option=4;return op}
test('877 exact fifth profile preserves old prefixes and rejects malformed or unknown capabilities',()=>{
 const x=setup(evasionState());for(const id of [875,311,319,876,877])assert.equal(x.ui.getProfile(id).material_item,id);
 const detached=x.ui.getProfile(877);detached.target_items.push(170);assert.deepEqual(copy(x.ui.getProfile(877)),evasionProfile());
 for(const n of [0,2,3,4]){const s=evasionState();if(n)s.enchant_capabilities.profiles.length=n;else delete s.enchant_capabilities;const y=setup(s);assert.equal(y.ui.getProfile(877),null);assert.equal(y.ui.selectMaterial(8),false);assert.ok(y.ui.getProfile(875));for(const [i,id] of [311,319,876].entries())assert.equal(!!y.ui.getProfile(id),n>=i+2)}
 const edits=[s=>s.enchant_capabilities.extra=0,s=>s.enchant_capabilities.profiles.reverse(),s=>s.enchant_capabilities.profiles.splice(2,1),s=>s.enchant_capabilities.profiles[4]=attackProfile(),s=>s.enchant_capabilities.profiles.push(evasionProfile()),s=>delete s.enchant_capabilities.profiles[2],...Object.keys(evasionProfile()).map(k=>s=>delete s.enchant_capabilities.profiles[4][k]),...Object.entries({profile_id:'other',material_item:878,quantity:2,option:2,option_level:2,random:true,target_items:[5910,201],extra:0}).map(([k,v])=>s=>s.enchant_capabilities.profiles[4][k]=v)];
 for(const edit of edits){const s=evasionState();edit(s);const y=setup(s);assert.equal(y.ui.getProfile(877),null);assert.equal(y.ui.selectMaterial(8),false);assert.ok(y.ui.getProfile(875))}
});
test('877 normal DOM previews fixed4/1 and cancels with zero POST; existing enhanced201 stays excluded',async()=>{
 const x=setup(evasionState()),before=copy(x.ui.world);
 for(const target of [1,2]){x.node('material').value='8';assert.ok(x.node('material').onchange());x.node('target').value=String(target);assert.ok(x.node('target').onchange());assert.ok(x.node('select').onclick());assert.match(x.node('preview').textContent,/精炼的回避石/);assert.match(x.node('preview').textContent,/添加附加属性 4 \/ 等级 1/);assert.match(x.node('preview').textContent,/固定成功/);assert.match(x.node('preview').textContent,/10 件 → 9 件/);assert.doesNotMatch(x.node('preview').textContent,/随机|回避率|100%|C3|C4/);x.node('cancel').onclick();await x.node('confirm').onclick()}
 assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);assert.ok(x.ui.selectMaterial(8));for(const slot of [5,7,9])assert.equal(x.ui.selectTarget(slot),false);assert.deepEqual(x.node('target').children.map(n=>n.value),['','1','2']);assert.ok(x.select(4,5));assert.ok(x.ui.selectMaterial(8));assert.equal(x.ui.targetChoice,null);
});
test('877 both complete records and final source/capability/owner/stream/shared guards fail before POST',async()=>{
 const edits=[s=>s.world.inventory.pocket[8].count=0,s=>s.world.inventory.pocket[8].count=1000,s=>s.world.inventory.pocket[8].item=878,s=>s.world.inventory.pocket[1].item=170,s=>s.world.inventory.pocket[1].count=2];
 for(const slot of [8,1])edits.push(s=>s.world.inventory.pocket[slot].extra=0,s=>s.world.inventory.pocket[slot].count=true,s=>s.world.inventory.pocket[slot].slot=19,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[slot][k]=1),...Object.keys(item()).map(k=>s=>delete s.world.inventory.pocket[slot][k]));
 for(const edit of edits){const s=evasionState();edit(s);const x=setup(s);assert.equal(x.select(8,1),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const edit of [x=>x.ui.capabilities.profiles.pop(),x=>x.ui.capabilities.profiles[4].option=2,x=>x.ui.capabilities.profiles[4].random=true,x=>x.ui.world.inventory.pocket[8].count--,x=>x.ui.world.inventory.pocket[1].duration++,x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.world.player.entity_id++,x=>x.shared='other operation']){const x=setup(evasionState());assert.ok(x.select(8,1));edit(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('877 exact single dispatch and three observations settle only4/1 without optimistic asset mutation',async()=>{
 for(const count of [1,999])for(const target of [1,2]){const s=evasionState();s.world.inventory.pocket[8].count=count;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select(8,target));const done=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(r.path,'/api/inventory/enchant');assert.deepEqual(r.body,{epoch:3,request_id:'enchant-1',material_slot:8,expected_material:before.inventory.pocket[8],target_slot:target,expected_target:before.inventory.pocket[target]});
  const op=evasionReceipt(r.body,'confirmed');assert.equal(op.expected_after.material?.count??0,count-1);
  for(const field of ['material','target','result']){const bad=copy(op);bad.observed[field]=field==='result'?null:false;x.event(bad);assert.equal(x.ui.operation,null)}
  for(const code of [2,3,4]){const bad=copy(op);bad.observed.result={result:code,target_slot:null};x.event(bad);assert.equal(x.ui.operation,null)}
  for(const edit of [o=>o.expected_after.target.option=1,o=>o.expected_after.target.option=2,o=>o.expected_after.target.option=8,o=>o.expected_after.target.option_level=2,o=>o.profile_id=attackProfile().profile_id,o=>o.expected_after.target=null,o=>o.expected_after.material=o.material]){const bad=copy(op);edit(bad);x.event(bad);assert.equal(x.ui.operation,null)}
  const partial=evasionReceipt(r.body);x.event(partial);partial.observed.material=true;x.event(partial);partial.observed.result={result:1,target_slot:target};x.event(partial);assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.deepEqual(x.ui.world,before);x.event(op);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.deepEqual(x.ui.world,before);x.event(evasionReceipt(r.body));r.reject({serverRejected:true});await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.refreshes,0)
 }
});
test('877 stale stream/epoch/event and old actor HTTP cannot settle current ownership',async()=>{
 const x=setup(evasionState());assert.ok(x.select(8,1));const done=x.ui.confirm(),r=x.calls[0],op=evasionReceipt(r.body,'confirmed');
 x.event(op,{epoch:2,id:90});x.event(op,{id:90},0);x.event(op,{id:5});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 const fresh=evasionState();fresh.last_event_id=100;fresh.world.player.entity_id=23;x.live.generation=2;x.ui.sync(fresh);x.event(op,{id:101},1);r.resolve(op);await done;assert.notEqual(x.ui.operation?.status,'confirmed');assert.equal(x.calls.length,1);
});
test('877 unknown/conflict remain locked without replay and previous-session receipts cannot ACK fresh entry',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup(evasionState());assert.ok(x.select(8,1));const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{const op=evasionReceipt(r.body,kind);if(kind==='conflict'){op.observed.material=true;op.observed.result={result:3,target_slot:null}}x.event(op);r.resolve({})}await done;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  const s=evasionState();s.last_event_id=20;s.world.inventory.pocket[8].count--;s.world.inventory.pocket[1].option=4;s.world.inventory.pocket[1].option_level=1;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.notEqual(x.ui.operation?.status,'confirmed');
  x.live.epoch=4;x.live.generation=2;const fresh=evasionState();fresh.epoch=4;fresh.world.inventory_previous={original_epoch:3,prior_session:true,operation:evasionReceipt(r.body,'unconfirmed')};x.ui.sync(fresh);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);x.event(evasionReceipt(r.body,'confirmed'),{epoch:3,id:50},1);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1)
 }
});
// T1271 contract-shaped offline fixtures; not an actual server or model result.
const strengthProfile=()=>({...profile(),profile_id:'refined-strength-stone-878-v1',material_item:878,option:8});
const strengthState=()=>{const s=evasionState();s.enchant_capabilities.profiles.push(strengthProfile());s.world.inventory.pocket[10]=item(878,10,10);return s};
function strengthReceipt(body,status='pending'){const op=receipt(body,status);op.profile_id=strengthProfile().profile_id;op.expected_after.target.option=8;return op}
test('878 exact sixth capability preserves every earlier prefix and legacy875',()=>{
 const x=setup(strengthState());for(const id of [875,311,319,876,877,878])assert.equal(x.ui.getProfile(id).material_item,id);
 const detached=x.ui.getProfile(878);detached.target_items.push(170);assert.deepEqual(copy(x.ui.getProfile(878)),strengthProfile());
 for(const n of [0,1,2,3,4,5]){const s=strengthState();if(n)s.enchant_capabilities.profiles.length=n;else delete s.enchant_capabilities;const y=setup(s);assert.equal(y.ui.getProfile(878),null);assert.equal(y.ui.selectMaterial(10),false);assert.ok(y.ui.getProfile(875));for(const [i,id]of [311,319,876,877].entries())assert.equal(!!y.ui.getProfile(id),n>=i+2)}
 const edits=[s=>s.enchant_capabilities.extra=0,s=>s.enchant_capabilities.profiles.reverse(),s=>s.enchant_capabilities.profiles.splice(2,1),s=>s.enchant_capabilities.profiles[5]=evasionProfile(),s=>s.enchant_capabilities.profiles.push(strengthProfile()),s=>delete s.enchant_capabilities.profiles[4],...Object.keys(strengthProfile()).map(k=>s=>delete s.enchant_capabilities.profiles[5][k]),...Object.entries({profile_id:'other',material_item:'878',quantity:true,option:4,option_level:2,random:true,target_items:[5910,201],extra:0}).map(([k,v])=>s=>s.enchant_capabilities.profiles[5][k]=v)];
 for(const edit of edits){const s=strengthState();edit(s);const y=setup(s);assert.equal(y.ui.getProfile(878),null);assert.equal(y.ui.selectMaterial(10),false);assert.ok(y.ui.getProfile(875))}
});
test('878 normal DOM previews8/1, excludes old enhanced201 and cancels with zero POST',async()=>{
 const x=setup(strengthState()),before=copy(x.ui.world);
 for(const target of [1,2]){x.node('material').value='10';assert.ok(x.node('material').onchange());x.node('target').value=String(target);assert.ok(x.node('target').onchange());assert.ok(x.node('select').onclick());assert.match(x.node('preview').textContent,/精炼的力量石/);assert.match(x.node('preview').textContent,/添加附加属性 8 \/ 等级 1/);assert.match(x.node('preview').textContent,/固定成功/);assert.match(x.node('preview').textContent,/10 件 → 9 件/);assert.doesNotMatch(x.node('preview').textContent,/随机|力量\+|攻击力|100%|C3|C4/);x.node('cancel').onclick();await x.node('confirm').onclick()}
 assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);assert.ok(x.ui.selectMaterial(10));for(const slot of [5,7,9])assert.equal(x.ui.selectTarget(slot),false);assert.deepEqual(x.node('target').children.map(n=>n.value),['','1','2']);
 assert.ok(x.select(4,5));assert.ok(x.ui.selectMaterial(10));assert.equal(x.ui.targetChoice,null);assert.ok(x.select(10,1));assert.ok(x.ui.selectMaterial(8));assert.equal(x.ui.preview,null);await x.ui.confirm();assert.equal(x.calls.length,0);assert.ok(x.ui.select());assert.match(x.node('preview').textContent,/附加属性 4 \/ 等级 1/);x.ui.cancel();
});
test('878 complete records, final source/capability/owner/stream/shared gates reject before POST',async()=>{
 const edits=[s=>s.world.inventory.pocket[10].count=0,s=>s.world.inventory.pocket[10].count=1000,s=>s.world.inventory.pocket[10].item=879,s=>s.world.inventory.pocket[1].item=170,s=>s.world.inventory.pocket[1].count=2];
 for(const slot of [10,1])edits.push(s=>s.world.inventory.pocket[slot].extra=0,s=>s.world.inventory.pocket[slot].count=true,s=>s.world.inventory.pocket[slot].count=1.5,s=>s.world.inventory.pocket[slot].slot=19,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[slot][k]=1),...Object.keys(item()).map(k=>s=>delete s.world.inventory.pocket[slot][k]));
 for(const edit of edits){const s=strengthState();edit(s);const x=setup(s);assert.equal(x.select(10,1),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const edit of [x=>x.ui.capabilities.profiles.pop(),x=>x.ui.capabilities.profiles[5].option=4,x=>x.ui.capabilities.profiles[5].random=true,x=>x.ui.world.inventory.pocket[10].count--,x=>x.ui.world.inventory.pocket[1].duration++,x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.world.player.entity_id++,x=>x.shared='other operation']){const x=setup(strengthState());assert.ok(x.select(10,1));edit(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('878 exact single request and three observations confirm only8/1; lateHTTP cannot lowerSSE',async()=>{
 for(const count of [1,999])for(const target of [1,2]){const s=strengthState();s.world.inventory.pocket[10].count=count;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select(10,target));const done=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(r.path,'/api/inventory/enchant');assert.deepEqual(r.body,{epoch:3,request_id:'enchant-1',material_slot:10,expected_material:before.inventory.pocket[10],target_slot:target,expected_target:before.inventory.pocket[target]});
  const op=strengthReceipt(r.body,'confirmed');assert.equal(op.expected_after.material?.count??0,count-1);
  for(const field of ['material','target','result']){const bad=copy(op);bad.observed[field]=field==='result'?null:false;x.event(bad);assert.equal(x.ui.operation,null)}
  for(const code of [2,3,4]){const bad=copy(op);bad.observed.result={result:code,target_slot:null};x.event(bad);assert.equal(x.ui.operation,null)}
  for(const edit of [o=>o.expected_after.target.option=1,o=>o.expected_after.target.option=2,o=>o.expected_after.target.option=4,o=>o.expected_after.target.option_level=2,o=>o.profile_id=evasionProfile().profile_id,o=>o.material.item=877,o=>o.observed.result.target_slot=3,o=>o.expected_after.target=null,o=>o.expected_after.material=o.material]){const bad=copy(op);edit(bad);x.event(bad);assert.equal(x.ui.operation,null)}
  const partial=strengthReceipt(r.body);x.event(partial);partial.observed.material=true;x.event(partial);partial.observed.result={result:1,target_slot:target};x.event(partial);assert.equal(x.ui.busy,true);assert.deepEqual(x.ui.world,before);x.event(op);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.deepEqual(x.ui.world,before);x.event(strengthReceipt(r.body));r.reject({serverRejected:true});await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.refreshes,0)
 }
});
test('878 clean refusal requires no asset observations and remains authoritative after late success',async()=>{
 for(const target of [1,2]){const x=setup(strengthState()),before=copy(x.ui.world);assert.ok(x.select(10,target));const done=x.ui.confirm(),r=x.calls[0],op=strengthReceipt(r.body,'rejected');for(const field of ['material','target']){const bad=copy(op);bad.observed[field]=true;x.event(bad);assert.equal(x.ui.operation,null)}x.event(op);assert.equal(x.ui.operation.status,'rejected');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器拒绝/);x.event(strengthReceipt(r.body,'confirmed'));r.resolve(strengthReceipt(r.body,'confirmed'));await done;assert.equal(x.ui.operation.status,'rejected');assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);assert.deepEqual(x.ui.world,before)}
});
test('878 old stream, epoch, event and actor HTTP cannot settle new ownership',async()=>{
 const x=setup(strengthState());assert.ok(x.select(10,1));const done=x.ui.confirm(),r=x.calls[0],op=strengthReceipt(r.body,'confirmed');x.event(op,{epoch:2,id:90});x.event(op,{id:90},0);x.event(op,{id:5});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 const fresh=strengthState();fresh.last_event_id=100;fresh.world.player.entity_id=23;x.live.generation=2;x.ui.sync(fresh);x.event(op,{id:101},1);r.resolve(op);await done;assert.notEqual(x.ui.operation?.status,'confirmed');assert.equal(x.calls.length,1);
});
test('878 unknown, partial and contradictory fixed outcomes stay locked without replay or fullsnapshot ACK',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup(strengthState());assert.ok(x.select(10,1));const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{const op=strengthReceipt(r.body,kind);op.observed.material=true;if(kind==='conflict')op.observed.result={result:2,target_slot:null};x.event(op);r.resolve({})}await done;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  const s=strengthState();s.last_event_id=20;s.world.inventory.pocket[10].count--;s.world.inventory.pocket[1].option=8;s.world.inventory.pocket[1].option_level=1;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.notEqual(x.ui.operation?.status,'confirmed');
  x.live.epoch=4;x.live.generation=2;const fresh=strengthState();fresh.epoch=4;fresh.world.inventory_previous={original_epoch:3,prior_session:true,operation:strengthReceipt(r.body,'unconfirmed')};x.ui.sync(fresh);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);x.event(strengthReceipt(r.body,'confirmed'),{epoch:3,id:50},1);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1)
 }
});

// T1295 contract-shaped offline fixtures; not an actual server or model result.
const agilityProfile=()=>({...profile(),profile_id:'refined-agility-stone-879-v1',material_item:879,option:16});
const agilityState=()=>{const s=strengthState();s.enchant_capabilities.profiles.push(agilityProfile());s.world.inventory.pocket[12]=item(879,12,10);s.world.inventory.pocket[11]={...item(201,11),option:8,option_level:1};return s};
function agilityReceipt(body,status='pending'){const op=receipt(body,status);op.profile_id=agilityProfile().profile_id;op.expected_after.target.option=16;return op}
test('879 exact seventh capability preserves every earlier prefix and legacy875',()=>{
 const x=setup(agilityState());for(const id of [875,311,319,876,877,878,879])assert.equal(x.ui.getProfile(id).material_item,id);
 const detached=x.ui.getProfile(879);detached.target_items.push(170);assert.deepEqual(copy(x.ui.getProfile(879)),agilityProfile());
 for(const n of [0,1,2,3,4,5,6]){const s=agilityState();if(n)s.enchant_capabilities.profiles.length=n;else delete s.enchant_capabilities;const y=setup(s);assert.equal(y.ui.getProfile(879),null);assert.equal(y.ui.selectMaterial(12),false);assert.ok(y.ui.getProfile(875));for(const [i,id]of [311,319,876,877,878].entries())assert.equal(!!y.ui.getProfile(id),n>=i+2)}
 const edits=[s=>s.enchant_capabilities.extra=0,s=>s.enchant_capabilities.profiles[6].material_item=880,s=>s.enchant_capabilities.profiles[6].material_item=true,s=>s.enchant_capabilities.profiles[6].option=true,s=>s.enchant_capabilities.profiles.reverse(),s=>s.enchant_capabilities.profiles.splice(2,1),s=>s.enchant_capabilities.profiles[6]=evasionProfile(),s=>s.enchant_capabilities.profiles.push(agilityProfile()),s=>delete s.enchant_capabilities.profiles[4],...Object.keys(agilityProfile()).map(k=>s=>delete s.enchant_capabilities.profiles[6][k]),...Object.entries({profile_id:'other',material_item:'879',quantity:true,option:8,option_level:2,random:true,target_items:[5910,201],extra:0}).map(([k,v])=>s=>s.enchant_capabilities.profiles[6][k]=v)];
 for(const edit of edits){const s=agilityState();edit(s);const y=setup(s);assert.equal(y.ui.getProfile(879),null);assert.equal(y.ui.selectMaterial(12),false);assert.ok(y.ui.getProfile(875))}
});
test('879 normal DOM previews16/1, excludes old enhanced201 and cancels with zero POST',async()=>{
 const x=setup(agilityState()),before=copy(x.ui.world);
 for(const target of [1,2]){x.node('material').value='12';assert.ok(x.node('material').onchange());x.node('target').value=String(target);assert.ok(x.node('target').onchange());assert.ok(x.node('select').onclick());assert.match(x.node('preview').textContent,/精炼的敏捷石/);assert.match(x.node('preview').textContent,/添加附加属性 16 \/ 等级 1/);assert.match(x.node('preview').textContent,/固定成功/);assert.match(x.node('preview').textContent,/10 件 → 9 件/);assert.doesNotMatch(x.node('preview').textContent,/随机|敏捷\+|攻击力|100%|C3|C4/);x.node('cancel').onclick();await x.node('confirm').onclick()}
 assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);assert.ok(x.ui.selectMaterial(12));for(const slot of [5,7,9,11])assert.equal(x.ui.selectTarget(slot),false);assert.deepEqual(x.node('target').children.map(n=>n.value),['','1','2']);
 assert.ok(x.select(4,5));assert.ok(x.ui.selectMaterial(12));assert.equal(x.ui.targetChoice,null);assert.ok(x.select(12,1));assert.ok(x.ui.selectMaterial(8));assert.equal(x.ui.preview,null);await x.ui.confirm();assert.equal(x.calls.length,0);assert.ok(x.ui.select());assert.match(x.node('preview').textContent,/附加属性 4 \/ 等级 1/);x.ui.cancel();
});
test('879 complete records, final source/capability/owner/stream/shared gates reject before POST',async()=>{
 const edits=[s=>s.world.inventory.pocket[12].count=0,s=>s.world.inventory.pocket[12].count=1000,s=>s.world.inventory.pocket[12].item=880,s=>s.world.inventory.pocket[1].item=170,s=>s.world.inventory.pocket[1].count=2];
 for(const slot of [12,1])edits.push(s=>s.world.inventory.pocket[slot].extra=0,s=>s.world.inventory.pocket[slot].count=true,s=>s.world.inventory.pocket[slot].count=1.5,s=>s.world.inventory.pocket[slot].slot=19,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[slot][k]=1),...Object.keys(item()).map(k=>s=>delete s.world.inventory.pocket[slot][k]));
 for(const edit of edits){const s=agilityState();edit(s);const x=setup(s);assert.equal(x.select(12,1),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const edit of [x=>x.ui.capabilities.profiles.pop(),x=>x.ui.capabilities.profiles[6].option=4,x=>x.ui.capabilities.profiles[6].random=true,x=>x.ui.world.inventory.pocket[12].count--,x=>x.ui.world.inventory.pocket[1].duration++,x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.world.player.entity_id++,x=>x.shared='other operation']){const x=setup(agilityState());assert.ok(x.select(12,1));edit(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('879 exact single request and three observations confirm only16/1; lateHTTP cannot lowerSSE',async()=>{
 for(const count of [1,999])for(const target of [1,2]){const s=agilityState();s.world.inventory.pocket[12].count=count;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select(12,target));const done=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(r.path,'/api/inventory/enchant');assert.deepEqual(r.body,{epoch:3,request_id:'enchant-1',material_slot:12,expected_material:before.inventory.pocket[12],target_slot:target,expected_target:before.inventory.pocket[target]});
  const op=agilityReceipt(r.body,'confirmed');assert.equal(op.expected_after.material?.count??0,count-1);
  for(const field of ['material','target','result']){const bad=copy(op);bad.observed[field]=field==='result'?null:false;x.event(bad);assert.equal(x.ui.operation,null)}
  for(const code of [2,3,4]){const bad=copy(op);bad.observed.result={result:code,target_slot:null};x.event(bad);assert.equal(x.ui.operation,null)}
  for(const edit of [o=>o.expected_after.target.option=1,o=>o.expected_after.target.option=2,o=>o.expected_after.target.option=4,o=>o.expected_after.target.option=8,o=>o.expected_after.target.option_level=2,o=>o.profile_id=evasionProfile().profile_id,o=>o.material.item=877,o=>o.observed.result.target_slot=3,o=>o.expected_after.target=null,o=>o.expected_after.material=o.material]){const bad=copy(op);edit(bad);x.event(bad);assert.equal(x.ui.operation,null)}
  const partial=agilityReceipt(r.body);x.event(partial);partial.observed.material=true;x.event(partial);partial.observed.result={result:1,target_slot:target};x.event(partial);assert.equal(x.ui.busy,true);assert.deepEqual(x.ui.world,before);x.event(op);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.deepEqual(x.ui.world,before);x.event(agilityReceipt(r.body));r.reject({serverRejected:true});await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.refreshes,0)
 }
});
test('879 clean refusal requires no asset observations and remains authoritative after late success',async()=>{
 for(const target of [1,2]){const x=setup(agilityState()),before=copy(x.ui.world);assert.ok(x.select(12,target));const done=x.ui.confirm(),r=x.calls[0],op=agilityReceipt(r.body,'rejected');for(const field of ['material','target']){const bad=copy(op);bad.observed[field]=true;x.event(bad);assert.equal(x.ui.operation,null)}x.event(op);assert.equal(x.ui.operation.status,'rejected');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器拒绝/);x.event(agilityReceipt(r.body,'confirmed'));r.resolve(agilityReceipt(r.body,'confirmed'));await done;assert.equal(x.ui.operation.status,'rejected');assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);assert.deepEqual(x.ui.world,before)}
});
test('879 old stream, epoch, event and actor HTTP cannot settle new ownership',async()=>{
 const x=setup(agilityState());assert.ok(x.select(12,1));const done=x.ui.confirm(),r=x.calls[0],op=agilityReceipt(r.body,'confirmed');x.event(op,{epoch:2,id:90});x.event(op,{id:90},0);x.event(op,{id:5});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 const fresh=agilityState();fresh.last_event_id=100;fresh.world.player.entity_id=23;x.live.generation=2;x.ui.sync(fresh);x.event(op,{id:101},1);r.resolve(op);await done;assert.notEqual(x.ui.operation?.status,'confirmed');assert.equal(x.calls.length,1);
});
test('879 unknown, partial and contradictory fixed outcomes stay locked without replay or fullsnapshot ACK',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup(agilityState());assert.ok(x.select(12,1));const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{const op=agilityReceipt(r.body,kind);op.observed.material=true;if(kind==='conflict')op.observed.result={result:2,target_slot:null};x.event(op);r.resolve({})}await done;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  const s=agilityState();s.last_event_id=20;s.world.inventory.pocket[12].count--;s.world.inventory.pocket[1].option=16;s.world.inventory.pocket[1].option_level=1;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.notEqual(x.ui.operation?.status,'confirmed');
  x.live.epoch=4;x.live.generation=2;const fresh=agilityState();fresh.epoch=4;fresh.world.inventory_previous={original_epoch:3,prior_session:true,operation:agilityReceipt(r.body,'unconfirmed')};x.ui.sync(fresh);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);x.event(agilityReceipt(r.body,'confirmed'),{epoch:3,id:50},1);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1)
 }
});

// T1310 contract-shaped offline fixtures; not an actual server or model result.
const accuracyProfile=()=>({...profile(),profile_id:'refined-accuracy-stone-880-v1',material_item:880,option:32});
const accuracyState=()=>{const s=agilityState();s.enchant_capabilities.profiles.push(accuracyProfile());s.world.inventory.pocket[14]=item(880,14,10);s.world.inventory.pocket[13]={...item(201,13),option:16,option_level:1};return s};
function accuracyReceipt(body,status='pending'){const op=receipt(body,status);op.profile_id=accuracyProfile().profile_id;op.expected_after.target.option=32;return op}
test('880 exact eighth capability preserves every earlier prefix and legacy875',()=>{
 const x=setup(accuracyState());for(const id of [875,311,319,876,877,878,879,880])assert.equal(x.ui.getProfile(id).material_item,id);
 const detached=x.ui.getProfile(880);detached.target_items.push(170);assert.deepEqual(copy(x.ui.getProfile(880)),accuracyProfile());
 for(const n of [0,1,2,3,4,5,6,7]){const s=accuracyState();if(n)s.enchant_capabilities.profiles.length=n;else delete s.enchant_capabilities;const y=setup(s);assert.equal(y.ui.getProfile(880),null);assert.equal(y.ui.selectMaterial(14),false);assert.ok(y.ui.getProfile(875));for(const [i,id]of [311,319,876,877,878,879].entries())assert.equal(!!y.ui.getProfile(id),n>=i+2)}
 const edits=[s=>s.enchant_capabilities.extra=0,s=>s.enchant_capabilities.profiles[7].material_item=881,s=>s.enchant_capabilities.profiles[7].material_item=true,s=>s.enchant_capabilities.profiles[7].option=true,s=>s.enchant_capabilities.profiles.reverse(),s=>s.enchant_capabilities.profiles.splice(2,1),s=>s.enchant_capabilities.profiles[7]=evasionProfile(),s=>s.enchant_capabilities.profiles.push(accuracyProfile()),s=>delete s.enchant_capabilities.profiles[4],...Object.keys(accuracyProfile()).map(k=>s=>delete s.enchant_capabilities.profiles[7][k]),...Object.entries({profile_id:'other',material_item:'880',quantity:true,option:16,option_level:2,random:true,target_items:[5910,201],extra:0}).map(([k,v])=>s=>s.enchant_capabilities.profiles[7][k]=v)];
 for(const edit of edits){const s=accuracyState();edit(s);const y=setup(s);assert.equal(y.ui.getProfile(880),null);assert.equal(y.ui.selectMaterial(14),false);assert.ok(y.ui.getProfile(875))}
});
test('880 normal DOM previews32/1, excludes old enhanced201 and cancels with zero POST',async()=>{
 const x=setup(accuracyState()),before=copy(x.ui.world);
 for(const target of [1,2]){x.node('material').value='14';assert.ok(x.node('material').onchange());x.node('target').value=String(target);assert.ok(x.node('target').onchange());assert.ok(x.node('select').onclick());assert.match(x.node('preview').textContent,/精炼的准确石/);assert.match(x.node('preview').textContent,/添加附加属性 32 \/ 等级 1/);assert.match(x.node('preview').textContent,/固定成功/);assert.match(x.node('preview').textContent,/10 件 → 9 件/);assert.doesNotMatch(x.node('preview').textContent,/随机|准确\+|攻击力|100%|C3|C4/);x.node('cancel').onclick();await x.node('confirm').onclick()}
 assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);assert.ok(x.ui.selectMaterial(14));for(const slot of [5,7,9,11,13])assert.equal(x.ui.selectTarget(slot),false);assert.deepEqual(x.node('target').children.map(n=>n.value),['','1','2']);
 assert.ok(x.select(4,5));assert.ok(x.ui.selectMaterial(14));assert.equal(x.ui.targetChoice,null);assert.ok(x.select(14,1));assert.ok(x.ui.selectMaterial(8));assert.equal(x.ui.preview,null);await x.ui.confirm();assert.equal(x.calls.length,0);assert.ok(x.ui.select());assert.match(x.node('preview').textContent,/附加属性 4 \/ 等级 1/);x.ui.cancel();
});
test('880 complete records, final source/capability/owner/stream/shared gates reject before POST',async()=>{
 const edits=[s=>s.world.inventory.pocket[14].count=0,s=>s.world.inventory.pocket[14].count=1000,s=>s.world.inventory.pocket[14].item=881,s=>s.world.inventory.pocket[1].item=170,s=>s.world.inventory.pocket[1].count=2];
 for(const slot of [14,1])edits.push(s=>s.world.inventory.pocket[slot].extra=0,s=>s.world.inventory.pocket[slot].count=true,s=>s.world.inventory.pocket[slot].count=1.5,s=>s.world.inventory.pocket[slot].slot=19,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[slot][k]=1),...Object.keys(item()).map(k=>s=>delete s.world.inventory.pocket[slot][k]));
 for(const edit of edits){const s=accuracyState();edit(s);const x=setup(s);assert.equal(x.select(14,1),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const edit of [x=>x.ui.capabilities.profiles.pop(),x=>x.ui.capabilities.profiles[7].option=4,x=>x.ui.capabilities.profiles[7].random=true,x=>x.ui.world.inventory.pocket[14].count--,x=>x.ui.world.inventory.pocket[1].duration++,x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.world.player.entity_id++,x=>x.shared='other operation']){const x=setup(accuracyState());assert.ok(x.select(14,1));edit(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('880 exact single request and three observations confirm only32/1; lateHTTP cannot lowerSSE',async()=>{
 for(const count of [1,999])for(const target of [1,2]){const s=accuracyState();s.world.inventory.pocket[14].count=count;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select(14,target));const done=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(r.path,'/api/inventory/enchant');assert.deepEqual(r.body,{epoch:3,request_id:'enchant-1',material_slot:14,expected_material:before.inventory.pocket[14],target_slot:target,expected_target:before.inventory.pocket[target]});
  const op=accuracyReceipt(r.body,'confirmed');assert.equal(op.expected_after.material?.count??0,count-1);
  for(const field of ['material','target','result']){const bad=copy(op);bad.observed[field]=field==='result'?null:false;x.event(bad);assert.equal(x.ui.operation,null)}
  for(const code of [2,3,4]){const bad=copy(op);bad.observed.result={result:code,target_slot:null};x.event(bad);assert.equal(x.ui.operation,null)}
  for(const edit of [o=>o.expected_after.target.option=1,o=>o.expected_after.target.option=2,o=>o.expected_after.target.option=4,o=>o.expected_after.target.option=8,o=>o.expected_after.target.option=16,o=>o.expected_after.target.option_level=2,o=>o.profile_id=evasionProfile().profile_id,o=>o.material.item=877,o=>o.observed.result.target_slot=3,o=>o.expected_after.target=null,o=>o.expected_after.material=o.material]){const bad=copy(op);edit(bad);x.event(bad);assert.equal(x.ui.operation,null)}
  const partial=accuracyReceipt(r.body);x.event(partial);partial.observed.material=true;x.event(partial);partial.observed.result={result:1,target_slot:target};x.event(partial);assert.equal(x.ui.busy,true);assert.deepEqual(x.ui.world,before);x.event(op);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.deepEqual(x.ui.world,before);x.event(accuracyReceipt(r.body));r.reject({serverRejected:true});await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.refreshes,0)
 }
});
test('880 clean refusal requires no asset observations and remains authoritative after late success',async()=>{
 for(const target of [1,2]){const x=setup(accuracyState()),before=copy(x.ui.world);assert.ok(x.select(14,target));const done=x.ui.confirm(),r=x.calls[0],op=accuracyReceipt(r.body,'rejected');for(const field of ['material','target']){const bad=copy(op);bad.observed[field]=true;x.event(bad);assert.equal(x.ui.operation,null)}x.event(op);assert.equal(x.ui.operation.status,'rejected');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器拒绝/);x.event(accuracyReceipt(r.body,'confirmed'));r.resolve(accuracyReceipt(r.body,'confirmed'));await done;assert.equal(x.ui.operation.status,'rejected');assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);assert.deepEqual(x.ui.world,before)}
});
test('880 old stream, epoch, event and actor HTTP cannot settle new ownership',async()=>{
 const x=setup(accuracyState());assert.ok(x.select(14,1));const done=x.ui.confirm(),r=x.calls[0],op=accuracyReceipt(r.body,'confirmed');x.event(op,{epoch:2,id:90});x.event(op,{id:90},0);x.event(op,{id:5});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 const fresh=accuracyState();fresh.last_event_id=100;fresh.world.player.entity_id=23;x.live.generation=2;x.ui.sync(fresh);x.event(op,{id:101},1);r.resolve(op);await done;assert.notEqual(x.ui.operation?.status,'confirmed');assert.equal(x.calls.length,1);
});
test('880 unknown, partial and contradictory fixed outcomes stay locked without replay or fullsnapshot ACK',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup(accuracyState());assert.ok(x.select(14,1));const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{const op=accuracyReceipt(r.body,kind);op.observed.material=true;if(kind==='conflict')op.observed.result={result:2,target_slot:null};x.event(op);r.resolve({})}await done;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  const s=accuracyState();s.last_event_id=20;s.world.inventory.pocket[14].count--;s.world.inventory.pocket[1].option=32;s.world.inventory.pocket[1].option_level=1;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.notEqual(x.ui.operation?.status,'confirmed');
  x.live.epoch=4;x.live.generation=2;const fresh=accuracyState();fresh.epoch=4;fresh.world.inventory_previous={original_epoch:3,prior_session:true,operation:accuracyReceipt(r.body,'unconfirmed')};x.ui.sync(fresh);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);x.event(accuracyReceipt(r.body,'confirmed'),{epoch:3,id:50},1);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1)
 }
});

// T1329 contract-shaped offline fixtures; not an actual server or model result.
const wisdomProfile=()=>({...profile(),profile_id:'refined-wisdom-stone-881-v1',material_item:881,option:64});
const wisdomState=()=>{const s=accuracyState();s.enchant_capabilities.profiles.push(wisdomProfile());s.world.inventory.pocket[16]=item(881,16,10);s.world.inventory.pocket[15]={...item(201,15),option:32,option_level:1};return s};
function wisdomReceipt(body,status='pending'){const op=receipt(body,status);op.profile_id=wisdomProfile().profile_id;op.expected_after.target.option=64;return op}
test('881 exact ninth capability preserves every earlier prefix and legacy875',()=>{
 const x=setup(wisdomState());for(const id of [875,311,319,876,877,878,879,880,881])assert.equal(x.ui.getProfile(id).material_item,id);
 const detached=x.ui.getProfile(881);detached.target_items.push(170);assert.deepEqual(copy(x.ui.getProfile(881)),wisdomProfile());
 for(const n of [0,1,2,3,4,5,6,7,8]){const s=wisdomState();if(n)s.enchant_capabilities.profiles.length=n;else delete s.enchant_capabilities;const y=setup(s);assert.equal(y.ui.getProfile(881),null);assert.equal(y.ui.selectMaterial(16),false);assert.ok(y.ui.getProfile(875));for(const [i,id]of [311,319,876,877,878,879,880].entries())assert.equal(!!y.ui.getProfile(id),n>=i+2)}
 const edits=[s=>s.enchant_capabilities.extra=0,s=>s.enchant_capabilities.profiles[8].material_item=882,s=>s.enchant_capabilities.profiles[8].material_item=true,s=>s.enchant_capabilities.profiles[8].option=true,s=>s.enchant_capabilities.profiles.reverse(),s=>s.enchant_capabilities.profiles.splice(2,1),s=>s.enchant_capabilities.profiles[8]=evasionProfile(),s=>s.enchant_capabilities.profiles.push(wisdomProfile()),s=>delete s.enchant_capabilities.profiles[4],...Object.keys(wisdomProfile()).map(k=>s=>delete s.enchant_capabilities.profiles[8][k]),...Object.entries({profile_id:'other',material_item:'881',quantity:true,option:32,option_level:2,random:true,target_items:[5910,201],extra:0}).map(([k,v])=>s=>s.enchant_capabilities.profiles[8][k]=v)];
 for(const edit of edits){const s=wisdomState();edit(s);const y=setup(s);assert.equal(y.ui.getProfile(881),null);assert.equal(y.ui.selectMaterial(16),false);assert.ok(y.ui.getProfile(875))}
});
test('881 normal DOM previews64/1, excludes old enhanced201 and cancels with zero POST',async()=>{
 const x=setup(wisdomState()),before=copy(x.ui.world);
 for(const target of [1,2]){x.node('material').value='16';assert.ok(x.node('material').onchange());x.node('target').value=String(target);assert.ok(x.node('target').onchange());assert.ok(x.node('select').onclick());assert.match(x.node('preview').textContent,/精炼的智慧石/);assert.match(x.node('preview').textContent,/添加附加属性 64 \/ 等级 1/);assert.match(x.node('preview').textContent,/固定成功/);assert.match(x.node('preview').textContent,/10 件 → 9 件/);assert.doesNotMatch(x.node('preview').textContent,/随机|智慧\+|幸运\+|攻击力|100%|C3|C4/);x.node('cancel').onclick();await x.node('confirm').onclick()}
 assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);assert.ok(x.ui.selectMaterial(16));for(const slot of [5,7,9,11,13,15])assert.equal(x.ui.selectTarget(slot),false);assert.deepEqual(x.node('target').children.map(n=>n.value),['','1','2']);
 assert.ok(x.select(4,5));assert.ok(x.ui.selectMaterial(16));assert.equal(x.ui.targetChoice,null);assert.ok(x.select(16,1));assert.ok(x.ui.selectMaterial(8));assert.equal(x.ui.preview,null);await x.ui.confirm();assert.equal(x.calls.length,0);assert.ok(x.ui.select());assert.match(x.node('preview').textContent,/附加属性 4 \/ 等级 1/);x.ui.cancel();
});
test('881 complete records, final source/capability/owner/stream/shared gates reject before POST',async()=>{
 const edits=[s=>s.world.inventory.pocket[16].count=0,s=>s.world.inventory.pocket[16].count=1000,s=>s.world.inventory.pocket[16].item=882,s=>s.world.inventory.pocket[1].item=170,s=>s.world.inventory.pocket[1].count=2];
 for(const slot of [16,1])edits.push(s=>s.world.inventory.pocket[slot].extra=0,s=>s.world.inventory.pocket[slot].count=true,s=>s.world.inventory.pocket[slot].count=1.5,s=>s.world.inventory.pocket[slot].slot=19,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[slot][k]=1),...Object.keys(item()).map(k=>s=>delete s.world.inventory.pocket[slot][k]));
 for(const edit of edits){const s=wisdomState();edit(s);const x=setup(s);assert.equal(x.select(16,1),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const edit of [x=>x.ui.capabilities.profiles.pop(),x=>x.ui.capabilities.profiles[8].option=4,x=>x.ui.capabilities.profiles[8].random=true,x=>x.ui.world.inventory.pocket[16].count--,x=>x.ui.world.inventory.pocket[1].duration++,x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.world.player.entity_id++,x=>x.shared='other operation']){const x=setup(wisdomState());assert.ok(x.select(16,1));edit(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('881 exact single request and three observations confirm only64/1; lateHTTP cannot lowerSSE',async()=>{
 for(const count of [1,999])for(const target of [1,2]){const s=wisdomState();s.world.inventory.pocket[16].count=count;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select(16,target));const done=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(r.path,'/api/inventory/enchant');assert.deepEqual(r.body,{epoch:3,request_id:'enchant-1',material_slot:16,expected_material:before.inventory.pocket[16],target_slot:target,expected_target:before.inventory.pocket[target]});
  const op=wisdomReceipt(r.body,'confirmed');assert.equal(op.expected_after.material?.count??0,count-1);
  for(const field of ['material','target','result']){const bad=copy(op);bad.observed[field]=field==='result'?null:false;x.event(bad);assert.equal(x.ui.operation,null)}
  for(const code of [2,3,4]){const bad=copy(op);bad.observed.result={result:code,target_slot:null};x.event(bad);assert.equal(x.ui.operation,null)}
  for(const edit of [o=>o.expected_after.target.option=1,o=>o.expected_after.target.option=2,o=>o.expected_after.target.option=4,o=>o.expected_after.target.option=8,o=>o.expected_after.target.option=16,o=>o.expected_after.target.option=32,o=>o.expected_after.target.option_level=2,o=>o.profile_id=evasionProfile().profile_id,o=>o.material.item=877,o=>o.observed.result.target_slot=3,o=>o.expected_after.target=null,o=>o.expected_after.material=o.material]){const bad=copy(op);edit(bad);x.event(bad);assert.equal(x.ui.operation,null)}
  const partial=wisdomReceipt(r.body);x.event(partial);partial.observed.material=true;x.event(partial);partial.observed.result={result:1,target_slot:target};x.event(partial);assert.equal(x.ui.busy,true);assert.deepEqual(x.ui.world,before);x.event(op);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.deepEqual(x.ui.world,before);x.event(wisdomReceipt(r.body));r.reject({serverRejected:true});await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.refreshes,0)
 }
});
test('881 clean refusal requires no asset observations and remains authoritative after late success',async()=>{
 for(const target of [1,2]){const x=setup(wisdomState()),before=copy(x.ui.world);assert.ok(x.select(16,target));const done=x.ui.confirm(),r=x.calls[0],op=wisdomReceipt(r.body,'rejected');for(const field of ['material','target']){const bad=copy(op);bad.observed[field]=true;x.event(bad);assert.equal(x.ui.operation,null)}x.event(op);assert.equal(x.ui.operation.status,'rejected');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器拒绝/);x.event(wisdomReceipt(r.body,'confirmed'));r.resolve(wisdomReceipt(r.body,'confirmed'));await done;assert.equal(x.ui.operation.status,'rejected');assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);assert.deepEqual(x.ui.world,before)}
});
test('881 old stream, epoch, event and actor HTTP cannot settle new ownership',async()=>{
 const x=setup(wisdomState());assert.ok(x.select(16,1));const done=x.ui.confirm(),r=x.calls[0],op=wisdomReceipt(r.body,'confirmed');x.event(op,{epoch:2,id:90});x.event(op,{id:90},0);x.event(op,{id:5});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 const fresh=wisdomState();fresh.last_event_id=100;fresh.world.player.entity_id=23;x.live.generation=2;x.ui.sync(fresh);x.event(op,{id:101},1);r.resolve(op);await done;assert.notEqual(x.ui.operation?.status,'confirmed');assert.equal(x.calls.length,1);
});
test('881 unknown, partial and contradictory fixed outcomes stay locked without replay or fullsnapshot ACK',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup(wisdomState());assert.ok(x.select(16,1));const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{const op=wisdomReceipt(r.body,kind);op.observed.material=true;if(kind==='conflict')op.observed.result={result:2,target_slot:null};x.event(op);r.resolve({})}await done;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  const s=wisdomState();s.last_event_id=20;s.world.inventory.pocket[16].count--;s.world.inventory.pocket[1].option=64;s.world.inventory.pocket[1].option_level=1;x.ui.sync(s);assert.equal(x.ui.busy,true);assert.notEqual(x.ui.operation?.status,'confirmed');
  x.live.epoch=4;x.live.generation=2;const fresh=wisdomState();fresh.epoch=4;fresh.world.inventory_previous={original_epoch:3,prior_session:true,operation:wisdomReceipt(r.body,'unconfirmed')};x.ui.sync(fresh);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);x.event(wisdomReceipt(r.body,'confirmed'),{epoch:3,id:50},1);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1)
 }
});

// Optional artifact generated by the actual Python EquipmentEnchant model; never a replacement model.
if(process.env.ENCHANT_MODEL_FIXTURE)test('actual Python model public receipts remain compatible and terminal-monotone',()=>{
 const fixture=JSON.parse(fs.readFileSync(process.env.ENCHANT_MODEL_FIXTURE,'utf8'));
 assert.ok(fixture.cases.length>0);let count=0;
 for(const row of fixture.cases){const s=attackState();s.enchant_capabilities=fixture.capabilities;const x=setup(s);assert.deepEqual(copy(x.ui.getProfile(876)),attackProfile());for(const op of row.operations){assert.equal(x.ui.applyOperation(op),true,row.name+': '+op.status);assert.deepEqual(copy(x.ui.operation),op);count++}
  const terminal=row.operations.at(-1);if(terminal.status!=='pending'){assert.equal(x.ui.applyOperation(row.operations[0]),false);assert.deepEqual(copy(x.ui.operation),terminal)}
 }
 console.log('actual model snapshots accepted: '+count);
});

(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(tests.length+' enchant UI tests passed')})().catch(error=>{console.error(error);process.exitCode=1});
