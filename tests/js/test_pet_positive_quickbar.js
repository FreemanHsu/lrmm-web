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
// Actual QuickbarUI, both pet controllers, and integration run together in memory.
const stats=(mp=60)=>[1,2,3,4,5,6,7,8,9,10,40,mp,120,200];
const caster=slot=>({slot,generation:slot+7,resource:278,level:35});
const profile=c=>({profile_id:'own-pet18-level3-self-v1',skill:18,level:3,resource:278,pet_level:35,pet_generation:c.generation,mp_cost:16,max_distance:8,cooldown_ms:5000,effect:5,target:'owner'});
const binding=(slot,id=18)=>({kind:'pet-skill',id,caster:slot});
function fixture(saved=new Map()){
 const document=new Document(),posts=[],opens=[];
 const w={map:'057',entry_generation:7,player:{entity_id:22,entry_generation:7,name:'TEST',type:0,hp:40,max_hp:120,status:0,stats:stats(0)},pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[{skill:1,level:2}],skill_cooldown_until:99999999,pets:Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{...caster(slot),storage:0,variant:0,stats_current:true,name:'宠物'+slot,hp:40,max_hp:120,status:0,stats:stats()}])),entities:{'4:9':{key:'4:9',kind:4,id:9,entry_generation:4,resource:33,hp:100,max_hp:100,status:0,cell:[108,100]}},skill_effects:{epoch:3,kind:3,entity:22,complete:true,effects:[],known_absent:[]}};
 const cap={casters:[0,1,2].map(slot=>({caster:caster(slot),profile:profile(caster(slot)),cooldown_until:0}))};
 const live={ready:true,epoch:3,generation:1,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,position_valid:true,cell:[100+slot,100],target:[100+slot,100]}])),bridgeNow:()=>100.5,post(...args){posts.push(args);throw Error('No POST allowed')}};
 let chosen={kind:4,id:9,generation:4,resource:33},shared='';
 const panel={selected:false,open(v){opens.push(v)}},self={busy:false,available:()=>w.skills.filter(p=>p.skill===1),paint(){},gate:()=>'',select(){this.busy=true;return true}};
 const window={localStorage:{getItem:k=>saved.get(k)??null,setItem:(k,v)=>saved.set(k,v)},gameplay:{world:w,skillPanel:panel},selfEvasionUI:self};
 const view={liveWorld:w,live,getTarget:()=>chosen,selfEvasionGate:()=>shared,
  petPositiveGate:()=>window.petTargetUI?.busy||self.busy||panel.selected?'其它技能选择':shared,
  petTargetGate:()=>window.petPositiveUI?.busy||self.busy||panel.selected?'其它技能选择':shared};
 const context=vm.createContext({window,document,location:{origin:'http://127.0.0.1:18800'},TextEncoder,fetch(){throw Error('No network allowed')}});
 for(const file of ['quickbar-ui','pet-target-ui','pet-positive-ui','quickbar-integration'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),context);
 const old=new window.PetTargetUI(view);window.petTargetUI=old;
 const pet=new window.PetPositiveUI(view,document);window.petPositiveUI=pet;
 const state=()=>({epoch:live.epoch,entry_generation:7,ready:live.ready,last_event_id:5,pet_positive_capabilities:cap,pet_target_capabilities:{casters:[]},world:w});
 old.sync(state());pet.sync(state());
 const adapter=new window.QuickbarIntegration(view,document.createElement('section')),ui=adapter.ui;
 const bind=(index,slot,id=18)=>{ui.sourceSelect.value='pet-skill:'+id+':'+slot;ui.sourceSelect.fire('change');ui.targetSelect.value=String(index);ui.targetSelect.fire('change');ui.bindButton.fire('click');assert.deepEqual(copy(ui.bindings[index]),binding(slot,id))};
 return {document,w,cap,live,view,window,pet,old,adapter,ui,saved,posts,opens,panel,self,bind,state,key:(key,opts={})=>document.fire('keydown',{key,target:{tagName:'BODY'},...opts}),set chosen(v){chosen=v},set shared(v){shared=v}};
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
const transfer=()=>({values:new Map(),types:[],setData(type,value){this.values.set(type,value);this.types=[...this.values.keys()]},getData(type){return this.values.get(type)||''}});
const start=(f,index=0)=>{f.ui.page=Math.floor(index/10);f.ui.paint();const dataTransfer=transfer(),event=f.ui.slots[index%10].fire('dragstart',{dataTransfer});return {event,dataTransfer,raw:dataTransfer.getData('application/x-lrmm-quickslot')}};
const drop=(f,index,dataTransfer)=>{f.ui.page=Math.floor(index/10);f.ui.paint();f.ui.slots[index%10].fire('drop',{dataTransfer})};
const replacePet=f=>{f.w.pets['0:0'].generation++;f.pet.capabilities.casters[0].caster.generation++;f.pet.capabilities.casters[0].profile.pet_generation++;f.live.motion.get(1).generation++};
function oldSkill(f,id,slot=1){
 const [resource,level,skillLevel,cost]=({15:[327,38,3,16],19:[543,200,7,50],20:[269,16,2,10],21:[341,38,3,16]})[id];
 const c={slot,generation:slot+7,resource,level},p={profile_id:`own-pet${id}-level${skillLevel}-v1`,skill:id,level:skillLevel,resource,pet_level:level,pet_generation:c.generation,mp_cost:cost,max_distance:8,cooldown_ms:5000,target:'monster'};
 Object.assign(f.w.pets['0:'+slot],c);
 f.old.sync({...f.state(),pet_target_capabilities:{casters:[{caster:c,profile:p,cooldown_until:0}]}});f.adapter.paint();
}
test('normal source dropdown, both pages, click/F keys and cancel select the exact current pet for owner only',()=>{
 const f=fixture(),before=copy(f.w);f.chosen=null;
 assert.equal(f.ui.sources.filter(s=>s.kind==='pet-skill').length,3);
 assert.equal(f.ui.sources.find(s=>s.kind==='pet-skill').label,'出战槽 1 · 宠物0 · 遮蔽术3级');
 f.bind(0,0);f.bind(10,1);f.bind(19,2);
 for(const [key,slot] of [['F1',1],['F10',2]]){f.key(key);assert.equal(f.pet.preview.caster.slot,slot);assert.deepEqual(copy(f.pet.preview.target),{kind:3,id:22,entry_generation:7});f.document.getElementById('pet-positive-cancel').onclick();assert.equal(f.pet.preview,null)}
 f.key('Tab');f.ui.slots[0].fire('click');assert.equal(f.pet.preview.caster.slot,0);assert.equal(f.old.preview,null);f.pet.cancel();
 assert.deepEqual(f.opens,[true,true,true]);assert.deepEqual(copy(f.w),before);assert.equal(f.posts.length,0);
});
test('storage remains version1 and twenty exact three-field bindings; restoration cannot restore a preview',()=>{
 const f=fixture();f.bind(19,2);f.key('F10');
 const raw=[...f.saved.values()][0],stored=JSON.parse(raw);assert.deepEqual(Object.keys(stored),['version','bindings']);assert.equal(stored.version,1);assert.equal(stored.bindings.length,20);assert.deepEqual(stored.bindings[19],binding(2));assert.doesNotMatch(raw,/generation|epoch|request|profile|target|mp|token/);
 const reload=fixture(f.saved);assert.deepEqual(copy(reload.ui.bindings[19]),binding(2));assert.equal(reload.pet.preview,null);assert.equal(reload.posts.length,0);
 f.w.skills=[];f.adapter.paint();assert.deepEqual(copy(f.ui.bindings[19]),binding(2));
 const absent=fixture(f.saved);absent.pet.sync({...absent.state(),pet_positive_capabilities:{casters:[]}});absent.adapter.paint();assert.deepEqual(copy(absent.ui.bindings[19]),binding(2));assert.equal(absent.ui.source(binding(2)),undefined);
});
test('current same-slot capability may replace stale preview; no fallback to another eligible caster',()=>{
 const f=fixture();f.bind(0,0);f.key('F1');const old=f.pet.preview;replacePet(f);f.w.pets['0:0'].name='新宠';f.key('F1');
 assert.notEqual(f.pet.preview,old);assert.equal(f.pet.preview.caster.generation,8);assert.equal(f.pet.preview.name,'新宠');assert.deepEqual(copy(f.ui.bindings[0]),binding(0));
 f.pet.cancel();delete f.w.pets['0:0'];f.key('F1');assert.equal(f.pet.preview,null);assert.equal(f.pet.selectedSlot,0);assert.deepEqual(copy(f.ui.bindings[0]),binding(0));assert.equal(f.posts.length,0);
});
test('missing, stale, incomplete or mismatched current capabilities never authorize the retained slot',()=>{
 const changes=[f=>f.live.ready=false,f=>f.live.epoch++,f=>f.live.generation++,f=>f.pet.world=copy(f.w),f=>f.window.gameplay.world=copy(f.w),f=>f.pet.snapshotReady=false,f=>f.w.pets_snapshot_complete=false,f=>f.w.skills_snapshot_complete=false,f=>delete f.w.pets['0:0'],f=>f.w.pets['0:0'].stats_current=false,f=>f.w.pets['0:0'].variant=1,f=>f.w.pets['0:0'].level=34,f=>f.w.pets['0:0'].resource=269,f=>f.w.pets['0:0'].generation++,f=>f.pet.sync({...f.state(),pet_positive_capabilities:{casters:[]}}),f=>f.pet.sync({...f.state(),pet_positive_capabilities:{casters:[f.cap.casters[0],f.cap.casters[0]]}}),f=>f.pet.sync({...f.state(),entry_generation:0})];
 for(const change of changes){const f=fixture();f.bind(0,0);change(f);f.adapter.paint();f.key('F1');assert.equal(f.pet.preview,null);assert.equal(f.old.preview,null);assert.deepEqual(copy(f.ui.bindings[0]),binding(0));assert.equal(f.posts.length,0)}
});
test('MP, owner effects, range, stationary motion, cooldown and shared operation gate remain in original panel',()=>{
 const changes=[f=>f.w.pets['0:0'].stats[11]=15,f=>f.w.skill_effects.complete=false,f=>f.w.skill_effects.effects=[{skill:18,effect:5}],f=>Object.assign(f.live.motion.get(1),{cell:[109,100],target:[109,100]}),f=>f.live.motion.get(0).target=[101,100],f=>f.live.pending.add(1),f=>f.w.combat={target:'4:9'},f=>f.pet.capabilities.casters[0].cooldown_until=5100,f=>f.shared='等待其它操作'];
 for(const change of changes){const f=fixture();f.bind(0,0);change(f);f.key('F1');assert.equal(f.pet.preview,null);assert.equal(f.posts.length,0)}
 const f=fixture();f.bind(0,0);f.bind(1,1);f.pet.capabilities.casters[0].cooldown_until=5100;f.key('F1');assert.equal(f.pet.preview,null);f.key('F2');assert.equal(f.pet.preview.caster.slot,1);assert.equal(f.w.player.stats[11],0);
});
test('panel-open and caster-selection lifecycle changes reject activation before preview',()=>{
 const changes=[f=>f.live.generation++,f=>f.live.epoch++,replacePet,f=>f.pet.sync(f.state()),f=>f.pet.sync({...f.state(),entry_generation:8}),f=>f.pet.world=copy(f.w),f=>f.window.petPositiveUI=new f.window.PetPositiveUI(f.view,f.document)];
 for(const change of changes)for(const at of ['open','caster']){
  const f=fixture();f.bind(0,0);
  if(at==='open')f.panel.open=()=>change(f);else{const select=f.pet.selectCaster.bind(f.pet);f.pet.selectCaster=value=>{const result=select(value);change(f);return result}}
  f.key('F1');assert.equal(f.pet.preview,null);assert.equal(f.old.preview,null);assert.equal(f.posts.length,0);
 }
});
test('last selection stage cannot switch caster or carry a preview across a fresh snapshot',()=>{
 for(const change of [f=>f.pet.selectedSlot=1,f=>f.pet.sync(f.state()),replacePet]){
  const f=fixture();f.bind(0,0);const select=f.pet.select.bind(f.pet);f.pet.select=()=>{change(f);return select()};
  f.key('F1');assert.equal(f.pet.preview,null);assert.equal(f.old.preview,null);assert.match(f.ui.note,/已变化/);assert.equal(f.posts.length,0);
 }
 const f=fixture();f.bind(0,0);const selectCaster=f.pet.selectCaster.bind(f.pet);f.pet.selectCaster=value=>{const selected=selectCaster(value);f.pet.selectedSlot=1;return selected};f.key('F1');assert.equal(f.pet.preview,null);assert.equal(f.posts.length,0);
});
test('pending and unconfirmed receipts retain shared lock across cancellation, sync and all other shortcuts',()=>{
 for(const status of ['pending','unconfirmed']){
  const f=fixture();oldSkill(f,20);f.bind(0,0);f.bind(1,1,20);assert.equal(f.ui.bind(2,{kind:'skill',id:1,caster:0}),true);
  const op={kind:'pet_positive',request_id:'pending18',skill:18,level:3,caster:caster(0),target:{kind:3,id:22,entry_generation:7},expected:{mp:60,cost:16,effect:5},status,mp_observed:false,result_observed:false,effect_observed:false,raw_result:null,epoch:3,started_ms:100.25,write_started_ms:100.5,cooldown_until:5100.5};
  assert.equal(f.pet.applyOperation(op),true);const flight=f.pet.flight;
  f.pet.cancel();f.key('F1');f.key('F2');f.key('F3');assert.equal(f.pet.flight,flight);assert.equal(f.pet.busy,true);assert.equal(f.pet.preview,null);assert.equal(f.old.preview,null);assert.equal(f.self.busy,false);assert.equal(start(f).raw,'');
  f.pet.sync(f.state());assert.equal(f.pet.busy,true);assert.equal(f.adapter.activate(binding(0)).ok,false);assert.equal(f.posts.length,0);
 }
});
test('all four existing pet skills still use their own target panel and mutually exclude pet18 previews',()=>{
 for(const id of [15,19,20,21]){
  const f=fixture();oldSkill(f,id);f.bind(0,0);f.bind(1,1,id);f.key('F1');const selected=f.pet.preview;f.key('F2');assert.equal(f.pet.preview,selected);assert.equal(f.old.preview,null);
  f.pet.cancel();f.key('F2');assert.equal(f.old.preview.profile.skill,id);assert.equal(f.old.preview.caster.slot,1);assert.equal(f.old.preview.target.kind,4);f.key('F1');assert.equal(f.pet.preview,null);assert.equal(f.old.preview.profile.skill,id);
  f.old.cancel();f.old.flight={request_id:'pending-old'};f.key('F1');assert.equal(f.pet.preview,null);f.old.cancel();f.key('F1');assert.equal(f.pet.preview,null);assert.equal(f.posts.length,0);
 }
});
test('quickbar-origin drag only copies bindings to either page and requires later explicit preview',()=>{
 const f=fixture(),before=copy(f.w);f.bind(0,0);const d=start(f);
 assert.equal(d.event.defaultPrevented,undefined);assert.equal(d.dataTransfer.effectAllowed,'copy');assert.deepEqual(JSON.parse(d.raw),{binding:binding(0),token:f.adapter.context().token});drop(f,19,d.dataTransfer);assert.deepEqual(copy(f.ui.bindings[19]),binding(0));assert.equal(f.pet.preview,null);
 f.key('F10');assert.equal(f.pet.preview.caster.slot,0);f.pet.cancel();assert.deepEqual(copy(f.w),before);assert.equal(f.posts.length,0);
});
test('dangling drag rejects pet replacement, recall, disconnect, new snapshot, entry, selection and pending lock',()=>{
 const changes=[replacePet,f=>delete f.w.pets['0:0'],f=>f.live.ready=false,f=>f.live.epoch++,f=>f.live.generation++,f=>f.pet.sync(f.state()),f=>f.pet.sync({...f.state(),entry_generation:8}),f=>f.pet.world=copy(f.w),f=>f.w.pets_snapshot_complete=false,f=>f.w.skills_snapshot_complete=false,f=>f.pet.capabilities.casters[0].profile.skill=15,f=>f.pet.selectCaster(1),f=>f.shared='操作未决',f=>f.pet.select(),f=>f.old.flight={request_id:'pending'},f=>f.pet.flight={request_id:'pending'},f=>f.panel.selected=true,f=>f.w.player.name='OTHER'];
 for(const change of changes){const f=fixture();f.bind(0,0);const d=start(f);assert.ok(d.raw);change(f);drop(f,10,d.dataTransfer);assert.equal(f.ui.bindings[10],null);assert.equal(f.adapter.petDrag,null);assert.equal(f.posts.length,0)}
 // A snapshot may arrive through the host paint hook during the drop gate.
 const f=fixture();f.bind(0,0);const d=start(f),paint=f.pet.paint.bind(f.pet);let changed=false;
 f.pet.paint=()=>{if(!changed){changed=true;f.pet.sync(f.state())}else paint()};drop(f,10,d.dataTransfer);assert.equal(f.ui.bindings[10],null);
});
test('ended, forged, duplicate and malformed drags cannot bind; source slot remains usable',()=>{
 const f=fixture();f.bind(0,0);const d=start(f);f.document.fire('dragend');assert.equal(f.ui.drop(1,d.raw),false);
 const again=start(f);assert.equal(f.ui.drop(1,again.raw),true);assert.equal(f.ui.drop(2,again.raw),false);
 for(const alter of [s=>s.replace('"id":18','"id":15,"id":18'),s=>s.replace('"caster":0','"caster":true'),s=>s.replace('"id":18','"id":18,"generation":7')]){const current=start(f);assert.equal(f.ui.drop(2,alter(current.raw)),false)}
 for(const b of [{...binding(0),caster:3},{...binding(0),caster:'0'},{...binding(0),id:17},{...binding(0),target:{kind:3,id:22}}]){assert.equal(f.ui.bind(2,b),false);assert.equal(f.adapter.activate(b).ok,false)}
 const raw=JSON.stringify({binding:binding(0),token:f.adapter.context().token});assert.equal(f.ui.drop(2,raw),false);assert.deepEqual(copy(f.ui.bindings[0]),binding(0));assert.equal(f.posts.length,0);
});
test('paint hooks may revisit the gate without recursion and still clear only stale previews',()=>{
 const f=fixture();f.bind(0,0);f.key('F1');replacePet(f);
 const paint=f.pet.paint.bind(f.pet);let count=0;const nested=[];f.pet.paint=()=>{count++;nested.push(f.adapter.gate());paint()};
 f.key('F1');assert.ok(count<10);assert.ok(nested.some(reason=>/同步/.test(reason)));assert.equal(f.pet.preview.caster.generation,8);const preview=f.pet.preview;f.key('F1');assert.equal(f.pet.preview,preview);assert.equal(f.posts.length,0);
});
test('input, repeat, IME and modifiers never activate pet18; destruction removes local handlers',()=>{
 const f=fixture();f.bind(0,0);
 for(const opts of [{target:{tagName:'INPUT'}},{repeat:true},{isComposing:true},{ctrlKey:true},{altKey:true},{shiftKey:true},{metaKey:true},{defaultPrevented:true}])f.key('F1',opts);
 assert.equal(f.pet.preview,null);assert.equal(f.posts.length,0);const d=start(f);f.adapter.destroy();assert.equal(f.adapter.petDrag,null);assert.equal(f.ui.drop(1,d.raw),false);assert.equal(f.document.events.get('keydown').size,0);assert.equal(f.document.events.get('dragend').size,0);assert.equal(f.document.events.get('dragstart').size,0);
});
for(const [name,fn] of tests){fn();console.log('ok - '+name)}console.log(tests.length+' pet positive quickbar tests passed; actual controllers, no transport');
