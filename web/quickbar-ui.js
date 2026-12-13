/* Local quickslot adaptation: 20 bindings, two pages, no game requests. */
(function(root){
'use strict';
const MIME='application/x-lrmm-quickslot',PREFIX='lrmm.quickbar.v1:';
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const valid=x=>exact(x,['kind','id','caster'])&&Number.isInteger(x.id)&&x.id>0&&x.id<=65535&&(x.kind==='pet-skill'?[15,18,19,20,21].includes(x.id)&&Number.isInteger(x.caster)&&x.caster>=0&&x.caster<=2:['skill','item'].includes(x.kind)&&x.caster===0);
const binding=x=>({kind:x.kind,id:x.id,caster:x.caster});
const key=x=>x.kind+':'+x.id+':'+x.caster;
const empty=()=>Array(20).fill(null);
// JSON.parse alone accepts duplicate fields. Tokenize already-valid JSON to reject
// duplicates (including escaped spellings), without evaluating any input.
function parse(text,max){
 if(typeof text!=='string'||text.length>=max)throw Error('size');
 const value=JSON.parse(text),tokens=text.match(/"(?:\\.|[^"\\])*"|[{}\[\]:,]|true|false|null|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g)||[],stack=[];
 for(let i=0;i<tokens.length;i++){
  const t=tokens[i];
  if(t==='{')stack.push(new Set());else if(t==='[')stack.push(null);
  else if(t==='}'||t===']')stack.pop();
  else if(t[0]==='"'&&tokens[i+1]===':'){
   const keys=stack[stack.length-1],name=JSON.parse(t);
   if(!keys||keys.has(name))throw Error('duplicate');keys.add(name);
  }
 }
 return value;
}
class QuickbarUI {
 constructor({element,getContext,getSources,onActivate,storage}){
  this.element=element;this.document=element.ownerDocument;this.getContext=getContext;this.getSources=getSources;this.onActivate=onActivate;
  this.storageNote='';
  try{this.storage=storage===undefined?root.localStorage:storage}catch{this.storage=null;this.storageNote='本地快捷栏存储不可用，本次修改仅在当前页面保留。'}
  this.identity=null;this.context={ready:false,identity:'',token:''};this.bindings=empty();this.page=0;this.selected=0;this.selectedSource='';this.sources=[];this.note='';this.destroyed=false;
  this.build();this.keyHandler=e=>this.keydown(e);this.document.addEventListener('keydown',this.keyHandler);this.paint();
 }
 node(tag,text,cls){const n=this.document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n}
 button(text,fn){const n=this.node('button',text);n.type='button';n.addEventListener('click',fn);return n}
 build(){
  const bar=this.node('div',null,'quickbar-slots');bar.setAttribute('role','group');bar.setAttribute('aria-label','快捷栏当前页');
  this.slots=Array.from({length:10},(_,offset)=>{
   const n=this.button('',event=>{if(!this.guard())return;this.selected=this.page*10+offset;this.activate(this.selected,'pointer',event?.shiftKey===true)});
   n.addEventListener('contextmenu',e=>{e.preventDefault();if(this.guard())this.clearSlot(this.page*10+offset)});
   n.addEventListener('dragstart',e=>{const payload=this.dragPayload(this.bindings[this.page*10+offset]);if(!payload||!e.dataTransfer){e.preventDefault();return}e.dataTransfer.setData(MIME,payload);e.dataTransfer.effectAllowed='copy'});
   n.addEventListener('dragover',e=>{if(Array.from(e.dataTransfer?.types||[]).includes(MIME)&&this.guard()){e.preventDefault();e.dataTransfer.dropEffect='copy'}});
   n.addEventListener('drop',e=>{e.preventDefault();if(!Array.from(e.dataTransfer?.types||[]).includes(MIME)){this.note='只接受当前快捷栏来源的拖放。';this.paint();return}this.drop(this.page*10+offset,e.dataTransfer.getData(MIME))});
   bar.appendChild(n);return n;
  });
  this.pageLabel=this.node('span');this.pageButton=this.button('切换快捷栏页（Tab）',()=>{if(this.guard())this.flip()});
  this.sourceSelect=this.node('select');this.sourceSelect.setAttribute('aria-label','快捷栏绑定来源');
  this.sourceSelect.addEventListener('change',()=>{this.selectedSource=this.sourceSelect.value;this.paint()});
  this.targetSelect=this.node('select');this.targetSelect.setAttribute('aria-label','快捷栏目标格');
  for(let i=0;i<20;i++){const o=this.node('option',`第 ${Math.floor(i/10)+1} 页 · F${i%10+1}`);o.value=String(i);this.targetSelect.appendChild(o)}
  this.targetSelect.addEventListener('change',()=>{if(!this.guard())return;this.selected=Number(this.targetSelect.value);this.page=Math.floor(this.selected/10);this.paint()});
  this.bindButton=this.button('绑定',()=>{if(this.guard()){const s=this.sources.find(s=>key(s)===this.selectedSource);if(s)this.bind(this.selected,binding(s))}});
  this.clearButton=this.button('清除此格',()=>{if(this.guard())this.clearSlot(this.selected)});
  for(const [name,n] of Object.entries({page:this.pageLabel,flip:this.pageButton,source:this.sourceSelect,target:this.targetSelect,bind:this.bindButton,clear:this.clearButton}))n.id='quickbar-'+name;
  this.status=this.node('p',null,'quickbar-status');this.status.id='quickbar-status';this.status.setAttribute('role','status');this.status.setAttribute('aria-live','polite');
  const help=this.node('p','F1–F10 激活当前页快捷项。支持直用的普通 HP/MP 药对当前唯一成员使用1件，满值仍消耗。其余物品与技能进入选择。鼠标点药格，再点头像或场景加号使用。队员重叠时请点头像。Shift 点药格可到背包预览。Tab 翻页，右键清除。本机按角色保存。');
  this.element.replaceChildren(this.pageLabel,this.pageButton,bar,this.sourceSelect,this.targetSelect,this.bindButton,this.clearButton,this.status,help);
 }
 read(){
  let c;try{c=this.getContext()}catch{c=null}
  const identity=typeof c?.identity==='string'?c.identity:'',token=typeof c?.token==='string'?c.token:'';
  // A transient aiming instruction expires with its connection. Bindings
  // still belong to the character and receipts live in the source panels.
  if(token!==this.context.token||!c?.ready&&this.context.ready)this.note='';
  this.context={identity,token,ready:c?.ready===true&&!!identity&&!!token};
  if(identity!==this.identity){this.identity=identity;this.bindings=empty();this.page=0;this.selected=0;this.selectedSource='';this.note='';this.load()}
  let rows;try{rows=this.getSources()}catch{rows=[]}
  const candidates=Array.isArray(rows)?rows.filter(s=>exact(s,['kind','id','caster','label','available'])&&valid({kind:s.kind,id:s.id,caster:s.caster})&&typeof s.label==='string'&&typeof s.available==='boolean'):[];
  const counts=new Map();for(const s of candidates)counts.set(key(s),(counts.get(key(s))||0)+1);
  this.sources=candidates.filter(s=>counts.get(key(s))===1).map(s=>({...binding(s),label:s.label,available:s.available}));
 }
 guard(){
  if(this.destroyed)return false;
  const old=this.context;this.read();
  if(!this.context.ready||old.identity!==this.context.identity||old.token!==this.context.token){this.note='连接或角色已变化，请等待同步后重新选择。';this.paint();return false}
  return true;
 }
 load(){
  this.storageNote='';if(!this.identity)return;
  try{
   if(!this.storage)throw Error('storage');
   const raw=this.storage.getItem(PREFIX+encodeURIComponent(this.identity));if(raw===null)return;
   const saved=parse(raw,8192);
   if(!exact(saved,['version','bindings'])||saved.version!==1||!Array.isArray(saved.bindings)||saved.bindings.length!==20||!saved.bindings.every(b=>b===null||valid(b)))throw Error('shape');
   this.bindings=saved.bindings.map(b=>b===null?null:binding(b));this.storageNote='';
  }catch{this.storageNote='本地快捷栏读取失败，当前显示为空；可重新绑定，不影响游戏。'}
 }
 save(){
  try{if(!this.storage)throw Error('storage');this.storage.setItem(PREFIX+encodeURIComponent(this.identity),JSON.stringify({version:1,bindings:this.bindings}));this.storageNote=''}
  catch{this.storageNote='本地快捷栏保存失败，本次修改仅在当前页面保留。'}
 }
 source(b){return valid(b)?this.sources.find(s=>key(s)===key(b)&&s.available):null}
 bind(index,b){
  if(!this.guard()||!Number.isInteger(index)||index<0||index>=20||!this.source(b))return false;
  this.bindings[index]=binding(b);this.selected=index;this.page=Math.floor(index/10);this.note='已绑定到本机快捷栏。';this.save();this.paint();return true;
 }
 clearSlot(index){
  if(!this.guard()||!Number.isInteger(index)||index<0||index>=20)return false;
  this.bindings[index]=null;this.selected=index;this.note='已清除此格，本地绑定已移除。';this.save();this.paint();return true;
 }
 // Only call with explicit original 4A evidence: null = empty skill table;
 // an ID list = explicit level-zero rows, never an inferred source difference.
 clearSkills(ids=null){
  if(!this.guard()||ids!==null&&(!Array.isArray(ids)||!ids.every(id=>Number.isInteger(id)&&id>0&&id<=65535)))return false;
  let changed=false;
  this.bindings=this.bindings.map(b=>{if(b?.kind==='skill'&&(ids===null||ids.includes(b.id))){changed=true;return null}return b});
  if(changed){this.save();this.paint()}return changed;
 }
 // Input origin is transient; bindings, storage and drag payloads stay unchanged.
 activate(index,source='pointer',inspect=false){
  if(source!=='pointer'&&source!=='function-key'||!this.guard())return false;
  const b=this.bindings[index];
  if(!b){this.note='已选择空格，可从来源列表绑定。';this.paint();return false}
  if(!this.source(b)){this.note='此快捷项当前不可用，绑定已保留。';this.paint();return false}
  let result;try{result=this.onActivate(binding(b),source,inspect)}catch{result=null}
  const good=exact(result,['ok','message'])&&typeof result.ok==='boolean'&&typeof result.message==='string';
  this.note=good?result.message:'未能处理快捷操作，请从原面板核对当前状态。';this.paint();return good&&result.ok;
 }
 flip(){this.page=1-this.page;this.selected=this.page*10+this.selected%10;this.paint()}
 keydown(e){
  const path=typeof e.composedPath==='function'?e.composedPath():[e.target];
  if(this.destroyed||e.defaultPrevented||e.repeat||e.isComposing||e.keyCode===229||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey||path.some(n=>n?.isContentEditable||['INPUT','TEXTAREA','SELECT'].includes(n?.tagName)))return;
  // Keep normal navigation on other buttons and links; the game surface and
  // quickslot controls alone own unmodified Tab paging.
  if(e.key==='Tab'&&!['BODY','CANVAS'].includes(e.target?.tagName)&&!this.slots.includes(e.target)&&e.target!==this.pageButton)return;
  const match=/^F([1-9]|10)$/.exec(e.key);
  if(!match&&e.key!=='Tab'||!this.guard())return;
  e.preventDefault();if(e.key==='Tab')this.flip();else{this.selected=this.page*10+Number(match[1])-1;this.activate(this.selected,'function-key')}
 }
 dragPayload(b){
  if(!this.guard()||!this.source(b))return null;
  const raw=JSON.stringify({binding:binding(b),token:this.context.token});
  return new TextEncoder().encode(raw).length<=512?raw:null;
 }
 drop(index,raw){
  if(!this.guard())return false;
  try{
   if(typeof raw!=='string'||new TextEncoder().encode(raw).length>512)throw Error('size');
   const p=parse(raw,513);
   if(!exact(p,['binding','token'])||!valid(p.binding)||typeof p.token!=='string'||p.token!==this.context.token||!this.source(p.binding))throw Error('shape');
   return this.bind(index,p.binding);
  }catch{this.note='拖放已失效或来源无效，请从当前角色重新拖入。';this.paint();return false}
 }
 paint(){
  if(this.destroyed)return;this.read();
  const ready=this.context.ready;
  this.pageLabel.textContent=`快捷栏 ${this.page+1} / 2`;
  this.pageButton.disabled=!ready;this.targetSelect.disabled=!ready;
  for(let offset=0;offset<10;offset++){
   const index=this.page*10+offset,b=this.bindings[index],s=b?this.sources.find(s=>key(s)===key(b)):null,n=this.slots[offset];
   const text=`F${offset+1} · ${b?(s?.label||(b.kind==='pet-skill'?`出战槽 ${b.caster+1} · 宠技 `:b.kind==='skill'?'技能 ':'物品 ')+b.id)+(s?.available?'':'（暂不可用）'):'空格'}`;
   if(n.textContent!==text)n.textContent=text;
   root.SkillPanel?.paintIcon?.(n,ready&&s?.kind==='skill'&&s.available?s.id:null);
   n.className='quickbar-slot';n.setAttribute('data-quickbar-slot',String(index));n.disabled=!ready;n.draggable=ready&&!!this.source(b);n.setAttribute('aria-pressed',String(index===this.selected));n.setAttribute('aria-label',`第 ${this.page+1} 页 · ${text}`);
  }
  const signature=JSON.stringify(this.sources);
  if(signature!==this.sourceSignature){
   this.sourceSignature=signature;
   const opts=this.sources.map(s=>{const o=this.node('option',s.label+(s.available?'':'（暂不可用）'));o.value=key(s);o.disabled=!s.available;return o});
   if(!opts.length){const o=this.node('option','暂无可绑定来源');o.value='';opts.push(o)}
   this.sourceSelect.replaceChildren(...opts);
  }
  if(!this.sources.some(s=>key(s)===this.selectedSource&&s.available))this.selectedSource=this.sources.find(s=>s.available)?key(this.sources.find(s=>s.available)):'';
  if(this.sourceSelect.value!==this.selectedSource)this.sourceSelect.value=this.selectedSource;
  const skill=ready&&this.sources.find(s=>s.kind==='skill'&&s.available&&key(s)===this.selectedSource);
  root.SkillPanel?.paintIcon?.(this.sourceSelect,skill?.id);
  if(this.targetSelect.value!==String(this.selected))this.targetSelect.value=String(this.selected);
  this.sourceSelect.disabled=!ready||!this.selectedSource;this.bindButton.disabled=!ready||!this.selectedSource;this.clearButton.disabled=!ready||!this.bindings[this.selected];
  const status=[this.note,this.storageNote,!ready?'等待当前角色和连接同步。':''].filter(Boolean).join(' ');
  if(this.status.textContent!==status)this.status.textContent=status;
 }
 destroy(){if(this.destroyed)return;this.destroyed=true;this.document.removeEventListener('keydown',this.keyHandler);this.element.replaceChildren();this.sources=[];this.bindings=empty();this.context={ready:false,identity:'',token:''}}
}
QuickbarUI.MIME=MIME;QuickbarUI.STORAGE_PREFIX=PREFIX;
root.QuickbarUI=QuickbarUI;
if(typeof module==='object'&&module.exports)module.exports=QuickbarUI;
})(typeof window==='object'?window:globalThis);
