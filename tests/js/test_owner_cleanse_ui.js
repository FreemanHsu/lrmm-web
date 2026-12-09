'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...children){this.children=children}set innerHTML(_){throw Error('Unsafe HTML')}}
const stats=(hp=50,mp=140,maxHP=60,maxMP=200)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,maxHP,maxMP];
const pet=slot=>({storage:0,slot,generation:slot+7,resource:208+slot,name:'宠物 <'+slot+'>',variant:0,hp:50,max_hp:60,stats_current:true,stats:stats()});
const profile=level=>({skill:25,level,target:'self_or_owned_pet',mp_cost:[40,50,60][level-1],max_distance:8,duration_ms:0,cooldown_ms:[3000,4000,5000][level-1]});
const state=(level=3)=>({epoch:3,last_event_id:5,owner_cleanse_capability:profile(level),world:{map:'057',player:{entity_id:22,hp:50,max_hp:60,status:0,stats:stats()},skills_snapshot_complete:true,skills:[{skill:25,level}],pets_snapshot_complete:true,pets:{'0:0':pet(0),'0:1':pet(1),'0:2':pet(2),'1:0':{...pet(0),storage:1}},skill_effects:{epoch:3,kind:3,entity:22,complete:true,effects:[{skill:23,effect:8},{skill:24,effect:9},{skill:31,effect:15}],known_absent:[]},skill_operation:null}});
function receipt(body,status='pending',expected=body.target.kind===3?[{skill:23,effect:8},{skill:31,effect:15}]:[],ended=[]){const matched=expected.filter(r=>ended.some(x=>x.skill===r.skill&&x.effect===r.effect));return {kind:'owner_cleanse',epoch:body.epoch,request_id:body.request_id,skill:25,level:body.expected.level,target:copy(body.target),expected:{mp:body.expected.mp,cost:profile(body.expected.level).mp_cost,effects:copy(expected)},status,cast_confirmed:status==='confirmed',mp_observed:status==='confirmed',success_observed:status==='confirmed',effects_complete:body.target.kind===3,ended_effects_observed:copy(ended),expected_effects_ended_observed:copy(matched),expected_effects_all_ended_observed:!!expected.length&&matched.length===expected.length,effect_end_causality_proven:false,started_ms:123.5,...(status==='confirmed'?{raw_result:1}:status==='rejected'?{raw_result:4}:{})}}
function setup(s=state()){
 const nodes=new Map(['target','select','confirm','cancel','preview','status'].map(k=>['owner-cleanse-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const context=vm.createContext({window:{},document:{createElement:()=>new Element,getElementById:id=>{assert.ok(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'cleanse-'+(++count)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/owner-cleanse-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),ownerPets:copy(s.world.pets),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,cell:[100+slot,100],target:[100+slot,100],motion_revision:0,position_valid:true}]))};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,ownerCleanseGate:()=>shared},ui=new context.window.OwnerCleanseUI(view);ui.sync(s);
 return {ui,live,view,calls,node:id=>nodes.get('owner-cleanse-'+id),choose:key=>{nodes.get('owner-cleanse-target').value=key;nodes.get('owner-cleanse-target').onchange()},event:(op,patch={},generation=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},generation),get refreshes(){return refreshes},set shared(x){shared=x}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('three exact learned profiles; self default; read-only host profile',()=>{
 assert.equal(typeof require('../../web/owner-cleanse-ui.js'),'function');
 for(let level=1;level<=3;level++){const x=setup(state(level));assert.deepEqual(copy(x.ui.getProfile()),profile(level));assert.equal(x.ui.selectedKey,'self');assert.equal(x.node('target').children.length,4);assert.equal(x.ui.select(),true);assert.match(x.node('preview').textContent,new RegExp(profile(level).mp_cost+' MP'));x.ui.cancel();assert.equal(x.calls.length,0);x.ui.getProfile().mp_cost=1;assert.equal(x.ui.capability.mp_cost,profile(level).mp_cost)}
});
test('self and all three pets use owner entity; one exact HTTP; never expose private fields or mutate authority',async()=>{
 for(const key of ['self','pet0','pet1','pet2']){const x=setup(),before=copy(x.ui.world);x.choose(key);assert.equal(x.ui.select(),true);const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert.equal(x.calls.length,1);const kind=key==='self'?3:Number(key.slice(3));assert.equal(r.path,'/api/skill/owner-cleanse');assert.deepEqual(r.body,{epoch:3,request_id:'cleanse-1',expected:{skill:25,level:3,mp:140},target:{kind,id:22,generation:kind===3?0:kind+7,resource:kind===3?0:kind+208}});x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);assert.deepEqual(copy(x.ui.world),before)}
});
test('cancel and target changes never send; pet preview honestly unknown; complete empty self allows no-poison consumption',async()=>{
 const x=setup();x.ui.select();x.choose('pet1');assert.equal(x.ui.preview,null);x.ui.select();assert.match(x.node('preview').textContent,/状态未知.*不能宣称无毒或全清/);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);
 const s=state();s.world.skill_effects.effects=[{skill:24,effect:9}];const y=setup(s);assert.equal(y.ui.select(),true);assert.match(y.node('preview').textContent,/无已知可清毒槽，仍会消耗 MP/);const p=y.ui.confirm(),r=y.calls[0];y.event(receipt(r.body,'confirmed',[],[{skill:25,effect:10}]));r.resolve({});await p;assert.match(y.node('status').textContent,/只表示消费成功/);assert.match(y.node('status').textContent,/25:10 不是清毒证据/);assert.deepEqual(y.ui.world.skill_effects.effects,[{skill:24,effect:9}]);
});
test('profile, learned completeness, live owner and MP gates fail closed',async()=>{
 const edits=[s=>delete s.owner_cleanse_capability,s=>s.owner_cleanse_capability.extra=1,s=>s.owner_cleanse_capability.skill=17,s=>s.owner_cleanse_capability.level=0,s=>s.owner_cleanse_capability.level=4,s=>s.owner_cleanse_capability.target='self',s=>s.owner_cleanse_capability.mp_cost=59,s=>s.owner_cleanse_capability.max_distance=9,s=>s.owner_cleanse_capability.duration_ms=1,s=>s.owner_cleanse_capability.cooldown_ms=3000,s=>s.world.skills_snapshot_complete=false,s=>s.world.skills=[],s=>s.world.skills.push({skill:25,level:3}),s=>s.world.skills[0].level=2,s=>s.world.player.stats[11]=59,s=>s.world.player.stats[11]=201,s=>s.world.player.stats.pop(),s=>s.world.player.hp=49,s=>s.world.player.status=1,s=>s.world.player.entity_id=1024,s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('incomplete or stale owner effect projection stays unknown; known occupied10 blocks',()=>{
 for(const edit of [s=>delete s.world.skill_effects,s=>s.world.skill_effects.complete=false,s=>s.world.skill_effects.epoch=2,s=>s.world.skill_effects.entity=23,s=>s.world.skill_effects.effects.push({skill:23,effect:8}),s=>s.world.skill_effects.known_absent=[8]]){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false);assert.match(x.node('preview').textContent,/未知/);x.choose('pet0');assert.equal(x.ui.select(),false)}
 const s=state();s.world.skill_effects.effects.push({skill:25,effect:10});const x=setup(s);assert.equal(x.ui.select(),false);assert.match(x.node('status').textContent,/槽 10 已占用/);x.choose('pet0');assert.equal(x.ui.select(),true);
});
test('pocket, dead, variant1, stale roster, malformed stats and old-generation pets unavailable',()=>{
 const edits=[x=>x.ui.world.pets['0:0'].storage=1,x=>x.ui.world.pets['0:0'].variant=1,x=>x.ui.world.pets['0:0'].hp=0,x=>x.ui.world.pets['0:0'].status=1,x=>x.ui.world.pets['0:0'].stats_current=false,x=>x.ui.world.pets['0:0'].stats.pop(),x=>x.ui.world.pets['0:0'].resource=0,x=>x.ui.world.pets['0:0'].generation=0,x=>x.live.ownerPets['0:0'].generation++,x=>x.live.ownerPets['0:0'].resource++,x=>delete x.live.ownerPets['0:0'],x=>x.ui.world.pets_snapshot_complete=false,x=>x.live.motion.get(1).generation++,x=>x.live.motion.delete(1)];
 for(const edit of edits){const x=setup();edit(x);x.choose('pet0');assert.equal(x.ui.select(),false);assert.equal(x.ui.selected(),null)}
 const x=setup();x.choose('1:0');assert.equal(x.ui.select(),false);x.choose('pet3');assert.equal(x.ui.select(),false);
});
test('static motion, eight cells, no pending/ordinary attack and shared gate enforced',()=>{
 const edits=[x=>x.live.ready=false,x=>x.live.motion.get(0).generation=1,x=>x.live.motion.get(0).motion_revision=-1,x=>x.live.motion.get(0).position_valid=false,x=>x.live.motion.get(0).position_requires_resync=true,x=>x.live.motion.get(0).target=[101,100],x=>x.live.pending.add(1),x=>x.ui.world.combat={target:'4:1'},x=>delete x.view.ownerCleanseGate,x=>x.shared=false,x=>x.shared=undefined,x=>x.shared='冷却'];
 for(const edit of edits){const x=setup();edit(x);assert.equal(x.ui.select(),false)}
 const x=setup();x.choose('pet0');Object.assign(x.live.motion.get(1),{cell:[109,100],target:[109,100]});assert.equal(x.ui.select(),false);Object.assign(x.live.motion.get(1),{cell:[108,108],target:[108,108]});assert.equal(x.ui.select(),true);x.view.ownerCleanseGate=()=>{throw Error('busy must not recurse')};assert.equal(x.ui.busy,true);assert.ok(x.ui.getProfile());
});
test('production owner motion omits revision; current pets still require it',()=>{const x=setup();delete x.live.motion.get(0).motion_revision;assert.equal(x.ui.select(),true);x.ui.cancel();x.choose('pet0');assert.equal(x.ui.select(),true);x.ui.cancel();delete x.live.motion.get(1).motion_revision;assert.equal(x.ui.select(),false)});
test('all preview preimage/context changes cancel before send; pet replacement never falls back to self',async()=>{
 const edits=[x=>x.ui.world.player.stats[11]--,x=>x.ui.world.skills[0].level=2,x=>x.ui.world.player.entity_id++,x=>x.ui.world.map='058',x=>x.live.epoch++,x=>x.live.generation++,x=>x.ui.world.skill_effects.effects.pop(),x=>x.live.motion.get(0).motion_revision++,x=>x.live.motion.get(0).target=[101,100],x=>x.shared='占用'];
 for(const edit of edits){const x=setup();x.ui.select();edit(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null)}
 const x=setup();x.choose('pet1');x.ui.select();x.ui.world.pets['0:1'].generation++;await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.ui.selectedKey,'pet1');assert.equal(x.calls.length,0);
});
test('malformed receipts, wrong identity/epoch/level and missing MP or success cannot acknowledge',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];
 const edits=[o=>o.kind='self_effect',o=>o.status=['confirmed'],o=>o.request_id='other',o=>o.epoch++,o=>o.level=2,o=>o.skill=17,o=>o.target.id++,o=>o.target.kind=0,o=>o.target.generation=1,o=>o.target.resource=1,o=>o.target.uid=1,o=>o.expected.mp--,o=>o.expected.cost--,o=>o.expected.effects.push({skill:24,effect:9}),o=>o.expected.effects.push({skill:0,effect:8}),o=>o.expected.extra=1,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.raw_result=14,o=>delete o.raw_result,o=>o.cast_confirmed=false,o=>o.effect_end_causality_proven=true,o=>o.expected_effects_all_ended_observed=true,o=>o.expected_effects_ended_observed=[{skill:23,effect:8}],o=>o.ended_effects_observed=[{skill:25,effect:10},{skill:25,effect:10}],o=>o.extra=1,o=>o.prior_session=true,o=>o.started_ms=Infinity];
 for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null)}x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('confirmed receipt permits monotonic exact end sets, but rejects rollback or fixed-evidence mutation',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],expected=[{skill:23,effect:8},{skill:31,effect:15}];x.event(receipt(r.body,'confirmed'));const first=receipt(r.body,'confirmed',expected,[{skill:23,effect:8}]);x.event(first);assert.equal(x.ui.operation.ended_effects_observed.length,1);assert.match(x.node('status').textContent,/精确前像毒槽结束：23:8/);
 const edits=[o=>o.status='pending',o=>o.expected.mp--,o=>o.expected.effects=[{skill:1,effect:15}],o=>o.effects_complete=false,o=>o.started_ms++,o=>delete o.started_ms,o=>o.target.id++,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.raw_result=14,o=>o.ended_effects_observed=[],o=>o.expected_effects_ended_observed=[]];
 for(const edit of edits){const op=copy(first);edit(op);x.event(op);assert.deepEqual(copy(x.ui.operation),first)}
 const both=receipt(r.body,'confirmed',expected,[{skill:31,effect:15},{skill:23,effect:8},{skill:25,effect:10}]);x.event(both);x.event(both);assert.equal(x.ui.operation.ended_effects_observed.length,3);assert.match(x.node('status').textContent,/自然到期仍可能/);r.resolve({status:'unconfirmed'});await p;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.refreshes,0);
});
test('end8 of different stored skill and end10 never match poison preimage',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed',undefined,[{skill:25,effect:8},{skill:25,effect:10}]));r.resolve({});await p;assert.equal(x.ui.operation.expected_effects_ended_observed.length,0);assert.match(x.node('status').textContent,/尚无精确前像毒槽结束证据/);
});
test('pet receipts never complete table; confirmed later45 survives motion but cannot bind replacement',async()=>{
 const x=setup();x.choose('pet0');x.ui.select();const p=x.ui.confirm(),r=x.calls[0],bad=receipt(r.body,'confirmed');bad.effects_complete=true;x.event(bad);assert.equal(x.ui.operation,null);x.event(receipt(r.body,'confirmed'));x.live.motion.get(1).target=[120,120];x.event(receipt(r.body,'confirmed',[],[{skill:23,effect:8}]));assert.equal(x.ui.operation.ended_effects_observed.length,1);assert.match(x.node('status').textContent,/不能确认全部毒槽已清空/);x.ui.world.pets['0:0'].generation++;x.event(receipt(r.body,'confirmed',[],[{skill:23,effect:8},{skill:31,effect:15}]));assert.equal(x.ui.operation.ended_effects_observed.length,1);assert.match(x.node('status').textContent,/历史收据/);r.resolve({});await p;
});
test('partial evidence refreshes once; pending evidence and end sets cannot roll backward',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],partial={...receipt(r.body),mp_observed:true};x.event(partial);assert.equal(x.refreshes,1);x.event(receipt(r.body));assert.equal(x.ui.operation.mp_observed,true);x.ui.world.player.stats[11]=80;x.ui.event({type:'player_stats',epoch:3,id:30});assert.equal(x.ui.operation.status,'pending');r.resolve({});await p;assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
});
test('HTTP is not ACK; response or loss refreshes once without retry or refund',async()=>{
 for(const good of [true,false]){const x=setup(),before=copy(x.ui.world);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(good)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('lost'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.confirm();assert.equal(x.calls.length,1);assert.deepEqual(copy(x.ui.world),before)}
});
test('gateway pre-submit rejection releases and retires; late rejection cannot undo receipt',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('private'),{serverRejected:true}));await p;x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.doesNotMatch(x.node('status').textContent,/private/);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.operation.status,'pending');assert.equal(y.ui.busy,true);
});
test('unknown 0/9/14 stays unresolved; safe 2..8 rejection releases; terminal receipts latch',async()=>{
 for(const status of ['confirmed','rejected','unconfirmed','conflict'])for(const code of status==='unconfirmed'?[0,9,14,255]:[status==='confirmed'?1:4]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];const op={...receipt(r.body,status),raw_result:code};x.event(op);x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,!['confirmed','rejected'].includes(status));assert.equal(x.calls.length,1)}
 for(const code of [2,3,4,5,6,7,8]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event({...receipt(r.body,'rejected'),raw_result:code});r.resolve({});await p;assert.equal(x.ui.busy,false)}
});
test('stale event ID/stream/epoch ignored; context change retires delayed HTTP and old receipt',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');for(const patch of [{id:5},{epoch:2},{stream:0}])x.event(op,patch);x.event(op,{},0);assert.equal(x.ui.operation,null);
 const s=state();s.world.map='058';s.last_event_id=30;x.ui.sync(s);x.event(op,{id:31});r.reject(Error('late'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,false);assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
});
test('new request retires old confirmed end appends and late HTTP; previous epoch is display-only',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'confirmed'));x.ui.select();const q=x.ui.confirm(),b=x.calls[1];x.event(receipt(r.body,'confirmed',undefined,[{skill:23,effect:8}]));r.reject(Error('late'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.flight.request_id,b.body.request_id);x.event(receipt(b.body,'confirmed'));b.resolve({});await q;
 const s=state();s.epoch=4;s.world.skill_effects.epoch=4;s.world.skill_operation={...receipt(b.body,'confirmed'),prior_session:true};x.live.epoch=4;x.ui.sync(s);assert.equal(x.ui.operation,null);assert.ok(x.ui.previousOperation);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/不确认当前施放/);assert.equal(x.calls.length,2);
});
test('duplicate confirmed and monotonic45 append preserve a newer unsent preview',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],op=receipt(r.body,'confirmed');x.event(op);r.resolve({});await p;x.ui.select();const preview=x.ui.preview;x.event(op);assert.equal(x.ui.preview,preview);x.event(receipt(r.body,'confirmed',undefined,[{skill:23,effect:8}]));assert.equal(x.ui.preview,preview);assert.equal(x.ui.operation.ended_effects_observed.length,1);assert.equal(x.calls.length,1);x.ui.cancel();
});
test('new-epoch snapshot accepts its own lower event watermark, and old pet generations never restore',()=>{
 const x=setup(),s=state();x.ui.event({type:'player_stats',epoch:3,id:100});s.epoch=4;s.last_event_id=2;s.world.skill_effects.epoch=4;x.live.epoch=4;x.ui.sync(s);assert.equal(x.ui.eventId,2);assert.equal(x.ui.bound(),true);const body={epoch:4,request_id:'stale-pet',expected:{level:3,mp:140},target:{kind:0,id:22,generation:6,resource:208}};x.event(receipt(body,'confirmed'),{id:101});assert.equal(x.ui.operation,null);
});
test('public accumulated ends may exceed one packet; all entries remain exact unique byte pairs',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0],ended=Array.from({length:256},(_,skill)=>({skill,effect:10}));x.event(receipt(r.body,'confirmed',undefined,ended));assert.equal(x.ui.operation.ended_effects_observed.length,256);const bad=receipt(r.body,'confirmed',undefined,[...ended,{skill:256,effect:10}]);x.event(bad);assert.equal(x.ui.operation.ended_effects_observed.length,256);r.resolve({});await p;
});
test('skills_state capability is strict and old snapshot cannot restore preview',()=>{
 const x=setup();x.ui.select();x.ui.event({type:'skills_state',epoch:3,id:10,owner_cleanse_capability:{...profile(3),extra:1}});assert.equal(x.ui.getProfile(),null);assert.equal(x.ui.preview,null);x.ui.sync(state());assert.equal(x.ui.capability,null);x.ui.clear();assert.equal(x.ui.bound(),false);assert.equal(x.ui.busy,false);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('PASS '+name)}console.log(tests.length+' owner cleanse UI synthetic tests passed')})().catch(e=>{console.error(e);process.exitCode=1});
