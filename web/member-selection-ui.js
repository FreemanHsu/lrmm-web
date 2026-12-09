/* Local movement / ordinary-attack selection. No commands or transport. */
(function(root){
'use strict';
const integer=value=>Number.isSafeInteger(value)&&value>=0;
const labels=['角色','宠物1','宠物2','宠物3'];
const codes=new Map([['Backquote','all'],['Digit1',0],['Digit2',1],['Digit3',2],['Digit4',3]]);
function editable(node){
 for(let current=node;current;current=current.parentElement||current.host){
  if(['INPUT','TEXTAREA','SELECT'].includes(current.tagName)||current.isContentEditable)return true;
  const attr=current.getAttribute?.('contenteditable');
  if(attr!==null&&attr!==undefined&&String(attr).toLowerCase()!=='false')return true;
 }
 return false;
}
function normalize(value){
 const epoch=integer(value?.epoch)?value.epoch:null;
 const entry_generation=integer(value?.entry_generation)?value.entry_generation:null;
 const rows=value?.actors;
 const valid=epoch!==null&&entry_generation!==null&&Array.isArray(rows)&&rows.length<=4&&rows.every(row=>
  row&&integer(row.slot)&&row.slot<=3&&integer(row.generation)&&typeof row.label==='string')&&new Set(rows.map(row=>row.slot)).size===rows.length;
 const ready=value?.ready===true&&valid;
 return {ready,epoch,entry_generation,actors:ready?rows.map(({slot,generation,label})=>({slot,generation,label})).sort((a,b)=>a.slot-b.slot):[]};
}
class MemberSelectionUI {
 constructor({container,context,changed}){
  if(!container?.ownerDocument||typeof context!=='function')throw TypeError('Member selection requires a DOM container and context');
  this.container=container;this.context=context;this.changed=changed;
  this._current=null;this._entry=null;this._mode='none';this._selected=null;this._revision=0;this._destroyed=false;
  const document=container.ownerDocument;
  const make=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node};
  this.panel=make('section');this.panel.className='member-selection-panel';this.panel.setAttribute('aria-label','移动与普通攻击成员');
  this.heading=make('h3','移动与普通攻击成员');this.panel.appendChild(this.heading);
  this.controls=make('div');this.controls.setAttribute('role','group');this.controls.setAttribute('aria-label','选择移动与普通攻击成员');
  this.buttons=['all',0,1,2,3].map(choice=>{
   const button=make('button');button.type='button';button.onclick=()=>{if(!button.disabled)this.choose(choice)};
   this.controls.appendChild(button);return button;
  });
  this.status=make('p');this.status.setAttribute('role','status');this.status.setAttribute('aria-live','polite');
  this.help=make('p','上排 1–4 单选，` 全选；暂不支持自定义组。仅改变后续移动与普通攻击成员。');
  this.panel.appendChild(this.controls);this.panel.appendChild(this.status);this.panel.appendChild(this.help);container.replaceChildren(this.panel);
  this._keydown=event=>{
   if(this._destroyed||event.defaultPrevented||event.repeat||event.isComposing||event.keyCode===229||event.ctrlKey||event.altKey||event.metaKey||event.shiftKey)return;
   if(editable(event.target)||editable(document.activeElement)||event.composedPath?.().some(editable))return;
   if(!codes.has(event.code))return;
   this.sync();if(!this._current.ready)return;
   event.preventDefault();this.choose(codes.get(event.code));
  };
  document.addEventListener('keydown',this._keydown);
  this.sync();
 }
 _snapshot(){
  const current=this._current;
  const actors=this._mode==='all'?current.actors:this._mode==='single'?[this._selected]:[];
  return {mode:this._mode,epoch:current.epoch,entry_generation:current.entry_generation,revision:this._revision,actors:actors.map(({slot,generation})=>({slot,generation}))};
 }
 _notify(){if(typeof this.changed==='function')this.changed(this._snapshot())}
 sync(){
  if(this._destroyed)return this._snapshot();
  const next=normalize(this.context()),previous=this._current;
  const contextChanged=JSON.stringify(previous)!==JSON.stringify(next);
  const newEntry=!this._entry||next.epoch!==this._entry.epoch||next.entry_generation!==this._entry.entry_generation;
  this._current=next;
  if(!next.ready){this._mode='none';this._selected=null}
  else if(newEntry){this._mode='all';this._selected=null}
  else if(this._mode==='single'&&!next.actors.some(row=>row.slot===this._selected.slot&&row.generation===this._selected.generation)){
   this._mode='none';this._selected=null;
  }
  if(next.ready)this._entry={epoch:next.epoch,entry_generation:next.entry_generation};
  if(contextChanged)this._revision++;
  this._paint();if(contextChanged)this._notify();return this._snapshot();
 }
 snapshot(){return this.sync()}
 choose(choice){
  this.sync();
  if(this._destroyed||!this._current.ready)return this._snapshot();
  if(choice!=='all'&&(!integer(choice)||choice>3))return this._snapshot();
  const row=choice==='all'?null:this._current.actors.find(actor=>actor.slot===choice);
  const mode=choice==='all'?'all':row?'single':'none';
  const selected=row?{slot:row.slot,generation:row.generation}:null;
  if(mode!==this._mode||selected?.slot!==this._selected?.slot||selected?.generation!==this._selected?.generation){
   this._mode=mode;this._selected=selected;this._revision++;this._paint();this._notify();
  }
  return this._snapshot();
 }
 _paint(){
  const {ready,actors}=this._current;
  this.buttons.forEach((button,index)=>{
   const row=actors.find(actor=>actor.slot===index-1);
   button.disabled=!ready||(index>0&&!row);
   button.textContent=index===0?'全选 (`)':`${labels[index-1]} (${index})${row?` · ${row.label}`:' · 空槽'}`;
   const pressed=this._mode==='all'?index===0:this._mode==='single'&&this._selected.slot===index-1;
   button.setAttribute('aria-pressed',String(pressed));
  });
  const row=this._selected&&actors.find(actor=>actor.slot===this._selected.slot);
  this.status.textContent=!ready?'当前选择：未选择（等待可操作成员状态）':this._mode==='all'?`当前选择：全选（${actors.length} 名当前可操作成员）`:this._mode==='single'?`当前选择：${labels[row.slot]} · ${row.label}`:'当前选择：未选择（不发起移动或普通攻击）';
 }
 destroy(){
  this._destroyed=true;this.container.ownerDocument.removeEventListener('keydown',this._keydown);
  this.buttons.forEach(button=>{button.disabled=true;button.onclick=null});
 }
}
if(typeof module==='object'&&module.exports)module.exports=MemberSelectionUI;
if(root)root.MemberSelectionUI=MemberSelectionUI;
})(typeof window!=='undefined'?window:globalThis);
