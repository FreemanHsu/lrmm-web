'use strict';
const assert=require('node:assert/strict');
global.window={};
require('../../web/map-object-renderer.js');
const {drawGround}=window.MapObjectRenderer;
const atlas={},calls=[];
const ctx={canvas:null,drawImage(...args){calls.push(args)}};
let cases=0,scanned=0,drawn=0;
function check(world,canvas,camera){
 ctx.canvas=canvas;
 calls.length=0;
 drawGround(ctx,atlas,world,camera);
 const expected=[];
 for(let x=0;x<world.width/2;x++)for(let y=0;y<world.height/2;y++){
  scanned++;
  const wx=(x+y)*64,wy=(y-x)*32-16;
  if(wx+128<camera.x||wx>camera.x+canvas.width||wy+64<camera.y||wy>camera.y+canvas.height)continue;
  const tile=world.ground[x*(world.height/2)+y];
  expected.push([atlas,tile%16*128,Math.floor(tile/16)*64,128,64,
   Math.round(wx-camera.x),Math.round(wy-camera.y),128,64]);
 }
 assert.deepEqual(calls,expected,JSON.stringify({camera,canvas,tiles:world.width*world.height/4}));
 drawn+=calls.length;cases++;
}
for(const [width,height] of [[256,256],[128,34],[2,2],[24,90]]){
 const world={width,height,ground:Array.from({length:width*height/4},(_,i)=>i)};
 for(const [w,h] of [[1280,720],[1366,768],[1440,900],[1920,1080],[1,1],[463,211]]){
  for(const [x,y] of [[0,0],[-w,-h-16],[128,48],[width*32,-height*8],[(width+height)*32,48],[-5000,8500],[1738,-391]]){
   for(const f of [0,.1,-.1,.5,-.5,1,-1]){
    check(world,{width:w,height:h},{x:x+f,y:y-f});
   }
  }
 }
}
console.log({cases,scanned,drawn});

{
 const {drawBase}=window.MapObjectRenderer;
 const world={width:2,height:2,ground:[0]};
 let builds=0,fallbacks=0,lost,dropped=false,unavailable=false;
 const blits=[];
 const ownerDocument={createElement(tag){
  assert.equal(tag,'canvas');
  const canvas={
   addEventListener(name,fn){assert.equal(name,'contextlost');lost=fn},
   getContext(type,opts){
    assert.equal(type,'2d');assert.equal(opts.alpha,false);
    if(unavailable)return null;
    return {canvas,drawImage(){},fillRect(){builds++},isContextLost:()=>dropped};
   }
  };
  return canvas;
 }};
 const canvas={width:1280,height:720,ownerDocument};
 const target={canvas,drawImage(...args){if(args[0]!==atlas)blits.push(args)},fillRect(){fallbacks++}};
 const draw=(x=0,y=0)=>drawBase(target,atlas,world,{x,y});
 for(const [x,y,sx,sy] of [[0,0,128,64],[.5,-.5,128,63],[-128,-64,0,0],[128,64,256,128]]){
  draw(x,y);
  assert.deepEqual(blits.at(-1).slice(1),[sx,sy,1280,720,0,0,1280,720]);
 }
 assert.equal(builds,1);
 draw(128.51,64);draw(129,-.51);
 assert.equal(builds,3);
 draw();
 const before=builds;
 world.ground=[1];draw();draw();
 drawBase(target,{},world,{x:0,y:0});
 drawBase(target,atlas,{...world},{x:0,y:0});
 draw();
 assert.equal(builds,before+4);
 const first=blits.at(-1)[0];
 dropped=true;lost();draw();
 assert.equal(fallbacks,1);
 dropped=false;draw();
 assert.equal(builds,before+5);
 canvas.width=1366;draw();
 assert.notEqual(first,blits.at(-1)[0]);
 assert.equal(builds,before+6);
 canvas.height=2200;draw();
 canvas.height=720;unavailable=true;draw();
 unavailable=false;draw();
 assert.equal(builds,before+7);
 drawBase(target,atlas,world,{x:0,y:0},false);
 assert.equal(fallbacks,4);
 draw();
 assert.equal(builds,before+8);
 canvas.ownerDocument=null;draw();
 assert.equal(fallbacks,5);
 console.log('Ground viewport reuse, invalidation and direct fallback passed');
}
