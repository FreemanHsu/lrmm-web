/* Full server collision snapshots. No EE/NPC replay or client-side counters. */
(function(root){
'use strict';
if(typeof module==='object'&&module.exports&&typeof require==='function')require('./frontier.js');
const PROFILE='registered-map-regions-static-label-v1',SCOPE='static_regions_and_observed_npc_primary';
const integer=n=>Number.isSafeInteger(n)&&n>=0;
const object=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const fail=()=>{throw Error('地图通行状态尚未同步，请同步当前连接')};
function bytes(value,length){
 if(typeof value!=='string'||value.length!==4*Math.ceil(length/3)||! /^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(value))fail();
 const raw=atob(value);if(raw.length!==length||btoa(raw)!==value)fail();
 // Binary strings from atob have one byte per code unit. Fill the final
 // buffer once instead of mapping the string iterator through a JS array.
 const out=new Uint8Array(length);
 for(let i=0;i<length;i++)out[i]=raw.charCodeAt(i);
 return out;
}
function resource(data){
 const m=data?.region_metadata;
 if(m===undefined)return null;
 if(!object(m)||m.schema!==1||m.profile!==PROFILE||m.map!==data.map||!['002','003','006','014','017','023','025','057','059','063','111','112','113','114','130'].includes(m.map)&&!root.Frontier?.has(m.map)
  ||data.width!==256||data.height!==256||m.static_label!==0||m.scope!=='region_geometry_and_static_label_only'
  ||!object(m.source_sha256)||! /^[a-f0-9]{64}$/.test(m.source_sha256[`map/${data.map}.xmp`]||''))fail();
 return m.source_sha256[`map/${data.map}.xmp`];
}
function decode(projection,data,epoch){
 const sha=resource(data),p=projection;
 if(!object(p)||p.schema!==1||p.status!=='active'||p.map!==data.map||p.epoch!==epoch||!integer(p.epoch)
  ||!integer(p.entry_generation)||!integer(p.revision)||p.profile!==PROFILE||!sha||p.map_sha256!==sha
  ||p.width!==256||p.height!==256||typeof p.initial_list_observed!=='boolean'||p.complete!==false||p.scope!==SCOPE)fail();
 const flags=bytes(p.flags_b64,65536),metadata=bytes(p.metadata_b64,131072);
 return {projection:{...p},flags,metadata};
}
class Store{
 constructor(worlds){this.worlds=worlds;this.clear()}
 clear(){this.context=null;this.current=null;this.status='unavailable'}
 snapshot(state){
  if(!state.ready){this.clear();return}
  const data=this.worlds[state.map||state.world?.map||'057'];if(!data)fail();
  if(this.context&&state.epoch<this.context.epoch)return false;
  const p=state.world?.map_collision,sha=resource(data);
  if(p===undefined||p?.status==='unavailable'){
   if(sha||p!==undefined&&(!object(p)||p.schema!==1||p.reason!=='region_assets_missing'||p.complete!==false
    ||p.map!==data.map||p.epoch!==state.epoch||!integer(p.epoch)||!integer(p.entry_generation)||p.revision!==0
    ||'flags_b64' in p||'metadata_b64' in p))fail();
   this.context={map:data.map,epoch:state.epoch,entry_generation:p?.entry_generation??null};this.current=null;this.status='unavailable';return;
  }
  const next=decode(p,data,state.epoch),old=this.context;
  if(old&&old.epoch===p.epoch&&old.map===p.map){
   if(old.entry_generation>p.entry_generation)return false;
   if(old.entry_generation===p.entry_generation&&this.current&&this.current.projection.revision>=p.revision){this.status='active';return;}
  }
  this.context={map:p.map,epoch:p.epoch,entry_generation:p.entry_generation};this.current=next;this.status='active';
 }
 event(p,epoch){
  const c=this.context;
  if(!c||epoch!==c.epoch)return false;
  if(!object(p)||!integer(p.epoch)||!integer(p.entry_generation)||!integer(p.revision)||typeof p.map!=='string')fail();
  if(p.epoch!==c.epoch||p.map!==c.map||p.entry_generation!==c.entry_generation)return false;
  if(integer(p.revision)&&this.current&&p.revision<=this.current.projection.revision)return false;
  const next=decode(p,this.worlds[c.map],epoch);this.current=next;this.status='active';return true;
 }
}
const api={Store,decode,resource,bytes,PROFILE,SCOPE};
if(typeof module!=='undefined')module.exports=api;else root.MapCollision=api;
})(typeof window!=='undefined'?window:globalThis);
