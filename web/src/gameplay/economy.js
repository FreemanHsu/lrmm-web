/* Economy controls for the private inventory and NPC service windows. The server owns item identities,
   prices and inventory changes. Drafts never update the displayed balance. */
(function(root){
'use strict';
const services={shop:'商店',storage:'仓库'};
const collection=typeof module==='object'&&module.exports?require('./collection.js'):root.RemakeCollection;
const {parts,detail}=collection;
const gp=value=>BigInt(value||0).toLocaleString('en-US');
const bySlot=(a,b)=>a.slot-b.slot;
const valid=n=>Number.isSafeInteger(n)&&n>0;
const canMerge=(def,qty,amount)=>def?.limit>1&&valid(amount)&&amount<=qty;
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
   const tab=button(key+'-open','寻找'+services[key],()=>game.npcs.locate(key));
   tab.disabled=false;
   return tab;
  };
  const section=key=>{
   const body=make('div','economy-'+key);
   body.hidden=true;
   body.append(line(make('strong',key+'-location'),button(key+'-approach','靠近',()=>this.approach(key))),
    make('small',key+'-quote'));
   return body;
  };
  const trade=key=>{
   const page=make('div',key+'-page');
   page.append(make('div','shop-'+key),make('div',key+'-cart'),make('b',key+'-total'),
    button(key+'-clear','清空',()=>this.resetDraft(key)),
    button(key+'-submit',key==='buy'?'购买':'出售',()=>this.submit(key)));
   return page;
  };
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
  shop.append(this.shelf,trade('buy'),trade('sell'),make('output','merchant-gold'),
   button('shop-cancel','取消',()=>game.npcs.end()),confirm);
  const tab=(id,text,pets)=>button('vault-'+id,text,()=>{
   this.vaultPets=pets;this.vaultStamp=null;this.paint();
  });
  storage.append(tab('items','物品',false),tab('pets','宠物',true),
   tab('bag-items','物品',false),tab('bag-pets','宠物',true),
   make('div','vault-left'),make('div','vault-right'),make('strong','bank-balance'),make('strong','vault-gold'),
   line(amount('bank-amount','存取金币'),bank('in','存金币'),bank('out','取金币')),
   make('small','vault-capacity'),button('vault-done','确定',()=>game.npcs.end()));
  this.quantity=make('dialog','npc-quantity');this.quantity.className='window-review';
  const input=this.quantityInput=amount('npc-quantity-input','数量');
  input.oninput=()=>{ui.el('npc-quantity-accept').disabled=!input.validity.valid||!valid(input.valueAsNumber)};
  input.required=true;
  this.quantity.append(make('strong','npc-quantity-name'),line('数量',input),
   button('npc-quantity-cancel','取消',()=>this.cancelAmount()),
   button('npc-quantity-accept','确定',()=>this.acceptAmount()));
  this.quantity.oncancel=e=>{e.preventDefault();this.cancelAmount()};
  this.quantity.onkeydown=e=>{
   e.stopPropagation();
   if(!e.isComposing&&e.key==='Enter'&&e.target===input){e.preventDefault();this.acceptAmount()}
  };
  game.panel.append(this.quantity);
  this.panel.append(line(grant('equipment'),grant('supplies')),make('div','gear-list'),make('small','gear-effective'),
   line(make('strong','item-name'),action('sort','整理')),make('small','item-description'),
   line('数量',amount('item-amount','物品数量'),'目标格',amount('item-slot','目标格',80)),
   line(action('split','拆分'),action('merge','合堆'),action('move','移动'),action('equip','装备'),action('use','使用')),
   line(service('shop'),service('storage')),shop,storage,make('div','economy-status'));
  bag.after(this.panel);
 }
 clear(){
  const {el}=this.ui;
  this.cancelAmount();this.vaultStamp=null;
  this.workshop.clear();
  this.data=this.selection=this.service=this.version=null;
  this.open(false);
  for(const id of ['gear-list','gear-effective','vault-left','vault-right','buy-cart','sell-cart','merchant-gold','vault-gold','shop-buy','shop-sell','item-name','item-description',
   'grant-equipment','grant-supplies','economy-status','bank-balance','vault-capacity','shop-location','storage-location','shop-quote','storage-quote','buy-total','sell-total']){
   el(id).replaceChildren();
  }
  for(const id of ['item-amount','item-slot','bank-amount'])el(id).value=1;
  this.shelf.value='0';
  this.toggle.hidden=true;
 }
 open(show){
  this.panel.hidden=!show;
  this.toggle.setAttribute('aria-expanded',String(show));
  this.toggle.textContent=show?'收起物品':'物品与商店';
  if(show){
   this.paint();
   this.toggle.closest('#battle-panel').scrollTop=this.toggle.parentElement.offsetTop;
  }
 }
 cancel(){
  this.pending=null;
  this.ui.el('rare-sale').hidden=true;
  this.ui.el('sale-details').textContent='';
 }
 visit(key,branch){
  const {game,ui:{el}}=this,c=game.net.contact;
  if(!c||c.target!==key||c.branch!==branch||!this.data?.[key])return;
  this.cancel();this.cancelAmount();this.service=null;
  this.sync(game.w);
  this.service=key;this.branch=branch;
  if(key==='storage')el('bank-amount').value=1;
  this.vaultPets=false;this.vaultStamp=null;
  const shop=el('window-shop');
  shop.dataset.branch=branch;
  for(const page of ['buy','sell']){
   el(page+'-page').hidden=branch!==page;
   for(const input of el('shop-'+page).querySelectorAll('input'))input.value='';
  }
  this.shelf.hidden=branch!=='buy';
  this.workshop.clear();
  this.workshop.panel.hidden=branch!=='workshop';
  this.workshop.panel.open=branch==='workshop';
  this.paint();
 }
 approach(key){
  if(key!==this.service)return;
  const n=this.data[key];
  if(n.near)return this.game.npcs.talk(this.game.npcs.person);
  const point=this.game.npcs.person?.services.find(s=>s.key===key)?.point;
  if(point)this.game.approach({cell:point});
 }
 queue(){
  const now=Date.now();
  if(now<this.nextPaint)return;
  this.nextPaint=now+500;
  this.game.npcs.sync();
  if(this.service||!this.panel.hidden)this.paint();
 }
 cancelAmount(){
  this.amountAction=null;
  const desk=this.game.npcs?.desk;
  if(desk?.modal===this.quantity)desk.modal=null;
  if(this.quantity.open)this.quantity.close();
 }
 ask(name,max,current,apply){
  const {game,quantityInput:input}=this,desk=game.npcs.desk;
  if(!desk.session||desk.modal||game.net.gameOp?.id||!valid(max))return;
  this.amountAction={apply,version:this.version,revision:game.net.contact?.revision};
  this.ui.set(this.ui.el('npc-quantity-name'),name);
  input.max=max;input.value=current||1;input.oninput();
  desk.end();game.world.press=null;desk.modal=this.quantity;
  this.quantity.showModal();input.select();
 }
 acceptAmount(){
  const action=this.amountAction,input=this.quantityInput;
  if(!action||!input.validity.valid||!valid(input.valueAsNumber))return;
  this.cancelAmount();
  if(this.version===action.version&&this.game.net.contact?.revision===action.revision&&!this.game.net.gameOp?.id)
   action.apply(input.valueAsNumber);
 }
 sync(w){
  const e=w.game.economy,old=this.data;
  if(!e)return;
  this.toggle.hidden=false;
  this.data={...e};
  this.workshop.show();
  if(old&&this.version===w.game.version&&old.version===e.version){
   for(const key in services)this.data[key]=displayedOffer(old[key],e[key],this.service===key);
   // Arrival issues a quote for a shelf already shown. Keep the draft only
   // if its NPC, inventory revision and exact shelf are unchanged.
   const next=this.data.shop;
   if(old.shop?.quote!==next?.quote)this.cancel();
   if(old.shop?.npc!==next?.npc||JSON.stringify(old.shop?.lines)!==JSON.stringify(next?.lines)){
    this.cancelAmount();this.cancel();
    this.catalog('buy',next?.lines||[]);
    this.catalog('sell',(w.game.bag||[]).filter(i=>e.items[i.kind].sell!=='0'&&!(i.bound&&e.items[i.kind].bound_no_sale)));
    if(this.service==='shop')this.game.npcs.tell('货品已更新，请重新核对清单。');
   }
   return;
  }
  this.cancelAmount();
  this.version=w.game.version;
  const {el,button,make,line}=this.ui;
  this.cancel();
  const bag=w.game.bag||[];
  if(!bag.some(i=>i.id===this.selection))this.selection=null;
  const list=(id,items,selection)=>{
   const rows=[...items].sort(bySlot).map(i=>{
    const li=make('li'),name=e.items[i.kind].name;
    Object.assign(li.dataset,{id:i.id,kind:i.kind,slot:i.slot,qty:i.qty,upgrade:i.upgrade||0,misses:i.misses||0});
    const b=make('button','','格 '+(i.slot+1)+'　'+name+detail(i)+' ×'+i.qty+(i.bound?' · 绑定':''));
    b.onclick=()=>{
     this[selection]=i.id;
     el('item-amount').value=1;
     if(this.panel.hidden)this.open(true);
     this.paint();
    };
    li.append(b);
    return li;
   });
   el(id).replaceChildren(...rows);
  };
  list('game-bag',bag,'selection');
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
   input.hidden=true;
   const cell=this.tile(i,text,()=>{
    this.ask(def.name+' · '+price+' GP',Number(input.max),input.value,qty=>{
     if(!input.isConnected)return;
     input.value=qty;input.oninput();
    });
   });
   cell.oncontextmenu=e=>{e.preventDefault();this.game.npcs.tell(text+' '+(def.description||''))};
   const row=make('div');row.append(cell,input);
   row.dataset.tier=String(def.part?2+[20,50,100,150,200].findIndex(l=>def.level<=l):1);
   return row;
  });
  el('shop-'+key).replaceChildren(...rows);
  this[key+'Rows']=rows.map(r=>r.lastChild);
  this[key+'Stamp']=null;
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
  return order((this[key+'Rows']||[]).filter(input=>input.value||input.validity.badInput).map(input=>{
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
  return this.service===key&&this.game.npcs.authorized(key,this.branch)&&!this.game.net.gameOp?.id&&available(this.data[key],Date.now()+this.game.clockOffset);
 }
 submit(key,confirmed=false){
  const draft=this.draft(key);
  if(key!==this.branch||!draft?.lines.length||!this.ready('shop'))return this.paint();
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
 transfer(action,target,amount){
  if(!this.ready('storage')||!valid(amount)||!['deposit','withdraw'].includes(action))return;
  const {npc,quote}=this.data.storage;
  this.game.net.game(action,{target,npc,quote,amount});
 }
 bank(key){
  const amount=this.ui.el('bank-amount').valueAsNumber;
  if(!valid(amount)||!this.ready('storage'))return;
  const {npc,quote}=this.data.storage;
  this.game.net.game('bank_'+key,{npc,quote,amount});
 }
 itemAction(key){
  const {el}=this.ui;
  const target=this.selection;
  if(key==='sort')return this.game.net.game(key);
  if(!target)return;
  const fields={target};
  if(['move','split','merge'].includes(key))fields.slot=el('item-slot').valueAsNumber-1;
  if(['split','merge'].includes(key))fields.amount=el('item-amount').valueAsNumber;
  this.game.net.game(key,fields);
 }
 paint(){
  if(!this.data||this.panel.hidden&&!this.service)return;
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
  for(const li of el('game-bag').children)li.firstChild.setAttribute('aria-pressed',String(li.dataset.id===this.selection));
  const selected=g.bag?.find(i=>i.id===this.selection);
  const def=selected&&e.items[selected.kind];
  set(el('item-name'),selected?'格 '+(selected.slot+1)+' · '+def.name+detail(selected):'先选择背包物品');
  set(el('item-description'),def?[def.description,appearanceText(def,selected.kind),def.level?'Lv.'+def.level:'',def.limit>1?'堆叠上限 '+def.limit:''].filter(Boolean).join(' · '):'移动整格物品，拆分或合堆时填写数量。');
  const amount=el('item-amount').valueAsNumber,slot=el('item-slot').valueAsNumber;
  const destination=!selected||!valid(slot)||slot>80||slot===selected.slot+1;
  disable('item-sort');disable('item-move',destination);
  disable('item-split',destination||!valid(amount)||amount>=selected.qty);
  disable('item-merge',destination||!canMerge(def,selected.qty,amount));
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
   const far=!n.near;
   set(el(key+'-location'),n.name+' · '+n.map+' ('+n.cell+')');
   const approach=el(key+'-approach');
   approach.hidden=!far&&seconds>0;
   set(approach,far?'走近':'重新交谈');
   set(el(key+'-quote'),far?'请先走近并停稳':seconds>0?'余 '+seconds+' 秒':'报价过期');
  }
  if(this.service==='shop'){
   set(el('merchant-gold'),gp(player.gold));
   if(this.branch!=='workshop'){
    const key=this.branch,draft=this.draft(key);
    this.cart(key,draft);
    const bound=key==='buy'&&draft&&BigInt(draft.price)>BigInt(player.gold)-BigInt(e.bound_gold||0);
    set(el(key+'-total'),draft?(bound?'整单绑定 ':'')+gp(draft.price):'核对数量');
    disable(key+'-submit',!draft?.lines.length||!this.ready('shop'));
   }
   if(!this.ready('shop'))this.cancel();
  }else if(this.service==='storage'){
   this.vault(g,e,player);
   const ready=this.ready('storage'),coins=el('bank-amount').valueAsNumber;
   for(const id of ['bank-in','bank-out'])disable(id,!ready||!valid(coins)||coins>4294967295);
  }
 }
 tile(item,label,action,count){
  const {make}=this.ui;
  const b=make('button'),icon=make('span');
  b.type='button';b.title=label;b.setAttribute('aria-label',label);
  Object.assign(b.dataset,{kind:item.kind,slot:item.slot});
  if(item.id)b.dataset.id=item.id;
  if(item.qty)b.dataset.qty=item.qty;
  icon.className='item-icon';icon.dataset.kind=item.kind;
  b.append(icon);
  if(count>1)b.append(make('small','',String(count)));
  b.onclick=action;return b;
 }
 cart(key,draft){
  const stamp=JSON.stringify(draft?.lines||[]);
  if(this[key+'Stamp']===stamp)return;
  this[key+'Stamp']=stamp;
  const cells=this[key+'Rows'].filter(n=>n.valueAsNumber>0).map(input=>{
   const {kind,slot}=input.dataset,label=this.data.items[kind].name;
   return this.tile({kind,slot},'移除 '+label+' ×'+input.value,()=>{
    input.value='';input.oninput();this.filterShop();
   },input.valueAsNumber);
  });
  this.ui.el(key+'-cart').replaceChildren(...cells);
 }
 vault(g,e,player){
  const {set,el}=this.ui,pets=this.vaultPets,ready=this.ready('storage');
  const stamp=[this.version,pets,ready].join('/');
  if(this.vaultStamp===stamp)return;
  this.vaultStamp=stamp;
  const rows=pets?g.pets.list.filter(p=>p.place==='vault'):e.vault||[];
  const bag=pets?g.pets.list.filter(p=>p.place==='pocket'):g.bag||[];
  set(el('vault-capacity'),(pets?'宠物':'物品')+' '+rows.length+'/80');
  set(el('vault-gold'),gp(player.gold));set(el('bank-balance'),gp(e.bank));
  el('bank-balance').title='存款中绑定 '+e.bound_bank+' GP，存取优先转移绑定金币';
  el('vault-gold').title='随身绑定 '+e.bound_gold+' GP';
  for(const id of ['items','bag-items','pets','bag-pets'])
   el('vault-'+id).setAttribute('aria-pressed',String(id.endsWith('pets')===pets));
  for(const [id,items,action] of [['vault-left',rows,'withdraw'],['vault-right',bag,'deposit']]){
   const cells=Array.from({length:Math.max(20,...items.map(i=>i.slot+1))},()=>this.ui.make('span'));
   for(const i of items){
    const name=pets?this.game.pets.name(i.kind)+' Lv.'+i.level:e.items[i.kind].name;
    const text=(action==='deposit'?'存入':'取出')+name+(pets?collection.timedDetail(i.gear||{}):collection.timedDetail(i)+' ×'+i.qty);
    const b=cells[i.slot]=this.tile(i,text,()=>{
     if(!this.ready('storage'))return;
     if(pets){
      const place=action==='deposit'?'vault':'pocket',to=place==='vault'?rows:bag;
      let slot=0;
      while(to.some(other=>other.slot===slot))slot++;
      if(slot>=(place==='vault'?80:20))return this.game.npcs.tell('目标已满，请先腾出空间。');
      this.game.net.game('pet_'+place,{target:i.id,slot});
     }else this.ask(text,i.qty,1,amount=>{
      this.transfer(action,i.id,amount);
     });
    },i.qty);
    if(pets){
     const k=i.kind+4,icon=b.firstChild;
     icon.className='vault-pet';icon.style.backgroundPosition=(-k%32*32)+'px '+(-Math.floor(k/32)*32)+'px';
    }
    b.disabled=!ready;
   }
   el(id).replaceChildren(...cells);
  }
 }
}
if(typeof module==='object'&&module.exports)module.exports={RemakeEconomy,order,available,displayedOffer,appearanceText,canMerge};
else root.RemakeEconomy=RemakeEconomy;
})(globalThis);
