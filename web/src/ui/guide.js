/* Project the next useful step from the current private snapshot. No local
   task progression, automatic item grants, gameplay requests or travel. */
(function(root){
'use strict';
const book=typeof module==='object'&&module.exports?require('../gameplay/journal.js'):root.RemakeJournal;
const starter=[2,85];
// Patrol areas are search hints, not promises of a live spawn at a tile.
const areas={2:'城门外或湖边（47,210）一带',85:'（74,43）附近'};
const code=(step,hint,window,control,map)=>({step,hint,window,control,map});
const roster=(w,k)=>w.game.pets.list.filter(p=>p.kind===k);
function best(rows){
 const score=p=>(p.place!=='vault'?8:0)+(!p.petrified&&p.hp>0?4:0)+(!p.gear?.kind?2:0)+(p.place==='pocket'?1:0);
 return rows.reduce((best,p)=>!best||score(p)>score(best)?p:best,null);
}
function task(w,map){
 // Only the two errands with an intermediate leg leave the journal's
 // issuer behind. Never alter the row that authorizes the old counter.
 const tasks=[];
 for(const q of w.game.quests?.rows||[]){
  if(q.state===2)continue;
  const goal=q.origin==='story'&&q.state===1&&book.goal(q,w);
  const row=goal&&goal.map!==q.map?{...q,map:goal.map,npc:goal.name,cell:goal.cell}:q;
  if(!map||row.map===map)tasks.push(row);
 }
 return tasks.find(q=>q.state===1)||tasks.find(q=>q.allowed&&q.near)||tasks.find(q=>q.allowed);
}
function next(w){
 const g=w.game,grants=g.grants||{},book=g.pets;
 const name=k=>book.names?.[k]||'宠物 #'+k;
 const action=(step,text,id)=>code(step,text,'pets','pet-'+id);
 const place=p=>({team:'出战',pocket:'口袋',vault:'仓库'})[p.place]+(p.slot+1)+' · '+name(p.kind);
 const revisit=()=>{
  const q=task(w);
  return q?code('quest',(q.state===1?'继续':'查看')+'「'+q.title+'」 · '+q.map+' 的'+q.npc+'。','quest','quest-list'):
   code('daily','查看图鉴中已发现的宠物和配方，或到商店补充药水。','collection','compendium');
 };
 if(book.mix_skill>0)return revisit();
 if(!grants.gold)return code('gold','从「物品」领取 1000 GP。','bag','grant-gold');
 if(!grants.equipment||!grants.supplies){
  const what=!grants.equipment&&!grants.supplies?'装备和药水':grants.supplies?'装备':'药水和回城卷';
  return code('supply','打开「物品」领取'+what+'。','bag',grants.equipment?'grant-supplies':'grant-equipment');
 }
 if(!g.weapon||!g.armor)return code('equip','在「物品」点选'+(!g.weapon?'武器':'铠甲')+'，再点「装备」穿戴。','bag','game-bag');
 if(!book.granted&&!grants.pet)return action('adopt','在「宠物」领取一只初宠，领取后进入口袋。','grant-2');
 const pair=starter.map(k=>best(roster(w,k)));
 const missing=starter.filter((_,i)=>!pair[i]);
 const drop=w.drops?.find(d=>d.mine&&missing.includes(d.kind-100000));
 if(drop)return code('pickup','点地上的'+drop.name+'会走近拾取。按 Z 拾取最近一件。','battle','drop-list');
 if(!missing.length){
  const dead=pair.find(p=>(p.petrified||p.hp<=0)&&p.place!=='vault');
  if(dead)return revive(dead);
  const stored=pair.find(p=>p.place==='vault');
  if(stored)return code('retrieve','去 057 找仓库管理员，把'+place(stored)+'取回口袋。','bag','storage-open');
  const geared=pair.find(p=>p.gear?.kind);
  if(geared)return action('belt','在「宠物」选中'+place(geared)+'，合成前先卸下腰带。','unequip');
  const recipe=book.dex?.recipes?.find(r=>r.main===2&&r.sub===85);
  if(!recipe)return code('discover','查看已解锁的图鉴和配方，确认主副方向。','collection','compendium');
  const train=pair.find((p,i)=>p.level<(i?recipe.sub_level:recipe.main_level));
  if(train)return action('train',place(train)+'实际等级不足，带它出战练级。','team');
  if(!book.near)return action('home','回 057 找修灯人阿澜（91,108），选择宠物复活与合成。','approach');
  const team=pair.find(p=>p.place==='team');
  if(team)return action('recall','选中'+place(team)+'，点「口袋」收回。','pocket');
  const quote=book.previews?.find(r=>r.main===pair[0].id&&r.sub===pair[1].id);
  if(!quote)return action('preview','两只初宠都在口袋，查看可用的主副搭配。','main');
  const text='主'+place(pair[0])+'，副'+place(pair[1])+'。';
  const misses=quote.misses?'此前失败 '+quote.misses+' 次。':'';
  if(!quote.allowed)return action('blocked',misses+text+(quote.reason||'请确认合成条件。'),'main');
  return action('mix','先和修灯人阿澜交谈。'+misses+text+quote.cost+' GP，成功率 '+quote.rate_bp/100+'%。失败仍扣费，双宠保留。','main');
 }
 const living=book.list.find(p=>!p.petrified&&p.hp>0&&p.place!=='vault');
 if(!living){
  const fallen=book.list.find(p=>p.place!=='vault');
  if(fallen)return revive(fallen);
  if(book.list.length)return code('retrieve','去 057 找仓库管理员，从仓库取回宠物。','bag','storage-open');
 }else if(!book.list.some(p=>!p.petrified&&p.hp>0&&p.place==='team')){
  return action('deploy','「宠物」选中'+place(living)+'，点「出战」。目标格可留空。','team');
 }
 const where=missing.map(k=>'到'+areas[k]+'找'+name(k)+'。').join('');
 if(w.map!=='003')return code('travel','前往 003 北郊。'+where,'map','guide-map','003');
 const misses=missing.length===1&&book.pity?.[missing[0]];
 const progress=Number.isInteger(misses)&&misses>0?'核心连续未掉 '+misses+' 次。':'留意自己的核心掉落。';
 const hunt=code('hunt',where+'单击怪物走近攻击。'+progress,'battle','monster-list');
 if(missing.length===1)hunt.kind=missing[0];
 return hunt;

 function revive(p){
  const scroll=g.bag?.some(i=>i.kind===434&&i.qty>0);
  const home=w.map!=='057'&&g.bag?.some(i=>i.kind===431&&i.qty>0);
  const fee=book.revive_cost+' GP';
  const text=book.near?'先和修灯人阿澜交谈，再选中'+place(p)+'，点「复活 '+fee+'」。'+(scroll?'也可用复活卷。':''):
   place(p)+'待复活。'+(scroll?'可用复活卷，或':'')+'到 057 找修灯人阿澜花 '+fee+' 复活。'+
   (home?'也可在「物品」选回城卷轴，点「回城」。':'');
  return action('revive',text,book.near?'revive':'approach');
 }
}
// Re-evaluate on click. A stale suggestion never falls back to another species
// or to a movement/attack command.
function chooseStarter(game,kind){
 if(!game.w||!game.net.connected||!starter.includes(kind)||next(game.w).kind!==kind)return;
 const row=game.closestEnemy(kind);
 if(row)game.click({id:row.id,action:'attack'},true);
}
if(typeof module==='object'&&module.exports){module.exports={best,next,task,chooseStarter};return}

const el=id=>document.getElementById(id);
function button(id,label,onclick){
 return Object.assign(document.createElement('button'),{id,type:'button',textContent:label,onclick});
}
function text(node,value){if(node.textContent!==value)node.textContent=value}
class Guide{
 constructor(desk){
  this.desk=desk;
  const game=desk.world.game;
  this.hint=el('guide-tip');
  this.detail=document.createElement('p');this.detail.id='guide-detail';
  this.daily=document.createElement('p');this.daily.id='guide-daily';
  this.jump=button('guide-open','查看相关窗口',()=>this.locate());
  this.toggle=button('guide-skip','隐藏提示',()=>{
   this.quiet=!this.quiet;
   if(this.key)try{localStorage.setItem(this.key,this.quiet?'off':'on')}catch{}
   this.sync();
  });
  const review=document.createElement('details'),summary=document.createElement('summary');
  summary.textContent='重看出城与合成步骤';
  const list=document.createElement('ol');
  for(const message of [
   '物品里领取 GP、装备和药水，选中武器和铠甲分别穿戴。',
   '宠物里选一只初宠。选中口袋中的宠物，点出战。',
   '前往 003 北郊。黑球球常在'+areas[2]+'，蹦蹦兔常在'+areas[85]+'。按归属拾取核心。',
   '在 057 与修灯人阿澜交谈后复活，卸下腰带，双亲放入口袋。按已发现的配方选择主副。',
   '先读成功率、绑定和费用，再决定是否合成。失败扣费，双亲保留。'
  ]){
   const item=document.createElement('li');item.textContent=message;list.append(item);
  }
  review.append(summary,list);
  this.row=desk.add('guide','旅程指引',[this.detail,this.jump,this.toggle,review,this.daily],true,show=>{review.open=false;if(show)this.sync()});
  const open=button('open-guide','指引');
  el('open-system').before(open);desk.bind(this.row,open.id);
  const choose=button('battle-starter','',()=>chooseStarter(game,this.kind));
  choose.hidden=true;
  choose.title='只选中最近的这种怪物，不会自动移动或攻击';
  el('battle-nearest').after(choose);
  game.adventure.guidance=w=>{
   const step=next(w);
   this.kind=step.kind;
   choose.hidden=!this.kind||!!this.quiet;
   if(!choose.hidden){
    text(choose,'选'+(w.game.pets.names?.[this.kind]||'宠物 #'+this.kind));
    choose.disabled=!game.net.connected||!game.closestEnemy(this.kind);
   }
   return step.hint;
  };
  this.hint.title='打开旅程指引，可隐藏或重看';
  this.hint.setAttribute('role','button');this.hint.tabIndex=0;
  this.hint.onclick=()=>desk.open(this.row,open);
  this.hint.onkeydown=e=>{
   if(['Enter',' '].includes(e.key)&&!e.repeat&&!e.isComposing){e.preventDefault();this.hint.click()}
  };
  const find=button('map-quest','查看目的地任务',()=>{
   const q=task(game.w,el('guide-map').value);
   if(q){game.adventure.visit(q.id);text(this.location,'')}
   else text(this.location,'该地图暂无可接或进行中的任务。');
  });
  this.location=document.createElement('small');
  desk.all.get('map').body.append(find,this.location);
  el('guide-map').addEventListener('change',()=>text(this.location,''));
 }
 locate(){
  const desk=this.desk,game=desk.world.game;
  if(!desk.session||!game.w)return;
  const step=next(game.w);
  if(step.hint!==this.detail.textContent||step.step!==this.jump.dataset.step)return this.sync();
  if(step.map){el('guide-map').value=step.map;game.adventure.paint()}
  if(step.step==='quest'){el('quest-list').value=String(task(game.w).id);game.adventure.paint()}
  desk.close(this.row);
  desk.open(desk.all.get(step.window),el('open-guide'));
  const control=el(step.control);
  if(control)control.scrollIntoView({block:'center'});
 }
 sync(){
  const {session,prefix,world}=this.desk;
  if(!session){
   this.session='';this.key=null;text(this.detail,'');text(this.daily,'');text(this.location,'');return;
  }
  const w=world.game.w;
  if(this.session!==session){
   this.session=session;this.key=prefix?prefix+'guide':null;
   this.quiet=w.game.pets.mix_skill>0||w.player.level>=10;
   if(this.key)try{
    const value=localStorage.getItem(this.key);
    if(value==='on'||value==='off')this.quiet=value==='off';
   }catch{}
   text(this.location,'');
  }
  this.hint.hidden=this.quiet;
  el('battle-starter').hidden=this.quiet||!this.kind;
  if(this.row.shell.hidden)return;
  const step=next(w);
  text(this.detail,step.hint);
  this.jump.dataset.step=step.step;
  text(this.jump,'打开「'+this.desk.all.get(step.window).shell.getAttribute('aria-label')+'」');
  text(this.toggle,this.quiet?'恢复常驻提示':'跳过常驻提示');
  const q=task(w),amount=k=>(w.game.bag||[]).reduce((n,i)=>n+(i.kind===k?i.qty:0),0);
  text(this.daily,'出发前 · 小红 ×'+amount(8344)+'，小蓝 ×'+amount(8345)+'。物品窗可整理背包。'+
   (q?'下次可'+(q.state===1?'继续':'查看')+'「'+q.title+'」 · '+q.map+' '+(q.cell?'('+q.cell+')':q.npc)+'。':'查看图鉴里已发现的配方。'));
 }
}
root.RemakeGuide=Guide;
})(globalThis);
