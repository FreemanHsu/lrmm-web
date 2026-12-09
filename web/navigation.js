/* Pure simulation, shared by the browser and deterministic Node checks. */
(function(root) {
'use strict';
const point=(x,y)=>({x,y});
const same=(a,b)=>a.x===b.x&&a.y===b.y;
const gridToWorld=(x,y)=>point((x+y+1)*32,(y-x+1)*16);
const worldToGrid=(x,y)=>point(Math.floor(x/64-y/32+0.5),Math.floor(x/64+y/32-0.5));
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
// 0x4262c0: integer divisions precede the x87 ratio; cap catch-up at 32.
function catchupBudget(base,pixels,lateMs){
 if(lateMs<=0)return base;
 const remaining=Math.floor(pixels/base)-Math.floor(lateMs/25);
 return remaining<=0?32:Math.min(32,Math.trunc(pixels/remaining));
}
class Heap {
 constructor(){this.a=[]}
 push(v){let i=this.a.length;this.a.push(v);while(i){const p=(i-1)>>1;if(this.a[p].f<=v.f)break;this.a[i]=this.a[p];i=p}this.a[i]=v}
 pop(){const first=this.a[0],v=this.a.pop();if(this.a.length){let i=0;while(2*i+1<this.a.length){let c=2*i+1;if(c+1<this.a.length&&this.a[c+1].f<this.a[c].f)c++;if(this.a[c].f>=v.f)break;this.a[i]=this.a[c];i=c}this.a[i]=v}return first}
}
const nativeDirections=[[-1,1],[0,1],[1,1],[1,0],[1,-1],[0,-1],[-1,-1],[-1,0]];
const nativeScore=(a,b)=>{const x=Math.abs(a.x-b.x),y=Math.abs(a.y-b.y),d=Math.min(a.x,a.y,b.x,b.y)<0?9999:Math.max(x,y);return d>1?d+x+y:d};
// 0x448140 swaps equal-score pairs too; stable Array.sort changes native routes.
function nativeSort(a,lo=0,hi=a.length-1){
 let i=lo,j=hi,pivot=a[(lo+hi)>>1].score;
 while(i<=j){while(a[i].score<pivot)i++;while(a[j].score>pivot)j--;if(i<=j){[a[i],a[j]]=[a[j],a[i]];i++;j--}}
 if(lo<j)nativeSort(a,lo,j);if(i<hi)nativeSort(a,i,hi);return a;
}
class Navigation {
 constructor(width,height,flags){this.width=width;this.height=height;this.baseFlags=Uint8Array.from(flags);this.flags=Uint8Array.from(flags);this.collisionRevision=0}
 replaceCollision(flags){
  if(!(flags instanceof Uint8Array)||flags.length!==this.width*this.height)throw Error('Invalid collision grid');
  this.flags=Uint8Array.from(flags);this.collisionActive=true;this.collisionRevision++;
 }
 clearCollision(){this.collisionActive=false;this.flags=Uint8Array.from(this.baseFlags);this.collisionRevision++}
 setNpcBlocks(centers){
  if(this.collisionActive)return;
  this.collisionRevision++;
  this.flags.set(this.baseFlags);
  for(const [cx,cy] of centers){
   if(!Number.isInteger(cx)||!Number.isInteger(cy)||cx<0||cy<0||cx>=this.width||cy>=this.height)throw Error('Invalid NPC placement');
   for(let x=Math.max(0,cx-1);x<Math.min(this.width,cx+2);x++)for(let y=Math.max(0,cy-1);y<Math.min(this.height,cy+2);y++)this.flags[x*this.height+y]|=7;
  }
 }
 id(p){return p.x*this.height+p.y}
 cell(i){return point(Math.floor(i/this.height),i%this.height)}
 walkable(p,channel=0){return Number.isInteger(p.x)&&Number.isInteger(p.y)&&p.x>=0&&p.y>=0&&p.x<this.width&&p.y<this.height&&!(this.flags[this.id(p)]&(1<<channel))}
 edge(a,b,channel=0){const dx=b.x-a.x,dy=b.y-a.y;return Math.abs(dx)<=1&&Math.abs(dy)<=1&&(dx!==0||dy!==0)&&this.walkable(a,channel)&&this.walkable(b,channel)&&(!dx||!dy||(this.walkable(point(a.x+dx,a.y),channel)&&this.walkable(point(a.x,a.y+dy),channel)))}
 nativeStep(start,goal,channel=0){
  const free=p=>Number.isInteger(p.x)&&Number.isInteger(p.y)&&p.x>=0&&p.y>=0&&p.x<this.width&&p.y<this.height&&!(this.flags[this.id(p)]&(1<<channel));
  const candidates=nativeSort(nativeDirections.map(([x,y],dir)=>{const cell=point(start.x+x,start.y+y);return {dir,cell,score:nativeScore(cell,goal)}}));
  for(let i=0;i<8;i++){
   const c=candidates[i],next=candidates[i+1];
   if(next&&c.score===next.score&&c.dir%2===0&&free(next.cell))continue;
   if(free(c.cell)&&nativeScore(start,goal)>c.score)return c.cell;
  }
  return null;
 }
 nativeDistance(start,goal,channel=0){let cell=start,total=0;while(!same(cell,goal)){const next=this.nativeStep(cell,goal,channel);if(!next)break;const a=gridToWorld(cell.x,cell.y),b=gridToWorld(next.x,next.y);total+=Math.max(Math.abs(a.x-b.x),Math.abs(a.y-b.y));cell=next}return total}
 findNative(start,goal,channel=0){
  if(!this.walkable(start,channel)||!this.walkable(goal,channel))return {status:'blocked',path:[],visited:0};
  const path=[{...start}];let current=start;
  while(!same(current,goal)){const next=this.nativeStep(current,goal,channel);if(!next)return {status:'stalled',path,visited:path.length*8};path.push(next);current=next}
  return {status:'ok',path,visited:(path.length-1)*8};
 }
 find(start,goal,channel=0){
  if(!this.walkable(start,channel)||!this.walkable(goal,channel))return {status:'blocked',path:[],visited:0};
  const size=this.width*this.height,g=new Float64Array(size);g.fill(Infinity);
  const parents=new Int32Array(size);parents.fill(-1);const done=new Uint8Array(size),heap=new Heap();
  const sid=this.id(start),gid=this.id(goal),heuristic=p=>{const x=Math.abs(p.x-goal.x),y=Math.abs(p.y-goal.y);return Math.max(x,y)+(Math.SQRT2-1)*Math.min(x,y)};
  g[sid]=0;heap.push({id:sid,f:heuristic(start)});let visited=0;
  while(heap.a.length){
   const {id}=heap.pop();if(done[id])continue;done[id]=1;visited++;
   if(id===gid){const path=[];for(let n=id;n!==-1;n=parents[n])path.push(this.cell(n));return {status:'ok',path:path.reverse(),visited}}
   const a=this.cell(id);
   for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){
    const b=point(a.x+dx,a.y+dy);if(!this.edge(a,b,channel))continue;
    const bid=this.id(b),cost=g[id]+(dx&&dy?Math.SQRT2:1);
    if(cost>=g[bid])continue;g[bid]=cost;parents[bid]=id;heap.push({id:bid,f:cost+heuristic(b)});
   }
  }
  return {status:'unreachable',path:[],visited};
 }
}
// A plan is only an intent. It never advances actors or promises server arrival.
const motionReference=a=>({...((a.segment&&a.route[0])||a.cell)});
function planPartyMove(nav,player,pets,goal,{route='native',maxSteps=Infinity,maxNativeSteps=Infinity}={}){
 const fail=status=>({status,path:[],actors:[],targets:[],requested:{...goal}});
 const members=[player,...pets].slice().sort((a,b)=>a.serverSlot-b.serverSlot);
 if(player.serverSlot!==0||members.some((a,i)=>!Number.isInteger(a.serverSlot)||a.serverSlot<0||a.serverSlot>3||i&&a.serverSlot===members[i-1].serverSlot||!Number.isSafeInteger(a.generation)||a.generation<0||a.serverSlot&&(![0,1].includes(a.variant)||a.generation===0)))return fail('invalid-party');
 const start=motionReference(player),full=route==='astar'?nav.find(start,goal):nav.findNative(start,goal);
 if(!['ok','stalled'].includes(full.status))return fail(full.status);
 for(let i=Math.min(full.path.length-1,maxSteps);i>0||i===0&&same(start,goal);i--){
  const target=full.path[i],owner=nav.findNative(start,target);
  if(owner.status!=='ok'||owner.path.length-1>maxNativeSteps)continue;
  const prior=[...player.history].reverse().concat(owner.path.slice(0,-1)).reverse();
  const actors=[],targets=[];let reachable=true;
  for(const a of members){
   const from=motionReference(a),to=a.serverSlot?(a.variant===1?from:prior[Math.min(a.serverSlot-1,prior.length-1)]):target;
   targets.push([to.x,to.y]);
   if(a.serverSlot&&a.variant===1)continue;
   if(nav.findNative(from,to,a.serverSlot?1:0).status!=='ok'){reachable=false;break}
   actors.push({slot:a.serverSlot,generation:a.generation,target:[to.x,to.y]});
  }
  if(reachable)return {status:'ok',path:owner.path,actors,targets,requested:{...goal},target:{...target},shortened:!same(target,goal),remaining:full.path.length-1-i,routeStatus:full.status};
 }
 return fail('party-blocked');
}
// Single selected member: no formation targets and no local arrival claim.
function planActorMove(nav,actor,goal,{route='native',maxSteps=Infinity,maxNativeSteps=Infinity}={}){
 const fail=status=>({status,path:[],actors:[],targets:[],requested:{...goal}});
 if(!actor||!Number.isInteger(actor.serverSlot)||actor.serverSlot<0||actor.serverSlot>3||!Number.isSafeInteger(actor.generation)||actor.generation<0||actor.serverSlot&&(actor.generation===0||actor.variant!==0))return fail('invalid-party');
 const channel=actor.serverSlot?1:0,start=motionReference(actor),full=route==='astar'?nav.find(start,goal,channel):nav.findNative(start,goal,channel);
 if(!['ok','stalled'].includes(full.status))return fail(full.status);
 for(let i=Math.min(full.path.length-1,maxSteps);i>0||i===0&&same(start,goal);i--){
  const target=full.path[i],native=nav.findNative(start,target,channel);
  if(native.status!=='ok'||native.path.length-1>maxNativeSteps)continue;
  return {status:'ok',single:true,path:native.path,actors:[{slot:actor.serverSlot,generation:actor.generation,target:[target.x,target.y]}],targets:[[target.x,target.y]],requested:{...goal},target:{...target},shortened:!same(target,goal),remaining:full.path.length-1-i,routeStatus:full.status};
 }
 return fail('blocked');
}
// T1027 partial-group formation is anchored to the click, not an owner trail.
// Every member must retain its exact formation target within its own limits.
function planSubsetMove(nav,actors,goal,options={}){
 const fail=status=>({status,path:[],paths:[],actors:[],targets:[],requested:{...goal}});
 const cell=p=>p&&Number.isInteger(p.x)&&Number.isInteger(p.y)&&p.x>=0&&p.y>=0&&p.x<=255&&p.y<=255;
 if(!Array.isArray(actors)||actors.length<2||actors.length>4)return fail('invalid-party');
 for(let i=0;i<actors.length;i++){
  const a=actors[i];
  if(!a||!Number.isInteger(a.serverSlot)||a.serverSlot<0||a.serverSlot>3||i&&a.serverSlot<=actors[i-1].serverSlot||!Number.isSafeInteger(a.generation)||a.generation<0||a.serverSlot&&(a.generation===0||a.variant!==0))return fail('invalid-party');
  if(!cell(a.cell)||a.segment&&(!Array.isArray(a.route)||!cell(a.route[0])))return fail('invalid-party');
 }
 if(!cell(goal))return fail('blocked');
 if(!options||typeof options!=='object'||Array.isArray(options))return fail('invalid-options');
 const {route='native',maxSteps=Infinity,maxNativeSteps=Infinity}=options;
 const limit=n=>n===Infinity||Number.isSafeInteger(n)&&n>=0;
 if(!['native','astar'].includes(route)||!limit(maxSteps)||!limit(maxNativeSteps))return fail('invalid-options');
 const plans=[];
 for(let i=0;i<actors.length;i++){
  const a=actors[i],activeSlot=a.serverSlot-1;
  const target=i?point(goal.x+activeSlot-1,goal.y+(activeSlot&1)):{...goal};
  if(!cell(target))return fail('blocked');
  const plan=planActorMove(nav,a,target,{route,maxSteps,maxNativeSteps});
  if(plan.status!=='ok')return fail(plan.status);
  // Shortening even one route would break the requested formation. Do not
  // clamp, omit a participant or enlarge its budget to make the group fit.
  if(plan.shortened||!same(plan.target,target))return fail('formation-blocked');
  plans.push(plan);
 }
 const first=plans[0];
 return {status:'ok',subset:true,path:first.path,paths:plans.map(p=>p.path),
  actors:plans.map(p=>p.actors[0]),targets:plans.map(p=>p.targets[0]),
  requested:{...goal},target:{...first.target},shortened:false,
  remaining:first.remaining,routeStatus:first.routeStatus};
}
// Compare with the ORIGINAL intent, never the target overwritten by a stop packet.
function partyMoveProgress(plan,actors){
 if(plan.status!=='ok'||!plan.actors.length)return 'invalidated';
 for(const expected of plan.actors){
  const matching=actors.filter(a=>a.serverSlot===expected.slot);
  if(matching.length!==1||matching[0].generation!==expected.generation)return 'invalidated';
 }
 const members=plan.actors.map(p=>actors.find(a=>a.serverSlot===p.slot));
 if(members.some(a=>a.action||a.route.length||a.segment))return 'moving';
 return members.every((a,i)=>a.cell.x===plan.actors[i].target[0]&&a.cell.y===plan.actors[i].target[1])?'reached':'stalled';
}
// 0x4507a0: integer major-axis steps, one segment per 25 ms logic tick.
// Current online capture: +AC=5, +E1=5; pets adopt 5 on follow update.
function actor(cell,budget){return {cell:{...cell},pos:gridToWorld(cell.x,cell.y),route:[],budget,storedBudget:budget,target:{...cell},deadline:0,direction:0,elapsed:0,action:0,walked:0,error:0,carry:0,segment:null,history:[{...cell},{...cell},{...cell}]}}
function objectOpacity(o,t,player){
 // 0x41b370: strict bounds, local player's feet only; XMP byte 33 -> +3C.
 return o.fade_enabled&&player.x>o.x+t.dx&&player.x<o.x+t.dx+t.w&&player.y>o.y+t.dy&&player.y<o.y?128/255:1;
}
class Simulation {
 constructor(nav,spawn,petSpawn,{budget=5,petBudget=budget,petCount=3,planner='native',responseDelay=0,petDelay=0}={}){
  this.nav=nav;this.player=actor(spawn,budget);this.pets=[];
  let cell={...petSpawn};const dx=Math.sign(cell.x-spawn.x),dy=Math.sign(cell.y-spawn.y);
  for(let i=0;i<petCount;i++){this.pets.push(actor(cell,petBudget));const next=point(cell.x+dx,cell.y+dy);if(nav.edge(cell,next))cell=next}
  this.pet=this.pets[0];this.time=0;this.accumulator=0;this.lastRoute=null;this.replans=0;this.petTargets=[];
  this.planner=planner;this.responseDelay=responseDelay;this.petDelay=petDelay;this.updates=[];this.events=[];
  this.serverClock=null;this.clockShift=0;this.catchupEnabled=true;this.catchupEvents=[];
 }
 setBudget(budget){if(!Number.isInteger(budget)||budget<1||budget>32)throw Error('Budget must be an integer from 1 to 32');for(const a of [this.player,...this.pets]){a.budget=a.storedBudget=budget;a.carry=0}for(const u of this.updates)u.budget=budget}
 find(start,target,channel=0){return this.planner==='native'?this.nav.findNative(start,target,channel):this.nav.find(start,target)}
 plan(a,target){
  // Finish the current edge before changing route: no snapping or obstacle-crossing shortcuts.
  const start=a.segment?a.route[0]:a.cell;
  const result=this.find(start,target,a===this.player?0:1);
  if(result.status==='ok'||result.status==='stalled'){a.route=(a.segment?[start]:[]).concat(result.path.slice(1));a.target={...target}}
  return result;
 }
 collisionChanged(){
  // Replan only already-authoritative targets; never create another request.
  for(const a of [this.player,...this.pets]){
   const edge=a.segment,start=edge||a.cell,result=this.find(start,a.target,a===this.player?0:1);
   a.route=(edge?[edge]:[]).concat(['ok','stalled'].includes(result.status)?result.path.slice(1):[]);
   if(!a.route.length){a.action=0;a.carry=0}
  }
 }
 queueUpdate(slot,target,{delay=0,budget=this.player.budget,cell=null,deadline=null}={}){
  this.updates.push({slot,target:{...target},at:this.time+delay,budget,cell,deadline});this.updates.sort((a,b)=>a.at-b.at);
 }
 applyUpdate(u){
  const a=[this.player,...this.pets][u.slot];if(!a)return;
  // 0x418690 / 0x416c90: only large (>8 cells) divergence snaps to the server cell.
  const channel=a===this.player?1:2;
  const blocked=p=>!!(p&&(this.nav.flags[this.nav.id(p)]&channel));
  // Newly learned NPC placement may invalidate an edge already predicted.
  // A correction to a free authoritative cell must discard that edge even
  // within eight cells, or planning from its blocked endpoint can never recover.
  const placementCorrection=u.cell&&!blocked(u.cell)&&(blocked(a.cell)||blocked(a.segment));
  const snap=u.cell&&(placementCorrection||Math.max(Math.abs(a.cell.x-u.cell.x),Math.abs(a.cell.y-u.cell.y))>8);
  if(snap){a.cell={...u.cell};a.pos=gridToWorld(u.cell.x,u.cell.y);a.route=[];a.segment=null;a.carry=0;a.error=0}
  a.budget=a.storedBudget=u.budget;if(u.deadline!==null)a.deadline=u.deadline;
  if(snap||!same(a.target,u.target)){a.carry=0;this.plan(a,u.target)}
  this.events.push({at:this.time,scheduledAt:u.at,slot:u.slot,target:{...u.target},budget:u.budget,snap:!!snap});
  if(this.events.length>200)this.events.shift();
 }
 flushUpdates(){while(this.updates.length&&this.updates[0].at<=this.time)this.applyUpdate(this.updates.shift())}
 command(target){
  const p=this.player,start=p.segment?p.route[0]:p.cell;
  this.lastRoute=this.find(start,target);
  if(this.lastRoute.status==='ok'||this.lastRoute.status==='stalled'){
   // 0x41c0f0 / 0x41c4b0: three predecessors of the destination, padding a
   // short route with +C0/+C8/+D0 history. Packet 0x72 requests these targets;
   // entity motion is changed by authoritative updates, not by sending the request.
   const route=this.lastRoute.path;
   const prior=[...p.history].reverse().concat(route.slice(0,-1)).reverse();
   this.petTargets=this.pets.map((pet,i)=>({...prior[Math.min(i,prior.length-1)]}));
   this.queueUpdate(0,target,{delay:this.responseDelay});
   this.pets.forEach((pet,i)=>{this.queueUpdate(i+1,this.petTargets[i],{delay:this.responseDelay+this.petDelay});this.replans++});
   this.flushUpdates();
  }
  return this.lastRoute;
 }
 move(a){
  const was=a.action;a.action=a.route.length?1:0;if(a.action!==was)a.elapsed=0;a.elapsed+=25;
  if(!a.route.length){a.carry=0;return}
  const dest=a.route[0],world=gridToWorld(dest.x,dest.y);
  // A newly observed placement can invalidate an unstarted predicted edge.
  // Finish an edge already in flight; later authoritative motion reconciles it.
  if(a.segment!==dest&&(this.nav.flags[this.nav.id(dest)]&(a===this.player?1:2))){a.route=[];a.action=0;a.carry=0;return}
  if(a.segment!==dest){
   a.segment=dest;a.error=0;a.history.unshift({...a.cell});a.history.length=3;
   a.direction=(Math.round(Math.atan2(world.x-a.pos.x,world.y-a.pos.y)/(Math.PI/4))+8)%8;
   // Locally predicted segment deadline, NOT a periodic server update interval.
   a.deadline=(a.deadline+Math.trunc((a.direction===2||a.direction===6?64:32)*25/a.storedBudget))>>>0;
   if(this.serverClock){
    const late=((this.serverClock()-this.clockShift-a.deadline)|0);
    a.budget=a.storedBudget;
    if(this.catchupEnabled&&late>0){
     const pixels=this.nav.nativeDistance(a.cell,a.target,a===this.player?0:1);
     a.budget=catchupBudget(a.storedBudget,pixels,late);
     // The original adjusts ONE shared clock baseline, not four independent clocks.
     this.clockShift+=late;
     this.catchupEvents.push({at:this.time,slot:a===this.player?0:this.pets.indexOf(a)+1,lateMs:late,pixels,budget:a.budget,base:a.storedBudget,clockShift:this.clockShift});
     if(this.catchupEvents.length>200)this.catchupEvents.shift();
    }
   }
  }
  const dx=Math.abs(world.x-a.pos.x),dy=Math.abs(world.y-a.pos.y),sx=Math.sign(world.x-a.pos.x),sy=Math.sign(world.y-a.pos.y);
  const limit=a.budget+a.carry;a.carry=0;
  for(let i=1;i<=limit;i++){
   const before={...a.pos};
   if(dx>dy){
    if(a.pos.x!==world.x)a.pos.x+=sx;
    a.error+=dy;
    if(a.error>dx){if(a.pos.y!==world.y)a.pos.y+=sy;a.error-=dx}
   }else{
    if(a.pos.y!==world.y)a.pos.y+=sy;
    a.error+=dx;
    if(a.error>0){if(a.pos.x!==world.x)a.pos.x+=sx;a.error-=dy}
   }
   a.walked+=distance(before,a.pos);
   if(same(a.pos,world)){
    a.cell={...dest};a.route.shift();a.segment=null;a.error=0;a.carry=(a.budget-i)&255;
    if(!a.route.length&&this.planner!=='native'){a.action=0;a.elapsed=0;a.carry=0}
    break;
   }
  }
 }
 tick(dt=25){
  if(!Number.isFinite(dt)||dt<0)throw Error('Invalid time delta');
  this.accumulator+=dt;
  while(this.accumulator>=25){this.accumulator-=25;this.time+=25;this.flushUpdates();this.move(this.player);for(const pet of this.pets)this.move(pet)}
 }
}
const api={gridToWorld,worldToGrid,Navigation,Simulation,distance,same,objectOpacity,catchupBudget,planPartyMove,planActorMove,planSubsetMove,partyMoveProgress};
if(typeof module!=='undefined')module.exports=api;else root.WorldNavigation=api;
})(typeof window!=='undefined'?window:globalThis);
