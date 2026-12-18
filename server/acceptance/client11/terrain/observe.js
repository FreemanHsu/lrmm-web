() => {
  const tr=window.terrainTrace={frames:[],visits:[],capture:false};
  const scene=WorldScene,begin=scene.begin,diamond=scene.diamond;
  const proto=MinimapUI.prototype,paint=proto.paint;
  const draw=MapObjectRenderer.draw;
  let frame,visit,sample;
  const xy=p=>[p.x,p.y];
  scene.begin=function(opts){
    const {player:p,data,camera,objects}=opts;
    tr.camera=xy(camera);
    frame={pos:xy(p.pos),cell:p.row.cell,offset:xy(p.offset),dt:p.elapsed+p.since-p.at,
      moving:p.row.moving,seq:p.row.input_seq,map:data.map};
    if(visit?.map!==data.map){
      visit={map:data.map,atlas:new URL(objects.src,location.href).pathname,start:performance.now(),samples:[]};
      tr.visits.push(visit);
    }
    const dt=performance.now()-visit.start;
    sample=null;
    if(visit.samples.length<16&&dt>=visit.samples.length*100){
      sample={dt,objects:[],camera:tr.camera};
      visit.samples.push(sample);
    }
    return begin.apply(this,arguments);
  };
  MapObjectRenderer.draw=function(ctx,atlas,o,t){
    const r=draw.apply(this,arguments);
    if(sample)sample.objects.push({id:o.id,layer:o.category,action:o.action,step:o.step,speed:o.speed,
      enabled:o.animation_enabled,texture:o.texture,src:[t.sx,t.sy,t.w,t.h],kind:t.render_kind,
      atlas:new URL(atlas.src,location.href).pathname});
    return r;
  };
  scene.diamond=function(ctx,camera,point,fill,stroke){
    if(stroke==='#ffa082'||stroke==='#fff9')tr.hover=[point.x,point.y,stroke];
    return diamond.apply(this,arguments);
  };
  const rect=CanvasRenderingContext2D.prototype.fillRect;
  CanvasRenderingContext2D.prototype.fillRect=function(...args){
    const r=rect.apply(this,args);
    if(this.canvas.id==='minimap-canvas'&&this.fillStyle==='#00ff00')tr.rect=args;
    return r;
  };
  proto.paint=function(f){
    const r=paint.apply(this,arguments);
    if(tr.capture){
      const {width:w,height:h}=this.canvas;
      const [x,y]=frame.pos;
      const u=(Math.trunc(x*278/16384)+0.5)*w/280,v=(Math.trunc(y*139/8192)+68.5)*h/140;
      tr.frames.push({...frame,size:[w,h],rect:tr.rect,native:!!this.terrain?.native,
        rgb:[...this.ctx.getImageData(u,v,1,1).data],label:this.position.textContent});
    }
    return r;
  };
}
