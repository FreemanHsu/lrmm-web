(function(root){
'use strict';
const pendingKey='lrmm.remake.pending.v1';
const errors={
 NPC_REQUIRED:'请先与对应的 NPC 交谈并选择服务。', STALE_NPC:'这次交谈已结束，请重新与 NPC 交谈。',
 INVALID_STATE:'当前无法执行，请核对角色状态。',
 PARTY_DENIED:'只有当前队长可执行此操作。', PARTY_OFFLINE:'玩家未在线，请检查角色名。',
 GUILD_DENIED:'当前职务无此权限。', GUILD_STATE:'公会关系已变化。', STALE_GUILD:'名单已更新，请重新选择。', GUILD_NAME_TAKEN:'已有同名公会。',
 GUILD_NAME:'公会名称须为 2 至 12 个字母、汉字或数字。', GUILD_TARGET:'未找到符合条件的角色。', TRADE_STALE:'交易已结束或报价已变化，请重新核对。', TRADE_BUSY:'一方已在交易中。', TRADE_RANGE:'请在同一地图三格内停下再交易。',
 INVALID_TRADE:'请核对双方报价，至少一方需提供资产。', BOUND_MISMATCH:'绑定与可交易物品不能合堆。', BOUND_ASSET:'绑定资产仅限本人使用。',
 NO_GLASSES_SLOT:'精确护镜需要由口袋中存活的合成宠穿戴。', PET_PROTECTED:'已保护，不能用于合成或交易。可在 T 窗解除保护。', CONFIRM_UNPROTECT:'请先确认解除个体保护。', PARTY_STALE:'队伍已变化，请重新选择。', PARTY_FULL:'队伍已满，包括离线保留席位。',
 PARTY_BUSY:'对方已在队伍中或有待处理的邀请。', PARTY_RANGE:'只能邀请同图玩家或在线好友。',
 PARTY_INVITE:'邀请已失效，请重新邀请。',
 SOCIAL_TARGET:'请核对对方的完整角色名。',SOCIAL_DENIED:'对方拒收消息或你没有该频道的权限。',
 SOCIAL_STATE:'好友关系已变化，请核对名单。',RATE_LIMITED:'操作过于频繁，请稍后再试。',
 INVALID_REQUEST:'请检查输入内容。',ID_CONFLICT:'请求号已用于其他操作。',
 MATERIAL_LIMIT:'本次任务材料已足够，背包和仓库合计已达所需数量。',
 INVALID_SKILL:'未知技能。', SKILL_MAX:'技能已满级。', NO_SKILL_POINTS:'技能点不足。', SKILL_UNLEARNED:'请先学习该技能。',
 CAST_BUSY:'正在施法。', SKILL_COOLDOWN:'技能还在冷却。', INVALID_PET:'请选择出战宠物。', INSUFFICIENT_MP:'魔法不足。',
 QUEST_STATE:'任务阶段已变化，请核对任务簿。', QUEST_PREREQUISITE:'请先完成前置任务。', QUEST_MATERIAL:'任务材料不足。',
 CONFIRM_QUEST:'请核对任务详情，确认后再办理。', QUEST_CLASS:'仅限波伊接取这项任务。',
 QUEST_PET:'请选择口袋中未保护、未装备的指定石化核心。', QUEST_PET_COUNT:'口袋中只能有一只飞天龙，请先将其余同种宠物存入仓库。',
 TOO_FAR:'距离太远，请靠近至 5 格内。', DROP_GONE:'物品已被拾取或消失。', PROTECTED:'物品仍在归属保护期。',
 NO_POINTS:'没有可用属性点。', ALREADY_CLAIMED:'这份奖励已领取。', STALE_ASSETS:'资产已变更，请核对最新数值。',
 INVALID_ACTION:'无法执行此操作。', INVALID_AMOUNT:'请核对数量与可用余额。', INVALID_SLOT:'目标格不合适，请重新选择。',
 VAULT_FULL:'仓库已满。', WRONG_TEMPLATE:'角色无法使用这件装备。', LEVEL_LOW:'等级不足。', ALREADY_FULL:'当前已满，无需补充。',
 ALREADY_HOME:'已在回城地点，无需使用回城卷。', STALE_QUOTE:'报价已过期，请重新查看。', PRICE_CHANGED:'单价或总价已变，请重新核对。',
 CONFIRM_FULL:'已经补满。如仍要消耗一瓶，请先确认。', ITEM_COOLDOWN:'该药还在冷却，主人与出战宠物共用同种药的间隔。',
 CONFIRM_RETURN:'请先确认回城地点与卷轴。', CONFIRM_DYE:'请先核对发色与消耗。', CONFIRM_EXPIRE:'请先确认清除过期物品。',
 PASS_HELD:'背包或仓库中已有有效的废墟通行证。',
 PASS_EXPIRED:'废墟通行证已过期，请核对背包。', PASS_REQUIRED:'请将有效的废墟通行证放在背包中。',
 RING_REQUIRED:'背包中缺少传送戒指。', CONFIRM_PASSAGE:'请先向传送人确认目的地。',
 NOT_EXPIRED:'物品仍在有效期内。', MIX_BOOK_UNAVAILABLE:'仅首次合成且成功率未达 100% 时可用合成之书。',
 PET_NOT_TEAM:'请选择一只存活的出战宠物。', NOT_PETRIFIED:'请选择口袋里的石化宠物。',
 CONFIRM_RARE:'出售稀有或强化物品须再次确认。', INSUFFICIENT_GOLD:'金币不足。', GOLD_OVERFLOW:'余额将超出上限。',
 PET_DEAD:'宠物待复活。', PET_ALIVE:'宠物仍然存活。', PET_EQUIPPED:'请先卸下宠物装备。', PET_STORED:'请先从仓库取出宠物。',
 NO_ITEM:'背包中缺少所需物品。', NO_RECIPE:'该方向没有开放的配方。', CONFIRM_MIX:'请核对素材与费用后确认。',
 NOT_IN_POCKET:'请先把宠物收入口袋。', POCKET_FULL:'宠物口袋已满。',
 NOT_FOR_SALE:'该物品无法出售。',
 BLOCKED:'目标格受阻，请重新选点。', NO_ROUTE:'没有可通行的路线。', STALE_ENTRY:'已切换地图，请重新选点。',
 STALE_INPUT:'已被更新的移动指令替代。', INVALID_TARGET:'目标超出地图范围。',
 AUTH_FAILED:'账号或密码错误。', ALREADY_ACTIVE:'该账号已在线，请先退出原会话。',
 SESSION_EXPIRED:'会话已过期，请重新登录。', INVALID_NAME:'名称限 2–12 个字母、汉字或数字。',
 NAME_TAKEN:'角色名已被使用。', FULL:'三个角色槽已满。', SLOT_TAKEN:'该角色槽已被使用。',
 STALE_SELECTION:'角色列表已更新，请重新选择。', SPAWN_UNAVAILABLE:'出生地图暂不可用，请重新选择角色。',
 STALE_SESSION:'会话已变更，请刷新。', NOT_OWNED:'角色不属于当前账号。', UNAVAILABLE:'该功能尚未开放。'
};
const cell=a=>Array.isArray(a)&&a.length===2&&a.every(n=>Number.isInteger(n)&&n>=0&&n<256);
function validMotion(m,from){
 if(!m||!cell(from)||typeof m.moving!=='boolean'||
    !Number.isInteger(m.direction)||m.direction<0||m.direction>7)return false;
 const path=m.preview??[];
 if(!Array.isArray(path)||path.length>4||m.moving!==(path.length>0))return false;
 for(const step of path){
  if(!cell(step)||Math.max(...step.map((v,i)=>Math.abs(v-from[i])))!==1)return false;
  from=step;
 }
 return true;
}
function validWorld(w){
 const m=w.motion;
 return Array.isArray(w.maps)&&w.maps.some(r=>r.map===w.map)&&w.maps.every(r=>/^\d{3}$/.test(r.map))&&
  validMotion(m,w.player.cell)&&cell(m.target)&&Number.isSafeInteger(m.input_seq)&&m.input_seq>=0&&
  w.entities&&Object.entries(w.entities).every(([id,p])=>id!==w.player.id&&p.id===id&&validMotion(p,p.cell))&&
  (w.exits??[]).every(g=>cell(g.exit)&&w.maps.some(r=>r.map===g.to));
}
const natural=n=>Number.isSafeInteger(n)&&n>=0;
const decimal=n=>typeof n==='string'&&/^(0|[1-9]\d*)$/.test(n);
function validSupplies(e){
 if(e.now_ms!==undefined&&!natural(e.now_ms))return false;
 const timers=e.medicine_ready;
 if(timers!==undefined&&(!timers||typeof timers!=='object'||Array.isArray(timers)||
    !Object.entries(timers).every(([k,t])=>e.items[k]?.medicine&&natural(t))))return false;
 return Object.values(e.items).every(d=>{
  if(!d||d.no_trade!==undefined&&typeof d.no_trade!=='boolean')return false;
  if(d.dye_color!==undefined&&(!natural(d.dye_color)||!d.dye_color||d.dye_color>65535))return false;
  const m=d.medicine;
  return m===undefined||['hp','mp'].includes(m?.stat)&&natural(m.amount)&&m.amount>0&&natural(m.delay_ms);
 });
}
function validEconomy(g){
 const e=g.economy;
 if(!e)return true;
 if(!decimal(e.bank)||!e.effective||!Array.isArray(e.vault)||!e.gear||!e.items||!validSupplies(e))return false;
 const item=i=>i&&typeof i.id==='string'&&i.id&&natural(i.kind)&&natural(i.qty)&&i.qty>0&&
  decimal(e.items[i.kind]?.sell)&&i.qty<=e.items[i.kind].limit&&
  (i.kind===8178?i.qty===1&&natural(i.expires_at)&&i.expires_at>0:i.expires_at===undefined)&&
  natural(i.upgrade??0)&&(i.upgrade??0)<=10&&natural(i.misses??0)&&
  (!i.upgrade||e.items[i.kind].part&&i.qty===1)&&(!i.misses||i.upgrade>=7&&i.upgrade<10&&i.misses<5);
 const container=items=>items.length<=80&&items.every(i=>item(i)&&natural(i.slot)&&i.slot<80)&&
  new Set(items.map(i=>i.slot)).size===items.length;
 const bag=g.bag??[],worn=Object.values(e.gear);
 if(!container(bag)||!container(e.vault)||!worn.every(item))return false;
 const owned=[...bag,...e.vault,...worn];
 if(new Set(owned.map(i=>i.id)).size!==owned.length)return false;
 const counter=n=>cell(n?.cell)&&typeof n.npc==='string'&&typeof n.near==='boolean'&&
  typeof n.quote==='string'&&natural(n.expires);
 const shelf=n=>Array.isArray(n.lines)&&n.lines.every(i=>natural(i?.slot)&&natural(i.kind)&&
  e.items[i.kind]&&decimal(i.price)&&i.price!=='0')&&new Set(n.lines.map(i=>i.slot)).size===n.lines.length;
 const t=e.counter;
 return counter(e.storage)&&counter(e.shop)&&shelf(e.shop)&&
  (t==null||counter(t)&&/^(merchant|clerk|maker):[1-9]\d*$/.test(t.npc)&&shelf(t)&&
   t.npc===g.contact?.target&&t.revision===g.contact.revision&&t.near===g.contact.near);
}
function validContact(g){
 const n=g.contact;
 if(g.contact_seq===undefined)return n==null;
 return natural(g.contact_seq)&&(n==null||
  n.revision===g.contact_seq&&n.revision>0&&typeof n.target==='string'&&!!n.target&&
  typeof n.branch==='string'&&typeof n.near==='boolean'&&natural(n.expires));
}
function validTraining(v){
 const steps=s=>['main','sub','both'].every(k=>natural(s?.[k])&&s[k]<200);
 return v===undefined||natural(v?.owner_required)&&v.owner_required>=1&&v.owner_required<=200&&
  natural(v.rank)&&v.rank>=1&&v.rank<=7&&natural(v.mp)&&natural(v.next_mp)&&steps(v.next_level)&&steps(v.next_rank);
}
function validPets({game:g,pets=[],entities}){
 const d=g.pets;
 if(!d)return true;
 const capacity={team:3,pocket:20,vault:80};
 const ids=new Set(),slots=new Set();
 if(!Array.isArray(d.list)||!Array.isArray(d.previews)||!natural(d.mix_skill)||!natural(d.revive_cost))return false;
 for(const p of d.list){
  const slot=p.place+'-'+p.slot;
  if(!p.id||typeof p.id!=='string'||ids.has(p.id)||slots.has(slot)||!natural(p.slot)||!(p.slot<capacity[p.place])||
     (p.protected!==undefined&&typeof p.protected!=='boolean')||!natural(p.mix_count??0)||(p.mix_count??0)>65535||!natural(p.kind)||!natural(p.level)||!natural(p.xp)||!natural(p.bonus)||!natural(p.hp)||!natural(p.mp)||
     !Number.isInteger(p.iv??0)||Math.abs(p.iv??0)>8||!natural(p.max_hp)||!natural(p.max_mp)||p.hp>p.max_hp||p.mp>p.max_mp||!p.max_hp)return false;
  ids.add(p.id);slots.add(slot);
 }
 if(d.techniques&&(!Array.isArray(d.techniques)||d.techniques.length!==10||
    !d.techniques.every((t,i)=>t.tier===i+1&&natural(t.xp)&&t.xp<=9999&&natural(t.rate_bp)&&t.rate_bp<=10000)))return false;
 const fields=new Set();
 const visible=rows=>Array.isArray(rows)&&rows.length<=3&&rows.every(p=>{
  if(!p.id||typeof p.id!=='string'||fields.has(p.id)||!cell(p.cell)||!natural(p.slot)||p.slot>=3||
     !natural(p.hp)||!natural(p.max_hp)||!p.max_hp||p.hp>p.max_hp)return false;
  fields.add(p.id);return true;
 });
 return visible(pets)&&pets.every(p=>d.list.some(q=>q.id===p.id&&q.place==='team'&&q.slot===p.slot&&q.kind===p.kind))&&
  Object.values(entities||{}).every(peer=>visible(peer.pets||[]))&&
  d.previews.every(r=>validTraining(r.training)&&ids.has(r.main)&&ids.has(r.sub)&&r.main!==r.sub&&natural(r.cost)&&natural(r.chance)&&r.chance<=100&&
   (r.book_rate_bp===undefined||natural(r.book_rate_bp)&&r.book_rate_bp<=10000)&&
   (!d.techniques||natural(r.rate_bp)&&r.rate_bp<=10000&&Math.floor(r.rate_bp/100)===r.chance&&
    Number.isInteger(r.tier)&&r.tier>=1&&r.tier<=10&&r.heritage?.level===r.level)&&typeof r.allowed==='boolean');
}
function validStory(sites,map){
 // Releases before the story projection omitted it. A present projection
 // must be safe to iterate and index before any world or NPC code sees it.
 if(sites===undefined)return true;
 if(!Array.isArray(sites))return false;
 const seen=new Set(),text=s=>typeof s==='string'&&!!s.trim();
 for(const s of sites){
  if(!s||!natural(s.person)||!s.person||seen.has(s.person)||!natural(s.id)||
    s.key!=='story:'+s.id+':'+s.person||s.map!==undefined&&s.map!==map||
    !cell(s.cell)||!cell(s.stand)||!text(s.name)||!text(s.label)||typeof s.near!=='boolean'||
    !['look','start','finish','step'].includes(s.mode)||!s.id&&s.mode!=='look'||
    s.mode==='step'&&!['ask','pick','read'].includes(s.step)||
    !Array.isArray(s.pages)||!s.pages.length||!s.pages.every(p=>text(p?.text)&&text(p?.answer)))return false;
  seen.add(s.person);
 }
 return true;
}
function storyVersion(body){
 if(typeof body?.npc==='string'&&body.npc.startsWith('story:')){
  return natural(body.asset_version)?body.asset_version+1:null;
 }
}
function validGame({game:g,player:p,map,monsters,drops}){
 const list=(items,valid)=>Array.isArray(items)&&new Set(items.map(i=>i.id)).size===items.length&&
  items.every(i=>typeof i.id==='string'&&i.id&&natural(i.kind)&&valid(i));
 return g&&validContact(g)&&validStory(g.story,map)&&natural(g.version)&&natural(g.points)&&decimal(p.gold)&&decimal(p.experience)&&
  natural(p.stats?.hp)&&natural(p.stats.mp)&&natural(g.max_hp)&&natural(g.max_mp)&&
  list(g.bag??[],i=>natural(i.slot)&&natural(i.qty)&&i.qty>0)&&validEconomy(g)&&
  list(monsters??[],i=>cell(i.cell)&&natural(i.hp)&&natural(i.max_hp))&&
  list(drops??[],i=>cell(i.cell)&&natural(i.qty)&&i.qty>0);
}
function checkState(s){
 if(!s||!['selecting','entering','online'].includes(s.phase)||
    ![s.epoch,s.version,s.selection_id,s.last_event_id,s.entry_generation].every(n=>Number.isSafeInteger(n)&&n>=0)||
    !Array.isArray(s.characters)||!Array.isArray(s.features)||s.ready!==(s.phase==='online'))throw Error('snapshot');
 if(s.ready){
  const p=s.world?.player;
  const w=s.world;
  if(!p||w.map!==p.map||!/^\d{3}$/.test(p.map)||!cell(p.cell)||!s.entry_generation||s.features.includes('game')&&(!validGame(w)||!validPets(w))||
     (s.features.includes('move')?
       !validWorld(w):
       p.map!=='057'||p.cell.join(',')!=='91,110')||
     !s.characters.some(c=>c.id===p.id&&c.slot===p.slot&&c.head===p.head&&c.type===p.type&&c.name===p.name))throw Error('entry');
 }
 return s;
}
function advance(s,message){
 const e=JSON.parse(message.data);
 if(e.epoch<s.epoch)return s;
 if(e.epoch!==s.epoch||message.lastEventId!==String(e.id))throw Error('envelope');
 if(e.id<=s.last_event_id)return s;
 if(e.id!==s.last_event_id+1||e.version!==s.version+1||
    e.state?.version!==e.version||e.state.epoch!==e.epoch||e.state.last_event_id!==e.id||
    e.entry_generation!==e.state.entry_generation||e.entry_generation<s.entry_generation||e.entry_generation>s.entry_generation+1||
    (e.type!=='snapshot'&&e.entry_generation!==s.entry_generation))throw Error('gap');
 if(s.ready&&e.state.ready&&s.world.game&&!(e.state.world?.game?.version>=s.world.game.version))throw Error('assets');
 if(s.ready&&e.state.ready&&s.entry_generation===e.entry_generation&&
    (e.state.world?.map!==s.world.map||e.state.world.player?.id!==s.world.player.id||
     e.state.world.motion?.input_seq<s.world.motion?.input_seq||
     e.state.world.game?.contact_seq<s.world.game?.contact_seq))throw Error('entry');
 return checkState(e.state);
}
// Acknowledgement, applied effects and durable assets advance independently.
// Only forward typed results from a fresh, contiguous live publication.
const combatKinds=new Set(['attack','cast','hit','guard','miss','heal','effect','interrupt','stop','level','pickup','revive']);
function combatFeedback(previous,next){
 const sink=root.CombatFeedback;
 if(!sink)return;
 const same=previous?.ready&&next?.ready&&previous.epoch===next.epoch&&
  previous.world.player.id===next.world.player.id;
 const stay=same&&previous.entry_generation===next.entry_generation&&previous.world.map===next.world.map;
 try{
  if(!stay)sink.reset?.();
  if(!same||next.last_event_id!==previous.last_event_id+1||root.document?.hidden)return;
  const w=next.world,g=w.game,events=g?.combat_events;
  if(!Array.isArray(events)||!events.length)return;
  function actor(kind,id){
   if(typeof id!=='string'||!id)return false;
   if(kind==='hero')return id===w.player.id;
   if(kind==='pet')return w.pets?.some(p=>p.id===id);
   if(kind==='monster')return w.monsters?.some(m=>m.id===id);
   return false;
  }
  const current=events.filter((e,i)=>{
   if(!e||e.id!==next.last_event_id+':'+i||e.version!==g.version||!combatKinds.has(e.kind)||!natural(e.amount))return false;
   if(!stay&&e.kind!=='revive'||stay&&e.kind==='revive')return false;
   if(e.kind==='interrupt')return actor(e.source_kind,e.source)&&typeof e.skill==='string';
   if(!actor(e.target_kind,e.target))return false;
   if(e.kind==='pickup')return e.source_kind==='drop'&&typeof e.source==='string'&&e.source&&
     e.target_kind==='hero'&&natural(e.resource)&&e.resource>0&&e.amount>0;
   if(!actor(e.source_kind,e.source))return false;
   if(e.kind==='hit')return e.amount>0&&(e.critical===undefined||e.critical===true)&&(e.dead===undefined||e.dead===true);
   return !e.critical&&!e.dead;
  });
  if(current.length)sink.receive?.(current,next);
 }catch{/* A renderer failure cannot interrupt the authoritative stream. */}
}
// A branch is selected explicitly. Opening a panel or receiving a quote
// never sends an order or grants permission to write.
function serviceFor(action,target,g,contact,npc,fields){
 const selected=contact?.target;
 const vault=[selected?.startsWith('clerk:')?selected:'storage','storage'];
 switch(action){
  case 'buy': case 'sell':return [/^merchant:/.test(npc)?npc:'shop',action];
  case 'craft': case 'enhance':
   return [/^merchant:/.test(npc)||action==='craft'&&/^maker:/.test(npc)?npc:'shop','workshop'];
  case 'expire_item':return g.economy?.vault?.some(i=>i.id===target)?vault:null;
  case 'pet_pocket': case 'pet_team':
   return g.pets?.list?.some(p=>p.id===target&&p.place==='vault')?vault:null;
  case 'pet_vault':return vault;
  case 'deposit': case 'withdraw': case 'bank_in': case 'bank_out':
   return [/^clerk:/.test(npc)?npc:'storage','storage'];
  case 'pet_mix': case 'pet_revive': case 'pet_read':
   if(selected?.startsWith('mixer:')&&(selected!=='mixer:42'||action==='pet_revive'))return [selected,'pet'];
   return [selected==='assistant'?'assistant':'pet','pet'];
  case 'quest_start': case 'quest_finish': case 'quest_step':{
   if(action!=='quest_step'&&npc===undefined)return ['quest:'+target,'quest'];
   const mode=action.slice(6);
   const site=g.story?.find(s=>s.key===npc&&String(s.id)===target);
   // A quest number alone cannot authorize a different branch at the same
   // actor. The fruit return is the one alternative to picking on that page.
   if(!site||site.mode!==mode||fields.confirm!==true||
      mode==='step'&&site.step!==fields.key&&
       !(site.step==='pick'&&npc==='story:140:320'&&fields.key==='return'))return [null,mode];
   return [site.key,mode];
  }
  case 'travel':return ['travel','travel'];
  case 'passage':return [/^passage:/.test(npc)?npc:null,'to:'+target];
  case 'journey':return [/^guide:/.test(npc)?npc:null,'to:'+target];
  case 'set_home':return [/^home:/.test(npc)?npc:null,'home'];
 }
}
// The HTTP reply selects a revision. A stream snapshot can invalidate it,
// but never opens a window on its own, even for the very same actor/branch.
function activeContact(w,n){
 if(!n||n.expires<=w.clock?.server_tick||w.player?.stats?.hp===0)return null;
 const projected=w.game?.contact;
 if(w.game?.contact_seq!==undefined){
  if(projected?.revision!==n.revision||projected.target!==n.target||
     projected.branch!==n.branch||projected.expires!==n.expires)return null;
  return n.near&&!projected.near?null:projected;
 }
 const near=contactNear(w,n.target);
 if(n.near&&near===false)return null;
 return near&&!n.near?{...n,near:true}:n;
}
function contactNear(w,target){
 if(target.startsWith('story:'))return !!w.game.story?.find(s=>s.key===target)?.near;
 if(target.startsWith('passage:'))return w.game.passage?.target===target&&w.game.passage.near;
 if(target==='pet'||target==='assistant')return w.game.pets?.near;
 if(target==='travel')return w.travel?.near;
 if(target.startsWith('quest:'))return w.game.quests?.rows?.find(q=>'quest:'+q.id===target)?.near;
 return w.game.economy?.[target]?.near;
}
class RemakeConnection {
 constructor(view){
  this.view=view;
  this.generation=0;
  this.contentID=null;
  this.installationId='';
  this.schema=null;
  this.reloading=false;
  this.state=null;
  this.busy=false;
  this.connected=false;
  this.pending=null;
  this.inputSeq=0;
  this.npcSequence=0;
  this.contact=null;
  this.gameOp=null;
  try{this.pending=sessionStorage.getItem(pendingKey)}catch{}
 }
 remember(id){
  this.pending=id;
  try{if(id)sessionStorage.setItem(pendingKey,id);else sessionStorage.removeItem(pendingKey)}catch{}
 }
 async request(path,body){
  if(this.reloading)throw Error('content changed');
  const init={mode:'same-origin',redirect:'error',cache:'no-store',signal:AbortSignal.timeout(12000)};
  // WebKit sends Origin: null under the page's no-referrer policy.
  // Same-origin POSTs need the origin, never the page path or query.
  if(body)Object.assign(init,{method:'POST',referrerPolicy:'strict-origin',headers:{'Content-Type':'application/json','X-CSRF-Token':this.csrf},body:JSON.stringify(body)});
  const g=this.generation;
  const response=await fetch('/api/'+path,init);
  if(!body&&(path==='config'||path==='state')&&g===this.generation){
   const id=response.headers?.get('X-LRMM-Content');
   if(id&&/^[a-f0-9]{64}$/.test(id)){
    if(this.contentID&&id!==this.contentID){
     // Do not accept an older page's draft or erase pending receipt keys.
     this.reloading=true;
     this.stop();
     this.view.lock(true,'内容已更新，正在重新载入…');
     this.state=null;
     root.location.reload();
     throw Error('content changed');
    }
    this.contentID=id;
   }
  }
  const data=await response.json();
  if(!response.ok){
   const note=path==='trade'&&data.code==='FULL'?'一方背包已满，请腾出空格或调整双方报价。':errors[data.code];
   throw Object.assign(Error(note||'请求未完成，请核对状态。'),{status:response.status,code:data.code});
  }
  return data;
 }
 stop(){
  this.generation++;
  this.npcSequence++;
  this.waitingContact?.finish();
  this.contact=null;
  try{root.CombatFeedback?.reset?.()}catch{}
  this.gameOp=null;
  this.stream?.close();
  this.stream=null;
  clearTimeout(this.timer);
  this.connected=false;
 }
 offline(note){
  this.stop();
  this.remember(null);
  this.state=null;
  this.view.show(null,note);
  this.view.lock(false);
 }
 retry(){
  this.stop();
  this.view.lock(true,'连接中断，正在重新同步…');
  this.timer=setTimeout(()=>this.sync(),1200);
 }
 async sync(note=''){
  if(this.reloading)return;
  this.stop();
  const g=this.generation;
  this.view.lock(true,'正在同步会话…');
  try{
   const config=await this.request('config');
   if(g!==this.generation)return;
   if(config.mode!=='remake'||!config.csrf)throw Error('config');
   this.installationId=typeof config.installation_id==='string'&&/^[0-9a-f]{32}$/.test(config.installation_id)?config.installation_id:'';
   this.schema=Number.isSafeInteger(config.schema)?config.schema:null;
   this.csrf=config.csrf;
   const stream=this.stream=new EventSource('/api/events');
   const valid=()=>g===this.generation&&stream===this.stream;
   const queue=[];
   this.timer=setTimeout(()=>this.retry(),15000);
   stream.onopen=async()=>{
    if(!valid())return;
    try{
     let next=checkState(await this.request('state'));
     if(!valid())return;
     for(const event of queue)next=advance(next,event);
     queue.length=0;
     clearTimeout(this.timer);
     this.connected=true;
     this.publish(next,note);
    }catch(error){if(valid())this.failed(error,note)}
   };
   stream.onmessage=event=>{
    if(!valid())return;
    if(!this.connected){
     if(queue.length>=512)return this.retry();
     queue.push(event);
     return;
    }
    try{
     const next=advance(this.state,event);
     if(next!==this.state){
      const previous=this.state;
      this.publish(next);
      if(valid())combatFeedback(previous,next);
     }
    }catch{this.retry()}
   };
   stream.onerror=async()=>{
    if(!valid())return;
    this.stop();
    const closed=this.generation;
    this.view.lock(true,'连接中断，正在核对会话…');
    // EventSource hides the HTTP status. Probe only for expiry, never paint
    // this unsynchronized response. A valid lease needs a fresh subscription.
    try{await this.request('state');if(closed===this.generation)this.retry()}
    catch(error){if(closed===this.generation)this.failed(error,note)}
   };
  }catch(error){if(g===this.generation)this.failed(error,note)}
 }
 failed(error,note){
  if(error.status===401)this.offline(note||(this.state?errors.SESSION_EXPIRED:''));
  else this.retry();
 }
 publish(next,note=''){
  const prior=this.state;
  if(!next.ready||!prior?.ready||next.epoch!==prior.epoch||next.entry_generation!==prior.entry_generation||
     next.world.player.id!==prior.world?.player?.id){
   this.npcSequence++;
   this.contact=null;
  }else if(this.contact){
   this.contact=activeContact(next.world,this.contact);
   if(!this.contact)this.npcSequence++;
  }
  this.state=next;
  const wait=this.waitingContact;
  if(wait&&(wait.sequence!==this.npcSequence||next.world?.game?.contact_seq>=wait.revision))wait.finish();
  if(this.pending&&!this.busy){
   const found=next.receipts?.some(r=>r.request_id===this.pending);
   note=found?'已核对操作回执。':'未找到操作回执，请先核对当前角色列表。';
   this.remember(null);
  }
  const entered=next.ready&&next.features.includes('game')&&!this.gameOp;
  if(entered){
   const actor=next.world.player.id,installation=this.installationId;
   const legacy='lrmm.remake.game.v1.'+actor;
   const key=installation?'lrmm.remake.game.v2.'+installation+'.'+actor:legacy;
   const op=this.gameOp={key,id:null,waiting:false,note:'',installation};
   // A v1 request has no installation identity. A migrated world can still
   // answer a receipt lookup, but cannot establish authority to resubmit it.
   for(const source of installation?[key,legacy]:[legacy]){
    try{
     const record=JSON.parse(sessionStorage.getItem(source));
     const body=source===legacy?record:record?.body;
     if(!body||typeof body.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(body.request_id))continue;
     op.id=body.request_id;
     op.source=source;
     op.readOnly=!!installation&&(source===legacy||!this.contentID||record.content!==this.contentID||record.schema!==this.schema);
     if(op.readOnly)op.expectedStory=storyVersion(body);
     op.body=op.readOnly?null:body;
     break;
    }catch{}
   }
  }
  this.view.show(next,errors[next.code]||note);
  if(entered&&this.gameOp.id)this.checkGame();
  this.view.lock(this.busy||next.phase==='entering',next.phase==='entering'?'正在进入地图…':'');
  clearTimeout(this.timer);
  if(next.phase==='entering')this.timer=setTimeout(()=>this.sync(),5000);
 }
 async npc(action,target,branch='',revision=this.contact?.revision){
  const s=this.state,stale=()=>Object.assign(Error(errors.STALE_NPC),{code:'STALE_NPC'});
  if(!this.connected||!s?.ready||this.busy)throw stale();
  if(action!=='open'&&(!this.contact||this.contact.target!==target||this.contact.revision!==revision))throw stale();
  const {epoch,entry_generation}=s,sequence=++this.npcSequence;
  this.waitingContact?.finish();
  const prior=this.contact,contact_revision=action==='open'?0:revision;
  // Retire the old selection immediately, even when the response is lost.
  this.contact=null;
  let n;
  try{
   n=await this.request('npc',{epoch,entry_generation,action,target,branch,contact_revision});
  }catch(error){
   if(sequence!==this.npcSequence)throw stale();
   // The sentry leaves the initial prompt open on a failed ticket check.
   // Our dialog ends here. Retire only that exact unchosen prompt, without
   // ever putting its authority back into the local selection.
   if(action==='choose'&&target==='guide:1149'&&branch==='to:096'&&prior?.branch===''&&
      error.status===409&&(error.code==='PASS_REQUIRED'||error.code==='PASS_EXPIRED')&&
      this.state?.world?.game?.contact_seq===contact_revision&&activeContact(this.state.world,prior)){
    try{
     await this.request('npc',{epoch,entry_generation,action:'close',target,branch:'',contact_revision});
    }catch(closeError){
     if(sequence===this.npcSequence&&closeError.status===401)this.offline(closeError.message);
    }
    if(sequence!==this.npcSequence)throw stale();
   }
   if(error.status===401)this.offline(error.message);
   if(error.code==='TOO_FAR')throw Object.assign(Error('请走近 NPC 再交谈。'),{code:error.code});
   throw error;
  }
  if(sequence!==this.npcSequence)throw stale();
  if(action==='close'){
   if(n?.closed!==true)throw stale();
   return null;
  }
  if(!n||n.target!==target||n.branch!==branch||!natural(n.revision)||n.revision<=contact_revision||
     !natural(n.expires)||n.expires<=this.state.world.clock?.server_tick||typeof n.near!=='boolean')throw stale();
  // Wait for the corresponding stream publication (including a counter's
  // actual lines). A newer selection or expiry may skip this revision.
  if(this.state.world.game?.contact_seq<n.revision){
   await new Promise(resolve=>{
    const finish=()=>{clearTimeout(timer);this.waitingContact=null;resolve()};
    const timer=setTimeout(finish,12000);
    this.waitingContact={revision:n.revision,sequence,finish};
   });
  }
  if(sequence!==this.npcSequence)throw stale();
  this.contact=activeContact(this.state.world,n);
  if(!this.contact)throw stale();
  return this.contact;
 }
 // sessionStorage is scoped to this origin and tab. Keep only a credential-free
 // action for this character. On reload always query before offering a retry.
 async game(action,fields={}){
  const op=this.gameOp,s=this.state;
  if(!op||op.id||this.busy||!this.connected||!s?.ready||(op.installation||'')!==this.installationId)return;
  const {epoch,version,entry_generation}=s,request_id=crypto.randomUUID();
  const body={...fields,epoch,version,entry_generation,asset_version:s.world.game.version,request_id,action};
  delete body.contact_revision;
  const service=serviceFor(action,fields.target,s.world.game,this.contact,fields.npc,fields);
  if(service){
   const n=this.contact;
   if(!activeContact(s.world,n)||n.target!==service[0]||n.branch!==service[1])return this.gameNote(errors.NPC_REQUIRED);
   if(!n.near||s.world.motion?.moving)return this.gameNote('请靠近至 NPC 3 格内，并停稳后再试。');
   body.contact_revision=n.revision;
  }
  const record=op.installation?{content:this.contentID,schema:this.schema,body}:body;
  try{sessionStorage.setItem(op.key,JSON.stringify(record))}
  catch{this.gameNote('无法保存操作号，请允许本标签页使用会话存储。');return}
  op.id=request_id;op.body=body;
  return this.checkGame(true);
 }
 retryGame(){
  const op=this.gameOp;
  if(op?.absent&&!op.readOnly&&op.body?.epoch===this.state?.epoch)return this.checkGame(true);
 }
 gameNote(note){
  this.gameOp.note=note;
  this.view.gameChanged?.();
 }
 finishGame(note,keep=false){
  const op=this.gameOp;
  if(!keep)try{sessionStorage.removeItem(op.source||op.key)}catch{}
  op.waiting=false;op.id=null;op.absent=false;op.body=null;op.readOnly=false;op.source=null;
  delete op.expectedStory;
  this.gameNote(note);
 }
 async checkGame(submit=false){
  const op=this.gameOp;
  if(!op?.id||op.waiting||!this.connected)return;
  if(submit&&(op.readOnly||!op.body||(op.installation||'')!==this.installationId))return;
  const body=submit?op.body:null;
  op.waiting=true;op.absent=false;
  this.gameNote(body?'正在等待确认…':'正在核对操作回执…');
  try{
   const r=body?await this.request('game',body):await this.request('operations/'+encodeURIComponent(op.id));
   if(this.gameOp!==op)return;
   // A newer stream snapshot can precede this reply. Compare with the
   // submitted asset revision even on lookup or a read-only migration.
   const expected=op.readOnly?op.expectedStory:storyVersion(op.body);
   if(r.request_id!==op.id||!natural(r.version)||typeof r.result!=='string'||
      expected!==undefined&&(r.version!==expected||!r.result.trim()))throw Error('receipt');
   this.finishGame(op.body?.action==='cast'?'':(body?'':'已核对 · ')+r.result);
   return r;
  }catch(error){
   if(this.gameOp!==op)return;
   op.waiting=false;
   if(error.status===401)return this.offline(error.message);
   if(body){
    if(error.status>=400&&error.status<500){
     if((error.code==='STALE_NPC'||error.code==='NPC_REQUIRED')&&this.contact?.revision===body.contact_revision)this.contact=null;
     const message=error.code==='TOO_FAR'&&(body.npc||body.action.startsWith('pet_')||body.action.startsWith('quest_')||body.action==='travel')?'请靠近至 NPC 3 格内。':error.code==='FULL'?'背包已满。':
      error.code==='PET_PROTECTED'&&body.action==='quest_finish'?'这只宠物已保护，不能交付。':
      error.code==='DEAD'&&body.action.startsWith('quest_')?'请先复活角色，再与任务人物交谈。':
      error.code==='TOO_FAR'&&body.action==='pickup'?'请走到掉落物旁再拾取。':
      error.code==='INVALID_TARGET'&&(body.action==='pet_attack'||body.action==='group_attack'&&body.members?.[0]!=='hero')?'目标太远、有遮挡或已失效。按 T 核对首位宠物的射程，靠近后再试或重选目标。':
      error.code==='INVALID_TARGET'&&['attack','hero_attack','group_attack'].includes(body.action)?'目标太远、有遮挡或已失效。点「靠近」至 5 格内再试，或重选目标。':
      error.code==='INVALID_TARGET'?'目标已失效，请重选。':error.message;
     this.finishGame(message);
     return;
    }
    return this.checkGame();
   }
   op.absent=error.status===404;
   if(op.absent&&op.readOnly){
    this.finishGame('未找到旧版操作回执，请核对原存档。旧请求不会重提。',true);
    return;
   }
   if(op.absent&&op.body.epoch!==this.state.epoch){
    this.finishGame('原会话已失效，未找到回执，请核对资产。');
    return;
   }
   this.gameNote(op.absent?'暂无回执，原请求仍可能生效。请核对资产，勿重复操作。':'未能核对回执，请稍后再查。');
  }
 }
 // Movement is supersedable. Never lock the UI or replay it as a durable operation.
 async move(action,fields={}){
  const s=this.state,g=this.generation;
  if(this.busy||!this.connected||!s?.ready||!s.features.includes(action==='navigate'?'navigate':'move'))return;
  const input_seq=this.inputSeq=Math.max(this.inputSeq,s.world.motion.input_seq)+1;
  const {epoch,version,entry_generation}=s;
  const current=()=>g===this.generation&&input_seq===this.inputSeq&&this.state?.entry_generation===entry_generation;
  try{
   const result=await this.request('move',{...fields,epoch,version,entry_generation,input_seq,action});
   if(result.input_seq!==input_seq)throw Error('ack');
   if(current()&&this.connected&&this.state?.epoch===epoch)return true;
  }catch(error){
   if(!current())return;
   if(error.status===401)this.offline(error.message);
   else if(error.code==='STALE_INPUT'||error.code==='STALE_ENTRY'||!(error.status<500))this.sync('正在重新核对当前位置…');
   else this.view.movementError(error.message);
  }
 }
 async send(path,fields={}){
  if(this.reloading||this.busy||(!this.connected&&path!=='login'))return;
  const s=this.state;
  const body={...fields};
  const write=path!=='characters/templates';
  if(write)body.request_id=crypto.randomUUID();
  if(s){
   body.epoch=s.epoch;
   if(write)body.version=s.version;
   if(path==='logout')body.entry_generation=s.entry_generation;
   else body.selection_id=s.selection_id;
  }
  if(write&&s)this.remember(body.request_id);
  // Revocation closes the SSE channel before the HTTP reply can arrive.
  // Only the authenticated reply may confirm a save or cancellation.
  if(path==='logout'||path==='characters/cancel')this.stop();
  this.busy=true;
  this.view.lock(true,'正在等待服务器确认…');
  const g=this.generation;
  try{
   const answer=await this.request(path,body);
   if(g!==this.generation)return;
   if(!write){
    if(this.state===s)return answer.templates;
    return;
   }
   if(path==='logout'||path==='characters/cancel'){
    if(!answer.revoked||answer.replayed||path==='logout'&&(!Number.isSafeInteger(answer.saved_version)||answer.saved_version<s.version))throw Error('revocation');
    this.offline(path==='logout'?'已保存并下线。':'已取消选角并下线。');
    return;
   }
   this.remember(null);
   if(!s||this.state.version<answer.version)this.sync();
  }catch(error){
   if(g!==this.generation)return;
   if(error.status<500){
    this.remember(null);
    if(error.status===401||!s)this.offline(error.message);
    else this.sync(error.message);
   }else this.sync('上次请求结果未确认，请核对状态。');
  }finally{
   this.busy=false;
   if(this.connected&&this.state.phase!=='entering')this.view.lock(false);
  }
 }
}
if(typeof module==='object'&&module.exports)module.exports={advance,checkState,RemakeConnection,validPets,validEconomy,combatFeedback};
else root.RemakeConnection=RemakeConnection;
})(globalThis);
