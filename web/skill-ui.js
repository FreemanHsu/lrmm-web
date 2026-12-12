/* Read-only server skill state. This panel never sends a game command. */
(function(root){
'use strict';
class SkillPanel {
 // Cosmetic only. The original character art is indexed by skill ID, never by
 // level, sprite name, quickslot position or translated text.
 static paintIcon(node,id){
  if(!node?.style?.setProperty)return;
  const valid=Number.isInteger(id)&&id>=1&&id<=31&&root.SkillCatalog?.entries?.[id]?.scope==='character';
  if(!valid){
   if(node.dataset.heroIcon){delete node.dataset.heroIcon;node.style.removeProperty('--skill-index')}
   return;
  }
  if(node.dataset.heroIcon===String(id))return;
  node.dataset.heroIcon=String(id);
  node.style.setProperty('--skill-index',String(id-1));
 }
 static canCast(world,ready,busy=false){
  const p=world?.player,s=p?.stats;
  return !!ready&&!busy&&world?.skill_operation?.status!=='pending'&&world?.skills_snapshot_complete===true&&Array.isArray(world.skills)&&world.skills.some(r=>r.skill===6&&r.level===5)&&
   Array.isArray(s)&&s.length===14&&[10,11,12,13].every(i=>Number.isInteger(s[i])&&s[i]>=0&&s[i]<=65535)&&s[10]>0&&s[10]<=s[12]&&s[11]>=70&&s[11]<=s[13]&&p.hp===s[10]&&p.max_hp===s[12]&&p.status!==1;
 }
 constructor({onCast=()=>{},onClose=()=>{},onSelectionChange=()=>{}}={}){
  this.selected=false;this.onCast=onCast;this.onClose=onClose;this.onSelectionChange=onSelectionChange;
  this.panel=document.getElementById('skills-panel');
  this.toggle=document.getElementById('skills-toggle');
  this.toggle.onclick=()=>this.open(this.panel.hidden);
  document.getElementById('skill-self-select').onclick=()=>this.selectSelf();
  document.getElementById('skill-self-cancel').onclick=()=>{this.selected=false;this.note('已取消选择，未发送施放请求。');this.paint(this.world,this.ready,this.busy);this.onSelectionChange()};
  document.getElementById('skill-self-cast').onclick=()=>{if(this.selected&&!document.getElementById('skill-self-cast').disabled){this.selected=false;this.note('满HP施放仍会消耗MP；发送后不能撤销。');this.onCast()}};
  document.addEventListener('keydown',e=>{
   // The shell binds the selected layout to the button, including I for bag.
   // Keep the standalone panel's default only when no shell has claimed it.
   if(this.toggle.hasAttribute?.('aria-keyshortcuts')||e.defaultPrevented||e.keyCode===229)return;
   if(e.key.toLowerCase()!=='i'||e.repeat||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;
   if(e.target?.closest?.('input,textarea,select,[contenteditable]:not([contenteditable="false"])'))return;
   e.preventDefault();this.open(this.panel.hidden);
  });
 }
 selectSelf(){if(!SkillPanel.canCast(this.world,this.ready,this.busy))return false;this.selected=true;this.note('已选择治愈自己；满HP仍消耗70 MP。点击施放发送，取消选择不会发送。');this.paint(this.world,this.ready,this.busy);this.onSelectionChange();return true}
 open(show){if(!show){this.selected=false;this.note('已取消未发送的技能选择；已发送的施放结果仍以服务器为准。');this.onClose();this.onSelectionChange()}this.panel.hidden=!show;this.toggle.setAttribute('aria-expanded',String(show))}
 note(message){document.getElementById('skill-self-note').textContent=message}
 paint(world,ready,busy=false){
  if(this.world!==world||!ready){this.selected=false;this.note('满HP施放仍会消耗MP。共享冷却由服务器判定。')}
  this.world=world;this.ready=ready;this.busy=busy;
  const complete=!!ready&&world?.skills_snapshot_complete===true;
  const rows=complete?world.skills:[],points=complete?world.skill_points:null;
  const stats=ready?world?.player?.stats:null;
  document.getElementById('skills-status').textContent=complete?(rows.length?`已同步 ${rows.length} 项角色技能`:'服务器已确认当前没有角色技能'):'等待服务器完整同步技能';
  document.getElementById('skills-points').textContent=complete?`可用技能点 ${points}`:'可用技能点 —';
  document.getElementById('skills-mp').textContent=stats&&Number.isInteger(stats[11])?`角色 MP ${stats[11]}`:'角色 MP —';
  const operation=world?.skill_operation?.kind==='self_heal'?world.skill_operation:null,pending=world?.skill_operation?.status==='pending';
  const messages={pending:'已发送治愈术，等待服务器生命值、MP和施放回复。',confirmed:'服务器已确认治愈术；HP与MP已同步。',rejected:'服务器拒绝施放；请检查当前状态后重选。',unconfirmed:'上次施放未完整确认；重新同步最新状态，不会自动重发。',conflict:'施放结果矛盾；重新同步最新状态，不会自动重发。'};
  const reasons={2:'MP不足',4:'共享冷却未结束',6:'当前状态不能施放'};
  document.getElementById('skill-operation-status').textContent=(operation?.prior_session?'上次施放：':'')+(messages[operation?.status]||'')+(operation?.status==='rejected'&&reasons[operation.raw_result]?`（${reasons[operation.raw_result]}）`:'');
  const enabled=SkillPanel.canCast(world,ready,busy);
  document.getElementById('skill-self-select').disabled=!enabled;
  document.getElementById('skill-self-cast').disabled=!enabled||!this.selected;
  document.getElementById('skill-self-cancel').disabled=!this.selected||pending;
  const signature=JSON.stringify([complete,rows]);if(signature===this.signature)return;this.signature=signature;
  const nodes=rows.map(row=>{
   const catalog=root.SkillCatalog?.entries?.[row.skill];
   const node=document.createElement('details'),name=document.createElement('summary'),description=document.createElement('p');
   node.dataset.skill=String(row.skill);
   if(Number.isInteger(row.level)&&row.level>0)SkillPanel.paintIcon(name,row.skill);
   name.textContent=`${catalog?.name||'技能 '+row.skill} · 等级 ${row.level} · 已投入 ${row.allocated_sp} 点`;
   description.textContent=catalog?.description||'此技能的原版说明尚未收录。';
   node.append(name,description);return node;
  });
  document.getElementById('skills-list').replaceChildren(...nodes);
 }
}
root.SkillPanel=SkillPanel;
})(window);
