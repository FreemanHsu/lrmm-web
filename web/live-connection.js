/* Loopback gateway adapter. Game credentials and tickets never enter this page. */
(function(root){
'use strict';
const phaseNames={offline:'已下线',login:'独立登录中',characters:'读取角色列表',selecting:'请选择要进入游戏的角色',entering:'同步入图状态',transitioning:'正在切图，等待服务器重新同步',online:'独立会话在线',reconnecting:'连接中断，正在重新登录',failed:'重试已停止，请检查测试服后重新登录'};
const resumeKey='lrmm.resume.1707.v1';
const movementKey='lrmm.movement-pending.1707.v1';
const movementPaths=new Set(['/api/move','/api/move-actor','/api/move-members']);
const writeMayHaveStarted=new Set([...movementPaths,'/api/attack','/api/stop','/api/guild/chat','/api/guild/store']);
const movementRecoveryPaths=new Set(['/api/logout','/api/characters/cancel','/api/resync','/api/login','/api/characters/select','/api/characters/templates']);
const ownerError=()=>{throw Error('Invalid owner pet state')};
const object=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
const integer=(value,min,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(value)&&value>=min&&value<=max;
// Only the pre-write dispatcher can prove a stale target rejected this member.
// A generic 409 can also follow a write. Never infer delivery from UI text.
function attackNotSent(data,value){
 const expected=data.expected_target;
 return value?.reason==='attack_target_changed'&&value.sent===false&&
  integer(data.epoch,1)&&value.epoch===data.epoch&&
  typeof data.target==='string'&&/^4:\d+$/.test(data.target)&&value.target===data.target&&
  integer(expected?.resource,1,65535)&&value.resource===expected.resource&&
  integer(expected.entry_generation,1)&&value.entry_generation===expected.entry_generation&&
  integer(data.actor,0,3)&&value.actor===data.actor&&
  (data.actor===3?value.generation===null:integer(data.generation,1)&&value.generation===data.generation);
}
const copy=value=>JSON.parse(JSON.stringify(value));
function ownerActor(actor){
 if(!object(actor)||!integer(actor.slot,1,3)||!integer(actor.generation,1)||!integer(actor.motion_revision,0)
  ||('active_slot' in actor&&actor.active_slot!==actor.slot-1)
  ||![actor.cell,actor.target].every(cell=>Array.isArray(cell)&&cell.length===2&&cell.every(v=>integer(v,0,255))))ownerError();
}
function ownerRoster(pets,motion){
 if(!object(pets))ownerError();
 const active=new Map();
 for(const [key,row] of Object.entries(pets)){
  if(!object(row)||!integer(row.storage,0,1)||!integer(row.slot,0,row.storage===0?2:19)
   ||key!==`${row.storage}:${row.slot}`||!integer(row.generation,1))ownerError();
  if(row.storage===0)active.set(row.slot+1,row.generation);
 }
 for(const [slot,actor] of motion){
  if(slot===0)continue;
  ownerActor(actor);
  if(actor.slot!==slot||active.get(slot)!==actor.generation)ownerError();
  active.delete(slot);
 }
 if(active.size)ownerError();
}
// 0xBD also advances the roster revision while pets regain HP/MP on a walk.
// Preserve a route only across consecutive single-stat increases. This is
// independent of movement acknowledgements and never changes asset guards.
function petRecovery(before,e){
 if(e.opcode!==0xbd||e.actors_added.length||e.actors_removed.length||e.pending_cancelled_slots.length||
    Object.keys(before).length!==Object.keys(e.pets).length)return false;
 let changed=false;
 for(const [key,p] of Object.entries(e.pets)){
  const old=before[key];
  if(!old)return false;
  if(old.projection_revision===p.projection_revision){
   if(JSON.stringify(old)!==JSON.stringify(p))return false;
   continue;
  }
  if(changed||p.storage!==0||p.variant!==0||p.provenance!=='stat_delta'||p.stats_current!==true||
     !integer(old.projection_revision,0)||p.projection_revision!==old.projection_revision+1||
     ![p,old].every(r=>Array.isArray(r.stats)&&r.stats.length===14&&r.stats.every(n=>integer(n,0,65535))&&
      r.hp===r.stats[10]&&r.hp>0&&r.hp<=r.stats[12]&&r.stats[11]<=r.stats[13]))return false;
  const index=p.hp>old.hp?10:11;
  if(p.stats[index]<=old.stats[index])return false;
  const stats=old.stats.slice();stats[index]=p.stats[index];
  const expected={...old,stats,hp:stats[10],provenance:'stat_delta',projection_revision:p.projection_revision};
  if(JSON.stringify(expected)!==JSON.stringify(p))return false;
  changed=true;
 }
 return changed;
}
class LiveConnection {
 constructor(onState,onUpdate,onStatus,onEvent=()=>{}){Object.assign(this,{onState,onUpdate,onStatus,onEvent,source:null,ready:false,metrics:[],lastId:0,generation:0,offset:0,pending:new Set(),received:[],motion:new Map(),ownerRevision:null,ownerPets:{},epoch:0,slots:[],queue:Promise.resolve()});this.collision=root.MapCollision&&root.MAP_WORLDS?new root.MapCollision.Store(root.MAP_WORLDS):null;this.movementStorageAvailable=true;this.movementUncertain=this.readMovementPending()}
 movementRecoveryMessage(){return '移动结果待核对，同会话同步不会解除；请正常退出并重新登录。'+(this.movementStorageAvailable?'':'当前页面无法保存待核对标记，刷新前请先正常退出。')}
 readMovementPending(){
  try{if(!root.sessionStorage)throw Error('storage unavailable');const raw=root.sessionStorage.getItem(movementKey);if(raw!==null&&/^(0|[1-9][0-9]*)$/.test(raw)&&integer(Number(raw),0))return {epoch:Number(raw)}}
  catch(_){this.movementStorageAvailable=false}
  return null;
 }
 markMovementPending(epoch){
  const marker={epoch};this.movementUncertain=marker;
  try{if(!root.sessionStorage)throw Error('storage unavailable');root.sessionStorage.setItem(movementKey,String(epoch))}
  catch(_){this.movementStorageAvailable=false}
  return marker;
 }
 clearMovementPending(marker){
  if(this.movementUncertain!==marker)return;
  this.movementUncertain=null;
  try{if(!root.sessionStorage)throw Error('storage unavailable');if(root.sessionStorage.getItem(movementKey)===String(marker.epoch))root.sessionStorage.removeItem(movementKey)}
  catch(_){this.movementStorageAvailable=false}
 }
 requireMovementKnown(){if(this.movementUncertain)throw Error(this.movementRecoveryMessage())}
 // Only same-tab user intent survives reload; credentials and game state do not.
 resumeRequested(){try{return root.sessionStorage?.getItem(resumeKey)==='1'}catch(_){return false}}
 setResumeRequested(requested,generation=this.generation){
  if(generation!==this.generation)return;
  try{if(requested)root.sessionStorage?.setItem(resumeKey,'1');else root.sessionStorage?.removeItem(resumeKey)}catch(_){}
 }
 resumeIfRequested(){
  if(this.resumePromise)return this.resumePromise;
  // Startup must never replace a connection already chosen by the user.
  if(this.generation!==0||!this.resumeRequested())return this.resumePromise=Promise.resolve(false);
  const attaching=this.attach(),generation=this.generation;
  return this.resumePromise=attaching.then(()=>generation===this.generation,error=>{
   if(generation!==this.generation)return false;
   throw error;
  });
 }
 bridgeNow(){return performance.now()+this.offset}
 async get(path,valid=()=>true){
  const generation=this.generation,begin=performance.now();
  const response=await fetch(path,{cache:'no-store'});
  if(!response.ok)throw Error('本机协议网关不可用');
  const data=await response.json();
  if(data.bridge_ms&&generation===this.generation&&valid())this.offset=data.bridge_ms-(begin+performance.now())/2;
  return data;
 }
 async post(path,data){
  if(this.movementUncertain&&!movementRecoveryPaths.has(path))this.requireMovementKnown();
  this.beforePost?.(path,data);
  const options={method:'POST',headers:{'Content-Type':'application/json','X-Bridge-Token':this.token},body:JSON.stringify(data)},moving=movementPaths.has(path);
  if(moving&&!integer(data?.epoch,0))throw Error('无效移动会话');
  // Local guards run before registration. HTTP errors can follow socket writes.
  const marker=moving?this.markMovementPending(data.epoch):null,standalone=this.mode==='standalone';
  if(marker&&!this.movementStorageAvailable)this.onStatus(this.movementRecoveryMessage());
  try{
   const r=await fetch(path,options),value=await r.json();
   if(!r.ok){
    const error=Error(value.error||'协议网关拒绝请求');
    if(!writeMayHaveStarted.has(path)&&!(['/api/guild/charter','/api/guild/duty','/api/guild/transfer','/api/guild/admission','/api/guild/departure','/api/guild/invite'].includes(path)&&data.token!=null))error.serverRejected=true;
    if(standalone&&path==='/api/attack'&&r.status===409&&attackNotSent(data,value)){
     error.serverRejected=true;error.attackTargetChanged=true;
    }
    throw error;
   }
   if(moving){
    if(!integer(value?.request_id,0)||standalone&&value.epoch!==data.epoch)throw Error('移动回执不完整');
    if(path==='/api/move-members'){
     const slots=data.actors.map(a=>a.slot),written=value.written_slots,waiting=value.waiting_slots;
     if(value.atomic!==false||!Array.isArray(written)||JSON.stringify(written)!==JSON.stringify(slots)||!Array.isArray(waiting)||new Set(waiting).size!==waiting.length||waiting.some(slot=>!slots.includes(slot)))throw Error('所选成员移动回执不完整，可能部分发送');
    }
    this.clearMovementPending(marker);
   }
   return value;
  }catch(error){
   if(marker&&this.movementUncertain===marker){this.onStatus(this.movementRecoveryMessage());throw Error(`${error.message}；${this.movementRecoveryMessage()}`)}
   throw error;
  }
 }
 collisionCheck(check){
  try{return check()}catch(error){
   this.ready=false;this.pending.clear();if(this.collision)this.collision.status='invalid';
   this.onEvent({type:'phase',phase:'failed'});this.onStatus(error.message);throw error;
  }
 }
 async sync(state,generation,valid=()=>true){
  if(generation!==this.generation||!valid())return;
  // A snapshot is the baseline for owner deltas. Validate before changing even
  // readiness or pending state, and detach it from onState's input object.
  let ownerRevision=null,ownerPets={},latest=state.latest;
  // A transitioning snapshot may retain the retiring world. Only ready
  // snapshots can establish the entry binding for roster and motion events.
  const ownerBound=!!(state.ready&&state.world&&Object.hasOwn(state.world,'pet_roster_entry_generation'));
  if(ownerBound&&(!integer(state.entry_generation,1)||state.world.pet_roster_entry_generation!==state.entry_generation||
     !Object.hasOwn(state.world,'pet_roster_revision')||
     state.world.map_collision!==undefined&&state.world.map_collision?.entry_generation!==state.entry_generation||
     state.map!==undefined&&state.map!==state.world.map))ownerError();
  if(state.world&&Object.hasOwn(state.world,'pet_roster_revision')){
   ownerRevision=state.world.pet_roster_revision;
   if(!integer(ownerRevision,0)||!Array.isArray(latest)||latest.some(u=>!object(u)||!integer(u.slot,0,3))
    ||new Set(latest.map(u=>u.slot)).size!==latest.length)ownerError();
   ownerRoster(state.world.pets,new Map(latest.map(u=>[u.slot,u])));
   ownerPets=copy(state.world.pets);latest=copy(latest);
  }
  const map=state.map||state.world?.map;
  if(state.ready&&root.Frontier?.has(map)&&!root.MAP_WORLDS[map]){
   if(this.collision?.context&&state.epoch<this.collision.context.epoch)return;
   this.ready=false;
   this.onStatus('正在加载 '+root.FRONTIER_MAPS[map].label+'…');
   await root.Frontier.load(map);
   if(generation!==this.generation||!valid())return;
  }
  if(this.collisionCheck(()=>this.collision?.snapshot(state))===false)return;
  this.entryGeneration=state.entry_generation;this.mode=state.mode||'legacy';this.epoch=state.epoch||0;this.ready=false;this.pending.clear();this.metrics=state.metrics;this.received=[];
  this.ownerBound=ownerBound;this.ownerRevision=ownerRevision;this.ownerPets=ownerPets;this.recoverySince=ownerRevision;
  this.slots=latest.map(u=>u.slot).sort((a,b)=>a-b);
  this.targets=new Map(latest.map(u=>[u.slot,u.target]));
  this.motion=new Map(latest.map(u=>[u.slot,u]));
  this.motionTargetsSeen=new Set(latest.filter(u=>u.slot===0).map(u=>JSON.stringify(u.target)));
  this.clockAnchor=state.world?.clock||this.metrics.reduce((a,b)=>!a||b.rtt_ms<a.rtt_ms?b:a,null);
  if(state.phase==='offline')this.setResumeRequested(false,generation);
  this.onEvent({type:'phase',phase:state.phase||(state.ready?'online':'offline'),state});
  if(state.ready){
   if(!this.clockAnchor)throw Error('缺少服务器时钟同步');
   const collisionContext=this.collision?.context;
   const current=()=>generation===this.generation&&valid()&&this.collision?.context===collisionContext&&this.collision?.status!=='invalid';
   await this.onState(state,current);
   if(!current())return;
   if(state.world&&integer(state.epoch,0)){
    if(this.movementUncertain&&this.movementUncertain.epoch!==state.epoch){this.clearMovementPending(this.movementUncertain);this.movementNotice=''}
    if(this.movingPost&&this.movingPost.epoch!==state.epoch)this.movingPost=null;
   }
   this.ready=true;this.onEvent({type:'ready'});this.onStatus((this.mode==='standalone'?'独立登录成功 · 原客户端无需运行':'已连接旧版会话桥接')+(this.movementNotice?' · '+this.movementNotice:'')+(this.movementUncertain?' · '+this.movementRecoveryMessage():''));
  }else this.onStatus(phaseNames[state.phase]||'等待原客户端校准');
 }
 enqueue(fn,generation){this.queue=this.queue.then(()=>generation===this.generation?fn():null).catch(e=>{if(generation===this.generation){this.ready=false;this.onEvent({type:'phase',phase:'failed'});this.onStatus(e.message)}});return this.queue}
 async connect({selectCharacter=false}={}){
  if(typeof selectCharacter!=='boolean')throw Error('无效选角登录方式');
  this.close();const generation=this.generation;const config=await this.get('/api/config');if(generation!==this.generation)return;
  this.token=config.token;this.mode=config.mode||'legacy';
  if(this.mode==='standalone'){this.setResumeRequested(true,generation);await this.post('/api/login',selectCharacter?{select_character:true}:{});}
  else if(selectCharacter)throw Error('当前连接模式不支持独立选角');
  if(generation!==this.generation)return;
  this.openEvents(generation);
 }
 async attach(){
  this.close();const generation=this.generation;
  this.onEvent({type:'phase',phase:'reconnecting'});this.onStatus('正在同步当前连接，不会重新登录');
  const config=await this.get('/api/config');if(generation!==this.generation)return;
  this.token=config.token;this.mode=config.mode||'legacy';
  if(this.mode==='standalone')this.setResumeRequested(true,generation);
  this.openEvents(generation);
 }
 openEvents(generation,attempt=0){
  if(generation!==this.generation)return;
  const source=new EventSource('/api/events');this.source=source;let initialized=false,buffer=[],revision=0;
  source.onopen=()=>{
   const version=++revision;initialized=false;buffer=[];
   const valid=()=>generation===this.generation&&version===revision&&source===this.source;
   return this.enqueue(async()=>{
    if(!valid())return;
    try{
    const state=await this.get('/api/state',valid);if(!valid())return;
    this.lastId=state.last_event_id;await this.sync(state,generation,valid);if(!valid())return;
    initialized=true;attempt=0;const queued=buffer;buffer=[];
    for(const e of queued){if(!valid())return;await this.event(e,generation,valid)}
    }catch(error){
     if(!valid())return;
     revision++;initialized=false;buffer=[];source.close();this.ready=false;this.pending.clear();
     const retry=attempt<5;this.onEvent({type:'phase',phase:retry?'reconnecting':'failed'});
     this.onStatus(retry?'页面状态同步失败，正在重试：'+error.message:'页面状态同步失败，请重新连接：'+error.message);
     if(retry)this.reconnectTimer=setTimeout(()=>this.openEvents(generation,attempt+1),Math.min(8000,250*2**attempt));
    }
   },generation);
  };
  source.onmessage=e=>{if(generation!==this.generation||source!==this.source)return;const value=JSON.parse(e.data),version=revision;const valid=()=>generation===this.generation&&version===revision&&source===this.source;if(!initialized)buffer.push(value);else this.enqueue(()=>this.event(value,generation,valid),generation)};
  source.onerror=()=>{if(generation!==this.generation||source!==this.source)return;revision++;initialized=false;buffer=[];this.ready=false;this.pending.clear();this.onEvent({type:'phase',phase:'reconnecting'});this.onStatus('页面连接中断，暂停移动；恢复后重新同步')};
 }
 async event(e,generation=this.generation,valid=()=>true){
  if(generation!==this.generation||!valid())return;
  // Slot and generation can repeat after loading a map. Reject a stale
  // envelope before advancing the cursor or clearing an outstanding move.
  if((e.type==='owner_pets'||e.type==='wire_update'||e.type==='update')&&
     (this.ownerBound||Object.hasOwn(e,'entry_generation'))&&
     (!this.ready||e.epoch!==this.epoch||!integer(e.entry_generation,1)||e.entry_generation!==this.entryGeneration))return;
  if(e.type==='map_collision'){
   if(e.id<=this.lastId||e.epoch!==this.epoch)return;
   if(this.collisionCheck(()=>this.collision?.event(e.collision,e.epoch))){this.lastId=e.id;if(this.ready)this.onEvent(e)}
   return;
  }
  if(e.type==='owner_pets'){
   if(e.id<=this.lastId||!this.ready||e.epoch!==this.epoch||this.ownerRevision===null)return;
   if(!integer(e.revision,0))ownerError();
   if(e.revision<=this.ownerRevision)return;
   if(![e.actors_added,e.actors_removed,e.pending_cancelled_slots].every(Array.isArray))ownerError();
   const motion=new Map(this.motion),removed=new Set(),added=new Set(),cancelled=new Set();
   for(const actor of e.actors_removed){
    if(!object(actor)||!integer(actor.slot,1,3)||!integer(actor.generation,1)||removed.has(actor.slot)
     ||motion.get(actor.slot)?.generation!==actor.generation)ownerError();
    removed.add(actor.slot);motion.delete(actor.slot);
   }
   for(const actor of e.actors_added){
    ownerActor(actor);
    if(added.has(actor.slot)||motion.has(actor.slot)
     ||(removed.has(actor.slot)&&actor.generation<=this.motion.get(actor.slot).generation))ownerError();
    added.add(actor.slot);motion.set(actor.slot,actor);
   }
   for(const slot of e.pending_cancelled_slots){
    if(!integer(slot,1,3)||!removed.has(slot)||cancelled.has(slot))ownerError();
    cancelled.add(slot);
   }
   ownerRoster(e.pets,motion);
   for(const [key,row] of Object.entries(e.pets)){
    const old=this.ownerPets[key];
    if(row.storage===0&&old?.generation===row.generation&&old.resource!==row.resource)ownerError();
   }
   const pets=copy(e.pets);
   for(const slot of added)motion.set(slot,copy(motion.get(slot)));
   this.motion=motion;this.targets=new Map([...motion].map(([slot,actor])=>[slot,actor.target]));
   if(e.revision!==this.ownerRevision+1||!petRecovery(this.ownerPets,e))this.recoverySince=e.revision;
   this.slots=[...motion.keys()].sort((a,b)=>a-b);this.ownerRevision=e.revision;this.ownerPets=pets;
   // Local waits can precede POST delivery or differ from the server's pending
   // set. Every retired actor cancels its local wait, without acknowledging it.
   for(const slot of removed)this.pending.delete(slot);
   this.lastId=e.id;this.onEvent(e);return;
  }
  if(e.id<=this.lastId)return;this.lastId=e.id;
  if(e.epoch!==undefined&&e.epoch<this.epoch)return;
  if(e.type==='pet_position_uncertain'){
   const m=this.motion.get(e.slot);
   if(!this.ready||e.epoch!==this.epoch||!integer(e.entry_generation,1)||e.entry_generation!==this.entryGeneration||
      !integer(e.slot,1,3)||!integer(e.generation,1)||!m||m.generation!==e.generation||
      !integer(e.motion_revision,1)||e.motion_revision<=m.motion_revision)return;
   // No movement, acknowledgement, or pending-slot change. A genuine later
   // same-generation 76 can establish a new stationary position.
   this.motion.set(e.slot,{...m,motion_revision:e.motion_revision,
    position_valid:false,position_requires_resync:true,position_source:'pet_attack'});
   this.onEvent(e);return;
  }
  if(['owner_motion_eligibility','consumable_delay_state','character_color','hero_revival','chat_state','party_state','player_trade','equipment_delta','equipment_operation','pet_equipment_operation','growth_operation','skill_allocation_operation','skill_learning','quest_action','quest_handoff','npc300_guidance','player_growth','player_stats','skills_state','skill_effects','skill_operation','gold','quests_state','nickname','storage_session','storage_operation','storage_purchase_operation','storage_gold_operation','storage_pet_operation','shop_session','shop_sale_session','shop_sale_operation','pet_synthesis_service','synthesis_techniques','pet_synthesis_operation','pet_revive_service','pet_revive_operation','pet_revive_all_operation','pet_revive_scroll_operation','shop_operation','pet_operation','pet_notice'].includes(e.type)&&e.epoch!==this.epoch)return;
  // An unidentifiable result must not replace an outstanding cast or its deadline.
  if(e.type==='skill_operation'&&(typeof e.operation?.request_id!=='string'||!e.operation.request_id.trim()||
     e.operation.epoch!==e.epoch))return;
  if(e.type==='guild_charter'||e.type==='guild_state'||e.type==='battle_feedback'||e.type==='skill_broadcast'||e.type==='skill_area_broadcast'||e.type==='pet_effect_end'){
   if(this.ready&&e.epoch===this.epoch&&integer(this.entryGeneration,1)&&e.entry_generation===this.entryGeneration)this.onEvent(e);
   return;
  }
  if(e.type==='character_color'&&(e.channel!==0||!integer(e.color,0,65535)))return;
  if(['return_scroll_operation','pet_target_operation','pet_target_state','pet_positive_operation','pet_positive_state'].includes(e.type)){
   // This receipt spans a normal map entry, never a previous event stream.
   if(e.epoch!==this.epoch)return;
   this.onEvent(e);return;
  }
  if(e.type==='starter_reward'){
   // Durable intent history is independent of world readiness. Its envelope
   // must still belong to the current stream/epoch, never the original action.
   if(e.epoch!==this.epoch)return;
   this.onEvent(e);return;
  }
  if(e.type==='character_selection'){
   if(e.epoch!==this.epoch||e.selection!==null&&e.selection?.epoch!==this.epoch)return;
   this.onEvent(e);return;
  }
  if(e.type==='members_move_unconfirmed'&&e.epoch===this.epoch){
   this.markMovementPending(e.epoch);
   this.movementNotice='所选成员移动可能部分发送。'+this.movementRecoveryMessage();
   this.onEvent(e);this.onStatus(this.movementNotice);return;
  }
  if(e.type==='request'&&e.epoch===this.epoch&&e.source==='selected_members'){
   const token=this.pending.memberMove,rows=token?.data.actors;
   if(token&&token.generation===this.generation&&JSON.stringify(e.slots)===JSON.stringify(rows.map(a=>a.slot))&&JSON.stringify(e.targets)===JSON.stringify(rows.map(a=>a.target)))token.requestId=e.id;
   return;
  }
  if(e.type==='snapshot'){await this.sync(e.state,generation,valid);return}
  if(e.type==='phase'){
   this.epoch=e.epoch;if(e.phase!=='online'){this.collision?.clear();this.ready=false;this.pending.clear();this.motion.clear()}
   const rejected=e.phase==='failed'&&e.reason==='account_rejected';
   if(rejected)this.setResumeRequested(false,this.generation);
   this.onEvent(e);this.onStatus((rejected?'登录服务拒绝了本次认证，已停止重试。请核对本地测试账号配置。':phaseNames[e.phase]||e.phase)+(this.movementNotice?' · '+this.movementNotice:''));return;
  }
  if(e.type==='connection'&&e.status==='closed'){this.collision?.clear();this.ready=false;this.pending.clear();this.onEvent({type:'phase',phase:'offline'});this.onStatus('原客户端已断线');return}
  if(e.type==='wire_update')this.confirmMemberMove(e);
  if(e.type==='wire_update'&&e.slot===0&&Number.isFinite(e.rtt_ms)){
   this.metrics.push({request_id:e.request_id,rtt_ms:e.rtt_ms,received_ms:e.received_ms,server_tick:e.deadline});this.metrics=this.metrics.slice(-40);
  }
  if(e.type==='attack_requested'&&e.actor===3&&this.motion.has(0))Object.assign(this.motion.get(0),{position_valid:false,position_requires_resync:true});
  if(e.type==='update'&&this.ready){
   const current=this.motion.get(e.slot);
   if(!current)return;
   if(current.generation!==undefined&&(e.epoch!==this.epoch||e.generation!==current.generation
    ||!integer(e.motion_revision,0)||e.motion_revision<=(current.motion_revision??0)))return;
   if(current.position_source==='pet_attack'&&e.position_source!=='wire_76')return;
   if(e.slot>0&&e.position_source==='wire_76'){
    ownerActor(e);
    if(e.position_valid===true&&e.cell.some((n,i)=>n!==e.target[i]))return;
   }
   this.motion.set(e.slot,e);if(e.slot===0)this.motionTargetsSeen?.add(JSON.stringify(e.target));this.targets.set(e.slot,e.target);this.onUpdate(e);
   if(this.pending.memberMove)this.confirmMemberMove(e);else this.pending.delete(e.slot);
   this.received.push({...e,applied_bridge_ms:this.bridgeNow()});this.received=this.received.slice(-200);this.onEvent(e)
  }
  else if(['owner_motion_eligibility','consumable_delay_state','character_color','hero_revival','chat_state','party_state','player_trade','entity','entity_removed','entity_state','speed','dialog','npc_session','fare_state','profession_state','npc_blocks','pet','pet_snapshot','inventory','inventory_delta','inventory_operation','equipment_delta','equipment_operation','pet_equipment_operation','growth_operation','skill_allocation_operation','skill_learning','quest_action','quest_handoff','npc300_guidance','player_growth','player_stats','skills_state','skill_effects','skill_operation','gold','quests_state','nickname','storage_session','storage_operation','storage_purchase_operation','storage_gold_operation','storage_pet_operation','shop_session','shop_sale_session','shop_sale_operation','pet_synthesis_service','synthesis_techniques','pet_synthesis_operation','pet_revive_service','pet_revive_operation','pet_revive_all_operation','pet_revive_scroll_operation','shop_operation','pet_operation','system_message','pet_notice','drop','drop_removed','pickup','pickup_requested','pickup_unconfirmed','combat','vitals','attack_requested','attack_stopped'].includes(e.type)&&this.ready)this.onEvent(e);
 }
 serverNow(){const a=this.clockAnchor;return a?(a.server_tick+this.bridgeNow()-a.received_ms+(a.source==='map_entry'?0:a.rtt_ms/2))>>>0:0}
 async move(targets){
  this.requireMovementKnown();
  if(!this.ready)throw Error('连接未就绪，等待重新入图');if(this.pending.size||this.movingPost)throw Error('正在等待上一条移动确认');
  const generation=this.generation,epoch=this.epoch;
  let data={targets,epoch},participants=this.slots;
  if(this.ownerRevision!==null){
   if(!Array.isArray(targets)||targets.length!==this.slots.length||targets.some(p=>!Array.isArray(p)||p.length!==2||p.some(v=>!integer(v,0,255))))throw Error('无效移动目标');
   const actors=[];
   for(const [index,slot] of this.slots.entries()){
    const motion=this.motion.get(slot),pet=slot?this.ownerPets[`0:${slot-1}`]:null;
    if(slot&&(!pet||![0,1].includes(pet.variant)))throw Error('当前宠物形态尚不支持共同移动');
    if(slot&&pet.variant===1)continue;
    if(!motion||!integer(motion.generation,0)||slot&&pet.generation!==motion.generation)throw Error('宠物状态已变化，请重新同步');
    actors.push({slot,generation:motion.generation,target:[...targets[index]]});
   }
   data={actors,epoch};participants=actors.map(a=>a.slot);
  }
  this.pending=new Set(participants.filter(slot=>JSON.stringify(this.targets.get(slot))!==JSON.stringify(targets[this.slots.indexOf(slot)])));
  return this.movePost('/api/move',data,this.pending);
 }
 async moveActor(actor){
  this.requireMovementKnown();
  if(!this.ready||this.ownerRevision===null)throw Error('连接或成员尚未同步');
  if(this.pending.size||this.movingPost)throw Error('正在等待上一条移动确认');
  if(!actor||Object.keys(actor).sort().join(',')!=='generation,slot,target'||!integer(actor.slot,0,3)||!integer(actor.generation,0)||!Array.isArray(actor.target)||actor.target.length!==2||actor.target.some(v=>!integer(v,0,255)))throw Error('无效单成员移动目标');
  const motion=this.motion.get(actor.slot),pet=actor.slot?this.ownerPets[`0:${actor.slot-1}`]:null;
  if(!this.slots.includes(actor.slot)||!motion||motion.generation!==actor.generation||actor.slot&&(!pet||pet.variant!==0||pet.generation!==actor.generation))throw Error('所选成员已变化，请重新选择');
  const generation=this.generation,epoch=this.epoch,copy={slot:actor.slot,generation:actor.generation,target:[...actor.target]};
  this.pending=new Set(JSON.stringify(this.targets.get(actor.slot))===JSON.stringify(copy.target)?[]:[actor.slot]);
  return this.movePost('/api/move-actor',{epoch,actor:copy},this.pending);
 }
 confirmMemberMove(e){
  const expected=this.pending.expected?.get(e.slot),token=this.pending.memberMove;
  if(token&&token.generation===this.generation&&token.epoch===this.epoch&&e.epoch===this.epoch&&expected&&integer(token.requestId,0)&&token.requestId===e.request_id&&expected.generation===e.generation&&integer(e.motion_revision,0)&&e.motion_revision>expected.revision&&JSON.stringify(expected.target)===JSON.stringify(e.target)){
   this.pending.confirmedRevisions.set(e.slot,Math.max(this.pending.confirmedRevisions.get(e.slot)??-1,e.motion_revision));this.pending.delete(e.slot);
  }
 }
 async movePost(path,data,pending){
  const token={generation:this.generation,epoch:this.epoch,pending,path,data,requestId:null};this.movingPost=token;this.movementNotice='';
  if(path==='/api/move-members')pending.memberMove=token;
  try{
   const result=await this.post(path,data);
   if(this.pending===pending&&this.generation===token.generation&&this.epoch===token.epoch){
    token.requestId=result?.request_id;
    if(path==='/api/move-members'&&Array.isArray(result?.waiting_slots))for(const slot of pending)if(!result.waiting_slots.includes(slot))pending.delete(slot);
   }
   return result;
  }catch(error){
   if(this.pending===pending&&this.generation===token.generation&&this.epoch===token.epoch)pending.clear();
   throw error;
  }finally{if(this.movingPost===token)this.movingPost=null}
 }
 async moveMembers(actors){
  this.requireMovementKnown();
  if(!this.ready||this.ownerRevision===null)throw Error('连接或成员尚未同步');
  if(this.pending.size||this.movingPost)throw Error('正在等待上一条移动确认');
  if(!Array.isArray(actors)||actors.length<2||actors.length>4)throw Error('无效多成员移动目标');
  const rows=[];let previous=-1;
  for(const actor of actors){
   if(!object(actor)||Object.keys(actor).sort().join(',')!=='generation,slot,target'||!integer(actor.slot,0,3)||actor.slot<=previous||!integer(actor.generation,0)||!Array.isArray(actor.target)||actor.target.length!==2||actor.target.some(v=>!integer(v,0,255)))throw Error('无效多成员移动目标');
   const motion=this.motion.get(actor.slot),pet=actor.slot?this.ownerPets[`0:${actor.slot-1}`]:null;
   if(!this.slots.includes(actor.slot)||!motion||motion.generation!==actor.generation||actor.slot&&(!pet||pet.variant!==0||pet.generation!==actor.generation))throw Error('所选成员已变化，请重新选择');
   rows.push({slot:actor.slot,generation:actor.generation,target:[...actor.target]});previous=actor.slot;
  }
  // Hold every selected member until either its actual wire proof or the
  // response's fresh write-time waiting set resolves the local reservation.
  const pending=new Set(rows.map(a=>a.slot));pending.confirmedRevisions=new Map();
  pending.expected=new Map(rows.map(a=>[a.slot,{...a,revision:this.motion.get(a.slot).motion_revision??0}]));
  this.pending=pending;
  return this.movePost('/api/move-members',{epoch:this.epoch,actors:rows},pending);
 }
 async delay(ms){return this.post('/api/delay',{ms})}
 async disconnect(selection=null){
  if(this.disconnectGeneration===this.generation)throw Error('下线请求正在等待确认');
  this.close();const generation=this.generation;
  this.disconnectGeneration=generation;
  this.onEvent({type:'phase',phase:'disconnecting',epoch:this.epoch});this.onStatus('正在退出，等待网关确认');
  try{
   if(this.mode==='standalone')await this.post(selection?'/api/characters/cancel':'/api/logout',selection||{});
  }catch(error){
   if(generation===this.generation){this.disconnectGeneration=null;this.onStatus('下线尚未确认，请同步当前连接');}
   throw error;
  }
  if(generation!==this.generation)return false;
  this.setResumeRequested(false,generation);
  this.onEvent({type:'phase',phase:'offline',epoch:this.epoch});this.onStatus('已下线');return true;
 }
 // Keep the event stream alive through the gateway's three-second reply
 // window. A successful HTTP response alone does not confirm the cast.
 waitForAreaReceipt(readIfPending){
  const {generation,epoch,entryGeneration}=this;
  clearTimeout(this.areaReceiptTimer);
  this.areaReceiptTimer=setTimeout(()=>{
   if(this.ready&&generation===this.generation&&epoch===this.epoch&&entryGeneration===this.entryGeneration)readIfPending();
  },3500);
 }
 refresh(){this.close();this.onEvent({type:'phase',phase:'reconnecting'});this.onStatus('正在重新读取权威状态；不会重发游戏操作');this.openEvents(this.generation)}
 async fault(ms=1500){return this.post('/api/fault',{outage_ms:ms})}
 close(){clearTimeout(this.areaReceiptTimer);clearTimeout(this.reconnectTimer);this.generation++;this.movingPost=null;this.source?.close();this.source=null;this.ready=false;this.pending.clear();this.motion.clear();this.ownerRevision=null;this.ownerPets={};this.collision?.clear();this.queue=Promise.resolve()}
}
root.LiveConnection=LiveConnection;
})(window);
