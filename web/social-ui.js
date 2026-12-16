/* Common party and exchange views. Only authoritative, entry-bound snapshots
   grant actions. Closing this window cannot cancel a pending server write. */
(function(root){
 'use strict';
 const key={party:'party',trade:'player_trade'};
 const partyActions={invite:'组队邀请',accept:'接受组队',decline:'拒绝组队',transfer:'转让队长',leave:'离开队伍'};
 function pendingParty(op){
  return op?.status==='sending'||op?.status==='unconfirmed'||
   (op?.status==='sent_unconfirmed'&&op.action!=='decline');
 }
 function partyProgress(op,notice){
  if(!op)return '';
  const action=Object.hasOwn(partyActions,op.action)?partyActions[op.action]:'组队操作';
  if(op.status==='sending')return '正在发送'+action+'。';
  if(op.status==='unconfirmed')return action+'的发送结果不明。请核对队伍状态，请勿重发。';
  if(op.status!=='sent_unconfirmed')return '';
  if(op.action==='invite')return '已提交组队邀请，尚未确认对方收到。对方的本地答复时限不会撤销邀请，请勿重发。';
  if(notice&&['accept','decline'].includes(op.action))return '';
  if(op.action==='decline')return '已提交拒绝组队，尚未确认对方收到。';
  return '已提交'+action+'，请等待队伍状态更新。';
 }
 // Local expiry retires a preview. It says nothing about a write already observed.
 const inviteStep={invite:0,decline:0,expired:1,invite_sending:2,invite_uncertain:3,sent:4,declined:4,
  refused:5,unavailable:5};
 // Opening a vault does not advance the roster revision. Channel snapshots
 // and the HTTP result can arrive in either order for the same read.
 const vaultStep={available:0,reading:1,unknown:2,busy:3,closed:3,prior:3};
 function mergeVault(previous,next){
  if(!previous||!next)return next;
  const step=vaultStep[previous.status];
  return step===3||step>vaultStep[next.status]?previous:next;
 }
 const statuses={idle:'右击附近玩家，选择「交换」。请先靠近到一格以内并停步。',
  incoming:'想和你交易',requesting:'正在请求交易',outgoing:'等待对方接受',accepting:'等待开启交易',
  open:'核对报价',offering:'等待服务器同步报价',ready:'已准备，等待对方',both_ready:'双方已准备，请再次核对',
  confirming:'已提交结算，等待双方资产回执',confirmed:'已成交，个人资产核对一致',conflict:'交易状态冲突',
  unconfirmed:'交易结果未明，禁止补发',rejected:'交易未达成',rejecting:'正在拒绝',reject_sent:'拒绝已发出',
  cancelling:'正在取消',cancel_sent:'取消已发出',cancelled:'交易已取消'};
 const lateEvidence={
  partial:'仅收到部分资产变动。',
  assets_only:'本端资产符合报价，尚缺成交通知。',
  settled_notice:'后来收到成交通知，本端资产符合报价。',
  rejected_notice:'后来收到拒绝结算通知，本端资产未变。',
  cancelled_notice:'后来收到撤销通知，本端资产未变。',
  conflict:'后续回执、资产或对象与本次交易不符。'
 };
 const peer=({key,name,entry_generation})=>({key,name,entry_generation});
 const integer=(value,min,max)=>Number.isSafeInteger(value)&&value>=min&&value<=max;
 const vaultCounts=values=>Array.isArray(values)&&values.length===2&&
  integer(values[0],0,20)&&integer(values[1],0,20);
 function vaultRows(contents,counts){
  if(!contents||!vaultCounts(counts)||Object.keys(contents).length!==2)return null;
  const output=[];
  for(const [i,group,id,value] of [[0,'pets','resource','level'],[1,'items','item','count']]){
   const list=contents[group],slots=new Set();
   if(!Array.isArray(list)||list.length!==counts[i])return null;
   for(const row of list){
    if(!row||Object.keys(row).length!==3||!['slot',id,value].every(k=>Object.hasOwn(row,k))||
       !integer(row.slot,0,19)||slots.has(row.slot)||!integer(row[id],1,65535)||
       !integer(row[value],1,65535))return null;
    slots.add(row.slot);
    output.push({pet:i===0,slot:row.slot,id:row[id],value:row[value]});
   }
  }
  return output.sort((a,b)=>Number(b.pet)-Number(a.pet)||a.slot-b.slot);
 }
 // A local reply clock only removes actions. The gateway is authoritative.
 class AnswerClock{
  constructor(now,onEnd,verb='答复'){
   this.now=now;this.onEnd=onEnd;this.verb=verb;
  }
  clear(){
   if(this.timer!=null)root.clearTimeout(this.timer);
   this.timer=this.window=this.label=null;
  }
  bind(id,until,stop=Infinity){
   const prior=this.window?.id===id?this.window:null;
   this.clear();
   if(id==null||until===undefined&&!prior)return;
   const end=until===undefined?prior.until:integer(until,1,Number.MAX_SAFE_INTEGER)?until:0;
   // Same ticket: neither a repeated projection nor a backwards correction
   // to the bridge offset can extend the original local window.
   const w=this.window={id,until:Math.min(end,prior?.until??end),stop:Math.min(stop,prior?.stop??Infinity)};
   const tick=()=>{
    if(this.window!==w)return;
    const ms=this.remaining();
    if(!ms){this.timer=null;this.label=null;this.onEnd();return}
    this.draw(ms);
    this.timer=root.setTimeout(tick,Math.ceil(ms-(Math.ceil(ms/1000)-1)*1000));
   };
   // Initial rendering belongs to the projection that called bind().
   if(this.remaining()>0)tick();
  }
  remaining(){
   const w=this.window;
   if(!w)return null;
   const now=this.now(),local=root.performance.now();
   w.stop=Number.isFinite(now)?Math.min(w.stop,local+(w.until-now)):0;
   return Math.max(0,w.stop-local);
  }
  draw(ms,label=this.label){
   if(!label)return;
   this.label=label;
   label.textContent='本地'+this.verb+'还剩 '+Math.ceil(ms/1000)+' 秒';
  }
 }
 class SocialUI{
  constructor({document:doc,getContext,post,itemName,bridgeNow,movementReason=()=>''}){
   this.movementReason=movementReason;
   this.doc=doc;this.getContext=getContext;this.bridgeNow=bridgeNow;this.post=post;this.itemName=itemName;
   this.el=id=>doc.getElementById(id);
   this.partyClock=new AnswerClock(()=>this.bridgeNow?.(),()=>{this.paintParty();this.alert()});
   this.vaultClock=new AnswerClock(()=>root.Date.now(),()=>this.expireVaultDraft(),'确认');
   this.transferClock=new AnswerClock(()=>this.bridgeNow?.(),()=>{
    if(this.memberQuery?.transfer?.status!=='accept')return;
    this.clearTransferDraft();this.paintGuild();
   },'接任答复');
   this.transferPreview=new AnswerClock(()=>root.Date.now(),()=>this.expireTransferDraft(),'转让确认');
   this.guildClock=new AnswerClock(()=>this.bridgeNow?.(),()=>{
    if(this.admission?.status!=='decline')return;
    this.admissionDraft=null;this.paintGuild();this.alert();
   });
   this.tabs=[...doc.querySelectorAll('[data-social-tab]')];
   for(const tab of this.tabs)tab.onclick=()=>this.show(tab.dataset.socialTab);
   this.el('social-notice').onclick=()=>{
    const [tab,label]=this.alertTarget();
    if(tab&&label===this.el('social-notice').textContent)this.open(tab);
   };
   this.clear();
  }
  clear(){
   this.partyClock.clear();this.guildClock.clear();
   this.transferClock.clear();this.clearTransferDraft();
   this.retiredTransfer=this.pendingTransfer=0;this.transferSubmitted=false;
   this.retiredPartyTicket=0;
   this.charter=this.charterDraft=this.charterFlight=null;
   this.admission=this.admissionDraft=this.admissionFlight=this.inviteProgress=null;
   this.memberQuery=this.memberFlight=this.dutyFlight=this.vaultFlight=null;
   this.vaultRead=this.vaultReceipt=null;
   this.rosterScope=null;this.requiresRoster=false;
   this.refreshRevision=null;
   this.guildSend=null;
   if(this.binding?.world)delete this.binding.world.party;
   this.guild=this.binding=this.party=this.trade=this.flight=this.review=this.uncertain=null;
   this.show('chat');this.note('');this.paint();
  }
  show(tab){
   this.clearVaultDraft();
   if(this.vaultFlight)this.vaultFlight.cancelled=true;
   if(this.dutyFlight?.transferPreview)this.dutyFlight.cancelled=true;
   this.clearTransferDraft();
   this.charterDraft=this.dutyDraft=null;
   this.admissionDraft=null;
   this.tab=tab;
   for(const button of this.tabs){
    const selected=button.dataset.socialTab===tab;
    button.setAttribute('aria-pressed',String(selected));
    this.el(button.getAttribute('aria-controls')).hidden=!selected;
   }
   this.review=null;this.paintTrade();this.paintGuild();this.alert();
   this.el('chat-panel').scrollTop=0;
  }
  open(tab){
   const panel=this.el('chat-panel');
   if(!panel.hasAttribute('data-front'))this.doc.querySelector('[data-panel-target="chat-panel"]')?.click();
   this.show(tab);
  }
  note(text,scope=null){
   this.noticeScope=scope;
   this.el('social-status').textContent=text;
  }
  current(){
   const b=this.binding,c=this.getContext();
   return !!b&&c?.ready===true&&c.phase==='online'&&c.world===b.world&&c.epoch===b.epoch&&c.generation===b.generation;
  }
  sync(state,generation){
   if(!state.world||state.phase!=='online'){this.clear();return}
   if(this.binding?.world!==state.world||this.binding?.epoch!==state.epoch||
      this.binding?.entry!==state.entry_generation||this.binding?.generation!==generation){
    this.clear();
    this.binding={world:state.world,epoch:state.epoch,entry:state.entry_generation,generation};
    if(root.GuildView)this.guild=new root.GuildView(this.binding);
   }
   for(const kind in key)this.apply(kind,state[key[kind]]);
   this.applyMembers(state);
   this.applyCharter(state.charter);
   this.paint();
  }
  apply(kind,value){
   const b=this.binding;
   if(!b||!value||value.epoch!==b.epoch||value.entry_generation!==b.entry||!Number.isSafeInteger(value.revision)||
      value.revision<(this[kind]?.revision??0))return;
   if(kind==='party'){
    if(!Array.isArray(value.members)||!value.capabilities)return;
    if(this.party!==value){
     const prior=this.party?.invitation?.id,ticket=value.invitation;
     if(prior!==ticket?.id&&integer(prior,1,Number.MAX_SAFE_INTEGER))
      this.retiredPartyTicket=Math.max(this.retiredPartyTicket,prior);
     this.partyClock.bind(ticket?.id,ticket?.local_answer_until_ms);
    }
    b.world.party=value;
   }else{
    if(!Array.isArray(value.allowed)||!value.mine||!value.theirs)return;
    this.review=null;
   }
   this[kind]=value;
   if(this.uncertain?.kind===kind&&value.revision>this.uncertain.revision){
    this.uncertain=null;this.note('');
   }
  }
  event(e){
   if(e.type==='ready'&&this.current()){this.paint();return}
   if(!this.binding||e.epoch!==this.binding.epoch||
      (e.generation!==undefined&&e.generation!==this.binding.generation))return;
   if(e.type==='guild_charter'){
    if(this.current()&&e.entry_generation===this.binding.entry){
     this.applyCharter(e.charter);this.paintGuild();this.alert();
    }
    return;
   }
   if(e.type==='guild_state'){
    if(this.current()&&this.guild&&e.entry_generation===this.binding.entry){
     const previous=this.guild.view,prior=this.memberQuery,admission=this.admission;
     this.applyMembers(e);
     const next=this.guild.view,log=this.el('guild-messages');
     if(this.tab==='guild'&&previous?.channel&&next?.channel&&previous.revision===next.revision&&
        prior===this.memberQuery&&admission===this.admission&&log&&this.el('social-guild').contains(log)){
      this.guild.paintMessages(log,this.add.bind(this));
      this.paintRosterHint();
     }else this.paintGuild();
     this.alert();
    }
    return;
   }
   if(this.tab==='guild'&&(e.type==='gold'||(e.type==='player_growth'&&e.actor_kind===3))){
    const binding=this.binding;
    // Read only the world projection after GameplayUI validates the event.
    Promise.resolve().then(()=>{
     if(this.binding===binding&&this.tab==='guild')this.paintGuild();
    });
   }
   if(e.type==='chat_state'){this.alert();return}
   if(this.ownerRow&&(e.actor_kind===3&&(e.type==='player_growth'||e.type==='player_stats'||
      e.type==='vitals'&&(e.index===10||e.index===12))||
      e.type==='entity_state'&&e.key==='3:'+this.ownerRow.member.entity_id)){
    const b=this.binding;
    if(b.ownerPending||e.entry_generation!==undefined&&e.entry_generation!==b.entry||
       e.entity_id!=null&&e.entity_id!==this.ownerRow.member.entity_id)return;
    // GameplayUI reduces this event after SocialUI. Read its accepted projection
    // at the end of this turn, never the raw event or a previous map's row.
    b.ownerPending=true;
    Promise.resolve().then(()=>{
     b.ownerPending=false;
     if(this.binding===b&&this.ownerRow&&this.current())this.paintMember(this.ownerRow);
    });
    return;
   }
   if(e.type==='entity'||e.type==='entity_removed'){
    // The world reducer has already replaced or removed the remote entity.
    // Leadership binds the visible object. Trade binds name, key and appearance.
    const key=e.type==='entity'?e.entity?.key:e.key;
    if(this.party?.invitation&&key==='3:'+this.party.invitation.entity_id&&!this.partyPeerCurrent()){
     this.paintParty();this.alert();
    }
    const a=this.admission;
    if(a?.key===key&&(a?.status==='invite'||a?.status==='decline')&&!this.guildPeerCurrent(a)){
     // Retire the local preview only. A confirmed write still needs its reply.
     if(this.admissionFlight)this.admissionFlight.lostPeer=true;
     this.admissionDraft=null;this.paintGuild();this.alert();
    }
    if(this.trade?.locked&&this.trade.peer?.key===key&&!this.tradePeerCurrent()){
     this.paintTrade();this.alert();
    }
    if(this.transferPeers.has(key)){
     const {name,target}=this.transferPeers.get(key),current=this.binding.world.entities[key];
     if((current?.name===name?current:null)!==target)this.paintParty();
    }
    return;
   }
   const kind=e.type==='party_state'?'party':e.type==='player_trade'?'trade':null;
   if(!kind)return;
   const before=this[kind];
   this.apply(kind,e[key[kind]]);
   if(before===this[kind])return;
   if(kind==='party')this.paintParty();else this.paintTrade();
   this.alert();
  }
  partyPeerCurrent(){
   const ticket=this.party?.invitation;
   if(!ticket||!integer(ticket.id,1,Number.MAX_SAFE_INTEGER)||ticket.id<=this.retiredPartyTicket)return false;
   const key='3:'+ticket.entity_id,actor=this.binding?.world.entities?.[key];
   if(integer(ticket.entity_id,0,8191)&&actor?.kind===3&&actor.key===key&&actor.id===ticket.entity_id&&
      actor.id!==this.binding.world.player.entity_id&&actor.name===ticket.name&&
      integer(ticket.peer_entry_generation,1,Number.MAX_SAFE_INTEGER)&&actor.entry_generation===ticket.peer_entry_generation&&
      integer(ticket.local_answer_until_ms,1,Number.MAX_SAFE_INTEGER))return true;
   // Receipt and world changes can arrive in either order. Never rebind a
   // retired ticket to a later appearance, even when name and handle match.
   this.retiredPartyTicket=ticket.id;
   this.partyClock.clear();
   return false;
  }
  visiblePeer(e,kind){
   const w=this.binding?.world,maxId=kind==='trade'?1023:8191;
   return !!(w&&e?.kind===3&&integer(e.id,0,maxId)&&e.key==='3:'+e.id&&w.entities?.[e.key]===e&&
    typeof e.name==='string'&&e.name&&integer(e.entry_generation,1,Number.MAX_SAFE_INTEGER)&&
    integer(w.player?.entity_id,0,maxId)&&typeof w.player.name==='string'&&w.player.name&&
    e.id!==w.player.entity_id&&e.name!==w.player.name);
  }
  tradePeerCurrent(){
   const p=this.trade?.peer,e=this.binding?.world.entities?.[p?.key];
   // The trade binding carries key, name and generation, not a separate actor id.
   return !!(p&&this.visiblePeer(e,'trade')&&e.key===p.key&&e.name===p.name&&e.entry_generation===p.entry_generation);
  }
  syncMovement(){
   if(!this.binding)return;
   const reason=this.movementReason();
   // An input event can observe a short move that starts and ends between frames.
   const refreshGuild=reason!==this.guildMovement||this.refreshGuildSend&&reason!==this.guildSendMovement;
   if(reason===this.partyMovement&&reason===this.tradeMovement&&!refreshGuild)return;
   if(!this.current())return;
   if(refreshGuild)this.syncGuildMovement(reason);
   if(reason!==this.partyMovement)this.paintParty();
   if(reason===this.tradeMovement)return;
   // Rebuilding the whole exchange would discard the player's draft.
   this.tradeMovement=reason;
   this.tradeWarning.textContent=reason;
   for(const button of this.el('social-trade').querySelectorAll('[data-trade-action]')){
    const action=button.dataset.tradeAction;
    button.disabled=!this.allowed('trade',action==='commit'?'confirm':action);
   }
  }
  allowed(kind,action){
   if(!this.current()||this.flight||this.uncertain||this.movementReason())return false;
   if(kind!=='trade'&&kind!=='party')return false;
   if(kind==='trade')return this.trade?.allowed.includes(action)&&(action==='invite'||this.tradePeerCurrent());
   if(pendingParty(this.party?.operation)||action==='invite'&&this.partyFull())return false;
   if((action==='accept'||action==='decline')&&(!this.partyPeerCurrent()||!(this.partyClock.remaining()>0)))return false;
   return !this.trade?.locked&&this.party?.capabilities[action]===true;
  }
  partyFull(){
   const p=this.party;
   return !!(p?.active&&integer(p.capacity,2,Number.MAX_SAFE_INTEGER)&&p.members.length>=p.capacity);
  }
  guildPeerCurrent(a){
   const e=this.binding?.world.entities?.[a.key];
   return e?.kind===3&&e.key===a.key&&e.name===(a.status==='invite'?a.target:a.leader)&&
    integer(a.generation,1,Number.MAX_SAFE_INTEGER)&&e.entry_generation===a.generation;
  }
  canGuildInvite(e){
   const a=this.admission,v=this.guild?.view;
   return !!(a?.status==='invite'&&this.current()&&a.owner===a.leader&&
    this.binding.world.player?.guild?.rank===12&&this.binding.world.map===a.map&&v?.revision===a.revision&&
    v.name===a.name&&v.members.some(m=>m.leader&&m.online&&m.name===a.owner)&&
    this.matchesRoster(v)&&!this.admissionFlight&&this.guildPeerCurrent(a)&&this.binding.world.entities[a.key]===e);
  }
  guildInvite(e){
   if(this.movementReason()||!this.canGuildInvite(e))return;
   this.open('guild');
   return this.admissionAction(this.admission,null);
  }
  canInvite(kind,e){
   // A moving party peer may use all 13 bits. Trade has a narrower actor field.
   return !!(this.allowed(kind,'invite')&&this.visiblePeer(e,kind)&&
    (kind!=='party'||!this.party.members.some(m=>m.name===e.name))&&
    root.chatUI?.chat?.contacts?.peers?.some(p=>p.name===e.name&&p.key===e.key&&p.generation===e.entry_generation));
  }
  invite(kind,e){
   if(!this.canInvite(kind,e))return;
   this.open(kind);
   return this.send(kind,'invite',this[kind],{[kind==='trade'?'peer':'target']:peer(e)});
  }
  async send(kind,action,view,extra={}){
   if(!view||this[kind]!==view||!this.allowed(kind,action))return;
   if(typeof root.crypto?.randomUUID!=='function'){this.note('当前环境不能安全生成请求编号。');return}
   const {epoch,entry_generation,revision}=view;
   const body={epoch,entry_generation,revision,request_id:root.crypto.randomUUID(),action,...extra};
   if(kind==='trade'&&action!=='invite')body.peer=view.peer;
   if(kind==='trade'&&['ready','confirm'].includes(action))body.expected={mine:view.mine,theirs:view.theirs};
   const ticket=this.flight={kind,revision};
   this.review=null;this.note('正在提交…');this.paint();
   try{
    const result=await this.post(kind==='party'?'/api/party':'/api/player-trade',body);
    if(this.flight!==ticket||!this.current())return;
    // HP and position updates replace the party object without changing
    // its revision. They cannot acknowledge a request or supersede a newer reply.
    const reply=result?.[key[kind]];
    if(reply?.revision>this[kind].revision)this.apply(kind,reply);
    if(this[kind].revision<=revision)throw Error('没有收到当前操作状态');
    this.note('');
   }catch(error){
    if(this.flight!==ticket)return;
    if(this[kind].revision>revision)this.note('');
    else if(error.serverRejected)this.note(error.message);
    else{this.uncertain=ticket;this.note('未能核实发送结果。暂停操作，请同步核对，不会自动重发。')}
   }finally{
    if(this.flight===ticket){this.flight=null;this.paint()}
   }
  }
  add(parent,tag,text){
   const node=this.doc.createElement(tag);node.textContent=text;parent.append(node);return node;
  }
  button(parent,kind,action,label,run,fields){
   const button=this.add(parent,'button',label);button.type='button';button.dataset[kind+'Action']=action;
   const press=fields&&root.ChatUI.draftPress(button);
   if(press)for(const field of fields)field.addEventListener('input',press.edit);
   button.disabled=!this.allowed(kind,action==='commit'?'confirm':action);
   button.onclick=()=>{
    if(!parent.contains(button)||button.disabled)return;
    if(this.movementReason()){this.syncMovement();return}
    if(press&&!press.take())return this.note('报价已变化，未发送。请重新核对。','quote');
    if(kind==='trade'&&!this.tradePeerCurrent()){
     this.paintTrade();this.alert();return;
    }
    run();
   };
  }
  alertTarget(){
   if(this.admission?.status==='decline'&&this.canDeclineGuild(this.admission)&&this.guildClock.remaining()!==0)return ['guild','收到入会邀请'];
   if(this.charter?.status==='invited')return ['guild','收到建会邀请'];
   if(this.partyPeerCurrent()&&this.partyClock.remaining()>0)return ['party','收到组队邀请'];
   if(this.trade?.status==='incoming'&&this.tradePeerCurrent())return ['trade','收到交易邀请'];
   if(this.trade?.locked&&(this.tab!=='trade'||this.el('chat-panel').hidden))return ['trade','查看交易'];
   if(root.chatUI?.contacts?.hasInvitation())return ['chat','收到好友申请'];
   return [null,''];
  }
  alert(){
   const node=this.el('social-notice'),[,label]=this.alertTarget();
   node.hidden=!label;node.textContent=label;
  }
  applyCharter(v){
   const b=this.binding;
   if(v&&b&&(v.epoch!==b.epoch||v.entry_generation!==b.entry||
       v.revision<(this.charter?.revision??0)))return;
   this.charterDraft=this.charter=null;
   if(!v||!b||v.owner!==b.world.player?.name||!integer(v.revision,1,Number.MAX_SAFE_INTEGER)||
      !Array.isArray(v.founders)||v.founders.length!==4||!v.founders.includes(v.owner)||
      !v.founders.every(x=>typeof x==='string'&&/^[A-Za-z0-9]{1,12}$/.test(x))||
      new Set(v.founders.map(x=>x.toLowerCase())).size!==4||
      typeof v.name!=='string'||!/^[A-Za-z][A-Za-z0-9]{3,9}$/.test(v.name)||
      !integer(v.gold,0,4294967295)||v.fee!==1000000||
      !['available','waiting','invited','pending','unconfirmed','declined','rechecked','result','verified'].includes(v.status))return;
   this.charter=v;
  }
  async charterAction(v,action,token){
   if(this.charter!==v||this.charterFlight||!this.current()||this.tab!=='guild'||
      this.binding.world.player.gold!==v.gold)return;
   const ticket=this.charterFlight={};
   this.clearTransferDraft();
   this.charterDraft=this.dutyDraft=null;this.note('');this.paintGuild();
   try{
    const result=await this.post('/api/guild/charter',{view:v,action,token});
    if(!this.current()||this.charterFlight!==ticket||this.charter!==v)return;
    if(token===null){
     if(this.tab==='guild'&&typeof result?.token==='string'&&/^[a-f0-9]{32}$/.test(result.token))
      this.charterDraft={v,action,token:result.token};
    }else if(result?.charter?.revision>v.revision)this.applyCharter(result.charter);
    else throw Error('未确认');
   }catch(error){
    if(this.charterFlight!==ticket||this.charter!==v)return;
    if(token!==null)this.charter={...v,status:'unconfirmed'};
    this.note(error.serverRejected?error.message:'未能核实本次提案，请核对会籍与余额。');
   }finally{
    if(this.charterFlight===ticket){this.charterFlight=null;this.paintGuild();this.alert()}
   }
  }
  paintCharter(node,v){
   const leader=v.owner===v.founders[0],draft=this.charterDraft;
   this.add(node,'h3','开设公会 · '+v.name);
   this.add(node,'p','会长 · '+v.founders[0]);
   this.add(node,'p','发起人 · '+v.founders.slice(1).join('、'));
   this.add(node,'small','三人同意后预计从会长扣除 100 万 GP。你的余额 '+v.gold+' GP。');
   const notes={waiting:'等待会长发起提案。',pending:'已提交，等待四方结果。请勿重发。',
    unconfirmed:'结果待核，请保留记录，勿重发。',declined:'收到拒绝结果。请退出并重新登录核对。',
    rechecked:'本次提案已结束。重新入图时未入会，余额未变。',
    result:'已收到本人的成立结果，余额与预期一致。请退出并重新登录核对会籍。',
    verified:'已核对本人会籍和余额。成员名单和权限需另行确认。'};
   if(notes[v.status]){this.add(node,'p',notes[v.status]);return}
   const action=leader?'propose':'decline';
   if(v.status!==(leader?'available':'invited')||this.binding.world.map!=='057'||
      this.binding.world.player.gold!==v.gold||leader&&v.gold<v.fee){
    this.add(node,'p','请在马吉利塔核对身份、等级和余额。');return;
   }
   const button=(text,run,local=false)=>{
    const n=this.add(node,'button',text);n.type='button';n.dataset.charter=text;
    n.disabled=!!this.charterFlight;
    if(!local)this.guildControl(n);
    n.onclick=()=>{if(node.contains(n)&&!n.disabled&&(local||!this.movementReason())&&this.charter===v)return run()};
   };
   if(draft?.v===v){
    const agree=draft.action==='agree';
    this.add(node,'p',leader?'将向以上三人发送建会邀请。若成立，预计余额 '+(v.gold-v.fee)+' GP，发出后无法自行撤回。':
     agree?'同意后可能立即入会，退出或换会可能受限。确认后无法自行撤回。':'拒绝将结束本次建会提案。');
    button(leader?'确认发起':agree?'确认同意建会':'确认拒绝',()=>this.charterAction(v,draft.action,draft.token));
    button('取消',()=>{this.charterDraft=null;this.paintGuild()},true);
   }else{
    this.add(node,'small','四人请在马吉利塔兵斌附近停稳。'+(v.consent===true?'预览有效 30 秒。':'当前仅支持发起与拒绝。'));
    if(!leader&&v.consent===true)button('核对同意建会',()=>this.charterAction(v,'agree',null));
    button(leader?'核对建会提案':'核对拒绝邀请',()=>this.charterAction(v,action,null));
   }
  }
  paint(){this.paintParty();this.paintTrade();this.paintGuild();this.alert()}
  memberBound(q){
   const p=this.binding?.world.player,g=p?.guild,s=this.rosterScope;
   return !!q&&this.current()&&this.memberQuery===q&&q.owner===p?.name&&q.name===g?.name&&
    integer(g?.id,1,65535)&&integer(g.rank,10,12)&&s?.id===g.id&&s.rank===g.rank&&
    s.revision===q.revision&&q.epoch===this.binding.epoch&&q.entry_generation===this.binding.entry;
  }
  checkMemberAction(q,query=false){
   // Recheck at activation. A key or pointer can be held across a badge
   // update before the next panel repaint.
   if(this.memberBound(q)&&(query||this.binding.world.map==='057'&&this.matchesRoster(this.guild?.view)))return true;
   this.clearTransferDraft();this.dutyDraft=this.admissionDraft=null;
   this.paintGuild();
   return false;
  }
  matchesRoster(v){
   const s=this.rosterScope,q=this.memberQuery,p=this.binding?.world.player;
   return !!s&&q?.status==='available'&&s.status==='available'&&s.revision===q.revision&&
    p?.name===q.owner&&p.guild?.name===q.name&&p.guild.id===s.id&&p.guild.rank===s.rank&&
    v?.mode==='member'&&v.owner===q.owner&&v.name===q.name&&v.revision===q.revision&&
    v.epoch===q.epoch&&v.entry_generation===q.entry_generation&&Array.isArray(v.members)&&
    v.members.find(row=>row?.name===q.owner)?.leader===(s.rank===12);
  }
  applyMembers(state){
   const b=this.binding,a=state.guild_invite??state.guild_departure??state.guild_admission;
   // A delivery warning must not replace the active composer or grant any action.
   const {refresh_needed,...m}=state.guild_members??{};
   if(a&&b&&a.epoch===b.epoch&&a.entry_generation===b.entry&&a.owner===b.world.player?.name&&
      integer(a.revision,1,Number.MAX_SAFE_INTEGER)){
    if(a.revision<(this.admission?.revision??0))return;
    // The roster revision need not change during one immediate invitation.
    // A late query must not restore a button or overwrite a refusal notice.
    const invite=state.guild_invite===a,prior=this.inviteProgress;
    // A projection without the invitation hides the panel. It cannot undo a
    // local deadline or a recorded write, even if the next query is older.
    const same=invite&&prior&&['epoch','entry_generation','owner','leader','target','name']
     .every(k=>a[k]===prior[k]);
    const advances=!same||a.revision>prior.revision||a.revision===prior.revision&&
     (inviteStep[a.status]>inviteStep[prior.status]||a.status===prior.status);
    if(advances){
     if(invite&&inviteStep[a.status]>0)this.inviteProgress=a;
     if(JSON.stringify(a)!==JSON.stringify(this.admission))this.admission=a;
    }
   }else this.admission=null;
   const ticket=this.admission;
   if(ticket?.status==='decline'){
    this.guildClock.bind(JSON.stringify([ticket.leader,ticket.target,ticket.name,ticket.key,ticket.generation]),
     ticket.local_answer_until_ms);
   }else this.guildClock.clear();
   if(this.admissionDraft?.view!==ticket)this.admissionDraft=null;
   if(Object.hasOwn(state,'guild_members'))this.requiresRoster=true;
   const badge=b?.world.player?.guild;
   if(b&&m.epoch===b.epoch&&m.entry_generation===b.entry&&integer(badge?.id,1,65535)&&
      integer(badge.rank,10,12)&&(!this.rosterScope||badge.id===this.rosterScope.id)&&
      m.owner===b.world.player?.name&&m.name===b.world.player?.guild?.name&&
      integer(m.revision,1,Number.MAX_SAFE_INTEGER)&&['unknown','available','pending','changed'].includes(m.status)){
    const previous=this.rosterScope;
    // Grades 10 and 11 have the same leader flag. A channel update at the
    // old revision cannot authenticate a changed grade or restore a listing.
    if(previous&&m.revision===previous.revision&&previous.rank!==badge.rank){
     previous.status='changed';
     this.memberQuery=this.vaultRead=this.refreshRevision=null;
     this.clearTransferDraft();this.dutyDraft=this.admissionDraft=null;
     this.guild?.apply(null);
     return;
    }
    if(previous&&(m.revision<previous.revision||m.revision===previous.revision&&
       previous.status!=='available'&&m.status==='available'))return;
    this.rosterScope={id:badge.id,rank:badge.rank,status:m.status,revision:m.revision};
    if(this.memberQuery?.revision!==m.revision)this.dutyDraft=null;
    else if(m.status==='available'&&m.vault&&this.memberQuery.status==='available'){
     m.vault=mergeVault(this.memberQuery.vault,m.vault);
    }
    this.observeTransfer(m);
    if(JSON.stringify(m)!==JSON.stringify(this.memberQuery)){
     this.clearTransferDraft();
     this.memberQuery=m;
    }
   }else this.memberQuery=null;
   // A view-only adapter can supply a read model without action metadata.
   // Once this entry binds both, consume the membership and roster together.
   const image=state.guild_view;
   const bound=this.requiresRoster;
   this.guild?.apply(bound&&image?.mode==='member'&&!this.matchesRoster(image)?null:image);
   const v=this.guild?.view;
   if(!this.matchesRoster(v)||this.memberQuery?.vault!==this.vaultRead?.vault)this.vaultRead=null;
   if(!v?.channel||this.memberQuery?.status!=='available'||v.revision!==m.revision){
    this.refreshRevision=null;
   }else if(refresh_needed===true&&v.members.some(row=>!row.online)){
    this.refreshRevision=v.revision;
   }else if(this.refreshRevision!==v.revision)this.refreshRevision=null;
  }
  paintRosterHint(){
   const hint=this.el('guild-refresh-hint');
   if(hint)hint.textContent=this.refreshRevision&&this.refreshRevision===this.memberQuery?.revision?
    '有公会消息未能显示，请刷新会员名单再接收新消息。刷新会清空消息和草稿。':
    '刷新会员名单会清空消息和草稿。';
  }
  guildComposer(node,q){
   const v=this.guild?.view;
   if(!v?.channel||v.revision!==q.revision||v.owner!==q.owner||v.name!==q.name||
      q.status!=='available'||this.memberFlight)return;
   const field=this.add(node,'input',''),send=this.add(node,'button','发送到公会');
   field.id='guild-text';field.maxLength=127;field.placeholder='输入公会消息';
   field.setAttribute('aria-label','公会消息');field.autocomplete='off';
   send.id='guild-send';send.type='button';
   const hint=this.add(node,'small','');
   hint.id='guild-refresh-hint';hint.setAttribute('role','status');
   this.paintRosterHint();
   const press=root.ChatUI.draftPress(send);
   let composing=false;
   const valid=()=>this.current()&&node.contains(field)&&this.guild?.view?.channel&&
    this.matchesRoster(this.guild.view)&&
    this.guild.view.revision===v.revision&&this.memberQuery?.revision===q.revision;
   const update=()=>{
    const text=field.value;
    this.guildSendMovement=this.movementReason();
    send.disabled=!!this.guildSendMovement||!!this.guildSend||composing||!valid()||!text.trim()||
     !/^[a-zA-Z0-9\u4e00-\u9fa5]/.test(text.trimStart())||
     !/^[\x20-\x7e\u4e00-\u9fa5\uff01-\uff5e\u3000〇、。…—·“”‘’《》〈〉「」『』【】￥]+$/.test(text)||
     text.replace(/[^\x20-\x7e]/g,'xx').length>127;
   };
   this.refreshGuildSend=()=>{press.edit();update()};
   field.oninput=()=>{press.edit();update()};
   field.addEventListener('compositionstart',()=>{press.edit();composing=true;update()});
   field.addEventListener('compositionend',()=>{composing=false;update()});
   field.onkeydown=e=>{if(e.key==='Enter'){e.stopPropagation();if(!composing&&!e.isComposing&&e.keyCode!==229)e.preventDefault()}};
   send.onclick=async()=>{
    if(!press.take()){
     if(valid())this.note('公会草稿已变化，未发送。请重新核对。');
     return;
    }
    update();if(send.disabled||!root.crypto?.randomUUID)return;
    const ticket=this.guildSend={},text=field.value;
    field.disabled=true;update();
    const {epoch,entry_generation,revision}=q;
    this.note('正在发送公会消息…');
    try{
     const reply=await this.post('/api/guild/chat',{epoch,entry_generation,revision,request_id:root.crypto.randomUUID(),text});
     if(reply?.status!=='sent_unconfirmed')throw Error('unknown');
     if(this.guildSend===ticket&&valid())this.note('公会消息已发出，送达情况以收件方为准。');
    }catch(e){
     if(this.guildSend===ticket&&valid())this.note('消息结果未确认，不会重发。');
    }finally{
     if(this.guildSend===ticket){
      this.guildSend=null;
      if(valid()){field.value='';field.disabled=false;update()}else this.paintGuild();
     }
    }
   };
   update();
  }
  async changeDuty(q,option,token){
   if(this.dutyFlight||this.memberFlight||this.guildSend||!this.current()||this.tab!=='guild'||
      this.memberQuery?.revision!==q.revision||this.guild.view?.revision!==q.revision)return;
   if(!this.checkMemberAction(q))return;
   const ticket=this.dutyFlight={}, {target,grade}=option;
   this.dutyDraft=null;this.note('');this.paintGuild();
   try{
    const {epoch,entry_generation,revision}=q;
    const reply=await this.post('/api/guild/duty',{epoch,entry_generation,revision,target,grade,token});
    if(this.dutyFlight!==ticket||!this.current()||this.memberQuery?.revision!==revision)return;
    if(token===null&&this.tab==='guild'&&typeof reply?.token==='string'&&/^[a-f0-9]{32}$/.test(reply.token)){
     this.dutyDraft={revision,target,grade,token:reply.token};
    }else if(token!==null){
     this.memberQuery={...q,status:'changed'};this.guild.apply(null);
    }
   }catch(e){
    if(this.dutyFlight!==ticket||this.memberQuery?.revision!==q.revision)return;
    if(token!==null){this.memberQuery={...q,status:'changed'};this.guild.apply(null)}
    this.note(token===null?'请在马吉利塔结束组队和交易，靠近该成员并刷新名单。':'请重登核对职务，勿重发。');
   }finally{
    if(this.dutyFlight===ticket){this.dutyFlight=null;this.paintGuild()}
   }
  }
  clearTransferDraft(){
   this.transferPreview.clear();this.transferDraft=null;
  }
  expireTransferDraft(){
   if(!this.transferDraft)return;
   this.clearTransferDraft();
   this.note('转让确认已过期，请重新核对。');this.paintGuild();
  }
  observeTransfer(m){
   const t=m.transfer;
   // An old roster or a later expiry cannot retract a submitted confirmation.
   if(this.transferSubmitted){
    m.status='changed';m.transfer={status:'pending'};return;
   }
   if(t?.status==='pending')this.pendingTransfer=Math.max(this.pendingTransfer,m.revision);
   if(m.revision<=this.pendingTransfer){m.transfer={status:'pending'};return}
   if(t?.status==='expired')this.retiredTransfer=Math.max(this.retiredTransfer,m.revision);
   if(t?.status!=='accept')return;
   const until=t.local_answer_until_ms;
   if(m.revision<=this.retiredTransfer||!integer(until,1,Number.MAX_SAFE_INTEGER)){
    m.transfer={...t,status:'expired'};return;
   }
   this.transferClock.bind(JSON.stringify([m.revision,t.leader,t.successor]),until);
   if(!this.transferClock.remaining())m.transfer={...t,status:'expired'};
  }
  transferControls(node,q,p){
   const t=q.transfer,v=this.guild?.view;
   if(!t)return false;
   if(t.status==='pending'){
    this.add(node,'p','转让待核对，请双方退出重登并查名单，勿重发。');return false;
   }
   if(!v||v.mode!=='member'||v.revision!==q.revision||q.status!=='available'||
      !v.members.some(m=>m.online&&m.leader&&m.name===t.leader)||
      !v.members.some(m=>m.online&&!m.leader&&m.name===t.successor)||
      t.leader===t.successor||this.binding.world.map!=='057')return false;
   const leader=t.leader===q.owner&&p.guild.rank===12;
   if(!leader&&(t.successor!==q.owner||p.guild.rank===12))return false;
   if(!leader&&t.status==='waiting'){
    this.add(node,'small','未收到本次会长转让邀请。收到后请先核对双方姓名。');return false;
   }
   if(!leader&&t.status==='expired'){
    this.add(node,'p','本次邀请已失效，请双方重新登录核对。');return false;
   }
   if(t.status!==(leader?'propose':'accept'))return false;
   if(!leader&&!this.transferClock.remaining()){
    this.clearTransferDraft();
    this.add(node,'p','本地接任答复窗口已关闭，请核对会籍。');return false;
   }
   const draft=this.transferDraft?.q===q?this.transferDraft:null;
   const button=(text,act,local=false)=>{
    const b=this.add(node,'button',text);b.type='button';b.dataset.transfer=text;
    if(!local)this.guildControl(b);
    b.onclick=()=>{if(node.contains(b)&&(local||!this.movementReason()))return act()};
   };
   this.add(node,'h3',leader?'转让会长':'收到会长转让邀请');
   this.add(node,'p',t.leader+' → '+t.successor);
   if(!leader)this.transferClock.draw(this.transferClock.remaining(),this.add(node,'small',''));
   if(!draft){
    button(leader?'核对转让会长':'核对接任会长',()=>this.transferAction(q,null));
    return false;
   }
   this.add(node,'p','「'+q.name+'」接任后原会长将成为普通会员，失去管理权限。双方需重新登录核对。');
   if(leader)this.transferPreview.draw(this.transferPreview.remaining(),this.add(node,'small',''));
   button(leader?'确认发出转让邀请':'确认接任会长',()=>this.transferAction(q,draft.token));
   button('取消',()=>{this.clearTransferDraft();this.paintGuild()},true);
   return true;
  }
  async transferAction(q,token){
   if(!this.current()||this.tab!=='guild'||this.memberQuery!==q||this.guild?.view?.revision!==q.revision||
      this.dutyFlight||this.guildSend||this.memberFlight)return;
   if(!this.checkMemberAction(q))return;
   const {epoch,entry_generation,revision,transfer}=q;
   if(this.transferSubmitted||transfer.status==='accept'&&!this.transferClock.remaining()){
    this.clearTransferDraft();this.paintGuild();return;
   }
   if(token!==null){
    if(this.transferDraft?.q!==q||this.transferDraft.token!==token)return;
    if(!this.transferPreview.remaining())return this.expireTransferDraft();
    this.transferSubmitted=true;this.transferClock.clear();
   }
   // Bound the private preview from before POST, including its round trip.
   const ticket=this.dutyFlight={transferPreview:token===null};
   const until=root.Date.now()+30000,stop=root.performance.now()+30000;
   this.clearTransferDraft();this.note('');this.paintGuild();
   try{
    const reply=await this.post('/api/guild/transfer',{epoch,entry_generation,revision,transfer,token});
    if(this.dutyFlight!==ticket||!this.current()||this.memberQuery!==q)return;
    if(token===null&&!ticket.cancelled&&this.tab==='guild'&&this.el('chat-panel').hasAttribute('data-front')&&
       (transfer.status!=='accept'||this.transferClock.remaining()>0)&&
       typeof reply?.token==='string'&&/^[a-f0-9]{32}$/.test(reply.token)){
     this.transferDraft={q,token:reply.token};
     this.transferPreview.bind(this.transferDraft,until,stop);
     if(!this.transferPreview.remaining())this.expireTransferDraft();
    }else if(token!==null){
     this.memberQuery={...q,status:'changed'};this.guild.apply(null);
    }
   }catch(e){
    if(this.dutyFlight!==ticket||this.memberQuery!==q)return;
    if(token!==null){this.memberQuery={...q,status:'changed'};this.guild.apply(null)}
    this.note('转让未确认，请核对双方会籍与邀请状态，勿重发。');
   }finally{
    if(this.dutyFlight===ticket){this.dutyFlight=null;this.paintGuild()}
   }
  }
  dutyControls(node,q,p){
   const v=this.guild?.view;
   if(q.duty_pending)this.add(node,'p','职务变更待核，请重登再查看会员名单，勿重发。');
   if(!v||v.mode!=='member'||q.revision!==v.revision||q.status!=='available'||this.memberFlight)return false;
   const officers=Array.isArray(q.officers)?q.officers.filter(n=>v.members.some(m=>!m.leader&&m.name===n)):[];
   if(officers.length)this.add(node,'p','高级会员　'+officers.join('、'));
   if(p.guild.rank!==12||q.duty_pending||!Array.isArray(q.duties)||
      !v.members.some(m=>m.leader&&m.name===q.owner)||this.binding.world.map!=='057')return false;
   const options=q.duties.filter(o=>o&&o.grade===(officers.includes(o.target)?11:10)&&
    v.members.some(m=>m.name===o.target&&m.online&&!m.leader));
   if(!options.length)return false;
   const draft=this.dutyDraft,selected=options.find(o=>draft?.revision===q.revision&&
    draft.target===o.target&&draft.grade===o.grade);
   const button=(text,act,local=false)=>{
    const b=this.add(node,'button',text);b.type='button';b.dataset.duty=text;
    if(!local)this.guildControl(b);
    b.onclick=()=>{if(node.contains(b)&&(local||!this.movementReason()))return act()};
   };
   if(selected){
    this.add(node,'p','「'+q.name+'」 '+selected.target+'　'+(selected.grade===10?
     '普通会员 → 高级会员':'高级会员 → 普通会员')+'。职务与权限会改变，双方需重新登录核对。');
    button('确认变更职务',()=>this.changeDuty(q,selected,draft.token));
    button('取消',()=>{this.dutyDraft=null;this.paintGuild()},true);
    return true;
   }
   this.add(node,'small','会长办理 · 请先结束交易和组队，与目标在本城会合。');
   for(const o of options)button((o.grade===10?'核对晋升 · ':'核对降职 · ')+o.target,()=>this.changeDuty(q,o,null));
   return false;
  }
  vaultDetails(node,vault){
   if(!vault.counts.some(n=>n>0))return;
   const read=this.vaultRead;
   if(!read||read.vault!==vault||!read.rows){
    this.add(node,'small','未取得完整明细，仅显示占用格数。');return;
   }
   const details=this.add(node,'details','');
   details.className='guild-stock';
   this.add(details,'summary','查看本次清单明细');
   const catalog=root.GAME_CATALOG;
   for(const pet of [true,false]){
    const rows=read.rows.filter(r=>r.pet===pet);
    if(!rows.length)continue;
    const table=this.add(details,'table','');
    const header=this.add(this.add(table,'thead',''),'tr','');
    for(const label of ['槽位',pet?'宠物种类':'物品',pet?'基础等级':'数量']){
     this.add(header,'th',label).scope='col';
    }
    const body=this.add(table,'tbody','');
    for(const r of rows){
     const tr=this.add(body,'tr','');
     const name=(pet?catalog?.monsters:catalog?.items)?.[r.id]?.name;
     this.add(tr,'td',String(r.slot));
     this.add(tr,'td',name||((pet?'宠物 ':'物品 ')+r.id));
     this.add(tr,'td',String(r.value));
    }
   }
  }
  clearVaultDraft(){
   this.vaultClock.clear();this.vaultDraft=null;
  }
  expireVaultDraft(){
   const draft=this.vaultDraft;
   this.clearVaultDraft();
   if(draft&&this.current()&&this.tab==='guild'&&draft.q===this.memberQuery){
    this.note('本地确认已过期，未提交存取，请重新核对。');this.paintGuild();
   }
  }
  vaultActor(q){
   const action=q.vault_item,rank=this.binding.world.player.guild.rank;
   if(['deposit','withdraw'].includes(action))return rank===12&&!q.vault_peer;
   const peer=q.vault_peer,rows=this.guild.view.members,leader=action==='give';
   return ['reserve','give','take'].includes(action)&&rank===(leader?12:10)&&
    typeof peer==='string'&&peer!==q.owner&&rows.length===3&&
    rows.every(m=>m.online===(m.name===q.owner))&&rows.some(m=>m.name===peer&&m.leader===!leader);
  }
  vaultItemControls(node,q){
   const action=q.vault_item,b=this.binding;
   if(this.tab!=='guild'||q.vault?.status!=='available'||!this.matchesRoster(this.guild.view)||!this.vaultActor(q))return false;
   const valid=()=>this.current()&&this.tab==='guild'&&this.memberQuery===q&&
    this.checkMemberAction(q)&&this.vaultActor(q)&&this.el('chat-panel').hasAttribute('data-front')&&
    !this.memberFlight&&!this.guildSend&&!this.vaultFlight;
   const button=(label,fn,local=false)=>{
    const n=this.add(node,'button',label);n.type='button';n.dataset.vaultItem=label;
    if(!local)this.guildControl(n);
    n.onclick=()=>{if(node.contains(n)&&(local||!this.movementReason())&&valid())return fn()};
   };
   const word=({deposit:'存入',withdraw:'取回',reserve:'接收准备',give:'交存',take:'领取'})[action];
   const draft=this.vaultDraft?.q===q?this.vaultDraft:null;
   if(!draft){
    button('核对'+word+' 1 瓶超级药水',()=>this.vaultItemAction(q,null));
    return false;
   }
   const {slot,count}=draft;
   this.vaultClock.draw(this.vaultClock.remaining(),this.add(node,'small',''));
   const delta=({deposit:-1,withdraw:1,reserve:0,give:-1,take:1})[action];
   this.add(node,'p','背包格 '+slot+' · 超级药水 '+count+' → '+(count+delta)+' 瓶，金币不变。');
   this.add(node,'p',({
    deposit:'仅限空仓。存入后归公会保管，需重登核对后另行取回。',
    withdraw:'只取回原仓位的 1 瓶。请在取回后重登核对背包与空仓。',
    reserve:'准备接收 '+q.vault_peer+' 的药水。只核空仓，不移动物品。确认后暂停其他操作，直至双方完成核对。',
    give:'交给 '+q.vault_peer+' 领取。药水将转入公会仓库，无法自行撤回。请重登核对。',
    take:'从公会仓库领取 '+q.vault_peer+' 交存的药水。请重登核对背包与空仓。'
   })[action]);
   button('确认'+word,()=>{
    if(draft!==this.vaultDraft)return;
    if(!this.vaultClock.remaining())return this.expireVaultDraft();
    const stack=b.world.inventory?.pocket?.[String(slot)];
    if(stack?.item!==4370||stack.slot!==slot||stack.count!==count){
     this.clearVaultDraft();this.note('背包已变化，请重新核对。');this.paintGuild();return;
    }
    return this.vaultItemAction(q,draft.token);
   });
   button('取消',()=>{this.clearVaultDraft();this.paintGuild()},true);
   return true;
  }
  async vaultItemAction(q,token){
   const {epoch,entry_generation,revision,vault_item:action}=q,flight=this.vaultFlight={};
   this.clearVaultDraft();this.note('');this.paintGuild();
   // Start before the preview request. Neither network delay, a suspended tab
   // nor moving the wall clock backwards may grant a fresh 30 seconds.
   const until=root.Date.now()+30000,stop=root.performance.now()+30000;
   const current=()=>this.vaultFlight===flight&&this.current()&&this.memberQuery?.revision===revision&&
    this.matchesRoster(this.guild?.view);
   let status='unknown';
   try{
    const out=await this.post('/api/guild/store',{epoch,entry_generation,revision,action,token});
    if(!current())return;
    if(token===null){
     const p=out?.guild_store_preview;
     if(flight.cancelled||this.memberQuery!==q||this.tab!=='guild'||!this.el('chat-panel').hasAttribute('data-front'))return;
     if(!this.vaultActor(q)||p?.action!==action||p.peer!==q.vault_peer||
        typeof p.token!=='string'||!/^[a-f0-9]{32}$/.test(p.token)||
        !integer(p.slot,0,79)||!integer(p.count,action==='withdraw'?1:2,action==='withdraw'?997:998))
      throw Error('存取预览不完整');
     this.vaultDraft={q,token:p.token,slot:p.slot,count:p.count};
     this.vaultClock.bind(this.vaultDraft,until,stop);
     if(!this.vaultClock.remaining())this.expireVaultDraft();
    }else if(out?.guild_store_result==='reserved'&&action==='reserve')status='reserved';
    else if(out?.guild_store_result==='relogin'&&action!=='reserve')status='relogin';
    else if(out?.guild_store_result==='mismatch')status='mismatch';
    else if(out?.guild_members?.vault?.status==='busy'&&this.matchesRoster(out.guild_view))status='busy';
   }catch(e){
    if(current()&&token===null)this.note('请先在兵斌附近停稳并核对背包与名单。');
   }finally{
    if(current()&&token!==null)this.vaultReceipt=status;
    if(this.vaultFlight===flight){this.vaultFlight=null;this.paintGuild()}
   }
  }
  vaultControls(node,q){
   const vault=q.vault,v=this.guild?.view;
   if(!vault||this.binding.world.map!=='057'||v?.mode!=='member'||v.revision!==q.revision||v.name!==q.name||q.status!=='available')return;
   this.add(node,'h3',q.vault_item?'公会仓库':'公会仓库 · 只读');
   if(q.vault_reconciled===true&&vault.status==='available'&&!q.vault_item&&
      this.binding.world.player.guild.rank===12&&v.members.length===3&&
      v.members.every(m=>m.leader===(m.name===q.owner)&&m.online===m.leader)){
    this.add(node,'p','双方核账已完成。已核对本次名单和背包，交接限制已解除。');
    return;
   }
   if(this.vaultReceipt){
    this.add(node,'p',this.vaultReceipt==='reserved'?'已核对空仓，未移动物品。请下线等待会长交存并重登核对。':
     this.vaultReceipt==='relogin'?'已收到背包和仓库更新，请重登后查看公会仓库核对存档。':
     this.vaultReceipt==='mismatch'?'仓库清单不符，未发出存取请求。':
     this.vaultReceipt==='busy'?'仓库正由其他会员使用，未办理存取。':'存取结果待核，请保留记录，勿重发。');
    return;
   }
   if(this.vaultItemControls(node,q))return;
   if(vault.status==='closed'){
    const counts=vault.counts;
    if(vaultCounts(counts)){
     this.add(node,'p','宠物占用 '+counts[0]+' 格　物品占用 '+counts[1]+' 格');
     const read=this.vaultRead;
     if(read?.vault===vault&&v.members.length===3&&v.members.every(m=>m.online===(m.name===q.owner))){
      const rank=this.binding.world.player.guild.rank;
      if(read.delivery==='stored'&&rank===12&&read.rows?.length===1&&!read.rows[0].pet&&
         read.rows[0].id===4370&&read.rows[0].value===1)
       this.add(node,'p','交存已核对，1 瓶超级药水仍在公会仓库。请下线等待会员领取。');
      if(read.empty&&counts.every(n=>n===0)){
       if(read.delivery==='received'&&rank===10)this.add(node,'p','已核对领取的 1 瓶药水。请下线等待会长复核空仓，再重登核对。');
       if(read.delivery==='reviewed'&&rank===12)
        this.add(node,'p','已复核空仓，其他操作仍暂停。请下线等待会员重登核账，再重登查看会员名单。');
       if(read.delivery==='delivered'&&rank===10)
        this.add(node,'p','双方核对完成。请下线，让会长重登查看会员名单，解除交接限制。');
      }
     }
     if(read?.vault===vault&&this.binding.world.player?.guild?.rank===12&&
        v.members.some(m=>m.name===q.owner&&m.leader)){
      if(read.check==='stored'&&read.rows?.length===1&&!read.rows[0].pet&&
         read.rows[0].id===4370&&read.rows[0].value===1)
       this.add(node,'p','重登核对一致，公会仓库已存入 1 瓶超级药水。');
      if(read.check==='returned'&&counts.every(n=>n===0)&&read.empty)
       this.add(node,'p','重登核对一致，1 瓶超级药水已取回原背包格。');
     }
     this.vaultDetails(node,vault);
    }else this.add(node,'p','清单未核实，不能认定仓库为空。');
    this.add(node,'small','已请求归还仓库使用权。此处保留本次查询记录。');
    return;
   }
   if(vault.status!=='available'){
    this.add(node,'p',({busy:'本次查看时仓库正由其他会员使用。未取得使用权。下次登录后可重新核对名单。',reading:'正在读取仓库…',prior:'本次登录已查看仓库。'})[vault.status]||
     '仓库使用状态未核实，勿重复查看。');
    return;
   }
   this.add(node,'small','请在马吉利塔的兵斌附近停稳。读取后立即请求归还，不存取资产。');
   const n=this.add(node,'button','查看公会仓库');n.type='button';n.dataset.vault='read';this.guildControl(n);
   n.onclick=async()=>{
    if(!node.contains(n)||this.movementReason()||this.memberQuery!==q||!this.current()||this.memberFlight||this.guildSend||this.vaultFlight)return;
    if(!this.checkMemberAction(q))return;
    const ticket=this.vaultFlight={};
    // A read response cannot restore an earlier roster, composer or permission.
    const current=()=>this.vaultFlight===ticket&&this.current()&&this.memberQuery?.revision===q.revision&&
     this.matchesRoster(this.guild?.view);
    const pending=()=>current()&&['available','reading'].includes(this.memberQuery.vault?.status);
    this.note('');this.paintGuild();
    try{
     const {epoch,entry_generation,revision}=q;
     const result=await this.post('/api/guild/store',{epoch,entry_generation,revision});
     if(!current())return;
     const m=result?.guild_members;
     if(!m||!['epoch','entry_generation','owner','name'].every(k=>m[k]===q[k]))throw Error('仓库身份待核');
     if(m.revision>q.revision&&integer(m.revision,1,Number.MAX_SAFE_INTEGER)&&
        ['changed','unknown','pending'].includes(m.status)){
      this.applyMembers({guild_members:m,guild_view:null});
      return;
     }
     if(m.revision!==q.revision||m.status!==q.status||
        !['closed','busy','unknown'].includes(m.vault?.status))throw Error('仓库结果待核');
     // A closed event can precede HTTP. Only the original caller gets
     // contents, and only when the existing counts agree with its reply.
     if(pending())this.memberQuery={...this.memberQuery,vault:m.vault};
     const final=this.memberQuery.vault;
     if(this.matchesRoster(result.guild_view)&&final?.status==='closed'&&m.vault.status==='closed'&&vaultCounts(final.counts)&&
        vaultCounts(m.vault.counts)&&final.counts.every((n,i)=>n===m.vault.counts[i])){
      this.vaultRead={vault:final,rows:vaultRows(result.guild_store_contents,final.counts),
       empty:!Object.hasOwn(result,'guild_store_contents'),check:result.guild_store_check,
       delivery:result.guild_delivery_check};
     }
    }catch(e){
     if(pending()){
      this.memberQuery={...this.memberQuery,vault:{status:'unknown'}};
      this.note('请先停在兵斌附近，刷新名单核对仓库状态。');
     }
    }finally{
     if(this.vaultFlight===ticket){this.vaultFlight=null;this.paintGuild()}
    }
   };
  }
  memberButton(node){
   const q=this.memberQuery,p=this.binding?.world.player;
   if(!this.memberBound(q))return;
   if(q.status==='changed'){
    this.add(node,'p',q.transfer?.status==='pending'?'转让待核。请等双方完成答复，再分别重新登录查看名单，勿重发。':
     '会籍或职务已进入核对，请重新登录后查看会员名单，勿重发。');return;
   }
   if(this.dutyFlight){this.add(node,'p','正在核对职务…');return}
   if(q.status==='unknown'){this.add(node,'p','名单未能核实，请重新登录核对。');return}
   if(this.transferControls(node,q,p)||this.dutyControls(node,q,p))return;
   if(this.vaultFlight){this.add(node,'p','正在核对公会仓库…');return}
   this.vaultControls(node,q);
   this.guildComposer(node,q);
   const waiting=this.memberFlight||q.status==='pending';
   const n=this.add(node,'button',waiting?'正在核对名单…':this.guild?.view?'刷新会员名单':'查看会员名单');
   n.type='button';n.disabled=!!waiting;n.dataset.members='read';this.guildControl(n);
   n.onclick=async()=>{
    if(!node.contains(n)||this.movementReason()||this.memberQuery?.revision!==q.revision||!this.current()||n.disabled||this.memberFlight||this.guildSend)return;
    if(!this.checkMemberAction(q,true))return;
    const current=this.memberQuery;
    this.memberFlight=q;this.note('');this.paintGuild();
    try{
     const {epoch,entry_generation,revision}=q;
     const result=await this.post('/api/guild/members',{epoch,entry_generation,revision});
     if(this.memberFlight===q&&this.current()&&this.memberQuery===current)this.applyMembers(result);
    }catch(e){
     if(this.memberFlight===q&&this.memberQuery===current){
      this.guild?.apply(null);this.memberQuery=null;this.note('查询未能确认，请重新登录核对。');
     }
    }finally{
     if(this.memberFlight===q){this.memberFlight=null;this.paintGuild()}
    }
   };
  }
  canDeclineGuild(a){
   const w=this.binding?.world,p=w?.player;
   return this.current()&&!!p&&p.name===a.owner&&p.name===a.target&&p.guild?.rank===4&&p.guild.name===a.name&&
    w.map===(a.map??'057')&&this.guildPeerCurrent(a);
  }
  async admissionAction(view,token){
   if(!this.current()||view!==this.admission||this.tab!=='guild'||this.admissionFlight||
      this.guildSend||this.dutyFlight||this.memberFlight)return;
   const world=this.binding.world,p=world.player;
   if(['list','approve','leave','remove'].includes(view.status)&&!this.checkMemberAction(this.memberQuery))return;
   if(view.owner!==p.name||world.map!==(view.map??'057')||
      view.status==='invite'&&!this.canGuildInvite(world.entities[view.key])||
      view.status==='decline'&&!this.canDeclineGuild(view)||
      view.status==='apply'&&(view.candidate!==p.name||p.guild?.id!==0||p.guild.rank!==0)){
    this.admissionDraft=null;this.paintGuild();this.alert();return;
   }
   if(view.status==='decline'&&this.guildClock.remaining()===0){
    this.admissionDraft=null;this.paintGuild();this.alert();return;
   }
   const ticket=this.admissionFlight={};
   const invite=['invite','decline'].includes(view.status);
   // A roster refresh may clear the visible projection before either the
   // HTTP response or the guild event arrives. Never reopen that preview.
   if(invite&&token!==null)this.inviteProgress={...view,status:'invite_sending'};
   const pending=invite?'invite_uncertain':view.target?'checking':'unconfirmed';
   const awaiting=()=>{
    this.admission={...view,status:pending};
    if(invite)this.inviteProgress=this.admission;
   };
   this.admissionDraft=null;this.note('');this.paintGuild();
   try{
    const departure=['leave','remove'].includes(view.status);
    const url=invite?'/api/guild/invite':departure?'/api/guild/departure':'/api/guild/admission';
    const reply=await this.post(url,{view,token});
    if(this.admissionFlight!==ticket||!this.current()||this.admission!==view)return;
    if(token!==null)awaiting();
    else if(view.status!=='list'&&this.tab==='guild'&&/^[0-9a-f]{32}$/.test(reply?.token)&&
            (!invite||!ticket.lostPeer&&this.guildPeerCurrent(view))&&
            (view.status!=='decline'||this.guildClock.remaining()!==0)){
     this.admissionDraft={view,token:reply.token};
    }
   }catch(e){
    if(this.admissionFlight!==ticket||this.admission!==view)return;
    if(token!==null)awaiting();
    this.note('请在马吉利塔会合并核对会籍。已确认的操作请勿重发。');
   }finally{
    if(this.admissionFlight===ticket){this.admissionFlight=null;this.paintGuild()}
   }
  }
  admissionControls(node,p){
   const a=this.admission;
   if(!a||p?.name!==a.owner)return false;
   const line=text=>this.add(node,'p',text);
   const button=(text,run,local=false)=>{
    const n=this.add(node,'button',text);n.type='button';n.dataset.admission=text;
    if(!local)this.guildControl(n);
    n.onclick=()=>{if(node.contains(n)&&(local||!this.movementReason())&&a===this.admission)run()};
   };
   const status={sent:'已提交邀请，尚未确认对方收到。',refused:'收到拒绝通知，未授予会员权限。',
    invite_sending:'正在发送，请等待结果。',invite_uncertain:'入会邀请或答复的发送结果不明，请双方核对，勿重发。',
    declined:'已提交拒绝答复，请核对会籍。',expired:'本地邀请已失效，未发送答复。',
    unavailable:'本次邀请未获确认，请核对双方状态。',checking:'会籍变更待核，请重新登录核对本人会籍和剩余名单，勿重发。',loading:'正在查申请名单…',empty:'本页暂无申请。如有新申请，请刷新会员名单再查看。',unknown:'名单未核实，请重新登录。',
    submitted:'申请已提交。入会须经会长审批，请在审批后重新登录核对会籍。',
    recheck:'已重新登录，请查看会员名单核对入会结果。',
    unconfirmed:'入会结果待核，请双方重新登录核对会籍和名单，勿重发。'}[a.status];
   if(status){line(status);return a.status==='loading'||a.status==='unknown'}
   if(this.admissionFlight){line('正在核对会籍…');return true}
   if(this.binding.world.map!==(a.map??'057'))return false;
   if(a.status==='invite'||a.status==='decline'){
    const e=this.binding.world.entities[a.key],leader=a.status==='invite';
    if(leader?!this.canGuildInvite(e):!this.canDeclineGuild(a))return false;

    if(!leader){
     const ms=this.guildClock.remaining();
     if(ms===0){this.admissionDraft=null;line('本地答复窗口已关闭，等待同步。');return true}
     if(ms!==null)this.guildClock.draw(ms,this.add(node,'small',''));
    }
    const action=leader?'发出入会邀请':'拒绝入会邀请';
    if(this.admissionDraft?.view!==a){
     if(leader)line('右击附近的 '+a.target+' 可邀请加入公会。');
     else{
      line(a.leader+' 邀请你加入「'+a.name+'」。你有离会记录，本次仅可拒绝。');
      button('核对拒绝入会邀请',()=>this.admissionAction(a,null));
     }
     return false;
    }
    const token=this.admissionDraft.token;
    line('「'+a.name+'」'+a.leader+' → '+a.target);
    line(leader?'将向该角色发送入会邀请，尚未授予会籍。':'将拒绝本次邀请，保留离会记录。');
    button('确认'+action,()=>this.admissionAction(a,token));
    button('取消',()=>{this.admissionDraft=null;this.paintGuild()},true);
    return true;
   }
   if(a.status==='leave'||a.status==='remove'){
    const v=this.guild?.view,leave=a.status==='leave';
    if(!v||v.revision!==a.revision||this.memberQuery?.status!=='available'||v.name!==a.name||
       !v.members.some(m=>m.leader&&m.online&&m.name===a.leader)||
       !v.members.some(m=>!m.leader&&m.online&&m.name===a.target)||
       p.name!==(leave?a.target:a.leader)||p.guild?.rank!==(leave?10:12))return false;
    const action=leave?'退出公会':'移除会员';
    line(a.name+' · '+(leave?'本人 ':'移除对象 ')+a.target);
    if(this.admissionDraft?.view!==a){
     button('核对'+action,()=>this.admissionAction(a,null));return false;
    }
    const token=this.admissionDraft.token;
    line((leave?'你':'该会员')+'将失去公会频道与会员权限，重新入会可能需要等待数日。');
    button('确认'+action,()=>this.admissionAction(a,token));
    button('取消',()=>{this.admissionDraft=null;this.paintGuild()},true);
    return true;
   }
   const apply=a.status==='apply';
   if(apply){
    if(a.candidate!==p.name||p.guild?.id!==0||p.guild.rank!==0)return false;
   }else if(!['list','approve'].includes(a.status)||a.leader!==p.name||p.guild?.rank!==12||
      this.guild?.view?.revision!==a.revision||this.memberQuery?.status!=='available'||
      this.guild.view.name!==a.name||!this.guild.view.members.some(m=>m.leader&&m.name===p.name))return false;
   if(a.status==='list'){
    button('查看入会申请',()=>this.admissionAction(a,null));return false;
   }
   const action=apply?'申请入会':'批准入会';
   line(a.name+' · 会长 '+a.leader+' · 申请人 '+a.candidate);
   if(apply)line('申请留言　Hello');
   if(this.admissionDraft?.view!==a){
    button('核对'+action,()=>this.admissionAction(a,null));return apply;
   }
   const token=this.admissionDraft.token;
   line(apply?'确认后将提交给会长审批，暂不获得会员权限。':'确认后申请人将成为普通会员。请双方重登核对。');
   button('确认'+action,()=>this.admissionAction(a,token));
   button('取消',()=>{this.admissionDraft=null;this.paintGuild()},true);
   return true;
  }
  guildControl(button){
   if(button.disabled)return;
   this.guildButtons.push(button);
   button.disabled=!!this.guildMovement;
  }
  syncGuildMovement(reason){
   this.guildMovement=reason;
   for(const button of this.guildButtons)button.disabled=!!reason;
   this.refreshGuildSend?.();
   this.guildHint();
  }
  guildHint(){
   if(this.tab!=='guild')return;
   if(this.guildWarning)this.guildWarning.textContent=this.guildMovement;
   else if(this.guildMovement){
    this.guildWarning=this.add(this.el('social-guild'),'p',this.guildMovement);
    this.guildWarning.dataset.movementWarning='';
   }
  }
  paintGuild(){
   this.guildButtons=[];
   this.refreshGuildSend=this.guildWarning=null;
   this.guildMovement=this.movementReason();
   this.guildClock.label=null;
   this.transferClock.label=this.transferPreview.label=null;
   if(this.transferDraft&&(this.transferDraft.q!==this.memberQuery||!this.current()||
      !this.matchesRoster(this.guild?.view)))this.clearTransferDraft();
   this.vaultClock.label=null;
   if(this.vaultDraft&&(this.vaultDraft.q!==this.memberQuery||!this.current()||
      !this.matchesRoster(this.guild?.view)||!this.vaultActor(this.memberQuery)))this.clearVaultDraft();
   const node=this.el('social-guild');
   if(!node)return;
   node.replaceChildren();
   if(this.tab!=='guild')return;
   this.guildHint();
   const player=this.current()?this.binding.world.player:null,g=player?.guild;
   if(this.rosterScope&&this.guild?.view?.mode==='member'&&!this.matchesRoster(this.guild.view)){
    this.guild.apply(null);this.refreshRevision=null;this.vaultRead=null;
   }
   if(this.admissionControls(node,player))return;
   if(player&&this.guild?.revision&&g?.rank!==4&&g?.rank!==1){
    if(this.memberQuery?.status!=='changed')this.guild.paint(node,this.add.bind(this));
    this.memberButton(node);return;
   }
   const known=integer(g?.id,0,65535)&&integer(g.rank,0,255)&&typeof g.name==='string'&&
    !/[\x00-\x1f\x7f]/.test(g.name);
   const available=known&&g.id===0&&g.rank===0&&g.name==='';
   this.add(node,'h3','我的公会 · 入图记录');
   if(available){
    if(this.charter&&this.charter.owner===player.name){this.paintCharter(node,this.charter);return}
    this.add(node,'p','入图时未加入公会。');
    const row=this.add(node,'div','');row.className='social-row';
    this.add(row,'strong','建会条件参考');
    const level=integer(player.level,1,65535)?player.level+' 级':'待同步';
    const gold=integer(player.gold,0,4294967295)?player.gold+' GP':'待同步';
    this.add(row,'p','会长至少 30 级，另需三位至少 20 级的发起人。');
    this.add(row,'small','当前等级  '+level+'　余额  '+gold);
    this.add(row,'small','参考费用 100 万 GP，实际资格和费用以办理时为准。');
    this.add(node,'p','公会事务可找马吉利塔或米格瑞塔的兵斌。');
   }else if(known&&g.id>0&&g.name.trim()&&g.rank===4){
    this.add(node,'p','已离会 · '+g.name);
    this.add(node,'small','原会名仍保留在离会记录中。当前无会员权限，重新入会可能需要等待数日。');
   }else if(known&&g.id>0&&g.name.trim()&&g.rank===1){
    this.add(node,'p','入会申请记录 · '+g.name);
    this.add(node,'small','尚未确认会员资格。');
   }else if(known&&g.id>0&&g.name.trim()&&integer(g.rank,10,12)){
    this.add(node,'p','入图时所属公会　'+g.name);
    if(this.charter&&this.charter.owner===player.name&&this.charter.name===g.name){
     this.add(node,'small',this.charter.status==='verified'?'已核对本人建会结果和余额。':'请核对建会记录及余额，勿重复办理。');
    }
    this.add(node,'p','职务与权限待公会名单确认。');
    this.memberButton(node);
   }else this.add(node,'p','未能确认公会身份，请重新入图核对。');
   if(!this.memberQuery)this.add(node,'small','当前没有公会仓库权限。');
  }
  ownerMatches(m){
   const {world,epoch,entry}=this.binding,p=world.player;
   return this.party.epoch===epoch&&this.party.entry_generation===entry&&integer(entry,1,Number.MAX_SAFE_INTEGER)&&
    integer(p?.entity_id,0,65535)&&p.entity_id===m.entity_id&&typeof p.name==='string'&&p.name.length>0&&
    p.name===m.name&&typeof world.map==='string'&&world.map===m.map;
  }
  paintMember({member:m,title,detail}){
   const p=this.ownerMatches(m)&&this.current()?this.binding.world.player:null;
   const level=integer(p?.level,1,65535)?p.level:m.level;
   const hp=integer(p?.max_hp,1,65535)&&integer(p.hp,0,p.max_hp)?p:m;
   const name=(m.leader?'队长 · ':'')+m.name+'  Lv.'+level;
   const health='地图 '+m.map+(hp===m&&m.hp_pending===true?'  生命待同步':
    hp.max_hp?'  生命 '+hp.hp+'/'+hp.max_hp:'');
   if(title.textContent!==name)title.textContent=name;
   if(detail.textContent!==health)detail.textContent=health;
  }

  paintParty(){
   this.partyClock.label=null;
   this.ownerRow=null;
   this.transferPeers=new Map();
   const node=this.el('social-party'),v=this.party;
   node.replaceChildren();
   this.partyMovement=this.movementReason();
   if(!v?.active){this.add(node,'p','当前没有可用的队伍信息。');return}
   if(v.members.length&&integer(v.capacity,2,Number.MAX_SAFE_INTEGER)){
    const title='队伍 '+v.members.length+' / '+v.capacity;
    this.add(node,'h3',title+(this.partyFull()?' · 已满员':''));
   }
   if(this.partyMovement)this.add(node,'p',this.partyMovement);
   if(v.invitation&&!this.partyPeerCurrent()){
    this.add(node,'p',partyProgress(v.operation,v.notice)||'邀请信息已变化，请等待新的组队邀请。');
    return;
   }
   const timeLeft=this.partyClock.remaining(),ended=v.invitation&&timeLeft===0;
   if(v.notice&&!ended)this.add(node,'p',v.notice);
   if(v.invitation){
    if(ended){
     this.add(node,'p','本地答复窗口已关闭，等待同步。');
     return;
    }
    const invitation_id=v.invitation.id;
    this.add(node,'h3',v.invitation.name+' 邀请你组队');
    if(timeLeft!==null)this.partyClock.draw(timeLeft,this.add(node,'small',''));
    for(const [action,label] of [['accept','接受组队'],['decline','拒绝邀请']])
     this.button(node,'party',action,label,()=>this.send('party',action,v,{invitation_id}));
   }
   const progress=partyProgress(v.operation,v.notice);
   if(progress)this.add(node,'p',progress);
   if(!v.members.length&&!v.invitation&&this.allowed('party','invite'))
    this.add(node,'p','尚未组队。右击附近玩家，选择「邀请组队」。');
   const world=this.binding.world;
   for(const m of v.members){
    const row=this.add(node,'div','');row.className='social-row';
    const fields={member:m,title:this.add(row,'strong',''),detail:this.add(row,'small','')};
    if(this.ownerMatches(m))this.ownerRow=fields;
    this.paintMember(fields);
    if(!v.capabilities.transfer||m.leader||m.map!==world.map)continue;
    const key='3:'+m.entity_id,entity=world.entities[key],target=entity?.name===m.name?entity:null;
    this.transferPeers.set(key,{name:m.name,target});
    if(target)
     this.button(row,'party','transfer','转让队长',()=>{
      if(world.entities[target.key]===target)this.send('party','transfer',v,{target:peer(target)});
     });
   }
   if(v.members.length)this.button(node,'party','leave','离开队伍',()=>this.send('party','leave',v));
  }
  paintTrade(){
   // Draft validation belongs to the controls being replaced. Transport
   // uncertainty and messages from other panels have their own lifetime.
   if(this.noticeScope==='quote')this.note('');
   const node=this.el('social-trade'),v=this.trade;
   node.replaceChildren();
   this.tradeMovement=this.movementReason();
   this.tradeWarning=this.add(node,'p',this.tradeMovement);
   this.tradeWarning.dataset.movementWarning='';
   if(!v){this.add(node,'p','进入游戏后可查看交易。');return}
   this.add(node,'h3',(v.peer?.name?v.peer.name+' · ':'')+(statuses[v.status]||'请同步核对'));
   const late=v.status==='unconfirmed'&&v.locked===true&&v.request_id&&!v.allowed.length&&
    this.tradePeerCurrent()&&typeof v.late_evidence==='string'&&Object.hasOwn(lateEvidence,v.late_evidence);
   if(late)this.add(node,'p',lateEvidence[v.late_evidence]+'交易仍锁定，请双方分别重登核对，勿重发。');
   else if(v.reason)this.add(node,'p',v.reason);
   if(v.status==='unconfirmed'&&v.locked===true&&!v.peer&&v.request_id&&typeof v.matches_preimage==='boolean'){
    const d=v.asset_changes;
    const valid=d&&Number.isInteger(d.gold_delta)&&Math.abs(d.gold_delta)<=4200000000&&
     Number.isInteger(d.pocket_changes)&&d.pocket_changes>=0&&d.pocket_changes<=80&&
     Number.isInteger(d.equipment_changes)&&d.equipment_changes>=0&&d.equipment_changes<=15&&
     v.matches_preimage===!(d.gold_delta||d.pocket_changes||d.equipment_changes);
    if(valid){
     const gold=(d.gold_delta>0?'+':'')+d.gold_delta;
     this.add(node,'p','与确认交易前相比，金币 '+gold+'，背包变化 '+d.pocket_changes+' 格，装备变化 '+d.equipment_changes+' 格。');
    }else if(d===undefined)this.add(node,'p',v.matches_preimage?'本端资产与确认前一致。':'本端资产已变化。');
    this.add(node,'p','仅供本人核对。交易结果仍未确认，请双方分别重登核对，勿重发。');
   }
   if(!v.peer)return;
   // Keep the last offers for reconciliation. Losing sight of a peer
   // does not cancel a request or release an asset lock.
   const changed=v.locked&&!this.tradePeerCurrent();
   if(changed){
    this.review=null;
    this.add(node,'p','交易对象已变化或离场。请核对交易状态和双方存档，勿重发。');
   }
   const action=(id,label,fn,fields)=>{if(!changed&&v.allowed.includes(id))this.button(node,'trade',id,label,fn||(()=>this.send('trade',id,v)),fields)};
   action('accept','接受交易');action('reject','拒绝交易');
   if(v.status==='incoming'||!v.locked&&v.status!=='confirmed')return;
   const offers=this.add(node,'div','');offers.className='social-offers';
   for(const [title,offer] of [['我付出',v.mine],['我收到',v.theirs]]){
    const col=this.add(offers,'div','');this.add(col,'strong',title);this.add(col,'p',offer.gold+' 金币');
    for(const row of offer.items)this.add(col,'p',this.itemName(row)+' × '+row.count);
   }
   const world=this.binding.world;
   if(changed)return;
   const numeric=(parent,label,id,min,max)=>{
    const field=this.add(this.add(parent,'label',label),'input','');
    Object.assign(field,{type:'number',min:String(min),max:String(max),value:String(min),id});
    return field;
   };
   if(v.allowed.includes('item')){
    const pocket=world.inventory.pocket;
    const plain=Object.entries(pocket).filter(([slot,r])=>integer(r?.slot,0,79)&&String(r.slot)===slot&&
     integer(r.item,1,65535)&&integer(v.item_limits?.[r.item],1,999)&&integer(r.count,1,v.item_limits[r.item])&&
     ['option','option_level','duration','synergy','synergy_level'].every(k=>r[k]===0));
    const rows=plain.filter(([,r])=>!v.theirs.items.some(item=>item.item===r.item));
    if(rows.length<plain.length)this.add(node,'p','对方已放入的同种物品不能互换，已从列表隐藏。');
    if(rows.length){
     // Preserve the displayed slot and values, including in-place inventory updates.
     const displayed=new Map(rows.map(([slot,item])=>[slot,JSON.stringify(item)]));
     const select=this.add(this.add(node,'label','普通物品 '),'select','');select.id='trade-item';
     for(const [slot,r] of rows)this.add(select,'option',this.itemName(r)+' × '+r.count+' · 背包槽 '+slot).value=slot;
     const count=numeric(node,'数量 ','trade-count',1,rows[0][1].count);
     select.onchange=()=>{count.value='1';count.max=String(rows.find(([s])=>s===select.value)?.[1].count??0)};
     action('item','放入物品',()=>{
      const expected_item=rows.find(([s])=>s===select.value)?.[1];
      if(!expected_item||expected_item!==world.inventory?.pocket?.[select.value]||
         JSON.stringify(expected_item)!==displayed.get(select.value))
       return this.note('背包货位已变化，未发送。请核对交易和背包。','quote');
      if(!integer(count.valueAsNumber,1,expected_item.count))return this.note('请核对数量。','quote');
      this.send('trade','item',v,{slot:+select.value,expected_item,count:count.valueAsNumber});
     },[select,count]);
    }else if(!plain.length)this.add(node,'p','背包中没有可放入的普通物品。');
   }
   if(v.allowed.includes('gold')){
    const expected_gold=world.player.gold,min=v.mine.gold+1,max=Math.min(v.max_gold,expected_gold);
    if(max>=min){
     const gold=numeric(node,'金币总报价（最高 '+max+'） ','trade-gold',min,max);
     action('gold','更新金币',()=>{
      if(world.player.gold!==expected_gold)return this.note('金币余额已变化，未发送。请核对交易和余额。','quote');
      if(!integer(gold.valueAsNumber,min,max))return this.note('请填写 '+min+' 至 '+max+' 的整数。','quote');
      this.send('trade','gold',v,{gold:gold.valueAsNumber,expected_gold});
     },[gold]);
    }
   }
   if(v.status==='open')this.add(node,'small','每方一格普通物品。金币只能增加，降低报价或替换物品请取消重开。');
   const quoted=[v.mine,v.theirs].some(o=>o.gold>0||o.items.length>0);
   if(v.status==='open'&&!quoted)this.add(node,'p','双方尚未报价，暂不能锁定。');
   else action('ready','锁定报价');
   if(this.review===v){
    this.add(node,'p','确认后将提交以上物品与金币，请核对对方和双方报价。');
    this.button(node,'trade','commit','确认成交',()=>{
     if(this.review===v)this.send('trade','confirm',v);
    });
   }else action('confirm','核对成交',()=>{if(this.trade===v){this.review=v;this.paintTrade()}});
   action('cancel','取消交易');
  }
 }
 root.SocialUI=SocialUI;
})(window);
