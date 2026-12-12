'use strict';
// T1552: production PetUI + GameplayUI; synthetic DOM/authority/transport only.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const rows=JSON.parse(JSON.stringify(require('./pet_pocket_move_rows.json'))),clone=x=>JSON.parse(JSON.stringify(x));
// Explicit synthetic variant0 raw67 decoded by production PetView; not an actual pet.
rows['1:0']={"storage":1,"slot":0,"resource":543,"name":"Synthetic A","level":0,"budget":19,"stats":[42,42,42,42,42,42,42,42,42,42,0,50,100,80],"sex":2,"variant":0,"record91":5,"experience":"506097522914230528","base_experience":"1084818905618843912","next_experience":"1663540288323457296","hp":0,"max_hp":100,"synergy":1,"equipment_slots":0,"equipment_items":[123,456,789],"equipment_durations":[0,4294967295,42],"generation":1,"origin":{"record_hex":"01001f0253796e746865746963204100000000000000000000000000000200070000000000000102030405060708090a0b0c0d0e0f1011121314151617132a002a002a002a002a002a002a002a002a002a0000003200640050000405302a000000f1536501007b0000000000c801ffffffff15032a000000","raw_hash":"1a2d5c8265d2f43267ee954044a9c7467edb4e15868d31611347b2b8239b21af","storage":1,"slot":0},"record_hex":"01001f0253796e746865746963204100000000000000000000000000000200070000000000000102030405060708090a0b0c0d0e0f1011121314151617132a002a002a002a002a002a002a002a002a002a0000003200640050000405302a000000f1536501007b0000000000c801ffffffff15032a000000","raw_hash":"1a2d5c8265d2f43267ee954044a9c7467edb4e15868d31611347b2b8239b21af","projection_revision":0,"provenance":"packet","stats_current":true};
let serial=0;
class Element {
 constructor(tag='div'){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.style={};this.handlers={};this.hidden=false;this.value='';this.textContent='';this.classes=new Set();this.classList={toggle:(key,on)=>{if(on)this.classes.add(key);else this.classes.delete(key)}}}
 append(...nodes){this.children.push(...nodes);for(const n of nodes)n.parent=this}
 replaceChildren(...nodes){for(const n of this.children)n.parent=null;this.children=[];this.append(...nodes)}
 addEventListener(type,fn){(this.handlers[type]??=new Set()).add(fn)}
 removeEventListener(type,fn){this.handlers[type]?.delete(fn)}
 dispatch(type,event){for(const fn of this.handlers[type]||[])fn(event)}
 setAttribute(name,value){this[name]=value}
 contains(node){return node===this||this.children.some(c=>c.contains(node))}
 closest(selector){const key=selector==='[data-summon-slot]'?'summonSlot':'slot';return Object.hasOwn(this.dataset,key)?this:this.parent?.closest(selector)||null}
 querySelectorAll(selector){const key=selector==='[data-summon-slot]'?'summonSlot':'slot';return this.children.filter(n=>Object.hasOwn(n.dataset,key))}
}
class Transfer {
 constructor(){this.values=new Map();this.effectAllowed='none';this.dropEffect='none'}
 get types(){return [...this.values.keys()]}
 setData(type,value){this.values.set(type,value)}
 getData(type){return this.values.get(type)||''}
}
const receipt=(body,status='pending')=>({kind:'pet_pocket_move',epoch:body.epoch,request_id:body.request_id,source_slot:body.source_slot,target_slot:body.target_slot,source_generation:body.expected_source.generation,target_generation:body.expected_target?.generation??null,status});
function fixture(){
 const nodes=new Map(),document=new Element(),win={},calls=[],previews=[];let blocked='',id=0;
 document.getElementById=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)};
 document.createElement=tag=>new Element(tag);
 const ctx=vm.createContext({window:win,document,GAME_CATALOG:{items:{},monsters:{}},GAMEPLAY_ASSETS:{},Image:class{},Option:class extends Element{constructor(text,value){super('option');this.textContent=text;this.value=value}},crypto:{randomUUID:()=>`uuid-${++serial}`},structuredClone:clone});
 for(const path of ['gameplay-ui','pet-ui'])vm.runInContext(fs.readFileSync(__dirname+`/../../web/${path}.js`,'utf8'),ctx);
 const live={epoch:7,generation:2,ready:true,pending:new Set(),post(path,body){let resolve,reject;const pending=new Promise((a,b)=>{resolve=a;reject=b});calls.push({path,body:clone(body),resolve,reject});return pending},refresh:async()=>{}};
 const view={live},w={map:111,inventory:{pocket:{},equipment:{}},player:{hp:100,max_hp:100,gold:50},entities:{},drops:{},pets:clone(rows),pet_roster_revision:1,pickup_pending:{},pets_snapshot_complete:true,skills_snapshot_complete:true,combat:{}};
 const gameplay=win.gameplay=new win.GameplayUI(view,{}),pet=win.petUI=new win.PetUI(view);
 const node=id=>document.getElementById(id),grid=node('pet-pocket-grid'),panel=node('pets-panel'),summon=new Element(),summonPreviews=[];
 for(let slot=0;slot<3;slot++){const cell=new Element();cell.dataset.summonSlot=String(slot);const label=new Element('span');cell.append(label);summon.append(cell)}
 pet.configurePocketDrag({gate:()=>blocked,onPreview:()=>previews.push(clone(pet.selection)),summonElement:summon,onSummonPreview:()=>summonPreviews.push(clone(pet.selection))});
 // Root paints PetUI before GameplayUI, and suppresses recursive sibling paints.
 const paints=[pet.paint.bind(pet),gameplay.paint.bind(gameplay)];let painting=false;
 for(const ui of [gameplay,pet])ui.paint=()=>{if(painting)return;painting=true;try{for(const paint of paints)paint()}finally{painting=false}};
 const sync=(world=w)=>{gameplay.sync(world);pet.sync({epoch:live.epoch,ready:live.ready,world})};sync();
 const event=e=>{const event={epoch:live.epoch,id:++id,...e};gameplay.event(event);pet.event(event)};
 const owner=pets=>event({type:'owner_pets',revision:w.pet_roster_revision+1,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
 const gesture=(slot,dataTransfer=new Transfer(),extra={})=>({target:grid.children[slot],dataTransfer,prevented:false,preventDefault(){this.prevented=true},...extra});
 const start=(slot=0)=>{const e=gesture(slot);grid.dispatch('dragstart',e);return e};
 const drop=(e,target=1,extra={})=>{const d=gesture(target,e.dataTransfer,extra);return {accepted:pet.dropPocketDrag(d),event:d}};
 const choose=(source=0,target=1)=>{node('pet-move-source').value=String(source);node('pet-move-target').value=String(target);pet.select('pet_pocket_move')};
 const summonEvent=(e,active=0,extra={})=>gesture(0,e.dataTransfer,{target:summon.children[active],...extra});
 const summonDrop=(e,active=0,extra={})=>pet.dropSummonDrag(summonEvent(e,active,extra));
 return {win,document,node,grid,panel,summon,summonEvent,summonDrop,summonPreviews,live,w,gameplay,pet,calls,previews,sync,event,owner,gesture,start,drop,choose,setBlocked(value){blocked=value}};
}
const summonReceipt=(body,status='pending')=>({kind:'pet_summon',epoch:body.epoch,request_id:body.request_id,pocket_slot:body.pocket_slot,active_slot:body.active_slot,source_generation:body.expected_source.generation,status});
const finish=async(f,promise,status='pending')=>{f.calls.at(-1).resolve(summonReceipt(f.calls.at(-1).body,status));await (promise??new Promise(setImmediate))};
let groups=0;async function check(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 const preview=f=>{
  f.grid.children[0].onclick();f.pet.paint();
  f.pet.care.children[1].onclick();
  assert.equal(f.summonPreviews.length,1);
 };
 await check('double click directly recalls the exact active generation once; slot is determined by the server',async()=>{
  function prepare(){
   const f=fixture();
   f.w.pets['0:2']={...clone(rows['1:0']),storage:0,slot:2,generation:20};
   f.pet.paint();
   f.tap=(detail,index=2)=>f.summon.dispatch(detail===2?'dblclick':'click',{target:f.summon.children[index],button:0,detail});
   f.tap(1);assert.equal(f.pet.selection,null);assert.equal(f.gameplay.selectedPet,'0:2');
   return f;
  }
  const f=prepare();f.tap(2);f.tap(1);f.tap(2);
  assert.equal(f.node('pet-recall-source').value,'2');
  assert.equal(f.pet.flight.pocket,1);assert.equal(f.node('pet-recall-confirm').disabled,true);
  assert.equal(f.calls.length,1);
  const {body,resolve,path}=f.calls[0];assert.equal(path,'/api/pets/recall');
  assert.deepEqual(body.expected_source,f.w.pets['0:2']);assert.equal(body.active_slot,2);
  assert.equal(Object.hasOwn(body,'pocket_slot'),false);
  f.pet.closePocketDrag();assert.equal(f.pet.busy,true);
  resolve({kind:'pet_recall',status:'confirmed',epoch:body.epoch,request_id:body.request_id,
   active_slot:2,pocket_slot:3,source_generation:20});
  await new Promise(setImmediate);assert.equal(f.w.pet_operation.status,'confirmed');assert.equal(f.w.pet_operation.pocket_slot,3);
  assert.match(f.pet.rosterResult.textContent,/已确认收回/);
  f.tap(1);f.tap(2);assert.equal(f.calls.length,1,'confirmed generation cannot be recalled again');
  for(const mutate of [g=>g.w.pets['0:2'].generation++,g=>g.w.pets['1:1']=clone(rows['1:0']),
   g=>g.live.epoch++,g=>g.setBlocked('pending'),g=>g.panel.hidden=true,g=>g.pet.closePocketDrag(),
   g=>g.document.dispatch('focusin',{}),g=>g.document.dispatch('visibilitychange',{}),
   g=>g.document.dispatch('keydown',{key:'Escape'}),g=>g.w.player.entity_id=22]){
   const g=prepare();mutate(g);g.tap(2);assert.equal(g.calls.length,0);
  }
  const g=prepare();g.tap(2,1);assert.equal(g.pet.selection,null);assert.equal(g.calls.length,0);
 });
 await check('double click summons to first vacancy without preview, stale and modified clicks never retarget',async()=>{
  const active=slot=>({storage:0,slot,generation:10+slot});
  const click=(f,detail,extra={})=>{
   f.grid.children[0].onclick();
   f.grid.dispatch('click',f.gesture(0,undefined,{detail,button:0,...extra}));
  };
  const finishClick=(f,extra={})=>{
   click(f,2);
   f.grid.dispatch('dblclick',f.gesture(0,undefined,{button:0,...extra}));
  };
  const f=fixture();f.w.pets['0:0']=active(0);
  click(f,1);assert.equal(f.pet.selection,null);finishClick(f);
  assert.equal(f.summonPreviews.length,0);assert.equal(f.pet.flight.active,1);
  assert.equal(f.calls.length,1);assert.deepEqual(f.calls[0].body.expected_source,f.w.pets['1:0']);
  click(f,1);finishClick(f);assert.equal(f.calls.length,1);
  await finish(f,null,'confirmed');
  click(f,1);finishClick(f);assert.equal(f.calls.length,1);
  for(const change of [
   g=>g.w.pets['1:0'].generation++,g=>g.w.pets['0:0']=active(0),
   g=>g.live.epoch++,g=>g.setBlocked('pending'),g=>g.panel.hidden=true,
   g=>g.w.pets['1:0'].variant=1,g=>g.pet.closePocketDrag(),g=>g.document.dispatch('focusin',{}),
   g=>g.document.hidden=true,g=>g.w.player.entity_id=43,g=>g.document.activeElement=new Element('input'),
   g=>g.owner(clone(g.w.pets)),g=>g.document.dispatch('keydown',{key:'Escape'})
  ]){
   const g=fixture();click(g,1);change(g);finishClick(g);
   assert.equal(g.summonPreviews.length,0);assert.equal(g.calls.length,0);
  }
  for(const first of [false,true]){
   const h=fixture();click(h,1,{shiftKey:first});finishClick(h,{shiftKey:!first});
   assert.equal(h.calls.length,0);
  }
 });
 await check('each static empty slot accepts a single direct drop without optimistic mutation',async()=>{
  for(const active of [0,1,2]){
   const f=fixture(),before=clone(f.w),nodes=f.summon.children.slice(),e=f.start();
   const over=f.summonEvent(e,active);f.summon.dispatch('dragover',over);assert.equal(over.prevented,true);
   assert.ok(nodes[active].classes.has('pet-drop'));
   const drop=f.summonEvent(e,active);f.summon.dispatch('drop',drop);assert.equal(drop.prevented,true);
   assert.ok(!nodes[active].classes.has('pet-drop'));
   assert.equal(f.calls.length,1);assert.equal(f.summonPreviews.length,0);assert.equal(f.previews.length,0);
   assert.equal(f.pet.flight.kind,'pet_summon');assert.equal(f.node('pet-summon-source').value,'0');assert.equal(f.node('pet-summon-target').value,String(active));
   assert.equal(f.node('pet-summon-confirm').disabled,true);assert.match(f.pet.rosterResult.textContent,/等待服务器/);
   f.document.dispatch('dragend',{});assert.equal(f.pet.busy,true);assert.deepEqual(f.summon.children,nodes);
   f.summon.dispatch('drop',drop);assert.equal(f.calls.length,1);
   const c=f.calls[0];assert.equal(c.path,'/api/pets/summon');assert.deepEqual(Object.keys(c.body).sort(),['active_slot','epoch','expected_source','expected_target','pocket_slot','request_id']);
   assert.deepEqual(c.body.expected_source,before.pets['1:0']);assert.equal(c.body.expected_target,null);assert.equal(c.body.active_slot,active);assert.deepEqual(clone(f.w.pets),before.pets);
   await finish(f,null,'confirmed');assert.equal(f.w.pet_operation.status,'confirmed');assert.equal(f.pet.busy,false);
  }
 });
 await check('visible targets repaint in place; nested node resolves active identity, occupied/full slots refuse',async()=>{
  const f=fixture(),nodes=f.summon.children.slice();for(const cell of nodes){assert.match(cell.textContent,/出战槽 [123] · 空/);assert.equal(cell['aria-disabled'],'false')}
  f.w.pets['0:1']={storage:0,slot:1,name:'<img onerror=bad>',generation:21};f.pet.paint();assert.equal(nodes[1]['aria-disabled'],'true');assert.match(nodes[1].textContent,/<img onerror=bad>/);assert.deepEqual(f.summon.children,nodes);
  assert.equal(f.summonDrop(f.start(),1),false);
  const label=new Element('span');nodes[2].append(label);assert.equal(f.summonDrop(f.start(),2,{target:label}),true);
  await finish(f,null,'rejected');for(let i=0;i<3;i++)f.w.pets[`0:${i}`]={storage:0,slot:i,generation:20+i};f.pet.paint();
  for(let i=0;i<3;i++){assert.equal(f.summon.children[i]['aria-disabled'],'true');assert.equal(f.summonDrop(f.start(),i),false)}assert.equal(f.calls.length,1);
 });
 await check('summon requires both original full pocket source and existing summon qualification',async()=>{
  for(const mutate of [p=>p.variant=1,p=>p.status=1,p=>p.equipment_slots=4,p=>p.hp=-1,p=>p.provenance='derived',p=>p.projection_revision=1,p=>p.generation=true,p=>p.stats_current=false]){
   const f=fixture();mutate(f.w.pets['1:0']);const e=f.start();assert.equal(f.summonDrop(e),false);assert.equal(f.calls.length,0);
  }
  const f=fixture();f.w.pets['1:0'].variant=1;assert.equal(f.drop(f.start(),1).accepted,true);assert.equal(f.pet.selection.kind,'pet_pocket_move');assert.equal(f.calls.length,0);
 });
 await check('external cross-instance forged reused tokens and invalid active addresses cannot stage',async()=>{
  const a=fixture(),b=fixture(),external=new Transfer();external.setData(a.win.PetUI.POCKET_MIME,'fake');assert.equal(a.pet.dropSummonDrag(a.summonEvent({dataTransfer:external})),false);
  const ea=a.start();b.start();assert.equal(b.summonDrop(ea),false);
  ea.dataTransfer.setData(a.win.PetUI.POCKET_MIME,'forged');assert.equal(a.summonDrop(ea),false);
  const good=a.start();assert.equal(a.summonDrop(good),true);const selected=a.pet.selection;assert.equal(a.summonDrop(good),false);assert.equal(a.pet.selection,selected);
  for(const address of ['3','-1','00','1.0','']){const f=fixture(),e=f.start();f.summon.children[0].dataset.summonSlot=address;assert.equal(f.summonDrop(e),false)}
  const f=fixture(),outside=new Element();outside.dataset.summonSlot='0';assert.equal(f.summonDrop(f.start(),0,{target:outside}),false);assert.equal(a.calls.length+b.calls.length+f.calls.length,1);
 });
 await check('full source and whole drag roster are frozen; preview source or selected occupancy invalidates permanently',async()=>{
  for(const mutate of [f=>f.w.pets['1:0'].equipment_durations[0]++,f=>f.w.pets['1:19'].generation++,f=>f.w.pets['0:0']={storage:0,slot:0,generation:9}]){
   const f=fixture(),e=f.start();mutate(f);assert.equal(f.summonDrop(e),false);assert.equal(f.calls.length,0);
  }
  for(const source of [true,false]){
   const f=fixture();preview(f);const original=clone(f.w.pets),changed=clone(original);
   if(source)changed['1:0'].generation++;else changed['0:0']={storage:0,slot:0,generation:9};
   f.owner(changed);f.owner(original);assert.equal(f.pet.selection,null);assert.equal(f.pet.pocketPreview,null);await f.pet.submit();assert.equal(f.calls.length,0);
  }
  for(const mutate of [f=>f.w.pets['1:0'].hp++,f=>f.w.pets['0:0']={storage:0,slot:0,generation:9}]){
   const f=fixture();preview(f);mutate(f);await f.pet.submit();assert.equal(f.calls.length,0);assert.equal(f.pet.selection,null);
  }
 });
 await check('entry stream map world and both UI generations fence staged summons',async()=>{
  for(const mutate of [f=>f.live.epoch++,f=>f.live.generation++,f=>f.w.map=113,f=>f.pet.world=clone(f.w),f=>f.gameplay.world=clone(f.w),f=>f.pet.choiceGeneration++,f=>f.gameplay.generation++])for(const staged of [false,true]){
   const f=fixture(),e=staged?null:f.start();if(staged)preview(f);mutate(f);f.pet.paint();assert.equal(f.pet.pocketDrag,null);assert.equal(f.pet.pocketPreview,null);assert.equal(f.pet.selection,null);if(e)assert.equal(f.summonDrop(e),false);await f.pet.submit();assert.equal(f.calls.length,0);
  }
 });
 await check('cancel Escape same-entry sync hidden panel and busy locks only clear unsent choices',async()=>{
  for(const cancel of [f=>f.node('pet-summon-cancel').onclick(),f=>f.document.dispatch('keydown',{key:'Escape',preventDefault(){}}),f=>{f.panel.hidden=true;f.pet.paint()},f=>f.sync(),f=>f.pet.clear(),f=>f.pet.destroyPocketDrag(),f=>{f.setBlocked('other UI');f.pet.paint()},f=>{f.live.pending.add(1);f.pet.paint()}]){
   const f=fixture();f.w.pet_operation={kind:'pet_summon',request_id:'prior',status:'confirmed'};const prior=clone(f.w.pet_operation);
   preview(f);cancel(f);assert.equal(f.pet.selection,null);assert.equal(f.pet.pocketPreview,null);assert.deepEqual(clone(f.w.pet_operation),prior);assert.equal(f.calls.length,0);
  }
  const f=fixture();preview(f);f.setBlocked('busy');await f.pet.submit();assert.equal(f.calls.length,0);assert.equal(f.pet.selection,null);f.setBlocked('');f.pet.paint();assert.equal(f.pet.selection,null);
 });
 await check('sent pending survives local cleanup; terminal SSE wins over late HTTP and never clears a newer choice',async()=>{
  const f=fixture();f.summonDrop(f.start());const c=f.calls[0],flight=f.pet.flight,op=clone(f.w.pet_operation);
  f.node('pet-summon-cancel').onclick();f.document.dispatch('dragend',{});f.pet.closePocketDrag();assert.equal(f.pet.flight,flight);assert.deepEqual(clone(f.w.pet_operation),op);assert.equal(f.pet.busy,true);await f.pet.submit();assert.equal(f.calls.length,1);
  f.pet.event({type:'pet_operation',epoch:f.live.epoch,operation:summonReceipt(c.body,'confirmed')});f.choose(19,1);const newer=f.pet.selection;
  c.resolve(summonReceipt(c.body));await new Promise(setImmediate);assert.equal(f.w.pet_operation.status,'confirmed');assert.equal(f.pet.selection,newer);assert.equal(f.pet.busy,false);assert.equal(f.calls.length,1);
 });
 await check('conflict/unconfirmed remain locked and old stream HTTP cannot apply after sync',async()=>{
  for(const status of ['conflict','unconfirmed']){const f=fixture();f.summonDrop(f.start());await finish(f,null,status);assert.equal(f.pet.busy,true);assert.equal(f.start().prevented,true);await f.pet.submit();assert.equal(f.calls.length,1)}
  const f=fixture();f.summonDrop(f.start());const c=f.calls[0];f.live.epoch++;f.live.generation++;f.sync({...clone(f.w),pet_operation:null});
  c.resolve(summonReceipt(c.body,'confirmed'));await new Promise(setImmediate);assert.equal(f.pet.world.pet_operation,null);assert.equal(f.pet.selection,null);assert.equal(f.calls.length,1);
 });
 await check('teardown removes both drop listeners; old dropdown summon and optional absence stay usable',async()=>{
  const f=fixture();f.pet.destroyPocketDrag();assert.equal(f.summon.handlers.dragover.size,0);assert.equal(f.summon.handlers.drop.size,0);
  f.pet.configurePocketDrag({gate:()=>'',onPreview:()=>{}});assert.equal(f.summonDrop(f.start()),false);
  f.node('pet-summon-source').value='0';f.node('pet-summon-target').value='2';f.pet.select();assert.equal(f.node('pet-summon-confirm').disabled,false);
  const sent=f.pet.submit();assert.equal(f.calls[0].path,'/api/pets/summon');await finish(f,sent,'rejected');assert.equal(f.pet.busy,false);assert.equal(f.w.pet_operation.status,'rejected');
 });
 console.log(`Pet summon drag: ${groups} groups passed`);
})().catch(e=>{console.error(e);process.exitCode=1});
