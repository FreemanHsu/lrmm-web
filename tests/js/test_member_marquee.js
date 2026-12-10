'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const {rectangleMembers,MemberMarquee}=require('../../web/member-marquee.js');
const source=fs.readFileSync(__dirname+'/../../web/member-marquee.js','utf8');
const copy=x=>structuredClone(x);
const points=()=>[{slot:0,generation:10,x:10,y:10},{slot:1,generation:11,x:40,y:10},{slot:3,generation:13,x:40,y:40}];
const frame=()=>({ready:true,blocked:false,binding:{mode:'all',epoch:7,entry_generation:8,revision:9,actors:points().map(({slot,generation})=>({slot,generation}))},points:points(),camera:{x:1.25,y:2.5},width:100,height:80});
const event=(x,y,extra={})=>({pointerId:7,button:2,buttons:2,x,y,altKey:false,ctrlKey:false,metaKey:false,shiftKey:false,...extra});
const up=(x,y,extra={})=>event(x,y,{buttons:0,...extra});
let groups=0;function check(name,run){run();groups++;console.log('PASS '+name)}
check('CommonJS/browser exports without reading DOM/network/storage/timer',()=>{
 const window={};const context={window};
 for(const key of ['document','fetch','XMLHttpRequest','localStorage','setTimeout','setInterval','requestAnimationFrame'])Object.defineProperty(context,key,{get(){throw Error('Forbidden '+key)}});
 context.module={exports:{}};vm.runInNewContext(source,context);assert.equal(context.module.exports.MemberMarquee,window.MemberMarquee);assert.equal(context.module.exports.rectangleMembers,window.rectangleMembers);assert.equal(typeof window.MemberMarquee,'function');assert.equal(typeof window.rectangleMembers,'function');
 const c=new window.MemberMarquee();assert.equal(c.begin(event(0,0),frame()),true);assert.equal(c.finish(up(50,50),frame()).status,'selected');
});
check('four directions and all four inclusive corners; sparse motion slots preserved',()=>{
 for(const [a,b]of [[{x:10,y:10},{x:40,y:40}],[{x:40,y:40},{x:10,y:10}],[{x:40,y:10},{x:10,y:40}],[{x:10,y:40},{x:40,y:10}]])assert.deepEqual(rectangleMembers(a,b,points()),[{slot:0,generation:10},{slot:1,generation:11},{slot:3,generation:13}]);
 const corners=[{slot:0,generation:0,x:0,y:0},{slot:1,generation:0,x:10,y:0},{slot:2,generation:0,x:0,y:10},{slot:3,generation:0,x:10,y:10}];assert.equal(rectangleMembers({x:0,y:0},{x:10,y:10},corners).length,4);
});
check('fractional points/degenerate geometry/empty list; no implicit CSS scaling',()=>{
 const p=[{slot:2,generation:8,x:20.5,y:15.25}];assert.deepEqual(rectangleMembers({x:20.5,y:15.25},{x:20.5,y:15.25},p),[{slot:2,generation:8}]);
 assert.deepEqual(rectangleMembers({x:0,y:0},{x:10.25,y:7.625},p),[]); // CSS positions are not converted here.
 assert.deepEqual(rectangleMembers({x:0,y:0},{x:20.5,y:15.25},p),[{slot:2,generation:8}]);
 assert.deepEqual(rectangleMembers({x:0,y:0},{x:1,y:1},[]),[]);
});
check('invalid geometry finite/type/shape/order/duplicates/holey arrays rejected',()=>{
 for(const a of [null,{x:NaN,y:0},{x:Infinity,y:0},{x:'0',y:0},{x:0,y:0,css:true}])assert.equal(rectangleMembers(a,{x:1,y:1},[]),null);
 for(const p of [[...points()].reverse(),[points()[0],points()[0]],[{...points()[0],slot:4}],[{...points()[0],generation:true}],[{...points()[0],x:-Infinity}],[{...points()[0],z:0}],Array(1)])assert.equal(rectangleMembers({x:0,y:0},{x:50,y:50},p),null);
 const p=points();p.extra=1;assert.equal(rectangleMembers({x:0,y:0},{x:50,y:50},p),null);
});
check('selected completion retains frozen expected; snapshots and return values independent',()=>{
 const c=new MemberMarquee(),f=frame(),e=event(0,0),before=copy(f);assert(c.begin(e,f));e.x=70;assert.deepEqual(c.rect,{left:0,top:0,right:0,bottom:0});
 assert(c.update(event(25,25,{button:-1}),copy(f)));const r=c.rect;r.left=99;assert.equal(c.rect.left,0);
 const result=c.finish(up(25,25),copy(f));assert.deepEqual(result,{status:'selected',expected:before.binding,members:[{slot:0,generation:10}]});assert.deepEqual(f,before);assert.equal(c.rect,null);
 result.expected.actors[0].generation=999;result.members[0].slot=3;assert(c.begin(event(0,0),f));assert.equal(c.finish(up(25,25),f).expected.actors[0].generation,10);
});
check('exact6 backing pixels passes, shortpoint cancels, clamp determines distance',()=>{
 const f=frame();f.points[0].x=6;f.points[0].y=0;
 for(const [x,status]of [[5.999,'cancelled'],[6,'selected']]){const c=new MemberMarquee();assert(c.begin(event(0,0),f));assert.equal(c.finish(up(x,0),f).status,status);assert.equal(c.rect,null)}
 const c=new MemberMarquee();assert(c.begin(event(99,79),frame()));assert.equal(c.finish(up(1e100,1e100),frame()).status,'cancelled');
});
check('outside endpoints clamp both axes; start must be inside inclusive backing bounds',()=>{
 const c=new MemberMarquee();assert(c.begin(event(50,50),frame()));assert(c.update(event(-200,1000),frame()));assert.deepEqual(c.rect,{left:0,top:50,right:50,bottom:79});
 assert.equal(c.finish(up(-200,-100),frame()).status,'selected');
 for(const p of [[-.1,0],[100,0],[0,80]])assert.equal(c.begin(event(...p),frame()),false);
 assert(c.begin(event(99,79),frame()));c.cancel();
});
check('empty preserves host selection contract and clears feedback',()=>{
 const c=new MemberMarquee(),f=frame(),before=copy(f);assert(c.begin(event(60,60),f));assert.deepEqual(c.finish(up(90,70),f),{status:'empty'});assert.equal(c.rect,null);assert.deepEqual(f,before);
});
check('right-only button phases and samepointer; cancellation is terminal',()=>{
 for(const extra of [{button:0},{buttons:3},{pointerId:true},{x:NaN},{ctrlKey:1},{altKey:true},{ctrlKey:true},{shiftKey:true},{metaKey:true}]){const c=new MemberMarquee();assert.equal(c.begin(event(0,0,extra),frame()),false);assert.equal(c.rect,null)}
 for(const extra of [{pointerId:8},{button:0},{buttons:0},{buttons:3},{metaKey:true}]){const c=new MemberMarquee();c.begin(event(0,0),frame());assert.equal(c.update(event(20,20,extra),frame()),false);assert.deepEqual(c.finish(up(50,50),frame()),{status:'cancelled'})}
 for(const extra of [{button:0},{buttons:2},{pointerId:8},{shiftKey:true}]){const c=new MemberMarquee();c.begin(event(0,0),frame());assert.equal(c.finish(up(50,50,extra),frame()).status,'cancelled')}
});
check('all frozen frame changes cancel including selection revision, identity, position and camera',()=>{
 const edits=[f=>f.ready=false,f=>f.blocked=true,f=>f.binding.epoch++,f=>f.binding.entry_generation++,f=>f.binding.revision++,f=>f.binding.actors[0].generation++,f=>f.points[0].generation++,f=>f.points[0].x+=.01,f=>f.points[0].y++,f=>f.points.reverse(),f=>f.camera.x++,f=>f.camera.y++,f=>f.width++,f=>f.height++];
 for(const edit of edits){const c=new MemberMarquee(),f=frame();assert(c.begin(event(0,0),f));edit(f);assert.equal(c.update(event(20,20),f),false);assert.equal(c.rect,null)}
});
check('strictframe malformed/disconnected/busy and unknown selection shapes reject',()=>{
 const edits=[f=>f.extra=1,f=>f.camera.z=0,f=>f.camera.x=NaN,f=>f.width=8193,f=>f.height=0,f=>f.height=1.5,f=>f.points=[],f=>f.binding.mode='other',f=>f.binding.revision=true,f=>f.binding.actors.pop(),f=>f.binding.actors[0].extra=1];
 for(const edit of edits){const f=frame();edit(f);const c=new MemberMarquee();assert.equal(c.begin(event(0,0),f),false)}
});
check('none/single/subset bind old selection but geometry considers all candidates',()=>{
 for(const [mode,actors]of [['none',[]],['single',[{slot:1,generation:11}]],['subset',[{slot:1,generation:11},{slot:3,generation:13}]]]){
  const f=frame();f.binding={...f.binding,mode,actors};const c=new MemberMarquee();assert(c.begin(event(0,0),f));const r=c.finish(up(20,20),f);assert.deepEqual(r.members,[{slot:0,generation:10}]);assert.deepEqual(r.expected,f.binding);
 }
});
check('explicitcancel/lostcapture/blur host route and repeated/reentrant operations have no old output',()=>{
 const c=new MemberMarquee();assert.equal(c.update(event(20,20),frame()),false);assert.deepEqual(c.finish(up(20,20),frame()),{status:'cancelled'});
 c.begin(event(0,0),frame());c.cancel();c.cancel();assert.equal(c.rect,null);assert.equal(c.finish(up(50,50),frame()).status,'cancelled');
 assert(c.begin(event(0,0),frame()));assert.equal(c.begin(event(10,10),frame()),false);assert.equal(c.rect,null);
 assert(c.begin(event(0,0,{pointerId:9}),frame()));assert.equal(c.finish(up(50,50,{pointerId:9}),frame()).status,'selected');
});
check('non-enumerable extra/symbol/accessor data rejected without invoking accessor',()=>{
 const a={x:0,y:0};Object.defineProperty(a,'secret',{value:1});assert.equal(rectangleMembers(a,{x:1,y:1},[]),null);
 const b={x:0,y:0};b[Symbol('extra')]=1;assert.equal(rectangleMembers(b,{x:1,y:1},[]),null);
 const c={y:0};Object.defineProperty(c,'x',{get(){throw Error('getter executed')}});assert.equal(rectangleMembers(c,{x:1,y:1},[]),null);
});
console.log(`${groups} member marquee groups passed; synthetic only`);
