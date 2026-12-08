/* Fixed confirmed owner skill 6/lv5 -> current own pet 2034/2035 only. */
(function(root){
'use strict';
const TARGET_STEPS=new Map([[2035,21],[2034,13]]);
const uint=(value,max)=>Number.isSafeInteger(value)&&value>=0&&value<=max;
const cell=value=>!!value&&uint(value.x,255)&&uint(value.y,255);
function identity(binding){
 return !!binding&&uint(binding.slot,2)&&uint(binding.generation,Number.MAX_SAFE_INTEGER)&&binding.generation>0&&
  TARGET_STEPS.has(binding.resource)&&!!binding.actor&&typeof binding.actor==='object'&&
  binding.actor.serverSlot===binding.slot+1&&binding.actor.generation===binding.generation;
}
function sameTarget(target,binding){
 return !!target&&identity(binding)&&target.actor===binding.actor&&
  ['slot','generation','resource'].every(key=>target[key]===binding[key]);
}
function direction(owner,target){
 const dx=Math.sign(target.x-owner.x),dy=Math.sign(target.y-owner.y);
 return [[6,5,4],[7,0,3],[0,1,2]][dy+1][dx+1];
}
class PetHealPresentation extends root.SelfHealPresentation {
 observe(operation,context,binding){
  if(!operation||operation.kind!=='pet_heal'||operation.skill!==6||operation.level!==5||operation.status!=='confirmed'||operation.prior_session||
   !context||!uint(context.epoch,Number.MAX_SAFE_INTEGER)||operation.epoch!==context.epoch||
   operation.mp_observed!==true||operation.hp_observed!==true||operation.success_observed!==true||operation.raw_result!==1)return false;
  const target=operation.target;
  if(!identity(binding)||!target||!['slot','generation','resource'].every(key=>target[key]===binding[key])||
   !cell(binding.ownerCell)||!cell(binding.targetCell)||!uint(binding.targetDirection,7)||binding.targetSteps!==TARGET_STEPS.get(binding.resource))return false;
  if(!this._startVisual(operation.request_id,context))return false;
  // Copy identity and initial directions, but retain the actual moving actor object.
  this.current.target={slot:binding.slot,generation:binding.generation,resource:binding.resource,actor:binding.actor};
  this.current.casterDirection=direction(binding.ownerCell,binding.targetCell);
  this.current.targetDirection=binding.targetDirection;this.current.targetSteps=binding.targetSteps;
  this.current.targetPoseCancelled=false;
  return true;
 }
 casterPose(){
  const pose=super.pose();return pose?{...pose,direction:this.current.casterDirection}:null;
 }
 pose(){return this.casterPose()}
 targetPose(actor,generation,resource){
  const tick=this._tick(),instance=this.current;
  if(tick===null||instance.targetPoseCancelled||!this._matches(instance,actor,generation,resource))return null;
  const step=Math.floor(tick/2);
  return step<instance.targetSteps?{action:2,direction:instance.targetDirection,step}:null;
 }
 _matches(instance,actor,generation,resource){
  return !!instance&&sameTarget(instance.target,{slot:instance.target?.slot,generation,resource,actor});
 }
 drawTarget(ctx,actor,camera,generation,resource){
  if(!this._matches(this.current,actor,generation,resource))return;
  super.draw(ctx,actor.pos,camera);
 }
 cancelTargetPose(){if(this.current)this.current.targetPoseCancelled=true}
 retainTarget(binding){
  // A fresh trusted lookup is required on owner/actor changes and before rendering.
  // Position/direction changes keep the attachment; identity changes never transfer it.
  if(this.current&&!sameTarget(this.current.target,binding))this.current=null;
  for(const [sound,state] of this.soundStates){
   if(!sameTarget(state.instance.target,binding))this._releaseSound(sound,true);
  }
 }
}
root.PetHealPresentation=PetHealPresentation;
})(window);
