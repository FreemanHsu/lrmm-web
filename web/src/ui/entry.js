(function(root){
'use strict';
const el=id=>document.getElementById(id);
const make=(tag,text='')=>Object.assign(document.createElement(tag),{textContent:text});
const preview=row=>'character-creation/type'+row.type+'-head'+row.head+'-rgb565.png';
function portrait(row){
 const image=make('img');
 image.alt=row.name;
 image.src=preview(row);
 return image;
}

function creationControls(container,transport){
 const panel=make('section'),slotFieldset=make('fieldset'),form=make('fieldset');
 panel.className='character-creation-panel';
 panel.setAttribute('aria-label','创建角色');
 slotFieldset.append(make('legend','选择一个空槽'));
 const slots=Array.from({length:3},(_,i)=>{
  const label=make('label'),input=make('input'),text=make('span');
  input.type='radio';
  input.name='character-slot';
  input.value=String(i);
  label.append(input,text);
  slotFieldset.append(label);
  return {label,input,text};
 });
 const nameInput=make('input'),nameHint=make('p');
 nameInput.type='text';
 nameInput.autocomplete='off';
 nameInput.spellcheck=false;
 nameHint.id='character-name-hint';
 nameInput.setAttribute('aria-describedby',nameHint.id);
 const submitButton=make('button'),backButton=make('button');
 container.replaceChildren(panel);
 const choices=make('div'),stats=make('p');
 choices.className='templates';
 nameHint.textContent='2–12 个汉字、字母或数字';
 nameInput.placeholder='输入角色名称';
 nameInput.setAttribute('aria-label','角色名称');
 submitButton.id='remake-create';
 submitButton.textContent='创建角色';
 backButton.textContent='返回选角';
 backButton.disabled=false;
 backButton.onclick=()=>{container.hidden=true;el('character-selection').hidden=false};
 form.replaceChildren(make('legend','选择角色类型'),choices,stats,nameInput,nameHint);
 form.hidden=false;
 panel.replaceChildren(slotFieldset,form,submitButton,backButton);
 return async function open(state){
  const rows=await transport.send('characters/templates');
  if(!rows?.length||state!==transport.state)return;
  let template,slot;
  for(const [i,control] of slots.entries()){
   const used=state.characters.some(c=>c.slot===i);
   control.label.hidden=used;
   control.input.disabled=used;
   control.text.textContent='槽 '+i;
   control.input.onchange=()=>{slot=i};
   if(!used&&slot===undefined)slot=i;
   control.input.checked=slot===i;
  }
  choices.replaceChildren();
  for(const row of rows){
   const button=make('button',row.name);
   button.dataset.template=row.id;
   button.prepend(portrait(row));
   button.onclick=()=>{
    template=row.id;
    for(const b of choices.children)b.setAttribute('aria-pressed',String(b===button));
    const a=row.stats;
    stats.textContent='力量 '+a.str+'　敏捷 '+a.dex+'　准确 '+a.aim+'　幸运 '+a.luck+'　HP '+a.hp+'　MP '+a.mp;
   };
   choices.append(button);
  }
  choices.firstChild.click();
  nameInput.value='';
  submitButton.disabled=false;
  submitButton.onclick=()=>{
   if(state===transport.state)transport.send('characters/create',{slot,template,name:nameInput.value});
  };
  el('character-selection').hidden=true;
  container.hidden=false;
  nameInput.focus();
 };
}

root.startRemake=function(){
 const main=document.querySelector('main'),entry=el('entry');
 const selection=el('character-selection'),creation=el('character-creation'),logout=el('live-disconnect');
 const brand=entry.querySelector('.server-name'),notice=el('login-notice'),progress=el('login-progress');
 const login=make('form'),account=make('input'),password=make('input'),submit=el('character-login');
 const create=make('button','创建新角色');
 const place=make('div'),community=make('div');
 document.title='猎人 MM · 本机重制版';
 brand.querySelector('span').textContent=['18974','18976'].includes(location.port)?'重制版 · v0.11 候选服':location.port==='18972'?'重制版 · 本机验收服':'重制版 · 本机试玩服';
 account.placeholder='账号';
 account.autocomplete='username';
 password.placeholder='密码';
 password.type='password';
 password.autocomplete='current-password';
 for(const input of [account,password]){
  input.setAttribute('aria-label',input.placeholder);
  input.required=true;
 }
 submit.textContent='登录';
 login.append(account,password,submit);
 const musicBar=el('bgm-controls'),lobby=make('details');
 lobby.id='entry-music';
 lobby.append(make('summary','音乐设置'));
 let picker,leaving=false;
 const transport=new root.RemakeConnection({
  lock(busy,note){
   main.inert=busy;
   if(busy){world.closeMenu();world.press=null;windows.end()}
   if(!transport.connected){
    windows.sync(null);dock.sync();social.sync(null);
    // Invalidate asynchronous map loads and old skill targets before reconnect.
    if(world.state)world.clear();
    else if(busy&&transport.state)world.music.clear();
   }
   progress.hidden=!busy||!note;
   progress.textContent=note||'';
   main.dataset.sync=busy?'waiting':'ready';
  },
  gameChanged(){world.game.paint()},
  movementError(message){world.error(message)},
  show(state,note){
   const selecting=state?.phase==='selecting',online=!!state?.ready;
   if(!online){windows.sync(null);dock.sync()}
   social.sync(state);
   main.dataset.phase=state?.phase||'offline';
   notice.textContent=note||'';
   login.hidden=!!state;
   place.hidden=!online;
   if(online){
    if(musicBar.parentNode!==dock.system.body){
     world.music.clear();
     dock.system.body.append(musicBar);
    }
    lobby.hidden=true;
    logout.disabled=!state.features.includes('logout');
    world.sync(state);windows.sync(state);dock.sync();
    if(selection.hidden)return;
   }else{
    if(world.state)world.clear();
    if(musicBar.parentNode!==lobby)lobby.append(musicBar);
    lobby.hidden=false;
    world.music.entry(leaving?null:state?.phase||'offline');
   }
   create.onclick=null;
   el('remake-create').onclick=null;
   creation.hidden=true;
   creatorName.value='';
   // Retire the previous panel before a late confirm/cancel promise paints it.
   picker?.setState({});
   picker=null;
   selection.hidden=!selecting;
   selection.replaceChildren();
   if(selecting){
    const {epoch,selection_id,characters,features}=state;
    picker=new root.CharacterSelectionUI({container:selection,
     onSelect:({slot})=>{
      if(state===transport.state)return transport.send('characters/select',{slot,character_id:characters.find(c=>c.slot===slot).id});
     },onCancel:()=>transport.send('characters/cancel')});
    picker.setState({phase:'selecting',epoch,character_selection:{epoch,selection_id,characters,status:'waiting'}});
    for(const c of characters)picker.slots[c.slot].label.prepend(portrait(c));
    if(!characters.length)picker.status.textContent='还没有角色，请先创建。';
    picker.confirmButton.hidden=!characters.length||!features.includes('enter057');
    create.hidden=characters.length===3||!features.includes('characters');
    create.onclick=()=>openCreator(state);
    picker.cancelButton.before(create);
   }
  }
 });
 const world=new root.RemakeWorld(place,transport);
 const party=make('div'),trade=make('div'),guild=make('div');
 const social=new root.RemakeCommunity(community,transport,root.RemakeSocial,party,trade,guild,
  (party,until)=>world.syncParty(party,until));
 entry.replaceChildren(brand,party,trade,guild,login,notice,progress,lobby);
 place.className='place';
 main.replaceChildren(entry,selection,creation,place,community);
 main.className='remake';
 const windows=new root.RemakeWindows(world);
 const dock=new root.RemakeDock(windows);
 const openCreator=creationControls(creation,transport),creatorName=creation.querySelector('input[type=text]');
 login.onsubmit=event=>{
  event.preventDefault();
  transport.send('login',{account:account.value,password:password.value});
  account.value='';
  password.value='';
 };
 logout.onclick=()=>transport.send('logout');
 transport.view.show(null);
 transport.sync();
 root.addEventListener('offline',()=>{if(transport.connected)transport.retry()});
 root.addEventListener('online',()=>{if(!transport.connected&&!transport.busy)transport.sync()});
 // A frozen tab may miss the stream close while another tab signs out.
 // Probe only the catalog. A state refresh still goes through sync().
 document.addEventListener('resume',()=>{
  if(!leaving&&transport.contentID)transport.request('config').catch(()=>{});
 });
 root.addEventListener('pagehide',()=>{leaving=true;transport.stop();transport.state=null;transport.view.show(null);main.inert=true});
 root.addEventListener('pageshow',e=>{leaving=false;if(e.persisted)transport.sync()});
};
})(window);
