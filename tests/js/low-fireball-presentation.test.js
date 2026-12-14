'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
const Presentation=require('../../web/low-fireball-presentation.js');
const evidence=require('../../docs/evidence/t766-fireball-level-source.json');
const json=x=>JSON.parse(JSON.stringify(x));
// Deliberately synthetic sparse pixel fixture: original metadata and actions,
// one invented pixel per original frame. This is NOT the original asset pack.
function syntheticPack(){
 const rows={
  '1-2':[[0,1,'ef002',0,1,1,2,0,1,[0,0],85],[1,2,'ef002',1,2,0,3,1,0,[0,-20],86],[2,3,'ef002',2,2,1,2,0,2,[0,0],87]],
  '3-4':[[0,1,'ef011',0,2,0,3,1,0,[0,-20],86],[1,2,'ef010',0,2,1,2,0,2,[0,0],87]]};
 const keys=['slot','trigger','resource','action','attach','pass','ticks_per_step','motion','posture','offset','sound'];
 return {schema_version:1,profile:'fireball8-levels1to4-original-v1',tick_ms:25,pixel_fields:['x','y','keep','rgb555'],source_sha256:json(evidence.source_sha256),metadata:{synthetic:true},
  resources:Object.fromEntries(Object.entries(evidence.assets).map(([key,v])=>[key,{
   frames:v.frames.map(f=>({x:f.x,y:f.y,width:f.width,height:f.height,pixels:[[0,0,30,1024]]})),
   actions:Object.fromEntries(v.actions.map(a=>[String(a.id),{steps:a.frames_by_step.map(frame=>({frame,flags:32,visible:true,events:[-1,-1,-1,-1,-1]}))}]))}])),
  families:Object.fromEntries(Object.entries(rows).map(([key,rows])=>[key,{levels:key==='1-2'?[1,2]:[3,4],scripts:key==='1-2'?[170,171]:[172,173],speed:15,slots:rows.map(row=>Object.fromEntries(keys.map((k,i)=>[k,row[i]])))}])),
  sounds:Object.fromEntries(evidence.sounds.map(s=>{const file=String(s.slot).padStart(4,'0')+'.wav';return [String(s.slot),{id:s.slot,file,sha256:evidence.source_sha256['data/effect/'+file],sample_rate:s.sample_rate,sample_frames:s.sample_frames,channels:s.channels,sample_width:s.sample_width,trigger:'effect_creation'}]}))};
}
function canvas(width=500,height=500){
 const data=new Uint8ClampedArray(width*height*4).fill(255),writes=[];
 return {canvas:{width,height},data,writes,getImageData(x,y,w,h){
  assert(x>=0&&y>=0&&x+w<=width&&y+h<=height);const region={width:w,height:h,data:new Uint8ClampedArray(w*h*4)};
  for(let row=0;row<h;row++)region.data.set(data.subarray(((row+y)*width+x)*4,((row+y)*width+x+w)*4),row*w*4);return region;
 },putImageData(region,x,y){writes.push([x,y,region.width,region.height]);for(let row=0;row<region.height;row++)data.set(region.data.subarray(row*region.width*4,(row+1)*region.width*4),((row+y)*width+x)*4)}};
}
function binding(){return {key:'4:16',resource:419,entry_generation:2,actor:{pos:{x:448,y:224}},caster:{pos:{x:256,y:224}},casterType:0,mapWidth:256,mapHeight:256,logicTick:40,ownerCell:{x:2,y:2},targetCell:{x:5,y:2},targetDirection:6,dead:false}}
function operation(b,level=1,id='one'){return {kind:'fireball',skill:8,level,status:'confirmed',request_id:id,epoch:7,target:{key:b.key,resource:b.resource,entry_generation:b.entry_generation},mp_observed:true,success_observed:true,raw_result:1,damage:200}}
function audioHarness(play=s=>s.onplaying()){
 const sounds=[];return {sounds,audioFactory:url=>{const s={url,plays:0,pauses:0,currentTime:1,play(){this.plays++;return play(this)},pause(){this.pauses++}};sounds.push(s);return s}};
}
function setup({pack=syntheticPack(),audio=audioHarness(),level=1}={}){
 let now=1000;const context={world:{map:'111'},epoch:7,generation:3},b=binding(),p=new Presentation(pack,{now:()=>now,audioFactory:audio.audioFactory});p.reset(context);
 return {p,b,context,audio,start:(id='one',op=operation(b,level,id))=>p.observe(op,context,b),time:t=>now=t,
  advance:(n=1,wall=true)=>{for(let i=0;i<n;i++){b.logicTick++;if(wall)now+=25;p.step25ms(b)}}};
}
const effect=(s,index=0)=>s.p.current.effects[index],camera={x:0,y:0};
const word=(data,i)=>((data[i]>>3)<<11)|((data[i+1]>>2)<<5)|(data[i+2]>>3);
let groups=0;
async function test(name,run){await run();groups++;console.log('PASS '+name)}
(async()=>{
 await test('four actor timelines follow actual steps independently of a short or long flight',()=>{
  for(const type of [0,1,2,3])for(const level of [1,3]){
   const s=setup({level}),{b,p,context}=s;
   b.casterType=type;b.actor.pos={...b.caster.pos};b.targetCell={...b.ownerCell};
   const ticks=type<2?30:32;
   const steps=Array.from({length:type<2?20:21},(_,tile)=>({tile,ms:tile%2?25:50}));
   const pack={character_type:type,clips:[{action:3,direction:0,steps,duration_ms:ticks*25}]};
   assert(s.start());
   const observer=p.spectator(level,context,b);
   for(const frame of steps)for(let i=0;i<frame.ms;i+=25){
    for(const cast of [p,observer]){
     assert.deepEqual(cast.casterPose(pack),{action:3,direction:0,step:frame.tile});
     assert.deepEqual(cast.casterPose(),cast.casterPose(pack));
     assert.equal(cast.step25ms(b),false);
    }
    s.advance();observer.step25ms(b);
   }
   for(const cast of [p,observer]){
    assert.equal(cast.casterPose(pack),null);
    if(level===3)assert.equal(cast.current,null);
    else assert(cast.current);
   }
  }
 });
 await test('no borrowed pose on unknown type, wrong or incomplete clip, interruption or replacement',()=>{
  const s=setup();s.b.casterType=2;assert(s.start());
  const steps=Array.from({length:21},(_,tile)=>({tile,ms:tile%2?25:50}));
  const clip={action:3,direction:3,steps,duration_ms:800};
  const pack={character_type:2,clips:[clip]};
  for(const invalid of [null,undefined,{}, {...pack,character_type:3},{...pack,clips:[]},
    ...[{direction:1},{action:0},{duration_ms:750},{steps:steps.slice(0,20)},
        {steps:[...steps.slice(0,20),{tile:12,ms:25}]},{steps:Array(21)}]
      .map(change=>({...pack,clips:[{...clip,...change}]}))])assert.equal(s.p.casterPose(invalid),null);
  s.advance(30);assert.equal(s.p.casterPose(pack).step,20);
  s.p.cancelPose();s.advance();assert.equal(s.p.casterPose(pack),null);
  const q=s.p.spectator(3,s.context,s.b);
  assert.equal(q.retainActors({...s.b,casterType:3}),false);assert.equal(q.current,null);
  for(const type of [undefined,'2',-1,4,1.5,null]){
   const cast=s.p.spectator(1,s.context,{...s.b,casterType:type});
   assert.equal(cast.casterPose(),null);
   assert(cast.current.effects.length);
  }
 });
 await test('observer levels share art only, with silent independent flight and no inferred reaction',()=>{
  const {p,b,context,start}=setup();
  assert(start());const local=p.current;
  for(const level of [0,2,4,5,'1'])assert.equal(p.spectator(level,context,b),null);
  assert.equal(p.spectator(1,context,{...b,actor:null}),null);
  assert.equal(setup({pack:null}).p.spectator(3,context,b),null);
  for(const level of [1,3]){
   const copy={...b,targetAction:0,targetAction4Steps:12};
   const q=p.spectator(level,context,copy),ctx=canvas(),resources=new Set();
   assert.equal(q.pack,p.pack);assert.equal(q.observe(operation(b),context,b),false);
   let sound=0;q.audioFactory=()=>{sound++};q.setSoundEnabled(true);
   for(let i=0;i<100&&q.current;i++){
    for(const effect of q.current.effects)resources.add(effect.spec.resource+':'+effect.spec.action);
    assert.equal(q.targetPose(copy),null);
    q.drawCasterAfterBody(ctx,copy,camera);q.drawTargetAfterBody(ctx,copy,camera);
    copy.logicTick++;q.step25ms(copy);
   }
   assert.deepEqual([...resources],level===1?['ef002:0','ef002:1','ef002:2']:['ef011:0','ef010:0']);
   assert(ctx.writes.length>0);assert.equal(sound,0);assert.equal(q.current,null);
   assert.equal(q.seen.size,0);assert.equal(p.current,local);assert.equal(local.tick,0);
  }
 });
 await test('strict pack rejects changed sources, family rules, action timing, malformed pixels and WAV86 stereo',()=>{
  assert(new Presentation(syntheticPack()).pack);
  const edits=[p=>p.profile='other',p=>p.tick_ms=50,p=>p.source_sha256['MixMaster.exe']='0'.repeat(64),p=>delete p.source_sha256['data/script/spl170.sct'],
   p=>p.families['1-2'].scripts[0]='170',p=>p.families['3-4'].speed=16,p=>p.families['1-2'].slots[1].motion=0,p=>p.families['1-2'].slots[0].extra=true,
   p=>p.resources.ef002.actions['1'].steps.pop(),p=>p.resources.ef002.actions['1'].steps[0].frame=0,p=>p.resources.ef011.actions['0'].steps[0].events[0]=1,
   p=>p.resources.ef010.frames.pop(),p=>p.resources.ef010.frames[0].x++,p=>p.resources.ef002.frames[0].pixels=[[0,0,31,1]],p=>p.resources.ef002.frames[0].pixels=[[0,0,30,32768]],
   p=>p.resources.ef002.frames[0].pixels=[[0,0,0,1],[0,0,0,2]],p=>p.resources.ef002.frames[0].pixels=[[-1,0,0,1]],p=>p.sounds['86'].channels=2,p=>p.sounds['85'].file='../0085.wav'];
  for(const edit of edits){const pack=syntheticPack();edit(pack);assert.equal(new Presentation(pack).pack,null)}
 });
 await test('only current confirmed skill8 level1–4 with exact MP/success/raw1/damage and target starts',()=>{
  const s=setup();s.p.setSoundEnabled(true);
  const edits=[o=>o.kind='monster_stun',o=>o.skill='8',...[0,5,1.5,'1'].map(v=>o=>o.level=v),o=>o.prior_session=true,o=>o.epoch=6,
   ...['pending','rejected','unconfirmed','conflict'].map(v=>o=>o.status=v),...['mp_observed','success_observed'].flatMap(k=>[o=>o[k]=false,o=>o[k]=1]),
   ...[0,14,'1'].map(v=>o=>o.raw_result=v),...[-1,65536,1.5,'2',undefined].map(v=>o=>o.damage=v),o=>o.target.entry_generation++,o=>o.target.key='4:017',o=>o.target.resource++,o=>delete o.target,
   ...['','a b','a'.repeat(81),1].map(v=>o=>o.request_id=v)];
  for(const edit of edits){const op=operation(s.b);edit(op);assert.equal(s.start('one',op),false)}
  assert.equal(s.audio.sounds.length,0);assert(s.start());assert.equal(s.start(),false);assert.equal(s.audio.sounds.length,1);
  assert(s.start('zero',{...operation(s.b,4,'zero'),damage:0,death_observed:true}));
 });
 await test('integer feet, actual actor/map/tick binding and strict target identity are required',()=>{
  const edits=[b=>b.actor.pos.x+=.5,b=>b.caster.pos.y=NaN,b=>delete b.caster,b=>b.caster=b.actor,b=>b.key='4:1024',b=>b.resource=0,b=>b.entry_generation='2',b=>b.mapWidth=0,b=>b.mapHeight=257,b=>b.logicTick=-1,b=>b.logicTick=.5,b=>b.ownerCell.x=256,b=>b.targetCell.y=.5,b=>b.targetDirection=8,b=>delete b.dead];
  for(const edit of edits){const s=setup();edit(s.b);assert.equal(s.start(),false)}
  const s=setup();s.b.actor.pos.x+=.5;s.start();assert(s.p.limitations.has('integer_actor_feet_required'));
 });
 await test('all levels select only their original first slot; render is pure, no historical wallclock catch-up',()=>{
  for(const level of [1,2,3,4]){
   const s=setup({level});s.p.setSoundEnabled(true);assert(s.start());const before=json(s.p.current.effects),world=json({context:s.context,b:s.b});s.time(1000000);
   for(let i=0;i<4;i++){s.p.drawCasterAfterBody(canvas(),s.b,camera);s.p.drawTargetAfterBody(canvas(),s.b,camera);s.p.casterPose();s.p.targetPose(s.b)}
   assert.deepEqual(json(s.p.current.effects),before);assert.deepEqual(json({context:s.context,b:s.b}),world);assert.equal(s.p.current.tick,0);assert.equal(s.audio.sounds.length,1);
   assert.equal(effect(s).spec.resource,level<3?'ef002':'ef011');assert.equal(s.audio.sounds[0].url,level<3?'fireball-low/0085.wav':'fireball-low/0086.wav');
  }
 });
 await test('logicTick permits multiple actual phases at same wall time, rejects same/old phase, skips no imaginary phase',()=>{
  const s=setup();s.start();s.advance(17,false);assert.equal(effect(s).step,8);assert.equal(s.p.current.tick,17);
  for(let i=0;i<3;i++)assert.equal(s.p.step25ms(s.b),false);s.b.logicTick--;assert.equal(s.p.step25ms(s.b),false);s.b.logicTick+=100;
  assert(s.p.step25ms(s.b));assert.equal(s.p.current.tick,18);assert.equal(effect(s).step,0);assert(effect(s).completed);assert.equal(effect(s,1).timer,0);
 });
 await test('450ms charge creates flight once, follows caster, and completed zero frame survives until next actual phase',()=>{
  const s=setup();s.p.setSoundEnabled(true);s.start();s.advance(17);s.b.caster.pos.x=300;s.advance();
  assert(effect(s).completed);assert.equal(effect(s).step,0);assert.equal(effect(s).removed,false);assert.deepEqual(effect(s,1).pos,{x:300,y:204});assert.equal(effect(s,1).timer,0);
  const c=canvas();assert(s.p.drawCasterAfterBody(c,s.b,camera));assert.equal(c.writes.length,1);
  assert.deepEqual(s.audio.sounds.map(a=>a.url),['fireball-low/0085.wav','fireball-low/0086.wav']);s.p.step25ms(s.b);assert.equal(effect(s).removed,false);
  s.b.caster.pos.x=50;s.advance();assert.equal(effect(s).removed,true);assert.equal(effect(s,1).pos.x,315);assert.equal(s.p.drawCasterAfterBody(canvas(),s.b,camera),false);
 });
 await test('same projected cell arrives before exact point, still moves/times and only next phase deletes flight',()=>{
  const s=setup({level:3});s.b.caster.pos={x:320,y:180};s.b.actor.pos={x:321,y:180};s.p.setSoundEnabled(true);s.start();s.advance();
  assert(effect(s).completed);assert.equal(effect(s).removed,false);assert.equal(effect(s).timer,1);assert.deepEqual(effect(s).pos,{x:321,y:160});assert.equal(effect(s).residual,14);
  assert.equal(effect(s,1).timer,0);assert.equal(effect(s,1).step,0);assert.deepEqual(s.audio.sounds.map(a=>a.url),['fireball-low/0086.wav','fireball-low/0087.wav']);
  const c=canvas();s.p.drawTargetAfterBody(c,s.b,camera);assert.equal(c.writes.length,2);s.advance();assert(effect(s).removed);assert.equal(effect(s,1).timer,1);
 });
 await test('original asymmetric integer axes, persistent error, moving target and frozen projectile origin',()=>{
  for(const [destination,expected,error] of [[{x:600,y:300},{x:335,y:185},100],[{x:380,y:500},{x:323,y:195},0],[{x:640,y:520},{x:335,y:195},0],[{x:40,y:60},{x:305,y:173},140]]){
   const s=setup({level:3});s.b.caster.pos={x:320,y:200};s.b.actor.pos=destination;s.start();s.advance();
   assert.deepEqual(effect(s).pos,expected);assert.equal(effect(s).error,error);
  }
  const s=setup({level:3});s.b.caster.pos={x:320,y:200};s.b.actor.pos={x:600,y:300};s.start();s.advance();s.b.caster.pos={x:10,y:10};s.b.actor.pos={x:335,y:500};s.advance();
  assert.deepEqual(effect(s).pos,{x:335,y:200});assert.equal(effect(s).error,-195);
 });
 await test('native truncation and map clamps govern arrival, not Euclidean proximity',()=>{
  for(const [from,to,width,height] of [[{x:-100,y:-100},{x:-1000,y:-1000},1,1],[{x:100000,y:100000},{x:100100,y:100100},2,2],[{x:-1,y:16},{x:1,y:16},256,256]]){
   const s=setup({level:3});Object.assign(s.b,{mapWidth:width,mapHeight:height});s.b.caster.pos=from;s.b.actor.pos=to;s.start();s.advance();assert(effect(s).completed);
  }
 });
 await test('ef002 action1 ping-pongs 0..10,10..0 while ef011 loops 0..4, never final unused step',()=>{
  for(const level of [1,3]){
   const s=setup({level});s.b.caster.pos={x:300,y:200};s.b.actor.pos={x:12000,y:200};s.start();if(level===1)s.advance(18);
   const f=effect(s,level===1?1:0),observed=[f.step];for(let i=0;i<24;i++){s.advance(3);observed.push(f.step)}
   const expected=level===1?[0,1,2,3,4,5,6,7,8,9,10,10,9,8,7,6,5,4,3,2,1,0,1,2,3]:Array.from({length:25},(_,i)=>i%5);
   assert.deepEqual(observed,expected);assert.equal(f.completed,false);
  }
 });
 await test('arrival at a nonzero flight frame keeps the native remaining timer update and byte residual',()=>{
  const s=setup({level:3});s.b.actor.pos={x:12000,y:224};s.start();s.advance(5);const f=effect(s);
  assert.equal(f.step,1);assert.equal(f.timer,2);s.b.actor.pos={x:f.pos.x+2,y:f.pos.y+20};s.advance();
  assert(f.completed);assert.equal(f.step,2);assert.equal(f.timer,0);assert.equal(f.residual,13);assert.equal(effect(s,1).step,0);
  s.advance();assert(f.removed);
 });
 await test('impact finite terminal steps reset and remove at 750/350ms; short chain retains caster pose until 750ms',()=>{
  for(const level of [1,3]){
   const s=setup({level});s.b.actor.pos={...s.b.caster.pos};s.start();if(level===1)s.advance(18);s.advance();
   const hit=effect(s,level===1?2:1),duration=level===1?30:14;s.advance(duration-1);assert.equal(hit.completed,false);s.advance();
   assert.equal(hit.completed,true);assert.equal(hit.step,0);assert.equal(hit.removed,false);s.advance();assert.equal(hit.removed,true);
   if(level===3){assert(s.p.casterPose());while(s.p.current&&s.p.current.tick<30)s.advance();assert.equal(s.p.casterPose(),null);assert.equal(s.p.current,null)}
  }
 });
 await test('nine caster directions and alternating 50/25ms action3; unverified target action4 stays unavailable',()=>{
  const expected=[[6,5,4],[7,0,3],[0,1,2]];
  for(const dy of [-1,0,1])for(const dx of [-1,0,1]){const s=setup();s.b.targetCell={x:2+dx,y:2+dy};s.start();assert.equal(s.p.casterPose().direction,expected[dy+1][dx+1])}
  const s=setup();s.start();for(let i=0;i<20;i++){assert.equal(s.p.casterPose().step,i);s.advance(i%2?1:2)}assert.equal(s.p.casterPose(),null);
  assert.equal(s.p.targetPose(s.b),null);assert(s.p.limitations.has('target_action4_only_verified_419_idle'));
  const d=setup();d.b.dead=true;d.start();assert.equal(d.p.targetPose(d.b),null);d.p.cancelPose();assert.equal(d.p.casterPose(),null);d.advance(18);assert.equal(d.p.current.effects.length,2);
 });
 await test('caster and target actor replacement/removal, map resize, generation change and fractional later foot invalidate without successor',()=>{
  const edits=[b=>null,b=>({...b,actor:{...b.actor}}),b=>({...b,caster:{...b.caster}}),b=>({...b,key:'4:17'}),b=>({...b,resource:420}),b=>({...b,entry_generation:3}),b=>({...b,mapWidth:128}),b=>{b.actor.pos.x+=.5;return b}];
  for(const edit of edits){const s=setup();s.p.setSoundEnabled(true);s.start();s.advance(17);assert.equal(s.p.retainActors(edit(s.b)),false);assert.equal(s.p.current,null);assert.equal(s.audio.sounds.length,1);assert.equal(s.audio.sounds[0].pauses,1);assert.equal(s.start(),false)}
 });
 await test('context world/epoch/stream mutation, snapshot resets, prior_session and stale context never replay',()=>{
  for(const edit of [c=>c.world={},c=>c.epoch++,c=>c.generation++]){const s=setup();s.p.setSoundEnabled(true);s.start();edit(s.context);s.p.drawCasterAfterBody(canvas(),s.b,camera);assert.equal(s.p.current,null);assert.equal(s.audio.sounds[0].pauses,1)}
  const s=setup();s.start();s.p.reset(s.context);assert.equal(s.start(),false);s.p.reset(null);assert.equal(s.start('off'),false);s.p.reset({...s.context});assert.equal(s.p.observe(operation(s.b),s.p.context,s.b),false);
  const next={...s.context,generation:4};s.p.reset(next);assert.equal(s.p.observe(operation(s.b),s.context,s.b),false);assert.equal(s.p.observe({...operation(s.b),prior_session:true},next,s.b),false);assert(s.p.observe(operation(s.b),next,s.b));
  s.p.destroy();s.p.reset(next);assert.equal(s.p.observe(operation(s.b,1,'after'),next,s.b),false);
 });
 await test('RGB565 OR/u16 overflow preserves keep30 pixel and alpha, camera clipping and owner draw order',()=>{
  const s=setup();s.start();const c=canvas();assert(s.p.drawCasterAfterBody(c,s.b,camera));const [x,y]=c.writes[0],i=(y*c.canvas.width+x)*4;
  // white destination + source R=1, keep30: native OR then word-store => 0x07df.
  assert.equal(word(c.data,i),0x07df);assert.equal(c.data[i+3],255);assert.equal(s.p.drawTargetAfterBody(canvas(),s.b,camera),false);
  const clipped=canvas(4,4),frame=s.p.pack.resources.ef002.frames[0];assert(s.p.drawCasterAfterBody(clipped,s.b,{x:s.b.caster.pos.x+frame.x,y:s.b.caster.pos.y+frame.y}));assert.deepEqual(clipped.writes[0],[0,0,4,4]);
  assert.equal(s.p.drawCasterAfterBody(canvas(),s.b,{x:10000,y:10000}),false);
 });
 await test('marked blend keeps the native 5-bit green destination and word overflow across keep values',()=>{
  for(const keep of [0,1,13,29,30])for(const source of [0,1,31,32,1024,32767]){
   const pack=syntheticPack();pack.resources.ef002.frames[0].pixels[0]=[0,0,keep,source];const s=setup({pack});s.start();const c=canvas();
   // White framebuffer: all native 5-bit destination inputs are 31.
   const retained=Math.floor(31*keep/30),r=(source>>>10)+retained,g=((source>>>5)&31)+retained,b=(source&31)+retained;
   const expected=(((r*32|g)*64)|b)%65536;s.p.drawCasterAfterBody(c,s.b,camera);const [x,y]=c.writes[0];
   assert.equal(word(c.data,(y*c.canvas.width+x)*4),expected);
  }
 });
 await test('sound defaults off, each successor obeys current toggle/volume, playing audio ends naturally',()=>{
  const s=setup();s.start();assert.equal(s.audio.sounds.length,0);s.p.setSoundEnabled(true);s.p.setVolume(.3);s.advance(18);assert.equal(s.audio.sounds.length,1);assert.equal(s.audio.sounds[0].volume,.3);
  s.p.setVolume(2);assert.equal(s.audio.sounds[0].volume,1);assert.equal(s.p.setVolume(NaN),false);s.p.setSoundEnabled(false);assert.equal(s.audio.sounds[0].pauses,1);
  s.p.setSoundEnabled(true);s.b.actor.pos={x:effect(s,1).pos.x,y:effect(s,1).pos.y+20};s.advance();assert.equal(s.audio.sounds.length,2);const hit=s.audio.sounds[1];s.advance(31);assert.equal(hit.pauses,0);hit.onended();assert.equal(s.p.sounds.size,0);
 });
 await test('late and rejected audio promises cannot resurrect after completion/reset/dispose or overwrite newer cast',async()=>{
  let resolve;const audio=audioHarness(()=>new Promise(r=>resolve=r)),s=setup({audio});s.p.setSoundEnabled(true);s.start();const old=audio.sounds[0],onplaying=old.onplaying;s.time(1500);resolve();await Promise.resolve();await Promise.resolve();assert.equal(s.p.sounds.size,0);assert(old.pauses>=1);onplaying();assert.equal(s.p.sounds.size,0);
  for(const action of ['reset','destroy','disable','replace']){
   let resolve;const audio=audioHarness(()=>new Promise(r=>resolve=r)),t=setup({audio});t.p.setSoundEnabled(true);t.start();const old=audio.sounds[0],late=old.onplaying;
   if(action==='reset')t.p.reset(null);else if(action==='destroy')t.p.destroy();else if(action==='disable')t.p.setSoundEnabled(false);else t.p.retainActors({...t.b,caster:{...t.b.caster}});
   resolve();await Promise.resolve();await Promise.resolve();late();assert.equal(t.p.sounds.size,0);assert(old.pauses>=1);assert.equal(old.onended,null);
  }
  const rejection=setup({audio:audioHarness(()=>Promise.reject(new Error('blocked')))});rejection.p.setSoundEnabled(true);rejection.start();await Promise.resolve();await Promise.resolve();assert.equal(rejection.p.sounds.size,0);
 });
 await test('each motion/finite sound has late-onset expiry and error/throw disposal without affecting visuals',()=>{
  for(const level of [1,3]){const s=setup({level,audio:audioHarness(()=>{})});s.p.setSoundEnabled(true);s.start();s.time(2000);s.advance(1,false);assert.equal(s.p.sounds.size,0);assert(s.p.current)}
  for(const factory of [()=>{throw Error('blocked')},()=>({play(){throw Error('blocked')},pause(){}})]){const s=setup({audio:{sounds:[],audioFactory:factory}});s.p.setSoundEnabled(true);assert(s.start());assert(s.p.current);assert.equal(s.p.sounds.size,0)}
  const s=setup();s.p.setSoundEnabled(true);s.start();s.audio.sounds[0].onerror();assert.equal(s.p.sounds.size,0);assert.equal(s.audio.sounds[0].pauses,1);
 });
 await test('receipt dedup capacity cannot evict and replay old effects',()=>{const s=setup();for(let i=0;i<256;i++)assert(s.start(String(i)));assert.equal(s.start('256'),false);assert.equal(s.start('0'),false)});
 await test('verified419 hit starts only at impact, full12 steps/24 phases and outlives level3 impact particles',()=>{
  for(const level of [1,3]){
   const s=setup({level});Object.assign(s.b,{targetAction:0,targetAction4Steps:12});s.start();assert.equal(s.p.targetPose(s.b),null);
   for(let i=0;i<80&&!s.p.current.targetPoseState;i++)s.advance();
   assert.deepEqual(s.p.targetPose(s.b),{action:4,direction:6,step:0});
   s.p.step25ms(s.b);assert.equal(s.p.targetPose(s.b).step,0);
   s.advance();assert.equal(s.p.targetPose(s.b).step,0);s.advance();assert.equal(s.p.targetPose(s.b).step,1);
   s.advance(13);if(level===3)assert(s.p.current.effects.every(e=>e.removed));
   assert.equal(s.p.targetPose(s.b).step,7);s.advance(7);assert.equal(s.p.targetPose(s.b).step,11);
   s.advance();assert.equal(s.p.targetPose(s.b).step,11);s.advance();assert.equal(s.p.targetPose(s.b),null);
  }
 });
 await test('unverified clips, nonidle and dead targets never queue hit pose for later replay',()=>{
  for(const fields of [{resource:420},{targetAction4Steps:0},{targetAction:2},{targetAction:1},{targetAction:5},{dead:true}]){
   const s=setup({level:3});Object.assign(s.b,{targetAction:0,targetAction4Steps:12},fields);s.start();s.advance(20);assert.equal(s.p.targetPose(s.b),null);
   Object.assign(s.b,{targetAction:0,dead:false});s.advance(2);assert.equal(s.p.targetPose(s.b),null);
  }
 });
 await test('later attack, move, death, clip change and generation retire hit with no resume',()=>{
  for(const change of [b=>b.targetAction=2,b=>b.targetAction=1,b=>b.dead=true,b=>b.targetAction4Steps=0,b=>b.entry_generation++]){
   const s=setup({level:3});Object.assign(s.b,{targetAction:0,targetAction4Steps:12});s.start();for(let i=0;i<80&&!s.p.current.targetPoseState;i++)s.advance();
   change(s.b);assert.equal(s.p.targetPose(s.b),null);Object.assign(s.b,{targetAction:0,targetAction4Steps:12,dead:false});s.advance();assert.equal(s.p.targetPose(s.b),null);
  }
 });
 if(process.argv[2])await test('explicit original pack: full 33 frames / 160270 pixels hash-match archived source and all levels render',()=>{
  const box={window:{}};vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'),box);const pack=box.window.LRMM_LOW_FIREBALL_ASSETS;assert(new Presentation(pack).pack);let frames=0,pixels=0;
  for(const [key,resource] of Object.entries(pack.resources))for(const [i,frame] of resource.frames.entries()){
   const bytes=Buffer.alloc(frame.pixels.length*7);frame.pixels.forEach(([x,y,keep,color],j)=>{const n=j*7;bytes.writeUInt16LE(x,n);bytes.writeUInt16LE(y,n+2);bytes.writeUInt8(keep,n+4);bytes.writeUInt16LE(color,n+5)});
   assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),evidence.assets[key].frames[i].decoded_xy_keep_rgb555_sha256);frames++;pixels+=frame.pixels.length;
  }
  assert.equal(frames,33);assert.equal(pixels,160270);
  for(const level of [1,2,3,4]){const s=setup({pack,level});s.start();let draws=0;for(let i=0;i<100&&s.p.current;i++){draws+=Number(s.p.drawCasterAfterBody(canvas(),s.b,camera));draws+=Number(s.p.drawTargetAfterBody(canvas(),s.b,camera));s.advance()}assert(draws>0);assert.equal(s.p.current,null)}
 });
 console.log(`${groups} low fireball groups passed; synthetic sparse fixture${process.argv[2]?' + explicit full original pack':' only (no original pixel claim)'}`);
})().catch(e=>{console.error(e);process.exitCode=1});
