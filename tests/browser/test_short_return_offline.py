"""Offline gate recovery with a two-cell return and delayed prior-entry events."""
from argparse import ArgumentParser

from offline_page import run_page
from test_gate_ready_offline import ENTER, SAMPLE, VIEWPORTS, scene


RECOVER="""async ({north,town,order,retire})=>{
 const v=worldPreview,l=v.live;
 const ensure=(ok,label)=>{if(!ok)throw Error(label)};
 const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const faces=()=>[...document.querySelectorAll('.native-face')].filter(n=>!n.disabled);
 const send=e=>l.event({...e,id:l.lastId+1});
 const revisions=()=>l.slots.map(i=>l.motion.get(i).motion_revision);
 const pending=()=>[...l.pending].join();
 const first=l.epoch,entry=l.entryGeneration,posts=[];
 const leave=async (phase,epoch)=>{
   await send({type:'phase',phase,epoch});
   await frame();
   ensure(!l.ready&&!l.pending.size&&!l.motion.size&&faces().length===0,'old party');
 };
 const enter=async s=>{
   s.world.clock.received_ms=performance.now();
   for(const m of s.latest)m.received_ms=s.world.clock.received_ms;
   await l.sync(s,l.generation);
   await frame();
   ensure(l.ready&&l.epoch===s.epoch&&l.entryGeneration===s.entry_generation&&v.data.map===s.map,'map');
   ensure(faces().length===4&&!l.pending.size&&!l.movingPost&&revisions().join()==='0,0,0,0','party reset');
   for(const [i,a] of [v.sim.player,...v.sim.pets].entries()){
     ensure(!a.segment&&!a.route.length&&a.cell.x===s.latest[i].cell[0]&&a.cell.y===s.latest[i].cell[1],'old path');
     if(!i)continue;
     const [hp,mp,mh,mm]=s.world.pets['0:'+(i-1)].stats.slice(10,14);
     ensure(faces()[i].title.includes('HP '+hp+' / '+mh)&&faces()[i].title.includes('MP '+mp+' / '+mm),'vitals');
   }
 };
 await leave('transitioning',first+1);
 await leave('reconnecting',first+1);
 await enter(north);
 const goals=[[21,185],[22,185],[23,185],[23,185]],before=[...l.motion.values()];
 const real=l.post;
 try{
   l.post=async (path,data)=>{posts.push({path,data:structuredClone(data)});return {request_id:42}};
   await l.move(goals);
 }finally{l.post=real}
 ensure(posts.length===1&&posts[0].path==='/api/move'&&posts[0].data.epoch===north.epoch,'one post');
 const planned=posts[0].data.actors;
 ensure(planned.length===4&&planned.every(({slot,generation,target},i)=>
   slot===i&&generation===before[i].generation&&target.join()===goals[i].join()),'four targets');
 ensure(pending()==='0,1','changed slots only');
 const move=i=>({...before[i],slot:i,target:goals[i],type:'update',motion_revision:1,request_id:42,
    position_valid:i===0,position_source:i?'wire_76':before[i].position_source,received_ms:performance.now(),
    epoch:north.epoch,entry_generation:north.entry_generation});
 const roster=()=>{
   const pets=structuredClone(l.ownerPets);
   delete pets['0:0'];
   return {type:'owner_pets',epoch:north.epoch,entry_generation:north.entry_generation,opcode:188,
     revision:l.ownerRevision+1,pets,actors_added:[],actors_removed:[{slot:1,generation:1}],pending_cancelled_slots:[1]};
 };
 let rejected=0;
 const stale=async tag=>{
   const cursor=l.lastId,held=pending(),motions=[...l.motion.values()],rev=l.ownerRevision;
   for(const ev of [roster(),{...move(0),type:'wire_update',rtt_ms:11},move(0),move(1)]){
     await send({...ev,...tag});
     ensure(cursor===l.lastId&&held===pending()&&rev===l.ownerRevision&&motions.every((m,i)=>l.motion.get(i)===m),'late event');
     rejected++;
   }
 };
 await stale({epoch:first,entry_generation:entry});
 await stale({entry_generation:entry});
 await stale({epoch:first});
 if(retire){
   await send(roster());
   ensure(pending()==='0'&&!l.motion.has(1)&&!l.ownerPets['0:0'],'retired actor');
   await send(move(1));
   ensure(pending()==='0'&&!l.motion.has(1),'retired echo');
   await send(move(0));
 }else{
   await send(move(order[0]));
   ensure(pending()===String(order[1]),'partial');
   await send(move(order[0]));
   ensure(pending()===String(order[1]),'duplicate');
   await send(move(order[1]));
 }
 await frame();
 ensure(!l.pending.size&&l.motion.get(2)===before[2]&&l.motion.get(3)===before[3],'stationary');
 const result={slots:[...l.slots],revisions:revisions(),targets:planned.map(a=>a.target)};
 await leave('transitioning',town.epoch);
 await enter(town);
 await stale({epoch:north.epoch,entry_generation:north.entry_generation});
 await frame();
 ensure(faces().length===4&&revisions().join()==='0,0,0,0'&&!v.sim.updates.length,'stale return');
 return {...result,rejected};
}"""


def verify(page,out,report):
    report.update(synthetic=True,actual_accounts=0,player_time_seconds=0)
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        for mode in ('owner-first','pet-first','retired'):
            e=100+10*len(report['checks'])
            assert page.evaluate(ENTER,scene(1,'057',[173,88],e,e))['ready']
            retire=mode=='retired'
            result=page.evaluate(RECOVER,dict(north=scene(2,'003',[23,185],e+2,e+5),
                                 town=scene(3,'057',[177,84],e+3,e+6),retire=retire,
                                 order=[1,0] if mode=='pet-first' else [0,1]))
            report['checks'].append(dict(width=width,height=height,mode=mode,**result))
            assert result['slots']==([0,2,3] if retire else [0,1,2,3])
            assert result['revisions']==([1,0,0] if retire else [1,1,0,0])
            assert result['rejected']==16
            page.screenshot(path=out/f'{width}-{mode}.png')


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    sources=(__file__,SAMPLE,'tests/browser/test_gate_ready_offline.py',
             'tests/browser/test_pet_entry_frames_offline.py','tests/browser/test_chase_frames_offline.py',
             'tests/browser/test_world_shell_offline.py','web/maps/003/world.json')
    raise SystemExit(run_page(parser.parse_args().output,'short-return-',sources,verify))
