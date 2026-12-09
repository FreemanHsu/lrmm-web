/* T931: fixed original 543, ordered destination-aware RGB565 body rendering. */
(function(root){
'use strict';
const PROFILE='1707-pet543-mixed-rgb565-v1',prepared=new WeakMap(),COUNTS=[24,16,24,24,12,25];
const PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/monster.sct":"accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820","data/sprite/mh124.ina":"cb87af80fce0df873af6e07e958f2c5af6d54337afa636937718269cdad7d631","data/sprite/mh124.an":"86ac134552d0df95119797f68424200d5383c89230310773e261160ef393c2e8","data/sprite/mh248.an":"ef7e70e3f1a797a002d2e0f4e8caf21dc0939c64607e667d2f8ad80a26ef374b"};
const integer=(n,a,b)=>Number.isInteger(n)&&n>=a&&n<=b;
const require=(ok,message)=>{if(!ok)throw Error('Unsupported pet543: '+message)};
function auxOffset([a,b,c],d){const ah=Math.trunc(a/2),ch=Math.trunc(c/2);
 return [[a,b+c],[a+ch,b-ah+c],[c,b-a],[ch-a,b-ah-c],[-a,b-c],[-a-ch,b+ah-c],[-c,b+a],[a-ch,b+c+ah]][d];}
function blend(source,keep,destination){
 const r=((source>>10)&31)+Math.floor(((destination>>11)&31)*keep/30),
 g=((source>>5)&31)+Math.floor(((destination>>6)&31)*keep/30),
 b=(source&31)+Math.floor((destination&31)*keep/30);
 return (((r<<5)|g)<<6|b)&65535;
}
function freeze(value){
 if(value&&typeof value==='object'&&!Object.isFrozen(value)){for(const child of Object.values(value))freeze(child);Object.freeze(value)}
}
function validate(pack){
 if(pack&&prepared.has(pack))return true;
 require(pack&&pack.profile===PROFILE&&pack.schema_version===1&&pack.resource===543&&pack.directions===8,'identity');
 require(pack.source_sha256&&Object.keys(pack.source_sha256).length===5&&Object.entries(PINS).every(([n,h])=>pack.source_sha256[n]===h),'source fingerprints');
 require(!Object.hasOwn(pack,'atlas')&&pack.layers?.length===2,'layers');
 const views=[[],[]];
 for(let l=0;l<2;l++){
  const layer=pack.layers[l];require(layer.source===['mh124','mh248'][l]&&layer.format===['ordinary_rgb555','marked_rgb565'][l]&&layer.frames?.length===[145,340][l],'source frames');
  require(layer.pixel_encoding===['base64-le-u16x-u16y-u16color','base64-le-u16x-u16y-u8keep-u16color'][l],'encoding');
  let total=0;
  for(const f of layer.frames){
   require(f&&integer(f.x,-32768,32767)&&integer(f.y,-32768,32767)&&integer(f.width,0,511)&&integer(f.height,0,511)&&integer(f.pixel_count,0,f.width*f.height)&&typeof f.pixels_base64==='string','extent');
   require((f.width===0)===(f.height===0),'empty extent');
   total+=f.pixel_count;require(total<=2000000,'pixel bound');let previous=-1;
   const stride=l?7:6,bytes=f.pixel_count*stride;
   require(f.pixels_base64.length===Math.ceil(bytes/3)*4&&/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(f.pixels_base64),'base64');
   const decoded=atob(f.pixels_base64);require(decoded.length===bytes,'byte count');
   const buffer=new Uint8Array(bytes);for(let i=0;i<bytes;i++)buffer[i]=decoded.charCodeAt(i);
   const view=new DataView(buffer.buffer);views[l].push(view);
   for(let i=0;i<bytes;i+=stride){
    const x=view.getUint16(i,true),y=view.getUint16(i+2,true),index=y*f.width+x;
    require(x<f.width&&y<f.height&&index>previous,'pixel position');
    require(l?(view.getUint8(i+4)<=30&&view.getUint16(i+5,true)<=32767):view.getUint16(i+4,true)<=32767,'color');previous=index;
   }
  }
 }
 require(pack.clips&&Object.keys(pack.clips).length===48,'clips');
 for(let a=0;a<6;a++)for(let d=0;d<8;d++){
  const clip=pack.clips[a+':'+d];require(clip?.duration===COUNTS[a]*50&&clip.steps?.length===COUNTS[a],'timeline');
  for(let i=0;i<clip.steps.length;i++){
   const step=clip.steps[i];require(step.ms===50&&step.ina_step===i&&step.layers?.length===2,'step');
   let ox=0,oy=0;const order=a===5||![3,4,5].includes(d)?[0,1]:[1,0];
   for(let k=0;k<2;k++){
    const r=step.layers[k],l=order[k],visible=!(a===5&&i===24),rd=(d+(a===5&&d%2===0?1:0))%8;
    require(r.layer===l&&r.order===k&&r.visible===visible&&r.flags===(visible?32:0)&&r.direction===rd&&r.flip===(rd>=5),'reference');
    require(Array.isArray(r.raw_aux)&&r.raw_aux.length===3&&r.raw_aux.every(v=>integer(v,-128,127)),'aux');
    require(a===4||r.raw_aux.every(v=>v===0),'unexpected aux');
    const delta=visible?auxOffset(r.raw_aux,rd):[0,0];ox+=delta[0];oy+=delta[1];
    require(JSON.stringify(r.delta)===JSON.stringify(delta)&&JSON.stringify(r.offset)===JSON.stringify([ox,oy]),'cumulative offset');
    if(visible){const bank=rd>=5?4-rd%4:rd;
     require(integer(r.source_frame,0,[28,67][l])&&r.frame===r.source_frame+[29,68][l]*bank&&pack.layers[l].frames[r.frame]?.pixel_count>0,'frame');
    }else require(r.frame===-1&&r.source_frame===-1,'hidden frame');
   }
  }
 }
 freeze(pack);prepared.set(pack,views);return true;
}
function draw(ctx,pack,action,direction,elapsed,position,camera){
 if(!pack||typeof pack!=='object'||!integer(action,0,5)||!integer(direction,0,7)||!Number.isFinite(elapsed)||elapsed<0)return false;
 if(![position?.x,position?.y,camera?.x,camera?.y].every(Number.isFinite))return false;
 try{if(!prepared.has(pack))validate(pack)}catch(_){return false}
 const clip=pack.clips[action+':'+direction],step=clip.steps[Math.floor((elapsed%clip.duration)/50)];
 const layers=[];
 for(const ref of step.layers){
  if(!ref.visible)continue;
  const f=pack.layers[ref.layer].frames[ref.frame],x=Math.round(position.x-camera.x+ref.offset[0]+(ref.flip?-f.x-f.width+1:f.x)),y=Math.round(position.y-camera.y+ref.offset[1]+f.y);
  layers.push({ref,f,x,y,view:prepared.get(pack)[ref.layer][ref.frame]});
 }
 if(!layers.length)return true;
 const left=Math.max(0,Math.min(...layers.map(l=>l.x))),top=Math.max(0,Math.min(...layers.map(l=>l.y))),
 right=Math.min(ctx.canvas.width,Math.max(...layers.map(l=>l.x+l.f.width))),bottom=Math.min(ctx.canvas.height,Math.max(...layers.map(l=>l.y+l.f.height)));
 if(right<=left||bottom<=top)return true;
 const region=ctx.getImageData(left,top,right-left,bottom-top),data=region.data;
 for(const {ref,f,x,y,view} of layers){
  const stride=ref.layer?7:6;
  for(let i=0;i<view.byteLength;i+=stride){
   const px=view.getUint16(i,true),py=view.getUint16(i+2,true);
   const sx=x+(ref.flip?f.width-1-px:px),sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
   const index=((sy-top)*region.width+sx-left)*4;
   const source=view.getUint16(i+(ref.layer?5:4),true);
   const word=ref.layer?blend(source,view.getUint8(i+4),((data[index]>>3)<<11)|((data[index+1]>>2)<<5)|(data[index+2]>>3)):
    (((source>>10)&31)<<11)|(((source>>5)&31)<<6)|(source&31);
   const r=(word>>11)&31,g=(word>>5)&63,b=word&31;
   data[index]=(r<<3)|(r>>2);data[index+1]=(g<<2)|(g>>4);data[index+2]=(b<<3)|(b>>2);
   if(ref.layer===0)data[index+3]=255;
  }
 }
 ctx.putImageData(region,left,top);return true;
}
let loading=null;
function ready(){return !!root.PET543_ASSETS&&prepared.has(root.PET543_ASSETS)}
function load(){
 if(ready())return Promise.resolve(root.PET543_ASSETS);
 if(loading)return loading;
 loading=new Promise((resolve,reject)=>{
  if(root.PET543_ASSETS){try{validate(root.PET543_ASSETS);resolve(root.PET543_ASSETS)}catch(e){reject(e)}return}
  const script=document.createElement('script');script.src='pet543/pet543-assets.js';script.async=true;
  const fail=()=>{script.remove();reject(Error('543原外观资源加载失败'))};
  script.onerror=fail;script.onload=()=>{try{validate(root.PET543_ASSETS);script.remove();resolve(root.PET543_ASSETS)}catch(_){fail()}};
  document.head.append(script);
 });
 return loading;
}
const api={PROFILE,validate,draw,blend,load,ready};root.Pet543Renderer=api;
if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof window!=='undefined'?window:globalThis);
