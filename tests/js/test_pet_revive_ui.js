const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element{constructor(){this.children=[];this.textContent='';this.disabled=false;this.hidden=false}replaceChildren(...nodes){this.children=nodes}set innerHTML(v){throw Error('Unsafe HTML')}}
const empty=()=>({service:null,pending:null,uncertain:false});
const service=id=>({service:'pet_revive',npc:7,resource:28,mode:0,tax_ratio_raw:125,revision:1,request_id:id});
const pending=(id,closed=false)=>({npc:7,resource:28,mode:0,status:'pending',request_id:id,closed});
function fixture(){
 const nodes=new Map(),calls=[];let refreshes=0,id=0;
 const document={getElementById(k){if(!nodes.has(k))nodes.set(k,new Element);return nodes.get(k)},createElement(){return new Element}};
 const win={},context=vm.createContext({window:win,document,crypto:{randomUUID:()=>`id-${++id}`}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-revive-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,pending:new Set,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}))},refresh(){refreshes++;return Promise.resolve()}};
 const world=()=>({map:'057',entities:{'5:7':{key:'5:7',id:7,kind:5,resource:28,cell:[119,108]}},player:{},pets:{}});
 const snapshot=(flow=empty())=>({epoch:live.epoch,world:world(),pet_revive_capabilities:{28:{open:true,map:'057',name:'恢复宠物'}},pet_revive_service:flow});
 const ui=new win.PetReviveUI({live});ui.sync(snapshot());
 const node=x=>nodes.get('pet-revive-'+x),select=()=>node('list').onchange({target:{value:'5:7'}});
 const event=flow=>ui.event({type:'pet_revive_service',epoch:live.epoch,state:flow});
 return {ui,live,node,select,event,snapshot,calls,win,get refreshes(){return refreshes}};
}
let groups=0;async function check(name,run){await run();groups++;console.log('PASS '+name)}
(async()=>{
 await check('normal service query preserves raw rate and never submits revival',async()=>{
  const f=fixture();f.select();assert.equal(f.calls.length,0);assert.equal(f.node('open').disabled,false);
  const task=f.ui.open();assert.equal(f.calls[0].path,'/api/pets/revive/open');
  assert.deepEqual(JSON.parse(JSON.stringify(f.calls[0].body)),{epoch:3,request_id:'id-1',npc_key:'5:7',expected_resource:28});
  f.event({...empty(),service:service('id-1')});assert.equal(f.node('window').hidden,false);assert.match(f.node('tax').textContent,/125%/);
  f.calls[0].resolve({status:'received'});await task;assert.equal(f.calls.length,1);
  const close=f.ui.close();assert.equal(f.node('window').hidden,true);assert.equal(f.calls[1].path,'/api/pets/revive/close');
  f.event(empty());f.calls[1].resolve({closed:true});await close;assert.equal(f.calls.length,2);
 });
 await check('pending close holds request and late reply stays hidden',async()=>{
  const f=fixture();f.select();const a=f.ui.open();f.event({...empty(),pending:pending('id-1')});
  const c=f.ui.close();f.event({...empty(),pending:pending('id-1',true)});
  assert.equal(f.node('open').disabled,true);f.event({...empty(),service:service('id-1')});
  assert.equal(f.node('window').hidden,true);f.calls[0].resolve({status:'received'});f.calls[1].resolve({closed:true});await Promise.all([a,c]);
  assert.equal(f.calls.length,2);assert.equal(f.node('status').textContent,'窗口已关闭；先前查询已结束。');
 });
 await check('received SSE wins over late HTTP error',async()=>{
  const f=fixture();f.select();const p=f.ui.open();f.event({...empty(),service:service('id-1')});
  f.calls[0].reject(Error('late'));await p;assert.equal(f.node('window').hidden,false);assert.equal(f.refreshes,0);
 });
 await check('unknown HTTP refreshes state without resending',async()=>{
  const f=fixture();f.select();const p=f.ui.open();f.calls[0].reject(Error('lost'));await p;
  assert.equal(f.calls.length,1);assert.equal(f.refreshes,1);assert.equal(f.node('open').disabled,true);
 });
 await check('same epoch snapshot keeps in-flight guard until HTTP resolves',async()=>{
  const f=fixture();f.select();const p=f.ui.open();f.live.generation++;f.ui.sync(f.snapshot());f.select();await f.ui.open();
  assert.equal(f.calls.length,1);assert.equal(f.node('open').disabled,true);
  f.calls[0].resolve({status:'pending'});await p;assert.equal(f.refreshes,1);
 });
 await check('old epoch HTTP and SSE cannot change new service',async()=>{
  const f=fixture();f.select();const old=f.ui.open();f.live.epoch++;f.live.generation++;f.ui.sync(f.snapshot({...empty(),service:service('fresh')}));
  const before=f.node('status').textContent;f.ui.event({type:'pet_revive_service',epoch:3,state:{...empty(),uncertain:true}});
  f.calls[0].reject(Error('old'));await old;assert.equal(f.node('status').textContent,before);assert.equal(f.node('window').hidden,false);assert.equal(f.refreshes,0);
 });
 await check('late close failure does not reopen or hide replacement service',async()=>{
  const f=fixture();f.ui.sync(f.snapshot({...empty(),service:service('a')}));const p=f.ui.close();
  f.event({...empty(),service:service('b')});f.calls[0].reject(Object.assign(Error('old close'),{serverRejected:true}));await p;
  assert.equal(f.node('window').hidden,false);assert.equal(f.ui.flow.service.request_id,'b');
 });
 await check('missing policy, wrong map, wrong entity and malformed tax stay closed',async()=>{
  for(const mutate of [s=>s.pet_revive_capabilities={},s=>s.world.map='130',s=>s.world.entities['5:7'].kind=3,s=>s.world.entities['5:7'].resource=1348]){
   const f=fixture(),s=f.snapshot();mutate(s);f.ui.sync(s);f.select();await f.ui.open();assert.equal(f.calls.length,0);
  }
  for(const bad of [-1,256,true,'100',NaN]){
   const f=fixture();f.event({...empty(),service:{...service('a'),tax_ratio_raw:bad}});assert.equal(f.node('window').hidden,true);assert.equal(f.node('open').disabled,true);
  }
 });
 await check('current entity removal invalidates visible service without request',async()=>{
  const f=fixture();f.ui.sync(f.snapshot({...empty(),service:service('a')}));assert.equal(f.node('window').hidden,false);
  delete f.ui.world.entities['5:7'];f.ui.event({type:'entity_removed',epoch:3,key:'5:7'});assert.equal(f.node('window').hidden,true);assert.equal(f.calls.length,0);
 });
 await check('service state copies and external action locks are preserved',async()=>{
  const f=fixture(),flow={...empty(),service:service('a')};f.event(flow);flow.service.tax_ratio_raw=1;assert.equal(f.ui.flow.service.tax_ratio_raw,125);
  f.win.petUI={busy:true};f.select();await f.ui.open();assert.equal(f.calls.length,0);
  f.win.petUI.busy=false;f.event({...empty(),uncertain:true});f.select();await f.ui.open();assert.equal(f.calls.length,0);
 });
 console.log(`${groups} revive UI groups passed; synthetic transport only.`);
})().catch(e=>{console.error(e);process.exitCode=1});
