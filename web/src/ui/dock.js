/* Let the old panels keep ownership of all business state and accessible
   controls. This module arranges their existing nodes around the world. */
(function(root){
'use strict';
const el=id=>document.getElementById(id);
const make=(tag,id)=>Object.assign(document.createElement(tag),{id});
function control(parent,id,label,onclick){
 const n=make('button',id);
 n.type='button';n.textContent=label;n.onclick=onclick;
 parent.append(n);return n;
}
function mirror(desk,row,content,trigger){
 new MutationObserver(()=>{
  if(!desk.session||row.shell.hidden===content.hidden)return;
  if(content.hidden)desk.close(row);
  else desk.open(row,trigger);
 }).observe(content,{attributes:true,attributeFilter:['hidden']});
}
class Dock{
 constructor(desk){
  this.desk=desk;
  const {world}=desk,{game}=world,{economy}=game;
  const nav=el('journey-nav'),panel=game.panel;
  const add=(id,title,nodes,right=false,change=()=>{})=>desk.add(id,title,nodes,right,change);
  const bind=(row,id)=>desk.bind(row,id);
  const launch=(row,title,parent=nav)=>{
   const id='open-'+row.id;
   control(parent,id,title);
   bind(row,id);
  };
  const main=panel.closest('main');
  main.classList.add('classic');
  const role=add('role','角色属性',[el('game-points'),el('game-stats')]);
  launch(role,'角色');
  const bag=desk.all.get('bag'),pets=desk.all.get('pets');
  bag.body.prepend(el('game-gold').parentNode,el('economy-header'),el('shop-open').parentNode,
   el('grant-equipment').parentNode);
  // Keep the selected item's actions beside its name even with a full starter bag.
  el('item-sort').before(el('item-equip'),el('item-use'));
  // Keep feedback outside the scrolling list. Even a long transaction note
  // may shrink the viewport, but it must never sit on top of a button.
  bag.shell.append(el('economy-status'));
  pets.shell.append(el('pet-status'));
  el('economy-toggle').textContent='收起物品';
  const gear=add('equipment','装备',[el('gear-list'),el('gear-effective')],true);
  launch(gear,'装备栏',el('economy-header'));
  const skills=add('skills','技能',[el('skill-panel'),el('skill-quick')]);
  bind(skills,'jump-skill-panel');
  const book=el('compendium');
  const collection=add('collection','宠物与合成图鉴',[book],false,show=>{book.open=show});
  launch(collection,'查看图鉴',pets.body);
  pets.body.prepend(el('open-collection'));
  const quest=add('quest','任务与坐标',[el('quest-panel'),el('journey-status')]);
  bind(quest,'jump-quest-panel');
  // Preserve every route action; a guide changes a destination, never pays.
  const travel=el('guide-map').parentNode.previousElementSibling,limit=el('path-x').parentNode.previousElementSibling;
  const mapContent=[];
  for(let node=travel;node&&node!==limit;node=node.nextElementSibling)mapContent.push(node);
  const map=add('map','世界地图与路线',mapContent,true,show=>{if(show)this.markRoute()});
  launch(map,'地图');
  const locate=control(quest.body,'quest-locate','地图定位',()=>{
   const task=game.adventure.task();
   if(!task)return;
   el('guide-map').value=task.map;
   game.adventure.paint();
   desk.open(map,locate);
  });
  quest.body.prepend(locate);
  control(map.body,'map-mini','小地图',()=>{if(el('minimap-panel').hidden)el('minimap-toggle').click()});
  control(map.body,'map-stop','停止寻路',()=>el('walk-stop').click());
  el('quest-go').addEventListener('click',()=>{
   if(el('travel-list').value)desk.open(map,el('quest-go'));
  });
  const visit=game.adventure.visit;
  game.adventure.visit=id=>{visit(id);desk.open(quest,el('jump-quest-panel'))};
  const battle=add('battle','目标与拾取',[
   el('monster-list').parentNode,el('battle-approach').parentNode,
   el('drop-list').parentNode,el('drop-approach').parentNode,el('combat-log')
  ],true,show=>{
   // The same live hint follows the battle controls instead of sitting
   // behind their title bar. Keep it separate from the scrolling log.
   const hint=el('guide-tip');
   if(show)battle.bar.after(hint);
   else panel.append(hint);
  });
  bind(battle,'jump-battle-hud');
  el('pet-open').textContent='宠物指令';
  el('pet-open').title='打开宠物窗，选择成员后单独攻击、移动或归队';
  const notice=make('aside','combat-notice');
  notice.append(el('actor-health'),el('battle-status'),el('game-check').parentNode);
  const focus=make('div','target-strip');
  const vitals=make('div','hero-vitals');
  this.bars=['hp','mp'].map(key=>{
   const bar=make('span','vitals-'+key);vitals.append(bar);return [key,bar];
  });
  focus.append(vitals,el('target-health'),el('skill-status'));
  const commands=make('div','combat-actions');
  commands.append(el('battle-attack').parentNode);
  for(const n of [notice,focus,commands,el('battle-hud'),nav,el('guide-tip')]){
   n.dataset.overlay='';panel.append(n);
  }
  for(const id of ['shop','storage']){
   const content=el('economy-'+id);
   const row=add(id,id==='shop'?'商店与工坊':'仓库与银行',[content],true,show=>{
    if(show)return;
    if(economy.service===id){
     economy.service=null;
     economy.cancel();content.hidden=true;
    }
    for(const input of content.querySelectorAll('#shop-buy input,#shop-sell input'))input.value='';
    if(id==='shop')economy.workshop.panel.open=false;
   });
   mirror(desk,row,content,el(id+'-open'));
  }
  const original=bag.change;
  bag.change=show=>{
   if(!show)for(const id of ['shop','storage'])desk.close(desk.all.get(id));
   original(show);
  };
  this.system=add('system','声音与显示',[],true);
  launch(this.system,'系统');
  nav.append(el('window-reset'));
  this.social();
  this.shortcuts=new root.RemakeShortcuts(desk);
  this.guide=new root.RemakeGuide(desk);
  this.choices=new Map();
  this.routes(map);
 }
 routes(map){
  const game=this.desk.world.game,guide=el('guide-map'),walk=el('walk-destination');
  this.atlas=make('section','route-map');
  this.atlas.setAttribute('aria-label','本图出口示意，序号对应小地图');
  this.atlasTitle=make('strong','route-here');
  this.exits=make('div','route-exits');
  this.atlas.append(this.atlasTitle,this.exits);
  el('guide-route').after(this.atlas);
  control(this.desk.all.get('minimap').body,'mini-world','世界地图与路线',()=>this.desk.open(map,el('mini-world')));
  const change=()=>{
   if(!game.w)return;
   this.markRoute();
   // Only mirror an explicit choice available in the walk selector.
   // Cross-region routes and ticket purchases stay separate.
   if(!guide.value||![...walk.options].some(o=>o.value===guide.value))return;
   walk.value=guide.value;this.choices.set(game.w.map,walk.value);
  };
  walk.addEventListener('change',()=>{
   if(!game.w||!walk.value)return;
   this.choices.set(game.w.map,walk.value);
   guide.value=walk.value;game.adventure.paint();this.markRoute();
  });
  guide.addEventListener('change',change);
  el('quest-locate').addEventListener('click',change);
  el('quest-go').addEventListener('click',change);
 }
 markRoute(){
  const value=el('guide-map').value;
  for(const b of this.exits.children){
   const selected=String(b.dataset.map===value);
   if(b.getAttribute('aria-pressed')!==selected)b.setAttribute('aria-pressed',selected);
  }
 }
 drawExits(w){
  const labels=new Map((w.maps||[]).map(m=>[m.map,m.label]));
  this.atlasTitle.textContent='所在地图 · '+w.map+' '+(labels.get(w.map)||'');
  this.exits.replaceChildren();
  for(const [i,{exit,to}] of (w.exits||[]).entries()){
   const choose=control(this.exits,'route-gate-'+(i+1),'',()=>{
    const dest=el('guide-map');
    if(![...dest.options].some(o=>o.value===to))return;
    dest.value=to;dest.dispatchEvent(new Event('change'));
   });
   choose.dataset.map=to;
   const badge=document.createElement('b'),label=document.createElement('span');
   badge.textContent=String(i+1);label.textContent=to+' '+(labels.get(to)||'');
   choose.append(badge,label);
   choose.title='出口 '+(i+1)+' · 坐标 '+exit.join(', ')+' · 仅选择，不自动移动';
  }
  this.atlas.hidden=!this.exits.children.length;
  this.markRoute();
 }
 social(){
  const desk=this.desk;
  for(const [id,title,source,launcher,closer] of [
   ['minimap','小地图','minimap-panel','minimap-toggle','minimap-toggle'],
   ['chat','聊天与好友','chat-panel','social-toggle','social-close'],
   ['party','组队','party-panel','party-toggle','party-close'],
   ['trade','面对面交易','trade-panel','trade-toggle','trade-close'],
   ['guild','公会','guild-panel','guild-toggle','guild-close']
  ]){
   const content=el(source);
   const row=desk.add(id,title,[content],!['chat','minimap'].includes(id),show=>{
    if(!show&&!content.hidden)el(closer).click();
   });
   // Opening a panel focuses its outer window before its text fields.
   // Header controls and empty space must keep the same shortcut boundary.
   if(id!=='minimap'){
    row.shell.dataset.socialWindow='';
    row.shell.addEventListener('keydown',e=>e.stopPropagation());
   }
   if(id==='chat')row.body.classList.add('remake-social');
   if(['party','trade','guild'].includes(id)){
    const wrapper=el(launcher).parentNode;
    content.addEventListener('keydown',e=>wrapper.onkeydown?.(e));
   }
   mirror(desk,row,content,el(launcher));
  }
 }
 sync(){
  this.shortcuts.sync();this.guide.sync();
  const {session,world}=this.desk;
  if(!session){this.actor=this.entry=null;this.choices.clear();return}
  const w=world.game.w;
  if(this.actor!==w.player.id){
   this.actor=w.player.id;this.choices.clear();
  }
  // The world rebuilds its walk options only on entry. Never override a
  // manual selection on an ordinary snapshot, gear update or advice change.
  if(this.entry!==session){
   this.entry=session;
   const dest=el('walk-destination'),choice=this.choices.get(w.map)||(w.map==='057'?'003':null);
   if(choice&&[...dest.options].some(o=>o.value===choice))dest.value=choice;
   this.drawExits(w);
  }
  const target=el('target-health');
  const hidden=w.map==='057'&&!w.monsters?.some(m=>m.hp>0&&m.state!=='dead');
  if(target.hidden!==hidden)target.hidden=hidden;
  for(const [key,bar] of this.bars){
   const value=w.player.stats?.[key],max=w.game['max_'+key];
   if(!Number.isFinite(value)||!(max>0)){bar.textContent='';continue}
   const label=key.toUpperCase()+' '+value+' / '+max;
   if(bar.textContent===label)continue;
   bar.textContent=label;bar.style.setProperty('--ratio',Math.min(100,Math.max(0,100*value/max))+'%');
  }
 }
}
root.RemakeDock=Dock;
})(globalThis);
