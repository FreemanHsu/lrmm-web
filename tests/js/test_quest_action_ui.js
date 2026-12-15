'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.hidden=false;this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const item=(slot,id,count=1)=>({slot,item:id,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const candidate=(action='accept')=>({epoch:3,npc_key:'5:7',expected_resource:210,revision:6,action,expected:{quests:action==='submit'?{'1':1,'7':2}:{'7':2},gold:4100,inventory:{pocket:{'0':item(0,354,2),'1':item(1,354),'3':item(3,356,4)},equipment:{}}}});
const dialog=(action='accept')=>({npc:7,resource:210,revision:6,options:[{id:action==='accept'?6:12,text:'好的',text_encoding_valid:true}]});
const state=(action='accept')=>({epoch:3,last_event_id:5,ready:true,metrics:[{server_tick:0,received_ms:0,rtt_ms:0}],latest:[],world:{map:'057',player:{entity_id:22,gold:4100},quests_snapshot_complete:true,quests:copy(candidate(action).expected.quests),inventory:copy(candidate(action).expected.inventory),entities:{'5:7':{key:'5:7',kind:5,id:7,resource:210,cell:[163,89]}}},npc_session:{dialog:dialog(action)},quest_action:{candidate:candidate(action),operation:null}});
const reply=text=>({npc:7,items:[{id:0,text,text_encoding_valid:true}],text,text_encoding_valid:true,options:[]});
const receipt=(body,status='pending')=>{
 const {expected_resource,...rest}=copy(body);
 return {kind:'quest_action',...rest,quest:1,npc:7,status,write_started:true,observed:status==='pending'||status==='unconfirmed'?null:{quest:status==='rejected'?null:{quest:1,state:body.action==='accept'?1:2},dialog:reply(status==='rejected'?'你有没有物品 声音的传播':'服务器原回复')}};
};
function setup(s=state()){
 const nodes=new Map(['preview','details','confirm','cancel','status'].map(k=>['quest-action-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'quest-'+(++count)},performance,clearTimeout});
 for(const file of ['live-connection','quest-guild-hunt','quest-action-ui'])
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),context);
 const root=vm.runInContext('window',context);let ui;
 const live=new root.LiveConnection(s=>ui.sync(s),()=>{},()=>{},e=>ui.event(e));Object.assign(live,{epoch:3,generation:1,lastId:5,ready:true});
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,questActionGate:()=>shared};ui=new root.QuestActionUI(view);ui.sync(s);
 return {ui,live,view,root,calls,node:id=>nodes.get('quest-action-'+id),preview:()=>ui.preview(copy(ui.dialog)),event:(op,patch={},c=null)=>ui.event({type:'quest_action',epoch:live.epoch,id:++eventId,state:{candidate:c,operation:op},...patch}),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('both original branches preview actual ordinary bag counts, cancel with zero POST and no authority mutation',async()=>{
 assert.equal(typeof require('../../web/quest-action-ui.js'),'function');
 for(const action of ['accept','submit']){
  const s=state(action);s.world.inventory.pocket['5']={...item(5,355,8),option:1};s.quest_action.candidate.expected.inventory=copy(s.world.inventory);
  const x=setup(s),before=copy(x.ui.world);assert.equal(x.preview(),true);assert.equal(x.node('confirm').disabled,false);assert.equal(x.ui.busy,true);
  assert.match(x.node('details').textContent,/任务1「传说的序章」.*声音的起源 × 3.*声音的传播 × 0.*声音的消失 × 4.*待服务器核验/);
  assert.doesNotMatch(x.node('details').textContent,/3000|request_id|epoch|revision|354|355|356/);
  assert.equal(x.ui.draft.candidate.action,action);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('preview').hidden,true);assert.equal(x.ui.busy,false);assert.deepEqual(copy(x.ui.world),before);
 }
});
test('accept confirms once with exact body and submit may lack beads; refusal is distinct and displayed safely',async()=>{
 for(const action of ['accept','submit']){
  const x=setup(state(action)),before=copy(x.ui.world);x.preview();const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert.equal(x.preview(),false);
  assert.deepEqual(r.body,{...candidate(action),request_id:'quest-1'});assert.equal(r.path,'/api/quests/action');assert.equal(x.calls.length,1);
  x.event(receipt(r.body));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0);
  const op=receipt(r.body,action==='submit'?'rejected':'confirmed');if(action==='submit')op.observed.dialog=reply('<img src=x onerror=alert(1)>你有没有物品 声音的传播');
  x.event(op);assert.equal(x.ui.busy,false);assert.equal(x.ui.operation.status,op.status);assert.deepEqual(copy(x.ui.world),before);
  assert.match(x.node('status').textContent,action==='submit'?/服务器未接受此次提交.*<img.*声音的传播/:/已确认领取任务1/);
 }
});
test('complete quest log displays absent, active, completed and unknown states without receipts',async()=>{
 for(const [value,pattern] of [[undefined,/未领取（以当前任务日志为准）/],[1,/进行中.*声音的起源 × 3/],[2,/已完成（以当前任务日志为准）/],[0,/状态尚无法识别/],[255,/状态尚无法识别/]]){
  const s=state();s.quest_action={candidate:null,operation:null};s.npc_session={dialog:null};if(value!==undefined)s.world.quests['1']=value;
  const x=setup(s);assert.match(x.node('status').textContent,pattern);assert.equal(x.ui.operation,null);assert.equal(x.ui.previousOperation,null);assert.equal(x.ui.busy,false);assert.equal(x.calls.length,0);
  assert.doesNotMatch(x.node('status').textContent,/服务器已确认.*任务1|3000|上次任务操作记录/);
 }
 for(const change of [s=>s.world.quests_snapshot_complete=false,s=>s.world.quests['1']='2',s=>s.world.quests=null]){
  const s=state();s.world.quests['1']=2;s.quest_action={candidate:null,operation:null};change(s);const x=setup(s);assert.match(x.node('status').textContent,/等待完整任务列表同步/);assert.doesNotMatch(x.node('status').textContent,/已完成|未领取/);
 }
 const s=state();s.quest_action={candidate:null,operation:null};const x=setup(s);x.live.generation++;x.ui.clear();const restored=state();restored.last_event_id=20;restored.world.quests['1']=2;restored.quest_action={candidate:null,operation:null};x.ui.sync(restored);assert.match(x.node('status').textContent,/已完成（以当前任务日志为准）/);assert.equal(x.calls.length,0);assert.equal(x.ui.operation,null);
});
test('shared lock fails closed and busy does not recurse into root gate',async()=>{
 const x=setup();delete x.view.questActionGate;assert.equal(x.preview(),false);x.view.questActionGate=()=>'';x.preview();x.view.questActionGate=()=>{throw Error('recursive busy')};assert.equal(x.ui.busy,true);
 for(const gate of [null,undefined,false,'正在移动']){x.view.questActionGate=()=>gate;await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('collection display follows authority only and a partial log does not claim full confirmation',async()=>{
 const x=setup(state('submit'));assert.match(x.node('status').textContent,/进行中.*声音的传播 × 0/);
 x.ui.world.inventory.pocket['6']=item(6,355,2);x.ui.event({type:'inventory',epoch:3,id:6});assert.match(x.node('status').textContent,/声音的传播 × 2.*待服务器核验/);assert.equal(x.calls.length,0);
 const y=setup();y.preview();const p=y.ui.confirm(),r=y.calls[0],op=receipt(r.body,'unconfirmed');op.observed={quest:{quest:1,state:1},dialog:null};y.event(op);r.resolve({});await p;
 assert.match(y.node('status').textContent,/任务结果未确认.*已收到任务日志状态：进行中/);assert.doesNotMatch(y.node('status').textContent,/服务器已确认领取/);assert.equal(y.ui.busy,true);assert.equal(y.refreshes,1);
});
test('malformed preimages, incomplete quests, other map/NPC and ambiguous menu fail closed',async()=>{
 const edits=[s=>s.quest_action.candidate.extra=1,s=>s.quest_action.candidate.expected.extra=1,s=>s.quest_action.candidate.expected.quests={'01':1},s=>s.quest_action.candidate.expected.quests={'1':1},s=>s.quest_action.candidate.action='submit',s=>s.quest_action.candidate.revision=true,s=>s.quest_action.candidate.expected.gold='4100',s=>s.quest_action.candidate.expected.inventory.pocket['0'].duration=-1,s=>s.quest_action.candidate.expected.inventory.equipment['15']=item(15,354),s=>s.quest_action.candidate.expected.inventory.pocket['0'].extra=1,s=>s.quest_action.candidate.expected.inventory.pocket['00']=item(0,354),s=>s.world.quests_snapshot_complete=false,s=>s.world.inventory={pocket:{}},s=>s.world.inventory.pocket['0'].count++,s=>s.world.player.gold--,s=>s.world.quests['8']=1,s=>s.world.map='003',s=>s.world.player.entity_id=true,s=>s.world.entities['5:7'].resource=383,s=>s.npc_session.dialog.options.push({id:12}),s=>s.npc_session.dialog.options.push({id:6}),s=>s.npc_session.dialog.options=[null],s=>s.npc_session.dialog.options=[{id:5}],s=>s.npc_session.dialog.revision++];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('changed assets, NPC object/location, revision, stream, actor or world invalidate detached draft',async()=>{
 const edits=[x=>x.ui.world.player.gold--,x=>x.ui.world.quests['8']=1,x=>x.ui.world.inventory.pocket['0'].count++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='003',x=>x.ui.world=copy(x.ui.world),x=>x.ui.world.entities['5:7']=copy(x.ui.world.entities['5:7']),x=>x.ui.world.entities['5:7'].cell[0]++,x=>x.ui.dialog.revision++,x=>x.live.generation++,x=>x.live.epoch++,x=>x.event(null),x=>x.ui.event({type:'npc_session',epoch:3,id:6,state:{dialog:null}})];
 for(const edit of edits){const x=setup();x.preview();const before=copy(x.ui.draft.candidate);edit(x);if(x.ui.draft)assert.deepEqual(copy(x.ui.draft.candidate),before);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.draft,null)}
});
test('terminal SSE wins late HTTP errors/success and cannot regress or swap terminal results',async()=>{
 for(const status of ['confirmed','rejected','conflict','unconfirmed'])for(const outcome of ['ok','rejected','lost']){
  const x=setup(state('submit'));x.preview();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,status==='confirmed'?'conflict':'confirmed'));
  if(outcome==='ok')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late error'),{serverRejected:outcome==='rejected'}));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,['conflict','unconfirmed'].includes(status));assert.equal(x.refreshes,['conflict','unconfirmed'].includes(status)?1:0);
 }
});
test('HTTP alone never confirms; unknown refreshes once without repost; explicit HTTP rejection needs fresh menu',async()=>{
 for(const success of [true,false]){
  const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));await p;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});x.preview();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('unsafe error'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);assert.equal(x.preview(),false);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.doesNotMatch(x.node('status').textContent,/unsafe/);
});
test('malformed or wrong-intent receipts cannot confirm; matching full snapshot can and detaches receipt',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];
 const edits=[o=>o.extra=1,o=>o.request_id='other',o=>o.kind='other',o=>o.revision++,o=>o.epoch++,o=>o.expected.gold++,o=>o.npc=8,o=>o.write_started=false,o=>o.observed.quest.state=2,o=>o.observed.dialog.items=[],o=>o.observed.dialog.text='different',o=>o.observed.dialog.options=[{id:2}],o=>o.observed.extra=1,o=>o.observed=null,o=>o.status='rejected'];
 for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 const s=state();s.last_event_id=50;s.quest_action={candidate:null,operation:receipt(r.body,'confirmed')};x.ui.sync(s);s.quest_action.operation.observed.dialog.text='changed';assert.equal(x.ui.operation.observed.dialog.text,'服务器原回复');
 const stale=state();stale.last_event_id=49;stale.world.player.gold=1;x.ui.sync(stale);assert.equal(x.ui.world.player.gold,4100);r.reject(Error('late'));await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);
});
test('old events, phase, generation, epoch, map and actor cannot hijack current request',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const patch of [{epoch:2},{epoch:4},{stream:0},{id:5},{id:'7'}])x.event(op,patch);
 x.ui.event({type:'quest_action',epoch:3,id:10,state:{candidate:null,operation:op}},0);x.live.ready=false;x.event(op);x.live.ready=true;assert.equal(x.ui.operation,null);
 x.event(receipt(r.body),{id:20});x.ui.event({type:'phase',phase:'offline',epoch:3,id:19});assert.ok(x.ui.world);x.event(op,{id:20});assert.equal(x.ui.operation.status,'pending');x.event(op,{id:21});r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');
 for(const kind of ['epoch','map','actor']){
  const y=setup();y.preview();const q=y.ui.confirm(),a=y.calls[0],s=state();
  if(kind==='epoch'){y.live.epoch=4;s.epoch=4;s.quest_action.candidate.epoch=4}else if(kind==='map')s.world.map='003';else s.world.player.entity_id=23;
  s.last_event_id=20;s.quest_action.operation=receipt(a.body,'confirmed');y.ui.sync(s);y.event(receipt(a.body,'confirmed'),{id:21});assert.equal(y.ui.operation,null);assert.equal(y.ui.busy,false);a.reject(Error('old context'));await q;assert.equal(y.refreshes,0);
 }
});
test('unresolved same-epoch clear remains locked; incomplete or unrelated snapshots cannot unlock it',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.clear();x.ui.sync({epoch:3,last_event_id:10,world:null,quest_action:{candidate:null,operation:null}});
 assert.equal(x.ui.busy,true);const s=state();s.last_event_id=11;s.quest_action.operation=receipt({...r.body,request_id:'other'},'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);
 r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);s.last_event_id=20;s.quest_action.operation=receipt(r.body,'unconfirmed');x.ui.sync(s);assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.ui.busy,true);
});
test('a prior possible write blocks stale menus without treating a snapshot as confirmation',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm(),r=x.calls[0];const sealed={...receipt(r.body,'unconfirmed'),prior_session:true};
 x.live.generation++;x.ui.clear();const s=state();s.last_event_id=20;s.quest_action.operation=sealed;x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/上次任务操作记录.*未确认/);
 assert.equal(x.preview(),false);assert.match(x.node('status').textContent,/不要再次提交/);
 await x.ui.confirm();r.reject(Error('old'));await p;assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);assert.equal(x.ui.previousOperation.status,'unconfirmed');
 const unsent=state();unsent.quest_action.operation={...sealed,write_started:false};
 const fresh=setup(unsent);assert.equal(fresh.preview(),true);fresh.ui.cancel();assert.equal(fresh.calls.length,0);
 const history={...receipt({...candidate(),epoch:2,request_id:'history'},'conflict'),prior_session:true};const y=state();y.quest_action.operation=history;const z=setup(y);history.observed.dialog.text='mutated';assert.equal(z.ui.previousOperation.observed.dialog.text,'服务器原回复');assert.equal(z.ui.busy,false);assert.equal(z.calls.length,0);
});
test('real LiveConnection recovery changes stream once; stale refresh failure cannot overwrite terminal snapshot',async()=>{
 const x=setup();let opened=0;x.live.openEvents=()=>opened++;x.live.refresh=x.root.LiveConnection.prototype.refresh;x.preview();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await p;
 assert.equal(opened,1);assert.equal(x.live.generation,2);assert.equal(x.ui.world,null);assert.equal(x.ui.busy,true);
 const s=state();s.quest_action={candidate:null,operation:receipt(r.body,'unconfirmed')};await x.live.sync(s,2);x.preview();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(opened,1);assert.equal(x.ui.operation.status,'unconfirmed');
 const y=setup();let rejectRead;y.live.refresh=()=>new Promise((_,reject)=>rejectRead=reject);y.preview();const q=y.ui.confirm(),a=y.calls[0];a.reject(Error('lost'));await new Promise(resolve=>setImmediate(resolve));const next=state();next.last_event_id=20;next.quest_action.operation=receipt(a.body,'confirmed');y.ui.sync(next);rejectRead(Error('stale read'));await q;assert.equal(y.ui.busy,false);assert.doesNotMatch(y.node('status').textContent,/同步未完成/);
 const z=setup();z.live.refresh=()=>Promise.reject(Error('read failed'));z.preview();const pending=z.ui.confirm();z.calls[0].reject(Error('lost'));await pending;assert.equal(z.ui.busy,true);assert.match(z.node('status').textContent,/同步未完成/);await z.ui.confirm();assert.equal(z.calls.length,1);
});
test('active bead and tree routes follow distinct ordinary beads, leaf, and confirmed log only',()=>{
 const x=setup(state('submit')),w=x.ui.world;
 const route=()=>x.ui.objectives()[0];
 assert.equal(route().destination,'003');
 assert.equal(route().progress,'普通珠子 2/3 种');
 w.drops={7:{item:355,count:1}};
 w.inventory.pocket[2]={...item(2,355),option:1};
 assert.equal(route().destination,'003');
 w.inventory.pocket[2].option=0;
 assert.equal(route().destination,'debi-057');
 for(const status of ['pending','unconfirmed','conflict','confirmed']){
  x.ui.operation={quest:1,status,action:'submit'};
  assert.equal(route().destination,null);
 }
 x.ui.operation=null;w.quests[2]=1;assert.equal(route(),undefined);
 w.quests[1]=2;assert.equal(route().destination,'023');
 w.inventory.pocket[4]=item(4,357);assert.equal(route().destination,'tree');
 w.quests[2]=2;assert.equal(route(),undefined);
 assert.equal(x.calls.length,0);
});
function treeState(action='accept'){
 const s=state(action),c=s.quest_action.candidate;
 Object.assign(c,{expected_resource:251,action});c.expected.quests=action==='accept'?{'1':2}:{'1':2,'2':1};
 c.expected.inventory.pocket={'0':item(0,354,2),'2':item(2,355),'3':item(3,356),'4':item(4,357),'5':item(5,354,9)};
 s.world.map='017';s.world.quests=copy(c.expected.quests);s.world.inventory=copy(c.expected.inventory);s.world.entities['5:7'].resource=251;
 Object.assign(s.npc_session.dialog,{resource:251,options:[{id:action==='accept'?101:32,text:'原菜单',text_encoding_valid:true}]});return s;
}
function treeReceipt(body,status='confirmed'){
 const op=receipt(body,status);op.quest=2;
 if(status!=='pending'){
  const ids=body.action==='accept'?[354,355,356]:[357];
  op.observed={quest:status==='rejected'?null:{quest:2,state:body.action==='accept'?1:2},dialog:reply('原神树回复'),consumed:status==='rejected'?[]:ids.map(id=>{
   const b=Object.values(body.expected.inventory.pocket).sort((a,b)=>a.slot-b.slot).find(r=>r.item===id&&r.count>0);
   return {item:id,quantity:1,slot:b.slot,before:copy(b),after:b.count===1?null:{...copy(b),count:b.count-1}};
  })};
 }return op;
}
test('task2 previews real consumption, cancels locally and confirms only complete immutable receipt',async()=>{
 for(const action of ['accept','submit']){
  const x=setup(treeState(action));assert.equal(x.preview(),true);assert.match(x.node('details').textContent,/任务2「繁殖之树」.*消耗/);
  assert.doesNotMatch(x.node('details').textContent,/3000|epoch|request_id/);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
  x.preview();const original=copy(x.ui.world),p=x.ui.confirm(),r=x.calls[0];assert.equal(r.body.expected_resource,251);
  x.event(treeReceipt(r.body,'pending'));r.resolve({status:'pending'});await p;assert.equal(x.ui.busy,true);
  const confirmed=treeReceipt(r.body);confirmed.observed.consumed.reverse();x.event(confirmed);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/已确认.*任务2「繁殖之树」.*神树的回复/);
  assert.deepEqual(copy(x.ui.world),original);assert.equal(x.calls.length,1);
 }
});
test('task2 preview includes decorated first matching stack and receipt preserves its fields',async()=>{
 const s=treeState();delete s.world.inventory.pocket['5'];Object.assign(s.world.inventory.pocket['0'],{count:1,option:2,synergy:3});s.quest_action.candidate.expected.inventory=copy(s.world.inventory);
 const x=setup(s);assert.equal(x.preview(),true);assert.match(x.node('details').textContent,/声音的起源 × 1.*匹配物品数量.*首个物品槽/);const p=x.ui.confirm(),r=x.calls[0];x.event(treeReceipt(r.body));r.resolve({});await p;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.operation.observed.consumed[0].before.option,2);
});
test('task2 missing consumption, wrong first stack, options, count or quest cannot confirm',async()=>{
 const changes=[o=>o.observed.consumed.pop(),o=>o.observed.consumed[0].slot=5,o=>o.observed.consumed[0].quantity=2,o=>o.observed.consumed[0].after.count=0,o=>o.observed.consumed[1].after={...o.observed.consumed[1].before,count:0},o=>o.observed.consumed[0].before.option++,o=>o.observed.consumed[1]=copy(o.observed.consumed[0]),o=>o.observed.quest.quest=1,o=>delete o.observed.consumed];
 for(const change of changes){const x=setup(treeState());x.preview();const p=x.ui.confirm(),r=x.calls[0],op=treeReceipt(r.body);change(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);r.resolve({});await p;assert.equal(x.calls.length,1)}
});
test('task2 missing leaf refusal and partial recovery never replay or invent consumption',async()=>{
 const s=treeState('submit');delete s.world.inventory.pocket['4'];s.quest_action.candidate.expected.inventory=copy(s.world.inventory);
 const x=setup(s);assert.equal(x.preview(),true);const p=x.ui.confirm(),r=x.calls[0];x.event(treeReceipt(r.body,'rejected'));r.resolve({});await p;
 assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/未接受此次提交/);assert.deepEqual(copy(x.ui.world),s.world);
 const y=setup(treeState());y.preview();const q=y.ui.confirm(),b=y.calls[0],op=treeReceipt(b.body,'unconfirmed');op.observed.dialog=null;op.observed.consumed=op.observed.consumed.slice(0,1);y.event(op);b.resolve({});await q;
 assert.equal(y.ui.busy,true);assert.equal(y.refreshes,1);const next=treeState();next.last_event_id=20;next.quest_action={candidate:null,operation:{...op,prior_session:true}};next.world.quests['2']=1;y.live.generation++;y.ui.clear();y.ui.sync(next);assert.equal(y.ui.busy,false);assert.equal(y.calls.length,1);assert.equal(y.ui.previousOperation.status,'unconfirmed');assert.match(y.node('status').textContent,/上次任务操作记录.*未确认/);
});
test('task2 wrong stage, map, missing beads and completed menu are unavailable without writes',async()=>{
 for(const edit of [s=>s.world.map='003',s=>s.world.quests['1']=1,s=>s.quest_action.candidate.expected.quests['1']=1,s=>s.world.entities['5:7'].resource=210,s=>s.npc_session.dialog.options=[{id:32}],s=>{delete s.world.inventory.pocket['2'];s.quest_action.candidate.expected.inventory=copy(s.world.inventory)}]){
  const s=treeState();edit(s);const x=setup(s);assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
 }
 const s=treeState();s.world.quests['2']=2;s.quest_action={candidate:null,operation:null};s.npc_session={dialog:null};const x=setup(s);assert.match(x.node('status').textContent,/任务2「繁殖之树」已完成.*后续.*写入/);assert.equal(x.calls.length,0);
 delete s.world.quests['1'];s.world.quests['3']=1;x.ui.paint();
 assert.match(x.node('status').textContent,/已有神树后续任务/);
 assert.doesNotMatch(x.node('status').textContent,/任务1「传说的序章」已完成|请使用下方独立预览/);
});
function guildState(action='accept'){
 const s=state(action),c=s.quest_action.candidate;
 const hero={name:'冒险家',level:24,experience:'165614',next_experience:'193506'};
 Object.assign(c,{expected_resource:250});
 c.expected.hero=copy(hero);
 c.expected.quests=action==='submit'?{'1':2,'2':2,'138':1}:{'1':2,'2':2};
 s.world.quests=copy(c.expected.quests);Object.assign(s.world.player,hero);
 s.world.entities['5:7'].resource=250;
 Object.assign(s.npc_session.dialog,{resource:250,options:[{id:action==='accept'?42:52,text:'确认',text_encoding_valid:true}]});
 return s;
}
function guildOperation(body){
 const op=receipt(body,'confirmed'),o=op.observed;
 op.quest=o.quest.quest=138;o.item=o.experience=o.dialog=null;
 if(body.action==='submit'){
  o.item=item(2,4417);o.experience='166214';
  o.dialog=reply('恭喜你,冒险家 ，你已经是我们工会的一员了。作为一个新人，你还有更多的事情要做，如果你努力了，你将成为一个更强大勇士。好了，15级的时候再来找我吧');
 }
 return op;
}
test('guild acceptance is log-only, submission binds hero and exact award after explicit preview',async()=>{
 for(const action of ['accept','submit']){
  const x=setup(guildState(action));assert.equal(x.preview(),true);
  assert.match(x.node('details').textContent,action==='accept'?/勇士工会任务第1阶段.*10 级/:/认证书 × 1.*600 经验/);
  x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
  assert.equal(x.preview(),true);const pending=x.ui.confirm();await x.ui.confirm();
  assert.equal(x.calls.length,1);const r=x.calls[0],op=guildOperation(r.body);
  assert.equal(r.body.expected.hero.experience,'165614');
  x.ui.world.quests['138']=action==='accept'?1:2;
  if(action==='submit'){x.ui.world.player.experience='166214';x.ui.world.inventory.pocket['2']=item(2,4417)}
  x.event(op);r.resolve(op);await pending;
  assert.equal(x.ui.busy,false);assert.equal(x.ui.operation.status,'confirmed');
  assert.match(x.node('status').textContent,action==='accept'?/任务日志已确认接取/:/165614 → 166214.*当前背包认证书 × 1/);
  assert.equal(x.calls.length,1);
 }
});
test('guild preview invalidates on experience, level, identity or next level change',async()=>{
 for(const patch of [{experience:'165615'},{next_experience:'193507'},{name:'其他角色'},{level:25}]){
  const x=setup(guildState('submit'));assert.equal(x.preview(),true);Object.assign(x.ui.world.player,patch);
  await x.ui.confirm();assert.equal(x.calls.length,0);
 }
 for(const patch of [{experience:'0165614'},{next_experience:'166214'},{level:9}]){
  const s=guildState('submit');Object.assign(s.world.player,patch);Object.assign(s.quest_action.candidate.expected.hero,patch);
  const x=setup(s);assert.equal(x.preview(),false);assert.equal(x.calls.length,0);
 }
});
test('guild missing evidence, wrong inventory slot, malformed XP or another hero cannot show a confirmed receipt',async()=>{
 for(const change of [o=>o.dialog=null,o=>o.item=null,o=>o.experience=null,o=>o.quest=null,o=>o.item.slot=5,o=>o.item.count=2,o=>o.experience='166213',o=>o.dialog=reply('恭喜你,其他人')]){
  const x=setup(guildState('submit'));x.preview();const pending=x.ui.confirm(),r=x.calls[0],op=guildOperation(r.body);
  change(op.observed);x.event(op);r.resolve(op);await pending;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.doesNotMatch(x.node('status').textContent,/交付已确认/);
  assert.equal(x.calls.length,1);
 }
});
test('guild reentry displays actual quest and bag after an unconfirmed delivery without replay',async()=>{
 const x=setup(guildState('submit'));x.preview();const pending=x.ui.confirm(),r=x.calls[0],op=guildOperation(r.body);
 op.status='unconfirmed';op.observed.item=null;
 x.event(op);r.resolve(op);await pending;
 const s=guildState('submit');s.last_event_id=20;s.npc_session.dialog=null;s.world.quests['138']=2;
 s.quest_action={candidate:null,operation:{...op,prior_session:true}};
 x.live.generation++;x.ui.clear();x.ui.sync(s);
 assert.match(x.node('status').textContent,/上次任务操作记录.*未确认.*勇士工会任务第1阶段已完成.*当前背包认证书 × 0/);
 assert.doesNotMatch(x.node('status').textContent,/交付已确认/);assert.equal(x.calls.length,1);
});
function huntState(){
 const s=guildState('accept'),c=s.quest_action.candidate;
 c.expected.quests['138']=2;
 c.expected.inventory.pocket['2']=item(2,4417);
 s.world.quests=copy(c.expected.quests);s.world.inventory=copy(c.expected.inventory);
 const text='哇，你很幸运的，我们为新人准备了一些东西，但是，是什么呢？你想拥有它们吗？';
 const choice={id:62,text:'想啊',text_encoding_valid:true};
 Object.assign(s.npc_session.dialog,{text,text_encoding_valid:true,
  items:[{id:0,text,text_encoding_valid:true},choice],options:[choice]});
 return s;
}
function huntOperation(body){
 const op=receipt(body,'confirmed');
 op.quest=op.observed.quest.quest=139;
 op.observed.dialog=reply('OK。马吉利塔的一个暴发户想用怪物的皮制作地毯。但是他需要的是一种特殊怪物的皮——拳击兔的皮。所以你的任务是到彼斯克罗猎杀拳击兔收集10张拳击兔的皮。祝你好运。');
 return op;
}
test('guild stage two preview binds exact menu 62 and requires both 139 and character reply',async()=>{
 const x=setup(huntState());
 assert.match(x.node('status').textContent,/第2阶段需要 15 级/);
 assert.equal(x.preview(),true);assert.match(x.node('details').textContent,/第2阶段.*025.*拳击兔.*10 张/);
 x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
 assert.equal(x.preview(),true);const wait=x.ui.confirm();await x.ui.confirm();
 const r=x.calls[0];assert.deepEqual(r.body,{...huntState().quest_action.candidate,request_id:'quest-1'});
 const op=huntOperation(r.body),partial=copy(op);
 partial.status='pending';partial.observed.dialog=null;
 x.ui.world.quests['139']=1;x.event(partial);
 assert.equal(x.ui.operation.status,'pending');assert.ok(x.ui.busy);
 assert.doesNotMatch(x.node('status').textContent,/已确认领取任务139/);
 x.event(op);r.resolve(op);await wait;
 assert.equal(x.ui.busy,false);assert.equal(x.ui.operation.quest,139);
 assert.match(x.node('status').textContent,/已确认领取任务139.*0 \/ 10/);
 assert.equal(x.calls.length,1);
});
test('guild second-stage malformed replies, menu replacements and forged submissions cannot confirm',async()=>{
 for(const change of [s=>s.npc_session.dialog.text+=' ',s=>s.npc_session.dialog.items[0].text='相似',
  s=>s.npc_session.dialog.options[0].id=72,s=>s.quest_action.candidate.action='submit',
  s=>s.quest_action.candidate.expected.hero.level=s.world.player.level=14,
  s=>s.quest_action.candidate.expected.quests['139']=s.world.quests['139']=1]){
  const s=huntState();change(s);const x=setup(s);assert.equal(x.preview(),false);assert.equal(x.calls.length,0);
 }
 for(const change of [o=>o.dialog=null,o=>o.quest=null,o=>o.dialog=reply('近似回复'),o=>o.quest.quest=138]){
  const x=setup(huntState());x.preview();const wait=x.ui.confirm(),r=x.calls[0],op=huntOperation(r.body);
  change(op.observed);x.event(op);r.resolve(op);await wait;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);
  assert.doesNotMatch(x.node('status').textContent,/已确认领取任务139/);
 }
});
test('guild hunt progress after reentry tracks current bag and never enables delivery',async()=>{
 const s=huntState(),op=huntOperation({...s.quest_action.candidate,request_id:'old'});
 op.status='unconfirmed';op.observed.dialog=null;op.prior_session=true;
 s.quest_action={candidate:null,operation:op};s.npc_session.dialog.options[0].id=72;
 s.world.map='025';s.world.quests['139']=1;s.world.drops={a:{item:4418,count:5}};
 const x=setup(s);
 assert.match(x.node('status').textContent,/上次任务操作记录.*未确认.*0 \/ 10/);
 x.ui.world.inventory.pocket['6']=item(6,4418,10);x.ui.event({type:'inventory',epoch:3,id:6});
 assert.match(x.node('status').textContent,/10 \/ 10.*暂未开放交付/);
 assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
});
function deliveryState(){
 const s=huntState(),c=s.quest_action.candidate;
 c.action='submit';c.expected.quests['139']=1;
 c.expected.inventory.pocket['5']=item(5,4418,4);
 c.expected.inventory.pocket['12']=item(12,4418,6);
 c.expected.roster={revision:1,slots:{'1:0':[1,0,'a'.repeat(64)]}};
 Object.assign(s.world,{quests:copy(c.expected.quests),inventory:copy(c.expected.inventory),
  pet_roster_revision:1,pets_snapshot_complete:true,
  pets:{'1:0':{storage:1,slot:0,generation:1,projection_revision:0,origin:{raw_hash:'a'.repeat(64)}}}});
 const text='收集10张拳击兔的皮，这很容易...你做到了吗？',choice={id:72,text:'是的',text_encoding_valid:true};
 Object.assign(s.npc_session.dialog,{text,text_encoding_valid:true,
  items:[{id:0,text,text_encoding_valid:true},choice],options:[choice]});
 return s;
}
test('Belle routes stop when stage, exact costs or reward space diverge',()=>{
 for(const [build,scenarios] of [
  [()=>guildState('submit'),[
   w=>w.player.level=9,w=>w.player.next_experience='166214',w=>w.quests[139]=1,
   w=>w.inventory.pocket[2]=item(2,4417),
   w=>{for(let k=0;k<80;k++)w.inventory.pocket[k]=item(k,354)}]],
  [deliveryState,[
   w=>w.player.level=14,w=>w.player.next_experience='173614',w=>w.quests[140]=1,
   w=>w.inventory.pocket[5].count=5,w=>w.inventory.pocket[12].option=1,
   w=>w.inventory.pocket[5].duration=8,w=>w.pets_snapshot_complete=false,
   w=>w.pets['0:0']={storage:0,slot:0},w=>w.pets['1:0'].generation=2,
   w=>{for(let slot=1;slot<20;slot++)w.pets['1:'+slot]={...w.pets['1:0'],slot}}]]]){
  for(const change of scenarios){
   const x=setup(build());
   assert.equal(x.ui.objectives()[0].destination,'guild');
   change(x.ui.world);
   assert.equal(x.ui.objectives()[0].destination,null,String(change));
   assert.doesNotMatch(x.ui.guildText(),/预览交付/);
   assert.equal(x.preview(),false);
   assert.equal(x.calls.length,0);
  }
 }
 for(const build of [deliveryState,()=>guildState('submit')]){
  const s=build();
  for(const inv of [s.world.inventory,s.quest_action.candidate.expected.inventory])inv.equipment[6]=item(6,5917,0);
  const broken=setup(s);
  assert.equal(broken.ui.objectives().length,0);
  assert.equal(broken.preview(),false);
 }
 const x=setup(deliveryState()),w=x.ui.world;
 w.inventory.pocket[12].count=5;
 assert.equal(x.ui.objectives()[0].destination,'boxing-rabbit');
 w.inventory.pocket[12].synergy=1;
 assert.equal(x.ui.objectives()[0].destination,null);
 assert.match(x.ui.guildText(),/恰好/);
});
function deliveryOp(body){
 const op=receipt(body,'confirmed');op.quest=op.observed.quest.quest=139;
 Object.assign(op.observed,{
  dialog:reply('我已经收到了10张拳击兔的皮。这是给你的薪酬，这是不是不够，但是对于新人来说已经足够了。不要失望，当你达到更高等级的时候，你会得到更多的回报的，好好努力'),
  consumed:[item(5,4418,4),item(12,4418,6)],pet:{resource:101,storage:1,slot:1,level:18,variant:1,raw_hash:'b'.repeat(64)},
  experience:'173614'});
 return op;
}
test('quest 139 exact 72 preview lists all costs and rewards and confirms once',async()=>{
 const s=deliveryState(),x=setup(s),before=copy(x.ui.world);
 assert.match(x.node('status').textContent,/10 \/ 10.*返回.*贝乐/);
 assert.equal(x.ui.objectives().find(r=>r.title.includes('工会')).destination,'guild');
 assert.ok(x.preview());
 assert.match(x.node('details').textContent,/扣除 10 张.*槽位 5 × 4.*槽位 12 × 6.*8000 经验.*拳击兔.*宠物口袋 1.*无法撤销/);
 x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
 assert.ok(x.preview());const wait=x.ui.confirm();await x.ui.confirm();
 assert.equal(x.calls.length,1);const r=x.calls[0];assert.deepEqual(r.body,{...s.quest_action.candidate,request_id:'quest-1'});
 const op=deliveryOp(r.body),partial=copy(op);
 partial.status='pending';partial.observed.pet=null;x.event(partial);
 assert.match(x.node('status').textContent,/已收到扣料记录/);
 assert.doesNotMatch(x.node('status').textContent,/交付已确认/);assert.ok(x.ui.busy);
 x.event(op);r.resolve(op);await wait;assert.equal(x.calls.length,1);
 assert.match(x.node('status').textContent,/139 交付已确认.*拳击兔.*宠物口袋 1.*173614/);
 assert.deepEqual(copy(x.ui.world),before,'receipt never projects or creates assets');
});
test('quest 139 forbids stale menu, incomplete assets, changed roster and crossing a level',async()=>{
 for(const change of [s=>s.npc_session.dialog.text+=' ',s=>s.npc_session.dialog=huntState().npc_session.dialog,
  s=>s.world.pets_snapshot_complete=false,s=>s.world.pet_roster_revision++,s=>s.world.pets['1:0'].generation++,
  s=>s.world.player.experience=s.quest_action.candidate.expected.hero.experience='191014',
  s=>s.world.inventory.pocket['5'].count=s.quest_action.candidate.expected.inventory.pocket['5'].count=3]){
  const s=deliveryState();change(s);const x=setup(s);
  assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
 }
 const x=setup(deliveryState());assert.ok(x.preview());x.ui.world.pet_roster_revision++;
 await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('quest 139 partial or substituted results cannot report successful delivery',async()=>{
 for(const change of [o=>o.dialog=null,o=>o.quest=null,o=>o.experience='173615',o=>o.pet=null,
  o=>o.pet.slot=0,o=>o.pet.resource=100,o=>o.pet.raw_hash='bad',o=>o.consumed.pop(),
  o=>o.consumed.reverse(),o=>o.consumed[1].count++,o=>o.dialog=reply('我已经收到了')]){
  const x=setup(deliveryState());assert.ok(x.preview());
  const wait=x.ui.confirm(),r=x.calls[0],op=deliveryOp(r.body);change(op.observed);
  x.event(op);r.resolve(op);await wait;
  assert.equal(x.ui.operation,null);assert.ok(x.ui.busy);assert.equal(x.calls.length,1);
  assert.doesNotMatch(x.node('status').textContent,/139 交付已确认/);
 }
});
const goddessReplies={
 104:['好，我相信你。祝你好运。','好东西！不错小伙子！你需要的其他东西可以到伊斯拉布湿地去找凌柏林(X:214, Y:165)，他会想办法帮助你的','如果你忘记了自己需要做什么任务，你可以点击屏幕右下角的“任务”按钮'],
 105:['呵呵，我讨厌懦夫。请快帮我！','非常感谢你！我要是像你一样勇猛就好了。现在你到黑尔斯波入口找警卫兵洛维德吧(X:227, Y:62)，他需要你的帮助。','我需要你的帮助找到女神的腰带，抓住刺刺猪和绿蔬就能得到！拜托了！'],
 106:['快点...我的身体越来越弱了','哦，谢谢你，我感觉好多了！你终于找到第三件宝贝。现在去找鲁狄斯的杰里西（X：47 Y：158）吧，他会带给你女神的祝福的。','快点给我精灵的戒指，谢谢。。']
};
function goddessState(q,action='accept',hasItem=false){
 const s=guildState(action),c=s.quest_action.candidate,resource={104:263,105:220,106:217}[q];
 c.expected_resource=resource;c.expected.quests={'138':2};
 for(let previous=104;previous<q;previous++)c.expected.quests[previous]=2;
 if(action==='submit')c.expected.quests[q]=1;
 if(hasItem)c.expected.inventory.pocket['2']=item(2,{104:178,105:179,106:180}[q]);
 s.world.map={104:'017',105:'014',106:'002'}[q];
 s.world.quests=copy(c.expected.quests);s.world.inventory=copy(c.expected.inventory);s.world.entities['5:7'].resource=resource;
 Object.assign(s.npc_session.dialog,{resource,options:[{id:action==='accept'?12:2,text:'继续',text_encoding_valid:true}]});
 return s;
}
function blessingOp(q,body,status){
 const op=receipt(body,status);op.quest=q;
 if(op.observed.quest)op.observed.quest.quest=q;
 op.observed.dialog=reply(goddessReplies[q][status==='rejected'?2:op.action==='accept'?0:1]);
 return op;
}
test('goddess chain previews, cancels, clearly rejects missing material and confirms a non-consuming submission',async()=>{
 for(const q of [104,105,106])for(const [action,held,status] of [['accept',false,'confirmed'],['submit',false,'rejected'],['submit',true,'confirmed']]){
  const x=setup(goddessState(q,action,held)),before=copy(x.ui.world.inventory);
  assert.equal(x.preview(),true);const details=x.node('details').textContent;
  assert.match(details,{104:/女神的祝福第1阶段.*祝福项链/,105:/女神的祝福第2阶段.*女神的腰带/,106:/女神的祝福第3阶段.*精灵的戒指/}[q]);
  assert.match(details,/1000 GP/);if(held)assert.match(details,/保留物品/);
  x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
  x.preview();const pending=x.ui.confirm(),r=x.calls[0],op=blessingOp(q,r.body,status);
  x.event(op);r.resolve(op);await pending;
  assert.equal(x.ui.busy,false);assert.equal(x.ui.operation.status,status);assert.equal(x.calls.length,1);
  assert.deepEqual(copy(x.ui.world.inventory),before);
  if(status==='rejected')assert.match(x.node('status').textContent,/未接受此次提交/);
 }
});
test('goddess progress follows the bag and server log only',()=>{
 const x=setup(goddessState(104,'submit'));
 assert.match(x.node('status').textContent,/祝福项链 × 0.*飞天猪或奶嘴鹰/);
 x.ui.world.inventory.pocket['2']=item(2,178);x.ui.paint();
 assert.match(x.node('status').textContent,/祝福项链 × 1.*埃克特（202，164）/);
 x.ui.world.quests['104']=2;x.ui.paint();
 assert.match(x.node('status').textContent,/第1阶段已完成.*第2阶段.*凌柏林（37，61）/);
 x.ui.world.quests['105']=1;x.ui.paint();
 assert.match(x.node('status').textContent,/女神的腰带 × 0.*绿蔬/);
 assert.equal(x.ui.objectives()[0].destination,'green-veg');
 x.ui.world.inventory.pocket['3']=item(3,179);
 assert.equal(x.ui.objectives()[0].destination,'ling');
 for(const op of [{status:'pending'},{status:'conflict'},{status:'unconfirmed'},{action:'submit',status:'confirmed'}]){
  x.ui.previousOperation={quest:105,...op};
  assert.equal(x.ui.objectives()[0].destination,null);
  assert.match(x.ui.goddessText(),/先核对任务结果/);
 }
 x.ui.previousOperation=null;
 x.ui.world.quests[107]=1;
 assert.equal(x.ui.objectives()[0].destination,null);
 delete x.ui.world.quests[107];
 x.ui.world.player.level=5;
 assert.equal(x.ui.objectives()[0].destination,null);
 x.ui.world.player.level=6;
 x.ui.world.quests['105']=2;x.ui.paint();
 assert.match(x.node('status').textContent,/前两个阶段已完成.*第3阶段.*洛维德（134，121）/);
 x.ui.world.quests['106']=1;x.ui.world.drops={1:{item:180,count:1}};x.ui.paint();
 assert.match(x.node('status').textContent,/精灵的戒指 × 0.*飞天龙或红眼蓝鲸/);
 x.ui.world.inventory.pocket['4']=item(4,180);x.ui.paint();
 assert.match(x.node('status').textContent,/精灵的戒指 × 1.*洛维德（134，121）.*物品保留/);
 x.ui.world.quests['106']=2;x.ui.paint();
 assert.match(x.node('status').textContent,/前三个阶段已完成.*保留三件圣物.*属性点奖励未启用/);
 assert.equal(x.calls.length,0);
});
test('third-stage preview requires both prior stages and cannot act on the final relic trade',async()=>{
 for(const patch of [q=>delete q['104'],q=>q['105']=1,q=>q['107']=1]){
  const s=goddessState(106);patch(s.world.quests);patch(s.quest_action.candidate.expected.quests);
  const x=setup(s);assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
 }
 const s=goddessState(106,'submit',true);
 s.npc_session.dialog.resource=s.world.entities['5:7'].resource=s.quest_action.candidate.expected_resource=296;
 const x=setup(s);assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('goddess stage, role and item binding block mismatched requests and false confirmations',async()=>{
 for(const patch of [s=>s.world.quests['104']=1,s=>s.quest_action.candidate.expected.quests['104']=1,
  s=>s.world.player.level=5,s=>s.world.map='017',s=>s.world.entities['5:7'].resource=263]){
  const s=goddessState(105);patch(s);const x=setup(s);
  assert.equal(x.preview(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
 }
 for(const held of [true,false]){
  const x=setup(goddessState(105,'submit',held));x.preview();const pending=x.ui.confirm(),r=x.calls[0],op=blessingOp(105,r.body,'confirmed');
  if(held)op.observed.dialog=reply(goddessReplies[104][1]);
  x.event(op);r.resolve(op);await pending;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);
 }
});
(async()=>{for(const [name,fn] of tests){let timeout;try{await Promise.race([fn(),new Promise((_,reject)=>{timeout=setTimeout(()=>reject(Error('Unfinished test: '+name)),5000)})])}finally{clearTimeout(timeout)}console.log('PASS '+name)}console.log(tests.length+' QuestActionUI groups passed; synthetic DOM/authority, no live quest actions.')})().catch(error=>{console.error(error);process.exitCode=1});
