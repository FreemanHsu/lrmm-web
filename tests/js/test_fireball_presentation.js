const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const Presentation=require('../../web/fireball-presentation.js'),json=x=>JSON.parse(JSON.stringify(x));
const frameSpecs=[[[66,-300,80,111],[40,-266,111,137],[15,-279,168,207],[-9,-156,112,140],[-58,-169,176,197],[-68,-86,132,120],[-70,-81,138,122],[-21,-68,62,36]],
 [[-67,-38,144,80],[-71,-40,150,84],[-75,-42,156,88]]];
const sequences=[[0,0,1,1,2,2,3,3,4,4,5,5,5,6,6,6,7,7],[0,0,1,1,2,2,0,0,0,0,1,1,1,2,2,2]];
function pack(){return {
 schema_version:1,profile:'fireball8-ef021-ef020-rgb565-v1',tick_ms:25,pixel_fields:['x','y','keep','rgb555'],
 effects:sequences.map((sequence,i)=>({resource:i?'ef020':'ef021',script:i?'spl175':'spl174',pass:i?4:1,attach:2,direction:0,action:0,offset:[0,0],ticks_per_step:2,timer_calls_per_tick:i?2:1,completion_step:sequence.length-1,completion_frame:0,cleanup_rule:'target_completed_check',
  steps:sequence.map((frame,j)=>({frame,flags:i&&j<8?0:32,visible:!(i&&j<8),events:[-1,-1,-1,-1,-1]})),
  frames:frameSpecs[i].map(([x,y,width,height],j)=>({x,y,width,height,pixels:[[0,0,0,j<<10]]}))})),
 sound:{id:94,file:'0094.wav',sha256:'930f155b6ef021cc50425eabfebc42478397c0c68c3716c63246b17b4b976a93',sample_rate:22050,sample_frames:40435,channels:2,sample_width:2,trigger:'effect_creation'}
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
function binding(resource=419){return {key:'4:16',resource,entry_generation:2,actor:{pos:{x:100,y:320},direction:6,cell:{x:10,y:10}},ownerCell:{x:9,y:10},targetCell:{x:10,y:10},targetDirection:6,targetSteps:13,dead:false}}
function confirmed(id='one',b=binding()){return {kind:'fireball',skill:8,level:5,status:'confirmed',request_id:id,epoch:7,target:{key:b.key,resource:b.resource,entry_generation:b.entry_generation},mp_observed:true,success_observed:true,raw_result:1,damage:200}}
function audioHarness(play=sound=>sound.onplaying()){
 const sounds=[];return {sounds,audioFactory:url=>{const sound={url,plays:0,pauses:0,currentTime:1,play(){this.plays++;return play(this)},pause(){this.pauses++}};sounds.push(sound);return sound}};
}
function setup({asset=pack(),audio=audioHarness(),resource=419}={}){
 let time=1000;const context={world:{map:'111'},epoch:7,generation:3},target=binding(resource),runtime=new Presentation(asset,{now:()=>time,audioFactory:audio.audioFactory,baseUrl:'/assets/fireball/'});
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
 await test('only unique current confirmed fixed-skill MP+success+damage raw1 receipt starts',()=>{
  const {runtime,context,target,start,audio}=setup();runtime.setSoundEnabled(true);
  const edits=[o=>o.kind='pet_heal',o=>o.skill=6,o=>o.skill='8',o=>o.level=4,o=>o.epoch=6,o=>o.epoch='7',o=>o.prior_session=true,
   ...['pending','rejected','conflict','unconfirmed'].map(status=>o=>o.status=status),
   ...['mp_observed','success_observed'].flatMap(k=>[o=>o[k]=false,o=>o[k]=1,o=>delete o[k]]),
   ...[undefined,-1,65536,1.2,'200'].map(damage=>o=>o.damage=damage),o=>o.raw_result=0,o=>o.raw_result=14,o=>o.raw_result='1',
   o=>o.target.key='4:17',o=>o.target.resource=420,o=>o.target.entry_generation=3,o=>delete o.target,
   ...['',' ',1,'a'.repeat(81)].map(id=>o=>o.request_id=id)];
  for(const edit of edits){const op=confirmed();edit(op);assert.equal(start('one',op),false)}
  for(const op of [null,{}])assert.equal(start('one',op),false);
  for(const c of [null,{...context},{world:context.world,epoch:7,generation:4}])assert.equal(runtime.observe(confirmed(),c,target),false);
  assert.equal(audio.sounds.length,0);assert.equal(start(),true);assert.equal(start(),false);assert.equal(audio.sounds.length,1);
  assert.equal(start('zero',{...confirmed('zero'),damage:0,death_observed:true}),true,'0 damage remains authoritative raw1');
 });
 await test('binding rejects malformed identity/cells and never mutates operation/world/actor',()=>{
  for(const edit of [b=>b.key='3:16',b=>b.key='4:1024',b=>b.key='4:016',b=>b.resource=0,b=>b.entry_generation=0,b=>b.entry_generation='2',b=>delete b.actor,b=>b.ownerCell.x=256,b=>b.targetCell.y=.5,b=>b.targetDirection=8,b=>delete b.dead]){
   const {runtime,context,target}=setup();edit(target);assert.equal(runtime.observe(confirmed('one',target),context,target),false);
  }
  const {runtime,context,target,start}=setup(),op=confirmed(),before=json({context,target,op});assert.equal(start('one',op),true);
  runtime.draw(1,canvas(),target,camera);runtime.targetPose(target);runtime.targetCompletedCheck(target);
  assert.deepEqual(json({context,target,op}),before);
 });
 await test('context object and epoch/stream/world changes, resets, offline/pagehide cannot replay',()=>{
  for(const edit of [c=>c.epoch++,c=>c.generation++,c=>c.world={...c.world}]){
   const {runtime,context,target,start,audio}=setup();runtime.setSoundEnabled(true);start();edit(context);
   assert.equal(runtime.draw(1,canvas(),target,camera),false);assert.equal(runtime.current,null);assert.equal(audio.sounds[0].pauses,1);
  }
  const {runtime,context,target,start}=setup();start();runtime.reset(context);assert.equal(start(),false);
  runtime.reset(null);assert.equal(start('offline'),false);runtime.reset(context);assert.equal(start(),false);
  const same={...context};runtime.reset(same);assert.equal(runtime.observe(confirmed(),same,target),false,'wrapper replacement is not new stream');
  const next={...context,generation:4};runtime.reset(next);assert.equal(runtime.observe(confirmed('new'),context,target),false);
  assert.equal(runtime.observe({...confirmed('new'),prior_session:true},next,target),false);assert.equal(runtime.observe(confirmed('new'),next,target),true);
  runtime.destroy();runtime.reset(context);assert.equal(start('after'),false);assert.equal(runtime.current,null);
  const b=setup();for(let i=0;i<256;i++)assert.equal(b.start(String(i)),true);assert.equal(b.start('256'),false);assert.equal(b.start('0'),false);
 });
 await test('every 25ms edge: separate 50/25ms timers, front hidden frames, native reset steps',()=>{
  for(let tick=0;tick<=35;tick++)for(const delta of [-.001,0,.001]){
   const elapsed=tick*25+delta;if(elapsed<0)continue;
   const {runtime,target,start,setTime}=setup();start();setTime(1000+elapsed);
   for(const [pass,index] of [[1,0],[4,1]]){
    const ctx=canvas();runtime.draw(pass,ctx,target,camera);
    const t=Math.floor(elapsed/25),step=t>=(index?15:34)?0:Math.floor(t/(index?1:2));
    const visible=!index||step>=8;
    assert.equal(ctx.writes.length,visible?1:0,`${pass} at ${elapsed}`);
    if(visible){const frame=sequences[index][step],[x,y,w,h]=frameSpecs[index][frame];assert.deepEqual(ctx.writes,[[100+x,320+y,w,h]]);assert.equal(word(ctx.data,((320+y)*400+100+x)*4),frame<<11)}
   }
  }
 });
 await test('explicit target cleanup keeps completed tick, is same-tick idempotent and not a draw-count timer',()=>{
  const {runtime,target,start,setTime}=setup();start();
  for(let tick=0;tick<=35;tick++){
   setTime(1000+tick*25);runtime.targetCompletedCheck(target);runtime.targetCompletedCheck(target);
   if(tick===15){assert.equal(runtime.current.effects[1].completed,true);assert.equal(runtime.current.effects[1].removed,false)}
   if(tick===16)assert.equal(runtime.current.effects[1].removed,true);
   const a=canvas(),b=canvas();runtime.draw(1,a,target,camera);runtime.draw(4,b,target,camera);
   assert.equal(a.writes.length,tick<=34?1:0);assert.equal(b.writes.length,tick>=8&&tick<15?1:0);
  }
  assert.equal(runtime.current,null);
  // If no owner phase ran during the gap, do not invent a Windows cleanup phase.
  start('late');setTime(3000);runtime.targetCompletedCheck(target);assert.notEqual(runtime.current,null);
  runtime.targetCompletedCheck(target);assert.notEqual(runtime.current,null);setTime(3025);runtime.targetCompletedCheck(target);assert.equal(runtime.current,null);
 });
 await test('clock rollback cannot rewind phases; new casts use independent start times',()=>{
  const {runtime,start,setTime,target}=setup();setTime(NaN);assert.equal(start(),false);setTime(1000);start();
  setTime(1500);assert.equal(runtime.targetPose(target).step,10);assert.equal(runtime.casterPose().step,13);
  setTime(1000);assert.equal(runtime.targetPose(target).step,10);setTime(NaN);assert.equal(runtime.casterPose().step,13);
  setTime(1500);start('two');assert.equal(runtime.casterPose().step,0);setTime(2000);assert.equal(runtime.casterPose().step,13);
 });
 await test('nine frozen caster directions, 20 alternating 50/25ms steps and 419-only 13-step target',()=>{
  const expected=[[6,5,4],[7,0,3],[0,1,2]];
  for(const dy of [-1,0,1])for(const dx of [-1,0,1]){
   const {runtime,target,start}=setup();target.ownerCell={x:100,y:100};target.targetCell={x:100+dx*8,y:100+dy*2};start();
   assert.deepEqual(runtime.casterPose(),{action:3,direction:expected[dy+1][dx+1],step:0});
   target.targetCell={x:0,y:0};target.actor.direction=0;runtime.retainTarget(target);assert.equal(runtime.casterPose().direction,expected[dy+1][dx+1]);assert.equal(runtime.targetPose(target).direction,6);
  }
  const {runtime,target,start,setTime}=setup();start();let elapsed=0;
  for(let step=0;step<20;step++){const duration=step%2?25:50;for(const offset of [0,duration-.001]){setTime(1000+elapsed+offset);assert.equal(runtime.casterPose().step,step)}elapsed+=duration}
  assert.equal(elapsed,750);setTime(1750);assert.equal(runtime.casterPose(),null);
  const b=setup();b.start();for(let step=0;step<13;step++)for(const offset of [0,49.999]){b.setTime(1000+step*50+offset);assert.equal(b.runtime.targetPose(b.target).step,step)}
  b.setTime(1650);assert.equal(b.runtime.targetPose(b.target),null);assert.notEqual(b.runtime.casterPose(),null);
  for(const [resource,steps] of [[420,13],[419,12],[419,undefined]]){const s=setup({resource});s.target.targetSteps=steps;assert.equal(s.start(),true);assert.equal(s.runtime.targetPose(s.target),null);assert.equal(s.runtime.draw(1,canvas(),s.target,camera),true)}
 });
 await test('death-before-success or later death never overrides death pose; movement cancellation is independent',()=>{
  const {runtime,target,start,setTime}=setup();target.dead=true;assert.equal(start(),true);assert.equal(runtime.targetPose(target),null);assert.equal(runtime.draw(1,canvas(),target,camera),true);
  target.dead=false;runtime.retainTarget(target);assert.equal(runtime.targetPose(target),null);
  start('two');assert.notEqual(runtime.targetPose(target),null);target.dead=true;runtime.retainTarget(target);assert.equal(runtime.targetPose(target),null);assert.notEqual(runtime.casterPose(),null);
  target.dead=false;start('three');runtime.cancelPose();assert.equal(runtime.casterPose(),null);assert.notEqual(runtime.targetPose(target),null);runtime.cancelTargetPose();assert.equal(runtime.targetPose(target),null);
  setTime(1200);runtime.retainTarget(target);assert.equal(runtime.casterPose(),null);assert.equal(runtime.targetPose(target),null);assert.equal(runtime.draw(4,canvas(),target,camera),true);
 });
 await test('draw follows same actor current feet and camera; target replacement/removal cannot inherit effect or audio',()=>{
  const {runtime,target,start,setTime}=setup();start();target.actor.pos={x:130,y:350};setTime(1200);runtime.retainTarget(target);
  for(const pass of [1,4]){const ctx=canvas();runtime.draw(pass,ctx,target,{x:10,y:20});const f=pass===1?frameSpecs[0][2]:frameSpecs[1][0];assert.deepEqual(ctx.writes,[[120+f[0],330+f[1],f[2],f[3]]])}
  for(const edit of [()=>null,b=>({...b,key:'4:17'}),b=>({...b,entry_generation:3}),b=>({...b,resource:420}),b=>({...b,actor:{...b.actor}})]){
   const s=setup();s.runtime.setSoundEnabled(true);s.start();const changed=edit(s.target);
   assert.equal(s.runtime.draw(1,canvas(),changed,camera),false);assert.equal(s.runtime.targetPose(changed),null);
   s.runtime.retainTarget(changed);assert.equal(s.runtime.current,null);assert.equal(s.audio.sounds[0].pauses,1);assert.equal(s.start(),false);
  }
 });
 await test('precise four-edge clipping, sparse writes, alpha preservation and no direction rotation',()=>{
  for(const [x,y,region] of [[-1,0,[0,0,79,111]],[0,-1,[0,0,80,110]],[350,0,[350,0,50,111]],[0,400,[0,400,80,50]]]){
   const s=setup();s.target.actor.pos={x:x-66,y:y+300};s.start();const ctx=canvas();s.runtime.draw(1,ctx,s.target,camera);assert.deepEqual(ctx.reads,[region]);
  }
  for(const pos of [{x:-1000,y:0},{x:1000,y:1000},{x:NaN,y:320}]){const s=setup();s.target.actor.pos=pos;s.start();const ctx=canvas();assert.equal(s.runtime.draw(1,ctx,s.target,camera),false);assert.equal(ctx.reads.length,0)}
  const asset=pack();asset.effects[0].frames[0].pixels=[[0,0,30,0x400],[1,0,30,0]];const s=setup({asset});s.start();const ctx=canvas(),i=(20*400+166)*4;ctx.data[i+3]=73;s.runtime.draw(1,ctx,s.target,camera);
  assert.equal(word(ctx.data,i),0x07df);assert.equal(ctx.data[i+3],73);assert.equal(word(ctx.data,i+4),0xffdf);assert.equal(word(ctx.data,i+8),0xffff);
  const black=canvas(400,450,0);s.runtime.draw(1,black,s.target,camera);assert.equal(word(black.data,i),0x0800);
 });
 await test('all 65536 RGB565 destination words retain keep30/0400 native overflow and low-green behavior',()=>{
  for(let base=0;base<65536;base+=8880){
   const asset=pack(),frame=asset.effects[0].frames[0];frame.pixels=[];const ctx=canvas(80,111);
   for(let n=0;n<Math.min(8880,65536-base);n++){frame.pixels.push([n%80,Math.floor(n/80),30,0x400]);setWord(ctx.data,n*4,base+n)}
   const s=setup({asset});s.target.actor.pos={x:-66,y:300};assert.equal(s.start(),true);s.runtime.draw(1,ctx,s.target,camera);
   for(let n=0;n<frame.pixels.length;n++){assert.equal(word(ctx.data,n*4),native(0x400,30,base+n));assert.equal(ctx.data[n*4+3],73)}
  }
 });
 await test('all 32x32x31 per-channel combinations and cross-channel OR carry vectors',()=>{
  const vectors=[];
  for(let keep=0;keep<=30;keep++)for(let source=0;source<32;source++)for(let dest=0;dest<32;dest++)vectors.push([(source<<10)|(source<<5)|source,keep,(dest<<11)|(dest<<6)|32|dest]);
  vectors.push([0x7fff,30,0xffff],[0x3ff,30,0xffff],[31,30,31],[0x3e0,30,0x7e0]);
  for(let base=0;base<vectors.length;base+=8880){const batch=vectors.slice(base,base+8880),asset=pack(),ctx=canvas(80,111);asset.effects[0].frames[0].pixels=batch.map(([source,keep,destination],n)=>{setWord(ctx.data,n*4,destination);return [n%80,Math.floor(n/80),keep,source]});const s=setup({asset});s.target.actor.pos={x:-66,y:300};s.start();s.runtime.draw(1,ctx,s.target,camera);batch.forEach(([source,keep,destination],n)=>assert.equal(word(ctx.data,n*4),native(source,keep,destination)))}
 });
 await test('unsupported profile, timing, hidden flags, anchors, audio and malformed pixels fail closed',()=>{
  const edits=[p=>p.profile='selfheal6-ef140-rgb565-v1',p=>p.schema_version=2,p=>p.tick_ms=50,p=>p.pixel_fields.pop(),p=>p.effects.reverse(),p=>p.effects.pop(),p=>p.sound.file='0010.wav',p=>p.sound.sample_frames=1,p=>p.sound.sha256='bad',p=>p.sound.trigger='impact',
   ...[0,1].flatMap(i=>[p=>p.effects[i].timer_calls_per_tick=3,p=>p.effects[i].ticks_per_step=1,p=>p.effects[i].attach=1,p=>p.effects[i].pass=3,p=>p.effects[i].direction=1,p=>p.effects[i].action=1,p=>p.effects[i].completion_step++,p=>p.effects[i].completion_frame=1,p=>p.effects[i].cleanup_rule='next_tick',p=>p.effects[i].offset=[0,85],p=>p.effects[i].steps[0].events[0]=10,p=>p.effects[i].steps[0].flags=0x10,p=>p.effects[i].steps[0].visible=!p.effects[i].steps[0].visible,p=>p.effects[i].frames[0].x++,p=>p.effects[i].frames[0].width++,p=>p.effects[i].frames.pop()]),
   ...[[0,0,31,0],[80,0,0,0],[0,111,0,0],[0,0,0,32768],[0,0,0,-1],[0,0,0,.5]].map(pixel=>p=>p.effects[0].frames[0].pixels=[pixel]),p=>p.effects[0].frames[0].pixels=[[0,0,0,0],[0,0,0,0]]];
  for(const edit of edits){const asset=pack();edit(asset);const s=setup({asset});s.runtime.setSoundEnabled(true);assert.equal(s.start(),false);assert.equal(s.audio.sounds.length,0)}
  assert.equal(setup({asset:null}).start(),false);
 });
 await test('0094 only at creation, user opt-in, volume, once-per-receipt and natural full playback',()=>{
  const s=setup();s.start();assert.equal(s.audio.sounds.length,0);s.runtime.setSoundEnabled(true);assert.equal(s.audio.sounds.length,0);
  assert.equal(s.runtime.setVolume(NaN),false);assert.equal(s.runtime.setVolume('1'),false);s.runtime.setVolume(2);assert.equal(s.runtime.volume,1);s.runtime.setVolume(-1);assert.equal(s.runtime.volume,0);s.runtime.setVolume(.4);
  s.start('two');const sound=s.audio.sounds[0];assert.equal(sound.url,'/assets/fireball/0094.wav');assert.equal(sound.volume,.4);assert.equal(sound.plays,1);assert.equal(sound.loop,false);assert.equal(s.start('two'),false);
  for(let t=1000;t<=3000;t+=25){s.setTime(t);s.runtime.targetCompletedCheck(s.target)}assert.equal(s.runtime.current,null);assert.equal(sound.pauses,0,'750/850/875ms never truncate an already playing 1.833787s sound');
  s.runtime.setVolume(.7);assert.equal(sound.volume,.7);sound.onended();assert.equal(s.runtime.sounds.size,0);
  s.start('three');s.runtime.setSoundEnabled(false);assert.equal(s.audio.sounds[1].pauses,1);assert.notEqual(s.runtime.casterPose(),null);
 });
 await test('reset/removal/destroy release resources and late play promises or callbacks cannot revive sound',async()=>{
  for(const stop of [s=>s.runtime.reset(null),s=>s.runtime.retainTarget(null),s=>s.runtime.destroy(),s=>s.runtime.setSoundEnabled(false)]){
   let resolve;const audio=audioHarness(()=>new Promise(r=>resolve=r)),s=setup({audio});s.runtime.setSoundEnabled(true);s.start();const sound=audio.sounds[0],playing=sound.onplaying,ended=sound.onended,error=sound.onerror;
   stop(s);assert.equal(sound.pauses,1);assert.equal(sound.currentTime,0);assert.equal(sound.onended,null);resolve();await new Promise(setImmediate);playing();ended();error();assert.equal(s.runtime.sounds.size,0);assert(sound.pauses>=2);
  }
 });
 await test('pending onset expires at primary completion; playing audio and newer casts keep independent lifetimes',async()=>{
  const resolves=[],audio=audioHarness(()=>new Promise(r=>resolves.push(r))),s=setup({audio});s.runtime.setSoundEnabled(true);s.start('playing');audio.sounds[0].onplaying();
  s.setTime(1100);s.start('pending');s.setTime(1200);s.start('latest');s.setTime(1949.999);s.runtime.casterPose();assert.equal(audio.sounds[1].pauses,0);
  s.setTime(1950);resolves[1]();await new Promise(setImmediate);assert.equal(audio.sounds[1].pauses,1);assert.equal(audio.sounds[0].pauses,0);assert.equal(audio.sounds[2].pauses,0);
  resolves[2]();await new Promise(setImmediate);s.setTime(4000);s.runtime.casterPose();assert.equal(audio.sounds[2].pauses,0);assert.equal(audio.sounds[0].pauses,0);s.runtime.retainTarget(null);assert.equal(s.runtime.sounds.size,0);
  const late=setup({audio:audioHarness(()=>undefined)});late.runtime.setSoundEnabled(true);late.start();late.setTime(1850);late.audio.sounds[0].onplaying();assert.equal(late.runtime.sounds.size,0);
 });
 await test('unavailable, throwing, rejected or errored audio never changes accepted presentation',async()=>{
  for(const factory of [()=>null,()=>({}),()=>{throw Error('device')},audioHarness(()=>{throw Error('blocked')}).audioFactory,audioHarness(()=>Promise.reject(Error('blocked'))).audioFactory]){
   const s=setup({audio:{audioFactory:factory,sounds:[]}});s.runtime.setSoundEnabled(true);assert.equal(s.start(),true);await new Promise(setImmediate);assert.equal(s.runtime.sounds.size,0);assert.equal(s.runtime.casterPose().step,0);assert.equal(s.start(),false);
  }
  const s=setup();s.runtime.setSoundEnabled(true);s.start();s.audio.sounds[0].onerror();assert.equal(s.runtime.sounds.size,0);assert.equal(s.runtime.casterPose().step,0);
 });
 if(process.argv[2])await test('archived T738 exact source pack: 11 frame hashes, 89347 writes and full-frame RGB565 render oracle',()=>{
  const path=require('node:path'),dir=process.argv[2],bytes=fs.readFileSync(path.join(dir,'fireball-assets.js')),manifest=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json'),'utf8'));
  assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),manifest.output_sha256['fireball-assets.js']);
  const sandbox={window:{},module:{exports:{}}};vm.runInNewContext(bytes.toString(),sandbox);const asset=sandbox.window.LRMM_FIREBALL_ASSETS;
  assert.deepEqual(json(asset.source_sha256),manifest.source_sha256);assert.equal(asset.sound.sha256,manifest.output_sha256['0094.wav']);
  const s=setup({asset});assert.equal(s.start(),true);let total=0,overflow=0;
  for(const [index,effect] of asset.effects.entries())for(const [f,frame] of effect.frames.entries()){
   const digest=crypto.createHash('sha256');for(const [x,y,keep,color] of frame.pixels){const row=Buffer.alloc(7);row.writeUInt16LE(x);row.writeUInt16LE(y,2);row.writeUInt8(keep,4);row.writeUInt16LE(color,5);digest.update(row);total++;if(keep===30&&color===0x400)overflow++}
   assert.equal(digest.digest('hex'),effect.metadata.decoded_frame_sha256[f]);
   // One new cast per frame avoids rewind; compare every sparse and untouched pixel.
   const step=effect.steps.findIndex(st=>st.frame===f&&st.visible),r=setup({asset}),ctx=canvas(frame.width,frame.height),expected=new Uint8ClampedArray(ctx.data);
   r.target.actor.pos={x:-frame.x,y:-frame.y};r.start();r.setTime(1000+step*(index?25:50));
   for(const [x,y,keep,color] of frame.pixels){const i=(y*frame.width+x)*4,result=native(color,keep,0xffff),rr=result>>11,g=(result>>5)&63,b=result&31;expected.set([(rr<<3)|(rr>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),255],i)}
   assert.equal(r.runtime.draw(effect.pass,ctx,r.target,camera),true);assert.deepEqual(ctx.data,expected);
  }
  assert.equal(total,89347);assert.equal(overflow,11662);
 });
 console.log(`Fireball presentation: ${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
