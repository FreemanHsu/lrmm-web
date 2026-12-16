'use strict';
// Production shared walker; synthetic transport only, never contacts a service.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const routes=require('../../web/daily-route.js');
const source=fs.readFileSync('web/world-player.js','utf8');
const code=source.slice(source.indexOf('const WALK_FRAME_LIMIT_MS='),source.indexOf('async function travelToTeleporter('));
function fixture(tick=()=>{},manual=false){
 let time=0,sends=0,progress='reached';const timers=[];
 const ctx={document:{hidden:false},window:{},live:{ready:true,epoch:1,pending:new Set()},liveWorld:{},travelGeneration:0,sim:{player:{cell:{x:1,y:1},action:0,route:[],segment:null},pets:[]},activePartyMove:null,
  requireRewardIdle(){},performance:{now:()=>time},setTimeout(fn){if(manual){timers.push(fn);return}time+=100;ctx.recordWalkFrame();tick(ctx);fn()},moveProgress:()=>progress,
  command(goal,options,selection,validate){const p={status:'ok',actors:[{slot:0,target:[goal.x,goal.y]}]};if(validate&&!validate(p))return {status:'invalidated'};sends++;ctx.activePartyMove={id:sends};return p}};
 vm.createContext(ctx);vm.runInContext(code,ctx);ctx.recordWalkFrame();
 return {ctx,timers,frameLimit:vm.runInContext('WALK_FRAME_LIMIT_MS',ctx),run:o=>ctx.walkBoundedDestination({chooseNext:()=>({status:'ok',goal:{x:2,y:2}}),arrived:()=>false,...o}),get sends(){return sends},get time(){return time},set progress(v){progress=v},advance(ms){time+=ms},frame(){ctx.recordWalkFrame()},visibility(hidden){ctx.document.hidden=hidden;ctx.walkVisibilityChanged()},wake(){assert.ok(timers.length,'a real walker timer is pending');timers.shift()()}};
}
const flush=async()=>{for(let i=0;i<8;i++)await Promise.resolve()};
function uiFixture(){
 const x=fixture(()=>{},true),nodes=new Map();
 const el=id=>{if(!nodes.has(id))nodes.set(id,{textContent:'',value:'003'});return nodes.get(id)};
 Object.assign(x.ctx,{el,nav:{},data:{map:'057',label:'起点'},worlds:{'003':{label:'北部'}},N:{same:(a,b)=>a.x===b.x&&a.y===b.y},followCamera:false,talkToTeleporter:async()=>{x.talks++}});
 x.talks=0;Object.assign(x.ctx.live,{generation:2,slots:[0],ownerRevision:1,ownerPets:{}});
 Object.assign(x.ctx.sim,{updates:[]});Object.assign(x.ctx.sim.player,{serverSlot:0,generation:0});
 Object.assign(x.ctx.liveWorld,{map:'057',player:{entity_id:22,type:0,name:'fixture'}});
 x.ctx.live.collision={status:'active',current:{projection:{status:'active',epoch:1,entry_generation:3,revision:0,map:'057'}}};
 x.ctx.window.DailyRoute={...routes,
  edge:(map,id)=>id==='teleporter'?routes.edge(map,id):{from:'057',to:'003',destination:'003'},
  arrived:(f,e)=>e.destination==='teleporter'&&x.ctx.N.same(f.sim.player.cell,{x:157,y:101}),plan:()=>({status:'ok',goal:{x:2,y:2}}),valid:()=>true};
 vm.runInContext(source.slice(source.indexOf('const regionName='),source.indexOf('const worlds=')),x.ctx);
 vm.runInContext(source.slice(source.indexOf('async function travelToTeleporter('),source.indexOf("el('live-delay').onchange=")),x.ctx);
 return Object.assign(x,{node:el});
}
let schedulingGroups=0;async function scheduling(name,run){await run();schedulingGroups++;console.log('PASS '+name)}
(async()=>{
 let x=fixture();await assert.rejects(x.run({chooseNext:()=>({status:'no-route'})}),/未发送/);assert.equal(x.sends,0);
 x=fixture();await assert.rejects(x.run({guard:()=>false}),/状态变化/);assert.equal(x.sends,0);
 x=fixture();await assert.rejects(x.run({validatePlan:()=>false}),/路径或操作条件/);assert.equal(x.sends,0);
 x=fixture(c=>c.travelGeneration++);await assert.rejects(x.run({}),/已停止/);assert.equal(x.sends,1,'cancel never sends the next segment');
 x=fixture(c=>{c.live.ready=false;c.live.epoch++});assert.equal(await x.run({allowTransition:true}),'connection-changed');assert.equal(x.sends,1,'transition never carries a route into the new map');
 x=fixture(c=>{c.travelGeneration++;c.live.ready=false;c.live.epoch++});
 assert.equal(await x.run({allowTransition:true}),'connection-changed','phase invalidation is not a manual stop');
 assert.equal(x.sends,1);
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
 await scheduling('hidden and missing fresh rendered frame refuse before dispatch',async()=>{
  const x=fixture();x.visibility(true);await assert.rejects(x.run({}),/页面已隐藏.*后续移动计划已取消/);assert.equal(x.sends,0);
  x.visibility(false);await assert.rejects(x.run({}),/画面更新中断/);assert.equal(x.sends,0);
  x.frame();assert.equal(await x.run({arrived:()=>true}),'arrived');assert.equal(x.sends,0);
 });
 await scheduling('hidden cancellation preserves sent segment, HTTP reservation, ACK wait and unknown marker',async()=>{
  const x=fixture(()=>{},true),notes=[];x.progress='pending';const running=x.run({onCancel:s=>notes.push(s)}),failed=assert.rejects(running,/页面已隐藏/);
  const movement=x.ctx.activePartyMove,post={epoch:1},unknown={epoch:1},route=[{x:2,y:2}],segment=route[0];
  x.ctx.live.pending.add(0);x.ctx.live.movingPost=post;x.ctx.live.movementUncertain=unknown;Object.assign(x.ctx.sim.player,{route,segment,action:1});
  const token=x.ctx.travelGeneration;x.visibility(true);assert.equal(notes.length,1);assert.match(notes[0],/已发送的移动段仍由服务器完成/);
  assert.equal(x.ctx.activePartyMove,movement);assert.equal(x.ctx.travelGeneration,token);assert.equal(x.ctx.live.movingPost,post);assert.equal(x.ctx.live.movementUncertain,unknown);assert.deepEqual([...x.ctx.live.pending],[0]);assert.equal(x.ctx.sim.player.route,route);assert.equal(x.ctx.sim.player.segment,segment);
  x.visibility(false);x.frame();x.progress='reached';x.wake();await failed;assert.equal(x.sends,1);assert.equal(x.ctx.live.movementUncertain,unknown);assert.equal(x.ctx.live.movingPost,post);assert.deepEqual([...x.ctx.live.pending],[0]);
 });
 for(const order of ['timer-first','raf-first'])await scheduling(order+' long rendering interruption cancels even when ACK and projection finish',async()=>{
  const x=fixture(()=>{},true),notes=[];x.progress='moving';const running=x.run({onCancel:s=>notes.push(s)}),failed=assert.rejects(running,/画面更新中断/);
  x.advance(16000);x.progress='reached';if(order==='raf-first'){x.frame();assert.equal(notes.length,1)}x.wake();await failed;
  if(order==='timer-first')x.frame();assert.equal(notes.length,1);assert.match(notes[0],/距上次画面更新 16000 ms/);assert.equal(x.sends,1);assert.equal(x.timers.length,0);
  x.visibility(false);x.advance(100);x.frame();await flush();assert.equal(x.sends,1,'visibility/frame recovery cannot resume the old plan');
 });
 await scheduling('long planning work is refused at the actual command validation boundary',async()=>{
  const x=fixture(),original=x.ctx.command;assert.equal(x.frameLimit,5000);x.ctx.command=(...args)=>{x.advance(x.frameLimit+1);return original(...args)};
  await assert.rejects(x.run({}),/画面更新中断.*5001 ms/);assert.equal(x.sends,0);
 });
 for(const order of ['timer-first','raf-first'])await scheduling(order+' acknowledged arrival after a sub-5s rendering delay continues only to the next segment',async()=>{
  const x=fixture(()=>{},true),notes=[];x.progress='moving';const running=x.run({maxSegments:2,arrived:()=>x.ctx.sim.player.cell.x===3,onCancel:s=>notes.push(s)});
  x.ctx.live.pending.add(0);x.advance(x.frameLimit-1);x.ctx.live.pending.clear();x.ctx.sim.player.cell.x=2;x.progress='reached';
  if(order==='raf-first')x.frame();x.wake();await flush();assert.equal(x.sends,2,'confirmed first segment permits exactly one new segment');assert.deepEqual(notes,[]);
  if(order==='timer-first')x.frame();x.advance(100);x.frame();x.ctx.sim.player.cell.x=3;x.wake();assert.equal(await running,'arrived');assert.equal(x.sends,2);assert.equal(x.timers.length,0);
 });
 await scheduling('normal frames preserve the original 15 second ACK timeout',async()=>{
  const x=fixture();x.progress='pending';await assert.rejects(x.run({}),/结果超时.*不会重发/);assert.equal(x.time,15100);assert.equal(x.sends,1);
 });
 await scheduling('town supply arrival does not dispatch movement or open a historical NPC',async()=>{
  const x=uiFixture();x.ctx.window.DailyRoute.edge=()=>({from:'057',to:'057',kind:'supply'});x.ctx.window.DailyRoute.arrived=()=>true;
  x.ctx.window.DailyRoute.plan=()=>{throw Error('already arrived must not plan another segment')};
  await x.ctx.startDailyRoute();assert.equal(x.sends,0);assert.equal(x.talks,0);assert.match(x.node('daily-route-status').textContent,/已到补给点附近.*当前可见/);assert.equal(x.node('daily-route-start').textContent,'步行到补给点');
 });
 await scheduling('synthesis preview and arrival show the same instructions without opening a service',async()=>{
  const x=uiFixture(),route=x.ctx.window.DailyRoute;
  route.edge=routes.edge;
  route.plan=()=>({status:'at-service'});route.arrived=()=>true;
  x.node('daily-destination').value='synthesis';x.ctx.paintDailyRoute();
  assert.equal(x.node('daily-route-start').textContent,'步行到合成师');
  assert.match(x.node('daily-route-next').textContent,/不会自动消耗宠物/);
  x.ctx.previewDailyRoute();const preview=x.node('daily-route-status').textContent;
  assert.match(preview,/合成师附近.*查询配方和费用/);
  await x.ctx.startDailyRoute();assert.equal(x.node('daily-route-status').textContent,preview);
  x.ctx.liveWorld.map='023';x.ctx.paintDailyRoute();
  assert.equal(x.node('daily-route-start').disabled,true);
  assert.match(x.node('daily-route-next').textContent,/合成师在马吉利塔/);
  assert.equal(x.sends,0);assert.equal(x.talks,0);
 });
 await scheduling('chinchilla guidance switches from the current exit to the local landmark only on grassland',async()=>{
  const x=uiFixture();x.ctx.window.DailyRoute.edge=routes.edge;
  x.node('daily-destination').value='chinchilla';x.ctx.paintDailyRoute();
  assert.equal(x.node('daily-route-start').textContent,'步行到本图出口');
  assert.match(x.node('daily-route-next').textContent,/切图后/);
  x.ctx.liveWorld.map='023';x.ctx.paintDailyRoute();
  assert.equal(x.node('daily-route-start').textContent,'步行到练级点');
  assert.match(x.node('daily-route-next').textContent,/西南侧.*龙猫/);
  assert.equal(x.sends,0);assert.equal(x.talks,0);
 });
 await scheduling('manual itinerary stops at each gate and keeps all new landmark services manual',async()=>{
  const x=uiFixture(),route=x.ctx.window.DailyRoute;
  route.edge=routes.edge;
  const select=x.node('daily-destination'),button=x.node('daily-route-start'),hint=x.node('daily-route-next');
  select.value='migrita-shop';x.ctx.paintDailyRoute();
  assert.match(hint.textContent,/057 → 北部 → 017 → 059/);
  select.value='forest-guide';x.ctx.paintDailyRoute();
  assert(button.disabled);assert.match(hint.textContent,/无法直接步行/);
  for(const [map,id,text] of [
   ['057','guild','贝乐'],['057','warehouse','仓库'],['057','teleporter','瞬移能手'],['017','tree','神树'],['059','migrita-shop','杂货商人'],
   ['111','bumai-shop','杂货商人'],['113','forest-guide','卡勒尼'],['014','wetland','湿地南侧'],['014','green-veg','绿蔬活动区'],
   ['017','eckert','埃克特'],['014','ling','凌柏林'],['002','lovid','洛维德'],['063','hells-shop','杂货商人'],
   ['160','angel-bee','天使蜜蜂活动区'],['160','sharp-beetle','尖甲虫活动区'],
   ['025','boxing-rabbit','拳击兔活动区'],['017','flying-pig','飞天猪活动区'],['002','flying-dragon','飞天龙活动区']
  ]){
   x.ctx.liveWorld.map=x.ctx.data.map=x.ctx.live.collision.current.projection.map=map;select.value=id;
   const marker=routes.markers(map).find(m=>m.destination===id);
   assert.equal(routes.landmarkLabel(map,id),marker.label);
   assert.equal(routes.landmarkLabel(map==='057'?'003':'057',id),null);
   route.arrived=()=>true;route.plan=()=>({status:route.edge(map,id).kind==='practice'?'at-practice':'at-service'});
   x.ctx.paintDailyRoute();assert(!button.disabled);assert(hint.textContent.includes(text));
   x.ctx.previewDailyRoute();assert(x.node('daily-route-status').textContent.includes(text));
   await x.ctx.startDailyRoute();assert(x.node('daily-route-status').textContent.includes(text));
   assert.equal(x.sends,0);assert.equal(x.talks,0);
  }
 });
 await scheduling('warn before entering the fifth floor, including a longer trip',async()=>{
  const x=uiFixture(),route=x.ctx.window.DailyRoute;
  x.ctx.window.FRONTIER_MAPS=globalThis.FRONTIER_MAPS;
  route.edge=routes.edge;
  for(const [from,to,warning] of [['084','085',true],['084','087',true],['084','083',false],['083','084',false]]){
   x.node('daily-destination').value=to;x.ctx.liveWorld.map=from;x.ctx.paintDailyRoute();
   assert.equal(x.node('daily-route-next').textContent.includes('暗恶灵'),warning);
   assert.equal(x.sends,0);
  }
 });
 await scheduling('obstructed arrival: preview and walk explain why the current cell cannot be used',async()=>{
  const x=uiFixture();
  x.ctx.window.DailyRoute.plan=()=>({status:'no-route',reason:'blocked-origin'});
  x.ctx.previewDailyRoute();
  const preview=x.node('daily-route-status').textContent;
  assert.match(preview,/当前格.*未发送/);
  await x.ctx.startDailyRoute();
  assert.equal(x.node('daily-route-status').textContent,preview);
  assert.equal(x.sends,0);assert.equal(x.talks,0);
 });
 await scheduling('warn at dangerous exits and local read-only stops without enabling transfer',async()=>{
  const x=uiFixture();
  x.ctx.window.FRONTIER_MAPS=globalThis.FRONTIER_MAPS;
  x.ctx.window.DailyRoute.edge=routes.edge;
  for(const [map,id,warning,service] of [
   ['033','131','围攻'],['033','canyon-guide','围攻'],['131','canyon-guide','围攻','目的地'],
   ['131','033',''],['033','035','遇袭'],['033','trial-guard','遇袭'],
   ['035','trial-guard','遇袭','通行条件'],['035','033',''],['087','cavern-keeper','巨灵恶魔','通行条件'],
   ['057','cavern-keeper','暗恶灵'],['060','084',''],['085','084','暗恶灵'],
   ['085','086','变异肥肥'],['086','085','变异肥肥'],['086','087','巨灵恶魔'],['087','086','变异肥肥'],
   ['084','cavern-keeper','暗恶灵'],['033','031','围攻'],['057','trial-067','围攻'],
   ['067','057','围攻'],['057','trial-060','']
  ]){
   x.ctx.liveWorld.map=map;x.node('daily-destination').value=id;x.ctx.paintDailyRoute();
   const hint=x.node('daily-route-next').textContent;
   if(map==='086'&&id==='085')assert.match(hint,/变异肥肥.*返回5层.*暗恶灵/);
   assert.equal(hint.match(/围攻|遇袭|暗恶灵|巨灵恶魔|变异肥肥/)?.[0]||'',warning,hint);
   if(service)assert(hint.includes('仅查看'+service+'，不能在此传送'),hint);
   else assert(hint.includes('切图后'),hint);
   assert.equal(x.sends,0);assert.equal(x.talks,0);
  }
 });
 await scheduling('warn before walking to Eva and keep trial stops separate from claiming',async()=>{
  const x=uiFixture(),route=x.ctx.window.DailyRoute;
  x.ctx.window.FRONTIER_MAPS=globalThis.FRONTIER_MAPS;
  route.edge=routes.edge;
  x.ctx.liveWorld.map='031';x.node('daily-destination').value='eva';x.ctx.paintDailyRoute();
  assert.match(x.node('daily-route-next').textContent,/鲁狄斯南部.*损失经验.*艾娃/);
  for(const map of ['057','059','060','063','067']){
   x.ctx.liveWorld.map=map;x.node('daily-destination').value='trial-'+map;x.ctx.paintDailyRoute();
   const limit=map==='057'?'另行确认':'只可查看分类';
   assert(x.node('daily-route-next').textContent.includes(limit));
   route.plan=()=>({status:'at-service'});x.ctx.previewDailyRoute();
   assert(x.node('daily-route-status').textContent.includes(limit));
   assert.equal(x.sends,0);assert.equal(x.talks,0);
  }
 });
 await scheduling('frontier route hints distinguish the current exit from the local service',async()=>{
  const x=uiFixture(),route=x.ctx.window.DailyRoute;
  x.ctx.window.FRONTIER_MAPS=globalThis.FRONTIER_MAPS;
  route.edge=routes.edge;
  for(const [from,map,id,label,action] of [
   ['063','015','fragrant-tree','香气之树','对话'],['083','084','ancient-stele','久远的石碑','对话'],
   ['017','059','tite','媞特','对话'],['038','060','beheru-shop','贝赫鲁杂货商人','商店'],
   ['031','067','rudis-shop','鲁狄斯杂货商人','商店'],['066','060','beheru-warehouse','贝赫鲁仓库管理员','仓库'],
   ['031','067','rudis-warehouse','鲁狄斯仓库管理员','仓库']
  ]){
   x.node('daily-destination').value=id;
   x.ctx.liveWorld.map=from;x.ctx.paintDailyRoute();
   assert.equal(x.node('daily-route-start').textContent,'步行到本图出口');
   assert.equal(routes.landmarkLabel(from,id),null);
   if(map!=='059')assert(x.node('daily-route-next').textContent.includes(globalThis.FRONTIER_MAPS[map].label));
   x.ctx.liveWorld.map=map;x.ctx.paintDailyRoute();
   assert.equal(routes.landmarkLabel(map,id),label);
   route.plan=()=>({status:'at-service'});
   x.ctx.previewDailyRoute();
   assert(x.node('daily-route-status').textContent.includes(action));
   assert.equal(x.sends,0);assert.equal(x.talks,0);
  }
 });
 await scheduling('practice arrival requires current combat selection and never auto dispatches',async()=>{
  const x=uiFixture();x.ctx.window.DailyRoute.edge=()=>({from:'023',to:'023',kind:'practice'});x.ctx.window.DailyRoute.arrived=()=>true;
  x.ctx.window.DailyRoute.plan=()=>({status:'at-practice'});
  x.ctx.previewDailyRoute();assert.match(x.node('daily-route-status').textContent,/已到草原练级点.*当前怪物/);
  await x.ctx.startDailyRoute();assert.equal(x.sends,0);assert.equal(x.talks,0);assert.match(x.node('daily-route-status').textContent,/不会自动攻击或拾取/);assert.equal(x.node('daily-route-start').textContent,'步行到练级点');
 });
 await scheduling('daily UI shows cancellation immediately and visible recovery never resumes it',async()=>{
  const x=uiFixture();x.progress='moving';const running=x.ctx.startDailyRoute();assert.equal(x.sends,1);
  x.visibility(true);assert.match(x.node('daily-route-status').textContent,/页面已隐藏.*后续移动计划已取消/);
  x.visibility(false);x.frame();x.progress='reached';x.wake();await running;assert.equal(x.sends,1);assert.equal(x.node('daily-route-start').disabled,false);assert.match(x.node('daily-route-status').textContent,/页面已隐藏/);
 });
 await scheduling('old daily promise cannot clear a newer lifecycle or overwrite its status',async()=>{
  const x=uiFixture(),hud=[];
  x.ctx.window.paintWalkStep=(target,n)=>hud.push([target,n]);
  x.ctx.window.finishWalk=()=>hud.push('end');
  x.progress='moving';const old=x.ctx.startDailyRoute();x.visibility(true);x.node('daily-route-stop').onclick();x.visibility(false);x.frame();
  assert.deepEqual(hud,[['北部出口',1],'end']);
  const current=x.ctx.startDailyRoute();assert.equal(x.sends,2);const text=x.node('daily-route-status').textContent;
  x.wake();await old;assert.deepEqual(hud.at(-1),['北部出口',1]);assert.equal(x.node('daily-route-status').textContent,text);assert.equal(x.node('daily-route-start').disabled,true);
  x.visibility(true);assert.match(x.node('daily-route-status').textContent,/页面已隐藏/);x.wake();await current;assert.equal(x.sends,2);
 });
 await scheduling('a map change outside a walk clears stale service guidance',async()=>{
  const x=uiFixture();
  x.ctx.paintDailyRoute();
  x.node('daily-route-status').textContent='已到合成师附近。';
  x.node('travel-status').textContent='已到传送点';
  x.ctx.liveWorld.map=x.ctx.data.map='111';
  x.ctx.paintDailyRoute();
  assert.match(x.node('daily-route-status').textContent,/已切换地图/);
  assert.equal(x.node('travel-status').textContent,'');
  assert.equal(x.sends,0);assert.equal(x.talks,0);
 });
 await scheduling('teleporter arrival is rechecked before opening the menu',async()=>{
  const x=uiFixture();x.ctx.sim.player.cell={x:157,y:101};
  const read=x.ctx.travelToTeleporter();
  x.ctx.live.ownerRevision++;
  await assert.rejects(read,/状态已变化/);
  assert.equal(x.talks,0);assert.equal(x.sends,0);
 });
 await scheduling('legacy travel cancels before NPC dialogue, including a hidden return after local arrival',async()=>{
  const x=uiFixture();x.progress='moving';const old=x.ctx.travelToTeleporter(),failed=assert.rejects(old,/页面已隐藏/);
  x.ctx.sim.player.cell={x:157,y:101};x.progress='reached';x.visibility(true);x.visibility(false);x.frame();x.wake();await failed;assert.equal(x.talks,0);assert.equal(x.sends,1);
  const y=uiFixture();y.ctx.sim.player.cell={x:157,y:101};const completed=y.ctx.travelToTeleporter(),cancelled=assert.rejects(completed,/后续移动计划已取消/);
  y.visibility(true);y.visibility(false);y.frame();await cancelled;assert.equal(y.talks,0);assert.equal(y.sends,0);
  const z=uiFixture();z.ctx.sim.player.cell={x:157,y:101};await z.ctx.travelToTeleporter();assert.equal(z.talks,1,'normal visible arrival still opens the original NPC dialogue');assert.equal(z.sends,0);
 });
 await scheduling('legacy old promise cannot overwrite the new travel status',async()=>{
  const x=uiFixture();x.progress='moving';const old=x.ctx.travelToTeleporter(),failed=assert.rejects(old,/已停止/);
  const current=x.ctx.travelToTeleporter(),cancelled=assert.rejects(current,/页面已隐藏/);const text=x.node('travel-status').textContent;
  x.wake();await failed;assert.equal(x.node('travel-status').textContent,text);x.visibility(true);x.wake();await cancelled;assert.equal(x.talks,0);assert.equal(x.sends,2);
 });
 await scheduling('production lifecycle wiring and RTT label retain animation and transport semantics',async()=>{
  assert.match(source,/visibilitychange',\(\)=>\{walkVisibilityChanged\(\);last=null;accumulator=0\}/);
  assert.match(source,/render\(\);recordWalkFrame\(\);requestAnimationFrame\(loop\)/);
  assert.match(source,/accumulator\+=Math\.min\(time-last,200\)/);
  const line=source.split('\n').find(l=>l.includes('最近一次画面追赶事件'));
  let text;vm.runInNewContext(line,{liveMode:true,live:{ready:true,metrics:[{rtt_ms:50.2}],pending:new Set()},sim:{catchupEvents:[{lateMs:12084,budget:32,base:4}]},networkStatus:s=>text=s});
  assert.match(text,/RTT 50.2 ms/);assert.match(text,/最近一次画面追赶事件：落后 12084 ms/);
 });
 console.log(`Daily navigation lifecycle: ${schedulingGroups} synthetic scheduling/UI groups passed; no HTTP, browser or service traffic.`);
})().catch(e=>{console.error(e);process.exitCode=1});
