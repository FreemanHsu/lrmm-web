/* Directed whisper presentation only. The original protocol has no delivery ACK. */
(function(root){
 'use strict';
 const integer=(v,min=0)=>Number.isSafeInteger(v)&&v>=min;
 const recipientOK=value=>typeof value==='string'&&/^[\x21-\x7e]{1,12}$/.test(value);
 // The gateway verifies the actual encoded bytes. These selected characters
 // all round-trip as two bytes in GB18030 and GBK (see gateway/chat.py).
 const doubleByte=/^[\u4e00-\u9fa5\uff01-\uff5e\u3000〇、。…—·“”‘’《》〈〉「」『』【】￥]$/;
 function textBytes(value){
  let size=0;
  for(const ch of value){
   if(ch>=' '&&ch<='~')size++;
   else if(doubleByte.test(ch))size+=2;
   else return null;
  }
  return size;
 }
 const labels={sending:'正在发送',sent_unconfirmed:'已提交发送，未确认送达',unconfirmed:'发送结果不明，不会自动重发',received:'收到私聊',rejected:'服务器拒绝向此角色发送（未关联具体消息）'};
 class ChatUI {
  constructor({document:doc=root.document,getContext,onSend}={}){
   this.doc=doc;this.getContext=getContext;this.onSend=onSend;this.version=0;
   this.nodes=Object.fromEntries(['panel','recipient','text','send','clear','messages','status','policy'].map(k=>[k,doc.getElementById('chat-'+k)]));
   this.nodes.draft=doc.getElementById('field-draft');
   this.nodes.length=doc.getElementById('chat-length');
   this.nodes.policy.textContent='收件角色限 1–12 个无空格可打印 ASCII 字符。正文限 127 字节，支持常用汉字、中文标点和可打印 ASCII。请点按钮发送，无送达回执，不会自动重发。';
   this.nodes.send.addEventListener('click',()=>{void this.send()});
   this.nodes.clear.addEventListener('click',()=>this.clearDraft());
   for(const node of [this.nodes.recipient,this.nodes.text,this.nodes.draft].filter(Boolean)){
    node.addEventListener('compositionstart',()=>{this.composing=node;this.paintDraft()});
    node.addEventListener('compositionend',()=>{
     if(this.composing===node){this.composing=null;this.paintDraft()}
    });
    if(node!==this.nodes.draft)node.addEventListener('input',()=>this.paintDraft());
    // Enter selects an IME candidate. Only an explicit button sends a whisper.
    for(const type of ['keydown','keyup','keypress'])node.addEventListener(type,e=>{
     e.stopPropagation();
     if(node===this.nodes.text&&type==='keydown'&&e.key==='Enter'&&!this.composing&&!e.isComposing&&e.keyCode!==229)e.preventDefault?.();
    });
   }
   this.clear();
  }
  get busy(){return !!this.flight}
  clear(){
   this.version++;this.binding=null;this.chat=null;this.flight=null;this.notice='进入游戏并同步后可发送私聊。';
   this.composing?.blur?.();this.composing=null;
   this.nodes.recipient.value='';this.clearText();this.paint();
  }
  clearText(){
   this.nodes.text.value='';
   if(this.nodes.draft)this.nodes.draft.value='';
  }
  clearDraft(){
   if(this.composing)return;
   this.nodes.recipient.value='';this.clearText();this.notice='未发送的草稿已清空，已发送的消息不会撤销。';this.paint();
  }
  // The scene menu verifies the player instance before passing its name.
  // Never silently redirect a message already addressed to somebody else.
  draftTo(name){
   if(!this.online()||this.composing)return false;
   const {panel,recipient,text}=this.nodes;
   if(!panel.hasAttribute('data-front'))this.doc.querySelector('[data-panel-target="chat-panel"]')?.click();
   if(panel.hidden||!this.online())return false;
   if(!recipientOK(name)){
    this.notice='此角色名暂不支持私聊，草稿未更改。';this.paint();return false;
   }
   if(text.value&&recipient.value&&recipient.value!==name){
    this.notice='已有发给其他角色的草稿，请先处理或清空。';this.paint();return false;
   }
   recipient.value=name;this.notice='';this.paint();text.focus({preventScroll:true});return true;
  }
  current(){
   const c=this.getContext?.(),b=this.binding;
   return !!b&&!!c&&c.epoch===b.epoch&&c.generation===b.generation&&c.world===b.world;
  }
  online(){const c=this.getContext?.();return this.current()&&c.ready===true&&c.phase==='online'&&this.chat?.active===true}
  validDraft(size=textBytes(this.nodes.text.value)){
   return !this.composing&&recipientOK(this.nodes.recipient.value)&&size!==null&&size<=127&&!!this.nodes.text.value.trim();
  }
  readChat(chat){
   if(!chat||chat.epoch!==this.binding?.epoch||typeof chat.active!=='boolean'||!Array.isArray(chat.messages)||!integer(chat.request_count)||chat.request_count>256||chat.request_limit!==256||chat.message_limit!==128)return null;
   if(chat.entry_generation!==undefined&&(!integer(chat.entry_generation)||chat.entry_generation!==this.binding.entry))return null;
   if(this.binding.tagged&&chat.entry_generation===undefined)return null;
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
   if(chat?.active===false){this.clear();return}
   this.version++;this.chat=this.readChat(chat);this.notice=this.chat?'':'聊天状态尚未完整同步。';
   // An authoritative result may arrive before the HTTP request resolves.
   if(this.flight&&this.chat?.messages.some(r=>r.request_id===this.flight.id&&r.direction==='outgoing'&&r.status!=='sending'))this.flight=null;
   this.paint();
  }
  sync(state,generation){
   const b=this.binding;
   if(!state?.ready||state.phase!=='online'||!state.world||!integer(state.epoch)||!integer(generation)) {this.clear();return}
   const tagged=state.chat?.entry_generation!==undefined;
   if(!b||b.epoch!==state.epoch||b.generation!==generation||b.world!==state.world||b.entry!==state.entry_generation||b.tagged!==tagged){
    this.clear();this.binding={epoch:state.epoch,generation,world:state.world,entry:state.entry_generation,tagged};
   }
   this.apply(state.chat);
  }
  event(e){
   if(!this.binding||!e)return;
   if(e.epoch!==undefined&&e.epoch!==this.binding.epoch)return;
   if(e.generation!==undefined&&e.generation!==this.binding.generation)return;
   if(e.chat?.entry_generation!==undefined&&e.chat.entry_generation!==this.binding.entry)return;
   if(e.type==='chat_state'&&this.binding.tagged&&e.chat?.entry_generation===undefined)return;
   if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
   if(!this.current())return;
   if(e.type==='chat_state'&&e.epoch===this.binding.epoch)this.apply(e.chat);
   else if(e.type==='ready')this.paint();
  }
  async send(){
   if(!this.current()){this.clear();return}
   if(!this.online()||this.busy||this.composing||this.chat.request_count>=256)return;
   if(!this.validDraft()){this.notice='请检查收件角色、正文字符和字节数。';this.paint();return}
   if(typeof root.crypto?.randomUUID!=='function'){this.notice='当前环境无法生成安全请求编号，未发送。';this.paint();return}
   const body={epoch:this.binding.epoch,request_id:root.crypto.randomUUID(),recipient:this.nodes.recipient.value,text:this.nodes.text.value};
   if(this.binding.tagged)body.entry_generation=this.binding.entry;
   const flight={id:body.request_id,binding:this.binding,version:this.version};this.flight=flight;
   this.clearText();this.notice='正在发送，没有送达回执。';this.paint();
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
  paintDraft(){
   const {text,recipient,send,clear,length}=this.nodes,size=textBytes(text.value);
   send.disabled=!this.online()||this.busy||this.chat.request_count>=256||!this.validDraft(size);
   clear.disabled=!!this.composing||!recipient.value&&!text.value;
   if(length)length.textContent=this.composing?'正在选字':size===null?'含不支持的字符或换行':
    size+' / 127 字节'+(size>127?'，请缩短正文':size&&!text.value.trim()?'，正文不能全为空格':'');
  }
  paint(){
   const online=this.online(),rows=online?(this.chat?.messages||[]):[];
   this.nodes.recipient.disabled=!online;this.nodes.text.disabled=!online;
   this.paintDraft();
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
