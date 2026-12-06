'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const CoreIconRenderer=require('../../web/core-icons.js');
const folder=process.env.LRMM_CORE_ICON_ASSETS?path.resolve(process.env.LRMM_CORE_ICON_ASSETS):path.resolve(__dirname,'../../var/t038-core-icons');
// Decode the real generated RGBA PNGs, including all five PNG row filters.
function png(file){
 const bytes=fs.readFileSync(file);assert.equal(bytes.subarray(0,8).toString('hex'),'89504e470d0a1a0a');
 let width,height,compressed=[];
 for(let p=8;p<bytes.length;){const n=bytes.readUInt32BE(p),type=bytes.toString('ascii',p+4,p+8),chunk=bytes.subarray(p+8,p+8+n);p+=n+12;
  if(type==='IHDR'){width=chunk.readUInt32BE(0);height=chunk.readUInt32BE(4);assert.equal(chunk[8],8);assert.equal(chunk[9],6);assert.equal(chunk[12],0)}
  if(type==='IDAT')compressed.push(chunk);
 }
 const raw=zlib.inflateSync(Buffer.concat(compressed)),data=new Uint8ClampedArray(width*height*4),stride=width*4;
 const paeth=(a,b,c)=>{const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);return pa<=pb&&pa<=pc?a:pb<=pc?b:c};
 for(let y=0;y<height;y++){const filter=raw[y*(stride+1)];assert.ok(filter<=4);for(let x=0;x<stride;x++){const i=y*stride+x,a=x>=4?data[i-4]:0,b=y?data[i-stride]:0,c=y&&x>=4?data[i-stride-4]:0;data[i]=(raw[y*(stride+1)+1+x]+[0,a,b,Math.floor((a+b)/2),paeth(a,b,c)][filter])&255}}
 return {width,height,data};
}
class Canvas {
 constructor(width,height){this._width=width;this._height=height;this.data=new Uint8ClampedArray(width*height*4);this.ctx=new Context(this)}
 get width(){return this._width}set width(v){this._width=v;this.data=new Uint8ClampedArray(v*this.height*4)}
 get height(){return this._height}set height(v){this._height=v;this.data=new Uint8ClampedArray(v*this.width*4)}
 getContext(){return this.ctx}
}
class Context {
 constructor(canvas){this.canvas=canvas;this.calls=[];this.imageSmoothingEnabled=true}
 save(){this.smoothing=this.imageSmoothingEnabled}restore(){this.imageSmoothingEnabled=this.smoothing}
 clearRect(x,y,w,h){for(let row=y;row<y+h;row++)this.canvas.data.fill(0,(row*this.canvas.width+x)*4,(row*this.canvas.width+x+w)*4)}
 createImageData(w,h){return {width:w,height:h,data:new Uint8ClampedArray(w*h*4)}}
 getImageData(x,y,w,h){const out=this.createImageData(w,h);for(let row=0;row<h;row++)out.data.set(this.canvas.data.subarray(((y+row)*this.canvas.width+x)*4,((y+row)*this.canvas.width+x+w)*4),row*w*4);return out}
 putImageData(image,x,y){for(let row=0;row<image.height;row++)this.canvas.data.set(image.data.subarray(row*image.width*4,(row+1)*image.width*4),((row+y)*this.canvas.width+x)*4)}
 drawImage(image,...args){
  this.calls.push(args);let sx=0,sy=0,sw=image.width,sh=image.height,dx,dy,dw,dh;
  if(args.length===2){[dx,dy]=args;dw=sw;dh=sh}else if(args.length===4){[dx,dy,dw,dh]=args}else [sx,sy,sw,sh,dx,dy,dw,dh]=args;
  for(let y=0;y<dh;y++)for(let x=0;x<dw;x++){const tx=Math.floor(dx+x),ty=Math.floor(dy+y);if(tx<0||ty<0||tx>=this.canvas.width||ty>=this.canvas.height)continue;const a=((sy+Math.floor(y*sh/dh))*image.width+sx+Math.floor(x*sw/dw))*4,b=(ty*this.canvas.width+tx)*4;this.canvas.data.set(image.data.subarray(a,a+4),b)}
 }
}
const manifest=JSON.parse(fs.readFileSync(path.join(folder,'core-icons.json'))),images=new Map();
const loader=async url=>{const name=url.split('/').pop();if(!images.has(name))images.set(name,png(path.join(folder,name)));return images.get(name)};
const make=(options={},m=manifest)=>new CoreIconRenderer(m,'/core-assets',{createCanvas:(w,h)=>new Canvas(w,h),loadImage:loader,...options});
const hash=data=>crypto.createHash('sha256').update(data).digest('hex');
function expectedPixel(word,tint,mode){
 if(word===null)return [0,0,0,0];
 if(tint===null)return [(word>>10&31)*255/31|0,(word>>5&31)*(mode==='RGB565'?2:1)*255/(mode==='RGB565'?63:31)|0,(word&31)*255/31|0,255];
 // Independent arithmetic reference preserves high red bits until u16 packing.
 const i=word%32,r=Math.floor(i*Math.floor(tint/1024)/31),g=Math.floor(i*(Math.floor(tint/32)%32)/31),b=Math.floor(i*(tint%32)/31);
 const packed=(r*(mode==='RGB565'?2048:1024)+g*(mode==='RGB565'?64:32)+b)%65536;
 return [Math.floor((Math.floor(packed/(mode==='RGB565'?2048:1024))%32)*255/31),Math.floor((Math.floor(packed/32)%(mode==='RGB565'?64:32))*255/(mode==='RGB565'?63:31)),Math.floor((packed%32)*255/31),255];
}
(async()=>{
 const renderer=make({cacheLimit:3});assert.equal(renderer.render(renderer.select(543,0,'pocket')).ok,false);assert.deepEqual(await renderer.load(),{ok:true});
 const resources=[[543,0,124,0],[419,2,279,0],[420,6,284,0],[1318,1,357,0],[2034,6,298,817],[2035,7,296,817]];
 for(const [resource,race,portrait,effect]of resources)for(const variant of [0,1])for(const usage of ['ground','pocket','portrait'])for(const aux of [0,1,255]){
  const s=renderer.select(resource,variant,usage,aux),action=usage==='ground'?(variant?1:2):0,step=usage==='portrait'?portrait:race;
  assert.equal(s.ok,true);assert.equal(s.action,action);assert.equal(s.frame,usage==='portrait'?portrait:action*8+race);assert.equal(s.step,step);assert.equal(s.source,usage==='portrait'?'fi001':'it001');assert.equal(s.layer,0);assert.equal(s.direction,0);
  const tint=variant?(effect?31:usage==='ground'?null:31744):usage==='pocket'&&aux?29632:effect?'random16_mod65535':null;assert.equal(s.tint,tint);
  assert.deepEqual(s.texture,manifest.sources[s.source].textures[s.frame]);
 }
 for(const args of [[9999,0,'ground'],[543,2,'pocket'],[543,-1,'pocket'],[543,'1','pocket'],[543,0,'bad'],[543,0,'pocket',256],[543,0,'pocket',-1]])assert.equal(renderer.select(...args).ok,false);
 for(const mode of ['RGB555','RGB565']){
  const r=make({colorMode:mode});assert.equal((await r.load()).ok,true);
  for(const [resource,variant,usage,aux]of [[543,0,'ground',0],[419,0,'pocket',0],[420,1,'portrait',0],[1318,1,'pocket',0],[2034,1,'ground',0],[2035,0,'pocket',1]]){
   const s=r.select(resource,variant,usage,aux),out=r.render(s),raw=JSON.parse(fs.readFileSync(path.join(folder,s.source+'-pixels.json'))).frames[s.frame];assert.equal(out.canvas.width,raw.w);assert.equal(out.canvas.height,raw.h);
   for(let i=0;i<raw.words.length;i++){const actual=Array.from(out.canvas.data.subarray(i*4,i*4+4)),expected=expectedPixel(raw.words[i],s.tint,mode);assert.equal(actual[3],expected[3]);if(expected[3])assert.deepEqual(actual,expected,`${mode}/${resource}/${usage}/${i}`)}
  }
  for(const tint of [0x8000,0xfffe]){
   r._random=()=>(tint+0.25)/65535;
   const s=r.select(2034,0,'portrait'),out=r.render(s),raw=JSON.parse(fs.readFileSync(path.join(folder,'fi001-pixels.json'))).frames[s.frame];assert.equal(out.tint,tint);
   for(let i=0;i<raw.words.length;i++)if(raw.words[i]!==null)assert.deepEqual(Array.from(out.canvas.data.subarray(i*4,i*4+4)),expectedPixel(raw.words[i],tint,mode),`high-bit ${mode}/${tint}/${i}`);
  }
 }
 // Full-intensity red bit15 survives multiplication and only final u16 wraps.
 for(const [i,c,mode,expected]of [[16,0x8000,'RGB555',0x4000],[16,0x8000,'RGB565',0x8000],[31,0x7fff,'RGB565',0xffdf],[31,0xffff,'RGB565',0xffdf]])assert.equal(CoreIconRenderer.tintWord(i,c,mode),expected);
 let samples=0;const random=make({cacheLimit:2,random:()=>++samples%2?0.51:0.93});await random.load();const originalHashes=[...images].map(([name,image])=>[name,hash(image.data)]),s=random.select(2034,0,'portrait');
 const surface=random.render(s),first=hash(surface.canvas.data);assert.equal(samples,1);const again=random.render(s);assert.equal(samples,2);assert.equal(again.canvas,surface.canvas);assert.notEqual(first,hash(again.canvas.data));
 const target=new Canvas(100,100),ctx=target.getContext('2d');random.draw(ctx,s,5,6);assert.equal(samples,3);assert.equal(ctx.imageSmoothingEnabled,true);
 random.select(2035,0,'pocket');assert.equal(samples,3,'selection never consumes randomness');
 const ground=renderer.select(419,0,'ground');assert.deepEqual(renderer.draw(ctx,ground,50,60).rect,{x:34,y:44,w:31,h:31});
 const portrait=renderer.select(419,0,'portrait');assert.deepEqual(portrait.texture.anchor,[20,20]);assert.deepEqual(renderer.draw(ctx,portrait,5,6).rect,{x:5,y:6,w:40,h:40});
 const pocket=renderer.select(419,0,'pocket');assert.equal(renderer.draw(ctx,pocket,5,6).rect.x,5);
 const own=new Canvas(1,1);assert.equal(renderer.render(portrait,own).canvas,own);assert.deepEqual([own.width,own.height],[40,40]);
 const large=renderer.select(274,0,'portrait'),largeCanvas=renderer.render(large).canvas;assert.ok(large.texture.w>40);assert.deepEqual([largeCanvas.width,largeCanvas.height],[large.texture.w,large.texture.h]);
 const rawFrames=JSON.parse(fs.readFileSync(path.join(folder,'it001-pixels.json'))).frames,zero=rawFrames[2].words.indexOf(0),clear=rawFrames[18].words.indexOf(null);assert.ok(zero>=0&&clear>=0);
 for(const variant of [0,1]){const pixels=renderer.render(renderer.select(419,variant,'pocket')).canvas.data;assert.deepEqual(Array.from(pixels.subarray(zero*4,zero*4+4)),[0,0,0,255])}
 assert.equal(renderer.render(renderer.select(419,0,'ground')).canvas.data[clear*4+3],0);
 for(let n=0;n<100;n++){random.render(random.select(2034,0,'portrait'));random.render(random.select(resources[n%6][0],n%2,'ground'));assert.ok(random.cacheSize<=2)}
 for(const [name,checksum]of originalHashes)assert.equal(hash(images.get(name).data),checksum,'source image pixels immutable');
 const bad=make({loadImage:async()=>{throw Error('missing image')}});assert.equal((await bad.load()).ok,false);assert.match(bad.reason,/missing image/);assert.equal(bad.draw(ctx,bad.select(419,0,'ground'),0,0).ok,false);
 const stale=make();assert.equal((await stale.load({isCurrent:()=>false})).ok,false);assert.equal(stale.ready,false);
 let resume;const deferred=make({loadImage:async url=>{await new Promise(resolve=>{if(!resume)resume=[];resume.push(resolve)});return loader(url)}});const loading=deferred.load();deferred.invalidate();resume.forEach(fn=>fn());assert.equal((await loading).ok,false);assert.equal(deferred.ready,false);
 const malformed=structuredClone(manifest);malformed.sources.it001.textures[0].anchor=[999,999];assert.equal((await make({},malformed).load()).ok,false);
 assert.equal((await make({loadImage:async()=>({width:1,height:1})}).load()).ok,false);
 const badRandom=make({random:()=>1});await badRandom.load();assert.equal(badRandom.render(badRandom.select(2034,0,'portrait')).ok,false);assert.equal(make().select(2034,0,'pocket',1).tint,29632);
 console.log('T040 CoreIconRenderer: real six-resource mappings, variants/record91, RGB555/565 pixels and alpha, native geometry, placement, bounded cache, fresh random draws, immutable sources and failed/stale loads passed');
})().catch(error=>{console.error(error);process.exitCode=1});
