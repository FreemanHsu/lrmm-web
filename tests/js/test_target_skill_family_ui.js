'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
// Independent, root-verified current rows; do not derive expectations from UI constants.
const evidence=require('../../docs/evidence/t752-target-skill-family-config-01.json');
assert.equal(evidence.complete,true);assert.deepEqual(evidence.rows,evidence.expected_original);assert.equal(evidence.rows.length,11);
const families=[{skill:8,name:'火球术',kind:'fireball',prefix:'fireball',ctor:'FireballUI',gate:'fireballGate'},
 {skill:4,name:'昏迷术',kind:'monster_stun',prefix:'monster-stun',ctor:'MonsterStunUI',gate:'monsterStunGate'}];
for(const f of families)f.profiles=evidence.rows.filter(r=>r[0]===f.skill).map(r=>({skill:r[0],level:r[1],target:'monster',mp_cost:r[2],max_distance:r[3],cooldown_ms:r[7],...(f.skill===4?{duration_ms:r[6]}:{})}));
// T936 original candidates are independent of UI constants; deployment/fresh learning is root-owned.
const weakenEvidence=require('../fixtures/owner_weaken_contract.json');
assert.equal(weakenEvidence.offline_only,true);assert.equal(weakenEvidence.rows.length,5);
families.push({skill:9,name:'虚弱术',kind:'owner_weaken',prefix:'owner-weaken',ctor:'OwnerWeakenUI',gate:'ownerWeakenGate',file:'monster-stun',
 profiles:weakenEvidence.rows.map(({data:r})=>({skill:r.skill_index,level:r.level,target:'monster',mp_cost:r.consumedMp,max_distance:r.maxTargetDistance,cooldown_ms:r.coolTime,duration_ms:r.continuityTime}))});
// T949 independent skill10 source, never derive expectations from skill9.
const bindEvidence=require('../../docs/evidence/t949-owner-bind/source.json');
assert.equal(bindEvidence.offline_only,true);assert.equal(bindEvidence.rows.length,5);
families.push({skill:10,name:'束缚术',kind:'owner_bind',prefix:'owner-bind',ctor:'OwnerBindUI',gate:'ownerBindGate',file:'monster-stun',
 profiles:bindEvidence.rows.map(({data:r})=>({skill:r.skill_index,level:r.level,target:'monster',mp_cost:r.consumedMp,max_distance:r.maxTargetDistance,cooldown_ms:r.coolTime,duration_ms:r.continuityTime}))});
const identity={key:'4:17',resource:208,entry_generation:7};
function state(f,p=f.profiles[0]){return {epoch:3,last_event_id:5,[f.kind+'_capability']:copy(p),world:{map:'057',
 player:{entity_id:22,hp:50,max_hp:60,status:0,stats:[1,2,3,4,5,6,7,8,9,10,50,140,60,200]},
 skills_snapshot_complete:true,skills:[{skill:f.skill,level:p.level}],entities:{'4:17':{...identity,kind:4,id:17,hp:40,max_hp:120,status:0,motion_revision:0,cell:[101,100]}},combat:{target:null},skill_operation:null}}}
function receipt(f,body,status='pending'){
 const p=f.profiles.find(x=>x.level===body.expected.level);
 return {kind:f.kind,epoch:body.epoch,request_id:body.request_id,skill:f.skill,level:p.level,target:copy(body.target),expected:{mp:body.expected.mp,cost:p.mp_cost},status,
  mp_observed:status==='confirmed',success_observed:status==='confirmed',death_observed:false,
  ...(status==='confirmed'?{raw_result:1,...(f.skill===8?{damage:30}:{})}:status==='rejected'?{raw_result:4}:{})};
}
function setup(f,s=state(f)){
 const nodes=new Map(['target','select','confirm','cancel','preview','status','state'].map(k=>[f.prefix+'-'+k,{textContent:'',disabled:false}]));
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),id);return nodes.get(id)}},crypto:{randomUUID:()=>'cast-'+(++serial)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+(f.file||f.prefix)+'-ui.js','utf8'),context);
 const calls=[];let serial=0,eventId=5,refreshes=0,shared='';
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([[0,{slot:0,generation:0,cell:[100,100],target:[100,100],position_valid:true}]]),
  post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject})),refresh:()=>{refreshes++;return Promise.resolve()}};
 let ui;const view={live,[f.gate]:()=>shared,getTarget:()=>ui?.world?.entities?.['4:17']};ui=new context.window[f.ctor](view);ui.sync(s);
 return {ui,view,live,calls,node:k=>nodes.get(f.prefix+'-'+k),get refreshes(){return refreshes},set shared(x){shared=x},
  event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation)};
}
function changeLevel(x,f,p){x.ui.world.skills=[{skill:f.skill,level:p.level}];x.ui.capability=copy(p);x.ui.paint()}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
for(const f of families){
 for(const p of f.profiles)test(`${f.kind} level ${p.level}: source-bound profile, MP boundary, cancel, exact body and authoritative result`,async()=>{
  const s=state(f,p);s.world.player.stats[11]=p.mp_cost-1;const x=setup(f,s);
  assert.equal(x.ui.select(),false);assert.match(x.node('status').textContent,new RegExp(p.mp_cost+' MP.*不足'));await x.ui.confirm();assert.equal(x.calls.length,0);
  x.ui.world.player.stats[11]=p.mp_cost;x.ui.paint();const before=copy(x.ui.world);
  assert.deepEqual(copy(x.ui.getProfile()),p);assert.equal(x.ui.select(),true);
  assert.match(x.node('preview').textContent,new RegExp(p.level+' 级'+f.name+'消耗主人 '+p.mp_cost+' MP'));
  assert.ok(x.node('status').textContent.includes('共享冷却 '+p.cooldown_ms/1000+' 秒'));
  if(f.skill!==8)assert.ok(x.node('status').textContent.includes('配置持续 '+p.duration_ms/1000+' 秒'));
  x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
  assert.equal(x.ui.select(),true);const pending=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();
  assert.equal(r.path,'/api/skill/'+f.prefix);
  assert.deepEqual(r.body,{epoch:3,request_id:'cast-1',expected:{skill:f.skill,level:p.level,mp:p.mp_cost,...([8,9].includes(f.skill)?{target_motion_revision:0}:{})},target:identity});
  x.event(receipt(f,r.body));r.resolve({status:'pending'});await pending;assert.equal(x.ui.busy,true);
  x.event(receipt(f,r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.equal(x.ui.operation.level,p.level);
  assert.match(x.node('status').textContent,new RegExp(p.level+' 级'+f.name+'记录.*'+p.mp_cost+' MP.*服务器已确认'));
  assert.deepEqual(copy(x.ui.world),before);assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);
 });
 test(`${f.kind}: malformed profiles, learned levels and valid-but-different levels fail closed`,async()=>{
  for(const p of f.profiles){
   const mutations=[s=>s[f.kind+'_capability'].extra=1,s=>delete s[f.kind+'_capability'].cooldown_ms,s=>s.world.skills_snapshot_complete=false,
    s=>s.world.skills=[],s=>s.world.skills.push(copy(s.world.skills[0])),s=>s.world.skills[0].skill=true,
    ...[0,-1,true,false,'1',1.5,99,null,undefined].flatMap(level=>[s=>s[f.kind+'_capability'].level=level,s=>s.world.skills[0].level=level]),
    ...['skill','mp_cost','max_distance','cooldown_ms',...(f.skill!==8?['duration_ms']:[])].flatMap(key=>[s=>s[f.kind+'_capability'][key]++,s=>s[f.kind+'_capability'][key]=true,s=>s[f.kind+'_capability'][key]=String(p[key])]),
    s=>s[f.kind+'_capability'].target='self'];
   for(const edit of mutations){const s=state(f,p);edit(s);const x=setup(f,s);assert.equal(x.ui.getProfile(),null);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
   for(const other of f.profiles.filter(q=>q.level!==p.level)){
    const s=state(f,p);s[f.kind+'_capability']=copy(other);const x=setup(f,s);
    assert.equal(x.ui.getProfile(),null);assert.equal(x.ui.select(other.level),false);await x.ui.confirm();assert.equal(x.calls.length,0);
   }
  }
  const p=f.profiles.at(-1),x=setup(f,state(f,p));assert.equal(x.ui.select(1),true);
  const pending=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected.level,p.level,'selection arguments cannot select a lower level');
  x.event(receipt(f,r.body,'rejected'));r.resolve({});await pending;
 });
 test(`${f.kind}: getProfile copies current binding without shared-gate recursion`,()=>{
  const x=setup(f);x.view[f.gate]=()=>{throw Error('getProfile must not call shared gate')};
  const p=x.ui.getProfile();p.level=99;p.mp_cost=1;assert.deepEqual(copy(x.ui.getProfile()),f.profiles[0]);
  x.live.ready=false;assert.equal(x.ui.getProfile(),null);x.live.ready=true;x.live.generation++;assert.equal(x.ui.getProfile(),null);
  x.live.generation--;x.live.epoch++;assert.equal(x.ui.getProfile(),null);x.live.epoch--;x.ui.world.player.entity_id++;assert.equal(x.ui.getProfile(),null);
  x.ui.world.player.entity_id--;x.ui.world.map='058';assert.equal(x.ui.getProfile(),null);
 });
 test(`${f.kind}: a changed learned level/configuration invalidates a frozen preview`,async()=>{
  for(let i=0;i<f.profiles.length;i++){
   const p=f.profiles[i],next=f.profiles[(i+1)%f.profiles.length];
   for(const edit of [x=>changeLevel(x,f,next),x=>x.ui.world.skills[0].level=next.level,x=>x.ui.capability=copy(next),
    x=>x.ui.capability.cooldown_ms++,x=>x.ui.world=copy(x.ui.world),x=>x.live.generation++,x=>x.live.epoch++,x=>x.ui.world.entities['4:17'].entry_generation++]){
    const x=setup(f,state(f,p));assert.equal(x.ui.select(),true);edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);
   }
  }
 });
 test(`${f.kind}: in-flight receipts freeze level and cost across all level changes`,async()=>{
  for(let i=0;i<f.profiles.length;i++){
   const p=f.profiles[i],next=f.profiles[(i+1)%f.profiles.length],x=setup(f,state(f,p));x.ui.select();const pending=x.ui.confirm(),r=x.calls[0];
   changeLevel(x,f,next);assert.equal(x.ui.flight.level,p.level);assert.equal(x.ui.select(),false);
   const wrong=receipt(f,{...r.body,expected:{...r.body.expected,level:next.level}},'confirmed');
   x.event(wrong);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
   x.event({...receipt(f,r.body,'confirmed'),expected:{mp:140,cost:next.mp_cost}});assert.equal(x.ui.operation,null);
   x.event(receipt(f,r.body));assert.equal(x.ui.operation.level,p.level);assert.equal(x.ui.flight.level,p.level);
   x.event(wrong);assert.equal(x.ui.operation.status,'pending');
   x.event(receipt(f,r.body,'confirmed'));r.resolve(wrong);await pending;
   assert.equal(x.ui.operation.level,p.level);assert.equal(x.ui.operation.expected.cost,p.mp_cost);assert.equal(x.ui.busy,false);
   assert.ok(x.node('status').textContent.includes(p.level+' 级'+f.name+'记录'));assert.ok(x.node('status').textContent.includes('当前已学 '+next.level+' 级'));
   assert.equal(x.ui.select(),true);const following=x.ui.confirm(),r2=x.calls[1];assert.equal(r2.body.expected.level,next.level);
   x.event(receipt(f,r.body,'confirmed'));assert.equal(x.ui.operation,null,'old result cannot acknowledge a new level cast');
   x.event(receipt(f,r2.body,'rejected'));r2.resolve({});await following;assert.equal(x.calls.length,2);
  }
 });
 test(`${f.kind}: old-level recovery/history stays frozen and stale stream or HTTP cannot complete`,async()=>{
  const p=f.profiles[0],next=f.profiles[1],x=setup(f);x.ui.select();const pending=x.ui.confirm(),r=x.calls[0];
  x.event(receipt(f,r.body));x.live.generation++;x.ui.clear();const s=state(f,next);s.last_event_id=20;s.world.skill_operation=receipt(f,r.body);x.ui.sync(s);
  assert.equal(x.ui.flight.level,p.level);assert.equal(x.ui.operation.expected.cost,p.mp_cost);assert.equal(x.ui.busy,true);
  x.event(receipt(f,r.body,'confirmed'),{id:21},1);x.event(receipt(f,r.body,'confirmed'),{id:19});assert.equal(x.ui.operation.status,'pending');
  r.resolve(receipt(f,r.body,'confirmed'));await pending;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
  const wrong=receipt(f,{...r.body,expected:{...r.body.expected,level:next.level}},'confirmed');
  s.last_event_id=22;s.world.skill_operation=wrong;x.ui.sync(s);assert.equal(x.ui.operation.status,'pending');
  s.last_event_id=23;s.world.skill_operation=receipt(f,r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.operation.level,p.level);assert.equal(x.ui.busy,false);
  x.live.epoch=4;const history=state(f,next);history.epoch=4;history.last_event_id=24;history.world.skill_operation={...receipt(f,r.body,'confirmed'),prior_session:true};x.ui.sync(history);
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.equal(x.ui.previousOperation.level,p.level);
  assert.match(x.node('status').textContent,/上次.*1 级.*不确认当前施放/);assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
 });
 test(`${f.kind}: low-level shared lock, explicit refusals and unknown results retain authority`,async()=>{
  for(const p of f.profiles){
   const x=setup(f,state(f,p));x.shared='等待其他操作';assert.equal(x.ui.select(),false);x.shared='';assert.equal(x.ui.select(),true);
   x.shared='等待其他操作';await x.ui.confirm();assert.equal(x.calls.length,0);x.shared='';
   const pending=x.ui.confirm(),r=x.calls[0];x.event(receipt(f,r.body,'rejected'));r.resolve({});await pending;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
   x.ui.select();const unknown=x.ui.confirm(),r2=x.calls[1];x.event({...receipt(f,r2.body,'unconfirmed'),raw_result:14});r2.resolve(receipt(f,r2.body,'confirmed'));await unknown;
   assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.refreshes,1);await x.ui.confirm();assert.equal(x.calls.length,2);
  }
  const x=setup(f);x.ui.select();const pending=x.ui.confirm(),r=x.calls[0];r.resolve(receipt(f,r.body,'confirmed'));await pending;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.equal(x.calls.length,1);
 });
 test(`${f.kind}: receipts reject unknown levels and mismatched cost without accepting synthetic results`,async()=>{
  const x=setup(f);x.ui.select();const pending=x.ui.confirm(),r=x.calls[0];
  for(const level of [true,false,0,-1,'1',1.5,99,null,undefined]){x.event({...receipt(f,r.body,'confirmed'),level});assert.equal(x.ui.operation,null)}
  for(const cost of [true,0,'15',65535]){x.event({...receipt(f,r.body,'confirmed'),expected:{mp:140,cost}});assert.equal(x.ui.operation,null)}
  x.event({...receipt(f,r.body,'confirmed'),expected:{mp:f.profiles[0].mp_cost-1,cost:f.profiles[0].mp_cost}});assert.equal(x.ui.operation,null);
  x.event(receipt(f,r.body,'confirmed'));r.resolve({});await pending;assert.equal(x.ui.busy,false);
 });
}
for(const f of families)test(`${f.kind}: current skill-state capability updates level without refresh; stale metadata cannot restore it`,()=>{
 const x=setup(f),p=f.profiles[1];assert.equal(x.ui.select(),true);
 x.ui.world.skills=[{skill:f.skill,level:p.level}];
 x.ui.event({type:'skills_state',epoch:3,id:10,[f.kind+'_capability']:copy(p)});
 assert.equal(x.ui.preview,null);assert.deepEqual(copy(x.ui.getProfile()),p);assert.equal(x.calls.length,0);assert.equal(x.refreshes,0);
 for(const e of [{epoch:2,id:11},{epoch:4,id:11},{epoch:3,id:9},{epoch:3,id:10}])x.ui.event({type:'skills_state',...e,[f.kind+'_capability']:copy(f.profiles[0])});
 x.ui.event({type:'skills_state',epoch:3,id:11,[f.kind+'_capability']:copy(f.profiles[0])},0);
 assert.deepEqual(copy(x.ui.getProfile()),p);
 x.ui.event({type:'skills_state',epoch:3,id:12,[f.kind+'_capability']:{...p,mp_cost:true}});assert.equal(x.ui.getProfile(),null);
 x.ui.event({type:'skills_state',epoch:3,id:13,[f.kind+'_capability']:copy(p)});assert.equal(x.ui.getProfile().level,p.level);
 x.ui.world.skills_snapshot_complete=false;x.ui.event({type:'skills_state',epoch:3,id:14,[f.kind+'_capability']:null});assert.equal(x.ui.getProfile(),null);assert.equal(x.calls.length,0);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} target skill family UI tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
