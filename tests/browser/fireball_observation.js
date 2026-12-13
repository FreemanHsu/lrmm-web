// Collect only animation counts. No input, transport, account or gameplay state changes.
() => {
 const owner=window.lowFireballPresentation;
 if(!owner?.pack||!window.remotePresence||window.fireballSamples)throw Error('Fireball sampler unavailable');
 const seen=new WeakMap(),samples=window.fireballSamples=[];
 const collect=p=>{
  const instance=p?.current;
  if(!instance)return;
  let row=seen.get(instance);
  if(!row){
   row={observer:p!==owner,first:instance.tick,frames:0,poses:[],effects:[]};
   seen.set(instance,row);samples.push(row);
  }
  row.frames++;
  row.last=instance.tick;
  const step=p.casterPose()?.step;
  if(step!=null&&!row.poses.includes(step))row.poses.push(step);
  instance.effects.forEach(({spec,removed,completedTick},i)=>{
   const info=row.effects[i]??={resource:spec.resource,action:spec.action,first:instance.tick,frames:0};
   if(!removed)info.frames++;
   info.end=completedTick;
  });
 };
 const poll=()=>{
  collect(owner);
  for(const cast of remotePresence.casts.values())collect(cast.fire);
  requestAnimationFrame(poll);
 };
 poll();
}
