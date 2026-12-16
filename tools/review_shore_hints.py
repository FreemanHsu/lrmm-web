"""Read the bounded 8br-01 evidence. No live inputs, credentials or player names."""
import sys
from collections import Counter

from review_client_saves import check, compare, Mismatch, snapshot
from review_east_coast import (difference, gauges, LOGIN, rows, runtime, session,
                               stable, TAILS, timeline)
from review_pet_range_changes import LAST

END = {'B':(838,1692120941), 'C':(404,716490707)}
VISITS = {
    'B':[(829,4,'057',[173,82]),(830,5,'003',[22,179]),(831,6,'017',[37,132]),
         (832,11,'017',[179,92]),(833,12,'003',[228,30]),(834,13,'057',[173,81]),
         (836,18,'057',[173,81])],
    'C':[(395,4,'057',[174,81]),(396,5,'003',[22,178]),(397,6,'017',[37,141]),
         (398,11,'017',[179,92]),(399,12,'003',[228,34]),(400,13,'057',[174,87]),
         (402,18,'057',[174,87])],
}
HINTS = [(14,179,161,[41,118]),(17,179,161,[54,116]),(12,162,93,[167,88]),
         (17,154,17,[162,104]),None,None,(20,88,244,[192,72])]
NAMES = {161:'小探头',93:'飞天猪',17:'蝙蝠龙',244:'斑马虫'}


def nearest(events, origin, slot, at):
    monsters = dict(origin['world']['entities'])
    for e in events:
        if e['epoch']!=origin['epoch'] or e['id']<=origin['last_event_id'] or e['bridge_ms']>at:
            continue
        if e['type']=='entity':
            m = e['entity']
            monsters[m['key']] = m
        elif e['type']=='entity_removed':
            monsters.pop(e['key'],None)
    source = origin['latest'][slot]['target']
    candidates = []
    for key,m in monsters.items():
        if (m['kind']!=4 or key!=m['key'] or key!='4:'+str(m['id']) or not 0<=m['id']<=1023
                or m['entry_generation']<=0 or m['status']==1 or not 0<m['hp']<=m['max_hp']
                or m.get('target',None if 'deadline' in m else m['cell'])!=m['cell']):
            continue
        distance = max(abs(a-b) for a,b in zip(source,m['cell']))
        candidates.append((distance,m['id'],m['resource'],m['cell']))
    return min(candidates,default=None)


def verify_hints(events, pages, states):
    # Match the observations to host monotonic time, not an inferred paint frame.
    epoch = slot = None
    reports = []
    for r in pages:
        if r['kind']=='selection':
            epoch,slot = r['epoch'],int(r['label'])
        elif r['kind']=='reported':
            reports.append((epoch,slot,r))
    check([(e,s) for e,s,_ in reports]==[(831,2)]*2+[(832,2)]*3+[(832,1)]*2,'sample order')
    for (epoch,slot,r),expected in zip(reports,HINTS):
        origin = states['east' if epoch==831 else 'sync']
        check(origin['epoch']==epoch and origin['latest'][slot]['target']==origin['world']['player']['cell'],
              'caster cell')
        observed = nearest(events,origin,slot,r['mono']*1000)
        check(observed==expected,'nearest stationary monster')
        if observed:
            distance,_,resource,(x,y) = observed
            prefix = f'未改选。最近的静止怪物 {NAMES[resource]}（{x}，{y}） 距施法宠 {distance} 格，超过 8 格。'
        else:
            prefix = '未改选。当前没有已确认静止位置的怪物。'
        check(r['text'].startswith(prefix),'visible hint')


def trip(actor):
    b = actor=='B'
    visits = VISITS[actor]
    steps = [1,33,18,20,32] if b else [1,31,18,19,32]
    moves = ['api/move']
    route = moves*sum(steps[:3])+['api/resync']+moves*sum(steps[3:])
    handoffs = {visits[i][0]:2 for i in (2,4,5)}
    events,states = session('8br-01',actor,LAST[actor],END[actor],LOGIN[:2]+route+LOGIN[2:]+LOGIN,
                            revision='e538bbe7',handoffs=handoffs)
    pages = [r for r in timeline('8br-01') if r['seat']==actor]
    check([(e['epoch'],e['map'],e['cell']) for e in rows(events,'entry')]==
          [(n,m,c) for n,_,m,c in visits],'landings')
    check([(r['epoch'],r['entry'],r['map']) for r in pages if r.get('ready_edge')]==
          [(n,i,m) for n,i,m,_ in visits],'ready')
    check(Counter(r['epoch'] for r in rows(pages,'leg'))==dict(zip([v[0] for v in visits],steps)),'legs')
    check([(r['epoch'],r['label'],r['enabled']) for r in rows(pages,'selection')]==
          ([(831,'2',False),(832,'2',False),(832,'1',False)] if b else []),'selection')
    check(not any(e['type'] in ('combat','pet_target_operation') for e in events)
          and [r['samples'] for r in rows(pages,'samples')]==[[]],'no combat')
    baseline = snapshot('8bq-02/'+actor+'-final')
    for audit in rows(pages,'audit'):
        state = snapshot('8br-01/'+actor+'-'+audit['tag'])
        check((state['epoch'],state['entry_generation'],state['phase'],state['pending'])==
              (audit['epoch'],audit['entry'],audit['phase'],None),'saved audit')
    for state in states.values():
        stable(baseline,state)
        check(not any(state['packet_counts'].get('zone:'+k) for k in
                      ('send:152','receive:153','receive:154')),'skill packets')
    difference(states['home'],states['final'])
    for tag in ('home','final'):
        compare(actor,states[tag],states[tag])
    if b:
        verify_hints(events,pages,states)
    return events,pages,states


def peers(left,right,zone,visits):
    for tag,owner,other in visits:
        b,c = left[tag]['world'],right[tag]['world']
        gauges(b)
        for local,remote,generation in [(b,c,other),(c,b,owner)]:
            peer = remote['player']
            hero = local['entities']['3:'+str(peer['entity_id'])]
            check(local['map']==zone and hero['name']==peer['name'] and hero['status']!=1 and
                  hero['entry_generation']==generation,'peer')
        for i in range(3):
            pet = c['entities'][f"{i}:{b['player']['entity_id']}"]
            same = b['pets'][f"0:{i}"]
            check(pet['owner_entry_generation']==owner and pet['entry_generation']==owner+i+1
                  and (pet['resource'],pet['level'])==(same['resource'],same['level']),'pet owner')


def audit():
    events,pages,left = trip('B')
    _,_,right = trip('C')
    visits = [('coast',2,5),('seen',10,29),('finish',10,29)]
    peers(left,right,'017',visits)
    first,second,*rest = rows(pages,'reported')
    pet = right['seen']['world']['entities']['1:'+str(left['seen']['world']['player']['entity_id'])]
    for obj,key,bad in [(first,'text',first['text'].replace('小探头','飞天猪')),
                        (first,'text',first['text'].replace('118','119')),
                        (first,'mono',second['mono']),(rest[2],'text',second['text']),
                        (left['sync']['latest'][1],'target',[179,91]),
                        (pet,'owner_entry_generation',2)]:
        saved = obj[key]
        try:
            obj[key] = bad
            verify_hints(events,pages,left)
            peers(left,right,'017',visits)
        except Mismatch:
            continue
        else:
            raise Mismatch('accepted altered evidence')
        finally:
            obj[key] = saved
    print('205 walks, 517 receipts, seven hints, both saves and six negative controls verified. No cast.')


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit()
    if sys.argv[1:]:
        runtime(dict(TAILS,A=2153,B=838,C=404))
