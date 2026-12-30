'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const npc=require('../../web/src/world/npcs.js');
const {hitAt}=require('../../web/src/gameplay/panel.js');
const {roster,lines}=require('../../web/src/gameplay/npc.js');
global.WorldNavigation=require('../../web/src/world/navigation.js');
require('../../web/src/world/scene.js');

function fixture(){
 const first={sx:0,sy:0,w:4,h:6,dx:-2,dy:-4};
 const second={...first,sx:4};
 const pack={version:1,maps:{'057':[[90,100,104],[57,97,104]],'003':[[963,28,176]]},
  people:{90:{name:'普通道具商人',sprite:44,pause:3000},57:{name:'特殊道具商人',sprite:2,pause:3000},
   963:{name:'新手引导',sprite:5,pause:3000}},
  clips:{44:{steps:[0,0,1,1],sheet:'npc-atlas.png'},2:{steps:[0],sheet:'npc-atlas.png'},
   5:{steps:[0],sheet:'npc-other.png'}},
  sheets:{'npc-atlas.png':{width:8,height:6,frames:[first,second]},'npc-other.png':{width:4,height:6,frames:[first]}}};
 const service={resource:90,key:'shop',cell:[100,104],name:'普通道具商人',sprite:44};
 return {first,second,pack,service};
}

test('service identity does not migrate to another shop or an actor on a different map',()=>{
 const {pack,service}=fixture();
 const [other,shop]=npc.people(pack,'057',[service]);
 assert.equal(shop.key,'shop');
 assert.equal(shop.pause,3000);
 assert.equal(other.key,'scenery:57');
 assert.deepEqual(npc.people(pack,'003',[]).map(r=>r.key),['scenery:963']);
 assert.equal(npc.people(pack,'057',[{...service,resource:0}]).length,2);
 assert.deepEqual(npc.people(pack,'112',[]),[]);
});

test('authoritative animation steps repeat, hold on frame zero and wrap without drift',()=>{
 const {pack,first,second}=fixture();
 const frame=ms=>npc.texture(pack,pack.people[90],ms);
 for(const ms of [-1,0,99,200,3199,3200])assert.equal(frame(ms),first);
 for(const ms of [100,199,3300])assert.equal(frame(ms),second);
 pack.people[90].pause=0;
 assert.equal(frame(300),second);
});

test('a map loads its own banks only and rejects a mismatched image',async()=>{
 const {pack}=fixture(),urls=[];
 const read=name=>{
  urls.push(name);
  const sheet=pack.sheets[name];
  return {naturalWidth:sheet.width,naturalHeight:sheet.height};
 };
 const town=await npc.load(pack,'057',read);
 assert.deepEqual(urls,['npc-atlas.png']);
 const field=await npc.load(pack,'003',read);
 assert.equal(field.images.size,2);
 assert.equal(town.images.size,1);
 await assert.rejects(npc.load(pack,'003',()=>({naturalWidth:8,naturalHeight:6})),/NPC atlas/);
});

test('a late town atlas cannot reintroduce town actors in the field',async()=>{
 const {pack}=fixture();
 let waiting,release;
 const started=new Promise(resolve=>{waiting=resolve});
 const pending=new Promise(resolve=>{release=resolve});
 const env={NPC_ASSETS:pack,WorldNPC:npc,WorldNavigation,MapObjectRenderer:{validateWorld(){}},
  MAP_WORLDS:{},performance:{now:()=>0},fetch:async()=>({ok:true,arrayBuffer:()=>new ArrayBuffer(65536)}),
  Image:class{
   decode(){
    const sheet=pack.sheets[this.src];
    if(!sheet)return Promise.resolve();
    this.naturalWidth=sheet.width;this.naturalHeight=sheet.height;
    if(this.src==='npc-atlas.png'&&waiting){waiting();waiting=null;return pending}
    return Promise.resolve();
   }
  },
  document:{createElement:()=>({remove(){}}),head:{append(script){
   const map=script.src.match(/^maps\/(\d+)\//)?.[1]||'057';
   env.MAP_WORLDS[map]={map,width:256,height:256,objects:[]};script.onload();
  }}}};
 vm.runInNewContext(fs.readFileSync('web/src/world/view.js','utf8'),env);
 const draws=[],view={canvas:{},self:{avatar:{current:true}},hud(){},movementHint(){},
  draw(){
   const layer=this.assets.npcs;
   layer.sync(this.state.world,{actors:()=>[]});
   draws.push(layer.actors.map(p=>p.key));
  }};
 function enter(map){
  view.state={world:{map}};view.token={};
  return env.RemakeWorld.prototype.load.call(view,view.token);
 }
 const town=enter('057');
 await started;
 await enter('003');
 release();await town;
 assert.equal(view.assets.npcs.map,'003');
 assert.deepEqual(draws,[['scenery:963']]);
 await enter('057');
 assert.deepEqual(draws[1],['scenery:90','scenery:57']);
});

test('an NPC at the arrival cell stays visible over the hero at equal depth',()=>{
 const {pack,service}=fixture(),order=[];
 const npcLayer=new npc.Layer(pack,'057',new Map([['npc-atlas.png',{}]]));
 const pos=WorldNavigation.gridToWorld(...service.cell);
 const self={pos,row:{name:'player',cell:service.cell},frame(){}};
 const canvas={width:48,height:48,style:{},dataset:{}};
 const ctx={canvas,beginPath(){},ellipse(){},fill(){},strokeText(){},fillText(){},
  drawImage(){order.push('npc')}};
 const view={ctx,canvas,camera:{x:pos.x-20,y:pos.y-30},self,actors:new Map([[1,self]]),
  state:{world:{game:{},motion:{}}},assets:{data:{objects:[]},npcs:npcLayer},
  game:{npcs:{actors:()=>[service]},queue(){},hits:[],pets:{},monsters:{},drawTags(){},
   drawHero(){order.push('hero')}},
  routes:{markers:()=>[]},minimap:{paint(){}},dest:{}};
 const env={WorldNavigation,WorldScene,requestAnimationFrame(){}};
 global.MapObjectRenderer={drawBase(){},draw(){}};
 vm.runInNewContext(fs.readFileSync('web/src/world/view.js','utf8'),env);
 env.RemakeWorld.prototype.draw.call(view,0);
 assert.deepEqual(order,['hero','npc']);
 assert.equal(view.game.hits[0].id,'shop');
});

test('overlapping sprites pick the front opaque pixel and let transparent pixels through',()=>{
 const {pack,first,second,service}=fixture();
 pack.maps['057']=[[57,99,105]];
 // The feet differ by 32 px in depth. Their two visual rectangles coincide.
 second.dy-=32;pack.clips[2].steps=[1];
 const layer=new npc.Layer(pack,'057',new Map([['npc-atlas.png',{}]]));
 const back=new Uint8Array(4*6*4),front=back.slice();
 back[3]=front[3]=back[7]=255;
 layer.cache.set(first,back);layer.cache.set(second,front);
 const pos=WorldNavigation.gridToWorld(...service.cell),camera={x:pos.x-20,y:pos.y-30};
 const canvas={width:48,height:48,style:{}},ctx={canvas,drawImage(){}};
 const game={hits:[],npcs:{actors:()=>[service]}};
 const view={ctx,canvas,game,camera,state:{world:{}}};
 global.MapObjectRenderer={drawBase(){},draw(){}};
 const frame=WorldScene.begin({ctx,camera,data:{objects:[]}});
 layer.queue(view,frame,0);frame.finish();
 assert.deepEqual(game.hits.map(h=>h.id),['shop','scenery:57']);
 assert.equal(hitAt(game.hits,{x:18,y:26}).id,'scenery:57');
 assert.equal(hitAt(game.hits,{x:19,y:26}).id,'shop');
 assert.equal(hitAt(game.hits,{x:20,y:26}),undefined);
});

test('the viewport label follows a real hover, then selection, and never a stale map key',()=>{
 const {pack,service}=fixture();
 const town=new npc.Layer(pack,'057'),field=new npc.Layer(pack,'003');
 const names=[],npcs={actors:w=>w.town?[service]:[],selected:'shop',identify:name=>names.push(name)};
 const view={game:{npcs,hit:()=>({action:'person',id:'scenery:57'})},canvas:{style:{}},pointer:{x:3,y:5}};
 town.sync({town:true},npcs);
 town.overlay(view);
 assert.equal(view.canvas.style.cursor,'pointer');
 view.press={moved:true};
 town.overlay(view);
 assert.equal(view.canvas.style.cursor,'');
 field.sync({},npcs);field.overlay(view);
 assert.deepEqual(names,['特殊道具商人','普通道具商人','']);
});

test('sprite hits use opaque pixels only, match draw depth and clear on culling',()=>{
 const {pack,first,service}=fixture(),calls=[];
 const layer=new npc.Layer(pack,'057',new Map([['npc-atlas.png',{}]]));
 const pixels=new Uint8Array(4*6*4);
 pixels[(2*4+1)*4+3]=255;
 layer.cache.set(first,pixels);
 const game={hits:[],npcs:{actors:()=>[service]}};
 const pos=WorldNavigation.gridToWorld(100,104);
 const view={game,state:{world:{}},camera:{x:pos.x-20,y:pos.y-30},
  ctx:{canvas:{width:48,height:48},drawImage:(...args)=>calls.push(args)}};
 const frame={queue:[],covered:()=>false};
 layer.queue(view,frame,60);
 assert.equal(frame.queue.length,1);
 assert.equal(frame.queue[0].y,pos.y);
 assert.equal(game.hits.length,0);
 frame.queue[0].draw();
 assert.deepEqual(calls[0].slice(-4),[18,26,4,6]);
 const hit=game.hits[0];
 assert.equal(hit.action,'person');
 assert.equal(hit.id,'shop');
 assert.equal(hit.person.resource,90);
 assert.ok(hit.contains({x:19.2,y:28}));
 assert.ok(!hit.contains({x:18,y:28}));
 assert.ok(!hit.contains({x:22,y:27}));
 frame.covered=()=>true;
 assert.ok(!hit.contains({x:19.2,y:28}));
 view.camera.x+=500;frame.queue=[];
 layer.queue(view,frame,300);
 assert.equal(frame.queue.length,0);
});

test('foreground or opaque later objects block clicks while transparent or faded pixels pass',()=>{
 const t={dx:0,dy:-20,w:20,h:24};
 const o={id:1,y:40,x:10,texture:0,category:0,visible:true};
 const sample=(depth=30,opaque=true)=>{
  const ctx={canvas:{width:64,height:64}},player={pos:{x:20,y:30}};
  const frame=WorldScene.begin({ctx,data:{objects:[o],textures:[t]},player,camera:{x:0,y:0}});
  return frame.covered({x:18,y:27},depth,(_,f,u,v)=>opaque&&f===t&&u===8&&v===7);
 };
 global.MapObjectRenderer={drawBase(){},draw(){}};
 assert.equal(sample(),true);
 assert.equal(sample(45),false);
 assert.equal(sample(30,false),false);
 o.fade_enabled=true;assert.equal(sample(),false);
 o.fade_enabled=false;o.category=1;assert.equal(sample(45),true);
});

test('marked NPC lights retain the destination-dependent blend at the clipped edge',()=>{
 const window={};
 vm.runInNewContext(fs.readFileSync('web/src/world/effects.js','utf8'),{window});
 global.blendEffectRGB565=window.blendEffectRGB565;
 const result=Uint8ClampedArray.from([255,255,255,255,98,72,51,255]);
 const ctx={canvas:{width:2,height:1},getImageData:()=>({data:result}),putImageData(){}};
 npc.light(ctx,[0,0,0,0,15,0,1,255,0,0,0,0],{w:3,h:1},-1,0);
 assert.deepEqual([...result],[123,121,132,255,98,72,51,255]);
});

const file='web/assets/npc-assets.js';
test('every published service has one menu and its map loads all required sheets',
 {skip:!fs.existsSync(file)&&'requires generated NPC assets'},async()=>{
 const {zones}=require('../../server/internal/maps/atlas.json'),window={};
 vm.runInNewContext(fs.readFileSync(file,'utf8'),{window});
 const pack=window.NPC_ASSETS;
 const {catalog,rows,legacy,onMap}=require('./npc_publication.js').published(pack);
 const sheets=new Map();
 for(const name of Object.keys(pack.sheets)){
  const png=fs.readFileSync('web/assets/'+name);
  assert.equal(png.subarray(1,4).toString(),'PNG',name);
  assert.equal(png.subarray(12,16).toString(),'IHDR',name);
  sheets.set(name,{naturalWidth:png.readUInt32BE(16),naturalHeight:png.readUInt32BE(20)});
 }
 const loaded=new Set();
 for(const [map,zone] of Object.entries(zones)){
  const economy={},targets=[];
  for(const [id,[name,city,cell]] of Object.entries(catalog.market.npcs)){
   if(city!==map)continue;
   const key=id==='84'?'storage':'shop';
   economy[key]={name,map,cell};targets.push(key);
  }
  if(map==='057')targets.push('pet','assistant');
  if(zone.stop)targets.push('travel');
  for(const q of legacy)if(q.map===map)targets.push('quest:'+q.id);
  const world={map,travel:zone.stop,game:{quests:{rows:legacy},economy}};
  const layer=await npc.load(pack,map,name=>{
   assert.ok(sheets.has(name),map+' '+name);
   loaded.add(name);
   return sheets.get(name);
  });
  layer.sync(world,{actors:roster});
  const menus=[],resources=[];
  for(const actor of layer.actors){
   assert.ok(layer.images.has(pack.clips[actor.sprite].sheet),map+' '+actor.key);
   if(actor.resource)resources.push(actor.resource);
   menus.push(...new Set(lines(actor,world).map(option=>option.key)));
  }
  assert.deepEqual(menus.sort(),targets.sort(),map);
  assert.deepEqual(resources.sort(),Array.from(pack.maps[map]||[],row=>row[0]).sort(),map);
  if(['057','003'].includes(map))assert.equal(layer.images.size,1);
  const story=onMap(map),p=catalog.passages[map],passage=p&&{...p,target:'passage:'+p.id};
  const current={...world,game:{quests:{rows},economy,story,passage}};
  const expected=[...targets,...catalog.town.filter(n=>n.map===map).map(n=>n.target),...story.map(s=>s.key)];
  if(passage)expected.push(passage.target);
  layer.sync(current,{actors:w=>roster(w,pack)});
  const all=[];
  for(const actor of layer.actors){
   assert.ok(layer.images.has(pack.clips[actor.sprite].sheet),map+' '+actor.key);
   all.push(...new Set(lines(actor,current).map(option=>option.key)));
  }
  assert.deepEqual(all.sort(),expected.sort(),map);
  assert.deepEqual(layer.actors.filter(p=>p.resource).map(p=>p.resource).sort(),
   Array.from(pack.maps[map]||[],row=>row[0]).sort(),map);
 }
 assert.deepEqual([...loaded].sort(),[...sheets.keys()].sort());
});

test('licensed NPC assets cover the published index with valid clips and tile anchors',
 {skip:!fs.existsSync(file)&&'requires generated NPC assets'},()=>{
 const window={};
 vm.runInNewContext(fs.readFileSync(file,'utf8'),{window});
 const pack=window.NPC_ASSETS;
 assert.equal(JSON.stringify(pack.maps),JSON.stringify(require('../../tools/npc-placements.json')));
 assert.equal(pack.people[84].sprite,4);
 assert.equal(pack.people[28].sprite,3);
 assert.equal(pack.people[90].sprite,44);
 assert.equal(pack.people[210].sprite,5);
 assert.equal(pack.people[250].sprite,24);
 assert.equal(pack.clips[44].steps.length,23);
 assert.equal(pack.clips[4].steps.length,16);
 assert.equal(npc.texture(pack,pack.people[84],0).dy,-89);
 for(const [id,p] of Object.entries(pack.people)){
  const clip=pack.clips[p.sprite],s=pack.sheets[clip.sheet];
  assert.equal(clip.marked,id==='1348'||id==='1420');
  assert.ok(clip.steps.length>0);
  for(const index of clip.steps){
   const t=s.frames[index];
   assert.ok(t.sx>=0&&t.sy>=0&&t.w>0&&t.h>0&&t.sx+t.w<=s.width&&t.sy+t.h<=s.height);
  }
 }
});
