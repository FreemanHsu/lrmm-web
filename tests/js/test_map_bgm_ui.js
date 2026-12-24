'use strict';
// Synthetic DOM/media only. No browser, audio decoding, storage service or network.
const test=require('node:test'),assert=require('node:assert/strict'),path=require('node:path');
require('../../web/src/world/frontier.js');
const pack=()=>structuredClone(require('../../tools/music.json'));
const extra=Array.from({length:44},(_,i)=>String(300+i));
globalThis.REMAKE_FRONTIER={
 maps:Object.fromEntries(extra.map(k=>[k,{}])),
 music:Object.fromEntries(extra.map(k=>[k,4]))
};
const state=(epoch=8,entry=3,map='057')=>({phase:'online',ready:true,connected:true,epoch,entry_generation:entry,map,source:'remake',
 world:{map,maps:[{map}],player:{map,name:'测试主人',id:'2048',type:0}}});
const MapBGMUI=require('../../web/src/ui/music.js');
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
test('default off, fixed local source, real media start, same-entry sync never restarts',async()=>{
 const f=setup();assert.equal(f.nodes['bgm-enabled'].checked,false);assert.equal(f.nodes['bgm-volume'].value,'65');f.ui.sync(state(),4);assert.equal(f.audios.length,0);
 f.enable();const a=f.audios[0];assert.equal(a.src,'map-bgm/101.mp3');assert.equal(a.loop,false);assert.equal(a.volume,.5);assert.match(f.text(),/加载/);
 a.resolve();await flush();assert.doesNotMatch(f.text(),/正在播放/,'paused resolved promise is not playing');a.emit('playing');assert.match(f.text(),/正在播放/);
 for(let i=0;i<20;i++)f.ui.sync(state(),4);assert.equal(f.audios.length,1);assert.equal(a.playCount,1);
});
test('saved enable attempts once; autoplay rejection requires explicit retry',async()=>{
 const f=setup({saved:{'lrmm.bgm.enabled':'true','lrmm.bgm.volume':'130','lrmm.sound.enabled':'false'}});f.ui.sync(state(),4);const a=f.audios[0];a.reject({name:'NotAllowedError'});await flush();assert.match(f.text(),/浏览器暂未允许/);assert.equal(f.nodes['bgm-replay'].disabled,false);
 f.ui.sync(state(),4);assert.equal(f.audios.length,1);f.replay();assert.equal(f.audios.length,2);assert.equal(f.audios[1].volume,1);f.audios[1].emit('playing');assert.match(f.text(),/正在播放/);
});
test('late resolved play and old media events cannot restore an old entry',async()=>{
 const f=setup();f.ui.sync(state(),4);f.enable();const old=f.audios[0],ended=old.handlers.ended,error=old.handlers.error,playing=old.handlers.playing;
 f.ui.sync(state(9,1),5);const now=f.audios[1];now.emit('playing');const text=f.text();old.paused=false;old.resolve();await flush();assert(old.paused);ended();error();playing();assert.equal(f.text(),text);assert.equal(now.paused,false);assert.equal(old.src,'');
 f.ui.sync(state(),4);assert.equal(f.audios.length,2);assert.equal(f.text(),text);f.ui.sync({...state(),phase:'offline'},4);assert.equal(f.text(),text);
});
test('late rejection after clear or replacement does not overwrite new playback',async()=>{
 const f=setup();f.ui.sync(state(),4);f.enable();const old=f.audios[0];f.ui.clear();old.reject(Error('secret exception text'));await flush();assert.doesNotMatch(f.text(),/secret|失败/);assert.equal(old.src,'');
 f.ui.sync(state(9,1),5);const newer=f.audios[1];f.ui.sync(state(9,2),5);f.audios[2].emit('playing');newer.reject({name:'NotAllowedError'});await flush();assert.match(f.text(),/正在播放/);
});
test('ended is terminal for sync, explicit replay is fresh; no automatic looping',async()=>{
 const f=setup();f.ui.sync(state(),4);f.enable();const a=f.audios[0],late=a.handlers.ended;a.emit('playing');a.emit('ended');assert.match(f.text(),/本轮音乐已结束/);assert.equal(f.nodes['bgm-replay'].disabled,false);assert.equal(a.src,'');f.ui.sync(state(),4);assert.equal(f.audios.length,1);
 f.replay();const b=f.audios[1];b.emit('playing');late();assert.match(f.text(),/正在播放/);assert.equal(b.loop,false);b.resolve();await flush();assert.equal(f.audios.length,2);
});
test('volume independent and bounded, storage unavailable stays usable',()=>{
 const f=setup({saved:{'lrmm.sound.enabled':'true','lrmm.sound.volume':'0'}});f.ui.sync(state(),4);f.enable();f.nodes['bgm-volume'].value='0';f.nodes['bgm-volume'].fire('input');assert.equal(f.audios[0].volume,0);assert.equal(f.audios.length,1);
 f.nodes['bgm-volume'].value='131';f.nodes['bgm-volume'].fire('change');assert.equal(f.nodes['bgm-volume'].value,'0');assert(f.writes.every(([k])=>k.startsWith('lrmm.bgm.')));assert.equal(f.values.get('lrmm.sound.volume'),'0');
 const g=setup({storageThrows:true});g.ui.sync(state(),4);g.enable();assert.equal(g.audios.length,1);g.audios[0].emit('playing');assert.match(g.text(),/正在播放/);
});
test('offline unknown/other map invalid identity clear and release, stale counters ignored',()=>{
 for(const edit of [s=>s.phase='offline',s=>s.ready=false,s=>s.connected=false,s=>s.map='111',s=>s.world.map='111',s=>s.world.player.id='',s=>s.world.player.type=7,s=>s.world.maps=[],s=>s.entry_generation=true]){
  const f=setup();f.ui.sync(state(),4);f.enable();const a=f.audios[0],s=state();edit(s);f.ui.sync(s,4);assert(a.paused);assert.equal(a.src,'');assert.equal(Object.keys(a.handlers).length,0);assert.equal(f.nodes['bgm-replay'].disabled,true);
 }
 const f=setup();f.ui.sync(state(9,5),8);f.enable();f.audios[0].emit('playing');f.ui.sync(state(9,4),8);f.ui.sync(state(8,9),8);assert.equal(f.audios.length,1);assert.match(f.text(),/正在播放/);f.ui.sync(state(10,1),9);assert.equal(f.audios.length,2);
});
test('asset identity rejects arbitrary source and defaults reject malformed saved settings',()=>{
 for(const edit of [p=>p.tracks['101'].src='https://invalid/audio',p=>p.tracks['101'].sha256='bad',p=>p.tracks['101'].bytes=true,p=>p.maps['111']=101,p=>p.original.loop_count=0]){
  const p=pack();edit(p);const f=setup({assets:p,saved:{'lrmm.bgm.enabled':'true'}});f.ui.sync(state(),4);f.enable();assert.equal(f.audios.length,0);assert.match(f.text(),/资源暂不可用/);
 }
 const f=setup({saved:{'lrmm.bgm.enabled':'1','lrmm.bgm.volume':'NaN'}});f.ui.sync(state(),4);assert.equal(f.audios.length,0);assert.equal(f.nodes['bgm-volume'].value,'65');
});
test('media error visible, no retry on sync, off and destroy release all listeners',async()=>{
 const f=setup();f.ui.sync(state(),4);f.enable();f.audios[0].emit('error');assert.match(f.text(),/加载失败/);for(let i=0;i<3;i++)f.ui.sync(state(),4);assert.equal(f.audios.length,1);f.replay();const a=f.audios[1];f.enable(false);assert(a.paused);assert.equal(a.src,'');assert.equal(f.nodes['bgm-enabled'].checked,false);
 f.enable();const b=f.audios[2],late=b.handlers.playing;f.ui.destroy();b.paused=false;b.resolve();await flush();late();assert.equal(b.paused,true);assert.match(f.text(),/已停止/);f.ui.sync(state(10,1),9);f.replay();assert.equal(f.audios.length,3);for(const n of Object.values(f.nodes))assert(Object.values(n.handlers).every(s=>s.size===0));
});

test('entry watermark survives malformed current snapshot; mutated context cannot play late',async()=>{
 const f=setup();f.ui.sync(state(9,5),8);f.enable();f.enable();assert.equal(f.audios.length,1,'duplicate enable notification does not restart');
 f.ui.sync({...state(9,5),entry_generation:null,phase:'offline'},8);f.ui.sync(state(9,4),8);assert.equal(f.audios.length,1);assert.equal(f.nodes['bgm-replay'].disabled,true);
 const current=state(10,1);f.ui.sync(current,9);const a=f.audios[1];current.world.player.id='';a.paused=false;a.resolve();await flush();assert(a.paused);assert.equal(a.src,'');assert.doesNotMatch(f.text(),/正在播放/);
});
test('all ten pinned maps, same music across valid handoffs, switch track with stale events',async()=>{
 const f=setup({assets:pack()});
 f.enable();let prev=null,i=0;
 for(const [map,track] of [['057',101],['003',4],['006',4],['014',4],['017',4],['025',4],['002',4],['023',2],['059',3],['063',5]]){
  const s=state(8,++i,map),late=prev?.handlers.error,same=prev?.src==='map-bgm/'+track+'.mp3';
  assert.equal(f.ui.canContinue(s,3),same);
  f.ui.sync(s,3);const audio=f.ui.record.audio;
  assert.equal(audio.src,'map-bgm/'+track+'.mp3');assert.equal(prev===audio,same);
  if(prev&&!same){
   assert.equal(prev.src,'');assert.ok(prev.paused);assert.deepEqual(prev.handlers,{});
   late();prev.paused=false;prev.resolve();await flush();assert.ok(prev.paused);assert.equal(f.ui.record.audio,audio);
  }
  audio.emit('playing');f.ui.sync(s,3);assert.equal(f.ui.record.audio,audio);prev=audio;
 }
 assert.equal(f.audios.length,5);f.ui.sync(state(8,9,'059'),3);assert.equal(f.ui.record.audio,prev);
 f.ui.sync(state(8,11,'999'),3);assert.equal(f.ui.record,null);assert.equal(prev.src,'');assert.match(f.text(),/未收录/);
 f.ui.sync(state(8,10,'063'),3);assert.equal(f.ui.record,null);
});
test('same music never carries across identity, stream, reconnect, invalid state or explicit off',()=>{
 for(const change of ['actor','epoch','generation','map','catalog','disconnected','off']){
  const f=setup({assets:pack()});f.ui.sync(state(8,2,'003'),3);f.enable();
  const a=f.audios[0];a.emit('playing');
  const s=state(change==='epoch'?9:8,3,'006'),g=change==='generation'?4:3;
  if(change==='actor')s.world.player.name='新角色';
  if(change==='map')s.world.map='003';
  if(change==='catalog')s.world.maps=[];
  if(change==='disconnected')s.connected=false;
  if(change==='off')f.enable(false);
  assert.equal(f.ui.canContinue(s,g),false);f.ui.sync(s,g);
  assert.equal(a.src,'');assert.ok(a.paused);assert.deepEqual(a.handlers,{});
  assert.equal(f.audios.length,['actor','epoch','generation'].includes(change)?2:1);
 }
});
test('entry music follows the screen, releases before loading and ignores late playback',()=>{
 const f=setup({assets:pack()});
 f.ui.entry('offline');assert.equal(f.audios.length,0);
 f.enable();const a=f.audios[0],late=a.handlers.ended;
 assert.equal(a.src,'map-bgm/6.mp3');a.emit('playing');
 f.ui.entry('login');f.ui.entry('characters');
 assert.equal(f.audios.length,1);
 f.ui.entry('selecting');assert.equal(a.src,'');
 const b=f.audios[1];assert.equal(b.src,'map-bgm/0.mp3');
 b.emit('playing');late();assert.equal(f.ui.record.audio,b);
 f.ui.entry('entering');assert.equal(b.src,'');assert.equal(f.ui.record,null);
 f.ui.sync(state(2,1,'130'),1);assert.equal(f.audios.at(-1).src,'map-bgm/1.mp3');
 f.ui.entry('reconnecting');assert.equal(f.ui.record,null);
 f.ui.destroy();f.ui.entry('offline');assert.equal(f.audios.length,3);
});
test('desktop pack must match the two entry paths, all map rows and all pinned tracks',()=>{
 for(const change of [p=>delete p.entry,p=>delete p.entry.characters,p=>p.entry.server=101,
  p=>p.entry.create=0,p=>p.tracks[0].bytes++,p=>p.tracks[8].sha256='x',p=>p.maps['130']=8,
  p=>delete p.maps['112'],p=>p.tracks[6].src=p.tracks[101].src]){
  const assets=pack();change(assets);
  const f=setup({assets});f.enable();f.ui.entry('offline');f.ui.sync(state(),1);
  assert.equal(f.audios.length,0);
 }
});

test('extension music requires all 44 distinct maps and verified tracks',()=>{
 const music=globalThis.REMAKE_FRONTIER.music;
 assert.equal(setup().ui.routeTrack(state(1,1,'300')),4);
 assert.equal(setup().ui.routeTrack({...state(),source:'unknown'}),null);
 music['300']=10;
 assert.equal(setup().ui.packValid,false);
 delete music['300'];
 assert.equal(setup().ui.packValid,false);
 music['300']=4;
});

test('background mute never restarts or retains a previous map ramp',t=>{
 const frames=new Map();let id=0;
 global.requestAnimationFrame=fn=>{frames.set(++id,fn);return id};
 global.cancelAnimationFrame=id=>frames.delete(id);
 t.after(()=>{delete global.requestAnimationFrame;delete global.cancelAnimationFrame});
 const f=setup();
 f.ui.sync(state(),4);f.enable();
 const first=f.audios[0];
 first.emit('playing');assert.equal(first.volume,0);
 const advance=ms=>{
  const [key,fn]=frames.entries().next().value;
  frames.delete(key);fn(performance.now()+ms);
 };
 advance(120);assert.ok(first.volume>0&&first.volume<.5);
 f.ui.doc.hidden=true;f.ui._visibility();
 assert.equal(frames.size,0);assert.ok(first.muted);
 f.ui.doc.hidden=false;f.ui._visibility();advance(250);
 assert.equal(first.volume,.5);assert.equal(first.playCount,1);
 f.ui.sync(state(8,4,'003'),4);assert.equal(first.src,'');
 const second=f.audios[1];second.emit('playing');assert.equal(frames.size,1);
 f.ui.sync(state(8,5,'057'),4);
 assert.equal(frames.size,0);assert.equal(second.src,'');
 f.ui.destroy();
});
