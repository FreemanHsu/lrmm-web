/* Owner-only workshop and collection panels. Only an explicit confirmation
   of the currently displayed quote can initiate an inventory action. */
(function(root){
'use strict';
const parts={weapon:'武器',armor:'防具',gloves:'手套',helmet:'头盔',boots:'鞋靴',ring:'戒指',necklace:'项链',bracelet:'手镯'};
const qualities=['','普通','优秀','稀有','史诗','传说'];
const stats=values=>(values||[]).map((n,i)=>n?['力','敏','准','幸','HP','MP'][i]+' +'+n:'').filter(Boolean).join('  ');
const why={UPGRADE_MAX:'已达到 +10',MATERIAL_REQUIRED:'材料不足，绑定的任务补发不能用于加工',INSUFFICIENT_GOLD:'随身金币不足',FULL:'背包已满，请先腾出空格'};
const detail=i=>(i.upgrade?' +'+i.upgrade:'')+(i.misses?' · 连败 '+i.misses:'');
function current(q,game){
 const w=game.w;
 return !!(q?.quote&&q.near&&w?.game?.version===q.version&&w.game.economy?.shop?.near&&
  w.game.economy.shop.npc===q.npc&&q.expires>Date.now()+game.clockOffset&&game.net.connected);
}
function command(q,mode,key){
 const p=q?.[mode]?.[key];
 if(!p||p.code||!['craft','enhance'].includes(mode))return;
 return {target:key,npc:q.npc,quote:q.quote,price:String(p.fee),amount:p.next,confirm:true};
}
function options(n,rows){
 const prev=n.value;
 n.replaceChildren(...rows.map(([key,label])=>new Option(label,key)));
 if(rows.some(([key])=>key===prev))n.value=prev;
}
class Workshop {
 constructor(game,ui,parent){
  const {make,button,line}=ui;
  this.game=game;this.seq=0;
  const panel=make('details','workshop');
  this.panel=panel;
  const select=(id,label,change)=>{
   const n=make('select','work-'+id);
   n.setAttribute('aria-label',label);n.onchange=change;return n;
  };
  this.mode=select('mode','加工方式',()=>this.filter());
  options(this.mode,[['craft','制作'],['enhance','强化背包装备']]);
  this.part=select('part','装备部位',()=>this.filter());
  options(this.part,[['','全部部位'],...Object.entries(parts)]);
  this.search=make('input','work-search');
  this.search.type='search';this.search.placeholder='名称或编号';
  this.search.setAttribute('aria-label','查找装备');this.search.oninput=()=>this.filter();
  this.only=make('input','work-only');this.only.type='checkbox';this.only.onchange=()=>this.filter();
  const label=make('label');label.append(this.only,'只看可加工');
  this.choice=select('choice','装备',()=>{this.approved=null;this.show()});
  this.preview=make('div','work-preview');
  this.reload=button('work-refresh','查看报价',()=>this.load());
  this.first=button('work-review','核对材料',()=>this.review());
  this.yes=button('work-confirm','确认扣费',()=>this.pay());
  this.no=button('work-cancel','取消',()=>{this.approved=null;this.show()});
  this.note=make('small','work-note');this.note.setAttribute('role','status');
  panel.append(make('summary','','工坊 · 制作与强化'),line(this.reload,this.mode),line(this.part,this.search),label,
   line(this.choice),this.preview,this.note,line(this.first,this.no,this.yes));
  panel.ontoggle=()=>{this.approved=null;this.show()};
  parent.append(panel);this.clear();
 }
 clear(){
  ++this.seq;this.loading=false;this.q=this.approved=null;this.panel.open=false;
  this.search.value='';this.only.checked=false;this.mode.value='craft';this.part.value='';
  this.choice.replaceChildren();this.preview.textContent='';this.note.textContent='';this.show();
 }
 async load(){
  if(this.loading||!this.game.npcs.authorized('shop','workshop')||!this.game.w?.game?.economy?.shop?.near)return;
  const seq=++this.seq;
  this.loading=true;this.approved=this.q=null;this.show();
  try{
   const q=await this.game.net.request('workshop');
   if(seq!==this.seq)return;
   if(current(q,this.game))this.q=q;
  }catch{/* A stale request must never re-enable the previous preview. */}
  if(seq===this.seq){this.loading=false;this.filter()}
 }
 filter(){
  this.approved=null;
  const q=this.q,term=this.search.value.trim();
  const rows=Object.entries(q?.[this.mode.value]||{}).filter(([,p])=>{
   const d=q.items[p.kind];
   return (!this.only.checked||!p.code)&&(!this.part.value||d.part===this.part.value)&&
    (d.name.includes(term)||String(p.kind).includes(term));
  }).sort((a,b)=>q.items[a[1].kind].level-q.items[b[1].kind].level||a[1].kind-b[1].kind);
  options(this.choice,rows.map(([key,p])=>{
   const d=q.items[p.kind],i=this.game.w.game.bag?.find(x=>x.id===key);
   return [key,(i?'格 '+(i.slot+1)+' · ':'')+'Lv.'+d.level+' '+d.name+(i?detail(i):'')+' · '+qualities[d.quality]];
  }));
  this.show();
 }
 review(){
  if(current(this.q,this.game)&&!this.game.net.gameOp?.id)this.approved=command(this.q,this.mode.value,this.choice.value);
  this.show();
 }
 pay(){
  const {game,q}=this,cmd=this.approved;
  this.approved=null;
  if(cmd&&this.panel.open&&current(q,game)&&!game.net.gameOp?.id&&
     JSON.stringify(cmd)===JSON.stringify(command(q,this.mode.value,this.choice.value))){
   game.net.game(this.mode.value,cmd);
  }
  this.show();
 }
 show(){
  const {game,q}=this,near=game.w?.game?.economy?.shop?.near,busy=!!game.net.gameOp?.id;
  const ok=current(q,game),mode=this.mode.value,p=q?.[mode]?.[this.choice.value];
  if(!ok||busy||!this.panel.open)this.approved=null;
  this.reload.disabled=this.loading||!near||busy;
  this.first.disabled=!ok||busy||!p||!!p.code;
  this.yes.hidden=this.no.hidden=!this.approved;this.first.hidden=!!this.approved;
  this.yes.disabled=!this.approved;
  if(!this.panel.open)return;
  let note='';
  if(this.loading)note='正在读取当前报价…';
  else if(!near)note='请先靠近补给商人。';
  else if(!ok)note=q?'库存或报价已变化，请重新查看。':'点击查看报价，读取配方和背包库存。';
  else if(!p)note='没有符合条件的装备。强化前请先卸下装备。';
  else if(p.code)note=why[p.code]||'暂不可加工';
  else if(this.approved)note='确认后扣除所列金币和材料。'+(p.chance<100?'失败保留原强化等级，材料和费用不退。':'');
  else note='报价还剩 '+Math.ceil((q.expires-Date.now()-game.clockOffset)/1000)+' 秒。';
  if(this.note.textContent!==note)this.note.textContent=note;
  let text='';
  if(p&&ok){
   const d=q.items[p.kind],set=q.sets?.[d.set];
   const rows=[parts[d.part]+' · '+qualities[d.quality]+(d.template?' · 职业 '+['迪特','简','芬莉','波伊'][Number(d.template)]:''),
    '成功后 '+stats(p.stats)+(p.next?'  ·  +'+p.next:'')];
   if(set)rows.push(set.name+' · '+set.pieces+' 件 '+stats(set.stats));
   if(p.fee)rows.push(...p.needs.map(([k,n])=>q.items[k].name+' ×'+n+' · 可用 '+(q.available[k]||0)),
    p.fee+' GP · 成功率 '+p.chance+'% · '+(p.bound?'加工后绑定':'可交易'));
   if(p.pity)rows.push('连续失败 '+p.misses+' 次 · 第 '+p.pity+' 次必成');
   if(p.bound&&p.chance<100)rows.push('本次即使失败也会绑定。');
   text=rows.join('\n');
  }
  if(this.preview.textContent!==text)this.preview.textContent=text;
 }
}
function bookRows(data,mode,term){
 const name=k=>data.names[k]||'#'+k;
 const lines=mode==='pets' ? data.dex.pets.map(p=>
  [String(p.kind),name(p.kind)+' · Lv.'+p.level+' · '+p.role+' / '+p.affinity+
   (p.core_pity?' · 核心 '+p.core_rate+'‰，第 '+p.core_pity+' 次保底':' · 合成取得')]):
  data.dex.recipes.map(r=>[r.main+'+'+r.sub,'主 '+name(r.main)+' Lv.'+r.main_level+
   ' + 副 '+name(r.sub)+' Lv.'+r.sub_level+' → '+name(r.kind)+' · '+r.cost+' GP']);
 return lines.filter(([k,v])=>k.includes(term)||v.includes(term));
}
// Only the owner's disclosed recipes may identify parents or outcomes.
function lineage(data,kind){
 const entry=data?.dex?.pets.find(p=>p.kind===kind);
 if(!entry)return '点已收录宠物，查看已知谱系与持有个体。';
 const name=k=>data.names[k]||'#'+k;
 const lines=[name(kind)+' · '+(entry.core_pity?(kind===195?'稀有核心':'核心掉落'):'合成取得')];
 const known=data.dex.recipes.filter(r=>[r.kind,r.main,r.sub].includes(kind));
 for(const r of known)lines.push('主 '+name(r.main)+' + 副 '+name(r.sub)+' → '+name(r.kind));
 if(!known.length)lines.push('尚未收录关联配方。');
 const pets=(data.list||[]).filter(p=>p.kind===kind);
 lines.push('当前持有 '+pets.length+' 只');
 for(const p of pets){
  lines.push(({team:'出战',pocket:'口袋',vault:'仓库'})[p.place]+(p.slot+1)+' · Lv.'+p.level+
   ' · 成长 '+(p.iv>0?'+':'')+(p.iv||0)+'% · 额外力量 +'+p.bonus+(p.bound?' · 绑定':''));
 }
 return lines.join('\n');
}
class Collection {
 constructor(game,ui,parent){
  const {make,button,line}=ui;
  const panel=this.panel=make('details','compendium');
  this.title=make('summary','dex-progress','宠物与合成图鉴');
  const filter=this.filter=make('input','dex-filter');
  filter.type='search';filter.placeholder='名称或编号';filter.setAttribute('aria-label','查找已发现的图鉴');
  const kind=this.kind=make('select','dex-view');kind.setAttribute('aria-label','图鉴类别');
  options(kind,[['pets','宠物'],['recipes','有向配方']]);
  this.lineage=make('div','pet-lineage');
  this.list=make('ol','dex-records');this.hint=make('small','dex-clues');
  const volumes=this.volumes=make('select','dex-volumes');
  volumes.setAttribute('aria-label','选择配方书');
  this.read=button('dex-read','阅读',()=>{
   if(!this.read.disabled)game.net.game('pet_read',{target:volumes.value});
  });
  this.game=game;this.ui=ui;
  filter.oninput=kind.onchange=()=>this.draw();
  volumes.onchange=()=>this.allow();
  panel.ontoggle=()=>this.draw();
  panel.append(this.title,line(kind,filter),this.lineage,this.list,this.hint,make('strong','','配方书架 · 057 修灯人阿澜'),
   make('small','','收集双亲、完成任务或首次合成都能解锁配方。回阿澜处阅读已开放的书页，永久记入角色图鉴。'),line(volumes,this.read));
  parent.append(panel);
 }
 clear(){
  this.focusKind=null;this.lineage.textContent='';
  this.panel.open=false;this.filter.value='';this.data=null;this.list.replaceChildren();
  this.volumes.replaceChildren();this.hint.textContent='';this.title.textContent='宠物与合成图鉴';
  this.read.disabled=true;this.key=null;
 }
 allow(){
  const p=this.data?.books.find(b=>String(b.quest)===this.volumes.value);
  this.read.disabled=!(p?.ready&&!p.read&&this.data.near&&this.game.npcs.authorized('pet','pet')&&this.game.net.connected&&!this.game.net.gameOp?.id);
 }
 update(data){
  this.data=data;
  if(!data?.dex||!data.books)return this.clear();
  const d=data.dex;
  if(this.panel.open)this.lineage.textContent=lineage(data,this.focusKind);
  const key=JSON.stringify([d,data.books]);
  if(this.key!==key){
   this.key=key;
   this.title.textContent='图鉴 · 宠物 '+d.pets.length+'/'+d.total+' · 配方 '+d.recipes.length+'/'+d.recipes_total;
   options(this.volumes,data.books.map(v=>[String(v.quest),v.title+' · '+(v.read?'已收录':v.ready?'可读':'完成任务 '+v.quest)]));
   this.hint.textContent=d.hints.map(h=>'Lv.'+h.level+' '+h.text).join('\n');
   this.draw();
  }
  this.allow();
 }
 draw(){
  if(!this.panel.open||!this.data)return;
  const lines=bookRows(this.data,this.kind.value,this.filter.value.trim());
  this.lineage.hidden=this.kind.value!=='pets';
  this.lineage.textContent=lineage(this.data,this.focusKind);
  this.list.replaceChildren(...lines.map(([k,v])=>{
   const li=this.ui.make('li');li.dataset.key=k;
   if(this.kind.value==='pets'){
    const b=this.ui.make('button','',v);b.type='button';
    b.onclick=()=>{this.focusKind=Number(k);this.lineage.textContent=lineage(this.data,this.focusKind)};
    li.append(b);
   }else li.textContent=v;
   return li;
  }));
  if(!lines.length)this.list.append(this.ui.make('li','','暂无符合条件的记录。'));
 }
}
const api={Workshop,Collection,detail,parts,command,current,bookRows,lineage};
if(typeof module==='object'&&module.exports)module.exports=api;
else root.RemakeCollection=api;
})(globalThis);
