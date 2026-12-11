'use strict';
// Production shared walker; synthetic transport only, never contacts a service.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('web/world-player.js','utf8');
const code=source.slice(source.indexOf('async function walkBoundedDestination('),source.indexOf('async function travelToTeleporter('));
function fixture(tick=()=>{}){
 let time=0,sends=0,progress='reached';
 const ctx={live:{ready:true,epoch:1,pending:new Set()},liveWorld:{},travelGeneration:0,sim:{player:{cell:{x:1,y:1},action:0,route:[],segment:null},pets:[]},activePartyMove:null,
  requireRewardIdle(){},performance:{now:()=>time},setTimeout(fn){time+=100;tick(ctx);fn()},moveProgress:()=>progress,
  command(goal,options,selection,validate){const p={status:'ok',actors:[{slot:0,target:[goal.x,goal.y]}]};if(validate&&!validate(p))return {status:'invalidated'};sends++;ctx.activePartyMove={id:sends};return p}};
 vm.createContext(ctx);vm.runInContext(code,ctx);
 return {ctx,run:o=>ctx.walkBoundedDestination({chooseNext:()=>({status:'ok',goal:{x:2,y:2}}),arrived:()=>false,...o}),get sends(){return sends},set progress(v){progress=v}};
}
(async()=>{
 let x=fixture();await assert.rejects(x.run({chooseNext:()=>({status:'no-route'})}),/未发送/);assert.equal(x.sends,0);
 x=fixture();await assert.rejects(x.run({guard:()=>false}),/状态变化/);assert.equal(x.sends,0);
 x=fixture();await assert.rejects(x.run({validatePlan:()=>false}),/路径或操作条件/);assert.equal(x.sends,0);
 x=fixture(c=>c.travelGeneration++);await assert.rejects(x.run({}),/已停止/);assert.equal(x.sends,1,'cancel never sends the next segment');
 x=fixture(c=>{c.live.ready=false;c.live.epoch++});assert.equal(await x.run({allowTransition:true}),'connection-changed');assert.equal(x.sends,1,'transition never carries a route into the new map');
 x=fixture();x.progress='pending';await assert.rejects(x.run({}),/结果超时.*不会重发/);assert.equal(x.sends,1);
 x=fixture();x.progress='stalled';await assert.rejects(x.run({}),/本段未到/);assert.equal(x.sends,1);
 x=fixture();x.progress='rejected';await assert.rejects(x.run({}),/本段未到/);assert.equal(x.sends,1);
 x=fixture(c=>{c.sim.player.cell.x++});await assert.rejects(x.run({maxSegments:2}),/步数上限/);assert.equal(x.sends,2);
 x=fixture(c=>{c.sim.player.cell.x=2});assert.equal(await x.run({maxSegments:1,arrived:()=>x.ctx.sim.player.cell.x===2}),'arrived');assert.equal(x.sends,1);
 x=fixture();assert.equal(await x.run({arrived:()=>true}),'arrived');assert.equal(x.sends,0);
 x=fixture(c=>{c.sim.player.cell.x=c.sim.player.cell.x===1?2:1});await assert.rejects(x.run({maxSegments:10}),/重复经过/);assert.equal(x.sends,4);
 x=fixture();x.ctx.live.pending.add(0);await assert.rejects(x.run({}),/等待当前移动/);assert.equal(x.sends,0);
 // The persistent reservation also exists during a normal HTTP round trip.
 // The active walker may wait for its own request, while fresh starts stay gated.
 x=fixture();x.ctx.window={};vm.runInContext(source.slice(source.indexOf('function dailyIdle('),source.indexOf('function previewDailyRoute(')),x.ctx);
 x.ctx.live.movementUncertain={epoch:1};x.ctx.live.movingPost={epoch:1};assert.equal(x.ctx.dailyIdle(),false);assert.equal(x.ctx.dailyIdle(true),true);
 x.ctx.live.movingPost=null;assert.equal(x.ctx.dailyIdle(true),false,'unknown after HTTP completion cannot continue');
 x.ctx.live.movementUncertain=null;assert.equal(x.ctx.dailyIdle(),true);
 console.log('Daily shared walk: 13 walker and movement reservation refusal/cancel/timeout/map-change/budget cases passed; no service traffic.');
})().catch(e=>{console.error(e);process.exitCode=1});
