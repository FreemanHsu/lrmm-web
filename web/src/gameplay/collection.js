/* Owner-only workshop and collection panels. Only an explicit confirmation
   of the currently displayed quote can initiate an inventory action. */
(function(root){
'use strict';
const parts={weapon:'武器',armor:'防具',gloves:'手套',helmet:'头盔',boots:'鞋靴',ring:'戒指',necklace:'项链',bracelet:'手镯'};
const qualities=['','普通','优秀','稀有','史诗','传说'];
const stats=values=>(values||[]).map((n,i)=>n?['力','敏','准','幸','HP','MP'][i]+' +'+n:'').filter(Boolean).join('  ');
const why={UPGRADE_MAX:'已达到 +10',MATERIAL_REQUIRED:'材料不足，绑定的任务补发不能用于加工',INSUFFICIENT_GOLD:'随身金币不足',FULL:'背包已满，请先腾出空格'};
const glassesKind=3306,glassesLife=54_000_000;
// Worn time comes from the inventory snapshot. Paused, offline and stored
// pets never spend duration just because this window remains open.
function glassesLeft(item){
 const used=item?.worn_ms??0;
 if(item?.kind!==glassesKind||!Number.isSafeInteger(used)||used<0)return null;
 return Math.max(0,glassesLife-used);
}
function glassesTime(item){
 const left=glassesLeft(item);
 if(left==null)return '';
 if(left>0&&left<1000)return left+' 毫秒';
 const s=Math.ceil(left/1000);
 return [Math.floor(s/3600),Math.floor(s/60)%60,s%60].map(n=>String(n).padStart(2,'0')).join(':');
}
const timedDetail=i=>i.kind===glassesKind?' · 剩余 '+(glassesTime(i)||'未知'):'';
const detail=i=>(i.upgrade?' +'+i.upgrade:'')+(i.misses?' · 连败 '+i.misses:'')+timedDetail(i);
function workshopCounter(game){
 const e=game.w?.game?.economy,c=game.net.contact;
 if(!e)return;
 if(c?.target?.startsWith('maker:')||c?.target?.startsWith('merchant:')){
  if(e.counter?.npc===c.target&&e.counter.revision===c.revision&&c.branch==='workshop'&&
     game.npcs.authorized(c.target,'workshop'))return e.counter;
 }else if(!game.npcs||game.npcs.authorized('shop','workshop'))return e.shop;
}
function current(q,game){
 const n=workshopCounter(game);
 return !!(q?.quote&&q.near&&game.w?.game?.version===q.version&&n?.near&&n.npc===q.npc&&
  (n.revision===undefined||n.revision===q.revision)&&q.expires>Date.now()+game.clockOffset&&game.net.connected);
}
function command(q,mode,key){
 const p=q?.[mode]?.[key];
 if(!p||p.code||!['craft','enhance'].includes(mode)||mode==='enhance'&&q.npc.startsWith('maker:'))return;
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
  this.title=make('summary','','工坊 · 制作与强化');
  panel.append(this.title,line(this.reload,this.mode),line(this.part,this.search),label,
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
  if(this.loading||!this.panel.open||!workshopCounter(this.game)?.near)return;
  const seq=++this.seq;
  const revision=this.game.net.contact?.revision;
  this.loading=true;this.approved=this.q=null;this.show();
  try{
   const q=await this.game.net.request('workshop');
   if(seq!==this.seq)return;
   if(revision===this.game.net.contact?.revision&&current(q,this.game))this.q=q;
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
  const {game,q}=this,near=workshopCounter(game)?.near,busy=!!game.net.gameOp?.id;
  const maker=!!game.net.contact?.target?.startsWith('maker:');
  if(this.mode.disabled!==maker){
   this.mode.disabled=maker;
   this.mode.options[1].hidden=this.mode.options[1].disabled=maker;
   if(maker)this.mode.value='craft';
   this.title.textContent=maker?'工坊 · 制作装备':'工坊 · 制作与强化';
  }
  const ok=current(q,game),mode=this.mode.value,p=q?.[mode]?.[this.choice.value];
  if(!ok||busy||!this.panel.open)this.approved=null;
  this.reload.disabled=this.loading||!near||busy;
  this.first.disabled=!ok||busy||!p||!!p.code;
  this.yes.hidden=this.no.hidden=!this.approved;this.first.hidden=!!this.approved;
  this.yes.disabled=!this.approved;
  if(!this.panel.open)return;
  let note='';
  if(this.loading)note='正在读取当前报价…';
  else if(!near)note='请先走近工坊并停稳。';
  else if(!ok)note=q?'库存或报价已变化，请重新查看。':'点击查看报价，读取配方和背包库存。';
  else if(!p)note=maker?'没有符合条件的装备。':'没有符合条件的装备。强化前请先卸下装备。';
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
   (p.focus?' · ['+p.focus+'] '+p.sex+' '+p.state:'')+' · 成长 '+(p.iv>0?'+':'')+(p.iv||0)+'% · 额外力量 +'+p.bonus+
   (p.bound?' · 绑定':'')+(p.protected?' · 已保护':''));
 }
 return lines.join('\n');
}
const races=['龙','恶魔','兽','鸟','虫','植物','神秘','机械'];
function sources(pets,dex,term){
 const seen=new Set(dex.pets.map(p=>p.kind));
 return pets.flatMap(p=>{
  const label='#'+p.kind+' '+p.name+' · '+races[p.race]+' · Lv.'+p.level+
   (seen.has(p.kind)?' · 已收录':' · 未收录');
  const maps=[...new Set((p.sites||[]).map(s=>s.map))];
  if(!label.includes(term)&&!maps.some(m=>m.includes(term)))return [];
  return [[String(p.kind),label+'\n'+(maps.length?'地图 '+maps.join('、'):p.core_pity?'暂无猎场记录':'无野外核心')]];
 });
}
function sourceDetail(p,misses){
 if(!p)return '点选宠物，查看核心掉落与巡逻参考点。';
 const lines=[p.name+' · '+races[p.race]+' · Lv.'+p.level];
 if(p.pet_reach)lines.push('作为宠物 · 普攻 '+p.pet_reach+' 格 · 基础间隔 '+p.pet_interval_ms/1000+' 秒');
 if(!p.core_pity)return lines.concat('合成限定 · 无野外核心，请查已知配方。').join('\n');
 lines.push('核心 '+p.core_rate+'‰ · 第 '+p.core_pity+' 次保底 · 已连续未掉 '+misses+' 次');
 if(p.practice_xp&&p.sites?.length)lines.push('击败它并分到经验时，每只参战未满级活宠至少得 '+p.practice_xp+' 经验。');
 if(!p.sites?.length)lines.push('暂无猎场记录。');
 else{
  lines.push('巡逻参考点（怪物会移动）');
  for(const s of p.sites)lines.push(s.map+'  ('+s.cell.join(', ')+')'+(s.boss?'  首领':'')+' ×'+s.count);
 }
 const t=p.core_rate/1000;
 const left=Math.max(1,p.core_pity-misses);
 const expected=t?(1-(1-t)**left)/t:left;
 const rarity=p.sites?.some(s=>s.boss)?'首领':p.core_rate<=5?'稀有':p.core_rate<=30?'少见':'常见';
 lines.push(rarity+' · 最迟再打 '+left+' 只，按当前倍率平均约 '+expected.toFixed(1)+' 只。掉落后重新计数。');
 return lines.join('\n');
}
function recipeDetail(data,key){
 const rows=data.dex.recipes,r=rows.find(x=>x.main+'+'+x.sub===key);
 if(!r)return '点选已知配方，查看双亲、持有情况与下一步。';
 const name=k=>data.names[k]||'#'+k;
 const parent=(role,kind,required)=>{
  const owned=(data.list||[]).filter(p=>p.kind===kind);
  const status=owned.map(p=>({team:'出战',vault:'仓库',pocket:'口袋'})[p.place]+(p.slot+1)+' Lv.'+p.level+
   (p.protected?' 已保护':'')+(p.petrified||!p.hp?' 待复活':p.level<required?' 待培养':p.gear?.kind?' 待卸装':''));
  return role+' '+name(kind)+' Lv.'+required+' · '+(status.join('、')||'未持有');
 };
 const lines=[parent('主',r.main,r.main_level),parent('副',r.sub,r.sub_level),'→ '+name(r.kind)+' · '+r.cost+' GP'];
 for(const next of rows.filter(x=>x.main===r.kind||x.sub===r.kind))
  lines.push('下一步 · 主 '+name(next.main)+' + 副 '+name(next.sub)+' → '+name(next.kind));
 if(r.tier){
  lines.push('技艺 '+r.tier+' · 本方向已失败 '+r.misses+' 次'+(r.prior_bound?' · 继承绑定':''));
  lines.push('再试每次 '+r.retry_cost+' GP · 最多再付 '+(r.cost+(2-r.misses)*r.retry_cost)+' GP');
  for(const q of rows.filter(x=>x.kind===r.main||x.kind===r.sub))
   lines.push('可先合成 · '+name(q.main)+' + '+name(q.sub)+' → '+name(q.kind));
 }
 return lines.join('\n');
}
const pct=bp=>bp/100+'%';
const pairKey=r=>r.main+'+'+r.sub;
function eligiblePair(data,r){
 const good=(kind,level)=>data.list.filter(p=>p.kind===kind&&p.level>=level&&p.place==='pocket'&&
  p.hp&&!p.petrified&&!p.protected&&!p.gear?.kind).sort((x,y)=>x.slot-y.slot);
 const a=good(r.main,r.main_level)[0],b=good(r.sub,r.sub_level).find(p=>p!==a);
 if(a&&b)return [a.id,b.id];
}
function directions(data,filter){
 return data.dex.recipes.filter(r=>filter===8||(filter===9?eligiblePair(data,r):r.race===filter));
}
function tierNote(rows,n){
 const t=rows[n-1],prev=rows[n-2],master=t.xp>=t.master;
 return ['产物基级 '+(n*20-19)+'～'+n*20+' · 基础上限 '+t.cap+'%',
  '经验 '+t.xp+' / '+t.master+(master?' · 已精通':' · 再得 '+(t.master-t.xp)+' 点精通'),
  prev?(t.boost?'已享受前档精通加成':'前档还差 '+(prev.master-prev.xp)+' 点，可提高本档成功率'):'本档精通后，提高下一档成功率',
  '成功 +2，失败 +1，经验最多 9999。'].join('\n');
}
// The journal only knows directions disclosed to this character. The public
// field guide may name a species but cannot supply a missing parent or recipe.
class Journal {
 constructor(dex){
  this.dex=dex;
  const {make,button,line}=dex.ui;
  this.node=make('div','mix-journal');
  this.sheet=make('div','mix-sheet');
  this.ranks=make('div','mix-ranks');
  this.filters=make('div','mix-filters');
  this.grid=make('div','mix-grid');
  this.note=make('div','mix-note');
  this.note.setAttribute('aria-live','polite');
  this.tabs=['合成等级','合成现状'].map((name,i)=>button('mix-tab-'+i,name,()=>this.show(i)));
  this.previous=button('mix-prev','▲',()=>{this.offset-=20;this.draw()});
  this.next=button('mix-next','▼',()=>{this.offset+=20;this.draw()});
  this.open=button('mix-book','图鉴与书架',()=>this.show(2));
  this.back=button('mix-back','返回技艺',()=>this.show(0));
  this.sheet.append(this.ranks,this.filters,this.grid,this.previous,this.next,...this.tabs);
  this.node.append(this.sheet,this.note,line(this.open,this.back));
  this.rows=Array.from({length:10},(_,i)=>{
   const b=button('mix-tier-'+(i+1),'',()=>{this.tier=i+1;this.draw()});
   b.append(make('span'),make('span'),make('span'));
   this.ranks.append(b);
   return b;
  });
  this.icons=[...races,'全部','齐备'].map((name,i)=>{
   const b=button('mix-race-'+i,i<8?'':name,()=>{this.filter=i;this.offset=0;this.draw()});
   b.title=i<8?name+'族产物':i===8?'全部已知方向':'双亲在口袋且符合培养、状态与装备要求';
   b.setAttribute('aria-label',b.title);
   if(i<8)b.style.backgroundPosition=-30*([19,20,14,17,16,18,21,15][i]-1)+'px 0';
   this.filters.append(b);
   return b;
  });
  this.reset();
 }
 reset(){
  this.tier=1;this.filter=8;this.offset=0;this.page=2;
  this.grid.replaceChildren();this.note.textContent='';
  for(const b of this.rows){
   b.removeAttribute('title');b.removeAttribute('aria-label');b.removeAttribute('aria-pressed');
   for(const span of b.children)span.textContent='';
  }
 }
 show(page){
  this.page=page;
  const book=page===2;
  this.sheet.hidden=this.open.hidden=this.note.hidden=book;
  this.back.hidden=this.dex.panel.hidden=!book;
  this.dex.panel.open=book;
  this.node.closest('.window-body')?.scrollTo(0,0);
  this.draw();
  if(book)this.dex.draw();
 }
 draw(){
  const data=this.dex.data;
  if(!data?.techniques||this.page===2)return;
  const status=this.page===1;
  this.sheet.dataset.status=String(status);
  this.ranks.hidden=status;
  this.filters.hidden=this.grid.hidden=this.previous.hidden=this.next.hidden=!status;
  this.tabs.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===this.page)));
  if(!status){
   this.rows.forEach((b,i)=>{
    const t=data.techniques[i],master=t.xp>=t.master;
    b.children[0].textContent=(t.boost?'↑':'')+pct(t.rate_bp);
    b.children[1].textContent=t.xp;
    b.children[2].hidden=!master;
    b.title=tierNote(data.techniques,i+1);
    b.setAttribute('aria-label','合成等级 '+(i+1)+' · '+b.title);
    b.setAttribute('aria-pressed',String(i+1===this.tier));
   });
   this.note.textContent=tierNote(data.techniques,this.tier);
   return;
  }
  this.icons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===this.filter)));
  const all=directions(data,this.filter);
  this.offset=Math.max(0,Math.min(this.offset,20*Math.floor((all.length-1)/20)));
  this.previous.disabled=!this.offset;
  this.next.disabled=this.offset+20>=all.length;
  this.grid.replaceChildren(...all.slice(this.offset,this.offset+20).map(r=>{
   const b=this.dex.ui.make('button'),index=r.kind+4,key=pairKey(r);
   b.type='button';b.dataset.key=key;
   b.title=data.names[r.main]+' + '+data.names[r.sub]+' → '+data.names[r.kind];
   b.setAttribute('aria-label',b.title);
   b.style.backgroundPosition=-40*(index%32)+'px '+(-40*Math.floor(index/32))+'px';
   b.dataset.ready=String(!!eligiblePair(data,r));
   b.onclick=()=>this.dex.selectRecipe(key);
   return b;
  }));
  const group=this.filter<8?races[this.filter]+'族':this.filter===8?'全部已知':'双亲齐备';
  this.note.textContent=group+' · '+all.length+' 个方向'+(all.length>20?' · 第 '+(1+this.offset/20)+' 页':'')+
   '\n按产物种族筛选，金圈表示双亲齐备。\n'+(all.length?'点头像查主副顺序、费用和下一步。':'可在 057 找合成助手读配方书。');
 }
}

class Collection {
 constructor(game,ui,parent){
  const {make,button,line}=ui;
  const panel=this.panel=make('details','compendium');
  this.title=make('summary','dex-progress','宠物与合成图鉴');
  const filter=this.filter=make('input','dex-filter');
  filter.type='search';filter.setAttribute('aria-label','查找图鉴');
  const kind=this.kind=make('select','dex-view');kind.setAttribute('aria-label','图鉴类别');
  options(kind,[['pets','已收录'],['sources','核心来源'],['recipes','已知配方']]);
  this.lineage=make('div','pet-lineage');
  this.list=make('ol','dex-records');this.hint=make('small','dex-clues');
  const volumes=this.volumes=make('select','dex-volumes');
  volumes.setAttribute('aria-label','选择配方书');
  this.read=button('dex-read','阅读',()=>{
   this.allow();
   if(!this.read.disabled)game.net.game('pet_read',{target:volumes.value});
  });
  this.game=game;this.ui=ui;
  filter.oninput=kind.onchange=()=>{this.focusKey=null;this.draw()};
  volumes.onchange=()=>this.allow();
  panel.ontoggle=()=>this.draw();
  this.journal=new Journal(this);
  this.choose=button('dex-pair','核对双亲',()=>{
   const r=this.recipe(),ids=r&&eligiblePair(this.data,r);
   if(ids)this.choosePair?.(ids);
  });
  this.mainSource=button('dex-main-source','主宠来源',()=>this.sourceFor('main'));
  this.subSource=button('dex-sub-source','副宠来源',()=>this.sourceFor('sub'));
  this.productSource=button('dex-product-source','产物来源',()=>this.sourceFor('kind'));
  this.tools=line(this.mainSource,this.subSource,this.productSource,this.choose);
  this.follow=make('div','dex-follow');
  this.shelf=make('strong','','配方书架 · 057 合成助手或阿澜');
  this.progress=make('small','dex-skill');
  panel.append(this.title,this.progress,line(kind,filter),this.lineage,this.tools,this.follow,this.list,this.shelf,
   make('small','','寻龙记、森林手记、年兽后篇和林海拾遗可免费读。选配方查双亲来源。'),line(volumes,this.read),this.hint);
  parent.append(panel);
 }
 clear(){
  this.follow?.replaceChildren();this.nextKey=null;
  this.journal.reset();this.focusKey=this.guide=this.loading=null;this.lineage.textContent='';
  this.publicNames=null;this.observed=false;
  this.panel.open=false;this.filter.value='';this.data=null;this.list.replaceChildren();
  this.volumes.replaceChildren();this.hint.textContent='';this.title.textContent='宠物与合成图鉴';
  this.read.disabled=true;this.key=null;this.progress.textContent='';
 }
 recipe(){
  return this.kind.value==='recipes'&&this.data?.dex.recipes.find(r=>pairKey(r)===this.focusKey);
 }
 selectRecipe(key){
  this.open('recipes');this.focusKey=key;this.details();
 }
 sourceFor(side){
  const r=this.recipe();
  if(!r)return;
  this.open('sources');this.focusKey=String(r[side]);this.filter.value=this.data.names[r[side]];this.draw();
 }
 open(view){
  this.launch?.(document.activeElement);this.journal.show(2);
  this.panel.open=true;this.kind.value=view;this.filter.value='';this.focusKey=null;
  if(view==='recipes'){
   const next=this.data?.books.find(b=>b.quest<0&&!b.read);
   if(next)this.volumes.value=String(next.quest);
   this.allow();
  }
  this.draw();
  this.panel.scrollIntoView({block:'start'});
 }
 // Other players show a public species, never their research or inventory.
 // One background attempt per character shares the ordinary guide request.
 observe(pets){
  if(!this.data||this.guide||this.loading||this.observed)return;
  if(pets.some(m=>!m.mine&&m.hp&&!this.data.names?.[m.kind]))return this.load();
 }
 async load(){
  this.observed=true;
  const request=this.loading=this.game.net.request('pet-guide');
  try{
   const result=await request;
   if(this.loading!==request)return;
   this.publicNames=new Map(result.pets.map(p=>[p.kind,p.name]));
   this.guide=result.pets;
  }catch{
   if(this.loading!==request)return;
   if(this.panel?.open&&this.kind.value==='sources')
    this.list.replaceChildren(this.ui.make('li','','读取失败，请重新打开图鉴。'));
  }finally{
   if(this.loading===request)this.loading=null;
  }
  if(this.guide&&this.panel?.open&&this.kind.value==='sources')this.draw();
 }
 allow(){
  const p=this.data?.books.find(b=>String(b.quest)===this.volumes.value);
  this.read.hidden=this.game.net.contact?.target==='mixer:42';
  this.read.disabled=!(p?.ready&&!p.read&&this.data.near&&this.game.npcs.authorized('pet','pet')&&this.game.net.connected&&!this.game.net.gameOp?.id);
 }
 update(data){
  this.data=data;
  if(!data?.dex||!data.books)return this.clear();
  const d=data.dex;
  this.progress.textContent='合成成就 '+data.mix_skill+'/10 · 按 J 查看分档经验。';
  this.journal.draw();
  if(this.panel.open)this.details();
  const key=JSON.stringify([d,data.books]);
  if(this.key!==key){
   this.key=key;
   this.title.textContent='图鉴 · 宠物 '+d.pets.length+'/'+d.total+' · 配方 '+d.recipes.length+'/'+d.recipes_total;
   options(this.volumes,data.books.map(v=>[String(v.quest),v.title+' · '+(v.read?'已收录':v.quest<0?'免费':v.ready?'可读':'完成任务 '+v.quest)]));
   this.hint.textContent=d.hints.map(h=>'Lv.'+h.level+' '+h.text).join('\n');
   this.draw();
  }
  this.allow();
 }
 details(){
  const key=this.focusKey,kind=Number(key);
  const r=this.recipe();
  this.tools.hidden=!r;
  const links=r?this.data.dex.recipes.filter(q=>q.main===r.kind||q.sub===r.kind):[];
  const next=links.map(pairKey).join('/');
  if(next!==this.nextKey){
   this.nextKey=next;
   this.follow.replaceChildren(...links.map(q=>{
    const b=this.ui.make('button','','继续 → '+this.data.names[q.kind]);
    b.type='button';b.onclick=()=>this.selectRecipe(pairKey(q));
    return b;
   }));
  }
  this.choose.disabled=!r||!eligiblePair(this.data,r);
  if(r)this.choose.title=this.choose.disabled?'双亲尚未齐备':'带入口袋中符合条件的首对双亲，核对后再确认';
  const value=this.kind.value==='sources'?sourceDetail(this.guide?.find(p=>p.kind===kind),this.data.pity?.[kind]||0):
   this.kind.value==='recipes'?recipeDetail(this.data,key):lineage(this.data,kind);
  if(value!==this.lineage.textContent)this.lineage.textContent=value;
 }
 draw(){
  if(!this.panel.open||!this.data)return;
  const wild=this.kind.value==='sources',term=this.filter.value.trim();
  this.filter.placeholder=wild?'名称、编号或地图':'名称或编号';
  this.details();
  if(wild&&!this.guide){
   this.list.replaceChildren(this.ui.make('li','','正在读取核心来源…'));
   if(!this.loading)this.load();
   return;
  }
  const lines=wild?sources(this.guide,this.data.dex,term):bookRows(this.data,this.kind.value,term);
  this.list.replaceChildren(...lines.map(([k,v])=>{
   const li=this.ui.make('li');li.dataset.key=k;
   const b=this.ui.make('button','',v);b.type='button';
   b.onclick=()=>{this.focusKey=k;this.details()};
   li.append(b);
   return li;
  }));
  if(!lines.length)this.list.append(this.ui.make('li','','暂无符合条件的记录。'));
 }
}
const api={glassesKind,glassesTime,glassesLeft,timedDetail,eligiblePair,directions,tierNote,races,Workshop,Collection,detail,parts,command,current,bookRows,lineage,sources,sourceDetail,recipeDetail};
if(typeof module==='object'&&module.exports)module.exports=api;
else root.RemakeCollection=api;
})(globalThis);
