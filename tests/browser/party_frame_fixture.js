// Synthetic 7h layout, with optional 7j appearances and positions. No game transport.
async ({state,equipped,stacked})=>{
 const v=worldPreview,l=v.live,w=state.world;
 l.post=l.get=()=>{__offlineForbidden.push('API');throw Error('No game transport')};
 w.clock.received_ms=state.latest[0].received_ms=performance.now();
 await l.sync(state,l.generation);
 if(!l.ready||v.data.map!=='057')throw Error('Entry not ready');
 let generation=800000;
 const add=async(kind,id,resource,x,y,extra={})=>{
  const entity={kind,id,resource,cell:[x,y],direction:0,budget:5,status:0,level:31,
   key:kind+':'+id,entry_generation:++generation,received_ms:performance.now(),...extra};
  await l.event({id:l.lastId+1,epoch:l.epoch,type:'entity',entity});
  if(v.liveWorld.entities[entity.key]?.entry_generation!==generation)throw Error('Rejected fixture '+entity.key);
  return entity;
 };
 const npcs=[[33,97,95],[981,118,93],[70,121,95],[1152,123,95],[10,97,98],[80,97,101],
  [32,103,104],[57,97,104],[90,100,104],[9,106,104],[28,119,108],[377,127,111],
  [267,89,118],[742,108,119],[91,114,114],[1577,127,116],[1153,105,123]];
 for(const [id,[resource,x,y]] of npcs.entries())await add(5,100+id,resource,x,y);
 const members=[],peers=[
  ['East',104,106,[],1,10719],
  ['North',stacked?104:109,106,[269,208,29],0,23017,192,5905],
  ['South',stacked?108:109,stacked?106:105,[341,327,254],3,605,6111,6102],
  ['Azure',stacked?100:94,stacked?106:105,[],1,10719]
 ];
 for(const [index,[name,x,y,pets,template,tint,weapon,armor]] of peers.entries()){
  const type=equipped?template:0,color=equipped?tint:8569;
  const slots=equipped&&weapon?{1:{slot:1,item:weapon},3:{slot:3,item:armor}}:{};
  const id=30+index,hero=await add(3,id,type,x,y,{type,color,appearance:0,equipment_observed:slots,name});
  if(index<3)members.push({name,entity_id:id,map:'057',leader:false,level:31,hp:80,max_hp:90,cell:[x,y]});
  for(const [slot,resource] of pets.entries())
   await add(slot,id,resource,stacked?x:x+slot+1,y,{name:'',owner_entry_generation:hero.entry_generation});
 }
 const party={epoch:l.epoch,entry_generation:l.entryGeneration,revision:5,active:true,capacity:4,
  leader:'West',members:[{name:'West',entity_id:w.player.entity_id,map:'057',leader:true,
   level:31,hp:80,max_hp:90,cell:[104,106]},...members],capabilities:{invite:false,leave:true,transfer:true}};
 socialUI.sync({epoch:l.epoch,entry_generation:l.entryGeneration,ready:true,phase:'online',world:w,party},l.generation);
 v.render();
 const ctx=document.querySelector('#world').getContext('2d');
 function stats(values){
  const sorted=values.slice().sort((a,b)=>a-b);
  return [.5,.95,1].map(q=>Math.round(sorted[Math.ceil(sorted.length*q)-1]*100)/100);
 }
 window.partyBench={
  ready:()=>remotePresence.heroes.size===4&&[...remotePresence.heroes.values()].every(h=>h.avatar.current),
  scene(){
   const all=Object.values(v.liveWorld.entities);
   const avatars=[liveAvatar,...[...remotePresence.heroes.values()].map(h=>h.avatar)];
   const overlap=all.filter(p=>p.kind<3&&all.some(h=>h.kind===3&&h.id===p.id&&
    h.entry_generation===p.owner_entry_generation&&h.cell[0]===p.cell[0]&&h.cell[1]===p.cell[1]));
   return {appearances:avatars.map(a=>a.image?.naturalWidth&&a.current===LRMM_AVATARS[a.selectionKey]?
    a.selectionKey:null),overlap:overlap.length};
  },
  instrument(){
   const totals={},restore=[];
   function wrap(host,key){
    const original=host[key];if(!original)return;
    const bucket=totals[key]={calls:0,ms:0};
    host[key]=function(...args){
     const before=performance.now();
     try{return original.apply(this,args)}
     finally{bucket.calls++;bucket.ms+=performance.now()-before}
    };
    restore.push(()=>{host[key]=original});
   }
   try{
    for(const name of ['drawImage','getImageData','putImageData','fillText','strokeText'])wrap(ctx,name);
    wrap(MapObjectRenderer,'drawGround');wrap(MapObjectRenderer,'draw');
    wrap(remotePresence,'drawEntity');wrap(remotePresence,'foreground');
    const start=performance.now();
    for(let i=0;i<12;i++)v.render();
    totals.renderMs=performance.now()-start;
   }finally{for(const fn of restore)fn()}
   return totals;
  },
  start(epoch){
   this.result=null;
   document.querySelector('[data-social-tab="party"]').click();
   let start,last,visible=true,tabsOK=true,queue=0,heap=0,dom=0;
   const times=[],feedback=[];
   let clicks=0;
   const tick=t=>{
    if(start===undefined&&Date.now()<epoch)return requestAnimationFrame(tick);
    visible&&=!document.hidden;
    queue=Math.max(queue,v.sim.updates.length);
    if(start===undefined)start=t;
    if(last!==undefined)times.push(t-last);
    last=t;
    if(times.length%10===0){
     dom=Math.max(dom,document.querySelectorAll('*').length);
     heap=Math.max(heap,performance.memory?.usedJSHeapSize||0);
    }
    if(clicks<6&&t-start>=200+clicks*850){
     const click=performance.now();
     const tab=document.querySelector('[data-social-tab="'+(clicks++%2===0?'chat':'party')+'"]');
     tabsOK&&=tab.getAttribute('aria-pressed')==='false';
     tab.click();
     tabsOK&&=tab.getAttribute('aria-pressed')==='true'&&!document.getElementById(tab.getAttribute('aria-controls')).hidden;
     requestAnimationFrame(()=>requestAnimationFrame(()=>feedback.push(performance.now()-click)));
    }
    if(t-start<6000)return requestAnimationFrame(tick);
    const entities=Object.values(v.liveWorld.entities);
    this.result={...this.scene(),visible,frames:times.length,frame:stats(times),elapsed:t-start,heap,dom,queue,
     startMs:performance.timeOrigin+start,endMs:performance.timeOrigin+t,feedbackCount:feedback.length,tabsOK,
     syntheticTabToSecondFrame:stats(feedback),map:v.data.map,size:[ctx.canvas.width,ctx.canvas.height],
     forbidden:__offlineForbidden.length,roles:[e=>e.kind===3,e=>e.kind<3,e=>e.kind===5].map(f=>entities.filter(f).length)};
   };
   requestAnimationFrame(tick);
  }
 };
}
