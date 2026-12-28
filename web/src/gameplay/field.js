/* A scene click binds one visible instance and the chosen fighters. Walking
   is supersedable. Only the server may accept the attack or transfer a drop. */
(function(root){
'use strict';
const point=([x,y])=>({x,y});
const dist=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
const petMode=mode=>mode!=='hero'&&mode!=='all';
const companion=(w,mode)=>w.pets?.find(p=>p.id===mode&&p.hp>0);
const teamKey=w=>(w.pets||[]).filter(p=>p.hp>0).map(p=>p.slot+'='+p.id).sort().join(',');
const open=()=>!root.document?.hidden&&!root.document?.querySelector?.('dialog[open]');

// Mirror the ray's integer rounding and the map's diagonal shoulders. This
// only decides where to stop walking. Combat still checks the actual tick.
function clearRay(nav,from,to,reach){
 const n=dist(from,to);
 if(n>reach)return false;
 let prev=point(from);
 for(let i=1;i<=n;i++){
  const next=point(from.map((v,j)=>Math.round((v*(n-i)+to[j]*i)/n)));
  if(!nav.edge(prev,next))return false;
  prev=next;
 }
 return true;
}
function approach(nav,owner,goal,pet,reach){
 // A pet's destination has a separate 12-step leash from its owner. Search
 // only ground cells, so approaching a shoreline cannot take a map exit.
 const queue=[{x:owner[0],y:owner[1],steps:0}],limit=pet?12:32;
 const seen=new Set([nav.id(queue[0])]);
 let best,score=Infinity;
 for(let i=0;i<queue.length;i++){
  const p=queue[i],cell=[p.x,p.y];
  if(clearRay(nav,cell,goal,reach)){
   const source=pet?pet.cell:owner;
   // Break ties towards a straight walk. In an open field several side
   // steps can otherwise score as well as a stride toward the monster.
   const lateral=Math.hypot(cell[0]-source[0],cell[1]-source[1])+Math.hypot(cell[0]-goal[0],cell[1]-goal[1]);
   const cost=(pet?dist(cell,pet.cell):p.steps)+lateral/1000;
   if(cost<score){best={x:p.x,y:p.y};score=cost}
   if(!pet&&p.steps>=score)break;
  }
  if(p.steps>=limit)continue;
  for(let x=p.x-1;x<=p.x+1;x++)for(let y=p.y-1;y<=p.y+1;y++){
   const next={x,y,steps:p.steps+1},id=nav.id(next);
   if(!seen.has(id)&&nav.edge(p,next)){
    seen.add(id);queue.push(next);
   }
  }
 }
 return best;
}
function order(mode,id,members){
 if(members)return ['group_attack',{target:id,members}];
 return petMode(mode)?['pet_attack',{target:mode,other:id}]:
  [mode==='hero'?'hero_attack':'attack',{target:id}];
}
function nearestDrop(w){
 let best;
 for(const d of w.drops||[]){
  if(d.locked||d.expires<=w.clock?.server_tick)continue;
  if(!best||dist(w.player.cell,d.cell)<dist(w.player.cell,best.cell))best=d;
 }
 return best;
}
class Field {
 constructor(game){
  this.game=game;
  this.clear();
 }
 clear(){
  this.mode='all';this.group=null;this.pending=null;this.hover=null;
 }
 mount(body){
  const controls=document.createElement('div'),help=document.createElement('small');
  controls.id='field-orders';
  this.buttons=['全队','主人','宠1','宠2','宠3'].map((label,index)=>{
   const b=document.createElement('button');
   b.type='button';b.id='field-'+['all','hero','pet1','pet2','pet3'][index];
   b.textContent=label;
   b.onclick=()=>this.select(index-1);
   controls.append(b);
   return b;
  });
  help.textContent='单击怪物会走近并攻击。5 主人和宠 1，6 主人和前两宠，7 只选出战宠。右键框选宠物。Shift 单击只选目标。Z 拾取，Esc 停止。';
  body.prepend(controls,help);
 }
 paint(){
  if(!this.buttons)return;
  const g=this.game;
  if(!this.valid()){this.mode='none';this.group=null}
  const mode=this.mode,group=this.group?.ids;
  const fighter=group?'group':mode;
  if(g.panel.dataset.fighter!==fighter)g.panel.dataset.fighter=fighter;
  if(g.panel.dataset.members!==(group||[]).join(','))g.panel.dataset.members=(group||[]).join(',');
  const pending=this.pending?.id||'';
  if(g.panel.dataset.approaching!==pending)g.panel.dataset.approaching=pending;
  for(const [i,b] of this.buttons.entries()){
   const pet=i>1&&g.w.pets?.find(p=>p.slot===i-2&&p.hp>0);
   const chosen=i===0?mode==='all':group?group.includes(i===1?'hero':pet?.id):i===1?mode==='hero':!!pet&&mode===pet.id;
   b.disabled=i>1&&!pet;
   const pressed=String(chosen);
   if(b.getAttribute('aria-pressed')!==pressed)b.setAttribute('aria-pressed',pressed);
   if(i){
    const card=i===1?g.card.card:g.pets.cards[i-2].card;
    card.classList.toggle('fighter',chosen||mode==='all'&&(i===1||!!pet));
   }
  }
 }
 cancel(message){
  const wasPending=!!this.pending;
  this.pending=null;
  if(wasPending)this.paint();
  if(message)this.game.world.error(message);
 }
 active(){
  const {w,net}=this.game;
  return w&&w.player.stats.hp>0&&net.connected&&!net.busy&&!net.gameOp?.id&&
   net.state?.ready&&net.state.world===w&&open();
 }
 valid(){
  const w=this.game.w;
  if(this.group)return this.group.ids.every((id,i)=>id==='hero'||companion(w,id)?.slot===this.group.slots[i]);
  return !petMode(this.mode)||!!companion(w,this.mode);
 }
 // Keep explicit IDs for the lifetime of a selection. Replacing a pet in the
 // same slot must never recruit its successor for a pending or later click.
 combine(ids,hero=false){
  if(!this.active())return;
  const g=this.game,team=(g.w.pets||[]).filter(p=>p.hp>0&&ids.includes(p.id)).sort((a,b)=>a.slot-b.slot);
  this.cancel();
  this.group=null;this.mode='none';
  if(!team.length||team.length!==ids.length){
   g.paint();return this.cancel('请重新选择出战成员。');
  }
  const members=team.map(p=>p.id),slots=team.map(p=>p.slot);
  if(hero){members.unshift('hero');slots.unshift(-1)}
  this.mode=members[0];
  if(members.length>1)this.group={ids:members,slots};
  g.paint();
  g.world.error('已选 '+slots.map(i=>i<0?'主人':'宠'+(i+1)).join('、')+'，单击怪物攻击。');
 }
 select(slot){
  const g=this.game;
  if(!this.active())return;
  if(slot>=4&&slot<=6){
   const ids=(g.w.pets||[]).filter(p=>p.hp>0&&p.slot<=slot-4).map(p=>p.id);
   g.pets.cancel();
   g.pets.members=new Set(ids);
   return this.combine(ids,slot!==6);
  }
  const p=slot>0&&g.w.pets?.find(p=>p.slot===slot-1&&p.hp>0);
  this.cancel();
  this.group=null;
  if(slot>0&&!p){
   this.mode='none';g.paint();
   return this.cancel('这个出战位没有可行动的宠物，请重选。');
  }
  this.mode=p?p.id:slot===0?'hero':'all';
  g.pets.cancel();
  if(!p)g.pets.members?.clear();
  if(p){
   g.pets.list.value=p.id;
   g.pets.list.onchange();
  }
  g.paint();
  g.world.error('已选'+(p?'宠'+slot+' · '+g.pets.name(p.kind):slot===0?'主人':'全队')+'，单击怪物攻击。');
 }
 move(goal,keep=false){
  const {world,w}=this.game,mode=this.mode;
  if(!this.valid())return this.cancel('请重新选择出战成员。');
  if(this.group)return world.move(mode==='hero'?'group_move':'pet_group_move',{...goal,members:this.group.ids},keep);
  if(mode==='all')return world.move('move',goal,keep);
  if(mode==='hero')return world.move('hero_move',goal,keep);
  return world.move('pet_move',{...goal,target:mode},keep);
 }
 stop(){
  const g=this.game,w=g.w;
  if(this.pending)g.world.move('stop');
  this.cancel();
  if(w?.game.target||w?.game.skills?.casting)g.net.game('stop');
 }
 pick(){
  if(!this.active())return;
  const d=nearestDrop(this.game.w);
  if(!d)return this.cancel('附近没有可拾取的物品。');
  this.game.click({action:'pickup',id:d.id});
 }
 // Panel actions remain explicit. Selecting a list entry or a skill target
 // must never start an approach. Direct scene clicks use begin() below.
 attack(){
  const g=this.game,m=g.enemy();
  this.cancel();
  if(!m||!this.active())return;
  if(!this.valid())return this.cancel('请重新选择出战成员。');
  g.net.game(...order(this.mode,m.id,this.group?.ids));
 }
 begin(row,drop){
  this.cancel();
  if(!this.active())return;
  const {w,net,world,adventure}=this.game;
  if(drop&&row.locked)return this.cancel('掉落仍在他人保护期内。');
  if(!drop&&!this.valid())return this.cancel('请重新选择出战成员。');
  if(!drop&&w.game.skills?.casting)return this.cancel('正在施法，请稍候。');
  adventure.assist.disarm();
  world.follow=true;
  const mode=drop?'hero':this.mode;
  this.pending={id:row.id,kind:row.kind,drop,mode,group:this.group,actor:w.player.id,team:teamKey(w),
   generation:net.generation,epoch:net.state.epoch,entry:net.state.entry_generation,
   map:w.map,deadline:performance.now()+15000,moves:0};
  this.step();
  if(this.pending)this.game.paint();
 }
 step(){
  const t=this.pending;
  if(!t)return;
  const {w,net,world}=this.game;
  if(!this.active()||net.generation!==t.generation||net.state.epoch!==t.epoch||
     net.state.entry_generation!==t.entry||w.player.id!==t.actor||w.map!==t.map||
     !world.assets||t.team!==teamKey(w)||!t.drop&&(this.mode!==t.mode||this.group!==t.group||!this.valid()))return this.cancel();
  const target=t.drop?this.game.drop():this.game.enemy();
  if(target?.id!==t.id||target.kind!==t.kind||target.locked||t.drop&&target.expires<=w.clock?.server_tick)
   return this.cancel(t.drop?'掉落已失效。':'目标已离开，请重新选择。');
  if(performance.now()>=t.deadline)return this.cancel('未能靠近，请重新选择。');
  const pet=petMode(t.mode)&&companion(w,t.mode);
  if(petMode(t.mode)&&!pet)return this.cancel('请重新选择出战成员。');
  const leader=pet&&w.game.pets?.list?.find(p=>p.id===pet.id&&p.place==='team');
  const base=world.assets.nav,from=pet?pet.cell:w.player.cell,reach=t.drop?1:(leader?.attributes?.reach??5);
  const gates=new Set((w.exits||[]).map(g=>base.id(point(g.exit))));
  const nav={id:p=>base.id(p),edge:(p,q)=>!gates.has(base.id(q))&&base.edge(p,q)};
  if(t.moves){
   if(net.inputSeq!==t.seq||w.motion.input_seq>t.seq)return this.cancel();
   if(!t.ack||w.motion.input_seq!==t.seq)return;
  }
  // A fresh click can attack from the outermost tile. After walking, keep
  // one tile in reserve for a patrol step before the first server hit.
  const inRange=clearRay(nav,from,target.cell,reach);
  const preferred=t.drop?reach:reach-1;
  const ready=inRange&&(!t.moves||dist(from,target.cell)<=preferred);
  if(!ready&&t.moves&&(pet?pet.moving:w.motion.moving))return;
  const canWalk=t.moves<4;
  const closer=!ready&&canWalk&&approach(nav,w.player.cell,target.cell,pet,preferred);
  if(inRange&&!closer){
   this.cancel();
   if(t.drop)net.game('pickup',{target:t.id});
   else net.game(...order(t.mode,t.id,t.group?.ids));
   return;
  }
  const goal=closer||(!t.drop&&canWalk&&approach(nav,w.player.cell,target.cell,pet,reach));
  if(!goal)return this.cancel(pet?'超出宠物活动范围，请主人先靠近。':'无法靠近，请调整站位。');
  t.moves++;t.ack=false;
  const result=t.drop?world.move('move',goal,true):this.move(goal,true);
  t.seq=net.inputSeq;
  // An input sequence alone is insufficient. A rejected move can also
  // advance it. Both the positive ACK and the matching snapshot must arrive.
  Promise.resolve(result).then(ok=>{
   if(this.pending!==t)return;
   if(!ok)return this.cancel();
   t.ack=true;this.step();
  });
 }
}
const api={Field,clearRay,approach,order,nearestDrop};
if(typeof module==='object'&&module.exports)module.exports=api;
else root.FieldOrders=api;
})(globalThis);
