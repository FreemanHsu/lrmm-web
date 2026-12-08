'use strict';
// Synthetic event/audio harness; actual presentation and dispatcher source.
// Deliberately do not call render: an event must invalidate stale audio even
// when requestAnimationFrame has not run (for example, a hidden page).
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const base=path.resolve(__dirname,'../../../..');
const source=fs.readFileSync(path.join(base,'web/world-player.js'),'utf8');
const from=source.indexOf('function liveEvent(e){'),to=source.indexOf('\nlive=new window.LiveConnection',from);
assert.ok(from>=0&&to>from);
function probe(event){
 const sounds=[],world={player:{entity_id:22,type:0,hp:50,status:0},skill_operation:null},context={world,epoch:1,generation:1};
 const noop=()=>{},player={cell:{x:1,y:1},pos:{x:1,y:1},route:[],action:0};
 const g={window:{},performance:{now:()=>0},live:{epoch:1,generation:1,ready:true},liveWorld:world,healContext:context,healSnapshotTerminal:null,petHealTarget:null,fireballTarget:null,travelGeneration:0,activePartyMove:null,marker:null,sim:{player,pets:[]},el:()=>({}),N:{gridToWorld:(x,y)=>({x,y})}};
 vm.createContext(g);
 vm.runInContext(fs.readFileSync(path.join(base,'web/counter/counter-assets.js'),'utf8'),g);
 vm.runInContext(fs.readFileSync(path.join(base,'web/counter-presentation.js'),'utf8'),g);
 const counter=g.counter=new g.window.CounterPresentation(g.window.LRMM_COUNTER,{now:()=>0,audioFactory:()=>{const s={pauses:0,play(){this.onplaying()},pause(){this.pauses++}};sounds.push(s);return s}});
 counter.reset(context);counter.setSoundEnabled(true);
 g.selfHeal={observe:()=>false};g.selfEvasion={observe:()=>false};
 g.cancelSkillPose=()=>counter.cancelPose();
 g.window.gameplay={event:e=>{if(e.type==='vitals')world.player.hp=e.value;else if(e.type==='entity_state'){world.player.status=e.status;world.player.hp=0}else if(e.type==='skill_operation')world.skill_operation=e.operation},paint:noop};
 vm.runInContext(source.slice(from,to),g);
 g.liveEvent({type:'skill_operation',epoch:1,stream:1,operation:{kind:'self_effect',skill:3,level:5,target:'self',status:'confirmed',request_id:'synthetic',epoch:1,mp_observed:true,success_observed:true,effect_observed:true,raw_result:1,expected:{mp:915,cost:50,effect:3}}});
 assert.ok(counter.current);assert.equal(sounds.length,1);
 g.liveEvent({epoch:1,stream:1,...event});
 const result={event:event.type,hp:world.player.hp,visualRetained:counter.current!==null,poseCancelled:counter.current?.poseCancelled??null,trackedSounds:counter.sounds.size,audioPauses:sounds[0].pauses};
 console.log(JSON.stringify(result));
 return result;
}
const results=[probe({type:'entity_state',key:'3:22',status:1,cell:[1,1]}),probe({type:'vitals',actor_kind:3,index:10,value:0})];
// This is a regression assertion, expected to fail on the reviewed wiring.
assert.ok(results.every(r=>!r.visualRetained&&r.trackedSounds===0&&r.audioPauses>0),'Death event must reset counter before a later render');
