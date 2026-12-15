/* Manual one-segment approach and a bounded approach to one clicked monster.
 * All movement, stop and attack requests use the original dispatch gates. */
(function(root){
 'use strict';
 const OPTIONS=Object.freeze({route:'native',maxSteps:6,maxNativeSteps:8});
 const cell=v=>Array.isArray(v)&&v.length===2&&v.every(n=>Number.isInteger(n)&&n>=0&&n<=255);
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const distance=(a,b)=>Math.max(Math.abs(a.x-b[0]),Math.abs(a.y-b[1]));
 const wait=()=>new Promise(resolve=>setTimeout(resolve,60));
 // Mirror the interior walk checks used for the recorded fireball routes.
 // A visually finished segment and the last reported origin can differ.
 function interior(v,plan){
  const {live,sim,nav}=v,current=live.collision?.current,bytes=current?.metadata;
  if(live.collision?.status!=='active'||current?.projection?.epoch!==live.epoch||
     current.projection.entry_generation!==live.entryGeneration||bytes?.byteLength!==131072)return false;
  const meta=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  const safe=p=>cell([p.x,p.y])&&meta.getUint16(2*(p.x*256+p.y),true)<100;
  return plan.actors.length>0&&plan.actors.every(({slot,generation,target})=>{
   const a=[sim.player,...sim.pets].find(a=>a.serverSlot===slot),m=live.motion.get(slot);
   if(a?.generation!==generation||m?.generation!==generation||!cell(m.cell)||!cell(target))return false;
   const to={x:target[0],y:target[1]},channel=slot?1:0;
   const ok=(from,limit)=>{
    const route=nav.findNative(from,to,channel);
    return route.status==='ok'&&route.path.length<=limit&&route.path.every(safe);
   };
   return ok(a.cell,17)&&ok({x:m.cell[0],y:m.cell[1]},49);
  });
 }
 class CombatApproachUI {
  constructor(view,{document:doc=root.document,game=()=>root.gameplay,selection=()=>root.memberSelectionUI?.snapshot()}={}){
   this.v=view;this.doc=doc;this.game=game;this.selection=selection;
   this.button=doc.getElementById('battle-approach');
   this.intent=null;
   const cancel=()=>this.cancel();
   root.addEventListener?.('blur',cancel);root.addEventListener?.('pagehide',cancel);
   doc.addEventListener?.('visibilitychange',cancel);
   doc.addEventListener?.('world-map-open',cancel);
   doc.getElementById('direct-scene')?.addEventListener?.('change',cancel);
   this.button.onclick=()=>this.approach();this.paint();
  }
  cancel(){
   if(!this.intent)return false;
   this.intent=null;
   return true;
  }
  observePickup(){
   const c=this.intent;
   if(c?.afterPickup&&!['pending','confirmed'].includes(c.g.pickupProgress(c.afterPickup)))this.cancel();
  }
  identityCurrent(c){
   const {g,w,key,s}=c,{live,sim}=this.v,e=w.entities[key];
   return this.intent===c&&!this.doc.hidden&&live.ready&&live.epoch===c.epoch&&live.generation===c.stream&&
    live.entryGeneration===s.entry_generation&&g.world===w&&this.game()===g&&w.map===c.map&&
    g.selected===key&&g.generation===c.revision&&w.player.entity_id===c.owner&&w.player.hp>0&&w.player.status!==1&&
    !g.busy&&!g.attackUncertain&&!g.attackFlight&&!g.statItemBusy&&!g.targetReplaced&&
    !root.fireballUI?.busy&&!root.npcUI?.busy&&!root.npcUI?.flow?.pending&&!root.npcUI?.flow?.uncertain&&
    e?.key===key&&e.kind===4&&e.hp>0&&e.status!==1&&e.resource===c.resource&&e.entry_generation===c.entry&&
    cell(e.cell)&&cell(e.target??e.cell)&&same(this.selection(),s)&&
    c.actors.every((a,i)=>a&&[sim.player,...sim.pets].includes(a)&&a.generation===s.actors[i].generation&&a.serverSlot===s.actors[i].slot)&&
    performance.now()<c.until;
  }
  current(c){return this.identityCurrent(c)&&!c.g.pickupLock()}
  next(c,goal){
   const {v}=this,a=c.actors[0],channel=a.serverSlot?1:0;
   const to={x:goal[0],y:goal[1]},route=v.nav.find(a.cell,to,channel);
   if(route.status!=='ok')return null;
   // The exact partial-group formation cannot itself be shortened. Pick a
   // shorter waypoint before asking the same movement planner to validate it.
   for(let i=Math.min(OPTIONS.maxSteps,route.path.length-2);i>0;i--){
    const waypoint=route.path[i],plan=v.planSelectedMove(waypoint,c.s,OPTIONS);
    if(plan.status==='ok'&&plan.path.length>1&&interior(v,plan)&&
       !c.visited.has(JSON.stringify(plan.target)))return {waypoint,plan};
   }
   return null;
  }
  async engage(){
   this.cancel();
   const {v}=this,{live,sim}=v,g=this.game(),w=g?.world,key=g?.selected,e=w?.entities[key],s=this.selection();
   if(!e||!s?.actors?.length||s.mode==='none'||s.epoch!==live.epoch||
      !Number.isSafeInteger(e.entry_generation)||e.entry_generation<1||!Number.isSafeInteger(e.resource)||e.resource<1){
    g?.note('请先选择参战成员和存活的怪物。');return;
   }
   const actors=s.actors.map(m=>[sim.player,...sim.pets].find(a=>a.serverSlot===m.slot&&a.generation===m.generation));
   const original=w.combat.target,originalIdentity=g.activeIdentity&&{...g.activeIdentity};
   const c=this.intent={g,w,key,s:structuredClone(s),actors,map:w.map,owner:w.player.entity_id,revision:g.generation,
    resource:e.resource,entry:e.entry_generation,epoch:live.epoch,stream:live.generation,until:performance.now()+15000,
    visited:new Set([JSON.stringify(actors[0]?.cell)])};
   const ready=()=>!live.movingPost&&!live.pending.size&&!live.movementUncertain;
   const check=()=>{
    if(!this.current(c)||live.movementUncertain&&!live.movingPost)throw Error('追击已取消，请核对目标、成员与连接状态。');
   };
   try{
    // A player can click one specific monster just after the pickup POST
    // returns pending. Wait briefly for that exact operation. No commands
    // (including approach and stop) are allowed while the lock is present.
    if(!original&&ready()&&g.pickupProgress(g.localPickupRequest)==='pending'){
     c.afterPickup=g.localPickupRequest;
     const deadline=performance.now()+1800,pending=live.pending;
     g.note('正在等待拾取确认。确认后将接近所点的怪物，点地面可取消。');
     for(;;){
      if(!this.identityCurrent(c)||!ready()||live.pending!==pending||w.combat.target||g.fighting.size)return;
      const status=g.pickupProgress(c.afterPickup);
      if(!['pending','confirmed'].includes(status))return;
      if(performance.now()>=deadline){g.note('拾取仍待核对，已取消追击。');return}
      if(status==='confirmed'&&!g.pickupLock())break;
      await wait();
     }
    }
    check();
    const pending=live.pending;
    while(!ready()){
     await wait();check();
     if(live.pending!==pending)return;
    }
    if(w.combat.target!==original||original&&!same(originalIdentity,g.activeIdentity))return;
    if(original&&original!==key){
     const serial=g.stopSerial,active=w.entities[original];
     if(this.doc.getElementById('battle-stop').disabled||!active||g.activeIdentity?.key!==original||
        g.activeIdentity.resource!==active.resource||g.activeIdentity.entry!==active.entry_generation){
      g.note('请先核对当前战斗并停止攻击，再换目标。');return;
     }
     // Stop once. Neither a target disappearance nor a transport ACK
     // alone is sufficient to dispatch the second command.
     c.revision++;
     if(!await g.stopAttack(true))return;
     check();
     const deadline=performance.now()+2500;
     while(g.stopSerial===serial){
      if(!ready()||w.combat.target&&w.combat.target!==original)return;
      if(performance.now()>=deadline){g.note('尚未收到全队停攻状态，已取消换怪。');return}
      await wait();check();
     }
     if(!ready()||w.combat.target||g.fighting.size||g.stopSerial!==serial+1)return;
    }
    for(let count=0;count<=5;count++){
     check();
     if(!ready()||this.doc.getElementById('battle-attack').disabled)return;
     const target=w.entities[key],goal=target.target??target.cell;
     // Close-range pursuit belongs to the map server. This threshold only
     // determines when to stop planning local approach segments.
     if(w.combat.target===key||distance(actors[0].cell,goal)<=4){
      this.intent=null;this.doc.getElementById('battle-attack').click();return;
     }
     if(count===5)break;
     const next=this.next(c,goal);
     if(!next)break;
     const validate=plan=>this.current(c)&&ready()&&!w.combat.target&&!g.fighting.size&&
      same(goal,w.entities[key].target??w.entities[key].cell)&&same(plan.actors,next.plan.actors)&&interior(v,plan);
     if(!validate(next.plan))return;
     const sent=v.command(next.waypoint,OPTIONS,c.s,validate);
     if(sent.status!=='ok')break;
     c.visited.add(JSON.stringify(sent.target));
     g.note('正在接近'+g.name(e.resource)+'，点击地面或停止攻击可取消追击。');
     const token=live.pending;
     let progress;
     do{
      await wait();check();
      if(live.pending!==token||w.combat.target||g.fighting.size)return;
      progress=v.moveProgress();
     }while(progress==='pending'||progress==='moving'||progress==='reached'&&!ready());
     if(progress!=='reached')break;
    }
    g.note('追击受阻或目标过远，已停止接近。请改点地面绕行。');
   }catch(error){
    if(this.intent===c&&g.world===w&&g.generation===c.revision&&!g.attackUncertain)g.note(error.message);
   }finally{if(this.intent===c)this.cancel()}
  }
  context(){
   const g=this.game(),w=g?.world,s=this.selection(),e=w?.entities?.[g?.selected];
   if(!g||!w||!this.v.live.ready||g.busy||g.attackFlight||g.attackUncertain||this.v.live.pending.size||
      this.v.live.movingPost||this.v.live.movementUncertain||
      this.doc.getElementById('battle-attack').disabled||!e||e.kind!==4||e.status===1||!(e.hp>0)||
      !Number.isSafeInteger(e.resource)||!Number.isSafeInteger(e.entry_generation)||e.entry_generation<1||
      !s||s.mode==='none'||s.epoch!==this.v.live.epoch||!Number.isSafeInteger(s.entry_generation)||
      s.entry_generation!==this.v.live.entryGeneration||!Array.isArray(s.actors)||!s.actors.length)return null;
   const actors=[this.v.sim.player,...this.v.sim.pets];
   if(s.actors.some(m=>{const a=actors.find(a=>a.serverSlot===m.slot&&a.generation===m.generation);return !a||a.route.length||a.segment}))return null;
   const goal=e.target??e.cell;if(!cell(goal)||!cell(e.cell))return null;
   return {g,w,s:structuredClone(s),key:g.selected,resource:e.resource,entry:e.entry_generation,cell:[...e.cell],goal:[...goal],epoch:this.v.live.epoch,stream:this.v.live.generation};
  }
  paint(){this.button.disabled=!this.context()}
  approach(){
   this.cancel();
   const c=this.context(),g=this.game();
   if(!c){g?.note('请先选择当前怪物和移动成员，并等待当前操作结果。');this.paint();return}
   const goal={x:c.goal[0],y:c.goal[1]},plan=this.v.planSelectedMove(goal,c.s,OPTIONS);
   if(plan.status!=='ok'||plan.path.length<2){g.note('当前目标没有可达的安全下一段；未发送移动，请重新选择目标或路线。');return}
   // Planning cannot grant permission for a later identity, selection or position.
   const current=()=>{
    const now=this.context();
    return now&&now.g===c.g&&now.w===c.w&&now.epoch===c.epoch&&now.stream===c.stream&&now.key===c.key&&
     now.resource===c.resource&&now.entry===c.entry&&same(now.cell,c.cell)&&same(now.goal,c.goal)&&same(now.s,c.s);
   };
   if(!current()){
    g.note('目标或成员已变化；未发送移动，请重新选择。');this.paint();return;
   }
   // The near end of a shortened path can land on an exit even if the
   // selected monster stands on ordinary ground. Check every moving member.
   if(!interior(this.v,plan)){
    g.note('接近路线可能经过出口或位置尚未确认，未发送移动。请核对位置或另选目标。');return;
   }
   const validate=next=>current()&&same(next.actors,plan.actors)&&interior(this.v,next);
   const result=this.v.command(goal,OPTIONS,c.s,validate);
   g.note(result.status==='ok'?'已请求向当前目标移动一段；到达后可继续接近、普通攻击或另选目标。不会自动攻击。':'当前路径不可用；未开始接近，请重新选择路线。');
   this.paint();return result;
  }
 }
 root.CombatApproachUI=CombatApproachUI;
 if(typeof module==='object'&&module.exports)module.exports=CombatApproachUI;
})(typeof window==='object'?window:globalThis);
