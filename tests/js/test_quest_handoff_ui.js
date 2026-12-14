'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const REPLY='很遗憾，我没有能够完全恢复，到马吉利塔 (X:100,Y:100)找占卜师阿娜斯吧，她可以帮助我';
const ID='00000000-0000-4000-8000-000000000001';
class Element{
 constructor(tag='div'){this.tagName=tag.toUpperCase();this.textContent='';this.hidden=false;this.disabled=false;this.value='';this.children=[]}
 set innerHTML(_){throw Error('HTML must never be interpreted')}
 replaceChildren(){this.children=[];this.value=''}
 appendChild(node){this.children.push(node)}
}
const candidate=(npc=3,revision=8)=>({epoch:9,npc_key:`5:${npc}`,expected_resource:251,revision,baseline_digest:'a'.repeat(64)});
const summary=(patch={})=>({profile:'npc251-tree-handoff-v1',available:true,reason:null,candidates:[candidate()],operations:[],storage_fault:false,blocks_actions:false,prevents_repeat:false,revision:8,...patch});
const state=()=>({epoch:9,entry_generation:4,last_event_id:10,ready:true,phase:'online',world:{map:'017',player:{name:'hero',type:0,entity_id:22},quests_snapshot_complete:true,quests:{'2':2},entities:{'5:3':{key:'5:3',kind:5,id:3,resource:251,cell:[125,87]}}},quest_handoff:summary()});
function op(body={...candidate(),request_id:ID},status='pending',patch={}){
 const result={kind:'quest_handoff',request_id:body.request_id,quest:2,npc:Number(body.npc_key.slice(2)),resource:251,choice:1,status,may_have_sent:true,initial_sequence:20,write_sequence:21,observed:null,hidden_count:null,hidden_write_verified:false,persistence_verified:false,original_epoch:body.epoch,entry_generation:4,npc_key:body.npc_key,candidate_revision:body.revision,baseline_digest:body.baseline_digest,operation_revision:2,journal_revision:2,delivery:'may_have_sent',reason:null,prior_session:false,storage_fault:false,...patch};
 if(['reply_observed','unexpected_reply'].includes(status)){result.operation_revision=3;result.journal_revision=3;result.observed={sequence:22,texts:[status==='reply_observed'?REPLY:'<img src=x onerror=alert(1)>另一个分支']};Object.assign(result,patch)}
 return result;
}
function setup(s=state()){
 const nodes=new Map(['candidate','select','preview','confirm','cancel','status','details'].map(k=>[k,new Element(k==='select'?'select':'div')]));
 const container={ownerDocument:{createElement:tag=>new Element(tag)},querySelector:selector=>{const m=/^\[data-role="quest-handoff-(\w+)"\]$/.exec(selector);assert.ok(m,'scoped selector');assert.ok(nodes.has(m[1]));return nodes.get(m[1])}};
 const calls=[];let current=s,shared='',renders=0,ids=0,eventId=10,ui;
 const window={crypto:{randomUUID:()=>`00000000-0000-4000-8000-${String(++ids).padStart(12,'0')}`}};
 const ctx=vm.createContext({window});vm.runInContext(fs.readFileSync(__dirname+'/../../web/quest-handoff-ui.js','utf8'),ctx);
 const live={epoch:9,generation:2,ready:true,post:(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}))};
 const options={root:container,live,getState:()=>current,gate:()=>shared,render:()=>{renders++}};
 ui=new window.QuestHandoffUI(options);ui.sync(s);
 const api={window,ui,live,options,calls,n:key=>nodes.get(key),get state(){return current},set state(x){current=x},get renders(){return renders},get ids(){return ids},set shared(x){shared=x},
  sync(next=current,generation=live.generation){current=next;ui.sync(next,generation)},
  event(value,patch={}){ui.event({type:'quest_handoff',epoch:live.epoch,id:++eventId,state:value,...patch})},
  result(result,patch={}){api.event(summary({available:false,candidates:[],operations:[result],blocks_actions:result.status==='pending'||result.status==='unconfirmed'&&!result.prior_session&&result.may_have_sent,prevents_repeat:result.may_have_sent,revision:9,...patch}))}};
 return api;
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('UMD constructor is scoped; preview/cancel never POST or generate IDs and never alter authority',async()=>{
 assert.equal(typeof require('../../web/quest-handoff-ui.js'),'function');
 const x=setup(),before=copy(x.state);assert.equal(x.ui.busy,false);assert.equal(x.ui.preview(),true);assert.equal(x.ui.busy,true);assert.equal(x.ids,0);assert.equal(x.n('confirm').disabled,false);
 assert.match(x.n('details').textContent,/可能更新任务进度.*提交一次.*不能撤销/);assert.doesNotMatch(x.n('details').textContent,/switch|digest|journal|251|choice/);
 x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ids,0);assert.equal(x.ui.busy,false);assert.equal(x.n('details').hidden,true);assert.deepEqual(x.state,before);
});
test('a later tree row invalidates a stale first handoff preview even before candidate refresh',async()=>{
 for(const id of [3,9,12]){
  const x=setup();assert.equal(x.ui.preview(),true);
  x.state.world.quests[id]=1;x.ui.paint();
  assert.equal(x.ui.draft,null);assert.equal(x.ui.preview(),false);
  await x.ui.confirm();assert.equal(x.calls.length,0);
  assert.match(x.n('status').textContent,/已有神树后续任务/);
 }
});
test('confirm posts exactly six frozen fields once; double click/cancel cannot retract flight',async()=>{
 const x=setup();x.ui.preview();const pending=x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ids,1);await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.preview(),false);
 assert.deepEqual(x.calls[0].body,{...candidate(),request_id:ID});assert.equal(x.calls[0].path,'/api/quests/tree-handoff');assert.match(x.n('status').textContent,/不能撤销/);assert.equal(x.ui.busy,true);
 x.calls[0].resolve(op());await pending;assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);assert.doesNotMatch(x.n('status').textContent,/已收到/);
});
test('only the exact tree reply may explain a blocked town hint, without granting a route',async()=>{
 const x=setup(),town=JSON.parse(fs.readFileSync(__dirname+'/../../web/world.json','utf8'));
 const collision=x.window.MapCollision=require('../../web/map-collision.js');
 assert.equal(collision.bytes(town.flags_b64,65536)[25700]&1,1);
 x.window.MAP_WORLDS={'057':town};
 x.ui.preview();const pending=x.ui.confirm();x.result(op(undefined,'reply_observed'));
 const status=()=>x.n('status').textContent;
 assert(status().includes(REPLY));assert.match(status(),/无法步行到达/);
 const original=town.flags_b64;
 for(const flags of [Buffer.alloc(65536,6).toString('base64'),'invalid',undefined,original]){
  town.flags_b64=flags;x.ui.paint();
  assert.equal(status().includes('无法步行到达'),flags===original);
  assert.match(status(),/暂不提供前往路线/);
 }
 town.map='017';x.ui.paint();assert.doesNotMatch(status(),/无法步行到达/);
 x.calls[0].resolve(op());await pending;
 assert.equal(x.ui.preview(),false);assert.equal(x.calls.length,1);
});
test('SSE exact reply wins over late HTTP pending, failure and conflicting terminal reply',async()=>{
 for(const late of ['pending','error','unexpected_reply']){
  const x=setup();x.ui.preview();const pending=x.ui.confirm();x.result(op(undefined,'reply_observed'));
  assert.equal(x.ui.busy,false);assert.match(x.n('status').textContent,/已收到神树的后续指引；保存结果尚未核验/);assert.ok(x.n('status').textContent.includes(REPLY));
  assert.match(x.n('status').textContent,/尚未核实占卜师的位置/);
  const text=x.n('status').textContent;
  if(late==='error')x.calls[0].reject(Error('lost'));else x.calls[0].resolve(op(undefined,late));await pending;
  assert.equal(x.n('status').textContent,text);assert.equal(x.ui.preview(),false);assert.equal(x.calls.length,1);
 }
});
test('HTTP terminal validates receipt without inventing hidden completion or new candidates',async()=>{
 const x=setup();x.ui.preview();const p=x.ui.confirm();x.calls[0].resolve(op(undefined,'reply_observed'));await p;
 assert.equal(x.ui.busy,false);assert.equal(x.ui.preview(),false);assert.match(x.n('status').textContent,/保存结果尚未核验/);assert.equal(x.ui.state.operations[0].hidden_count,null);
});
test('unexpected menu remains inert literal text; no option IDs or HTML are interpreted',async()=>{
 const x=setup();x.ui.preview();const p=x.ui.confirm(),r=op(undefined,'unexpected_reply',{observed:{sequence:22,texts:['<script>bad()</script>','是','否']}});x.result(r);x.calls[0].resolve(r);await p;
 assert.ok(x.n('status').textContent.includes('<script>bad()</script>\n是\n否'));assert.match(x.n('status').textContent,/不提供后续选项/);assert.equal(x.n('select').children.length,0);assert.equal(x.calls.length,1);assert.equal(x.ui.preview(),false);
});
test('transport failure and even HTTP rejection remain unknown until authoritative not_sent',async()=>{
 for(const error of [Error('lost'),Object.assign(Error('HTTP error'),{serverRejected:true})]){
  const x=setup();x.ui.preview();const p=x.ui.confirm();x.calls[0].reject(error);await p;assert.equal(x.ui.busy,true);assert.match(x.n('status').textContent,/可能已发送.*不会自动重发/);x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);
  const r=op(undefined,'unconfirmed',{delivery:'not_sent',may_have_sent:false,write_sequence:null,operation_revision:3,journal_revision:3});x.result(r,{prevents_repeat:false,blocks_actions:false});assert.equal(x.ui.busy,false);assert.match(x.n('status').textContent,/询问未发送/);
 }
});
test('HTTP unknown result keeps current flight busy until an authoritative summary settles source isolation',async()=>{
 const x=setup();x.ui.preview();const p=x.ui.confirm();const r=op(undefined,'unconfirmed');x.calls[0].resolve(r);await p;
 assert.equal(x.ui.busy,true);assert.equal(x.ui.preview(),false);assert.match(x.n('status').textContent,/可能已发送/);
 x.result(r);assert.equal(x.ui.flight,null);assert.equal(x.ui.busy,true);
});
test('durable marker failure may have sent with null write watermark is unknown, never success',()=>{
 const r=op(undefined,'unconfirmed',{write_sequence:null,storage_fault:true});const s=state();s.quest_handoff=summary({available:false,candidates:[],operations:[r],storage_fault:true,blocks_actions:true,prevents_repeat:true});
 const x=setup(s);assert.equal(x.ui.invalid,false);assert.equal(x.ui.busy,true);assert.match(x.n('status').textContent,/可能已发送/);assert.equal(x.ui.preview(),false);assert.equal(x.calls.length,0);
});
test('shared gate is bidirectional and busy never invokes the root gate',async()=>{
 const x=setup();let calls=0;x.ui.v.gate=()=>{calls++;assert.equal(typeof x.ui.busy,'boolean');return ''};assert.equal(x.ui.busy,false);assert.equal(calls,0);assert.equal(x.ui.preview(),true);
 // The constructor retains the injected gate; replace it at the injection point.
 for(const value of ['移动中',false,null,undefined]){x.ui.v.gate=()=>value;await x.ui.confirm();assert.equal(x.calls.length,0)}
 x.ui.v.gate=()=>{assert.equal(x.ui.busy,true);return ''};const p=x.ui.confirm();assert.equal(x.calls.length,1);x.calls[0].resolve(op());await p;
});
test('missing gate fails closed without locking unrelated actions',()=>{
 const x=setup();x.ui.v.gate=null;assert.equal(x.ui.preview(),false);assert.equal(x.ui.busy,false);
});
test('every frozen context/candidate/NPC mutation cancels preview with zero POST',async()=>{
 const edits=[x=>x.live.epoch++,x=>x.live.generation++,x=>x.state.entry_generation++,x=>x.state.world.player.name='other',x=>x.state.world.player.type++,x=>x.state.world.player.entity_id++,x=>x.state.world.map='057',x=>x.state.world=copy(x.state.world),x=>x.state.world.entities['5:3']=copy(x.state.world.entities['5:3']),x=>x.state.world.entities['5:3'].cell[0]++,x=>x.state.world.quests['2']=1,x=>x.state.world.quests_snapshot_complete=false,x=>{const c=candidate(3,9);c.baseline_digest='b'.repeat(64);x.event(summary({revision:9,candidates:[c]}))}];
 for(const edit of edits){const x=setup();assert.equal(x.ui.preview(),true);edit(x);await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.draft,null)}
});
test('same-valued server candidate ABA revision change cancels draft',async()=>{
 const x=setup();x.ui.preview();x.event(summary({revision:9,candidates:[candidate(3,9)]}));await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.draft,null);assert.equal(x.ui.preview(),true);assert.equal(x.ui.draft.candidate.revision,9);
});
test('sync cancels draft even same state; stale snapshot/event/epoch/stream cannot replace a reply',async()=>{
 const x=setup();x.ui.preview();x.sync();assert.equal(x.ui.draft,null);x.ui.preview();const p=x.ui.confirm();x.result(op(undefined,'reply_observed'));const text=x.n('status').textContent;
 const stale=summary();x.event(stale,{id:10});x.event(stale,{epoch:8});x.event(stale,{stream:1});x.ui.event({type:'quest_handoff',epoch:9,id:100,state:stale},1);x.ui.sync(state());assert.equal(x.n('status').textContent,text);
 x.calls[0].resolve(op());await p;assert.equal(x.n('status').textContent,text);
});
test('new entry releases current busy but preserves repeat guard and truthful prior history',async()=>{
 const x=setup();x.ui.preview();const p=x.ui.confirm();x.calls[0].reject(Error('lost'));await p;
 const s=state();s.entry_generation=5;s.last_event_id=30;s.quest_handoff=summary({available:false,candidates:[],operations:[op(undefined,'unconfirmed',{prior_session:true,operation_revision:3,journal_revision:3})],prevents_repeat:true});x.sync(s);
 assert.equal(x.ui.busy,false);assert.equal(x.ui.preview(),false);assert.match(x.n('status').textContent,/此前询问记录.*\n本次询问可能已发送/);assert.equal(x.calls.length,1);
});
test('clear and fresh empty same-character snapshot cannot silently permit another request',async()=>{
 const x=setup();x.ui.preview();const p=x.ui.confirm();x.live.generation++;x.ui.clear();const s=state();s.last_event_id=20;s.entry_generation=5;x.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.preview(),false);assert.match(x.n('status').textContent,/可能已发送/);
 x.calls[0].resolve(op(undefined,'reply_observed'));await p;assert.doesNotMatch(x.n('status').textContent,/已收到神树/);assert.equal(x.calls.length,1);
});
test('different character has no leaked history and late old promise cannot alter new flight',async()=>{
 const x=setup();x.ui.preview();const old=x.ui.confirm();x.live.generation++;x.ui.clear();const s=state();s.world.player.name='other';s.last_event_id=20;x.sync(s);assert.equal(x.ui.preview(),true);const now=x.ui.confirm();
 x.calls[0].resolve(op(undefined,'reply_observed'));await old;assert.equal(x.ui.flight.body.request_id,x.calls[1].body.request_id);assert.doesNotMatch(x.n('status').textContent,/已收到神树/);
 x.calls[1].resolve(op(x.calls[1].body,'unexpected_reply'));await now;assert.equal(x.ui.state.operations.length,1);assert.equal(x.ui.state.operations[0].request_id,x.calls[1].body.request_id);
});
test('hard reload shows history without POST, repeat prevention never becomes permanent global busy',()=>{
 for(const status of ['reply_observed','unexpected_reply','unconfirmed']){
  const s=state();s.quest_handoff=summary({available:false,candidates:[],operations:[op(undefined,status,{prior_session:true})],prevents_repeat:true});const x=setup(s);
  assert.equal(x.n('status').textContent.includes('尚未核实占卜师的位置'),status==='reply_observed');
  assert.equal(x.calls.length,0);assert.equal(x.ui.preview(),false);assert.equal(x.ui.busy,false);assert.equal(x.ids,0);
 }
});
test('terminal receipts and may_have_sent never regress on newer SSE',async()=>{
 for(const change of [r=>{r.status='pending';r.observed=null},r=>{r.delivery='not_sent';r.may_have_sent=false;r.write_sequence=null;r.observed=null;r.status='unconfirmed'},r=>{r.observed.texts=['fake']},r=>{r.baseline_digest='b'.repeat(64)}]){
  const x=setup();x.ui.preview();const p=x.ui.confirm(),r=op(undefined,'reply_observed');x.result(r);const changed=copy(r);changed.operation_revision=4;changed.journal_revision=4;change(changed);x.result(changed,{revision:10});assert.equal(x.ui.invalid,true);assert.equal(x.ui.state.operations[0].status,'reply_observed');assert.ok(x.n('status').textContent.includes(REPLY));
  assert.match(x.n('status').textContent,/尚未核实占卜师的位置/);x.calls[0].resolve(op());await p;
 }
});
test('malformed receipt/state boundaries fail closed and do not adopt success or hidden claims',()=>{
 const mutations=[s=>s.profile='other',s=>s.revision=true,s=>s.available='true',s=>s.storage_fault=1,s=>s.blocks_actions=0,s=>s.prevents_repeat=null,s=>s.extra=1,s=>s.reason='',s=>s.reason='x'.repeat(161),s=>s.operations[0].extra=1,s=>s.operations[0].request_id='not-uuid',s=>s.operations[0].quest=3,s=>s.operations[0].npc=true,s=>s.operations[0].npc_key='5:4',s=>s.operations[0].resource=262,s=>s.operations[0].choice=0,s=>s.operations[0].status='confirmed',s=>s.operations[0].status='cancelled',s=>s.operations[0].hidden_count=1,s=>s.operations[0].hidden_write_verified=true,s=>s.operations[0].persistence_verified=true,s=>s.operations[0].original_epoch=10,s=>s.operations[0].entry_generation=5,s=>s.operations[0].candidate_revision=-1,s=>s.operations[0].baseline_digest='A'.repeat(64),s=>s.operations[0].operation_revision=4,s=>s.operations[0].journal_revision=NaN,s=>s.operations[0].initial_sequence=true,s=>s.operations[0].write_sequence=19,s=>s.operations[0].write_sequence=null,s=>s.operations[0].may_have_sent=false,s=>s.operations[0].delivery='prepared',s=>s.operations[0].observed.sequence=21,s=>s.operations[0].observed.texts=[REPLY+' '],s=>s.operations[0].observed.texts=[REPLY,REPLY],s=>s.operations[0].observed.options=[],s=>s.operations[0].prior_session=1,s=>s.operations.push(copy(s.operations[0]))];
 for(const edit of mutations){const s=state();s.quest_handoff=summary({available:false,candidates:[],operations:[op(undefined,'reply_observed')],prevents_repeat:true});edit(s.quest_handoff);const x=setup(s);assert.equal(x.ui.invalid,true,String(edit));assert.equal(x.ui.preview(),false);assert.equal(x.calls.length,0);assert.doesNotMatch(x.n('status').textContent,/已收到神树/)}
});
test('candidate exact fields, scalar types, duplicates, bounds and absent role never create a local candidate',()=>{
 const edits=[s=>s.candidates[0].epoch=true,s=>s.candidates[0].epoch=8,s=>s.candidates[0].revision=-1,s=>s.candidates[0].revision=7,s=>s.candidates[0].npc_key='5:64',s=>s.candidates[0].npc_key='5:03',s=>s.candidates[0].expected_resource=262,s=>s.candidates[0].baseline_digest='x',s=>s.candidates[0].choice=1,s=>s.candidates.push(copy(s.candidates[0])),s=>s.available=false,s=>s.prevents_repeat=true,s=>s.storage_fault=true,s=>s.blocks_actions=true];
 for(const edit of edits){const s=state();edit(s.quest_handoff);const x=setup(s);assert.equal(x.ui.invalid,true);assert.equal(x.ui.preview(),false)}
 for(const edit of [s=>delete s.world.player.name,s=>s.world.player.type=true,s=>s.world.player.entity_id=-1,s=>s.entry_generation=true,s=>s.world=null]){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.preview(),false);assert.equal(x.calls.length,0)}
 const s=state();delete s.quest_handoff;const x=setup(s);assert.equal(x.ui.preview(),false);assert.equal(x.ui.busy,false);
});
test('multiple server candidates require explicit selection and stale DOM cannot forge a candidate',async()=>{
 const s=state();s.quest_handoff.candidates.push(candidate(4));s.world.entities['5:4']={...copy(s.world.entities['5:3']),key:'5:4',id:4};const x=setup(s);assert.equal(x.n('select').value,'');assert.equal(x.ui.preview(),false);
 x.n('select').value='5:63';assert.equal(x.ui.preview(),false);assert.equal(x.ui.preview('5:4'),true);const p=x.ui.confirm();assert.equal(x.calls[0].body.npc_key,'5:4');x.calls[0].resolve(op(x.calls[0].body));await p;
});
test('HTTP wrong request/envelope/hidden fields and generic 200 never count as a reply',async()=>{
 const variants=[()=>({ok:true}),r=>({...r,request_id:'00000000-0000-4000-8000-000000000002'}),r=>({...r,candidate_revision:7}),r=>({...r,entry_generation:3}),r=>({...r,hidden_write_verified:true})];
 for(const change of variants){const x=setup();x.ui.preview();const p=x.ui.confirm();x.calls[0].resolve(change(op(undefined,'reply_observed')));await p;assert.equal(x.ui.busy,true);assert.equal(x.ui.preview(),false);assert.match(x.n('status').textContent,/可能已发送/);assert.doesNotMatch(x.n('status').textContent,/已收到神树/)}
});
test('SSE receipt must match the frozen request before clearing its flight',async()=>{
 for(const change of [r=>{r.npc=4;r.npc_key='5:4'},r=>r.candidate_revision++,r=>r.baseline_digest='b'.repeat(64),r=>r.prior_session=true]){
  const x=setup();x.ui.preview();const p=x.ui.confirm(),r=op(undefined,'reply_observed');change(r);x.result(r);
  assert.equal(x.ui.invalid,true);assert.equal(x.ui.busy,true);assert.equal(x.ui.state.operations.length,0);assert.doesNotMatch(x.n('status').textContent,/已收到神树/);
  x.calls[0].reject(Error('lost'));await p;assert.equal(x.calls.length,1);
 }
});
test('same-revision durable mark/finish failure can only conservatively seal pending as unknown',()=>{
 for(const prepared of [true,false]){
  const x=setup(),r=op(undefined,'pending',prepared?{delivery:'prepared',may_have_sent:false,write_sequence:null,operation_revision:1,journal_revision:1}:{});
  x.result(r,{prevents_repeat:!prepared});assert.equal(x.ui.invalid,false);
  const fault={...copy(r),status:'unconfirmed',delivery:'may_have_sent',may_have_sent:true,storage_fault:true};x.result(fault,{storage_fault:true});
  assert.equal(x.ui.invalid,false);assert.equal(x.ui.state.operations[0].status,'unconfirmed');assert.equal(x.ui.state.operations[0].operation_revision,r.operation_revision);assert.match(x.n('status').textContent,/可能已发送/);
  for(const status of ['pending','reply_observed','unexpected_reply']){const next=op(undefined,status,{operation_revision:4,journal_revision:4});x.result(next);assert.equal(x.ui.invalid,true);assert.equal(x.ui.state.operations[0].status,'unconfirmed')}
 }
 const x=setup();x.result(op(undefined,'reply_observed'));x.result(op(undefined,'unconfirmed',{storage_fault:true,operation_revision:3,journal_revision:3}));assert.equal(x.ui.invalid,true);assert.equal(x.ui.state.operations[0].status,'reply_observed');
});
test('prepared -> marker -> terminal is monotonic and prepared history cannot masquerade as prior pending',()=>{
 const x=setup(),r=op(undefined,'pending',{delivery:'prepared',may_have_sent:false,write_sequence:null,operation_revision:1,journal_revision:1});x.result(r,{prevents_repeat:false});assert.equal(x.ui.invalid,false);assert.equal(x.ui.busy,true);x.result(op());assert.equal(x.ui.invalid,false);x.result(op(undefined,'reply_observed'));assert.equal(x.ui.busy,false);
 const s=state();s.quest_handoff=summary({available:false,candidates:[],operations:[{...r,prior_session:true}],blocks_actions:true});assert.equal(setup(s).ui.invalid,true);
});
(async()=>{let failures=0;for(const [name,fn] of tests){try{await fn();console.log('ok - '+name)}catch(e){failures++;console.error('not ok - '+name+'\n'+e.stack)}}console.log(`${tests.length-failures}/${tests.length} quest handoff UI groups passed`);if(failures)process.exitCode=1})();
