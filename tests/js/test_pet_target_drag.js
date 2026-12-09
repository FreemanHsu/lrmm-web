'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
// Reuse the small event DOM used by test_quickbar_ui; run all three real modules.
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
const caster=slot=>({slot,generation:slot+7,resource:slot===0?269:208,level:16});
const profile=c=>({profile_id:'own-pet20-level2-v1',skill:20,level:2,resource:c.resource,pet_generation:c.generation,pet_level:16,mp_cost:10,max_distance:8,cooldown_ms:5000,target:'monster'});
const petBinding=slot=>({kind:'pet-skill',id:20,caster:slot});
function fixture(saved=new Map()){
 const document=new Document(),posts=[],opens=[];
 const w={map:'057',entry_generation:7,player:{entity_id:22,entry_generation:7,name:'TEST',type:0,hp:40,max_hp:120,status:0,stats:stats(0)},pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[{skill:1,level:2}],skill_cooldown_until:99999999,pets:Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{...caster(slot),storage:0,variant:0,stats_current:true,name:'宠物'+slot,hp:40,max_hp:120,status:0,stats:stats()}])),entities:{'4:9':{key:'4:9',kind:4,id:9,entry_generation:4,resource:33,hp:100,max_hp:100,status:0,cell:[108,100]}}};
 const cap={casters:[0,1,2].map(slot=>({caster:caster(slot),profile:profile(caster(slot)),cooldown_until:0}))};
 const live={ready:true,epoch:3,generation:1,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,position_valid:true,cell:[100+slot,100],target:[100+slot,100]}])),bridgeNow:()=>100.5,post(...args){posts.push(args);throw Error('No POST allowed')}};
 let chosen={kind:4,id:9,generation:4,resource:33},shared='';
 const view={liveWorld:w,live,getTarget:()=>chosen,petTargetGate:()=>shared,selfEvasionGate:()=>shared};
 const panel={selected:false,open(v){opens.push(v)}},self={busy:false,available:()=>w.skills.filter(p=>p.skill===1),paint(){},gate:()=>'',select(){this.busy=true;return true}};
 const window={localStorage:{getItem:k=>saved.get(k)??null,setItem:(k,v)=>saved.set(k,v)},gameplay:{world:w,skillPanel:panel},selfEvasionUI:self};
 const context=vm.createContext({window,document,location:{origin:'http://127.0.0.1:18800'},TextEncoder,fetch(){throw Error('No network allowed')}});
 for(const file of ['quickbar-ui','pet-target-ui','quickbar-integration'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),context);
 const section=document.createElement('section');for(const id of ['caster','select','confirm','cancel','preview','status'])section.appendChild(document.getElementById('pet-target-'+id));
 const pet=new window.PetTargetUI(view);window.petTargetUI=pet;
 pet.sync({epoch:3,ready:true,last_event_id:5,pet_target_capabilities:cap,world:w});
 const adapter=new window.QuickbarIntegration(view,document.createElement('section')),ui=adapter.ui;
 const bind=(index,slot)=>{ui.sourceSelect.value='pet-skill:20:'+slot;ui.sourceSelect.fire('change');ui.targetSelect.value=String(index);ui.targetSelect.fire('change');ui.bindButton.fire('click');assert.deepEqual(copy(ui.bindings[index]),petBinding(slot))};
 return {document,w,cap,live,view,window,pet,adapter,ui,saved,posts,opens,panel,self,bind,key:key=>document.fire('keydown',{key,target:{tagName:'BODY'}}),set chosen(v){chosen=v},set shared(v){shared=v}};
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
const transfer=()=>({values:new Map(),types:[],setData(type,value){this.values.set(type,value);this.types=[...this.values.keys()]},getData(type){return this.values.get(type)||''}});
const start=f=>{const dataTransfer=transfer(),event=f.document.fire('dragstart',{target:f.pet.dragSource,dataTransfer});return {event,dataTransfer,raw:dataTransfer.getData('application/x-lrmm-quickslot')}};
const drop=(f,index,dataTransfer)=>{f.ui.page=Math.floor(index/10);f.ui.paint();f.ui.slots[index%10].fire('drop',{dataTransfer})};
const replacePet=f=>{f.w.pets['0:0'].generation++;f.pet.capabilities.casters[0].caster.generation++;f.pet.capabilities.casters[0].profile.pet_generation++;f.live.motion.get(1).generation++};
test('normal panel source creates exact two-page bindings without selecting or casting',()=>{
 const f=fixture(),before=copy(f.w);f.chosen=null;f.pet.paint();const source=f.pet.dragSource;
 assert.equal(source.type,'button');assert.equal(source.draggable,true);assert.equal(source.disabled,false);assert.match(source.textContent,/出战槽 1.*虚弱术2级.*拖入快捷栏/);
 for(const [slot,index] of [[0,0],[1,10],[2,19]]){
  f.pet.selectCaster(slot);assert.equal(f.pet.dragSource,source);const d=start(f);assert.equal(d.event.defaultPrevented,undefined);assert.equal(d.dataTransfer.effectAllowed,'copy');
  assert.deepEqual(JSON.parse(d.raw),{binding:petBinding(slot),token:f.adapter.context().token});drop(f,index,d.dataTransfer);assert.deepEqual(copy(f.ui.bindings[index]),petBinding(slot));assert.equal(f.pet.preview,null);
 }
 assert.deepEqual(copy(f.w),before);assert.equal(f.posts.length,0);assert.doesNotMatch([...f.saved.values()][0],/generation|epoch|profile|target/);
 const reload=fixture(f.saved);assert.deepEqual(copy(reload.ui.bindings[19]),petBinding(2));assert.equal(reload.pet.preview,null);
});
test('dropping only binds; later keyboard activation previews current slot and cancel sends nothing',()=>{
 const f=fixture(),d=start(f);drop(f,10,d.dataTransfer);assert.equal(f.pet.preview,null);f.key('F1');assert.equal(f.pet.preview.caster.slot,0);f.pet.cancel();
 replacePet(f);f.key('F1');assert.equal(f.pet.preview.caster.generation,8);assert.deepEqual(copy(f.ui.bindings[10]),petBinding(0));f.pet.cancel();assert.equal(f.posts.length,0);
});
test('drag start rechecks current eligibility and shared operation gate',()=>{
 for(const change of [f=>f.live.ready=false,f=>delete f.w.pets['0:0'],f=>f.w.pets_snapshot_complete=false,f=>f.w.pets['0:0'].stats_current=false,f=>f.w.pets['0:0'].level=15,f=>f.w.pets['0:0'].hp=0,f=>f.shared='已有操作',f=>f.pet.flight={request_id:'pending'},f=>f.pet.select(),f=>f.panel.selected=true]){
  const f=fixture();change(f);const d=start(f);assert.equal(d.raw,'');assert.equal(d.event.defaultPrevented,true);assert.equal(f.adapter.petDrag,null);assert.equal(f.posts.length,0);
 }
});
test('old drag rejects replacement, recall, offline, identity, profile, selection and new preview',()=>{
 for(const change of [replacePet,f=>delete f.w.pets['0:0'],f=>f.live.ready=false,f=>f.live.generation++,f=>f.live.epoch++,f=>f.w.player.name='OTHER',f=>f.w.entry_generation++,f=>f.w.pets['0:0'].stats_current=false,f=>f.pet.capabilities.casters[0].profile.skill=21,f=>f.pet.selectCaster(1),f=>f.shared='已有操作',f=>f.pet.select(),f=>f.panel.selected=true]){
  const f=fixture(),d=start(f);assert.ok(d.raw);change(f);drop(f,10,d.dataTransfer);assert.equal(f.ui.bindings[10],null);assert.equal(f.adapter.petDrag,null);assert.equal(f.posts.length,0);
 }
});
test('quickbar-origin pet drags use the same generation guard and preserve source binding',()=>{
 const f=fixture();f.bind(0,0);const dt=transfer();f.ui.slots[0].fire('dragstart',{dataTransfer:dt});assert.ok(f.adapter.petDrag);replacePet(f);drop(f,11,dt);assert.equal(f.ui.bindings[11],null);assert.deepEqual(copy(f.ui.bindings[0]),petBinding(0));
 f.ui.page=0;f.ui.paint();const current=transfer();f.ui.slots[0].fire('dragstart',{dataTransfer:current});drop(f,19,current);assert.deepEqual(copy(f.ui.bindings[19]),petBinding(0));assert.equal(f.posts.length,0);
});
test('missing snapshot, ended drag, repeated drop and destroyed integration cannot bind',()=>{
 const f=fixture(),raw=JSON.stringify({binding:petBinding(0),token:f.adapter.context().token});assert.equal(f.ui.drop(0,raw),false);
 const d=start(f);f.document.fire('dragend');assert.equal(f.adapter.petDrag,null);assert.equal(f.ui.drop(0,d.raw),false);
 const again=start(f);assert.equal(f.ui.drop(0,again.raw),true);assert.equal(f.ui.drop(1,again.raw),false);
 start(f);f.adapter.destroy();assert.equal(f.adapter.petDrag,null);assert.equal(f.document.events.get('dragend').size,0);assert.equal(f.document.events.get('dragstart').size,0);assert.equal(f.ui.drop(1,again.raw),false);assert.equal(f.posts.length,0);
});
test('strict existing parser still rejects malformed and duplicated fields; non-pet drag remains unchanged',()=>{
 const f=fixture();for(const alter of [s=>s.replace('"id":20','"id":21,"id":20'),s=>s.replace('"caster":0','"caster":true'),s=>s.replace('"id":20','"id":20,"generation":7')]){const d=start(f);assert.equal(f.ui.drop(1,alter(d.raw)),false)}
 const b={kind:'skill',id:1,caster:0},raw=f.ui.dragPayload(b);assert.ok(raw);assert.equal(f.ui.drop(1,raw),true);assert.deepEqual(copy(f.ui.bindings[1]),b);assert.equal(f.posts.length,0);
});
for(const [name,fn] of tests){fn();console.log('ok - '+name)}console.log(tests.length+' pet target drag tests passed; no transport');
