/* Exact equipment cache selection. Missing art never uses the demo as real art. */
(function(root){
'use strict';
class AvatarRenderer {
 constructor(catalog){this.catalog=catalog||{};this.current=null;this.image=null;this.reason='外观尚未同步';this.cache=new Map()}
 clear(){this.current=null;this.image=null;this.reason='外观尚未同步'}
 async select(world,valid=()=>true){
  this.clear();if(!world)return;
  const equipment=world.inventory?.equipment||{},key=`${world.player.type}:${equipment[1]?.item||0}:${equipment[3]?.item||0}:${world.player.color}`;
  const pack=this.catalog[key];
  if(!pack?.supported){this.reason='此角色装备与颜色组合尚未导出';return}
  try{
   let image=this.cache.get(key);
   if(!image){image=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(Error('角色资源加载失败'));im.src=pack.atlas});if(this.cache.size>=4)this.cache.delete(this.cache.keys().next().value);this.cache.set(key,image)}
   if(!valid())return;
   this.current=pack;this.image=image;this.reason='已加载实际铠甲、武器与颜色；坐骑及其他造型仍待还原';
  }catch(error){if(valid())this.reason=error.message}
 }
 draw(ctx,actor,camera,action){
  const x=actor.pos.x-camera.x,y=actor.pos.y-camera.y,pack=this.current;
  if(!pack||!this.image){ctx.fillStyle='#d7e9e3';ctx.beginPath();ctx.arc(x,y-14,10,0,Math.PI*2);ctx.fill();ctx.font='12px system-ui';ctx.textAlign='center';ctx.fillText('角色外观待加载',x,y+16);ctx.textAlign='start';return}
  const clip=pack.clips.find(c=>c.action===action&&c.direction===actor.direction)||pack.clips.find(c=>c.action===0&&c.direction===actor.direction);
  if(!clip)return;
  let time=actor.elapsed%clip.duration_ms,frame=clip.steps.at(-1);
  for(const step of clip.steps){if(time<step.ms){frame=step;break}time-=step.ms}
  const w=pack.tile_width,h=pack.tile_height,columns=pack.atlas_columns;
  ctx.drawImage(this.image,frame.tile%columns*w,Math.floor(frame.tile/columns)*h,w,h,Math.round(x-pack.anchor[0]),Math.round(y-pack.anchor[1]),w,h);
 }
}
root.AvatarRenderer=AvatarRenderer;
})(window);
