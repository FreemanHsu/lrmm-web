/* Normal NPC skill learning: a preview is never a world mutation. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const equal=(a,b)=>a===b||Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]))||object(a)&&object(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
const positive=x=>int(x,Number.MAX_SAFE_INTEGER)&&x>0;
const npcKey=x=>typeof x==='string'&&/^5:(?:[0-9]|[1-5][0-9]|6[0-3])$/.test(x);
const row=x=>exact(x,['skill','level','allocated_sp'])&&int(x.skill,31)&&x.skill>0&&int(x.level,9)&&int(x.allocated_sp);
const skills=x=>Array.isArray(x)&&x.length<=31&&x.every(row)&&new Set(x.map(r=>r.skill)).size===x.length;
const learningNames=Object.freeze({1:'回避术',2:'强击术',3:'反击术',4:'昏迷术',7:'遮蔽术',8:'火球术',9:'虚弱术',10:'束缚术'});
const learningResource=skill=>[9,10].includes(skill)?256:267;
const supported=skill=>Number.isInteger(skill)&&Object.hasOwn(learningNames,skill);
const skillName=skill=>root.SkillCatalog?.entries?.[skill]?.name||learningNames[skill]||'技能 '+skill;
const before=(x,skill)=>exact(x,['gold','skill_points','skills'])&&int(x.gold,4294967295)&&int(x.skill_points)&&skills(x.skills)&&!x.skills.some(r=>r.skill===skill)&&(![9,10].includes(skill)||x.skills.some(r=>([1,2,5].includes(r.skill)&&r.level===7)||([3,7].includes(r.skill)&&r.level===5)||(r.skill===27&&r.level===3)));
const cost=x=>exact(x,['gold','skill_points'])&&int(x.gold,4294967295)&&int(x.skill_points);
const candidate=x=>exact(x,['epoch','npc_key','expected_resource','revision','skill','expected','cost'])&&positive(x.epoch)&&npcKey(x.npc_key)&&x.expected_resource===learningResource(x.skill)&&positive(x.revision)&&supported(x.skill)&&before(x.expected,x.skill)&&cost(x.cost)&&x.expected.gold>=x.cost.gold&&x.expected.skill_points>=x.cost.skill_points;
const choice=d=>object(d)&&Array.isArray(d.options)&&d.options.every(object)&&[267,256].includes(d.resource)&&d.options.filter(o=>o.id===(d.resource===256?202:201)).length===1;
const labels={pending:'已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认学习。',conflict:'学习结果存在差异，请同步当前连接；不会自动重发。',unconfirmed:'学习结果未确认，请同步当前连接；不会自动重发。'};
const unsettled=op=>op&&['pending','conflict','unconfirmed'].includes(op.status);
function operation(op){
 const keys=['kind','request_id','skill','expected','status','observed','epoch','npc_key','revision'];
 if(object(op)&&Object.hasOwn(op,'prior_session'))keys.push('prior_session');
 if(!exact(op,keys)||op.kind!=='learn_skill'||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!supported(op.skill)||!before(op.expected,op.skill)||!positive(op.epoch)||!npcKey(op.npc_key)||!positive(op.revision)||typeof op.status!=='string'||!Object.hasOwn(labels,op.status)||Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean')return false;
 const o=op.observed;
 if(o!==null&&(!exact(o,['gold','skill_points','skill'])||o.gold!==null&&!int(o.gold,4294967295)||o.skill_points!==null&&!int(o.skill_points)||o.skill!==null&&!row(o.skill)))return false;
 return op.status!=='confirmed'||o!==null&&int(o.gold,op.expected.gold)&&int(o.skill_points,op.expected.skill_points)&&o.skill?.skill===op.skill&&o.skill.level===0&&o.skill.allocated_sp===op.expected.skill_points-o.skill_points;
}
class SkillLearningUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('skill-learning-'+id);this.serial=0;this.eventId=0;
  this.request=null;this.flight=null;this.operation=null;this.previousOperation=null;this.unknown=false;this.retired=new Set();this.refreshed=new Set();
  this.clear();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 clear(){this.serial++;this.world=null;this.dialog=null;this.candidate=null;this.draft=null;this.flight=null;this.note='等待技能学习状态同步。';this.paint()}
 // The root combines independent busy flags; never call the shared gate here.
 get busy(){return !!(this.draft||this.flight||this.request||this.unknown||this.invalid||unsettled(this.operation))}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&typeof this.world.map==='string'&&!!this.world.map&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 gate(){
  if(!this.v.live.ready||!this.bound()||!int(this.world.player?.entity_id)||this.invalid)return '等待当前连接与技能同步。';
  if(this.flight||this.request||this.unknown||unsettled(this.operation))return '请等待学习结果；结果未明时不会重发。';
  if(typeof this.v.skillLearningGate!=='function')return '等待操作状态同步。';
  const shared=this.v.skillLearningGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 matches(d){
  const c=this.candidate,w=this.world,n=w?.entities?.[c?.npc_key];
  return !!(candidate(c)&&c.epoch===this.v.live.epoch&&this.bound()&&choice(d)&&int(d.npc,63)&&d.resource===c.expected_resource&&d.revision===c.revision&&c.npc_key===`5:${d.npc}`&&
   n?.key===c.npc_key&&n.kind===5&&n.id===d.npc&&n.resource===c.expected_resource&&w.skills_snapshot_complete===true&&
   equal(c.expected,{gold:w.player?.gold,skill_points:w.skill_points,skills:w.skills}));
 }
 sameDialog(d){return choice(d)&&choice(this.dialog)&&['npc','resource','revision'].every(k=>d[k]===this.dialog[k])}
 canPreview(d){return !this.busy&&!this.gate()&&this.sameDialog(d)&&this.matches(this.dialog)}
 preview(d){
  if(!this.canPreview(d))return false;
  this.draft={...this.context(),candidate:copy(this.candidate)};this.note='请核对费用后确认学习。';this.paint();return true;
 }
 draftValid(){return !!this.draft&&this.current(this.draft)&&this.matches(this.dialog)&&equal(this.draft.candidate,this.candidate)}
 cancel(){this.draft=null;this.note=this.busy?'已收起预览；已提交的学习仍等待服务器结果。':'已取消预览，未提交学习。';this.paint()}
 sameIntent(a,b){return ['epoch','request_id','skill','npc_key','revision'].every(k=>a[k]===b[k])&&equal(a.expected,b.expected)}
 applyOperation(op){
  if(!operation(op)||op.epoch!==this.v.live.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.request&&!this.sameIntent(this.request,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id){if(!this.sameIntent(old,op)||old.status!=='pending')return false}
  else if(unsettled(old))return false;
  const c=this.request?.cost;
  if(op.status==='confirmed'&&c&&(op.observed.gold!==op.expected.gold-c.gold||op.observed.skill_points!==op.expected.skill_points-c.skill_points||op.observed.skill.allocated_sp!==c.skill_points))return false;
  if(old&&old.request_id!==op.request_id)this.retired.add(old.epoch+':'+old.request_id);
  this.operation=copy(op);this.draft=null;this.unknown=false;this.note='';
  if(op.status!=='pending'){this.request=null;this.flight=null}
  return true;
 }
 apply(state){
  if(!exact(state,['candidate','operation'])||state.candidate!==null&&!candidate(state.candidate)||state.operation!==null&&!operation(state.operation)){
   this.invalid=true;this.candidate=null;this.draft=null;this.note='学习状态无法确认，请同步当前连接。';return;
  }
  this.invalid=false;this.candidate=copy(state.candidate);
  const op=state.operation;
  if(op?.prior_session===true){
   if(op.epoch<this.v.live.epoch&&op.status!=='pending')this.previousOperation=copy(op);
  }else if(op)this.applyOperation(op);
 }
 sync(s,generation=this.v.live.generation){
  if(!object(s)||s.epoch!==this.v.live.epoch||!positive(s.epoch)||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&int(s.last_event_id,Number.MAX_SAFE_INTEGER)&&s.last_event_id<this.eventId)return;
  const hasContext=typeof s.world?.map==='string'&&!!s.world.map&&int(s.world.player?.entity_id);
  const same=this.boundEpoch===s.epoch&&(!hasContext||this.boundMap===s.world.map&&this.boundActor===s.world.player.entity_id);
  this.serial++;this.boundEpoch=s.epoch;this.boundStream=generation;this.world=s.world;
  if(hasContext){this.boundMap=s.world.map;this.boundActor=s.world.player.entity_id}
  this.dialog=copy(s.npc_session?.dialog||null);this.draft=null;this.flight=null;this.note='';
  this.eventId=int(s.last_event_id,Number.MAX_SAFE_INTEGER)?s.last_event_id:(this.v.live.lastId||0);
  if(!same){for(const op of [this.request,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.request=null;this.operation=null;this.previousOperation=null;this.unknown=false;this.refreshed.clear()}
  if(Object.hasOwn(s,'skill_learning'))this.apply(s.skill_learning);
  else {this.candidate=null;this.invalid=false;this.note='当前没有可用的技能学习菜单。'}
  this.paint();if(unsettled(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const waiting=()=>token.epoch===this.v.live.epoch&&(this.request?.request_id===token.request_id||this.operation?.request_id===token.request_id&&unsettled(this.operation));
  const key=token.epoch+':'+token.request_id;if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  let context=this.context();try{const read=this.v.live.refresh();context=this.context();await read}catch{
   if(this.current(context)&&waiting()){this.unknown=true;this.note='同步未完成，请使用“同步当前连接”核对学习结果。';this.paint()}
  }
 }
 async confirm(){
  this.paint();if(this.gate()||!this.draftValid())return;
  const d=this.draft,c=copy(d.candidate),id=crypto.randomUUID(),{cost:fee,...intent}=c,body={...intent,request_id:id},token={...d,request_id:id};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.request={...copy(body),cost:fee};this.operation=null;this.flight=token;this.draft=null;this.note='正在提交学习，等待服务器确认。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/skills/learn',body);
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.request?.request_id===id&&!this.operation){
    if(error?.serverRejected){this.retired.add(c.epoch+':'+id);this.request=null;this.candidate=null;this.note='此次学习未提交，请重新打开石碑菜单。'}
    else {this.unknown=true;this.note='学习结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{if(this.flight===token){this.flight=null;this.paint()}}
  if(refresh)await this.refreshOnce(token);
 }
 event(e,generation=this.v.live.generation){
  if(!object(e)||generation!==this.v.live.generation||e.stream!==undefined&&e.stream!==generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId))return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,generation);return}
  if(e.type==='phase'&&e.phase!=='online'){if(e.id!==undefined)this.eventId=e.id;this.clear();return}
  if(!this.bound()||!this.v.live.ready)return;
  if(e.type==='skill_learning'){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;this.apply(e.state);this.paint();
   if(unsettled(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;
  if(e.type==='npc_session')this.dialog=copy(e.state?.dialog||null);
  this.paint();
 }
 operationText(){
  const describe=op=>op.status==='confirmed'?`服务器已确认学会${skillName(op.skill)}，等级 ${op.observed.skill.level}。金币 ${op.expected.gold} → ${op.observed.gold} GP，技能点 ${op.expected.skill_points} → ${op.observed.skill_points} SP。可打开技能面板继续分配技能点。`:labels[op.status];
  if(this.operation)return describe(this.operation);
  if(this.request)return '学习已提交，等待服务器结果；收起窗口不会撤销操作。';
  return this.previousOperation?'上次学习记录：'+describe(this.previousOperation):'';
 }
 paint(){
  if(this.draft&&!this.draftValid()){this.draft=null;this.note='菜单、角色状态或连接已变化，请重新选择学习。'}
  const c=this.draft?.candidate,gate=this.gate();this.$('preview').hidden=!c;
  this.$('details').textContent=c?`学习${skillName(c.skill)}。费用 ${c.cost.gold} GP、${c.cost.skill_points} SP。金币 ${c.expected.gold} → ${c.expected.gold-c.cost.gold} GP，技能点 ${c.expected.skill_points} → ${c.expected.skill_points-c.cost.skill_points} SP。学习后为 0 级，需在技能面板分配技能点提升等级。以上为预览，实际结果以服务器为准。`:'';
  this.$('confirm').disabled=!c||!!gate;this.$('cancel').disabled=!c;
  this.$('status').textContent=[this.operationText(),this.note,gate].filter(Boolean).join(' ');
 }
}
root.SkillLearningUI=SkillLearningUI;
if(typeof module==='object'&&module.exports)module.exports=SkillLearningUI;
})(typeof window==='object'?window:globalThis);
