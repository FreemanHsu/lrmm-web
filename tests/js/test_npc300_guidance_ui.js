'use strict';
// Entirely synthetic transport; receipts below are produced by the real pure model.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),{spawnSync}=require('node:child_process');
const {test}=require('node:test');
const copy=x=>JSON.parse(JSON.stringify(x));
const python=String.raw`
import json,struct,itertools
from npc300_guidance import GuidanceIntent,_reply_bytes
ID='00000000-0000-4000-8000-000000000001'
rows=[]
def run(action,qs,branch,updates=(),mode=None):
    expected=dict(quests=qs,gold=123,inventory=dict(pocket={},equipment={}))
    m=GuidanceIntent(ID,action,expected,npc=3,sequence=10)
    stages=[m.public()]
    m.mark_write_started(sequence=11)
    stages.append(m.public())
    for q,s in updates:
        m.observe(struct.pack('<BHB',0x42,q,s),sequence=12+len(stages))
        stages.append(m.public())
    if branch:
        m.observe(_reply_bytes(3,branch),sequence=20+len(stages))
        stages.append(m.public())
    if mode:
        m.finish(mode)
        stages.append(m.public())
    for op in stages:
        op.update(epoch=9,npc_key='5:3',revision=7,write_started=op['may_have_sent'])
    rows.append(dict(action=action,expected=expected,operations=stages))
for qs in ({},{'165':1},{'167':1},{'165':1,'167':1},{'165':2,'167':255}):
    run('check_passage',qs,'no_pass')
    run('check_passage',qs,'pass',[(int(q),2) for q in ('165','167') if qs.get(q)==1])
for state in [None]+list(range(256)):
    run('ask_guidance',{} if state is None else {'165':state},'guidance',[] if state==1 else [(165,1)])
run('check_passage',{'165':1,'167':1},'pass',[(165,2)])
run('ask_guidance',{},'guidance',[],mode='unconfirmed')
run('ask_guidance',{'165':1},None,[(165,1)])
run('check_passage',{'165':1},'no_pass',[(165,2)])
run('check_passage',{},None,mode='unconfirmed')
for order in itertools.permutations(['a7','165','167']):
    expected=dict(quests={'165':1,'167':1},gold=123,inventory=dict(pocket={},equipment={}))
    m=GuidanceIntent(ID,'check_passage',expected,npc=3,sequence=10)
    m.mark_write_started(sequence=11)
    stages=[m.public()]
    for i,kind in enumerate(order):
        m.observe(_reply_bytes(3,'pass') if kind=='a7' else struct.pack('<BHB',0x42,int(kind),2),sequence=12+i)
        stages.append(m.public())
    for op in stages:
        op.update(epoch=9,npc_key='5:3',revision=7,write_started=op['may_have_sent'])
    rows.append(dict(action='check_passage',expected=expected,operations=stages))
print(json.dumps(rows,ensure_ascii=False))
`;
const fixtureRun=spawnSync(process.env.PYTHON||'python3',['-B','-c',python],{cwd:path.resolve(__dirname,'../..'),env:{...process.env,PYTHONPATH:'gateway',PYTHONDONTWRITEBYTECODE:'1'},encoding:'utf8'});
assert.equal(fixtureRun.status,0,fixtureRun.stderr);
const fixtures=JSON.parse(fixtureRun.stdout);
const vector=(action='check_passage',qs={'165':1,'167':1},result='quests_completed')=>fixtures.find(f=>f.action===action&&JSON.stringify(f.expected.quests)===JSON.stringify(qs)&&f.operations.at(-1).result===result);
const ID='00000000-0000-4000-8000-000000000001';
class Element{
 constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.textContent='';this.hidden=false;this.disabled=false}
 appendChild(n){this.children.push(n);return n}
 setAttribute(k,v){this[k]=v}
 set innerHTML(_){throw Error('HTML execution forbidden')}
}
function setup(f=vector()){
 let world={map:'113',entry_generation:4,player:{entity_id:1,name:'tester',type:0,gold:123},quests:copy(f.expected.quests),quests_snapshot_complete:true,inventory:copy(f.expected.inventory),entities:{'5:3':{key:'5:3',kind:5,id:3,resource:300,cell:[63,41],entry_generation:4}}};
 let menu={npc:3,resource:300,revision:7,request_id:'read-1',text:'实际菜单',options:[{id:f.action==='check_passage'?2:32,text:'原选项',text_encoding_valid:true}]};
 let state={candidate:{epoch:9,npc_key:'5:3',expected_resource:300,revision:7,action:f.action,expected:copy(f.expected)},operation:null},entry=4,gate='',ids=0,renders=0,refreshes=0,eventId=10;
 const calls=[],container=new Element('section');container.ownerDocument={createElement:tag=>new Element(tag)};
 const window={crypto:{randomUUID:()=> '00000000-0000-4000-8000-'+String(++ids).padStart(12,'0')}};
 vm.runInContext(fs.readFileSync(path.resolve(__dirname,'../../web/npc300-guidance-ui.js'),'utf8'),vm.createContext({window}));
 const live={epoch:9,generation:2,lastId:10,ready:true,post:(url,body)=>new Promise((resolve,reject)=>calls.push({url,body:copy(body),resolve,reject})),refresh:()=>{refreshes++}};
 const ui=new window.NPC300GuidanceUI({root:container,live,getWorld:()=>world,getState:()=>state,getDialog:()=>menu,getEntry:()=>entry,gate:()=>gate,render:()=>renders++});ui.sync();
 const api={ui,live,calls,container,f,get world(){return world},set world(x){world=x},get menu(){return menu},set menu(x){menu=x},get state(){return state},set state(x){state=x},get entry(){return entry},set entry(x){entry=x},set gate(x){gate=x},get ids(){return ids},get refreshes(){return refreshes},get renders(){return renders},
 preview(){return ui.preview(menu)},sync(){return ui.sync()},event(s,patch={},stream=live.generation){state=s;return ui.event({type:'npc300_guidance',id:++eventId,epoch:9,state:s,...patch},stream)},
 result(o,patch={}){return api.event({candidate:null,operation:copy(o)},patch)},finish(){const o=copy(f.operations.at(-1));o.request_id=calls.at(-1)?.body.request_id||ID;return o}};
 return api;
}
test('scoped constructor, UMD, preview/cancel zero transport and exact seven-field single POST',async()=>{
 assert.equal(typeof require('../../web/npc300-guidance-ui.js'),'function');
 const x=setup(),before=copy(x.world);assert.equal(x.preview(),true);assert.equal(x.ui.busy,true);assert.match(x.ui.nodes.details.textContent,/165、167.*不消耗/);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ids,0);
 x.preview();const pending=x.ui.confirm();await x.ui.confirm();x.ui.cancel();assert.equal(x.calls.length,1);assert.equal(x.calls[0].url,'/api/quests/npc300-guidance');assert.deepEqual(Object.keys(x.calls[0].body).sort(),['epoch','npc_key','expected_resource','revision','action','expected','request_id'].sort());assert.equal(x.calls[0].body.request_id,ID);assert.equal(x.ui.busy,true);assert.equal(x.ui.nodes.details.hidden,true);
 x.calls[0].resolve(x.finish());await pending;assert.equal(x.ui.busy,false);assert.deepEqual(x.world,before);assert.equal(x.preview(),false);assert.match(x.ui.nodes.status.textContent,/任务165、任务167完成/);
});
test('all real model stages and every u8 guidance before-state validate with truthful outcomes',()=>{
 for(const f of fixtures){
  const x=setup(f);
  for(const o of f.operations){assert.equal(x.result(o),true,JSON.stringify(o));assert.equal(x.ui.invalid,false)}
  const op=f.operations.at(-1);
  if(op.status==='confirmed'){assert.equal(x.ui.busy,false);assert.match(x.ui.nodes.status.textContent,/已确认/)}
  if(op.result==='already_active'){assert.match(x.ui.nodes.status.textContent,/仍在进行中/);assert.doesNotMatch(x.ui.nodes.status.textContent,/已确认.*开始/)}
  if(op.result==='no_pass')assert.match(x.ui.nodes.status.textContent,/继续咨询/);
  if(op.result==='passage_approved')assert.match(x.ui.nodes.status.textContent,/没有任务状态变更/);
  assert.match(x.ui.nodes.status.textContent,/保存结果尚未核验/);
 }
});
test('strict receipt fields, branch/result/evidence/write flags never allow forged success',async()=>{
 const base=vector().operations.at(-1);
 const edits=[o=>delete o.may_have_sent,o=>o.extra=true,o=>o.kind='quest_action',o=>o.request_id='invalid id',o=>o.action='ask_guidance',o=>o.resource=251,o=>o.npc=4,o=>o.choice=22,o=>o.epoch=8,o=>o.npc_key='5:4',o=>o.revision=8,o=>o.initial_sequence=-1,o=>o.write_sequence=9,o=>o.write_started=false,o=>o.may_have_sent=false,o=>o.persistence_verified=true,o=>o.branch='guidance',o=>o.result='started',o=>o.status='reply_observed',o=>o.observed=null,o=>delete o.observed.quests['167'],o=>o.observed.quests['166']=2,o=>o.observed.quests['165']=1,o=>o.observed.dialog.items[0].text='success',o=>o.observed.dialog.options[0].id=12,o=>o.observed.dialog.items[1].text_encoding_valid=false,o=>o.observed.dialog.text='bad',o=>o.expected.gold++,o=>o.prior_session=true];
 for(const edit of edits){const x=setup();x.preview();const p=x.ui.confirm(),bad=copy(base);edit(bad);x.calls[0].resolve(bad);await p;assert.equal(x.ui.busy,true,JSON.stringify(bad));assert.equal(x.ui.state.operation,null);assert.equal(x.refreshes,1);assert.doesNotMatch(x.ui.nodes.status.textContent,/已确认.*完成/)}
 const misleading=[['ask_guidance',{},'started'],['ask_guidance',{'165':2},'restarted'],['check_passage',{'165':1},'quests_completed']];
 for(const [action,qs,result] of misleading){const f=vector(action,qs,result),x=setup(f),bad=copy(f.operations.at(-1));bad.observed.quests={};x.result(bad);assert.equal(x.ui.invalid,true)}
});
test('source objects, menu source, complete before-image and generation drift cancel before write',async()=>{
 const changes=[x=>x.live.epoch++,x=>x.live.generation++,x=>x.entry++,x=>x.world=copy(x.world),x=>x.world.player=copy(x.world.player),x=>x.world.player.entity_id++,x=>x.world.player.name='other',x=>x.world.map='017',x=>x.world.quests_snapshot_complete=false,x=>x.world.quests['65535']=255,x=>x.world.player.gold++,x=>x.world.inventory.pocket['0']={slot:0,item:1,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0},x=>x.world.entities['5:3']=copy(x.world.entities['5:3']),x=>x.world.entities['5:3'].cell=copy(x.world.entities['5:3'].cell),x=>x.world.entities['5:3'].cell[0]++,x=>x.world.entities['5:3'].entry_generation++,x=>x.menu=copy(x.menu),x=>x.menu.revision++,x=>x.menu.request_id='other',x=>x.menu.options.push(copy(x.menu.options[0])),x=>x.menu.options[0].id=22,x=>x.state.candidate=copy(x.state.candidate),x=>x.state.candidate.expected=copy(x.state.candidate.expected),x=>x.world.quests=copy(x.world.quests),x=>x.world.inventory=copy(x.world.inventory),x=>x.menu.options=copy(x.menu.options),x=>x.state.candidate.expected.gold++,x=>x.live.ready=false];
 for(const change of changes){const x=setup();assert.equal(x.preview(),true);change(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();assert.equal(x.ui.preview(copy(x.menu)),false);
});
test('observed ABA cancels permanently even when old object/value returns',async()=>{
 for(const slot of ['world','menu','candidate','npc','cell']){
  const x=setup();x.preview();
  const target=slot==='candidate'?x.state:slot==='npc'?x.world.entities:slot==='cell'?x.world.entities['5:3']:x;
  const key=slot==='candidate'?'candidate':slot==='npc'?'5:3':slot,old=target[key];target[key]=copy(old);x.ui.paint();target[key]=old;
  await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.draft,null);
 }
 const x=setup();x.preview();const n=copy(x.state);n.candidate.revision++;x.event(n);x.state.candidate.revision--;x.menu.revision=7;await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('shared gate, disconnected/invalid state, log capacity and full arbitrary u8 quest table',()=>{
 const x=setup();let count=0;x.ui.v.gate=()=>{count++;assert.equal(typeof x.ui.busy,'boolean');return ''};assert.equal(x.ui.busy,false);assert.equal(count,0);assert.equal(x.preview(),true);
 x.ui.cancel();for(const v of [null,false,undefined,'正在移动']){x.ui.v.gate=()=>v;assert.equal(x.preview(),false)}
 x.ui.v.gate=()=>'';x.live.ready=false;assert.equal(x.preview(),false);x.live.ready=true;x.state={candidate:null};x.sync();assert.equal(x.ui.busy,true);
 for(const len of [199,200,201]){const y=setup(vector('ask_guidance',{},'started'));y.world.quests=Object.fromEntries(Array.from({length:len},(_,i)=>[String(i+1000),i%256]));y.state.candidate.expected.quests=copy(y.world.quests);y.sync();assert.equal(y.preview(),len<200)}
 const y=setup();y.world.quests=Object.fromEntries(Array.from({length:1865},(_,i)=>[String(i),i%256]));y.state.candidate.expected.quests=copy(y.world.quests);y.sync();assert.equal(y.preview(),true);y.ui.cancel();y.world.quests['65535']=255;y.state.candidate.expected.quests=copy(y.world.quests);y.sync();assert.equal(y.preview(),false);
});
test('SSE terminal wins over late HTTP pending, error or contradictory result',async()=>{
 for(const late of ['pending','error','bad']){
  const x=setup();x.preview();const p=x.ui.confirm();x.result(x.finish());const text=x.ui.nodes.status.textContent;
  if(late==='error')x.calls[0].reject(Error('lost'));else x.calls[0].resolve(late==='pending'?x.f.operations[1]:{...x.finish(),result:'started'});
  await p;assert.equal(x.ui.busy,false);assert.equal(x.ui.nodes.status.textContent,text);assert.equal(x.refreshes,0);
 }
});
test('HTTP terminal wins over stale SSE and ordered events reject old epoch/stream/id/request',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm();x.calls[0].resolve(x.finish());await p;const text=x.ui.nodes.status.textContent;
 for(const patch of [{id:10},{epoch:8},{stream:1},{}])x.result(x.f.operations[1],patch);
 assert.equal(x.ui.nodes.status.textContent,text);assert.equal(x.ui.state.operation.status,'confirmed');
 x.result({...x.finish(),request_id:'old',revision:6});assert.equal(x.ui.state.operation.request_id,ID);
 const newer=copy(x.state);newer.candidate={...x.calls[0].body,revision:9};delete newer.candidate.request_id;newer.operation=x.finish();x.menu.revision=9;x.event(newer);assert.equal(x.preview(),true);const p2=x.ui.confirm();x.result(x.finish());x.calls[1].resolve(x.finish());await p2;assert.equal(x.calls.length,2);
});
test('unknown HTTP keeps flight and busy, refreshes once, never retries, pending close only hides',async()=>{
 for(const reject of [true,false]){
  const x=setup();x.preview();const p=x.ui.confirm(),token=x.ui.flight;
  if(reject)x.calls[0].reject(Object.assign(Error('network'),{serverRejected:true}));else x.calls[0].resolve({});
  await p;assert.equal(x.ui.flight,token);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);x.ui.cancel();x.ui.paint();await x.ui.confirm();await x.ui.refreshOnce();assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);assert.equal(x.ui.nodes.details.hidden,true);
  x.result(x.finish());assert.equal(x.ui.busy,false);
 }
});
test('clear and same-epoch new world isolate old flight; history never confirms new operation',async()=>{
 for(const clear of [false,true]){
  const x=setup();x.preview();const p=x.ui.confirm();const old=x.finish();
  if(clear)x.ui.clear();x.world=copy(x.world);x.entry++;x.state={candidate:{...copy(x.calls[0].body),revision:8},operation:null};delete x.state.candidate.request_id;x.menu=copy(x.menu);x.menu.revision=8;x.sync();
  assert.equal(x.preview(),true);const p2=x.ui.confirm();x.calls[0].resolve(old);await p;assert.equal(x.ui.flight.body.request_id,x.calls[1].body.request_id);assert.equal(x.ui.state.operation,null);
  x.calls[1].resolve({...old,revision:8,request_id:x.calls[1].body.request_id});await p2;assert.equal(x.ui.busy,false);
 }
 const x=setup();const history={...copy(x.f.operations.at(-1)),prior_session:true};x.state.operation=history;x.sync();assert.equal(x.ui.busy,false);assert.match(x.ui.nodes.history.textContent,/此前记录/);assert.equal(x.preview(),true);
});
test('fresh authoritative sync rebuilds pending/terminal after stream and world replacement',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm();x.calls[0].reject(Error('unknown'));await p;
 x.live.generation++;x.world=copy(x.world);x.state={candidate:null,operation:copy(x.f.operations[1])};x.sync();assert.equal(x.ui.busy,true);assert.equal(x.ui.state.operation.status,'pending');
 x.result(x.finish());assert.equal(x.ui.busy,false);
});
test('unconfirmed receipt refreshes once; HTML-like conflict reply is literal with no selectable 22',()=>{
 const x=setup(),o=copy(x.f.operations[1]);o.status='conflict';o.observed={quests:{},dialog:{npc:3,items:[{id:0,text:'<img src=x onerror=bad()>',text_encoding_valid:true},{id:22,text:'立即出发',text_encoding_valid:true}],text:'<img src=x onerror=bad()>',text_encoding_valid:true,options:[{id:22,text:'立即出发',text_encoding_valid:true}]}};
 x.result(o);assert.equal(x.ui.invalid,false);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.ok(x.ui.nodes.status.textContent.includes('<img src=x onerror=bad()>'));assert.equal(x.container.children.filter(n=>n.tagName==='BUTTON').length,3);assert.equal(x.ui.nodes.preview.disabled,true);x.result(o);assert.equal(x.refreshes,1);
});
test('paint does not call parent render and busy never calls gate',()=>{
 const x=setup(),n=x.renders;x.ui.paint();assert.equal(x.renders,n);x.ui.v.gate=()=>{throw Error('busy recursed')};assert.equal(x.ui.busy,false);
});


test('missing capability leaves old workflows unlocked; invalid explicit shape stays closed',()=>{
 const x=setup();x.state=undefined;x.sync();assert.equal(x.ui.busy,false);assert.equal(x.preview(),false);
 x.state={candidate:null};x.sync();assert.equal(x.ui.busy,true);
 const y=setup();y.world=null;y.sync();assert.equal(y.ui.busy,false);
});
test('fresh same-epoch entry with reused revision is available; absent state cannot release a flight',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm();x.calls[0].resolve(x.finish());await p;
 const c=copy(x.calls[0].body);delete c.request_id;x.world=copy(x.world);x.entry++;x.state={candidate:c,operation:null};x.sync();assert.equal(x.preview(),true);
 const p2=x.ui.confirm();x.state=null;x.sync();assert.equal(x.ui.busy,true);x.calls[1].resolve({...x.finish(),request_id:x.calls[1].body.request_id});await p2;
});
test('new candidate can arrive before menu; old snapshot watermark cannot rewind current receipt',async()=>{
 const x=setup();const c=copy(x.state.candidate);c.action='ask_guidance';c.revision=9;
 x.event({candidate:c,operation:null});assert.equal(x.ui.canPreview(x.menu),false);x.menu={...x.menu,revision:9,options:[{id:32,text:'我要怎么做呢？',text_encoding_valid:true}]};assert.equal(x.ui.canPreview(x.menu),true);
 const y=setup();y.result(y.finish());const op=copy(y.ui.state.operation);y.state={candidate:null,operation:y.f.operations[1]};y.sync();assert.deepEqual(copy(y.ui.state.operation),op);
});

test('unconfirmed terminal never upgrades on a delayed complete receipt',async()=>{
 const x=setup();x.preview();const p=x.ui.confirm();const sealed={...copy(x.f.operations[1]),status:'unconfirmed'};x.result(sealed);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);
 x.result(x.finish());x.calls[0].resolve(x.finish());await p;assert.equal(x.ui.state.operation.status,'unconfirmed');assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);assert.doesNotMatch(x.ui.nodes.status.textContent,/已确认.*完成/);
});
