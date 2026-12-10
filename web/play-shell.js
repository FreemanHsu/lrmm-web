/* Local presentation only. Original UI modules own all selections and requests. */
(function(){
 'use strict';
 const $=id=>document.getElementById(id);
 const buttons=new Map();
 function show(id,visible,focus=false){
  const panel=$(id),button=buttons.get(id);
  if(!panel||!button)return;
  panel.hidden=!visible;
  if(id==='world-map-panel'){
   if(visible&&!panel.open){panel.showModal();document.dispatchEvent(new Event('world-map-open'));}
   else if(!visible&&panel.open)panel.close();
  }
  if(id==='bag-panel'){if(visible)window.inventoryDragUI?.paint();else{window.inventoryDragUI?.close();window.petStatItemUI?.close();window.dyeItemUI?.cancel();window.returnScrollUI?.cancel();window.equipmentEnchantUI?.close()}}
  if(id==='pets-panel'){if(visible)window.petUI?.paintPocketDrag();else window.petUI?.closePocketDrag()}
  button.setAttribute('aria-expanded',String(visible));
  if(focus){
   const target=visible?panel:button;
   target.focus({preventScroll:true});
   target.scrollIntoView({block:'nearest'});
  }
 }
 for(const button of document.querySelectorAll('[data-panel-target]')){
  const id=button.dataset.panelTarget;buttons.set(id,button);
  button.addEventListener('click',()=>{
   const visible=$(id).hidden;show(id,visible,true);
   $('panel-notice').textContent=visible?'':'面板已收起；已发送的操作没有撤销。请重新打开相应面板查看服务器结果。';
  });
 }
 for(const button of document.querySelectorAll('[data-panel-close]')){
  button.addEventListener('click',()=>{
   show(button.dataset.panelClose,false,true);
   $('panel-notice').textContent='面板已收起；已发送的操作没有撤销。请重新打开相应面板查看服务器结果。';
  });
 }
 // Original help shortcuts; only visibility changes, never an operation or request.
 const panelKeys=new Map([['y','role-panel'],['u','bag-panel'],['t','pets-panel'],['m','world-map-panel']]);
 // The map is a local modal: keep game shortcuts out while preserving native
 // Tab, button activation and Escape. Escape is a web accessibility affordance.
 document.addEventListener('keydown',event=>{
  if(!$('world-map-panel')?.open)return;
  const target=event.target;
  const mapKey=String(event.key).toLowerCase()==='m'&&!event.repeat&&!event.isComposing&&!event.ctrlKey&&!event.altKey&&!event.metaKey&&!target?.isContentEditable&&!['INPUT','TEXTAREA','SELECT'].includes(target?.tagName);
  if(!mapKey)event.stopImmediatePropagation();
 },true);
 $('world-map-panel')?.addEventListener('cancel',event=>{
  event.preventDefault();show('world-map-panel',false,true);
 });
 document.addEventListener('keydown',event=>{
  const target=event.target;
  if(event.defaultPrevented||event.repeat||event.isComposing||event.ctrlKey||event.altKey||event.metaKey||target?.isContentEditable||['INPUT','TEXTAREA','SELECT'].includes(target?.tagName))return;
  const id=panelKeys.get(String(event.key).toLowerCase());
  if(!id||!buttons.has(id))return;
  event.preventDefault();show(id,$(id).hidden,true);
  $('panel-notice').textContent=$(id).hidden?'面板已收起；已发送的操作没有撤销。请重新打开相应面板查看服务器结果。':'';
 });
 // Reveal newly opened nested dialogs without taking ownership of their state.
 for(const [child,parent] of [['npc-dialog','npc-panel'],['starter-reward-preview','starter-reward-panel']]){
  let hidden=$(child).hidden;
  new MutationObserver(()=>{
   const next=$(child).hidden;
   if(hidden&&!next)show(parent,true,true);
   hidden=next;
  }).observe($(child),{attributes:true,attributeFilter:['hidden']});
 }
 // A map NPC click only selects it. Expose the existing explicit dialogue button.
 new MutationObserver(()=>{
  const next=$('npc-status').textContent;
  if(next.startsWith('已选择NPC'))show('npc-panel',true,true);
 }).observe($('npc-status'),{childList:true,characterData:true,subtree:true});
 // SkillPanel retains its button and I shortcut; only bring an opened panel into view.
 let skillsHidden=$('skills-panel').hidden;
 new MutationObserver(()=>{
  const next=$('skills-panel').hidden;
  if(!skillsHidden&&next){window.petTargetUI?.cancel();window.petPositiveUI?.cancel();}
  if(skillsHidden&&!next){$('skills-panel').focus({preventScroll:true});$('skills-panel').scrollIntoView({block:'nearest'})}
  skillsHidden=next;
 }).observe($('skills-panel'),{attributes:true,attributeFilter:['hidden']});
})();
