const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};for(const name of ['src/world/effects','src/world/objects'])vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/'+name+'.js','utf8'));
const R=window.MapObjectRenderer;
{
 // Opaque world, nonzero atlas origin and a crop on the top and left.
 const data=new Uint8ClampedArray([1,2,3,255,255,0,9,255,17,8,2,255]);
 const src=new Uint8ClampedArray(32);
 src.set([255,127,0,255,0,255,128,128,19,30,41,0],20);
 const frame={source:'ob063.an',dx:0,dy:0,sx:8,sy:10,w:4,h:2};
 const sprite={x:0,y:0,fade_enabled:true,speed:0};
 let copies=0,reads=0;
 const cache={
  drawImage(atlas,...coords){assert.deepEqual(coords,[8,10,4,2,0,0,4,2]);copies++},
  getImageData(){return {data:src}}
 };
 const ctx={
  canvas:{width:3,height:1,ownerDocument:{createElement(){return {getContext:()=>cache}}}},
  getImageData(...args){assert.deepEqual(args,[0,0,3,1]);reads++;return {data}},
  putImageData(region,x,y){assert.equal(region.data,data);assert.equal(x+y,0)}
 };
 const atlas={};
 const paint=(source,offset)=>R.draw(ctx,source,sprite,frame,offset,128/255);
 paint(atlas,{x:1,y:1});
 assert.deepEqual([...data],[128,65,1,255,191,64,39,255,17,8,2,255]);
 paint(atlas,{x:1,y:1});
 assert.equal(data[0],192);
 assert.equal(copies,1);
 paint({}, {x:1,y:1});
 assert.equal(copies,2);
 paint({}, {x:4,y:1});
 assert.equal(copies,2);
 assert.equal(reads,3);
 let motion;
 ctx.drawImage=(image,...coords)=>{motion=[ctx.globalAlpha,image,...coords]};
 R.draw(ctx,atlas,{...sprite,speed:1},frame,{x:0,y:0},128/255);
 assert.deepEqual(motion,[128/255,atlas,8,10,4,2,0,0,4,2]);
 R.draw(ctx,atlas,sprite,{...frame,source:'ob010.an'}, {x:1,y:1},128/255);
 assert.deepEqual(motion,[128/255,atlas,8,10,4,2,-1,-1,4,2]);
 assert.equal(ctx.globalAlpha,1);
 assert.equal(reads,3);
}
const t={render_kind:'marked-rgb565-v1',dx:0,dy:0,w:3,h:1,mirror:false,sparse_frame:{records:2,payload_bytes:20,pixels:[[0,0,28,0x21],[1,0,29,0]]}};
const obj={x:0,y:0,texture:0,fade_enabled:false};
R.validateWorld({textures:[t],objects:[obj]});
for(const changed of [{...t,render_kind:'unknown'},{...t,mirror:true},{...t,w:0},{...t,sparse_frame:{...t.sparse_frame,pixels:[[3,0,0,0]]}},{...t,sparse_frame:{...t.sparse_frame,pixels:[[0,0,29,32767]]}}])assert.throws(()=>R.validateWorld({textures:[changed],objects:[obj]}));
assert.throws(()=>R.validateWorld({textures:[t],objects:[{...obj,fade_enabled:true}]}));
let output,read;
const ctx={canvas:{width:3,height:1},getImageData:(x,y,w,h)=>(read=[x,y,w,h],{width:w,height:h,data:new Uint8ClampedArray(w*h*4).fill(255)}),putImageData:r=>output=[...r.data]};
R.draw(ctx,null,obj,t,{x:0,y:0},1);
assert.deepEqual(output,[231,235,239,255,239,235,239,255,255,255,255,255]);
R.draw(ctx,null,obj,t,{x:1,y:0},1);assert.deepEqual(read,[0,0,2,1]);assert.deepEqual(output,[239,235,239,255,255,255,255,255]);
let calls=0;const noCalls={canvas:{width:3,height:1},getImageData:()=>{calls++;throw Error('unexpected')}};
R.draw(noCalls,null,obj,{...t,w:0,h:0},{x:0,y:0},1);R.draw(noCalls,null,obj,t,{x:100,y:0},1);assert.equal(calls,0);
let args;const ordinary={dx:-2,dy:-3,sx:4,sy:5,w:6,h:7};const ordinaryCtx={drawImage:(...a)=>args=a};R.validateWorld({textures:[ordinary],objects:[obj]});R.draw(ordinaryCtx,'atlas',obj,ordinary,{x:0.4,y:0.4},0.5);assert.deepEqual(args,['atlas',4,5,6,7,-2,-3,6,7]);assert.equal(ordinaryCtx.globalAlpha,1);
console.log('Map objects: strict selection, black/skip RGB565, clipping, no-op zero extent and legacy atlas passed');
require('./test_map_initial_reference.js');
