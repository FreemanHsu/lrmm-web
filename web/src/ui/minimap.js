/* Current-map presentation. No movement, travel, networking or keyboard handlers. */
(function(root){
 'use strict';
 const integer=(v,min,max)=>Number.isSafeInteger(v)&&v>=min&&v<=max;
 const finitePoint=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y);
 // The minimap uses fixed scales even on maps with a 277 or 279 px AN.
 const nativePoint=p=>({x:Math.trunc(p.x*278/16384),y:Math.trunc(p.y*139/8192)+68});
 const hintPrompt='悬停查看原版地点提示';
 // An arrival remains valid even when the next NPC placement blocks that
 // tile for walking. Never infer a new spawn or change the marker from this.
 function blockedHere(frame,entry){
  const {collision,motion,data,player:{cell}}=frame,p=collision?.projection;
  return integer(entry,1,Number.MAX_SAFE_INTEGER)&&p?.status==='active'&&p.map===data.map&&
   p.epoch===frame.epoch&&p.entry_generation===entry&&p.width===data.width&&p.height===data.height&&
   motion?.slot===0&&motion.position_valid===true&&!motion.position_requires_resync&&
   motion.target?.[0]===cell.x&&motion.target[1]===cell.y&&
   collision.flags?.length===p.width*p.height&&!!(collision.flags[cell.x*p.height+cell.y]&1);
 }
 // Keep the original anchor for each service. Spread only the numbered
 // badges, in route order, so changing the selected route never moves them.
 const offsets=[{x:0,y:0}];
 for(let r=12;r<=72;r+=6)for(let i=0;i<16;i++){
  const angle=i*Math.PI/8;
  offsets.push({x:r*Math.cos(angle),y:r*Math.sin(angle)});
 }
 function badgePositions(points,width,height){
  const placed=[];
  // The HUD clips to a diamond. In normalized coordinates this is the
  // distance to its nearest edge, allowing for the full radius and stroke.
  const limit=1-11*Math.hypot(2/width,2/height);
  for(const point of points){
   let badge=point;
   for(const d of offsets){
    const x=point.x+d.x,y=point.y+d.y;
    if(Math.abs(2*x/width-1)+Math.abs(2*y/height-1)>limit)continue;
    if(points.some(q=>q!==point&&(x-q.x)**2+(y-q.y)**2<12**2))continue;
    if(placed.some(q=>(x-q.x)**2+(y-q.y)**2<22**2))continue;
    badge={x,y};break;
   }
   placed.push(badge);
  }
  return placed;
 }
 function activePets(world,pets){
  return (pets||[]).filter(a=>{
   const slot=a.serverSlot-1,row=world.pets?.['0:'+slot];
   return integer(slot,0,2)&&row?.storage===0&&row.hp>0&&row.status!==1&&
    Number.isSafeInteger(row.generation)&&row.generation===a.generation&&finitePoint(a.pos);
  });
 }
 // Same actors as the scene, restricted to the current local projection.
 // Different arc segments keep each slot visible even on the owner's tile.
 const petColors=['#ffdb65','#63e1ff','#ff96c8'];
 function remakePets(world,actors,project){
  const pets=[];
  for(const pet of world.pets||[]){
   const actor=actors?.get(pet.id),row=actor?.row;
   if(!row?.mine||!integer(pet.slot,0,2)||row.slot!==pet.slot||row.id!==pet.id||row.kind!==pet.kind||
      !(pet.hp>0&&row.hp>0)||!finitePoint(actor.pos))continue;
   pets.push({...project(actor.pos),slot:pet.slot});
  }
  return pets.sort((a,b)=>a.slot-b.slot);
 }
 const allyColor='#63aeff';
 function markAlly(ctx,q,p){
  // Leave the owner's green square and the three outer pet arcs readable on shared cells.
  const together=Math.hypot(q.x-p.x,q.y-p.y)<10;
  ctx.beginPath();ctx.arc(q.x,q.y,together?9:5,0,Math.PI*2);
  ctx.strokeStyle='#07234b';ctx.lineWidth=together?4:3;ctx.stroke();
  if(together){ctx.strokeStyle=allyColor;ctx.lineWidth=2;ctx.stroke()}
  else{ctx.fillStyle=allyColor;ctx.fill()}
 }
 function markPet(ctx,{slot,x,y}){
  const angle=2*Math.PI/3,start=slot*angle-Math.PI/2;
  ctx.beginPath();ctx.arc(x,y,13,start+.08,start+angle-.08);
  ctx.lineWidth=7;ctx.strokeStyle='#102816';ctx.stroke();
  ctx.lineWidth=4;ctx.strokeStyle=petColors[slot];ctx.stroke();
 }
 class MinimapUI {
  constructor({document:doc=root.document,navigation=root.WorldNavigation}={}){
   this.doc=doc;this.navigation=navigation;
   this.panel=doc.getElementById('minimap-panel');
   this.canvas=doc.getElementById('minimap-canvas');this.ctx=this.canvas.getContext('2d');
   this.name=doc.getElementById('minimap-map-name');this.position=doc.getElementById('minimap-position');
   this.status=doc.getElementById('minimap-status');this.legend=doc.getElementById('minimap-legend');
   this.tip=doc.getElementById('minimap-tip');
   this.hover=e=>this.showHint(e);
   this.leave=()=>this.showHint(null);
   this.canvas.addEventListener?.('pointermove',this.hover);
   this.canvas.addEventListener?.('pointerleave',this.leave);
   this.canvas.addEventListener?.('pointercancel',this.leave);
   this.destroyed=false;this.clear();
  }
  // Both views share one terrain, projection, party visibility and epoch check.
  mountOverview(node,trigger){
   this.overview=node;
   this.overviewToggle=trigger;
   this.radar=this.doc.createElement('canvas');
   this.radar.width=this.canvas.width;this.radar.height=this.canvas.height;
   this.radarCtx=this.radar.getContext('2d');
   this.radarLabel=this.doc.createElement('span');
   node.append(this.radar,this.radarLabel);
   this.lastPaint=null;
  }
  toggleOverview(){
   if(!this.overview)return;
   this.overview.hidden=!this.overview.hidden;
   if(this.overviewToggle){
    this.overviewToggle.setAttribute('aria-expanded',String(!this.overview.hidden));
    this.overviewToggle.textContent=this.overview.hidden?'展开小地图':'收起小地图';
   }
   if(this.overview.hidden&&this.panel.hidden)return this.blank('正在同步当前位置。');
   this.radarLabel.textContent='';
   this.radarCtx.clearRect(0,0,this.radar.width,this.radar.height);
   this.lastPaint=null;
  }
  showHint(event){
   if(!this.tip)return;
   const hints=this.terrain?.native?.hints;
   if(!hints||this.panel.hidden||this.canvas.hidden||!this.context){
    this.tip.hidden=true;this.tip.textContent='';return;
   }
   let text=hintPrompt;
   if(event){
    const box=this.canvas.getBoundingClientRect();
    const x=Math.floor((event.clientX-box.left)*280/box.width);
    const y=Math.floor((event.clientY-box.top)*140/box.height);
    // File order is significant. On 057 two service rectangles overlap.
    const hit=hints.find(([l,t,r,b])=>l<x&&x<r&&t<y&&y<b);
    if(hit)text='原版提示 · '+hit[4];
   }
   this.tip.hidden=false;
   if(this.tip.textContent!==text)this.tip.textContent=text;
  }
  blank(message){
   if(this.canvas.hidden&&this.status.textContent===message&&this.lastPaint===null)return;
   if(this.overview){
    this.radarCtx.clearRect(0,0,this.radar.width,this.radar.height);
    this.radarLabel.textContent='';
   }
   this.ctx.clearRect(0,0,this.canvas.width,this.canvas.height);this.canvas.hidden=true;
   this.leave();
   this.canvas.setAttribute('aria-label','等待当前地图与位置');
   this.name.textContent='当前地图';this.position.textContent='坐标：待同步';
   this.status.textContent=message;this.legend.hidden=true;this.legend.textContent='● 自己';this.lastPaint=null;
  }
  paintMarkers(data,destination,hasPets,alternate,slots=[],allies=0){
   const routes=this.context?.routes,ctx=this.ctx;
   if(!routes||data.width!==256||data.height!==256)return;
   const edge=routes.edge(data.map,destination,alternate),labels=[this.terrain.native?(hasPets?'■ 自己 ▪ 出战宠物':'■ 自己'):'● 自己'];
   let highlighted=-1;
   ctx.font='bold 16px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
   const markers=routes.markers(data.map);
   const points=markers.map(m=>this.terrain.project(this.navigation.gridToWorld(m.x,m.y)));
   const previous=this.terrain.labels;
   if(!previous||previous.points.length!==points.length||
      points.some((p,i)=>p.x!==previous.points[i].x||p.y!==previous.points[i].y)){
    this.terrain.labels={points,badges:badgePositions(points,this.canvas.width,this.canvas.height)};
   }
   const {badges}=this.terrain.labels;
   points.forEach((p,i)=>{
    const b=badges[i];
    if(b.x===p.x&&b.y===p.y)return;
    ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(b.x,b.y);
    ctx.strokeStyle='#173636';ctx.lineWidth=3;ctx.stroke();
    ctx.strokeStyle='#d6f5e8';ctx.lineWidth=1.5;ctx.stroke();
   });
   markers.forEach((m,i)=>{
    const active=this.context?.remake?m===edge:m.to?m.to===edge?.to&&!!m.alternate===!!edge.alternate:m.destination===edge?.destination;
    if(active)highlighted=i+1;
    const p=badges[i];
    const label=m.to?'往'+(m.label||root.MAP_WORLDS?.[m.to]?.label||root.FRONTIER_MAPS?.[m.to]?.label||m.to):m.label;
    labels.push(`${i+1} ${label}${m.alternate?' · 备选':''}${active?'（本段目标）':''}`);
    ctx.beginPath();ctx.arc(p.x,p.y,10,0,Math.PI*2);
    ctx.fillStyle=active?'#94ffed':'#173636';ctx.fill();
    ctx.strokeStyle=active?'#173636':'#d6f5e8';ctx.lineWidth=1.5;ctx.stroke();
    ctx.fillStyle=active?'#173636':'#fff';ctx.fillText(String(i+1),p.x,p.y+.5);
   });
   const allyIndex=allies?labels.length:-1;
   if(allies)labels.push('● 同屏队友 '+allies+' 人');
   const petStart=labels.length+1;
   if(slots.length)labels.push('出战宠物',...slots.map(slot=>'◜ '+(slot+1)));
   if(this.legend.textContent!==labels.join('　')){
    this.legend.replaceChildren(...labels.map((text,i)=>{
     const label=this.doc.createElement('span');
     label.style.display='inline-block';label.textContent=text+(i<labels.length-1?'　':'');
     if(!i&&this.terrain.native)label.style.color='#76ff86';
     else if(i===highlighted)label.style.color='#94ffed';
     else if(i===allyIndex)label.style.color=allyColor;
     else if(i>=petStart)label.style.color=petColors[slots[i-petStart]];
     return label;
    }));
   }
  }
  clear(){
   this.context=null;this.terrain=null;
   this.blank('进入游戏并同步后显示当前地图与位置。');
  }
  syncParty(party,until){
   const c=this.context;
   if(!c?.remake)return;
   // The personal page grants membership only. Never plot its distant or stale coordinates.
   const id=c.world.player.id,members=party?.members;
   const online=m=>m.online===true&&m.map===c.map;
   const allowed=typeof party?.id==='string'&&party.id&&party.self===id&&Number.isFinite(until)&&
    Array.isArray(party.incoming)&&Array.isArray(party.outgoing)&&
    integer(party.version,1,Number.MAX_SAFE_INTEGER)&&Array.isArray(members)&&members.length<=6&&
    members.every(m=>typeof m?.id==='string'&&m.id)&&new Set(members.map(m=>m.id)).size===members.length&&
    members.some(m=>m.id===id&&online(m))&&members.some(m=>m.id===party.leader)&&
    (party.id!==c.partyId||party.version>=c.partyVersion);
   const ids=[];
   if(allowed){
    c.partyId=party.id;c.partyVersion=party.version;
    for(const m of members){
     if(m.id!==id&&online(m)&&c.world.entities?.[m.id]?.id===m.id)ids.push(m.id);
    }
   }
   if(c.allies?.some(i=>!ids.includes(i)))this.blank('正在更新队伍位置。');
   c.allies=ids.length?ids:null;c.until=until;
  }
  sync(state,generation){
   if(this.destroyed)return;
   const c=this.context,remake=state?.source==='remake';
   if(remake&&(!state.world?.player?.id||state.world.map!==state.map||!integer(state.entry_generation,1,Number.MAX_SAFE_INTEGER))){
    this.clear();return;
   }
   // The public map catalog may have a more specific name than the exported atlas.
   const name=remake&&Array.isArray(state.world.maps)?state.world.maps.find(row=>row?.map===state.map)?.label:null;
   const label=typeof name==='string'?name.trim():'';
   // Same-entry SSE updates replace the snapshot, not the terrain.
   if(remake&&c?.remake&&state.ready&&state.world&&c.world.player.id===state.world.player.id&&
      c.epoch===state.epoch&&c.entry===state.entry_generation&&c.generation===generation&&
      c.map===state.map&&c.routes===state.routes){
    c.world=state.world;c.label=label;
    if(c.allies?.some(id=>c.world.entities?.[id]?.id!==id)){
     c.allies=c.allies.filter(id=>c.world.entities?.[id]?.id===id);
     this.blank('正在更新队伍位置。');
    }
    return;
   }
   this.clear();
   if(!state?.ready||!state.world||typeof state.map!=='string'||!integer(state.epoch,0,Number.MAX_SAFE_INTEGER)||!integer(generation,0,Number.MAX_SAFE_INTEGER))return;
   this.context={remake,label,world:state.world,map:state.map,epoch:state.epoch,entry:state.entry_generation,generation,routes:state.routes};
  }
  nativeMap(data){
   const extra=root.REMAKE_FRONTIER?.maps?.[data.map];
   const pack=extra?root.REMAKE_FRONTIER:root.MINIMAPS,map=pack?.maps?.[data.map];
   if(data.width!==256||data.height!==256||!map||pack.width!==280||!integer(pack.height,140,32768)||
    !integer(map.y,0,pack.height-140)||map.y%140||!Array.isArray(map.hints)||!root.Image)return null;
   if(!this.atlas||this.atlasPack!==pack){
    this.atlasPack=pack;
    this.atlas=new root.Image();
    this.atlas.src=extra?'remake-frontier.png':'minimap/atlas.png';
   }
   if(!this.atlas.complete)return undefined;
   return this.atlas.naturalWidth===pack.width&&this.atlas.naturalHeight===pack.height?map:null;
  }
  nativeTerrain(data,ground,native){
   const sx=this.canvas.width/280,sy=this.canvas.height/140;
   const project=p=>{const q=nativePoint(p);return {x:q.x*sx,y:q.y*sy}};
   const mark=(ctx,p,r)=>{
    const x=p.x-r*sx,y=p.y-r*sy,w=(2*r+1)*sx,h=(2*r+1)*sy;
    ctx.fillStyle='#102816';ctx.fillRect(x-1,y-1,w+2,h+2);
    ctx.fillStyle='#00ff00';ctx.fillRect(x,y,w,h);
   };
   return {data,ground,native,project,mark};
  }
  // Ground placement is the existing world renderer's ground projection.
  buildTerrain(data,ground){
   const w=data.width,h=data.height;
   if(!integer(w,2,256)||!integer(h,2,256)||w%2||h%2||!Array.isArray(data.ground)||data.ground.length!==w*h/4)return null;
   if(!ground||!integer(ground.naturalWidth,128,65536)||!integer(ground.naturalHeight,64,65536))return null;
   const image=this.doc.createElement('canvas');image.width=this.canvas.width;image.height=this.canvas.height;
   const ctx=image.getContext('2d'),padding=12;
   const scale=Math.min((image.width-padding*2)/((w+h)*32),(image.height-padding*2)/((w+h)*16));
   const ox=(image.width-(w+h)*32*scale)/2,oy=(image.height-(w+h)*16*scale)/2+(w*16-16)*scale;
   const project=p=>({x:ox+p.x*scale,y:oy+p.y*scale});
   ctx.fillStyle='#172724';ctx.fillRect(0,0,image.width,image.height);ctx.imageSmoothingEnabled=true;
   for(let x=0;x<w/2;x++)for(let y=0;y<h/2;y++){
    const tile=data.ground[x*(h/2)+y];
    if(!integer(tile,0,65535)||(tile%16+1)*128>ground.naturalWidth||(Math.floor(tile/16)+1)*64>ground.naturalHeight)return null;
    const p=project({x:(x+y)*64,y:(y-x)*32-16});
    ctx.drawImage(ground,tile%16*128,Math.floor(tile/16)*64,128,64,p.x,p.y,128*scale,64*scale);
   }
   const corners=[[-.5,-.5],[w-.5,-.5],[w-.5,h-.5],[-.5,h-.5]];
   ctx.beginPath();corners.forEach(([x,y],i)=>{const p=project(this.navigation.gridToWorld(x,y));if(i)ctx.lineTo(p.x,p.y);else ctx.moveTo(p.x,p.y)});
   ctx.closePath();ctx.strokeStyle='#a8c8bf';ctx.lineWidth=1;ctx.stroke();
   return {data,ground,image,project};
  }
  paint(frame){
   if(this.destroyed)return;
   const c=this.context,{data,ground,world,player}=frame||{};
   if(!c||!frame?.liveMode||!frame.ready||frame.epoch!==c.epoch||frame.generation!==c.generation||world!==c.world||data?.map!==c.map||
      c.remake&&frame.entry_generation!==c.entry){
    this.blank('地图或连接正在同步，等待当前位置。');return;
   }
   // Simulation follows accepted server motion; never use a click target/spawn.
   if(!finitePoint(player?.cell)||!finitePoint(player?.pos)||!integer(player.cell.x,0,data.width-1)||!integer(player.cell.y,0,data.height-1)){
    this.blank('当前位置尚未同步。');return;
   }
   if(this.panel.hidden&&(!this.overview||this.overview.hidden)){
    // Reopening can expose the old canvas before the next scene frame.
    // Drop the marker and coordinates once, retaining the terrain cache.
    if(this.lastPaint!==null)this.blank('正在同步当前位置。');
    return;
   }
   if(!this.terrain||this.terrain.data!==data||this.terrain.ground!==ground){
    const native=this.nativeMap(data);
    if(native===undefined){this.blank('正在载入小地图。');return;}
    this.terrain=native?this.nativeTerrain(data,ground,native):this.buildTerrain(data,ground);
    this.lastPaint=null;
   }
   if(!this.terrain){this.blank('当前地图缩略图暂不可用。');return;}
   const destination=frame.destination,{native,project,mark}=this.terrain;
   const p=project(player.pos),pets=c.remake?remakePets(world,frame.pets,project):native?activePets(world,frame.pets).map(a=>project(a.pos)):[];
   const slots=c.remake?pets.map(p=>p.slot):[];
   const allies=[];
   if(c.remake&&c.allies){
    if(!(frame.now<c.until))c.allies=null;
    else for(const id of c.allies){
     const row=world.entities?.[id],cell=row?.cell;
     if(row?.id!==id||!Array.isArray(cell)||cell.length!==2||
        !integer(cell[0],0,data.width-1)||!integer(cell[1],0,data.height-1))continue;
     allies.push(project(this.navigation.gridToWorld(...cell)));
    }
   }
   const alternate=false;
   const notice=blockedHere(frame,c.entry)?'此格受阻':'';
   const label=c.label||data.label;
   const key=[label,p.x,p.y,player.cell.x,player.cell.y,destination,alternate,notice,...pets.flatMap(q=>[q.slot,q.x,q.y]),'team',...allies.flatMap(q=>[q.x,q.y])].join(',');
   if(this.lastPaint===key)return;
   const title=`${label} · 地图 ${data.map}`,position=`坐标：(${player.cell.x}, ${player.cell.y})`;
   if(this.name.textContent!==title)this.name.textContent=title;
   if(this.position.textContent!==position)this.position.textContent=position;
   if(this.status.textContent!==notice)this.status.textContent=notice;
   this.canvas.hidden=false;this.legend.hidden=false;
   if(this.lastPaint===null)this.leave();
   const ctx=this.ctx,{width,height}=this.canvas;
   ctx.clearRect(0,0,width,height);
   if(native){
    ctx.imageSmoothingEnabled=false;
    ctx.drawImage(this.atlas,0,native.y,280,140,0,0,width,height);
   }else ctx.drawImage(this.terrain.image,0,0);
   this.paintMarkers(data,destination,!c.remake&&pets.length>0,alternate,slots,allies.length);
   if(native){
    if(!c.remake)for(const pet of pets)mark(ctx,pet,2);
    mark(ctx,p,3);
   }else{
    ctx.beginPath();ctx.arc(p.x,p.y,5,0,Math.PI*2);ctx.fillStyle='#fff2a5';ctx.fill();ctx.strokeStyle='#172724';ctx.lineWidth=2;ctx.stroke();
   }
   for(const ally of allies)markAlly(ctx,ally,p);
   if(c.remake)for(const pet of pets)markPet(ctx,pet);
   const team=slots.length?'，出战宠物 '+slots.map(s=>s+1).join('、'):'';
   const aria=`${label}，当前位置 ${player.cell.x}，${player.cell.y}`+(notice?'，'+notice:'')+team+
    (allies.length?'，同屏队友 '+allies.length+' 人':'');
   if(this.canvas.getAttribute?.('aria-label')!==aria)this.canvas.setAttribute('aria-label',aria);
   if(this.overview&&!this.overview.hidden){
    this.radarCtx.clearRect(0,0,width,height);
    this.radarCtx.drawImage(this.canvas,0,0);
    const text='《 '+label+' 》\nX: '+player.cell.x+',  Y: '+player.cell.y;
    if(this.radarLabel.textContent!==text)this.radarLabel.textContent=text;
   }
   this.lastPaint=key;
  }
  destroy(){
   this.clear();this.destroyed=true;this.atlas=null;
   this.canvas.removeEventListener?.('pointermove',this.hover);
   this.canvas.removeEventListener?.('pointerleave',this.leave);
   this.canvas.removeEventListener?.('pointercancel',this.leave);
  }
 }
 root.MinimapUI=MinimapUI;
})(typeof window!=='undefined'?window:globalThis);
