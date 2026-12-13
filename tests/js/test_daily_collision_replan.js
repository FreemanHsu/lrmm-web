'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const D=require('../../web/daily-route.js'),N=require('../../web/navigation.js'),C=require('../../web/map-collision.js');
const source=fs.readFileSync('web/world-player.js','utf8');
const data=JSON.parse(fs.readFileSync('web/world.json'));
const flush=async()=>{for(let i=0;i<12;i++)await Promise.resolve()};
function fixture(pet=false){
 let time=0,sends=0,plans=0;const timers=[];
 const flags=new Uint8Array(65536),metadata=Uint8Array.from(Buffer.from(data.metadata_b64,'base64'));
 const projection={schema:1,status:'active',map:'057',epoch:10,entry_generation:3,revision:0,profile:C.PROFILE,map_sha256:C.resource(data),width:256,height:256,initial_list_observed:false,complete:false,scope:C.SCOPE};
 const collision={projection,flags,metadata},nav=new N.Navigation(256,256,flags);nav.replaceCollision(flags);
 const start={x:126,y:104},sim=new N.Simulation(nav,start,start,{petCount:pet?1:0}),motion=new Map(),ownerPets={};
 for(const [slot,a]of [sim.player,...sim.pets].entries()){
  Object.assign(a,{serverSlot:slot,generation:slot?7:0,motionRevision:1,variant:0});
  motion.set(slot,{slot,generation:a.generation,motion_revision:1,position_valid:true,cell:[126,104],target:[126,104]});
  if(slot)ownerPets['0:0']={generation:7,variant:0,resource:208};
 }
 const live={ready:true,epoch:10,generation:2,collision:{status:'active',current:collision},pending:new Set(),movingPost:null,movementUncertain:null,slots:[...motion.keys()],motion,ownerPets,ownerRevision:1};
 const world={map:'057',player:{entity_id:22,type:0,name:'fixture',hp:100,status:0},owner_motion_eligibility:{epoch:10,entry_generation:3,generation:2,kind:'move',confirmed:true,target:[126,104],motion_revision:1}};
 const f={live,world,data,nav,sim,collision};
 const ctx={Uint8Array,document:{hidden:false},window:{DailyRoute:D},N,live,liveWorld:world,data,nav,sim,travelGeneration:0,activePartyMove:null,
  requireRewardIdle(){},performance:{now:()=>time},setTimeout(fn){timers.push(fn)}};
 vm.createContext(ctx);
 vm.runInContext(source.slice(source.indexOf('const WALK_FRAME_LIMIT_MS='),source.indexOf('async function travelToTeleporter(')),ctx);
 vm.runInContext(source.slice(source.indexOf('function dailyIdle('),source.indexOf('function previewDailyRoute(')),ctx);
 vm.runInContext(source.slice(source.indexOf('function trackPartyMove('),source.indexOf('function validOwnerMotionProof(')),ctx);
 vm.runInContext(source.slice(source.indexOf('function reportMoveProgress('),source.indexOf('function command(cell,')),ctx);
 ctx.command=(goal,options,selection,validate)=>{
  const p=N.planPartyMove(nav,sim.player,sim.pets,goal,options);if(p.status!=='ok'||!validate(p))return {status:'invalidated'};
  sends++;const move=ctx.trackPartyMove(p);ctx.activePartyMove=move;
  live.pending=new Set(p.actors.filter(a=>JSON.stringify(a.target)!==JSON.stringify(live.motion.get(a.slot).target)).map(a=>a.slot));move.transportWait=live.pending;
  live.movingPost={generation:live.generation,epoch:live.epoch,pending:live.pending,path:'/api/move',data:{actors:structuredClone(p.actors),epoch:live.epoch},requestId:null};
  live.movementUncertain={epoch:live.epoch};return p;
 };
 const frame=()=>({...f,world:ctx.liveWorld,live:ctx.live,sim:ctx.sim,nav:ctx.nav,data:ctx.data,collision:live.collision.current});
 const edge=D.edge('057','supply');ctx.recordWalkFrame();
 const api={ctx,live,world,sim,nav,frame,edge,get sends(){return sends},get plans(){return plans},get post(){return live.movingPost},timers,
  run(){const guard=ctx.dailyRouteGuard();return ctx.walkBoundedDestination({chooseNext:()=>{plans++;return D.plan(frame(),edge)},arrived:()=>D.arrived(frame(),edge),guard,observeSegment:ctx.dailyMovementObserver,validatePlan:(p,a)=>D.valid(frame(),p,a)})},
  bump(){const old=live.collision.current,next={projection:{...old.projection,revision:old.projection.revision+1},flags:old.flags.slice(),metadata:old.metadata.slice()};next.flags[0]^=1;live.collision.current=next;nav.replaceCollision(next.flags);return next},
  async wake(ms=100){time+=ms;ctx.recordWalkFrame();assert(timers.length);timers.shift()();await flush()},
  http(post=live.movingPost){post.requestId=100+sends;live.movingPost=null;live.movementUncertain=null;ctx.activePartyMove.sent=true;return post},
  ack(post,{omit=null,wrong=null}={}){
   const move=ctx.activePartyMove;
   for(const row of move.plan.actors){if(row.slot===omit)continue;const m=motion.get(row.slot),a=[sim.player,...sim.pets].find(a=>a.serverSlot===row.slot),prior={...a.cell};
    Object.assign(m,{cell:[prior.x,prior.y],target:[...row.target],motion_revision:(m.motion_revision??0)+1,request_id:wrong??post.requestId});
    sim.plan(a,{x:row.target[0],y:row.target[1]});for(let i=0;i<10000&&(a.action||a.route.length||a.segment);i++)sim.move(a);a.motionRevision=m.motion_revision;live.pending.delete(row.slot);
   }
   const owner=motion.get(0);Object.assign(world.owner_motion_eligibility,{generation:world.owner_motion_eligibility.generation+1,kind:'move',confirmed:true,target:[...owner.target],motion_revision:owner.motion_revision});
  },
  async stop(running){ctx.travelGeneration++;await api.wake();await assert.rejects(running,/已停止/)}
 };
 return api;
}
let cases=0;async function test(name,fn){await fn();cases++;console.log('PASS '+name)}
(async()=>{
 await test('only the route observer reports progress during a collision revision',async()=>{
  const x=fixture(),run=x.run(),post=x.post,status={textContent:'前往补给点'};
  x.ctx.el=()=>status;
  assert.equal(x.ctx.activePartyMove.observedByRoute,true);
  x.bump();x.ctx.reportMoveProgress();
  assert.equal(status.textContent,'前往补给点');
  x.http(post);x.ack(post);await x.wake();assert.equal(x.sends,2);
  await x.stop(run);
 });
 await test('new collision waits for HTTP, attributed ACK, local arrival then fresh second plan',async()=>{
  const x=fixture(),run=x.run(),post=x.post;assert.equal(x.sends,1);x.bump();assert.equal(x.ctx.moveProgress(),'invalidated','shared contract remains strict');
  await x.wake();assert.equal(x.sends,1);assert.equal(x.plans,1);
  x.http(post);await x.wake();assert.equal(x.sends,1,'HTTP alone is insufficient');
  x.ack(post);const m=x.live.motion.get(0);assert.notDeepEqual(m.cell,m.target,'C retains previous reported start');await x.wake();
  assert.equal(x.sends,2);assert.equal(x.plans,2);await x.stop(run);
 });
 await test('verified raw entry seed stays unchanged while waiting for its first ACK',async()=>{
  const x=fixture(),m=x.live.motion.get(0);delete m.motion_revision;x.sim.player.motionRevision=0;
  Object.assign(x.world.owner_motion_eligibility,{kind:'entry',confirmed:false,target:null,motion_revision:null});
  const run=x.run(),post=x.post;assert.equal(x.sends,1);x.bump();await x.wake();assert.equal(x.sends,1);assert.equal(Object.hasOwn(m,'motion_revision'),false);
  x.http(post);x.ack(post);await x.wake();assert.equal(x.sends,2);await x.stop(run);
 });
 await test('ordinary pet and owner each confirm original targets before replan',async()=>{
  const x=fixture(true),run=x.run(),post=x.post;x.bump();await x.wake();x.bump();x.http(post);x.ack(post);await x.wake();assert.equal(x.sends,2);assert.equal(x.plans,2);await x.stop(run);
 });
 await test('a recovery-only roster update permits replan but cannot acknowledge a move',async()=>{
  const x=fixture(true),run=x.run(),post=x.post;
  x.live.recoverySince=1;x.live.ownerRevision=x.world.pet_roster_revision=3;
  await x.wake();assert.equal(x.sends,1);
  x.http(post);x.ack(post);await x.wake();assert.equal(x.sends,2);
  x.live.recoverySince=4;x.live.ownerRevision=x.world.pet_roster_revision=4;
  const failed=assert.rejects(run,/队伍/);await x.wake();await failed;assert.equal(x.sends,2);
 });
 await test('new collision exit wall prevents next segment after proved completion',async()=>{
  const x=fixture(),run=x.run(),failed=assert.rejects(run,/暂无安全下一段/),post=x.post,next=x.bump();
  const dv=new DataView(next.metadata.buffer);for(let y=0;y<256;y++)dv.setUint16(2*(110*256+y),101,true);
  x.http(post);x.ack(post);await x.wake();await failed;assert.equal(x.sends,1);assert.equal(x.plans,2);
 });
 for(const changed of [false,true])await test((changed?'collision refuses':'no collision preserves')+' unchanged pet target without a new 76',async()=>{
  const x=fixture(true),pet=x.sim.pets[0],m=x.live.motion.get(1);
  Object.assign(pet,{cell:{x:119,y:104},target:{x:119,y:104},pos:N.gridToWorld(119,104),history:[{x:119,y:104}]});m.cell=[119,104];m.target=[119,104];
  const run=x.run(),post=x.post;assert.deepEqual(x.ctx.activePartyMove.plan.actors.find(a=>a.slot===1).target,[119,104]);
  assert.deepEqual([...x.live.pending],[0]);if(changed)x.bump();x.http(post);x.ack(post,{omit:1});await x.wake();
  assert.equal(x.sends,changed?1:2);assert.equal(m.motion_revision,1);await x.stop(run);
 });
 await test('no collision delegates completion even when optional observer preparation is absent',async()=>{
  const x=fixture(),original=x.ctx.command;x.ctx.command=(...args)=>{const p=original(...args);x.post.path='/unexpected';return p};
  const run=x.run(),post=x.post;x.http(post);x.ack(post);await x.wake();assert.equal(x.sends,2);await x.stop(run);
 });
 await test('all participating pets need their own attributed ACK',async()=>{
  const x=fixture(true),run=x.run(),post=x.post;x.bump();x.http(post);x.ack(post,{omit:1});await x.wake();assert.equal(x.sends,1);assert.equal(x.plans,1);await x.stop(run);
 });
 for(const [name,mutate]of [
  ['unknown after HTTP',x=>{x.http();x.live.movementUncertain={epoch:10}}],
  ['stream',x=>x.live.generation++],['entry',x=>x.live.collision.current.projection.entry_generation++],
  ['map',x=>x.world.map='003'],['world identity',x=>x.ctx.liveWorld={...x.world}],
  ['roster',x=>x.live.ownerRevision++],['actor generation',x=>x.sim.player.generation++],
  ['manual command identity',x=>x.ctx.activePartyMove={...x.ctx.activePartyMove}],
  ['invalid projection',x=>x.live.collision.status='invalid'],['wrong collision bytes',x=>x.live.collision.current.flags[3]^=1],
  ['non-move owner intent',x=>Object.assign(x.world.owner_motion_eligibility,{generation:3,kind:'stop'})],
  ['different later action',x=>x.sim.player.action=2],['local target changed before ACK',x=>x.sim.player.target.x++],['reported target changed without revision',x=>x.live.motion.get(0).target[0]++],['changed original intent',x=>x.ctx.activePartyMove.plan.actors[0].target[0]++],
 ])await test(name+' cannot continue',async()=>{
  const x=fixture(),run=x.run(),failed=assert.rejects(run);x.bump();mutate(x);await x.wake();await failed;assert.equal(x.sends,1);assert.equal(x.plans,1);
 });
 await test('wrong request ID and same coordinates do not prove completion',async()=>{
  const x=fixture(),run=x.run(),failed=assert.rejects(run),post=x.post;x.bump();x.http(post);x.ack(post,{wrong:999});await x.wake();await failed;assert.equal(x.sends,1);
 });
 await test('ACK without HTTP success remains pending and times out without resend',async()=>{
  const x=fixture(),run=x.run(),failed=assert.rejects(run,/超时/),post=x.post;x.bump();post.requestId=101;x.ack(post);
  for(let i=0;i<151;i++)await x.wake();await failed;assert.equal(x.sends,1);
 });
 await test('frame gap still stops a fully acknowledged segment',async()=>{
  const x=fixture(),run=x.run(),failed=assert.rejects(run,/画面更新中断/),post=x.post;x.bump();x.http(post);x.ack(post);await x.wake(5001);await failed;assert.equal(x.sends,1);
 });
 await test('collision drift between plan and dispatch refuses old checked frame',async()=>{
  const x=fixture(),original=x.ctx.command;x.ctx.command=(...args)=>{x.bump();return original(...args)};
  await assert.rejects(x.run());assert.equal(x.sends,0);
 });
 console.log(JSON.stringify({suite:'daily collision completion candidate',cases,result:'passed',scope:'offline synthetic transport and actual DailyRoute/native/trackPartyMove; no live acceptance'}));
})().catch(e=>{console.error(e);process.exitCode=1});
