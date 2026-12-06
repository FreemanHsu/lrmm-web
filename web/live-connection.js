/* Loopback gateway adapter. Game credentials and tickets never enter this page. */
(function(root){
'use strict';
const phaseNames={offline:'已下线',login:'独立登录中',characters:'读取角色列表',entering:'同步入图状态',transitioning:'正在切图，等待服务器重新同步',online:'独立会话在线',reconnecting:'连接中断，正在重新登录',failed:'重试已停止，请检查测试服后重新登录'};
class LiveConnection {
 constructor(onState,onUpdate,onStatus,onEvent=()=>{}){Object.assign(this,{onState,onUpdate,onStatus,onEvent,source:null,ready:false,metrics:[],lastId:0,generation:0,offset:0,pending:new Set(),received:[],motion:new Map(),epoch:0,slots:[],queue:Promise.resolve()})}
 bridgeNow(){return performance.now()+this.offset}
 async get(path){const begin=performance.now(),r=await fetch(path,{cache:'no-store'});if(!r.ok)throw Error('本机协议网关不可用');const data=await r.json();if(data.bridge_ms)this.offset=data.bridge_ms-(begin+performance.now())/2;return data}
 async post(path,data){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Bridge-Token':this.token},body:JSON.stringify(data)});const value=await r.json();if(!r.ok){const error=Error(value.error||'协议网关拒绝请求');error.serverRejected=true;throw error}return value}
 async sync(state,generation,valid=()=>true){
  if(generation!==this.generation||!valid())return;
  this.mode=state.mode||'legacy';this.epoch=state.epoch||0;this.ready=false;this.pending.clear();this.metrics=state.metrics;this.received=[];
  this.slots=state.latest.map(u=>u.slot).sort((a,b)=>a-b);
  this.targets=new Map(state.latest.map(u=>[u.slot,u.target]));
  this.motion=new Map(state.latest.map(u=>[u.slot,u]));
  this.motionTargetsSeen=new Set(state.latest.filter(u=>u.slot===0).map(u=>JSON.stringify(u.target)));
  this.clockAnchor=state.world?.clock||this.metrics.reduce((a,b)=>!a||b.rtt_ms<a.rtt_ms?b:a,null);
  this.onEvent({type:'phase',phase:state.phase||(state.ready?'online':'offline'),state});
  if(state.ready){
   if(!this.clockAnchor)throw Error('缺少服务器时钟同步');
   await this.onState(state,()=>generation===this.generation&&valid());
   if(generation!==this.generation||!valid())return;
   this.ready=true;this.onEvent({type:'ready'});this.onStatus(this.mode==='standalone'?'独立登录成功 · 原客户端无需运行':'已连接旧版会话桥接');
  }else this.onStatus(phaseNames[state.phase]||'等待原客户端校准');
 }
 enqueue(fn,generation){this.queue=this.queue.then(()=>generation===this.generation?fn():null).catch(e=>{if(generation===this.generation){this.ready=false;this.onEvent({type:'phase',phase:'failed'});this.onStatus(e.message)}});return this.queue}
 async connect(){
  this.close();const generation=this.generation;const config=await this.get('/api/config');if(generation!==this.generation)return;
  this.token=config.token;this.mode=config.mode||'legacy';
  if(this.mode==='standalone')await this.post('/api/login',{});
  if(generation!==this.generation)return;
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
    const state=await this.get('/api/state');if(!valid())return;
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
  source.onmessage=e=>{if(generation!==this.generation)return;const value=JSON.parse(e.data),version=revision;const valid=()=>generation===this.generation&&version===revision;if(!initialized)buffer.push(value);else this.enqueue(()=>this.event(value,generation,valid),generation)};
  source.onerror=()=>{if(generation!==this.generation)return;revision++;initialized=false;buffer=[];this.ready=false;this.pending.clear();this.onEvent({type:'phase',phase:'reconnecting'});this.onStatus('页面连接中断，暂停移动；恢复后重新同步')};
 }
 async event(e,generation=this.generation,valid=()=>true){
  if(generation!==this.generation||!valid())return;
  if(e.id<=this.lastId)return;this.lastId=e.id;
  if(e.epoch!==undefined&&e.epoch<this.epoch)return;
  if(['equipment_delta','player_stats','skills_state','skill_operation','gold','shop_session','shop_operation'].includes(e.type)&&e.epoch!==this.epoch)return;
  if(e.type==='snapshot'){await this.sync(e.state,generation,valid);return}
  if(e.type==='phase'){
   this.epoch=e.epoch;if(e.phase!=='online'){this.ready=false;this.pending.clear();this.motion.clear()}
   this.onEvent(e);this.onStatus(phaseNames[e.phase]||e.phase);return;
  }
  if(e.type==='connection'&&e.status==='closed'){this.ready=false;this.pending.clear();this.onEvent({type:'phase',phase:'offline'});this.onStatus('原客户端已断线');return}
  if(e.type==='wire_update'&&e.slot===0&&Number.isFinite(e.rtt_ms)){
   this.metrics.push({request_id:e.request_id,rtt_ms:e.rtt_ms,received_ms:e.received_ms,server_tick:e.deadline});this.metrics=this.metrics.slice(-40);
  }
  if(e.type==='attack_requested'&&e.actor===3&&this.motion.has(0))Object.assign(this.motion.get(0),{position_valid:false,position_requires_resync:true});
  if(e.type==='update'&&this.ready){this.motion.set(e.slot,e);if(e.slot===0)this.motionTargetsSeen?.add(JSON.stringify(e.target));this.targets.set(e.slot,e.target);this.onUpdate(e);this.pending.delete(e.slot);this.received.push({...e,applied_bridge_ms:this.bridgeNow()});this.received=this.received.slice(-200)}
  else if(['entity','entity_removed','entity_state','speed','dialog','npc_session','npc_blocks','pet','pet_snapshot','inventory','inventory_delta','inventory_operation','equipment_delta','player_stats','skills_state','skill_operation','gold','shop_session','shop_operation','system_message','drop','drop_removed','pickup','pickup_requested','pickup_unconfirmed','combat','vitals','attack_requested','attack_stopped'].includes(e.type)&&this.ready)this.onEvent(e);
 }
 serverNow(){const a=this.clockAnchor;return a?(a.server_tick+this.bridgeNow()-a.received_ms+(a.source==='map_entry'?0:a.rtt_ms/2))>>>0:0}
 async move(targets){
  if(!this.ready)throw Error('连接未就绪，等待重新入图');if(this.pending.size)throw Error('正在等待上一条移动确认');
  const generation=this.generation,epoch=this.epoch;this.pending=new Set(this.slots.filter((slot,i)=>JSON.stringify(this.targets.get(slot))!==JSON.stringify(targets[i])));
  try{return await this.post('/api/move',{targets,epoch})}catch(e){if(generation===this.generation&&epoch===this.epoch)this.pending.clear();throw e}
 }
 async delay(ms){return this.post('/api/delay',{ms})}
 async disconnect(){if(this.mode==='standalone')await this.post('/api/logout',{});this.close()}
 refresh(){this.close();this.onEvent({type:'phase',phase:'reconnecting'});this.onStatus('正在重新读取权威状态；不会重发游戏操作');this.openEvents(this.generation)}
 async fault(ms=1500){return this.post('/api/fault',{outage_ms:ms})}
 close(){clearTimeout(this.reconnectTimer);this.generation++;this.source?.close();this.source=null;this.ready=false;this.pending.clear();this.motion.clear();this.queue=Promise.resolve()}
}
root.LiveConnection=LiveConnection;
})(window);
