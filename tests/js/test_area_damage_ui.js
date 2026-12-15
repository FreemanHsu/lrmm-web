'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const stats=(hp=50,mp=140)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,60,200];
const monster=()=>({kind:4,id:17,key:'4:17',resource:208,entry_generation:7,name:'怪物 <img onerror=x>',hp:40,max_hp:120,status:0,cell:[101,100],target:[101,100],received_ms:1234.5678});
const state=()=>({epoch:3,last_event_id:5,area_damage_capability:{skill:13,level:1,target:'monster',mp_cost:70,max_distance:8,target_range:4,cooldown_ms:6000,duration_ms:0},world:{map:'057',player:{entity_id:22,hp:50,max_hp:60,status:0,stats:stats()},skills_snapshot_complete:true,skills:[{skill:13,level:1}],entities:{'4:17':monster()},combat:{target:null},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'area_damage',epoch:body.epoch,request_id:body.request_id,skill:13,level:body.expected.level||1,target:copy(body.target),expected:{mp:body.expected.mp,cost:body.expected.level===2?100:70},status,mp_observed:status==='confirmed',area_observed:status==='confirmed',results:[],started_ms:123.5,...(status==='confirmed'?{raw_result:1}:status==='rejected'?{raw_result:4}:status==='failed'?{raw_result:0,failure_reason:'random_failure'}:{})});
function setup(s=state()){
 const nodes=new Map(['title','target','select','confirm','cancel','preview','status','state','results'].map(k=>['area-damage-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='',chosen=s.world?.entities?.['4:17'];
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'area-damage-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/area-damage-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([[0,{slot:0,generation:0,cell:[100,100],target:[100,100],position_valid:true}]])};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,areaDamageGate:()=>shared,getTarget:()=>chosen},ui=new context.window.AreaDamageUI(view);ui.sync(s);
 return {ui,live,view,calls,node:id=>nodes.get('area-damage-'+id),choose:p=>{chosen=p;ui.paint()},event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation),get refreshes(){return refreshes},set shared(x){shared=x}};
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
test('13-bit own source identity permits 1024..8191 without widening monster IDs',()=>{for(const id of [1024,8191]){const s=state();s.world.player.entity_id=id;const x=setup(s);assert.equal(x.ui.select(),true)}});
test('normal selection displays name, current HP and cost safely; cancel sends zero POST',async()=>{
 assert.equal(typeof require('../../web/area-damage-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 x.node('select').onclick();assert.match(x.node('target').textContent,/怪物 <img onerror=x>.*40\/120/);assert.match(x.node('preview').textContent,/70 MP/);
 x.node('cancel').onclick();await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
 x.choose(null);assert.equal(x.ui.select(),false);assert.equal(x.node('confirm').disabled,true);
});
test('one exact POST per confirmation, no automatic movement or local HP/MP changes',async()=>{
 const x=setup(),before=copy(x.ui.world);x.node('select').onclick();const p=x.node('confirm').onclick(),r=x.calls[0];
 await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.select(),false);assert.equal(x.calls.length,1);
 assert.equal(r.path,'/api/skill/area-damage');assert.deepEqual(r.body,{epoch:3,request_id:'area-damage-1',expected:{skill:13,level:1,mp:140},target:{key:'4:17',resource:208,entry_generation:7}});
 x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器已确认爆裂火焰/);assert.deepEqual(copy(x.ui.world),before);
});
test('missing or mismatched fixed capability, skills and owner stats fail closed',async()=>{
 const edits=[s=>delete s.area_damage_capability,s=>s.area_damage_capability.extra=1,s=>s.area_damage_capability.skill=6,s=>s.area_damage_capability.level=4,s=>s.area_damage_capability.target='self',s=>s.area_damage_capability.mp_cost=89,s=>s.area_damage_capability.max_distance=9,s=>s.area_damage_capability.cooldown_ms=4000,s=>s.area_damage_capability.duration_ms=5000,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills[0].level=4,s=>s.world.skills.push({skill:13,level:1}),s=>s.world.player.stats[11]=69,s=>s.world.player.stats[11]=201,s=>s.world.player.stats[0]=-1,s=>s.world.player.stats.pop(),s=>s.world.player.hp=49,s=>s.world.player.status=1,s=>s.world.player.stats[10]=0,s=>s.world.player.entity_id=8192,s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.live.ready=false;assert.equal(x.ui.select(),false);
});
test('only current kind4 with canonical id and generation is selectable',async()=>{
 const edits=[p=>p.kind=3,p=>p.id=18,p=>p.key='4:017',p=>p.key='4:1024',p=>p.entry_generation=0,p=>p.entry_generation='7',p=>p.resource=0,p=>p.hp=0,p=>p.hp=121,p=>p.max_hp=65536,p=>p.status=1];
 for(const edit of edits){const s=state();edit(s.world.entities['4:17']);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.choose(copy(x.ui.world.entities['4:17']));assert.equal(x.ui.select(),true);x.ui.cancel();
 x.choose({...monster(),entry_generation:6});assert.equal(x.ui.select(),false);x.choose({...monster(),resource:209});assert.equal(x.ui.select(),false);
 delete x.ui.world.entities['4:17'];assert.equal(x.ui.select(),false);
 for(const id of [0,1023]){const s=state(),m=monster();m.id=id;m.key='4:'+id;s.world.entities={[m.key]:m};const y=setup(s);y.choose(m);assert.equal(y.ui.select(),true)}
});
test('owner authoritative static position, monster static cell and Chebyshev <=8 are required',async()=>{
 const edits=[x=>x.live.motion.delete(0),x=>x.live.motion.get(0).slot=1,x=>x.live.motion.get(0).generation=1,x=>x.live.motion.get(0).position_valid=false,x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(0).target=[102,100],x=>x.live.motion.get(0).cell=[-1,100],x=>x.live.pending.add(1),x=>x.ui.world.entities['4:17'].target=[102,100],x=>x.ui.world.entities['4:17'].cell=[256,100],x=>{delete x.ui.world.entities['4:17'].target;x.ui.world.entities['4:17'].deadline=123},x=>Object.assign(x.ui.world.entities['4:17'],{cell:[109,109],target:[109,109]}),x=>x.ui.world.combat.target='4:17'];
 for(const edit of edits){const x=setup();edit(x);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();Object.assign(x.ui.world.entities['4:17'],{cell:[108,108],target:[108,108]});assert.equal(x.ui.select(),true);
});
test('static6A/B monster lacks target/deadline; partial moving record fails closed',async()=>{
 const s=state();delete s.world.entities['4:17'].target;const x=setup(s);assert.equal(x.ui.select(),true);x.ui.cancel();
 x.ui.world.entities['4:17'].deadline=123;assert.equal(x.ui.select(),false);
 delete x.ui.world.entities['4:17'].deadline;x.ui.world.entities['4:17'].target=undefined;assert.equal(x.ui.select(),false);
 delete x.ui.world.entities['4:17'].target;delete x.live.motion.get(0).target;assert.equal(x.ui.select(),false,'owner still needs explicit current stationary motion');
 assert.equal(x.calls.length,0);
});
test('shared gate is fail closed and busy getter never calls the gate',async()=>{
 const x=setup();delete x.view.areaDamageGate;assert.equal(x.ui.select(),false);x.view.areaDamageGate=()=>'';x.ui.select();x.view.areaDamageGate=()=>{throw Error('recursive busy')};assert.equal(x.ui.busy,true);
 for(const value of [undefined,null,false,'移动中','等待资产结果']){x.view.areaDamageGate=()=>value;await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
});
test('preview freezes MP and target identity but allows current nonlethal HP updates',async()=>{
 const edits=[x=>x.ui.world.player.stats[11]--,x=>x.ui.world.entities['4:17'].entry_generation++,x=>x.ui.world.entities['4:17'].resource++,x=>delete x.ui.world.entities['4:17'],x=>x.ui.world.entities['4:17'].hp=0,x=>x.ui.world.entities['4:17'].status=1,x=>x.ui.world.skills[0].level++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.capability=null];
 for(const edit of edits){const x=setup();x.ui.select();edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
 const x=setup();x.ui.select();x.ui.world.entities['4:17'].hp=20;x.ui.paint();assert.equal(x.ui.previewValid(),true);assert.match(x.node('preview').textContent,/20\/120/);x.ui.cancel();
});
test('selection switch invalidates preview even when the old monster remains',async()=>{
 const x=setup();x.ui.select();const other={...monster(),id:18,key:'4:18'};x.ui.world.entities[other.key]=other;x.choose(other);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);
});
test('malformed or unrelated receipts cannot acknowledge current intent',async()=>{
 const edits=[o=>o.kind='pet_heal',o=>o.request_id='other',o=>o.epoch++,o=>o.skill=6,o=>o.level=4,o=>o.target.key='4:18',o=>o.target.entry_generation++,o=>o.target.resource++,o=>o.target.owner=22,o=>o.target='self',o=>o.expected.mp=139,o=>o.expected.cost=89,o=>o.expected.hp=20,o=>o.mp_observed=false,o=>o.area_observed=false,o=>o.area_observed=1,o=>o.raw_result=2,o=>delete o.raw_result,o=>o.damage=0,o=>o.damage=30,o=>o.value=0,o=>o.extra=1,o=>o.prior_session=true,o=>o.started_ms=Infinity];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('removed or reincarnated target keeps old receipt as history without changing new HP',async()=>{
 for(const replace of [false,true]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];delete x.ui.world.entities['4:17'];
  if(replace){x.ui.world.entities['4:17']={...monster(),entry_generation:8,hp:120};x.choose(x.ui.world.entities['4:17'])}else x.choose(null);
  const before=copy(x.ui.world);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
  assert.equal(x.ui.operation.target.entry_generation,7);assert.match(x.node('status').textContent,/历史收据.*不归属于当前/);assert.deepEqual(copy(x.ui.world),before);
  assert.equal(x.calls.length,1);assert.equal(x.ui.preview,null);
 }
});
test('HTTP success or transport loss reads once but never serves as ACK or retries',async()=>{
 for(const success of [true,false]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));
  await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
});
test('snapshot HP/MP values cannot complete a partial receipt; matching authoritative receipt can',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body),mp_observed:true});assert.equal(x.refreshes,0);
 const s=state();s.last_event_id=20;s.world.player.stats[11]=50;s.world.entities['4:17'].hp=10;x.ui.sync(s);
 assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
 s.last_event_id=21;s.world.skill_operation=receipt({...r.body,request_id:'other'},'confirmed');x.ui.sync(s);assert.equal(x.ui.operation.status,'pending');
 s.last_event_id=22;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
 s.world.skill_operation.target.resource=999;assert.equal(x.ui.operation.target.resource,208);r.resolve({});await p;assert.equal(x.calls.length,1);
});
test('only explicit early refusal codes release; random and resisted results remain unresolved',async()=>{
 for(const code of [2,3,4,5,6,7,8]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.match(x.node('status').textContent,/服务器拒绝/);if(code===5)assert.match(x.node('status').textContent,/目标条件/)}
 for(const code of [0,9,14,255]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});assert.equal(x.ui.operation,null);
  const op={...receipt(r.body,'unconfirmed'),raw_result:code};x.event({...op,damage:123});assert.equal(x.ui.operation,null);x.event(op);r.resolve({});await p;
  assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);if(code===0)assert.match(x.node('status').textContent,/结果码0.*同步/);if(code===14)assert.match(x.node('status').textContent,/抵挡.*MP/);await x.ui.confirm();assert.equal(x.calls.length,1);
 }
});
test('success before MP stays unresolved; natural MP growth does not confirm or clear state',async()=>{
 for(const status of ['pending','conflict','unconfirmed']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
  const partial={...receipt(r.body,status),raw_result:1,area_observed:true};x.event(partial);r.resolve({});await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,status==='pending'?0:1);assert.deepEqual(copy(x.ui.world),before);
  x.ui.world.player.stats[11]=150;x.ui.paint();assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.mp_observed,false);
  if(status==='pending'){x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false)}
 }
 const s=state();s.world.player.stats[11]=70;const x=setup(s);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
for(const [code,status,wording] of [[2,'conflict',/结果存在差异/],[14,'unconfirmed',/结果未完整确认.*抵挡/]])test(`success followed by raw${code} retains observations as ${status}`,async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
 const success={...receipt(r.body),raw_result:1,area_observed:true};x.event(success);
 assert.equal(x.ui.operation.status,'pending');
 x.event({...success,raw_result:code,status});r.resolve({status:'confirmed'});await p;
 assert.equal(x.ui.operation.status,status);assert.equal(x.ui.operation.raw_result,code);assert.equal(x.ui.operation.area_observed,true);
 assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.match(x.node('status').textContent,wording);assert.doesNotMatch(x.node('status').textContent,/服务器已确认|伤害/);
 assert.deepEqual(copy(x.ui.world),before);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('SSE terminal wins over late pending, later terminal, and all HTTP outcomes',async()=>{
 for(const status of ['confirmed','rejected','failed','unconfirmed','conflict'])for(const outcome of ['ok','rejected','lost']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));
  if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejected'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,!['confirmed','rejected','failed'].includes(status));assert.equal(x.refreshes,['confirmed','rejected','failed'].includes(status)?0:1);assert.equal(x.calls.length,1);
 }
});
test('gateway refusal only releases before SSE; retired receipt cannot return',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('<private>'),{serverRejected:true}));await p;
 assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/网关未提交/);assert.doesNotMatch(x.node('status').textContent,/private/);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.busy,true);assert.equal(y.ui.operation.status,'pending');
});
test('stream refresh retains unresolved lock and ignores old HTTP/SSE/snapshots',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null});assert.equal(x.ui.busy,true);
 const s=state();s.last_event_id=11;x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:12},1);assert.equal(x.ui.operation,null);r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,true);
 s.last_event_id=13;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
 const stale=state();stale.last_event_id=12;stale.world.skill_operation=receipt(r.body);x.ui.sync(stale);assert.equal(x.ui.operation.status,'confirmed');
});
test('new epoch/map/owner retires old operation; prior_session is history only',async()=>{
 for(const key of ['epoch','map','actor']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],s=state();if(key==='epoch'){x.live.epoch=4;s.epoch=4}else if(key==='map')s.world.map='058';else s.world.player.entity_id=23;
  s.last_event_id=20;s.world.skill_operation=receipt(r.body,'confirmed');x.ui.sync(s);x.event(receipt(r.body,'confirmed'),{id:21});assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);r.reject(Error('old'));await p;assert.equal(x.refreshes,0);
 }
 const x=setup(),s=state();x.live.epoch=4;s.epoch=4;s.world.skill_operation={...receipt({epoch:3,request_id:'prior',target:{key:'4:17',resource:208,entry_generation:7},expected:{mp:140}},'unconfirmed'),prior_session:true};x.ui.sync(s);
 assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/上次.*不确认当前/);assert.equal(x.refreshes,0);
});
test('stale event identifiers and explicit wrong epochs/streams cannot acknowledge',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const patch of [{id:5},{id:-1},{id:'6'},{epoch:2},{stream:0},{epoch:undefined}]){x.event(op,patch);assert.equal(x.ui.operation,null)}
 x.event(op);r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('offline clear retains unresolved lock; unknown recovery failure stays safe',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.ready=false;x.ui.event({type:'phase',phase:'offline',epoch:3,id:9});assert.equal(x.ui.busy,true);assert.equal(x.node('select').disabled,true);assert.equal(x.ui.preview,null);
 r.resolve({});await p;assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.live.refresh=()=>Promise.reject(Error('private'));a.reject(Error('lost'));await q;
 assert.equal(y.ui.busy,true);assert.match(y.node('status').textContent,/同步未完成/);assert.doesNotMatch(y.node('status').textContent,/private/);
});
test('old completed request cannot overwrite a later intentional cast',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),first=x.calls[0];x.event(receipt(first.body,'confirmed'));first.resolve({});await p;
 x.ui.select();const q=x.ui.confirm(),second=x.calls[1];x.event(receipt(first.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.flight.request_id,second.body.request_id);
 x.event(receipt(second.body,'rejected'));second.resolve({});await q;assert.equal(x.calls.length,2);assert.equal(x.ui.busy,false);
});
test('natural MP growth invalidates preview without sending and allows fresh authoritative MP',async()=>{
 const x=setup();x.ui.select();x.ui.world.player.stats[11]=141;await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);
 assert.equal(x.ui.select(),true);const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected.mp,141);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.world.player.stats[11],141);
});
const row=(id=17,raw_result=1,value=75,target={key:'4:17',resource:208,entry_generation:7},kind=4,flags={})=>({kind,id,raw_result,value,target,death_observed:false,damage_applied:!!target&&raw_result===1,...flags});
function setLevel(x,level,id=30){x.ui.world.skills=[{skill:13,level}];x.ui.event({type:'skills_state',epoch:x.live.epoch,id,area_damage_capability:{skill:13,level,target:'monster',mp_cost:level===1?70:100,max_distance:8,target_range:4,cooldown_ms:level===1?6000:4500,duration_ms:0}})}
test('both exact levels select, cancel zero POST, freeze request cost and title without recursive gate',async()=>{
 for(const level of [1,2]){const x=setup();setLevel(x,level);const before=copy(x.ui.world);assert.equal(x.ui.getProfile().level,level);assert.match(x.node('title').textContent,new RegExp(level+' 级'));
 x.ui.select();x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected.level,level);
 x.event(receipt(r.body,'failed'),{id:31});r.resolve({});await p;assert.equal(x.ui.operation.expected.cost,level===1?70:100);assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
 x.view.areaDamageGate=()=>{throw Error('recursive gate')};assert.equal(x.ui.getProfile().skill,13);
 }
});
test('random failure is decided without MP evidence, clears flight, keeps shared cooldown and ignores late HTTP',async()=>{
 for(const outcome of ['ok','rejected','lost']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);x.shared='共享冷却尚未结束。';
 x.event(receipt(r.body,'failed'));assert.equal(x.ui.flight,null);assert.equal(x.ui.busy,false);assert.equal(x.ui.select(),false);assert.match(x.node('status').textContent,/随机失败.*未扣 MP.*冷却仍已开始/);assert.match(x.node('results').textContent,/无区域伤害对象/);
 x.event(receipt(r.body,'confirmed'));if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejected'}));await p;
 assert.equal(x.ui.operation.status,'failed');assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);assert.deepEqual(copy(x.ui.world),before);
 x.shared='';assert.equal(x.ui.select(),true);x.ui.cancel();
 }
});
test('malformed failure reason, MP or area evidence cannot become decided failure',async()=>{
 const edits=[o=>delete o.failure_reason,o=>o.failure_reason='other',o=>o.raw_result=1,o=>o.mp_observed=true,o=>o.area_observed=true,o=>o.results=[row()],o=>o.reason='random_failure'];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'failed');edit(op);x.event(op);assert.equal(x.ui.operation,null)}
 x.event({...receipt(r.body,'confirmed'),failure_reason:'random_failure'});assert.equal(x.ui.operation,null);x.event(receipt(r.body,'failed'));r.resolve({});await p;
});
test('mixed server rows preserve order and distinct values, resist and unsupported/unbound identities',async()=>{
 const x=setup();x.ui.world.entities['4:18']={...monster(),id:18,key:'4:18',entry_generation:9};x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
 const rows=[row(18,14,0,{key:'4:18',resource:208,entry_generation:9}),row(),row(8000,1,null,null,3),row(19,1,33,null),row(8001,14,null,null,3),row(20,1,0,null)];
 const op={...receipt(r.body,'confirmed'),results:rows};x.event(op);r.resolve({});await p;const lines=x.node('results').textContent.split('\n');
 assert.match(lines[0],/^1\..*4:18.*抵挡.*归属当前怪物/);assert.match(lines[1],/^2\..*4:17.*服务器伤害 75.*非净 HP.*归属当前怪物.*生命显示已按该次伤害同步/);
 assert.match(lines[2],/^3\..*3:8000.*伤害值未支持.*未归属/);assert.match(lines[3],/^4\..*服务器伤害 33.*未归属/);assert.match(lines[4],/^5\..*抵挡.*未归属/);assert.match(lines[5],/服务器伤害 0/);
 assert.equal(x.ui.busy,false);assert.deepEqual(copy(x.ui.world),before);op.results[0].value=77;assert.equal(x.ui.operation.results[0].value,0);
 assert.match(x.node('status').textContent,/中心距离 8 格.*范围参数 4.*共享冷却 6 秒/);assert.doesNotMatch(x.node('status').textContent,/持续|剩余|净伤害/);
});
test('empty area result confirms processed zero objects, no list prediction or HP edits',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);assert.match(x.node('results').textContent,/不预测命中名单/);
 const invalid=receipt(r.body,'confirmed');delete invalid.results;x.event(invalid);assert.equal(x.ui.operation,null);
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);assert.match(x.node('results').textContent,/0 个对象.*仍可能扣费/);assert.deepEqual(copy(x.ui.world),before);
});
test('strict public row shape rejects missing flags, unsupported values and falsely applied results',async()=>{
 const edits=[o=>delete o.results[0].value,o=>delete o.results[0].target,o=>delete o.results[0].death_observed,o=>delete o.results[0].damage_applied,o=>o.results[0].damage_applied=1,o=>o.results[0].death_observed=1,o=>o.results[0].extra=true,o=>o.results[0].value=65536,o=>o.results[0].value=-1,o=>o.results[0].value=null,o=>o.results[0].value='75',o=>o.results[0].target.key='4:18',o=>o.results[0].target.entry_generation=0,o=>o.results[0].target=null,o=>o.results[0].kind=3,o=>o.results[0].raw_result=14,o=>o.results[0].id=8192];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op={...receipt(r.body,'confirmed'),results:[row()]};edit(op);x.event(op);assert.equal(x.ui.operation,null)}
 for(const bad of [row(17,14,1,undefined,4,{damage_applied:false}),row(17,14,0,undefined,4,{damage_applied:true}),row(17,1,null,null,3,{death_observed:true}),row(17,14,0,null,3),row(17,1,70,null,3)]){x.event({...receipt(r.body,'confirmed'),results:[bad]});assert.equal(x.ui.operation,null)}
 x.event({...receipt(r.body,'confirmed'),results:[row()]});r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('same-generation death before receipt neither cancels flight nor attributes death; replaced rows stay historical',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],m=x.ui.world.entities['4:17'];m.hp=0;m.status=1;x.ui.paint();assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);assert.match(x.node('state').textContent,/死亡本身不确认/);
 const before=copy(x.ui.world);x.event({...receipt(r.body,'confirmed'),results:[row(17,1,600,undefined,4,{death_observed:true})]});r.resolve({});await p;assert.match(x.node('results').textContent,/伤害 600.*已观察该代死亡，不归因此次技能/);assert.deepEqual(copy(x.ui.world),before);
 x.ui.world.entities['4:17']={...monster(),entry_generation:8};x.choose(x.ui.world.entities['4:17']);assert.match(x.node('results').textContent,/未归属当前实体/);assert.equal(x.ui.world.entities['4:17'].hp,40);
});
test('level change cancels unsent preview; in-flight receipt stays frozen at old level',async()=>{
 const x=setup();x.ui.select();setLevel(x,2);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null);assert.equal(x.ui.getProfile().mp_cost,100);
 x.ui.select();const p=x.ui.confirm(),r=x.calls[0];setLevel(x,1,31);assert.equal(x.ui.flight.level,2);const wrong=receipt(r.body,'failed');wrong.level=1;wrong.expected.cost=70;x.event(wrong,{id:32});assert.equal(x.ui.operation,null);
 x.event(receipt(r.body,'failed'),{id:33});r.resolve({status:'unconfirmed'});await p;assert.equal(x.ui.busy,false);assert.equal(x.ui.operation.level,2);assert.match(x.node('status').textContent,/2 级爆裂火焰记录.*100 MP.*当前已学 1 级/);assert.equal(x.refreshes,0);
 const q=setup();q.ui.select();q.ui.world.skills=[{skill:13,level:2}];q.ui.event({type:'skills_state',epoch:3,id:4,area_damage_capability:{...state().area_damage_capability,level:2,mp_cost:100,cooldown_ms:4500}});assert.equal(q.ui.getProfile(),null);await q.ui.confirm();assert.equal(q.calls.length,0);
});
test('failed snapshot/recovery remains decided with no refresh or automatic replay',()=>{
 const s=state();s.world.skill_operation=receipt({epoch:3,request_id:'failed',expected:{mp:140,level:1},target:{key:'4:17',resource:208,entry_generation:7}},'failed');const x=setup(s);assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
 x.live.generation++;x.ui.clear();s.last_event_id=10;x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.equal(x.ui.operation.status,'failed');
 const newer=copy(s);x.live.epoch=4;newer.epoch=4;newer.world.skill_operation.prior_session=true;x.ui.sync(newer);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/上次.*随机失败.*不确认当前/);assert.equal(x.calls.length,0);assert.equal(x.refreshes,0);
});
test('observed damage survives later failure/rejection conflict without repeated projection or false failed release',async()=>{
 for(const code of [0,2]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
 const partial={...receipt(r.body),area_observed:true,raw_result:1,results:[row()]};x.event(partial);assert.equal(x.ui.operation.results[0].value,75);
 x.event({...partial,status:'conflict',raw_result:code});r.resolve({});await p;assert.equal(x.ui.operation.status,'conflict');assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.match(x.node('results').textContent,/服务器伤害 75/);assert.doesNotMatch(x.node('status').textContent,/没有造成技能伤害|本次未生效/);assert.deepEqual(copy(x.ui.world),before);
 x.event(receipt(r.body,'failed'));assert.equal(x.ui.operation.status,'conflict');assert.equal(x.calls.length,1);
 }
});
test('unknown rows and duplicate identities cannot confirm and keep diagnostic server ordering',async()=>{
 for(const rows of [[row(17,255,null,undefined,4,{damage_applied:false})],[row(),row(17,14,0)]]){
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'confirmed'),results:rows});assert.equal(x.ui.operation,null);
 x.event({...receipt(r.body,'unconfirmed'),raw_result:1,area_observed:true,results:rows});r.resolve({});await p;assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.deepEqual(copy(x.ui.operation.results),rows);
 }
});
test('unbound row never adopts visible id and repeated receipt cannot change server value',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);const op={...receipt(r.body,'confirmed'),results:[row(17,1,45,null)]};x.event(op);r.resolve({});await p;assert.match(x.node('results').textContent,/未归属当前实体/);assert.doesNotMatch(x.node('results').textContent,/生命显示已按该次伤害同步/);
 x.event(op);x.event({...op,results:[row(17,1,46)]});assert.equal(x.ui.operation.results[0].value,45);assert.equal(x.ui.operation.results[0].target,null);assert.deepEqual(copy(x.ui.world),before);
});
test('core unconfirmed mixed unknown or duplicate rows retain diagnostic values without area evidence',async()=>{
 const known={kind:4,id:17,raw_result:1,value:75,target:null,death_observed:false,damage_applied:false};
 for(const rows of [[known,{...known,id:18,raw_result:255,value:null}],[known,{...known,value:23}]]){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
  const op={...receipt(r.body,'unconfirmed'),raw_result:1,area_observed:false,results:rows};
  for(const status of ['pending','failed','rejected']){x.event({...op,status});assert.equal(x.ui.operation,null)}
  for(const value of [-1,65536,'75',false]){x.event({...op,results:[{...known,value},rows[1]]});assert.equal(x.ui.operation,null)}
  x.event({...op,results:[{...known,damage_applied:true,target:copy(r.body.target)},rows[1]]});assert.equal(x.ui.operation,null);
  x.event(op);r.resolve({});await p;assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.ui.operation.area_observed,false);assert.deepEqual(copy(x.ui.operation.results),rows);assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);assert.match(x.node('results').textContent,/服务器伤害 75/);assert.doesNotMatch(x.node('results').textContent,/生命显示已按该次伤害同步/);assert.deepEqual(copy(x.ui.world),before);
 }
});
test('core unconfirmed malformed resist value stays null and does not claim a zero resist or apply damage',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
 const bad14={kind:4,id:17,raw_result:14,value:null,target:null,death_observed:false,damage_applied:false};
 const op={...receipt(r.body,'unconfirmed'),raw_result:1,area_observed:false,results:[bad14]};
 x.event({...op,status:'confirmed',area_observed:true,mp_observed:true});assert.equal(x.ui.operation,null);
 x.event({...op,status:'pending',area_observed:true});assert.equal(x.ui.operation,null);
 x.event({...op,status:'pending'});assert.equal(x.ui.operation,null);
 for(const value of [1,-1,65536,'0',false]){x.event({...op,results:[{...bad14,value}]});assert.equal(x.ui.operation,null)}
 x.event(op);r.resolve({});await p;assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.ui.operation.results[0].value,null);assert.equal(x.refreshes,1);assert.equal(x.ui.busy,true);assert.match(x.node('results').textContent,/结果14（抵挡数值异常，未确认）/);assert.doesNotMatch(x.node('results').textContent,/伤害 0|抵挡 0|生命显示已按该次伤害同步/);assert.deepEqual(copy(x.ui.world),before);
});
test('13-bit bound secondary targets are accepted without widening selectable or receipt centers',async()=>{
 for(const id of [1024,8191]){
  const x=setup(),secondary={...monster(),id,key:'4:'+id,entry_generation:9};x.ui.world.entities[secondary.key]=secondary;
  x.choose(secondary);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
  const bound={key:secondary.key,resource:secondary.resource,entry_generation:secondary.entry_generation};
  const s=state();s.world.skill_operation=receipt({epoch:3,request_id:'bad-center',expected:{mp:140,level:1},target:bound},'confirmed');assert.equal(setup(s).ui.operation,null);
  x.choose(x.ui.world.entities['4:17']);x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);assert.equal(r.body.target.key,'4:17');
  x.event({...receipt(r.body,'confirmed'),results:[row(id,1,93,bound)]});r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.operation.results[0].target.key,secondary.key);assert.match(x.node('results').textContent,/服务器伤害 93.*归属当前怪物/);assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
  secondary.entry_generation++;x.ui.paint();assert.match(x.node('results').textContent,/未归属当前实体/);
 }
});
test('result target rejects 8192 and malformed identities while preserving 8191 boundary',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];const bound={key:'4:8191',resource:208,entry_generation:9};
 const edits=[z=>{z.id=8192;z.target.key='4:8192'},z=>z.target.key='4:8192',z=>z.target.key='4:08191',z=>z.target.key='4:-1',z=>z.target.entry_generation=0,z=>z.target.entry_generation='9',z=>z.target.resource=0,z=>z.target.resource=65536,z=>z.target.extra=true,z=>z.kind=3];
 for(const edit of edits){const result=row(8191,1,93,copy(bound));edit(result);x.event({...receipt(r.body,'confirmed'),results:[result]});assert.equal(x.ui.operation,null)}
 x.event({...receipt(r.body,'confirmed'),results:[row(8191,1,93,bound)]});r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.operation.results[0].id,8191);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} area damage UI tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
