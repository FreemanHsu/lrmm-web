() => {
  // Read render arguments only. No replacement of motion, path, time, pixels or network data.
  const scene=window.WorldScene, begin=scene.begin, diamond=scene.diamond;
  const xy=p=>[p.x,p.y];
  const trace=window.walkTrace={frames:[],hover:null,seen:[],capture:false,fades:{}};
  scene.begin=function(options){
    const {data,ctx,player:p,camera}=options;
    if(trace.seen.at(-1)!==data.map) trace.seen.push(data.map);
    if(trace.capture){
      const pets=[...document.querySelectorAll('#pet-list option[data-place=team]')].map(o=>[o.value,o.dataset.cell]);
      trace.frames.push({t:performance.now(),map:data.map,path:p.path,dt:p.elapsed+p.since-p.at,
        pos:xy(p.pos),offset:xy(p.offset),moving:p.row.moving,seq:p.row.input_seq,
        size:[ctx.canvas.width,ctx.canvas.height],camera:xy(camera),pets});
    }
    const prior=options.inspect;
    return begin.call(this,{...options,inspect(o,alpha){
      if(o.fade_enabled){
        const tex=data.textures[o.texture],x=o.x+tex.dx,y=o.y+tex.dy;
        const f=trace.fades[data.map+'-'+o.id]??={full:0,dim:0,mismatch:0,restored:0};
        const inside=p.pos.x>x&&p.pos.x<x+tex.w&&p.pos.y>y&&p.pos.y<o.y;
        if(alpha!==(inside?128/255:1)) f.mismatch++;
        if(inside) f.dim++; else {f.full++; if(f.dim) f.restored++;}
      }
      prior?.(o,alpha);
    }});
  };
  scene.diamond=function(ctx,camera,point,fill,stroke){
    if(stroke==='#ffa082'||stroke==='#fff9') trace.hover=[point.x,point.y,stroke];
    return diamond.apply(this,arguments);
  };
}
