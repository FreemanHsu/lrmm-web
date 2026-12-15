/* Scene-only public identities. No requests and no writes to inventory or party state. */
(function(root){
'use strict';
const positive=n=>Number.isSafeInteger(n)&&n>0;
const playerKind=k=>Number.isInteger(k)&&k>=0&&k<=3;
const remoteKey=k=>typeof k==='string'&&/^[0-3]:[0-9]+$/.test(k);
const teammate=(world,e)=>Array.isArray(world.party?.members)&&!!e.name&&
 world.party.members.some(m=>m?.entity_id===e.id&&m.name===e.name);
function ownerOf(world,e){
 const owner=world.entities['3:'+e.id];
 return owner?.kind===3&&owner.id===e.id&&positive(e.owner_entry_generation)&&
  owner.entry_generation===e.owner_entry_generation?owner:null;
}
function target(view,key){
 const world=view.liveWorld,me=world.player;
 const [kind,id]=key.split(':').map(Number);
 if(playerKind(kind)&&id===me.entity_id){
  if(kind===3)return {key,role:'本人',name:me.name,generation:0};
  const pet=world.pets?.['0:'+kind];
  if(positive(pet?.generation)&&root.gameplay.petActor(kind+1)?.generation===pet.generation)
   return {key,role:'我的宠物',name:pet.name||root.gameplay.name(pet.resource),slot:kind,resource:pet.resource,generation:pet.generation};
  return null;
 }
 const e=world.entities[key];
 if(!positive(e?.entry_generation)||e.kind!==kind||e.id!==id)return null;
 const base={key,generation:e.entry_generation,resource:e.resource};
 if(kind===3)return {...base,role:teammate(world,e)?'队友':'其他玩家',name:e.name,partyRevision:world.party?.revision};
 if(kind===5)return {...base,role:'NPC',name:root.NPC_ASSETS?.['npc:'+e.resource]?.name||'未命名'};
 if(playerKind(kind)){
  const owner=ownerOf(world,e);
  return {...base,role:'宠物',slot:kind,name:e.name||root.gameplay.name(e.resource),
   owner:owner?.name,ownerGeneration:owner?.entry_generation};
 }
 return null;
}
function title(t){
 const slot=t.slot===undefined?'':' '+(t.slot+1);
 return t.role+slot+' · '+(t.name||'未命名')+(t.owner?'（'+t.owner+'）':'');
}
function hits(view,p){
 const {camera,liveWorld:w}=view,rows=[];
 const add=key=>{
  const pos=root.gameplay.pos(key);
  if(!pos)return;
  const dx=p.x+camera.x-pos.x,dy=p.y+camera.y-pos.y;
  if(Math.abs(dx)>32||dy< -87||dy>14)return;
  const row=target(view,key);
  if(row)rows.push(row);
 };
 add('3:'+w.player.entity_id);
 for(let i=0;i<3;i++)if(w.pets?.['0:'+i])add(i+':'+w.player.entity_id);
 for(const e of Object.values(w.entities)){
  if(e.kind===5||playerKind(e.kind)&&e.id!==w.player.entity_id)add(e.key);
 }
 return rows;
}
const unmodified=e=>!e.shiftKey&&!e.metaKey&&!e.altKey&&!e.ctrlKey;
const stamp=({live,liveWorld:w})=>JSON.stringify([live.epoch,live.generation,live.entryGeneration,w.map,w.player.entity_id]);
class RemotePresence {
 constructor(view,canvas){
  this.view=view;
  this.doc=canvas.ownerDocument;
  this.heroes=new Map();this.highWater=0;
  this.casts=new Map();
  this.labels=[];
  this.menu=this.doc.createElement('section');
  this.menu.id='scene-menu';this.menu.hidden=true;
  this.menu.setAttribute('role','group');this.menu.setAttribute('aria-label','场景目标');
  this.doc.body.append(this.menu);
  const close=()=>this.close();
  for(const k of ['blur','resize','pagehide'])root.addEventListener(k,close);
  for(const k of ['visibilitychange','world-map-open'])this.doc.addEventListener(k,close);
  this.doc.addEventListener('visibilitychange',()=>{if(this.doc.hidden)this.casts.clear()});
  this.doc.addEventListener('pointerdown',e=>{if(!this.menu.contains(e.target))close()},true);
  this.doc.addEventListener('focusin',e=>{if(this.opened&&!this.menu.contains(e.target))close()},true);
  this.menu.addEventListener('keydown',e=>{
   e.stopPropagation();
   if(e.key==='Escape'){e.preventDefault();close();canvas.focus({preventScroll:true})}
  });
  this.menu.addEventListener('contextmenu',e=>e.preventDefault());
  canvas.addEventListener('pointercancel',close);
  canvas.addEventListener('lostpointercapture',()=>{this.press=null});
 }
 close(){
  this.press=null;this.opened=null;
  if(!this.menu.hidden){this.menu.hidden=true;this.menu.replaceChildren()}
 }
 reset(){
  this.close();this.heroes.clear();this.casts.clear();this.labels.length=0;this.highWater=0;
 }
 // Only called for a new identity-bound live observation, never for a snapshot.
 // A 9A or the center of a 95 identifies a cast, never a hit or healing amount.
 showSkill(event,name){
  const {live,liveWorld:w}=this.view;
  if(!live.ready||!w||this.doc.hidden||event.epoch!==live.epoch||
     event.entry_generation!==live.entryGeneration||!remoteKey(event.source))return;
  const e=w.entities[event.source],t=w.entities[event.target];
  if(!e||e.id===w.player.entity_id||e.entry_generation!==event.source_entry_generation||
     !t||t.entry_generation!==event.target_entry_generation||e.kind<3&&!ownerOf(w,e)||
     t.kind<3&&!ownerOf(w,t))return;
  // raw_result is a shape guard, not a classification of success or failure.
  const heal=e===t&&e.kind===3&&e.status!==1&&event.skill===6&&event.level===5&&event.raw_result===1;
  const self=e===t&&e.kind===3&&e.type===0&&e.status===0&&event.raw_result===1;
  const shield=self&&event.skill===7&&event.level===1;
  const evasion=e===t&&e.kind===3&&playerKind(e.type)&&e.status===0&&event.raw_result===1&&event.skill===1&&[1,2,3].includes(event.level);
  const counter=e===t&&e.kind===3&&playerKind(e.type)&&e.status===0&&event.raw_result===1&&
   event.skill===3&&Number.isInteger(event.level)&&event.level>=1&&event.level<=5?
   root.counterPresentation?.durationMs?.(event.level,e.type):null;
  const cast={name,start:performance.now(),world:w,generation:e.entry_generation,
   stream:live.generation,epoch:live.epoch,heal,shield,evasion,counter,counterLevel:event.level,casterType:e.type,poseStopped:false,
   target:event.target,targetGeneration:t.entry_generation,entry:live.entryGeneration};
  if(event.type==='skill_area_broadcast'){
   if(e.kind!==3||!playerKind(e.type)||e.status!==0)return;
   const helpers=root.LowFireballPresentation?.helpers;
   const from=this.view.remoteActors.get(e.key)?.player.cell,to=this.view.remoteActors.get(t.key)?.player.cell;
   cast.area=true;
   if(helpers?.cell(from)&&helpers.cell(to))cast.areaDirection=helpers.direction(from,to);
  }
  if(e.kind===3&&t.kind===4&&e.status!==1&&event.skill===8&&event.raw_result===1&&[1,3].includes(event.level)){
   const binding=this.fireBinding(e,t);
   if(binding)cast.fire=root.lowFireballPresentation?.spectator?.(event.level,
    {world:w,epoch:live.epoch,generation:live.generation},binding);
  }
  if(e.kind<3&&t.kind===4&&[15,21].includes(event.skill)&&[1,14].includes(event.raw_result)){
   const binding=this.petBinding(e,t);
   if(binding)cast.pet=root.SkillArt?.remotePet?.()?.spectator?.(event,
    {world:w,epoch:live.epoch,generation:live.generation},binding);
  }
  if(e.kind<3&&t.kind<=3&&event.skill===18){
   cast.petOwnerType=ownerOf(w,e).type;
   const binding=this.petBinding(e,t);
   if(binding)cast.pet=root.petPositivePresentation?.spectator?.(event,
    {world:w,epoch:live.epoch,generation:live.generation,entry_generation:live.entryGeneration},binding);
  }
  this.casts.set(e.key,cast);
 }
 fireBinding(e,t){
  const {remoteActors,data,sim}=this.view;
  const caster=remoteActors.get(e.key)?.player,actor=remoteActors.get(t.key)?.player;
  if(!caster||!actor||!data||!sim||t.status===1||t.hp===0)return null;
  return {key:t.key,resource:t.resource,entry_generation:t.entry_generation,actor,caster,casterType:e.type,
   mapWidth:data.width,mapHeight:data.height,logicTick:Math.floor(sim.time/25),
   ownerCell:caster.cell,targetCell:actor.cell,dead:false,targetAction4Steps:0};
 }
 petBinding(e,t){
  const {remoteActors,data,sim,liveWorld:w}=this.view;
  const casterActor=remoteActors.get(e.key)?.player,targetActor=remoteActors.get(t.key)?.player;
  if(!casterActor||!targetActor||!data||!sim||!ownerOf(w,e)||e.status===1||t.status===1||
     t.hp===0||e.kind>2)return null;
  const hero=ownerOf(w,e),shield=e.resource===278&&e.level===35&&playerKind(hero.type)&&hero.status!==1;
  const owner=shield&&t===hero&&hero.type===0;
  const self=shield&&t===e;
  const other=shield&&t.kind<3&&t.kind!==e.kind&&ownerOf(w,t)===hero;
  if(!owner&&!other&&!self&&(t.kind!==4||![327,341].includes(e.resource)))return null;
  return {caster:{slot:e.kind,generation:e.entry_generation,resource:e.resource,level:e.level},
   target:self?{kind:t.kind,id:t.id,entry_generation:hero.entry_generation,generation:t.entry_generation}:
    other?{kind:t.kind,id:t.id,entry_generation:hero.entry_generation,generation:t.entry_generation,
     resource:t.resource,level:t.level}:owner?{kind:3,id:t.id,type:t.type,entry_generation:t.entry_generation}:
    {key:t.key,resource:t.resource,entry_generation:t.entry_generation},casterActor,targetActor,
   targetDirection:targetActor.direction,
   mapWidth:data.width,mapHeight:data.height,logicTick:Math.floor(sim.time/25),
   casterAction:root.gameplay.action(e.key,casterActor.action),
   targetAction:root.gameplay.action(t.key,targetActor.action),casterDead:false,targetDead:false};
 }
 stepCasts(){
  if(!this.casts.size)return;
  for(const [key,cast] of this.casts){
   if(!cast.fire&&!cast.pet)continue;
   const e=this.view.liveWorld?.entities[key];
   if(!e){this.casts.delete(key);continue}
   const frame=this.castFrame(e,root.gameplay.action(key,this.view.remoteActors.get(key)?.player.action));
   if(frame?.petBinding){
    cast.pet.step25ms([frame.petBinding]);
    if(!cast.pet.instances.length)delete cast.pet;
   }
   if(frame?.binding){
    cast.fire.step25ms(frame.binding);
    if(!cast.fire.current)delete cast.fire;
   }
  }
 }
 drawTarget(ctx,t){
  if(!this.casts.size)return;
  for(const [key,cast] of this.casts){
   if((!cast.fire&&!cast.pet)||cast.target!==t.key)continue;
   const e=this.view.liveWorld?.entities[key];
   if(!e||this.view.liveWorld.entities[t.key]!==t)continue;
   const frame=this.castFrame(e,root.gameplay.action(key,this.view.remoteActors.get(key)?.player.action));
   if(frame?.petBinding)cast.pet.drawTargetAfterBody(ctx,frame.petBinding,this.view.camera);
   if(frame?.binding)cast.fire.drawTargetAfterBody(ctx,frame.binding,this.view.camera);
  }
 }
 castFrame(e,action){
  const cast=this.casts.get(e.key);if(!cast)return null;
  const age=performance.now()-cast.start,{liveWorld:w,live}=this.view;
  const duration=cast.counter||(cast.heal?2075:cast.shield?1475:cast.evasion?1025:(cast.fire||cast.pet)?5000:1300);
  if(!live.ready||!w||!Number.isFinite(age)||age<0||age>=duration||cast.world!==w||
     cast.entry!==live.entryGeneration||cast.epoch!==live.epoch||cast.stream!==live.generation||
     this.doc.hidden||e.status===1||(cast.area||cast.heal||cast.evasion||cast.counter)&&e.type!==cast.casterType||cast.shield&&e.type!==0||
     (cast.area||cast.shield||cast.evasion||cast.counter)&&e.status!==0||cast.generation!==e.entry_generation||
     w.entities[cast.target]?.entry_generation!==cast.targetGeneration||e.kind!==3&&!ownerOf(w,e)||
     w.entities[cast.target].kind<3&&!ownerOf(w,w.entities[cast.target])){
   this.casts.delete(e.key);return null;
  }
  if(action!==0)cast.poseStopped=true;
  let binding;
  if(cast.fire){
   binding=this.fireBinding(e,w.entities[cast.target]);
   if(!binding||!cast.fire.retainActors(binding)){this.casts.delete(e.key);return null}
   if(cast.poseStopped)cast.fire.cancelPose();
  }
  let petBinding;
  if(cast.pet){
   if('petOwnerType' in cast&&ownerOf(w,e)?.type!==cast.petOwnerType){this.casts.delete(e.key);return null}
   petBinding=this.petBinding(e,w.entities[cast.target]);
   if(!petBinding||!cast.pet.retainActors([petBinding])){this.casts.delete(e.key);return null}
  }
  return {cast,age,tick:Math.floor(age/25),binding,petBinding};
 }
 // Run before the ordinary reducers, so a stale equipment delta cannot
 // mutate a new player that happens to occupy the same network slot.
 accept(event){
  if(event.type==='phase'){this.reset();return true}
  const w=this.view.liveWorld;
  if(!w)return true;
  const entry=event.type==='entity',key=entry?event.entity.key:event.key;
  if(!remoteKey(key))return true;
  const prev=w.entities[key];
  if(event.type==='entity_state'&&key.split(':')[1]!==String(w.player.entity_id))
   return !!prev&&positive(event.entry_generation)&&event.entry_generation===prev.entry_generation;
  if(entry){
   const e=event.entity,g=e.entry_generation;
   if(!positive(g)||key!==e.kind+':'+e.id||e.id===w.player.entity_id)return false;
   if(prev?.entry_generation===g){
    if(prev.resource!==e.resource||prev.name!==e.name)return false;
    // A new projection retires the original trade target. Keep unrelated
    // social choices usable without silently changing who can trade.
    const trade=this.opened?.trade;
    if(trade?.key===key&&prev!==e&&!trade.button.disabled){
     trade.button.disabled=true;
     trade.button.textContent='交换（请重新选择）';
    }
    return true;
   }
   // The gateway issues strictly increasing generations within one map.
   if(g<=Math.max(w.entity_generation||0,this.highWater)||prev&&g<=prev.entry_generation)return false;
   this.highWater=g;
  }else if(event.type==='equipment_delta'&&event.scope==='remote'){
   if(!prev||prev.kind!==3||!positive(event.entry_generation)||prev.entry_generation!==event.entry_generation||
      prev.id!==event.actor||![1,3,11,12,13,14].includes(event.slot)||
      event.item!==null&&(event.item?.slot!==event.slot||!positive(event.item.item)||event.item.item>65535))return false;
   if(this.opened?.rows.some(t=>t.key===key))this.close();
   return true;
  }else if(event.type==='entity_removed'){
   if(!prev||!positive(event.entry_generation)||prev.entry_generation!==event.entry_generation)return false;
   this.highWater=Math.max(this.highWater,prev.entry_generation);
  }else return true;
  this.heroes.delete(key);
  this.casts.delete(key);
  const game=root.gameplay;
  game.clearCombatVisuals(key);
  if(this.opened?.rows.some(t=>t.key===key))this.close();
  return true;
 }
 hero(e){
  let h=this.heroes.get(e.key);
  if(!h||h.generation!==e.entry_generation){
   h={generation:e.entry_generation,avatar:new root.AvatarRenderer(root.LRMM_AVATARS),effects:new root.EffectRenderer(root.LRMM_EFFECTS)};
   this.heroes.set(e.key,h);
   h.effects.active(true);
  }
  if(h.effect!==e.appearance){h.effect=e.appearance;h.effects.select(h.effect)}
  const slots=e.equipment_observed;
  if(!h.bound||h.type!==e.type||h.color!==e.color||h.weapon!==slots?.[1]?.item||h.armor!==slots?.[3]?.item){
   Object.assign(h,{bound:true,type:e.type,color:e.color,weapon:slots?.[1]?.item,armor:slots?.[3]?.item});
   const {key}=e;
   h.avatar.selectVisible(e,()=>this.view.live.ready&&this.heroes.get(key)===h);
  }
  return h;
 }
 drawEntity(ctx,e){
  if(!playerKind(e.kind))return false;
  const {camera,liveWorld:w,remoteActors,live}=this.view,a=remoteActors.get(e.key)?.player;
  if(!live.ready||!a||e.id===w.player.entity_id)return true;
  const x=Math.round(a.pos.x-camera.x),y=Math.round(a.pos.y-camera.y);
  if(x< -180||x>ctx.canvas.width+180||y< -180||y>ctx.canvas.height+180)return true;
  const game=root.gameplay,hero=e.kind===3,action=e.status===1?5:game.action(e.key,a.action);
  const frame=this.castFrame(e,action);
  const color=hero?(teammate(w,e)?'#8affb2':'#8ceaff'):'#ffe3a1';
  let name=e.name||(hero?'其他玩家':game.name(e.resource));
  ctx.save();
  let drawn=false;
  if(hero){
   const {avatar,effects}=this.hero(e);
   if(avatar.current){
    const timeline=frame?.cast.counter?root.counterPresentation:frame?.cast.heal?root.selfHealPresentation:
     frame?.cast.shield?root.ownerShieldPresentation:frame?.cast.evasion?root.selfEvasionPresentation:null;
    const pose=frame&&!frame.cast.poseStopped?
     frame.cast.area?root.LowFireballPresentation?.helpers?.castPose(e.type,frame.cast.areaDirection,frame.tick,avatar.current):
     timeline?.poseAt?.(frame.tick,e.type,avatar.current)??frame.cast.fire?.casterPose(avatar.current):null;
    const shown=pose?.action??action;
    effects.draw(ctx,a.pos,camera,shown);
    avatar.draw(ctx,a,camera,shown,pose);
    drawn=true;
   }
   if(frame?.cast.heal)root.selfHealPresentation?.drawAt?.(frame.tick,ctx,a.pos,camera);
   if(frame?.cast.shield)root.ownerShieldPresentation?.drawAt?.(frame.tick,ctx,a.pos,camera);
   if(frame?.cast.evasion)root.selfEvasionPresentation?.drawAt?.(frame.tick,ctx,a.pos,camera);
   if(frame?.cast.counter)root.counterPresentation?.drawAt?.(frame.tick,ctx,a.pos,camera,frame.cast.counterLevel);
   if(frame?.binding)frame.cast.fire.drawCasterAfterBody(ctx,frame.binding,camera);
   this.drawTarget(ctx,e);
  }else{
   if([327,341].includes(e.resource)&&ownerOf(w,e))root.SkillArt?.remotePet?.();
   const pose=frame?.petBinding?frame.cast.pet.casterPose(frame.petBinding):null;
   drawn=game.sprite(e.resource,a,e.status,e.key,e.kind,pose);
   if(drawn)this.drawTarget(ctx,e);
   const owner=ownerOf(w,e);
   if(owner?.name)name+=' · '+owner.name;
  }
  if(!drawn){
   // Preserve facing and observed action without borrowing the local avatar.
   const arrows=['↓','↘','→','↗','↑','↖','←','↙'];
   ctx.fillStyle='#21313c';ctx.beginPath();ctx.arc(x,y-15,14,0,Math.PI*2);ctx.fill();
   ctx.fillStyle=color;ctx.textAlign='center';ctx.font='bold 17px system-ui';
   ctx.fillText(arrows[a.direction]||'?',x,y-9);
   name+=' · '+({1:'移动',2:'攻击',5:'倒下'}[action]||'外观待同步');
  }
  ctx.restore();
  this.labels.push({x,y:y-(hero?77:55),name,color});
  if(frame&&frame.age<1300)this.labels.push({x,y:y-(hero?94:72)-Math.round(10*frame.age/1300),
   name:frame.cast.name,color:'#fff1a5'});
  return true;
 }
 foreground(ctx){
  if(this.opened&&!this.valid(this.opened))this.close();
  if(!this.labels.length)return;
  // Keep names above the object layers. Reserve the owner's name drawn by Experience.
  const {sim,camera}=this.view;
  ctx.save();ctx.textAlign='center';ctx.lineJoin='round';ctx.font='bold 12px system-ui';
  const width=name=>Math.min(152,ctx.measureText(name).width)/2+3;
  const used=[{x:sim.player.pos.x-camera.x,y:sim.player.pos.y-camera.y-77,half:width(this.view.liveWorld.player.name)}];
  ctx.strokeStyle='#14212a';ctx.lineWidth=3;
  for(const label of this.labels){
   const {x,name,color}=label;
   const half=width(name);
   let y=label.y;
   while(y>=0&&used.some(p=>Math.abs(p.x-x)<half+p.half&&Math.abs(p.y-y)<15))y-=15;
   if(y<0)continue;
   used.push({x,y,half});
   ctx.fillStyle=color;ctx.strokeText(name,x,y,152);ctx.fillText(name,x,y,152);
  }
  ctx.restore();this.labels.length=0;
 }
 ready(){
  const {live,liveWorld:w,data}=this.view;
  return live.ready&&w&&w.map===data.map&&!this.doc.hidden&&!this.doc.querySelector('dialog[open]');
 }
 valid(b){
  return this.ready()&&b.world===this.view.liveWorld&&b.session===stamp(this.view)&&
   b.rows.every(t=>JSON.stringify(target(this.view,t.key))===JSON.stringify(t));
 }
 begin(input){
  this.close();
  if(input.buttons!==2||!unmodified(input)||!this.ready())return false;
  const rows=hits(this.view,input);
  if(!rows.length)return false;
  this.press={input,rows,session:stamp(this.view),world:this.view.liveWorld};
  return true;
 }
 move(input){
  const p=this.press?.input;
  if(p&&(input.pointerId!==p.pointerId||input.buttons!==2||!unmodified(input)||Math.hypot(input.x-p.x,input.y-p.y)>=6))this.press=null;
 }
 finish(input,event){
  const b=this.press;
  this.press=null;
  if(!b||input.button!==2||input.buttons!==0||input.pointerId!==b.input.pointerId||!unmodified(input)||
     Math.hypot(input.x-b.input.x,input.y-b.input.y)>=6||!this.valid(b))return;
  // A moving or overlapping replacement must not inherit a press.
  if(JSON.stringify(hits(this.view,input))!==JSON.stringify(b.rows))return;
  this.opened=b;
  b.x=event.clientX;b.y=event.clientY;
  this.show(b,b.rows.length===1?b.rows[0]:null);
 }
 show(b,t){
  const menu=this.menu,doc=this.doc;
  b.trade=null;
  menu.replaceChildren();
  const add=(tag,text)=>{
   const el=doc.createElement(tag);el.textContent=text;menu.append(el);return el;
  };
  const button=(text,fn,stay=false)=>{
   const el=add('button',text);el.type='button';el.disabled=!fn;
   if(fn)el.onclick=()=>{
    if(el.disabled||this.opened!==b||!menu.contains(el))return;
    if(!this.valid(b)){this.close();return}
    if(!stay)this.close();
    fn();
   };
   return el;
  };
  const open=id=>{
   if(!doc.getElementById(id)?.hasAttribute('data-front'))doc.querySelector('[data-panel-target="'+id+'"]')?.click();
  };
  if(!t){
   add('strong','选择目标');
   for(const row of b.rows)button(title(row),()=>this.show(b,row),true);
  }else{
   add('strong',title(t));
   const e=b.world.entities[t.key];
   if(t.role==='本人')button('查看角色',()=>open('role-panel'));
   else if(t.role==='我的宠物'){
    button('查看宠物',()=>{
     root.gameplay.selectedPet='0:'+t.slot;root.gameplay.petDetail();open('pets-panel');
    });
   }else if(t.role==='NPC'){
    const list=doc.getElementById('npc-list');
    button('选择 NPC',!list.disabled&&(()=>{
     if(list.disabled||root.npcUI.world!==b.world)return;
     list.value=t.key;
     if(list.value!==t.key)return;
     list.dispatchEvent(new Event('change'));open('npc-panel');
    }));
   }else if(t.role==='宠物'){
    add('small',t.owner?'主人 · '+t.owner:'主人暂不可见');
   }else{
    const slots=e.equipment_observed;
    if(slots){
     const equipment=[1,3,11,12,13,14].map(i=>slots[i]).filter(s=>s?.item>0).map(s=>root.gameplay.itemName(s));
     if(equipment.length)add('small','可见装备 · '+equipment.join('、'));
    }
    // valid(b) has just checked the session, appearance and role. A walk
    // can replace the object without changing any of those. The receiving
    // UI still checks current visibility and permissions before submission.
    const peer=()=>b.world.entities[t.key];
    b.trade={key:t.key,button:button('交换',root.socialUI?.canInvite('trade',e)&&(()=>root.socialUI.invite('trade',e)))};
    button('添加好友',root.chatUI?.contacts?.canInvite(e)&&(()=>{root.socialUI?.show('chat');root.chatUI.contacts.invite(peer())}));
    button('屏蔽私聊',root.chatUI?.contacts?.canBlock(e)&&(()=>{root.socialUI?.show('chat');root.chatUI.contacts.block(peer())}));
    button('私聊',t.name&&root.chatUI?.draftTo&&(()=>{root.socialUI?.show('chat');root.chatUI.draftTo(t.name)}));
    const full=root.socialUI?.partyFull?.();
    button(t.role==='队友'?'已组队':full?'队伍已满':'邀请组队',
     t.role!=='队友'&&!full&&root.socialUI?.canInvite('party',e)&&(()=>root.socialUI.invite('party',peer())));
    button('邀请加入公会',root.socialUI?.canGuildInvite?.(e)&&(()=>root.socialUI.guildInvite(peer())));
    add('small','灰色选项暂不可用');
   }
   if(b.rows.length>1)button('返回目标列表',()=>this.show(b,null),true);
  }
  button('关闭',()=>{});
  menu.hidden=false;
  menu.style.left=Math.max(0,Math.min(b.x+4,root.innerWidth-menu.offsetWidth-4))+'px';
  menu.style.top=Math.max(0,Math.min(b.y+4,root.innerHeight-menu.offsetHeight-4))+'px';
  menu.querySelector('button:not(:disabled)')?.focus({preventScroll:true});
 }
}
root.RemotePresence=RemotePresence;
})(window);
