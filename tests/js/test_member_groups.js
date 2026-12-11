'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const MemberSelectionUI=require('../../web/member-selection-ui.js');
const source=fs.readFileSync(__dirname+'/../../web/member-selection-ui.js','utf8');
const defaults=[[0],[1],[2],[3],[0,1],[0,1,2],[1,2,3],[0,1,2,3]];
const key=identity=>'lrmm.member-groups.v1:'+encodeURIComponent(identity);
const actor=(slot,generation=slot+10)=>({slot,generation,label:`成员${slot}`});
const state=()=>({ready:true,epoch:5,entry_generation:7,identity:'["https://game.example",0,"角色甲"]',actors:[0,1,2,3].map(slot=>actor(slot))});
class Element {
 constructor(tag,document){this.tagName=tag.toUpperCase();this.ownerDocument=document;this.children=[];this.attributes={};this.parentElement=null}
 set innerHTML(value){throw Error('HTML parsing forbidden')}
 appendChild(node){node.parentElement=this;this.children.push(node);return node}
 replaceChildren(...nodes){this.children=[];nodes.forEach(node=>this.appendChild(node))}
 setAttribute(name,value){this.attributes[name]=String(value)}
 getAttribute(name){return this.attributes[name]??null}
}
function memory(){
 const values=new Map(),reads=[],writes=[];
 return {values,reads,writes,getItem(k){reads.push(k);return values.get(k)??null},setItem(k,v){writes.push([k,v]);values.set(k,v)}};
}
function fixture({current=state(),storage=memory(),UI=MemberSelectionUI,surface=true}={}){
 const listeners=new Map(),document={activeElement:null,createElement(tag){return new Element(tag,this)},addEventListener(type,fn){listeners.set(type,fn)},removeEventListener(type,fn){if(listeners.get(type)===fn)listeners.delete(type)}};
 const container=new Element('div',document),gameSurface=new Element('main',document),outside=new Element('button',document),changes=[];
 gameSurface.appendChild(container);document.activeElement=container;
 const f={current,storage,container,gameSurface,outside,document,listeners,changes};
 f.ui=new UI({container,context:()=>f.current,changed:value=>changes.push(value),gameSurface:surface?gameSurface:undefined,storage});
 f.key=(code,extra={})=>{
  const event={code,target:container,prevented:0,preventDefault(){this.prevented++;this.defaultPrevented=true},...extra};
  listeners.get('keydown')?.(event);return event;
 };
 return f;
}
const slots=ui=>ui.snapshot().actors.map(row=>row.slot);
let count=0;
function check(name,fn){fn();count++;console.log('PASS '+name)}
check('eight defaults restore strict actors; group 8 is explicit subset; legacy buttons remain fixed',()=>{
 const f=fixture();assert.equal(f.ui.groupButtons.length,8);assert.equal(f.ui.saveButtons.length,8);assert.equal(f.ui.checkboxes.length,4);
 for(let group=1;group<=8;group++){
  assert.equal(f.key(`Digit${group}`).prevented,1);assert.deepEqual(slots(f.ui),defaults[group-1]);
  assert.equal(f.ui.snapshot().mode,group<=4?'single':'subset');assert.equal(f.ui.groupButtons[group-1].getAttribute('aria-pressed'),'true');
 }
 assert.equal(f.key('Backquote').prevented,1);assert.equal(f.ui.snapshot().mode,'all');
 assert.ok(f.ui.groupButtons.every(button=>button.getAttribute('aria-pressed')==='false'));
 f.ui.choose(3);for(let group=1;group<=4;group++)f.ui.storeGroup(group);
 for(let group=1;group<=4;group++){f.ui.selectGroup(group);assert.deepEqual(slots(f.ui),[3]);f.ui.buttons[group].onclick();assert.deepEqual(slots(f.ui),[group-1])}
});
check('checkboxes construct all sixteen subsets and visible save controls preserve empty groups',()=>{
 const f=fixture();
 for(let mask=0;mask<16;mask++){
  f.ui.choose('all');
  for(let slot=0;slot<4;slot++)if(!(mask&(1<<slot)))f.ui.checkboxes[slot].onchange();
  const expected=[0,1,2,3].filter(slot=>mask&(1<<slot));assert.deepEqual(slots(f.ui),expected);
  assert.deepEqual(f.ui.checkboxes.map(input=>input.checked),[0,1,2,3].map(slot=>expected.includes(slot)));
  f.ui.saveButtons[4].onclick();f.ui.choose('all');f.ui.groupButtons[4].onclick();assert.deepEqual(slots(f.ui),expected);
  assert.equal(f.ui.snapshot().mode,expected.length===0?'none':expected.length===1?'single':'subset');
 }
 f.ui.selectGroup(8);f.ui.choose(0);f.ui.storeGroup(8);f.ui.selectGroup(8);assert.deepEqual(slots(f.ui),[0]);
 f.key('Backquote');assert.equal(f.ui.snapshot().mode,'all');assert.deepEqual(slots(f.ui),[0,1,2,3]);
});
check('explicit group freezes its available identities and never expands like all',()=>{
 const f=fixture({current:{...state(),actors:[actor(0),actor(1)]}});
 f.ui.selectGroup(8);assert.deepEqual(slots(f.ui),[0,1]);assert.equal(f.ui.snapshot().mode,'subset');assert.match(f.ui.status.textContent,/缺席成员：宠物2、宠物3/);
 f.current.actors.push(actor(2));assert.deepEqual(slots(f.ui),[0,1]);
 f.ui.selectGroup(8);assert.deepEqual(slots(f.ui),[0,1,2]);
 f.ui.choose('all');f.current.actors.push(actor(3));assert.deepEqual(slots(f.ui),[0,1,2,3]);assert.equal(f.ui.snapshot().mode,'all');
});
check('any selected removal or generation change clears whole group; templates resolve only on explicit restore',()=>{
 for(const change of [f=>f.current.actors.splice(1,1),f=>f.current.actors[1].generation++]){
  const f=fixture();f.ui.selectGroup(6);const before=f.ui.snapshot();change(f);
  assert.equal(f.ui.snapshot().mode,'none');assert.deepEqual(slots(f.ui),[]);assert.ok(f.ui.snapshot().revision>before.revision);
  f.current.actors=[actor(0),actor(1,99),actor(2),actor(3)];assert.equal(f.ui.snapshot().mode,'none');
  f.ui.selectGroup(6);assert.deepEqual(f.ui.snapshot().actors,[{slot:0,generation:10},{slot:1,generation:99},{slot:2,generation:12}]);
 }
 const f=fixture();f.ui.selectGroup(5);f.current.actors[3].generation++;assert.deepEqual(slots(f.ui),[0,1]);
});
check('missing and empty groups never become dynamic all or resurrect after roster recovery',()=>{
 const f=fixture({current:{...state(),actors:[actor(0)]}});
 f.ui.selectGroup(7);assert.equal(f.ui.snapshot().mode,'none');assert.match(f.ui.status.textContent,/缺席成员/);
 f.ui.storeGroup(1);f.current.actors.push(actor(1));assert.equal(f.ui.snapshot().mode,'none');
 f.ui.selectGroup(1);assert.equal(f.ui.snapshot().mode,'none');assert.doesNotMatch(f.ui.status.textContent,/缺席成员/);
 f.ui.selectGroup(7);assert.deepEqual(slots(f.ui),[1]);assert.equal(f.ui.snapshot().mode,'single');
});
check('readiness revokes selection permanently for same entry while stored groups survive',()=>{
 const f=fixture();f.ui.choose(2);f.ui.storeGroup(1);f.ui.selectGroup(6);f.current.ready=false;
 assert.equal(f.ui.snapshot().mode,'none');
 assert.ok([...f.ui.buttons,...f.ui.groupButtons,...f.ui.saveButtons,...f.ui.checkboxes].every(node=>node.disabled));
 const writes=f.storage.writes.length;f.ui.selectGroup(1);f.ui.storeGroup(1);f.ui.toggle(0);assert.equal(f.key('Digit1',{ctrlKey:true}).prevented,0);assert.equal(f.storage.writes.length,writes);
 f.current.ready=true;assert.equal(f.ui.snapshot().mode,'none');f.ui.selectGroup(1);assert.deepEqual(slots(f.ui),[2]);
 f.current.entry_generation++;assert.equal(f.ui.snapshot().mode,'all');f.ui.selectGroup(1);assert.deepEqual(slots(f.ui),[2]);
});
check('versioned role preferences persist only slot templates and loading does not restore selection',()=>{
 const f=fixture();f.ui.choose(2);f.ui.storeGroup(1);
 const saved=JSON.parse(f.storage.values.get(key(f.current.identity)));
 assert.deepEqual(Object.keys(saved),['version','groups']);assert.equal(saved.version,1);assert.deepEqual(saved.groups[0],[2]);
 assert.doesNotMatch(JSON.stringify(saved),/generation|epoch|revision|actor|request/);
 const g=fixture({storage:f.storage});assert.equal(g.ui.snapshot().mode,'all');assert.deepEqual(slots(g.ui),[0,1,2,3]);assert.equal(f.storage.writes.length,1);
 g.ui.selectGroup(1);assert.deepEqual(slots(g.ui),[2]);
 const first=g.current.identity;g.current.identity='["https://game.example",1,"角色乙"]';g.ui.sync();assert.equal(g.ui.snapshot().mode,'none');
 g.ui.selectGroup(1);assert.deepEqual(slots(g.ui),[0]);g.ui.choose(3);g.ui.storeGroup(1);
 g.current.identity=first;g.ui.sync();assert.equal(g.ui.snapshot().mode,'none');g.ui.selectGroup(1);assert.deepEqual(slots(g.ui),[2]);
 assert.equal(f.storage.values.size,2);
 for(const identity of ['["https://other.example",0,"角色甲"]','["https://game.example",1,"角色甲"]']){
  g.current.identity=identity;g.ui.selectGroup(1);assert.deepEqual(slots(g.ui),[0]);
 }
});
check('absent identity never reads or writes unbound storage; its templates remain in memory',()=>{
 for(const identity of [undefined,'',null,42]){
  const f=fixture({current:{...state(),identity}});f.ui.choose(3);f.ui.storeGroup(1);f.ui.selectGroup(1);
  assert.deepEqual(slots(f.ui),[3]);assert.equal(f.storage.reads.length,0);assert.equal(f.storage.writes.length,0);assert.match(f.ui.status.textContent,/未绑定角色/);
 }
});
check('temporary unbound refresh and storage failures preserve per-role in-memory templates',()=>{
 const storage={getItem(){return null},setItem(){throw Error('quota')}};
 const f=fixture({storage}),identity=f.current.identity;
 f.ui.choose(3);f.ui.storeGroup(1);f.current={...f.current,ready:false,identity:undefined};f.ui.sync();
 f.current={...f.current,ready:true,identity};assert.equal(f.ui.snapshot().mode,'none');f.ui.selectGroup(1);assert.deepEqual(slots(f.ui),[3]);
 f.current.identity='other-role';f.ui.selectGroup(1);assert.deepEqual(slots(f.ui),[0]);f.ui.choose(2);f.ui.storeGroup(1);
 f.current.identity=identity;f.ui.selectGroup(1);assert.deepEqual(slots(f.ui),[3]);assert.match(f.ui.status.textContent,/保存失败/);
});
check('malformed, oversized, duplicate and invalid preferences safely retain all defaults',()=>{
 const payloads=['{','null','[]',' '.repeat(1025),JSON.stringify({version:2,groups:defaults}),JSON.stringify({version:1,groups:defaults,extra:1}),JSON.stringify({version:1,groups:defaults.slice(1)}),JSON.stringify({version:1,groups:[...defaults,[]]}),'{"version":1,"version":1,"groups":'+JSON.stringify(defaults)+'}','{"version":1,"\\u0076ersion":1,"groups":'+JSON.stringify(defaults)+'}'];
 for(const invalid of [null,{},[4],[-1],[true],['1'],[1,1],[0.5],[0,1,2,3,0]])payloads.push(JSON.stringify({version:1,groups:[invalid,...defaults.slice(1)]}));
 for(const raw of payloads){
  const storage=memory();storage.values.set(key(state().identity),raw);const f=fixture({storage});assert.match(f.ui.status.textContent,/读取失败/);
  for(let group=1;group<=8;group++){f.ui.selectGroup(group);assert.deepEqual(slots(f.ui),defaults[group-1])}
  assert.equal(storage.writes.length,0);
 }
});
check('storage unavailable, throwing getter/read/write are nonfatal with visible save failure',()=>{
 for(const storage of [null,{getItem(){throw Error('read')},setItem(){throw Error('quota')}},{getItem(){return null},setItem(){throw Error('quota')}}]){
  const f=fixture({storage});f.ui.choose(3);f.ui.storeGroup(1);assert.match(f.ui.status.textContent,/保存失败/);f.ui.selectGroup(1);assert.deepEqual(slots(f.ui),[3]);
 }
 const window={};Object.defineProperty(window,'localStorage',{get(){throw Error('denied')}});vm.runInNewContext(source,{window});
 const f=fixture({UI:window.MemberSelectionUI}); // Explicit injection remains usable despite inaccessible global.
 f.ui.choose(2);f.ui.storeGroup(1);assert.equal(f.storage.writes.length,1);
 const document=f.document,container=new Element('div',document);
 const ui=new window.MemberSelectionUI({container,context:state});ui.choose(2);ui.storeGroup(1);assert.match(ui.status.textContent,/保存失败/);
});
check('Ctrl digit saves only scoped game focus and never consumes browser shortcuts elsewhere',()=>{
 const f=fixture();f.ui.choose(3);
 for(let group=1;group<=8;group++)assert.equal(f.key(`Digit${group}`,{ctrlKey:true}).prevented,1);
 for(let group=1;group<=8;group++){f.ui.selectGroup(group);assert.deepEqual(slots(f.ui),[3])}
 const writes=f.storage.writes.length;
 assert.equal(f.key('Digit1',{ctrlKey:true,target:f.outside}).prevented,0);
 f.document.activeElement=f.outside;assert.equal(f.key('Digit1',{ctrlKey:true}).prevented,0);f.document.activeElement=f.container;
 assert.equal(f.key('Backquote',{ctrlKey:true}).prevented,0);assert.equal(f.storage.writes.length,writes);
 const g=fixture({surface:false});assert.equal(g.key('Digit1',{ctrlKey:true}).prevented,0);g.ui.saveButtons[0].onclick();assert.equal(g.storage.writes.length,1);
});
check('input, ancestor, IME, repeat, consumed and other modifier gates cover save and restore',()=>{
 const f=fixture(),before=f.ui.snapshot();
 const input=new Element('input',f.document);f.gameSurface.appendChild(input);
 const edit=new Element('div',f.document),child=new Element('span',f.document);edit.setAttribute('contenteditable','plaintext-only');edit.appendChild(child);f.gameSurface.appendChild(edit);
 for(const ctrlKey of [false,true]){
  for(const extra of [{target:input},{target:child},{composedPath:()=>[child,edit]},{repeat:true},{isComposing:true},{keyCode:229},{defaultPrevented:true},{altKey:true},{shiftKey:true},{metaKey:true}])assert.equal(f.key('Digit6',{ctrlKey,...extra}).prevented,0);
  f.document.activeElement=input;assert.equal(f.key('Digit6',{ctrlKey}).prevented,0);f.document.activeElement=f.container;
  for(const code of ['Digit0','Digit9','Numpad1','Numpad8','',undefined])assert.equal(f.key(code,{ctrlKey,key:'1'}).prevented,0);
 }
 assert.deepEqual(f.ui.snapshot(),before);assert.equal(f.storage.writes.length,0);
});
check('snapshots and callbacks cannot mutate frozen actors or template preferences; revision revokes stale intents',()=>{
 const f=fixture();f.ui.selectGroup(6);const intent=f.ui.snapshot();
 intent.actors[0].generation=999;intent.actors.push({slot:3,generation:13});f.changes.at(-1).actors.length=0;
 assert.deepEqual(slots(f.ui),[0,1,2]);assert.equal(f.ui.snapshot().actors[0].generation,10);
 const revision=f.ui.snapshot().revision;f.ui.toggle(0);assert.ok(f.ui.snapshot().revision>revision);assert.deepEqual(slots(f.ui),[1,2]);
 f.ui.storeGroup(4);const returned=f.ui.selectGroup(4);returned.actors.length=0;f.ui.selectGroup(4);assert.deepEqual(slots(f.ui),[1,2]);
 const before=f.ui.snapshot();for(const group of [0,9,true,'1',null,{},1.2]){assert.deepEqual(f.ui.selectGroup(group),before);assert.deepEqual(f.ui.storeGroup(group),before)}
 for(const slot of [4,-1,true,'1',null,{}])assert.deepEqual(f.ui.toggle(slot),before);
});
check('all local controls, saves and restores perform zero network/business work and leave unrelated state intact',()=>{
 let calls=0;const forbidden=()=>{calls++;throw Error('network forbidden')},window={fetch:forbidden,XMLHttpRequest:forbidden,WebSocket:forbidden};
 vm.runInNewContext(source,{window,fetch:forbidden,XMLHttpRequest:forbidden,WebSocket:forbidden});
 const f=fixture({UI:window.MemberSelectionUI}),unrelated={caster:2,detail:3,pending:[1]},before=JSON.stringify(unrelated);
 for(let group=1;group<=8;group++){f.key(`Digit${group}`);f.key(`Digit${group}`,{ctrlKey:true});f.ui.groupButtons[group-1].onclick();f.ui.saveButtons[group-1].onclick()}
 for(const input of f.ui.checkboxes)input.onchange();for(const button of f.ui.buttons)button.onclick();
 assert.equal(calls,0);assert.equal(JSON.stringify(unrelated),before);assert.equal(f.document.activeElement,f.container);assert.doesNotMatch(source,/\b(fetch|XMLHttpRequest|WebSocket)\b|\/api\//);
});
check('destroy disables every new control and keeps snapshot stable',()=>{
 const f=fixture();f.ui.selectGroup(6);const before=f.ui.snapshot(),writes=f.storage.writes.length;f.ui.destroy();
 assert.equal(f.listeners.size,0);assert.ok([...f.ui.buttons,...f.ui.groupButtons,...f.ui.saveButtons].every(node=>node.disabled&&node.onclick===null));
 assert.ok(f.ui.checkboxes.every(node=>node.disabled&&node.onchange===null));assert.deepEqual(f.ui.toggle(0),before);assert.deepEqual(f.ui.selectGroup(1),before);assert.deepEqual(f.ui.storeGroup(1),before);assert.equal(f.storage.writes.length,writes);
});
(async()=>{
 global.window={};global.document={getElementById:()=>({checked:true})};require('../../web/gameplay-ui.js');
 const f=fixture();window.memberSelectionUI=f.ui;
 const gameplay=Object.create(window.GameplayUI.prototype),sent=[];
 // This dispatch-only fixture has no rendering assets or DOM; keep attack and selection checks real.
 gameplay.paint=()=>{};
 Object.assign(gameplay,{world:{player:{entity_id:22,hp:100,status:0},entities:{'4:9':{kind:4,id:9,resource:2,entry_generation:3,hp:100,status:0}},pets:Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{storage:0,slot,generation:slot+11,resource:543+slot,variant:0,hp:100,status:0}]))},selected:'4:9',generation:0,v:{live:{epoch:5,generation:3,ready:true}},note:()=>{}});
 gameplay.post=async(path,body)=>{sent.push({path,body})};f.ui.selectGroup(5);await gameplay.attack();assert.deepEqual(sent.map(call=>call.body.actor),[3,0]);
 sent.length=0;f.ui.selectGroup(6);gameplay.post=async(path,body)=>{sent.push({path,body});f.ui.toggle(0)};
 await assert.rejects(()=>gameplay.attack(),/参战选择已变化/);assert.deepEqual(sent.map(call=>call.body.actor),[3]);
 sent.length=0;f.ui.selectGroup(6);gameplay.post=async(path,body)=>{sent.push({path,body});f.current.actors[1].generation++};
 await assert.rejects(()=>gameplay.attack(),/参战选择已变化/);assert.deepEqual(sent.map(call=>call.body.actor),[3]);assert.equal(f.ui.snapshot().mode,'none');
 count++;console.log('PASS actual ordinary-attack dispatch consumes subset actors and cancels unsent members on UI revision or generation change (mocked transport)');
 console.log(`T1030 member groups UI: ${count} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
