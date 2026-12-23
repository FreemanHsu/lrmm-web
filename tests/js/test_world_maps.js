'use strict';
// Offline projection and asset checks only. No browser, service or game identity.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {existsSync,readFileSync}=require('node:fs');
const {resolve}=require('node:path');
const {createHash}=require('node:crypto');
const web=file=>resolve(__dirname,'../../web',file.startsWith('src/')?'':'assets',file);
const {zones}=require('../../server/internal/maps/atlas.json');
const {exitRoutes,legDestination}=require(web('src/world/view.js'));
const navigation=require(web('src/world/navigation.js'));
const skip=existsSync(web('maps/001/world-data.js'))?false:'requires isolated v0.10 web cache';
test('81 released maps, 245 asset pins, 106 exit markers and landings, minimap atlas and BGM', {skip},()=>{
 const ctx={};
 for(const fn of ['fillText','fillRect','clearRect','drawImage','arc','beginPath','moveTo','lineTo','stroke','fill'])ctx[fn]=()=>{};
 const nodes={};
 const document={getElementById:id=>nodes[id]??={
  width:560,height:280,getContext:()=>ctx,setAttribute(){},addEventListener(){},
  replaceChildren(...items){this.items=items;this.textContent=items.map(i=>i.textContent).join('')}
 },createElement:()=>({style:{}})};
 class Image {
  set src(file){
   const png=readFileSync(web(file));
   this.naturalWidth=png.readUInt32BE(16);this.naturalHeight=png.readUInt32BE(20);
   this.complete=true;this.file=file;
  }
 }
 global.window={document,WorldNavigation:navigation,Image};
 for(const file of ['src/world/objects','minimap/maps','src/ui/minimap','map-bgm/map-bgm-assets',
                    'src/world/frontier','remake-frontier','src/ui/music'])require(web(file+'.js'));
 const mini=new window.MinimapUI(),music=new window.MapBGMUI({storage:null,source:'remake'});
 const names=new Map(Object.entries(zones).map(([id,z])=>[id,z.label]));
 const nav=new Map();
 let entry=0,assets=0,gates=0;
 assert.equal(names.size,81);
 for(const [id,z] of Object.entries(zones)){
  const bits=Buffer.from(z.ground,'base64');
  const flags=Uint8Array.from({length:65536},(_,i)=>bits[i>>3]&(1<<(i%8))?0:7);
  // Atlas.Walkable adds the trigger cells to the ground bits before
  // publishing movement.bin. Only the destination is a persistent cell.
  for(const gate of z.portals)for(const [x,y] of gate.cells){
   assert.equal(flags[x*256+y],7);flags[x*256+y]=0;
  }
  nav.set(id,new navigation.Navigation(256,256,flags));
 }
 for(const [map,z] of Object.entries(zones)){
  for(const [file,pin] of Object.entries(z.assets)){
   assert.equal(createHash('sha256').update(readFileSync(web(file))).digest('hex'),pin,file);
   assets++;
  }
  require(web((map==='057'?'':'maps/'+map+'/')+'world-data.js'));
  const data=window.MAP_WORLDS[map];
  window.MapObjectRenderer.validateWorld(data);
  assert.equal(data.map,map);
  assert.ok(z.assets[data.ground_atlas]&&z.assets[data.objects_atlas],map);
  const routes=exitRoutes(z.portals,names);
  const world={map,player:{map,id:'tester',type:0},maps:[{map}]};
  const view={world,map,routes,ready:true,connected:true,phase:'online',epoch:1,entry_generation:++entry,source:'remake'};
  music.sync(view,1);
  assert.equal(music.context?.track,z.bgm,'track '+map);
  mini.sync(view,1);
  const render=([x,y],destination)=>mini.paint({data,destination,world,liveMode:true,ready:true,generation:1,
   epoch:1,entry_generation:entry,player:{cell:{x,y},pos:navigation.gridToWorld(x,y)}});
  render(z.stop?.cell||z.portals[0].exit,'');
  assert.equal(mini.canvas.hidden,false,map);
  assert.equal(mini.atlas.file,window.REMAKE_FRONTIER.maps[map]?'remake-frontier.png':'minimap/atlas.png',map);
  assert.ok(mini.terrain.native,map);
  assert.equal(mini.terrain.labels.points.length,z.portals.length,map);
  for(const [i,{to,exit,arrival}] of z.portals.entries()){
   const [x,y]=exit,[u,v]=arrival.cell;
   assert.ok(nav.get(map).walkable({x,y})&&nav.get(to).walkable({x:u,y:v}),map+' to '+to);
   assert.equal(arrival.map,to);
   assert.ok(zones[to].layers[arrival.layer].some(([a,b,c,d])=>a<=u&&u<=b&&c<=v&&v<=d));
   render(exit,legDestination({destination:to,target:exit},routes.markers(),''));
   const labels=mini.legend.items.filter(i=>i.textContent.includes('本段目标'));
   assert.equal(labels.length,1,map);
   assert.equal(labels[0].textContent.trim(),(i+1)+' 往'+names.get(to)+'（本段目标）',map);
   gates++;
  }
  delete window.MAP_WORLDS[map];
 }
 assert.deepEqual([entry,assets,gates],[81,245,106]);
});
