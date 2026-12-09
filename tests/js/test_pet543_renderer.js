'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),R=require('../../web/pet543-renderer.js');
function canvas(w,h,bg){
 const data=new Uint8ClampedArray(w*h*4);for(let i=0;i<data.length;i+=4)data.set(bg,i);
 return {canvas:{width:w,height:h},data,reads:0,writes:0,globalAlpha:.1,
 getImageData(x,y,width,height){this.reads++;const out=new Uint8ClampedArray(width*height*4);
 for(let row=0;row<height;row++)out.set(data.subarray(((y+row)*w+x)*4,((y+row)*w+x+width)*4),row*width*4);
 return {width,height,data:out}},putImageData(im,x,y){this.writes++;for(let row=0;row<im.height;row++)data.set(im.data.subarray(row*im.width*4,(row+1)*im.width*4),((row+y)*w+x)*4)}};
}
function reference(ctx,pack,a,d,step,position,camera){
 const out=new Uint8ClampedArray(ctx.data);
 // Independent destination word math, direct per-pixel coordinate (no union/flip rectangle).
 for(const ref of pack.clips[a+':'+d].steps[step].layers){
  if(!ref.visible)continue;
  const f=pack.layers[ref.layer].frames[ref.frame];
  const bytes=Buffer.from(f.pixels_base64,'base64'),stride=ref.layer?7:6;
  for(let off=0;off<bytes.length;off+=stride){
   const p=ref.layer?[bytes.readUInt16LE(off),bytes.readUInt16LE(off+2),bytes.readUInt8(off+4),bytes.readUInt16LE(off+5)]:[bytes.readUInt16LE(off),bytes.readUInt16LE(off+2),bytes.readUInt16LE(off+4)];
   const x=Math.round(position.x-camera.x+ref.offset[0]+(ref.flip?-f.x-p[0]:f.x+p[0])),y=Math.round(position.y-camera.y+ref.offset[1]+f.y+p[1]);
   if(x<0||y<0||x>=ctx.canvas.width||y>=ctx.canvas.height)continue;
   const index=(y*ctx.canvas.width+x)*4,source=p.at(-1),keep=ref.layer?p[2]:0;
   const channels=[Math.floor(source/1024)%32,Math.floor(source/32)%32,source%32];
   const dst=[out[index]>>3,out[index+1]>>3,out[index+2]>>3];
   const parts=channels.map((v,j)=>v+Math.floor(dst[j]*keep/30));
   // Bitwise OR, not saturated arithmetic addition. Deliberately permits overflow.
   const word=((parts[0]*2048)|(parts[1]*64)|parts[2])%65536;
   const rr=(word>>11)&31,gg=(word>>5)&63,bb=word&31;
   out[index]=rr*8+Math.floor(rr/4);out[index+1]=gg*4+Math.floor(gg/16);out[index+2]=bb*8+Math.floor(bb/4);
   if(!ref.layer)out[index+3]=255;
  }
 }
 return out;
}
for(const [src,k,dst] of [[32767,30,65535],[0,30,65535],[31,30,31],[32767,0,0],[0,0,65535]]){
 const r=((src>>10)&31)+Math.trunc(((dst>>11)&31)*k/30),g=((src>>5)&31)+Math.trunc(((dst>>6)&31)*k/30),b=(src&31)+Math.trunc((dst&31)*k/30);
 assert.equal(R.blend(src,k,dst),((r*2048)|(g*64)|b)&65535);
}
assert.equal(R.blend(32767,30,65535),0xffbe); // overflow is neither clamped white nor alpha
assert.equal(R.draw(canvas(1,1,[0,0,0,255]),{},0,0,0,{x:0,y:0},{x:0,y:0}),false);
if(process.argv[2]){
 global.window={};require(path.resolve(process.argv[2]));const pack=window.PET543_ASSETS;assert.equal(R.validate(pack),true);assert.equal(R.validate(pack),true);assert.ok(Object.isFrozen(pack.clips['4:0'].steps[0].layers[0]));
 const begin=performance.now();let calls=0;
 for(let a=0;a<6;a++)for(let d=0;d<8;d++)for(let i=0;i<pack.clips[a+':'+d].steps.length;i++){
  for(const bg of [[0,0,0,255],[255,255,255,255],[37,181,109,255]]){
   const ctx=canvas(384,384,bg),pos={x:190.25,y:350.25},cam={x:0.25,y:0.25};
   const expected=reference(ctx,pack,a,d,i,pos,cam);
   assert.equal(R.draw(ctx,pack,a,d,i*50+49,pos,cam),true);assert.deepEqual(ctx.data,expected,`${a}:${d}:${i}`);
   assert.equal(ctx.reads,a===5&&i===24?0:1);assert.equal(ctx.writes,ctx.reads);assert.equal(ctx.globalAlpha,.1);calls++;
  }
 }
 for(let d=0;d<8;d++){
  const ctx=canvas(33,24,[37,181,109,255]),pos={x:0,y:80},cam={x:2,y:1};
  assert.equal(R.draw(ctx,pack,4,d,150,pos,cam),true);assert.deepEqual(ctx.data,reference(canvas(33,24,[37,181,109,255]),pack,4,d,3,pos,cam));
 }
 const ctx=canvas(4,4,[1,2,3,255]);assert.equal(R.draw(ctx,pack,0,0,0,{x:-999,y:-999},{x:0,y:0}),true);assert.equal(ctx.reads,0);
 for(const args of [[6,0,0],[0,8,0],[0,0,-1],[0,0,NaN]])assert.equal(R.draw(ctx,pack,...args,{x:0,y:0},{x:0,y:0}),false);
 // Independent cloned metadata while sharing read-only pixels: no multi-MB copies.
 function mutated(fn){const copy={...pack,clips:structuredClone(pack.clips)};fn(copy);assert.throws(()=>R.validate(copy));}
 mutated(p=>p.resource=544);
 for(const mutate of [f=>f.pixel_count++,f=>f.pixels_base64='not-base64',f=>f.width=1]){
  const p={...pack,layers:pack.layers.map(l=>({...l,frames:l.frames.map(f=>({...f}))}))};mutate(p.layers[0].frames[0]);assert.throws(()=>R.validate(p));
 }
mutated(p=>p.source_sha256={});mutated(p=>p.clips['4:3'].steps[0].layers.reverse());
 mutated(p=>p.clips['4:0'].steps[0].layers[1].offset[0]++);
 mutated(p=>p.clips['5:0'].steps[24].layers[0].visible=true);
 mutated(p=>p.clips['0:0'].steps[0].layers[0].frame=999);
 for(const [offset,value] of [[4,31],[6,255]]){const p={...pack,layers:pack.layers.map(l=>({...l,frames:l.frames.map(f=>({...f}))}))},f=p.layers[1].frames[0],bytes=Buffer.from(f.pixels_base64,'base64');bytes[offset]=value;f.pixels_base64=bytes.toString('base64');assert.throws(()=>R.validate(p));}
 console.log(`T931 actual ${calls} full-canvas comparisons + 8 clipped directions: PASS; ${Math.round(performance.now()-begin)}ms (mock Canvas, not browser performance)`);
}else console.log('T931 arithmetic/schema checks PASS; actual pack coverage requires asset path');
