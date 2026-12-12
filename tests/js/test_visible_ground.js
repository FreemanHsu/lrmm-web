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
