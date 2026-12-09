'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const P=require('../../web/owner-bind-presentation.js');
const bytes=fs.readFileSync(path.join(__dirname,'../../docs/evidence/t957-bind-presentation/source.json')),source=JSON.parse(bytes);
const clone=x=>JSON.parse(JSON.stringify(x));
function pack(){
 const inputs=Object.keys(source.source_sha256);
 const p={schema_version:1,profile:'owner10lv1-ef060-random061-063-v1',tick_ms:25,evidence_sha256:crypto.createHash('sha256').update(bytes).digest('hex'),source_sha256:Object.fromEntries(inputs.map(k=>[k,source.source_sha256[k]])),effects:{},base:'ef060',random_extras:['ef061','ef062','ef063'],caster:{type:0,action:3,step_ms:Array.from({length:20},(_,i)=>i%2?25:50)},sounds:{}};
 for(const [key,original] of Object.entries(source.effects)){
  const e=clone(original);
  p.effects[key]={resource:key,script:e.script,format:'marked_rgb565',active:1,trigger:1,attach:2,pass:1,action:0,direction:0,offset:[0,0],posture:1,motion:0,ticks_per_step:2,completion_step:47,creation_sound:98,steps:e.steps,frames:e.frames.map(f=>({x:f.x,y:f.y,width:f.width,height:f.height,pixels:[[0,0,0,0x1234]]}))};
 }
 p.sounds[98]={id:98,file:'0098.wav',sha256:p.source_sha256['data/effect/0098.wav'],sample_rate:22050,channels:2,sample_width:2,sample_frames:37703};return p;
}
function fixture({enabled=true,autoPlaying=true,random15=()=>0}={}){
 let time=0;const sounds=[];
 const p=new P(pack(),{now:()=>time,random15,soundEnabled:enabled,audioFactory:url=>{
  const s={url,plays:0,pauses:0,currentTime:7,play(){this.plays++;if(autoPlaying)this.onplaying()},pause(){this.pauses++}};sounds.push(s);return s;
 }});
 const c={world:{map:'003',player:{type:0,hp:50,mp:875}},epoch:592,generation:3};p.reset(c);
 const b={key:'4:3',resource:1,entry_generation:2,actor:{pos:{x:704,y:160},action:0,hp:99},ownerCell:{x:35,y:163},targetCell:{x:36,y:164},targetDirection:0,dead:false};
 // Synthetic owner10 receipt only; no borrowed owner9 receipt and no network request.
 const op={kind:'owner_bind',request_id:'req1',skill:10,level:1,target:{key:b.key,resource:b.resource,entry_generation:b.entry_generation},status:'confirmed',mp_observed:true,success_observed:true,raw_result:1,epoch:592};
 const tick=(n=1)=>{for(let j=0;j<n;j++){time+=25;p.step25ms(b)}};
 return {p,c,b,op,sounds,tick,setTime:n=>time=n};
}
function canvas(){
 const calls=[];return {calls,canvas:{width:1000,height:500},getImageData(x,y,width,height){calls.push({x,y,width,height});const data=new Uint8ClampedArray(width*height*4);data.fill(33);return {width,height,data}},putImageData(region){calls[calls.length-1].pixels=Array.from(region.data.slice(0,8))}};
}
test('fixed owner profile and source pins reject pet script, extras, timing and corrupt sparse data',()=>{
 assert(P.validPack(pack()));
 for(const change of [p=>p.profile='pet20lv2-ef060-ef061-v1',p=>p.source_sha256.extra='x',p=>p.evidence_sha256='x',p=>p.effects.ef060.script='spl180',p=>p.base='ef061',p=>p.random_extras.reverse(),p=>p.effects.ef061.steps[19].flags=32,p=>p.effects.ef063.creation_sound=97,p=>p.effects.ef308={},p=>p.effects.ef060.completion_step=42,p=>p.effects.ef061.steps[0].visible=true,p=>p.effects.ef060.frames[0].pixels=[[0,0,31,1]],p=>p.effects.ef060.frames[0].pixels=[[0,0,0,32768]],p=>p.effects.ef060.frames[0].pixels=[[1,0,0,1],[0,0,0,1]],p=>p.caster.type=1,p=>p.caster.step_ms[0]=25,p=>p.sounds[148]={},p=>p.sounds[98].sample_frames=1]){const p=pack();change(p);assert.equal(P.validPack(p),false)}
 const p=new P(null);assert(p.limitations.includes('invalid_asset_pack'));assert(Object.isFrozen(p.limitations));
});
test('strict owner10lv1 confirmed1 MP/result only; HTTP/history/prior/14 and unknown never play',()=>{
 for(const change of [o=>o.kind='pet_target',o=>o.kind='owner_weaken',o=>o.skill=9,o=>o.skill=4,o=>o.level=2,o=>o.status='pending',o=>o.status='unconfirmed',o=>o.status='rejected',o=>{o.status='resisted';o.raw_result=14},o=>o.raw_result=0,o=>o.raw_result=14,o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.epoch++,o=>o.request_id='',o=>o.prior_session=true,o=>o.snapshot=true,o=>o.history=true,...['http','history','snapshot','prior_session'].map(v=>o=>o.source=v)]){
  const f=fixture();change(f.op);assert.equal(f.p.observe(f.op,f.c,f.b),false);assert.equal(f.p.current,null);assert.equal(f.sounds.length,0);assert.equal(f.p.pose(),null);
 }
});
test('simultaneous ordered layers, hidden extra until 1000ms, exact marked helper and current foot',()=>{
 const f=fixture();assert(f.p.observe(f.op,f.c,f.b));const effects=f.p.current.effects;
 assert.deepEqual(effects.map(e=>e.spec.resource),['ef060','ef061']);
 const draw=()=>{const ctx=canvas();f.p.drawTarget(ctx,f.b,{x:0,y:-100});return ctx.calls};
 assert.equal(draw().length,1);assert.deepEqual(draw()[0].pixels,[33,138,165,33,33,33,33,33]);
 f.tick(38);assert.equal(effects[1].spec.steps[effects[1].step].flags,31);assert.equal(draw().length,1);f.tick();assert.equal(draw().length,1);f.tick();assert.equal(effects[1].spec.steps[effects[1].step].flags,63);assert.equal(draw().length,2);
 const before=f.p.current.tick,x=draw()[0].x;f.b.actor.pos.x+=10.5;assert.equal(draw()[0].x,x+11);assert.equal(f.p.current.tick,before);
});
test('both layers complete at 2350ms then next target phase removes; no successor or loop',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);const e=f.p.current.effects;
 f.tick(93);assert(e.every(x=>!x.completed&&!x.removed));f.tick();assert(e.every(x=>x.completed&&x.step===0&&!x.removed));
 const ctx=canvas();f.p.drawTarget(ctx,f.b,{x:0,y:-100});assert.equal(ctx.calls.length,1);
 f.tick();assert.equal(f.p.current,null);assert.equal(f.sounds.length,2);assert(f.sounds.every(s=>s.pauses===0));
 f.p.retainTarget(null);assert(f.sounds.every(s=>s.pauses===1));
});
test('20 owner type0 action3 steps alternate 50/25ms for 750ms; explicit ticks only',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);assert.deepEqual(f.p.pose(),{action:3,direction:2,step:0});
 f.setTime(100000);for(let i=0;i<5;i++){f.p.pose();f.p.drawTarget(canvas(),f.b,{x:0,y:0})}assert.equal(f.p.current.tick,0);
 const observed=[];for(let t=0;t<30;t++){observed.push(f.p.pose().step);f.tick()}
 assert.deepEqual(observed,Array.from({length:10},(_,i)=>[2*i,2*i,2*i+1]).flat());assert.equal(f.p.pose(),null);
 const cancel=fixture();cancel.p.observe(cancel.op,cancel.c,cancel.b);cancel.p.cancelPose();cancel.tick();assert.equal(cancel.p.pose(),null);assert(cancel.p.current);
 for(const type of [1,2,3,undefined]){const g=fixture();g.c.world.player.type=type;g.p.observe(g.op,g.c,g.b);assert.equal(g.p.pose(),null);assert(g.p.current)}
});
test('duplicate and missing binding consume once; same-context reset cannot replay; cap is fail closed',()=>{
 const f=fixture();assert(f.p.observe(f.op,f.c,f.b));assert(!f.p.observe(f.op,f.c,f.b));assert.equal(f.sounds.length,2);
 f.p.reset(null);f.p.reset(f.c);assert(!f.p.observe(f.op,f.c,f.b));
 for(let i=1;i<256;i++)assert(!f.p.observe({...f.op,request_id:'r'+i},f.c,null));
 assert.equal(f.p.seen.size,256);assert(!f.p.observe({...f.op,request_id:'overflow'},f.c,f.b));
 const next={...f.c,generation:4};f.p.reset(next);assert(f.p.observe(f.op,next,f.b));
 for(const change of [b=>b.key='4:4',b=>b.resource++,b=>b.entry_generation++,b=>b.actor=null,b=>b.actor.pos.x=NaN,b=>b.dead=0]){const g=fixture(),b=clone(g.b);change(b);assert(!g.p.observe(g.op,g.c,b));assert(!g.p.observe(g.op,g.c,g.b))}
});
test('current context identity, epoch, stream, map and target actor/generation retire effects/audio',()=>{
 const f=fixture();assert(!f.p.observe(f.op,{...f.c},f.b));
 for(const change of [g=>g.c.world={},g=>g.c.epoch++,g=>g.c.generation++,g=>g.c.world.map='004',g=>g.p.reset(null),g=>g.p.destroy()]){
  const g=fixture();g.p.observe(g.op,g.c,g.b);change(g);assert.equal(g.p.pose(),null);assert.equal(g.p.current,null);assert.equal(g.sounds[0].pauses,1);
 }
 for(const change of [b=>b.actor=clone(b.actor),b=>b.resource++,b=>b.entry_generation++,b=>b.key='4:5']){const g=fixture();g.p.observe(g.op,g.c,g.b);change(g.b);assert(!g.p.retainTarget(g.b));assert.equal(g.sounds[0].pauses,1)}
});
test('death and45 retain particles; no target pose, numeric damage or authority mutations',()=>{
 const f=fixture();f.b.dead=true;f.b.actor.action=5;f.b.actor.hp=0;
 f.c.world.skill_observations={active_skills:[10],ended_skills:[]};const before=clone({op:f.op,world:f.c.world,actor:f.b.actor});
 f.p.observe(f.op,f.c,f.b);f.tick(20);assert(f.p.drawTarget(canvas(),f.b,{x:0,y:0}));assert.equal(f.b.actor.action,5);
 f.c.world.skill_observations={active_skills:[],ended_skills:[10]};f.p.retainTarget(f.b);assert(f.p.current);
 f.tick(75);assert.equal(f.p.current,null);assert.deepEqual(f.c.world.skill_observations,{active_skills:[],ended_skills:[10]});
 assert.deepEqual(f.op,before.op);assert.deepEqual(f.b.actor,before.actor);assert.equal(f.c.world.player.mp,875);assert.equal(f.sounds.length,2);
 const g=fixture();g.c.world.skill_observations={active_skills:[10]};g.p.observe({...g.op,tail:'ffffffff'},g.c,g.b);g.tick(95);assert.deepEqual(g.c.world.skill_observations,{active_skills:[10]});
});
test('sound98 twice, default mute, volume, no retroactive playback and natural end',()=>{
 const f=fixture({enabled:false});f.p.observe(f.op,f.c,f.b);assert.equal(f.sounds.length,0);f.p.setSoundEnabled(true);f.tick(95);assert.equal(f.sounds.length,0);
 const g=fixture();g.p.setVolume(.4);g.p.observe(g.op,g.c,g.b);assert.equal(g.sounds[0].url,'owner-bind/0098.wav');assert.equal(g.sounds[0].volume,.4);g.p.setVolume(2);assert.equal(g.sounds[0].volume,1);assert(!g.p.setVolume(NaN));g.sounds[0].onended();assert.equal(g.p.soundStates.size,1);assert.equal(g.sounds[0].pauses,0);g.sounds[1].onended();assert.equal(g.p.soundStates.size,0);
 const h=fixture();h.p.observe(h.op,h.c,h.b);h.p.setSoundEnabled(false);assert.equal(h.sounds[0].pauses,1);assert.equal(h.p.soundStates.size,0);
});
test('pending sound stops at expiry, target removal, context change; late callbacks cannot restart',async()=>{
 for(const action of [f=>f.tick(94),f=>{f.setTime(2351);f.p.retainTarget(f.b)},f=>f.p.retainTarget(null),f=>f.p.reset(null),f=>f.p.destroy()]){
  const f=fixture({autoPlaying:false});f.p.observe(f.op,f.c,f.b);const late=f.sounds[0].onplaying;action(f);late();assert(f.sounds[0].pauses>=1);assert.equal(f.p.soundStates.size,0);
 }
 for(const fail of [false,true]){const handles=[];const f=fixture();let pauses=0;f.p.audioFactory=()=>({play(){return new Promise((resolve,reject)=>handles.push({resolve,reject}))},pause(){pauses++}});f.p.observe(f.op,f.c,f.b);assert.equal(handles.length,2);f.p.reset(null);for(const h of handles)if(fail)h.reject(Error('blocked'));else h.resolve();await Promise.resolve();await Promise.resolve();assert.equal(f.p.soundStates.size,0);assert(pauses>=2)}
});
test('three variants freeze one bounded CRT-style selection; draw, duplicate and restore never reroll',()=>{
 for(const value of [0,1,2,3,32766,32767]){
  let calls=0;const f=fixture({random15:()=>{calls++;return value}});
  assert(f.p.observe({...f.op,tail:'ffffffff'},f.c,f.b));
  assert.equal(f.p.current.selectedExtra,['ef061','ef062','ef063'][value%3]);
  assert.deepEqual(f.p.current.effects.map(e=>e.spec.resource),['ef060',f.p.current.selectedExtra]);
  assert.equal(calls,1);assert.equal(f.sounds.length,2);assert(f.sounds.every(s=>s.plays===1&&s.url==='owner-bind/0098.wav'));
  f.tick(39);let ctx=canvas();f.p.drawTarget(ctx,f.b,{x:0,y:-100});assert.equal(ctx.calls.length,1);
  f.tick();ctx=canvas();f.p.drawTarget(ctx,f.b,{x:0,y:-100});assert.equal(ctx.calls.length,2);
  const specs=f.p.current.effects.map(e=>e.spec.frames[e.spec.steps[e.step].frame]);
  assert.deepEqual(ctx.calls.map(c=>[c.x,c.y]),specs.map(x=>[f.b.actor.pos.x+x.x,f.b.actor.pos.y+x.y+100]));
  assert(!f.p.observe(f.op,f.c,f.b));f.tick(55);assert.equal(f.p.current,null);
  f.p.reset(null);f.p.reset(f.c);assert(!f.p.observe(f.op,f.c,f.b));assert.equal(calls,1);
 }
});
test('random15 full range preserves modulo3 counts and rejects noninteger/out-of-range sources',()=>{
 let value=0;const f=fixture({enabled:false,random15:()=>value}),counts=[0,0,0];
 for(value=0;value<32768;value++){
  f.c.generation++;f.p.reset(f.c);assert(f.p.observe(f.op,f.c,f.b));
  counts[f.p.pack.random_extras.indexOf(f.p.current.selectedExtra)]++;
 }
 assert.deepEqual(counts,[10923,10923,10922]);
 for(const bad of [-1,32768,.5,NaN,Infinity,'1',null,undefined]){
  let calls=0;const g=fixture({random15:()=>{calls++;return bad}});
  assert(!g.p.observe(g.op,g.c,g.b));assert.equal(g.p.current,null);assert.equal(g.sounds.length,0);
  g.p.random15=()=>{calls++;return 0};assert(!g.p.observe(g.op,g.c,g.b));assert.equal(calls,1);
 }
 const g=fixture({random15:()=>{throw Error('rng')}});assert(!g.p.observe(g.op,g.c,g.b));assert.equal(g.sounds.length,0);
 let calls=0;const h=fixture({random15:()=>{calls++;return 0}});assert(!h.p.observe(h.op,h.c,null));assert.equal(calls,0);
});
test('production default samples each event, while history and failed receipts never draw randomness',()=>{
 const original=Math.random;const values=[0,1/32768,2/32768],f=fixture();let calls=0;
 try{
  Math.random=()=>{calls++;return values.shift()};
  const p=new P(pack(),{now:()=>0});p.reset(f.c);
  for(let i=0;i<3;i++){
   assert(p.observe({...f.op,request_id:'prod'+i},f.c,f.b));assert.equal(p.current.selectedExtra,'ef06'+(i+1));
  }
  assert.equal(calls,3);
  assert(!p.observe({...f.op,source:'history'},f.c,f.b));assert(!p.observe({...f.op,raw_result:14},f.c,f.b));assert.equal(calls,3);
 }finally{Math.random=original}
});
test('both creation sounds have independent playing, expiry and failure lifecycles',()=>{
 const f=fixture({autoPlaying:false});f.p.observe(f.op,f.c,f.b);assert.equal(f.p.soundStates.size,2);
 f.sounds[0].onplaying();const late=f.sounds[1].onplaying;
 f.tick(94);assert.equal(f.p.soundStates.size,1);assert.equal(f.sounds[0].pauses,0);assert.equal(f.sounds[1].pauses,1);
 late();assert.equal(f.p.soundStates.size,1);f.p.retainTarget(null);assert.equal(f.sounds[0].pauses,1);
 const g=fixture();let requests=0;g.p.audioFactory=()=>{requests++;throw Error('unavailable')};
 assert(g.p.observe(g.op,g.c,g.b));assert.equal(requests,2);assert(g.p.current);assert.equal(g.op.status,'confirmed');
});
