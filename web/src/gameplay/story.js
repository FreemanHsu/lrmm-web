/* The dialog owns one server-selected story branch. Reading a page, moving,
   opening the quest book and cancelling an offer never submit an order. */
(function(root){
'use strict';
function station(w,key){
 return w?.game?.story?.find(s=>s.key===key&&key==='story:'+s.id+':'+s.person);
}
function options(site,branch){
 if(!site||!Array.isArray(site.pages)||!site.pages.length)return null;
 const i=Number(/^page([1-9]\d*)$/.exec(branch)?.[1])-1;
 const page=site.pages[i];
 if(!page)return null;
 const next=i+1<site.pages.length?'page'+(i+2):site.mode;
 return {text:page.text,answer:page.answer||({look:'我知道了',start:'接取任务',finish:'交付任务',step:'确定'}[next]||'下一页'),next};
}
const materials={
 1:[354,355,356],2:[357],3:[358,359,360],4:[362],5:[363],6:[361,363,365],7:[367],
 104:[178],105:[179],106:[180],132:[4410],133:[4411],139:[4418],140:[4421],142:[4422],144:[4436],145:[4423]
};
const need={4410:6,4411:2,4418:10,4421:10};
const keep=new Set([1,5,104,105,106]);
const fruits=[4419,4420],coreFor={109:29,143:61};
const count=(rows,kind)=>(rows||[]).reduce((n,item)=>n+(item.kind===kind?item.qty:0),0);
function balance(g,kind){
 return {bag:count(g.bag,kind),vault:count(g.economy?.vault,kind)};
}
function materialLines(g,kinds,retain){
 return kinds.map(k=>{
  const n=need[k]||1,have=balance(g,k);
  const label=g.economy?.items?.[k]?.name||names[k]||'#'+k;
  return (retain?'验留 ':'扣除 ')+label+' ×'+n+'　包 '+have.bag+' / 仓 '+have.vault+
   (have.bag<n?(have.bag+have.vault>=n?' · 请取出':' · 缺'+(n-have.bag)):'');
 });
}
// A missing item may not yet be in the personalised economy projection.
const names={178:'祝福项链',179:'女神的腰带',180:'精灵的戒指',354:'声音的起源',355:'声音的传播',356:'声音的消失',
 357:'恢复之叶',358:'苹果',359:'梨',360:'葡萄',361:'金梳子',362:'口琴',363:'黄金鸟雕像',365:'席拉的戒指',367:'精灵的手套',
 4410:'控制装置固定板',4411:'输入装置',4418:'莱皮恩的皮',4421:'熟的香柚',4422:'被封印的箱子',4423:'水果箱子',4436:'变种大嘴怪的样品'};
function fruit(w){
 const g=w.game,ripe=balance(g,4421),other=fruits.map(k=>count(g.bag,k));
 const stored=fruits.map(k=>count(g.economy?.vault,k));
 return {ripe,other,full:ripe.bag+ripe.vault>=10,
  text:'熟的香柚 #4421 ×'+ripe.bag+'（仓 '+ripe.vault+'） · 需要 10'+
   (ripe.bag<10&&ripe.vault?' · 交付前请从仓库取出':'')+'\n未熟 ×'+other[0]+'　熟透 ×'+other[1]+
   (stored.some(Boolean)?'\n仓内未熟 ×'+stored[0]+'　熟透 ×'+stored[1]:'')};
}
function harvestLimit(g){
 // All possible results must fit before a roll. A stored wrong fruit
 // counts against its limit but cannot be removed at the tree.
 for(const kind of fruits){
  const {bag,vault}=balance(g,kind),limit=g.economy?.items?.[kind]?.limit||100;
  if(bag+vault>=limit)return (kind===4419?'未熟':'熟透')+'的香柚已达 '+limit+' 枚。'+
   (bag?'请先归还背包中的错果。':'请从仓库取出错果，再到树前归还。');
 }
 return '';
}
function coreList(g,id){
 const kind=coreFor[id];
 if(!kind)return [];
 const all=(g.pets?.list||[]).filter(p=>p.kind===kind&&p.place==='pocket').sort((a,b)=>a.slot-b.slot);
 return all.map(p=>{
  const reason=p.protected?'已保护':p.gear?.kind?'已装备':!p.petrified||p.origin!=='核心'?'非石化核心':
   id===109&&all.length!==1?'同种须只留一只':'';
  const name=g.pets.names?.[p.kind]||(kind===61?'达Q拉':'飞天龙');
  return {p,reason,label:'口袋 '+(p.slot+1)+' · '+name+' Lv.'+p.level+' · '+(p.bound?'绑定':'未绑定')+(reason?' · '+reason:'')};
 });
}
function quote(w,key,branch,choice={}){
 const site=station(w,key),g=w?.game;
 if(!site||site.mode!==branch||!['start','finish','step'].includes(branch))return;
 const task=g.quests?.rows?.find(q=>q.id===site.id);
 if(!task||task.origin==='local'||(branch==='start'&&task.state!==0)||(branch==='finish'&&task.state!==1))return;
 const order={target:String(site.id),npc:key,confirm:true};
 const text=[site.name+' · '+task.title];
 let title,blocked='',cores,selected;
 if(branch==='step'){
  const action=choice.returning?'return':site.step;
  if(site.step==='pick'&&key==='story:140:320'){
   const {text:stock,other,full}=fruit(w);
   text.push(stock);
   if(action==='return'){
    title='确认归还';
    text.push('归还背包中所有未熟和熟透的香柚。\n不退熟的香柚，不获补偿。');
    if(!other.some(Boolean))blocked='背包中没有可归还的香柚。';
   }else{
    title='采一次香柚';
    text.push('每次采一枚，只有熟的香柚能交给贝乐。');
    if(task.state!==1)blocked='目前不能采摘。';
    else if(full)blocked='数量已足，请带十枚熟的香柚回去。';
    else blocked=harvestLimit(g);
   }
  }else if(action==='ask'&&key==='story:2:251'){
   title='确认再问神树';
   text.push('记下神树的托付，去马吉利塔找德比代递。','不再扣除宝珠或恢复之叶。');
  }else if(action==='read'&&key==='story:141:268'){
   title='确认读过碑文';
   text.push('记下碑文，回去告诉贝乐。','不扣除道具。');
  }else return;
  order.key=action;
 }else if(branch==='start'){
  title='确认接取';
  if(site.id===2)text.push(...materialLines(g,materials[1],false));
  else if(site.id===142)text.push('领取被封印的箱子 ×1，送给 059 媞特。');
  else if(site.id===145)text.push('领取水果箱子 ×1，送给 063 水果商贩。');
  else if(site.id===138)text.push('可以先接取。达到 Lv10 后来报告。');
  else text.push(task.objective);
  if(task.reward)text.push('完成后 · '+task.reward);
 }else{
  title='确认交付';
  text.push(...materialLines(g,materials[site.id]||[],keep.has(site.id)));
  if(site.id===141)text.push('报告读碑结果。');
  if(coreFor[site.id]){
   title='核对所选核心';
   cores=coreList(g,site.id);
   selected=cores.find(v=>v.p.id===choice.pet&&!v.reason);
   if(!cores.length)blocked='口袋里没有'+(site.id===143?'达Q拉':'飞天龙')+'石化核心。';
   else if(site.id===109&&cores.length!==1)blocked='口袋中只能有一只飞天龙，其余请先存仓。';
   else if(!selected)blocked='请指定一只未保护、无装备的口袋石化核心。';
   else{
    order.key=selected.p.id;order.slot=selected.p.slot;
    text.push(selected.label,'个体 '+selected.p.id,'交付后此核心将消失，无法取回。');
   }
  }
  if(task.reward)text.push('获得 · '+task.reward);
  if(site.id===109)text.push('随机一只，均为绑定石化核心。');
  if(site.id===144||site.id===139)text.push('请留一个口袋空位。');
 }
 if(blocked)text.push(blocked);
 const stamp=JSON.stringify([w.player.id,w.map,g.version,site.key,site.mode,site.step,task.state,
  selected?.p,order,text]);
 return {title,text:text.join('\n'),blocked,cores,selected,stamp,order,action:'quest_'+branch};
}

function again(d,key){
 const person=d.provider(key);
 if(person)return d.talk(person);
 d.end();d.tell('这里的委托已改变，请再点击人物。');
}
function exits(d,key,later=false){
 if(later)d.option('以后再测试',()=>d.end()).id='story-later';
 d.option('返回交谈',()=>again(d,key)).id='story-back';
 d.option('结束对话',()=>d.end()).id='story-cancel';
}
function node(tag,id,text=''){
 return Object.assign(document.createElement(tag),{id,textContent:text});
}
class Review{
 constructor(dialog,person,key,branch){
  this.d=dialog;this.game=dialog.game;
  this.person=person;this.key=key;this.branch=branch;
  this.revision=dialog.revision;this.version=this.game.w.game.version;
 }
 current(){
  const d=this.d;
  return d.story===this&&d.owner==='npc'&&d.person===this.person&&d.revision===this.revision;
 }
 invalid(){
  if(!this.current())return;
  this.d.end();this.d.tell('交谈或随身物品已变，请重新核对。');
 }
 sync(){
  if(!this.current())return;
  const v=this.game.w.game.version;
  // A response and its projected inventory can arrive in either order.
  // Never offer a second pick against an earlier inventory.
  if(this.waitFor!==undefined&&v>=this.waitFor){
   this.waitFor=undefined;this.pending=false;this.version=v;
   return this.show({},false,this.receipt);
  }
  if(!this.pending&&this.version!==v)this.invalid();
 }
 outcome(text){
  if(!this.current())return;
  const d=this.d;
  d.text.replaceChildren(node('div','story-result',text));
  d.options.replaceChildren();
  exits(d,this.key);
  d.text.scrollTop=d.options.scrollTop=0;
 }
 show(choice={},last=false,result=''){
  if(!this.current())return;
  const d=this.d,g=this.game,w=g.w;
  const plan=quote(w,this.key,this.branch,choice);
  if(!plan||w.game.version!==this.version)return this.invalid();
  const box=node('div','story-review');
  Object.assign(box.dataset,{target:this.key,branch:this.branch,confirm:String(last)});
  if(plan.cores&&!last){
   const select=node('select','story-pet');
   select.setAttribute('aria-label','交付的口袋石化核心');
   select.add(new Option('请选择要交付的核心',''));
   for(const {p,label,reason} of plan.cores){
    const option=new Option(label,p.id);
    option.disabled=!!reason;
    option.title=label+' · '+p.id;
    option.dataset.slot=p.slot;
    select.add(option);
   }
   select.value=plan.selected?.p.id||'';
   select.onchange=()=>{
    if(!this.current()||this.pending||!box.contains(select)||!d.text.contains(box))return;
    this.show({pet:select.value});
   };
   box.append(select);
  }
  box.append(node('div','story-cost',plan.text));
  if(result)box.append(node('div','story-result',result));
  d.text.replaceChildren(box);
  d.options.replaceChildren();
  if(last){
   // The two non-interactive rows occupy both possible trigger positions.
   // A double click on the initial choice must never confirm a hand-in.
   d.option('返回核对',()=>this.show(choice.returning?{}:choice)).id='story-back';
   d.options.append(node('small','story-warning',choice.returning?
    '请核对背包内两种香柚的数量。\n归还后没有补偿。':'请核对口袋格和核心个体。\n交出后无法取回。'));
   const confirm=d.option(choice.returning?'确认归还错果':'确认交出这只核心',()=>this.commit(choice,plan,confirm));
   confirm.disabled=!!plan.blocked;
   confirm.id='story-confirm';
  }else{
   // The final answer on the preceding page was in the first row.
   d.options.append(node('small','story-warning','请核对上方说明，再选择。'));
   const submit=d.option(plan.title,()=>{
    if(this.pending||submit.disabled||!this.current())return;
    if(plan.cores)return this.show(choice,true);
    return this.commit(choice,plan,submit);
   });
   submit.id='story-submit';
   submit.disabled=!!plan.blocked;
   if(this.key==='story:140:320'&&this.branch==='step'){
    const give=d.option('归还未熟和熟透的香柚',()=>this.show({returning:true},true));
    give.id='story-return';give.disabled=!fruit(w).other.some(Boolean);
   }
   if(this.key==='story:109:215'&&this.branch==='finish')
    d.option('以后再测试',()=>d.end()).id='story-later';
   d.option('返回交谈',()=>again(d,this.key)).id='story-back';
  }
  d.option('取消',()=>d.end()).id='story-cancel';
  d.text.scrollTop=d.options.scrollTop=0;
 }
 async commit(choice,plan,button){
  const {d,game:g,key,branch}=this;
  if(!this.current()||this.pending||button.disabled||!d.options.contains(button)||plan.blocked||
      g.net.busy||g.net.gameOp?.id)return;
  if(!d.authorized(key,branch)||quote(g.w,key,branch,choice)?.stamp!==plan.stamp)return this.invalid();
  this.pending=true;
  for(const b of d.options.children)b.disabled=true;
  const receipt=await g.net.game(plan.action,plan.order);
  if(!this.current()){
   if(this.closed===d.serial&&receipt&&g.net.connected)d.tell(receipt.result);
   return;
  }
  if(!receipt){
   this.pending=false;
   if(!d.authorized(key,branch))return this.invalid();
   this.outcome(g.net.gameOp?.note||'操作尚未确认，请先核对回执。');
   return;
  }
  if(key==='story:140:320'&&branch==='step'){
   this.waitFor=receipt.version;this.receipt=receipt.result;
   return this.sync();
  }
  d.end();d.tell(receipt.result);
 }
}
function show(d,person,key,branch){
 const {game:g}=d;
 const site=station(g.w,key);
 if(!site||g.net.contact?.branch!==branch||g.net.contact?.target!==key)return d.end();
 const page=options(site,branch);
 d.options.replaceChildren();
 d.text.scrollTop=d.options.scrollTop=0;
 if(page){
  d.text.textContent=page.text;
  const response=d.option(page.answer,()=>d.choose(person,{key,branch:page.next}));
  Object.assign(response.dataset,{target:key,branch:page.next});
  exits(d,key,site.id===109&&page.next==='finish');
 }else if(branch!==site.mode){
  d.end();
 }else if(branch==='look'){
  d.text.textContent=site.pages.at(-1).text;
  exits(d,key);
 }else if(!g.net.contact.near||g.w.motion?.moving){
  d.text.textContent='请先走近'+site.name+' ('+site.cell+')，停稳后再次交谈。';
  d.option('走近交谈',()=>d.locate(key)).id='story-approach';
  exits(d,key);
 }else{
  d.story=new Review(d,person,key,branch);
  d.story.show();
 }
}
const api={station,options,quote,fruit,coreList,show};
if(typeof module==='object'&&module.exports)module.exports=api;
else root.RemakeStory=api;
})(globalThis);
