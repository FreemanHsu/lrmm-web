'use strict';
// T805: production PetUI + GameplayUI, synthetic DOM and transport only.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const rows=require('./pet_pocket_move_rows.json'),clone=x=>JSON.parse(JSON.stringify(x));
let serial=0;
class Element {
 constructor(tag='div'){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.style={};this.handlers={};this.hidden=false;this.value='';this.textContent='';this.classList={toggle(){}}}
 append(...nodes){this.children.push(...nodes);for(const n of nodes)n.parent=this}
 replaceChildren(...nodes){for(const n of this.children)n.parent=null;this.children=[];this.append(...nodes)}
 addEventListener(type,fn){(this.handlers[type]??=new Set()).add(fn)}
 removeEventListener(type,fn){this.handlers[type]?.delete(fn)}
 dispatch(type,event){for(const fn of this.handlers[type]||[])fn(event)}
 setAttribute(name,value){this[name]=value}
 contains(node){return node===this||this.children.some(c=>c.contains(node))}
 closest(){return Object.hasOwn(this.dataset,'slot')?this:this.parent?.closest()||null}
 querySelectorAll(){return this.children.filter(n=>Object.hasOwn(n.dataset,'slot'))}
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
 const node=id=>document.getElementById(id),grid=node('pet-pocket-grid'),panel=node('pets-panel');
 pet.configurePocketDrag({gate:()=>blocked,onPreview:()=>previews.push(clone(pet.selection))});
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
 return {win,document,node,grid,panel,live,w,gameplay,pet,calls,previews,sync,event,owner,gesture,start,drop,choose,setBlocked(value){blocked=value}};
}
const finish=async(f,promise,status='pending')=>{f.calls.at(-1).resolve(receipt(f.calls.at(-1).body,status));await promise};
let groups=0;async function check(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await check('formal twenty-slot grid supports empty move and occupied swap; drop only previews',async()=>{
  for(const target of [1,19]){
   const f=fixture(),before=clone(f.w),e=f.start();assert.equal(f.grid.children.length,20);assert.equal(f.grid.children[0].draggable,true);assert.equal(f.grid.children[1].draggable,false);assert.equal(e.prevented,false);assert.equal(f.pet.isPocketDrag(e),true);assert.equal(e.dataTransfer.effectAllowed,'move');
   const over=f.gesture(target,e.dataTransfer);assert.equal(f.pet.overPocketDrag(over),true);assert.equal(over.prevented,true);
   assert.equal(f.drop(e,target).accepted,true);assert.equal(f.calls.length,0);assert.deepEqual(clone(f.w),before);assert.equal(f.previews.length,1);
   assert.match(f.node('pet-move-preview').textContent,target===19?/交换双方.*Synthetic A.*Synthetic B/:/整只移动.*Synthetic A.*空口袋槽 1/);
   assert.equal(f.node('pet-move-confirm').disabled,false);const sent=f.node('pet-move-confirm').onclick();assert.equal(f.calls.length,1);const c=f.calls[0];assert.equal(c.path,'/api/pets/move');
   assert.deepEqual(Object.keys(c.body).sort(),['epoch','expected_source','expected_target','request_id','source_slot','target_slot']);assert.deepEqual(c.body.expected_source,before.pets['1:0']);assert.deepEqual(c.body.expected_target,before.pets[`1:${target}`]??null);assert.deepEqual(clone(f.w.pets),before.pets);await finish(f,sent);
  }
 });
 await check('nested icon targets use original grid slot; outside cells and same slot are rejected',async()=>{
  const f=fixture(),nested=f.grid.children[0].children[1],e=f.gesture(0,new Transfer(),{target:nested});assert.equal(f.pet.startPocketDrag(e),true);assert.equal(f.drop(e,0).accepted,false);
  const outside=new Element();outside.dataset.slot='1';const next=f.start();assert.equal(f.drop(next,1,{target:outside}).accepted,false);assert.equal(f.calls.length,0);
  for(const value of ['20','-1','01','1.5','']){const g=fixture(),e=g.start();g.grid.children[1].dataset.slot=value;assert.equal(g.drop(e).accepted,false)}
 });
 await check('empty malformed derived and indistinguishable pets cannot manufacture a move',async()=>{
  for(const change of [f=>{delete f.w.pets['1:0']},f=>{f.w.pets['1:0'].provenance='revive'},f=>{f.w.pets['1:0'].projection_revision=1},f=>{f.w.pets['1:0'].record_hex='00'},f=>{f.w.pets['1:0'].generation=0},f=>{f.w.pets['1:0'].slot=1}]){const f=fixture();change(f);assert.equal(f.start().prevented,true);assert.equal(f.pet.pocketDrag,null)}
  const f=fixture(),other=clone(rows['1:0']);other.slot=other.origin.slot=19;other.record_hex=other.origin.record_hex='0113'+other.record_hex.slice(4);f.w.pets['1:19']=other;const e=f.start();assert.equal(f.drop(e,19).accepted,false);assert.equal(f.calls.length,0);
  const g=fixture();g.w.pets['1:19'].stats_current=false;assert.equal(g.drop(g.start(),19).accepted,false);
 });
 await check('external and cross-instance tokens cannot create an action; each gesture is single use',async()=>{
  const a=fixture(),b=fixture(),external=new Transfer();external.setData(a.win.PetUI.POCKET_MIME,'{"source":0,"target":1}');assert.equal(a.pet.dropPocketDrag(a.gesture(1,external)),false);
  const ea=a.start(),eb=b.start();assert.equal(b.drop(ea).accepted,false);assert.equal(b.drop(eb).accepted,false);
  ea.dataTransfer.setData(a.win.PetUI.POCKET_MIME,'forged');assert.equal(a.drop(ea).accepted,false);
  const good=a.start();assert.equal(a.drop(good).accepted,true);const selection=a.pet.selection;assert.equal(a.drop(good).accepted,false);assert.equal(a.pet.selection,selection);assert.equal(a.calls.length,0);assert.equal(b.calls.length,0);
 });
 await check('complete source and occupied target records are frozen and rechecked, including nested fields',async()=>{
  for(const side of [0,19])for(const field of Object.keys(rows[`1:${side}`])){
   const f=fixture(),e=f.start(),old=clone(f.pet.pocketDrag.pets[`1:${side}`][field]);f.w.pets[`1:${side}`][field]=null;
   assert.deepEqual(clone(f.pet.pocketDrag.pets[`1:${side}`][field]),old);assert.equal(f.drop(e,19).accepted,false,`${side}/${field}`);assert.equal(f.calls.length,0);
  }
  const f=fixture(),e=f.start();f.w.pets['1:19'].equipment_durations[0]++;assert.equal(f.drop(e,19).accepted,false);
  const g=fixture(),next=g.start();g.w.pets['1:1']=clone(rows['1:19']);assert.equal(g.drop(next).accepted,false);
 });
 await check('owner update then restore cannot resurrect a gesture or affected preview',async()=>{
  for(const stage of ['drag','preview'])for(const side of [0,19]){
   const f=fixture(),e=f.start(),original=clone(f.w.pets);if(stage==='preview')assert.equal(f.drop(e,19).accepted,true);
   const changed=clone(original);changed[`1:${side}`].generation++;f.owner(changed);f.owner(original);
   assert.equal(f.pet.pocketDrag,null);assert.equal(f.pet.selection,null);assert.equal(f.drop(e,19).accepted,false);await f.pet.submit('pet_pocket_move');assert.equal(f.calls.length,0);
  }
 });
 await check('confirmation rechecks modified source and destination even without an event or paint',async()=>{
  for(const slot of [0,19]){const f=fixture();f.drop(f.start(),19);f.w.pets[`1:${slot}`].equipment_durations[0]++;await f.pet.submit('pet_pocket_move');assert.equal(f.calls.length,0);assert.equal(f.pet.pocketPreview,null);assert.equal(f.pet.selection,null)}
  const f=fixture();f.drop(f.start());f.w.pets['1:1']=clone(rows['1:19']);await f.pet.submit('pet_pocket_move');assert.equal(f.calls.length,0);assert.equal(f.pet.selection,null);
 });
 await check('unrelated owner rows consume an active gesture but preserve an existing valid preview',async()=>{
  for(const preview of [false,true]){const f=fixture(),e=f.start();if(preview)f.drop(e);const pets=clone(f.w.pets);pets['1:19'].hp++;f.owner(pets);assert.equal(f.pet.pocketDrag,null);assert.equal(!!f.pet.pocketPreview,preview);assert.equal(!!f.pet.selection,preview)}
 });
 await check('epoch stream map world and both UI generations fence gestures and previews',async()=>{
  for(const change of [f=>{f.live.epoch++},f=>{f.live.generation++},f=>{f.w.map=113},f=>{f.pet.world=clone(f.w)},f=>{f.gameplay.world=clone(f.w)},f=>{f.gameplay.generation++},f=>{f.pet.choiceGeneration++}])for(const preview of [false,true]){
   const f=fixture(),e=f.start();if(preview)f.drop(e);change(f);f.pet.paint();assert.equal(f.pet.pocketDrag,null);assert.equal(f.pet.pocketPreview,null);await f.pet.submit('pet_pocket_move');assert.equal(f.calls.length,0);
  }
 });
 await check('same epoch refresh and offline lifecycle discard unsent choices without replay',async()=>{
  for(const reset of [f=>f.sync(),f=>{f.live.ready=false;f.event({type:'phase',phase:'reconnecting'})},f=>f.pet.clear(),f=>f.pet.closePocketDrag()]){const f=fixture(),e=f.start();f.drop(e);reset(f);assert.equal(f.pet.pocketPreview,null);assert.equal(f.pet.selection,null);f.live.ready=true;f.pet.paint();await f.pet.submit('pet_pocket_move');assert.equal(f.calls.length,0)}
 });
 await check('shared pending and input conflicts block start and confirmation without depending on repaint',async()=>{
  const blocks=[f=>f.setBlocked('other UI'),f=>{f.w.pet_operation={request_id:'other',status:'unconfirmed'}},f=>{f.w.inventory_operation={request_id:'other',status:'pending'}},f=>{f.live.pending.add(3)},f=>{f.w.combat.target='4:1'},f=>{f.w.player.hp=0},f=>{f.w.pets_snapshot_complete=false},f=>{f.w.skills_snapshot_complete=false},f=>{f.gameplay.busy=true}];
  for(const block of blocks){const f=fixture();block(f);assert.equal(f.start().prevented,true);const g=fixture();g.drop(g.start());block(g);await g.pet.submit('pet_pocket_move');assert.equal(g.calls.length,0);assert.equal(g.pet.pocketPreview,null)}
  for(const tag of ['input','textarea','select']){const f=fixture();f.document.activeElement=new Element(tag);assert.equal(f.start().prevented,true)}
  const f=fixture();f.document.activeElement={isContentEditable:true};assert.equal(f.start().prevented,true);
 });
 await check('observed shared lock consumes the preview permanently even if it later clears',async()=>{
  const f=fixture();f.drop(f.start());f.setBlocked('temporary');f.pet.paint();f.setBlocked('');f.pet.paint();assert.equal(f.pet.selection,null);assert.equal(f.node('pet-move-confirm').disabled,true);await f.pet.submit('pet_pocket_move');assert.equal(f.calls.length,0);
 });
 await check('cancel Escape panel hiding and teardown only discard unsent own previews',async()=>{
  for(const cancel of [f=>f.node('pet-move-cancel').onclick(),f=>f.pet.closePocketDrag(),f=>{f.panel.hidden=true;f.pet.paint()},f=>f.document.dispatch('keydown',{key:'Escape',preventDefault(){}}),f=>f.pet.destroyPocketDrag()]){
   const f=fixture();f.drop(f.start());cancel(f);assert.equal(f.pet.selection,null);assert.equal(f.pet.pocketPreview,null);assert.equal(f.pet.pocketDrag,null);assert.equal(f.calls.length,0);
  }
 });
 await check('dragend cancels out-of-grid gestures and keeps a successfully dropped preview',async()=>{
  for(const preview of [false,true]){const f=fixture(),e=f.start();if(preview)f.drop(e);f.document.dispatch('dragend',{});assert.equal(f.pet.pocketDrag,null);assert.equal(!!f.pet.selection,preview);assert.equal(f.calls.length,0)}
 });
 await check('abandoning a replacement drag clears the previous preview controls',async()=>{
  const f=fixture();f.drop(f.start());assert.equal(f.node('pet-move-confirm').disabled,false);const replacement=f.start(19);assert.equal(replacement.prevented,false);f.document.dispatch('dragend',{});assert.equal(f.pet.selection,null);assert.equal(f.node('pet-move-confirm').disabled,true);assert.match(f.node('pet-move-preview').textContent,/选择源与目标后/);assert.equal(f.calls.length,0);
 });
 await check('ordinary button and keyboard selection remain usable and own their later preview',async()=>{
  const f=fixture();f.drop(f.start());f.choose(19,1);const later=f.pet.selection;assert.equal(f.pet.pocketPreview,null);f.pet.closePocketDrag();f.document.dispatch('dragend',{});assert.equal(f.pet.selection,later);assert.equal(f.start().prevented,true);assert.equal(f.pet.selection,later);
  const sent=f.node('pet-move-confirm').onclick();assert.equal(f.calls[0].body.source_slot,19);await finish(f,sent);
  const g=fixture();g.grid.children[0].onclick();assert.equal(g.gameplay.selectedPet,'1:0');assert.equal(g.calls.length,0);
 });
 await check('cancel and dragend never release an already sent pet receipt or flight',async()=>{
  const f=fixture();f.drop(f.start());const sent=f.node('pet-move-confirm').onclick(),flight=f.pet.flight,op=clone(f.w.pet_operation);
  f.pet.closePocketDrag();f.document.dispatch('dragend',{});f.node('pet-move-cancel').onclick();assert.equal(f.pet.flight,flight);assert.deepEqual(clone(f.w.pet_operation),op);assert.equal(f.pet.busy,true);assert.equal(f.start().prevented,true);await f.pet.submit('pet_pocket_move');assert.equal(f.calls.length,1);await finish(f,sent);assert.equal(f.pet.busy,true);
 });
 await check('confirmed receipt permits new ordinary selection despite a late old drag HTTP',async()=>{
  const f=fixture();f.drop(f.start());const sent=f.pet.submit('pet_pocket_move'),first=f.calls[0];f.pet.event({type:'pet_operation',epoch:f.live.epoch,operation:receipt(first.body,'confirmed')});f.choose(19,1);const selection=f.pet.selection;first.resolve(receipt(first.body));await sent;assert.equal(f.pet.selection,selection);assert.equal(f.pet.busy,false);assert.equal(f.calls.length,1);
 });
 await check('snapshot rebuilding repaints all twenty native cells, and teardown removes listeners',async()=>{
  const f=fixture();f.sync(clone(f.w));assert.equal(f.grid.children[0].draggable,true);assert.equal(f.grid.children[19].draggable,true);assert.equal(f.grid.children[1].draggable,false);
  f.pet.destroyPocketDrag();assert.equal(f.grid.children[0].draggable,false);assert.equal(f.grid.handlers.dragstart.size,0);assert.equal(f.document.handlers.dragend.size,0);const e=f.start();assert.equal(f.pet.pocketDrag,null);assert.equal(f.calls.length,0);
 });
 console.log(`Pet pocket drag: ${groups} groups passed`);
})().catch(e=>{console.error(e);process.exitCode=1});
