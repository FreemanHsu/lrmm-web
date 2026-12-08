const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const sandbox={window:{},performance:{now:()=>0}};
for(const file of ['selfheal-presentation.js','pet-heal-presentation.js'])vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),sandbox);
const Presentation=sandbox.window.PetHealPresentation,json=value=>JSON.parse(JSON.stringify(value));
function pack(){return {
 profile:'selfheal6-ef140-rgb565-v1',schema_version:1,tick_ms:25,ticks_per_step:2,completion_step:41,cleanup_next_tick:true,offset:[0,0],
 steps:Array.from({length:42},(_,i)=>Math.floor(i/2)),
 frames:Array.from({length:21},(_,i)=>({x:-1,y:-2,width:1,height:1,pixels:[[0,0,0,i<<10]]})),
 actor:{type:0,action:3,direction:0,step_ms:Array.from({length:20},(_,i)=>i%2?25:50)},
 sound:{id:95,url:'0095.wav',sample_rate:22050,sample_frames:49376,channels:2,sample_width:2}
}}
function canvas(){return {canvas:{width:100,height:100},writes:[],
 getImageData(x,y,width,height){return {width,height,data:new Uint8ClampedArray(width*height*4).fill(255)}},
 putImageData(region,x,y){this.writes.push({x,y,red:region.data[0]})}
}}
function binding(resource=2035){return {
 slot:1,generation:2,resource,actor:{serverSlot:2,generation:2,pos:{x:20,y:30},cell:{x:10,y:10},direction:6},
 ownerCell:{x:9,y:10},targetCell:{x:10,y:10},targetDirection:6,targetSteps:resource===2035?21:13
}}
const confirmed=(id='one',target={slot:1,generation:2,resource:2035})=>({
 kind:'pet_heal',skill:6,level:5,status:'confirmed',request_id:id,epoch:7,target:{slot:target.slot,generation:target.generation,resource:target.resource},
 mp_observed:true,hp_observed:true,success_observed:true,raw_result:1
});
function audioHarness(play=sound=>sound.onplaying()){
 const sounds=[];return {sounds,audioFactory:url=>{const sound={url,plays:0,pauses:0,currentTime:1,
  play(){this.plays++;return play(this)},pause(){this.pauses++}};sounds.push(sound);return sound}};
}
function setup({resource=2035,audio=audioHarness(),asset=pack()}={}){
 let time=1000;const context={epoch:7,generation:3},target=binding(resource);
 const runtime=new Presentation(asset,{now:()=>time,audioFactory:audio.audioFactory,baseUrl:'/assets/selfheal/'});
 runtime.reset(context);runtime.setSoundEnabled(true);
 return {runtime,context,target,audio,setTime:value=>time=value,
  start:(id='one',operation=confirmed(id,target),nextBinding=target)=>runtime.observe(operation,context,nextBinding)};
}
let groups=0;
async function test(name,fn){await fn();groups++;console.log('PASS '+name)}
(async()=>{
 await test('current confirmed three-proof raw1 operation is the only start, no rejected audio',()=>{
  const {runtime,context,target,start,audio}=setup();
  const mutations=[op=>op.kind='self_heal',op=>op.skill=7,op=>op.skill='6',op=>op.level=4,
   ...['pending','unconfirmed','rejected','conflict'].map(status=>op=>op.status=status),
   ...['mp_observed','hp_observed','success_observed'].flatMap(key=>[op=>op[key]=false,op=>op[key]=1,op=>delete op[key]]),
   op=>op.raw_result=2,op=>op.raw_result='1',op=>delete op.raw_result,op=>op.epoch=6,op=>op.epoch='7',op=>delete op.epoch,
   op=>op.prior_session=true,op=>op.request_id='',op=>op.request_id=' ',op=>op.request_id=1,
   op=>op.target.slot=0,op=>op.target.generation=3,op=>op.target.resource=2034,op=>delete op.target];
  for(const mutate of mutations){const op=confirmed();mutate(op);assert.equal(start('one',op),false)}
  for(const op of [null,{}])assert.equal(start('one',op),false);
  for(const other of [null,{...context},{epoch:6}])assert.equal(runtime.observe(confirmed(),other,target),false);
  assert.equal(runtime.current,null);assert.equal(audio.sounds.length,0);assert.equal(start(),true);assert.equal(start(),false);assert.equal(audio.sounds.length,1);
 });
 await test('trusted binding requires exact actor slot/generation and known resource/clip/cells',()=>{
  const {runtime,context,audio}=setup();
  const edits=[b=>b.slot=-1,b=>b.slot=3,b=>b.slot='1',b=>b.generation=0,b=>b.generation='2',b=>b.resource=1318,
   b=>b.resource='2035',b=>b.targetSteps=13,b=>delete b.actor,b=>b.actor.serverSlot=1,b=>b.actor.generation=3,
   b=>b.targetDirection=8,b=>b.targetDirection=-1,b=>b.targetDirection='6',b=>delete b.ownerCell,
   b=>b.targetCell.x=256,b=>b.targetCell.x=1.5,b=>b.ownerCell.y=NaN,b=>b.ownerCell.x='9'];
  for(const edit of edits){const b=binding();edit(b);assert.equal(runtime.observe(confirmed('one',b),context,b),false)}
  assert.equal(runtime.observe(confirmed(),context,null),false);assert.equal(audio.sounds.length,0);
  // The real sim actor has no resource field; resource comes from the trusted world lookup.
  const b=binding();assert.equal(runtime.observe(confirmed(),context,b),true);
 });
 await test('nine cell-delta directions freeze at start, target keeps its own direction',()=>{
  const expected=[[6,5,4],[7,0,3],[0,1,2]];
  for(const dy of [-1,0,1])for(const dx of [-1,0,1]){
   const {runtime,target,start}=setup();target.ownerCell={x:100,y:100};target.targetCell={x:100+dx*8,y:100+dy*3};
   assert.equal(start(),true);assert.deepEqual(json(runtime.casterPose()),{action:3,direction:expected[dy+1][dx+1],step:0});
   assert.deepEqual(json(runtime.targetPose(target.actor,2,2035)),{action:2,direction:6,step:0});
   target.targetCell={x:0,y:0};target.actor.direction=2;runtime.retainTarget(target);
   assert.equal(runtime.pose().direction,expected[dy+1][dx+1]);assert.equal(runtime.targetPose(target.actor,2,2035).direction,6);
  }
 });
 await test('2035/2034 action2 runs all 21/13 steps at 50ms independently of caster and effect',()=>{
  for(const resource of [2035,2034]){
   const {runtime,target,start,setTime}=setup({resource});assert.equal(start(),true);
   for(let step=0;step<target.targetSteps;step++)for(const offset of [0,49.999]){
    setTime(1000+step*50+offset);assert.deepEqual(json(runtime.targetPose(target.actor,2,resource)),{action:2,direction:6,step});
   }
   setTime(1000+target.targetSteps*50);assert.equal(runtime.targetPose(target.actor,2,resource),null);
   if(resource===2034)assert.notEqual(runtime.casterPose(),null,'650ms target end does not end 750ms caster');
   else assert.equal(runtime.casterPose(),null,'1050ms target outlives 750ms caster');
   const ctx=canvas();runtime.drawTarget(ctx,target.actor,{x:0,y:0},2,resource);assert.equal(ctx.writes.length,1);
  }
  const {runtime,target,start,setTime}=setup();start();setTime(1749.999);assert.equal(runtime.casterPose().step,19);
  setTime(1750);assert.equal(runtime.casterPose(),null);assert.equal(runtime.targetPose(target.actor,2,2035).step,15);
 });
 await test('effect follows exact actor feet and camera, original reset frame then next-tick cleanup',()=>{
  const {runtime,target,start,setTime}=setup();start();let ctx=canvas();const camera={x:3,y:4};
  runtime.drawTarget(ctx,target.actor,camera,2,2035);assert.deepEqual(ctx.writes,[{x:16,y:24,red:0}]);
  target.actor.pos={x:40,y:50};target.targetCell={x:12,y:13};runtime.retainTarget(target);setTime(1100);ctx=canvas();
  runtime.drawTarget(ctx,target.actor,camera,2,2035);assert.deepEqual(ctx.writes,[{x:36,y:44,red:8}]);
  for(const [time,red] of [[3049.999,165],[3050,0],[3074.999,0]]){
   setTime(time);ctx=canvas();runtime.drawTarget(ctx,target.actor,camera,2,2035);assert.equal(ctx.writes[0].red,red);
  }
  setTime(3075);ctx=canvas();runtime.drawTarget(ctx,target.actor,camera,2,2035);assert.equal(ctx.writes.length,0);assert.equal(runtime.current,null);
 });
 await test('draw/pose never attach to other object, slot, generation or resource',()=>{
  const {runtime,target,start}=setup();start();
  for(const [actor,generation,resource] of [[{...target.actor},2,2035],[null,2,2035],[target.actor,3,2035],[target.actor,2,2034]]){
   const ctx=canvas();runtime.drawTarget(ctx,actor,{x:0,y:0},generation,resource);assert.equal(ctx.writes.length,0);
   assert.equal(runtime.targetPose(actor,generation,resource),null);
  }
  target.actor.generation=3;assert.equal(runtime.targetPose(target.actor,2,2035),null);
  target.actor.generation=2;target.actor.serverSlot=1;assert.equal(runtime.targetPose(target.actor,2,2035),null);
 });
 await test('caster and target pose cancellation are independent, permanent for this cast only',()=>{
  const {runtime,target,start,setTime,audio}=setup();start();runtime.cancelPose();assert.equal(runtime.casterPose(),null);
  assert.equal(runtime.targetPose(target.actor,2,2035).step,0);setTime(1100);runtime.retainTarget(target);assert.equal(runtime.casterPose(),null);
  runtime.cancelTargetPose();assert.equal(runtime.targetPose(target.actor,2,2035),null);
  const ctx=canvas();runtime.drawTarget(ctx,target.actor,{x:0,y:0},2,2035);assert.equal(ctx.writes.length,1);assert.equal(audio.sounds[0].pauses,0);
  start('two');runtime.cancelTargetPose();assert.notEqual(runtime.casterPose(),null);assert.equal(runtime.targetPose(target.actor,2,2035),null);
  start('three');assert.equal(runtime.targetPose(target.actor,2,2035).step,0);
 });
 await test('retainTarget removes identity replacement and removal, never transfers or replays',()=>{
  for(const edit of [()=>null,b=>({...b,actor:{...b.actor}}),b=>({...b,generation:3,actor:{...b.actor,generation:3}}),b=>({...b,resource:2034}),b=>({...b,slot:2})]){
   const {runtime,target,start,audio}=setup();start();runtime.retainTarget(edit(target));
   assert.equal(runtime.current,null);assert.equal(runtime.sounds.size,0);assert.equal(audio.sounds[0].pauses,1);
   runtime.retainTarget(target);assert.equal(start(),false);assert.equal(runtime.targetPose(target.actor,2,2035),null);
  }
 });
 await test('reset/snapshot and epoch changes suppress old records; 256 request bound is fail closed',()=>{
  const {runtime,context,target,start,audio}=setup();start();runtime.reset(context);assert.equal(start(),false);
  assert.equal(runtime.current,null);assert.equal(runtime.sounds.size,0);assert.equal(audio.sounds[0].pauses,1);
  const next={epoch:8,generation:4};runtime.reset(next);assert.equal(runtime.observe(confirmed(),next,target),false);
  assert.equal(runtime.observe({...confirmed(),epoch:8},context,target),false);
  assert.equal(runtime.observe({...confirmed(),epoch:8,prior_session:true},next,target),false);
  assert.equal(runtime.observe({...confirmed(),epoch:8},next,target),true);runtime.reset(null);assert.equal(runtime.pose(),null);
  runtime.destroy();runtime.reset(context);assert.equal(start('after-destroy'),false);
  const bounded=setup();bounded.runtime.setSoundEnabled(false);for(let i=0;i<256;i++)assert.equal(bounded.start(String(i)),true);
  assert.equal(bounded.start('256'),false);assert.equal(bounded.start('0'),false);assert.equal(bounded.runtime.seen.size,256);
 });
 await test('invalid pack/clock produces no visual or sound; clock rollback cannot rewind poses',()=>{
  const missing=setup({asset:null});assert.equal(missing.start(),false);assert.equal(missing.audio.sounds.length,0);
  const {runtime,target,start,setTime,audio}=setup();setTime(NaN);assert.equal(start(),false);assert.equal(audio.sounds.length,0);
  setTime(1000);assert.equal(start(),true);setTime(1500);assert.equal(runtime.targetPose(target.actor,2,2035).step,10);
  setTime(1200);assert.equal(runtime.targetPose(target.actor,2,2035).step,10);assert.equal(runtime.casterPose().step,13);
 });
 await test('one sound at start; full playing sound survives both poses and visual expiry',()=>{
  const {runtime,start,target,setTime,audio}=setup();start();const sound=audio.sounds[0];
  assert.equal(sound.url,'/assets/selfheal/0095.wav');assert.equal(sound.plays,1);assert.equal(start(),false);
  for(const time of [1750,2050,3075,3239.274]){setTime(time);runtime.casterPose();runtime.targetPose(target.actor,2,2035);runtime.retainTarget(target);assert.equal(sound.pauses,0)}
  sound.onended();assert.equal(runtime.sounds.size,0);
 });
 await test('target removal/epoch reset suppress delayed play promises and playing callbacks',async()=>{
  for(const remove of [r=>r.retainTarget(null),r=>r.reset({epoch:8})]){
   let resolvePlay;const audio=audioHarness(()=>new Promise(resolve=>resolvePlay=resolve));
   const {runtime,target,start}=setup({audio});start();const sound=audio.sounds[0],latePlaying=sound.onplaying;
   remove(runtime);assert.equal(runtime.current,null);assert.equal(runtime.sounds.size,0);assert.equal(sound.pauses,1);
   resolvePlay();await new Promise(setImmediate);latePlaying();assert(sound.pauses>=2);assert.equal(sound.currentTime,0);
   runtime.retainTarget(target);assert.equal(runtime.current,null);assert.equal(runtime.sounds.size,0);
  }
 });
 await test('pending sound expires after 2075ms; prior pending sound keeps its own deadline',async()=>{
  const resolves=[],audio=audioHarness(()=>new Promise(resolve=>resolves.push(resolve)));
  const {runtime,start,setTime,target}=setup({audio});start();setTime(1200);start('two');
  setTime(3074.999);runtime.targetPose(target.actor,2,2035);assert.equal(audio.sounds[0].pauses,0);
  setTime(3075);runtime.targetPose(target.actor,2,2035);assert.equal(audio.sounds[0].pauses,1);assert.equal(audio.sounds[1].pauses,0);
  resolves[0]();await new Promise(setImmediate);assert.equal(runtime.sounds.size,1);
  setTime(3275);resolves[1]();await new Promise(setImmediate);assert.equal(runtime.sounds.size,0);
 });
 console.log(`Pet-heal presentation: ${groups} groups passed`);
})().catch(error=>{console.error(error);process.exitCode=1});
