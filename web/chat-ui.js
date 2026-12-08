/* Directed whisper presentation only. The original protocol has no delivery ACK. */
(function(root){
 'use strict';
 const integer=(v,min=0)=>Number.isSafeInteger(v)&&v>=min;
 const labels={sending:'正在发送',sent_unconfirmed:'已提交发送，未确认送达',unconfirmed:'发送结果不明，不会自动重发',received:'收到私聊',rejected:'服务器拒绝向此角色发送（未关联具体消息）'};
 class ChatUI {
  constructor({document:doc=root.document,getContext,onSend}={}){
   this.doc=doc;this.getContext=getContext;this.onSend=onSend;this.version=0;
   this.nodes=Object.fromEntries(['panel','recipient','text','send','clear','messages','status','policy'].map(k=>[k,doc.getElementById('chat-'+k)]));
   this.nodes.policy.textContent='首批仅支持可打印 ASCII：收件角色 1–12 字节且无空格，正文 1–127 字节且不能全为空格。这是当前支持范围，不是原版字符限制。发送没有送达回执；不会自动重发。';
   this.nodes.send.addEventListener('click',()=>{void this.send()});
   this.nodes.clear.addEventListener('click',()=>this.clearDraft());
   for(const node of [this.nodes.recipient,this.nodes.text]){
    node.addEventListener('input',()=>this.paint());
    // Keep game shortcuts out of text entry, including IME and Enter; no send hotkey.
    for(const type of ['keydown','keyup','keypress'])node.addEventListener(type,e=>e.stopPropagation());
   }
   this.clear();
  }
  get busy(){return !!this.flight}
  clear(){
   this.version++;this.binding=null;this.chat=null;this.flight=null;this.notice='进入游戏并同步后可发送私聊。';
   this.nodes.recipient.value='';this.nodes.text.value='';this.paint();
  }
  clearDraft(){
   this.nodes.recipient.value='';this.nodes.text.value='';this.notice='未发送的草稿已清空；已发送的消息不会撤销。';this.paint();
  }
  current(){
   const c=this.getContext?.(),b=this.binding;
   return !!b&&!!c&&c.epoch===b.epoch&&c.generation===b.generation&&c.world===b.world;
  }
  online(){const c=this.getContext?.();return this.current()&&c.ready===true&&c.phase==='online'&&this.chat?.active===true}
  validDraft(){return /^[\x21-\x7e]{1,12}$/.test(this.nodes.recipient.value)&&/^[\x20-\x7e]{1,127}$/.test(this.nodes.text.value)&&/[^ ]/.test(this.nodes.text.value)}
  readChat(chat){
   if(!chat||chat.epoch!==this.binding?.epoch||typeof chat.active!=='boolean'||!Array.isArray(chat.messages)||!integer(chat.request_count)||chat.request_count>256||chat.request_limit!==256||chat.message_limit!==128)return null;
   const ids=new Set(),messages=[];
   for(const row of chat.messages.slice(-128)){
    if(!row||row.epoch!==chat.epoch||!integer(row.id,1)||ids.has(row.id)||row.channel!=='whisper')return null;
    const outgoing=row.direction==='outgoing'&&['sending','sent_unconfirmed','unconfirmed'].includes(row.status)&&typeof row.request_id==='string'&&typeof row.recipient==='string'&&typeof row.text==='string';
    const incoming=row.direction==='incoming'&&row.status==='received'&&typeof row.sender==='string'&&typeof row.text==='string';
    const notice=row.direction==='notice'&&row.status==='rejected'&&row.request_id===null&&typeof row.recipient==='string';
    if(!outgoing&&!incoming&&!notice)return null;
    ids.add(row.id);messages.push({...row});
   }
   return {...chat,messages};
  }
  apply(chat){
   this.version++;this.chat=this.readChat(chat);this.notice=this.chat?'':'聊天状态尚未完整同步。';
   // An authoritative result may arrive before the HTTP request resolves.
   if(this.flight&&this.chat?.messages.some(r=>r.request_id===this.flight.id&&r.direction==='outgoing'&&r.status!=='sending'))this.flight=null;
   this.paint();
  }
  sync(state,generation){
   const b=this.binding;
   if(!state?.ready||state.phase!=='online'||!state.world||!integer(state.epoch)||!integer(generation)) {this.clear();return}
   if(!b||b.epoch!==state.epoch||b.generation!==generation||b.world!==state.world){
    this.clear();this.binding={epoch:state.epoch,generation,world:state.world};
   }
   this.apply(state.chat);
  }
  event(e){
   if(!this.binding||!e)return;
   if(e.epoch!==undefined&&e.epoch!==this.binding.epoch)return;
   if(e.generation!==undefined&&e.generation!==this.binding.generation)return;
   if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
   if(!this.current())return;
   if(e.type==='chat_state'&&e.epoch===this.binding.epoch)this.apply(e.chat);
   else if(e.type==='ready')this.paint();
  }
  async send(){
   if(!this.current()){this.clear();return}
   if(!this.online()||this.busy||this.chat.request_count>=256)return;
   if(!this.validDraft()){this.notice='请填写有效收件角色和正文；本批仅支持上述 ASCII 范围。';this.paint();return}
   if(typeof root.crypto?.randomUUID!=='function'){this.notice='当前环境无法生成安全请求编号，未发送。';this.paint();return}
   const body={epoch:this.binding.epoch,request_id:root.crypto.randomUUID(),recipient:this.nodes.recipient.value,text:this.nodes.text.value};
   const flight={id:body.request_id,binding:this.binding,version:this.version};this.flight=flight;
   this.nodes.text.value='';this.notice='正在发送；没有送达回执。';this.paint();
   try{
    const result=await this.onSend(body);
    if(!this.current()||this.binding!==flight.binding)return;
    if(this.flight===flight)this.flight=null;
    // Every intervening SSE/snapshot takes precedence over this HTTP snapshot.
    if(this.version===flight.version){
     const chat=this.readChat(result?.chat);
     const message=chat?.messages.find(r=>r.request_id===flight.id&&r.direction==='outgoing');
     if(chat&&message&&message.recipient===body.recipient&&message.text===body.text)this.apply(chat);
     else this.notice='请求已返回，但发送结果未确认；不会自动重发。';
    }
   }catch(error){
    if(!this.current()||this.binding!==flight.binding)return;
    if(this.flight===flight)this.flight=null;
    if(this.version===flight.version)this.notice=error?.serverRejected?'网关拒绝本次请求；请检查当前会话和收件角色。未自动重发。':'发送结果不明；不会自动重发。';
   }
   this.paint();
  }
  paint(){
   const online=this.online(),rows=online?(this.chat?.messages||[]):[];
   this.nodes.recipient.disabled=!online;this.nodes.text.disabled=!online;
   this.nodes.send.disabled=!online||this.busy||this.chat.request_count>=256||!this.validDraft();
   this.nodes.clear.disabled=!this.nodes.recipient.value&&!this.nodes.text.value;
   this.nodes.status.textContent=this.notice||(this.chat?.request_count>=256?'本会话已达 256 次发送上限；重新进入游戏后可继续。':online?'私聊已同步；发送没有送达回执。':'聊天暂不可用，等待当前会话同步。');
   this.nodes.messages.replaceChildren(...rows.map(row=>{
    const item=this.doc.createElement('li'),heading=this.doc.createElement('p'),content=this.doc.createElement('p');
    heading.textContent=`${row.direction==='incoming'?'来自':'发往'} ${row.sender??row.recipient} · ${labels[row.status]}`;
    content.textContent=row.text??'';item.append(heading,content);return item;
   }));
  }
 }
 root.ChatUI=ChatUI;
})(typeof window!=='undefined'?window:globalThis);
