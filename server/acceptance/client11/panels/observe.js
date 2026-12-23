/* Return a handle in the current document. Never depend on a window property
   being visible to a separate automation world. */
() => {
  const trace={events:[],frames:[],errors:0,firstError:''};
  const failed=code=>{
    trace.errors++;
    if(!trace.firstError) trace.firstError=code;
  };
  const field=id=>document.getElementById(id).textContent;
  const proto=CanvasRenderingContext2D.prototype;
  const raw=proto.fillText;
  let numeric=[], request=0;
  function observe(...args){
    const result=Reflect.apply(raw,this,args);
    try {
      if(this.canvas.id==='world' && /^[+−-]?\d+(?:\s*(?:HP|MP|XP|经验))?$/iu.test(String(args[0]).trim()))
        numeric.push({text:String(args[0]),x:args[1],y:args[2],color:String(this.fillStyle)});
    } catch {failed('canvas')}
    return result;
  }
  let last='';
  const frame=time=>{
    try {
      const card=document.querySelector('#battle-hud .party-card');
      const level=card?.querySelector('strong')?.textContent.match(/Lv\.(\d+)/);
      const xp=document.getElementById('game-xp')?.textContent.match(/\d+/);
      if(!level || !xp){failed(!level?'level':'experience');return}
      const state={level:Number(level[1]),xp:Number(xp[0]),hp:card.querySelector('.hp').textContent,
                   points:field('game-points'),status:field('battle-status'),
                   line:document.querySelector('#combat-log div')?.textContent||''};
      const token=JSON.stringify(state);
      if(token!==last){trace.events.push({time,...state});last=token}
      trace.frames.push({time,level:state.level,xp:state.xp,numeric});
      numeric=[];
      if(trace.frames.length>7200)trace.frames.splice(0,1200);
    } catch {failed('hud');return}
    request=requestAnimationFrame(frame);
  };
  proto.fillText=observe;
  request=requestAnimationFrame(frame);
  return {
    status:()=>({frames:trace.frames.length,events:trace.events.length,firstError:trace.firstError}),
    finish:()=>{
      cancelAnimationFrame(request);
      if(proto.fillText===observe)proto.fillText=raw;
      else failed('canvas-hook');
      return trace;
    }
  };
}
