/* A town visit is a preview. Arrival and the saved checkpoint are always
   selected on the server, never from coordinates in the request. */
(function(root){
'use strict';
const homes={
 '057':['马吉利塔',91,110],'059':['米格瑞塔',143,140],'060':['贝赫鲁',87,127],
 '063':['黑尔斯波',105,115],'067':['鲁狄斯',137,104],'111':['布迈',131,112]
};
function describe(zone){
 const [name,x,y]=homes[zone];
 return name+' '+zone+' ('+x+','+y+')';
}
function offer(w,n,branch,now){
 const home=w?.game?.home;
 if(!home||!n||w.map!==n.map||!n.branches.includes(branch))return null;
 const info={npc:n.target,confirm:true};
 const stamp=(...values)=>JSON.stringify([w.player.id,w.map,w.game.version,n.target,branch,home,values]);
 if(branch==='home'&&n.target.startsWith('home:')){
  if(!Object.hasOwn(homes,home.map)||!Object.hasOwn(homes,w.map))return null;
  const current='当前复活位置\n'+describe(home.map);
  if(w.map===home.map)return {text:current+'\n\n已设在这里，无需更改。'};
  return {action:'set_home',text:current+'\n改为 '+describe(w.map)+
   '\n\n免费。倒地和活动回城卷轴均返回此处。\n普通回城卷轴仍回马吉利塔。',
   order:{...info,target:w.map},stamp:stamp()};
 }
 const dest=n.choices?.find(d=>'to:'+d.map===branch);
 if(!dest||!n.target.startsWith('guide:'))return null;
 const to=dest.label+' '+dest.map+' ('+dest.cell.join(',')+')';
 if(n.id===283&&!(w.player.level>=1&&w.player.level<=200))return {text:to+'\n需要 1 至 200 级。'};
 let key='',note='',ticket;
 if(n.item){
  if(n.item!==8178)return null;
  const pass=i=>i.kind===8178&&i.bound&&i.qty===1&&i.id;
  const held=w.game.bag.filter(pass);
  ticket=held.filter(i=>i.expires_at>now).sort((a,b)=>a.slot-b.slot)[0];
  if(!ticket){
   const stored=w.game.economy.vault?.some(i=>pass(i)&&i.expires_at>now);
   return {text:to+'\n\n'+(held.length?'废墟通行证已过期。':'背包里没有有效的废墟通行证。')+
     (stored?'\n仓库中有一张，请先取出。':'\n可在 006、023 狩猎取得。')};
  }
  key=ticket.id;
  note='\n核对背包第 '+(ticket.slot+1)+' 格的废墟通行证。\n出发时须有效，抵达后保留。';
 }
 return {action:'journey',order:{...info,target:dest.map,key,price:'0'},
  text:'要前往这里吗？\n'+to+'\n费用 0 GP'+note,
  stamp:stamp(dest.cell,key,ticket?.slot,ticket?.expires_at,w.player.level)};
}
function show(dialog,person,key,branch){
 const g=dialog.game,revision=dialog.revision;
 const current=()=>dialog.owner==='npc'&&dialog.person===person&&dialog.revision===revision;
 const quote=()=>offer(g.w,root.NPC_ASSETS.town[key],branch,Date.now()+g.clockOffset);
 const preview=quote();
 if(!preview)return dialog.end();
 dialog.text.textContent=preview.text;
 dialog.options.replaceChildren();
 if(!g.net.contact?.near){
  dialog.option('走近交谈',()=>{if(current())dialog.locate(key)});
 }else if(preview.order){
  const home=preview.action==='set_home';
  const confirm=dialog.option(home?'确认更改复活位置':'立即出发',async()=>{
   if(!current()||confirm.disabled||g.net.busy||g.net.gameOp?.id)return;
   if(!dialog.authorized(key,branch)||quote()?.stamp!==preview.stamp){
    dialog.end();
    dialog.tell('交谈、位置或随身物品有变，请重新确认。');
    return;
   }
   // A receipt can precede the scene change. Never re-arm this offer in
   // that interval. Reselecting opens a fresh revision after a refusal.
   confirm.disabled=true;
   await g.net.game(preview.action,preview.order);
   if(current()&&home&&g.w?.game.home.map===preview.order.target)dialog.end();
  });
  confirm.id=home?'set-home-submit':'journey-submit';
 }
 dialog.option('重新选择',()=>{if(current())dialog.talk(person)});
 dialog.option('取消',()=>{if(current())dialog.end()}).id='town-cancel';
 dialog.text.scrollTop=dialog.options.scrollTop=0;
}
if(typeof module==='object'&&module.exports)module.exports={offer,show,homes};
else root.RemakeItinerary={show};
})(globalThis);
