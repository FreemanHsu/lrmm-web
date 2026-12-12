'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const fields=['power','quick','accuracy','luck'];
const combatFields=['role-attack','role-hit-rate','role-evasion'];
const ids=['role-experience','role-panel','role-name','role-level','role-vitals','role-free-points',...combatFields,...fields.map(x=>'role-'+x),...fields.map(x=>'growth-'+x),'growth-preview','growth-confirm','growth-cancel','growth-status'];
class Element{constructor(){this.textContent='';this.disabled=false}set innerHTML(_){throw Error('Unsafe HTML')}}
const state=()=>({epoch:3,last_event_id:5,ready:true,metrics:[{server_tick:0,received_ms:0,rtt_ms:0}],latest:[],world:{map:'057',player:{name:'<角色>',entity_id:22,level:7,free_points:3,hp:16,max_hp:19,stats:[99,12,23,34,45,6,7,8,9,10,16,11,19,21]},inventory:{pocket:{},equipment:{}},pets_snapshot_complete:true,skills_snapshot_complete:true},growth_operation:null,growth_operations:[]});
const receipt=(body,status='pending')=>({kind:'allocate_stat',...copy(body),status,observed:status==='confirmed'?{stats:[99,82,23,34,45,6,7,8,9,10,16,11,29,21],free_points:body.expected.free_points-1,budget:0}:null});
function setup(s=state()){
 const nodes=new Map(ids.map(id=>[id,new Element])),calls=[];let id=0,refreshes=0,eventId=5,shared='';
 const context=vm.createContext({window:{},document:{getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>`growth-${++id}`},performance,clearTimeout});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),context);
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/growth-ui.js','utf8'),context);
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),context);
 const root=vm.runInContext('window',context);let ui;
 const live=new root.LiveConnection(s=>ui.sync(s),()=>{},()=>{},e=>ui.event(e));live.epoch=3;live.generation=1;live.lastId=5;live.ready=true;
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));
 live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,growthGate:()=>shared};ui=new root.GrowthUI(view);ui.sync(s);
 return {ui,live,view,calls,root,context,node:id=>nodes.get(id),choose:(attribute='power')=>nodes.get('growth-'+attribute).onclick(),event:(op,patch={})=>ui.event({type:'growth_operation',id:++eventId,epoch:live.epoch,operation:op,...patch}),get refreshes(){return refreshes},set shared(value){shared=value}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('browser and CommonJS exports, original labels and actual four fields',()=>{
 assert.equal(typeof require('../../web/growth-ui.js'),'function');
 const x=setup();assert.equal(x.node('role-name').textContent,'<角色>');assert.equal(x.node('role-level').textContent,'7');assert.equal(x.node('role-free-points').textContent,'3');assert.equal(x.node('role-vitals').textContent,'HP 16/19 · MP 11/21');
 for(const [i,label] of ['力量','敏捷','准确','幸运'].entries()){assert.equal(x.node('growth-'+fields[i]).textContent,label+' +1');assert.equal(x.node('role-'+fields[i]).textContent,String(state().world.player.stats[i+1]))}
});
test('exact experience remaining and safe intermediate level updates',()=>{
 const x=setup(),p=x.ui.world.player,read=()=>x.node('role-experience').textContent;
 assert.equal(read(),'经验待同步');
 Object.assign(p,{experience:'9007199254740993',base_experience:'9007199254740900',next_experience:'9007199254740996'});
 x.ui.paint();assert.equal(read(),'累计经验 9007199254740993 · 距离升级还需 3');
 p.experience=p.next_experience;x.ui.paint();assert.match(read(),/等待等级同步/);
 p.experience='18446744073709551616';x.ui.paint();assert.equal(read(),'经验待同步');
 x.ui.clear();assert.equal(read(),'经验待同步');
});
test('confirmed deltas use exact receipt pair, never preview or later projections',async()=>{
 const x=setup();x.choose();const submit=x.ui.confirm(),call=x.calls[0],status=()=>x.node('growth-status').textContent;
 x.event(receipt(call.body));assert.doesNotMatch(status(),/→/);
 x.event(receipt(call.body,'confirmed'));call.resolve();await submit;
 assert.match(status(),/力量 12 → 82 · 攻击力 16~17 → 44~45 · HP 上限 19 → 29/);
 const old=status();x.ui.world.player.stats[1]=88;x.ui.paint();assert.equal(status(),old);
});
test('original combat totals use authoritative stats, native integer rounding and no percent suffix',()=>{
 const cases=[
  {values:[12,23,34,6,7,8,9],display:['16~17','40','30']},
  {values:[0,0,0,0,0,0,0],display:['0~0','0','0']},
  {values:[2,7,3,11,13,17,19],display:['18~20','14','20']},
  {values:[1,7,3,11,13,17,19],display:['17~19','14','20']},
  {values:Array(7).fill(65535),display:['98302~98302','131070','131070']},
 ];
 for(const {values,display} of cases){
  const s=state();[1,2,3,5,6,7,8].forEach((index,i)=>s.world.player.stats[index]=values[i]);
  const before=copy(s),x=setup(s);
  assert.deepEqual(combatFields.map(id=>x.node(id).textContent),display);assert.deepEqual(s,before);assert.equal(x.calls.length,0);
  x.ui.world.player.stats[9]=65535;x.ui.paint();assert.deepEqual(combatFields.map(id=>x.node(id).textContent),display);
 }
 const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8'),panel=html.match(/<section[^>]+id="role-panel"[\s\S]*?<\/section>/)[0];
 for(const [id,label] of [['role-attack','攻击力'],['role-hit-rate','命中率'],['role-evasion','回避率']])assert.ok(panel.includes(`${label}：<span id="${id}">待同步</span>`));
 assert.doesNotMatch(panel,/stats\[|AP|HIT|%|％/);
});
test('missing stats, disconnect and character/session replacement never retain combat totals',()=>{
 const x=setup();
 for(const invalid of [undefined,null,[],Array(13).fill(1),Array(14).fill('1'),Array(14).fill(65536)]){
  const s=state();s.world.player.stats=invalid;x.ui.sync(s);
  assert.deepEqual(combatFields.map(id=>x.node(id).textContent),Array(3).fill('待同步'));
 }
 x.ui.sync(state());x.ui.event({type:'phase',phase:'offline',epoch:3,id:6});
 assert.deepEqual(combatFields.map(id=>x.node(id).textContent),Array(3).fill('待同步'));
 const fresh=state();fresh.world.player.entity_id=44;delete fresh.world.player.stats;x.ui.sync(fresh);
 assert.deepEqual(combatFields.map(id=>x.node(id).textContent),Array(3).fill('待同步'));
 x.live.epoch=4;x.live.generation=2;fresh.epoch=4;fresh.world.player.stats=Array(14).fill(20);x.ui.sync(fresh);
 assert.deepEqual(combatFields.map(id=>x.node(id).textContent),['30~30','40','40']);
 x.ui.sync(state(),1);x.ui.event({type:'phase',phase:'offline',epoch:3,id:99},1);
 assert.deepEqual(combatFields.map(id=>x.node(id).textContent),['30~30','40','40']);
 x.ui.clear();assert.deepEqual(combatFields.map(id=>x.node(id).textContent),Array(3).fill('待同步'));assert.equal(x.calls.length,0);
});
test('equipment BC, BD and level projections repaint totals without predicting or mutating server data',()=>{
 const x=setup(),game=Object.create(x.root.GameplayUI.prototype);
 Object.assign(game,{world:x.ui.world,v:x.view,paint(){}});
 const deliver=e=>{game.event(e);const projected=copy(game.world);x.ui.event(e);assert.deepEqual(copy(game.world),projected)};
 x.choose();assert.deepEqual(combatFields.map(id=>x.node(id).textContent),['16~17','40','30']);x.ui.cancel();
 deliver({type:'equipment_delta',epoch:3,id:6,scope:'own',actor:22,slot:6,appearance:1,item:{item:5910,option:1,option_level:1}});
 assert.deepEqual(combatFields.map(id=>x.node(id).textContent),['16~17','40','30']);
 const equipped=copy(state().world.player.stats);equipped[5]=27;equipped[7]=50;equipped[8]=60;
 deliver({type:'player_stats',epoch:3,id:7,actor_kind:3,stats:equipped,free_points:3,budget:9,hp:16,max_hp:19});
 assert.deepEqual(combatFields.map(id=>x.node(id).textContent),['58~68','61','30']);
 deliver({type:'vitals',epoch:3,id:8,actor_kind:3,index:10,value:14});assert.equal(x.node('role-vitals').textContent,'HP 14/19 · MP 11/21');
 assert.deepEqual(combatFields.map(id=>x.node(id).textContent),['58~68','61','30']);
 deliver({type:'vitals',epoch:3,id:9,actor_kind:3,index:5,value:28});assert.equal(x.node('role-hit-rate').textContent,'62');
 const grown=Array(14).fill(20);
 deliver({type:'player_growth',epoch:3,id:10,actor_kind:3,level:8,free_points:8,base_experience:'100',next_experience:'200',stats:grown});
 assert.deepEqual(combatFields.map(id=>x.node(id).textContent),['30~30','40','40']);assert.equal(x.node('role-level').textContent,'8');
 assert.equal(x.node('role-free-points').textContent,'8');assert.equal(x.calls.length,0);
});
test('all four previews lock locally, cancellation sends nothing, exact single POST preserves values',async()=>{
 for(const attribute of fields){const x=setup(),before=copy(x.ui.world);x.choose(attribute);assert.equal(x.ui.busy,true);assert.equal(x.node('growth-confirm').disabled,false);assert.match(x.node('growth-preview').textContent,/消耗 1 自由属性点.*实际属性变化由服务器/);assert.doesNotMatch(x.node('growth-preview').textContent,/→/);
 x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);
 x.choose(attribute);const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.choose('luck');x.ui.cancel();await x.ui.confirm();
 assert.equal(x.calls.length,1);assert.equal(r.path,'/api/player/allocate');assert.deepEqual(r.body,{epoch:3,request_id:'growth-1',attribute,expected:{level:7,free_points:3,stats:before.player.stats}});assert.deepEqual(copy(x.ui.world),before);
 x.event(receipt(r.body,'confirmed'));r.resolve({status:'unconfirmed'});await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.deepEqual(copy(x.ui.world),before);
 }
});
test('unknown points differ from zero and all malformed states fail closed',async()=>{
 const edits=[s=>delete s.world.player.free_points,s=>s.world.player.free_points=0,s=>s.world.player.free_points=true,s=>s.world.player.free_points='3',s=>s.world.player.free_points=65536,s=>s.world.player.level=-1,s=>s.world.player.level=0,s=>s.world.player.entity_id='22',s=>s.world.player.stats=[],s=>s.world.player.stats[1]=false,s=>s.world.player.stats[10]=0,s=>s.world.player.stats[10]=20,s=>s.world.player.status=1,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>delete s.world.inventory.equipment];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);for(const f of fields)assert.equal(x.node('growth-'+f).disabled,true);x.choose();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const s=state();delete s.world.player.free_points;assert.equal(setup(s).node('role-free-points').textContent,'待同步');s.world.player.free_points=0;assert.equal(setup(s).node('role-free-points').textContent,'0');
 const x=setup();x.live.ready=false;x.choose();await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('shared gate required and preview does not recurse through busy',async()=>{
 const x=setup();delete x.view.growthGate;x.choose();assert.equal(x.ui.choice,null);
 x.view.growthGate=()=>'';x.choose();assert.equal(x.ui.busy,true);assert.equal(x.ui.gate(true),'');
 x.view.growthGate=()=> '正在移动';await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('growth-confirm').disabled,true);
});
test('full expected or actor/map/stream change invalidates preview',async()=>{
 for(const edit of [x=>x.ui.world.player.stats[13]++,x=>x.ui.world.player.free_points--,x=>x.ui.world.player.level++,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.generation++,x=>x.live.epoch++]){const x=setup();x.choose();edit(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.choice,null);assert.match(x.node('growth-status').textContent,/已变化/)}
});
test('HTTP receipt cannot confirm and an unknown transport refreshes once without retry',async()=>{
 for(const outcome of ['success','lost','refresh-failed']){const x=setup();let failures=0;if(outcome==='refresh-failed')x.live.refresh=()=>{failures++;return Promise.reject(Error('read failed'))};x.choose();const p=x.ui.confirm(),r=x.calls[0];if(outcome==='success')r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));await p;
 assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});x.choose();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(outcome==='refresh-failed'?failures:x.refreshes,1);
 }
});
test('authoritative terminals latch against repeated events and delayed HTTP',async()=>{
 for(const status of ['confirmed','unconfirmed','conflict'])for(const outcome of ['success','rejection','lost']){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body,'pending'));x.event(receipt(r.body,status==='confirmed'?'conflict':'confirmed'));
 if(outcome==='success')r.resolve({status:'unconfirmed'});else r.reject(Object.assign(Error('late'),{serverRejected:outcome==='rejection'}));await p;
 assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status!=='confirmed');assert.equal(x.refreshes,status==='confirmed'?0:1);
 }
});
test('explicit pre-submission rejection unlocks and never confirms',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm();x.calls[0].reject(Object.assign(Error('stale expected'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.match(x.node('growth-status').textContent,/网关未提交/);x.event(receipt(x.calls[0].body,'confirmed'));assert.equal(x.ui.operation,null);
});
test('pending authority survives rejection and HTTP success cannot advance it',async()=>{
 for(const reject of [true,false]){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));if(reject)r.reject(Object.assign(Error('late'),{serverRejected:true}));else r.resolve({status:'confirmed'});await p;assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.busy,true);assert.equal(x.refreshes,0)}
});
test('same epoch snapshot recovers own history before unrelated latest receipt',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],s=state();s.last_event_id=10;s.growth_operations=[receipt(r.body,'confirmed')];s.growth_operation=receipt({...r.body,request_id:'other-tab'},'pending');x.ui.sync(s);
 assert.equal(x.ui.operation.request_id,r.body.request_id);assert.equal(x.ui.operation.status,'confirmed');r.reject(Error('old promise'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.busy,false);
 s.growth_operations[0].observed.stats[1]=666;s.growth_operations[0].expected.stats[1]=777;assert.equal(x.ui.operation.observed.stats[1],82);assert.equal(x.ui.operation.expected.stats[1],12);
});
test('snapshot with no own receipt preserves pending request across stream replacement',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.ui.clear();const s=state();s.growth_operation=receipt({...r.body,request_id:'other-tab'},'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);r.reject(Error('old stream'));await p;assert.equal(x.refreshes,0);assert.equal(x.ui.request.request_id,r.body.request_id);
});
test('prior-session terminal is detached read-only history and cannot confirm new operation',async()=>{
 const old=receipt({epoch:2,request_id:'old',attribute:'quick',expected:{level:7,free_points:3,stats:state().world.player.stats}},'unconfirmed');old.prior_session=true;const s=state();s.growth_operation=old;const x=setup(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.match(x.node('growth-status').textContent,/上次操作记录/);old.expected.stats[1]=999;assert.equal(x.ui.previousOperation.expected.stats[1],12);
 x.choose();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'confirmed'),prior_session:true});assert.equal(x.ui.operation,null);x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
});
test('stale/future epochs, duplicate IDs, unready delivery and old generations are ignored',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');
 for(const epoch of [2,4])x.event(op,{epoch});x.event(op,{id:5});x.event(op,{id:'7'});x.ui.event({type:'growth_operation',epoch:3,id:8,operation:op},0);
 x.live.ready=false;x.event(op);x.live.ready=true;assert.equal(x.ui.operation,null);
 x.event(receipt(r.body),{id:20});x.event(op,{id:20});assert.equal(x.ui.operation.status,'pending');x.event(op,{id:21});assert.equal(x.ui.operation.status,'confirmed');r.resolve({});await p;
});
test('new epoch/actor rejects old promises and receipt context',async()=>{
 for(const kind of ['epoch','actor','map']){const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];if(kind==='epoch'){x.live.epoch=4;const s=state();s.epoch=4;x.ui.sync(s)}else if(kind==='actor'){x.ui.world.player.entity_id++}else x.ui.world.map='058';
 x.event(receipt(r.body,'confirmed'));r.reject(Error('late'));await p;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);if(kind==='epoch')assert.equal(x.ui.busy,false);
 }
});
test('malformed and mismatched receipts cannot change pending ownership',async()=>{
 const edits=[op=>op.attribute='stamina',op=>op.attribute=['power'],op=>op.status=['confirmed'],op=>op.attribute='quick',op=>op.kind='other',op=>op.expected.stats[0]++,op=>op.expected.free_points++,op=>op.expected.stats.pop(),op=>op.extra=true,op=>op.observed.free_points=3,op=>op.observed.budget=256,op=>op.epoch=4,op=>op.request_id='other'];
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null)}x.event(receipt(r.body,'confirmed'));r.resolve({});await p;
});
test('snapshot history malformed or duplicate cannot hijack own request',async()=>{
 const x=setup();x.choose();const p=x.ui.confirm(),r=x.calls[0];const s=state();s.growth_operations=[receipt(r.body,'confirmed'),receipt(r.body,'confirmed')];x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);r.resolve({});await p;assert.equal(x.refreshes,0);
});
test('snapshot and preview arrays are detached while current values remain server owned',()=>{
 const x=setup();x.choose();const chosen=copy(x.ui.choice.expected);x.ui.world.player.stats[1]=80;assert.deepEqual(copy(x.ui.choice.expected),chosen);x.ui.event({type:'player_stats',epoch:3,id:7});assert.equal(x.ui.choice,null);assert.equal(x.node('role-power').textContent,'80');
});
test('late read failure and stale phase cannot overwrite a newer snapshot',async()=>{
 const x=setup();let failRead;x.live.refresh=()=>new Promise((_,reject)=>failRead=reject);x.choose();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('lost'));await new Promise(resolve=>setImmediate(resolve));
 const s=state();s.last_event_id=20;s.growth_operation=receipt(r.body);x.ui.sync(s);x.ui.event({type:'phase',phase:'offline',epoch:3,id:19});assert.ok(x.ui.world);failRead(Error('old read'));await p;assert.equal(x.ui.unknown,false);assert.doesNotMatch(x.node('growth-status').textContent,/同步未完成/);
});
test('real LiveConnection refresh closes old stream and never POSTs again',async()=>{
 const x=setup();let opened=0;x.live.openEvents=()=>opened++;x.live.refresh=x.root.LiveConnection.prototype.refresh;x.choose();const p=x.ui.confirm(),r=x.calls[0];r.reject(Error('connection lost'));await p;assert.equal(opened,1);assert.equal(x.live.generation,2);assert.equal(x.ui.world,null);assert.equal(x.ui.busy,true);
 const s=state();s.growth_operation=receipt(r.body,'unconfirmed');await x.live.sync(s,2);x.choose();await x.ui.confirm();assert.equal(opened,1);assert.equal(x.calls.length,1);assert.equal(x.ui.operation.status,'unconfirmed');
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} GrowthUI groups passed; synthetic DOM/authority, no live allocation.`)})().catch(error=>{console.error(error);process.exitCode=1});
