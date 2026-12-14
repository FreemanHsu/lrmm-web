'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...nodes){this.children=nodes}set innerHTML(_){throw Error('unsafe HTML')}}
const stats=(hp=40,mp=60)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,120,200];
const caster=slot=>({slot,generation:slot+7,resource:278,level:35});
const profile=c=>({profile_id:'own-pet18-level3-self-v1',skill:18,level:3,resource:278,pet_level:35,pet_generation:c.generation,mp_cost:16,max_distance:8,cooldown_ms:5000,effect:5,target:'owner'});
const caps=()=>({casters:[0,1,2].map(slot=>({caster:caster(slot),profile:profile(caster(slot)),cooldown_until:0}))});
const target=()=>({kind:3,id:22,entry_generation:7});
const state=()=>({epoch:3,entry_generation:7,ready:true,last_event_id:5,pet_positive_capabilities:caps(),pet_positive_operation:null,world:{map:'057',player:{entity_id:22,hp:40,max_hp:120,status:0,stats:stats(40,0)},pets_snapshot_complete:true,skills_snapshot_complete:true,skill_cooldown_until:99999999,pets:Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{...caster(slot),storage:0,variant:0,stats_current:true,name:'宠物 <img>',hp:40,max_hp:120,status:0,stats:stats()}])),skill_effects:{epoch:3,kind:3,entity:22,complete:true,effects:[],known_absent:[]}}});
const receipt=(body,status='pending',patch={})=>({kind:'pet_positive',request_id:body.request_id,epoch:body.epoch,skill:18,level:3,caster:copy(body.caster),target:copy(body.target),expected:{mp:60,cost:16,effect:5},status,mp_observed:['confirmed','resisted'].includes(status),result_observed:!['pending','unconfirmed'].includes(status),effect_observed:status==='confirmed',raw_result:({confirmed:1,resisted:14,failed:0,rejected:4}[status]??null),started_ms:100.25,write_started_ms:100.5,cooldown_until:5100.5,...patch});
function setup(s=state()){
 const nodes=new Map(['caster','select','confirm','cancel','preview','status'].map(k=>['pet-positive-'+k,new Element])),calls=[];let counter=0,id=5,refreshes=0,shared='',now=100.5;
 const doc={createElement:()=>new Element,getElementById:key=>{assert.ok(nodes.has(key),key);return nodes.get(key)}};
 const context=vm.createContext({window:{},crypto:{randomUUID:()=>'pet-positive-'+(++counter)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-positive-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,position_valid:true,cell:[100+slot,100],target:[100+slot,100],motion_revision:0}])),bridgeNow:()=>now};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,petPositiveGate:()=>shared},ui=new context.window.PetPositiveUI(view,doc);ui.hydrate(s);
 return {ui,live,view,calls,node:key=>nodes.get('pet-positive-'+key),event:(op,extra={},stream=live.generation)=>ui.onEvent({type:'pet_positive_operation',epoch:live.epoch,id:++id,operation:op,...extra},stream),stateEvent:(cap,op=null)=>ui.onEvent({type:'pet_positive_state',epoch:live.epoch,id:++id,capabilities:cap,operation:op}),get refreshes(){return refreshes},set shared(x){shared=x},set now(x){now=x},set uuid(x){context.crypto.randomUUID=()=>x}};
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('same species returning to a slot needs a fresh selection and cannot inherit a failed cast',async()=>{
 const x=setup();x.ui.selectCaster(1);x.ui.select();
 const sent=x.ui.confirm(),r=x.calls[0];
 x.event(receipt(r.body,'failed'));r.resolve({});await sent;
 const c=caps(),row=c.casters[1],pet=x.ui.world.pets['0:1'];
 pet.generation++;row.caster.generation=pet.generation;row.profile=profile(row.caster);
 x.live.motion.get(2).generation=pet.generation;
 x.stateEvent({casters:[]});x.stateEvent(c);x.ui.paint();
 assert.equal(x.ui.select(),false);assert.equal(x.node('caster').value,'');
 assert.match(x.node('status').textContent,/原出战槽 2 → 本人.*失败.*未观察到扣除 MP/);
 assert.match(x.node('caster').children[0].textContent,/重新选择/);
 x.ui.selectCaster('1');assert.equal(x.ui.select(),true);
 assert.equal(x.ui.preview.caster.generation,pet.generation);assert.equal(x.calls.length,1);
});
test('module and injected document; literal names; three slots preview/cancel issue zero POST',async()=>{
 assert.equal(typeof require('../../web/pet-positive-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 assert.equal(x.node('caster').children.length,3);
 for(let slot=0;slot<3;slot++){assert.equal(x.ui.selectCaster(slot),true);assert.equal(x.ui.select(),true);assert.equal(x.ui.hasPreview(),true);assert.match(x.node('preview').textContent,/宠物 <img>.*本人.*遮蔽术.*16 MP/);x.node('cancel').onclick();assert.equal(x.ui.hasPreview(),false);await x.ui.confirm()}
 x.ui.select();x.ui.selectCaster('1');assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
 for(const bad of [true,false,null,'01',3,-1,1.5])assert.equal(x.ui.selectCaster(bad),false);
});
test('one exact fixed request; owner entity differs from pet slot and entry from pet generation',async()=>{
 for(let slot=0;slot<3;slot++){
  const x=setup(),before=copy(x.ui.world);x.ui.selectCaster(slot);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.select(),false);
  assert.equal(r.path,'/api/skill/pet-positive');assert.deepEqual(r.body,{epoch:3,request_id:'pet-positive-1',caster:caster(slot),target:target(),expected:{skill:18,level:3,mp_cost:16}});
  x.event(receipt(r.body));r.resolve({});await p;assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);assert.deepEqual(copy(x.ui.world),before);
 }
});
test('unknown capabilities, keys, duplicate slots and all malformed profile fields fail closed',()=>{
 const edits=[s=>delete s.pet_positive_capabilities,s=>s.pet_positive_capabilities.extra=1,s=>s.pet_positive_capabilities.casters.push(s.pet_positive_capabilities.casters[0]),s=>s.pet_positive_capabilities.casters[0].extra=1,s=>s.pet_positive_capabilities.casters[0].caster.extra=1,s=>s.pet_positive_capabilities.casters[0].profile.extra=1,s=>s.pet_positive_capabilities.casters[0].cooldown_until=true,s=>s.pet_positive_capabilities.casters[0].cooldown_until=Infinity,s=>s.pet_positive_capabilities.casters[0].cooldown_until=-1];
 for(const k of Object.keys(profile(caster(0))))edits.push(s=>s.pet_positive_capabilities.casters[0].profile[k]=true);
 for(const k of Object.keys(caster(0)))edits.push(s=>s.pet_positive_capabilities.casters[0].caster[k]=true);
 for(const edit of edits){const s=state();edit(s);assert.equal(setup(s).ui.select(),false)}
 for(const edit of [p=>p.storage=1,p=>p.variant=1,p=>p.variant=false,p=>p.slot=1,p=>p.generation++,p=>p.resource=99,p=>p.level=34,p=>p.stats_current=false,p=>p.stats_current=1,p=>p.hp=0,p=>p.status=1,p=>p.max_hp=119,p=>p.stats[11]=15,p=>p.stats[11]=true,p=>p.stats[11]=201,p=>p.stats.pop()]){
  const s=state();edit(s.world.pets['0:0']);const x=setup(s);x.ui.selectCaster(0);assert.equal(x.ui.select(),false);
 }
});
test('explicit snapshot entry_generation required; complete/ready owner and shared lock required',()=>{
 const edits=[s=>delete s.entry_generation,s=>s.entry_generation=0,s=>s.entry_generation=true,s=>s.entry_generation=NaN,s=>s.ready=false,s=>s.ready=1,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>s.world.player.hp=0,s=>s.world.player.entity_id=1024,s=>s.world.player.entity_id=true,s=>s.world.player.stats[0]=true,s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);assert.equal(setup(s).ui.select(),false)}
 const x=setup();assert.equal(x.ui.select(),true);x.ui.cancel();delete x.view.petPositiveGate;assert.equal(x.ui.select(),false);
 for(const value of [null,false,undefined,'其它操作未决']){x.view.petPositiveGate=()=>value;assert.equal(x.ui.select(),false)}
 x.view.petPositiveGate=()=>'';x.live.ready=false;assert.equal(x.ui.select(),false);x.live.ready=true;x.live.epoch++;assert.equal(x.ui.select(),false);
});
test('full current owner effect table and empty matching slot required; all unknown shapes revoke preview',()=>{
 const edits=[s=>delete s.world.skill_effects,s=>s.world.skill_effects.complete=false,s=>s.world.skill_effects.complete=1,s=>s.world.skill_effects.epoch++,s=>s.world.skill_effects.entity++,s=>s.world.skill_effects.kind=0,s=>s.world.skill_effects.extra=1,s=>s.world.skill_effects.effects=[{skill:18,effect:5}],s=>s.world.skill_effects.effects=[{skill:7,effect:5}],s=>s.world.skill_effects.effects=[{skill:7,effect:2,extra:1}],s=>s.world.skill_effects.effects=[{skill:1,effect:2},{skill:7,effect:2}],s=>s.world.skill_effects.known_absent=[1,1],s=>s.world.skill_effects.known_absent=[true],s=>{s.world.skill_effects.effects=[{skill:1,effect:2}];s.world.skill_effects.known_absent=[2]}];
 for(const edit of edits){const x=setup();x.ui.select();edit({world:x.ui.world});x.ui.paint();assert.equal(x.ui.preview,null);assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0)}
 const s=state();s.world.skill_effects.effects=[{skill:24,effect:9}];assert.equal(setup(s).ui.select(),true);
});
test('caster-to-owner range eight; stationary both and no movement/combat pending',()=>{
 const x=setup();Object.assign(x.live.motion.get(1),{cell:[108,108],target:[108,108]});assert.equal(x.ui.select(),true);Object.assign(x.live.motion.get(1),{cell:[109,100],target:[109,100]});assert.equal(x.ui.select(),false);
 const edits=[x=>x.live.motion.delete(0),x=>x.live.motion.delete(1),x=>x.live.motion.get(1).generation++,x=>x.live.motion.get(0).position_valid=false,x=>x.live.motion.get(1).position_valid=1,x=>x.live.motion.get(1).position_requires_resync=true,x=>x.live.motion.get(0).target=[101,100],x=>x.live.motion.get(1).opcode=0x7b,x=>x.live.motion.get(1).opcode=0x7c,x=>x.live.pending.add(1),x=>x.ui.world.combat={target:'4:9'}];
 for(const edit of edits){const y=setup();edit(y);assert.equal(y.ui.select(),false)}
});
test('preview binds generation, epoch, stream, positions, MP, capability and lock',async()=>{
 const edits=[x=>x.ui.world.pets['0:0'].stats[11]++,x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].level++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>Object.assign(x.live.motion.get(1),{cell:[102,100],target:[102,100]}),x=>Object.assign(x.live.motion.get(0),{cell:[99,100],target:[99,100]}),x=>x.live.motion.get(1).target=[102,100],x=>x.live.generation++,x=>x.live.epoch++,x=>x.live.ready=false,x=>x.ui.capabilities.casters[0].profile.mp_cost++,x=>x.shared='其它预览'];
 for(const edit of edits){const x=setup();x.ui.select();edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
 const x=setup();x.ui.select();x.ui.world.pets['0:0'].hp++;x.ui.world.pets['0:0'].stats[10]++;x.ui.world.pets['0:1'].stats[11]--;x.ui.world.player.stats[11]++;assert.equal(x.ui.previewValid(),true);
 const s=state();s.entry_generation++;x.ui.hydrate(s);assert.equal(x.ui.preview,null);assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.target.entry_generation,8);
});
test('per-pet cooldown uses bridge clock; owner MP/CD irrelevant',()=>{
 const s=state();s.pet_positive_capabilities.casters[0].cooldown_until=5100.75;const x=setup(s);assert.equal(x.ui.select(),false);x.ui.selectCaster(1);assert.equal(x.ui.select(),true);x.ui.cancel();x.ui.selectCaster(0);x.now=5100.74;assert.equal(x.ui.select(),false);x.now=5100.75;assert.equal(x.ui.select(),true);
 for(const bad of [true,NaN,Infinity,-1]){x.now=bad;assert.equal(x.ui.select(),false)}x.now=6000;delete x.live.bridgeNow;assert.equal(x.ui.select(),false);
});
test('capability events clone and withdrawal/unknown capability clear preview',()=>{
 const x=setup(),c=caps();x.stateEvent(c);c.casters[0].profile.skill=99;assert.equal(x.ui.select(),true);x.stateEvent({casters:[]});assert.equal(x.ui.preview,null);assert.equal(x.ui.select(),false);x.stateEvent(caps());x.ui.select();x.stateEvent({...caps(),unknown:1});assert.equal(x.ui.preview,null);
});
test('six evidence orders remain pending until all three; never mutate world',async()=>{
 for(const order of [['m','r','e'],['m','e','r'],['r','m','e'],['r','e','m'],['e','m','r'],['e','r','m']]){
  const x=setup(),before=copy(x.ui.world);x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body);
  for(let i=0;i<3;i++){const field={m:'mp_observed',r:'result_observed',e:'effect_observed'}[order[i]];op[field]=true;if(order[i]==='r')op.raw_result=1;op.status=i===2?'confirmed':'pending';x.event(copy(op));assert.equal(x.ui.operation.status,op.status);assert.equal(x.ui.busy,i<2)}
  r.resolve({});await p;assert.deepEqual(copy(x.ui.world),before);assert.match(x.node('status').textContent,/已确认遮蔽术施放/);
 }
});
test('T1016 Python-generated profile and all six public receipt sequences interoperate',()=>{
 const fixture=JSON.parse(fs.readFileSync(__dirname+'/../fixtures/t1020-primitives-fixture.json','utf8'));
 assert.deepEqual(fixture.profile,profile(caster(0)));
 for(const sequence of fixture.orders){const x=setup();for(const op of sequence.states){assert.equal(x.ui.applyOperation({...op,epoch:3,started_ms:100.25,write_started_ms:100.5,cooldown_until:5100.5}),true);assert.equal(x.ui.operation.status,op.status)}assert.equal(x.ui.operation.status,'confirmed')}
});
test('strict receipt keys/types/identity/timing/three evidence cannot be fabricated',async()=>{
 const edits=[o=>o.epoch++,o=>o.request_id='foreign',o=>o.caster.slot=1,o=>o.caster.generation++,o=>o.caster.extra=1,o=>o.target.entry_generation++,o=>o.target.id++,o=>o.target.kind=0,o=>o.target.extra=1,o=>o.skill=7,o=>o.level=2,o=>o.expected.cost=15,o=>o.expected.effect=4,o=>o.expected.mp=true,o=>o.expected.extra=1,o=>o.mp_observed=false,o=>o.mp_observed=1,o=>o.result_observed=false,o=>o.effect_observed=false,o=>o.effect_observed=1,o=>o.raw_result=14,o=>o.started_ms=true,o=>o.write_started_ms=null,o=>o.write_started_ms=99,o=>o.write_started_ms=true,o=>delete o.write_started_ms,o=>o.cooldown_until=Infinity,o=>o.cooldown_until++,o=>o.prior_session=true,o=>o.prior_session=1,o=>o.extra=1,o=>o.status=['confirmed']];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('every raw code and evidence combination follows pending/terminal consistency',()=>{
 const body={epoch:3,request_id:'matrix',caster:caster(0),target:target()},x=setup();
 for(const status of ['pending','confirmed','failed','rejected','resisted'])for(let raw=0;raw<256;raw++)for(let bits=0;bits<8;bits++){
  const m=!!(bits&1),r=!!(bits&2),e=!!(bits&4),op=receipt(body,status,{mp_observed:m,result_observed:r,effect_observed:e,raw_result:raw});
  const expected=r&&(status==='pending'?(raw===1&&!(m&&e)||raw===14&&!m&&!e):status==='confirmed'?m&&e&&raw===1:status==='failed'?!m&&!e&&raw===0:status==='rejected'?!m&&!e&&[2,4,6,9].includes(raw):m&&!e&&raw===14);
  x.ui.operation=null;x.ui.flight=null;assert.equal(x.ui.applyOperation(op),expected,`${status}/${raw}/${bits}`);
 }
});
test('reservation time frozen; MP rebase allowed exactly before write; write and evidence monotonic',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],pre=receipt(r.body,'pending',{write_started_ms:null,cooldown_until:0});x.event(pre);assert.equal(x.ui.operation.write_started_ms,null);
 const written=receipt(r.body,'pending',{expected:{mp:63,cost:16,effect:5}});x.event(written);assert.equal(x.ui.operation.expected.mp,63);
 for(const edit of [o=>o.started_ms++,o=>o.write_started_ms++,o=>o.cooldown_until++,o=>o.expected.mp++,o=>{o.write_started_ms=null;o.cooldown_until=0},o=>o.prior_session=false]){const op=copy(written);edit(op);x.event(op);assert.deepEqual(copy(x.ui.operation),written)}
 const seen={...written,mp_observed:true,effect_observed:true};x.event(seen);x.event(written);assert.equal(x.ui.operation.mp_observed,true);assert.equal(x.ui.operation.effect_observed,true);x.event({...seen,status:'confirmed',result_observed:true,raw_result:1});r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('current world stats/effects do not fill receipt; end before final MP stays ended after confirmation',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'pending',{result_observed:true,raw_result:1,effect_observed:true});x.event(op);
 x.ui.world.skill_effects.effects=[{skill:18,effect:5}];x.ui.paint();assert.match(x.node('status').textContent,/当前记录本人带有遮蔽术/);x.ui.world.skill_effects.effects=[];x.ui.world.skill_effects.known_absent=[5];x.ui.world.pets['0:0'].stats[11]-=16;x.ui.world.player.stats[11]=30;x.ui.paint();assert.equal(x.ui.operation.mp_observed,false);
 x.event({...op,status:'confirmed',mp_observed:true});x.now=99999999;x.ui.paint();r.resolve({});await p;assert.match(x.node('status').textContent,/当前未记录遮蔽术/);assert.deepEqual(x.ui.world.skill_effects.effects,[]);
});
test('effect presence is never expired locally and unknown is never called absent',()=>{
 const x=setup();x.ui.world.skill_effects.effects=[{skill:18,effect:5}];x.ui.paint();x.now=99999999999;x.ui.paint();assert.match(x.node('status').textContent,/当前记录本人带有遮蔽术/);assert.equal(x.ui.world.skill_effects.effects.length,1);
 x.ui.world.skill_effects={epoch:3,kind:3,entity:22,complete:false,effects:[],known_absent:[]};x.ui.paint();assert.match(x.node('status').textContent,/效果状态未知/);assert.doesNotMatch(x.node('status').textContent,/当前未记录/);
});
test('owner cast cannot bind a late receipt to a replaced or absent caster',async()=>{
 for(const remove of [false,true])for(const pending of [false,true]){
  const x=setup();assert.equal(x.ui.select(),true);
  const post=x.ui.confirm(),req=x.calls[0];
  if(pending)x.event(receipt(req.body));
  if(remove)delete x.ui.world.pets['0:0'];
  else x.ui.world.pets['0:0'].generation++;
  const success=receipt(req.body,'confirmed');
  x.event(success);
  assert.equal(x.ui.busy,true);
  assert.equal(x.ui.operation?.status,pending?'pending':undefined);
  const snap=state();snap.world=x.ui.world;snap.last_event_id=8;snap.pet_positive_operation=success;
  x.ui.sync(snap);assert.equal(x.ui.busy,true);
  x.event(receipt(req.body,'unconfirmed'),{id:9});
  req.resolve(success);await post;
  assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.ui.busy,true);
  assert.equal(x.refreshes,1);assert.equal(x.calls.length,1);
 }
});
test('all terminal states freeze against pending, late success, old HTTP and old snapshot',async()=>{
 for(const status of ['confirmed','failed','resisted','rejected','unconfirmed'])for(const outcome of ['ok','error','rejected']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));
  if(outcome==='ok')r.resolve(receipt(r.body));else r.reject(Object.assign(Error('private'),{serverRejected:outcome==='rejected'}));await p;
  const s=state();s.pet_positive_operation=receipt(r.body);x.ui.sync(s);assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status==='unconfirmed');assert.equal(x.refreshes,status==='unconfirmed'?1:0);
  assert.doesNotMatch(x.node('status').textContent,/private|99|45|18:5|protocol|identity|槽 5|6000/);
 }
});
test('HTTP response never ACKs; unknown transport refreshes once and never retries',async()=>{
 for(const success of [true,false]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('private'));await p;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});await x.ui.confirm();assert.equal(x.refreshes,1);assert.equal(x.calls.length,1);
 }
});
test('safe server rejection releases before receipt only and retires later ACK',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('private'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.busy,true);
});
test('disconnect cancels unsent preview; submitted flight remains locked across stream change',async()=>{
 const y=setup();y.ui.select();y.live.ready=false;y.live.generation++;y.ui.onEvent({type:'phase',phase:'connecting'});assert.equal(y.ui.preview,null);assert.equal(y.ui.busy,false);await y.ui.confirm();assert.equal(y.calls.length,0);
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.live.ready=false;x.ui.event({type:'phase',phase:'connecting'});assert.equal(x.ui.busy,true);assert.equal(x.ui.world,null);
 const s=state();s.last_event_id=20;x.live.ready=true;x.ui.event({type:'phase',state:s});assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'),{id:21},1);r.reject(Error('old'));await p;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);
 s.last_event_id=22;s.pet_positive_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
});
test('new epoch complete history releases old flight without supplying missing evidence',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'unconfirmed'));x.live.epoch=4;x.ui.event({type:'phase',phase:'connecting',epoch:4,id:100});x.ui.sync({epoch:4,last_event_id:101,ready:false,world:null});assert.equal(x.ui.busy,true);
 const s=state();s.epoch=4;s.world.skill_effects.epoch=4;s.last_event_id=102;s.pet_positive_operation={...receipt(r.body,'unconfirmed'),prior_session:true};x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.equal(x.ui.previous.status,'unconfirmed');assert.match(x.node('status').textContent,/新登录不会补记/);x.event(receipt(r.body,'confirmed'),{epoch:3,id:103});r.resolve(receipt(r.body,'confirmed'));await p;assert.equal(x.ui.operation,null);assert.equal(x.calls.length,1);
});
test('stream, epoch, sequence and owner entry reject stale data; normal ready sequence works',()=>{
 const x=setup(),c={casters:[]};for(const patch of [{epoch:2},{stream:0},{id:5},{id:true},{epoch:undefined},{id:undefined}])x.ui.event({type:'pet_positive_state',epoch:3,id:6,capabilities:c,operation:null,...patch});assert.equal(x.ui.available().length,3);x.ui.event({type:'pet_positive_state',epoch:3,id:6,capabilities:c,operation:null},0);assert.equal(x.ui.available().length,3);
 const s=state();s.last_event_id=20;x.live.ready=false;x.ui.event({type:'phase',phase:'online',state:s});assert.equal(x.node('select').disabled,true);x.live.ready=true;x.ui.event({type:'ready'});assert.equal(x.node('select').disabled,false);x.ui.event({type:'phase',phase:'online',epoch:3,id:21});assert.equal(x.ui.select(),true);
 const body={epoch:3,request_id:'old-entry',caster:caster(0),target:{...target(),entry_generation:6}};assert.equal(x.ui.applyOperation(receipt(body,'confirmed')),false);
});
test('UUID reuse and old operations cannot overwrite new flight; refresh failure keeps lock',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),a=x.calls[0];x.event(receipt(a.body,'confirmed'));a.resolve({});await p;x.ui.selectCaster(1);x.ui.select();x.uuid='pet-positive-1';await x.ui.confirm();assert.equal(x.calls.length,1);
 x.ui.select();x.uuid='pet-positive-2';const q=x.ui.confirm(),b=x.calls[1];x.event(receipt(a.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.flight.request_id,'pet-positive-2');x.live.refresh=()=>Promise.reject(Error('secret'));b.reject(Error('lost'));await q;assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/同步未完成/);assert.doesNotMatch(x.node('status').textContent,/secret/);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} pet-positive UI synthetic tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
