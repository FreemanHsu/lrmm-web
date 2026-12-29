/* Personal trade projection only. Submitted terms, local edits and the final
   receipt are distinct. No local inventory mutation or automatic retry. */
(function(global){
'use strict';
const natural=n=>Number.isSafeInteger(n)&&n>=0;
const maxGP=4294967295;
function itemRestriction(i,def){
 if([178,179,180,354,355,356,357,358,359,360,362,4417,4418,8624,8627,8630,8633].includes(i.kind))return '任务专属';
 if(i.bound)return '已绑定';
 return def?.no_trade?'禁止交易':'';
}
const freePet=p=>!p.protected&&!p.bound&&p.place==='pocket'&&!p.gear?.id&&!p.gear?.kind;
const nameOf=(sides,id)=>sides.find(s=>s.character_id===id);
const validSides=(sides,id)=>Array.isArray(sides)&&sides.length===2&&sides.every(s=>s?.character_id&&s.name&&
 natural(s.gp)&&Array.isArray(s.items??[])&&Array.isArray(s.pets??[])&&(s.items??[]).every(i=>i?.id&&natural(i.qty)&&i.qty>0)&&(s.pets??[]).every(p=>p?.id))&&
 sides[0].character_id!==sides[1].character_id&&!!nameOf(sides,id);
const numeric=input=>/^\d*$/.test(input.value)?Number(input.value):NaN;
const sorted=rows=>[...rows].sort((a,b)=>a.slot-b.slot);
function terms(side){
 return {gp:side.gp,items:(side.items||[]).map(({id,qty})=>({id,qty})),pets:(side.pets||[]).map(p=>p.id)};
}
function signature(offer){
 return JSON.stringify([offer.gp,offer.items.map(i=>[i.id,i.qty]).sort(),[...offer.pets].sort()]);
}
function stock(world){
 const g=world.game,bag=g.bag||[],pets=g.pets?.list||[];
 const gold=Number(world.player.gold),bound=g.economy?.bound_gold??g.bound_gold;
 const free=natural(bound)&&natural(gold)&&gold>=bound?gold-bound:null;
 const items=sorted(bag).map(i=>({...i,restriction:itemRestriction(i,g.economy?.items?.[i.kind])}));
 return {bag:items,pets:sorted(pets.filter(p=>p.place==='pocket')),gold,bound,free};
}
global.RemakeTrade=function(node,send){
 const make=(tag,textContent='',id='')=>Object.assign(node.ownerDocument.createElement(tag),{id,textContent});
 const button=(label,id,onclick)=>Object.assign(make('button',label,id),{type:'button',onclick});
 const row=(...nodes)=>{const n=make('div');n.className='trade-row';n.append(...nodes);return n};
 const panel=make('section','','trade-panel'),body=make('div','','trade-body');
 const toggle=button('交易','trade-toggle',()=>open(panel.hidden)),close=button('收起','trade-close',()=>open(false));
 const title=make('strong','面对面交易','trade-title'),status=make('p','','trade-status');
 const history=make('details','','trade-history');
 panel.className='play-panel';panel.setAttribute('aria-labelledby',title.id);
 toggle.setAttribute('aria-controls',panel.id);status.setAttribute('role','status');
 node.onkeydown=e=>{e.stopPropagation();if(e.key==='Escape'&&!e.isComposing&&e.keyCode!==229&&!panel.hidden)open(false)};
 panel.append(row(title,close),body,status);node.replaceChildren(toggle,panel);
 let trade,game,inventory,flight,editor,stamp,historyStamp;
 const retired=new Set();
 function open(value){
  panel.hidden=!value;toggle.setAttribute('aria-expanded',String(value));
  if(trade)(value?close:toggle).focus();
 }
 function reset(){
  trade=game=inventory=flight=editor=null;stamp=historyStamp='';retired.clear();
  node.hidden=true;open(false);body.replaceChildren();history.replaceChildren();history.open=false;
  toggle.textContent='交易';toggle.dataset.active='false';status.textContent='';
 }
 function itemText(i){
  const d=game.economy?.items?.[i.kind]||trade?.catalog?.[i.kind];
  return (d?.rare?'★ ':'')+(d?.name||i.name||'物品 #'+i.kind)+global.RemakeCollection.detail(i)+' ×'+i.qty+(d?.description?' · '+d.description:'');
 }
 function petText(p){
  const name=game.pets?.names?.[p.kind]||trade?.pet_names?.[p.kind]||'宠物 #'+p.kind;
  return (p.petrified?'石化核心 · ':p.hp===0?'待复活 · ':'')+(p.focus?'['+p.focus+'] '+p.sex+' ':'')+name+' Lv.'+p.level+' · HP '+p.hp+'/'+p.max_hp+
   ' · MP '+p.mp+'/'+p.max_mp+' · 经验 '+p.xp+' · 加成 '+p.bonus+' · 成长 '+(p.iv||0)+'%';
 }
 function quote(sides,receipt=false){
  const pair=make('div');pair.className='trade-sides';
  for(const side of sides){
   const col=make('div');col.className='trade-side';col.dataset.side=side.character_id;
   const mine=side.character_id===trade.self;
   col.append(make('strong',(mine?'我':'对方')+' · '+side.name+' 送出'));
   if(!receipt){
    col.dataset.locked=String(!!side.locked);
    col.append(make('small',side.confirmed?'已最终确认':side.locked?'已锁定':'未锁定'));
   }
   col.append(make('b',side.gp+' GP'));
   function detail(asset,description){
    const entry=make('details');entry.dataset.id=asset.id;
    entry.append(make('summary',description),make('small','来源编号 '+asset.id));col.append(entry);
   }
   for(const i of side.items||[])detail(i,itemText(i));
   for(const p of side.pets||[])detail(p,petText(p));
   pair.append(col);
  }
  return pair;
 }
 function receipts(){
  const records=(Array.isArray(trade.history)?trade.history:[]).filter(r=>r?.id&&validSides(r.sides,trade.self));
  const key=JSON.stringify(records);
  if(key===historyStamp)return;
  historyStamp=key;
  history.replaceChildren(make('summary','成交记录 ('+records.length+')'));
  if(!records.length)history.append(make('small','暂无成交记录。'));
  for(const record of records){
   const receipt=make('details');receipt.dataset.id=record.id;
   const peer=record.sides.find(s=>s.character_id!==trade.self);
   receipt.append(make('summary',new Date(record.at).toLocaleString('zh-CN')+' · '+peer.name),
    make('small','交易号 '+record.id+' · 版本 '+record.revision),quote(record.sides,true));
   history.append(receipt);
  }
 }
 function amount(label,id,value,max){
  const input=make('input','',id);
  Object.assign(input,{type:'text',inputMode:'numeric',autocomplete:'off',value:value?String(value):'',placeholder:'0'});
  input.setAttribute('aria-label',label);input.title='可送出 0–'+max;
  input.oninput=controls;return input;
 }
 function makeEditor(mine,other){
  const {bag,pets,free,bound}=inventory;
  const gp=amount('送出 GP','trade-gp',mine.gp,free??0);
  const items=make('div','','trade-items'),companions=make('div','','trade-pets');
  const capacity=make('small','','trade-capacity'),warning=make('strong','','trade-warning');
  const fields=[];
  function add(parent,input,asset,label,reason){
   input.dataset.id=asset.id;input.dataset.kind=String(asset.kind);
   const line=make('label');line.append(make('span',label+(reason?' · '+reason:'')),input);parent.append(line);
   fields.push({asset,input,reason});
  }
  for(const i of bag){
   const label='格 '+(i.slot+1)+' · '+itemText(i);
   const qty=mine.items?.find(v=>v.id===i.id)?.qty;
   add(items,amount(label,'',qty,i.qty),i,label,i.restriction);
  }
  for(const p of pets){
   const label='口袋 '+(p.slot+1)+' · '+petText(p),input=make('input');
   input.type='checkbox';input.checked=!!mine.pets?.some(v=>v.id===p.id);
   input.onchange=controls;input.setAttribute('aria-label',label);
   add(companions,input,p,label,freePet(p)?'':p.protected?'已保护':p.bound?'已绑定':'请先卸下装备');
  }
  const lines=[make('strong','我的报价草稿'),make('small',free===null?'等待同步可用余额。':
   '可交易 '+free+' GP · 已绑定 '+bound+' GP。出战、寄仓、受保护、已穿戴和绑定资产不可送出。')];
  const money=make('label','送出 GP');money.append(gp);lines.push(money);
  if(bag.length)lines.push(make('small','背包 · 输入送出数量'),items);
  if(pets.length)lines.push(make('small','口袋 · 勾选宠物或核心'),companions);
  lines.push(capacity,warning);
  return {mine,other,gp,fields,capacity,warning,lines};
 }
 function review(){
  const {gp,fields,capacity,warning,mine,other}=editor;
  const {free,bag,pets,gold}=inventory;
  const offer={gp:numeric(gp),items:[],pets:[]};
  let valid=free!==null&&natural(offer.gp)&&offer.gp<=free,removed=0;
  gp.disabled=!!flight||free===null;
  for(const {input,asset,reason} of fields){
   input.disabled=!!flight||!!reason;
   if(reason)continue;
   if(input.type==='checkbox'){
    if(input.checked)offer.pets.push(asset.id);
   }else{
    const qty=numeric(input);
    if(!natural(qty)||qty>asset.qty)valid=false;
    else if(qty){
     offer.items.push({id:asset.id,qty});
     if(qty===asset.qty)removed++;
    }
   }
  }
  const left=80-bag.length+removed-(other.items?.length||0);
  const slots=20-pets.length+offer.pets.length-(other.pets?.length||0);
  const balance=gold-offer.gp+other.gp;
  const fits=left>=0&&slots>=0&&balance<=maxGP;
  const dirty=signature(offer)!==signature(terms(mine));
  const empty=!offer.gp&&!offer.items.length&&!offer.pets.length&&!other.gp&&!other.items?.length&&!other.pets?.length;
  capacity.textContent=valid?'按草稿成交后剩 '+left+' 个背包格、'+slots+' 个口袋格、'+balance+' GP。接收物品不自动合堆。':'';
  warning.textContent=!valid?'请填写可用范围内的整数。':!fits?'接收容量不足，请调整报价。':
   dirty?'草稿未提交。改价将撤销双方的锁定和确认。':empty?'双方至少一方需送出资产。':
   mine.confirmed?'已确认，请等待对方。':mine.locked&&other.locked?'双方已锁定，请核对上方明细后最终确认。':
   mine.locked?'已锁定，等待对方锁定。':'核对双方报价后锁定。';
  const ready=valid&&fits&&!dirty&&!empty;
  return {offer:valid&&dirty,lock:ready&&!mine.locked,confirm:ready&&mine.locked&&other.locked&&!mine.confirmed,body:offer};
 }
 function controls(){
  if(!trade)return;
  const state=editor?review():{};
  const expired=trade.phase!=='idle'&&trade.expires<=Date.now();
  for(const b of body.querySelectorAll('button')){
   const action=b.dataset.action;
   b.disabled=!!flight||expired||b.dataset.far==='true'||(['offer','lock','confirm'].includes(action)&&!state[action]);
  }
  return state.body;
 }
 function command(action,label,target=''){
  const b=button(label,target?'':'trade-'+action,async()=>{
   if(panel.hidden||!trade||flight||!body.contains(b))return;
   const offer=controls();
   if(b.disabled)return;
   const request=target?{action,target}:{action,key:trade.id,trade_version:trade.revision};
   if(action==='offer')request.offer=offer;
   if(action==='confirm'){
    const lines=trade.sides.map(s=>s.name+' 送出 '+[s.gp+' GP',...(s.items||[]).map(itemText),...(s.pets||[]).map(petText)].join('、'));
    if(!global.confirm('最终确认本次交易？双方确认后立即成交。\n'+lines.join('\n')))return;
   }
   const token=flight={};status.textContent='正在提交…';controls();
   try{
    await send(request);
    if(flight===token)status.textContent=trade.note||'请求已提交，请核对当前交易和成交记录。';
   }catch(error){
    if(flight===token&&(!request.key||request.trade_version===trade.revision))status.textContent=error.message||'结果未确认，请核对成交记录。';
   }finally{
    if(flight===token){flight=null;controls()}
   }
  });
  b.dataset.action=action;if(target)b.dataset.target=target;return b;
 }
 function show(view){
  const t=view?.trade,w=view?.world;
  if(!t?.self||t.self!==w?.player?.id||!w.game||!['idle','invited','open'].includes(t.phase))return reset();
  if(trade&&trade.self!==t.self)reset();
  if(t.phase!=='idle'&&(!t.id||!natural(t.revision)||!natural(t.expires)||!validSides(t.sides,t.self)||
   (t.phase==='invited'&&!nameOf(t.sides,t.from))))return reset();
  if(t.id&&((trade?.id===t.id&&trade.revision>t.revision)||retired.has(t.id)))return;
  if(trade&&t.id!==trade.id){
   if(trade.id)retired.add(trade.id);
   flight=null;
  }
  if(!trade||trade.id!==t.id||trade.revision!==t.revision||trade.note!==t.note)status.textContent=t.note||'';
  trade=t;game=w.game;node.hidden=false;receipts();
  const idle=t.phase==='idle',invited=t.phase==='invited';
  toggle.dataset.active=String(!idle);
  toggle.textContent=idle?'交易':invited&&t.from!==t.self?'交易邀请':'交易中';
  const people=idle?(view.nearby||[]).filter(p=>p.id!==t.self).map(({id,name})=>{
   const c=w.entities?.[id]?.cell,me=w.player.cell;
   const distance=c&&me?Math.max(Math.abs(c[0]-me[0]),Math.abs(c[1]-me[1])):null;
   return {id,name,distance};
  }):[];
  inventory=t.phase==='open'?stock(w):null;
  const next=JSON.stringify([t.id,t.revision,t.phase,t.from,t.sides,t.expires,inventory,people]);
  if(next===stamp){controls();return}
  stamp=next;
  const focused=node.ownerDocument.activeElement;
  const content=[];
  if(idle){
   editor=null;
   content.push(make('small','靠近至 3 格内的可达位置，再邀请对方交易。'));
   if(!people.length)content.push(make('span','附近暂无玩家。'));
   for(const p of people){
    const b=command('invite','邀请交易',p.id);b.dataset.far=String(p.distance>3);
    content.push(row(make('span',p.name+(p.distance===null?'':' · '+p.distance+' 格')),b));
   }
  }else{
   const mine=nameOf(t.sides,t.self),other=t.sides.find(s=>s!==mine);
   const until=new Date(t.expires).toLocaleTimeString('zh-CN');
   const summary=row(make('strong',other.name+' · 版本 '+t.revision),make('small','有效至 '+until));
   content.push(summary);
   if(invited){
    editor=null;
    const incoming=t.from!==t.self;
    content.push(make('span',incoming?'对方邀请你交易。':'已邀请，等待对方回应。'),
     row(...(incoming?[command('accept','接受交易')]:[]),command('cancel',incoming?'拒绝交易':'撤回邀请')));
   }else{
    summary.append(command('cancel','取消交易'));
    content.push(quote(t.sides));
    const key=JSON.stringify([t.id,inventory,terms(mine)]);
    if(editor?.key!==key)editor={...makeEditor(mine,other),key};
    else Object.assign(editor,{mine,other});
    content.push(...editor.lines,row(command('offer','提交报价'),command('lock','锁定报价'),command('confirm','最终确认')));
   }
  }
  body.replaceChildren(...content,history);controls();
  if(focused&&body.contains(focused))focused.focus({preventScroll:true});
 }
 reset();
 return {show};
};
})(globalThis);
