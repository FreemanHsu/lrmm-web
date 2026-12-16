'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),vm=require('node:vm'),{createRequire}=require('node:module');
const root=process.env.SHIELD_ROOT||path.resolve(__dirname,'../..');
const source=process.env.SHIELD_PRESENTATION||path.join(root,'web/owner-shield-presentation.js');
const context={module:{exports:{}},require:createRequire(path.join(root,'web/owner-shield-presentation.js')),performance};vm.runInNewContext(fs.readFileSync(source,'utf8'),context,{filename:source});const P=context.module.exports;
const pack=require(path.resolve(process.env.OWNER_SHIELD_ASSETS||path.join(root,'web/owner-shield/owner-shield-assets.js')));
const clone=x=>JSON.parse(JSON.stringify(x));
function fixture(){
 let now=0;const sounds=[];const p=new P(pack,{now:()=>now,soundEnabled:true,audioFactory:url=>{const s={url,plays:0,pauses:0,play(){this.plays++;this.onplaying()},pause(){this.pauses++}};sounds.push(s);return s}});
 const effects={epoch:874,kind:3,entity:7,complete:true,effects:[{skill:7,effect:5}],known_absent:[]};
 const c={world:{map:'057',player:{entity_id:7,type:0},skill_effects:effects},epoch:874,generation:9,entry_generation:31};
 const b={actor:{pos:{x:90,y:100},action:0},entity:7,entry_generation:31,type:0,action:0,dead:false,logicTick:0,effects};
 const op={kind:'self_effect',skill:7,level:1,target:'self',epoch:874,request_id:'seven',status:'confirmed',raw_result:1,mp_observed:true,success_observed:true,effect_observed:true,expected:{mp:15,cost:10,effect:5}};
 p.reset(c);return {p,c,b,op,sounds,start:()=>p.observe(op,c,b),time:t=>now=t,tick:n=>{for(let i=0;i<n;i++){now+=25;b.logicTick++;p.step25ms(b)}}};
}
function canvas(){return {canvas:{width:256,height:256},reads:0,getImageData(x,y,width,height){this.reads++;return {width,height,data:new Uint8ClampedArray(width*height*4)}},putImageData(){}}}
test('spectator reads exactly the 59-tick owner sequence without owning a receipt or sound',()=>{
 const owner=fixture(),observer=fixture(),camera={x:0,y:0},ctx=canvas();
 assert(owner.start());
 for(let tick=0;tick<59;tick++){
  assert.deepEqual(observer.p.poseAt(tick),owner.p.casterPose());
  const reads=ctx.reads;
  assert(observer.p.drawAt(tick,ctx,owner.b.actor.pos,camera));
  assert.equal(ctx.reads,reads+1);
  owner.tick(1);
 }
 for(const tick of [-1,59,1.1,NaN,Infinity]){
  assert.equal(observer.p.poseAt(tick),null);
  assert.equal(observer.p.drawAt(tick,ctx,owner.b.actor.pos,camera),false);
 }
 assert.equal(ctx.reads,59);assert.equal(observer.p.seen.size,0);
 assert.equal(observer.p.current,null);assert.equal(observer.sounds.length,0);
 observer.p.destroy();assert.equal(observer.p.drawAt(0,ctx,owner.b.actor.pos,camera),false);
});
test('pinned real30 frame pack and single96; original source remains exact',()=>{
 assert(P.validPack(pack));for(const edit of [p=>p.creation_count=2,p=>p.effect.completion_step=30,p=>p.effect.frames[0].pixels.pop(),p=>p.source_sha256['MixMaster.exe']='x',p=>p.sound.id=91,p=>p.caster.direction=1]){const bad=clone(pack);edit(bad);assert.equal(P.validPack(bad),false)}
 const f=fixture();assert(f.start());assert.equal(f.p.current.effects.length,1);assert.equal(f.sounds.length,1);assert.equal(f.sounds[0].url,'owner-shield/0096.wav');assert.equal(f.sounds[0].plays,1);assert.equal(f.start(),false);
});
test('exact receipt, current5 and real entry_generation; no HTTP/history/66 replay',()=>{
 for(const edit of [f=>f.op.skill=3,f=>f.op.level=2,f=>f.op.raw_result=0,f=>f.op.raw_result=14,f=>f.op.mp_observed=false,f=>f.op.expected.cost=50,f=>f.op.history=true,f=>f.op.source='http',f=>f.b.entry_generation=874,f=>f.b.effects.effects=[],f=>f.b.dead=true]){const f=fixture();edit(f);assert.equal(f.start(),false);assert.equal(f.sounds.length,0)}
 const f=fixture();f.c.world.skill_operation=f.op;f.p.reset(f.c);assert.equal(f.start(),false);
 const g=fixture();g.b.effects.effects=[];assert.equal(g.start(),false);g.b.effects.effects=[{skill:7,effect:5}];assert.equal(g.start(),false);
});
test('25ms logic only: pose750ms, frame28 until tick57, frame0 completion58, remove59',()=>{
 const f=fixture();f.start();f.time(10000);const ctx=canvas();f.p.drawAfterBody(ctx,f.b,{x:0,y:0});f.p.casterPose();assert.equal(f.p.current.tick,0);f.time(0);
 f.tick(29);assert.equal(f.p.casterPose().step,19);f.tick(1);assert.equal(f.p.casterPose(),null);f.tick(27);assert.equal(f.p.current.effects[0].step,28);assert.equal(f.p.current.effects[0].completed,false);
 f.tick(1);assert.equal(f.p.current.effects[0].step,0);assert.equal(f.p.current.effects[0].completed,true);assert(f.p.drawAfterBody(ctx,f.b,{x:0,y:0}));f.tick(1);assert.equal(f.p.current,null);assert.equal(f.sounds[0].pauses,0);assert.deepEqual(f.b.effects.effects,[{skill:7,effect:5}]);
});
test('death immediately clears visual and sound without render; movement cancels only pose',()=>{
 const f=fixture();f.start();f.b.dead=true;assert.equal(f.p.retainActor(f.b),false);assert.equal(f.p.current,null);assert.equal(f.p.soundStates.size,0);assert.equal(f.sounds[0].pauses,1);
 const g=fixture();g.start();g.b.actor.pos.x++;assert(g.p.retainActor(g.b));assert.equal(g.p.casterPose(),null);assert(g.p.current);assert.equal(g.sounds[0].pauses,0);
});
test('45 end independent; entry/map/disconnect clear; no epoch substitute',()=>{
 const f=fixture();f.start();f.b.effects.effects=[];assert(f.p.retainActor(f.b));f.tick(59);assert.equal(f.p.current,null);
 for(const edit of [f=>f.c.entry_generation++,f=>f.c.epoch++,f=>f.c.generation++,f=>f.c.world.map='111',f=>f.b.actor={...f.b.actor}]){const g=fixture();g.start();edit(g);assert.equal(g.p.retainActor(g.b),false);assert.equal(g.p.current,null);assert.equal(g.p.soundStates.size,0)}
 const g=fixture();g.start();g.p.reset(null);assert.equal(g.p.current,null);assert.equal(g.p.soundStates.size,0);
});
test('mute and late audio callback cannot restart dead/reset instance',()=>{
 const f=fixture();let resolve;f.p.audioFactory=()=>({pauses:0,play(){return new Promise(r=>resolve=r)},pause(){this.pauses++}});assert(f.start());const sound=[...f.p.soundStates.keys()][0];f.b.dead=true;f.p.retainActor(f.b);resolve();return Promise.resolve().then(()=>{assert.equal(f.p.soundStates.size,0);assert(sound.pauses>=1);f.p.setSoundEnabled(false);f.p.destroy();assert.equal(f.start(),false)});
});
test('archived actual874 public receipt accepts once; no actual playback claimed',()=>{
 const proof=JSON.parse(fs.readFileSync(path.join(__dirname,'../fixtures/owner-shield-actual874-receipt.json'),'utf8'));assert.equal(proof.original_report_status,'failed');
 const f=fixture();assert(f.p.observe(proof.operation,f.c,f.b));assert.equal(f.sounds.length,1);assert.equal(f.p.observe(proof.operation,f.c,f.b),false);
});
test('direct draw with dead binding clears original visual and sound before pixels',()=>{
 const f=fixture();assert(f.start());f.b.dead=true;const ctx=canvas();assert.equal(f.p.drawAfterBody(ctx,f.b,{x:0,y:0}),false);assert.equal(ctx.reads,0);assert.equal(f.p.current,null);assert.equal(f.p.soundStates.size,0);assert.equal(f.sounds[0].pauses,1);
});
test('pending audio cannot start after59 logical ticks even before wall deadline',async()=>{
 const f=fixture();let resolve;f.p.audioFactory=()=>({pauses:0,play(){return new Promise(r=>resolve=r)},pause(){this.pauses++}});assert(f.start());const sound=[...f.p.soundStates.keys()][0];
 for(let i=0;i<59;i++){f.b.logicTick++;f.p.step25ms(f.b)}
 assert.equal(f.p.current,null);resolve();await new Promise(setImmediate);assert.equal(f.p.soundStates.size,0);assert(sound.pauses>=1);
});
