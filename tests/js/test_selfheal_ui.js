'use strict';
// Offline regression: real UI/event methods, isolated DOM and transport doubles.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const clone=value=>JSON.parse(JSON.stringify(value));
class Node {
 constructor(tag='div'){Object.assign(this,{tagName:tag,children:[],dataset:{},style:{},classList:{toggle(){}},hidden:true,textContent:'',disabled:false})}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(key,value){this[key]=value}
 click(){if(!this.disabled)return this.onclick?.()}
 set innerHTML(_){throw Error('Skill text must remain literal')}
}
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}}
function setup(){
 const nodes=new Map(),handlers={},sent=[],document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)},createElement(tag){return new Node(tag)},addEventListener(type,fn){handlers[type]=fn}};
 const context={window:{},document,crypto,clearTimeout(){},Image:class{},Option:class extends Node{constructor(text,value){super('option');this.textContent=text;this.value=value}},GAMEPLAY_ASSETS:{},GAME_CATALOG:{monsters:{},items:{}},performance:{now:()=>0},fetch(){throw Error('Real HTTP is forbidden in this test')},EventSource:class{constructor(){throw Error('Real SSE is forbidden in this test')}}};
 vm.createContext(context);
 for(const name of ['skill-ui','gameplay-ui','live-connection'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+name+'.js','utf8'),context,{filename:name+'.js'});
 let ui,id=0;
 const live=new context.window.LiveConnection(()=>{},()=>{},()=>{},event=>ui.event(event));
 Object.assign(live,{ready:true,epoch:7,generation:3,refreshCalls:0,refresh(){this.refreshCalls++}});
 live.post=async(path,body)=>{sent.push({path,body:clone(body)});return {...clone(ui.world.skill_operation),status:'pending'}};
 ui=new context.window.GameplayUI({live},{});
 const stats=Array(14).fill(0);Object.assign(stats,{10:400,11:915,12:400,13:915});
 const world={player:{entity_id:22,hp:400,max_hp:400,status:0,stats},skills:[{skill:6,level:5,allocated_sp:70}],skill_points:90,skills_snapshot_complete:true,skill_operation:null,pets:{},pets_snapshot_complete:true,entities:{},drops:{},inventory:{pocket:{},equipment:{}},pickup_pending:{},combat:{}};
 ui.sync(world);
 const $=id=>document.getElementById(id),event=(patch,stream=live.generation,valid)=>live.event({id:++id,epoch:live.epoch,...patch},stream,valid);
 // Observe the original async method invoked by the production button callback.
 const selfHeal=ui.selfHeal;let lastCast;
 ui.selfHeal=function(){return lastCast=selfHeal.call(this)};
 return {ui,world,live,sent,$,event,handlers,cast(){ $('skill-self-select').click();$('skill-self-cast').click();return lastCast},hold(){const d=deferred();live.post=(path,body)=>{sent.push({path,body:clone(body)});return d.promise};return d}};
}
const tests=[];function test(name,fn){tests.push({name,fn})}
function op(s,status,extra={}){return {...clone(s.world.skill_operation),status,...extra}}
const terminalMessages={confirmed:/已确认治愈术/,rejected:/拒绝施放/,unconfirmed:/未完整确认/,conflict:/结果矛盾/};

test('selection, cancellation, I and focused inputs send nothing',async()=>{
 const s=setup(),{$,handlers}=s;
 const key=patch=>{let prevented=false;handlers.keydown({key:'i',target:{closest(){return null}},preventDefault(){prevented=true},...patch});return prevented};
 assert.equal(key({}),true);assert.equal($('skills-panel').hidden,false);
 for(const patch of [{repeat:true},{ctrlKey:true},{metaKey:true},{altKey:true},{isComposing:true},{key:'x'},...['input','textarea','select','editable'].map(tag=>({target:{closest(selector){assert.match(selector,/input,textarea,select/);return {tag}}}}))])assert.equal(key(patch),false);
 $('skills-toggle').click();assert.equal($('skills-panel').hidden,true);
 $('skill-self-cast').click();assert.equal(s.sent.length,0);
 $('skill-self-select').click();assert.equal($('skill-self-cast').disabled,false);assert.match($('skill-self-note').textContent,/满HP仍消耗70 MP/);
 $('skill-self-cancel').click();assert.equal($('skill-self-cast').disabled,true);assert.match($('skill-self-note').textContent,/未发送/);
 assert.equal(s.sent.length,0);assert.equal(s.live.refreshCalls,0);
});
test('one explicit cast: fixed body, UUID, pending lock and no optimistic vitals',async()=>{
 const s=setup(),d=s.hold(),before=clone(s.world.player),pending=s.cast();
 assert.equal(s.sent.length,1);const {path,body}=s.sent[0];
 assert.equal(path,'/api/skill/self-heal');assert.deepEqual(Object.keys(body).sort(),['epoch','expected','request_id']);
 assert.deepEqual(body.expected,{skill:6,level:5});assert.equal(body.epoch,7);assert.match(body.request_id,/^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i);
 assert.equal(s.ui.busy,true);assert.equal(s.world.skill_operation.status,'pending');assert.equal(s.$('skill-self-select').disabled,true);assert.equal(s.$('skill-self-cast').disabled,true);
 await s.ui.selfHeal();s.$('skill-self-cast').click();s.$('skill-self-cancel').click();assert.equal(s.sent.length,1);
 assert.deepEqual(clone(s.world.player),before);d.resolve(op(s,'pending'));await pending;assert.equal(s.ui.busy,false);
 assert.equal(s.$('skill-self-select').disabled,true,'server pending outlives local busy');assert.equal(s.world.skill_operation.status,'pending');
 await s.ui.selfHeal();assert.equal(s.sent.length,1,'direct method cannot bypass the pending lock');
 for(const id of ['battle-attack','battle-stop','drop-pickup','inventory-use-hp','inventory-move'])assert.equal(s.$(id).disabled,true,id+' locks while skill is pending');
});
test('a fresh explicit selection after terminal state gets a fresh UUID',async()=>{
 const s=setup();await s.cast();await s.event({type:'skill_operation',operation:op(s,'confirmed')});
 s.$('skill-self-cast').click();assert.equal(s.sent.length,1,'old selection is consumed');
 await s.cast();assert.equal(s.sent.length,2);assert.notEqual(s.sent[0].body.request_id,s.sent[1].body.request_id);
});
for(const [name,mutate] of Object.entries({
 'not ready':s=>s.live.ready=false,'no snapshot':s=>s.world.skills_snapshot_complete=false,
 'no skill':s=>s.world.skills=[],'wrong level':s=>s.world.skills[0].level=4,
 'MP 69':s=>s.world.player.stats[11]=69,'unknown MP':s=>s.world.player.stats[11]=undefined,
 'HP zero':s=>s.world.player.stats[10]=0,'unknown HP':s=>s.world.player.stats[10]=undefined,
 'dead status':s=>s.world.player.status=1,'HP above maximum':s=>s.world.player.stats[10]=401,
 'HP mirror mismatch':s=>s.world.player.hp=399,'max HP mirror mismatch':s=>s.world.player.max_hp=399,
 'MP above maximum':s=>s.world.player.stats[11]=916,'unknown max MP':s=>s.world.player.stats[13]=undefined,
 'fractional MP':s=>s.world.player.stats[11]=70.5,'string MP':s=>s.world.player.stats[11]='915',
 'MP outside u16':s=>{s.world.player.stats[11]=65536;s.world.player.stats[13]=65536},
 'short stats':s=>s.world.player.stats.pop(),'extra stats':s=>s.world.player.stats.push(0),
 'missing stats':s=>s.world.player.stats=null,'busy':s=>s.ui.busy=true,
 'pending operation':s=>s.world.skill_operation={request_id:'pending',status:'pending'}
}))test('disabled cast gate: '+name,async()=>{
 const s=setup();mutate(s);s.ui.paint();assert.equal(s.$('skill-self-select').disabled,true);assert.equal(s.$('skill-self-cast').disabled,true);
 s.$('skill-self-select').click();s.$('skill-self-cast').click();assert.equal(s.sent.length,0);
 await s.ui.selfHeal();assert.equal(s.sent.length,0,'direct method must use the same gate');
});
test('exactly 70 MP and full HP allow explicit cast with consumption warning',async()=>{
 const s=setup();s.world.player.stats[11]=70;s.ui.paint();assert.equal(s.$('skill-self-select').disabled,false);
 assert.match(s.$('skill-self-note').textContent,/满HP施放仍会消耗MP/);await s.cast();assert.equal(s.sent.length,1);assert.equal(s.world.player.hp,400);assert.equal(s.world.player.stats[11],70);
});
for(const status of Object.keys(terminalMessages))test('authoritative '+status+' survives late pending and HTTP errors',async()=>{
 for(const late of ['pending','network-error','server-rejected']){
  const s=setup(),d=s.hold(),pending=s.cast(),terminal=op(s,status);
  await s.event({type:'skill_operation',operation:terminal});const message=s.$('skill-operation-status').textContent;assert.match(message,terminalMessages[status]);
  if(late==='pending')d.resolve(op(s,'pending'));else d.reject(Object.assign(Error('late failure'),{serverRejected:late==='server-rejected'}));
  await pending;assert.deepEqual(clone(s.world.skill_operation),terminal);assert.equal(s.$('skill-operation-status').textContent,message);assert.equal(s.live.refreshCalls,0);assert.equal(s.ui.busy,false);
  await s.event({type:'skill_operation',operation:{...terminal,status:'pending'}});assert.equal(s.world.skill_operation.status,status,'late SSE pending cannot regress terminal');
 }
});
for(const [raw_result,reason] of [[2,/MP不足/],[4,/共享冷却未结束/],[6,/当前状态不能施放/]])test('rejected result '+raw_result+' has a reason without untrusted value',async()=>{
 const s=setup();await s.cast();const before=clone(s.world.player);await s.event({type:'skill_operation',operation:op(s,'rejected',{raw_result,value:54321})});
 assert.match(s.$('skill-operation-status').textContent,reason);assert.ok(!s.$('skill-operation-status').textContent.includes('54321'));assert.deepEqual(clone(s.world.player),before);assert.equal(s.sent.length,1);
});
test('HP/MP events are authoritative and do not manufacture cast confirmation',async()=>{
 const s=setup();await s.cast();await s.event({type:'vitals',actor_kind:3,index:10,value:400});await s.event({type:'vitals',actor_kind:3,index:11,value:845});
 assert.equal(s.world.player.hp,400);assert.equal(s.world.player.stats[11],845);assert.equal(s.$('skills-mp').textContent,'角色 MP 845');assert.equal(s.world.skill_operation.status,'pending');
 await s.event({type:'skill_operation',operation:op(s,'confirmed')});assert.equal(s.world.skill_operation.status,'confirmed');assert.equal(s.sent.length,1);
});
test('operation events require current epoch, stream, revision and ready state',async()=>{
 const s=setup();await s.cast();const before=clone(s.world.skill_operation);
 for(const epoch of [6,8,undefined])await s.event({epoch,type:'skill_operation',operation:op(s,'confirmed')});
 await s.event({type:'skill_operation',operation:op(s,'confirmed')},s.live.generation-1);
 await s.event({type:'skill_operation',operation:op(s,'confirmed')},s.live.generation,()=>false);
 s.live.ready=false;await s.event({type:'skill_operation',operation:op(s,'confirmed')});s.live.ready=true;
 assert.deepEqual(clone(s.world.skill_operation),before);s.ui.event({epoch:6,type:'skill_operation',operation:op(s,'confirmed')});assert.deepEqual(clone(s.world.skill_operation),before);
 await s.event({type:'skill_operation',operation:op(s,'confirmed')});assert.equal(s.world.skill_operation.status,'confirmed');
});
for(const change of ['epoch','world','stream'])test('old '+change+' HTTP completion cannot affect new state or busy lock',async()=>{
 for(const late of ['pending','network-error','server-rejected']){
  const s=setup(),d=s.hold(),pending=s.cast(),old=op(s,'pending');
  if(change==='epoch')s.live.epoch++;
  if(change==='world')s.ui.sync({...s.world,skill_operation:null});
  if(change==='stream')s.live.generation++;
  s.ui.busy=true;s.ui.skillPanel.note('新状态');const current=s.ui.world,operation=clone(current.skill_operation);
  if(late==='pending')d.resolve(old);else d.reject(Object.assign(Error('old failure'),{serverRejected:late==='server-rejected'}));
  await pending;assert.equal(s.ui.world,current);assert.deepEqual(clone(current.skill_operation),operation);assert.equal(s.ui.busy,true);assert.equal(s.$('skill-self-note').textContent,'新状态');assert.equal(s.live.refreshCalls,0);
 }
});
test('network ambiguity refreshes once without retransmit or vitals rollback',async()=>{
 const s=setup(),d=s.hold(),pending=s.cast();await s.event({type:'vitals',actor_kind:3,index:11,value:845});d.reject(Error('lost HTTP response'));await pending;
 assert.equal(s.world.skill_operation.status,'unconfirmed');assert.match(s.$('skill-operation-status').textContent,/不会自动重发/);assert.match(s.$('skill-self-note').textContent,/不会重发/);
 assert.equal(s.live.refreshCalls,1);assert.equal(s.sent.length,1);assert.equal(s.world.player.stats[11],845);
});
test('real refresh changes stream and clears UI without login or retransmission',async()=>{
 const s=setup(),opened=[],d=s.hold();let closed=0;
 s.live.source={close(){closed++}};s.live.openEvents=generation=>opened.push(generation);
 delete s.live.refresh;const pending=s.cast();d.reject(Error('response lost'));await pending;
 assert.equal(s.world.skill_operation.status,'unconfirmed');assert.equal(s.ui.world,null);assert.equal(s.live.ready,false);assert.equal(s.live.generation,4);assert.equal(closed,1);assert.deepEqual(opened,[4]);
 assert.equal(s.sent.length,1);assert.equal(s.sent[0].path,'/api/skill/self-heal');assert.equal(s.$('skill-self-cast').disabled,true);
});
for(const prior of [null,{kind:'self_heal',request_id:'previous',status:'confirmed'}])test('explicit gateway refusal restores '+(prior?'previous result':'empty state')+' and explains',async()=>{
 const s=setup();s.world.skill_operation=prior;const d=s.hold(),pending=s.cast();d.reject(Object.assign(Error('技能快照已经变化，请重新选择'),{serverRejected:true}));await pending;
 assert.equal(s.world.skill_operation,prior);assert.match(s.$('skill-self-note').textContent,/技能快照已经变化/);assert.equal(s.live.refreshCalls,0);assert.equal(s.sent.length,1);assert.equal(s.ui.busy,false);
 assert.equal(s.$('skill-self-select').disabled,false);assert.equal(s.$('skill-self-cast').disabled,true);
});
test('world replacement and reconnect clear local selection',async()=>{
 const s=setup();s.$('skill-self-select').click();s.ui.sync({...s.world,skill_operation:null});assert.equal(s.$('skill-self-cast').disabled,true);
 s.$('skill-self-select').click();await s.event({type:'phase',phase:'reconnecting'});assert.equal(s.ui.world,null);assert.equal(s.$('skill-self-select').disabled,true);assert.equal(s.$('skill-self-cast').disabled,true);assert.equal(s.sent.length,0);
});
test('HTML exposes selection/cast/cancel and full-HP warning',()=>{
 const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8');
 for(const id of ['skill-self-select','skill-self-cast','skill-self-cancel','skill-self-note','skill-operation-status'])assert.ok(html.includes('id="'+id+'"'));
 assert.match(html,/选择治愈自己（70 MP）/);assert.match(html,/满HP施放仍会消耗MP/);
});
(async()=>{let failed=0;for(const {name,fn} of tests){try{await fn()}catch(error){failed++;console.error('FAIL '+name);console.error(error)}}if(failed){process.exitCode=1;console.error(`Self-heal UI: ${tests.length-failed}/${tests.length} groups passed`)}else console.log(`Self-heal UI: ${tests.length} offline groups passed (DOM/real methods, no network or game commands)`);})().catch(error=>{console.error(error);process.exitCode=1});
