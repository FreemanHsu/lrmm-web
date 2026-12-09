'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const P=require('../../web/owner-snatcher-presentation.js');
const bytes=fs.readFileSync(path.join(__dirname,'../../docs/evidence/t993-snatcher-presentation/source.json')),source=JSON.parse(bytes);
const clone=x=>JSON.parse(JSON.stringify(x));
function pack(){
 const inputs=['MixMaster.exe','data/script/skillinfo.sct','data/script/Sound.sct','data/script/spl146.sct','data/sprite/ef230.an','data/sprite/ef230.ina','data/effect/0094.wav','data/sprite/hg000.ina'];
 const original=source.effects.ef230;
 const effect={resource:'ef230',script:'spl146',format:'marked_rgb565',active:1,trigger:1,attach:2,pass:1,action:0,direction:0,offset:[0,0],posture:1,motion:0,ticks_per_step:2,completion_step:37,creation_sound:94,steps:original.steps.map(({frame,flags,visible})=>({frame,flags,visible})),frames:original.frames.map(({x,y,width,height})=>({x,y,width,height,pixels:[[0,0,0,0x1234]]}))};
 return {schema_version:1,profile:'owner5lv7-spl146-ef230-v1',tick_ms:25,evidence_sha256:crypto.createHash('sha256').update(bytes).digest('hex'),source_sha256:Object.fromEntries(inputs.map(k=>[k,source.source_sha256[k]])),effects:{ef230:effect},base:'ef230',caster:{type:0,action:3,step_ms:Array.from({length:20},(_,i)=>i%2?25:50)},sounds:{94:{id:94,file:'0094.wav',sha256:source.source_sha256['data/effect/0094.wav'],sample_rate:22050,channels:2,sample_width:2,sample_frames:40435}}};
}
function fixture({enabled=true,autoPlaying=true,assets=pack()}={}){
 let time=0;const sounds=[];
 const p=new P(assets,{now:()=>time,soundEnabled:enabled,audioFactory:url=>{
  const s={url,plays:0,pauses:0,currentTime:7,play(){this.plays++;if(autoPlaying)this.onplaying()},pause(){this.pauses++}};sounds.push(s);return s;
 }});
 const c={world:{map:'003',player:{type:0,hp:50,mp:875}},epoch:592,generation:3};p.reset(c);
 const b={key:'4:3',resource:1,entry_generation:2,logicTick:100,actor:{pos:{x:704,y:160},action:0,hp:99},ownerCell:{x:35,y:163},targetCell:{x:36,y:164},targetDirection:0,dead:false};
 const op={kind:'owner_snatcher',request_id:'req1',skill:5,level:7,target:{key:b.key,resource:b.resource,entry_generation:b.entry_generation},status:'confirmed',mp_observed:true,success_observed:true,hp_observed:true,raw_result:1,epoch:592};
 const tick=(n=1)=>{for(let j=0;j<n;j++){time+=25;b.logicTick++;p.advance(b)}};
 return {p,c,b,op,sounds,tick,setTime:n=>time=n};
}
function canvas(){
 const calls=[];return {calls,canvas:{width:1000,height:500},getImageData(x,y,width,height){calls.push({x,y,width,height});const data=new Uint8ClampedArray(width*height*4);data.fill(33);return {width,height,data}},putImageData(region){calls[calls.length-1].pixels=Array.from(region.data.slice(0,8))}};
}
test('fixed original skill5 level7 pack rejects other scripts/resources/sounds/timing/pixels',()=>{
 assert(P.validPack(pack()));
 for(const change of [p=>p.profile='owner_bind',p=>p.source_sha256.extra='x',p=>p.evidence_sha256='x',p=>p.effects.ef230.script='spl145',p=>p.base='ef220',p=>p.effects.ef230.creation_sound=98,p=>p.effects.ef308={},p=>p.effects.ef230.completion_step=38,p=>p.effects.ef230.steps[0].visible=false,p=>p.effects.ef230.frames[0].pixels=[[0,0,31,1]],p=>p.effects.ef230.frames[0].pixels=[[0,0,0,32768]],p=>p.effects.ef230.frames[0].pixels=[[1,0,0,1],[0,0,0,1]],p=>p.caster.type=1,p=>p.caster.step_ms[0]=25,p=>p.sounds[148]={},p=>p.sounds[94].sample_frames=1]){const a=pack();change(a);assert.equal(P.validPack(a),false)}
 const p=new P(null);assert(p.limitations.includes('invalid_asset_pack'));assert(Object.isFrozen(p.limitations));
});
test('only skill5 lv7 current confirmed1 MP/success/HP three proofs; all256 result bytes gated',()=>{
 for(let raw_result=0;raw_result<256;raw_result++){
  const f=fixture();assert.equal(f.p.observe({...f.op,raw_result},f.c,f.b),raw_result===1);assert.equal(f.sounds.length,raw_result===1?1:0);
 }
 for(const change of [o=>o.kind='pet_target',o=>o.kind='owner_bind',o=>o.skill=10,o=>o.level=6,o=>o.level=1,o=>o.status='pending',o=>o.status='unconfirmed',o=>o.status='rejected',o=>o.status='resisted',o=>o.mp_observed=false,o=>o.success_observed=false,o=>o.hp_observed=false,o=>delete o.hp_observed,o=>o.epoch++,o=>o.request_id='',o=>o.prior_session=true,o=>o.snapshot=true,o=>o.history=true,...['http','history','snapshot','prior_session'].map(v=>o=>o.source=v)]){
  const f=fixture();change(f.op);assert.equal(f.p.observe(f.op,f.c,f.b),false);assert.equal(f.p.current,null);assert.equal(f.sounds.length,0);assert.equal(f.p.casterPose(),null);
 }
});
test('exact T993 trace tick0..75, complete1850 cleanup1875, no successor or owner particle',()=>{
 const f=fixture();assert(f.p.observe(f.op,f.c,f.b));assert.equal(f.p.current.effects.length,1);
 const e=f.p.current.effects[0];
 for(const row of source.effects.ef230.synthetic_trace){
  if(row.tick)f.tick();
  assert.equal(e.step,row.step,'step at '+row.tick);assert.equal(e.spec.steps[e.step].frame,row.frame);
  assert.equal(e.completed,row.completed);assert.equal(e.removed,row.deleted);
  assert.equal(!!f.p.current,!row.deleted);
 }
 assert.equal(f.sounds.length,1);assert.equal(f.sounds[0].pauses,0);assert.equal(f.p.current,null);
 f.p.retainTarget(null);assert.equal(f.sounds[0].pauses,1);
});
test('one marked layer at current target foot after body; draw never advances time',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);
 const ctx=canvas();assert(f.p.drawTargetAfterBody(ctx,f.b,{x:0,y:-100}));assert.equal(ctx.calls.length,1);
 assert.deepEqual(ctx.calls[0].pixels,[33,138,165,33,33,33,33,33]);
 assert.deepEqual([ctx.calls[0].x,ctx.calls[0].y],[674,103]);
 f.b.actor.pos.x+=10.5;f.p.drawTarget(ctx,f.b,{x:0,y:-100});assert.equal(ctx.calls[1].x,685);
 assert.equal(f.p.current.tick,0);assert.equal(f.p.targetPose(f.b),null);
});
test('explicit monotonic phases only; same/old tick and render do not advance; jumps one phase',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);assert(!f.p.advance(f.b));assert.equal(f.p.current.tick,0);
 f.b.logicTick--;assert(!f.p.step25ms(f.b));assert.equal(f.p.current.tick,0);
 f.b.logicTick+=100;assert(f.p.advance(f.b));assert.equal(f.p.current.tick,1);
 f.setTime(100000);for(let i=0;i<5;i++){f.p.casterPose();f.p.drawTarget(canvas(),f.b,{x:0,y:0})}assert.equal(f.p.current.tick,1);
});
test('type0 action3 alternating 50/25 for750ms, cancellation independent from particles',()=>{
 const f=fixture();f.p.observe(f.op,f.c,f.b);assert.deepEqual(f.p.casterPose(),{action:3,direction:2,step:0});
 const observed=[];for(let t=0;t<30;t++){observed.push(f.p.casterPose().step);f.tick()}
 assert.deepEqual(observed,Array.from({length:10},(_,i)=>[2*i,2*i,2*i+1]).flat());assert.equal(f.p.casterPose(),null);assert(f.p.current);
 const g=fixture();g.p.observe(g.op,g.c,g.b);g.p.cancelPose();g.tick();assert.equal(g.p.casterPose(),null);assert(g.p.current);
 for(const type of [1,2,3,undefined]){const h=fixture();h.c.world.player.type=type;assert(!h.p.observe(h.op,h.c,h.b));assert.equal(h.p.current,null);h.c.world.player.type=0;assert(!h.p.observe(h.op,h.c,h.b))}
});
test('missing assets/target consume receipt; late assets or replacement binding cannot backfill',()=>{
 const f=fixture({assets:null});assert(!f.p.observe(f.op,f.c,f.b));f.p.pack=pack();assert(!f.p.observe(f.op,f.c,f.b));assert.equal(f.p.current,null);
 for(const change of [b=>b.key='4:4',b=>b.resource++,b=>b.entry_generation++,b=>b.actor=null,b=>b.actor.pos.x=NaN,b=>b.dead=0,b=>delete b.logicTick,b=>b.logicTick=NaN]){
  const g=fixture(),bad=clone(g.b);change(bad);assert(!g.p.observe(g.op,g.c,bad));assert(!g.p.observe(g.op,g.c,g.b));
 }
 const g=fixture();assert(!g.p.observe(g.op,g.c,null));assert(!g.p.observe(g.op,g.c,g.b));
});
test('duplicates and same-context resets cannot replay, cap fails closed; fresh context allowed',()=>{
 const f=fixture();assert(f.p.observe(f.op,f.c,f.b));assert(!f.p.observe(f.op,f.c,f.b));assert.equal(f.sounds.length,1);
 f.p.reset(null);f.p.reset(f.c);assert(!f.p.observe(f.op,f.c,f.b));
 for(let i=1;i<256;i++)assert(!f.p.observe({...f.op,request_id:'r'+i},f.c,null));
 assert.equal(f.p.seen.size,256);assert(!f.p.observe({...f.op,request_id:'overflow'},f.c,f.b));
 const next={...f.c,generation:4};f.p.reset(next);assert(f.p.observe({...f.op,request_id:'fresh'},next,f.b));
});
test('world/epoch/stream/map and target identity replacement retire effects and sounds',()=>{
 const f=fixture();assert(!f.p.observe(f.op,{...f.c},f.b));
 for(const change of [g=>g.c.world={},g=>g.c.epoch++,g=>g.c.generation++,g=>g.c.world.map='004',g=>g.p.reset(null),g=>g.p.destroy()]){
  const g=fixture();g.p.observe(g.op,g.c,g.b);change(g);assert.equal(g.p.casterPose(),null);assert.equal(g.p.current,null);assert.equal(g.sounds[0].pauses,1);
 }
 for(const change of [b=>b.actor=clone(b.actor),b=>b.resource++,b=>b.entry_generation++,b=>b.key='4:5']){
  const g=fixture();g.p.observe(g.op,g.c,g.b);change(g.b);assert(!g.p.retainTarget(g.b));assert.equal(g.sounds[0].pauses,1);assert(!g.p.drawTarget(canvas(),g.b,{x:0,y:0}));
 }
});
test('same-generation death retains finite layer; HP/damage/tail values never change intensity or authority',()=>{
 for(const value of [0,1,65535]){
  const f=fixture();f.b.dead=true;f.b.actor.action=5;f.b.actor.hp=0;
  const before=clone({world:f.c.world,actor:f.b.actor});f.op.hp_after=value;f.op.damage=value;f.op.tail='ffffffff';
  const opBefore=clone(f.op);f.p.observe(f.op,f.c,f.b);f.tick(20);assert(f.p.drawTarget(canvas(),f.b,{x:0,y:0}));assert.equal(f.p.targetPose(f.b),null);
  assert.equal(f.p.current.effects.length,1);assert.equal(f.p.current.effects[0].spec.resource,'ef230');f.tick(55);assert.equal(f.p.current,null);
  assert.deepEqual(f.op,opBefore);assert.deepEqual(f.c.world,before.world);assert.deepEqual(f.b.actor,before.actor);assert.equal(f.sounds.length,1);
 }
});
test('single94 full PCM metadata, mute/volume natural end and no retroactive enable',()=>{
 assert.equal(pack().sounds[94].sample_frames*1000/pack().sounds[94].sample_rate,1833.7868480725624);
 const f=fixture({enabled:false});f.p.observe(f.op,f.c,f.b);assert.equal(f.sounds.length,0);f.p.setSoundEnabled(true);f.tick(75);assert.equal(f.sounds.length,0);
 const g=fixture();g.p.setVolume(.4);g.p.observe(g.op,g.c,g.b);assert.equal(g.sounds[0].url,'owner-snatcher/0094.wav');assert.equal(g.sounds[0].plays,1);assert.equal(g.sounds[0].volume,.4);g.p.setVolume(2);assert.equal(g.sounds[0].volume,1);assert(!g.p.setVolume(NaN));g.sounds[0].onended();assert.equal(g.p.soundStates.size,0);assert.equal(g.sounds[0].pauses,0);
 const h=fixture();h.p.observe(h.op,h.c,h.b);h.p.setSoundEnabled(false);assert.equal(h.sounds[0].pauses,1);assert.equal(h.p.soundStates.size,0);
});
test('pending audio expiry and late play promises cannot revive removed targets/contexts',async()=>{
 for(const action of [f=>f.tick(74),f=>{f.setTime(1850);f.p.retainTarget(f.b)},f=>f.p.retainTarget(null),f=>{f.b.actor=clone(f.b.actor);f.p.retainTarget(f.b)},f=>f.p.reset(null),f=>f.p.destroy(),f=>{f.c.world.map='004';f.p.retainTarget(f.b)}]){
  const f=fixture({autoPlaying:false});f.p.observe(f.op,f.c,f.b);const late=f.sounds[0].onplaying;action(f);late();assert(f.sounds[0].pauses>=1);assert.equal(f.p.soundStates.size,0);
 }
 for(const fail of [false,true]){
  const handles=[];const f=fixture();let pauses=0;f.p.audioFactory=()=>({play(){return new Promise((resolve,reject)=>handles.push({resolve,reject}))},pause(){pauses++}});f.p.observe(f.op,f.c,f.b);assert.equal(handles.length,1);f.p.reset(null);if(fail)handles[0].reject(Error('blocked'));else handles[0].resolve();await Promise.resolve();await Promise.resolve();assert.equal(f.p.soundStates.size,0);assert(pauses>=1);
 }
 const g=fixture();g.p.audioFactory=()=>{throw Error('unavailable')};assert(g.p.observe(g.op,g.c,g.b));assert(g.p.current);assert.equal(g.op.status,'confirmed');
});
