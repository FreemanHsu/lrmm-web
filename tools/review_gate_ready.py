"""Read-only comparison of two ordinary 057/003 round trips on the 1707 test server."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_multiplayer_session import review as measure, stats
from review_pet_entry_frames import STATS, SLOTS
from review_tree_survey import LOG_ROOT, versions

ROUTE=[[125,97],[133,96],[134,96],[142,95],[150,95],[156,95],[163,94],[168,90],[176,86],[179,86]]
SETUP=[[169,91],[161,94],[157,95],[149,96],[141,98],[133,99],[125,99],[118,99],[117,99]]
RUNS={
    '8bi-01':('f59e9f8c',3219255923,2073,[26,184],[177,86],(243.0,62.1,257.5,49.9)),
    '8bj-01':('609d92a8',3233296675,2080,[26,180],[173,88],(202.9,0,220.1,0)),
}


def read(run):
    version,offset,ep,*_=RUNS[run]
    pages=[json.loads(line) for line in (ROOT/f'multi-{run}/timeline.ndjson').read_text().splitlines()]
    start=pages[0]
    versions(start,version)
    for path in ('web/live-connection.js','web/experience.js','web/daily-route.js','web/pet-ui.js',
                 'web/play-shell.js','gateway/owner_pet_session.py'):
        folder,key=path.split('/')
        raw=subprocess.check_output(['git','show',version+':'+path],cwd=ROOT.parent)
        check(sha256(raw).hexdigest()==start[folder][key],'build')
    check(start['entry_script']=='gateway/standalone.py' and start['entry_sha']==start['gateway']['standalone.py']
          and start['browser']=='159.0.8154.59','gateway')
    log=[]
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(offset)
        for line in stream:
            e=json.loads(line)
            check(ep<=e['epoch']<=ep+6,'window')
            if e['type'] in ('entry','snapshot','phase','owner_pets','request','wire_update','update','map_leave',
                             'combat','attack_requested','pet_position_uncertain','fault'):
                log.append(e)
            if e['epoch']==ep+6 and e.get('phase')=='offline':
                break
    tags=['first']+(['start'] if run=='8bj-01' else [])+['north','town','refresh','off','final','done']
    states={k:snapshot(f'{run}/A-{k}') for k in tags}
    base=snapshot(('8bf-01' if run=='8bi-01' else '8bi-01')+'/A-final')
    return pages,states,base,log


def motion_frames(sample,visits):
    edges=sample['edges']
    check(len(edges)==len(visits)*2 and all(e['n']>0 and not e['waitingErrors'] for e in edges),'phase coverage')
    check(all(e['key']=='waiting' and e['map'] is None and e['usable'] is None for e in edges[::2]),'waiting')
    check(all(a['start']<b['start'] for a,b in zip(edges,edges[1:])),'clock order')
    check(not sample['issues'] and sample['max_wait']==(4 if len(visits)==3 else 0),'sample')
    changes=sample['changes']
    check([row[0] for row in changes]==sorted(set(row[0] for row in changes)),'frame order')
    offset=0
    for (ep,g,zone,moves),edge in zip(visits,edges[1::2],strict=True):
        check(edge['key']==f'{ep}-{g}' and edge['map']==zone and edge['usable']>=edge['start'],'edge binding')
        steps=[(tick,v) for tick,e,h,v in changes if e==ep and h==g]
        check(steps and steps[0][0]==offset+1 and steps[-1][0]<=offset+edge['n'],'frame bounds')
        by_slot=[[] for _ in SLOTS]
        for tick,vector in steps:
            check([a for a,b in vector]==SLOTS,'four members')
            for i,rev in vector:
                if not by_slot[i] or by_slot[i][-1]!=rev:
                    by_slot[i].append(rev)
        counts=[moves]*4 if isinstance(moves,int) else moves
        check(all(revs==list(range(m+1)) for revs,m in zip(by_slot,counts,strict=True)),
              'complete motion and fresh reset')
        offset+=edge['n']
    check(offset==sample['frames_checked'] and all((e,h) in [v[:2] for v in visits] for _,e,h,_ in changes),
          'frame totals')
    return offset


def frames(pages,states,ep,prep,expected):
    reads=[r for r in pages if r['kind']=='display']
    check([e['tag'] for e in reads]==[k for k in states if k not in ('off','done')],'checkpoints')
    for e in reads:
        s=states[e['tag']]
        check((e['epoch'],e['entry'])==(s['epoch'],s['entry_generation']) and not e['issues'],'display identity')
    first,second=reads[-3],reads[-1]
    for r in reads:
        parent=first if r['tag'] not in ('refresh','final') else second
        check(r['changes']==[v for v in parent['changes'] if v[0]<=r['frames_checked']],'cumulative frames')
    n=motion_frames(first,[(ep,4,'057',prep+10),(ep+1,5,'003',1),(ep+2,6,'057',0)])
    n+=motion_frames(second,[(ep+2,6,'057',0),(ep+4,11,'057',0)])
    # Same rAF observer for waiting, readiness and route selector. The
    # independent Room sampler can run earlier within the very same frame.
    edges=first['edges']
    clocks=[]
    for before,ready in [(edges[2],edges[3]),(edges[4],edges[5])]:
        clocks.extend([round(ready['start']-before['start'],1),round(ready['usable']-ready['start'],1)])
    check(tuple(clocks)==expected,'route timing')
    independent=[a for a in pages if 'ready_edge' in a]
    check([(a['epoch']-ep,a['entry'],a['ready_edge']) for a in independent]==[
          (0,4,True),(1,4,False),(1,5,True),(2,5,False),(2,6,True),(2,6,True),(2,6,False),(4,11,True),(4,11,False)]
          and all(a['visible'] for a in independent),'ready edges')
    return n,clocks


def walk(log,pages,ep,prep,north,origin):
    ids=[e['id'] for e in log]
    check(ids==sorted(set(ids)) and log[-1].get('phase')=='offline' and log[-1]['epoch']==ep+6,'shutdown')
    check(not any(e['type'] in ('fault','combat','attack_requested','pet_position_uncertain') for e in log),'unexpected action')
    gates=[e for e in log if e['type']=='map_leave']
    check([(e['previous_epoch'],e['epoch'],e['from_map']) for e in gates]==[(ep,ep+1,'057'),(ep+1,ep+2,'003')],'exits')
    paths=[e for e in pages if e['kind']=='route']
    requests=[e for e in log if e['type']=='request']
    targets=prep+ROUTE+[[21,north[1]]]
    received=[e for e in log if e['type']=='wire_update']
    delivered=[e for e in log if e['type']=='update']
    check(len(received)==len(delivered)==4*len(targets) and len(paths)==len(requests)==len(targets),'one acknowledgement')
    previous=[origin]*4
    for index,(path,req,goal) in enumerate(zip(paths,requests,targets,strict=True)):
        ret=int(index==len(targets)-1)
        if ret:
            previous=[north]*4
        revision=1 if ret else index+1
        check(path['epoch']==req['epoch']==ep+ret and req['slots']==SLOTS and req['targets'][0]==goal and
              path['actors']==[dict(slot=i,generation=i,target=req['targets'][i]) for i in SLOTS],'plan')
        limit=min(gates[ret]['id'],requests[index+1]['id']) if not ret else gates[1]['id']
        for i in SLOTS:
            wire,u=received[4*index+i],delivered[4*index+i]
            check(req['id']==wire['request_id'] and req['id']<wire['id']<u['id']<limit and wire['epoch']==ep+ret and
                  wire['entry_generation']==4+ret and wire['slot']==wire['generation']==i and
                  wire['motion_revision']==revision and wire['cell']==previous[i] and wire['target']==req['targets'][i],
                  'movement context')
            check(wire['position_valid'] is (i==0) and (not i or wire['position_source']=='wire_76')
                  and not wire['position_requires_resync'],'position proof')
            fields=lambda q:{k:v for k,v in q.items() if k not in ('type','id','bridge_ms','delivered_ms')}
            check(fields(wire)==fields(u) and wire['received_ms']<=wire['bridge_ms']<=u['delivered_ms']<=u['bridge_ms'],
                  'delivery')
        previous=req['targets']
    return stats([e['rtt_ms'] for e in received[-44:]])

def roster(log,states,entries):
    for key in ('entry','snapshot'):
        check([e['epoch'] for e in log if e['type']==key]==[r[0] for r in entries],'four entries')
    check(sum(e['type']=='owner_pets' for e in log)==92,'roster count')
    for epoch,g,zone,cell,tag in entries:
        events=[q for q in log if q['epoch']==epoch]
        gate,=[q for q in events if q['type']=='entry']
        snap,=[q for q in events if q['type']=='snapshot']
        s=snap['state']
        w=s['world']
        check(gate['id']<snap['id']<=states[tag]['last_event_id'] and gate['cell']==cell and
              gate['map']==zone==w['map'] and w['player']['cell']==cell and
              g==s['entry_generation']==w['map_collision']['entry_generation']==w['pet_roster_entry_generation']
              and w['pet_roster_revision']==23 and w['pets']==states[tag]['world']['pets'],'snapshot')
        check(s['latest']==states[tag]['latest'] and [m['slot'] for m in s['latest']]==SLOTS and
              all(m['cell']==m['target']==cell and m['position_valid'] is True
                  and m['generation']==m['slot'] and not m.get('motion_revision') for m in s['latest']),'stationary')
        records={}
        for n,e in enumerate((q for q in events if q['type']=='owner_pets'),1):
            check(gate['id']<e['id']<snap['id'] and e['entry_generation']==g and e['opcode']==0x67
                  and e['revision']==n and not e['actors_removed'] and not e['pending_cancelled_slots'],'enumeration')
            key,=set(e['pets'])-records.keys()
            records[key]=w['pets'][key]
            check(e['pets']==records and e['actors_added']==([s['latest'][n]] if n<=3 else []),'prefix')
        check(records==w['pets'],'roster completeness')


def verify(run,pages,states,base,log):
    _,_,ep,north,home,clocks=RUNS[run]
    prep=SETUP if run=='8bj-01' else []
    origin=[177,86] if prep else [117,99]
    check(pages[0]['epoch']==ep-1 and pages[-1]['kind']=='released' and pages[-1]['epoch']==ep+5
          and all(q['seat']=='A' and q['kind'] not in ('requestfailed','denied','pageerror') for q in pages),'browser run')
    cycle=['api/login','api/characters/select','api/logout']
    paths=cycle[:2]+['api/move']*(len(prep)+11)+cycle[2:]+cycle
    check([q['path'] for q in pages if q['kind']=='request']==paths and
          [(q['path'],q['status']) for q in pages if q['kind']=='response']==[(p,200) for p in paths],'HTTP')
    check([q['leg'] for q in pages if q['kind']=='departure']==(['meet'] if prep else [])+['north','home'],'legs')
    safety,=[q for q in pages if q['kind']=='safety']
    check(safety['segments']==11+len(prep) and safety['same_journals'] is True,'journals')
    check(base['epoch']==ep-3 and base['world']['player']['cell']==origin and
          base['world']['player']['gold']==107904677 and len(base['world']['pets'])==23,'baseline')
    tags={'first':(0,4,origin),'start':(0,4,origin),'north':(1,5,north),'town':(2,6,home),
          'refresh':(2,6,home),'off':(3,7,None),'final':(4,11,home),'done':(5,12,None)}
    check([(r['tag'],r['epoch'],r['entry'],r['pending'],r['connections']) for r in pages if r['kind']=='audit']==
          [(k,ep+tags[k][0],tags[k][1],False,int(tags[k][2] is not None)) for k in states],'audits')
    for tag,s in states.items():
        advance,g,cell=tags[tag]
        check(s['epoch']==ep+advance and s['entry_generation']==g and s['pending'] is None,'save epoch')
        if cell is None:
            check(s['phase']=='offline' and not s['latest'] and not s['world']['map'],'logout')
            continue
        expected=deepcopy(base)
        expected['world']['player']['cell']=cell
        if tag=='north':
            expected['world']['map']='003'
            check(persistent(expected)==persistent(s),'north save')
        else:
            compare('A',expected,s)
        w=s['world']
        check(w['synthesis_techniques']==base['world']['synthesis_techniques'] and w['synthesis_techniques_complete']
              and s['operations']=={'fare_operation':'confirmed'} and not w['pickup_pending']
              and not w['combat']['target'],'no pending operations')
        check([(p['resource'],*p['stats'][10:14]) for p in
               (w['pets']['0:'+str(i)] for i in range(3))]==STATS,'vitals')
        steps={'first':0,'start':9,'north':len(prep)+10,'final':0}.get(tag,len(prep)+11)
        check([s['packet_counts'].get('zone:'+k,0) for k in ('send:114','receive:117','receive:118','receive:103')]==
              [steps,steps,3*steps,23*(advance+1 if advance<3 else 1)],'zone counts')
    check(states['town']['latest']==states['refresh']['latest'],'refresh')
    roster(log,states,[(ep,4,'057',origin,'first'),(ep+1,5,'003',north,'north'),
                       (ep+2,6,'057',home,'town'),(ep+4,11,'057',home,'final')])
    n,wait=frames(pages,states,ep,len(prep),clocks)
    independent=[q['stamp'] for q in pages if 'ready_edge' in q]
    page_intervals=[round(independent[i+1]-independent[i],1) for i in (1,3)]
    phases=[q for q in log if q['type']=='phase']
    login=['login','characters','selecting','entering','online']
    check([q['phase'] for q in phases]==login+['transitioning','online']*2+['offline']+login+['offline']*2,
          'two ordinary entries and two exits')
    bridge_intervals=[]
    for i,delta in [(5,1),(7,2)]:
        leaving,arriving=phases[i:i+2]
        check(leaving['epoch']==arriving['epoch']==ep+delta,'gate epoch')
        bridge_intervals.append(round(arriving['bridge_ms']-leaving['bridge_ms'],2))
    check((page_intervals,bridge_intervals)==(([243.6,220.0],[143.88,151.09]) if prep else
                                             ([284.1,257.6],[171.59,182.36])),'independent intervals')
    return n,wait,walk(log,pages,ep,prep,north,origin)


def audit():
    for run in RUNS:
        data=read(run)
        n,clocks,rtt=verify(run,*data)
        print(run,n,'ready observations, wait and additional selector delay (ms)',clocks,'11-step RTT',rtt)
        print(measure(data[0],'A'))
    # Use the revised build for mutation controls.
    for change in ('gear','pet','carry','extra','receipt','wire','phase','lost','stale HUD','late','revision',
                   'wrong entry','wrong map','relog','stale actor','hold','journal'):
        p,s,b,e=deepcopy(data)
        final=s['final']['world']
        display=next(q for q in p if q['kind']=='display' and q['tag']=='town')
        received=next(q for q in e if q['type']=='wire_update' and q['epoch']==2081)
        if change=='gear':final['inventory']['equipment'].clear()
        if change=='pet':final['pets']['0:2']['stats'][11]-=1
        if change=='carry':s['north']['latest'][1]['target']=[178,86]
        if change=='extra':p.insert(-1,next(q for q in p if q['kind']=='request'))
        if change=='receipt':next(q for q in e if q['type']=='update')['position_valid']=False
        if change=='wire':received['entry_generation']=4
        if change=='phase':display['edges'][2]['key']='2080-4'
        if change=='lost':e.remove(received)
        if change=='stale HUD':display['edges'][4]['waitingErrors']=1
        if change=='late':display['edges'][3]['usable']+=16
        if change=='revision':display['changes'][-1][-1][-1][-1]=1
        if change=='wrong entry':next(q for q in e if q['type']=='snapshot')['state']['world']['pet_roster_entry_generation']=1
        if change=='wrong map':next(q for q in e if q['type']=='map_leave')['from_map']='003'
        if change=='relog':s['final']['epoch']=2082
        if change=='stale actor':next(q for q in e if q['type']=='owner_pets')['actors_added'][0]['generation']=9
        if change=='hold':s['done']['pending']={'slots':[0]}
        if change=='journal':next(q for q in p if q['kind']=='safety')['same_journals']=False
        try:
            verify('8bj-01',p,s,b,e)
        except Mismatch:
            continue
        raise Mismatch('change accepted: '+change)
    print('17 altered observations rejected.')


if __name__=='__main__':
    try:
        check(len(sys.argv)==1,'historical comparison takes no arguments')
        audit()
    except Mismatch as exc:
        sys.exit(f'Round trip evidence mismatch: {exc}')
    except (KeyError,IndexError,OSError,ValueError,TypeError,StopIteration):
        sys.exit('Missing or malformed local evidence.')
