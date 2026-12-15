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
root.BattleHUD={mount,project,positionGate,createCard,paintCard,meter};
})(typeof window==='object'?window:globalThis);
