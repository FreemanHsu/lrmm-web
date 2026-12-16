"""Exercise owner motion, roster and bars across synthetic map entries in Chrome."""
from argparse import ArgumentParser

from experience_controls import front, close, SOURCE
from offline_page import run_page
from test_chase_frames_offline import entry, ENTER, SAMPLE
from test_world_shell_offline import VIEWPORTS

# An epoch change is typical for a zone handoff. Also exercise an entry change
# with the same epoch and pet generations, as a negative control.
SETUP = r"""()=>{
 const v=worldPreview,l=v.live;
 const all=q=>[...document.querySelectorAll(q)],node=q=>document.querySelector(q);
 const next=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const values=w=>[0,1,2].map(i=>w.pets['0:'+i].stats.slice(10,14));
 function check(ok,msg){if(!ok)throw Error(msg)}
 function inspect(expected,label){
   const faces=all('.native-face'),cards=all('.party-card'),slots=all('[data-summon-slot]');
   const active=node('#actor-health').textContent,recall=node('#pet-recall-source');
   check(faces.length===4&&cards.length===4&&slots.length===3,'layout '+label);
   if(!expected){
    check(!l.ready&&faces.every(f=>f.disabled&&!/HP \d/.test(f.title)),'stale HUD '+label);
    check(cards.every(c=>c.hidden)&&recall.disabled&&!/HP \d/.test(active),'stale battle '+label);
    check(slots.every(c=>!(/HP \d/.test(c.textContent))&&c.textContent.includes('待同步')),'stale slots '+label);
    return;
   }
   check(l.ready&&l.ownerBound&&l.entryGeneration===v.liveWorld.pet_roster_entry_generation,'entry '+label);
   for(const [i,[hp,mp,maxHp,maxMp]] of expected.entries()){
    const face=faces[i+1],card=cards[i+1],slot=slots[i];
    const line='HP '+hp+'/'+maxHp+' · MP '+mp+'/'+maxMp;
    check(slot.textContent.includes(line),'slot '+i+' '+label);
    check(active.includes(line)&&recall.options[i+1]?.text.includes(line),'panel '+i+' '+label);
    for(const [metric,n,max] of [['hp',hp,maxHp],['mp',mp,maxMp]]){
     const reading=metric.toUpperCase()+' '+n+' / '+max;
     check(!face.disabled&&face.title.includes(reading)&&!card.hidden&&
           card.querySelector('.'+metric).textContent===reading,'bar '+i+' '+label);
     const fill=parseFloat(face.querySelector('.native-'+metric).style.getPropertyValue('--fill'));
     check(Math.abs(fill-100*n/max)<0.01,'fill '+i+' '+label);
    }
    const m=l.motion.get(i+1),p=l.ownerPets['0:'+i],a=gameplay.petActor(i+1);
    check(m?.generation===p.generation&&a?.generation===p.generation&&
          a.motionRevision===m.motion_revision,'motion '+i+' '+label);
   }
 }
 window.cross=async (s,phase)=>{
   const old=l.entryGeneration,oldRoster=structuredClone(l.ownerPets),before=values(v.liveWorld);
   inspect(before,'before');
   const expected=values(s.world),sequence={};
   const count=(k,values)=>{inspect(values,k);sequence[k]=(sequence[k]||0)+1};
   let id=l.lastId;
   await l.event({type:'phase',phase,id:++id,epoch:s.epoch});
   for(let i=0;i<4;i++){await next();count('waiting',null)}
   const now=performance.now();
   s.world.clock.received_ms=now;
   for(const actor of s.latest)actor.received_ms=now;
   let done=false,error;
   const load=l.sync(s,l.generation).then(()=>{done=true},e=>{error=e;done=true});
   for(let i=0;i<120&&!done;i++){
    await next();
    if(error)throw error;
    if(!done)count('loading',null);
    else count('first',expected);
   }
   check(done,'map timeout');
   await load;
   for(let i=0;i<4;i++){await next();count('new',expected)}
   const roster={type:'owner_pets',epoch:l.epoch,revision:l.ownerRevision+1,opcode:188,
    actors_removed:[],actors_added:[],pending_cancelled_slots:[]};
   const m=l.motion.get(2),a=gameplay.petActor(2),original=l.ownerRevision;
   const move={...m,type:'update',epoch:l.epoch,position_source:'wire_76',motion_revision:m.motion_revision+1,
    cell:[...m.cell],target:[...m.cell],position_valid:true,received_ms:performance.now()};
   l.pending.add(2);
   for(const tag of [{entry_generation:old},{},{entry_generation:l.entryGeneration+1}]){
    await l.event({...roster,pets:oldRoster,id:++id,...tag});
    await l.event({...move,id:++id,...tag});
    await next();count('rejected',expected);
    check(l.pending.has(2)&&l.ownerRevision===original&&l.motion.get(2)===m,'late result');
   }
   const pets=structuredClone(l.ownerPets),p=pets['0:1'];
   p.stats[10]=p.hp-=11;p.stats[11]-=3;p.projection_revision++;
   expected[1]=p.stats.slice(10,14);
   await l.event({...roster,pets,id:++id,entry_generation:l.entryGeneration});
   await next();count('changed',expected);
   check(l.pending.has(2)&&gameplay.petActor(2)===a&&l.ownerRevision===original+1,'actor restarted');
   await l.event({...move,id:++id,entry_generation:l.entryGeneration});
   await next();count('moved',expected);
   check(!l.pending.size&&l.motion.get(2).motion_revision===move.motion_revision,'motion not confirmed');
   return {entry:l.entryGeneration,map:v.data.map,phase,sequence,readings:expected};
 };
}"""


def state(step, zone, cell, generation, epoch):
    s = entry(step, zone, cell)
    s.update(epoch=epoch, entry_generation=generation)
    s['world']['pet_roster_entry_generation'] = generation
    s['world']['map_collision'].update(epoch=epoch, entry_generation=generation)
    return s


def verify(page, out, report):
    report.update(synthetic=True, real_accounts=0, player_time_seconds=0)
    page.evaluate(SETUP)
    for n,(width,height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width,height=height))
        epoch,base = 100+3*n,10+3*n
        assert page.evaluate(ENTER,state(1,'057',[117,99],base,epoch))['ready']
        front(page,'pets-panel')
        for step,zone,cell,phase in [(2,'003',[26,186],'transitioning'),
                                     (3,'057',[176,88],'reconnecting')]:
            s = state(step,zone,cell,base+step-1,epoch+1)
            result = page.evaluate('([s,p])=>cross(s,p)',[s,phase])
            assert result['map']==zone and result['entry']==s['entry_generation']
            report['checks'].append(dict(width=width,height=height,**result))
            front(page,'pets-panel')
            page.screenshot(path=out/f'{width}-{zone}.png')
            close(page,'pets-panel')
            assert page.evaluate("""()=>!scrollY&&[...document.querySelectorAll('.native-face')].every(face=>{
                const b=face.getBoundingClientRect();
                return b.top>=0&&b.left>=0&&b.right<=innerWidth&&b.bottom<=innerHeight&&
                    face.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
            })""")
            page.screenshot(path=out/f'{width}-{zone}-field.png')
            if step==2:
                front(page,'pets-panel')


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    sources=(__file__,SOURCE,SAMPLE,'tests/browser/test_world_shell_offline.py',
             'tests/browser/test_chase_frames_offline.py','web/maps/003/world.json')
    raise SystemExit(run_page(parser.parse_args().output,'pet-cross-',sources,verify))
