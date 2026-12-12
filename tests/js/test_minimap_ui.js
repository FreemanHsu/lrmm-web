'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const navigation=require('../../web/navigation.js');
const contexts=[];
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
nodes['minimap-panel'].hidden=true;ui.paint({...frame,player:actor(2,0)});nodes['minimap-panel'].hidden=false;ui.paint({...frame,player:actor(2,0)});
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
 window.MAP_WORLDS={'003':{label:'马吉利塔北部'}};
 const selector=nodes['daily-destination']={value:'tree'},legend=nodes['minimap-legend'];
 legend.replaceChildren=function(...rows){this.textContent=rows.map(row=>row.textContent).join('')};
 document.createElement=tag=>tag==='canvas'?canvas():{style:{}};
 const text=[];contexts[0].ctx.fillText=(...args)=>text.push(args);
 const active=new window.MinimapUI(),data={...map,width:256,height:256,ground:Array(16384).fill(0)};
 const current={...frame,data,player:actor(101,85)};
 active.sync(state,3);active.paint(current);
 assert.match(legend.textContent,/往马吉利塔北部（本段目标）/);assert.equal(text.length,4);
 assert.deepEqual(text[3].slice(1),[209.71875,176.5703125]);
 selector.value='guild';active.paint(current);
 assert.match(legend.textContent,/贝乐（本段目标）/);assert.equal(text.length,8);
 selector.value='111';active.paint(current);assert.doesNotMatch(legend.textContent,/本段目标/);
 active.clear();assert.equal(legend.textContent,'● 自己');blank();
}
console.log('Minimap: native terrain/boundary projection, authoritative motion, folded cache, epoch/world/map isolation, cleared accessibility text, invalid resources and destroy passed; no commands or keys.');
