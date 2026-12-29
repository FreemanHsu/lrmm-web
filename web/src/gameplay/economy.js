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
const dyes={806:'靛蓝',807:'棕色',808:'橄榄绿'};
const dyesByColor={8569:'靛蓝',23017:'棕色',22176:'橄榄绿'};
const oldPotions=[8344,8345,4338,4339];
const defaultHome={map:'057',cell:[91,110]};
const homeText=(home=defaultHome)=>home.map+'（'+home.cell.join(',')+'）';
const needsTarget=(i,def)=>!!def?.medicine||i?.kind===8115;
const isExpired=(i,now)=>i?.kind===8178&&valid(i.expires_at)&&i.expires_at<=now;
const readyIn=(e,kind,now)=>Math.max(0,Math.ceil((e.medicine_ready?.[kind]||0)-now));
const stockName=(i,d)=>d.name+(d.medicine||oldPotions.includes(i.kind)||[431,8593,434,8115].includes(i.kind)?' #'+i.kind:'');
const itemText={
 170:'放在背包，向莫纳斯支付 500 GP 传送。保留戒指。背包或仓库已有时，额外的戒指需手动拾取',
 8178:'拾取后 24 小时内，可在卡勒尼、试炼场哨兵和悬浮石处出示。须放在背包里，入库和离线仍计时。',
 3316:'本服体验 · 在合成助手处用 T 窗选择。仅首试，成功率 ×1.3，至多 100%。失败也耗书。',
 8115:'解除口袋宠物的石化，补满 HP 和 MP。使用绑定卷轴，宠物也将绑定。',
 431:'固定返回 057（91,110），不随复活位置改变。'
};
function ticketText(i,now){
 if(i?.kind!==8178||!valid(i.expires_at))return '';
 const end=new Date(i.expires_at).toLocaleString('zh-CN',{hour12:false});
 const seconds=Math.ceil((i.expires_at-now)/1000);
 if(seconds<=0)return '已过期 · '+end;
 const time=[Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60].map(n=>String(n).padStart(2,'0')).join(':');
 return '剩余 '+time+' · '+end+' 到期';
}
function supplyText(i,d,home){
 if(i.kind===8593)return '返回复活位置 '+homeText(home)+'，同村也可返回。';
 const m=d.medicine;
 if(m)return '主人或出战宠 · '+m.stat.toUpperCase()+' +'+m.amount+' · '+(m.delay_ms?'同号共用间隔 '+m.delay_ms+' 毫秒':'无冷却');
 if(d.dye_color)return '主人发色 → '+dyes[i.kind]+' · 同色仍消耗一瓶';
 return itemText[i.kind]||d.description||'';
}
function itemInfo(i,d,now,home){
 const resale=d.sell!=='0'&&!(i.bound&&d.bound_no_sale)?'回收 '+d.sell+' GP':'不可出售';
 const attributes=d.stats?.map((n,k)=>n?['力量','敏捷','准确','幸运','HP','MP'][k]+' +'+n:'').filter(Boolean).join('　');
 const text=supplyText(i,d,home);
 return [text,d.medicine?'满值确认后仍消耗':'',attributes&&!text.includes(attributes)?'基础 '+attributes:'',appearanceText(d,i.kind),
  d.level?'Lv.'+d.level:'',d.limit>1?'堆叠上限 '+d.limit:'',ticketText(i,now),resale,
  i.bound?'绑定':d.no_trade?'禁止交易':''].filter(Boolean).join(' · ');
}
// Personal targets come only from the private roster. Slot numbers are labels,
// never identities. A selected pet disappearing must not redirect to the hero.
function targets(w,i){
 const {game:g,player}=w,d=g.economy.items[i.kind];
 const rows=[];
 if(d.medicine){
  const stat=d.medicine.stat;
  const add=(id,name,actor,cap,slot)=>{
   const value=actor['effective_'+stat]??actor[stat],max=cap['effective_max_'+stat]??cap['max_'+stat];
   rows.push({id,slot,name,kind:actor.kind,full:value>=max,text:name+' · '+stat.toUpperCase()+' '+value+'/'+max});
  };
  add('hero','主人',player.stats,g,-1);
  for(const p of (g.pets?.list||[]).filter(p=>p.place==='team'&&!p.petrified&&(p.effective_hp??p.hp)>0).sort(bySlot)){
   add(p.id,'出战'+(p.slot+1)+' '+(g.pets.names?.[p.kind]||'宠物'),p,p,p.slot);
  }
 }else if(i.kind===8115){
  for(const p of (g.pets?.list||[]).filter(p=>p.place==='pocket'&&p.petrified).sort(bySlot)){
   const name='口袋'+(p.slot+1)+' '+(g.pets.names?.[p.kind]||'宠物');
   rows.push({id:p.id,slot:p.slot,name,text:name+' · Lv.'+p.level+(p.bound?' · 绑定':'')});
  }
 }
 return rows;
}
function intent(w,i,to,now,vault=false){
 const e=w.game.economy,d=e.items[i.kind];
 if(!d||!valid(i.qty))return {error:'物品已变化，请重选。'};
 const name=stockName(i,d),source=(vault?'仓库':'背包')+'第 '+(i.slot+1)+' 格 · '+name+' ×'+i.qty;
 const result={action:'use',fields:{target:i.id}};
 if(i.kind===8178){
  if(!isExpired(i,now))return {error:'通行证仍在有效期内。'};
  return {action:'expire_item',fields:{target:i.id,confirm:true},title:'清除过期通行证',text:source+'\n'+ticketText(i,now)+'。清除后无法取回。'};
 }
 if(vault||!d.usable&&i.kind!==8115)return {error:'这件物品不能直接使用。'};
 if(needsTarget(i,d)){
  const target=targets(w,i).find(p=>p.id===to);
  if(!target)return {error:i.kind===8115?'请选择口袋中的石化宠物。':'请重新选择主人或存活的出战宠物。'};
  if(i.kind===8115){
   return {action:'pet_scroll',fields:{target:target.id,other:i.id},title:'复活石化宠物',
    text:source+'\n'+target.text+'\n消耗一张卷轴。'+(i.bound?'使用后宠物也将绑定。':'')};
  }
  const delay=readyIn(e,i.kind,now);
  if(delay)return {error:'同号药水冷却中，还需 '+delay+' 毫秒。'};
  if(to!=='hero'){
   result.action='pet_'+d.medicine.stat;
   result.fields={target:target.id,other:i.id};
  }
  if(target.full){
   result.fields.confirm=true;
   result.title='已满，仍要用药？';
   result.text=source+'\n'+target.text+' 已满。\n本次不会恢复数值，仍消耗一瓶。';
  }
 }else if(d.dye_color){
  result.fields.confirm=true;
  result.title='确认染发';
  const same=w.player.head===d.dye_color;
  result.text=source+'\n'+w.player.name+' · '+(dyesByColor[w.player.head]||'初始发色')+' → '+dyes[i.kind]+
   '\n'+(same?'发色相同，仍会消耗一瓶。':'将替换当前发色并消耗一瓶。');
  result.dye=d.dye_color;
 }else if(i.kind===8593){
  const home=w.game.home||defaultHome;
  result.fields.confirm=true;
  result.title='确认使用回城卷';
  result.text=source+'\n消耗一张，返回复活位置 '+homeText(home)+'。'+
   (w.map===home.map&&String(w.player.cell)===String(home.cell)?'已在目的地。':'');
 }
 return result;
}
function appearanceText(def,kind){
 if(def.part==='weapon'&&root.GEAR_MOTION?.weapons?.[kind]?.[1]>1)return '按职业武器图组显示';
 return def.level>=20&&['armor','weapon'].includes(def.part)?'沿用职业基础造型':'';
}
function refinement(i){
 return (Number(i.upgrade)>0?' +'+i.upgrade:'')+(Number(i.misses)>0?' · 连败 '+i.misses:'');
}
function order(rows,merchant=false){
 const lines=[],summary=[];
 let total=0n,rare=false;
 for(const r of rows){
  if(r.qty===0)continue;
  if(!valid(r.qty)||r.qty>r.max||lines.length>=80)return null;
  const {id,slot,qty,price}=r;
  if(merchant&&!valid(r.kind))return null;
  lines.push(id?{id,slot,qty,price}:merchant?{slot,qty,price,kind:r.kind}:{slot,qty,price});
  total+=BigInt(qty)*BigInt(price);
  summary.push((r.rare?'★':'')+r.name+refinement(r)+' ×'+qty+'（格 '+(slot+1)+'）');
  rare||=!!r.rare||Number(r.upgrade)>0||Number(r.misses)>0;
 }
 return {lines,price:String(total),rare,summary:summary.join('、')};
}
function available(npc,now){
 return !!(npc?.near&&npc.quote&&npc.expires>now);
}
function payment(draft,w){
 const free=BigInt(w.player.gold)-BigInt(w.game.economy.bound_gold||0);
 const due=BigInt(draft?.price||0),tube=!!draft?.lines.some(l=>l.kind===5415);
 return {free,tube,short:tube&&due>free?due-free:0n,bound:!tube&&due>free};
}
// The original catalog has gaps, repeated kinds, and extra local goods at
// the end. Only the exact priced slot in the session can join the basket.
function originalShelf(station,lines,items,goods){
 const prices=new Map(lines.map(i=>[i.slot,i]));
 return station.lines.map(row=>{
  const {slot,kind}=row,stock=goods[kind]||{},d=items[kind],offer=prices.get(slot);
  const price=row.price>0&&offer?.kind===kind&&valid(d?.limit)&&/^[1-9]\d*$/.test(offer.price)?offer.price:null;
  const reason=price?'':row.price>0?'当前没有有效报价，请重新交谈。':stock.reason||'本服暂未开放购买。';
  return {slot,kind,price,local:!!row.local,stock,reason};
 });
}
function stockCard(i,def,home){
 const disabled=i.stock&&!i.price;
 const where=i.stock?(i.local?'本服商品':'原柜')+' · 第 '+(i.slot+1)+' 格 · ':'';
 const old=i.stock?.description&&!i.local?'\n原说明 · '+i.stock.description:'';
 if(disabled){
  const label=where+(i.stock.name||'原物品')+' #'+i.kind;
  return {label,text:label+'\n仅供查看 · '+i.reason+old};
 }
 const hero=['迪特','简','芬莉','波伊'][def.template];
 const wear=def.part?' Lv.'+def.level+(hero?' · '+hero+'专用':''):'';
 const title=i.stock?where+def.name+' #'+i.kind:(i.slot+1)+' · '+(def.rare?'★':'')+stockName(i,def);
 const label=title+refinement(i)+wear+(i.id?' ×'+i.qty:'')+' · '+i.price+' GP'+(i.bound?' · 售得绑定金币':'');
 const attrs=def.stats?.map((v,k)=>v?['力','敏','准','幸','HP','MP'][k]+' +'+v:'').filter(Boolean).join('　');
 const info=[attrs||supplyText(i,def,home),def.no_trade?'禁止交易':''].filter(Boolean).join(' · ')+collection.timedDetail(i);
 const extra=i.kind===5415&&!i.id?'试管整单仅限自由金币，购得未绑定试管。':i.stock?.compare;
 const text=[label,info&&(i.stock?'本服 · ':'')+info,extra].filter(Boolean).join('\n');
 return {label,text,detail:text+old};
}
function counterView(e,n,contact){
 if(!n)return e;
 const counter=e.counter;
 if(!counter||counter.npc!==n.target||counter.revision!==n.revision||
    contact?.target!==n.target||contact.revision!==n.revision||contact.branch!==n.branch)return null;
 return {...e,[n.key]:counter};
}
// Four rows are visible. The last page is clamped against the bottom,
// which may be a single row below the preceding page.
function pageOf(count,offset){
 const pages=Math.max(1,Math.ceil(count/20)),rows=Math.ceil(count/5);
 const last=Math.max(0,(rows-4)*37-1);
 const page=offset>=last-1?pages-1:Math.max(0,Math.floor((offset+1)/148));
 return {page,pages,top:Math.min(last,page*148)};
}
// Keep the quote that the player actually reviewed. A background event
// rotating a token cannot renew an open draft or a rare-sale confirmation.
function displayedOffer(old,next,active){
 if(!active||!old?.near||!next?.near||old.npc!==next.npc||old.map!==next.map||old.revision!==next.revision||
    String(old.cell)!==String(next.cell)||JSON.stringify(old.lines)!==JSON.stringify(next.lines))return next;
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
   const id='shop-'+key,grid=make('div',id);
   const flip=(step,label)=>{
    const b=button(id+(step<0?'-prev':'-next'),label,()=>this.page(key,step));
    b.title=label;b.className='shelf-arrow';
    return b;
   };
   grid.onscroll=()=>this.scrolled(key,grid);
   grid.onkeydown=event=>this.moveFocus(event,key);
   page.append(grid,flip(-1,'上一页'),flip(1,'下一页'),make('span',id+'-page'),
    make('div',key+'-cart'),make('b',key+'-total'),
    button(key+'-clear','清空',()=>this.resetDraft(key)),
    button(key+'-submit',key==='buy'?'购买':'出售',()=>this.submit(key)));
   if(key==='buy')page.append(button('shop-jump','找现货',()=>this.jump()));
   else page.append(make('span','sell-caption','出售合计'));
   return page;
  };
  const bank=(key,title)=>button('bank-'+key,title,()=>this.bank(key));
  this.recipient=make('select','item-target');
  this.recipient.setAttribute('aria-label','选择使用对象');
  this.recipient.onchange=()=>this.paint();
  this.targetLine=line('给',this.recipient,make('small','item-cooldown'));
  this.targetLine.hidden=true;
  this.expire=button('item-expire','清除过期票',()=>this.useItem(this.selection,''));
  this.expire.hidden=true;
  this.createReview();
  this.targetPicker=make('dialog','medicine-targets');
  this.targetPicker.className='window-review';
  this.targetPicker.setAttribute('aria-labelledby','medicine-title');
  this.targetPicker.onkeydown=e=>e.stopPropagation();
  this.targetPicker.oncancel=e=>{e.preventDefault();this.closeTargets()};
  this.targetGrid=make('div','medicine-roster');
  this.targetCancel=button('medicine-cancel','取消',()=>this.closeTargets());
  this.targetPicker.append(make('strong','medicine-title'),this.targetGrid,this.targetCancel);
  game.panel.append(this.targetPicker);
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
  this.shelf.onchange=()=>{this.ui.el('shop-buy').scrollTop=0;this.filterShop()};
  this.warning=make('small','shop-warning');
  this.warning.setAttribute('role','status');
  this.detail=make('aside','shop-detail');
  this.detail.setAttribute('role','tooltip');
  this.detail.dataset.overlay='';
  this.detail.hidden=true;
  game.panel.append(this.detail);
  this.workshop=new collection.Workshop(game,ui,shop);
  shop.append(this.warning,this.shelf,trade('buy'),trade('sell'),make('output','merchant-gold'),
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
  this.vaultExpire=button('vault-expire','清除过期票',()=>{
   const saved=this.amountAction;
   this.cancelAmount();
   if(saved?.ticket&&saved.version===this.version&&saved.revision===this.game.net.contact?.revision)
    this.useItem(saved.ticket,'',true);
  });
  this.quantity.append(make('strong','npc-quantity-name'),line('数量',input),this.vaultExpire,
   button('npc-quantity-cancel','取消',()=>this.cancelAmount()),
   button('npc-quantity-accept','确定',()=>this.acceptAmount()));
  this.quantity.oncancel=e=>{e.preventDefault();this.cancelAmount()};
  this.quantity.onkeydown=e=>{
   e.stopPropagation();
   if(!e.isComposing&&e.key==='Enter'&&e.target===input){e.preventDefault();this.acceptAmount()}
  };
  game.panel.append(this.quantity);
  const expedition=grant('expedition');
  expedition.title='本服远征礼包 · 每人一次，绑定。石化宠复活卷 ×10、回城卷 ×99、合成之书 ×1。';
  this.panel.append(line(grant('equipment'),grant('supplies'),expedition),make('div','gear-list'),make('small','gear-effective'),
   line(make('strong','item-name'),action('sort','整理')),this.targetLine,make('small','item-description'),
   line('数量',amount('item-amount','物品数量'),'目标格',amount('item-slot','目标格',80)),
   line(action('split','拆分'),action('merge','合堆'),action('move','移动'),this.expire,action('equip','装备'),action('use','使用')),
   line(service('shop'),service('storage')),shop,storage,make('div','economy-status'));
  bag.after(this.panel);
 }
 clear(){
  const {el}=this.ui;
  this.hideDetail();this.warning.textContent='';
  this.closeReview();this.closeTargets();
  this.targetStamp=null;this.targetSource=null;
  this.targetLine.hidden=true;this.recipient.replaceChildren();
  this.cancelAmount();this.vaultStamp=null;
  this.clock=null;this.tickets=[];
  this.quantityInput.value=1;this.quantityInput.removeAttribute('max');
  el('npc-quantity-name').textContent='';
  for(const id of ['bank-balance','vault-gold'])el(id).removeAttribute('title');
  this.workshop.clear();
  this.data=this.selection=this.service=this.version=this.branch=this.counter=null;
  this.buyRows=this.sellRows=[];
  this.open(false);
  for(const id of ['gear-list','gear-effective','vault-left','vault-right','buy-cart','sell-cart','merchant-gold','vault-gold','shop-buy','shop-sell','item-name','item-description',
   'grant-equipment','grant-supplies','grant-expedition','economy-status','bank-balance','vault-capacity','shop-location','storage-location','shop-quote','storage-quote','buy-total','sell-total']){
   el(id).replaceChildren();
  }
  for(const id of ['item-amount','item-slot','bank-amount'])el(id).value=1;
  this.shelf.value='0';
  for(const key of ['buy','sell'])el('shop-'+key+'-page').textContent='';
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
 leave(){
  const {el}=this.ui;
  this.hideDetail();this.warning.textContent='';
  this.cancelAmount();this.cancel();this.workshop.clear();
  if(this.pendingItem?.vault)this.closeReview();
  if(this.service){
   el('economy-'+this.service).hidden=true;
   delete el('window-'+this.service).dataset.target;
  }
  for(const key of ['buy','sell']){
   for(const input of this[key+'Rows']||[])input.value='';
   el(key+'-cart').replaceChildren();
   this[key+'Stamp']=null;
  }
  this.counter=this.service=this.branch=this.vaultStamp=null;
 }
 visit(target,branch){
  const {game,ui:{el}}=this,c=game.net.contact,station=root.NPC_ASSETS?.town?.[target];
  const key=station?(target.startsWith('clerk:')?'storage':'shop'):target;
  const counter=station?{target,branch,key,revision:c?.revision,station}:null;
  if(!c||c.target!==target||c.branch!==branch||!counterView(game.w.game.economy,counter,c)?.[key]){
   game.npcs.end();game.npcs.tell('柜台已变动，请重新交谈。');return;
  }
  this.leave();
  this.counter=counter;
  this.shelf.value='0';
  this.sync(game.w);
  this.service=key;this.branch=branch;
  const shell=el('window-'+key);
  shell.dataset.target=target;
  shell.scrollTop=shell.scrollLeft=0;
  if(key==='storage')el('bank-amount').value=1;
  this.vaultPets=false;this.vaultStamp=null;
  const shop=el('window-shop');
  shop.dataset.branch=branch;
  for(const page of ['buy','sell']){
   el(page+'-page').hidden=branch!==page;
   el('shop-'+page).scrollTop=el(page+'-cart').scrollTop=0;
  }
  this.shelf.hidden=branch!=='buy'||!!station;
  el('shop-jump').hidden=!station||branch!=='buy'||!this.buyRows?.length;
  this.filterShop();
  this.page('sell');
  this.workshop.clear();
  this.workshop.panel.hidden=branch!=='workshop';
  this.workshop.panel.open=branch==='workshop';
  this.paint();
 }
 approach(key){
  if(key!==this.service)return;
  const n=this.data[key];
  if(n.near)return this.game.npcs.talk(this.game.npcs.person);
  this.game.npcs.approach(this.counter?.target||key);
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
  this.ui.el('npc-quantity-name').textContent='';
 }
 ask(name,max,current,apply,pass){
  const {game,quantityInput:input}=this,desk=game.npcs.desk;
  if(!desk.session||desk.modal||game.net.gameOp?.id||!valid(max))return;
  this.amountAction={apply,pass,version:this.version,revision:game.net.contact?.revision};
  this.vaultExpire.hidden=true;
  this.ui.set(this.ui.el('npc-quantity-name'),name);
  this.updatePass();
  input.max=max;input.value=current||1;input.oninput();
  desk.end();game.world.press=null;desk.modal=this.quantity;
  this.quantity.showModal();input.select();
 }
 updatePass(){
  const action=this.amountAction;
  if(!action?.pass)return;
  const {item,title,withdraw}=action.pass,now=this.now();
  this.ui.set(this.ui.el('npc-quantity-name'),title+' · '+ticketText(item,now));
  action.ticket=withdraw&&isExpired(item,now)?item.id:null;
  this.vaultExpire.hidden=!action.ticket;
 }
 acceptAmount(){
  const action=this.amountAction,input=this.quantityInput;
  if(!action||!input.validity.valid||!valid(input.valueAsNumber))return;
  this.cancelAmount();
  if(this.version===action.version&&this.game.net.contact?.revision===action.revision&&!this.game.net.gameOp?.id)
   action.apply(input.valueAsNumber);
 }
 // Advance only a display estimate from the latest server time. The server
 // checks eligibility and expiry again before committing an operation.
 now(){
  return this.clock?this.clock.time+Math.floor(performance.now()-this.clock.start):Date.now()+(this.game.clockOffset||0);
 }
 // Show a second set of the four HUD portraits inside a native dialog. The
 // bag can cover the actual HUD, and its buttons must retain normal behavior.
 closeTargets(){
  const desk=this.game.npcs?.desk;
  if(desk?.modal===this.targetPicker)desk.modal=null;
  if(this.targetPicker.open)this.targetPicker.close();
  this.ui.set(this.ui.el('medicine-title'),'');
  this.targetGrid.replaceChildren();this.choosing=null;
 }
 medicineDraft(id){
  const {net,w}=this.game,s=net.state;
  if(!net.connected||net.busy||net.gameOp?.id||!w||!s?.ready||s.world!==w)return;
  const i=w.game.bag?.find(i=>i.id===id&&i.qty>0);
  const d=i&&w.game.economy.items[i.kind];
  if(!d?.medicine||readyIn(w.game.economy,i.kind,this.now()))return;
  const rows=targets(w,i);
  const token=JSON.stringify([net.generation,s.epoch,s.entry_generation,w.player.id,id,i.kind,i.slot,i.qty,!!i.bound,
   rows.map(p=>[p.id,p.kind,p.slot])]);
  return {id,i,d,rows,token};
 }
 chooseMedicine(id){
  const {game,ui:{el,set,make}}=this,desk=game.npcs.desk;
  const picked=this.medicineDraft(id);
  if(!picked||desk.modal||!desk.session)return '请选择当前可用药水。';
  const {i,d,rows}=picked;
  this.choosing=picked;
  set(el('medicine-title'),'格 '+(i.slot+1)+' · '+stockName(i,d)+' ×'+i.qty+'\n请选择一位用药对象');
  this.targetGrid.replaceChildren(...rows.map(row=>{
   const b=make('button'),art=make('span'),label=make('span','',row.text);
   b.type='button';b.dataset.id=row.id;b.dataset.slot=row.slot;
   const face=row.id==='hero'?game.w.player.type:row.kind+4;
   art.setAttribute('aria-hidden','true');
   art.style.backgroundPosition=(-40*(face%32))+'px '+(-40*Math.floor(face/32))+'px';
   b.append(art,label);
   b.onclick=()=>{
    if(this.choosing!==picked||desk.modal!==this.targetPicker)return;
    const live=this.medicineDraft(id);
    this.closeTargets();
    if(live?.token!==picked.token)return game.net.gameNote('出战成员或药品已变动，请重新选择。');
    this.useItem(id,row.id);
   };
   return b;
  }));
  game.adventure.assist.manual();
  desk.end();game.world.press=null;desk.modal=this.targetPicker;
  this.targetPicker.showModal();this.targetCancel.focus();
  return '';
 }
 syncPicker(){
  const current=this.medicineDraft(this.choosing.id);
  if(current?.token!==this.choosing.token)return this.closeTargets();
  // HP/MP can change during a fight. Keep the actual buttons stable between
  // press and release; the final full-value check is made on the latest row.
  current.rows.forEach((row,n)=>this.ui.set(this.targetGrid.children[n].lastChild,row.text));
 }
 createReview(){
  const {make,button,line}=this.ui;
  const dialog=this.review=make('dialog','item-review');
  dialog.className='window-review';
  dialog.setAttribute('aria-labelledby','item-review-title');
  this.images=['before','after'].map((step,n)=>{
   const img=make('img','item-'+step);img.alt=n?'染发后':'当前发色';return img;
  });
  this.dyes=line(this.images[0],'→',this.images[1]);
  this.reviewCancel=button('item-cancel','取消',()=>this.closeReview());
  this.reviewConfirm=button('item-confirm','确认',()=>this.confirmItem());
  dialog.append(make('strong','item-review-title'),this.dyes,make('p','item-review-detail'),
   make('small','item-review-warning'),line(this.reviewCancel,this.reviewConfirm));
  dialog.onkeydown=e=>e.stopPropagation();
  dialog.oncancel=e=>{e.preventDefault();this.closeReview()};
  this.game.panel.append(dialog);
 }
 closeReview(){
  this.pendingItem=null;
  const desk=this.game.npcs?.desk;
  if(desk?.modal===this.review)desk.modal=null;
  if(this.review.open)this.review.close();
  // The preview contains the character name. Retire it along with the
  // portraits so it cannot survive a logout in a hidden dialog.
  for(const id of ['item-review-title','item-review-detail','item-review-warning'])this.ui.set(this.ui.el(id),'');
  for(const image of this.images){
   image.onload=image.onerror=null;
   image.removeAttribute('src');
  }
 }
 prepare(id,to,vault){
  const {net,w,npcs}=this.game,s=net.state;
  if(!net.connected||net.busy||net.gameOp?.id||!w||!s?.ready||s.world!==w||this.version!==w.game.version)
   return {error:'物品正在同步，请稍后重试。'};
  if(vault&&(this.service!=='storage'||!npcs.authorized('storage','storage')))return {error:'请重新与仓管交谈。'};
  const i=(vault?w.game.economy.vault:w.game.bag)?.find(i=>i.id===id);
  if(!i)return {error:'物品已移动，请重选。'};
  const request=intent(w,i,to,this.now(),vault);
  if(request.error)return request;
  const token=JSON.stringify([net.generation,s.epoch,s.entry_generation,w.player.id,w.player.head,this.version,
   vault?net.contact?.revision:null,i.id,i.kind,i.slot,i.qty,!!i.bound,i.expires_at,request]);
  return {token,id,to,vault,request};
 }
 useItem(id,to,vault=false){
  const {game,ui:{el,set}}=this,desk=game.npcs.desk;
  if(!desk.session||desk.modal||game.net.gameOp?.id)return;
  const next=this.prepare(id,to,vault);
  if(next.error)return game.net.gameNote(next.error);
  const r=next.request;
  game.adventure.assist.manual();
  if(!r.title)return game.net.game(r.action,r.fields);
  this.pendingItem=next;
  set(el('item-review-title'),r.title);set(el('item-review-detail'),r.text);
  set(el('item-review-warning'),'');
  this.dyes.hidden=!r.dye;
  this.reviewConfirm.disabled=!!r.dye;
  if(r.dye){
   const p=game.w.player;
   this.images.forEach((image,n)=>{
    image.onload=()=>{
     if(this.pendingItem===next&&this.images.every(img=>img.complete&&img.naturalWidth))
      this.reviewConfirm.disabled=false;
    };
    image.onerror=()=>{
     if(this.pendingItem===next)set(el('item-review-warning'),'立绘加载失败，请取消后再试。');
    };
    image.src='character-creation/type'+p.type+'-head'+(n?r.dye:p.head)+'-rgb565.png';
   });
  }
  desk.end();game.world.press=null;desk.modal=this.review;
  this.review.showModal();this.reviewCancel.focus();
 }
 confirmItem(){
  const old=this.pendingItem,desk=this.game.npcs.desk;
  if(!old||desk.modal!==this.review||this.reviewConfirm.disabled)return;
  const live=this.prepare(old.id,old.to,old.vault);
  this.closeReview();
  if(live.token!==old.token)return this.game.net.gameNote('物品或目标已变动，请重新核对。');
  this.game.net.game(live.request.action,live.request.fields);
 }
 syncTargets(i,d){
  const select=this.recipient;
  this.targetLine.hidden=!needsTarget(i,d);
  if(this.targetLine.hidden){this.targetStamp=this.targetSource=null;return}
  const rows=targets(this.game.w,i);
  const stamp=JSON.stringify([i.id,rows]);
  if(stamp!==this.targetStamp){
   const to=this.targetSource===i.id?select.value:d.medicine?'hero':'';
   this.targetSource=i.id;this.targetStamp=stamp;
   const prompt=new Option(!rows.length?'没有口袋石化宠':'请选择使用对象','');
   select.replaceChildren(prompt,...rows.map(p=>new Option(p.text,p.id)));
   select.value=rows.some(p=>p.id===to)?to:'';
   select.disabled=!rows.length;
  }
  const wait=readyIn(this.data,i.kind,this.now());
  this.ui.set(this.ui.el('item-cooldown'),wait?'冷却 '+wait+' 毫秒':'');
  return !select.value||!!wait;
 }
 sync(w){
  const old=this.data;
  let e=counterView(w.game.economy,this.counter,this.game.net.contact);
  if(this.counter&&!e){
   this.game.npcs.end();
   if(this.counter)this.leave();
   e=w.game.economy;
  }
  if(!e)return;
  this.clock={time:Math.max(e.now_ms||0,w.clock?.server_tick||0)||Date.now(),start:performance.now()};
  if(this.choosing)this.syncPicker();
  const pending=this.pendingItem;
  if(pending&&this.prepare(pending.id,pending.to,pending.vault).token!==pending.token)this.closeReview();
  this.toggle.hidden=false;
  this.data={...e};
  this.workshop.show();
  if(old&&this.version===w.game.version&&old.version===e.version){
   for(const key in services)this.data[key]=displayedOffer(old[key],e[key],this.service===key);
   // Arrival issues a quote for a shelf already shown. Keep the draft only
   // if its NPC, inventory revision and exact shelf are unchanged.
   const next=this.data.shop;
   if(old.shop?.quote!==next?.quote)this.cancel();
   if(old.shop?.npc!==next?.npc||old.shop?.map!==next?.map||old.shop?.revision!==next?.revision||
      String(old.shop?.cell)!==String(next?.cell)||JSON.stringify(old.shop?.lines)!==JSON.stringify(next?.lines)){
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
    const li=make('li'),d=e.items[i.kind],name=stockName(i,d);
    Object.assign(li.dataset,{id:i.id,kind:i.kind,slot:i.slot,qty:i.qty,upgrade:i.upgrade||0,misses:i.misses||0,bound:!!i.bound});
    if(i.expires_at)li.dataset.expiresAt=i.expires_at;
    const b=make('button','','格 '+(i.slot+1)+'　'+name+detail(i)+' ×'+i.qty+(i.bound?' · 绑定':'')+(d.no_trade?' · 禁止交易':''));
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
  const {el,make}=this.ui;
  this.hideDetail();
  const original=key==='buy'&&this.counter?.branch==='buy';
  const source=original?originalShelf(this.counter.station,items,this.data.items,root.NPC_ASSETS.goods):[...items].sort(bySlot);
  const inputs=[];
  const rows=source.map(i=>{
   const def=this.data.items[i.kind],price=key==='buy'?i.price:def.sell;
   const {label,text,detail}=stockCard({...i,price},def,this.game.w.game.home);
   const row=make('div');
   const cell=this.tile(i,label,()=>{
    if(!price){this.showDetail(cell,text);return}
    if(!input.isConnected||this.service!=='shop'||key!==this.branch)return;
    this.hideDetail();
    this.ask(text,Number(input.max),input.value,qty=>{
     if(!input.isConnected)return;
     input.value=qty;input.oninput();
    });
   });
   if(original){
    Object.assign(cell.dataset,{local:!!i.local,buyable:!!price});
    if(i.local)cell.append(make('small','','本'));
    if(!price)cell.dataset.reason=i.reason;
   }
   cell.onpointerenter=cell.onfocus=()=>this.showDetail(cell,price?label:text);
   cell.onpointerleave=cell.onblur=()=>this.hideDetail(cell);
   cell.oncontextmenu=e=>{e.preventDefault();this.showDetail(cell,detail||text)};
   row.append(cell);
   if(!price)return row;
   const input=make('input');
   input.type='number';input.min=0;input.placeholder='0';
   input.max=key==='sell'?i.qty:original?Math.min(999,def.limit):def.dye_color?1:999;
   Object.assign(input.dataset,{kind:i.kind,slot:i.slot,price});
   if(i.id)Object.assign(input.dataset,{id:i.id,upgrade:i.upgrade||0,misses:i.misses||0});
   input.setAttribute('aria-label',label);
   input.oninput=()=>{this.cancel();this.paint()};
   input.hidden=true;
   inputs.push(input);
   row.append(input);
   row.dataset.tier=String(def.part?2+[20,50,100,150,200].findIndex(l=>def.level<=l):1);
   return row;
  });
  el('shop-'+key).replaceChildren(...rows);
  this[key+'Rows']=inputs;
  this[key+'Stamp']=null;
  if(key==='buy')this.filterShop();
  else this.page(key);
 }
 hideDetail(cell){
  if(cell&&cell!==this.pointed)return;
  this.pointed=this.detailGrid=null;
  this.detail.hidden=true;this.detail.textContent='';
 }
 scrolled(key,grid){
  // Scrolling a cell into view can deliver its scroll event *after* a
  // context menu or keyboard focus has already placed the new tooltip.
  if(this.detailGrid===grid&&this.detailTop!==grid.scrollTop)this.hideDetail();
  this.page(key);
 }
 showDetail(cell,text){
  if(!cell.isConnected||this.game.npcs.desk.modal||this.service!=='shop')return;
  const tip=this.detail,r=cell.getBoundingClientRect();
  this.pointed=cell;
  this.detailGrid=cell.closest('#shop-buy,#shop-sell');
  this.detailTop=this.detailGrid?.scrollTop;
  tip.textContent=text;tip.hidden=false;
  const x=Math.max(4,Math.min(r.left-106,innerWidth-tip.offsetWidth-4));
  const y=r.bottom+4+tip.offsetHeight<=innerHeight-4?r.bottom+4:Math.max(4,r.top-tip.offsetHeight-4);
  Object.assign(tip.style,{left:x+'px',top:y+'px'});
 }
 filterShop(){
  // Never hide a draft amount from the buyer.
  const tier=this.shelf.value;
  for(const row of this.ui.el('shop-buy').children){
   const input=row.querySelector('input');
   row.hidden=!!input&&!this.counter&&tier!=='0'&&row.dataset.tier!==tier&&!input.value&&!input.validity.badInput;
  }
  this.page('buy');
 }
 page(key,step=0){
  const {el,set}=this.ui,id='shop-'+key,grid=el(id);
  const count=[...grid.children].filter(row=>!row.hidden).length;
  const {page,pages}=pageOf(count,grid.scrollTop);
  const next=Math.max(0,Math.min(pages-1,page+step));
  if(step){
   this.hideDetail();
   grid.scrollTop=next*148;
  }
  set(el(id+'-page'),(next+1)+' / '+pages);
  el(id+'-prev').disabled=next===0;
  el(id+'-next').disabled=next===pages-1;
 }
 jump(){
  const grid=this.ui.el('shop-buy');
  const offers=[...grid.querySelectorAll('button[data-buyable="true"]')];
  if(!offers.length)return;
  const index=offers.findIndex(b=>b.parentElement.offsetTop>=grid.scrollTop+grid.clientHeight);
  const target=offers[index<0?0:index];
  grid.scrollTop=target.parentElement.offsetTop;
  target.focus({preventScroll:true});
 }
 moveFocus(event,key){
  const grid=this.ui.el('shop-'+key);
  if(event.key==='PageUp'||event.key==='PageDown'){
   event.preventDefault();event.stopPropagation();
   this.page(key,event.key==='PageUp'?-1:1);
   const first=[...grid.children].find(n=>!n.hidden&&n.offsetTop>=grid.scrollTop-1);
   first?.firstChild.focus({preventScroll:true});return;
  }
  const cells=[...grid.children].filter(row=>!row.hidden).map(row=>row.firstChild);
  const i=cells.indexOf(event.target);
  if(i<0)return;
  const next={ArrowLeft:i-1,ArrowRight:i+1,ArrowUp:i-5,ArrowDown:i+5,Home:0,End:cells.length-1}[event.key];
  if(next===undefined)return;
  event.preventDefault();event.stopPropagation();
  const button=cells[Math.min(cells.length-1,Math.max(0,next))];
  button.scrollIntoView({block:'nearest'});button.focus({preventScroll:true});
 }
 draft(key){
  return order((this[key+'Rows']||[]).filter(input=>input.value||input.validity.badInput).map(input=>{
   const {kind,id,slot,price,upgrade,misses}=input.dataset;
   const {rare,name}=this.data.items[kind];
   const qty=input.validity.badInput?NaN:Number(input.value);
   return {id,kind:Number(kind),upgrade,misses,slot:Number(slot),price,qty,max:Number(input.max||Number.MAX_SAFE_INTEGER),rare,name};
  }),key==='buy'&&!!this.counter);
 }
 resetDraft(key){
  for(const input of this.ui.el('shop-'+key).querySelectorAll('input'))input.value='';
  if(key==='buy')this.filterShop();
  this.cancel();this.paint();
 }
 ready(key){
  const c=this.counter,offer=this.data[key];
  return this.service===key&&this.game.npcs.authorized(c?.target||key,this.branch)&&!this.game.net.gameOp?.id&&
   (!c||offer?.npc===c.target&&offer.revision===c.revision&&this.game.net.contact?.revision===c.revision)&&
   available(offer,Date.now()+this.game.clockOffset);
 }
 submit(key,confirmed=false){
  const draft=this.draft(key);
  if(key!==this.branch||!draft?.lines.length||!this.ready('shop'))return this.paint();
  if(key==='buy'&&payment(draft,this.game.w).short)return this.paint();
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
  if(key==='use'&&this.game.w)return this.useItem(target,this.recipient.value);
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
  for(const [key,name] of [['equipment','装备'],['supplies','药水和回城卷'],['expedition','远征包']]){
   const taken=!!g.grants?.[key];
   set(el('grant-'+key),taken?name+'已领':'领取'+name);
   disable('grant-'+key,taken);
  }
  for(const b of el('gear-list').querySelectorAll('button'))b.disabled=busy;
  for(const li of el('game-bag').children)li.firstChild.setAttribute('aria-pressed',String(li.dataset.id===this.selection));
  const selected=g.bag?.find(i=>i.id===this.selection);
  const def=selected&&e.items[selected.kind];
  set(el('item-name'),selected?'格 '+(selected.slot+1)+' · '+stockName(selected,def)+detail(selected)+' ×'+selected.qty:'先选择背包物品');
  set(el('item-description'),def?itemInfo(selected,def,this.now(),g.home):'移动整格物品，拆分或合堆时填写数量。');
  const noTarget=this.syncTargets(selected,def);
  const amount=el('item-amount').valueAsNumber,slot=el('item-slot').valueAsNumber;
  const destination=!selected||!valid(slot)||slot>80||slot===selected.slot+1;
  disable('item-sort');disable('item-move',destination);
  disable('item-split',destination||!valid(amount)||amount>=selected.qty);
  disable('item-merge',destination||!canMerge(def,selected.qty,amount));
  disable('item-equip',!def?.part);disable('item-use',noTarget||!def?.usable&&selected?.kind!==8115);
  set(el('item-use'),[431,8593].includes(selected?.kind)?'回城':def?.dye_color?'试色':selected?.kind===8115?'复活':'使用');
  this.expire.hidden=!isExpired(selected,this.now());this.expire.disabled=busy;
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
    const pay=payment(draft,this.game.w);
    const original=this.counter&&key==='buy';
    const note=!original?'':pay.short?'自由 GP 差 '+gp(pay.short):
     pay.tube?'试管整单限自由 GP':
     !this.buyRows.length?'原目录 · 这里只能查看':
     (this.counter.station.lines.some(i=>i.local)?'本服 ':'原柜 ')+this.buyRows.length+' 格 · 灰格可查';
    set(this.warning,note);
    set(el(key+'-total'),draft?(key==='buy'&&pay.bound?'整单绑定 ':'')+gp(draft.price):'核对数量');
    disable(key+'-submit',!draft?.lines.length||!!pay.short||!this.ready('shop'));
   }
   if(!this.ready('shop'))this.cancel();
  }else if(this.service==='storage'){
   this.updatePass();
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
   const {kind,slot}=input.dataset,label=stockName({kind:Number(kind)},this.data.items[kind]);
   return this.tile({kind,slot},'移除 '+label+' ×'+input.value,()=>{
    input.value='';input.oninput();this.filterShop();
   },input.valueAsNumber);
  });
  this.ui.el(key+'-cart').replaceChildren(...cells);
 }
 vault(g,e,player){
  const {set,el}=this.ui,pets=this.vaultPets,ready=this.ready('storage');
  const rows=pets?g.pets.list.filter(p=>p.place==='vault'):e.vault||[];
  const bag=pets?g.pets.list.filter(p=>p.place==='pocket'):g.bag||[];
  const now=this.now();
  const stamp=[this.version,pets,ready].join('/');
  if(this.vaultStamp===stamp){
   for(const {i,b,title} of this.tickets){
    const label=title+' · '+ticketText(i,now);
    if(b.title!==label){b.title=label;b.setAttribute('aria-label',label)}
   }
   return;
  }
  this.tickets=[];this.vaultStamp=stamp;
  set(el('vault-capacity'),(pets?'宠物':'物品')+' '+rows.length+'/80');
  set(el('vault-gold'),gp(player.gold));set(el('bank-balance'),gp(e.bank));
  el('bank-balance').title='存款中绑定 '+e.bound_bank+' GP，存取优先转移绑定金币';
  el('vault-gold').title='随身绑定 '+e.bound_gold+' GP';
  for(const id of ['items','bag-items','pets','bag-pets'])
   el('vault-'+id).setAttribute('aria-pressed',String(id.endsWith('pets')===pets));
  for(const [id,items,action] of [['vault-left',rows,'withdraw'],['vault-right',bag,'deposit']]){
   const cells=Array.from({length:Math.max(20,...items.map(i=>i.slot+1))},()=>this.ui.make('span'));
   for(const i of items){
    const name=pets?this.game.pets.name(i.kind)+' Lv.'+i.level:stockName(i,e.items[i.kind]);
    const text=(action==='deposit'?'存入':'取出')+name+(pets?collection.timedDetail(i.gear||{}):detail(i)+' ×'+i.qty)+
     (i.bound?' · 绑定':'');
    const ticket=!pets&&i.kind===8178;
    const label=()=>text+(ticket?' · '+ticketText(i,this.now()):'');
    const b=cells[i.slot]=this.tile(i,label(),()=>{
     if(!this.ready('storage'))return;
     if(pets){
      const place=action==='deposit'?'vault':'pocket',to=place==='vault'?rows:bag;
      let slot=0;
      while(to.some(other=>other.slot===slot))slot++;
      if(slot>=(place==='vault'?80:20))return this.game.npcs.tell('目标已满，请先腾出空间。');
      this.game.net.game('pet_'+place,{target:i.id,slot});
     }else this.ask(label(),i.qty,1,amount=>{
      this.transfer(action,i.id,amount);
     },ticket?{item:i,title:text,withdraw:action==='withdraw'}:null);
    },i.qty);
    if(ticket){b.dataset.expiresAt=i.expires_at;this.tickets.push({i,b,title:text})}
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
if(typeof module==='object'&&module.exports)module.exports={RemakeEconomy,order,available,displayedOffer,appearanceText,canMerge,
 payment,originalShelf,stockCard,counterView,pageOf,
 intent,targets,stockName,readyIn,ticketText,itemInfo};
else root.RemakeEconomy=RemakeEconomy;
})(globalThis);
