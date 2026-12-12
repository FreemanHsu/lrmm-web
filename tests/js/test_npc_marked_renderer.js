'use strict';
const assert=require('node:assert/strict'),R=require('../../web/npc-marked-renderer.js');
function actor(){
 return {schema_version:1,profile:R.PROFILE,resource:1348,source:'np618',key:'npc:1348',directions:1,placement_offset:[0,0],
 clips:{'0:0':{duration:1500,ina_steps:30,loop_delay_ms:0,steps:Array.from({length:30},(_,i)=>({texture:i,ms:50,ina_step:i}))}},
 textures:Array.from({length:30},()=>({dx:-1,dy:-1,w:3,h:2,pixels:[[0,0,29,0],[2,0,6,0x4210],[1,1,15,0]]}))};
}
function canvas(w,h,bg){
 const data=new Uint8ClampedArray(w*h*4);for(let i=0;i<data.length;i+=4)data.set(bg,i);
 return {canvas:{width:w,height:h},data,reads:0,writes:0,globalAlpha:.1,
 getImageData(x,y,width,height){this.reads++;const result=new Uint8ClampedArray(width*height*4);
  for(let row=0;row<height;row++)for(let col=0;col<width;col++)result.set(data.subarray(((row+y)*w+col+x)*4,((row+y)*w+col+x)*4+4),(row*width+col)*4);
  return {width,height,data:result}},
 putImageData(im,x,y){this.writes++;for(let row=0;row<im.height;row++)for(let col=0;col<im.width;col++)data.set(im.data.subarray((row*im.width+col)*4,(row*im.width+col)*4+4),((row+y)*w+col+x)*4)}};
}
function expected(source,keep,rgb){
 // Independent arithmetic in destination/source channel arrays, no production blend.
 const converted=((rgb[0]>>3)<<11)|((rgb[1]>>2)<<5)|(rgb[2]>>3);
 const channels=[[10,11],[5,6],[0,0]].map(([s,d])=>((source>>s)&31)+Math.trunc(((converted>>d)&31)*keep/30));
 const out=channels[0]*2048+channels[1]*64+channels[2],r=(out>>11)&31,g=(out>>5)&63,b=out&31;
 return [(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),rgb[3]];
}
{
 const a=actor(),ctx=canvas(5,4,[255,255,255,255]);assert.equal(R.validateActor(a),true);
 assert.equal(R.draw(ctx,a,0,{x:2,y:2},{x:0,y:0}),true);
 assert.deepEqual([...ctx.data.slice((1*5+1)*4,(1*5+1)*4+4)],expected(0,29,[255,255,255,255]));
 assert.deepEqual([...ctx.data.slice((1*5+2)*4,(1*5+2)*4+4)],[255,255,255,255]); // skipped, not black/alpha
 assert.deepEqual([...ctx.data.slice((1*5+3)*4,(1*5+3)*4+4)],expected(0x4210,6,[255,255,255,255]));
 assert.equal(ctx.globalAlpha,.1);assert.equal(ctx.writes,1);
 assert.equal(R.draw(ctx,a,0,{x:-100,y:0},{x:0,y:0}),true);assert.equal(ctx.reads,1);
 assert.equal(R.draw(ctx,a,-1,{x:0,y:0},{x:0,y:0}),false);
 assert.equal(R.draw(ctx,a,0,{x:NaN,y:0},{x:0,y:0}),false);
 const clipped=canvas(2,1,[10,20,30,255]);assert.equal(R.draw(clipped,a,0,{x:0,y:1},{x:0,y:0}),true);
 assert.deepEqual([...clipped.data.slice(0,4)],[10,20,30,255]);
 assert.deepEqual([...clipped.data.slice(4,8)],expected(0x4210,6,[10,20,30,255]));
}
for(const mutate of [a=>a.profile='es017-rgb565-v1',a=>a.resource=618,a=>a.atlas='fake.png',a=>a.placement_offset=[0,-7],
 a=>a.clips['0:0'].steps[0].ms=25,a=>a.textures[0].pixels[0][2]=30,a=>a.textures[0].pixels[0][3]=32767,
 a=>a.textures[0].pixels[1][0]=3,a=>a.textures[0].pixels.reverse(),a=>a.textures[0].pixels.push([0,1,6,0])]){
 const a=actor();mutate(a);assert.throws(()=>R.validateActor(a));assert.equal(R.draw(canvas(3,2,[0,0,0,255]),a,0,{x:0,y:0},{x:0,y:0}),false);
}
if(process.argv[2]){
 const actors=require(require('node:path').resolve(process.argv[2]));assert.deepEqual(Object.keys(actors),['npc:1348','npc:1420']);
 let writes=0;
 for(const a of Object.values(actors)){
  R.validateActor(a);
  for(let i=0;i<30;i++)for(const bg of [[0,0,0,255],[255,255,255,255],[37,181,109,255]]){
   const t=a.textures[i],ctx=canvas(t.w,t.h,bg),oracle=new Uint8ClampedArray(ctx.data);
   for(const [x,y,k,c] of t.pixels)oracle.set(expected(c,k,bg),(y*t.w+x)*4);
   assert.equal(R.draw(ctx,a,i,{x:-t.dx,y:-t.dy},{x:0,y:0}),true);
   assert.deepEqual(ctx.data,oracle);writes+=t.pixels.length;
  }
 }
 console.log(`T706 actual 60 frames × 3 backgrounds: ${writes} source writes; all gaps, anchors and RGB565 bytes exact (mock canvas).`);
}
console.log('T706 marked NPC renderer: strict profile, recorded black, skip, clipping, body anchor, no global alpha: PASS (mock canvas).');

// Exercise the production dispatcher with a delayed local script, without a DOM,
// actual HTTP, or game connection. Synthetic frames reuse the strict profile.
function lazyFixture(){
 const fs=require('node:fs'),vm=require('node:vm'),scripts=[],labels=[];
 const document={createElement(tag){assert.equal(tag,'script');return {remove(){this.removed=true}}},head:{append(s){scripts.push(s)}}};
 const scope={document,window:{},performance:{now:()=>0},GAMEPLAY_ASSETS:{}};
 vm.createContext(scope);
 for(const file of ['npc-marked-renderer','gameplay-ui'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),scope);
 const ui=Object.create(scope.window.GameplayUI.prototype),remoteActors=new Map();
 const ctx={...canvas(3,2,[0,0,0,255]),beginPath(){},arc(){},fill(){},strokeText(s){labels.push(s)},fillText(){}};
 Object.assign(ui,{actorAssets:{},images:{},markedNpcAssets:{},attacks:new Map(),pos:()=>({x:1,y:1}),ctx,v:{remoteActors,camera:{x:0,y:0}}});
 const draw=resource=>ui.drawEntity({key:'5:1',kind:5,id:1,resource,status:0,direction:0});
 const pair={'npc:1348':actor(),'npc:1420':{...actor(),resource:1420,source:'np620',key:'npc:1420'}};
 return {ui,draw,pair,scripts,labels,root:scope.window,renderer:scope.window.NpcMarkedRenderer};
}
(async()=>{
 for(const first of [1348,1420]){
  const f=lazyFixture();
  for(const [id,kind] of [[1348,4],[1420,1],[383,5],['1348',5],[618,5]])assert.equal(f.ui.sprite(id,{},0,'x',kind),false);
  assert.equal(f.scripts.length,0);
  f.ui.pos=()=>({x:1,y:1100});f.draw(first);
  assert.equal(f.scripts.length,1,'first tall body can be visible with feet below the normal threshold');
  f.ui.pos=()=>({x:1,y:1});f.draw(1348);f.draw(1420);
  assert.match(f.labels.at(-1),/临时标记/);
  const script=f.scripts[0],promise=f.renderer.load();
  assert.equal(f.scripts.length,1);assert.equal(script.src,'npc-marked-assets.js');
  assert.equal(script.async,true);assert.equal(promise,f.renderer.load());
  f.root.NPC_MARKED_ASSETS=f.pair;script.onload();await f.ui.markedNpcLoading;
  assert.equal(script.removed,true);assert.equal(f.renderer.assets,f.pair);
  assert.equal(f.ui.sprite(first,{pos:{x:1,y:1}},0,'5:1',5),true);
  assert.equal(f.ui.ctx.writes,1,'loaded actor draws synchronously');
 }
 for(const fault of ['missing','incomplete','mismatch','bad pixel']){
  const f=lazyFixture();f.draw(1348);const script=f.scripts[0];
  if(fault==='missing')script.onerror();
  else{
   if(fault==='incomplete')delete f.pair['npc:1420'];
   if(fault==='mismatch')f.pair['npc:1420']=f.pair['npc:1348'];
   if(fault==='bad pixel')f.pair['npc:1420'].textures[29].pixels[0][2]=31;
   f.root.NPC_MARKED_ASSETS=f.pair;script.onload();
  }
  await f.ui.markedNpcLoading;assert.equal(f.renderer.assets,null);assert.equal(script.removed,true);
  for(let i=0;i<40;i++)f.draw(i%2?1348:1420);
  assert.equal(f.scripts.length,1);assert.equal(f.ui.ctx.writes,0);
  assert.match(f.labels.at(-1),/临时标记/);
 }
 console.log('Marked NPC loading: strict namespace, high-foot trigger, one request, validation, synchronous rendering and stable fallback passed.');
})().catch(error=>{console.error(error);process.exitCode=1});
