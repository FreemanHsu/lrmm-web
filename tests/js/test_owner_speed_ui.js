'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
// Expectations come from the original archive and independently verified current DB rows.
const source=require('../../docs/evidence/t959-owner-speed-contract/source.json');
const configuration=require('../../docs/evidence/t961-speed-configuration/profiles.json');
assert.equal(configuration.complete,true);assert.equal(configuration.actual_game_server,false);
assert.deepEqual(configuration.rows,configuration.expected_original);assert.equal(configuration.rows.length,3);
const profiles=configuration.rows.map(r=>({skill:r[0],level:r[1],target:'self',mp_cost:r[2],effect:r[11],cooldown_ms:r[7],duration_ms:r[6]}));
assert.deepEqual(profiles,source.skill28_data.map(({data:d})=>({skill:d.skill_index,level:d.level,target:'self',mp_cost:d.consumedMp,effect:13,cooldown_ms:d.coolTime,duration_ms:d.continuityTime})));
class Element{constructor(){this.textContent='';this.disabled=false;this.value='';this.children=[]}replaceChildren(...children){this.children=children}set innerHTML(_){throw Error('Unsafe HTML')}}
const effects=()=>({epoch:3,kind:3,entity:22,complete:true,effects:[],known_absent:[]});
function state(p=profiles[2]){return {epoch:3,last_event_id:5,self_effect_capabilities:{profiles:copy(profiles)},world:{map:'057',player:{entity_id:22,hp:20,max_hp:30,status:0,stats:[0,0,0,0,0,0,0,0,0,0,20,100,30,150]},skills_snapshot_complete:true,skills:[{skill:p.skill,level:p.level,allocated_sp:configuration.rows[p.level-1][5]}],skill_effects:effects(),skill_operation:null}}}
function receipt(body,status='pending',p=profiles.find(p=>p.level===body.expected.level)){
 return {kind:'self_effect',request_id:body.request_id,skill:p.skill,level:p.level,target:'self',epoch:body.epoch,started_ms:1234.5,status,expected:{mp:body.expected.mp,cost:p.mp_cost,effect:p.effect},mp_observed:status==='confirmed',success_observed:status==='confirmed',effect_observed:status==='confirmed',...(status==='confirmed'?{raw_result:1}:{})};
}
function setup(s=state()){
 const nodes=new Map(['select','cast','cancel','status','choice'].map(k=>['self-evasion-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{createElement:()=>new Element,getElementById:id=>{assert.ok(nodes.has(id),id);return nodes.get(id)}},crypto:{randomUUID:()=>'speed-'+(++count)}});
 for(const file of ['skill-catalog.js','self-evasion-ui.js'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),context);
 const live={epoch:3,generation:1,lastId:5,ready:true,post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject})),refresh:()=>{refreshes++;return Promise.resolve()}};
 const view={live,selfEvasionGate:()=>shared},ui=new context.window.SelfEvasionUI(view);ui.sync(s);
 return {ui,live,view,calls,node:id=>nodes.get('self-evasion-'+id),event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation),effect:(value,patch={})=>ui.event({type:'skill_effects',epoch:live.epoch,id:++eventId,state:value,...patch}),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
for(const p of profiles)test(`28 level ${p.level}: normal controls, cancel, exact body, frozen world and three proofs`,async()=>{
 const x=setup(state(p)),before=copy(x.ui.world);
 assert.deepEqual(x.node('choice').children.map(o=>o.value),['28:'+p.level]);assert.match(x.node('choice').children[0].textContent,/速攻术/);
 x.node('select').onclick();assert.equal(x.ui.busy,true);assert.equal(x.node('cast').disabled,false);
 assert.match(x.node('status').textContent,new RegExp(p.level+' 级速攻术消耗 '+p.mp_cost+' MP'));
 assert.ok(x.node('status').textContent.includes('共享冷却 '+p.cooldown_ms/1000+' 秒'));
 assert.ok(x.node('status').textContent.includes('配置持续时间 '+p.duration_ms/60000+' 分钟'));
 assert.doesNotMatch(x.node('status').textContent,/40%|攻击速度.*\d|移动速度|倒计时/);
 x.node('cancel').onclick();await x.node('cast').onclick();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);
 x.node('select').onclick();const pending=x.node('cast').onclick(),r=x.calls[0];await x.node('cast').onclick();
 assert.equal(r.path,'/api/skill/self-effect');assert.deepEqual(r.body,{epoch:3,request_id:'speed-1',expected:{skill:28,level:p.level,mp:100}});
 x.event(receipt(r.body));r.resolve({status:'pending'});await pending;assert.equal(x.ui.busy,true);assert.equal(x.node('choice').disabled,true);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/已确认速攻术.*MP、施放回复与效果开始均已观察/);
 assert.match(x.node('status').textContent,/未生效或已结束/);assert.deepEqual(copy(x.ui.world),before);assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);
});
test('all 27 family profiles fit; unsupported, duplicate and drifted speed profiles fail closed',async()=>{
 const legacy=[];for(const [skill,max,effect] of [[1,7,1],[2,7,2],[3,5,3],[7,5,5]])for(let level=1;level<=max;level++)legacy.push({skill,level,target:'self',effect,mp_cost:7,cooldown_ms:5000,duration_ms:5000});
 const s=state();s.self_effect_capabilities.profiles=[...legacy,...copy(profiles)];assert.equal(s.self_effect_capabilities.profiles.length,27);assert.equal(setup(s).ui.select(),true);
 const mutations=[s=>s.self_effect_capabilities.profiles.push(copy(profiles[0])),s=>s.self_effect_capabilities.profiles[0].extra=1,
  ...['skill','level','mp_cost','cooldown_ms','duration_ms','effect'].flatMap(key=>[s=>s.self_effect_capabilities.profiles[0][key]++,s=>s.self_effect_capabilities.profiles[0][key]=true,s=>s.self_effect_capabilities.profiles[0][key]='1']),
  s=>s.self_effect_capabilities.profiles[0].target='monster',s=>delete s.self_effect_capabilities.profiles[0].duration_ms,s=>s.self_effect_capabilities.profiles[0].level=0];
 for(const change of mutations){const s=state();change(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,0)}
});
test('only the complete unique current learned level authorizes 28; MP boundary is exact',async()=>{
 for(const p of profiles){
  const changes=[s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills.push(copy(s.world.skills[0])),s=>s.world.skills.push({skill:28,level:0}),s=>s.world.skills[0].level=0,s=>s.world.skills[0].level='3',s=>s.world.skills[0].level=4,s=>s.world.skills[0].skill='28',s=>s.self_effect_capabilities.profiles=s.self_effect_capabilities.profiles.filter(q=>q.level!==p.level),s=>s.world.player.stats[11]=p.mp_cost-1];
  for(const change of changes){const s=state(p);change(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,0)}
  const s=state(p);s.world.player.stats[11]=p.mp_cost;assert.equal(setup(s).ui.select(),true);
 }
});
test('any skill occupying either slot 12 or 13 blocks preview and is rechecked before POST',async()=>{
 for(const slot of [12,13])for(const skill of [0,1,27,28,255]){
  const s=state();s.world.skill_effects.effects=[{skill,effect:slot}];const blocked=setup(s);assert.equal(blocked.ui.select(),false);assert.match(blocked.node('status').textContent,/效果槽仍被占用/);await blocked.ui.cast();assert.equal(blocked.calls.length,0);
  const x=setup();x.ui.select();x.effect({...effects(),effects:[{skill,effect:slot}]});assert.equal(x.node('cast').disabled,true);await x.ui.cast();assert.equal(x.calls.length,0);
 }
});
test('missing, partial, duplicate, malformed or wrong-owner effect snapshots never authorize 28',async()=>{
 const changes=[s=>s.world.skill_effects=null,s=>s.world.skill_effects.complete=false,s=>s.world.skill_effects.entity++,s=>s.world.skill_effects.epoch--,s=>s.world.skill_effects.kind=4,
  s=>s.world.skill_effects.effects=[{skill:1,effect:4},{skill:2,effect:4}],s=>s.world.skill_effects.effects=[{skill:'28',effect:13}],s=>s.world.skill_effects.known_absent=[12,12],s=>s.world.skill_effects.effects=[{skill:1,effect:256}],s=>s.world.skill_effects.extra=1];
 for(const change of changes){const s=state();change(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,0)}
 const x=setup();x.ui.select();x.effect({...effects(),complete:false,known_absent:[12,13]});await x.ui.cast();assert.equal(x.calls.length,0);
});
test('preview freezes learned level, MP and context until normal confirmation',async()=>{
 for(const change of [x=>x.ui.world.skills[0].level=1,x=>x.ui.world.skills_snapshot_complete=false,x=>x.ui.world.player.stats[11]--,x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.world.map='058',x=>x.ui.world.player.entity_id++,x=>x.ui.world=copy(x.ui.world)]){
  const x=setup();x.ui.select();change(x);await x.ui.cast();assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null);
 }
});
test('28 shares the existing busy gate; pending cannot switch skills or resend after HTTP',async()=>{
 const s=state(),old={skill:1,level:1,target:'self',effect:1,mp_cost:7,cooldown_ms:5000,duration_ms:5000};s.self_effect_capabilities.profiles.push(old);s.world.skills.push({skill:1,level:1});
 const x=setup(s);x.shared='请等待其它技能操作';assert.equal(x.ui.select(),false);x.shared='';x.ui.select();x.shared='请等待其它技能操作';await x.ui.cast();assert.equal(x.calls.length,0);
 x.shared='';const pending=x.ui.cast(),r=x.calls[0];x.event(receipt(r.body));r.resolve({status:'pending'});await pending;
 x.view.selfEvasionGate=()=>{throw Error('busy must not consult shared gates')};assert.equal(x.ui.busy,true);x.view.selfEvasionGate=()=>'';
 x.node('choice').value='1:1';x.node('choice').onchange();assert.equal(x.node('choice').disabled,true);assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,1);
 x.event(receipt(r.body,'confirmed',old));assert.equal(x.ui.operation.status,'pending');x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);
});
test('confirmed requires precise 28 level/cost/effect, MP, result1 and effect-start proofs',async()=>{
 const x=setup();x.ui.select();const pending=x.ui.cast(),r=x.calls[0];
 for(const change of [o=>o.kind='self_evasion',o=>o.skill=27,o=>o.level=2,o=>o.expected.cost=60,o=>o.expected.effect=12,o=>o.expected.mp++,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.effect_observed=false,o=>o.raw_result=14,o=>delete o.raw_result,o=>o.prior_session=true]){
  const op=receipt(r.body,'confirmed');change(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 }
 x.event({...receipt(r.body),mp_observed:true,success_observed:true,raw_result:1});assert.equal(x.ui.operation.status,'pending');assert.doesNotMatch(x.node('status').textContent,/已确认速攻术|速攻术效果生效中/);
 x.effect({...effects(),effects:[{skill:28,effect:13}]});assert.equal(x.ui.operation.status,'pending');
 x.effect(effects());x.event(receipt(r.body,'confirmed'));r.reject(Error('late'));await pending;assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/已确认速攻术/);assert.doesNotMatch(x.node('status').textContent,/速攻术效果生效中/);
 // A restored receipt must validate exact cost even without a local flight to compare.
 const s=state();s.world.skill_operation=receipt(r.body,'confirmed');s.world.skill_operation.expected.cost=1;assert.equal(setup(s).ui.operation,null);
});
test('server effect state has no local expiry and never substitutes for missing receipt proof',async()=>{
 const x=setup();x.effect({...effects(),effects:[{skill:28,effect:13}]});for(let i=0;i<100;i++)x.ui.paint();
 assert.match(x.node('status').textContent,/速攻术效果生效中.*剩余时间未知/);assert.equal(x.ui.operation,null);assert.equal(x.calls.length,0);
 x.effect({...effects(),known_absent:[13]});assert.match(x.node('status').textContent,/未生效或已结束/);assert.equal(x.ui.select(),true);
 const pending=x.ui.cast(),r=x.calls[0];r.resolve(receipt(r.body,'confirmed'));await pending;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 const s=state();s.last_event_id=20;s.world.skill_effects.effects=[{skill:28,effect:13}];x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);await x.ui.cast();assert.equal(x.calls.length,1);
});
test('terminal authority wins over late HTTP, and non-success remains unresolved without retry',async()=>{
 for(const status of ['confirmed','unconfirmed','conflict'])for(const outcome of ['ok','lost','rejected']){
  const x=setup();x.ui.select();const pending=x.ui.cast(),r=x.calls[0];x.event(receipt(r.body,status));
  if(outcome==='ok')r.resolve(receipt(r.body,'confirmed'));else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejected'}));await pending;
  x.event(receipt(r.body));assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.refreshes,status==='confirmed'?0:1);await x.ui.cast();assert.equal(x.calls.length,1);
 }
 for(const raw_result of [0,14,255]){const x=setup();x.ui.select();const pending=x.ui.cast(),r=x.calls[0];x.event({...receipt(r.body,'unconfirmed'),raw_result});r.resolve({});await pending;assert.equal(x.ui.select(),false);assert.equal(x.ui.busy,true);assert.doesNotMatch(x.node('status').textContent,/已确认速攻术|退还/)}
});
test('same-epoch recovery keeps pending, rejects stale stream and restores result without resend',async()=>{
 const x=setup();x.ui.select();const pending=x.ui.cast(),r=x.calls[0];x.event(receipt(r.body));x.live.generation++;x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);
 const s=state();s.last_event_id=20;s.world.skill_operation=receipt(r.body);x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:21},1);assert.equal(x.ui.operation.status,'pending');
 r.reject(Error('old stream'));await pending;assert.equal(x.refreshes,0);s.last_event_id=22;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
 const stale=copy(s);stale.last_event_id=21;stale.world.skill_operation=receipt(r.body);x.ui.sync(stale);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.calls.length,1);
});
test('new context retires old results and prior-session 28 is history, never learned permission',async()=>{
 for(const field of ['epoch','map','actor']){
  const x=setup();x.ui.select();const pending=x.ui.cast(),r=x.calls[0],s=state();s.last_event_id=20;
  if(field==='epoch'){x.live.epoch=4;s.epoch=4;s.world.skill_effects.epoch=4}else if(field==='map')s.world.map='058';else{s.world.player.entity_id=23;s.world.skill_effects.entity=23}
  s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:21});r.reject(Error('late context'));await pending;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
 }
 const s=state();s.world.skills=[];s.world.skill_operation={...receipt({epoch:2,request_id:'old',expected:{level:3,mp:100}},'confirmed'),prior_session:true};const x=setup(s);
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/上次速攻术记录.*不确认当前施放/);assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,0);
});
test('legacy self-effect families retain their own single-slot gate and endpoint',async()=>{
 for(const [skill,effect] of [[1,1],[2,2],[3,3],[7,5]]){
  const p={skill,level:1,target:'self',mp_cost:7,effect,cooldown_ms:5000,duration_ms:5000},s=state();s.self_effect_capabilities.profiles=[p];s.world.skills=[{skill,level:1}];s.world.skill_effects.effects=[{skill:27,effect:12},{skill:28,effect:13}];
  const x=setup(s);assert.equal(x.ui.select(),true);const pending=x.ui.cast(),r=x.calls[0];assert.equal(r.path,'/api/skill/self-effect');assert.equal(r.body.expected.skill,skill);x.event(receipt(r.body,'confirmed',p));r.resolve({});await pending;assert.equal(x.ui.busy,false);
  s.world.skill_effects.effects.push({skill:255,effect});assert.equal(setup(s).ui.select(),false);
 }
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(tests.length+' owner-speed UI groups passed; synthetic DOM/authority, no live cast.')})().catch(error=>{console.error(error);process.exitCode=1});
