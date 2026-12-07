(() => {
'use strict';
const copy = value => JSON.parse(JSON.stringify(value));
const equal = (a,b) => JSON.stringify(a)===JSON.stringify(b);
const terminal = new Set(['confirmed','rejected','conflict','unconfirmed']);
const actions = {pet_summon:'召唤',pet_recall:'收回'};
const labels = {pending:'等待服务器完整确认{action}；发送后无法撤销。',confirmed:'服务器已确认{action}。',rejected:'服务器拒绝了本次{action}。',conflict:'{action}状态发生冲突，请同步后核对。',unconfirmed:'{action}结果未确认，请同步当前宠物状态；不会自动重发。'};
class PetUI {
 constructor(view){
  this.v=view;this.world=null;this.selection=null;this.sending=false;this.flight=null;this.message='等待服务器同步';
  this.el=id=>document.getElementById(id);
  this.el('pet-summon-source').onchange=()=>this.select();
  this.el('pet-summon-target').onchange=()=>this.select();
  this.el('pet-summon-confirm').onclick=()=>this.submit();
  this.el('pet-recall-source').onchange=()=>this.select('pet_recall');
  this.el('pet-recall-confirm').onclick=()=>this.submit('pet_recall');
  for(const kind of ['summon','recall'])this.el(`pet-${kind}-cancel`).onclick=()=>{this.selection=null;this.message=this.busy?'已关闭选择，已发送的宠物操作仍等待服务器结果。':'已取消选择，未发送请求。';this.paint()};
  this.paint();
 }
 get busy(){return this.sending||['pending','conflict','unconfirmed'].includes(this.world?.pet_operation?.status)}
 current(c){return this.world===c.world&&this.v.live.epoch===c.epoch&&this.v.live.generation===c.stream}
 sourceSupported(p){return p?.storage===1&&Number.isInteger(p.slot)&&p.slot>=0&&p.slot<20&&Number.isSafeInteger(p.generation)&&p.generation>0&&p.variant===0&&Number.isInteger(p.equipment_slots)&&p.equipment_slots>=0&&p.equipment_slots<=3&&Number.isInteger(p.hp)&&p.hp>0&&p.status!==1}
 recallSupported(p){return p?.storage===0&&Number.isInteger(p.slot)&&p.slot>=0&&p.slot<3&&Number.isSafeInteger(p.generation)&&p.generation>0&&[0,1].includes(p.variant)&&Number.isInteger(p.equipment_slots)&&p.equipment_slots>=0&&p.equipment_slots<=3}
 firstPocket(){for(let slot=0;slot<20;slot++)if(!this.world?.pets?.[`1:${slot}`])return slot;return null}
 gate(){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图同步';
  if(!Number.isInteger(p?.hp)||!Number.isInteger(p?.max_hp)||p.hp<=0||p.hp>p.max_hp||p.status===1)return '角色未处于可操作的存活状态';
  if(this.busy)return this.sending||this.world?.pet_operation?.status==='pending'?'正在等待宠物操作结果':'请同步当前连接并核对宠物状态';
  if(['pending','conflict','unconfirmed'].includes(w.inventory_operation?.status)||w.skill_operation?.status==='pending'||w.shop_operation?.status==='pending'||Object.keys(w.pickup_pending||{}).length||this.v.live.pending?.size||w.combat?.target||window.npcUI?.flow?.pending||window.npcUI?.flow?.uncertain||window.shopUI?.locked()||window.inventoryTransferUI?.locked()||window.npcUI?.busy||window.gameplay?.busy)return '请先结束当前操作并等待状态同步';
  return '';
 }
 validSelection(){
  const s=this.selection;
  if(!s||!this.current(s))return false;
  if(s.kind==='pet_recall')return this.recallSupported(s.source)&&s.source.slot===s.active&&equal(this.world.pets?.[`0:${s.active}`],s.source)&&this.firstPocket()!==null;
  return this.sourceSupported(s.source)&&equal(this.world.pets?.[`1:${s.pocket}`],s.source)&&!this.world.pets?.[`0:${s.active}`];
 }
 select(kind='pet_summon'){
  if(this.gate())return;
  if(kind==='pet_recall'){
   this.selection=null;const value=this.el('pet-recall-source').value,active=Number(value),row=this.world.pets?.[`0:${active}`],pocket=this.firstPocket();
   if(/^[0-2]$/.test(value)&&this.recallSupported(row)&&row.slot===active&&pocket!==null)this.selection={kind,world:this.world,epoch:this.v.live.epoch,stream:this.v.live.generation,pocket,active,source:copy(row)};
   this.message=this.selection?'已选择出战宠物，请确认收回。':pocket===null?'口袋已满，无法收回；请先腾出空位。':'请选择可收回的出战宠物。';this.paint();return;
  }
  const source=this.el('pet-summon-source').value,target=this.el('pet-summon-target').value;
  this.selection=null;
  if(/^(?:[0-9]|1[0-9])$/.test(source)&&/^[0-2]$/.test(target)){
   const pocket=Number(source),active=Number(target),row=this.world.pets?.[`1:${pocket}`];
   if(this.sourceSupported(row)&&!this.world.pets?.[`0:${active}`])this.selection={kind,world:this.world,epoch:this.v.live.epoch,stream:this.v.live.generation,pocket,active,source:copy(row)};
  }
  this.message=this.selection?'已选择宠物和空出战槽，请确认召唤。':'请选择可召唤的口袋宠物和空出战槽。';this.paint();
 }
 sync(state){
  const flight=this.flight,keep=flight&&flight.epoch===this.v.live.epoch,old=this.world?.pet_operation;
  this.world=state?.world||null;this.selection=null;this.sending=!!keep;
  if(keep&&this.world){
   const incoming=this.world.pet_operation;
   this.world.pet_operation=old?copy(old):null;
   if(incoming)this.apply(incoming);
  }
  if(!keep)this.flight=null;
  this.message='请选择宠物进行召唤或收回。';this.paint();
 }
 clear(){this.world=null;this.selection=null;this.sending=false;this.flight=null;this.message='等待服务器同步';this.paint()}
 event(e){
  if(e.type==='phase'&&e.phase!=='online'){this.selection=null;this.paint();return}
  if(e.type==='pet_operation'){
   if(e.epoch!==this.v.live.epoch||e.operation?.epoch!==e.epoch||!this.world)return;
   this.apply(e.operation);this.paint();return;
  }
  if(e.type==='owner_pets'&&!this.validSelection())this.selection=null;
  this.paint();
 }
 apply(op){
  if(!this.world||!op||typeof op!=='object'||Array.isArray(op)||typeof op.kind!=='string'||!Object.hasOwn(actions,op.kind)||!Number.isSafeInteger(op.epoch)||op.epoch<0||op.epoch!==this.v.live.epoch||typeof op.status!=='string'||!Object.hasOwn(labels,op.status)||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!Number.isInteger(op.pocket_slot)||op.pocket_slot<0||op.pocket_slot>19||!Number.isInteger(op.active_slot)||op.active_slot<0||op.active_slot>2||!Number.isSafeInteger(op.source_generation)||op.source_generation<=0)return false;
  // Recall starts with a preview; the first server receipt fixes its destination.
  const old=this.world.pet_operation,provisional=this.flight?.request_id===op.request_id&&!this.flight.receiptReceived;
  if(this.flight?.request_id===op.request_id&&(this.flight.kind!==op.kind||this.flight.active!==op.active_slot||this.flight.source.generation!==op.source_generation))return false;
  if(old?.request_id===op.request_id){
   if(old.kind!==op.kind||old.active_slot!==op.active_slot||old.source_generation!==op.source_generation||(old.pocket_slot!==op.pocket_slot&&(op.kind==='pet_summon'||!provisional)))return false;
   if(terminal.has(old.status)){this.finishFlight(old);return true;}
  }
  if(this.flight?.request_id===op.request_id)this.flight.receiptReceived=true;
  this.world.pet_operation=copy(op);this.finishFlight(op);return true;
 }
 finishFlight(op){
  if(this.flight?.request_id===op.request_id&&terminal.has(op.status)){
   this.flight=null;this.sending=false;this.selection=null;
  }
 }
 async submit(kind='pet_summon'){
  if(this.gate()||!this.validSelection()||this.selection.kind!==kind){this.message='宠物或出战槽已变化，请重新选择。';this.paint();return}
  const s=this.selection,id=crypto.randomUUID(),body={epoch:s.epoch,request_id:id,active_slot:s.active,expected_source:copy(s.source)};
  if(kind==='pet_summon')Object.assign(body,{pocket_slot:s.pocket,expected_target:null});
  const previousOperation=this.world.pet_operation||null;
  const pending={kind,request_id:id,pocket_slot:s.pocket,active_slot:s.active,source_generation:s.source.generation,epoch:s.epoch,status:'pending'};
  let refreshStarted=false;
  s.request_id=id;s.receiptReceived=false;
  this.flight=s;this.sending=true;this.world.pet_operation=pending;this.paint();
  try{
   const result=await this.v.live.post(kind==='pet_recall'?'/api/pets/recall':'/api/pets/summon',body);
   if(!this.current(s))return;
   if(this.world.pet_operation?.request_id===id&&(result?.kind!==kind||result?.request_id!==id||(kind==='pet_summon'&&result?.pocket_slot!==s.pocket)||result?.active_slot!==s.active||result?.source_generation!==s.source.generation||!this.apply(result)))throw Error('Invalid pet operation receipt');
  }catch(error){
   if(!this.current(s)||this.world.pet_operation?.request_id!==id||terminal.has(this.world.pet_operation.status))return;
   if(error.serverRejected){this.world.pet_operation=previousOperation;this.message='网关未提交'+actions[kind]+'：'+error.message}
   else{this.apply({...this.world.pet_operation,status:'unconfirmed'});this.message='请求未取得完整确认，正在同步当前状态。'}
   this.paint();
   try{refreshStarted=true;await this.v.live.refresh()}catch{
    if(this.current(s)&&this.world.pet_operation?.request_id===id&&this.world.pet_operation.status==='unconfirmed'){
     this.message='同步未完成，请使用“同步当前连接”核对；不要重复提交。';this.paint();
    }
   }
  }finally{
   if(this.flight===s){
    this.flight=null;this.sending=false;this.selection=null;
    if(!refreshStarted&&!this.current(s)&&this.world&&this.v.live.epoch===s.epoch){
     if(this.world.pet_operation?.request_id===id&&this.world.pet_operation.status==='pending')this.apply({...this.world.pet_operation,status:'unconfirmed'});
     try{await this.v.live.refresh()}catch{if(this.v.live.epoch===s.epoch&&this.v.live.generation===s.stream)this.message='同步未完成，请核对宠物状态后再操作。'}
    }
    this.paint();
   }
  }
 }
 paint(){
  const source=this.el('pet-summon-source'),target=this.el('pet-summon-target'),keepSource=source.value,keepTarget=target.value;
  const option=(value,text)=>{const o=document.createElement('option');o.value=value;o.textContent=text;return o};
  source.replaceChildren(option('','请选择宠物'));
  for(let slot=0;slot<20;slot++){const p=this.world?.pets?.[`1:${slot}`];if(!p)continue;const o=option(String(slot),`槽 ${slot} · ${p.name||'宠物 #'+p.resource} · Lv.${p.level??'?'} · HP ${p.hp}/${p.max_hp}`);o.disabled=!this.sourceSupported(p);source.append(o)}
  target.replaceChildren(option('','请选择空出战槽'));
  for(let slot=0;slot<3;slot++){const p=this.world?.pets?.[`0:${slot}`],o=option(String(slot),`出战槽 ${slot+1}${p?' · 已占用':' · 空'}`);o.disabled=!!p;target.append(o)}
  source.value=keepSource;target.value=keepTarget;
  const reason=this.gate();source.disabled=target.disabled=!!reason;
  const recall=this.el('pet-recall-source'),keepRecall=recall.value;
  recall.replaceChildren(option('','请选择出战宠物'));
  for(let slot=0;slot<3;slot++){const p=this.world?.pets?.[`0:${slot}`];if(!p)continue;const o=option(String(slot),`出战槽 ${slot+1} · ${p.name||'宠物 #'+p.resource} · HP ${p.hp}/${p.max_hp}`);o.disabled=!this.recallSupported(p);recall.append(o)}
  recall.value=keepRecall;const pocket=this.firstPocket();recall.disabled=!!reason||pocket===null;
  for(const action of ['summon','recall']){
   this.el(`pet-${action}-confirm`).disabled=!!reason||!this.validSelection()||this.selection?.kind!==`pet_${action}`;
   this.el(`pet-${action}-cancel`).disabled=this.selection?.kind!==`pet_${action}`;
  }
  const op=this.world?.pet_operation,operationLabel=Object.hasOwn(actions,op?.kind||'')?(labels[op.status]||'').replace('{action}',actions[op.kind]):'';
  const status=[operationLabel,reason,(!reason||/^(网关未提交|同步未完成)/.test(this.message))?this.message:''].filter(Boolean).join(' ');
  this.el('pet-summon-status').textContent=status;
  this.el('pet-recall-status').textContent=status;
  this.el('pet-recall-preview').textContent=this.world?.pets_snapshot_complete!==true?'等待口袋同步。':pocket===null?'口袋已满（20/20），无法收回。':`当前首空口袋槽 ${pocket}（预览）；实际位置由服务器决定，收到完整确认前不代表收回成功。`;
  window.gameplay?.paint();window.shopUI?.paint();window.npcUI?.paint();window.inventoryTransferUI?.paint();
 }
}
window.PetUI=PetUI;
})();
