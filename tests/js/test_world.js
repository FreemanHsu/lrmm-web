'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
global.WorldNavigation=require('../../web/src/world/navigation.js');
const {Motion,sample,separate}=require('../../web/src/world/view.js');
const {advance,checkState,RemakeConnection}=require('../../web/src/core/connection.js');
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
 require('../../web/src/world/scene.js');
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

// The navigation target is the current gate, not the final map of a long trip.
test('map highlights the accepted gate en route and preserves an idle manual choice',()=>{
 const {exitRoutes,legDestination}=require('../../web/src/world/view.js');
 const routes=exitRoutes([{exit:[5,2],to:'003'},{exit:[6,9],to:'003'}],new Map());
 const markers=routes.markers();
 assert.equal(routes.edge('',legDestination({destination:'050',target:[6,9]},markers,'004')),markers[1]);
 assert.equal(legDestination({destination:'050',target:[5,2]},markers,'004'),'5:2');
 assert.equal(legDestination({destination:'050',target:[1,2]},markers,'004'),'');
 assert.equal(legDestination({destination:'',target:[5,2]},markers,'004'),'004');
});
test('local sounds follow new own game receipts, not health changes, movement, or prior results',()=>{
 const {receiptSounds}=require('../../web/src/world/view.js');
 const before={...initial,world:{...world,game:{version:5}}};
 const receipt={request_id:'tick-12',version:6,character_id:'8',kind:'game',result:'宠1 黑球球 -23 拾取 琥珀球 ×1'};
 const after={...before,world:{...world,game:{version:6}},receipts:[receipt]};
 assert.deepEqual(receiptSounds(before,after),['battle','pickup']);
 assert.deepEqual(receiptSounds(null,after),[]);
 assert.deepEqual(receiptSounds(after,after),[]);
 for(const patch of [{character_id:'9'},{version:5},{version:7},{kind:'trade'},{result:'目标无效或超出射程'},{result:'自动拾取开启'},{result:'宠1 黑球球闪避'}]){
  assert.deepEqual(receiptSounds(before,{...after,receipts:[{...receipt,...patch}]}),[]);
 }
 for(const change of [{entry_generation:2},{epoch:3}])assert.deepEqual(receiptSounds(before,{...after,...change}),[]);
});

function browserScene(extra={}){
 const {readFileSync}=require('node:fs'),vm=require('node:vm');
 const env={WorldNavigation,performance,...extra};
 for(const file of ['src/world/scene','src/world/view']){
  vm.runInNewContext(readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),env);
 }
 return env;
}
test('N and Escape respect IME, editors and stream locks, pointer releases stay with their press',()=>{
 const sent=[],listeners={},toggle={click:()=>sent.push('toggle')};
 const document={addEventListener:(key,fn)=>listeners[key]=fn,getElementById:id=>id==='minimap-panel'?{hidden:true}:toggle};
 const {RemakeWorld}=browserScene({document});
 const c={width:1280,height:820,setPointerCapture(){},getBoundingClientRect:()=>({left:10,top:10,width:640,height:410})};
 const scene={state:initial,canvas:c,camera:{x:0,y:0},transport:{connected:true},assets:{},
  move:action=>sent.push(action),menu:{hidden:true},closeMenu(){},game:{pets:{},hit:()=>null}};
 scene.game.field=new (require('../../web/src/gameplay/field.js').Field)({world:scene});
 RemakeWorld.prototype.bind.call(scene);
 const key=(key,fields={})=>listeners.keydown({key,target:{},...fields});
 for(const change of [{isComposing:true},{keyCode:229},{repeat:true},{target:{closest:()=>true}},{ctrlKey:true},{defaultPrevented:true}]){
  key('n',change);key('Escape',change);
 }
 scene.transport.connected=false;key('N');key('Escape');scene.transport.connected=true;
 assert.deepEqual(sent,[]);
 key('N');key('Escape');assert.deepEqual(sent.splice(0),['toggle','stop']);
 const press={button:0,buttons:1,pointerId:1,clientX:230,clientY:90},other={...press,pointerId:2};
 c.onpointerdown(press);c.onpointerdown(other);c.onpointerup(other);c.onlostpointercapture(other);c.onpointerup(press);
 assert.deepEqual(sent.splice(0),['move']);
 c.onpointerdown(press);c.onpointerup({...press,clientX:234}); // eight physical pixels, no move event
 c.onpointerdown(press);c.onpointercancel(press);c.onpointerup(press);
 c.onpointerdown(press);key('Escape');c.onpointerup(press);
 assert.deepEqual(sent,['stop']);
});
test('late map script, atlas and movement cannot repaint a superseded entry',async()=>{
 let script,finish;
 const document={head:{append:el=>script=el},createElement:()=>({remove(){}})};
 const held=new Promise(resolve=>finish=resolve);
 const env=browserScene({document,MAP_WORLDS:{},MapObjectRenderer:{validateWorld(){}},
  Image:class{decode(){return held}},fetch:async()=>({ok:true,arrayBuffer:async()=>new ArrayBuffer(65536)})});
 const view={token:{},state:initial,assets:null,draw:()=>assert.fail('stale draw')};
 const load=()=>env.RemakeWorld.prototype.load.call(view,view.token);
 const scriptReady=()=>{env.MAP_WORLDS['057']={map:'057'};script.onload()};
 const old=load();view.token={};scriptReady();await old;
 assert.equal(view.assets,null);
 const wait=load();scriptReady();await new Promise(resolve=>setImmediate(resolve));
 view.token={};finish();await wait;assert.equal(view.assets,null);
});
test('scene sound is opt-in, respects zero volume and background, releases the audio context',()=>{
 const tones=[],closed=[];
 const param={setValueAtTime(){},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){}};
 class AudioContext {
  constructor(){this.state='running';this.currentTime=1}
  createGain(){return {connect(){},gain:{...param}}}
  createOscillator(){return {connect(){},frequency:{...param,setValueAtTime:f=>tones.push(f)},start(){},stop(){}}}
  async resume(){}
  async close(){closed.push(this)}
 }
 const document={hidden:false},enabled={checked:true},volume={value:'0.5'};
 const {SceneSounds}=browserScene({document,AudioContext,module:{exports:{}}}).module.exports;
 const sound=new SceneSounds(enabled,volume);
 sound.play('close');assert.equal(enabled.checked,false);assert.deepEqual(tones,[]);
 enabled.checked=true;enabled.onchange();assert.equal(sound.output.gain.value,.5);
 sound.play('battle');sound.play('pickup');sound.play('close');
 assert.deepEqual(tones.splice(0),[190,660,460]);
 volume.value='0';volume.oninput();sound.play('pickup');
 volume.value='1';volume.onchange();document.hidden=true;sound.play('battle');
 document.hidden=false;enabled.checked=false;enabled.onchange();sound.play('close');
 assert.deepEqual(tones,[]);assert.equal(closed.length,1);assert.equal(sound.context,null);
});

test('manual movement stops assist before the request, without relying on an accepted path',()=>{
 const {RemakeWorld}=browserScene({document:{getElementById:()=>({})}});
 for(const action of ['move','navigate','stop','pet_move']){
  const order=[];
  const transport={connected:true,move:cmd=>order.push(cmd)};
  const game={pets:{},adventure:{assist:{disarm:()=>order.push('disarm')}}};
  const view={transport,state:initial,game,canvas:{hidden:false},closeMenu(){}};
  RemakeWorld.prototype.move.call(view,action,{x:90,y:100});
  assert.deepEqual(order,['disarm',action]);
  transport.connected=false;
  RemakeWorld.prototype.move.call(view,action,{x:91,y:109});
  assert.deepEqual(order,['disarm',action]);
 }
});
