/* Bind to a skill key or a consumable kind, never a stale inventory instance.
   A pet action resolves the current selected member at the time of dispatch. */
(function(root){
'use strict';
const potions={8344:'小红',8345:'小蓝',4338:'大红',4339:'大蓝'};
const orders={attack:'宠攻击',move:'宠移动',follow:'宠归队',hp:'宠补血',mp:'宠补魔'};
function choices(w){
 const options=new Map();
 for(const skill of w.game.skills.rows){
  options.set('skill/'+skill.key,{kind:'skill',name:skill.name,detail:skill.name+' · '+skill.mp+' MP',skill});
 }
 for(const [key,name] of Object.entries(potions)){
  const items=(w.game.bag||[]).filter(i=>i.kind===Number(key)&&i.qty>0).sort((a,b)=>a.slot-b.slot);
  const qty=items.reduce((sum,item)=>sum+item.qty,0);
  const label=w.game.economy.items[key]?.name||name;
  options.set('use/'+key,{kind:'use',name,detail:'主人 · '+label+' ×'+qty+' · 按背包格顺序使用',qty,item:items[0]});
 }
 for(const [key,name] of Object.entries(orders)){
  const label={hp:'使用小红',mp:'使用小蓝',attack:'攻击当前怪物',move:'选择落点',follow:'返回主人身边'}[key];
  options.set('pet/'+key,{kind:'pet',name,key,detail:'当前所选宠物 · '+label});
 }
 return options;
}
function classic(options){
 const skills=[...options.keys()].filter(k=>k.startsWith('skill/')).slice(0,18);
 return Array.from({length:18},(_,i)=>skills[i]||'');
}
function restore(value,options){
 if(!Array.isArray(value)||value.length!==18||value.some(k=>k!==''&&!options.has(k)))return classic(options);
 const ids=value.filter(Boolean);
 return ids.length===new Set(ids).size?value:classic(options);
}
function assign(keys,index,value){
 const result=keys.slice(),other=value?keys.indexOf(value):-1;
 if(other>=0)result[other]=keys[index];
 result[index]=value;
 return result;
}
function activate(game,choice){
 const {net,w}=game;
 if(!net.connected||net.busy||!net.state?.ready||!w||net.state.world!==w)return '请等待重新同步。';
 if(net.gameOp?.id)return '正在等待确认，请勿重复提交。';
 if(!choice)return '空快捷格，右键或点「设置」绑定。';
 if(choice.kind==='skill'){
  const s=choice.skill;
  if(!s.level)return s.name+'尚未学习，请打开技能窗。';
  if(w.game.skills.casting)return '正在施法，请稍候。';
  if(s.remaining||s.remaining_ms)return s.name+'冷却中。';
  if(s.enemy&&!game.enemy())return '请先选择当前地图上的怪物。';
  game.adventure.cast(s);
 }else if(choice.kind==='use'){
  if(!choice.item)return '背包没有'+choice.name+'，请先补给。';
  const hp=[8344,4338].includes(choice.item.kind);
  if(hp?w.player.stats.hp>=w.game.max_hp:w.player.stats.mp>=w.game.max_mp)return '主人'+(hp?'生命':'魔力')+'已满，无需用药。';
  game.adventure.assist.manual();
  net.game('use',{target:choice.item.id});
 }else{
  const pet=game.pets.selected();
  if(!pet||!(pet.hp>0))return '请先选择一只存活的宠物。';
  if(['hp','mp'].includes(choice.key)){
   const kind=choice.key==='hp'?8344:8345;
   if(!(w.game.bag||[]).some(i=>i.kind===kind&&i.qty>0))return '请先补充'+potions[kind]+'。';
  }
  const action=document.getElementById('pet-'+choice.key);
  if(action.disabled)return '宠物状态或目标不符，请到宠物窗核对。';
  action.click();
 }
 return '';
}
function numberKey(e){
 if(e.defaultPrevented||e.isComposing||e.keyCode===229||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey||
    e.repeat||e.target.closest?.('input,select,textarea,[contenteditable],dialog'))return -1;
 return /^[1-9]$/.test(e.key)?Number(e.key)-1:-1;
}
if(typeof module==='object'&&module.exports){module.exports={choices,classic,restore,assign,activate,numberKey};return}
const make=(tag,textContent='')=>Object.assign(document.createElement(tag),{textContent});
function button(label,onclick){return Object.assign(make('button',label),{type:'button',onclick})}
class Shortcuts{
 constructor(desk){
  this.desk=desk;
  const bar=this.bar=make('nav');bar.id='hotbar';bar.dataset.overlay='';bar.setAttribute('aria-label','快捷栏');
  this.turn=button('',()=>{this.clearNote();this.page=1-this.page;this.paint()});
  this.turn.title='切换快捷页';
  this.slots=Array.from({length:9},(_,i)=>{
   const n=button('',()=>this.invoke(i));
   n.id='hotbar-'+(i+1);n.draggable=true;
   n.setAttribute('aria-keyshortcuts',String(i+1));
   n.oncontextmenu=e=>{e.preventDefault();this.edit(i)};
   n.ondragstart=e=>{
    this.drag={index:9*this.page+i,session:this.desk.session};
    e.dataTransfer.setData('text/plain','');e.dataTransfer.effectAllowed='move';
   };
   n.ondragover=e=>{if(this.drag)e.preventDefault()};
   n.ondrop=e=>{
    if(!this.drag||this.drag.session!==this.desk.session)return;
    e.preventDefault();
    const from=this.drag.index,to=this.page*9+i;
    [this.keys[from],this.keys[to]]=[this.keys[to],this.keys[from]];
    this.cancelDrag();this.save();
   };
   n.ondragend=()=>this.cancelDrag();
   return n;
  });
  this.note=make('output');this.note.id='hotbar-note';
  bar.append(...this.slots,this.turn,button('设置',()=>this.edit(0)),this.note);
  desk.world.game.panel.append(bar);
  const box=this.box=make('dialog');box.id='hotbar-editor';box.className='window-review';
  box.setAttribute('aria-label','快捷栏设置');
  this.position=make('select');this.position.setAttribute('aria-label','快捷格');
  this.choice=make('select');this.choice.setAttribute('aria-label','绑定动作');
  this.hint=make('p');
  this.position.onchange=()=>this.current();
  this.choice.onchange=()=>this.preview();
  const apply=button('绑定',()=>this.bind(this.choice.value));
  const clear=button('清除本格',()=>this.bind(''));
  const reset=button('恢复经典键位',()=>{
   this.keys=classic(this.options());this.page=0;this.save();box.close();
  });
  box.append(make('strong','快捷栏设置'),this.position,this.choice,this.hint,
   button('取消',()=>box.close()),apply,clear,reset);
  bar.after(box);
  box.onkeydown=e=>e.stopPropagation();
  const leave=()=>{this.cancelDrag();this.clearNote()};
  root.addEventListener('blur',leave);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)leave()});
  document.addEventListener('pointerdown',e=>{if(!bar.contains(e.target))this.clearNote()},true);
  document.addEventListener('keydown',e=>{
   if(e.key==='Escape')this.clearNote();
   if(!this.session||document.hidden||this.desk.drag||this.desk.modal||document.querySelector('dialog[open]'))return;
   const i=numberKey(e);
   if(i<0||e.target.closest?.('[data-social-window],#player-menu,#chat-panel,#trade-panel,#party-panel,#guild-panel'))return;
   e.stopPropagation();e.preventDefault();
   if(!this.drag)this.invoke(i);
  },true);
 }
 options(){return choices(this.desk.world.game.w)}
 cancelDrag(){this.drag=null}
 clearNote(){
  clearTimeout(this.timer);
  this.timer=null;
  if(this.note.textContent)this.note.textContent='';
 }
 sync(){
  const {session,prefix}=this.desk;
  if(this.session!==session){
   this.box.close();this.cancelDrag();this.clearNote();
   this.session=session;this.page=0;this.keys=[];this.stamp='';
   for(const b of this.slots){b.textContent='';b.title=''}
   if(!session)return;
   this.storage=prefix?prefix+'hotbar':null;
   let saved;
   if(this.storage)try{saved=JSON.parse(localStorage.getItem(this.storage))}catch{}
   this.keys=restore(saved,this.options());
  }
  if(!session)return;
  const g=this.desk.world.game.w.game;
  const stamp=[g.version,...g.skills.rows.map(r=>r.remaining||0)].join('/');
  if(stamp!==this.stamp){this.stamp=stamp;this.paint()}
 }
 save(){
  this.clearNote();
  if(this.storage)try{localStorage.setItem(this.storage,JSON.stringify(this.keys))}catch{}
  this.paint();
 }
 paint(){
  const options=this.options();
  this.turn.textContent=(this.page+1)+'/2';
  this.slots.forEach((b,i)=>{
   const c=options.get(this.keys[this.page*9+i]);
   const name=c?.skill?.remaining?c.skill.remaining+'s':c?.name||'空';
   b.replaceChildren(make('small',String(i+1)),make('span',name));
   b.title=(c?.detail||'未绑定')+' · 右键调整，拖动换位';
   b.dataset.inactive=String(!c||!!c.skill&&(!c.skill.level||!!c.skill.remaining)||c.qty===0);
  });
 }
 invoke(i){
  const c=this.options().get(this.keys[this.page*9+i]);
  this.clearNote();
  const message=activate(this.desk.world.game,c);
  if(!message)return;
  this.note.textContent=message;
  this.timer=setTimeout(()=>this.clearNote(),3800);
 }
 edit(i){
  if(this.box.open||!this.session)return;
  this.clearNote();
  this.position.replaceChildren(...this.keys.map((k,j)=>new Option('第 '+(Math.floor(j/9)+1)+' 页 · 数字 '+(j%9+1),String(j))));
  this.position.value=String(this.page*9+i);
  this.choice.replaceChildren(new Option('空格',''),...[...this.options()].map(([k,c])=>new Option(c.detail,k)));
  this.current();this.box.showModal();
 }
 current(){
  this.choice.value=this.keys[Number(this.position.value)];this.preview();
 }
 preview(){
  const old=this.keys.indexOf(this.choice.value);
  this.hint.textContent=this.choice.value&&old>=0&&old!==Number(this.position.value)?
   '已绑定第 '+(Math.floor(old/9)+1)+' 页数字 '+(old%9+1)+'，确认后两格交换。':'数字键 1–9 使用当前页。药水默认给主人，宠物操作以当前选择为准。';
 }
 bind(value){
  const i=Number(this.position.value);
  this.keys=assign(this.keys,i,value);this.page=Math.floor(i/9);
  this.save();this.box.close();
 }
}
root.RemakeShortcuts=Shortcuts;
})(globalThis);
