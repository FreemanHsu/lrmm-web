/* A personal page is fetched separately. Never include chat in world events,
   movement caches, Web Storage, credentials, or command diagnostics. */
(function(root){
'use strict';
const pollMs=1500;
class RemakeCommunity {
 constructor(node,connection,create=root.RemakeSocial,partyNode,tradeNode,guildNode,onParty){
  this.onParty=onParty;
  if(guildNode)this.guild=root.RemakeGuild(guildNode,body=>this.command(body,'guild'));
  if(tradeNode)this.trade=root.RemakeTrade(tradeNode,body=>this.command(body,'trade'));
  this.connection=connection;
  if(partyNode)this.party=root.RemakeParty(partyNode,body=>this.command(body,'party'));
  this.panel=create(node,body=>this.command(body),before=>this.page(this.session,before));
  this.session=null;
 }
 sync(state){
  const c=this.connection;
  const live=c.connected&&state?.ready&&state.features.includes('social');
  const key=live?[c.generation,state.epoch,state.world.player.id,state.entry_generation].join('/'):null;
  if((this.session?.key??null)===key)return;
  clearTimeout(this.timer);
  this.session=null;this.onParty?.(null);
  this.panel.show(null);this.party?.show(null);this.trade?.show(null);this.guild?.show(null);
  if(!live)return;
  const {epoch,entry_generation}=state;
  this.session={key,fields:{epoch,entry_generation},name:state.world.player.name,revision:0};
  this.refresh(this.session);
 }
 async page(session,before=''){
  if(!session||session!==this.session)throw Error('请等待重新连接。');
  const version=session.revision;
  const page=await this.connection.request('social/view',{...session.fields,before});
  if(session!==this.session||session.revision!==version||page.self!==session.name)throw Error('社交状态已变化。');
  return page;
 }
 async refresh(session){
  if(!session||session!==this.session)return;
  clearTimeout(this.timer);
  const version=session.revision,read=session.read=Symbol();
  const current=()=>session===this.session&&version===session.revision&&read===session.read;
  // Expire the projection if a poll hangs. No extra timer or subscription.
  const until=performance.now()+2*pollMs;
  try{
   const page=await this.page(session);
   if(!current())return;
   session.scope=page.team_scope;session.guildScope=page.guild_scope;
   this.panel.show(page);
   this.guild?.show({...page,world:this.connection.state.world});
   this.trade?.show({...page,world:this.connection.state.world});
   this.party?.show({...page,maps:this.connection.state.world.maps});
   this.onParty?.(page.team===true&&page.team_scope?page.party:null,until);
  }catch(error){
   if(!current())return;
   this.onParty?.(null);
   if(error.status===401)return this.connection.offline('会话已失效，请重新登录。');
   this.panel.show(null);this.party?.show(null);this.trade?.show(null);this.guild?.show(null);
  }finally{
   if(current()){
    this.timer=setTimeout(()=>this.refresh(session),pollMs);
   }
  }
 }
 async command(body,path='social'){
  const session=this.session;
  if(!session)throw Error('请等待重新连接。');
  clearTimeout(this.timer);
  if(session.busy)throw Error('请等待当前操作完成。');
  session.busy=true;
  session.revision++;
  if(path==='party')this.onParty?.(null);
  const request_id=crypto.randomUUID();
  try{
   const result=await this.connection.request(path,{...body,...session.fields,request_id,...(body.channel==='team'?{scope:session.scope}:body.channel==='guild'?{scope:session.guildScope}:{})});
   if(result.request_id!==request_id)throw Error('未能确认操作，请核对聊天和好友列表。');
  }catch(error){
   if(!error.status||error.status>=500)throw Error('操作结果未确认，请核对记录后再试。');
   throw error;
  }finally{
   session.busy=false;
   if(session===this.session)await this.refresh(session);
  }
 }
}
if(typeof module==='object'&&module.exports)module.exports=RemakeCommunity;
else root.RemakeCommunity=RemakeCommunity;
})(globalThis);
