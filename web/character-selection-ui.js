/* Manager character selection. Only authoritative state can complete map entry. */
(function(root){
'use strict';
const TYPES=['迪特','简','芬莉','波伊'];
const integer=(value,min=0)=>Number.isSafeInteger(value)&&value>=min;
const object=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
let serial=0;
class CharacterSelectionUI {
 constructor({container,onSelect,onCancel}){
  if(!container?.ownerDocument)throw TypeError('Character selection requires a DOM container');
  this.container=container;this.onSelect=onSelect;this.onCancel=onCancel;
  this.generation=0;this.epoch=null;this.selection=null;this.selectedSlot=null;this.flight=null;this.cancelFlight=null;this.submitted=false;this.uncertain=false;this.note='';this.visible=false;this.valid=false;
  const document=container.ownerDocument,prefix=`character-selection-${++serial}`;
  const make=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node};
  this.panel=make('section');this.panel.className='character-selection-panel';this.panel.setAttribute('aria-label','选择游戏角色');
  this.fieldset=make('fieldset');this.legend=make('legend','请选择角色');this.fieldset.appendChild(this.legend);
  this.slots=Array.from({length:3},(_,slot)=>{
   const row=make('div'),label=make('label'),input=make('input'),text=make('span');
   row.className='character-selection-slot';input.type='radio';input.name=prefix;input.value=String(slot);input.id=`${prefix}-slot-${slot}`;label.htmlFor=input.id;
   input.onchange=()=>{if(input.checked)this.selectSlot(slot)};label.appendChild(input);label.appendChild(text);row.appendChild(label);this.fieldset.appendChild(row);
   return {row,label,input,text};
  });
  this.status=make('p');this.status.id=`${prefix}-status`;this.status.setAttribute('role','status');this.status.setAttribute('aria-live','polite');this.status.setAttribute('aria-atomic','true');this.fieldset.setAttribute('aria-describedby',this.status.id);
  this.confirmButton=make('button','进入游戏');this.confirmButton.type='button';this.confirmButton.onclick=()=>this.confirm();
  this.cancelButton=make('button','取消选角');this.cancelButton.type='button';this.cancelButton.onclick=()=>this.cancel();
  this.panel.appendChild(this.fieldset);this.panel.appendChild(this.status);this.panel.appendChild(this.confirmButton);this.panel.appendChild(this.cancelButton);container.replaceChildren(this.panel);this.paint();
 }
 reset(){
  this.generation++;this.selection=null;this.selectedSlot=null;this.selectedName=null;this.flight=null;this.cancelFlight=null;this.submitted=false;this.uncertain=false;this.note='';this.valid=false;this.templateStatus=null;this.templatesLocked=false;this.creationOperation=null;
 }
 setState(state){
  if(!object(state))state={};
  // The adapter owns stream/event ordering; older epochs also fail closed here.
  if(integer(this.epoch)&&integer(state.epoch)&&state.epoch<this.epoch)return;
  const selection=state.character_selection;
  const visible=state.phase==='selecting'&&object(selection);
  const same=visible&&this.visible&&this.epoch===state.epoch&&this.selection?.selection_id===selection.selection_id;
  if(visible&&this.visible&&this.epoch===state.epoch&&integer(selection.selection_id,1)&&selection.selection_id<this.selection?.selection_id)return;
  if(!same)this.reset();
  this.epoch=state.epoch;this.visible=visible;
  if(!visible){this.paint();return}
  const rows=selection.characters;
  this.templateStatus=selection.creation_templates?.status??null;
  this.templatesLocked=selection.creation_templates!=null&&this.templateStatus!=='ready';
  const op=selection.creation_operation??state.creation_operation;
  if(object(op)&&op.epoch===state.epoch&&op.selection_id===selection.selection_id){
   const old=this.creationOperation,rank=status=>({prepared:0,queued:0,pending:1,unconfirmed:2,created_unverified:3,name_taken:3,slot_occupied:3,cancelled:3}[status]??4);
   if(!old||old.request_id===op.request_id&&rank(op.status)>=rank(old.status)&&(!old.sent||op.status!=='cancelled')&&(!['unconfirmed','created_unverified','name_taken','slot_occupied','cancelled'].includes(old.status)||old.status===op.status))this.creationOperation={request_id:op.request_id,status:op.status,sent:old?.sent===true||op.sent===true};
  }
  this.valid=integer(state.epoch)&&selection.epoch===state.epoch&&integer(selection.selection_id,1)&&['waiting','submitted'].includes(selection.status)&&Array.isArray(rows)&&rows.length<=3&&rows.every(row=>object(row)&&integer(row.slot)&&row.slot<=2&&typeof row.name==='string'&&row.name.length>0)&&new Set(rows.map(row=>row.slot)).size===rows.length;
  // Keep only scalar presentation/identity data; callers retain their state unchanged.
  this.selection={epoch:selection.epoch,selection_id:selection.selection_id,status:selection.status,characters:this.valid?rows.map(({slot,name,type,level})=>({slot,name,type,level})):[]};
  if(!this.valid){this.generation++;this.flight=null;this.selectedSlot=null;this.note='角色列表状态无效，请刷新状态后再选择。'}
  else if(selection.status==='submitted'){
   this.submitted=true;this.flight=null;this.uncertain=false;if(!this.cancelFlight)this.note='';
  }
  if(this.selectedSlot!==null&&!this.selection.characters.some(row=>row.slot===this.selectedSlot&&row.name===this.selectedName)){this.selectedSlot=null;this.selectedName=null}
  this.paint();
 }
 creationLocked(){return !!this.creationOperation&&!['name_taken','slot_occupied','cancelled'].includes(this.creationOperation.status)}
 locked(){return !this.visible||!this.valid||this.templatesLocked||this.creationLocked()||this.submitted||this.uncertain||!!this.flight||!!this.cancelFlight}
 selectSlot(slot){
  if(this.locked())return;
  const row=this.selection.characters.find(row=>row.slot===slot);
  if(!row)return;
  this.selectedSlot=slot;this.selectedName=row.name;this.note='';this.paint();
 }
 owns(token){return this.visible&&this.generation===token.generation&&this.epoch===token.epoch&&this.selection?.selection_id===token.selection_id}
 async confirm(){
  if(this.locked()||typeof this.onSelect!=='function')return;
  const row=this.selection.characters.find(row=>row.slot===this.selectedSlot&&row.name===this.selectedName);
  if(!row)return;
  const body={epoch:this.epoch,selection_id:this.selection.selection_id,slot:row.slot,name:row.name};
  const token={...body,generation:this.generation};this.flight=token;this.note='正在提交角色选择，请等待服务器状态。';this.paint();
  try{
   await this.onSelect(body);
   if(!this.owns(token)||this.flight!==token)return;
   this.submitted=true;this.note='选择已提交，等待服务器入图状态。';
  }catch(error){
   if(!this.owns(token)||this.flight!==token)return;
   if(error?.serverRejected===true){this.selectedSlot=null;this.selectedName=null;this.note=`选择未完成：${String(error.message||'服务器拒绝请求')}。请核对角色列表后重新选择。`}
   else{this.uncertain=true;this.note='选择结果不明，请刷新状态；不会自动重发。'}
  }finally{
   if(this.owns(token)&&this.flight===token){this.flight=null;this.paint()}
  }
 }
 async cancel(){
  if(!this.visible||this.cancelFlight||typeof this.onCancel!=='function')return;
  // Logout supersedes any in-flight select, even if its HTTP response arrives later.
  this.generation++;this.flight=null;this.selectedSlot=null;this.selectedName=null;
  const token={generation:this.generation,epoch:this.epoch,selection_id:this.selection?.selection_id};this.cancelFlight=token;this.note='正在取消选角，等待下线状态。';this.paint();
  try{await this.onCancel({epoch:token.epoch,selection_id:token.selection_id});if(this.owns(token)&&this.cancelFlight===token){this.note='已请求取消选角，等待下线状态。';this.paint()}}
  catch(error){if(this.owns(token)&&this.cancelFlight===token){this.note='下线尚未确认，请刷新状态后检查连接；不会自动重发。';this.paint()}}
 }
 paint(){
  this.panel.hidden=!this.visible;this.container.hidden=!this.visible;
  const locked=this.locked(),rows=this.selection?.characters||[];
  this.fieldset.disabled=locked;this.panel.setAttribute('aria-busy',String(!!this.flight||!!this.cancelFlight||this.submitted));
  this.slots.forEach(({input,text,label},slot)=>{
   const row=rows.find(row=>row.slot===slot);
   input.hidden=!row;input.disabled=locked||!row;input.checked=!!row&&this.selectedSlot===slot;
   // The public roster supplies a character type, not hair or worn gear.
   // This selects a fixed CSS illustration only. Do not infer a choice.
   const known=row&&integer(row.type)&&row.type<TYPES.length;
   label.setAttribute('data-entry-type',known?String(row.type):'');
   const type=row&&(known?TYPES[row.type]:`类型 ${typeof row.type==='number'?row.type:'未知'}`);
   text.textContent=row?`槽 ${slot} · ${row.name} · ${type} · 等级 ${integer(row.level)?row.level:'未知'}`:`槽 ${slot} · ${this.valid?'空槽':'等待角色列表'}`;
  });
  this.confirmButton.disabled=locked||this.selectedSlot===null||typeof this.onSelect!=='function';this.cancelButton.disabled=!this.visible||!!this.cancelFlight||typeof this.onCancel!=='function';
  this.status.textContent=!this.visible?'':this.note||(this.creationLocked()?'当前创建请求尚未完成，请等待新角色列表；也可取消选角。':this.templatesLocked?(this.templateStatus==='loading'?'正在读取角色模板，请等待；也可取消选角。':'角色模板尚未就绪，可取消选角后重新开始。'):this.submitted?'选择已提交，等待服务器入图状态。':rows.length?'请选择一个角色，再点击“进入游戏”。':'当前没有可选择的角色，可以取消选角。');
 }
}
if(typeof module==='object'&&module.exports)module.exports=CharacterSelectionUI;
if(root)root.CharacterSelectionUI=CharacterSelectionUI;
})(typeof window==='undefined'?null:window);
