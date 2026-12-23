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
  button.innerHTML='<span class="native-exp"></span><span class="native-hp"></span><span class="native-mp"></span><span class="native-level"></span><span class="native-state" aria-hidden="true"></span>';
  hud.append(button);
  const [xp,hp,mp,lv,state]=button.children;
  const face={button,xp,hp,mp,lv,state};
  button.onclick=e=>{
   if(aim){
    const use=aim,down=medicineDown;
    cancelAim();
    if(canAim()&&!document.hidden&&document.hasFocus()&&down?.slot===slot&&!down.mark&&performance.now()-down.at<650&&e.detail===1&&!e.shiftKey&&!e.ctrlKey&&!e.metaKey&&!e.altKey)
     use.release(down.frozen);
    return;
   }
   const ui=window.memberSelectionUI;
   if(e.detail>1||button.disabled||!ui||e.ctrlKey||e.metaKey||e.altKey)return;
   if(e.shiftKey)ui.addMember(ui.snapshot(),{slot,generation:face.generation});
   else ui.choose(slot);
  };
  return face;
 });
 const medicine=$('field-medicine');
 const recipients=document.createElement('div');
 recipients.className='field-recipients';recipients.hidden=true;
 $('world').after(recipients);
 // Only visibly marked party members are usable here. The transparent
 // space between them consumes a miss instead of walking or attacking.
 const marks=faces.map((face,slot)=>{
  const b=document.createElement('button');
  b.type='button';b.hidden=true;b.tabIndex=-1;
  b.textContent=slot?'＋宠'+slot:'＋主人';
  b.dataset.recipient=String(slot);
  recipients.append(b);
  return b;
 });
 function placeRecipients(){
  if(!aim)return;
  const view=window.worldPreview,roster=view.memberContext();
  const actors=[view.sim.player,...view.sim.pets];
  const points=marks.map((b,slot)=>{
   const row=roster.ready&&roster.actors.find(a=>a.slot===slot);
   const actor=row&&actors.find(a=>a.serverSlot===slot&&a.generation===row.generation);
   if(!actor||faces[slot].button.disabled||slot&&actor.generation!==faces[slot].generation)return null;
   const x=Math.round(actor.pos.x-view.camera.x),y=Math.round(actor.pos.y-view.camera.y)-25;
   return Number.isFinite(x)&&Number.isFinite(y)?{x,y}:null;
  });
  marks.forEach((b,slot)=>{
   const p=points[slot];
   const overlap=p&&points.some(q=>q&&q!==p&&Math.abs(p.x-q.x)<52&&Math.abs(p.y-q.y)<32);
   const hide=!p||overlap||p.x<24||p.y<14||p.x>$('world').width-24||p.y>$('world').height-14;
   if(b.hidden!==hide)b.hidden=hide;
   if(b.hidden)return;
   const pos='translate('+(p.x-24)+'px,'+(p.y-14)+'px)';
   if(b.style.transform!==pos)b.style.transform=pos;
  });
 }
 let aim=null,spell=null,medicineDown=null,aimTimer;
 function canAim(){
  return game&&desktop.matches&&window.worldPreview?.live.ready&&!$('world-map-panel').open;
 }
 function cancelAim(){
  clearTimeout(aimTimer);aim=spell=medicineDown=null;medicine.hidden=true;
  recipients.hidden=true;
  // The wrong-origin notice replaces the stage before blur and pagehide fire.
  $('world')?.classList.remove('aim-fireball');
  hud.classList.remove('aiming');
 }
 function aimFireball(ui){
  if(!canAim()||ui.busy||ui.casterGate())return false;
  const selected=ui.selected();
  if(selected&&selected.hp>0&&selected.status!==1)return false;
  const context=ui.context(),profile=ui.getProfile(),mp=ui.world.player.stats[11];
  if(!profile)return false;
  cancelAim();
  spell=(hit,press,x,y)=>{
   const g=window.gameplay;
   if(!hit||hit.kind!==4||!press||g.sceneStamp(hit)!==press||!canAim()||
      !ui.current(context)||ui.busy||ui.world.player.stats[11]!==mp||
      ui.getProfile()?.level!==profile.level||ui.casterGate()){
    message('未选中唯一有效目标或施法状态已变化。未施放火球术。','damage');
    return;
   }
   g.pickAt(x,y,press);
   g.sceneSelection=null;
   if(ui.selected()!==hit||!ui.select())message(ui.gate()||'请重新选择目标。','damage');
  };
  $('world').classList.add('aim-fireball');
  medicine.textContent='火球术 · '+profile.mp_cost+' MP · 点击怪物预览 · Esc 取消';
  medicine.hidden=false;aimTimer=setTimeout(cancelAim,10000);
  return true;
 }
 function takeSpell(){
  if(!spell)return null;
  const target=spell;
  cancelAim();
  return target;
 }
 function aimMedicine(choice){
  cancelAim();aim=choice;
  hud.classList.remove('folded');fold.setAttribute('aria-expanded','true');
  hud.classList.add('aiming');
  recipients.hidden=false;placeRecipients();
  medicine.textContent=choice.name+' · 点头像或场景加号使用 1 件 · 满值仍消耗 · Esc 取消';
  medicine.hidden=false;aimTimer=setTimeout(cancelAim,10000);
 }
 let lastMark=null;
 recipients.addEventListener('click',e=>{
  if(!aim)return;
  const use=aim,down=medicineDown;
  placeRecipients();
  const ok=down?.mark===e.target&&!e.target.hidden&&document.elementFromPoint(e.clientX,e.clientY)===down.mark&&
   performance.now()-down.at<650&&Math.hypot(e.clientX-down.x,e.clientY-down.y)<=6;
  cancelAim();
  if(e.detail===1)lastMark={x:e.clientX,y:e.clientY,at:performance.now()};
  if(ok&&canAim()&&!document.hidden&&document.hasFocus()&&e.detail===1&&!e.shiftKey&&!e.ctrlKey&&!e.metaKey&&!e.altKey)
   use.release(down.frozen);
 });
 document.addEventListener('pointerdown',e=>{
  if(lastMark){
   const last=lastMark;lastMark=null;
   if(e.target===$('world')&&e.button===0&&performance.now()-last.at<450&&Math.hypot(e.clientX-last.x,e.clientY-last.y)<=6){
    e.preventDefault();e.stopImmediatePropagation();return;
   }
  }
  if(spell){
   if(e.target!==$('world')||e.button!==0||!e.isPrimary)cancelAim();
   return;
  }
  if(!aim)return;
  // A second pointer or an expired press must never rebind the dose.
  if(medicineDown)return cancelAim();
  const mark=marks.includes(e.target)?e.target:null;
  const slot=mark?marks.indexOf(mark):faces.findIndex(f=>f.button.contains(e.target));
  if(slot<0||!e.isPrimary||e.button!==0||e.shiftKey||e.altKey||e.metaKey||e.ctrlKey)return cancelAim();
  medicineDown={slot,mark,frozen:aim.press(slot),at:performance.now(),x:e.clientX,y:e.clientY};
 },true);
 document.addEventListener('keydown',e=>{
  if(!aim&&!spell)return;
  if(e.repeat||e.isComposing||e.keyCode===229)return;
  cancelAim();
  if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation()}
 },true);
 for(const event of ['blur','pagehide','pointercancel','resize'])window.addEventListener(event,cancelAim);
 document.addEventListener('visibilitychange',cancelAim);
 const fold=document.createElement('button');
 fold.className='native-fold';fold.title='收放队伍状态';fold.setAttribute('aria-label',fold.title);
 fold.onclick=()=>{fold.setAttribute('aria-expanded',String(!hud.classList.toggle('folded')))};
 hud.append(fold);
 const walkHealth=document.createElement('span');
 walkHealth.id='walk-health';walkHealth.hidden=true;
 $('walk-hud').append(walkHealth);
 function projectParty(rows,world,cards){
  // Keep the stop button stationary. A lower reading alone does not prove a hit.
  const hero=rows.find(r=>r.slot===0);
  const injured=Number.isInteger(hero?.hp)&&hero.hp>0&&Number.isInteger(hero.maxHP)&&hero.hp<hero.maxHP;
  const health=injured?'主人生命 '+hero.hp+'/'+hero.maxHP:'';
  if(walkHealth.textContent!==health){
   walkHealth.textContent=health;
   walkHealth.hidden=!injured;
   walkHealth.classList.toggle('danger',injured&&hero.hp*2<=hero.maxHP);
  }
  for(const [slot,f] of faces.entries()){
   const i=rows.findIndex(r=>r.slot===slot),row=rows[i],card=cards[i];
   const actor=slot?world?.pets?.['0:'+(slot-1)]:world?.player;
   const warning=slot&&row?window.petUI?.growthWarning?.(slot-1):'';
   const low=row&&Number.isInteger(row.hp)&&row.hp>0&&row.maxHP>0&&row.hp*3<=row.maxHP;
   const label=row?[card.name.textContent,card.state.textContent,card.hp.textContent,card.mp.textContent,
    card.xp.hidden?'':card.xp.textContent,card.xp.hidden?'':card.card.title,warning,low?'生命偏低':''].filter(Boolean).join(' · '):'空出战槽 '+slot;
   const key=[label,row?.chosen,actor?.type,actor?.generation,actor?.resource,actor?.record91,actor?.variant,window.gameplay?.coreIcons?.ready].join('|');
   if(key===f.key)continue;
   f.key=key;f.generation=slot?actor?.generation:0;f.chosen=!!row?.chosen;
   const b=f.button;
   b.disabled=!row;b.title=label;b.setAttribute('aria-label',label);
   b.setAttribute('aria-pressed',String(!!row?.chosen));
   f.lv.textContent=row?'Lv.'+row.level:'';
   const signal=!row?'':row.state==='死亡'?'死亡':row.hp==='?'||row.mp==='?'?'同步中':
    warning?'属性回落':low?'低血量':row.state==='待命'?'':row.state;
   f.state.textContent=signal;
   f.state.hidden=!signal;
   b.classList.toggle('urgent',!!row&&(row.hp===0||row.state==='死亡'||!!warning||low));
   if(warning&&f.warning!==warning)message('宠物 '+slot+' · '+warning,'damage');
   f.warning=warning;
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
  button.title=({commu:'社交 · 聊天、好友、队伍和交易',store:'城镇商店 · 需与商人交互'})[button.dataset.nativeMenu]||button.textContent;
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
  if(name==='online'&&window.worldPreview?.live.ready)return;
  const labels={online:'正在准备场景和角色',login:'正在验证登录',characters:'正在读取角色列表',entering:'正在等待地图服入图数据',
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
  // A transport notification can arrive just after the scene became ready.
  if(name==='online'&&game&&window.worldPreview?.live.ready&&main.dataset.gamePhase==='ready')return;
  main.dataset.gamePhase=name;
  cancelAim();
  const active=name==='ready';
  if(active!==game&&(active||['selecting','offline','failed'].includes(name))){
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
  if(!active){hover(null);gains.length=0;lastCast=null;shown=pressed=null;card.hidden=true}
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
 const card=$('field-cast'),commit=$('field-cast-confirm');
 let shown=null,pressed=null,lastCast=null;
 function castChanged(){
  const skill=window.fireballUI,preview=skill?.preview;
  const active=game&&window.worldPreview?.live.ready;
  const op=skill?.operation,flight=skill?.flight;
  if(active&&flight&&!op)lastCast={epoch:flight.epoch,id:flight.request_id,status:'sending'};
  if(active&&op&&lastCast&&op.epoch===lastCast.epoch&&lastCast.id===op.request_id&&
     lastCast.status!==op.status&&!op.prior_session){
   lastCast.status=op.status;message(skill.describe(op),'damage');
  }
  const next=active&&preview&&skill.previewValid()?preview:null;
  if(shown!==next){
   if(shown&&!next&&!flight&&active&&skill.note)message(skill.note,'damage');
   shown=next;pressed=null;card.hidden=!next;
   if(next)$('field-cast-name').textContent=next.name+' · '+next.cost+' MP'+(next.movingTarget?' · 移动中':'');
  }
  if(next)commit.disabled=$('fireball-confirm').disabled;
 }
 new MutationObserver(castChanged).observe($('fireball-status'),{childList:true});
 commit.onpointerdown=e=>{pressed=e.button===0?shown:null};
 commit.onpointercancel=()=>{pressed=null};
 window.addEventListener('blur',()=>{pressed=null});
 commit.onclick=e=>{
  const valid=(e.detail===0||pressed===shown)&&!e.shiftKey&&!e.metaKey&&!e.altKey&&!e.ctrlKey;
  pressed=null;
  if(valid&&shown&&shown===window.fireballUI.preview&&window.fireballUI.previewValid()&&
     !document.hidden&&document.hasFocus())$('fireball-confirm').click();
 };
 $('field-cast-cancel').onclick=()=>{
  if(shown&&shown===window.fireballUI.preview)$('fireball-cancel').click();
 };
 $('field-stop').onclick=()=>{
  if(!$('battle-stop').disabled)$('battle-stop').click();
  else if(window.combatApproachUI?.cancel())message('已取消后续追击。当前移动段仍由服务器处理。','battle-status');
 };
 const log=$('field-log');
 const quiet=new Set([
  '请等待当前操作完成或同步未确认结果。','等待完整入图同步。','聊天暂不可用，等待当前会话同步。',
  '本段移动已结束（位置以服务器为准）。','移动请求已发送，等待真实服务器确认。'
 ]);
 function message(text,kind){
  if(!text||kind!=='gain'&&log.lastElementChild?.textContent===text)return;
  // Keep transient panel gates and routine movement packets in their own
  // controls. Never filter chat, damage, receipts or a shortened path.
  if(kind!=='whisper'&&(quiet.has(text)||kind==='status'&&/^收到服务器 (?:角色|宠物 [123]) 移动确认 · 目标 /.test(text)))return;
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
 function equipmentFeedback(text){if(game)message(text,'equipment-status')}
 for(const id of ['battle-status','status','npc-status','drop-recovery','battle-no-hit','chat-status','daily-route-status']){
  watch(id,text=>{if(game)message(text,id)});
 }
 watch('combat-log',text=>{if(game)message(text.split('\n').at(-1),'damage')});
 watch('chat-messages',()=>{
  const latest=$('chat-messages').lastElementChild;
  if(!latest)for(const row of log.querySelectorAll('li.whisper'))row.remove();
  else if(game)message(latest.textContent,'whisper');
 });
 const target=$('field-target'),stop=$('battle-stop'),reselect=$('field-reselect');
 const recovery=$('field-recovery'),drop=$('field-drop'),position=$('field-position');
 function recoveryControl(button,id,context){
  let down;
  const reset=()=>{down=null};
  button.onpointerdown=e=>{down=e.isPrimary&&e.button===0?{value:context(),label:button.textContent}:null};
  button.onpointercancel=reset;
  window.addEventListener('blur',reset);
  document.addEventListener('visibilitychange',reset);
  button.onclick=e=>{
   const current=context(),source=$(id),pressed=down;reset();
   if(!current||document.hidden||!document.hasFocus()||button.hidden||recovery.hidden||
      e.detail>1||e.detail===1&&(current!==pressed?.value||button.textContent!==pressed?.label)||
      !source||source.disabled||source.hidden||
      button.textContent!==source.textContent)return;
   source.click();
  };
 }
 recoveryControl(reselect,'drop-reselect',()=>window.gameplay?.dropHintState()?.candidate);
 recoveryControl(position,'battle-position',()=>window.worldPreview?.live.motion.get(0));
 const paintRecovery=()=>{
  const valid=window.gameplay?.world?.entities?.[window.gameplay.selected];
  target.hidden=!valid;
  if(valid){
   const text=$('target-health').textContent;
   if(target.textContent!==text)target.textContent=text;
   target.style.setProperty('--target-hp',$('target-health').style.getPropertyValue('--target-hp'));
  }
  const source=$('drop-reselect');
  if(source){
   const text=$('drop-recovery').textContent;
   if(drop.textContent!==text)drop.textContent=text;
   reselect.hidden=source.hidden;
   if(!source.hidden&&reselect.textContent!==source.textContent)reselect.textContent=source.textContent;
   const sync=$('battle-position'),live=window.worldPreview?.live;
   // An idle sprite can still have two different server coordinates.
   // Offer the existing explicit check while inspecting gear or spells.
   const needsStillness=!$('bag-panel').hidden||!$('skills-panel').hidden;
   position.hidden=!!text||!sync||sync.hidden||sync.disabled||!live?.ready||
    (!live.motion.get(0)?.position_requires_resync&&!needsStillness);
   if(!position.hidden){
    if(position.textContent!==sync.textContent)position.textContent=sync.textContent;
    position.title=sync.title;
   }
   recovery.hidden=!text&&position.hidden;
  }
  $('field-stop').hidden=stop.disabled&&!window.combatApproachUI?.intent;
 };
 const recoveryObserver=new MutationObserver(paintRecovery);
 recoveryObserver.observe($('battle-panel'),{childList:true,subtree:true,attributes:true,attributeFilter:['disabled','hidden']});
 for(const panel of ['bag-panel','skills-panel'])recoveryObserver.observe($(panel),{attributes:true,attributeFilter:['hidden']});
 const draft=$('field-draft'),text=$('chat-text');
 const mirror=()=>{
  if(draft.value!==text.value)draft.value=text.value;
  if(draft.disabled!==text.disabled)draft.disabled=text.disabled;
 };
 new MutationObserver(mirror).observe(text,{attributes:true,attributeFilter:['disabled']});
 text.addEventListener('input',mirror);$('chat-clear').addEventListener('click',mirror);
 draft.addEventListener('input',()=>{text.value=draft.value;text.dispatchEvent(new Event('input'))});
 function chat(){open('chat-panel');window.socialUI?.show('chat');$(window.chatUI?.channel==='whisper'?'chat-recipient':'chat-text').focus({preventScroll:true})}
 $('field-whisper').onclick=chat;
 document.addEventListener('keydown',e=>{
  if(!game||!desktop.matches||!window.worldPreview?.live.ready||e.defaultPrevented||
     e.key!=='Enter'||e.isComposing||e.keyCode===229||e.repeat||e.shiftKey||e.altKey||e.ctrlKey||e.metaKey||
     ![$('world'),document.body].includes(e.target)||draft.disabled||$('world-map-panel').open)return;
  e.preventDefault();draft.focus({preventScroll:true});
 });
 draft.onkeydown=e=>{
  e.stopPropagation();if(e.isComposing||e.keyCode===229||e.repeat||window.chatUI?.composing)return;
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

 // Retain coordinates only. A stationary pointer can acquire or lose a
 // target when the camera pans or the server moves an actor.
 let cursor=null;
 function refreshHover(camera){
  if(!cursor||performance.now()<cursor.next)return;
  if(document.elementFromPoint(cursor.clientX,cursor.clientY)!==$('world'))return hover(null);
  hover(cursor,cursor.x+camera.x,cursor.y+camera.y,cursor);
 }
 window.addEventListener('resize',()=>hover(null));
 function hover(event,x,y,point){
  cursor=event&&point&&game?{clientX:event.clientX,clientY:event.clientY,x:point.x,y:point.y,next:performance.now()+100}:null;
  const box=$('field-hover'),canvas=$('world');
  const npc=event&&game&&window.npcUI?.hitAt(x,y);
  const entity=event&&game&&window.gameplay?.sceneHit(x,y);
  const hit=npc||entity;
  const kind=!hit?'':npc?'npc':hit.kind===4?'monster':'drop';
  if(canvas.dataset.hover!==kind)canvas.dataset.hover=kind;
  if(!hit){if(!box.hidden)box.hidden=true;return}
  const overlap=npc?entity||!window.npcUI.hitAt(x,y,true):!window.gameplay.sceneHit(x,y,true);
  let label=npc?window.NPC_ASSETS?.['npc:'+hit.resource]?.name||'NPC':
   kind==='monster'?window.gameplay.name(hit.resource)+' · Lv.'+(hit.level??'?'):window.gameplay.itemName(hit);
  if(overlap)label+=' · 目标重叠，仅选择';
  if(!box.hidden&&box.textContent===label&&point?.next)return;
  if(box.textContent!==label)box.textContent=label;
  box.hidden=false;
  box.style.left=Math.max(0,Math.min(event.clientX+15,innerWidth-box.offsetWidth-5))+'px';
  box.style.top=Math.max(0,event.clientY-32)+'px';
 }
 const gains=[];
 function growth(previous,current){
  if(!game||!window.worldPreview?.live.ready)return;
  const amount=value=>typeof value==='string'&&/^(0|[1-9][0-9]{0,19})$/.test(value)?BigInt(value):null;
  const old=amount(previous.experience),xp=amount(current.experience);
  let text;
  if(old!==null&&xp!==null&&xp>old)text='经验 +'+(xp-old);
  else if(Number.isInteger(previous.level)&&current.level>previous.level)text='升级！ Lv.'+current.level;
  if(!text)return;
  message(text,'gain');
  gains.push({text,at:performance.now()});if(gains.length>4)gains.shift();
 }
 function drawParty(ctx,sim,camera,world,foreground){
  if(!game||!world||!window.worldPreview?.live.ready)return;
  if(foreground&&aim)placeRecipients();
  ctx.save();
  if(!foreground){
   for(const actor of [sim.player,...sim.pets]){
    const face=faces[actor.serverSlot];
    if(!face||actor!==sim.player&&actor.generation!==face.generation)continue;
    const x=Math.round(actor.pos.x-camera.x),y=Math.round(actor.pos.y-camera.y);
    ctx.beginPath();ctx.ellipse(x,y,17,7,0,0,2*Math.PI);ctx.fillStyle='#1c1a2266';ctx.fill();
    if(!face.chosen)continue;
    ctx.beginPath();ctx.ellipse(x,y,actor===sim.player?27:21,actor===sim.player?12:9,0,0,2*Math.PI);
    ctx.strokeStyle='#196c44';ctx.lineWidth=3;ctx.stroke();
    ctx.strokeStyle='#a9ff5c';ctx.lineWidth=1.5;ctx.stroke();
   }
  }else{
   const x=Math.round(sim.player.pos.x-camera.x),y=Math.round(sim.player.pos.y-camera.y);
   ctx.textAlign='center';ctx.lineJoin='round';ctx.lineWidth=3;ctx.strokeStyle='#291828';
   const label=(s,dy,color)=>{ctx.fillStyle=color;ctx.strokeText(s,x,y+dy);ctx.fillText(s,x,y+dy)};
   ctx.font='bold 12px system-ui';
   if(world.player.name)label(world.player.name,-77,'#ff83c7');
   const now=performance.now();
   while(gains.length&&now-gains[0].at>1550)gains.shift();
   ctx.font='bold 16px system-ui';
   gains.forEach((g,i)=>label(g.text,-100-(gains.length-i-1)*19-Math.round((now-g.at)/35),'#fff17a'));
  }
  ctx.restore();
 }
 // The ten technique values are independent of battle skill points. No
 // percentage can be inferred without an actual, still-bound recipe quote.
 function techniques(outcome){
  if($('technique-panel').hidden)return;
  if(typeof outcome==='boolean'){
   $('technique-ranks').hidden=outcome;$('technique-outcome').hidden=!outcome;
   $('technique-first').setAttribute('aria-pressed',String(!outcome));
   $('technique-second').setAttribute('aria-pressed',String(outcome));
  }
  const view=window.worldPreview,ui=window.petSynthesisUI;
  const w=view?.live?.ready&&view.liveWorld===ui?.world?view.liveWorld:null;
  const rows=w?.synthesis_techniques;
  const valid=w?.synthesis_techniques_complete===true&&Array.isArray(rows)&&rows.length===10&&
   Array.from(rows).every(v=>Number.isInteger(v)&&v>=0&&v<=65535);
  const body=$('technique-values'),key=valid?rows.join(','):'unknown';
  if(body.dataset.values!==key){
   body.dataset.values=key;body.replaceChildren();
   for(let i=0;i<10;i++){
    const tr=body.insertRow();
    tr.insertCell().textContent='合成等级 '+(i+1);
    tr.insertCell().textContent=valid?rows[i]:'待同步';
   }
  }
  $('technique-query').textContent=w?ui.resultText()||'请先到合成师处查询两只宠物的配方。':'等待入图同步';
  $('technique-receipt').textContent=w?ui.operationText()||'尚无可核对的合成记录。':'等待入图同步';
 }
 $('technique-first').onclick=()=>techniques(false);
 $('technique-second').onclick=()=>techniques(true);
 new MutationObserver(()=>techniques()).observe($('pet-synthesis-status'),{childList:true});
 window.Experience={aimFireball,takeSpell,aimMedicine,canAimMedicine:canAim,phase,projectParty,quickbar,hover,refreshHover,growth,drawParty,techniques,equipmentFeedback};
})();
