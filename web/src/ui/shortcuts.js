/* Bind to a skill key or a consumable kind, never a stale inventory instance.
   A pet action resolves the current selected member at the time of dispatch. */
(function(root){
'use strict';
const slots=10;
// One-based cells from skill.an. Names and effects are the web game's.
const icons={fireball:8,heal:6,nova:13,chorus:12,focus:28,weaken:9,stun:4,bite:14,cleave:2,
 siphon:5,pierce:3,renewal:17,guard:7,pet_mend:17,twin_slash:28,palm_strike:15,frost_arrow:27,
 tide:10,rally:29,pet_shell:18,silence:20,snare:10,barrier:21,pet_flame:19,purge:25,rupture:22,
 whirlwind:1,countershot:26,sanctuary:30,comet:24};
function icon(node,key){
 const cell=icons[key];
 if(!cell)return false;
 node.className='skill-icon';
 node.style.backgroundPosition=-30*(cell-1)+'px 0';
 return true;
}
const potions={8344:'小红',8345:'小蓝',4338:'大红',4339:'大蓝'};
const orders={attack:'宠攻击',move:'宠移动',follow:'宠归队',hp:'宠补血',mp:'宠补魔'};
function choices(w){
 const options=new Map();
 for(const skill of w.game.skills.rows){
  options.set('skill/'+skill.key,{kind:'skill',name:skill.name,detail:skill.name+' · '+skill.mp+' MP',skill});
 }
 // The published medicine list is independent of the current stock. A
 // depleted stack must not invalidate a saved layout at the next login.
 const defs=w.game.economy.items;
 const supplies=Object.entries(potions).concat(Object.entries(defs).filter(([id,d])=>d.medicine&&!Object.hasOwn(potions,id))
  .map(([id,d])=>[id,d.name]));
 for(const [key,name] of supplies){
  const items=(w.game.bag||[]).filter(i=>i.kind===Number(key)&&i.qty>0).sort((a,b)=>a.slot-b.slot);
  const qty=items.reduce((sum,item)=>sum+item.qty,0);
  const label=defs[key]?.name||name,m=defs[key]?.medicine;
  const detail=m?label+' #'+key+' · '+m.stat.toUpperCase()+' +'+m.amount+' · 选主人或出战宠':'主人 · '+label;
  options.set('use/'+key,{kind:'use',name,detail:detail+' ×'+qty+' · 按背包格顺序使用',qty,item:items[0],
   medicine:m,readyAt:w.game.economy.medicine_ready?.[key]||0});
 }
 for(const [key,name] of Object.entries(orders)){
  const label={hp:'使用小红',mp:'使用小蓝',attack:'攻击当前怪物',move:'选择落点',follow:'返回主人身边'}[key];
  options.set('pet/'+key,{kind:'pet',name,key,detail:'当前所选宠物 · '+label});
 }
 for(let slot=0;slot<3;slot++){
  const pet=w.game.pets?.list?.find(p=>p.place==='team'&&p.slot===slot);
  const r=pet?.innate,name='宠 '+(slot+1);
  options.set('innate/'+slot,{kind:'innate',name,slot,pet,detail:name+' · '+(r?r.name+' Lv.'+r.level+' · '+r.mp+' MP':'出战位天赋')});
 }
 return options;
}
function classic(options){
 const skills=[...options.keys()].filter(k=>k.startsWith('skill/')).slice(0,slots*2);
 return Array.from({length:slots*2},(_,i)=>skills[i]||'');
}
function restore(value,options){
 // A phase-12 layout had nine bindings on each page. Keep both pages' digit keys.
 if(Array.isArray(value)&&value.length===18)value=[...value.slice(0,9),'',...value.slice(9),''];
 if(!Array.isArray(value)||value.length!==slots*2||value.some(k=>k!==''&&!options.has(k)))return classic(options);
 const ids=value.filter(Boolean);
 return ids.length===new Set(ids).size?value:classic(options);
}
function assign(keys,index,value){
 const result=keys.slice(),other=value?keys.indexOf(value):-1;
 if(other>=0)result[other]=keys[index];
 result[index]=value;
 return result;
}
function activate(game,choice,pointer=false){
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
 }else if(choice.kind==='innate'){
  const pet=w.game.pets?.list?.find(p=>p.place==='team'&&p.slot===choice.slot);
  if(!pet?.innate||pet.id!==choice.pet?.id||!pet.hp)return '请先核对出战位和宠物状态。';
  if(w.game.skills.casting)return '正在施法，请稍候。';
  if(w.game.skills.innate_ms?.[pet.id])return pet.innate.name+'冷却中。';
  if((pet.effective_mp??pet.mp)<pet.innate.mp)return '宠物 MP 不足。';
  if(pet.innate.enemy&&!game.enemy())return '请先选择当前地图上的怪物。';
  game.adventure.castInnate(pet);
 }else if(choice.kind==='use'){
  if(!choice.item)return '背包没有'+choice.name+'，请先补给。';
  if(choice.medicine){
   const i=choice.item,e=game.economy,field=game.field;
   const first=w.game.bag?.filter(x=>x.kind===i.kind&&x.qty>0).sort((a,b)=>a.slot-b.slot)[0];
   if(!first||first.id!==i.id||first.slot!==i.slot)return '背包格已变化，请重新选择。';
   const delay=(w.game.economy.medicine_ready?.[i.kind]||0)-e.now();
   if(delay>0)return '同种药水冷却中，还需 '+delay+' 毫秒。';
   // Clicking a potion always asks. A key may address exactly one explicit
   // fighter. In a group, mode is merely the first member of the selection.
   if(pointer||!field||field.group||['all','none'].includes(field.mode))return e.chooseMedicine(i.id);
   if(field.mode!=='hero'&&!w.game.pets?.list?.some(p=>p.place==='team'&&p.id===field.mode&&p.hp>0&&!p.petrified))
    return '出战成员已变化，请重新选择。';
   // Looking at a different companion does not change the fighter. Avoid
   // consuming a dose until the player resolves that visible ambiguity.
   if(game.npcs?.desk?.all?.get('pets')?.shell?.hidden===false){
    const viewed=game.pets.selected();
    if(viewed&&viewed.id!==field.mode)return e.chooseMedicine(i.id);
   }
   e.useItem(i.id,field.mode);
   return '';
  }
  const hp=[8344,4338].includes(choice.item.kind);
  if(hp?w.player.stats.hp>=w.game.max_hp:w.player.stats.mp>=w.game.max_mp)return '主人'+(hp?'生命':'魔力')+'已满，无需用药。';
  game.adventure.assist.manual();
  net.game('use',{target:choice.item.id});
 }else{
  const pet=game.pets.selected();
  if(!pet||pet.petrified||!(pet.hp>0))return '请先选择一只存活的宠物。';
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
function modified(e){
 return e.defaultPrevented||e.isComposing||e.keyCode===229||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey||
    e.repeat||e.target.closest?.('input,select,textarea,[contenteditable],dialog');
}
function numberKey(e){
 if(modified(e))return -1;
 if(/^F([1-9]|10)$/.test(e.key))return Number(e.key.slice(1))-1;
 return /^[1-9]$/.test(e.key)?Number(e.key)-1:-1;
}
function fieldKey(e,memberKeys){
 if(modified(e))return;
 if(e.key.toLowerCase()==='z')return 'pick';
 if(e.code==='Backquote'||e.key==='`')return -1;
 if(memberKeys&&/^Digit[1-8]$/.test(e.code))return e.code==='Digit8'?-1:Number(e.code.slice(-1))-1;
}
if(typeof module==='object'&&module.exports){module.exports={choices,classic,restore,assign,activate,numberKey,fieldKey};return}
const make=(tag,textContent='')=>Object.assign(document.createElement(tag),{textContent});
function button(label,onclick){return Object.assign(make('button',label),{type:'button',onclick})}
class Shortcuts{
 constructor(desk){
  this.desk=desk;
  this.members=make('input');this.members.type='checkbox';this.members.id='field-keys';
  const label=make('label');
  label.append(this.members,' 数字选成员（1 主人，2–4 宠物，5–7 组合，8 全队）。关闭后数字使用快捷格。');
  document.getElementById('field-orders').after(label);
  this.members.onchange=()=>{
   if(this.storage)try{localStorage.setItem(this.storage+'.members',String(this.members.checked))}catch{}
   this.paint();
  };
  const bar=this.bar=make('nav');bar.id='hotbar';bar.dataset.overlay='';bar.setAttribute('aria-label','快捷栏');
  this.turn=button('',()=>{this.clearNote();this.page=1-this.page;this.paint()});
  this.turn.title='切换快捷页（Tab）';this.turn.className='hotbar-page';
  const fold=button('收起快捷栏',()=>{
   const folded=bar.classList.toggle('folded');
   fold.title=fold.textContent=folded?'展开快捷栏':'收起快捷栏';
   fold.setAttribute('aria-expanded',String(!folded));
  });
  fold.title=fold.textContent;fold.className='hotbar-fold';fold.setAttribute('aria-expanded','true');
  this.slots=Array.from({length:slots},(_,i)=>{
   const n=button('',()=>this.invoke(i,true));
   n.id='hotbar-'+(i+1);n.draggable=true;
   n.setAttribute('aria-keyshortcuts','F'+(i+1)+(i<9?' '+(i+1):''));
   n.oncontextmenu=e=>{
    e.preventDefault();
    if(!this.session||this.drag||this.desk.modal)return;
    const index=this.page*slots+i;
    if(this.keys[index]&&!e.shiftKey){
     this.keys=assign(this.keys,index,'');this.save();
    }else this.edit(i);
   };
   n.ondragstart=e=>{
    this.drag={index:slots*this.page+i,session:this.desk.session};
    e.dataTransfer.setData('text/plain','');e.dataTransfer.effectAllowed='move';
   };
   n.ondragover=e=>{if(this.drag)e.preventDefault()};
   n.ondrop=e=>{
    if(!this.drag||this.drag.session!==this.desk.session)return;
    e.preventDefault();
    const {index:from,key}=this.drag,to=this.page*slots+i;
    if(key){
     const choice=this.options().get(key);
     if(!choice||choice.kind==='use'&&!choice.item)return this.cancelDrag();
     this.keys=assign(this.keys,to,key);
    }else [this.keys[from],this.keys[to]]=[this.keys[to],this.keys[from]];
    this.cancelDrag();this.save();
   };
   n.ondragend=()=>this.cancelDrag();
   return n;
  });
  this.note=make('output');this.note.id='hotbar-note';
  const settings=button('设置',()=>this.edit(0));settings.className='hotbar-settings';
  bar.append(...this.slots,this.turn,fold,settings,this.note);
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
   // Tab remains normal focus traversal whenever a control has focus.
   if(e.key==='Tab'&&!modified(e)&&!this.drag&&(e.target===document.body||e.target===desk.world.canvas)){
    e.stopPropagation();e.preventDefault();this.turn.click();return;
   }
   if(e.target.closest?.('[data-social-window],#player-menu,#chat-panel,#trade-panel,#party-panel,#guild-panel'))return;
   const command=fieldKey(e,this.members.checked);
   if(command!==undefined){
    e.stopPropagation();e.preventDefault();
    if(this.drag)return;
    const field=desk.world.game.field;
    if(command==='pick')field.pick();else field.select(command);
    return;
   }
   const i=numberKey(e);
   if(i<0)return;
   e.stopPropagation();e.preventDefault();
   if(!this.drag)this.invoke(i);
  },true);
 }
 source(button,key){
  if(key.startsWith('use/')&&!Object.hasOwn(potions,key.slice(4))&&
     !this.desk.world.game.w?.game.economy?.items?.[key.slice(4)]?.medicine)return;
  button.draggable=true;
  button.ondragstart=e=>{
   if(!this.session||this.desk.modal||this.desk.drag||!this.options().has(key))return e.preventDefault();
   this.drag={key,session:this.session};
   e.dataTransfer.setData('text/plain','');e.dataTransfer.effectAllowed='copy';
  };
  button.ondragend=()=>this.cancelDrag();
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
   clearTimeout(this.readyTimer);
   this.box.close();this.cancelDrag();this.clearNote();
   this.position.replaceChildren();this.choice.replaceChildren();this.hint.textContent='';
   this.storage=null;
   this.session=session;this.page=0;this.keys=[];this.stamp='';
   for(const b of this.slots){b.textContent='';b.title='';b.removeAttribute('aria-label')}
   if(!session)return;
   this.storage=prefix?prefix+'hotbar':null;
   let saved,mode;
   if(this.storage)try{
    saved=JSON.parse(localStorage.getItem(this.storage));
    mode=localStorage.getItem(this.storage+'.members');
   }catch{}
   // Retain existing custom digit bindings until their owner opts in.
   this.members.checked=mode==null?!Array.isArray(saved):mode==='true';
   this.keys=restore(saved,this.options());
  }
  if(!session)return;
  const g=this.desk.world.game.w.game;
  const stamp=[g.version,...g.skills.rows.map(r=>r.remaining||0),
   ...Object.values(g.skills.innate_ms||{}).map(ms=>Math.ceil(ms/1000))].join('/');
  if(stamp!==this.stamp){this.stamp=stamp;this.paint()}
 }
 save(){
  this.clearNote();
  if(this.storage)try{
   localStorage.setItem(this.storage,JSON.stringify(this.keys));
   localStorage.setItem(this.storage+'.members',String(this.members.checked));
  }catch{}
  this.paint();
 }
 paint(){
  const options=this.options();
  clearTimeout(this.readyTimer);
  let next=Infinity;
  this.turn.textContent=(this.page+1)+'/2';
  this.turn.dataset.page=String(this.page+1);
  this.slots.forEach((b,i)=>{
   const key=this.keys[this.page*slots+i],c=options.get(key),hotkey='F'+(i+1);
   const digit=i<9&&(!this.members.checked||i===8);
   b.setAttribute('aria-keyshortcuts',hotkey+(digit?' '+(i+1):''));
   const art=make('span');
   if(c?.kind==='use'){
    art.className='item-icon';art.dataset.kind=key.slice(4);
   }else if(c?.kind==='innate'&&c.pet?.innate){
    art.className='skill-icon';art.style.backgroundPosition=-30*(c.pet.innate.id-1)+'px 0';
   }else if(c&&!icon(art,c.skill?.key))art.textContent=c.name;
   b.replaceChildren(make('small',hotkey),art);
   const wait=c?.medicine?Math.max(0,c.readyAt-this.desk.world.game.economy.now()):0;
   if(wait)next=Math.min(next,wait);
   const remaining=c?.kind==='innate'?Math.ceil((this.desk.world.game.w.game.skills.innate_ms?.[c.pet?.id]||0)/1000):
    wait?Math.ceil(wait/1000):c?.skill?.remaining;
   if(remaining||c?.kind==='use')b.append(make('b',remaining?remaining+'s':String(c.qty)));
   const name=hotkey+' '+(c?.detail||'未绑定')+(c?.skill&&!c.skill.level?' · 未学习':'');
   b.setAttribute('aria-label',name);
   b.title=name+(c?.medicine?' · 点击选对象，按键给单独指挥的成员。右键头像切换指挥，左键查看详情。':'')+
    (c?' · 右键清除，拖动换位，Shift+右键调整':' · 右键设置或拖入药水、技能');
   b.dataset.inactive=String(!c||!!remaining||!!c.skill&&!c.skill.level||c.qty===0||c.kind==='innate'&&!c.pet?.hp);
  });
  if(next<Infinity)this.readyTimer=setTimeout(()=>{if(this.session)this.paint()},next);
 }
 invoke(i,pointer=false){
  const c=this.options().get(this.keys[this.page*slots+i]);
  this.clearNote();
  const message=activate(this.desk.world.game,c,pointer);
  if(!message)return;
  this.note.textContent=message;
  this.timer=setTimeout(()=>this.clearNote(),3800);
 }
 edit(i){
  if(this.box.open||!this.session)return;
  this.clearNote();
  this.position.replaceChildren(...this.keys.map((k,j)=>new Option('第 '+(Math.floor(j/slots)+1)+' 页 · F'+(j%slots+1),String(j))));
  this.position.value=String(this.page*slots+i);
  this.choice.replaceChildren(new Option('空格',''),...[...this.options()].map(([k,c])=>new Option(c.detail,k)));
  this.current();this.box.showModal();
 }
 current(){
  this.choice.value=this.keys[Number(this.position.value)];this.preview();
 }
 preview(){
  const old=this.keys.indexOf(this.choice.value);
  this.hint.textContent=this.choice.value&&old>=0&&old!==Number(this.position.value)?
   '已绑定第 '+(Math.floor(old/slots)+1)+' 页 F'+(old%slots+1)+'，确认后两格交换。':'F1–F10 使用当前页。数字选成员可在「目标与拾取」中切换。';
 }
 bind(value){
  const i=Number(this.position.value);
  this.keys=assign(this.keys,i,value);this.page=Math.floor(i/slots);
  this.save();this.box.close();
 }
}
Shortcuts.icon=icon;
root.RemakeShortcuts=Shortcuts;
})(globalThis);
