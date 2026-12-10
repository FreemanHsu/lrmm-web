'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const SOURCE=process.env.OWNER_PET_POSITIVE_UI_SOURCE||path.resolve(__dirname,'../../web/owner-pet-positive-ui.js');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...xs){this.children=xs}set innerHTML(_){throw Error('Unsafe HTML')}}
const PROFILE={profile_id:'owner2-level7-own-pet-v1',skill:2,level:7,target:'own_active_pet',mp_cost:60,max_distance:8,cooldown_ms:4500,duration_ms:4500,effect:2};
const stats=(hp=50,mp=180,maxHP=60,maxMP=200)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,maxHP,maxMP];
const pet=slot=>({storage:0,slot,generation:10+slot,resource:543+slot,name:'合成宠物<'+slot+'>',level:200,hp:50,max_hp:60,stats:stats(50,20,60,30),stats_current:true,status:0});
const state=()=>({phase:'online',ready:true,epoch:3,entry_generation:8,last_event_id:5,owner_pet_positive_capability:copy(PROFILE),world:{map:'111',player:{name:'1707120690',type:0,entity_id:22,hp:50,max_hp:60,stats:stats(),status:0},skills_snapshot_complete:true,skills:[{skill:2,level:7,allocated_sp:60}],pets_snapshot_complete:true,pets:{'0:0':pet(0),'0:1':pet(1),'0:2':pet(2),'1:0':{...pet(0),storage:1}},combat:{target:null},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'owner_pet_positive',epoch:body.epoch,request_id:body.request_id,skill:2,level:7,target:copy(body.target),expected:{mp:body.expected.mp,cost:60},status,mp_observed:status==='result_observed',result_observed:status==='result_observed',effect_observed:false,started_ms:123.5,...(status==='result_observed'?{raw_result:1}:{})});
function setup(s=state()){
 const nodes=new Map(['skill','target','select','confirm','cancel','preview','status','results'].map(k=>['owner-pet-positive-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const forbidden=()=>{throw Error('No direct network/timer/audio/animation')};
 const ctx=vm.createContext({window:{},document:{createElement:()=>new Element,getElementById:id=>{assert(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'owner-positive-'+(++count)},fetch:forbidden,Audio:forbidden,setTimeout:forbidden,setInterval:forbidden});
 vm.runInContext(fs.readFileSync(SOURCE,'utf8'),ctx);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+9:0,cell:[100+slot,100],target:[100+slot,100],position_valid:true}]))};
 live.post=(p,b)=>new Promise((resolve,reject)=>calls.push({path:p,body:copy(b),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,ownerPetPositiveGate:()=>shared},ui=new ctx.window.OwnerPetPositiveUI(view);ui.sync(s);
 return {ui,live,view,calls,UI:ctx.window.OwnerPetPositiveUI,node:id=>nodes.get('owner-pet-positive-'+id),choose:slot=>{nodes.get('owner-pet-positive-target').value=String(slot);nodes.get('owner-pet-positive-target').onchange()},event:(op,patch={},stream=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},stream),get refreshes(){return refreshes},set shared(x){shared=x}};
}
test('three active slots six-field preview/cancel has zero POST, no local stat/effect mutation',async()=>{
 const x=setup(),before=copy(x.ui.world);assert.equal(x.node('target').children.length,3);
 for(let slot=0;slot<3;slot++){x.choose(slot);assert(x.ui.select());assert.deepEqual(copy(x.ui.preview.target),{kind:slot,id:22,entry_generation:8,generation:10+slot,resource:543+slot,level:200});assert.match(x.node('preview').textContent,/180 → 120/);assert.match(x.node('preview').textContent,/60 MP/);assert(x.ui.busy);x.ui.cancel();await x.ui.confirm()}
 assert.equal(x.calls.length,0);assert(!x.ui.busy);assert.deepEqual(copy(x.ui.world),before);assert.match(x.node('target').children[0].textContent,/合成宠物<0>/);
});
test('one exact POST, pending then result_observed; no confirmed/effect/countdown or automatic repeat',async()=>{
 const x=setup(),before=copy(x.ui.world);x.choose(2);assert(x.ui.select());const pending=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert(!x.ui.select());
 assert.deepEqual(r.body,{epoch:3,request_id:'owner-positive-1',expected:{skill:2,level:7,mp:180},target:{kind:2,id:22,entry_generation:8,generation:12,resource:545,level:200}});assert.equal(r.path,'/api/skill/owner-pet-positive');assert.equal(x.calls.length,1);
 x.event(receipt(r.body));r.resolve(receipt(r.body));await pending;assert(x.ui.busy);x.event(receipt(r.body,'result_observed'));assert(!x.ui.busy);assert.match(x.node('results').textContent,/已收到成功回复，主人消耗60 MP；宠物增益状态暂不可确认/);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
});
test('exact capability/learned source/owner/target readiness fails closed; no pocket or dead target',async()=>{
 const edits=[s=>s.owner_pet_positive_capability.extra=1,s=>s.owner_pet_positive_capability.target='self',s=>s.owner_pet_positive_capability.duration_ms=4501,s=>delete s.owner_pet_positive_capability,s=>s.phase='reconnecting',s=>s.ready=1,s=>s.entry_generation=0,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills.push(copy(s.world.skills[0])),s=>s.world.skills[0].level=6,s=>s.world.player.stats[11]=59,s=>s.world.player.entity_id=1024,s=>s.world.player.type=true,s=>s.world.player.hp=0,s=>s.world.player.stats.pop(),s=>s.world.pets_snapshot_complete=false];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert(!x.ui.select());await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const edit of [p=>p.storage=1,p=>p.slot=1,p=>p.generation=0,p=>p.level=256,p=>p.resource=0,p=>p.stats_current=false,p=>p.status=1,p=>p.hp=0,p=>p.stats[11]=31]){const s=state();s.world.pets={'0:0':pet(0)};edit(s.world.pets['0:0']);const x=setup(s);assert.equal(x.ui.available().length,0);assert(!x.ui.select())}
});
test('stationary8 boundary/shared gate and any preview target/MP/position drift cancel without POST',async()=>{
 const x=setup();x.live.motion.get(1).cell=x.live.motion.get(1).target=[108,100];assert(x.ui.select());x.ui.cancel();x.live.motion.get(1).cell=x.live.motion.get(1).target=[109,100];assert(!x.ui.select());
 const edits=[x=>x.ui.world.player.stats[11]++,x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].resource++,x=>x.ui.world.pets['0:0'].level++,x=>x.ui.world.pets['0:0'].hp++,x=>x.live.motion.get(1).cell=[102,100],x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(1).opcode=0x7b,x=>x.live.pending.add(0),x=>x.shared='另一业务未决',x=>x.ui.capability=null,x=>x.ui.world.combat.target='4:1'];
 for(const edit of edits){const y=setup();assert(y.ui.select());edit(y);await y.ui.confirm();assert.equal(y.calls.length,0);assert.equal(y.ui.preview,null)}
});
test('strict receipts reject wrong kind/target/effect/bool/shape and latch all terminal statuses',async()=>{
 for(const terminal of ['result_observed','unconfirmed','conflict']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,terminal);
  for(const edit of [o=>o.kind='self_effect',o=>o.status='confirmed',o=>o.target.id=23,o=>o.target.entry_generation=7,o=>o.target.generation=99,o=>o.effect_observed=true,o=>o.expected.cost=59,o=>o.expected.mp=true,o=>o.extra=1,o=>o.started_ms=true]){const bad=copy(op);edit(bad);if(bad.target.generation===99&&terminal!=='result_observed')continue;assert(!x.ui.applyOperation(bad))}
  assert(x.ui.applyOperation(op));x.event(receipt(r.body));x.event(receipt(r.body,'result_observed'));r.resolve(receipt(r.body));await p;assert.equal(x.ui.operation.status,terminal);assert.equal(x.ui.busy,terminal!=='result_observed');assert.equal(x.refreshes,terminal==='result_observed'?0:1);
 }
 const contradiction=setup();contradiction.ui.select();const waiting=contradiction.ui.confirm(),sent=contradiction.calls[0],first=receipt(sent.body);first.result_observed=true;first.raw_result=1;assert(contradiction.ui.applyOperation(first));const conflict={...first,status:'conflict',raw_result:0};assert(contradiction.ui.applyOperation(conflict));sent.resolve(conflict);await waiting;assert.equal(contradiction.ui.operation.raw_result,0);
 const x=setup(),body={epoch:3,request_id:'fixture',expected:{mp:180},target:{kind:0,id:22,entry_generation:8,generation:10,resource:543,level:200}};
 const op=receipt(body);op.raw_result=1;assert(!x.UI.validOperation(op));op.result_observed=true;assert(x.UI.validOperation(op));op.mp_observed=true;assert(!x.UI.validOperation(op));op.status='result_observed';assert(x.UI.validOperation(op));
});
test('evidence progression cannot regress or change observed result/start time',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],a=receipt(r.body);a.mp_observed=true;assert(x.ui.applyOperation(a));assert(!x.ui.applyOperation(receipt(r.body)));
 const changed=receipt(r.body,'result_observed');changed.started_ms++;assert(!x.ui.applyOperation(changed));assert(x.ui.applyOperation(receipt(r.body,'result_observed')));r.reject(Error('late private body'));await p;assert.equal(x.ui.operation.status,'result_observed');assert.equal(x.refreshes,0);assert.doesNotMatch(x.node('status').textContent,/private/);
});
test('target replacement cannot receive old success; unconfirmed remains locked and refreshes once',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.ui.world.pets['0:0'].generation=30;x.live.motion.get(1).generation=30;x.event(receipt(r.body,'result_observed'));assert.equal(x.ui.operation,null);assert(x.ui.busy);
 x.event(receipt(r.body,'unconfirmed'));x.event(receipt(r.body,'unconfirmed'));r.resolve(receipt(r.body,'result_observed'));await p;assert.equal(x.ui.operation.status,'unconfirmed');assert(x.ui.busy);assert.equal(x.refreshes,1);assert.equal(x.calls.length,1);
});
test('same entry stream refresh blocks old HTTP/SSE, preserves flight, accepts current snapshot without resend',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation=2;x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null});assert(x.ui.busy);
 const s=state();s.last_event_id=11;x.ui.sync(s);x.event(receipt(r.body,'result_observed'),{id:12},1);assert.equal(x.ui.operation,null);r.resolve(receipt(r.body,'result_observed'));await p;assert(x.ui.busy);assert.equal(x.refreshes,0);
 s.last_event_id=13;s.world.skill_operation=receipt(r.body,'result_observed');x.ui.sync(s);assert(!x.ui.busy);assert.equal(x.calls.length,1);s.last_event_id=12;s.world.skill_operation=receipt(r.body);x.ui.sync(s);assert.equal(x.ui.operation.status,'result_observed');
});
test('new epoch/entry/map/owner retires old transaction; offline never turns unknown into retry',async()=>{
 for(const key of ['epoch','entry','map','name','actor']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],s=state();s.last_event_id=20;
  if(key==='epoch'){x.live.epoch=4;s.epoch=4}else if(key==='entry')s.entry_generation++;else if(key==='map')s.world.map='057';else if(key==='name')s.world.player.name='other';else s.world.player.entity_id=23;
  s.world.skill_operation=receipt(r.body,'result_observed');x.ui.sync(s);assert.equal(x.ui.operation,null);r.reject(Error('old private'));await p;assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
 }
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.ready=false;x.ui.event({type:'phase',phase:'offline',epoch:3,id:10});assert(x.ui.busy);assert(x.node('target').disabled);await x.ui.confirm();r.resolve({});await p;assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);
});
test('historical record is display-only; network uncertainty no retry, explicit gateway rejection no fake receipt',async()=>{
 const x=setup(),s=state();x.live.epoch=4;s.epoch=4;s.entry_generation=9;s.world.skill_operation={...receipt({epoch:3,request_id:'prior',expected:{mp:180},target:{kind:0,id:22,entry_generation:8,generation:10,resource:543,level:200}},'result_observed'),prior_session:true};x.ui.sync(s);assert(!x.ui.busy);assert.match(x.node('results').textContent,/上次.*不确认当前宠物/);assert.equal(x.calls.length,0);
 for(const rejected of [false,true]){const y=setup();y.ui.select();const p=y.ui.confirm();y.calls[0].reject(Object.assign(Error('private secret'),{serverRejected:rejected}));await p;assert.equal(y.calls.length,1);assert.equal(y.ui.busy,!rejected);assert.equal(y.refreshes,rejected?0:1);assert.equal(y.ui.operation,null);assert.doesNotMatch(y.node('status').textContent,/private secret/)}
});
if(process.env.OWNER_PET_POSITIVE_MODEL_PUBLIC){
 test('frozen real pure model public trajectories agree with UI validator and progress latch',async()=>{
  const data=JSON.parse(fs.readFileSync(process.env.OWNER_PET_POSITIVE_MODEL_PUBLIC,'utf8'));assert.equal(data.synthetic,true);
  for(const scenario of data.scenarios){
   const x=setup();assert(x.UI.validCapability(data.profile));x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
   for(const op of scenario.rows){assert(x.UI.validOperation(op),scenario.name+' valid public');x.event(op);assert.deepEqual(copy(x.ui.operation),op,scenario.name+' preserves real progression')}
   r.resolve(scenario.rows.at(-1));await p;
  }
 });
}

// Synthetic dual-skill operations, not live-game evidence.
const SHIELD={profile_id:'owner7-level5-own-pet-v1',skill:7,level:5,target:'own_active_pet',mp_cost:50,max_distance:8,cooldown_ms:7000,duration_ms:6500,effect:5};
function dualState(){const s=state();s.owner_pet_positive_capabilities=[copy(PROFILE),copy(SHIELD)];s.world.skills.push({skill:7,level:5,allocated_sp:50});return s}
function chooseSkill(x,skill){x.node('skill').value=String(skill);x.node('skill').onchange()}
function shieldReceipt(body,status='pending'){return {...receipt(body,status),skill:7,level:5,expected:{mp:body.expected.mp,cost:50}}}
test('plural closed capabilities authoritative; invalid never falls back; legacy remains only2',()=>{
 for(const list of [null,{},[copy(PROFILE),copy(PROFILE)],[copy(SHIELD),copy(PROFILE)],[{...SHIELD,mp_cost:49}],[{...SHIELD,level:true}],[{...SHIELD,extra:1}],[PROFILE,SHIELD,PROFILE]]){
  const s=dualState();s.owner_pet_positive_capabilities=list;const x=setup(s);assert(!x.ui.select());chooseSkill(x,7);assert(!x.ui.select());assert.equal(x.calls.length,0);assert(!x.UI.validCapabilities(list));
 }
 for(const list of [[],[PROFILE],[SHIELD],[PROFILE,SHIELD]])assert(setup().UI.validCapabilities(list));
 const s=dualState();s.owner_pet_positive_capabilities=[];assert(!setup(s).ui.select());
 const legacy=setup();assert.equal(legacy.node('skill').value,'2');assert(legacy.ui.select());chooseSkill(legacy,7);assert(!legacy.ui.select());
 const shieldLegacy=dualState();delete shieldLegacy.owner_pet_positive_capabilities;shieldLegacy.owner_pet_positive_capability=SHIELD;const x=setup(shieldLegacy);chooseSkill(x,7);assert(!x.ui.select());
 const only=dualState();only.owner_pet_positive_capabilities=[SHIELD];const y=setup(only);assert(!y.ui.select());chooseSkill(y,7);assert(y.ui.select());
});
test('switch clears preview zero POST; exact learned level/cost/profile and ordered-field independence',async()=>{
 const x=setup(dualState());assert(x.ui.select());chooseSkill(x,7);assert.equal(x.ui.preview,null);await x.ui.confirm();assert.equal(x.calls.length,0);assert(x.ui.select());assert.match(x.node('preview').textContent,/5级遮蔽术.*50 MP（180 → 130）/);assert.match(x.node('status').textContent,/共享冷却7秒/);
 assert.equal(x.ui.preview.profile.profile_id,SHIELD.profile_id);assert.equal(x.ui.preview.cost,50);assert.equal(x.ui.preview.level,5);
 chooseSkill(x,2);assert.equal(x.ui.preview,null);assert(x.ui.select());assert.match(x.node('status').textContent,/4.5秒/);x.ui.cancel();assert.equal(x.calls.length,0);
 for(const edit of [s=>s.world.skills[1].level=4,s=>s.world.skills.push(copy(s.world.skills[1])),s=>s.world.skills_snapshot_complete=false,s=>s.world.player.stats[11]=49]){const s=dualState();edit(s);const y=setup(s);chooseSkill(y,7);assert(!y.ui.select())}
 const reordered=dualState();reordered.owner_pet_positive_capabilities[1]=Object.fromEntries(Object.entries(SHIELD).reverse());const y=setup(reordered);chooseSkill(y,7);assert(y.ui.select());const p=y.ui.confirm();y.calls[0].resolve(shieldReceipt(y.calls[0].body,'result_observed'));await p;assert.equal(y.ui.operation.skill,7);
 const z=setup(dualState());chooseSkill(z,7);assert(z.ui.select());z.ui.capability=copy(PROFILE);await z.ui.confirm();assert.equal(z.calls.length,0);assert.equal(z.ui.preview,null);
});
test('7 submits once with frozen profile; both selectors locked and cross-skill receipt refused',async()=>{
 const x=setup(dualState());chooseSkill(x,7);x.choose(1);assert(x.ui.select());const p=x.ui.confirm(),r=x.calls[0];assert.deepEqual(r.body.expected,{skill:7,level:5,mp:180});assert(x.node('skill').disabled);assert(x.node('target').disabled);
 chooseSkill(x,2);x.choose(2);assert.equal(x.node('skill').value,'7');assert.equal(x.node('target').value,'1');assert.equal(x.ui.flight.profile.profile_id,SHIELD.profile_id);
 assert(!x.ui.applyOperation(receipt(r.body,'result_observed')));assert.equal(x.ui.operation,null);
 const wrong=shieldReceipt(r.body,'result_observed');wrong.expected.cost=60;assert(!x.UI.validOperation(wrong));assert(!x.ui.applyOperation(wrong));
 x.event(shieldReceipt(r.body));r.resolve(receipt(r.body,'result_observed'));await p;assert.equal(x.ui.operation.status,'pending');assert(x.ui.busy);x.event(shieldReceipt(r.body,'result_observed'));assert(!x.ui.busy);assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);assert.match(x.node('results').textContent,/5级遮蔽术.*主人消耗50 MP.*暂不可确认/);assert.doesNotMatch(x.node('results').textContent,/60 MP|持续|倒计时/);
});
test('old2 HTTP and same-ID wrong-skill event cannot finish new7; reverse isolation also strict',async()=>{
 const x=setup(dualState());x.ui.select();const first=x.ui.confirm(),old=x.calls[0];x.event(receipt(old.body,'result_observed'));chooseSkill(x,7);assert(x.ui.select());const second=x.ui.confirm(),next=x.calls[1];
 old.resolve(receipt(old.body,'result_observed'));await first;assert.equal(x.ui.operation,null);assert.equal(x.ui.flight.skill,7);
 x.event(receipt(next.body,'result_observed'));assert.equal(x.ui.operation,null);x.event(receipt(old.body,'result_observed'));assert.equal(x.ui.operation,null);
 next.resolve(shieldReceipt(next.body,'result_observed'));await second;assert.equal(x.ui.operation.skill,7);assert.equal(x.calls.length,2);
 const y=setup(dualState());y.ui.select();const p=y.ui.confirm(),r=y.calls[0];assert(!y.ui.applyOperation(shieldReceipt(r.body,'result_observed')));r.resolve(receipt(r.body,'result_observed'));await p;assert.equal(y.ui.operation.skill,2);
});
test('pending7 snapshot restores selected skill and lock; revoked capability cannot enable retry; history identifies7',async()=>{
 const x=setup(dualState()),s=dualState(),body={epoch:3,request_id:'snapshot-seven',expected:{mp:180},target:{kind:0,id:22,entry_generation:8,generation:10,resource:543,level:200}};
 s.world.skill_operation=shieldReceipt(body);x.ui.sync(s);assert.equal(x.node('skill').value,'7');assert(x.node('skill').disabled);assert(x.node('target').disabled);assert(x.ui.busy);
 const later=copy(s);later.last_event_id=20;later.owner_pet_positive_capabilities=[];later.world.skill_operation=shieldReceipt(body,'result_observed');x.ui.sync(later);assert(!x.ui.busy);assert(!x.ui.select());assert.equal(x.calls.length,0);assert.match(x.node('results').textContent,/5级遮蔽术/);
 x.live.epoch=4;const hist=dualState();hist.epoch=4;hist.entry_generation=9;hist.world.skill_operation={...shieldReceipt(body,'result_observed'),prior_session:true};x.ui.sync(hist);chooseSkill(x,2);assert.match(x.node('results').textContent,/上次施放记录 · 5级遮蔽术.*50 MP.*不确认当前/);assert.equal(x.calls.length,0);
});
test('7 reconnect/new entry/late events and network rejection never retry or imply current effect',async()=>{
 const x=setup(dualState());chooseSkill(x,7);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation=2;x.ui.clear();const s=dualState();s.last_event_id=10;x.ui.sync(s);x.event(shieldReceipt(r.body,'result_observed'),{id:11},1);r.resolve(shieldReceipt(r.body,'result_observed'));await p;assert.equal(x.ui.operation,null);assert(x.ui.busy);
 s.last_event_id=12;s.world.skill_operation=shieldReceipt(r.body,'unconfirmed');x.ui.sync(s);assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.refreshes,1);assert.equal(x.calls.length,1);
 x.live.epoch=4;s.epoch=4;s.entry_generation=9;s.last_event_id=13;x.ui.sync(s);assert.equal(x.ui.operation,null);assert(!x.ui.busy);x.event(shieldReceipt(r.body,'result_observed'));assert.equal(x.ui.operation,null);
 for(const rejected of [false,true]){const y=setup(dualState());chooseSkill(y,7);y.ui.select();const q=y.ui.confirm();y.calls[0].reject(Object.assign(Error('private'),{serverRejected:rejected}));await q;assert.equal(y.calls.length,1);assert.equal(y.ui.busy,!rejected);assert.equal(y.refreshes,rejected?0:1);assert.match(y.node('status').textContent,/遮蔽术/);assert.doesNotMatch(y.node('status').textContent,/private/)}
});
