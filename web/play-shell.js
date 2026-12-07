/* Local presentation only. Original UI modules own all selections and requests. */
(function(){
 'use strict';
 const $=id=>document.getElementById(id);
 const buttons=new Map();
 function show(id,visible,focus=false){
  const panel=$(id),button=buttons.get(id);
  if(!panel||!button)return;
  panel.hidden=!visible;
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
 // Original role shortcut; text entry and modified/repeated keys stay local.
 document.addEventListener('keydown',event=>{
  const target=event.target;
  if(event.defaultPrevented||event.repeat||event.isComposing||event.ctrlKey||event.altKey||event.metaKey||String(event.key).toLowerCase()!=='y'||target?.isContentEditable||['INPUT','TEXTAREA','SELECT'].includes(target?.tagName))return;
  if(!buttons.has('role-panel'))return;
  event.preventDefault();show('role-panel',$('role-panel').hidden,true);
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
  if(skillsHidden&&!next){$('skills-panel').focus({preventScroll:true});$('skills-panel').scrollIntoView({block:'nearest'})}
  skillsHidden=next;
 }).observe($('skills-panel'),{attributes:true,attributeFilter:['hidden']});
})();
