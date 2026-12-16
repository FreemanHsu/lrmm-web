"""Bounded, offline replay of 8z-01. Only route, vitals and public map layers enter the page."""
from argparse import ArgumentParser
from math import floor
import sys

from offline_page import ROOT, run_page
from test_chase_frames_offline import entry, ENTER, SAMPLE
from test_world_shell_offline import VIEWPORTS
sys.path.insert(0,str(ROOT/'tools'))
from review_pet_exit import VISITS, PETS, provenance, read, check_pages, check_history

LAYERS = ('schema','status','map','epoch','entry_generation','revision','profile','map_sha256',
          'width','height','flags_b64','metadata_b64','initial_list_observed','complete','scope')


def project(rows,epoch,offset):
    tag,g,zone,cell=VISITS[epoch]
    snap,=[e['state'] for e in rows if e['epoch']==epoch and e['type']=='snapshot']
    updates=[e for e in rows if e['epoch']==epoch and e['type']=='update']
    layers=[e for e in rows if e['epoch']==epoch and e['type']=='map_collision']
    assert [e['collision']['revision'] for e in layers]==list(range(len(layers)))
    # Use normalized times and a new synthetic entry. Do not send any
    # historical player, pet record, inventory or social projection to Chrome.
    seq=list(VISITS).index(epoch)+1
    s=entry(seq,zone,cell)
    s.update(epoch=offset+seq,entry_generation=offset+g)
    w=s['world']
    w['pet_roster_entry_generation']=s['entry_generation']
    w['player']['budget']=4
    for m in s['latest']:
        m.update(budget=4 if m['slot']==0 else 0,deadline=None,motion_revision=0,
                 generation=m['slot'],position_valid=True,position_requires_resync=False)
        if m['slot']:
            m['position_source']='owner_stationary_report'
            species,level,hp,mp,cap,limit=PETS[m['slot']-1]
            pet=w['pets']['0:'+str(m['slot']-1)]
            pet.update(generation=m['slot'],level=level,resource=species,hp=hp,max_hp=cap)
            pet['stats'][10:14]=[hp,mp,cap,limit]
    def collision(e):
        c=e['collision']
        assert (c['map'],c['epoch'],c['entry_generation'])==(zone,epoch,g)
        out={k:c[k] for k in LAYERS}
        out.update(epoch=s['epoch'],entry_generation=s['entry_generation'])
        return out
    beginning=updates[0]['bridge_ms'] if updates else layers[-1]['bridge_ms']+1
    w['map_collision']=collision([e for e in layers if e['bridge_ms']<beginning][-1])
    clock=snap['world']['clock']
    anchor=clock['server_tick']+beginning-clock['received_ms']
    stream=[]
    for e in rows:
        if e['epoch']!=epoch or e['bridge_ms']<beginning:continue
        if e['type']=='map_collision':
            data=dict(type='map_collision',collision=collision(e))
        elif e['type']=='update':
            data={k:e[k] for k in ('type','slot','cell','target','generation','budget','motion_revision',
                                     'position_valid','position_requires_resync')}
            if data['slot']:
                data['position_source']=e['position_source']
            data.update(deadline=10000+e['deadline']-floor(anchor),delay_ms=0)
        else:continue
        stream.append([e['bridge_ms']-beginning,data])
    span=next((e['bridge_ms']-beginning for e in rows if e['type']=='map_leave' and
               e['previous_epoch']==epoch),0)
    return s,dict(events=stream,span=span,expected=PETS,tag=tag)


PLAY = """async ({events,span,expected,tag,offset})=>{
 const v=worldPreview,l=v.live,sim=v.sim,actors=[sim.player,...sim.pets];
 const check=(x,k)=>{if(!x)throw Error(tag+' '+k)};
 const faces=[...document.querySelectorAll('.native-face')];
 const slots=[...document.querySelectorAll('[data-summon-slot]')];
 const point=a=>[a.cell.x,a.cell.y];
 const result={tag,offset,span,frames:0,firstCells:actors.map(point),firstRoutes:actors.map(a=>a.route.length),firstSegments:actors.filter(a=>a.segment).length,motion:0,newLayers:0,priorCellGaps:[],moving:[0,0,0,0],maxQueue:0};
 let now=offset,i=0;
 sim.serverClock=()=>10000+Math.floor(now);
 function observe(){
   check(l.ready&&l.ownerBound&&l.entryGeneration===v.liveWorld.pet_roster_entry_generation&&v.liveWorld.map===v.data.map&&v.sim===sim&&actors.length===4,'world');
   for(const [j,[rid,level,hp,mp,mh,mm]] of expected.entries()){
    const actor=actors[j+1],p=l.ownerPets['0:'+j],m=l.motion.get(j+1);
    check(actor===gameplay.petActor(j+1)&&m.generation===actor.generation&&
          actor.motionRevision===m.motion_revision&&p.level===level&&p.resource===rid,'binding');
    check(faces[j+1].title.includes('HP '+hp+' / '+mh)&&faces[j+1].title.includes('MP '+mp+' / '+mm)
       &&slots[j].textContent.includes('HP '+hp+'/'+mh+' · MP '+mp+'/'+mm),'pet bars');
    const current=PetUI.petStatus(v.liveWorld.pets['0:'+j]);
    check(current&&Boolean(current.positionPending)===(m.position_valid!==true),'movement proof');
   }
   for(const [index,a] of actors.entries()){
    if(a.segment||a.route.length)result.moving[index]++;
    check(Number.isFinite(a.pos.x)&&Number.isFinite(a.pos.y),'position');
   }
   result.frames++;
   result.maxQueue=Math.max(result.maxQueue,sim.updates.length,l.pending.size);
 }
 observe();
 for(;now<=span;now+=25){
  while(i<events.length&&events[i][0]<=now){
   const [,data]=events[i++];
   if(data.type==='update'){
    const a=actors[data.slot],xy=point(a);
    if(xy.some((n,j)=>n!==data.cell[j]))result.priorCellGaps.push([data.motion_revision,data.slot,xy,data.cell]);
    result.motion++;
   }else result.newLayers++;
   await l.event({...data,id:l.lastId+1,epoch:l.epoch,entry_generation:l.entryGeneration,received_ms:performance.now()});
  }
  v.advance(25);
  observe();
  if(result.frames%20===0)await new Promise(resolve=>requestAnimationFrame(resolve));
 }
 check(i===events.length&&l.pending.size===0&&sim.updates.length===0,'queue');
 result.lastCells=actors.map(point);
 result.targets=actors.map(a=>l.motion.get(a.serverSlot).target);
 result.remaining=actors.map(a=>a.route.length);
 result.snaps=sim.events.filter(e=>e.snap).length;
 result.catchup=sim.catchupEvents.length;
 result.moves=actors.map(a=>a.motionRevision);
 return result;
}"""


def verify(page,out,report):
    pages,states,rows=read()
    provenance(pages[0])
    check_pages(pages)
    check_history(states,rows)
    report.update(synthetic=True,actual_accounts=0,player_time_seconds=0)
    for n in range(4):
        for index,(width,height) in enumerate(VIEWPORTS):
            page.set_viewport_size(dict(width=width,height=height))
            for epoch in VISITS:
                state,scenario=project(rows,epoch,100*(n*len(VIEWPORTS)+index+1))
                if report['checks']:
                    page.evaluate("""async epoch=>{
                       const l=worldPreview.live;
                       await l.event({id:l.lastId+1,type:'phase',phase:'transitioning',epoch});
                       if(l.ready||l.pending.size||l.motion.size)throw Error('old motion');
                       if([...document.querySelectorAll('.native-face')].some(b=>!b.disabled))throw Error('old party');
                    }""",state['epoch'])
                assert page.evaluate(ENTER,state)['ready']
                scenario['offset']=n*6.25
                result=page.evaluate(PLAY,scenario)
                report['checks'].append(dict(width=width,height=height,**result))
                steps={589:10,591:1}.get(epoch,0)
                assert result['moves']==[steps]*4 and result['motion']==steps*4
                assert result['maxQueue']==result['snaps']==result['catchup']==0
                assert result['firstCells']==[VISITS[epoch][-1]]*4
                assert result['firstRoutes']==[0]*4 and not result['firstSegments']
                assert not result['priorCellGaps'] and result['newLayers']==(12 if epoch==589 else 0)
                final={589:[[179-i,86] for i in range(4)],591:[[21+i,186] for i in range(4)]}
                wanted=final.get(epoch,result['firstCells'])
                assert result['targets']==wanted
                # At 18.75 ms the last tick before leaving 003 is one step
                # earlier. Do not tick across map_leave to force arrival.
                partial=epoch==591 and n==3
                assert result['lastCells']==([[22,186],*wanted[1:]] if partial else wanted)
                assert result['remaining']==[int(partial),0,0,0]
                if steps and n in (0,3):
                    page.screenshot(path=out/f'{width}-{result["tag"]}-{n}.png')


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    sources=(__file__,SAMPLE,'tools/review_pet_exit.py','tests/browser/test_world_shell_offline.py',
             'tests/browser/test_chase_frames_offline.py','web/maps/003/world.json')
    raise SystemExit(run_page(parser.parse_args().output,'pet-exit-',sources,verify))
