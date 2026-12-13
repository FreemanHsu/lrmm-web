/* S1 uses the regular character controls, 057 map layers and exact avatar
   catalog. No movement, local simulation, equipment UI or gateway listeners. */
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
function load(url){
 const image=new Image();
 image.src=url;
 return image.decode().then(()=>image);
}
async function drawPlayer(canvas,player,current){
 const map=root.MAP_WORLDS[player.map],nav=root.WorldNavigation,renderer=root.MapObjectRenderer;
 renderer.validateWorld(map);
 const avatar=new root.AvatarRenderer(root.LRMM_AVATARS);
 // The S1 schema guarantees empty gear and no pets for every character.
 const [ground,objects]=await Promise.all([load(map.ground_atlas),load(map.objects_atlas),
  avatar.select({player:{type:player.type,color:player.head},inventory:{equipment:{},pocket:{}},pets_snapshot_complete:true},current)]);
 if(!current())return;
 if(!avatar.current)throw Error('avatar');
 const ctx=canvas.getContext('2d',{willReadFrequently:true}),pos=nav.gridToWorld(...player.cell);
 const camera={x:pos.x-canvas.width/2,y:pos.y-canvas.height/2};
 ctx.imageSmoothingEnabled=false;
 renderer.drawGround(ctx,ground,map,camera);
 const layers=[[],[],[]];
 for(const o of map.objects){
  if(!o.visible)continue;
  const t=map.textures[o.texture],x=o.x+t.dx-camera.x,y=o.y+t.dy-camera.y;
  if(x+t.w<0||y+t.h<0||x>=canvas.width||y>=canvas.height)continue;
  layers[o.category].push({y:o.y,draw:()=>renderer.draw(ctx,objects,o,t,camera,nav.objectOpacity(o,t,pos))});
 }
 layers[0].push({y:pos.y,draw:()=>{
  ctx.fillStyle='#17102655';
  ctx.beginPath();
  ctx.ellipse(canvas.width/2,canvas.height/2,16,6,0,0,2*Math.PI);
  ctx.fill();
  avatar.draw(ctx,{pos,direction:0,elapsed:0},camera,0);
 }});
 for(const i of [2,0,1]){
  if(i!==1)layers[i].sort((a,b)=>a.y-b.y);
  for(const item of layers[i])item.draw();
 }
 ctx.textAlign='center';
 ctx.font='bold 16px system-ui';
 ctx.lineWidth=4;
 ctx.strokeStyle='#1c2435';
 ctx.fillStyle='#fff8c5';
 ctx.strokeText(player.name,canvas.width/2,canvas.height/2+28);
 ctx.fillText(player.name,canvas.width/2,canvas.height/2+28);
 canvas.dataset.player=player.id;
 canvas.setAttribute('aria-label',map.label+' · '+player.name+' · '+player.cell.join(', '));
 canvas.hidden=false;
}

// Retain the creation form's name, slot and action controls. The remake uses
// server-defined templates in place of client-side head and point allocation.
function creationControls(container,transport){
 const ui=new root.CharacterCreationUI({container});
 const {panel,slotFieldset,slots,form,nameInput,nameHint,submitButton,backButton}=ui;
 const choices=make('div'),stats=make('p');
 choices.className='templates';
 nameHint.textContent='2–12 个汉字、字母或数字';
 nameInput.placeholder='输入角色名称';
 nameInput.oninput=null;
 nameInput.removeAttribute('aria-invalid');
 nameInput.disabled=false;
 nameInput.setAttribute('aria-label','角色名称');
 submitButton.id='remake-create';
 submitButton.textContent='创建角色';
 backButton.textContent='返回选角';
 backButton.disabled=false;
 backButton.onclick=()=>{container.hidden=true;el('character-selection').hidden=false};
 form.replaceChildren(make('legend','选择角色类型'),choices,stats,nameInput,nameHint);
 form.hidden=false;
 panel.replaceChildren(slotFieldset,form,submitButton,backButton);
 panel.hidden=false;
 slotFieldset.disabled=false;
 form.disabled=false;
 return async function open(state){
  const rows=await transport.send('characters/templates');
  if(!rows||state!==transport.state)return;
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
 const main=document.querySelector('main'),entry=el('entry'),canvas=el('world'),position=el('position');
 const selection=el('character-selection'),creation=el('character-creation'),logout=el('live-disconnect');
 const brand=entry.querySelector('.server-name'),notice=el('login-notice'),progress=el('login-progress');
 const login=make('form'),account=make('input'),password=make('input'),submit=el('character-login');
 const create=make('button','创建新角色');
 const place=make('div'),hud=make('div');
 document.title='猎人 MM · 本机重制版';
 brand.querySelector('span').textContent=location.port==='18802'?'重制版 · 本机验收服':'重制版 · 本机试玩服';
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
 entry.replaceChildren(brand,login,notice,progress);
 hud.className='hud';
 place.className='place';
 hud.append(position,logout);
 place.append(canvas,hud);
 main.replaceChildren(entry,selection,creation,place);
 main.className='remake';
 let generation=0,picker;
 const transport=new root.RemakeConnection({
  lock(busy,note){
   main.inert=busy;
   progress.hidden=!busy||!note;
   progress.textContent=note||'';
   main.dataset.sync=busy?'waiting':'ready';
  },
  show(state,note){
   const ticket=++generation;
   const selecting=state?.phase==='selecting',online=!!state?.ready;
   main.dataset.phase=state?.phase||'offline';
   notice.textContent=note||'';
   login.hidden=!!state;
   place.hidden=!online;
   canvas.hidden=true;
   canvas.width=canvas.width;
   delete canvas.dataset.player;
   canvas.removeAttribute('aria-label');
   create.onclick=null;
   el('remake-create').onclick=null;
   position.textContent='';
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
   if(online){
    const p=state.world.player;
    logout.disabled=!state.features.includes('logout');
    position.textContent=p.name+'　等级 '+p.level+'　·　马吉利塔 '+p.map+'　('+p.cell.join(', ')+')';
    drawPlayer(canvas,p,()=>generation===ticket).catch(()=>{
     if(generation===ticket)notice.textContent='地图或角色资源加载失败，请刷新重试。';
    });
   }
  }
 });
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
 root.addEventListener('pagehide',()=>{transport.stop();transport.state=null;transport.view.show(null);main.inert=true});
 root.addEventListener('pageshow',e=>{if(e.persisted)transport.sync()});
};
})(window);
