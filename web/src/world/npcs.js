/* The local map supplies scenery. A service always comes from the current
   game's own projection, never a script name, atlas frame or nearby sprite. */
(function(root){
'use strict';

function people(pack,map,services){
 const ids=new Set(services.map(p=>p.resource)),cells=new Set(services.map(p=>p.cell.join(',')));
 const actors=[];
 for(const [resource,x,y] of pack.maps[map]||[]){
  if(ids.has(resource)||cells.has(x+','+y))continue;
  actors.push({...pack.people[resource],resource,cell:[x,y],key:'scenery:'+resource});
 }
 for(const service of services){
  const source=pack.people[service.resource];
  actors.push({...service,pause:source?.pause??3000});
 }
 return actors;
}
function texture(pack,actor,elapsed){
 const clip=pack.clips[actor.sprite],steps=clip.steps;
 const i=Math.floor(Math.max(0,elapsed)%(steps.length*50+actor.pause)/50);
 return pack.sheets[clip.sheet].frames[steps[i]??steps[0]];
}
async function load(pack,map,read){
 if(pack.version!==1)throw Error('NPC resource version');
 const sheets=new Set(['npc-atlas.png']);
 for(const [id] of pack.maps[map]||[])sheets.add(pack.clips[pack.people[id].sprite].sheet);
 const images=new Map();
 await Promise.all([...sheets].map(async name=>{
  const image=await read(name),sheet=pack.sheets[name];
  if(sheet.width!==image.naturalWidth||sheet.height!==image.naturalHeight)throw Error('NPC atlas '+name);
  images.set(name,image);
 }));
 return new Layer(pack,map,images);
}
function surface(w,h){
 const canvas=document.createElement('canvas');
 canvas.width=w;canvas.height=h;
 return canvas.getContext('2d',{willReadFrequently:true});
}
// Sample atlas pixels only on actual hit candidates. Reading the live world
// for hit detection would accidentally include the opaque ground below them.
function pixels(cache,image,t){
 let data=cache.get(t);
 if(!data){
  const paint=surface(t.w,t.h);
  paint.drawImage(image,t.sx,t.sy,t.w,t.h,0,0,t.w,t.h);
  data=paint.getImageData(0,0,t.w,t.h).data;
  paint.canvas.width=paint.canvas.height=0;
  cache.set(t,data);
 }
 return data;
}
function highlight(source,t){
 const paint=surface(t.w+2,t.h+2);
 // R14/R16 show red one pixel to either side only. Tint the sprite
 // separately so the white wash never turns the outline pink.
 for(const x of [0,2])paint.drawImage(source,t.sx,t.sy,t.w,t.h,x,1,t.w,t.h);
 paint.globalCompositeOperation='source-in';
 paint.fillStyle='#ff0000';paint.fillRect(0,0,t.w+2,t.h+2);
 const actor=surface(t.w,t.h);
 actor.drawImage(source,t.sx,t.sy,t.w,t.h,0,0,t.w,t.h);
 actor.globalCompositeOperation='source-atop';
 actor.fillStyle='#ffffff55';actor.fillRect(0,0,t.w,t.h);
 paint.globalCompositeOperation='source-over';paint.drawImage(actor.canvas,1,1);
 actor.canvas.width=actor.canvas.height=0;
 return paint.canvas;
}
function spriteHit(cache,image,t,x,y,depth,frame){
 return p=>{
  const u=Math.floor(p.x)-x,v=Math.floor(p.y)-y;
  if(u<0||u>=t.w||v<0||v>=t.h||!pixels(cache,image,t)[(v*t.w+u)*4+3])return false;
  return !frame.covered(p,depth,(atlas,f,a,b)=>pixels(cache,atlas,f)[(b*f.w+a)*4+3]===255);
 };
}
function light(ctx,data,t,x,y){
 const l=Math.max(0,x),r=Math.min(ctx.canvas.width,x+t.w);
 const top=Math.max(0,y),end=Math.min(ctx.canvas.height,y+t.h);
 if(l>=r||top>=end)return;
 const region=ctx.getImageData(l,top,r-l,end-top),out=region.data;
 let dst=0;
 for(let row=top;row<end;row++){
  let src=((row-y)*t.w+l-x)*4;
  for(let column=l;column<r;column++,src+=4,dst+=4){
   if(!data[src+3])continue;
   const original=(out[dst]>>3)<<11|(out[dst+1]>>2)<<5|out[dst+2]>>3;
   const value=root.blendEffectRGB565(data[src+1]<<8|data[src+2],data[src],original);
   const red=value>>11,green=value>>5&63,blue=value&31;
   out[dst]=red<<3|red>>2;out[dst+1]=green<<2|green>>4;out[dst+2]=blue<<3|blue>>2;
  }
 }
 ctx.putImageData(region,l,top);
}
class Layer {
 constructor(pack,map,images){
  this.pack=pack;this.map=map;this.images=images;
  this.cache=new WeakMap();this.highlighted=new WeakMap();
 }
 sync(w,npcs){
  if(w===this.world)return;
  this.world=w;
  this.actors=people(this.pack,this.map,npcs?.actors(w)||[]);
 }
 queue(view,frame,now){
  const {game,state,camera,ctx}=view;
  this.sync(state.world,game.npcs);
  this.start??=now;
  const elapsed=view.reducedMotion?.matches?0:now-this.start;
  for(const person of this.actors){
   const clip=this.pack.clips[person.sprite],image=this.images.get(clip.sheet);
   // In both C10 and C11 the clothes merchant starts about 1.35 s
   // after the pet counter. The other observed pair (#33/#80) agrees.
   const lag=this.map==='057'&&person.resource===32?1350:0;
   const pos=root.WorldNavigation.gridToWorld(...person.cell),t=texture(this.pack,person,elapsed-lag);
   const x=Math.round(pos.x+t.dx-camera.x),y=Math.round(pos.y+t.dy-camera.y);
   if(x>=ctx.canvas.width||y>=ctx.canvas.height||x+t.w<=0||y+t.h<=0)continue;
   frame.queue.push({y:pos.y,draw:()=>{
    if(clip.marked)return light(ctx,pixels(this.cache,image,t),t,x,y);
    const id=person.key;
    if(this.hover===id||game.npcs?.selected===id){
     if(!this.highlighted.has(t))this.highlighted.set(t,highlight(image,t));
     ctx.drawImage(this.highlighted.get(t),x-1,y-1);
    }else ctx.drawImage(image,t.sx,t.sy,t.w,t.h,x,y,t.w,t.h);
    game.hits.push({action:'person',id,person,x,y,w:t.w,h:t.h,
     contains:spriteHit(this.cache,image,t,x,y,pos.y,frame)});
   }});
  }
 }
 overlay(view){
  const {game,canvas,pointer,press}=view;
  const hit=pointer&&!press?.moved&&!press?.box&&game.hit(pointer);
  this.hover=hit?.action==='person'?hit.id:null;
  const target=hit?.action==='attack'||hit?.action==='pickup'?hit:null;
  if(game.field)game.field.hover=target?.id;
  const attack=target?.action==='attack';
  if(canvas.dataset&&attack!==(canvas.dataset.aim==='attack')){
   if(attack)canvas.dataset.aim='attack';else delete canvas.dataset.aim;
  }
  const cursor=this.hover||target&&!attack?'pointer':'';
  if(canvas.style.cursor!==cursor)canvas.style.cursor=cursor;
  const key=this.hover||game.npcs?.selected;
  const person=key&&this.actors.find(a=>a.key===key);
  game.npcs?.identify?.(target?.title||person?.name||'',target?.health);
 }
}
const api={load,people,texture,light,Layer,spriteHit,highlight};
if(typeof module==='object'&&module.exports)module.exports=api;
else root.WorldNPC=api;
})(globalThis);
