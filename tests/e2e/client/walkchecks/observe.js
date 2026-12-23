() => {
  const log=window.walkProbe={visits:[],hits:[],clicks:[],record:false,rows:[]};
  const original=WorldScene.begin, draw=MapObjectRenderer.draw;
  let visit,frame;
  const path=img=>new URL(img.src,location.href).pathname;
  WorldScene.begin=function(f){
    const {data,objects}=f;
    if(!visit||visit.map!==data.map){
      visit={map:data.map,atlas:path(objects),at:performance.now(),wrong:0,draws:0,first:[]};
      log.visits.push(visit);
    }
    frame=log.record?{at:performance.now(),map:data.map,objects:[]}:null;
    if(frame)log.rows.push(frame);
    return original.apply(this,arguments);
  };
  MapObjectRenderer.draw=function(ctx,atlas,o,t,camera,opacity){
    const result=draw.apply(this,arguments);
    visit.draws++;
    if(path(atlas)!==visit.atlas)visit.wrong++;
    if(o.speed>0){
      const src=[t.sx,t.sy,t.w,t.h];
      if(visit.first.length<12&&!visit.first.some(r=>r.id===o.id))
        visit.first.push({id:o.id,src,action:o.action,step:o.step,speed:o.speed});
      if(frame){
        const x=Math.round(o.x+t.dx-camera.x), y=Math.round(o.y+t.dy-camera.y);
        const left=Math.max(0,x),right=Math.min(ctx.canvas.width,x+t.w);
        const top=Math.max(0,y),bottom=Math.min(ctx.canvas.height,y+t.h);
        if(right>left&&bottom>top){
          const w=Math.min(8,right-left), h=Math.min(8,bottom-top);
          const pixels=ctx.getImageData((left+right-w)>>1,(top+bottom-h)>>1,w,h).data;
          const hash=new Uint32Array(pixels.buffer).reduce((a,b)=>Math.imul(a^b,16777619),2166136261)>>>0;
          frame.objects.push({id:o.id,src,action:o.action,step:o.step,speed:o.speed,texture:o.texture,
            kind:t.render_kind||'image',enabled:o.animation_enabled??null,opacity,hash});
        }
      }
    }
    return result;
  };
  const proto=RemakeGame.prototype,hit=proto.hit;
  proto.hit=function(point){
    const found=hit.apply(this,arguments);
    log.hits.push({at:performance.now(),point,action:found?.action||'',id:found?.id||''});
    return found;
  };
  const c=document.getElementById('world');
  for(const key of ['pointerdown','pointerup']){
    c.addEventListener(key,e=>{
      if(e.isTrusted)log.clicks.push({key,at:performance.now(),mode:c.dataset.petMove||'',cell:c.dataset.cell});
    },true);
  }
}
