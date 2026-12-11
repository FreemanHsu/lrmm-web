// T1012: public refresh/sync and selection; synthetic DOM/transport, no server.
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const MemberSelectionUI=require('../../web/member-selection-ui.js');
const source=fs.readFileSync(__dirname+'/../../web/world-player.js','utf8');
function extract(name,next){const a=source.indexOf(`function ${name}(`),b=source.indexOf(`function ${next}(`,a);assert.ok(a>=0&&b>a);return source.slice(a,b)}
const sources=[],trace=[];let calls=0,groups=0;
const forbidden=()=>{calls++;throw Error('network/fallback forbidden')};
const scope={window:{},performance:{now:()=>100},clearTimeout(){},fetch:forbidden,
 EventSource:class{constructor(path){assert.equal(path,'/api/events');sources.push(this)}close(){this.closed=true}},
 liveMode:true,liveWorld:null,sim:null,el:()=>({textContent:''}),command:forbidden};
vm.createContext(scope);vm.runInContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),scope);
vm.runInContext(extract('memberContext','planSelectedMove')+extract('commandSelected','trackPartyMove'),scope);
const plain=x=>JSON.parse(JSON.stringify(x));
let seed={ready:true,phase:'online',mode:'standalone',epoch:5,entry_generation:7,metrics:[],last_event_id:1,
 world:{player:{hp:100,status:0,name:'OFFLINE'},clock:{server_tick:1,received_ms:100},pet_roster_revision:1,
 pets:{'0:0':{storage:0,slot:0,generation:11,variant:0,hp:100,status:0,resource:543}}},
 latest:[0,1].map(slot=>({slot,generation:slot?11:10,motion_revision:0,cell:[2,2],target:[2,2],budget:5}))};
class Element{constructor(doc){this.ownerDocument=doc;this.attributes={}}appendChild(){}replaceChildren(){}setAttribute(k,v){this.attributes[k]=v}getAttribute(k){return this.attributes[k]??null}}
const document={createElement(){return new Element(this)},addEventListener(){},removeEventListener(){}};
let selection;
const live=new scope.window.LiveConnection(async s=>{
 scope.liveWorld=s.world;scope.sim={player:{serverSlot:0,generation:s.latest[0].generation},pets:s.latest.slice(1).map(a=>({serverSlot:a.slot,generation:a.generation}))};
 // Public hydrateLive ends in render -> memberSelectionUI.sync, before ready=true.
 selection.sync();trace.push({point:'hydration-render',ready:live.ready,selection:selection.snapshot()});
},()=>{},()=>{});scope.live=live;
live.collision={context:0,status:'ready',current:null,clear(){this.current=null;this.context++},snapshot(s){this.current={projection:{epoch:s.epoch,entry_generation:s.entry_generation}};this.context++;return true}};
live.get=async path=>{assert.equal(path,'/api/state');return structuredClone(seed)};
selection=new MemberSelectionUI({container:new Element(document),context:()=>scope.memberContext()});scope.window.memberSelectionUI=selection;
const check=(name,fn)=>{fn();groups++;console.log('PASS '+name)};
const none=()=>{assert.equal(selection.snapshot().mode,'none');assert.deepEqual(selection.snapshot().actors,[])};
(async()=>{
 await live.sync(structuredClone(seed),live.generation);
 check('first ready entry defaults all',()=>assert.equal(selection.snapshot().mode,'all'));
 selection.choose(1);const before=selection.snapshot();trace.push({point:'selected',selection:before});live.refresh();
 check('real refresh closes authority; opaque context; none blocks normal command',()=>{
  assert.equal(live.ready,false);assert.equal(live.motion.size,0);assert.deepEqual(plain(scope.memberContext()),{ready:false,identity:''});none();
  assert.ok(selection.buttons.every(b=>b.disabled));assert.equal(scope.commandSelected({x:3,y:2}).status,'invalid-selection');
 });
 await sources.at(-1).onopen();
 check('same epoch/entry and exact member after refresh stay none',()=>{
  assert.equal(live.ready,true);assert.equal(scope.memberContext().entry_generation,before.entry_generation);assert.equal(live.epoch,before.epoch);
  assert.ok(scope.memberContext().actors.some(a=>a.slot===1&&a.generation===before.actors[0].generation));none();
  assert.equal(scope.commandSelected({x:3,y:2}).status,'invalid-selection');
 });trace.push({point:'refresh-recovered',ready:live.ready,selection:selection.snapshot()});
 // No animation frame or intermediate snapshot is needed for this second case.
 selection.choose(1);await live.sync(structuredClone(seed),live.generation);
 check('sync alone clears selection during hydration render',none);
 selection.choose(1);sources.at(-1).onerror();
 check('stream failure has identical opaque context and revokes selection',()=>{assert.deepEqual(plain(scope.memberContext()),{ready:false,identity:''});none()});
 await sources.at(-1).onopen();check('same stream recovery never restores selection',none);
 selection.choose(1);scope.liveWorld.player.hp=0;
 check('owner death has identical opaque context; revival cannot restore selection',()=>{assert.deepEqual(plain(scope.memberContext()),{ready:false,identity:''});none();scope.liveWorld.player.hp=100;none()});
 selection.choose(1);scope.liveWorld.player.status=1;
 check('owner death status with positive HP revokes selection',()=>{none();scope.liveWorld.player.status=0;none()});
 selection.choose(1);live.ownerPets['0:0'].hp=0;
 check('pet death and same-generation healing never restore selected identity',()=>{none();live.ownerPets['0:0'].hp=100;none()});
 selection.choose(1);live.ownerPets['0:0'].generation++;live.motion.get(1).generation++;scope.sim.pets[0].generation++;
 check('slot replacement never restores old selected identity',none);
 selection.choose(1);delete live.ownerPets['0:0'];
 check('incomplete roster has identical opaque context and revokes selection',()=>{assert.deepEqual(plain(scope.memberContext()),{ready:false,identity:''});none()});
 seed.entry_generation++;await live.sync(structuredClone(seed),live.generation);
 check('new entry defaults all without resurrecting old single intent',()=>assert.equal(selection.snapshot().mode,'all'));
 selection.choose(1);seed.epoch++;await live.sync(structuredClone(seed),live.generation);
 check('new epoch defaults all with current members',()=>assert.equal(selection.snapshot().mode,'all'));
 check('no POST/login/network/fallback',()=>assert.equal(calls,0));
 trace.push({point:'new-epoch',selection:selection.snapshot()});
 console.log(JSON.stringify({groups,calls,trace},null,2));live.close();
})().catch(error=>{console.error(error);process.exitCode=1});
