/* T040: original it001/fi001 frames. Selection is independent of pet sex.
 * PNGs contain losslessly recoverable RGB555 channel levels; T044 ordinary
 * RGB565 load conversion doubles G5 into G6 without bit replication.
 * Original Windows random sequence/cadence is unverified.
 */
(function(root){
'use strict';
const PROFILE='1707-core-icons-v1', RANDOM='random16_mod65535';
const fail=reason=>({ok:false,reason});
const integer=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
function canvasFactory(w,h){const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;return canvas}
function imageLoader(url){return new Promise((resolve,reject)=>{const image=new Image();image.onload=()=>resolve(image);image.onerror=()=>reject(Error('Core icon image unavailable'));image.src=url})}
function tintWord(intensity,tint,mode='RGB565'){
 const r=Math.floor(intensity*(tint>>>10)/31),g=Math.floor(intensity*((tint>>>5)&31)/31),b=Math.floor(intensity*(tint&31)/31);
 return ((r<<(mode==='RGB565'?11:10))|(g<<(mode==='RGB565'?6:5))|b)&65535;
}
class CoreIconRenderer {
 constructor(manifest,baseURL='',options={}){
  this.manifest=manifest;this.baseURL=baseURL?String(baseURL).replace(/\/?$/,'/'):'';
  this.colorMode=options.colorMode||'RGB565';this.cacheLimit=integer(options.cacheLimit,1,256)?options.cacheLimit:64;
  this._createCanvas=options.createCanvas||canvasFactory;this._loadImage=options.loadImage||imageLoader;this._random=options.random||Math.random;
  this._generation=0;this._cache=new Map();this._sources=new Map();this.ready=false;this.reason='Core icon assets not loaded';
 }
 _validate(){
  const m=this.manifest;
  if(!m||m.profile!==PROFILE||m.supported!==true||!m.sources||!m.monsters)throw Error('Unsupported core icon manifest');
  if(!['RGB555','RGB565'].includes(this.colorMode))throw Error('Unsupported core icon color mode');
  if(!Array.isArray(m.placement?.ground_logical_offset)||m.placement.ground_logical_offset.length!==2||!m.placement.ground_logical_offset.every(Number.isFinite))throw Error('Missing ground placement contract');
  for(const name of ['it001','fi001']){
   const s=m.sources[name];
   if(!s||!integer(s.atlas_width,1,8192)||!integer(s.atlas_height,1,8192)||!Array.isArray(s.textures)||s.textures.length!==s.frame_count)throw Error('Invalid core icon source');
   if(![s.atlas,s.intensity_atlas].every(path=>typeof path==='string'&&/^[\w-]+\.png$/.test(path)))throw Error('Invalid core icon asset path');
   for(let i=0;i<s.textures.length;i++){
    const t=s.textures[i];
    if(!t||t.frame!==i||!integer(t.w,1,1024)||!integer(t.h,1,1024)||!integer(t.sx,0,s.atlas_width-t.w)||!integer(t.sy,0,s.atlas_height-t.h)||!Array.isArray(t.source_xy)||t.source_xy.length!==2||!t.source_xy.every(Number.isInteger)||!Array.isArray(t.anchor)||t.anchor.length!==2||!t.anchor.every((v,j)=>v===-t.source_xy[j]))throw Error('Invalid core icon frame metadata');
   }
  }
 }
 // Invalidating also prevents a late load from publishing assets for an old owner.
 invalidate(){this._generation++;this.ready=false;this.reason='Core icon load invalidated';this._sources.clear();this._cache.clear()}
 async load({isCurrent=()=>true}={}){
  const generation=++this._generation;this.ready=false;this.reason='Core icon assets loading';this._sources.clear();this._cache.clear();
  try{
   this._validate();
   const sources=await Promise.all(['it001','fi001'].map(async name=>{
    const s=this.manifest.sources[name];
    const [atlas,b5]=await Promise.all([this._loadImage(this.baseURL+s.atlas),this._loadImage(this.baseURL+s.intensity_atlas)]);
    for(const image of [atlas,b5])if((image.naturalWidth||image.width)!==s.atlas_width||(image.naturalHeight||image.height)!==s.atlas_height)throw Error('Core icon image size mismatch');
    const scratch=this._createCanvas(s.atlas_width,s.atlas_height),ctx=scratch.getContext('2d',{willReadFrequently:true});
    if(!ctx)throw Error('Core icon canvas unavailable');
    ctx.drawImage(b5,0,0);const intensity=ctx.getImageData(0,0,s.atlas_width,s.atlas_height).data;
    ctx.clearRect(0,0,s.atlas_width,s.atlas_height);ctx.drawImage(atlas,0,0);const originalImage=ctx.getImageData(0,0,s.atlas_width,s.atlas_height),original=originalImage.data;
    for(let i=0;i<intensity.length;i+=4)if(intensity[i]>31||intensity[i]!==intensity[i+1]||intensity[i]!==intensity[i+2]||![0,255].includes(intensity[i+3])||intensity[i+3]!==original[i+3])throw Error('Invalid core icon B5 or alpha');
    if(this.colorMode==='RGB565'){
     // AN loader 45ac19 -> 454ca0: G6 = 2*G5, not 555 preview expansion.
     for(let i=0;i<original.length;i+=4)if(original[i+3])original[i+1]=Math.floor(Math.round(original[i+1]*31/255)*2*255/63);
     ctx.putImageData(originalImage,0,0);
    }
    return [name,{atlas:scratch,intensity}];
   }));
   if(generation!==this._generation||!isCurrent()){if(generation===this._generation)this.reason='Core icon load became stale';return fail('Core icon load became stale')}
   this._sources=new Map(sources);this.ready=true;this.reason='';return {ok:true};
  }catch(error){const reason=error instanceof Error?error.message:'Core icon load failed';if(generation===this._generation){this.ready=false;this.reason=reason}return fail(reason)}
 }
 select(resource,variant,usage,record91=0){
  const m=this.manifest;
  if(!m||m.profile!==PROFILE||m.supported!==true)return fail('Unsupported core icon manifest');
  if(!integer(resource,0,65535)||!Object.prototype.hasOwnProperty.call(m.monsters||{},String(resource)))return fail('Unknown monster resource');
  if(!integer(variant,0,1))return fail('Unsupported variant (only 0/1)');
  if(!integer(record91,0,255))return fail('Invalid raw record91');
  if(!['ground','pocket','portrait'].includes(usage))return fail('Unknown icon usage');
  const monster=m.monsters[resource],special=monster.effect!==0;
  if(!integer(monster.race,0,7)||!integer(monster.portrait,0,566)||!Number.isInteger(monster.effect))return fail('Invalid monster icon mapping');
  const source=usage==='portrait'?'fi001':'it001',action=usage==='ground'?(variant===0?2:1):0,step=usage==='portrait'?monster.portrait:monster.race,frame=source==='fi001'?step:action*8+step;
  const texture=m.sources?.[source]?.textures?.[frame];
  if(!texture||texture.frame!==frame)return fail('Core icon frame missing');
  let tint=null;
  if(variant)tint=special?31:(usage==='ground'?null:31744);
  else if(usage==='pocket'&&record91>0)tint=29632;
  else if(special)tint=RANDOM;
  return {ok:true,resource,variant,usage,record91,source,action,step,frame,layer:0,direction:0,tint,texture};
 }
 _surface(selection){
  if(!selection?.ok)return fail(selection?.reason||'Core icon selection missing');
  if(!this.ready)return fail(this.reason||'Core icon assets unavailable');
  // Re-select so callers cannot accidentally reuse another manifest's metadata.
  const selected=this.select(selection.resource,selection.variant,selection.usage,selection.record91);
  if(!selected.ok)return selected;
  const {source,frame,texture:t}=selected,s=this._sources.get(source),key=source+':'+frame;
  if(!s)return fail('Core icon source unavailable');
  let tint=selected.tint;
  if(tint===RANDOM){const random=this._random();if(!Number.isFinite(random)||random<0||random>=1)return fail('Invalid random sample');tint=Math.floor(random*65535)}
  let entry=this._cache.get(key);
  if(entry)this._cache.delete(key);
  else{
   const canvas=this._createCanvas(t.w,t.h),ctx=canvas.getContext('2d');if(!ctx)return fail('Core icon canvas unavailable');
   entry={canvas,ctx,pixels:ctx.createImageData(t.w,t.h),tint:undefined};
  }
  this._cache.set(key,entry);
  while(this._cache.size>this.cacheLimit)this._cache.delete(this._cache.keys().next().value);
  if(entry.tint!==tint){
   if(tint===null){entry.ctx.clearRect(0,0,t.w,t.h);entry.ctx.drawImage(s.atlas,t.sx,t.sy,t.w,t.h,0,0,t.w,t.h)}
   else{
    const out=entry.pixels.data,width=this.manifest.sources[source].atlas_width;
    for(let y=0;y<t.h;y++)for(let x=0;x<t.w;x++){
     const input=((t.sy+y)*width+t.sx+x)*4,index=(y*t.w+x)*4,word=tintWord(s.intensity[input],tint,this.colorMode),is565=this.colorMode==='RGB565';
     out[index]=Math.floor(((word>>>(is565?11:10))&31)*255/31);
     out[index+1]=Math.floor(((word>>>5)&(is565?63:31))*255/(is565?63:31));
     out[index+2]=Math.floor((word&31)*255/31);out[index+3]=s.intensity[input+3];
    }
    entry.ctx.putImageData(entry.pixels,0,0);
   }
   entry.tint=tint;
  }
  return {ok:true,canvas:entry.canvas,selection:selected,tint};
 }
 // Ground x/y is the logical world point; UI x/y is direct top-left blit.
 draw(ctx,selection,x,y,{placement=selection?.usage==='ground'?'ground':'ui',scale=1}={}){
  if(!ctx||!Number.isFinite(x)||!Number.isFinite(y)||!Number.isFinite(scale)||scale<=0||!['ground','ui'].includes(placement))return fail('Invalid core icon draw placement');
  const rendered=this._surface(selection);if(!rendered.ok)return rendered;
  const t=rendered.selection.texture;
  if(placement==='ground'){const offset=this.manifest.placement.ground_logical_offset;x+=(offset[0]+t.source_xy[0])*scale;y+=(offset[1]+t.source_xy[1])*scale}
  ctx.save();try{ctx.imageSmoothingEnabled=false;ctx.drawImage(rendered.canvas,x,y,t.w*scale,t.h*scale)}finally{ctx.restore()}
  return {ok:true,tint:rendered.tint,rect:{x,y,w:t.w*scale,h:t.h*scale},selection:rendered.selection};
 }
 // Without a target this returns a borrowed, bounded cached canvas; do not attach
 // it to multiple DOM nodes. Give each UI slot its own persistent target canvas.
 render(selection,target){
  const rendered=this._surface(selection);if(!rendered.ok)return rendered;
  if(target===rendered.canvas)return rendered;
  if(target){const {w,h}=rendered.selection.texture;if(target.width!==w)target.width=w;if(target.height!==h)target.height=h;const ctx=target.getContext('2d');if(!ctx)return fail('Core icon canvas unavailable');ctx.clearRect(0,0,w,h);ctx.drawImage(rendered.canvas,0,0);return {...rendered,canvas:target}}
  return rendered;
 }
 get cacheSize(){return this._cache.size}
}
CoreIconRenderer.tintWord=tintWord;
root.CoreIconRenderer=CoreIconRenderer;
if(typeof module!=='undefined'&&module.exports)module.exports=CoreIconRenderer;
})(typeof window!=='undefined'?window:globalThis);
