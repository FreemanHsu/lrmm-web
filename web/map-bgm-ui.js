/* Pinned 1707 route music. Native media looping is a local preference,
   independent of the original Miles loop-count convention. */
(function(root){
 'use strict';
 const integer=(v,min=0,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(v)&&v>=min&&v<=max;
 const legacy=Object.freeze({'057':101});
 const route=Object.freeze({'002':4,'003':4,'006':4,'014':4,'017':4,'023':2,'025':4,'057':101,'059':3,'063':5});
 const expanded=Object.freeze({...route,'111':8,'112':8,'113':8,'114':8,'130':1});
 const frontier=Object.freeze({...expanded,...Object.fromEntries(
   Object.entries(root.FRONTIER_MAPS||{}).map(([id,m])=>[id,m.music]))});
 // The remake ships the 37-map v4 base. Three later legacy maps are not
 // in that pack. 115 and 183 have their own remake entries; 184 is absent.
 const remakeBase=Object.freeze(Object.fromEntries(
   Object.entries(frontier).filter(([id])=>!['115','183','184'].includes(id))));
 const entryTracks=Object.freeze({server:6,characters:0});
 const pins={
  7:[576784,'baeba68ce0b0aafb7a4506b17e3dd72099d791b69f9518bde761958b6159830c'],
  9:[1870367,'6ce46511155923dd61562a04b730ef6101a54fc73038c6b77213e90ea10f5886'],
  0:[2944521,'94a2a1f7993f1ae6c019ff902bed0873810dfd8ca539bc9b88719024159ee1df'],
  1:[4194219,'ccd71c8940142602993652ac9d97693da169071d2d19bb45d431d746d03aa7fc'],
  6:[1281779,'85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62'],
  8:[3683264,'a851835fd4ac26eef38514e150ea1a6d7150e08fc8c527adee521df63ed5d52a'],
  2:[4102268,'522a20204713ce5326aa2465175437daf4d71cd010c18b1a82f454e22d1f1749'],
  3:[3722970,'8da73cf2ca6264c9bb831b916eba874b609c6e9d76bb9730498bd7aeae28b076'],
  4:[2934488,'33a917c7100ef94c847bcff115f1549822a230229d4b53f932d736fe2716d7eb'],
  5:[3843133,'7853d33e8bcf0b2aab67207d01a2d19faf200c12779903a6b59e7ae5f8190a7b'],
  101:[1281779,'85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62']
 };
 function verifiedMaps(a,remake){
  if(remake&&a?.profile_id!=='original1707-route-bgm-v4')return null;
  const maps=a?.profile_id==='original1707-route-bgm-v4'&&root.FRONTIER_MAPS?(remake?remakeBase:frontier):a?.profile_id==='original1707-route-bgm-v3'?expanded:a?.profile_id==='original1707-route-bgm-v2'?route:a?.profile_id==='original1707-map057-bgm-v1'?legacy:null;
  if(!maps||!a.maps||!a.tracks||a.original?.volume_max!==130||a.original.loop_count!==999)return null;
  const tracks=new Set(Object.values(maps));
  if(maps===expanded||maps===frontier||maps===remakeBase){
   if(!a.entry||Object.keys(a.entry).length!==2)return null;
   for(const [screen,id] of Object.entries(entryTracks)){
    if(!Object.hasOwn(a.entry,screen)||a.entry[screen]!==id)return null;
    tracks.add(id);
   }
  }
  if(Object.keys(a.maps).length!==Object.keys(maps).length||Object.keys(a.tracks).length!==tracks.size)return null;
  for(const [map,id] of Object.entries(maps))if(!Object.hasOwn(a.maps,map)||a.maps[map]!==id)return null;
  for(const id of tracks){
   const t=a.tracks[id],[bytes,sha]=pins[id];
   if(!Object.hasOwn(a.tracks,id)||t?.src!=='map-bgm/'+id+'.mp3'||t.bytes!==bytes||t.sha256!==sha)return null;
  }
  if(remake){
   const extra=root.REMAKE_FRONTIER,rows=Object.entries(extra?.music||{});
   if(maps!==remakeBase||Object.keys(maps).length!==37||rows.length!==44||
      Object.keys(extra?.maps||{}).length!==rows.length)return null;
   for(const [id,track] of rows){
    if(!/^\d{3}$/.test(id)||Object.hasOwn(maps,id)||!extra.maps[id]||!(track===4||track===7))return null;
   }
   return Object.freeze({...maps,...extra.music});
  }
  return maps;
 }
 function live(state,generation){
  const w=state?.world,p=w?.player,m=w?.owner_motion_eligibility;
  if(state?.source==='remake')return state.phase==='online'&&state.ready===true&&state.connected===true&&
   integer(generation)&&integer(state.epoch)&&integer(state.entry_generation,1)&&
   w?.map===state.map&&p?.map===state.map&&typeof p.id==='string'&&p.id.length>0&&
   w.maps?.some(row=>row.map===state.map)&&integer(p.type,0,3);
  return state?.phase==='online'&&state.ready===true&&state.connected===true&&integer(generation)&&integer(state.epoch)&&integer(state.entry_generation,1)&&
   typeof state.map==='string'&&/^\d{3}$/.test(state.map)&&w?.map===state.map&&typeof p?.name==='string'&&p.name.length>0&&p.name.length<=100&&integer(p.entity_id,0,8191)&&integer(p.type,0,255)&&
   m?.epoch===state.epoch&&m.entry_generation===state.entry_generation&&(w.entry_generation===undefined||w.entry_generation===state.entry_generation);
 }
 function key(s,g){const p=s.world.player;return JSON.stringify([g,s.epoch,s.entry_generation,s.map,p.id??p.entity_id,p.name,p.type])}
 class MapBGMUI {
  constructor({document:doc=root.document,assets=root.MAP_BGM_ASSETS,audioFactory=()=>new root.Audio(),storage,source}={}){
   this.doc=doc;this.enabledNode=doc.getElementById('bgm-enabled');this.volumeNode=doc.getElementById('bgm-volume');this.replayNode=doc.getElementById('bgm-replay');this.statusNode=doc.getElementById('bgm-status');
   this.loopNode=doc.getElementById('bgm-loop');
   this.remake=source==='remake';this.maps=verifiedMaps(assets,this.remake);this.packValid=!!this.maps;this.audioFactory=audioFactory;this.storage=storage;
   if(storage===undefined){try{this.storage=root.localStorage}catch(_){this.storage=null}}
   this.enabled=this._read('enabled')==='true';const saved=this._read('volume');
   this.volume=typeof saved==='string'&&/^\d{1,3}$/.test(saved)&&integer(Number(saved),0,130)?Number(saved):65;
   this.context=null;this.watermark=null;this.record=null;this.mode='idle';this.destroyed=false;
   this.enabledNode.checked=this.enabled;this.enabledNode.disabled=!this.packValid;
   this.loop=!!this.loopNode&&this._read('loop')==='true';
   if(this.loopNode){
    this.loopNode.checked=this.loop;this.loopNode.disabled=!this.packValid;
    this._loopChange=()=>{
     if(this.destroyed)return;
     this.loop=this.loopNode.checked===true;this._save('loop',String(this.loop));
     if(this.record){
      try{this.record.audio.loop=this.loop}catch(_){this._fail(this.record,'error')}
     }
     this._paint();
    };
    this.loopNode.addEventListener('change',this._loopChange);
   }
   this.volumeNode.min='0';this.volumeNode.max='130';this.volumeNode.step='1';this.volumeNode.value=String(this.volume);
   this._enabledChange=()=>{
    if(this.destroyed)return;
    const next=this.enabledNode.checked===true;if(next===this.enabled){this._paint();return}
    this.enabled=next;this._save('enabled',String(this.enabled));
    if(!this.enabled){this._release();this.mode='idle';this._paint()}else this._start();
   };
   this._volumeChange=()=>{
    if(this.destroyed)return;
    const v=this.volumeNode.value;
    if(typeof v!=='string'||!/^\d{1,3}$/.test(v)||!integer(Number(v),0,130)){this.volumeNode.value=String(this.volume);return}
    this.volume=Number(v);this._save('volume',String(this.volume));
    if(this.record){try{this.record.audio.volume=this.volume/130}catch(_){this._fail(this.record,'error')}}
   };
   this._replay=()=>{if(!this.destroyed&&this.enabled&&['ended','blocked','error','paused'].includes(this.mode))this._start()};
   this.enabledNode.addEventListener('change',this._enabledChange);this.volumeNode.addEventListener('input',this._volumeChange);this.volumeNode.addEventListener('change',this._volumeChange);this.replayNode.addEventListener('click',this._replay);
   this._paint();
  }
  _read(k){try{return this.storage?.getItem('lrmm.bgm.'+k)}catch(_){return null}}
  _save(k,v){try{this.storage?.setItem('lrmm.bgm.'+k,v)}catch(_){/* Playback does not depend on persistent storage. */}}
  _hasEntryTracks(){
   return this.maps===expanded||this.maps===frontier||this.remake&&this.packValid;
  }
  entry(phase){
   if(this.destroyed)return;
   const screen=phase==='offline'||phase==='login'||phase==='characters'?'server':phase==='selecting'?'characters':null;
   if(!screen||!this._hasEntryTracks()){this.clear();return}
   if(this.context?.screen===screen)return;
   this.clear();
   this.context={screen,track:entryTracks[screen]};
   if(this.enabled)this._start();else this._paint();
  }
  _valid(){
   const c=this.context;
   if(c?.screen)return this._hasEntryTracks()&&Object.hasOwn(entryTracks,c.screen)&&c.track===entryTracks[c.screen];
   return !!c&&live(c.state,c.generation)&&key(c.state,c.generation)===c.key;
  }
  _active(r){
   if(this.record===r&&!this._valid()){this.clear();return false}
   return !this.destroyed&&this.enabled&&this.record===r&&this._valid();
  }
  _dispose(r){
   if(!r)return;
   for(const [name,fn] of Object.entries(r.handlers))try{r.audio.removeEventListener(name,fn)}catch(_){}
   try{r.audio.pause()}catch(_){}
   try{r.audio.removeAttribute('src')}catch(_){}
   try{r.audio.load()}catch(_){}
  }
  _release(){const r=this.record;this.record=null;this._dispose(r)}
  _fail(r,mode){if(!this._active(r))return;this._release();this.mode=mode;this._paint()}
  _start(){
   if(this.destroyed||!this.enabled||!this.packValid||!this._valid()){this._paint();return}
   // A replay uses a fresh object, so old media events cannot address the new pass.
   this._release();this.mode='loading';let r=null;
   try{
    const audio=this.audioFactory();r={audio,handlers:{}};this.record=r;
    r.handlers.playing=()=>{if(this._active(r)&&audio.paused===false&&!audio.ended){this.mode='playing';this._paint()}};
    r.handlers.ended=()=>{if(this._active(r)){this._release();this.mode='ended';this._paint()}};
    r.handlers.error=()=>this._fail(r,'error');
    r.handlers.pause=()=>{if(this._active(r)&&this.mode==='playing'&&!audio.ended){this.mode='paused';this._paint()}};
    for(const [n,f] of Object.entries(r.handlers))audio.addEventListener(n,f);
    audio.loop=this.loop;audio.preload='none';audio.volume=this.volume/130;audio.src='map-bgm/'+this.context.track+'.mp3';
    this._paint();
    const promise=audio.play();
    if(promise&&typeof promise.then==='function')Promise.resolve(promise).then(()=>{
     if(!this._active(r)){this._dispose(r);return}
     // Promise completion alone is not a fabricated playing event.
     if(audio.paused===false&&!audio.ended){this.mode='playing';this._paint()}
    },err=>{if(this._active(r))this._fail(r,err?.name==='NotAllowedError'?'blocked':'error')});
   }catch(err){
    if(r)this._release();this.mode=err?.name==='NotAllowedError'?'blocked':'error';this._paint();
   }
  }
  // 454290: already selected track. Only carry actual playback over a
  // verified forward handoff in the same unbroken character session.
  routeTrack(state){
   if(this.remake!==(state.source==='remake'))return null;
   return this.maps?.[state.map];
  }
  canContinue(state,generation){
   if(this.context?.screen||!this.enabled||!this.record||this.mode!=='playing'||!this._valid()||!live(state,generation))return false;
   const old=this.context.state,p=old.world.player,q=state.world.player;
   return this.context.generation===generation&&old.epoch===state.epoch&&old.entry_generation<state.entry_generation&&
    old.map!==state.map&&this.routeTrack(state)===this.context.track&&(p.id??p.entity_id)===(q.id??q.entity_id)&&p.name===q.name&&p.type===q.type;
  }
  sync(state,generation){
   if(this.destroyed)return;
   const last=this.watermark;
   // Even an old malformed/offline snapshot cannot clear a newer connection.
   if(last&&integer(generation)&&generation<last.generation)return;
   if(last&&integer(state?.epoch)&&state.epoch<last.epoch)return;
   if(last&&state?.epoch===last.epoch&&integer(state?.entry_generation,1)&&state.entry_generation<last.entry)return;
   if(integer(generation)&&integer(state?.epoch))this.watermark={generation,epoch:state.epoch,entry:integer(state.entry_generation,1)?state.entry_generation:(last?.epoch===state.epoch?last.entry:0)};
   if(!live(state,generation)){this.clear();return}
   const track=this.routeTrack(state);
   if(!track){this.clear(true);return}
   const next=key(state,generation),same=this.context?.key===next||this.canContinue(state,generation);
   this.unsupported=false;this.context={state,generation,key:next,track};
   if(!same){this._release();this.mode='idle';if(this.enabled)this._start();else this._paint()}
   else this._paint();
  }
  clear(unsupported=false){this.unsupported=unsupported;this.context=null;this._release();this.mode='idle';this._paint()}
  _paint(){
   if(this.context&&!this._valid()){this.context=null;this._release();this.mode='idle'}
   const available=!this.destroyed&&this.packValid&&this._valid();
   this.replayNode.disabled=!(available&&this.enabled&&['ended','blocked','error','paused'].includes(this.mode));
   this.replayNode.textContent='重新播放';
   let text='背景音乐已关闭。';
   if(this.destroyed)text='背景音乐已停止。';
   else if(!this.packValid)text='原背景音乐资源暂不可用。';
   else if(!available)text=this.unsupported?'当前地图未收录原版配乐。':'进入支持的地图并同步后可播放背景音乐。';
   else if(this.enabled)text={idle:'背景音乐待播放。',loading:'正在加载原背景音乐…',playing:this.loop?'正在播放原背景音乐（循环）。':'正在播放原背景音乐（单次）。',ended:'本轮音乐已结束，可重新播放。',blocked:'浏览器暂未允许播放，请点击“重新播放”。',error:'背景音乐加载失败，可点击“重新播放”重试。',paused:'背景音乐已暂停，可重新播放。'}[this.mode];
   this.statusNode.textContent=text;
  }
  destroy(){
   if(this.destroyed)return;
   this.destroyed=true;this.clear();
   this.loopNode?.removeEventListener('change',this._loopChange);
   this.enabledNode.removeEventListener('change',this._enabledChange);this.volumeNode.removeEventListener('input',this._volumeChange);this.volumeNode.removeEventListener('change',this._volumeChange);this.replayNode.removeEventListener('click',this._replay);
  }
 }
 root.MapBGMUI=MapBGMUI;
 if(typeof module==='object'&&module.exports)module.exports=MapBGMUI;
})(typeof window==='object'?window:globalThis);
