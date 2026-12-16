'use strict';
const assert=require('node:assert/strict');
const ProfessionUI=require('../../web/profession-ui.js');
const copy=v=>JSON.parse(JSON.stringify(v));
const row=(slot,item,count=1)=>({slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
function state(quest=120,action='read',choice=1,active=false){
 const next=choice===1?null:8;
 const candidate={epoch:4,revision:7,npc_key:'5:3',expected_resource:265,quest,action,choice,menu_revision:next,write_enabled:true};
 const label={52:'好的，我明白了',72:'好吧',150:'我不想要这个宠物蛋',151:'谢谢。'}[choice]||'继续';
 const items=[{id:0,text:'对话正文',text_encoding_valid:true},{id:choice,text:label,text_encoding_valid:true}];
 const dialog=next?{npc:3,resource:265,revision:next,request_id:'read',text:items[0].text,text_encoding_valid:true,items,options:[items[1]]}:null;
 const quests={},pocket={};
 if(quest===121){
  quests[120]=2;pocket[1]=row(1,4427);
  if(active||action==='submit'||choice===150){quests[121]=1;pocket[3]=row(3,4432,10)}
 }else if(action==='submit')quests[120]=1;
 return {epoch:4,entry_generation:9,last_event_id:8,world:{map:'057',player:{type:1,name:'简',entity_id:7,hp:22,level:30,gold:100},
   entities:{'5:3':{key:'5:3',id:3,kind:5,resource:265,entry_generation:2,cell:[88,131]}},
   quests,quests_snapshot_complete:true,inventory:{pocket,equipment:{}},pets:{},pets_snapshot_complete:true,pet_roster_revision:3},
   npc_session:{dialog,pending:null,uncertain:false},profession_candidate:candidate,profession_operation:null};
}
function setup(s=state()){
 const nodes=new Map(['','-preview','-details','-status','-confirm','-cancel'].map(suffix=>['profession'+suffix,{}]));
 const calls=[];
 const live={epoch:4,generation:3,entryGeneration:9,ready:true,
  post(path,body){return new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}))}};
 const view={live,$(id){assert.ok(nodes.has(id),id);return nodes.get(id)},render(){},professionGate:()=>''};
 const ui=new ProfessionUI(view);ui.sync(s);
 let sequence=8;
 const event=(operation,candidate=null,patch={})=>ui.event({type:'profession_state',stream:3,epoch:4,id:++sequence,
  profession_candidate:candidate,profession_operation:operation,...patch});
 return {ui,live,view,calls,event,state:s,preview:()=>ui.preview(copy(s.npc_session.dialog)),node:id=>nodes.get('profession'+id)};
}
const op=(call,status,patch={})=>({...call.body,status,...patch});
const tests=[];
const test=(name,fn)=>tests.push([name,fn]);
test('Ditt separates irrevocable hand-in from a new reward conversation',async()=>{
 for(const [action,choice,label] of [['deliver',12,'给你1级红蝙蝠龙'],['claim',22,'好的']]){
  const s=state(115,action,choice),w=s.world,d=s.npc_session.dialog;
  w.player.type=0;w.quests={115:1};
  d.resource=s.profession_candidate.expected_resource=269;
  d.options[0].text=label;
  Object.assign(w.entities['5:3'],{resource:269,cell:[152,47]});
  const dragon={storage:1,slot:19,resource:488,level:26,variant:0,synergy:0,projection_revision:0,
   provenance:'packet',equipment_items:[0,0,0],equipment_durations:[0,0,0]};
  if(choice===12)w.pets['1:19']=dragon;
  const x=setup(s);
  assert.ok(x.preview());x.ui.cancel();assert(!x.calls.length);assert.ok(x.preview());
  assert.match(x.node('-details').textContent,choice===12?/永久移除.*19.*26.*不发奖/:/进阶红蝙蝠龙.*20000.*116/);
  const done=x.ui.confirm();await x.ui.confirm();assert.equal(x.calls.length,1);
  x.calls[0].resolve(op(x.calls[0],'effects_observed'));await done;
  assert.match(x.node('-status').textContent,choice===12?/尚未完成/:/任务 115 完成/);
  for(const change of [v=>v.world.quests[116]=1,v=>v.world.player.level=29,
   v=>v.world.pets['1:5']={...dragon,slot:5},v=>v.world.pets['1:9']={...dragon,slot:9,resource:489},
   v=>v.npc_session.dialog.options[0].text='继续']){
   const altered=copy(s);change(altered);assert(!setup(altered).preview());
  }
 }
});
test('Ditt uses the last pocket slot only for a fresh acceptance',()=>{
 const s=state(115,'accept',3),w=s.world,d=s.npc_session.dialog;
 w.player.type=0;
 d.resource=s.profession_candidate.expected_resource=269;
 d.options[0].text='怎么才能使它足够强大？';
 Object.assign(w.entities['5:3'],{resource:269,cell:[152,47]});
 for(const storage of [0,1])for(let slot=0;slot<(storage?19:3);slot++)
  w.pets[storage+':'+slot]={storage,slot,resource:220+slot};
 const x=setup(s);
 assert.ok(x.preview());
 assert.match(x.node('-details').textContent,/迪特.*115.*红蝙蝠龙.*600.*不交出/);
 w.pets['0:0'].resource++;x.ui.paint();
 assert.equal(x.ui.busy,false);assert.equal(x.calls.length,0);
 for(const change of [v=>v.world.quests[114]=2,v=>v.world.quests[115]=1,v=>v.world.player.type=1,
  v=>v.world.pets['1:19']={resource:221,slot:19,storage:1},v=>v.world.pets['0:2'].resource=488,
  v=>v.world.pets_snapshot_complete=false,v=>v.world.entities['5:3'].cell.reverse(),
  v=>v.profession_candidate.choice=12,v=>v.npc_session.dialog.options[0].text='继续']){
  const altered=copy(s);change(altered);assert.equal(setup(altered).preview(),false);
 }
});

test('Hess grants are isolated by profession, item and menu',()=>{
 const s=state(126,'submit');
 s.profession_candidate.expected_resource=322;
 const w=s.world;
 w.player.type=2;w.quests={126:1};
 Object.assign(w.entities['5:3'],{resource:322,cell:[70,126]});
 w.inventory.pocket={1:row(1,4437,10)};
 const x=setup(s);
 assert.equal(x.preview(),true);
 assert.match(x.node('-details').textContent,/赫斯.*芬莉.*交出.*泡泡龙.*600/);
 w.inventory.pocket[1].count=9;x.ui.paint();
 assert.equal(x.ui.busy,false);assert.equal(x.preview(),false);
 w.inventory.pocket[1].count=10;w.player.type=1;assert.equal(x.preview(),false);
 w.player.type=2;s.profession_candidate.expected_resource=265;assert.equal(setup(s).preview(),false);
 assert.equal(x.calls.length,0);
});

test('all reviewed paths explicitly preview and cancel with zero writes',()=>{
 for(const s of [state(),...([2,12,22,32,42].map(n=>state(120,'read',n))),state(120,'accept',52),state(120,'submit'),
    state(121),state(121,'read',62),state(121,'accept',72),state(121,'read',1,true),state(121,'read',150),state(121,'submit',151)]){
  const x=setup(s),before=copy(s);
  assert.equal(x.preview(),true);
  assert.equal(x.ui.busy,true);assert.equal(x.node('-preview').hidden,false);
  assert.match(x.node('-details').textContent,/阿弗莱德.*简的英雄任务/);
  x.node('-cancel').onclick();assert.equal(x.ui.busy,false);assert.equal(x.node('-preview').hidden,true);
  assert.equal(x.calls.length,0);assert.deepEqual(s,before);
 }
});

test('first contact binds to selected NPC. Direct reward is never an ordinary open',()=>{
 const x=setup(state(120,'submit'));
 assert.equal(x.ui.canPreview('5:2'),false);
 assert.equal(x.ui.preview('5:3'),true);
 assert.match(x.node('-details').textContent,/直接提交.*4427.*600 经验/);
 assert.equal(x.node('-confirm').textContent,'确认提交');
 assert.equal(x.calls.length,0);
 const y=setup(state(121,'submit',151));
 assert.equal(y.preview(),true);
 assert.match(y.node('-details').textContent,/4427.*人龙的角 × 10.*4428.*五尾狐.*20000 经验/);
});

test('ambiguous 150 is only a read with the original label and a separate submission preview',()=>{
 const x=setup(state(121,'read',150)),dialog=x.state.npc_session.dialog;
 assert.match(x.ui.hint(dialog),/只继续对话.*材料尚未提交/);
 assert.ok(x.preview());
 assert.match(x.node('-details').textContent,/我不想要这个宠物蛋.*仅继续对话.*谢谢。.*确认提交/);
 assert.equal(x.node('-confirm').textContent,'确认对话');
 x.ui.cancel();assert.equal(x.calls.length,0);
 dialog.options[0].text='拒绝奖励';
 const y=setup(x.state);assert.equal(y.ui.hint(dialog),'');assert.equal(y.preview(),false);
 assert.equal(x.ui.hint(dialog),'');
 const next=state(121,'submit',151);x.ui.sync(next);
 assert.equal(x.ui.hint(next.npc_session.dialog),'');
 assert.equal(y.calls.length,0);
});

test('strict branch, identity, grant, role, stock and capacity gates',()=>{
 const miss=[s=>s.world.player.type=0,s=>s.world.player.level=29,s=>s.world.player.hp=0,
  s=>s.world.map='017',s=>s.world.entities['5:3'].resource=29,s=>s.world.quests[122]=1,
  s=>s.world.quests[120]=1,s=>s.world.quests[121]=2,s=>s.world.quests_snapshot_complete=false,
  s=>s.world.inventory.pocket[1].item=4428,s=>s.world.inventory.pocket[3].count=9,
  s=>s.world.inventory.pocket[3].option=1,s=>s.world.pets_snapshot_complete=false,
  s=>s.world.pets[0]={storage:0},s=>s.npc_session.uncertain=true,s=>s.npc_session.pending={},
  s=>s.npc_session.dialog.text_encoding_valid=false,s=>s.npc_session.dialog.options[0].text='谢谢您',
  s=>s.npc_session.dialog.revision++,s=>s.npc_session.dialog.options.push({id:151}),
  s=>s.profession_candidate.choice=72,s=>s.profession_candidate.menu_revision=null,s=>s.profession_candidate.write_enabled=false,
  s=>s.profession_candidate.extra=true,s=>s.profession_candidate.epoch--,
  s=>{for(let i=0;i<80;i++)s.world.inventory.pocket[i]??=row(i,357)},
  s=>{for(let i=0;i<20;i++)s.world.pets[i]={storage:1}}];
 for(const alter of miss){
  const s=state(121,'submit',151);alter(s);
  const x=setup(s);assert.equal(x.preview(),false,alter.toString());assert.equal(x.calls.length,0);
 }
 for(const role of [0,2,3,true,'1']){
  const x=setup();x.state.world.player.type=role;assert.equal(x.preview(),false);
 }
});

test('substitution, stale action and global busy invalidate old confirmations',async()=>{
 for(const alter of [
   x=>x.live.generation++,x=>x.live.entryGeneration++,x=>x.live.ready=false,x=>x.view.professionGate=()=>'忙',
   x=>x.state.world.player.gold++,x=>x.state.world.inventory.pocket[3].count=8,x=>x.state.world.pet_roster_revision++,
   x=>x.state.world.entities['5:3']=copy(x.state.world.entities['5:3']),
   x=>x.event(null,{...x.state.profession_candidate,revision:9}),
   x=>x.ui.event({type:'npc_session',epoch:4,id:9,state:{dialog:null}})]){
  const x=setup(state(121,'submit',151));assert.ok(x.preview());
  alter(x);await x.ui.confirm();
  assert.equal(x.calls.length,0);assert.equal(x.ui.busy,false);assert.equal(x.node('-preview').hidden,true);
 }
});

test('one POST with exact candidate. SSE result wins over late HTTP errors',async()=>{
 for(const s of [state(),state(120,'accept',52),state(120,'submit'),state(121,'submit',151)]){
  const x=setup(s),before=copy(s);
  x.preview();const first=x.node('-confirm').onclick();x.ui.cancel();await x.ui.confirm();
  assert.equal(x.calls.length,1);const call=x.calls[0];
  assert.equal(call.path,'/api/quests/profession');
  assert.deepEqual(call.body,{epoch:4,expected:s.profession_candidate,request_id:call.body.request_id});
  assert.match(call.body.request_id,/^[\da-f-]{36}$/);
  x.event(op(call,'pending'));assert.equal(x.ui.busy,true);
  x.event(op(call,s.profession_candidate.action==='read'?'menu_observed':'effects_observed'),s.profession_candidate);
  assert.equal(x.ui.busy,false);assert.equal(x.preview(),false);
  const text=x.node('-status').textContent;
  call.reject(new Error('late'));await first;
  assert.equal(x.node('-status').textContent,text);assert.deepEqual(s,before);
  assert.doesNotMatch(text,/保存|重登/);
 }
});

test('wrong operation or old event never settles a pending request',async()=>{
 const x=setup(state(120,'accept',52));x.preview();
 const pending=x.ui.confirm(),call=x.calls[0];
 for(const patch of [{epoch:3},{request_id:'other'},{expected:{...call.body.expected,revision:6}},{status:'menu_observed'}]){
  x.event(op(call,'effects_observed',patch));assert.equal(x.ui.busy,true);
 }
 for(const patch of [{id:7},{epoch:3},{stream:2},{entry_generation:8}]){
  x.event(op(call,'effects_observed'),null,patch);assert.equal(x.ui.busy,true);
 }
 call.resolve(op(call,'pending'));await pending;
 assert.equal(x.ui.busy,true);x.event(op(call,'effects_observed'));assert.equal(x.ui.busy,false);
 x.event(op(call,'pending'));assert.equal(x.ui.busy,false);
});

test('explicit rejection, HTTP completion and uncertainty are distinct',async()=>{
 for(const status of ['rejected','effects_observed','unconfirmed','conflict']){
  const x=setup(state(121,'accept',72));x.preview();
  const pending=x.ui.confirm(),call=x.calls[0];
  x.event(op(call,'pending'));
  call.resolve(op(call,status));await pending;
  assert.equal(x.ui.busy,['unconfirmed','conflict'].includes(status));
  assert.match(x.node('-status').textContent,{rejected:/未获接受/,effects_observed:/已接取/,unconfirmed:/未确认/,conflict:/不一致/}[status]);
  assert.equal(x.preview(),false);assert.equal(x.calls.length,1);
 }
});

test('unknown HTTP outcome, fresh resync and no replay',async()=>{
 const x=setup(state(120,'submit'));x.preview();const submit=x.ui.confirm();
 x.calls[0].reject(new Error('timeout'));await submit;
 assert.equal(x.ui.busy,true);assert.match(x.node('-status').textContent,/未确认/);
 x.ui.sync({...copy(x.state),last_event_id:12});
 assert.equal(x.ui.busy,false);assert.equal(x.preview(),false);
 await x.ui.confirm();assert.equal(x.calls.length,1);
});

test('clear and actor change discard stale confirmations and responses',async()=>{
 const x=setup();x.preview();const task=x.ui.confirm(),call=x.calls[0];
 x.ui.clear();x.live.epoch=5;x.live.generation=4;
 const s=state();s.world.player.entity_id=11;s.epoch=5;s.profession_candidate.epoch=5;x.ui.sync(s);
 call.resolve(op(call,'menu_observed'));await task;
 assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.equal(x.node('').hidden,true);
 assert.equal(x.ui.canPreview('5:3'),true);
});

(async()=>{
 for(const [name,fn] of tests){await fn();console.log('ok',name)}
 console.log('profession UI',tests.length,'passed');
})().catch(error=>{console.error(error);process.exitCode=1});
