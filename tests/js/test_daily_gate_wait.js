'use strict';
// Exercise the actual walker, exit planner and HUD against local maps and a manual clock.
// No browser, fetch, real transport, or server session.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const D=require('../../web/daily-route.js'),C=require('../../web/map-collision.js'),N=require('../../web/navigation.js');
const read=file=>fs.readFileSync(__dirname+'/../../web/'+file,'utf8');
const source=read('world-player.js'),shell=read('play-shell.js');
const slice=(s,a,b)=>{assert(s.indexOf(b)>s.indexOf(a)&&s.indexOf(a)>=0);return s.slice(s.indexOf(a),s.indexOf(b))};
const ui=slice(source,'const regionName=','const worlds=')+
 slice(source,'const WALK_FRAME_LIMIT_MS=',"el('live-delay').onchange=");
const phase=slice(source,'  characterSelectionPhase=e.phase;','  const state=e.state||');
const ready=slice(source,"if(e.type==='ready'){effects.active(true);"," else if((e.type==='character_color'");
const hud=slice(shell," const walk=$('walk-hud');"," const tracker=$('tracked-quest')");
const cases=[['023','014',164,35,164,36],['063','002',40,193,41,193],['002','063',233,94,232,94],
 ['060','081',213,136,212,136],['083','084',144,126,143,126],
 ['033','031',235,134,234,134],['066','050',41,215,41,214]];
const tick=async()=>{for(let i=0;i<10;i++)await Promise.resolve()};
function fixture([from,to,x,y,u,v]=cases[0],before=false){
 const data=JSON.parse(read('maps/'+from+'/world.json')),next=JSON.parse(read('maps/'+to+'/world.json'));
 const flags=Uint8Array.from(Buffer.from(data.flags_b64,'base64')),metadata=Uint8Array.from(Buffer.from(data.metadata_b64,'base64'));
 const nav=new N.Navigation(256,256,flags);nav.replaceCollision(flags);
 const start=before?{x:u,y:v}:{x,y},sim=new N.Simulation(nav,start,start,{petCount:0});
 Object.assign(sim.player,{serverSlot:0,generation:0,motionRevision:1});
 const motion={slot:0,generation:0,motion_revision:1,cell:[start.x,start.y],target:[start.x,start.y],position_valid:true};
 const projection={schema:1,status:'active',map:from,epoch:5,entry_generation:3,revision:0,profile:C.PROFILE,map_sha256:C.resource(data),width:256,height:256,initial_list_observed:false,complete:false,scope:C.SCOPE};
 const live={ready:true,epoch:5,entryGeneration:3,generation:1,slots:[0],motion:new Map([[0,motion]]),ownerRevision:1,
  pending:new Set(),collision:{status:'active',current:{projection,flags,metadata}}};
 const player={name:'test',type:0,hp:100,entity_id:2,status:0};
 const world={map:from,player,owner_motion_eligibility:{epoch:5,entry_generation:3}};
 const nodes=new Map(),timers=[];
 const el=id=>{if(!nodes.has(id))nodes.set(id,{hidden:true,value:to,textContent:'',click(){this.onclick()}});return nodes.get(id)};
 let now=0,sends=0,plans=0,done=false;
 const ctx={live,liveWorld:world,sim,nav,data,N,Uint8Array,el,$:el,worlds:{[from]:data,[to]:next},stack:[],
  canvas:{width:1280,height:720},camera:null,marker:null,
  window:{DailyRoute:{...D,plan(...args){plans++;return D.plan(...args)}}},document:{hidden:false},travelGeneration:0,followCamera:false,
  characterSelectionPhase:'online',activePartyMove:null,requireRewardIdle(){},performance:{now:()=>now},
  setTimeout(fn,ms){if(ms===100)timers.push(fn);else assert.equal(ms,8000);return fn},
  clearTimeout(fn){const i=timers.indexOf(fn);if(i>=0)timers.splice(i,1)},
  effects:{active(){}},
  moveProgress:()=>done?'reached':'pending',
  command(goal,options,ignored,validate){
   assert.equal(++sends,1,'no retry or cross-map movement');
   const p=N.planPartyMove(nav,sim.player,[],goal,options);
   assert(validate(p));ctx.activePartyMove={plan:p,revisions:new Map([[0,1]])};return p;
  }};
 vm.createContext(ctx);vm.runInContext(ui,ctx);vm.runInContext(hud,ctx);ctx.recordWalkFrame();
 return {ctx,live,el,get sends(){return sends},get plans(){return plans},get timers(){return timers.length},
  get status(){return el('daily-route-status').textContent},get hud(){return el('walk-details').textContent},
  start:()=>ctx.startDailyRoute(),
  notify(){ctx.e={type:'ready'};vm.runInContext(ready,ctx)},
  async wake(ms=100){now+=ms;ctx.recordWalkFrame();assert(timers.length);timers.shift()();await tick()},
  reach(){
   const goal=ctx.activePartyMove.plan.target;
   sim.plan(sim.player,goal);
   for(let i=0;i<200&&(sim.player.action||sim.player.route.length||sim.player.segment);i++)sim.move(sim.player);
   motion.target=[goal.x,goal.y];motion.motion_revision=sim.player.motionRevision=2;
   done=true;
  },
  leave(){
   live.ready=false;live.epoch++;ctx.e={phase:'transitioning'};vm.runInContext(phase,ctx);
   ctx.travelGeneration++;ctx.liveWorld=null;live.collision.current=null;
  },
  enter(cell=D.edge(from,to).arrival.filter((_,i)=>i%2===0)){
   live.entryGeneration++;ctx.data=next;ctx.liveWorld={map:to,player:{...player,entity_id:9,cell},owner_motion_eligibility:{epoch:live.epoch,entry_generation:live.entryGeneration}};
   live.collision.current={projection:{...projection,epoch:live.epoch,map:to,entry_generation:live.entryGeneration,map_sha256:C.resource(next)}};
   ctx.characterSelectionPhase='online';live.ready=true;
  }};
}
(async()=>{
 // Snapshot readiness can arrive between two movement checks. A wakeup
 // must neither schedule another walk nor override a manual cancellation.
 for(const before of [false,true]){
  const x=fixture(cases[0],before),walk=x.start();
  x.notify();await tick();
  assert.equal(x.timers,1,'same entry did not skip the movement wait');
  x.leave();x.notify();await tick();
  assert.equal(x.timers,1,'phase without a ready snapshot cannot finish');
  x.enter();x.notify();x.notify();await tick();
  assert.equal(x.el('daily-destination').disabled,false,'new map still waits for polling timer');
  assert.equal(x.timers,0);assert.match(x.status,/已进入/);
  assert.equal(x.sends,Number(before));await walk;
 }
 for(const action of ['stop','hidden','pending','replaced','wrong entry','unconfirmed']){
  const x=fixture(cases[0],true),walk=x.start();
  x.leave();await x.wake();x.enter();
  if(action==='stop')x.el('walk-stop').onclick();
  if(action==='hidden'){x.ctx.document.hidden=true;x.ctx.walkVisibilityChanged()}
  if(action==='pending')x.live.pending.add(0);
  if(action==='replaced')x.ctx.liveWorld.player.name='someone else';
  if(action==='wrong entry')x.live.entryGeneration++;
  if(action==='unconfirmed')x.live.movementUncertain={epoch:x.live.epoch};
  x.notify();await tick();
  assert.equal(x.timers,0);assert.equal(x.sends,1);
  assert.doesNotMatch(x.status,/已进入/);
  assert.match(x.status,/停止|已隐藏|地图或连接已变化/,action);
  if(action==='stop')assert.match(x.hud,/已停止后续导航/);
  await walk;
 }
 const twins=[['014','023',67,229,67,228],['023','014',93,36,93,37],
  ['035','036',138,40,138,41],['036','035',223,225,223,224],
  ['036','038',28,59,29,59],['038','036',226,70,225,70],
  ['082','083',194,56,193,56],['083','082',149,78,148,78]];
 for(const row of twins){
  {
   const [from,to]=row,x=fixture(row,true),gate=x.el('daily-gate'),dest=x.el('daily-destination');
   const preview=()=>{
    x.ctx.paintDailyRoute();gate.value='other';gate.onchange();
    x.ctx.previewDailyRoute();assert(x.ctx.marker?.valid);assert.equal(x.sends,0);
   };
   preview();dest.value=from;dest.onchange();
   assert.equal(x.ctx.marker,null,'destination change left the previous gate visible');
   dest.value=to;dest.onchange();
   preview();x.live.epoch++;x.ctx.paintDailyRoute();assert.equal(x.ctx.marker,null);
   x.live.epoch--;x.ctx.paintDailyRoute();
   preview();x.live.pending.add(0);x.ctx.previewDailyRoute();assert.equal(x.ctx.marker,null);
   x.live.pending.clear();
   preview();const manual={x:10,y:20,valid:true};x.ctx.marker=manual;
   gate.value='main';gate.onchange();
   assert.equal(x.ctx.marker,manual,'switching gates erased a manual target');
   assert.equal(x.sends,0);
  }
  const [from,to]=row,x=fixture(row,true),gate=x.el('daily-gate');
  x.ctx.paintDailyRoute();assert(!gate.hidden&&!gate.disabled);
  assert.equal(gate.value,'main');
  const choose=()=>{gate.value='other';gate.onchange();assert.equal(x.ctx.dailyEdge().alternate,true)};
  choose();assert.equal(x.sends,0);
  x.live.epoch++;x.ctx.paintDailyRoute();
  assert.equal(gate.value,'main');assert.equal(x.ctx.dailyEdge().attr,D.edge(from,to).attr);
  x.live.epoch--;x.ctx.paintDailyRoute();choose();
  const walk=x.start();assert.equal(x.sends,1);assert(gate.disabled);
  assert.equal(x.ctx.dailyEdge().attr,D.edge(from,to,true).attr);
  gate.value='main';gate.onchange();assert.equal(gate.value,'other');
  const goal=x.ctx.activePartyMove.plan.target;
  const metadata=x.live.collision.current.metadata;
  assert.equal(new DataView(metadata.buffer,metadata.byteOffset).getUint16((goal.x*256+goal.y)*2,true),D.edge(from,to,true).attr);
  x.reach();await x.wake();assert.match(x.hud,/等待服务器切图/);
  x.leave();x.enter(D.edge(from,to,true).arrival.filter((_,i)=>i%2===1));await x.wake();await walk;
  assert.equal(x.sends,1);assert(gate.hidden);assert.equal(gate.value,'main');
  assert.match(x.status,/已进入.*落点相符/);
  for(const cell of [D.edge(from,to).arrival.filter((_,i)=>i%2===0),null,['1',2]]){
   const bad=fixture(row);
   bad.ctx.paintDailyRoute();bad.el('daily-gate').value='other';bad.el('daily-gate').onchange();
   const wait=bad.start();
   bad.leave();bad.enter(cell);await bad.wake();await wait;
   assert.match(bad.status,/落点待核/);assert.doesNotMatch(bad.status,/落点相符/);assert.equal(bad.sends,0);
  }
 }
 console.log('Eight alternate exits: single final segment, no in-flight edits, reset after entry.');
 for(const row of cases){
  const x=fixture(row);
  x.ctx.previewDailyRoute();assert.match(x.status,/等待服务器切图/);assert.equal(x.sends,0);assert.equal(x.timers,0);
  const walk=x.start();assert.match(x.hud,/等待服务器切图/);assert.equal(x.el('walk-stop').hidden,false);
  await x.wake();x.leave();await x.wake();x.enter();await x.wake();await walk;
  assert.equal(x.sends,0);assert.equal(x.plans,2);assert.equal(x.timers,0);
  assert.match(x.status,/已进入/);assert(x.hud.includes(x.ctx.data.label));assert.equal(x.el('walk-stop').hidden,true);
  const y=fixture(row,true),last=y.start();assert.equal(y.sends,1);
  y.reach();await y.wake();assert.match(y.status,/等待服务器切图/);
  y.leave();y.enter();await y.wake();await last;
  assert.equal(y.sends,1);assert.equal(y.plans,2);assert.match(y.hud,/已进入/);
 }
 {
  const x=fixture(cases[0],true),walk=x.start();
  x.leave();await x.wake();x.enter();await x.wake();await walk;
  assert.match(x.hud,/已进入/);assert.equal(x.sends,1);assert.equal(x.plans,1);
 }
 {
  const x=fixture(),walk=x.start();for(let i=0;i<30;i++)await x.wake();
  await walk;assert.match(x.hud,/仍在等待服务器切图/);assert.equal(x.timers,0);assert.equal(x.sends,0);assert.equal(x.plans,1);
 }
 for(const action of ['stop','hidden','unknown','stale','resync','pending','manual']){
  const x=fixture(),walk=x.start();
  if(action==='stop')x.el('walk-stop').onclick();
  if(action==='hidden'){x.ctx.document.hidden=true;x.ctx.walkVisibilityChanged()}
  if(action==='unknown')x.live.movementUncertain={epoch:5};
  if(action==='stale')x.live.motion.get(0).target=[1,1];
  if(action==='resync')x.live.motion.get(0).position_requires_resync=true;
  if(action==='pending')x.live.pending.add(0);
  if(action==='manual')x.ctx.travelGeneration++;
  await x.wake();await walk;assert.equal(x.timers,0);assert.equal(x.sends,0);
  assert.match(x.status,/停止|已隐藏|状态已变化/);assert.doesNotMatch(x.status,/已进入|暂无安全/);
  if(action==='unknown')assert(x.live.movementUncertain);
  if(action==='pending')assert(x.live.pending.has(0));
 }
 for(const mutate of [x=>x.live.generation++,x=>x.live.entryGeneration++,x=>x.live.epoch++,x=>x.ctx.liveWorld.map='057',
  x=>x.ctx.liveWorld.player.name='other',x=>x.live.collision.current.projection.entry_generation++,x=>x.ctx.liveWorld.owner_motion_eligibility.epoch--,x=>x.live.pending.add(0)]){
  const x=fixture(),walk=x.start();x.leave();x.enter();mutate(x);await x.wake();await walk;
  assert.match(x.status,/地图或连接已变化/);assert.doesNotMatch(x.hud,/已进入/);assert.equal(x.sends,0);assert.equal(x.timers,0);
 }
 {
  const x=fixture(),walk=x.start();x.leave();await x.wake();
  x.el('walk-stop').onclick();x.enter();await x.wake();await walk;
  assert.equal(x.sends,0);assert.match(x.hud,/已停止/);assert.equal(x.timers,0);
 }
 {
  const x=fixture(),walk=x.start();x.ctx.travelGeneration++;x.leave();x.enter();
  await x.wake();await walk;assert.match(x.status,/已停止/);assert.equal(x.sends,0);
 }
 {
  const x=fixture(cases[1],true),original=x.ctx.walkBoundedDestination;
  x.ctx.walkBoundedDestination=options=>original({...options,maxSegments:1});
  const walk=x.start();x.reach();await x.wake();assert.match(x.hud,/等待服务器切图/);
  x.leave();x.enter();await x.wake();await walk;assert.equal(x.sends,1);assert.match(x.hud,/已进入/);
 }
 console.log('Daily gate wait passed: '+cases.length+' map pairs, final segment, early and delayed transition, timeout, HUD, cancellation, stale and pending state.');
})().catch(error=>{console.error(error);process.exitCode=1});
