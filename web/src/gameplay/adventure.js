/* All objectives, costs, eligibility and result text come from the same
   server projection that owns the transaction. No local quest progress. */
(function(root){
'use strict';
const book=typeof module==='object'&&module.exports?require('./journal.js'):root.RemakeJournal;
const phase=['可接取','进行中','已完成'];
function handInStatus(task){
 if(task.state!==1)return '';
 if(!task.near)return '交付需靠近任务人物';
 return task.allowed?'可交付':'暂不可交付';
}
function advice(w){
 const g=w.game;
 if(!g.grants?.gold)return '从「物品」领取 1000 GP、装备和药水。';
 if(!g.grants.equipment||!g.grants.supplies)return '打开物品面板，领取装备和药水。';
 if(!g.weapon||!g.armor)return '在背包点选武器和铠甲，分别穿戴。';
 if(!g.grants.pet)return '可在「宠物」领初宠。出城前先在任务簿找德比。';
 if(!w.pets?.length)return '选中一只活宠，点出战。单宠攻击由它独自承伤。';
 if(w.player.level===1)return '前往 003 练级。单击怪物会走近攻击，自动拾取只取自己的掉落。';
 if(g.skills.points&&!Object.keys(g.skills.levels).length)return '打开技能页学习火球术，用快捷栏施法。';
 if(!g.pets.mix_skill)return '在 003 收集初宠核心。复活后查看图鉴里已解锁的配方。';
 return '接取、交付和旅行均需在服务点附近。选择任务可查看路线。';
}
function skillShortcut(e,hasBar=false){
 // A customized bar owns every number, including empty slots and ignored keys.
 if(hasBar||e.shiftKey||e.defaultPrevented||e.isComposing||e.keyCode===229||e.repeat||e.altKey||e.ctrlKey||e.metaKey||
    !/^[1-9]$/.test(e.key)||e.target.closest?.('select,input,textarea,[contenteditable]'))return -1;
 return Number(e.key)-1;
}
function canCast(skills,row){
 return !!row?.level&&!skills.casting&&!row.remaining&&!row.remaining_ms;
}
function castFields(row,enemy,pet){
 const f={key:row.key};
 if(row.enemy){if(!enemy)return;f.target=enemy.id}
 if(row.pet){if(!pet||pet.place!=='team'||!((pet.effective_hp??pet.hp)>0))return;f.other=pet.id}
 return f;
}
function innateOrder(game,pet){
 const {w,net}=game,skill=pet?.innate,skills=w?.game.skills;
 if(!skill?.level||!skills||!net.connected||net.busy||net.gameOp?.id||!net.state?.ready||
    net.state.world!==w||skills.casting||skills.innate_ms?.[pet.id]||(pet.effective_mp??pet.mp)<skill.mp||
    !w.game.pets?.list.includes(pet)||!w.pets?.some(x=>x.slot===pet.slot&&x.id===pet.id&&x.hp>0))return;
 return castFields({key:'innate',pet:true,enemy:skill.enemy},game.enemy(),pet);
}
function innateText(skill){
 return skill.name+' Lv.'+skill.level+' · '+skill.mp+' MP · '+(skill.enemy?skill.range+' 格':'自身')+
  ' · 冷却 '+skill.cooldown_ms/1000+' 秒'+(skill.duration_ms?' · 持续 '+skill.duration_ms/1000+' 秒':'')+'\n'+skill.description;
}
function skillDetails(row){
 const max=row.level>=row.max_level;
 const action=row.level?'升级':'学习';
 const requirement=max?'已满级':action+'需角色 Lv.'+row.required_level;
 const reach=row.range?row.range+' 格':'自身';
 return {
  max,
  detail:row.description+'\n'+requirement+'\n'+row.mp+' MP · '+reach+' · 冷却 '+row.cooldown+' 秒',
  button:max?'已满级':action+' · '+row.cost+' GP'
 };
}
function markers(rows,zone){
 const names=new Map(),slots=new Map();
 for(const q of rows){
  if(q.map!==zone)continue;
  const key=q.npc+'@'+q.cell;
  if(!names.has(key)||names.get(key).state===2)names.set(key,q);
 }
 return [...names.values()].map(q=>{
  const cell=String(q.cell),slot=slots.get(cell)||0;
  slots.set(cell,slot+1);
  return {q,offset:72+30*slot};
 });
}
// Index once on entry. The server owns station connectivity and prices.
// A guide click can request one walk or select one ride. Only the separate
// travel button can spend GP, and even a free ride needs that click.
function routeIndex(w){
 const groups=new Map((w.maps||[]).map(z=>[z.map,z.walk])),rides=new Map();
 const direct=new Set((w.travel?.destinations||[]).map(z=>z.map));
 for(const [hop,stations] of Object.entries(w.transfers||{})){
  if(direct.has(hop)&&Array.isArray(stations))for(const station of stations)rides.set(station,hop);
 }
 return {groups,rides};
}
function routeStep(w,index,dest){
 const src=index.groups.get(w.map),end=index.groups.get(dest);
 const blocked={type:'blocked',label:'暂不可达',note:'没有可用路线，请检查当前地图和旅行站。'};
 if(!src||!end)return blocked;
 if(w.map===dest)return {type:'here',label:'已抵达',note:'已在 '+dest+'，可步行靠近任务人物。'};
 if(src===end)return {type:'walk',to:dest,label:'步行至 '+dest,note:'同一区域，可直接步行。'};
 if(w.map!==src)return {type:'walk',to:src,label:'步行至 '+src,note:'先步行至 '+src+' 旅行站所在地图，再选择换乘。'};
 const hop=index.rides.get(end),station=w.travel;
 if(!hop||!station)return blocked;
 const ride=hop===end?'直达 '+end:'经 '+hop+' 转往 '+end;
 const onward=dest===end?'':'，再步行至 '+dest;
 return {type:'ride',to:hop,label:station.near?'选择 '+hop:'靠近站点',
  note:ride+onward+'。本程 '+station.cost+' GP，靠近后核对目的地并点击出发。'};
}
class Adventure{
 constructor(game,ui){
  this.game=game;this.ui=ui;
  const {el,make,button,line}=ui;
  const jump=id=>{
   const node=el(id);
   game.panel.scrollTop=Math.max(0,node.offsetTop-50);
   if(game.panel.clientHeight===game.panel.scrollHeight)node.scrollIntoView({block:'start'});
  };
  const tabs=make('nav','journey-nav');
  for(const [id,name] of [['battle-hud','战斗'],['game-gold','物品'],['pet-panel','宠物'],['skill-panel','技能'],['quest-panel','任务']]){
   tabs.append(button('jump-'+id,name,()=>jump(id)));
  }
  game.panel.prepend(tabs);
  const select=(id,name)=>{
   const n=make('select',id);n.setAttribute('aria-label',name);
   n.onchange=()=>this.paint();return n;
  };
  this.quest=select('quest-list','任务簿');
  this.skill=select('skill-list','选择技能');
  this.destination=select('guide-map','全图路线目的地');
  this.to=select('travel-list','选择旅行目的地');
  this.quick=make('div','skill-quick');
  this.castStatus=make('small','skill-status');
  el('target-health').after(this.quick,this.castStatus);
  this.guide=make('small','guide-tip');
  game.panel.insertBefore(this.guide,el('battle-hud'));
  const skills=make('section','skill-panel');
  const spells=make('div','innate-skills');
  this.innates=Array.from({length:3},(_,slot)=>{
   const find=()=>game.w?.game.pets?.list?.find(p=>p.place==='team'&&p.slot===slot);
   const b=button('innate-'+(slot+1),'',event=>{
    const pet=find();
    if(event.detail&&pressed!==JSON.stringify(innateOrder(game,pet)))return;
    if(this.castInnate(pet))this.petMode(true);
   });
   let pressed;
   b.onpointerdown=()=>{pressed=JSON.stringify(innateOrder(game,find()))};
   const art=make('span'),label=make('span');
   const detail=make('small');
   art.className='skill-icon';b.append(make('span','','宠物 '+(slot+1)),art,label,detail);spells.append(b);
   return {b,art,label,detail,find};
  });
  this.mode=button('skill-mode','只看宠技',()=>this.petMode(this.mode.getAttribute('aria-pressed')!=='true'));
  this.mode.setAttribute('aria-pressed','false');
  skills.append(spells,this.mode,make('small','','点击宠技直接施放。Shift 单击怪物选目标。'));
  skills.append(make('strong','skill-points'),line(this.skill),make('div','skill-detail'),
    line(button('skill-learn','',()=>game.net.game('learn',{key:this.skill.value})),
     button('skill-cast','施法',()=>this.cast(this.row()))),
    make('small','','Shift 单击怪物只选目标。F1–F10 使用对应快捷格，移动可中断读条。'));
  this.assist=new root.RemakeAssist(game,ui,skills);
  const journal=make('section','quest-panel');
  const submit=button('quest-submit','',()=>this.submit());
  submit.setAttribute('aria-describedby','quest-eligibility quest-reason');
  this.journal=new book.Journal(this,journal,submit);
  journal.append(make('strong','','全图路线'),line(this.destination,button('guide-go','',()=>this.guideTo(this.destination.value))),
   make('small','guide-route'),
   make('strong','','旅行站'),make('small','travel-tip'),line(this.to),
   line(button('travel-go','靠近站点',()=>this.approach({...game.w.travel,map:game.w.map})),
    button('travel-submit','',()=>this.depart()),
    button('travel-cancel','取消行程',()=>this.cancelTravel())));
  const axis=key=>{
   const input=make('input','path-'+key);
   Object.assign(input,{type:'number',min:0,max:255,placeholder:key.toUpperCase()});
   input.setAttribute('aria-label','本图坐标 '+key);return input;
  };
  const x=axis('x'),y=axis('y');
  journal.append(make('strong','quest-path-label','本图寻路'),line(x,y,button('path-go','步行前往',()=>{
   if(![x,y].every(v=>Number.isInteger(v.valueAsNumber)&&v.validity.valid))return game.world.error('请输入 0–255 的整数坐标');
   this.approach({map:game.w.map,cell:[x.valueAsNumber,y.valueAsNumber]});
  })));
  this.status=make('div','journey-status');
  this.status.setAttribute('role','status');
  game.panel.append(skills,journal,this.status);
  this.visit=id=>{this.quest.value=String(id);this.paint();jump('quest-panel')};
  document.addEventListener('keydown',e=>{
   const index=skillShortcut(e,!!document.getElementById('hotbar'));
   if(index<0||!this.data||!this.game.net.connected||this.game.net.busy)return;
   const row=this.data.skills.rows[index];
   if(row)this.cast(row);
  });
 }
 remember(){this.saved={quest:this.quest.value,skill:this.skill.value,destination:this.destination.value}}
 clear(retain){
  this.journal?.clear(retain);
  this.petMode(false);
  this.assist.clear(true);
  if(!retain)this.saved=null;
  this.data=null;this.zone=null;
  for(const {b,art,label} of this.innates||[]){
   b.disabled=true;b.title=label.textContent='';art.hidden=true;
  }
  for(const n of [this.skill,this.quest,this.quick,this.to,this.destination])n.replaceChildren();
  for(const id of ['quest-route','guide-route','quest-title','quest-npc','quest-dialog','quest-objective','quest-reward','quest-eligibility','quest-reason','skill-status','skill-detail','skill-points','guide-tip','journey-status','travel-tip'])this.ui.el(id).textContent='';
 }
 task(){return this.data.quests.rows.find(q=>String(q.id)===this.quest.value)}
 row(){return this.data.skills.rows.find(r=>r.key===this.skill.value)}
 approach(q){
  if(q?.map===this.game.w.map)this.game.approach(q);
 }
 guideTo(dest,task){
  if(!dest||!this.index)return;
  const w=this.game.w,step=routeStep(w,this.index,dest);
  this.destination.value=dest;
  if(step.type==='here'&&task&&!task.near)this.game.approach(task);
  if(step.type==='walk')this.game.world.move('navigate',{destination:step.to});
  if(step.type==='ride'){
   this.to.value=step.to;
   if(!w.travel.near)this.game.approach(w.travel);
   else this.ui.el('travel-submit').scrollIntoView({block:'nearest'});
  }
  this.paint();
  return step;
 }
 // A ride draft is local. Never abandon a submitted receipt or interrupt
 // a separate walking route when the player clears the proposed ride.
 cancelTravel(){
  if(this.game.net.gameOp?.id)return;
  this.to.value='';
  this.paint();
 }
 depart(){
  if(this.game.net.gameOp?.id)return;
  const station=this.game.w.travel,target=this.to.value;
  if(!this.game.npcs.authorized('travel','travel')||!station?.near||!station.destinations?.some(d=>d.map===target))return;
  this.game.net.game('travel',{target,price:String(station.cost)});
 }
 submit(){
  const q=this.task();
  if(q&&q.origin!=='story'&&this.game.npcs.authorized('quest:'+q.id,'quest')&&q.near&&(q.state!==2||q.repeat))this.game.net.game(q.state===1?'quest_finish':'quest_start',{target:String(q.id)});
 }
 cast(row){
  const net=this.game.net,skills=this.data?.skills;
  if(!skills||!skills.rows.includes(row)||!canCast(skills,row)||net.gameOp?.id||net.busy||!net.connected)return;
  this.game.field?.cancel();
  this.assist.manual();
  const fields=castFields(row,this.game.enemy(),this.game.pets.selected());
  if(fields)this.game.net.game('cast',fields);
  else this.game.net.gameNote(row.pet?'请先在宠物面板选择一只存活的出战宠物和目标怪物。':'请选择怪物。');
 }
 castInnate(pet){
  const fields=innateOrder(this.game,pet);
  if(!fields)return;
  this.game.field.cancel();this.assist.manual();
  this.game.net.game('cast',fields);
  return true;
 }
 petMode(compact){
  if(!this.mode)return;
  this.mode.setAttribute('aria-pressed',String(compact));
  this.mode.textContent=compact?'展开人物技能与自动设置':'只看宠技';
  const panel=this.mode.closest('[data-window]');
  if(!panel)return;
  panel.dataset.petOnly=String(compact);
  panel.querySelector('.window-body').scrollTop=0;
 }
 sync(w){
  const g=w.game;
  if(!g.skills||!g.quests)return;
  const {button,set}=this.ui;
  book.syncOptions(this.quest,g.quests.rows);
  if(!this.data){
   for(const [i,s] of g.skills.rows.entries()){
    this.skill.add(new Option(s.name,s.key));
    const key=button('quick-'+s.key,'',()=>{
     if(this.quick.children[i]===key)this.cast(this.data.skills.rows[i]);
    });
    this.quick.append(key);
   }
  }
  if(this.zone!==w.map){
   this.zone=w.map;
   this.to.replaceChildren(new Option('请选择目的地',''),...(w.travel?.destinations||[]).map(r=>new Option(r.map+' '+r.label,r.map)));
   this.index=routeIndex(w);
   this.destination.replaceChildren(...w.maps.map(z=>new Option(z.map+' '+z.label,z.map)));
   this.destination.value=w.map;
  }
  if(this.saved){
   if(g.quests.rows.some(q=>String(q.id)===this.saved.quest))this.quest.value=this.saved.quest;
   this.skill.value=this.saved.skill;
   if(this.index.groups.has(this.saved.destination))this.destination.value=this.saved.destination;
   this.saved=null;
  }
  this.data=g;
  this.assist.sync();
  for(const [i,q] of g.quests.rows.entries()){
   const option=this.quest.options[i];
   Object.assign(option.dataset,{map:q.map,state:q.state,near:q.near,cell:q.cell,allowed:q.allowed,origin:q.origin||'local'});
   set(option,(q.state===0&&!q.allowed?'未接取':phase[q.state])+' · '+({main:'主线',side:'支线',bounty:'悬赏',challenge:'挑战'}[q.category]||'任务')+' '+q.id+' '+q.title);
  }
  set(this.guide,this.guidance?.(w)??advice(w));
 }
 paint(){
  if(!this.data)return;
  const op=this.game.net.gameOp,busy=!!op?.id;
  this.paintSkills(this.data.skills,busy);
  this.paintQuest(this.data.quests,busy);
  this.paintTravel(this.game.w.travel,busy);
  this.ui.set(this.status,op?.note||this.data.message||'');
 }
 paintSkills(s,busy){
  const {el,set,put}=this.ui;
  for(const {b,art,label,detail,find} of this.innates||[]){
   const pet=find(),r=pet?.innate,ms=s.innate_ms?.[pet?.id]||0;
   art.hidden=!r;
   if(r)art.style.backgroundPosition=-30*(r.id-1)+'px 0';
   const unit=this.game.w.pets?.find(v=>v.id===pet?.id);
   const mana=pet?.effective_mp??pet?.mp;
   const action=unit?.target?(unit.moving?'追击':'交战'):unit?.moving?'移动':'';
   set(detail,r&&pet.hp?(action?action+' · ':'')+mana+'/'+r.mp+' MP':'');
   b.disabled=busy||!innateOrder(this.game,pet);
   b.title=r?this.game.pets.name(pet.kind)+' · '+innateText(r)+'\n可用魔力 '+mana+'，本次消耗 '+r.mp:'无出战宠物';
   set(label,!r?'空位':!pet.hp?'待复活':ms?Math.ceil(ms/1000)+' 秒':(pet.effective_mp??pet.mp)<r.mp?'缺 MP':r.name+' '+r.level);
  }
  set(el('skill-points'),'技能 · 可分配 '+s.points+' 点');
  put(el('skill-panel'),'points',s.points);
  for(const [i,r] of s.rows.entries()){
   const option=this.skill.options[i],quick=this.quick.children[i];
   Object.assign(option.dataset,{level:r.level,mp:r.mp,remaining:r.remaining,cost:r.cost});
   set(option,r.name+' · '+(r.level?'Lv.'+r.level:'未学习'));
   set(quick,(i<9?(i+1)+' ':'')+(r.remaining?r.remaining+'s':r.name));
   quick.title=r.name+' · '+r.mp+' MP';
   quick.disabled=busy||!canCast(s,r);
  }
  const r=this.row(),{detail,button,max}=skillDetails(r);
  set(el('skill-detail'),detail);
  set(el('skill-learn'),button);
  el('skill-learn').disabled=busy||max;
  el('skill-cast').disabled=busy||!canCast(s,r);
  set(el('skill-cast'),r.remaining?'冷却 '+r.remaining+' 秒':'施法');
  const casting=s.casting==='innate'?'宠物天赋':s.rows.find(i=>i.key===s.casting)?.name;
  set(this.castStatus,[s.casting?'施法中 · '+casting:'',s.buff_seconds?'战意 '+s.buff_seconds+' 秒':''].filter(Boolean).join('　'));
  put(this.castStatus,'casting',s.casting||'');
 }
 paintQuest(q,busy){
  const {el,set}=this.ui;
  const t=this.task();
  if(!t)return;
  set(el('quest-title'),'任务簿 · '+q.rows.filter(t=>t.state===2).length+' / '+q.rows.length+(q.titles?.length?' · 称号 '+q.titles.join('、'):''));
  const story=t.origin==='story';
  const provider=!story&&this.game.npcs.provider?.('quest:'+t.id);
  const alias=provider&&provider.name!==t.npc;
  set(el('quest-npc'),t.npc+' · '+t.map+' ('+(provider?.cell||t.cell)+')'+(alias?' · 点击'+provider.name+'选择'+t.npc:''));
  set(el('quest-dialog'),t.dialog);set(el('quest-objective'),t.objective);
  set(el('quest-reward'),t.reward);set(el('quest-reason'),t.reason||'');
  const eligibility=el('quest-eligibility');
  set(eligibility,handInStatus(t));
  eligibility.hidden=t.state!==1;
  const target=this.journal.paint(t,q.rows);
  const step=routeStep(this.game.w,this.index,story&&target?target.map:t.map);
  set(el('quest-route'),step.type==='here'?'':step.note);
  set(el('quest-go'),step.type==='here'?'靠近':step.label);
  el('quest-go').disabled=step.type==='blocked'||(story?step.type==='here'&&!target?.station:t.near);
  if(story){
   set(el('quest-submit'),'原位交谈办理');
   el('quest-submit').disabled=true;
   return;
  }
  set(el('quest-submit'),['接取任务','交付任务',t.repeat?'再次接取':'已完成'][t.state]);
  const contact=this.game.npcs.authorized('quest:'+t.id,'quest');
  if(t.near&&!contact)set(el('quest-submit'),'请先与'+(provider?.name||t.npc)+'交谈');
  el('quest-submit').disabled=busy||!contact||!t.near||t.state===2&&!t.repeat;
 }
 paintTravel(travel,busy){
  const {el,set}=this.ui;
  const step=routeStep(this.game.w,this.index,this.destination.value);
  set(el('guide-route'),step.note);
  set(el('guide-go'),step.label);
  el('guide-go').disabled=step.type==='blocked'||step.type==='here';
  set(el('travel-tip'),travel?'站点 ('+travel.cell+') · 由 057 出发收费，返程免费。':'本区旅行站位于 '+this.index.groups.get(this.game.w.map)+'。');
  el('travel-go').disabled=!travel||travel.near;
  const contact=this.game.npcs.authorized('travel','travel');
  if(travel?.near&&!contact)set(el('travel-tip'),'请先与'+(this.game.w.map==='057'?'修灯人阿澜':'旅行站')+'交谈，再选择旅行。');
  el('travel-submit').disabled=busy||!contact||!travel?.near||!this.to.value;
  el('travel-cancel').hidden=!travel;
  el('travel-cancel').disabled=busy||!this.to.value;
  set(el('travel-submit'),this.to.value?'出发 '+this.to.value+' · '+(travel?.cost||0)+' GP':'出发');
  this.to.hidden=!travel;
 }
 queue(ctx,camera,project,label,hits){
  if(!this.data)return;
  const s=this.data.skills;
  if(!s.casting&&!s.buff_seconds)return;
  const pos=project(this.game.w.player.cell);
  ctx.save();ctx.translate(pos.x-camera.x,pos.y-camera.y);ctx.scale(1,.5);
  ctx.lineWidth=3;ctx.strokeStyle=s.casting?'#9df4ff':'#ffe297';
  ctx.beginPath();ctx.arc(0,0,25+5*Math.sin(performance.now()/95),0,2*Math.PI);ctx.stroke();ctx.restore();
 }
}
Adventure.innateText=innateText;
Adventure.innateOrder=innateOrder;
if(typeof module==='object'&&module.exports)module.exports={handInStatus,skillShortcut,castFields,advice,skillDetails,Adventure,markers,routeIndex,routeStep};
root.RemakeAdventure=Adventure;
})(globalThis);
