/* Fixed 385,422/ef810; legacy v1 remains 422 only. Pixel/crop core copied from counter-presentation.js (T864).
 * Lifetime is per authoritative entity binding, advanced only by scene 25ms ticks. */
(function(root){
'use strict';
const PROFILE='forest-ef810-rgb565-v2',RESOURCES=Object.freeze([385,422]);
function packResources(pack){
 if(pack?.profile===PROFILE&&pack.schema_version===2&&!Object.hasOwn(pack,'resource')&&Array.isArray(pack.resources)&&pack.resources.length===RESOURCES.length&&pack.resources.every((v,i)=>v===RESOURCES[i]))return RESOURCES;
 if(pack?.profile==='forest422-ef810-rgb565-v1'&&pack.schema_version===1&&pack.resource===422&&!Object.hasOwn(pack,'resources'))return [422];
 return null;
}
const FIELDS=['epoch','map','generation','key','entity_generation','resource'];
function bindingKey(binding,resources){
 if(!binding||typeof binding!=='object'||Array.isArray(binding)||Object.keys(binding).length!==FIELDS.length||!FIELDS.every(k=>Object.hasOwn(binding,k)))return null;
 if(!resources.includes(binding.resource)||typeof binding.map!=='string'||!binding.map.length||typeof binding.key!=='string'||!binding.key.length)return null;
 if(!['epoch','generation','entity_generation'].every(k=>Number.isSafeInteger(binding[k])&&binding[k]>=(k==='entity_generation'?1:0)))return null;
 return JSON.stringify(FIELDS.map(k=>binding[k]));
}
function validPack(pack){
 if(!pack||!packResources(pack)||pack.effect!==810||pack.source!=='ef810'||pack.action!==1||pack.direction!==0||pack.tick_ms!==25||pack.period_ms!==150||pack.draw_order!=='before_actor_body')return false;
 if(!Array.isArray(pack.steps)||pack.steps.length!==6||pack.steps.some((v,i)=>v!==i)||!Array.isArray(pack.offset)||pack.offset.length!==2||pack.offset.some(v=>v!==0))return false;
 if(!Array.isArray(pack.pixel_fields)||pack.pixel_fields.join(',')!=='x,y,keep,rgb555')return false;
 return Array.isArray(pack.frames)&&pack.frames.length===6&&pack.frames.every((frame,index)=>{
  if(!frame||frame.index!==index||![frame.x,frame.y,frame.width,frame.height].every(Number.isSafeInteger)||Math.abs(frame.x)>512||Math.abs(frame.y)>512||frame.width<1||frame.height<1||frame.width>=512||frame.height>=512||!Array.isArray(frame.pixels)||!frame.pixels.length||frame.pixels.length>frame.width*frame.height)return false;
  let previous=-1;
  return frame.pixels.every(pixel=>{
   if(!Array.isArray(pixel)||pixel.length!==4||!pixel.every(Number.isInteger))return false;
   const [x,y,keep,color]=pixel,order=y*frame.width+x;
   if(x<0||x>=frame.width||y<0||y>=frame.height||keep<0||keep>29||color<0||color>0x7fff||order<=previous)return false;
   previous=order;
   return [10,5,0].every(shift=>((color>>shift)&31)+Math.floor(31*keep/30)<=31);
  });
 });
}
function blend(source,keep,destination){
 const r=((source>>10)&31)+Math.floor(((destination>>11)&31)*keep/30);
 const g=((source>>5)&31)+Math.floor(((destination>>6)&31)*keep/30);
 const b=(source&31)+Math.floor((destination&31)*keep/30);
 return ((r<<11)|(g<<6)|b)&0xffff;
}
class ForestAttachedEffect {
 constructor(pack){
  // Snapshot the finite validated data; external asset mutation cannot change instances.
  this.pack=validPack(pack)?{resources:[...packResources(pack)],frames:pack.frames.map(f=>({...f,pixels:f.pixels.map(p=>p.slice())}))}:null;
  this.instances=new Map();
 }
 supportsResource(resource){return this.pack?.resources.includes(resource)===true}
 draw(ctx,binding,pos,camera){
  const key=bindingKey(binding,this.pack?.resources||[]);
  if(!this.pack||key===null||!ctx||typeof ctx.getImageData!=='function'||typeof ctx.putImageData!=='function'||!ctx.canvas||!Number.isSafeInteger(ctx.canvas.width)||!Number.isSafeInteger(ctx.canvas.height)||ctx.canvas.width<=0||ctx.canvas.height<=0)return false;
  if(!pos||!camera||![pos.x,pos.y,camera.x,camera.y].every(Number.isFinite))return false;
  const step=this.instances.get(key)??0,frame=this.pack.frames[step];
  const x=Math.round(pos.x-camera.x+frame.x),y=Math.round(pos.y-camera.y+frame.y);
  if(!Number.isSafeInteger(x)||!Number.isSafeInteger(y))return false;
  const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+frame.width),bottom=Math.min(ctx.canvas.height,y+frame.height);
  if(right<=left||bottom<=top)return false;
  // A clipped frame containing only skipped pixels did not actually draw.
  if(!frame.pixels.some(([px,py])=>x+px>=left&&x+px<right&&y+py>=top&&y+py<bottom))return false;
  try{
   const region=ctx.getImageData(left,top,right-left,bottom-top),data=region?.data;
   if(!region||region.width!==right-left||region.height!==bottom-top||!data||data.length!==(right-left)*(bottom-top)*4)return false;
   for(const [px,py,keep,color] of frame.pixels){
    const sx=x+px,sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
    const index=((sy-top)*region.width+sx-left)*4;
    const destination=((data[index]>>3)<<11)|((data[index+1]>>2)<<5)|(data[index+2]>>3);
    const result=blend(color,keep,destination),r=(result>>11)&31,g=(result>>5)&63,b=result&31;
    data[index]=(r<<3)|(r>>2);data[index+1]=(g<<2)|(g>>4);data[index+2]=(b<<3)|(b>>2);
   }
   ctx.putImageData(region,left,top);
  }catch(_){return false}
  if(!this.instances.has(key))this.instances.set(key,0);
  return true;
 }
 step25ms(){for(const [key,step] of this.instances)this.instances.set(key,(step+1)%6)}
 retain(bindings){
  const keep=new Set(Array.isArray(bindings)?bindings.map(binding=>bindingKey(binding,this.pack?.resources||[])).filter(key=>key!==null):[]);
  for(const key of this.instances.keys())if(!keep.has(key))this.instances.delete(key);
 }
 clear(){this.instances.clear()}
}
root.ForestAttachedEffect=ForestAttachedEffect;
})(typeof window!=='undefined'?window:globalThis);
