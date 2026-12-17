'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const navigation=require('../../web/navigation.js');
const contexts=[];
function checkBadges(text,count=26){
 assert.equal(text.length,count);
 for(const [i,[number,x,y]] of text.entries()){
  assert.equal(number,String(i+1));
  for(const [other,a,b] of text.slice(0,i)){
   assert.ok(Math.hypot(a-x,b-y)>=22,`overlap between ${other} and ${number}`);
  }
 }
}
function canvas(){
 const calls=[];
 const ctx=Object.fromEntries(['clearRect','fillRect','drawImage','beginPath','moveTo','lineTo','closePath','stroke','arc','fill'].map(name=>[name,(...args)=>calls.push([name,...args])]));
 contexts.push({ctx,calls});
 return {width:480,height:280,hidden:false,attrs:{},getContext:()=>ctx,setAttribute(k,v){this.attrs[k]=v}};
}
const nodes=Object.fromEntries(['minimap-panel','minimap-map-name','minimap-position','minimap-status','minimap-legend'].map(id=>[id,{hidden:false,textContent:''}]));
nodes['minimap-canvas']=canvas();nodes['minimap-panel'].hidden=true;
let created=0;
const document={getElementById:id=>nodes[id],createElement(tag){assert.equal(tag,'canvas');created++;return canvas()}};
const forbidden=()=>{throw Error('Small map must not issue game/network requests or register keys')};
document.addEventListener=forbidden;
const window={document,WorldNavigation:navigation};
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/minimap-ui.js','utf8'),{window,fetch:forbidden,XMLHttpRequest:forbidden,EventSource:forbidden,WebSocket:forbidden});
const ui=new window.MinimapUI();
const map={map:'057',label:'马吉利塔',width:4,height:2,ground:[0,17]};
const ground={naturalWidth:2048,naturalHeight:128};
const world={player:{entity_id:12}};
const state={map:'057',ready:true,epoch:7,world};
const actor=(x,y)=>({cell:{x,y},pos:navigation.gridToWorld(x,y),target:{x:3,y:1}});
const frame={data:map,ground,liveMode:true,ready:true,epoch:7,generation:3,world,player:actor(0,0)};
function blank(){
 assert.equal(nodes['minimap-canvas'].hidden,true);
 assert.equal(nodes['minimap-legend'].hidden,true);
 assert.equal(nodes['minimap-position'].textContent,'坐标：待同步');
 assert.equal(nodes['minimap-map-name'].textContent,'当前地图');
 assert.equal(nodes['minimap-canvas'].attrs['aria-label'],'等待当前地图与位置');
}
blank();ui.paint(frame);blank();
ui.sync(state,3);ui.paint(frame);
assert.equal(created,0,'folded map must not build terrain');
nodes['minimap-panel'].hidden=false;ui.paint(frame);
assert.equal(created,1);assert.equal(nodes['minimap-canvas'].hidden,false);
assert.equal(nodes['minimap-map-name'].textContent,'马吉利塔 · 地图 057');
assert.equal(nodes['minimap-position'].textContent,'坐标：(0, 0)','never display the pending command target');
const terrain=contexts[1].calls;
const tiles=terrain.filter(c=>c[0]==='drawImage');
assert.equal(tiles.length,2);
assert.deepEqual(tiles.map(c=>c.slice(2,6)),[[0,0,128,64],[128,64,128,64]],'column-major ground and 16-column atlas');
// For a 4x2 map: native bounds x0..192, y-48..48, scale 2.375.
assert.deepEqual(tiles[0].slice(6),[12,102,304,152]);
assert.deepEqual(tiles[1].slice(6),[164,26,304,152]);
const boundary=terrain.filter(c=>['moveTo','lineTo'].includes(c[0])).map(c=>c.slice(1));
assert.deepEqual(boundary,[[12,178],[316,26],[468,102],[164,254]],'original isometric map boundary');
const arcs=()=>contexts[0].calls.filter(c=>c[0]==='arc');
assert.deepEqual(arcs().at(-1).slice(1,3),[88,178]);
const firstPaint=contexts[0].calls.length;ui.paint(frame);assert.equal(contexts[0].calls.length,firstPaint,'unchanged position reuses terrain and visible paint');
ui.paint({...frame,player:actor(1,0)});
assert.equal(nodes['minimap-position'].textContent,'坐标：(1, 0)');assert.deepEqual(arcs().at(-1).slice(1,3),[164,140]);assert.equal(created,1);
nodes['minimap-panel'].hidden=true;ui.paint({...frame,player:actor(2,0)});
blank();
const folded=contexts[0].calls.length;
ui.paint({...frame,player:actor(3,0)});
assert.equal(contexts[0].calls.length,folded,'folded frames do not clear repeatedly');
nodes['minimap-panel'].hidden=false;
blank(); // Opening the window precedes the next scene paint.
ui.paint({...frame,player:actor(2,0)});
assert.equal(created,1,'terrain remains cached across a fold');
assert.equal(nodes['minimap-position'].textContent,'坐标：(2, 0)');assert.deepEqual(arcs().at(-1).slice(1,3),[240,102]);
for(const change of [{ready:false},{liveMode:false},{epoch:8},{generation:4},{world:{}},{data:{...map,map:'111'}},{player:actor(4,0)},{player:actor(-1,0)},{player:{cell:{x:0,y:0},pos:{x:NaN,y:0}}}]){
 ui.paint({...frame,...change});blank();ui.paint(frame);assert.equal(nodes['minimap-canvas'].hidden,false);
}
ui.clear();blank();ui.paint(frame);blank();
// Fresh snapshot is required after disconnect/map change, even at identical coordinates.
const world2={player:{entity_id:12}},map2={...map,map:'111',label:'布迈'};
ui.sync({...state,map:'111',epoch:8,world:world2},4);
ui.paint(frame);blank();
const next={...frame,data:map2,world:world2,epoch:8,generation:4};ui.paint(next);
assert.equal(nodes['minimap-map-name'].textContent,'布迈 · 地图 111');
assert.equal(nodes['minimap-canvas'].hidden,false);
// Resource replacement at the same position must repaint, not leave a stale bitmap.
const before=contexts[0].calls.length;ui.paint({...next,ground:{...ground}});assert.ok(contexts[0].calls.length>before);
for(const data of [{...map2,width:3},{...map2,ground:[0]},{...map2,ground:[0,1000]}]){ui.paint({...next,data});blank()}
ui.paint({...next,ground:{naturalWidth:0,naturalHeight:0}});blank();
ui.sync({...state,ready:false},3);ui.paint(frame);blank();
ui.sync(state,3);ui.paint(frame);ui.destroy();blank();ui.sync(state,3);ui.paint(frame);blank();
// Route changes repaint markers even when the player stands still.
{
 window.DailyRoute=require('../../web/daily-route.js');
 window.MAP_WORLDS={'003':{label:'马吉利塔北部'},'160':{label:'马吉利塔东部'}};
 const selector=nodes['daily-destination']={value:'tree'},legend=nodes['minimap-legend'];
 legend.replaceChildren=function(...rows){this.textContent=rows.map(row=>row.textContent).join('')};
 document.createElement=tag=>tag==='canvas'?canvas():{style:{}};
 const text=[];contexts[0].ctx.fillText=(...args)=>text.push(args);
 const active=new window.MinimapUI(),data={...map,width:256,height:256,ground:Array(16384).fill(0)};
 const current={...frame,data,player:actor(101,85)};
 active.sync(state,3);active.paint(current);
 assert.match(legend.textContent,/往马吉利塔北部（本段目标）/);
 assert.match(legend.textContent,/2 往马吉利塔东部/);
 assert.match(legend.textContent,/5 仓库管理员　6 瞬移能手　7 贝乐/);
 assert.match(legend.textContent,/8 合成工会罗伊　9 武器装备商人　10 光荣石碑　11 狄默亚　12 巴勒特/);
 assert.match(legend.textContent,/13 阿弗莱德　14 赫斯　15 合成能手　16 兵斌　17 凯利克　18 体验道具/);
 assert.match(legend.textContent,/18 体验道具　19 莫纳斯　20 流氓兔 探险队（只看目的地）　21 坎布 探险队（只查入场券）　22 交易会合点　23 德比/);
 assert.match(legend.textContent,/23 德比　24 宠物兑换C（原级资格）　25 宠物兑换B（升降资格）/);
 assert.match(legend.textContent,/26 蓝祭祀（只看等级）/);
 assert.deepEqual(text.map(row=>row[0]),Array.from({length:26},(_,i)=>String(i+1)));
 assert.deepEqual(text[6].slice(1),[209.71875,176.5703125]);
 const initial=text.splice(0);
 checkBadges(initial);
 for(const [value,label] of [['warehouse','仓库管理员'],['teleporter','瞬移能手'],['barret-057','巴勒特'],['hess-057','赫斯'],['ditt-057','合成能手'],['guild-057','兵斌'],['meet-057','交易会合点'],['debi-057','德比'],['kelly-057','凯利克'],['trial-057','体验道具'],['kambu-057','坎布 探险队（只查入场券）'],['expedition-057','流氓兔 探险队（只看目的地）'],['161','往马吉利塔东部']]){
  selector.value=value;active.paint(current);
  assert.ok(legend.textContent.includes(label+'（本段目标）'));
  assert.deepEqual(text.splice(0),initial);
 }
 selector.value='guild';active.paint(current);
 assert.match(legend.textContent,/贝乐（本段目标）/);assert.deepEqual(text,initial);
 for(const key of ['111','barret-183','barret-184','saruni']){
  selector.value=key;active.paint(current);assert.doesNotMatch(legend.textContent,/本段目标/);
 }
 active.clear();assert.equal(legend.textContent,'● 自己');blank();
}
console.log('Minimap: native terrain/boundary projection, authoritative motion, folded cache, epoch/world/map isolation, cleared accessibility text, invalid resources and destroy passed; no commands or keys.');
// 1707 minimap projection is independent of frame width and map-tile scaling.
{
 const listeners={},surface=nodes['minimap-canvas'],tip=nodes['minimap-tip']={};
 surface.width=560;
 surface.addEventListener=(key,fn)=>listeners[key]=fn;
 surface.removeEventListener=(key,fn)=>{assert.equal(fn,listeners[key]);delete listeners[key]};
 surface.getBoundingClientRect=()=>({left:25,top:12,width:420,height:210});
 const hover=(x,y)=>listeners.pointermove({clientX:25+x*1.5,clientY:12+y*1.5});
 window.Image=class{constructor(){this.complete=false;this.naturalWidth=280;this.naturalHeight=280}};
 window.MINIMAPS={width:280,height:280,maps:{
  '057':{y:0,hints:[[162,61,178,77,'道具制造者'],[160,59,176,75,'合成助手']]},
  '111':{y:140,hints:[[174,37,191,54,'纯白海岸方向']]}
 }};
 const ui=new window.MinimapUI(),data={...map,width:256,height:256};
 const active={...frame,data,player:actor(101,85)};
 const calls=contexts[0].calls,marks=()=>calls.filter(c=>c[0]==='fillRect');
 ui.sync(state,3);ui.paint(active);blank();
 // A late image cannot paint a previous map, even when position is unchanged.
 ui.sync({...state,map:'111',epoch:8,world:world2},4);
 ui.atlas.complete=true;ui.paint(active);blank();
 ui.paint({...next,data:{...data,map:'111',label:'布迈'}});
 assert.deepEqual(calls.filter(c=>c[0]==='drawImage').at(-1).slice(2),[0,140,280,140,0,0,560,280]);
 hover(181,43);assert.match(tip.textContent,/纯白海岸方向/);
 const nativeLabels=[];
 contexts[0].ctx.fillText=(...args)=>nativeLabels.push(args);
 ui.sync(state,3);assert.equal(tip.textContent,'');ui.paint(active);
 checkBadges(nativeLabels);
 assert.deepEqual(nativeLabels[6],['7',240,180.5]);
 for(const [x,y] of [[234,124],[244,118]]){
  assert.ok(calls.some(c=>c[0]==='moveTo'&&c[1]===x&&c[2]===y));
  assert.ok(nativeLabels.every(([,a,b])=>Math.hypot(x-a,y+.5-b)>11));
 }
 // Grid (101,85) => world (5984,-240) => native (101,64), with negative Y truncated toward zero.
 assert.deepEqual(marks().at(-1).slice(1),[196,122,14,14]);
 hover(165,73);assert.match(tip.textContent,/道具制造者/);
 hover(162,73);assert.match(tip.textContent,/合成助手/);
 for(const point of [[162,75],[178,73],[164,59],[165,77],[160,73]]){
  hover(...point);assert.equal(tip.textContent,'悬停查看原版地点提示');
 }
 for(const event of ['pointerleave','pointercancel']){
  hover(165,73);listeners[event]();assert.equal(tip.textContent,'悬停查看原版地点提示');
 }
 const before=marks().length;
 world.pets={'0:0':{storage:0,hp:59,generation:2}};
 active.pets=[{...actor(111,90),serverSlot:1,generation:1}];
 ui.paint(active);assert.equal(marks().length,before);
 active.pets[0].generation=2;ui.paint(active);assert.equal(marks().length,before+4);
 assert.deepEqual(marks().at(-3).slice(-2),[10,10]);
 assert.match(nodes['minimap-legend'].textContent,/出战宠物/);
 active.pets[0].pos.x+=120;ui.paint(active);assert.equal(marks().length,before+8);
 world.pets={};ui.paint(active);assert.equal(marks().length,before+10);
 assert.doesNotMatch(nodes['minimap-legend'].textContent,/出战宠物/);
 hover(165,73);nodes['minimap-panel'].hidden=true;ui.paint(active);assert.equal(tip.textContent,'');
 nodes['minimap-panel'].hidden=false;ui.paint(active);
 hover(165,73);ui.paint({...active,ready:false});blank();assert.equal(tip.textContent,'');
 ui.sync(state,3);ui.atlas.naturalWidth=279;ui.paint(active);blank();
 ui.destroy();assert.deepEqual(listeners,{});
}
console.log('Minimap: original atlas, scaled strict ordered hints, authoritative pet generations and session cleanup passed.');

// The remake provides exits per entry. Its atlas, labels and selected route
// must not be taken from the legacy daily itinerary or survive a new sync.
{
 const ui=new window.MinimapUI(),legend=nodes['minimap-legend'];
 const exit={x:110,y:118,to:'003',label:'重制版出口'};
 const routes={markers:()=>[exit],edge:(_,to)=>to===exit.to?exit:null};
 window.REMAKE_FRONTIER={width:280,height:280,maps:{'072':{y:0,hints:[]}}};
 const data={...map,width:256,height:256},active={...frame,data,player:actor(101,85)};
 const other={...active,data:{...data,map:'072'},destination:'003',generation:4};
 ui.sync({...state,map:'072',routes},4);
 ui.paint(other);
 assert.equal(ui.atlas.src,'remake-frontier.png');
 ui.atlas.complete=true;ui.paint(other);
 assert.match(legend.textContent,/往重制版出口（本段目标）/);
 ui.paint({...other,destination:'160'});
 assert.doesNotMatch(legend.textContent,/本段目标/);
 ui.sync(state,3);ui.paint(active);
 assert.equal(ui.atlas.src,'minimap/atlas.png');
 ui.atlas.complete=true;ui.paint({...active,destination:'003'});
 assert.match(legend.textContent,/往马吉利塔北部（本段目标）/);
 assert.doesNotMatch(legend.textContent,/重制版出口/);
 ui.destroy();
 delete window.REMAKE_FRONTIER;
}

// Exercise every registered route without requiring the optional image pack.
// On 067 a displaced service previously lost its upper rim to the HUD clip.
{
 const ui=new window.MinimapUI(),labels=[];
 ui.ctx.fillText=(...args)=>labels.push(args);
 for(let id=0;id<256;id++){
  const map=String(id).padStart(3,'0'),count=window.DailyRoute.markers(map).length;
  if(!count)continue;
  const data={map,width:256,height:256};
  ui.terrain=ui.nativeTerrain(data,ground,{});
  ui.paintMarkers(data,'',false);
  checkBadges(labels,count);
  for(const [number,x,y] of labels){
   const distance=(280-Math.abs(x-280)-2*Math.abs(y-.5-140))/Math.sqrt(5);
   assert.ok(distance>=11,`map ${map} marker ${number} crosses the diamond clip`);
  }
  labels.length=0;
 }
 ui.destroy();
}

// On 057 a valid spawn can acquire the NPC collision bit after the first frame.
{
 const ui=new window.MinimapUI(),data={...map,width:256,height:256};
 const position=nodes['minimap-position'],flags=new Uint8Array(65536);
 const projection={map:'057',status:'active',epoch:7,entry_generation:4,width:256,height:256,revision:9};
 const motion={slot:0,position_valid:true,target:[158,104]};
 const f={...frame,data,player:actor(158,104),motion,collision:{projection,flags}};
 ui.sync({...state,entry_generation:4},3);
 ui.paint(f);ui.atlas.complete=true;
 const point='坐标：(158, 104)';
 ui.paint(f);assert.equal(position.textContent,point);
 flags[158*256+104]=7;
 const status=nodes['minimap-status'];
 ui.paint(f);assert.equal(position.textContent,point);assert.equal(status.textContent,'此格受阻');
 assert.match(nodes['minimap-canvas'].attrs['aria-label'],/此格受阻/);
 const paints=contexts[0].calls.length;
 ui.paint(f);assert.equal(contexts[0].calls.length,paints);
 for(const change of [{map:'059'},{epoch:6},{entry_generation:3},{status:'unavailable'},{height:255}]){
  ui.paint({...f,collision:{projection:{...projection,...change},flags}});
  assert.equal(status.textContent,'');
  ui.paint(f);assert.match(status.textContent,/此格受阻/);
 }
 for(const change of [{slot:1},{position_valid:false},{position_requires_resync:true},{target:[155,103]}]){
  ui.paint({...f,motion:{...motion,...change}});assert.equal(status.textContent,'');
 }
 flags[158*256+104]=2;ui.paint(f);assert.equal(status.textContent,'');
 flags[158*256+104]=1;ui.paint(f);assert.match(status.textContent,/此格受阻/);
 flags[158*256+104]=0;ui.paint(f);assert.equal(status.textContent,'');
 assert.doesNotMatch(nodes['minimap-canvas'].attrs['aria-label'],/受阻/);
 ui.destroy();
}

// The remake replaces the world object on every event. Only the local visible
// team shares positions with its scene actors, never peer pets or old entries.
{
 const ui=new window.MinimapUI(),legend=nodes['minimap-legend'],surface=nodes['minimap-canvas'];
 const data={...map,width:256,height:256},player=actor(101,85);
 const routes={markers:()=>[],edge:()=>null};
 const pets=[0,1,2].map(slot=>({id:'own'+slot,kind:11,hp:20,slot}));
 const peers=[{...pets[0],id:'peer'}];
 const actors=new Map([...pets,...peers].map(row=>[row.id,{row:{...row,mine:row.id!=='peer'},pos:player.pos}]));
 const own={map:'057',player:{id:'7'},pets};
 const view={...state,source:'remake',world:own,entry_generation:9,routes};
 const current={...frame,world:own,player,data,pets:actors,entry_generation:9};
 const draw=()=>ui.paint(current);
 ui.sync(view,3);draw();ui.atlas.complete=true;
 const n=arcs().length;draw();
 assert.equal(arcs().length-n,3,'one colored arc for each living pet, including all three on the owner');
 assert.match(legend.textContent,/出战宠物.*1.*2.*3/);
 assert.match(surface.attrs['aria-label'],/出战宠物.*1.*2.*3/);
 const terrain=ui.terrain;
 const next={...own,pets:[pets[1],{...pets[2],hp:0}]};
 ui.sync({...view,world:next},3);
 current.world=next;draw();
 assert.equal(ui.terrain,terrain);
 assert.match(legend.textContent,/出战宠物.*2/);
 assert.doesNotMatch(legend.textContent,/1|3/);
 actors.get('own1').row.slot=0;draw();assert.doesNotMatch(legend.textContent,/出战宠物/);
 actors.get('own1').row.slot=1;draw();assert.match(legend.textContent,/出战宠物/);
 ui.sync({...view,world:next,entry_generation:10},3);draw();blank();
 current.entry_generation=10;draw();assert.match(legend.textContent,/出战宠物/);
 current.world={...next,pets:[]};ui.sync({...view,world:current.world,entry_generation:10},3);draw();
 assert.doesNotMatch(surface.attrs['aria-label'],/出战宠物/);
 assert.doesNotMatch(legend.textContent,/出战宠物/);
 ui.destroy();
}
