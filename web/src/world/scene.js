/* Shared canvas, camera, object queues and HUD. Neither transport is loaded here. */
(function(root){
'use strict';
function pointer(canvas,e){
 const rect=canvas.getBoundingClientRect();
 return {x:(e.clientX-rect.left)*canvas.width/rect.width,y:(e.clientY-rect.top)*canvas.height/rect.height};
}
function drag(camera,press,p){
 const dx=p.x-press.start.x,dy=p.y-press.start.y;
 if(Math.hypot(dx,dy)>6)press.moved=true;
 if(press.moved){camera.x=press.camera.x-dx;camera.y=press.camera.y-dy}
 return press.moved;
}
function hudText(id,text){
 const node=root.document.getElementById(id);
 if(node.textContent!==text)node.textContent=text;
}
function diamond(ctx,camera,p,fill,stroke){
 const w=root.WorldNavigation.gridToWorld(p.x,p.y),x=w.x-camera.x,y=w.y-camera.y;
 ctx.beginPath();ctx.moveTo(x,y-16);ctx.lineTo(x+32,y);ctx.lineTo(x,y+16);ctx.lineTo(x-32,y);ctx.closePath();
 if(fill){ctx.fillStyle=fill;ctx.fill()}
 if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1;ctx.stroke()}
}
// Supplement the published XMP initial texture only when direction, frame and
// anchors agree. A missing atlas or unsupported projection stays static.
function objectMotion(data,pack,image,start){
 if(pack?.version!==1||image?.naturalWidth!==pack.width||image?.naturalHeight!==pack.height||
    !Array.isArray(pack.frames)||!pack.clips||!Number.isFinite(start))return null;
 const tracks=new Map();
 for(const o of data.objects){
  if(!o.visible||o.direction!==0||o.animation_enabled===false||o.reference_profile||
     !Number.isInteger(o.speed)||o.speed<=0||!Number.isInteger(o.step)||o.step<0)continue;
  const texture=data.textures[o.texture],clip=pack.clips[o.resource+':'+o.action];
  if(!Array.isArray(clip)||clip.length<2||o.step>=clip.length||texture.render_kind||texture.mirror||
     texture.source!==o.resource+'.an')continue;
  const frames=clip.map(index=>pack.frames[index]),initial=frames[o.step];
  if(!frames.every(f=>f&&[f.dx,f.dy,f.w,f.h,f.sx,f.sy].every(Number.isSafeInteger)&&
    f.w>0&&f.h>0&&f.sx>=0&&f.sy>=0&&f.sx+f.w<=pack.width&&f.sy+f.h<=pack.height)||
    !['frame','dx','dy','w','h'].every(key=>texture[key]===initial[key]))continue;
  tracks.set(o,{frames,step:o.step,ms:o.speed*25});
 }
 if(!tracks.size)return null;
 return {image,count:tracks.size,texture(o,now){
  const clip=tracks.get(o);
  if(!clip)return null;
  const step=Math.floor(Math.max(0,now-start)/clip.ms);
  return clip.frames[(clip.step+step)%clip.frames.length];
 }};
}
// Draw background objects now, return an open queue for actors and effects.
function begin({ctx,data,ground,objects,camera,player,inspect,motion,now=0,buffered=false}){
 const {width,height}=ctx.canvas,renderer=root.MapObjectRenderer;
 ctx.imageSmoothingEnabled=false;
 renderer.drawBase(ctx,ground,data,camera,buffered);
 const layers=[[],[],[]];
 const texture=o=>o.speed>0&&motion?.texture(o,now)||data.textures[o.texture];
 for(const o of data.objects){
  if(!o.visible)continue;
  const t=texture(o),x=o.x+t.dx-camera.x,y=o.y+t.dy-camera.y;
  if(x+t.w>=0&&x<=width&&y+t.h>=0&&y<=height)layers[o.category].push(o);
 }
 function drawObject(o){
  const t=texture(o),opacity=root.WorldNavigation.objectOpacity(o,t,player.pos);
  renderer.draw(ctx,t===data.textures[o.texture]?objects:motion.image,o,t,camera,opacity);
  inspect?.(o,opacity);
 }
 layers[2].sort((a,b)=>a.y-b.y||a.id-b.id);
 for(const o of layers[2])drawObject(o);
 const queue=layers[0].map(o=>({y:o.y,id:o.id,draw:()=>drawObject(o)}));
 // Mirror the painter's order for NPC picks. A transparent part of a roof
 // or a house that faded for the player must not eat a visible figure's hit.
 function covered(p,depth,opaque){
  function blocks(o){
   const t=texture(o);
   if(t.render_kind||root.WorldNavigation.objectOpacity(o,t,player.pos)<1)return false;
   const x=Math.floor(p.x)-Math.round(o.x+t.dx-camera.x);
   const y=Math.floor(p.y)-Math.round(o.y+t.dy-camera.y);
   return x>=0&&y>=0&&x<t.w&&y<t.h&&opaque(t===data.textures[o.texture]?objects:motion.image,t,x,y);
  }
  return layers[1].some(blocks)||layers[0].some(o=>o.y>depth&&blocks(o));
 }
 return {layers,queue,covered,finish(){
  queue.sort((a,b)=>a.y-b.y);
  for(const o of queue)o.draw();
  for(const o of layers[1])drawObject(o);
 }};
}
root.WorldScene={pointer,drag,hudText,diamond,objectMotion,begin};
})(typeof window==='object'?window:globalThis);
