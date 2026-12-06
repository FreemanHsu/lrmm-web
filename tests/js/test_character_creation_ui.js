/* Synthetic DOM and templates: these checks are not browser or live-server evidence. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../../web/character-creation-ui.js','utf8');
class Element {
 constructor(tag,document){this.tag=tag;this.ownerDocument=document;this.children=[];this.attributes={};this.textContent='';this.value='';this.disabled=false;this.hidden=false;this.checked=false}
 set innerHTML(value){throw Error('HTML parsing forbidden')}
 appendChild(node){this.children.push(node);return node}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(name,value){this.attributes[name]=value}
}
const clone=x=>JSON.parse(JSON.stringify(x));
const character=(slot=0,extra={})=>({slot,name:`Existing${slot}`,type:slot,level:77,stats:[21,31,41],status:0,status_time:0,pets:[],...extra});
const state=(extra={},selection={})=>({phase:'selecting',epoch:7,character_selection:{epoch:7,selection_id:2,status:'waiting',characters:[character()],...selection},...extra});
const rows=()=>Array.from({length:4},(_,type)=>({type,str:11+type,dex:21+type,aim:31+type,luck:41+type,points:2+type}));
const ready=templates=>({status:'ready',templates:templates||rows()});
const uuid=n=>`00000000-0000-4000-8000-${String(n).padStart(12,'0')}`;
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}}
function fixture({initial=state(),create=true,crypto=true}={}){
 let counter=0;const window={crypto:crypto?{randomUUID(){return uuid(++counter)}}:{}};
 vm.runInNewContext(source,{window});
 const document={createElement(tag){return new Element(tag,this)}},container=new Element('div',document),templates=[],creates=[];
 const ui=new window.CharacterCreationUI({container,onTemplates(body){const d=deferred();templates.push({body:clone(body),...d});return d.promise},onCreate:create?body=>{const d=deferred();creates.push({body:clone(body),...d});return d.promise}:undefined});
 if(initial)ui.setState(initial);
 const choose=slot=>{ui.slots[slot].input.checked=true;ui.slots[slot].input.onchange()};
 const name=value=>{ui.nameInput.value=value;ui.nameInput.oninput()};
 const type=value=>{ui.typeInput.value=String(value);ui.typeInput.onchange()};
 const head=value=>{ui.headInput.value=String(value);ui.headInput.onchange()};
 const operation=(status,id=creates.at(-1)?.body.request_id,extra={})=>ui.setState(state({creation_operation:{epoch:7,selection_id:2,request_id:id,status,...extra}},{creation_templates:ready()}));
 return {ui,window,container,templates,creates,choose,name,type,head,operation};
}
async function prepare(f,data=rows()){f.choose(1);const task=f.ui.prepareButton.onclick();if(f.templates.length){f.templates.at(-1).resolve(ready(data));await task}return f}
function finish(f){while(f.ui.draft.remaining)f.ui.statControls.dex.plus.onclick();f.name('NewHero2')}
let groups=0;async function check(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await check('CommonJS browser exports, semantic controls, hidden initial panel and safe text',()=>{
  assert.equal(typeof require('../../web/character-creation-ui.js'),'function');
  const f=fixture({initial:null});assert.equal(f.container.hidden,true);assert.equal(f.ui.submitButton.disabled,true);assert.equal(f.ui.form.tag,'fieldset');assert.equal(f.ui.status.attributes['aria-live'],'polite');
  f.ui.setState(state({}, {characters:[character(0,{name:'<img src=x>'})]}));assert.match(f.ui.slots[0].text.textContent,/<img src=x>/);assert.equal(f.ui.slots.length,3);
  for(const row of f.ui.slots){assert.equal(row.label.htmlFor,row.input.id);assert.equal(row.input.type,'radio')}
  assert.deepEqual(f.ui.typeInput.children.map(x=>x.textContent),['迪特','简','芬莉','波伊']);assert.equal(f.ui.nameInput.attributes['aria-describedby'],f.ui.nameHint.id);
 });
 await check('only deliberate empty-slot preparation calls templates once with exact identity',async()=>{
  const original=state(),before=clone(original),f=fixture({initial:original});f.choose(0);await f.ui.prepare();assert.equal(f.templates.length,0);
  f.choose(1);const task=f.ui.prepare();await f.ui.prepare();f.choose(2);assert.equal(f.templates.length,1);assert.deepEqual(f.templates[0].body,{epoch:7,selection_id:2});assert.equal(f.ui.selectedSlot,1);
  f.templates[0].resolve(ready());await task;assert.equal(f.ui.form.hidden,false);assert.deepEqual(clone(f.ui.draft.attributes),{str:11,dex:21,aim:31,luck:41});assert.equal(f.ui.draft.remaining,2);assert.deepEqual(original,before);
 });
 await check('actual plus/minus inputs preserve budget, enforce base and u16 ceiling',async()=>{
  const data=rows();data[0].str=65535;const f=await prepare(fixture(),data);assert.equal(f.ui.statControls.str.plus.disabled,true);f.ui.statControls.str.plus.onclick();assert.equal(f.ui.draft.remaining,2);
  for(const stat of ['str','dex','aim','luck']){f.ui.statControls[stat].minus.onclick();assert.equal(f.ui.draft.attributes[stat],data[0][stat])}
  f.ui.statControls.aim.plus.onclick();f.ui.statControls.luck.plus.onclick();f.ui.statControls.dex.plus.onclick();assert.equal(f.ui.draft.remaining,0);assert.equal(f.ui.draft.attributes.dex,21);
  f.ui.statControls.aim.minus.onclick();assert.equal(f.ui.draft.remaining,1);assert.equal(f.ui.draft.attributes.aim,31);
  const d=f.ui.draft;assert.equal(Object.keys(d.base).reduce((sum,k)=>sum+d.attributes[k]-d.base[k],d.remaining),data[0].points);
 });
 await check('all type changes reset name allocation and head to each original candidate',async()=>{
  const f=await prepare(fixture()),heads=[[8569,23017,22176],[10719,23938,32736],[5624,19848,19008],[605,21928,24288]];
  for(let type=0;type<4;type++){
   f.name('Dirty');f.ui.statControls.str.plus.onclick();f.type(type);assert.equal(f.ui.nameInput.value,'');assert.equal(f.ui.draft.remaining,rows()[type].points);assert.equal(f.ui.draft.head,heads[type][0]);assert.equal(f.ui.draft.attributes.str,rows()[type].str);
   for(const head of heads[type]){f.head(head);assert.equal(f.ui.draft.head,head)}
   f.head(1);assert.equal(f.ui.draft.head,heads[type][2]);
  }
 });
 await check('name input retains exact case and spacing but permits only ASCII 2 to 12',async()=>{
  const f=await prepare(fixture());finish(f);
  for(const value of ['', 'A','A'.repeat(13),' Ab','Ab ','中文','A_b','A\nB','Ab\n','Ab\r','Ab\r\n','Ab\u2028','Äb','ＡＢ']){f.name(value);assert.equal(f.ui.nameInput.value,value);assert.equal(f.ui.submitButton.disabled,true);await f.ui.submit()}
  for(const value of ['Ab','abC123','A'.repeat(12)]){f.name(value);assert.equal(f.ui.submitButton.disabled,false)}
  assert.equal(f.creates.length,0);assert.match(f.ui.nameHint.textContent,/后端.*过滤.*重名/);
 });
 await check('creation absent stays clearly unopened even with complete draft',async()=>{
  const f=await prepare(fixture({create:false}));finish(f);assert.equal(f.ui.submitButton.disabled,true);assert.match(f.ui.availability.textContent,/创建尚未开放/);await f.ui.submit();assert.equal(f.creates.length,0);
 });
 await check('crypto missing or throwing blocks safely with no weak UUID fallback',async()=>{
  const f=await prepare(fixture({crypto:false}));finish(f);assert.equal(f.ui.submitButton.disabled,true);assert.match(f.ui.availability.textContent,/安全.*不能提交/);await f.ui.submit();assert.equal(f.creates.length,0);
  f.window.crypto.randomUUID=()=>{throw Error('disabled')};await f.ui.submit();assert.match(f.ui.status.textContent,/无法生成安全/);assert.equal(f.creates.length,0);
 });
 await check('all points required; exact immutable request; immediate duplicate submit lock',async()=>{
  const f=await prepare(fixture());f.name('Ab');await f.ui.submit();assert.equal(f.creates.length,0);finish(f);f.head(23017);
  const task=f.ui.submitButton.onclick();await f.ui.submit();f.type(3);f.name('changed');f.ui.back();assert.equal(f.creates.length,1);
  assert.deepEqual(f.creates[0].body,{epoch:7,selection_id:2,slot:1,type:0,head:23017,attributes:{str:11,dex:23,aim:31,luck:41},name:'NewHero2',request_id:uuid(1)});
  assert.equal(f.ui.draft.name,'NewHero2');f.creates[0].resolve({status:'created_unverified'});await task;assert.equal(f.ui.operation.status,'pending');assert.match(f.ui.status.textContent,/等待服务器结果/);assert.equal(f.ui.submitButton.disabled,true);
 });
 await check('matching synchronized terminal states win over late HTTP and do not enter map',async()=>{
  for(const status of ['created_unverified','name_taken','slot_occupied','unconfirmed'])for(const response of ['resolve','reject']){
   const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.operation(status);const note=f.ui.status.textContent;
   f.creates[0][response](response==='reject'?Error('late'):{});await task;assert.equal(f.ui.status.textContent,note);assert.equal(f.ui.operation.status,status);assert.equal(f.ui.panel.hidden,false);assert.equal(f.ui.submitButton.disabled,true);
   f.operation('pending');assert.equal(f.ui.operation.status,status);
  }
 });
 await check('network uncertainty remains locked and matching later terminal state can resolve it',async()=>{
  const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.creates[0].reject(Error('lost'));await task;assert.equal(f.ui.operation.status,'unconfirmed');f.ui.setState(state());f.ui.back();await f.ui.submit();assert.equal(f.creates.length,1);assert.match(f.ui.status.textContent,/结果不明.*不会自动重发/);
  f.operation('created_unverified');assert.equal(f.ui.operation.status,'created_unverified');f.ui.back();assert.equal(f.ui.backButton.disabled,true);
 });
 await check('authoritative unknown is terminal while local HTTP unknown can accept real results',async()=>{
  for(const status of ['created_unverified','name_taken','slot_occupied','cancelled']){
   const locked=await prepare(fixture());finish(locked);const task=locked.ui.submit();locked.operation('unconfirmed',uuid(1),{sent:true});
   const before=locked.ui.status.textContent;locked.operation(status,uuid(1),{sent:true,listed:true});assert.equal(locked.ui.operation.status,'unconfirmed');assert.equal(locked.ui.operation.authoritative,true);assert.equal(locked.ui.status.textContent,before);assert.equal(locked.ui.submitButton.disabled,true);assert.equal(locked.ui.backButton.disabled,true);
   locked.creates[0].resolve({status:'not_submitted',message:'late'});await task;assert.equal(locked.ui.operation.status,'unconfirmed');
   const local=await prepare(fixture());finish(local);const failed=local.ui.submit();local.creates[0].reject(Error('lost'));await failed;assert.equal(local.ui.operation.status,'unconfirmed');assert.notEqual(local.ui.operation.authoritative,true);
   local.operation(status,uuid(1),{sent:status!=='cancelled'});assert.equal(local.ui.operation.status,status);assert.equal(local.ui.operation.authoritative,true);
  }
 });
 await check('known rejection keeps this Manager locked; returning permits only another login to prepare',async()=>{
  for(const status of ['name_taken','slot_occupied','cancelled']){
   const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.operation(status);f.ui.backButton.onclick();assert.equal(f.ui.draft,null);
   f.choose(2);await f.ui.prepare();await f.ui.submit();assert.equal(f.creates.length,1);assert.equal(f.ui.prepareButton.disabled,true);assert.match(f.ui.status.textContent,/重新登录/);
   f.creates[0].resolve({status:'not_submitted',message:'late'});await task;assert.equal(f.ui.operation.status,status);
   f.ui.setState(state({epoch:8},{epoch:8,creation_templates:ready()}));f.choose(2);await f.ui.prepare();assert.ok(f.ui.draft);
  }
 });
 await check('server occupied slot and Manager remain blocked across repeated snapshots',async()=>{
  const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.operation('slot_occupied');f.ui.back();f.ui.setState(state({}, {creation_templates:ready()}));
  f.choose(1);await f.ui.prepare();assert.equal(f.ui.draft,null);assert.equal(f.ui.slots[1].input.disabled,true);assert.match(f.ui.slots[1].text.textContent,/服务器报告已占用/);
  f.creates[0].resolve({});await task;f.ui.setState(state({phase:'offline'}));f.ui.setState(state({}, {creation_templates:ready()}));f.choose(2);await f.ui.prepare();assert.equal(f.ui.draft,null);assert.equal(f.ui.prepareButton.disabled,true);
  f.ui.setState(state({epoch:8},{epoch:8,selection_id:3,creation_templates:ready()}));f.choose(1);await f.ui.prepare();assert.equal(f.ui.selectedSlot,1);assert.ok(f.ui.draft);
 });
 await check('old template replies cannot reopen after return, new epoch, new id, roster or phase',async()=>{
  for(const change of ['back','epoch','id','roster','phase'])for(const response of ['resolve','reject']){
   const f=fixture();f.choose(1);const task=f.ui.prepare();
   if(change==='back')f.ui.back();else if(change==='epoch')f.ui.setState(state({epoch:8},{epoch:8}));else if(change==='id')f.ui.setState(state({}, {selection_id:3}));else if(change==='roster')f.ui.setState(state({}, {characters:[character(),character(1)]}));else f.ui.setState(state({phase:'online'}));
   const before=f.ui.status.textContent;f.templates[0][response](response==='resolve'?ready():Error('late'));await task;assert.equal(f.ui.draft,null);assert.equal(f.ui.status.textContent,before);assert.equal(f.creates.length,0);
  }
 });
 await check('return while templates load does not reopen on synchronized ready; cached deliberate prepare works',async()=>{
  const f=fixture();f.choose(1);const task=f.ui.prepare();f.ui.backButton.onclick();f.ui.setState(state({}, {creation_templates:ready()}));assert.equal(f.ui.draft,null);
  f.templates[0].resolve(ready());await task;assert.equal(f.ui.draft,null);f.choose(2);await f.ui.prepare();assert.equal(f.ui.draft.type,0);assert.equal(f.templates.length,1);
 });
 await check('synchronized template completion overrides stale HTTP; duplicate snapshot preserves editing',async()=>{
  const f=fixture();f.choose(1);const task=f.ui.prepare();f.ui.setState(state({}, {creation_templates:ready()}));f.name('KeepMe');f.ui.statControls.aim.plus.onclick();f.ui.setState(state({}, {creation_templates:ready()}));assert.equal(f.ui.draft.name,'KeepMe');assert.equal(f.ui.draft.remaining,1);
  f.templates[0].reject(Error('late'));await task;assert.equal(f.ui.draft.name,'KeepMe');assert.equal(f.ui.templateStatus,'ready');
 });
 await check('invalid templates reject missing reordered extra wrong type and u16 fields',async()=>{
  const cases=[rows().slice(0,3),rows().reverse(),[...rows(),rows()[0]],rows().map(r=>({...r,head:1})),rows().map(r=>({...r,points:true})),rows().map(r=>({...r,str:65536})),rows().map(r=>({...r,dex:-1})),rows().map(r=>({...r,aim:1.5}))];
  for(const data of cases){const f=await prepare(fixture(),data);assert.equal(f.ui.draft,null);assert.equal(f.ui.templateStatus,'unavailable');await f.ui.prepare();assert.equal(f.templates.length,1)}
 });
 await check('failed templates unavailable prohibits blind retry and error text is not reflected',async()=>{
  const f=fixture();f.choose(1);const task=f.ui.prepare();f.templates[0].reject(Error('SECRET'));await task;assert.match(f.ui.status.textContent,/模板不可用/);assert.doesNotMatch(f.ui.status.textContent,/SECRET/);f.ui.back();f.choose(2);await f.ui.prepare();assert.equal(f.templates.length,1);assert.equal(f.ui.draft,null);
 });
 await check('template or full roster change clears complete draft and cannot free pending operation',async()=>{
  for(const change of ['template','roster']){
   const f=await prepare(fixture());finish(f);const changed=rows();changed[0].points++;
   f.ui.setState(state({},change==='template'?{creation_templates:ready(changed)}:{characters:[character(0,{level:78})],creation_templates:ready()}));assert.equal(f.ui.draft,null);assert.equal(f.ui.selectedSlot,null);
   f.choose(1);await f.ui.prepare();finish(f);const task=f.ui.submit();f.ui.setState(state({}, {characters:[character(),character(1)]}));assert.equal(f.ui.draft,null);assert.equal(f.ui.operation.status,'pending');await f.ui.submit();f.creates[0].reject(Error('late'));await task;assert.equal(f.creates.length,1);
  }
 });
 await check('old creation HTTP and operations cannot affect changed context or current request',async()=>{
  for(const change of ['epoch','id','phase']){
   const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.ui.setState(change==='epoch'?state({epoch:8},{epoch:8}):change==='id'?state({}, {selection_id:3}):state({phase:'offline'}));const before=f.ui.status.textContent;
   f.creates[0].reject(Error('old'));await task;assert.equal(f.ui.status.textContent,before);if(change==='phase')assert.equal(f.ui.operation.status,'pending');else assert.equal(f.ui.operation,null);
  }
  const f=await prepare(fixture());finish(f);const task=f.ui.submit();for(const extra of [{epoch:6},{selection_id:1},{request_id:uuid(2)},{request_id:'bad'}])f.operation('created_unverified',uuid(1),extra);assert.equal(f.ui.operation.status,'pending');f.creates[0].resolve({});await task;
 });
 await check('phase exit clears draft and late HTTP but cannot unlock same-identity pending submission',async()=>{
  const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.ui.setState(state({phase:'offline'}));assert.equal(f.ui.draft,null);assert.equal(f.ui.panel.hidden,true);
  f.ui.setState(state({}, {creation_templates:ready()}));f.creates[0].reject(Error('late'));await task;assert.equal(f.ui.operation.status,'pending');f.choose(1);await f.ui.prepare();await f.ui.submit();assert.equal(f.creates.length,1);assert.equal(f.ui.prepareButton.disabled,true);
  f.ui.setState(state({}, {selection_id:3,creation_templates:ready()}));assert.equal(f.ui.operation,null);f.choose(1);await f.ui.prepare();assert.ok(f.ui.draft);
 });
 await check('initial current operation locks refreshed UI; stale identities are ignored',async()=>{
  const f=fixture({initial:state({creation_operation:{epoch:7,selection_id:2,request_id:uuid(9),status:'unconfirmed'}})});assert.equal(f.ui.prepareButton.disabled,true);assert.match(f.ui.status.textContent,/结果不明/);
  f.ui.setState(state({epoch:6},{epoch:6}));f.ui.setState(state({}, {selection_id:1}));assert.equal(f.ui.selection.selection_id,2);assert.equal(f.ui.operation.request_id,uuid(9));
 });
 await check('invalid complete roster and context fail closed, never synthesize an empty slot',async()=>{
  for(const patch of [{epoch:6},{selection_id:0},{status:'submitted'},{characters:[character(),character()]},{characters:[character(3)]},{characters:[character(0,{stats:[1,2,3,4]})]},{characters:[character(0,{pets:[{slot:0,resource:65536}]})]},{characters:[{slot:0,name:'partial'}]},{characters:null}]){
   const f=fixture({initial:state({},patch)});f.choose(1);await f.ui.prepare();assert.equal(f.templates.length,0);assert.equal(f.ui.valid,false);assert.equal(f.ui.prepareButton.disabled,true);
  }
 });
 await check('zero-budget templates work and saturated attributes never invent spending room',async()=>{
  const data=rows();data[0].points=0;const f=await prepare(fixture(),data);f.name('Zero');assert.equal(f.ui.submitButton.disabled,false);for(const c of Object.values(f.ui.statControls))assert.equal(c.plus.disabled,true);
  const saturated=rows();Object.assign(saturated[0],{str:65535,dex:65535,aim:65535,luck:65535});const g=await prepare(fixture(),saturated);g.name('Full');assert.equal(g.ui.submitButton.disabled,true);assert.equal(g.ui.draft.remaining,2);
 });
 await check('validator not_submitted retires only local pending UUID and preserves editable complete draft',async()=>{
  const f=await prepare(fixture());finish(f);assert.match(f.ui.status.textContent,/草稿已准备好/);assert.doesNotMatch(f.ui.status.textContent,/请分配全部/);
  const before=clone(f.ui.draft),task=f.ui.submit();f.creates[0].resolve({status:'not_submitted',message:'名称不符合过滤规则'});await task;
  assert.equal(f.ui.operation,null);assert.deepEqual(clone(f.ui.draft),before);assert.equal(f.ui.submitButton.disabled,false);assert.match(f.ui.status.textContent,/创建未提交.*名称不符合过滤规则.*修改/);assert.equal(f.ui.retired.has(uuid(1)),true);
  f.operation('pending',uuid(1));assert.equal(f.ui.operation,null);f.name('Corrected');const next=f.ui.submit();assert.equal(f.creates[1].body.request_id,uuid(2));f.creates[1].resolve({});await next;
 });
 await check('ordinary HTTP rejection is unknown even with serverRejected marker',async()=>{
  const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.creates[0].reject(Object.assign(Error('rejected'),{serverRejected:true}));await task;
  assert.equal(f.ui.operation.status,'unconfirmed');assert.equal(f.ui.submitButton.disabled,true);assert.doesNotMatch(f.ui.status.textContent,/rejected/);
 });
 await check('every authoritative operation dominates late not_submitted including queued and pending',async()=>{
  for(const status of ['prepared','queued','pending','created_unverified','name_taken','slot_occupied','unconfirmed','cancelled']){
   const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.operation(status,uuid(1),{sent:!['prepared','queued','cancelled'].includes(status)});const before=f.ui.status.textContent;
   f.creates[0].resolve({status:'not_submitted',message:'late validator'});await task;assert.equal(f.ui.operation.status,status);assert.equal(f.ui.status.textContent,before);assert.equal(f.ui.submitButton.disabled,true);assert.equal(f.ui.retired.has(uuid(1)),false);
  }
 });
 await check('queued refresh advances to sent and terminal; listed evidence upgrades without regressions',async()=>{
  for(const status of ['prepared','queued']){
   const f=fixture({initial:state({}, {creation_operation:{epoch:7,selection_id:2,request_id:uuid(3),status,phase:'queued',sent:false},creation_templates:ready()})});
   f.choose(1);await f.ui.prepare();assert.equal(f.ui.prepareButton.disabled,true);assert.match(f.ui.status.textContent,/排队.*尚未发送/);
   f.operation('pending',uuid(3),{sent:true});assert.equal(f.ui.operation.status,'pending');assert.equal(f.ui.operation.sent,true);
   f.operation('prepared',uuid(3),{sent:false});assert.equal(f.ui.operation.status,'pending');f.operation('cancelled',uuid(3),{sent:false});assert.equal(f.ui.operation.status,'pending');
   f.operation('created_unverified',uuid(3),{sent:true,listed:false});f.operation('created_unverified',uuid(3),{sent:true,listed:true});assert.equal(f.ui.operation.listed,true);assert.match(f.ui.status.textContent,/服务器已列出.*存档尚未核验/);
   f.operation('pending',uuid(3));f.operation('created_unverified',uuid(3),{sent:false,listed:false});assert.equal(f.ui.operation.sent,true);assert.equal(f.ui.operation.listed,true);
  }
 });
 await check('old validator responses cannot rewrite new epoch selection or phase',async()=>{
  for(const change of ['epoch','id','phase']){
   const f=await prepare(fixture());finish(f);const task=f.ui.submit();f.ui.setState(change==='epoch'?state({epoch:8},{epoch:8}):change==='id'?state({}, {selection_id:3}):state({phase:'offline'}));
   const before=f.ui.status.textContent;f.creates[0].resolve({status:'not_submitted',message:'old validator'});await task;assert.equal(f.ui.status.textContent,before);assert.equal(f.ui.retired.has(uuid(1)),false);
  }
 });
 await check('previous unknown persists across epochs; unavailable blocks preparation without fake operation',async()=>{
  for(const [field,value,pattern] of [['creation_previous',{epoch:6,selection_id:1,request_id:uuid(8),status:'unconfirmed',sent:true},/此前创建结果不明/],['creation_unavailable',true,/创建记录暂不可用，请先核对本地记录/]]){
   const f=fixture({initial:state({}, {[field]:value,creation_templates:ready()})});f.choose(1);await f.ui.prepare();assert.equal(f.ui.draft,null);assert.equal(f.ui.operation,null);assert.match(f.ui.status.textContent,pattern);
   f.ui.setState(state({epoch:8},{epoch:8,creation_templates:ready()}));f.choose(1);await f.ui.prepare();assert.equal(f.ui.prepareButton.disabled,true);assert.match(f.ui.status.textContent,pattern);
  }
 });
 await check('last listed result on new list is safe text, blocks same Manager, permits new epoch',async()=>{
  const result={epoch:7,selection_id:2,request_id:uuid(4),status:'created_unverified',sent:true,listed:true,name:'<Hero>'};
  const f=fixture({initial:state({}, {selection_id:3,creation_last_result:result,creation_templates:ready()})});assert.match(f.ui.resultStatus.textContent,/服务器已列出角色 <Hero>，存档尚未核验/);assert.equal(f.ui.prepareButton.disabled,true);assert.equal(f.ui.operation,null);
  f.ui.setState(state({epoch:8},{epoch:8,selection_id:4,creation_last_result:result,creation_templates:ready()}));f.choose(1);await f.ui.prepare();assert.ok(f.ui.draft);finish(f);assert.equal(f.ui.submitButton.disabled,false);assert.equal(f.creates.length,0);
 });
 await check('normal world-player create callback posts exact body and guards epoch or ready without network',async()=>{
  const player=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');const callback=player.match(/onCreate:body=>(\{[^\n]+?\})\}/)[1];const calls=[];
  const live={epoch:7,ready:false,post(path,body){calls.push({path,body});return Promise.resolve({status:'not_submitted'})}};
  const create=vm.runInNewContext('(body=>'+callback+')',{live});const body={epoch:7,selection_id:2,request_id:uuid(1)};await create(body);assert.equal(calls[0].path,'/api/characters/create');assert.equal(calls[0].body,body);
  assert.throws(()=>create({...body,epoch:6}));live.ready=true;assert.throws(()=>create(body));assert.equal(calls.length,1);
 });
 console.log(`CharacterCreationUI: ${groups} synthetic groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
