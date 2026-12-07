(() => {
'use strict';
const copy = value => JSON.parse(JSON.stringify(value));
const equal = (a,b) => JSON.stringify(a)===JSON.stringify(b);
const terminal = new Set(['confirmed','rejected','conflict','unconfirmed']);
const labels = {pending:'等待服务器完整确认；发送后无法撤销。',confirmed:'服务器已确认召唤。',rejected:'服务器拒绝了本次召唤。',conflict:'宠物状态发生冲突，请同步后核对。',unconfirmed:'召唤结果未确认，请同步当前宠物状态；不会自动重发。'};
class PetUI {
 constructor(view){
  this.v=view;this.world=null;this.selection=null;this.sending=false;this.flight=null;this.message='等待服务器同步';
  this.el=id=>document.getElementById(id);
  this.el('pet-summon-source').onchange=()=>this.select();
  this.el('pet-summon-target').onchange=()=>this.select();
  this.el('pet-summon-confirm').onclick=()=>this.submit();
  this.el('pet-summon-cancel').onclick=()=>{this.selection=null;this.message=this.busy?'已关闭选择，已发送的召唤仍等待服务器结果。':'已取消选择，未发送请求。';this.paint()};
  this.paint();
 }
 get busy(){return this.sending||['pending','conflict','unconfirmed'].includes(this.world?.pet_operation?.status)}
 current(c){return this.world===c.world&&this.v.live.epoch===c.epoch&&this.v.live.generation===c.stream}
 sourceSupported(p){return p?.storage===1&&Number.isInteger(p.slot)&&p.slot>=0&&p.slot<20&&Number.isSafeInteger(p.generation)&&p.generation>0&&p.variant===0&&Number.isInteger(p.equipment_slots)&&p.equipment_slots>=0&&p.equipment_slots<=3&&Number.isInteger(p.hp)&&p.hp>0&&p.status!==1}
 gate(){
  const w=this.world,p=w?.player;
  if(!this.v.live.ready||!w||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return '等待完整入图同步';
  if(!Number.isInteger(p?.hp)||!Number.isInteger(p?.max_hp)||p.hp<=0||p.hp>p.max_hp||p.status===1)return '角色未处于可操作的存活状态';
  if(this.busy)return this.sending||this.world?.pet_operation?.status==='pending'?'正在等待召唤结果':'请同步当前连接并核对宠物状态';
  if(['pending','conflict','unconfirmed'].includes(w.inventory_operation?.status)||w.skill_operation?.status==='pending'||w.shop_operation?.status==='pending'||Object.keys(w.pickup_pending||{}).length||this.v.live.pending?.size||w.combat?.target||window.npcUI?.flow?.pending||window.npcUI?.flow?.uncertain||window.shopUI?.locked()||window.inventoryTransferUI?.locked()||window.npcUI?.busy||window.gameplay?.busy)return '请先结束当前操作并等待状态同步';
  return '';
 }
 validSelection(){
  const s=this.selection;
  return s&&this.current(s)&&this.sourceSupported(s.source)&&equal(this.world.pets?.[`1:${s.pocket}`],s.source)&&!this.world.pets?.[`0:${s.active}`];
 }
 select(){
  if(this.gate())return;
  const source=this.el('pet-summon-source').value,target=this.el('pet-summon-target').value;
  this.selection=null;
  if(/^(?:[0-9]|1[0-9])$/.test(source)&&/^[0-2]$/.test(target)){
   const pocket=Number(source),active=Number(target),row=this.world.pets?.[`1:${pocket}`];
   if(this.sourceSupported(row)&&!this.world.pets?.[`0:${active}`])this.selection={world:this.world,epoch:this.v.live.epoch,stream:this.v.live.generation,pocket,active,source:copy(row)};
  }
  this.message=this.selection?'已选择宠物和空出战槽，请确认召唤。':'请选择可召唤的口袋宠物和空出战槽。';this.paint();
 }
 sync(state){
  const flight=this.flight,keep=flight&&flight.epoch===this.v.live.epoch,old=this.world?.pet_operation;
  this.world=state?.world||null;this.selection=null;this.sending=!!keep;
  if(keep&&this.world&&!this.world.pet_operation&&old)this.world.pet_operation=copy(old);
  if(!keep)this.flight=null;
  this.message='请选择口袋宠物和空出战槽。';this.paint();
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
  if(!op||op.kind!=='pet_summon'||op.epoch!==this.v.live.epoch||!Object.hasOwn(labels,op.status)||typeof op.request_id!=='string'||!Number.isInteger(op.pocket_slot)||op.pocket_slot<0||op.pocket_slot>19||!Number.isInteger(op.active_slot)||op.active_slot<0||op.active_slot>2||!Number.isSafeInteger(op.source_generation)||op.source_generation<=0)return false;
  const old=this.world.pet_operation;
  if(old?.request_id===op.request_id&&terminal.has(old.status))return true;
  this.world.pet_operation=copy(op);return true;
 }
 async submit(){
  if(this.gate()||!this.validSelection()){this.message='宠物或出战槽已变化，请重新选择。';this.paint();return}
  const s=this.selection,id=crypto.randomUUID(),body={epoch:s.epoch,request_id:id,pocket_slot:s.pocket,active_slot:s.active,expected_source:copy(s.source),expected_target:null};
  const previousOperation=this.world.pet_operation||null;
  const pending={kind:'pet_summon',request_id:id,pocket_slot:s.pocket,active_slot:s.active,source_generation:s.source.generation,epoch:s.epoch,status:'pending'};
  let refreshStarted=false;
  this.flight=s;this.sending=true;this.world.pet_operation=pending;this.paint();
  try{
   const result=await this.v.live.post('/api/pets/summon',body);
   if(!this.current(s))return;
   if(this.world.pet_operation?.request_id===id&&(result?.request_id!==id||result?.pocket_slot!==s.pocket||result?.active_slot!==s.active||result?.source_generation!==s.source.generation||!this.apply(result)))throw Error('Invalid summon receipt');
  }catch(error){
   if(!this.current(s)||this.world.pet_operation?.request_id!==id||terminal.has(this.world.pet_operation.status))return;
   if(error.serverRejected){this.world.pet_operation=previousOperation;this.message='网关未提交召唤：'+error.message}
   else{this.apply({...pending,status:'unconfirmed'});this.message='请求未取得完整确认，正在同步当前状态。'}
   this.paint();
   try{refreshStarted=true;await this.v.live.refresh()}catch{
    if(this.current(s)&&this.world.pet_operation?.request_id===id&&this.world.pet_operation.status==='unconfirmed')this.message='同步未完成，请使用“同步当前连接”核对；不要重复提交。';
   }
  }finally{
   if(this.flight===s){
    this.flight=null;this.sending=false;this.selection=null;
    if(!refreshStarted&&!this.current(s)&&this.world&&this.v.live.epoch===s.epoch){
     if(this.world.pet_operation?.request_id===id&&this.world.pet_operation.status==='pending')this.apply({...pending,status:'unconfirmed'});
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
  this.el('pet-summon-confirm').disabled=!!reason||!this.validSelection();
  this.el('pet-summon-cancel').disabled=!this.selection;
  const op=this.world?.pet_operation;
  this.el('pet-summon-status').textContent=[labels[op?.status]||'',reason||this.message].filter(Boolean).join(' ');
  window.gameplay?.paint();window.shopUI?.paint();window.npcUI?.paint();window.inventoryTransferUI?.paint();
 }
}
window.PetUI=PetUI;
})();
