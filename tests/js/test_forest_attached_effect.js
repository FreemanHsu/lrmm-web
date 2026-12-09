const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const scope={window:{}};
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/forest-attached-effect.js','utf8'),scope);
const Layer=scope.window.ForestAttachedEffect,copy=v=>JSON.parse(JSON.stringify(v));
const fixture=JSON.parse(fs.readFileSync(__dirname+'/../../docs/evidence/t860-forest-effect-source/ef810-pack.json','utf8'));
fixture.profile='forest-ef810-rgb565-v2';fixture.schema_version=2;delete fixture.resource;fixture.resources=[385,422];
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
 for(const mutate of [p=>p.profile='counter3lv5-ef270-rgb565-or-v1',p=>p.resources=[385,423],p=>p.resources=[422,385],p=>p.resources=[385,422,423],p=>p.resources=[422],p=>p.resource=422,p=>p.schema_version=1,p=>p.effect=811,p=>p.action=0,p=>p.direction=1,p=>p.tick_ms=50,p=>p.period_ms=300,p=>p.offset[0]=85,p=>p.steps.push(6),p=>p.frames.pop(),p=>p.frames[0].pixels[0][2]=30,p=>p.frames[0].pixels[0][3]=32768,p=>p.frames[0].pixels[0][0]=-1,p=>p.frames[0].pixels.push(p.frames[0].pixels[0]),p=>p.frames[0].x=Infinity]){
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

test('385 and 422 share pixels but retain independent resource identities and legacy scope',()=>{
 const local=copy(asset),layer=new Layer(local);
 assert.equal(layer.supportsResource(385),true);assert.equal(layer.supportsResource(422),true);
 for(const resource of [386,418,423,'385',null])assert.equal(layer.supportsResource(resource),false);
 local.resources.splice(0,2,423);assert.equal(layer.supportsResource(385),true);
 const old=bind(),fresh=bind({resource:385});drawFrame(layer,old,0);layer.step25ms();
 drawFrame(layer,fresh,0);drawFrame(layer,old,1);assert.equal(layer.instances.size,2);
 layer.retain([fresh]);layer.step25ms();drawFrame(layer,fresh,1);assert.equal(layer.instances.size,1);
 const legacy=copy(fixture);legacy.profile='forest422-ef810-rgb565-v1';legacy.schema_version=1;legacy.resource=422;delete legacy.resources;
 const previous=new Layer(legacy);assert.equal(previous.supportsResource(385),false);assert.equal(previous.supportsResource(422),true);
 drawFrame(previous,old,0);previous.step25ms();drawFrame(previous,old,1);
 assert.equal(previous.draw(canvas(),fresh,point,camera),false);
 for(const change of [{resources:[385,422]},{resource:385},{schema_version:2}])assert.equal(new Layer({...legacy,...change}).supportsResource(422),false);
});
// Exercise normal GameplayUI methods with a finite canvas and loaded base sprite.
// No DOM, network, browser, timers or authoritative state mutations are needed.
scope.performance={now:()=>10000};
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),scope);
function gameplay(resource){
 const ui=Object.create(scope.window.GameplayUI.prototype),ctx=canvas(),order=[];
 const put=ctx.putImageData.bind(ctx);ctx.putImageData=(...args)=>{order.push('effect');put(...args)};
 ctx.drawImage=()=>order.push('body');
 const texture={sx:0,sy:0,w:1,h:1,dx:0,dy:0};
 const clip={duration:50,steps:[{ms:50,texture:0}]};
 const pack={textures:[texture],clips:Object.fromEntries([0,2,5].flatMap(action=>[0,7].map(dir=>[`${action}:${dir}`,clip])))};
 Object.assign(ui,{ctx,v:{live:{ready:true,epoch:4},camera},world:{map:'114',player:{entity_id:22},entities:{'4:27':{key:'4:27',kind:4,resource,entry_generation:1}},pets:{}},
  forestLayer:new Layer(asset),forestGeneration:3,forestSuspended:false,actorAssets:{[resource]:pack,['npc:'+resource]:pack},markedNpcAssets:{},
  images:{[resource]:{complete:true,naturalWidth:1},['npc:'+resource]:{complete:true,naturalWidth:1}},attacks:new Map(),fighting:new Set(),generation:0,
  paint(){},note(){},inventoryNote(){},resetConsumableDelay(){},receiveConsumableDelay(){}});
 return {ui,order,pose:{pos:point,action:0,direction:0,elapsed:0}};
}
for(const resource of [385,422])test(`normal UI ${resource}: movement/death, generation, pet and NPC namespaces, recovery`,()=>{
 const {ui,order,pose}=gameplay(resource),draw=(key='4:27',status=0,kind=4)=>ui.sprite(resource,pose,status,key,kind);
 assert.equal(draw(),true);assert.deepEqual(order,['effect','body']);ui.stepForest();
 const initial=ui.forestBindings()[0],instance=()=>[...ui.forestLayer.instances.values()];
 pose.pos={x:61,y:40};pose.action=2;pose.direction=7;ui.generation++;
 draw();assert.deepEqual(instance(),[1]);draw('4:27',1);assert.deepEqual(instance(),[1]);
 ui.stepForest();assert.deepEqual(instance(),[2]);
 pose.pos={x:9999,y:9999};draw();ui.stepForest();assert.deepEqual(instance(),[3]);pose.pos=point;
 ui.world.entities['4:27'].entry_generation=2;ui.retainForest();assert.equal(ui.forestLayer.instances.size,0);
 draw();assert.deepEqual(instance(),[0]);
 ui.world.pets['0:0']={resource,generation:8};
 ui.world.entities['0:22']={key:'0:22',kind:0,resource,entry_generation:44};
 ui.world.entities['5:27']={key:'5:27',kind:5,resource,entry_generation:1};
 const bindings=ui.forestBindings();assert.equal(bindings.length,2);
 assert.equal(bindings.find(b=>b.key==='0:22').entity_generation,8);
 ui.stepForest();draw('0:22',0,0);assert.deepEqual(instance(),[1,0]);
 order.length=0;draw('5:27',0,5);assert.deepEqual(order,['body']);assert.equal(ui.forestLayer.instances.size,2);
 delete ui.world.pets['0:0'];delete ui.world.entities['0:22'];ui.retainForest();assert.equal(ui.forestLayer.instances.size,1);
 ui.world.pets['0:0']={resource,generation:9};draw('0:22',0,0);assert.deepEqual(instance(),[1,0]);
 ui.world.pets['0:0'].generation=10;ui.retainForest();assert.equal(ui.forestLayer.instances.size,1);draw('0:22',0,0);assert.deepEqual(instance(),[1,0]);
 ui.suspendForest();assert.equal(ui.forestLayer.instances.size,0);assert.equal(ui.forestBindings().length,0);
 ui.sync(ui.world);assert.equal(ui.forestGeneration,initial.generation+1);draw();assert.deepEqual(instance(),[0]);
 ui.v.live.epoch++;ui.world.map='113';ui.retainForest();assert.equal(ui.forestLayer.instances.size,0);draw();assert.deepEqual(instance(),[0]);
 delete ui.world.entities['4:27'];ui.retainForest();assert.equal(ui.forestLayer.instances.size,0);
 ui.clear();assert.equal(ui.world,null);assert.equal(ui.forestBindings().length,0);
});

console.log(`Forest attached effect: ${groups} groups passed`);
