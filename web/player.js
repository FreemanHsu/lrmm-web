/* Time-based playback: source INA steps retain their individual durations. */
function stepAt(clip, elapsed, loop = true) {
  let t = loop ? elapsed % clip.duration_ms : Math.min(elapsed, clip.duration_ms - 0.001);
  for (let i = 0; i < clip.steps.length; i++) {
    if (t < clip.steps[i].ms) return i;
    t -= clip.steps[i].ms;
  }
  return clip.steps.length - 1;
}
if (typeof module !== 'undefined') module.exports = {stepAt};
if (typeof document !== 'undefined') {
const el=id=>document.getElementById(id);
const load=src=>new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=()=>reject(new Error(src));i.src=src});
const data=window.INA_ANIMATIONS;
Promise.all(['scene.png',data.actors.character.atlas,data.actors.pet.atlas].map(load)).then(([bg,c,p])=>{
 const states={};let running=true,last=null;
 for(const [name,atlas,canvas] of [['character',c,'char'],['pet',p,'pet']]){
  const actor=data.actors[name],actionSelect=el(name+'-action'),dirSelect=el(name+'-direction');
  for(const clip of actor.clips.filter(c=>c.direction===0)){
   const o=document.createElement('option');o.value=clip.action;o.textContent=`${clip.action} · ${clip.label}`;actionSelect.append(o);
  }
  for(let i=0;i<8;i++){const o=document.createElement('option');o.value=i;o.textContent=`方向 ${i}`;dirSelect.append(o)}
  actionSelect.value='1';
  const state={actor,atlas,ctx:el(canvas).getContext('2d'),elapsed:0,clip:null};states[name]=state;
  const reset=()=>{state.clip=actor.clips.find(c=>c.action===+actionSelect.value&&c.direction===+dirSelect.value);state.elapsed=0;showInfo(name,state);};
  actionSelect.onchange=reset;dirSelect.onchange=reset;reset();
 }
 function showInfo(name,state){const clip=state.clip;
  const groups=[];for(const s of clip.steps){const tail=groups.at(-1);const key=s.refs.map(r=>`${r.layer}:${r.frame}:${r.mirror}`).join('|');if(tail&&tail.key===key){tail.ms+=s.ms;tail.count++}else groups.push({key,ms:s.ms,count:1,refs:s.refs})}
  el(name+'-info').textContent=`${state.actor.source} · ${clip.steps.length} 个时间步 · ${clip.duration_ms} ms / 轮（1×）`;
  el(name+'-sequence').textContent=groups.map(g=>`${g.refs.map(r=>`${r.file} #${r.frame}${r.mirror?' [镜像]':''}`).join(' + ')} → ${g.count} 步 / ${g.ms} ms`).join('\n');
 }
 el('pause').onclick=()=>{running=!running;el('pause').textContent=running?'暂停':'继续'};
 el('restart').onclick=()=>{for(const s of Object.values(states))s.elapsed=0};
 el('speed').onchange=()=>{el('rate').textContent=el('speed').value+'×'};
 el('step').onclick=()=>{running=false;el('pause').textContent='继续';for(const s of Object.values(states)){const i=stepAt(s.clip,s.elapsed,el('loop').checked);let n=(i+1)%s.clip.steps.length;if(!el('loop').checked)n=Math.min(i+1,s.clip.steps.length-1);s.elapsed=s.clip.steps.slice(0,n).reduce((a,x)=>a+x.ms,0)}};
 const sc=el('scene').getContext('2d');
 function sprite(ctx,atlas,tile,x,y){ctx.drawImage(atlas,tile%10*160,Math.floor(tile/10)*160,160,160,x,y,160,160)}
 function render(t){const delta=last===null?0:t-last;last=t;
  sc.drawImage(bg,0,0);
  for(const [name,s] of Object.entries(states)){
   if(running)s.elapsed+=delta*(+el('speed').value);
   const i=stepAt(s.clip,s.elapsed,el('loop').checked),frame=s.clip.steps[i];
   s.ctx.clearRect(0,0,160,160);sprite(s.ctx,s.atlas,frame.tile,0,0);
   sprite(sc,s.atlas,frame.tile,name==='character'?510:620,name==='character'?355:390);
   el(name+'-current').textContent=`时间步 ${i+1}/${s.clip.steps.length} · ${frame.ms} ms · INA 偏移 0x${frame.source_offset.toString(16)}`;
  }
  requestAnimationFrame(render);
 }
 document.addEventListener('visibilitychange',()=>{last=null});
 el('status').textContent='动作表已加载 · 角色 9 组 / 宠物 6 组 · 各 8 个方向';
 requestAnimationFrame(render);
}).catch(e=>{el('status').textContent='资源加载失败，请保留整个 output 文件夹：'+e.message;console.error(e)});
}
