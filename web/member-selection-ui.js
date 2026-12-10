/* Local movement / ordinary-attack selection and slot preferences. No transport. */
(function(root){
'use strict';
const integer=value=>Number.isSafeInteger(value)&&value>=0;
function exactKeys(value,keys){
 return value!==null&&typeof value==='object'&&!Array.isArray(value)&&Reflect.ownKeys(value).length===keys.length&&keys.every(key=>Object.hasOwn(value,key));
}
function memberRows(value){
 if(!Array.isArray(value)||value.length>4||Reflect.ownKeys(value).length!==value.length+1)return false;
 let previous=-1;
 for(let index=0;index<value.length;index++){
  if(!Object.hasOwn(value,index))return false;
  const row=value[index];
  if(!exactKeys(row,['slot','generation'])||!integer(row.slot)||row.slot>3||row.slot<=previous||!integer(row.generation))return false;
  previous=row.slot;
 }
 return true;
}
function sameSnapshot(expected,current){
 return exactKeys(expected,['mode','epoch','entry_generation','revision','actors'])&&
  ['mode','epoch','entry_generation','revision'].every(key=>Object.is(expected[key],current[key]))&&
  memberRows(expected.actors)&&expected.actors.length===current.actors.length&&expected.actors.every((row,index)=>
   row.slot===current.actors[index].slot&&row.generation===current.actors[index].generation);
}
const labels=['角色','宠物1','宠物2','宠物3'];
const PREFIX='lrmm.member-groups.v1:';
const defaults=()=>[[0],[1],[2],[3],[0,1],[0,1,2],[1,2,3],[0,1,2,3]];
function editable(node){
 for(let current=node;current;current=current.parentElement||current.host){
  if(['INPUT','TEXTAREA','SELECT'].includes(current.tagName)||current.isContentEditable)return true;
  const attr=current.getAttribute?.('contenteditable');
  if(attr!==null&&attr!==undefined&&String(attr).toLowerCase()!=='false')return true;
 }
 return false;
}
function within(node,surface){
 if(!surface)return false;
 for(let current=node;current;current=current.parentElement||current.host)if(current===surface)return true;
 return false;
}
function normalize(value){
 const epoch=integer(value?.epoch)?value.epoch:null;
 const entry_generation=integer(value?.entry_generation)?value.entry_generation:null;
 const identity=typeof value?.identity==='string'?value.identity:'';
 const rows=value?.actors;
 const valid=epoch!==null&&entry_generation!==null&&Array.isArray(rows)&&rows.length<=4&&rows.every(row=>
  row&&integer(row.slot)&&row.slot<=3&&integer(row.generation)&&typeof row.label==='string')&&new Set(rows.map(row=>row.slot)).size===rows.length;
 const ready=value?.ready===true&&valid;
 return {ready,epoch,entry_generation,identity,actors:ready?rows.map(({slot,generation,label})=>({slot,generation,label})).sort((a,b)=>a.slot-b.slot):[]};
}
function readGroups(raw){
 if(typeof raw!=='string'||raw.length>1024)throw Error('size');
 const saved=JSON.parse(raw);
 // Reject duplicate fields, including escaped spellings, as in quickbar preferences.
 const tokens=raw.match(/"(?:\\.|[^"\\])*"|[{}\[\]:,]|true|false|null|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g)||[],stack=[];
 for(let i=0;i<tokens.length;i++){
  const token=tokens[i];
  if(token==='{')stack.push(new Set());else if(token==='[')stack.push(null);
  else if(token==='}'||token===']')stack.pop();
  else if(token[0]==='"'&&tokens[i+1]===':'){
   const keys=stack[stack.length-1],name=JSON.parse(token);
   if(!keys||keys.has(name))throw Error('duplicate');keys.add(name);
  }
 }
 if(!saved||Array.isArray(saved)||Object.keys(saved).length!==2||!Object.hasOwn(saved,'version')||!Object.hasOwn(saved,'groups')||saved.version!==1||!Array.isArray(saved.groups)||saved.groups.length!==8||!saved.groups.every(group=>Array.isArray(group)&&group.length<=4&&group.every(slot=>integer(slot)&&slot<=3)&&new Set(group).size===group.length))throw Error('shape');
 return saved.groups.map(group=>group.slice().sort((a,b)=>a-b));
}
class MemberSelectionUI {
 constructor({container,context,changed,gameSurface,storage}){
  if(!container?.ownerDocument||typeof context!=='function')throw TypeError('Member selection requires a DOM container and context');
  this.container=container;this.context=context;this.changed=changed;this.gameSurface=gameSurface;
  this._current=null;this._entry=null;this._mode='none';this._selected=[];this._revision=0;this._destroyed=false;
  this._identity=null;this._groupCache=new Map();this._groups=defaults();this._activeGroup=null;this._note='';this._storageNote='';
  try{this.storage=storage===undefined?root.localStorage:storage}catch{this.storage=null}
  const document=container.ownerDocument;
  const make=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node};
  this.panel=make('section');this.panel.className='member-selection-panel';this.panel.setAttribute('aria-label','移动与普通攻击成员');
  this.heading=make('h3','移动与普通攻击成员');this.panel.appendChild(this.heading);
  this.controls=make('div');this.controls.setAttribute('role','group');this.controls.setAttribute('aria-label','选择移动与普通攻击成员');
  this.buttons=['all',0,1,2,3].map(choice=>{
   const button=make('button');button.type='button';button.onclick=event=>{
    if(button.disabled)return;
    if(choice==='all'){this.choose(choice);return}
    if(event?.ctrlKey||event?.altKey||event?.metaKey||(event?.button!==undefined&&event.button!==0))return;
    if(!event?.shiftKey){this.choose(choice);return}
    if(event.shiftKey!==true||event.button!==0)return;
    const expected=this.sync(),row=this._current.actors.find(actor=>actor.slot===choice);
    if(row)this.addMember(expected,{slot:row.slot,generation:row.generation});
   };
   this.controls.appendChild(button);return button;
  });
  this.subsets=make('div');this.subsets.setAttribute('role','group');this.subsets.setAttribute('aria-label','勾选任意成员组合');
  this.checkboxes=labels.map((label,slot)=>{
   const wrapper=make('label'),input=make('input');input.type='checkbox';input.setAttribute('aria-label',`组合成员：${label}`);
   input.onchange=()=>{if(!input.disabled)this.toggle(slot)};wrapper.appendChild(input);wrapper.appendChild(make('span',label));this.subsets.appendChild(wrapper);return input;
  });
  this.groups=make('div');this.groups.setAttribute('role','group');this.groups.setAttribute('aria-label','八个成员控制组');
  this.groupButtons=[];this.saveButtons=[];
  for(let group=1;group<=8;group++){
   const row=make('div'),select=make('button',`组 ${group}`),save=make('button',`保存到组 ${group}`);
   select.type=save.type='button';select.onclick=()=>{if(!select.disabled)this.selectGroup(group)};save.onclick=()=>{if(!save.disabled)this.storeGroup(group)};
   row.appendChild(select);row.appendChild(save);this.groups.appendChild(row);this.groupButtons.push(select);this.saveButtons.push(save);
  }
  this.status=make('p');this.status.setAttribute('role','status');this.status.setAttribute('aria-live','polite');
  this.help=make('p','上排 1–8 恢复组，` 动态全选；勾选成员后点击“保存到组”，或在游戏区域按 Ctrl+1–8 保存。组 1–8 均可改写，本机按角色保存。Shift 点击成员按钮只添加，重复点击保留；左右 Shift 均可用，为网页兼容适配。勾选与任意 Ctrl 键为网页适配。当前选择用于后续移动、普通攻击及支持直用的 F 键普通药；用药须只选一名成员，满值仍消耗。');
  for(const node of [this.controls,this.subsets,this.groups,this.status,this.help])this.panel.appendChild(node);
  container.replaceChildren(this.panel);
  this._keydown=event=>{
   if(this._destroyed||event.defaultPrevented||event.repeat||event.isComposing||event.keyCode===229||event.altKey||event.metaKey||event.shiftKey)return;
   if(editable(event.target)||editable(document.activeElement)||event.composedPath?.().some(editable))return;
   const group=/^Digit[1-8]$/.test(event.code)?Number(event.code.slice(-1)):null;
   if(event.ctrlKey){
    if(group===null||!within(event.target,this.gameSurface)||document.activeElement&&!within(document.activeElement,this.gameSurface))return;
   }else if(group===null&&event.code!=='Backquote')return;
   this.sync();if(!this._current.ready)return;
   event.preventDefault();
   if(event.ctrlKey)this.storeGroup(group);else if(group!==null)this.selectGroup(group);else this.choose('all');
  };
  document.addEventListener('keydown',this._keydown);
  this.sync();
 }
 _snapshot(){
  const current=this._current;
  const actors=this._mode==='all'?current.actors:this._selected;
  return {mode:this._mode,epoch:current.epoch,entry_generation:current.entry_generation,revision:this._revision,actors:actors.map(({slot,generation})=>({slot,generation}))};
 }
 _notify(){if(typeof this.changed==='function')this.changed(this._snapshot())}
 _load(identity){
  if(this._identity!==null)this._groupCache.set(this._identity,{groups:this._groups.map(group=>group.slice()),note:this._storageNote});
  this._identity=identity;this._groups=defaults();this._note='';this._storageNote='';
  const cached=this._groupCache.get(identity);
  if(cached){this._groups=cached.groups.map(group=>group.slice());this._storageNote=cached.note;return}
  if(!identity){this._storageNote='未绑定角色，编组仅在当前页面保留。';return}
  try{
   if(!this.storage)throw Error('storage');
   const raw=this.storage.getItem(PREFIX+encodeURIComponent(identity));
   if(raw!==null)this._groups=readGroups(raw);
  }catch{this._storageNote='本地编组读取失败，已使用默认组；可重新保存，不影响游戏。'}
 }
 sync(){
  if(this._destroyed)return this._snapshot();
  const next=normalize(this.context()),previous=this._current;
  const contextChanged=JSON.stringify(previous)!==JSON.stringify(next);
  const identityChanged=next.identity!==this._identity;
  const newEntry=!this._entry||next.epoch!==this._entry.epoch||next.entry_generation!==this._entry.entry_generation;
  this._current=next;
  if(identityChanged)this._load(next.identity);
  if(!next.ready){this._mode='none';this._selected=[];this._activeGroup=null;this._note=''}
  else if(newEntry){this._mode='all';this._selected=[];this._activeGroup=null;this._note=''}
  else if(identityChanged||this._selected.some(selected=>!next.actors.some(row=>row.slot===selected.slot&&row.generation===selected.generation))){
   this._mode='none';this._selected=[];this._activeGroup=null;this._note='成员身份已变化，请重新选择；保存的组仍保留。';
  }
  if(next.ready)this._entry={epoch:next.epoch,entry_generation:next.entry_generation};
  if(contextChanged){this._revision++;this._paint();this._notify()}
  return this._snapshot();
 }
 snapshot(){return this.sync()}
 _select(mode,rows,note='',group=null){
  const selected=rows.map(({slot,generation})=>({slot,generation}));
  const changed=mode!==this._mode||JSON.stringify(selected)!==JSON.stringify(this._selected);
  const paint=changed||note!==this._note||group!==this._activeGroup;
  this._mode=mode;this._selected=selected;this._note=note;this._activeGroup=group;
  if(changed)this._revision++;
  if(paint)this._paint();
  if(changed)this._notify();
  return this._snapshot();
 }
 applyMembers(expected,members){
  const current=this.sync();
  if(this._destroyed||!this._current.ready||!sameSnapshot(expected,current)||!memberRows(members)||
   !members.every(row=>this._current.actors.some(actor=>actor.slot===row.slot&&actor.generation===row.generation)))
   return {applied:false,selection:this._snapshot()};
  return {applied:true,selection:this._select(members.length===0?'none':members.length===1?'single':'subset',members)};
 }
 addMember(expected,member){
  const current=this.sync();
  if(this._destroyed||!this._current.ready||!sameSnapshot(expected,current)||!memberRows([member])||
   !this._current.actors.some(actor=>actor.slot===member.slot&&actor.generation===member.generation))
   return {applied:false,selection:this._snapshot()};
  if(current.actors.some(actor=>actor.slot===member.slot&&actor.generation===member.generation))
   return {applied:true,selection:current};
  return this.applyMembers(current,[...current.actors,{slot:member.slot,generation:member.generation}].sort((a,b)=>a.slot-b.slot));
 }
 choose(choice){
  this.sync();
  if(this._destroyed||!this._current.ready)return this._snapshot();
  if(choice!=='all'&&(!integer(choice)||choice>3))return this._snapshot();
  const row=choice==='all'?null:this._current.actors.find(actor=>actor.slot===choice);
  return this._select(choice==='all'?'all':row?'single':'none',row?[row]:[]);
 }
 selectGroup(group){
  this.sync();
  if(this._destroyed||!this._current.ready||!integer(group)||group<1||group>8)return this._snapshot();
  const template=this._groups[group-1],rows=this._current.actors.filter(row=>template.includes(row.slot));
  const missing=template.filter(slot=>!rows.some(row=>row.slot===slot));
  const note=missing.length?`组 ${group} 缺席成员：${missing.map(slot=>labels[slot]).join('、')}；仅选择当前可操作成员。`:'';
  return this._select(rows.length===0?'none':rows.length===1?'single':'subset',rows,note,group);
 }
 storeGroup(group){
  this.sync();
  if(this._destroyed||!this._current.ready||!integer(group)||group<1||group>8)return this._snapshot();
  this._groups[group-1]=this._snapshot().actors.map(row=>row.slot);
  this._note=`已将当前 ${this._groups[group-1].length} 名成员保存到组 ${group}。`;
  if(this._identity){
   try{
    if(!this.storage)throw Error('storage');
    this.storage.setItem(PREFIX+encodeURIComponent(this._identity),JSON.stringify({version:1,groups:this._groups}));this._storageNote='';
   }catch{this._storageNote='本地编组保存失败，本次修改仅在当前页面保留。'}
  }
  this._paint();return this._snapshot();
 }
 toggle(slot){
  this.sync();
  if(this._destroyed||!this._current.ready||!integer(slot)||slot>3||!this._current.actors.some(row=>row.slot===slot))return this._snapshot();
  const slots=new Set(this._snapshot().actors.map(row=>row.slot));
  if(slots.has(slot))slots.delete(slot);else slots.add(slot);
  const rows=this._current.actors.filter(row=>slots.has(row.slot));
  return this._select(rows.length===0?'none':rows.length===1?'single':'subset',rows);
 }
 _paint(){
  const {ready,actors}=this._current,selected=this._snapshot().actors;
  this.buttons.forEach((button,index)=>{
   const row=actors.find(actor=>actor.slot===index-1);
   button.disabled=!ready||(index>0&&!row);
   button.textContent=index===0?'全选 (`)':`选${labels[index-1]}${row?` · ${row.label}`:' · 空槽'}`;
   const pressed=this._mode==='all'?index===0:this._mode==='single'&&this._selected[0].slot===index-1;
   button.setAttribute('aria-pressed',String(pressed));
  });
  this.checkboxes.forEach((input,slot)=>{input.disabled=!ready||!actors.some(row=>row.slot===slot);input.checked=selected.some(row=>row.slot===slot)});
  this.groupButtons.forEach((button,index)=>{
   button.disabled=!ready;button.setAttribute('aria-pressed',String(this._activeGroup===index+1));
   button.textContent=`组 ${index+1} · ${this._groups[index].map(slot=>labels[slot]).join(' + ')||'空组'}`;
  });
  this.saveButtons.forEach(button=>{button.disabled=!ready});
  const names=selected.map(selected=>{const row=actors.find(row=>row.slot===selected.slot);return `${labels[row.slot]} · ${row.label}`}).join('、');
  const selection=!ready?'当前选择：未选择（等待可操作成员状态）':this._mode==='all'?`当前选择：全选（${actors.length} 名当前可操作成员）`:this._mode==='none'?'当前选择：未选择（不发起移动或普通攻击）':`当前选择：${names}`;
  this.status.textContent=[selection,this._note,this._storageNote].filter(Boolean).join(' ');
 }
 destroy(){
  this._destroyed=true;this.container.ownerDocument.removeEventListener('keydown',this._keydown);
  [...this.buttons,...this.groupButtons,...this.saveButtons].forEach(button=>{button.disabled=true;button.onclick=null});
  this.checkboxes.forEach(input=>{input.disabled=true;input.onchange=null});
 }
}
if(typeof module==='object'&&module.exports)module.exports=MemberSelectionUI;
if(root)root.MemberSelectionUI=MemberSelectionUI;
})(typeof window!=='undefined'?window:globalThis);
