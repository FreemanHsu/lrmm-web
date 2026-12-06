/* Local creation preparation. Only synchronized operation state reports outcomes. */
(function(root){
'use strict';
const TYPES=['迪特','简','芬莉','波伊'];
const HEADS=[[8569,23017,22176],[10719,23938,32736],[5624,19848,19008],[605,21928,24288]];
const STATS=['str','dex','aim','luck'],LABELS={str:'力量',dex:'敏捷',aim:'准确',luck:'幸运'};
const integer=(n,min=0,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(n)&&n>=min&&n<=max;
const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const uuid=x=>typeof x==='string'&&x.length===36&&/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(x);
const nameValid=x=>typeof x==='string'&&x.length>=2&&x.length<=12&&!/[^A-Za-z0-9]/.test(x);
const statuses=['prepared','queued','pending','created_unverified','name_taken','slot_occupied','unconfirmed','cancelled'];
const rank=status=>({prepared:0,queued:0,pending:1,unconfirmed:2,created_unverified:3,name_taken:3,slot_occupied:3,cancelled:3}[status]);
function templates(rows){
 if(!Array.isArray(rows)||rows.length!==4)return null;
 const keys=['type',...STATS,'points'].sort().join(',');
 if(!rows.every((row,i)=>object(row)&&Object.keys(row).sort().join(',')===keys&&row.type===i&&[...STATS,'points'].every(k=>integer(row[k],0,65535))))return null;
 return rows.map(row=>({...row}));
}
function roster(rows){
 if(!Array.isArray(rows)||rows.length>3)return null;
 const result=[];
 for(const row of rows){
  if(!object(row)||!integer(row.slot,0,2)||typeof row.name!=='string'||!row.name||/[\0\ufffd]/.test(row.name)||!integer(row.type,0,255)||!integer(row.level,0,65535)||!integer(row.status,0,255)||!integer(row.status_time,0,0xffffffff)||!Array.isArray(row.stats)||row.stats.length!==3||!row.stats.every(n=>integer(n,0,65535))||!Array.isArray(row.pets)||row.pets.length>255||!row.pets.every(p=>object(p)&&integer(p.slot,0,255)&&integer(p.resource,0,65535)))return null;
  result.push({slot:row.slot,name:row.name,type:row.type,level:row.level,stats:[...row.stats],status:row.status,status_time:row.status_time,pets:row.pets.map(p=>({slot:p.slot,resource:p.resource}))});
 }
 return new Set(result.map(r=>r.slot)).size===result.length?result:null;
}
let serial=0;
class CharacterCreationUI {
 constructor({container,onTemplates,onCreate}){
  if(!container?.ownerDocument)throw TypeError('Character creation requires a DOM container');
  this.container=container;this.onTemplates=onTemplates;this.onCreate=onCreate;
  this.epoch=null;this.identity=null;this.selection=null;this.visible=false;this.valid=false;this.generation=0;this.retired=new Set();this.previous=null;this.lastResult=null;this.unavailable=false;this.resetSession();
  const doc=container.ownerDocument,prefix=`character-creation-${++serial}`;
  const make=(tag,text)=>{const el=doc.createElement(tag);if(text!==undefined)el.textContent=text;return el};
  const button=(text,fn)=>{const el=make('button',text);el.type='button';el.onclick=fn;return el};
  this.panel=make('section');this.panel.className='character-creation-panel';this.panel.setAttribute('aria-label','准备创建角色');
  this.slotFieldset=make('fieldset');this.slotFieldset.appendChild(make('legend','选择一个空槽'));
  this.slots=Array.from({length:3},(_,slot)=>{
   const label=make('label'),input=make('input'),text=make('span');input.type='radio';input.name=prefix+'-slot';input.value=String(slot);input.id=prefix+'-slot-'+slot;label.htmlFor=input.id;
   input.onchange=()=>{if(input.checked)this.selectSlot(slot)};label.appendChild(input);label.appendChild(text);this.slotFieldset.appendChild(label);return {label,input,text};
  });
  this.prepareButton=button('准备创建角色',()=>this.prepare());
  this.form=make('fieldset');this.form.appendChild(make('legend','角色创建草稿'));
  const typeLabel=make('label','角色类型');this.typeInput=make('select');this.typeInput.id=prefix+'-type';typeLabel.htmlFor=this.typeInput.id;
  TYPES.forEach((text,value)=>{const option=make('option',text);option.value=String(value);this.typeInput.appendChild(option)});
  this.typeInput.onchange=()=>this.selectType(Number(this.typeInput.value));this.form.appendChild(typeLabel);this.form.appendChild(this.typeInput);
  const headLabel=make('label','外观候选');this.headInput=make('select');this.headInput.id=prefix+'-head';headLabel.htmlFor=this.headInput.id;
  this.headOptions=Array.from({length:3},()=>{const el=make('option');this.headInput.appendChild(el);return el});this.headInput.onchange=()=>this.selectHead(Number(this.headInput.value));this.form.appendChild(headLabel);this.form.appendChild(this.headInput);
  this.preview=make('div');this.preview.className='character-creation-preview';this.previewImage=make('img');this.previewImage.alt='原版创建角色静态预览';this.previewImage.style&&(this.previewImage.style.imageRendering='pixelated');this.previewNote=make('p');this.preview.appendChild(this.previewImage);this.preview.appendChild(this.previewNote);this.form.appendChild(this.preview);
  this.statControls={};STATS.forEach(stat=>{
   const row=make('div'),label=make('span',LABELS[stat]),value=make('output'),minus=button('−',()=>this.allocate(stat,-1)),plus=button('+',()=>this.allocate(stat,1));
   minus.setAttribute('aria-label',`减少${LABELS[stat]}`);plus.setAttribute('aria-label',`增加${LABELS[stat]}`);row.appendChild(label);row.appendChild(minus);row.appendChild(value);row.appendChild(plus);this.form.appendChild(row);this.statControls[stat]={row,value,minus,plus};
  });
  this.remainingText=make('p');this.form.appendChild(this.remainingText);
  const nameLabel=make('label','角色名称');this.nameInput=make('input');this.nameInput.type='text';this.nameInput.id=prefix+'-name';this.nameInput.autocomplete='off';this.nameInput.spellcheck=false;nameLabel.htmlFor=this.nameInput.id;
  this.nameInput.oninput=()=>{if(this.draft&&!this.editLocked()){this.draft.name=this.nameInput.value;this.note='';this.paint()}};
  this.nameHint=make('p','当前仅支持 2–12 位 ASCII 字母和数字，保留大小写；名称还须由后端执行实际过滤和重名检查。');this.nameHint.id=prefix+'-name-hint';this.nameInput.setAttribute('aria-describedby',this.nameHint.id);
  this.form.appendChild(nameLabel);this.form.appendChild(this.nameInput);this.form.appendChild(this.nameHint);
  this.submitButton=button('提交创建请求',()=>this.submit());this.backButton=button('返回角色选择',()=>this.back());
  this.availability=make('p');this.resultStatus=make('p');this.resultStatus.setAttribute('role','status');this.status=make('p');this.status.setAttribute('role','status');this.status.setAttribute('aria-live','polite');this.status.setAttribute('aria-atomic','true');
  [this.slotFieldset,this.prepareButton,this.form,this.availability,this.status,this.resultStatus,this.submitButton,this.backButton].forEach(el=>this.panel.appendChild(el));container.replaceChildren(this.panel);this.paint();
 }
 resetDraft(){this.generation++;this.selectedSlot=null;this.draft=null;this.preparing=false;this.templateFlight=null;this.note=''}
 resetSession(){this.resetDraft();this.templateStatus=null;this.templates=null;this.templateRequested=false;this.blockedSlots=new Set();this.operation=null;this.createFlight=null;this.retired.clear()}
 setState(state){
  if(!object(state))state={};
  if(integer(this.epoch)&&integer(state.epoch)&&state.epoch<this.epoch)return;
  const selection=state.character_selection,visible=state.phase==='selecting'&&object(selection);
  if(visible&&this.identity?.epoch===state.epoch&&integer(selection.selection_id,1)&&selection.selection_id<this.identity.selection_id)return;
  const same=visible&&this.visible&&this.epoch===state.epoch&&this.selection?.selection_id===selection.selection_id;
  const sameIdentity=visible&&this.identity?.epoch===state.epoch&&this.identity.selection_id===selection.selection_id;
  if(this.epoch!==state.epoch||visible&&!sameIdentity)this.resetSession();else if(!same)this.resetDraft();
  if(visible)this.identity={epoch:state.epoch,selection_id:selection.selection_id};
  this.epoch=state.epoch;this.visible=visible;
  // Recovery facts survive event envelopes that omit them, including a new epoch.
  for(const [field,key] of [['creation_previous','previous'],['creation_last_result','lastResult'],['creation_unavailable','unavailable']]){
   if(object(selection)&&Object.hasOwn(selection,field))this[key]=selection[field];
   else if(Object.hasOwn(state,field))this[key]=state[field];
  }
  if(!visible){this.selection=null;this.valid=false;this.paint();return}
  const rows=roster(selection.characters);
  this.valid=integer(state.epoch)&&selection.epoch===state.epoch&&integer(selection.selection_id,1)&&selection.status==='waiting'&&rows!==null;
  const changed=same&&JSON.stringify(rows)!==JSON.stringify(this.selection.characters);
  if(changed||!this.valid)this.resetDraft();
  this.selection={epoch:selection.epoch,selection_id:selection.selection_id,status:selection.status,characters:rows||[]};
  if(!this.valid)this.note='角色列表状态无效或已提交，请等待正常状态同步。';
  if(this.valid&&object(selection.creation_templates))this.receiveTemplates(selection.creation_templates);
  this.receiveOperation(state.creation_operation??selection.creation_operation);
  this.paint();
 }
 receiveTemplates(snapshot){
  if(!['loading','ready','unavailable'].includes(snapshot.status))return;
  if(snapshot.status==='ready'){
   const next=templates(snapshot.templates);
   if(!next){this.resetDraft();this.templateStatus='unavailable';this.templates=null;this.note='创建模板不符合已核验的四类型顺序，请取消当前选角。';return}
   if(this.templates&&JSON.stringify(this.templates)!==JSON.stringify(next))this.resetDraft();
   this.templates=next;this.templateStatus='ready';this.templateFlight=null;
   if(this.preparing&&!this.draft&&this.empty(this.selectedSlot))this.newDraft(0);
  }else if(snapshot.status==='unavailable'){
   this.resetDraft();this.templates=null;this.templateStatus='unavailable';this.note='创建模板不可用，请取消当前选角后再开始。';
  }else if(this.templateStatus!=='ready'&&this.templateStatus!=='unavailable')this.templateStatus='loading';
 }
 receiveOperation(op){
  if(!object(op)||op.epoch!==this.epoch||op.selection_id!==this.selection?.selection_id||!uuid(op.request_id)||!statuses.includes(op.status)||this.retired.has(op.request_id))return;
  if(this.operation&&this.operation.request_id!==op.request_id)return;
  const previous=this.operation;
  if(previous?.authoritative&&(rank(op.status)<rank(previous.status)||previous.sent&&op.status==='cancelled'))return;
  if(previous?.authoritative&&['unconfirmed','created_unverified','name_taken','slot_occupied','cancelled'].includes(previous.status)&&op.status!==previous.status)return;
  const slot=this.operation?.slot??(integer(op.slot,0,2)?op.slot:this.selectedSlot);
  if(op.status==='slot_occupied'){
   // A repeated old 02 snapshot cannot make a server-rejected slot empty again.
   if(integer(slot,0,2))this.blockedSlots.add(slot);else [0,1,2].forEach(n=>this.blockedSlots.add(n));
  }
  this.operation={epoch:op.epoch,selection_id:op.selection_id,request_id:op.request_id,status:op.status,slot,name:op.name,authoritative:true,sent:previous?.sent===true||op.sent===true,listed:previous?.listed===true||op.listed===true};
  this.createFlight=null;
 }
 empty(slot){return integer(slot,0,2)&&!this.blockedSlots.has(slot)&&!this.selection?.characters.some(row=>row.slot===slot)}
 locked(){return !this.visible||!this.valid||!!this.operation||!!this.previous||this.unavailable===true||this.lastResult?.epoch===this.epoch}
 editLocked(){return this.locked()||!!this.templateFlight||this.templateStatus!=='ready'}
 selectSlot(slot){if(this.locked()||this.preparing||!this.empty(slot))return;this.selectedSlot=slot;this.note='';this.paint()}
 owns(token){return this.visible&&this.valid&&this.generation===token.generation&&this.epoch===token.epoch&&this.selection?.selection_id===token.selection_id}
 async prepare(){
  if(this.locked()||this.preparing||!this.empty(this.selectedSlot)||this.templateStatus==='unavailable')return;
  this.preparing=true;
  if(this.templateStatus==='ready'){this.newDraft(0);this.paint();return}
  if(this.templateRequested||this.templateStatus==='loading'){this.note='正在等待当前连接的角色模板。';this.paint();return}
  if(typeof this.onTemplates!=='function'){this.preparing=false;this.note='角色模板读取尚未接入。';this.paint();return}
  const token={generation:this.generation,epoch:this.epoch,selection_id:this.selection.selection_id};this.templateFlight=token;this.templateRequested=true;this.templateStatus='loading';this.note='正在读取当前连接的角色模板。';this.paint();
  try{
   const result=await this.onTemplates({epoch:token.epoch,selection_id:token.selection_id});
   if(!this.owns(token)||this.templateFlight!==token)return;
   if(!object(result)||result.status!=='ready')throw Error('Unavailable templates');
   this.note='';this.receiveTemplates(result);this.paint();
  }catch(error){if(this.owns(token)&&this.templateFlight===token){this.receiveTemplates({status:'unavailable'});this.paint()}}
  finally{if(this.owns(token)){if(this.templateFlight===token)this.templateFlight=null;this.paint()}}
 }
 newDraft(type){
  const row=this.templates[type],base=Object.fromEntries(STATS.map(s=>[s,row[s]]));
  this.draft={type,head:HEADS[type][0],base,attributes:{...base},remaining:row.points,name:''};this.note='';
 }
 selectType(type){if(!this.draft||this.editLocked()||!integer(type,0,3))return;this.newDraft(type);this.paint()}
 selectHead(head){if(!this.draft||this.editLocked()||!HEADS[this.draft.type].includes(head))return;this.draft.head=head;this.paint()}
 allocate(stat,delta){
  if(!this.draft||this.editLocked()||!STATS.includes(stat)||![1,-1].includes(delta))return;
  const d=this.draft,next=d.attributes[stat]+delta,remaining=d.remaining-delta;
  if(next<d.base[stat]||next>65535||remaining<0||remaining>this.templates[d.type].points)return;
  d.attributes[stat]=next;d.remaining=remaining;this.paint();
 }
 crypto(){return root?.crypto||globalThis.crypto}
 canSubmit(){return !!this.draft&&!this.editLocked()&&this.draft.remaining===0&&nameValid(this.draft.name)&&typeof this.onCreate==='function'&&typeof this.crypto()?.randomUUID==='function'}
 async submit(){
  if(!this.canSubmit())return;
  let request_id;
  try{request_id=this.crypto().randomUUID()}catch(error){this.note='无法生成安全的请求标识，不能提交。';this.paint();return}
  if(!uuid(request_id)||this.retired.has(request_id)){this.note='无法生成有效且唯一的请求标识，不能提交。';this.paint();return}
  const d=this.draft,body={epoch:this.epoch,selection_id:this.selection.selection_id,slot:this.selectedSlot,type:d.type,head:d.head,attributes:{...d.attributes},name:d.name,request_id};
  const token={generation:this.generation,...body};this.createFlight=token;this.operation={epoch:body.epoch,selection_id:body.selection_id,request_id,status:'pending',slot:body.slot};this.note='';this.paint();
  try{
   const result=await this.onCreate(body);
   if(this.owns(token)&&this.createFlight===token&&this.operation?.request_id===request_id&&this.operation.status==='pending'&&!this.operation.authoritative&&result?.status==='not_submitted'){
    this.retired.add(request_id);this.operation=null;this.note=`创建未提交：${typeof result.message==='string'?result.message:'请核对角色草稿'}。请修改草稿后重新提交。`;
   }
  }
  catch(error){if(this.owns(token)&&this.createFlight===token&&this.operation?.request_id===request_id){this.operation.status='unconfirmed';this.note=''}}
  finally{if(this.owns(token)&&this.createFlight===token){this.createFlight=null;this.paint()}}
 }
 back(){
  if(!this.visible)return;
  if(this.operation){
   if(!['name_taken','slot_occupied','cancelled'].includes(this.operation.status))return;
   // A Manager accepts only one intent, including a known rejection.
   this.createFlight=null;
  }
  this.resetDraft();this.paint();
 }
 operationText(){
  if(this.operation)return {prepared:'创建意图已排队，尚未发送；请等待正常状态同步，不会重复提交。',queued:'创建意图已排队，尚未发送；请等待正常状态同步，不会重复提交。',pending:'创建请求正在等待服务器结果，请等待正常状态同步；不会重复提交。',created_unverified:this.operation.listed?'服务器已列出创建角色，存档尚未核验；请等待新角色列表，不会自动进入游戏。':'服务器返回创建结果，但存档尚未核验；不会重复创建，也不会自动进入游戏。',name_taken:'服务器返回名称已被占用。可选择已有角色，或取消选角并重新登录后准备新的创建请求。',slot_occupied:'服务器返回槽位已被占用。可选择已有角色，或取消选角并重新登录后准备新的创建请求。',unconfirmed:'创建结果不明，请等待正常状态同步；不会自动重发。',cancelled:'创建请求已取消；可选择已有角色，或取消选角并重新登录后重新准备。'}[this.operation.status]||'';
  if(this.unavailable===true)return '创建记录暂不可用，请先核对本地记录；仍可选择已有角色。';
  if(this.previous)return '此前创建结果不明，请先核对原结果；不能再次创建，仍可选择已有角色。';
  if(this.lastResult?.epoch===this.epoch)return '本连接已接受创建意图；可选择已有角色，或取消选角并重新登录后准备新的创建请求。';
  return '';
 }
 paint(){
  this.panel.hidden=!this.visible;this.container.hidden=!this.visible;
  const locked=this.locked(),d=this.draft,editing=!!d&&!this.editLocked();
  this.slotFieldset.disabled=locked||this.preparing;
  this.slots.forEach(({input,text},slot)=>{const row=this.selection?.characters.find(r=>r.slot===slot);input.disabled=locked||this.preparing||!this.empty(slot);input.checked=this.selectedSlot===slot;text.textContent=row?`槽 ${slot} · ${row.name} · 已占用`:`槽 ${slot} · ${this.blockedSlots.has(slot)?'服务器报告已占用，等待新角色列表':this.valid?'空槽':'等待角色列表'}`});
  this.prepareButton.disabled=locked||this.preparing||!this.empty(this.selectedSlot)||this.templateStatus==='unavailable';
  this.form.hidden=!d;this.form.disabled=!editing;this.typeInput.disabled=!editing;this.headInput.disabled=!editing;this.nameInput.disabled=!editing;
  this.typeInput.value=d?String(d.type):'';
  this.headOptions.forEach((el,i)=>{el.value=d?String(HEADS[d.type][i]):'';el.textContent=d?`外观 ${i+1}`:''});this.headInput.value=d?String(d.head):'';
  STATS.forEach(stat=>{const c=this.statControls[stat];c.value.textContent=d?String(d.attributes[stat]):'';c.minus.disabled=!editing||d.attributes[stat]<=d.base[stat];c.plus.disabled=!editing||d.remaining===0||d.attributes[stat]===65535});
  const previewKey=d?`character-creation/type${d.type}-head${d.head}-rgb565.png`:null;
  this.previewImage.hidden=!d;
  if(previewKey&&previewKey!==this.previewKey){
   this.previewKey=previewKey;this.previewNote.textContent='正在读取原角色预览。';
   this.previewImage.onload=()=>{if(this.previewKey===previewKey)this.previewNote.textContent=''};
   this.previewImage.onerror=()=>{if(this.previewKey===previewKey)this.previewNote.textContent='原角色预览资源暂不可用，请检查资源构建。'};
   this.previewImage.src=previewKey;
  }
  this.remainingText.textContent=d?`剩余可分配点数：${d.remaining}`:'';this.nameInput.value=d?.name||'';this.nameInput.setAttribute('aria-invalid',String(!!d?.name&&!nameValid(d.name)));
  this.availability.textContent=typeof this.onCreate!=='function'?'创建尚未开放；当前仅可准备角色草稿。':typeof this.crypto()?.randomUUID!=='function'?'当前环境无法生成安全的请求标识，不能提交创建请求。':'名称格式检查仅在本地进行，实际名称过滤与创建结果由后端决定。';
  this.submitButton.disabled=!this.canSubmit();this.backButton.disabled=!this.visible||!!this.operation&&!['name_taken','slot_occupied','cancelled'].includes(this.operation.status);
  this.status.textContent=!this.visible?'':this.operationText()||this.note||(d?d.remaining!==0?'请分配全部点数。':!nameValid(d.name)?'请输入 2–12 位 ASCII 字母和数字角色名称。':typeof this.onCreate==='function'?'草稿已准备好，可以提交创建请求。':'草稿已准备好；创建尚未开放。':'请选择当前列表中的空槽，然后准备创建角色。');
  this.resultStatus.textContent=this.visible&&this.lastResult?.status==='created_unverified'&&this.lastResult.listed===true?`服务器已列出${typeof this.lastResult.name==='string'?'角色 '+this.lastResult.name:'创建角色'}，存档尚未核验；可手动选择角色进入游戏。`:'';
  this.panel.setAttribute('aria-busy',String(this.templateStatus==='loading'||['prepared','queued','pending'].includes(this.operation?.status)));
 }
}
if(typeof module==='object'&&module.exports)module.exports=CharacterCreationUI;
if(root)root.CharacterCreationUI=CharacterCreationUI;
})(typeof window==='undefined'?null:window);
