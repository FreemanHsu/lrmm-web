const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const sandbox={window:{LowFireballPresentation:require('../../web/low-fireball-presentation.js')},performance:{now:()=>0}};
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/selfheal-presentation.js','utf8'),sandbox);
const Presentation=sandbox.window.SelfHealPresentation;
const json=value=>JSON.parse(JSON.stringify(value));
function pack(){return {
 profile:'selfheal6-ef140-rgb565-v1',schema_version:1,tick_ms:25,ticks_per_step:2,completion_step:41,cleanup_next_tick:true,offset:[0,0],
 steps:Array.from({length:42},(_,i)=>Math.floor(i/2)),
 frames:Array.from({length:21},(_,i)=>({x:0,y:0,width:1,height:1,pixels:[[0,0,0,i<<10]]})),
 actor:{type:0,action:3,direction:0,step_ms:Array.from({length:20},(_,i)=>i%2?25:50)},
 sound:{id:95,url:'0095.wav',sample_rate:22050,sample_frames:49376,channels:2,sample_width:2}
}}
function canvas(width=1,height=1,bytes){
 const data=bytes||new Uint8ClampedArray(width*height*4).fill(255),reads=[],writes=[];
 return {canvas:{width,height},data,reads,writes,
  getImageData(x,y,w,h){
   assert(x>=0&&y>=0&&x+w<=width&&y+h<=height);reads.push([x,y,w,h]);
   const region={width:w,height:h,data:new Uint8ClampedArray(w*h*4)};
   for(let row=0;row<h;row++)region.data.set(data.subarray(((row+y)*width+x)*4,((row+y)*width+x+w)*4),row*w*4);
   return region;
  },
  putImageData(region,x,y){writes.push([x,y,region.width,region.height]);for(let row=0;row<region.height;row++)data.set(region.data.subarray(row*region.width*4,(row+1)*region.width*4),((row+y)*width+x)*4)}
 };
}
const point={x:0,y:0};
const confirmed=(id='one',extra={})=>({kind:'self_heal',skill:6,level:5,target:'self',status:'confirmed',request_id:id,...extra});
function setup(asset=pack(),options={}){
 let time=1000;const context={epoch:1,stream:1},runtime=new Presentation(asset,{now:()=>time,...options});runtime.reset(context);
 return {runtime,context,setTime:value=>time=value,start:(id='one',extra={})=>runtime.observe(confirmed(id,extra),context)};
}
let groups=0;
async function test(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await test('healing uses only the frozen caster type and the matching verified clip',()=>{
  for(const type of [0,1,2,3]){
   const {runtime,start,context,setTime}=setup();
   context.world={player:{type}};assert(start());
   const ticks=type<2?30:32;
   const steps=Array.from({length:type<2?20:21},(_,i)=>({tile:i,ms:i%2?25:50}));
   const clip={action:3,direction:0,duration_ms:ticks*25,steps};
   const atlas={character_type:type,clips:[clip]};
   const changed=(type+1)%4;
   context.world.player.type=changed;
   assert.equal(runtime.pose(changed,{...atlas,character_type:changed}),null);
   assert.equal(runtime.pose(type,null),null);
   assert.equal(runtime.poseAt(1,type,{...atlas,clips:[{...clip,direction:1}]}),null);
   context.world.player.type=type;
   for(let t=0;t<=ticks;t++){
    setTime(1000+t*25);
    assert.deepEqual(runtime.pose(type,atlas),runtime.poseAt(t,type,atlas));
    assert.equal(runtime.pose(type,atlas)?.step,t===ticks?undefined:2*Math.floor(t/3)+Number(t%3===2));
   }
   assert(runtime.current);runtime.destroy();
   assert.equal(runtime.poseAt(0,type,atlas),null);
  }
 });
 await test('spectator frame sampling never grants an owner cast, sound or tick',()=>{
  const {runtime,start}=setup();
  const ctx=canvas();
  for(const invalid of [-1,83,0.2,NaN,null,true]){
   assert.equal(runtime.poseAt(invalid),null);runtime.drawAt(invalid,ctx,point,point);
  }
  assert.equal(ctx.writes.length,0);
  for(let i=0;i<83;i++){
   runtime.drawAt(i,ctx,point,point);
   assert.equal(!!runtime.poseAt(i),i<30);
  }
  assert.equal(ctx.writes.length,83);assert.equal(runtime.current,null);
  assert.equal(runtime.seen.size,0);assert.equal(runtime.sounds.size,0);
  assert.ok(start());runtime.drawAt(60,ctx,point,point);
  assert.equal(runtime.pose().step,0);
 });
 await test('confirmation, exact skill/level, request IDs and strict context gate',()=>{
  const {runtime,context,start}=setup();
  assert.equal(runtime.observe(confirmed(),{...context}),false);
  assert.equal(runtime.observe(confirmed(),null),false);
  for(const operation of [null,{},confirmed('',{}),confirmed(' ',{}),confirmed(1),...['pending','rejected','unconfirmed','conflict'].map(status=>confirmed('one',{status})),confirmed('one',{kind:'attack'}),confirmed('one',{skill:7}),confirmed('one',{level:4}),confirmed('one',{skill:'6'}),confirmed('one',{prior_session:true})])assert.equal(runtime.observe(operation,context),false);
  assert.equal(start(),true);assert.equal(start(),false);
  runtime.reset(context);assert.equal(start(),false,'same-context reset cannot replay');
  const next={epoch:2};runtime.reset(next);assert.equal(runtime.observe(confirmed('two'),context),false);assert.equal(runtime.observe(confirmed('two'),next),true);
  runtime.reset(null);assert.equal(runtime.observe(confirmed('three'),null),false);assert.equal(runtime.pose(),null);
  runtime.destroy();runtime.reset(context);assert.equal(start('four'),false);assert.equal(runtime.pose(),null);
 });
 await test('request retention fails closed after shared 256-ID session bound',()=>{
  const {runtime,start}=setup();for(let i=0;i<256;i++)assert.equal(start(String(i)),true);
  assert.equal(start('256'),false);assert.equal(start('0'),false);assert.equal(runtime.seen.size,256);
 });
 await test('every 25ms tick and adjacent boundary through reset frame and deletion',()=>{
  for(let tick=0;tick<=84;tick++)for(const delta of [-0.001,0,0.001]){
   const elapsed=tick*25+delta;if(elapsed<0)continue;
   const {runtime,start,setTime}=setup();start();setTime(1000+elapsed);
   const ctx=canvas();runtime.draw(ctx,point,point);
   const actualTick=Math.floor(elapsed/25);
   if(actualTick>=83){assert.equal(ctx.writes.length,0);assert.equal(runtime.current,null);continue}
   const frame=actualTick>=82?0:Math.floor(actualTick/4);
   assert.equal(ctx.data[0],(frame<<3)|(frame>>2),`frame at ${elapsed}`);
  }
 });
 await test('20 actor steps alternate 50/25ms, end at 750ms, cancellation persists',()=>{
  const {runtime,start,setTime}=setup();start();let elapsed=0;
  for(let step=0;step<20;step++){
   const duration=step%2?25:50;
   for(const offset of [0,duration-0.001]){setTime(1000+elapsed+offset);assert.deepEqual(json(runtime.pose()),{action:3,direction:0,step})}
   elapsed+=duration;
  }
  assert.equal(elapsed,750);setTime(1750);assert.equal(runtime.pose(),null);
  start('two');runtime.cancelPose();assert.equal(runtime.pose(),null);setTime(1800);assert.equal(runtime.pose(),null);
  const ctx=canvas();runtime.draw(ctx,point,point);assert.equal(ctx.writes.length,1,'cancelPose leaves effect running');
  start('three');assert.equal(runtime.pose().step,0);
 });
 await test('each confirmation owns its phase; clock rollback never rewinds or resurrects',()=>{
  const {runtime,start,setTime}=setup();start();setTime(1500);assert.equal(runtime.pose().step,13);
  start('second');assert.equal(runtime.pose().step,0);setTime(1550);assert.equal(runtime.pose().step,1);
  setTime(1501);assert.equal(runtime.pose().step,1);setTime(NaN);assert.equal(runtime.pose().step,1);
  setTime(3575);assert.equal(runtime.pose(),null);setTime(1500);assert.equal(runtime.pose(),null);
  setTime(Infinity);assert.equal(start('third'),false);setTime(4000);assert.equal(start('third'),true);
 });
 await test('RGB565 known vectors, missing pixels and alpha preservation',()=>{
  const asset=pack();asset.frames[0]={x:0,y:0,width:4,height:1,pixels:[[0,0,28,0x21],[1,0,29,0],[2,0,30,0]]};
  const {runtime,start}=setup(asset);start();const ctx=canvas(4,1);ctx.data[3]=123;runtime.draw(ctx,point,point);
  assert.deepEqual([...ctx.data],[231,235,239,123,239,235,239,255,255,251,255,255,255,255,255,255]);
 });
 await test('all 65,536 destination words: keep30 is exact dest & 0xffdf',()=>{
  const asset=pack(),pixels=[],bytes=new Uint8ClampedArray(65536*4);
  for(let word=0;word<65536;word++){
   pixels.push([word%256,Math.floor(word/256),30,0]);
   const r=word>>11,g=(word>>5)&63,b=word&31;
   bytes.set([(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),255],word*4);
  }
  asset.frames[0]={x:0,y:0,width:256,height:256,pixels};const {runtime,start}=setup(asset);assert.equal(start(),true);
  const ctx=canvas(256,256,bytes);runtime.draw(ctx,point,point);
  for(let word=0;word<65536;word++){const i=word*4,result=((bytes[i]>>3)<<11)|((bytes[i+1]>>2)<<5)|(bytes[i+2]>>3);assert.equal(result,word&0xffdf)}
 });
 await test('every valid keep/source contribution against all 32 channel levels',()=>{
  const asset=pack(),pixels=[],expected=[],bytes=[];
  for(let keep=0;keep<=30;keep++)for(let source=0;source<=31-Math.floor(31*keep/30);source++)for(let dest=0;dest<32;dest++){
   const index=pixels.length;pixels.push([index,0,keep,(source<<10)|(source<<5)|source]);
   const r=(dest<<3)|(dest>>2),g=dest*2+1;bytes.push(r,(g<<2)|(g>>4),r,255);
   const channel=source+Math.floor(dest*keep/30);expected.push((channel<<11)|(channel<<6)|channel);
  }
  asset.frames[0]={x:0,y:0,width:pixels.length,height:1,pixels};const {runtime,start}=setup(asset);assert.equal(start(),true);
  const ctx=canvas(pixels.length,1,new Uint8ClampedArray(bytes));runtime.draw(ctx,point,point);
  for(let n=0;n<expected.length;n++){const i=n*4;assert.equal(((ctx.data[i]>>3)<<11)|((ctx.data[i+1]>>2)<<5)|(ctx.data[i+2]>>3),expected[n])}
 });
 await test('AN anchor and current target/camera position, four-edge clipping and offscreen',()=>{
  const asset=pack();asset.frames[0]={x:-36,y:-174,width:71,height:71,pixels:[[0,0,0,31],[70,70,0,31],[1,1,0,31]]};
  const {runtime,start}=setup(asset);start();
  let ctx=canvas(100,100);runtime.draw(ctx,{x:46.4,y:194.4},{x:10,y:20});assert.deepEqual(ctx.reads,[[0,0,71,71]]);assert.equal(ctx.data[2],255);assert.equal(ctx.data[0],0);
  for(const [x,y,expected] of [[35,174,[0,0,70,71]],[36,173,[0,0,71,70]],[66,174,[30,0,70,71]],[36,204,[0,30,71,70]]]){
   ctx=canvas(100,100);runtime.draw(ctx,{x,y},point);assert.deepEqual(ctx.reads,[expected]);
  }
  for(const position of [{x:-100,y:0},{x:1000,y:1000},{x:NaN,y:0}]){ctx=canvas();runtime.draw(ctx,position,point);assert.equal(ctx.reads.length,0)}
 });
 await test('narrow profile rejects unsupported timing, actor, sound and malformed pixels',()=>{
  const mutations=[p=>p.profile='es017-rgb565-v1',p=>p.schema_version=2,p=>p.tick_ms=50,p=>p.ticks_per_step=1,p=>p.completion_step=42,p=>p.cleanup_next_tick=false,p=>p.offset=[0,85],p=>p.steps[41]=19,p=>p.frames.pop(),p=>p.actor.type=1,p=>p.actor.step_ms[0]=25,p=>p.sound.url='0121.wav',p=>p.sound.sample_frames=1,p=>p.frames[0].pixels=[[0,0,31,0]],p=>p.frames[0].pixels=[[0,0,30,1]],p=>p.frames[0].pixels=[[1,0,0,0]],p=>p.frames[0].pixels=[[0,0,0,65535]],p=>p.frames[0].x=0.5];
  for(const mutate of mutations){const asset=pack();mutate(asset);assert.equal(setup(asset).start(),false)}
  assert.equal(setup(null).start(),false);
 });
 function audioHarness(play=sound=>sound.onplaying()){const sounds=[];return {sounds,audioFactory:url=>{const sound={url,volume:1,currentTime:1,pauses:0,plays:0,play(){this.plays++;return play(this)},pause(){this.pauses++}};sounds.push(sound);return sound}}}
 await test('audio default-off, bounded settings, once per request and independent lifetime',()=>{
  const audio=audioHarness(),{runtime,start,setTime}=setup(pack(),{...audio,baseUrl:'/assets/heal/'});
  start();assert.equal(audio.sounds.length,0);runtime.setSoundEnabled(true);assert.equal(audio.sounds.length,0,'enable is not a replay');
  runtime.setVolume(9);assert.equal(runtime.volume,1);runtime.setVolume(-9);assert.equal(runtime.volume,0);assert.equal(runtime.setVolume(NaN),false);assert.equal(runtime.setVolume('1'),false);
  runtime.setVolume(.4);start('two');const sound=audio.sounds[0];assert.equal(sound.url,'/assets/heal/0095.wav');assert.equal(sound.volume,.4);assert.equal(sound.loop,false);
  assert.equal(start('two'),false);assert.equal(sound.plays,1);runtime.setVolume(.7);assert.equal(sound.volume,.7);
  for(const time of [1750,3050,3075,3239.274]){setTime(time);runtime.draw(canvas(),point,point);assert.equal(sound.pauses,0,'effect/pose ending cannot truncate the 2.239s sound')}
  sound.onended();assert.equal(runtime.sounds.size,0);assert.equal(sound.pauses,0);assert.equal(sound.onended,null);
  start('three');runtime.setSoundEnabled(false);assert.equal(audio.sounds[1].pauses,1);assert.equal(runtime.sounds.size,0);assert.notEqual(runtime.pose(),null);
 });
 await test('audio reset/destroy, stale callbacks and delayed play resolution stay isolated',async()=>{
  let resolvePlay;const audio=audioHarness(()=>new Promise(resolve=>resolvePlay=resolve));
  const {runtime,context,start}=setup(pack(),audio);runtime.setSoundEnabled(true);start();const old=audio.sounds[0],staleEnded=old.onended,staleError=old.onerror,resolveOld=resolvePlay;
  runtime.reset(context);assert.equal(old.pauses,1);assert.equal(old.currentTime,0);assert.equal(old.onended,null);assert.equal(runtime.pose(),null);
  start('two');const fresh=audio.sounds[1];staleEnded();staleError();resolveOld();await Promise.resolve();await Promise.resolve();
  assert.equal(fresh.pauses,0);assert.equal(runtime.sounds.size,1);assert(old.pauses>=2);
  runtime.destroy();assert.equal(fresh.pauses,1);resolvePlay();await Promise.resolve();assert.equal(runtime.sounds.size,0);
 });
 await test('audio rejected/throwing/unavailable/error never changes accepted visual result',async()=>{
  for(const audioFactory of [()=>{throw Error('no device')},()=>null,()=>({}),...[
   ()=>{throw Error('blocked')},()=>Promise.reject(Error('blocked'))
  ].map(play=>audioHarness(play).audioFactory)]){
   const {runtime,start}=setup(pack(),{audioFactory});runtime.setSoundEnabled(true);assert.equal(start(),true);await new Promise(setImmediate);assert.equal(runtime.sounds.size,0);assert.equal(runtime.pose().step,0);assert.equal(start(),false);
  }
  const audio=audioHarness(),{runtime,start}=setup(pack(),audio);runtime.setSoundEnabled(true);start();audio.sounds[0].onerror();assert.equal(runtime.sounds.size,0);assert.equal(runtime.pose().step,0);
 });
 await test('same-context pending audio expires at 2075ms and late resolve/playing cannot revive it',async()=>{
  for(const withTick of [false,true]){
   let resolvePlay;const audio=audioHarness(()=>new Promise(resolve=>resolvePlay=resolve));
   const {runtime,start,setTime}=setup(pack(),audio);runtime.setSoundEnabled(true);start();
   const sound=audio.sounds[0],latePlaying=sound.onplaying;
   setTime(3074.999);runtime.draw(canvas(),point,point);assert.equal(sound.pauses,0);assert.equal(runtime.sounds.size,1);
   setTime(3075);
   if(withTick){runtime.draw(canvas(),point,point);assert.equal(sound.pauses,1);assert.equal(runtime.sounds.size,0);assert.equal(sound.onplaying,null)}
   resolvePlay();await new Promise(setImmediate);assert.equal(runtime.sounds.size,0);assert(sound.pauses>=1);
   const pauses=sound.pauses;setTime(9000);latePlaying();assert.equal(sound.pauses,pauses+1);assert.equal(sound.currentTime,0);assert.equal(runtime.sounds.size,0);
  }
  const audio=audioHarness(()=>undefined),{runtime,start,setTime}=setup(pack(),audio);runtime.setSoundEnabled(true);start();
  setTime(3075);audio.sounds[0].onplaying();assert.equal(runtime.sounds.size,0);assert.equal(audio.sounds[0].pauses,1,'late playing without promise or render is rejected');
 });
 await test('playing event or timely play resolution preserves full sound beyond effect expiry',async()=>{
  for(const signal of ['playing','resolved']){
   let resolvePlay;const audio=audioHarness(()=>new Promise(resolve=>resolvePlay=resolve));
   const {runtime,start,setTime}=setup(pack(),audio);runtime.setSoundEnabled(true);start();const sound=audio.sounds[0];
   setTime(3074.999);
   if(signal==='playing')sound.onplaying();else{resolvePlay();await new Promise(setImmediate)}
   setTime(3075);runtime.draw(canvas(),point,point);assert.equal(sound.pauses,0);assert.equal(runtime.sounds.size,1);
   setTime(4000);resolvePlay();await new Promise(setImmediate);assert.equal(sound.pauses,0,'a late promise does not expire a sound already started by playing');
   setTime(5314.273);runtime.draw(canvas(),point,point);assert.equal(sound.pauses,0,'allow the full 2.239s after actual start');
   sound.onended();assert.equal(runtime.sounds.size,0);assert.equal(runtime.soundStates.size,0);
  }
 });
 await test('new casts preserve older playing audio and do not extend older pending audio deadline',async()=>{
  const resolves=[],audio=audioHarness(()=>new Promise(resolve=>resolves.push(resolve)));
  const {runtime,start,setTime}=setup(pack(),audio);runtime.setSoundEnabled(true);start('playing');const playing=audio.sounds[0];playing.onplaying();
  setTime(1100);start('pending');const pending=audio.sounds[1];
  setTime(1200);start('latest');const latest=audio.sounds[2];
  setTime(3174.999);runtime.pose();assert.equal(pending.pauses,0);
  setTime(3175);runtime.pose();assert.equal(pending.pauses,1);assert.equal(playing.pauses,0);assert.equal(latest.pauses,0);
  resolves[1]();await new Promise(setImmediate);assert.equal(playing.pauses,0);assert.equal(latest.pauses,0);assert.equal(runtime.sounds.size,2);
  resolves[2]();await new Promise(setImmediate);setTime(3275);runtime.draw(canvas(),point,point);assert.equal(latest.pauses,0);assert.equal(playing.pauses,0);
  runtime.reset(null);assert.equal(runtime.sounds.size,0);assert.equal(runtime.soundStates.size,0);assert.equal(playing.pauses,1);assert.equal(latest.pauses,1);
 });
 console.log(`Self-heal presentation: ${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
