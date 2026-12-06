/* Read-only server skill state. This panel never sends a game command. */
(function(root){
'use strict';
class SkillPanel {
 constructor(){
  this.panel=document.getElementById('skills-panel');
  this.toggle=document.getElementById('skills-toggle');
  this.toggle.onclick=()=>this.open(this.panel.hidden);
  document.addEventListener('keydown',e=>{
   if(e.key.toLowerCase()!=='i'||e.repeat||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;
   if(e.target?.closest?.('input,textarea,select,[contenteditable]:not([contenteditable="false"])'))return;
   e.preventDefault();this.open(this.panel.hidden);
  });
 }
 open(show){this.panel.hidden=!show;this.toggle.setAttribute('aria-expanded',String(show))}
 paint(world,ready){
  const complete=!!ready&&world?.skills_snapshot_complete===true;
  const rows=complete?world.skills:[],points=complete?world.skill_points:null;
  const stats=ready?world?.player?.stats:null;
  document.getElementById('skills-status').textContent=complete?(rows.length?`已同步 ${rows.length} 项角色技能`:'服务器已确认当前没有角色技能'):'等待服务器完整同步技能';
  document.getElementById('skills-points').textContent=complete?`可用技能点 ${points}`:'可用技能点 —';
  document.getElementById('skills-mp').textContent=stats&&Number.isInteger(stats[11])?`角色 MP ${stats[11]}`:'角色 MP —';
  const signature=JSON.stringify([complete,rows]);if(signature===this.signature)return;this.signature=signature;
  const nodes=rows.map(row=>{
   const catalog=root.SkillCatalog?.entries?.[row.skill];
   const node=document.createElement('details'),name=document.createElement('summary'),description=document.createElement('p');
   node.dataset.skill=String(row.skill);
   name.textContent=`${catalog?.name||'技能 '+row.skill} · 等级 ${row.level} · 已投入 ${row.allocated_sp} 点`;
   description.textContent=catalog?.description||'此技能的原版说明尚未收录。';
   node.append(name,description);return node;
  });
  document.getElementById('skills-list').replaceChildren(...nodes);
 }
}
root.SkillPanel=SkillPanel;
})(window);
