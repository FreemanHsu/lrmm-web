"""Pet 18 on its remote owner. Synthetic inbound broadcasts, real scene and canvas."""
from argparse import ArgumentParser
from offline_page import ROOT, run_page
from test_social_scenes_offline import FIXTURE, SOURCES, settle
from test_world_shell_offline import VIEWPORTS, seed

SAMPLER = 'tests/browser/pet_observation.js'

SETUP = """async()=>{
 const v=worldPreview,l=v.live,w=v.liveWorld;
 v.setPaused(false);
 const hero=Object.values(w.entities).find(e=>e.kind===3&&e.name==='East');
 const [x,y]=l.motion.get(0).cell;
 const pet={kind:0,id:hero.id,key:'0:'+hero.id,entry_generation:900024,resource:278,
  level:35,status:0,budget:5,direction:0,cell:[x+1,y+1],owner_entry_generation:hero.entry_generation,name:''};
 await l.event({type:'entity',id:l.lastId+1,epoch:l.epoch,entity:pet});
 const ally={...pet,key:'1:'+hero.id,kind:1,resource:269,level:30,entry_generation:900025,cell:[x+6,y-1]};
 await l.event({type:'entity',id:l.lastId+1,epoch:l.epoch,entity:ally});
 let expected,afterBody;
 const proto=PetPositivePresentation.prototype,draw=proto.drawTargetAfterBody,sprite=gameplay.sprite;
 const writes=window.petWrites=[],poses=window.poses=[];
 gameplay.sprite=function(resource,a,status,key,kind,pose){
  const ok=sprite.apply(this,arguments);
  afterBody=ok&&key===expected;
  if(ok&&kind===0&&pose?.pet_skill18)poses.push(pose.step);
  return ok;
 };
 proto.drawTargetAfterBody=function(ctx,b){
  const ok=draw.apply(this,arguments);
  if(this.observer&&ok){
   if(b.targetActor!==v.remoteActors.get(expected).player||expected!==hero.key&&!afterBody)throw Error('Wrong recipient');
   afterBody=false;
   writes.push(this.instances[0].tick);
  }
  return ok;
 };
 window.replayShield=async ([mode,other,template=0])=>{
  expected=other==='self'?pet.key:other?ally.key:hero.key;
  writes.length=poses.length=petSamples.length=0;
  const target=w.entities[expected],caster=w.entities[pet.key],generation=target.entry_generation;
  const owner=w.entities[hero.key],ownerGeneration=owner.entry_generation;
  const e={type:'skill_broadcast',id:l.lastId+1,epoch:l.epoch,entry_generation:l.entryGeneration,
    skill:18,level:3,raw_result:1,source:pet.key,source_kind:0,source_id:hero.id,target:expected,
    target_kind:target.kind,target_id:hero.id,source_entry_generation:pet.entry_generation,target_entry_generation:generation};
  if(mode==='old')e.target_entry_generation--;
  if(mode==='unbound')delete e.source;
  owner.type=mode==='different'?(other?4:1):template;
  if(mode==='unknown')e.raw_result=14;
  if(mode==='level')caster.level=36;
  const local=petPositivePresentation,prior=JSON.stringify([local.seen.size,w.player,w.pets]);
  await l.event(e);await l.event({...e});v.render();
  if(mode==='orphan')target.entry_generation++;
  if(mode==='lostOwner')owner.entry_generation++;
  if(mode==='changedType')owner.type=(template+1)%4;
  if(mode==='otherTeam')target.owner_entry_generation++;
  if(mode==='targetDead')target.status=1;
  if(mode==='movement')v.remoteActors.get(pet.key).player.action=1;
  if(mode){
   v.render();
   const visual=remotePresence.casts.get(pet.key)?.pet;
   if(mode==='movement'){
    if(!visual?.instances[0].poseCancelled)throw Error('Movement did not stop pose');
    v.remoteActors.get(pet.key).player.action=0;
   }else if(visual)throw Error('Stale visual '+mode);
   owner.type=0;owner.entry_generation=ownerGeneration;target.status=0;
   if(other)target.owner_entry_generation=ownerGeneration;
   caster.level=35;target.entry_generation=generation;remotePresence.casts.clear();
  }
  if(prior!==JSON.stringify([local.seen.size,w.player,w.pets])||local.instances.length||socialFixture.posts.length)
   throw Error('Owner state changed');
 };
 v.render();
}"""


def verify(page,out,report):
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text(),True)
    page.evaluate((ROOT/SAMPLER).read_text())
    page.evaluate(SETUP)
    page.wait_for_function('()=>petPositivePresentation?.pack&&gameplay.images[278]?.naturalWidth',timeout=4000)
    report.update(synthetic=True, player_time_seconds=0)
    for role,(width,height) in enumerate(VIEWPORTS):
      for other in (False,True,'self'):
        page.set_viewport_size(dict(width=width,height=height))
        settle(page)
        template=role if other else 0
        modes=['old','unbound','different','level','unknown','orphan','movement']
        if other:
            modes+=['changedType','lostOwner','otherTeam','targetDead']
        for mode in modes:
            page.evaluate('replayShield',[mode,other,template])
        page.evaluate('replayShield',[None,other,template])
        page.wait_for_function('petWrites.length>0',timeout=3500)
        suffix='self' if other=='self' else 'ally' if other else 'shield'
        page.screenshot(path=out/f'{width}-{suffix}.png')
        page.wait_for_function('!remotePresence.casts.size',timeout=6500)
        samples, draws, poses = page.evaluate('[petSamples,petWrites,poses]')
        assert len(samples)==1 and samples[0]['observer'] and samples[0]['resource']==278, samples
        assert [x['resource'] for x in samples[0]['effects']]==['ef190']
        assert len(set(draws))>10 and draws==sorted(draws) and len(set(poses))>=5
        report['checks'].append(dict(width=width, recipient=suffix, owner_type=template, draws=len(draws), poses=len(set(poses)),
                                     ticks=len(set(draws)),samples=len(samples)))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'remote-pet-positive-',(*SOURCES,SAMPLER,__file__),verify))
