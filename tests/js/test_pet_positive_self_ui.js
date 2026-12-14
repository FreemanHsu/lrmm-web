'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...nodes){this.children=nodes}set innerHTML(_){throw Error('unsafe HTML')}}
const stats=(hp=40,mp=60)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,120,200];
const caster=slot=>({slot,generation:slot+7,resource:278,level:35});
const profile=c=>({profile_id:'own-pet18-level3-self-v1',skill:18,level:3,resource:278,pet_level:35,pet_generation:c.generation,mp_cost:16,max_distance:8,cooldown_ms:5000,effect:5,target:'owner'});
const caps=()=>({casters:[0,1,2].map(slot=>({caster:caster(slot),profile:profile(caster(slot)),cooldown_until:0})),self_casters:[0,1,2].map(slot=>({caster:caster(slot),profile:{...profile(caster(slot)),profile_id:'own-pet18-level3-self-pet-v1',target:'self_pet'},cooldown_until:0}))});
const target=()=>({kind:3,id:22,entry_generation:7});
const state=()=>({epoch:3,entry_generation:7,ready:true,last_event_id:5,pet_positive_capabilities:caps(),pet_positive_operation:null,world:{map:'057',player:{entity_id:22,hp:40,max_hp:120,status:0,stats:stats(40,0)},pets_snapshot_complete:true,skills_snapshot_complete:true,skill_cooldown_until:99999999,pets:Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{...caster(slot),storage:0,variant:0,stats_current:true,name:'宠物 <img>',hp:40,max_hp:120,status:0,stats:stats()}])),skill_effects:{epoch:3,kind:3,entity:22,complete:true,effects:[],known_absent:[]}}});
const receipt=(body,status='pending',patch={})=>({kind:'pet_positive',request_id:body.request_id,epoch:body.epoch,skill:18,level:3,caster:copy(body.caster),target:copy(body.target),expected:{mp:60,cost:16,effect:5},status,mp_observed:['confirmed','resisted'].includes(status),result_observed:!['pending','unconfirmed'].includes(status),effect_observed:status==='confirmed',raw_result:({confirmed:1,resisted:14,failed:0,rejected:4}[status]??null),started_ms:100.25,write_started_ms:100.5,cooldown_until:5100.5,...patch});
function setup(s=state(),withTarget=true){
 const nodes=new Map([...(withTarget?['target']:[]),'caster','select','confirm','cancel','preview','status'].map(k=>['pet-positive-'+k,new Element])),calls=[];let counter=0,id=5,refreshes=0,shared='',now=100.5;
 if(withTarget)nodes.get('pet-positive-target').replaceChildren(...['owner','self_pet'].map(value=>Object.assign(new Element,{value})));
 const doc={createElement:()=>new Element,getElementById:key=>{assert.ok(nodes.has(key),key);return nodes.get(key)}};
 const context=vm.createContext({window:{},crypto:{randomUUID:()=>'pet-positive-'+(++counter)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-positive-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,position_valid:true,cell:[100+slot,100],target:[100+slot,100],motion_revision:0}])),bridgeNow:()=>now};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,petPositiveGate:()=>shared},ui=new context.window.PetPositiveUI(view,doc);ui.hydrate(s);
 return {ui,live,view,calls,node:key=>nodes.get('pet-positive-'+key),event:(op,extra={},stream=live.generation)=>ui.onEvent({type:'pet_positive_operation',epoch:live.epoch,id:++id,operation:op,...extra},stream),stateEvent:(cap,op=null)=>ui.onEvent({type:'pet_positive_state',epoch:live.epoch,id:++id,capabilities:cap,operation:op}),get refreshes(){return refreshes},set shared(x){shared=x},set now(x){now=x},set uuid(x){context.crypto.randomUUID=()=>x}};
}

const selfReceipt=(body,status='pending',patch={})=>receipt(body,status,{kind:'pet_positive_self',effect_observed:false,mp_observed:['result_observed','resisted'].includes(status),result_observed:!['pending','unconfirmed'].includes(status),raw_result:({result_observed:1,resisted:14,failed:0,rejected:4}[status]??null),...patch});
const choose=x=>{x.node('target').value='self_pet';x.node('target').onchange();return x};
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('normal selector switches target, invalidates previews and cancel sends zero requests',async()=>{
 const x=setup(),before=copy(x.ui.world);assert.equal(x.ui.targetMode,'owner');x.node('select').onclick();assert.equal(x.ui.preview.target.kind,3);
 choose(x);assert.equal(x.ui.preview,null);assert.equal(x.node('confirm').disabled,true);
 for(let slot=0;slot<3;slot++){
  x.node('caster').value=String(slot);x.node('caster').onchange();x.node('select').onclick();
  assert.deepEqual(copy(x.ui.preview.target),{kind:slot,id:22,entry_generation:7,generation:slot+7});
  assert.match(x.node('preview').textContent,/施法宠自己.*16 MP/);x.node('cancel').onclick();await x.ui.confirm();
 }
 x.ui.select();x.ui.selectTarget('owner');assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
 for(const bad of [null,true,0,'self','another_pet'])assert.equal(x.ui.selectTarget(bad),false);
});
test('old control-less page stays owner-only; self requires explicit validated capability',()=>{
 const legacy=state();delete legacy.pet_positive_capabilities.self_casters;
 const x=setup(legacy,false);assert.equal(x.ui.selectTarget('self_pet'),false);assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.target.kind,3);
 const y=choose(setup(legacy));assert.equal(y.ui.select(),false);assert.equal(y.node('target').children[1].disabled,true);
 const edits=[s=>s.pet_positive_capabilities.self_casters=null,s=>s.pet_positive_capabilities.self_casters={},s=>s.pet_positive_capabilities.self_casters.push(s.pet_positive_capabilities.self_casters[0]),s=>s.pet_positive_capabilities.self_casters[0].profile=profile(caster(0)),s=>s.pet_positive_capabilities.self_casters[0].profile.extra=1,s=>s.pet_positive_capabilities.self_casters[0].caster.generation=true,s=>s.pet_positive_capabilities.self_casters[0].cooldown_until=true];
 for(const key of Object.keys(caps().self_casters[0].profile))edits.push(s=>s.pet_positive_capabilities.self_casters[0].profile[key]=true);
 for(const edit of edits){const s=state();edit(s);assert.equal(choose(setup(s)).ui.select(),false)}
 const onlySelf=state();onlySelf.pet_positive_capabilities.casters=[];assert.equal(choose(setup(onlySelf)).ui.select(),true);
});
test('owner effects and owner distance cannot invent pet effect state; owner gate unchanged',()=>{
 for(const effect of [null,{epoch:3,kind:3,entity:22,complete:false,effects:[],known_absent:[]},{epoch:3,kind:3,entity:22,complete:true,effects:[{skill:18,effect:5}],known_absent:[]}]){
  const s=state();s.world.skill_effects=effect;const x=setup(s);assert.equal(x.ui.select(),false);choose(x);assert.equal(x.ui.select(),true);assert.match(x.node('status').textContent,/施法宠当前效果状态未知/);assert.doesNotMatch(x.node('status').textContent,/当前记录本人/);
 }
 const x=setup();Object.assign(x.live.motion.get(1),{cell:[130,130],target:[130,130]});assert.equal(x.ui.select(),false);choose(x);assert.equal(x.ui.select(),true);
});
test('self freezes identity, generation, entry, positions, MP, profile and shared gate',async()=>{
 const edits=[x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].resource++,x=>delete x.ui.world.pets['0:0'],x=>x.ui.world.pets['0:0'].variant=1,x=>x.ui.world.pets['0:0'].stats_current=false,x=>x.ui.world.pets['0:0'].stats[11]++,x=>x.ui.world.player.entity_id++,x=>x.ui.entry++,x=>x.live.generation++,x=>x.live.epoch++,x=>x.live.ready=false,x=>x.ui.capabilities.self_casters[0].profile.target='owner',x=>x.ui.capabilities.self_casters=[],x=>Object.assign(x.live.motion.get(1),{cell:[102,100],target:[102,100]}),x=>x.live.motion.get(0).position_valid=false,x=>x.live.pending.add(1),x=>x.ui.world.combat={target:'4:1'},x=>x.shared='other skill busy'];
 for(const edit of edits){const x=choose(setup());assert.equal(x.ui.select(),true);edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
});
test('all slots submit one exact self request and lock target/caster until complete',async()=>{
 for(let slot=0;slot<3;slot++){
  const x=choose(setup());x.ui.selectCaster(slot);x.node('select').onclick();const p=x.node('confirm').onclick(),r=x.calls[0];
  assert.deepEqual(r.body,{epoch:3,request_id:'pet-positive-1',caster:caster(slot),target:{kind:slot,id:22,entry_generation:7,generation:slot+7},expected:{skill:18,level:3,mp_cost:16}});
  assert.equal(x.node('target').disabled,true);assert.equal(x.node('caster').disabled,true);assert.equal(x.ui.selectTarget('owner'),false);assert.equal(x.ui.selectCaster((slot+1)%3),false);await x.ui.confirm();x.ui.cancel();assert.equal(x.calls.length,1);
  x.event(selfReceipt(r.body,'result_observed'));r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.node('target').disabled,false);assert.equal(x.ui.operation.effect_observed,false);
 }
});
test('both evidence orders need matching success and MP; owner45/world state never supplements receipt',async()=>{
 for(const first of ['mp_observed','result_observed']){
  const x=choose(setup()),before=copy(x.ui.world);x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=selfReceipt(r.body);op[first]=true;if(first==='result_observed')op.raw_result=1;x.event(copy(op));assert.equal(x.ui.busy,true);
  x.ui.world.skill_effects.effects=[{skill:18,effect:5}];x.ui.paint();assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.operation.effect_observed,false);
  x.event({...op,status:'result_observed',mp_observed:true,result_observed:true,raw_result:1});r.resolve({});await p;
  assert.equal(x.ui.operation.status,'result_observed');assert.match(x.node('status').textContent,/成功结果.*16 MP.*效果状态未知/);assert.doesNotMatch(x.node('status').textContent,/本人效果开始|6 秒|6000/);
  x.ui.world.skill_effects.effects=[];assert.deepEqual(copy(x.ui.world),before);x.now=99999999;x.ui.paint();assert.match(x.node('status').textContent,/效果状态未知/);
 }
});
test('replacing a pet during a self cast cannot transfer a late success to that slot',async()=>{
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 x.event(selfReceipt(r.body));x.ui.world.pets['0:0'].generation++;
 x.event(selfReceipt(r.body,'result_observed'));
 assert.equal(x.ui.operation.status,'pending');assert(x.ui.busy);
 x.event(selfReceipt(r.body,'unconfirmed'));r.resolve({});await p;
 assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.calls.length,1);
 assert.equal(x.refreshes,1);assert.match(x.node('status').textContent,/原出战槽/);
});
test('an end notice describes a slot only, never changes receipt or cooldown',async()=>{
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 const end={type:'pet_effect_end',entry_generation:7,owner_id:22,slot:0,pet_generation:7,skill:18,effect:5};
 const label=/收到出战槽 1 的遮蔽术结束通知/;
 x.event(selfReceipt(r.body));x.event(null,end);
 assert.doesNotMatch(x.node('status').textContent,label);assert(x.ui.busy);
 const op=selfReceipt(r.body,'result_observed');x.event(op);r.resolve({});await p;
 const before=copy(x.ui.world);
 for(const field of Object.keys(end).slice(1)){
  x.event(null,{...end,[field]:end[field]+1});
  assert.doesNotMatch(x.node('status').textContent,label);
 }
 x.event(null,end,0);assert.doesNotMatch(x.node('status').textContent,label);
 x.event(null,end);x.event(null,end);
 assert.match(x.node('status').textContent,label);
 assert.match(x.node('status').textContent,/效果状态未知/);
 assert.deepEqual(copy(x.ui.world),before);assert.deepEqual(copy(x.ui.operation),op);
 assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);
 x.ui.world.pets['0:0'].generation++;x.ui.paint();
 assert.doesNotMatch(x.node('status').textContent,label);
});
test('strict self receipt rejects other pet, stale generation, owner kind and malformed success',async()=>{
 const edits=[o=>o.kind='pet_positive',o=>o.status='confirmed',o=>o.effect_observed=true,o=>o.mp_observed=false,o=>o.result_observed=false,o=>o.raw_result=0,o=>o.raw_result=14,o=>o.target.kind=1,o=>o.target.kind=true,o=>o.target.id=0,o=>o.target.generation++,o=>o.target.generation=true,o=>delete o.target.generation,o=>o.target.entry_generation++,o=>o.target.extra=1,o=>o.caster.slot=1,o=>o.caster.generation++,o=>o.caster.resource++,o=>o.expected.cost=15,o=>o.write_started_ms=null,o=>o.cooldown_until++,o=>o.epoch++,o=>o.request_id='foreign'];
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=selfReceipt(r.body,'result_observed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(selfReceipt(r.body,'result_observed'));r.resolve({});await p;
});
test('self status matrix is strict for every raw result and evidence combination',()=>{
 const x=choose(setup()),body={epoch:3,request_id:'matrix',caster:caster(0),target:{kind:0,id:22,entry_generation:7,generation:7}};
 for(const status of ['pending','result_observed','confirmed','failed','rejected','resisted','unconfirmed'])for(let raw=0;raw<256;raw++)for(let bits=0;bits<8;bits++){
  const m=!!(bits&1),r=!!(bits&2),e=!!(bits&4),op=selfReceipt(body,status,{mp_observed:m,result_observed:r,effect_observed:e,raw_result:raw});
  const expected=!e&&r&&(status==='pending'?(raw===1&&!m||raw===14&&!m):status==='result_observed'?m&&raw===1:status==='failed'?!m&&raw===0:status==='rejected'?!m&&[2,4,6,9].includes(raw):status==='resisted'?m&&raw===14:status==='unconfirmed');
  x.ui.operation=null;x.ui.flight=null;assert.equal(x.ui.applyOperation(op),expected,`${status}/${raw}/${bits}`);
 }
});
test('all terminal states freeze and old HTTP cannot release uncertainty or resend',async()=>{
 for(const status of ['result_observed','failed','resisted','rejected','unconfirmed'])for(const error of [false,true]){
  const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(selfReceipt(r.body,status));x.event(selfReceipt(r.body));x.event(selfReceipt(r.body,'result_observed'));
  if(error)r.reject(Error('private'));else r.resolve(selfReceipt(r.body));await p;
  const s=state();s.pet_positive_operation=selfReceipt(r.body);x.ui.sync(s);assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status==='unconfirmed');assert.equal(x.refreshes,status==='unconfirmed'?1:0);assert.equal(x.calls.length,1);
  if(status==='unconfirmed'){assert.equal(x.ui.selectTarget('owner'),false);assert.equal(x.node('target').disabled,true)}
 }
});
test('HTTP-only success and unknown transport refresh once; safe rejection retires request',async()=>{
 for(const error of [false,true]){const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(error)r.reject(Error('private'));else r.resolve(selfReceipt(r.body,'result_observed'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.confirm();assert.equal(x.calls.length,1)}
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('private'),{serverRejected:true}));await p;x.event(selfReceipt(r.body,'result_observed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);
});
test('self/owner share cooldown and request ID exclusion across target switching',async()=>{
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(selfReceipt(r.body,'result_observed'));r.resolve({});await p;
 x.ui.selectTarget('owner');assert.equal(x.ui.select(),false);x.now=5100.5;assert.equal(x.ui.select(),true);x.uuid=r.body.request_id;await x.ui.confirm();assert.equal(x.calls.length,1);
 x.ui.select();x.uuid='owner-2';const q=x.ui.confirm(),a=x.calls[1];x.event(selfReceipt(r.body,'result_observed'));assert.equal(x.ui.operation,null);x.event(receipt(a.body,'confirmed'));a.resolve({});await q;assert.equal(x.ui.operation.status,'confirmed');x.ui.selectTarget('self_pet');assert.equal(x.ui.select(),true);
});
test('owner three-proof path survives explicit dual capabilities; self status cannot finish owner',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'pending',{mp_observed:true,result_observed:true,raw_result:1}));assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'result_observed',{mp_observed:true,result_observed:true,raw_result:1,effect_observed:false}));assert.equal(x.ui.operation.status,'pending');x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');
});
test('old stream, stale snapshot and new epoch history never replay or promote results',async()=>{
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.live.ready=false;x.ui.event({type:'phase',phase:'connecting'});assert.equal(x.ui.preview,null);assert.equal(x.ui.busy,true);
 x.live.ready=true;const s=state();s.last_event_id=20;x.ui.sync(s);x.event(selfReceipt(r.body,'result_observed'),{id:21},1);r.reject(Error('old'));await p;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);
 x.live.epoch=4;s.epoch=4;s.last_event_id=22;s.world.skill_effects.epoch=4;s.pet_positive_operation={...selfReceipt(r.body,'unconfirmed'),prior_session:true};x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.previous.status,'unconfirmed');assert.match(x.node('status').textContent,/新登录不会补记/);assert.equal(x.calls.length,1);
 const refreshed=setup(s);refreshed.live.epoch=4;refreshed.ui.sync(s);assert.equal(refreshed.calls.length,0);assert.equal(refreshed.ui.operation,null);
});
test('snapshot complete self result is display-only; capability withdrawal cancels unsent selection',()=>{
 const s=state(),body={epoch:3,request_id:'from-server',caster:caster(0),target:{kind:0,id:22,entry_generation:7,generation:7}};s.pet_positive_operation=selfReceipt(body,'result_observed');const x=setup(s);assert.equal(x.ui.operation.status,'result_observed');assert.equal(x.calls.length,0);
 choose(x);x.now=9999;x.ui.select();x.stateEvent({casters:caps().casters,self_casters:[]});assert.equal(x.ui.preview,null);assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} T1078 pet-positive self UI synthetic tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
