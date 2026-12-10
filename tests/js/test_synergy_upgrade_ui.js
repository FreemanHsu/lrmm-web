'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const capability=()=>({profile_id:'ordinary-synergy-upgrade-1018-v1',material_item:1018,target_items:[9004],quantity:1,min_level:1,max_level:24,random:true});
const material=(slot=14,count=94)=>({slot,item:1018,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const target=(slot=21,level=24)=>({slot,item:9004,count:1,option:8,option_level:10,duration:0,synergy:194,synergy_level:level});
const state=()=>({epoch:3,entry_generation:7,last_event_id:5,ready:true,phase:'online',synergy_upgrade_capability:capability(),world:{map:'057',player:{name:'test',type:0,entity_id:22,hp:40,max_hp:120,status:0},skills_snapshot_complete:true,pets_snapshot_complete:true,inventory:{pocket:{14:material(),21:target(),22:{...target(22),item:201,synergy_level:0}},equipment:{6:target(6)}},inventory_operation:null,inventory_previous:null}});
const body=()=>({epoch:3,request_id:'synergy-1',material_slot:14,expected_material:material(),target_slot:21,expected_target:target()});
function operation(b=body(),code=null,stage=0,status='pending'){
 const m=copy(b.expected_material),t=copy(b.expected_target),valid=code!==null&&!(code===2&&t.synergy_level===1);
 return {kind:'synergy_upgrade_item',request_id:b.request_id,profile_id:capability().profile_id,material_slot:m.slot,material:m,target_slot:t.slot,target:t,status,expected_after:{material:m.count===1?null:{...m,count:m.count-1},target:valid?{...t,synergy_level:t.synergy_level+(code===0?1:code===2?-1:0)}:null},observed:{material:stage>=1,target:stage>=2,result:code===null?null:{result:code,target_slot:t.slot}}};
}
class Element{constructor(){this.textContent='';this.disabled=false;this.value='';this.children=[]}set innerHTML(_){throw Error('Unsafe HTML')}replaceChildren(...children){this.children=children}}
function setup(s=state()){
 const nodes=new Map(['material','target','select','confirm','cancel','preview','status'].map(k=>['synergy-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{GAME_CATALOG:{items:{1018:{name:'升级药水 <img onerror=bad>'},9004:{name:'装备9004'}}}},document:{createElement:()=>new Element,getElementById:id=>{assert.ok(nodes.has(id),'semantic DOM '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'synergy-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/synergy-upgrade-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,post:(path,b)=>new Promise((resolve,reject)=>calls.push({path,body:copy(b),resolve,reject})),refresh:()=>{refreshes++;return Promise.resolve()}};
 const view={live,synergyGate:()=>shared},ui=new context.window.SynergyUpgradeUI(view);ui.sync(s);
 return {ui,live,view,calls,context,node:id=>nodes.get('synergy-'+id),select:(m=14,t=21)=>ui.selectMaterial(m)&&ui.selectTarget(t)&&ui.select(),event:(op,patch={},stream=live.generation)=>ui.event({type:'inventory_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},stream),get refreshes(){return refreshes},set shared(v){shared=v}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('normal seven DOM controls expose full records and risk; cancel sends zero POST',async()=>{
 assert.equal(typeof require('../../web/synergy-upgrade-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 x.node('material').value='14';assert.ok(x.node('material').onchange());x.node('target').value='21';assert.ok(x.node('target').onchange());assert.equal(x.node('confirm').disabled,true);assert.ok(x.node('select').onclick());
 for(const pattern of [/装备共鸣阶升级/,/94 → 93/,/可能升一级或降一级/,/不会自动再次/,/袋槽 14/,/物品 1018/,/袋槽 21/,/物品 9004/,/附加属性 8\/10/,/共鸣 194\/24/,/穿着的装备不会自动/])assert.match(x.node('preview').textContent,pattern);
 assert.doesNotMatch(x.node('preview').textContent,/C3|C4|85|成功率|28%|100%/);assert.match(x.node('material').children[1].textContent,/<img onerror=bad>/);assert.deepEqual(x.node('target').children.map(n=>n.value),['','21']);
 assert.ok(x.ui.busy);x.node('cancel').onclick();await x.node('confirm').onclick();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);assert.deepEqual(x.ui.world,before);
});
test('only exact top-level capability; detached output and no legacy fallback',async()=>{
 const edits=[s=>delete s.synergy_upgrade_capability,s=>{s.world.synergy_upgrade_capability=s.synergy_upgrade_capability;delete s.synergy_upgrade_capability},s=>s.synergy_upgrade_capability.extra=0,...Object.keys(capability()).map(k=>s=>delete s.synergy_upgrade_capability[k]),...Object.entries({profile_id:'other',material_item:'1018',target_items:[9004,201],quantity:true,min_level:0,max_level:25,random:false}).map(([k,v])=>s=>s.synergy_upgrade_capability[k]=v)];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup(),p=x.ui.getCapability();p.target_items.push(201);assert.deepEqual(copy(x.ui.getCapability()),capability());
});
test('complete source/target fields, byte bounds, bag-only and minimum/maximum levels',async()=>{
 const edits=[];for(const slot of [14,21]){edits.push(s=>s.world.inventory.pocket[slot].extra=0,s=>s.world.inventory.pocket[slot].slot=79,...Object.keys(material()).map(k=>s=>delete s.world.inventory.pocket[slot][k]),...Object.keys(material()).map(k=>s=>s.world.inventory.pocket[slot][k]=true),...Object.keys(material()).map(k=>s=>s.world.inventory.pocket[slot][k]='0'))}
 edits.push(s=>s.world.inventory.pocket[14].item=1027,s=>s.world.inventory.pocket[14].count=0,s=>s.world.inventory.pocket[14].count=1000,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[14][k]=1),s=>s.world.inventory.pocket[21].item=201,s=>s.world.inventory.pocket[21].count=2,s=>s.world.inventory.pocket[21].duration=1,s=>s.world.inventory.pocket[21].synergy_level=0,s=>s.world.inventory.pocket[21].synergy_level=25,...['option','option_level','synergy'].map(k=>s=>s.world.inventory.pocket[21][k]=256));
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const level of [1,24])for(const count of [1,999]){const s=state();s.world.inventory.pocket[14].count=count;s.world.inventory.pocket[21].synergy_level=level;for(const k of ['option','option_level','synergy'])s.world.inventory.pocket[21][k]=255;assert.ok(setup(s).select())}
 const x=setup();for(const v of ['014','-1','14.0','80',true,{},null])assert.equal(x.ui.selectMaterial(v),false);assert.equal(x.ui.selectTarget(6),false);assert.equal(x.ui.selectTarget(14),false);assert.equal(x.ui.selectMaterial(14,{...material(),count:1}),false);
});
test('owner, entry, snapshot, capability and external busy must be usable',async()=>{
 const edits=[s=>delete s.entry_generation,s=>s.entry_generation=0,s=>s.entry_generation=true,s=>s.ready=false,s=>s.phase='offline',s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>delete s.world.inventory.equipment,s=>s.world.player.hp=0,s=>s.world.player.hp=121,s=>s.world.player.status=false,s=>delete s.world.player.name,s=>s.world.player.type=true,s=>s.world.player.entity_id=1024];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const reason of ['other',null,false,undefined,0]){const x=setup();x.view.synergyGate=()=>reason;assert.equal(x.select(),false)}
 const x=setup();delete x.view.synergyGate;assert.equal(x.select(),false);
});
test('final identity/record/profile and synchronous shared-gate changes reject with zero POST',async()=>{
 const edits=[x=>x.ui.world.inventory.pocket[14].count--,x=>x.ui.world.inventory.pocket[21].option++,x=>x.ui.world.inventory.pocket[21].synergy++,x=>x.ui.world.player.name='other',x=>x.ui.world.player.type++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='111',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.entry++,x=>x.ui.capability.random=false,x=>x.shared='busy'];
 for(const edit of edits){const x=setup();assert.ok(x.select());edit(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();assert.ok(x.select());x.view.synergyGate=()=>x.ui.flight?'other action':'';await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/未发送/);
 const y=setup();assert.ok(y.select());y.context.crypto.randomUUID=()=>{y.ui.world.inventory.pocket[21].synergy_level--;return 'valid-new'};await y.ui.confirm();assert.equal(y.calls.length,0);
});
test('unique exact request; both outcomes require result then material then target and never mutate assets',async()=>{
 for(const code of [0,2])for(const count of [1,999]){
  const s=state();s.world.inventory.pocket[14].count=count;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select());const done=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(r.path,'/api/inventory/synergy-upgrade');assert.deepEqual(r.body,{epoch:3,request_id:'synergy-1',material_slot:14,expected_material:before.inventory.pocket[14],target_slot:21,expected_target:before.inventory.pocket[21]});
  for(const op of [operation(r.body),operation(r.body,code),operation(r.body,code,1)]){x.event(op);assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.status,'pending');assert.deepEqual(x.ui.world,before)}
  x.event(operation(r.body,code,2,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,code===0?/升级：24 → 25/:/降级：24 → 23/);assert.match(x.node('status').textContent,/消耗 1 件/);x.event(operation(r.body));r.resolve(operation(r.body));await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.refreshes,0);assert.deepEqual(x.ui.world,before);
 }
});
test('strict receipt shape rejects wrong kinds, source, target, stage order and optimistic confirmation',async()=>{
 const edits=[o=>o.kind='enchant_item',o=>o.profile_id='other',o=>o.request_id='bad id',o=>o.material_slot++,o=>o.material.count++,o=>o.target.option++,o=>o.target_slot=14,o=>o.expected_after.target.option++,o=>o.expected_after.target.synergy++,o=>o.expected_after.material=o.material,o=>o.observed.result.result=1,o=>o.observed.result.result=true,o=>o.observed.result.target_slot=null,o=>o.observed.result.target_slot=22,o=>o.observed.material=false,o=>o.observed.target=false,o=>o.observed.result=null,o=>o.status='success',o=>o.extra=0,o=>o.observed.extra=0,o=>o.expected_after.extra=0,o=>o.material.extra=0,o=>o.target.extra=0,o=>o.epoch=4];
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=operation(r.body,0,2,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 for(const bad of [operation(r.body,null,1),{...operation(r.body,0),observed:{material:false,target:true,result:{result:0,target_slot:21}}}]){x.event(bad);assert.equal(x.ui.operation,null)}
 x.event(operation(r.body,0,2,'confirmed'));r.resolve({});await done;
});
test('rejection 5/6 requires unchanged observations and terminal cannot become success',async()=>{
 for(const code of [5,6]){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];for(const stage of [1,2]){x.event(operation(r.body,code,stage,'rejected'));assert.equal(x.ui.operation,null)}x.event(operation(r.body,code,0,'rejected'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,new RegExp('提示 '+code));assert.match(x.node('status').textContent,/未改变/);x.event(operation(r.body,0,2,'confirmed'));r.resolve({});await done;assert.equal(x.ui.operation.status,'rejected')}
});
test('L1 forged downgrade and wrong-target result remain conflict diagnostics, never success',()=>{
 const s=state();s.world.inventory.pocket[21].synergy_level=1;const x=setup(s),b={...body(),expected_target:target(21,1)};
 const forged=operation(b,2,0,'conflict');assert.ok(x.ui.applyOperation(forged));assert.equal(x.ui.operation.expected_after.target,null);assert.ok(x.ui.busy);assert.doesNotMatch(x.node('status').textContent,/降级：/);assert.equal(x.ui.validOperation(operation(b,2,2,'confirmed')),false);
 const y=setup(),wrong=operation(body(),0,0,'conflict');wrong.observed.result.target_slot=22;wrong.expected_after.target=null;assert.ok(y.ui.applyOperation(wrong));assert.equal(y.ui.operation.expected_after.target,null);
});
test('non-atomic partial, lost result and conflict remain locked; later full inventory cannot ACK',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{x.event(operation(r.body,0,kind==='conflict'?1:0,kind));r.resolve({})}await done;assert.ok(x.ui.busy);assert.equal(x.refreshes,1);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  const s=state();s.last_event_id=30;s.world.inventory.pocket[14].count--;s.world.inventory.pocket[21].synergy_level++;x.ui.sync(s);assert.ok(x.ui.busy);assert.notEqual(x.ui.operation?.status,'confirmed');if(kind!=='transport'){x.event(operation(r.body,0,2,'confirmed'),{id:31});assert.equal(x.ui.operation.status,kind)}
 }
});
test('HTTP is not a receipt; late HTTP cannot replace SSE or an immutable diagnostic',async()=>{
 for(const mode of ['http','SSE','reject','conflict']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(mode==='SSE'||mode==='reject')x.event(operation(r.body,0,2,'confirmed'));if(mode==='conflict')x.event(operation(r.body,0,1,'conflict'));if(mode==='reject')r.reject({serverRejected:true});else r.resolve(operation(r.body,0,2,'confirmed'));await done;if(mode==='http'){assert.equal(x.ui.operation,null);assert.ok(x.ui.busy);assert.equal(x.refreshes,1)}else assert.equal(x.ui.operation.status,mode==='conflict'?'conflict':'confirmed')}
 const x=setup();x.select();const done=x.ui.confirm();x.calls[0].reject({serverRejected:true});await done;assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/网关未提交/);
});
test('same-ID altered intent and regressing observations cannot replace accepted prefix',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],prefix=operation(r.body,0,1);x.event(prefix);
 for(const edit of [o=>o.material.count++,o=>o.target.option++,o=>o.request_id='another',o=>o.observed.material=false,o=>{o.status='conflict';o.observed.result.result=2;o.expected_after.target.synergy_level=23},o=>{o.status='conflict';o.expected_after.target=null}]){const bad=copy(prefix);edit(bad);x.event(bad);assert.deepEqual(copy(x.ui.operation),prefix)}
 const conflict={...copy(prefix),status:'conflict'};x.event(conflict);x.event(operation(r.body,0,2,'confirmed'));r.resolve({});await done;assert.deepEqual(copy(x.ui.operation),conflict);
});
test('old event/stream/epoch/entry and old HTTP cannot affect fresh owner',async()=>{
 for(const edit of [s=>s.epoch++,s=>s.entry_generation++,s=>s.world.player.name='other',s=>s.world.player.type++,s=>s.world.player.entity_id++,s=>s.world.map='111']){
  const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];for(const patch of [{id:5},{epoch:2,id:90},{entry_generation:6,id:90}])x.event(operation(r.body,0,2,'confirmed'),patch);x.event(operation(r.body,0,2,'confirmed'),{id:90},0);assert.equal(x.ui.operation,null);
  const fresh=state();edit(fresh);x.live.epoch=fresh.epoch;x.live.generation++;x.ui.sync(fresh);x.event(operation(r.body,0,2,'confirmed'),{id:91},1);r.resolve(operation(r.body,0,2,'confirmed'));await done;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
 }
});
test('same-owner stream refresh retains unresolved flight; old HTTP rejection cannot unlock it',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.sync(state());r.reject({serverRejected:true});await done;assert.ok(x.ui.busy);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1);x.event(operation(r.body,2,2,'confirmed'));assert.equal(x.ui.busy,false);
});
test('read-only previous session never acknowledges new entry and old kinds remain isolated',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(operation(r.body,0,1,'unconfirmed'));r.resolve({});await done;
 const fresh=state();fresh.epoch=4;fresh.entry_generation=8;fresh.world.inventory_previous={original_epoch:3,prior_session:true,operation:operation(r.body,0,1,'unconfirmed')};x.live.epoch=4;x.live.generation=2;x.ui.sync(fresh);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);x.event(operation(r.body,0,2,'confirmed'),{id:50});assert.equal(x.ui.operation,null);
 const old=state();old.world.inventory_operation={...operation(body(),0,2,'confirmed'),kind:'enchant_item'};const y=setup(old);assert.equal(y.ui.operation,null);const prev=state();prev.epoch=4;prev.world.inventory_previous={original_epoch:3,prior_session:true,operation:{...operation(body(),0,1,'unconfirmed'),kind:'enchant_item'}};y.live.epoch=4;y.ui.sync(prev);assert.equal(y.ui.previous,null);
});
test('phase clearing and stale snapshots invalidate selections without releasing unknown writes',async()=>{
 const x=setup();x.select();x.ui.event({type:'phase',epoch:3,id:6,phase:'offline'});await x.ui.confirm();assert.equal(x.calls.length,0);const resumed=state();resumed.last_event_id=10;x.ui.sync(resumed);x.select();const done=x.ui.confirm(),r=x.calls[0];x.ui.event({type:'phase',epoch:3,id:11,phase:'reconnecting'});const note=x.node('status').textContent;r.reject(Error('late'));await done;assert.ok(x.ui.busy);assert.equal(x.node('status').textContent,note);
 const y=setup(),s=state();s.last_event_id=4;s.world.player.name='other';y.ui.sync(s);assert.equal(y.ui.world.player.name,'test');
});
const blessedCapability=()=>({profile_id:'blessed-synergy-upgrade-1027-v1',material_item:1027,target_items:[9003],quantity:1,min_level:1,max_level:24,random:false});
const blessedState=()=>{const s=state();s.synergy_upgrade_capabilities={profiles:[capability(),blessedCapability()]};s.world.inventory.pocket[13]={...material(13,87),item:1027};s.world.inventory.pocket[23]={...target(23),item:9003};s.world.inventory.equipment[2]={...target(2),item:9003};return s};
const blessedOperation=(b,code=null,stage=0,status='pending')=>{const o=operation(b,code,stage,status);o.profile_id=blessedCapability().profile_id;if(code===2)o.expected_after.target=null;return o};
test('new capability collection is exact, detached and authoritative; subsets and old fallback stay separate',async()=>{
 for(const profiles of [[capability(),blessedCapability()],[blessedCapability(),capability()],[blessedCapability()],[capability()]]){const s=blessedState();s.synergy_upgrade_capabilities={profiles};const x=setup(s);assert.equal(x.select(13,23),profiles.some(p=>p.material_item===1027));x.ui.cancel();assert.equal(x.select(14,21),profiles.some(p=>p.material_item===1018));const caps=x.ui.getCapabilities();caps[0].target_items.push(201);assert.equal(x.ui.getCapabilities()[0].target_items.length,1)}
 const invalid=[null,undefined,{},[],{profiles:[]},{profiles:[capability(),capability()]},{profiles:[blessedCapability(),blessedCapability()]},{profiles:[capability(),{...blessedCapability(),extra:1}]},{profiles:[{...blessedCapability(),random:true}]},{profiles:[{...blessedCapability(),material_item:'1027'}]},{profiles:[{...blessedCapability(),quantity:true}]},{profiles:[{...blessedCapability(),target_items:[9004]}]},{profiles:[{...blessedCapability(),target_items:[9003,9004]}]},{profiles:[capability()],extra:1}];
 for(const value of invalid){const s=blessedState();s.synergy_upgrade_capabilities=value;const x=setup(s);assert.equal(x.select(14,21),false);assert.equal(x.select(13,23),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const legacy=state();legacy.synergy_upgrade_capability=blessedCapability();assert.equal(setup(legacy).ui.getCapability(1027),null);assert.ok(setup().select());
});
test('material profile controls target list; changing it discards incompatible target and preview',async()=>{
 const x=setup(blessedState());assert.deepEqual(x.node('target').children.map(n=>n.value),['']);assert.ok(x.ui.selectMaterial(13));assert.deepEqual(x.node('target').children.map(n=>n.value),['','23']);assert.equal(x.ui.selectTarget(21),false);assert.ok(x.ui.selectTarget(23));assert.ok(x.ui.select());
 assert.match(x.node('preview').textContent,/原规则固定升一级/);assert.match(x.node('preview').textContent,/87 → 86/);assert.match(x.node('preview').textContent,/服务器完整确认/);assert.doesNotMatch(x.node('preview').textContent,/降级|降阶|降一级|随机|成功率/);
 assert.ok(x.ui.selectMaterial(14));assert.equal(x.ui.preview,null);assert.equal(x.ui.targetChoice,null);assert.deepEqual(x.node('target').children.map(n=>n.value),['','21']);assert.equal(x.ui.selectTarget(23),false);assert.ok(x.ui.selectTarget(21));assert.ok(x.ui.select());assert.match(x.node('preview').textContent,/可能升一级或降一级/);
 x.ui.selectMaterial(13);x.ui.selectTarget(23);x.ui.select();x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);
});
test('blessed fixed plus-one still requires all three observations and unchanged authoritative assets',async()=>{
 for(const [count,level]of [[1,1],[999,24]]){const s=blessedState();s.world.inventory.pocket[13].count=count;s.world.inventory.pocket[23].synergy_level=level;const x=setup(s),before=copy(x.ui.world);assert.ok(x.select(13,23));const done=x.ui.confirm(),r=x.calls[0];assert.deepEqual(Object.keys(r.body).sort(),['epoch','request_id','material_slot','expected_material','target_slot','expected_target'].sort());assert.equal(r.body.expected_material.item,1027);assert.equal(r.body.expected_target.item,9003);
  for(const op of [blessedOperation(r.body),blessedOperation(r.body,0),blessedOperation(r.body,0,1)]){x.event(op);assert.equal(x.ui.operation.status,'pending');assert.ok(x.ui.busy)}
  x.event(blessedOperation(r.body,0,2,'confirmed'));r.resolve(blessedOperation(r.body,0,2,'confirmed'));await done;assert.equal(x.calls.length,1);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,new RegExp('升级：'+level+' → '+(level+1)));assert.deepEqual(x.ui.world,before);
 }
});
test('blessed contradictory result2 is a locked null-target conflict, never confirmed downgrade',async()=>{
 const x=setup(blessedState());x.select(13,23);const done=x.ui.confirm(),r=x.calls[0];const o=blessedOperation(r.body,2,0,'conflict');assert.equal(x.ui.validOperation({...o,status:'confirmed'}),false);assert.equal(x.ui.validOperation({...o,expected_after:{...o.expected_after,target:{...o.target,synergy_level:23}}}),false);x.event(o);r.resolve(blessedOperation(r.body,0,2,'confirmed'));await done;assert.equal(x.ui.operation.status,'conflict');assert.equal(x.ui.operation.expected_after.target,null);assert.match(x.node('status').textContent,/差异|同步/);assert.doesNotMatch(x.node('status').textContent,/降级：|已确认消耗/);assert.ok(x.ui.busy);x.event(blessedOperation(r.body,0,2,'confirmed'));await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.operation.observed.result.result,2);
 for(const code of [5,6]){const y=setup(blessedState());y.select(13,23);const pending=y.ui.confirm(),request=y.calls[0];y.event(blessedOperation(request.body,code,0,'rejected'));request.resolve({});await pending;assert.equal(y.ui.busy,false);assert.match(y.node('status').textContent,/未改变/)}
});
test('revoked capability cancels previews but retains pending lock and cannot accept late terminal receipt',async()=>{
 const x=setup(blessedState());x.select(13,23);x.ui.capabilities={profiles:[capability()]};await x.ui.confirm();assert.equal(x.calls.length,0);
 for(const initialReceipt of [true,false]){const y=setup(blessedState());y.select(13,23);const done=y.ui.confirm(),r=y.calls[0];if(initialReceipt)y.event(blessedOperation(r.body));const fresh=blessedState();fresh.last_event_id=20;fresh.synergy_upgrade_capabilities={profiles:[capability()]};fresh.world.inventory_operation=blessedOperation(r.body);y.ui.sync(fresh);assert.ok(y.ui.busy);assert.equal(y.ui.operation.status,'pending');assert.equal(y.select(14,21),false);y.event(blessedOperation(r.body,0,2,'confirmed'),{id:21});r.reject({serverRejected:true});await done;assert.equal(y.ui.operation.status,'pending');assert.ok(y.ui.busy);assert.equal(y.calls.length,1);const restored=blessedState();restored.last_event_id=21;restored.world.inventory_operation=blessedOperation(r.body,0,2,'confirmed');y.ui.sync(restored);assert.equal(y.ui.operation.status,'pending');assert.ok(y.ui.busy);
  const conflict=blessedOperation(r.body,0,1,'unconfirmed');y.event(conflict,{id:22});assert.equal(y.ui.operation.status,'unconfirmed');const recovered=state();recovered.epoch=4;recovered.entry_generation=8;recovered.world.inventory_previous={original_epoch:3,prior_session:true,operation:conflict};y.live.epoch=4;y.live.generation++;y.ui.sync(recovered);assert.equal(y.ui.busy,false);assert.equal(y.ui.previous.operation.profile_id,blessedCapability().profile_id);assert.match(y.node('status').textContent,/不补记旧请求成功/);y.event(blessedOperation(r.body,0,2,'confirmed'),{id:30});assert.equal(y.ui.operation,null);
 }
});
test('blessed profile is rechecked after UUID and final synchronous shared gate',async()=>{
 for(const mode of ['uuid','gate']){const x=setup(blessedState());x.select(13,23);if(mode==='uuid')x.context.crypto.randomUUID=()=>{x.ui.capabilities={profiles:[capability()]};return 'blessed-one'};else x.view.synergyGate=()=>{if(x.ui.flight)x.ui.capabilities={profiles:[capability()]};return ''};await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false)}
 const x=setup(blessedState());x.select(13,23);const done=x.ui.confirm(),r=x.calls[0];const wrong=blessedOperation(r.body,0,2,'confirmed');wrong.profile_id=capability().profile_id;x.event(wrong);assert.equal(x.ui.operation,null);x.event(blessedOperation(r.body,0,2,'confirmed'));r.resolve({});await done;assert.equal(x.ui.operation.profile_id,blessedCapability().profile_id);
});
// Generated from T1245 real Python SynergyUpgrade public(); synthetic, never game observations.
test('actual model public snapshots are accepted with terminal monotonicity',()=>{
 const f=JSON.parse(fs.readFileSync(process.env.SYNERGY_MODEL_FIXTURE||__dirname+'/../fixtures/t1246-synergy-model-public.json','utf8'));assert.deepEqual(f.capability,capability());if(f.capabilities)assert.deepEqual(f.capabilities,{profiles:[capability(),blessedCapability()]});let snapshots=0;
 for(const [name,operations]of Object.entries(f.cases)){const row={name,operations};const s=state();if(f.capabilities)s.synergy_upgrade_capabilities=f.capabilities;const x=setup(s);for(const op of row.operations){assert.ok(x.ui.validOperation(op),row.name+': '+JSON.stringify(op));assert.ok(x.ui.applyOperation(op),row.name+': '+op.status);assert.deepEqual(copy(x.ui.operation),op);snapshots++}const last=row.operations.at(-1);if(last.status!=='pending'){assert.equal(x.ui.applyOperation(row.operations[0]),false);assert.deepEqual(copy(x.ui.operation),last)}if(['unconfirmed','conflict'].includes(last.status)){const recovered=state();recovered.epoch=4;recovered.entry_generation=8;recovered.world.inventory_previous={original_epoch:3,prior_session:true,operation:last};x.live.epoch=4;x.live.generation++;x.ui.sync(recovered);assert.deepEqual(copy(x.ui.previous.operation),last);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);assert.equal(x.ui.applyOperation(last),false)}}console.log('actual model snapshots accepted: '+snapshots);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('ok - '+name)}console.log(tests.length+' synergy UI tests passed')})().catch(e=>{console.error(e);process.exitCode=1});
