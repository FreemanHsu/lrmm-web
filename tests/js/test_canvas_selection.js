'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const vm=require('node:vm'),fs=require('node:fs');
function setup(){
 const events={},document={addEventListener:(k,f)=>events['document.'+k]=f};
 const env=vm.createContext({performance,document,addEventListener:(k,f)=>events[k]=f});
 for(const name of ['scene','view'])
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/src/world/'+name+'.js','utf8'),env);
 const canvas={width:1200,height:800,setPointerCapture(){},
  getBoundingClientRect:()=>({left:40,top:60,width:600,height:400})};
 document.elementFromPoint=()=>canvas;
 const actor=(id,slot,x,y,hp=30,mine=true)=>[id,{pos:{x:x+20,y:y+80},row:{id,slot,mine,hp}}];
 const companions=new Map([actor('p1',0,180,220),actor('p2',1,180,220),actor('p3',2,260,230),
  actor('dead',0,180,220,0),actor('peer',1,200,220,10,false)]);
 const calls=[],pets={members:new Set(),selectMembers(ids,append){
  calls.push([[...ids],append]);this.members=new Set([...(append?this.members:[]),...ids]);
 }};
 const hero={pos:{x:580,y:580}};
 const view={state:{},canvas,camera:{x:20,y:80},transport:{connected:true},assets:{},follow:true,
  move:()=>assert.fail('selection must not move'),closeMenu(){},openMenu:a=>calls.push(a),
  actors:new Map([['hero',hero]]),self:hero,game:{pets,companions,hit:()=>null,click:(hit,only)=>calls.push([hit,only])}};
 env.RemakeWorld.prototype.bind.call(view);
 function pointer(type,x,y,right=false,shift=!right,extra={}){
  canvas['onpointer'+type]({button:right?2:0,buttons:right?2:1,pointerId:17,
   clientX:x/2+40,clientY:y/2+60,shiftKey:shift,...extra});
 }
 return {calls,pointer,view,canvas,companions,events,document};
}
test('scaled reversed drags select one to three own live pets, right+Shift appends and never pans',()=>{
 const {calls,pointer,view}=setup();
 pointer('down',230,270);pointer('move',130,190);pointer('up',130,190);
 pointer('down',225,250,true,true);pointer('up',300,200,true,true);
 assert.deepEqual([...view.game.pets.members],['p1','p2','p3']);
 pointer('down',150,190,true);pointer('up',310,260,true);
 assert.deepEqual(calls,[[['p1','p2'],false],[['p3'],true],[['p1','p2','p3'],false]]);
 assert.deepEqual(view.camera,{x:20,y:80});assert.equal(view.follow,true);
});
test('same cell picks add in slot order, ordinary Shift targets still select without attacking',()=>{
 const {calls,pointer,view}=setup();
 for(let i=0;i<3;i++){pointer('down',180,190);pointer('up',180,190)}
 const hit={id:'m',action:'attack'};view.game.hit=()=>hit;
 pointer('down',370,200);pointer('up',370,200,false,false);
 assert.deepEqual(calls,[[['p1'],true],[['p2'],true],[hit,true]]);
});
test('right click menu still opens once regardless of contextmenu ordering',()=>{
 const {calls,pointer,canvas,view}=setup();
 const event={preventDefault(){},clientX:320,clientY:300};
 pointer('down',560,480,true);canvas.oncontextmenu(event);
 pointer('up',560,480,true);canvas.oncontextmenu(event);
 assert.deepEqual(calls,[view.self]);
});
test('stale team, lost focus, Escape, out of bounds, overlay or capture loss cancels without issuing commands',()=>{
 for(const interrupt of [
  s=>s.companions.get('p2').row.slot=0,
  s=>s.companions.get('p1').row.hp=0,
  s=>s.companions.set('p1',{...s.companions.get('p1')}),
  s=>s.events.blur(),s=>s.events.keydown({key:'Escape',preventDefault(){},stopImmediatePropagation(){}}),
  s=>{s.document.hidden=true;s.events['document.visibilitychange']()},
  s=>s.view.transport.connected=false,s=>s.document.elementFromPoint=()=>({}),
  s=>s.canvas.onlostpointercapture({pointerId:17}),s=>s.pointer('cancel',220,240),
  s=>s.pointer('up',1300,450)]){
  const s=setup();
  s.pointer('down',100,140);s.pointer('move',300,300);interrupt(s);s.pointer('up',300,300);
  assert.deepEqual(s.calls,[]);assert.equal(s.view.press,null);
 }
});

test('ordinary releases cannot click through a new window or outlive a busy or hidden transition',()=>{
 for(const interrupt of [
  s=>s.document.elementFromPoint=()=>({}),s=>s.document.hidden=true,
  s=>s.view.transport.busy=true,s=>s.view.transport.connected=false]){
  const s=setup();
  s.pointer('down',100,140,false,false);
  interrupt(s);
  s.pointer('up',100,140,false,false);
  assert.equal(s.view.press,null);
  assert.deepEqual(s.calls,[]);
 }
});
