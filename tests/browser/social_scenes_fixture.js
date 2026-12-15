/* Synthetic overlays for the existing offline world. All inputs below are
   public view models. Only two chat intents are accepted by the local mock. */
async (withAvatar=false) => {
 const v=worldPreview,l=v.live,w=v.liveWorld,epoch=l.epoch;
 const entry_generation=l.entryGeneration=17;
 if(!Number.isSafeInteger(l.lastId))l.lastId=0;
 w.player.gold=400;
 w.player.guild={id:0,name:'',rank:0};
 const scope={epoch,entry_generation};
 const {cell}=l.motion.get(0);
 const id=w.player.entity_id===17?18:17;
 const peer={kind:3,key:'3:'+id,id,name:'East',cell:cell.map(n=>n+1),budget:5,status:0,
  type:0,resource:0,appearance:0,color:0,equipment_observed:{},direction:0,
  level:31,entry_generation:900020,received_ms:performance.now()};
 if(withAvatar){
  const type=withAvatar.type??0;
  Object.assign(peer,{type,resource:type,color:[8569,10719,5624,605][type],cell:[cell[0]+4,cell[1]+1]});
 }
 const target={key:peer.key,name:peer.name,entry_generation:peer.entry_generation};
 // The gateway issues one increasing sequence across all appearances in this map.
 let appearance=peer.entry_generation;
 const gear={item:5917,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 const posts=[],original=w.player.name,originalMap=w.map;
 let charterChecks=0,stock=false,storeChecks=0;
 const clerk=[];
 const emit=(type,fields)=>l.event({id:l.lastId+1,epoch,type,...structuredClone(fields)});
 const member=(name,entity_id,leader,point)=>({name,entity_id,leader,map:w.map,
  level:31,hp:108,max_hp:150,cell:[...point]});
 let serial=10,chat,party,player_trade,leaveReply;
 function roster(mode){
  const invite=mode==='invitation',joined=mode==='joined'||mode==='full';
  const notice=invite?'收到组队邀请。本地答复时限 30 秒，到期不会自动答复。':
   mode==='expired'?'本地组队邀请已过期，未自动答复。原服截止时间未知。':null;
  return {...scope,revision:++serial,active:true,notice,operation:null,capacity:4,
   invitation:invite?{id:serial,name:peer.name,entity_id:id,peer_entry_generation:peer.entry_generation,
    local_answer_until_ms:Math.floor(l.bridgeNow()+30000)}:null,
   members:joined?[member(w.player.name,w.player.entity_id,true,cell),member(peer.name,id,false,peer.cell)]:[],
   leader:joined?w.player.name:null,
   capabilities:{invite:!invite,accept:invite,decline:invite,transfer:joined,leave:joined,kick:false}};
 }
 function exchange(status,amount=0){
  const actions={idle:['invite'],incoming:['accept','reject'],rejected:['invite'],
   open:amount?['cancel','item','gold','ready']:['cancel','item','gold'],
   both_ready:['confirm','cancel'],conflict:['cancel'],cancelled:['invite']};
  if(!Object.hasOwn(actions,status))throw Error('Missing synthetic trade state');
  return {...scope,revision:++serial,status,peer:status==='idle'?null:target,
   locked:!['idle','cancelled','rejected'].includes(status),allowed:actions[status],request_id:null,
   reason:status==='rejected'?'对方忙或拒绝交易':status==='conflict'?'准备后报价改变，请取消并重新交易':'',max_gold:1000,item_limits:{5917:1},
   mine:{items:[],gold:0},theirs:{items:amount?[gear]:[],gold:amount}};
 }
 function emptyChat(){
  return {...scope,active:true,messages:[],request_count:0,request_limit:256,message_limit:128,
   channels:{local:true,party_revision:null},contacts:{known:true,revision:++serial,
    notice:'',pending:[],friends:[],invitations:[],blocked:[],
    peers:[{name:peer.name,key:peer.key,generation:peer.entry_generation}]}};
 }
 const publishChat=()=>emit('chat_state',{chat});
 l.post=async(path,body)=>{
  if(path==='/api/guild/charter'&&body.token===null&&['agree','decline'].includes(body.action)&&
     body.view.owner==='West'&&body.view.epoch===epoch&&body.view.entry_generation===entry_generation){
   charterChecks++;return {token:'a'.repeat(32)};
  }
  if(path==='/api/guild/store'&&body.epoch===epoch&&body.entry_generation===entry_generation&&body.revision===serial){
   if(body.action){
    if(stock!==body.action||!['deposit','withdraw','reserve','give','take'].includes(stock))throw Error('Invalid clerk direction');
    const token='a'.repeat(32),slot=21,count=w.inventory.pocket[slot].count;
    if(body.token===null){
     clerk.push('preview');
     const peer=['reserve','give','take'].includes(stock)?{peer:'East'}:{};
     return {guild_store_preview:{action:stock,slot,count,token,...peer}};
    }
    if(body.token!==token)throw Error('Missing preview');
    clerk.push(stock);
    return {guild_store_result:stock==='reserve'?'reserved':'relogin'};
   }
   storeChecks++;
   await window.socialFixture.store('reading','channel');
   if(stock){
    await window.socialFixture.store('closed','channel');
    const result=await window.socialFixture.store('closed','response');
    if(typeof stock==='string'){
     if(stock.startsWith('pair-')){
      result.guild_delivery_check=stock.split('-')[1];
      if(stock==='pair-stored')result.guild_store_contents={pets:[],items:[{slot:17,item:4370,count:1}]};
      return result;
     }
     result.guild_store_check=stock;
     if(stock==='stored')result.guild_store_contents={pets:[],items:[{slot:0,item:4370,count:1}]};
     return result;
    }
    const rows=Array.from({length:20},(_,i)=>19-i);
    result.guild_store_contents={pets:rows.map(slot=>({slot,resource:278,level:slot+35})),
     items:rows.map(slot=>({slot,item:5917,count:slot+300}))};
    stock=false;return result;
   }
   return window.socialFixture.store('closed','response');
  }
  if(path==='/api/guild/invite'&&body.token===null&&body.view.revision===serial)return {token:'e'.repeat(32)};
  if(path==='/api/guild/departure'&&body.token===null&&body.view.revision===serial)return {token:'d'.repeat(32)};
  if(path==='/api/guild/admission'&&body.token===null&&body.view.revision===serial)return {token:'a'.repeat(32)};
  if(path==='/api/guild/transfer'&&body.token===null&&body.epoch===epoch&&
     body.entry_generation===entry_generation&&body.revision===serial&&['propose','accept'].includes(body.transfer.status))
   return {token:'c'.repeat(32)};
  if(path==='/api/guild/duty'&&body.token===null&&body.target==='East'&&body.grade===10&&
     body.epoch===epoch&&body.entry_generation===entry_generation&&body.revision===serial)
   return {token:'b'.repeat(32)};
  posts.push({path,body:structuredClone(body)});
  if(body.epoch!==epoch||body.entry_generation!==entry_generation||!body.request_id)
   throw Error('Missing current entry');
  if(path==='/api/party'&&body.action==='leave'&&body.revision===party.revision&&leaveReply){
   const mode=leaveReply;leaveReply=null;
   party.members[1].hp=42;
   await emit('party_state',{party});
   if(mode==='missing')return {};
   party=roster('idle');
   party.notice='已离开队伍。';
   party.operation={action:'leave',status:'observed',request_id:body.request_id};
   return structuredClone({party});
  }
  if(path==='/api/chat/channel'&&body.channel==='local'){
   const row={id:1,epoch,text:body.text,request_id:body.request_id,channel:'local',
    direction:'outgoing',status:'sent_unconfirmed'};
   chat.messages=[row];chat.request_count=1;
   await publishChat();
   return structuredClone({message:row,chat});
  }
  if(path==='/api/chat/contact'&&body.action==='invite'&&body.name===peer.name&&body.key===peer.key&&
     body.generation===peer.entry_generation&&body.revision===chat.contacts.revision){
   const prior=structuredClone(chat);
   chat.messages.push({id:2,epoch,channel:'whisper',direction:'incoming',sender:peer.name,
    text:'刚到桥口',status:'received'});
   await publishChat();
   Object.assign(chat.contacts,{pending:[peer.name],revision:++serial,notice:'已提交好友操作，等待原服名单或通知。'});
   return {chat:{...prior,contacts:structuredClone(chat.contacts)}};
  }
  if(path==='/api/chat/contact'&&body.action==='decline'&&body.name==='North'&&
     body.revision===chat.contacts.revision&&chat.contacts.invitations.includes('North')){
   await publishChat();
   return {};
  }
  __offlineForbidden.push('unexpected social intent');
  throw Error('Unexpected synthetic social intent');
 };
 await emit('entity',{entity:peer});
 if(!w.entities[peer.key])throw Error('Synthetic hero did not enter the scene');
 const fixture=window.socialFixture={
  posts,
  reset(newSession=true){
   // An independent session for each viewport, including the guild revision.
   if(newSession)chatUI.clear();
   socialUI.clear();
   chat=emptyChat();party=roster('idle');player_trade=exchange('idle');
   const state={...scope,phase:'online',ready:true,world:w,...structuredClone({chat,party,player_trade})};
   chatUI.sync(state,l.generation);socialUI.sync(state,l.generation);v.render();
  },
  heroPoint(){
   v.render();const p=gameplay.pos(peer.key);
   return {x:p.x-v.camera.x,y:p.y-v.camera.y-28};
  },
  async charter(status){
   w.player.name=status?'West':original;
   w.map=status?'057':originalMap;
   const charter=status?{...scope,owner:'West',revision:++serial,status,fee:1000000,gold:400,
    founders:['East','West','North','South'],name:'Pines',consent:true}:null;
   await emit('guild_charter',{entry_generation,charter});
  },
  checks:()=>charterChecks,
  storeChecks:()=>storeChecks,
  clerk,
  async clerkItem(action){
   this.reset();
   w.inventory.pocket[21]={...gear,slot:21,item:4370,count:action==='deposit'?10:9};
   await this.store('available',null,action);
  },
  changeBadge(rank){w.player.guild={...w.player.guild,rank}},
  async store(status,delivery,full=false){
   if(!delivery)stock=full;
   const handoff=['reserve','give','take'].includes(stock),pair=handoff||String(stock).startsWith('pair-');
   const leader=pair?['give','pair-stored','pair-reviewed','pair-reconciled','pair-delivered-donor'].includes(stock):typeof stock==='string';
   w.map='057';if(!delivery)w.player.guild={id:7,name:'北风',rank:leader?12:10};
   const base={...scope,revision:delivery?serial:++serial,name:'北风',owner:w.player.name};
   const messages=!pair&&delivery==='channel'?[{sender:'East',text:'我在兵斌附近'}]:[];
   const guild_view={...base,mode:'member',channel:!pair,sequence:messages.length,messages,
    members:[{name:w.player.name,leader,online:true},
     {name:'East',leader:!leader,online:!pair},{name:'South',leader:false,online:false}]};
   const counts=pair?[0,Number(stock==='pair-stored')]:leader?[0,Number(stock==='stored')]:stock?[20,20]:[0,0];
   const vault=status==='closed'?{status,counts}:{status};
   const state={entry_generation,guild_view,guild_members:{...base,status:'available',duties:[],vault}};
   if(['deposit','withdraw'].includes(stock))state.guild_members.vault_item=stock;
   if(handoff)Object.assign(state.guild_members,{vault_item:stock,vault_peer:'East'});
   if(stock==='pair-reconciled')state.guild_members.vault_reconciled=true;
   if(delivery==='response')return state;
   await emit('guild_state',state);
  },
  async invitation(status,remaining=30000,replay=false){
   const leader=status==='invite';
   w.map=originalMap;
   w.player.guild={id:7,name:'北风',rank:leader?12:4};
   const base={...scope,revision:replay?serial:++serial,name:'北风',owner:w.player.name};
   const guild_invite={...base,map:w.map,status,leader:leader?w.player.name:'East',target:leader?'East':w.player.name,
    key:peer.key,generation:peer.entry_generation};
   if(status==='decline')guild_invite.local_answer_until_ms=Math.floor(l.bridgeNow()+remaining);
   const guild_view=leader?{...base,mode:'member',channel:true,sequence:0,messages:[],
    members:[{name:w.player.name,leader:true,online:true},
     {name:'North',leader:false,online:false},{name:'South',leader:false,online:false}]}:null;
   await emit('guild_state',{entry_generation,guild_invite,guild_view,
    guild_members:leader?{...base,status:'available',duties:[]}:null});
  },
  async departed(){
   w.player.guild={id:7,name:'北风',rank:4};
   await emit('guild_state',{entry_generation,guild_view:null,guild_members:null});
  },
  async departure(status){
   w.map='057';
   const leader=status==='remove';
   w.player.guild={id:7,name:'北风',rank:leader?12:10};
   const base={...scope,revision:++serial,name:'北风',owner:w.player.name};
   const guild_departure={...base,status,leader:leader?w.player.name:'East',target:leader?'East':w.player.name};
   const guild_view={...base,mode:'member',channel:true,sequence:0,messages:[],
    members:[{name:w.player.name,leader,online:true},{name:'East',leader:!leader,online:true},
     {name:'North',leader:false,online:false},{name:'South',leader:false,online:false}]};
   await emit('guild_state',{entry_generation,guild_departure,guild_view,
    guild_members:{...base,status:'available',duties:[]}});
  },
  async admission(status){
   w.map='057';
   const leader=status==='approve';
   w.player.guild=leader?{id:7,name:'北风',rank:12}:{id:0,name:'',rank:0};
   const base={...scope,revision:++serial,name:'北风',owner:w.player.name};
   const guild_admission={...base,status,leader:leader?w.player.name:'East',candidate:leader?'Lake':w.player.name};
   const guild_view=leader?{...base,mode:'member',channel:true,sequence:0,messages:[],
    members:[{name:w.player.name,leader:true,online:true},{name:'East',leader:false,online:true},
     {name:'North',leader:false,online:false},{name:'South',leader:false,online:false}]}:null;
   await emit('guild_state',{entry_generation,guild_admission,guild_view,
    guild_members:leader?{...base,status:'available',duties:[]}:null});
  },
  async transfer(status){
   w.map='057';
   const leader=status==='propose';
   w.player.guild={id:7,name:'北风',rank:leader?12:11};
   const base={...scope,revision:++serial,name:'北风',owner:w.player.name};
   const guild_view={...base,mode:'member',channel:true,sequence:0,messages:[],
    members:[{name:w.player.name,leader,online:true},{name:'East',leader:!leader,online:true},
     {name:'North',leader:false,online:false},{name:'South',leader:false,online:false}]};
   const transfer={status,leader:leader?w.player.name:'East',successor:leader?'East':w.player.name};
   if(status==='accept')transfer.local_answer_until_ms=Math.floor(l.bridgeNow()+30000);
   const guild_members={...base,status:'available',transfer,duties:[]};
   await emit('guild_state',{entry_generation,guild_view,guild_members});
  },
  async duty(changed){
   w.map=changed?originalMap:'057';
   w.player.guild={id:7,name:'北风',rank:12};
   const base={...scope,revision:++serial,name:'北风',owner:w.player.name};
   const guild_view=changed?null:{...base,mode:'member',channel:true,sequence:0,messages:[],
    members:[{name:w.player.name,leader:true,online:true},{name:'East',leader:false,online:true},
     {name:'North',leader:false,online:false},{name:'South',leader:false,online:false}]};
   const guild_members={...base,status:changed?'changed':'available',duties:[{target:'East',grade:10}]};
   await emit('guild_state',{entry_generation,guild_view,guild_members});
  },
  async channel(sequence,refresh=false){
   w.player.guild={id:7,name:'北风',rank:10};
   if(sequence===1&&!refresh)serial++;
   const base={...scope,revision:serial,name:'北风',owner:w.player.name};
   const guild_view={...base,mode:'member',channel:true,sequence,
    members:[{name:peer.name,leader:true,online:true},{name:w.player.name,leader:false,online:true},
     {name:'South',leader:false,online:false}],
    messages:[{sender:peer.name,text:'会内消息'+sequence}]};
   await emit('guild_state',{entry_generation,guild_view,guild_members:{...base,status:'available',
    ...(refresh?{refresh_needed:true}:{})}});
  },
  async channelMismatch(){
   const base={...scope,revision:++serial,name:'北风',owner:w.player.name};
   await emit('guild_state',{entry_generation,guild_members:{...base,status:'available'},
    guild_view:{...base,name:'异会',mode:'member',channel:true,sequence:1,
     members:[{name:peer.name,leader:true,online:true},{name:w.player.name,leader:false,online:true}],
     messages:[{sender:peer.name,text:'不应显示'}]}});
  },
  async guild(mode){
   w.player.guild={id:0,name:'',rank:0};
   const guild_view={...scope,owner:w.player.name,revision:++serial,mode};
   if(mode==='member')Object.assign(guild_view,{name:'北风',channel:true,sequence:1,
    members:[{name:peer.name,leader:true,online:true},{name:w.player.name,leader:false,online:true}],
    messages:[{sender:peer.name,text:'只给会员'}]});
   await emit('guild_state',{entry_generation,guild_view});
  },
  nextLeave(mode){leaveReply=mode},
  async party(mode){
   if(mode==='repeat'){
    await emit('party_state',{party});return;
   }
   if(party?.invitation?.name==='North'&&mode==='idle'){
    await emit('entity_removed',{key:'3:35',entry_generation:party.invitation.peer_entry_generation});
    if(w.entities['3:35'])throw Error('Second inviter was not retired');
   }
   if(mode==='nearExpiry'){
    party.invitation.local_answer_until_ms=Math.floor(l.bridgeNow()+1200);
    await emit('party_state',{party:structuredClone(party)});return;
   }
   const leaderInvite=mode==='leaderSent'||mode==='leaderUnknown';
   party=roster(leaderInvite?'joined':mode==='nextInvitation'?'invitation':mode);
   if(leaderInvite){
    party.operation={action:'invite',request_id:'leader-invite',status:mode==='leaderSent'?'sent_unconfirmed':'unconfirmed'};
    party.capabilities={invite:false,accept:false,decline:false,transfer:false,leave:false,kick:false};
   }
   if(mode==='nextInvitation'){
    const north={...peer,id:35,key:'3:35',entry_generation:++appearance,name:'North'};
    await emit('entity',{entity:north});
    party.invitation.name='North';
    party.invitation.entity_id=35;
    party.invitation.peer_entry_generation=north.entry_generation;
   }
   if(mode==='full'){
    party.members.push(member('North',35,false,cell),member('South',36,false,cell));
    party.capabilities.invite=false;
   }
   if(mode==='unknownInvite'){
    party.operation={action:'invite',request_id:'test-invite',status:'unconfirmed'};
    party.notice='组队结果待核，原服提示无法对应本次操作。请勿重发。';
    party.capabilities.invite=false;
   }
   const departed={
    answerWriting:['accept','sending',null],
    answerFull:['accept','sent_unconfirmed','原服提示队伍人数已满。入队结果待核，请等候名单或重新登录核对，勿重发。'],
    answerLost:['accept','unconfirmed','组队答复结果不明，不会自动重发。'],
    declineWritten:['decline','sent_unconfirmed','已提交拒绝组队，尚未确认对方是否收到。']
   }[mode];
   if(departed){
    const [action,status,notice]=departed;
    party.operation={action,request_id:'test-departure',status};
    party.notice=notice;
    party.capabilities.invite=action==='decline';
   }
   if(mode==='added'||mode==='addedAfterNotice'){
    if(mode==='addedAfterNotice')party.operation={action:'accept',request_id:'test-accept',status:'invalidated'};
    party.members=[member(peer.name,id,true,peer.cell),member('North',35,false,cell),
      member(w.player.name,w.player.entity_id,false,cell)];
    party.notice='已加入现有队伍，暂时只能收取队聊和查看名单。请正常退出并重新登录，核对名单后再操作。';
    party.leader=peer.name;
    party.capabilities={invite:false,accept:false,decline:false,transfer:false,leave:false,kick:false};
   }
   await emit('party_state',{party});
   chat.channels.party_revision=party.capabilities.leave?party.revision:null;
   await publishChat();
  },
  async guildAppearance(){
   target.entry_generation=peer.entry_generation=++appearance;
   await emit('entity',{entity:peer});
   if(w.entities[peer.key]?.entry_generation!==peer.entry_generation)
    throw Error('Replacement not projected '+JSON.stringify({expected:peer.entry_generation,
     actual:w.entities[peer.key]?.entry_generation,ready:l.ready,last:l.lastId,same:w===v.liveWorld}));
   chat.contacts.peers[0].generation=peer.entry_generation;
   chat.contacts.revision=++serial;
   await publishChat();
  },
  tradeAppearance(changed){
   // Replace only the synthetic world projection before the next trade event.
   w.entities[peer.key]={...w.entities[peer.key],id:changed==='mismatch'?id+1:id,
    entry_generation:target.entry_generation+Number(changed===true)};
  },
  async lateTrade(late_evidence){
   player_trade={...exchange('both_ready',5),status:'unconfirmed',allowed:[],
    request_id:'sealed',late_evidence,reason:'尚未收到完整交易回执，请核对双方独立存档，不能重发'};
   await emit('player_trade',{player_trade});
  },
  async privateTradeLock(){
   player_trade={...exchange('idle'),status:'unconfirmed',locked:true,allowed:[],
    reason:'交易状态待核，请勿重发'};
   await emit('player_trade',{player_trade});
  },
  async pendingComparison(amount){
   player_trade={...exchange('idle'),status:'unconfirmed',locked:true,allowed:[],
    request_id:'sealed',matches_preimage:amount===0,
    asset_changes:{gold_delta:amount,pocket_changes:amount?1:0,equipment_changes:0}};
   await emit('player_trade',{player_trade});
  },
  async trade(status,amount){
   player_trade=exchange(status,amount);
   await emit('player_trade',{player_trade});
  },
  async friend(){
   Object.assign(chat.contacts,{pending:[],friends:[{name:peer.name,status:1,map:Number(w.map)}],
     revision:++serial,notice:'East 已加入好友名单。'});
   await publishChat();
  },
  async friendStatus(){
   chat.contacts.friends[0].status++;
   chat.contacts.revision=++serial;
   await publishChat();
  },
  async friendInvitation(active){
   Object.assign(chat.contacts,{invitations:active?['North']:[],revision:++serial,
     notice:active?'North 请求添加好友。':''});
   await publishChat();
  }
 };
 fixture.reset();
}
