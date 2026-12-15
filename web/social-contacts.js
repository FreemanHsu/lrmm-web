/* Friend operations travel via the private chat snapshot. Never infer membership
   from an HTTP success, and never refresh or retry an expired invitation. */
(function(root){
 'use strict';
 const nameOK=name=>typeof name==='string'&&/^[A-Za-z0-9]{1,12}$/.test(name);
 const id=value=>Number.isSafeInteger(value)&&value>0;
 class SocialContacts {
  constructor(ui,onContact){
   this.ui=ui;this.onContact=onContact;
   this.node=ui.doc.getElementById('chat-contacts');
   this.clear();
  }
  clear(){
   this.flight=null;this.uncertain=new Set();this.note='';this.node?.replaceChildren();
  }
  current(){
   return this.valid(this.ui.chat?.contacts);
  }
  valid(v){
   const ui=this.ui;
   if(!this.node||!ui.online()||!ui.binding.tagged||!id(v?.revision)||
      typeof this.onContact!=='function'||typeof v.notice!=='string'||typeof v.known!=='boolean'||
      !Array.isArray(v.friends)||v.friends.length>50||!v.friends.every(r=>nameOK(r?.name))||
      !Array.isArray(v.peers)||!v.peers.every(e=>nameOK(e?.name)&&typeof e.key==='string'&&id(e.generation))||
      !['invitations','pending','blocked'].every(k=>Array.isArray(v[k])&&v[k].every(nameOK)))return null;
   return v;
  }
  waiting(name,v){
   return this.uncertain.has(name)||!!v?.pending.includes(name);
  }
  hasInvitation(){
   const v=this.current();
   return !!v?.invitations.some(name=>!this.waiting(name,v));
  }
  markUnknown(action,name,v){
   if(action==='block'||action==='unblock'){
    this.note='私聊屏蔽状态尚未确认，请核对当前名单。';return;
   }
   if(v.pending.includes(name)||v.friends.some(r=>r.name===name))return;
   this.uncertain.add(name);
   this.note='好友操作结果尚未确认，请核对名单，勿重复提交。';
  }
  peer(e){
   const v=this.current();
   return v&&!this.flight&&e?.kind===3&&this.ui.binding.world.entities?.[e.key]===e&&
    v.peers.some(p=>p.name===e.name&&p.key===e.key&&p.generation===e.entry_generation)?v:null;
  }
  canInvite(e){
   const v=this.peer(e);
   return !!v&&!this.waiting(e.name,v)&&!v.friends.some(r=>r.name===e.name)&&!v.invitations.includes(e.name);
  }
  canBlock(e){
   const v=this.peer(e);
   return !!v&&!v.blocked.includes(e.name);
  }
  invite(e){
   if(this.canInvite(e))return this.act('invite',e.name,this.current(),e);
  }
  block(e){
   if(this.canBlock(e))return this.act('block',e.name,this.current(),e);
  }
  async act(action,name,view,entity){
   const ui=this.ui,binding=ui.binding;
   if(!view||this.current()!==view||this.flight||!nameOK(name)||typeof root.crypto?.randomUUID!=='function')return;
   if((entity&&!this.peer(entity))||(this.waiting(name,view)&&['invite','accept','decline'].includes(action)))return;
   if(!ui.nodes.panel.hasAttribute('data-front'))ui.doc.querySelector('[data-panel-target="chat-panel"]')?.click();
   if(ui.nodes.panel.hidden||binding!==ui.binding||this.current()!==view)return;
   if(ui.movementReason?.()){ui.syncMovement?.();return}
   const body={action,name,epoch:binding.epoch,entry_generation:binding.entry,
    request_id:root.crypto.randomUUID(),revision:view.revision};
   if(action==='invite'){
    if(!this.canInvite(entity))return;
    body.key=entity.key;body.generation=entity.entry_generation;
   }
   const flight={};this.flight=flight;this.note='正在提交…';this.paint();
   try{
    const result=await this.onContact(body);
    if(!ui.current()||binding!==ui.binding||this.flight!==flight)return;
    this.note='';
    const current=this.current();
    if(current){
     const chat=ui.readChat(result?.chat);
     // A message can change chat without advancing the private roster.
     // Keep current channel permissions, drafts, peers and messages.
     const next=chat?.active&&this.valid(chat.contacts);
     if(next&&next.revision>current.revision){
      ui.apply({...ui.chat,contacts:{...next,peers:current.peers}});
     }
     if(!next||next.revision<=view.revision){
      this.markUnknown(action,name,this.current()||current);
     }
    }
   }catch(error){
    if(binding===ui.binding&&this.flight===flight&&this.current()){
     if(error?.serverRejected)this.note='网关未接受好友操作，请核对名单。';
     else this.markUnknown(action,name,this.current());
    }
   }finally{
    if(this.flight===flight){this.flight=null;this.paint();root.socialUI?.alert?.()}
   }
  }
  paint(){
   const v=this.current();
   if(!v){this.node?.replaceChildren();return}
   // An unrelated status notification also advances revision. Transfer the
   // lock to the gateway only when this specific peer is pending or listed.
   for(const name of v.pending)this.uncertain.delete(name);
   for(const {name} of v.friends)this.uncertain.delete(name);
   const make=(tag,text)=>{const el=this.ui.doc.createElement(tag);el.textContent=text;return el};
   const rows=[make('h3','好友与私聊屏蔽')];
   if(this.note)rows.push(make('p',this.note));
   else if(v.notice&&!v.invitations.some(name=>this.waiting(name,v)))rows.push(make('p',v.notice));
   const row=text=>{const el=make('p',text+' ');rows.push(el);return el};
   const add=(el,label,click,waiting=false,local=false)=>{
    const button=make('button',label);button.type='button';button.disabled=!!this.flight||waiting||(!local&&!!this.ui.movementReason?.());
    button.addEventListener('click',()=>{if(v===this.current())click()});el.append(button);
   };
   for(const name of v.invitations){
    const el=row(name+(this.uncertain.has(name)?' · 结果未确认，请重新登录核对。':' 请求添加好友'));
    const waiting=this.waiting(name,v);
    add(el,'同意',()=>this.act('accept',name,v),waiting);
    add(el,'拒绝',()=>this.act('decline',name,v),waiting);
   }
   for(const name of v.pending)row(name+' · 等待好友名单或通知');
   for(const name of this.uncertain){
    if(!v.invitations.includes(name)&&v.peers.some(p=>p.name===name))row(name+' · 结果未确认，请重新登录核对。');
   }
   if(!v.friends.length)row(v.known?'当前没有已授权的好友。':'尚未收到好友名单。');
   for(const {name} of v.friends){
    const el=row(name);
    add(el,'私聊',()=>this.ui.draftTo(name),false,true);
    if(!v.blocked.includes(name))add(el,'屏蔽私聊',()=>this.act('block',name,v));
   }
   for(const name of v.blocked)add(row(name+' · 本次入图已屏蔽新私聊'),'解除屏蔽',()=>this.act('unblock',name,v));
   this.node.replaceChildren(...rows);
  }
 }
 root.SocialContacts=SocialContacts;
})(typeof window!=='undefined'?window:globalThis);
