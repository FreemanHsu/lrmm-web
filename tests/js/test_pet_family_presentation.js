'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const Presentation=require('../../web/pet-family-presentation.js');
const bytes=fs.readFileSync(path.join(__dirname,'../../docs/evidence/t920-pet15-21-presentation/source.json')),source=JSON.parse(bytes);
const clone=x=>JSON.parse(JSON.stringify(x));
const profiles={327:[38,15,3,16],341:[38,21,3,16],2035:[200,15,7,50],2034:[200,21,7,50]};
function pack(){
 const p={schema_version:1,profile:'pet15-21-levels3-7-original-v1',tick_ms:25,evidence_sha256:crypto.createHash('sha256').update(bytes).digest('hex'),source_sha256:clone(source.source_sha256),resources:{},families:{},actors:{},sounds:{}};
 for(const [key,e] of Object.entries(source.effects)){
  const a=e.ina.actions[0],format=e.format.replace('-','_');
  p.resources[key]={resource:key,format,action:a.id,ticks_per_step:2,completion_step:a.steps.length-1,
   steps:a.steps.map(s=>({frame:s.layers[0].frame,flags:s.layers[0].flags,visible:!!(s.layers[0].flags&32)})),
   // Only sparse pixels are synthetic. Anchors, dimensions and all steps are
   // committed original metadata; this test does not verify original artwork.
   frames:e.frames.map(f=>({x:f.x,y:f.y,width:f.width,height:f.height,pixels:f.width&&f.height?[format==='marked_rgb565'?[0,0,0,0x1234]:[0,0,0x9234]]:[]}))};
 }
 function slot(script,index=0){
  const r=source.scripts[script].slots[index],resource='ef'+String(r[11]).padStart(3,'0');
  return {resource,script,slot:index,trigger:r[1],active:r[0],attach:r[2],pass:r[8],motion:r[3],posture:r[4],direction:r[7],action:r[5],offset:[0,r[9]],ticks_per_step:r[6],completion_step:p.resources[resource].completion_step,creation_sound:r[10],successor_trigger:['spl012','spl016'].includes(script)&&index===0?2:null};
 }
 for(const [skill,level,script,extras] of [[15,3,'spl012',[]],[15,7,'spl016',[]],[21,3,'spl072',['spl203','spl204','spl205']],[21,7,'spl076',['spl200','spl201','spl202']]]){
  p.families[skill+':'+level]={skill,level,base:slot(script),successor:skill===15?slot(script,1):null,random_extras:extras.map(s=>slot(s)),resisted_extra:slot('etcspl007')};
 }
 for(const [key,a] of Object.entries(source.actors))p.actors[key]={resource:Number(key),sprite:a.sprite,layer:a.layer,action:3,ticks_per_step:2,step_count:a.action3.steps.length,sound_events:a.action3.steps.flatMap((s,i)=>s.events[0]===-1?[]:[{step:i,id:s.events[0]}]),direction_frames:clone(a.resolved)};
 for(const [id,s] of Object.entries(source.sounds)){const file=id.padStart(4,'0')+'.wav';p.sounds[id]={id:Number(id),file,sha256:p.source_sha256['data/effect/'+file],sample_rate:s.rate,channels:s.channels,sample_width:s.width,sample_frames:s.frames}}
 return p;
}
function fixture(resource=327,{enabled=true,autoPlaying=true,variant=0,pickVariant}={}){
 let time=0,picks=0;const sounds=[];
 const p=new Presentation(pack(),{now:()=>time,soundEnabled:enabled,pickVariant:()=>{picks++;return pickVariant?pickVariant():variant},audioFactory:url=>{
  const s={url,plays:0,pauses:0,currentTime:7,play(){this.plays++;if(autoPlaying)this.onplaying();},pause(){this.pauses++}};sounds.push(s);return s;
 }});
 const [petLevel,skill,level,cost]=profiles[resource];
 const c={world:{map:'003',hp:50,mp:90},epoch:7,generation:3};p.reset(c);
 const b={caster:{slot:0,generation:1,resource,level:petLevel},target:{key:'4:3',resource:419,entry_generation:2},casterActor:{pos:{x:640,y:16},action:0,hp:50,mp:90},targetActor:{pos:{x:704,y:16},action:0,hp:99},logicTick:10,mapWidth:256,mapHeight:256,casterAction:0,targetAction:0,casterDead:false,targetDead:false};
 const op={kind:'pet_target',request_id:'req1',skill,level,caster:clone(b.caster),target:{kind:4,id:3,generation:2,resource:419},expected:{mp:90,cost},status:'confirmed',mp_observed:true,result_observed:true,raw_result:1,epoch:7,started_ms:0,cooldown_until:5000};
 const tick=(n=1)=>{for(let j=0;j<n;j++){b.logicTick++;time+=25;p.step25ms([b])}};
 return {p,c,b,op,sounds,tick,setTime:n=>time=n,picks:()=>picks};
}
function canvas(){
 const calls=[];return {calls,canvas:{width:1000,height:500},getImageData(x,y,width,height){calls.push({x,y,width,height});const data=new Uint8ClampedArray(width*height*4);data.fill(33);return {width,height,data}},putImageData(region){calls[calls.length-1].pixels=Array.from(region.data.slice(0,8))}};
}
const draw=f=>{const ctx=canvas();f.p.drawTargetAfterBody(ctx,f.b,{x:0,y:-250});return ctx.calls};
const resisted=f=>{f.op.raw_result=14;f.op.status='resisted';return f};
const resources=f=>f.p.instances[0]?.effects.map(e=>e.spec.resource);
const soundIDs=f=>f.sounds.map(s=>Number(s.url.slice(-8,-4)));

test('growth preserves the original 15/21 layers but requires exact current level, rank and cost',()=>{
 for(const resource of [327,341])for(const level of [39,44,45,59]){
  const f=fixture(resource);
  f.b.caster.level=f.op.caster.level=level;
  if(level>=45){
   assert.equal(f.p.observe(f.op,f.c,f.b),false);
   f.op.level=4;assert.equal(f.p.observe(f.op,f.c,f.b),false);
   f.op.expected.cost=23;
  }
  assert(f.p.observe(f.op,f.c,f.b));
  assert.deepEqual(resources(f),resource===327?['ef160']:['ef070','ef071']);
  f.b.caster.level++;f.p.retainActors([f.b]);assert.equal(f.p.instances.length,0);
 }
});

test('remote 9A is silent and shares only verified assets, never an owner operation',()=>{
 for(const resource of [327,341]){
  const f=fixture(resource);
  f.b.caster.level=47;
  const event={level:4,skill:resource===327?15:21,raw_result:1};
  for(const patch of [{raw_result:0},{raw_result:'14'},{raw_result:2},{level:3},{skill:20}]){
   assert.equal(f.p.spectator({...event,...patch},f.c,f.b),null);
  }
  assert.equal(f.p.spectator(event,f.c,{...f.b,targetDead:true}),null);
  const visual=f.p.spectator(event,f.c,f.b);
  assert.equal(visual.pack,f.p.pack);
  assert.equal(visual.seen.size,0);
  assert.equal(visual.instances.length,1);
  assert.equal(visual.instances[0].requestId,null);
  assert.equal(visual.casterPose(f.b).action,3);
  assert.equal(visual.observe(f.op,f.c,f.b),false);
  visual.setSoundEnabled(true);
  let soundAttempts=0;
  visual.audioFactory=()=>{soundAttempts++};
  for(let j=0;j<35;j++){f.b.logicTick++;visual.step25ms([f.b])}
  assert.equal(visual.soundStates.size,0);
  assert.equal(soundAttempts,0);
  assert.equal(visual.casterPose(f.b),null);
  assert.equal(visual.instances[0].effects.length,2);
  assert.equal(f.p.instances.length,0);
  assert.equal(f.p.seen.size,0);
  assert.equal(f.sounds.length,0);
  assert.equal(visual.retainActors([{...f.b,casterActor:{...f.b.casterActor}}]),false);
  assert.equal(visual.instances.length,0);
 }
});

test('9A result 14 draws the original empty lead-in and resistance layer without an owner receipt',()=>{
 for(const resource of [327,341])for(const level of [42,47]){
  const f=fixture(resource);
  f.b.caster.level=level;
  const event=Object.freeze({skill:resource===327?15:21,level:level===42?3:4,raw_result:14});
  const p=f.p.spectator(event,f.c,f.b);
  assert.ok(p);
  const i=p.instances[0],ids=resources({p});
  assert.equal(i.allowSuccessor,false);
  assert.equal(i.requestId,null);
  if(resource===327)assert.deepEqual(ids,['ef160','ef308']);
  else{
   assert.equal(ids.length,3);
   assert.equal(ids[0],'ef070');assert.match(ids[1],/^ef07[123]$/);assert.equal(ids[2],'ef308');
  }
  let sounds=0;
  p.setSoundEnabled(true);p.audioFactory=()=>{sounds++};
  const advance=()=>{f.b.logicTick++;p.step25ms([f.b])};
  for(let j=0;j<33;j++)advance();
  assert.equal(i.tick,33);
  assert.equal(draw({p,b:f.b}).length,1);
  advance();
  assert.equal(draw({p,b:f.b}).at(-1).x,675);
  assert.equal(i.successorCreated,false);
  for(let j=0;j<64;j++)advance();
  assert.equal(i.successorCreated,false);
  assert.equal(p.instances.length,0);
  assert.equal(p.seen.size+f.p.seen.size+sounds+f.sounds.length+f.p.instances.length,0);
  const next=f.p.spectator({...event,raw_result:1},f.c,f.b);
  assert.equal(next.instances[0].allowSuccessor,resource===327);
 }
});

test('strict source pins, original resource metadata, family slots, actor frames and sound formats',()=>{
 assert.equal(Object.keys(source.source_sha256).length,53);assert(Presentation.validPack(pack()));
 const changes=[p=>p.profile='pet20lv2-ef090-ef091-v1',p=>p.evidence_sha256='0'.repeat(64),p=>p.source_sha256.extra='x',p=>p.source_sha256['MixMaster.exe']='0'.repeat(64),
  p=>p.resources.ef160.completion_step++,p=>p.resources.ef161.action=0,p=>p.resources.ef071.steps[0].visible=true,p=>p.resources.ef171.frames[0].x++,p=>p.resources.ef308.frames[0].pixels=[[0,0,1]],
  p=>p.resources.ef160.frames[0].pixels=[[0,0,31,0]],p=>p.resources.ef160.frames[0].pixels=[[0,0,0,0x8000]],p=>p.resources.ef308.frames[1].pixels=[[0,0,0x10000]],
  p=>p.resources.ef160.frames[0].pixels=[[1,0,0,1],[0,0,0,1]],p=>p.resources.ef160.extra=1,p=>delete p.resources.ef160.steps[0],
  p=>p.families['15:3'].base.successor_trigger=null,p=>p.families['15:7'].successor.active=0,p=>p.families['21:7'].random_extras[0].script='spl206',
  p=>p.families['21:3'].base.creation_sound=97,p=>p.families['15:7']=p.families['15:3'],p=>p.families['21:3'].random_extras.reverse(),
  p=>p.actors[327].direction_frames[0][0][1]=1,p=>p.actors[341].layer=1,p=>p.actors[327].sound_events[0].step=5,p=>p.sounds[98].channels=1,p=>p.sounds[93].sample_frames++];
 for(const change of changes){const p=pack();change(p);assert.equal(Presentation.validPack(p),false)}
 const bad=new Presentation(null);assert(bad.limitations.includes('invalid_asset_pack'));assert(Object.isFrozen(bad.limitations));assert.throws(()=>bad.limitations=[]);
});
test('four exact families x zero, confirmed1 and resisted14; no borrowed skill20 effects',()=>{
 for(const resource of [327,341,2035,2034])for(const result of [0,1,14]){
  const f=fixture(resource);f.op.raw_result=result;f.op.status=result===0?'failed':result===1?'confirmed':'resisted';
  assert.equal(f.p.observe(f.op,f.c,f.b),result!==0);
  if(result===0){assert.equal(f.p.instances.length,0);assert.equal(f.sounds.length,0);assert.equal(f.p.casterPose(f.b),null);assert.equal(f.picks(),0);continue}
  const expected={327:['ef160'],2035:['ef170'],341:['ef070','ef071'],2034:['ef080','ef061']}[resource];
  assert.deepEqual(resources(f),[...expected,...(result===14?['ef308']:[])]);
  assert.deepEqual(soundIDs(f),f.op.skill===15?[92]:[98,98]);assert(f.p.casterPose(f.b));
 }
});
test('unsupported, mixed levels, nonlive or unconfirmed receipts cannot create pose, audio or particles',()=>{
 const changes=[o=>o.status='pending',o=>o.status='unconfirmed',o=>o.status='rejected',o=>o.raw_result=14,o=>o.mp_observed=false,o=>o.result_observed=false,o=>o.expected.cost++,o=>o.expected.mp=0,
  o=>o.skill=20,o=>o.level=2,o=>o.level=o.level===3?7:3,o=>o.epoch=6,o=>o.caster.level--,o=>o.caster.resource=269,o=>o.target.id=1024,
  o=>o.prior_session=true,o=>o.snapshot=true,o=>o.history=true,...['http','history','snapshot','prior_session'].map(v=>o=>o.source=v)];
 for(const resource of [327,341,2035,2034])for(const change of changes){
  const f=fixture(resource);change(f.op);assert.equal(f.p.observe(f.op,f.c,f.b),false);assert.equal(f.p.instances.length,0);assert.equal(f.sounds.length,0);assert.equal(f.p.casterPose(f.b),null);assert.equal(f.picks(),0);
 }
 const f=fixture();assert.equal(f.p.observe(f.op,{...f.c},f.b),false);
});
test('15 base completion creates successor once at34/50tick, then22/30 hidden ticks and156tick duration',()=>{
 for(const [resource,baseTicks,hiddenTicks,total] of [[327,34,22,190],[2035,50,30,206]]){
  const f=fixture(resource);f.p.observe(f.op,f.c,f.b);const i=f.p.instances[0],base=i.effects[0];
  f.tick(baseTicks-1);assert.equal(i.effects.length,1);assert(!soundIDs(f).includes(93));f.tick();
  const successor=i.effects[1];assert(base.completed);assert.equal(base.step,0);assert(!base.removed);assert.equal(successor.createdTick,baseTicks);assert.equal(successor.step,0);
  assert.equal(soundIDs(f).filter(id=>id===93).length,1);assert.equal(draw(f).length,1); // completed base at step0
  f.tick();assert(base.removed);assert.equal(draw(f).length,0);
  f.tick(hiddenTicks-2);assert.equal(draw(f).length,0);f.tick();assert.equal(draw(f).length,1);
  f.tick(total-baseTicks-hiddenTicks-1);assert(!successor.completed);f.tick();assert(successor.completed);assert.equal(successor.step,0);assert(!successor.removed);
  assert.equal(i.tick,total);f.tick();assert.equal(f.p.instances.length,0);assert.equal(soundIDs(f).filter(id=>id===93).length,1);assert.equal(f.picks(),0);
 }
});
test('15 resisted14 never creates successor; completed destruction or missing/replaced source cannot create93',()=>{
 for(const resource of [327,2035]){
  const f=resisted(fixture(resource));f.p.observe(f.op,f.c,f.b);f.tick(210);assert.equal(f.p.instances.length,0);assert(!soundIDs(f).includes(93));
  for(const change of [f=>f.p.retainActors([]),f=>{f.b.caster.generation++;f.p.retainActors([f.b])},f=>{f.b.targetActor=clone(f.b.targetActor);f.p.retainActors([f.b])},f=>f.p.reset(null)]){
   const d=fixture(resource);d.p.observe(d.op,d.c,d.b);d.tick(resource===327?33:49);change(d);d.tick(210);assert.equal(d.p.instances.length,0);assert(!soundIDs(d).includes(93));
  }
 }
 // Result gating is per-instance and never modifies the shared family package.
 const f=fixture();const before=clone(f.p.pack.families);resisted(f);f.p.observe(f.op,f.c,f.b);
 f.op.request_id='success';f.op.raw_result=1;f.op.status='confirmed';f.p.observe(f.op,f.c,f.b);f.tick(34);
 assert.deepEqual(f.p.instances.map(i=>i.effects.map(e=>e.spec.resource)),[['ef160','ef308'],['ef160','ef161']]);assert.deepEqual(f.p.pack.families,before);
});
test('21 each of six extras draws only at40tick, requests98 twice at creation and freezes random once',()=>{
 for(const resource of [341,2034])for(const variant of [0,1,2]){
  const f=fixture(resource,{variant});f.p.observe(f.op,f.c,f.b);const expected=resource===341?['ef071','ef072','ef073']:['ef061','ef062','ef063'];
  assert.equal(resources(f)[1],expected[variant]);assert.equal(f.picks(),1);assert.deepEqual(soundIDs(f),[98,98]);assert.equal(draw(f).length,1);
  for(let n=0;n<3;n++){f.p.observe(clone(f.op),f.c,f.b);draw(f);f.p.casterPose(f.b)}
  f.tick(39);assert.equal(draw(f).length,1);f.tick();assert.equal(draw(f).length,2);assert.equal(f.picks(),1);assert.equal(f.sounds.length,2);
  const i=f.p.instances[0];f.tick(54);assert(i.effects[1].completed);assert.equal(i.effects[1].step,0);f.tick();assert(i.effects[1].removed);
  if(resource===2034){assert.equal(f.p.instances.length,1);f.tick(7);assert(i.effects[0].completed);f.tick()}
  assert.equal(f.p.instances.length,0);f.p.reset(f.c);assert.equal(f.p.observe(f.op,f.c,f.b),false);assert.equal(f.picks(),1);
 }
});
test('invalid/throwing variant consumes ID without effects or reroll, and missing bindings do not draw random',()=>{
 for(const variant of [-1,3,1.1,NaN,undefined,null,'1',true]){
  const f=fixture(341,{pickVariant:()=>variant});assert.equal(f.p.observe(f.op,f.c,f.b),false);f.p.pickVariant=()=>1;assert.equal(f.p.observe(f.op,f.c,f.b),false);assert.equal(f.picks(),1);assert.equal(f.p.instances.length,0);assert.equal(f.sounds.length,0);
 }
 const thrown=fixture(2034,{pickVariant:()=>{throw Error('rng')}});assert.equal(thrown.p.observe(thrown.op,thrown.c,thrown.b),false);assert.equal(thrown.p.observe(thrown.op,thrown.c,thrown.b),false);assert.equal(thrown.picks(),1);
 const missing=fixture(341);assert.equal(missing.p.observe(missing.op,missing.c,null),false);assert.equal(missing.p.observe(missing.op,missing.c,missing.b),false);assert.equal(missing.picks(),0);
});
test('resisted308 preserves17 empty steps and RGB555 low15 color, ordered after random layer',()=>{
 const f=resisted(fixture(2034));f.p.observe(f.op,f.c,f.b);const i=f.p.instances[0];assert.deepEqual(resources(f),['ef080','ef061','ef308']);
 assert.equal(draw(f).length,1);f.tick(33);assert.equal(draw(f).length,1);f.tick();let calls=draw(f);assert.equal(calls.length,2);
 assert.equal(calls[1].x,675);assert.deepEqual(calls[1].pixels,[32,139,164,255,33,33,33,33]);f.tick(6);calls=draw(f);assert.equal(calls.length,3);
 assert.equal(calls[1].x,704+i.effects[1].resource.frames[0].x);assert.equal(calls[2].x,675);
 const tick=i.tick;f.b.targetActor.pos.x+=10;assert.equal(draw(f)[2].x,685);assert.equal(i.tick,tick);
 f.tick(17);assert(!i.effects[2].completed);f.tick();assert(i.effects[2].completed);assert.equal(i.effects[2].step,0);assert(!i.effects[2].removed);f.tick();assert(i.effects[2].removed);
});
test('four original action3 lengths,327 departure step6 gives sound189 at14tick, no other actor sounds',()=>{
 for(const [resource,total] of [[327,20],[341,24],[2035,34],[2034,40]]){
  const f=fixture(resource);f.p.observe(f.op,f.c,f.b);assert.deepEqual(f.p.casterPose(f.b),{action:3,direction:2,step:0,pet_family_skill:true});
  let previous=f.sounds.length;const observed=[];
  for(let t=1;t<=total;t++){f.tick();const pose=f.p.casterPose(f.b);assert.equal(pose?.step,t===total?undefined:Math.floor(t/2));if(f.sounds.length>previous){observed.push([t,soundIDs(f).at(-1)]);previous=f.sounds.length}}
  assert.deepEqual(observed,resource===327?[[14,189]]:[]);assert.equal(f.p.casterPose(f.b),null);
 }
});
test('logicTick advances one actual phase; render and wall time never backfill animation or successor',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);f.setTime(100000);
 for(let i=0;i<3;i++){draw(f);f.p.casterPose(f.b);f.p.step25ms([f.b])}assert.equal(f.p.instances[0].tick,0);assert(!soundIDs(f).includes(93));
 f.b.logicTick=999;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,1);f.b.logicTick=998;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,1);f.b.logicTick=1000;f.p.step25ms([f.b]);assert.equal(f.p.instances[0].tick,2);
});
test('binding mismatches consume ID and generations, actor references, map changes or ambiguous bindings clear lifecycle',()=>{
 for(const change of [b=>b.caster.generation++,b=>b.caster.slot++,b=>b.target.entry_generation++,b=>b.target.resource++,b=>b.target.key='4:4',b=>b.casterActor.pos.x=NaN]){
  const f=fixture(),bad={...f.b,caster:clone(f.b.caster),target:clone(f.b.target),casterActor:clone(f.b.casterActor)};change(bad);assert.equal(f.p.observe(f.op,f.c,bad),false);assert.equal(f.p.observe(f.op,f.c,f.b),false);
 }
 for(const change of [b=>b.casterActor=clone(b.casterActor),b=>b.targetActor=clone(b.targetActor),b=>b.caster.generation++,b=>b.caster.level++,b=>b.caster.resource=341,b=>b.target.entry_generation++,b=>b.target.resource++,b=>b.mapWidth--]){
  const f=fixture();f.p.observe(f.op,f.c,f.b);change(f.b);f.p.retainActors([f.b]);assert.equal(f.p.instances.length,0);assert.equal(f.sounds[0].pauses,1);
 }
 const f=fixture();f.p.observe(f.op,f.c,f.b);f.p.retainActors([f.b,f.b]);assert.equal(f.p.instances.length,0);
 for(const change of [f=>f.c.world.map='004',f=>f.c.generation++,f=>f.c.epoch++,f=>f.p.reset(null),f=>f.p.destroy()]){const f=fixture();f.p.observe(f.op,f.c,f.b);change(f);assert.equal(f.p.casterPose(f.b),null);assert.equal(f.p.instances.length,0);assert.equal(f.sounds[0].pauses,1)}
});
test('bounded256 IDs/instances, dedup99/9A and same-context reset, new context releases limit',()=>{
 const f=fixture(2034);assert(f.p.observe(f.op,f.c,f.b));assert.equal(f.p.observe({...f.op},f.c,f.b),false);assert.equal(f.sounds.length,2);
 for(let i=1;i<256;i++)assert(f.p.observe({...f.op,request_id:'r'+i},f.c,f.b));
 assert.equal(f.p.instances.length,256);assert.equal(f.p.soundStates.size,512);assert.equal(f.p.seen.size,256);assert.equal(f.p.observe({...f.op,request_id:'full'},f.c,f.b),false);
 f.p.reset(f.c);assert.equal(f.p.soundStates.size,0);assert.equal(f.p.observe(f.op,f.c,f.b),false);f.p.reset(null);f.p.reset(f.c);assert.equal(f.p.observe(f.op,f.c,f.b),false);
 const next={...f.c,generation:4};f.p.reset(next);assert.equal(f.p.seen.size,0);assert(f.p.observe(f.op,next,f.b));
});
test('caster nonidle/death cancels pose and action audio permanently; target death and45 preserve finite15 particles',()=>{
 for(const change of [b=>b.casterAction=2,b=>b.casterDead=true]){
  const f=fixture();f.p.observe(f.op,f.c,f.b);f.tick(14);assert.deepEqual(soundIDs(f),[92,189]);change(f.b);f.p.retainActors([f.b]);assert.equal(f.p.casterPose(f.b),null);assert.equal(f.sounds[1].pauses,1);assert.equal(f.sounds[0].pauses,0);
  f.b.casterAction=0;f.b.casterDead=false;f.tick(20);assert.equal(f.p.casterPose(f.b),null);assert.deepEqual(soundIDs(f),[92,189,93]);
 }
 for(const early of [true,false]){
  const f=fixture();if(early)f.b.casterDead=true;f.p.observe(f.op,f.c,f.b);f.b.targetDead=true;f.b.targetAction=5;f.b.targetActor.action=5;
  f.b.targetActor.pet_skill_observations={active_skills:[],ended_skills:[15]}; //45 is authoritative; no presentation cancel API.
  f.tick(56);assert(draw(f).length>0);assert.equal(f.b.targetActor.action,5);assert(soundIDs(f).includes(93));if(early)assert(!soundIDs(f).includes(189));f.tick(135);assert.equal(f.p.instances.length,0);
 }
});
test('multiple pets keep independent timelines, a new cast supersedes only same-caster pose',()=>{
 const f=fixture(),b2={...f.b,caster:{...f.b.caster,slot:1,resource:341},casterActor:clone(f.b.casterActor)};
 f.p.observe(f.op,f.c,f.b);assert(f.p.observe({...f.op,skill:21,request_id:'two',caster:clone(b2.caster)},f.c,b2));assert.equal(f.p.instances.length,2);
 f.b.logicTick++;b2.logicTick++;f.p.step25ms([f.b,b2]);assert.deepEqual(f.p.instances.map(i=>i.tick),[1,1]);
 assert(f.p.observe({...f.op,request_id:'three'},f.c,f.b));assert(f.p.instances[0].poseCancelled);assert(!f.p.instances[1].poseCancelled);assert(!f.p.instances[2].poseCancelled);
 f.p.retainActors([b2]);assert.equal(f.p.instances.length,1);assert.equal(f.p.instances[0].actors.caster.slot,1);
});
test('audio defaults, volume/mute, natural finish, and per-effect late-loading expiry',()=>{
 assert.equal(new Presentation(pack()).soundEnabled,false);
 const f=fixture(327,{enabled:false});f.p.observe(f.op,f.c,f.b);assert.equal(f.sounds.length,0);f.p.setSoundEnabled(true);assert.equal(f.sounds.length,0);f.p.setVolume(.4);f.tick(14);assert.equal(f.sounds.length,1);assert.equal(f.sounds[0].volume,.4);f.p.setVolume(2);assert.equal(f.sounds[0].volume,1);assert.equal(f.p.setVolume(NaN),false);f.p.setSoundEnabled(false);assert.equal(f.sounds[0].pauses,1);assert.equal(f.p.soundStates.size,0);
 const pending=fixture(327,{autoPlaying:false});pending.p.observe(pending.op,pending.c,pending.b);const callback=pending.sounds[0].onplaying;pending.setTime(850);callback();assert.equal(pending.sounds[0].pauses,1);assert.equal(pending.p.soundStates.size,0);
 const successor=fixture(2035,{autoPlaying:false});successor.p.observe(successor.op,successor.c,successor.b);successor.tick(50);assert.deepEqual(soundIDs(successor),[92,93]);assert.equal(successor.sounds[0].pauses,1);assert.equal(successor.sounds[1].pauses,0);successor.sounds[1].onplaying();successor.tick(157);assert.equal(successor.sounds[1].pauses,0);successor.p.retainActors([]);assert.equal(successor.sounds[1].pauses,1);
 const pending2=fixture(327,{autoPlaying:false});pending2.p.observe(pending2.op,pending2.c,pending2.b);pending2.tick(14);const action=pending2.sounds[1],late=action.onplaying;pending2.b.casterAction=2;pending2.p.retainActors([pending2.b]);late();assert(action.pauses>=1);pending2.p.destroy();assert.equal(pending2.p.soundStates.size,0);
 const ended=fixture();ended.p.observe(ended.op,ended.c,ended.b);ended.sounds[0].onended();assert.equal(ended.p.soundStates.size,0);assert.equal(ended.sounds[0].pauses,0);
});
test('audio play rejection, factory failure and late promises after reset remain contained',async()=>{
 for(const fail of [false,true]){
  let resolve,reject;const f=fixture();f.p.audioFactory=()=>({play(){return new Promise((r,j)=>{resolve=r;reject=j})},pause(){},currentTime:0});f.p.observe(f.op,f.c,f.b);f.p.reset(null);if(fail)reject(Error('blocked'));else resolve();await Promise.resolve();await Promise.resolve();assert.equal(f.p.soundStates.size,0);
 }
 const f=fixture(341);f.p.audioFactory=()=>{throw Error('unavailable')};assert(f.p.observe(f.op,f.c,f.b));assert.equal(f.p.soundStates.size,0);assert.equal(f.p.instances.length,1);
});
test('operation, family package, world, coordinates, HPMP and authority actions remain unchanged',()=>{
 const freeze=x=>{if(x&&typeof x==='object'){Object.freeze(x);Object.values(x).forEach(freeze)}return x};
 for(const resource of [327,341,2035,2034]){
  const f=fixture(resource);const before=clone({op:f.op,world:f.c.world,caster:f.b.casterActor,target:f.b.targetActor,identity:[f.b.caster,f.b.target],pack:f.p.pack});
  [f.op,f.c.world,f.b.casterActor,f.b.targetActor,f.b.caster,f.b.target,f.p.pack].forEach(freeze);
  f.p.observe(f.op,f.c,f.b);draw(f);f.tick(210);f.p.destroy();assert.deepEqual({op:f.op,world:f.c.world,caster:f.b.casterActor,target:f.b.targetActor,identity:[f.b.caster,f.b.target],pack:f.p.pack},before);
 }
});
