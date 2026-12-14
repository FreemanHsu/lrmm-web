/* One explicit profession preview per action. No generic dialogue fallback. */
(function(root){
'use strict';
const fields=['epoch','revision','npc_key','expected_resource','quest','action','choice','menu_revision','write_enabled'];
const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const uint=x=>Number.isSafeInteger(x)&&x>=0;
const copy=x=>JSON.parse(JSON.stringify(x));
const equal=(a,b)=>a===b||Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]))||
 object(a)&&object(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
const dittLabels={2:'你的大馋嘴？',3:'怎么才能使它足够强大？',12:'给你1级红蝙蝠龙',22:'好的'};
const paths={
 115:{read:[1,2],accept:[3],submit:[],deliver:[12],claim:[22]},
 120:{read:[1,2,12,22,32,42],accept:[52],submit:[1]},
 121:{read:[1,62,150],accept:[72],submit:[151]},
 126:{read:[1,2,12,22,32],accept:[42],submit:[1]},
 127:{read:[1,52,62,72],accept:[82],submit:[92]}
};
const finnLabels={2:'是的，我做到了。对我来说太容易了。',12:'谢谢你，叔叔。但是，你为什么在这里？',
 22:'哦。谢谢！.',32:'好吧。我该怎么做？',42:'好吧。这很容易的。',52:'希望如此。',
 62:'哦，我看到过。',72:'....',82:'嗯......好吧。',92:'是。我收集全了'};
const labels={52:'好的，我明白了',72:'好吧',150:'我不想要这个宠物蛋',151:'谢谢。'};
function valid(c){
 return object(c)&&Object.keys(c).length===fields.length&&fields.every(k=>Object.hasOwn(c,k))&&
  uint(c.epoch)&&uint(c.revision)&&c.revision>0&&typeof c.npc_key==='string'&&/^5:(?:[0-9]|[1-5][0-9]|6[0-3])$/.test(c.npc_key)&&
  (c.expected_resource===269&&c.quest===115||c.expected_resource===265&&[120,121].includes(c.quest)||c.expected_resource===322&&[126,127].includes(c.quest))&&
  typeof c.action==='string'&&Object.hasOwn(paths[c.quest],c.action)&&
  paths[c.quest][c.action].includes(c.choice)&&c.write_enabled===true&&
  (c.choice===1?c.menu_revision===null:uint(c.menu_revision)&&c.menu_revision>0);
}
function matchesDialog(c,d,current){
 if(c.choice===1)return !current&&(d==null||d===c.npc_key);
 const o=d?.options?.[0];
 const label=(c.expected_resource===269?dittLabels:c.expected_resource===322?finnLabels:labels)[c.choice];
 return object(d)&&equal(d,current)&&d.resource===c.expected_resource&&uint(d.npc)&&'5:'+d.npc===c.npc_key&&
  d.revision===c.menu_revision&&d.text_encoding_valid===true&&typeof d.text==='string'&&d.text.length>0&&
  Array.isArray(d.options)&&d.options.length===1&&o?.id===c.choice&&o.text_encoding_valid===true&&
  typeof o.text==='string'&&o.text.length>0&&(!label||label===o.text)&&
  equal(d.items,[{id:0,text:d.text,text_encoding_valid:true},o]);
}
function ready(c,w){
 const p=w?.player,q=w?.quests,n=w?.entities?.[c.npc_key],bag=w?.inventory?.pocket;
 const finn=c.expected_resource===322,ditt=c.expected_resource===269;
 if(w?.map!=='057'||p?.type!==(ditt?0:finn?2:1)||!uint(p.entity_id)||!uint(p.hp)||!p.hp||!uint(p.level)||!p.level||
    n?.key!==c.npc_key||n.kind!==5||n.resource!==c.expected_resource||!uint(n.id)||'5:'+n.id!==n.key||
    w.quests_snapshot_complete!==true||!object(q)||!object(bag)||
    (ditt?[114,116,117,118,119]:finn?[128,129,130,131]:[122,123,124,125]).some(k=>Object.hasOwn(q,k)))return false;
 if(ditt){
  if(!equal(n.cell,[152,47])||w.pets_snapshot_complete!==true||!object(w.pets))return false;
  const pets=Object.entries(w.pets);
  if(c.action==='deliver'||c.action==='claim'){
   if(q[115]!==1||p.level<30||!pets.every(([k,v])=>uint(v?.resource)&&v.resource>0&&v.resource!==489&&
    uint(v.slot)&&k===v.storage+':'+v.slot&&(v.storage===0&&v.slot<3||v.storage===1&&v.slot<20)))return false;
   const targets=pets.map(([,v])=>v).filter(v=>v.resource===488),pet=targets[0];
   if(c.action==='claim')return !targets.length&&pets.filter(([,v])=>v.storage===1).length<20;
   return targets.length===1&&pet.storage===1&&uint(pet.level)&&pet.level>=26&&pet.variant===0&&pet.synergy===0&&
    pet.projection_revision===0&&pet.provenance==='packet'&&equal(pet.equipment_items,[0,0,0])&&
    equal(pet.equipment_durations,[0,0,0]);
  }
  return !Object.hasOwn(q,115)&&pets.every(([key,v])=>uint(v?.resource)&&v.resource>0&&v.resource!==488&&
   uint(v.slot)&&key===v.storage+':'+v.slot&&(v.storage===0&&v.slot<3||v.storage===1&&v.slot<20))&&
   pets.filter(([,v])=>v.storage===1).length<20;
 }
 const rows=Object.values(bag),rings=rows.filter(r=>r?.item===4427);
 const plain=(r,count)=>r.count===count&&['duration','option','option_level','synergy','synergy_level'].every(k=>r[k]===0);
 if(rows.length>80||rows.some(r=>!object(r)||r.item===(finn?4439:4428)))return false;
 const space=()=>rows.length<80&&w.pets_snapshot_complete===true&&object(w.pets)&&
  Object.keys(w.pets).length<20&&Object.values(w.pets).every(pet=>pet?.storage===1);
 if(finn){
  const has=(item,count)=>{const xs=rows.filter(r=>r.item===item);return xs.length===1&&plain(xs[0],count)};
  if(c.quest===126){
   if(Object.hasOwn(q,127)||rows.some(r=>r.item===4438))return false;
   return c.action==='submit'?q[126]===1&&rows.length<80&&has(4437,10):!Object.hasOwn(q,126);
  }
  if(q[126]!==2||p.level<30||!has(4438,1))return false;
  if(!Object.hasOwn(q,127))return c.action!=='submit';
  return q[127]===1&&(c.choice===1||c.action==='submit')&&has(4444,5)&&space();
 }
 if(c.quest===120){
  if(rings.length||Object.hasOwn(q,121))return false;
  return c.action==='submit'?q[120]===1&&p.level>=10&&rows.length<80:!Object.hasOwn(q,120);
 }
 if(q[120]!==2||p.level<30||rings.length!==1||!plain(rings[0],1))return false;
 if(!Object.hasOwn(q,121))return c.action==='accept'||c.action==='read'&&c.choice!==150;
 if(q[121]!==1||c.action==='accept'||c.choice===62)return false;
 const horns=rows.filter(r=>r.item===4432);
 return horns.length===1&&plain(horns[0],10)&&space();
}
function details(c){
 if(c.quest===115){
  const title='合成能手 · 迪特的英雄任务。';
  if(c.action==='deliver')return title+'将永久移除口袋槽 '+c.pet.slot+' 的 '+c.pet.level+' 级红蝙蝠龙。原文写「1级」，实际要求至少 26 级。服务器可能移除全部同种口袋宠，已核对仅一只。本次不发奖，交付后请退出再登录找合成能手。';
  if(c.action==='claim')return title+'领取进阶红蝙蝠龙，预计获得 20000 经验，结束任务 115 并开启 116。需要一个宠物口袋空位，确认后不能撤销。';
  if(c.action==='read')return title+(c.choice===1?'向合成能手询问任务。':'选择「'+c.label+'」，继续对话。')+'接取前会再次确认。';
  return title+'接取后预计记录任务 115，获得红蝙蝠龙和 600 经验。需占用一个宠物口袋空位，不交出宠物。接取后不能撤销。';
 }
 if(c.expected_resource===322){
  const first=c.quest===126,title='赫斯 · 芬莉的英雄任务第'+(first?'一':'二')+'阶段。';
  if(c.action==='read')return title+(c.choice===1?'向赫斯询问任务。':'选择「'+c.label+'」，继续对话。')+'后续操作需另行确认。';
  if(c.action==='accept')return title+(first?'需收集 10 个泡泡龙的角。本服掉落来源待核。':'保留第一枚印章，收集 5 张变异大眼的皮。');
  return title+(first?'再次对话会直接交出 10 个泡泡龙的角。预计获得做的好印章(1) 和 600 经验。':
   '交出做的好印章(1) 和 5 张变异大眼的皮。预计获得做的好印章(2)、博士鹰王和 20000 经验。')+
   '提交后不能撤销，请以实际到账为准。';
 }
 const title='阿弗莱德 · 简的英雄任务第'+(c.quest===120?'一':'二')+'阶段。';
 if(c.action==='read'&&c.choice===150)return title+'原文为「'+c.label+'」。按已核脚本，这一步仅继续对话。下一页选择「谢谢。」并确认提交才会交出材料。奖励请以到账记录为准。';
 if(c.action==='read')return title+(c.choice===1?'向阿弗莱德询问任务。':'选择「'+c.label+'」，继续对话。')+'后续操作需另行确认。';
 if(c.action==='accept')return title+'接取后请核对任务日志。'+(c.quest===120?
  '达到 10 级后，留一个背包空位，再来对话。':'保留继承者的戒指（4427），到罗林克斯平原收集 10 个人龙的角。');
 return title+(c.quest===120?'再次对话会直接提交任务。请留一个背包空位，预计获得继承者的戒指（4427）和 600 经验。':
  '交出继承者的戒指（4427）× 1 和人龙的角 × 10。请各留一个背包空位和宠物口袋空位，预计获得另一枚继承者的戒指（4428）、五尾狐和 20000 经验。')+
  '提交后不能撤销，请以实际到账为准。';
}
const waiting='正在等待服务器返回职业任务结果。';
const unknown='结果未确认，请同步当前连接并核对任务和奖励。不会自动重发。';
const stale='当前任务或对话已变化，请重新核对。';
const titles={read:'确认对话',accept:'确认接取',submit:'确认提交',deliver:'确认永久交宠',claim:'确认领奖'};
const results={pending:waiting,menu_observed:'已收到职业导师的对话，请查看选项。',rejected:'此次操作未获接受，请核对任务条件。',
 unconfirmed:unknown,conflict:'任务和资产记录不一致。请同步后核对，勿重复提交。'};

class ProfessionUI{
 constructor(view){
  this.v=view;this.$=id=>view.$(id?'profession-'+id:'profession');
  this.$('confirm').onclick=()=>this.confirm();
  this.$('cancel').onclick=()=>this.cancel();
  this.clear();
 }
 clear(){
  this.world=this.flow=this.candidate=this.draft=this.request=this.operation=null;
  this.epoch=this.stream=this.entry=null;this.eventId=0;this.blocked=false;this.note='';
  this.cancelledDialog=null;this.retired=new Set();this.used=new Set();this.paint();
 }
 get busy(){return !!(this.draft||this.request||this.blocked)}
 bound(){
  const l=this.v.live;
  return !!this.world&&this.epoch===l.epoch&&this.stream===l.generation&&this.entry===l.entryGeneration&&
   (this.v.liveWorld===undefined||this.v.liveWorld===this.world)&&this.world.player?.entity_id===this.actor;
 }
 eligible(d){
  const c=this.candidate;
  return !this.request&&!this.blocked&&this.v.live.ready===true&&this.bound()&&valid(c)&&c.epoch===this.epoch&&
   !this.used.has(c.revision)&&!this.flow?.pending&&!this.flow?.uncertain&&ready(c,this.world)&&
   matchesDialog(c,d,this.flow?.dialog)&&this.v.professionGate?.()==='';
 }
 canPreview(d){return !this.busy&&this.eligible(d)}
 hint(d){
  // The native dialog folds the preview section, including its status line.
  if(!d||this.draft||!this.bound()||!equal(d,this.flow?.dialog))return '';
  const preview=this.canPreview(d),op=this.operation;
  if(this.note&&this.note!==results.menu_observed&&
     (this.cancelledDialog?preview&&equal(this.cancelledDialog,d):
       op?.request_id===d.request_id&&op?.expected.expected_resource===d.resource))
   return this.note;
  return this.candidate?.choice===150&&preview?
   '网页提示 · 这句原文按脚本只继续对话。材料尚未提交，请核对下一页预览。':'';
 }
 // Keep an immutable local preview. Never let an identical-looking replacement
 // NPC, a changed inventory slot or a new pet generation inherit confirmation.
 snapshot(){
  const w=this.world;
  return {player:w.player,quests:w.quests,inventory:w.inventory,roster:w.pet_roster_revision??null,
   pets:this.candidate.quest===115?w.pets:null,
   npc:w.entities[this.candidate.npc_key],motion:this.v.live.motion?.get(0)?.cell??null};
 }
 preview(d=null){
  if(!this.canPreview(d))return false;
  this.draft={candidate:copy(this.candidate),dialog:copy(d),npc:this.world.entities[this.candidate.npc_key],snapshot:copy(this.snapshot())};
  this.cancelledDialog=null;this.note='';this.paint();this.v.render();return true;
 }
 cancel(){
  if(!this.draft)return;
  this.cancelledDialog=this.draft.dialog;
  this.draft=null;this.note='已取消，未提交。';this.paint();this.v.render();
 }
 paint(){
  const d=this.draft;
  if(d&&(!equal(d.candidate,this.candidate)||!this.eligible(d.dialog)||
      this.world.entities[this.candidate.npc_key]!==d.npc||!equal(d.snapshot,this.snapshot()))){
   this.draft=null;this.note=stale;
  }
  const c=this.draft?.candidate;
  this.$('').hidden=!c&&!this.note;
  this.$('preview').hidden=!c;
  this.$('details').textContent=c?details({...c,label:d.dialog?.options?.[0]?.text,
   pet:c.action==='deliver'?Object.values(d.snapshot.pets).find(p=>p.resource===488):null}):'';
  this.$('confirm').disabled=this.$('cancel').disabled=!c;
  this.$('confirm').textContent=c?titles[c.action]:'确认';
  this.$('status').textContent=this.note;
 }
 sync(s){
  const l=this.v.live;
  if(!object(s)||s.epoch!==l.epoch||s.entry_generation!==undefined&&s.entry_generation!==l.entryGeneration)return;
  const same=this.epoch===s.epoch&&this.actor===s.world?.player?.entity_id&&this.entry===l.entryGeneration;
  if(same&&this.stream===l.generation&&uint(s.last_event_id)&&s.last_event_id<this.eventId)return;
  if(!same)this.clear();
  else if(this.request&&!s.profession_operation){
   // A fresh full snapshot can release the local lock, never confirm a write.
   this.retired.add(this.request.request_id);
   this.request=this.operation=null;this.blocked=false;
   this.note='当前状态已同步，先前结果仍未确认。请核对日志和奖励。';
  }
  this.world=s.world;this.actor=s.world?.player?.entity_id;this.flow=copy(s.npc_session||{});
  this.epoch=s.epoch;this.stream=l.generation;this.entry=l.entryGeneration;
  this.draft=null;this.eventId=uint(s.last_event_id)?s.last_event_id:0;
  this.apply(s);this.paint();
 }
 event(e){
  if(!object(e)||e.stream!==undefined&&e.stream!==this.v.live.generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.type==='phase'){if(e.phase&&e.phase!=='online')this.clear();else if(e.state)this.sync(e.state);return}
  if(!this.bound()||e.entry_generation!==undefined&&e.entry_generation!==this.entry)return;
  if(uint(e.id)){if(e.id<=this.eventId)return;this.eventId=e.id}
  if(e.type==='npc_session')this.flow=copy(e.state||{});
  if(e.type==='profession_state'){this.apply(e);this.paint();this.v.render();return}
  else if(!this.draft)return;
  this.paint();
 }
 apply(s){
  this.candidate=valid(s.profession_candidate)&&s.profession_candidate.epoch===this.epoch?copy(s.profession_candidate):null;
  if(s.profession_operation)this.receive(s.profession_operation);
 }
 receive(op){
  if(!object(op)||op.epoch!==this.epoch||!valid(op.expected)||op.expected.epoch!==this.epoch||
     typeof op.request_id!=='string'||!op.request_id||this.retired.has(op.request_id)||
     this.request&&(op.request_id!==this.request.request_id||!equal(this.request.expected,op.expected)))return false;
  const c=op.expected,status=op.status;
  if(typeof status!=='string'||this.blocked&&status==='pending')return false;
  if(!Object.hasOwn(results,status)&&status!=='effects_observed'||status==='menu_observed'&&c.action!=='read'||
     status==='effects_observed'&&c.action==='read')return false;
  this.cancelledDialog=null;this.operation=copy(op);this.used.add(c.revision);this.draft=null;
  this.note=status==='effects_observed'?(c.action==='deliver'?'已核对口袋移除记录，任务尚未完成。请退出并重新登录，找合成能手核对领奖。':
   c.action==='claim'?'任务 115 完成，已核对新任务、进阶红蝙蝠龙及 20000 经验。':c.quest===115?'已核对接取日志、红蝙蝠龙和 600 经验。':c.action==='accept'?'任务日志已更新，已接取本阶段。':'已核对任务日志和本次奖励。'):results[status];
  this.blocked=status==='conflict'||status==='unconfirmed';
  if(status==='pending'||this.blocked)this.request={request_id:op.request_id,epoch:this.epoch,expected:copy(c)};
  else{this.request=null;this.retired.add(op.request_id)}
  return true;
 }
 async confirm(){
  this.paint();
  if(!this.draft)return;
  const expected=this.draft.candidate;
  const body={request_id:crypto.randomUUID(),epoch:this.epoch,expected:copy(expected)};
  const world=this.world,stream=this.stream;
  this.used.add(expected.revision);this.request=body;this.draft=null;this.operation=null;this.note=waiting;
  this.paint();
  let result;
  try{
   const reply=this.v.live.post('/api/quests/profession',copy(body));
   this.v.render();result=await reply;
  }catch{ /* The host may already have sent the request. */ }
  if(!this.bound()||world!==this.world||stream!==this.stream||this.request?.request_id!==body.request_id)return;
  if(!this.blocked&&!this.receive(result)&&!this.operation){
   this.blocked=true;this.note=unknown;
  }
  this.paint();this.v.render();
 }
}
root.ProfessionUI=ProfessionUI;
if(typeof module!=='undefined'&&module.exports)module.exports=ProfessionUI;
})(typeof window==='undefined'?globalThis:window);
