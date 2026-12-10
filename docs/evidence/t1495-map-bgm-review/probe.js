'use strict';
// Synthetic DOM/media only. No browser, audio decoding, storage service or network.
const test=require('node:test'),assert=require('node:assert/strict'),path=require('node:path');
const MapBGMUI=require(process.env.MAP_BGM_UI||path.resolve(__dirname,'../../web/map-bgm-ui.js'));
const pack=()=>({profile_id:'original1707-map057-bgm-v1',maps:{'057':101},tracks:{'101':{src:'map-bgm/101.mp3',sha256:'85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62',bytes:1281779}},original:{volume_max:130,loop_count:999},limits:['synthetic schema; no actual audio playback']});
const state=(epoch=8,entry=3,map='057')=>({phase:'online',ready:true,connected:true,epoch,entry_generation:entry,map,world:{map,player:{name:'测试主人',entity_id:2048,type:0},owner_motion_eligibility:{epoch,entry_generation:entry}}});
class Node{constructor(){this.handlers={};this.checked=false;this.value='';this.disabled=false;this.textContent=''}addEventListener(n,f){(this.handlers[n]??=new Set()).add(f)}removeEventListener(n,f){this.handlers[n]?.delete(f)}fire(n){for(const f of [...(this.handlers[n]||[])])f({})}}
class Audio{
 constructor(){this.handlers={};this.paused=true;this.ended=false;this.pauseCount=0;this.loadCount=0;this.playCount=0;this.src='';this.promise=new Promise((res,rej)=>{this.resolve=res;this.reject=rej})}
 addEventListener(n,f){this.handlers[n]=f}removeEventListener(n,f){if(this.handlers[n]===f)delete this.handlers[n]}
 play(){this.playCount++;return this.promise}pause(){this.pauseCount++;this.paused=true}load(){this.loadCount++}removeAttribute(n){if(n==='src')this.src=''}
 emit(n){if(n==='playing')this.paused=false;if(n==='ended'){this.ended=true;this.paused=true}this.handlers[n]?.()}
}
function setup({saved={},assets=pack(),storageThrows=false}={}){
 const nodes=Object.fromEntries(['enabled','volume','replay','status'].map(n=>['bgm-'+n,new Node()])),audios=[],values=new Map(Object.entries(saved)),writes=[];
 const storage={getItem(k){if(storageThrows)throw Error('private');return values.get(k)??null},setItem(k,v){if(storageThrows)throw Error('private');values.set(k,v);writes.push([k,v])}};
 const ui=new MapBGMUI({document:{getElementById:n=>nodes[n]},assets,storage,audioFactory(){const a=new Audio();audios.push(a);return a}});
 return {ui,nodes,audios,writes,values,enable(v=true){nodes['bgm-enabled'].checked=v;nodes['bgm-enabled'].fire('change')},replay(){nodes['bgm-replay'].fire('click')},text(){return nodes['bgm-status'].textContent}};
}
const flush=async()=>{await Promise.resolve();await Promise.resolve()};

(async()=>{
 const checks=[];
 const f=setup();f.ui.sync(state(),4);f.enable();const old=f.audios[0];
 f.ui.clear();assert(old.paused);assert.equal(old.src,'');
 f.ui.sync(state(),4);assert.equal(f.audios.length,2);
 checks.push('clear is reusable: same-generation sync opens a new pass; pagehide needs an outer lifecycle gate or destroy');
 const g=setup();g.ui.sync(state(),4);g.enable();const pending=g.audios[0],late=pending.handlers.playing;
 g.ui.destroy();g.ui.sync(state(),4);pending.paused=false;pending.resolve();await flush();late();
 assert.equal(g.audios.length,1);assert.equal(pending.paused,true);assert.equal(pending.src,'');assert.match(g.text(),/已停止/);
 checks.push('destroy rejects later sync and pending old play completion');
 const h=setup();h.ui.sync(state(),4);h.enable();h.audios[0].emit('playing');h.audios[0].emit('pause');
 assert.equal(h.nodes['bgm-replay'].disabled,false);h.replay();assert.equal(h.audios.length,2);
 checks.push('manual replay also recovers an observed pause without automatic retry');
 const fs=require('node:fs');const code=fs.readFileSync(process.env.MAP_BGM_UI,'utf8');
 assert(!/\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon)\b/.test(code));
 assert.equal((code.match(/audio\.src=/g)||[]).length,1);assert(code.includes("audio.src='map-bgm/101.mp3'"));
 checks.push('reviewed code has no network/game API call and one literal local media URL');
 console.log(JSON.stringify({status:'finite_synthetic_checks_passed',checks,no_browser:true,no_audio_decode:true},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
