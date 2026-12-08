const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const scope={window:{}};
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/forest-attached-effect.js','utf8'),scope);
const Layer=scope.window.ForestAttachedEffect,copy=v=>JSON.parse(JSON.stringify(v));
const fixture=JSON.parse(fs.readFileSync(__dirname+'/../../docs/evidence/t860-forest-effect-source/ef810-pack.json','utf8'));
fixture.profile='forest422-ef810-rgb565-v1';
const asset=process.argv[2]?require(require('node:path').resolve(process.argv[2])):fixture;
const point={x:64,y:45},camera={x:0,y:0};
const bind=(extra={})=>({epoch:4,map:'057',generation:3,key:'entity:4:123',entity_generation:1,resource:422,...extra});
function canvas(width=128,height=100){
 const data=new Uint8ClampedArray(width*height*4),reads=[];
 for(let i=0;i<data.length;i++)data[i]=(i*37+59)%256;
 return {canvas:{width,height},data,reads,writes:0,
  getImageData(x,y,w,h){
   reads.push([x,y,w,h]);const region={width:w,height:h,data:new Uint8ClampedArray(w*h*4)};
   for(let row=0;row<h;row++)region.data.set(data.slice(((y+row)*width+x)*4,((y+row)*width+x+w)*4),row*w*4);
   return region;
  },
  putImageData(region,x,y){
   this.writes++;
   for(let row=0;row<region.height;row++)data.set(region.data.slice(row*region.width*4,(row+1)*region.width*4),((y+row)*width+x)*4);
  }};
}
// Independent integer arithmetic using quotient/remainder, on an entire canvas.
function expected(before,width,height,frame,pos=point,cam=camera){
 const out=before.slice(),x0=Math.round(pos.x-cam.x+frame.x),y0=Math.round(pos.y-cam.y+frame.y);
 for(const [x,y,keep,color] of frame.pixels){
  const px=x0+x,py=y0+y;if(px<0||py<0||px>=width||py>=height)continue;
  const i=(py*width+px)*4;
  const r=Math.floor(color/1024)%32+Math.floor(Math.floor(out[i]/8)*keep/30);
  const g=Math.floor(color/32)%32+Math.floor(Math.floor(out[i+1]/8)*keep/30);
  const b=color%32+Math.floor(Math.floor(out[i+2]/8)*keep/30);
  const word=(r*2048|g*64|b)%65536,R=Math.floor(word/2048)%32,G=Math.floor(word/32)%64,B=word%32;
  out[i]=R*8+Math.floor(R/4);out[i+1]=G*4+Math.floor(G/16);out[i+2]=B*8+Math.floor(B/4);
 }
 return out;
}
function drawFrame(layer,binding,frame,pos=point,cam=camera,width=128,height=100){
 const c=canvas(width,height),want=expected(c.data,width,height,asset.frames[frame],pos,cam);
 assert.equal(layer.draw(c,binding,pos,cam),true);assert.deepEqual(c.data,want);return c;
}
let groups=0;
function test(name,fn){fn();groups++;console.log('PASS '+name)}
test('actual six-frame pixels and anchors match T860; two complete 25ms cycles',()=>{
 assert.deepEqual(asset.frames,fixture.frames);
 const layer=new Layer(asset),binding=bind();
 for(let tick=0;tick<12;tick++){
  const frame=tick%6,c=drawFrame(layer,binding,frame),f=asset.frames[frame];
  assert.deepEqual(c.reads,[[point.x+f.x,point.y+f.y,f.width,f.height]]);
  layer.step25ms();
 }
});
test('independent first successful draw and offscreen ticks survive retain',()=>{
 const layer=new Layer(asset),a=bind(),b=bind({key:'pet:0'});
 layer.step25ms();layer.retain([a,b]);drawFrame(layer,a,0);
 layer.step25ms();layer.step25ms();drawFrame(layer,a,2);drawFrame(layer,b,0);
 const off=canvas();assert.equal(layer.draw(off,a,{x:9999,y:9999},camera),false);
 layer.retain([copy(a),copy(b)]);layer.step25ms();drawFrame(layer,a,3);drawFrame(layer,b,1);
 assert.equal(layer.instances.size,2);
});
test('movement and camera affect only placement; action direction HP are not phase inputs',()=>{
 const layer=new Layer(asset),binding=bind();drawFrame(layer,binding,0);layer.step25ms();
 drawFrame(layer,copy(binding),1,{x:61.2,y:40.7,action:9,direction:7,hp:0},{x:3.1,y:-2.8});
 layer.step25ms();drawFrame(layer,copy(binding),2);
});
test('clipping all four edges preserves sparse skips and alpha exactly',()=>{
 for(const pos of [{x:0,y:0},{x:127,y:0},{x:0,y:99},{x:127,y:99}]){
  const layer=new Layer(asset);
  for(let frame=0;frame<6;frame++){drawFrame(layer,bind(),frame,pos);layer.step25ms()}
 }
});
test('canvas failure or absent resource never creates an early counter',()=>{
 const layer=new Layer(asset),binding=bind();
 for(const c of [null,{},canvas(0,0),{...canvas(),getImageData(){throw Error('tainted')}},
  {...canvas(),getImageData(){return {width:1,height:1,data:[]}}},
  {...canvas(),putImageData(){throw Error('lost')}}]){
  assert.equal(layer.draw(c,binding,point,camera),false);layer.step25ms();assert.equal(layer.instances.size,0);
 }
 assert.equal(layer.draw(canvas(),binding,{x:Infinity,y:1},camera),false);
 assert.equal(layer.draw(canvas(),binding,{x:9999,y:9999},camera),false);
 layer.step25ms();drawFrame(layer,binding,0);
 for(const pack of [undefined,null,{}]){const missing=new Layer(pack);assert.equal(missing.draw(canvas(),binding,point,camera),false);missing.step25ms();assert.equal(missing.instances.size,0)}
});
test('each identity field resets only by fresh binding; retain removes deleted and replaced instances',()=>{
 for(const change of [{epoch:5},{map:'058'},{generation:4},{entity_generation:2},{key:'entity:4:124'}]){
  const layer=new Layer(asset),old=bind(),fresh=bind(change);drawFrame(layer,old,0);layer.step25ms();
  layer.retain([fresh]);assert.equal(layer.instances.size,0);drawFrame(layer,fresh,0);
  layer.retain([]);assert.equal(layer.instances.size,0);layer.step25ms();drawFrame(layer,fresh,0);
  layer.clear();assert.equal(layer.instances.size,0);
 }
});
test('binding requires full own fields, namespaced key and positive entity generation',()=>{
 const good=bind(),invalid=[null,[],{...good,extra:1},...Object.keys(good).map(k=>{const b=copy(good);delete b[k];return b}),
  ...[{epoch:-1},{epoch:1.5},{generation:'3'},{entity_generation:0},{entity_generation:-1},{resource:421},{map:57},{map:''},{key:''},{epoch:Number.MAX_SAFE_INTEGER+1}].map(bind)];
 const layer=new Layer(asset);
 for(const b of invalid)assert.equal(layer.draw(canvas(),b,point,camera),false);
 assert.equal(layer.instances.size,0);
 // Tuple encoding cannot collide when delimiters occur inside real namespaced keys.
 drawFrame(layer,bind({key:'remote:4:1'}),0);drawFrame(layer,bind({key:'pet:4:1'}),0);assert.equal(layer.instances.size,2);
});
test('fixed profile/timeline and malformed pixels fail closed without modifying other assets',()=>{
 for(const mutate of [p=>p.profile='counter3lv5-ef270-rgb565-or-v1',p=>p.resource=423,p=>p.effect=811,p=>p.action=0,p=>p.direction=1,p=>p.tick_ms=50,p=>p.period_ms=300,p=>p.offset[0]=85,p=>p.steps.push(6),p=>p.frames.pop(),p=>p.frames[0].pixels[0][2]=30,p=>p.frames[0].pixels[0][3]=32768,p=>p.frames[0].pixels[0][0]=-1,p=>p.frames[0].pixels.push(p.frames[0].pixels[0]),p=>p.frames[0].x=Infinity]){
  const bad=copy(asset);mutate(bad);const layer=new Layer(bad);assert.equal(layer.draw(canvas(),bind(),point,camera),false);
 }
 const local=copy(asset),layer=new Layer(local);local.frames[0].pixels[0][3]=0;drawFrame(layer,bind(),0);
});
test('recorded black remains a blend write; only skipped pixels keep original bytes',()=>{
 const local=copy(asset);local.frames=Array.from({length:6},(_,index)=>({index,x:0,y:0,width:2,height:1,pixels:[[0,0,29,0]]}));
 const layer=new Layer(local),c=canvas(2,1);c.data.set([255,255,255,17,12,34,56,78]);
 assert.equal(layer.draw(c,bind(),camera,camera),true);
 assert.deepEqual([...c.data],[239,235,239,17,12,34,56,78]);
 const clipped=new Layer(local);assert.equal(clipped.draw(canvas(1,1),bind(),{x:-1,y:0},camera),false);assert.equal(clipped.instances.size,0);
});
console.log(`Forest attached effect: ${groups} groups passed`);
