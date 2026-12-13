/* Same-origin remake transport. No gateway token, auto-login or command replay. */
(function(root){
'use strict';
const pendingKey='lrmm.remake.pending.v1';
const errors={
 AUTH_FAILED:'账号或密码错误。', ALREADY_ACTIVE:'该账号已在线，请先退出原会话。',
 SESSION_EXPIRED:'会话已过期，请重新登录。', INVALID_NAME:'名称限 2–12 个字母、汉字或数字。',
 NAME_TAKEN:'角色名已被使用。', FULL:'三个角色槽已满。', SLOT_TAKEN:'该角色槽已被使用。',
 STALE_SELECTION:'角色列表已更新，请重新选择。', SPAWN_UNAVAILABLE:'出生地图暂不可用，请重新选择角色。',
 STALE_SESSION:'会话已变更，请刷新。', NOT_OWNED:'角色不属于当前账号。', UNAVAILABLE:'该功能尚未开放。'
};
function checkState(s){
 if(!s||!['selecting','entering','online'].includes(s.phase)||
    ![s.epoch,s.version,s.selection_id,s.last_event_id,s.entry_generation].every(n=>Number.isSafeInteger(n)&&n>=0)||
    !Array.isArray(s.characters)||!Array.isArray(s.features)||s.ready!==(s.phase==='online'))throw Error('snapshot');
 if(s.ready){
  const p=s.world?.player;
  if(s.world?.map!=='057'||p?.map!=='057'||p.cell?.join(',')!=='91,110'||
     !s.characters.some(c=>c.id===p.id&&c.slot===p.slot&&c.head===p.head&&c.type===p.type&&c.name===p.name))throw Error('entry');
 }
 return s;
}
function advance(s,message){
 const e=JSON.parse(message.data);
 if(e.epoch<s.epoch)return s;
 if(e.epoch!==s.epoch||message.lastEventId!==String(e.id))throw Error('envelope');
 if(e.id<=s.last_event_id)return s;
 if(e.id!==s.last_event_id+1||e.version!==s.version+1||
    e.state?.version!==e.version||e.state.epoch!==e.epoch||e.state.last_event_id!==e.id||
    e.entry_generation!==e.state.entry_generation||e.entry_generation<s.entry_generation||
    (e.type!=='snapshot'&&e.entry_generation!==s.entry_generation))throw Error('gap');
 return checkState(e.state);
}
class RemakeConnection {
 constructor(view){
  this.view=view;
  this.generation=0;
  this.state=null;
  this.busy=false;
  this.connected=false;
  this.pending=null;
  try{this.pending=sessionStorage.getItem(pendingKey)}catch{}
 }
 remember(id){
  this.pending=id;
  try{if(id)sessionStorage.setItem(pendingKey,id);else sessionStorage.removeItem(pendingKey)}catch{}
 }
 async request(path,body){
  const init={mode:'same-origin',redirect:'error',cache:'no-store',signal:AbortSignal.timeout(12000)};
  if(body)Object.assign(init,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':this.csrf},body:JSON.stringify(body)});
  const response=await fetch('/api/'+path,init);
  const data=await response.json();
  if(!response.ok)throw Object.assign(Error(errors[data.code]||'请求未完成，请核对状态。'),{status:response.status,code:data.code});
  return data;
 }
 stop(){
  this.generation++;
  this.stream?.close();
  this.stream=null;
  clearTimeout(this.timer);
  this.connected=false;
 }
 offline(note){
  this.stop();
  this.remember(null);
  this.state=null;
  this.view.show(null,note);
  this.view.lock(false);
 }
 retry(){
  this.stop();
  this.view.lock(true,'连接中断，正在重新同步…');
  this.timer=setTimeout(()=>this.sync(),1200);
 }
 async sync(note=''){
  this.stop();
  const g=this.generation;
  this.view.lock(true,'正在同步会话…');
  try{
   const config=await this.request('config');
   if(g!==this.generation)return;
   if(config.mode!=='remake'||!config.csrf)throw Error('config');
   this.csrf=config.csrf;
   const stream=this.stream=new EventSource('/api/events');
   const valid=()=>g===this.generation&&stream===this.stream;
   const queue=[];
   this.timer=setTimeout(()=>this.retry(),15000);
   stream.onopen=async()=>{
    if(!valid())return;
    try{
     let next=checkState(await this.request('state'));
     if(!valid())return;
     for(const event of queue)next=advance(next,event);
     queue.length=0;
     clearTimeout(this.timer);
     this.connected=true;
     this.publish(next,note);
    }catch(error){if(valid())this.failed(error,note)}
   };
   stream.onmessage=event=>{
    if(!valid())return;
    if(!this.connected){
     if(queue.length>=512)return this.retry();
     queue.push(event);
     return;
    }
    try{
     const next=advance(this.state,event);
     if(next!==this.state)this.publish(next);
    }catch{this.retry()}
   };
   stream.onerror=async()=>{
    if(!valid())return;
    this.stop();
    const closed=this.generation;
    this.view.lock(true,'连接中断，正在核对会话…');
    // EventSource hides the HTTP status. Probe only for expiry, never paint
    // this unsynchronized response. A valid lease needs a fresh subscription.
    try{await this.request('state');if(closed===this.generation)this.retry()}
    catch(error){if(closed===this.generation)this.failed(error,note)}
   };
  }catch(error){if(g===this.generation)this.failed(error,note)}
 }
 failed(error,note){
  if(error.status===401)this.offline(note||(this.state?errors.SESSION_EXPIRED:''));
  else this.retry();
 }
 publish(next,note=''){
  this.state=next;
  if(this.pending&&!this.busy){
   const found=next.receipts?.some(r=>r.request_id===this.pending);
   note=found?'已核对操作回执。':'未找到操作回执，请先核对当前角色列表。';
   this.remember(null);
  }
  this.view.show(next,errors[next.code]||note);
  this.view.lock(this.busy||next.phase==='entering',next.phase==='entering'?'正在进入地图…':'');
  clearTimeout(this.timer);
  if(next.phase==='entering')this.timer=setTimeout(()=>this.sync(),5000);
 }
 async send(path,fields={}){
  if(this.busy||(!this.connected&&path!=='login'))return;
  const s=this.state;
  const body={...fields};
  const write=path!=='characters/templates';
  if(write)body.request_id=crypto.randomUUID();
  if(s){
   body.epoch=s.epoch;
   if(write)body.version=s.version;
   if(path==='logout')body.entry_generation=s.entry_generation;
   else body.selection_id=s.selection_id;
  }
  if(write&&s)this.remember(body.request_id);
  // Revocation closes the SSE channel before the HTTP reply can arrive.
  // Only the authenticated reply may confirm a save or cancellation.
  if(path==='logout'||path==='characters/cancel')this.stop();
  this.busy=true;
  this.view.lock(true,'正在等待服务器确认…');
  const g=this.generation;
  try{
   const answer=await this.request(path,body);
   if(g!==this.generation)return;
   if(!write){
    if(this.state===s)return answer.templates;
    return;
   }
   if(path==='logout'||path==='characters/cancel'){
    if(!answer.revoked||answer.replayed||path==='logout'&&answer.saved_version!==s.version)throw Error('revocation');
    this.offline(path==='logout'?'已保存并下线。':'已取消选角并下线。');
    return;
   }
   this.remember(null);
   if(!s||this.state.version<answer.version)this.sync();
  }catch(error){
   if(g!==this.generation)return;
   if(error.status<500){
    this.remember(null);
    if(error.status===401||!s)this.offline(error.message);
    else this.sync(error.message);
   }else this.sync('上次请求结果未确认，请核对状态。');
  }finally{
   this.busy=false;
   if(this.connected&&this.state.phase!=='entering')this.view.lock(false);
  }
 }
}
if(typeof module==='object'&&module.exports)module.exports={advance,checkState,RemakeConnection};
else root.RemakeConnection=RemakeConnection;
})(globalThis);
