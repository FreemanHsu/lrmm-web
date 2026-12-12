/* Static walking routes. Each plan is scoped to the current map and collision snapshot. */
(function(root){
'use strict';
const N=typeof module==='object'&&module.exports?require('./navigation.js'):root.WorldNavigation;
const C=typeof module==='object'&&module.exports?require('./map-collision.js'):root.MapCollision;
const integer=(v,lo=0,hi=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(v)&&v>=lo&&v<=hi;
const point=p=>p&&integer(p.x,0,255)&&integer(p.y,0,255);
const pair=p=>Array.isArray(p)&&p.length===2&&p.every(v=>integer(v,0,255));
const same=(a,b)=>a.x===b.x&&a.y===b.y;
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const inBox=(p,b)=>p.x>=b[0]&&p.x<=b[1]&&p.y>=b[2]&&p.y<=b[3];
const bytesEqual=(a,b)=>a?.length===b?.length&&a.every((v,i)=>v===b[i]);
// Directed s_gate rows (T791, T924, T942 and T085) and original XMP bounds.
// A box encloses the source cells, it never authorizes crossing another attr.
// Arrival bounds describe a region only. In particular 017/101 spans four
// staggered rows. A map change always requires a fresh server position.
const rows={
 '023:006':[104,[19,26,170,177],101,[224,229,181,193]],
 '006:003':[103,[48,63,220,226],102,[70,77,33,36]],
 '003:057':[103,[19,21,179,187],101,[173,177,81,89]],
 '057:003':[101,[179,181,83,86],103,[22,26,178,186]],
 '003:006':[102,[69,78,27,30],103,[50,62,215,219]],
 '006:023':[101,[230,234,182,193],104,[28,35,168,177]],
 '003:017':[101,[231,236,26,39],102,[32,37,132,141]],
 '017:003':[102,[26,30,132,143],101,[226,230,29,39]],
 '017:059':[101,[193,204,24,27],102,[71,78,228,230]],
 '059:017':[102,[71,78,232,233],101,[188,201,29,32]],
 '059:023':[101,[25,26,62,71],101,[219,225,63,66]],
 '023:059':[101,[228,233,63,70],101,[28,30,62,71]],
 // T944 traversed this pair. Only registered approaches are provided.
 '023:014':[102,[160,167,28,35],103,[149,154,217,225]],
 '014:023':[103,[147,155,226,231],102,[160,167,37,42]],
 // Original gate records at byte offsets 81 and 234.
 '014:025':[101,[179,194,18,32],103,[151,173,224,226]],
 '025:014':[103,[151,172,227,231],101,[176,184,31,38]],
 // s_gate.MYD offsets 225/495, 522/0 and 18/63. Each pair works both ways.
 '025:063':[102,[19,22,130,143],101,[220,222,184,192]],
 '063:025':[101,[220,229,188,197],102,[23,29,130,143]],
 '063:002':[104,[38,40,187,198],101,[228,232,88,100]],
 '002:063':[101,[233,238,84,104],104,[43,45,188,195]],
 '002:006':[103,[120,141,231,236],102,[42,53,32,39]],
 '006:002':[102,[42,54,29,31],103,[123,137,226,230]],
 '111:112':[152,[208,214,118,132],101,[25,29,174,182]],
 '112:111':[101,[20,24,174,182],152,[199,207,114,129]],
 '111:113':[151,[159,173,21,25],151,[117,129,224,229]],
 '113:111':[151,[117,130,230,234],151,[160,173,26,30]],
 '113:114':[152,[226,229,57,65],101,[29,33,196,204]],
 '114:113':[101,[25,28,198,206],152,[216,225,58,65]]
};
const neighbors=new Map();
for(const key of Object.keys(rows)){
 const [from,to]=key.split(':');
 if(!neighbors.has(from))neighbors.set(from,[]);
 neighbors.get(from).push(to);
}
// Original NPC positions and practice areas are landmarks only. They never
// identify a current entity or grant access to its services.
const landmarks=new Map([
 ['supply',     {map:'057',x:100,y:104,label:'道具商人',local:true}],
 ['synthesis',  {map:'057',x:119,y:108,label:'合成师',local:true}],
 ['warehouse', {map:'057',x:72,y:82,label:'仓库管理员'}],
 ['teleporter',{map:'057',x:159,y:101,label:'瞬移能手'}],
 ['guild',      {map:'057',x:70,y:151,label:'贝乐'}],
 ['eckert',    {map:'017',x:202,y:164,label:'埃克特'}],
 ['flying-pig',{map:'017',x:181,y:90,label:'飞天猪活动区',practice:true}],
 ['ling',      {map:'014',x:37,y:61,label:'凌柏林'}],
 ['tree',       {map:'017',x:125,y:87,label:'神树'}],
 ['migrita-shop',{map:'059',x:212,y:101,label:'杂货商人'}],
 ['bumai-shop', {map:'111',x:175,y:120,label:'杂货商人'}],
 ['forest-guide',{map:'113',x:63,y:41,label:'卡勒尼'}],
 // T950 observed several species nearby. The point lies within southern
 // XMP layer 1 (128..138,187..208) and never selects or promises a spawn.
 ['wetland',    {map:'014',x:133,y:198,label:'湿地练级点',practice:true}],
 // T1800 observed green vegetables near the belt drop. The southern
 // practice ground is a separate destination, not a reliable quest marker.
 ['green-veg',  {map:'014',x:173,y:122,label:'绿蔬活动区',practice:true}],
 ['hells-shop', {map:'063',x:145,y:174,label:'杂货商人'}],
 ['lovid',      {map:'002',x:134,y:121,label:'洛维德'}],
 ['flying-dragon',{map:'002',x:179,y:203,label:'飞天龙活动区',practice:true}],
 // Original mob 85 uses resource 101 on layer 1. The southern rectangle
 // is shared with other monsters. Check current visible targets on arrival.
 ['boxing-rabbit',{map:'025',x:78,y:208,label:'拳击兔活动区',practice:true}],
 ['practice',   {map:'023',x:203,y:149,label:'南侧练级点',practice:true}],
 ['chinchilla', {map:'023',x:98,y:196,label:'龙猫活动区',practice:true}]
]);
// Presentation only. An intermediate map must still describe its own exit.
function landmarkLabel(map,destination){
 const site=landmarks.get(destination);
 return site&&site.map===map?site.label:null;
}
function itinerary(map,destination){
 const site=landmarks.get(destination),end=site?.map??destination;
 if(!neighbors.has(map)||!neighbors.has(end)||site?.local&&map!==end)return [];
 const queue=[[map]],seen=new Set([map]);
 for(const path of queue){
  const current=path.at(-1);
  if(current===end)return path;
  for(const next of neighbors.get(current)){
   if(seen.has(next))continue;
   seen.add(next);queue.push([...path,next]);
  }
 }
 return [];
}
function edge(map,destination){
 const site=landmarks.get(destination);
 if(site&&site.map===map){
  const {x,y}=site,radius=site.practice?2:4;
  return Object.freeze({from:map,to:map,destination,kind:site.practice?'practice':'supply',
   anchor:Object.freeze({x,y}),radius,bounds:Object.freeze([x-radius,x+radius,y-radius,y+radius])});
 }
 const to=itinerary(map,destination)[1];
 if(!to)return null;
 const [attr,bounds,arrivalLayer,arrival]=rows[map+':'+to];
 return Object.freeze({from:map,to,destination,attr,bounds:Object.freeze([...bounds]),arrivalLayer,arrival:Object.freeze([...arrival])});
}
// Static map annotations share the planner's gate and landmark definitions.
function markers(map){
 const result=(neighbors.get(map)||[]).map(to=>{
  const [, [left,right,top,bottom]]=rows[map+':'+to];
  return {to,x:(left+right)/2,y:(top+bottom)/2};
 });
 for(const [destination,site] of landmarks)if(site.map===map){
  result.push({destination,x:site.x,y:site.y,label:site.label});
 }
 return result;
}
const canonical=e=>e&&equal(e,edge(e.from,e.destination));
const pointEdge=e=>e.kind==='supply'||e.kind==='practice';
function read(frame,e){
 if(!canonical(e)||!frame||!N||!C)return null;
 const {live,world,data,nav,sim,collision}=frame,p=collision?.projection;
 if(!live?.ready||!world||!data||!nav||!sim||live.collision?.status!=='active'||live.collision.current!==collision||
    world.map!==e.from||data.map!==e.from||p?.map!==e.from||p.status!=='active'||p.epoch!==live.epoch||
    !integer(live.epoch)||!integer(live.generation)||!integer(p.entry_generation,1)||!integer(p.revision)||
    p.width!==256||p.height!==256||data.width!==256||data.height!==256||nav.width!==256||nav.height!==256||
    !nav.collisionActive||!integer(nav.collisionRevision)||!C.resource(data)||p.map_sha256!==C.resource(data)||
    p.schema!==1||p.profile!==C.PROFILE||p.scope!==C.SCOPE||p.complete!==false||typeof p.initial_list_observed!=='boolean'||
    !(nav.flags instanceof Uint8Array)||nav.flags.length!==65536||!(collision.flags instanceof Uint8Array)||
    !(collision.metadata instanceof Uint8Array)||collision.metadata.length!==131072||!bytesEqual(nav.flags,collision.flags)||
    world.owner_motion_eligibility?.epoch!==live.epoch||world.owner_motion_eligibility.entry_generation!==p.entry_generation||
    world.entry_generation!==undefined&&world.entry_generation!==p.entry_generation||
    !integer(world.player?.hp,1,65535)||world.player.status===1||!integer(world.player.entity_id,0,8191)||
    typeof world.player.name!=='string'||!world.player.name||!integer(world.player.type,0,255)||
    live.pending?.size!==0||live.movingPost||world.combat?.target||Object.keys(world.pickup_pending||{}).length||
    !Array.isArray(sim.pets)||!Array.isArray(sim.updates)||sim.updates.length)return null;
 for(const key of ['inventory_operation','skill_operation','pet_operation','shop_operation']){
  const op=world[key];if(op&&op.prior_session!==true&&!['confirmed','rejected'].includes(op.status))return null;
 }
 const actors=[sim.player,...sim.pets];
 if(!Array.isArray(live.slots)||live.slots.length!==actors.length||new Set(live.slots).size!==actors.length||
    live.ownerRevision===null||!integer(live.ownerRevision))return null;
 const members=[];
 for(const a of actors){
  const m=live.motion?.get(a?.serverSlot),pet=a?.serverSlot?live.ownerPets?.['0:'+(a.serverSlot-1)]:null;
  const proof=world.owner_motion_eligibility;
  // Real 66 entry seed has no revision. Only this exact stationary owner
  // envelope shares the existing hydrate/track comparison baseline of zero.
  // Keep the raw record untouched: null, malformed and ordinary missing
  // revisions are not entry seeds, and later raw drift still invalidates.
  const entrySeed=a?.serverSlot===0&&a.generation===0&&a.motionRevision===0&&m?.slot===0&&m.generation===0&&
   m.motion_revision===undefined&&m.position_valid===true&&!m.position_requires_resync&&pair(m.cell)&&pair(m.target)&&
   equal(m.cell,m.target)&&point(a.cell)&&a.cell.x===m.cell[0]&&a.cell.y===m.cell[1]&&
   proof.kind==='entry'&&integer(proof.generation,1)&&proof.confirmed===false&&proof.target===null&&proof.motion_revision===null&&
   proof.epoch===live.epoch&&proof.entry_generation===p.entry_generation;
  const motionRevision=integer(m?.motion_revision)?m.motion_revision:entrySeed?0:null;
  if(!a||!integer(a.serverSlot,0,3)||!live.slots.includes(a.serverSlot)||actors.filter(v=>v.serverSlot===a.serverSlot).length!==1||
     !integer(a.generation)||!point(a.cell)||!point(a.target)||!Array.isArray(a.history)||!a.history.length||!a.history.every(point)||
     a.action||a.segment||!Array.isArray(a.route)||a.route.length||!m||m.generation!==a.generation||
     motionRevision===null||!pair(m.cell)||!pair(m.target)||
     pet&&(![0,1].includes(pet.variant)||pet.generation!==a.generation)||a.serverSlot&&!pet)return null;
  members.push({actor:a,motion:m,motionRevision,pet,variant:a.serverSlot?pet.variant:0});
 }
 if(sim.player.serverSlot!==0)return null;
 if(pointEdge(e)&&(members[0].motion.position_valid!==true||members[0].motion.position_requires_resync))return null;
 const metadata=new DataView(collision.metadata.buffer,collision.metadata.byteOffset,collision.metadata.byteLength);
 const allowed=p=>point(p)&&(metadata.getUint16(2*(p.x*256+p.y),true)<100||
    !pointEdge(e)&&metadata.getUint16(2*(p.x*256+p.y),true)===e.attr&&inBox(p,e.bounds));
 return {frame,members,allowed,metadata};
}
function supplyEnvelope(r,e){
 return withinNpcRange(r.members[0].motion,r.frame.sim.player.cell,r.frame.nav,[e.anchor.x,e.anchor.y]);
}
function withinNpcRange(m,a,nav,destination){
 if(!pair(m?.cell)||!pair(m.target)||!point(a)||!pair(destination)||!nav)return false;
 const near=p=>Math.max(Math.abs(p[0]-destination[0]),Math.abs(p[1]-destination[1]));
 const [c,t]=[m.cell,m.target];
 if(t[0]!==a.x||t[1]!==a.y||!nav.walkable({x:c[0],y:c[1]})||
    !nav.walkable({x:t[0],y:t[1]})||near(c)>16||near(t)>16)return false;
 // Existing reported_near radius16 bound. This proves only a planning
 // envelope around the landmark; fresh NPC identity/catalog remain required.
 const dx=Math.abs(c[0]-t[0]),dy=Math.abs(c[1]-t[1]);
 return Math.max(dx,dy)<=1||near(t)+Math.floor((Math.max(dx,dy)+dx+dy)/2)<=16;
}
function practiceEnvelope(r){
 const m=r.members[0].motion,a=r.frame.sim.player.cell,c={x:m.cell[0],y:m.cell[1]};
 if(m.target[0]!==a.x||m.target[1]!==a.y||!r.allowed(c)||!r.frame.nav.walkable(c))return false;
 // A practice landmark has no NPC service radius. Preserve the reported
 // segment and the same native/mask budget used before dispatch instead.
 const reported=r.frame.nav.findNative(c,a,0);
 return reported.status==='ok'&&reported.path.length<=49&&reported.path.every(r.allowed);
}
const pointEnvelope=(r,e)=>e.kind==='practice'?practiceEnvelope(r):supplyEnvelope(r,e);
function exitCell(r,e,p){
 return inBox(p,e.bounds)&&r.metadata.getUint16(2*(p.x*256+p.y),true)===e.attr;
}
// Being on a gate is evidence for waiting only. Local landmarks retain
// their own arrival contract and no gate observation can produce a command.
function atExit(frame,e){
 try{
  if(!e||pointEdge(e))return false;
  const r=read(frame,e);if(!r)return false;
  const p=frame.sim.player.cell,m=r.members[0].motion;
  return m.position_valid===true&&!m.position_requires_resync&&exitCell(r,e,p)&&
   frame.nav.walkable(p)&&m.target[0]===p.x&&m.target[1]===p.y;
 }catch(_){return false}
}
function arrived(frame,e){
 try{
  if(!e||!pointEdge(e))return false;
  const r=read(frame,e),p=frame?.sim?.player?.cell;
  return !!r&&inBox(p,e.bounds)&&r.allowed(p)&&frame.nav.walkable(p)&&pointEnvelope(r,e);
 }catch(_){return false}
}
const actorState=a=>({slot:a.serverSlot,generation:a.generation,cell:a.cell,target:a.target,pos:a.pos,history:a.history,
 action:a.action,route:a.route,segment:a.segment,motionRevision:a.motionRevision,budget:a.budget,deadline:a.deadline});
const petState=p=>p?{generation:p.generation,resource:p.resource,variant:p.variant,status:p.status,hp:p.hp}:null;
const CONTEXT=Symbol('daily-route-frame');
function bind(r,e){
 const f=r.frame,{live,world,data,nav,sim,collision}=f,p=collision.projection;
 const stamp={epoch:live.epoch,generation:live.generation,entry:p.entry_generation,revision:p.revision,
  navRevision:nav.collisionRevision,ownerRevision:live.ownerRevision,slots:JSON.stringify(live.slots),
  player:JSON.stringify([world.player.name,world.player.type,world.player.entity_id,world.player.hp,world.player.status]),
  projection:JSON.stringify(p),ownerMotion:JSON.stringify(world.owner_motion_eligibility)};
 const refs={live,world,data,nav,sim,collision,projection:p,flags:nav.flags,collisionFlags:collision.flags,metadata:collision.metadata,player:world.player};
 const flags=nav.flags.slice(),metadata=collision.metadata.slice();
 const actors=r.members.map(m=>({actor:m.actor,motion:m.motion,pet:m.pet,
  state:JSON.stringify(actorState(m.actor)),motionState:JSON.stringify(m.motion),petState:JSON.stringify(petState(m.pet))}));
 const current=next=>{
  const fresh=read(next,e);if(!fresh)return false;
  const l=next.live,w=next.world,c=next.collision;
  return Object.entries(refs).every(([k,v])=>(k==='projection'?c.projection:k==='flags'?next.nav.flags:
   k==='collisionFlags'?c.flags:k==='metadata'?c.metadata:k==='player'?w.player:next[k])===v)&&
   l.epoch===stamp.epoch&&l.generation===stamp.generation&&c.projection.entry_generation===stamp.entry&&
   c.projection.revision===stamp.revision&&next.nav.collisionRevision===stamp.navRevision&&l.ownerRevision===stamp.ownerRevision&&
   JSON.stringify(l.slots)===stamp.slots&&JSON.stringify([w.player.name,w.player.type,w.player.entity_id,w.player.hp,w.player.status])===stamp.player&&
   JSON.stringify(c.projection)===stamp.projection&&JSON.stringify(w.owner_motion_eligibility)===stamp.ownerMotion&&
   bytesEqual(next.nav.flags,flags)&&bytesEqual(c.flags,flags)&&bytesEqual(c.metadata,metadata)&&actors.length===fresh.members.length&&
   actors.every((old,i)=>{const m=fresh.members[i];return old.actor===m.actor&&old.motion===m.motion&&old.pet===m.pet&&
    old.state===JSON.stringify(actorState(m.actor))&&old.motionState===JSON.stringify(m.motion)&&old.petState===JSON.stringify(petState(m.pet))});
 };
 return Object.freeze({[CONTEXT]:true,...refs,epoch:stamp.epoch,generation:stamp.generation,entry_generation:stamp.entry,
  collisionRevision:stamp.revision,actors:Object.freeze(actors.map(m=>Object.freeze({actor:m.actor,motion:m.motion,pet:m.pet}))),current});
}
function nativePlan(r,goal){
 const {nav,sim}=r.frame;
 const pets=sim.pets.map(a=>({...a,variant:r.members.find(m=>m.actor===a).variant}));
 return N.planPartyMove(nav,sim.player,pets,goal,{route:'native',maxSteps:8,maxNativeSteps:9});
}
function pathsValid(r,p){
 if(!p||p.status!=='ok'||!point(p.target)||!Array.isArray(p.path)||p.path.length<2||p.path.length>10||
    !p.path.every(r.allowed)||!Array.isArray(p.actors)||!Array.isArray(p.targets))return false;
 const active=r.members.filter(m=>!m.actor.serverSlot||m.variant===0);
 if(p.actors.length!==active.length||new Set(p.actors.map(a=>a.slot)).size!==active.length)return false;
 for(const expected of active){
  const a=p.actors.find(a=>a.slot===expected.actor.serverSlot);
  if(!a||a.generation!==expected.actor.generation||!pair(a.target))return false;
  const to={x:a.target[0],y:a.target[1]},channel=a.slot?1:0;
  const local=r.frame.nav.findNative(expected.actor.cell,to,channel);
  const reported=r.frame.nav.findNative({x:expected.motion.cell[0],y:expected.motion.cell[1]},to,channel);
  if(local.status!=='ok'||reported.status!=='ok'||local.path.length>17||reported.path.length>49||
     !local.path.every(r.allowed)||!reported.path.every(r.allowed))return false;
 }
 const owner=p.actors.find(a=>a.slot===0);
 return owner&&owner.target[0]===p.target.x&&owner.target[1]===p.target.y;
}
function checked(r,e,goal,remaining){
 let p=nativePlan(r,goal);
 if(!pathsValid(r,p))return null;
 // Root dispatches the returned next target with these same native limits.
 goal={...p.target};p=nativePlan(r,goal);
 if(!pathsValid(r,p)||!same(p.target,goal))return null;
 return Object.freeze({status:'ok',goal:Object.freeze(goal),edge:e,context:bind(r,e),
  actors:Object.freeze(p.actors.map(a=>Object.freeze({...a,target:Object.freeze([...a.target])}))),
  targets:Object.freeze(p.targets.map(a=>Object.freeze([...a]))),remaining});
}
function plan(frame,e){
 try{
  const r=read(frame,e);if(!r)return {status:'unavailable',reason:'current-frame'};
  const {nav,sim}=frame,from=sim.player.cell;
  const destination=p=>pointEdge(e)?inBox(p,e.bounds)&&r.allowed(p)&&nav.walkable(p):exitCell(r,e,p);
  if(destination(from))return pointEdge(e)?(pointEnvelope(r,e)?
   (e.kind==='practice'?{status:'at-practice',edge:e}:{status:'at-service',edge:e,requiresFreshService:true}):
   {status:'unavailable',reason:e.kind==='practice'?'practice-motion-unconfirmed':'service-motion-unconfirmed',edge:e}):{status:'at-exit',edge:e};
  const safe=new N.Navigation(256,256,nav.flags);
  for(let x=0;x<256;x++)for(let y=0;y<256;y++)if(!r.allowed({x,y}))safe.flags[x*256+y]|=7;
  const routes=[];
  for(let x=e.bounds[0];x<=e.bounds[1];x++)for(let y=e.bounds[2];y<=e.bounds[3];y++){
   const g={x,y};if(!destination(g)||!safe.walkable(g))continue;
   const path=safe.find(from,g);if(path.status==='ok'&&path.path.length>1)routes.push(path);
  }
  const cost=path=>path.slice(1).reduce((n,b,i)=>n+Math.hypot(b.x-path[i].x,b.y-path[i].y),0);
  routes.forEach(route=>{route.cost=cost(route.path)});
  routes.sort((a,b)=>a.cost-b.cost);
  if(!routes.length)return {status:'no-route',reason:'no-current-gate-path',edge:e};
  const before=routes[0].cost,remainingCache=new Map();
  const progress=p=>{
   if(!p)return null;
   const key=p.goal.x+','+p.goal.y;
   if(!remainingCache.has(key)){
    let remaining=Infinity;
    for(const route of routes){
     const next=safe.find(p.goal,route.path.at(-1));
     if(next.status==='ok')remaining=Math.min(remaining,cost(next.path));
     // A path to ANY legal gate cheaper than the current minimum proves that
     // the actual native target strictly decreases the minimum gate distance.
     if(remaining<before-1e-6)break;
    }
    remainingCache.set(key,remaining);
   }
   const remaining=remainingCache.get(key);
   return remaining<before-1e-6?Object.freeze({...p,remaining,previousRemaining:before}):null;
  };
  // Many gate paths share their first eight cells. This frame is immutable
  // throughout this synchronous call, so repeated candidates need one proof.
  const candidateCache=new Map(),candidate=goal=>{
   const key=goal.x+','+goal.y;
   if(!candidateCache.has(key))candidateCache.set(key,progress(checked(r,e,goal,null)));
   return candidateCache.get(key);
  };
  for(const {path} of routes)for(let i=Math.min(8,path.length-1);i>0;i--){
   const p=candidate(path[i]);if(!p)continue;
   // At a tight bend, the next report can still name this segment's start
   // as C. If native steering from here stalls just beyond the proposed
   // endpoint, leave one A* cell in reserve for the turn. This only ranks
   // fully checked current moves; the next frame must supply its own C/T.
   if(i>1&&path[i+1]&&same(p.goal,path[i])&&nav.findNative(from,path[i+1]).status==='stalled'){
    const shorter=candidate(path[i-1]);
    if(shorter&&same(shorter.goal,path[i-1]))return shorter;
   }
   return p;
  }
  // Existing T944 eight-neighbour progress fallback; no hypothetical position bridge.
  const alternatives=[];
  for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){
   if(!dx&&!dy)continue;
   const goal={x:from.x+dx,y:from.y+dy};if(!r.allowed(goal)||!safe.walkable(goal))continue;
   const p=candidate(goal);if(!p||!same(p.goal,goal))continue;
   alternatives.push({p,remaining:p.remaining});
  }
  alternatives.sort((a,b)=>a.remaining-b.remaining||a.p.goal.x-b.p.goal.x||a.p.goal.y-b.p.goal.y);
  return alternatives.length?alternatives[0].p:{status:'no-route',reason:'native-segment-unavailable',edge:e};
 }catch(_){return {status:'unavailable',reason:'invalid-frame'}}
}
function valid(frame,p,actualPlan){
 try{
  if(p?.status!=='ok'||p.context?.[CONTEXT]!==true||!canonical(p.edge)||!p.context.current(frame))return false;
  const r=read(frame,p.edge);
  if(!r||!pathsValid(r,actualPlan)||!same(actualPlan.target,p.goal))return false;
  const sorted=a=>[...a].sort((a,b)=>a.slot-b.slot);
  // planMove may order targets by live.slots; actor mapping owns the comparison.
  if(!equal(sorted(actualPlan.actors),sorted(p.actors)))return false;
  if(actualPlan.targets.length!==frame.live.slots.length)return false;
  return frame.live.slots.every((slot,i)=>{
   const a=actualPlan.actors.find(a=>a.slot===slot),m=r.members.find(m=>m.actor.serverSlot===slot);
   return pair(actualPlan.targets[i])&&equal(actualPlan.targets[i],a?a.target:[m.actor.cell.x,m.actor.cell.y]);
  });
 }catch(_){return false}
}
const api=Object.freeze({edge,plan,valid,arrived,atExit,itinerary,landmarkLabel,markers,withinNpcRange});
if(typeof module==='object'&&module.exports)module.exports=api;else root.DailyRoute=api;
})(typeof window==='object'?window:globalThis);
