/* Explicit chat channels. A socket write never confirms delivery. */
(function(root){
 'use strict';
 const integer=(v,min=0)=>Number.isSafeInteger(v)&&v>=min;
 const recipientOK=value=>typeof value==='string'&&/^[\x21-\x7e]{1,12}$/.test(value);
 const channels={whisper:'私聊',local:'普通',party:'队伍'};
 // Original selector and receiver use only the first 15 script rows.
 const emotes=new Map(Array.from('abcdefghijklmno',(letter,i)=>['@'+letter,'表情 '+(i+1)+'（@'+letter+'）']));
 function icon(node,code){
  if(!node?.dataset)return;
  if(emotes.has(code))node.dataset.chatIcon=String(code.charCodeAt(1)-97);
  else delete node.dataset.chatIcon;
 }
 const channelTextOK=(channel,text)=>/^[\p{L}\p{N}]/u.test(text.trim())||channel==='local'&&emotes.has(text);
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
 const labels={sending:'正在发送',sent_unconfirmed:'已提交发送，未确认送达',unconfirmed:'发送结果不明，不会自动重发',received:'收到私聊',rejected:'私聊失败，原版提示“目前不在线”（未关联具体消息）'};
 class ChatUI {
  // Native buttons click on release. Keep only the edit state, never a copy
  // of private text. Unrelated incoming messages need not break a press.
  static draftPress(button){
   let held=false,changed=false;
   const begin=()=>{held=true;changed=false};
   const edit=()=>{if(held)changed=true};
   button.addEventListener('pointerdown',begin);
   button.addEventListener('pointercancel',edit);
   button.addEventListener('keydown',e=>{
    if(e.key!==' '&&e.key!=='Enter')return;
    if(e.repeat||e.isComposing||e.keyCode===229){e.preventDefault();return}
    begin();
   });
   return {edit,take(){
    const valid=!changed;
    held=changed=false;
    return valid;
   }};
  }
  constructor({document:doc=root.document,getContext,onSend,onChannel,onContact,movementReason=()=>''}={}){
   this.movementReason=movementReason;
   this.doc=doc;this.getContext=getContext;this.onSend=onSend;this.onChannel=onChannel;this.version=0;
   this.nodes=Object.fromEntries(['panel','recipient','text','send','clear','messages','status','policy'].map(k=>[k,doc.getElementById('chat-'+k)]));
   this.nodes.draft=doc.getElementById('field-draft');
   this.nodes.length=doc.getElementById('chat-length');
   this.nodes.channel=doc.getElementById('chat-channel');
   this.press=ChatUI.draftPress(this.nodes.send);
   this.nodes.emoteLabel=doc.getElementById('chat-emote-label');
   this.nodes.gallery=doc.getElementById('chat-gallery');
   const icons=this.nodes.icons=doc.getElementById('chat-icons');
   const emote=this.nodes.emote=doc.getElementById('chat-emote');
   if(emote){
    for(const [code,title] of [['','选择表情填入草稿'],...emotes]){
     const option=doc.createElement('option');option.value=code;option.textContent=title;emote.append(option);
     if(icons&&code){
      const button=doc.createElement('button');
      button.type='button';button.title=title;button.textContent=code;icon(button,code);
      button.addEventListener('click',()=>this.pickEmote(code));icons.append(button);
     }
    }
    emote.addEventListener('change',()=>{
     const code=emote.value;emote.value='';
     this.pickEmote(code);
    });
   }
   if(root.SocialContacts)this.contacts=new root.SocialContacts(this,onContact);
   this.nodes.channel?.addEventListener('change',()=>this.chooseChannel(this.nodes.channel.value));
   this.nodes.policy.textContent='私聊收件人限 1–12 个无空格可打印 ASCII 字符。正文限 127 字节，支持常用汉字、中文标点和可打印 ASCII。发送无送达回执，不会自动重发。';
   this.nodes.send.addEventListener('click',()=>{
    if(this.press.take()){void this.send();return}
    if(this.online()){this.notice='草稿或收件人已变化，未发送。请重新核对。';this.paint()}
   });
   this.nodes.clear.addEventListener('click',()=>this.clearDraft());
   for(const node of [this.nodes.recipient,this.nodes.text,this.nodes.draft].filter(Boolean)){
    node.addEventListener('compositionstart',()=>{this.press.edit();this.composing=node;this.paintDraft()});
    node.addEventListener('compositionend',()=>{
     if(this.composing===node){this.composing=null;this.paintDraft()}
    });
    if(node!==this.nodes.draft)node.addEventListener('input',()=>{this.press.edit();this.paintDraft()});
    // Enter selects an IME candidate. Only an explicit button sends a whisper.
    for(const type of ['keydown','keyup','keypress'])node.addEventListener(type,e=>{
     e.stopPropagation();
     if(node===this.nodes.text&&type==='keydown'&&e.key==='Enter'&&!this.composing&&!e.isComposing&&e.keyCode!==229)e.preventDefault?.();
    });
   }
   this.bubbles=new Map();
   doc.addEventListener?.('visibilitychange',()=>{if(doc.hidden)this.clearBubbles()});
   this.clear();
  }
  get busy(){return !!this.flight}
  clear(){
   this.clearBubbles();this.lastLine=0;
   this.contacts?.clear();
   this.channel='whisper';
   this.version++;this.binding=null;this.chat=null;this.flight=null;this.notice='进入游戏并同步后可发送私聊。';
   this.composing?.blur?.();this.composing=null;
   this.nodes.recipient.value='';this.clearText();this.paint();
  }
  clearText(){
   this.press.edit();
   this.nodes.text.value='';
   if(this.nodes.draft)this.nodes.draft.value='';
  }
  clearDraft(){
   if(this.composing)return;
   this.nodes.recipient.value='';this.clearText();this.notice='未发送的草稿已清空，已发送的消息不会撤销。';this.paint();
  }
  available(channel){
   if(channel==='whisper')return true;
   if(!this.binding?.tagged||typeof this.onChannel!=='function')return false;
   const allowed=this.chat?.channels;
   return channel==='local'?allowed?.local===true:channel==='party'&&integer(allowed?.party_revision);
  }
  chooseChannel(channel){
   if(channel!==this.channel){
    if(!this.online()||!this.available(channel))this.notice='该频道当前不可发送。';
    else if(this.composing||this.nodes.text.value)this.notice='切换频道前请先处理或清空当前草稿。';
    else{this.press.edit();this.channel=channel;this.nodes.recipient.value='';this.notice=''}
   }
   this.paint();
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
   if(text.value&&(this.channel!=='whisper'||recipient.value&&recipient.value!==name)){
    this.notice='已有发给其他角色的草稿，请先处理或清空。';this.paint();return false;
   }
   this.press.edit();this.channel='whisper';recipient.value=name;this.notice='';this.paint();text.focus({preventScroll:true});return true;
  }
  current(){
   const c=this.getContext?.(),b=this.binding;
   return !!b&&!!c&&c.epoch===b.epoch&&c.generation===b.generation&&c.world===b.world;
  }
  online(){const c=this.getContext?.();return this.current()&&c.ready===true&&c.phase==='online'&&this.chat?.active===true}
  canDraftEmote(){
   return this.channel==='local'&&this.online()&&this.available('local')&&!this.composing&&!this.busy&&
    this.chat.request_count<256&&!this.nodes.text.value&&!this.nodes.draft?.value;
  }
  pickEmote(code){
   if(!emotes.has(code)||!this.canDraftEmote())return;
   this.press.edit();this.nodes.text.value=code;
   if(this.nodes.draft)this.nodes.draft.value=code;
   if(this.nodes.gallery)this.nodes.gallery.open=false;
   this.notice='';this.paint();this.nodes.text.focus({preventScroll:true});
  }
  validDraft(size=textBytes(this.nodes.text.value)){
   const text=this.nodes.text.value.trim();
   return !this.composing&&size!==null&&size<=127&&!!text&&this.available(this.channel)&&
    (this.channel==='whisper'?recipientOK(this.nodes.recipient.value):channelTextOK(this.channel,this.nodes.text.value));
  }
  readChat(chat){
   if(!chat||chat.epoch!==this.binding?.epoch||typeof chat.active!=='boolean'||!Array.isArray(chat.messages)||!integer(chat.request_count)||chat.request_count>256||chat.request_limit!==256||chat.message_limit!==128)return null;
   if(chat.entry_generation!==undefined&&(!integer(chat.entry_generation)||chat.entry_generation!==this.binding.entry))return null;
   if(this.binding.tagged&&chat.entry_generation===undefined)return null;
   const ids=new Set(),messages=[];
   for(const row of chat.messages.slice(-128)){
    if(!row||row.epoch!==chat.epoch||!integer(row.id,1)||ids.has(row.id)||!Object.hasOwn(channels,row.channel))return null;
    const outgoing=row.direction==='outgoing'&&['sending','sent_unconfirmed','unconfirmed'].includes(row.status)&&typeof row.request_id==='string'&&(row.channel!=='whisper'||typeof row.recipient==='string')&&typeof row.text==='string';
    const incoming=row.direction==='incoming'&&row.status==='received'&&typeof row.sender==='string'&&typeof row.text==='string';
    const notice=row.channel==='whisper'&&row.direction==='notice'&&row.status==='rejected'&&row.request_id===null&&typeof row.recipient==='string';
    if(!outgoing&&!incoming&&!notice)return null;
    ids.add(row.id);messages.push({...row});
   }
   return {...chat,messages};
  }
  apply(chat){
   if(chat?.active===false){this.clear();return}
   const previous=this.chat?.channels,oldContacts=this.chat?.contacts;
   this.version++;this.chat=this.readChat(chat);this.notice=this.chat?'':'聊天状态尚未完整同步。';
   if(!this.chat)this.clearBubbles();
   else for(const row of this.chat.messages)this.lastLine=Math.max(this.lastLine,row.id);
   if(this.contacts?.valid(oldContacts)&&this.contacts.valid(this.chat?.contacts)&&
      this.chat.contacts.revision<oldContacts.revision)this.chat.contacts=oldContacts;
   if(!this.available(this.channel)||this.channel==='party'&&previous?.party_revision!==this.chat.channels.party_revision){
    this.composing?.blur?.();this.composing=null;this.channel='whisper';this.clearText();this.nodes.recipient.value='';
    this.notice='频道权限或队伍名单已变化，已清空原草稿。';
   }
   if(this.contacts&&this.chat?.contacts?.revision!==oldContacts?.revision){
    this.contacts.note='';
    if(this.contacts.hasInvitation())this.notice='收到好友请求，请在聊天面板处理。';
   }
   // An authoritative result may arrive before the HTTP request resolves.
   if(this.flight&&this.chat?.messages.some(r=>r.request_id===this.flight.id&&r.direction==='outgoing'&&r.status!=='sending'))this.flight=null;
   this.paint();
  }
  clearBubbles(){
   for(const bubble of this.bubbles.values())bubble.node.remove();
   this.bubbles.clear();
  }
  speaker(row,generation){
   const world=this.binding?.world;
   if(!world||!integer(generation)||!integer(row.entity_id)||row.entity_id>65535)return false;
   const owner=world.player?.entity_id===row.entity_id;
   const actor=owner?world.player:world.entities?.['3:'+row.entity_id];
   return !!actor&&actor.name===row.sender&&(owner?generation===0:
    generation>0&&actor.kind===3&&actor.id===row.entity_id&&actor.entry_generation===generation);
  }
  receivedLine(e,previous){
   const {speaker}=e,row=this.chat?.messages.at(-1);
   if(!speaker||!row||!this.binding.tagged||!this.online()||row.id<=previous||
      speaker.message!==row.id||row.channel!=='local'||row.direction!=='incoming'||
      !this.speaker(row,speaker.generation))return;
   const key=row.entity_id;
   this.bubbles.get(key)?.node.remove();this.bubbles.delete(key);
   // Only the receive event can start the clock. Ignore retained history
   // on reconnect and never use an outgoing submission to draw on a player.
   if(!emotes.has(row.text)||this.doc.hidden||!Number.isFinite(e.bridge_ms)||e.bridge_ms<0||this.bubbles.size>=32)return;
   const now=this.getContext().bridgeNow?.(),age=now-e.bridge_ms;
   if(!Number.isFinite(age)||age< -250||age>=5000)return;
   const stage=this.doc.getElementById('world')?.parentElement;
   if(!stage)return;
   if(!this.layer){
    this.layer=this.doc.createElement('div');this.layer.id='chat-bubbles';
    this.layer.setAttribute('aria-hidden','true');stage.append(this.layer);
   }
   const node=this.doc.createElement('span');
   node.hidden=true;icon(node,row.text);
   this.layer.append(node);
   this.bubbles.set(key,{node,generation:speaker.generation,
    speaker:{entity_id:key,sender:row.sender},until:e.bridge_ms+5000,
    deadline:root.performance.now()+5000-Math.max(0,age)});
  }
  paintBubbles(canvas,sim,camera){
   if(!this.bubbles.size)return;
   if(!this.online()||this.doc.hidden){this.clearBubbles();return}
   const now=this.getContext().bridgeNow?.(),local=root.performance.now();
   for(const [id,item] of this.bubbles){
    if(!Number.isFinite(now)||now>=item.until||local>=item.deadline||!this.speaker(item.speaker,item.generation)){
     item.node.remove();this.bubbles.delete(id);continue;
    }
    const pos=item.generation?root.gameplay?.pos('3:'+id):sim.player.pos;
    const x=pos?.x-camera.x,y=pos?.y-camera.y;
    item.node.hidden=!(x>=0&&x<canvas.width&&y>=0&&y<canvas.height);
    if(!item.node.hidden&&(item.x!==x||item.y!==y||item.width!==canvas.width||item.height!==canvas.height)){
     // Prefer overhead. At the rim keep the sprite clear and point inward
     // from a side, without pinning off-screen actors to the viewport.
     const side=y<166||x<35||x>canvas.width-35;
     const right=x<canvas.width/2;
     const cx=side?x+(right?68:-68):x;
     const cy=side?Math.max(35,y-54):y-131;
     item.node.dataset.side=side?(right?'right':'left'):'above';
     item.node.style.left=(100*cx/canvas.width)+'%';
     item.node.style.top=(100*cy/canvas.height)+'%';
     Object.assign(item,{x,y,width:canvas.width,height:canvas.height});
    }
   }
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
   if(e.type==='chat_state'&&e.epoch===this.binding.epoch){
    const previous=this.lastLine;this.apply(e.chat);this.receivedLine(e,previous);
   }
   else if(e.type==='ready')this.paint();
  }
  syncMovement(){
   if(!this.binding)return;
   const reason=this.movementReason();
   if(reason===this.lastMovement&&reason===this.draftMovement)return;
   this.press.edit();
   this.contacts?.paint();
   this.paintDraft();
   this.lastMovement=reason;
  }
  async send(){
   if(!this.current()){this.clear();return}
   if(!this.online()||this.busy||this.composing||this.chat.request_count>=256)return;
   if(this.movementReason()){this.syncMovement();return}
   if(!this.validDraft()){this.notice='请检查收件角色、正文字符和字节数。';this.paint();return}
   if(typeof root.crypto?.randomUUID!=='function'){this.notice='当前环境无法生成安全请求编号，未发送。';this.paint();return}
   const channel=this.channel;
   const body={epoch:this.binding.epoch,request_id:root.crypto.randomUUID(),text:this.nodes.text.value};
   if(channel==='whisper')body.recipient=this.nodes.recipient.value;
   else body.channel=channel;
   if(channel==='party')body.party_revision=this.chat.channels.party_revision;
   if(this.binding.tagged)body.entry_generation=this.binding.entry;
   const flight={id:body.request_id,binding:this.binding,version:this.version};this.flight=flight;
   this.clearText();this.notice='正在发送，没有送达回执。';this.paint();
   try{
    const result=await (channel==='whisper'?this.onSend(body):this.onChannel(body));
    if(!this.current()||this.binding!==flight.binding)return;
    if(this.flight===flight)this.flight=null;
    // Every intervening SSE/snapshot takes precedence over this HTTP snapshot.
    if(this.version===flight.version){
     const chat=this.readChat(result?.chat);
     const message=chat?.messages.find(r=>r.request_id===flight.id&&r.direction==='outgoing');
     if(chat&&message&&message.channel===channel&&message.recipient===body.recipient&&message.text===body.text)this.apply(chat);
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
   if(this.nodes.channel)this.nodes.channel.disabled=!this.online()||!!this.composing;
   const hide=this.channel!=='local'||!this.online()||!this.available('local'),disabled=!this.canDraftEmote();
   const {emoteLabel,emote,gallery,icons}=this.nodes;
   if(emoteLabel)emoteLabel.hidden=hide;
   if(emote)emote.disabled=disabled;
   if(gallery){
    gallery.hidden=hide;
    if(hide)gallery.open=false;
   }
   for(const button of icons?.children||[])button.disabled=disabled;
   icon(length,!hide&&!this.composing?text.value:null);
   this.draftMovement=this.movementReason();
   send.disabled=!this.online()||!!this.draftMovement||this.busy||this.chat.request_count>=256||!this.validDraft(size);
   clear.disabled=!!this.composing||!recipient.value&&!text.value;
   if(length)length.textContent=this.composing?'正在选字':size===null?'含不支持的字符或换行':
    this.channel!=='whisper'&&text.value.trim()&&!channelTextOK(this.channel,text.value)?
     (this.channel==='local'?'请以汉字、字母或数字开头，或单独发送 @a 至 @o':'请以汉字、字母或数字开头'):
    this.channel==='local'&&emotes.has(text.value)?emotes.get(text.value)+' · 2 / 127 字节，发送后附近玩家可见':
    size+' / 127 字节'+(size>127?'，请缩短正文':size&&!text.value.trim()?'，正文不能全为空格':'');
   // Chat status is mirrored into the field log. Keep movement hints local to the composer.
   if(length&&this.online()&&this.draftMovement)length.textContent+=' · '+this.draftMovement;
  }
  paint(){
   this.contacts?.paint();
   const online=this.online(),rows=online?(this.chat?.messages||[]):[];
   const {channel,recipient}=this.nodes;
   if(channel){
    channel.value=this.channel;
    for(const option of channel.options)option.disabled=!this.available(option.value);
   }
   this.nodes.send.textContent='发送'+channels[this.channel];
   recipient.disabled=!online||this.channel!=='whisper';this.nodes.text.disabled=!online;
   this.paintDraft();
   this.lastMovement=this.draftMovement;
   const audience={whisper:'私聊已同步',local:'普通消息对附近玩家可见',party:'队伍消息发给当前队员'};
   this.nodes.status.textContent=this.notice||(this.chat?.request_count>=256?'本会话已达 256 次发送上限，重新进入后可继续。':online?audience[this.channel]+'，发送没有送达回执。':'聊天暂不可用，等待当前会话同步。');
   this.nodes.messages.replaceChildren(...rows.map(row=>{
    const item=this.doc.createElement('li'),heading=this.doc.createElement('p'),content=this.doc.createElement('p');
    const target=row.channel==='whisper'?row.recipient:channels[row.channel];
    const state=row.status==='received'&&row.channel!=='whisper'?'收到'+channels[row.channel]+'消息':labels[row.status];
    heading.textContent=(row.direction==='incoming'?'来自 '+row.sender:'发往 '+target)+' · '+state;
    content.textContent=row.channel==='local'&&emotes.has(row.text)?emotes.get(row.text):row.text??'';
    if(row.channel==='local')icon(content,row.text);
    item.append(heading,content);return item;
   }));
  }
 }
 root.ChatUI=ChatUI;
})(typeof window!=='undefined'?window:globalThis);
