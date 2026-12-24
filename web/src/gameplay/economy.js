/* Economy controls for the shared sidebar. The server owns item identities,
   prices and inventory changes. Drafts never update the displayed balance. */
(function(root){
'use strict';
const services={shop:'商店',storage:'仓库'};
const collection=typeof module==='object'&&module.exports?require('./collection.js'):root.RemakeCollection;
const {parts,detail}=collection;
const bySlot=(a,b)=>a.slot-b.slot;
const valid=n=>Number.isSafeInteger(n)&&n>0;
function appearanceText(def,kind){
 if(def.part==='weapon'&&root.GEAR_MOTION?.weapons?.[kind]?.[1]>1)return '按职业武器图组显示';
 return def.level>=20&&['armor','weapon'].includes(def.part)?'沿用职业基础造型':'';
}
function refinement(i){
 return (Number(i.upgrade)>0?' +'+i.upgrade:'')+(Number(i.misses)>0?' · 连败 '+i.misses:'');
}
function order(rows){
 const lines=[],summary=[];
 let total=0n,rare=false;
 for(const r of rows){
  if(r.qty===0)continue;
  if(!valid(r.qty)||r.qty>r.max)return null;
  const {id,slot,qty,price}=r;
  lines.push(id?{id,slot,qty,price}:{slot,qty,price});
  total+=BigInt(qty)*BigInt(price);
  summary.push((r.rare?'★':'')+r.name+refinement(r)+' ×'+qty+'（格 '+(slot+1)+'）');
  rare||=!!r.rare||Number(r.upgrade)>0||Number(r.misses)>0;
 }
 return {lines,price:String(total),rare,summary:summary.join('、')};
}
function available(npc,now){
 return !!(npc?.near&&npc.quote&&npc.expires>now);
}
// Keep the quote that the player actually reviewed. A background event
// rotating a token cannot renew an open draft or a rare-sale confirmation.
function displayedOffer(old,next,active){
 if(!active||!old?.near||!next?.near||old.npc!==next.npc)return next;
 return old;
}
class RemakeEconomy {
 constructor(game,ui){
  this.game=game;this.ui=ui;this.nextPaint=0;
  const {make,button,line}=ui;
  const amount=(id,name,max)=>{
   const input=make('input',id);
   input.type='number';input.min=1;input.value=1;
   if(max)input.max=max;
   input.setAttribute('aria-label',name);
   input.oninput=()=>this.paint();
   return input;
  };
  const grant=key=>button('grant-'+key,'',()=>game.net.game('grant',{target:key}));
  const action=(key,title)=>button('item-'+key,title,()=>this.itemAction(key));
  const service=key=>{
   const tab=button(key+'-open',services[key],()=>this.visit(key,true));
   tab.disabled=false;
   return tab;
  };
  const section=key=>{
   const body=make('div','economy-'+key);
   body.append(line(make('strong',key+'-location'),button(key+'-approach','靠近',()=>this.approach(key))),
    make('small',key+'-quote'));
   return body;
  };
  const trade=key=>line(make('b',key+'-total'),button(key+'-clear','清空',()=>this.resetDraft(key)),
   button(key+'-submit',key==='buy'?'购买':'出售',()=>this.submit(key)));
  const bank=(key,title)=>button('bank-'+key,title,()=>this.bank(key));
  this.toggle=button('economy-toggle','物品与商店',()=>this.open(this.panel.hidden));
  this.toggle.setAttribute('aria-controls','economy-panel');
  this.panel=make('div','economy-panel');
  const capacity=game.panel.querySelector('#game-capacity');
  const header=line(capacity,this.toggle);
  header.id='economy-header';
  const bag=game.panel.querySelector('#game-bag');
  bag.before(header);
  const shop=section('shop'),storage=section('storage');
  const confirm=make('div','rare-sale');
  confirm.append(make('strong','','确认出售稀有或强化物品？'),make('p','sale-details'),
   line(button('sell-cancel','取消',()=>this.cancel()),button('sell-confirm','确认出售',()=>this.submit('sell',true))));
  this.shelf=make('select','shop-tier');
  this.shelf.setAttribute('aria-label','商店等级与补给');
  for(const [i,label] of ['全部货位','补给与宠物','装备 Lv.1–20','装备 Lv.21–50','装备 Lv.51–100','装备 Lv.101–150','装备 Lv.151–200'].entries()){
   this.shelf.add(new Option(label,String(i)));
  }
  this.shelf.onchange=()=>this.filterShop();
  this.workshop=new collection.Workshop(game,ui,shop);
  shop.append(make('b','','购买 · 货位 / 单价 / 数量'),this.shelf,make('div','shop-buy'),trade('buy'),
   make('b','','出售 · 背包格 / 单价 / 数量'),make('div','shop-sell'),trade('sell'),confirm);
  storage.append(line(make('strong','vault-capacity'),action('deposit','存入选中物品')),
   make('ul','vault-list'),line('数量',amount('vault-amount','取出数量'),action('withdraw','取出物品')),
   make('strong','bank-balance'),line(amount('bank-amount','存取金币'),bank('in','存金币'),bank('out','取金币')));
  this.panel.append(line(grant('equipment'),grant('supplies')),make('div','gear-list'),make('small','gear-effective'),
   line(make('strong','item-name'),action('sort','整理')),make('small','item-description'),
   line('数量',amount('item-amount','物品数量'),'目标格',amount('item-slot','目标格',80)),
   line(action('split','拆分'),action('merge','合堆'),action('move','移动'),action('equip','装备'),action('use','使用')),
   line(service('shop'),service('storage')),shop,storage,make('div','economy-status'));
  bag.after(this.panel);
 }
 clear(){
  const {el}=this.ui;
  this.workshop.clear();
  this.data=this.selection=this.stored=this.service=this.version=null;
  this.open(false);
  for(const id of ['gear-list','gear-effective','vault-list','shop-buy','shop-sell','item-name','item-description',
   'grant-equipment','grant-supplies','economy-status','bank-balance','vault-capacity','shop-location','storage-location','shop-quote','storage-quote','buy-total','sell-total']){
   el(id).replaceChildren();
  }
  for(const id of ['item-amount','item-slot','bank-amount','vault-amount'])el(id).value=1;
  this.shelf.value='0';
  this.toggle.hidden=true;
 }
 open(show){
  this.panel.hidden=!show;
  this.toggle.setAttribute('aria-expanded',String(show));
  this.toggle.textContent=show?'收起物品':'物品与商店';
  if(!show){
   this.service=null;this.cancel();this.workshop.panel.open=false;
   for(const input of this.panel.querySelectorAll('#shop-buy input,#shop-sell input'))input.value='';
  }
  else{
   this.paint();
   this.toggle.closest('#battle-panel').scrollTop=this.toggle.parentElement.offsetTop;
  }
 }
 cancel(){
  this.pending=null;
  this.ui.el('rare-sale').hidden=true;
  this.ui.el('sale-details').textContent='';
 }
 visit(key,selectOnly){
  if(!this.data?.[key])return;
  if(this.service!==key)this.cancel();
  this.service=null;
  this.sync(this.game.w);
  this.service=key;
  if(this.panel.hidden)this.open(true);
  this.paint();
  if(!selectOnly&&!this.data[key].near)this.approach(key);
  this.ui.el('economy-'+key).scrollIntoView({block:'nearest'});
 }
 approach(key){
  const npc=this.data[key];
  if(npc.map===this.game.w.map)this.game.approach(npc);
  else this.game.world.move('navigate',{destination:npc.map});
 }
 queue(ctx,camera,project,label,hits){
  if(!this.data)return;
  const now=Date.now();
  if(!this.panel.hidden&&now>=this.nextPaint){this.paint();this.nextPaint=now+1000}
  for(const key in services){
   const n=this.data[key];
   if(!n||n.map!==this.game.w.map)continue;
   const pos=project(n.cell),x=pos.x-camera.x,y=pos.y-camera.y;
   root.WorldScene.diamond(ctx,camera,{x:n.cell[0],y:n.cell[1]},'#79e7bc66','#adf3c8');
   label(ctx,services[key],x,y-18,'#bdffd9');
   hits.push({action:'npc',id:key,x:x-22,y:y-36,w:44,h:46});
  }
 }
 sync(w){
  const e=w.game.economy,old=this.data;
  if(!e)return;
  this.toggle.hidden=false;
  this.data={...e};
  this.workshop.show();
  if(old&&this.version===w.game.version&&old.version===e.version){
   for(const key in services)this.data[key]=displayedOffer(old[key],e[key],this.service===key);
   if(old.shop?.quote!==this.data.shop?.quote){
    this.cancel();
    this.catalog('buy',this.data.shop?.lines||[]);
    this.catalog('sell',(w.game.bag||[]).filter(i=>e.items[i.kind].sell!=='0'&&!(i.bound&&e.items[i.kind].bound_no_sale)));
   }
   return;
  }
  this.version=w.game.version;
  const {el,button,make,line}=this.ui;
  this.cancel();
  const bag=w.game.bag||[],vault=e.vault||[];
  if(!bag.some(i=>i.id===this.selection))this.selection=null;
  if(!vault.some(i=>i.id===this.stored))this.stored=null;
  const list=(id,items,selection)=>{
   const rows=[...items].sort(bySlot).map(i=>{
    const li=make('li'),name=e.items[i.kind].name;
    Object.assign(li.dataset,{id:i.id,kind:i.kind,slot:i.slot,qty:i.qty,upgrade:i.upgrade||0,misses:i.misses||0});
    const b=make('button','','格 '+(i.slot+1)+'　'+name+detail(i)+' ×'+i.qty+(i.bound?' · 绑定':''));
    b.onclick=()=>{
     this[selection]=i.id;
     el(selection==='stored'?'vault-amount':'item-amount').value=1;
     if(this.panel.hidden)this.open(true);
     this.paint();
    };
    li.append(b);
    return li;
   });
   el(id).replaceChildren(...rows);
  };
  list('game-bag',bag,'selection');list('vault-list',vault,'stored');
  const gear=el('gear-list');
  gear.replaceChildren();
  for(const [key,title] of Object.entries(parts)){
   const i=e.gear?.[key];
   const row=line(make('span','',title+' · '+(i?e.items[i.kind].name+detail(i)+(i.bound?' · 绑定':''):'未装备')));
   if(i){
    row.dataset.kind=i.kind;row.dataset.id=i.id;
    row.append(button('unequip-'+key,'卸下',()=>this.game.net.game('unequip',{target:i.id})));
   }
   gear.append(row);
  }
  const s=e.effective;
  el('gear-effective').textContent='含装备　力 '+s.str+'　敏 '+s.dex+'　准 '+s.aim+'　幸 '+s.luck+(e.sets||[]).map(x=>' · '+x.name+'套装').join('');
  el('bank-balance').textContent='存款 '+e.bank+' GP · 其中绑定 '+(e.bound_bank||0)+' GP，存取优先转移绑定金币';
  el('vault-capacity').textContent='仓库 '+vault.length+' / 80';
  this.catalog('buy',this.data.shop?.lines||[]);
  this.catalog('sell',bag.filter(i=>e.items[i.kind].sell!=='0'&&!(i.bound&&e.items[i.kind].bound_no_sale)));
 }
 catalog(key,items){
  const {el,make,line}=this.ui;
  const rows=[...items].sort(bySlot).map(i=>{
   const def=this.data.items[i.kind],price=key==='buy'?i.price:def.sell;
   const input=make('input');
   input.type='number';input.min=0;input.placeholder='0';
   input.max=key==='sell'?i.qty:999;
   Object.assign(input.dataset,{kind:i.kind,slot:i.slot,price});
   if(i.id)Object.assign(input.dataset,{id:i.id,upgrade:i.upgrade||0,misses:i.misses||0});
   const wear=def.part?' Lv.'+def.level+(def.template!=null?' · '+['迪特','简','芬莉','波伊'][Number(def.template)]:''):'';
   const text=(i.slot+1)+' · '+(def.rare?'★':'')+def.name+refinement(i)+wear+(i.id?' ×'+i.qty:'')+' · '+price+' GP'+(i.bound?' · 售得绑定金币':'');
   input.setAttribute('aria-label',text);
   input.oninput=()=>{this.cancel();this.paint()};
   const row=line(make('span','',text),input);
   row.title=def.description||'';
   row.dataset.tier=String(def.part?2+[20,50,100,150,200].findIndex(l=>def.level<=l):1);
   return row;
  });
  el('shop-'+key).replaceChildren(...rows);
  if(key==='buy')this.filterShop();
 }
 filterShop(){
  // Never hide a draft amount from the buyer.
  const tier=this.shelf.value;
  for(const row of this.ui.el('shop-buy').children){
   const input=row.querySelector('input');
   row.hidden=tier!=='0'&&row.dataset.tier!==tier&&!input.value&&!input.validity.badInput;
  }
 }
 draft(key){
  return order([...this.ui.el('shop-'+key).querySelectorAll('input')].map(input=>{
   const {kind,id,slot,price,upgrade,misses}=input.dataset;
   const {rare,name}=this.data.items[kind];
   const qty=input.validity.badInput?NaN:Number(input.value);
   return {id,upgrade,misses,slot:Number(slot),price,qty,max:Number(input.max||Number.MAX_SAFE_INTEGER),rare,name};
  }));
 }
 resetDraft(key){
  for(const input of this.ui.el('shop-'+key).querySelectorAll('input'))input.value='';
  if(key==='buy')this.filterShop();
  this.cancel();this.paint();
 }
 ready(key){
  return !this.game.net.gameOp?.id&&available(this.data[key],Date.now()+this.game.clockOffset);
 }
 submit(key,confirmed=false){
  const draft=this.draft(key);
  if(!draft?.lines.length||!this.ready('shop'))return this.paint();
  const {npc,quote}=this.data.shop;
  const fields={npc,quote,price:draft.price,lines:draft.lines};
  if(key==='sell'&&draft.rare){
   const signature=JSON.stringify(fields);
   if(!confirmed||signature!==this.pending){
    this.pending=signature;
    this.ui.el('sale-details').textContent=draft.summary+'，共收 '+draft.price+' GP';
    this.ui.el('rare-sale').hidden=false;
    this.ui.el('sell-confirm').focus();
    return;
   }
   fields.confirm=true;
  }else if(confirmed)return this.cancel();
  this.resetDraft(key);
  this.game.net.game(key,fields);
 }
 bank(key){
  const amount=this.ui.el('bank-amount').valueAsNumber;
  if(!valid(amount)||!this.ready('storage'))return;
  const {npc,quote}=this.data.storage;
  this.game.net.game('bank_'+key,{npc,quote,amount});
 }
 itemAction(key){
  const {el}=this.ui;
  const target=key==='withdraw'?this.stored:this.selection;
  if(key==='sort')return this.game.net.game(key);
  if(!target)return;
  const fields={target};
  if(['move','split','merge'].includes(key))fields.slot=el('item-slot').valueAsNumber-1;
  if(['deposit','withdraw'].includes(key)){
   if(!this.ready('storage'))return;
   const {npc,quote}=this.data.storage;
   Object.assign(fields,{npc,quote});
  }
  if(['split','merge','deposit','withdraw'].includes(key))fields.amount=el(key==='withdraw'?'vault-amount':'item-amount').valueAsNumber;
  this.game.net.game(key,fields);
 }
 paint(){
  if(!this.data||this.panel.hidden)return;
  const {el,set}=this.ui,{game:g,player}=this.game.w,e=this.data;
  const op=this.game.net.gameOp,busy=!!op?.id;
  this.workshop.show();
  const disable=(id,blocked=false)=>{el(id).disabled=busy||blocked};
  for(const [key,name] of [['equipment','装备'],['supplies','药水和回城卷']]){
   const taken=!!g.grants?.[key];
   set(el('grant-'+key),taken?name+'已领':'领取'+name);
   disable('grant-'+key,taken);
  }
  for(const b of el('gear-list').querySelectorAll('button'))b.disabled=busy;
  for(const [id,target] of [['game-bag',this.selection],['vault-list',this.stored]]){
   for(const li of el(id).children)li.firstChild.setAttribute('aria-pressed',String(li.dataset.id===target));
  }
  const selected=g.bag?.find(i=>i.id===this.selection);
  const def=selected&&e.items[selected.kind];
  set(el('item-name'),selected?'格 '+(selected.slot+1)+' · '+def.name+detail(selected):'先选择背包物品');
  set(el('item-description'),def?[def.description,appearanceText(def,selected.kind),def.level?'Lv.'+def.level:'',def.limit>1?'堆叠上限 '+def.limit:''].filter(Boolean).join(' · '):'移动整格物品，拆分或合堆时填写数量。');
  const amount=el('item-amount').valueAsNumber,slot=el('item-slot').valueAsNumber;
  const destination=!selected||!valid(slot)||slot>80||slot===selected.slot+1;
  disable('item-sort');disable('item-move',destination);
  disable('item-split',destination||!valid(amount)||amount>=selected.qty);
  disable('item-merge',destination||!valid(amount)||amount>selected.qty);
  disable('item-equip',!def?.part);disable('item-use',!def?.usable);
  set(el('item-use'),selected?.kind===431?'回城':'使用');
  set(el('economy-status'),player.gold+' GP · 其中绑定 '+(e.bound_gold||0)+' GP · '+(op?.note||'请核对数量后操作'));
  for(const key in services){
   const n=e[key],active=key===this.service;
   el(key+'-open').setAttribute('aria-pressed',String(active));
   el('economy-'+key).hidden=!active;
   el(key+'-open').disabled=!n;
   if(!n||!active)continue;
   const seconds=Math.ceil((n.expires-Date.now()-this.game.clockOffset)/1000);
   set(el(key+'-location'),n.name+' · '+n.map+' ('+n.cell+')');
   const same=n.map===this.game.w.map;
   set(el(key+'-approach'),same?'靠近':'前往 '+n.map);
   el(key+'-approach').disabled=!!n.near&&seconds>0;
   set(el(key+'-quote'),!n.near?'请靠近至 NPC 3 格内':seconds>0&&n.quote?'报价有效 · 剩余 '+seconds+' 秒':'报价过期，点击上方'+services[key]+'重新查看');
  }
  if(this.service==='shop'){
   for(const key of ['buy','sell']){
    const draft=this.draft(key);
    set(el(key+'-total'),draft?draft.price+' GP'+(key==='buy'&&BigInt(draft.price)>BigInt(player.gold)-BigInt(e.bound_gold||0)?' · 用到绑定金币，整单绑定':''):'核对数量');
    disable(key+'-submit',!draft?.lines.length||!this.ready('shop'));
   }
   if(!this.ready('shop'))this.cancel();
  }else if(this.service==='storage'){
   const ready=this.ready('storage'),coins=el('bank-amount').valueAsNumber;
   const stored=e.vault?.find(i=>i.id===this.stored),qty=el('vault-amount').valueAsNumber;
   disable('item-deposit',!ready||!selected||!valid(amount)||amount>selected.qty);
   disable('item-withdraw',!ready||!stored||!valid(qty)||qty>stored.qty);
   for(const id of ['bank-in','bank-out'])disable(id,!ready||!valid(coins)||coins>4294967295);
  }
 }
}
if(typeof module==='object'&&module.exports)module.exports={RemakeEconomy,order,available,displayedOffer,appearanceText};
else root.RemakeEconomy=RemakeEconomy;
})(globalThis);
