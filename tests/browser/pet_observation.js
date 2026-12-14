// Read existing pet timelines, not requests or owner identities. No game input.
() => {
 if(window.petSamples||!window.remotePresence)throw Error('Pet sampler unavailable');
 const seen=new WeakMap(),samples=window.petSamples=[];
 function collect(renderer){
  for(const i of renderer?.instances||[]){
   let sample=seen.get(i);
   if(!sample){
    sample={observer:renderer.observer,first:i.tick,resource:i.actors.caster.resource,level:i.actors.caster.level,
      frames:0,direction:i.direction,poses:[],ticks:[],effects:[]};
    seen.set(i,sample);samples.push(sample);
   }
   sample.frames++;
   if(sample.ticks.at(-1)===i.tick)continue;
   sample.ticks.push(i.tick);
   const pose=Math.floor(i.tick/2);
   if(!i.poseCancelled&&pose<renderer.pack.actors[sample.resource].step_count&&!sample.poses.includes(pose))
    sample.poses.push(pose);
   i.effects.forEach((e,index)=>{
    const item=sample.effects[index]??={resource:e.spec.resource,start:e.createdTick,steps:[]};
    if(!e.removed&&!e.completed&&!item.steps.includes(e.step))item.steps.push(e.step);
    if(e.completed&&item.end===undefined)item.end=i.tick;
   });
  }
 }
 function poll(){
  collect(window.petFamilyPresentation);
  collect(window.petPositivePresentation);
  for(const cast of remotePresence.casts.values())collect(cast.pet);
  requestAnimationFrame(poll);
 }
 poll();
}
