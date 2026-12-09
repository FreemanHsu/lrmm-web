'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
// Reuse the small event DOM used by test_quickbar_ui; run all three real modules.
class Node {
 constructor(tag,doc){this.tagName=tag.toUpperCase();this.ownerDocument=doc;this.children=[];this.events=new Map();this.attrs={};this.value='';this.textContent='';this.disabled=false}
 setAttribute(k,v){this.attrs[k]=v}
 appendChild(n){this.children.push(n);return n}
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
 const pet=new window.PetTargetUI(view);window.petTargetUI=pet;
 pet.sync({epoch:3,ready:true,last_event_id:5,pet_target_capabilities:cap,world:w});
 const adapter=new window.QuickbarIntegration(view,document.createElement('section')),ui=adapter.ui;
 const bind=(index,slot)=>{ui.sourceSelect.value='pet-skill:20:'+slot;ui.sourceSelect.fire('change');ui.targetSelect.value=String(index);ui.targetSelect.fire('change');ui.bindButton.fire('click');assert.deepEqual(copy(ui.bindings[index]),petBinding(slot))};
 return {document,w,cap,live,view,window,pet,adapter,ui,saved,posts,opens,panel,self,bind,key:key=>document.fire('keydown',{key,target:{tagName:'BODY'}}),set chosen(v){chosen=v},set shared(v){shared=v}};
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('normal dropdown, both pages and click resolve the exact current caster without POST',()=>{
 const f=fixture(),before=copy(f.w);
 assert.equal(f.ui.sources.filter(s=>s.kind==='pet-skill').length,3);
 assert.equal(f.ui.sources.find(s=>s.kind==='pet-skill').label,'出战槽 1 · 宠物0 · 虚弱术2级');
 f.bind(0,0);f.bind(10,1);f.bind(19,2);
 f.key('F1');assert.equal(f.pet.preview.caster.slot,1);f.pet.cancel();
 f.key('F10');assert.equal(f.pet.preview.caster.slot,2);f.pet.cancel();
 f.key('Tab');f.ui.slots[0].fire('click');assert.equal(f.pet.preview.caster.slot,0);
 assert.deepEqual(f.opens,[true,true,true]);assert.deepEqual(copy(f.w),before);assert.equal(f.posts.length,0);
 const raw=[...f.saved.values()][0];assert.doesNotMatch(raw,/generation|epoch|profile|target/);
 const reload=fixture(f.saved);assert.deepEqual(copy(reload.ui.bindings[19]),petBinding(2));assert.equal(reload.pet.preview,null);
});
test('unknown target opens normal panel and asks for selection; no invented target',()=>{
 const f=fixture();f.bind(0,2);f.chosen=null;f.key('F1');assert.deepEqual(f.opens,[true]);assert.equal(f.pet.selectedSlot,2);assert.equal(f.pet.preview,null);assert.match(f.ui.note,/选择.*怪物/);assert.equal(f.posts.length,0);
});
test('current generation replaces stale preview, same slot stays bound and old preview cannot revive',()=>{
 const f=fixture();f.bind(0,0);f.key('F1');const old=f.pet.preview;
 const p=f.w.pets['0:0'];p.generation++;p.name='新宠';f.pet.capabilities.casters[0].caster.generation++;f.pet.capabilities.casters[0].profile.pet_generation++;f.live.motion.get(1).generation++;
 assert.equal(f.pet.previewValid(),false);f.key('F1');assert.notEqual(f.pet.preview,old);assert.equal(f.pet.preview.caster.generation,p.generation);assert.equal(f.pet.preview.name,'新宠');assert.deepEqual(copy(f.ui.bindings[0]),petBinding(0));assert.equal(f.posts.length,0);
});
test('owner zero namespace, owner cooldown and owner skill pruning never consume pet binding',()=>{
 const f=fixture();f.bind(0,0);assert.equal(f.ui.bind(1,{kind:'skill',id:1,caster:0}),true);f.ui.page=0;f.ui.paint();
 f.key('F1');assert.equal(f.self.busy,false);assert.equal(f.pet.preview.caster.slot,0);f.pet.cancel();f.key('F2');assert.equal(f.self.busy,true);assert.equal(f.pet.preview,null);
 f.self.busy=false;f.w.skills=[];f.adapter.paint();assert.equal(f.ui.bindings[1],null);assert.deepEqual(copy(f.ui.bindings[0]),petBinding(0));f.key('F1');assert.ok(f.pet.preview);assert.equal(f.posts.length,0);
});
test('cooldown stays per pet; shared lock and in-flight selection cannot be replaced',()=>{
 const f=fixture();f.bind(0,0);f.bind(1,1);f.pet.capabilities.casters[0].cooldown_until=5100;
 f.key('F1');assert.equal(f.pet.preview,null);assert.match(f.ui.note,/此宠.*等待/);f.key('F2');assert.equal(f.pet.preview.caster.slot,1);
 f.key('F1');assert.equal(f.pet.preview.caster.slot,1);f.pet.cancel();f.shared='其它操作未决';f.key('F2');assert.equal(f.pet.preview,null);
 f.shared='';f.pet.flight={request_id:'pending'};f.key('F2');assert.equal(f.pet.preview,null);assert.equal(f.posts.length,0);
});
test('offline, absent, incomplete and ineligible pets preserve unavailable binding without slot substitution',()=>{
 for(const change of [f=>f.live.ready=false,f=>delete f.w.pets['0:1'],f=>f.w.pets_snapshot_complete=false,f=>f.w.pets['0:1'].level=15,f=>f.pet.capabilities={casters:[]},f=>f.w.pets['0:1'].stats_current=false]){
  const f=fixture();f.bind(0,1);change(f);f.adapter.paint();f.key('F1');assert.equal(f.pet.preview,null);assert.deepEqual(copy(f.ui.bindings[0]),petBinding(1));assert.match(f.ui.slots[0].textContent,/暂不可用/);assert.equal(f.posts.length,0);
 }
});
test('late epoch, stale PetTarget world, and character-specific storage fail closed',()=>{
 const f=fixture();f.bind(0,0);f.live.generation++;f.key('F1');assert.equal(f.pet.preview,null);f.key('F1');assert.equal(f.pet.preview,null);
 const g=fixture();g.bind(0,0);g.panel.open=()=>g.live.generation++;g.key('F1');assert.equal(g.pet.preview,null);
 const h=fixture();h.bind(0,0);h.pet.world=copy(h.w);h.key('F1');assert.equal(h.pet.preview,null);
 const j=fixture();j.bind(0,0);j.w.player.name='OTHER';j.key('F1');assert.equal(j.ui.bindings[0],null);assert.equal(j.pet.preview,null);
});
test('strict pet payloads reject types, unknown skills, extra fields, duplicate keys and pollution',()=>{
 const f=fixture();f.bind(0,0);const token=f.adapter.context().token;
 const malformed=[{...petBinding(0),caster:true},{...petBinding(0),caster:'0'},{...petBinding(0),caster:3},{...petBinding(0),id:21},{...petBinding(0),kind:'skill',caster:1},{...petBinding(0),generation:7}];
 for(const b of malformed){assert.equal(f.ui.bind(1,b),false);assert.equal(f.adapter.activate(b).ok,false);assert.equal(f.ui.drop(1,JSON.stringify({binding:b,token})),false)}
 const payload=JSON.stringify({binding:petBinding(0),token});
 for(const raw of [payload.replace('"id":20','"id":21,"id":20'),payload.replace('"caster":0','"caster":1,"\\u0063aster":0'),payload.replace('"id":20','"id":20,"__proto__":{}')])assert.equal(f.ui.drop(1,raw),false);
 for(const b of malformed){const bindings=Array(20).fill(null);bindings[0]=b;const saved=new Map([[ [...f.saved.keys()][0],JSON.stringify({version:1,bindings})]]);assert.equal(fixture(saved).ui.bindings.every(b=>b===null),true)}
 const old=fixture();assert.equal(old.ui.bind(0,{kind:'skill',id:1,caster:0}),true);assert.deepEqual(copy(fixture(old.saved).ui.bindings[0]),{kind:'skill',id:1,caster:0});assert.equal(f.posts.length,0);
});
for(const [name,fn] of tests){fn();console.log('ok - '+name)}console.log(tests.length+' pet target quickbar tests passed; no transport');
