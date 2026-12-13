/* One C7 intent, complete server quotes, and per-pet observations. No local prices. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),obj=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const uint=(x,max=4294967295)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const positive=x=>Number.isSafeInteger(x)&&x>0;
const id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const keys=(o,ks)=>obj(o)&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
const equal=(a,b)=>a===b||(Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i])))||(obj(a)&&obj(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k])));
const serviceResources=new Set([16,17,19,21,28]);
const serviceKeys=['service','npc','mode','tax_ratio_raw','resource','request_id','revision'];
const quoteKeys=['pocket_slot','source_generation','level','fee','maximum_fee','price_profile'];
const rowKeys=[...quoteKeys,'status','be_sequence','a4_sequence','gold_before','gold_after','observed_debit'];
const headKeys=['kind','request_id','epoch','npc','resource','tax_ratio_raw','service_request_id','service_revision','quoted_total','maximum_total_fee','gold_before'];
const opKeys=[...headKeys,'status','targets','observed_gold','confirmed_total_fee','pending_gold','partial_observed'];
const lockStates=['pending','conflict','unconfirmed'];
const labels={pending:'逐只结果仍在等待；已发请求不能撤销。',confirmed:'服务器已逐只确认全部目标。',conflict:'实际结果与本次前像或费用冲突，请同步核对；不会重发。',unconfirmed:'其余结果未确认，请同步核对；不会补发或退款。'};
const quote=q=>keys(q,quoteKeys)&&uint(q.pocket_slot,19)&&positive(q.source_generation)&&uint(q.level,65535)&&uint(q.fee)&&uint(q.maximum_fee)&&q.fee<=q.maximum_fee&&typeof q.price_profile==='string'&&q.price_profile.trim().length>0;
const quotes=rows=>Array.isArray(rows)&&rows.length>=1&&rows.length<=20&&rows.every((q,i)=>quote(q)&&(!i||q.pocket_slot>rows[i-1].pocket_slot)&&q.price_profile===rows[0].price_profile);
const fixedRows=rows=>rows.map(r=>Object.fromEntries(quoteKeys.map(k=>[k,r[k]])));
const sum=(rows,key)=>rows.reduce((n,r)=>n+r[key],0);
class PetReviveAllUI{
 constructor(view){
  this.v=view;this.$=k=>document.getElementById('pet-revive-all-'+k);this.serial=0;this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.history=null;this.superseded=new Set();this.clear();
  this.$('preview').onclick=()=>this.preview();this.$('cancel').onclick=()=>this.cancel();this.$('confirm').onclick=()=>this.confirm();
 }
 clear(){this.serial++;this.world=null;this.choice=null;this.flow=null;this.capabilities={};this.note='等待完整入图和服务报价。';this.paint()}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,entry:this.entry}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.entry===this.entry}
 get busy(){return !!(this.flight||this.request||this.unknown||lockStates.includes(this.operation?.status))}
 externalBusy(){
  const old=root.petReviveUI;
  // Never read old.busy: root includes our pure getter in that getter.
  return !old||!!(old.paymentBusy?.()||old.flight||old.intent||old.flow?.pending||old.flow?.uncertain||old.localUnknown||old.closeFlight||old.externalBusy?.()||root.petReviveScrollUI?.busy);
 }
 service(){
  const f=this.flow,s=f?.service,n=this.world?.entities?.[`5:${s?.npc}`],cap=this.capabilities[s?.resource];
  if(!f||f.pending!==null||f.uncertain!==false||!keys(s,serviceKeys)||s.service!=='pet_revive'||s.mode!==0||!uint(s.npc,63)||!serviceResources.has(s.resource)||!uint(s.tax_ratio_raw,255)||!id(s.request_id)||!positive(s.revision))return null;
  if(cap?.all_revive!==true||cap.open!==true||cap.map!==this.world.map||n?.kind!==5||n.id!==s.npc||n.key!==`5:${s.npc}`||n.resource!==s.resource||root.petReviveUI?.hidden?.has(s.request_id))return null;
  return s;
 }
 pockets(){
  const pets=this.world?.pets;if(!obj(pets))return null;
  const result=Array(20).fill(null);
  for(const [key,p] of Object.entries(pets)){
   if(!obj(p)||!uint(p.storage,1)||!uint(p.slot,p.storage===1?19:2)||key!==`${p.storage}:${p.slot}`)return null;
   if(p.storage!==1)continue;
   const origin=p.origin;
   if(![0,1].includes(p.variant)||p.stats_current!==true||!positive(p.generation)||!uint(p.level,65535)||!uint(p.equipment_slots,3)||!Array.isArray(p.stats)||p.stats.length!==14||!p.stats.every(n=>uint(n,65535))||p.stats[10]>p.stats[12]||p.stats[11]>p.stats[13]||p.hp!==p.stats[10]||p.max_hp!==p.stats[12]||!obj(origin)||typeof p.record_hex!=='string'||!/^[0-9a-f]{240}$/.test(p.record_hex)||typeof p.raw_hash!=='string'||!/^[0-9a-f]{64}$/.test(p.raw_hash)||origin.record_hex!==p.record_hex||origin.raw_hash!==p.raw_hash)return null;
   result[p.slot]=p;
  }
  return result;
 }
 candidate(){
  const service=this.service(),pockets=this.pockets(),q=this.flow?.bulk_quote,gold=this.world?.player?.gold;
  if(!service||!pockets||!keys(q,['profile_id','targets','quoted_total','maximum_total_fee','gold_before','affordable'])||q.profile_id!=='pet-revive-all-verified-v1'||!quotes(q.targets)||!uint(gold)||q.gold_before!==gold||!uint(q.quoted_total)||!uint(q.maximum_total_fee)||q.quoted_total!==sum(q.targets,'fee')||q.maximum_total_fee!==sum(q.targets,'maximum_fee')||typeof q.affordable!=='boolean'||q.affordable!==(gold>=q.maximum_total_fee))return null;
  const targets=pockets.filter(p=>p?.variant===1);
  if(targets.length!==q.targets.length||targets.some((p,i)=>{const t=q.targets[i];return t.pocket_slot!==p.slot||t.source_generation!==p.generation||t.level!==p.level}))return null;
  return {service,pockets,quote:q,gold};
 }
 gate(ignoreOwn=false){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||this.boundEpoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation||!positive(this.entry)||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图与宠物同步。';
  if(!uint(p?.hp,65535)||!uint(p?.max_hp,65535)||!p.hp||p.hp>p.max_hp||p.status===1)return '角色当前无法操作。';
  if((!ignoreOwn&&this.busy)||this.externalBusy())return '请等待当前操作完成或同步未确认结果。';
  return '';
 }
 choiceValid(){const c=this.choice,q=this.candidate();return !!(c&&q&&this.current(c)&&equal(c.data,q))}
 preview(){
  const q=this.candidate();this.choice=null;
  if(!this.gate()&&q)this.choice={...this.context(),data:copy(q)};
  this.note=this.choice?'请核对全部目标和最高费用；服务器逐只执行，可能只有部分结果。':'完整口袋或可信全体报价不可用。';this.paint();
 }
 cancel(){this.choice=null;this.note=this.busy?'已隐藏预览；已发送请求不可取消，仍等待逐只结果。':'已取消预览，未发送请求。';this.paint()}
 validOperation(op,epoch=this.v.live.epoch){
  if(!obj(op)||!keys(op,Object.hasOwn(op,'prior_session')?[...opKeys,'prior_session']:opKeys)||(Object.hasOwn(op,'prior_session')&&op.prior_session!==true)||op.kind!=='pet_revive_all'||!id(op.request_id)||!uint(op.epoch,Number.MAX_SAFE_INTEGER)||op.epoch!==epoch||!uint(op.npc,63)||!serviceResources.has(op.resource)||!uint(op.tax_ratio_raw,255)||!id(op.service_request_id)||!positive(op.service_revision)||!Object.hasOwn(labels,op.status)||!uint(op.gold_before)||!uint(op.quoted_total)||!uint(op.maximum_total_fee)||op.maximum_total_fee>op.gold_before||!uint(op.observed_gold)||!uint(op.confirmed_total_fee)||typeof op.partial_observed!=='boolean'||(!Array.isArray(op.targets)||!op.targets.every(obj)))return false;
  const fixed=fixedRows(op.targets);if(!quotes(fixed)||op.quoted_total!==sum(fixed,'fee')||op.maximum_total_fee!==sum(fixed,'maximum_fee'))return false;
  let total=0,seen=0,lastA4=0,lastGold=op.gold_before;
  for(const row of op.targets){
   if(!keys(row,rowKeys)||!['not_observed','confirmed','conflict'].includes(row.status)||!['be_sequence','a4_sequence'].every(k=>row[k]===null||positive(row[k]))||!['gold_before','gold_after','observed_debit'].every(k=>row[k]===null||uint(row[k])))return false;
   if(row.a4_sequence!==null)seen++;
   if(row.status==='not_observed'&&['be_sequence','a4_sequence','gold_before','gold_after','observed_debit'].some(k=>row[k]!==null))return false;
   if(row.status==='confirmed'){
    if(!positive(row.be_sequence)||!positive(row.a4_sequence)||row.be_sequence>=row.a4_sequence||row.gold_before===null||row.gold_after===null||row.observed_debit!==row.fee||row.gold_before-row.gold_after!==row.fee||row.be_sequence<=lastA4||row.gold_before!==lastGold)return false;
    lastA4=row.a4_sequence;lastGold=row.gold_after;
    total+=row.fee;
   }
  }
  // A non-candidate A4 sets conflict/partial without adding a target row.
  if(total!==op.confirmed_total_fee||(op.status==='conflict'?seen>0&&!op.partial_observed:op.partial_observed!==(seen>0&&op.status!=='confirmed')))return false;
  if(op.status==='confirmed'&&(op.targets.some(r=>r.status!=='confirmed')||op.pending_gold!==null||op.observed_gold!==op.gold_before-total))return false;
  if(op.pending_gold!==null&&(!keys(op.pending_gold,['sequence','gold_before','gold_after'])||!positive(op.pending_gold.sequence)||!uint(op.pending_gold.gold_before)||!uint(op.pending_gold.gold_after)||(op.status!=='conflict'&&op.pending_gold.gold_after!==op.observed_gold)))return false;
  return true;
 }
 metadataMatches(a,b){return headKeys.every(k=>equal(a[k],b[k]))&&equal(fixedRows(a.targets),fixedRows(b.targets))}
 applyOperation(op){
  if(!this.validOperation(op)||op.prior_session===true||this.superseded.has(op.request_id))return false;
  const old=this.operation,bound=this.request;
  if(bound&&!this.metadataMatches(bound,op))return false;
  if(old?.request_id===op.request_id){
   if(!this.metadataMatches(old,op))return false;
   if(old.status!=='pending')return equal(old,op);
   if(op.confirmed_total_fee<old.confirmed_total_fee||old.targets.some((r,i)=>r.status!=='not_observed'&&!equal(r,op.targets[i]))||old.targets.some((r,i)=>r.a4_sequence!==null&&op.targets[i].a4_sequence!==r.a4_sequence))return false;
   if(old.pending_gold&&!equal(old.pending_gold,op.pending_gold)&&!op.targets.some(t=>t.be_sequence===old.pending_gold.sequence)&&op.status!=='conflict')return false;
  }else if(old&&lockStates.includes(old.status))return false;
  if(old&&old.request_id!==op.request_id)this.superseded.add(old.request_id);
  this.operation=copy(op);this.choice=null;this.note='';this.unknown=false;
  if(op.status!=='pending'){this.request=null;if(this.flight?.request_id===op.request_id)this.flight=null}
  return true;
 }
 sync(state){
  if(state.epoch!==this.v.live.epoch)return;
  const same=this.boundEpoch===state.epoch;
  this.serial++;this.boundEpoch=state.epoch;this.boundStream=this.v.live.generation;this.entry=state.entry_generation;this.world=state.world;this.capabilities=copy(state.pet_revive_capabilities||{});this.flow=copy(state.pet_revive_service||null);this.choice=null;this.note='';
  if(!same){this.flight=null;this.request=null;this.unknown=false;this.operation=null;this.history=null;this.superseded.clear()}
  const waiting=this.request||(lockStates.includes(this.operation?.status)?this.operation:null),rows=state.pet_revive_all_operations;
  let own=false;
  if(waiting&&Array.isArray(rows)&&rows.length<=256&&rows.every(r=>this.validOperation(r)&&r.prior_session!==true)&&new Set(rows.map(r=>r.request_id)).size===rows.length){const match=rows.find(r=>r.request_id===waiting.request_id);if(match)own=this.applyOperation(match)}
  const op=state.pet_revive_all_operation;
  if(op?.prior_session===true){if(op.epoch<state.epoch&&op.status!=='pending'&&this.validOperation(op,op.epoch))this.history=copy(op)}
  else if(op&&!own)this.applyOperation(op);
  this.paint();
 }
 event(e){
  if(e.epoch!==this.v.live.epoch||this.boundStream!==this.v.live.generation)return;
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(!this.world)return;
  if(e.type==='pet_revive_all_operation')this.applyOperation(e.operation);
  if(e.type==='pet_revive_service')this.flow=copy(e.state||null);
  this.paint();
 }
 async confirm(){
  this.paint();if(this.gate()||!this.choiceValid()||!this.choice.data.quote.affordable)return;
  const c=this.choice,{service:s,pockets,quote:q,gold}=c.data,rid=crypto.randomUUID();
  // Recheck after UUID creation, before establishing an irrevocable local intent.
  if(this.gate()||!this.choiceValid())return;
  const body={epoch:c.epoch,request_id:rid,expected_service:copy(s),expected_pockets:copy(pockets),expected_quotes:copy(q.targets),expected_gold:gold,maximum_total_fee:q.maximum_total_fee};
  const token={...c,request_id:rid};
  this.request={kind:'pet_revive_all',request_id:rid,epoch:c.epoch,npc:s.npc,resource:s.resource,tax_ratio_raw:s.tax_ratio_raw,service_request_id:s.request_id,service_revision:s.revision,quoted_total:q.quoted_total,maximum_total_fee:q.maximum_total_fee,gold_before:gold,targets:copy(q.targets)};
  if(this.operation)this.superseded.add(this.operation.request_id);
  this.operation=null;this.flight=token;this.choice=null;this.unknown=false;this.note='正在提交一次全体复活，发送后不能撤销。';this.paint();
  // Rendering can synchronously run host getters; recheck immediately before post.
  if(!this.current(token)||this.gate(true)||!equal(c.data,this.candidate())){
   this.superseded.add(rid);this.request=null;this.flight=null;this.note='前像或共同状态已变化，未发送请求。';this.paint();return;
  }
  try{
   await this.v.live.post('/api/pets/revive/all',body);
   if(this.current(token)&&this.request?.request_id===rid&&!this.operation){this.unknown=true;this.note='请求已返回，逐只结果仍待同步；不会重发。'}
  }catch(error){
   if(this.current(token)&&this.request?.request_id===rid&&!this.operation){
    if(error?.serverRejected){this.superseded.add(rid);this.request=null;this.note='网关未提交全体复活：'+error.message}
    else{this.unknown=true;this.note='发送结果未明，请同步当前连接；不会重发。'}
   }
  }finally{if(this.flight===token){this.flight=null;if(this.current(token))this.paint()}}
 }
 paint(){
  if(this.choice&&!this.choiceValid()){this.choice=null;this.note='口袋、报价、金币或服务已变化，请重新预览。'}
  const q=this.candidate(),gate=this.gate(),op=this.operation||this.history,preview=this.choice?.data;
  this.$('preview').disabled=!!gate||!q;this.$('confirm').disabled=!!gate||!preview||!preview.quote.affordable;this.$('cancel').disabled=!this.choice&&!this.busy;
  this.$('summary').textContent=q?`全部 ${q.quote.targets.length} 只 · 当前预计合计 ${q.quote.quoted_total} GP · 最高总费 ${q.quote.maximum_total_fee} GP · 当前金币 ${q.gold} GP。费率可能变化，逐只执行，可能仅有部分结果；已发不可取消。${q.quote.affordable?'':' 余额不足以覆盖最高总费。'}`:'等待全部口袋的完整可信报价；不会选择子集提交。';
  const rows=op?.targets||preview?.quote.targets||q?.quote.targets||[];
  this.$('targets').replaceChildren(...rows.map(row=>{
   const el=document.createElement('li'),pet=this.world?.pets?.[`1:${row.pocket_slot}`];
   const status=row.status==='confirmed'?`已确认，实际 ${row.observed_debit} GP`:row.status==='conflict'?`结果冲突，实际扣款 ${row.observed_debit===null?'待核':row.observed_debit+' GP'}`:op?'尚未观察完整结果':'待确认';
   el.textContent=`口袋槽 ${row.pocket_slot} · ${pet?.generation===row.source_generation?pet.name||'宠物':'原目标'} · 等级 ${row.level} · 预计 ${row.fee} GP · 最高 ${row.maximum_fee} GP · ${status}`;return el;
  }));
  const seen=op?.targets.filter(t=>t.a4_sequence!==null).length||0;
  this.$('status').textContent=[op?`${op===this.history?'上次历史记录，不确认当前结果。 ':''}已观察 ${seen}/${op.targets.length}，${seen<op.targets.length?'其余待同步。 ':''}${labels[op.status]}${op.status==='conflict'&&op.partial_observed&&!seen?' 已观察未归属于本次目标的宠物结果，需核对；不计为目标复活成功。':''}${op.pending_gold?' 已观察金币变化，尚未配对宠物结果。':''}`:'',this.note,gate].filter(Boolean).join(' ');
 }
}
root.PetReviveAllUI=PetReviveAllUI;
})(window);
