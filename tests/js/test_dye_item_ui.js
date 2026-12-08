'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const rows={806:[8569,'靛蓝色'],807:[23017,'棕色'],808:[22176,'橄榄绿']};
const profiles=()=>Object.entries(rows).map(([item,[color,name]])=>({profile_id:'ordinary-dye-'+item+'-v1',item:Number(item),name:name+'染色药 <img onerror=bad>',target:3,quantity:1,color}));
const item=(id=806,slot=0)=>({slot,item:id,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const state=()=>({epoch:3,last_event_id:5,ready:true,dye_item_capabilities:{profiles:profiles()},world:{map:'057',player:{entity_id:22,color:65535,hp:40,max_hp:120,status:0,stats:[1,2,3,4,5,6,7,8,9,10,40,10,120,30]},skills_snapshot_complete:true,pets_snapshot_complete:true,inventory:{pocket:{0:item(),1:item(807,1),2:item(808,2)},equipment:{}},inventory_operation:null,inventory_previous:null}});
function receipt(body,status='pending'){
 return {kind:'use_dye',request_id:body.request_id,source_slot:body.source_slot,item:copy(body.expected),profile_id:'ordinary-dye-'+body.expected.item+'-v1',status,state_before:{color:body.expected_color},expected_after:{color:rows[body.expected.item][0]},observed:{source:status==='confirmed',color:status==='confirmed'?rows[body.expected.item][0]:null}};
}
class Element{constructor(){this.textContent='';this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
function setup(s=state()){
 const nodes=new Map(['confirm','cancel','preview','status'].map(k=>['dye-item-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic DOM '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'dye-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/dye-item-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject})),refresh:()=>{refreshes++;return Promise.resolve()}};
 const view={live,dyeItemGate:()=>shared},ui=new context.window.DyeItemUI(view);ui.sync(s);
 return {ui,live,view,calls,context,node:id=>nodes.get('dye-item-'+id),select:(slot=0)=>ui.selectSource(slot,ui.world.inventory.pocket[slot]),event:(op,patch={},stream=live.generation)=>ui.event({type:'inventory_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},stream),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('three fixed colors preview normal names safely, cancel sends nothing and preserves world',async()=>{
 assert.equal(typeof require('../../web/dye-item-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 for(const slot of [0,1,2]){assert.equal(x.select(slot),true);assert.match(x.node('preview').textContent,new RegExp('固定'+rows[806+slot][1]));assert.match(x.node('preview').textContent,/<img onerror=bad>/);assert.match(x.node('preview').textContent,/消耗 1 件/);assert.equal(x.ui.busy,true);x.node('cancel').onclick();assert.equal(x.ui.busy,false);await x.node('confirm').onclick()}
 assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);assert.doesNotMatch(x.node('status').textContent,/epoch|协议|资源/);
});
test('single confirmation sends exact body; no optimistic appearance or quantity change',async()=>{
 for(const slot of [0,1,2]){
  const x=setup(),before=copy(x.ui.world);x.select(slot);const done=x.node('confirm').onclick(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert.equal(x.calls.length,1);
  assert.equal(r.path,'/api/inventory/use-dye');assert.deepEqual(r.body,{epoch:3,request_id:'dye-1',source_slot:slot,expected:before.inventory.pocket[slot],expected_color:65535});assert.deepEqual(x.ui.world,before);
  x.event(receipt(r.body));r.resolve({status:'pending'});await done;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/确认染色并消耗 1 件/);
 }
});
test('same color still explicitly consumes one and same-value receipt confirms',async()=>{
 for(const slot of [0,1,2]){const s=state();s.world.player.color=rows[806+slot][0];const x=setup(s);x.select(slot);assert.match(x.node('preview').textContent,/相同发色，仍会消耗 1 件/);const done=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected_color,s.world.player.color);x.event(receipt(r.body,'confirmed'));r.resolve({});await done;assert.equal(x.ui.busy,false)}
});
test('complete source and authoritative top-level profile required; no maxCnt inference',async()=>{
 const edits=[s=>s.world.inventory.pocket[0].count=2,s=>s.world.inventory.pocket[0].count=0,s=>s.world.inventory.pocket[0].slot=1,s=>s.world.inventory.pocket[0].extra=0,s=>delete s.world.inventory.pocket[0].duration,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[0][k]=1),s=>s.world.inventory.pocket[0].item=809,s=>s.world.inventory.pocket[0].item='806',s=>delete s.dye_item_capabilities,s=>{s.world.dye_item_capabilities=s.dye_item_capabilities;delete s.dye_item_capabilities},s=>s.dye_item_capabilities.profiles.push(copy(s.dye_item_capabilities.profiles[0])),...['profile_id','target','quantity','color','item'].map(k=>s=>s.dye_item_capabilities.profiles[0][k]='wrong')];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();assert.equal(x.ui.selectSource(0,{...item(),count:2}),false);for(const v of ['00','-1','1.0','80',true,{},null])assert.equal(x.ui.selectSource(v),false);const pr=x.ui.getProfile(806);pr.color=0;assert.equal(x.ui.getProfile(806).color,8569);
});
test('shared gate blocks select/confirm, own preview does not block itself',async()=>{
 const x=setup();x.shared='请等待其他操作。';assert.equal(x.select(),false);x.shared='';assert.equal(x.select(),true);assert.equal(x.node('confirm').disabled,false);x.shared='请等待其他操作。';await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true);x.shared='';const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));r.resolve({});await done;
 const y=setup();delete y.view.dyeItemGate;assert.equal(y.select(),false);
});
test('death, incomplete owner/color/state and missing readiness fail closed',async()=>{
 const edits=[s=>s.ready=false,s=>s.world.player.hp=0,s=>s.world.player.status=1,s=>s.world.player.status=false,s=>s.world.player.color=-1,s=>s.world.player.color=65536,s=>s.world.player.color=true,s=>delete s.world.player.color,s=>s.world.player.stats.pop(),s=>s.world.player.hp++,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>delete s.world.inventory.equipment];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const s=state();delete s.world.player.status;assert.equal(setup(s).select(),true);
});
test('color/source/profile/context changes invalidate preview before any POST',async()=>{
 const edits=[x=>x.ui.world.player.color++,x=>x.ui.world.inventory.pocket[0].item=807,x=>x.ui.world.inventory.pocket[0].count=2,x=>delete x.ui.world.inventory.pocket[0],x=>x.ui.world.player.status=1,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.sync(state()),x=>x.ui.capabilities.profiles[0].color=1];
 for(const edit of edits){const x=setup();x.select();edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
});
test('color and source halves in either order need matching double-evidence receipt',async()=>{
 for(const first of ['source','color']){
  const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],partial=receipt(r.body);partial.observed[first]=first==='source'?true:8569;x.event(partial);assert.equal(x.ui.busy,true);
  x.ui.world.player.color=8569;delete x.ui.world.inventory.pocket[0];x.ui.event({type:'character_color',epoch:3,id:7,channel:0,color:8569});assert.equal(x.ui.operation.status,'pending');
  const bad=receipt(r.body,'confirmed');bad.observed[first==='source'?'color':'source']=first==='source'?null:false;x.event(bad,{id:8});assert.equal(x.ui.operation.status,'pending');x.event(receipt(r.body,'confirmed'),{id:9});r.resolve({});await done;assert.equal(x.ui.busy,false);
 }
});
test('malformed, wrong intent, wrong before/after and single-evidence receipts cannot confirm',async()=>{
 const edits=[o=>o.kind='use_stat',o=>o.request_id='other',o=>o.request_id='bad id',o=>o.epoch=4,o=>o.source_slot++,o=>o.item.count++,o=>o.item.extra=0,o=>o.profile_id='other',o=>o.state_before.color--,o=>o.expected_after.color--,o=>o.observed.source=false,o=>o.observed.color=null,o=>o.observed.color=123,o=>o.observed.color=true,o=>o.observed.extra=0,o=>o.extra=1,o=>o.status='rejected',o=>o.prior_session=true];
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}x.event(receipt(r.body,'confirmed'));r.resolve({});await done;assert.equal(x.ui.busy,false);
});
test('HTTP success cannot acknowledge; SSE terminal wins over late HTTP or rejected response',async()=>{
 for(const first of ['http','sse','reject']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(first!=='http')x.event(receipt(r.body,'confirmed'));if(first==='reject')r.reject({serverRejected:true});else r.resolve(receipt(r.body,'confirmed'));await done;
  if(first==='http'){assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.event(receipt(r.body,'confirmed'))}else assert.equal(x.refreshes,0);x.event(receipt(r.body));assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false)}
});
test('transport unknown and terminal conflicts refresh once and never resend or upgrade',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{const op=receipt(r.body,kind);if(kind==='conflict')op.observed.color=123;x.event(op);r.resolve({status:kind})}await done;assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  if(kind!=='transport'){x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation.status,kind)}await x.ui.refreshOnce(x.ui.flight);assert.equal(x.refreshes,1)}
});
test('explicit pre-submit rejection releases and retires ID, partial authoritative receipt does not',async()=>{
 for(const partial of [false,true]){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(partial){const op=receipt(r.body);op.observed.color=8569;x.event(op)}r.reject({serverRejected:true});await done;assert.equal(x.ui.busy,partial);assert.equal(x.refreshes,partial?1:0);if(!partial){x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/网关未提交/)}}
});
test('stale IDs/epoch/stream and same-stream older snapshots are ignored',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');for(const [patch,stream] of [[{id:5},1],[{id:-1},1],[{id:'6'},1],[{epoch:2},1],[{stream:0},1],[{},0],[{epoch:undefined},1]]){x.event(op,patch,stream);assert.equal(x.ui.operation,null)}x.event(op,{id:20});x.ui.sync({...state(),last_event_id:19});assert.equal(x.ui.operation.status,'confirmed');r.resolve({});await done;
});
test('same-session refresh keeps ownership but isolates old HTTP and stream',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));x.ui.clear();x.live.generation=2;const s=state();s.last_event_id=10;s.world.inventory_operation=receipt(r.body);x.ui.sync(s,2);r.reject({serverRejected:true});await done;assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'),{id:11},1);assert.equal(x.ui.operation.status,'pending');x.event(receipt(r.body,'confirmed'),{id:12},2);assert.equal(x.ui.busy,false);
});
test('refresh/new full source and color facts without receipt do not fill missing confirmation',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await done;x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);const s=state();s.last_event_id=11;s.world.player.color=8569;delete s.world.inventory.pocket[0];x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('relogin history stays read-only and cannot fill old ACK even without historical record',async()=>{
 for(const history of [true,false]){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.ui.clear();x.live.epoch=4;x.live.generation=2;const s=state();s.epoch=4;if(history)s.world.inventory_previous={original_epoch:3,prior_session:true,operation:receipt(r.body,'unconfirmed')};x.ui.sync(s,2);assert.equal(x.ui.busy,false);if(history)assert.match(x.node('status').textContent,/不补记旧请求成功/);r.resolve(receipt(r.body,'confirmed'));await done;x.event(receipt(r.body,'confirmed'),{id:9},2);assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);assert.equal(x.select(),true)}
});
test('snapshot receipts restore current result/lock without POST; invalid history ignored',()=>{
 for(const status of ['pending','confirmed','unconfirmed','conflict']){const s=state(),body={request_id:'saved',source_slot:0,expected:item(),expected_color:65535};s.world.inventory_operation=receipt(body,status);const x=setup(s);assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.calls.length,0)}
 const s=state();s.world.inventory_previous={original_epoch:3,prior_session:true,operation:receipt({request_id:'old',source_slot:0,expected:item(),expected_color:65535},'unconfirmed')};assert.equal(setup(s).ui.previous,null);
});
test('duplicate request IDs and regressing evidence cannot replay or weaken receipt',async()=>{
 for(const field of ['source','color']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body);op.observed[field]=field==='source'?true:8569;x.event(op);x.event(receipt(r.body));assert.equal(x.ui.operation.observed[field],op.observed[field]);x.event(receipt(r.body,'confirmed'));r.resolve({});await done;x.context.crypto.randomUUID=()=>r.body.request_id;x.select();assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,1)}
});
test('later conflicting color retains actual value while pending cannot fabricate a color mismatch',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],partial=receipt(r.body);partial.observed.color=8569;x.event(partial);const bad=receipt(r.body);bad.observed.color=123;x.event(bad);assert.equal(x.ui.operation.observed.color,8569);bad.status='conflict';x.event(bad);assert.equal(x.ui.operation.status,'conflict');assert.equal(x.ui.operation.observed.color,123);r.resolve({});await done;assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);
});
test('new owner/map retires old request and late response cannot affect replacement',async()=>{
 for(const key of ['owner','map']){const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],s=state();s.last_event_id=10;if(key==='owner')s.world.player.entity_id=23;else s.world.map='058';x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:11});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.resolve({});await done;assert.equal(x.refreshes,0);assert.equal(x.select(),true)}
});
test('refresh failure remains locked and phase clears preview without dropping submitted intent',async()=>{
 const x=setup();x.live.refresh=()=>Promise.reject(Error('offline'));x.select();const done=x.ui.confirm();x.calls[0].reject(Error('lost'));await done;assert.match(x.node('status').textContent,/同步未完成/);x.ui.event({type:'phase',epoch:3,id:7,phase:'offline'});assert.equal(x.ui.busy,true);await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.node('confirm').disabled,true);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(tests.length+' dye UI tests passed')})().catch(error=>{console.error(error);process.exitCode=1});
