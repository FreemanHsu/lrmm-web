'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{
 constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}
 replaceChildren(...children){this.children=children}
 set innerHTML(_){throw Error('Unsafe HTML')}
}
const stats=(hp=50,mp=140,maxHP=60,maxMP=200)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,maxHP,maxMP];
const pet=kind=>({storage:0,slot:kind,generation:kind+7,resource:208+kind,name:'宠物 <img onerror=x> '+kind,hp:40+kind,max_hp:120,status:0,stats_current:true,stats:stats(40+kind,10,120,30)});
const profile=(level=2)=>({skill:12,level,target:'own_area_center',mp_cost:level===1?70:100,max_distance:8,target_range:4,cooldown_ms:level===1?6000:5000,duration_ms:0});
const identity=(kind=3,id=22)=>({kind,id,generation:kind===3?0:kind+7,resource:kind===3?0:kind+208});
const row=(kind=3,id=22)=>({kind,id,raw_result:1,value:123,target:id===22&&kind<=3?identity(kind):null,hp_observed:id===22&&kind<=3?true:null});
const state=(level=2)=>({epoch:3,last_event_id:5,area_heal_capability:profile(level),world:{map:'057',player:{entity_id:22,hp:50,max_hp:60,status:0,stats:stats()},skills_snapshot_complete:true,skills:[{skill:12,level}],pets_snapshot_complete:true,pets:{'0:0':pet(0),'0:1':pet(1),'0:2':pet(2),'1:0':{...pet(0),storage:1}},combat:{target:null},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'area_heal',epoch:body.epoch,request_id:body.request_id,skill:12,level:body.expected.level,target:copy(body.target),expected:{mp:body.expected.mp,cost:body.expected.level===1?70:100},status,mp_observed:status==='confirmed',area_observed:status==='confirmed',results:status==='confirmed'?[row(),row(0),row(1,99)]:[],started_ms:123.5,...(status==='confirmed'?{raw_result:1}:status==='rejected'?{raw_result:4}:{})});
function setup(s=state()){
 const nodes=new Map(['target','select','confirm','cancel','preview','status','results'].map(k=>['area-heal-'+k,new Element])),calls=[];
 let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{createElement:()=>new Element,getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'area-heal-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/area-heal-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,cell:[100+slot,100],target:[100+slot,100],position_valid:true}]))};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));
 live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,areaHealGate:()=>shared},ui=new context.window.AreaHealUI(view);ui.sync(s);
 return {ui,live,view,calls,node:id=>nodes.get('area-heal-'+id),choose:kind=>{nodes.get('area-heal-target').value=String(kind);nodes.get('area-heal-target').onchange()},event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('partial SSE and a matching HTTP reply preserve the stream until the actual receipt',async()=>{
 for(const first of ['http','mp','list']){
  const x=setup();let check;
  x.live.waitForAreaReceipt=fn=>{check=fn};
  x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
  if(first==='mp')x.event({...receipt(r.body),mp_observed:true});
  if(first==='list')x.event({...receipt(r.body),raw_result:1,area_observed:true});
  r.resolve(receipt(r.body,'pending'));await p;
  assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);
  assert.equal(typeof check,'function');
  x.event(receipt(r.body,'confirmed'));check();
  assert.equal(x.refreshes,0);assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);
 }
 for(const change of ['none','stream','actor']){
  const x=setup();let check;
  x.live.waitForAreaReceipt=fn=>{check=fn};
  x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
  r.resolve(receipt(r.body,'confirmed'));await p;
  assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);
  if(change==='stream')x.live.generation++;
  if(change==='actor')x.ui.world.player.entity_id++;
  check();check();await x.ui.confirm();
  assert.equal(x.refreshes,change==='none'?1:0);assert.equal(x.calls.length,1);
 }
});
test('self and all active pets are selectable; DOM change and cancel never POST',async()=>{
 assert.equal(typeof require('../../web/area-heal-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 assert.deepEqual(x.node('target').children.map(n=>n.value),['3','0','1','2']);
 for(const kind of [3,0,1,2]){x.choose(kind);assert.equal(x.ui.preview,null);assert.equal(x.ui.select(),true);assert.deepEqual(copy(x.ui.preview.target),identity(kind));assert.match(x.node('preview').textContent,/100 MP.*满 HP/);if(kind<3)assert.match(x.node('preview').textContent,/<img onerror=x>/);x.ui.cancel();await x.ui.confirm()}
 x.ui.selectTarget();assert.equal(x.ui.preview.target.kind,3);x.choose(0);assert.equal(x.ui.preview,null);
 assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
});
test('both current learned levels send exactly one fixed intent and never predict stats',async()=>{
 for(const level of [1,2])for(const kind of [3,0,1,2]){
  const x=setup(state(level)),before=copy(x.ui.world);assert.equal(x.ui.selectTarget(kind),true);
  const p=x.node('confirm').onclick(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();
  assert.equal(x.ui.selectTarget(),false);assert.equal(x.calls.length,1);
  assert.equal(r.path,'/api/skill/area-heal');
  assert.deepEqual(r.body,{epoch:3,request_id:'area-heal-1',expected:{skill:12,level,mp:140},target:identity(kind)});
  x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
  x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.deepEqual(copy(x.ui.world),before);
  assert.match(x.node('status').textContent,/名单内自有对象 HP 均已核实/);
 }
});
test('exact two-level capability and complete learned state fail closed',async()=>{
 const edits=[s=>delete s.area_heal_capability,s=>s.area_heal_capability.extra=1,s=>s.area_heal_capability.skill=11,s=>s.area_heal_capability.level=3,s=>s.area_heal_capability.level='2',s=>s.area_heal_capability.target='self',s=>s.area_heal_capability.mp_cost=70,s=>s.area_heal_capability.max_distance=9,s=>s.area_heal_capability.target_range=5,s=>s.area_heal_capability.cooldown_ms=6000,s=>s.area_heal_capability.duration_ms=1,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills[0].level=1,s=>s.world.skills.push({skill:12,level:2})];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.getProfile(),null);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.view.areaHealGate=()=>{throw Error('must not recurse')};const p=x.ui.getProfile();p.mp_cost=0;assert.equal(x.ui.getProfile().mp_cost,100);
});
test('owner complete stats, safe identity, MP and live binding are required',async()=>{
 const edits=[s=>s.world.player.stats[11]=99,s=>s.world.player.stats[11]=201,s=>s.world.player.stats[0]=-1,s=>s.world.player.stats.pop(),s=>s.world.player.hp=49,s=>s.world.player.max_hp=59,s=>s.world.player.status=1,s=>s.world.player.stats[10]=0,s=>s.world.player.entity_id=1024,s=>s.world.player.entity_id=-1,s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 for(const id of [0,1023]){const s=state();s.world.player.entity_id=id;assert.equal(setup(s).ui.select(),true)}
 const x=setup();x.live.ready=false;assert.equal(x.ui.select(),false);
});
test('only complete live active pet identity is offered; no pocket or foreign targets',async()=>{
 const edits=[p=>p.storage=1,p=>p.slot=1,p=>p.generation=0,p=>p.generation='7',p=>p.resource=0,p=>p.stats_current=false,p=>p.stats_current=1,p=>p.hp=0,p=>p.max_hp=119,p=>p.stats.pop(),p=>p.stats[2]=null,p=>p.status=1];
 for(const edit of edits){const s=state();edit(s.world.pets['0:0']);const x=setup(s);assert.equal(x.ui.selectTarget(0),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const s=state();s.world.pets_snapshot_complete=false;const x=setup(s);assert.equal(x.ui.selectTarget(0),false);assert.equal(x.ui.selectTarget(),true);x.ui.cancel();
 for(const invalid of [-1,4,255,'0',null,{},NaN])assert.equal(x.ui.selectTarget(invalid),false);
 for(const key of ['01','4','0:22','1:0']){x.choose(key);assert.equal(x.ui.select(),false)}
});
test('authoritative static positions, current motion generation and distance <=8 are required',async()=>{
 const edits=[x=>x.live.motion.delete(0),x=>x.live.motion.delete(1),x=>x.live.motion.get(0).slot=1,x=>x.live.motion.get(0).generation=1,x=>x.live.motion.get(1).generation=8,x=>x.live.motion.get(1).position_valid=false,x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(1).target=[102,100],x=>x.live.motion.get(0).cell=[-1,100],x=>x.live.pending.add(1),x=>Object.assign(x.live.motion.get(1),{cell:[109,109],target:[109,109]}),x=>x.ui.world.combat.target='4:17'];
 for(const edit of edits){const x=setup();edit(x);assert.equal(x.ui.selectTarget(0),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();Object.assign(x.live.motion.get(1),{cell:[108,108],target:[108,108]});assert.equal(x.ui.selectTarget(0),true);x.ui.cancel();
 x.live.motion.delete(1);assert.equal(x.ui.selectTarget(),true,'self does not need unrelated pet position');
});
test('shared gate fails closed; busy and profile never call gate',async()=>{
 const x=setup();delete x.view.areaHealGate;assert.equal(x.ui.select(),false);x.view.areaHealGate=()=>'';x.ui.select();
 x.view.areaHealGate=()=>{throw Error('recursive busy')};assert.equal(x.ui.busy,true);assert.equal(x.ui.getProfile().skill,12);
 for(const value of [undefined,null,false,'移动中','等待资产结果']){x.view.areaHealGate=()=>value;await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
});
test('preview invalidates on MP, capability, identity, context and selection change',async()=>{
 const edits=[x=>x.ui.world.player.stats[11]--,x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].resource++,x=>delete x.ui.world.pets['0:0'],x=>x.ui.world.pets['0:0'].status=1,x=>x.ui.world.skills[0].level=1,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.capability=null,x=>x.choose(1)];
 for(const edit of edits){const x=setup();x.ui.selectTarget(0);edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
 const x=setup();x.ui.selectTarget(0);const p=x.ui.world.pets['0:0'];p.hp++;p.stats[10]++;x.ui.paint();assert.equal(x.ui.previewValid(),true,'natural authoritative HP updates need no guessed heal delta');x.ui.cancel();
});
test('skills_state uses the exact capability key and rejects stale or malformed updates',()=>{
 const x=setup();x.ui.select();
 x.ui.event({type:'skills_state',epoch:2,id:6,area_heal_capability:null});assert.equal(x.ui.previewValid(),true);
 x.ui.event({type:'skills_state',epoch:3,id:6,area_heal_capability:{...profile(),target_range:5}});
 assert.equal(x.ui.preview,null);assert.equal(x.ui.getProfile(),null);
 x.ui.event({type:'skills_state',epoch:3,id:7,area_heal_capability:profile(1)});assert.equal(x.ui.getProfile(),null);
 x.ui.world.skills[0].level=1;x.ui.event({type:'skills_state',epoch:3,id:8,area_heal_capability:profile(1)});assert.equal(x.ui.getProfile().level,1);assert.equal(x.ui.select(),true);
});
test('strict envelope rejects wrong skill, owner, intent, cost and incomplete confirmations',async()=>{
 const edits=[o=>o.kind='area_stun',o=>o.skill=11,o=>o.level=1,o=>o.level='2',o=>o.request_id='other',o=>o.epoch++,o=>o.target.id++,o=>o.target.kind=4,o=>o.target.generation=1,o=>o.target.resource=1,o=>o.target.extra=0,o=>o.expected.mp--,o=>o.expected.cost=70,o=>o.expected.hp=50,o=>o.mp_observed=false,o=>o.area_observed=false,o=>o.area_observed=1,o=>o.raw_result=0,o=>delete o.raw_result,o=>o.prior_session=true,o=>o.started_ms=Infinity,o=>o.value=50,o=>o.extra=1];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('each of six result fields is strict; own null/false HP can never confirm',async()=>{
 const edits=[r=>delete r.value,r=>r.value=-1,r=>r.value=65536,r=>r.value='123',r=>r.kind=5,r=>r.id=8192,r=>r.raw_result=14,r=>r.raw_result=2,r=>r.hp_observed=false,r=>r.hp_observed=null,r=>r.hp_observed=1,r=>r.target=null,r=>r.target.kind=0,r=>r.target.id=23,r=>r.target.generation=1,r=>r.target.resource=1,r=>r.target.extra=0,r=>r.hp=60,r=>r.extra=1];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op.results[0]);x.event(op);assert.equal(x.ui.operation,null)}
 const duplicate=receipt(r.body,'confirmed');duplicate.results.push(copy(duplicate.results[0]));x.event(duplicate);assert.equal(x.ui.operation,null);
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
});
test('actual 95 rows preserve nominal values and foreign identities without mutating any HP',async()=>{
 const x=setup(),before=copy(x.ui.world);x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 op.results=[{...row(),value:0},{...row(0),value:65535},row(2),row(0,8191),row(3,99),row(2,900)];
 x.event(op);r.resolve({});await p;assert.equal(x.ui.operation.results.length,6);assert.deepEqual(copy(x.ui.world),before);
 assert.match(x.node('results').textContent,/名义治疗值 0（非净恢复量）/);assert.match(x.node('results').textContent,/名义治疗值 65535/);
 assert.equal((x.node('results').textContent.match(/远端仅服务器报告/g)||[]).length,3);
 assert.match(x.node('results').textContent,/当前权威 HP 50\/60/);
 assert.equal(x.ui.world.entities,undefined);assert.equal(x.ui.world.active_skills,undefined);
});
test('foreign rows require null target and null HP; same slot never claims own pet',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 for(const edit of [a=>a.hp_observed=false,a=>a.hp_observed=true,a=>a.target=identity(0),a=>a.target=identity(0,99)]){
  const op=receipt(r.body,'confirmed');op.results=[row(0,99)];edit(op.results[0]);x.event(op);assert.equal(x.ui.operation,null)
 }
 const op=receipt(r.body,'confirmed');op.results=[row(0,99)];x.event(op);r.resolve({});await p;
 assert.equal(x.ui.busy,false);assert.match(x.node('results').textContent,/远端对象 0:99.*远端仅服务器报告/);assert.doesNotMatch(x.node('results').textContent,/当前权威 HP/);
});
test('unknown own row stays own and unconfirmed; missing HP never filled from world',async()=>{
 for(const unresolvedRow of [{...row(0),hp_observed:false},{...row(0),target:null,hp_observed:null}]){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
  const op={...receipt(r.body,'confirmed'),results:[unresolvedRow]};x.event(op);assert.equal(x.ui.operation,null);
  op.status='pending';x.event(op);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
  const text=x.node('results').textContent;assert.match(text,/等待 HP 观察|自有身份未归属/);assert.doesNotMatch(text,/远端仅服务器报告/);
  const s=state();s.last_event_id=50;s.world.player.stats[11]=40;s.world.pets['0:0'].hp=120;s.world.pets['0:0'].stats[10]=120;x.ui.sync(s);
  assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.results[0].hp_observed,unresolvedRow.hp_observed);
  r.resolve({});await p;assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);
 }
});
test('full HP same-value observations are valid but values alone never ACK',async()=>{
 const s=state();s.world.player.hp=60;s.world.player.stats[10]=60;s.world.pets['0:0'].hp=120;s.world.pets['0:0'].stats[10]=120;
 const x=setup(s),before=copy(x.ui.world);assert.equal(x.ui.select(),true);assert.match(x.node('preview').textContent,/满 HP 仍消耗 MP/);
 const p=x.ui.confirm(),r=x.calls[0];x.ui.event({type:'stats',epoch:3,id:6});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'confirmed'),{id:7});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.deepEqual(copy(x.ui.world),before);
});
test('empty actual list has no invented HP obligations and result14 cannot confirm',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');op.results=[];
 x.event(op);r.resolve({});await p;assert.equal(x.ui.busy,false);assert.match(x.node('results').textContent,/0 个对象/);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0],resisted=receipt(a.body,'confirmed');resisted.results[0].raw_result=14;
 y.event(resisted);assert.equal(y.ui.operation,null);resisted.status='unconfirmed';y.event(resisted);a.resolve({});await q;
 assert.equal(y.ui.busy,true);assert.match(y.node('results').textContent,/服务器返回抵挡码/);
});
test('monster rows remain diagnostics but cannot confirm even with foreign identity',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');op.results=[row(4,22)];
 x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 op.status='unconfirmed';x.event(op);r.resolve({});await p;assert.equal(x.ui.operation.status,'unconfirmed');assert.match(x.node('results').textContent,/远端对象 4:22/);
});
test('result center identity must match the frozen intent generation and resource',async()=>{
 const x=setup();x.ui.selectTarget(0);const p=x.ui.confirm(),r=x.calls[0];
 for(const key of ['generation','resource']){const op=receipt(r.body,'confirmed');op.results[1].target[key]++;x.event(op);assert.equal(x.ui.operation,null)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
 x.ui.world.pets['0:0'].stats_current=false;x.ui.paint();assert.match(x.node('results').textContent.split('\n')[1],/当前权威 HP 待同步/);
});
test('old pet generations keep history without claiming replacement HP or clearing receipt on select',async()=>{
 const x=setup();x.ui.selectTarget(0);const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
 const old=copy(x.ui.operation);x.ui.world.pets['0:0']={...pet(0),generation:20,hp:120,stats:stats(120,10,120,30)};x.live.motion.get(1).generation=20;
 const before=copy(x.ui.world);x.choose(1);
 assert.deepEqual(copy(x.ui.operation),old);assert.equal(x.ui.preview,null);assert.match(x.node('status').textContent,/历史收据.*不归属于当前/);
 const petLine=x.node('results').textContent.split('\n')[1];assert.match(petLine,/历史身份/);assert.doesNotMatch(petLine,/120\/120/);assert.deepEqual(copy(x.ui.world),before);
 delete x.ui.world.pets['0:0'];x.ui.paint();assert.match(x.node('results').textContent.split('\n')[1],/历史身份/);
});
test('HTTP receipt or loss reads once without ACK, optimistic HP or resend',async()=>{
 for(const success of [true,false]){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));
  await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
  await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
});
test('only proven early2/4/6 refusal releases; random and unknown codes remain unresolved',async()=>{
 for(const code of [2,4,6]){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
 }
 for(const code of [0,3,5,7,8,9,14,255]){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});assert.equal(x.ui.operation,null);
  x.event({...receipt(r.body,'unconfirmed'),raw_result:code});r.resolve({});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 }
});
test('terminal SSE wins against late pending, other terminal and every HTTP outcome',async()=>{
 for(const status of ['confirmed','rejected','unconfirmed','conflict'])for(const outcome of ['ok','rejected','lost']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));
  if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejected'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,!['confirmed','rejected'].includes(status));assert.equal(x.refreshes,['confirmed','rejected'].includes(status)?0:1);
 }
});
test('gateway rejection only releases before receipt; delayed ACK remains retired',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('<private>'),{serverRejected:true}));await p;
 assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/网关未提交/);assert.doesNotMatch(x.node('status').textContent,/private/);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.busy,true);assert.equal(y.ui.operation.status,'pending');
});
test('same-session recovery retains unresolved lock; old stream HTTP/SSE cannot alter it',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);
 const s=state();s.last_event_id=11;x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:12},1);assert.equal(x.ui.operation,null);
 r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);
 s.last_event_id=13;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
 const stale=state();stale.last_event_id=12;stale.world.skill_operation=receipt(r.body);x.ui.sync(stale);assert.equal(x.ui.operation.status,'confirmed');
});
test('new epoch/map/owner retires old request; prior_session is read-only history',async()=>{
 for(const key of ['epoch','map','actor']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],s=state();
  if(key==='epoch'){x.live.epoch=4;s.epoch=4}else if(key==='map')s.world.map='058';else s.world.player.entity_id=23;
  s.last_event_id=20;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:21});
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.reject(Error('old'));await p;assert.equal(x.refreshes,0);
 }
 const x=setup(),s=state();x.live.epoch=4;s.epoch=4;
 s.world.skill_operation={...receipt({epoch:3,request_id:'prior',target:identity(),expected:{level:2,mp:140}},'confirmed'),prior_session:true};
 x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/上次.*不确认当前/);
 assert.doesNotMatch(x.node('results').textContent,/当前权威 HP/);assert.equal(x.refreshes,0);
});
test('stale event ids, missing epoch and wrong stream fail closed',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const patch of [{id:5},{id:-1},{id:'6'},{epoch:2},{stream:0},{epoch:undefined}]){x.event(op,patch);assert.equal(x.ui.operation,null)}
 x.event(op);r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('offline clear keeps pending locked; refresh failure never leaks details or retries',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.ready=false;x.ui.event({type:'phase',phase:'offline',epoch:3,id:9});
 assert.equal(x.ui.busy,true);assert.equal(x.node('target').disabled,true);assert.equal(x.ui.preview,null);r.resolve({});await p;assert.equal(x.refreshes,0);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.live.refresh=()=>Promise.reject(Error('private'));a.reject(Error('lost'));await q;
 assert.equal(y.ui.busy,true);assert.match(y.node('status').textContent,/同步未完成/);assert.doesNotMatch(y.node('status').textContent,/private/);assert.equal(y.calls.length,1);
});
test('older finished receipt cannot replace a newer flight',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),a=x.calls[0];x.event(receipt(a.body,'confirmed'));a.resolve({});await p;
 x.ui.select();const q=x.ui.confirm(),b=x.calls[1];x.event(receipt(a.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.flight.request_id,b.body.request_id);
 x.event(receipt(b.body,'confirmed'));b.resolve({});await q;assert.equal(x.calls.length,2);
});
test('ambiguous actual95 keeps diagnostic rows even without successful area evidence',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 const op={...receipt(r.body,'unconfirmed'),raw_result:1,results:[{...row(4,77),raw_result:14}]};
 x.event(op);assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.ui.operation.results[0].value,123);
 assert.equal(x.ui.busy,true);r.resolve({});await p;assert.equal(x.calls.length,1);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(tests.length+' area-heal UI tests passed')})().catch(error=>{console.error(error);process.exitCode=1});
