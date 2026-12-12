/* Current-map presentation. No movement, travel, networking or keyboard handlers. */
(function(root){
 'use strict';
 const integer=(v,min,max)=>Number.isSafeInteger(v)&&v>=min&&v<=max;
 const finitePoint=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y);
 class MinimapUI {
  constructor({document:doc=root.document,navigation=root.WorldNavigation}={}){
   this.doc=doc;this.navigation=navigation;
   this.panel=doc.getElementById('minimap-panel');
   this.canvas=doc.getElementById('minimap-canvas');this.ctx=this.canvas.getContext('2d');
   this.name=doc.getElementById('minimap-map-name');this.position=doc.getElementById('minimap-position');
   this.status=doc.getElementById('minimap-status');this.legend=doc.getElementById('minimap-legend');
   this.destination=doc.getElementById('daily-destination');
   this.destroyed=false;this.clear();
  }
  blank(message){
   this.ctx.clearRect(0,0,this.canvas.width,this.canvas.height);this.canvas.hidden=true;
   this.canvas.setAttribute('aria-label','等待当前地图与位置');
   this.name.textContent='当前地图';this.position.textContent='坐标：待同步';
   this.status.textContent=message;this.legend.hidden=true;this.legend.textContent='● 自己';this.lastPaint=null;
  }
  paintMarkers(data,destination){
   const routes=root.DailyRoute,ctx=this.ctx;
   if(!routes||data.width!==256||data.height!==256)return;
   const edge=routes.edge(data.map,destination),labels=['● 自己'];
   let highlighted=-1;
   ctx.font='bold 16px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
   routes.markers(data.map).forEach((m,i)=>{
    const active=m.to?m.to===edge?.to:m.destination===edge?.destination;
    if(active)highlighted=i+1;
    const p=this.terrain.project(this.navigation.gridToWorld(m.x,m.y));
    const label=m.to?'往'+(root.MAP_WORLDS?.[m.to]?.label||m.to):m.label;
    labels.push(`${i+1} ${label}${active?'（本段目标）':''}`);
    ctx.beginPath();ctx.arc(p.x,p.y,10,0,Math.PI*2);
    ctx.fillStyle=active?'#94ffed':'#173636';ctx.fill();
    ctx.strokeStyle=active?'#173636':'#d6f5e8';ctx.lineWidth=1.5;ctx.stroke();
    ctx.fillStyle=active?'#173636':'#fff';ctx.fillText(String(i+1),p.x,p.y+.5);
   });
   if(this.legend.textContent!==labels.join('　')){
    this.legend.replaceChildren(...labels.map((text,i)=>{
     const label=this.doc.createElement('span');
     label.style.display='inline-block';label.textContent=text+(i<labels.length-1?'　':'');
     if(i===highlighted)label.style.color='#94ffed';
     return label;
    }));
   }
  }
  clear(){
   this.context=null;this.terrain=null;
   this.blank('进入游戏并同步后显示当前地图与位置。');
  }
  sync(state,generation){
   if(this.destroyed)return;
   this.clear();
   if(!state?.ready||!state.world||typeof state.map!=='string'||!integer(state.epoch,0,Number.MAX_SAFE_INTEGER)||!integer(generation,0,Number.MAX_SAFE_INTEGER))return;
   this.context={world:state.world,map:state.map,epoch:state.epoch,generation};
  }
  // Ground placement is the existing world renderer's 1707 0x44f205 projection.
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
   if(!c||!frame?.liveMode||!frame.ready||frame.epoch!==c.epoch||frame.generation!==c.generation||world!==c.world||data?.map!==c.map){
    this.blank('地图或连接正在同步，等待当前位置。');return;
   }
   // Simulation follows accepted server motion; never use a click target/spawn.
   if(!finitePoint(player?.cell)||!finitePoint(player?.pos)||!integer(player.cell.x,0,data.width-1)||!integer(player.cell.y,0,data.height-1)){
    this.blank('当前位置尚未同步。');return;
   }
   this.name.textContent=`${data.label} · 地图 ${data.map}`;
   this.position.textContent=`坐标：(${player.cell.x}, ${player.cell.y})`;
   this.status.textContent='';
   if(this.panel.hidden){this.lastPaint=null;return;}
   if(!this.terrain||this.terrain.data!==data||this.terrain.ground!==ground){this.terrain=this.buildTerrain(data,ground);this.lastPaint=null;}
   if(!this.terrain){this.blank('当前地图缩略图暂不可用。');return;}
   const destination=this.destination?.value;
   const key=`${player.pos.x},${player.pos.y},${player.cell.x},${player.cell.y},${destination}`;
   if(this.lastPaint===key)return;
   this.canvas.hidden=false;this.legend.hidden=false;
   const ctx=this.ctx,p=this.terrain.project(player.pos);
   ctx.clearRect(0,0,this.canvas.width,this.canvas.height);ctx.drawImage(this.terrain.image,0,0);
   this.paintMarkers(data,destination);
   ctx.beginPath();ctx.arc(p.x,p.y,5,0,Math.PI*2);ctx.fillStyle='#fff2a5';ctx.fill();ctx.strokeStyle='#172724';ctx.lineWidth=2;ctx.stroke();
   this.canvas.setAttribute('aria-label',`${data.label}，当前位置 ${player.cell.x}，${player.cell.y}`);
   this.lastPaint=key;
  }
  destroy(){this.clear();this.destroyed=true;}
 }
 root.MinimapUI=MinimapUI;
})(typeof window!=='undefined'?window:globalThis);
