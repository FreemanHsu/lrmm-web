'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const stats=(hp=50,mp=140)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,60,200];
const monster=()=>({kind:4,id:17,key:'4:17',resource:208,entry_generation:7,name:'怪物 <img onerror=x>',hp:40,max_hp:120,status:0,cell:[101,100],target:[101,100],received_ms:1234.5678});
const state=()=>({epoch:3,last_event_id:5,area_stun_capability:{skill:11,level:1,target:'monster',mp_cost:110,max_distance:4,target_range:4,cooldown_ms:6000,duration_ms:4500},world:{map:'057',player:{entity_id:22,hp:50,max_hp:60,status:0,stats:stats()},skills_snapshot_complete:true,skills:[{skill:11,level:1}],entities:{'4:17':monster()},combat:{target:null},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'area_stun',epoch:body.epoch,request_id:body.request_id,skill:11,level:1,target:copy(body.target),expected:{mp:body.expected.mp,cost:110},status,mp_observed:status==='confirmed',area_observed:status==='confirmed',results:[],started_ms:123.5,...(status==='confirmed'?{raw_result:1}:status==='rejected'?{raw_result:4}:{})});
function setup(s=state()){
 const nodes=new Map(['target','select','confirm','cancel','preview','status','state','results'].map(k=>['area-stun-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='',chosen=s.world?.entities?.['4:17'];
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'area-stun-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/area-stun-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([[0,{slot:0,generation:0,cell:[100,100],target:[100,100],position_valid:true}]])};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,areaStunGate:()=>shared,getTarget:()=>chosen},ui=new context.window.AreaStunUI(view);ui.sync(s);
 return {ui,live,view,calls,node:id=>nodes.get('area-stun-'+id),choose:p=>{chosen=p;ui.paint()},event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation),get refreshes(){return refreshes},set shared(x){shared=x}};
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
 assert.equal(typeof require('../../web/area-stun-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 x.node('select').onclick();assert.match(x.node('target').textContent,/怪物 <img onerror=x>.*40\/120/);assert.match(x.node('preview').textContent,/110 MP/);
 x.node('cancel').onclick();await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
 x.choose(null);assert.equal(x.ui.select(),false);assert.equal(x.node('confirm').disabled,true);
});
test('one exact POST per confirmation, no automatic movement or local HP/MP changes',async()=>{
 const x=setup(),before=copy(x.ui.world);x.node('select').onclick();const p=x.node('confirm').onclick(),r=x.calls[0];
 await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.select(),false);assert.equal(x.calls.length,1);
 assert.equal(r.path,'/api/skill/area-stun');assert.deepEqual(r.body,{epoch:3,request_id:'area-stun-1',expected:{skill:11,level:1,mp:140},target:{key:'4:17',resource:208,entry_generation:7}});
 x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
 x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器已确认群体昏迷术/);assert.deepEqual(copy(x.ui.world),before);
});
test('missing or mismatched fixed capability, skills and owner stats fail closed',async()=>{
 const edits=[s=>delete s.area_stun_capability,s=>s.area_stun_capability.extra=1,s=>s.area_stun_capability.skill=6,s=>s.area_stun_capability.level=4,s=>s.area_stun_capability.target='self',s=>s.area_stun_capability.mp_cost=89,s=>s.area_stun_capability.max_distance=9,s=>s.area_stun_capability.cooldown_ms=4000,s=>s.area_stun_capability.duration_ms=5000,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills[0].level=4,s=>s.world.skills.push({skill:11,level:1}),s=>s.world.player.stats[11]=89,s=>s.world.player.stats[11]=201,s=>s.world.player.stats[0]=-1,s=>s.world.player.stats.pop(),s=>s.world.player.hp=49,s=>s.world.player.status=1,s=>s.world.player.stats[10]=0,s=>s.world.player.entity_id=8192,s=>s.world.map=''];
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
test('owner authoritative static position, monster static cell and Chebyshev <=4 are required',async()=>{
 const edits=[x=>x.live.motion.delete(0),x=>x.live.motion.get(0).slot=1,x=>x.live.motion.get(0).generation=1,x=>x.live.motion.get(0).position_valid=false,x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(0).target=[102,100],x=>x.live.motion.get(0).cell=[-1,100],x=>x.live.pending.add(1),x=>x.ui.world.entities['4:17'].target=[102,100],x=>x.ui.world.entities['4:17'].cell=[256,100],x=>{delete x.ui.world.entities['4:17'].target;x.ui.world.entities['4:17'].deadline=123},x=>Object.assign(x.ui.world.entities['4:17'],{cell:[105,105],target:[105,105]}),x=>x.ui.world.combat.target='4:17'];
 for(const edit of edits){const x=setup();edit(x);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();Object.assign(x.ui.world.entities['4:17'],{cell:[104,104],target:[104,104]});assert.equal(x.ui.select(),true);
});
test('static6A/B monster lacks target/deadline; partial moving record fails closed',async()=>{
 const s=state();delete s.world.entities['4:17'].target;const x=setup(s);assert.equal(x.ui.select(),true);x.ui.cancel();
 x.ui.world.entities['4:17'].deadline=123;assert.equal(x.ui.select(),false);
 delete x.ui.world.entities['4:17'].deadline;x.ui.world.entities['4:17'].target=undefined;assert.equal(x.ui.select(),false);
 delete x.ui.world.entities['4:17'].target;delete x.live.motion.get(0).target;assert.equal(x.ui.select(),false,'owner still needs explicit current stationary motion');
 assert.equal(x.calls.length,0);
});
test('shared gate is fail closed and busy getter never calls the gate',async()=>{
 const x=setup();delete x.view.areaStunGate;assert.equal(x.ui.select(),false);x.view.areaStunGate=()=>'';x.ui.select();x.view.areaStunGate=()=>{throw Error('recursive busy')};assert.equal(x.ui.busy,true);
 for(const value of [undefined,null,false,'移动中','等待资产结果']){x.view.areaStunGate=()=>value;await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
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
  assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);if(code===0)assert.match(x.node('status').textContent,/未生效.*冷却/);if(code===14)assert.match(x.node('status').textContent,/抵挡.*MP/);await x.ui.confirm();assert.equal(x.calls.length,1);
 }
});
test('success before MP stays unresolved; natural MP growth does not confirm or clear state',async()=>{
 for(const status of ['pending','conflict','unconfirmed']){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
  const partial={...receipt(r.body,status),raw_result:1,area_observed:true};x.event(partial);r.resolve({});await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,status==='pending'?0:1);assert.deepEqual(copy(x.ui.world),before);
  x.ui.world.player.stats[11]=150;x.ui.paint();assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.mp_observed,false);
  if(status==='pending'){x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false)}
 }
 const s=state();s.world.player.stats[11]=110;const x=setup(s);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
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
 for(const status of ['confirmed','rejected','unconfirmed','conflict'])for(const outcome of ['ok','rejected','lost']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));
  if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejected'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,!['confirmed','rejected'].includes(status));assert.equal(x.refreshes,['confirmed','rejected'].includes(status)?0:1);assert.equal(x.calls.length,1);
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
const row=(id=17,raw_result=1,target={key:'4:17',resource:208,entry_generation:7},kind=4)=>({kind,id:id,raw_result,target});
test('mixed results keep server order, resist separately, and never invent damage or duration',async()=>{
 const x=setup();x.ui.world.entities['4:18']={...monster(),id:18,key:'4:18',entry_generation:9};x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);
 const op={...receipt(r.body,'confirmed'),results:[row(18,14,{key:'4:18',resource:208,entry_generation:9}),row(),row(8000,1,null,3),row(19,1,null)]};
 x.event(op);r.resolve({});await p;const lines=x.node('results').textContent.split('\n');
 assert.match(lines[0],/^1\. 怪物.*抵挡.*归属当前怪物/);assert.match(lines[1],/^2\. 怪物.*成功指示.*不保证刷新效果时长.*归属当前怪物/);
 assert.match(lines[2],/^3\. 未识别对象.*成功指示.*未归属/);assert.match(lines[3],/^4\. 未识别对象.*未归属/);
 assert.equal(x.ui.busy,false);assert.deepEqual(copy(x.ui.world),before);assert.doesNotMatch(x.node('results').textContent,/伤害|剩余.*秒/);
 assert.match(x.node('status').textContent,/中心距离 4 格.*周围范围参数 4.*共享冷却 6 秒.*配置持续 4.5 秒.*时效未知/);
 op.results[0].raw_result=1;assert.equal(x.ui.operation.results[0].raw_result,14,'receipt is copied');
});
test('empty confirmed list is processed zero objects, while missing list does not imply refusal',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 assert.match(x.node('results').textContent,/等待服务器区域结果/);
 const malformed=receipt(r.body,'confirmed');delete malformed.results;x.event(malformed);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 x.event(receipt(r.body));assert.match(x.node('results').textContent,/尚无区域对象结果.*不能据此认定拒绝/);
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
 assert.equal(x.ui.busy,false);assert.match(x.node('results').textContent,/服务器返回 0 个对象.*不代表未扣费/);assert.match(x.node('status').textContent,/已处理此次施放/);
});
test('wide secondary is displayed, never offered as a center, and expires on replacement',async()=>{
 for(const id of [1024,8191]){
  const s=state(),key='4:'+id,m=s.world.entities[key]={...monster(),id,key},x=setup(s);
  x.choose(m);assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0);
  x.choose(s.world.entities['4:17']);assert(x.ui.select());const done=x.ui.confirm(),r=x.calls[0];
  const rows=[row(),row(id,14,{key,resource:m.resource,entry_generation:m.entry_generation})];
  x.event({...receipt(r.body,'confirmed'),results:rows});r.resolve({});await done;
  assert.match(x.node('results').textContent,/抵挡；归属当前怪物/);
  x.ui.world.entities[key].entry_generation++;x.ui.paint();
  assert.match(x.node('results').textContent,/抵挡；未归属当前实体/);
  assert.equal(x.calls.length,1);
 }
});
test('all resisted list can confirm cost and processing without claiming per-target success',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'confirmed'),results:[row(17,14)]});r.resolve({});await p;
 assert.equal(x.ui.busy,false);assert.match(x.node('results').textContent,/抵挡/);assert.doesNotMatch(x.node('results').textContent,/服务器成功指示/);
});
test('unknown row codes and duplicate rows remain unresolved without collapsing or reordering',async()=>{
 for(const rows of [[row(17,0)],[row(17,255)],[row(),row(17,14)]]){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'confirmed'),results:rows});assert.equal(x.ui.operation,null);
  x.event({...receipt(r.body,'unconfirmed'),mp_observed:true,area_observed:true,raw_result:1,results:rows});r.resolve({});await p;
  assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.deepEqual(copy(x.ui.operation.results),rows);assert.equal(x.node('results').textContent.split('\n').length,rows.length+1);
  if(rows.length===1)assert.match(x.node('results').textContent,/未知服务器结果/);await x.ui.confirm();assert.equal(x.calls.length,1);
 }
});
test('invalid result shape, unsafe numbers and invented value/damage cannot confirm',async()=>{
 const edits=[o=>delete o.results,o=>o.results=null,o=>o.results={},o=>o.results[0].kind=5,o=>o.results[0].kind=-1,o=>o.results[0].id=8192,o=>o.results[0].id='17',o=>o.results[0].raw_result=256,o=>o.results[0].raw_result=-1,o=>delete o.results[0].target,o=>o.results[0].target='4:17',o=>o.results[0].target.entry_generation=0,o=>o.results[0].target.key='4:18',o=>o.results[0].kind=3,o=>o.results[0].value=0,o=>o.results[0].damage=0,o=>o.results[0].extra=true];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op={...receipt(r.body,'confirmed'),results:[row()]};edit(op);x.event(op);assert.equal(x.ui.operation,null)}
 x.event({...receipt(r.body,'confirmed'),results:[row()]});r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('null target stays unassigned even if same id is visible; old generation cannot claim new monster',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.ui.world.entities['4:18']={...monster(),id:18,key:'4:18',entry_generation:10};
 x.event({...receipt(r.body,'confirmed'),results:[row(18,1,null),row()]});r.resolve({});await p;
 assert.match(x.node('results').textContent.split('\n')[0],/未归属/);const old=copy(x.ui.operation);
 x.ui.world.entities['4:17']={...monster(),entry_generation:8};const before=copy(x.ui.world);x.choose(x.ui.world.entities['4:17']);
 assert.match(x.node('results').textContent.split('\n')[1],/未归属/);assert.match(x.node('status').textContent,/历史收据/);assert.deepEqual(copy(x.ui.world),before);assert.deepEqual(copy(x.ui.operation),old);
});
const observed=(m,reported_success=false,end_observed=false,sequence=6)=>({epoch:3,target:{key:m.key,resource:m.resource,entry_generation:m.entry_generation},complete:false,reported_success,end_observed,sequence});
test('only current exact incomplete observation is shown; absence never establishes an empty effect slot',()=>{
 const edits=[()=>{},m=>m.area_skill_observations=observed(m),m=>m.area_skill_observations={...observed(m,true),complete:true},m=>m.area_skill_observations={...observed(m,true),epoch:2},m=>m.area_skill_observations={...observed(m,true),sequence:-1},m=>m.area_skill_observations={...observed(m,true),extra:true},m=>m.area_skill_observations=observed({...m,entry_generation:6},true),m=>m.area_skill_observations=observed({...m,resource:209},true),m=>m.area_skill_observations=observed({...m,key:'4:18'},true),m=>m.area_skill_observations=observed(m,true,true),m=>m.area_skill_observations={...observed(m,true),reported_success:1},m=>m.skill_observations={active_skills:[4],ended_skills:[]}];
 for(const edit of edits){const s=state();edit(s.world.entities['4:17']);const x=setup(s);assert.match(x.node('state').textContent,/状态未知/);assert.doesNotMatch(x.node('state').textContent,/无状态|已观察群体昏迷/);assert.equal(x.ui.select(),true)}
});
test('success observation does not assert active or renew a timer; explicit end remains independent of receipt',async()=>{
 const x=setup(),m=x.ui.world.entities['4:17'];x.ui.select();const p=x.ui.confirm(),r=x.calls[0];m.area_skill_observations=observed(m,true);x.ui.paint();
 assert.match(x.node('state').textContent,/服务器成功指示.*时效未知.*不保证覆盖或续时/);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);
 const before=copy(x.ui.world);for(let i=0;i<10;i++)x.ui.paint();assert.deepEqual(copy(x.ui.world),before);
 m.area_skill_observations=observed(m,false,true,8);x.ui.event({type:'entity',epoch:3,id:8});assert.match(x.node('state').textContent,/已观察群体昏迷结束/);assert.equal(x.ui.busy,true);
 x.event({...receipt(r.body,'confirmed'),results:[row()]},{id:9});r.resolve({});await p;assert.equal(x.ui.busy,false);assert.match(x.node('state').textContent,/已观察群体昏迷结束/);
});
test('receipt never fabricates observation, entity, damage or movement stop',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],before=copy(x.ui.world);x.event({...receipt(r.body,'confirmed'),results:[row(),row(200,1,null)]});r.resolve({});await p;
 assert.match(x.node('state').textContent,/状态未知/);assert.deepEqual(copy(x.ui.world),before);assert.equal(x.ui.world.entities['4:200'],undefined);
});
test('same-session refresh keeps trusted observation; new epoch/generation and dead/removed targets cannot inherit it',()=>{
 const s=state(),m=s.world.entities['4:17'];m.area_skill_observations=observed(m,true);const x=setup(s);assert.match(x.node('state').textContent,/服务器成功指示/);
 const refresh=copy(s);refresh.last_event_id=8;x.ui.sync(refresh);assert.match(x.node('state').textContent,/服务器成功指示/);
 refresh.world.entities['4:17'].entry_generation++;x.choose(refresh.world.entities['4:17']);assert.match(x.node('state').textContent,/状态未知/);
 x.live.epoch=4;const reconnect=copy(s);reconnect.epoch=4;reconnect.last_event_id=10;x.ui.sync(reconnect);x.choose(reconnect.world.entities['4:17']);assert.match(x.node('state').textContent,/状态未知/);
 reconnect.world.entities['4:17'].area_skill_observations.epoch=4;reconnect.world.entities['4:17'].hp=0;x.ui.paint();assert.match(x.node('state').textContent,/已死亡.*不代表当前活动效果/);
 delete reconnect.world.entities['4:17'];x.choose(null);assert.match(x.node('state').textContent,/状态未知/);assert.equal(x.calls.length,0);
});
test('fixed profile is cloned and independent of shared gate; invalid target range cannot enable selection',()=>{
 const x=setup();x.view.areaStunGate=()=>{throw Error('must not recurse')};const profile=x.ui.getProfile();assert.equal(profile.skill,11);assert.equal(profile.level,1);profile.mp_cost=0;assert.equal(x.ui.getProfile().mp_cost,110);
 for(const value of [undefined,0,5,'4']){const s=state();s.area_stun_capability.target_range=value;const y=setup(s);assert.equal(y.ui.getProfile(),null);assert.equal(y.ui.select(),false)}
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} area stun UI tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
