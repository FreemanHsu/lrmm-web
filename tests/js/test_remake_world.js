'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
global.WorldNavigation=require('../../web/navigation.js');
const {Motion,sample,separate}=require('../../web/remake-world.js');
const {advance,checkState,RemakeConnection}=require('../../web/remake-connection.js');
const {gridToWorld}=WorldNavigation;
const player={id:'8',slot:0,head:8569,type:0,level:1,name:'星辰',map:'057',cell:[91,110]};
const motion={input_seq:7,moving:true,destination:'003',direction:3,preview:[[92,110],[93,110]],target:[101,112]};
const world={player,motion,map:'057',maps:[{map:'057'},{map:'003'}],exits:[{exit:[101,112],to:'003'}],entities:{}};
const initial={world,epoch:2,version:3,last_event_id:3,entry_generation:1,selection_id:1,
 phase:'online',ready:true,characters:[player],features:['move','navigate','logout']};
function event(state,type='world'){
 const {epoch,version,entry_generation,last_event_id:id}=state;
 return {lastEventId:String(id),data:JSON.stringify({type,id,version,epoch,entry_generation,state})};
}
test('same-entry updates and entry-bound navigation snapshots remain distinct',()=>{
 const next={...initial,version:4,last_event_id:4};
 assert.deepEqual(advance(initial,event(next)),next);
 const arrival={...next,world:{...world,map:'003',player:{...player,map:'003',cell:[91,110]}}};
 assert.throws(()=>advance(initial,event(arrival)));
 const snapshot={...arrival,entry_generation:2};
 assert.throws(()=>advance(initial,event(snapshot)));
 assert.deepEqual(advance(initial,event(snapshot,'snapshot')),snapshot);
 assert.throws(()=>advance(initial,event({...snapshot,entry_generation:3},'snapshot')));
 for(const change of [{preview:[[94,110]]},{preview:[]},{direction:8},{target:[-1,10]}])
  assert.throws(()=>checkState({...initial,world:{...world,motion:{...motion,...change}}}));
 assert.throws(()=>checkState({...initial,world:{...world,entities:{8:{...player,...motion}}}}));
 const peer={...player,id:'9',name:'访客',moving:false,direction:0,preview:null};
 assert.ok(checkState({...initial,world:{...world,entities:{9:peer}}}));
});
test('superseded, rejected and pre-transition responses never replay movement',async()=>{
 const calls=[],errors=[];
 const c=new RemakeConnection({movementError:m=>errors.push(m)});
 c.connected=true;c.state=initial;
 c.request=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}));
 const a=c.move('navigate',{destination:'003'}),b=c.move('stop');
 assert.deepEqual(calls.map(r=>r.body.input_seq),[8,9]);
 assert.ok(!c.busy&&!c.pending&&calls.every(r=>r.path==='move'&&!r.body.request_id&&r.body.entry_generation===1));
 calls[1].resolve({input_seq:9});calls[0].reject({status:409,code:'STALE_INPUT'});
 await Promise.all([a,b]);assert.deepEqual(errors,[]);
 const blocked=c.move('move',{x:98,y:103});
 calls[2].reject({status:422,code:'BLOCKED',message:'受阻'});await blocked;
 const old=c.move('stop');c.state={...initial,entry_generation:2};
 calls[3].reject({status:401});await old;
 assert.deepEqual(errors,['受阻']);assert.equal(calls.length,4);assert.ok(c.connected);
});
test('8 cells/sec, repeated peer changes do not restart interpolation, bounded drift and smooth stops',()=>{
 const a=new Motion({...player,...motion},0);
 assert.deepEqual(a.frame(62.5).pos,gridToWorld(91.5,110));
 a.update({...player,...motion},80);
 assert.deepEqual(a.frame(125).pos,gridToWorld(92,110));
 assert.ok(WorldNavigation.distance(a.frame(10000).pos,gridToWorld(92.4,110))<1e-8);
 const before=a.pos;
 a.update({...player,cell:[92,110],moving:false},10001);
 assert.deepEqual(a.frame(10001).pos,before);
 assert.deepEqual(a.frame(10101).pos,gridToWorld(92,110));
 a.update({...player,cell:[20,20],moving:false},10200);
 assert.deepEqual(a.frame(10200).pos,gridToWorld(20,20));
 assert.deepEqual(sample([[1,1],[1,2],[2,2]],1.5),gridToWorld(1.5,2));
});
test('shared scene respects original object layers, camera scaling and drag threshold',()=>{
 require('../../web/world-scene.js');
 const order=[],ctx={canvas:{width:120,height:80},fillRect(){}};
 global.MapObjectRenderer={drawBase:(_ctx,_ground,_data,_camera,buffered)=>order.push(buffered?'cached':'ground'),draw:(_,__,o)=>order.push(o.id)};
 const camera={x:0,y:0},player={pos:{x:40,y:30}};
 const data={textures:[{dx:0,dy:0,w:10,h:10}],objects:[[2,25],[0,40],[1,10],[0,20],[2,15],[0,150]]
  .map(([category,y],id)=>({visible:true,x:0,y,id,category,texture:0}))};
 const frame=WorldScene.begin({ctx,data,camera,player});
 frame.queue.push({y:30,draw:()=>order.push('hero')});frame.finish();
 assert.deepEqual(order,['ground',4,0,3,'hero',1,2]);
 order.length=0;
 WorldScene.begin({ctx,data,camera,player,buffered:true}).finish();
 assert.deepEqual(order,['cached',4,0,3,1,2]);
 const p=WorldScene.pointer({...ctx.canvas,getBoundingClientRect:()=>({left:10,top:20,width:60,height:40})},{clientX:30,clientY:25});
 assert.deepEqual(p,{x:40,y:10});
 const press={start:p,camera:{...camera},moved:false};
 assert.equal(WorldScene.drag(camera,press,{x:42,y:11}),false);
 assert.equal(WorldScene.drag(camera,press,{x:56,y:18}),true);
 assert.deepEqual(camera,{x:-16,y:-8});
});

test('coincident sprites are distinct without changing the projected point',()=>{
 const p=gridToWorld(91,110),a={pos:{...p}},b={pos:{...p}};
 separate([a,b]);
 assert.deepEqual([a.shift,b.shift],[-24,24]);
 assert.deepEqual(a.pos,p);assert.deepEqual(b.pos,p);
 b.pos.x+=24;separate([a,b]);assert.deepEqual([a.shift,b.shift],[-12,12]);
 b.pos.x+=32;separate([a,b]);assert.deepEqual([a.shift,b.shift],[0,0]);
});
