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
