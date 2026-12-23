/* Pass through Canvas2D calls unchanged. Read only image URLs, draw parameters,
 * tiny pixel samples and public DOM. No imports from the game or animation hooks. */
() => {
 const C = CanvasRenderingContext2D.prototype, rawFill=C.fillRect, rawDraw=C.drawImage;
 const key=Symbol.for('client11.layers.trace');
 if (window[key]) throw Error('duplicate observation');
 let frame=null, seq=0, sample=false;
 const frames=[];
 const track={frames, readPixels:on=>{sample=on}, errors:0};
 Object.defineProperty(window,key,{value:track});
 C.fillRect=function(...args){
   const result=Reflect.apply(rawFill,this,args);
   try{
     const c=this.canvas;
     if(c.id==='world'&&args[0]===0&&args[1]===0&&args[2]===c.width&&args[3]===c.height){
       frame={seq:++seq,time:performance.now(),visible:document.visibilityState,
          map:c.dataset.map,entry:c.dataset.entry,cell:c.dataset.cell,moving:c.dataset.moving,
          width:c.width,height:c.height,order:[],images:[],objects:[],ground:''};
       frames.push(frame);
       if(frames.length>3600)frames.shift();
     }
   }catch{track.errors++}
   return result;
 };
 C.drawImage=function(...args){
   let pick=null;
   try{
     if(frame&&this.canvas.id==='world'&&args.length===9){
       const [src,sx,sy,w,h,x,y]=args, url=src.currentSrc||src.src||'';
       if(url.endsWith('/ground-atlas.png')){
         if(!frame.ground)frame.ground=new URL(url).pathname;
       }else if(url.includes('/appearance/')){
         const path=new URL(url).pathname;
         frame.images.push({path,sx,sy,w,h,x,y,alpha:this.globalAlpha});
         frame.order.push(path);
       }else if(url.endsWith('/objects-atlas.png')){
         const path=new URL(url).pathname;
         if(!frame.objects.includes(path))frame.objects.push(path);
         if(path==='/objects-atlas.png'&&sx===536&&sy===1807&&w===303&&h===387){
           frame.order.push('376');
           frame.fade={x,y,alpha:this.globalAlpha};
           if(sample){
             const a=frame.images.find(v=>v.path.startsWith('/appearance/type0-'));
             if(a){
               pick=frame.fade.probes=[-55,-3].map(d=>({x:a.x+80,y:a.y+120+d}));
               for(const p of pick)p.before=Array.from(this.getImageData(p.x,p.y,1,1).data);
             }
           }
         }
       }
     }
   }catch{track.errors++}
   const result=Reflect.apply(rawDraw,this,args);
   if(pick)try{
     for(const p of pick)p.after=Array.from(this.getImageData(p.x,p.y,1,1).data);
   }catch{track.errors++}
   return result;
 };
}
