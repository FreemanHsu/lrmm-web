'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const MemberSelectionUI=require('../../web/member-selection-ui.js');
const source=fs.readFileSync(__dirname+'/../../web/member-selection-ui.js','utf8');
const clone=value=>JSON.parse(JSON.stringify(value));
class Element {
 constructor(tag,document){this.tagName=tag.toUpperCase();this.ownerDocument=document;this.children=[];this.attributes={};this.textContent='';this.disabled=false;this.parentElement=null}
 write(){this.ownerDocument.writes=(this.ownerDocument.writes||0)+1}
 set textContent(value){this.write();this._textContent=value}
 get textContent(){return this._textContent}
 set disabled(value){this.write();this._disabled=value}
 get disabled(){return this._disabled}
 set innerHTML(value){throw Error('HTML parsing forbidden')}
 appendChild(node){this.write();node.parentElement=this;this.children.push(node);return node}
 replaceChildren(...nodes){this.write();this.children=[];nodes.forEach(node=>this.appendChild(node))}
 setAttribute(name,value){this.write();this.attributes[name]=String(value)}
 getAttribute(name){return this.attributes[name]??null}
}
const actor=(slot,generation=slot+10)=>({slot,generation,label:`成员${slot}`});
const state=()=>({ready:true,epoch:5,entry_generation:7,actors:[actor(0),actor(1),actor(3)]});
function fixture(initial=state(),UI=MemberSelectionUI){
 const listeners=new Map(),document={activeElement:null,createElement(tag){return new Element(tag,this)},addEventListener(type,fn){listeners.set(type,fn)},removeEventListener(type,fn){if(listeners.get(type)===fn)listeners.delete(type)}};
 const container=new Element('div',document),changes=[];
 const f={current:initial,container,document,listeners,changes};
 f.ui=new UI({container,context:()=>f.current,changed:snapshot=>changes.push(snapshot)});
 f.key=(code,extra={})=>{
  const event={code,target:container,prevented:0,preventDefault(){this.prevented++;this.defaultPrevented=true},...extra};
  listeners.get('keydown')?.(event);return event;
 };
 return f;
}
let groups=0;
function check(name,fn){fn();groups++;console.log('PASS '+name)}
check('CommonJS/browser global and exact five accessible local controls',()=>{
 const window={};vm.runInNewContext(source,{window});assert.equal(typeof window.MemberSelectionUI,'function');
 const f=fixture();assert.equal(f.ui.buttons.length,5);assert.equal(f.ui.heading.textContent,'移动与普通攻击成员');
 assert.equal(f.ui.status.getAttribute('role'),'status');assert.equal(f.ui.status.getAttribute('aria-live'),'polite');
 assert.equal(f.container.children[0],f.ui.panel);assert.equal(f.ui.buttons[0].getAttribute('aria-pressed'),'true');
 assert.equal(f.ui.buttons[3].disabled,true);
 for(const button of f.ui.buttons)assert.equal(button.type,'button');
 assert.match(f.ui.help.textContent,/暂不支持自定义组/);
 assert.deepEqual(f.ui.snapshot(),{mode:'all',epoch:5,entry_generation:7,revision:1,actors:[{slot:0,generation:10},{slot:1,generation:11},{slot:3,generation:13}]});
});
check('all follows sparse current roster; normalized order does not notify',()=>{
 const f=fixture(),revision=f.ui.snapshot().revision;
 f.current.actors.reverse();f.ui.sync();assert.equal(f.ui.snapshot().revision,revision);assert.equal(f.changes.length,1);
 f.current.actors=[actor(0),actor(2,20)];assert.deepEqual(f.ui.snapshot().actors,[{slot:0,generation:10},{slot:2,generation:20}]);
 assert.equal(f.ui.snapshot().mode,'all');assert.equal(f.ui.buttons[2].disabled,true);assert.equal(f.ui.buttons[3].disabled,false);
});
check('button and code mappings select movement slots 0..3, backquote all',()=>{
 const f=fixture({...state(),actors:[0,1,2,3].map(slot=>actor(slot))});
 for(let slot=0;slot<4;slot++){
  f.ui.buttons[slot+1].onclick();assert.deepEqual(f.ui.snapshot().actors,[{slot,generation:slot+10}]);
  f.ui.choose('all');assert.equal(f.key(`Digit${slot+1}`).prevented,1);assert.deepEqual(f.ui.snapshot().actors,[{slot,generation:slot+10}]);
  assert.equal(f.ui.buttons[slot+1].getAttribute('aria-pressed'),'true');assert.equal(f.ui.buttons[0].getAttribute('aria-pressed'),'false');
 }
 assert.equal(f.key('Backquote').prevented,1);assert.equal(f.ui.snapshot().mode,'all');
});
check('single follows exact identity only; removal/replacement leaves none until explicit choice',()=>{
 for(const change of [f=>f.current.actors=f.current.actors.filter(row=>row.slot!==1),f=>f.current.actors[1].generation++]){
  const f=fixture();f.ui.choose(1);change(f);assert.equal(f.ui.snapshot().mode,'none');assert.deepEqual(f.ui.snapshot().actors,[]);
  f.current.actors=[actor(0),actor(1,50)];f.ui.sync();assert.equal(f.ui.snapshot().mode,'none');
  f.ui.choose(1);assert.deepEqual(f.ui.snapshot().actors,[{slot:1,generation:50}]);
 }
 const f=fixture();f.ui.choose(1);f.current.actors.push(actor(2));assert.equal(f.ui.snapshot().mode,'single');assert.deepEqual(f.ui.snapshot().actors,[{slot:1,generation:11}]);
});
check('empty slot key clears selection, disabled button does not; none never falls back to all',()=>{
 const f=fixture();f.ui.buttons[3].onclick();assert.equal(f.ui.snapshot().mode,'all');
 assert.equal(f.key('Digit3').prevented,1);assert.equal(f.ui.snapshot().mode,'none');assert.deepEqual(f.ui.snapshot().actors,[]);
 const revision=f.ui.snapshot().revision;f.key('Digit3');assert.equal(f.ui.snapshot().revision,revision);
 f.current.actors.push(actor(2));assert.equal(f.ui.snapshot().mode,'none');assert.match(f.ui.status.textContent,/不发起移动或普通攻击/);
});
check('readiness disables inputs; same-entry recovery stays none; new ready epoch/entry defaults all',()=>{
 for(const field of ['epoch','entry_generation']){
  const f=fixture();f.ui.choose(1);f.current.ready=false;assert.equal(f.ui.snapshot().mode,'none');
  assert.ok(f.ui.buttons.every(button=>button.disabled));assert.equal(f.key('Digit1').prevented,0);
  f.ui.choose('all');assert.equal(f.ui.snapshot().mode,'none');f.current.ready=true;assert.equal(f.ui.snapshot().mode,'none');
  f.ui.choose(1);f.current.ready=false;f.current[field]++;f.ui.sync();f.current.ready=true;assert.equal(f.ui.snapshot().mode,'all');
 }
 const f=fixture({...state(),ready:false});assert.equal(f.ui.snapshot().mode,'none');f.current.ready=true;assert.equal(f.ui.snapshot().mode,'all');
});
check('repeat selections and snapshots do not notify; callbacks see current independent snapshot',()=>{
 const f=fixture();f.ui.sync();f.ui.snapshot();f.ui.choose('all');assert.equal(f.changes.length,1);
 f.ui.choose(0);const revision=f.ui.snapshot().revision;f.ui.choose(0);f.key('Digit1');assert.equal(f.changes.length,2);assert.equal(f.ui.snapshot().revision,revision);
 f.ui.changed=snapshot=>{assert.deepEqual(snapshot,f.ui.snapshot());snapshot.actors.length=0};f.ui.choose(1);assert.equal(f.ui.snapshot().actors.length,1);
 f.current.actors[1].label='新名称';f.ui.sync();assert.match(f.ui.status.textContent,/新名称/);
});
check('context input and every snapshot/callback/return are isolated',()=>{
 const input=state(),before=clone(input),f=fixture(input),first=f.ui.snapshot();f.ui.choose(1);
 assert.deepEqual(input,before);first.actors[0].generation=999;first.mode='none';f.changes[0].actors.length=0;
 const returned=f.ui.choose(1);returned.actors[0].slot=3;returned.epoch=999;
 assert.deepEqual(f.ui.snapshot().actors,[{slot:1,generation:11}]);assert.equal(f.ui.snapshot().epoch,5);
 input.actors[1].generation=22;assert.equal(f.ui.snapshot().mode,'none');
});
check('unchanged sync/snapshot/selection write no DOM; initial and real changes still paint',()=>{
 const f=fixture();assert.ok(f.document.writes>0);assert.match(f.ui.status.textContent,/全选/);
 const unchanged=()=>{
  const writes=f.document.writes,notifications=f.changes.length;
  for(let frame=0;frame<60;frame++){f.ui.sync();f.ui.snapshot()}
  assert.equal(f.document.writes,writes);assert.equal(f.changes.length,notifications);
 };
 unchanged();f.current=clone(f.current);f.current.actors.reverse();unchanged();
 let writes=f.document.writes;f.ui.choose('all');assert.equal(f.document.writes,writes);
 f.ui.choose(1);assert.ok(f.document.writes>writes);assert.match(f.ui.status.textContent,/宠物1/);unchanged();
 writes=f.document.writes;f.ui.choose(1);assert.equal(f.document.writes,writes);
 f.current.actors.find(row=>row.slot===1).label='新标签';f.ui.sync();assert.ok(f.document.writes>writes);assert.match(f.ui.status.textContent,/新标签/);unchanged();
 writes=f.document.writes;f.current.ready=false;f.ui.sync();assert.ok(f.document.writes>writes);assert.ok(f.ui.buttons.every(button=>button.disabled));unchanged();
});
check('focus guards include form controls, editing ancestors, active element and composed path',()=>{
 const f=fixture(),document=f.document;
 for(const tag of ['input','textarea','select']){
  const target=new Element(tag,document);const before=f.ui.snapshot();assert.equal(f.key('Digit1',{target}).prevented,0);assert.deepEqual(f.ui.snapshot(),before);
  document.activeElement=target;assert.equal(f.key('Digit1').prevented,0);document.activeElement=null;
 }
 for(const attr of ['', 'true','plaintext-only']){
  const parent=new Element('div',document),child=new Element('span',document);parent.setAttribute('contenteditable',attr);parent.appendChild(child);
  assert.equal(f.key('Digit1',{target:child}).prevented,0);
  assert.equal(f.key('Digit1',{composedPath:()=>[child,parent]}).prevented,0);
 }
 assert.equal(f.key('Digit1',{target:{isContentEditable:true}}).prevented,0);
 const nonEditing=new Element('div',document);nonEditing.setAttribute('contenteditable','false');assert.equal(f.key('Digit1',{target:nonEditing}).prevented,1);
});
check('handled/repeat/IME/modifiers ignored; no key-only, numpad or 5..8 alias',()=>{
 for(const extra of [{defaultPrevented:true},{repeat:true},{isComposing:true},{keyCode:229},{ctrlKey:true},{altKey:true},{metaKey:true},{shiftKey:true}]){
  const f=fixture(),before=f.ui.snapshot();assert.equal(f.key('Digit2',extra).prevented,0);assert.deepEqual(f.ui.snapshot(),before);assert.equal(f.changes.length,1);
 }
 for(const code of ['Numpad1','Numpad2','Digit5','Digit8','',undefined]){
  const f=fixture(),before=f.ui.snapshot();assert.equal(f.key(code,{key:'1'}).prevented,0);assert.deepEqual(f.ui.snapshot(),before);
 }
});
check('malformed identity context fails closed, no invented actor or unsafe label HTML',()=>{
 for(const patch of [{epoch:true},{entry_generation:-1},{actors:null},{actors:[actor(0),actor(0)]},{actors:[actor(4)]},{actors:[actor(false)]},{actors:[actor(0,-1)]},{actors:[actor(0,true)]},{actors:[{...actor(0),label:null}]},{ready:1}]){
  const f=fixture({...state(),...patch});assert.equal(f.ui.snapshot().mode,'none');assert.deepEqual(f.ui.snapshot().actors,[]);assert.ok(f.ui.buttons.every(button=>button.disabled));
 }
 const f=fixture();f.current.actors[1].label='<img src=x onerror=alert(1)>';f.ui.choose(1);assert.match(f.ui.status.textContent,/<img src=x onerror=alert\(1\)>/);
 const before=f.ui.snapshot();for(const choice of [null,true,-1,4,'1',{},[]])assert.deepEqual(f.ui.choose(choice),before);
});
check('keyboard/buttons are zero business operations and never alter unrelated state or focus',()=>{
 let calls=0;const forbidden=()=>{calls++;throw Error('business API forbidden')};
 const window={fetch:forbidden,localStorage:{setItem:forbidden},sessionStorage:{setItem:forbidden}};
 const unrelated={detail:2,stagedCaster:3,pending:{slot:1},attacks:[1]};const before=clone(unrelated);
 vm.runInNewContext(source,{window,fetch:forbidden,XMLHttpRequest:forbidden,WebSocket:forbidden});
 const f=fixture(state(),window.MemberSelectionUI);f.document.activeElement=f.container;
 for(const code of ['Digit1','Digit2','Digit3','Digit4','Backquote'])f.key(code);
 for(const button of f.ui.buttons)button.onclick();assert.equal(calls,0);assert.deepEqual(unrelated,before);assert.equal(f.document.activeElement,f.container);
 assert.doesNotMatch(source,/\b(fetch|XMLHttpRequest|WebSocket|localStorage|sessionStorage)\b|\/api\//);
});
check('destroy releases listener and disables controls',()=>{
 const f=fixture(),before=f.ui.snapshot();f.ui.destroy();assert.equal(f.listeners.size,0);assert.ok(f.ui.buttons.every(button=>button.disabled&&button.onclick===null));
 assert.equal(f.key('Digit1').prevented,0);assert.deepEqual(f.ui.choose(1),before);
});
console.log(`T988 member selection UI: ${groups} groups passed`);
