/* Original map, current region and the player's walking itinerary. Display only. */
(function(root){
 'use strict';
 const integer=(v,min=0,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(v)&&v>=min&&v<=max;
 const mapId=v=>typeof v==='string'&&/^\d{3}$/.test(v);
 const label=v=>typeof v==='string'&&v.length>0&&v.length<=100;
 function packView(assets){
  if(!assets||assets.schema_version!==1||assets.profile!=='original1707-world-map-et009-v1'||assets.width!==800||assets.height!==600||assets.marker_rule!=='x_nonzero'||typeof assets.image_data_url!=='string'||assets.image_data_url.length>8*1024*1024||
     !/^data:image\/png;base64,[A-Za-z0-9+/]+={0,2}$/.test(assets.image_data_url)||!assets.maps||typeof assets.maps!=='object'||Array.isArray(assets.maps))return null;
  const maps=Object.create(null),rows=Object.entries(assets.maps);
  if(!rows.length||rows.length>1000)return null;
  for(const [id,row] of rows){
   if(!mapId(id)||!row||!label(row.name)||!integer(row.x,0,799)||!integer(row.y,0,599))return null;
   maps[id]=Object.freeze({name:row.name,x:row.x,y:row.y});
  }
  return {image:assets.image_data_url,maps:Object.freeze(maps)};
 }
 function liveState(state,generation){
  const w=state?.world,p=w?.player,m=w?.owner_motion_eligibility;
  return !!state&&state.phase==='online'&&state.ready===true&&state.connected===true&&
   integer(state.epoch)&&integer(state.entry_generation,1)&&integer(generation)&&mapId(state.map)&&
   !!w&&w.map===state.map&&label(p?.name)&&integer(p.entity_id,0,8191)&&integer(p.type,0,255)&&
   !!m&&integer(m.epoch)&&m.epoch===state.epoch&&integer(m.entry_generation,1)&&m.entry_generation===state.entry_generation&&
   (w.entry_generation===undefined||w.entry_generation===state.entry_generation);
 }
 class WorldMapUI {
  constructor({document:doc=root.document,assets=root.WORLD_MAP_ASSETS}={}){
   this.doc=doc;this.panel=doc.getElementById('world-map-panel');
   this.name=doc.getElementById('world-map-map-name');this.status=doc.getElementById('world-map-status');
   this.position=doc.getElementById('world-map-position');this.image=doc.getElementById('world-map-image');
   this.marker=doc.getElementById('world-map-marker');this.legend=doc.getElementById('world-map-legend');
   this.destination=doc.getElementById('daily-destination');
   if(this.destination&&root.DailyRoute){
    this.overlay=doc.createElement('canvas');this.overlay.width=800;this.overlay.height=600;
    this.overlay.setAttribute('aria-hidden','true');
    this.overlay.style.cssText='position:absolute;inset:0;width:100%;height:100%;pointer-events:none';
    this.position.insertBefore(this.overlay,this.marker);
    this._selection=()=>this._paint();
    this.destination.addEventListener('change',this._selection);
   }
   this.assets=packView(assets);this.context=null;this.watermark=null;this.destroyed=false;this.imageReady=false;this.imageFailed=false;
   this.marker.textContent='';this.marker.setAttribute('role','img');
   this.legend.textContent='当前位置标记为网页适配，表示所在地图区域，不是角色坐标。';
   this.image.alt='原版中文大地图';this.image.width=800;this.image.height=600;this.image.draggable=false;
   this._load=()=>{
    if(this.destroyed)return;
    this.imageReady=this.image.src===this.assets?.image&&this.image.naturalWidth===800&&this.image.naturalHeight===600;
    this.imageFailed=!this.imageReady;this._paint();
   };
   this._error=()=>{if(!this.destroyed){this.imageReady=false;this.imageFailed=true;this._paint()}};
   this.image.addEventListener('load',this._load);this.image.addEventListener('error',this._error);
   this._drag=e=>e.preventDefault();this.image.addEventListener('dragstart',this._drag);
   this.clear();
   if(this.assets){this.image.src=this.assets.image;if(this.image.complete&&this.image.naturalWidth)this._load()}
   else{this.image.removeAttribute('src');this.imageFailed=true;this._paint()}
  }
  _blank(){
   if(this.overlay)this.overlay.hidden=true;
   this.marker.hidden=true;this.marker.style.left='';this.marker.style.top='';
   this.marker.removeAttribute('aria-label');this.marker.removeAttribute('title');this.legend.hidden=true;
   this.name.textContent='当前地图：待同步';
  }
  clear(){this.context=null;this._paint()}
  sync(state,generation){
   if(this.destroyed)return;
   if(!integer(state?.epoch)||!integer(state?.entry_generation,1)||!integer(generation)){this.clear();return}
   const stamp={generation,epoch:state.epoch,entry:state.entry_generation},last=this.watermark;
   // Late snapshots cannot clear or replace an already newer current entry.
   // Entry counters are compared only within the same epoch, never across epochs.
   if(last&&(generation<last.generation||state.epoch<last.epoch||state.epoch===last.epoch&&state.entry_generation<last.entry))return;
   this.watermark=stamp;
   if(!liveState(state,generation)){this.clear();return}
   const w=state.world,p=w.player;
   this.context={state,world:w,player:p,map:state.map,epoch:state.epoch,entry:state.entry_generation,generation,
    entity:p.entity_id,name:p.name,type:p.type};
   this._paint();
  }
  _current(){
   const c=this.context;
   if(!c||!liveState(c.state,c.generation)||c.state.world!==c.world||c.world.player!==c.player||c.state.map!==c.map||
      c.state.epoch!==c.epoch||c.state.entry_generation!==c.entry||c.player.entity_id!==c.entity||c.player.name!==c.name||c.player.type!==c.type)return null;
   return c;
  }
  _route(map){
   if(!this.overlay)return;
   const names=this.assets.maps,route=root.DailyRoute.itinerary(map,this.destination.value);
   const exits=root.DailyRoute.markers(map).filter(m=>m.to&&!m.alternate&&names[m.to]).map(m=>names[m.to].name);
   if(route.length<2){
    if(exits.length)this.status.textContent='本图步行出口　'+exits.join('、');
    return;
   }
   const points=route.map(id=>names[id]);
   if(points.some(p=>!p?.x))return;
   this.status.textContent='步行路线　'+points.map(p=>p.name).join(' → ');
   const ctx=this.overlay.getContext('2d');
   ctx.clearRect(0,0,800,600);ctx.lineCap='round';ctx.lineJoin='round';
   ctx.beginPath();ctx.moveTo(points[0].x,points[0].y);
   for(const p of points.slice(1))ctx.lineTo(p.x,p.y);
   ctx.strokeStyle='#173636';ctx.lineWidth=5;ctx.stroke();
   ctx.strokeStyle='#94ffed';ctx.lineWidth=2.5;ctx.setLineDash([4,5]);ctx.stroke();ctx.setLineDash([]);
   for(const p of points.slice(1)){
    ctx.beginPath();ctx.arc(p.x,p.y,p===points.at(-1)?6:3,0,2*Math.PI);
    ctx.fillStyle='#94ffed';ctx.fill();ctx.strokeStyle='#173636';ctx.lineWidth=2;ctx.stroke();
   }
   this.overlay.hidden=false;
  }
  _paint(){
   this._blank();this.image.hidden=!this.imageReady;
   const c=this._current();
   if(!c){this.context=null;this.status.textContent='进入游戏并同步后显示所在地图区域。';return}
   const row=this.assets?.maps[c.map];
   this.name.textContent=row?`${row.name} · 地图 ${c.map}`:`当前地图：${c.map}`;
   if(!this.assets||this.imageFailed){this.status.textContent='大地图原图暂不可用，无法显示区域标记。';return}
   if(!row){this.status.textContent='原地图索引中没有此地图，无法标记区域位置。';return}
   if(row.x===0){this.status.textContent='该地图暂无原区域标点。';return}
   if(!this.imageReady){this.status.textContent='大地图原图正在加载。';return}
   this.marker.style.left=`${row.x/800*100}%`;this.marker.style.top=`${row.y/600*100}%`;
   this.marker.setAttribute('aria-label',`当前地图区域：${row.name}（${c.map}），网页适配标记`);
   this.marker.setAttribute('title',`当前地图：${row.name}（${c.map}）`);this.marker.hidden=false;this.legend.hidden=false;
   this.status.textContent='';
   this._route(c.map);
  }
  destroy(){
   if(this.overlay){this.destination.removeEventListener('change',this._selection);this.overlay.remove()}
   this.destroyed=true;this.clear();this.image.removeEventListener('load',this._load);this.image.removeEventListener('error',this._error);this.image.removeEventListener('dragstart',this._drag);
  }
 }
 root.WorldMapUI=WorldMapUI;
 if(typeof module==='object'&&module.exports)module.exports=WorldMapUI;
})(typeof window==='object'?window:globalThis);
