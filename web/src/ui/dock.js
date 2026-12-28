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
function portrait(node,index){
 const value=Number.isInteger(index)?(-40*(index%32))+'px '+(-40*Math.floor(index/32))+'px':'';
 if(node.style.getPropertyValue('--face')!==value)node.style.setProperty('--face',value);
}
function bagIcons(shortcuts){
 const list=el('game-bag');
 new MutationObserver(()=>{
  for(const item of list.children){
   const button=item.querySelector('button');
   if(!button||button.firstElementChild||!item.dataset.kind)continue;
   const art=document.createElement('span');
   art.className='item-icon';art.dataset.kind=item.dataset.kind;
   button.title=button.textContent;
   button.setAttribute('aria-label',button.title);
   const slot=Number(item.dataset.slot);
   item.style.gridArea=(1+Math.floor(slot/5))+' / '+(slot%5+1);
   button.append(art);
   shortcuts.source(button,'use/'+item.dataset.kind);
  }
 }).observe(list,{childList:true});
}
function inventory(body){
 const gear=make('button','bag-gear');
 gear.type='button';gear.onclick=()=>el('open-equipment').click();
 gear.setAttribute('aria-label','查看装备栏');
 const hero=make('img','bag-character');
 hero.alt='';hero.draggable=false;gear.append(hero);
 // Web equipment remains one item per slot, even where the art has two.
 const slots={helmet:[31,49],necklace:[64,49],bracelet:[31,82],weapon:[64,82],
  boots:[64,115],gloves:[197,49],armor:[197,82],ring:[230,82]};
 for(const [key,[x,y]] of Object.entries(slots)){
  const icon=make('span','gear-icon-'+key);
  icon.className='item-icon';icon.style.left=x+'px';icon.style.top=y+'px';gear.append(icon);
 }
 body.prepend(gear);
 let version,actor;
 return w=>{
  if(!w){version=null;hero.removeAttribute('src');gear.title='';return}
  if(version===w.game.version&&actor===w.player.id)return;
  version=w.game.version;actor=w.player.id;
  const image='character-creation/type'+w.player.type+'-head'+w.player.head+'-rgb565.png';
  if(hero.getAttribute('src')!==image)hero.src=image;
  const e=w.game.economy;
  const labels=[];
  for(const key of Object.keys(slots)){
   const icon=el('gear-icon-'+key),item=e?.gear?.[key];
   icon.hidden=!item;
   if(item){
    icon.dataset.kind=item.kind;
    labels.push(e.items[item.kind].name);
   }else delete icon.dataset.kind;
  }
  gear.title=['点击查看装备栏',...labels].join('\n');
 };
}
function toolStrip(node,id,title){
 const toggle=control(node,id,title,()=>{
  const pinned=node.classList.toggle('pinned');
  toggle.setAttribute('aria-pressed',String(pinned));
  toggle.title=pinned?'取消固定'+title:'固定'+title;
 });
 toggle.className='tools-pin';
 toggle.title='固定'+title;
 toggle.setAttribute('aria-pressed','false');
 node.prepend(toggle);
}
function chatStrip(panel){
 const strip=make('aside','chat-strip'),feed=make('div','chat-strip-feed');
 strip.dataset.overlay='';
 feed.setAttribute('aria-label','最新消息');feed.tabIndex=0;
 const source=el('chat-messages');
 const update=()=>{
  // Read only the filtered DOM. Never cache messages across account changes.
  const lines=[...source.children].slice(-20).map(li=>{
   const line=document.createElement('div');
   line.dataset.channel=li.dataset.channel;
   line.textContent=li.querySelector('small').textContent+'　'+li.querySelector('p').textContent;
   return line;
  });
  feed.replaceChildren(...lines);
  feed.scrollTop=feed.scrollHeight;
 };
 new MutationObserver(update).observe(source,{childList:true});
 strip.append(feed,el('status'),el('battle-status'));
 for(const [id,label] of [['guild','公会'],['team','队伍'],['private','私聊'],['all','全部']]){
  const filter=control(strip,'chat-read-'+id,label,()=>{
   strip.dataset.view=id;
   for(const b of strip.querySelectorAll('.chat-read'))b.setAttribute('aria-pressed',String(b===filter));
   feed.scrollTop=feed.scrollHeight;
  });
  filter.className='chat-read';
  filter.title='仅筛选显示 · '+label;
  filter.setAttribute('aria-pressed',String(id==='all'));
 }
 control(strip,'chat-scroll-up','向上滚动',()=>feed.scrollBy(0,-48));
 control(strip,'chat-scroll-down','向下滚动',()=>feed.scrollBy(0,48));
 const fold=control(strip,'chat-fold','收起消息',()=>{
  const folded=strip.classList.toggle('folded');
  fold.title=fold.textContent=folded?'展开消息':'收起消息';
  fold.setAttribute('aria-expanded',String(!folded));
 });
 fold.title=fold.textContent;fold.setAttribute('aria-expanded','true');
 control(strip,'chat-compose','点击输入消息',()=>{
  if(el('chat-panel').hidden)el('social-toggle').click();
  el('social-chat').click();
  queueMicrotask(()=>el('chat-text').focus());
 });
 panel.append(strip);
 return ()=>{
  feed.replaceChildren();el('chat-read-all').click();
 };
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
  bag.body.prepend(el('game-bag'),el('economy-header'),el('game-gold').parentNode,el('shop-open').parentNode,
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
  game.pets.dex.launch=from=>desk.open(collection,from);
  launch(collection,'查看图鉴（J）',pets.body);
  el('open-collection').setAttribute('aria-keyshortcuts','J');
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
  game.field.mount(battle.body);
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
    if(id==='shop'&&!bag.xy)desk.place(bag);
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
  this.system=add('system','声音与显示',[],true);
  launch(this.system,'系统');
  nav.append(el('window-reset'));
  this.social();
  this.shortcuts=new root.RemakeShortcuts(desk);
  for(const [slot,{b}] of game.adventure.innates.entries())this.shortcuts.source(b,'innate/'+slot);
  this.guide=new root.RemakeGuide(desk);
  this.choices=new Map();
  this.routes(map);
  this.layout(nav,panel,commands);
  game.npcs?.mount(desk);
 }
 layout(nav,panel,commands){
  const {world}=this.desk;
  const overview=make('div','overview');
  overview.dataset.overlay='';
  panel.append(overview);
  const radar=control(panel,'overview-fold','收起小地图',()=>world.minimap.toggleOverview());
  radar.title='切换小地图（N）';radar.setAttribute('aria-controls','overview');
  radar.setAttribute('aria-expanded','true');radar.setAttribute('aria-keyshortcuts','N');
  world.minimap.mountOverview(overview,radar);
  const hero=world.game.card.card;
  hero.setAttribute('role','button');hero.tabIndex=0;
  hero.onclick=()=>el('open-role').click();
  hero.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();hero.click()}};
  const team=el('battle-hud');
  // Preserve the familiar left click for details and Shift for pet groups.
  [world.game.card,...world.game.pets.cards].forEach(({card},slot)=>{
   card.oncontextmenu=e=>{e.preventDefault();world.game.field.select(slot)};
  });
  const fold=control(team,'team-fold','收起队伍',()=>{
   const folded=team.classList.toggle('folded');
   fold.title=fold.textContent=folded?'展开队伍':'收起队伍';
   fold.setAttribute('aria-expanded',String(!folded));
  });
  fold.title=fold.textContent;fold.setAttribute('aria-expanded','true');
  commands.prepend(el('jump-battle-hud'));
  commands.append(el('open-guide'),el('window-reset'));
  toolStrip(el('travel'),'pin-travel','导航');
  toolStrip(commands,'pin-actions','操作');
  control(nav,'locate-shop','商店',()=>world.game.npcs.locate('shop')).title='寻找商人';
  control(nav,'open-community','社区',()=>{
   if(el('chat-panel').hidden)el('social-toggle').click();
   el('social-friends').click();
  });
  for(const [id,key] of [['locate-shop'],['open-role','Y'],['jump-pet-panel','T'],['jump-game-gold','U'],
    ['jump-skill-panel','I'],['open-community','O'],['jump-quest-panel','Q'],['open-map','M'],['open-system']]){
   const button=el(id);
   if(key&&!button.title){
    button.setAttribute('aria-keyshortcuts',key);button.title=button.textContent+'（'+key+'）';
   }
   nav.append(button);
  }
  this.clearChat=chatStrip(panel);
  bagIcons(this.shortcuts);
  this.inventory=inventory(this.desk.all.get('bag').body);
  for(const id of ['role','bag','pets','skills','quest','system']){
   this.desk.all.get(id).shell.classList.add('native-panel');
  }
  this.roleValues={};
  const body=this.desk.all.get('role').body;
  for(const key of ['face','name','level','xp','hp','mp','str','dex','aim','luck','points']){
   const field=this.roleValues[key]=make('span','role-'+key);
   body.append(field);
  }
  const profile=make('div','pet-profile');
  this.petValues={};
  for(const key of ['face','name','level','xp','hp','mp','kind']){
   const field=this.petValues[key]=make('span','profile-'+key);
   profile.append(field);
  }
  this.desk.all.get('pets').body.prepend(profile);
  // Portrait clicks and slot changes can also select without a DOM change event.
  new MutationObserver(()=>this.petProfile()).observe(el('pet-vitals'),{childList:true});
  el('pet-list').addEventListener('change',()=>this.petProfile());
  const map=make('img','world-atlas');
  map.src='ui/et009.png';map.alt='原版世界地图，仅供参照。请以当前出口和路线为准。';
  map.title=map.alt;
  this.desk.all.get('map').body.prepend(map);
 }
 petProfile(){
  const pets=this.desk.world.game.pets,p=this.desk.session&&pets.selected();
  portrait(this.petValues.face,p?p.kind+4:null);
  const values=p?{name:pets.name(p.kind),level:p.level,kind:'#'+p.kind,
   xp:p.next_xp?p.xp+' / '+p.next_xp:p.xp,hp:p.hp+' / '+p.max_hp,mp:p.mp+' / '+p.max_mp}:{name:'未选择宠物'};
  for(const [key,field] of Object.entries(this.petValues)){
   const value=String(values[key]??'');
   if(field.textContent!==value)field.title=field.textContent=value;
  }
 }
 actors(w){
  const {player:p,game:g}=w;
  this.inventory(w);this.petProfile();
  portrait(this.desk.world.game.card.card,p.type);
  for(const [slot,{card}] of this.desk.world.game.pets.cards.entries()){
   const pet=g.pets?.list?.find(r=>r.place==='team'&&r.slot===slot);
   portrait(card,pet?pet.kind+4:null);
  }
  portrait(this.roleValues.face,p.type);
  const values={name:p.name,level:p.level,xp:g.next_xp?p.experience+' / '+g.next_xp:p.experience,
   hp:p.stats.hp+' / '+g.max_hp,mp:p.stats.mp+' / '+g.max_mp,points:g.points};
  for(const key of ['str','dex','aim','luck']){
   values[key]=p.stats[key];
   const plus=el('stat-'+key);
   plus.title=plus.textContent;
  }
  for(const [key,value] of Object.entries(values)){
   const field=this.roleValues[key];
   if(field.textContent!==String(value))field.title=field.textContent=String(value);
  }
  for(const [i,b] of Array.from(el('skill-quick').children).entries()){
   if(!b.firstElementChild){
    const art=document.createElement('span');
    const key=g.skills.rows[i]?.key;
    if(root.RemakeShortcuts.icon(art,key))b.prepend(art);
    if(key)this.shortcuts.source(b,'skill/'+key);
   }
  }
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
  if(!session){
   this.actor=this.entry=null;this.choices.clear();this.clearChat();this.inventory(null);this.petProfile();
   for(const field of Object.values(this.roleValues))field.title=field.textContent='';
   return;
  }
  const w=world.game.w;
  this.actors(w);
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
