async ({key,ground,objects})=>{
 const load=async text=>{
  const image=new Image();
  image.src='data:image/png;base64,'+text;
  await image.decode();
  return image;
 };
 const data=window.MAP_WORLDS[key];
 MapObjectRenderer.validateWorld(data);
 ground=await load(ground);objects=await load(objects);
 const canvas=document.createElement('canvas');
 canvas.width=256;canvas.height=192;
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 const player={pos:{x:-50000,y:-50000}};
 const tiles={}, positive=data.objects.filter(o=>o.speed>0);
 const byID=new Map(),initial=new Set();
 const spans=new Map();
 let active=null,desired=null;
 const draw=ctx.drawImage.bind(ctx);
 ctx.drawImage=(im,...a)=>{
  if(active){
   if(im!==objects||a.length!==8||a.some((v,i)=>v!==active.expected[i]))throw Error('texture or bounds');
   active.calls++;
  }
  draw(im,...a);
 };
 const original=MapObjectRenderer.draw;
 MapObjectRenderer.draw=(context,atlas,o,t,camera,alpha)=>{
  if(o!==desired)return original(context,atlas,o,t,camera,alpha);
  if(active||o.texture===undefined||data.textures[o.texture]!==t||t.render_kind!==undefined||
     atlas!==objects||context!==ctx||!alpha||t.w<=0||t.h<=0||
     t.sx<0||t.sy<0||t.sx+t.w>atlas.naturalWidth||t.sy+t.h>atlas.naturalHeight)throw Error('invalid object');
  active={calls:0,expected:[t.sx,t.sy,t.w,t.h,128-Math.floor(t.w/2),96-Math.floor(t.h/2),t.w,t.h]};
  original(context,atlas,o,t,camera,alpha);
  if(active.calls!==1)throw Error('draw count '+active.calls);
  const now=performance.now();
  if(spans.has(o.id)){
   const s=spans.get(o.id);
   s.first??=now;s.last=now;
  }
 };
 function render(object,buffered){
  desired=object;
  const t=data.textures[object.texture];
  const camera={x:object.x+t.dx+Math.floor(t.w/2)-128,y:object.y+t.dy+Math.floor(t.h/2)-96};
  let picked=0;
  const inspect=o=>{
   if(object.id!==o.id)return;
   const source=active?.expected.slice(0,4);
   active=null;
   if(!source||!source.every((v,i)=>v===[t.sx,t.sy,t.w,t.h][i]))throw Error('source');
   const sig=[...source,o.action,o.step,o.texture,t.frame].join(',');
   if(byID.has(o.id)&&byID.get(o.id)!==sig)throw Error('changed source '+o.id);
   byID.set(o.id,sig);
   picked++;
  };
  WorldScene.begin({ctx,data,ground,objects,player,camera,inspect,buffered}).finish();
  if(active||picked!==1)throw Error('target draws '+picked);
 }
 for(const o of data.objects){
  render(o,false);
  initial.add(o.id);
 }
 for(const o of positive)spans.set(o.id,{});
 const elapsed=()=>Math.min(...Array.from(spans.values(),s=>s.last-s.first));
 let times=0,changed=0;
 do{
  for(const o of positive){
   render(o,Boolean(times%2));
   const pixels=ctx.getImageData(120,88,16,16).data;
   if(!tiles[o.id])tiles[o.id]=pixels;
   if(!pixels.every((v,i)=>tiles[o.id][i]===v))changed++;
  }
  times++;
  if(elapsed()>=12000)break;
  await new Promise(resolve=>setTimeout(resolve,250));
 }while(times<80);
 return {map:key,objects:initial.size,targets:positive.map(o=>[o.id,byID.get(o.id),Math.floor(spans.get(o.id).last-spans.get(o.id).first)]),
         changed,times,elapsed:Math.floor(elapsed())};
}
