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
// Draw background objects now, return an open queue for actors and effects.
function begin({ctx,data,ground,objects,camera,player,inspect}){
 const {width,height}=ctx.canvas,renderer=root.MapObjectRenderer;
 ctx.imageSmoothingEnabled=false;ctx.fillStyle='#263331';ctx.fillRect(0,0,width,height);
 renderer.drawGround(ctx,ground,data,camera);
 const layers=[[],[],[]];
 for(const o of data.objects){
  if(!o.visible)continue;
  const t=data.textures[o.texture],x=o.x+t.dx-camera.x,y=o.y+t.dy-camera.y;
  if(x+t.w>=0&&x<=width&&y+t.h>=0&&y<=height)layers[o.category].push(o);
 }
 function drawObject(o){
  const t=data.textures[o.texture],opacity=root.WorldNavigation.objectOpacity(o,t,player.pos);
  renderer.draw(ctx,objects,o,t,camera,opacity);
  inspect?.(o,opacity);
 }
 layers[2].sort((a,b)=>a.y-b.y||a.id-b.id);
 for(const o of layers[2])drawObject(o);
 const queue=layers[0].map(o=>({y:o.y,id:o.id,draw:()=>drawObject(o)}));
 return {layers,queue,finish(){
  queue.sort((a,b)=>a.y-b.y);
  for(const o of queue)o.draw();
  for(const o of layers[1])drawObject(o);
 }};
}
root.WorldScene={pointer,drag,hudText,diamond,begin};
})(typeof window==='object'?window:globalThis);
