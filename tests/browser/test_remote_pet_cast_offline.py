"""Two observed companion spells on the real scene, simulated inbound events only."""
from argparse import ArgumentParser
from offline_page import ROOT, run_page
from test_social_scenes_offline import FIXTURE, SOURCES, settle
from test_world_shell_offline import VIEWPORTS, seed

SAMPLER = 'tests/browser/pet_observation.js'

SETUP = """async()=>{
 const v=worldPreview,l=v.live,w=v.liveWorld;
 v.setPaused(false);
 const owner=Object.values(w.entities).find(e=>e.kind===3&&e.name==='East');
 const [x,y]=l.motion.get(0).cell;
 const mob={kind:4,id:999,key:'4:999',entry_generation:900021,resource:419,
   cell:[x-2,y],status:0,hp:600,budget:5,direction:0};
 const pets=[341,327].map((resource,kind)=>({kind,id:owner.id,key:kind+':'+owner.id,
   entry_generation:900022+kind,resource,level:47,status:0,budget:5,direction:0,
   cell:[x+1+kind,y+1],owner_entry_generation:owner.entry_generation,name:''}));
 for(const entity of [mob,...pets]){
   if(w.entities[entity.key])throw Error('Occupied fixture slot');
   await l.event({type:'entity',id:l.lastId+1,epoch:l.epoch,entity});
 }
 const proto=PetFamilyPresentation.prototype,draw=proto.drawTargetAfterBody,sprite=gameplay.sprite;
 const writes=window.petWrites=[],poses=window.poses=[];
 gameplay.sprite=function(resource,a,status,key,kind,pose){
  const ok=sprite.apply(this,arguments);
  if(ok&&kind<3&&pose?.pet_family_skill)poses.push([resource,pose.step]);
  return ok;
 };
 proto.drawTargetAfterBody=function(){
  const ok=draw.apply(this,arguments);
  if(this.observer&&ok)writes.push(this.instances[0].tick);
  return ok;
 };
 let shows=0;
 const show=remotePresence.showSkill;
 remotePresence.showSkill=function(...args){shows++;return show.apply(this,args)};
 window.replayPet=async ({slot,mode,level=47,result=1})=>{
  writes.length=poses.length=petSamples.length=0;
  const pet=pets[slot];
  pet.level=w.entities[pet.key].level=level;
  const before=shows,log=JSON.stringify(gameplay.log);
  const event={type:'skill_broadcast',id:l.lastId+1,epoch:l.epoch,entry_generation:l.entryGeneration,
     skill:slot?15:21,level:level===42?3:4,raw_result:result};
  for(const [key,row] of Object.entries({source:pet,target:mob})){
    event[key]=row.key;event[key+'_id']=row.id;event[key+'_kind']=row.kind;
    event[key+'_entry_generation']=row.entry_generation;
  }
  if(mode==='unbound'){
   // Gateway omits bindings on reappearance, even when all public IDs match.
   for(const role of ['source','target']){
    delete event[role];delete event[role+'_entry_generation'];
   }
  }
  if(mode==='lostOwner')w.entities[owner.key].entry_generation++;
  if(mode==='old')event.source_entry_generation--;
  if(mode==='mismatch')event.level=3;
  if(mode==='unverified')event.raw_result=0;
  await l.event(event);await l.event({...event});v.render();
  if(['unbound','lostOwner','old'].includes(mode)){
   if(shows!==before||JSON.stringify(gameplay.log)!==log||remotePresence.casts.size||
      poses.length||writes.length)throw Error('Unbound observation escaped');
  }else if(shows!==before+1)throw Error('Expected one observation after duplicate');
  if(mode==='replace')w.entities[mob.key].entry_generation++;
  if(mode==='orphan')w.entities[owner.key].entry_generation++;
  if(mode){
   v.render();
   if(remotePresence.casts.get(pet.key)?.pet)throw Error('Stale pet effect');
   w.entities[mob.key].entry_generation=900021;
   w.entities[owner.key].entry_generation=900020;
   remotePresence.casts.clear();
  }
 };
 window.checkPets=()=>[petSamples,petWrites,poses,socialFixture.posts.length,
   !!window.petFamilyPresentation,SkillArt.remotePet().soundStates.size,
   SkillArt.remotePet().seen.size,w.entities[mob.key].hp];
 v.render();
}"""


def verify(page, out, report):
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text(), True)
    page.evaluate((ROOT/SAMPLER).read_text())
    page.evaluate(SETUP)
    page.wait_for_function('()=>SkillArt.remotePet()?.pack && [327,341].every(i=>gameplay.images[i]?.naturalWidth)')
    report.update(synthetic=True,player_time_seconds=0)
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        settle(page)
        for mode in ('unbound','lostOwner'):
            for result in (1,14):
                page.evaluate('replayPet',dict(slot=1,level=42,mode=mode,result=result))
        for slot,resource,level,result in ((0,341,47,1),(1,327,47,1),(1,327,42,1),
                                           (0,341,47,14),(1,327,42,14)):
            page.evaluate('replayPet',dict(slot=slot,level=level,result=result))
            page.wait_for_function('petWrites.some(t=>t>=34)' if result==14 else 'petWrites.length>0',timeout=3500)
            page.screenshot(path=out/f'{width}-{resource}-{level}-{result}.png')
            page.wait_for_function('!remotePresence.casts.size',timeout=6500)
            samples,writes,poses,*state=page.evaluate('checkPets()')
            assert state==[0,False,0,0,600],state
            assert len(samples)==1 and samples[0]['observer'] and samples[0]['resource']==resource,samples
            assert samples[0]['level']==level
            effects=samples[0]['effects']
            layers=[e['resource'] for e in effects]
            if resource==327:
                assert layers==['ef160','ef308' if result==14 else 'ef161'],layers
            else:
                assert layers[0]=='ef070' and layers[1] in ('ef071','ef072','ef073'),layers
                assert layers[2:]==(['ef308'] if result==14 else []),layers
            if result==14:
                assert effects[-1]['start']==0 and max(effects[-1]['steps'])>=17,effects
                assert any(34<=t<58 for t in writes),writes
            assert all(e['steps'] for e in effects),samples
            assert len(set(writes))>10 and writes==sorted(writes),writes
            assert {r for r,_ in poses}=={resource} and len({p for _,p in poses})>=5,poses
            report['checks'].append(dict(width=width,resource=resource,result=result,sample=samples[0],
                draws=len(writes),pose_steps=len({p for _,p in poses})))
    for mode in ('old','mismatch','unverified','replace','orphan'):
        for result in (1,14):
            page.evaluate('replayPet',dict(slot=1,mode=mode,result=result))
    # Grant the local renderer a synthetic capability during a remote effect.
    # The imported pack is large. Count insertions, including browser cache hits.
    assert page.evaluate("""async()=>{
      await replayPet({slot:1});
      const v=worldPreview,l=v.live,art=SkillArt.remotePet();
      const remote=[...remotePresence.casts.values()].find(c=>c.pet)?.pet;
      if(!remote?.instances.length||window.petFamilyPresentation)return false;
      const append=document.head.append;
      let added=0;
      document.head.append=function(node){
        if(node.src?.endsWith('/pet-family-assets.js'))added++;
        return append.apply(this,arguments);
      };
      try{
        await SkillArt.syncPet({casters:[{profile:{skill:15}}]},()=>true,
          {world:v.liveWorld,epoch:l.epoch,generation:l.generation});
        return !added&&petFamilyPresentation===art&&art!==remote&&remote.pack===art.pack&&
          remote.instances.length===1&&!art.instances.length&&!art.soundStates.size&&
          !art.seen.size&&!socialFixture.posts.length;
      }finally{document.head.append=append}
    }""")
    page.wait_for_function('!remotePresence.casts.size',timeout=6500)
    report['shared_pack_without_reload']=True
    report['rejected_before_display']=['unbound','lostOwner','old']


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'remote-pet-cast-',(*SOURCES,SAMPLER,__file__),verify))
