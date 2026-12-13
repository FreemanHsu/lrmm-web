'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
// Exercise the real panel, quickbar and native drag integration with fixed profile fixtures.
class Node {
 constructor(tag,doc){this.tagName=tag.toUpperCase();this.ownerDocument=doc;this.children=[];this.events=new Map();this.attrs={};this.value='';this.textContent='';this.disabled=false;this.parentNode=null}
 setAttribute(k,v){this.attrs[k]=v}
 appendChild(n){this.children.push(n);n.parentNode=this;return n}
 insertBefore(n,b){this.children.splice(this.children.indexOf(b),0,n);n.parentNode=this;return n}
 closest(selector){return selector==='#'+this.id?this:this.parentNode?.closest(selector)||null}
 replaceChildren(...rows){this.children=rows}
 addEventListener(type,fn){if(!this.events.has(type))this.events.set(type,new Set());this.events.get(type).add(fn)}
 removeEventListener(type,fn){this.events.get(type)?.delete(fn)}
 fire(type,opts={}){const e={target:this,preventDefault(){this.defaultPrevented=true},...opts};for(const fn of this.events.get(type)||[])fn(e);return e}
}
class Document extends Node {constructor(){super('#document');this.ownerDocument=this;this.nodes=new Map()}createElement(tag){return new Node(tag,this)}getElementById(id){if(!this.nodes.has(id))this.nodes.set(id,this.createElement('div'));return this.nodes.get(id)}querySelectorAll(){return []}}
const stats=(mp=60)=>[1,2,3,4,5,6,7,8,9,10,40,mp,120,200];
const caster=slot=>({slot,generation:slot+7,resource:[327,341,208][slot],level:slot===2?16:38});
const profile=c=>{const skill={327:15,341:21,208:20,2035:15,2034:21,543:19}[c.resource],level=c.level===200?7:skill===20?2:3;return {profile_id:`own-pet${skill}-level${level}-v1`,skill,level,resource:c.resource,pet_generation:c.generation,pet_level:c.level,mp_cost:level===7?50:skill===20?10:16,max_distance:8,cooldown_ms:level===7&&skill===15?5500:5000,target:'monster'}};
const petBinding=slot=>({kind:'pet-skill',id:profile(caster(slot)).skill,caster:slot});
function fixture(saved=new Map(),active=false){
 const currentCaster=slot=>active==='fireball'&&slot===0?{...caster(slot),resource:543,level:200}:active&&slot<2?{...caster(slot),resource:slot===0?2035:2034,level:200}:caster(slot);
 const document=new Document(),posts=[],opens=[];
 const w={map:'057',entry_generation:7,player:{entity_id:22,entry_generation:7,name:'TEST',type:0,hp:40,max_hp:120,status:0,stats:stats(0)},pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[{skill:1,level:2}],skill_cooldown_until:99999999,pets:Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{...currentCaster(slot),storage:0,variant:0,stats_current:true,name:'宠物'+slot,hp:40,max_hp:120,status:0,stats:stats()}])),entities:{'4:9':{key:'4:9',kind:4,id:9,entry_generation:4,resource:33,hp:100,max_hp:100,status:0,cell:[108,100]}}};
 const cap={casters:[0,1,2].map(slot=>({caster:currentCaster(slot),profile:profile(currentCaster(slot)),cooldown_until:0}))};
 const live={ready:true,epoch:3,generation:1,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,position_valid:true,cell:[100+slot,100],target:[100+slot,100]}])),bridgeNow:()=>100.5,post(...args){posts.push(args);throw Error('No POST allowed')}};
 let chosen={kind:4,id:9,generation:4,resource:33},shared='';
 const view={liveWorld:w,live,getTarget:()=>chosen,petTargetGate:()=>shared,selfEvasionGate:()=>shared};
 const panel={selected:false,open(v){opens.push(v)}},self={busy:false,available:()=>w.skills.filter(p=>p.skill===1),paint(){},gate:()=>'',select(){this.busy=true;return true}};
 const window={localStorage:{getItem:k=>saved.get(k)??null,setItem:(k,v)=>saved.set(k,v)},gameplay:{world:w,skillPanel:panel},selfEvasionUI:self};
 let serial=0;const context=vm.createContext({window,document,crypto:{randomUUID:()=>`pet-test-${++serial}`},location:{origin:'http://127.0.0.1:18800'},TextEncoder,fetch(){throw Error('No network allowed')}});
 for(const file of ['quickbar-ui','pet-target-ui','quickbar-integration'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),context);
 const section=document.createElement('section');for(const id of ['caster','select','confirm','cancel','preview','status'])section.appendChild(document.getElementById('pet-target-'+id));
 const pet=new window.PetTargetUI(view);window.petTargetUI=pet;
 pet.sync({epoch:3,ready:true,last_event_id:5,pet_target_capabilities:cap,world:w});
 const adapter=new window.QuickbarIntegration(view,document.createElement('section')),ui=adapter.ui;
 const bind=(index,slot)=>{ui.sourceSelect.value=`pet-skill:${profile(currentCaster(slot)).skill}:${slot}`;ui.sourceSelect.fire('change');ui.targetSelect.value=String(index);ui.targetSelect.fire('change');ui.bindButton.fire('click');assert.deepEqual(copy(ui.bindings[index]),{kind:'pet-skill',id:profile(currentCaster(slot)).skill,caster:slot})};
 return {document,w,cap,live,view,window,pet,adapter,ui,saved,posts,opens,panel,self,bind,key:key=>document.fire('keydown',{key,target:{tagName:'BODY'}}),set chosen(v){chosen=v},set shared(v){shared=v}};
}

const tests=[],test=(name,fn)=>tests.push([name,fn]);
const transfer=()=>({values:new Map(),types:[],setData(type,value){this.values.set(type,value);this.types=[...this.values.keys()]},getData(type){return this.values.get(type)||''}});
const start=f=>{const dataTransfer=transfer(),event=f.document.fire('dragstart',{target:f.pet.dragSource,dataTransfer});return {event,dataTransfer,raw:dataTransfer.getData('application/x-lrmm-quickslot')}};
const node=(f,id)=>f.document.getElementById('pet-target-'+id);
const observation=(f,ended=false)=>({epoch:3,target:{key:'4:9',resource:33,entry_generation:4},complete:false,active_skills:ended?[]:[15],ended_skills:ended?[15]:[],sequence:10});
const receipt=(body,status='pending')=>({kind:'pet_target',request_id:body.request_id,epoch:body.epoch,skill:body.expected.skill,level:body.expected.level,caster:copy(body.caster),target:copy(body.target),expected:{mp:60,cost:body.expected.mp_cost},status,mp_observed:status==='confirmed',result_observed:status==='confirmed',raw_result:status==='confirmed'?1:null,started_ms:100,cooldown_until:100+(body.expected.level===7&&body.expected.skill===15?5500:5000)});
function transport(f){
 const calls=[];let id=5,refreshes=0;
 f.live.post=(path,body)=>new Promise((resolve,reject)=>{const call={path,body:copy(body),resolve,reject};calls.push(call)});
 f.live.refresh=()=>{refreshes++;return Promise.resolve()};
 return {calls,event:op=>f.pet.event({type:'pet_target_operation',epoch:f.live.epoch,id:++id,operation:op}),get refreshes(){return refreshes}};
}
test('growth invalidates preview and drag, quickbar reads new rank and MP, stale receipts stay pending',async()=>{
 for(const [slot,before,after,rank,cost] of [[0,38,39,3,16],[1,38,39,3,16],[2,25,26,2,10],[2,29,30,3,16],
   [0,44,45,4,23],[1,44,45,4,23],[2,44,45,4,23],[1,58,59,4,23]]){
  const f=fixture(),skill=petBinding(slot).id;
  const grow=(value,level,mp_cost,id)=>{
   const c={...caster(slot),level:value},p={...profile(c),profile_id:`own-pet${skill}-level${level}-v1`,level,mp_cost};
   Object.assign(f.w.pets['0:'+slot],c);
   f.cap.casters[slot]={caster:c,profile:p,cooldown_until:0};
   f.pet.event({type:'pet_target_state',capabilities:f.cap,epoch:3,id});
  };
  f.bind(0,slot);f.pet.selectCaster(slot);
  grow(before,before<30?2:before<45?3:4,before<30?10:before<45?16:23,6);
  const drag=start(f);assert.ok(drag.raw);assert(f.pet.select());
  grow(after,rank,cost,7);
  assert.equal(f.pet.preview,null);assert.equal(await f.pet.confirm(),false);
  assert.equal(f.ui.drop(11,drag.raw),false);assert.equal(f.posts.length,0);
  f.key('F1');assert.equal(f.pet.preview.profile.level,rank);
  assert.match(node(f,'preview').textContent,new RegExp(`消耗此宠 ${cost} MP`));
  const t=transport(f),pending=f.pet.confirm(),call=t.calls[0];
  assert.deepEqual(call.body.expected,{skill,level:rank,mp_cost:cost});assert.equal(call.body.caster.level,after);
  const stale=receipt(call.body,'confirmed');stale.caster.level=before;
  f.pet.event({type:'pet_target_operation',epoch:3,id:8,operation:stale});assert.equal(f.pet.busy,true);
  f.pet.event({type:'pet_target_operation',epoch:3,id:9,operation:receipt(call.body,'confirmed')});
  call.resolve({});await pending;assert.equal(f.pet.operation.status,'confirmed');assert.equal(t.calls.length,1);
 }
});
test('grown capabilities reject unsupported ranks, stale prices, cooldowns and resources',()=>{
 for(const slot of [0,1,2]){
  const f=fixture(),row=f.cap.casters[slot],skill=row.profile.skill;
  row.caster.level=45;
  Object.assign(row.profile,{profile_id:`own-pet${skill}-level4-v1`,level:4,pet_level:45,mp_cost:23});
  let id=5;
  const sync=capabilities=>f.pet.event({type:'pet_target_state',epoch:3,id:++id,capabilities});
  const pet=f.w.pets['0:'+slot];Object.assign(pet,row.caster);
  sync(f.cap);f.pet.selectCaster(slot);
  pet.stats[11]=22;assert.equal(f.pet.select(),false);
  pet.stats[11]=23;assert(f.pet.select());f.pet.cancel();
  for(const edit of [r=>r.profile.mp_cost=16,r=>r.profile.level=3,r=>r.profile.cooldown_ms=5500,
    r=>r.caster.level=r.profile.pet_level=60,r=>r.caster.resource=r.profile.resource=269]){
   const cap=copy(f.cap);edit(cap.casters[slot]);Object.assign(pet,cap.casters[slot].caster);
   sync(cap);assert.equal(f.pet.select(),false);assert.equal(f.pet.available().length,0);
  }
  assert.equal(f.posts.length,0);
 }
});
test('both new profiles and legacy20 render exact labels, preview costs and cancel without writes',()=>{
 const f=fixture(),before=copy(f.w);
 for(const [slot,name,cost] of [[0,'昏迷术3级',16],[1,'大地之力3级',16],[2,'虚弱术2级',10]]){
  f.pet.selectCaster(slot);assert.equal(f.pet.select(),true);
  assert.match(node(f,'select').textContent,new RegExp(name));assert.match(node(f,'confirm').textContent,new RegExp(name));
  assert.match(node(f,'preview').textContent,new RegExp(`${cost} MP`));assert.match(f.pet.dragSource.textContent,new RegExp(name));
  assert.match(f.ui.sources.find(s=>s.kind==='pet-skill'&&s.caster===slot).label,new RegExp(name));
  if(slot<2)assert.doesNotMatch(node(f,'preview').textContent,/虚弱术|宠技 20|10 MP/);
  f.pet.cancel();assert.equal(f.pet.preview,null);
 }
 assert.deepEqual(copy(f.w),before);assert.equal(f.posts.length,0);
});
test('exact profile, variant, level and 16MP qualification rejects unsupported combinations',()=>{
 for(const slot of [0,1]){
  for(const change of [f=>f.w.pets['0:'+slot].variant=1,f=>f.w.pets['0:'+slot].variant=true,f=>f.w.pets['0:'+slot].level=37,f=>f.w.pets['0:'+slot].resource=329,f=>f.w.pets['0:'+slot].stats[11]=15]){
   const f=fixture();change(f);f.pet.selectCaster(slot);assert.equal(f.pet.select(),false);
  }
  const f=fixture();f.w.pets['0:'+slot].stats[11]=16;f.pet.selectCaster(slot);assert.equal(f.pet.select(),true);
  for(const key of Object.keys(profile(caster(slot)))){
   const g=fixture(),caps=copy(g.cap);caps.casters[slot].profile[key]=true;
   g.pet.sync({epoch:3,ready:true,last_event_id:6,pet_target_capabilities:caps,world:g.w});assert.equal(g.pet.available().length,0);
  }
 }
 const legacy=fixture();legacy.w.pets['0:2'].variant=1;legacy.pet.selectCaster(2);assert.equal(legacy.pet.select(),false);
});
test('new profiles submit one exact expected body; mismatched receipts cannot release pending',async()=>{
 for(const slot of [0,1]){
  const f=fixture(),t=transport(f),before=copy(f.w);f.pet.selectCaster(slot);f.pet.select();const pending=f.pet.confirm(),call=t.calls[0];
  assert.deepEqual(call.body.expected,{skill:slot===0?15:21,level:3,mp_cost:16});assert.equal(call.path,'/api/skill/pet-target');
  assert.deepEqual(call.body.caster,caster(slot));await f.pet.confirm();f.pet.cancel();assert.equal(t.calls.length,1);
  for(const edit of [o=>o.skill=20,o=>o.skill=slot===0?21:15,o=>o.level=2,o=>o.expected.cost=10,o=>o.expected.mp=15,o=>o.caster.resource=slot===0?341:327,o=>o.target.generation++,o=>o.epoch--]){
   const op=receipt(call.body,'confirmed');edit(op);t.event(op);assert.equal(f.pet.operation,null);assert.equal(f.pet.busy,true);
  }
  t.event(receipt(call.body,'confirmed'));call.resolve(receipt(call.body));await pending;
  assert.equal(f.pet.busy,false);assert.match(node(f,'status').textContent,new RegExp(slot===0?'昏迷术3级':'大地之力3级'));
  assert.deepEqual(copy(f.w),before);assert.equal(f.pet.select(),false,'per-pet cooldown retained');
 }
});
test('two-page dropdown, native drag, persistence and F keys retain each exact skill',()=>{
 const f=fixture();f.bind(0,0);f.bind(19,1);
 for(const [slot,index,key] of [[0,10,'F1'],[1,9,'F10']]){
  f.pet.selectCaster(slot);const d=start(f);assert.ok(d.raw);assert.deepEqual(JSON.parse(d.raw).binding,petBinding(slot));
  assert.equal(f.ui.drop(index,d.raw),true);assert.equal(f.pet.preview,null);f.key(key);assert.equal(f.pet.preview.profile.skill,petBinding(slot).id);
  assert.match(f.ui.note,new RegExp(slot===0?'昏迷术3级':'大地之力3级'));f.pet.cancel();
 }
 const reload=fixture(f.saved);assert.deepEqual(copy(reload.ui.bindings[10]),petBinding(0));assert.deepEqual(copy(reload.ui.bindings[9]),petBinding(1));
 assert.doesNotMatch([...f.saved.values()][0],/generation|epoch|profile|target/);assert.equal(f.posts.length,0);
});
test('same-slot different skill cannot execute or drag stale binding, even during panel open',()=>{
 const replace=f=>{const c={...caster(0),resource:341,generation:8};Object.assign(f.w.pets['0:0'],c);f.pet.capabilities.casters[0]={caster:c,profile:profile(c),cooldown_until:0};f.live.motion.get(1).generation=8};
 const f=fixture();f.bind(0,0);f.pet.selectCaster(0);const d=start(f);replace(f);
 assert.equal(f.ui.drop(10,d.raw),false);f.key('F1');assert.equal(f.pet.preview,null);assert.deepEqual(copy(f.ui.bindings[0]),petBinding(0));
 assert.equal(f.adapter.activate(petBinding(0)).ok,false);assert.equal(f.ui.dragPayload(petBinding(0)),null);assert.equal(f.posts.length,0);
 const g=fixture();g.bind(0,0);g.panel.open=()=>replace(g);g.key('F1');assert.equal(g.pet.preview,null);
});
test('15 observations are separate from owner4 and never acknowledge, stop or count down a target',async()=>{
 const f=fixture(),t=transport(f),m=f.w.entities['4:9'];f.pet.selectCaster(0);f.pet.select();const pending=f.pet.confirm(),call=t.calls[0];
 t.event(receipt(call.body));m.skill_observations={...observation(f),active_skills:[4]};f.pet.paint();assert.match(node(f,'status').textContent,/昏迷状态未知/);
 m.pet_skill_observations=observation(f);const before=copy(f.w);f.pet.paint();assert.match(node(f,'status').textContent,/服务器报告昏迷活动，其他状态未知/);
 f.live.bridgeNow=()=>999999;f.pet.paint();assert.match(node(f,'status').textContent,/服务器报告昏迷活动/);assert.deepEqual(copy(f.w),before);
 m.pet_skill_observations=observation(f,true);f.pet.paint();assert.match(node(f,'status').textContent,/服务器报告昏迷结束，其他状态未知/);
 assert.equal(f.pet.operation.status,'pending');assert.equal(f.pet.busy,true);assert.equal(f.pet.operation.mp_observed,false);
 t.event(receipt(call.body,'confirmed'));call.resolve({});await pending;assert.match(node(f,'status').textContent,/服务器报告昏迷结束/);
 assert.deepEqual(m.skill_observations,{...observation(f),active_skills:[4]});assert.equal(t.calls.length,1);
});
test('missing, foreign-generation, malformed or owner-only observations remain unknown',()=>{
 for(const edit of [o=>o.epoch--,o=>o.target.entry_generation++,o=>o.target.resource++,o=>o.target.key='4:8',o=>o.complete=true,o=>o.sequence=true,o=>o.active_skills=[4],o=>o.ended_skills=[15],o=>delete o.target,o=>o.extra=1]){
  const f=fixture(),o=observation(f);edit(o);f.w.entities['4:9'].pet_skill_observations=o;f.pet.paint();assert.match(node(f,'status').textContent,/昏迷状态未知/);assert.doesNotMatch(node(f,'status').textContent,/服务器报告昏迷活动|服务器报告昏迷结束/);
 }
 const f=fixture();f.w.entities['4:9'].pet_skill_observations=observation(f);f.pet.selectCaster(1);assert.doesNotMatch(node(f,'status').textContent,/服务器报告昏迷/);
});
test('new-profile old HTTP cannot overwrite terminal SSE or confirm after replacement epoch',async()=>{
 for(const slot of [0,1]){
  const f=fixture(),t=transport(f);f.pet.selectCaster(slot);f.pet.select();const pending=f.pet.confirm(),call=t.calls[0];
  t.event(receipt(call.body,'confirmed'));t.event(receipt(call.body));call.reject(Error('late'));await pending;assert.equal(f.pet.operation.status,'confirmed');assert.equal(t.refreshes,0);
  const g=fixture(),u=transport(g);g.pet.selectCaster(slot);g.pet.select();const q=g.pet.confirm(),a=u.calls[0];
  g.live.epoch=4;g.live.generation++;g.pet.sync({epoch:4,ready:true,last_event_id:20,pet_target_capabilities:g.cap,world:g.w});
  g.pet.event({type:'pet_target_operation',epoch:3,id:21,operation:receipt(a.body,'confirmed')},1);a.resolve(receipt(a.body,'confirmed'));await q;
  assert.equal(g.pet.operation,null);assert.equal(u.refreshes,0);assert.equal(u.calls.length,1);
 }
});
test('current active 7-level profiles render 50MP and exact cooldown and use normal quickbar',()=>{
 const f=fixture(new Map(),true),before=copy(f.w);
 for(const [slot,name,cd] of [[0,'昏迷术7级','5.5'],[1,'大地之力7级','5']]){
  f.pet.selectCaster(slot);assert.equal(f.pet.select(),true);
  assert.match(node(f,'select').textContent,new RegExp(name));
  assert.match(node(f,'preview').textContent,/50 MP/);
  assert.ok(node(f,'preview').textContent.includes(`等待 ${cd} 秒`));
  assert.ok(node(f,'status').textContent.includes(`等待 ${cd} 秒`));
  assert.doesNotMatch(node(f,'preview').textContent,/虚弱术|3 级|16 MP/);
  assert.match(f.ui.sources.find(s=>s.kind==='pet-skill'&&s.caster===slot).label,new RegExp(name));
  f.pet.cancel();const d=start(f);assert.ok(d.raw);assert.equal(f.ui.drop(slot,d.raw),true);
  f.key(slot===0?'F1':'F2');assert.equal(f.pet.preview.profile.level,7);f.pet.cancel();
 }
 assert.deepEqual(copy(f.w),before);assert.equal(f.posts.length,0);
});
test('current active exact state, current level, resource, cost and cooldown reject 3/7 mixing',()=>{
 for(const slot of [0,1]){
  for(const change of [f=>f.w.pets['0:'+slot].variant=1,f=>f.w.pets['0:'+slot].level=199,
   f=>f.w.pets['0:'+slot].level='200',f=>f.w.pets['0:'+slot].resource=2033,
   f=>f.w.pets['0:'+slot].stats[11]=49]){
   const f=fixture(new Map(),true);change(f);f.pet.selectCaster(slot);assert.equal(f.pet.select(),false);
  }
  for(const change of [p=>p.level=3,p=>p.mp_cost=16,p=>p.profile_id=`own-pet${p.skill}-level3-v1`,
   p=>p.cooldown_ms=slot===0?5000:5500]){
   const f=fixture(new Map(),true),cap=copy(f.cap);change(cap.casters[slot].profile);
   f.pet.sync({epoch:3,ready:true,last_event_id:6,pet_target_capabilities:cap,world:f.w});assert.equal(f.pet.available().length,0);
  }
  const f=fixture(new Map(),true);f.w.pets['0:'+slot].stats[11]=50;f.pet.selectCaster(slot);assert.equal(f.pet.select(),true);
 }
});
test('current active sends one exact 7-level intent, rejects mixed receipt and preserves authoritative timing',async()=>{
 for(const slot of [0,1]){
  const f=fixture(new Map(),true),t=transport(f),before=copy(f.w);f.pet.selectCaster(slot);f.pet.select();
  const pending=f.pet.confirm(),call=t.calls[0];assert.deepEqual(call.body.expected,{skill:slot===0?15:21,level:7,mp_cost:50});
  assert.equal(call.body.caster.resource,slot===0?2035:2034);assert.equal(call.body.caster.level,200);
  for(const edit of [o=>o.level=3,o=>o.expected.cost=16,o=>o.caster.level=38]){
   const op=receipt(call.body,'confirmed');edit(op);t.event(op);assert.equal(f.pet.operation,null);assert.equal(f.pet.busy,true);
  }
  await f.pet.confirm();assert.equal(t.calls.length,1);
  if(slot===0){f.w.entities['4:9'].pet_skill_observations=observation(f,true)}
  const final=receipt(call.body,'confirmed');t.event(final);call.reject(Error('late'));await pending;
  assert.equal(f.pet.operation.status,'confirmed');assert.equal(t.refreshes,0);
  f.live.bridgeNow=()=>final.cooldown_until-1;assert.equal(f.pet.select(),false);
  f.live.bridgeNow=()=>final.cooldown_until;assert.equal(f.pet.select(),true);f.pet.cancel();
  if(slot===0)assert.match(node(f,'status').textContent,/服务器报告昏迷结束/);
  delete f.w.entities['4:9'].pet_skill_observations;assert.deepEqual(copy(f.w),before);
 }
});
test('same skill changing from 3 to 7 invalidates old preview and uses current frozen profile',()=>{
 const f=fixture();f.bind(0,0);f.pet.selectCaster(0);f.pet.select();
 const c={...caster(0),resource:2035,level:200,generation:8};Object.assign(f.w.pets['0:0'],c);
 f.pet.capabilities.casters[0]={caster:c,profile:profile(c),cooldown_until:0};f.live.motion.get(1).generation=8;
 f.pet.paint();assert.equal(f.pet.preview,null);f.key('F1');assert.equal(f.pet.preview.profile.level,7);
 assert.equal(f.pet.preview.profile.mp_cost,50);f.pet.cancel();assert.equal(f.posts.length,0);
});
test('543 fireball19 normal selection and two-page dropdown/drag/keyboard preserve exact identity',()=>{
 const f=fixture(new Map(),'fireball'),before=copy(f.w),binding={kind:'pet-skill',id:19,caster:0};
 f.pet.selectCaster(0);assert.equal(f.pet.select(),true);
 for(const id of ['select','confirm'])assert.match(node(f,id).textContent,/火球术7级/);
 assert.match(node(f,'preview').textContent,/宠技 19.*7 级.*50 MP.*等待 5 秒/);
 assert.doesNotMatch(node(f,'preview').textContent,/虚弱术|遮蔽术|宠技 8/);
 f.pet.cancel();f.bind(0,0);f.bind(19,0);
 const d=start(f);assert.deepEqual(JSON.parse(d.raw).binding,binding);assert.equal(f.ui.drop(10,d.raw),true);
 f.key('F1');assert.equal(f.pet.preview.profile.skill,19);f.pet.cancel();
 f.ui.page=0;f.ui.paint();f.key('F1');assert.equal(f.pet.preview.caster.resource,543);f.pet.cancel();
 const reload=fixture(f.saved,'fireball');assert.deepEqual(copy(reload.ui.bindings[10]),binding);
 assert.deepEqual(copy(f.w),before);assert.equal(f.posts.length,0);
});
test('543 state/level/MP/profile and stale caster gates prevent preview or dispatch',async()=>{
 for(const change of [f=>f.w.pets['0:0'].variant=1,f=>f.w.pets['0:0'].level=199,
  f=>f.w.pets['0:0'].stats[11]=49,f=>f.w.pets['0:0'].resource=544,f=>f.shared='经济操作未决']){
  const f=fixture(new Map(),'fireball');change(f);f.pet.selectCaster(0);assert.equal(f.pet.select(),false);assert.equal(f.posts.length,0);
 }
 for(const edit of [p=>p.skill=18,p=>p.skill=8,p=>p.level=3,p=>p.mp_cost=16,p=>p.cooldown_ms=5500]){
  const f=fixture(new Map(),'fireball'),cap=copy(f.cap);edit(cap.casters[0].profile);
  f.pet.sync({epoch:3,ready:true,last_event_id:6,pet_target_capabilities:cap,world:f.w});assert.equal(f.pet.available().length,0);
 }
 for(const edit of [f=>f.w.pets['0:0'].generation++,f=>f.w.entities['4:9'].entry_generation++,f=>f.live.generation++]){
  const f=fixture(new Map(),'fireball'),t=transport(f);f.pet.selectCaster(0);assert.equal(f.pet.select(),true);edit(f);
  await f.pet.confirm();assert.equal(t.calls.length,0);
 }
});
test('543 one exact confirmation rejects mismatched receipts and preserves SSE against late HTTP',async()=>{
 const f=fixture(new Map(),'fireball'),t=transport(f),before=copy(f.w);f.pet.selectCaster(0);f.pet.select();
 const pending=f.pet.confirm(),call=t.calls[0];assert.equal(call.path,'/api/skill/pet-target');
 assert.deepEqual(call.body.expected,{skill:19,level:7,mp_cost:50});assert.equal(call.body.caster.resource,543);
 await f.pet.confirm();f.pet.cancel();assert.equal(t.calls.length,1);
 for(const edit of [o=>o.skill=18,o=>o.skill=8,o=>o.skill=20,o=>o.level=3,o=>o.expected.cost=16,
  o=>o.caster.generation++,o=>o.target.generation++,o=>o.mp_observed=false]){
  const op=receipt(call.body,'confirmed');edit(op);t.event(op);assert.equal(f.pet.operation,null);assert.equal(f.pet.busy,true);
 }
 const final=receipt(call.body,'confirmed');t.event(final);call.reject(Error('late'));await pending;
 assert.equal(f.pet.operation.status,'confirmed');assert.equal(t.refreshes,0);assert.deepEqual(copy(f.w),before);
 assert.match(node(f,'status').textContent,/火球术7级/);assert.doesNotMatch(node(f,'status').textContent,/昏迷状态|服务器报告昏迷/);
 f.live.bridgeNow=()=>final.cooldown_until-1;assert.equal(f.pet.select(),false);
 f.live.bridgeNow=()=>final.cooldown_until;assert.equal(f.pet.select(),true);f.pet.cancel();
});
test('543 unresolved results synchronize once, new epoch keeps history and never resends',async()=>{
 const f=fixture(new Map(),'fireball'),t=transport(f);f.pet.selectCaster(0);f.pet.select();const pending=f.pet.confirm(),call=t.calls[0];
 const op={...receipt(call.body),status:'unconfirmed'};t.event(op);t.event(op);await f.pet.confirm();
 assert.equal(t.refreshes,1);assert.equal(t.calls.length,1);
 f.live.epoch=4;f.live.generation++;
 f.pet.sync({epoch:4,ready:true,last_event_id:20,pet_target_capabilities:f.cap,world:f.w,pet_target_operation:{...op,prior_session:true}});
 f.pet.event({type:'pet_target_operation',epoch:3,id:21,operation:receipt(call.body,'confirmed')},1);
 call.resolve(receipt(call.body,'confirmed'));await pending;
 assert.equal(f.pet.operation,null);assert.equal(f.pet.previous.status,'unconfirmed');assert.equal(f.pet.busy,false);
 assert.equal(t.calls.length,1);assert.equal(t.refreshes,1);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} pet debuff UI groups passed; mock transport only`)})().catch(error=>{console.error(error);process.exitCode=1});
