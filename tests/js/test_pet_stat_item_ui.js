'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const PROFILE='ordinary-own-active-pet-stat-zero-delay-v1';
const rows={3704:[10,65535],3705:[11,65535],8101:[10,350],8127:[10,600],8143:[10,1000],8144:[11,1000],8205:[10,600],8344:[10,50000],8345:[11,50000],9391:[10,5000]};
const profiles=()=>Object.entries(rows).map(([item,[index,amount]])=>({profile_id:PROFILE,item:Number(item),name:'药品 <'+item+'>',target:'own_active_pet',quantity:1,stat_index:index,stat:index===10?'hp':'mp',maximum_stat:index===10?'max_hp':'max_mp',amount}));
const stats=(hp=40,mp=10,maxHP=120,maxMP=30)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,maxHP,maxMP];
const item=(id=3704,slot=0,count=3)=>({slot,item:id,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const pet=slot=>({storage:0,slot,generation:slot+7,resource:208+slot,name:'宠 <img onerror=bad>',hp:40,max_hp:120,stats_current:true,variant:0,status:0,stats:stats()});
const state=()=>({epoch:3,last_event_id:5,ready:true,world:{map:'057',player:{entity_id:22,hp:40,max_hp:120,status:0,stats:stats()},skills_snapshot_complete:true,pets_snapshot_complete:true,pets:{'0:0':pet(0),'0:1':pet(1),'0:2':pet(2),'1:0':{...pet(0),storage:1}},inventory:{pocket:Object.fromEntries(Object.keys(rows).map((id,slot)=>[slot,item(Number(id),slot)])),equipment:{}},pet_consumable_capabilities:{profiles:profiles()},inventory_operation:null,inventory_previous:null}});
function receipt(body,status='pending',epoch=false){
 const r=rows[body.expected.item],stat=r[0]===10?'hp':'mp',before=body.expected_pet[stat],maximum=body.expected_pet['max_'+stat];
 return {kind:'use_pet_stat',request_id:body.request_id,source_slot:body.source_slot,item:copy(body.expected),target:copy(body.target),pet_before:copy(body.expected_pet),profile_id:PROFILE,stat,stat_index:r[0],status,state_before:{before,maximum,expected_after:Math.min(maximum,65535,before+r[1])},observed:{source:status==='confirmed',stat:status==='confirmed',value:status==='confirmed'?maximum:null},...(epoch?{epoch:body.epoch}:{})};
}
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...children){this.children=children}set innerHTML(_){throw Error('Unsafe HTML')}}
function setup(s=state(),options={}){
 const nodes=new Map(['source','target','select','confirm','cancel','preview','status'].map(k=>['pet-stat-item-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({setTimeout,clearTimeout,...options.runtime,window:{...options.window},document:{createElement:()=>new Element,getElementById:id=>{assert.ok(nodes.has(id),'semantic DOM '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'pet-stat-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-stat-item-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject})),refresh:()=>{refreshes++;return Promise.resolve()}};
 const view={live,gate:()=>shared,...options.view},ui=new context.window.PetStatItemUI(view);ui.sync(s);
 return {ui,live,view,calls,context,node:id=>nodes.get('pet-stat-item-'+id),select:(source=0,target=0)=>{assert.equal(ui.selectSource(source),true);assert.equal(ui.selectTarget(target),true);return ui.select()},event:(op,patch={},stream=live.generation)=>ui.event({type:'inventory_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},stream),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('ten supported sources and three active targets: previews, fixed one request, cancel sends zero',async()=>{
 assert.equal(typeof require('../../web/pet-stat-item-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 assert.equal(x.node('source').children.length,11);assert.equal(x.node('target').children.length,4);
 for(let source=0;source<10;source++)for(let target=0;target<3;target++){assert.equal(x.select(source,target),true);assert.match(x.node('preview').textContent,/满值仍消耗 1 件/);assert.match(x.node('preview').textContent,new RegExp('出战槽 '+(target+1)));x.ui.cancel();await x.ui.confirm()}
 assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);
});
test('HP and MP body exactness, one POST and no optimistic state writes',async()=>{
 for(const source of [0,1])for(let target=0;target<3;target++){
  const x=setup(),before=copy(x.ui.world);x.select(source,target);const done=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.close();assert.equal(x.calls.length,1);
  assert.equal(r.path,'/api/inventory/use-pet-stat');assert.deepEqual(r.body,{epoch:3,request_id:'pet-stat-1',source_slot:source,expected:before.inventory.pocket[source],target:{slot:target,generation:target+7,resource:target+208},expected_pet:{status:0,hp:40,mp:10,max_hp:120,max_mp:30}});
  x.event(receipt(r.body));r.resolve({status:'pending'});await done;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);
  x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/源数量与目标宠物属性均已观察/);assert.deepEqual(x.ui.world,before);
 }
});
test('source85/statBD receipt halves in either order, no numbers alone can ACK',async()=>{
 for(const first of ['source','stat']){
  const timers=[],x=setup(state(),{runtime:{setTimeout:fn=>timers.push(fn)}});
  x.select();const done=x.ui.confirm(),r=x.calls[0],partial=receipt(r.body);partial.observed[first]=true;if(first==='stat')partial.observed.value=120;x.event(partial);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
  x.ui.world.inventory.pocket[0].count--;x.ui.world.pets['0:0'].hp=120;x.ui.world.pets['0:0'].stats[10]=120;x.ui.event({type:'owner_pets',epoch:3,id:7});assert.equal(x.ui.operation.status,'pending');
  const bad=receipt(r.body,'confirmed');bad.observed[first==='source'?'stat':'source']=false;if(!bad.observed.stat)bad.observed.value=null;x.event(bad,{id:8});assert.equal(x.ui.operation.status,'pending');
  x.event(receipt(r.body,'confirmed'),{id:9});r.resolve({status:'unconfirmed'});await done;assert.equal(x.ui.operation.status,'confirmed');
  assert.equal(timers.length,1);timers[0]();assert.equal(x.refreshes,0);
 }
});
test('an incomplete pet receipt gets one delayed read in the same stream and no retry',async()=>{
 for(const switched of [false,true]){
  const timers=[],x=setup(state(),{runtime:{setTimeout:fn=>timers.push(fn)}});
  x.select();const done=x.ui.confirm(),r=x.calls[0],partial=receipt(r.body);
  partial.observed.source=true;x.event(partial);x.event(partial);
  assert.equal(timers.length,1);assert.equal(x.refreshes,0);
  if(switched)x.live.generation++;
  timers[0]();r.resolve({status:'pending'});await done;
  assert.equal(x.refreshes,switched?0:1);assert.equal(x.calls.length,1);assert.ok(x.ui.busy);
 }
});
test('full HP, HP0/status0, MP0/maxMP0 remain valid and never infer extra restrictions',async()=>{
 for(const [hp,mp,maxMP,source] of [[120,30,30,0],[0,10,30,0],[40,0,0,1]]){
  const s=state(),p=s.world.pets['0:0'];p.hp=hp;p.stats=stats(hp,mp,120,maxMP);const x=setup(s);assert.equal(x.select(source),true);const done=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected_pet.hp,hp);x.event(receipt(r.body,'confirmed'));r.resolve({});await done;assert.equal(x.ui.busy,false);
 }
});
test('source eight fields, capability whitelist and duplicate capability fail closed',async()=>{
 const edits=[s=>s.world.inventory.pocket[0].count=0,s=>s.world.inventory.pocket[0].count=1000,s=>s.world.inventory.pocket[0].slot=1,s=>s.world.inventory.pocket[0].extra=0,s=>delete s.world.inventory.pocket[0].duration,...['option','option_level','duration','synergy','synergy_level'].map(k=>s=>s.world.inventory.pocket[0][k]=1),s=>s.world.inventory.pocket[0].item=8115,s=>s.world.inventory.pocket[0].item='3704',s=>delete s.world.pet_consumable_capabilities,s=>s.world.pet_consumable_capabilities.profiles.push({...s.world.pet_consumable_capabilities.profiles[0]}),...['profile_id','target','quantity','stat_index','stat','maximum_stat','amount'].map(k=>s=>s.world.pet_consumable_capabilities.profiles[0][k]='wrong')];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.selectSource(0),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();assert.equal(x.ui.selectSource(0,{...item(),count:2}),false);for(const v of ['00','-1','1.0','80',true,{},null])assert.equal(x.ui.selectSource(v),false);
});
test('dead, unknown, stale, malformed, pocket or missing target cannot be selected',async()=>{
 const edits=[p=>p.storage=1,p=>p.slot=3,p=>p.generation=0,p=>p.generation=true,p=>p.resource=0,p=>p.stats_current=false,p=>p.status=1,p=>p.status=2,p=>delete p.variant,p=>p.variant=1,p=>p.variant=true,p=>p.hp=121,p=>p.max_hp=0,p=>p.stats[11]=31,p=>p.stats.pop(),p=>p.stats[0]=null,p=>p.hp--];
 for(const edit of edits){const s=state();s.world.pets={'0:0':pet(0),'1:0':{...pet(0),storage:1}};edit(s.world.pets['0:0']);const x=setup(s);assert.equal(x.ui.available().length,0);assert.equal(x.ui.selectTarget(0),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('owner readiness, complete snapshots and shared gate fail closed without recursive busy',async()=>{
 const edits=[s=>s.ready=false,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>delete s.world.inventory.equipment,s=>s.world.player.status=1,s=>s.world.player.status=2,s=>s.world.player.hp=0,s=>s.world.player.stats[11]++,s=>s.world.player.entity_id=1024,s=>s.world.map=''];
 // A coherent MP change is allowed; use an invalid MP range for the malformed stats case.
 edits[7]=s=>s.world.player.stats[11]=31;
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.selectSource(0),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();delete x.view.gate;assert.equal(x.ui.selectSource(0),false);x.view.gate=()=>'';x.select();x.view.gate=()=>{throw Error('busy recursion')};assert.equal(x.ui.busy,true);
 for(const value of [undefined,null,false,'其他资产操作尚未结束']){x.view.gate=()=>value;await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
});
test('preview rechecks complete source, target five stats, owner, epoch, stream and prepared snapshot',async()=>{
 const edits=[x=>x.ui.world.inventory.pocket[0].count--,...['option','option_level','duration','synergy','synergy_level'].map(k=>x=>x.ui.world.inventory.pocket[0][k]++),x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].resource++,x=>x.ui.world.pets['0:0'].status=1,x=>{const p=x.ui.world.pets['0:0'];p.hp++;p.stats[10]++},x=>x.ui.world.pets['0:0'].stats[11]++,x=>{const p=x.ui.world.pets['0:0'];p.max_hp++;p.stats[12]++},x=>x.ui.world.pets['0:0'].stats[13]++,x=>delete x.ui.world.pets['0:0'],x=>x.ui.world.player.stats[11]++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.sync(state()),x=>x.ui.world.pet_consumable_capabilities.profiles[0].amount=1];
 for(const edit of edits){const x=setup();x.select();edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
 const x=setup();x.select();x.ui.world.pets['0:0'].raw_hash='mutable';assert.equal(x.ui.previewValid(),true);
});
test('malformed, different-ID and different-intent receipts never acknowledge current request',async()=>{
 const edits=[o=>o.kind='use_stat',o=>o.request_id='other',o=>o.request_id='bad id',o=>o.epoch=4,o=>o.source_slot++,o=>o.item.count++,o=>o.item.extra=0,o=>o.target.slot++,o=>o.target.generation++,o=>o.target.resource++,o=>o.target.owner=22,o=>o.pet_before.status=1,o=>o.pet_before.hp++,o=>o.pet_before.mp++,o=>o.pet_before.max_hp++,o=>o.pet_before.max_mp++,o=>o.profile_id='other',o=>o.stat='mp',o=>o.stat_index=11,o=>o.state_before.expected_after--,o=>o.observed.source=false,o=>o.observed.stat=false,o=>o.observed.value=null,o=>o.extra=1,o=>o.status='rejected',o=>o.prior_session=true];
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}x.event(receipt(r.body,'confirmed',true));r.resolve({});await done;assert.equal(x.ui.busy,false);
});
test('HTTP success before SSE reads only and cannot acknowledge; SSE before late HTTP stays terminal',async()=>{
 for(const first of ['http','sse']){
  const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(first==='sse')x.event(receipt(r.body,'confirmed'));r.resolve(receipt(r.body,'confirmed'));await done;
  if(first==='http'){assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.event(receipt(r.body,'confirmed'))}else assert.equal(x.refreshes,0);
  assert.equal(x.ui.busy,false);x.event(receipt(r.body));assert.equal(x.ui.operation.status,'confirmed');
 }
});
test('transport unknown, partial/conflict/unconfirmed are read-only and never resend or upgrade terminal',async()=>{
 for(const kind of ['transport','unconfirmed','conflict']){
  const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(kind==='transport')r.reject(Error('lost'));else{x.event(receipt(r.body,kind));r.resolve({status:kind})}await done;assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);x.ui.close();await x.ui.confirm();assert.equal(x.calls.length,1);
  if(kind!=='transport'){x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation.status,kind)}
  await x.ui.refreshOnce(x.ui.flight);assert.equal(x.refreshes,1);
 }
});
test('explicit gateway pre-submit rejection releases; receipt-winning late rejection cannot downgrade',async()=>{
 for(const authoritative of [false,true]){
  const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];if(authoritative)x.event(receipt(r.body,'confirmed'));r.reject({serverRejected:true});await done;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
  if(authoritative)assert.equal(x.ui.operation.status,'confirmed');else{x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/网关未提交/)}
 }
});
test('stale IDs, epochs and streams never apply; current event IDs remain monotonic',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const [patch,stream] of [[{id:5},1],[{id:-1},1],[{id:'6'},1],[{epoch:2},1],[{stream:0},1],[{},0],[{epoch:undefined},1]]){x.event(op,patch,stream);assert.equal(x.ui.operation,null)}
 x.event(op,{id:20});assert.equal(x.ui.operation.status,'confirmed');x.ui.sync({...state(),last_event_id:19});assert.equal(x.ui.operation.status,'confirmed');r.resolve({});await done;
});
test('owner/target replacement before confirmed receipt cannot attach ACK; unknown retains lock',async()=>{
 for(const mutate of [x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].resource++,x=>x.ui.world.pets['0:0'].status=1,x=>delete x.ui.world.pets['0:0'],x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058']){
  const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];mutate(x);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);r.resolve({});await done;assert.equal(x.calls.length,1);
 }
});
test('same-epoch stream refresh preserves unresolved lock but isolates late HTTP and old events',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));x.ui.clear();x.live.generation=2;const s=state();s.last_event_id=10;s.world.inventory_operation=receipt(r.body);x.ui.sync(s,2);r.reject({serverRejected:true});await done;assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.status,'pending');x.event(receipt(r.body,'confirmed'),{id:11},1);assert.equal(x.ui.operation.status,'pending');x.event(receipt(r.body,'confirmed'),{id:12},2);assert.equal(x.ui.busy,false);
});
test('refresh without operation or changed stat numbers never dismisses pending intent',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await done;const s=state();s.last_event_id=20;s.world.inventory.pocket[0].count=2;s.world.pets['0:0'].hp=120;s.world.pets['0:0'].stats[10]=120;x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('relogin history remains read-only; old HTTP/receipt cannot ACK new epoch',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];x.ui.clear();x.live.epoch=4;x.live.generation=2;const s=state();s.epoch=4;s.world.inventory_previous={original_epoch:3,prior_session:true,operation:receipt(r.body,'unconfirmed')};x.ui.sync(s,2);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不补记旧请求成功/);r.resolve(receipt(r.body,'confirmed'));await done;x.event(receipt(r.body,'confirmed'),{id:9},2);assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);assert.equal(x.select(),true);
});
test('current snapshot receipt can resume lock/confirmed result without replaying POST',()=>{
 const x=setup();x.select();const body={epoch:3,request_id:'snapshot',source_slot:0,expected:item(),target:{slot:0,generation:7,resource:208},expected_pet:{status:0,hp:40,mp:10,max_hp:120,max_mp:30}};
 for(const status of ['pending','confirmed']){const s=state();s.last_event_id=10;s.world.inventory_operation=receipt(body,status);x.ui.sync(s);assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status==='pending');assert.equal(x.calls.length,0)}
});
test('close invalidates preview but keeps sent ownership; names only textContent',async()=>{
 const x=setup();x.select();assert.match(x.node('preview').textContent,/<img onerror=bad>/);x.ui.close();assert.equal(x.ui.busy,false);await x.ui.confirm();assert.equal(x.calls.length,0);x.select();const done=x.ui.confirm(),r=x.calls[0];x.ui.close();assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'));r.resolve({});await done;assert.equal(x.ui.busy,false);
});
test('refresh failures keep unknown locked and never trigger another POST',async()=>{
 const x=setup();x.live.refresh=()=>Promise.reject(Error('offline'));x.select();const done=x.ui.confirm();x.calls[0].reject(Error('transport'));await done;assert.match(x.node('status').textContent,/同步未完成/);assert.equal(x.ui.busy,true);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('initial complete67 variant-only target and initial66 owner work; contradictory alias rejects',async()=>{
 const s=state();delete s.world.pets['0:0'].status;delete s.world.player.status;const x=setup(s);assert.equal(x.select(),true);const done=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected_pet.status,0);x.event(receipt(r.body,'confirmed'));r.resolve({});await done;assert.equal(x.ui.busy,false);
 for(const [variant,status] of [[0,1],[1,0],[0,null],[0,false],[undefined,0]]){const s=state();Object.assign(s.world.pets['0:0'],{variant,status});const y=setup(s);assert.equal(y.ui.selectTarget(0),false);assert.equal(y.calls.length,0)}
});
test('duplicate generated ID does not resend and regressive pending evidence is ignored',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],partial=receipt(r.body);partial.observed.source=true;x.event(partial);x.event(receipt(r.body));assert.equal(x.ui.operation.observed.source,true);x.event(receipt(r.body,'confirmed'));r.resolve({});await done;
 x.context.crypto.randomUUID=()=>r.body.request_id;x.select();assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,1);assert.match(x.node('status').textContent,/请求标识已使用/);
});
test('incomplete same-epoch snapshot cannot drop unresolved ownership before complete refresh',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await done;x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);x.ui.sync({...state(),last_event_id:11});assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('same-epoch owner replacement retires old receipt and does not attribute it to new owner',async()=>{
 const x=setup();x.select();const done=x.ui.confirm(),r=x.calls[0],s=state();s.last_event_id=10;s.world.player.entity_id=23;x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:11});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.resolve({});await done;assert.equal(x.refreshes,0);assert.equal(x.select(),true);
});
module.exports={setup,state,item,pet,stats,receipt,copy,Element};
if(require.main===module)(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(tests.length+' pet stat UI tests passed')})().catch(error=>{console.error(error);process.exitCode=1});
