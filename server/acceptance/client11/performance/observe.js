// Observe a real document. No client methods, timers, networking or rendering are replaced.
(()=>{
 const canvas=document.getElementById('world'),main=document.querySelector('main');
 const out={frames:[],inputs:[],long:[],events:[],resources:[]};
 let phase='cold',last=null,previous='',second=0,loading=null;
 const state=()=>document.hidden?'hidden':!document.hasFocus()?'unfocused':
  main.dataset.sync!=='ready'?'sync':canvas.hidden||!canvas.dataset.map?'loading':'ready';
 const trace=(kind,details={})=>out.events.push({at:performance.now(),phase,kind,...details});
 const boundary=()=>{
  const name=state();
  if(phase==='travel'&&canvas.hidden&&loading===null)loading=performance.now();
  if(name!==previous){
   trace(name,{map:canvas.dataset.map,entry:canvas.dataset.entry});
   previous=name;
  }
 };
 new MutationObserver(boundary).observe(canvas,{attributeFilter:['hidden','data-entry']});
 new MutationObserver(()=>{
  if(phase==='chase'&&canvas.dataset.cell)trace('position',{cell:canvas.dataset.cell,moving:canvas.dataset.moving});
 }).observe(canvas,{attributeFilter:['data-cell','data-moving']});
 new MutationObserver(boundary).observe(main,{attributeFilter:['data-sync','data-phase']});
 for(const key of ['visibilitychange','blur','focus'])window.addEventListener(key,boundary,true);
 boundary();
 function frame(){
  const now=performance.now(),mode=state(),data=canvas.dataset;
  if(loading!==null&&mode==='ready'&&!main.inert&&!document.getElementById('walk-start').disabled){
   trace('usable',{ms:now-loading,map:data.map,entry:data.entry,cell:data.cell});
   loading=null;
  }
  if(last){
   const gap=now-last.at;
   const group=last.phase!==phase?'transition':last.mode===mode?mode:
    [mode,last.mode].includes('hidden')?'hidden':[mode,last.mode].includes('unfocused')?'unfocused':'transition';
   out.frames.push([Math.round(now*100)/100,Math.round(gap*100)/100,phase,group]);
   if(gap>1000)trace('gap',{gap,group,map:data.map,cell:data.cell});
  }
  if(now-second>=1000){
   second=now;
   trace('sample',{mode,map:data.map,entry:data.entry,cell:data.cell,moving:data.moving,
    pets:data.pets,peers:data.peers,peerPets:data.peerPets,dom:document.getElementsByTagName('*').length});
  }
  last={at:now,mode,phase};
  requestAnimationFrame(frame);
 }
 requestAnimationFrame(frame);
 document.addEventListener('click',event=>{
  if(!event.isTrusted)return;
  const start=event.timeStamp,button=event.target.closest('button')?.id||event.target.id;
  if(!button)return;
  const initial=phase,mode=state();
  requestAnimationFrame(()=>requestAnimationFrame(()=>{
   out.inputs.push({start,button,phase:initial,mode,after:state(),ms:performance.now()-start});
  }));
 },true);
 for(const type of ['longtask','long-animation-frame','resource']){
  if(!PerformanceObserver.supportedEntryTypes.includes(type))continue;
  new PerformanceObserver(list=>{
   for(const e of list.getEntries()){
    if(type==='resource'){
     const path=new URL(e.name).pathname;
     if(!path.startsWith('/api/'))out.resources.push({phase,path,at:e.startTime,ms:e.duration,
      transferred:e.transferSize,decoded:e.decodedBodySize});
    }else out.long.push({type,phase,at:e.startTime,ms:e.duration,scripts:e.scripts?.map(s=>({
      file:s.sourceURL?.split('?')[0].split('/').pop(),fn:s.sourceFunctionName,ms:s.duration}))});
   }
  }).observe({type,buffered:true});
 }
 window.c11Perf={
  phase(name){phase=name;trace('phase');return performance.now()},
  drain(){
   const batch={clock:performance.now(),phase};
   for(const key in out){batch[key]=out[key];out[key]=[]}
   return batch;
  }
 };
})();
