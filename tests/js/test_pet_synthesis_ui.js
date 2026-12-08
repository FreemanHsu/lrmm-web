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
let groups=0;async function check(name,run){await run();groups++;console.log('PASS '+name)}
(async()=>{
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
  for(const edit of [f=>f.ui.world.pets['1:0'].variant=1,f=>f.ui.world.pets['1:0'].stats_current=false,f=>f.ui.world.pets['1:0'].equipment_slots=3,f=>f.ui.world.pets['1:0'].equipment_items[0]=3,f=>f.ui.world.pets['1:0'].provenance='revive',f=>f.ui.world.pets['1:0'].stats=[],f=>f.ui.world.pets['1:0'].origin.record_hex='00',f=>f.ui.world.pets_snapshot_complete=false,f=>f.ui.world.inventory.equipment={'0':{}},f=>f.win.petReviveUI={busy:true}]){
   const f=fixture();edit(f);f.pair();await f.ui.query();assert.equal(f.calls.length,0);
  }
 });
 await check('malformed state fails closed and old phase cannot clear a new epoch',async()=>{
  const f=fixture();f.event({...opened(),result:{...result(),effective_rate:256},revision:2});assert.equal(f.ui.busy,true);assert.equal(f.node('window').hidden,true);
  const g=fixture();g.pair();g.ui.event({type:'phase',epoch:2,phase:'reconnecting'});assert.equal(g.node('main').value,'0');g.ui.event({type:'phase',epoch:3,phase:'reconnecting'});assert.equal(g.node('main').value,'');assert.equal(g.calls.length,0);
 });
 await check('shared transport blocks other panels, allows exit/recovery, epoch isolates SSE',async()=>{
  const fetched=[],events=[],win={petSynthesisUI:{busy:true}};
  const context=vm.createContext({window:win,fetch:async(path)=>{fetched.push(path);return {ok:true,json:async()=>({status:'received'})}},performance:{now:()=>0}});
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);
  const c=new win.LiveConnection(()=>{},()=>{},()=>{},e=>events.push(e));
  const world=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8'),gate=world.match(/live\.beforePost=\(path\)=>\{[\s\S]*?\n\};/g);assert.equal(gate.length,1);context.live=c;vm.runInContext(gate[0],context);
  for(const path of ['/api/move','/api/shop/buy','/api/pets/revive/one','/api/inventory/transfer'])await assert.rejects(c.post(path,{}),e=>e.serverRejected===true);
  assert.equal(fetched.length,0);
  for(const path of ['/api/logout','/api/resync','/api/fault','/api/pets/synthesis/open','/api/pets/synthesis/query','/api/pets/synthesis/close'])await c.post(path,{});
  assert.equal(fetched.length,6);win.petSynthesisUI.busy=false;await c.post('/api/move',{});assert.equal(fetched.length,7);
  c.epoch=3;c.ready=true;await c.event({type:'pet_synthesis_service',epoch:2,id:1,state:opened()});assert.equal(events.length,0);
  await c.event({type:'pet_synthesis_service',epoch:3,id:2,state:opened()});assert.equal(events.length,1);
 });
 await check('offline releases hung HTTP ownership for logout/login and isolates its late response',async()=>{
  const f=fixture();f.pair();const old=f.ui.query(),closed=f.ui.close();assert.equal(f.ui.busy,true);
  f.live.ready=false;f.ui.event({type:'phase',phase:'offline',epoch:3});assert.equal(f.ui.busy,false);
  const fetched=[],win={petSynthesisUI:f.ui},context=vm.createContext({window:win,fetch:async(path)=>{fetched.push(path);return {ok:true,json:async()=>({})}},performance:{now:()=>0}});
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);const c=new win.LiveConnection(()=>{},()=>{},()=>{});context.live=c;
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/world-player.js','utf8').match(/live\.beforePost=\(path\)=>\{[\s\S]*?\n\};/)[0],context);
  await c.post('/api/logout',{});await c.post('/api/login',{});assert.deepEqual(fetched,['/api/logout','/api/login']);
  f.live.epoch++;f.live.generation++;f.live.ready=true;f.ui.sync(f.snapshot({...opened(),result:result(50)}));
  f.calls[0].reject(Error('late'));f.calls[1].reject(Error('late close'));await Promise.all([old,closed]);assert.equal(f.ui.busy,false);assert.match(f.node('result').textContent,/50%/);assert.equal(f.refreshes,0);
 });
 await check('selected NPC replacement clears the stale selection',async()=>{
  const f=fixture(empty());f.selectNPC();f.ui.capabilities[16]={open:true,query:true,read_only:true,map:'057',name:'合成助手'};f.ui.world.entities['5:7'].resource=16;f.ui.event({type:'entity',epoch:3});assert.equal(f.node('list').value,'');assert.equal(f.node('open').disabled,true);await f.ui.open();assert.equal(f.calls.length,0);
 });
 await check('production wiring has one module, sync/event/clear and no execute route',async()=>{
  const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8'),world=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8'),source=fs.readFileSync(__dirname+'/../../web/pet-synthesis-ui.js','utf8');
  assert.equal((html.match(/src="pet-synthesis-ui.js"/g)||[]).length,1);assert.match(html,/查询不消耗宠物或金币；合成执行暂未开放/);
  for(const method of ['sync','event','clear'])assert.match(world,new RegExp('petSynthesisUI\\?\\.'+method+'\\('));
  assert.match(world,/window.petSynthesisUI=new window.PetSynthesisUI/);assert.match(world,/window.petReviveUI,window.petSynthesisUI,/);
  assert.doesNotMatch(source,/synthesis\/(execute|one)|0x[aA]0|Math\.random|innerHTML/);
 });
 console.log(`${groups} synthesis UI groups passed; offline synthetic transport only.`);
})().catch(e=>{console.error(e);process.exitCode=1});
