const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const CharacterSelectionUI=require('../../web/src/ui/character-selection.js');
class Element {
 constructor(tag,document){this.tag=tag;this.ownerDocument=document;this.children=[];this.attributes={};this.textContent='';this.disabled=false;this.hidden=false;this.checked=false}
 set innerHTML(value){throw Error('HTML parsing forbidden')}
 appendChild(node){this.children.push(node);return node}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(name,value){this.attributes[name]=value}
}
const clone=x=>JSON.parse(JSON.stringify(x));
const character=(slot=0,extra={})=>({slot,name:`角色${slot}`,type:slot,level:200,stats:[4,4,4,4],status:0,status_time:0,pets:[],...extra});
const state=(extra={},selection={})=>({phase:'selecting',epoch:7,character_selection:{epoch:7,selection_id:1,status:'waiting',characters:[character(0),character(2)],...selection},...extra});
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}}
function fixture(initial=state()){
 const document={createElement(tag){return new Element(tag,this)}},container=new Element('div',document),calls=[],cancels=[];
 const ui=new CharacterSelectionUI({container,onSelect(body){const d=deferred();calls.push({body,...d});return d.promise},onCancel(){const d=deferred();cancels.push(d);return d.promise}});
 if(initial)ui.setState(initial);
 const choose=slot=>{ui.slots[slot].input.checked=true;ui.slots[slot].input.onchange()};
 return {ui,container,calls,cancels,choose};
}
let groups=0;async function check(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await check('CommonJS and browser exports need only the supplied ownerDocument',()=>{
  const window={};vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/src/ui/character-selection.js','utf8'),{window});assert.equal(typeof window.CharacterSelectionUI,'function');
  const f=fixture(null);assert.equal(f.container.children[0],f.ui.panel);assert.equal(f.ui.panel.hidden,true);assert.equal(f.container.hidden,true);assert.equal(f.ui.confirmButton.disabled,true);
 });
 await check('three actual slots, safe names, empty slot and no default selection',()=>{
  const source=state({}, {characters:[character(2,{name:'<img src=x onerror=alert(1)>',type:99})]}),before=clone(source),f=fixture(source);
  assert.equal(f.ui.slots.length,3);assert.equal(f.ui.panel.hidden,false);assert.equal(f.ui.slots[0].text.textContent,'槽 0 · 空槽');assert.equal(f.ui.slots[0].input.hidden,true);
  assert.match(f.ui.slots[2].text.textContent,/<img src=x onerror=alert\(1\)> · 类型 99 · 等级 200/);assert.equal(f.ui.confirmButton.disabled,true);assert.equal(f.ui.selectedSlot,null);assert.deepEqual(source,before);
  assert.equal(f.calls.length,0);assert.equal(f.cancels.length,0);
 });
 await check('original type names are exact and unknown types remain numeric',()=>{
  for(const [type,name]of [[0,'迪特'],[1,'简'],[2,'芬莉'],[3,'波伊'],[17,'类型 17']]){
   const f=fixture(state({}, {characters:[character(0,{type})]}));assert.ok(f.ui.slots[0].text.textContent.includes(name));
  }
 });
 await check('native radio labels fieldset live status and buttons expose keyboard semantics',()=>{
  const f=fixture();assert.equal(f.ui.fieldset.tag,'fieldset');assert.equal(f.ui.legend.tag,'legend');assert.equal(f.ui.status.attributes.role,'status');assert.equal(f.ui.status.attributes['aria-live'],'polite');
  for(const row of f.ui.slots){assert.equal(row.input.type,'radio');assert.equal(row.label.htmlFor,row.input.id)}
  assert.equal(new Set(f.ui.slots.map(row=>row.input.name)).size,1);assert.equal(f.ui.confirmButton.type,'button');assert.equal(f.ui.cancelButton.type,'button');
  const other=fixture();assert.notEqual(f.ui.slots[0].input.name,other.ui.slots[0].input.name);
 });
 await check('exact selection body, immediate double-click lock, no state mutation',async()=>{
  const source=state(),before=clone(source),f=fixture(source);f.choose(2);assert.equal(f.ui.confirmButton.disabled,false);
  const task=f.ui.confirmButton.onclick();await f.ui.confirm();f.choose(0);assert.equal(f.calls.length,1);assert.equal(f.ui.fieldset.disabled,true);
  assert.deepEqual(f.calls[0].body,{epoch:7,selection_id:1,slot:2,name:'角色2'});assert.deepEqual(source,before);
  f.calls[0].resolve({status:'submitted'});await task;assert.equal(f.ui.panel.hidden,false);assert.equal(f.ui.confirmButton.disabled,true);assert.match(f.ui.status.textContent,/等待服务器入图状态/);await f.ui.confirm();assert.equal(f.calls.length,1);
 });
 await check('empty list can cancel and cannot submit or invent a character',async()=>{
  const f=fixture(state({}, {characters:[]}));assert.equal(f.ui.cancelButton.disabled,false);f.ui.selectSlot(0);await f.ui.confirm();assert.equal(f.calls.length,0);assert.match(f.ui.status.textContent,/没有可选择/);
  const task=f.ui.cancelButton.onclick();await f.ui.cancel();assert.equal(f.cancels.length,1);f.cancels[0].resolve();await task;assert.equal(f.ui.panel.hidden,false);assert.equal(f.ui.cancelButton.disabled,true);
 });
 await check('submitted snapshot and repeated waiting cannot reopen a submitted selection',async()=>{
  const f=fixture(state({}, {status:'submitted'}));f.choose(0);await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.fieldset.disabled,true);
  f.ui.setState(state());assert.equal(f.ui.confirmButton.disabled,true);assert.equal(f.ui.fieldset.disabled,true);
 });
 await check('explicit rejection clears choice and permits only a new deliberate submission',async()=>{
  const f=fixture();f.choose(0);const task=f.ui.confirm();f.calls[0].reject(Object.assign(Error('<拒绝> 状态变化'),{serverRejected:true}));await task;
  assert.match(f.ui.status.textContent,/<拒绝> 状态变化/);assert.equal(f.ui.panel.hidden,false);assert.equal(f.ui.selectedSlot,null);assert.equal(f.ui.confirmButton.disabled,true);await f.ui.confirm();assert.equal(f.calls.length,1);
  f.choose(2);const retry=f.ui.confirm();assert.equal(f.calls.length,2);f.calls[1].resolve();await retry;
 });
 await check('network uncertainty locks until refreshed state without automatic replay',async()=>{
  const f=fixture();f.choose(0);const task=f.ui.confirm();f.calls[0].reject(Error('connection lost'));await task;
  assert.match(f.ui.status.textContent,/结果不明.*刷新状态.*不会自动重发/);f.ui.setState(state());f.choose(2);await f.ui.confirm();assert.equal(f.calls.length,1);assert.equal(f.ui.confirmButton.disabled,true);
  f.ui.setState({phase:'reconnecting',epoch:7,character_selection:null});f.ui.setState(state());assert.equal(f.ui.selectedSlot,null);f.choose(2);assert.equal(f.ui.confirmButton.disabled,false);assert.equal(f.calls.length,1);
 });
 await check('synchronous callback throws are caught without optimistic entry',async()=>{
  const f=fixture();f.ui.onSelect=()=>{throw Error('lost')};f.choose(0);await f.ui.confirm();assert.equal(f.ui.uncertain,true);assert.equal(f.ui.panel.hidden,false);
 });
 await check('new epoch or selection ID clears prior selection and error',async()=>{
  for(const mode of ['epoch','id']){
   const f=fixture();f.choose(0);const task=f.ui.confirm();f.calls[0].reject(Error('lost'));await task;
   f.ui.setState(mode==='epoch'?state({epoch:8},{epoch:8}):state({}, {selection_id:2}));assert.equal(f.ui.uncertain,false);assert.equal(f.ui.selectedSlot,null);assert.doesNotMatch(f.ui.status.textContent,/结果不明/);assert.equal(f.ui.fieldset.disabled,false);
  }
 });
 await check('old select awaits cannot overwrite newer epoch ID phase or logout',async()=>{
  for(const change of ['epoch','id','phase','null'])for(const outcome of ['resolve','reject','unknown']){
   const f=fixture();f.choose(0);const task=f.ui.confirm();
   f.ui.setState(change==='epoch'?state({epoch:8},{epoch:8}):change==='id'?state({}, {selection_id:2}):change==='phase'?state({phase:'online'}):state({character_selection:null}));
   const before={text:f.ui.status.textContent,hidden:f.ui.panel.hidden,selected:f.ui.selectedSlot,submitted:f.ui.submitted};
   if(outcome==='resolve')f.calls[0].resolve();else f.calls[0].reject(Object.assign(Error('old'),{serverRejected:outcome==='reject'}));await task;
   assert.deepEqual({text:f.ui.status.textContent,hidden:f.ui.panel.hidden,selected:f.ui.selectedSlot,submitted:f.ui.submitted},before);assert.equal(f.calls.length,1);
  }
 });
 await check('authoritative submitted wins over all late HTTP results',async()=>{
  for(const outcome of ['resolve','reject','unknown']){
   const f=fixture();f.choose(0);const task=f.ui.confirm();f.ui.setState(state({}, {status:'submitted'}));
   if(outcome==='resolve')f.calls[0].resolve();else f.calls[0].reject(Object.assign(Error('old'),{serverRejected:outcome==='reject'}));await task;
   assert.equal(f.ui.submitted,true);assert.equal(f.ui.uncertain,false);assert.doesNotMatch(f.ui.status.textContent,/old|结果不明|未完成/);assert.equal(f.ui.confirmButton.disabled,true);
  }
 });
 await check('cancel supersedes pending select and old cancel cannot alter replacement',async()=>{
  const f=fixture();f.choose(0);const select=f.ui.confirm(),cancel=f.ui.cancel();f.calls[0].reject(Error('late select'));await select;assert.match(f.ui.status.textContent,/正在取消/);assert.equal(f.ui.uncertain,false);
  f.ui.setState(state({}, {selection_id:2}));f.choose(2);const before=f.ui.status.textContent;f.cancels[0].reject(Error('late logout'));await cancel;assert.equal(f.ui.status.textContent,before);assert.equal(f.ui.selectedSlot,2);assert.equal(f.ui.confirmButton.disabled,false);
 });
 await check('cancel error remains visible, does not retry logout or report offline',async()=>{
  const f=fixture();const task=f.ui.cancel();f.cancels[0].reject(Error('lost'));await task;assert.match(f.ui.status.textContent,/下线尚未确认.*刷新状态/);assert.equal(f.ui.panel.hidden,false);await f.ui.cancel();assert.equal(f.cancels.length,1);assert.equal(f.ui.confirmButton.disabled,true);
 });
 await check('every non-selecting phase and null clears presentation and input',()=>{
  for(const phase of ['offline','login','characters','entering','online','failed','reconnecting','transitioning']){
   const f=fixture();f.choose(2);f.ui.setState(state({phase}));assert.equal(f.ui.panel.hidden,true);assert.equal(f.ui.selectedSlot,null);assert.equal(f.ui.status.textContent,'');assert.equal(f.ui.confirmButton.disabled,true);
   assert.equal(f.container.hidden,true);f.ui.setState(state());assert.equal(f.ui.panel.hidden,false);assert.equal(f.container.hidden,false);assert.equal(f.ui.selectedSlot,null);
  }
  const f=fixture();f.ui.setState(state({character_selection:null}));assert.equal(f.ui.panel.hidden,true);assert.equal(f.ui.selection,null);
 });
 await check('same waiting snapshot preserves pending request and deliberate choice',async()=>{
  const f=fixture();f.choose(2);f.ui.setState(state());assert.equal(f.ui.selectedSlot,2);const task=f.ui.confirm();f.ui.setState(state());await f.ui.confirm();assert.equal(f.calls.length,1);
  f.calls[0].reject(Object.assign(Error('rejected'),{serverRejected:true}));await task;assert.match(f.ui.status.textContent,/rejected/);assert.equal(f.ui.flight,null);
 });
 await check('invalid epochs IDs statuses duplicate slots and records cannot submit',async()=>{
  for(const selection of [{epoch:6},{epoch:true},{selection_id:0},{selection_id:true},{status:'online'},{characters:null},{characters:[character(3)]},{characters:[character(0),character(0)]},{characters:[character(0,{name:''})]},{characters:[character(false)]},{characters:[null]}]){
   const f=fixture(state({},selection));f.ui.selectSlot(0);await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.confirmButton.disabled,true);assert.match(f.ui.status.textContent,/状态无效/);assert.equal(f.ui.cancelButton.disabled,false);
  }
  const f=fixture(state({epoch:true},{epoch:true}));assert.equal(f.ui.valid,false);
 });
 await check('stale epoch or selection ID cannot replace current waiting choice',()=>{
  const f=fixture(state({epoch:8},{epoch:8,selection_id:3}));f.choose(2);f.ui.setState(state());f.ui.setState(state({epoch:8},{epoch:8,selection_id:2}));assert.equal(f.ui.selection.selection_id,3);assert.equal(f.ui.selectedSlot,2);
 });
 await check('roster identity change invalidates an unsent choice',async()=>{
  const f=fixture();f.choose(2);f.ui.setState(state({}, {characters:[character(2,{name:'替换'})]}));assert.equal(f.ui.selectedSlot,null);await f.ui.confirm();assert.equal(f.calls.length,0);
 });
 await check('template read locks choosing and confirmation while cancellation remains available',async()=>{
  for(const status of ['loading','unavailable','unexpected']){
   const f=fixture();f.choose(0);f.ui.setState(state({}, {creation_templates:{status,templates:[]}}));
   assert.equal(f.ui.confirmButton.disabled,true);assert.equal(f.ui.slots[0].input.disabled,true);assert.equal(f.ui.cancelButton.disabled,false);
   f.choose(2);await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.selectedSlot,0);
   f.ui.setState(state({}, {creation_templates:{status:'ready',templates:[]}}));assert.equal(f.ui.confirmButton.disabled,false);
   const task=f.ui.confirm();assert.equal(f.calls.length,1);f.calls[0].resolve();await task;
  }
 });
 await check('current creation locks selection at every unresolved stage but cancellation remains available',async()=>{
  for(const status of ['prepared','queued','pending','created_unverified','unconfirmed']){
   const op={epoch:7,selection_id:1,request_id:'request',status},f=fixture();f.choose(0);f.ui.setState(state({}, {creation_operation:op}));
   assert.equal(f.ui.confirmButton.disabled,true);assert.equal(f.ui.slots[2].input.disabled,true);assert.equal(f.ui.cancelButton.disabled,false);assert.match(f.ui.status.textContent,/创建请求/);f.choose(2);await f.ui.confirm();assert.equal(f.calls.length,0);
   f.ui.setState(state());assert.equal(f.ui.confirmButton.disabled,true);const task=f.ui.cancel();assert.equal(f.cancels.length,1);f.cancels[0].resolve();await task;
  }
 });
 await check('authoritative creation unknown cannot be replaced by later terminal results to unlock selecting',async()=>{
  for(const status of ['created_unverified','name_taken','slot_occupied','cancelled']){
   const op={epoch:7,selection_id:1,request_id:'request',status:'unconfirmed',sent:true},f=fixture(state({}, {creation_operation:op}));
   f.ui.setState(state({}, {creation_operation:{...op,status,listed:true}}));assert.equal(f.ui.creationOperation.status,'unconfirmed');assert.equal(f.ui.fieldset.disabled,true);assert.equal(f.ui.confirmButton.disabled,true);assert.equal(f.ui.cancelButton.disabled,false);
   f.choose(0);await f.ui.confirm();assert.equal(f.calls.length,0);
   f.ui.setState(state({}, {selection_id:2}));f.choose(0);assert.equal(f.ui.confirmButton.disabled,false);
  }
 });
 await check('known rejection and cancellation allow existing roles, while stale pending cannot relock',async()=>{
  for(const status of ['name_taken','slot_occupied','cancelled']){
   const op={epoch:7,selection_id:1,request_id:'request',status},f=fixture(state({}, {creation_operation:op}));f.choose(0);assert.equal(f.ui.confirmButton.disabled,false);
   f.ui.setState(state({}, {creation_operation:{...op,status:'pending'}}));assert.equal(f.ui.confirmButton.disabled,false);const task=f.ui.confirm();assert.equal(f.calls.length,1);f.calls[0].resolve();await task;
  }
 });
 await check('new selection unlocks prior creation; old identities cannot lock it',()=>{
  const op={epoch:7,selection_id:1,request_id:'request',status:'created_unverified',listed:true},f=fixture(state({}, {creation_operation:op}));assert.equal(f.ui.fieldset.disabled,true);
  f.ui.setState(state({}, {selection_id:2,creation_last_result:op}));f.choose(2);assert.equal(f.ui.confirmButton.disabled,false);
  f.ui.setState(state({}, {selection_id:2,creation_operation:op}));assert.equal(f.ui.confirmButton.disabled,false);
 });
 await check('previous unknown and unavailable recovery never disable choosing existing roles in a new lobby',async()=>{
  for(const extra of [{creation_previous:{epoch:6,selection_id:1,status:'unconfirmed',sent:true}},{creation_unavailable:true},{creation_last_result:{epoch:6,selection_id:1,status:'created_unverified',listed:true}}]){
   const f=fixture(state(extra,extra));f.choose(0);assert.equal(f.ui.confirmButton.disabled,false);assert.equal(f.ui.cancelButton.disabled,false);const task=f.ui.confirm();f.calls[0].resolve();await task;assert.equal(f.calls.length,1);
  }
 });
 console.log(`CharacterSelectionUI: ${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
