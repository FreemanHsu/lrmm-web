const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element{constructor(){this.children=[];this.textContent='';this.disabled=false;this.hidden=false}replaceChildren(...children){this.children=children}set innerHTML(v){throw Error('HTML must not be evaluated')}}
const clone=x=>JSON.parse(JSON.stringify(x)),PROFILE='starter383-first-grant-v1';
const candidate=()=>({epoch:3,profile:PROFILE,npc_key:'5:7',expected_resource:383,revision:2,baseline_digest:'a'.repeat(64)});
const dialog=()=>({npc:7,resource:383,revision:2,options:[{id:2,text:'奖励'}]});
const summary=()=>({profile:PROFILE,available:true,reason:null,candidate:candidate(),operations:[],storage_fault:false,revision:0});
function receipt(id='id-1',state='may_have_sent',post=null){return {request_id:id,profile:PROFILE,original_epoch:3,operation_revision:1,journal_revision:1,delivery:{state,reason:null},storage_fault:false,blocks_actions:state!=='not_sent'&&post?.state!=='visible_targets_match',prevents_profile_repeat:state==='may_have_sent',persistence:{state:'unverified'},postcondition:{destination_entry:post,reentry:null}}}
function observed(r=receipt()){return {...summary(),available:false,reason:'profile_already_attempted',candidate:null,operations:[r],revision:1}}
function post(state='visible_targets_match'){return {stage:'destination_entry',state,checks:[],differences:[],revive:'unknown',persistence:'unverified'}}
function fixture(){
 const nodes=new Map(),calls=[];let refreshes=0,id=0;
 const document={getElementById(k){if(!nodes.has(k))nodes.set(k,new Element);return nodes.get(k)},createElement(){return new Element}};
 const win={},context=vm.createContext({window:win,document,crypto:{randomUUID:()=>`id-${++id}`}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/starter-reward-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,pending:new Set,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}))},refresh(){refreshes++;return Promise.resolve()}};
 const snapshot=(state=summary())=>({epoch:live.epoch,world:{map:'130',entities:{'5:7':{key:'5:7',id:7,kind:5,resource:383,cell:[134,151]}}},npc_session:{dialog:dialog()},starter_reward:state});
 const ui=new win.StarterRewardUI({live});ui.sync(snapshot());
 const node=x=>nodes.get('starter-reward-'+x),event=state=>ui.event({type:'starter_reward',epoch:live.epoch,state});
 return {ui,live,node,event,snapshot,calls,win,get refreshes(){return refreshes}};
}
let groups=0;async function check(name,run){await run();groups++;console.log('PASS '+name)}
(async()=>{
 await check('local preview explains effects and cancel sends zero requests',async()=>{
  const f=fixture();assert.equal(f.ui.canPreview(dialog()),true);assert.equal(f.ui.preview(dialog()),true);assert.equal(f.ui.busy,true);assert.equal(f.node('preview').hidden,false);
  assert.match(f.node('details').textContent,/复合物品.*六只口袋宠物.*称号/);assert.match(f.node('details').textContent,/传送和复活点/);assert.match(f.node('details').textContent,/另行复活/);
  f.ui.cancel();await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.busy,false);
 });
 await check('confirm copies exact candidate, only one dedicated POST under double click',async()=>{
  const f=fixture();f.ui.preview(dialog());const p=f.ui.confirm();await f.ui.confirm();
  assert.equal(f.calls.length,1);assert.equal(f.calls[0].path,'/api/npc/starter-reward');assert.deepEqual(clone(f.calls[0].body),{...candidate(),request_id:'id-1'});
  f.event(observed());f.calls[0].resolve({status:'success'});await p;assert.equal(f.refreshes,0);assert.equal(f.ui.busy,true);
  assert.match(f.node('history').children[0].textContent,/可能已发送，不代表奖励成功/);assert.match(f.node('history').children[0].textContent,/结果待核/);
 });
 await check('candidate/menu changes at equal journal revision cancel draft',async()=>{
  for(const change of [s=>s.candidate.baseline_digest='b'.repeat(64),s=>s.available=false,s=>s.candidate.revision++,s=>s.storage_fault=true]){
   const f=fixture();f.ui.preview(dialog());const s=summary();change(s);f.event(s);await f.ui.confirm();assert.equal(f.ui.draft,null);assert.equal(f.calls.length,0);
  }
  const f=fixture();f.ui.preview(dialog());f.ui.event({type:'npc_session',epoch:3,state:{dialog:{...dialog(),revision:3}}});await f.ui.confirm();assert.equal(f.calls.length,0);
 });
 await check('unique choice2, current entity and strict candidate are required',async()=>{
  for(const mutate of [s=>s.npc_session.dialog.options.push({id:2}),s=>s.npc_session.dialog.options=[],s=>s.npc_session.dialog.resource=28,s=>s.npc_session.dialog.npc=8,s=>s.npc_session.dialog.revision++,s=>s.world.entities={},s=>s.world.entities['5:7'].kind=3,s=>s.starter_reward.candidate.epoch=2,s=>s.starter_reward.candidate.revision=true,s=>s.starter_reward.candidate.extra=1,s=>s.starter_reward.candidate.baseline_digest='bad',s=>s.starter_reward.available=true&&'true']){
   const f=fixture(),s=f.snapshot();mutate(s);f.ui.sync(s);assert.equal(f.ui.preview(dialog()),false);await f.ui.confirm();assert.equal(f.calls.length,0);
  }
 });
 await check('in-place entity removal and stream changes revalidate confirmation',async()=>{
  for(const mutate of [f=>delete f.ui.world.entities['5:7'],f=>f.live.generation++]){const f=fixture();f.ui.preview(dialog());mutate(f);await f.ui.confirm();assert.equal(f.calls.length,0);assert.equal(f.ui.draft,null)}
 });
 await check('malformed options and non-string NPC keys cannot reach confirmation',async()=>{
  for(const mutate of [s=>s.npc_session.dialog.options=[null,{id:2}],s=>s.starter_reward.candidate.npc_key=['5:7']]){
   const f=fixture(),s=f.snapshot();mutate(s);f.ui.sync(s);assert.equal(f.ui.preview(dialog()),false);await f.ui.confirm();assert.equal(f.calls.length,0);
  }
 });
 await check('unknown HTTP only refreshes and cannot reissue while unresolved',async()=>{
  const f=fixture();f.ui.preview(dialog());const p=f.ui.confirm();f.calls[0].reject(Error('lost'));await p;
  assert.equal(f.refreshes,1);assert.equal(f.ui.busy,true);assert.equal(f.ui.preview(dialog()),false);assert.equal(f.calls.length,1);
  f.ui.sync(f.snapshot(observed()));assert.equal(f.calls.length,1);assert.equal(f.ui.busy,true);
 });
 await check('explicit HTTP rejection is also resolved by GET, never raw error text',async()=>{
  const f=fixture();f.live.refresh=async()=>f.ui.sync(f.snapshot());f.ui.preview(dialog());const p=f.ui.confirm();f.calls[0].reject(Object.assign(Error('<script>unsafe</script>'),{serverRejected:true}));await p;
  assert.equal(f.ui.busy,false);assert.doesNotMatch(f.node('status').textContent,/unsafe/);assert.equal(f.calls.length,1);
 });
 await check('same epoch clear and refresh preserve flight until settled',async()=>{
  const f=fixture();f.ui.preview(dialog());const p=f.ui.confirm();f.live.generation++;f.ui.clear();f.ui.sync(f.snapshot());
  assert.equal(f.ui.busy,true);assert.equal(f.node('status').textContent,'首次奖励请求仍在处理中；等待状态核对，不会重复提交。');assert.equal(f.ui.preview(dialog()),false);f.calls[0].resolve({status:'not_submitted'});await p;
  assert.equal(f.refreshes,1);assert.equal(f.ui.busy,true);assert.equal(f.calls.length,1);
  f.ui.sync(f.snapshot());assert.equal(f.ui.busy,false);
 });
 await check('new SSE receipt wins over late HTTP failure and lower revision',async()=>{
  const f=fixture();f.ui.preview(dialog());const p=f.ui.confirm();f.event(observed(receipt('id-1','may_have_sent',post())));const before=f.node('history').children[0].textContent;
  f.event(summary());f.calls[0].reject(Error('late'));await p;assert.equal(f.refreshes,0);assert.equal(f.node('history').children[0].textContent,before);assert.equal(f.ui.busy,false);assert.equal(f.ui.preview(dialog()),false);
 });
 await check('old epoch HTTP and old stream events cannot replace current history',async()=>{
  const f=fixture();f.ui.preview(dialog());const p=f.ui.confirm();f.live.epoch=4;f.live.generation++;f.ui.sync(f.snapshot(observed(receipt('id-1','may_have_sent',post()))));
  const before=f.node('history').children[0].textContent;f.ui.event({type:'starter_reward',epoch:3,state:summary()});f.ui.event({type:'starter_reward',epoch:4,stream:1,state:summary()});
  f.calls[0].reject(Error('old'));await p;assert.equal(f.node('history').children[0].textContent,before);assert.match(before,/历史记录/);assert.equal(f.refreshes,0);
 });
 await check('history uses independent axes and never mutates world or source',async()=>{
  for(const state of ['visible_targets_match','mismatch','incomplete']){
   const f=fixture(),r=receipt('history','may_have_sent',post(state)),s=observed(r);r.original_epoch=1;r.postcondition.destination_entry.differences=[{path:'pocket.<img onerror=x>'}];
   const before=JSON.stringify(f.ui.world);f.event(s);s.operations[0].delivery.state='not_sent';const text=f.node('history').children[0].textContent;
   assert.equal(JSON.stringify(f.ui.world),before);assert.match(text,/存档未核；复活点未知/);assert.doesNotMatch(text,/已保存|已召唤|领取成功/);assert.equal(f.ui.state.operations[0].delivery.state,'may_have_sent');
   assert.match(text,state==='visible_targets_match'?/可见目标匹配/:state==='mismatch'?/可见目标存在差异/:/结果待核/);
  }
 });
 await check('identity-filtered snapshot replaces history and clear cancels preview',async()=>{
  const f=fixture();f.event(observed());f.live.epoch++;f.ui.clear();f.ui.sync(f.snapshot({...summary(),available:false,candidate:null,revision:1}));assert.equal(f.node('history').children.length,0);assert.equal(f.calls.length,0);
 });
 await check('storage fault, malformed receipt and competing action fail closed',async()=>{
  const f=fixture();f.event({...summary(),storage_fault:true});assert.equal(f.ui.busy,true);assert.equal(f.ui.preview(dialog()),false);
  f.event(observed({...receipt(),blocks_actions:'false'}));assert.equal(f.ui.busy,true);assert.equal(f.ui.preview(dialog()),false);
  const g=fixture();g.win.petUI={busy:true};assert.equal(g.ui.preview(dialog()),false);g.win.petUI.busy=false;g.ui.preview(dialog());g.win.petUI.busy=true;await g.ui.confirm();assert.equal(g.calls.length,0);
  const h=fixture();h.win.gameplay={busy:true};assert.equal(h.ui.preview(dialog()),false);h.win.gameplay.busy=false;h.ui.preview(dialog());h.win.gameplay.busy=true;await h.ui.confirm();assert.equal(h.calls.length,0);
 });
 await check('inventory uses local lock without recursing into reward draft busy',async()=>{
  const f=fixture();let locked=false;f.win.inventoryTransferUI={localBusy:()=>locked,locked:()=>{throw Error('recursive cross-UI gate')}};
  locked=true;assert.equal(f.ui.preview(dialog()),false);locked=false;assert.equal(f.ui.preview(dialog()),true);assert.equal(f.node('confirm').disabled,false);
  locked=true;await f.ui.confirm();assert.equal(f.calls.length,0);
 });
 await check('failed refresh holds uncertainty; successful recovery only reads state',async()=>{
  const f=fixture();f.live.refresh=async()=>{throw Error('down')};f.ui.preview(dialog());const p=f.ui.confirm();f.calls[0].reject(Error('lost'));await p;assert.equal(f.ui.busy,true);
  f.live.refresh=async()=>f.ui.sync(f.snapshot(observed(receipt('id-1','not_sent'))));await f.ui.refresh();assert.equal(f.ui.busy,false);assert.equal(f.calls.length,1);
 });
 await check('absent reward capability disables only reward and leaves prior gameplay unlocked',async()=>{
  const f=fixture(),s=f.snapshot();delete s.starter_reward;f.ui.sync(s);assert.equal(f.ui.busy,false);assert.equal(f.ui.preview(dialog()),false);assert.equal(f.ui.invalid,false);
  f.ui.sync({...s,starter_reward:undefined});assert.equal(f.ui.busy,true);assert.equal(f.ui.invalid,true);
 });
 await check('missing capability cannot resolve flight, uncertainty or pending history',async()=>{
  const f=fixture();f.ui.preview(dialog());const p=f.ui.confirm(),s=f.snapshot();delete s.starter_reward;f.ui.sync(s);assert.equal(f.ui.busy,true);
  f.live.refresh=async()=>f.ui.sync(s);f.calls[0].reject(Error('lost'));await p;assert.equal(f.ui.busy,true);assert.equal(f.ui.preview(dialog()),false);assert.equal(f.calls.length,1);
  const g=fixture();g.event(observed());const missing=g.snapshot();delete missing.starter_reward;g.ui.clear();g.ui.sync(missing);assert.equal(g.ui.busy,true);
  g.live.epoch++;g.ui.sync({...missing,epoch:g.live.epoch});assert.equal(g.ui.busy,true);assert.equal(g.node('history').children.length,0);
 });
 await check('offline and transitioning phase snapshots retain independent journal history',async()=>{
  for(const phase of ['offline','transitioning']){
   const f=fixture();f.live.epoch=4;f.live.ready=false;const s=f.snapshot(observed());s.world=null;s.npc_session={dialog:null};s.ready=false;s.phase=phase;
   f.ui.event({type:'phase',phase,state:s});assert.equal(f.node('history').children.length,1);assert.match(f.node('history').children[0].textContent,/历史记录.*结果待核/);assert.equal(f.ui.busy,true);
   f.ui.event({type:'phase',phase,state:s});assert.equal(f.calls.length,0);assert.equal(f.node('history').children.length,1);
  }
 });
 await check('new character epoch accepts lower independent journal revision but same epoch cannot regress',async()=>{
  const f=fixture(),old=observed();old.revision=90;old.operations[0].journal_revision=90;
  f.event(old);assert.equal(f.ui.state.revision,90);assert.equal(f.ui.busy,true);
  f.live.epoch=4;f.live.generation++;const fresh=summary();fresh.revision=2;fresh.candidate.epoch=4;
  f.ui.sync(f.snapshot(fresh));assert.equal(f.ui.state.revision,2);assert.equal(f.ui.busy,false);assert.equal(f.ui.state.operations.length,0);
  f.event({...fresh,revision:1,available:false,candidate:null});assert.equal(f.ui.state.revision,2);assert.equal(f.ui.state.available,true);
  f.ui.event({type:'starter_reward',epoch:3,state:old});assert.equal(f.ui.state.revision,2);assert.equal(f.ui.state.operations.length,0);
  assert.equal(f.calls.length,0);
 });
 console.log(`${groups} starter reward UI groups passed; synthetic DOM and transport only.`);
})().catch(e=>{console.error(e);process.exitCode=1});
