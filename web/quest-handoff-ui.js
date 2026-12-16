/* NPC251 handoff preview. Only host receipts describe a reply; hidden writes remain unknown. */
(function(root){
'use strict';
const PROFILE='npc251-tree-handoff-v1';
// The dialogue is historical. Read only the installed town terrain, never
// the current scene's transient NPC mask. This cannot establish a spawn.
let townFlags,blocked;
function handoffHint(){
 const unknown='本服尚未核实占卜师的位置，暂不提供前往路线。';
 try{
  const town=root.MAP_WORLDS?.['057'],collision=root.MapCollision;
  if(town?.map!=='057'||!collision?.resource(town))return unknown;
  if(townFlags!==town.flags_b64||blocked===undefined){
   const flags=collision.bytes(town.flags_b64,town.width*town.height);
   blocked=!!(flags[100*town.height+100]&1);
   townFlags=town.flags_b64;
  }
  return (blocked?'当前马吉利塔地图中，神树提到的格子无法步行到达。':'')+unknown;
 }catch(_){return unknown}
}
const REPLY='很遗憾，我没有能够完全恢复，到马吉利塔 (X:100,Y:100)找占卜师阿娜斯吧，她可以帮助我';
const DETAILS='将向神树询问后续，可能更新任务进度。确认后提交一次，发送后不能撤销。公开任务列表不能核验隐藏进度或保存结果；本次询问可能已发送后，不再开放重复询问。';
const UNKNOWN='本次询问可能已发送，结果未确认；不会自动重发。';
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const copy=x=>JSON.parse(JSON.stringify(x));
const equal=(a,b)=>a===b||Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]))||object(a)&&object(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
const uuid=x=>typeof x==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(x);
const key=x=>typeof x==='string'&&/^5:(?:[0-9]|[1-5][0-9]|6[0-3])$/.test(x);
const digest=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x);
const reason=x=>x===null||typeof x==='string'&&x.length>=1&&x.length<=160;
const CANDIDATE=['epoch','npc_key','expected_resource','revision','baseline_digest'];
const OPERATION=['kind','request_id','quest','npc','resource','choice','status','may_have_sent','initial_sequence','write_sequence','observed','hidden_count','hidden_write_verified','persistence_verified','original_epoch','entry_generation','npc_key','candidate_revision','baseline_digest','operation_revision','journal_revision','delivery','reason','prior_session','storage_fault'];
const IMMUTABLE=['kind','request_id','quest','npc','resource','choice','initial_sequence','original_epoch','entry_generation','npc_key','candidate_revision','baseline_digest'];
const OUTCOME=['status','may_have_sent','write_sequence','observed','delivery'];
function candidate(c){return exact(c,CANDIDATE)&&uint(c.epoch)&&key(c.npc_key)&&c.expected_resource===251&&uint(c.revision)&&digest(c.baseline_digest)}
function operation(o){
 if(!exact(o,OPERATION)||o.kind!=='quest_handoff'||!uuid(o.request_id)||o.quest!==2||!uint(o.npc,63)||o.resource!==251||o.choice!==1||o.npc_key!==`5:${o.npc}`||!digest(o.baseline_digest)||!reason(o.reason))return false;
 if(!['initial_sequence','original_epoch','entry_generation','candidate_revision','operation_revision','journal_revision'].every(k=>uint(o[k]))||o.journal_revision<o.operation_revision)return false;
 if(!['may_have_sent','prior_session','storage_fault'].every(k=>typeof o[k]==='boolean')||o.hidden_count!==null||o.hidden_write_verified!==false||o.persistence_verified!==false)return false;
 if(!['pending','unconfirmed','reply_observed','unexpected_reply'].includes(o.status)||!['prepared','not_sent','may_have_sent'].includes(o.delivery)||o.prior_session&&o.status==='pending')return false;
 if(o.delivery==='prepared'&&(o.status!=='pending'||o.may_have_sent)||o.delivery==='not_sent'&&(o.status!=='unconfirmed'||o.may_have_sent)||o.delivery==='may_have_sent'&&!o.may_have_sent)return false;
 if(!o.may_have_sent){if(o.write_sequence!==null||o.observed!==null)return false}
 else if(o.write_sequence===null){if(!o.storage_fault||o.status!=='unconfirmed'||o.observed!==null)return false}
 else if(!uint(o.write_sequence)||o.write_sequence<o.initial_sequence)return false;
 if(['reply_observed','unexpected_reply'].includes(o.status)){
  const r=o.observed;
  if(!o.may_have_sent||!uint(o.write_sequence)||!exact(r,['sequence','texts'])||!uint(r.sequence)||r.sequence<=o.write_sequence||!Array.isArray(r.texts)||r.texts.length>255||!r.texts.every(t=>typeof t==='string'&&t.length<=1000)||r.texts.reduce((n,t)=>n+t.length,0)>1000)return false;
  if(o.status==='reply_observed'&&(r.texts.length!==1||r.texts[0]!==REPLY))return false;
 }else if(o.observed!==null)return false;
 return true;
}
function summary(s,c){
 if(!exact(s,['profile','available','reason','candidates','operations','storage_fault','blocks_actions','prevents_repeat','revision'])||s.profile!==PROFILE||!uint(s.revision)||!reason(s.reason)||!['available','storage_fault','blocks_actions','prevents_repeat'].every(k=>typeof s[k]==='boolean'))return false;
 if(!Array.isArray(s.candidates)||s.candidates.length>64||!s.candidates.every(x=>candidate(x)&&x.epoch===c.epoch&&x.revision===s.revision)||new Set(s.candidates.map(x=>x.npc_key)).size!==s.candidates.length||s.available!==(s.candidates.length>0))return false;
 if(!Array.isArray(s.operations)||s.operations.length>16||!s.operations.every(o=>operation(o)&&o.original_epoch<=c.epoch&&(o.prior_session?o.original_epoch<c.epoch||o.entry_generation<=c.entry:o.original_epoch===c.epoch&&o.entry_generation===c.entry))||new Set(s.operations.map(o=>o.request_id)).size!==s.operations.length)return false;
 if(s.operations.some(o=>o.may_have_sent)&&!s.prevents_repeat||s.operations.some(o=>!o.prior_session&&(o.status==='pending'||o.status==='unconfirmed'&&o.may_have_sent))&&!s.blocks_actions)return false;
 return !(s.available&&(s.storage_fault||s.blocks_actions||s.prevents_repeat));
}
const empty=()=>({profile:PROFILE,available:false,reason:null,candidates:[],operations:[],storage_fault:false,blocks_actions:false,prevents_repeat:false,revision:0});
function identity(s){
 const p=s?.world?.player;
 return object(p)&&typeof p.name==='string'&&Array.from(p.name).length>=1&&Array.from(p.name).length<=24&&uint(p.type,255)&&uint(p.entity_id,65535)?{name:p.name,type:p.type,entity_id:p.entity_id}:null;
}
class QuestHandoffUI {
 static locationHint(){return handoffHint()}
 constructor({root:container,live,getState,gate,render}){
  if(!container?.querySelector||!container.ownerDocument?.createElement||!live||typeof getState!=='function')throw TypeError('Quest handoff requires a root, live connection and current state');
  this.v={root:container,live,getState,gate,render};this.nodes={};
  for(const name of ['candidate','select','preview','confirm','cancel','status','details']){
   const node=container.querySelector(`[data-role="quest-handoff-${name}"]`);
   if(!node)throw TypeError('Missing quest handoff node: '+name);this.nodes[name]=node;
  }
  this.ledger=new Map();this.sent=new Map();this.serial=0;this.eventId=0;this.bound=null;this.state=empty();this.draft=null;this.flight=null;this.invalid=false;this.note='等待当前连接的神树状态。';
  this.nodes.preview.onclick=()=>this.preview();this.nodes.confirm.onclick=()=>this.confirm();this.nodes.cancel.onclick=()=>this.cancel();
  this.nodes.select.onchange=()=>{if(this.draft){this.draft=null;this.note='询问目标已变化，预览已取消。'}this.changed()};this.paint();
 }
 context(s=this.v.getState()){
  const actor=identity(s),live=this.v.live;
  if(!object(s)||!actor||!uint(s.epoch)||s.epoch!==live.epoch||!uint(s.entry_generation)||!uint(live.generation)||typeof s.world?.map!=='string')return null;
  return {epoch:s.epoch,entry:s.entry_generation,stream:live.generation,actor,actorKey:JSON.stringify([actor.name,actor.type]),world:s.world,map:s.world.map};
 }
 same(a,b){return !!a&&!!b&&a.epoch===b.epoch&&a.entry===b.entry&&a.stream===b.stream&&a.world===b.world&&a.map===b.map&&equal(a.actor,b.actor)}
 current(c){return this.same(c,this.bound)&&this.same(c,this.context())}
 // Root combines independent flags. Never call gate/render from this getter.
 get busy(){return !!(this.draft||this.flight||this.bound&&this.current(this.bound)&&this.state.blocks_actions)}
 changed(){this.paint();if(typeof this.v.render==='function')this.v.render()}
 clear(){
  this.serial++;this.bound=null;this.state=empty();this.draft=null;this.flight=null;this.invalid=false;this.eventId=0;this.note='等待当前连接的神树状态。';this.changed();
 }
 repeated(){return this.state.prevents_repeat||!!this.sent.get(this.bound?.actorKey)?.size}
 gate(){
  if(!this.bound||!this.current(this.bound)||!this.v.live.ready||this.invalid)return '等待当前连接与任务状态同步。';
  if(this.flight||this.state.blocks_actions)return '请等待当前操作结果；已发送的询问不能撤销。';
  if(this.state.storage_fault)return '询问记录无法可靠保存，当前不能提交。';
  if(this.repeated())return '此角色已有询问发送记录，本次不开放重复询问；保存结果尚未核验。';
  if(this.laterStage())return '日志已有神树后续任务，初次询问已关闭。';
  if(!this.state.available)return '当前没有可询问后续的神树。';
  if(typeof this.v.gate!=='function')return '等待其他操作状态同步。';
  const shared=this.v.gate();return shared===''?'':typeof shared==='string'?shared:'请等待其他操作完成。';
 }
 laterStage(){
  return Object.keys(this.bound?.world?.quests||{}).some(id=>Number(id)>=3&&Number(id)<=12);
 }
 source(c){
  const w=this.bound?.world,n=w?.entities?.[c?.npc_key];
  return candidate(c)&&this.current(this.bound)&&w.map==='017'&&w.quests_snapshot_complete===true&&w.quests?.['2']===2&&!this.laterStage()&&n?.key===c.npc_key&&n.kind===5&&n.id===Number(c.npc_key.slice(2))&&n.resource===251&&Array.isArray(n.cell)&&n.cell.length===2&&n.cell.every(v=>uint(v,255))?n:null;
 }
 draftValid(){
  const d=this.draft,c=this.state.candidates.find(c=>c.npc_key===d?.candidate.npc_key),n=this.source(c);
  return !!d&&d.serial===this.serial&&this.current(d.context)&&equal(c,d.candidate)&&n===d.npc&&equal(n?.cell,d.cell)&&this.nodes.select.value===c.npc_key;
 }
 preview(npcKey){
  if(this.busy||this.gate())return false;
  const selected=npcKey===undefined?this.nodes.select.value:npcKey,c=this.state.candidates.find(c=>c.npc_key===selected),n=this.source(c);
  if(!n)return false;
  this.nodes.select.value=c.npc_key;this.draft={serial:this.serial,context:this.context(),candidate:copy(c),npc:n,cell:copy(n.cell)};this.note='请核对询问内容后确认。';this.changed();return true;
 }
 cancel(){
  if(this.draft){this.draft=null;this.note='已取消预览，未提交询问。'}
  else if(this.flight||this.repeated())this.note='已发送的询问不能撤销；不会自动重发。';
  this.changed();
 }
 monotonic(old,next){
  if(!old)return true;
  if(!IMMUTABLE.every(k=>equal(old[k],next[k]))||next.operation_revision<old.operation_revision||next.journal_revision<old.journal_revision||old.may_have_sent&&!next.may_have_sent)return false;
  if(old.status!=='pending'&&!OUTCOME.every(k=>equal(old[k],next[k])))return false;
  if(old.write_sequence!==null&&next.write_sequence!==old.write_sequence)return false;
  // A failed durable mark/finish can only add a conservative in-memory fault,
  // never invent a newer journal revision or upgrade an observed terminal reply.
  const fault=old.status==='pending'&&next.status==='unconfirmed'&&next.may_have_sent&&next.storage_fault;
  if(old.operation_revision===next.operation_revision&&!OUTCOME.every(k=>equal(old[k],next[k]))&&!fault)return false;
  return true;
 }
 matchesRequest(op,token){
  const b=token.body;
  return op.request_id===b.request_id&&op.original_epoch===b.epoch&&op.entry_generation===token.context.entry&&!op.prior_session&&op.npc_key===b.npc_key&&op.candidate_revision===b.revision&&op.baseline_digest===b.baseline_digest;
 }
 remember(op,fromSummary=false){
  const actor=this.bound.actorKey;
  if(!this.ledger.has(actor))this.ledger.set(actor,new Map());this.ledger.get(actor).set(op.request_id,copy(op));
  if(!this.sent.has(actor))this.sent.set(actor,new Set());
  if(op.delivery==='not_sent')this.sent.get(actor).delete(op.request_id);else if(op.may_have_sent)this.sent.get(actor).add(op.request_id);
  if(this.flight?.body.request_id===op.request_id&&op.status!=='pending'&&(fromSummary||op.delivery==='not_sent'||['reply_observed','unexpected_reply'].includes(op.status)))this.flight=null;
 }
 apply(s){
  if(!summary(s,this.bound)){this.invalid=true;this.draft=null;this.note='神树询问状态无法确认，请同步当前连接。';return false}
  if(s.revision<this.state.revision)return false;
  if(s.revision===this.state.revision&&this.state.candidates.length&&!equal(s.candidates,this.state.candidates)){
   this.invalid=true;this.draft=null;this.note='神树候选状态已变化，请同步当前连接。';return false;
  }
  const known=this.ledger.get(this.bound.actorKey);
  if(s.operations.some(op=>!this.monotonic(known?.get(op.request_id),op)||this.flight?.body.request_id===op.request_id&&!this.matchesRequest(op,this.flight))){this.invalid=true;this.draft=null;this.note='询问记录出现不一致，请同步当前连接。';return false}
  this.invalid=false;this.state=copy(s);for(const op of s.operations)this.remember(op,true);this.note='';return true;
 }
 sync(s,generation=this.v.live.generation){
  if(generation!==this.v.live.generation||!object(s)||s.epoch!==this.v.live.epoch||!uint(s.epoch)||!uint(s.last_event_id))return;
  if(this.bound?.stream===generation&&s.last_event_id<this.eventId)return;
  const c=this.context(s);
  if(!c){this.clear();return}
  const same=this.same(this.bound,c);
  this.serial++;this.draft=null;if(!same){this.flight=null;this.state=empty()}
  this.bound=c;this.eventId=s.last_event_id;
  if(!Object.hasOwn(s,'quest_handoff')){this.state=empty();this.invalid=false;this.note='当前连接尚未提供神树后续询问。'}
  else this.apply(s.quest_handoff);
  this.changed();
 }
 async confirm(){
  this.paint();if(!this.draftValid()||this.gate())return false;
  const d=this.draft,id=root.crypto?.randomUUID?.();
  if(!uuid(id)){this.note='当前浏览器无法准备询问，请重新同步。';this.changed();return false}
  const body={...copy(d.candidate),request_id:id},token={context:d.context,serial:this.serial,body};
  this.flight=token;this.draft=null;
  if(!this.sent.has(d.context.actorKey))this.sent.set(d.context.actorKey,new Set());this.sent.get(d.context.actorKey).add(id);
  this.note='正在提交一次询问；发送后不能撤销。';this.changed();
  try{
   const result=await this.v.live.post('/api/quests/tree-handoff',body);
   if(this.flight!==token||token.serial!==this.serial||!this.current(token.context))return false;
   const matches=operation(result)&&this.matchesRequest(result,token);
   const old=this.ledger.get(token.context.actorKey)?.get(id);
   if(!matches||!this.monotonic(old,result)){this.note=UNKNOWN;this.changed();return false}
   this.remember(result);
   const rows=this.state.operations.filter(op=>op.request_id!==id);rows.push(copy(result));this.state.operations=rows;
   this.note=result.status==='pending'?UNKNOWN:'';this.changed();return true;
  }catch(_){
   if(this.flight===token&&token.serial===this.serial&&this.current(token.context)){this.note=UNKNOWN;this.changed()}
   return false;
  }
 }
 event(e,generation=this.v.live.generation){
  if(!object(e)||generation!==this.v.live.generation||e.stream!==undefined&&e.stream!==generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!uint(e.id)||e.id<=this.eventId))return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,generation);return}
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.bound||!this.current(this.bound)||!this.v.live.ready){if(this.draft){this.draft=null;this.note='角色或连接已变化，预览已取消。';this.changed()}return}
  if(e.type==='quest_handoff'){
   if(e.epoch!==this.v.live.epoch||!uint(e.id))return;
   this.eventId=e.id;this.apply(e.state);this.changed();return;
  }
  if(e.id!==undefined)this.eventId=e.id;this.changed();
 }
 describe(op){
  const label=op.status==='reply_observed'?'已收到神树的后续指引；保存结果尚未核验。':op.status==='unexpected_reply'?'神树返回了其他内容，仅展示回复；不提供后续选项，保存结果尚未核验。':op.delivery==='not_sent'?'本次询问未发送。':op.may_have_sent?UNKNOWN:'询问已准备，等待发送结果；当前不能撤销或重复提交。';
  return [op.prior_session?'此前询问记录：':'',label,...(op.observed?.texts||[]),
   op.status==='reply_observed'?handoffHint():''].filter(Boolean).join('\n');
 }
 paint(){
  if(this.draft&&!this.draftValid()){this.draft=null;this.note='角色、神树或连接状态已变化，预览已取消；未提交询问。'}
  const n=this.nodes,rows=this.bound&&this.current(this.bound)&&!this.invalid?this.state.candidates:[],selected=n.select.value;
  const signature=rows.map(c=>c.npc_key).join(',');
  if(signature!==this.selectSignature){
   n.select.replaceChildren();
   for(const c of rows){const option=this.v.root.ownerDocument.createElement('option');option.value=c.npc_key;option.textContent=`神树（当前目标 ${rows.indexOf(c)+1}）`;n.select.appendChild(option)}
   n.select.value=rows.some(c=>c.npc_key===selected)?selected:rows.length===1?rows[0].npc_key:'';this.selectSignature=signature;
  }
  const gate=this.gate();n.candidate.hidden=rows.length===0;n.select.disabled=!!(this.draft||this.flight)||!!gate;
  n.preview.disabled=this.busy||!!gate||!this.source(rows.find(c=>c.npc_key===n.select.value));
  n.confirm.disabled=!this.draft||!!gate;n.cancel.disabled=!this.draft;
  n.details.hidden=!this.draft;n.details.textContent=this.draft?DETAILS:'';
  const pending=this.sent.get(this.bound?.actorKey),unknown=pending&&[...pending].some(id=>!this.state.operations.some(op=>op.request_id===id));
  n.status.textContent=[...this.state.operations.map(op=>this.describe(op)),unknown?UNKNOWN:'',this.note,gate].filter(Boolean).join('\n');
 }
}
root.QuestHandoffUI=QuestHandoffUI;
if(typeof module==='object'&&module.exports)module.exports=QuestHandoffUI;
})(typeof window==='object'?window:globalThis);
