'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path'),{createRequire}=require('node:module');
const root=path.resolve(__dirname,'../..');
const source=root+'/var/t1452/candidate/web/owner-shield-presentation.js';
const env={module:{exports:{}},require:createRequire(root+'/web/owner-shield-presentation.js'),performance};vm.runInNewContext(fs.readFileSync(source,'utf8'),env);const P=env.module.exports;
const pack=require(root+'/var/t1452/pack/owner-shield-assets.js');
const worldSource=fs.readFileSync(root+'/var/t1452-root/world-player.js','utf8');
const body=worldSource.slice(worldSource.indexOf('function currentShieldBinding(){'),worldSource.indexOf('\nfunction ',worldSource.indexOf('function currentShieldBinding(){')+10));
function fixture(){let resolve;const sounds=[];const p=new P(pack,{now:()=>0,soundEnabled:true,audioFactory:url=>{const a={url,stops:0,pause(){this.stops++},play(){return new Promise(r=>resolve=r)}};sounds.push(a);return a}});
 const effects={epoch:874,kind:3,entity:22,complete:true,effects:[{skill:7,effect:5}],known_absent:[]},world={map:'057',player:{entity_id:22,type:0,hp:73},skill_effects:effects};
 const c={world,epoch:874,generation:9,entry_generation:45},actor={pos:{x:90,y:100},action:0};
 const e={live:{ready:true,epoch:874,generation:9},liveWorld:world,healContext:c,sim:{player:actor,time:0},window:{ownerShieldPresentation:p}};
 vm.createContext(e);vm.runInContext(body,e);p.reset(c);
 const op={kind:'self_effect',skill:7,level:1,target:'self',epoch:874,request_id:'independent-seven',status:'confirmed',raw_result:1,mp_observed:true,success_observed:true,effect_observed:true,expected:{mp:15,cost:10,effect:5}};
 return {p,c,e,op,sounds,b:()=>e.currentShieldBinding(),resolve:()=>resolve()};}
(async()=>{
 const results=[];let f=fixture();assert.equal(f.b().entry_generation,45);assert(f.p.observe(f.op,f.c,f.b()));results.push('Actual root binding uses45 not epoch874 and accepts exact live receipt');
 const ctx={canvas:{width:256,height:256},reads:0,getImageData(x,y,width,height){this.reads++;return {width,height,data:new Uint8ClampedArray(width*height*4)}},putImageData(){}};
 f.p.drawAfterBody(ctx,f.b(),{x:0,y:0});f.p.drawAfterBody(ctx,f.b(),{x:0,y:0});assert.equal(ctx.reads,2);assert.equal(f.p.current.tick,0);results.push('Two renders each one blend pass and zero logic ticks');
 f.e.liveWorld.player.hp=0;assert(f.b().dead);assert.equal(f.p.current,null);assert.equal(f.p.soundStates.size,0);f.resolve();await Promise.resolve();assert.equal(f.p.soundStates.size,0);results.push('Exact root binding death clears visuals/audio and rejects late play');
 f=fixture();assert(f.p.observe(f.op,f.c,f.b()));f.e.healContext.entry_generation++;f.b();assert.equal(f.p.current,null);assert.equal(f.p.context,null);results.push('Actual context generation replacement clears');
 f=fixture();assert(f.p.observe(f.op,f.c,f.b()));for(let i=0;i<59;i++){f.e.sim.time+=25;f.p.step25ms(f.b())}assert.equal(f.p.current,null);f.resolve();await new Promise(setImmediate);
 const completion={visual:f.p.current,audioStates:f.p.soundStates.size,playing:[...f.p.soundStates.values()].map(s=>s.playing),stops:f.sounds[0].stops};
 console.log(JSON.stringify({checks:results,late_audio_after_logic_completion:completion},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
