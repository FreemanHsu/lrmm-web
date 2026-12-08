const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const Presentation=require('../../web/monster-stun-presentation.js'),json=x=>JSON.parse(JSON.stringify(x));
const evidence=require('../../docs/evidence/t750-original-source/evidence.json');
function pack(){return {
 schema_version:1,profile:'stun4lv6-ef170-ef171-rgb565-v1',tick_ms:25,pixel_fields:['x','y','keep','rgb555'],
 effects:['ef170','ef171'].map((resource,i)=>({resource,script:'spl135',slot:i,trigger:i+1,active:1,pass:1,attach:2,direction:0,action:i,offset:[0,0],ticks_per_step:2,timer_calls_per_tick:1,completion_step:i?78:25,completion_frame:0,successor_trigger:i?null:2,creation_sound:92+i,cleanup_rule:'target_completed_check',
  steps:evidence.effects[resource].actions.find(a=>a.id===i).steps.map(s=>({...s,visible:(s.flags&240)>16,events:[-1,-1,-1,-1,-1]})),
  frames:evidence.effects[resource].frames.map(({x,y,width,height},j)=>({x,y,width,height,pixels:[[0,0,0,j<<10]]}))})),
 sounds:[92,93].map(id=>({id,file:`00${id}.wav`,sha256:evidence.source_sha256[`data/effect/00${id}.wav`],sample_rate:22050,sample_frames:evidence.sounds[id].frames,channels:2,sample_width:2,trigger:'effect_creation'}))
}}
function canvas(width=400,height=450,initial=255){
 const data=new Uint8ClampedArray(width*height*4).fill(initial),reads=[],writes=[];
 return {canvas:{width,height},data,reads,writes,getImageData(x,y,w,h){
  assert(x>=0&&y>=0&&x+w<=width&&y+h<=height);reads.push([x,y,w,h]);
  const region={width:w,height:h,data:new Uint8ClampedArray(w*h*4)};
  for(let row=0;row<h;row++)region.data.set(data.subarray(((row+y)*width+x)*4,((row+y)*width+x+w)*4),row*w*4);
  return region;
 },putImageData(region,x,y){writes.push([x,y,region.width,region.height]);for(let row=0;row<region.height;row++)data.set(region.data.subarray(row*region.width*4,(row+1)*region.width*4),((row+y)*width+x)*4)}};
}
function binding(resource=373){return {key:'4:16',resource,entry_generation:2,actor:{pos:{x:100,y:320},direction:6,cell:{x:10,y:10}},ownerCell:{x:9,y:10},targetCell:{x:10,y:10},targetDirection:6,targetSteps:13,dead:false}}
function confirmed(id='one',b=binding()){return {kind:'monster_stun',skill:4,level:6,status:'confirmed',request_id:id,epoch:7,target:{key:b.key,resource:b.resource,entry_generation:b.entry_generation},mp_observed:true,success_observed:true,raw_result:1}}
function audioHarness(play=sound=>sound.onplaying()){
 const sounds=[];return {sounds,audioFactory:url=>{const sound={url,plays:0,pauses:0,currentTime:1,play(){this.plays++;return play(this)},pause(){this.pauses++}};sounds.push(sound);return sound}};
}
function setup({asset=pack(),audio=audioHarness(),resource=373}={}){
 let time=1000;const context={world:{map:'111'},epoch:7,generation:3},target=binding(resource),runtime=new Presentation(asset,{now:()=>time,audioFactory:audio.audioFactory,baseUrl:'/assets/stun/'});
 runtime.reset(context);
 return {runtime,context,target,audio,setTime:value=>time=value,start:(id='one',op=confirmed(id,target),b=target)=>runtime.observe(op,context,b)};
}
const camera={x:0,y:0},word=(data,i)=>((data[i]>>3)<<11)|((data[i+1]>>2)<<5)|(data[i+2]>>3);
function setWord(data,i,w){const r=w>>11,g=(w>>5)&63,b=w&31;data.set([(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),73],i)}
// Independent source-format reference: byte channel add, native shift/OR word store.
function native(source,keep,destination){
 const table=Array.from({length:32},(_,v)=>Math.floor(v*keep/30));
 const red=(source>>>10)+table[destination>>>11],green=((source>>>5)&31)+table[(destination>>>6)&31],blue=(source&31)+table[destination&31];
 return (((red*32|green)*64)|blue)%65536;
}
let groups=0;
async function test(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await test('fixed raw1 live receipt, MP+success, unique requests and binding guards',()=>{
  const {runtime,context,target,start,audio}=setup();runtime.setSoundEnabled(true);
  const edits=[o=>o.kind='fireball',o=>o.skill=8,o=>o.level=5,o=>o.epoch=6,o=>o.prior_session=true,o=>o.raw_result=14,o=>o.raw_result=0,o=>o.raw_result='1',
   o=>o.snapshot=true,...['http','snapshot','history'].map(v=>o=>o.source=v),
   ...['pending','rejected','conflict','unconfirmed'].map(v=>o=>o.status=v),
   ...['mp_observed','success_observed'].flatMap(k=>[o=>o[k]=false,o=>o[k]=1,o=>delete o[k]]),
   o=>o.target.resource++,o=>o.target.entry_generation++,o=>delete o.target,
   ...['',' ',1,'a'.repeat(81)].map(v=>o=>o.request_id=v)];
  for(const edit of edits){const op=confirmed();edit(op);assert.equal(start('one',op),false)}
  for(const c of [null,{...context}])assert.equal(runtime.observe(confirmed(),c,target),false);
  assert.equal(audio.sounds.length,0);assert.equal(start(),true);assert.equal(start(),false);assert.equal(audio.sounds.length,1);
  for(const edit of [b=>b.key='3:16',b=>b.key='4:1024',b=>b.entry_generation=0,b=>b.resource=0,b=>delete b.actor,b=>b.ownerCell.x=256,b=>b.targetDirection=8,b=>delete b.dead]){
   const s=setup();edit(s.target);assert.equal(s.start('x',confirmed('x',s.target)),false);
  }
 });
 await test('normal target stages chain 1250ms, hidden 750ms, complete 3900ms then explicit cleanup',()=>{
  const s=setup();s.runtime.setSoundEnabled(true);s.start();
  for(let tick=0;tick<=207;tick++){
   s.setTime(1000+tick*25);s.runtime.targetCompletedCheck(s.target);s.runtime.targetCompletedCheck(s.target);
   const ctx=canvas();s.runtime.draw(1,ctx,s.target,camera);
   if(tick<50){assert.equal(s.runtime.current.effects.length,1);assert.equal(s.runtime.current.effects[0].step,Math.floor(tick/2))}
   if(tick===50){assert.equal(s.runtime.current.effects[0].step,0);assert.equal(s.runtime.current.effects[0].completed,true);assert.equal(s.runtime.current.effects[1].createdTick,50);assert.equal(s.audio.sounds.length,2)}
   if(tick>=51&&tick<207)assert.equal(s.runtime.current.effects[0].removed,true);
   if(tick>=50&&tick<=206)assert.equal(s.runtime.current.effects[1].step,tick>=206?0:Math.floor((tick-50)/2));
   const visible=tick<=50||(tick>=80&&tick<206);
   assert.equal(ctx.writes.length,visible?1:0,`tick ${tick}`);
   assert.equal(s.runtime.draw(4,canvas(),s.target,camera),false);
  }
  assert.equal(s.runtime.current,null);assert.deepEqual(s.audio.sounds.map(x=>x.url),['/assets/stun/0092.wav','/assets/stun/0093.wav']);
  assert(s.audio.sounds.every(x=>x.plays===1&&x.pauses===0),'started audio naturally ends independently');
 });
 await test('render cannot create successor; paused long frame starts it at actual owner stage',()=>{
  const s=setup();s.runtime.setSoundEnabled(true);s.start();s.setTime(11000);
  for(let i=0;i<4;i++){s.runtime.draw(1,canvas(),s.target,camera);s.runtime.casterPose()}
  assert.equal(s.runtime.current.effects.length,1);assert.equal(s.audio.sounds.length,1);
  s.runtime.targetCompletedCheck(s.target);assert.equal(s.runtime.current.effects.length,2);assert.equal(s.runtime.current.effects[1].createdTick,400);
  assert.equal(s.runtime.current.effects[1].step,0);assert.equal(s.audio.sounds.length,2);
  s.setTime(11749.9);s.runtime.targetCompletedCheck(s.target);assert.equal(s.runtime.draw(1,canvas(),s.target,camera),false);
  s.setTime(11750);s.runtime.targetCompletedCheck(s.target);assert.equal(s.runtime.current.effects[1].step,15);assert.equal(s.runtime.draw(1,canvas(),s.target,camera),true);
  s.setTime(1000);s.runtime.targetCompletedCheck(s.target);assert.equal(s.runtime.current.effects[1].step,15,'clock rewind never rewinds animation');
 });
 await test('45 is independent; no actor/world mutation and animation completion does not clear state',()=>{
  const s=setup(),op=confirmed();s.context.world.active_skills=[4];s.start('one',op);
  const before=json({target:s.target,op});s.context.world.active_skills=[];
  s.setTime(2250);s.runtime.targetCompletedCheck(s.target);assert.equal(s.runtime.current.effects.length,2);
  s.context.world.active_skills=[4];s.setTime(6150);s.runtime.targetCompletedCheck(s.target);s.setTime(6175);s.runtime.targetCompletedCheck(s.target);
  assert.equal(s.runtime.current,null);assert.deepEqual(s.context.world.active_skills,[4]);assert.deepEqual(json({target:s.target,op}),before);
 });
 await test('same actor moves; removal, generation/resource/actor replacement prevents successor and old binding draw',()=>{
  for(const change of [()=>null,b=>({...b,entry_generation:3}),b=>({...b,resource:374}),b=>({...b,actor:{pos:{...b.actor.pos}}})]){
   const s=setup();s.runtime.setSoundEnabled(true);s.start();s.setTime(2250);const next=change(s.target);
   assert.equal(s.runtime.retainTarget(next),false);s.runtime.targetCompletedCheck(next);
   assert.equal(s.runtime.current,null);assert.equal(s.audio.sounds.length,1);assert.equal(s.audio.sounds[0].pauses,1);
   assert.equal(s.runtime.draw(1,canvas(),next,camera),false);
  }
  const s=setup();s.start();const a=canvas();s.runtime.draw(1,a,s.target,camera);s.target.actor.pos.x+=20;
  const b=canvas();assert.equal(s.runtime.retainTarget(s.target),true);s.runtime.draw(1,b,s.target,camera);assert.equal(b.writes[0][0]-a.writes[0][0],20);
  s.target.dead=true;s.setTime(2250);s.runtime.targetCompletedCheck(s.target);assert.equal(s.runtime.current.effects.length,2,'death does not cancel finite effect');
 });
 await test('session identity, snapshot-terminal reset, pagehide and request cap fail closed',()=>{
  for(const edit of [c=>c.epoch++,c=>c.generation++,c=>c.world={}]){
   const s=setup();s.runtime.setSoundEnabled(true);s.start();edit(s.context);assert.equal(s.runtime.draw(1,canvas(),s.target,camera),false);assert.equal(s.runtime.current,null);assert.equal(s.audio.sounds[0].pauses,1);
  }
  const s=setup();s.start();s.runtime.reset(null);s.runtime.reset({...s.context});assert.equal(s.runtime.observe(confirmed(),s.runtime.context,s.target),false);
  s.runtime.reset(s.context);for(let i=0;i<255;i++)assert.equal(s.start(String(i)),true);assert.equal(s.start('overflow'),false);
  s.runtime.reset({...s.context,generation:4});assert.equal(s.runtime.observe(confirmed(),s.runtime.context,s.target),true);
  s.runtime.destroy();s.runtime.reset(s.context);assert.equal(s.start('new'),false);
 });
 await test('caster nine directions and original alternating 750ms pose; cancellation independent',()=>{
  const expected=[[6,5,4],[7,0,3],[0,1,2]];
  for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++){
   const s=setup();s.target.ownerCell={x:10,y:10};s.target.targetCell={x:10+x,y:10+y};s.start();assert.equal(s.runtime.casterPose().direction,expected[y+1][x+1]);
   s.target.targetCell={x:0,y:0};assert.equal(s.runtime.casterPose().direction,expected[y+1][x+1]);
  }
  const s=setup();s.start();let elapsed=0;for(let step=0;step<20;step++){
   s.setTime(1000+elapsed);assert.equal(s.runtime.casterPose().step,step);elapsed+=step%2?25:50;
  }
  s.setTime(1750);assert.equal(s.runtime.casterPose(),null);s.runtime.cancelPose();s.setTime(2250);s.runtime.targetCompletedCheck(s.target);assert.equal(s.runtime.current.effects.length,2);
 });
 await test('sound creation preferences, volume and no late enable replay',()=>{
  const s=setup();s.start();assert.equal(s.audio.sounds.length,0);s.runtime.setSoundEnabled(true);assert.equal(s.audio.sounds.length,0);
  s.runtime.setVolume(.35);s.setTime(2250);s.runtime.targetCompletedCheck(s.target);assert.equal(s.audio.sounds.length,1);assert.equal(s.audio.sounds[0].volume,.35);assert.equal(s.audio.sounds[0].loop,false);
  s.runtime.setVolume(2);assert.equal(s.audio.sounds[0].volume,1);assert.equal(s.runtime.setVolume(NaN),false);
  s.runtime.setSoundEnabled(false);assert.equal(s.audio.sounds[0].pauses,1);s.runtime.setSoundEnabled(true);assert.equal(s.audio.sounds.length,1);
 });
 await test('pending sound expiry and late promise/playing cannot revive removed or finished audio',async()=>{
  let resolves=[];const audio=audioHarness(()=>new Promise(resolve=>resolves.push(resolve))),s=setup({audio});s.runtime.setSoundEnabled(true);s.start();
  const late=audio.sounds[0].onplaying;s.setTime(2250);s.runtime.targetCompletedCheck(s.target);assert.equal(audio.sounds[0].pauses,1);assert.equal(audio.sounds.length,2);
  late();resolves[0]();await Promise.resolve();assert(!s.runtime.sounds.has(audio.sounds[0]));
  s.runtime.retainTarget(null);resolves[1]();await Promise.resolve();assert.equal(s.runtime.sounds.size,0);
  const fail=setup({audio:audioHarness(()=>Promise.reject(Error('blocked')))});fail.runtime.setSoundEnabled(true);fail.start();await Promise.resolve();await Promise.resolve();assert.equal(fail.runtime.sounds.size,0);assert(fail.runtime.current);
 });
 await test('invalid fixed pack structures rejected without touching gameplay',()=>{
  for(const edit of [p=>p.profile='fireball8-ef021-ef020-rgb565-v1',p=>p.effects.reverse(),p=>p.effects[1].action=0,p=>p.effects[1].trigger=1,
   p=>p.effects[1].steps[0].flags=32,p=>p.effects[0].completion_step=26,p=>p.effects[0].frames[0].x++,p=>p.effects[0].frames[0].pixels[0][2]=31,p=>p.sounds[1].file='0092.wav']){
   const p=pack();edit(p);const s=setup({asset:p});assert.equal(s.start(),false);
  }
 });
 await test('keep30/native u16 sparse draw and clipping use actual target footpoint',()=>{
  const p=pack();p.effects[0].frames[0].pixels=[[0,0,30,1024],[1,0,0,0]];const s=setup({asset:p});s.start();const ctx=canvas();s.runtime.draw(1,ctx,s.target,camera);
  const f=p.effects[0].frames[0],offset=((320+f.y)*400+100+f.x)*4;assert.equal(word(ctx.data,offset),0x7df);assert.equal(word(ctx.data,offset+4),0);assert.equal(ctx.data[offset+3],255);assert.equal(word(ctx.data,offset+8),0xffff);
  for(const [x,y] of [[0,180],[420,180],[100,0],[100,610]]){s.target.actor.pos={x,y};s.runtime.draw(1,canvas(),s.target,camera)}
 });
 if(process.argv[2])await test('built original 34 frames match hashes and every sparse pixel renders using independent native oracle',()=>{
  const directory=path.resolve(process.argv[2]),asset=require(path.join(directory,'stun-assets.js')),manifest=require(path.join(directory,'manifest.json'));
  for(const [file,hash] of Object.entries(manifest.output_sha256))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(directory,file))).digest('hex'),hash);
  const s=setup({asset});s.target.actor.pos.x=150;assert(s.start());let total=0;
  for(let slot=0;slot<2;slot++)for(let i=0;i<asset.effects[slot].frames.length;i++){
   const effect=asset.effects[slot],frame=effect.frames[i],bytes=Buffer.alloc(frame.pixels.length*7);
   frame.pixels.forEach(([x,y,k,c],j)=>{bytes.writeUInt16LE(x,j*7);bytes.writeUInt16LE(y,j*7+2);bytes.writeUInt8(k,j*7+4);bytes.writeUInt16LE(c,j*7+5)});
   assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),evidence.effects[effect.resource].frames[i].decoded_xy_keep_rgb555_sha256);
   // Exercise every decoded frame (including native-completion-only last images)
   // through the existing draw path, without pretending its direct frame selection is playback.
   s.runtime.current.effects=[{pack:{...effect,steps:[{frame:i,flags:32}]},step:0,completed:true,removed:false}];
   const ctx=canvas();assert(s.runtime.draw(1,ctx,s.target,camera));
   for(const [x,y,keep,color] of frame.pixels){const pos=((320+frame.y+y)*400+150+frame.x+x)*4;assert.equal(word(ctx.data,pos),native(color,keep,0xffff));total++}
  }
  assert.equal(total,223617);
 });
 console.log(`${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
