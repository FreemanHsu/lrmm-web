/* A scene click opens a conversation. Map, HUD and bag shortcuts can only
   guide the player. The server owns the selected service and all receipts. */
(function(root){
'use strict';
const el=id=>document.getElementById(id);
const distance=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
const deskFor={shop:'shop',storage:'storage',pet:'pets',assistant:'pets',travel:'map',quest:'quest',
 merchant:'shop',maker:'shop',clerk:'storage',mixer:'pets'};
function roster(w,pack=root.NPC_ASSETS){
 const people=new Map(),town=w.map==='057';
 function add(key,name,cell,sprite,resource,point=cell,station){
  // Preserve the existing shared service areas. A second original ID alone
  // never inherits the first actor's permissions, even on the same tile.
  let group=cell.join(',');
  if(resource&&people.has(group)&&people.get(group).resource!==resource)group+='#'+resource;
  let p=people.get(group);
  if(!p){
   p={key,name,cell,sprite,resource,services:[]};
   people.set(group,p);
  }
  p.services.push(station?{key,point,name,station}:{key,point,name});
 }
 const {shop,storage}=w.game.economy||{};
 if(shop?.map===w.map)add('shop',shop.name,shop.cell,44,town?90:0,town?[100,105]:shop.cell);
 if(storage?.map===w.map)add('storage',storage.name,[72,82],4,84,storage.cell);
 // The remake's guide is offset from the arrival square so a new player
 // doesn't hide her. Travel, pet care and quest 401 share this service area.
 if(town)add('pet','修灯人阿澜',[91,108],2,0,[91,110]);
 if(town)add('assistant','合成助手',[119,108],3,28,[119,110]);
 if(w.travel)add('travel','旅行站',town?[91,108]:w.travel.cell,24,0,w.travel.cell);
 const p=w.game.passage;
 if(p)add(p.target,p.item===170?'莫纳斯':'卡勒尼',p.foot,p.item===170?28:73,p.id,p.point);
 for(const q of w.game.quests?.rows||[]){
  if(q.map!==w.map||q.origin==='story')continue;
  const id=town?({1:210,138:250,139:250}[q.id]||0):0;
  add('quest:'+q.id,q.npc,town&&q.id===401?[91,108]:q.cell,
   id===210?5:id===250?24:1,id,q.cell);
 }
 // Original positions have their own dialogue, even when a legacy journal
 // entry points at another person on this map. Use the actual sprite.
 for(const s of w.game.story||[]){
  const person=pack?.people?.[s.person];
  if(person)add(s.key,s.name,s.cell,person.sprite,s.person,s.stand);
 }
 for(const [key,n] of Object.entries(pack?.town||{})){
  if(n.map!==w.map)continue;
  const person=pack.people[n.id];
  if(person)add(key,person.name||n.name,n.foot,person.sprite,n.id,n.stand,n);
 }
 return [...people.values()];
}
// The five prompts follow T558 choices 2–6. The intervening narration
// is original connective text for our current quest and its actual reward.
const derby={
 intro2:['我还知道一个关于生命之树的秘密。','intro3','什么秘密？'],
 intro3:['怪物们正不断汲取生命之树的力量，再这样下去，马吉利塔也会有危险。','intro4','哇！太可怕了！'],
 intro4:['去城北找三颗声音宝珠吧。你愿意为我跑这一趟吗？','intro5','我会帮你的！'],
 intro5:['出北门，去找天使蜜蜂、刺球和尖甲虫。拿到三颗宝珠后，回这里找我。','quest','好的，我现在就去']
};
function lines(person,w){
 const options=[];
 for(const {key,station} of person.services||[]){
  const add=(branch,label)=>options.push({key,branch,label});
  if(key.startsWith('story:')){
   const s=w.game.story?.find(s=>s.key===key);
   if(s)add('page1',s.label);
  }else if(station){
   const {id,branches,choices}=station,kind=key.split(':')[0];
   if(kind==='guide'){
    for(const d of choices||[])if(branches.includes('to:'+d.map))add('to:'+d.map,d.label+' ('+d.map+')');
   }else if(kind==='merchant'){
    const sky=id>=1188&&id<=1195,prefix=id===90?'原柜 · ':'';
    const stock=station.lines||[],local=stock.some(l=>l.local);
    const buying=local?'本服商品与原目录':stock.some(l=>l.price>0)?(sky?'购买':'买'):'查看原目录';
    if(branches.includes('buy'))add('buy',prefix+buying);
    if(branches.includes('sell'))add('sell',prefix+(sky?'出卖':'卖'));
    if(branches.includes('workshop'))add('workshop','本服工坊 · 制作与强化');
   }else{
    const option={
     clerk:['storage','开启仓库'],maker:['workshop','本服工坊 · 制作装备'],
     mixer:['pet',id===42?'恢复宠物':'复活、合成与阅读配方'],home:['home','设置复活位置']
    }[kind];
    if(option&&branches.includes(option[0]))add(...option);
   }
  }else if(key==='shop'){
   add('buy','买');add('sell','卖');add('workshop','工坊 · 制作与强化');
  }else if(key==='storage'){
   add('storage','开启仓库');
  }else if(key==='pet'){
   add('pet','宠物复活与合成');
  }else if(key==='assistant'){
   add('pet','复活、合成与阅读配方');
  }else if(key==='travel'){
   add('travel','选择旅行目的地');
  }else if(key===w.game.passage?.target){
   for(const d of w.game.passage.choices)
    add('to:'+d.map,d.choice===22?'是的，我想前往希南遗址。':'传送至 '+d.label+' ('+d.map+')');
  }else{
   const q=w.game.quests.rows.find(row=>'quest:'+row.id===key);
   if(q?.id===1&&q.state===0)add('intro2','我来帮你！');
   else if(q?.id===1&&q.state===1)add('quest','好的');
   else if(q)add('quest',(q.npc===person.name?'':q.npc+' · ')+(q.state===1?'交付 · ':q.state===2?'回顾 · ':'任务 · ')+q.title);
  }
 }
 return options;
}
function greeting(p,w,index=0){
 const task=w.game.quests?.rows?.find(q=>'quest:'+q.id===p.key);
 const speech=root.NPC_ASSETS?.speech?.[p.resource];
 if(task){
  if(task.id===1&&task.state===0)return speech?.[0]||'怪物们通过生命之树的能量使它们的种族日益壮大。如果我们不去阻止，那后果将不堪设想，你们谁能解决这个问题吗？';
  return task.dialog;
 }
 if(p.key.startsWith('story:'))return p.name+'\n\n'+
  (p.services.length>1?'想问哪一件事？':'请在下方选择要谈的事。');
 if(speech?.length)return speech[(index+(p.resource===90?1:0))%speech.length];
 if(p.key==='shop')return '如果有没用的东西就给我吧！给你丰厚的价格。';
 if(p.key==='storage')return '你好！我是仓库管理员。\n这里是保管宠物和道具的地方。';
 if(p.key==='pet')return '欢迎来到马吉利塔！\n我在这里照看宠物，也可以帮你安排旅程。\n\n服务点 (91,110)';
 if(p.key==='assistant')return '带回的核心可以在这里复活。合成时，先把两只宠物收入口袋，再分清主副。\n\n想试连续合成？先读两章免费的配方书，到 006 找材料。';
 if(p.key==='travel')return '要去哪里？请先选好目的地，核对费用后再出发。';
 if(p.key===w.game.passage?.target){
  if(w.game.passage.item===8178)return '最后一战。这个地方是很危险的，你确定你想要去那里？\n\n请把有效的废墟通行证放在背包里。';
  return w.player.name+'，你好！我是莫纳斯。\n带上传送戒指，每次支付 '+w.game.passage.cost+' GP，我就能送你去下面的地方。\n\n共 '+w.game.passage.choices.length+' 处，向下滚动查看更多。';
 }
 const station=p.services?.find(s=>s.station)?.station;
 if(station){
  const kind=p.key.split(':')[0];
  const note={
   merchant:'选中货品查看售价。灰色格可看说明，不能购入。',
   clerk:'道具、宠物和金币可在这里存取。\n各城仓库共用。',
   mixer:p.resource===42?'这里可以帮你复活宠物。':'在这里可以复活宠物、合成和阅读配方。',
   maker:'带齐材料和金币，再来选要制作的装备。',
   home:'可以把这里设为你的复活位置。\n请先核对返回地点。',
   guide:'选好目的地后再确认出发。'+(station.item===8178?'\n请带上有效的废墟通行证。':'')
  }[kind];
  if(note)return p.name+'\n'+note;
 }
 return ({
  43:'这里办理包裹预订和领取。\n目前没有开放快递业务。',
  290:'体验道具暂未开放领取。',
  243:'米内废墟探险暂未开放。\n若要前往其他城镇，请找旅行站。',
  57:'我负责特殊道具。\n要购买普通补给，请找我身旁穿粉裙的普通道具商人。'
 })[p.resource]||p.name+'\n\n这里暂时没有可办理的业务。';
}
function passageOffer(w,branch,now){
 const p=w.game.passage,d=p?.choices.find(d=>'to:'+d.map===branch);
 if(!d)return null;
 const ticket=p.item===8178;
 const held=w.game.bag.filter(i=>i.kind===p.item&&i.qty===1);
 const item=held.filter(i=>!ticket||i.expires_at>now).sort((a,b)=>a.slot-b.slot)[0];
 const shortage=p.cost-Number(w.player.gold);
 const missing=[];
 if(!item)missing.push(ticket?(held.length?'通行证已过期。':'背包里没有废墟通行证。'):'背包里没有传送戒指。');
 if(shortage>0)missing.push('还差 '+shortage+' GP。');
 if(missing.length){
  if(!item)missing.push(w.game.economy.vault?.some(i=>i.kind===p.item&&(!ticket||i.expires_at>now))?
   '仓库中有一件，请先取出。':ticket?'可在 006 或 023 打怪取得。':'可在 023 狩猎获得。');
  return {text:missing.join('\n')};
 }
 const text=(ticket?'出发后请小心！':'准备好了吗？')+'\n'+d.label+' ('+d.map+')\n背包第 '+(item.slot+1)+' 格 · '+
  (ticket?'废墟通行证\n不收费，保留通行证。':'传送戒指\n支付 '+p.cost+' GP，保留戒指。');
 return {text,order:{target:d.map,npc:p.target,key:item.id,price:String(p.cost),confirm:true},
  stamp:JSON.stringify([w.player.id,w.map,w.game.version,p.target,d.map,item.id,item.slot,item.expires_at,p.cost])};
}
class Conversations {
 constructor(game){this.game=game;this.serial=0;this.visits=new Map()}
 mount(desk){
  this.desk=desk;
  this.text=document.createElement('div');this.text.id='npc-text';
  this.options=document.createElement('div');this.options.id='npc-options';
  this.options.onkeydown=e=>{
   if(!['ArrowDown','ArrowUp','Home','End'].includes(e.key))return;
   const all=[...this.options.children],i=all.indexOf(e.target);
   if(i<0)return;
   e.stopPropagation();e.preventDefault();
   const next=e.key==='Home'?0:e.key==='End'?all.length-1:i+(e.key==='ArrowDown'?1:-1);
   all[(next+all.length)%all.length].focus();
  };
  this.row=desk.add('npc','NPC',[this.text,this.options],false,show=>{if(!show)this.closed('npc')});
  // The canvas may be cropped above its logical y=43 on wide displays.
  this.tag=document.createElement('div');this.tag.id='npc-name';
  this.tag.dataset.overlay='';this.game.panel.append(this.tag);
  this.note=document.createElement('output');this.note.id='npc-notice';
  this.note.dataset.overlay='';this.game.panel.append(this.note);
 }
 identify(name,health){
  if(this.tag&&this.tag.textContent!==name)this.tag.textContent=name;
  if(!this.tag)return;
  if(Number.isFinite(health)){
   const value=Math.ceil(100*health)+'%';
   if(this.tag.style.getPropertyValue('--enemy-hp')!==value)this.tag.style.setProperty('--enemy-hp',value);
   this.tag.classList.add('enemy');
  }else this.tag.classList.remove('enemy');
 }
 actors(w){return roster(w)}
 provider(key){
  const w=this.game.w;
  return w&&roster(w).find(p=>p.services.some(s=>s.key===key));
 }
 approach(key){
  const s=this.person?.services?.find(s=>s.key===key),c=this.game.net.contact;
  if(s&&c?.target===key&&c.revision===this.revision&&!c.near)this.game.approach({cell:s.point});
 }
 locate(key){
  const {game:g}=this,w=g.w;
  if(!w||g.net.busy)return;
  const p=this.provider(key);
  const dest=key==='pet'||key==='assistant'?'057':root.NPC_ASSETS?.town?.[key]?.map||w.game.economy[key]?.map;
  if(!p){
   if(dest&&dest!==w.map)g.world.move('navigate',{destination:dest});
   return;
  }
  this.end();
  this.selected=p.key;this.map=w.map;
  const {point,station}=p.services.find(s=>s.key===key);
  if(distance(point,w.player.cell)>(station||key.startsWith('story:')?0:1))g.approach({cell:point});
  this.tell('请点击'+p.name+' ('+p.cell+') 交谈');
 }
 tell(message){
  if(!this.note)return;
  this.note.textContent=message;
  clearTimeout(this.timer);
  if(message)this.timer=setTimeout(()=>{this.note.textContent=''},4800);
 }
 authorized(target,branch,action){
  const {net,w,clockOffset}=this.game,c=net.contact;
  if(target==='pet'&&branch==='pet'&&(c?.target==='assistant'||c?.target?.startsWith('mixer:'))){
   if(c.target==='mixer:42'&&action!=='pet_revive')return false;
   target=c.target;
  }
  if(target==='storage'&&branch==='storage'&&c?.target?.startsWith('clerk:'))target=c.target;
  return !!(w&&this.owner&&c&&c.revision===this.revision&&c.target===target&&c.branch===branch&&
   c.expires>Date.now()+clockOffset&&c.near&&!w.motion?.moving&&net.connected);
 }
 closed(id){if(id===this.owner)this.end(false)}
 refresh(){
  const {adventure,pets}=this.game;
  adventure?.paint();
  pets?.paint();
  pets?.dex?.allow();
 }
 end(close=true){
  ++this.serial;
  this.story=null;
  const active=this.owner;
  const row=this.desk?.all.get(this.owner);
  this.owner=this.selected=this.person=this.revision=null;
  if(this.text)this.text.textContent='';
  this.options?.replaceChildren();
  this.identify('');this.tell('');
  this.game.economy.cancelAmount?.();
  if(active==='shop'||active==='storage')this.game.economy.leave?.();
  if(row&&close)this.desk.close(row);
  const {net}=this.game,c=net.contact;
  if(c)net.npc('close',c.target,'',c.revision).catch(()=>{});
  if(active&&active!=='npc')this.refresh();
 }
 sync(){
  const {w,net,clockOffset}=this.game;
  if(!this.person){
   if(this.selected&&this.map!==w.map)this.end();
   return;
  }
  const c=net.contact;
  const target=c?.target;
  const entry=this.person.services?.find(s=>s.key===target);
  const anchor=target==='shop'||target==='storage'||target==='assistant'||target?.startsWith('passage:')||target?.startsWith('story:')||entry?.station?
   this.person.cell:entry?.point;
  if(this.map!==w.map||this.revision&&anchor&&distance(w.player.cell,anchor)>16||
    this.revision&&(!c||c.revision!==this.revision||c.expires<=Date.now()+clockOffset)){
   const pending=this.story?.pending&&this.map===w.map&&this.story;
   this.end();
   if(pending)pending.closed=this.serial;
   else this.tell('交谈已结束，请重新点击人物。');
  }else this.story?.sync();
 }
 async request(action,target,branch){
  const serial=++this.serial,{net}=this.game;
  this.revision=null;
  let c;
  try{c=await net.npc(action,target,branch)}
  catch(error){
   if(this.serial!==serial)return false;
   throw error;
  }
  if(this.serial!==serial){
   if(net.contact?.revision===c.revision)net.npc('close',target,'',c.revision).catch(()=>{});
   return false;
  }
  this.revision=c.revision;
  return true;
 }
 async talk(person){
  const {game:g,desk}=this;
  if(!desk?.session||desk.modal||!g.w||!g.net.connected||g.net.busy)return;
  this.end();
  this.person=person;this.selected=person.key;this.map=g.w.map;
  this.owner='npc';
  const visit=this.visits.get(person.resource)||0;
  this.text.textContent=greeting(person,g.w,visit);
  if(person.resource)this.visits.set(person.resource,visit+1);
  this.text.scrollTop=this.options.scrollTop=0;
  this.options.replaceChildren();
  desk.open(this.row,g.world.canvas);
  if(this.row.shell.hidden)return this.end();
  if(person.services){
   try{if(!await this.request('open',person.key))return}
   catch(error){
    if(this.person!==person||this.owner!=='npc')return;
    this.text.textContent=error.message;
    if(error.code==='TOO_FAR')this.option('走近交谈',()=>this.locate(person.key));
    this.option('结束对话',()=>this.end());return;
   }
  }
  this.menu(person,lines(person,g.w));
 }
 menu(person,options){
  this.options.replaceChildren();
  for(const line of options){
   const b=this.option(line.label,()=>this.choose(person,line));
   Object.assign(b.dataset,{target:line.key,branch:line.branch});
  }
  this.option('结束对话',()=>this.end());
  this.text.scrollTop=this.options.scrollTop=0;
 }
 option(label,fn){
  const b=document.createElement('button');
  const serial=this.serial;
  b.type='button';b.textContent=b.title=label;
  b.onclick=()=>{if(this.serial===serial&&this.owner==='npc')return fn()};
  this.options.append(b);return b;
 }
 confirmTrip(person,key,branch){
  const g=this.game,revision=this.revision,quote=()=>passageOffer(g.w,branch,Date.now()+g.clockOffset);
  const offer=quote();
  if(!offer)return this.end();
  const current=()=>this.person===person&&this.revision===revision&&this.owner==='npc';
  this.text.textContent=offer.text;
  this.options.replaceChildren();
  if(!g.net.contact?.near)this.option('走近交谈',()=>{if(current())this.locate(key)});
  else if(offer.order){
   const depart=this.option('立即出发',()=>{
    if(!current()||g.net.gameOp?.id||depart.disabled)return;
    if(!this.authorized(key,branch)||quote()?.stamp!==offer.stamp){
     this.end();this.tell('人、物品或费用已变动，请重新交谈。');return;
    }
    depart.disabled=true;
    g.net.game('passage',offer.order).finally(()=>{if(current())depart.disabled=false});
   });
   depart.id='passage-submit';
  }
  this.option('重新选择',()=>{if(current())this.talk(person)});
  this.option('取消行程',()=>{if(current())this.end()}).id='passage-cancel';
  this.text.scrollTop=this.options.scrollTop=0;
 }
 async choose(person,{key,branch}){
  if(this.person!==person||this.owner!=='npc'||!this.revision)return;
  const {game:g,desk}=this;
  try{
   if(g.net.contact?.target!==key&&!await this.request('open',key))return;
   if(!await this.request('choose',key,branch))return;
  }catch(error){
   if(this.person===person&&this.owner==='npc'){this.end();this.tell(error.message)}
   return;
  }
  if(key.startsWith('passage:'))return this.confirmTrip(person,key,branch);
  if(key.startsWith('story:'))return root.RemakeStory.show(this,person,key,branch);
  if(key.startsWith('home:')||key.startsWith('guide:'))return root.RemakeItinerary.show(this,person,key,branch);
  if(key==='quest:1'&&derby[branch]){
   const [text,next,label]=derby[branch];
   this.text.textContent=text;
   this.menu(person,[{key,branch:next,label}]);
   return;
  }
  this.owner=deskFor[key.split(':')[0]];
  desk.close(this.row);
  if(this.owner==='shop'||this.owner==='storage')g.economy.visit(key,branch);
  else{
   if(branch==='quest')g.adventure.quest.value=key.split(':')[1];
   const row=desk.all.get(this.owner);
   desk.open(row,g.world.canvas);
   if(branch==='travel')el('travel-list').scrollIntoView({block:'nearest'});
   if(!g.net.contact.near)this.tell('请走近'+person.name+'，停稳后再确认。');
  }
  this.refresh();
 }
}
if(typeof module==='object'&&module.exports)module.exports={roster,lines,greeting,Conversations,passageOffer};
else root.RemakeConversations=Conversations;
})(globalThis);
