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
 assert.match(f.ui.help.textContent,/组 1–8 均可改写/);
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
check('handled/repeat/IME/modifiers ignored; no key-only, numpad or 9/0 alias',()=>{
 for(const extra of [{defaultPrevented:true},{repeat:true},{isComposing:true},{keyCode:229},{ctrlKey:true},{altKey:true},{metaKey:true},{shiftKey:true}]){
  const f=fixture(),before=f.ui.snapshot();assert.equal(f.key('Digit2',extra).prevented,0);assert.deepEqual(f.ui.snapshot(),before);assert.equal(f.changes.length,1);
 }
 for(const code of ['Numpad1','Numpad2','Digit9','Digit0','',undefined]){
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
 assert.doesNotMatch(source,/\b(fetch|XMLHttpRequest|WebSocket|sessionStorage)\b|\/api\//);
});
check('destroy releases listener and disables controls',()=>{
 const f=fixture(),before=f.ui.snapshot();f.ui.destroy();assert.equal(f.listeners.size,0);assert.ok(f.ui.buttons.every(button=>button.disabled&&button.onclick===null));
 assert.equal(f.key('Digit1').prevented,0);assert.deepEqual(f.ui.choose(1),before);
});

check('atomic selection uses sparse movement slots and applies each none/single/subset set once',()=>{
 for(const slots of [[],[3],[0,3],[0,1,3],[0,1,2,3]]){
  const f=fixture({...state(),actors:[0,1,2,3].map(slot=>actor(slot))});
  const expected=f.ui.snapshot(),members=slots.map(slot=>({slot,generation:slot+10}));
  const beforeExpected=clone(expected),beforeMembers=clone(members);let calls=0;
  const select=f.ui._select;f.ui._select=function(...args){calls++;return select.apply(this,args)};
  const result=f.ui.applyMembers(expected,members);
  assert.equal(result.applied,true);assert.equal(calls,1);
  assert.equal(result.selection.mode,slots.length===0?'none':slots.length===1?'single':'subset');
  assert.deepEqual(result.selection.actors,members);assert.deepEqual(f.ui.snapshot(),result.selection);
  assert.deepEqual(expected,beforeExpected);assert.deepEqual(members,beforeMembers);
 }
 const f=fixture();assert.equal(f.ui.applyMembers(f.ui.snapshot(),[{slot:2,generation:12}]).applied,false);
 assert.equal(f.ui.applyMembers(f.ui.snapshot(),[{slot:3,generation:13}]).applied,true);
});
check('atomic same-value application does not revise notify or repaint',()=>{
 const f=fixture(),rows=[{slot:0,generation:10},{slot:3,generation:13}];
 f.ui.applyMembers(f.ui.snapshot(),rows);
 const before=f.ui.snapshot(),writes=f.document.writes,changes=f.changes.length;
 assert.deepEqual(f.ui.applyMembers(clone(before),clone(rows)),{applied:true,selection:before});
 assert.equal(f.document.writes,writes);assert.equal(f.changes.length,changes);
});
check('atomic expected snapshot requires all exact fields types and actor keys',()=>{
 const malformed=[
  x=>null,x=>[],x=>({...x,extra:undefined}),x=>{delete x.revision;return x},
  x=>({...x,epoch:String(x.epoch)}),x=>({...x,entry_generation:true}),
  x=>({...x,revision:NaN}),x=>({...x,revision:x.revision+1}),x=>({...x,mode:'single'}),
  x=>({...x,actors:[...x.actors].reverse()}),x=>({...x,actors:[]}),
  x=>{x.actors[0].extra=undefined;return x},x=>{x.actors[0].generation=true;return x},
  x=>{x.actors[0].generation++;return x},x=>{x.actors.extra=1;return x},
  x=>{x[Symbol('extra')]=1;return x},x=>{Object.defineProperty(x,'hidden',{value:1});return x},
  x=>{delete x.actors[1];return x},x=>{x.actors[0]={slot:0};return x}
 ];
 for(const change of malformed){
  const f=fixture(),before=f.ui.snapshot(),notifications=f.changes.length;
  const result=f.ui.applyMembers(change(clone(before)),[{slot:0,generation:10}]);
  assert.deepEqual(result,{applied:false,selection:before});assert.deepEqual(f.ui.snapshot(),before);assert.equal(f.changes.length,notifications);
 }
});
check('atomic malformed unknown reordered duplicate rows never call selection',()=>{
 const extra=[{slot:0,generation:10}];extra.extra=1;
 const hidden=[{slot:0,generation:10}];Object.defineProperty(hidden,'hidden',{value:1});
 const sparse=Array(1);
 for(const members of [null,{},true,sparse,extra,hidden,[null],[{slot:0,generation:10,extra:undefined}],
  [{slot:true,generation:10}],[{slot:0,generation:true}],[{slot:0,generation:'10'}],
  [{slot:.5,generation:10}],[{slot:-1,generation:10}],[{slot:4,generation:14}],
  [{slot:0,generation:Number.MAX_SAFE_INTEGER+1}],[{slot:0,generation:NaN}],
  [{slot:0,generation:11}],[{slot:2,generation:12}],
  [{slot:0,generation:10},{slot:0,generation:10}],
  [{slot:3,generation:13},{slot:0,generation:10}],Array(5).fill({slot:0,generation:10})]){
  const f=fixture(),before=f.ui.snapshot();let calls=0;f.ui._select=()=>{calls++;throw Error('Rejected rows selected')};
  assert.deepEqual(f.ui.applyMembers(before,members),{applied:false,selection:before});assert.equal(calls,0);
 }
});
check('atomic stale context sync retains old epoch entry readiness and identity semantics',()=>{
 for(const field of ['epoch','entry_generation']){
  const f=fixture();f.ui.choose(1);const expected=f.ui.snapshot();f.current[field]++;
  const result=f.ui.applyMembers(expected,[{slot:0,generation:10}]);
  assert.equal(result.applied,false);assert.equal(result.selection.mode,'all');
  assert.equal(result.selection[field],expected[field]+1);assert.ok(result.selection.revision>expected.revision);
 }
 for(const mutate of [f=>{f.current.ready=false},f=>{f.current.actors[1].generation++},f=>{f.current.identity='other-character'}]){
  const f=fixture();f.ui.choose(1);const expected=f.ui.snapshot();mutate(f);
  const result=f.ui.applyMembers(expected,[{slot:0,generation:10}]);
  assert.equal(result.applied,false);assert.equal(result.selection.mode,'none');assert.deepEqual(result.selection.actors,[]);
  assert.ok(result.selection.revision>expected.revision);
 }
 // Even an unselected member change invalidates a captured gesture revision.
 const f=fixture();f.ui.choose(0);const expected=f.ui.snapshot();f.current.actors[1].generation++;
 const result=f.ui.applyMembers(expected,[{slot:3,generation:13}]);assert.equal(result.applied,false);
 assert.deepEqual(result.selection.actors,[{slot:0,generation:10}]);assert.ok(result.selection.revision>expected.revision);
});
check('atomic selection rejects intervening choice and latest context race without restoring old selection',()=>{
 const f=fixture(),old=f.ui.snapshot();f.ui.choose(3);const latest=f.ui.snapshot();
 assert.deepEqual(f.ui.applyMembers(old,[{slot:0,generation:10}]),{applied:false,selection:latest});
 const expected=f.ui.snapshot();let reads=0;
 f.ui.context=()=>{reads++;return {...f.current,actors:[actor(0),actor(1),actor(3,77)]}};
 const result=f.ui.applyMembers(expected,[{slot:3,generation:13}]);
 assert.equal(reads,1);assert.equal(result.applied,false);assert.equal(result.selection.mode,'none');
 assert.deepEqual(result.selection.actors,[]);
});
check('atomic results and inputs are isolated; groups and storage remain preferences only',()=>{
 const f=fixture({...state(),identity:'test'});let reads=0,writes=0;
 f.ui.storage={getItem(){reads++;return null},setItem(){writes++}};
 f.ui.choose(1);f.ui.storeGroup(8);reads=writes=0;
 const groupsBefore=clone(f.ui._groups),cacheBefore=JSON.stringify([...f.ui._groupCache]);
 const expected=f.ui.snapshot(),members=[{slot:0,generation:10},{slot:3,generation:13}];
 Object.freeze(expected.actors);Object.freeze(expected);members.forEach(Object.freeze);Object.freeze(members);
 const returned=f.ui.applyMembers(expected,members);assert.equal(returned.applied,true);
 returned.selection.actors[0].generation=999;returned.selection.actors.length=0;returned.selection.epoch=999;
 assert.deepEqual(f.ui.snapshot().actors,members);assert.equal(f.ui.snapshot().epoch,5);
 assert.deepEqual(f.ui._groups,groupsBefore);assert.equal(JSON.stringify([...f.ui._groupCache]),cacheBefore);assert.equal(reads,0);assert.equal(writes,0);
 const rejected=f.ui.applyMembers(expected,[]);assert.equal(rejected.applied,false);rejected.selection.actors.length=0;
 assert.deepEqual(f.ui.snapshot().actors,members);assert.equal(writes,0);
 f.ui.selectGroup(8);assert.deepEqual(f.ui.snapshot().actors,[{slot:1,generation:11}]);
});
check('atomic destroyed or unavailable component rejects without selecting',()=>{
 const f=fixture(),expected=f.ui.snapshot();f.ui.destroy();
 assert.deepEqual(f.ui.applyMembers(expected,[]),{applied:false,selection:expected});
 const g=fixture({...state(),ready:false}),before=g.ui.snapshot();
 assert.deepEqual(g.ui.applyMembers(before,[]),{applied:false,selection:before});
});

const shiftClick=(extra={})=>({button:0,shiftKey:true,ctrlKey:false,altKey:false,metaKey:false,...extra});
check('Shift primary member clicks add sorted sparse members exactly once; plain and checkbox unchanged',()=>{
 const f=fixture();f.ui.choose(3);const before=f.ui.snapshot(),notifies=f.changes.length;
 f.ui.buttons[1].onclick(shiftClick());const added=f.ui.snapshot();
 assert.deepEqual(added.actors,[{slot:0,generation:10},{slot:3,generation:13}]);assert.equal(added.mode,'subset');
 assert.equal(added.revision,before.revision+1);assert.equal(f.changes.length,notifies+1);
 f.ui.buttons[2].onclick({button:0,shiftKey:false});assert.deepEqual(f.ui.snapshot().actors,[{slot:1,generation:11}]);
 f.ui.checkboxes[3].onchange();assert.deepEqual(f.ui.snapshot().actors.map(a=>a.slot),[1,3]);
 f.ui.checkboxes[3].onchange();assert.deepEqual(f.ui.snapshot().actors.map(a=>a.slot),[1]);
 assert.match(f.ui.help.textContent,/左右 Shift 均可用，为网页兼容适配/);
});
check('add already selected preserves all or group mode note revision notifications DOM and preferences',()=>{
 for(const setup of [f=>f.ui.choose('all'),f=>f.ui.selectGroup(5)]){
  const f=fixture();setup(f);let storageCalls=0;f.ui.storage={getItem(){storageCalls++;return null},setItem(){storageCalls++}};
  const before=f.ui.snapshot(),groupsBefore=clone(f.ui._groups),active=f.ui._activeGroup,note=f.ui._note,n=f.changes.length,w=f.document.writes;
  f.ui.buttons[1].onclick(shiftClick());f.ui.buttons[1].onclick(shiftClick());
  assert.deepEqual(f.ui.snapshot(),before);assert.equal(f.ui._activeGroup,active);assert.equal(f.ui._note,note);
  assert.equal(f.changes.length,n);assert.equal(f.document.writes,w);assert.equal(storageCalls,0);assert.deepEqual(f.ui._groups,groupsBefore);
 }
 const f=fixture();f.ui.choose(2);assert.equal(f.ui.snapshot().mode,'none');
 const expected=f.ui.snapshot(),member=Object.freeze({slot:3,generation:13});
 const result=f.ui.addMember(expected,member);assert.equal(result.applied,true);assert.equal(result.selection.mode,'single');
 result.selection.actors[0].generation=999;assert.equal(f.ui.snapshot().actors[0].generation,13);assert.equal(expected.mode,'none');
});
check('Ctrl Alt Meta or nonprimary member clicks reject; all button retains existing behavior',()=>{
 for(const mods of [{ctrlKey:true},{altKey:true},{metaKey:true},{button:1},{button:2},{shiftKey:1}]){
  const f=fixture();f.ui.choose(0);const before=f.ui.snapshot();
  f.ui.buttons[2].onclick(shiftClick(mods));assert.deepEqual(f.ui.snapshot(),before);
  if(mods.shiftKey!==1){f.ui.buttons[2].onclick({...shiftClick(mods),shiftKey:false});assert.deepEqual(f.ui.snapshot(),before)}
 }
 const f=fixture();f.ui.choose(0);f.ui.buttons[0].onclick(shiftClick({ctrlKey:true}));assert.equal(f.ui.snapshot().mode,'all');
 const before=f.ui.snapshot();f.ui.buttons[3].onclick(shiftClick());assert.deepEqual(f.ui.snapshot(),before);
});
check('addMember validates exact snapshots and real current member before no-op or union',()=>{
 for(const member of [null,{},true,{slot:1,generation:11,extra:0},{slot:true,generation:11},{slot:1,generation:true},{slot:1,generation:12},{slot:2,generation:12},{slot:4,generation:14}]){
  const f=fixture(),before=f.ui.snapshot();assert.deepEqual(f.ui.addMember(before,member),{applied:false,selection:before});
 }
 for(const mutate of [s=>s.revision++,s=>s.epoch++,s=>s.entry_generation++,s=>s.actors[0].generation++,s=>s.extra=0,s=>s.actors.reverse()]){
  const f=fixture(),expected=f.ui.snapshot(),before=clone(expected);mutate(expected);
  assert.deepEqual(f.ui.addMember(expected,{slot:0,generation:10}),{applied:false,selection:before});
 }
 const f=fixture(),expected=f.ui.snapshot();f.ui.choose(3);const current=f.ui.snapshot();
 assert.deepEqual(f.ui.addMember(expected,{slot:0,generation:10}),{applied:false,selection:current});
});
check('add old entry identity or ready state never restores stale members; destroy rejects',()=>{
 for(const mutate of [f=>f.current.epoch++,f=>f.current.entry_generation++,f=>f.current.identity='replacement',f=>f.current.ready=false,f=>f.current.actors[1].generation++]){
  const f=fixture();f.ui.choose(0);const expected=f.ui.snapshot();mutate(f);
  assert.equal(f.ui.addMember(expected,{slot:1,generation:11}).applied,false);
  assert.equal(f.ui.snapshot().actors.some(a=>a.slot===1&&a.generation===11)&&!f.current.ready,false);
 }
 const f=fixture(),before=f.ui.snapshot();f.ui.destroy();assert.deepEqual(f.ui.addMember(before,{slot:0,generation:10}),{applied:false,selection:before});
});
check('click sync and add re-sync reject changed target; apply re-sync rejects last-moment context change',()=>{
 for(const changeRead of [2,3]){
  const f=fixture();f.ui.choose(0);let reads=0,selectCalls=0;
  const select=f.ui._select;f.ui._select=function(...args){selectCalls++;return select.apply(this,args)};
  f.ui.context=()=>{reads++;return {...f.current,actors:[actor(0),actor(1,reads>=changeRead?77:11),actor(3)]}};
  f.ui.buttons[2].onclick(shiftClick());assert.equal(selectCalls,0);
  assert.deepEqual(f.ui.snapshot().actors,[{slot:0,generation:10}]);
 }
});
check('Shift additions have no transport or preference side effects and callback snapshot is independent',()=>{
 let calls=0;const forbidden=()=>{calls++;throw Error('Unexpected external operation')};
 const window={fetch:forbidden,localStorage:{getItem:forbidden,setItem:forbidden}};
 vm.runInNewContext(source,{window,fetch:forbidden,XMLHttpRequest:forbidden,WebSocket:forbidden});
 const f=fixture(state(),window.MemberSelectionUI);f.ui.choose(0);const groupsBefore=JSON.stringify(f.ui._groups);
 f.ui.changed=s=>{s.actors.length=0};f.ui.buttons[4].onclick(shiftClick());
 assert.equal(JSON.stringify(f.ui.snapshot().actors),JSON.stringify([{slot:0,generation:10},{slot:3,generation:13}]));
 assert.equal(JSON.stringify(f.ui._groups),groupsBefore);assert.equal(calls,0);
});

console.log(`Member selection UI including atomic apply: ${groups} groups passed`);
