/* Presentation only. Each feature keeps its own previews, locks and requests. */
(function(){
 'use strict';
 const $=id=>document.getElementById(id);
 const buttons=new Map(),stack=[];
 const layer=$('play-windows'),skills=$('skills-panel'),worldMap=$('world-map-panel');
 const miniMap=$('minimap-panel');
 const pinned=panel=>panel===miniMap&&desktop()&&!!window.Experience;
 const desktop=()=>window.matchMedia?.('(min-width:981px) and (min-height:620px)').matches;
 const editable=el=>el?.isContentEditable||['INPUT','TEXTAREA','SELECT'].includes(el?.tagName);
 let noticeTimer;
 function notice(closed){
  const node=$('panel-notice');
  node.textContent=closed?'面板已收起，已发送的操作没有撤销。可重新打开查看服务器结果。':'';
  window.clearTimeout?.(noticeTimer);
  if(closed)noticeTimer=window.setTimeout?.(()=>{node.textContent=''},4000);
 }
 function restack(panel,visible){
  if(pinned(panel)&&visible)return;
  if(panel===worldMap||visible&&stack.at(-1)===panel)return;
  const i=stack.indexOf(panel);
  if(i!==-1)stack.splice(i,1);
  if(visible)stack.push(panel);
  for(const [id,button] of buttons){
   const p=$(id),front=stack.at(-1)===p;
   p.toggleAttribute?.('data-front',front);
   button.toggleAttribute?.('data-front',front);
   if(p.style)p.style.zIndex=String(stack.indexOf(p)+1);
  }
 }
 function focusPanel(panel){
  restack(panel,true);
  if(panel!==worldMap&&panel.offsetParent)place(panel);
  panel.focus({preventScroll:true});
 }
 function show(id,visible){
  const panel=$(id),button=buttons.get(id);
  if(!panel||!button)return;
  panel.hidden=!visible;
  if(id==='technique-panel'&&visible)window.Experience?.techniques(false);
  if(pinned(panel)){
   button.setAttribute('aria-expanded',String(visible));
   if(document.activeElement&&panel.contains(document.activeElement))$('world').focus({preventScroll:true});
   return;
  }
  if(panel===worldMap){
   if(visible&&!panel.open){if(pinned(miniMap))panel.append(miniMap);panel.showModal();document.dispatchEvent(new Event('world-map-open'));}
   else if(!visible&&panel.open){panel.close();if(miniMap.parentElement===panel)layer.append(miniMap)}
  }
  if(id==='bag-panel'){
   if(visible)window.inventoryDragUI?.paint();
   else{window.inventoryDragUI?.close();window.petStatItemUI?.close();window.dyeItemUI?.cancel();window.returnScrollUI?.cancel();window.equipmentEnchantUI?.close()}
  }
  if(id==='pets-panel'){if(visible)window.petUI?.paintPocketDrag();else window.petUI?.closePocketDrag()}
  button.setAttribute('aria-expanded',String(visible));
  if(visible)focusPanel(panel);
  else{restack(panel,false);button.focus({preventScroll:true})}
  notice(!visible);
 }
 function toggle(id){
  const panel=$(id);
  if(!pinned(panel)&&!panel.hidden&&panel!==worldMap&&stack.at(-1)!==panel)focusPanel(panel);
  else show(id,panel.hidden);
 }
 for(const button of document.querySelectorAll('[data-panel-target]')){
  const id=button.dataset.panelTarget;
  buttons.set(id,button);
  button.addEventListener('click',()=>toggle(id));
 }
 for(const button of document.querySelectorAll('[data-panel-close]')){
  button.addEventListener('click',()=>show(button.dataset.panelClose,false));
 }
 // Use the existing skill button so SkillPanel retains its cancellation lifecycle.
 buttons.set(skills.id,$('skills-toggle'));
 $('skills-fold').addEventListener('click',()=>$('skills-toggle').click());
 let skillsHidden=skills.hidden;
 new MutationObserver(()=>{
  const next=skills.hidden;
  if(!skillsHidden&&next){
   window.petTargetUI?.cancel();window.petPositiveUI?.cancel();
   restack(skills,false);$('skills-toggle').focus({preventScroll:true});notice(true);
  }
  if(skillsHidden&&!next){focusPanel(skills);notice(false)}
  skillsHidden=next;
 }).observe(skills,{attributes:true,attributeFilter:['hidden']});

 // The original setting replaces a layout. I belongs to exactly one window.
 const layout=$('change-window-keys'),storageKey='lrmm.window-keys.v1',panelKeys=new Map();
 const shortcuts=[
  ['role-panel','角色','Y','C'],['pets-panel','宠物','T','H'],
  ['bag-panel','背包','U','I'],['skills-panel','技能','I','S'],
  ['world-map-panel','大地图','M'],['minimap-panel','小地图','N'],['quest-panel','任务','Q'],
  ['technique-panel','合成技能','J']
 ];
 function applyKeys(){
  panelKeys.clear();
  const labels=[];
  for(const [id,name,normal,alternate=normal] of shortcuts){
   const key=layout.checked?alternate:normal,button=buttons.get(id);
   panelKeys.set(key.toLowerCase(),id);
   button.textContent=name+'（'+key+'）';
   button.setAttribute('aria-keyshortcuts',key);
   labels.push(name+' '+key);
  }
  $('window-keys-current').textContent=labels.join('　');
 }
 try{layout.checked=window.localStorage.getItem(storageKey)==='1'}catch{layout.checked=false}
 applyKeys();
 layout.addEventListener('change',()=>{
  applyKeys();
  try{window.localStorage.setItem(storageKey,layout.checked?'1':'0')}
  catch{$('window-keys-hint').textContent='浏览器未保存，本次页面有效'}
 });
 // Keep background commands out of the map modal without intercepting Tab,
 // Escape or button activation. Also guard focused inputs on synthetic events.
 const skip=e=>e.defaultPrevented||e.repeat||e.isComposing||e.keyCode===229||e.ctrlKey||e.altKey||e.metaKey||
  (e.key!=='Escape'||e.target!==layout)&&(editable(e.target)||editable(document.activeElement));
 document.addEventListener('keydown',event=>{
  if(worldMap.open&&(!['m',...(pinned(miniMap)?['n']:[])].includes(String(event.key).toLowerCase())||skip(event)))event.stopImmediatePropagation();
 },true);
 worldMap.addEventListener('cancel',event=>{
  event.preventDefault();show('world-map-panel',false);
 });
 document.addEventListener('keydown',event=>{
  if(skip(event)||window.Experience&&(!$('character-selection').hidden||!$('character-creation').hidden))return;
  if(window.Experience&&desktop()&&!worldMap.open&&!window.worldPreview?.live?.ready&&
     !$('entry-show-map').checked&&!$('debug-tools').open)return;
  const id=panelKeys.get(String(event.key).toLowerCase());
  if(!id||!buttons.has(id))return;
  event.preventDefault();
  if(id===skills.id)buttons.get(id).click();
  else if(id==='technique-panel'&&!$(id).hidden&&window.Experience){
   if($('technique-outcome').hidden){window.Experience.techniques(true);focusPanel($(id))}
   else show(id,false);
  }
  else toggle(id);
 });
 // NPC selection exposes the existing explicit dialogue button. A repaint of
 // an already visible dialog must not reopen a folded parent.
 for(const [child,parent] of [['npc-dialog','npc-panel'],['starter-reward-preview','starter-reward-panel'],['quest-action-preview','quest-panel']]){
  let hidden=$(child).hidden;
  new MutationObserver(()=>{
   const next=$(child).hidden;
   if(child==='npc-dialog'&&hidden!==next&&$('npc-routes')){
    $('npc-routes').open=next;
    if(!next)$('npc-panel').scrollTop=0;
   }
   if(hidden&&!next){
    show(parent,true);
    if(child==='quest-action-preview')$(parent).scrollTop=0;
   }
   hidden=next;
  }).observe($(child),{attributes:true,attributeFilter:['hidden']});
 }
 new MutationObserver(()=>{
  if($('npc-status').textContent.startsWith('已选择NPC'))show('npc-panel',true);
 }).observe($('npc-status'),{childList:true,characterData:true,subtree:true});

 // Keep travel progress and cancellation accessible with the route window folded.
 // A completed or interrupted leg can only open details, never start the next leg.
 const walk=$('walk-hud');
 if(walk){
  const details=$('walk-details'),stop=$('walk-stop'),dismiss=$('walk-dismiss');
  const control=$('daily-route-stop'),panel=$('npc-panel');
  let timer;
  details.onclick=()=>{
   $('npc-routes').open=true;show('npc-panel',true);panel.scrollTop=0;
   if(control.disabled)walk.hidden=true;
  };
  stop.onclick=()=>{if(!control.disabled)control.click()};
  dismiss.onclick=()=>{walk.hidden=true};
  window.paintWalkStep=(target,step)=>{
   clearTimeout(timer);
   if(step===1&&panel===stack.at(-1)&&$('npc-dialog').hidden){
    show('npc-panel',false);notice(false);$('world').focus({preventScroll:true});
   }
   walk.hidden=false;stop.hidden=false;dismiss.hidden=true;
   details.textContent=target+' · 第 '+step+' 段';
   details.title='查看路线，停止导航只取消后续步行';
  };
  window.paintWalkWait=message=>{
   clearTimeout(timer);
   walk.hidden=false;stop.hidden=false;dismiss.hidden=true;
   details.textContent=message.split('。',1)[0]+' · 查看路线';
   details.title=message;
  };
  window.finishWalk=()=>{
   if(walk.hidden)return;
   stop.hidden=true;dismiss.hidden=false;
   const result=$('daily-route-status').textContent;
   details.textContent=result.split(/[。；]/,1)[0]+' · 查看路线';
   details.title=result;
   clearTimeout(timer);timer=setTimeout(()=>{walk.hidden=true},8000);
  };
 }

 const tracker=$('tracked-quest'),routes=$('quest-routes');
 if(tracker&&routes){
  let signature='';
  tracker.onclick=()=>{show('quest-panel',true);$('quest-panel').scrollTop=0};
  window.paintQuestRoutes=(rows,busy)=>{
   const next=JSON.stringify([rows,busy]);
   if(signature===next)return;
   signature=next;
   tracker.hidden=routes.hidden=!rows.length;
   tracker.textContent=rows.map(row=>row.progress).join(' · ');
   tracker.title='查看任务与路线 (Q)';
   routes.replaceChildren();
   for(const row of rows){
    const line=document.createElement('div'),label=document.createElement('strong');
    label.textContent=row.title+' · '+row.progress;line.append(label);
    const button=document.createElement('button'),select=$('daily-destination');
    button.type='button';
    button.textContent=row.destination?'查看路线 · '+row.goal:row.goal;
    button.disabled=busy||!row.destination||![...select.options].some(o=>o.value===row.destination);
    button.onclick=()=>{
     if(signature!==next||button.disabled)return;
     if(!select.disabled&&$('quest-action-preview').hidden)show('quest-panel',false);
     $('npc-routes').open=true;show('npc-panel',true);$('npc-panel').scrollTop=0;
     // Never cancel a walk, start moving or open a dialogue here.
     if(select.disabled)return;
     select.value=row.destination;select.dispatchEvent(new Event('change'));
     const preview=$('daily-route-preview');
     if(select.value===row.destination&&!select.disabled&&!preview.disabled)preview.click();
     select.focus({preventScroll:true});
    };
    line.append(button);routes.append(line);
   }
  };
 }

 // Window geometry stays local to this page. Reflow on resize, text wrapping,
 // and service responses that increase or decrease a window's content height.
 const positions=new WeakMap();
 function place(panel){
  if(panel.hidden||pinned(panel))return;
  const maxX=layer.clientWidth-panel.offsetWidth,maxY=layer.clientHeight-panel.offsetHeight;
  const map=document.querySelector('.map-area');
  const mini=panel.id==='minimap-panel';
  const left=['npc-panel','storage-panel','pet-synthesis-panel','technique-panel','pet-revive-panel','skill-learning-panel','command-panel','chat-panel'].includes(panel.id);
  // Keep the right-hand shop anchored. Use the opposite edge for inventory
  // when both fit, unless the player has dragged it to a custom position.
  const shop=$('shop-panel');
  const paired=panel.id==='bag-panel'&&shop&&!shop.hidden&&!positions.has(shop)&&
    maxX>=shop.offsetWidth+55;
  const x=desktop()?left||paired?6:maxX-49:maxX/2;
  const dialog=desktop()&&panel.id==='npc-panel'&&!$('npc-dialog').hidden&&!$('npc-routes').open;
  const pos=positions.get(panel)??{x,y:dialog?Math.min(169,maxY-58):mini?0:Math.min(22,maxY/2)};
  panel.style.left=Math.max(0,Math.min(maxX,pos.x))+'px';
  panel.style.top=Math.max(0,Math.min(maxY,pos.y))+'px';
 }
 function titleBar(panel){
  const bar=document.createElement('div'),close=panel.querySelector('.panel-fold');
  bar.className='window-title';
  bar.title='拖动标题栏移动窗口，按 Esc 收起';
  const heading=panel.querySelector(':scope > h2');
  bar.append(heading);
  const sections=[...panel.querySelectorAll(':scope > section')];
  if(sections.length>2){
   const jump=document.createElement('select');
   jump.setAttribute('aria-label','跳至'+panel.getAttribute('aria-label')+'分区');
   jump.add(new Option('跳至分区…',''));jump.add(new Option('回到顶部','top'));
   for(const [i,section] of sections.entries()){
    const label=section.querySelector('h3')?.textContent||section.getAttribute('aria-label');
    if(label)jump.add(new Option(label,section.id||String(i)));
   }
   if(panel===skills)jump.add(new Option('角色技能列表','skills-list'));
   jump.addEventListener('change',()=>{
    const dest=sections[jump.value]||$(jump.value);
    if(dest&&panel.contains(dest))dest.scrollIntoView({block:'start'});
    else panel.scrollTop=0;
    jump.selectedIndex=0;
    panel.focus({preventScroll:true});
   });
   bar.append(jump);
  }
  close.setAttribute('aria-label',close.textContent);
  close.title=close.textContent+' (Esc)';close.textContent='×';
  bar.append(close);panel.prepend(bar);
  let drag=null;
  bar.addEventListener('pointerdown',e=>{
   if(e.button!==0||!e.isPrimary||e.target.closest('button,select'))return;
   e.preventDefault();bar.setPointerCapture(e.pointerId);
   drag={pointer:e.pointerId,x:e.clientX-panel.offsetLeft,y:e.clientY-panel.offsetTop};
  });
  bar.addEventListener('pointermove',e=>{
   if(drag?.pointer!==e.pointerId)return;
   positions.set(panel,{x:e.clientX-drag.x,y:e.clientY-drag.y});place(panel);
   positions.set(panel,{x:panel.offsetLeft,y:panel.offsetTop});
  });
  bar.addEventListener('lostpointercapture',()=>{drag=null});
 }
 if(layer.querySelectorAll){
  // Bring an obscured skill preview back to the front before toggling it off.
  $('skills-toggle').addEventListener('click',event=>{
   if(skills.hidden||stack.at(-1)===skills)return;
   event.stopImmediatePropagation();focusPanel(skills);
  },true);
  const resize=new ResizeObserver(()=>stack.forEach(place));
  resize.observe(layer);
  new MutationObserver(()=>place($('bag-panel'))).observe($('shop-panel'),{attributes:true,attributeFilter:['hidden']});
  for(const panel of layer.querySelectorAll(':scope > .play-panel:not(dialog)')){
   titleBar(panel);resize.observe(panel);
   panel.addEventListener('pointerdown',()=>restack(panel,true),true);
   panel.addEventListener('focusin',()=>restack(panel,true));
  }
  // An explicit SkillPanel.open(true) from the quickbar can target an
  // existing window underneath another one, without changing hidden.
  new MutationObserver(()=>{
   if(!skills.hidden&&stack.at(-1)!==skills)focusPanel(skills);
  }).observe($('skills-toggle'),{attributes:true,attributeFilter:['aria-expanded']});
  // Existing item and pet drag handlers consume Escape first at document.
  const popups=[$('play-help'),$('debug-tools')];
  document.addEventListener('pointerdown',event=>{
   for(const popup of popups)if(!popup.contains(event.target))popup.open=false;
  },true);
  window.addEventListener('keydown',event=>{
   if(event.key!=='Escape'||skip(event)||worldMap.open)return;
   const popup=popups.find(p=>p.open),panel=stack.at(-1);
   if(popup){popup.open=false;popup.querySelector('summary').focus()}
   else if(panel===$('pets-panel')&&window.petUI?.busy){
    // Keep the pending receipt visible. The explicit fold button still works.
    notice(false);
    $('panel-notice').textContent='宠物操作仍待确认。可点 × 收起窗口，已发送的操作不会撤销。';
    noticeTimer=window.setTimeout(()=>notice(false),4000);
   }
   else if(panel===skills)$('skills-toggle').click();
   else if(panel)show(panel.id,false);
   else if(desktop()&&window.worldPreview?.live?.ready)show('system-panel',true);
   else return;
   event.preventDefault();
  });
  // A collapsed historical record must not conceal a later death.
  const revive=$('hero-revival-select');
  let canReturn=!revive.disabled;
  new MutationObserver(()=>{
   if(!canReturn&&!revive.disabled)$('hero-revival-panel').open=true;
   canReturn=!revive.disabled;
  }).observe(revive,{attributes:true,attributeFilter:['disabled']});
  // The target line is repainted by GameplayUI. Render only authoritative
  // values and recognized active-pet portraits. Never infer a missing variant.
  const target=$('target-health');
  new MutationObserver(()=>{
   const game=window.gameplay,w=game?.v.live.ready?game.world:null,m=w?.entities?.[game.selected];
   if(Number.isInteger(m?.hp)&&m.hp>=0&&m.max_hp>0)target.style.setProperty('--target-hp',Math.min(100,100*m.hp/m.max_hp)+'%');
   else target.style.removeProperty('--target-hp');
   const pets=[0,1,2].map(i=>w?.pets?.['0:'+i]).filter(Boolean);
   const cards=$('battle-hud').querySelectorAll('.party-card');
   for(let i=1;i<cards.length;i++){
    const card=cards[i],pet=pets[i-1],renderer=game?.coreIcons;
    const image=card.querySelector('.party-portrait');
    const selection=pet&&renderer?.ready&&renderer.select(pet.resource,pet.variant,'portrait',pet.record91??0);
    if(!selection?.ok||card.hidden){image?.remove();continue}
    const key=[selection.resource,selection.variant,selection.record91].join(':');
    if(image?.dataset.key===key)continue;
    const canvas=image||document.createElement('canvas');
    if(!renderer.render(selection,canvas).ok){image?.remove();continue}
    canvas.className='party-portrait';canvas.dataset.key=key;canvas.setAttribute('aria-hidden','true');
    if(!image)card.prepend(canvas);
   }
  }).observe(target,{childList:true});
  // Quickbar assignments are still owned by QuickbarUI. Project only a
  // matching original 40px item sprite, never an inferred or stale binding.
  const bar=$('quickbar');
  bar.addEventListener('click',event=>{
   const slot=event.target.closest('[data-quickbar-slot]'),bag=$('bag-panel');
   if(!slot||bag.hidden)return;
   const item=window.quickbarIntegration?.ui.bindings[slot.dataset.quickbarSlot];
   if(item?.kind==='item'&&item.id===window.gameplay?.inventorySelection?.expected?.item){
    focusPanel(bag);bag.scrollTop=0;
   }
  });
  new MutationObserver(()=>{
   const flip=$('quickbar-flip'),ui=window.quickbarIntegration?.ui;
   if(flip&&ui)flip.dataset.page=String(ui.page+1);
   for(const slot of bar.querySelectorAll('[data-quickbar-slot]')){
    const item=window.quickbarIntegration?.ui.bindings[slot.dataset.quickbarSlot];
    const icon=item?.kind==='item'?window.GAME_CATALOG?.items?.[item.id]?.icon:null;
    slot.title=slot.textContent;
    slot.dataset.short=item?(slot.textContent.split(' · ')[1]||'').slice(0,2):'';
    const valid=Number.isInteger(icon)&&icon>=0;
    slot.toggleAttribute('data-item-icon',valid);
    if(valid)slot.style.setProperty('--item-pos',(-(icon%32)*40)+'px '+(-Math.floor(icon/32)*40)+'px');
    else slot.style.removeProperty('--item-pos');
   }
  }).observe(bar,{childList:true,subtree:true});
 }
})();
