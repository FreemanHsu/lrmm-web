/* Six evidenced exits, two town approaches and two practice landmarks. Pure planning. */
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
const chain=Object.freeze(['023','006','003','057']);
// T924 original/configuration four gates; T560 original and actual057/003 pair.
const rows={
 '023:006':[104,[19,26,170,177],101,[224,229,181,193]],
 '006:003':[103,[48,63,220,226],102,[70,77,33,36]],
 '003:057':[103,[19,21,179,187],101,[173,177,81,89]],
 '057:003':[101,[179,181,83,86],103,[22,26,178,186]],
 '003:006':[102,[69,78,27,30],103,[50,62,215,219]],
 '006:023':[101,[230,234,182,193],104,[28,35,168,177]]
};
function edge(map,destination){
 // T691 actual03 observed NPC90 here. This is a planning landmark only:
 // no historical entity key or permission to open its service is retained.
 if(map==='057'&&destination==='supply')return Object.freeze({from:'057',to:'057',destination,kind:'supply',
  anchor:Object.freeze({x:100,y:104}),radius:4,bounds:Object.freeze([96,104,100,108])});
 // NPC 28 was visible here on 057. Reuse the reported service envelope,
 // leaving current NPC selection and all synthesis actions to the player.
 if(map==='057'&&destination==='synthesis')return Object.freeze({from:'057',to:'057',destination,kind:'supply',
  anchor:Object.freeze({x:119,y:108}),radius:4,bounds:Object.freeze([115,123,104,112])});
 // Original 023 XMP layer4 south region x194..213/y137..162 and mob197
 // birth-layer provenance. This point neither identifies nor selects a monster.
 if(map==='023'&&destination==='practice')return Object.freeze({from:'023',to:'023',destination,kind:'practice',
  anchor:Object.freeze({x:203,y:149}),radius:2,bounds:Object.freeze([201,205,147,151])});
 // Original 023 layer 1 (T660). The landmark is not an entity or a spawn guarantee.
 if(map==='023'&&destination==='chinchilla')return Object.freeze({from:'023',to:'023',destination,kind:'practice',
  anchor:Object.freeze({x:98,y:196}),radius:2,bounds:Object.freeze([96,100,194,198])});
 const from=chain.indexOf(map),end=chain.indexOf(['practice','chinchilla'].includes(destination)?'023':destination);
 if(from<0||!['023','057','practice','chinchilla'].includes(destination)||from===end)return null;
 const to=chain[from+Math.sign(end-from)],[attr,bounds,arrivalLayer,arrival]=rows[map+':'+to];
 return Object.freeze({from:map,to,destination,attr,bounds:Object.freeze([...bounds]),arrivalLayer,arrival:Object.freeze([...arrival])});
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
 const m=r.members[0].motion,near=p=>Math.max(Math.abs(p[0]-e.anchor.x),Math.abs(p[1]-e.anchor.y));
 const [c,t]=[m.cell,m.target],a=r.frame.sim.player.cell;
 if(t[0]!==a.x||t[1]!==a.y||!r.frame.nav.walkable({x:c[0],y:c[1]})||
    !r.frame.nav.walkable({x:t[0],y:t[1]})||near(c)>16||near(t)>16)return false;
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
  const destination=p=>inBox(p,e.bounds)&&(pointEdge(e)?r.allowed(p)&&nav.walkable(p):r.metadata.getUint16(2*(p.x*256+p.y),true)===e.attr);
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
const api=Object.freeze({edge,plan,valid,arrived});
if(typeof module==='object'&&module.exports)module.exports=api;else root.DailyRoute=api;
})(typeof window==='object'?window:globalThis);
