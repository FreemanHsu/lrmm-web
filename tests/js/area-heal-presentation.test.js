'use strict';
const assert=require('node:assert/strict');
const Presentation=require('../../web/area-heal-presentation.js');
const evidence=require('../../docs/evidence/t869-area-heal-visual-source/source.json');
const copy=x=>JSON.parse(JSON.stringify(x));
// Fixed original metadata, but only THREE INVENTED pixels per frame. These
// tests prove behavior/composition, never original pack pixels or Windows playback.
function syntheticPack(){return {
 schema_version:1,profile:'area-heal12-ef120-ef130-ef412-rgb565-v1',tick_ms:25,pixel_fields:['x','y','keep','rgb555'],source_sha256:copy(evidence.source_sha256),metadata:{synthetic:true},
 effects:['ef120','ef130','ef412'].map((resource,i)=>({resource,script:'spl'+(220+i),slot:0,trigger:1,active:1,pass:i===2?4:1,attach:2,direction:0,action:0,offset:[0,0],ticks_per_step:2,timer_calls_per_tick:i===2?2:1,completion_step:[29,37,30][i],completion_frame:0,successor_trigger:null,creation_sound:i===2?0:95,cleanup_rule:'target_completed_check',
  steps:evidence.effects[resource].ina.actions[0].steps.map(s=>({frame:s.layers[0].frame,flags:s.layers[0].flags,visible:true,events:[...s.events]})),
  frames:evidence.effects[resource].frames.map(({x,y,width,height})=>({x,y,width,height,pixels:[[0,0,30,1024],[1,0,0,0],[width-1,height-1,0,31]]}))})),
 sounds:[{id:95,file:'0095.wav',sha256:evidence.source_sha256['data/effect/0095.wav'],sample_rate:22050,sample_frames:49376,channels:2,sample_width:2,trigger:'effect_creation'}]
}}
function canvas(width=1000,height=900){
 const data=new Uint8ClampedArray(width*height*4).fill(255),writes=[];
 return {canvas:{width,height},data,writes,getImageData(x,y,w,h){
  assert(x>=0&&y>=0&&x+w<=width&&y+h<=height);const region={width:w,height:h,data:new Uint8ClampedArray(w*h*4)};
  for(let row=0;row<h;row++)region.data.set(data.subarray(((row+y)*width+x)*4,((row+y)*width+x+w)*4),row*w*4);return region;
 },putImageData(region,x,y){writes.push([x,y,region.width,region.height]);for(let row=0;row<region.height;row++)data.set(region.data.subarray(row*region.width*4,(row+1)*region.width*4),((row+y)*width+x)*4)}};
}
const target=b=>({kind:b.kind,id:b.id,generation:b.generation,resource:b.resource});
function binding(kind=3){return {kind,id:16,generation:kind===3?0:kind+1,resource:kind===3?0:269+kind,actor:{pos:{x:450,y:400}},ownerCell:{x:10,y:10},targetCell:{x:kind===3?10:kind===0?9:11,y:10},targetDirection:6,dead:false}}
const row=(b,raw_result=1)=>({kind:b.kind,id:b.id,raw_result,value:1968,target:target(b),hp_observed:true});
function operation(bindings,id='one',level=1){return {kind:'area_heal',skill:12,level,status:'confirmed',request_id:id,epoch:7,target:target(bindings[0]),mp_observed:true,area_observed:true,raw_result:1,results:bindings.map(b=>row(b))}}
function audioHarness(play=s=>s.onplaying()){
 const sounds=[];return {sounds,audioFactory:url=>{const s={url,plays:0,pauses:0,currentTime:1,play(){this.plays++;return play(this)},pause(){this.pauses++}};sounds.push(s);return s}};
}
function setup({pack=syntheticPack(),audio=audioHarness()}={}){
 let now=0;const context={world:{map:'113'},epoch:7,generation:3},bindings=[binding(3),binding(0),binding(1),binding(2)],p=new Presentation(pack,{now:()=>now,audioFactory:audio.audioFactory});p.reset(context);
 return {p,context,bindings,audio,time:t=>now=t,start:(id='one',op=operation(bindings,id),bs=bindings)=>p.observe(op,context,bs)};
}
const effect=(s,resource,index=0)=>s.p.instances[index]?.effects.find(e=>e.pack.resource===resource),camera={x:0,y:0};
function freeze(x){if(x&&typeof x==='object'){Object.freeze(x);Object.values(x).forEach(freeze)}return x}
let groups=0;async function test(name,run){await run();groups++;console.log('PASS '+name)}
(async()=>{
 await test('synthetic: fixed source pins, scripts, INA timing, full frame dimensions and pixels',()=>{
  assert(new Presentation(syntheticPack()).pack);
  const edits=[p=>p.profile='area-stun11lv1-ef150-ef161-ef411-rgb565-v1',p=>p.effects.reverse(),p=>p.effects[2].frames[5].width=512,p=>delete p.source_sha256['data/script/spl222.sct'],p=>p.source_sha256['data/sprite/ef130.an']='0'.repeat(64),p=>p.tick_ms=50,
   p=>p.effects[2].slot=2,p=>p.effects[2].timer_calls_per_tick=1,p=>p.effects[0].steps[1].frame=1,p=>p.effects[1].steps[0].flags=0,p=>p.effects[0].completion_step++,p=>p.effects[2].creation_sound=95,p=>p.effects[0].successor_trigger=2,p=>p.effects[1].script='spl222',
   p=>p.effects[0].frames[0].pixels.push([0,0,0,1]),p=>p.effects[0].frames[0].pixels[0][2]=31,p=>p.effects[0].frames[0].pixels[0][3]=32768,p=>p.sounds[0].file='../0095.wav'];
  for(const edit of edits){const pack=syntheticPack();edit(pack);assert.equal(new Presentation(pack).pack,null)}
 });
 await test('synthetic: strict current confirmed12/lv1–2, MP/95 total1, frozen identities and source guards',()=>{
  const edits=[o=>o.kind='area_stun',o=>o.skill=11,o=>o.level=3,o=>o.epoch++,o=>o.prior_session=true,o=>o.snapshot=true,...['http','history','snapshot'].map(v=>o=>o.source=v),o=>o.raw_result=14,
   ...['pending','rejected','unconfirmed','conflict'].map(v=>o=>o.status=v),o=>o.mp_observed=false,o=>o.area_observed=1,o=>o.results[0].raw_result=7,o=>o.results.push(o.results[0]),o=>o.results[0].id++,o=>delete o.results[0].target,o=>delete o.results[0].hp_observed,o=>o.results[0].value=-1,o=>o.results[0].target.extra=1,o=>o.target.generation=1,o=>delete o.target,o=>o.request_id='bad id'];
  for(const edit of edits){const s=setup(),op=operation(s.bindings);edit(op);s.p.setSoundEnabled(true);assert.equal(s.start('one',op),false);assert.equal(s.audio.sounds.length,0)}
  const s=setup();assert.equal(s.p.observe(operation(s.bindings),{...s.context},s.bindings),false);assert(s.start());assert.equal(s.start(),false);
 });
 await test('synthetic: four same-owner kind namespaces, row order, one center, four sounds and last direction',()=>{
  const s=setup();s.p.setSoundEnabled(true);const op=operation(s.bindings);op.results=[op.results[2],op.results[0],op.results[3],op.results[1]];assert(s.start('one',op));
  assert.deepEqual(s.p.instances.map(i=>i.target.kind),[1,3,2,0]);assert.equal(s.p.instances.flatMap(i=>i.effects).length,5);assert(effect(s,'ef412',1));assert.equal(s.p.pose().direction,7);
  assert.equal(s.audio.sounds.length,4);assert(s.audio.sounds.every(a=>a.url==='area-heal/0095.wav'&&a.plays===1));
  assert(s.start('two'));assert.equal(s.p.instances.length,8);assert.equal(s.audio.sounds.length,8);
 });
 await test('synthetic: empty, foreign, unobserved, resisted and unbound rows consumed without later replay',()=>{
  for(const make of [s=>[],s=>[row(s.bindings[0],14)],s=>[{...row(s.bindings[0]),hp_observed:false}],s=>[row({...s.bindings[1],generation:99})],s=>[{kind:3,id:17,raw_result:1,value:100,target:null,hp_observed:null}]]){
   const s=setup(),op=operation(s.bindings);op.results=make(s);s.p.setSoundEnabled(true);assert.equal(s.start('one',op),false);assert.equal(s.p.instances.length,0);assert.equal(s.p.pose(),null);assert.equal(s.audio.sounds.length,0);assert.equal(s.start(),false);
  }
  const s=setup();assert.equal(s.start('one',operation(s.bindings),[]),false);assert.equal(s.start(),false);
  const d=setup();assert.equal(d.start('one',operation(d.bindings),[...d.bindings,...d.bindings]),false);assert.equal(d.start(),false);
 });
 await test('synthetic: missing center and invalid binding skip only that row, not unrelated valid targets',()=>{
  for(const edit of [b=>b.id=1024,b=>b.resource=269,b=>b.generation=1,b=>delete b.actor,b=>b.ownerCell.x=256,b=>b.targetCell.y=-1,b=>b.targetDirection=8,b=>delete b.dead]){
   const s=setup(),op=operation(s.bindings);edit(s.bindings[0]);assert(s.start('one',op));assert.deepEqual(s.p.instances.map(i=>i.target.kind),[0,1,2]);assert(!s.p.instances.some(i=>i.effects.some(e=>e.pack.resource==='ef412')));
  }
  const s=setup(),op=operation(s.bindings);op.results=[row(s.bindings[1])];assert(s.start('one',op));assert.equal(effect(s,'ef412'),undefined);
 });
 await test('synthetic: actual two-level INA timing, center dual timer, completed frame0 then target cleanup, no successor',()=>{
  for(const level of [1,2]){
   const s=setup(),resource=level===1?'ef120':'ef130',lastTick=level===1?58:74;s.p.setSoundEnabled(true);s.start('one',operation(s.bindings,'one',level));
   for(let tick=0;tick<=lastTick+1;tick++){
    s.time(tick*25);s.p.targetCompletedCheck(s.bindings);s.p.targetCompletedCheck(s.bindings);
    if(tick<lastTick){const e=effect(s,resource);assert.equal(e.step,Math.floor(tick/2));assert.equal(e.pack.steps[e.step].frame,Math.floor(tick/4));assert.equal(e.completed,false)}
    if(tick<30){const c=effect(s,'ef412');assert.equal(c.step,tick);assert.equal(c.pack.steps[c.step].frame,tick<6?0:Math.floor((tick-1)/5))}
    if(tick===30){assert.equal(effect(s,'ef412').step,0);assert(effect(s,'ef412').completed);assert.equal(effect(s,'ef412').removed,false);const c=canvas();assert(s.p.draw(4,c,s.bindings[0],camera));assert.deepEqual(c.writes[0],[222,257,457,341])}
    if(tick===31)assert(effect(s,'ef412').removed);
    if(tick===lastTick){assert(effect(s,resource).completed);assert.equal(effect(s,resource).step,0);assert.equal(effect(s,resource).removed,false);const c=canvas();assert(s.p.draw(1,c,s.bindings[0],camera));const frame=s.p.pack.effects[level-1].frames[0];assert.deepEqual(c.writes[0],[450+frame.x,400+frame.y,frame.width,frame.height])}
   }
   assert.equal(s.p.instances.length,0);assert.equal(s.audio.sounds.length,4);
  }
 });
 await test('synthetic: drawing each pass is scoped to each actor; following movement never restarts time',()=>{
  const s=setup();s.start();const events=[];
  for(const b of s.bindings){const c=canvas();if(s.p.draw(4,c,b,camera))events.push('ground'+b.kind)}
  for(const b of s.bindings){events.push('body'+b.kind);const c=canvas();if(s.p.draw(1,c,b,camera))events.push('effect'+b.kind);assert.equal(c.writes.length,1)}
  assert.deepEqual(events,['ground3','body3','effect3','body0','effect0','body1','effect1','body2','effect2']);
  const a=canvas();s.p.draw(1,a,s.bindings[1],camera);s.bindings[1].actor.pos.x+=20;s.p.cancelPose();const b=canvas();s.p.draw(1,b,s.bindings[1],camera);assert.equal(b.writes[0][0]-a.writes[0][0],20);assert.equal(s.p.pose(),null);
  s.time(100);s.p.draw(1,canvas(),s.bindings[1],camera);assert.equal(effect(s,'ef120',1).step,2);assert.equal(s.p.draw(2,canvas(),s.bindings[0],camera),false);
 });
 await test('synthetic: removal/resource/generation/actor replacement retires only that kind and audio',()=>{
  for(const edit of [bs=>bs.splice(1,1),bs=>bs[1]={...bs[1],resource:999},bs=>bs[1]={...bs[1],generation:99},bs=>bs[1]={...bs[1],actor:{pos:{x:450,y:400}}}]){
   const s=setup();s.p.setSoundEnabled(true);s.start();const old=s.bindings[1];edit(s.bindings);s.p.targetCompletedCheck(s.bindings);
   assert.deepEqual(s.p.instances.map(i=>i.target.kind),[3,1,2]);assert(s.audio.sounds[1].pauses);assert.equal(s.audio.sounds[0].pauses,0);assert.equal(s.p.draw(1,canvas(),old,camera),false);
  }
  const s=setup();s.start();s.bindings[1].dead=true;s.bindings[1].actor.hp=0;s.p.retainTargets(s.bindings);assert.equal(s.p.instances.length,4);
 });
 await test('synthetic: all full frame bounds, overflow OR/word store, keep30, black writes, sparse skip, clipping and alpha',()=>{
  const s=setup();s.start();let frames=0;
  for(const source of s.p.pack.effects)for(let f=0;f<source.frames.length;f++){
   const frame=source.frames[f];s.p.instances[0].effects=[{pack:{...source,steps:[{frame:f,flags:32}]},step:0,completed:true,removed:false}];
   const c=canvas();assert(s.p.draw(source.pass,c,s.bindings[0],camera));assert.deepEqual(c.writes,[[450+frame.x,400+frame.y,frame.width,frame.height]]);
   const pos=((400+frame.y)*1000+450+frame.x)*4,word=i=>((c.data[i]>>3)<<11)|((c.data[i+1]>>2)<<5)|(c.data[i+2]>>3);
   assert.equal(word(pos),0x7df);assert.equal(word(pos+4),0);assert.equal(word(pos+8),0xffff);assert.equal(c.data[pos+3],255);frames++;
   for(const point of [{x:0,y:0},{x:1000,y:900},{x:1200,y:1300}]){s.bindings[0].actor.pos=point;s.p.draw(source.pass,canvas(),s.bindings[0],camera)}
   s.bindings[0].actor.pos={x:450,y:400};
  }
  assert.equal(frames,40);
 });
 await test('synthetic: context mutation/reset/destroy stop audio; history dedup survives same-context reset',()=>{
  for(const edit of [c=>c.epoch++,c=>c.generation++,c=>c.world={}]){const s=setup();s.p.setSoundEnabled(true);s.start();edit(s.context);assert.equal(s.p.pose(),null);assert.equal(s.p.instances.length,0);assert(s.audio.sounds.every(a=>a.pauses))}
  const s=setup();s.start();s.p.reset(null);s.p.reset(s.context);assert.equal(s.start(),false);assert.equal(s.p.instances.length,0);
  for(let i=0;i<255;i++)assert(s.start(String(i)));assert.equal(s.start('overflow'),false);s.p.reset({...s.context,generation:4});assert(s.p.observe(operation(s.bindings),s.p.context,s.bindings));s.p.destroy();s.p.reset(s.context);assert.equal(s.start('new'),false);
 });
 await test('synthetic: type2 reaches step20 and cannot borrow a same-length type3 atlas',()=>{
  const s=setup();s.context.world.player={type:2};assert(s.start());
  const steps=Array.from({length:21},(_,i)=>({tile:i,ms:i%2?25:50}));
  const clip={action:3,direction:3,duration_ms:800,steps};
  const atlas={character_type:2,clips:[clip]};
  s.time(750);
  assert.equal(s.p.casterPose(2,atlas).step,20);
  assert.equal(s.p.casterPose(3,{...atlas,character_type:3}),null);
  assert.equal(s.p.casterPose(2,{...atlas,character_type:3}),null);
  steps[20].ms=25;assert.equal(s.p.casterPose(2,atlas),null);steps[20].ms=50;
  s.time(799);assert.equal(s.p.casterPose(2,atlas).step,20);
  s.time(800);assert.equal(s.p.casterPose(2,atlas),null);
  assert.equal(s.p.instances.length,4);
 });
 await test('synthetic: finite750ms caster, no target pose or authority mutation, finite effects survive pose cancellation',()=>{
  const s=setup(),op=operation(s.bindings);s.context.world.player={hp:99,mp:20};s.context.world.active_skills=[];freeze(op);freeze(s.bindings);freeze(s.context);const before=copy({op,bindings:s.bindings,world:s.context.world});s.start('one',op);let time=0;
  for(let step=0;step<20;step++){s.time(time);assert.equal(s.p.pose().step,step);assert.equal(s.p.pose().direction,3);time+=step%2?25:50}
  s.time(750);assert.equal(s.p.pose(),null);s.p.cancelPose();s.time(850);s.p.targetCompletedCheck(s.bindings);assert(effect(s,'ef120'));assert.deepEqual(copy({op,bindings:s.bindings,world:s.context.world}),before);
 });
 await test('synthetic: late draws cannot chain or replay sounds and clock rewind does not rewind steps',()=>{
  const s=setup();s.p.setSoundEnabled(true);s.start();s.time(10000);s.p.draw(1,canvas(),s.bindings[0],camera);assert.equal(effect(s,'ef120').step,0);assert(effect(s,'ef120').completed);s.p.targetCompletedCheck(s.bindings);assert.equal(s.audio.sounds.length,4);
  s.time(0);s.p.targetCompletedCheck(s.bindings);assert(effect(s,'ef120').completed);s.time(10025);s.p.targetCompletedCheck(s.bindings);assert.equal(s.p.instances.length,0);
 });
 await test('synthetic: audio pending expiry, late resolve/playing, replacement, reset, mute, reject and destroy',async()=>{
  for(const finish of ['expire','replace','reset','destroy']){
   const resolves=[],audio=audioHarness(()=>new Promise(resolve=>resolves.push(resolve))),s=setup({audio});s.p.setSoundEnabled(true);s.p.setVolume(.3);s.start();assert(audio.sounds.every(a=>a.volume===.3&&!a.loop));const late=audio.sounds[0].onplaying;
   if(finish==='expire'){s.time(1450);s.p.targetCompletedCheck(s.bindings)}
   if(finish==='replace'){s.bindings[0]={...s.bindings[0],actor:{pos:{x:450,y:400}}};s.p.retainTargets(s.bindings)}
   if(finish==='reset')s.p.reset(null);if(finish==='destroy')s.p.destroy();
   late();resolves[0]();await Promise.resolve();assert(!s.p.sounds.has(audio.sounds[0]));assert(audio.sounds[0].pauses);s.p.destroy();resolves.forEach(resolve=>resolve());await Promise.resolve();assert.equal(s.p.sounds.size,0);
  }
  const m=setup();m.start();m.p.setSoundEnabled(true);assert.equal(m.audio.sounds.length,0);m.start('two');m.p.setVolume(2);assert(m.audio.sounds.every(a=>a.volume===1));assert.equal(m.p.setVolume(NaN),false);m.p.setSoundEnabled(false);assert(m.audio.sounds.every(a=>a.pauses));m.p.setSoundEnabled(true);assert.equal(m.audio.sounds.length,4);
  const f=setup({audio:audioHarness(()=>Promise.reject(Error('blocked')))});f.p.setSoundEnabled(true);f.start();await Promise.resolve();await Promise.resolve();assert.equal(f.p.sounds.size,0);assert.equal(f.p.instances.length,4);
 });
 console.log(`INFO original pack not supplied; ${groups} synthetic behavior groups passed (not original resource or Windows acceptance)`);
})().catch(error=>{console.error(error);process.exitCode=1});
