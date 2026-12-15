"""Offline rendering of the changing values from 9k-01, using a synthetic party."""
from argparse import ArgumentParser
import sys

from offline_page import ROOT, run_page
from test_pet_entry_frames_offline import state
from test_chase_frames_offline import ENTER, SAMPLE
from test_world_shell_offline import VIEWPORTS
sys.path.insert(0,str(ROOT/'tools'))
from review_pet_vital_changes import read, trace, STAGES


def readings(events):
    # Rebuild only the active-slot display fields, never serialize a private pet.
    result=[]
    for q in events:
        group=[]
        for i in range(3):
            p=q['pets']['0:'+str(i)]
            group.append([p['resource'],p['level'],p['projection_revision'],p['provenance'],*p['stats'][10:14]])
        result.append([q['opcode'],group])
    return result


PLAY="""async samples=>{
 const v=worldPreview,l=v.live,all=q=>[...document.querySelectorAll(q)];
 const actors=[1,2,3].map(s=>gameplay.petActor(s));
 let rev=l.ownerRevision,since=rev,count=0;
 const alerts=[false,false,false];
 function check(ok,reason){if(!ok)throw Error(v.data.map+' '+rev+' '+reason)}
 for(const [op,group] of samples){
   if(count++){
    const pets=structuredClone(l.ownerPets);
    for(const [i,[rid,level,r,source,hp,mp,max,limit]] of group.entries()){
      const p=pets['0:'+i];
      Object.assign(p,{level,hp,max_hp:max,projection_revision:r,provenance:source});
      p.stats.splice(10,4,hp,mp,max,limit);
      if(op===0xbc&&source==='stats')alerts[i]=true;
    }
    await l.event({id:l.lastId+1,type:'owner_pets',opcode:op,pets,epoch:l.epoch,
      entry_generation:l.entryGeneration,revision:++rev,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
    if(op!==0xbd)since=rev;
   }
   await new Promise(resolve=>requestAnimationFrame(resolve));
   check(l.ready&&l.ownerBound&&l.ownerRevision===rev&&l.recoverySince===since,'revision');
   const faces=all('.native-face'),slots=all('[data-summon-slot]'),cards=all('.party-card');
   const line=document.querySelector('.party-warning').textContent;
   for(const [i,[rid,level,r,source,hp,mp,max,limit]] of group.entries()){
     const face=faces[i+1],text=slots[i].textContent,p=v.liveWorld.pets['0:'+i];
     check(p.resource===rid&&p.level===level&&p.projection_revision===r&&p.provenance===source&&
       gameplay.petActor(i+1)===actors[i]&&p.generation===actors[i].generation,'binding '+i);
     check(text.includes('HP '+hp+'/'+max+' · MP '+mp+'/'+limit),'slot '+i);
     for(const [key,value,cap] of [['hp',hp,max],['mp',mp,limit]]){
       const label=key.toUpperCase()+' '+value+' / '+cap;
       const fill=parseFloat(face.querySelector('.native-'+key).style.getPropertyValue('--fill'));
       check(face.title.includes(label)&&cards[i+1].querySelector('.'+key).textContent===label&&
          Math.abs(fill-100*value/cap)<0.01,'readings '+i+' '+key);
     }
     const warning='升级后 HP、MP 回落';
     check(text.includes(warning)===alerts[i]&&face.title.includes(warning)===alerts[i]&&
        line.includes('宠'+(i+1)+' '+warning)===alerts[i],'warning '+i);
   }
 }
 return {map:v.data.map,samples:count,alerts,revision:rev,recoverySince:since};
}"""


def verify(page,out,report):
    sequence=trace(*read())
    report.update(synthetic=True,actual_accounts=0,player_time_seconds=0)
    for index,(width,height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width,height=height))
        for n,(epoch,events) in enumerate(sequence.items(),1):
            gen,zone,cell,_,count,*_=STAGES[epoch]
            samples=readings(events)
            s=state(n,zone,cell,gen+index*100,index*100+n)
            w=s['world']
            w['pet_roster_revision']=19
            for m in s['latest']:
                m.update(generation=m['slot'],motion_revision=0)
            for i,(rid,level,r,source,hp,mp,maxhp,maxmp) in enumerate(samples[0][1]):
                pet=w['pets']['0:'+str(i)]
                pet.update(generation=i+1,resource=rid,level=level,hp=hp,max_hp=maxhp,variant=0,
                           projection_revision=r,provenance=source,stats_current=True)
                pet['stats'][10:14]=[hp,mp,maxhp,maxmp]
            if report['checks']:
                page.evaluate("""async epoch=>{
                  const l=worldPreview.live;
                  await l.event({type:'phase',phase:'transitioning',epoch,id:l.lastId+1});
                  if(document.querySelector('.party-warning').textContent.includes('回落'))throw Error('old alert');
                }""",s['epoch'])
            assert page.evaluate(ENTER,s)['ready']
            result=page.evaluate(PLAY,samples)
            report['checks'].append(dict(width=width,height=height,stage=n,**result))
            assert result['revision']==count and result['samples']==count-18 and result['map']==zone
            assert result['alerts']==[n==1,n==1,False]
            if n in (1,2,5):
                page.screenshot(path=out/f'{width}-{n}.png')


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    sources=(__file__,SAMPLE,'tools/review_pet_vital_changes.py','tests/browser/test_pet_entry_frames_offline.py',
             'tests/browser/test_chase_frames_offline.py','tests/browser/test_world_shell_offline.py',
             'web/maps/060/world.json','web/maps/066/world.json')
    raise SystemExit(run_page(parser.parse_args().output,'pet-vitals-',sources,verify))
