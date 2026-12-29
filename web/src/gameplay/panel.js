/* The shared battle controls and party cards consume the remake projection.
   An enemy selection is never an attack order or evidence of a hit. */
(function(root){
'use strict';
const el=id=>document.getElementById(id);
const make=(tag,id='',textContent='')=>Object.assign(document.createElement(tag),{id,textContent});
const set=(node,text)=>{if(node.textContent!==text)node.textContent=text};
const put=(node,key,value)=>{if(node.dataset[key]!==String(value))node.dataset[key]=value};
const distance=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
const project=cell=>root.WorldNavigation.gridToWorld(...cell);
const direction=(a,b)=>(Math.round(Math.atan2(b.x-a.x,b.y-a.y)/(Math.PI/4))+8)%8;
const attributes={str:'力量',dex:'敏捷',aim:'准确',luck:'幸运'};
const activity={patrol:'巡逻',alert:'警戒',chase:'追击',attack:'攻击',return:'返回',dead:'倒地'};
const live=m=>m.hp>0&&m.state!=='dead';
function targetLabel(m,target,solo,members){
 if(!m)return '附近没有可攻击的目标。';
 const order=members?.length?'组合目标':solo==='hero'?'主人目标':solo?'单宠目标':'普攻目标';
 const same=target?.id===m.id;
 const hp=m.name+' · '+activity[m.state]+' · HP '+m.hp+' / '+m.max_hp;
 if(!target||same)return (same?order:'选中')+' '+hp;
 // Compare instances even if two monsters share the same name.
 const previous=target.name===m.name?'另一只'+target.name:target.name;
 const hint=!members?.length&&solo&&solo!=='hero'?'选宠后点单宠攻击':'点普通攻击切换';
 return '预选 '+hp+'\n'+order+'仍是'+previous+'，'+hint;
}
function nearest(player,rows){
 return rows.reduce((a,b)=>!a||distance(player.cell,b.cell)<distance(player.cell,a.cell)?b:a,null);
}
function dropText(d,now){
 const seconds=t=>Math.max(0,Math.ceil((t-now)/1000));
 const owner=d.mine?'本人':d.protected>now?'保护 '+seconds(d.protected)+' 秒':'公开';
 return d.name+' ×'+d.qty+' · '+owner+' · '+seconds(d.expires)+' 秒后消失';
}
function dropFrame(kind,cores,offset){
 if(kind>100000){
  // it001 frames 8..15 are the grey ground cores. Race 0 is a dragon.
  const f=cores?.frames[8+cores.races[kind-100000]];
  return f&&{...f,atlas:cores.atlas,dx:f.dx-20,dy:f.dy-20};
 }
 const xy=offset?.match(/^(-?\d+)px (-?\d+)px$/);
 if(xy)return {atlas:'ui/items.png',sx:Math.abs(xy[1]),sy:Math.abs(xy[2]),dx:-16,dy:-16,w:32,h:32};
}
function patchList(node,rows,render){
 const old=new Map([...node.children].map(n=>[n.dataset.id,n]));
 for(const row of rows){
  let item=old.get(row.id);
  if(item)old.delete(row.id);
  else{
   item=make(node.tagName==='SELECT'?'option':'li');
   item.dataset.id=row.id;
   if(node.tagName==='SELECT')item.value=row.id;
   node.append(item);
  }
  put(item,'kind',row.kind);
  if(row.cell)put(item,'cell',row.cell);
  render(item,row);
 }
 for(const item of old.values())item.remove();
}
function line(...children){
 const row=make('div');row.className='game-line';row.append(...children);return row;
}
function button(id,text,action){
 const b=el(id)||make('button',id);
 b.textContent=text;b.onclick=action;return b;
}
function hitAt(hits,p){
 return hits.findLast(h=>p.x>=h.x&&p.y>=h.y&&p.x<h.x+h.w&&p.y<h.y+h.h&&(!h.contains||h.contains(p)));
}
function health(ctx,x,y,hp,max,color){
 ctx.fillStyle='#15222d';ctx.fillRect(x-28,y-1,56,7);
 ctx.fillStyle=color;ctx.fillRect(x-27,y,Math.round(54*hp/max),5);
}
// A portrait is bound to this slot's actual instance, including while its
// atlas is still loading. Peer sprites never drive the private HUD.
function clearFace(c){
 if(!c.face)return;
 c.face.image.removeEventListener('load',c.face.draw);
 c.face.canvas.remove();
 c.card.removeAttribute('title');
 c.face=null;
}
function showFace(c,actor,kind,image,frame,detail){
 if(!image)return clearFace(c);
 if(c.face?.actor===actor&&c.face.image===image){
  if(c.card.title!==detail)c.card.title=detail;
  return;
 }
 clearFace(c);
 c.card.title=detail;
 const canvas=make('canvas');
 canvas.className='party-portrait';
 canvas.width=canvas.height=32;
 canvas.dataset.actor=actor;canvas.dataset.kind=kind;
 canvas.setAttribute('aria-hidden','true');
 c.card.insertBefore(canvas,c.hp);
 function draw(){
  if(c.face?.canvas!==canvas||!image.naturalWidth)return;
  const {sx,sy,w,h}=frame||{sx:0,sy:0,w:image.naturalWidth,h:Math.min(image.naturalWidth,image.naturalHeight)};
  const scale=32/Math.max(w,h),width=Math.round(w*scale),height=Math.round(h*scale);
  const ctx=canvas.getContext('2d');
  ctx.drawImage(image,sx,sy,w,h,(32-width)>>1,(32-height)>>1,width,height);
 }
 c.face={actor,image,canvas,draw};
 if(image.naturalWidth)draw();
 else image.addEventListener('load',draw,{once:true});
}
class RemakeGame {
 constructor(world){
  this.world=world;this.net=world.transport;
  this.field=new root.FieldOrders.Field(this);
  this.mask=new WeakMap();this.highlighted=new WeakMap();this.items=new Map();
  this.images=new Map();this.companions=new Map();this.enemies=new Map();this.hits=[];
  const panel=this.panel=el('battle-panel'),team=el('battle-hud');
  this.card=root.BattleHUD.createCard(team);
  this.card.xp.id='game-xp';
  this.monsters=el('monster-list');this.drops=el('drop-list');
  this.monsters.setAttribute('aria-label','附近怪物');
  this.drops.setAttribute('aria-label','地面物品');
  this.monsters.onchange=()=>{this.focus=this.monsters.value;this.field.cancel();this.paint()};
  this.drops.onchange=()=>{this.field.cancel();this.paint()};
  const action=(a,fields)=>{this.field.cancel();this.net.game(a,fields)};
  const choose=button('battle-nearest','选最近',()=>{
   this.field.cancel();
   const row=this.closestEnemy();
   if(row){this.monsters.value=row.id;this.monsters.onchange()}
  });
  choose.removeAttribute('title');
  const attack=button('battle-attack','普通攻击',()=>this.field.attack());
  const stop=button('battle-stop','停止攻击',()=>this.field.stop());
  const rest=button('game-rest','休息',()=>action('rest'));
  const approach=button('battle-approach','靠近',()=>this.approach(this.enemy()));
  const pick=button('drop-pickup','拾取',()=>action('pickup',{target:this.drops.value}));
  const reach=button('drop-approach','靠近物品',()=>this.approach(this.drop()));
  const auto=button('game-auto','自动拾取',()=>action('auto'));
  auto.title='仅拾取本人所属、符合拾取条件的掉落';
  const gold=button('grant-gold','领取 1000 GP',()=>action('grant',{target:'gold'}));
  const check=button('game-check','再查回执',()=>this.net.checkGame());
  const retry=button('game-retry','按原操作号重提',()=>{
   if(this.net.gameOp?.absent&&confirm('原请求可能尚在处理。确认按原操作号提交完全相同的请求？'))this.net.retryGame();
  });
  const stats=make('div','game-stats');
  for(const key of Object.keys(attributes)){
   stats.append(button('stat-'+key,'',()=>action('stat',{target:key,amount:1})));
  }
  const bag=make('ul','game-bag');
  panel.replaceChildren(team,el('actor-health'),line(attack,stop,rest),line(this.monsters,choose),
   el('target-health'),line(approach,make('small','','主人 5 格 · 宠物见 T')),
   el('battle-status'),line(check,retry),el('combat-log'),
   line(this.drops),line(reach,pick,auto),line(make('b','game-gold'),gold),
   make('strong','game-points'),stats,make('strong','game-capacity'),bag);
  this.economy=new root.RemakeEconomy(this,{el,make,set,button,line});
  this.npcs=new root.RemakeConversations(this);
  this.pets=new root.RemakePets(this,{make,el,put,set,button,line,showFace,clearFace});
  this.adventure=new root.RemakeAdventure(this,{make,el,put,set,button,line});
  this.controls={attack,stop,rest,approach,choose,pick,reach,auto,gold,check,retry};
  panel.addEventListener('click',e=>{
   if(this.field.pending&&e.target.closest?.('button')!==stop)this.field.cancel();
  },true);
  panel.hidden=true;world.place.append(panel);
 }
 clear(retain=false){
  this.field.clear();
  this.npcs.end();
  this.adventure.clear(retain);this.economy.clear();this.pets.clear();this.companions.clear();
  this.w=null;this.focus=null;this.panel.hidden=true;this.hits=[];this.enemies.clear();
  this.monsters.replaceChildren();this.drops.replaceChildren();el('game-bag').replaceChildren();
  for(const id of ['battle-status','combat-log','game-gold','game-capacity','game-points','target-health','actor-health'])set(el(id),'');
  for(const key of Object.keys(attributes))set(el('stat-'+key),'');
  for(const n of ['name','state','hp','mp','xp'])set(this.card[n],'');
  for(const n of ['hp','mp','xp'])this.card[n].style.removeProperty('--fill');
  this.card.card.classList.remove('danger');
  clearFace(this.card);
  for(const card of this.pets.cards)clearFace(card);
  this.images.clear();
  this.mask=new WeakMap();this.highlighted=new WeakMap();this.items.clear();
  el('target-health').style.removeProperty('--target-hp');
  for(const n of ['auto','rest','gold'])set(this.controls[n],'');
  this.controls.auto.removeAttribute('aria-pressed');
  delete this.panel.dataset.target;delete this.panel.dataset.focus;delete this.panel.dataset.version;
  delete this.panel.dataset.fighter;delete this.panel.dataset.approaching;
 }
 closestEnemy(kind){
  return nearest(this.w.player,(this.w.monsters||[]).filter(m=>live(m)&&(kind===undefined||m.kind===kind)));
 }
 enemy(){return this.w.monsters?.find(m=>m.id===this.monsters.value&&live(m))}
 drop(){return this.w.drops?.find(d=>d.id===this.drops.value)}
 approach(row){
  if(row){
   const [x,y]=row.cell;
   this.world.move('move',{x,y});
  }
 }
 hit(p){return hitAt(this.hits,p)}
 click(hit,selectOnly){
  this.field?.cancel();
  if(hit.action==='person')return this.npcs.talk(hit.person);
  const isDrop=hit.action==='pickup',list=isDrop?this.drops:this.monsters;
  if(![...list.options].some(o=>o.value===hit.id))return;
  if(!isDrop)this.focus=hit.id;
  list.value=hit.id;this.paint();
  const row=isDrop?this.drop():this.enemy();
  if(selectOnly||!row)return;
  this.field.begin(row,isDrop);
 }
 sync(w,now){
  if(!w.game)return;
  const before=this.w;
  this.w=w;this.panel.hidden=false;this.clockOffset=(w.clock?.server_tick??Date.now())-Date.now();
  const enemies=(w.monsters||[]).filter(live),drops=w.drops||[];
  this.syncActors(this.enemies,enemies,now);
  const pets=[...(w.pets||[]).map(m=>({...m,owner:w.player.name,mine:true}))];
  for(const peer of Object.values(w.entities||{})){
   for(const m of peer.pets||[])pets.push({...m,owner:peer.name,mine:false});
  }
  this.syncActors(this.companions,pets,now);
  const seen=this.enemies;
  if(!seen.has(this.focus))this.focus=null;
  const old=this.monsters.value;
  patchList(this.monsters,enemies,(o,m)=>{
   put(o,'hp',m.hp);put(o,'stunned',!!m.stunned);put(o,'weakened',!!m.weakened);put(o,'state',m.state);
   set(o,'Lv.'+m.level+' '+m.name+' · '+distance(w.player.cell,m.cell)+' 格 ('+m.cell+')');
  });
  if(!seen.has(old)&&enemies.length)this.monsters.value=seen.has(w.game.target)?w.game.target:nearest(w.player,enemies).id;
  patchList(this.drops,drops,(o,d)=>{
   put(o,'locked',d.locked);put(o,'qty',d.qty);put(o,'mine',d.mine);put(o,'protected',d.protected);put(o,'expires',d.expires);
  });
  this.updateDrops();
  if(!w.game.economy&&(!before||before.game.version!==w.game.version)){
   patchList(el('game-bag'),w.game.bag||[],(item,b)=>{
    put(item,'qty',b.qty);put(item,'slot',b.slot);
    set(item,'格 '+(b.slot+1)+'　'+b.name+' ×'+b.qty);
   });
  }
  this.npcs.sync();this.economy.sync(w);this.pets.sync(w);this.adventure.sync(w);
  if(w.game.message&&(w.game.message!==before?.game.message||w.game.version!==before?.game.version)){
   const log=el('combat-log');
   log.prepend(make('div','',w.game.message));
   while(log.childElementCount>16)log.lastChild.remove();
  }
  this.field.step();
  this.paint();
  this.portraits(w);
 }
 portraits(w){
  const p=w.player,c=this.card,key='hero:'+p.type+':'+p.head;
  if(!this.images.has(key)&&Number.isInteger(p.type)&&Number.isInteger(p.head)){
   const image=new Image();
   image.src='character-creation/type'+p.type+'-head'+p.head+'-rgb565.png';
   this.images.set(key,image);
  }
  const details=(card,level,xp)=>[card.name.textContent,level,card.hp.textContent,card.mp.textContent,xp].filter(Boolean).join('\n');
  showFace(c,p.id,'hero',this.images.get(key),null,details(c,'',c.xp.textContent));
  for(const [slot,card] of this.pets.cards.entries()){
   const r=w.game.pets?.list?.find(pet=>pet.place==='team'&&pet.slot===slot);
   if(!r||card.card.hidden||card.card.dataset.id!==r.id){
    clearFace(card);
    continue;
   }
   const pack=root.GAMEPLAY_ASSETS[r.kind],step=pack?.clips['0:0']?.steps[0];
   const frame=step&&pack.textures[step.texture];
   const level='实际 Lv.'+r.level+' · 有效 Lv.'+(r.effective_level??r.level);
   const xp=r.next_xp?'经验 '+r.xp+' / '+r.next_xp:'满级';
   showFace(card,r.id,r.kind,frame&&this.sprite(r.kind),frame,details(card,level,xp));
  }
 }
 sprite(kind){
  const pack=root.GAMEPLAY_ASSETS[kind];
  // Several species use the same animation bank with duplicated PNGs.
  if(pack&&!this.images.has(kind))this.images.set(kind,this.atlas(pack.atlas,pack.source));
  return this.images.get(kind);
 }
 atlas(url,key=url){
  if(!this.images.has(key)){
   const image=new Image();image.src=url;this.images.set(key,image);
  }
  return this.images.get(key);
 }
 syncActors(actors,rows,now){
  const seen=new Set();
  for(const m of rows){
   seen.add(m.id);
   this.sprite(m.kind);
   const a=actors.get(m.id),to=project(m.cell);
   if(!a)actors.set(m.id,{pos:to,to,from:to,at:now-400,direction:0,row:m});
   else{
    if(a.to.x!==to.x||a.to.y!==to.y){
     a.from=a.pos;a.to=to;a.at=now;a.direction=direction(a.from,to);
    }
    a.row=m;
   }
  }
  for(const id of actors.keys())if(!seen.has(id))actors.delete(id);
 }
 updateDrops(){
  const now=Date.now()+this.clockOffset;this.nextDropUpdate=Date.now()+1000;
  for(const o of this.drops.options){
   const d=this.w.drops.find(d=>d.id===o.value);
   set(o,dropText(d,now)+' · '+distance(this.w.player.cell,d.cell)+' 格 ('+d.cell+')');
  }
 }
 paint(){
  if(!this.w)return;
  const {game:g,player:p,motion}=this.w,op=this.net.gameOp;
  const m=this.enemy(),target=this.enemies.get(g.target)?.row,c=this.controls,busy=!!op?.id;
  put(this.panel,'version',g.version);put(this.panel,'target',g.target||'');
  put(this.panel,'focus',this.focus||'');
  root.BattleHUD.paintCard(this.card,{name:p.name,level:p.level,hp:p.stats.hp,maxHP:g.max_hp,mp:p.stats.mp,maxMP:g.max_mp,
   state:g.rest?'休息中':g.members?.length?'组合攻击 '+g.members.length+' 员':g.solo&&g.solo!=='hero'?'单宠作战':target?'攻击 '+target.name:motion.moving?'移动中':'待命',slot:0,chosen:false});
  root.BattleHUD.meter(this.card.xp,'累计经验',p.experience,g.next_xp);
  set(el('actor-health'),p.stats.hp*3<=g.max_hp?'生命偏低，建议脱战休息。倒下后自动回 057 复活，扣除部分随身 GP。':'');
  const focus=el('target-health');
  set(focus,targetLabel(m,target,g.solo,g.members));
  const width=(m?100*m.hp/m.max_hp:0)+'%';
  if(focus.style.getPropertyValue('--target-hp')!==width)focus.style.setProperty('--target-hp',width);
  const pending=this.field.pending;
  set(el('battle-status'),pending?(pending.drop?'靠近后拾取':'靠近后攻击')+' · Esc 取消':op?.note||g.message||'单击怪物攻击，Shift 单击只选目标。');
  c.check.hidden=!busy||op.waiting;c.retry.hidden=!op?.absent;
  c.choose.disabled=c.approach.disabled=!m;
  c.attack.disabled=busy||!m;c.stop.disabled=busy||(!pending&&!g.target&&!g.skills?.casting);
  c.rest.disabled=c.auto.disabled=busy;
  set(c.rest,g.rest?'起身':'休息');set(c.auto,g.auto?'自动拾取 · 开':'自动拾取 · 关');
  if(c.auto.getAttribute('aria-pressed')!==String(g.auto))c.auto.setAttribute('aria-pressed',String(g.auto));
  this.drops.hidden=!this.drops.length;c.reach.disabled=!this.drop();c.pick.disabled=busy||!this.drop();
  c.gold.disabled=busy||!!g.grants?.gold;
  set(c.gold,g.grants?.gold?'新手金币已领':'领取 1000 GP');
  set(el('game-gold'),p.gold+' GP');
  set(el('game-points'),'属性 · 可用 '+g.points+' 点');
  for(const [key,name] of Object.entries(attributes)){
   const b=el('stat-'+key);
   set(b,name+' '+p.stats[key]+' ＋');b.disabled=busy||!g.points;
  }
  this.economy.paint();this.pets.paint();this.adventure.paint();
  this.field.paint();
  set(el('game-capacity'),'背包　'+(g.bag?.length||0)+' / 80');
 }
 queue(frame,now,label){
  if(!this.w)return;
  this.hits=[];this.tags=[];
  if(this.w.drops?.length&&Date.now()>=this.nextDropUpdate)this.updateDrops();
  const {ctx,camera}=this.world;
  this.economy.queue(ctx,camera,project,label,this.hits);
  this.adventure.queue(ctx,camera,project,label,this.hits);
  if(this.w.drops?.length)this.queueDrops(frame,label);
  this.queueActors(this.companions,frame,now,true);
  this.queueActors(this.enemies,frame,now,false);
 }
 drawSprite(image,f,x,y,hover){
  const {ctx}=this.world;
  if(hover){
   if(!this.highlighted.has(f))this.highlighted.set(f,root.WorldNPC.highlight(image,f));
   ctx.drawImage(this.highlighted.get(f),x-1,y-1);
  }else ctx.drawImage(image,f.sx,f.sy,f.w,f.h,x,y,f.w,f.h);
 }
 item(kind){
  if(!this.items.has(kind)){
   let offset;
   if(kind<=100000){
    // The shared item sheet is indexed by items.css. Read once per kind.
    const icon=make('span');icon.className='item-icon';icon.dataset.kind=kind;icon.hidden=true;
    document.body.append(icon);
    offset=getComputedStyle(icon).backgroundPosition;
    icon.remove();
   }
   this.items.set(kind,dropFrame(kind,root.FIELD_ITEM_ASSETS,offset));
  }
  return this.items.get(kind);
 }
 queueDrops(frame,label){
  const {ctx,camera}=this.world,stacks=new Map();
  for(const d of this.w.drops){
   const key=d.cell.join(',');
   if(!stacks.has(key))stacks.set(key,[]);
   stacks.get(key).push(d);
  }
  for(const stack of stacks.values())stack.forEach((d,i)=>{
   const pos=project(d.cell),offset=(i%3-(Math.min(3,stack.length-3*Math.floor(i/3))-1)/2)*28;
   const x=Math.round(pos.x-camera.x)+offset,y=Math.round(pos.y-camera.y)-Math.floor(i/3)*26;
   if(x<-20||y<-20||x>ctx.canvas.width+20||y>ctx.canvas.height+20)return;
   const f=this.item(d.kind),image=f&&this.atlas(f.atlas);
   const title=d.name+' ×'+d.qty+(d.locked?' · 保护中':d.mine?' · 本人':'');
   frame.queue.push({y:pos.y,draw:()=>{
    const hit={action:'pickup',id:d.id,title};
    ctx.save();
    if(d.locked)ctx.globalAlpha=.6;
    if(image?.naturalWidth){
     const left=x+f.dx,top=y+f.dy;
     this.drawSprite(image,f,left,top,this.field.hover===d.id);
     this.hits.push({...hit,x:left,y:top,w:f.w,h:f.h,
      contains:root.WorldNPC.spriteHit(this.mask,image,f,left,top,pos.y,frame)});
    }else{
     label(ctx,'◆',x,y+6,d.mine?'#ffde7a':'#faf0cb');
     this.hits.push({...hit,x:x-10,y:y-10,w:20,h:20});
    }
    ctx.restore();
   }});
  });
 }
 queueActors(actors,frame,now,pet){
  const {ctx,camera}=this.world;
  for(const a of actors.values()){
   const m=a.row,span=pet?170:m.state==='patrol'?390:240;
   const t=Math.min(1,(now-a.at)/span);
   a.pos={x:a.from.x+(a.to.x-a.from.x)*t,y:a.from.y+(a.to.y-a.from.y)*t};
   const x=Math.round(a.pos.x-camera.x),y=Math.round(a.pos.y-camera.y);
   const pack=root.GAMEPLAY_ASSETS[m.kind],image=this.images.get(m.kind);
   if(!image?.naturalWidth)continue;
   const selected=pet?m.mine&&(this.field.mode===m.id||this.field.group?.ids.includes(m.id)):this.focus===m.id;
   const active=!pet&&m.id===this.w.game.target;
   const enemy=pet&&this.enemies.get(m.target);
   if(enemy&&t>=1)a.direction=direction(a.pos,enemy.pos);
   const recoil=now<a.recoilUntil&&now>=a.recoilUntil-200;
   const action=!m.hp?0:recoil?4:enemy||m.state==='attack'?2:t<1||m.moving?1:0;
   const clip=pack.clips[action+':'+a.direction]||pack.clips['0:0'];
   let time=this.world.reducedMotion?.matches?0:(action===4?now-a.recoilUntil+200:now)%clip.duration;
   const step=clip.steps.find(f=>{time-=f.ms;return time<0})||clip.steps.at(-1);
   const f=pack.textures[step.texture],left=x+f.dx,top=y+f.dy;
   // A large creature can enter the viewport long before its feet do.
   if(left>=ctx.canvas.width||top>=ctx.canvas.height||left+f.w<=0||top+f.h<=0)continue;
   if(selected||active){
    ctx.save();ctx.beginPath();ctx.ellipse(x,y,23,10,0,0,2*Math.PI);
    ctx.fillStyle=active?'#f45e4477':'#ffe07a44';ctx.fill();
    ctx.strokeStyle='#ffde8e';ctx.stroke();ctx.restore();
   }
   frame.queue.push({y:a.pos.y,draw:()=>{
    if(!m.hp)ctx.globalAlpha=.45;
    this.drawSprite(image,f,left,top,!pet&&this.field.hover===m.id);
    if(!m.hp)ctx.globalAlpha=1;
    const anchor=Math.min(y-32,top);
    if(pet){
     const color=m.mine?'#8ef9b6':'#90dcff';
     const name=(m.mine?'宠'+(m.slot+1):m.owner+'的宠物')+' · '+(m.hp?this.pets.name(m.kind):'待复活');
     this.tags.push({m,x,top:anchor,name,color,bar:color});
     return;
    }
    const name=(m.stunned?'眩晕 ':'')+(m.weakened?'虚弱 ':'')+'Lv.'+m.level+' '+m.name;
    this.hits.push({action:'attack',id:m.id,title:name,health:m.hp/m.max_hp,
     x:left,y:top,w:f.w,h:f.h,contains:root.WorldNPC.spriteHit(this.mask,image,f,left,top,a.pos.y,frame)});
    if(active||selected||m.state==='attack'||m.state==='chase'||m.stunned||m.weakened)
     this.tags.push({m,x,top:anchor,name,color:selected?'#ffe080':'#ffe6df',bar:'#fc836c'});
   }});
  }
 }
 drawTags(actors,label){
  if(!this.w||!this.tags?.length)return;
  // Names and bars are overlays. Avoid obscuring a nearby hero or another bar
  // when companions form up at an entrance or cluster around a monster.
  const {ctx,camera}=this.world;
  const occupied=actors.map(a=>({x:a.pos.x+a.shift-camera.x,y:a.pos.y-camera.y-95,bottom:a.pos.y-camera.y+45,r:29}));
  ctx.font='bold 16px system-ui';
  for(const {x,top,name,color,bar,m} of this.tags){
   const r=Math.max(30,ctx.measureText(name).width/2+3);
   let y=top;
   for(;;){
    const overlap=occupied.find(b=>Math.abs(b.x-x)<r+b.r&&y>b.y&&y-36<b.bottom);
    if(!overlap)break;
    y=overlap.y;
   }
   occupied.push({x,y:y-36,bottom:y,r});
   health(ctx,x,y-9,m.hp,m.max_hp,bar);
   label(ctx,name,x,y-16,color);
  }
  return occupied;
 }
 drawHero(actor,view){
  const owner=actor===this.world.self,row=actor.row;
  const target=this.enemies.get(owner?(this.w?.game.solo&&this.w.game.solo!=='hero'?null:this.w?.game.target):row.target_id);
  if(target&&!row.moving)actor.direction=direction(actor.pos,target.pos);
  actor.avatar.draw(this.world.ctx,actor,view,row.moving?1:target?2:0);
  if(!owner&&row.max_hp)health(this.world.ctx,actor.pos.x-view.x,actor.pos.y-view.y-88,row.hp,row.max_hp,'#69efbf');
 }
}
if(typeof module==='object'&&module.exports)module.exports={RemakeGame,distance,nearest,dropText,dropFrame,hitAt,live,showFace,clearFace,targetLabel};
else root.RemakeGame=RemakeGame;
})(globalThis);
