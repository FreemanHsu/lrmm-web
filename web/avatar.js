/* Exact equipment cache selection. Missing art never uses the demo as real art. */
(function(root){
'use strict';
// 5905 has its own equipment identity, but the original slot-3 selector
// (0x418cdc) uses the same hb000 body as an empty slot. The offline compiler
// verifies identical tiles and timing. Share only this exact, tinted atlas.
for(const color of [8569,22176,23017]){
 const base=root.LRMM_AVATARS?.[`0:0:0:${color}`];
 const baseKey=`type0-hb000-unarmed-a0-w0-c${color}-hair-layer4-v2`;
 if(base?.supported===true&&base.key===baseKey&&base.atlas===`appearance/${baseKey}/atlas.png`&&
    base.render_profile==='hair-layer4-v2'&&base.character_type===0&&base.color===color&&
    base.color_rendering?.layer===4&&base.color_rendering.mode==='hair_tint'&&
    base.equipment?.weapon?.item===0&&base.equipment?.armor?.item===0&&
    !Object.hasOwn(root.LRMM_AVATARS,`0:0:5905:${color}`)){
  root.LRMM_AVATARS={...root.LRMM_AVATARS,[`0:0:5905:${color}`]:{
   ...base,key:`type0-hb000-unarmed-a5905-w0-c${color}-hair-layer4-v2`,
   equipment:{weapon:base.equipment.weapon,armor:{item:5905,item_type:0,image_number:0}},
   build_basis:'Ordinary slot-3 armor 5905 uses the original type0 body bank zero.'
  }};
 }
}
class AvatarRenderer {
 constructor(catalog){this.catalog=catalog||{};this.current=null;this.image=null;this.reason='外观尚未同步';this.cache=new Map();this.selectionRevision=0;this.selectionKey=null}
 clear(){this.selectionRevision++;this.selectionKey=null;this.current=null;this.image=null;this.reason='外观尚未同步'}
 async select(world,valid=()=>true){
  this.clear();if(!world)return;
  const plain=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
  const equipment=world.inventory?.equipment;
  if(!plain(equipment)||!plain(world.player)){this.reason='外观尚未同步';return}
  const item=slot=>Object.hasOwn(equipment,slot)?(Number.isInteger(equipment[slot]?.item)&&equipment[slot].item>0?equipment[slot].item:null):0;
  const weapon=item(1),armor=item(3);
  if(weapon===null||armor===null){this.reason='装备记录无效，等待服务器同步';return}
  // 0x68 atomically supplies equipment and completes the pet-entry barrier.
  // An absent slot is only empty after that authoritative full snapshot.
  if((weapon===0||armor===0)&&(world.pets_snapshot_complete!==true||!plain(world.inventory.pocket))){this.reason='等待完整装备快照后显示未装备造型';return}
  const key=`${world.player.type}:${weapon}:${armor}:${world.player.color}`;
  const revision=this.selectionRevision;this.selectionKey=key;
  const selected=()=>this.selectionRevision===revision&&this.selectionKey===key&&valid();
  const pack=this.catalog[key];
  if(!pack?.supported||pack.render_profile!=='hair-layer4-v2'){if(selected())this.reason='此角色装备与颜色组合尚未导出';return}
  try{
   let image=this.cache.get(key);
   // Completed images are static cache entries; only the latest selection may display them.
   if(!image){image=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(Error('角色资源加载失败'));im.src=pack.atlas});if(!this.cache.has(key)&&this.cache.size>=4)this.cache.delete(this.cache.keys().next().value);this.cache.set(key,image)}
   if(!selected())return;
   this.current=pack;this.image=image;this.reason='已加载实际外观与发色；坐骑及其他造型仍待还原';
  }catch(error){if(selected())this.reason=error.message}
 }
 draw(ctx,actor,camera,action,pose=null){
  const x=actor.pos.x-camera.x,y=actor.pos.y-camera.y,pack=this.current;
  if(!pack||!this.image){ctx.fillStyle='#d7e9e3';ctx.beginPath();ctx.arc(x,y-14,10,0,Math.PI*2);ctx.fill();ctx.font='12px system-ui';ctx.textAlign='center';ctx.fillText('角色外观待加载',x,y+16);ctx.textAlign='start';return}
  const direction=pose?.direction??actor.direction;
  const clip=pack.clips.find(c=>c.action===action&&c.direction===direction)||pack.clips.find(c=>c.action===0&&c.direction===direction);
  if(!clip)return;
  let time=actor.elapsed%clip.duration_ms,frame=clip.steps.at(-1);
  if(pose&&clip.action===pose.action&&Number.isInteger(pose.step)&&pose.step>=0&&pose.step<clip.steps.length)frame=clip.steps[pose.step];
  else for(const step of clip.steps){if(time<step.ms){frame=step;break}time-=step.ms}
  const w=pack.tile_width,h=pack.tile_height,columns=pack.atlas_columns;
  ctx.drawImage(this.image,frame.tile%columns*w,Math.floor(frame.tile/columns)*h,w,h,Math.round(x-pack.anchor[0]),Math.round(y-pack.anchor[1]),w,h);
 }
}
root.AvatarRenderer=AvatarRenderer;
})(window);
