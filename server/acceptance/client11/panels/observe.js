/* Observe the current page only. Do not wrap the game loop or issue commands. */
() => {
  const key=Symbol.for('client11.panels');
  if(window[key]) throw Error('already observing');
  const trace={events:[],frames:[],errors:0};
  Object.defineProperty(window,key,{value:trace});
  const field=id=>document.getElementById(id).textContent;
  const raw=CanvasRenderingContext2D.prototype.fillText;
  let numeric=[];
  CanvasRenderingContext2D.prototype.fillText=function(...args){
    const result=Reflect.apply(raw,this,args);
    try {
      if(this.canvas.id==='world' && /^[+−-]?\d+(?:\s*(?:HP|MP|XP|经验))?$/iu.test(String(args[0]).trim()))
        numeric.push({text:args[0],x:args[1],y:args[2],color:String(this.fillStyle)});
    } catch {trace.errors++}
    return result;
  };
  let last='';
  const frame=time=>{
    try {
      const card=document.querySelector('#battle-hud .party-card');
      const name=card.querySelector('strong').textContent;
      const level=Number(name.match(/Lv\.(\d+)/)[1]);
      const xp=Number(field('game-xp').match(/\d+/)[0]);
      const state={level,xp,hp:card.querySelector('.hp').textContent,
                   points:field('game-points'),status:field('battle-status'),
                   line:document.querySelector('#combat-log div')?.textContent||''};
      const token=JSON.stringify(state);
      if(token!==last){trace.events.push({time,...state});last=token}
      trace.frames.push({time,level,xp,numeric});
      numeric=[];
      if(trace.frames.length>7200)trace.frames.splice(0,1200);
    } catch {trace.errors++}
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}
