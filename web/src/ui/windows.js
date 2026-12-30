/* The game owns controls, validation and commands. A window only moves existing
   nodes, manages focus and remembers CSS-pixel offsets for this character. */
(function(root){
'use strict';
function constrain([x,y],width,height,w,h){
 const axis=(n,size,limit)=>Math.min(Math.max(0,limit-size-6),Math.max(6,Math.round(n)));
 return [axis(x,width,w),axis(y,height,h)];
}
function position(value){
 return Array.isArray(value)&&value.length===2&&value.every(Number.isSafeInteger)?value:null;
}
function editing(e){
 return e.isComposing||e.keyCode===229||!!e.target.closest?.('input,select,textarea,[contenteditable]');
}
function shortcut(e){
 if(e.defaultPrevented||editing(e)||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||e.repeat)return;
 return {b:'bag',u:'bag',p:'pets',t:'pets',y:'role',i:'skills',j:'collection',q:'quest',m:'map',
  o:'chat',r:'guild',n:'radar'}[e.key.toLowerCase()];
}
function idleKey(e,world){
 // Let movement, selection and pet handlers finish their own Escape first.
 if(e.repeat||e.ctrlKey||e.altKey||e.shiftKey||e.metaKey||editing(e)||world.press||
    !world.menu.hidden||world.game.pets.walk||world.game.pets.pending)return;
 if(e.key==='Escape'&&world.state?.world?.motion?.moving===false)return 'open-system';
 if(e.key==='Enter'&&(e.target===world.canvas||e.target===world.canvas.ownerDocument.body))return 'chat-compose';
}
// Coordinates are CSS pixels. The right column leaves the ten slots clear.
// Paired detail panels keep their own side, including after Window Reset.
function origin(id,right,w,h,width,height,shopping=false,limit=height-55){
 const left=width-w-48;
 const anchors={
  npc:[2,169],storage:[2,121],shop:[left,75],bag:[shopping?2:left,5],role:[left,115],pets:[left,39],
  skills:[left,115],quest:[left,93],system:[left,115],chat:[4,height-h-111],
  map:[4,82],equipment:[4,100],collection:[4,90],minimap:[4,176]
 };
 const [x,y]=anchors[id]||[right?left:8,92];
 return [Math.max(0,Math.min(x,width-w-4)),Math.max(0,Math.min(y,limit-h))];
}
// On macOS Option changes e.key to a symbol; use the physical number row.
function petGroup(e){
 if(!e.altKey||e.metaKey||e.shiftKey||e.repeat||e.defaultPrevented||editing(e)||
    !/^Digit[123]$/.test(e.code))return;
 return [Number(e.code.slice(-1)),!!e.ctrlKey];
}
function replacement(game){
 const {net,w,economy}=game,g=w?.game;
 const next=g?.bag?.find(i=>i.id===economy.selection);
 if(!next)return;
 const e=g.economy,part=e?.items?.[next.kind]?.part,old=e?.gear?.[part];
 if(!old||!['ring','bracelet'].includes(part))return;
 const state=net.state,after=e.replacements?.[next.id];
 const id=JSON.stringify([net.generation,state?.epoch,state?.entry_generation,w.player.id,g.version,old.id,next.id]);
 const labels={str:'力量',dex:'敏捷',aim:'准确',luck:'幸运'};
 const valid=net.connected&&!net.busy&&state?.ready&&state.world===w&&!net.gameOp?.id&&
  Object.keys(labels).every(k=>Number.isInteger(e.effective?.[k])&&Number.isInteger(after?.[k]));
 const name=i=>(e.items[i.kind]?.name||'未知物品')+(i.upgrade?' +'+i.upgrade:'')+(i.bound?'（绑定）':'');
 const lines=[(part==='ring'?'戒指':'手镯')+'只有一个位置。',name(old)+' → '+name(next)+'（背包第 '+(next.slot+1)+' 格）'];
 if(valid){
  for(const [k,label] of Object.entries(labels))lines.push(label+'　'+e.effective[k]+' → '+after[k]);
  lines.push('替换后，原饰品回到该背包格。');
 }else lines.push('暂时无法预览，请核对佩戴条件和同步状态。');
 return {id,valid,text:lines.join('\n')};
}
if(typeof module==='object'&&module.exports){module.exports={constrain,position,editing,shortcut,petGroup,replacement,origin,idleKey};return}

const el=id=>document.getElementById(id);
const make=(tag,textContent='')=>Object.assign(document.createElement(tag),{textContent});
function button(title,action){
 const b=make('button',title);
 b.type='button';b.onclick=action;
 return b;
}
function focus(node){node?.focus({preventScroll:true})}
class Windows{
 constructor(world){
  this.world=world;this.order=[];this.all=new Map();
  const bag=this.add('bag','背包与补给',[el('game-bag'),el('economy-panel')],false,
    show=>world.game.economy.open(show));
  const pets=this.add('pets','宠物',[el('pet-panel')],true,show=>{
   if(show)world.game.pets.overview?.();
   else{world.game.pets.cancel();world.game.pets.paint()}
  });
  this.bind(bag,'jump-game-gold','U B');
  this.bind(pets,'jump-pet-panel','T P');
  this.bind(pets,'pet-open');
  // The business layer may also open the shop directly on an NPC click.
  const panel=el('economy-panel');
  new MutationObserver(()=>{
   if(!this.session||bag.shell.hidden===panel.hidden)return;
   if(panel.hidden)this.close(bag);
   else this.open(bag,el('economy-toggle'));
  }).observe(panel,{attributes:true,attributeFilter:['hidden']});
  this.accessories();
  this.confirmation('pet-review','确认合成','pet-cancel','pet-mix');
  this.confirmation('rare-sale','确认出售','sell-cancel','sell-submit');
  const reset=button('窗口复位',()=>this.reset());
  reset.id='window-reset';
  el('journey-nav').after(reset);
  document.addEventListener('keydown',e=>this.key(e),true);
  root.addEventListener('resize',()=>{this.end();this.fit()});
  root.addEventListener('blur',()=>this.end());
  document.addEventListener('visibilitychange',()=>{if(document.hidden)this.end()});
 }
 add(id,title,nodes,right,change){
  const shell=make('section'),bar=make('header'),body=make('div'),heading=make('strong',title);
  const row={id,shell,bar,body,right,change,buttons:[]};
  this.all.set(id,row);
  shell.id='window-'+id;shell.dataset.window=id;
  shell.hidden=true;shell.tabIndex=-1;
  shell.setAttribute('role','dialog');shell.setAttribute('aria-label',title);
  body.className='window-body';
  bar.title='按住标题拖动窗口';
  const fold=row.fold=button('收纳',()=>this.fold(row,!body.hidden));
  fold.setAttribute('aria-label','收纳'+title);
  fold.setAttribute('aria-expanded','true');
  const close=button('关闭',()=>this.close(row));
  close.setAttribute('aria-label','关闭'+title);
  bar.append(heading,fold,close);
  body.append(...nodes);
  shell.append(bar,body);
  this.world.game.panel.append(shell);
  new ResizeObserver(()=>this.place(row)).observe(shell);
  for(const type of ['pointerdown','focusin'])shell.addEventListener(type,()=>this.raise(row),true);
  bar.onpointerdown=e=>{
   if(e.button!==0||!e.isPrimary||this.drag||e.target.closest('button')||this.modal)return;
   e.preventDefault();
   const {left,top}=shell.getBoundingClientRect();
   this.world.press=null;
   this.drag={row,pointer:e.pointerId,dx:e.clientX-left,dy:e.clientY-top,initial:row.xy};
   bar.setPointerCapture(e.pointerId);
   shell.dataset.drag='true';
  };
  bar.onpointermove=e=>{
   const drag=this.drag;
   if(row!==drag?.row||drag.pointer!==e.pointerId)return;
   row.xy=[e.clientX-drag.dx,e.clientY-drag.dy];
   this.place(row);
  };
  bar.onpointerup=e=>{if(this.drag?.pointer===e.pointerId)this.end(true)};
  bar.onlostpointercapture=bar.onpointercancel=e=>{if(this.drag?.pointer===e.pointerId)this.end()};
  return row;
 }
 bind(row,id,key){
  const control=el(id);
  row.buttons.push(control);
  control.setAttribute('aria-controls',row.shell.id);
  control.setAttribute('aria-expanded','false');
  if(key){
   control.setAttribute('aria-keyshortcuts',key);
   control.title=row.shell.getAttribute('aria-label')+'（'+key+'）';
  }
  control.onclick=()=>this.open(row,control);
 }
 accessories(){
  const equip=el('item-equip');
  if(!equip)return;
  const game=this.world.game,dialog=make('dialog'),details=make('p');
  dialog.id='equipment-review';dialog.className='window-review';
  dialog.setAttribute('aria-label','核对饰品替换');
  let approved;
  const dismiss=()=>{
   approved=null;
   if(this.modal===dialog)this.modal=null;
   dialog.close();
  };
  const cancel=button('取消',dismiss);
  const apply=button('确认替换',()=>{
   const now=replacement(game);
   const current=now?.valid&&approved===now.id&&this.modal===dialog;
   dismiss();
   if(current)game.economy.itemAction('equip');
   else game.net.gameNote('装备状态已变化，请重新核对。');
  });
  apply.id='equipment-confirm';cancel.id='equipment-cancel';
  dialog.oncancel=e=>{e.preventDefault();dismiss()};
  dialog.onkeydown=e=>e.stopPropagation();
  dialog.append(make('strong','核对饰品替换'),details,cancel,apply);
  game.panel.append(dialog);
  equip.addEventListener('click',e=>{
   const candidate=replacement(game);
   if(!candidate)return;
   e.preventDefault();e.stopImmediatePropagation();
   if(!this.session||this.modal)return;
   this.end();this.world.press=null;
   details.textContent=candidate.text;
   apply.disabled=!candidate.valid;
   approved=candidate.id;this.modal=dialog;
   dialog.showModal();focus(cancel);
  },true);
 }
 confirmation(id,title,cancel,trigger){
  const content=el(id),dialog=make('dialog');
  dialog.setAttribute('aria-label',title);dialog.className='window-review';
  content.before(dialog);dialog.append(content);
  dialog.onkeydown=e=>e.stopPropagation();
  dialog.oncancel=e=>{e.preventDefault();el(cancel).click()};
  new MutationObserver(()=>{
   if(content.hidden){
    if(dialog.open)dialog.close();
    if(this.modal===dialog){
     this.modal=null;
     if(this.session)focus(el(trigger));
    }
    return;
   }
   if(dialog.open)return;
   if(!this.session||this.modal||!dialog.isConnected)return el(cancel).click();
   this.end();this.world.press=null;
   this.modal=dialog;dialog.showModal();focus(el(cancel));
  }).observe(content,{attributes:true,attributeFilter:['hidden']});
 }
 sync(state){
  const key=state?.ready?[this.world.transport.installationId,this.world.transport.generation,state.epoch,state.entry_generation,state.world.player.id].join('/'):'';
  if(this.session===key)return;
  this.session='';
  this.end();
  this.modal?.close();this.modal=null;
  for(const row of [...this.order])this.close(row);
  this.session=key;
  if(!key)return;
  const installation=this.world.transport.installationId;
  this.prefix=/^[0-9a-f]{32}$/.test(installation)?'mm12:'+installation+':'+state.world.player.id+':window:':null;
  for(const row of this.all.values()){
   row.xy=null;
   if(this.prefix)try{row.xy=position(JSON.parse(localStorage.getItem(this.prefix+row.id)))}catch{}
  }
 }
 end(save=false){
  const drag=this.drag;
  if(!drag)return;
  this.drag=null;
  const {row,pointer,initial}=drag;
  delete row.shell.dataset.drag;
  if(row.bar.hasPointerCapture(pointer))row.bar.releasePointerCapture(pointer);
  if(save){
   row.xy=[row.shell.offsetLeft,row.shell.offsetTop];
   if(this.prefix)try{localStorage.setItem(this.prefix+row.id,JSON.stringify(row.xy))}catch{}
  }else{row.xy=initial;this.place(row)}
 }
 place(row){
  if(row.shell.hidden)return;
  // The pinned command bar moves and zooms on small viewports. Keep the
  // expanded hero spell list scrollable above it, including after a resize.
  let limit=innerHeight-55;
  if(row.id==='skills'){
   const top=el('combat-actions')?.getBoundingClientRect().top;
   if(top>0)limit=Math.min(limit,Math.max(150,Math.floor(top)-6));
   // Start at the usual 115px when possible. On a short screen give
   // the first row of commands precedence over the top margin.
   const margin=Math.min(115,Math.max(6,limit-190));
   row.shell.style.maxHeight=(limit-margin)+'px';
  }
  const {offsetWidth:w,offsetHeight:h}=row.shell;
  const [left,top]=row.xy?constrain(row.xy,w,h,innerWidth,row.id==='skills'?limit+6:innerHeight):
   origin(row.id,row.right,w,h,innerWidth,innerHeight,this.all.get('shop')?.shell.hidden===false,limit);
  Object.assign(row.shell.style,{left:left+'px',top:top+'px'});
 }
 fit(){for(const row of this.order)this.place(row)}
 reset(){
  this.end();
  for(const row of this.all.values()){
   row.xy=null;
   if(this.prefix)try{localStorage.removeItem(this.prefix+row.id)}catch{}
   this.fold(row,false);
  }
 }
 raise(row){
  if(row.shell.hidden||this.order.at(-1)===row)return;
  this.order=this.order.filter(r=>r!==row);
  this.order.push(row);
  this.stack();
 }
 stack(){
  this.order.forEach(({shell},i)=>{
   shell.style.zIndex=String(10+i);
   shell.dataset.active=String(i===this.order.length-1);
  });
 }
 fold(row,collapsed){
  row.body.hidden=collapsed;
  row.fold.textContent=collapsed?'展开':'收纳';
  row.fold.setAttribute('aria-label',row.fold.textContent+row.shell.getAttribute('aria-label'));
  row.fold.setAttribute('aria-expanded',String(!collapsed));
  this.place(row);
 }
 open(row,from){
  if(!this.session||this.modal||!this.world.transport.connected||this.world.transport.busy)return;
  row.from=from;
  if(row.shell.hidden){
   row.shell.hidden=false;
   row.change(true);
   for(const b of row.buttons)b.setAttribute('aria-expanded','true');
  }
  this.fold(row,false);
  this.raise(row);focus(row.shell);
 }
 close(row){
  if(row.shell.hidden)return;
  if(this.drag?.row===row)this.end();
  row.shell.hidden=true;
  row.change(false);
  if(row.id==='skills')this.world.game.adventure.petMode(false);
  if(['shop','storage','quest','map','pets'].includes(row.id))this.world.game.npcs?.closed(row.id);
  row.body.scrollTop=0;
  this.order=this.order.filter(r=>r!==row);
  this.stack();
  for(const b of row.buttons)b.setAttribute('aria-expanded','false');
  if(this.session)focus(this.order.at(-1)?.shell||row.from);
  row.from=null;
 }
 key(e){
  if(!this.session||this.modal||e.defaultPrevented||e.target.closest?.('dialog'))return;
  if(document.hidden||!this.world.transport.connected||this.world.transport.busy){
   e.stopPropagation();return;
  }
  if(e.isComposing||e.keyCode===229)return;
  if(this.drag){
   e.stopPropagation();e.preventDefault();
   if(e.key==='Escape')this.end();
   return;
  }
  if(editing(e)||e.target.closest?.('#chat-panel,#party-panel,#trade-panel,#guild-panel,#player-menu'))return;
  const top=this.order.at(-1);
  if(e.key==='Escape'&&top){
   e.stopPropagation();e.preventDefault();
   if(!e.repeat)this.close(top);
   return;
  }
  if(e.target.closest?.('[data-social-window]'))return;
  if(!top&&e.key==='Escape'&&!e.repeat&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.shiftKey&&
     !this.world.press&&this.world.menu.hidden&&!this.world.game.pets.walk&&!this.world.game.pets.pending&&
     (this.world.game.field?.pending||this.world.state?.world?.game?.target)){
   e.preventDefault();e.stopPropagation();
   this.world.game.field.stop();
   return;
  }
  const idle=!top&&idleKey(e,this.world);
  if(idle){
   e.preventDefault();e.stopPropagation();el(idle).click();
   return;
  }
  const group=petGroup(e);
  if(group&&this.world.game.pets.selectGroup){
   e.preventDefault();e.stopPropagation();
   this.world.game.pets.selectGroup(...group);
   return;
  }
  const key=shortcut(e);
  if(key==='radar'){
   e.preventDefault();e.stopPropagation();
   this.world.minimap.toggleOverview();
   return;
  }
  if(key==='chat'||key==='guild'){
   e.preventDefault();e.stopPropagation();
   el(key==='chat'?'open-community':'guild-toggle').click();
   return;
  }
  const row=this.all.get(key);
  if(!row)return;
  e.preventDefault();e.stopPropagation();
  if(key==='collection'){
   const journal=this.world.game.pets.dex.journal;
   if(row===top&&!row.body.hidden&&journal.page===1)this.close(row);
   else{
    const next=row===top&&!row.body.hidden&&journal.page===0?1:0;
    this.open(row,row.buttons[0]);journal.show(next);
   }
   return;
  }
  if(row===top&&!row.body.hidden)this.close(row);
  else this.open(row,row.buttons[0]);
 }
}
root.RemakeWindows=Windows;
})(globalThis);
