'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs');
const Presentation=require('../../web/pet-positive-presentation.js');
const metadata=require('../fixtures/t1024-pack-metadata.json');
const clone=x=>JSON.parse(JSON.stringify(x));
// Explicit synthetic pixels/receipts only; pins and geometry come from T1023.
function pack(){const p=clone(metadata);for(const f of p.effects.ef190.frames)f.pixels=[[0,0,0,0x1234]];return p}
function fixture({enabled=true,autoPlaying=true}={}){
 let time=0;const sounds=[];
 const p=new Presentation(pack(),{now:()=>time,soundEnabled:enabled,audioFactory:url=>{
  const s={url,plays:0,pauses:0,currentTime:7,play(){this.plays++;if(autoPlaying)this.onplaying()},pause(){this.pauses++}};sounds.push(s);return s;
 }});
 const c={world:{map:'003',player:{entity_id:12,type:0,hp:50,mp:30},skill_effects:{effects:[]}},epoch:7,generation:3,entry_generation:9};p.reset(c);
 const b={caster:{slot:0,generation:1,resource:278,level:35},target:{kind:3,id:12,entry_generation:9,type:0},casterActor:{pos:{x:640,y:200},action:0,hp:50,mp:30},targetActor:{pos:{x:704,y:200},action:0,hp:99},logicTick:10,mapWidth:256,mapHeight:256,casterAction:0,targetAction:0,targetDirection:6,casterDead:false,targetDead:false};
 const op={kind:'pet_positive',request_id:'synthetic-1',skill:18,level:3,caster:clone(b.caster),target:{kind:3,id:12,entry_generation:9},expected:{mp:30,cost:16,effect:5},status:'confirmed',mp_observed:true,result_observed:true,effect_observed:true,raw_result:1,epoch:7,started_ms:900,write_started_ms:1000,cooldown_until:6000};
 const tick=(n=1)=>{for(let j=0;j<n;j++){b.logicTick++;time+=25;p.step25ms([b])}};
 return {p,c,b,op,sounds,tick,setTime:n=>time=n};
}
function canvas(){const calls=[];return {calls,canvas:{width:1000,height:500},getImageData(x,y,width,height){calls.push({x,y,width,height});const data=new Uint8ClampedArray(width*height*4);data.fill(33);return {width,height,data}},putImageData(region){calls.at(-1).pixels=Array.from(region.data.slice(0,8))}}}
test('fixed schema/source pins and complete geometry; unknown assets fail closed',()=>{
 assert(Presentation.validPack(pack()));
 for(const change of [p=>p.profile='other',p=>p.source_sha256.extra='x',p=>p.target.type=1,p=>p.effects.ef190.completion_step=30,p=>p.effects.ef190.steps[0].frame=1,p=>p.effects.ef190.frames[0].width++,p=>p.effects.ef190.frames[0].pixels=[[0,0,31,0]],p=>p.effects.ef190.frames[0].pixels=[[0,0,0,0x8000]],p=>p.effects.ef190.frames[0].pixels=[[1,0,0,0],[0,0,0,0]],p=>delete p.effects.ef190.steps[1],p=>delete p.effects.ef190.frames[0].pixels[0],p=>p.actors[278].direction_frames[5][0][1]=false,p=>p.sounds[96].sample_frames++]){const p=pack();change(p);assert.equal(Presentation.validPack(p),false)}
 const f=fixture();f.p=new Presentation(null);f.p.reset(f.c);assert(!f.p.observe(f.op,f.c,f.b));assert(f.p.limitations.includes('invalid_asset_pack'));
});

function selfPet(){
 const f=fixture(),{b,op}=f;
 const target={kind:b.caster.slot,id:12,entry_generation:9,generation:b.caster.generation};
 Object.assign(b,{target:clone(target),targetActor:b.casterActor});
 Object.assign(op,{kind:'pet_positive_self',target,status:'result_observed',effect_observed:false});
 return f;
}
test('self pet plays once on its own body with the current facing and no hero pose',()=>{
 for(let direction=0;direction<8;direction++){
  const {p,b,c,op,tick,sounds}=selfPet();
  b.targetDirection=direction;
  assert(p.observe(op,c,b));
  assert(!p.observe(clone(op),c,b));
  assert.equal(p.casterPose(b).direction,direction);
  assert.equal(p.targetPose(b),null);
  assert(p.drawTargetAfterBody(canvas(),b,{x:0,y:0}));
  tick(14);assert.equal(sounds.length,2);
  assert.deepEqual(c.world.skill_effects.effects,[]);
  assert(!p.retainActors([{...b,targetActor:clone(b.casterActor)}]));
  assert(!p.instances.length);
 }
 for(const mutate of [f=>f.op.kind='pet_positive_other',f=>f.op.kind='pet_positive',
   f=>f.op.status='confirmed',f=>f.op.effect_observed=true,f=>f.op.raw_result=0,
   f=>f.op.result_observed=false,f=>f.op.mp_observed=false,f=>f.op.prior_session=true,
   f=>f.op.target.kind=f.b.target.kind=1,f=>f.op.target.generation=f.b.target.generation=2,
   f=>f.b.targetActor=clone(f.b.casterActor),f=>f.b.casterDead=true,f=>f.b.targetDead=true,
   f=>f.op.target.entry_generation--,f=>f.op.target.id++,f=>f.op.target.resource=278]){
  const f=selfPet();mutate(f);assert(!f.p.observe(f.op,f.c,f.b));assert(!f.sounds.length);
 }
 const f=selfPet();f.p.reset(f.c,f.op);assert(!f.p.observe(f.op,f.c,f.b));
});
test('self pet observation requires both ends of the same appearance and is silent',()=>{
 const {p,b,c,sounds}=selfPet(),ctx=clone(c);
 ctx.world.player.entity_id=30;
 const ev={skill:18,level:3,raw_result:1,epoch:7,entry_generation:9,source_kind:0,target_kind:0,
  source_id:12,target_id:12,source_entry_generation:1,target_entry_generation:1};
 for(const [k,v] of Object.entries(ev))assert.equal(p.spectator({...ev,[k]:v+1},ctx,b),null,k);
 const visual=p.spectator(ev,ctx,b);
 assert(visual?.observer&&visual.casterPose(b));assert(!visual.targetPose(b));
 assert(visual.drawTargetAfterBody(canvas(),b,{x:0,y:0}));
 b.target.generation++;b.caster.generation++;
 assert(!visual.retainActors([b]));
 assert(!p.seen.size&&!p.instances.length&&!sounds.length);
});
function otherPet(){
 const f=fixture();
 const target={kind:1,id:12,entry_generation:9,generation:31,resource:269,level:30};
 f.b.target=clone(target);
 Object.assign(f.op,{kind:'pet_positive_other',target,status:'result_observed',effect_observed:false});
 return f;
}
test('pet-only recipients do not use the owner pose pack on any of the four templates',()=>{
 for(const make of [selfPet,otherPet])for(const type of [0,1,2,3,4,-1,true,'0',undefined]){
  const {p,c,op,b}=make();
  c.world.player.type=type;p.reset(c);
  const supported=[0,1,2,3].includes(type);
  assert.equal(p.observe(op,c,b),supported);
  if(!supported)continue;
  assert(p.casterPose(b));assert.equal(p.targetPose(b),null);
  assert(p.drawTargetAfterBody(canvas(),b,{x:0,y:0}));
  c.world.player.type=(type+1)%4;
  assert(!p.casterPose(b));assert(!p.instances.length);
 }
 for(const type of [1,2,3]){
  const {p,c,op,b}=fixture();c.world.player.type=type;p.reset(c);
  assert(!p.observe(op,c,b));
 }
});
test('another owned pet needs its own generation, result and MP, never supplies hero status',()=>{
 const f=otherPet(),{p,op,b,c}=f;
 assert(p.observe(op,c,b));assert.equal(p.instances.length,1);
 assert(!p.observe(clone(op),c,b));
 assert(p.casterPose(b));assert.equal(p.targetPose(b),null);
 assert(p.drawTargetAfterBody(canvas(),b,{x:0,y:0}));
 f.tick(14);assert.equal(f.sounds.length,2);
 assert.deepEqual(c.world.skill_effects.effects,[]);
 assert(!p.retainActors([{...b,target:{...b.target,generation:32}}]));
 assert(!p.observe(op,c,b));assert(!p.instances.length);
 for(const mutate of [f=>f.op.kind='pet_positive_self',f=>f.op.kind='pet_positive',
   f=>f.op.status='confirmed',f=>f.op.effect_observed=true,f=>f.op.raw_result=0,
   f=>f.op.mp_observed=false,f=>f.op.prior_session=true,f=>f.op.target.kind=f.b.target.kind=0,
   f=>f.b.targetDead=true,f=>f.b.casterDead=true,f=>f.op.target.id++,f=>f.op.target.entry_generation--,
   f=>f.b.target.generation++,f=>f.b.target.resource++,f=>f.b.target.level++,f=>f.b.target.kind=2]){
  const g=otherPet();mutate(g);assert(!g.p.observe(g.op,g.c,g.b));assert.equal(g.sounds.length,0);
 }
 const g=otherPet();g.p.reset(g.c,g.op);assert(!g.p.observe(g.op,g.c,g.b));
});
test('two observed pets on one owner bind separate appearances and play silently',()=>{
 const {p,b,c,sounds}=otherPet(),ctx=clone(c);
 ctx.world.player.entity_id=30;
 const ev={skill:18,level:3,raw_result:1,epoch:7,entry_generation:9,source_kind:0,target_kind:1,
  source_id:12,target_id:12,source_entry_generation:1,target_entry_generation:31};
 for(const [k,v] of Object.entries(ev))assert.equal(p.spectator({...ev,[k]:v+1},ctx,b),null,k);
 const visual=p.spectator(ev,ctx,b);
 assert(visual?.observer&&visual.casterPose(b));assert(!visual.targetPose(b));
 assert(visual.drawTargetAfterBody(canvas(),b,{x:0,y:0}));
 b.targetDead=true;assert(!visual.retainActors([b]));
 assert(!p.instances.length&&!p.seen.size&&!sounds.length);
});
test('silent pet18 observation is independent of owner receipts, permissions and local type',()=>{
 const {p,c,b,op,sounds}=fixture(),ctx=clone(c);
 ctx.world.player={entity_id:20,type:2};
 const ev={skill:18,level:3,raw_result:1,epoch:7,entry_generation:9,source_kind:0,target_kind:3,
  source_id:12,target_id:12,source_entry_generation:1,target_entry_generation:9};
 for(const [k,v] of Object.entries(ev))assert.equal(p.spectator({...ev,[k]:v+1},ctx,b),null,k);
 for(const change of [v=>v.casterDead=true,v=>v.targetDead=true,v=>v.target.type=1,v=>v.caster.resource++,
  v=>v.caster.level--,v=>v.caster.generation++,v=>v.target.entry_generation++])
  {const v=clone(b);change(v);assert.equal(p.spectator(ev,ctx,v),null)}
 assert.equal(p.spectator(ev,c,b),null);
 const visual=p.spectator(ev,ctx,b);
 assert(visual?.observer);assert.equal(visual.pack,p.pack);visual.setSoundEnabled(true);
 assert(!visual.soundEnabled);assert(!visual.observe(op,ctx,b));assert.equal(visual.spectator(ev,ctx,b),null);
 assert.equal(visual.instances.length,1);assert.equal(visual.instances[0].requestId,null);
 assert.equal(p.instances.length,0);assert.equal(p.seen.size,0);
 assert(visual.casterPose(b).pet_skill18);
 for(let i=0;i<16;i++){b.logicTick++;visual.step25ms([b])}
 assert.equal(sounds.length,0);assert.equal(visual.soundStates.size,0);
 assert(p.observe(op,c,b));assert.equal(p.instances.length,1);
 b.casterAction=1;assert(!visual.casterPose(b));b.casterAction=0;assert(!visual.casterPose(b));
 assert(!visual.retainActors([{...b,targetActor:clone(b.targetActor)}]));
 assert.equal(visual.instances.length,0);assert.equal(p.instances.length,1);
});
test('only confirmed current written MP+99+45 evidence can start',()=>{
 for(const change of [o=>o.kind='pet_target',o=>o.skill=19,o=>o.level=7,o=>o.epoch--,o=>o.caster.level--,o=>o.target.id++,o=>o.target.entry_generation++,o=>o.target.kind=0,o=>o.expected.effect=10,o=>o.expected.cost=15,o=>o.expected.mp=15,o=>o.mp_observed=false,o=>o.result_observed=false,o=>o.effect_observed=false,o=>o.status='pending',o=>o.status='unconfirmed',o=>o.status='rejected',o=>{o.status='resisted';o.raw_result=14},o=>o.raw_result=0,o=>o.write_started_ms=null,o=>o.write_started_ms=899,o=>o.cooldown_until++,o=>o.prior_session=true,o=>o.snapshot=true,o=>o.history=true,...['hydrate','http','snapshot','history','prior_session'].map(v=>o=>o.source=v)]){
  const f=fixture();change(f.op);assert.equal(f.p.observe(f.op,f.c,f.b),false);assert.equal(f.sounds.length,0);assert.equal(f.p.instances.length,0);
 }
});
test('actual bridge fractional milliseconds are accepted; malformed or unordered times refused',()=>{
 const f=fixture();f.op.started_ms=2252331675.836708;f.op.write_started_ms=2252331676.154321;f.op.cooldown_until=f.op.write_started_ms+5000;assert(f.p.observe(f.op,f.c,f.b));
 for(const key of ['started_ms','write_started_ms','cooldown_until'])for(const value of [NaN,Infinity,-Infinity,-1,true,'1000',null,Number.MAX_SAFE_INTEGER+1]){const f=fixture();f.op[key]=value;assert(!f.p.observe(f.op,f.c,f.b));assert.equal(f.sounds.length,0)}
});
test('hydrate including pending consumes receipt, repeats and same-entry resets never replay',()=>{
 for(const status of ['confirmed','pending','unconfirmed']){const f=fixture();f.p.reset(f.c,{...f.op,status});assert(!f.p.observe(f.op,f.c,f.b));assert.equal(f.sounds.length,0)}
 const f=fixture();assert(f.p.observe(f.op,f.c,f.b));assert(!f.p.observe(clone(f.op),f.c,f.b));f.p.reset(f.c);assert(!f.p.observe(f.op,f.c,f.b));f.p.reset(null);f.p.reset({...f.c,generation:4});assert(!f.p.observe(f.op,f.p.context,f.b));assert.equal(f.sounds.length,1);
 for(let i=1;i<256;i++)f.p.observe({...f.op,request_id:'missing'+i},f.p.context,null);assert.equal(f.p.seen.size,256);assert(!f.p.observe({...f.op,request_id:'overflow'},f.p.context,f.b));
});
test('old entry or owner rejected even with matching epoch; current next entry can cast',()=>{
 const f=fixture(),c={...f.c,entry_generation:10};f.p.reset(c);assert(!f.p.observe(f.op,c,f.b));f.op.target.entry_generation=10;f.b.target.entry_generation=10;assert(f.p.observe(f.op,c,f.b));
 for(const change of [c=>delete c.entry_generation,c=>c.world.player.type=1,c=>c.world.player.entity_id++]){const f=fixture();change(f.c);f.p.reset(f.c);assert(!f.p.observe(f.op,f.c,f.b))}
});
test('current caster and owner actor identities required; missing/ambiguous binding not backfilled',()=>{
 for(const change of [b=>b.caster.generation++,b=>b.caster.slot++,b=>b.caster.resource=208,b=>b.target.entry_generation++,b=>b.target.id++,b=>b.target.type=1,b=>delete b.targetDirection,b=>b.casterActor.pos.x=NaN]){const f=fixture(),b=clone(f.b);change(b);assert(!f.p.observe(f.op,f.c,b));assert(!f.p.observe(f.op,f.c,f.b))}
 const f=fixture();assert(!f.p.observe(f.op,f.c,null));assert(!f.p.observe(f.op,f.c,f.b));
 const g=fixture();g.p.observe(g.op,g.c,g.b);g.p.retainActors([g.b,g.b]);assert.equal(g.p.instances.length,0);assert.equal(g.sounds[0].pauses,1);
});
test('30 original steps: 1450ms resets to frame0, next owner tick cleans; authority untouched',()=>{
 const f=fixture(),world=JSON.stringify(f.c.world),actors=JSON.stringify([f.b.casterActor,f.b.targetActor]);assert(f.p.observe(f.op,f.c,f.b));const e=f.p.instances[0].effects[0];
 f.tick(57);assert.equal(e.step,28);assert(!e.completed);f.tick();assert(e.completed);assert.equal(e.step,0);assert(!e.removed);
 const ctx=canvas();assert(f.p.drawTargetAfterBody(ctx,f.b,{x:0,y:0}));assert.equal(ctx.calls[0].x,659);assert.equal(ctx.calls[0].y,157);
 f.tick();assert(e.removed);assert.equal(f.p.instances.length,0);assert.equal(f.p.targetPose(f.b),null);assert.equal(JSON.stringify(f.c.world),world);assert.equal(JSON.stringify([f.b.casterActor,f.b.targetActor]),actors);
});
test('caster action3 850ms; sound96 creation and sound169 departure step6 at350ms',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);assert.deepEqual(f.p.casterPose(f.b),{action:3,direction:2,step:0,pet_skill18:true});assert.deepEqual(f.p.targetPose(f.b),{action:0,direction:6,pet_skill18:true});assert.equal(f.sounds[0].url,'pet-positive/0096.wav');
 f.tick(13);assert.equal(f.sounds.length,1);f.tick();assert.equal(f.sounds[1].url,'pet-positive/0169.wav');assert.equal(f.p.casterPose(f.b).step,7);f.tick(19);assert.equal(f.p.casterPose(f.b).step,16);f.tick();assert.equal(f.p.casterPose(f.b),null);assert.equal(f.sounds.length,2);assert.equal(f.p.targetPose(f.b).action,0);
});
test('eight direction mappings retain mirrored original indices; facing uses projected foot',()=>{
 for(const [x,dir,mirror] of [[704,2,false],[576,6,true]]){const f=fixture();f.b.targetActor.pos.x=x;f.p.observe(f.op,f.c,f.b);const pose=f.p.casterPose(f.b);assert.equal(pose.direction,dir);assert.deepEqual(f.p.pack.actors[278].direction_frames[dir][pose.step],[70,mirror])}
 const a=pack().actors[278];for(let i=0;i<17;i++)for(const [d,m] of [[1,7],[2,6],[3,5]]){assert.equal(a.direction_frames[d][i][0],a.direction_frames[m][i][0]);assert.equal(a.direction_frames[m][i][1],true)}
});
test('render does not advance; monotone logic phases never wallclock catch up',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);f.setTime(100000);for(let i=0;i<3;i++){f.p.drawTargetAfterBody(canvas(),f.b,{x:0,y:0});f.p.casterPose(f.b);f.p.step25ms([f.b])}assert.equal(f.p.instances[0].tick,0);
 f.b.logicTick=999;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,1);f.b.logicTick=998;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,1);f.b.logicTick=1000;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,2);
 const ctx=canvas();f.p.drawTargetAfterBody(ctx,f.b,{x:0,y:0});assert.deepEqual(ctx.calls[0].pixels,[33,138,165,33,33,33,33,33]);
});
test('replacement/movement/death cancels poses monotonically and context changes stop sounds',()=>{
 for(const change of [b=>b.casterActor=clone(b.casterActor),b=>b.targetActor=clone(b.targetActor),b=>b.caster.generation++,b=>b.target.entry_generation++,b=>b.mapWidth--]){const f=fixture();f.p.observe(f.op,f.c,f.b);change(f.b);f.p.retainActors([f.b]);assert.equal(f.p.instances.length,0);assert.equal(f.sounds[0].pauses,1)}
 const f=fixture();f.p.observe(f.op,f.c,f.b);f.b.casterAction=1;f.b.targetDirection=5;f.p.retainActors([f.b]);f.b.casterAction=0;f.b.targetDirection=6;assert.equal(f.p.casterPose(f.b),null);assert.equal(f.p.targetPose(f.b),null);f.tick(14);assert.equal(f.sounds.length,1);
 for(const change of [f=>f.c.world.map='004',f=>f.c.epoch++,f=>f.c.entry_generation++,f=>f.c.world.player.entity_id++,f=>f.c.world.player.type=1,f=>f.p.reset(null),f=>f.p.destroy()]){const f=fixture();f.p.observe(f.op,f.c,f.b);change(f);assert.equal(f.p.casterPose(f.b),null);assert.equal(f.p.instances.length,0);assert.equal(f.sounds[0].pauses,1)}
});
test('sound toggle and volume apply; enabling never backfills missed events',()=>{
 const f=fixture({enabled:false});f.p.observe(f.op,f.c,f.b);f.tick(14);f.p.setSoundEnabled(true);f.tick(20);assert.equal(f.sounds.length,0);
 const g=fixture();g.p.setVolume(.4);g.p.observe(g.op,g.c,g.b);assert.equal(g.sounds[0].volume,.4);g.p.setVolume(2);assert.equal(g.sounds[0].volume,1);assert(!g.p.setVolume(NaN));g.p.setSoundEnabled(false);assert.equal(g.sounds[0].pauses,1);g.p.setSoundEnabled(true);assert.equal(g.sounds.length,1);g.tick(14);assert.equal(g.sounds.length,2);
});
test('late pending audio promise cannot resurrect after cleanup/reset',async()=>{
 const f=fixture({autoPlaying:false});f.p.observe(f.op,f.c,f.b);const late=f.sounds[0].onplaying;f.setTime(1500);f.p.retainActors([f.b]);assert.equal(f.p.soundStates.size,0);late();assert.equal(f.p.soundStates.size,0);
 const identity=fixture({autoPlaying:false});identity.p.observe(identity.op,identity.c,identity.b);const changed=identity.sounds[0].onplaying;identity.c.world.player.entity_id++;changed();assert.equal(identity.p.soundStates.size,0);
 let resolve;const g=fixture();g.p.audioFactory=()=>({pause(){this.stopped=true},play(){return new Promise(r=>resolve=r)}});g.p.observe(g.op,g.c,g.b);const sound=[...g.p.soundStates.keys()][0];g.p.reset(null);resolve();await Promise.resolve();await Promise.resolve();assert(sound.stopped);assert.equal(g.p.soundStates.size,0);
});
test('optional original asset pack is validated, not required for portable synthetic tests',{skip:!process.env.T1024_ORIGINAL_ASSETS},()=>{
 const filename=process.env.T1024_ORIGINAL_ASSETS;
 assert(fs.existsSync(filename));assert(Presentation.validPack(require(filename)));
});
