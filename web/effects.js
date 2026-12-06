/* es017 RGB565 reference semantics; missing writes preserve the background. */
(function(root){
'use strict';
function blend(source,keep,destination){
 const r=((source>>10)&31)+Math.floor(((destination>>11)&31)*keep/30);
 const g=((source>>5)&31)+Math.floor(((destination>>6)&31)*keep/30);
 const b=(source&31)+Math.floor((destination&31)*keep/30);
 return (r<<11)|(g<<6)|b;
}
class EffectRenderer {
 constructor(catalog,now=()=>performance.now()){
  this.catalog=catalog||{};this.now=now;this.registered=new Map();this.current=null;this.poseState=0;
  this.elapsed=0;this.started=null;this.reason='';
 }
 clock(){return this.elapsed+(this.started===null?0:this.now()-this.started)}
 active(enabled){if(enabled&&this.started===null)this.started=this.now();else if(!enabled&&this.started!==null){this.elapsed+=this.now()-this.started;this.started=null}}
 select(id){
  this.current=null;this.poseState=0;
  if(!id){this.reason='';return}
  const pack=this.catalog[id];
  if(!pack||pack.profile!=='es017-rgb565-v1'){this.reason=`效果 ${id} 尚未导出`;return}
  if(!this.registered.has(id))this.registered.set(id,{pack,start:this.clock()});
  this.current=this.registered.get(id);this.reason='效果按原版RGB565整数规则绘制';
 }
 pose(action){if(action===0)this.poseState=0;else if(action===5)this.poseState=1;else if(action===8)this.poseState=2}
 frame(){const entry=this.current;if(!entry)return null;const pack=entry.pack;const step=Math.floor((this.clock()-entry.start)/pack.tick_ms)%pack.steps.length;return pack.frames[pack.steps[step]]||null}
 draw(ctx,position,camera,action){
  this.pose(action);if(this.poseState!==0&&this.poseState!==2)return;
  const frame=this.frame();if(!frame)return;
  const pack=this.current.pack;
  const x=Math.round(position.x-camera.x+pack.offset[0]+frame.x),y=Math.round(position.y-camera.y+pack.offset[1]+frame.y);
  const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+frame.width),bottom=Math.min(ctx.canvas.height,y+frame.height);
  if(right<=left||bottom<=top)return;
  const region=ctx.getImageData(left,top,right-left,bottom-top),data=region.data;
  for(const [px,py,keep,color] of frame.pixels){
   const sx=x+px,sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
   const index=((sy-top)*region.width+sx-left)*4;
   const destination=((data[index]>>3)<<11)|((data[index+1]>>2)<<5)|(data[index+2]>>3);
   const result=blend(color,keep,destination),r=(result>>11)&31,g=(result>>5)&63,b=result&31;
   // Bit replication presents the exact 16-bit reference in an 8-bit canvas.
   data[index]=(r<<3)|(r>>2);data[index+1]=(g<<2)|(g>>4);data[index+2]=(b<<3)|(b>>2);
  }
  ctx.putImageData(region,left,top);
 }
}
root.EffectRenderer=EffectRenderer;root.blendEffectRGB565=blend;
})(window);
