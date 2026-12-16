const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const sandbox={window:{LowFireballPresentation:require('../../web/low-fireball-presentation.js')},performance:{now:()=>0}};
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/self-evasion-presentation.js','utf8'),sandbox);
const Presentation=sandbox.window.SelfEvasionPresentation;
const json=value=>JSON.parse(JSON.stringify(value));
function pack(){return {
 profile:'evasion1-ef413-rgb565-or-v1',schema_version:1,skill:1,level:1,tick_ms:25,ticks_per_step:2,completion_step:20,cleanup_next_tick:true,offset:[0,0],
 steps:Array.from({length:21},(_,i)=>i),
 frames:Array.from({length:21},(_,i)=>i?{x:0,y:0,width:1,height:1,pixels:[[0,0,0,i<<10]]}:{x:-400,y:-300,width:0,height:0,pixels:[]}),
 actor:{type:0,action:3,direction:0,step_ms:Array.from({length:20},(_,i)=>i%2?25:50)},
 sound:{id:88,url:'0088.wav',sample_rate:22050,sample_frames:30749,channels:2,sample_width:2}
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
const confirmed=(id='one',extra={})=>({kind:'self_evasion',skill:1,level:1,target:'self',status:'confirmed',request_id:id,epoch:1,mp_observed:true,success_observed:true,effect_observed:true,raw_result:1,expected:{mp:20,cost:7,effect:1},...extra});
function setup(asset=pack(),options={}){
 let time=1000;const context={epoch:1,stream:1},runtime=new Presentation(asset,{now:()=>time,...options});runtime.reset(context);
 return {runtime,context,setTime:value=>time=value,start:(id='one',extra={})=>runtime.observe(confirmed(id,extra),context)};
}
let groups=0;
async function test(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await test('four verified cast clips are bound to the role observed at confirmation',()=>{
  for(const type of [0,1,2,3]){
   const {runtime,start,context,setTime}=setup();
   context.world={player:{type}};
   assert(start('dodge',{kind:'self_effect',level:2,expected:{mp:60,cost:12,effect:1}}));
   const ticks=type<2?30:32;
   const steps=Array.from({length:type<2?20:21},(_,i)=>({tile:i,ms:i%2?25:50}));
   const clip={action:3,direction:0,duration_ms:ticks*25,steps};
   const atlas={character_type:type,clips:[clip]};
   const changed=(type+1)%4;
   context.world.player.type=changed;
   assert.equal(runtime.pose(changed,{...atlas,character_type:changed}),null);
   assert.equal(runtime.poseAt(1,type,null),null);
   assert.equal(runtime.poseAt(1,type,{...atlas,clips:[{...clip,direction:1}]}),null);
   context.world.player.type=type;
   for(let t=0;t<=ticks;t++){
    setTime(1000+t*25);
    assert.deepEqual(runtime.pose(type,atlas),runtime.poseAt(t,type,atlas));
    assert.equal(runtime.pose(type,atlas)?.step,t===ticks?undefined:2*Math.floor(t/3)+Number(t%3===2));
   }
   assert(runtime.current);
   assert(start('walk'));runtime.cancelPose();
   assert.equal(runtime.pose(type,atlas),null);
   assert.ok(runtime.poseAt(0,type,atlas));
   runtime.destroy();assert.equal(runtime.poseAt(0,type,atlas),null);
  }
 });
 await test('new self-effect endpoint preserves legacy1lv1 and rejects mismatched level/cost and snapshot replay',()=>{
  const a=setup();assert.equal(a.start('family-one',{kind:'self_effect'}),true);assert.ok(a.runtime.pose());
  for(const other of [{skill:2},{level:2}]){const b=setup();assert.equal(b.start('other',{kind:'self_effect',...other}),false)}
  const b=setup(),op=confirmed('snapshot',{kind:'self_effect'}),context={epoch:1,world:{skill_operation:op}};
  b.runtime.reset(context);assert.equal(b.runtime.observe(op,context),false);
 });
 await test('T701 original level mappings accept only exact three confirmed cost/effect tuples',()=>{
  const evidence=JSON.parse(fs.readFileSync(__dirname+'/../../docs/evidence/t701-evasion-level-presentation.json','utf8'));
  assert.deepEqual(evidence.supported.map(p=>[p.skill,p.level,p.mp_cost,p.effect,p.resource,p.sound,p.action]),
   [[1,1,7,1,413,88,3],[1,2,12,1,413,88,3],[1,3,18,1,413,88,3]]);
  for(const p of evidence.supported){
   const rows=evidence.scripts[p.script].rows;
   assert.equal(Number(evidence.skillinfo.rows[0][2+p.level]),p.script);
   assert.deepEqual(rows.slice(1),evidence.scripts[100].rows.slice(1));
   assert.equal(Number(rows[0][11]),p.mp_cost);
   const extra={kind:'self_effect',level:p.level,expected:{mp:p.mp_cost,cost:p.mp_cost,effect:1}};
   for(const change of [{expected:{...extra.expected,mp:p.mp_cost-1}},
    {expected:{...extra.expected,mp:65536}},{expected:{...extra.expected,mp:'20'}},
    {expected:{...extra.expected,cost:p.mp_cost+1}},{expected:{...extra.expected,cost:String(p.mp_cost)}},
    {expected:{...extra.expected,effect:2}},{skill:2},{skill:3},{skill:7},
    {level:String(p.level)},{level:true},{level:0},{level:4},{level:5},{level:6},{level:7},
    {level:NaN},{level:Infinity},{level:1.5},{status:'pending'},{prior_session:true},
    ...['mp_observed','success_observed','effect_observed'].map(key=>({[key]:false}))]){
    const a=setup();assert.equal(a.start('candidate',{...extra,...change}),false);assert.equal(a.runtime.current,null);
   }
   const a=setup();assert.equal(a.start('candidate',extra),true);assert.equal(a.start('candidate',extra),false);
   if(p.level>1)assert.equal(setup().start('legacy',{...extra,kind:'self_evasion'}),false);
  }
 });
 await test('levels2/3 preserve every visual tick, pose cancellation, audio and cleanup of level1',()=>{
  for(const [level,cost] of [[2,12],[3,18]]){
   const base=setup(),audio=audioHarness(),a=setup(pack(),audio);
   a.runtime.setSoundEnabled(true);a.runtime.setVolume(.35);
   assert.equal(a.start('cast',{kind:'self_effect',level,expected:{mp:20,cost,effect:1}}),true);base.start();
   assert.equal(audio.sounds.length,1);assert.equal(audio.sounds[0].url,'evasion/0088.wav');
   assert.equal(audio.sounds[0].volume,.35);audio.sounds[0].onplaying();
   for(let tick=0;tick<=42;tick++){
    a.setTime(1000+tick*25);base.setTime(1000+tick*25);
    if(tick===10){a.runtime.cancelPose();base.runtime.cancelPose()}
    assert.deepEqual(json(a.runtime.pose()),json(base.runtime.pose()));
    const actual=canvas(),original=canvas();a.runtime.draw(actual,point,point);base.runtime.draw(original,point,point);
    assert.deepEqual(actual.data,original.data);assert.deepEqual(actual.writes,original.writes);
   }
   assert.equal(a.runtime.current,null);assert.equal(audio.sounds[0].pauses,0,'playing audio outlives visuals');
   a.runtime.reset(null);assert.equal(audio.sounds[0].pauses,1);assert.equal(audio.sounds[0].currentTime,0);
  }
 });
 await test('levels2/3 restored terminal receipts never replay and authoritative world stays unchanged',()=>{
  for(const [level,cost] of [[2,12],[3,18]])for(const status of ['confirmed','unconfirmed','conflict']){
   const op=confirmed('history',{kind:'self_effect',level,status,expected:{mp:20,cost,effect:1}});
   const world={skill_operation:op,skill_effects:{effects:[{skill:1,effect:1}]},player:{stats:[20]}};
   const before=json(world),audio=audioHarness(),a=setup(pack(),audio),context={epoch:1,world};
   a.runtime.setSoundEnabled(true);a.runtime.reset(context);
   assert.equal(a.runtime.observe({...op,status:'confirmed'},context),false);
   assert.equal(audio.sounds.length,0);assert.equal(a.runtime.pose(),null);
   assert.equal(a.runtime.observe({...op,status:'confirmed',request_id:'fresh'},context),true);
   a.setTime(10000);a.runtime.draw(canvas(),point,point);assert.equal(a.runtime.current,null);
   assert.deepEqual(world,before,'visual expiry cannot remove authoritative effect or change MP');
   a.runtime.reset(null);assert.equal(audio.sounds[0].pauses,1);
  }
 });
 await test('confirmation, exact skill/level, request IDs and strict context gate',()=>{
  const {runtime,context,start}=setup();
  assert.equal(runtime.observe(confirmed(),{...context}),false);
  assert.equal(runtime.observe(confirmed(),null),false);
  for(const operation of [null,{},confirmed('',{}),confirmed(' ',{}),confirmed(1),...['pending','rejected','unconfirmed','conflict'].map(status=>confirmed('one',{status})),confirmed('one',{kind:'attack'}),confirmed('one',{skill:7}),confirmed('one',{level:4}),confirmed('one',{skill:'6'}),confirmed('one',{prior_session:true})])assert.equal(runtime.observe(operation,context),false);
  assert.equal(start(),true);assert.equal(start(),false);
  runtime.reset(context);assert.equal(start(),false,'same-context reset cannot replay');
  const next={epoch:2};runtime.reset(next);assert.equal(runtime.observe(confirmed('two'),context),false);assert.equal(runtime.observe(confirmed('two',{epoch:2}),next),true);
  runtime.reset(null);assert.equal(runtime.observe(confirmed('three'),null),false);assert.equal(runtime.pose(),null);
  runtime.destroy();runtime.reset(context);assert.equal(start('four'),false);assert.equal(runtime.pose(),null);
 });
 await test('only a matching epoch and all three authoritative confirmations can start',()=>{
  const {runtime,context,start}=setup();
  const invalid=[{target:'other'},{epoch:2},{epoch:'1'},{raw_result:0},{raw_result:2},{raw_result:undefined},{prior_session:'false'},
   ...['mp_observed','success_observed','effect_observed'].flatMap(key=>[false,1,undefined].map(value=>({[key]:value}))),
   {expected:undefined},{expected:{mp:6,cost:7,effect:1}},{expected:{mp:20,cost:6,effect:1}},{expected:{mp:20,cost:7,effect:2}}];
  for(const extra of invalid){assert.equal(start('one',extra),false);assert.equal(runtime.current,null)}
  for(const request_id of ['a b','a/b','x'.repeat(81)])assert.equal(start(request_id),false);
  assert.equal(runtime.observe({type:'skill_effects',state:{effects:[{skill:1,effect:1}]}},context),false);
  assert.equal(runtime.observe({packet:45,skill:1,effect:1},context),false);
  assert.equal(runtime.observe({packet:66,effects:[{skill:1,effect:1}]},context),false);
  assert.equal(start(),true,'rejected candidates do not consume the request ID');
 });
 await test('snapshot terminal history and old contexts never replay or mutate authoritative state',()=>{
  for(const status of ['confirmed','unconfirmed','conflict']){
   const audio=audioHarness(),{runtime,context}=setup(pack(),audio);runtime.setSoundEnabled(true);
   const world={skill_operation:confirmed('snapshot',{status}),skill_effects:{effects:[{skill:1,effect:1}]},player:{stats:[20]}};
   const before=json(world),next={epoch:1,stream:2,world};runtime.reset(next);
   assert.equal(runtime.pose(),null);assert.equal(audio.sounds.length,0);
   assert.equal(runtime.observe(confirmed('snapshot'),next),false);
   assert.equal(runtime.observe(confirmed('fresh'),context),false);
   assert.equal(runtime.observe(confirmed('fresh'),next),true);
   runtime.cancelPose();runtime.reset(null);assert.deepEqual(world,before);
   const restored={epoch:2,stream:3,world};runtime.reset(restored);
   assert.equal(runtime.observe(confirmed('fresh'),restored),false,'old epoch receipt cannot bind to a new context');
   assert.equal(runtime.observe(confirmed('snapshot',{epoch:2}),restored),false,'snapshot terminal remains suppressed on restoration');
  }
  const {runtime}=setup(),pending={epoch:1,world:{skill_operation:confirmed('pending',{status:'pending'})}};
  runtime.reset(pending);assert.equal(runtime.observe(confirmed('pending'),pending),true,'new terminal event after pending snapshot may play');
 });
 await test('request retention fails closed after shared 256-ID session bound',()=>{
  const {runtime,start}=setup();for(let i=0;i<256;i++)assert.equal(start(String(i)),true);
  assert.equal(start('256'),false);assert.equal(start('0'),false);assert.equal(runtime.seen.size,256);
 });
 await test('every 25ms tick and adjacent boundary through reset frame and deletion',()=>{
  for(let tick=0;tick<=42;tick++)for(const delta of [-0.001,0,0.001]){
   const elapsed=tick*25+delta;if(elapsed<0)continue;
   const {runtime,start,setTime}=setup();start();setTime(1000+elapsed);
   const ctx=canvas();runtime.draw(ctx,point,point);
   const actualTick=Math.floor(elapsed/25);
   if(actualTick>=41){assert.equal(ctx.writes.length,0);assert.equal(runtime.current,null);continue}
   if(actualTick<2||actualTick>=40){assert.equal(ctx.writes.length,0,'empty completion/start frame');assert.notEqual(runtime.current,null);continue}
   const frame=Math.floor(actualTick/2);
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
  const asset=pack();asset.frames[1]={x:0,y:0,width:4,height:1,pixels:[[0,0,28,0x21],[1,0,29,0],[2,0,30,0]]};
  const {runtime,start,setTime}=setup(asset);start();setTime(1050);const ctx=canvas(4,1);ctx.data[3]=123;runtime.draw(ctx,point,point);
  assert.deepEqual([...ctx.data],[231,235,239,123,239,235,239,255,255,251,255,255,255,255,255,255]);
 });
 await test('T447 exact ef413 overflow vectors preserve cross-channel OR and u16 wrap',()=>{
  // Source32/keep30 is original frame1 pixel(49,0), AN absolute offset42.
  const vectors=[[32,0,64],[32,32,64],[32,2016,2048],[32,31,95],[32,63488,63552],[32,65535,63519],
   [1024,63488,0],[1,31,32],[32767,65535,0xffbe]];
  const asset=pack(),bytes=new Uint8ClampedArray(vectors.length*4);
  asset.frames[1]={x:0,y:0,width:vectors.length,height:1,pixels:vectors.map(([source,word],i)=>{
   const r=word>>11,g=(word>>5)&63,b=word&31;bytes.set([(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),117],i*4);return [i,0,30,source];
  })};
  const {runtime,start,setTime}=setup(asset);assert.equal(start(),true);setTime(1050);
  const ctx=canvas(vectors.length,1,bytes);runtime.draw(ctx,point,point);
  for(let i=0;i<vectors.length;i++){
   const n=i*4;assert.equal(((bytes[n]>>3)<<11)|((bytes[n+1]>>2)<<5)|(bytes[n+2]>>3),vectors[i][2]);assert.equal(bytes[n+3],117);
  }
 });
 await test('all 65,536 destination words: keep30 is exact dest & 0xffdf',()=>{
  const asset=pack(),pixels=[],bytes=new Uint8ClampedArray(65536*4);
  for(let word=0;word<65536;word++){
   pixels.push([word%256,Math.floor(word/256),30,0]);
   const r=word>>11,g=(word>>5)&63,b=word&31;
   bytes.set([(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),255],word*4);
  }
  asset.frames[1]={x:0,y:0,width:256,height:256,pixels};const {runtime,start,setTime}=setup(asset);assert.equal(start(),true);setTime(1050);
  const ctx=canvas(256,256,bytes);runtime.draw(ctx,point,point);
  for(let word=0;word<65536;word++){const i=word*4,result=((bytes[i]>>3)<<11)|((bytes[i+1]>>2)<<5)|(bytes[i+2]>>3);assert.equal(result,word&0xffdf)}
 });
 await test('every valid keep/source contribution against all 32 channel levels',()=>{
  const asset=pack(),pixels=[],expected=[],bytes=[];
  for(let keep=0;keep<=30;keep++)for(let source=0;source<=31;source++)for(let dest=0;dest<32;dest++){
   const index=pixels.length;pixels.push([index,0,keep,(source<<10)|(source<<5)|source]);
   const r=(dest<<3)|(dest>>2),g=dest*2+1;bytes.push(r,(g<<2)|(g>>4),r,255);
   const channel=source+Math.floor(dest*keep/30);expected.push(((channel<<11)|(channel<<6)|channel)&0xffff);
  }
  asset.frames[1]={x:0,y:0,width:pixels.length,height:1,pixels};const {runtime,start,setTime}=setup(asset);assert.equal(start(),true);setTime(1050);
  const ctx=canvas(pixels.length,1,new Uint8ClampedArray(bytes));runtime.draw(ctx,point,point);
  for(let n=0;n<expected.length;n++){const i=n*4;assert.equal(((ctx.data[i]>>3)<<11)|((ctx.data[i+1]>>2)<<5)|(ctx.data[i+2]>>3),expected[n])}
 });
 await test('AN anchor and current target/camera position, four-edge clipping and offscreen',()=>{
  const asset=pack();asset.frames[1]={x:-36,y:-174,width:71,height:71,pixels:[[0,0,0,31],[70,70,0,31],[1,1,0,31]]};
  const {runtime,start,setTime}=setup(asset);start();setTime(1050);
  let ctx=canvas(100,100);runtime.draw(ctx,{x:46.4,y:194.4},{x:10,y:20});assert.deepEqual(ctx.reads,[[0,0,71,71]]);assert.equal(ctx.data[2],255);assert.equal(ctx.data[0],0);
  for(const [x,y,expected] of [[35,174,[0,0,70,71]],[36,173,[0,0,71,70]],[66,174,[30,0,70,71]],[36,204,[0,30,71,70]]]){
   ctx=canvas(100,100);runtime.draw(ctx,{x,y},point);assert.deepEqual(ctx.reads,[expected]);
  }
  for(const position of [{x:-100,y:0},{x:1000,y:1000},{x:NaN,y:0}]){ctx=canvas();runtime.draw(ctx,position,point);assert.equal(ctx.reads.length,0)}
 });
 await test('narrow profile rejects unsupported timing, actor, sound and malformed pixels',()=>{
  const mutations=[p=>p.profile='selfheal6-ef140-rgb565-v1',p=>p.skill=6,p=>p.level=2,p=>p.frames[0].width=1,p=>p.frames[0].x=0,p=>p.frames[0].pixels=[[0,0,0,0]],p=>p.frames[1].width=0,p=>p.schema_version=2,p=>p.tick_ms=50,p=>p.ticks_per_step=1,p=>p.completion_step=21,p=>p.cleanup_next_tick=false,p=>p.offset=[0,85],p=>p.steps[20]=19,p=>p.frames.pop(),p=>p.actor.type=1,p=>p.actor.step_ms[0]=25,p=>p.sound.url='0121.wav',p=>p.sound.sample_frames=1,p=>p.frames[1].pixels=[[0,0,31,0]],p=>p.frames[1].pixels=[[1,0,0,0]],p=>p.frames[1].pixels=[[0,0,0,65535]],p=>p.frames[1].x=0.5];
  for(const mutate of mutations){const asset=pack();mutate(asset);assert.equal(setup(asset).start(),false)}
  assert.equal(setup(null).start(),false);
 });
 function audioHarness(play=sound=>sound.onplaying()){const sounds=[];return {sounds,audioFactory:url=>{const sound={url,volume:1,currentTime:1,pauses:0,plays:0,play(){this.plays++;return play(this)},pause(){this.pauses++}};sounds.push(sound);return sound}}}
 await test('audio default-off, bounded settings, once per request and independent lifetime',()=>{
  const audio=audioHarness(),{runtime,start,setTime}=setup(pack(),{...audio,baseUrl:'/assets/evasion/'});
  start();assert.equal(audio.sounds.length,0);runtime.setSoundEnabled(true);assert.equal(audio.sounds.length,0,'enable is not a replay');
  runtime.setVolume(9);assert.equal(runtime.volume,1);runtime.setVolume(-9);assert.equal(runtime.volume,0);assert.equal(runtime.setVolume(NaN),false);assert.equal(runtime.setVolume('1'),false);
  runtime.setVolume(.4);start('two');const sound=audio.sounds[0];assert.equal(sound.url,'/assets/evasion/0088.wav');assert.equal(sound.volume,.4);assert.equal(sound.loop,false);
  assert.equal(start('two'),false);assert.equal(sound.plays,1);runtime.setVolume(.7);assert.equal(sound.volume,.7);
  for(const time of [1750,2000,2025,2394.512]){setTime(time);runtime.draw(canvas(),point,point);assert.equal(sound.pauses,0,'effect/pose ending cannot truncate the 1.395s sound')}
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
 await test('same-context pending audio expires at 1025ms and late resolve/playing cannot revive it',async()=>{
  for(const withTick of [false,true]){
   let resolvePlay;const audio=audioHarness(()=>new Promise(resolve=>resolvePlay=resolve));
   const {runtime,start,setTime}=setup(pack(),audio);runtime.setSoundEnabled(true);start();
   const sound=audio.sounds[0],latePlaying=sound.onplaying;
   setTime(2024.999);runtime.draw(canvas(),point,point);assert.equal(sound.pauses,0);assert.equal(runtime.sounds.size,1);
   setTime(2025);
   if(withTick){runtime.draw(canvas(),point,point);assert.equal(sound.pauses,1);assert.equal(runtime.sounds.size,0);assert.equal(sound.onplaying,null)}
   resolvePlay();await new Promise(setImmediate);assert.equal(runtime.sounds.size,0);assert(sound.pauses>=1);
   const pauses=sound.pauses;setTime(9000);latePlaying();assert.equal(sound.pauses,pauses+1);assert.equal(sound.currentTime,0);assert.equal(runtime.sounds.size,0);
  }
  const audio=audioHarness(()=>undefined),{runtime,start,setTime}=setup(pack(),audio);runtime.setSoundEnabled(true);start();
  setTime(2025);audio.sounds[0].onplaying();assert.equal(runtime.sounds.size,0);assert.equal(audio.sounds[0].pauses,1,'late playing without promise or render is rejected');
 });
 await test('playing event or timely play resolution preserves full sound beyond effect expiry',async()=>{
  for(const signal of ['playing','resolved']){
   let resolvePlay;const audio=audioHarness(()=>new Promise(resolve=>resolvePlay=resolve));
   const {runtime,start,setTime}=setup(pack(),audio);runtime.setSoundEnabled(true);start();const sound=audio.sounds[0];
   setTime(2024.999);
   if(signal==='playing')sound.onplaying();else{resolvePlay();await new Promise(setImmediate)}
   setTime(2025);runtime.draw(canvas(),point,point);assert.equal(sound.pauses,0);assert.equal(runtime.sounds.size,1);
   setTime(4000);resolvePlay();await new Promise(setImmediate);assert.equal(sound.pauses,0,'a late promise does not expire a sound already started by playing');
   setTime(4419.511);runtime.draw(canvas(),point,point);assert.equal(sound.pauses,0,'allow the full 1.395s after actual start');
   sound.onended();assert.equal(runtime.sounds.size,0);assert.equal(runtime.soundStates.size,0);
  }
 });
 await test('new casts preserve older playing audio and do not extend older pending audio deadline',async()=>{
  const resolves=[],audio=audioHarness(()=>new Promise(resolve=>resolves.push(resolve)));
  const {runtime,start,setTime}=setup(pack(),audio);runtime.setSoundEnabled(true);start('playing');const playing=audio.sounds[0];playing.onplaying();
  setTime(1100);start('pending');const pending=audio.sounds[1];
  setTime(1200);start('latest');const latest=audio.sounds[2];
  setTime(2124.999);runtime.pose();assert.equal(pending.pauses,0);
  setTime(2125);runtime.pose();assert.equal(pending.pauses,1);assert.equal(playing.pauses,0);assert.equal(latest.pauses,0);
  resolves[1]();await new Promise(setImmediate);assert.equal(playing.pauses,0);assert.equal(latest.pauses,0);assert.equal(runtime.sounds.size,2);
  resolves[2]();await new Promise(setImmediate);setTime(2225);runtime.draw(canvas(),point,point);assert.equal(latest.pauses,0);assert.equal(playing.pauses,0);
  runtime.reset(null);assert.equal(runtime.sounds.size,0);assert.equal(runtime.soundStates.size,0);assert.equal(playing.pauses,1);assert.equal(latest.pauses,1);
 });
 if(process.argv[2])await test('read-only pinned T447 pack: actual empty, overflow and last-visible frames',()=>{
  const source=fs.readFileSync(process.argv[2]);
  assert.equal(require('node:crypto').createHash('sha256').update(source).digest('hex'),'8d768d4b2eeb87568fe168e7db8ce3815fea30bddbf74f8c4b335a86059e44d0');
  const assetScope={window:{}};vm.runInNewContext(source.toString(),assetScope);const asset=assetScope.window.LRMM_EVASION;
  assert.deepEqual(json(asset.frames[1].pixels[0]),[49,0,30,32]);
  for(const [level,cost] of [[1,7],[2,12],[3,18]]){
  const {runtime,start,setTime}=setup(asset);assert.equal(start('actual-pack',{kind:'self_effect',level,expected:{mp:20,cost,effect:1}}),true);
  let ctx=canvas(200,200);runtime.draw(ctx,{x:100,y:100},point);assert.equal(ctx.reads.length,0);
  setTime(1050);ctx=canvas(200,200);runtime.draw(ctx,{x:100,y:100},point);
  assert.deepEqual(ctx.reads,[[36,74,128,75]]);
  const i=(74*200+85)*4;assert.equal(((ctx.data[i]>>3)<<11)|((ctx.data[i+1]>>2)<<5)|(ctx.data[i+2]>>3),0xf81f);
  setTime(1999);ctx=canvas(200,200);runtime.draw(ctx,{x:100,y:100},point);assert.deepEqual(ctx.reads,[[52,79,96,60]]);
  setTime(2000);ctx=canvas(200,200);runtime.draw(ctx,{x:100,y:100},point);assert.equal(ctx.reads.length,0);assert.notEqual(runtime.current,null);
  setTime(2025);runtime.draw(ctx,{x:100,y:100},point);assert.equal(runtime.current,null);
  }
 });
 console.log(`Self-evasion presentation: ${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
