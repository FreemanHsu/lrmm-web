'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),path=require('node:path');
const P=require('../../web/owner-haste-presentation.js');
// Explicitly built isolated assets, never read or rebuild a shared web cache.
const pack=require(path.resolve(process.env.OWNER_HASTE_ASSETS||path.join(__dirname,'../../var/t980/pack/owner-haste-assets.js')));
const clone=x=>JSON.parse(JSON.stringify(x));
function fixture({playing=true,enabled=true,deferred=false}={}){
 let time=0;const sounds=[];
 const p=new P(pack,{now:()=>time,soundEnabled:enabled,audioFactory:url=>{
  const s={url,plays:0,pauses:0,currentTime:7,play(){this.plays++;if(playing)this.onplaying();if(deferred)return new Promise(resolve=>{this.resolve=resolve})},pause(){this.pauses++}};sounds.push(s);return s;
 }});
 const effects={epoch:595,kind:3,entity:7,complete:true,effects:[{skill:29,effect:14}],known_absent:[]};
 const c={world:{map:'003',player:{entity_id:7,type:0},skill_effects:effects},epoch:595,generation:3};
 const b={actor:{pos:{x:100,y:180},cell:{x:1,y:1},action:0,direction:6},entity:7,entry_generation:595,type:0,action:0,dead:false,logicTick:0,effects};
 const op={kind:'self_effect',skill:29,level:2,target:'self',request_id:'one',epoch:595,status:'confirmed',raw_result:1,mp_observed:true,success_observed:true,effect_observed:true,expected:{mp:200,cost:70,effect:14}};
 p.reset(c);
 const tick=(n=1)=>{for(let i=0;i<n;i++){time+=25;b.logicTick++;p.step25ms(b)}};
 return {p,c,b,op,sounds,tick,setTime:t=>time=t,start:()=>p.observe(op,c,b)};
}
function canvas(){
 const data=new Uint8ClampedArray(240*240*4);data.fill(127);const reads=[];
 return {data,reads,canvas:{width:240,height:240},getImageData(x,y,width,height){
  reads.push([x,y,width,height]);const region={width,height,data:new Uint8ClampedArray(width*height*4)};
  for(let py=0;py<height;py++)for(let px=0;px<width;px++)for(let c=0;c<4;c++)region.data[(py*width+px)*4+c]=data[((y+py)*240+x+px)*4+c];return region;
 },putImageData(r,x,y){for(let py=0;py<r.height;py++)for(let px=0;px<r.width;px++)for(let c=0;c<4;c++)data[((y+py)*240+x+px)*4+c]=r.data[(py*r.width+px)*4+c]}};
}
function freeze(x){if(x&&typeof x==='object'){Object.freeze(x);for(const v of Object.values(x))freeze(v)}return x}
test('strong fixed pack rejects pins, alias, timing, layers, frames and sound drift',()=>{
 assert(P.validPack(pack));
 for(const mutate of [p=>p.profile='other',p=>p.evidence_sha256='x',p=>p.source_sha256.extra='x',...Object.keys(pack.source_sha256).map(k=>p=>p.source_sha256[k]='x'),p=>p.creation_count=1,p=>p.effect.an_resource='ef257',p=>p.effect.completion_step=34,p=>p.effect.steps[0].visible=false,p=>p.effect.frames[0].pixels.pop(),p=>p.effect.frames[0].pixels[0][2]=31,p=>p.caster.direction=6,p=>p.sound.sample_frames=1]){const p=clone(pack);mutate(p);assert.equal(P.validPack(p),false)}
});
test('strict live self29lv2 confirmed1 three receipts and expected70/14',()=>{
 for(const extra of [{kind:'self_evasion'},{skill:1},{level:1},{level:3},{level:4},{target:'other'},{epoch:594},{status:'pending'},{raw_result:0},{raw_result:14},{mp_observed:false},{success_observed:false},{effect_observed:false},{prior_session:true},{snapshot:true},{history:true},...['http','snapshot','history','prior_session','66'].map(source=>({source})),{expected:{mp:69,cost:70,effect:14}},{expected:{mp:65536,cost:70,effect:14}},{expected:{mp:200,cost:60,effect:14}},{expected:{mp:200,cost:70,effect:1}}]){
  const f=fixture();Object.assign(f.op,extra);assert.equal(f.start(),false);assert.equal(f.sounds.length,0);
 }
});
test('two independent instances and 238 requests; immutable input and no game writes',()=>{
 const f=fixture();freeze(f.op);freeze(f.b);freeze(f.c);const before=JSON.stringify([f.op,f.b,f.c]);assert(f.start());
 assert.equal(f.p.current.effects.length,2);assert.notEqual(...f.p.current.effects);
 assert.deepEqual(f.sounds.map(s=>[s.url,s.plays,s.loop]),[['owner-haste/0238.wav',1,false],['owner-haste/0238.wav',1,false]]);
 assert.equal(f.start(),false);assert.equal(f.sounds.length,2);assert.deepEqual(f.p.casterPose(),{action:3,direction:0,step:0});
 f.p.drawAfterBody(canvas(),f.b,{x:0,y:0});f.p.step25ms(f.b);assert.equal(JSON.stringify([f.op,f.b,f.c]),before);
});
test('explicit ticks65/66/67, render never advances and pose ends at750ms',()=>{
 const f=fixture();assert(f.start());f.setTime(100000);for(let i=0;i<3;i++){f.p.drawAfterBody(canvas(),f.b,{x:0,y:0});f.p.casterPose()}
 assert.equal(f.p.current.tick,0);f.setTime(0);f.tick(29);assert.equal(f.p.casterPose().step,19);
 f.tick();assert.equal(f.p.casterPose(),null);assert(f.p.current.effects.every(e=>!e.completed));
 f.tick(35);assert.deepEqual(f.p.current.effects.map(e=>[e.step,e.completed]),[[32,false],[32,false]]);
 f.tick();assert.deepEqual(f.p.current.effects.map(e=>[e.step,e.completed,e.removed]),[[0,true,false],[0,true,false]]);
 const ctx=canvas();assert(f.p.drawAfterBody(ctx,f.b,{x:0,y:0}));assert.equal(ctx.reads.length,2);f.tick();assert.equal(f.p.current,null);assert.equal(f.p.soundStates.size,2);assert(f.sounds.every(s=>s.pauses===0));
});
test('two marked passes each read previous result, native overflow and word truncation',()=>{
 const f=fixture();f.start();const ctx=canvas();f.p.drawAfterBody(ctx,f.b,{x:0,y:0});assert.equal(ctx.reads.length,2);
 const frame=pack.effect.frames[0];let changed=0;
 const blend=(c,k,d)=>((((c>>10)&31)+Math.floor(((d>>11)&31)*k/30))<<11|(((c>>5)&31)+Math.floor(((d>>6)&31)*k/30))<<6|(c&31)+Math.floor((d&31)*k/30))&65535;
 for(const [x,y,k,c] of frame.pixels){const d=((127>>3)<<11)|((127>>2)<<5)|(127>>3),once=blend(c,k,d),twice=blend(c,k,once),i=((180+frame.y+y)*240+100+frame.x+x)*4;
  assert.equal(((ctx.data[i]>>3)<<11)|((ctx.data[i+1]>>2)<<5)|(ctx.data[i+2]>>3),twice);if(once!==twice)changed++;
 }assert(changed>0);
});
test('same generation movement, action and death cancel pose only',()=>{
 for(const mutate of [f=>f.b.actor.pos.x++,f=>f.b.action=1,f=>f.b.dead=true]){const f=fixture();f.start();mutate(f);assert(f.p.retainActor(f.b));assert.equal(f.p.casterPose(),null);assert.equal(f.p.current.effects.length,2);assert(f.sounds.every(s=>s.pauses===0));}
});
test('45 state independent: end preserves finite particles, late terminal consumed, 66 cannot start',()=>{
 const f=fixture();f.start();f.b.effects.effects=[];f.p.retainActor(f.b);assert(f.p.current);f.tick(67);assert.equal(f.p.current,null);assert.deepEqual(f.b.effects.effects,[]);
 const g=fixture();g.b.effects.effects=[];assert.equal(g.start(),false);g.b.effects.effects=[{skill:29,effect:14}];assert.equal(g.start(),false);assert.equal(g.sounds.length,0);
 assert.equal(g.p.observe({type:'skill_effects',state:g.b.effects},g.c,g.b),false);
 const h=fixture();h.start();h.tick(67);assert.deepEqual(h.b.effects.effects,[{skill:29,effect:14}]);
});
test('missing, stale and malformed current binding/effects consume without late replay',()=>{
 for(const mutate of [f=>f.b=null,f=>f.b.entity++,f=>f.b.entry_generation++,f=>f.b.effects.complete=false,f=>f.b.effects.epoch++,f=>f.b.effects.entity++,f=>f.b.effects.effects.push({skill:1,effect:14}),f=>f.b.effects.known_absent=[14],f=>f.b.effects=clone(f.b.effects)]){
  const f=fixture(),valid=f.b;mutate(f);assert.equal(f.p.observe(f.op,f.c,f.b),false);assert(f.p.seen.has('one'));assert.equal(f.p.observe(f.op,f.c,valid),false);
 }
});
test('terminal snapshot dedup, same-context reset retains IDs, bounded256 fail closed',()=>{
 const f=fixture();f.c.world.skill_operation=f.op;f.p.reset(f.c);assert.equal(f.start(),false);f.p.reset({...f.c});assert.equal(f.p.observe(f.op,f.p.context,f.b),false);
 const g=fixture();for(let i=0;i<256;i++)assert.equal(g.p.observe({...g.op,request_id:'r'+i},g.c,null),false);assert.equal(g.p.seen.size,256);assert.equal(g.start(),false);assert.equal(g.p.seen.size,256);
});
test('actor replacement, entry generation, epoch, map and stream invalidate sounds and visuals',()=>{
 for(const mutate of [f=>f.b.actor={...f.b.actor},f=>f.b.entry_generation++,f=>f.c.epoch++,f=>f.c.generation++,f=>f.c.world.map='004',f=>f.c.world.player.entity_id++]){const f=fixture();f.start();mutate(f);assert.equal(f.p.retainActor(f.b),false);assert.equal(f.p.current,null);assert.equal(f.p.soundStates.size,0);assert(f.sounds.every(s=>s.pauses>0));}
});
test('audio independent1729.138ms, exact pending deadline and late completion',async()=>{
 const deadline=76255*1000/44100;
 const f=fixture({playing:false,deferred:true});f.start();f.tick(67);assert.equal(f.p.soundStates.size,2);
 f.setTime(deadline-0.001);f.p.retainActor(f.b);assert.equal(f.p.soundStates.size,2);
 f.setTime(deadline);f.p.retainActor(f.b);assert.equal(f.p.soundStates.size,0);for(const s of f.sounds)s.resolve();await Promise.resolve();assert(f.sounds.every(s=>s.pauses>=2));
 const g=fixture({playing:false,deferred:true});g.start();g.p.reset(g.c);for(const s of g.sounds)s.resolve();await Promise.resolve();assert.equal(g.p.soundStates.size,0);assert(g.sounds.every(s=>s.pauses>=2));
 const h=fixture({playing:false,deferred:true});h.start();h.setTime(deadline-0.001);for(const s of h.sounds)s.resolve();await Promise.resolve();assert.equal(h.p.soundStates.size,2);
 h.setTime(deadline+100);h.p.retainActor(h.b);assert.equal(h.p.soundStates.size,2);assert(h.sounds.every(s=>s.pauses===0));
 const i=fixture({playing:false});i.start();i.setTime(deadline);for(const s of i.sounds)s.onplaying();assert.equal(i.p.soundStates.size,0);
});
test('volume/mute/destroy isolate two sound requests',()=>{
 const f=fixture();f.start();f.p.setVolume(.3);assert(f.sounds.every(s=>s.volume===.3));f.p.setSoundEnabled(false);assert.equal(f.p.soundStates.size,0);f.p.destroy();assert.equal(f.start(),false);
 const g=fixture({enabled:false});g.start();assert.equal(g.sounds.length,0);g.p.setSoundEnabled(true);assert.equal(g.sounds.length,0);
});
test('type0 only, never substitute28 assets or repaint current equipment',()=>{
 const f=fixture();f.b.type=1;f.c.world.player.type=1;assert.equal(f.start(),false);
 const g=fixture();g.op.skill=28;assert.equal(g.start(),false);
 const p={...pack,profile:'owner28lv3-spl292-ef256-ef556-double-v1'};assert.equal(P.validPack(p),false);
 const h=fixture();const before=clone(h.b.actor);h.start();h.tick(30);assert.deepEqual(h.b.actor,before);
});
