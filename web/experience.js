/* The 1707 game view projects the existing controls. No session or action transport here. */
(function(){
 'use strict';
 const $=id=>document.getElementById(id);
 const desktop=matchMedia('(min-width:981px) and (min-height:620px)');
 const main=document.querySelector('main'),entry=$('entry'),bar=$('quickbar');
 const hud=document.createElement('section');
 hud.className='native-portraits';hud.setAttribute('aria-label','选择队员');
 main.append(hud);
 const faces=Array.from({length:4},(_,slot)=>{
  const button=document.createElement('button');
  button.type='button';button.className='native-face';
  button.innerHTML='<span class="native-exp"></span><span class="native-hp"></span><span class="native-mp"></span><span class="native-level"></span>';
  hud.append(button);
  const [xp,hp,mp,lv]=button.children;
  const face={button,xp,hp,mp,lv};
  button.onclick=e=>{
   const ui=window.memberSelectionUI;
   if(button.disabled||!ui||e.ctrlKey||e.metaKey||e.altKey)return;
   if(e.shiftKey)ui.addMember(ui.snapshot(),{slot,generation:face.generation});
   else ui.choose(slot);
  };
  return face;
 });
 const fold=document.createElement('button');
 fold.className='native-fold';fold.title='收放队伍状态';fold.setAttribute('aria-label',fold.title);
 fold.onclick=()=>{fold.setAttribute('aria-expanded',String(!hud.classList.toggle('folded')))};
 hud.append(fold);
 function projectParty(rows,world,cards){
  for(const [slot,f] of faces.entries()){
   const i=rows.findIndex(r=>r.slot===slot),row=rows[i],card=cards[i];
   const actor=slot?world?.pets?.['0:'+(slot-1)]:world?.player;
   const label=row?[card.name.textContent,card.state.textContent,card.hp.textContent,card.mp.textContent,
    card.xp.hidden?'':card.xp.textContent,card.xp.hidden?'':card.card.title].filter(Boolean).join(' · '):'空出战槽 '+slot;
   const key=[label,row?.chosen,actor?.type,actor?.generation,actor?.resource,actor?.record91,actor?.variant,window.gameplay?.coreIcons?.ready].join('|');
   if(key===f.key)continue;
   f.key=key;f.generation=slot?actor?.generation:0;
   const b=f.button;
   b.disabled=!row;b.title=label;b.setAttribute('aria-label',label);
   b.setAttribute('aria-pressed',String(!!row?.chosen));
   f.lv.textContent=row?'Lv.'+row.level:'';
   for(const part of ['hp','mp','xp']){
    const src=card?.[part];
    f[part].style.setProperty('--fill',src&&!src.hidden?src.style.getPropertyValue('--fill'):'0%');
   }
   const icons=window.gameplay?.coreIcons;
   const id=!row?'':slot?[actor.resource,actor.variant,actor.record91,icons?.ready].join(':'):'hero'+actor.type;
   if(id===f.image)continue;
   f.image=id;b.querySelector('img,canvas')?.remove();
   if(!row)continue;
   if(!slot&&[0,1,2,3].includes(actor.type)){
    const img=new Image();img.src='native-hud/hero-'+actor.type+'.png';img.alt='';b.prepend(img);
   }else if(slot&&icons?.ready){
    const selection=icons.select(actor.resource,actor.variant,'portrait',actor.record91??0);
    const canvas=document.createElement('canvas');
    if(selection?.ok&&icons.render(selection,canvas).ok)b.prepend(canvas);
   }
  }
 }
 const command=$('command-body');
 const squad=document.createElement('div');
 squad.append($('battle-hud'),$('member-selection'));command.append(squad,$('battle-panel'));
 const menu=document.querySelector('.native-menu');
 for(const button of menu.children){
  button.title=({commu:'社区 · 私聊',store:'城镇商店 · 需与商人交互'})[button.dataset.nativeMenu]||button.textContent;
  button.setAttribute('aria-label',button.title);
 }
 new MutationObserver(records=>{
  for(const r of records)if(r.target.matches('button')){r.target.title=r.target.textContent;r.target.setAttribute('aria-label',r.target.title)}
 }).observe(menu,{childList:true,subtree:true});
 const mini=$('minimap-panel'),toggle=$('minimap-toggle');
 let game=false,map=null,fade;
 desktop.addEventListener('change',event=>{
  if(!event.matches&&!mini.hidden)mini.querySelector('.panel-fold').click();
 });
 let waitingTimer;
 function waitingPhase(name){
  clearInterval(waitingTimer);
  const inline=$('login-progress'),banner=$('field-wait');
  inline.hidden=banner.hidden=true;
  const labels={login:'正在验证登录',characters:'正在读取角色列表',entering:'正在等待地图服入图数据',
   transitioning:'正在切换地图',reconnecting:'正在恢复连接',disconnecting:'正在等待下线确认'};
  if(!Object.hasOwn(labels,name))return;
  const node=game?banner:inline,started=performance.now();
  node.hidden=false;
  function update(){
   const seconds=Math.floor((performance.now()-started)/1000);
   const hint=seconds>=10?' · 仍在等待，请勿重复提交。可选择退出并下线。':'';
   node.textContent=labels[name]+'… '+seconds+' 秒'+hint;
  }
  update();waitingTimer=setInterval(update,1000);
 }
 function phase(name){
  const active=name==='ready';
  if(active!==game&&(active||['selecting','offline','failed','login'].includes(name))){
   game=active;main.classList.toggle('in-world',game);
   if(game){
    $('play-help').open=$('debug-tools').open=false;
    $('system-settings').append(entry);
    if(desktop.matches&&mini.hidden)toggle.click();
    $('world').focus({preventScroll:true});
   }else{
    if($('world-map-panel').open)$('world-map-panel').querySelector('.panel-fold').click();
    for(const panel of $('play-windows').querySelectorAll(':scope > .play-panel:not([hidden]):not(#minimap-panel)')){
     panel.querySelector('.panel-fold').click();
    }
    main.prepend(entry);
    if(!mini.hidden)toggle.click();
    map=null;$('field-log').replaceChildren();
   }
  }
  waitingPhase(name);
  if(!active)hover(null);
  if(active&&window.worldPreview?.data?.map!==map){
   const node=$('field-map-name'),data=window.worldPreview.data;
   map=data.map;node.textContent=data.label;node.hidden=false;
   clearTimeout(fade);fade=setTimeout(()=>{node.hidden=true},2800);
  }
  if(!active)$('field-map-name').hidden=true;
  if(active)message('已进入'+window.worldPreview.data.label+'。按 Esc 打开系统，按 Q 查看任务。','status');
  $('field-draft').value=$('chat-text').value;
 }
 // Keep command buttons bound to their original controller and cancellation logic.
 function open(id){
  if(!$(id).hasAttribute('data-front'))document.querySelector('[aria-controls="'+id+'"][data-panel-target]').click();
 }
 $('field-target').onclick=()=>open('command-panel');
 $('field-stop').onclick=()=>{
  if(!$('battle-stop').disabled)$('battle-stop').click();
  else if(window.combatApproachUI?.cancel())message('已取消后续追击。当前移动段仍由服务器处理。','battle-status');
 };
 const log=$('field-log');
 function message(text,kind){
  if(!text||log.lastElementChild?.textContent===text)return;
  const follow=log.scrollHeight-log.scrollTop-log.clientHeight<8;
  const li=document.createElement('li');li.textContent=text;li.className=kind;
  log.append(li);while(log.childElementCount>80)log.firstChild.remove();
  if(follow)log.scrollTop=log.scrollHeight;
 }
 function watch(id,paint){
  const node=$(id);
  if(!node)return;
  let previous;
  const run=()=>{const text=node.textContent.trim();if(previous!==text){previous=text;paint(text)}};
  new MutationObserver(run).observe(node,{childList:true,characterData:true,subtree:true});
  run();
 }
 for(const id of ['battle-status','status','npc-status','equipment-status','drop-recovery','battle-no-hit','chat-status','daily-route-status']){
  watch(id,text=>{if(game)message(text,id)});
 }
 watch('combat-log',text=>{if(game)message(text.split('\n').at(-1),'damage')});
 watch('chat-messages',()=>{if(game)message($('chat-messages').lastElementChild?.textContent,'whisper')});
 const target=$('field-target'),stop=$('battle-stop'),reselect=$('field-reselect');
 reselect.onclick=()=>{
  const source=$('drop-reselect');
  if(!source.hidden&&source.textContent===reselect.textContent)source.click();
 };
 new MutationObserver(()=>{
  const valid=window.gameplay?.world?.entities?.[window.gameplay.selected];
  target.hidden=!valid;
  if(valid){
   const text=$('target-health').textContent;
   if(target.textContent!==text)target.textContent=text;
   target.style.setProperty('--target-hp',$('target-health').style.getPropertyValue('--target-hp'));
  }
  const source=$('drop-reselect');
  if(source){
   reselect.hidden=source.hidden;
   if(!source.hidden&&reselect.textContent!==source.textContent)reselect.textContent=source.textContent;
  }
  $('field-stop').hidden=stop.disabled&&!window.combatApproachUI?.intent;
 }).observe($('battle-panel'),{childList:true,subtree:true,attributes:true,attributeFilter:['disabled','hidden']});
 const draft=$('field-draft'),text=$('chat-text');
 const mirror=()=>{draft.value=text.value;draft.disabled=text.disabled};
 new MutationObserver(mirror).observe(text,{attributes:true,attributeFilter:['disabled']});
 text.addEventListener('input',mirror);$('chat-clear').addEventListener('click',mirror);
 draft.addEventListener('input',()=>{text.value=draft.value;text.dispatchEvent(new Event('input'))});
 function chat(){open('chat-panel');$('chat-recipient').focus({preventScroll:true})}
 $('field-whisper').onclick=chat;
 draft.onkeydown=e=>{
  e.stopPropagation();if(e.isComposing||e.keyCode===229||e.repeat)return;
  if(e.key==='Enter')chat();
  if(e.key==='Escape')$('world').focus({preventScroll:true});
 };
 function quickbar(){
  if(!$('quickbar-flip'))return;
  const nodes=bar.querySelectorAll(':scope > :is(select,#quickbar-bind,#quickbar-clear,p:last-child)');
  $('key-settings').append(...nodes);
  const toggle=document.createElement('button');
  toggle.className='native-fold';toggle.title='收放快捷栏';toggle.setAttribute('aria-label',toggle.title);
  toggle.onclick=()=>toggle.setAttribute('aria-expanded',String(!bar.classList.toggle('folded')));
  bar.append(toggle);
  watch('quickbar-status',text=>{if(game)message(text,'quickbar-status')});
 }

 function hover(event,x,y){
  const box=$('field-hover'),canvas=$('world');
  const npc=event&&game&&window.npcUI?.hitAt(x,y);
  const hit=npc||event&&game&&window.gameplay?.sceneHit(x,y);
  const kind=!hit?'':npc?'npc':hit.kind===4?'monster':'drop';
  if(canvas.dataset.hover!==kind)canvas.dataset.hover=kind;
  if(!hit){if(!box.hidden)box.hidden=true;return}
  const label=npc?window.NPC_ASSETS?.['npc:'+hit.resource]?.name||'NPC':
   kind==='monster'?window.gameplay.name(hit.resource)+' · Lv.'+hit.level:window.gameplay.itemName(hit);
  if(box.textContent!==label)box.textContent=label;
  box.hidden=false;
  box.style.left=Math.max(0,Math.min(event.clientX+15,innerWidth-box.offsetWidth-5))+'px';
  box.style.top=Math.max(0,event.clientY-32)+'px';
 }
 window.Experience={phase,projectParty,quickbar,hover};
})();
