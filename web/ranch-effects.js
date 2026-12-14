/* The second bank of five pasture actors shares the body's attack clock.
   Only the marked pixels are blended, after the ordinary base atlas. */
(function(root){
 'use strict';
 const pins=new Map([
  [1005,['mh291','sha256-FLE+Xk6hoPkF0CUw4BabIPU19pyzyvTaLssxP/ayCr4=']],
  [1016,['mh302','sha256-FOZKna1/Z9CvWednqeZzv8mbcOIV76erdYD6sG3ONyo=']],
  [1026,['mh312','sha256-HWAscIQD0b6WY9sm+Q/Su7QLa2XA2/4ykaYQVaynao8=']],
  [1029,['mh315','sha256-j4RaoF1VMNFxhvxfxfBYOkjbsQ+00L7dq+Xwscjej2I=']],
  [1054,['mh341','sha256-jZPwXL47BhhSnEAEvyvlecooELEePoPcujFAxWpbadM=']]
 ]);
 const packs=new Map(),loads=new Map();
 const check=value=>{if(!value)throw Error('牧场特效资源不匹配')};
 function decode(id,text){
  check(pins.has(id)&&typeof text==='string'&&text.length<=3400000);
  const raw=atob(text),bytes=new Uint8Array(raw.length);
  for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
  const v=new DataView(bytes.buffer);
  check(raw.slice(0,4)==='RE01'&&v.getUint16(4,true)===id);
  const steps=bytes[6],count=bytes[7],frames=[];
  check(steps>=17&&steps<=19&&[45,50].includes(count));
  let offset=8+steps*32;
  for(let i=0;i<count;i++){
   const x=v.getInt16(offset,true),y=v.getInt16(offset+2,true);
   const w=v.getUint16(offset+4,true),h=v.getUint16(offset+6,true),n=v.getUint32(offset+8,true);
   offset+=12;
   check(w<512&&h<512&&(w===0)===(h===0)&&n<=w*h&&offset+n*7<=bytes.length);
   frames.push({x,y,w,h,start:offset,end:offset+n*7});
   offset+=n*7;
  }
  check(offset===bytes.length);
  return {v,steps,frames};
 }
 function load(id){
  if(!pins.has(id))return Promise.resolve(false);
  if(!loads.has(id))loads.set(id,new Promise(resolve=>{
   const script=document.createElement('script');
   script.src='ranch-effects/'+id+'.js';
   script.integrity=pins.get(id)[1];
   script.onerror=()=>{script.remove();resolve(false)};
   script.onload=()=>{
    try{packs.set(id,decode(id,script.ranchData));resolve(true)}
    catch{resolve(false)}
    finally{script.remove();delete script.ranchData}
   };
   document.head.append(script);
  }));
  return loads.get(id);
 }
 function draw(ctx,id,body,clip,direction,step,pos,camera){
  const pack=packs.get(id),blend=root.Pet543Renderer?.blend;
  if(!pack||!blend||body.source!==pins.get(id)[0]||
     !Number.isInteger(direction)||direction<0||direction>7||
     clip!==body.clips['2:'+direction]||clip.steps.length!==pack.steps)return false;
  const index=clip.steps.indexOf(step);
  if(index<0||step.ms!==50)return false;
  const texture=body.textures[step.texture],{v,frames}=pack;
  const offset=8+4*(direction*pack.steps+index);
  const base=v.getUint16(offset,true),ref=v.getUint16(offset+2,true);
  if(!texture||texture.source_frame!==(base&32767)||texture.flip!==(base>=32768))return false;
  const f=frames[ref&32767],flip=ref>=32768;
  if(!f||f.start===f.end)return false;
  // Match export_actor's reflected atlas anchor, including fractional cameras.
  const x=Math.round(pos.x+(flip?-f.x-f.w:f.x)-camera.x),y=Math.round(pos.y+f.y-camera.y);
  const l=Math.max(x,0),t=Math.max(y,0),r=Math.min(ctx.canvas.width,x+f.w),b=Math.min(ctx.canvas.height,y+f.h);
  if(!(r>l&&b>t))return false;
  const image=ctx.getImageData(l,t,r-l,b-t),pixels=image.data;
  for(let p=f.start;p<f.end;p+=7){
   const u=v.getUint16(p,true),px=x+(flip?f.w-1-u:u),py=y+v.getUint16(p+2,true);
   if(px<l||px>=r||py<t||py>=b)continue;
   const i=4*((py-t)*image.width+px-l);
   const dst=((pixels[i]>>3)<<11)|((pixels[i+1]>>2)<<5)|(pixels[i+2]>>3);
   const word=blend(v.getUint16(p+5,true),v.getUint8(p+4),dst);
   const red=word>>11,green=(word>>5)&63,blue=word&31;
   pixels[i]=(red<<3)|(red>>2);pixels[i+1]=(green<<2)|(green>>4);pixels[i+2]=(blue<<3)|(blue>>2);
  }
  ctx.putImageData(image,l,t);
  return true;
 }
 root.RanchEffects=Object.freeze({supports:id=>pins.has(id),load,draw});
})(typeof window==='undefined'?globalThis:window);
