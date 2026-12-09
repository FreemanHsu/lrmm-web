/* NPC300's explicit task intents. Receipts never prove persistence. */
(function(root){
'use strict';
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const uint=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const copy=x=>JSON.parse(JSON.stringify(x));
const equal=(a,b)=>a===b||Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]))||object(a)&&object(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
const npcKey=x=>typeof x==='string'&&/^5:(?:[0-9]|[1-5][0-9]|6[0-3])$/.test(x);
const requestId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const uuid=x=>typeof x==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(x);
const itemBounds={slot:79,item:65535,count:65535,option:255,option_level:255,duration:4294967295,synergy:255,synergy_level:255};
const inventory=x=>exact(x,['pocket','equipment'])&&['pocket','equipment'].every(name=>object(x[name])&&Object.entries(x[name]).every(([key,row])=>exact(row,Object.keys(itemBounds))&&Object.entries(itemBounds).every(([field,max])=>uint(row[field],field==='slot'&&name==='equipment'?14:max))&&key===String(row.slot)));
const quests=x=>object(x)&&Object.keys(x).length<=1865&&Object.entries(x).every(([key,state])=>/^(0|[1-9][0-9]{0,4})$/.test(key)&&Number(key)<=65535&&uint(state,255));
const before=x=>exact(x,['quests','gold','inventory'])&&quests(x.quests)&&uint(x.gold,4294967295)&&inventory(x.inventory);
const choices={check_passage:2,ask_guidance:32};
const actionBefore=(action,x)=>typeof action==='string'&&Object.hasOwn(choices,action)&&before(x)&&(action!=='ask_guidance'||Object.keys(x.quests).length<200);
const CANDIDATE=['epoch','npc_key','expected_resource','revision','action','expected'];
const candidate=x=>exact(x,CANDIDATE)&&uint(x.epoch)&&npcKey(x.npc_key)&&x.expected_resource===300&&uint(x.revision)&&actionBefore(x.action,x.expected);
const REPLIES={no_pass:[[0,'你没有废墟通行证或者友谊的信物'],[12,'友谊的信物？']],pass:[[0,'这个地方是很危险的，要小心。'],[22,'立即出发']],guidance:[[0,'你可以问沃普，他会告诉你的']]};
const item=x=>exact(x,['id','text','text_encoding_valid'])&&uint(x.id,65535)&&typeof x.text==='string'&&x.text.length<=1000&&x.text_encoding_valid===true;
const dialog=x=>exact(x,['npc','items','text','text_encoding_valid','options'])&&uint(x.npc,63)&&Array.isArray(x.items)&&x.items.length<=255&&x.items.every(item)&&x.items.reduce((n,i)=>n+i.text.length,0)<=1000&&equal(x.options,x.items.slice(1))&&x.text===(x.items[0]?.text||'')&&x.text_encoding_valid===true;
const reply=(d,branch,npc)=>dialog(d)&&d.npc===npc&&equal(d.items.map(i=>[i.id,i.text]),REPLIES[branch]);
const targets=o=>o.action==='check_passage'?Object.fromEntries(['165','167'].filter(k=>o.expected.quests[k]===1).map(k=>[k,2])):o.expected.quests['165']===1?{}:{165:1};
const OPERATION=['kind','request_id','action','npc','resource','choice','expected','status','may_have_sent','initial_sequence','write_sequence','observed','branch','result','persistence_verified','epoch','npc_key','revision','write_started'];
const unsettled=o=>!!o&&['pending','conflict','unconfirmed'].includes(o.status);
function operation(o){
 const keys=object(o)&&Object.hasOwn(o,'prior_session')?[...OPERATION,'prior_session']:OPERATION;
 if(!exact(o,keys)||o.kind!=='npc300_guidance'||!requestId(o.request_id)||!uint(o.npc,63)||o.resource!==300||o.npc_key!=='5:'+o.npc||!actionBefore(o.action,o.expected)||o.choice!==choices[o.action]||!uint(o.epoch)||!uint(o.revision)||!uint(o.initial_sequence)||o.persistence_verified!==false||typeof o.may_have_sent!=='boolean'||o.write_started!==o.may_have_sent||Object.hasOwn(o,'prior_session')&&typeof o.prior_session!=='boolean')return false;
 if(!['pending','confirmed','reply_observed','conflict','unconfirmed'].includes(o.status)||o.prior_session&&o.status==='pending')return false;
 if(o.may_have_sent? !uint(o.write_sequence)||o.write_sequence<o.initial_sequence:o.write_sequence!==null||o.observed!==null||o.branch!==null)return false;
 const observed=o.observed;
 if(observed!==null&&(!o.may_have_sent||!exact(observed,['quests','dialog'])||!quests(observed.quests)||observed.dialog!==null&&(!dialog(observed.dialog)||observed.dialog.npc!==o.npc)||!Object.keys(observed.quests).length&&observed.dialog===null))return false;
 const branches=o.action==='check_passage'?['no_pass','pass']:['guidance'];
 if(o.branch!==null&&!branches.includes(o.branch)||o.branch!==null&&!observed?.dialog)return false;
 const changes=targets(o),seen=observed?.quests||{},validRows=Object.entries(seen).every(([k,v])=>changes[k]===v);
 const matched=observed?.dialog&&branches.find(b=>reply(observed.dialog,b,o.npc));
 if(o.status==='conflict')return o.result===null;
 if(!validRows||observed?.dialog&&matched!==o.branch||!observed?.dialog&&o.branch!==null)return false;
 if(o.status==='unconfirmed')return o.result===null&&(o.branch===null||o.branch!=='no_pass'&&!equal(seen,changes));
 if(o.status==='pending')return o.result===null&&(o.branch===null||o.branch!=='no_pass'&&!equal(seen,changes));
 if(!o.may_have_sent||!matched||matched!==o.branch)return false;
 if(o.branch==='no_pass')return o.status==='reply_observed'&&o.result==='no_pass'&&Object.keys(seen).length===0;
 if(!equal(seen,changes))return false;
 const changed=Object.keys(changes).length>0;
 const result=o.branch==='pass'?(changed?'quests_completed':'passage_approved'):(changed?(Object.hasOwn(o.expected.quests,'165')?'restarted':'started'):'already_active');
 return o.status===(changed?'confirmed':'reply_observed')&&o.result===result;
}
const UNKNOWN='本次操作可能已发送，结果未确认；正在同步，不会自动重发。';
class NPC300GuidanceUI {
 constructor({root:container,live,getWorld,getState,getDialog,getEntry,gate,render}){
  if(!container?.ownerDocument?.createElement||!container.appendChild||!live||![getWorld,getState,getDialog].every(f=>typeof f==='function'))throw TypeError('NPC300 requires a container, live connection and current getters');
  this.v={root:container,live,getWorld,getState,getDialog,getEntry,gate,render};this.nodes={};
  for(const name of ['title','current','preview','details','confirm','cancel','status','history','limits']){
   const n=container.ownerDocument.createElement(['preview','confirm','cancel'].includes(name)?'button':'p');
   if(['details','status','history'].includes(name))n.setAttribute('style','white-space:pre-wrap');
   n.setAttribute('data-role','npc300-guidance-'+name);if(n.tagName?.toLowerCase()==='button')n.type='button';container.appendChild(n);this.nodes[name]=n;
  }
  this.nodes.title.textContent='卡勒尼的咨询与任务';this.nodes.preview.textContent='预览当前操作';this.nodes.confirm.textContent='确认提交一次';this.nodes.cancel.textContent='取消预览';
  this.nodes.limits.textContent='咨询不会消耗金币或通行物。任务日志达到200条时，网页暂不支持任务指引。进入其他区域的选项不开放；保存结果尚未核验。';
  this.nodes.preview.onclick=()=>this.preview(this.v.getDialog());this.nodes.confirm.onclick=()=>this.confirm();this.nodes.cancel.onclick=()=>this.cancel();
  this.serial=0;this.eventId=0;this.retired=new Set();this.used=new Set();this.refreshed=new Set();this.bound=null;this.state={candidate:null,operation:null};this.history=null;this.draft=null;this.flight=null;this.invalid=false;this.unknown=false;this.note='等待当前任务状态同步。';this.paint();
 }
 context(){
  const w=this.v.getWorld(),p=w?.player,l=this.v.live,entry=typeof this.v.getEntry==='function'?this.v.getEntry():w?.entry_generation;
  return object(w)&&object(p)&&uint(p.entity_id,65535)&&typeof w.map==='string'&&uint(l.epoch)&&uint(l.generation)&&(typeof this.v.getEntry!=='function'||uint(entry))?{world:w,player:p,actor:p.entity_id,name:p.name,type:p.type,map:w.map,entry,epoch:l.epoch,stream:l.generation}:null;
 }
 same(a,b){return !!a&&!!b&&['world','player','actor','name','type','map','entry','epoch','stream'].every(k=>a[k]===b[k])}
 current(c){return this.same(c,this.bound)&&this.same(c,this.context())}
 get busy(){return !!(this.draft||this.flight||this.unknown||this.invalid||unsettled(this.state.operation))}
 changed(){this.paint();if(typeof this.v.render==='function')this.v.render()}
 clear(){
  for(const o of [this.flight?.body,this.state.operation])if(o)this.retired.add(o.epoch+':'+o.request_id);
  this.serial++;this.used.clear();this.bound=null;this.state={candidate:null,operation:null};this.sourceCandidate=null;this.history=null;this.draft=null;this.flight=null;this.invalid=false;this.unknown=false;this.eventId=0;this.note='等待当前任务状态同步。';this.changed();
 }
 gate(){
  if(!this.v.live.ready||!this.current(this.bound)||this.invalid)return '等待当前连接与任务状态同步。';
  if(this.flight||this.unknown||unsettled(this.state.operation))return '请等待操作结果；已发送的操作不能撤销，不会自动重发。';
  if(typeof this.v.gate!=='function')return '等待其他操作状态同步。';
  const reason=this.v.gate();return reason===''?'':typeof reason==='string'?reason:'请等待其他操作完成。';
 }
 signature(c){return [c.epoch,c.npc_key,c.revision,c.action].join(':')}
 source(){
  const c=this.state.candidate,w=this.bound?.world,d=this.v.getDialog(),n=w?.entities?.[c?.npc_key],raw=this.v.getState()?.candidate;
  if(!candidate(c)||!this.current(this.bound)||c.epoch!==this.bound.epoch||this.used.has(this.signature(c))||raw!==this.sourceCandidate||!equal(raw,c)||w.map!=='113'||w.quests_snapshot_complete!==true||!equal(c.expected,{quests:w.quests,gold:w.player?.gold,inventory:w.inventory}))return null;
  if(n?.key!==c.npc_key||n.kind!==5||n.id!==Number(c.npc_key.slice(2))||n.resource!==300||!Array.isArray(n.cell)||n.cell.length!==2||!n.cell.every(v=>uint(v,255)))return null;
  if(!object(d)||d.npc!==n.id||d.resource!==300||d.revision!==c.revision||!Array.isArray(d.options)||d.options.length!==1||!item(d.options[0])||d.options[0].id!==choices[c.action])return null;
  return {candidate:raw,npc:n,dialog:d};
 }
 draftValid(){
  const d=this.draft,s=this.source();
  return !!d&&!!s&&d.serial===this.serial&&this.current(d.context)&&s.candidate===d.sourceCandidate&&equal(this.state.candidate,d.candidate)&&s.npc===d.npc&&s.npc.entry_generation===d.npcEntry&&s.npc.cell===d.cellRef&&equal(s.npc.cell,d.cell)&&s.dialog===d.dialog&&equal(s.dialog,d.menu)&&[s.candidate.expected,s.candidate.expected.quests,s.candidate.expected.inventory,this.bound.world.quests,this.bound.world.inventory,this.bound.world.inventory.pocket,this.bound.world.inventory.equipment,s.dialog.options].every((r,i)=>r===d.refs[i]);
 }
 canPreview(d){if(this.busy||this.gate())return false;const s=this.source();return !!s&&d===s.dialog}
 preview(d){
  this.paint();if(!this.canPreview(d))return false;const s=this.source();
  this.draft={serial:this.serial,context:this.context(),sourceCandidate:s.candidate,candidate:copy(s.candidate),npc:s.npc,npcEntry:s.npc.entry_generation,cellRef:s.npc.cell,cell:copy(s.npc.cell),dialog:s.dialog,menu:copy(s.dialog),refs:[s.candidate.expected,s.candidate.expected.quests,s.candidate.expected.inventory,this.bound.world.quests,this.bound.world.inventory,this.bound.world.inventory.pocket,this.bound.world.inventory.equipment,s.dialog.options]};
  this.note='请核对当前任务影响，再确认提交。';this.changed();return true;
 }
 cancel(){if(this.draft){this.draft=null;this.note='已取消预览，未提交操作。'}else if(this.busy)this.note='已收起预览；已发送的操作不能撤销，仍等待结果。';this.changed()}
 matches(op,body){return ['epoch','request_id','npc_key','revision','action'].every(k=>op[k]===body[k])&&equal(op.expected,body.expected)&&op.resource===(body.expected_resource??body.resource)}
 monotonic(old,next){
  if(!this.matches(old,next)||['kind','npc','choice','initial_sequence','persistence_verified'].some(k=>!equal(old[k],next[k]))||old.may_have_sent&&!next.may_have_sent||old.write_sequence!==null&&old.write_sequence!==next.write_sequence)return false;
  if(old.status!=='pending')return equal(old,next);
  if(old.observed){
   if(!next.observed||!Object.entries(old.observed.quests).every(([k,v])=>next.observed.quests[k]===v))return next.status==='conflict';
   if(old.observed.dialog&&!equal(old.observed.dialog,next.observed.dialog)&&next.status!=='conflict')return false;
  }
  return true;
 }
 apply(state,fromSync=false){
  if(state==null){this.state.candidate=null;this.sourceCandidate=null;this.invalid=false;this.note='当前连接尚未提供卡勒尼任务操作。';return true}
  if(!exact(state,['candidate','operation'])||state.candidate!==null&&!candidate(state.candidate)||state.operation!==null&&!operation(state.operation)||state.candidate&&state.candidate.epoch!==this.bound.epoch){this.invalid=true;this.draft=null;this.note='任务状态无法确认，请同步当前连接；不会自动重发。';return false}
  const op=state.operation,old=this.state.operation;
  if(op?.prior_session){
   if(op.epoch>this.bound.epoch)return false;
   this.history=copy(op);
   if(this.flight&&this.matches(op,this.flight.body)||old&&this.matches(op,old)){this.retired.add(op.epoch+':'+op.request_id);this.flight=null;this.unknown=false;this.state.operation=null}
  }else if(op){
   if(op.epoch!==this.bound.epoch||!fromSync&&this.retired.has(op.epoch+':'+op.request_id)||this.flight&&!this.matches(op,this.flight.body))return false;
   if(old?.request_id===op.request_id){if(!this.monotonic(old,op))return false}
   else if(unsettled(old)||old&&op.revision<=old.revision)return false;
   else if(old)this.retired.add(old.epoch+':'+old.request_id);
   if(fromSync)this.retired.delete(op.epoch+':'+op.request_id);
   this.state.operation=copy(op);this.used.add(this.signature(op));this.draft=null;
   if(!unsettled(op)){this.flight=null;this.unknown=false}
   else if(op.status!=='pending')this.unknown=true;
  }
  this.invalid=false;this.state.candidate=copy(state.candidate);this.sourceCandidate=state.candidate;this.note='';return true;
 }
 sync(){
  const c=this.context();if(!c){this.draft=null;this.invalid=false;this.state.candidate=null;this.note='等待当前连接与任务状态同步。';this.changed();return false}
  if(this.same(c,this.bound)&&uint(this.v.live.lastId)&&this.v.live.lastId<this.eventId)return false;
  if(!this.same(c,this.bound)){
   for(const o of [this.flight?.body,this.state.operation])if(o)this.retired.add(o.epoch+':'+o.request_id);
   this.serial++;this.used.clear();this.bound=c;this.state={candidate:null,operation:null};this.flight=null;this.unknown=false;this.history=null;this.eventId=uint(this.v.live.lastId)?this.v.live.lastId:0;
  }
  this.draft=null;const applied=this.apply(this.v.getState(),true);this.changed();if(this.unknown)void this.refreshOnce();return applied;
 }
 async refreshOnce(){
  const token=this.flight,op=this.state.operation,id=token?.body.request_id??op?.request_id,epoch=token?.context.epoch??op?.epoch;
  if(!id||!this.current(this.bound))return;
  const key=epoch+':'+id;if(this.refreshed.has(key))return;this.refreshed.add(key);
  const serial=this.serial;try{await this.v.live.refresh()}catch(_){if(serial===this.serial&&(this.flight===token||this.state.operation?.request_id===id)){this.note='同步未完成，请使用“同步当前连接”核对；不会自动重发。';this.changed()}}
 }
 async confirm(){
  this.paint();if(this.gate()||!this.draftValid())return false;
  const d=this.draft,id=root.crypto?.randomUUID?.();if(!uuid(id)){this.note='无法创建本次操作标识，请重新同步。';this.changed();return false}
  // A getter/shared gate may have changed a source; recheck after all of them.
  if(!this.draftValid())return false;
  const body={...copy(d.candidate),request_id:id},token={serial:this.serial,context:d.context,body};
  if(this.state.operation)this.retired.add(this.state.operation.epoch+':'+this.state.operation.request_id);
  this.state.operation=null;this.flight=token;this.used.add(this.signature(body));this.draft=null;this.note='正在提交一次操作；发送后不能撤销。';
  try{
   const pending=this.v.live.post('/api/quests/npc300-guidance',body);this.changed();const result=await pending;
   if(this.flight!==token||token.serial!==this.serial||!this.current(token.context))return false;
   if(operation(result)&&!result.prior_session&&this.matches(result,body)&&this.apply({candidate:null,operation:result})){
    this.changed();if(unsettled(result)&&result.status!=='pending')await this.refreshOnce();return true;
   }
   this.unknown=true;this.note=UNKNOWN;
  }catch(_){if(this.flight!==token||token.serial!==this.serial||!this.current(token.context))return false;this.unknown=true;this.note=UNKNOWN}
  this.changed();await this.refreshOnce();return false;
 }
 event(e,stream=this.v.live.generation){
  if(!object(e)||stream!==this.v.live.generation||e.stream!==undefined&&e.stream!==stream||e.epoch!==this.v.live.epoch||!uint(e.id)||e.id<=this.eventId)return false;
  if(!this.current(this.bound)){this.draft=null;this.changed();return false}
  this.eventId=e.id;
  if(e.type==='npc300_guidance'){
   if(!this.v.live.ready)return false;
   const applied=this.apply(e.state);this.changed();if(this.unknown)void this.refreshOnce();return applied;
  }
  this.changed();return false;
 }
 describe(op){
  if(!op)return '';
  const outcomes={no_pass:'未持通行物，可沿当前NPC菜单继续咨询。',passage_approved:'已收到通行批准回复；本次没有任务状态变更。',already_active:'已收到咨询回复；任务165仍在进行中。',started:'已确认任务165开始。',restarted:'已确认任务165重新开始。',quests_completed:'已确认'+Object.keys(op.observed?.quests||{}).map(k=>'任务'+k).join('、')+'完成。'};
  const message=['confirmed','reply_observed'].includes(op.status)?outcomes[op.result]:op.status==='pending'?'已提交，等待服务器结果；发送后不能撤销。':UNKNOWN;
  return [message,...(op.observed?.dialog?.items||[]).map(i=>i.text),'保存结果尚未核验。'].join('\n');
 }
 paint(){
  if(this.draft&&!this.draftValid()){this.draft=null;this.note='角色、NPC、菜单或前像已变化，预览已取消；未提交操作。'}
  const n=this.nodes,w=this.bound?.world,c=this.draft?.candidate,reason=this.gate();
  n.current.textContent=this.current(this.bound)&&w?.quests_snapshot_complete===true&&quests(w.quests)?['165','167'].map(k=>'任务'+k+'：'+(!Object.hasOwn(w.quests,k)?'未记录':w.quests[k]===1?'进行中':w.quests[k]===2?'已完成':'原状态 '+w.quests[k])).join('；'):'等待完整任务列表同步。';
  n.preview.disabled=this.busy||!!reason||!this.source();n.confirm.disabled=!c||!!reason;n.cancel.disabled=!c;n.details.hidden=!c;
  n.details.textContent=!c?'':c.action==='check_passage'?'检查通行条件可能将正在进行的任务165、167标为完成；不消耗金币或通行物。实际分支由NPC回复决定。确认后仅提交一次，发送后不能撤销。':'询问任务指引可能启动或重新开始任务165；若已在进行中，则只咨询。不消耗金币或通行物。确认后仅提交一次，发送后不能撤销。';
  n.status.textContent=[this.describe(this.state.operation),this.unknown?UNKNOWN:'',this.note,reason].filter(Boolean).join('\n');
  n.history.textContent=this.history?'此前记录（仅核对，不补确认）：\n'+this.describe(this.history):'';
 }
}
root.NPC300GuidanceUI=NPC300GuidanceUI;
if(typeof module==='object'&&module.exports)module.exports=NPC300GuidanceUI;
})(typeof window==='object'?window:globalThis);
