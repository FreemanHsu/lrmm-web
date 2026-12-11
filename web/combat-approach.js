/* One ordinary selected-member movement segment; never sends an attack. */
(function(root){
 'use strict';
 const OPTIONS=Object.freeze({route:'native',maxSteps:6,maxNativeSteps:8});
 const cell=v=>Array.isArray(v)&&v.length===2&&v.every(n=>Number.isInteger(n)&&n>=0&&n<=255);
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 class CombatApproachUI {
  constructor(view,{document:doc=root.document,game=()=>root.gameplay,selection=()=>root.memberSelectionUI?.snapshot()}={}){
   this.v=view;this.doc=doc;this.game=game;this.selection=selection;
   this.button=doc.getElementById('battle-approach');
   this.button.onclick=()=>this.approach();this.paint();
  }
  context(){
   const g=this.game(),w=g?.world,s=this.selection(),e=w?.entities?.[g?.selected];
   if(!g||!w||!this.v.live.ready||g.busy||g.attackFlight||g.attackUncertain||this.v.live.pending.size||
      this.doc.getElementById('battle-attack').disabled||!e||e.kind!==4||e.status===1||!(e.hp>0)||
      !Number.isSafeInteger(e.resource)||!Number.isSafeInteger(e.entry_generation)||e.entry_generation<1||
      !s||s.mode==='none'||s.epoch!==this.v.live.epoch||!Array.isArray(s.actors)||!s.actors.length)return null;
   const actors=[this.v.sim.player,...this.v.sim.pets];
   if(s.actors.some(m=>{const a=actors.find(a=>a.serverSlot===m.slot&&a.generation===m.generation);return !a||a.route.length||a.segment}))return null;
   const goal=e.target??e.cell;if(!cell(goal)||!cell(e.cell))return null;
   return {g,w,s:structuredClone(s),key:g.selected,resource:e.resource,entry:e.entry_generation,cell:[...e.cell],goal:[...goal],epoch:this.v.live.epoch,stream:this.v.live.generation};
  }
  paint(){this.button.disabled=!this.context()}
  approach(){
   const c=this.context(),g=this.game();
   if(!c){g?.note('请先选择当前怪物和移动成员，并等待当前操作结果。');this.paint();return}
   const goal={x:c.goal[0],y:c.goal[1]},plan=this.v.planSelectedMove(goal,c.s,OPTIONS);
   if(plan.status!=='ok'||plan.path.length<2){g.note('当前目标没有可达的安全下一段；未发送移动，请重新选择目标或路线。');return}
   // Planning cannot grant permission for a later identity, selection or position.
   const now=this.context();
   if(!now||now.w!==c.w||now.epoch!==c.epoch||now.stream!==c.stream||now.key!==c.key||now.resource!==c.resource||now.entry!==c.entry||
      !same(now.cell,c.cell)||!same(now.goal,c.goal)||!same(now.s,c.s)){
    g.note('目标或成员已变化；未发送移动，请重新选择。');this.paint();return;
   }
   const result=this.v.commandSelected(goal,OPTIONS);
   g.note(result.status==='ok'?'已请求向当前目标移动一段；到达后可继续接近、普通攻击或另选目标。不会自动攻击。':'当前路径不可用；未开始接近，请重新选择路线。');
   this.paint();return result;
  }
 }
 root.CombatApproachUI=CombatApproachUI;
 if(typeof module==='object'&&module.exports)module.exports=CombatApproachUI;
})(typeof window==='object'?window:globalThis);
