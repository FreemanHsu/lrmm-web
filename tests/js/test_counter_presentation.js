const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const scope={window:{},performance:{now:()=>0}};
vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/counter-presentation.js','utf8'),scope);
const Presentation=scope.window.CounterPresentation,json=v=>JSON.parse(JSON.stringify(v));
function pack(){return {profile:'counter3lv5-ef270-rgb565-or-v1',schema_version:1,skill:3,level:5,tick_ms:25,ticks_per_step:2,completion_step:33,cleanup_next_tick:true,offset:[0,0],steps:Array.from({length:34},(_,i)=>Math.floor(i/2)),frames:Array.from({length:17},(_,i)=>({x:0,y:0,width:1,height:1,pixels:[[0,0,0,(i+1)<<10]]})),actor:{type:0,action:3,direction:0,step_ms:Array.from({length:20},(_,i)=>i%2?25:50)},sound:{id:91,url:'0091.wav',sample_rate:22050,sample_frames:29805,channels:2,sample_width:2}}}
const receipt=(extra={})=>({kind:'self_effect',skill:3,level:5,target:'self',status:'confirmed',request_id:'one',epoch:1,mp_observed:true,success_observed:true,effect_observed:true,raw_result:1,expected:{mp:915,cost:50,effect:3},...extra});
function setup(asset=pack(),options={}){let time=0;const context={epoch:1},p=new Presentation(asset,{now:()=>time,...options});p.reset(context);return {p,context,set:v=>time=v,start:extra=>p.observe(receipt(extra),context)}}
function canvas(w=1,h=1){const data=new Uint8ClampedArray(w*h*4).fill(255),reads=[];return {data,reads,canvas:{width:w,height:h},getImageData(x,y,width,height){reads.push([x,y,width,height]);return {width,height,data:data.slice(0,width*height*4)}},putImageData(region){data.set(region.data)}}}
const point={x:0,y:0};let groups=0;
async function test(name,fn){await fn();groups++;console.log('PASS '+name)}
function audioHarness(play=s=>s.onplaying()){const sounds=[];return {sounds,audioFactory:url=>{const s={url,pauses:0,currentTime:1,play(){return play(this)},pause(){this.pauses++}};sounds.push(s);return s}}}
(async()=>{
await test('only exact current skill3lv5 three-source confirmation triggers',()=>{
 for(const extra of [{kind:'self_evasion'},{skill:1},{skill:7},{level:4},{level:'5'},{target:'other'},{epoch:2},{raw_result:14},{status:'pending'},{prior_session:true},{prior_session:'false'},{request_id:'a/b'},{expected:{mp:49,cost:50,effect:3}},{expected:{mp:915,cost:10,effect:3}},{expected:{mp:915,cost:50,effect:5}},...['mp_observed','success_observed','effect_observed'].map(k=>({[k]:false}))]){
  const a=setup();assert.equal(a.start(extra),false);assert.equal(a.p.current,null);
 }
 const a=setup();assert.equal(a.p.observe(receipt(),{epoch:1}),false);assert.equal(a.start(),true);assert.equal(a.start(),false);
 for(const op of [{packet:45,skill:3},{packet:66,effects:[{skill:3,effect:3}]}])assert.equal(a.p.observe(op,a.context),false);
});
await test('snapshot, same-context reset, new epoch and destroyed instances do not replay or mutate state',()=>{
 const a=setup(),world={skill_operation:receipt(),skill_effects:{effects:[{skill:3,effect:3}]},mp:865},before=json(world),context={epoch:1,world};
 a.p.reset(context);assert.equal(a.p.observe(receipt(),context),false);assert.equal(a.p.pose(),null);
 assert.equal(a.p.observe(receipt({request_id:'fresh'}),context),true);a.p.reset(context);assert.equal(a.p.observe(receipt({request_id:'fresh'}),context),false);
 a.p.reset({epoch:2});assert.equal(a.p.observe(receipt(),context),false);assert.deepEqual(world,before);
 a.p.destroy();a.p.reset(a.context);assert.equal(a.start(),false);
});
await test('34 INA steps use threshold2: final frame16, completion frame0, cleanup at1675ms',()=>{
 const a=setup();a.start();
 for(let tick=0;tick<67;tick++){
  a.set(tick*25);const c=canvas();a.p.draw(c,point,point);
  const index=tick>=66?0:Math.floor(tick/4);assert.equal(c.data[0],((index+1)<<3)|((index+1)>>2));
  assert.equal(c.reads.length,1);assert.notEqual(a.p.current,null);
 }
 a.set(1675);const c=canvas();a.p.draw(c,point,point);assert.equal(c.reads.length,0);assert.equal(a.p.current,null);
});
await test('750ms original pose and movement cancellation leave effect attached to supplied position',()=>{
 const a=setup();a.start();assert.deepEqual(json(a.p.pose()),{action:3,direction:0,step:0});a.set(50);assert.equal(a.p.pose().step,1);a.set(749);assert.equal(a.p.pose().step,19);a.set(750);assert.equal(a.p.pose(),null);
 const b=setup();b.start();b.p.cancelPose();assert.equal(b.p.pose(),null);const c=canvas(5,5);b.p.draw(c,{x:3,y:4},{x:1,y:2});assert.deepEqual(c.reads,[[2,2,1,1]]);b.p.reset(null);b.p.draw(c,point,point);assert.equal(c.reads.length,1);
});
await test('native sparse writes keep destination green-bit truncation and clipping',()=>{
 const asset=pack();asset.frames[0]={x:-1,y:0,width:3,height:1,pixels:[[0,0,0,31],[1,0,30,0],[2,0,30,32]]};
 const a=setup(asset);a.start();const c=canvas(2,1);a.p.draw(c,point,point);assert.deepEqual(c.reads,[[0,0,2,1]]);
 assert.deepEqual([...c.data],[255,251,255,255,255,0,255,255]);
 const off=canvas();a.p.draw(off,{x:100,y:100},point);assert.equal(off.reads.length,0);
});
await test('bad resource/profile/timing cannot start a visual',()=>{
 for(const mutate of [p=>p.skill=7,p=>p.level=1,p=>p.profile='evasion1-ef413-rgb565-or-v1',p=>p.steps.pop(),p=>p.frames.pop(),p=>p.steps[33]=15,p=>p.actor.type=1,p=>p.sound.id=88,p=>p.sound.url='../0091.wav',p=>p.completion_step=34,p=>p.frames[0].pixels=[[0,0,31,0]]]){const asset=pack();mutate(asset);assert.equal(setup(asset).start(),false)}
});
await test('sound91 respects opt-in, dedupe, volume, reset and asynchronous expiry',async()=>{
 let resolve;const audio=audioHarness(()=>new Promise(r=>resolve=r)),a=setup(pack(),audio);a.start();assert.equal(audio.sounds.length,0);a.p.setSoundEnabled(true);a.p.setVolume(.4);a.start({request_id:'two'});const s=audio.sounds[0];assert.equal(s.url,'counter/0091.wav');assert.equal(s.volume,.4);assert.equal(s.loop,false);assert.equal(a.start({request_id:'two'}),false);
 a.set(1675);a.p.pose();assert.equal(s.pauses,1);resolve();await new Promise(setImmediate);assert.equal(a.p.sounds.size,0);
 a.set(2000);a.start({request_id:'three'});const fresh=audio.sounds[1];fresh.onplaying();a.set(4000);a.p.pose();assert.equal(fresh.pauses,0);a.p.reset(null);assert.equal(fresh.pauses,1);assert.equal(fresh.currentTime,0);
});
await test('all self-cast levels keep independent time, hidden layers, receipt cost and sound lifetime',()=>{
 const p=pack(),low={steps:[-1,-1,-1,-1,-1,-1,-1,-1,0,0,1,1,1,2,2,2],frames:p.frames.slice(0,3)};
 p.lower={ef414:low,ef290:{steps:p.steps.slice(0,18),frames:p.frames.slice(0,9)}};
 for(const level of [1,2,3,4,5]){
  const audio=audioHarness(()=>{}),a=setup(p,audio),cast={level,expected:{mp:60,cost:level*10,effect:3}};
  a.p.setSoundEnabled(true);
  assert.equal(a.start({...cast,expected:{...cast.expected,cost:9}}),false);
  assert.equal(a.start(cast),true);assert.equal(a.start(cast),false);
  const limit=[0,31,31,35,35,67][level];
  for(let tick=0;tick<=limit;tick++){
   a.set(tick*25);const c=canvas();a.p.draw(c,point,point);
   const visible=tick<limit&&(level>2||tick>=16&&tick<30);
   assert.equal(c.reads.length,+visible);
   assert.equal(!!a.p.current,tick<limit);
   assert.equal(a.p.sounds.size,+(tick<limit));
   if(visible){
    const index=level<3?(tick<20?0:tick<26?1:2):tick===limit-1?0:Math.floor(tick/4);
    assert.equal(c.data[0],((index+1)<<3)|((index+1)>>2));
   }
  }
  const out=canvas();a.p.drawAt(level<3?16:0,out,point,point,level);
  assert.equal(out.reads.length,1);assert.equal(a.p.current,null);
  assert.equal(audio.sounds.length,1);assert.equal(audio.sounds[0].pauses,1);
 }
 const b=setup(p);b.context.world={player:{type:3}};
 assert.equal(b.start({level:1,expected:{mp:60,cost:10,effect:3}}),true);
 b.set(775);const tail=canvas();b.p.draw(tail,point,point);
 assert.equal(tail.reads.length,0);assert.ok(b.p.current);
 b.set(800);b.p.draw(tail,point,point);assert.equal(b.p.current,null);
 low.steps[0]=0;
 assert.equal(setup(p).start({level:1,expected:{mp:60,cost:10,effect:3}}),false);
});
if(process.argv[2])await test('actual pinned ef270 package and every rendered frame',()=>{
 const assetScope={window:{}};vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'),assetScope);const asset=assetScope.window.LRMM_COUNTER,a=setup(asset);assert.equal(a.start(),true);
 assert.equal(asset.frames.length,17);assert.equal(asset.frames.reduce((n,f)=>n+f.pixels.length,0),188844);
 for(let frame=0;frame<17;frame++){a.set(frame*100);const c=canvas(300,300);a.p.draw(c,{x:150,y:150},point);const f=asset.frames[frame];assert.deepEqual(c.reads,[[150+f.x,150+f.y,f.width,f.height]])}
 a.set(1650);const c=canvas(300,300);a.p.draw(c,{x:150,y:150},point);assert.deepEqual(c.reads,[[81,88,142,84]]);
});
console.log(`Counter presentation: ${groups} groups passed`);
})().catch(e=>{console.error(e);process.exitCode=1});
