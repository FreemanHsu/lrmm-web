'use strict';
const assert=require('node:assert/strict');
const Presentation=require('../../web/area-damage-presentation.js');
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
const areaEvidence=require('../../docs/evidence/t883-area-damage-visual-source/source.json');
function areaPack(){
 const e=areaEvidence.center_effect;
 return {schema_version:1,profile:'area-damage13-low-fireball-ef296-original-v1',tick_ms:25,pixel_fields:['x','y','keep','rgb555'],
  evidence_sha256:'62f8f04740ab3d79c33f11cca93a672ba7f33702728de0d4e0ef662560e66839',source_sha256:json(areaEvidence.source_sha256),
  target_families:{'1':{script:230,low_family:'1-2'},'2':{script:231,low_family:'3-4'}},sounds:[],
  effects:[{resource:'ef296',script:'spl232',slot:0,trigger:1,active:1,attach:2,pass:4,direction:0,action:0,offset:[0,0],
   ticks_per_step:2,timer_calls_per_tick:2,completion_step:55,completion_frame:0,successor_trigger:null,creation_sound:219,
   cleanup_rule:'target_completed_check',motion:0,posture:1,loaded_by_sound_sct:false,playable_sound:null,
   frames:e.frames.map(f=>({x:f.x,y:f.y,width:f.width,height:f.height,pixels:[[0,0,30,1024]]})),
   steps:e.ina.actions[0].steps.map(s=>({frame:s.layers[0].frame,flags:s.layers[0].flags,visible:true,events:json(s.events)}))}]};
}
function bindings(){
 const caster={pos:{x:300,y:200}};
 return [16,2048].map((id,i)=>({key:'4:'+id,resource:419,entry_generation:2,actor:{pos:{x:300+i*160,y:200+i*50}},caster,
  mapWidth:256,mapHeight:256,logicTick:40,ownerCell:{x:2,y:2},targetCell:{x:3+i,y:2+i},targetDirection:6,dead:false,targetAction:0,targetAction4Steps:12}));
}
const target=b=>({key:b.key,resource:b.resource,entry_generation:b.entry_generation});
const row=b=>({kind:4,id:Number(b.key.slice(2)),raw_result:1,value:200,target:target(b),death_observed:false,damage_applied:true});
function operation(bs,level=1,id='one'){return {kind:'area_damage',skill:13,level,status:'confirmed',request_id:id,epoch:7,target:target(bs[0]),
 expected:{mp:1000,cost:level===1?70:100},mp_observed:true,area_observed:true,raw_result:1,results:bs.map(row)}}
function audioHarness(play=s=>s.onplaying()){
 const sounds=[];return {sounds,audioFactory:url=>{const s={url,pauses:0,currentTime:1,play(){return play(this)},pause(){this.pauses++}};sounds.push(s);return s}};
}
function setup({low=syntheticPack(),area=areaPack(),audio=audioHarness(),level=1,petArt}={}){
 let now=1000;const context={world:{map:'111'},epoch:7,generation:3},bs=bindings();
 const p=new Presentation(low,area,{now:()=>now,audioFactory:audio.audioFactory,petArt});p.reset(context);
 return {p,bs,context,audio,start:(op=operation(bs,level))=>p.observe(op,context,bs),time:t=>now=t,
 advance:(n=1)=>{for(let i=0;i<n;i++){bs.forEach(b=>b.logicTick++);now+=25;p.step25ms(bs)}}};
}
const camera={x:0,y:0};let groups=0;
async function test(name,run){await run();groups++;console.log('PASS '+name)}
(async()=>{
 await test('synthetic: every template uses its own validated action 3 timeline',()=>{
  for(const type of [0,1,2,3]){
   const s=setup();s.context.world.player={type};assert(s.start());
   const direction=s.p.casterPose().direction,end=type<2?750:800,last=type<2?19:20;
   const steps=Array.from({length:last+1},(_,i)=>({tile:i,ms:i%2?25:50}));
   const atlas={character_type:type,clips:[{action:3,direction,duration_ms:end,steps}]};
   s.advance(end/25-1);
   assert.equal(s.p.casterPose(type,atlas).step,last);
   assert.equal(s.p.casterPose(type,{...atlas,character_type:type^1}),null);
   assert.equal(s.p.casterPose(type^1,{...atlas,character_type:type^1}),null);
   steps[0].ms=25;assert.equal(s.p.casterPose(type,atlas),null);steps[0].ms=50;
   s.advance();
   assert.equal(s.p.casterPose(type,atlas),null);
  }
 });
 await test('strict original source and center schema including event18, silent219, sparse ordering and family references',()=>{
  assert(setup().p.areaPack);assert(setup().p.pack);
  const edits=[p=>p.profile='other',p=>p.evidence_sha256='0'.repeat(64),p=>delete p.source_sha256['data/script/spl232.sct'],
   p=>p.target_families['2'].low_family='1-2',p=>p.target_families['1'].script=170,p=>p.sounds.push({id:219}),
   p=>p.effects[0].loaded_by_sound_sct=true,p=>p.effects[0].playable_sound=219,p=>p.effects[0].creation_sound=0,
   p=>p.effects[0].motion=1,p=>p.effects[0].posture=0,p=>p.effects[0].timer_calls_per_tick=1,p=>p.effects[0].completion_step=56,
   p=>p.effects[0].steps[18].events[0]=-1,p=>p.effects[0].steps[17].events[0]=219,p=>p.effects[0].steps[55].frame=0,
   p=>p.effects[0].frames[0].x++,p=>p.effects[0].frames[0].pixels=[[0,0,31,0]],p=>p.effects[0].frames[0].pixels=[[0,0,0,1],[0,0,0,2]]];
  for(const edit of edits){const pack=areaPack();edit(pack);const s=setup({area:pack});assert.equal(s.p.areaPack,null);assert.equal(s.start(),false)}
  const low=syntheticPack();low.families['1-2'].speed=16;assert.equal(setup({low}).p.pack,null);
 });
 await test('only fresh confirmed13 two-level rows; malformed and foreign/history/failed receipts do not start',()=>{
  const edits=[o=>o.skill=8,o=>o.kind='fireball',o=>o.level=3,o=>o.level='1',o=>o.epoch++,o=>o.prior_session=true,o=>o.snapshot=true,
   ...['history','http','snapshot'].map(v=>o=>o.source=v),...['pending','failed','rejected','conflict','unconfirmed'].map(v=>o=>o.status=v),
   o=>o.mp_observed=false,o=>o.area_observed=false,o=>o.raw_result=0,o=>o.target.key='4:1024',o=>o.results.push(o.results[0]),
   o=>o.results[0].target.key='4:0016',o=>o.results[0].id=8192,o=>o.results[0].value=-1,o=>o.results[0].damage_applied='true',o=>o.request_id='bad id'];
  for(const edit of edits){const s=setup(),op=operation(s.bs);edit(op);assert.equal(s.start(op),false);assert.equal(s.p.seen.size,0)}
  const s=setup();assert(s.start());assert.equal(s.start(),false);assert.equal(s.p.instances.length,2);
 });
 await test('two levels have independent target slots and repeated caster sounds; final valid row controls direction',()=>{
  for(const level of [1,2]){const s=setup({level});s.p.setSoundEnabled(true);assert(s.start());const [a,b]=s.p.instances;
   assert.notEqual(a.effects,b.effects);assert.notEqual(a.effects[0],b.effects[0]);assert.equal(a.effects[0].spec.resource,level===1?'ef002':'ef011');
   assert.deepEqual(s.audio.sounds.map(x=>x.url),Array(2).fill(level===1?'fireball-low/0085.wav':'fireball-low/0086.wav'));
   assert.equal(s.p.casterPose().direction,2);assert(a.ground);assert.equal(b.ground,undefined);
   if(level===1){s.advance(18);assert.equal(a.effects.length,2);assert.equal(b.effects.length,2);assert.equal(s.audio.sounds.length,4);assert.equal(a.effects[1].timer,0)}
  }
  const s=setup(),op=operation(s.bs);op.results.push({...row(s.bs[1]),id:8191,target:{...target(s.bs[1]),key:'4:8191'}});assert(s.start(op));assert.equal(s.p.casterPose().direction,2);
 });
 await test('resisted primary and 13-bit secondary have an independent timer, no hurt pose or asset changes',()=>{
  for(const level of [1,2]){
   const petArt={resistanceLayer:()=>({timer_calls_per_tick:1,ticks_per_step:2,completion_step:29,
    steps:Array.from({length:30},(_,frame)=>({frame,visible:true})),frames:Array.from({length:30},(_,i)=>i),
    draw:(ctx,index,pos)=>{ctx.overlay={index,pos};return true}})};
   const s=setup({petArt}),op=operation(s.bs,level);
   s.bs[1].actor.pos={...s.bs[1].caster.pos};
   op.results.forEach(r=>Object.assign(r,{raw_result:14,value:0,damage_applied:false}));
   const before=json(op);
   assert(s.start(op));assert(!s.start(op));assert.equal(s.p.instances.length,2);
   const [center,other]=s.p.instances;
   assert(center.ground);assert(!other.ground);assert(center.resistance);assert(other.resistance);
   for(let tick=0;tick<58;tick++){
    const c=canvas();s.p.drawTargetAfterBody(c,s.bs[1],camera);
    assert.equal(c.overlay.index,Math.floor(tick/2));assert.deepEqual(c.overlay.pos,s.bs[1].actor.pos);
    assert.equal(other.targetPoseState,null);assert.equal(s.p.targetPose(s.bs[1]),null);
    s.p.step25ms(s.bs);assert.equal(other.tick,tick);
    s.advance();
   }
   assert(other.resistance.completed);s.advance();assert(other.resistance.removed);
   assert.deepEqual(op,before);
   for(const bad of [{value:1},{damage_applied:true}]){
    const d=setup({petArt}),malformed=operation(d.bs,level);
    Object.assign(malformed.results[0],op.results[0],bad);
    assert(!d.start(malformed));assert.equal(d.p.instances.length,0);
   }
   const fresh=setup({petArt});assert(fresh.start(op));
   fresh.bs[1].entry_generation++;fresh.p.retainActors(fresh.bs);
   assert.equal(fresh.p.instances.length,1);assert(fresh.p.instances[0].center);
  }
 });
 await test('empty/unbound or missing resist art consumes once and retires old chains',()=>{
  for(const change of [o=>o.results=[],o=>o.results=o.results.map(r=>({...r,target:null,damage_applied:false})),
   o=>o.results=o.results.map(r=>({...r,raw_result:14,value:0,damage_applied:false}))]){
   const s=setup();s.start();const op=operation(s.bs,1,'next');change(op);assert.equal(s.start(op),false);assert.equal(s.p.instances.length,0);assert(s.p.seen.has('next'));
   assert.equal(s.start(operation(s.bs,1,'next')),false);
  }
  for(const mutation of [o=>o.results.shift(),o=>o.results[0].target.entry_generation++,o=>o.results[0].target.resource++]){
   const s=setup(),op=operation(s.bs);mutation(op);assert(s.start(op));assert.equal(s.p.instances.length,1);assert(!s.p.instances[0].ground);
  }
  const s=setup();s.bs.push(s.bs[0]);assert(s.start(operation(s.bs.slice(0,2))));assert.equal(s.p.instances.length,1);assert(!s.p.instances[0].ground);
 });
 await test('invalid binding does not block other rows, and 13bit subordinate identities do not widen old skill8 gate',()=>{
  for(const change of [b=>b.actor.pos.x+=.5,b=>b.caster=b.actor,b=>b.mapWidth=0,b=>b.logicTick=-1,b=>b.ownerCell.x=256,b=>b.dead=undefined]){
   const s=setup();change(s.bs[0]);assert(s.start());assert.equal(s.p.instances.length,1);assert.equal(s.p.instances[0].actors.key,'4:2048');
  }
  const s=setup();s.bs[1].key='4:8191';assert(s.start());assert.equal(s.p.instances.length,2);
  const bad=setup();bad.bs[1].key='4:8192';assert.equal(bad.start(),false);
 });
 await test('25ms only: same/old phase ignored, skipped phases not caught up, draw and wallclock never advance',()=>{
  const s=setup();s.start();const before=json(s.p.instances),world=json({context:s.context,bs:s.bs});s.time(999999);
  for(let i=0;i<3;i++){s.p.drawBackground(canvas(),s.bs,camera);s.p.drawCasterAfterBody(canvas(),s.bs,camera);s.bs.forEach(b=>s.p.drawTargetAfterBody(canvas(),b,camera));s.p.casterPose();s.bs.forEach(b=>s.p.targetPose(b))}
  assert.deepEqual(json(s.p.instances),before);assert.deepEqual(json({context:s.context,bs:s.bs}),world);
  assert.equal(s.p.step25ms(s.bs),false);s.bs.forEach(b=>b.logicTick--);assert.equal(s.p.step25ms(s.bs),false);
  s.bs.forEach(b=>b.logicTick+=100);assert(s.p.step25ms(s.bs));assert(s.p.instances.every(i=>i.tick===1));assert.equal(s.p.instances[0].ground.step,1);
 });
 await test('center immediate background, real target following, exactly55 phases then zero frame until next phase, no219',()=>{
  const s=setup({level:2});s.p.setSoundEnabled(true);s.start();const center=s.p.instances[0],g=center.ground,c=canvas();
  assert(s.p.drawBackground(c,s.bs,camera));assert.deepEqual(c.writes[0].slice(0,2),[211,105]);
  s.bs[0].actor.pos={x:320,y:220};const moved=canvas();s.p.drawBackground(moved,s.bs,camera);assert.deepEqual(moved.writes[0].slice(0,2),[231,125]);
  s.advance(18);assert.equal(g.step,18);assert.deepEqual(g.spec.steps[g.step].events,[219,-1,-1,-1,-1]);
  s.advance(36);assert.equal(g.step,54);assert.equal(g.completed,false);assert(center.effects.every(e=>e.removed));
  s.advance();assert(g.completed);assert.equal(g.step,0);assert.equal(g.removed,false);assert(s.p.drawBackground(canvas(),s.bs,camera));
  assert.equal(s.p.step25ms(s.bs),false);assert.equal(g.removed,false);s.advance();assert(g.removed);assert.equal(s.p.drawBackground(canvas(),s.bs,camera),false);
  assert(s.audio.sounds.every(a=>!a.url.includes('219')));
 });
 await test('target draw is per owner with no sibling removal; caster draw retains all charge slots and target Y ordering is host-owned',()=>{
  const s=setup();s.start();const c=canvas();assert(s.p.drawCasterAfterBody(c,s.bs,camera));assert.equal(c.writes.length,2);
  assert.equal(s.p.drawTargetAfterBody(canvas(),s.bs[0],camera),false);assert.equal(s.p.instances.length,2);
  s.advance(18);const first=canvas(),second=canvas();assert(s.p.drawTargetAfterBody(first,s.bs[0],camera));assert(s.p.drawTargetAfterBody(second,s.bs[1],camera));
  assert.equal(first.writes.length,1);assert.equal(second.writes.length,1);assert.equal(s.p.instances.length,2);
  // Reversed caller bindings do not reorder stored server rows/caster direction.
  assert(s.p.drawBackground(canvas(),[...s.bs].reverse(),camera));assert.equal(s.p.casterPose().direction,2);
 });
 await test('center never starts action4, noncenter verified419 gets24 phases and death/attack interrupt without replay',()=>{
  const s=setup({level:2});s.bs[1].actor.pos={...s.bs[1].caster.pos};s.start();s.advance();
  assert.equal(s.p.targetPose(s.bs[0]),null);assert.deepEqual(s.p.targetPose(s.bs[1]),{action:4,direction:6,step:0});
  s.advance(23);assert.equal(s.p.targetPose(s.bs[1]).step,11);s.advance();assert.equal(s.p.targetPose(s.bs[1]),null);
  for(const fields of [{resource:420},{targetAction:2},{targetAction4Steps:0},{dead:true}]){
   const t=setup({level:2});Object.assign(t.bs[1],fields);t.bs[1].actor.pos={...t.bs[1].caster.pos};t.start();t.advance();assert.equal(t.p.targetPose(t.bs[1]),null);
  }
  for(const mutate of [b=>b.dead=true,b=>b.targetAction=2,b=>b.targetAction4Steps=0]){
   const t=setup({level:2});t.bs[1].actor.pos={...t.bs[1].caster.pos};t.start();t.advance();mutate(t.bs[1]);assert.equal(t.p.targetPose(t.bs[1]),null);
   Object.assign(t.bs[1],{dead:false,targetAction:0,targetAction4Steps:12});t.advance();assert.equal(t.p.targetPose(t.bs[1]),null);
  }
 });
 await test('same-generation death preserves particles and ground, but replacement/removal/generation/map-size invalidates only affected actor',()=>{
  const s=setup();s.bs.forEach(b=>b.dead=true);assert(s.start());s.advance(18);assert.equal(s.p.instances.length,2);assert(s.p.instances[0].ground);assert(s.p.instances.every(i=>i.effects.length===2));
  for(const mutate of [bs=>bs.shift(),bs=>bs[0].actor={pos:{...bs[0].actor.pos}},bs=>bs[0].entry_generation++,bs=>bs[0].resource++,bs=>bs[0].mapWidth=128,bs=>bs[0].actor.pos.x+=.5]){
   const t=setup();t.p.setSoundEnabled(true);t.start();mutate(t.bs);assert(t.p.retainActors(t.bs));assert.equal(t.p.instances.length,1);assert.equal(t.audio.sounds[0].pauses,1);assert.equal(t.audio.sounds[1].pauses,0);
  }
 });
 await test('context/map/epoch/generation/offline/dispose isolates objects and snapshot reset never replays same request',()=>{
  for(const mutate of [c=>c.world={},c=>c.world.map='112',c=>c.epoch++,c=>c.generation++]){
   const s=setup();s.p.setSoundEnabled(true);s.start();mutate(s.context);assert.equal(s.p.drawBackground(canvas(),s.bs,camera),false);assert.equal(s.p.instances.length,0);assert(s.audio.sounds.every(a=>a.pauses===1));
  }
  const s=setup();s.start();s.p.reset(s.context);assert.equal(s.start(),false);s.p.reset(null);assert.equal(s.start(),false);
  const next={...s.context,generation:4};s.p.reset(next);assert.equal(s.start(),false);assert(s.p.observe(operation(s.bs),next,s.bs));
  s.p.destroy();s.p.reset(next);assert.equal(s.p.observe(operation(s.bs,1,'after'),next,s.bs),false);
 });
 await test('caster alternating50/25ms expires at750ms; cancellation leaves all target/ground effects',()=>{
  const s=setup();s.start();for(let step=0;step<20;step++){assert.equal(s.p.casterPose().step,step);s.advance(step%2?1:2)}assert.equal(s.p.casterPose(),null);
  const t=setup();t.start();t.p.cancelPose();assert.equal(t.p.casterPose(),null);t.advance(18);assert(t.p.instances.every(i=>i.effects.length===2));assert(t.p.instances[0].ground);
 });
 await test('independent slot audio natural endings, disable stops without catch-up and enabled successors use current volume',()=>{
  const s=setup();s.start();s.p.setSoundEnabled(true);assert.equal(s.audio.sounds.length,0);s.p.setVolume(.3);s.advance(18);
  assert.equal(s.audio.sounds.length,2);assert(s.audio.sounds.every(a=>a.volume===.3));s.p.setSoundEnabled(false);assert(s.audio.sounds.every(a=>a.pauses===1));
  s.p.setSoundEnabled(true);assert.equal(s.audio.sounds.length,2);s.advance();assert.equal(s.audio.sounds.length,3);const hit=s.audio.sounds[2];s.advance(31);assert.equal(hit.pauses,0);hit.onended();assert(!s.p.sounds.has(hit));
 });
 await test('late audio promises cannot resurrect after expiry/reset/removal/disable or affect another target',async()=>{
  for(const stop of [s=>s.p.reset(null),s=>s.p.destroy(),s=>s.p.setSoundEnabled(false),s=>{s.bs.shift();s.p.retainActors(s.bs)},s=>{s.time(2000);s.advance()}]){
   const resolvers=[],s=setup({audio:audioHarness(()=>new Promise(resolve=>resolvers.push(resolve)))});s.p.setSoundEnabled(true);s.start();const sound=s.audio.sounds[0],late=sound.onplaying;
   stop(s);resolvers[0]();await Promise.resolve();await Promise.resolve();late();assert(!s.p.sounds.has(sound));assert(sound.pauses>=1);
  }
  const s=setup({audio:audioHarness(()=>Promise.reject(Error('blocked')))});s.p.setSoundEnabled(true);s.start();await Promise.resolve();await Promise.resolve();assert.equal(s.p.sounds.size,0);assert.equal(s.p.instances.length,2);
 });
 await test('dedup capacity does not evict consumed receipts',()=>{
  const s=setup();for(let n=0;n<256;n++)assert(s.start(operation(s.bs,1,String(n))));assert.equal(s.start(operation(s.bs,1,'256')),false);assert.equal(s.start(operation(s.bs,1,'0')),false);
 });
 console.log(`${groups} area damage groups passed; synthetic sparse fixtures only (no original pixel/live/Windows claim)`);
})().catch(e=>{console.error(e);process.exitCode=1});
