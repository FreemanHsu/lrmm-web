/* T706: NPC body pass. Sparse writes blend with the already drawn opaque scene. */
(function(root){
'use strict';
const PROFILE='1707-npc618-620-marked-rgb565-v1',prepared=new WeakSet();
const integer=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
const require=(ok,message)=>{if(!ok)throw Error('Unsupported marked NPC: '+message)};
function blend(source,keep,destination){
 const r=((source>>10)&31)+Math.floor(((destination>>11)&31)*keep/30);
 const g=((source>>5)&31)+Math.floor(((destination>>6)&31)*keep/30);
 const b=(source&31)+Math.floor((destination&31)*keep/30);
 return (r<<11)|(g<<6)|b;
}
function validateActor(actor){
 require(actor&&actor.profile===PROFILE&&actor.schema_version===1,'profile');
 require((actor.resource===1348&&actor.source==='np618')||(actor.resource===1420&&actor.source==='np620'),'identity');
 require(actor.key===`npc:${actor.resource}`&&actor.directions===1&&
  JSON.stringify(actor.placement_offset)==='[0,0]'&&!Object.hasOwn(actor,'atlas'),'body placement');
 const clip=actor.clips?.['0:0'];
 require(Object.keys(actor.clips).length===1&&clip?.duration===1500&&clip.ina_steps===30&&
  clip.loop_delay_ms===0&&clip.steps?.length===30&&actor.textures?.length===30,'timeline');
 for(let i=0;i<30;i++){
  const s=clip.steps[i],t=actor.textures[i];
  require(s.texture===i&&s.ms===50&&s.ina_step===i,'step');
  require(t&&integer(t.dx,-32768,32767)&&integer(t.dy,-32768,32767)&&
   integer(t.w,1,511)&&integer(t.h,1,511)&&Array.isArray(t.pixels)&&t.pixels.length<=t.w*t.h,'frame');
  let previous=-1;
  for(const p of t.pixels){
   require(Array.isArray(p)&&p.length===4,'pixel tuple');
   const [x,y,keep,color]=p,index=y*t.w+x;
   require(integer(x,0,t.w-1)&&integer(y,0,t.h-1)&&integer(keep,6,29)&&integer(color,0,32767)&&index>previous,'pixel');
   require([10,5,0].every(shift=>((color>>shift)&31)+Math.floor(31*keep/30)<=31),'overflow');
   previous=index;
  }
 }
 prepared.add(actor);return true;
}
// Returns true for a supported offscreen frame too, so callers do not substitute
// a monster/placeholder merely because the original sprite is outside the clip.
function draw(ctx,actor,textureIndex,position,camera){
 if(!actor||typeof actor!=='object'||!integer(textureIndex,0,29))return false;
 try{if(!prepared.has(actor))validateActor(actor)}catch(_){return false}
 if(![position?.x,position?.y,camera?.x,camera?.y].every(Number.isFinite))return false;
 const t=actor.textures[textureIndex];
 const x=Math.round(position.x-camera.x+t.dx),y=Math.round(position.y-camera.y+t.dy);
 const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+t.w),bottom=Math.min(ctx.canvas.height,y+t.h);
 if(right<=left||bottom<=top)return true;
 const region=ctx.getImageData(left,top,right-left,bottom-top),data=region.data;
 for(const [px,py,keep,color] of t.pixels){
  const sx=x+px,sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
  const index=((sy-top)*region.width+sx-left)*4;
  const destination=((data[index]>>3)<<11)|((data[index+1]>>2)<<5)|(data[index+2]>>3);
  const out=blend(color,keep,destination),r=(out>>11)&31,g=(out>>5)&63,b=out&31;
  data[index]=(r<<3)|(r>>2);data[index+1]=(g<<2)|(g>>4);data[index+2]=(b<<3)|(b>>2);
 }
 // No globalAlpha, source-over or color key. Missing records remain byte-identical.
 ctx.putImageData(region,left,top);return true;
}
// One local script contains both tall NPCs. Never publish a partial pair, or
// issue a fresh request on every frame if this cache entry is missing.
let loading=null,assets=null;
function load(){
 if(loading)return loading;
 loading=new Promise((resolve,reject)=>{
  function accept(){
   const pair=root.NPC_MARKED_ASSETS;
   require(pair&&Object.keys(pair).length===2,'pair');
   for(const key of ['npc:1348','npc:1420']){
    require(Object.hasOwn(pair,key)&&pair[key]?.key===key,'resource key');
    validateActor(pair[key]);
   }
   assets=pair;resolve(pair);
  }
  if(root.NPC_MARKED_ASSETS){accept();return}
  const script=document.createElement('script');
  script.src='npc-marked-assets.js';script.async=true;
  script.onerror=()=>{script.remove();reject(Error('Marked NPC resource unavailable'))};
  script.onload=()=>{script.remove();try{accept()}catch(e){reject(e)}};
  document.head.append(script);
 });
 return loading;
}
const api={PROFILE,validateActor,draw,blend,load,get assets(){return assets}};root.NpcMarkedRenderer=api;
if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof window!=='undefined'?window:globalThis);
