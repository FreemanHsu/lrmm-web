const {test}=require('node:test');
const assert=require('node:assert/strict');
const {castFields,advice,skillDetails}=require('../../web/src/gameplay/adventure.js');
test('skill details distinguish hero requirements from the current skill rank',()=>{
 const row={description:'单体伤害',level:0,max_level:3,required_level:1,cost:10,mp:15,range:8,cooldown:5.5};
 const initial=skillDetails(row);
 assert.equal(initial.button,'学习 · 10 GP');
 assert.match(initial.detail,/学习需角色 Lv\.1/);
 assert.equal(initial.max,false);
 const next=skillDetails({...row,level:1,required_level:2,cost:20});
 assert.equal(next.button,'升级 · 20 GP');
 assert.match(next.detail,/升级需角色 Lv\.2/);
 const full=skillDetails({...row,level:3,required_level:0,cost:0});
 assert.equal(full.max,true);
 assert.equal(full.button,'已满级');
 assert.equal(full.detail,'单体伤害\n已满级\n15 MP · 8 格 · 冷却 5.5 秒');
 assert.match(skillDetails({...row,range:0}).detail,/· 自身 ·/);
});
test('cast payload targets only selected live actors',()=>{
 const row={key:'bite',enemy:true,pet:true},m={id:'owl'},p={id:'a',hp:2,place:'team'};
 assert.deepEqual(castFields(row,m,p),{key:'bite',target:'owl',other:'a'});
 for(const v of [null,{...p,hp:0},{...p,place:'vault'}])assert.equal(castFields(row,m,v),undefined);
 assert.equal(castFields(row,null,p),undefined);
 assert.deepEqual(castFields({key:'heal'},m,p),{key:'heal'});
});
test('starter guide distinguishes unlocking, wearing, and deployment',()=>{
 const w={game:{grants:{}}};
 assert.match(advice(w),/1000/);
 w.game.grants={gold:true,equipment:true,supplies:true};
 assert.match(advice(w),/穿戴/);
 Object.assign(w.game,{armor:5905,weapon:5911});
 assert.match(advice(w),/初宠/);
 w.game.grants.pet=true;
 assert.match(advice(w),/出战/);
 w.pets=[{}];w.player={level:2};
 Object.assign(w.game,{skills:{points:0},pets:{mix_skill:0,dex:{recipes:[]}}});
 assert.match(advice(w),/已解锁/);
 assert.doesNotMatch(advice(w),/奶嘴鹰|主副顺序/);
});
test('shared entry opens the remake only on the local game profiles',async()=>{
 const fs=require('node:fs'),vm=require('node:vm');
 const script=fs.readFileSync(require.resolve('../../web/src/main.js'),'utf8');
 for(const [hostname,port,allowed] of [
  ['[::1]','19401',true],['[::1]','19402',true],['[::1]','19404',true],['[::1]','19400',true],
  ['[::1]','19264',false],['[::1]','19260',false],['[::1]','19374',false],['[::1]','19370',false],['[::1]','19384',false],['[::1]','19380',false],['[::1]','19394',false],['[::1]','19390',false],['[::1]','19154',false],['[::1]','19150',false],['[::1]','19044',false],['[::1]','19040',false],['[::1]','18904',false],['[::1]','18972',false],['[::1]','18872',false],['[::1]','18874',false],['[::1]','18974',true],['[::1]','19403',false],['[::1]','18800',false],['localhost','19404',false],
 ]){
  let calls=0;
  const main={textContent:''};
  await vm.runInNewContext(script,{
   window:{location:{hostname,port,search:'?mode=remake'},startRemake:()=>calls++},
   URLSearchParams,document:{querySelector:()=>main}
  });
  assert.equal(calls,Number(allowed),hostname+':'+port);
  assert.equal(main.textContent==='',allowed);
 }
});
test('quest markers use the current floor and separate overlapping contacts',()=>{
 const {markers}=require('../../web/src/gameplay/adventure.js');
 const board={id:301,map:'085',cell:[31,72],npc:'悬赏官',state:0};
 const local={...board,id:306,map:'094'};
 const guide={...local,id:208,npc:'夜巡队长'};
 const rows=markers([board,guide,local,{...local,id:309}],'094');
 assert.deepEqual(rows.map(x=>x.q.id),[208,306]);
 assert.ok(rows[1].offset-rows[0].offset>=26);
 assert.equal(markers([{...local,state:2},{...local,id:309}],'094')[0].q.id,309);
});

test('skill shortcuts ignore consumed keys, composition, held keys and editable controls',()=>{
 const {skillShortcut}=require('../../web/src/gameplay/adventure.js');
 const key={key:'9',target:{}};
 assert.equal(skillShortcut(key),8);
 assert.equal(skillShortcut(key,true),-1);
 assert.equal(skillShortcut({...key,shiftKey:true}),-1);
 assert.equal(skillShortcut({...key,key:'1'}),0);
 for(const extra of [{key:'0'},{key:'a'},{keyCode:229},{isComposing:true},{repeat:true},
   {metaKey:true},{altKey:true},{ctrlKey:true},{defaultPrevented:true},{target:{closest:()=>true}}]){
  assert.equal(skillShortcut({...key,...extra}),-1);
 }
});

test('manual skill selection and quick casts share the same cooldown, busy and channel gates',()=>{
 const {Adventure}=require('../../web/src/gameplay/adventure.js');
 const sent=[],row={key:'heal',name:'治疗',level:1,remaining:0,remaining_ms:0},skills={rows:[row]};
 const nodes={},quick={},net={connected:true,gameOp:{},game:(...args)=>sent.push(args)};
 const a=Object.assign(Object.create(Adventure.prototype),{
  data:{skills},assist:{manual(){}},game:{net,enemy:()=>null,pets:{selected:()=>null}},
  skill:{value:'heal',options:[{dataset:{}}]},quick:{children:[quick]},castStatus:{},
  ui:{el:id=>nodes[id]??={},put(){},set(node,text){node.textContent=text}}
 });
 for(const [subject,key,value] of [[skills,'casting','heal'],[row,'remaining',2],[row,'remaining_ms',50],
  [row,'level',0],[net.gameOp,'id','pending'],[net,'busy',true],[net,'connected',false]]){
  const previous=subject[key];subject[key]=value;
  a.paintSkills(skills,!!net.gameOp.id||net.busy||!net.connected);
  assert.equal(quick.disabled,true,key);assert.equal(nodes['skill-cast'].disabled,true,key);
  a.cast(row);subject[key]=previous;
 }
 a.cast({...row});assert.deepEqual(sent,[]);
 a.paintSkills(skills,false);
 assert.equal(quick.disabled,false);assert.equal(nodes['skill-cast'].disabled,false);
 a.cast(row);assert.deepEqual(sent,[['cast',{key:'heal'}]]);
 assert.equal(castFields({pet:true,key:'bite'},null,{id:'x',place:'team',hp:1,effective_hp:0}),undefined);
});
test('quest hand-in status follows the current server task and NPC range',()=>{
 const {handInStatus}=require('../../web/src/gameplay/adventure.js');
 const active={state:1,near:true,allowed:true};
 assert.equal(handInStatus(active),'可交付');
 assert.equal(handInStatus({...active,allowed:false}),'暂不可交付');
 assert.equal(handInStatus({...active,near:false}),'交付需靠近任务人物');
 for(const state of [0,2])assert.equal(handInStatus({...active,state}),'');
});

test('pet combat mode reuses the window and resets scrolling on each transition',()=>{
 const {Adventure}=require('../../web/src/gameplay/adventure.js');
 const body={scrollTop:204},panel={dataset:{},querySelector:()=>body},attributes={};
 const mode={setAttribute:(k,v)=>attributes[k]=v,closest:()=>panel};
 const a=Object.assign(Object.create(Adventure.prototype),{mode});
 for(const compact of [true,false]){
  a.petMode(compact);
  assert.equal(panel.dataset.petOnly,String(compact));
  assert.equal(attributes['aria-pressed'],String(compact));
  assert.ok(mode.textContent.includes(compact?'人物技能':'只看宠技'));
  assert.equal(body.scrollTop,0);
 }
});
