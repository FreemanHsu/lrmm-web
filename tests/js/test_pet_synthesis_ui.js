const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.children=[];this.textContent='';this.value='';this.disabled=false;this.hidden=false}replaceChildren(...nodes){this.children=nodes}set innerHTML(v){throw Error('Unsafe HTML')}}
const empty=()=>({service:null,pending:null,result:null,uncertain:false,revision:0});
const service=(request_id='open-1',revision=1)=>({service:'pet_synthesis',npc:7,resource:28,mode:1,tax_ratio_raw:100,revision,request_id});
const pet=slot=>({storage:1,slot,generation:slot+7,variant:0,stats_current:true,stats:Array(14).fill(10),level:16,sex:0,equipment_slots:0,equipment_items:[0,0,0],equipment_durations:[0,0,0],resource:208,name:'<img onerror=bad>',hp:0,max_hp:10,projection_revision:0,provenance:'packet',origin:{storage:1,slot,record_hex:'00'.repeat(120),raw_hash:'synthetic'}});
const result=(effective_rate=0)=>({request_id:'query-1',main_slot:0,sub_slot:1,main_generation:7,sub_generation:8,service_revision:1,effective_rate,skill_level:2,base_rate:5,min_loss:3,loss_span:4});
const opened=()=>({...empty(),service:service(),revision:1});
const pending=(request_id,kind='query',closed=false)=>({kind,npc:7,resource:28,mode:1,status:'pending',request_id,closed});
function fixture(initial=opened()){
 const nodes=new Map(),calls=[];let refreshes=0,ids=0;
 const document={getElementById(k){if(!nodes.has(k))nodes.set(k,new Element);return nodes.get(k)},createElement(){return new Element}};
 const win={},context=vm.createContext({window:win,document,crypto:{randomUUID:()=>`request-${++ids}`}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-synthesis-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,pending:new Set,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}))},refresh(){refreshes++;return Promise.resolve()}};
 const snapshot=(flow=empty())=>({epoch:live.epoch,world:{map:'057',entities:{'5:7':{key:'5:7',id:7,kind:5,resource:28,cell:[119,108]}},player:{hp:16,gold:5000},pets_snapshot_complete:true,pets:{'1:0':pet(0),'1:1':pet(1)},inventory:{pocket:{},equipment:{}}},pet_synthesis_capabilities:{28:{open:true,query:true,read_only:true,map:'057',name:'恢复宠物'}},pet_synthesis_service:flow});
 const ui=new win.PetSynthesisUI({live});ui.sync(snapshot(initial));
 const node=x=>nodes.get('pet-synthesis-'+x),selectNPC=()=>node('list').onchange({target:{value:'5:7'}});
 const choose=(which,value)=>{node(which).value=String(value);node(which).onchange()},pair=()=>{choose('main',0);choose('sub',1)};
 const event=flow=>ui.event({type:'pet_synthesis_service',epoch:live.epoch,state:flow});
 return {ui,live,node,selectNPC,choose,pair,event,snapshot,calls,win,context,get refreshes(){return refreshes}};
}
const candidate=()=>({query_request_id:'query-1',main_slot:0,sub_slot:1,main_generation:7,sub_generation:8,fee:3210,price_profile:'trusted-price',profile_id:'trusted-recipe',gold:5000,affordable:true});
const executable=()=>({...opened(),result:result(50),candidate:candidate()});
function executionFixture(){
 const f=fixture(),state=f.snapshot(executable());state.pet_synthesis_capabilities[28]={...state.pet_synthesis_capabilities[28],execute:true,read_only:false};state.world.skills_snapshot_complete=true;f.ui.sync(state);
 f.op=(status='pending',extra={})=>({kind:'pet_synthesis',request_id:f.calls[0]?.body.request_id||'external-1',epoch:f.live.epoch,main_slot:0,sub_slot:1,fee:3210,gold_before:5000,status,...(status==='confirmed'?{outcome:'success'}:{}),...extra});
 f.receipt=op=>f.ui.event({type:'pet_synthesis_operation',epoch:f.live.epoch,operation:op});
 f.executionSnapshot=()=>({...f.snapshot(executable()),world:copy(f.ui.world),pet_synthesis_capabilities:copy(state.pet_synthesis_capabilities)});
 return f;
}
let groups=0;async function check(name,run){await run();groups++;console.log('PASS '+name)}
(async()=>{
 await check('restart recovery blocks quotes and late receipts until a fresh snapshot, including a lost A3',async()=>{
  const f=executionFixture(),s=f.executionSnapshot();
  s.pet_synthesis_service.recovery={status:'unknown',main_slot:0,sub_slot:1,gold_before:8210,fee:3210};
  f.ui.sync(s);
  assert.equal(f.ui.busy,true);
  assert.match(f.node('status').textContent,/已暂停资产操作/);
  assert.match(f.node('execution-status').textContent,/主宠槽 0，副宠槽 1.*8210 GP.*3210 GP.*5000 GP.*不能单独确认/);
  f.event({...executable(),revision:9});f.receipt(f.op('confirmed'));
  f.selectNPC();await f.ui.open();f.pair();await f.ui.query();f.ui.previewExecution();await f.ui.confirm();
  assert.equal(f.calls.length,0);assert.equal(f.node('open').disabled,true);
  assert.equal(f.node('confirm').disabled,true);assert.equal(f.ui.busy,true);
  f.ui.event({type:'phase',epoch:3,phase:'offline'});
  assert.equal(f.node('execution-status').textContent,'');assert.equal(f.ui.busy,false);
  f.live.epoch++;f.ui.sync(f.snapshot());assert.equal(f.ui.busy,false);
 });
 await check('partial journal and write errors reveal no history or arbitrary field values',async()=>{
  for(const recovery of [{status:'storage_error'},{status:'unavailable'},null,{status:'unknown',main_slot:'private'}]){
   const f=executionFixture(),s=f.executionSnapshot();s.pet_synthesis_service.recovery=recovery;
   f.ui.sync(s);assert.equal(f.ui.busy,true);
   assert.equal(f.node('execution-status').textContent,'合成记录暂时无法核对，请保留记录。');
   assert.equal(f.calls.length,0);
  }
 });
 await check('technique experience uses only current complete 44 state and one-based index',async()=>{
  const f=fixture({...opened(),result:result(50)});
  assert.doesNotMatch(f.node('result').textContent,/该阶技巧经验/);
  f.ui.world.synthesis_techniques=[7,13,...Array(8).fill(0)];f.ui.world.synthesis_techniques_complete=true;f.ui.paint();
  assert.match(f.node('result').textContent,/该阶技巧经验：13/);
  f.ui.world.synthesis_techniques_complete=false;f.ui.paint();assert.doesNotMatch(f.node('result').textContent,/该阶技巧经验/);
  f.ui.world.synthesis_techniques_complete=true;f.event({...opened(),revision:3,result:{...result(50),request_id:'index-zero',skill_level:0}});
  assert.doesNotMatch(f.node('result').textContent,/该阶技巧经验/);assert.equal(f.calls.length,0);
 });
 await check('explicit open exact payload and SSE authority',async()=>{
  const f=fixture(empty());f.selectNPC();const p=f.ui.open();await f.ui.open();assert.equal(f.calls.length,1);
  assert.deepEqual(copy(f.calls[0].body),{epoch:3,request_id:'request-1',npc_key:'5:7',expected_resource:28});
  f.event({...opened(),service:service('request-1')});f.calls[0].resolve({status:'received',result:result(100)});await p;
  assert.equal(f.node('window').hidden,false);assert.equal(f.node('result').textContent,'');assert.equal(f.refreshes,0);
 });
 await check('complete two-source query, same sex allowed and zero local asset mutation',async()=>{
  const f=fixture(),before=copy(f.ui.world);f.pair();assert.match(f.node('preview').textContent,/性别相同/);assert.equal(f.node('query').disabled,false);
  const p=f.ui.query();await f.ui.query();assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/pets/synthesis/query');
  assert.deepEqual(copy(f.calls[0].body),{epoch:3,request_id:'request-1',main_slot:0,sub_slot:1,expected_main:before.pets['1:0'],expected_sub:before.pets['1:1'],expected_service:service()});
  f.event({...opened(),revision:2,result:{...result(),request_id:'request-1'}});f.calls[0].reject(Error('late HTTP error'));await p;
  assert.match(f.node('result').textContent,/当前组合无法合成（0%）/);assert.equal(f.refreshes,0);assert.deepEqual(copy(f.ui.world),before);
 });
 await check('reverse is local, invalidates prior results and binds the new order only on query',async()=>{
  const f=fixture();f.pair();assert.equal(f.node('reverse').disabled,false);
  f.event(executable());assert.match(f.node('result').textContent,/50%/);
  f.node('reverse').onclick();assert.equal(f.calls.length,0);
  assert.equal(f.node('main').value,'1');assert.equal(f.node('sub').value,'0');
  assert.equal(f.node('result').textContent,'');assert.equal(f.node('execute').disabled,true);
  f.event(executable());assert.equal(f.node('result').textContent,'');
  const p=f.ui.query();assert.equal(f.calls.length,1);
  assert.deepEqual([f.calls[0].body.main_slot,f.calls[0].body.sub_slot],[1,0]);
  assert.equal(f.node('reverse').disabled,true);f.ui.reverse();assert.equal(f.node('main').value,'1');
  f.calls[0].resolve({});await p;
 });
 await check('reverse cannot reuse replaced or incomplete sources',async()=>{
  const f=fixture();f.pair();f.ui.world.pets['1:1'].generation++;f.ui.reverse();
  assert.equal(f.node('reverse').disabled,true);assert.equal(f.node('main').value,'');
  await f.ui.query();assert.equal(f.calls.length,0);
 });
 await check('cancel selection sends no POST and same slot cannot query',async()=>{
  const f=fixture();f.pair();f.ui.cancel();assert.equal(f.calls.length,0);assert.equal(f.node('main').value,'');f.choose('main',0);f.choose('sub',0);await f.ui.query();assert.equal(f.calls.length,0);
 });
 await check('0, 255, normal, unsupported rates and zero loss span retain semantics',async()=>{
  for(const [rate,pattern] of [[0,/无法合成（0%）/],[255,/未满足配方门槛/],[1,/显示成功率：1%/],[100,/显示成功率：100%/],[101,/暂无法解释/],[254,/暂无法解释/]]){
   const f=fixture({...opened(),result:result(rate)});assert.match(f.node('result').textContent,pattern);assert.match(f.node('result').textContent,/3–6 级/);assert.equal(f.node('main').value,'');
  }
  const f=fixture({...opened(),result:{...result(25),loss_span:0}});assert.match(f.node('result').textContent,/未提供可显示的失败扣级范围/);
 });
 await check('pending close keeps busy through late reply and never restores selection',async()=>{
  const f=fixture();f.pair();const p=f.ui.query();f.event({...opened(),pending:pending('request-1'),revision:2});const c=f.ui.close();
  assert.deepEqual(copy(f.calls[1].body),{epoch:3,request_id:'request-1'});assert.equal(f.node('window').hidden,true);assert.equal(f.ui.busy,true);
  f.event({...opened(),pending:pending('request-1','query',true),revision:3});f.calls[0].resolve({status:'pending'});await p;assert.equal(f.ui.busy,true);
  f.event({...empty(),revision:4});f.calls[1].resolve({status:'closed'});await c;assert.equal(f.ui.busy,false);assert.equal(f.node('result').textContent,'');assert.equal(f.node('main').value,'');assert.equal(f.calls.length,2);
 });
 await check('close before open reply stays hidden even if late service arrives',async()=>{
  const f=fixture(empty());f.selectNPC();const p=f.ui.open(),c=f.ui.close();f.event({...opened(),service:service('request-1')});f.calls[0].resolve({status:'received'});f.calls[1].resolve({status:'closed'});await Promise.all([p,c]);assert.equal(f.node('window').hidden,true);
 });
 await check('source/full record and service revision changes invalidate choices/results',async()=>{
  for(const change of [f=>f.ui.world.pets['1:0'].generation++,f=>f.ui.world.pets['1:0'].stats[0]++,f=>delete f.ui.world.pets['1:0'],f=>f.ui.flow.service.revision++,f=>delete f.ui.world.entities['5:7']]){
   const f=fixture({...opened(),result:result()});change(f);f.ui.event({type:'owner_pets',epoch:3});assert.equal(f.node('result').textContent,'');await f.ui.query();assert.equal(f.calls.length,0);
  }
  const f=fixture();f.pair();f.ui.world.pets['1:0'].generation++;await f.ui.query();assert.equal(f.calls.length,0);assert.equal(f.node('main').value,'');
 });
 await check('source changes while pending cannot relabel an old result with current attributes',async()=>{
  const f=fixture();f.pair();const p=f.ui.query();f.event({...opened(),pending:pending('request-1'),revision:2});f.ui.world.pets['1:0'].stats[0]++;f.ui.event({type:'owner_pets',epoch:3});
  f.event({...opened(),revision:3,result:{...result(50),request_id:'request-1'}});f.calls[0].resolve({status:'received'});await p;assert.equal(f.node('result').textContent,'');assert.equal(f.node('main').value,'');
 });
 await check('production LiveConnection ready sequence enables fresh entry and restores hard-refresh results',async()=>{
  for(const flow of [empty(),{...opened(),result:result(0)},{...opened(),result:result(255)}]){
   const f=fixture(empty()),stages=[];f.context.performance={now:()=>0};f.context.fetch=()=>{throw Error('Snapshot/ready must not send requests')};
   vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),f.context);
   const c=new f.win.LiveConnection(async state=>{
    assert.equal(c.ready,false);f.ui.sync(state);stages.push('hydrated');assert.equal(f.node('list').disabled,true);assert.equal(f.node('result').textContent,'');await Promise.resolve();
   },()=>{},()=>{},e=>{if(e.type==='ready'){assert.equal(e.epoch,undefined);stages.push('ready')}f.ui.event(e)});
   f.ui.v.live=c;f.ui.clear();
   const state=(current)=>{const s=f.snapshot(current);s.ready=true;s.phase='online';s.mode='standalone';s.latest=[];s.metrics=[];s.world.clock={source:'map_entry',server_tick:1,received_ms:0};return s};
   await c.sync(state(flow),c.generation);assert.deepEqual(stages,['hydrated','ready']);assert.equal(f.node('list').disabled,false);
   if(flow.result){assert.match(f.node('result').textContent,flow.result.effective_rate===0?/无法合成（0%）/:/未满足配方门槛/);assert.equal(f.node('window').hidden,false)}else{f.selectNPC();assert.equal(f.node('open').disabled,false)}
   assert.equal(f.node('main').value,'');assert.equal(f.node('sub').value,'');assert.equal(f.calls.length,0);
   // Same-page state refresh also hydrates while unready and drops old choices.
   await c.sync(state(opened()),c.generation);f.pair();assert.equal(f.node('main').value,'0');assert.equal(f.node('sub').value,'1');
   await c.sync(state({...opened(),result:result(50)}),c.generation);assert.equal(f.node('main').value,'');assert.equal(f.node('sub').value,'');assert.match(f.node('result').textContent,/50%/);assert.equal(f.calls.length,0);
  }
 });
 await check('local ready cannot revive a cleared or mismatched snapshot',async()=>{
  const f=fixture({...opened(),result:result(50)});f.live.ready=false;f.ui.sync(f.snapshot({...opened(),result:result(50)}));f.ui.event({type:'ready'});assert.equal(f.node('result').textContent,'');
  f.live.ready=true;f.live.epoch++;f.ui.event({type:'ready'});assert.equal(f.node('result').textContent,'');f.ui.clear();f.ui.event({type:'ready'});assert.equal(f.node('window').hidden,true);assert.equal(f.calls.length,0);
 });
 await check('snapshot clears old choices and current result stays read-only',async()=>{
  const f=fixture();f.pair();f.ui.sync(f.snapshot({...opened(),result:result(50)}));assert.equal(f.node('main').value,'');assert.equal(f.node('sub').value,'');assert.match(f.node('result').textContent,/50%/);assert.equal(f.calls.length,0);
 });
 await check('old epoch, old revision and late HTTP cannot overwrite replacement state',async()=>{
  const f=fixture();f.pair();const p=f.ui.query();f.live.epoch++;f.live.generation++;f.ui.sync(f.snapshot({...opened(),revision:10,result:result(50)}));
  f.ui.event({type:'pet_synthesis_service',epoch:3,state:{...empty(),uncertain:true,revision:100}});f.event({...empty(),revision:1});
  f.calls[0].reject(Error('old'));await p;assert.match(f.node('result').textContent,/50%/);assert.equal(f.refreshes,0);
 });
 await check('same-epoch refresh retains flight and triggers only read synchronization',async()=>{
  const f=fixture();f.pair();const p=f.ui.query();f.live.generation++;f.ui.sync(f.snapshot());f.selectNPC();await f.ui.open();assert.equal(f.calls.length,1);assert.equal(f.ui.busy,true);f.calls[0].resolve({status:'received'});await p;assert.equal(f.refreshes,1);assert.equal(f.calls.length,1);
 });
 await check('network failure synchronizes once, stays locked and never resends',async()=>{
  const f=fixture();f.pair();const p=f.ui.query();f.calls[0].reject(Error('lost'));await p;assert.equal(f.refreshes,1);assert.equal(f.ui.busy,true);await f.ui.query();assert.equal(f.calls.length,1);
  const g=fixture();g.pair();const q=g.ui.query();g.calls[0].reject(Object.assign(Error('stale source'),{serverRejected:true}));await q;assert.equal(g.refreshes,0);assert.equal(g.ui.busy,false);assert.equal(g.calls.length,1);assert.match(g.node('status').textContent,/网关未提交/);
 });
 await check('real refresh-style generation change does not trigger a second refresh',async()=>{
  const f=fixture();let refreshes=0;f.live.refresh=()=>{refreshes++;f.live.generation++;f.ui.event({type:'phase',phase:'reconnecting'})};f.pair();const p=f.ui.query();f.calls[0].reject(Error('lost'));await p;assert.equal(refreshes,1);assert.equal(f.calls.length,1);
 });
 await check('strict candidate policy, complete snapshots and external busy prevent submission',async()=>{
  for(const edit of [f=>f.ui.world.pets['1:0'].variant=1,f=>f.ui.world.pets['1:0'].stats_current=false,f=>f.ui.world.pets['1:0'].equipment_slots=4,f=>f.ui.world.pets['1:0'].equipment_items[0]=3,f=>f.ui.world.pets['1:0'].provenance='revive',f=>f.ui.world.pets['1:0'].stats=[],f=>f.ui.world.pets['1:0'].origin.record_hex='00',f=>f.ui.world.pets_snapshot_complete=false,f=>f.ui.world.inventory.equipment={'0':{}},f=>f.win.petReviveUI={busy:true}]){
   const f=fixture();edit(f);f.pair();await f.ui.query();assert.equal(f.calls.length,0);
  }
 });
 await check('open empty equipment capacity remains eligible but actual items and duration do not',async()=>{
  for(let capacity=0;capacity<=3;capacity++){
   const f=fixture();f.ui.world.pets['1:0'].equipment_slots=capacity;f.pair();
   assert.ok(f.ui.source(0));const pending=f.ui.query();assert.equal(f.calls.length,1);
   f.calls[0].resolve({status:'received'});await pending;
  }
  for(const value of [true,-1,4,1.5]){const f=fixture();f.ui.world.pets['1:0'].equipment_slots=value;assert.equal(f.ui.source(0),null)}
  const f=fixture();f.ui.world.pets['1:0'].equipment_slots=1;f.ui.world.pets['1:0'].equipment_durations[0]=1;assert.equal(f.ui.source(0),null);
 });
 await check('malformed state fails closed and old phase cannot clear a new epoch',async()=>{
  const f=fixture();f.event({...opened(),result:{...result(),effective_rate:256},revision:2});assert.equal(f.ui.busy,true);assert.equal(f.node('window').hidden,true);
  const g=fixture();g.pair();g.ui.event({type:'phase',epoch:2,phase:'reconnecting'});assert.equal(g.node('main').value,'0');g.ui.event({type:'phase',epoch:3,phase:'reconnecting'});assert.equal(g.node('main').value,'');assert.equal(g.calls.length,0);
 });
 await check('shared transport blocks other panels, allows exit/recovery, epoch isolates SSE',async()=>{
  const fetched=[],events=[],win={petSynthesisUI:{busy:true}};
  const move={epoch:3,actors:[{slot:0,generation:0,target:[11,10]}]},moveReply={request_id:71,epoch:3};
  const context=vm.createContext({window:win,fetch:async(path,options)=>{fetched.push(path);if(path==='/api/move')assert.deepEqual(JSON.parse(options.body),move);return {ok:true,json:async()=>path==='/api/move'?moveReply:{status:'received'}}},performance:{now:()=>0}});
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);
  const c=new win.LiveConnection(()=>{},()=>{},()=>{},e=>events.push(e));
  c.mode='standalone';c.epoch=3;
  const world=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8'),gate=world.match(/live\.beforePost=\(path\)=>\{[\s\S]*?\n\};/g);assert.equal(gate.length,1);context.live=c;context.liveWorld=null;vm.runInContext(gate[0],context);
  for(const path of ['/api/move','/api/shop/buy','/api/pets/revive/one','/api/inventory/transfer'])await assert.rejects(c.post(path,path==='/api/move'?move:{}),e=>e.serverRejected===true);
  assert.equal(fetched.length,0);
  for(const path of ['/api/logout','/api/resync','/api/fault','/api/pets/synthesis/open','/api/pets/synthesis/query','/api/pets/synthesis/close'])await c.post(path,{});
  assert.equal(fetched.length,6);win.petSynthesisUI.busy=false;assert.deepEqual(await c.post('/api/move',move),moveReply);assert.equal(fetched.length,7);assert.equal(c.movementUncertain,null);
  c.epoch=3;c.ready=true;await c.event({type:'pet_synthesis_service',epoch:2,id:1,state:opened()});assert.equal(events.length,0);
  await c.event({type:'pet_synthesis_service',epoch:3,id:2,state:opened()});assert.equal(events.length,1);
 });
 await check('offline releases hung HTTP ownership for logout/login and isolates its late response',async()=>{
  const f=fixture();f.pair();const old=f.ui.query(),closed=f.ui.close();assert.equal(f.ui.busy,true);
  f.live.ready=false;f.ui.event({type:'phase',phase:'offline',epoch:3});assert.equal(f.ui.busy,false);
  const fetched=[],win={petSynthesisUI:f.ui},context=vm.createContext({window:win,fetch:async(path)=>{fetched.push(path);return {ok:true,json:async()=>({})}},performance:{now:()=>0}});
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);const c=new win.LiveConnection(()=>{},()=>{},()=>{});context.live=c;context.liveWorld=null;
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/world-player.js','utf8').match(/live\.beforePost=\(path\)=>\{[\s\S]*?\n\};/)[0],context);
  await c.post('/api/logout',{});await c.post('/api/login',{});assert.deepEqual(fetched,['/api/logout','/api/login']);
  f.live.epoch++;f.live.generation++;f.live.ready=true;f.ui.sync(f.snapshot({...opened(),result:result(50)}));
  f.calls[0].reject(Error('late'));f.calls[1].reject(Error('late close'));await Promise.all([old,closed]);assert.equal(f.ui.busy,false);assert.match(f.node('result').textContent,/50%/);assert.equal(f.refreshes,0);
 });
 await check('five verified service menus explain the available pages without a quote or request',async()=>{
  for(const [resource,map] of [[16,'057'],[17,'057'],[28,'057'],[19,'060'],[21,'067']]){
   const f=fixture(empty()),s=f.snapshot();
   s.world.map=map;s.world.entities['5:7'].resource=resource;
   s.pet_synthesis_capabilities={[resource]:{open:true,query:true,read_only:true,map,name:'合成助手'}};
   f.ui.sync(s);
   assert.doesNotMatch(f.node('status').textContent,/关闭或变化/);
   f.selectNPC();
   const text=f.node('status').textContent;
   assert.match(text,/宠物复活服务.*合成技能.*J.*改名.*卖宠/);
   assert.doesNotMatch(text,/GP|%|报价/);
   assert.equal(f.node('window').hidden,true);
   f.live.ready=false;f.ui.paint();
   assert.doesNotMatch(f.node('status').textContent,/改名/);
   assert.equal(f.calls.length,0);
  }
 });
 await check('same NPC handle and resource cannot reopen after replacement, even before repaint',async()=>{
  const legacy=fixture(empty());
  legacy.selectNPC();
  const entities=legacy.ui.world.entities;
  entities['5:7']={...entities['5:7']};
  void legacy.ui.open();
  assert.equal(legacy.calls.length,0);
  assert.equal(legacy.node('open').disabled,true);
  for(const mutate of [
   (n,f)=>n.entry_generation++,
   (n,f)=>f.live.generation++,
   (n,f)=>f.live.epoch++,
   (n,f)=>n.resource=String(n.resource),
   (n,f)=>n.id=8,
   (n,f)=>f.ui.capabilities[28].open=1
  ]){
   const f=fixture(empty()),n=f.ui.world.entities['5:7'];
   n.entry_generation=7;f.selectNPC();mutate(n,f);
   void f.ui.open();assert.equal(f.calls.length,0);
   f.ui.paint();assert.equal(f.node('open').disabled,true);
   assert.doesNotMatch(f.node('status').textContent,/改名/);
  }
 });
 await check('selected NPC replacement clears the stale selection',async()=>{
  const f=fixture(empty());f.selectNPC();f.ui.capabilities[16]={open:true,query:true,read_only:true,map:'057',name:'合成助手'};f.ui.world.entities['5:7'].resource=16;f.ui.event({type:'entity',epoch:3});assert.equal(f.node('list').value,'');assert.equal(f.node('open').disabled,true);await f.ui.open();assert.equal(f.calls.length,0);
 });
 await check('production wiring has one module, sync/event/clear and explicit execute controls',async()=>{
  const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8'),world=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8'),source=fs.readFileSync(__dirname+'/../../web/pet-synthesis-ui.js','utf8');
  assert.equal((html.match(/src="pet-synthesis-ui.js"/g)||[]).length,1);assert.match(html,/查询不消耗宠物或金币/);for(const name of ['execute','confirm','cancel-execution','execution-preview','execution-status'])assert.match(html,new RegExp('id="pet-synthesis-'+name+'"'));
  for(const method of ['sync','event','clear'])assert.match(world,new RegExp('petSynthesisUI\\?\\.'+method+'\\('));
  assert.match(world,/window.petSynthesisUI=new window.PetSynthesisUI/);assert.match(world,/window.petReviveUI,window.petSynthesisUI,/);
  assert.match(source,/synthesis\/execute/);assert.doesNotMatch(source,/0x[aA]0|Math\.random|innerHTML/);
 });

 await check('execution requires server candidate, supported capability and complete current assets',async()=>{
  const edits=[f=>delete f.ui.flow.candidate,f=>f.ui.capabilities[28].execute=false,f=>f.ui.capabilities[28].read_only=true,f=>f.ui.flow.result.effective_rate=0,f=>f.ui.flow.result.effective_rate=255,f=>f.ui.flow.candidate.query_request_id='other',f=>f.ui.flow.candidate.main_generation++,f=>f.ui.flow.candidate.fee='3210',f=>f.ui.flow.candidate.fee=-1,f=>f.ui.flow.candidate.profile_id='',f=>f.ui.flow.candidate.price_profile='',f=>f.ui.flow.candidate.gold=4999,f=>f.ui.flow.candidate.affordable=false,f=>f.ui.world.player.gold=0,f=>f.ui.world.player.hp=0,f=>f.ui.world.skills_snapshot_complete=false,f=>f.ui.world.pets_snapshot_complete=false,f=>f.win.storageUI={busy:true}];
  for(const edit of edits){const f=executionFixture();edit(f);f.ui.previewExecution();await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.node('confirm').disabled,true)}
  const f=fixture({...opened(),result:result(50)});assert.equal(f.node('window').hidden,false);assert.equal(f.node('execute').disabled,true);
 });
 await check('explicit preview discloses loss and exact provided fee, cancel sends zero requests',async()=>{
  const f=executionFixture(),before=copy(f.ui.world);await f.ui.confirm();assert.equal(f.calls.length,0);f.node('execute').onclick();
  assert.match(f.node('execution-preview').textContent,/3210 GP/);assert.match(f.node('execution-preview').textContent,/5000 GP/);assert.match(f.node('execution-preview').textContent,/两只原宠被新宠替换/);assert.match(f.node('execution-preview').textContent,/失败仍扣费.*降级、死亡或消失/);assert.match(f.node('execution-preview').textContent,/<img/);
  f.node('cancel-execution').onclick();assert.equal(f.ui.executionChoice,null);assert.equal(f.calls.length,0);assert.deepEqual(copy(f.ui.world),before);assert.match(f.node('execution-status').textContent,/未发送合成请求/);
 });
 await check('execute freezes exact sources/query/service/profile and one request, never locally changes assets',async()=>{
  const f=executionFixture(),before=copy(f.ui.world);f.ui.previewExecution();const p=f.ui.confirm(),call=f.calls[0];await f.ui.confirm();f.ui.cancelExecution();assert.equal(f.calls.length,1);
  assert.equal(call.path,'/api/pets/synthesis/execute');assert.deepEqual(copy(call.body),{epoch:3,request_id:'request-1',expected_service:service(),expected_query:result(50),main_slot:0,sub_slot:1,expected_main:before.pets['1:0'],expected_sub:before.pets['1:1'],expected_fee:3210,expected_gold:5000,expected_profile:'trusted-recipe'});
  assert.match(f.node('execution-status').textContent,/发送后不能撤销/);assert.equal(f.node('cancel-execution').disabled,true);
  f.receipt(f.op('confirmed'));call.resolve({status:'pending'});await p;assert.equal(f.refreshes,0);assert.equal(f.ui.busy,false);assert.deepEqual(copy(f.ui.world),before);
  f.ui.previewExecution();await f.ui.confirm();assert.equal(f.calls.length,1);assert.equal(f.node('execute').disabled,true);
 });
 await check('full source, query, candidate, gold, service, epoch and stream changes revoke unsent preview',async()=>{
  const edits=[f=>f.ui.world.pets['1:0'].stats[0]++,f=>f.ui.world.pets['1:1'].origin.raw_hash='new',f=>f.ui.flow.result.base_rate++,f=>f.ui.flow.candidate.fee++,f=>f.ui.flow.candidate.profile_id='other',f=>f.ui.world.player.gold++,f=>f.ui.flow.service.revision++,f=>f.live.epoch++,f=>f.live.generation++,f=>delete f.ui.world.entities['5:7']];
  for(const edit of edits){const f=executionFixture();f.ui.previewExecution();edit(f);await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.executionChoice,null)}
 });
 await check('only authoritative receipts distinguish success, random failure, rejection and unknown',async()=>{
  for(const [status,outcome,pattern] of [['confirmed','success',/确认合成成功.*3210 GP/],['confirmed','failure',/随机合成失败，仍扣除 3210 GP/],['rejected',undefined,/拒绝.*不是随机/],['conflict',undefined,/证据存在冲突/],['unconfirmed',undefined,/结果未确认/]]){
   const f=executionFixture();f.ui.previewExecution();const p=f.ui.confirm();const op=f.op(status,outcome?{outcome}:{});f.receipt(op);f.calls[0].reject(Object.assign(Error('late'),{serverRejected:true}));await p;
   assert.match(f.node('execution-status').textContent,pattern);assert.equal(f.ui.busy,['conflict','unconfirmed'].includes(status));assert.equal(f.refreshes,0);
   f.receipt(f.op('pending'));f.receipt(f.op('confirmed',{outcome:outcome==='success'?'failure':'success'}));assert.deepEqual(copy(f.ui.operation),op);
  }
  const f=executionFixture();f.ui.previewExecution();const p=f.ui.confirm();f.calls[0].resolve(f.op('confirmed'));await p;assert.equal(f.ui.operation,null);assert.equal(f.ui.busy,true);assert.equal(f.refreshes,1);assert.doesNotMatch(f.node('execution-status').textContent,/确认合成成功/);
 });
 await check('show lost pets only for two matched removals on a confirmed random failure',async()=>{
  const evidence={status:'confirmed',gold_observed:true,new_pet:null,result:{outcome:'random_failure'},
   source_effects:[{kind:'removed',slot:0},{kind:'removed',slot:1}]};
  const render=patch=>{
   const f=executionFixture();f.receipt(f.op('confirmed',{outcome:'failure',evidence:{...evidence,...patch}}));
   assert.equal(f.calls.length,0);return f.node('execution-status').textContent;
  };
  assert.match(render({}),/口袋 0.*口袋 1.*均已消失，未获得新宠/);
  for(const patch of [{gold_observed:false},{new_pet:{}},{status:'pending'},{result:{outcome:'success'}},
    {source_effects:evidence.source_effects.slice(1)},{source_effects:evidence.source_effects.slice().reverse()}]){
   assert.doesNotMatch(render(patch),/均已消失/);
  }
 });
 await check('receipt identity, prior session and unknown confirmed outcome cannot impersonate the sent operation',async()=>{
  const f=executionFixture();f.ui.previewExecution();const p=f.ui.confirm();
  for(const patch of [{request_id:'other'},{epoch:2},{main_slot:2},{fee:1},{gold_before:6000},{prior_session:true},{outcome:'unknown'}])f.receipt(f.op('confirmed',patch));
  assert.equal(f.ui.operation,null);f.receipt(f.op());f.ui.world.player.gold=1790;delete f.ui.world.pets['1:0'];f.ui.event({type:'owner_pets',epoch:3});assert.equal(f.ui.operation.status,'pending');
  f.calls[0].resolve({status:'received'});await p;assert.equal(f.ui.busy,true);assert.equal(f.calls.length,1);
 });
 await check('same-epoch snapshot resolves exact local receipt before displaying another tab current pending',async()=>{
  const f=executionFixture();f.ui.previewExecution();const p=f.ui.confirm();const own=f.op('confirmed'),other=f.op('pending',{request_id:'other-tab'}),s=f.executionSnapshot();
  s.pet_synthesis_operation=own;s.pet_synthesis_operations=[own,other];f.live.generation++;f.ui.sync(s);assert.equal(f.ui.operation.request_id,'other-tab');assert.equal(f.ui.operation.status,'pending');assert.equal(f.ui.busy,true);
  f.calls[0].reject(Error('late'));await p;assert.equal(f.refreshes,0);assert.equal(f.ui.operation.request_id,'other-tab');assert.equal(f.calls.length,1);
  const g=executionFixture();g.receipt(g.op('conflict',{request_id:'old'}));const next=g.executionSnapshot();next.pet_synthesis_operation=g.op('conflict',{request_id:'old'});next.pet_synthesis_operations=[g.op('conflict',{request_id:'old'}),g.op('pending',{request_id:'new'})];g.ui.sync(next);assert.equal(g.ui.operation.request_id,'new');assert.match(g.node('execution-status').textContent,/等待服务器完整确认/);
 });
 await check('unresolved local request stays locked through same-epoch refresh and unrelated history',async()=>{
  const f=executionFixture();f.ui.previewExecution();const p=f.ui.confirm();const s=f.executionSnapshot();s.pet_synthesis_operation=f.op('confirmed',{request_id:'unrelated'});f.live.generation++;f.ui.sync(s);assert.equal(f.ui.operation,null);assert.equal(f.ui.busy,true);f.ui.previewExecution();await f.ui.confirm();assert.equal(f.calls.length,1);
  f.calls[0].resolve({status:'received'});await p;assert.equal(f.refreshes,1);assert.equal(f.ui.busy,true);
 });
 await check('network error refreshes once without replay; explicit pre-submit rejection permits a fresh query',async()=>{
  const f=executionFixture();f.ui.previewExecution();const p=f.ui.confirm();f.calls[0].reject(Error('lost'));await p;assert.equal(f.refreshes,1);assert.equal(f.ui.busy,true);f.ui.previewExecution();await f.ui.confirm();assert.equal(f.calls.length,1);
  const g=executionFixture();g.ui.previewExecution();const q=g.ui.confirm();g.calls[0].reject(Object.assign(Error('stale query'),{serverRejected:true}));await q;assert.equal(g.ui.busy,false);assert.equal(g.refreshes,0);assert.match(g.node('execution-status').textContent,/网关未提交合成/);assert.equal(g.calls.length,1);
 });
 await check('offline clears local flight for logout but old response cannot contaminate new entry history',async()=>{
  const f=executionFixture();f.ui.previewExecution();const p=f.ui.confirm(),old=f.op('unconfirmed');f.live.ready=false;f.ui.event({type:'phase',phase:'offline',epoch:3});assert.equal(f.ui.busy,false);
  f.live.epoch++;f.live.generation++;f.live.ready=true;const s=f.snapshot(empty());s.pet_synthesis_operation={...old,prior_session:true};s.pet_synthesis_operations=[];f.ui.sync(s);f.calls[0].reject(Error('old response'));await p;
  assert.equal(f.ui.operation,null);assert.equal(f.ui.busy,false);assert.match(f.node('execution-status').textContent,/上次操作记录.*结果未确认.*此记录不确认当前资产/);assert.equal(f.refreshes,0);assert.equal(f.calls.length,1);
  f.receipt({...old,epoch:4,status:'confirmed',outcome:'success',prior_session:true});assert.equal(f.ui.operation,null);
 });
 await check('ready=false production hydration restores execution candidate and receipt without preview or POST',async()=>{
  for(const status of ['pending','confirmed','unconfirmed']){
   const f=executionFixture();f.context.performance={now:()=>0};f.context.fetch=()=>{throw Error('No request during hydration')};vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),f.context);
   const s=f.executionSnapshot();s.pet_synthesis_operation=f.op(status);s.pet_synthesis_operations=[s.pet_synthesis_operation];s.phase='online';s.ready=true;s.mode='standalone';s.latest=[];s.metrics=[];s.world.clock={source:'map_entry',server_tick:1,received_ms:0};
   const c=new f.win.LiveConnection(async state=>{assert.equal(c.ready,false);f.ui.sync(state);assert.equal(f.node('confirm').disabled,true)},()=>{},()=>{},e=>f.ui.event(e));f.ui.v.live=c;await c.sync(s,c.generation);
   assert.equal(f.ui.operation.status,status);assert.equal(f.ui.executionChoice,null);assert.equal(f.node('confirm').disabled,true);assert.equal(f.node('execute').disabled,status!=='confirmed');assert.equal(f.calls.length,0);
  }
 });
 await check('closing pending execution hides only the service and never releases the operation lock',async()=>{
  const f=executionFixture();f.ui.previewExecution();const p=f.ui.confirm();f.receipt(f.op());const close=f.ui.close();assert.equal(f.calls[1].path,'/api/pets/synthesis/close');assert.equal(f.node('window').hidden,true);assert.match(f.node('execution-status').textContent,/发送后不能撤销/);
  f.event({...empty(),revision:5});f.calls[1].resolve({status:'closed'});f.calls[0].resolve({status:'pending'});await Promise.all([p,close]);assert.equal(f.ui.busy,true);assert.equal(f.calls.length,2);
  f.receipt(f.op('confirmed',{outcome:'failure'}));assert.equal(f.ui.busy,false);assert.match(f.node('execution-status').textContent,/随机合成失败/);
 });

 await check('snapshot current pending outranks prior-session history and terminal retained in this tab',async()=>{
  const f=executionFixture(),s=f.executionSnapshot();s.pet_synthesis_operation=f.op('unconfirmed',{epoch:2,prior_session:true,request_id:'past'});s.pet_synthesis_operations=[f.op('pending',{request_id:'current'})];f.ui.sync(s);
  assert.equal(f.ui.operation.request_id,'current');assert.equal(f.ui.previousOperation.request_id,'past');assert.doesNotMatch(f.node('execution-status').textContent,/上次操作记录/);assert.equal(f.ui.busy,true);assert.equal(f.calls.length,0);
  const g=executionFixture();g.receipt(g.op('unconfirmed',{request_id:'old'}));const next=g.executionSnapshot();next.pet_synthesis_operation=g.op('pending',{request_id:'latest'});g.ui.sync(next);assert.equal(g.ui.operation.request_id,'latest');assert.equal(g.ui.busy,true);
 });
 await check('execution network refresh using actual phase-reset shape does not repeat synchronization',async()=>{
  const f=executionFixture();let count=0;f.live.refresh=()=>{count++;f.live.generation++;f.live.ready=false;f.ui.event({type:'phase',phase:'reconnecting',epoch:3});return Promise.resolve()};
  f.ui.previewExecution();const p=f.ui.confirm();f.calls[0].reject(Error('lost'));await p;assert.equal(count,1);assert.equal(f.calls.length,1);
  const s=f.snapshot(empty());s.pet_synthesis_operation=f.op('unconfirmed');s.pet_synthesis_operations=[s.pet_synthesis_operation];f.live.ready=true;f.ui.sync(s);assert.equal(f.ui.operation.status,'unconfirmed');assert.equal(f.ui.busy,true);assert.equal(count,1);assert.equal(f.calls.length,1);
 });
 console.log(`${groups} synthesis UI groups passed; offline synthetic transport only.`);
})().catch(e=>{console.error(e);process.exitCode=1});
