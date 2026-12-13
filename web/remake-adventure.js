/* All objectives, costs, eligibility and result text come from the same
   server projection that owns the transaction. No local quest progress. */
(function(root){
'use strict';
const phase=['可接取','进行中','已完成'];
function advice(w){
 const g=w.game;
 if(!g.grants?.gold)return '从「物品」领取 1000 GP、装备和药水。';
 if(!g.grants.equipment||!g.grants.supplies)return '打开物品面板，领取装备和药水。';
 if(!g.weapon||!g.armor)return '在背包点选武器和铠甲，分别穿戴。';
 if(!g.grants.pet)return '可在「宠物」领初宠。出城前先在任务簿找德比。';
 if(!w.pets?.length)return '选中一只活宠，点出战。单宠攻击由它独自承伤。';
 if(w.player.level===1)return '前往 003 练级。点怪或选中后靠近，自动拾取只取自己的掉落。';
 if(g.skills.points&&!Object.keys(g.skills.levels).length)return '打开技能页学习火球术，数字键可施法。';
 if(!g.pets.mix_skill)return '003 出产黑球球和蹦蹦兔核心。复活后按此顺序合成奶嘴鹰。';
 return '接取、交付和旅行均需在服务点附近。选择任务可查看路线。';
}
function castFields(row,enemy,pet){
 const f={key:row.key};
 if(row.enemy){if(!enemy)return;f.target=enemy.id}
 if(row.pet){if(!pet||pet.place!=='team'||!pet.hp)return;f.other=pet.id}
 return f;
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
  this.quest=select('quest-list','七阶段任务');
  this.skill=select('skill-list','选择技能');
  this.to=select('travel-list','选择旅行目的地');
  this.quick=make('div','skill-quick');
  this.castStatus=make('small','skill-status');
  el('target-health').after(this.quick,this.castStatus);
  this.guide=make('small','guide-tip');
  game.panel.insertBefore(this.guide,el('battle-hud'));
  const skills=make('section','skill-panel');
  skills.append(make('strong','skill-points'),line(this.skill),make('div','skill-detail'),
    line(button('skill-learn','',()=>game.net.game('learn',{key:this.skill.value})),
     button('skill-cast','施法',()=>this.cast(this.row()))),
    make('small','','选择上方的怪物或出战宠物。数字键 1–9 使用对应快捷技能，移动可中断读条。'));
  const journal=make('section','quest-panel');
  journal.append(make('strong','quest-title'),line(this.quest),make('b','quest-npc'),
   make('div','quest-dialog'),make('div','quest-objective'),make('div','quest-reward'),make('small','quest-reason'),
   line(button('quest-go','前往',()=>this.approach(this.task())),
    button('quest-submit','',()=>this.submit())),
   make('strong','','旅行站'),make('small','travel-tip'),line(this.to),
   line(button('travel-go','靠近站点',()=>this.approach({...game.w.travel,map:game.w.map})),
    button('travel-submit','',()=>game.net.game('travel',{target:this.to.value,price:String(game.w.travel.cost)}))));
  const axis=key=>{
   const input=make('input','path-'+key);
   Object.assign(input,{type:'number',min:0,max:255,placeholder:key.toUpperCase()});
   input.setAttribute('aria-label','本图坐标 '+key);return input;
  };
  const x=axis('x'),y=axis('y');
  journal.append(make('strong','','本图寻路'),line(x,y,button('path-go','步行前往',()=>{
   if(![x,y].every(v=>Number.isInteger(v.valueAsNumber)&&v.validity.valid))return game.world.error('请输入 0–255 的整数坐标');
   this.approach({map:game.w.map,cell:[x.valueAsNumber,y.valueAsNumber]});
  })));
  this.status=make('div','journey-status');
  this.status.setAttribute('role','status');
  game.panel.append(skills,journal,this.status);
  this.visit=id=>{this.quest.value=String(id);this.paint();jump('quest-panel')};
  document.addEventListener('keydown',e=>{
   if(!this.data||e.repeat||e.altKey||e.ctrlKey||e.metaKey||!/^[1-9]$/.test(e.key)||
    e.target.closest?.('select,input,textarea,[contenteditable]')||!this.game.net.connected)return;
   this.cast(this.data.skills.rows[Number(e.key)-1]);
  });
 }
 remember(){this.saved={quest:this.quest.value,skill:this.skill.value}}
 clear(retain){
  if(!retain)this.saved=null;
  this.data=null;this.zone=null;
  for(const n of [this.skill,this.quest,this.quick,this.to])n.replaceChildren();
  for(const id of ['quest-title','quest-npc','quest-dialog','quest-objective','quest-reward','quest-reason','skill-status','skill-detail','skill-points','guide-tip','journey-status','travel-tip'])this.ui.el(id).textContent='';
 }
 task(){return this.data.quests.rows.find(q=>String(q.id)===this.quest.value)}
 row(){return this.data.skills.rows.find(r=>r.key===this.skill.value)}
 approach(q){
  if(!q)return;
  if(q.map!==this.game.w.map)this.game.world.move('navigate',{destination:q.map});
  else this.game.approach(q);
 }
 submit(){
  const q=this.task();
  if(q&&q.near&&q.state!==2)this.game.net.game(q.state?'quest_finish':'quest_start',{target:String(q.id)});
 }
 cast(row){
  if(!row||!row.level||this.game.net.gameOp?.id)return;
  const fields=castFields(row,this.game.enemy(),this.game.pets.selected());
  if(fields)this.game.net.game('cast',fields);
  else this.game.net.gameNote(row.pet?'请先在宠物面板选择一只存活的出战宠物和目标怪物。':'请选择怪物。');
 }
 sync(w){
  const g=w.game;
  if(!g.skills||!g.quests)return;
  const {button,set}=this.ui;
  if(!this.data){
   for(const q of g.quests.rows)this.quest.add(new Option(q.title,String(q.id)));
   for(const [i,s] of g.skills.rows.entries()){
    this.skill.add(new Option(s.name,s.key));
    this.quick.append(button('quick-'+s.key,'',()=>this.cast(this.data.skills.rows[i])));
   }
  }
  if(this.saved){
   this.quest.value=this.saved.quest;this.skill.value=this.saved.skill;
   this.saved=null;
  }
  this.data=g;
  if(this.zone!==w.map){
   this.zone=w.map;
   this.to.replaceChildren(...(w.travel?.destinations||[]).map(r=>new Option(r.map+' '+r.label,r.map)));
  }
  for(const [i,q] of g.quests.rows.entries()){
   const option=this.quest.options[i];
   Object.assign(option.dataset,{map:q.map,state:q.state,near:q.near,cell:q.cell,allowed:q.allowed});
   set(option,(q.state===0&&!q.allowed?'未接取':phase[q.state])+' · '+q.id+' '+q.title);
  }
  set(this.guide,advice(w));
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
  set(el('skill-points'),'技能 · 可分配 '+s.points+' 点');
  put(el('skill-panel'),'points',s.points);
  for(const [i,r] of s.rows.entries()){
   const option=this.skill.options[i],quick=this.quick.children[i];
   Object.assign(option.dataset,{level:r.level,mp:r.mp,remaining:r.remaining,cost:r.cost});
   set(option,r.name+' · '+(r.level?'Lv.'+r.level:'未学习'));
   set(quick,(i+1)+' '+(r.remaining?r.remaining+'s':r.name));
   quick.title=r.name+' · '+r.mp+' MP';
   quick.disabled=busy||!r.level||!!s.casting||r.remaining>0;
  }
  const r=this.row(),{detail,button,max}=skillDetails(r);
  set(el('skill-detail'),detail);
  set(el('skill-learn'),button);
  el('skill-learn').disabled=busy||max;
  el('skill-cast').disabled=busy||!r.level;
  set(this.castStatus,[s.casting?'施法中 · '+s.rows.find(i=>i.key===s.casting)?.name:'',s.buff_seconds?'战意 '+s.buff_seconds+' 秒':''].filter(Boolean).join('　'));
  put(this.castStatus,'casting',s.casting||'');
 }
 paintQuest(q,busy){
  const {el,set}=this.ui;
  const t=this.task();
  set(el('quest-title'),'任务簿 · '+q.rows.filter(t=>t.state===2).length+' / '+q.rows.length);
  set(el('quest-npc'),t.npc+' · '+t.map+' ('+t.cell+')');
  set(el('quest-dialog'),t.dialog);set(el('quest-objective'),t.objective);
  set(el('quest-reward'),t.reward);set(el('quest-reason'),t.reason||'');
  set(el('quest-go'),t.map===this.game.w.map?'靠近':'前往 '+t.map);
  el('quest-go').disabled=t.near;
  set(el('quest-submit'),['接取任务','交付任务','已完成'][t.state]);
  el('quest-submit').disabled=busy||!t.near||t.state===2;
 }
 paintTravel(travel,busy){
  const {el,set}=this.ui;
  set(el('travel-tip'),travel?'站点 ('+travel.cell+') · 由 057 出发收费，返程免费。':'返回本区旅行站，再从 057 转乘 072、091、111、130 或 244。');
  el('travel-go').disabled=!travel||travel.near;
  el('travel-submit').disabled=busy||!travel?.near||!this.to.value;
  set(el('travel-submit'),'出发 · '+(travel?.cost||0)+' GP');
  this.to.hidden=!travel;
 }
 queue(ctx,camera,project,label,hits){
  if(!this.data)return;
  for(const {q,offset} of markers(this.data.quests.rows,this.zone)){
   const pos=project(q.cell),x=pos.x-camera.x,y=pos.y-camera.y;
   root.WorldScene.diamond(ctx,camera,{x:q.cell[0],y:q.cell[1]},'#ffcd6688','#ffdc83');
   label(ctx,'◆ '+q.npc,x,y-offset,'#ffe4a0');
   hits.push({action:'quest',id:q.id,x:x-40,y:y-offset-20,w:80,h:26});
  }
  const s=this.data.skills;
  if(!s.casting&&!s.buff_seconds)return;
  const pos=project(this.game.w.player.cell);
  ctx.save();ctx.translate(pos.x-camera.x,pos.y-camera.y);ctx.scale(1,.5);
  ctx.lineWidth=3;ctx.strokeStyle=s.casting?'#9df4ff':'#ffe297';
  ctx.beginPath();ctx.arc(0,0,25+5*Math.sin(performance.now()/95),0,2*Math.PI);ctx.stroke();ctx.restore();
 }
}
if(typeof module==='object'&&module.exports)module.exports={castFields,advice,skillDetails,Adventure,markers};
root.RemakeAdventure=Adventure;
})(globalThis);
