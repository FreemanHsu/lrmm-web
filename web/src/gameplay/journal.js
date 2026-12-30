/* QuestLogMain and the printed cards are references. Only server rows and
   live contacts can describe the next step, its terms or its outcome. */
(function(root){
'use strict';
const page=q=>q.origin==='shared'||q.origin==='story'?'world':'general';
const originals={
 1:[210,'057'],2:[251,'017'],3:[210,'057'],4:[266,'031'],5:[270,'002'],6:[259,'060'],7:[319,'050'],
 104:[263,'017'],105:[220,'014'],106:[217,'002'],109:[215,'057'],132:[207,'057'],133:[207,'057'],
 138:[250,'057'],139:[250,'057'],140:[250,'057'],141:[250,'057'],142:[250,'057'],
 143:[248,'057'],144:[248,'057'],145:[206,'059']
};
const exceptions={
 1:'本服验三珠并保留给神树，原卡所列 3000 GP 不另发。',
 2:'完成后可在神树原位再问一次，继续下一段。',
 3:'原卡写 5 FP。本服由德比代递，交三果推进剧情，不发 FP。',
 109:'本服 Lv20 可接，交宠前请核对口袋中的飞天龙。',
 138:'本服原位允许提早接取，报告仍须达到 Lv10。'
};
function syncOptions(select,rows){
 if(select.options.length===rows.length&&rows.every((r,i)=>select.options[i].value===String(r.id)))return;
 const chosen=select.value;
 select.replaceChildren(...rows.map(q=>new Option(q.title,String(q.id))));
 if(rows.some(r=>String(r.id)===chosen))select.value=chosen;
}
// A remote destination is a map hint only. Recheck the actor, live branch
// and walkable stand on arrival. Never derive a service key from a caption.
function goal(q,w,pack=root.NPC_ASSETS){
 if(!q||page(q)!=='world'||!originals[q.id])return;
 let [person,map]=originals[q.id];
 const g=w.game;
 if(q.id===140&&q.state===1){
  const ripe=items=>(items||[]).reduce((n,x)=>n+(x.kind===4421?x.qty:0),0);
  if(ripe(g.bag)+ripe(g.economy?.vault)<10)[person,map]=[320,'015'];
 }
 if(q.id===141&&q.state===1&&!g.quests.flags?.[299])[person,map]=[268,'084'];
 if(q.id===142&&q.state)[person,map]=[311,'059'];
 if(q.id===145&&q.state)[person,map]=[205,'063'];
 const key='story:'+q.id+':'+person;
 const station=map===w.map&&g.story?.find(s=>s.id===q.id&&s.person===person&&s.key===key);
 const cell=station?.cell||pack?.maps?.[map]?.find(r=>r[0]===person)?.slice(1,3);
 const name=station?.name||pack?.people?.[person]?.name||q.npc;
 return {map,person,cell,station,name,description:map+' '+name+(cell?' ('+cell+')':'')};
}
function compare(q){
 return [exceptions[q.id],'本服目标 · '+q.objective,'本服奖励 · '+(q.reward||'无额外奖励')].filter(Boolean).join('\n');
}
const floor=(at,min,max)=>Math.max(min,Math.min(max,at));
const rowHeight=15;
class Journal{
 constructor(a,panel,submit){
  this.a=a;
  const {make,button,line}=a.ui;
  const tabs=make('div','quest-tabs');
  this.tabs={};
  for(const [key,name] of [['world','世界任务'],['general','一般任务']]){
   const b=button('quest-tab-'+key,name,()=>this.tab(key));
   b.setAttribute('aria-controls','quest-index');
   tabs.append(b);this.tabs[key]=b;
  }
  this.index=make('div','quest-index');
  this.index.setAttribute('aria-label','任务目录');
  this.index.setAttribute('role','group');
  this.index.onscroll=()=>this.progress();
  this.index.onkeydown=e=>this.key(e);
  this.remembered={};
  if(typeof ResizeObserver==='function'){
   new ResizeObserver(()=>this.reveal()).observe(this.index);
  }
  const scroll=(id,label,sign)=>{
   const b=button('quest-scroll-'+id,label,()=>{this.index.scrollTop+=sign*rowHeight});
   b.title=label;b.setAttribute('aria-controls','quest-index');
   return b;
  };
  this.thumb=make('input','quest-scroll');
  Object.assign(this.thumb,{type:'range',min:0,max:0,step:1,value:0});
  this.thumb.setAttribute('aria-label','滚动任务目录');
  this.thumb.oninput=()=>{this.index.scrollTop=Number(this.thumb.value)*rowHeight};
  this.count=make('strong','quest-title');
  this.detail=make('div','quest-detail');this.detail.tabIndex=0;
  this.detail.setAttribute('aria-label','任务详情');
  this.hint=make('div','quest-original');
  this.detail.append(make('b','quest-npc'),this.hint,make('div','quest-dialog'),make('div','quest-objective'),
   make('div','quest-reward'),make('b','quest-eligibility'),make('small','quest-reason'),make('small','quest-route'));
  this.track=button('quest-track','追踪',()=>{
   const q=a.task();
   if(!q)return;
   this.following=this.following===q.id?null:q.id;
   a.paint();
  });
  this.follow=button('quest-follow','',()=>{if(this.following)a.visit(this.following)});
  this.follow.hidden=true;
  a.game.panel.append(this.follow);
  this.old=button('quest-card','原卡对照',()=>this.openCard());
  this.find=button('quest-story','找原位',()=>this.locate());
  const map=button('quest-locate','地图定位',()=>{
   const task=a.task();
   if(!task)return;
   a.destination.value=this.destination(task);
   a.paint();
   this.onMap?.(map);
  });
  const tools=make('div','quest-tools');tools.append(this.track,this.old,this.find,map);
  const go=button('quest-go','前往',()=>{
   const q=a.task();
   if(!q)return;
   if(q.origin==='story')this.locate(go);
   else this.route(q.map,q,go);
  });
  const actions=line(go,submit);actions.id='quest-actions';
  panel.append(tabs,this.count,this.index,scroll('up','向上滚动',-1),this.thumb,scroll('down','向下滚动',1),
    a.quest,this.detail,actions,tools);
  this.initCard(panel);
 }
 initCard(panel){
  const {make,button}=this.a.ui;
  this.dialog=make('dialog','quest-card-view');
  this.dialog.setAttribute('aria-labelledby','quest-card-title');
  this.heading=make('strong','quest-card-title');
  this.image=make('img','quest-card-image');
  this.actual=make('div','quest-card-terms');
  this.dialog.append(this.heading,button('quest-card-close','返回任务簿',()=>this.dialog.close()),
   make('p','','原卡仅供对照，人物、条件与奖励以本服任务为准。'),this.image,this.actual);
  // Let the browser handle Escape. A card must not invoke field shortcuts.
  this.dialog.onkeydown=e=>e.stopPropagation();
  panel.append(this.dialog);
 }
 openCard(){
  const q=this.a.task();
  if(!q||!goal(q,this.a.game.w)||this.dialog.open)return;
  this.heading.textContent=q.title+' · 原卡对照';
  this.actual.textContent=compare(q);
  this.image.alt=q.title+' 原版任务卡';
  this.image.src='ui/qu'+String(q.id).padStart(4,'0')+'.png';
  this.dialog.showModal();
  this.dialog.scrollTop=0;
 }
 clear(retain){
  if(this.dialog.open)this.dialog.close();
  this.image.removeAttribute('src');this.image.alt='';
  this.follow.hidden=true;this.follow.textContent='';
  this.follow.title=this.find.title='';
  this.old.hidden=this.find.hidden=this.hint.hidden=true;
  this.track.setAttribute('aria-pressed','false');this.track.textContent='追踪';
  this.actual.textContent=this.heading.textContent=this.hint.textContent=this.count.title='';
  if(!retain){this.following=null;this.remembered={}}
  this.index.replaceChildren();this.entries=[];this.selected=null;this.current=null;
 }
 destination(task){
  if(task.origin==='story')return goal(task,this.a.game.w)?.map||task.map;
  return task.map;
 }
 route(map,task,from){
  const step=this.a.guideTo(map,task);
  // Never infer a ride from travel-list: an unrelated, unsubmitted ride
  // may still be selected when this particular leg is entirely on foot.
  if(step?.type==='ride'&&step.to===this.a.to.value)this.onRide?.(from);
 }
 locate(from=this.find){
  const a=this.a,w=a.game.w;
  if(!w)return;
  const target=goal(a.task(),w);
  if(!target)return;
  if(target.map===w.map){
   a.destination.value=target.map;
   if(target.station)a.game.npcs.locate(target.station.key);
   else a.game.net.gameNote('此人目前没有该任务的对话，请检查已接进度。');
   a.paint();
   return;
  }
  this.route(target.map,null,from);
 }
 select(id){
  this.a.quest.value=String(id);
  this.a.paint();
 }
 tab(key){
  if(this.current===key)return;
  const list=this.a.data?.quests.rows.filter(q=>page(q)===key);
  if(list?.length)this.select(list.find(q=>q.id===this.remembered[key])?.id??list[0].id);
 }
 key(e){
  const i=this.entries.findIndex(b=>b===e.target);
  const target={Home:0,End:this.entries.length-1,ArrowUp:i-1,ArrowDown:i+1,PageUp:i-5,PageDown:i+5}[e.key];
  if(i<0||target==null||e.isComposing||e.altKey||e.metaKey||e.ctrlKey)return;
  e.preventDefault();
  this.entries[floor(target,0,this.entries.length-1)].focus();
 }
 progress(){
  this.thumb.value=Math.round(this.index.scrollTop/rowHeight);
 }
 reveal(){
  const i=this.entries?.findIndex(b=>b.dataset.id===String(this.selected));
  if(!(i>=0)||!this.index.clientHeight)return;
  const y=i*rowHeight;
  this.index.scrollTop=floor(this.index.scrollTop,y+rowHeight-this.index.clientHeight,y);
  this.progress();
 }
 directory(t,rows){
  const {button,set}=this.a.ui;
  const key=page(t),view=rows.filter(q=>page(q)===key);
  if(this.current!==key||view.length!==this.entries.length||view.some((q,i)=>this.entries[i].dataset.id!==String(q.id))){
   this.current=key;
   this.index.dataset.page=key;
   for(const [k,b] of Object.entries(this.tabs)){
    b.setAttribute('aria-pressed',String(k===key));
    b.disabled=!rows.some(q=>page(q)===k);
   }
   this.entries=view.map(q=>{
    const b=button('','',()=>this.select(q.id));
    b.dataset.id=String(q.id);
    return b;
   });
   this.index.replaceChildren(...this.entries);
   this.thumb.max=Math.max(0,view.length-5);
   this.thumb.disabled=view.length<=5;
   this.selected=null;
  }
  for(const [i,q] of view.entries()){
   const b=this.entries[i],status=q.state===0&&!q.allowed?'未接取':['可接取','进行中','已完成'][q.state];
   set(b,(this.following===q.id?'追踪 · ':'')+status+'　'+q.id+' '+q.title);
   if(b.title!==b.textContent)b.title=b.textContent;
   if(b.getAttribute('aria-pressed')!==String(q.id===t.id))b.setAttribute('aria-pressed',String(q.id===t.id));
  }
  if(this.selected!==t.id){
   this.selected=t.id;this.remembered[key]=t.id;
   this.detail.scrollTop=0;this.reveal();
   if(this.dialog.open)this.dialog.close();
  }
 }
 paint(t,rows){
  const {game,ui}=this.a;
  this.directory(t,rows);
  this.count.title=this.count.textContent;
  if(this.dialog.open)ui.set(this.actual,compare(t));
  const tracked=this.following&&rows.find(q=>q.id===this.following);
  this.follow.hidden=!tracked;
  if(tracked){
   const place=goal(tracked,game.w)?.description||tracked.map+' '+tracked.npc+' ('+tracked.cell+')';
   const text=tracked.title+' · '+place;
   ui.set(this.follow,(tracked.state===2?'已完成 · ':'追踪 · ')+text);
   this.follow.title=text+'\n'+tracked.objective;
  }
  this.track.setAttribute('aria-pressed',String(this.following===t.id));
  ui.set(this.track,this.following===t.id?'取消追踪':'追踪');
  const target=goal(t,game.w);
  this.old.hidden=!target;
  this.find.hidden=this.hint.hidden=!target||t.id===1;
  if(!target)return;
  this.find.disabled=target.map===game.w.map&&!target.station;
  this.find.title='只指路，不接交 · '+target.description;
  ui.set(this.hint,(t.id===3?'代递 · ':'原位 · ')+target.description+
   (this.find.disabled?' · 当前无此分支':target.station?.near?' · 请点击人物交谈':''));
  return target;
 }
}
if(typeof module==='object'&&module.exports)module.exports={Journal,syncOptions,goal,page,compare};
root.RemakeJournal={Journal,syncOptions,goal};
})(globalThis);
