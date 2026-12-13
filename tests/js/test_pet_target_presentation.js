'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const Presentation=require('../../web/pet-target-presentation.js');
const sourcePath=path.join(__dirname,'../../docs/evidence/t904-pet20-presentation/source.json');
const bytes=fs.readFileSync(sourcePath),source=JSON.parse(bytes);
const clone=x=>JSON.parse(JSON.stringify(x));
function pack(){
 const p={schema_version:1,profile:'pet20lv2-ef090-ef091-v1',tick_ms:25,evidence_sha256:crypto.createHash('sha256').update(bytes).digest('hex'),source_sha256:clone(source.source_sha256),effects:{},actors:{},sounds:{}};
 for(const [key,script,format,completion,sound] of [['ef090','spl061','marked_rgb565',41,97],['ef091','spl185','marked_rgb565',37,0],['ef308','etcspl007','ordinary_rgb555',29,0]]){
  const e=source.effects[key];
  p.effects[key]={resource:key,script,format,active:1,trigger:1,attach:2,pass:1,action:0,direction:0,offset:[0,0],posture:1,motion:0,ticks_per_step:2,completion_step:completion,creation_sound:sound,
   steps:e.ina.actions[0].steps.map(s=>({frame:s.layers[0].frame,flags:s.layers[0].flags,visible:!!(s.layers[0].flags&32)})),
   // Small sparse substitutions retain every original frame anchor/dimension and
   // INA step. They exercise pixels without pretending to verify original art.
   frames:e.frames.map(f=>({x:f.x,y:f.y,width:f.width,height:f.height,pixels:f.width&&f.height?[format==='marked_rgb565'?[0,0,0,0x1234]:[0,0,0x9234]]:[]}))};
 }
 for(const [key,a] of Object.entries(source.actors))p.actors[key]={resource:Number(key),sprite:a.resource,layer:key==='269'?0:1,action:3,ticks_per_step:2,step_count:a.action3.steps.length,sound_events:a.action3.steps.flatMap((s,i)=>s.events[0]===-1?[]:[{step:i,id:s.events[0]}]),direction_frames:clone(a.resolved)};
 for(const [id,s] of Object.entries(source.sounds)){const file=id.padStart(4,'0')+'.wav';p.sounds[id]={id:Number(id),file,sha256:p.source_sha256['data/effect/'+file],sample_rate:s.rate,channels:s.channels,sample_width:s.width,sample_frames:s.frames}}
 return p;
}
function fixture(resource=269,{enabled=true,autoPlaying=true}={}){
 let time=0;const sounds=[];
 const p=new Presentation(pack(),{now:()=>time,soundEnabled:enabled,audioFactory:url=>{
  const s={url,plays:0,pauses:0,currentTime:7,play(){this.plays++;if(autoPlaying)this.onplaying();},pause(){this.pauses++}};sounds.push(s);return s;
 }});
 const c={world:{map:'003',hp:50,mp:30},epoch:7,generation:3};p.reset(c);
 const b={caster:{slot:0,generation:1,resource,level:16},target:{key:'4:3',resource:419,entry_generation:2},casterActor:{pos:{x:640,y:16},action:0,hp:50,mp:30},targetActor:{pos:{x:704,y:16},action:0,hp:99},logicTick:10,mapWidth:256,mapHeight:256,casterAction:0,targetAction:0,casterDead:false,targetDead:false};
 const op={kind:'pet_target',request_id:'req1',skill:20,level:2,caster:clone(b.caster),target:{kind:4,id:3,generation:2,resource:419},expected:{mp:30,cost:10},status:'confirmed',mp_observed:true,result_observed:true,raw_result:1,epoch:7,started_ms:0,cooldown_until:5000};
 const tick=(n=1)=>{for(let j=0;j<n;j++){b.logicTick++;time+=25;p.step25ms([b])}};
 return {p,c,b,op,sounds,tick,setTime:n=>time=n};
}
function canvas(){
 const calls=[];return {calls,canvas:{width:1000,height:500},getImageData(x,y,width,height){calls.push({x,y,width,height});const data=new Uint8ClampedArray(width*height*4);data.fill(33);return {width,height,data}},putImageData(region,x,y){calls[calls.length-1].pixels=Array.from(region.data.slice(0,8))}};
}
test('strict frozen original pack metadata and sparse format validation',()=>{
 assert(Presentation.validPack(pack()));
 const changes=[p=>p.profile='other',p=>p.source_sha256.extra='x',p=>p.source_sha256['MixMaster.exe']='0'.repeat(64),p=>p.effects.ef090.completion_step=42,p=>p.effects.ef090.offset[0]=1,p=>p.effects.ef091.steps[0].visible=true,p=>p.effects.ef308.frames[0].width=1,p=>p.effects.ef308.frames[0].pixels=[[0,0,4]],p=>p.effects.ef090.frames[0].pixels=[[0,0,31,1]],p=>p.effects.ef090.frames[0].pixels=[[0,0,0,0x8000]],p=>p.effects.ef308.frames[1].pixels=[[0,0,0x10000]],p=>p.effects.ef090.frames[0].pixels=[[1,0,0,1],[0,0,0,1]],p=>p.actors[208].layer=0,p=>p.actors[269].direction_frames[0][0][1]=1,p=>p.actors[208].sound_events[0].step=3,p=>p.sounds[97].sample_frames=1,p=>p.effects.ef090.unknown=1];
 for(const change of changes){const p=pack();change(p);assert.equal(Presentation.validPack(p),false)}
 const p=pack();p.effects.ef090.frames[0].pixels=[[0,0,30,0]];assert(Presentation.validPack(p));
 const bad=new Presentation(null);assert(bad.limitations.includes('invalid_asset_pack'));assert(Object.isFrozen(bad.limitations));
});
test('only confirmed1/resisted14 plus MP and result evidence trigger; zero has no effects or action',()=>{
 for(const change of [o=>{o.raw_result=0;o.status='failed'},o=>o.status='pending',o=>o.status='unconfirmed',o=>o.status='rejected',o=>o.raw_result=14,o=>o.mp_observed=false,o=>o.result_observed=false,o=>o.expected.cost=11,o=>o.expected.mp=9,o=>o.skill=19,o=>o.level=1,o=>o.epoch=6,o=>o.caster.level=17,o=>o.target.id=1024,o=>o.prior_session=true,o=>o.snapshot=true,o=>o.history=true,...['http','history','snapshot','prior_session'].map(v=>o=>o.source=v)]){
  const f=fixture();change(f.op);assert.equal(f.p.observe(f.op,f.c,f.b),false);assert.equal(f.p.instances.length,0);assert.equal(f.sounds.length,0);assert.equal(f.p.casterPose(f.b),null);
 }
 for(const result of [1,14]){const f=fixture();f.op.raw_result=result;f.op.status=result===14?'resisted':'confirmed';assert(f.p.observe(f.op,f.c,f.b));assert.equal(f.p.instances[0].effects.length,result===14?3:2)}
});
test('simultaneous ordered target layers, 500/850ms visibility, ordinary low15 RGB555 with transparency',()=>{
 const f=fixture();f.op.raw_result=14;f.op.status='resisted';assert(f.p.observe(f.op,f.c,f.b));const effects=f.p.instances[0].effects;
 assert.deepEqual(effects.map(e=>e.spec.resource),['ef090','ef091','ef308']);
 const draw=()=>{const ctx=canvas();f.p.drawTargetAfterBody(ctx,f.b,{x:0,y:-250});return ctx.calls};
 assert.equal(draw().length,1);f.tick(19);assert.equal(draw().length,1);f.tick();assert.equal(draw().length,2);
 f.tick(13);assert.equal(draw().length,2);f.tick();const calls=draw();assert.equal(calls.length,3);
 assert.equal(calls[0].x,704+effects[0].spec.frames[effects[0].spec.steps[effects[0].step].frame].x);
 assert.equal(calls[1].x,704+effects[1].spec.frames[effects[1].spec.steps[effects[1].step].frame].x);
 assert.equal(calls[2].x,675);assert.deepEqual(calls[2].pixels,[32,139,164,255,33,33,33,33]);
 // Current target foot is followed at draw time; drawing advances no phase.
 const before=f.p.instances[0].tick;f.b.targetActor.pos.x+=10;assert.equal(draw()[2].x,685);assert.equal(f.p.instances[0].tick,before);
});
test('82/74/58 phases reset then next owner phase removes independently',()=>{
 const f=fixture();f.op.raw_result=14;f.op.status='resisted';f.p.observe(f.op,f.c,f.b);const effects=f.p.instances[0].effects;
 f.tick(57);assert(!effects[2].completed);f.tick();assert(effects[2].completed);assert.equal(effects[2].step,0);assert(!effects[2].removed);f.tick();assert(effects[2].removed);
 f.tick(14);assert(!effects[1].completed);f.tick();assert(effects[1].completed);assert.equal(effects[1].step,0);assert(!effects[1].removed);f.tick();assert(effects[1].removed);
 f.tick(6);assert(!effects[0].completed);f.tick();assert(effects[0].completed);assert.equal(effects[0].step,0);assert.equal(f.p.instances.length,1);f.tick();assert.equal(f.p.instances.length,0);
 assert.equal(f.sounds[0].pauses,0); // 97 naturally outlives all particles.
 f.p.retainActors([]);assert.equal(f.sounds[0].pauses,1);
});
test('only 208 may grow within rank 2, higher ranks do not borrow its layers',()=>{
 for(const [resource,level,ok] of [[208,26,true],[208,29,true],[208,30,false],[208,45,false],[269,17,false]]){
  const f=fixture(resource);f.b.caster.level=f.op.caster.level=level;
  assert.equal(f.p.observe(f.op,f.c,f.b),ok);
 }
});
test('pet269 400ms and pet208 600ms actions with independent original departure-step sounds',()=>{
 for(const [resource,steps,soundTicks] of [[269,8,[12]],[208,12,[6,14,22]]]){
  const f=fixture(resource);f.p.observe(f.op,f.c,f.b);assert.deepEqual(f.p.casterPose(f.b),{action:3,direction:2,step:0,pet_skill20:true});assert.equal(f.sounds[0].url,'pet-target/0097.wav');
  let previous=1;const observed=[];
  for(let t=1;t<=steps*2;t++){f.tick();const pose=f.p.casterPose(f.b);assert.equal(pose?.step,t===steps*2?undefined:Math.floor(t/2));if(f.sounds.length>previous){observed.push(t);previous=f.sounds.length}}
  assert.deepEqual(observed,soundTicks);assert(f.sounds.slice(1).every(s=>s.url.endsWith(resource===269?'0190.wav':'0148.wav')));assert.equal(f.p.casterPose(f.b),null);assert.equal(f.p.instances.length,1);
 }
});
test('logic tick is monotonic and single phase, no wallclock catchup or render progress',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);f.setTime(100000);for(let i=0;i<3;i++){f.p.drawTargetAfterBody(canvas(),f.b,{x:0,y:0});f.p.casterPose(f.b);f.p.step25ms([f.b])}assert.equal(f.p.instances[0].tick,0);
 f.b.logicTick=999;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,1);f.b.logicTick=998;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,1);f.b.logicTick=1000;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,2);
});
test('exact binding required, missing binding consumes once, snapshots cannot be backfilled',()=>{
 for(const change of [b=>b.caster.generation++,b=>b.caster.slot++,b=>b.caster.resource=208,b=>b.target.entry_generation++,b=>b.target.resource++,b=>b.target.key='4:4',b=>b.casterActor.pos.x=NaN]){
  const f=fixture(),b={...f.b,caster:clone(f.b.caster),target:clone(f.b.target),casterActor:clone(f.b.casterActor)};change(b);assert.equal(f.p.observe(f.op,f.c,b),false);assert.equal(f.p.observe(f.op,f.c,f.b),false);
 }
 const f=fixture();assert.equal(f.p.observe(f.op,f.c,null),false);assert.equal(f.p.observe(f.op,f.c,f.b),false);
});
test('duplicate receipt including 99/9A cannot double play; bounded history preserved through same-context reset',()=>{
 const f=fixture();assert(f.p.observe(f.op,f.c,f.b));assert.equal(f.p.observe({...f.op},f.c,f.b),false);assert.equal(f.sounds.length,1);
 f.p.reset(f.c);assert.equal(f.p.observe(f.op,f.c,f.b),false);f.p.reset(null);f.p.reset(f.c);assert.equal(f.p.observe(f.op,f.c,f.b),false);
 for(let i=1;i<256;i++)f.p.observe({...f.op,request_id:'r'+i},f.c,null);
 assert.equal(f.p.seen.size,256);assert.equal(f.p.observe({...f.op,request_id:'full'},f.c,f.b),false);
 const next={...f.c,generation:4};f.p.reset(next);assert.equal(f.p.seen.size,0);assert(f.p.observe(f.op,next,f.b));
});
test('context replacement, map mutation, actor references, generations, ambiguity clear effects and audio',()=>{
 for(const change of [b=>b.casterActor=clone(b.casterActor),b=>b.targetActor=clone(b.targetActor),b=>b.caster.generation++,b=>b.caster.resource=208,b=>b.caster.level++,b=>b.target.entry_generation++,b=>b.target.resource++,b=>b.mapWidth--]){
  const f=fixture();f.p.observe(f.op,f.c,f.b);change(f.b);f.p.retainActors([f.b]);assert.equal(f.p.instances.length,0);assert.equal(f.sounds[0].pauses,1);
 }
 const f=fixture();f.p.observe(f.op,f.c,f.b);f.p.retainActors([f.b,f.b]);assert.equal(f.p.instances.length,0);
 for(const change of [f=>f.c.world.map='004',f=>f.c.generation++,f=>f.c.epoch++,f=>f.p.reset(null),f=>f.p.destroy()]){const f=fixture();f.p.observe(f.op,f.c,f.b);change(f);assert.equal(f.p.casterPose(f.b),null);assert.equal(f.p.instances.length,0);assert.equal(f.sounds[0].pauses,1)}
});
test('source nonidle/death permanently cancels pose/action sounds, target death retains finite particles',()=>{
 for(const change of [b=>b.casterAction=2,b=>b.casterDead=true]){
  const f=fixture(208);f.p.observe(f.op,f.c,f.b);f.tick(6);assert.equal(f.sounds.length,2);change(f.b);f.p.retainActors([f.b]);assert.equal(f.p.casterPose(f.b),null);assert.equal(f.sounds[1].pauses,1);assert.equal(f.sounds[0].pauses,0);
  f.b.casterAction=0;f.b.casterDead=false;f.tick(18);assert.equal(f.sounds.length,2);assert.equal(f.p.casterPose(f.b),null);
 }
 const f=fixture();f.p.observe(f.op,f.c,f.b);f.b.targetDead=true;f.b.targetAction=5;f.b.targetActor.action=5;f.tick(20);assert(f.p.drawTargetAfterBody(canvas(),f.b,{x:0,y:-250}));assert.equal(f.b.targetActor.action,5);f.tick(63);assert.equal(f.p.instances.length,0);
});
test('multiple casters retain independent timelines and bindings; new same-caster pose supersedes only its pose',()=>{
 const f=fixture(),b2={...f.b,caster:{...f.b.caster,slot:1,resource:208},casterActor:clone(f.b.casterActor)};
 f.p.observe(f.op,f.c,f.b);assert(f.p.observe({...f.op,request_id:'two',caster:clone(b2.caster)},f.c,b2));assert.equal(f.p.instances.length,2);
 f.b.logicTick++;b2.logicTick++;f.p.step25ms([f.b,b2]);assert.deepEqual(f.p.instances.map(i=>i.tick),[1,1]);
 assert(f.p.observe({...f.op,request_id:'three'},f.c,f.b));assert(f.p.instances[0].poseCancelled);assert(!f.p.instances[1].poseCancelled);assert(!f.p.instances[2].poseCancelled);
 f.p.retainActors([b2]);assert.equal(f.p.instances.length,1);assert.equal(f.p.instances[0].actors.caster.slot,1);
});
test('sound defaults, volume, mute, no retroactive creation, late onset and disposal',()=>{
 const f=fixture(269,{enabled:false});f.p.observe(f.op,f.c,f.b);assert.equal(f.sounds.length,0);f.p.setSoundEnabled(true);assert.equal(f.sounds.length,0);f.p.setVolume(.4);f.tick(12);assert.equal(f.sounds.length,1);assert.equal(f.sounds[0].volume,.4);f.p.setVolume(2);assert.equal(f.sounds[0].volume,1);assert.equal(f.p.setVolume(NaN),false);f.p.setSoundEnabled(false);assert.equal(f.sounds[0].pauses,1);assert.equal(f.p.soundStates.size,0);
 const pending=fixture(269,{autoPlaying:false});pending.p.observe(pending.op,pending.c,pending.b);const callback=pending.sounds[0].onplaying;pending.setTime(2051);callback();assert.equal(pending.sounds[0].pauses,1);assert.equal(pending.p.soundStates.size,0);
 const pending2=fixture(269,{autoPlaying:false});pending2.p.observe(pending2.op,pending2.c,pending2.b);pending2.tick(12);const action=pending2.sounds[1],late=action.onplaying;pending2.b.casterAction=2;pending2.p.retainActors([pending2.b]);late();assert(action.pauses>=1);pending2.p.destroy();assert.equal(pending2.p.soundStates.size,0);
 const ended=fixture();ended.p.observe(ended.op,ended.c,ended.b);ended.sounds[0].onended();assert.equal(ended.p.soundStates.size,0);assert.equal(ended.sounds[0].pauses,0);
});
test('audio play rejection is contained, late promise after reset cannot restart',async()=>{
 let resolve,reject;
 for(const fail of [false,true]){
  const f=fixture();f.p.audioFactory=()=>({play(){return new Promise((r,j)=>{resolve=r;reject=j})},pause(){},currentTime:0});f.p.observe(f.op,f.c,f.b);f.p.reset(null);if(fail)reject(Error('blocked'));else resolve();await Promise.resolve();await Promise.resolve();assert.equal(f.p.soundStates.size,0);
 }
});
test('does not mutate operation, world, actor positions, HP/MP or action',()=>{
 const f=fixture();const before=clone({op:f.op,world:f.c.world,caster:f.b.casterActor,target:f.b.targetActor,identity:[f.b.caster,f.b.target]});
 f.p.observe(f.op,f.c,f.b);f.tick(83);f.p.destroy();assert.deepEqual({op:f.op,world:f.c.world,caster:f.b.casterActor,target:f.b.targetActor,identity:[f.b.caster,f.b.target]},before);
});
