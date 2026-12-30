/* Exact equipment cache selection. Missing art never uses the demo as real art. */
(function(root){
'use strict';
// 0x418bc4..0x418d02. Seven ordinary armor records select hb{type}00.
// Only the listed weapons of the same hero share a weapon bank. Keep the
// selected item IDs, exact head color and original direction/action timeline.
const heroes=[
 {colors:[8569,22176,23017],low:189,warrior:8346},
 {colors:[10719,23938,32736],low:199,warrior:8347},
 {colors:[5624,19848,19008],low:219,warrior:8349},
 {colors:[605,21928,24288],low:209,warrior:8348}
];
function shareBanks(catalog){
 const aliases={};
 for(const [type,{colors,low,warrior}] of heroes.entries()){
  const series=[5911,5922,5933,5944].map(i=>i+type);
  const weapons=[...series,low,low+1,low+2,warrior,warrior+11];
  // The base weapon's SCT visual type is independent of its image number.
  // Tiger equipment uses type 0 and image 3. Older indexes lack that bank.
  const banks=[[0,[0],null],[1,weapons,0],[2,[low+3],1],[3,[6108+type],0]];
  for(const color of colors)for(const [bank,ids,visualType] of banks){
   const base=catalog[`${type}:${ids[0]}:0:${color}`];
   const stem=bank?`hw${type}0${bank-1}`:'unarmed';
   const name=(w,a)=>`type${type}-hb${type}00-${stem}-a${a}-w${w}-c${color}-hair-layer4-v2`;
   if(base?.supported!==true||base.key!==name(ids[0],0)||base.atlas!==`appearance/${base.key}/atlas.png`||
      base.render_profile!=='hair-layer4-v2'||base.character_type!==type||base.color!==color||
      base.color_rendering?.layer!==4||base.color_rendering.mode!=='hair_tint'||
      base.equipment?.weapon?.item!==ids[0]||base.equipment?.armor?.item!==0||
      bank&&(base.equipment.weapon.image_number!==bank||base.equipment.weapon.item_type!==visualType))continue;
   for(const w of ids)for(const a of [0,5905,5916,5927,5938,6102,8353,8364]){
    const id=`${type}:${w}:${a}:${color}`;
    if(Object.hasOwn(catalog,id))continue;
    aliases[id]={...base,key:name(w,a),equipment:{
     weapon:w?{item:w,item_type:series.includes(w)||bank===3?0:1,image_number:bank}:base.equipment.weapon,
     armor:a?{item:a,item_type:0,image_number:0}:base.equipment.armor
    },build_basis:'Verified ordinary equipment sharing the same original body and weapon banks.'};
   }
  }
 }
 return {...catalog,...aliases};
}
if(root.LRMM_AVATARS)root.LRMM_AVATARS=shareBanks(root.LRMM_AVATARS);
// The publisher compares every clip, anchor and tile with the default bank
// before signing a variant. Resolve only the color actually being displayed.
function dyed(pack,type,bank,color){
 const preset=heroes[type]?.colors[0];
 if(![8569,23017,22176].includes(color)||color===preset||pack?.color!==preset||
    pack.character_type!==type||pack.color_rendering?.layer!==4||
    pack.color_rendering.mode!=='hair_tint'||pack.clips?.length!==72||
    (pack.equipment?.weapon?.image_number??0)!==bank)return;
 return {...pack,color,atlas:`appearance/dye-${type}-${bank}-${color}.png`,
  key:pack.key.replace(`-c${preset}-hair-layer4`,`-c${color}-hair-layer4`)};
}
// Several full-size atlases in one view can make even idle frames expensive.
// Keep only the current remote clip in a small, unscaled transparent strip.
function compactClip(image,pack,clip){
 const w=pack.tile_width,h=pack.tile_height,n=pack.atlas_columns;
 if(!root.document?.createElement||w*h>32768||w>256||h>256)return null;
 const slots=new Map();
 for(const {tile} of clip.steps){
  if(!Number.isInteger(tile)||tile<0||(tile%n+1)*w>image.naturalWidth||
     (Math.floor(tile/n)+1)*h>image.naturalHeight)return null;
  if(!slots.has(tile))slots.set(tile,slots.size);
  if(slots.size>8)return null;
 }
 try{
  const canvas=root.document.createElement('canvas');
  canvas.width=w*slots.size;canvas.height=h;
  // Prefer a software source so drawing it won't promote a CPU destination
  // to a different compositing path midway through a translucent animation.
  const paint=canvas.getContext('2d',{willReadFrequently:true});
  if(!paint||paint.isContextLost?.())return null;
  const strip={canvas,slots,paint,lost:false};
  canvas.addEventListener('contextlost',()=>{strip.lost=true});
  paint.imageSmoothingEnabled=false;
  for(const [tile,index] of slots)
   paint.drawImage(image,tile%n*w,Math.floor(tile/n)*h,w,h,index*w,0,w,h);
  return strip;
 }catch{return null}
}
// Each atlas includes the original body, hair tint and weapon layers together.
// A shared bank changes only the pixels. Equipment IDs stay on the actor row.
function extraBank({type,head,weapon,armor}){
 const map=root.GEAR_MOTION,entry=map?.weapons?.[weapon];
 if(!Number.isInteger(weapon)||entry?.[0]!==type||![2,3,4,9].includes(entry[1])||
    armor&&!map.armor?.includes(armor))return;
 const stem=type+'-'+entry[1],pack=map.packs?.[stem];
 if(pack?.character_type!==type||pack.color!==heroes[type]?.colors[0]||pack.atlas!=='appearance/gear-'+stem+'.png'||
    pack.equipment?.weapon?.image_number!==entry[1]||pack.equipment?.armor?.item!==0||
    pack.color_rendering?.layer!==4||pack.color_rendering?.mode!=='hair_tint'||
    !Array.isArray(pack.clips)||!Array.isArray(pack.anchor)||!pack.atlas_columns||
    !pack.tile_width||!pack.tile_height)return;
 return pack.color===head?pack:dyed(pack,type,entry[1],head);
}
class AvatarRenderer {
 constructor(catalog){this.catalog=catalog||{};this.current=null;this.image=null;this.reason='外观尚未同步';this.cache=new Map();this.selectionRevision=0;this.selectionKey=null}
 clear(){this.selectionRevision++;this.selectionKey=null;this.current=null;this.image=null;this.reason='外观尚未同步';this.remote=false;this.clipCache=null}
 async select(world,valid=()=>true){
  this.clear();if(!world)return;
  const plain=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
  const equipment=world.inventory?.equipment;
  if(!plain(equipment)||!plain(world.player)){this.reason='外观尚未同步';return}
  const {type,color}=world.player;
  if(!Number.isInteger(type)||type<0||type>3||!Number.isInteger(color)||color<0||color>65535){
   this.reason='角色类型或发色无效，等待服务器同步';return;
  }
  const item=slot=>Object.hasOwn(equipment,slot)?(Number.isInteger(equipment[slot]?.item)&&equipment[slot].item>0?equipment[slot].item:null):0;
  const weapon=item(1),armor=item(3);
  if(weapon===null||armor===null){this.reason='装备记录无效，等待服务器同步';return}
  // 0x68 atomically supplies equipment and completes the pet-entry barrier.
  // An absent slot is only empty after that authoritative full snapshot.
  if((weapon===0||armor===0)&&(world.pets_snapshot_complete!==true||!plain(world.inventory.pocket))){this.reason='等待完整装备快照后显示未装备造型';return}
  return this.loadAppearance(type,weapon,armor,color,valid);
 }
 // A remote entry only proves the visible slots. It carries no inventory
 // or pet barrier and must never be treated as the local player's snapshot.
 async selectVisible(entity,valid=()=>true){
  this.clear();
  this.remote=true;
  const {type,color,equipment_observed:slots}=entity;
  if(entity.kind!==3||type!==entity.resource||!Number.isInteger(type)||type<0||type>3||
     !Number.isInteger(color)||color<0||color>65535||!slots||typeof slots!=='object'||Array.isArray(slots))return;
  const item=slot=>{
   if(!Object.hasOwn(slots,slot))return 0;
   const row=slots[slot];
   return row?.slot===slot&&Number.isInteger(row.item)&&row.item>0&&row.item<=65535?row.item:null;
  };
  const weapon=item(1),armor=item(3);
  if(weapon===null||armor===null)return;
  return this.loadAppearance(type,weapon,armor,color,valid);
 }
 async selectActor(row,base,remote,valid=()=>true){
  const bank=extraBank(row);
  if(bank){
   this.clear();this.remote=remote;
   const revision=this.selectionRevision;
   await this.loadAppearance(row.type,row.weapon,row.armor,row.head,valid,bank);
   if(this.current||revision!==this.selectionRevision||!valid())return;
  }
  // Retain the published v0.10 fallback for missing or undecodable assets.
  const fallback=this.select(base,valid);
  this.remote=remote;
  await fallback;
 }
 async loadAppearance(type,weapon,armor,color,valid,bank){
  const key=bank?bank.atlas:`${type}:${weapon}:${armor}:${color}`;
  const revision=this.selectionRevision;this.selectionKey=key;
  const selected=()=>this.selectionRevision===revision&&this.selectionKey===key&&valid();
  const pack=bank||this.catalog[key]||dyed(this.catalog[`${type}:${weapon}:${armor}:${heroes[type]?.colors[0]}`],type,weapon?1:0,color);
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
  // Remake poses only. Legacy explicit frame selection has its own clock.
  if(actor.pose!=null&&!pose)action=actor.pose;
  const usable=c=>c.direction===direction&&c.duration_ms>0&&c.steps?.length;
  const clip=pack.clips.find(c=>c.action===action&&usable(c))||pack.clips.find(c=>c.action===0&&usable(c));
  if(!clip)return;
  let time=(actor.poseElapsed??actor.elapsed)%clip.duration_ms,frame=clip.steps.at(-1);
  if(pose&&clip.action===pose.action&&Number.isInteger(pose.step)&&pose.step>=0&&pose.step<clip.steps.length)frame=clip.steps[pose.step];
  else for(const step of clip.steps){if(time<step.ms){frame=step;break}time-=step.ms}
  const w=pack.tile_width,h=pack.tile_height,columns=pack.atlas_columns;
  const dx=Math.round(x-pack.anchor[0]),dy=Math.round(y-pack.anchor[1]);
  if(this.remote){
   if(this.clipCache?.clip!==clip||this.clipCache.image!==this.image)
    this.clipCache={clip,image:this.image,strip:compactClip(this.image,pack,clip)};
   const strip=this.clipCache.strip;
   if(strip&&!strip.lost&&!strip.paint.isContextLost?.()&&strip.slots.has(frame.tile)){
    ctx.drawImage(strip.canvas,strip.slots.get(frame.tile)*w,0,w,h,dx,dy,w,h);
    return;
   }
  }
  ctx.drawImage(this.image,frame.tile%columns*w,Math.floor(frame.tile/columns)*h,w,h,dx,dy,w,h);
 }
}
root.AvatarRenderer=AvatarRenderer;
})(window);
