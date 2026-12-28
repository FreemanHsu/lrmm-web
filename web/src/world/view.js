/* Authoritative snapshots drive the shared world scene. The only extrapolation
   allowed is along adjacent cells already chosen by the server. */
(function(root){
'use strict';
const el=id=>document.getElementById(id);
const make=(tag,text='',id='')=>Object.assign(document.createElement(tag),{textContent:text,id});
const project=cell=>root.WorldNavigation.gridToWorld(...cell);
const point=([x,y])=>({x,y});
const distance=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
function sample(path,steps){
 const index=Math.min(path.length-1,Math.max(0,Math.floor(steps)));
 const a=project(path[index]),b=project(path[index+1]||path[index]);
 const t=Math.max(0,steps-index);
 return {x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t};
}
class Motion {
 constructor(row,now){
  this.pos=project(row.cell);this.since=now;
  this.update(row,now);
 }
 update(row,now){
  const old=this.row;
  this.row=row;this.direction=row.direction||0;
  const path=[row.cell,...(row.moving?row.preview||[]:[])];
  if(old&&old.moving===row.moving&&JSON.stringify(path)===JSON.stringify(this.path))return;
  if(old?.moving!==row.moving)this.since=now;
  this.path=path;this.at=now;
  const p=project(row.cell);
  const snap=!old||distance(old.cell,row.cell)>2||Math.hypot(this.pos.x-p.x,this.pos.y-p.y)>96;
  this.offset=snap?{x:0,y:0}:{x:this.pos.x-p.x,y:this.pos.y-p.y};
  if(snap)this.pos=p;
 }
 frame(now){
  const dt=Math.max(0,now-this.at);
  // Cap the lead even during a silent connection. Do not continue to a target
  // through unconfirmed terrain. Ease a stop or small correction over 100 ms.
  const p=sample(this.path,Math.min(dt/125,1.4)),blend=Math.max(0,1-dt/100);
  this.pos={x:p.x+this.offset.x*blend,y:p.y+this.offset.y*blend};
  this.elapsed=now-this.since;
  return this;
 }
}
// A shared spawn has a single authoritative foot point. Fan the two sprites
// within that diamond, easing the visual separation away when they walk apart.
// Cell selection, minimap, camera and path interpolation keep the exact foot.
function separate(actors){
 for(const a of actors)a.shift=0;
 for(let i=0;i<actors.length;i++)for(let j=i+1;j<actors.length;j++){
  const a=actors[i],b=actors[j],dx=b.pos.x-a.pos.x,dy=b.pos.y-a.pos.y;
  const amount=Math.max(0,24-Math.hypot(dx,2*dy)/2);
  if(!amount)continue;
  const sign=dx<0?-1:1;
  a.shift-=sign*amount;b.shift+=sign*amount;
 }
 for(const a of actors)a.shift=Math.max(-24,Math.min(24,a.shift));
}
// Baseline cosmetic projection, also used if a separate gear bank fails.
// Actor rows and receipts retain their actual IDs.
function appearance({type,head,weapon,armor}){
 // The published catalog requires exactly these visual mappings for every
 // wearable armor and weapon, including all crafted items. Keep actual IDs
 // on the actor for comparisons, selection and equipment changes.
 if(armor)armor=5905;
 if(weapon)weapon=5911+Number(type);
 const equipment={};
 if(weapon)equipment[1]={item:weapon};
 if(armor)equipment[3]={item:armor};
 return {player:{type,color:head},inventory:{equipment,pocket:{}},pets_snapshot_complete:true};
}
// Navigation may span several maps. Only the accepted target identifies
// this leg. An idle selection merely previews a directly connected exit.
function exitRoutes(exits,names){
 const markers=(exits||[]).map(({exit,to})=>({...point(exit),to,label:names.get(to),key:exit.join(':')}));
 return {markers:()=>markers,edge:(_,key)=>markers.find(m=>m.to===key||m.key===key)};
}
function legDestination(motion,markers,choice){
 if(!motion.destination)return choice;
 return markers.find(m=>m.x===motion.target[0]&&m.y===motion.target[1])?.key||'';
}
// v0.10 game receipts carry the asset version and localized result but no
// separate sound event. Match only known receipt forms. Never infer pickup
// from a disappearing drop or infer a hit from a nearby HP bar.
function receiptSounds(previous,state){
 const sounds=[],low=previous?.world.game?.version,high=state.world.game?.version;
 if(!(high>low)||previous.epoch!==state.epoch||previous.entry_generation!==state.entry_generation||
    previous.world.player.id!==state.world.player.id)return sounds;
 for(const op of state.receipts||[]){
  if(op.kind!=='game'||op.character_id!==state.world.player.id||!(op.version>low&&op.version<=high)||!op.request_id)continue;
  if(op.request_id.startsWith('tick-')&&/ -[1-9]\d*(?: |$)/.test(op.result))sounds.push('battle');
  if(/(?:^| )拾取 .+ ×[1-9]\d*$/.test(op.result))sounds.push('pickup');
 }
 return sounds;
}
// Short local cues. No media fetch or playback until a user gesture.
class SceneSounds {
 constructor(enabled,volume){
  this.enabled=enabled;enabled.checked=false;this.voices=new Set();
  document.addEventListener?.('visibilitychange',()=>{if(document.hidden)this.silence()});
  volume.oninput=volume.onchange=()=>{if(this.output)this.output.gain.value=Number(volume.value)};
  enabled.onchange=()=>{
   if(!enabled.checked)return this.clear();
   try{
    enabled.title='';this.context=new root.AudioContext();
    this.output=this.context.createGain();
    this.output.connect(this.context.destination);volume.oninput();
    const context=this.context;
    context.resume().catch(()=>{if(context===this.context)this.fail()});
   }catch{this.fail()}
  };
 }
 fail(){
  this.clear();this.enabled.checked=false;
  this.enabled.title='浏览器未允许播放音效，请重新开启。';
 }
 silence(){
  for(const tone of this.voices)tone.disconnect?.();
  this.voices.clear();
 }
 clear(){
  this.silence();
  const context=this.context;this.output=this.context=null;
  if(context)context.close().catch(()=>{});
 }
 play(kind){
  const c=this.context;
  if(c?.state!=='running'||document.hidden||!this.enabled.checked||!this.output.gain.value)return;
  if(this.voices.size>=6)return;
  const [from,to,seconds]={battle:[190,65,.085],pickup:[660,1320,.16],close:[460,320,.075],
   cast:[320,580,.16],flight:[710,370,.1],interrupt:[310,110,.13],guard:[720,530,.075],
   heal:[523,784,.17],level:[523,1046,.25],critical:[245,72,.15],effect:[410,620,.11]}[kind];
  try{
   const tone=c.createOscillator(),envelope=c.createGain(),t=c.currentTime;
   tone.type='triangle';tone.frequency.setValueAtTime(from,t);
   tone.frequency.exponentialRampToValueAtTime(to,t+seconds);
   envelope.gain.setValueAtTime(0,t);envelope.gain.linearRampToValueAtTime(.2,t+.006);
   envelope.gain.exponentialRampToValueAtTime(.0001,t+seconds);
   tone.connect(envelope);envelope.connect(this.output);
   this.voices.add(tone);
   tone.onended=()=>this.voices.delete(tone);
   tone.start(t);tone.stop(t+seconds);
  }catch{this.fail()}
 }
}
function heroPose(actor,game,now,enemies){
 const row=actor.row,target=game?(game.solo&&game.solo!=='hero'?null:game.target):row.target_id;
 const casting=game?.skills?.casting;
 const pose=(row.hp??row.stats?.hp)===0?5:row.moving?1:
  now<actor.recoilUntil?4:casting&&!game.skills.rows?.find(r=>r.key===casting)?.pet?3:game?.rest?8:
  target&&(!enemies||enemies.has(target))?(row.weapon?7:2):0;
 if(actor.pose!==pose){actor.pose=pose;actor.poseStart=now}
 actor.poseElapsed=now-actor.poseStart;
}
if(typeof module==='object'&&module.exports){module.exports={heroPose,Motion,sample,separate,appearance,exitRoutes,legDestination,receiptSounds,SceneSounds};return}
const loading=new Map();
function mapData(id){
 if(loading.has(id))return loading.get(id);
 const promise=new Promise((resolve,reject)=>{
  const script=document.createElement('script');
  script.src=(id==='057'?'':'maps/'+id+'/')+'world-data.js';
  script.onload=()=>{
   const data=root.MAP_WORLDS?.[id];
   if(data)delete root.MAP_WORLDS[id];
   if(root.MAP_WORLD===data)delete root.MAP_WORLD;
   script.remove();
   if(data?.map===id)resolve(data);else reject(Error('map'));
  };
  script.onerror=()=>{script.remove();reject(Error('map'))};
  document.head.append(script);
 }).finally(()=>loading.delete(id));
 loading.set(id,promise);
 return promise;
}
async function movement(id){
 const response=await fetch('/maps/'+id+'/movement.bin',{mode:'same-origin',redirect:'error',cache:'no-store'});
 if(!response.ok)throw Error('movement');
 const flags=new Uint8Array(await response.arrayBuffer());
 if(flags.length!==256*256||flags.some(flag=>flag!==0&&flag!==7))throw Error('movement');
 return flags;
}
async function image(url){
 const im=new Image();im.src=url;await im.decode();return im;
}
function label(ctx,text,x,y,color){
 ctx.textAlign='center';ctx.font='bold 16px system-ui';ctx.lineWidth=4;
 ctx.strokeStyle='#172138';ctx.strokeText(text,x,y);
 ctx.fillStyle=color;ctx.fillText(text,x,y);
}
// Selection is a local preview. Capture actor identities, never command by a
// stale slot or select whichever pet happens to have replaced the original.
function selectable(game){
 return [...game.companions.values()].filter(a=>a.row.mine&&a.row.hp>0).sort((a,b)=>a.row.slot-b.row.slot);
}
function sameTeam(game,box){
 const team=selectable(game);
 return box.team.length===team.length&&box.team.every(({actor,slot},i)=>actor===team[i]&&slot===actor.row.slot);
}
function candidates(view,start,end,click=false){
 const {game,camera,canvas}=view;
 return selectable(game).filter(a=>{
  const x=a.pos.x-camera.x,y=a.pos.y-camera.y;
  if(x<0||x>=canvas.width||y<0||y>=canvas.height)return false;
  if(click)return Math.abs(x-end.x)<=22&&y-end.y>=-6&&y-end.y<=44;
  // The foot ring is the selection anchor, independent of animated height.
  return x>=Math.min(start.x,end.x)&&x<=Math.max(start.x,end.x)&&
         y>=Math.min(start.y,end.y)&&y<=Math.max(start.y,end.y);
 });
}
function drawSelection(view){
 const {game,ctx,camera,press}=view,members=game.pets.members;
 const box=press?.box;
 if(!members?.size&&!box?.moved)return;
 const pending=box?.moved?candidates(view,press.start,box.end):[];
 ctx.save();
 if(box?.moved){
  const {x,y}=press.start,w=box.end.x-x,h=box.end.y-y;
  ctx.fillStyle='#54ebd52b';ctx.fillRect(x,y,w,h);
  ctx.strokeStyle='#d1ffe8';ctx.lineWidth=2;ctx.strokeRect(x,y,w,h);
 }
 for(const a of selectable(game)){
  const selecting=pending.includes(a);
  if(!selecting&&!members.has(a.row.id))continue;
  const x=a.pos.x-camera.x,y=a.pos.y-camera.y;
  ctx.strokeStyle=selecting?'#abfff0':'#ffe386';ctx.lineWidth=2;
  ctx.beginPath();ctx.ellipse(x,y,18,8,0,0,2*Math.PI);ctx.stroke();
 }
 ctx.restore();
}
function drawHints(view){
 const {state,game,ctx,camera,hover}=view,{world:w}=state;
 const selected=game.monsters.value;
 for(const tag of game.tags||[]){
  if(tag.m.id===selected&&tag.m.mine===undefined)
   tag.name+=' · '+distance(w.player.cell,tag.m.cell)+' 格';
 }
 for(const d of w.drops||[]){
  if(!d.rare&&!w.game.economy?.items?.[d.kind]?.rare)continue;
  const p=project(d.cell);
  label(ctx,'★ 稀有掉落',p.x-camera.x,p.y-camera.y-26,'#ffe274');
 }
 if(hover&&!hover.valid&&!view.assets.npcs?.hover&&!game.field?.hover){
  const p=project([hover.x,hover.y]);
  label(ctx,'此格受阻',p.x-camera.x,p.y-camera.y-19,'#ffa78c');
 }
}
class RemakeWorld {
 constructor(place,transport){
  this.transport=transport;this.canvas=el('world');this.ctx=this.canvas.getContext('2d');
  this.reducedMotion=root.matchMedia?.('(prefers-reduced-motion: reduce)');
  this.place=place;this.camera={x:0,y:0};this.actors=new Map();
  const bar=make('div','','travel'),dest=this.dest=make('select','','walk-destination');
  dest.setAttribute('aria-label','目的地');
  const start=this.start=make('button','自动寻路','walk-start'),stop=el('walk-stop'),center=el('center');
  const bgm=el('bgm-controls'),mini=el('minimap-panel'),toggle=el('minimap-toggle');
  this.sounds=new SceneSounds(el('sound-enabled'),el('sound-volume'));
  const effects=this.effects=make('input','','combat-effects'),label=make('label');
  effects.type='checkbox';effects.checked=!this.reducedMotion?.matches;
  label.hidden=true;label.append(effects,'战斗特效');
  bgm.append(label,el('bgm-status'));
  this.music=new root.MapBGMUI({storage:null,source:'remake'});this.minimap=new root.MinimapUI();
  this.menu=make('div','','player-menu');this.menu.hidden=true;
  this.peers=make('div','','nearby-players');
  const hud=el('position').parentElement;
  hud.append(el('live-disconnect'));
  bar.append(dest,start,stop,center,toggle,this.peers);
  const scene=make('div','','game-scene');
  scene.append(this.canvas,hud,bar,el('status'),bgm,mini,this.menu);
  place.append(scene);
  this.game=new root.RemakeGame(this);
  this.feedback=root.CombatFeedback=root.BattleHUD?.createFeedback?.(this);
  this.canvas.hidden=true;
  start.onclick=()=>this.move('navigate',{destination:dest.value});
  stop.onclick=()=>this.move('stop');stop.textContent='停止移动';
  center.onclick=()=>{this.follow=true};
  toggle.setAttribute('aria-keyshortcuts','N');toggle.title='小地图（N）';
  toggle.onclick=()=>{
   mini.hidden=!mini.hidden;toggle.setAttribute('aria-expanded',String(!mini.hidden));
   if(mini.hidden)this.sounds.play('close');
  };
  mini.querySelector('button').onclick=()=>toggle.click();
  this.bind();
 }
 closeMenu(){
  this.selected=null;this.menu.hidden=true;this.menu.replaceChildren();
 }
 openMenu(actor){
  if(!actor||this.actors.get(actor.row.id)!==actor)return;
  this.selected=actor;
  const title=make('strong',actor.row.name+' · Lv.'+actor.row.level);
  const close=make('button','关闭'),focus=make('button','查看位置');
  close.onclick=()=>{if(this.selected===actor){this.closeMenu();this.sounds.play('close')}};
  focus.onclick=()=>{
   if(this.selected!==actor)return;
   this.follow=false;this.center(actor.pos);this.closeMenu();
  };
  this.menu.replaceChildren(title,make('span'),focus,close);this.menu.hidden=false;
  this.menuPosition();
 }
 menuPosition(){
  if(this.selected){
   const row=this.selected.row;
   const active=this.game.enemies.get(row.target_id)?.row;
   const text='('+row.cell.join(', ')+') · '+(row.moving?'行走中':active?'攻击 '+active.name:'停留中')+
    (row.max_hp?' · HP '+row.hp+' / '+row.max_hp:'');
   if(this.menu.children[1].textContent!==text)this.menu.children[1].textContent=text;
  }
 }
 center(pos){
  this.camera.x=Math.round(pos.x-this.canvas.width/2);this.camera.y=Math.round(pos.y-this.canvas.height/2);
 }
 movementHint(){
  el('status').textContent=this.state.world.motion.moving?'点击地面改道 · 按 Esc 停止':'点击地面移动 · 拖动查看周边 · 右键查看角色';
 }
 error(message){
  if(this.canvas.hidden)return;
  this.errorUntil=performance.now()+3000;
  el('status').textContent=message;
 }
 move(action,fields,approaching=false){
  if(!approaching)this.game.field?.cancel();
  if(!this.state||!this.transport.connected||this.transport.busy)return;
  // Stop local assistance before sending. Even a rejected route must not
  // resume the previous order while the player is trying to move or stop.
  this.game.adventure.assist.disarm();
  if(this.game.pets.walk){this.game.pets.cancel();this.game.pets.paint()}
  this.closeMenu();this.follow=true;this.errorUntil=0;
  this.marker=['move','pet_move','hero_move','group_move','pet_group_move'].includes(action)?{...fields,time:performance.now()}:null;
  if(!this.canvas.hidden)el('status').textContent=action==='stop'?'正在停止…':action==='navigate'?'正在规划路线…':'目标格 ('+fields.x+', '+fields.y+')';
  return this.transport.move(action,fields);
 }
 bind(){
  const c=this.canvas,scene=root.WorldScene;
  let ignoreMenuUntil=0;
  const locked=()=>document.hidden||!this.transport.connected||this.transport.busy;
  const cancel=()=>{
   if(this.press?.box?.right)ignoreMenuUntil=performance.now()+450;
   this.press=null;
   this.pointer=this.hover=null;
  };
  const leave=()=>{cancel();this.game.field?.cancel()};
  root.addEventListener?.('blur',leave);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)leave()});
  root.addEventListener?.('keydown',e=>{
   if(!this.press?.box||e.key!=='Escape'||e.isComposing||e.keyCode===229)return;
   e.preventDefault();e.stopImmediatePropagation();cancel();
  },true);
  const menu=p=>{
   const hits=[...this.actors.values()].filter(a=>{
    const dy=a.pos.y-this.camera.y-p.y;
    return Math.abs(a.pos.x+(a.shift||0)-this.camera.x-p.x)<30&&dy>-12&&dy<80;
   });
   this.closeMenu();
   this.openMenu(hits.find(a=>a!==this.self)||hits[0]);
  };
  c.oncontextmenu=e=>{
   e.preventDefault();
   // Chrome can deliver contextmenu on either side of pointerup.
   if(locked()||this.press?.box?.right||performance.now()<ignoreMenuUntil)return;
   cancel();menu(scene.pointer(c,e));
  };
  c.onpointerdown=e=>{
   if(locked())return;
   this.closeMenu();
   const right=e.button===2&&e.buttons===2;
   if(!right&&(e.button!==0||e.buttons!==1)||!this.assets||this.press)return;
   this.press={pointerId:e.pointerId,start:scene.pointer(c,e),camera:{...this.camera},time:performance.now()};
   this.press.hit=this.game.hit(this.press.start);this.press.walk=this.game.pets.walk;
   if(right||e.shiftKey&&!this.press.walk&&this.game.pets.selectMembers){
    const team=selectable(this.game).map(actor=>({actor,slot:actor.row.slot}));
    const over=candidates(this,this.press.start,this.press.start,true);
    const append=right?e.shiftKey:e.metaKey||e.ctrlKey;
    this.press.box={right,team,over,append};
   }
   c.setPointerCapture(e.pointerId);
  };
  c.onpointermove=e=>{
   const p=scene.pointer(c,e);
   this.pointer=p;
   if(this.press?.pointerId===e.pointerId){
    const {box,start}=this.press;
    if(box){
     box.end=p;
     if(Math.hypot(start.x-p.x,start.y-p.y)>6)box.moved=true;
     this.hover=null;return;
    }
    if(scene.drag(this.camera,this.press,p))this.follow=false;
   }
   const cell=root.WorldNavigation.worldToGrid(p.x+this.camera.x,p.y+this.camera.y);
   if(this.assets)this.hover={...cell,valid:this.assets.nav.walkable(cell)};
  };
  c.onpointerleave=()=>{this.pointer=this.hover=null};
  c.onpointercancel=c.onlostpointercapture=e=>{if(this.press?.pointerId===e.pointerId)cancel()};
  c.onpointerup=e=>{
   const press=this.press;
   if(!press||press.pointerId!==e.pointerId)return;
   cancel();
   // Pointer capture still delivers the release to the canvas when a new
   // panel or dialog has covered it. Never act through that overlay.
   if(locked()||document.elementFromPoint&&document.elementFromPoint(e.clientX,e.clientY)!==c)return;
   const p=scene.pointer(c,e),{box,start}=press;
   if(box){
    if(e.button!==(box.right?2:0)||p.x<0||p.y<0||p.x>=c.width||p.y>=c.height)return;
    const moved=box.moved||Math.hypot(start.x-p.x,start.y-p.y)>6;
    if(!moved&&box.right)return menu(p);
    if(press.walk||this.game.pets.walk||!sameTeam(this.game,box))return;
    const picks=candidates(this,start,p,!moved),pets=this.game.pets;
    if(moved)return pets.selectMembers(picks.map(a=>a.row.id),!!box.append);
    if(performance.now()-press.time>650)return;
    // When several pets overlap, repeated Shift clicks add them in slot order.
    if(box.over.length||picks.length){
     const chosen=picks.find(a=>box.over.includes(a)&&!pets.members.has(a.row.id));
     if(chosen)pets.selectMembers([chosen.row.id],true);
     return;
    }
    const hit=this.game.hit(p);
    if(hit&&hit.id===press.hit?.id&&hit.action===press.hit.action)this.game.click(hit,true);
    return;
   }
   if(e.button!==0||press.moved||performance.now()-press.time>650)return;
   const goal=root.WorldNavigation.worldToGrid(p.x+this.camera.x,p.y+this.camera.y);
   if(Math.hypot(press.start.x-p.x,press.start.y-p.y)>6||p.x<0||p.y<0||p.x>=c.width||p.y>=c.height)return;
   if(press.walk||this.game.pets.walk)return this.game.pets.point(press.walk,goal);
   if(press.hit){
    const hit=this.game.hit(p);
    if(hit?.id===press.hit.id&&hit.action===press.hit.action)this.game.click(hit,e.shiftKey);
    return;
   }
   this.game.field.move(goal);
  };
  document.addEventListener('keydown',e=>{
   if(!this.state||locked()||e.defaultPrevented||e.repeat||e.isComposing||
      e.keyCode===229||e.ctrlKey||e.metaKey||e.altKey||e.target.closest?.('select,input,textarea,[contenteditable]'))return;
   if(e.key==='n'||e.key==='N')return el('minimap-toggle').click();
   if(e.key!=='Escape')return;
   this.press=null;
   if(this.game.pets.walk||this.game.pets.pending){this.game.pets.cancel();this.game.pets.paint()}
   else if(!this.menu.hidden)this.closeMenu();
   else if(!el('minimap-panel').hidden)el('minimap-toggle').click();
   else this.move('stop');
  });
 }
 clear(retainMusic=false){
  this.feedback?.reset();this.sounds.silence();
  cancelAnimationFrame(this.raf);this.token={};this.errorUntil=0;
  if(!retainMusic){this.effects.parentElement.hidden=true;this.motionImage=null;this.sounds.clear();this.sounds.enabled.checked=false}
  this.minimap.clear();if(!retainMusic){this.music.clear();this.music.watermark=null}
  this.assets=this.state=this.press=this.marker=this.hover=this.pointer=this.self=this.routes=null;this.follow=true;
  if(this.canvas.style)this.canvas.style.cursor='';
  this.game.clear(retainMusic);this.closeMenu();this.actors.clear();this.peers.replaceChildren();this.dest.replaceChildren();
  this.canvas.hidden=true;this.ctx.clearRect(0,0,this.canvas.width,this.canvas.height);
  for(const name of ['weapon','armor','player','map','entry','cell','layer','moving','destination','peers','pets','peerPets'])delete this.canvas.dataset[name];
  this.canvas.removeAttribute('aria-label');
  el('position').textContent=el('motion').textContent=el('status').textContent='';
 }
 async load(token){
  const data=await mapData(this.state.world.map);
  if(token!==this.token)return;
  root.MapObjectRenderer.validateWorld(data);
  const [ground,objects,flags,npcs]=await Promise.all([image(data.ground_atlas),image(data.objects_atlas),
   movement(data.map),root.WorldNPC?.load(root.NPC_ASSETS,data.map,image)]);
  // A gear change may supersede the first sprite while map assets load.
  if(token!==this.token)return;
  let selected;
  do{
   selected=this.self.ready;
   await selected;
   if(token!==this.token)return;
  }while(selected!==this.self.ready);
  if(!this.self.avatar.current)throw Error('avatar');
  const nav=new root.WorldNavigation.Navigation(data.width,data.height,flags);
  this.assets={data,ground,objects,nav,npcs};
  // Off the critical path. Keep one shared image, never a previous map's placements.
  if(root.MAP_MOTION&&!this.reducedMotion?.matches&&data.objects.some(o=>o.visible&&o.speed>0)){
   this.motionImage??=image('map-motion.png').catch(()=>null);
   this.motionImage.then(atlas=>{
    if(atlas&&token===this.token&&this.assets?.data===data)
     this.assets.motion=root.WorldScene.objectMotion(data,root.MAP_MOTION,atlas,performance.now());
   });
  }
  this.draw(performance.now());
  this.hud();
  this.canvas.hidden=false;
  this.movementHint();
 }
 syncParty(party,until){
  const live=this.state?.ready&&this.transport.connected&&this.generation===this.transport.generation;
  this.minimap.syncParty(live?party:null,until);
 }
 sync(state){
  const {world:w}=state,now=performance.now(),gen=this.transport.generation;
  const entering=!this.state||this.state.epoch!==state.epoch||this.state.entry_generation!==state.entry_generation||this.generation!==gen;
  if(entering){
   if(this.state?.epoch===state.epoch&&this.state.world.player.id===w.player.id&&this.generation===gen)
    this.game.adventure.remember();
   this.clear(true);this.generation=gen;this.effects.parentElement.hidden=false;
   el('status').textContent='正在载入地图…';
   const names=new Map(w.maps.map(m=>[m.map,m.label]));
   const group=w.maps.find(m=>m.map===w.map)?.walk;
   for(const {map,label,walk} of w.maps){
    if(map!==w.map&&walk===group)this.dest.add(new Option(map+' · '+label,map));
   }
   const isolated=!this.dest.options.length;
   if(isolated)this.dest.add(new Option('请到旅行站乘车',''));
   this.dest.disabled=this.start.disabled=isolated;
   this.routes=exitRoutes(w.exits,names);
   const view={...state,source:'remake',connected:true,map:w.map,routes:this.routes};
   this.music.sync(view,gen);
  }
  this.minimap.sync({source:'remake',ready:state.ready,epoch:state.epoch,entry_generation:state.entry_generation,
   world:w,map:w.map,routes:this.routes},gen);
  if(!this.feedback)for(const cue of receiptSounds(this.state,state))this.sounds.play(cue);
  const previous=this.state?.world.motion;
  this.state=state;
  const rows=[{...w.player,...w.motion,weapon:w.game?.weapon,armor:w.game?.armor},...Object.values(w.entities||{})];
  const visible=new Set(rows.map(row=>row.id));
  for(const [id,a] of this.actors)if(!visible.has(id)){
   if(a===this.selected)this.closeMenu();
   this.actors.delete(id);a.button?.remove();
  }
  for(const row of rows){
   let actor=this.actors.get(row.id);
   if(actor){
    const changed=actor.row.weapon!==row.weapon||actor.row.armor!==row.armor||actor.row.type!==row.type||actor.row.head!==row.head;
    actor.update(row,now);
    if(changed)actor.ready=actor.avatar.selectActor(row,appearance(row),row.id!==w.player.id,()=>this.actors.get(row.id)===actor);
    continue;
   }
   actor=new Motion(row,now);
   this.actors.set(row.id,actor);
   actor.avatar=new root.AvatarRenderer(root.LRMM_AVATARS);
   actor.ready=actor.avatar.selectActor(row,appearance(row),row.id!==w.player.id,
    ()=>this.actors.get(row.id)===actor);
   if(row.id===w.player.id)this.self=actor;
   else{
    const button=actor.button=make('button',row.name);
    button.dataset.peer=row.id;button.onclick=()=>this.openMenu(actor);this.peers.append(button);
   }
  }
  this.game.sync(w,now);
  if(this.press?.box&&!sameTeam(this.game,this.press.box))this.press=null;
  for(const a of this.actors.values())if(a.button){
   const target=this.game.enemies.get(a.row.target_id)?.row;
   const text=a.row.name+(target?' · 攻击 '+target.name:'');
   a.button.dataset.weapon=a.row.weapon||0;a.button.dataset.armor=a.row.armor||0;
   if(a.button.textContent!==text)a.button.textContent=text;
   if(a.button.dataset.target!==a.row.target_id)a.button.dataset.target=a.row.target_id||'';
  }
  this.menuPosition();
  if(entering){
   const token=this.token;
   this.load(token).catch(()=>{
    if(token!==this.token)return;
    // A failed first draw must not make a later movement update look playable.
    cancelAnimationFrame(this.raf);
    this.assets=null;this.canvas.hidden=true;
    el('status').textContent='地图或角色资源加载失败，请刷新重试。';
   });
  }else if(this.assets){
   this.hud();
   if(now>=this.errorUntil&&(previous.input_seq!==w.motion.input_seq||previous.moving!==w.motion.moving))
    this.movementHint();
  }
 }
 hud(){
  const {world:w,entry_generation}=this.state,p=w.player,m=w.motion;
  const place=(w.maps.find(z=>z.map===p.map)?.label||this.assets.data.label)+' '+p.map+'　('+p.cell.join(', ')+')';
  const text=p.name+'　等级 '+p.level+'　·　'+place;
  root.WorldScene.hudText('position',text);
  root.WorldScene.hudText('motion',m.moving?(m.destination?'前往 '+m.destination+' · ':'')+'目标 ('+m.target.join(', ')+')':'已停下');
  const fields={weapon:w.game?.weapon||0,armor:w.game?.armor||0,player:p.id,map:p.map,entry:entry_generation,cell:p.cell.join(','),layer:p.entry_layer,
   moving:m.moving,destination:m.destination||'',peers:this.actors.size-1,pets:w.pets?.length||0,peerPets:this.game.companions.size-(w.pets?.length||0)};
  for(const [key,value] of Object.entries(fields))if(this.canvas.dataset[key]!==String(value))this.canvas.dataset[key]=value;
  if(this.canvas.getAttribute('aria-label')!==text)this.canvas.setAttribute('aria-label',text);
 }
 draw(now){
  const {canvas,ctx,camera,self,assets,state}=this,scene=root.WorldScene;
  const actors=[...this.actors.values()];
  for(const actor of actors)actor.frame(now);
  separate(actors);
  if(this.follow)this.center(self.pos);
  const frame=scene.begin({ctx,...assets,camera,player:self,now,
   motion:this.reducedMotion?.matches?null:assets.motion});
  for(const m of this.routes.markers()){
   scene.diamond(ctx,camera,m,'#ffe38c55','#ffe38c');
   const pos=root.WorldNavigation.gridToWorld(m.x,m.y);
   label(ctx,'前往 '+m.label,pos.x-camera.x,pos.y-camera.y-19,'#ffe68c');
  }
  if(this.hover&&!assets.npcs?.hover&&!this.game.field?.hover)scene.diamond(ctx,camera,this.hover,this.hover.valid?'#e2ffea22':'#ff472e66',this.hover.valid?'#fff9':'#ffa082');
  if(this.marker&&now-this.marker.time<600)scene.diamond(ctx,camera,this.marker,'#8affea88','#bcffff');
  if(self.row.moving)for(const cell of self.path.slice(1))scene.diamond(ctx,camera,point(cell),'#62ffe233','#82ffe6aa');
  this.game.queue(frame,now,label);
  for(const actor of this.actors.values()){
   const view=actor.shift?{x:camera.x-actor.shift,y:camera.y}:camera;
   frame.queue.push({y:actor.pos.y,draw:()=>{
    ctx.fillStyle='#17102655';ctx.beginPath();
    ctx.ellipse(actor.pos.x-view.x,actor.pos.y-camera.y,16,6,0,0,2*Math.PI);ctx.fill();
    heroPose(actor,actor===self?state.world.game:null,now,this.game.enemies);
    this.game.drawHero(actor,view);
   }});
  }
  // At an identical foot depth the NPC must remain visible at its hit point.
  assets.npcs?.queue(this,frame,now);
  frame.finish();
  drawSelection(this);
  drawHints(this);
  const occupied=this.game.drawTags(actors,label)||[];
  const labels=[];
  for(const a of this.actors.values()){
   const x=a.pos.x+a.shift-camera.x;let y=a.pos.y-camera.y+27;
   while(labels.some(p=>Math.abs(p.x-x)<120&&Math.abs(p.y-y)<21))y+=22;
   labels.push({x,y});label(ctx,a.row.name,x,y,a===self?'#fff7bd':'#99f6ff');
   if(+canvas.dataset.feedbackActive)occupied.push({x,y:y-20,bottom:y+5,r:ctx.measureText(a.row.name).width/2+3});
  }
  this.feedback?.draw(now,occupied);
  assets.npcs?.overlay(this);
  this.minimap.paint({...assets,now,liveMode:true,ready:true,generation:this.generation,epoch:state.epoch,
   world:state.world,entry_generation:state.entry_generation,pets:this.game.companions,
   player:{pos:self.pos,cell:point(self.row.cell)},destination:legDestination(self.row,this.routes.markers(),this.dest.value)});
  this.raf=requestAnimationFrame(t=>this.draw(t));
 }
}
root.RemakeWorld=RemakeWorld;
})(globalThis);
