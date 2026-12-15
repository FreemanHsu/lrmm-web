'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const Presentation=require('../../web/area-stun-presentation.js');
const evidence=require('../../docs/evidence/t779-area-stun-presentation-source.json'),copy=x=>JSON.parse(JSON.stringify(x));
// Original metadata/timing, deliberately invented sparse pixels. These tests
// establish lifecycle/guards, NOT original-resource rendering or playback.
function syntheticPack(){return {
 schema_version:1,profile:'area-stun11lv1-ef150-ef161-ef411-rgb565-v1',tick_ms:25,pixel_fields:['x','y','keep','rgb555'],source_sha256:copy(evidence.sources),metadata:{synthetic:true},
 effects:['ef150','ef161','ef411'].map((resource,i)=>({resource,script:i===2?'spl211':'spl210',slot:i===1?1:0,trigger:i===1?2:1,active:1,pass:i===2?4:1,attach:2,direction:0,action:i===1?1:0,offset:[0,0],ticks_per_step:2,timer_calls_per_tick:i===2?2:1,completion_step:[17,78,40][i],completion_frame:0,successor_trigger:i===0?2:null,creation_sound:i===2?0:92+i,cleanup_rule:'target_completed_check',
  steps:evidence.effects[resource].steps.map(s=>({...s,visible:(s.flags&240)>16,events:[-1,-1,-1,-1,-1]})),
  frames:evidence.effects[resource].an_headers.map(({x,y,width,height})=>({x,y,width,height,pixels:[[0,0,30,1024],[width-1,height-1,0,31]]}))})),
 sounds:[92,93].map((id,i)=>({id,file:`00${id}.wav`,sha256:evidence.sources[`data/effect/00${id}.wav`],sample_rate:22050,sample_frames:[15126,19784][i],channels:2,sample_width:2,trigger:'effect_creation'}))
}}
function canvas(width=1000,height=900){
 const data=new Uint8ClampedArray(width*height*4).fill(255),writes=[];
 return {canvas:{width,height},data,writes,getImageData(x,y,w,h){
  assert(x>=0&&y>=0&&x+w<=width&&y+h<=height);const region={width:w,height:h,data:new Uint8ClampedArray(w*h*4)};
  for(let row=0;row<h;row++)region.data.set(data.subarray(((row+y)*width+x)*4,((row+y)*width+x+w)*4),row*w*4);return region;
 },putImageData(region,x,y){writes.push([x,y,region.width,region.height]);for(let row=0;row<region.height;row++)data.set(region.data.subarray(row*region.width*4,(row+1)*region.width*4),((row+y)*width+x)*4)}};
}
const target=b=>({key:b.key,resource:b.resource,entry_generation:b.entry_generation});
function binding(id=16){return {key:'4:'+id,resource:373,entry_generation:id,actor:{pos:{x:450,y:400}},ownerCell:{x:10,y:10},targetCell:{x:id===16?9:11,y:10},targetDirection:6,dead:false}}
const row=(b,raw_result=1)=>({kind:4,id:Number(b.key.slice(2)),raw_result,target:target(b)});
function operation(bindings,id='one'){return {kind:'area_stun',skill:11,level:1,status:'confirmed',request_id:id,epoch:7,target:target(bindings[0]),mp_observed:true,area_observed:true,raw_result:1,results:bindings.map(b=>row(b))}}
function audioHarness(play=s=>s.onplaying()){
 const sounds=[];return {sounds,audioFactory:url=>{const s={url,plays:0,pauses:0,currentTime:1,play(){this.plays++;return play(this)},pause(){this.pauses++}};sounds.push(s);return s}};
}
function setup({pack=syntheticPack(),audio=audioHarness(),petArt}={}){
 let now=0;const context={world:{map:'112'},epoch:7,generation:3},bindings=[binding(),binding(17)],p=new Presentation(pack,{now:()=>now,audioFactory:audio.audioFactory,petArt});p.reset(context);
 return {p,context,bindings,audio,time:t=>now=t,start:(id='one',op=operation(bindings,id),bs=bindings)=>p.observe(op,context,bs)};
}
const effect=(s,resource,index=0)=>s.p.instances[index]?.effects.find(e=>e.pack.resource===resource),camera={x:0,y:0};
let groups=0;async function test(name,run){await run();groups++;console.log('PASS '+name)}
(async()=>{
 await test('synthetic: every template uses its own validated action 3 timeline',()=>{
  for(const type of [0,1,2,3]){
   const s=setup();s.context.world.player={type};assert(s.start());
   const direction=s.p.casterPose().direction,end=type<2?750:800,last=type<2?19:20;
   const steps=Array.from({length:last+1},(_,i)=>({tile:i,ms:i%2?25:50}));
   const atlas={character_type:type,clips:[{action:3,direction,duration_ms:end,steps}]};
   s.time(end-25);
   assert.equal(s.p.casterPose(type,atlas).step,last);
   assert.equal(s.p.casterPose(type,{...atlas,character_type:type^1}),null);
   assert.equal(s.p.casterPose(type^1,{...atlas,character_type:type^1}),null);
   steps[0].ms=25;assert.equal(s.p.casterPose(type,atlas),null);steps[0].ms=50;
   s.time(end);
   assert.equal(s.p.casterPose(type,atlas),null);
  }
 });
 await test('synthetic: strict fixed pack sources, full dimensions, scripts, timings and sparse pixels',()=>{
  assert(new Presentation(syntheticPack()).pack);
  const edits=[p=>p.profile='stun4lv6-ef170-ef171-rgb565-v1',p=>p.effects.reverse(),p=>p.effects[2].frames[5].width=512,p=>delete p.source_sha256['data/script/spl210.sct'],p=>p.source_sha256['data/sprite/ef411.an']='0'.repeat(64),p=>p.tick_ms=50,
   p=>p.effects[2].slot=2,p=>p.effects[2].timer_calls_per_tick=1,p=>p.effects[1].steps[10].flags=32,p=>p.effects[1].steps[11].flags=0,p=>p.effects[0].completion_step++,p=>p.effects[2].creation_sound=92,
   p=>p.effects[0].frames[0].pixels.push([0,0,0,1]),p=>p.effects[0].frames[0].pixels[0][2]=31,p=>p.effects[0].frames[0].pixels[0][3]=32768,p=>p.sounds[0].file='../0092.wav'];
  for(const edit of edits){const pack=syntheticPack();edit(pack);assert.equal(new Presentation(pack).pack,null)}
 });
 await test('synthetic: only current live confirmed11/lv1 with MP+95 total1; malformed rows never play',()=>{
  const edits=[o=>o.kind='monster_stun',o=>o.skill=4,o=>o.level=6,o=>o.epoch++,o=>o.prior_session=true,o=>o.snapshot=true,...['http','history','snapshot'].map(v=>o=>o.source=v),o=>o.raw_result=14,
   ...['pending','rejected','unconfirmed','conflict'].map(v=>o=>o.status=v),o=>o.mp_observed=false,o=>o.area_observed=1,o=>o.results[0].raw_result=7,o=>o.results.push(o.results[0]),o=>o.results[0].id++,o=>delete o.results[0].target,o=>delete o.target,o=>o.request_id='bad id'];
  for(const edit of edits){const s=setup(),op=operation(s.bindings);edit(op);s.p.setSoundEnabled(true);assert.equal(s.start('one',op),false);assert.equal(s.audio.sounds.length,0)}
  const s=setup();assert.equal(s.p.observe(operation(s.bindings),{...s.context},s.bindings),false);assert(s.start());assert.equal(s.start(),false);
 });
 await test('synthetic: server row order, full identity, independent instances, center only and final supported direction',()=>{
  const s=setup();s.p.setSoundEnabled(true);const op=operation(s.bindings);op.results.reverse();assert(s.start('one',op));
  assert.deepEqual(s.p.instances.map(i=>i.target.key),['4:17','4:16']);assert.equal(effect(s,'ef411'),undefined);assert(effect(s,'ef411',1));assert.equal(s.p.pose().direction,7);
  assert.equal(s.audio.sounds.length,2);assert(s.audio.sounds.every(a=>a.url==='area-stun/0092.wav'&&a.plays===1));
  assert(s.start('two'));assert.equal(s.p.instances.length,4);assert.equal(s.audio.sounds.length,4);
 });
 await test('synthetic: empty, missing resistance art and unbound receipts cannot replay as success',()=>{
  for(const make of [s=>[],s=>[row(s.bindings[0],14)],s=>[{...row(s.bindings[0]),target:null}],s=>[row({...s.bindings[0],entry_generation:99})],s=>[{kind:3,id:16,raw_result:1,target:null}]]){
   const s=setup(),op=operation(s.bindings);op.results=make(s);s.p.setSoundEnabled(true);assert.equal(s.start('one',op),false);assert.equal(s.p.instances.length,0);assert.equal(s.p.pose(),null);assert.equal(s.audio.sounds.length,0);assert.equal(s.start(),false);
  }
  const s=setup(),op=operation(s.bindings);op.results=[row(s.bindings[0],14),row(s.bindings[1])];assert(s.start('one',op));assert.equal(s.p.instances.length,1);assert.equal(effect(s,'ef411'),undefined);assert.equal(s.p.pose().direction,3);
  const d=setup();assert.equal(d.start('one',operation(d.bindings),[...d.bindings,...d.bindings]),false);
 });
 await test('synthetic: resisted center retains ground, one sound and no stun successor',()=>{
  const petArt={resistanceLayer:()=>({resource:'ef308',pass:1,creation_sound:0,timer_calls_per_tick:1,ticks_per_step:2,completion_step:29})};
  const s=setup({petArt}),op=operation(s.bindings);
  op.results=[row(s.bindings[1]),row(s.bindings[0],14)];
  s.p.setSoundEnabled(true);
  assert(s.start('one',op));assert(!s.start('one',op));
  assert.equal(s.p.pose().direction,7);
  assert.equal(effect(s,'ef150',1).pack.script,'spl212');
  assert.equal(effect(s,'ef150',1).pack.successor_trigger,null);
  assert(effect(s,'ef411',1));assert(effect(s,'ef308',1));assert(!effect(s,'ef308'));
  for(const ms of [850,875,1000,1025,1400]){s.time(ms);s.p.targetCompletedCheck(s.bindings)}
  assert.equal(effect(s,'ef308',1).step,28);assert(!effect(s,'ef161',1));assert(effect(s,'ef161'));
  assert.deepEqual(s.audio.sounds.map(a=>a.url),['area-stun/0092.wav','area-stun/0092.wav','area-stun/0093.wav']);
  s.time(1450);s.p.targetCompletedCheck(s.bindings);assert(effect(s,'ef308',1).completed);
  s.time(1475);s.p.targetCompletedCheck(s.bindings);assert.equal(s.p.instances.length,1);
  const d=setup({petArt}),bad=operation(d.bindings);
  bad.results=[row(d.bindings[0],14),row(d.bindings[0])];assert(!d.start('one',bad));
  bad.results.pop();assert(d.start('one',bad));assert(!effect(d,'ef161'));
  d.bindings[0].entry_generation++;d.p.targetCompletedCheck(d.bindings);assert(!d.p.instances.length);
  assert(!d.start('one',bad));
 });
 await test('synthetic: wide returned rows can play, wide centers and aliased keys cannot',()=>{
  for(const id of [1024,8191]){
   const s=setup(),wide=binding(id),bindings=[...s.bindings,wide];
   const op=operation(bindings);
   assert(!s.start('one',{...op,target:target(wide)},bindings));
   assert(!s.start('one',op,[binding(id&1023)]));
   assert(!s.start('one',op,bindings));
   const fresh=operation(bindings,'two');
   assert(s.start('two',fresh,bindings));assert.equal(s.p.instances.length,3);
   assert(effect(s,'ef150',2));assert(!effect(s,'ef411',2));
   wide.entry_generation++;s.p.retainTargets(bindings);assert.equal(s.p.instances.length,2);
  }
 });
 await test('synthetic: invalid per-row bindings and absent center do not suppress unrelated valid rows',()=>{
  for(const edit of [b=>b.key='4:1024',b=>b.resource=0,b=>b.entry_generation=0,b=>delete b.actor,b=>b.ownerCell.x=256,b=>b.targetCell.y=-1,b=>b.targetDirection=8,b=>delete b.dead]){
   const s=setup(),op=operation(s.bindings);edit(s.bindings[0]);assert(s.start('one',op));assert.deepEqual(s.p.instances.map(i=>i.target.key),['4:17']);assert.equal(effect(s,'ef411'),undefined);
  }
  const s=setup(),op=operation(s.bindings);op.results=[row(s.bindings[1])];assert(s.start('one',op));assert.equal(effect(s,'ef411'),undefined);
 });
 await test('synthetic: 850ms chain, hidden11 steps, 3900ms successor, pass4 dual timer1000ms',()=>{
  const s=setup();s.p.setSoundEnabled(true);s.start();
  for(let tick=0;tick<=191;tick++){
   s.time(tick*25);s.p.targetCompletedCheck(s.bindings);s.p.targetCompletedCheck(s.bindings);
   if(tick===33){assert.equal(effect(s,'ef150').step,16);assert.equal(effect(s,'ef161'),undefined);assert.equal(effect(s,'ef411').step,33)}
   if(tick===34){assert(effect(s,'ef150').completed);assert.equal(effect(s,'ef150').step,0);assert.equal(effect(s,'ef161').createdTick,34);assert.equal(s.audio.sounds.length,4)}
   if(tick===40){assert(effect(s,'ef411').completed);assert.equal(effect(s,'ef411').step,0);assert.equal(effect(s,'ef411').removed,false)}
   if(tick===41)assert(effect(s,'ef411').removed);
   if(tick===55){assert.equal(effect(s,'ef161').step,10);assert.equal(s.p.draw(1,canvas(),s.bindings[0],camera),false)}
   if(tick===56){assert.equal(effect(s,'ef161').step,11);assert(s.p.draw(1,canvas(),s.bindings[0],camera))}
   if(tick===190){assert(effect(s,'ef161').completed);assert.equal(effect(s,'ef161').step,0);assert.equal(s.p.draw(1,canvas(),s.bindings[0],camera),false)}
  }
  assert.equal(s.p.instances.length,0);assert.deepEqual(s.audio.sounds.map(s=>s.url),['area-stun/0092.wav','area-stun/0092.wav','area-stun/0093.wav','area-stun/0093.wav']);
 });
 await test('synthetic: draw cannot create successor; paused page chains at actual update; no clock rewind',()=>{
  const s=setup();s.p.setSoundEnabled(true);s.start();s.time(10000);s.p.draw(1,canvas(),s.bindings[0],camera);s.p.draw(4,canvas(),s.bindings[0],camera);s.p.pose();
  assert.equal(effect(s,'ef161'),undefined);assert.equal(s.audio.sounds.length,2);s.p.targetCompletedCheck(s.bindings);assert.equal(effect(s,'ef161').createdTick,400);assert.equal(effect(s,'ef161').step,0);
  s.time(10550);s.p.targetCompletedCheck(s.bindings);assert.equal(effect(s,'ef161').step,11);s.time(0);s.p.targetCompletedCheck(s.bindings);assert.equal(effect(s,'ef161').step,11);
 });
 await test('synthetic: removal/resource/generation/actor change retires only that target and its sounds',()=>{
  for(const edit of [bs=>bs.shift(),bs=>bs[0]={...bs[0],resource:374},bs=>bs[0]={...bs[0],entry_generation:99},bs=>bs[0]={...bs[0],actor:{pos:{x:450,y:400}}}]){
   const s=setup();s.p.setSoundEnabled(true);s.start();const old=s.bindings[0];edit(s.bindings);s.time(850);s.p.targetCompletedCheck(s.bindings);
   assert.equal(s.p.instances.length,1);assert.equal(s.p.instances[0].target.key,'4:17');assert.equal(s.audio.sounds.length,3);assert(s.audio.sounds[0].pauses);assert.equal(s.audio.sounds[1].pauses,0);assert.equal(s.p.draw(1,canvas(),old,camera),false);
  }
  const s=setup();s.start();const a=canvas();s.p.draw(1,a,s.bindings[0],camera);s.bindings[0].actor.pos.x+=20;const b=canvas();s.p.draw(1,b,s.bindings[0],camera);assert.equal(b.writes[0][0]-a.writes[0][0],20);
 });
 await test('synthetic: two passes preserve full711x517 dimensions, RGB565 OR blend, sparse clipping and alpha',()=>{
  const s=setup();s.start();s.time(525);s.p.targetCompletedCheck(s.bindings);const c=canvas();assert(s.p.draw(4,c,s.bindings[0],camera));assert.deepEqual(c.writes,[[89,162,711,517]]);
  const pos=(162*1000+89)*4,word=i=>((c.data[i]>>3)<<11)|((c.data[i+1]>>2)<<5)|(c.data[i+2]>>3);assert.equal(word(pos),0x7df);assert.equal(c.data[pos+3],255);assert.equal(word(pos+4),0xffff);
  assert.equal(s.p.draw(4,canvas(),s.bindings[1],camera),false);assert.equal(s.p.draw(2,canvas(),s.bindings[0],camera),false);
  for(const point of [{x:0,y:0},{x:1000,y:900},{x:1200,y:1300}]){s.bindings[0].actor.pos=point;s.p.draw(4,canvas(),s.bindings[0],camera)}
 });
 await test('synthetic: context reset/mutation/destroy clear all; same context receipt history survives snapshot reset',()=>{
  for(const edit of [c=>c.epoch++,c=>c.generation++,c=>c.world={}]){const s=setup();s.p.setSoundEnabled(true);s.start();edit(s.context);assert.equal(s.p.pose(),null);assert.equal(s.p.instances.length,0);assert(s.audio.sounds.every(a=>a.pauses))}
  const s=setup();s.start();s.p.reset(null);s.p.reset(s.context);assert.equal(s.start(),false);assert.equal(s.p.instances.length,0);
  for(let i=0;i<255;i++)assert(s.start(String(i)));assert.equal(s.start('overflow'),false);s.p.reset({...s.context,generation:4});assert(s.p.observe(operation(s.bindings),s.p.context,s.bindings));s.p.destroy();s.p.reset(s.context);assert.equal(s.start('new'),false);
 });
 await test('synthetic: finite caster750ms/last direction cancellation and no authority mutation',()=>{
  const s=setup(),op=operation(s.bindings);s.context.world.active_skills=[11];const before=copy({op,bindings:s.bindings});s.start('one',op);let time=0;
  for(let step=0;step<20;step++){s.time(time);assert.equal(s.p.pose().step,step);assert.equal(s.p.pose().direction,3);time+=step%2?25:50}
  s.time(750);assert.equal(s.p.pose(),null);s.context.world.active_skills=[];s.p.cancelPose();s.time(850);s.p.targetCompletedCheck(s.bindings);assert(effect(s,'ef161'));
  assert.deepEqual(copy({op,bindings:s.bindings}),before);s.context.world.active_skills=[11];s.time(4750);s.p.targetCompletedCheck(s.bindings);s.time(4775);s.p.targetCompletedCheck(s.bindings);assert.deepEqual(s.context.world.active_skills,[11]);
 });
 await test('synthetic: per-target audio preferences, pending expiry, late resolve and destroyed callbacks',async()=>{
  const resolves=[],audio=audioHarness(()=>new Promise(resolve=>resolves.push(resolve))),s=setup({audio});s.p.setSoundEnabled(true);s.p.setVolume(.3);s.start();assert(audio.sounds.every(a=>a.volume===.3&&!a.loop));
  const late=audio.sounds[0].onplaying;s.time(850);s.p.targetCompletedCheck(s.bindings);assert(audio.sounds.slice(0,2).every(a=>a.pauses));assert.equal(audio.sounds.length,4);late();resolves[0]();await Promise.resolve();assert(!s.p.sounds.has(audio.sounds[0]));
  s.p.destroy();resolves.forEach(resolve=>resolve());await Promise.resolve();assert.equal(s.p.sounds.size,0);assert(audio.sounds.every(a=>a.pauses));
  const m=setup();m.start();m.p.setSoundEnabled(true);assert.equal(m.audio.sounds.length,0);m.time(850);m.p.targetCompletedCheck(m.bindings);assert.equal(m.audio.sounds.length,2);m.p.setVolume(2);assert(m.audio.sounds.every(a=>a.volume===1));assert.equal(m.p.setVolume(NaN),false);m.p.setSoundEnabled(false);assert(m.audio.sounds.every(a=>a.pauses));m.p.setSoundEnabled(true);assert.equal(m.audio.sounds.length,2);
  const f=setup({audio:audioHarness(()=>Promise.reject(Error('blocked')))});f.p.setSoundEnabled(true);f.start();await Promise.resolve();await Promise.resolve();assert.equal(f.p.sounds.size,0);assert.equal(f.p.instances.length,2);
 });
 if(process.env.AREA_STUN_PACK_DIR&&process.env.PET_TARGET_PACK_DIR)await test('original resisted row: every RGB555 overlay frame and timing boundary',()=>{
  const PetArt=require('../../web/pet-target-presentation.js');
  const data=require(path.resolve(process.env.PET_TARGET_PACK_DIR,'pet-target-assets.js'));
  const petArt=new PetArt(data),pack=require(path.resolve(process.env.AREA_STUN_PACK_DIR,'area-stun-assets.js'));
  const s=setup({petArt,pack}),op=operation(s.bindings);
  op.results=[row(s.bindings[1],14)];assert(s.start('one',op));assert(!effect(s,'ef411'));
  for(let step=0;step<29;step++){
   s.time(step*50);s.p.targetCompletedCheck(s.bindings);
   const c=canvas(),b=s.bindings[1];
   s.p.draw(1,c,b,camera);
   const frameIndex=Math.max(0,Math.min(step-16,8)),frame=data.effects.ef308.frames[frameIndex];
   assert.equal(effect(s,'ef308').step,step);
   if(!frameIndex){assert.equal(c.writes.length,1);continue}
   assert.deepEqual(c.writes.at(-1),[450+frame.x,400+frame.y,54,16]);assert.equal(frame.pixels.length,599);
   for(const [x,y,color] of frame.pixels){
    const i=((400+frame.y+y)*1000+450+frame.x+x)*4;
    assert.deepEqual(Array.from(c.data.subarray(i,i+4)),[...[10,5,0].map(shift=>Math.floor(((color>>shift)&31)*255/31)),255]);
   }
  }
  assert.equal(petArt.instances.length,0);assert(!effect(s,'ef161'));
  petArt.destroy();assert.equal(petArt.resistanceLayer(),null);
  assert.equal(new PetArt(null).resistanceLayer(),null);
 });
 if(process.env.AREA_STUN_PACK_DIR)await test('original pack: manifest hashes and all37 frames/669944 pixels use native sparse composition',()=>{
  const dir=path.resolve(process.env.AREA_STUN_PACK_DIR),pack=require(path.join(dir,'area-stun-assets.js')),manifest=require(path.join(dir,'manifest.json'));
  for(const [file,hash] of Object.entries(manifest.output_sha256))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(dir,file))).digest('hex'),hash);
  const s=setup({pack});assert(s.start());let frames=0,pixels=0;
  for(const source of pack.effects)for(let frameIndex=0;frameIndex<source.frames.length;frameIndex++){
   const frame=source.frames[frameIndex];s.p.instances[0].effects=[{pack:{...source,steps:[{frame:frameIndex,flags:32}]},step:0,completed:true,removed:false}];
   const c=canvas();assert(s.p.draw(source.pass,c,s.bindings[0],camera));assert.deepEqual(c.writes,[[450+frame.x,400+frame.y,frame.width,frame.height]]);
   for(const [x,y,keep,color] of frame.pixels){const i=((400+frame.y+y)*1000+450+frame.x+x)*4;
    const channel=Math.floor(31*keep/30),r=(color>>>10)+channel,g=((color>>>5)&31)+channel,b=(color&31)+channel,expected=(((r*32|g)*64)|b)%65536;
    assert.equal(((c.data[i]>>3)<<11)|((c.data[i+1]>>2)<<5)|(c.data[i+2]>>3),expected);assert.equal(c.data[i+3],255);pixels++;
   }frames++;
  }
  assert.equal(frames,37);assert.equal(pixels,669944);
 });
 else console.log('INFO original pack not supplied; synthetic lifecycle only (not a resource pass)');
 console.log(`${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
