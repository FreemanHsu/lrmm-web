'use strict';
(async function(){
// Never run the gateway bootstrap or the offline simulator on the remake origin.
const remakeOrigin=window.location?.hostname==='[::1]'&&['18801','18802'].includes(window.location.port);
if(remakeOrigin||window.location?.search&&new URLSearchParams(window.location.search).get('mode')==='remake'){
 if(remakeOrigin&&window.startRemake)return window.startRemake();
 document.querySelector('main').textContent='重制版请通过独立本机入口打开。';
 return;
}
const el=id=>document.getElementById(id),canvas=el('world'),ctx=canvas.getContext('2d');
const regionName=id=>window.FRONTIER_MAPS?.[id]?.label||worlds[id]?.label||id;
const worlds=window.MAP_WORLDS,clips=window.INA_ANIMATIONS.actors,N=window.WorldNavigation;
const avatar=new window.AvatarRenderer(window.LRMM_AVATARS);window.liveAvatar=avatar;
const effects=new window.EffectRenderer(window.LRMM_EFFECTS);window.liveEffects=effects;
const selfHeal=new window.SelfHealPresentation(window.LRMM_SELF_HEAL);window.selfHealPresentation=selfHeal;
const petHeal=window.PetHealPresentation?new window.PetHealPresentation(window.LRMM_SELF_HEAL):null;window.petHealPresentation=petHeal;
const selfEvasion=new window.SelfEvasionPresentation(window.LRMM_EVASION);window.selfEvasionPresentation=selfEvasion;
const counter=window.CounterPresentation?new window.CounterPresentation(window.LRMM_COUNTER):null;window.counterPresentation=counter;
const fireball=window.FireballPresentation?new window.FireballPresentation(window.LRMM_FIREBALL_ASSETS):null;window.fireballPresentation=fireball;
const lowFireball=window.LowFireballPresentation?new window.LowFireballPresentation(window.LRMM_LOW_FIREBALL_ASSETS):null;window.lowFireballPresentation=lowFireball;
window.ownerWeakenPresentation=window.OwnerWeakenPresentation?new window.OwnerWeakenPresentation(window.OWNER_WEAKEN_ASSETS):null;
window.ownerBindPresentation=window.OwnerBindPresentation?new window.OwnerBindPresentation(window.OWNER_BIND_ASSETS):null;
window.ownerSnatcherPresentation=window.OwnerSnatcherPresentation?new window.OwnerSnatcherPresentation(window.OWNER_SNATCHER_ASSETS):null;
window.ownerSpeedPresentation=window.OwnerSpeedPresentation?new window.OwnerSpeedPresentation(window.OWNER_SPEED_ASSETS):null;
window.ownerHastePresentation=window.OwnerHastePresentation?new window.OwnerHastePresentation(window.OWNER_HASTE_ASSETS):null;
window.ownerShieldPresentation=window.OwnerShieldPresentation?new window.OwnerShieldPresentation(window.OWNER_SHIELD_ASSETS):null;
window.monsterStunPresentation=window.MonsterStunPresentation?new window.MonsterStunPresentation(window.LRMM_STUN_ASSETS):null;
window.petTargetPresentation=window.PetTargetPresentation?new window.PetTargetPresentation(window.PET_TARGET_ASSETS):null;
window.petFamilyPresentation=null;
window.petPositivePresentation=window.PetPositivePresentation?new window.PetPositivePresentation(window.PET_POSITIVE_ASSETS):null;
function createBattleFeedback(){return window.BattleFeedback?new window.BattleFeedback(window.DROP_NOTICE_ASSETS,{onNotice:message=>window.gameplay?.note(message)}):null}
window.battleFeedback=createBattleFeedback();
function cancelSkillPose(){lowFireball?.cancelPose();window.monsterStunPresentation?.cancelPose();window.ownerWeakenPresentation?.cancelPose();window.ownerBindPresentation?.cancelPose();window.ownerSnatcherPresentation?.cancelPose();window.ownerSpeedPresentation?.cancelPose();window.ownerHastePresentation?.cancelPose();window.ownerShieldPresentation?.cancelPose();window.areaStunPresentation?.cancelPose();window.areaHealPresentation?.cancelPose();window.areaDamagePresentation?.cancelPose();fireball?.cancelPose();selfHeal.cancelPose();selfEvasion.cancelPose();counter?.cancelPose();petHeal?.cancelPose()}
let healContext=null,healSnapshotTerminal=null,characterSelectionPhase='offline',petHealTarget=null,fireballTarget=null;
// User preference stays local; enabling sound never replays an earlier cast.
try{el('sound-enabled').checked=localStorage.getItem('lrmm.sound.enabled')==='true';const volume=Number(localStorage.getItem('lrmm.sound.volume')??'0.5');if(Number.isFinite(volume)&&volume>=0&&volume<=1)el('sound-volume').value=String(volume)}catch(_){}
function soundSettings(){const enabled=el('sound-enabled').checked,volume=Number(el('sound-volume').value);window.battleFeedback?.setSoundEnabled(enabled);window.battleFeedback?.setVolume(volume);selfHeal.setSoundEnabled(enabled);selfHeal.setVolume(volume);selfEvasion.setSoundEnabled(enabled);selfEvasion.setVolume(volume);counter?.setSoundEnabled(enabled);counter?.setVolume(volume);petHeal?.setSoundEnabled(enabled);petHeal?.setVolume(volume);fireball?.setSoundEnabled(enabled);fireball?.setVolume(volume);lowFireball?.setSoundEnabled(enabled);lowFireball?.setVolume(volume);window.monsterStunPresentation?.setSoundEnabled(enabled);window.ownerWeakenPresentation?.setSoundEnabled(enabled);window.ownerBindPresentation?.setSoundEnabled(enabled);window.ownerSnatcherPresentation?.setSoundEnabled(enabled);window.ownerSpeedPresentation?.setSoundEnabled(enabled);window.ownerHastePresentation?.setSoundEnabled(enabled);window.ownerShieldPresentation?.setSoundEnabled(enabled);window.monsterStunPresentation?.setVolume(volume);window.ownerWeakenPresentation?.setVolume(volume);window.ownerBindPresentation?.setVolume(volume);window.ownerSnatcherPresentation?.setVolume(volume);window.ownerSpeedPresentation?.setVolume(volume);window.ownerHastePresentation?.setVolume(volume);window.ownerShieldPresentation?.setVolume(volume);window.areaStunPresentation?.setSoundEnabled(enabled);window.areaStunPresentation?.setVolume(volume);window.areaHealPresentation?.setSoundEnabled(enabled);window.areaHealPresentation?.setVolume(volume);window.areaDamagePresentation?.setSoundEnabled(enabled);window.areaDamagePresentation?.setVolume(volume);window.petTargetPresentation?.setSoundEnabled(enabled);window.petFamilyPresentation?.setSoundEnabled(enabled);window.petTargetPresentation?.setVolume(volume);window.petFamilyPresentation?.setVolume(volume);window.petPositivePresentation?.setSoundEnabled(enabled);window.petPositivePresentation?.setVolume(volume);try{localStorage.setItem('lrmm.sound.enabled',String(enabled));localStorage.setItem('lrmm.sound.volume',String(volume))}catch(_){} }
el('sound-enabled').onchange=soundSettings;el('sound-volume').oninput=soundSettings;soundSettings();
window.addEventListener('pageshow',event=>{
 if(window.gameplay)window.gameplay.forestSuspended=false;
 if(event.persisted&&window.battleFeedback?.destroyed){window.battleFeedback=createBattleFeedback();soundSettings()}
 if(event.persisted&&window.mapBGMUI?.destroyed){
  window.mapBGMUI=new window.MapBGMUI({document,assets:window.MAP_BGM_ASSETS});
  // The existing pageshow handler below refreshes the authoritative connection once.
 }
});
window.addEventListener('pagehide',()=>{window.SkillArt?.clear();window.battleFeedback?.destroy();window.ownerPetPositiveUI?.clear();window.petEquipmentUI?.clear();window.petUnequipUI?.clear();window.quickbarIntegration?.clear();window.petUI?.closePocketDrag();window.heroRevivalUI?.clear();window.petStatItemUI?.clear();window.dyeItemUI?.clear();window.returnScrollUI?.clear();window.petTargetUI?.clear();window.petPositiveUI?.clear();window.equipmentEnchantUI?.clear();window.synergyUpgradeUI?.clear();window.inventoryDragUI?.clear();window.ownerCleanseUI?.clear();window.ownerSnatcherUI?.clear();window.fireballUI?.clear();window.monsterStunUI?.clear();window.ownerWeakenUI?.clear();window.ownerBindUI?.clear();window.areaStunUI?.clear();window.areaHealUI?.clear();window.areaDamageUI?.clear();window.gameplay?.suspendForest();window.chatUI?.clear();window.socialUI?.clear();window.minimapUI?.clear();window.worldMapUI?.clear();window.mapBGMUI?.destroy();window.battleFeedback?.reset(null);selfHeal.reset(null);selfEvasion.reset(null);counter?.reset(null);petHeal?.reset(null);petHealTarget=null;fireball?.reset(null);lowFireball?.reset(null);fireballTarget=null;window.monsterStunPresentation?.reset(null);window.ownerWeakenPresentation?.reset(null);window.ownerBindPresentation?.reset(null);window.ownerSnatcherPresentation?.reset(null);window.ownerSpeedPresentation?.reset(null);window.ownerHastePresentation?.reset(null);window.ownerShieldPresentation?.reset(null);window.areaStunPresentation?.reset(null);window.areaHealPresentation?.reset(null);window.areaDamagePresentation?.reset(null);window.petTargetPresentation?.reset(null);window.petFamilyPresentation?.reset(null);window.petPositivePresentation?.reset(null);healContext=null;healSnapshotTerminal=null});
let data=worlds[new URLSearchParams(location.search).get('map')] || worlds['057'];
function mapNavigation(d){
 return new N.Navigation(d.width,d.height,window.MapCollision.bytes(d.flags_b64,d.width*d.height));
}
function mapMetadata(d){
 return new DataView(window.MapCollision.bytes(d.metadata_b64,2*d.width*d.height).buffer);
}
let nav=mapNavigation(data);
let meta=mapMetadata(data);
const load=src=>new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(Error(src));im.src=src});
try {
window.MapObjectRenderer.validateWorld(data);
let [ground,objects,character,pet]=await Promise.all([data.ground_atlas,data.objects_atlas,clips.character.atlas,clips.pet.atlas].map(load));
let sim,camera,followCamera=true,paused=false,hover=null,marker=null,last=null,accumulator=0,frames=0,fps=0,fpsStart=0;
let dragging=null,drawOrder=[],fadedObjects=[],replay=null,liveMode=false,live=null,liveWorld=null,travelGeneration=0,remoteActors=new Map();
let activePartyMove=null;
// Offline comparison points only; live entry always uses server updates.
const comparisonScenes={'original-start':[70,104],'tree-back':[57,107],'tree-front':[54,110]};
const sceneKey=new URLSearchParams(location.search).get('scene');
const comparisonScene=Object.hasOwn(comparisonScenes,sceneKey)?comparisonScenes[sceneKey]:null;
function reset(entering=false){
 const measured=!entering&&data.map==='057'&&comparisonScene;
 const spawn=measured||data.spawn,playerCell={x:spawn[0],y:spawn[1]};
 let petCell={x:data.pet_spawn[0],y:data.pet_spawn[1]};
 if(measured){petCell={x:playerCell.x-1,y:playerCell.y+1};if(!nav.walkable(petCell))petCell={...playerCell}}
 sim=new N.Simulation(nav,playerCell,petCell,{budget:Number(el('movement-budget').value),planner:el('planner').value,petDelay:Number(el('pet-delay').value)});camera={x:sim.player.pos.x-canvas.width/2,y:sim.player.pos.y-canvas.height/2};followCamera=true;marker=null;accumulator=0;replay=null;el('map').value=data.map;el('map-title').textContent=data.label;el('map-tag').textContent='猎人 MM · 地图 '+data.map;el('status').textContent=entering?data.label+'地图已加载 · 正在同步角色位置':measured?'原版实测位置 · 预算 5 / 25 ms · 原版选路与分开更新':data.label+'地图已加载'+(data.preview?' · 当前为离线演示点':'')+' · 点击地面开始移动';
}
reset();
let loadGeneration=0;
async function switchMap(id,valid=()=>true,musicState=null){
 if(!worlds[id]&&!window.FRONTIER_MAPS?.[id])throw Error('Unknown map '+id);
 window.minimapUI?.clear();window.worldMapUI?.clear();
 if(musicState?.map!==id||!window.mapBGMUI?.canContinue?.(musicState,live.generation))window.mapBGMUI?.clear();
 const token=++loadGeneration;el('status').textContent='正在加载 '+regionName(id)+'…';
 try{
  if(!worlds[id])await window.Frontier.load(id);
  if(token!==loadGeneration||!valid())return;
  const candidate=worlds[id];
  window.MapObjectRenderer.validateWorld(candidate);const images=await Promise.all([candidate.ground_atlas,candidate.objects_atlas].map(load));
  if(token!==loadGeneration||!valid())return;
  // Commit only after both textures load; one renderer/timer serves all maps.
  const nextNav=mapNavigation(candidate),nextMeta=mapMetadata(candidate);
  data=candidate;[ground,objects]=images;nav=nextNav;meta=nextMeta;
  hover=null;dragging=null;reset(musicState?.map===id);window.Frontier?.retain(id);return data.map;
 }catch(error){if(token===loadGeneration){el('map').value=data.map;el('status').textContent='地图加载失败，保留当前地图：'+error.message}throw error}
}
const liveControls=['map','planner','movement-budget','pet-delay','reset','replay','pause'];
function liveUI(enabled){liveMode=enabled;for(const id of liveControls)el(id).disabled=enabled;el('live-connect').disabled=enabled;el('character-login').disabled=enabled;el('live-disconnect').disabled=!enabled;el('live-delay').disabled=!enabled}
function networkStatus(message){hudText('network-status',message)}
function hudText(id,text){
 const node=el(id);
 if(node.textContent!==text)node.textContent=text;
}
// A movement target is not a report that the owner has stopped on that tile.
// Presentation only: action-specific guards still check their own evidence.
function ownerPositionLabel(connection,actor,world){
 if(!connection?.ready||!world)return '位置同步中';
 if(world.player?.hp===0||world.player?.status===1)return '等待复活';
 if(connection.movingPost)return '移动发送中';
 if(connection.movementUncertain)return '移动结果未明';
 if(connection.pending?.size)return '等待移动回执';
 const m=connection.motion?.get(0);
 if(!m||m.slot!==0||m.generation!==0||actor.serverSlot!==0||actor.generation!==0||
    (m.motion_revision??0)!==actor.motionRevision)return '位置同步中';
 if(actor.route?.length||actor.segment||actor.action===1)return '行走中';
 if(m.position_requires_resync===true)return world.combat?.target?'战斗中':'战后位置待核对';
 const same=p=>Array.isArray(p)&&p.length===2&&p[0]===actor.cell.x&&p[1]===actor.cell.y;
 if(m.position_valid===true&&same(m.cell)&&same(m.target))return '静止位置已确认';
 return '已停步 · 位置待确认';
}
function paintSessionStatus(epoch){
 el('session-status').textContent=liveWorld?`${liveWorld.player.name} · Lv.${liveWorld.player.level} · 地图 ${data.map}`:'';
}
async function hydrateLive(state,valid=()=>true){
 healContext=null;healSnapshotTerminal=null;window.battleFeedback?.reset(null);selfHeal.reset(null);selfEvasion.reset(null);counter?.reset(null);petHeal?.reset(null);petHealTarget=null;fireball?.reset(null);lowFireball?.reset(null);fireballTarget=null;window.monsterStunPresentation?.reset(null);window.ownerWeakenPresentation?.reset(null);window.ownerBindPresentation?.reset(null);window.ownerSnatcherPresentation?.reset(null);window.ownerSpeedPresentation?.reset(null);window.ownerHastePresentation?.reset(null);window.ownerShieldPresentation?.reset(null);window.areaStunPresentation?.reset(null);window.areaHealPresentation?.reset(null);window.areaDamagePresentation?.reset(null);window.petTargetPresentation?.reset(null);window.petFamilyPresentation?.reset(null);window.petPositivePresentation?.reset(null);
 const id=state.map||'057';if(!worlds[id])throw Error('地图 '+id+' 的资源尚未导出');
 if(data.map!==id)await switchMap(id,valid,state);
 if(!valid())return;
 const [missingArt,missingPetArt]=await Promise.all([
  window.SkillArt?.sync(state,valid)??[],
  window.SkillArt?.syncPet(window.petTargetUI?.capabilities,valid)??[],
  avatar.select(state.world,valid)
 ]);
 if(!valid())return;
 effects.select(state.world?.player.appearance||0);
 el('appearance-status').textContent=avatar.reason+(effects.reason?'；'+effects.reason:'')+(missingArt.length?' · 部分群体技能特效未加载':'')+(missingPetArt.length?' · 部分宠物技能特效未加载':'');
 soundSettings();
 el('login-notice').textContent=state.transport?.manager_login_result===2?'登录记录已切换至本次会话。':'';
 window.quickbarIntegration?.clear();
 liveWorld=state.world||null;healContext=liveWorld?{world:liveWorld,epoch:state.epoch,generation:live.generation,entry_generation:state.entry_generation,last_event_id:state.last_event_id}:null;window.battleFeedback?.reset(healContext);selfHeal.reset(healContext);selfEvasion.reset(healContext);counter?.reset(healContext);petHeal?.reset(healContext);fireball?.reset(healContext);lowFireball?.reset(healContext);window.monsterStunPresentation?.reset(healContext);window.ownerWeakenPresentation?.reset(healContext);window.ownerBindPresentation?.reset(healContext);window.ownerSnatcherPresentation?.reset(healContext);window.ownerSpeedPresentation?.reset(healContext);window.ownerHastePresentation?.reset(healContext);window.ownerShieldPresentation?.reset(healContext);window.areaStunPresentation?.reset(healContext);window.areaHealPresentation?.reset(healContext);window.areaDamagePresentation?.reset(healContext);window.petTargetPresentation?.reset(healContext);window.petFamilyPresentation?.reset(healContext);window.petPositivePresentation?.reset(healContext,state.pet_positive_operation);healSnapshotTerminal=liveWorld?.skill_operation?.status!=='pending'?liveWorld?.skill_operation?.request_id:null;el('travel-status').textContent=id!=='057'?'已进入'+data.label+'；坐标、宠物与周边实体来自服务器。':'可步行到瞬移能手旁，读取真实对话后选择布迈雪地。';el('live-delay').value=String(state.delay_ms);
 applyMapCollision();
 paintSessionStatus(state.epoch);
 const updates=[...state.latest].sort((a,b)=>a.slot-b.slot),point=a=>({x:a[0],y:a[1]});
 replay=null;accumulator=0;paused=false;last=null;marker=null;
 sim=new N.Simulation(nav,point(updates[0].cell),point((updates[1]||updates[0]).cell),{petCount:updates.length-1});
 for(const [index,u] of updates.entries()){const a=[sim.player,...sim.pets][index];a.serverSlot=u.slot;a.generation=u.generation;a.motionRevision=u.motion_revision??0;a.cell=point(u.cell);a.history=[{...a.cell},{...a.cell},{...a.cell}];a.pos=N.gridToWorld(a.cell.x,a.cell.y);a.target={...a.cell};a.budget=a.storedBudget=u.budget;a.deadline=u.deadline;sim.plan(a,point(u.target));for(let t=0;t<Math.min(300000,Math.max(0,live.bridgeNow()-u.received_ms));t+=25)sim.move(a)}
 window.remotePresence?.reset();remoteActors.clear();for(const e of Object.values(liveWorld?.entities||{}))upsertRemote(e);
 el('status').textContent=`${data.label}已同步 · 当前位置来自服务器 · 点击地面移动`;
 sim.serverClock=()=>live.serverNow();sim.catchupEnabled=el('catchup').checked;followCamera=true;liveUI(true);window.ownerSkillCooldown?.sync(state,live);window.gameplay?.sync(liveWorld);window.heroRevivalUI?.sync(state,live.generation);window.npcUI?.sync(state);window.fareUI?.sync(state);window.professionUI?.sync(state);window.shopUI?.sync(state);window.storageUI?.sync(state);window.shopSaleUI?.sync(state);window.equipmentUI?.sync(state);window.petEquipmentUI?.sync(state);window.petUnequipUI?.sync(state);window.growthUI?.sync(state);window.skillAllocationUI?.sync(state);window.skillLearningUI?.sync(state);window.questActionUI?.sync(state);window.selfEvasionUI?.sync(state);window.petHealUI?.sync(state,live.generation);window.ownerPetPositiveUI?.sync(state,live.generation);window.ownerCleanseUI?.sync(state,live.generation);window.ownerSnatcherUI?.sync(state,live.generation);window.fireballUI?.sync(state,live.generation);window.monsterStunUI?.sync(state,live.generation);window.ownerWeakenUI?.sync(state,live.generation);window.ownerBindUI?.sync(state,live.generation);window.areaStunUI?.sync(state,live.generation);window.areaHealUI?.sync(state,live.generation);window.areaDamageUI?.sync(state,live.generation);window.petReviveAllUI?.sync(state);window.petReviveUI?.sync(state);window.petSynthesisUI?.sync(state);window.petReviveScrollUI?.sync(state);window.inventoryTransferUI?.sync(state);window.inventoryDragUI?.sync(state);window.petStatItemUI?.sync(state,live.generation);window.dyeItemUI?.sync(state,live.generation);window.returnScrollUI?.sync(state,live.generation);window.petTargetUI?.sync(state,live.generation);window.petPositiveUI?.sync(state,live.generation);window.equipmentEnchantUI?.sync(state,live.generation);window.synergyUpgradeUI?.sync(state,live.generation);window.petUI?.sync(state);window.starterRewardUI?.sync(state);window.minimapUI?.sync(state,live.generation);window.worldMapUI?.sync(state,live.generation);window.mapBGMUI?.sync(state,live.generation);window.chatUI?.sync(state,live.generation);window.socialUI?.sync(state,live.generation);render();
}
function applyMapCollision(replan=false){
 const current=live.collision?.current;
 if(current){
  nav.replaceCollision(current.flags);meta=new DataView(current.metadata.slice().buffer);
  if(liveWorld)liveWorld.map_collision={...current.projection};
  if(replan){sim.collisionChanged();for(const remote of remoteActors.values())remote.collisionChanged();el('status').textContent='地图通行情况已更新'}
 }else{nav.clearCollision();nav.setNpcBlocks(liveWorld?.npc_block_centers||[]);meta=mapMetadata(data)}
}
function petHealBinding(target){
 if(!target||!live?.ready||!liveWorld)return null;
 const row=liveWorld.pets?.['0:'+target.slot],actors=sim.pets.filter(a=>a.serverSlot===target.slot+1);
 if(!row||row.storage!==0||row.generation!==target.generation||row.resource!==target.resource||actors.length!==1||actors[0].generation!==target.generation)return null;
 const actor=actors[0],steps={2035:21,2034:13}[row.resource],pack=window.gameplay?.actorAssets?.[String(row.resource)];
 if(!steps||!Array.from({length:8},(_,d)=>pack?.clips?.['2:'+d]).every(c=>c?.steps.length===steps&&c.steps.every(s=>s.ms===50)))return null;
 return {...target,actor,ownerCell:{...sim.player.cell},targetCell:{...actor.cell},targetDirection:actor.direction,targetSteps:steps};
}
function retainPetHeal(){
 if(!petHealTarget)return;
 const binding=petHealBinding(petHealTarget);petHeal?.retainTarget(binding);
 if(!binding){petHealTarget=null;return}
 const p=liveWorld.pets['0:'+petHealTarget.slot];
 if(binding.actor.action!==0||p.hp===0||p.status===1)petHeal?.cancelTargetPose();
}
function fireballBinding(target){
 if(!target||!live?.ready||!liveWorld)return null;
 const row=liveWorld.entities?.[target.key],actor=remoteActors.get(target.key)?.player;
 if(!row||row.kind!==4||row.resource!==target.resource||row.entry_generation!==target.entry_generation||!actor)return null;
 const pack=window.gameplay?.actorAssets?.[String(row.resource)];
 const knownPose=row.resource===419&&Array.from({length:8},(_,d)=>pack?.clips?.['2:'+d]).every(c=>c?.steps.length===13&&c.steps.every(s=>s.ms===50));
 return {...target,actor,ownerCell:{...sim.player.cell},targetCell:{...actor.cell},targetDirection:actor.direction,targetSteps:knownPose?13:0,dead:row.hp===0||row.status===1};
}
function retainFireball(){
 if(!fireballTarget)return null;
 const binding=fireballBinding(fireballTarget);fireball?.retainTarget(binding);
 if(!binding){fireballTarget=null;return null}
 if(binding.actor.action!==0||binding.dead)fireball?.cancelTargetPose();
 fireball?.targetCompletedCheck(binding);return binding;
}
function lowFireballBinding(target){
 const base=fireballBinding(target);if(!base)return null;
 const pack=window.gameplay?.actorAssets?.[String(base.resource)];
 const knownHit=base.resource===419&&Array.from({length:8},(_,d)=>pack?.clips?.['4:'+d]).every(c=>c?.steps.length===12&&c.steps.every(s=>s.ms===50));
 return {...base,caster:sim.player,casterType:liveWorld.player.type,mapWidth:data.width,mapHeight:data.height,logicTick:Math.floor(sim.time/25),targetAction4Steps:knownHit?12:0,targetAction:window.gameplay?.action(base.key,base.actor.action)};
}
function currentLowFireballBinding(){
 const target=healContext?.lowFireballTarget;
 if(!target)return null;
 const binding=lowFireballBinding(target);lowFireball?.retainActors(binding);
 if(!binding)delete healContext.lowFireballTarget;
 return binding;
}
function petTargetBinding(identities){
 if(!live?.ready||!liveWorld||!healContext||healContext.world!==liveWorld||!identities)return null;
 const c=identities.caster,t=identities.target,p=c&&liveWorld.pets?.['0:'+c.slot];
 if(!p||!['slot','generation','resource','level'].every(k=>p[k]===c[k])||p.storage!==0||p.stats_current!==true)return null;
 const casterActor=sim.pets.find(a=>a.serverSlot===c.slot+1&&a.generation===c.generation);
 const row=t&&liveWorld.entities?.[t.key],targetActor=t&&remoteActors.get(t.key)?.player;
 if(!casterActor||!targetActor||!row||row.kind!==4||row.resource!==t.resource||row.entry_generation!==t.entry_generation)return null;
 return {caster:{...c},casterActor,target:{...t},targetActor,logicTick:Math.floor(sim.time/25),mapWidth:data.width,mapHeight:data.height,
  casterAction:window.gameplay?.action(c.slot+':'+liveWorld.player.entity_id,casterActor.action)??casterActor.action,
  targetAction:window.gameplay?.action(t.key,targetActor.action)??targetActor.action,
  casterDead:p.hp===0||p.status===1,targetDead:row.hp===0||row.status===1};
}
function currentPetTargetBindings(){
 const bindings=(healContext?.petTargetBindings||[]).map(petTargetBinding).filter(Boolean);
 if(healContext)healContext.petTargetBindings=bindings.map(({caster,target})=>({caster:{...caster},target:{...target}}));
 window.petTargetPresentation?.retainActors(bindings);window.petFamilyPresentation?.retainActors(bindings);return bindings;
}
function petPositiveBinding(identities){
 if(!live?.ready||!liveWorld||!healContext||healContext.world!==liveWorld||!identities)return null;
 const c=identities.caster,t=identities.target,p=c&&liveWorld.pets?.['0:'+c.slot],owner=liveWorld.player;
 if(!p||p.resource!==278||p.level!==35||!['slot','generation','resource','level'].every(k=>p[k]===c[k])||p.storage!==0||p.stats_current!==true)return null;
 if(!t||t.id!==owner.entity_id||t.entry_generation!==healContext.entry_generation||![0,1,2,3].includes(owner.type))return null;
 const hero=t.kind===3,target=hero?owner:liveWorld.pets?.['0:'+t.kind];
 if(hero?(owner.type!==0||t.type!==0):(!target||target.slot!==t.kind||target.storage!==0||target.stats_current!==true||
    target.variant!==0||target.generation!==t.generation||
    (t.kind===c.slot?target!==p:target.resource!==t.resource||target.level!==t.level)))return null;
 const casterActor=sim.pets.find(a=>a.serverSlot===c.slot+1&&a.generation===c.generation);
 const targetActor=hero?sim.player:sim.pets.find(a=>a.serverSlot===t.kind+1&&a.generation===t.generation);
 if(!casterActor||!targetActor)return null;
 return {caster:{...c},target:{...t},casterActor,targetActor,logicTick:Math.floor(sim.time/25),mapWidth:data.width,mapHeight:data.height,
  casterAction:window.gameplay?.action(c.slot+':'+owner.entity_id,casterActor.action)??casterActor.action,
  targetAction:window.gameplay?.action(t.kind+':'+owner.entity_id,targetActor.action)??targetActor.action,targetDirection:targetActor.direction,
  casterDead:p.hp===0||p.status===1||p.variant===1,targetDead:target.hp===0||target.status===1||owner.hp===0||owner.status===1};
}
function currentPetPositiveBindings(){
 const bindings=(healContext?.petPositiveBindings||[]).map(petPositiveBinding).filter(Boolean);
 if(healContext)healContext.petPositiveBindings=bindings.map(({caster,target})=>({caster:{...caster},target:{...target}}));
 window.petPositivePresentation?.retainActors(bindings);return bindings;
}
function currentAreaDamageBindings(){
 const bindings=(healContext?.areaDamageTargets||[]).map(lowFireballBinding).filter(Boolean);
 if(healContext)healContext.areaDamageTargets=bindings.map(({key,resource,entry_generation})=>({key,resource,entry_generation}));
 window.areaDamagePresentation?.retainActors(bindings);
 return bindings;
}
function currentWeakenBinding(){
 const binding=fireballBinding(healContext?.weakenTarget);
 window.ownerWeakenPresentation?.retainTarget(binding);
 if(!binding&&healContext)delete healContext.weakenTarget;
 return binding;
}
function currentSpeedBinding(){
 let binding=null;
 if(live?.ready&&liveWorld&&healContext?.world===liveWorld&&healContext.epoch===live.epoch&&healContext.generation===live.generation){
  const player=liveWorld.player,actor=sim.player;
  if(player&&actor)binding={actor,entity:player.entity_id,entry_generation:live.epoch,type:player.type,
   action:window.gameplay?.action('3:'+player.entity_id,actor.action)??actor.action,
   dead:player.hp===0||player.status===1,logicTick:Math.floor(sim.time/25),effects:liveWorld.skill_effects};
 }
 window.ownerSpeedPresentation?.retainActor(binding);
 return binding;
}
function currentHasteBinding(){
 let binding=null;
 if(live?.ready&&liveWorld&&healContext?.world===liveWorld&&healContext.epoch===live.epoch&&healContext.generation===live.generation){
  const player=liveWorld.player,actor=sim.player;
  if(player&&actor)binding={actor,entity:player.entity_id,entry_generation:live.epoch,type:player.type,
   action:window.gameplay?.action('3:'+player.entity_id,actor.action)??actor.action,
   dead:player.hp===0||player.status===1,logicTick:Math.floor(sim.time/25),effects:liveWorld.skill_effects};
 }
 window.ownerHastePresentation?.retainActor(binding);
 return binding;
}
function currentShieldBinding(){
 let binding=null;
 if(live?.ready&&liveWorld&&healContext?.world===liveWorld&&healContext.epoch===live.epoch&&healContext.generation===live.generation){
  const player=liveWorld.player,actor=sim.player;
  if(player&&actor)binding={actor,entity:player.entity_id,entry_generation:healContext.entry_generation,type:player.type,
   action:window.gameplay?.action('3:'+player.entity_id,actor.action)??actor.action,
   dead:player.hp===0||player.status===1,logicTick:Math.floor(sim.time/25),effects:liveWorld.skill_effects};
 }
 window.ownerShieldPresentation?.retainActor(binding);
 return binding;
}
function snatcherBinding(target){
 const binding=fireballBinding(target);
 return binding?{...binding,logicTick:Math.floor(sim.time/25)}:null;
}
function currentSnatcherBinding(){
 const binding=snatcherBinding(healContext?.snatcherTarget);
 window.ownerSnatcherPresentation?.retainTarget(binding);
 if(!binding&&healContext)delete healContext.snatcherTarget;
 return binding;
}
function currentBindBinding(){
 const binding=fireballBinding(healContext?.bindTarget);
 window.ownerBindPresentation?.retainTarget(binding);
 if(!binding&&healContext)delete healContext.bindTarget;
 return binding;
}
function currentStunBinding(){
 const target=healContext?.stunTarget;
 if(!target)return null;
 const binding=fireballBinding(target);window.monsterStunPresentation?.retainTarget(binding);
 if(!binding)delete healContext.stunTarget;
 return binding;
}
function currentAreaStunBindings(){
 const targets=healContext?.areaStunTargets||[];
 const bindings=targets.map(fireballBinding).filter(binding=>binding&&!binding.dead);
 if(healContext)healContext.areaStunTargets=bindings.map(({key,resource,entry_generation})=>({key,resource,entry_generation}));
 window.areaStunPresentation?.retainTargets(bindings);
 return bindings;
}
function areaHealBinding(target){
 if(!live?.ready||!liveWorld||!target||target.id!==liveWorld.player.entity_id)return null;
 let actor,row;
 if(target.kind===3){
  if(target.generation!==0||target.resource!==0)return null;
  actor=sim.player;row=liveWorld.player;
 }else if(Number.isInteger(target.kind)&&target.kind>=0&&target.kind<=2){
  row=liveWorld.pets?.['0:'+target.kind];
  const actors=sim.pets.filter(a=>a.serverSlot===target.kind+1);
  if(!row||row.storage!==0||row.generation!==target.generation||row.resource!==target.resource||actors.length!==1||actors[0].generation!==target.generation)return null;
  actor=actors[0];
 }else return null;
 return {...target,actor,ownerCell:{...sim.player.cell},targetCell:{...actor.cell},targetDirection:actor.direction,dead:row.hp===0||row.status===1};
}
function currentAreaHealBindings(){
 const bindings=(healContext?.areaHealTargets||[]).map(areaHealBinding).filter(Boolean);
 if(healContext)healContext.areaHealTargets=bindings.map(({kind,id,generation,resource})=>({kind,id,generation,resource}));
 window.areaHealPresentation?.retainTargets(bindings);
 return bindings;
}
function liveUpdate(u){
 if(!liveMode)return;
 const actors=[sim.player,...sim.pets],index=actors.findIndex(a=>a.serverSlot===u.slot),actor=actors[index];
 if(!actor||actors.filter(a=>a.serverSlot===u.slot).length!==1)return;
 if(actor.generation!==undefined&&(u.generation!==actor.generation||!Number.isSafeInteger(u.motion_revision)||u.motion_revision<=actor.motionRevision))return;
 if(u.slot===0&&liveWorld?.player.status===1)return;
 if(u.slot===0)cancelSkillPose();
 if(petHealTarget&&u.slot===petHealTarget.slot+1&&u.generation===petHealTarget.generation&&u.cell.some((n,i)=>n!==u.target[i]))petHeal?.cancelTargetPose();
 sim.applyUpdate({slot:index,cell:{x:u.cell[0],y:u.cell[1]},target:{x:u.target[0],y:u.target[1]},budget:u.budget,deadline:u.deadline,at:sim.time});
 if(actor.generation!==undefined)actor.motionRevision=u.motion_revision;
 el('status').textContent=`收到服务器 ${u.slot?'宠物 '+u.slot:'角色'} 移动确认 · 目标 (${u.target.join(',')}) · 附加延迟 ${u.delay_ms} ms`;
}
function ownerPetActors(e){
 if(!liveMode||!liveWorld||!live.ready||e.epoch!==live.epoch||e.revision<=liveWorld.pet_roster_revision)return;
 // LiveConnection validated the complete roster atomically. Retain every
 // unchanged actor object so a stats packet never restarts its path.
 const removed=new Map(e.actors_removed.map(a=>[a.slot,a.generation]));
 sim.pets=sim.pets.filter(a=>!removed.has(a.serverSlot)||removed.get(a.serverSlot)!==a.generation);
 for(const u of e.actors_added){
  const projected=u.position_source==='owner_projection',cell=projected?{...sim.player.cell}:{x:u.cell[0],y:u.cell[1]};
  const a=new N.Simulation(nav,cell,cell,{petCount:0}).player;
  a.serverSlot=u.slot;a.generation=u.generation;a.motionRevision=u.motion_revision;
  a.budget=a.storedBudget=u.budget;a.deadline=u.deadline;
  // Original client seeds dynamic pets at the owner's displayed position.
  // This is only presentation; gateway position_valid remains authoritative.
  if(projected)a.pos={...sim.player.pos};
  sim.pets.push(a);
 }
 sim.pets.sort((a,b)=>a.serverSlot-b.serverSlot);sim.pet=sim.pets[0];
 if(e.actors_added.length||e.actors_removed.length){sim.updates=[];sim.petTargets=[]}
}
function upsertRemote(e){
 if(!liveWorld)return;
 const previous=liveWorld.entities[e.key],existing=remoteActors.get(e.key);
 liveWorld.entities[e.key]=e;
 // An observation-only projection must not restart or stop a moving actor.
 // All other authoritative entity changes retain the existing upsert behavior.
 if(existing&&previous&&e.kind<=3&&previous.entry_generation===e.entry_generation&&
    ['resource','status','direction','cell','target','deadline','budget','received_ms'].every(k=>JSON.stringify(previous[k])===JSON.stringify(e[k])))return;
 if(existing&&previous&&[...new Set([...Object.keys(previous),...Object.keys(e)])]
  .filter(k=>!['skill_observations','area_skill_observations','pet_skill_observations'].includes(k)).every(k=>JSON.stringify(previous[k])===JSON.stringify(e[k])))return;
 const cell={x:e.cell[0],y:e.cell[1]},isPet=e.kind<3;
 const r=new N.Simulation(nav,cell,cell,{budget:e.budget,petCount:isPet?1:0});
 // Pet walkability uses the companion collision bit, even without a visible owner.
 let actor=isPet?r.pet:r.player;
 // 0x78 and 0x6E retain the old entry direction on the gateway. Keep the
 // last observed walk direction when a subsequent stop has no facing.
 if(e.kind<=3&&existing&&previous?.entry_generation===e.entry_generation&&e.target)actor.direction=existing.player.direction;
 else if(Number.isInteger(e.direction)&&e.direction>=0&&e.direction<8)actor.direction=e.direction;
 r.catchupEnabled=false;
 if(e.target&&e.budget>0){r.plan(actor,{x:e.target[0],y:e.target[1]});for(let t=0;t<Math.min(300000,Math.max(0,live.bridgeNow()-(e.received_ms||live.bridgeNow())))&&actor.route.length;t+=25)r.move(actor)}
 // Preserve the render attachment across updates of this same incarnation;
 // movement state still comes from the newly constructed authoritative simulation.
 if(existing&&previous&&previous.kind===e.kind&&previous.resource===e.resource&&previous.entry_generation===e.entry_generation){Object.assign(existing.player,actor);actor=existing.player}
 if(isPet){
  r.pets[0]=r.pet=actor;
  remoteActors.set(e.key,{player:actor,tick:dt=>r.tick(dt),collisionChanged:()=>r.collisionChanged()});
 }else{r.player=actor;remoteActors.set(e.key,r)}
}
function liveEvent(e){
 if(e.epoch!==undefined&&e.epoch!==live.epoch||e.stream!==undefined&&e.stream!==live.generation)return;
 if(window.remotePresence?.accept(e)===false)return;
 if(e.type==='skills_state'&&live.ready&&healContext&&e.complete===true){
  const context=healContext;
  const current=()=>live.ready&&context===healContext&&context.epoch===live.epoch&&context.generation===live.generation;
  window.SkillArt?.sync(e,current,context).then(missing=>{
   if(!current())return;
   soundSettings();
   if(missing.length)el('appearance-status').textContent='部分群体技能特效未加载';
  });
 }
 const previousPaintBatch=liveEvent.paintBatch,batch={dirty:false};
 // Every motion event still reaches every reducer. Only eligible
 // action controls can share the next frame's redraw.
 if(!previousPaintBatch&&(e.type==='update'||e.type==='owner_motion_eligibility')&&
    typeof canShareMotionPaint==='function'&&canShareMotionPaint())batch.motion=true;
 liveEvent.paintBatch=batch;
 try{
 if(e.type==='battle_feedback'){
  if(live.ready&&healContext?.world===liveWorld&&healContext.epoch===live.epoch&&healContext.generation===live.generation)window.battleFeedback?.event(e);
  return;
 }
 if(live.ready&&['npc_session','pickup','entity_state'].includes(e.type)&&healContext?.world===liveWorld&&
    healContext.epoch===live.epoch&&healContext.generation===live.generation)window.battleFeedback?.event(e);
 // All consumers see the complete authoritative entity before their event/paint.
 if(e.type==='owner_motion_eligibility'&&liveWorld){
  if(!live.ready||e.epoch!==live.epoch)return;
  // An invalid or empty projection revokes eligibility; never retain old proof.
  liveWorld.owner_motion_eligibility=validOwnerMotionProof(e.state)?JSON.parse(JSON.stringify(e.state)):null;
 }
 if(e.type==='character_color'){if(!live.ready||!liveWorld||e.channel!==0||!Number.isSafeInteger(e.color)||e.color<0||e.color>65535)return;liveWorld.player.color=e.color}
 if(e.type==='entity'&&liveWorld)upsertRemote(e.entity);
 else if(e.type==='entity_removed'&&liveWorld){delete liveWorld.entities[e.key];remoteActors.delete(e.key)}
 if(e.type==='phase'&&e.phase!=='online'){window.chatUI?.clear();window.socialUI?.clear()}
 window.chatUI?.event(e);window.socialUI?.event(e);
 window.starterRewardUI?.event(e);window.skillLearningUI?.event(e);
 if(e.type==='phase'){
  window.Experience?.phase(e.phase);
  characterSelectionPhase=e.phase;
  // Record only the invalidation caused by this map handoff. The movement
  // token itself stays invalid and a manual cancellation is never adopted.
  if(e.phase==='transitioning'&&typeof activeWalk!=='undefined'&&activeWalk?.token===travelGeneration)
   activeWalk.exitToken=travelGeneration+1;
  const state=e.state||{phase:e.phase,epoch:e.epoch??live.epoch,character_selection:null};
  window.characterSelectionUI?.setState(state);window.characterCreationUI?.setState(state);
 }else if(e.type==='character_selection'){
  const state={phase:characterSelectionPhase,epoch:e.epoch,character_selection:e.selection};
  window.characterSelectionUI?.setState(state);window.characterCreationUI?.setState(state);
 }
 if(e.type==='owner_pets')ownerPetActors(e);
 const oldSkill=liveWorld?.skill_operation,oldPetTarget=window.petTargetUI?.operation,oldPetPositive=window.petPositiveUI?.operation;
 window.ownerSkillCooldown?.event(e,live);window.gameplay?.event(e);window.questActionUI?.event(e);window.inventoryTransferUI?.event(e);window.inventoryDragUI?.event(e);window.petStatItemUI?.event(e,live.generation);window.dyeItemUI?.event(e,live.generation);window.returnScrollUI?.event(e,live.generation);window.petTargetUI?.event(e,live.generation);window.petPositiveUI?.event(e,live.generation);window.equipmentEnchantUI?.event(e,live.generation);window.synergyUpgradeUI?.event(e,live.generation);window.selfEvasionUI?.event(e);window.petHealUI?.event(e,live.generation);window.ownerPetPositiveUI?.event(e,live.generation);window.ownerCleanseUI?.event(e,live.generation);window.ownerSnatcherUI?.event(e,live.generation);window.fireballUI?.event(e,live.generation);window.monsterStunUI?.event(e,live.generation);window.ownerWeakenUI?.event(e,live.generation);window.ownerBindUI?.event(e,live.generation);window.areaStunUI?.event(e,live.generation);window.areaHealUI?.event(e,live.generation);window.areaDamageUI?.event(e,live.generation);
 if(e.type==='pet_target_state'&&live.ready&&healContext&&window.petTargetUI?.bound()){
  const context=healContext;
  const current=()=>live.ready&&context===healContext&&context.epoch===live.epoch&&context.generation===live.generation;
  window.SkillArt?.syncPet(window.petTargetUI.capabilities,current,context).then(missing=>{
   if(!current())return;
   soundSettings();
   if(missing.length)el('appearance-status').textContent='部分宠物技能特效未加载';
  });
 }
 // Only newly accepted live operation events may start visuals. Full state,
 // history and duplicate receipts never replay an earlier cast.
 if(e.type==='pet_target_operation'&&((e.operation?.skill===20&&e.operation?.level===2)||([15,21].includes(e.operation?.skill)&&[3,4,7].includes(e.operation?.level)))&&live.ready&&healContext?.world===liveWorld&&healContext.epoch===e.epoch&&healContext.generation===live.generation&&window.petTargetUI?.operation!==oldPetTarget&&window.petTargetUI?.operation?.request_id===e.operation?.request_id){
  const op=window.petTargetUI.operation,t=op.target,identities={caster:{...op.caster},target:{key:'4:'+t.id,resource:t.resource,entry_generation:t.generation}},binding=petTargetBinding(identities);
  const presentation=op.skill===20?window.petTargetPresentation:window.petFamilyPresentation;
  if(presentation?.observe(op,healContext,binding)&&binding){
   const active=(healContext.petTargetBindings||[]).map(petTargetBinding).filter(b=>b&&b.caster.slot!==binding.caster.slot);
   healContext.petTargetBindings=[...active.map(({caster,target})=>({caster:{...caster},target:{...target}})),identities];
  }
 }
 if(e.type==='pet_positive_operation'&&['pet_positive','pet_positive_self','pet_positive_other'].includes(e.operation?.kind)&&live.ready&&healContext?.world===liveWorld&&healContext.epoch===e.epoch&&healContext.generation===live.generation&&window.petPositiveUI?.operation!==oldPetPositive&&window.petPositiveUI?.operation?.request_id===e.operation?.request_id){
  const op=window.petPositiveUI.operation,identities={caster:{...op.caster},target:op.target.kind===3?{...op.target,type:0}:{...op.target}},binding=petPositiveBinding(identities);
  if(window.petPositivePresentation?.observe(op,healContext,binding)&&binding){
   const active=(healContext.petPositiveBindings||[]).map(petPositiveBinding).filter(b=>b&&b.caster.slot!==binding.caster.slot);
   healContext.petPositiveBindings=[...active.map(({caster,target})=>({caster:{...caster},target:{...target}})),identities];
  }
 }
 // Release attached presentation immediately, including in throttled background tabs.
 if(liveWorld?.player.hp===0)counter?.reset(healContext);
 if(liveWorld?.player.hp===0||liveWorld?.player.status===1)window.ownerShieldPresentation?.reset(healContext);
 if(e.type==='entity_state'&&e.key===`3:${liveWorld?.player.entity_id}`&&e.status===1){
  travelGeneration++;activePartyMove=null;marker=null;cancelSkillPose();
  const a=sim.player,c=e.cell;
  if(Array.isArray(c)&&c.length===2&&c.every(n=>Number.isInteger(n)&&n>=0&&n<=255)){
   liveWorld.player.cell=[...c];a.cell={x:c[0],y:c[1]};a.pos=N.gridToWorld(c[0],c[1]);a.history=[{...a.cell},{...a.cell},{...a.cell}];
  }
  a.route=[];a.segment=null;a.target={...a.cell};a.carry=0;a.error=0;a.action=0;
  el('status').textContent='角色已死亡，等待选择回城复活。';
 }
 window.heroRevivalUI?.event(e,live.generation);
 // Read the validated GameplayUI projection, including experience-only updates.
 if(e.type==='player_growth'&&e.actor_kind===3&&live.ready&&e.epoch===live.epoch&&liveWorld)paintSessionStatus(live.epoch);
 if(e.type==='synthesis_techniques'&&live.ready&&e.epoch===live.epoch&&liveWorld){
  liveWorld.synthesis_techniques=e.values;liveWorld.synthesis_techniques_complete=e.complete;
  window.Experience?.techniques?.();
 }
 if(e.type==='shop_operation'&&liveWorld){liveWorld.shop_operation=e.operation;window.shopUI?.event(e);window.shopSaleUI?.event(e);window.equipmentUI?.event(e);window.petEquipmentUI?.event(e);window.petUnequipUI?.event(e);window.growthUI?.event(e);window.skillAllocationUI?.event(e);window.petReviveAllUI?.event(e);window.petReviveUI?.event(e);window.petSynthesisUI?.event(e);window.petReviveScrollUI?.event(e);window.petUI?.event(e);return}
 if(e.type==='skill_operation'&&live.ready&&healContext?.world===liveWorld&&healContext.epoch===e.epoch&&healContext.generation===live.generation&&e.operation.request_id!==healSnapshotTerminal&&(!oldSkill||oldSkill.request_id!==e.operation.request_id||['pending','confirmed'].includes(oldSkill.status))){
  if(e.operation.kind==='pet_heal'){
   const binding=petHealBinding(e.operation.target),row=binding&&liveWorld.pets['0:'+binding.slot];
   if(binding&&row.hp>0&&row.status!==1&&petHeal?.observe(e.operation,healContext,binding)){petHealTarget={...e.operation.target};sim.player.direction=petHeal.casterPose()?.direction??sim.player.direction}
  }else if(e.operation.kind==='fireball'){
   const binding=fireballBinding(e.operation.target);
   if(binding&&fireball?.observe(e.operation,healContext,binding)){fireballTarget={...e.operation.target};if(liveWorld.player.type===0)sim.player.direction=fireball.casterPose()?.direction??sim.player.direction}
   else if(binding&&lowFireball?.observe(e.operation,healContext,lowFireballBinding(e.operation.target))){healContext.lowFireballTarget={...e.operation.target};sim.player.direction=lowFireball.casterPose(avatar.current)?.direction??sim.player.direction}
  }else if(e.operation.kind==='area_damage'){
   const bindings=(e.operation.results||[]).filter(row=>row.kind===4&&[1,14].includes(row.raw_result)&&row.target).map(row=>lowFireballBinding(row.target)).filter(Boolean);
   if(window.areaDamagePresentation?.observe(e.operation,healContext,bindings)){
    healContext.areaDamageTargets=bindings.map(({key,resource,entry_generation})=>({key,resource,entry_generation}));
    sim.player.direction=window.areaDamagePresentation.casterPose(liveWorld.player.type,avatar.current)?.direction??sim.player.direction;
   }
  }else if(e.operation.kind==='area_heal'){
   const bindings=(e.operation.results||[]).filter(row=>row.raw_result===1&&row.hp_observed===true&&row.target).map(row=>areaHealBinding(row.target)).filter(Boolean);
   if(window.areaHealPresentation?.observe(e.operation,healContext,bindings)){
    healContext.areaHealTargets=bindings.map(({kind,id,generation,resource})=>({kind,id,generation,resource}));
    sim.player.direction=window.areaHealPresentation.casterPose(liveWorld.player.type,avatar.current)?.direction??sim.player.direction;
   }
  }else if(e.operation.kind==='area_stun'){
   const bindings=(e.operation.results||[]).filter(row=>row.kind===4&&[1,14].includes(row.raw_result)&&row.target).map(row=>fireballBinding(row.target)).filter(binding=>binding&&!binding.dead);
   if(window.areaStunPresentation?.observe(e.operation,healContext,bindings)){
    healContext.areaStunTargets=bindings.map(({key,resource,entry_generation})=>({key,resource,entry_generation}));
    sim.player.direction=window.areaStunPresentation.casterPose(liveWorld.player.type,avatar.current)?.direction??sim.player.direction;
   }
  }else if(e.operation.kind==='owner_weaken'){
   const binding=fireballBinding(e.operation.target);
   if(window.ownerWeakenPresentation?.observe(e.operation,healContext,binding)&&binding){healContext.weakenTarget={...e.operation.target};if(liveWorld.player.type===0)sim.player.direction=window.ownerWeakenPresentation.casterPose()?.direction??sim.player.direction}
  }else if(e.operation.kind==='owner_snatcher'){
   const binding=snatcherBinding(e.operation.target);
   if(window.ownerSnatcherPresentation?.observe(e.operation,healContext,binding)&&binding){healContext.snatcherTarget={...e.operation.target};if(liveWorld.player.type===0)sim.player.direction=window.ownerSnatcherPresentation.casterPose()?.direction??sim.player.direction}
  }else if(e.operation.kind==='owner_bind'){
   const binding=fireballBinding(e.operation.target);
   if(window.ownerBindPresentation?.observe(e.operation,healContext,binding)&&binding){healContext.bindTarget={...e.operation.target};if(liveWorld.player.type===0)sim.player.direction=window.ownerBindPresentation.casterPose()?.direction??sim.player.direction}
  }else if(e.operation.kind==='monster_stun'){
   const binding=fireballBinding(e.operation.target);
   if(binding&&window.monsterStunPresentation?.observe(e.operation,healContext,binding)){healContext.stunTarget={...e.operation.target};if(liveWorld.player.type===0)sim.player.direction=window.monsterStunPresentation.casterPose()?.direction??sim.player.direction}
  }else if(e.operation.kind==='self_effect'&&e.operation.skill===28){
   window.ownerSpeedPresentation?.observe(e.operation,healContext,currentSpeedBinding());
  }else if(e.operation.kind==='self_effect'&&e.operation.skill===29){
   window.ownerHastePresentation?.observe(e.operation,healContext,currentHasteBinding());
  }else if(e.operation.kind==='self_effect'&&e.operation.skill===7){
   window.ownerShieldPresentation?.observe(e.operation,healContext,currentShieldBinding());
 }else if(selfHeal.observe(e.operation,healContext)||selfEvasion.observe(e.operation,healContext))sim.player.direction=0;
  else if(liveWorld.player.hp>0&&counter?.observe(e.operation,healContext))sim.player.direction=0;
 }
 if(fireballTarget&&e.type==='combat'&&e.source===fireballTarget.key)fireball?.cancelTargetPose();
 if(petHealTarget&&(e.type==='combat'&&e.source===`${petHealTarget.slot}:${liveWorld?.player.entity_id}`||e.type==='attack_requested'&&e.actor===petHealTarget.slot))petHeal?.cancelTargetPose();
 if(e.type==='combat'&&e.source===`3:${liveWorld?.player.entity_id}`&&e.counter_context===undefined||e.type==='entity_state'&&e.key===`3:${liveWorld?.player.entity_id}`&&e.status===1||e.type==='vitals'&&e.actor_kind===3&&e.index===10&&e.value===0)cancelSkillPose();
 if(e.type==='phase'){
  if(['offline','failed','selecting','disconnecting'].includes(e.phase))window.SkillArt?.clear();
  if(e.phase!=='online'){window.quickbarIntegration?.clear();window.minimapUI?.clear();window.worldMapUI?.clear();window.mapBGMUI?.entry(e.phase);el('login-notice').textContent='';healContext=null;healSnapshotTerminal=null;window.battleFeedback?.reset(null);selfHeal.reset(null);selfEvasion.reset(null);counter?.reset(null);petHeal?.reset(null);petHealTarget=null;fireball?.reset(null);lowFireball?.reset(null);fireballTarget=null;window.monsterStunPresentation?.reset(null);window.ownerWeakenPresentation?.reset(null);window.ownerBindPresentation?.reset(null);window.ownerSnatcherPresentation?.reset(null);window.ownerSpeedPresentation?.reset(null);window.ownerHastePresentation?.reset(null);window.ownerShieldPresentation?.reset(null);window.areaStunPresentation?.reset(null);window.areaHealPresentation?.reset(null);window.areaDamagePresentation?.reset(null);window.petTargetPresentation?.reset(null);window.petFamilyPresentation?.reset(null);window.petPositivePresentation?.reset(null);effects.active(false);avatar.clear();el('appearance-status').textContent='连接变化，等待服务器外观状态';travelGeneration++;paused=true;accumulator=0;if(e.phase==='transitioning'){liveWorld=null;remoteActors.clear()}if(liveMode)el('status').textContent='连接未就绪，已暂停移动；重新入图后替换旧状态';}
  el('live-connect').disabled=!['offline','failed'].includes(e.phase);el('character-login').disabled=!['offline','failed'].includes(e.phase);el('live-disconnect').disabled=e.phase==='offline';
  el('live-fault').disabled=e.phase!=='online';
 }else if(e.type==='ready'){effects.active(true);window.Experience?.phase('ready');
  if(typeof activeWalk!=='undefined')activeWalk?.onEntry?.();
 }
 else if((e.type==='character_color'||e.type==='inventory'||e.type==='equipment_delta'&&e.scope==='own'&&e.actor===liveWorld?.player.entity_id&&e.epoch===live.epoch)&&liveWorld){
  const epoch=live.epoch,generation=live.generation,world=liveWorld;
  const valid=()=>live.ready&&live.epoch===epoch&&live.generation===generation&&liveWorld===world;
  effects.select(world.player.appearance||0);
  const selected=avatar.select(world,valid),revision=avatar.selectionRevision;
  selected.then(()=>{if(valid()&&avatar.selectionRevision===revision)el('appearance-status').textContent=avatar.reason+(effects.reason?'；'+effects.reason:'')});
 }


 else if(e.type==='map_collision'&&liveWorld)applyMapCollision(true);
 else if(e.type==='npc_blocks'&&liveWorld){liveWorld.npc_block_centers=e.centers;nav.setNpcBlocks(e.centers)}

 window.npcUI?.event(e);window.fareUI?.event(e);window.professionUI?.event(e);window.npc300GuidanceUI?.event(e,live.generation);window.storageUI?.event(e);window.shopUI?.event(e);window.shopSaleUI?.event(e);window.equipmentUI?.event(e);window.petEquipmentUI?.event(e);window.petUnequipUI?.event(e);window.growthUI?.event(e);window.skillAllocationUI?.event(e);window.petReviveAllUI?.event(e);window.petReviveUI?.event(e);window.petSynthesisUI?.event(e);window.petReviveScrollUI?.event(e);window.petUI?.event(e);window.gameplay?.paint();
 if(e.type==='speed'){const a=[sim.player,...sim.pets].find(a=>a.serverSlot===e.slot);if(a)a.budget=a.storedBudget=e.budget;}
 if(window.ownerWeakenPresentation)currentWeakenBinding();
 if(window.ownerBindPresentation)currentBindBinding();
 if(window.ownerSnatcherPresentation)currentSnatcherBinding();
 if(window.ownerSpeedPresentation)currentSpeedBinding();
 if(window.ownerHastePresentation)currentHasteBinding();
 if(window.ownerShieldPresentation)currentShieldBinding();
 if(window.areaHealPresentation)currentAreaHealBindings();
 if(window.areaDamagePresentation)currentAreaDamageBindings();
 if(window.petTargetPresentation||window.petFamilyPresentation)currentPetTargetBindings();
 if(window.petPositivePresentation)currentPetPositiveBindings();
 if(batch.motion&&batch.dirty){requestMotionPaint();batch.dirty=false}
 }finally{
  liveEvent.paintBatch=previousPaintBatch;
  if(batch.dirty)paintActionGroup();
 }
}
live=new window.LiveConnection(hydrateLive,liveUpdate,networkStatus,liveEvent);
// Install one shared UI gate; transport retains no knowledge of individual panels.
live.beforePost=(path)=>{
 // A skill can submit its own intent only. Sibling skills must never inherit
 // a blanket endpoint exemption while another target preview/result is locked.
 const connectionPath=['/api/login','/api/logout','/api/resync','/api/fault','/api/chat/whisper','/api/chat/channel','/api/chat/contact'].includes(path)||path.startsWith('/api/characters/');
 if(!connectionPath&&!['/api/player/revive','/api/npc/close','/api/shop/close','/api/storage/close'].includes(path)&&(liveWorld?.player.status===1||window.heroRevivalUI?.busy)){
  const error=Error('角色已死亡或正在确认复活，请先处理复活状态');error.serverRejected=true;throw error;
 }
 const targetOwners=[[window.fareUI,'/api/npc/fare'],[window.professionUI,'/api/quests/profession'],[window.heroRevivalUI,'/api/player/revive'],[window.petHealUI,'/api/skill/heal-pet'],[window.ownerPetPositiveUI,'/api/skill/owner-pet-positive'],[window.ownerCleanseUI,'/api/skill/owner-cleanse'],[window.ownerSnatcherUI,'/api/skill/owner-snatcher'],[window.fireballUI,'/api/skill/fireball'],[window.monsterStunUI,'/api/skill/monster-stun'],[window.ownerWeakenUI,'/api/skill/owner-weaken'],[window.ownerBindUI,'/api/skill/owner-bind'],[window.areaStunUI,'/api/skill/area-stun'],[window.petStatItemUI,'/api/inventory/use-pet-stat'],[window.dyeItemUI,'/api/inventory/use-dye'],[window.returnScrollUI,'/api/inventory/use-return-scroll'],[window.petTargetUI,'/api/skill/pet-target'],[window.petPositiveUI,'/api/skill/pet-positive'],[window.equipmentEnchantUI,'/api/inventory/enchant'],[window.synergyUpgradeUI,'/api/inventory/synergy-upgrade']];
 if(!connectionPath&&targetOwners.some(([ui,ownPath])=>ui?.busy&&path!==ownPath)){
  const error=Error('请先确认或取消当前技能或用药选择，或同步未决结果');error.serverRejected=true;throw error;
 }
 if(window.petSynthesisUI?.busy&&!['/api/pets/synthesis/open','/api/pets/synthesis/query','/api/pets/synthesis/close','/api/pets/synthesis/execute','/api/logout','/api/resync','/api/fault','/api/chat/whisper','/api/chat/channel','/api/chat/contact'].includes(path)){
  const error=Error('请等待宠物合成操作结束或同步当前连接');error.serverRejected=true;throw error;
 }
};
// A BFCache return restores JavaScript objects, but must re-read server state.
window.addEventListener('pageshow',e=>{if(e.persisted&&liveMode)live.refresh()});
el('live-connect').onclick=async()=>{try{if(location.protocol!=='http:')throw Error('请通过本机协议网关的 HTTP 地址打开后连接');el('planner').value='native';await live.connect()}catch(e){networkStatus(e.message)}};
async function disconnectOnline(selection=null){if(await live.disconnect(selection)===false)return;window.quickbarIntegration?.clear();el('login-notice').textContent='';healContext=null;healSnapshotTerminal=null;window.battleFeedback?.reset(null);selfHeal.reset(null);selfEvasion.reset(null);counter?.reset(null);petHeal?.reset(null);petHealTarget=null;fireball?.reset(null);lowFireball?.reset(null);fireballTarget=null;window.monsterStunPresentation?.reset(null);window.ownerWeakenPresentation?.reset(null);window.ownerBindPresentation?.reset(null);window.ownerSnatcherPresentation?.reset(null);window.ownerSpeedPresentation?.reset(null);window.ownerHastePresentation?.reset(null);window.ownerShieldPresentation?.reset(null);window.areaStunPresentation?.reset(null);window.areaHealPresentation?.reset(null);window.areaDamagePresentation?.reset(null);window.petTargetPresentation?.reset(null);window.petFamilyPresentation?.reset(null);window.petPositivePresentation?.reset(null);liveUI(false);window.Experience?.phase('offline');liveWorld=null;nav.clearCollision();nav.setNpcBlocks([]);meta=mapMetadata(data);window.gameplay?.clear();window.heroRevivalUI?.clear();window.npcUI?.clear();window.fareUI?.clear();window.professionUI?.clear();window.shopUI?.clear();window.storageUI?.clear();window.shopSaleUI?.clear();window.equipmentUI?.clear();window.petEquipmentUI?.clear();window.petUnequipUI?.clear();window.growthUI?.clear();window.skillAllocationUI?.clear();window.skillLearningUI?.clear();window.questActionUI?.clear();window.selfEvasionUI?.clear();window.petHealUI?.clear();window.ownerPetPositiveUI?.clear();window.ownerCleanseUI?.clear();window.ownerSnatcherUI?.clear();window.fireballUI?.clear();window.monsterStunUI?.clear();window.ownerWeakenUI?.clear();window.ownerBindUI?.clear();window.areaStunUI?.clear();window.areaHealUI?.clear();window.areaDamageUI?.clear();window.gameplay?.suspendForest();window.petReviveAllUI?.clear();window.petReviveUI?.clear();window.petSynthesisUI?.clear();window.petReviveScrollUI?.clear();window.inventoryTransferUI?.clear();window.inventoryDragUI?.clear();window.petStatItemUI?.clear();window.dyeItemUI?.clear();window.returnScrollUI?.clear();window.petTargetUI?.clear();window.petPositiveUI?.clear();window.equipmentEnchantUI?.clear();window.synergyUpgradeUI?.clear();window.petUI?.clear();window.starterRewardUI?.clear();window.minimapUI?.clear();window.worldMapUI?.clear();window.mapBGMUI?.clear();window.chatUI?.clear();window.socialUI?.clear();paused=false;reset();el('session-status').textContent='';el('live-fault').disabled=true;networkStatus('已退出在线预览并释放独立游戏会话')}
el('live-disconnect').onclick=()=>disconnectOnline().catch(e=>networkStatus('下线尚未确认：'+e.message));
window.characterSelectionUI=new window.CharacterSelectionUI({container:el('character-selection'),
 onSelect:body=>{if(body.epoch!==live.epoch||live.ready)throw Error('角色列表已变化，请刷新状态');return live.post('/api/characters/select',body)},
 onCancel:disconnectOnline});
window.characterCreationUI=new window.CharacterCreationUI({container:el('character-creation'),
 onTemplates:body=>{if(body.epoch!==live.epoch||live.ready)throw Error('角色列表已变化，请同步当前连接');return live.post('/api/characters/templates',body)},
 onCreate:body=>{if(body.epoch!==live.epoch||live.ready)throw Error('角色列表已变化，请同步当前连接');return live.post('/api/characters/create',body)}});
el('character-login').onclick=async()=>{
 try{
  if(location.protocol!=='http:')throw Error('请通过本机协议网关的 HTTP 地址打开后连接');
  el('character-login').disabled=true;el('live-connect').disabled=true;
  el('planner').value='native';await live.connect({selectCharacter:true});
 }catch(e){networkStatus(e.message);el('character-login').disabled=live.ready;el('live-connect').disabled=live.ready}
};
el('live-refresh').onclick=()=>live.attach().catch(e=>networkStatus('同步尚未完成：'+e.message));
el('live-fault').onclick=()=>live.fault().catch(e=>networkStatus(e.message));
function requireRewardIdle(){if(window.petSynthesisUI?.busy)throw Error('请等待宠物合成操作结束');if((window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy))throw Error('请先结束当前角色或技能操作');if((window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy))throw Error('请等待装备结果同步');if(window.shopSaleUI?.busy)throw Error('请等待出售结果同步');if(window.starterRewardUI?.busy)throw Error('请先取消奖励预览或等待奖励状态同步')}
async function talkToTeleporter(){requireRewardIdle();return live.post('/api/teleporter',{choice:1,epoch:live.epoch})}
el('live-talk').onclick=()=>talkToTeleporter().catch(e=>networkStatus(e.message));
// One bounded walker shared by the original travel buttons and daily exits.
// This is a local observation limit, independent of HTTP/ACK and animation time.
const WALK_FRAME_LIMIT_MS=5000;
const blockedWalkMessage='当前格暂不可通行，本段未发送移动。请核对位置，等地图状态同步后再规划。';
let walkFrameAt=null,walkViewRevision=0,activeWalk=null,legacyTravelId=0;
const walkHiddenMessage='页面已隐藏，后续移动计划已取消；已发送的移动段仍由服务器完成。返回页面后请核对位置并重新规划。';
const walkFrameMessage=gap=>`画面更新中断${Number.isFinite(gap)?`（距上次画面更新 ${Math.ceil(gap)} ms）`:''}，后续移动计划已取消；已发送的移动段仍由服务器完成。画面恢复后请核对位置并重新规划。`;
function cancelWalkForView(message){
 walkViewRevision++;
 if(activeWalk&&!activeWalk.cancelled){activeWalk.cancelled=message;activeWalk.onCancel?.(message)}
}
function walkVisibilityChanged(){if(document.hidden){walkFrameAt=null;cancelWalkForView(walkHiddenMessage)}}
function recordWalkFrame(){
 const now=performance.now();
 if(walkFrameAt!==null&&now-walkFrameAt>WALK_FRAME_LIMIT_MS)cancelWalkForView(walkFrameMessage(now-walkFrameAt));
 walkFrameAt=document.hidden?null:now;
}
function checkWalkView(){
 const gap=walkFrameAt===null?null:performance.now()-walkFrameAt;
 const message=document.hidden?walkHiddenMessage:gap===null||gap>WALK_FRAME_LIMIT_MS?walkFrameMessage(gap):null;
 if(message){cancelWalkForView(message);throw Error(message)}
}
// Wake only the old map's exit check. The normal observer still verifies
// identity, cancellation, collisions and motion before releasing the route.
function waitForWalkTick(walk,epoch){
 return new Promise(resolve=>{
  const finish=()=>{walk.onEntry=null;resolve()};
  const timer=setTimeout(finish,100);
  walk.onEntry=()=>{
   if(!live.ready||live.epoch===epoch||walk.exitToken===undefined)return;
   clearTimeout(timer);finish();
  };
 });
}
async function walkBoundedDestination({chooseNext,arrived,onStep,onCancel,maxSegments=64,maxMs=600000,allowTransition=false,waitForExit=null,validatePlan=null,observeSegment=null,guard=()=>true}){
 const token=++travelGeneration,epoch=live.epoch,world=liveWorld,started=performance.now();
 const walk={token,onCancel,cancelled:null};activeWalk=walk;
 const visits=new Map();
 const changed=()=>!live.ready||live.epoch!==epoch||liveWorld!==world;
 const checkView=()=>{if(walk.cancelled)throw Error(walk.cancelled);if(token!==travelGeneration)throw Error('步行已停止；后续移动计划已取消，已发送的移动段仍由服务器完成。');checkWalkView()};
 const check=(boundary=false)=>{checkView();requireRewardIdle();if(!guard(boundary))throw Error('角色、队伍或地图通行状态变化，请重新规划。')};
 try{
 for(let step=0;step<maxSegments;step++){
  checkView();
  if(changed()){if(allowTransition)return 'connection-changed';throw Error('连接或地图已变化，自动步行停止')}
  checkView();requireRewardIdle();if(performance.now()-started>maxMs)throw Error('本次导航已到时间上限，请核对位置后重新规划。');
  if(live.pending.size||live.movingPost||[sim.player,...sim.pets].some(a=>a.action||a.route.length||a.segment))throw Error('请等待当前移动或战斗结束。');
  check(true);if(arrived())return 'arrived';
  const position=JSON.stringify(sim.player.cell),seen=(visits.get(position)||0)+1;visits.set(position,seen);
  if(seen>=3)throw Error('路线重复经过同一位置，自动步行已停止；请重新规划或手动调整位置。');
  const next=chooseNext();
  if(next?.status==='at-exit'&&waitForExit)return await waitForExit(walk);
  if(next?.status==='no-route'&&next.reason==='blocked-origin')throw Error(blockedWalkMessage);
  if(!next||next.status!=='ok')throw Error('暂无安全下一段；未发送移动，可重新规划或手动调整位置。');
  check();const plan=command(next.goal,next.options||{route:'native',maxSteps:8,maxNativeSteps:9},null,r=>{check();return !validatePlan||validatePlan(next,r)}),movement=activePartyMove;
  if(plan.status!=='ok')throw Error('本段路径或操作条件已变化，自动步行已停止。');
  const completion=observeSegment?.(next,movement);
  // Only this observer can verify a segment across collision revisions.
  // Its terminal message belongs to the route, not the manual move HUD.
  if(completion)movement.observedByRoute=true;
  onStep?.(step+1);const end=performance.now()+15000;
  while(true){
   if(waitForExit&&allowTransition)await waitForWalkTick(walk,epoch);
   else await new Promise(r=>setTimeout(r,100));
   // A phase change also cancels local movement. Report the transition
   // without treating it as a player's stop or carrying a step across maps.
   if(allowTransition&&changed()&&!walk.cancelled)return waitForExit?await waitForExit(walk):'connection-changed';
   checkView();
   if(changed())throw Error('连接或地图已变化，自动步行停止');
   check();const progress=completion?completion():moveProgress(movement);
   if(progress==='reached')break;
   if(['stalled','invalidated','rejected'].includes(progress)){
    if(progress==='invalidated'&&live.motion?.get(0)?.position_requires_resync)
     throw Error('战后位置尚待核对，步行已停止。请先重新入图核对位置，再规划路线。');
    throw Error('本段未到目标或状态已变化，自动步行停止。');
   }
   if(performance.now()>end)throw Error('等待移动结果超时；不会重发，请同步并核对当前位置。');
  }
 }
 checkView();
 if(arrived())return 'arrived';
 if(waitForExit){
  check(true);
  if(chooseNext()?.status==='at-exit')return await waitForExit(walk);
 }
 throw Error('本次导航已到步数上限，请核对位置后重新规划。');
 }finally{if(activeWalk===walk)activeWalk=null}
}
async function travelToTeleporter(coast=false){
 const id=++legacyTravelId,status=message=>{if(id===legacyTravelId)el('travel-status').textContent=message};
 try{
 requireRewardIdle();
 if(!live.ready||data.map!==(coast?'111':'057'))throw Error('请先进入出发地图');
 const goal={x:209,y:120};
 const path=coast?{
  chooseNext:()=>({status:'ok',goal,options:{route:'astar',maxSteps:8,maxNativeSteps:9}}),
  arrived:()=>N.same(sim.player.cell,goal)
 }:checkedDailyPath(window.DailyRoute.edge('057','teleporter'));
 const token=travelGeneration+1,viewRevision=walkViewRevision;
 const result=await walkBoundedDestination({...path,maxSegments:150,allowTransition:coast,
  onCancel:status,onStep:()=>status(coast?'正在步行到象牙海岸出口；点击地图可取消。':'正在步行到瞬移能手；点击地图可取消。')});
 if(id!==legacyTravelId||token!==travelGeneration||viewRevision!==walkViewRevision)throw Error('后续移动计划已取消；已发送的移动段仍由服务器完成，请核对位置后重新规划。');
 checkWalkView();
 if(coast){status(result==='arrived'?'已走入出口，等待服务器切图。':'连接或地图已变化，步行停止；请核对当前位置。');return}
 if(!path.guard(true)||!path.arrived())throw Error('传送点附近状态已变化，请核对当前位置。');
 status('已到传送点，正在读取真实 NPC 对话。');await talkToTeleporter();
 }catch(error){status(error.message);throw error}
}
let dailyWalking=false,dailyWalkId=0,dailyPaintKey='',dailyMap=null;
function dailyFrame(){return {live,world:liveWorld,data,nav,sim,collision:live.collision?.current}}
// A second gate is a choice for this hop only, never a global route preference.
let dailyGateChoice=null,dailyPreviewMarker=null;
function clearDailyPreview(){
 if(dailyPreviewMarker&&marker===dailyPreviewMarker)marker=null;
 dailyPreviewMarker=null;
}
function gateCurrent(map,destination){
 const c=dailyGateChoice;
 return !!c&&live.ready&&c.world===liveWorld&&c.epoch===live.epoch&&c.generation===live.generation&&
  c.entry===live.entryGeneration&&c.map===map&&c.destination===destination;
}
function alternateGate(map,destination){
 return gateCurrent(map,destination)&&dailyGateChoice.alternate;
}
window.dailyRouteAlternate=alternateGate;
function dailyEdge(){
 const map=liveWorld?.map,id=el('daily-destination').value;
 return window.DailyRoute?.edge(map,id,alternateGate(map,id));
}
function paintGateOptions(edge){
 const gate=el('daily-gate'),routes=window.DailyRoute;
 const paired=live.ready&&edge&&!edge.kind&&routes.edge(edge.from,edge.destination,true)?.alternate;
 gate.hidden=!paired;gate.disabled=!paired||dailyWalking;
 if(!paired){dailyGateChoice=null;gate.value='main';return}
 const pins=routes.markers(edge.from);
 const label=alternate=>{
  const i=pins.findIndex(m=>m.to===edge.to&&!!m.alternate===alternate);
  return (alternate?'备选':'常用')+' · 小图 '+(i+1)+'（'+pins[i].x+'，'+pins[i].y+'）';
 };
 el('daily-gate-main').textContent=label(false);
 el('daily-gate-other').textContent=label(true);
 gate.value=edge.alternate?'other':'main';
 dailyGateChoice={world:liveWorld,epoch:live.epoch,generation:live.generation,entry:live.entryGeneration,
  map:edge.from,destination:edge.destination,alternate:!!edge.alternate};
}
// Only a local landmark has an arrival prompt. Earlier maps share the same
// destination but must still guide the player to the current map's exit.
function treeRouteHint(edge){
 return edge?.kind==='supply'&&edge.destination==='tree'?
  (window.npcUI?.treeRouteHint?.(liveWorld)??'请等待当前地图和任务日志同步。'):'';
}
function dailyRouteText(edge){
 const label=edge.kind&&window.DailyRoute.landmarkLabel(edge.from,edge.destination);
 const steps=edge.kind?[]:window.DailyRoute.itinerary(edge.from,edge.destination);
 const risk=edge.to==='131'?'危险！峡谷入口附近有高等级怪物，可能遭到围攻。阵亡可能损失经验。':
  edge.to==='035'?'白色荒野可能遇袭。毒骨龙基础等级 93，请先检查生命和补给。':
  edge.from==='031'||steps.includes('031')?'危险！鲁狄斯南部可能遭到围攻，阵亡可能损失经验。请先核对生命、补给和返程。':
  edge.from==='086'&&edge.to==='085'?'留意地下6层的变异肥肥，返回5层还可能遇到暗恶灵。请先核对生命和补给。':
  edge.to==='085'?'危险！地下5层落点可能立即遭暗恶灵围攻。请先核对生命和补给。':
  edge.to==='086'?'地下6层有变异肥肥，基础等级 58。请检查生命与返程补给。':
  edge.to==='087'||edge.from==='087'?'地下7层有巨灵恶魔，基础等级 65。请检查生命与返程补给。':
  edge.from==='085'||steps.includes('085')?'地下5层可能遭暗恶灵围攻。请先核对生命和补给。':'';
 if(edge.kind==='meeting')return {
  button:'步行到会合点',target:'交易会合点',
  hint:'网页端约定的城内地标。双方可分别步行到此，不会自动发起交易。',
  arrival:'已到交易会合点。双方停稳后，右键核对姓名再选择交换。若仍提示距离过远，双方可退出重登核位。'
 };
 if(edge.kind==='supply'){
  if(edge.destination==='tree')return {
   button:'步行到神树',target:'神树附近',
   hint:'步行到神树附近。'+(treeRouteHint(edge)||'按当前任务进度查看可用对话。'),
   arrival:'已到神树附近。请核对当前任务进度和对话条件。'
  };
  if(edge.destination==='priest-057')return {
   button:'步行到蓝祭祀',target:'蓝祭祀附近',
   hint:'只看蓝祭祀的等级菜单。不会接任务或交宠。',
   arrival:'已到蓝祭祀附近。请在下方选择「蓝祭祀」并对话，只看等级菜单。'
  };
  if(label&&['pet-original-057','pet-level-057'].includes(edge.destination)){
   const name=label.split('（')[0],mode=edge.destination==='pet-original-057'?'原级':'升降';
   return {
    button:'步行到'+name,target:name+'附近',
    hint:name+'提供'+mode+'兑换说明，需达到 150 级。此处只查资格，不会交宠或扣款。',
    arrival:'已到'+name+'附近。请在下方选择「'+name+'」并对话，只查资格。'
   };
  }
  if(label==='莫纳斯'&&edge.destination==='monas-'+edge.from){
   const target=edge.from==='111'?'马吉利塔':'其他城镇';
   return {button:'步行到莫纳斯',target:'莫纳斯附近',
    hint:'在本城步行到莫纳斯附近。传送至'+target+'每程需普通传送戒指及 500 GP，另行确认。',
    arrival:'已到标记附近。请与莫纳斯对话，选择目的城镇查看费用。'};
  }
  if(label==='体验道具'&&edge.destination==='trial-'+edge.from){
   const limit=edge.from==='057'?'领取前需另行确认。':'此处只可查看分类。';
   return {button:'步行到体验道具',target:'体验道具附近',
    hint:'到达后从附近人物选择「体验道具」。'+limit,
    arrival:'已到标记附近。请核对当前可见的「体验道具」并对话。'+limit};
  }
  if(label&&['trial-guard','canyon-guide','cavern-keeper'].includes(edge.destination)){
   const name=label.split('（')[0];
   const service=edge.destination==='canyon-guide'?'目的地':'通行条件';
   return {
    button:'步行到'+name,target:name+'附近',
    hint:risk+'到达后可与'+name+'对话，仅查看'+service+'，不能在此传送。',
    arrival:'已到'+name+'附近。选择当前可见的'+name+'对话，仅查看'+service+'。'
   };
  }
  if(['beheru-helper','rudis-helper'].includes(edge.destination))return {
   button:'步行到合成助手',target:label+'附近',
   hint:'到达后可在系统菜单选择宠物复活服务或宠物合成，查看条件和费用。',
   arrival:'已到合成助手附近。请在系统菜单选择复活或合成，再核对宠物和费用。'
  };
  if(/^(beheru|rudis)-(weapon|armor|jewel)$/.test(edge.destination))return {
   button:'步行到'+label,target:label+'附近',
   hint:'到达后打开商店，选择对应的装备商人。',
   arrival:'已到'+label+'附近。请在商店中核对商人和穿戴限制。'
  };
  if(['warehouse','beheru-warehouse','rudis-warehouse'].includes(edge.destination))return {
   button:'步行到仓库',target:'仓库管理员附近',
   hint:'到达后打开仓库，选择附近的仓库管理员。',
   arrival:'已到仓库附近。若位置仍待确认，请先核对位置，再打开仓库。'
  };
  if(['bumai-shop','migrita-shop','hells-shop','beheru-shop','rudis-shop'].includes(edge.destination))return {
   button:'步行到'+label,target:label+'附近',
   hint:'到达后打开商店，向当地杂货商人查看商品和价格。',
   arrival:'已到杂货商人附近。请在商店中选择当前商人。'
  };
  if(edge.destination==='synthesis')return {
   button:'步行到合成师',target:'宠物合成师附近',
   hint:'前往宠物合成师附近。到达后可查询合成条件，不会自动消耗宠物。',
   arrival:'已到合成师附近。请在宠物合成面板选择当前合成师，查询配方和费用。'
  };
  if(label&&edge.destination!=='supply')return {
   button:'步行到'+label,target:label+'附近',
   hint:risk+'步行到'+label+'附近，按当前任务进度查看可用对话。',
   arrival:'已到'+label+'附近。请在下方选择当前可见的 NPC 并对话。'
  };
  return {
   button:'步行到补给点',target:'普通道具商人附近',
   hint:'前往普通道具商人附近；到达后请在商店面板选择当前商人查看商品。',
   arrival:'已到补给点附近。请在商店面板选择当前可见的普通道具商人查看商品。'
  };
 }
 if(edge.destination==='wetland'&&edge.kind==='practice')return {
  button:'步行到练级点',target:'湿地南侧',
  hint:'前往湿地南侧。请检查队员血量和药水。',
  arrival:'已到湿地南侧。请查看附近怪物并选择战斗目标。'
 };
 if(edge.kind==='practice'&&label&&edge.destination!=='practice'&&edge.destination!=='chinchilla')return {
  button:'步行到活动区',target:label,
  hint:'前往'+label+'。怪物位置和掉落以现场为准。',
  arrival:'已到'+label+'附近。请查看附近怪物，手动选择目标。'
 };
 if(edge.kind==='practice')return {
  button:'步行到练级点',target:'草原练级点',
  hint:edge.destination==='chinchilla'?'前往草原西南侧。到达后从附近怪物中寻找龙猫。':'前往草原南侧练级点；怪物出现与位置以现场为准，请确认参战成员和补给。',
  arrival:'已到草原练级点附近。请召唤并选择参战宠物，再从当前怪物中选择目标；导航不会自动攻击或拾取。'
 };
 const next=regionName(edge.to);
 const path=steps.map(regionName);
 let landing='';
 if(window.DailyRoute.edge(edge.from,edge.destination,true)?.alternate){
  const [left,right,top,bottom]=edge.arrival;
  landing=(edge.alternate?'备选出口尚未实走。':'')+
   `预计落点横坐标 ${left}–${right}，纵坐标 ${top}–${bottom}。`;
 }
 return {
  button:'步行到本图出口',target:next.endsWith('入口')?next:next+'出口',
  hint:risk+landing+`${path.join(' → ')}。每次只走到本图出口，切图后请再次选择继续。`,
  arrival:'本次步行结束，请核对当前位置。'
 };
}
function dailyRouteUnavailable(destination){
 if(destination==='meet-057')return '交易会合点在马吉利塔，请先回城。';
 if(['monas-057','monas-059','monas-060','monas-063','monas-067'].includes(destination))return '只能在指定城市内步行到这位莫纳斯。请先核对当前城市。';
 if(destination==='synthesis')return '合成师在马吉利塔，请先选择返回城镇。';
 if(destination==='supply')return '补给点在马吉利塔，请先选择返回城镇。';
 if(liveWorld?.map===destination)return '已到达所选地图。';
 if(['111','112','113','114','forest-guide','bumai-shop','friendship'].includes(destination))return '无法直接步行到布迈。可先到马吉利塔，向瞬移能手询问传送。';
 return '当前没有通往该目的地的步行路线。';
}
function paintDailyRoute(){
 const edge=dailyEdge(),ready=live.ready&&!!edge,key=JSON.stringify([live.ready,liveWorld?.map,el('daily-destination').value,
  live.epoch,live.generation,live.entryGeneration,dailyWalking,edge?.alternate,treeRouteHint(edge)]);
 if(key===dailyPaintKey&&(!dailyGateChoice||dailyGateChoice.world===liveWorld))return;dailyPaintKey=key;
 clearDailyPreview();
 paintGateOptions(edge);
 if(live.ready&&liveWorld?.map){
  if(dailyMap&&dailyMap!==liveWorld.map&&!dailyWalking){
   el('daily-route-status').textContent='已切换地图。请按当前位置重新选择路线。';
   el('travel-status').textContent='';
  }
  dailyMap=liveWorld.map;
 }
 el('daily-route-start').disabled=!ready||dailyWalking;el('daily-route-preview').disabled=!ready||dailyWalking;el('daily-route-stop').disabled=!dailyWalking;el('daily-destination').disabled=dailyWalking;
 window.npcUI?.setWalking?.(dailyWalking);
 const route=edge&&dailyRouteText(edge);
 el('daily-route-start').textContent=route?.button||'步行到本图出口';
 el('daily-route-next').textContent=!live.ready?'进入游戏后显示日常路线。':route?.hint||dailyRouteUnavailable(el('daily-destination').value);
}
function dailyIdle(allowOwnMovement=false){return (!live.movementUncertain||allowOwnMovement&&!!live.movingPost)&&!window.gameplay?.busy&&!window.gameplay?.attackFlight&&!window.gameplay?.attackUncertain&&!liveWorld?.combat?.target}
// The route identity spans segments; collision identity belongs to one segment.
// Valid newer projections can be observed while waiting, never used to send.
// Only the daily completion observer can finish a collision-invalidated segment.
function dailyRouteGuard(){
 const world=liveWorld,epoch=live.epoch,generation=live.generation,simulation=sim,navigation=nav,mapData=data;
 let collision=live.collision?.current;
 const projection=collision?.projection,entry=projection?.entry_generation,ownerRevision=live.ownerRevision;
 const player=world?.player,identity=JSON.stringify([player?.entity_id,player?.type,player?.name]);
 const slots=JSON.stringify(live.slots),members=[sim.player,...sim.pets].map(actor=>({actor,slot:actor.serverSlot,generation:actor.generation,
  pet:actor.serverSlot?JSON.stringify([live.ownerPets?.['0:'+(actor.serverSlot-1)]?.generation,live.ownerPets?.['0:'+(actor.serverSlot-1)]?.variant,live.ownerPets?.['0:'+(actor.serverSlot-1)]?.resource]):null}));
 return boundary=>{
  const recovered=live.ownerRevision>ownerRevision&&live.ownerRevision===world.pet_roster_revision&&
   Number.isSafeInteger(live.recoverySince)&&live.recoverySince<=ownerRevision;
  if(!dailyIdle(!boundary)||!live.ready||liveWorld!==world||live.epoch!==epoch||live.generation!==generation||sim!==simulation||nav!==navigation||data!==mapData||
     world?.player!==player||JSON.stringify([player?.entity_id,player?.type,player?.name])!==identity||(!recovered&&live.ownerRevision!==ownerRevision)||JSON.stringify(live.slots)!==slots||
     members.length!==sim.pets.length+1||members.some(m=>![sim.player,...sim.pets].includes(m.actor)||m.actor.serverSlot!==m.slot||m.actor.generation!==m.generation||
      m.slot&&JSON.stringify([live.ownerPets?.['0:'+(m.slot-1)]?.generation,live.ownerPets?.['0:'+(m.slot-1)]?.variant,live.ownerPets?.['0:'+(m.slot-1)]?.resource])!==m.pet))return false;
  const next=live.collision?.current,p=next?.projection;
  if(live.collision?.status!=='active'||!p||!projection||!Number.isSafeInteger(entry)||entry<1||world.map!==projection.map||data.map!==projection.map||
     p.epoch!==epoch||p.entry_generation!==entry||p.status!=='active'||!Number.isSafeInteger(p.revision)||p.revision<0||
     ['schema','map','map_sha256','width','height','profile','scope','complete'].some(k=>p[k]!==projection[k]))return false;
  if(next===collision)return true;
  if(p.revision<=collision.projection.revision||!nav.collisionActive||!(next.flags instanceof Uint8Array)||next.flags.length!==65536||
     !(next.metadata instanceof Uint8Array)||next.metadata.length!==131072||!next.flags.every((v,i)=>nav.flags[i]===v))return false;
  // The store decoded this projection; next-segment plan/arrived revalidate
  // its full profile/bytes. No old checked plan is reused against these bytes.
  collision=next;return true;
 };
}
// Daily-only observation. Never mutates/replaces the shared movement contract.
function dailyMovementObserver(checked,move){
 const post=live.movingPost,token=travelGeneration,collision=live.collision?.current;
 const plan=move?.plan,signature=JSON.stringify(plan),wait=move?.transportWait;
 const proof=liveWorld?.owner_motion_eligibility,proofGeneration=proof?.generation;
 const rows=plan?.actors,expected=JSON.stringify(rows),baseline=move?.revisions;
 const integer=n=>Number.isSafeInteger(n)&&n>=0,same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const prepared=move&&post&&post.path==='/api/move'&&post.pending===wait&&live.pending===wait&&
  post.epoch===live.epoch&&post.generation===live.generation&&same(post.data?.actors,rows)&&
  Array.isArray(rows)&&rows.length>0&&rows.some(a=>a.slot===0)&&integer(proofGeneration)&&
  rows.every(a=>integer(baseline?.get(a.slot)));
 const before=new Map((rows||[]).map(row=>{const a=[sim.player,...sim.pets].find(a=>a.serverSlot===row.slot);return [row.slot,{target:JSON.stringify(live.motion.get(row.slot)?.target),local:JSON.stringify(a?.target),raw:JSON.stringify(live.motion.get(row.slot)),entrySeed:row.slot===0&&row.generation===0&&baseline?.get(0)===0&&live.motion.get(0)?.motion_revision===undefined&&checked.context?.actors?.some(v=>v.actor===a&&v.motion===live.motion.get(0))}]}));
 let collisionChanged=false;
 return ()=>{
  collisionChanged ||= live.collision?.current!==collision;
  if(!collisionChanged)return moveProgress(move);
  if(!prepared||activePartyMove!==move||travelGeneration!==token||move.plan!==plan||JSON.stringify(plan)!==signature||
     JSON.stringify(post.data?.actors)!==expected||live.pending!==wait||post.pending!==wait||
     post.epoch!==live.epoch||post.generation!==live.generation)return 'invalidated';
  if(move.error)return 'rejected';
  if(live.movementUncertain&&live.movingPost!==post)return 'invalidated';
  // A collision update may reproject this exact animation, but provides no
  // evidence that our request was written or that any actor received it.
  if(live.movingPost&&live.movingPost!==post)return 'invalidated';
  const ownerProof=liveWorld?.owner_motion_eligibility;
  if(!integer(ownerProof?.generation)||ownerProof.generation<proofGeneration||ownerProof.generation>proofGeneration+1||
     ownerProof.generation>proofGeneration&&ownerProof.kind!=='move')return 'invalidated';
  for(const row of rows){
   const m=live.motion.get(row.slot),a=[sim.player,...sim.pets].find(a=>a.serverSlot===row.slot);
   const revision=m?.motion_revision===undefined&&before.get(row.slot).entrySeed&&JSON.stringify(m)===before.get(row.slot).raw?0:m?.motion_revision;
   if(!m||!a||m.generation!==row.generation||a.generation!==row.generation||!integer(revision)||
      revision<baseline.get(row.slot)||![0,1].includes(a.action))return 'invalidated';
   if(revision===baseline.get(row.slot)&&(JSON.stringify(m.target)!==before.get(row.slot).target||JSON.stringify(a.target)!==before.get(row.slot).local||a.action||a.route.length||a.segment))return 'invalidated';
   if(m.motion_revision>baseline.get(row.slot)&&(!same(m.target,row.target)||integer(post.requestId)&&m.request_id!==post.requestId))return 'invalidated';
   if(m.motion_revision>baseline.get(row.slot)&&!same([a.target.x,a.target.y],row.target))return 'invalidated';
  }
  if(!move.sent||live.movingPost===post||live.movementUncertain||wait.size||!integer(post.requestId))return 'pending';
  // Require a fresh attributed 75/76 for EVERY participating actor. An unchanged
  // target may receive no new broadcast: absence remains pending, never success.
  for(const row of rows){
   const m=live.motion.get(row.slot),a=[sim.player,...sim.pets].find(a=>a.serverSlot===row.slot);
   if(m.motion_revision<=baseline.get(row.slot)||m.request_id!==post.requestId||a.motionRevision!==m.motion_revision)return 'pending';
  }
  const owner=rows.find(a=>a.slot===0),motion=live.motion.get(0);
  if(ownerProof.epoch!==live.epoch||ownerProof.entry_generation!==checked.context.entry_generation||ownerProof.generation!==proofGeneration+1||
     ownerProof.kind!=='move'||ownerProof.confirmed!==true||!same(ownerProof.target,owner.target)||ownerProof.motion_revision!==motion.motion_revision||
     motion.position_valid!==true||motion.position_requires_resync)return 'invalidated';
  if(sim.updates.length)return 'pending';
  return N.partyMoveProgress(plan,[sim.player,...sim.pets]);
 };
}
// An exit is a one-way stop for this walk. Observe the existing snapshot
// stream only, including transitions that start before the last movement tick.
const DAILY_EXIT_WAIT_MS=3000;
const dailyExitPending='已到出口，正在等待服务器切图。不会重复发送移动。';
function dailyExitObserver(edge,id,guard){
 if(edge.kind)return null;
 const world=liveWorld,epoch=live.epoch,generation=live.generation,entry=live.collision?.current?.projection.entry_generation;
 const name=world.player?.name,type=world.player?.type;
 return async walk=>{
  const end=performance.now()+DAILY_EXIT_WAIT_MS;
  let shown=false;
  while(true){
   if(walk.cancelled)throw Error(walk.cancelled);
   if(id!==dailyWalkId||travelGeneration!==(walk.exitToken??walk.token))throw Error('步行已停止，未继续导航。');
   checkWalkView();
   if(live.generation!==generation)return 'connection-changed';
   if(live.ready&&live.epoch===epoch&&liveWorld===world){
    requireRewardIdle();
    if(!guard(true)||!window.DailyRoute.atExit(dailyFrame(),edge))
     throw Error('出口位置或通行状态已变化，请核对当前位置。');
   }else{
    if(live.epoch!==epoch+1)return 'connection-changed';
    if(live.ready){
     const p=live.collision?.current?.projection,proof=liveWorld?.owner_motion_eligibility;
     const entered=liveWorld!==world&&liveWorld?.map===edge.to&&data.map===edge.to&&liveWorld.player?.name===name&&liveWorld.player?.type===type&&
      live.entryGeneration===entry+1&&live.collision?.status==='active'&&p?.status==='active'&&p.map===edge.to&&p.epoch===live.epoch&&
      p.entry_generation===live.entryGeneration&&proof?.epoch===live.epoch&&proof.entry_generation===live.entryGeneration&&
      dailyIdle()&&!live.pending.size&&!live.movingPost;
     if(!entered)return 'connection-changed';
     if(!window.DailyRoute.edge(edge.from,edge.destination,true)?.alternate)return 'entered-map';
     // Use the new server entry cell. The old marker and actor animation
     // cannot distinguish two doors leading to the same map.
     return window.DailyRoute.landingMatches(edge,liveWorld.map,liveWorld.player.cell)?'entered-gate':'landing-unknown';
    }
    if(!['transitioning','online'].includes(characterSelectionPhase))return 'connection-changed';
   }
   if(!shown){
    shown=true;
    el('daily-route-status').textContent=dailyExitPending;
    window.paintWalkWait?.(dailyExitPending);
   }
   if(performance.now()>=end)return 'waiting-map';
   await waitForWalkTick(walk,epoch);
  }
 };
}
function previewDailyRoute(){
 clearDailyPreview();
 travelGeneration++;const edge=dailyEdge();if(!edge||!dailyIdle()){el('daily-route-status').textContent=live.movementUncertain?live.movementRecoveryMessage():'请结束当前操作并等待结果，再查看路线。';return}
 const checked=window.DailyRoute.plan(dailyFrame(),edge);
 if(checked.status==='at-exit'){
  el('daily-route-status').textContent=window.DailyRoute.atExit(dailyFrame(),edge)?dailyExitPending:'出口位置尚未确认，请核对当前状态。';return
 }
 if(['at-service','at-practice','at-meeting'].includes(checked.status)){el('daily-route-status').textContent=dailyRouteText(edge).arrival;return}
 if(checked.status==='no-route'&&checked.reason==='blocked-origin'){el('daily-route-status').textContent=blockedWalkMessage;return}
 if(checked.status!=='ok'){el('daily-route-status').textContent='暂无安全下一段；未发送移动，可手动调整位置后重新规划。';return}
 const p=N.gridToWorld(checked.goal.x,checked.goal.y);camera={x:p.x-canvas.width/2,y:p.y-canvas.height/2};followCamera=false;marker={...checked.goal,valid:true};
 dailyPreviewMarker=marker;
 el('daily-route-status').textContent='已标出下一段可通行路线。沿途可能遇袭，点击步行才出发。';
}
function checkedDailyPath(edge){
 return {
  chooseNext:()=>window.DailyRoute.plan(dailyFrame(),edge),
  arrived:()=>window.DailyRoute.arrived(dailyFrame(),edge),
  guard:dailyRouteGuard(),observeSegment:dailyMovementObserver,
  validatePlan:(checked,plan)=>window.DailyRoute.valid(dailyFrame(),checked,plan)
 };
}
async function startDailyRoute(){
 if(dailyWalking)return;const edge=dailyEdge();if(!edge)return;if(!dailyIdle()){el('daily-route-status').textContent=live.movementUncertain?live.movementRecoveryMessage():'请结束当前操作并等待结果，再开始步行。';return}
 const id=++dailyWalkId,path=checkedDailyPath(edge),route=dailyRouteText(edge);dailyWalking=true;paintDailyRoute();followCamera=true;
 try{
  const result=await walkBoundedDestination({...path,allowTransition:true,
   onCancel:message=>{if(id===dailyWalkId)el('daily-route-status').textContent=message},
   waitForExit:dailyExitObserver(edge,id,path.guard),
   onStep:step=>{el('daily-route-status').textContent=`正在前往${route.target}（第${step}段）。可停止后续导航。`;window.paintWalkStep?.(route.target,step)}});
  if(id===dailyWalkId)el('daily-route-status').textContent=result==='entered-gate'?`已进入${regionName(edge.to)}，所选出口与落点相符。本次步行结束。`:
   result==='landing-unknown'?`已进入${regionName(edge.to)}，所选出口的落点待核。已停止导航，请查看当前位置。`:
   result==='entered-map'?`已进入${worlds[edge.to]?.label||edge.to}。本次步行结束，如需继续请再次选择步行。`:
   result==='waiting-map'?'仍在等待服务器切图。请核对当前地图，不会自动续走或补发移动。':
   result==='connection-changed'?'地图或连接已变化。同步后请查看当前地图，按上方路线继续步行。':route.arrival;
 }catch(error){if(id===dailyWalkId)el('daily-route-status').textContent=error.message}
 finally{
  if(id===dailyWalkId){
   if(live.ready&&liveWorld?.map)dailyMap=liveWorld.map;
   dailyWalking=false;paintDailyRoute();window.finishWalk?.();
  }
 }
}
window.dailyRoutePaint=paintDailyRoute;
el('daily-route-start').onclick=()=>startDailyRoute();
el('daily-route-preview').onclick=()=>previewDailyRoute();
el('daily-route-stop').onclick=()=>{
 travelGeneration++;dailyWalkId++;dailyWalking=false;
 paintDailyRoute();
 el('daily-route-status').textContent='已停止后续导航；当前已发送的移动段仍由服务器完成。';
 window.finishWalk?.();
};
el('daily-gate').onchange=()=>{
 const gate=el('daily-gate'),destination=el('daily-destination').value;
 if(dailyWalking||gate.disabled||gate.hidden||!gateCurrent(liveWorld?.map,destination)||
    !['main','other'].includes(gate.value)){dailyPaintKey='';paintDailyRoute();return}
 dailyGateChoice.alternate=gate.value==='other';
 travelGeneration++;
 el('daily-route-status').textContent='已切换出口，请重新查看路线。尚未发送移动。';paintDailyRoute();
};
el('daily-destination').onchange=()=>{travelGeneration++;dailyGateChoice=null;dailyPaintKey='';el('daily-route-status').textContent='目的地已选择，请查看路线或开始步行。';paintDailyRoute()};
el('live-coast').onclick=()=>travelToTeleporter(true).catch(()=>{});
el('live-travel').onclick=()=>travelToTeleporter().catch(()=>{});

el('live-delay').onchange=async()=>{try{await live.delay(Number(el('live-delay').value));networkStatus('附加延迟仅施加到预览收到的移动更新，服务器连接保持正常')}catch(e){networkStatus(e.message)}};
el('catchup').onchange=()=>{sim.catchupEnabled=el('catchup').checked};
el('movement-budget').onchange=()=>{replay=null;sim.setBudget(Number(el('movement-budget').value));el('status').textContent='已切换像素预算 · 5 是本次读取值，其他档位用于对照'};
el('planner').onchange=reset;el('pet-delay').onchange=()=>{sim.petDelay=Number(el('pet-delay').value)};
el('map').onchange=()=>switchMap(el('map').value).catch(console.error);
const visible=(x,y,w,h)=>x+w>=camera.x&&x<=camera.x+canvas.width&&y+h>=camera.y&&y<=camera.y+canvas.height;
function diamond(p,fill,stroke){const w=N.gridToWorld(p.x,p.y),x=w.x-camera.x,y=w.y-camera.y;ctx.beginPath();ctx.moveTo(x,y-16);ctx.lineTo(x+32,y);ctx.lineTo(x,y+16);ctx.lineTo(x-32,y);ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1;ctx.stroke()}}
function line(a,color){if(!a.route.length)return;ctx.strokeStyle=color;ctx.lineWidth=2;ctx.setLineDash(a!==sim.player?[5,5]:[]);ctx.beginPath();ctx.moveTo(a.pos.x-camera.x,a.pos.y-camera.y);for(const c of a.route){const w=N.gridToWorld(c.x,c.y);ctx.lineTo(w.x-camera.x,w.y-camera.y)}ctx.stroke();ctx.setLineDash([])}
function actorDraw(a,name,image){if(name==='character'&&liveWorld){const baseAction=liveWorld.player.hp===0?5:window.gameplay?.action(`3:${liveWorld.player.entity_id}`,a.action)||a.action;if(a.action!==0||liveWorld.player.hp===0)cancelSkillPose();if(liveWorld.player.hp===0)counter?.reset(healContext);
 const lowBinding=currentLowFireballBinding();
 const lowPose=lowBinding?lowFireball?.casterPose(avatar.current):null;
 const type=liveWorld.player.type;
 const areaPose=window.areaDamagePresentation?.casterPose(type,avatar.current)||
  window.areaHealPresentation?.casterPose(type,avatar.current)||window.areaStunPresentation?.casterPose(type,avatar.current);
 const pose=areaPose||(type===0?(window.ownerShieldPresentation?.casterPose(currentShieldBinding())||window.ownerHastePresentation?.casterPose(currentHasteBinding())||window.ownerSpeedPresentation?.casterPose(currentSpeedBinding())||window.ownerSnatcherPresentation?.casterPose()||window.ownerBindPresentation?.casterPose()||window.ownerWeakenPresentation?.casterPose()||window.monsterStunPresentation?.casterPose()||lowPose||fireball?.casterPose()||petHeal?.casterPose()||counter?.pose(type,avatar.current)||selfEvasion.pose(type,avatar.current)||selfHeal.pose(type,avatar.current)||currentPetPositiveBindings().map(b=>window.petPositivePresentation?.targetPose(b)).find(Boolean)):(lowPose||counter?.pose(type,avatar.current)||selfEvasion.pose(type,avatar.current)||selfHeal.pose(type,avatar.current)));
 const action=pose?.action??baseAction;
 effects.draw(ctx,a.pos,camera,action);avatar.draw(ctx,a,camera,action,pose);for(const binding of currentPetPositiveBindings())if(binding.targetActor===a)window.petPositivePresentation?.drawTargetAfterBody(ctx,binding,camera);if(lowBinding)lowFireball?.drawCasterAfterBody(ctx,lowBinding,camera);selfHeal.draw(ctx,a.pos,camera);selfEvasion.draw(ctx,a.pos,camera);window.ownerSpeedPresentation?.drawAfterBody(ctx,currentSpeedBinding(),camera);window.ownerHastePresentation?.drawAfterBody(ctx,currentHasteBinding(),camera);window.ownerShieldPresentation?.drawAfterBody(ctx,currentShieldBinding(),camera);counter?.draw(ctx,a.pos,camera);if(el('anchors').checked)anchor(a.pos,'角色','#e7d6a0');return;}if(name==='pet'){
 const row=liveWorld?.pets?.['0:'+(a.serverSlot-1)],petBinding=currentPetTargetBindings().find(b=>b.casterActor===a),positiveBindings=currentPetPositiveBindings(),positiveBinding=positiveBindings.find(b=>b.casterActor===a),pose=(positiveBinding?window.petPositivePresentation?.casterPose(positiveBinding):null)||(petBinding?(window.petFamilyPresentation?.casterPose(petBinding)||window.petTargetPresentation?.casterPose(petBinding)):null)||(row?petHeal?.targetPose(a,row.generation,row.resource):null);
 if(window.gameplay?.pet(a,sim.pets.indexOf(a),pose)){if(row)petHeal?.drawTarget(ctx,a,camera,row.generation,row.resource);
  for(const binding of positiveBindings)if(binding.targetActor===a)window.petPositivePresentation?.drawTargetAfterBody(ctx,binding,camera);
  return}
 }const action=name==='character'&&liveWorld?window.gameplay?.action(`3:${liveWorld.player.entity_id}`,a.action):a.action;const clip=clips[name].clips.find(c=>c.action===action&&c.direction===a.direction);let t=a.elapsed%clip.duration_ms,frame=clip.steps.at(-1);for(const s of clip.steps){if(t<s.ms){frame=s;break}t-=s.ms}const x=a.pos.x-camera.x,y=a.pos.y-camera.y;ctx.drawImage(image,frame.tile%10*160,Math.floor(frame.tile/10)*160,160,160,Math.round(x-80),Math.round(y-120),160,160);if(el('anchors').checked)anchor(a.pos,name==='character'?'角色':'宠物','#e7d6a0');}
function anchor(o,label,color){const x=o.x-camera.x,y=o.y-camera.y;ctx.strokeStyle=color;ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x-10,y);ctx.lineTo(x+10,y);ctx.moveTo(x,y-5);ctx.lineTo(x,y+5);ctx.stroke();ctx.fillStyle=color;ctx.font='11px system-ui';ctx.fillText(label,x+7,y+12)}
// The ground, sprite extents and pointer coordinates use the same logical pixels.
const gameViewport=window.matchMedia?.('(min-width:981px) and (min-height:620px)');
function resizeWorld(){
 const w=gameViewport?.matches?window.innerWidth:1280,h=gameViewport?.matches?window.innerHeight:820;
 if(canvas.width===w&&canvas.height===h)return;
 if(camera){camera.x+=(canvas.width-w)/2;camera.y+=(canvas.height-h)/2}
 canvas.width=w;canvas.height=h;dragging=null;hover=null;cancelMemberMarquee();
}
window.addEventListener('resize',resizeWorld);
function render(){
 window.gameplay?.retainForest();
 window.chatUI?.syncMovement?.();
 window.socialUI?.syncMovement?.();
 reportMoveProgress();
 retainPetHeal();
 const fireBinding=retainFireball(),stunBinding=currentStunBinding(),weakenBinding=currentWeakenBinding(),bindBinding=currentBindBinding(),snatchBinding=currentSnatcherBinding(),areaStunBindings=currentAreaStunBindings(),areaHealBindings=currentAreaHealBindings(),areaDamageBindings=currentAreaDamageBindings(),petTargetBindings=currentPetTargetBindings();currentPetPositiveBindings();
 window.minimapUI?.paint({data,ground,liveMode,ready:live?.ready,epoch:live?.epoch,generation:live?.generation,
  world:liveWorld,player:sim?.player,pets:sim?.pets,collision:live?.collision?.current,
  motion:live?.movementUncertain||live?.movingPost?null:live?.motion?.get(0)});
 if(followCamera){camera.x=sim.player.pos.x-canvas.width/2;camera.y=sim.player.pos.y-canvas.height/2}
 window.Experience?.refreshHover?.(camera);
 ctx.imageSmoothingEnabled=false;
 // Keep the direct solo path. Building a second surface delays map entry.
 window.MapObjectRenderer.drawBase(ctx,ground,data,camera,window.remotePresence?.heroes?.size>0);
 const layers=[[],[],[]];
 for(const o of data.objects){if(!o.visible)continue;const t=data.textures[o.texture];if(!visible(o.x+t.dx,o.y+t.dy,t.w,t.h))continue;layers[o.category].push(o)}
 layers[2].sort((a,b)=>a.y-b.y||a.id-b.id);
 fadedObjects=[];
 function drawObject(o){const t=data.textures[o.texture],opacity=N.objectOpacity(o,t,sim.player.pos);if(opacity<1)fadedObjects.push(o.id);window.MapObjectRenderer.draw(ctx,objects,o,t,camera,opacity);if(el('anchors').checked)anchor(o,`#${o.id} · ${o.category} · Y${o.y}`,'#8be6d0')}
 for(const o of layers[2])drawObject(o);
 if(fireBinding)fireball?.draw(4,ctx,fireBinding,camera);
 for(const binding of areaStunBindings)window.areaStunPresentation?.draw(4,ctx,binding,camera);
 for(const binding of areaHealBindings)window.areaHealPresentation?.draw(4,ctx,binding,camera);
 window.areaDamagePresentation?.drawBackground(ctx,areaDamageBindings,camera);
 window.gameplay?.drawDrops();
 if(el('collision').checked){
  const corners=[[0,0],[canvas.width,0],[0,canvas.height],[canvas.width,canvas.height]].map(([x,y])=>N.worldToGrid(x+camera.x,y+camera.y));
  const x0=Math.max(0,Math.min(...corners.map(c=>c.x))-1),x1=Math.min(data.width-1,Math.max(...corners.map(c=>c.x))+1),y0=Math.max(0,Math.min(...corners.map(c=>c.y))-1),y1=Math.min(data.height-1,Math.max(...corners.map(c=>c.y))+1);
  for(let x=x0;x<=x1;x++)for(let y=y0;y<=y1;y++)diamond({x,y},nav.walkable({x,y})?'#78d9a40c':'#fb526a65','#cee4de20');
 }
 if(el('paths').checked){line(sim.player,'#8ffff0');sim.pets.forEach(a=>line(a,'#ffdb83'))}
 if(marker)diamond(marker,marker.valid?'#aaf5d322':'#ef4e5755',marker.valid?'#aaf5d3':'#ff6675');
 if(hover)diamond(hover,null,nav.walkable(hover)?'#caffed':'#ff6675');
 window.Experience?.drawParty(ctx,sim,camera,liveWorld,false);
 const queue=layers[0].map(o=>({y:o.y,id:o.id,draw:()=>drawObject(o)}));
 if(liveWorld)for(const e of Object.values(liveWorld.entities)){const p=window.gameplay?.pos(e.key);if(p&&e.kind<=3&&window.remotePresence){
  queue.push({y:p.y,id:e.key,draw:()=>window.remotePresence.drawEntity(ctx,e)});continue;
 }if(p)queue.push({y:p.y,id:e.key,draw:()=>{const binding=fireBinding?.key===e.key?fireBinding:null;const lowBinding=currentLowFireballBinding();const lowPose=lowBinding?.key===e.key?lowFireball?.targetPose(lowBinding):null;const damageBinding=areaDamageBindings.find(b=>b.key===e.key);const damagePose=damageBinding?window.areaDamagePresentation?.targetPose(damageBinding):null;window.gameplay.drawEntity(e,damagePose||lowPose||(binding?fireball?.targetPose(binding):null));if(e.kind===4)window.remotePresence?.drawTarget?.(ctx,e);if(binding)fireball?.draw(1,ctx,binding,camera);if(stunBinding?.key===e.key)window.monsterStunPresentation?.draw(1,ctx,stunBinding,camera);if(weakenBinding?.key===e.key)window.ownerWeakenPresentation?.drawTarget(ctx,weakenBinding,camera);if(bindBinding?.key===e.key)window.ownerBindPresentation?.drawTarget(ctx,bindBinding,camera);if(snatchBinding?.key===e.key)window.ownerSnatcherPresentation?.drawTargetAfterBody(ctx,snatchBinding,camera);const areaBinding=areaStunBindings.find(binding=>binding.key===e.key);if(areaBinding)window.areaStunPresentation?.draw(1,ctx,areaBinding,camera);if(lowBinding?.key===e.key)lowFireball?.drawTargetAfterBody(ctx,lowBinding,camera);if(damageBinding)window.areaDamagePresentation?.drawTargetAfterBody(ctx,damageBinding,camera);for(const b of petTargetBindings)if(b.target.key===e.key){window.petTargetPresentation?.drawTargetAfterBody(ctx,b,camera);window.petFamilyPresentation?.drawTargetAfterBody(ctx,b,camera)}}})}
 queue.push({y:sim.player.pos.y,id:'character',draw:()=>{actorDraw(sim.player,'character',character);const binding=areaHealBindings.find(b=>b.actor===sim.player);if(binding)window.areaHealPresentation?.draw(1,ctx,binding,camera);window.areaDamagePresentation?.drawCasterAfterBody(ctx,areaDamageBindings,camera)}});
 sim.pets.forEach((a,i)=>queue.push({y:a.pos.y,id:i?'pet-'+(i+1):'pet',draw:()=>{actorDraw(a,'pet',pet);const binding=areaHealBindings.find(b=>b.actor===a);if(binding)window.areaHealPresentation?.draw(1,ctx,binding,camera)}}));
 queue.sort((a,b)=>a.y-b.y);drawOrder=queue.map(o=>({id:o.id,y:o.y}));for(const o of queue)o.draw();for(const o of layers[1])drawObject(o);
 window.remotePresence?.foreground(ctx);
 window.chatUI?.paintBubbles?.(canvas,sim,camera);
 window.Experience?.drawParty(ctx,sim,camera,liveWorld,true);
 window.gameplay?.overlay();
 if(replay){
  ctx.strokeStyle='#ffffff';ctx.lineWidth=2;
  for(const a of replay.actors){const samples=a.samples;let p=a.initial.world;for(const sample of samples){if(sample.ms>sim.time)break;p=sample.world}ctx.beginPath();ctx.arc(p[0]-camera.x,p[1]-camera.y,5,0,Math.PI*2);ctx.stroke()}
 }
 const rewardBusy=!!(window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy));
 const travelBlocked=rewardBusy||!liveMode||!live.ready;
 for(const id of ['live-coast','live-travel','live-talk']){
  const control=el(id),disabled=travelBlocked||data.map!==(id==='live-coast'?'111':'057');
  if(control.disabled!==disabled)control.disabled=disabled;
 }
 const pets=sim.pets.map(a=>'('+a.cell.x+','+a.cell.y+')').join(' ');
 hudText('position',`角色 (${sim.player.cell.x}, ${sim.player.cell.y})`+(pets?' · 宠物 '+pets:''));
 const activity=liveMode?ownerPositionLabel(live,sim.player,liveWorld):sim.player.action?'行走中':'待机';
 hudText('motion',`${paused?'已暂停 · ':''}${activity} · ${followCamera?'镜头跟随':'自由查看'} · ${liveMode?(live.ready?'在线':'同步中'):replay?'实测回放':'离线模拟'}`);
 if(liveMode&&live.ready&&!live.movementUncertain&&live.metrics.length){const m=live.metrics.at(-1),c=sim.catchupEvents.at(-1);networkStatus(`请求→角色确认 RTT ${m.rtt_ms.toFixed(1)} ms · 待确认 ${live.pending.size} · ${c?'最近一次画面追赶事件：落后 '+c.lateMs+' ms，预算 '+c.budget+' / 基础 '+c.base:'尚未触发画面追赶'}`)}
 window.memberSelectionUI?.sync();
 window.battleHUD?.motionChanged(sim);
 paintMemberMarquee();
 hudText('performance',`${fps} FPS · 画面对象 ${layers[0].length+layers[1].length+layers[2].length} / ${data.objects.length}${liveWorld?' · 已同步周边实体 '+Object.keys(liveWorld.entities).length+' · 会话第 '+live.epoch+' 代':''} · 剩余 ${sim.player.route.length} 格 · 主轴 ${sim.player.budget*40} px/s · 待应用更新 ${sim.updates.length}`);
}
function planMove(cell,options={}){
 const members=[sim.player,...sim.pets],slots=live.slots;
 if(!Array.isArray(slots)||slots.length!==members.length||slots.some(slot=>members.filter(a=>a.serverSlot===slot).length!==1))return {status:'invalid-party',path:[]};
 const pets=sim.pets.map(a=>({...a,variant:live.ownerRevision===null?0:live.ownerPets[`0:${a.serverSlot-1}`]?.variant}));
 if(live.ownerRevision!==null&&pets.some(a=>live.ownerPets[`0:${a.serverSlot-1}`]?.generation!==a.generation||live.motion.get(a.serverSlot)?.generation!==a.generation))return {status:'invalid-party',path:[]};
 const plan=N.planPartyMove(nav,sim.player,pets,cell,options);
 // LiveConnection consumes all motion slots (including omitted variant1).
 if(plan.status==='ok'){
  const ordered=[...slots].sort((a,b)=>a-b),targets=plan.targets;
  plan.targets=slots.map(slot=>targets[ordered.indexOf(slot)]);
  plan.actors=slots.flatMap(slot=>plan.actors.filter(a=>a.slot===slot));
 }
 return plan;
}
function memberContext(){
 const player=liveWorld?.player;
 const identity=player&&typeof player.name==='string'&&Number.isSafeInteger(player.type)?JSON.stringify([location.origin,player.type,player.name]):'';
 const c=live.collision?.current?.projection;
 if(!liveMode||!live.ready||!liveWorld||c?.epoch!==live.epoch||!Number.isSafeInteger(c?.entry_generation)||liveWorld.player.hp<=0||liveWorld.player.status===1)return {ready:false,identity};
 const actors=[];
 for(const slot of live.slots){
  const a=[sim.player,...sim.pets].find(a=>a.serverSlot===slot),m=live.motion.get(slot),p=slot?live.ownerPets[`0:${slot-1}`]:null;
  if(!a||!m||m.generation!==a.generation)return {ready:false,identity};
  if(slot&&(!p||p.generation!==m.generation))return {ready:false,identity};
  if(slot&&(p.variant!==0||!(p.hp>0)||p.status===1))continue;
  actors.push({slot,generation:m.generation,label:slot?String(window.gameplay?.name(p.resource)||p.resource):liveWorld.player.name});
 }
 return {ready:true,identity,epoch:live.epoch,entry_generation:c.entry_generation,actors};
}
function planSelectedMove(cell,selection,options={}){
 const fail=()=>({status:'invalid-selection',path:[]});
 const context=memberContext();
 if(!context.ready||selection?.epoch!==context.epoch||selection.entry_generation!==context.entry_generation)return fail();
 if(selection.mode==='all')return planMove(cell,options);
 if(!['single','subset'].includes(selection.mode)||!Array.isArray(selection.actors)||selection.mode==='single'&&selection.actors.length!==1||selection.mode==='subset'&&(selection.actors.length<2||selection.actors.length>4))return fail();
 const actors=[];let prior=-1;
 for(const selected of selection.actors){
  if(!selected||selected.slot<=prior||!context.actors.some(a=>a.slot===selected.slot&&a.generation===selected.generation))return fail();
  const actor=[sim.player,...sim.pets].find(a=>a.serverSlot===selected.slot&&a.generation===selected.generation);
  if(!actor)return fail();actors.push({...actor,variant:selected.slot?live.ownerPets[`0:${selected.slot-1}`].variant:0});prior=selected.slot;
 }
 const plan=selection.mode==='single'?N.planActorMove(nav,actors[0],cell,options):N.planSubsetMove(nav,actors,cell,options);
 if(plan.status==='ok')for(const row of plan.actors){
  const motion=live.motion.get(row.slot);
  if(JSON.stringify(row.target)===JSON.stringify(motion.cell)&&JSON.stringify(motion.cell)!==JSON.stringify(motion.target))return {status:'ambiguous-current',path:[]};
 }

 return plan;
}
function commandSelected(cell,options={}){
 if(!liveMode)return command(cell,options);
 const selected=window.memberSelectionUI?.snapshot();
 if(!selected||selected.mode==='none'){el('status').textContent='请先选择要移动的角色或出战宠物。';return {status:'invalid-selection',path:[]}}
 return command(cell,options,selected);
}
// Only explicit ground clicks can replace another manual destination. A
// pending move owns its transport until both POST and projection settle.
function groundClick(cell,pressedSelection){
 if(!liveMode)return commandSelected(cell);
 const selection=window.memberSelectionUI?.snapshot();
 if(!selection||selection.mode==='none'||JSON.stringify(selection)!==pressedSelection){
  el('status').textContent='移动成员已变化或未选中，请重新选择。';return;
 }
 const previous=activePartyMove;
 if(live.pending.size||live.movingPost||previous?.manual&&moveProgress(previous)==='pending'){
  if(!previous?.manual||!previous.current()||previous.error||previous.transportWait!==live.pending||
    live.movementUncertain&&!live.movingPost||previous.selection!==pressedSelection){
   el('status').textContent='上一条移动待核对，请稍后重新点击。';return;
  }
  previous.redirect=null;
  if(N.same(cell,previous.manual))return;
  previous.redirect={cell:{...cell},expires:performance.now()+850};
  el('status').textContent='等待上一段确认后改向，按 Esc 取消。';return;
 }
 const result=commandSelected(cell);
 if(result.status==='ok'&&activePartyMove!==previous){
  activePartyMove.manual={...cell};activePartyMove.selection=pressedSelection;
 }
}
function flushGroundClick(move){
 const intent=move.redirect;
 if(!intent)return;
 const progress=moveProgress(move);
 if(!document.hidden&&document.hasFocus()&&performance.now()<=intent.expires&&
    live.pending===move.transportWait&&(!live.movementUncertain||live.movingPost)&&
    JSON.stringify(window.memberSelectionUI?.snapshot())===move.selection){
  if(progress==='pending')return;
  if(['moving','reached'].includes(progress)&&!live.movingPost&&!live.pending.size&&
     move.plan.actors.every(a=>JSON.stringify(live.motion.get(a.slot)?.target)===JSON.stringify(a.target))){
   move.redirect=null;
   groundClick(intent.cell,move.selection);return;
  }
 }
 move.redirect=null;el('status').textContent='未改向。移动尚未确认或操作状态有变，请重新点击。';
}
function trackPartyMove(plan){
 const epoch=live.epoch,generation=live.generation,world=liveWorld,simulation=sim,navigation=nav,flags=nav.flags,collisionRevision=nav.collisionRevision,collision=live.collision?.current,token=travelGeneration;
 const members=[sim.player,...sim.pets].map(a=>({actor:a,slot:a.serverSlot,generation:a.generation,variant:a.serverSlot?live.ownerPets[`0:${a.serverSlot-1}`]?.variant:null}));
 const move={plan,sent:false,error:false,reported:false,projectionPending:plan.subset?plan.actors.filter(a=>JSON.stringify(a.target)!==JSON.stringify(live.motion.get(a.slot)?.target)).map(a=>a.slot):[],revisions:new Map(plan.actors.map(a=>[a.slot,live.motion.get(a.slot)?.motion_revision??0]))};
 move.current=()=>activePartyMove===move&&live.ready&&live.epoch===epoch&&live.generation===generation&&liveWorld===world&&sim===simulation&&nav===navigation&&nav.flags===flags&&nav.collisionRevision===collisionRevision&&live.collision?.current===collision&&travelGeneration===token&&members.length===sim.pets.length+1&&members.every(m=>[sim.player,...sim.pets].includes(m.actor)&&m.actor.serverSlot===m.slot&&m.actor.generation===m.generation&&(!m.slot||live.ownerPets[`0:${m.slot-1}`]?.variant===m.variant));
 return move;
}
function moveProgress(move=activePartyMove){
 if(!move||!move.current())return 'invalidated';
 if(move.error)return 'rejected';
 if(move.transportWait?.confirmedRevisions&&[...move.transportWait.confirmedRevisions].some(([slot,revision])=>(live.motion.get(slot)?.motion_revision??-1)<revision))return 'pending';
 for(const a of move.plan.actors){
  const u=live.motion.get(a.slot);
  if(u&&u.generation===a.generation&&u.motion_revision>move.revisions.get(a.slot)&&u.cell[0]===u.target[0]&&u.cell[1]===u.target[1]&&(u.target[0]!==a.target[0]||u.target[1]!==a.target[1]))return 'stalled';
 }
 if(!move.sent||live.pending.size||move.projectionPending.some(slot=>(live.motion.get(slot)?.motion_revision??-1)<=move.revisions.get(slot)))return 'pending';
 return N.partyMoveProgress(move.plan,[sim.player,...sim.pets]);
}
function validOwnerMotionProof(p){
 return !!p&&typeof p==='object'&&!Array.isArray(p)&&Object.keys(p).length===7
  &&['epoch','entry_generation','generation'].every(k=>Number.isSafeInteger(p[k])&&p[k]>=0)
  &&p.epoch===live.epoch&&['entry','move','pet_move','stop','attack','other'].includes(p.kind)&&typeof p.confirmed==='boolean'
  &&(p.target===null||Array.isArray(p.target)&&p.target.length===2&&p.target.every(v=>Number.isInteger(v)&&v>=0&&v<=255))
  &&(p.motion_revision===null||Number.isSafeInteger(p.motion_revision)&&p.motion_revision>=0);
}
let ownerEnvelopeCache=null,ownerEnvelopeMeta=null,ownerEnvelopeAttrs=null;
function currentOwnerEnvelope(owner,monster){
 const proof=liveWorld?.owner_motion_eligibility,collision=live.collision?.current;
 if(!window.OwnerMotionEnvelope||!live.ready||!validOwnerMotionProof(proof)||!proof.confirmed||proof.kind!=='move')return null;
 const plan=activePartyMove?.plan?.actors?.find(a=>a.slot===0);
 if(!plan
  ||proof.motion_revision!==owner.motion_revision||!Array.isArray(proof.target)||!proof.target.every((v,i)=>v===owner.target?.[i])
  ||moveProgress()!=='reached'||!plan||!plan.target.every((v,i)=>v===owner.target[i])
  ||owner.motion_revision<=activePartyMove.revisions.get(0)||!collision||collision.projection.status!=='active'
  ||collision.projection.epoch!==live.epoch||collision.projection.entry_generation!==proof.entry_generation||collision.projection.map!==liveWorld.map||!nav.collisionActive)return null;
 const key=JSON.stringify([live.epoch,live.generation,proof,owner.cell,owner.target,monster.cell,nav.collisionRevision,collision.projection.revision,collision.projection.map_sha256]);
 if(ownerEnvelopeCache?.key===key&&ownerEnvelopeCache.nav===nav&&ownerEnvelopeCache.meta===meta&&ownerEnvelopeCache.collision===collision)return ownerEnvelopeCache.result;
 if(ownerEnvelopeMeta!==meta){ownerEnvelopeAttrs=Array.from({length:nav.width*nav.height},(_,i)=>meta.getUint16(i*2,true));ownerEnvelopeMeta=meta}
 const result=window.OwnerMotionEnvelope.evaluate(owner,monster.cell,nav.flags,ownerEnvelopeAttrs,nav.width,nav.height);
 ownerEnvelopeCache={key,nav,meta,collision,result};return result;
}
function moveSegmentMessage(plan){return plan.shortened?`本次仅走到${plan.single||plan.subset?'所选成员':'整队'}安全下一段 (${plan.target.x}, ${plan.target.y})；尚未到达所点目标 (${plan.requested.x}, ${plan.requested.y})，请再次点击继续。`:''}
function reportMoveProgress(){
 if(activePartyMove?.redirect)flushGroundClick(activePartyMove);
 window.dailyRoutePaint?.();
 window.combatApproachUI?.paint();
 if(!activePartyMove||activePartyMove.reported)return;
 const progress=moveProgress();
 if(['pending','moving'].includes(progress))return;
 activePartyMove.reported=true;
 // Local completion can enable the bounded range gate without another packet.
 window.monsterStunUI?.paint();
 if(activePartyMove.observedByRoute&&progress==='invalidated')return;
 if(progress==='stalled')el('status').textContent='所选移动成员已停步但未到本段目标，请重新选择路线。';
 else if(progress==='invalidated')el('status').textContent=activePartyMove.manual?
  '地图或队伍状态已变化，无法继续跟踪这次点击。请查看当前位置，已发送的移动仍由服务器处理。':
  '后续移动计划已取消或地图、队伍状态已变化；已发送的移动段仍由服务器完成，请核对位置后重新选择路线。';
 else if(progress==='reached')el('status').textContent='本段移动已结束（位置以服务器为准）。'+moveSegmentMessage(activePartyMove.plan);
}
function command(cell,options={},selected=null,validatePlan=null){
 if(liveMode){
  if(live.movementUncertain){el('status').textContent=live.movementRecoveryMessage();return {status:'unconfirmed',path:[]}}
  if(liveWorld?.player.status===1||window.heroRevivalUI?.busy){el('status').textContent='角色已死亡或正在确认复活，不能移动';return {status:'unavailable',path:[]}}
  if(window.starterRewardUI?.busy){el('status').textContent='请先取消奖励预览或等待奖励状态同步';return {status:'pending',path:[]}}
  if((window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy)){el('status').textContent='请先结束当前角色或技能操作';return {status:'pending',path:[]}}
  if((window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)){el('status').textContent='请等待装备结果同步';return {status:'pending',path:[]}}
  if(window.shopSaleUI?.busy){el('status').textContent='请等待出售结果同步';return {status:'pending',path:[]}}
  if(window.petUI?.busy||window.petReviveUI?.busy||window.petSynthesisUI?.busy){el('status').textContent='请等待宠物操作同步';return {status:'pending',path:[]}}
  if(window.inventoryTransferUI?.locked()){el('status').textContent='请等待拆分或合并结果同步';return {status:'pending',path:[]}}
  if(liveWorld?.skill_operation?.status==='pending'){el('status').textContent='请等待技能结果同步';return {status:'pending',path:[]}}
  if(!live.ready){el('status').textContent='连接未就绪，等待重新入图';return {status:'offline',path:[]}}
  if(live.collision?.status!=='active'&&data.region_metadata!==undefined){el('status').textContent='地图通行状态尚未同步，请同步当前连接';return {status:'unsynced',path:[]}}
  const r=selected?planSelectedMove(cell,selected,options):planMove(cell,options);
  if(r.status!=='ok'){
   // A formation or a blocked origin can fail even on a walkable goal.
   const blocked=r.status==='blocked'&&(!selected||selected.mode==='all')&&cell&&!nav.walkable(cell);
   el('status').textContent=blocked?'该目标不可通行':'该目标暂无所选成员可达的安全下一段，请重新选择路线。';
   return r;
  }
  if(validatePlan&&!validatePlan(r)){el('status').textContent='路线条件已变化，未发送本段移动。';return {status:'invalidated',path:[]}}
  marker={...r.target,valid:true};
  const movement=trackPartyMove(r);activePartyMove=movement;
  const sending=selected?.mode==='single'?live.moveActor(r.actors[0]):selected?.mode==='subset'?live.moveMembers(r.actors):live.move(r.targets);movement.transportWait=live.pending;
  sending.then(()=>{movement.sent=true;if(movement.current())el('status').textContent='移动请求已发送，等待真实服务器确认。'+moveSegmentMessage(r)}).catch(e=>{movement.error=true;if(movement.current())el('status').textContent=e.message});return r;
 }
 if(replay)sim.updates=[];replay=null;const r=sim.command(cell);marker={...cell,valid:r.status==='ok'};el('status').textContent=r.status==='ok'?`已请求 ${r.path.length-1} 段路线 · ${sim.planner==='native'?'原版逐格选路':'A* 对照'} · 宠物更新偏移 ${sim.petDelay} ms（模拟）`:r.status==='stalled'?`原版选路在 ${r.path.length-1} 格后停止，无法继续接近目标。`:r.status==='blocked'?'该格子不可通行，保留当前路线。':'目标与当前位置不连通，保留当前路线。';return r}
async function playReplay(index){
 if(data.map!=='057')await switchMap('057');
 el('planner').value='native';el('movement-budget').value='5';reset();
 const record=window.RUNTIME_CALIBRATION.cases[index];if(!record)throw Error('Unknown replay');
 replay=record;const point=a=>({x:a[0],y:a[1]});
 sim=new N.Simulation(nav,point(record.actors[0].initial.cell),point(record.actors[1].initial.cell));
 [sim.player,...sim.pets].forEach((a,i)=>{const r=record.actors[i],seed=r.initial;a.cell=point(seed.cell);a.pos=point(seed.world);a.target=point(seed.target);a.budget=a.storedBudget=seed.budget;a.history=seed.history.map(point);a.direction=seed.direction;sim.queueUpdate(i,point(r.update.target),{delay:r.delay_ms,budget:r.update.budget,deadline:r.inferred_update_deadline})});
 sim.petTargets=record.actors.slice(1).map(a=>point(a.update.target));sim.flushUpdates();
 el('status').textContent=`实测回放 · 宠物相对角色更新偏移 ${record.actors.slice(1).map(a=>a.delay_ms).join(' / ')} ms · 白点为采样位置`;
 paused=false;el('pause').textContent='暂停';last=null;render();return record.name;
}
el('replay').onclick=()=>playReplay(Number(el('replay-case').value)).catch(console.error);

function pointer(e){const rect=canvas.getBoundingClientRect();return {x:(e.clientX-rect.left)*canvas.width/rect.width,y:(e.clientY-rect.top)*canvas.height/rect.height}}
const memberMarquee=window.MemberMarquee?new window.MemberMarquee():null;
let marqueePointer=null,marqueeEvent=null,marqueeConnectionGeneration=null;
function marqueeInput(e){return {pointerId:e.pointerId,button:e.button,buttons:e.buttons,...pointer(e),altKey:e.altKey,ctrlKey:e.ctrlKey,metaKey:e.metaKey,shiftKey:e.shiftKey}}
function marqueeFrame(){
 const c=memberContext(),binding=window.memberSelectionUI?.snapshot(),points=[];
 let ready=!!c.ready&&!!binding;
 for(const row of c.actors||[]){
  const a=[sim.player,...sim.pets].find(a=>a.serverSlot===row.slot&&a.generation===row.generation);
  if(!a||a.action!==0||a.route.length||![a.pos.x,a.pos.y].every(Number.isFinite)){ready=false;break}
  points.push({slot:row.slot,generation:row.generation,x:a.pos.x-camera.x,y:a.pos.y-camera.y});
 }
 points.sort((a,b)=>a.slot-b.slot);
 return {ready,blocked:!!(dragging||sim.updates.length||(marqueeConnectionGeneration!==null&&live.generation!==marqueeConnectionGeneration)||document.querySelector('dialog[open]')||window.petEquipmentUI?.busy||window.petUnequipUI?.busy||petEquipmentExternalBusy()),binding,points,camera:{x:camera.x,y:camera.y},width:canvas.width,height:canvas.height};
}
function cancelMemberMarquee(){
 const id=marqueePointer;marqueePointer=null;marqueeEvent=null;marqueeConnectionGeneration=null;memberMarquee?.cancel();
 if(id!==null&&canvas.hasPointerCapture(id))canvas.releasePointerCapture(id);
}
function paintMemberMarquee(){
 if(marqueePointer===null)return;
 if(!memberMarquee.update(marqueeEvent,marqueeFrame())){cancelMemberMarquee();return}
 const r=memberMarquee.rect;if(!r)return;
 ctx.save();ctx.fillStyle='rgba(255,225,145,.10)';ctx.fillRect(r.left,r.top,r.right-r.left,r.bottom-r.top);
 ctx.lineWidth=4;ctx.strokeStyle='#152629';ctx.strokeRect(r.left,r.top,r.right-r.left,r.bottom-r.top);
 ctx.lineWidth=2;ctx.strokeStyle='#ffe191';ctx.strokeRect(r.left,r.top,r.right-r.left,r.bottom-r.top);ctx.restore();
}
document.addEventListener('world-map-open',()=>{cancelMemberMarquee();const id=dragging?.pointerId;dragging=null;hover=null;if(id!==undefined&&canvas.hasPointerCapture(id))canvas.releasePointerCapture(id)});
canvas.addEventListener('contextmenu',e=>e.preventDefault());
function directSceneClick(e){
 return el('direct-scene')?.checked&&e.pointerType==='mouse'&&!e.shiftKey&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&
  !document.hidden&&!window.fireballUI?.busy&&!window.gameplay?.busy&&!dailyWalking;
}
// Mouse down has the native click count; pointer down alone does not.
// A second click must not pick a replacement, walk into empty ground or
// invalidate the first member's still-running group attack.
canvas.addEventListener('mousedown',e=>{
 if(dragging&&e.button===0&&el('direct-scene')?.checked&&e.detail>1)dragging.repeat=true;
});
function clearScenePress(){
 dragging=null;
 if(window.gameplay)window.gameplay.sceneSelection=null;
}
canvas.addEventListener('pointerdown',e=>{
 if(e.button===2){
  clearScenePress();
  e.preventDefault();cancelMemberMarquee();dragging=null;
  const input=marqueeInput(e),target=window.remotePresence?.begin(input);
  if(memberMarquee?.begin(input,marqueeFrame())){marqueePointer=e.pointerId;marqueeEvent=input;marqueeConnectionGeneration=live.generation;canvas.setPointerCapture(e.pointerId)}
  else if(target)canvas.setPointerCapture(e.pointerId);
  else el('status').textContent='当前不能框选，请等待成员静止并结束正在进行的操作。';
  return;
 }
 if(marqueePointer!==null){cancelMemberMarquee();return}
 if(e.button!==0||e.buttons!==1)return;
 if(el('world-map-panel').open){dragging=null;return;}
 // Cancel outstanding routes without discarding an already observed
 // manual motion proof on every target click.
 if(activeWalk||dailyWalking)travelGeneration++;
 const p=pointer(e),game=window.gameplay,spell=window.Experience?.takeSpell?.();
 const press=game?.sceneStamp?.(game.sceneHit(p.x+camera.x,p.y+camera.y));
 const npc=window.npcUI?.hitAt(p.x+camera.x,p.y+camera.y);
 const directNPC=npc&&!press&&directSceneClick(e)&&window.npcUI.hitAt(p.x+camera.x,p.y+camera.y,true)===npc;
 const uniquePress=!!press&&!npc&&game.sceneStamp(game.sceneHit(p.x+camera.x,p.y+camera.y,true))===press;
 const direct=uniquePress&&directSceneClick(e);
 dragging={start:p,camera:{...camera},moved:false,pointerId:e.pointerId,press,uniquePress,spell,direct,npc,directNPC,started:performance.now(),epoch:live.epoch,stream:live.generation,world:liveWorld};canvas.setPointerCapture(e.pointerId);
 dragging.selection=JSON.stringify(window.memberSelectionUI?.snapshot());
});
canvas.addEventListener('pointermove',e=>{
 if(window.remotePresence?.press)window.remotePresence.move(marqueeInput(e));
 if(marqueePointer!==null){e.preventDefault();marqueeEvent=marqueeInput(e);if(!memberMarquee.update(marqueeEvent,marqueeFrame()))cancelMemberMarquee();return}
 if(el('world-map-panel').open){dragging=null;return;}
 if(dragging&&(e.buttons!==1||e.pointerId!==dragging.pointerId)){const id=dragging.pointerId;dragging=null;if(canvas.hasPointerCapture(id))canvas.releasePointerCapture(id);return}
 const p=pointer(e);if(dragging){const dx=p.x-dragging.start.x,dy=p.y-dragging.start.y;if(Math.hypot(dx,dy)>6)dragging.moved=true;if(dragging.moved){followCamera=false;camera.x=dragging.camera.x-dx;camera.y=dragging.camera.y-dy}}
 window.Experience?.hover(dragging?null:e,p.x+camera.x,p.y+camera.y,p);
 hover=N.worldToGrid(p.x+camera.x,p.y+camera.y);const inside=hover.x>=0&&hover.x<data.width&&hover.y>=0&&hover.y<data.height;el('hover').textContent=inside?`格子 (${hover.x}, ${hover.y}) · ${liveMode&&!live.ready?'通行情况尚未同步':nav.walkable(hover)?'可通行':'此处受阻'}`:'地图边界之外';
});
canvas.addEventListener('pointerup',e=>{
 if(e.button===2||marqueePointer!==null){
  e.preventDefault();const result=memberMarquee?.finish(marqueeInput(e),marqueeFrame());cancelMemberMarquee();
  if(result?.status==='selected'){
   const applied=window.memberSelectionUI?.applyMembers(result.expected,result.members);
   el('status').textContent=applied?.applied?`已框选 ${result.members.length} 名成员；点击地面移动所选成员。`:'成员状态已变化，框选已取消。';
  }else if(result?.status==='empty')el('status').textContent='框内没有可操作成员，保留当前选择。';
  else window.remotePresence?.finish(marqueeInput(e),e);
  return;
 }
 if(e.button!==0||e.buttons!==0||dragging&&e.pointerId!==dragging.pointerId){dragging=null;return}
 if(el('world-map-panel').open){dragging=null;return;}
 if(dragging&&!dragging.moved&&!dragging.repeat){
  const p=pointer(e),x=p.x+camera.x,y=p.y+camera.y;
  if(dragging.epoch!==live.epoch||dragging.stream!==live.generation||dragging.world!==liveWorld||
     document.hidden||performance.now()-dragging.started>650){dragging=null;return}
  const direct=dragging.direct&&directSceneClick(e),npc=window.npcUI?.hitAt(x,y);
  if(dragging.spell){
   const {spell,uniquePress,press}=dragging;
   clearScenePress();
   if(!e.shiftKey&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&document.hasFocus())
    spell(!npc&&uniquePress&&window.gameplay?.sceneHit(x,y,true),press,x,y);
   return;
  }
  if(npc!==dragging.npc){dragging=null;return}
  if(npc&&window.npcUI.pickAt(x,y)){
   window.combatApproachUI?.cancel();
   if(window.gameplay)window.gameplay.sceneSelection=null;
   // Selecting a merchant or warehouse opens a panel synchronously. Focus
   // leaving the canvas cancels the press, including any direct talk.
   if(dragging?.directNPC&&directSceneClick(e)&&window.npcUI.hitAt(x,y,true)===npc&&
      !window.gameplay?.sceneHit(x,y)&&!window.shopUI?.supported(npc)&&!window.storageUI?.supported(npc))
    window.npcUI.directTalk(npc);
  }
  else if(!window.gameplay?.pickAt(x,y,dragging.press,dragging.uniquePress))groundClick(N.worldToGrid(x,y),dragging.selection);
  else if(direct)window.gameplay.activateScene(x,y,true);
 }
 dragging=null;
});
canvas.addEventListener('dblclick',e=>{
 if(el('direct-scene')?.checked||e.button!==0||e.shiftKey||e.ctrlKey||e.altKey||e.metaKey||dragging||
    marqueePointer!==null||el('world-map-panel').open||document.hidden)return;
 const p=pointer(e);
 window.gameplay?.activateScene(p.x+camera.x,p.y+camera.y);
});
canvas.addEventListener('pointercancel',()=>{clearScenePress();cancelMemberMarquee()});
document.addEventListener('focusin',e=>{if(e.target!==canvas)clearScenePress()},true);
document.addEventListener('keydown',clearScenePress,true);
function discardRedirect(){if(activePartyMove)activePartyMove.redirect=null}
for(const name of ['pointerdown','keydown','visibilitychange','focusin'])document.addEventListener(name,discardRedirect,true);
window.addEventListener('blur',discardRedirect);
canvas.addEventListener('lostpointercapture',e=>{if(e.pointerId===dragging?.pointerId)clearScenePress();if(e.pointerId===marqueePointer)cancelMemberMarquee()});
canvas.addEventListener('pointerleave',()=>{hover=null;window.Experience?.hover(null)});
window.addEventListener('blur',()=>{clearScenePress();window.Experience?.hover(null)});
document.addEventListener('visibilitychange',()=>{if(document.hidden){clearScenePress();window.Experience?.hover(null)}});
window.addEventListener('blur',cancelMemberMarquee);window.addEventListener('pagehide',cancelMemberMarquee);
document.addEventListener('visibilitychange',()=>{if(document.hidden)cancelMemberMarquee()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)cancelMemberMarquee()});
el('reset').onclick=()=>reset();el('pause').onclick=()=>{paused=!paused;accumulator=0;el('pause').textContent=paused?'继续':'暂停'};el('center').onclick=()=>{followCamera=true};
document.addEventListener('visibilitychange',()=>{walkVisibilityChanged();last=null;accumulator=0});
// Readable test interface: the exact simulation and draw ordering used on screen.
window.worldPreview={get live(){return live},get liveMode(){return liveMode},get liveWorld(){return liveWorld},get remoteActors(){return remoteActors},playReplay,get replay(){return replay},get data(){return data},get sim(){return sim},get nav(){return nav},switchMap,get camera(){return camera},get marqueeRect(){return memberMarquee?.rect||null},get drawOrder(){return drawOrder},get fadedObjects(){return fadedObjects},planMove,planSelectedMove,moveProgress,command,commandSelected,memberContext,render,setPaused(v){paused=v;accumulator=0;el('pause').textContent=v?'继续':'暂停'},advance(ms){for(let t=0;t<ms;t+=25){const positiveTick=Math.floor(sim.time/25);sim.tick(Math.min(25,ms-t));if(Math.floor(sim.time/25)>positiveTick)window.petPositivePresentation?.step25ms(currentPetPositiveBindings());if(ms-t>=25){window.gameplay?.stepForest();window.areaHealPresentation?.targetCompletedCheck(currentAreaHealBindings());window.areaDamagePresentation?.step25ms(currentAreaDamageBindings());window.ownerWeakenPresentation?.step25ms(currentWeakenBinding());window.ownerBindPresentation?.step25ms(currentBindBinding());window.ownerSnatcherPresentation?.step25ms(currentSnatcherBinding());window.ownerSpeedPresentation?.step25ms(currentSpeedBinding());window.ownerHastePresentation?.step25ms(currentHasteBinding());window.ownerShieldPresentation?.step25ms(currentShieldBinding());window.petTargetPresentation?.step25ms(currentPetTargetBindings());window.petFamilyPresentation?.step25ms(currentPetTargetBindings())}}render()},screen(cell){const w=N.gridToWorld(cell.x,cell.y);return {x:w.x-camera.x,y:w.y-camera.y}}};
function socialMovementReason(){
 if(!live.movementUncertain)return '';
 return live.movingPost?'正在发送移动，请稍候。':live.movementRecoveryMessage();
}
window.chatUI=new window.ChatUI({document,movementReason:socialMovementReason,getContext:()=>({epoch:live.epoch,generation:live.generation,world:liveWorld,ready:live.ready,phase:characterSelectionPhase,bridgeNow:()=>live.bridgeNow()}),onSend:body=>live.post('/api/chat/whisper',body),onChannel:body=>live.post('/api/chat/channel',body),onContact:body=>live.post('/api/chat/contact',body)});
window.socialUI=new window.SocialUI({document,bridgeNow:()=>live.bridgeNow(),
 movementReason:socialMovementReason,
 getContext:()=>({epoch:live.epoch,generation:live.generation,world:liveWorld,ready:live.ready,phase:characterSelectionPhase}),
 post:(path,body)=>live.post(path,body),itemName:row=>window.gameplay.itemName(row)});
resizeWorld();
window.minimapUI=new window.MinimapUI({document,navigation:N});
window.worldMapUI=new window.WorldMapUI({document,assets:window.WORLD_MAP_ASSETS});
window.mapBGMUI=new window.MapBGMUI({document,assets:window.MAP_BGM_ASSETS});
window.mapBGMUI.entry('offline');
if(location.protocol==='http:'&&['127.0.0.1','localhost','[::1]'].includes(location.hostname)&&location.port==='18800')
 networkStatus('尚未登录。点击「选择角色并登录」查看角色列表。');
window.npcUI=new window.NpcUI(window.worldPreview);
const npcActionView={live,$:el,get liveWorld(){return liveWorld},render:()=>window.npcUI?.paint(),
 fareGate:()=>window.professionUI?.busy?'请先结束职业任务操作':window.worldPreview.questActionGate(),
 professionGate:()=>window.fareUI?.busy?'请先结束旅行操作':window.worldPreview.questActionGate()};
if(window.FareUI)window.fareUI=new window.FareUI(npcActionView);
if(window.ProfessionUI)window.professionUI=new window.ProfessionUI(npcActionView);
window.petUI=new window.PetUI(window.worldPreview);
window.shopUI=new window.ShopUI(window.worldPreview);
window.storageUI=new window.StorageUI(window.worldPreview);
window.shopSaleUI=new window.ShopSaleUI(window.worldPreview);
window.worldPreview.equipmentStationary=()=>window.EquipmentUI.stationary(live.motion.get(0));
window.equipmentUI=new window.EquipmentUI(window.worldPreview);
// Only other local reservations: aggregate locked() getters include this owner.
function petEquipmentExternalBusy(){
 const w=liveWorld;
 const others=[window.equipmentUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI,window.selfEvasionUI,window.petHealUI,window.ownerPetPositiveUI,window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.storageUI,window.starterRewardUI,window.shopSaleUI,window.petUI,window.petReviveUI,window.petReviveAllUI,window.petReviveScrollUI,window.petSynthesisUI,window.petStatItemUI,window.dyeItemUI,window.returnScrollUI,window.petTargetUI,window.petPositiveUI,window.equipmentEnchantUI,window.synergyUpgradeUI,window.heroRevivalUI,window.gameplay];
 const shop=window.shopUI,npc=window.npcUI;
 return others.some(ui=>ui?.busy)||!!(window.gameplay?.statItemBusy||window.inventoryTransferUI?.localBusy?.()||shop?.purchaseLocked?.()||shop?.openFlight||shop?.closeFlight||shop?.intent||shop?.uncertain||shop?.flow?.pending||shop?.flow?.uncertain||shop?.buyFlight||shop?.buyUncertain||npc?.busy||npc?.flow?.pending||npc?.flow?.uncertain||live.pending?.size||w?.combat?.target||Object.keys(w?.pickup_pending||{}).length||['inventory_operation','shop_operation','pet_operation','skill_operation'].some(k=>!w?.[k]?.prior_session&&['pending','unconfirmed','conflict'].includes(w?.[k]?.status)));
}
window.petEquipmentUI=window.PetEquipmentUI?new window.PetEquipmentUI({live,getEntry:()=>healContext?.world===liveWorld?healContext.entry_generation:null,externalBusy:()=>petEquipmentExternalBusy()||!!window.petUnequipUI?.busy,itemName:id=>window.GAME_CATALOG?.items?.[id]?.name||`物品 ${id}`}):null;
window.petUnequipUI=window.PetUnequipUI?new window.PetUnequipUI({live,getEntry:()=>healContext?.world===liveWorld?healContext.entry_generation:null,externalBusy:()=>petEquipmentExternalBusy()||!!window.petEquipmentUI?.busy,itemName:id=>window.GAME_CATALOG?.items?.[id]?.name||`物品 ${id}`}):null;

const shopSelect=el('shop-list').onchange;
el('shop-list').onchange=e=>{shopSelect(e);window.shopSaleUI.select(liveWorld?.entities[e.target.value])};
const npcPick=window.npcUI.pickAt.bind(window.npcUI);
window.npcUI.pickAt=(x,y)=>{
 const picked=npcPick(x,y),entity=liveWorld?.entities[window.npcUI.selected];
 if(picked&&window.storageUI.supported(entity)){
  window.storageUI.select(entity);
  if(el('storage-panel').hidden)document.querySelector('[data-panel-target="storage-panel"]').click();
 }
 if(picked&&window.shopUI.supported(entity)){
  window.shopUI.selected={key:entity.key,resource:entity.resource};window.shopUI.paint();window.shopSaleUI.select(entity);
  el('npc-status').textContent='已选择商人，可查看商品或出售物品。';
  if(el('shop-panel').hidden)document.querySelector('[data-panel-target="shop-panel"]').click();
 }
 if(picked&&window.petSynthesisUI?.supported(entity)&&!window.petSynthesisUI.busy){
  const list=el('pet-synthesis-list');
  if(!list.disabled&&Array.from(list.options).some(o=>o.value===entity.key)){
   list.value=entity.key;list.dispatchEvent(new Event('change'));
   if(el('pet-synthesis-panel').hidden)document.querySelector('[data-panel-target="pet-synthesis-panel"]').click();
   el('npc-status').textContent='已选择合成助手，可查看配方，或切换到宠物复活。';
  }
 }
 return picked;
};
window.petReviveUI=new window.PetReviveUI(window.worldPreview);
window.petReviveAllUI=new window.PetReviveAllUI(window.worldPreview);
window.petSynthesisUI=new window.PetSynthesisUI(window.worldPreview);
window.petReviveScrollUI=new window.PetReviveScrollUI(window.worldPreview);
window.gameplay=new window.GameplayUI(window.worldPreview,ctx);
if(window.RemotePresence)window.remotePresence=new window.RemotePresence(window.worldPreview,canvas);
window.combatApproachUI=new window.CombatApproachUI(window.worldPreview);
el('world').tabIndex=0;el('world').addEventListener('pointerdown',()=>el('world').focus({preventScroll:true}));
window.memberSelectionUI=window.MemberSelectionUI?new window.MemberSelectionUI({container:el('member-selection'),gameSurface:el('world'),context:memberContext,changed:()=>window.battleHUD?.paint()}):null;
if(window.memberSelectionUI){el('owner-attack').parentElement.hidden=true;el('pets-attack').parentElement.hidden=true;}

window.inventoryTransferUI=new window.InventoryTransferUI(window.worldPreview);
window.starterRewardUI=new window.StarterRewardUI(window.worldPreview);
// Inspect only other UI owners here: calling shared locked() methods would
// feed our own preview back into this gate and prevent its confirmation.
const allocationSharedGate=(storageOwner=false,petStatOwner=false,revivalOwner=false,dyeOwner=false,enchantOwner=false,returnOwner=false,petTargetOwner=false,petPositiveOwner=false,synergyOwner=false,ownerPetPositiveOwner=false,ordinaryStatOwner=false)=>{
 if(!ownerPetPositiveOwner&&window.ownerPetPositiveUI?.busy)return '请先结束出战宠物技能选择或同步结果';
 if(!petPositiveOwner&&window.petPositiveUI?.busy)return '请先结束遮蔽术选择或同步结果';
 if(!petTargetOwner&&window.petTargetUI?.busy)return '请先结束宠物技能选择或同步结果';
 if(!returnOwner&&window.returnScrollUI?.busy)return '请先结束回城卷轴选择或同步结果';
 if(live.movingPost)return '正在发送移动，请稍候。';
 if(live.movementUncertain)return live.movementRecoveryMessage?.()||'移动结果待核对，请正常退出并重新登录。';
 if(!synergyOwner&&window.synergyUpgradeUI?.busy)return '请先结束共鸣升级选择或同步结果';
 if(!enchantOwner&&window.equipmentEnchantUI?.busy)return '请先结束附加属性选择或同步结果';
 if(!dyeOwner&&window.dyeItemUI?.busy)return '请先结束染色选择或同步结果';
 if(!revivalOwner&&window.heroRevivalUI?.busy)return '请先结束复活确认';
 if(!petStatOwner&&window.petStatItemUI?.busy)return '请先结束宠物用药选择或同步结果';
 if(!storageOwner&&window.storageUI?.busy)return '请等待仓库操作结束';
 const w=liveWorld;
 if(!live.ready||!w||window.gameplay?.world!==w)return '请等待角色重新同步';
 if(window.gameplay?.statItemBusy||window.gameplay?.busy||window.petUI?.busy||window.petReviveUI?.busy||window.petSynthesisUI?.busy||window.petReviveScrollUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||window.inventoryTransferUI?.localBusy?.())return '请先结束其它操作';
 const shop=window.shopUI,npc=window.npcUI;
 if(shop?.openFlight||shop?.closeFlight||shop?.intent||shop?.uncertain||shop?.flow?.pending||shop?.flow?.uncertain||shop?.purchaseLocked?.()||shop?.choice||npc?.busy||npc?.flow?.pending||npc?.flow?.uncertain)return '请先结束商店或NPC操作';
 if((!revivalOwner&&(live.pending.size||!ordinaryStatOwner&&w.combat?.target))||Object.keys(w.pickup_pending||{}).length)return '请先停止移动、战斗或拾取';
 if(['inventory_operation','shop_operation','pet_operation','skill_operation'].some(k=>w[k]&&!w[k].prior_session&&['pending','unconfirmed','conflict'].includes(w[k].status)))return '请等待当前操作重新同步';
 return '';
};
// Ordinary owner potions do not require ending a confirmed ongoing attack.
// Request uncertainty, movement ACKs, economic locks and skill previews remain
// blockers. Pet potions retain their separate, stricter server contract.
window.worldPreview.quickbarConsumableGate=()=>{
 if(live.movementUncertain||live.movingPost||window.gameplay?.attackFlight||window.gameplay?.attackUncertain)return '请等待当前移动或攻击请求确认；结果未明时不会使用药品。';
 if([window.selfEvasionUI,window.petHealUI,window.ownerPetPositiveUI,window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected)return '请先结束其它角色或技能操作';
 return allocationSharedGate(false,false,false,false,false,false,false,false,false,false,true);
};
window.worldPreview.heroRevivalGate=()=>[window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI,window.selfEvasionUI,window.petHealUI,window.ownerPetPositiveUI,window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI].some(ui=>ui?.busy)?'请先取消其它操作预览或等待结果同步':allocationSharedGate(false,false,true);
window.heroRevivalUI=window.HeroRevivalUI?new window.HeroRevivalUI(window.worldPreview):null;
window.worldPreview.storageGate=()=>window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy||(window.selfEvasionUI?.busy||((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))))?'请先结束角色或技能操作':allocationSharedGate(true);
window.worldPreview.growthGate=()=>(window.selfEvasionUI?.busy||((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy?'请先结束当前技能操作':window.skillAllocationUI?.busy?'请先结束技能点分配':allocationSharedGate();
window.worldPreview.skillAllocationGate=()=>(window.selfEvasionUI?.busy||((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))))||window.skillLearningUI?.busy||window.questActionUI?.busy?'请先结束当前技能操作':window.growthUI?.busy?'请先结束角色属性分配':allocationSharedGate();
window.worldPreview.selfEvasionGate=()=>((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy))))?'请先结束目标技能选择':window.gameplay?.skillPanel?.selected?'请先取消治愈术选择':window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy?'请先结束其它角色或技能操作':allocationSharedGate();
window.worldPreview.skillLearningGate=()=>(window.selfEvasionUI?.busy||((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))))||window.questActionUI?.busy?'请先结束当前自用技能操作':window.growthUI?.busy||window.skillAllocationUI?.busy?'请先结束属性或技能点分配':allocationSharedGate();
window.worldPreview.questActionGate=()=>window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||(window.selfEvasionUI?.busy||((window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))))?'请先结束角色或技能操作':allocationSharedGate();
window.questActionUI=new window.QuestActionUI(window.worldPreview);
window.questHandoffUI=new window.QuestHandoffUI({root:el('quest-handoff'),live,
 getState:()=>window.questActionUI.handoffState,
 gate:()=>window.questActionUI.localBusy||window.questActionUI.guidance?.busy?'请先结束当前任务操作。':window.worldPreview.questActionGate(),
 render:()=>window.questActionUI.paint()});
window.questActionUI.handoff=window.questHandoffUI;
window.npc300GuidanceUI=new window.NPC300GuidanceUI({root:el('npc300-guidance'),live,
 getWorld:()=>window.questActionUI.world,getState:()=>window.questActionUI.guidanceState,
 getDialog:()=>window.npcUI?.flow.dialog,getEntry:()=>healContext?.world===liveWorld?healContext.entry_generation:undefined,
 gate:()=>window.questActionUI.localBusy||window.questHandoffUI.busy?'请先结束当前任务操作。':window.worldPreview.questActionGate(),
 render:()=>{window.questActionUI.paint();window.npcUI?.paint()}});
window.questActionUI.guidance=window.npc300GuidanceUI;
window.growthUI=new window.GrowthUI(window.worldPreview);
window.skillAllocationUI=new window.SkillAllocationUI(window.worldPreview);
window.skillLearningUI=new window.SkillLearningUI(window.worldPreview);
window.selfEvasionUI=new window.SelfEvasionUI(window.worldPreview);
window.worldPreview.petHealGate=()=>window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))||window.selfEvasionUI?.busy||window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.petHealUI=new window.PetHealUI(window.worldPreview);
window.worldPreview.ownerPetPositiveGate=()=>[window.petHealUI,window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate(false,false,false,false,false,false,false,false,false,true);
window.ownerPetPositiveUI=window.OwnerPetPositiveUI?new window.OwnerPetPositiveUI(window.worldPreview):null;
window.worldPreview.ownerCleanseGate=()=>[window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.ownerCleanseUI=window.OwnerCleanseUI?new window.OwnerCleanseUI({live,ownerCleanseGate:()=>window.worldPreview.ownerCleanseGate()}):null;
window.worldPreview.ownerSnatcherGate=()=>[window.ownerCleanseUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.ownerSnatcherUI=window.OwnerSnatcherUI?new window.OwnerSnatcherUI({live,ownerSnatcherGate:()=>window.worldPreview.ownerSnatcherGate(),getTarget:()=>window.gameplay?.world?.entities?.[window.gameplay.selected]||null}):null;
window.worldPreview.fireballGate=()=>window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy?'请先结束当前技能选择':((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))||(window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.selfEvasionUI?.busy||window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.fireballUI=window.FireballUI?new window.FireballUI({live,ownerMotionEnvelope:currentOwnerEnvelope,fireballGate:()=>window.worldPreview.fireballGate(),getTarget:()=>window.gameplay?.world?.entities?.[window.gameplay.selected]||null}):null;
window.worldPreview.monsterStunGate=()=>window.ownerWeakenUI?.busy?'请先结束虚弱术选择':window.ownerBindUI?.busy?'请先结束束缚术选择':(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy))||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||(window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.selfEvasionUI?.busy||window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.monsterStunUI=window.MonsterStunUI?new window.MonsterStunUI({live,ownerMotionEnvelope:currentOwnerEnvelope,monsterStunGate:()=>window.worldPreview.monsterStunGate(),getTarget:()=>window.gameplay?.world?.entities?.[window.gameplay.selected]||null}):null;
window.worldPreview.ownerWeakenGate=()=>window.monsterStunUI?.busy?'请先结束昏迷术选择':(window.ownerBindUI?.busy||window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy))||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||(window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.selfEvasionUI?.busy||window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.ownerWeakenUI=window.OwnerWeakenUI?new window.OwnerWeakenUI({live,ownerMotionEnvelope:currentOwnerEnvelope,ownerWeakenGate:()=>window.worldPreview.ownerWeakenGate(),getTarget:()=>window.gameplay?.world?.entities?.[window.gameplay.selected]||null}):null;
window.worldPreview.ownerBindGate=()=>window.monsterStunUI?.busy?'请先结束昏迷术选择':(window.ownerWeakenUI?.busy||window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy))||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||(window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.selfEvasionUI?.busy||window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.ownerBindUI=window.OwnerBindUI?new window.OwnerBindUI({live,ownerMotionEnvelope:currentOwnerEnvelope,ownerBindGate:()=>window.worldPreview.ownerBindGate(),getTarget:()=>window.gameplay?.world?.entities?.[window.gameplay.selected]||null}):null;
// Preserve the normal close handler; only previews are cancelled, never sent intents.
if(window.gameplay.skillPanel){
 const panel=window.gameplay.skillPanel,close=panel.onClose;
 panel.onClose=()=>{close?.call(panel);window.ownerWeakenUI?.cancel();window.ownerBindUI?.cancel()};
}
window.worldPreview.areaStunGate=()=>(window.areaHealUI?.busy||window.areaDamageUI?.busy)||(window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||(window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.selfEvasionUI?.busy||window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.areaStunUI=window.AreaStunUI?new window.AreaStunUI({live,areaStunGate:()=>window.worldPreview.areaStunGate(),getTarget:()=>window.gameplay?.world?.entities?.[window.gameplay.selected]||null}):null;
window.worldPreview.areaHealGate=()=>[window.areaDamageUI,window.areaStunUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.areaHealUI=window.AreaHealUI?new window.AreaHealUI({live,areaHealGate:()=>window.worldPreview.areaHealGate()}):null;
window.worldPreview.areaDamageGate=()=>[window.areaHealUI,window.areaStunUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate();
window.areaDamageUI=window.AreaDamageUI?new window.AreaDamageUI({live,areaDamageGate:()=>window.worldPreview.areaDamageGate(),getTarget:()=>window.gameplay?.world?.entities?.[window.gameplay.selected]||null}):null;
window.worldPreview.petStatItemGate=()=>window.ownerCleanseUI?.busy||window.ownerSnatcherUI?.busy||window.fireballUI?.busy||((window.monsterStunUI?.busy||window.ownerWeakenUI?.busy||window.ownerBindUI?.busy)||(window.areaStunUI?.busy||(window.areaHealUI?.busy||window.areaDamageUI?.busy)))||(window.petHealUI?.busy||window.ownerPetPositiveUI?.busy)||window.selfEvasionUI?.busy||window.growthUI?.busy||window.skillAllocationUI?.busy||window.skillLearningUI?.busy||window.questActionUI?.busy||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate(false,true);
window.petStatItemUI=window.PetStatItemUI?new window.PetStatItemUI({live,gate:()=>window.worldPreview.petStatItemGate(),consumableDelayRemaining:profile=>window.gameplay?.consumableDelayRemaining(profile)??null}):null;
window.worldPreview.dyeItemGate=()=>[window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate(false,false,false,true);
window.dyeItemUI=window.DyeItemUI?new window.DyeItemUI({live,dyeItemGate:()=>window.worldPreview.dyeItemGate()}):null;
window.worldPreview.returnScrollGate=()=>[window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate(false,false,false,false,false,true);
window.returnScrollUI=window.ReturnScrollUI?new window.ReturnScrollUI({live,returnScrollGate:()=>window.worldPreview.returnScrollGate()}):null;
window.worldPreview.petTargetGate=()=>[window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate(false,false,false,false,false,false,true);
window.petTargetUI=window.PetTargetUI?new window.PetTargetUI({live,
 monsterName:resource=>window.gameplay?.name(resource),
 pickMonster:(world,m)=>{
  const game=window.gameplay;
  if(!live.ready||liveWorld!==world||game?.world!==world||world.entities[m.key]!==m||
     game.busy||game.attackFlight||game.attackUncertain||game.fighting.size)return false;
  game.generation++;game.chooseMonster(m.key);game.paint();return true;
 },
 petTargetGate:()=>window.worldPreview.petTargetGate(),getTarget:()=>{const e=window.gameplay?.world?.entities?.[window.gameplay.selected];return e?.kind===4?{kind:4,id:e.id,generation:e.entry_generation,resource:e.resource}:null}}):null;
window.worldPreview.petPositiveGate=()=>[window.petTargetUI,window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate(false,false,false,false,false,false,false,true);
window.petPositiveUI=window.PetPositiveUI?new window.PetPositiveUI({live,petPositiveGate:()=>window.worldPreview.petPositiveGate()},document):null;
function paintReturnScrollSource(){
 const b=el('inventory-use-return-scroll'),ui=window.returnScrollUI,s=window.gameplay?.inventorySelection,r=s?.expected;
 if(b)b.disabled=!ui||!s||!ui.canSelectSource(s.source_slot,r);
}
if(el('inventory-use-return-scroll'))el('inventory-use-return-scroll').onclick=()=>{const s=window.gameplay?.inventorySelection;if(s&&window.returnScrollUI?.selectSource(s.source_slot,s.expected)){el('return-scroll-panel').scrollIntoView({block:'nearest'});el('return-scroll-confirm').focus({preventScroll:true})}};
window.worldPreview.enchantGate=()=>[window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate(false,false,false,false,true);
window.equipmentEnchantUI=window.EquipmentEnchantUI?new window.EquipmentEnchantUI({live,enchantGate:()=>window.worldPreview.enchantGate()}):null;
window.worldPreview.synergyGate=()=>{if(!window.worldPreview.equipmentStationary())return '请停止移动并等待服务器位置确认';return [window.ownerCleanseUI,window.ownerSnatcherUI,window.fireballUI,window.monsterStunUI,window.ownerWeakenUI,window.ownerBindUI,window.areaStunUI,window.areaHealUI,window.areaDamageUI,window.petHealUI,window.ownerPetPositiveUI,window.selfEvasionUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI].some(ui=>ui?.busy)||window.gameplay?.skillPanel?.selected?'请先结束其它角色或技能选择':allocationSharedGate(false,false,false,false,false,false,false,false,true);};
window.synergyUpgradeUI=window.SynergyUpgradeUI?new window.SynergyUpgradeUI({live,synergyGate:()=>window.worldPreview.synergyGate()}):null;
window.petUI.configurePocketDrag({gate:()=>window.worldPreview.selfEvasionGate(),summonElement:el('pet-summon-slots'),
 onPreview:()=>{el('pet-move-panel').scrollIntoView({block:'nearest'});el('pet-move-confirm').focus({preventScroll:true})},
 onSummonPreview:()=>{el('pet-summon-panel').scrollIntoView({block:'nearest'});el('pet-summon-confirm').focus({preventScroll:true})}});
function paintDyeSource(){
 const b=el('inventory-use-dye'),ui=window.dyeItemUI,s=window.gameplay?.inventorySelection;
 if(b)b.disabled=!ui||ui.busy||!!ui.gate()||!s||!ui.getProfile(s.expected?.item)||s.expected.count!==1||['option','option_level','duration','synergy','synergy_level'].some(k=>s.expected[k]!==0);
}
if(el('inventory-use-dye'))el('inventory-use-dye').onclick=()=>{const s=window.gameplay?.inventorySelection;if(s&&window.dyeItemUI?.selectSource(s.source_slot,s.expected))el('dye-item-confirm').focus()};
function paintPetStatSource(){
 const b=el('inventory-use-pet'),ui=window.petStatItemUI,s=window.gameplay?.inventorySelection;
 if(b)b.disabled=!ui||ui.busy||!!ui.gate()||!s||!ui.sources().some(x=>x.slot===s.source_slot&&Object.keys(x).every(k=>x[k]===s.expected[k]));
}
el('inventory-use-pet').onclick=()=>{const s=window.gameplay?.inventorySelection;if(s&&window.petStatItemUI?.selectSource(s.source_slot,s.expected))el('pet-stat-item-target').focus()};
window.quickbarIntegration=window.QuickbarIntegration?new window.QuickbarIntegration(window.worldPreview,el('quickbar')):null;
window.Experience?.quickbar();
window.inventoryDragUI=window.InventoryDragUI?new window.InventoryDragUI({
 live,gameplay:window.gameplay,transfer:window.inventoryTransferUI,
 element:el('bag-grid'),panel:el('bag-panel'),gate:()=>window.worldPreview.selfEvasionGate(),
 onPreview:mode=>{const input=el(mode==='move'?'inventory-move':mode==='swap'?'inventory-transfer-confirm':'inventory-transfer-count');input.focus({preventScroll:true})}
}):null;
// Capture original paints once. Each completion repaints siblings directly;
// legacy sibling notifications during this pass are already covered.
const actionUIs=[window.storageUI,window.npcUI,window.shopUI,window.shopSaleUI,window.equipmentUI,window.growthUI,window.skillAllocationUI,window.skillLearningUI,window.questActionUI,window.selfEvasionUI,
 window.petUI,window.petReviveUI,window.petSynthesisUI,window.petReviveScrollUI,window.gameplay,
 window.inventoryTransferUI,window.starterRewardUI];
if(window.petReviveAllUI)actionUIs.push(window.petReviveAllUI);
if(window.petEquipmentUI)actionUIs.push(window.petEquipmentUI);
if(window.petUnequipUI)actionUIs.push(window.petUnequipUI);
if(window.heroRevivalUI)actionUIs.push(window.heroRevivalUI);
if(window.petHealUI)actionUIs.push(window.petHealUI);
if(window.ownerPetPositiveUI)actionUIs.push(window.ownerPetPositiveUI);
if(window.ownerCleanseUI)actionUIs.push(window.ownerCleanseUI);
if(window.ownerSnatcherUI)actionUIs.push(window.ownerSnatcherUI);
if(window.fireballUI)actionUIs.push(window.fireballUI);
if(window.monsterStunUI)actionUIs.push(window.monsterStunUI);
if(window.ownerWeakenUI)actionUIs.push(window.ownerWeakenUI);
if(window.ownerBindUI)actionUIs.push(window.ownerBindUI);
if(window.areaStunUI)actionUIs.push(window.areaStunUI);
if(window.areaHealUI)actionUIs.push(window.areaHealUI);
if(window.areaDamageUI)actionUIs.push(window.areaDamageUI);
if(window.petStatItemUI)actionUIs.push(window.petStatItemUI);
if(window.dyeItemUI)actionUIs.push(window.dyeItemUI);
if(window.returnScrollUI)actionUIs.push(window.returnScrollUI);
if(window.petTargetUI)actionUIs.push(window.petTargetUI);
if(window.petPositiveUI)actionUIs.push(window.petPositiveUI);
if(window.equipmentEnchantUI)actionUIs.push(window.equipmentEnchantUI);
if(window.synergyUpgradeUI)actionUIs.push(window.synergyUpgradeUI);
window.battleHUD=window.BattleHUD?.mount(window.gameplay);
const actionPaints=actionUIs.map(ui=>ui.paint.bind(ui));
function paintTargetSkillTitles(){
 for(const [id,name,ui] of [['owner-cleanse-title','解毒术',window.ownerCleanseUI],['owner-snatcher-title','抢夺术',window.ownerSnatcherUI],['fireball-title','火球术',window.fireballUI],['monster-stun-title','昏迷术',window.monsterStunUI],['owner-weaken-title','虚弱术',window.ownerWeakenUI],['owner-bind-title','束缚术',window.ownerBindUI],['area-stun-title','群体昏迷术',window.areaStunUI],['area-heal-title','群体治疗术',window.areaHealUI],['area-damage-title','爆裂火焰',window.areaDamageUI]]){
  const node=el(id),profile=ui?.getProfile?.();if(node)node.textContent=name+(profile?` · ${profile.level}级`:'');
 }
}
let actionPainting=false;
let motionPaintQueued=false,motionPaintContext=null;
function canShareMotionPaint(){
 if(!live.ready||!liveWorld||typeof window.requestAnimationFrame!=='function')return false;
 // Some paints revoke invalid selections even when their panel is hidden.
 // Keep those checks (and all pending/unknown locks) on the event stack.
 const drag=window.inventoryDragUI;
 if(drag?.drag||drag?.preview||window.gameplay?.inventoryMoveGuard||
    window.inventoryTransferUI?.localBusy?.()||window.shopUI?.locked?.())return false;
 // The attack already painted its lock synchronously. Movement cannot
 // acknowledge it. Repaint its controls once per frame until a receipt,
 // invalidation or another UI intent forces an immediate group refresh.
 const game=window.gameplay,flight=game?.attackFlight;
 const attacking=flight&&flight.world===liveWorld&&flight.epoch===live.epoch&&
  flight.stream===live.generation&&!flight.settled&&!flight.cancelled&&
  !game.attackUncertain&&!game.statItemBusy&&typeof flight.target==='string'&&flight.target===game.selected;
 return !actionUIs.some(ui=>(ui.busy&&!(ui===game&&attacking))||ui.choice||ui.draft||ui.selection||ui.gesture||
  ui.itemSelection||ui.sourceItem||ui.pocketDrag||ui.queryBinding||ui.resultBinding||
  ui.inventorySelection||ui.preview&&typeof ui.preview!=='function');
}
function requestMotionPaint(){
 if(!motionPaintContext||motionPaintContext.world!==liveWorld||
    motionPaintContext.epoch!==live.epoch||motionPaintContext.generation!==live.generation)
  motionPaintContext={world:liveWorld,epoch:live.epoch,generation:live.generation};
 if(motionPaintQueued)return;
 motionPaintQueued=true;
 window.requestAnimationFrame(()=>{
  motionPaintQueued=false;
  const context=motionPaintContext;
  motionPaintContext=null;
  if(context&&live.ready&&context.world===liveWorld&&context.epoch===live.epoch&&
     context.generation===live.generation)paintActionGroup();
 });
}
function paintActionGroup(){
 if(actionPainting)return;
 // An intervening receipt, user gesture or phase change already repaints
 // the full group, including its latest movement-dependent controls.
 motionPaintContext=null;
 actionPainting=true;
 try{
  // Earlier siblings read the scroll's busy flag before its own paint.
  window.returnScrollUI?.revokeStalePreview?.();
  for(const paint of actionPaints)paint();
  window.quickbarIntegration?.paint();window.inventoryDragUI?.paint();paintPetStatSource();paintDyeSource();
  paintReturnScrollSource();paintTargetSkillTitles();window.battleHUD?.paint();
 }finally{actionPainting=false}
}
for(const [index,ui] of actionUIs.entries())ui.paint=()=>{
 if(actionPainting)return;
 const batch=typeof liveEvent==='function'?liveEvent.paintBatch:null;
 if(!batch)return paintActionGroup();
 // Except for idle motion, keep this handler's qualification/preview checks
 // synchronous and flush siblings before liveEvent returns.
 batch.dirty=true;
 if(batch.motion)return;
 actionPainting=true;
 try{return actionPaints[index]()}finally{actionPainting=false}
};
// These subpanels consume serials on every event. QuestActionUI.paint
// already refreshes both, so defer their duplicate DOM writes only.
for(const panel of [window.questHandoffUI,window.npc300GuidanceUI]){
 if(!panel?.paint)continue;
 const paint=panel.paint.bind(panel);
 panel.paint=()=>{
  const batch=typeof liveEvent==='function'?liveEvent.paintBatch:null;
  if(!actionPainting&&batch?.motion&&!panel.busy&&!panel.draft){batch.dirty=true;return}
  return paint();
 };
}
// Drag validation is not part of the group wrapper. Its event handler still
// advances the stream cursor, but idle movement needn't rewrite 80 slots.
if(window.inventoryDragUI){
 const drag=window.inventoryDragUI,paint=drag.paint.bind(drag);
 drag.paint=()=>{
  const batch=typeof liveEvent==='function'?liveEvent.paintBatch:null;
  if(!actionPainting&&batch?.motion&&!drag.drag&&!drag.preview){batch.dirty=true;return}
  return paint();
 };
}
window.quickbarIntegration?.paint();window.inventoryDragUI?.paint();paintPetStatSource();paintDyeSource();paintReturnScrollSource();paintTargetSkillTitles();window.battleHUD?.paint();
function loop(time){if(last!==null&&!paused){accumulator+=Math.min(time-last,200);while(accumulator>=25){sim.tick(25);window.gameplay?.stepForest();for(const r of remoteActors.values())r.tick(25);window.remotePresence?.stepCasts?.();lowFireball?.step25ms(currentLowFireballBinding());window.monsterStunPresentation?.targetCompletedCheck(currentStunBinding());window.areaStunPresentation?.targetCompletedCheck(currentAreaStunBindings());window.areaHealPresentation?.targetCompletedCheck(currentAreaHealBindings());window.areaDamagePresentation?.step25ms(currentAreaDamageBindings());window.ownerWeakenPresentation?.step25ms(currentWeakenBinding());window.ownerBindPresentation?.step25ms(currentBindBinding());window.ownerSnatcherPresentation?.step25ms(currentSnatcherBinding());window.ownerSpeedPresentation?.step25ms(currentSpeedBinding());window.ownerHastePresentation?.step25ms(currentHasteBinding());window.ownerShieldPresentation?.step25ms(currentShieldBinding());window.petTargetPresentation?.step25ms(currentPetTargetBindings());window.petFamilyPresentation?.step25ms(currentPetTargetBindings());window.petPositivePresentation?.step25ms(currentPetPositiveBindings());accumulator-=25}}last=time;frames++;if(time-fpsStart>=1000){fps=Math.round(frames*1000/(time-fpsStart));frames=0;fpsStart=time}render();recordWalkFrame();requestAnimationFrame(loop)}
requestAnimationFrame(loop);
live.resumeIfRequested().catch(e=>networkStatus('同步尚未完成：'+e.message));
}catch(e){el('status').textContent='资源加载失败：'+e.message;console.error(e)}
})();
