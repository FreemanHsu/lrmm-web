// Observe completed platform calls only. No request, game, RAF or audio hooks.
() => {
 const token=Symbol.for('client11.visualchecks'), C=CanvasRenderingContext2D.prototype;
 if(window[token])throw Error('duplicate probe');
 const probe={frames:[],errors:0,seq:0};
 Object.defineProperty(window,token,{value:probe});
 const el=id=>document.getElementById(id);
 let frame;
 function watch(name,record){
  const orig=C[name];
  C[name]=function(...args){
   const result=Reflect.apply(orig,this,args);
   if(this.canvas.id==='world')try{record(this,...args)}catch{probe.errors++}
   return result;
  };
 }
 watch('fillRect',(ctx,x,y,w,h)=>{
  if(x===0&&y===0&&w===ctx.canvas.width&&h===ctx.canvas.height){
   const panel=el('battle-panel').dataset, skill=el('skill-status');
   frame={seq:++probe.seq,t:performance.now(),visible:!document.hidden,
    map:ctx.canvas.dataset.map,v:Number(panel.version),target:panel.target||'',
    peer:document.querySelector('#nearby-players [data-peer]')?.dataset.target||'',
    hp:document.querySelector('#battle-hud .party-card .hp')?.textContent||'',
    casting:skill.dataset.casting||'',status:skill.textContent,
    images:[],bars:[],numbers:[],rings:[]};
   if(probe.frames.length>=4800){probe.errors++;probe.frames.shift()}
   probe.frames.push(frame);
  }else if(frame&&ctx.fillStyle==='#69efbf'&&h===5)frame.bars.push(w);
 });
 watch('drawImage',(ctx,img,sx,sy,w,h,x,y,dw,dh)=>{
  const src=img.currentSrc||img.src||'';
  if(frame&&src.includes('/appearance/')){
   frame.images.push({path:new URL(src).pathname,sx,sy,w,h,x,y,dw,dh,alpha:ctx.globalAlpha});
  }
 });
 watch('arc',(ctx,x,y,r)=>{
  if(frame&&ctx.strokeStyle==='#9df4ff'&&ctx.lineWidth===3&&x===0&&y===0&&r>=20&&r<=30)
   frame.rings.push(r);
 });
 watch('fillText',(ctx,text,x,y)=>{
  if(frame&&/^[+\-−]?\d+(?:\s*(?:HP|MP|XP|GP))?$/.test(text))
   frame.numbers.push({text,x,y,color:ctx.fillStyle});
 });
}
