()=>{
 const strip=document.createElement('canvas');
 strip.id='ranch-strip';strip.width=1250;strip.height=310;
 strip.style.cssText='position:fixed;top:0;left:0;z-index:1000000';
 document.body.append(strip);
 let column=0;
 window.ranchCheck=async(rid,frames)=>{
  const check=(ok,why)=>{if(!ok)throw Error(rid+' '+why)};
  const body=GAMEPLAY_ASSETS[rid],image=gameplay.images[rid];
  await image.decode();
  const w=400,h=360,canvas=document.createElement('canvas');
  canvas.width=w;canvas.height=h;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});
  const actor=Object.create(GameplayUI.prototype);
  const camera={x:11.65,y:7.5};
  Object.assign(actor,{ctx,images:{[rid]:image},actorAssets:{[rid]:body},attacks:new Map(),v:{camera}});
  const base={direction:0,pos:{x:211.8,y:246.4},elapsed:0,action:0};
  check(actor.sprite(rid,base,0,'4:1'),'idle');
  const loading=RanchEffects.load(rid);
  check(loading===RanchEffects.load(rid)&&await loading,'load once');
  const bank=frames.map(([x,y,raw])=>{
   const bytes=Uint8Array.from(atob(raw),c=>c.charCodeAt(0));
   return {x,y,data:new DataView(bytes.buffer)};
  });
  let comparisons=0,painted=0,clipped=0;
  const compare=(d,i,pos,action=2,forced=false)=>{
   const clip=body.clips[action+':'+d],f=body.textures[clip.steps[i].texture];
   const reset=()=>{ctx.fillStyle='rgb(59,92,126)';ctx.fillRect(0,0,w,h)};
   reset();
   ctx.drawImage(image,f.sx,f.sy,f.w,f.h,Math.round(pos.x+f.dx-camera.x),Math.round(pos.y+f.dy-camera.y),f.w,f.h);
   const expected=ctx.getImageData(0,0,w,h).data;
   // Bank reflection is independent of the exported direction and flip table.
   const shift=(rid===1005||rid===1029)?1:0;
   const ref=bank[Math.min(d,8-d)*(bank.length/5)+Math.floor((i+shift)/2)];
   if(action===2){
    for(let j=0;j<ref.data.byteLength;j+=7){
     const u=ref.data.getUint16(j,true),v=ref.data.getUint16(j+2,true);
     const x=Math.round(pos.x-camera.x)+(d<5?ref.x+u:-1-ref.x-u),y=Math.round(pos.y-camera.y)+ref.y+v;
     if(x<0||y<0||x>=w||y>=h)continue;
     const k=(y*w+x)*4,src=ref.data.getUint16(j+5,true),keep=ref.data.getUint8(j+4);
     const combine=(shift,c)=>((src>>shift)&31)+Math.trunc((expected[k+c]>>3)*keep/30);
     const word=((combine(10,0)<<11)|(combine(5,1)<<6)|combine(0,2))&65535;
     const r=word>>11,g=(word>>5)&63,b=word&31;
     expected[k]=r*8+(r>>2);expected[k+1]=g*4+(g>>4);expected[k+2]=b*8+(b>>2);
    }
   }
   reset();
   const pose=forced?{action,direction:d,step:i}:null;
   check(actor.sprite(rid,{...base,pos,action:forced?0:action,direction:d,elapsed:forced?0:i*50},action===5?1:0,'4:1',4,pose),'draw');
   const actual=new Uint32Array(ctx.getImageData(0,0,w,h).data.buffer),target=new Uint32Array(expected.buffer);
   for(let k=0;k<actual.length;k++)if(actual[k]!==target[k])throw Error([rid,action,d,i,k,actual[k],target[k]].join('/'));
   return ref.data.byteLength>0;
  };
  for(let d=0;d<8;d++){
   const clip=body.clips['2:'+d];
   for(let i=0;i<clip.steps.length;i++){
    painted+=Number(compare(d,i,base.pos));comparisons++;
    if(d===6&&i===10)strip.getContext('2d').drawImage(canvas,75,20,250,310,250*(column%5),0,250,310);
   }
   compare(d,10,{x:d%2?12:400,y:d<4?37:361},2,true);clipped++;
   for(const action of [0,1,3,4,5])compare(d,0,base.pos,action);
  }
  const clip=body.clips['2:0'];
  check(!RanchEffects.draw(ctx,rid,{...body,source:'changed'},clip,0,clip.steps[10],base.pos,camera),'changed body');
  check(!RanchEffects.draw(ctx,rid,body,clip,1,clip.steps[10],base.pos,camera),'wrong direction');
  check(!RanchEffects.draw(ctx,rid,body,clip,0,{...clip.steps[10]},base.pos,camera),'stale step');
  column++;
  return {directions:8,comparisons,painted,clipped,otherActions:40};
 };
}
