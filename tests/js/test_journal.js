'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {Journal,syncOptions,goal,page,compare}=require('../../web/src/gameplay/journal.js');
const {Adventure,routeIndex}=require('../../web/src/gameplay/adventure.js');
const original=[1,2,3,4,5,6,7,104,105,106,109,132,133,138,139,140,141,142,143,144,145];
const shared=[1,2,104,105,106,138,139];

function quest(id,state=0){
 return {id,state,origin:shared.includes(id)?'shared':original.includes(id)?'story':'local',
  map:'057',cell:[163,89],title:'任务'+id,allowed:true,npc:'德比',near:true,objective:'目标'+id,
  dialog:'台词'+id,reward:'本服'+id,reason:'限制'+id};
}
function meeting(id,person){
 return {id,person,key:'story:'+id+':'+person,cell:[70,151],stand:[70,148],near:true,name:'贝乐'};
}
function world(){
 const rows=[...original,...Array.from({length:73},(_,i)=>401+i)].map(id=>quest(id));
 return {map:'057',game:{story:[meeting(138,250)],quests:{rows,flags:{}},bag:[],economy:{vault:[]}}};
}
function fixture(){
 const nodes=new Map(),calls=[],w=world();
 function make(tag,id='',textContent=''){
  const n={
   id,tag,textContent,dataset:{},attrs:{},children:[],clientHeight:75,scrollTop:0,
   getAttribute(k){return this.attrs[k]},setAttribute(k,v){this.attrs[k]=String(v)},
   removeAttribute(k){delete this[k]},append(...items){this.children.push(...items)},
   replaceChildren(...items){this.children=items},focus(){this.focused=true},
   close(){this.open=false},showModal(){this.open=true}
  };
  if(id)nodes.set(id,n);
  return n;
 }
 function button(id,text,callback){return Object.assign(make('button',id,text),{onclick:callback})}
 function line(...items){const n=make('div');n.append(...items);return n}
 const ui={make,button,line,set:(n,v)=>{n.textContent=v},el:id=>nodes.get(id)};
 const session={ui,game:{w,panel:make('section'),npcs:{
  provider:()=>null,authorized:()=>true,locate:k=>calls.push(['locate',k])},
  net:{game:(...v)=>calls.push(['game',...v]),gameNote:m=>calls.push(['notice',m])}},
  quest:make('select','quest-list'),data:w.game,index:{groups:new Map([['057',1],['015',1],['084',1],['063',1]])},
  task:Adventure.prototype.task,paint(){Adventure.prototype.paintQuest.call(this,this.data.quests,false)},
  to:{value:''},destination:{value:''},guideTo:map=>calls.push(['navigate',map]),visit:id=>calls.push(['open',id])};
 session.quest.value='1';
 const panel=make('section','quest-panel'),submit=button('quest-submit','',()=>Adventure.prototype.submit.call(session));
 const journal=session.journal=new Journal(session,panel,submit);
 session.paint();
 return {w,session,journal,calls,el:ui.el};
}
test('94-row journal separates seven shared and fourteen story quests from every local row',()=>{
 const {journal:j,session:a,el,calls}=fixture();
 assert.equal(j.current,'world');
 assert.equal(j.entries.length,21);
 assert.deepEqual(j.entries.map(b=>Number(b.dataset.id)),original);
 assert.equal(el('quest-tab-world').getAttribute('aria-pressed'),'true');
 assert.equal(el('quest-story').hidden,true); // Derby prologue is still quest:1.
 assert.equal(el('quest-submit').disabled,false);
 el('quest-tab-general').onclick();
 assert.equal(j.current,'general');assert.equal(j.entries.length,73);
 assert.equal(a.quest.value,'401');assert.equal(j.old.hidden,true);
 j.openCard();assert.ok(!j.dialog.open);
 j.entries.at(-1).onclick();
 assert.equal(j.index.scrollTop,68*15);
 el('quest-tab-world').onclick();j.entries.at(-1).onclick();
 assert.equal(a.quest.value,'145');
 assert.equal(j.index.scrollTop,16*15);
 assert.equal(el('quest-submit').disabled,true);
 assert.equal(el('quest-objective').textContent,'目标145');
 assert.equal(el('quest-reward').textContent,'本服145');
 el('quest-submit').onclick(); // bypassing the disabled button still cannot submit
 assert.deepEqual(calls,[]);
 el('quest-tab-general').onclick();assert.equal(a.quest.value,'473');
 a.quest.value='3';a.paint();assert.equal(j.current,'world');assert.equal(j.index.scrollTop,30);
 const before=j.entries;
 j.index.scrollTop=120;j.detail.scrollTop=48;a.paint();
 assert.equal(j.entries,before);assert.equal(j.index.scrollTop,120);assert.equal(j.detail.scrollTop,48);
 const e={key:'End',target:j.entries[1],preventDefault(){this.prevented=true}};
 j.key(e);assert.ok(e.prevented);assert.ok(j.entries.at(-1).focused);assert.equal(a.quest.value,'3');
 assert.deepEqual(calls,[]);
});
test('only the original IDs open printed cards and the live terms stay visible',()=>{
 const {session:a,journal:j,el,calls}=fixture();
 for(const id of original){
  j.select(id);el('quest-card').onclick();assert.equal(j.dialog.open,true);
  assert.equal(j.image.src,'ui/qu'+String(id).padStart(4,'0')+'.png');
  assert.ok(j.actual.textContent.includes('本服'+id));
  if(id===3)assert.match(j.actual.textContent,/5 FP.*不发 FP/);
  el('quest-card-close').onclick();assert.equal(j.dialog.open,false);
 }
 j.select(145);j.openCard();
 a.task().objective='水果箱子已存仓，请取出';a.paint();
 assert.match(j.actual.textContent,/水果箱子已存仓/);
 j.select(401);assert.equal(j.dialog.open,false);assert.equal(j.old.hidden,true);
 assert.equal(page({id:1}),'general');assert.equal(goal(quest(401),a.game.w),undefined);
 assert.equal(goal({...quest(3),origin:'local'},a.game.w),undefined);
 assert.equal(goal({...quest(107),origin:'story'},a.game.w),undefined);
 assert.match(compare(quest(138)),/Lv10/);
 assert.deepEqual(calls,[]);
});
test('following and returning to the same quest are local and clear on character change',()=>{
 const {journal:j,calls}=fixture();
 j.select(3);j.track.onclick();
 assert.equal(j.track.getAttribute('aria-pressed'),'true');assert.equal(j.follow.hidden,false);
 j.select(401);assert.equal(j.track.getAttribute('aria-pressed'),'false');
 j.follow.onclick();assert.deepEqual(calls,[['open',3]]);
 j.select(3);j.track.onclick();assert.equal(j.follow.hidden,true);
 j.track.onclick();j.openCard();j.clear(false);
 assert.equal(j.dialog.open,false);assert.equal(j.image.src,undefined);
 assert.equal(j.follow.hidden,true);assert.equal(j.follow.textContent,'');
 assert.equal(j.entries.length,0);assert.equal(j.following,null);
 assert.equal(j.actual.textContent,'');assert.deepEqual(j.remembered,{});
});
test('same actor, different live topic or map cannot grant a contact from the journal',()=>{
 const {journal:j,calls,el,w}=fixture();
 j.select(138);j.find.onclick();
 assert.deepEqual(calls.pop(),['locate','story:138:250']);
 assert.equal(el('quest-submit').disabled,false);
 el('quest-submit').onclick();
 assert.deepEqual(calls.pop(),['game','quest_start',{target:'138'}]);
 j.select(139);assert.equal(j.find.disabled,true);j.find.onclick();assert.equal(calls.pop()[0],'notice');
 w.game.story=[meeting(139,250)];j.select(139);
 assert.equal(j.find.disabled,false);j.find.onclick();assert.deepEqual(calls.pop(),['locate','story:139:250']);
 j.select(2);j.find.onclick();assert.deepEqual(calls.pop(),['navigate','017']);
 j.select(145);j.find.onclick();assert.deepEqual(calls.pop(),['navigate','059']);
 w.game.quests.rows.find(q=>q.id===145).state=1;
 j.find.onclick();assert.deepEqual(calls.pop(),['navigate','063']);
 assert.deepEqual(calls,[]);
});
test('walk targets distinguish ripe fruit, stored pieces, inscription and both recipients',()=>{
 const w=world(),g=w.game;
 assert.equal(goal(quest(140),w).person,250);
 g.bag.push({kind:4421,qty:9},{kind:4420,qty:20});
 assert.equal(goal(quest(140,1),w).person,320);
 g.economy.vault.push({kind:4421,qty:1});
 assert.equal(goal(quest(140,1),w).person,250);
 assert.equal(goal(quest(141,1),w).person,268);
 g.quests.flags[299]=1;assert.equal(goal(quest(141,1),w).person,250);
 assert.equal(goal(quest(142),w).person,250);
 for(const state of [1,2]){
  assert.equal(goal(quest(142,state),w).person,311);assert.equal(goal(quest(145,state),w).person,205);
 }
 assert.equal(goal(quest(3),w).person,210);assert.equal(goal(quest(104),w).person,263);
 const pack={maps:{'014':[[220,37,61]]},people:{220:{name:'凌柏林'}}};
 assert.equal(goal(quest(105),w,pack).description,'014 凌柏林 (37,61)');
});
test('all four controls share a row and map location opens from its own button without navigating',()=>{
 const {el,session,journal,calls}=fixture();
 const row=el('quest-tools'),map=el('quest-locate');
 assert.deepEqual(row.children.map(n=>n.id),['quest-track','quest-card','quest-story','quest-locate']);
 session.quest.value='145';
 session.paint();
 assert.equal(el('quest-story').hidden,false);
 journal.onMap=from=>calls.push(['map',from.id]);
 map.onclick();
 assert.equal(session.destination.value,'059');
 assert.deepEqual(calls,[['map','quest-locate']]);
});
test('map location for new errands follows intermediate stops, keeping shared quest positions',()=>{
 const {journal:j,w}=fixture(),g=w.game;
 assert.equal(j.destination(quest(140,1)),'015');
 g.bag=[{kind:4421,qty:9}];g.economy.vault=[{kind:4421,qty:1}];
 assert.equal(j.destination(quest(140,1)),'057');
 assert.equal(j.destination(quest(141,1)),'084');
 g.quests.flags[299]=1;
 assert.equal(j.destination(quest(141,1)),'057');
 assert.equal(j.destination(quest(142,1)),'059');
 assert.equal(j.destination(quest(145,1)),'063');
 for(const id of [...shared,401])assert.equal(j.destination(quest(id)),'057');
});
test('a 111 draft cannot open the map on a new 057 to 015 walk or an old local approach',()=>{
 const {journal:j,session:a,el,w,calls}=fixture();
 const {zones}=require('../../server/internal/maps/atlas.json');
 w.maps=Object.entries(zones).map(([map,z])=>({map,walk:z.walk}));
 w.travel={near:false,destinations:zones['057'].travel.map(map=>({map}))};
 assert.ok(w.travel.destinations.some(r=>r.map==='111'));
 w.transfers={'111':['111']};
 a.index=routeIndex(w);a.to.value='111';a.guideTo=Adventure.prototype.guideTo;
 a.game.world={move:(kind,r)=>calls.push([kind,r.destination])};
 a.game.approach=t=>calls.push(['approach',t.id]);
 j.onRide=b=>calls.push(['map',b.id]);
 w.game.quests.rows.find(t=>t.id===140).state=1;
 j.select(140);el('quest-go').onclick();j.find.onclick();
 assert.deepEqual(calls.splice(0),[['navigate','015'],['navigate','015']]);
 assert.equal(a.to.value,'111');assert.equal(a.destination.value,'015');
 const legacy=w.game.quests.rows.find(t=>t.id===401);
 legacy.near=false;
 j.select(401);el('quest-go').onclick();
 assert.deepEqual(calls.splice(0),[['approach',401]]);
 legacy.map='111';el('quest-go').onclick();
 assert.deepEqual(calls.splice(0),[['approach',undefined],['map','quest-go']]);
});
test('journey hint and map search follow active intermediate steps without mutating the issuer',t=>{
 const guide=require('../../web/src/ui/guide.js'),saved=global.NPC_ASSETS;
 global.NPC_ASSETS={maps:{'015':[[320,86,79]],'084':[[268,119,124]]},
  people:{320:{name:'香气之树'},268:{name:'久远的石碑'}}};
 t.after(()=>{if(saved)global.NPC_ASSETS=saved;else delete global.NPC_ASSETS});
 const w=world(),g=w.game;
 g.pets={mix_skill:1};g.quests.rows=[quest(140,1)];
 assert.equal(guide.task(w,'057'),undefined);
 assert.deepEqual(guide.task(w,'015').cell,[86,79]);
 assert.match(guide.next(w).hint,/015 的香气之树/);
 assert.equal(g.quests.rows[0].map,'057');
 g.economy.vault.push({kind:4421,qty:10});
 assert.equal(guide.task(w,'015'),undefined);
 assert.equal(guide.task(w,'057').id,140);
 g.quests.rows=[quest(141,1)];
 assert.match(guide.next(w).hint,/084 的久远的石碑/);
 assert.deepEqual(guide.task(w,'084').cell,[119,124]);
 g.quests.flags[299]=1;
 assert.equal(guide.task(w,'084'),undefined);
 assert.equal(guide.task(w,'057').id,141);
 for(const id of shared){
  g.quests.rows=[quest(id,1)];
  assert.equal(guide.task(w,'057'),g.quests.rows[0]);
 }
});
test('reordering or replacing rows retains a valid selection without stale options',t=>{
 const previous=globalThis.Option;
 t.after(()=>{if(previous)globalThis.Option=previous;else delete globalThis.Option});
 globalThis.Option=class{constructor(text,value){Object.assign(this,{text,value,dataset:{}})}};
 const select={options:[],value:'',replaceChildren(...entries){this.options=entries;this.value=entries[0]?.value}};
 const rows=[quest(2),quest(3),quest(401)];
 syncOptions(select,rows);select.value='3';
 const before=select.options;
 syncOptions(select,rows);assert.equal(before,select.options);
 syncOptions(select,rows.toReversed());assert.equal(select.value,'3');
 assert.equal(select.options[0].value,'401');
 syncOptions(select,[quest(1),quest(2)]);assert.equal(select.value,'1');
});
