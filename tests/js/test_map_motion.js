'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
require('../../web/src/world/scene.js');
const {objectMotion}=WorldScene;
function setup(){
 const image={naturalWidth:80,naturalHeight:90};
 const first={frame:4,sx:0,sy:0,w:10,h:16,dx:-4,dy:-4};
 const pack={version:1,width:80,height:90,clips:{'ob043:1':[0,0,1,1]},
  frames:[first,{...first,frame:5,sx:10,w:16,dx:-18}]};
 const obj={id:1,resource:'ob043',action:1,step:0,speed:3,direction:0,visible:true,x:108,y:60,texture:0,category:0};
 const data={objects:[obj],textures:[{...first,source:'ob043.an'}]};
 return {image,pack,obj,data};
}
test('motion preserves repeated INA steps, two periods and map identity',()=>{
 const {image,pack,obj,data}=setup();
 const motion=objectMotion(data,pack,image,100);
 assert.deepEqual([100,249,250,399,400,550,700].map(t=>motion.texture(obj,t).frame),[4,4,5,5,4,5,4]);
 assert.equal(motion.texture({...obj},400),null);
 assert.equal(data.textures[0].frame,4);
});
test('wrong shape, zero speed, marked or projected texture and incomplete motion stay static',()=>{
 const {image,pack,obj,data}=setup();
 for(const change of [{speed:0},{step:5},{animation_enabled:false},{reference_profile:'fixed'},{direction:1}])
  assert.equal(objectMotion({...data,objects:[{...obj,...change}]},pack,image,100),null);
 for(const change of [{dx:5},{source:'unknown'},{frame:0},{mirror:true},{render_kind:'marked'}])
  assert.equal(objectMotion({...data,textures:[{...data.textures[0],...change}]},pack,image,100),null);
 assert.equal(objectMotion(data,pack,{},100),null);
 pack.frames[1].w=300;
 assert.equal(objectMotion(data,pack,image,100),null);
});
test('camera edge and fade test use the current frame, with original depth ordering',()=>{
 const {image,pack,data}=setup();
 const motion=objectMotion(data,pack,image,0),order=[];
 global.WorldNavigation={objectOpacity:(_,t)=>t.frame===5?0.5:1};
 global.MapObjectRenderer={drawBase(){},draw:(_,atlas,o,t,camera,opacity)=>order.push([atlas,t.frame,opacity])};
 const context={ctx:{canvas:{width:100,height:100}},data,motion,camera:{x:0,y:0},player:{pos:{x:0,y:0}}};
 WorldScene.begin({...context,now:0}).finish();
 assert.deepEqual(order,[]);
 const frame=WorldScene.begin({...context,now:170});
 frame.queue.push({y:64,draw(){order.push('actor')}});
 frame.finish();
 assert.deepEqual(order,[[image,5,.5],'actor']);
});
const root='web/assets/';
test('local licensed sample maps have pinned placements with a compatible first frame',
 {skip:!fs.existsSync(root+'map-motion.js')&&'requires generated motion atlas'},()=>{
 const window={};
 const read=path=>vm.runInNewContext(fs.readFileSync(root+path,'utf8'),{window});
 read('map-motion.js');
 const pack=window.MAP_MOTION,image={naturalWidth:pack.width,naturalHeight:pack.height};
 for(const [mid,count] of Object.entries({'057':5,'003':6,'050':4,'081':60})){
  read((mid==='057'?'':'maps/'+mid+'/')+'world-data.js');
  const data=window.MAP_WORLDS[mid],motion=objectMotion(data,pack,image,100);
  assert.equal(motion.count,count);
  for(const o of data.objects){
   const t=motion.texture(o,100);
   if(!t)continue;
   const period=pack.clips[o.resource+':'+o.action].length*25*o.speed;
   assert.equal(t.frame,data.textures[o.texture].frame);
   assert.equal(motion.texture(o,100+period).frame,t.frame);
   assert.equal(motion.texture(o,100+period*2).frame,t.frame);
  }
 }
});
