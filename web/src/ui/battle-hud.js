/* The selection, outstanding command and observed hit are different facts. */
(function(root){
'use strict';
const value=v=>Number.isInteger(v)&&v>=0?v:'?';
const set=(node,text)=>{if(node.textContent!==text)node.textContent=text};
function project(game,selection){
 const w=game.world,live=game.v.live;
 if(!live.ready||!w)return [];
 const selected=selection&&selection.epoch===live.epoch&&selection.entry_generation===live.entryGeneration?selection.actors:[];
 return [w.player,...[0,1,2].map(i=>w.pets['0:'+i])].filter(Boolean).map(a=>{
  const owner=a===w.player,slot=owner?0:a.slot+1,actor=owner?3:a.slot;
  const chosen=selected.some(x=>x.slot===slot&&(owner||a.generation===x.generation));
  const motion=live.motion?.get(slot);
  const local=slot?game.v.sim?.pets?.find(x=>x.serverSlot===slot&&x.generation===a.generation):game.v.sim?.player;
  const moving=local?local.route?.length||local.segment:motion?.cell?.some((n,i)=>n!==motion.target?.[i])&&Array.isArray(motion.target);
  const ordered=game.fighting.has(actor);
  // Conversion and equipment updates can retain a previous set of stats.
  // Only a complete current projection can supply the pet's new bars.
  const pet=!owner&&root.PetUI?.petStatus?.(a,game);
  const current=owner||(root.PetUI?.petStatus?Number.isInteger(pet?.hp):a.stats_current===true);
  const state=a.status===1||a.variant===1||current&&a.hp===0?'死亡':
   !current?'属性同步中':
   game.attackFlight?.actor===actor?'发送中':
   ordered?(game.observedActors.has(actor)?'已出手':moving?'接近中':'已下令'):
   moving?'移动中':pet?.positionPending?'位置待确认':w.combat.target&&!game.fighting.size?'参战待核':'待命';
  return {slot,chosen,ordered,state,name:owner?a.name:(a.name||game.name(a.resource)),level:value(a.level),
   hp:value(current&&a.hp),maxHP:value(current&&a.max_hp),
   mp:value(current&&a.stats?.[11]),maxMP:value(current&&a.stats?.[13])};
 });
}
function positionIssue(game){
 const live=game.v.live,w=game.world,owner=live.motion?.get(0);
 if(!live.ready||!(w?.player?.hp>0)||w.player.status===1||!owner||w.combat?.target)return '';
 const settled=m=>m?.position_valid===true&&!m.position_requires_resync&&
  m.cell?.length===2&&m.cell.every((n,i)=>n===m.target?.[i]);
 const names=settled(owner)?[]:['主人'];
 // A pet can chase independently while its owner remains stationary.
 // Use the current active slots regardless of which member is selected.
 for(let slot=1;slot<=3;slot++){
  const pet=w.pets['0:'+(slot-1)],m=live.motion.get(slot);
  if(!pet||!Number.isSafeInteger(pet.generation)||pet.generation<1||m&&m.generation!==pet.generation)continue;
  if(!settled(m)||m.position_source==='owner_projection'||m.position_source==='pet_attack')names.push('宠'+slot);
 }
 return names.join('、');
}
function positionGate(game){
 const {live,sim}=game.v,w=game.world,player=sim?.player,m=live.motion?.get(0);
 if(!live.ready||!w||!m||!player)return '等待角色同步';
 if(w.player.hp===0||w.player.status===1)return '角色已死亡，请返回复活点。';
 if(!(w.player.hp>0))return '等待角色同步';
 if(live.movementUncertain&&!live.movingPost)return live.movementRecoveryMessage?.()||'移动结果待核对，请正常退出并重新登录。';
 if(game.attackUncertain||game.attackFlight||live.movingPost||live.pending.size||
    game.busy||game.statItemBusy||w.combat?.target||game.fighting.size||root.fireballUI?.busy||
    game.v.quickbarConsumableGate?.()!==''||game.v.fireballGate?.()!=='')return '请先停战并等待操作确认';
 if(player.route?.length||player.segment||sim.updates?.length)return '请等待走完当前移动';
 return '';
}
function make(parent,tag,cls){
 const n=document.createElement(tag);n.className=cls;parent.append(n);return n;
}
function createCard(team){
 const card=make(team,'div','party-card'),line=make(card,'div','party-line');
 return {card,name:make(line,'strong',''),state:make(line,'span',''),hp:make(card,'div','party-bar hp'),mp:make(card,'div','party-bar mp'),xp:make(card,'div','party-bar xp')};
}
function meter(node,label,n,max){
 set(node,label+(n==='?'||max==='?'?' 待同步':' '+n+' / '+max));
 const width=n!=='?'&&max>0?Math.min(100,100*n/max)+'%':'0%';
 if(node.style.getPropertyValue('--fill')!==width)node.style.setProperty('--fill',width);
}
function paintCard(c,r){
 c.card.classList.toggle('selected',r.chosen);
 c.card.classList.toggle('danger',r.hp!=='?'&&r.hp*3<=r.maxHP);
 set(c.name,(r.slot?'宠'+r.slot+' ':'')+(r.name||'待同步')+' Lv.'+r.level);
 set(c.state,(r.chosen?'选中 · ':'')+r.state);
 meter(c.hp,'HP',r.hp,r.maxHP);meter(c.mp,'MP',r.mp,r.maxMP);
}
function mount(game){
 const team=document.getElementById('battle-hud'),focus=document.getElementById('battle-focus');
 if(!team||!focus)return;
 const cards=Array.from({length:4},()=>createCard(team));
 const selection=make(team,'div','party-hint'),alert=make(team,'div','party-warning'),command=make(focus,'div','party-command');
 const controls=make(focus,'div','party-cast'),cast=make(controls,'button',''),confirm=make(controls,'button',''),cancel=make(controls,'button','');
 cast.type=confirm.type=cancel.type='button';confirm.id='battle-fireball-confirm';cast.id='battle-fireball';cancel.id='battle-fireball-cancel';
 set(cancel,'取消');const reason=make(focus,'div','party-reason'),result=make(focus,'div','party-result');
 result.setAttribute('role','status');
 // Keep preview and commit on the normal skill lifecycle including its final identity check.
 cast.onclick=()=>root.fireballUI?.select();
 confirm.onclick=()=>root.fireballUI?.confirm();
 const reposition=make(focus,'button','party-position');
 reposition.id='battle-position';reposition.type='button';set(reposition,'重新入图核对位置');
 let requested=null;
 reposition.onclick=()=>{
  const epoch=game.v.live.epoch;
  if(requested===epoch||reposition.hidden||!positionIssue(game))return;
  const blocked=positionGate(game);
  if(blocked){game.note(blocked);return}
  requested=epoch;reposition.disabled=true;
  game.run(async()=>{
   game.note('正在重新入图。请等待状态同步，再选择目标。');
   const result=await game.post('/api/resync',{});
   if(!result?.resyncing)throw Error('位置同步结果未明，请检查连接。');
  });
 };
 cancel.onclick=()=>root.fireballUI?.cancel();
 const idle=make(focus,'div','party-command'),hint=make(focus,'div','party-hint');
 idle.id='battle-no-hit';hint.id='drop-recovery';
 for(const n of [idle,hint])n.setAttribute('role','status');
 const reselect=make(focus,'button','party-position');
 reselect.id='drop-reselect';reselect.type='button';set(reselect,'重新选择此掉落');
 reselect.title='只选择当前地面记录。请核对后再点“靠近并拾取”。';
 let candidate=null,nextHintAt=Infinity,direct=false;
 const directMode=()=>document.getElementById('direct-scene')?.checked===true;
 document.getElementById('direct-scene')?.addEventListener?.('change',paint);
 reselect.onclick=()=>{
  if(!candidate||direct!==directMode()||!game.reselectDrop(candidate,direct))paint();
 };
 function guidance(live,w,active){
  const state=game.dropHintState(),owner=game.v.sim?.player;
  set(hint,state?.text||'');
  candidate=state?.candidate||null;reselect.hidden=!candidate;
  direct=directMode();
  set(reselect,direct?'拾取当前掉落':'重新选择此掉落');
  reselect.title=direct?'使用本次入图后看到的记录，靠近并拾取。':'只选择当前地面记录。请核对后再点“靠近并拾取”。';
  const dismiss=document.getElementById('drop-cancel');
  if(!game.selectedDrop&&dismiss){
   dismiss.disabled=!state;
   set(dismiss,state?'关闭提示':'取消选择／接近');
  }else if(dismiss)set(dismiss,'取消选择／接近');
  nextHintAt=state?.next??Infinity;
  // A UI reminder only. Never emit an attack, stop, approach or resync.
  const watching=live.ready&&w?.player.hp>0&&active?.hp>0&&active.status!==1&&
   !game.targetReplaced&&!game.attackUncertain&&!game.attackFlight&&!live.movementUncertain&&
   game.fighting.has(3)&&Number.isFinite(game.ownerHitDue);
  const elapsed=watching&&performance.now()>=game.ownerHitDue;
  if(watching&&!elapsed)nextHintAt=Math.min(nextHintAt,game.ownerHitDue);
  set(idle,elapsed&&owner&&!owner.route?.length&&!owner.segment&&!live.pending?.size?
   '主人普攻已超过 8 秒未见命中确认。可先停攻，核对目标后手动靠近。':'');
 }
 function paint(){
  const live=game.v.live,w=game.world,rows=project(game,root.memberSelectionUI?.snapshot());
  for(const [i,c] of cards.entries()){
   const r=rows[i];c.card.hidden=!r;if(!r)continue;
   paintCard(c,r);
   const actor=r.slot?w.pets['0:'+(r.slot-1)]:w.player;
   const progress=root.PetUI?.levelProgress?.(actor);
   c.xp.hidden=!progress;
   if(progress){
    const width=(progress.percent??0)+'%';
    if(c.xp.style.getPropertyValue('--fill')!==width)c.xp.style.setProperty('--fill',width);
    set(c.xp,progress.percent===undefined?'EXP 待同步':'EXP '+width);
    if(c.card.title!==progress.label)c.card.title=progress.label;
   }
  }
  root.Experience?.projectParty(rows,w,cards);
  const chosen=rows.filter(x=>x.chosen);
  const drug=chosen.length===1?(chosen[0].slot?'宠物 '+chosen[0].slot:'主人'):'请单选成员';
  set(selection,!rows.length?'队伍等待同步':('已选 '+chosen.length+' 人 · 药水 → '+drug));
  const hero=rows[0];
  const warnings=rows.slice(1).map(r=>{
   const text=root.petUI?.growthWarning?.(r.slot-1);
   return text?'宠'+r.slot+' '+text:'';
  }).filter(Boolean);
  set(alert,hero?.hp===0?'角色已死亡，请返回复活点。':
   game.lastCounterattack&&hero?.hp<hero?.maxHP?'主人刚受击！停攻也会停止宠物支援。可单选主人用药或移动脱离。':warnings.join(' '));
  const active=w?.entities[w.combat?.target],m=w?.entities[game.selected];
  guidance(live,w,active);
  const f=root.fireballUI,profile=f?.getProfile(),preview=f?.preview;
  const pending=game.attackUncertain||live.movementUncertain;
  const relog=live.ready&&live.movementUncertain&&!live.movingPost&&w?.player?.hp>0&&w.player.status!==1;
  const gate=relog?positionGate(game):live.movingPost?'正在发送移动，请稍候。':pending?'结果未明，请同步核对，勿重发。':!rows.length?'等待连接同步。':
    !profile?'请在技能面板查看火球术等级。':f.gate();
  const message=game.attackBlock()||(!chosen.length?'请选择成员':live.pending?.size?'移动待确认':
   !m?(Object.values(w.entities).some(e=>e.kind===4)?'请选择怪物':''):m.hp===0||m.status===1?'目标已死亡，请重选':game.attackFlight?'等待请求确认':
   game.busy?'等待操作完成':rows[0]?.hp===0?'请先复活':'');
  set(command,[active&&!game.targetReplaced?'攻击目标 '+game.name(active.resource)+' #'+active.id:'',message].filter(Boolean).join(' · '));
  const issue=positionIssue(game);
  reposition.hidden=!issue&&!relog;
  reposition.disabled=!!relog||requested===live.epoch;
  set(reposition,relog?'移动待核对 · 请重新登录':issue&&issue!=='主人'?issue+'位置待确认 · 重新入图':'重新入图核对位置');
  reposition.title=relog?positionGate(game):issue?issue+'位置待确认。走完后重新连接当前角色，刷新队伍位置并清除原目标，不会自动攻击或施法。':'';
  cast.hidden=!!preview;confirm.hidden=!preview;confirm.disabled=!!gate;
  set(confirm,'确认火球术 · '+(profile?.mp_cost??'?')+' MP');
  cast.disabled=!!gate;cancel.hidden=!preview;
  set(cast,'火球术'+(profile?' · Lv.'+profile.level+' · '+profile.mp_cost+' MP':''));
  const risk=preview?.movingTarget?'正在移动，可能离开射程':'可能遭反击，请准备宠物支援';
  set(reason,gate||(preview?'主人 → '+preview.name+' #'+m.id+'，'+risk:'主人施放 · 范围 '+profile.max_distance+' 格 · 点击预览'));
  const op=f?.operation;
  const feedback=f?.flight?'等待火球术确认，勿重复施放':op?.status==='confirmed'?'上次火球术 · 伤害 '+op.damage:
   op?f.describe(op):f?.previousOperation?'有历史施法记录，请在技能面板核对':'';
  set(result,feedback);
  const stop=document.getElementById('battle-stop');
  stop.title=game.attackFlight?'只取消接下来的攻击，已发命令仍可能生效。':'停止全队攻击，包括宠物支援。怪物仍可能追击。';
 }
 let lastMotion='';
 function motionChanged(sim){
  if(game.incoming&&performance.now()>=game.incoming.until){
   game.incoming=null;
   const source=document.getElementById('battle-aggressor');
   if(source)source.disabled=true;
  }
  const {live}=game.v;
  const flags=[sim.player,...sim.pets].map(a=>a.route?.length||a.segment?'1':'0').join('')+
   (live.movingPost?'…':live.movementUncertain?'?':'');
  if(flags!==lastMotion||nextHintAt!==Infinity&&performance.now()>=nextHintAt){lastMotion=flags;paint()}
 }
 return {paint,motionChanged};
}
const skillThemes=new Map();
for(const [family,keys] of Object.entries({
 strike:'bite cleave siphon twin_slash palm_strike rupture',
 ranged:'fireball pierce frost_arrow tide pet_flame purge countershot comet',
 area:'nova snare whirlwind',
 heal:'heal chorus renewal pet_mend rally',
 status:'focus weaken stun guard pet_shell silence barrier sanctuary'
}))for(const key of keys.split(' '))skillThemes.set(key,family);
function skillTheme(key){return skillThemes.get(key)}
function combatActor(world,kind,id){
 if(kind==='hero')return world.player?.id===id?world.player:undefined;
 if(kind==='pet')return world.pets?.find(p=>p.id===id);
 if(kind==='monster')return world.monsters?.find(m=>m.id===id);
}
// All flashes begin after the corresponding server result. The absence of a
// sprite, a shortened health bar, or a selected target cannot create one.
function flight(ctx,camera,row,x,y,t){
 if(!ctx.beginPath)return;
 const origin=root.WorldNavigation.gridToWorld(...row.origin);
 const dx=origin.x-camera.x-x,dy=origin.y-camera.y-y-36;
 const tail=Math.max(0,t-.18);
 const px=u=>x+dx*(1-u),py=u=>y+dy*(1-u)-54*u*(1-u);
 ctx.save();ctx.globalAlpha=.88;ctx.lineCap='round';
 ctx.strokeStyle=row.tint;ctx.lineWidth=5;
 ctx.beginPath();ctx.moveTo(px(tail),py(tail));ctx.lineTo(px(t),py(t));ctx.stroke();
 ctx.fillStyle='#fff9d8';ctx.beginPath();ctx.arc(px(t),py(t),4,0,Math.PI*2);ctx.fill();
 ctx.restore();
}
function impact(ctx,row,x,y,elapsed){
 const span=row.dead||row.event==='level'?560:300;
 if(elapsed>=span||!ctx.beginPath)return;
 const t=elapsed/span;
 ctx.save();ctx.globalAlpha=(1-t)*.94;ctx.strokeStyle=row.color;ctx.lineWidth=2;
 if(row.event==='cast'){
  ctx.strokeStyle=row.tint;
  ctx.beginPath();ctx.ellipse(x,y+22,30-10*t,11-6*t,0,0,Math.PI*2);ctx.stroke();
  for(let i=0;i<5;i++){
   const a=i*Math.PI*.4+t*2;
   ctx.fillStyle=row.tint;ctx.fillRect(x+Math.cos(a)*25,y+15+Math.sin(a)*9-t*32,3,5);
  }
 }else if(row.event==='interrupt'){
  const d=9+8*t;
  ctx.beginPath();ctx.moveTo(x-d,y-d);ctx.lineTo(x+d,y+d);
  ctx.moveTo(x+d,y-d);ctx.lineTo(x-d,y+d);ctx.stroke();
 }else if(row.event==='hit'){
  if(row.family==='area'){
   ctx.strokeStyle=row.tint;
   ctx.beginPath();ctx.ellipse(x,y+26,22+t*38,11+t*19,0,0,Math.PI*2);ctx.stroke();
  }
  const radius=(row.critical||row.dead?34:21)*(1-(1-t)**3);
  ctx.beginPath();
  for(let i=0;i<8;i++){
   const angle=i*Math.PI/4+.24,dx=Math.cos(angle)*radius,dy=Math.sin(angle)*radius;
   ctx.moveTo(x+dx*.38,y+dy*.38);ctx.lineTo(x+dx,y+dy);
  }
  ctx.stroke();
 }else if(row.event==='heal'&&row.amount>0){
  const r=6+t*5;ctx.lineWidth=4;y-=t*16;
  ctx.beginPath();ctx.moveTo(x-r,y);ctx.lineTo(x+r,y);
  ctx.moveTo(x,y-r);ctx.lineTo(x,y+r);ctx.stroke();
 }
 if(row.dead||row.event==='level'||row.event==='guard'||row.event==='effect'){
  const r=15+t*24;
  ctx.beginPath();ctx.ellipse(x,y+26-t*8,r,r*.45,0,0,Math.PI*2);ctx.stroke();
 }
 // A small rising spirit accompanies a confirmed monster death. It carries
 // no information about a drop: only the published ground rows are pickable.
 if(row.dead&&row.event==='hit'&&row.kind==='monster'){
  x+=Math.sin(t*7)*4;y-=10+t*45;
  ctx.fillStyle='#f5fcff';ctx.strokeStyle='#86b3db';
  ctx.beginPath();ctx.arc(x,y,10,Math.PI,Math.PI*2);
  ctx.lineTo(x+11,y+11);ctx.lineTo(x+4,y+7);ctx.lineTo(x,y+11);
  ctx.lineTo(x-5,y+7);ctx.lineTo(x-10,y+11);ctx.lineTo(x-10,y);
  ctx.fill();ctx.stroke();
  ctx.strokeStyle='#fff09b';
  ctx.beginPath();ctx.ellipse(x,y-14,9,3,0,0,Math.PI*2);ctx.stroke();
  ctx.fillStyle='#587496';
  ctx.fillRect(x-4,y-3,2,4);ctx.fillRect(x+2,y-3,2,4);
 }
 ctx.restore();
}
// One sink per world. Connection has already validated each live publication.
// Do not retain snapshots, infer results from bars, or re-emit sounds on repaint.
function createFeedback(view,clock=()=>performance.now()){
 const data=view.canvas.dataset,active=[];
 const reduced=root.matchMedia?.('(prefers-reduced-motion: reduce)');
 const animated=()=>!reduced?.matches&&view.effects?.checked!==false;
 let last=-1,count=0;
 function clear(){
  active.length=0;
  if(view.self)delete view.self.recoilUntil;
  for(const actors of [view.game?.enemies,view.game?.companions])
   if(actors)for(const actor of actors.values())delete actor.recoilUntil;
  data.feedbackActive='0';
 }
 function reset(){
  clear();last=-1;count=0;
  data.feedbackCount='0';delete data.feedbackKind;
 }
 function describe(e,world){
  const target=['attack','cast','interrupt'].includes(e.kind)?'source':'target';
  const kind=e[target+'_kind'],id=e[target];
  const actor=combatActor(world,kind,id);
  if(!actor?.cell||actor.id!==id)return;
  const n=e.amount,source=e.source_kind==='pet'?world.pets?.find(p=>p.id===e.source):null;
  const by=source?'宠'+(source.slot+1)+' ':'';
  const name=e.skill&&world.game.skills?.rows?.find(s=>s.key===e.skill)?.name;
  let text,color='#ffeaab';
  switch(e.kind){
   case 'attack':text=by+'已下令';break;
   case 'cast':text=by+'施放'+(name||'技能');color='#b4edff';break;
   case 'interrupt':text=by+'施法中断';color='#ffbe94';break;
   case 'stop':text='已停攻';break;
   case 'miss':text=by+'落空';color='#d3dce9';break;
   case 'guard':text='抵挡';color='#a4d6ff';break;
   case 'effect':text=(name||'状态')+'生效';color='#bfdeff';break;
   case 'heal':text=n?'+'+n:'未恢复';color=n?'#83ffbf':'#d3dce9';break;
   case 'hit':
    text=by+(e.critical?'暴击 ':'')+'−'+n+(e.dead?(kind==='monster'?' 击败':' 倒地'):'');
    color=kind!=='monster'?'#ff938d':e.critical?'#ffc44a':source?'#abf4e1':'#fff6db';break;
   case 'level':text='升至 Lv.'+n+(e.points>0?'  属性点 +'+e.points:'');break;
   case 'pickup':{
    const item=world.game.economy?.items?.[e.resource];
    const pet=e.resource>100000&&world.game.pets?.names?.[e.resource-100000];
    const name=item?.name||(pet?pet+'核心':'');
    const rare=item?.rare||e.resource===100195;
    text=(rare?'★ 稀有 · ':'')+'拾取'+(name?' '+name:'')+' ×'+n;
    if(pet&&!item&&n===1)text+=' · 已入宠物口袋';
    if(rare)color='#ffe375';
    break;
   }
   case 'revive':text='回城复活 · 扣除 '+n+' GP';break;
   default:return;
  }
  const family=skillTheme(e.skill),caster=combatActor(world,e.source_kind,e.source);
  const origin=family==='ranged'&&e.kind==='hit'&&caster?.cell?.slice();
  const tint=e.skill==='fireball'||e.skill==='pet_flame'?'#ff9754':
   family==='heal'?'#8dffbe':family==='area'?'#dfacff':family==='strike'?'#ffe096':'#9ae4ff';
  const sound=e.kind==='hit'?(e.critical?'critical':'battle'):
   ['cast','effect','interrupt','guard','level','pickup'].includes(e.kind)?e.kind:
   e.kind==='heal'&&n?'heal':null;
  const important=['level','revive','pickup','interrupt'].includes(e.kind)||e.dead;
  const focused=kind==='monster'&&(id===world.game.target||id===view.game?.monsters?.value);
  return {kind,id,text,color,family,origin,tint,sound,source:e.source,skill:e.skill,
   cell:actor.cell.slice(),important,priority:important?3:focused?2:1,
   event:e.kind,amount:e.amount,critical:e.critical,dead:e.dead};
 }
 function receive(events,state){
  if(state!==view.state||!state?.ready||!view.transport.connected||root.document?.hidden||
     !Number.isSafeInteger(state.last_event_id)||last>=state.last_event_id)return;
  last=state.last_event_id;
  const now=clock(),seen=new Set(),cues=new Set();
  for(const e of events){
   if(!e||seen.has(e.id)||e.version!==state.world.game.version||
      !e.id?.startsWith(last+':')||!Number.isSafeInteger(e.amount)||e.amount<0)continue;
   seen.add(e.id);
   const row=describe(e,state.world);
   if(!row)continue;
   if(e.skill&&e.kind!=='cast'){
    const i=active.findIndex(a=>a.event==='cast'&&a.source===e.source&&a.skill===e.skill);
    if(i>=0)active.splice(i,1);
   }
   if(e.kind==='hit'&&row.kind==='hero'&&e.amount>0&&view.self&&animated())
    view.self.recoilUntil=now+180;
   const limit=animated()?14:5;
   if(active.length>=limit){
    const low=Math.min(...active.map(r=>r.priority));
    if(row.priority<low)continue;
    active.splice(active.findIndex(r=>r.priority===low),1);
   }
   // Never launch from intent alone. A server-confirmed ranged hit travels
   // for 135 ms before its spark. Authoritative state has already advanced.
   const delay=animated()&&row.origin?135:0;
   if(animated()&&e.kind==='hit'&&!e.dead&&e.amount>0&&row.kind!=='hero'){
    const actor=(row.kind==='pet'?view.game?.companions:view.game?.enemies)?.get(row.id);
    if(actor)actor.recoilUntil=now+delay+200;
   }
   if(row.sound)cues.add(delay?'flight':row.sound);
   active.push({...row,at:now,delay,duration:row.important?1800:940});
   data.feedbackKind=e.kind;
   data.feedbackCount=String(++count);
  }
  data.feedbackActive=String(active.length);
  for(const cue of [...cues].slice(0,3))view.sounds?.play(cue);
 }
 function draw(now,occupied=[]){
  if(!active.length)return;
  if(root.document?.hidden||!view.transport.connected)return clear();
  const {ctx,camera,canvas}=view,boxes=[],labels=[];
  const hero=view.self?.pos||root.WorldNavigation.gridToWorld(...view.state.world.player.cell);
  const hx=hero.x-camera.x,hy=hero.y-camera.y;
  const classic=root.document?.getElementById?.('target-strip');
  ctx.save();
  ctx.font='bold 17px system-ui';ctx.textAlign='center';ctx.lineWidth=4;ctx.lineJoin='round';
  for(let i=active.length-1;i>=0;i--){
   const row=active[i],elapsed=Math.max(0,now-row.at);
   const age=Math.max(0,(elapsed-row.delay)/row.duration);
   if(age>=1||!combatActor(view.state.world,row.kind,row.id)){active.splice(i,1);continue}
   const point=root.WorldNavigation.gridToWorld(...row.cell);
   const x=Math.round(point.x-camera.x),base=point.y-camera.y;
   if(x<0||x>canvas.width||base<0||base>canvas.height+80)continue;
   if(row.delay&&elapsed<row.delay&&animated()){
    flight(ctx,camera,row,x,base-28,elapsed/row.delay);continue;
   }
   if(row.delay&&!row.landed){
    row.landed=true;
    if(elapsed-row.delay<120)view.sounds?.play(row.sound);
   }
   if(animated())impact(ctx,row,x,base-28,Math.max(0,elapsed-row.delay));
   labels.push({row,x,base,age});
  }
  // Give confirmed outcomes the closest clear space. Keep the hero visible
  // when many pet strikes land on an enemy immediately below the player.
  if(labels.length>5)labels.sort((a,b)=>b.row.priority-a.row.priority);
  for(const {row,x:anchor,base,age} of labels){
   if(!row.important&&boxes.filter(b=>b.id===row.id).length>=3)continue;
   const limit=canvas.width-8;
   const w=Math.min(limit,ctx.measureText(row.text).width)/2+4;
   const x=Math.max(w,Math.min(canvas.width-w,anchor));
   const above=Math.round(base-97-(animated()?age*33:0));
   const protect=Math.abs(hx-x)<w+28;
   const direction=above<48||protect&&base>hy&&above<hy+42?1:-1;
   // Reuse this frame's actual HP/name rectangles. Keep the opposite side
   // available when a pet stack leaves no room above a close-range target.
   const center=classic&&Math.abs(canvas.width/2-x)<w+canvas.width*.24;
   const top=center?Math.ceil(canvas.height*.17):18;
   const end=center?Math.floor(canvas.height*.83):canvas.height-5;
   function slot(step){
    for(let y=step<0?above:Math.round(base+46);y>=top&&y<=end;y+=step*24){
     if(protect&&y>=hy-81&&y<=hy+37)continue;
     if(boxes.some(b=>Math.abs(b.x-x)<b.w+w&&Math.abs(b.y-y)<24))continue;
     if(occupied.some(b=>Math.abs(b.x-x)<b.r+w&&y+6>b.y&&y-21<b.bottom))continue;
     return y;
    }
   }
   const y=slot(direction)??slot(-direction);
   if(y===undefined)continue;
   boxes.push({x,y,w,id:row.id});
   ctx.globalAlpha=animated()?Math.min(1,4*(1-age)):1;
   ctx.strokeStyle='#172138';ctx.strokeText(row.text,x,y,limit);
   ctx.fillStyle=row.color;ctx.fillText(row.text,x,y,limit);
  }
  ctx.restore();
  if(data.feedbackActive!==String(active.length))data.feedbackActive=String(active.length);
 }
 reset();
 view.effects?.addEventListener('change',clear);
 root.document?.addEventListener?.('visibilitychange',()=>{if(root.document.hidden)clear()});
 return {receive,reset,draw};
}
root.BattleHUD={skillTheme,createFeedback,mount,project,positionGate,createCard,paintCard,meter};
})(typeof window==='object'?window:globalThis);
