'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const profile=()=>({profile_id:'ordinary-return-scroll-8593-v1',item:8593,name:'回城卷轴（活动）',target:3,quantity:1,maximum_count:999,destination:'server_saved_return_zone',client_delay_ms:0,failure_may_consume:true});
const item=(count=99)=>({slot:7,item:8593,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const state=(count=99)=>({epoch:3,last_event_id:5,ready:true,phase:'online',latest:[{slot:0,cell:[20,183],target:[20,183],position_valid:true}],return_scroll_capabilities:{profiles:[profile()]},return_scroll_operation:null,world:{map:'003',entry_generation:4,player:{name:'owner',entity_id:22,cell:[20,183],target:[20,183],hp:40,max_hp:120,status:0,stats:[1,2,3,4,5,6,7,8,9,10,40,10,120,30]},combat:{target:null},skills_snapshot_complete:true,pets_snapshot_complete:true,inventory:{pocket:{7:item(count)},equipment:{}}}});
function receipt(body,status='pending',source85=false){
 const transition=['transitioning','confirmed'].includes(status),entry=status==='confirmed';
 return {kind:'use_return_scroll',request_id:body.request_id,epoch:body.epoch,source_slot:body.source_slot,item:copy(body.expected),profile_id:profile().profile_id,status,character:'owner',from:{map:'003',cell:[20,183]},expected_after:{source:body.expected.count===1?null:{...body.expected,count:body.expected.count-1}},observed:{source85,transition,entry_inventory:entry},to:entry?{epoch:4,map:'057',cell:[101,90]}:null,consumption_evidence:source85?(entry?'source85_and_entry_inventory':'source85'):(entry?'normal_entry_inventory':null)};
}
class Element{constructor(){this.textContent='';this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
function setup(s=state()){
 const nodes=new Map(['confirm','cancel','preview','status'].map(k=>['return-scroll-'+k,new Element])),calls=[];let id=5,uuid=0,shared='';
 const context=vm.createContext({window:{},crypto:{randomUUID:()=>'return-'+(++uuid)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/return-scroll-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}))};
 const view={live,$:id=>{assert.ok(nodes.has(id));return nodes.get(id)},returnScrollGate:()=>shared};
 const ui=new context.window.ReturnScrollUI(view);ui.sync(s);
 return {s,ui,live,view,calls,context,node:id=>nodes.get('return-scroll-'+id),select:()=>ui.selectSource(7,s.world.inventory.pocket[7]),event:(op,patch={},stream=live.generation)=>ui.event({type:'return_scroll_operation',epoch:live.epoch,id:++id,operation:op,...patch},stream),sync(next){live.epoch=next.epoch;ui.sync(next)},set shared(value){shared=value}};
}
function nextState(op){const s=state();s.epoch=4;s.last_event_id=30;s.world.map=op.to?.map||'057';s.world.player.cell=copy(op.to?.cell||[101,90]);s.world.player.target=copy(s.world.player.cell);s.return_scroll_operation=copy(op);if(op.expected_after.source)s.world.inventory.pocket[7]=copy(op.expected_after.source);else delete s.world.inventory.pocket[7];return s}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('motion does not clone scene assets, changed inventory still revokes a live preview',()=>{
 const s=state(),forbidden={toJSON(){throw Error('unrelated scene was read')}};
 s.world.map_collision=forbidden;s.world.entities=forbidden;s.world.combat.events=forbidden;
 const x=setup(s);x.select();assert(x.ui.preview);
 s.world.inventory.pocket[7].count--;
 assert.equal(x.ui.world.inventory.pocket[7].count,99);
 x.ui.event({epoch:3,id:6,type:'update',slot:0},1);
 assert.equal(x.ui.preview,null);assert(x.node('confirm').disabled);assert.equal(x.calls.length,0);
});
test('fresh count 1 and 99 preview/cancel are zero-write and source eligibility is read-only',async()=>{
 assert.equal(typeof require('../../web/return-scroll-ui.js'),'function');
 for(const count of [1,99]){const x=setup(state(count)),before=copy(x.s),serial=x.ui.serial;
  assert.equal(x.ui.canSelectSource(7),true);assert.equal(x.ui.preview,null);assert.equal(x.ui.serial,serial);
  assert.equal(x.select(),true);assert.match(x.node('preview').textContent,/消耗 1 张.*服务器保存的村庄.*失败也可能消耗.*不可撤销/);
  x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.deepEqual(x.s,before);assert.equal(x.ui.busy,false);
 }
});
test('one confirmation sends exactly eight-field fresh source, never alters assets or location',async()=>{
 for(const count of [1,99]){const x=setup(state(count)),before=copy(x.s);x.select();const done=x.ui.confirm();await x.ui.confirm();x.ui.cancel();const r=x.calls[0];assert.equal(x.calls.length,1);assert.equal(r.path,'/api/inventory/use-return-scroll');assert.deepEqual(r.body,{epoch:3,request_id:'return-1',source_slot:7,expected:item(count)});assert.deepEqual(x.s,before);r.resolve({});await done;assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/等待服务器结果/)}
});
test('strict source/capability/complete live owner gates fail closed',()=>{
 const edits=[s=>s.ready=false,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>delete s.world.inventory.equipment,s=>s.world.player.status=1,s=>s.world.player.hp=0,s=>s.world.player.stats[10]=41,s=>s.latest[0].target=[21,183],s=>s.latest[0].position_valid=false,s=>delete s.latest,s=>s.world.combat.target='4:1',s=>delete s.return_scroll_capabilities,s=>s.return_scroll_capabilities.profiles.push(profile()),...Object.keys(profile()).map(k=>s=>s.return_scroll_capabilities.profiles[0][k]='wrong'),...Object.keys(item()).map(k=>s=>s.world.inventory.pocket[7][k]=true),s=>s.world.inventory.pocket[7].count=0,s=>s.world.inventory.pocket[7].count=1000,s=>s.world.inventory.pocket[7].item=8115,s=>s.world.inventory.pocket[7].slot=6,s=>s.world.inventory.pocket[7].extra=0,s=>delete s.world.inventory.pocket[7].option,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[7][k]=1)];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.canSelectSource(7),false);assert.equal(x.select(),false);assert.equal(x.calls.length,0)}
 for(const reason of [undefined,null,true,'busy']){const x=setup();x.view.returnScrollGate=reason===undefined?undefined:()=>reason;assert.equal(x.select(),false)}
 for(const slot of [-1,80,true,'07',' 7','7.0'])assert.equal(setup().ui.canSelectSource(slot),false);
 const x=setup();assert.equal(x.ui.selectSource(7,{...item(),count:98}),false);
});
test('source, position, map, entry, owner, generation and capability changes cancel previews',async()=>{
 for(const change of [x=>x.s.world.inventory.pocket[7].count--,x=>x.live.motion=new Map([[0,{cell:[21,183],target:[21,183]}]]),x=>x.s.world.map='057',x=>x.s.world.entry_generation++,x=>x.s.world.player.name='other',x=>x.s.world.player.entity_id++,x=>x.live.generation++,x=>x.ui.capabilities.profiles[0].target=2]){const x=setup();x.select();change(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null)}
});
test('normal B0/new entry confirms across epoch even when source85 was never seen',async()=>{
 for(const source85 of [false,true]){const x=setup(),before=copy(x.s);x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'pending',source85));assert.equal(x.ui.busy,true);x.live.ready=false;x.event(receipt(r.body,'transitioning',source85));assert.match(x.node('status').textContent,/正在交接地图/);x.ui.clear();x.live.generation=2;x.live.ready=true;const op=receipt(r.body,'confirmed',source85),s=nextState(op),frozen=copy(s);x.sync(s);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/新入图与消耗后态已确认/);assert.match(x.node('status').textContent,source85?/已观测到卷轴减少/:/未见旧连接.*正常新入图已确认/);assert.deepEqual(s,frozen);assert.deepEqual(x.s,before);r.reject({serverRejected:true});await done;await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.operation.status,'confirmed')}
});
test('single consumption and single handoff remain pending; actual source/position cannot fill receipt',async()=>{
 for(const kind of ['source','transition']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,kind==='transition'?'transitioning':'pending',kind==='source');x.event(op);assert.equal(x.ui.operation.status,op.status);assert.doesNotMatch(x.node('status').textContent,/后态已确认/);if(kind==='source')assert.match(x.node('status').textContent,/已观测到卷轴减少/);const s=state();s.last_event_id=20;s.world.inventory.pocket[7].count--;s.return_scroll_operation=op;x.ui.sync(s);assert.equal(x.ui.busy,true);r.resolve(receipt(r.body,'confirmed'));await done;assert.equal(x.ui.operation.status,op.status);assert.equal(x.calls.length,1)}
});
test('strict receipts reject wrong fields, semantics and incomplete confirmation',async()=>{
 const edits=[o=>o.kind='hero_revive',o=>o.request_id='wrong',o=>o.request_id='bad id',o=>o.epoch=2,o=>o.source_slot=6,o=>o.item.option=1,o=>o.item.count=98,o=>o.profile_id='wrong',o=>o.character='other',o=>o.from.cell=[1,1],o=>o.expected_after.source.count=95,o=>o.observed.source85=1,o=>o.observed.transition=false,o=>o.observed.entry_inventory=false,o=>o.to=null,o=>o.to.epoch=3,o=>o.to.cell=[256,0],o=>o.to.map='',o=>o.consumption_evidence='source85',o=>o.prior_session='yes',o=>o.extra=1];
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];const s=nextState(receipt(r.body,'transitioning'));x.sync(s);
 for(const edit of edits){const bad=receipt(r.body,'confirmed');edit(bad);x.event(bad,{id:40+edits.indexOf(edit)});assert.equal(x.ui.operation.status,'transitioning')}
 x.event(receipt(r.body,'confirmed'),{id:80});assert.equal(x.ui.operation.status,'confirmed');r.resolve({});await done;
});
test('history from new login is read-only and later current assets never acknowledge it',async()=>{
 for(const status of ['unconfirmed','conflict','confirmed']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,status);op.prior_session=true;const s=nextState(op);x.ui.clear();x.live.generation++;x.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/历史记录.*不补记旧请求成功/);x.event(receipt(r.body,'confirmed'),{id:40});assert.equal(x.ui.operation,null);r.resolve({});await done;assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1)}
});
test('late HTTP and regressing SSE never reverse terminal outcomes',async()=>{
 for(const status of ['confirmed','unconfirmed','conflict']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,status);if(status==='confirmed')x.sync(nextState(op));else x.event(op);r.reject({serverRejected:true});await done;x.event(receipt(r.body),{id:60});assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');await x.ui.confirm();assert.equal(x.calls.length,1)}
});
test('HTTP alone and transport failure remain uncertain, explicit unsent rejection releases',async()=>{
 for(const mode of ['http','transport','rejected']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(mode==='http')r.resolve(receipt(r.body,'confirmed'));else r.reject(mode==='rejected'?{serverRejected:true}:Error('lost'));await done;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,mode!=='rejected');if(mode==='rejected')assert.match(x.node('status').textContent,/网关未提交/);else assert.match(x.node('status').textContent,/同步当前连接/);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1)}
});
test('clear/new stream invalidates old HTTP, snapshot rehydrates receipt without a second write',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.ui.clear();x.live.generation=2;const s=state();s.return_scroll_operation=receipt(r.body);s.last_event_id=20;x.sync(s);r.reject({serverRejected:true});await done;assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);
});
test('event epoch/stream/id filters and older same-stream snapshots cannot replace state',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body);
 for(const [patch,stream] of [[{id:5},1],[{id:true},1],[{epoch:2},1],[{stream:0},1],[{},0]]){x.event(op,patch,stream);assert.equal(x.ui.operation,null)}
 x.event(op,{id:20});const s=state();s.last_event_id=19;s.world.player.name='other';x.ui.sync(s);assert.equal(x.ui.character,'owner');assert.equal(x.ui.operation.status,'pending');r.resolve({});await done;
});
test('different character clears all former feedback and ignores old asynchronous results',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));const s=state();s.last_event_id=20;s.world.player.name='other';x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);x.event(receipt(r.body),{id:30});r.reject({serverRejected:true});await done;assert.equal(x.ui.operation,null);assert.doesNotMatch(x.node('status').textContent,/回城请求已提交|网关未提交/);
});
test('snapshots clone capability and receipt, read source changes only for a fresh action',()=>{
 const x=setup();x.s.return_scroll_capabilities.profiles[0].quantity=5;assert.equal(x.ui.canSelectSource(7),true);assert.equal(x.ui.world.inventory.pocket[7].count,99);x.s.world.inventory.pocket[7].count=0;assert.equal(x.ui.canSelectSource(7),false);assert.equal(x.ui.world.inventory.pocket[7].count,99);
 const body={epoch:3,request_id:'saved',source_slot:7,expected:item()},op=receipt(body),s=state();s.return_scroll_operation=op;const y=setup(s);op.item.count=4;op.observed.source85=true;assert.equal(y.ui.operation.item.count,99);assert.equal(y.ui.operation.observed.source85,false);
});
test('same-map handoff still needs the new entry and terminal receipt',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');op.to.map='003';op.to.cell=[20,183];x.sync(nextState(op));assert.equal(x.ui.operation.status,'confirmed');r.resolve({});await done;
});
test('scroll preview needs the same stationary evidence until explicit use',async()=>{
 const cases=[
  x=>x.live.movementUncertain={epoch:3},x=>x.live.movingPost={},
  x=>x.live.pending=new Set([2]),x=>delete x.m.position_valid,
  x=>x.m.position_valid=1,x=>x.m.position_requires_resync=true,x=>x.m.position_requires_resync=0,
  x=>x.m.motion_revision++,x=>x.m.motion_revision=null,
  x=>x.live.motion.set(0,{...x.m})];
 for(const change of cases){
  const x=setup();x.m={...x.s.latest[0],motion_revision:2};
  x.live.motion=new Map([[0,x.m]]);
  assert(x.select());change(x);
  assert.equal(await x.ui.confirm(),false);
  assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null);assert(x.node('confirm').disabled);
  assert(!x.ui.busy);assert.equal(x.s.world.inventory.pocket[7].count,99);
 }
});
test('loss requires login and a fresh choice, and never resolves a pending scroll',async()=>{
 const x=setup();assert(x.select());
 x.live.movementUncertain={epoch:3};x.ui.paint();
 assert.match(x.node('status').textContent,/重新登录/);
 assert.doesNotMatch(x.node('status').textContent,/重新入图/);
 assert(!x.select());x.live.movementUncertain=null;x.ui.paint();
 assert(x.node('confirm').disabled);assert(x.select());
 const done=x.ui.confirm(),r=x.calls[0];
 x.live.movementUncertain={epoch:3};x.ui.paint();
 assert(x.ui.busy);assert.match(x.node('status').textContent,/回城结果/);
 r.reject(Error('lost'));await done;await x.ui.confirm();
 assert.equal(x.calls.length,1);assert(x.ui.busy);
});
test('fresh stationary motion after walking replaces the entry cell when matching receipt',async()=>{
 const x=setup();x.live.motion=new Map([[0,{slot:0,cell:[80,90],target:[80,90],position_valid:true}]]);
 assert.equal(x.ui.canSelectSource(7),true);x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body);op.from.cell=[80,90];x.event(op);assert.equal(x.ui.operation.status,'pending');assert.deepEqual(copy(x.ui.operation.from.cell),[80,90]);assert.deepEqual(x.s.world.player.cell,[20,183]);r.resolve({});await done;
 const y=setup();y.live.motion=new Map([[0,{slot:0,cell:[80,90],target:[81,90],position_valid:true}]]);assert.equal(y.select(),false);y.live.motion.set(0,{slot:0,cell:[80,90],target:[80,90],position_valid:false});assert.equal(y.select(),false);
});
test('unknown receipt remains locked across missing-world handoff, but new character discards it',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));x.sync({epoch:4,last_event_id:20,ready:false,phase:'transitioning',world:null,return_scroll_operation:null});assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.status,'pending');r.reject({serverRejected:true});await done;assert.equal(x.ui.busy,true);const s=state();s.epoch=4;s.last_event_id=30;s.world.player.name='other';x.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);
});
test('receipt evidence cannot regress and completed request id cannot be sent again',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'pending',true));x.event(receipt(r.body));assert.equal(x.ui.operation.observed.source85,true);const op=receipt(r.body,'confirmed',true);x.sync(nextState(op));x.event(receipt(r.body,'confirmed',false),{id:40});assert.equal(x.ui.operation.observed.source85,true);r.resolve({});await done;x.context.crypto.randomUUID=()=>r.body.request_id;assert.equal(x.ui.selectSource(7),true);assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,1);
});
test('LiveConnection phase without state follows its new epoch before the cross-entry receipt',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));
 // The real LiveConnection mutates these fields before calling onEvent.
 x.live.epoch=4;x.live.ready=false;x.live.motion=new Map();
 x.ui.event({type:'phase',phase:'transitioning',epoch:4,id:20});
 assert.equal(x.ui.epoch,4);assert.equal(x.ui.world,null);assert.equal(x.ui.preview,null);assert.equal(x.ui.character,'owner');assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'transitioning'),{id:21});assert.equal(x.ui.operation.status,'transitioning');assert.match(x.node('status').textContent,/正在交接地图/);
 const op=receipt(r.body,'confirmed');x.event(op,{id:22});assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.world,null);assert.equal(x.node('confirm').disabled,true);
 x.live.ready=true;x.sync(nextState(op));r.resolve({status:'pending'});await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
});
test('local phase without id clears preview and invalidates HTTP without acknowledging pending use',async()=>{
 const preview=setup();preview.select();preview.ui.event({type:'phase',phase:'failed'});assert.equal(preview.ui.preview,null);assert.equal(preview.ui.world,null);assert.equal(preview.ui.operation,null);assert.equal(preview.calls.length,0);
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));x.live.generation=2;x.ui.event({type:'phase',phase:'reconnecting'});assert.equal(x.ui.stream,2);assert.equal(x.ui.world,null);assert.equal(x.ui.character,'owner');assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);
 r.reject({serverRejected:true});await done;assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.status,'pending');assert.equal(x.calls.length,1);
});
test('phase handling still rejects wrong epoch, old id, malformed id and obsolete streams',()=>{
 for(const [patch,stream] of [[{epoch:2,id:20},1],[{epoch:3,id:5},1],[{epoch:3,id:true},1],[{epoch:3,id:null},1],[{epoch:3,id:20,stream:0},1],[{epoch:3,id:20},0],[{stream:0},1],[{},0]]){
  const x=setup();x.select();x.ui.event({type:'phase',phase:'transitioning',...patch},stream);assert.ok(x.ui.preview);assert.ok(x.ui.world);assert.equal(x.ui.epoch,3);
 }
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(tests.length+' return scroll UI tests passed')})().catch(error=>{console.error(error);process.exitCode=1});
