/* Static map textures. Validate once at map selection, before committing a map. */
(function(root){
'use strict';
const KIND='marked-rgb565-v1';
const fail=message=>{throw Error('地图物件资源不支持：'+message)};
const integer=(v,min,max)=>Number.isInteger(v)&&v>=min&&v<=max;
function validateWorld(world){
 for(const t of world.textures){
  if(t.render_kind===undefined)continue; // Existing ordinary atlas contract.
  if(t.render_kind!==KIND)fail('render_kind '+t.render_kind);
  if(t.mirror!==false)fail('marked mirror');
  if(!integer(t.dx,-32768,32767)||!integer(t.dy,-32768,32767)||!integer(t.w,0,32767)||!integer(t.h,0,32767))fail('marked bounds');
  const f=t.sparse_frame;
  if(!f||!Array.isArray(f.pixels)||!integer(f.records,0,65535)||!integer(f.payload_bytes,2,8388608))fail('marked sparse_frame');
  if(!t.w||!t.h){
   if(t.w!==0||t.h!==0||t.dx!==-256||t.dy!==-128||f.records!==0||f.payload_bytes!==2||f.pixels.length!==0||f.source_sha256!=='947a7112851b618fac7932906e920d48b8e18e3bd4ad258d97b3fad929653ceb')fail('unverified zero extent');
  }else if(!f.records||!f.pixels.length)fail('empty marked pixels');
  let previous=-1;
  for(const p of f.pixels){
   if(!Array.isArray(p)||p.length!==4)fail('marked pixel');
   const [x,y,k,c]=p;
   if(!integer(x,0,t.w-1)||!integer(y,0,t.h-1)||!integer(k,0,29)||!integer(c,0,32767)||y*t.w+x<=previous)fail('marked pixel bounds/order');
   if([10,5,0].some(shift=>((c>>shift)&31)+Math.floor(31*k/30)>31))fail('marked color overflow');
   previous=y*t.w+x;
  }
 }
 for(const o of world.objects){
  const t=world.textures[o.texture];
  if(!t)fail('missing texture');
  if(t.render_kind===KIND&&o.fade_enabled)fail('marked fade');
 }
}
function draw(ctx,atlas,o,t,camera,opacity){
 const x=Math.round(o.x+t.dx-camera.x),y=Math.round(o.y+t.dy-camera.y);
 if(t.render_kind===undefined){
  ctx.globalAlpha=opacity;ctx.drawImage(atlas,t.sx,t.sy,t.w,t.h,x,y,t.w,t.h);ctx.globalAlpha=1;return;
 }
 // Selection has validated kind, bounds, no mirror/fade, and sparse pixels.
 // Zero-extent source frames remain inspectable; they perform no canvas calls.
 if(!t.w||!t.h)return;
 const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+t.w),bottom=Math.min(ctx.canvas.height,y+t.h);
 if(right<=left||bottom<=top)return;
 const region=ctx.getImageData(left,top,right-left,bottom-top),data=region.data;
 for(const [px,py,keep,color] of t.sparse_frame.pixels){
  const sx=x+px,sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
  const index=((sy-top)*region.width+sx-left)*4;
  const destination=((data[index]>>3)<<11)|((data[index+1]>>2)<<5)|(data[index+2]>>3);
  const result=root.blendEffectRGB565(color,keep,destination),r=(result>>11)&31,g=(result>>5)&63,b=result&31;
  data[index]=(r<<3)|(r>>2);data[index+1]=(g<<2)|(g>>4);data[index+2]=(b<<3)|(b>>2);
 }
 ctx.putImageData(region,left,top);
}
root.MapObjectRenderer={validateWorld,draw};
})(window);
