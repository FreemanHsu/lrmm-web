const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/npc-ui.js','utf8'));
(async()=>{
 const u=Object.create(window.NpcUI.prototype),notes=[];let reject;
 Object.assign(u,{v:{live:{ready:true,epoch:1,post:()=>new Promise((_,r)=>reject=r)}},generation:1,stateVersion:0,busy:false,receipts:new Map(),paint(){},status(t){notes.push(t)}});
 const old=u.run(()=>u.post('/api/npc/open',{request_id:'first'}));
 u.event({type:'npc_session',state:{dialog:{request_id:'first'}},result:{request_id:'first',status:'received'}});
 const confirmed=notes.at(-1);reject(Error('late HTTP failure'));await old;
 assert.equal(notes.at(-1),confirmed,'same-epoch A7 receipt wins over late HTTP error');
 const unreceived=u.run(()=>u.post('/api/npc/open',{request_id:'new'}));reject(Error('actual validation failure'));await unreceived;
 assert.equal(notes.at(-1),'actual validation failure','an unrelated old receipt cannot hide a real error');
 u.flow={dialog:{request_id:'closing'}};notes.length=0;const closing=u.run(()=>u.close());u.flow={};reject(Error('late close HTTP error'));await closing;assert.equal(notes.length,0,'observed closed state wins over late close error');
 const superseded=u.run(()=>u.post('/api/npc/open',{request_id:'old-unreceived'}));u.event({type:'npc_session',state:{dialog:{request_id:'other-tab-newer'}},result:{request_id:'other-tab-newer',status:'received'}});const newer=notes.at(-1);reject(Error('old unreceived HTTP error'));await superseded;assert.equal(notes.at(-1),newer,'newer authoritative menu supersedes errors from an older unreceived request');
 const pending=u.run(()=>u.post('/api/npc/open',{request_id:'old-epoch'}));u.generation++;u.v.live.epoch++;u.busy=true;notes.length=0;reject(Error('old epoch'));await pending;
 assert.equal(notes.length,0);assert.equal(u.busy,true,'old finally cannot unlock a new request');

 // Minimal DOM records only trusted element creation; any HTML sink is a test failure.
 class Element {
  constructor(tag){this.tag=tag;this.dataset={};this.style={};this.children=[];this.textContent=''}
  set innerHTML(value){throw Error('HTML parsing is forbidden')}
  replaceChildren(...nodes){this.children=nodes}
 }
 const nodes=new Map(),created=[],posts=[];
 global.document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element('div'));return nodes.get(id)},createElement(tag){created.push(tag);return new Element(tag)}};
 global.Option=class extends Element {constructor(text,value){super('option');this.textContent=text;this.value=value}};
 const ui=new window.NpcUI({live:{ready:true,epoch:7,async post(path,body){posts.push({path,body})}}});
 ui.sync({world:{entities:{'5:32':{key:'5:32',kind:5,id:32,resource:281,cell:[1,2]}}},npc_capabilities:{281:{open:true,choices:[]}}});
 // A scene click can only reach the normal dialogue button with fresh, in-range evidence.
 window.DailyRoute=require('../../web/daily-route.js');
 const npc=ui.world.entities['5:32'],live=ui.v.live;
 Object.assign(ui.v,{liveWorld:ui.world,sim:{player:{cell:{x:2,y:3}},updates:[]},nav:{walkable:()=>true}});
 ui.world.player={hp:10};ui.selected=npc.key;
 const motion={cell:[2,3],target:[2,3],position_valid:true};
 Object.assign(live,{pending:new Set(),motion:new Map([[0,motion]])});
 ui.paint();let opens=0;
 nodes.get('npc-open').click=()=>opens++;
 assert.equal(ui.directTalk(npc),true);
 assert.equal(ui.directTalk({...npc}),false);
 for(const changes of [{position_requires_resync:true},{position_valid:false},{cell:[20,4]},{target:[3,3]}]){
  live.motion.set(0,{...motion,...changes});assert.equal(ui.directTalk(npc),false);
 }
 live.motion.set(0,motion);
 for(const lock of ['pending','dialog','uncertain']){
  ui.flow={[lock]:{}};assert.equal(ui.directTalk(npc),false);
 }
 ui.flow={};live.pending.add(1);assert.equal(ui.directTalk(npc),false);live.pending.clear();
 assert.equal(opens,1);assert.deepEqual(posts,[]);
 {
  const old={...ui.world},resource=npc.resource,caps=ui.capabilities;
  ui.capabilities={251:{open:true,choices:[2,33]}};npc.resource=251;
  Object.assign(ui.world,{map:'017',quests_snapshot_complete:true});
  for(const [quests,hint] of [[{},/序章/],[{1:2,2:2},/可能写入/],[{1:2,2:1,3:1},/已有后续任务/],[{1:2,9:2},/已有后续任务/]]){
   ui.world.quests=quests;ui.paint();
   assert.match(nodes.get('npc-coverage').textContent,hint);
   assert.equal(ui.treeRouteHint(ui.world),nodes.get('npc-coverage').textContent);
   assert.match(ui.treeRouteHint({...ui.world}),/同步/);
   for(const prompt of ['靠近NPC后选择对话。','已选择NPC，靠近后点击“对话”。']){
    ui.status(prompt);ui.paint();assert.equal(nodes.get('npc-status').textContent,'');
   }
   ui.status('商店正在结算');ui.paint();assert.equal(nodes.get('npc-status').textContent,'商店正在结算');
   assert.ok(nodes.get('npc-open').disabled);
   live.motion.set(0,{...motion,position_requires_resync:true});
   await ui.run(()=>ui.open());assert.deepEqual(posts,[]);
  }
  window.questHandoffUI={repeated:()=>true};
  ui.world.quests={1:2,2:2};ui.paint();
  assert.match(nodes.get('npc-coverage').textContent,/已有后续询问记录/);
  assert.match(ui.treeRouteHint(ui.world),/已有后续询问记录/);
  delete window.questHandoffUI;
  ui.world.quests={1:2,2:1};ui.paint();assert.equal(nodes.get('npc-open').disabled,false);
  assert.equal(ui.treeRouteHint(ui.world),'');
  live.motion.set(0,motion);npc.resource=resource;ui.capabilities=caps;
  for(const key of ['map','quests','quests_snapshot_complete'])delete ui.world[key];
  Object.assign(ui.world,old);
 }
 // Neither a stale click nor a post-combat resync may open an unreviewed service.
 {
  const original={...npc},caps=ui.capabilities;
  for(const [resource,hint] of [[343,/消耗宠物/],[1049,/限时传送/],[1057,/随机物品/],[1058,/领取宠物/],
   [1059,/消耗材料/],[1060,/随机物品/],[1061,/扣除金币/],[1062,/消耗材料/],[1595,/任务进度/],
   ...[344,345,346,347,348,349].map(id=>[id,/跨区传送/])]){
   const option={id:2,text:'旧选项'};
   npc.resource=resource;
   ui.capabilities={[resource]:{open:true,choices:[2]}};
   ui.paint();
   assert.equal(nodes.get('npc-open').disabled,true,String(resource));
   assert.match(nodes.get('npc-coverage').textContent,hint);
   assert.equal(ui.directTalk(npc),false);
   live.motion.set(0,{...motion,position_requires_resync:true});
   await assert.rejects(ui.open(),hint);
   live.motion.set(0,motion);
   ui.flow={dialog:{npc:32,resource,text:'旧对话',options:[option]}};
   ui.paint();
   assert.equal(nodes.get('npc-options').children[0].disabled,true);
   assert.match(nodes.get('npc-route-hint').textContent,hint);
   await assert.rejects(ui.select(option),/只能查看/);
   assert.deepEqual(posts,[]);
   npc.resource=281;ui.paint();
   assert.match(nodes.get('npc-status').textContent,/节日活动暂不能办理/);
   ui.flow={};ui.paint();
   assert.doesNotMatch(nodes.get('npc-status').textContent,/节日活动/);
   nodes.get('npc-status').textContent='已选择商人，可查看商品或出售物品。';
   ui.paint();
   assert.match(nodes.get('npc-status').textContent,/已选择商人/);
  }
  Object.assign(npc,original);ui.capabilities=caps;
 }
 // A stale city destination or return menu cannot prove access to either
 // special zone. A stale capability must not even start position recovery.
 {
  const original={...npc},caps=ui.capabilities,map=ui.world.map;
  for(const [resource,zone,hint] of [[274,'070',/PK场.*指定城镇/],[275,'071',/PK大厅.*复活点/],[276,'071',/PK大厅.*复活点/],
    [1154,'104',/哨兵.*未核实兑换/],[1155,'104',/哨兵.*未核实兑换/],
    [225,'057',/GP场.*资格/],...[721,722,723,724,725,741].map(id=>[id,'057',/足球场.*5000.*体验/]),
    ...[726,727,728,729,730].map(id=>[id,String(id-539),/足球场.*PK场/])]){
   Object.assign(npc,{resource,entry_generation:13});
   ui.world.map=zone;
   const choices=Array.from({length:15},(_,i)=>i+2);
   ui.capabilities={[resource]:{open:true,choices}};
   ui.paint();
   assert(nodes.get('npc-open').disabled,'return '+resource);
   assert.match(nodes.get('npc-coverage').textContent,hint);
   assert.equal(ui.directTalk(npc),false);
   live.motion.set(0,{...motion,position_requires_resync:true});
   await assert.rejects(ui.open(),hint);
   live.motion.set(0,motion);
   const options=choices.map(id=>({id,text:'传送'}));
   ui.flow={dialog:{npc:32,resource,text:'旧对话',options}};
   ui.paint();
   assert.match(nodes.get('npc-route-hint').textContent,hint);
   for(const [i,o] of options.entries()){
    assert(nodes.get('npc-options').children[i].disabled);
    await assert.rejects(ui.select(o),/只能查看/);
   }
   npc.resource=229;ui.paint();
   assert.match(nodes.get('npc-route-hint').textContent,hint);
   ui.flow={};ui.paint();
   assert.deepEqual(posts,[]);
  }
  Object.assign(npc,original);ui.capabilities=caps;ui.world.map=map;
 }
 for(const [resource,hint] of [[70,/公会事务/],[38,/城战/],[43,/包裹/],[229,/对战区域/],
    [290,/活动/],[1147,/活动/],[555,/活动/],[9000,/尚未接入/]]){
  npc.resource=resource;ui.paint();
  assert.equal(nodes.get('npc-open').disabled,true);
  assert.match(nodes.get('npc-coverage').textContent,hint);
  assert.equal(ui.directTalk(npc),false);
  live.motion.set(0,{...motion,position_requires_resync:true});
  await ui.run(()=>ui.open());
  assert.match(nodes.get('npc-status').textContent,hint);
  assert.deepEqual(posts,[]);live.motion.set(0,motion);
 }
 {
  const original={...npc},caps=ui.capabilities;
  ui.capabilities={229:{open:true,choices:[6]},290:{open:true,choices:[2,3,4,12]}};
  ui.world.map='057';
  Object.assign(npc,{resource:229,entry_generation:9,cell:[162,96]});
  ui.flow={dialog:{npc:32,resource:229,text:'Menu',options:[{id:6,text:'PK'}]}};
  ui.paint();assert.equal(nodes.get('npc-open').disabled,false);
  const buttons=()=>nodes.get('npc-options').children;
  assert.equal(buttons()[0].disabled,true);
  assert.match(nodes.get('npc-route-hint').textContent,/预览.*确认后才扣费.*PK场.*返程.*未核实/);
  for(const [resource,map,x,y,hint,id=2] of [[1149,'035',203,98,/通行证/],[235,'131',99,152,/目的地/],[298,'087',120,160,/下一层/],
   [215,'057',92,196,/首档菜单写 20 级.*30 级.*不会接任务或交宠/],
   [742,'057',108,119,/原级.*150 级.*不会交宠/],[981,'057',118,93,/升降.*150 级.*不会交宠/,1000]]){
   ui.capabilities[resource]={open:true,choices:[id]};
   const option={id,text:'继续'};
   ui.flow={dialog:{npc:32,resource,text:'Menu',options:[option]}};
   Object.assign(npc,{resource,cell:[x,y]});
   ui.world.map=map;ui.paint();
   assert.equal(nodes.get('npc-open').disabled,false);
   assert.match(nodes.get('npc-route-hint').textContent,hint);
   if(resource===215||resource===742||resource===981){
    ui.setWalking(true);
    assert.equal(nodes.get('npc-open').disabled,true);
    await assert.rejects(ui.open(),/停稳/);
    ui.setWalking(false);
    assert.equal(nodes.get('npc-open').disabled,false);
   }
   assert.equal(buttons()[0].disabled,true);
   await assert.rejects(ui.select(option),/只能查看/);
   for(const [zone,cell,gen] of [['059',[x,y],9],[map,[x+1,y],9],[map,[x,y],0]]){
    ui.world.map=zone;Object.assign(npc,{cell,entry_generation:gen});ui.paint();
    assert.equal(nodes.get('npc-open').disabled,true);
    await assert.rejects(ui.open(),/当前无法查看/);
   }
   npc.entry_generation=9;
   assert.deepEqual(posts,[]);
  }
  ui.capabilities[286]={open:true,choices:[2,3,4]};
  ui.world.map='052';
  Object.assign(npc,{resource:286,cell:[45,39]});
  const elder={npc:32,resource:286,text:'你要问我什么？',text_encoding_valid:true,
   speaker_generation:9,inquiry_choices:[2,3,4],
   options:['更多关于黄金玻璃瓶','魔法的镜子','如何得到魔法的镜子'].map((text,i)=>({id:i+2,text,text_encoding_valid:true}))};
  const showReply=dialog=>ui.event({type:'npc_session',state:{dialog},result:{request_id:'hint',status:'received'}});
  showReply({...elder,options:[]});
  assert.match(nodes.get('npc-status').textContent,/没有提供选项/);
  showReply({...elder,inquiry_choices:[]});
  assert.match(nodes.get('npc-status').textContent,/后续操作未开放/);
  showReply(elder);
  assert.match(nodes.get('npc-status').textContent,/可继续询问/);
  assert.deepEqual(buttons().map(b=>b.disabled),[false,false,true]);
  await assert.rejects(ui.select(elder.options[2]),/只能查看/);
  for(const change of [{speaker_generation:10},{inquiry_choices:[]},{text_encoding_valid:false}]){
   ui.flow={dialog:{...elder,...change}};ui.paint();
   assert.ok(buttons().every(b=>b.disabled));
   await assert.rejects(ui.select(elder.options[0]),/只能查看/);
  }
  assert.deepEqual(posts,[]);
  ui.world.map='057';
  ui.world.map='060';
  const clue={resource:259,npc:32,text_encoding_valid:true,text:'*** 继续任务之前, 你需要到黑尔斯波入口去找奥丁(X：195，Y：76)',options:[]};
  showReply(clue);
  assert.match(nodes.get('npc-route-hint').textContent,/153，156/);
  for(const change of [{text_encoding_valid:false},{text:clue.text+'？'},{resource:202}]){
   showReply({...clue,...change});
   assert.doesNotMatch(nodes.get('npc-route-hint').textContent,/153，156/);
  }
  ui.world.map='057';
  showReply(clue);
  assert.doesNotMatch(nodes.get('npc-route-hint').textContent,/153，156/);
  Object.assign(npc,{resource:290,cell:[71,90]});
  const menu={npc:32,resource:290,speaker_generation:npc.entry_generation,text:'我带来了好消息。我给你们带来了免费的装备',text_encoding_valid:true,
   options:[...'一二三'].map((t,i)=>({id:i+2,text:'体验道具'+t,text_encoding_valid:true}))};
  ui.flow={dialog:menu};ui.paint();
  assert.deepEqual(buttons().map(b=>b.disabled),[false,false,false]);
  for(const [rid,map,cell] of [[291,'059',[126,123]],[292,'060',[93,145]],[293,'063',[66,147]],[294,'067',[212,142]]]){
   ui.world.map=map;
   Object.assign(npc,{resource:rid,cell});
   ui.capabilities[rid]={open:true,choices:[2,3,4,...Array.from({length:20},(_,i)=>12+i)]};
   ui.flow={dialog:{...menu,resource:rid}};ui.paint();
   assert.ok(buttons().every(b=>!b.disabled));
   assert.match(nodes.get('npc-route-hint').textContent,/不提供领取/);
   const saved=buttons()[0];
   npc.entry_generation++;
   saved.onclick();ui.paint();
   assert.ok(buttons().every(b=>b.disabled));
   npc.entry_generation--;ui.world.map='057';ui.paint();
   assert.ok(buttons().every(b=>b.disabled));
   ui.world.map=map;
   ui.flow={dialog:{...menu,resource:rid,options:Array.from({length:20},(_,i)=>({id:i+12,text:'道具',text_encoding_valid:true}))}};
   ui.paint();
   for(const b of buttons()){assert.ok(b.disabled);b.onclick()}
   assert.equal(posts.length,0);
  }
  ui.world.map='057';Object.assign(npc,{resource:290,cell:[71,90]});
  ui.flow={dialog:menu};ui.paint();
  const old=buttons()[0];menu.options[0].text_encoding_valid=false;ui.paint();
  assert.ok(buttons().every(b=>b.disabled));
  ui.flow={dialog:{npc:32,resource:290,text:'Menu',options:[{id:12,text:'Item'}]}};
  ui.paint();assert.equal(buttons()[0].disabled,true);buttons()[0].onclick();old.onclick();
  assert.match(nodes.get('npc-route-hint').textContent,/领取/);
  const before=live.entryGeneration;
  live.entryGeneration=22;
  Object.assign(ui.flow.dialog,{revision:4,request_id:'trial-page'});
  const candidate={epoch:7,entry:22,menu:'trial-page',npc:32,revision:4,item:897,count:1,free:2};
  ui.flow.trial={status:'available',candidate};
  ui.paint();
  const trial=key=>nodes.get('npc-trial-'+key);
  trial('preview').onclick();
  const stale=trial('confirm').onclick;
  assert.ok(!trial('confirm').disabled);
  trial('cancel').onclick();stale();
  assert.equal(posts.length,0);
  trial('preview').onclick();
  stale();assert.equal(posts.length,0);
  const confirm=trial('confirm').onclick;
  live.entryGeneration++;confirm();assert.equal(posts.length,0);
  live.entryGeneration=22;
  const dispatch=ui.post,attempts=[];
  ui.post=async(path,body)=>{attempts.push([path,body.expected])};
  confirm();confirm();await new Promise(setImmediate);
  assert.deepEqual(attempts,[['/api/npc/trial-gift',candidate]]);
  assert.ok(trial('confirm').disabled);
  ui.post=dispatch;live.entryGeneration=before;
  ui.flow.trial={status:'unknown'};ui.paint();
  assert.match(trial('note').textContent,/勿重发/);
  assert.ok(trial('preview').disabled&&trial('confirm').disabled);
  ui.flow.trial={status:'delivered'};ui.paint();
  assert.match(trial('note').textContent,/领取记录已确认/);
  assert.doesNotMatch(trial('note').textContent,/请重登/);
  ui.flow={dialog:{resource:229,npc:32,options:[]},trial:{status:'delivered'}};ui.paint();
  assert.equal(nodes.get('npc-trial').hidden,true);
  ui.world.map='059';ui.paint();assert.equal(nodes.get('npc-open').disabled,true);
  ui.world.map='057';ui.world.inventory={pocket:{3:{item:8019}}};
  Object.assign(npc,{resource:201,cell:[130,95]});
  live.entryGeneration=22;
  ui.capabilities[201]={open:true,choices:[82]};
  const next={...candidate,slot:3,choice:82};
  ui.flow={dialog:{npc:32,resource:201,text:'menu',revision:4,request_id:next.menu,
   options:[{id:82,text:'好的，谢谢'}]},kelly:{status:'available',candidate:next}};
  ui.paint();assert.equal(buttons()[0].disabled,true);
  const step=id=>nodes.get('npc-kelly-'+id);
  step('preview').onclick();assert.match(step('note').textContent,/永久交出/);
  const expired=step('confirm').onclick;
  step('cancel').onclick();step('preview').onclick();expired();
  delete ui.world.inventory.pocket[3];step('confirm').onclick();
  assert.deepEqual(posts,[]);
  ui.world.inventory.pocket[3]={item:8019};ui.paint();
  ui.post=async(path,body)=>{attempts.push([path,body.expected])};
  step('confirm').onclick();step('confirm').onclick();await new Promise(setImmediate);
  assert.equal(attempts.length,2);
  assert.deepEqual(attempts[1],['/api/quests/kelly',next]);
  assert.match(buttons()[0].title,/单独的任务预览/);
  for(const id of [92,93,102,112,113,122,135,142,157,250,265]){
   ui.capabilities[201].choices=[id];
   const option={id,text:'合成'};
   ui.flow={dialog:{npc:32,resource:201,revision:id,text:'menu',options:[option]},kelly:{status:'confirmed',choice:82}};
   ui.paint();
   assert.equal(buttons()[0].disabled,true);
   assert.match(buttons()[0].title,/按 Q 核对材料/);
   assert.match(step('note').textContent,/按 Q 核对材料/);
   await assert.rejects(ui.select(option),/制作暂未开放/);
  }
  assert.equal(attempts.length,2);
  ui.post=dispatch;live.entryGeneration=before;delete ui.world.inventory;
  assert.deepEqual(posts,[]);
  Object.assign(npc,original);delete npc.entry_generation;delete ui.world.map;
  ui.flow={};ui.capabilities=caps;
 }
 npc.resource=281;ui.paint();assert.equal(nodes.get('npc-open').disabled,false);
 // Guild writes must pass through the quest preview, never generic NPC select.
 const guildPreviews=[];
 window.questActionUI={canPreview:()=>true};
 ui.previewQuest=d=>guildPreviews.push(d.revision);
 for(const id of [42,52,62,72,82]){
  ui.flow={dialog:{npc:32,resource:250,revision:id,options:[{id,text:'工会'}],text:'贝乐'}};
  ui.paint();
  const option=nodes.get('npc-options').children[0];
  assert.equal(option.disabled,id===82);
  if(!option.disabled)option.onclick();
 }
 assert.deepEqual(guildPreviews,[42,52,62,72]);assert.deepEqual(posts,[]);
 const goddessPreviews=[];
 ui.previewQuest=d=>goddessPreviews.push([d.resource,d.options[0].id]);
 for(const resource of [263,220,217]){
  ui.capabilities[resource]={open:true,choices:[]};
  for(const id of [12,2,32]){
   const dialog={npc:32,resource,revision:id,options:[{id,text:'是'}],text:'女神的祝福'};
   ui.flow={dialog};
   window.questActionUI.canPreview=()=>false;
   ui.paint();
   assert.equal(nodes.get('npc-options').children[0].disabled,true);
   window.questActionUI.canPreview=d=>d===dialog;
   ui.paint();
   const option=nodes.get('npc-options').children[0];
   assert.equal(option.disabled,id===32);
   if(!option.disabled)option.onclick();
  }
 }
 assert.deepEqual(goddessPreviews,[[263,12],[263,2],[220,12],[220,2],[217,12],[217,2]]);
 assert.deepEqual(posts,[],'goddess preview must not select an option or write a quest');
 delete window.questActionUI;
 delete ui.previewQuest;
 {
  const previous=ui.world,entity={key:'5:6',id:6,kind:5,resource:355,entry_generation:7,cell:[159,104]};
  ui.world={entities:{'5:6':entity},map:'057',player:{level:50}};
  ui.capabilities[355]={open:true,choices:[2,3]};
  const dialog={resource:355,npc:6,request_id:'ranch',revision:1,text:'牧场',text_encoding_valid:true,
   options:[2,3,4].map(id=>({id,text:String(id),text_encoding_valid:true})),
   region_menu:{map:'057',level:50,generation:7,choices:[2]}};
  ui.flow={dialog};ui.paint();
  const buttons=()=>nodes.get('npc-options').children,states=()=>buttons().map(b=>b.disabled);
  const first=buttons()[0];assert.equal(first.disabled,false);
  ui.world.player.level=51;ui.paint();
  assert.deepEqual(states(),[true,true,true],'a level change cannot activate another region on the old menu');
  assert.match(nodes.get('npc-route-hint').textContent,/重新对话/);
  first.onclick();assert.deepEqual(posts,[]);
  ui.flow={dialog:{...dialog,request_id:'next',revision:2,region_menu:{...dialog.region_menu,level:51,choices:[3]}}};
  ui.paint();assert.deepEqual(states(),[true,false,true]);
  assert.match(nodes.get('npc-route-hint').textContent,/51.*100/);
  first.onclick();assert.deepEqual(posts,[]);
  entity.entry_generation++;ui.paint();assert(states().every(Boolean));
  entity.entry_generation--;ui.world.map='183';ui.paint();assert(states().every(Boolean));
  ui.world.map='057';delete ui.flow.dialog.region_menu;ui.paint();assert(states().every(Boolean));
  ui.world.player.level=101;ui.paint();assert(states().every(Boolean));
  assert.match(nodes.get('npc-route-hint').textContent,/101 级/);
  ui.flow={dialog:{...dialog,resource:218,options:[]}};ui.paint();
  assert(nodes.get('npc-route-hint').hidden,'a terminal refusal has no stale menu to reopen');
  ui.world=previous;delete ui.capabilities[355];
 }
 const body='arlen1707：@    您好,欢迎您来到<<猎人mm单机版>>@@    我是传送师，可以让您传送到想去的地方，但您必须携带传送戒指，而且每次传送需要收取500GP的费用。';
 const labels=['传送至 贝赫鲁','传送至 黑尔斯波','传送至 米格瑞塔','传送至 马吉利塔','传送至 罗林克斯平原','传送至 鲁狄斯'];
 const menu={npc:32,resource:281,request_id:'text-menu',revision:12,text:body,text_encoding_valid:true,options:labels.map((text,i)=>({id:i+2,text,text_encoding_valid:true}))};
 ui.flow={dialog:menu};const before=JSON.stringify(menu);ui.paint();
 assert.deepEqual(nodes.get('npc-text').textContent.split('\n'),[
  'arlen1707：','    您好,欢迎您来到<<猎人mm单机版>>','',
  '    我是传送师，可以让您传送到想去的地方，但您必须携带传送戒指，而且每次传送需要收取500GP的费用。']);
 assert.equal(nodes.get('npc-text').dataset.textMode,'a7-at-lines-v1');
 assert.deepEqual(nodes.get('npc-options').children.map(b=>b.dataset.choice),[2,3,4,5,6,7]);
 assert.ok(nodes.get('npc-options').children.every(b=>b.disabled),'281 formatting never grants choice permissions');
 assert.deepEqual(nodes.get('npc-options').children.map(b=>b.textContent),labels);
 assert.equal(JSON.stringify(menu),before,'rendering preserves raw dialog strings and IDs');
 for(const [text,expected] of [
  ['@ a@@b@','\n a\n\nb\n'],['丂@𠀀','丂\n𠀀'],['\ufffd@','\ufffd\n'],
  ['a\r\nb\rc\nd','a\nb\nc\nd'],['\\@＠&#64;','\\\n＠&#64;'],
  ['<img src=x onerror=alert(1)>@<script>x</script>&amp;','<img src=x onerror=alert(1)>\n<script>x</script>&amp;']
 ]){
  menu.text=text;menu.text_encoding_valid=true;menu.options=[{id:256,text,text_encoding_valid:true}];ui.paint();
  assert.equal(nodes.get('npc-text').textContent,expected);
  assert.equal(nodes.get('npc-options').children[0].textContent,expected);
  assert.equal(nodes.get('npc-options').children[0].style.whiteSpace,'pre-wrap');
  assert.equal(menu.text,text);assert.equal(menu.options[0].text,text);
 }
 for(const encodingValid of [false,undefined,'true',1]){
  menu.text='\ufffd@@<b>literal</b>\r\n';menu.text_encoding_valid=encodingValid;
  menu.options=[{id:256,text:menu.text,text_encoding_valid:encodingValid}];ui.paint();
  assert.equal(nodes.get('npc-text').textContent,menu.text);
  assert.equal(nodes.get('npc-text').dataset.textMode,'literal-fallback');
  assert.equal(nodes.get('npc-options').children[0].textContent,menu.text);
  assert.equal(nodes.get('npc-options').children[0].dataset.textMode,'literal-fallback');
 }
 menu.resource=283;ui.capabilities[283]={open:true,choices:[256]};
 menu.text='invalid@body';menu.text_encoding_valid=false;
 menu.options=[{id:256,text:'first@@ last',text_encoding_valid:true}];ui.paint();
 assert.equal(nodes.get('npc-text').textContent,'invalid@body','body validity is independent of option validity');
 const button=nodes.get('npc-options').children[0];assert.equal(button.textContent,'first\n\n last');assert.equal(button.disabled,false);
 assert.equal(nodes.get('npc-options').children.length,1,'multiple visual lines remain one server option');
 const box=nodes.get('npc-options'),bodyText=nodes.get('npc-text');
 box.scrollTop=17;bodyText.scrollTop=54;
 ui.paint();
 assert.equal(box.children[0],button);assert.equal(box.scrollTop,17);assert.equal(bodyText.scrollTop,54);
 await button.onclick({detail:2});assert.equal(posts.length,0);
 menu.revision++;await button.onclick();assert.equal(posts.length,0);
 menu.revision--;live.generation=4;await button.onclick();assert.equal(posts.length,0);
 delete live.generation;
 ui.capabilities[283].choices=[];await button.onclick();assert.equal(posts.length,0);
 ui.capabilities[283].choices=[256];ui.paint();
 await button.onclick();assert.equal(posts.length,1);
 assert.equal(posts[0].path,'/api/npc/select');assert.equal(posts[0].body.choice,256);
 assert.equal(posts[0].body.revision,12);assert.equal(posts[0].body.epoch,7);assert.equal(posts[0].body.expected_resource,283);
 menu.options.push({...menu.options[0]});ui.paint();
 assert.equal(box.scrollTop,0);assert.equal(bodyText.scrollTop,0);
 await button.onclick();assert.equal(posts.length,1,'old button cannot select another reply');
 assert.ok(nodes.get('npc-options').children.every(b=>b.disabled),'duplicate IDs remain disabled');
 menu.options=[{id:0,text:'@choose',text_encoding_valid:true}];ui.capabilities[283].choices=[0];ui.paint();
 assert.ok(nodes.get('npc-options').children[0].disabled,'text never makes choice zero actionable');
 menu.resource=383;menu.options=[{id:2,text:'传送至 马吉利塔.',text_encoding_valid:true}];
 ui.capabilities[383]={open:true,choices:[]};ui.paint();
 assert.equal(nodes.get('npc-options').children[0].dataset.choice,2);
 assert.equal(nodes.get('npc-options').children[0].textContent,'传送至 马吉利塔.');
 assert.equal(nodes.get('npc-options').children[0].disabled,true,'starter compound reward remains unavailable');
 assert.equal(posts.length,1,'displaying starter menu never sends the reward intent');
 window.NPC_ASSETS={'npc:383':{name:'莫纳斯'}};
 ui.world.entities['5:32'].resource=383;ui.paint();
 assert.equal(nodes.get('npc-list').children[1].textContent,'莫纳斯 · (1,2)');
 assert.equal(nodes.get('npc-list').children[1].value,'5:32','original names do not replace server identity');
 assert.ok(created.every(tag=>tag==='button'),'untrusted text cannot create markup nodes');
 // Original201 enters a local economic preview; it must not use ordinary A6
 // dispatch or hold NPC run's busy flag while checking the shared UI gate.
 menu.resource=267;menu.options=[{id:201,text:'是',text_encoding_valid:true},{id:202,text:'否',text_encoding_valid:true}];
 ui.capabilities[267]={open:true,choices:[53,72,82,121,202]};
 const learningPanel=document.getElementById('skill-learning-panel');learningPanel.hidden=true;
 let previews=0,opened=0;
 document.querySelector=selector=>({click(){assert.equal(selector,'[data-panel-target="skill-learning-panel"]');opened++;learningPanel.hidden=false}});
 window.skillLearningUI={busy:false,canPreview:d=>d===menu,preview:d=>{assert.equal(d,menu);assert.equal(ui.busy,false);previews++;return true}};
 ui.paint();assert.equal(nodes.get('npc-options').children[0].disabled,false);
 await nodes.get('npc-options').children[0].onclick();assert.equal(previews,1);assert.equal(opened,1);assert.equal(posts.length,1);
 window.skillLearningUI.canPreview=()=>false;ui.paint();assert.equal(nodes.get('npc-options').children[0].disabled,true);
 await nodes.get('npc-options').children[1].onclick();assert.equal(posts.length,2);assert.equal(posts[1].body.choice,202);
 window.skillLearningUI.busy=true;ui.paint();assert.ok(nodes.get('npc-options').children.every(b=>b.disabled));
 window.DailyRoute=require('../../web/daily-route.js');
 const hint=nodes.get('npc-route-hint');
 window.skillLearningUI.busy=false;
 ui.world.map='031';
 const field={resource:339,text_encoding_valid:true,text:'酒流档 笼霸付空苞 弊狼 凉俺甸篮 唱狼 欺榴狼 沥盔俊辑 劝俺甫 摹绊 乐促匙. 弊措 唱甫 档客林摆绰啊?',
  options:[{id:2,text:'档客霖促.',text_encoding_valid:true},{id:4,text:'包缴绝促.',text_encoding_valid:true}]};
 Object.assign(menu,field);ui.paint();
 assert.match(hint.textContent,/网页释义.*只能查看/);
 assert.equal(nodes.get('npc-text').textContent,field.text);
 assert.ok(nodes.get('npc-options').children.every(b=>b.disabled));
 for(const change of [{text:field.text+' '},{resource:308},{options:field.options.slice().reverse()},
   {options:[field.options[0],{...field.options[1],text_encoding_valid:false}]},{text_encoding_valid:false}]){
  Object.assign(menu,field,change);ui.paint();assert.equal(hint.hidden,true);
 }
 Object.assign(menu,field);ui.world.map='035';ui.paint();assert.equal(hint.hidden,true);
 assert.equal(posts.length,2);
 for(const [map,resource,name,coords] of [['017',263,'凌柏林','37，61'],['014',220,'洛维德','134，121']]){
  ui.world.map=map;
  Object.assign(menu,{resource,text:'请找'+name,text_encoding_valid:true,options:[]});
  ui.paint();assert.equal(hint.hidden,false);assert.ok(hint.textContent.includes(coords));
  assert.equal(nodes.get('npc-text').textContent,menu.text);assert.equal(posts.length,2);
  menu.text_encoding_valid=false;ui.paint();assert.equal(hint.hidden,true);
  menu.text_encoding_valid=true;ui.world.map='057';ui.paint();assert.equal(hint.hidden,true);
  ui.world.map=map;menu.text='再见';ui.paint();assert.equal(hint.hidden,true);
 }
 ui.event({type:'phase',phase:'offline'});assert.equal(nodes.get('npc-text').textContent,'');
 assert.equal(nodes.get('npc-options').children.length,0);assert.equal(nodes.get('npc-dialog').hidden,true);
 // Even the first click for Jane can pay out. No generic NPC request.
 window.skillLearningUI.busy=false;
 const alfred={kind:5,resource:265,id:3,key:'5:3',entry_generation:11,cell:[88,131]};
 ui.sync({world:{map:'057',player:{type:1},entities:{'5:3':alfred}},npc_capabilities:{265:{open:true,choices:[]}}});
 ui.selected=alfred.key;
 let checked=0;
 window.professionUI={apply(){},preview(key){
  assert.equal(key,'5:3');assert.equal(ui.busy,false);checked++;return true;
 }};
 await ui.run(()=>ui.open());
 assert.equal(checked,1);
 assert.deepEqual(posts.at(-1),{path:'/api/quests/profession-preview',body:{npc_key:'5:3',npc_generation:11,epoch:7}});
 const total=posts.length;
 live.motion.set(0,{...motion,target:[88,129]});
 await ui.run(()=>ui.open());
 assert.equal(checked,1);assert.equal(posts.length,total);
 live.motion.set(0,motion);
 for(const [resource,role,expected] of [[269,1,'迪特'],[322,1,'芬莉'],[207,1,'波伊'],[265,2,'简']]){
  const entity={...alfred,resource};
  ui.sync({world:{map:'057',player:{type:role},entities:{'5:3':entity}},npc_capabilities:{[resource]:{open:true,choices:[2]}}});
  ui.selected=entity.key;ui.paint();
  const prior=posts.length;
  ui.setWalking(true);
  assert.equal(nodes.get('npc-open').disabled,true);
  assert.match(nodes.get('npc-coverage').textContent,/导航结束/);
  await assert.rejects(ui.open(),/停稳/);
  ui.setWalking(false);
  assert.equal(posts.length,prior);
  assert.equal(nodes.get('npc-open').disabled,false);
  assert.ok(nodes.get('npc-coverage').textContent.includes('仅限'+expected));
  const count=posts.length;
  await ui.run(()=>ui.open());
  assert.equal(posts.length,count+1);assert.equal(posts.at(-1).path,'/api/npc/open');
  assert.equal(posts.at(-1).body.npc_generation,11);assert.equal(posts.at(-1).body.expected_resource,resource);
  const option={id:2,text:'后续',text_encoding_valid:true};
  ui.flow.dialog={resource,npc:3,revision:2,text:'问候',text_encoding_valid:true,options:[option]};
  ui.paint();assert.equal(nodes.get('npc-options').children[0].disabled,true);
  await assert.rejects(ui.select(option),/职业不符/);
  assert.equal(posts.length,count+1);assert.equal(checked,1);
 }
 // Guides share one sprite, but cannot borrow a town's service or offer an actual move.
 for(const [resource,map,cell,size] of [[323,'057',[162,105],4],[324,'059',[91,162],5],[325,'063',[129,73],5],
     [331,'057',[154,93],1],[332,'059',[99,166],1],[333,'063',[134,106],1]]){
  const entity={resource,cell,kind:5,key:'5:3',id:3,entry_generation:17};
  const state={world:{map,player:{type:0},entities:{'5:3':entity}},npc_capabilities:{[resource]:{open:true,choices:[2,3,4,5,6]}}};
  ui.sync({...state,world:{...state.world,map:'038'}});
  ui.selected=entity.key;ui.paint();
  assert.equal(nodes.get('npc-open').disabled,true);
  await assert.rejects(ui.open());
  ui.sync(state);ui.selected=entity.key;
  const before=posts.length;
  ui.setWalking(true);await assert.rejects(ui.open(),/导航/);ui.setWalking(false);
  await ui.run(()=>ui.open());
  assert.equal(posts.length,before+1);
  assert.equal(posts.at(-1).body.expected_resource,resource);
  const options=Array.from({length:size},(_,i)=>({id:i+2,text:'离开',text_encoding_valid:true}));
  ui.flow.dialog={resource,npc:3,revision:3,text:'远行',text_encoding_valid:true,options};
  ui.paint();
  assert.equal(nodes.get('npc-options').children.length,size);
  assert.ok(nodes.get('npc-options').children.every(b=>b.disabled));
  for(const option of options)await assert.rejects(ui.select(option),/只能查看/);
  assert.equal(posts.length,before+1);
 }
 console.log('NPC UI: safe A7 projection, encoding fallback, original IDs, capability checks, receipt precedence and epoch isolation passed');
})().catch(e=>{console.error(e);process.exitCode=1});
