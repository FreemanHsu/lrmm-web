"""Private replay for the two 160 landmarks. Read-only local evidence."""
import sys

from review_client_saves import check, compare, snapshot
from review_east_coast import (difference, digest, LOGIN, rows, runtime, session,
                               stable, TAILS, timeline)
from review_shore_hints import END, nearest, peers

LAST = {'B':(846,1701988274), 'C':(412,724257377)}
TRIP = {
    'B':[(839,4,'057',[173,81]),(840,5,'160',[32,86]),(841,10,'160',[46,88]),
         (842,11,'057',[173,139]),(844,16,'057',[173,139])],
    'C':[(405,4,'057',[174,87]),(406,5,'160',[34,79]),(407,10,'160',[46,88]),
         (408,11,'057',[176,139]),(410,16,'057',[176,139])],
}


def verify(actor):
    route = ['api/move']*9+['api/resync']+['api/move']*4
    events,states = session('8bs-01',actor,END[actor],LAST[actor],
                            LOGIN[:2]+route+LOGIN[2:]+LOGIN,revision='260ba484')
    pages = [r for r in timeline('8bs-01') if r['seat']==actor]
    boot, = rows(pages,'start')
    check(boot['web']['frontier.js']==digest('260ba484','web/frontier.js'),'landmarks')
    visits = TRIP[actor]
    check([(e['epoch'],e['map'],e['cell']) for e in rows(events,'entry')]==
          [(n,m,c) for n,_,m,c in visits],'entries')
    check([(r['epoch'],r['entry'],r['map']) for r in pages if r.get('ready_edge')]==
          [(n,i,m) for n,i,m,_ in visits],'ready')
    legs = rows(pages,'leg')
    check([r['zone'] for r in legs]==['057']*7+['160']*6,'route')
    for tag,index,goal in [('bee',8,[46,88]),('beetle',10,[39,100])]:
        audit, = [r for r in rows(pages,'audit') if r['tag']==tag]
        check(legs[index]['mono']<audit['mono']<legs[index+1]['mono'] and
              legs[index]['legs'][0]==states[tag]['latest'][0]['target']==goal,'destination')
    check(legs[6]['legs'][0]==[179,137] and legs[-1]['legs'][0]==[27,94],'gates')
    check(not any(e['type'] in ('combat','pet_target_operation') for e in events) and
          [r['samples'] for r in rows(pages,'samples')]==[[]],'no combat')
    check([(r['epoch'],r['label'],r['enabled']) for r in rows(pages,'selection')]==
          ([(841,'1',False)] if actor=='B' else []),'manual choice')
    if actor=='B':
        hints = rows(pages,'reported')
        check([nearest(events,states['sync'],1,r['mono']*1000) for r in hints]==
              [(17,137,9,[63,77]),(18,71,205,[28,94]),None],'range')
        check([r['text'].split(' 请')[0] for r in hints]==[
            '未改选。最近的静止怪物 小泥鳅（63，77） 距施法宠 17 格，超过 8 格。',
            '未改选。最近的静止怪物 灵球（28，94） 距施法宠 18 格，超过 8 格。',
            '未改选。当前没有已确认静止位置的怪物。'],'display')
    for state in states.values():
        stable(snapshot('8br-01/'+actor+'-final'),state)
    difference(states['home'],states['final'])
    compare(actor,states['final'],states['final'])
    return states


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    peers(verify('B'),verify('C'),'160',[('both',1,4),('meadow',1,4),('ready',3,6),
                                        ('checked',3,6),('insects',3,6)])
    print('Two east landmarks. 26 moves, 65 member reports, no skill request. Both saves match.')
    if sys.argv[1:]:
        runtime(dict(TAILS,A=2153,B=846,C=412))
