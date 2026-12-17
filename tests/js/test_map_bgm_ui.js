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
 for(const edit of [s=>s.phase='offline',s=>s.ready=false,s=>s.connected=false,s=>s.map='111',s=>s.world.map='111',s=>s.world.player.entity_id=8192,s=>s.world.player.name='',s=>s.world.owner_motion_eligibility.entry_generation++,s=>s.entry_generation=true]){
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
 const current=state(10,1);f.ui.sync(current,9);const a=f.audios[1];current.world.player.entity_id=8192;a.paused=false;a.resolve();await flush();assert(a.paused);assert.equal(a.src,'');assert.doesNotMatch(f.text(),/正在播放/);
});
function routePack(){
 const p=pack();
 p.profile_id='original1707-route-bgm-v2';
 Object.assign(p.maps,{'002':4,'003':4,'006':4,'014':4,'017':4,'023':2,'025':4,'059':3,'063':5});
 for(const [id,bytes,sha256] of [
  [2,4102268,'522a20204713ce5326aa2465175437daf4d71cd010c18b1a82f454e22d1f1749'],
  [3,3722970,'8da73cf2ca6264c9bb831b916eba874b609c6e9d76bb9730498bd7aeae28b076'],
  [4,2934488,'33a917c7100ef94c847bcff115f1549822a230229d4b53f932d736fe2716d7eb'],
  [5,3843133,'7853d33e8bcf0b2aab67207d01a2d19faf200c12779903a6b59e7ae5f8190a7b']
 ])p.tracks[id]={src:'map-bgm/'+id+'.mp3',bytes,sha256};
 return p;
}
test('all ten pinned maps, same music across valid handoffs, switch track with stale events',async()=>{
 const f=setup({assets:routePack()});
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
 f.ui.sync(state(8,11,'111'),3);assert.equal(f.ui.record,null);assert.equal(prev.src,'');assert.match(f.text(),/未收录/);
 f.ui.sync(state(8,10,'063'),3);assert.equal(f.ui.record,null);
});
test('same music never carries across identity, stream, reconnect, invalid state or explicit off',()=>{
 for(const change of ['actor','epoch','generation','map','motion','disconnected','off']){
  const f=setup({assets:routePack()});f.ui.sync(state(8,2,'003'),3);f.enable();
  const a=f.audios[0];a.emit('playing');
  const s=state(change==='epoch'?9:8,3,'006'),g=change==='generation'?4:3;
  if(change==='actor')s.world.player.name='新角色';
  if(change==='map')s.world.map='003';
  if(change==='motion')s.world.owner_motion_eligibility.entry_generation=2;
  if(change==='disconnected')s.connected=false;
  if(change==='off')f.enable(false);
  assert.equal(f.ui.canContinue(s,g),false);f.ui.sync(s,g);
  assert.equal(a.src,'');assert.ok(a.paused);assert.deepEqual(a.handlers,{});
  assert.equal(f.audios.length,['actor','epoch','generation'].includes(change)?2:1);
 }
});
test('reject partial or substituted route packs; legacy stays 057 only; no dynamic URL trust',()=>{
 for(const change of [p=>p.maps['017']=2,p=>delete p.maps['002'],p=>p.maps['111']=4,p=>delete p.tracks[2],
  p=>p.tracks[3].src='map-bgm/101.mp3',p=>p.tracks[4].sha256='bad',p=>p.tracks[5].bytes++,p=>p.tracks[8]=p.tracks[2]]){
  const assets=routePack();change(assets);const f=setup({assets});f.ui.sync(state(8,2,'003'),3);f.enable();
  assert.equal(f.audios.length,0);assert.match(f.text(),/资源暂不可用/);
 }
 const f=setup();f.enable();f.ui.sync(state(8,2,'003'),3);assert.equal(f.audios.length,0);
 const assets=routePack(),g=setup({assets});assets.maps['003']=101;assets.tracks[4].src='other';
 g.enable();g.ui.sync(state(8,2,'003'),3);assert.equal(g.audios[0].src,'map-bgm/4.mp3');
});

function desktopPack(){
 const p=routePack();
 p.profile_id='original1707-route-bgm-v3';
 Object.assign(p.maps,{'111':8,'112':8,'113':8,'114':8,'130':1});
 p.entry={server:6,characters:0};
 for(const [id,bytes,sha256] of [
  [0,2944521,'94a2a1f7993f1ae6c019ff902bed0873810dfd8ca539bc9b88719024159ee1df'],
  [1,4194219,'ccd71c8940142602993652ac9d97693da169071d2d19bb45d431d746d03aa7fc'],
  [6,1281779,p.tracks[101].sha256],
  [8,3683264,'a851835fd4ac26eef38514e150ea1a6d7150e08fc8c527adee521df63ed5d52a']
 ])p.tracks[id]={src:'map-bgm/'+id+'.mp3',bytes,sha256};
 return p;
}
test('entry music follows the screen, releases before loading and ignores late playback',()=>{
 const f=setup({assets:desktopPack()});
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
  const assets=desktopPack();change(assets);
  const f=setup({assets});f.enable();f.ui.entry('offline');f.ui.sync(state(),1);
  assert.equal(f.audios.length,0);
 }
});

test('v4 keeps gateway and remake maps separate, including conflicting map 115 and track pins',()=>{
 const {readFileSync}=require('node:fs'),vm=require('node:vm');
 const window={};
 for(const file of ['frontier-index.js','map-bgm-ui.js']){
  vm.runInNewContext(readFileSync(path.resolve(__dirname,'../../web',file),'utf8'),{window});
 }
 const sample=desktopPack();sample.profile_id='original1707-route-bgm-v4';
 for(const [id,m] of Object.entries(window.FRONTIER_MAPS))sample.maps[id]=m.music;
 for(const [id,bytes,sha256] of [
  [7,576784,'baeba68ce0b0aafb7a4506b17e3dd72099d791b69f9518bde761958b6159830c'],
  [9,1870367,'6ce46511155923dd61562a04b730ef6101a54fc73038c6b77213e90ea10f5886']
 ])sample.tracks[id]={src:'map-bgm/'+id+'.mp3',bytes,sha256};
 const extra=window.REMAKE_FRONTIER={maps:{},music:{}};
 for(const id of ['115','183',...Array.from({length:42},(_,i)=>String(i+300))]){
  extra.maps[id]={};extra.music[id]=4;
 }
 const load=(assets,source)=>new window.MapBGMUI({document:{getElementById:()=>new Node()},assets,source,storage:null});
 const original=load(sample);
 assert.equal(original.routeTrack({map:'115'}),8);
 assert.equal(original.routeTrack({map:'115',source:'remake'}),null);
 assert.equal(load(sample,'remake').packValid,false);
 for(const key of ['115','183','184'])delete sample.maps[key];
 assert.equal(load(sample).packValid,false);
 const game=load(sample,'remake');
 const audio=[];
 game.audioFactory=()=>{const a=new Audio();audio.push(a);return a};
 game.entry('offline');
 assert.equal(audio.length,0);
 game.enabledNode.checked=true;game.enabledNode.fire('change');
 assert.equal(audio[0].src,'map-bgm/6.mp3');
 game.entry('selecting');game.entry('selecting');
 assert.equal(audio.length,2);
 assert.equal(audio[0].src,'');
 assert.equal(audio[1].src,'map-bgm/0.mp3');
 game.entry('entering');
 assert.equal(audio[1].src,'');
 assert.equal(game.context,null);
 assert.equal(game.routeTrack({map:'115',source:'remake'}),4);
 assert.equal(game.routeTrack({map:'184',source:'remake'}),undefined);
 assert.equal(game.routeTrack({map:'115'}),null);
 extra.music['115']=8;
 assert.equal(load(sample,'remake').packValid,false);
 assert.equal(game.routeTrack({map:'115',source:'remake'}),4);
 extra.music['115']=4;sample.tracks[4].bytes++;
 assert.equal(load(sample,'remake').packValid,false);
});
