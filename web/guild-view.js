/* Entry-scoped, owner-only read model. No rank inference or outgoing actions. */
(function(root){
 'use strict';
 const label=s=>typeof s==='string'&&!!s.trim()&&!/[\x00-\x1f\x7f-\x9f]/.test(s);
 const exact=(row,keys)=>row&&typeof row==='object'&&!Array.isArray(row)&&
  Object.keys(row).length===keys.length&&keys.every(k=>Object.hasOwn(row,k));
 const common=['owner','epoch','entry_generation','revision','mode'];
 function validate(v){
  if(v.mode==='outside'||v.mode==='unknown')return exact(v,common);
  if(!label(v.name))return false;
  if(v.mode==='invited')return exact(v,[...common,'name','inviter'])&&label(v.inviter)&&v.inviter!==v.owner;
  if(v.mode!=='member'||!exact(v,[...common,'name','members','channel','sequence','messages'])||
     !Array.isArray(v.members)||typeof v.channel!=='boolean'||!Number.isSafeInteger(v.sequence)||
     v.sequence<0||!Array.isArray(v.messages)||v.messages.length>32||v.sequence<v.messages.length||
     !v.channel&&(v.messages.length||v.sequence))return false;
  let leaders=0;
  const names=new Map();
  for(const m of v.members){
   if(!exact(m,['name','online','leader'])||!label(m.name)||names.has(m.name)||
      typeof m.online!=='boolean'||typeof m.leader!=='boolean')return false;
   if(m.leader)leaders++;
   names.set(m.name,m.online);
  }
  if(leaders!==1||names.get(v.owner)!==true)return false;
  for(const msg of v.messages){
   if(!exact(msg,['sender','text'])||!names.get(msg.sender)||!label(msg.text))return false;
  }
  return true;
 }
 function identity(view){
  return JSON.stringify([view.mode,view.name,view.inviter,view.channel,
   view.members?.map(m=>[m.name,m.leader,m.online])]);
 }
 class GuildView{
  constructor(binding){
   this.binding=binding;
   this.owner=binding.world.player?.name;
   this.revision=0;
   this.view=null;
  }
  apply(v){
   const b=this.binding;
   if(!v){this.view=null;return}
   if(!Number.isSafeInteger(b.epoch)||b.epoch<1||!Number.isSafeInteger(b.entry)||b.entry<1||
      v.epoch!==b.epoch||v.entry_generation!==b.entry)return;
   if(!Number.isSafeInteger(v.revision)||v.revision<1){
    this.revision=Infinity;this.view=null;return;
   }
   if(v.revision<this.revision)return;
   const old=this.view,same=v.revision===this.revision;
   this.revision=v.revision;
   if(!label(this.owner)||v.owner!==this.owner||!validate(v)){
    this.view=null;return;
   }
   if(same){
    // A conflicting roster at the same revision is unusable until a newer full image.
    if(!old||identity(old)!==identity(v)){this.view=null;return}
    if(v.mode!=='member'||v.sequence<old.sequence)return;
    if(v.sequence===old.sequence){
     const messages=x=>JSON.stringify(x.messages.map(m=>[m.sender,m.text]));
     if(messages(v)!==messages(old))this.view=null;
     return;
    }
   }
   this.view=JSON.parse(JSON.stringify(v));
  }
  paint(node,add){
   const v=this.view;
   if(!v||this.binding.world.player?.name!==this.owner||v.mode==='unknown'){
    add(node,'p','公会身份待核对，已隐藏名单与频道。');return;
   }
   if(v.mode==='outside'){add(node,'p','当前未加入公会。');return}
   if(v.mode==='invited'){
    add(node,'h3','公会邀请');
    add(node,'p',v.inviter+' 邀请你加入「'+v.name+'」。');
    add(node,'small','当前仅供查看，未发送答复。');return;
   }
   add(node,'h3',v.name+' · 成员 '+v.members.length+' 人');
   for(const m of v.members){
    const row=add(node,'div','');row.className='social-row';
    add(row,'strong',(m.leader?'会长':'成员')+' · '+m.name+(m.name===v.owner?'（我）':''));
    add(row,'small',m.online?'查询时在线':'查询时离线');
   }
   if(v.channel){
    add(node,'h3','公会频道');
    const log=add(node,'div','');log.id='guild-messages';
    this.paintMessages(log,add);
   }
   if(!v.channel)add(node,'small','当前仅供查看，不能办理公会事务或发送频道消息。');
  }
  paintMessages(log,add){
   log.replaceChildren();
   for(const msg of this.view.messages)add(log,'p',msg.sender+'　'+msg.text);
   log.scrollTop=log.scrollHeight;
  }
 }
 root.GuildView=GuildView;
})(window);
