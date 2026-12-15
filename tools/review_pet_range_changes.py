"""Bounded offline evidence for 8bq, including the blocked leg before the HUD stop."""
from copy import deepcopy
import sys

from review_client_saves import check, compare, Mismatch, snapshot
from review_east_coast import read, END, difference, stable, LOGIN, gauges, digest, rows, timeline, runtime, TAILS

HALF = {'B':(819,1665372250),'C':(387,693307384)}
LAST = {'B':(828,1676284478),'C':(394,702346792)}
VISITS = {
    (1,'B'):[(813,7,'057',[174,81]),(814,8,'003',[25,182]),(815,9,'057',[175,84]),(817,14,'057',[175,84])],
    (1,'C'):[(379,7,'057',[177,81]),(380,8,'003',[26,183]),(382,13,'003',[119,138]),
             (383,14,'057',[173,83]),(385,19,'057',[173,83])],
    (2,'B'):[(820,4,'057',[175,84]),(821,5,'003',[25,183]),(822,10,'003',[116,143]),
             (823,11,'057',[173,82]),(826,19,'057',[173,82])],
    (2,'C'):[(388,4,'057',[173,83]),(389,5,'003',[24,181]),(390,6,'057',[174,81]),(392,11,'057',[174,81])],
}


def distances(events,start,limit):
    mobs = dict(start['world']['entities'])
    changes = []
    for event in events:
        if event['epoch']!=822 or event['id']<=start['last_event_id'] or event['bridge_ms']>=limit:
            continue
        if event['type']=='entity':
            entity = event['entity']
            mobs[entity['key']] = entity
        elif event['type']=='entity_removed':
            mobs.pop(event['key'],None)
        else:
            continue
        nearest = min((max(abs(x-y) for x,y in zip(m['cell'],[116,143]))
             for m in mobs.values() if m['kind']==4 and 0<=m['id']<=1023 and
             m.get('status')!=1 and 0<m.get('hp',0)<=m.get('max_hp',0) and
             (m['cell']==m.get('target') or 'target' not in m and 'deadline' not in m)),default=None)
        if not changes or changes[-1][1]!=nearest:
            changes.append((event['id'],nearest))
    return changes


def range_check(events,pages,states):
    start = states['sync']
    check(start['last_event_id']==707 and start['epoch']==822 and
          [r['target'] for r in start['latest']]==[[116,143]]*4,'caster origin')
    gauges(start['world'])
    first,second = rows(pages,'selection')
    sample, = rows(pages,'samples')
    for frame,expected in [(first,(708,None)),(second,(726,17)),(sample,(746,15))]:
        # Host monotonic timestamps bracket the UI observation. No exact frame claim.
        history = distances(events,start,frame['mono']*1000)
        check(history and history[-1]==expected,'reported distance')
    check(all(d is None or d>8 for _,d in history),'available target')
    check(states['endcheck']['last_event_id']>=726,'ordering')


def verify(n,actor):
    run = f'8bq-0{n}'
    src = '9br-02' if n==1 else '8bq-01'
    start,end = (END[actor],HALF[actor]) if n==1 else (HALF[actor],LAST[actor])
    events = read(actor,start,end)
    pages = [r for r in timeline(run) if r['seat']==actor]
    boot, = rows(pages,'start')
    check(all(boot['web'][name]==digest('89ad2ab5','web/'+name)
              for name in ('world-player.js','pet-target-ui.js','play-shell.js','npc-ui.js')),'client')
    check((boot['epoch'],rows(pages,'offset')[0]['offset'])==start and
          [r['epoch'] for r in rows(pages,'released')]==[end[0]-1],'leases')
    visit = VISITS[n,actor]
    check([(r['epoch'],r['map'],r['cell']) for r in rows(events,'entry')]==
          [(epoch,m,c) for epoch,_,m,c in visit],'map entry')
    check([(r['epoch'],r['entry'],r['map']) for r in pages if r.get('ready_edge')]==
          [(epoch,i,m) for epoch,i,m,_ in visit],'ready')
    check([e['epoch'] for e in rows(events,'phase') if e.get('reason')=='LoginRejected']==
          {(1,'B'):[812],(1,'C'):[378],(2,'B'):[825],(2,'C'):[]}[n,actor],'reconnection')
    blocked = (n,actor)==(1,'C')
    move = ['api/move']
    middle = {(1,'B'):move*2,(1,'C'):move*14+LOGIN[2:]+LOGIN[:2]+move*13,
              (2,'B'):move*13+['api/resync']+move*12,(2,'C'):move*26}[n,actor]
    expected = LOGIN[:2]+middle+LOGIN[2:]+LOGIN
    check([(r['path'],r['status']) for r in rows(pages,'response')]==[(p,200) for p in expected],'responses')
    requests = rows(pages,'request')
    if blocked:
        denied, = rows(pages,'denied')
        failed, = rows(pages,'requestfailed')
        stop = requests.pop(16)
        check(stop['path']==failed['path']=='api/move' and
              stop['mono']<=denied['mono']<=failed['mono']<requests[16]['mono'],'local refusal')
    else:
        check(not rows(pages,'denied') and not rows(pages,'requestfailed'),'transport')
    check([r['path'] for r in requests]==expected and not rows(pages,'pageerror'),'requests')
    legs = rows(pages,'leg')
    check(len(legs)==expected.count('api/move') and
          all(len(r['legs'])==(4 if actor=='B' else 1) for r in legs),'members')
    members = [(r['epoch'],i,t) for r in legs for i,t in enumerate(r['legs'])]
    for kind in ('wire_update','update'):
        check([(e['epoch'],e['slot'],e['target']) for e in rows(events,kind)]==members,'move')
    check(not any(e['type'] in ('attack_requested','combat','pickup_requested','inventory_delta',
              'skill_operation','pet_target_operation') for e in events),'no action')
    states = {}
    for r in rows(pages,'audit'):
        state = snapshot(run+'/'+actor+'-'+r['tag'])
        check((state['epoch'],state['entry_generation'])==(r['epoch'],r['entry']) and
              not r['pending'] and state['pending'] is None,'audit')
        if r['phase']=='offline':
            check(not r['connections'] and state['phase']=='offline','disconnect')
            continue
        check(r['connections']==1,'zone')
        stable(snapshot(src+'/'+actor+'-final'),state)
        states[r['tag']] = state
    difference(states['home'],states['final'])
    for tag in ('home','final'):
        compare(actor,states[tag],states[tag])
    if blocked:
        check(states['halt']['latest'][0]['target']==states['recover']['world']['player']['cell']==[119,138],
              'stopped short')
    if n==2:
        stamp, = rows(pages,'stop')
        check(stamp['leg']==12 and legs[12]['mono']<stamp['mono']<legs[13]['mono']
              and states['halt']['latest'][0]['target']==([116,143] if actor=='B' else [119,139]),'HUD stop')
        check([r['samples'] for r in rows(pages,'samples')]==[[]],'effects')
        check([(r['label'],r['enabled']) for r in rows(pages,'selection')]==
              ([('2',False),('1',False)] if actor=='B' else []),'manual selection')
        if actor=='B':
            for tag,owner,other in [('halt',65,62),('endcheck',71,5)]:
                world = states[tag]['world']
                peer = snapshot(run+'/C-'+tag)['world']
                b,c = str(world['player']['entity_id']),str(peer['player']['entity_id'])
                check(world['entities']['3:'+c]['entry_generation']==other and
                      peer['entities']['3:'+b]['entry_generation']==owner,'peer')
                for i in range(3):
                    remote = peer['entities'][f'{i}:{b}']
                    local = world['pets'][f'0:{i}']
                    check(remote['owner_entry_generation']==owner and
                          remote['entry_generation']==owner+1+i and
                          (remote['resource'],remote['level'])==(local['resource'],local['level']),'trio')
            range_check(events,pages,states)
            return events,pages,states


def audit():
    for actor in 'BC':
        verify(1,actor)
    verify(2,'C')
    events,pages,states = verify(2,'B')
    index = {e['id']:e for e in events if e['epoch']==822}
    for obj,k,v in [(index[708]['entity'],'target',[103,154]),
                    (states['sync']['latest'][2],'target',[118,143]),
                    (states['sync']['world']['pets']['0:1']['stats'],11,55),
                    (rows(pages,'samples')[0],'mono',index[737]['bridge_ms']/1000+.01)]:
        old = deepcopy(obj[k])
        try:
            obj[k]=v
            range_check(events,pages,states)
        except Mismatch:
            continue
        else:
            raise Mismatch('invalid range accepted')
        finally:
            obj[k]=old
    print('Blocked move accounted for. Two HUD stops. No skill request. Four range controls rejected.')


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit()
    if sys.argv[1:]:
        runtime(dict(TAILS,A=2153,B=828,C=394))
