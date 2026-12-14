// Observe animation state and positions only. 'drawn' records eligible poses, not pixels. No input, transport, account or gameplay state changes.
() => {
 const owner=window.lowFireballPresentation;
 if(!owner?.pack||!window.remotePresence||window.fireballSamples)throw Error('Fireball sampler unavailable');
 const seen=new WeakMap(),samples=window.fireballSamples=[];
 const collect=(p,avatar,stopped)=>{
  const instance=p?.current;
  if(!instance)return;
  let row=seen.get(instance);
  if(!row){
   row={observer:p!==owner,first:instance.tick,frames:0,poses:[],type:instance.actors.casterType,drawn:[],trace:[],effects:[]};
   seen.set(instance,row);samples.push(row);
  }
  row.frames++;
  row.last=instance.tick;
  const step=p.casterPose()?.step;
  if(step!=null&&!row.poses.includes(step))row.poses.push(step);
  const pose=p.casterPose(avatar?.current);
  if(pose&&!stopped&&!row.drawn.includes(pose.step))row.drawn.push(pose.step);
  const {actor,caster}=instance.actors;
  if(row.trace.at(-1)?.[0]!==instance.tick&&row.trace.length<200)
   row.trace.push([instance.tick,caster.pos.x,caster.pos.y,actor.pos.x,actor.pos.y,pose?.step??null,pose?.direction??null,!!stopped,instance.effects.map(e=>[e.pos.x,e.pos.y,e.step,e.removed])]);
  instance.effects.forEach(({spec,removed,completedTick},i)=>{
   const info=row.effects[i]??={resource:spec.resource,action:spec.action,first:instance.tick,frames:0};
   if(!removed)info.frames++;
   info.end=completedTick;
  });
 };
 const poll=()=>{
  collect(owner,window.liveAvatar,false);
  for(const [key,cast] of remotePresence.casts)collect(cast.fire,remotePresence.heroes.get(key)?.avatar,cast.poseStopped);
  requestAnimationFrame(poll);
 };
 poll();
}
