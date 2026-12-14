// Isolated replay. Elapsed time and facing deliberately disagree with the spell.
async type=>{
 const color=[8569,10719,5624,605][type],gear={slot:1,item:5911+type};
 const local=new AvatarRenderer(LRMM_AVATARS),remote=new AvatarRenderer(LRMM_AVATARS);
 await local.select({player:{type,color},pets_snapshot_complete:true,inventory:{equipment:{1:gear},pocket:{}}});
 await remote.selectVisible({kind:3,type,resource:type,color,equipment_observed:{1:gear}});
 const pack=local.current;
 if(!pack||pack!==remote.current||pack.character_type!==type)throw Error('Missing avatar');
 const {tile_width:w,tile_height:h,atlas_columns:n,anchor}=pack;
 const canvas=document.createElement('canvas');canvas.width=3*w;canvas.height=h;
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 const world={},scope={world,epoch:9,generation:1};
 const owner=new LowFireballPresentation(lowFireballPresentation.pack);
 owner.reset(scope);
 const caster={pos:{x:256,y:224},elapsed:570,direction:4};
 const directions=[[-1,1],[0,1],[1,1],[1,0],[1,-1],[0,-1],[-1,-1],[-1,0]];
 let ticks=0,strips=0;
 for(const level of [1,3])for(const [direction,[dx,dy]] of directions.entries()){
  const target={key:'4:16',resource:419,entry_generation:2};
  const b={...target,actor:{pos:{x:448,y:224}},caster,casterType:type,logicTick:0,
   ownerCell:{x:2,y:2},targetCell:{x:2+dx,y:2+dy},targetDirection:6,mapWidth:64,mapHeight:64,dead:false};
  const receipt={kind:'fireball',skill:8,level,target,epoch:9,request_id:level+'_'+direction,
   status:'confirmed',mp_observed:true,success_observed:true,raw_result:1,damage:1};
  if(!owner.observe(receipt,scope,b))throw Error('Owner rejected fixture');
  const peer=owner.spectator(level,scope,b);
  const clip=pack.clips.find(c=>c.direction===direction&&c.action===3);
  for(const [step,{ms,tile}] of clip.steps.entries())for(let t=0;t<ms;t+=25){
   ctx.clearRect(0,0,3*w,h);
   ctx.drawImage(local.image,tile%n*w,Math.floor(tile/n)*h,w,h,0,0,w,h);
   for(const [cast,renderer,column] of [[owner,local,1],[peer,remote,2]]){
    const pose=cast.casterPose(renderer.current);
    if(pose?.action!==3||pose.direction!==direction||pose.step!==step)throw Error('Cast timing mismatch');
    renderer.draw(ctx,caster,{x:caster.pos.x-anchor[0]-column*w,y:caster.pos.y-anchor[1]},3,pose);
   }
   const pixels=new Uint32Array(ctx.getImageData(0,0,3*w,h).data.buffer);
   let visible=false;
   for(let y=0;y<h;y++)for(let i=y*3*w;i<y*3*w+w;i++){
    if(pixels[i])visible=true;
    if(pixels[i]!==pixels[i+w]||pixels[i]!==pixels[i+w*2])throw Error('RGBA mismatch '+[type,level,direction,step,i]);
   }
   if(!visible)throw Error('Empty image');
   if(remote.clipCache?.strip)strips++;
   ticks++;b.logicTick++;owner.step25ms(b);peer.step25ms(b);
  }
  if(owner.casterPose(pack)||peer.casterPose(pack))throw Error('Cast pose outlived clip');
 }
 return {type,ticks,strips};
}
