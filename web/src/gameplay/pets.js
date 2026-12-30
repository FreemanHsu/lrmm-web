/* The private roster and the public actors are distinct snapshots. Bind every
   order to an instance, including the interval between pointer down and up. */
(function(root){
'use strict';
const places={team:'出战',pocket:'口袋',vault:'仓库'};
const capacity={team:3,pocket:20,vault:80};
function trainingSummary(r,mainRoom=200,subRoom=200){
 const t=r.training;
 if(!t)return [];
 // Use the server's first reachable thresholds; zero means no such path.
 const routes=steps=>{
  const paths=[];
  if(steps.main>0&&steps.main<=mainRoom)paths.push('主+'+steps.main+'级');
  if(steps.sub>0&&steps.sub<=subRoom)paths.push('副+'+steps.sub+'级');
  // The server caps each parent separately when simulating joint training.
  // A maxed parent contributes no levels and leaves only the solo path.
  if(steps.both>0&&mainRoom&&subRoom){
   const a=Math.min(steps.both,mainRoom),b=Math.min(steps.both,subRoom);
   paths.push(a===b?'双亲各+'+a+'级':'同练（主+'+a+'级、副+'+b+'级）');
  }
  return paths.join(' / ');
 };
 const lines=['天赋 '+t.rank+' 阶 · '+t.mp+' MP · 主人 Lv.'+t.owner_required+' 可解限'];
 const next=routes(t.next_level),rank=routes(t.next_rank);
 if(next)lines.push('出生下一级 ≥ Lv.'+(r.level+1)+'　'+next);
 else if(r.level<r.heritage?.limit)lines.push('双亲练至满级也无法提高出生等级。');
 if(t.rank>=7)lines.push('天赋已满阶。');
 else if(rank)lines.push('升阶 Lv.'+t.rank*15+' · '+t.next_mp+' MP　'+rank);
 else lines.push('升阶需合成后再练至 Lv.'+t.rank*15+'。');
 return lines;
}
// A book is consumed on this attempt, including a failed roll. The
// authoritative preview already accounts for the technique and rate cap.
function bookRate(r){
 return r?.allowed&&r.misses===0&&!r.guaranteed&&Number.isInteger(r.book_rate_bp)&&
  r.book_rate_bp>r.rate_bp&&r.book_rate_bp<=10000?r.book_rate_bp:0;
}
function bookQuote(recipe,id,bag){
 if(!id)return recipe;
 const book=bag?.find(i=>i.id===id&&i.kind===3316&&i.qty===1);
 if(!book||!bookRate(recipe))return null;
 return {...recipe,book:{id,slot:book.slot,bound:!!book.bound},bound:!!(recipe.bound||book.bound),
  base_rate_bp:recipe.rate_bp,rate_bp:recipe.book_rate_bp};
}
function bookNotice(r){
 return '格 '+(r.book.slot+1)+' · 合成之书 ×1'+(r.book.bound?'（绑定）':'')+
  ' · 原成功率 '+r.base_rate_bp/100+'%\n成功或失败均消耗书。'+(r.book.bound?'失败重试仍继承绑定。':'');
}
function mixSummary(data,r){
 const h=r.heritage,t=data.techniques[r.tier-1];
 const room=id=>Math.max(0,200-(data.list?.find(p=>p.id===id)?.level??0));
 const a=room(r.main),b=room(r.sub),projections=[];
 if(a)projections.push('主 Lv.'+r.train_main);
 if(b)projections.push('副 Lv.'+r.train_sub);
 if(a&&b)projections.push('双亲 Lv.'+r.train_both);
 const remaining=id=>{
  const p=data.list?.find(p=>p.id===id);
  return p?.next_xp?Math.max(0,p.next_xp-p.xp):'满级';
 };
 const next=data.dex.recipes.filter(q=>q.main===r.kind||q.sub===r.kind);
 const lines=[
  '技艺 '+r.tier+' · 经验 '+t.xp+' · '+(t.boost?'前档加成 · ':'')+'成功率 '+r.rate_bp/100+'%',
  ...(r.book?[bookNotice(r)]:[]),
  '本次 '+r.cost+' GP · '+(r.guaranteed?'两次失败，本次必成':'已失败 '+r.misses+' 次，第三次必成'),
  '均级 '+h.average+' + 培养 '+h.training+' = '+(h.average+h.training)+' · 基础补足 '+h.support+'（上限 '+h.limit+'）',
  '培养进度　主 '+h.main_percent+'%　副 '+h.sub_percent+'%',
  r.level===h.limit?'已达出生等级上限':'升级还需经验　主 '+remaining(r.main)+'　副 '+remaining(r.sub),
  ...trainingSummary(r,a,b),
  r.level===h.limit||!projections.length?'继续培养不会提高出生等级':'升一级后再合　'+projections.join(' / '),
  '主系合成 '+r.mix_count+' 次 · '+(r.bound?'产物绑定':'可交易')+(r.prior_bound?'（继承此前绑定）':''),
  '成功消耗双亲，经验 +2。'+(r.guaranteed?'':'失败保留双亲，经验 +1，重试 '+r.retry_cost+' GP。'),
 ];
 if(next.length)lines.push('已知后续 · '+[...new Set(next.map(q=>data.names[q.kind]))].join('、'));
 return lines.join('\n');
}
const life=p=>!p.petrified&&p.hp>0;
function careSupplies(g,p){
 const scroll=p?.place==='pocket'&&p.petrified;
 const living=p?.place==='team'&&life(p)&&(p.effective_hp??p.hp)>0;
 if(!living&&!scroll)return [];
 return (g.bag||[]).filter(i=>i.id&&i.qty>0&&(scroll?i.kind===8115:g.economy?.items?.[i.kind]?.medicine))
  .sort((a,b)=>a.slot-b.slot);
}
const petName=(data,kind)=>data?.names?.[kind]||'宠物 #'+kind;
const {glassesKind,glassesLeft,glassesTime}=typeof module==='object'&&module.exports?require('./collection.js'):root.RemakeCollection;
const beltName='宠物腰带';
function gearLabel(p){
 if(p?.gear?.kind===glassesKind)return '精确护镜(1阶) · 准确 +7 · 剩余 '+glassesTime(p.gear);
 return p?.gear?.kind===1330?beltName+' +3 力量':'未穿腰带';
}
function glassesReason(p,item){
 if(!p)return '请选择宠物。';
 if(p.place==='vault')return '请先从仓库取出。';
 if(!life(p))return '请先复活宠物。';
 if(p.gear?.kind)return '只有一个装备位，请先卸装。';
 if(p.origin!=='合成')return '只有合成宠可穿护镜。';
 if(p.place!=='pocket')return '请先将合成宠收入口袋。';
 if(!item?.id||item.qty!==1||!(glassesLeft(item)>0))return '请选择背包中的精确护镜。';
 return '';
}
function gearNote(p,item){
 const worn=p?.gear;
 if(worn?.kind===glassesKind)return gearLabel(p)+' · '+(worn.bound?'护镜绑定':'护镜未绑定')+
  '\n'+(life(p)&&p.place==='team'?'在线出战中，正在计时':'计时暂停')+'，到期自动移除。卸下后放回背包首个空格。';
 const why=glassesReason(p,item);
 return (worn?.kind?beltName+' · '+(worn.bound?'腰带绑定':'腰带未绑定')+'。':'')+
  (why||'已选背包格 '+(item.slot+1)+'，剩余 '+glassesTime(item)+'。')+
  '\n精确护镜(1阶) · 准确 +7 · 仅存活出战时在线计时，15 小时到期移除。';
}
function battle(p){
 return {level:p.effective_level??p.level,hp:p.effective_hp??p.hp,maxHP:p.effective_max_hp??p.max_hp,
  mp:p.effective_mp??p.mp,maxMP:p.effective_max_mp??p.max_mp};
}
function levels(p,showBoth=false){
 return '实际 Lv.'+p.level+(p.effective_level!=null&&(showBoth||p.effective_level!==p.level)?' · 有效 Lv.'+p.effective_level:'');
}
const ownerRequired=p=>p.owner_required??Math.max(1,p.level-2);
// Mirror combat.enemyStats and combat.strike for a selected monster only.
// This is the chance per normal strike, not a range or line-of-sight check.
function combatOdds(p,m){
 if(!p?.attributes||!Number.isInteger(m?.level)||m.level<1||!(m.hp>0)||m.state==='dead')return {};
 const foe=4+Math.floor(m.level/3),chance=(aim,dex)=>Math.max(55,Math.min(98,90+2*(aim-dex)));
 return {hit:chance(p.attributes.aim,foe),dodge:100-chance(foe,p.attributes.dex)};
}
function comparison(data,p,ref,enemy){
 if(!p||!ref||p.id===ref.id)return [];
 const view=v=>{
  const e=battle(v),a=v.attributes,odds=combatOdds(v,enemy);
  return [
   (v.focus?'['+v.focus+']':'')+petName(data,v.kind),places[v.place]+(v.slot+1)+' · '+(v.sex||'？'),
   (v.origin||'来源未记')+' · '+v.state,(v.protected?'保护':'未保护')+(v.bound?' · 绑定':' · 未绑定'),
   v.level+' / '+e.level,v.level>e.level?'Lv.'+ownerRequired(v):'已解限',
   v.hp+'/'+v.max_hp,v.mp+'/'+v.max_mp,e.hp+'/'+e.maxHP,e.mp+'/'+e.maxMP,
   (v.iv>0?'+':'')+(v.iv||0)+'%',a.power+' / '+a.dex,a.aim+' / '+a.luck,a.base+'～'+(a.base+a.spread),
   a.armor,a.reach+' 格 / '+a.cooldown_ms/1000+' 秒',odds.hit==null?'—':odds.hit+'% / '+odds.dodge+'%',
   v.innate?v.innate.level+' 阶 / '+v.innate.mp+' MP':'—',
   v.gear?.kind===glassesKind?'护镜 '+glassesTime(v.gear):v.gear?.kind===1330?'腰带':'—'
  ];
 };
 const current=view(p),baseline=view(ref);
 return ['宠物','位置','来历','限制','实际/有效','解限主人','实际 HP','实际 MP','出战 HP','出战 MP','成长','力量/敏捷','准确/幸运',
  '攻击底数','护甲','距离/间隔','命中/回避','天赋/耗魔','装备'].map((key,i)=>[key,current[i],baseline[i]]);
}
function attributes(p){
 const a=p.attributes;
 if(!a)return '';
 return '\n力量 '+a.power+'　敏捷 '+a.dex+'　准确 '+a.aim+'　幸运 '+a.luck+
  '\n攻击底数 '+a.base+'～'+(a.base+a.spread)+'　护甲 '+a.armor+'\n普攻 '+a.reach+' 格'+'　间隔 '+a.cooldown_ms/1000+' 秒';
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
function signature(data,recipe,version,net){
 const s=net?.state;
 if(s&&(!net.connected||!s.ready||net.busy||s.world.game.version!==version))return null;
 if(data.list?.some(p=>(p.protected||p.gear?.kind)&&(p.id===recipe?.main||p.id===recipe?.sub)))return null;
 return recipe?.allowed&&data.near?JSON.stringify([version,data.mix_skill,recipe,net?.generation,net?.contact?.revision,
  s?.epoch,s?.entry_generation,s?.world?.player?.id]):null;
}
// Slot buttons are persistent. A drag carries no pet IDs outside the page.
// Only an active local gesture matching the current owner's snapshot can write.
class PetSlots {
 constructor(pets){
  this.pets=pets;
  const {make}=pets.ui;
  const node=this.node=make('div','pet-slots');
  this.note=make('small','pet-drop-note');
  this.note.setAttribute('role','status');
  node.append(make('small','','点宠物再点空格可移动。拖到已占格会交换。'),this.note);
  this.sections={};
  for(const [place,count] of Object.entries(capacity)){
   const section=make('details','pet-slots-'+place),title=make('summary');
   const grid=make('div');grid.className='pet-slot-grid';
   section.open=place!=='vault';
   const cells=Array.from({length:count},(_,slot)=>{
    const card=make('button'),hp=make('small');
    card.type='button';card.className='pet-slot-cell';
    Object.assign(card.dataset,{place,slot});
    card.append(hp);grid.append(card);
    card.onpointerdown=()=>{this.press=this.capture(place,slot)};
    card.onclick=e=>{
     const start=e.detail?this.press:this.capture(place,slot);
     this.press=null;
     if(!this.current(start)||start.place!==place||start.slot!==slot)return this.expired();
     if(start.id){
      // R32–34. Never swap, release, or move a stored pet on double-click.
      if(e.detail===2&&place!=='vault'&&start.selected===start.id){
       const to=place==='team'?'pocket':'team';
       const pet=this.at(place,slot);
       if(!life(pet)&&pets.openCare?.(pet))return;
       if(to==='team'&&!life(pet))return this.setNote('这只宠物无法出战，请先复活。');
       const dest=destination(pets.data.list,pet,to,{validity:{},value:''},false);
       if(!dest)return this.setNote(places[to]+'已满，请先腾出空格。');
       return this.transfer(start,to,dest.slot,true);
      }
      pets.list.value=start.id;pets.list.onchange();
      this.setNote('已选择 '+petName(pets.data,pets.selected().kind),{selectionId:start.id});
     }else if(start.selected)this.transfer(start,place,slot);
     else this.setNote('请先选择宠物。');
    };
    card.ondragstart=e=>{
     const start=this.press;this.press=null;
     if(!this.current(start)||!start.id||start.place!==place||start.slot!==slot){
      this.expired();return e.preventDefault();
     }
     this.drag=start;e.dataTransfer.effectAllowed='move';
     e.dataTransfer.setData('application/x-lrmm-pet','move');
     this.setNote(place==='pocket'?'拖动中 · 拖到主副格配对，拖到宠物格交换。':'拖动中 · 已占格将与原格交换。');
    };
    card.ondragover=e=>{
     if(!this.drag)return;
     e.preventDefault();e.dataTransfer.dropEffect='move';
    };
    card.ondrop=e=>{
     if(!this.drag)return;
     e.preventDefault();
     const start=this.drag;this.drag=null;
     this.transfer(start,place,slot);
    };
    card.ondragend=()=>{
     if(this.drag)this.setNote('已取消移动。');
     this.drag=null;
     for(const b of pets.rack?.children||[])delete b.dataset.over;
    };
    return {card,hp};
   });
   section.append(title,grid);node.append(section);
   this.sections[place]={section,title,cells};
   section.ontoggle=()=>{if(section.open&&pets.data)this.draw(place)};
  }
 }
 // Selection follows the picker. Transfer requests survive selection changes
 // but stop describing a relevant action once either instance leaves the roster.
 setNote(text,{selectionId,transferIds}={}){
  this.selectionId=selectionId;
  this.transferIds=transferIds;
  this.note.textContent=text;
  this.note.hidden=!!selectionId;
  this.onNote?.(selectionId?'':text);
 }
 clear(){
  this.press=this.drag=this.release=null;this.setNote('');
  for(const [place,{section,title,cells}] of Object.entries(this.sections)){
   section.open=place!=='vault';title.textContent=places[place];
   for(const cell of cells){
    this.pets.ui.clearFace(cell);cell.hp.textContent='';
    delete cell.card.dataset.state;delete cell.card.dataset.id;delete cell.card.dataset.protected;cell.card.removeAttribute('aria-label');
    cell.card.title='';cell.card.draggable=false;cell.card.setAttribute('aria-pressed','false');
   }
  }
 }
 at(place,slot){return this.pets.data?.list?.find(p=>p.place===place&&p.slot===slot)}
 capture(place,slot){
  const {game,version,list}=this.pets,{net}=game,s=net.state;
  if(!net.connected||net.busy||net.gameOp?.id||!s?.ready||s.world.game.version!==version)return;
  return {place,slot,id:this.at(place,slot)?.id,selected:list.value,version,actor:s.world.player.id,
   generation:net.generation,epoch:s.epoch,entry:s.entry_generation};
 }
 current(start){
  if(!start)return false;
  const now=this.capture(start.place,start.slot);
  return !!now&&Object.keys(start).every(k=>start[k]===now[k]);
 }
 expired(){this.setNote('操作中或状态已改变，请重新选择。')}
 // Dropping onto a parent edits the local draft only. Consume the gesture
 // before validation, so a second drop can never fall through to a swap.
 parentDrop(select){
  const start=this.drag;this.drag=null;
  if(!this.current(start)||!start.id)return this.expired();
  const p=this.at(start.place,start.slot);
  if(p.place!=='pocket')return this.setNote('请先将亲宠收入口袋。');
  if(p.protected)return this.setNote('已保护，无法作为亲宠。');
  if(!life(p))return this.setNote('请先复活，再拖入合成格。');
  if(p.gear?.kind)return this.setNote('请先卸下宠物装备。');
  this.pets.asParent(select,p);
  this.setNote(this.pets.main.value&&this.pets.sub.value?'双亲已选，点「合成」查看预览。':'请再选另一只亲宠。');
 }
 transfer(start,place,slot,release=false){
  if(!this.current(start))return this.expired();
  const pets=this.pets,p=pets.data.list.find(p=>p.id===(start.id||start.selected));
  if(!p||!Object.hasOwn(capacity,place)||!Number.isInteger(slot))return this.expired();
  const dest=destination(pets.data.list,p,place,{validity:{},value:String(slot+1),valueAsNumber:slot+1},pets.vaultReady());
  if(!dest){
   this.setNote(!pets.vaultReady()&&(place==='vault'||p.place==='vault')?'请先到马吉利塔与仓库管理员交谈。':
    place==='team'&&!life(p)||p.place==='team'&&this.at(place,slot)&&!life(this.at(place,slot))?'这只宠物无法出战，请先复活。':'目标格不可用，请重选。');
   return;
  }
  pets.list.value=p.id;pets.list.onchange();
  const target=(dest.other?'交换至':'移至')+places[place]+(slot+1);
  this.setNote('上次请求将'+petName(pets.data,p.kind)+target+' · 请核对操作回执。',
   {transferIds:dest.other?[p.id,dest.other.id]:[p.id]});
  this.release=release?{id:p.id,place,slot}:null;
  pets.game.net.game('pet_'+place,{target:p.id,slot});
 }
 refresh(){
  if(this.selectionId&&this.pets.selected()?.id!==this.selectionId)this.setNote('');
  if(this.transferIds?.some(id=>!this.pets.data.list.some(p=>p.id===id)))this.setNote('');
  for(const [place,{section,title}] of Object.entries(this.sections)){
   const size=this.pets.data.list.filter(p=>p.place===place).length;
   title.textContent=places[place]+' '+size+'/'+capacity[place]+(size===capacity[place]?' · 已满，可指定交换':'');
   if(section.open)this.draw(place);
  }
 }
 draw(place){
  const {ui}=this.pets;
  for(const [slot,cell] of this.sections[place].cells.entries()){
   const {card,hp}=cell,p=this.at(place,slot);
   const label=p?this.pets.label(p):places[place]+(slot+1)+' · 空格';
   if(p){
    const atlas=root.FIELD_ITEM_ASSETS;
    const frame=atlas?.frames[(life(p)?0:8)+p.race];
    if(frame&&!this.cores){
     this.cores=new Image();
     this.cores.src=atlas.atlas;
    }
    ui.showFace(cell,p.id,p.kind,frame&&this.cores,frame,label);
    card.dataset.id=p.id;
    card.dataset.state=p.state||'';
    card.dataset.protected=String(!!p.protected);
   }else{
    ui.clearFace(cell);delete card.dataset.state;delete card.dataset.id;delete card.dataset.protected;
   }
   ui.set(hp,p?(life(p)?'Lv.'+p.level:'待复活'):String(slot+1));
   card.setAttribute('aria-label',label);card.title=label;
   card.draggable=!!p;
  }
  this.highlight();
 }
 highlight(){
  const id=this.pets.list.value;
  if(this.selectionId&&this.selectionId!==id)this.setNote('');
  for(const {section,cells} of Object.values(this.sections)){
   if(!section.open)continue;
   for(const {card} of cells){
    const next=String(!!id&&card.dataset.id===id);
    if(card.getAttribute('aria-pressed')!==next)card.setAttribute('aria-pressed',next);
   }
  }
 }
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
  this.members=new Set();
  this.list.onchange=()=>{
   const p=this.selected();
   this.members=new Set(p?.place==='team'&&life(p)?[p.id]:[]);
   this.cancel();this.paint();
  };
  this.main=select('main','合成主宠');this.sub=select('sub','合成副宠');
  this.book=select('book','首试使用合成之书');
  this.bookRow=line('用书',this.book);
  this.supply=select('supply','选择背包药水或石化宠物复活卷，按格位指定');
  this.supplyRow=line(this.supply,button('pet-administer','使用',()=>this.administer()));
  this.glasses=select('glasses-list','背包中的精确护镜，按格位选择');
  this.slot=make('input','pet-slot');
  Object.assign(this.slot,{type:'number',min:1,max:80,placeholder:'首空'});
  this.slot.setAttribute('aria-label','宠物目标格');
  this.slot.oninput=()=>this.paint();
  const action=(key,title)=>button('pet-'+key,title,()=>this.act(key));
  const grant=kind=>button('pet-grant-'+kind,'',()=>game.net.game('pet_grant',{target:String(kind)}));
  const service=button('pet-approach','',()=>{
   const key=game.net.contact?.target;
   if(key?.startsWith('mixer:'))game.npcs.approach(key);
   else game.npcs.locate('pet');
  });
  this.panel=make('div','pet-panel');
  this.slots=new PetSlots(this);
  this.open=button('pet-open','宠物',()=>{game.panel.scrollTop=this.panel.offsetTop-54});
  el('battle-approach').parentElement.append(this.open);
  const dialog=make('div','pet-review');
  this.review=make('div','pet-review-detail');
  dialog.append(make('b','','确认使用以下双亲尝试合成？'),this.review,line(
   button('pet-cancel','取消',()=>{this.cancel();this.paint()}),button('pet-confirm','确认合成',()=>this.mix(true))));
  this.unlockReview=make('div','pet-unprotect-review');
  this.unlockDetail=make('p','pet-unprotect-detail');
  this.unlockReview.append(make('b','','解除这只宠物的保护？'),this.unlockDetail,line(
   button('pet-unprotect-cancel','取消',()=>this.cancel()),
   button('pet-unprotect-confirm','确认解除',()=>this.protect(true))));
  this.careNote=make('small','pet-care-note');
  this.careCancel=button('pet-care-cancel','取消护理',()=>{
   this.cancel();this.slots.setNote('已取消护理。');this.overview?.();
  });
  this.rack=make('div','pet-parent-rack');
  this.rack.setAttribute('role','group');this.rack.setAttribute('aria-label','合成主副格和个体保护');
  for(const key of ['main','sub']){
   const drop=button('pet-drop-'+key,'',()=>{
    const p=this.selected();
    if(!p||p.place!=='pocket')return this.slots.setNote('请点选或拖入口袋中的宠物。');
    if(p.protected)return this.slots.setNote('已保护，无法作为亲宠。');
    this.asParent(this[key]);
   });
   drop.ondragover=e=>{
    if(!this.slots.drag)return;
    e.preventDefault();e.dataTransfer.dropEffect='move';drop.dataset.over='true';
   };
   drop.ondragleave=()=>delete drop.dataset.over;
   drop.ondrop=e=>{
    delete drop.dataset.over;
    if(!this.slots.drag)return;
    e.preventDefault();this.slots.parentDrop(this[key]);
   };
   this.rack.append(drop);
  }
  this.rack.append(button('pet-drop-clear','清空',()=>{
   this.cancel();this.main.value=this.sub.value='';this.paint();this.slots.setNote('已清空主副格，宠物仍在口袋。');
  }),button('pet-protect','保护这只',()=>this.protect(false)));
  const status=make('div','pet-status');status.setAttribute('role','status');
  this.panel.append(line(service,button('pet-assistant','找合成助手',()=>game.npcs.locate('assistant'))),
   line(button('pet-sources','核心图鉴',()=>this.dex.open('sources')),
    button('pet-books','连续合成',()=>this.dex.open('recipes'))),
   make('small','pet-location'),make('b','pet-starter'),line(grant(2),grant(85)),
   make('small','pet-pity'),make('strong','pet-count'),this.slots.node,line(this.list),
   // Keep the main actions above the variable-height selection details.
   line('目标格',this.slot,action('team','出战'),action('pocket','口袋'),action('vault','仓库')),
   make('small','pet-transfer'),this.careNote,line(action('revive',''),action('scroll','复活卷'),this.careCancel),this.supplyRow,
   line(action('attack','单宠攻击'),action('move','单宠移动'),action('follow','归队')),
   make('small','pet-orders'),make('div','pet-vitals'),make('small','pet-talent'),
   make('small','pet-gear-note'),line(this.glasses,action('glasses','穿护镜')),
   line(action('hp','补 HP'),action('mp','补 MP'),action('equip','穿腰带'),action('unequip','卸腰带')),
   make('small','pet-stock'),make('strong','pet-skill'),make('small','pet-route'),
   line(button('pet-as-main','选中宠作主',()=>this.asParent(this.main)),
    button('pet-as-sub','选中宠作副',()=>this.asParent(this.sub)),button('pet-reverse','对调主副',()=>this.reverse())),
   line('主',this.main),line('副',this.sub),this.bookRow,make('div','pet-preview'),
   button('pet-mix','核对合成',()=>this.mix(false)),dialog,this.unlockReview,status);
  const group=make('details','pet-groups');
  this.groupMove=button('pet-group-move','编组移动',()=>this.groupWalk());
  this.groupNote=make('small','pet-group-note');
  this.groupNote.setAttribute('role','status');
  this.groupCount=make('summary','','出战编组');
  group.append(this.groupCount,make('small','','Shift 点宠物或头像追加。右键拖框选择，配合 Shift 追加。也可 Shift 左拖选择，配合 ⌘ 追加。'),
   line(button('pet-group-all','全选出战宠',()=>this.selectMembers(this.team().map(p=>p.id))),
    button('pet-group-clear','清空选择',()=>this.selectMembers([])),this.groupMove));
  for(const n of [1,2,3])group.append(line(
   button('pet-group-save-'+n,'保存 '+n+' · Ctrl+Alt+'+n,()=>this.selectGroup(n,true)),
   button('pet-group-use-'+n,'调用 '+n+' · Alt+'+n,()=>this.selectGroup(n))));
  group.append(this.groupNote);
  this.panel.insertBefore(group,this.panel.querySelector('#pet-orders').nextSibling);
  root.addEventListener('blur',()=>{
   if(this.slots.drag)this.slots.setNote('已取消拖动。');
   this.cancel();this.paint();
  });
  this.dex=new root.RemakeCollection.Collection(game,ui,this.panel);
  game.panel.append(this.panel);
  this.cards=Array.from({length:3},()=>{
   const card=root.BattleHUD.createCard(el('battle-hud'));
   card.card.setAttribute('role','button');card.card.tabIndex=0;
   card.card.onclick=e=>{
    if(e.shiftKey){this.selectMembers([card.card.dataset.id],true);return}
    this.list.value=card.card.dataset.id;this.list.onchange();this.open.click();this.overview?.();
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
  this.reference=null;this.data=this.version=null;this.cancel();this.dex.clear();this.slots.clear();
  this.members.clear();this.groups={};this.groupNote.textContent='';this.groupCount.textContent='出战编组';
  this.open.hidden=this.panel.hidden=true;
  for(const select of [this.list,this.main,this.sub,this.glasses,this.book,this.supply])select.replaceChildren();
  this.supplyStamp=this.supplyFor=null;this.supplyRow.hidden=true;
  this.bookStamp=null;this.bookRow.hidden=true;
  this.glassesStamp=null;el('pet-gear-note').textContent='';
  this.slot.value='';
  for(const key of ['starter','count','vitals','talent','preview','skill','stock','pity','status','transfer','orders','location','route','grant-2','grant-85','revive'])el('pet-'+key).replaceChildren();
  for(const card of this.cards){
   card.card.hidden=true;delete card.card.dataset.id;
   for(const key of ['name','state','hp','mp','xp'])card[key].replaceChildren();
   for(const key of ['hp','mp','xp'])card[key].style.removeProperty('--fill');
  }
 }
 cancel(){
  this.pending=null;this.walk=null;this.ui.el('pet-review').hidden=true;
  if(this.review)this.review.textContent='';
  this.unlock=this.care=null;
  if(this.unlockReview){
   this.unlockReview.hidden=true;this.unlockDetail.textContent='';
   this.careCancel.hidden=this.careNote.hidden=true;this.careNote.textContent='';
  }
  if(this.slots){
   this.slots.press=this.slots.drag=null;
   for(const b of this.rack?.children||[])delete b.dataset.over;
  }
  delete this.game.world.canvas.dataset.petMove;
 }
 name(kind){return petName(this.data,kind)}
 tag(m){
  const owner=m.mine?'宠'+(m.slot+1):m.owner+'的宠物';
  if(!m.hp)return owner+' · 待复活';
  const species=this.data?.names?.[m.kind]||(!m.mine&&this.dex.publicNames?.get(m.kind));
  return owner+' · '+(species||this.name(m.kind));
 }
 title(p){return (p.focus?'['+p.focus+']':'')+this.name(p.kind)}
 gear(p){
  const time=glassesTime(p?.gear);
  return {time,label:gearLabel(p),short:time?'准 +7\n'+time:p?.gear?.kind?'力 +3':'空装备位'};
 }
 syncGlasses(bag){
  const items=bag.filter(i=>i.kind===glassesKind&&i.id&&i.qty===1&&glassesLeft(i)>0).sort((a,b)=>a.slot-b.slot);
  const stamp=JSON.stringify(items);
  if(stamp===this.glassesStamp)return;
  this.glassesStamp=stamp;
  const old=this.glasses.value,first=!this.glasses.options.length||this.glasses.disabled;
  const options=items.map(i=>{
   const o=this.ui.make('option','','格 '+(i.slot+1)+' · '+glassesTime(i)+(i.bound?' · 绑定':' · 未绑定'));
   o.value=i.id;
   Object.assign(o.dataset,{id:i.id,slot:i.slot,kind:i.kind,wornMs:i.worn_ms||0,remainingMs:glassesLeft(i),bound:!!i.bound});
   return o;
  });
  const prompt=this.ui.make('option','',items.length?'选择护镜 · 剩余时间':'背包中没有精确护镜');
  prompt.value='';
  this.glasses.replaceChildren(prompt,...options);
  this.glasses.disabled=!items.length;
  // Never silently substitute the item now occupying a previously chosen slot.
  this.glasses.value=items.some(i=>i.id===old)?old:first&&items.length===1?items[0].id:'';
 }
 selectedGlasses(){return this.game.w?.game.bag?.find(i=>i.id===this.glasses?.value)}
 syncSupplies(g,p){
  const items=careSupplies(g,p);
  this.supplyRow.hidden=!items.length;
  const owner=p&&[p.id,p.place,p.slot].join('/');
  const stamp=JSON.stringify([owner,items]);
  if(stamp===this.supplyStamp)return;
  const old=this.supplyFor===owner?this.supply.value:'';
  this.supplyFor=owner;this.supplyStamp=stamp;
  const prompt=this.ui.make('option','',p?.petrified?'选择石化复活卷':'选择分级药水');
  prompt.value='';
  this.supply.replaceChildren(prompt,...items.map(i=>{
   const d=g.economy.items[i.kind],m=d.medicine;
   const label=m?m.stat.toUpperCase()+' +'+m.amount:d.name;
   const o=this.ui.make('option','','格 '+(i.slot+1)+' · '+label+' ×'+i.qty+(i.bound?' · 绑定':''));
   o.value=i.id;o.title=d.name+' #'+i.kind;
   Object.assign(o.dataset,{kind:i.kind,slot:i.slot,qty:i.qty});
   return o;
  }));
  this.supply.value=items.some(i=>i.id===old)?old:'';
 }
 administer(){
  const p=this.selected(),id=this.supply.value;
  if(!p||!id||this.game.net.gameOp?.id||this.supplyFor!==[p.id,p.place,p.slot].join('/'))return;
  if(!careSupplies(this.game.w.game,p).some(i=>i.id===id))return;
  this.cancel();
  this.game.economy.useItem(id,p.id);
 }
 syncBooks(bag,recipe){
  const books=bag.filter(i=>i.kind===3316&&i.qty===1&&i.id).sort((a,b)=>a.slot-b.slot);
  this.bookRow.hidden=!books.length;
  const rate=bookRate(recipe);
  const pair=[this.main.value,this.sub.value].join('/');
  const stamp=JSON.stringify([pair,rate,books]);
  if(stamp===this.bookStamp)return;
  const old=this.bookPair===pair?this.book.value:'';
  this.bookStamp=stamp;this.bookPair=pair;
  this.book.disabled=!rate;
  const prompt=rate?'不用书 · 首试可提升至 '+rate/100+'%':recipe?'仅首次且未满 100% 可用':'先选择合成双亲';
  const options=books.map(i=>{
   const o=this.ui.make('option','','格 '+(i.slot+1)+' · 合成之书 1.3 倍'+(i.bound?' · 绑定':''));
   o.value=i.id;return o;
  });
  this.book.replaceChildren(new Option(prompt,''),...options);
  this.book.value=rate&&books.some(i=>i.id===old)?old:'';
 }
 quote(recipe){
  return bookQuote(recipe,this.book?.value,this.game.w?.game.bag);
 }
 ownerRequired(p){return ownerRequired(p)}
 odds(p,enemy){return combatOdds(p,enemy)}
 comparison(p,ref,enemy){return comparison(this.data,p,ref,enemy)}
 label(p){return places[p.place]+(p.slot+1)+' · '+this.title(p)+(p.sex?' '+p.sex:'')+' '+levels(p)+(p.bound?' · 绑定':'')+
  (p.protected?' · 已保护':'')+(life(p)?'':' · '+(p.state||'待复活'))}
 selected(){return this.data?.list?.find(p=>p.id===this.list.value)}
 sync(w){
  const data=w.game.pets;
  if(!data){if(this.data)this.clear();return}
  const {put,make,set,el}=this.ui;
  if(this.members.size&&[...this.members].some(id=>{
   const before=this.data?.list.find(p=>p.id===id);
   return !data.list.some(p=>p.id===id&&p.place==='team'&&p.slot===before?.slot&&life(p));
  })){
   this.members.clear();this.cancel();this.groupNote.textContent='出战成员变动，请重新选择。';
  }
  const starter=this.data?.granted===false&&data.granted&&data.list.length===1&&data.list[0].place==='pocket';
  this.data=data;this.dex.data=data;this.dex.allow();this.open.hidden=this.panel.hidden=false;
  this.syncGlasses(w.game.bag||[]);
  if(this.version!==w.game.version){
   this.version=w.game.version;
   this.dex.update(data);
   const rows=[...(data.list||[])].sort(compare);
   for(const select of [this.list,this.main,this.sub]){
    const old=select.value;
    const choices=select===this.list?rows:rows.filter(p=>p.place==='pocket');
    const options=choices.map(p=>{
     const o=make('option','',this.label(p));o.value=p.id;
     o.disabled=select!==this.list&&!!p.protected;o.dataset.protected=String(!!p.protected);
     Object.assign(o.dataset,{id:p.id,state:p.state,focus:p.focus||"",sex:p.sex||"",origin:p.origin||"",mixCount:p.mix_count||0,kind:p.kind,place:p.place,slot:p.slot,hp:p.hp,mp:p.mp,
      maxHp:p.max_hp,maxMp:p.max_mp,level:p.level,xp:p.xp,nextXp:p.next_xp??'',
      effectiveLevel:p.effective_level??p.level,effectiveHp:p.effective_hp??p.hp,effectiveMp:p.effective_mp??p.mp,
      effectiveMaxHp:p.effective_max_hp??p.max_hp,effectiveMaxMp:p.effective_max_mp??p.max_mp,bonus:p.bonus,iv:p.iv||0,
      gear:p.gear?.kind||0,gearId:p.gear?.id||'',gearBound:!!p.gear?.bound,wornMs:p.gear?.worn_ms||0});
     return o;
    });
    select.replaceChildren(new Option(select===this.list?'请选择宠物':'选择素材',''),...options);
    select.value=choices.some(p=>p.id===old&&(select===this.list||!p.protected))?old:'';
   }
   if(starter){this.list.value=data.list[0].id;this.slots.sections.pocket.section.open=true}
   const moved=this.slots.release;
   this.slots.release=null;
   if(moved&&this.list.value===moved.id&&this.slots.at(moved.place,moved.slot)?.id===moved.id){
    this.list.value='';this.members.clear();this.cancel();
    this.slots.setNote('已移至'+places[moved.place]+(moved.slot+1));
   }
   this.slots.refresh();
   set(el('pet-count'),Object.keys(places).map(k=>places[k]+' '+rows.filter(p=>p.place===k).length+'/'+capacity[k]).join('　'));
   const streak=Object.entries(data.pity||{}).filter(([,n])=>n>0).map(([k,n])=>this.name(k)+' '+n);
   set(el('pet-pity'),'核心连续未掉次数 · '+(streak.join('、')||'暂无')+'。初宠第 15 次、一般物种第 25–50 次、首领第 45 次、稀有核心第 100 次保底。');
  }
  for(const o of this.list.options){
   if(!o.value)continue;
   if(o.dataset.place!=='team')continue;
   if(o.dataset.gear===String(glassesKind))put(o,'wornMs',data.list.find(p=>p.id===o.value)?.gear?.worn_ms||0);
   const actor=w.pets?.find(p=>p.id===o.value);
   put(o,'cell',actor?.cell||'');put(o,'target',actor?.target||'');
  }
 }
 team(){
  return (this.data?.list||[]).filter(p=>p.place==='team'&&life(p)).sort(compare);
 }
 selectMembers(ids,append=false){
  if(!this.data||!this.game.net.connected||this.game.net.gameOp?.id)return;
  this.cancel();
  const team=this.team();
  this.members=new Set(team.filter(p=>ids.includes(p.id)||(append&&this.members.has(p.id))).map(p=>p.id));
  this.list.value=this.members.size===1?[...this.members][0]:'';
  this.game.field?.combine([...this.members],append&&this.game.field.mode==='hero');
  this.paint();
 }
 groupKey(index){
  const {installationId}=this.game.net,id=this.game.w.player.id;
  if(/^[0-9a-f]{32}$/.test(installationId)&&/^[0-9]+$/.test(id))return 'lrmm.groups.v1.'+installationId+'.'+id+'.'+index;
 }
 selectGroup(index,save=false){
  if(![1,2,3].includes(index)||!this.data||!this.game.net.connected||this.game.net.gameOp?.id)return;
  const key=this.groupKey(index);
  let group=this.groups[index];
  const team=this.team();
  if(save){
   this.cancel();
   group=this.groups[index]=team.filter(p=>this.members.has(p.id)).map(p=>[p.id,p.slot]);
   let stored=false;
   if(key)try{root.localStorage.setItem(key,JSON.stringify(group));stored=true}catch{}
   this.groupNote.textContent='第 '+index+' 组'+(group.length?'已保存 '+group.length+' 只':'已清空')+(stored?'':'（仅本次）');
   this.paint();return;
  }
  if(!group&&key)try{group=JSON.parse(root.localStorage.getItem(key))}catch{}
  const valid=Array.isArray(group)&&group.length>0&&group.length<=3&&
   group.every(r=>Array.isArray(r)&&r.length===2&&team.some(p=>p.id===r[0]&&p.slot===r[1]))&&
   new Set(group.map(r=>r[0])).size===group.length;
  this.selectMembers(valid?group.map(r=>r[0]):[]);
  this.groupNote.textContent=valid?'已选择第 '+index+' 组。':'编组为空或成员已变动，请重新保存。';
 }
 groupWalk(){
  const members=this.team().filter(p=>this.members.has(p.id)).map(p=>p.id);
  if(!members.length||!this.game.net.connected||this.game.net.gameOp?.id)return;
  if(members.length>1&&!this.game.net.state?.features?.includes('pet_group_move'))return;
  const toggle=!this.walk;
  this.cancel();
  if(toggle){
   this.walk={members};
   this.game.world.canvas.dataset.petMove='group';
  }
  this.paint();
 }
 vaultReady(){
  return this.data?.vault_near&&this.game.npcs.authorized('storage','storage');
 }
 // A paid revival and an unlock stay tied to the selected instance, not
 // merely the visible pocket cell. Neither gesture changes the pairing.
 openCare(p){
  if(!this.data.near||!this.game.npcs?.authorized('pet','pet','pet_revive')||p!==this.selected()||life(p)||p.place==='vault')return false;
  const start=this.slots.capture(p.place,p.slot);
  if(!start||start.id!==p.id)return false;
  this.cancel();
  this.care={start,fee:this.data.revive_cost,contact:this.game.net.contact?.revision};
  this.careNote.textContent=this.label(p)+'。请选择复活方式，取消不扣费。';
  this.careCancel.hidden=this.careNote.hidden=false;
  this.slots.setNote('待复活 · 请先核对宠物与费用。');
  this.jump?.('pet-list');this.careCancel.focus({preventScroll:true});
  return true;
 }
 careCurrent(){
  const c=this.care;
  return c&&this.slots.current(c.start)&&c.fee===this.data.revive_cost&&c.contact===this.game.net.contact?.revision&&
   this.data.near&&this.game.npcs.authorized('pet','pet','pet_revive')&&!life(this.selected());
 }
 protect(confirmed){
  const p=this.selected(),start=p&&this.slots.capture(p.place,p.slot);
  const accepted=confirmed&&p?.protected&&this.unlock&&this.slots.current(this.unlock);
  this.cancel();
  if(!start||start.id!==p.id)return;
  if(confirmed){
   if(accepted)this.game.net.game('pet_unprotect',{target:p.id,confirm:true});
  }else if(p.protected){
   this.unlock=start;
   this.unlockDetail.textContent=this.label(p)+'。解除后可用于合成，未绑定的宠物也可交易。';
   this.unlockReview.hidden=false;
  }else this.game.net.game('pet_protect',{target:p.id});
 }
 act(key){
  const p=this.selected(),{game}=this;
  if(!p||game.net.gameOp?.id)return;
  if((key==='revive'||key==='scroll')&&this.care&&!this.careCurrent())return this.cancel();
  const fields={target:p.id};
  if(key==='glasses'){
   const item=this.selectedGlasses();
   if(glassesReason(p,item))return;
   fields.other=item.id;
  }
  if(key==='revive'){
   if(!this.data.near||!game.npcs.authorized('pet','pet','pet_revive')||life(p)||p.place==='vault')return;
   fields.price=String(this.data.revive_cost);
  }
  if(places[key]){
   const dst=destination(this.data.list,p,key,this.slot,this.vaultReady());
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
  if(walk?.members){
   if(walk!==this.walk)return;
   this.cancel();this.paint();
   const members=this.team().filter(p=>this.members.has(p.id)).map(p=>p.id);
   if(!this.game.net.connected||this.game.net.gameOp?.id||members.length!==walk.members.length||
      members.some((id,i)=>id!==walk.members[i]))return;
   if(members.length===1)this.game.world.move('pet_move',{target:members[0],x,y});
   else if(this.game.net.state?.features?.includes('pet_group_move'))this.game.world.move('pet_group_move',{members,x,y});
   return;
  }
  const p=this.selected();
  if(!walk||walk!==this.walk||walk.target!==p?.id||p.place!=='team'||!life(p))return;
  this.cancel();this.paint();
  this.game.world.move('pet_move',{target:p.id,x,y});
 }
 asParent(select,p=this.selected()){
  if(!p||p.place!=='pocket'||p.protected||this.game.net.gameOp?.id)return;
  this.cancel();select.value=p.id;
  const other=select===this.main?this.sub:this.main;
  if(other.value===p.id)other.value='';
  this.paint();
 }
 reverse(){
  if(this.game.net.gameOp?.id)return;
  this.cancel();
  [this.main.value,this.sub.value]=[this.sub.value,this.main.value];
  this.paint();
 }
 mix(confirmed){
  const {el}=this.ui,recipe=this.quote(preview(this.data,this.main.value,this.sub.value));
  const token=signature(this.data,recipe,this.version,this.game.net);
  if(!token||this.game.net.gameOp?.id)return this.cancel();
  if(confirmed){
   const current=token===this.pending;
   this.cancel();
   if(current&&this.game.npcs.authorized('pet','pet')){
    const fields={target:recipe.main,other:recipe.sub,price:String(recipe.cost),amount:recipe.rate_bp,confirm:true};
    if(recipe.book)fields.key=recipe.book.id;
    this.game.net.game('pet_mix',fields);
   }
   return;
  }
  this.cancel();this.pending=token;this.paint();
  if(this.review){
   const parent=(role,id)=>{
    const p=this.data.list.find(x=>x.id===id);
    return role+' · '+this.label(p)+' · 成长 '+(p.iv||0)+'%';
   };
   this.review.textContent=[parent('主',recipe.main),parent('副',recipe.sub),
    '→ '+this.name(recipe.kind)+' · '+levels(recipe,true)+(recipe.bound?' · 产物绑定':''),
    '主系合成 '+recipe.mix_count+' 次 · 额外力量 +'+recipe.bonus+' · 个体成长另定',
    '技艺 '+recipe.tier+' · 本次扣除 '+recipe.cost+' GP · 成功率 '+recipe.rate_bp/100+'%',
    ...(recipe.book?[bookNotice(recipe)]:[]),
    recipe.guaranteed?'本次必成。':'失败后同方向重试 '+recipe.retry_cost+' GP，第三次必成。',
    '成功消耗双亲，产物进入主格。随机失败保留双亲，费用照扣。',
    ...trainingSummary(recipe).slice(0,1)].join('\n');
  }
  el('pet-review').hidden=false;el('pet-confirm').focus();
 }
 paint(){
  if(!this.data)return;
  const {el,set,put}=this.ui,{game,data}=this,w=game.w,op=game.net.gameOp;
  const p=this.selected(),onField=p?.place==='team'&&life(p),active=p&&p.place!=='vault';
  const allow=(key,ok)=>{el('pet-'+key).disabled=!!op?.id||!ok};
  const qty=kind=>(w.game.bag||[]).reduce((n,i)=>n+(i.kind===kind?i.qty:0),0);
  if((this.unlock&&(!p?.protected||!this.slots.current(this.unlock)))||(this.care&&!this.careCurrent()))this.cancel();
  if(this.walk&&(op?.id||(!this.walk.members&&(!onField||p.id!==this.walk.target))))this.cancel();
  this.slots?.highlight();this.profile?.();
  if(this.groupCount){
   set(this.groupCount,'出战编组 · 已选 '+this.members.size+' 只');
   this.groupMove.hidden=this.members.size>1&&!game.net.state?.features?.includes('pet_group_move');
   this.groupMove.disabled=!this.members.size||!!op?.id;
   set(this.groupMove,this.walk?.members?'取消移动':'编组移动');
  }
  for(const [slot,c] of this.cards.entries()){
   const r=data.list?.find(r=>r.place==='team'&&r.slot===slot);
   c.card.hidden=!r;
   if(!r){delete c.card.dataset.id;continue}
   const actor=w.pets?.find(a=>a.id===r.id);
   put(c.card,'id',r.id);
   root.BattleHUD.paintCard(c,{name:this.title(r),slot:slot+1,...battle(r),
    chosen:this.members?.has(r.id)||p?.id===r.id,state:!life(r)?r.state||'待复活':actor?.target?'攻击中':actor?.moving?'移动中':'待命'});
   c.xp.hidden=!r.next_xp;
   if(r.next_xp)root.BattleHUD.meter(c.xp,'实际 Lv.'+r.level,r.xp,r.next_xp);
  }
  const care=game.npcs.authorized('pet','pet','pet_revive');
  const key=game.net.contact?.target,recovery=key==='mixer:42';
  const mixer=key?.startsWith('mixer:')&&game.net.contact.branch==='pet';
  const message=care?(recovery?'这里仅可恢复宠物':'复活、合成与阅读已开启'):
   mixer?'走近后停稳，即可'+(recovery?'恢复宠物':'办理宠物服务'):'复活、合成可找 057 合成助手 (119,108) 或阿澜';
  set(el('pet-location'),message+' · '+(this.vaultReady()?'仓库已开启':'存取请找仓库管理员'));
  set(el('pet-approach'),mixer?'靠近'+(game.npcs.person?.name||'宠物服务员'):w.map==='057'?'寻找修灯人阿澜':'前往 057');
  el('pet-approach').disabled=care;
  el('pet-assistant').disabled=care;
  set(el('pet-starter'),data.granted?'新手宠物已领':'新手宠物 · 限选一只，领取后进入口袋');
  for(const k of [2,85]){
   set(el('pet-grant-'+k),'领取'+this.name(k));allow('grant-'+k,!data.granted);
  }
  const e=p&&battle(p);
  set(el('pet-vitals'),p?this.title(p)+' · '+p.state+' · 实际 Lv.'+p.level+' · 经验 '+(p.level>=200?'满级':p.xp+'/'+(p.next_xp??'待同步'))+
   '\n有效 Lv.'+e.level+' · HP '+e.hp+'/'+e.maxHP+'　MP '+e.mp+'/'+e.maxMP+
   (p.level!==e.level?'\n受主人等级限制 · 实际 HP '+p.hp+'/'+p.max_hp+'　MP '+p.mp+'/'+p.max_mp+
    '\n主人 Lv.'+ownerRequired(p)+' 起可按当前实际等级出战。':'')+
   attributes(p)+
   '\n'+p.role+' · '+p.affinity+' · 成长 '+(p.iv>0?'+':'')+(p.iv||0)+'% · 有效力量修正 '+(p.power_bonus||0)+
   (p.core_pity?'\n核心 '+p.core_rate+'‰ · 第 '+p.core_pity+' 次必出':'\n合成取得')+'\n主系合成 '+(p.mix_count||0)+' 次 · 额外力量 +'+p.bonus+' · '+gearLabel(p)+
   (p.gear?.kind===glassesKind?' · 宠物':' · ')+(p.bound?'绑定':'未绑定')+
   (p.protected?' · 已保护，不能合成或交易':'')+(active?'':' · 请先取出'):'请选择要操作的宠物。');
  set(el('pet-talent'),p?.innate?'天赋 · '+root.RemakeAdventure.innateText(p.innate)+'\n'+
   (p.innate.level<7?'实际 Lv.'+p.innate.level*15+' 升阶':'已满阶')+' · 出战后按 I 施放':'');
  allow('attack',onField&&game.enemy());allow('follow',onField);allow('move',onField);
  set(el('pet-move'),this.walk?'取消移动':'单宠移动');
  el('pet-move').setAttribute('aria-pressed',String(!!this.walk));
  set(el('pet-orders'),this.walk?.members?'点击距主人 12 格内的地面，整组同时移动。Esc 取消。':this.walk?'点地面指挥'+this.name(p.kind)+'，距主人最多 12 格。Esc 取消。':'单宠攻击使用已选中的怪物。右键队伍头像可单独指挥，按反引号恢复全队。');
  const swaps=[];
  for(const key in places){
   const dest=destination(data.list,p,key,this.slot,this.vaultReady());
   allow(key,dest);
   if(dest?.other)swaps.push(this.label(dest.other));
  }
  set(el('pet-transfer'),swaps.length?'目标已占，操作将交换 · '+swaps.join('、'):'留空选首个空格。指定已占格可交换。');
  set(el('pet-revive'),'复活 '+data.revive_cost+' GP');
  if(this.supply){
   this.syncSupplies(w.game,p);
   allow('administer',!!this.supply.value);
   set(el('pet-administer'),p?.petrified?'用卷':'喂药');
  }
  allow('revive',care&&active&&!life(p)&&data.near&&BigInt(w.player.gold)>=BigInt(data.revive_cost));
  allow('scroll',active&&!life(p)&&qty(434));
  allow('hp',active&&life(p)&&e.hp<e.maxHP&&qty(8344));
  allow('mp',active&&life(p)&&e.mp<e.maxMP&&qty(8345));
  allow('equip',active&&!p.petrified&&!p.gear?.kind&&qty(1330));allow('unequip',active&&p.gear?.kind);
  const glasses=this.selectedGlasses();
  set(el('pet-gear-note'),gearNote(p,glasses));
  set(el('pet-unequip'),p?.gear?.kind===glassesKind?'卸护镜':'卸腰带');
  allow('glasses',!glassesReason(p,glasses));
  set(el('pet-stock'),'背包 · 复活卷 ×'+qty(434)+'　HP 药 ×'+qty(8344)+'　MP 药 ×'+qty(8345)+'　腰带 ×'+qty(1330)+'　护镜 ×'+qty(glassesKind)+
   (qty(8115)?'　石化复活卷 ×'+qty(8115):''));
  set(el('pet-skill'),'定向合成 · 按 J 查看技艺与现状');
  const starter=data.dex?.recipes.find(r=>r.main===2&&r.sub===85);
  set(el('pet-route'),'先将两只存活且已卸装的宠物收入口袋。'+(starter?
   '推荐主'+this.name(starter.main)+' + 副'+this.name(starter.sub)+' → '+this.name(starter.kind)+'。':
   '在北郊收集两种初宠，解锁后可查看配方。'));
  allow('as-main',p?.place==='pocket'&&!p.protected);allow('as-sub',p?.place==='pocket'&&!p.protected);
  if(this.rack){
   const guard=el('pet-protect');
   set(guard,p?.protected?'解除保护':'保护这只');
   guard.title=p?.protected?'解除后可作为亲宠或参与交易，绑定限制仍生效':'防止误合成或交易，不改变对比、绑定与出战。';
   guard.setAttribute('aria-pressed',String(!!p?.protected));
   allow('protect',p);allow('drop-clear',this.main.value||this.sub.value);
   for(const [key,label] of [['main','主'],['sub','副']]){
    const b=el('pet-drop-'+key),v=data.list.find(q=>q.id===this[key].value);
    if(v)b.dataset.id=v.id;else delete b.dataset.id;
    set(b,label+(v?' · 口袋'+(v.slot+1):' · 拖入'));
    b.title=label+'宠 · '+(v?this.label(v):'拖入口袋宠，或选中后点此放入');
    allow('drop-'+key,true);
   }
  }
  allow('reverse',this.main.value&&this.sub.value);
  const base=preview(data,this.main.value,this.sub.value);
  if(this.book)this.syncBooks(w.game.bag||[],base);
  const r=this.quote(base);
  const token=signature(data,r,this.version,game.net);
  const mix=care&&!recovery;
  if(this.pending&&(!mix||this.pending!==token||op?.id))this.cancel();
  const required=r?.main_required_level&&r?.sub_required_level?
   '主宠需 Lv.'+r.main_required_level+' · 副宠需 Lv.'+r.sub_required_level+'（按实际等级）\n':'';
  set(el('pet-preview'),recovery?'这里可以恢复宠物。合成或阅读配方请找合成助手。':r?required+'→ '+this.name(r.kind)+' '+levels(r,true)+' · 额外力量 +'+r.bonus+
   '\n'+mixSummary(data,r)+'\n'+(r.reason||(!care?'请先和合成助手或阿澜交谈。':'双亲符合条件。成功后个体成长另定。')):
   !this.main.value||!this.sub.value?'先选主宠，再选副宠。':this.main.value===this.sub.value?'请选择两只不同的宠物。':'此方向暂无可用配方。');
  el('pet-mix').hidden=recovery;
  allow('mix',mix&&token&&!this.pending);
  const state=op?.id&&op.body?.action==='pet_mix'?'合成待核对，请勿重复提交。':'';
  set(el('pet-status'),w.player.gold+' GP · '+state+(op?.note||'等待操作'));
 }
}
if(typeof module==='object'&&module.exports)module.exports={mixSummary,trainingSummary,combatOdds,comparison,bookQuote,
 glassesLeft,glassesTime,glassesReason,gearNote,RemakePets,PetSlots,destination,preview,signature,careSupplies};
else root.RemakePets=RemakePets;
})(globalThis);
