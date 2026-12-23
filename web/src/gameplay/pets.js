/* The private roster and the public actors are distinct snapshots. Bind every
   order to an instance, including the interval between pointer down and up. */
(function(root){
'use strict';
const places={team:'出战',pocket:'口袋',vault:'仓库'};
const capacity={team:3,pocket:20,vault:80};
const life=p=>p.hp>0;
function battle(p){
 return {level:p.effective_level??p.level,hp:p.effective_hp??p.hp,maxHP:p.effective_max_hp??p.max_hp,
  mp:p.effective_mp??p.mp,maxMP:p.effective_max_mp??p.max_mp};
}
function levels(p){
 return '实际 Lv.'+p.level+(p.effective_level!=null&&p.effective_level!==p.level?' · 有效 Lv.'+p.effective_level:'');
}
const compare=(a,b)=>Object.keys(places).indexOf(a.place)-Object.keys(places).indexOf(b.place)||a.slot-b.slot;
function destination(list,pet,place,input,near){
 if(!pet||(!near&&(pet.place==='vault'||place==='vault'))||(!life(pet)&&place==='team'))return;
 const slots=list.filter(p=>p.place===place);
 let slot=0;
 if(input.validity.badInput)return;
 if(input.value===''){
  while(slots.some(p=>p.slot===slot))slot++;
 }else slot=input.valueAsNumber-1;
 if(!Number.isInteger(slot)||slot<0||slot>=capacity[place])return;
 const other=slots.find(p=>p.slot===slot);
 if(other&&(other.id===pet.id||pet.place==='team'&&!life(other)))return;
 return {slot,other};
}
function preview(data,main,sub){
 if(!main||!sub||main===sub)return;
 return data.previews?.find(r=>r.main===main&&r.sub===sub);
}
function signature(data,recipe,version){
 return recipe?.allowed&&data.near?JSON.stringify([version,data.mix_skill,recipe]):null;
}
class RemakePets {
 constructor(game,ui){
  this.game=game;this.ui=ui;
  const {make,button,line,el}=ui;
  const select=(key,label)=>{
   const n=make('select','pet-'+key);
   n.setAttribute('aria-label',label);
   n.onchange=()=>{this.cancel();this.paint()};
   return n;
  };
  this.list=select('list','选择宠物');
  this.main=select('main','合成主宠');this.sub=select('sub','合成副宠');
  this.slot=make('input','pet-slot');
  Object.assign(this.slot,{type:'number',min:1,max:80,placeholder:'首空'});
  this.slot.setAttribute('aria-label','宠物目标格');
  this.slot.oninput=()=>this.paint();
  const action=(key,title)=>button('pet-'+key,title,()=>this.act(key));
  const grant=kind=>button('pet-grant-'+kind,'',()=>game.net.game('pet_grant',{target:String(kind)}));
  const service=button('pet-approach','',()=>{
   if(game.w.map==='057')game.world.move('move',{x:91,y:110});
   else game.world.move('navigate',{destination:'057'});
  });
  this.panel=make('div','pet-panel');
  this.open=button('pet-open','宠物',()=>{game.panel.scrollTop=this.panel.offsetTop-54});
  el('battle-approach').parentElement.append(this.open);
  const dialog=make('div','pet-review');
  dialog.append(make('b','','确认消耗所选素材尝试合成？'),line(
   button('pet-cancel','取消',()=>{this.cancel();this.paint()}),button('pet-confirm','确认合成',()=>this.mix(true))));
  const status=make('div','pet-status');status.setAttribute('role','status');
  this.panel.append(line(make('strong','','宠物管理'),service),
   make('small','pet-location'),make('b','pet-starter'),line(grant(2),grant(85)),
   make('small','pet-pity'),make('strong','pet-count'),line(this.list),make('div','pet-vitals'),
   line(action('attack','单宠攻击'),action('move','单宠移动'),action('follow','归队')),
   make('small','pet-orders'),line('目标格',this.slot,action('team','出战'),action('pocket','口袋'),action('vault','仓库')),
   make('small','pet-transfer'),line(action('revive',''),action('scroll','复活卷')),
   line(action('hp','补 HP'),action('mp','补 MP'),action('equip','穿腰带'),action('unequip','卸腰带')),
   make('small','pet-stock'),make('strong','pet-skill'),make('small','pet-route'),
   line('主',this.main),line('副',this.sub),make('div','pet-preview'),
   button('pet-mix','核对合成',()=>this.mix(false)),dialog,status);
  this.dex=new root.RemakeCollection.Collection(game,ui,this.panel);
  game.panel.append(this.panel);
  this.cards=Array.from({length:3},()=>{
   const card=root.BattleHUD.createCard(el('battle-hud'));
   card.card.setAttribute('role','button');card.card.tabIndex=0;
   card.card.onclick=()=>{
    this.list.value=card.card.dataset.id;this.list.onchange();this.open.click();
   };
   card.card.onkeydown=e=>{
    if(['Enter',' '].includes(e.key)){e.preventDefault();card.card.click()}
   };
   return card;
  });
  this.clear();
 }
 clear(){
  const {el}=this.ui;
  this.data=this.version=null;this.cancel();this.dex.clear();
  this.open.hidden=this.panel.hidden=true;
  for(const select of [this.list,this.main,this.sub])select.replaceChildren();
  this.slot.value='';
  for(const key of ['starter','count','vitals','preview','skill','stock','pity','status','transfer','orders','location','route','grant-2','grant-85','revive'])el('pet-'+key).replaceChildren();
  for(const card of this.cards){
   card.card.hidden=true;delete card.card.dataset.id;
   for(const key of ['name','state','hp','mp','xp'])card[key].replaceChildren();
   for(const key of ['hp','mp','xp'])card[key].style.removeProperty('--fill');
  }
 }
 cancel(){
  this.pending=null;this.walk=null;this.ui.el('pet-review').hidden=true;
  delete this.game.world.canvas.dataset.petMove;
 }
 name(kind){return this.data.names?.[kind]||'宠物 #'+kind}
 label(p){return places[p.place]+(p.slot+1)+' · '+this.name(p.kind)+' '+levels(p)+(p.bound?' · 绑定':'')+(life(p)?'':' · 待复活')}
 selected(){return this.data?.list?.find(p=>p.id===this.list.value)}
 sync(w){
  const data=w.game.pets;
  if(!data){if(this.data)this.clear();return}
  const {put,make,set,el}=this.ui;
  this.data=data;this.dex.data=data;this.dex.allow();this.open.hidden=this.panel.hidden=false;
  if(this.version!==w.game.version){
   this.version=w.game.version;
   this.dex.update(data);
   const rows=[...(data.list||[])].sort(compare);
   for(const select of [this.list,this.main,this.sub]){
    const old=select.value;
    const choices=select===this.list?rows:rows.filter(p=>p.place==='pocket');
    const options=choices.map(p=>{
     const o=make('option','',this.label(p));o.value=p.id;
     Object.assign(o.dataset,{id:p.id,kind:p.kind,place:p.place,slot:p.slot,hp:p.hp,mp:p.mp,
      maxHp:p.max_hp,maxMp:p.max_mp,level:p.level,xp:p.xp,nextXp:p.next_xp??'',
      effectiveLevel:p.effective_level??p.level,effectiveHp:p.effective_hp??p.hp,effectiveMp:p.effective_mp??p.mp,bonus:p.bonus,iv:p.iv||0,gear:p.gear?.kind||0,gearId:p.gear?.id||''});
     return o;
    });
    select.replaceChildren(new Option(select===this.list?'请选择宠物':'选择素材',''),...options);
    select.value=choices.some(p=>p.id===old)?old:'';
   }
   set(el('pet-count'),Object.keys(places).map(k=>places[k]+' '+rows.filter(p=>p.place===k).length+'/'+capacity[k]).join('　'));
   const streak=Object.entries(data.pity||{}).filter(([,n])=>n>0).map(([k,n])=>this.name(k)+' '+n);
   set(el('pet-pity'),'核心连续未掉次数 · '+(streak.join('、')||'暂无')+'。初宠第 15 次、一般物种第 25–50 次、首领第 45 次、稀有 195 第 100 次保底。');
  }
  for(const o of this.list.options){
   if(!o.value)continue;
   if(o.dataset.place!=='team')continue;
   const actor=w.pets?.find(p=>p.id===o.value);
   put(o,'cell',actor?.cell||'');put(o,'target',actor?.target||'');
  }
 }
 act(key){
  const p=this.selected(),{game}=this;
  if(!p||game.net.gameOp?.id)return;
  const fields={target:p.id};
  if(places[key]){
   const dst=destination(this.data.list,p,key,this.slot,this.data.near);
   if(!dst)return;
   fields.slot=dst.slot;
  }
  if(['attack','follow','move'].includes(key)){
   if(!life(p)||p.place!=='team')return;
   if(key==='move'){
    const toggle=!this.walk;
    this.cancel();
    if(toggle){
     this.walk={target:p.id};game.world.canvas.dataset.petMove=p.id;
    }
    this.paint();return;
   }
   if(key==='attack'){
    const enemy=game.enemy();if(!enemy)return;
    fields.other=enemy.id;
   }
  }
  this.cancel();
  game.net.game('pet_'+key,fields);
 }
 point(walk,{x,y}){
  const p=this.selected();
  if(!walk||walk!==this.walk||walk.target!==p?.id||p.place!=='team'||!life(p))return;
  this.cancel();this.paint();
  this.game.world.move('pet_move',{target:p.id,x,y});
 }
 mix(confirmed){
  const {el}=this.ui,recipe=preview(this.data,this.main.value,this.sub.value);
  const token=signature(this.data,recipe,this.version);
  if(!token||this.game.net.gameOp?.id)return this.cancel();
  if(confirmed){
   const current=token===this.pending;
   this.cancel();
   if(current)this.game.net.game('pet_mix',{target:recipe.main,other:recipe.sub,price:String(recipe.cost),amount:recipe.chance,confirm:true});
   return;
  }
  this.cancel();this.pending=token;this.paint();
  el('pet-review').hidden=false;el('pet-confirm').focus();
 }
 paint(){
  if(!this.data)return;
  const {el,set,put}=this.ui,{game,data}=this,w=game.w,op=game.net.gameOp;
  const p=this.selected(),onField=p?.place==='team'&&life(p),active=p&&p.place!=='vault';
  const allow=(key,ok)=>{el('pet-'+key).disabled=!!op?.id||!ok};
  const qty=kind=>(w.game.bag||[]).reduce((n,i)=>n+(i.kind===kind?i.qty:0),0);
  if(this.walk&&(!onField||p.id!==this.walk.target||op?.id))this.cancel();
  for(const [slot,c] of this.cards.entries()){
   const r=data.list?.find(r=>r.place==='team'&&r.slot===slot);
   c.card.hidden=!r;
   if(!r){delete c.card.dataset.id;continue}
   const actor=w.pets?.find(a=>a.id===r.id);
   put(c.card,'id',r.id);
   root.BattleHUD.paintCard(c,{name:this.name(r.kind),slot:slot+1,...battle(r),
    chosen:r.id===p?.id,state:!life(r)?'待复活':actor?.target?'攻击中':actor?.moving?'移动中':'待命'});
   c.xp.hidden=!r.next_xp;
   if(r.next_xp)root.BattleHUD.meter(c.xp,'实际 Lv.'+r.level,r.xp,r.next_xp);
  }
  set(el('pet-location'),'057 (91, 110) · 复活、仓库、合成'+(data.near?' · 可用':' · 请靠近至 3 格内'));
  set(el('pet-approach'),w.map==='057'?'靠近服务点':'前往 057');
  el('pet-approach').disabled=data.near;
  set(el('pet-starter'),data.granted?'新手宠物已领':'新手宠物 · 限选一只，领取后进入口袋');
  for(const k of [2,85]){
   set(el('pet-grant-'+k),'领取'+this.name(k));allow('grant-'+k,!data.granted);
  }
  const e=p&&battle(p);
  set(el('pet-vitals'),p?'实际 Lv.'+p.level+' · 经验 '+(p.level>=200?'满级':p.xp+'/'+(p.next_xp??'待同步'))+
   '\n有效 Lv.'+e.level+' · HP '+e.hp+'/'+e.maxHP+'　MP '+e.mp+'/'+e.maxMP+
   (p.level!==e.level?'\n受主人等级限制 · 实际 HP '+p.hp+'/'+p.max_hp+'　MP '+p.mp+'/'+p.max_mp:'')+
   '\n'+p.role+' · '+p.affinity+' · 成长 '+(p.iv>0?'+':'')+(p.iv||0)+'% · 有效力量修正 '+(p.power_bonus||0)+
   (p.core_pity?'\n核心 '+p.core_rate+'‰ · 第 '+p.core_pity+' 次必出':'\n合成取得')+'\n额外力量 +'+p.bonus+' · '+(p.gear?.kind?'宠物腰带 +3 力量':'未穿腰带')+(active?'':' · 请先取出'):'请选择要操作的宠物。');
  allow('attack',onField&&game.enemy());allow('follow',onField);allow('move',onField);
  set(el('pet-move'),this.walk?'取消移动':'单宠移动');
  el('pet-move').setAttribute('aria-pressed',String(!!this.walk));
  set(el('pet-orders'),this.walk?'点地面指挥'+this.name(p.kind)+'，距主人最多 12 格。Esc 取消。':'单宠攻击使用上方选中的怪物，普通攻击会带全队出手。');
  const swaps=[];
  for(const key in places){
   const dest=destination(data.list,p,key,this.slot,data.near);
   allow(key,dest);
   if(dest?.other)swaps.push(this.label(dest.other));
  }
  set(el('pet-transfer'),swaps.length?'目标已占，操作将交换 · '+swaps.join('、'):'留空选首个空格。指定已占格可交换。');
  set(el('pet-revive'),'复活 '+data.revive_cost+' GP');
  allow('revive',active&&!life(p)&&data.near&&BigInt(w.player.gold)>=BigInt(data.revive_cost));
  allow('scroll',active&&!life(p)&&qty(434));
  allow('hp',active&&life(p)&&e.hp<e.maxHP&&qty(8344));
  allow('mp',active&&life(p)&&e.mp<e.maxMP&&qty(8345));
  allow('equip',active&&!p.gear?.kind&&qty(1330));allow('unequip',active&&p.gear?.kind);
  set(el('pet-stock'),'背包 · 复活卷 ×'+qty(434)+'　HP 药 ×'+qty(8344)+'　MP 药 ×'+qty(8345)+'　腰带 ×'+qty(1330));
  set(el('pet-skill'),'定向合成 · 技巧 '+data.mix_skill+'/10');
  set(el('pet-route'),'先将两只存活且已卸装的宠物收入口袋。推荐主'+this.name(2)+' + 副'+this.name(85)+' → '+this.name(53)+'。');
  const r=preview(data,this.main.value,this.sub.value);
  const token=signature(data,r,this.version);
  if(this.pending&&(this.pending!==token||op?.id))this.cancel();
  set(el('pet-preview'),r?'→ '+this.name(r.kind)+' '+levels(r)+' · 额外力量 +'+r.bonus+
   '\n连续失败 '+(r.misses||0)+' 次 · '+(r.guaranteed?'本次必成': '第三次保底')+(r.prior_bound?' · 继承此前绑定':'')+'\n成功率 '+r.chance+'% · '+r.cost+' GP · '+(r.bound?'产物绑定 · ':'')+(r.reason||'符合条件')+
   '\n继承双亲实际等级的平均值（不低于物种初始等级），额外力量取双亲平均再加 1（最高 12），均向下取整。个体成长在诞生时确定。'+
   '\n成功消耗双宠，产物满血进入主格，技巧 +1（上限 10）。随机失败仅扣费用，双宠保留。拒绝不扣费。':
   !this.main.value||!this.sub.value?'先选主宠，再选副宠。':this.main.value===this.sub.value?'请选择两只不同的宠物。':'此方向暂无可用配方。');
  allow('mix',token&&!this.pending);
  set(el('pet-status'),w.player.gold+' GP · '+(op?.note||'等待操作'));
 }
}
if(typeof module==='object'&&module.exports)module.exports={RemakePets,destination,preview,signature};
else root.RemakePets=RemakePets;
})(globalThis);
