'use strict';
const assert=require('node:assert/strict'),test=require('node:test');
const vm=require('node:vm'),fs=require('node:fs');
const late=require('../../web/quest-guild-late.js');
const item=(slot,item,count=1)=>({slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
const row=(id,text)=>({id,text,text_encoding_valid:true});
const reply=text=>({npc:3,items:[row(0,text)],options:[],text,text_encoding_valid:true});
const result=(fields={})=>({quest:null,dialog:null,item:null,consumed:[],experience:null,...fields});
const fruits={
 4419:'你采摘到了一个未熟的香柚，它不能吃也不能入药',
 4420:'你采摘到了一个熟透的香柚，它虽然美味可口，但是不能入药',
 4421:'你采摘到了一个醇香的香柚，它不但美味可口，而且还能入药',
};
function setup(q,action,rows=[],cross=false){
 const resource=[132,133].includes(q)?207:[143,144].includes(q)?248:q===145?(action==='accept'?206:205):action==='gather'?320:action==='inspect'?268:q===142&&action==='submit'?311:250;
 const quests={};
 if(q>=140&&q<=142)for(let n=138;n<q;n++)quests[n]=2;
 if([133,144].includes(q))quests[q-1]=2;
 if(action!=='accept')quests[q]=1;
 const hero={name:'冒险家',level:q===133?30:25,experience:'165614',next_experience:'193506'};
 const inventory={equipment:{},pocket:Object.fromEntries(rows.map(r=>[r.slot,r]))};
 const expected={quests,hero,inventory,gold:99};
 if(cross){
  Object.assign(hero,{level:10,experience:'4000',next_experience:'4402'});
  expected.growth={free_points:7,skill_points:4,base_experience:'3028'};
 }
 const source={name:'达Q拉',level:9,slot:5,resource:61,sex:1,variant:1};
 const pets={};
 if(resource===207)expected.role_type=3;
 if(resource===248&&action==='submit'){
  expected.roster={revision:4,slots:{}};
  if(q===143){
   expected.source=source;
   expected.roster.slots['1:5']=[1,0,'a'.repeat(64)];
   pets['1:5']={...source,storage:1,generation:1,projection_revision:0,origin:{raw_hash:'a'.repeat(64)},
    equipment_items:[0,0,0],equipment_durations:[0,0,0]};
  }
 }
 const c={epoch:3,expected_resource:resource,npc_key:'5:3',revision:1,action,expected};
 const p=late.candidate(c),option=row(p.id,p.label);
 const d={...reply(p.text),resource,revision:1,items:[row(0,p.text),option],options:[option]};
 const world={pets,pets_snapshot_complete:true,pet_roster_revision:4,player:{...hero,entity_id:16,gold:99,type:resource===207?3:0},map:p.map,quests,quests_snapshot_complete:true,inventory,
   entities:{'5:3':{key:'5:3',kind:5,id:3,resource,cell:[80,68]}}};
 if(cross){
  Object.assign(world.player,{free_points:7,base_experience:'3028'});
  Object.assign(world,{skills_snapshot_complete:true,skill_points:4});
 }
 const state={epoch:3,last_event_id:3,world,npc_session:{dialog:d},quest_action:{candidate:c,operation:null}};
 const nodes={},requests=[];
 const context=vm.createContext({window:{},document:{getElementById:key=>nodes[key]??={}},crypto:{randomUUID:()=>'write'}});
 for(const name of ['quest-guild-hunt','quest-guild-late','quest-action-ui'])
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+name+'.js','utf8'),context);
 const live={generation:1,ready:true,epoch:3,post:async(path,body)=>{requests.push({path,body});return {}},refresh:async()=>{}};
 const ui=new context.window.QuestActionUI({live,questActionGate:()=>''});
 ui.sync(state);
 const operation=(observed,status='confirmed')=>({kind:'quest_action',epoch:3,quest:q,action,npc:3,npc_key:'5:3',
  revision:1,request_id:'write',expected,status,write_started:true,observed});
 let seq=3;
 const event=op=>ui.event({epoch:3,id:++seq,type:'quest_action',state:{operation:op,candidate:null}});
 return {ui,c,p,d,world,nodes,requests,event,operation};
}
test('all late actions bind the exact NPC, menu, bag and hero before preview and send',async()=>{
 for(const [q,a,rows] of [[140,'accept'],[141,'accept'],[142,'accept'],[140,'gather'],[141,'inspect'],
   [140,'submit',[item(4,4421,10)]],[141,'submit'],[142,'submit',[item(5,4422)]]]){
  const x=setup(q,a,rows);
  assert.equal(x.ui.preview(x.d),true,a+' '+q);
  assert.ok(x.nodes['quest-action-details'].textContent);
  x.ui.cancel();
  x.ui.dialog.text+=' ';
  assert.equal(x.ui.preview(x.d),false);
  const y=setup(q,a,rows);
  assert.ok(y.ui.preview(y.d));
  y.world.player.experience='165615';
  await y.ui.confirm();
  assert.equal(y.requests.length,0);
  const z=setup(q,a,rows);
  assert.ok(z.ui.preview(z.d));
  await z.ui.confirm();
  await z.ui.confirm();
  assert.equal(z.requests.length,1);
  assert.equal(z.requests[0].path,'/api/quests/action');
  assert.deepEqual(JSON.parse(JSON.stringify(z.requests[0].body)),{...z.c,request_id:'write'});
 }
});

test('routes and advice require exact ordinary materials across slots and respect the active stage',()=>{
 for(const [q,id,n,npc,area] of [[132,4410,6,'demia','pincer'],[133,4411,2,'demia','sphinx'],
   [140,4421,10,'guild','fragrant-tree'],[142,4422,1,'tite',null]]){
  const x=setup(q,'submit',[item(0,id,n)]),w=x.world,p=w.inventory.pocket;
  delete p[0];
  const route=()=>x.ui.objectives()[0].destination;
  const info=()=>q<140?late.trackText(w):x.ui.guildText();
  assert.equal(route(),area);
  if(n>1)p[3]=item(3,id,n-1);
  p[79]=item(79,id);
  assert.equal(route(),npc);
  if(q<140){assert.match(info(),/已备齐/);assert.doesNotMatch(info(),/寻找/)}
  for(const update of [{option:1},{duration:7},{count:2}]){
   p[79]={...item(79,id),...update};
   assert.equal(route(),null);
   assert.match(info(),/恰好/);
  }
  p[79]=item(79,id);
  if(q!==132){
   w.player.level=19;
   assert.equal(route(),null);assert.match(info(),/达到/);
  }
  assert.equal(x.requests.length,0);
 }
});
test('a stale receipt or a pending request blocks the corresponding route, including fruit',()=>{
 for(const [q,id,n] of [[132,4410,6],[133,4411,2],[140,4421,10],[141],[142,4422,1],[145,4423,1]]){
  const x=setup(q,'submit',id?[item(1,id,n)]:[]);
  const route=()=>x.ui.objectives()[0].destination;
  assert.ok(route());
  x.ui.request={...x.c,request_id:'write'};
  assert.equal(route(),null);
  x.ui.request=null;
  for(const status of ['pending','conflict','unconfirmed','confirmed']){
   x.ui.previousOperation={quest:q,action:'submit',status};
   assert.equal(route(),null);
  }
  x.ui.previousOperation={quest:q,action:'accept',status:'confirmed'};
  assert.ok(route());
 }
 assert.doesNotMatch(late.fruitText(setup(145,'submit',[item(1,4423)]).world,true),/送至/);
});
test('reward and gathering capacity, conflicting logs and unrelated reads never authorize a route',()=>{
 const x=setup(140,'gather');
 x.world.inventory.pocket[4]=item(4,4419,100);
 assert.equal(x.ui.objectives()[0].destination,null);
 assert.match(x.ui.guildText(),/三种香柚/);
 x.world.inventory.pocket[4]=item(4,4421,10);
 x.world.inventory.pocket[3]=item(3,876,999);
 assert.equal(x.ui.objectives()[0].destination,null);
 assert.match(x.ui.guildText(),/奖励物品/);
 delete x.world.inventory.pocket[3];
 assert.equal(x.ui.objectives()[0].destination,'guild');
 x.world.quests[142]=1;
 assert.equal(x.ui.objectives()[0].destination,null);
 assert.match(x.ui.guildText(),/冲突/);
 const y=setup(141,'inspect');
 y.ui.previousOperation={quest:140,action:'inspect',status:'sent'};
 assert.equal(y.ui.objectives()[0].destination,'ancient-stele');
 y.world.inventory.pocket[1]=item(1,875,999);
 assert.equal(y.ui.objectives()[0].destination,null);
});
test('tree counts only 4421, stops at ten, requires matching exact reply and bag change',()=>{
 for(const id of [4419,4420,4421]){
  const x=setup(140,'gather',[item(0,4420,8),item(3,4421,9)]);
  assert.match(x.ui.guildText(),/熟的香柚 9\/10/);
  assert.equal(x.ui.objectives()[0].destination,'fragrant-tree');
  const o=result({dialog:reply(fruits[id]),item:id===4419?item(1,id):id===4420?item(0,id,9):item(3,id,10)});
  x.event(x.operation(o));
  assert.equal(x.ui.operation.status,'confirmed');
  assert.match(x.ui.operationText(),/采摘已确认/);
  for(const patch of [{dialog:reply('采摘成功')},{item:null},{item:item(3,id,3)},{quest:{quest:140,state:2}},
   {experience:'188614'},{dialog:reply(fruits[id===4419?4421:4419])}]){
   const y=setup(140,'gather',[item(0,4420,8),item(3,4421,9)]);
   y.event(y.operation({...o,...patch}));
   assert.equal(y.ui.operation,null);
   assert.equal(y.ui.invalid,true);
  }
 }
 const done=setup(140,'gather',[item(3,4421,10)]);
 assert.equal(done.ui.preview(done.d),false);
 assert.equal(setup(140,'submit',[item(3,4421,10)]).ui.objectives()[0].destination,'guild');
});
test('delivery receipts need correct positive and negative deltas, 42, A7 and B6',()=>{
 for(const q of [140,141,142]){
  const consumed=q===140?[item(1,4421,4),item(7,4421,6)]:q===142?[item(3,4422)]:[];
  const x=setup(q,'submit',consumed);
  const o=result({consumed,dialog:reply(x.p.reply),quest:{quest:q,state:2},experience:'188614',
   item:q===142?null:item(0,q===140?876:875)});
  x.event(x.operation(o));
  assert.equal(x.ui.operation.status,'confirmed');
  assert.match(x.ui.operationText(),/23000/);
  for(const patch of [{experience:null},{experience:'188615'},{quest:null},{dialog:null},
    {consumed:consumed.length?[]:[item(2,4421,10)]},{item:q===142?item(0,875):null}]){
   const y=setup(q,'submit',consumed);
   y.event(y.operation({...o,...patch}));
   assert.equal(y.ui.operation,null);
  }
 }
});
test('box acceptance requires an actual box, no progress inferred from a sent inspection',()=>{
 const x=setup(142,'accept');
 const o=result({dialog:reply(x.p.reply),quest:{quest:142,state:1}});
 x.event(x.operation(o));assert.equal(x.ui.operation,null);
 x.event(x.operation({...o,item:item(0,4422)}));
 assert.equal(x.ui.operation.status,'confirmed');
 const stone=setup(141,'inspect');
 assert.equal(stone.ui.objectives()[0].destination,'ancient-stele');
 stone.event(stone.operation(null,'confirmed'));assert.equal(stone.ui.operation,null);
 stone.event(stone.operation(null,'sent'));assert.equal(stone.ui.operation.status,'sent');
 assert.match(stone.ui.operationText(),/隐藏进度未确认/);
 assert.equal(stone.ui.objectives()[0].destination,'guild');
 assert.equal(stone.ui.busy,false);
 const rejected=setup(141,'submit');
 rejected.event(rejected.operation(result({dialog:reply('你已经查看过石碑的内容了吗？')}),'rejected'));
 rejected.ui.previousOperation=stone.ui.operation;
 assert.match(rejected.ui.operationText(),/石碑没有直接回复/);
 assert.doesNotMatch(rejected.ui.operationText(),/隐藏进度未确认/);
 assert.equal(rejected.ui.operation.status,'rejected');
 assert.equal(rejected.ui.objectives()[0].destination,'ancient-stele');
 assert.equal(setup(142,'submit',[item(4,4422)]).ui.objectives()[0].destination,'tite');
});

test('fruit tracker and stale preview stop on any 146 entry, even before or after 145',async()=>{
 for(const state of [0,1,2,255]){
  const y=setup(145,'submit',[item(0,4423)]);
  assert.ok(y.ui.preview(y.d));
  y.world.quests={145:1,146:state};
  await y.ui.confirm();
  assert.equal(y.requests.length,0);assert(!y.ui.draft);
  const track=y.ui.objectives()[0];
  assert.equal(track.destination,null);
  assert.match(track.progress,/记录冲突/);
  for(const log of [{146:state},{145:1,146:state},{145:2,146:state}]){
   y.world.quests=log;y.world.map='059';
   const text=late.fruitText(y.world);
   assert.match(text,/记录冲突.*暂停交付/);
   assert.doesNotMatch(text,/农场主|送至|已完成|升级/);
  }
 }
});
test('a running 146 keeps its own visible warning without a 145 destination',()=>{
 const y=setup(145,'submit',[item(0,4423),item(1,4426)]);
 for(const log of [{146:1},{145:2,146:1},{145:0,146:1},{145:255,146:1}]){
  y.world.quests=log;
  assert.deepEqual(late.fruitObjective(y.world),{title:'找克拉卡斯的叶子',progress:'任务记录冲突',goal:'暂停交付',destination:null});
  assert.equal(y.ui.objectives().length,1);
  y.world.quests_snapshot_complete=false;
  assert.equal(y.ui.objectives().length,0);
  y.world.quests_snapshot_complete=true;
 }
 for(const state of [0,2,255]){
  y.world.quests={145:2,146:state};
  assert.equal(late.fruitObjective(y.world),null);
 }
});
test('a unique ordinary fruit box is required before directing a handoff',()=>{
 const y=setup(145,'submit',[item(0,4423)]);
 const box=y.world.inventory.pocket[0];
 for(const field of ['option','option_level','duration','synergy','synergy_level','count']){
  box[field]++;
  assert.equal(y.ui.objectives()[0].destination,null);
  assert.doesNotMatch(late.fruitText(y.world),/送至|预计交付后升级/);
  box[field]--;
 }
 assert.equal(y.ui.objectives()[0].destination,'fruit-vendor');
});

test('fruit delivery uses its own locations, one box and an exact 8000 XP delta',()=>{
 const x=setup(145,'accept');
 assert.match(x.nodes['quest-action-status'].textContent,/农场主/);
 assert.ok(x.ui.preview(x.d));
 assert.match(x.nodes['quest-action-details'].textContent,/水果箱子/);
 x.event(x.operation(result({dialog:reply(x.p.reply),quest:{quest:145,state:1},item:item(0,4423)})));
 assert.equal(x.ui.operation.status,'confirmed');
 const y=setup(145,'submit',[item(0,4423)]);
 assert.equal(y.ui.objectives()[0].destination,'fruit-vendor');
 assert.ok(y.ui.preview(y.d));
 assert.match(y.nodes['quest-action-details'].textContent,/8000/);
 const o=result({dialog:reply(y.p.reply),quest:{quest:145,state:2},consumed:[item(0,4423)],experience:'173614'});
 y.event(y.operation({...o,experience:'188614'}));
 assert.equal(y.ui.operation,null);
 y.event(y.operation(o));
 assert.match(y.ui.operationText(),/8000/);
});

test('a multi-level delivery freezes SP, thresholds and free points, and needs the final B6',()=>{
 const x=setup(145,'submit',[item(0,4423)],true);
 assert.ok(x.ui.preview(x.d));
 assert.match(x.nodes['quest-action-details'].textContent,/升至 13 级/);
 x.world.skill_points++;
 assert.equal(x.ui.draftValid(),false);
 const y=setup(145,'submit',[item(0,4423)],true);
 const growth={level:13,free_points:22,skill_points:7,base_experience:'9422',next_experience:'13104'};
 const o=result({dialog:reply(y.p.reply),quest:{quest:145,state:2},consumed:[item(0,4423)],experience:'12000',growth});
 for(const patch of [{growth:null},{experience:null},{growth:{...growth,skill_points:null}},
   {growth:{...growth,free_points:23}},{growth:{...growth,base_experience:'9421'}}]){
  y.event(y.operation({...o,...patch}));assert.equal(y.ui.operation,null);
 }
 y.event(y.operation(result({growth:{...growth,skill_points:null}}),'pending'));
 assert.equal(y.ui.operation.status,'pending');
 y.event(y.operation(o));
 assert.equal(y.ui.operation.status,'confirmed');
 assert.match(y.ui.operationText(),/等级 10 → 13，自由点 22，技能点 7/);
});

test('Boy quests are type-limited, silent acceptance never synthesizes a reply',()=>{
 for(const [q,count,id,xp] of [[132,6,4410,600],[133,2,4411,20000]]){
  const x=setup(q,'accept');
  assert.ok(x.ui.preview(x.d));
  x.world.player.type=0;
  assert.equal(x.ui.draftValid(),false);
  const y=setup(q,'accept');
  y.event(y.operation(result({quest:{quest:q,state:1},dialog:reply('接取成功')})));
  assert.equal(y.ui.operation,null);
  y.event(y.operation(result({quest:{quest:q,state:1}})));
  assert.equal(y.ui.operation.status,'confirmed');
  const z=setup(q,'submit',[item(1,id,count)]);
  assert.equal(z.ui.objectives()[0].destination,'demia');
  assert.ok(z.ui.preview(z.d));
  assert.match(z.nodes['quest-action-details'].textContent,new RegExp(String(xp)));
  z.event(z.operation(result({quest:{quest:q,state:2},experience:String(165614+xp),dialog:reply(z.p.reply),consumed:[item(1,id,count)]})));
  assert.equal(z.ui.operation.status,'confirmed');
 }
});
test('143 does not route duplicates, worn gear or deployed pets to a permanent hand-in',()=>{
 const x=setup(143,'submit'),w=x.world,p=w.pets['1:5'];
 const route=()=>x.ui.objectives()[0].destination;
 assert.equal(route(),'mix-guild');
 w.pets['1:6']={...p,slot:6,generation:2,level:1};
 assert.equal(route(),null);assert.match(late.trackText(w),/全部被移除/);
 assert.equal(x.ui.preview(x.d),false);
 delete w.pets['1:6'];p.equipment_durations[0]=10;
 assert.equal(route(),null);assert.match(late.trackText(w),/卸下装备/);
 p.equipment_durations[0]=0;
 w.pets['0:0']={...p,slot:0,storage:0,resource:7,generation:3};
 assert.equal(route(),null);assert.match(late.trackText(w),/收回出战/);
 delete w.pets['0:0'];assert.equal(route(),'mix-guild');
 delete w.pets['1:5'];assert.equal(route(),'dracula');
 w.pets_snapshot_complete=false;assert.equal(x.ui.objectives().length,0);
 assert.equal(x.requests.length,0);
});
test('synthesis guild only previews the single original pet and matches its exact removal',()=>{
 for(const edit of [w=>w.pets['1:5'].equipment_items[0]=4,w=>w.pets['1:5'].generation++,
                    w=>w.pets['1:5'].origin.raw_hash='e'.repeat(64),w=>w.pet_roster_revision++,
                    w=>w.pets['1:6']={...w.pets['1:5'],slot:6}]){
  const x=setup(143,'submit');
  assert.ok(x.ui.preview(x.d));
  assert.match(x.nodes['quest-action-details'].textContent,/永久交出.*5.*达Q拉/);
  edit(x.world);
  assert.equal(x.ui.draftValid(),false);
 }
 const x=setup(143,'submit');
 const d=reply(x.p.reply.replace('{name}',x.c.expected.hero.name));
 const o=result({dialog:d,item:item(0,4435),pet:x.c.expected.source,experience:'166214',quest:{quest:143,state:2}});
 for(const patch of [{pet:null},{pet:{...o.pet,slot:9}},{dialog:reply(x.p.reply.replace('{name}','其他人'))},{item:null}]){
  x.event(x.operation({...o,...patch}));assert.equal(x.ui.operation,null);
 }
 x.event(x.operation(o));
 assert.equal(x.ui.operation.status,'confirmed');
 assert.match(x.ui.operationText(),/移除.*达Q拉.*合成助手工会认证书/);
});
test('Roy objectives use the current delivery conditions and stop on unresolved results',()=>{
 for(const q of [143,144]){
  const x=setup(q,'submit',q===143?[]:[item(4,4436)]),w=x.world;
  const route=()=>x.ui.objectives()[0].destination;
  const guidance=()=>{x.ui.paint();return x.nodes['quest-action-status'].textContent};
  assert.equal(route(),'mix-guild');
  assert.doesNotMatch(x.nodes['quest-action-status'].textContent,/进行中。前往/);
  for(const status of ['unconfirmed','conflict','confirmed']){
   x.ui.previousOperation=x.operation(null,status);
   assert.equal(route(),null);
   x.ui.previousOperation=null;
  }
  if(q===143){
   w.inventory.pocket[0]=item(0,4435);
   assert.equal(route(),null);assert.match(guidance(),/认证书/);
   delete w.inventory.pocket[0];
   for(let i=0;i<80;i++)w.inventory.pocket[i]=item(i,1);
   assert.equal(route(),null);assert.match(guidance(),/背包/);
  }else{
   for(const patch of [{count:2},{duration:1},{option:1}]){
    w.inventory.pocket[4]={...item(4,4436),...patch};
    assert.equal(route(),null);assert.match(guidance(),/恰好/);
   }
   w.inventory.pocket[4]=item(4,4436);
   w.player.level=19;assert.equal(route(),null);w.player.level=20;
   w.pets_snapshot_complete=false;assert.equal(route(),null);w.pets_snapshot_complete=true;
   w.pets['0:0']={storage:0,slot:0,resource:208};assert.equal(route(),null);
   w.pets={};w.pet_roster_revision=21;
   for(let slot=0;slot<20;slot++)w.pets['1:'+slot]={storage:1,slot,generation:slot+1,resource:208,
    projection_revision:1,origin:{raw_hash:'0'.repeat(64)}};
   assert.equal(route(),null);
   delete w.pets['1:5'];assert.equal(route(),'mix-guild');
   delete w.inventory.pocket[4];assert.equal(route(),'mutant-mouth');
  }
  assert.equal(x.requests.length,0);
 }
});
test('synthesis second stage requires sample, first free pocket, matching pet and XP',()=>{
 const x=setup(144,'submit',[item(4,4436)]);
 assert.ok(x.ui.preview(x.d));
 assert.match(x.nodes['quest-action-details'].textContent,/样品.*飞天龙.*8100/);
 const pet={storage:1,resource:29,slot:0,level:20,variant:1,raw_hash:'c'.repeat(64)};
 const o=result({dialog:reply(x.p.reply),pet,experience:'173714',consumed:[item(4,4436)],quest:{quest:144,state:2}});
 for(const patch of [{pet:null},{pet:{...pet,slot:9}},{pet:{...pet,level:18}},{consumed:[]},{experience:null}]){
  x.event(x.operation({...o,...patch}));assert.equal(x.ui.operation,null);
 }
 x.event(x.operation(o));
 assert.equal(x.ui.operation.status,'confirmed');
 assert.match(x.ui.operationText(),/飞天龙/);
});
